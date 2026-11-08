package app.satmaps.live.core

import java.time.LocalDate
import java.time.ZoneOffset

private const val IST_OFFSET_MS = (5 * 60 + 30) * 60 * 1000L
private val IST = ZoneOffset.ofHoursMinutes(5, 30)

enum class SessionPhase { ASLEEP, PREOPEN, OPEN, AUCTION, DONE }

fun istDateAndMinute(epochMs: Long): Pair<LocalDate, Int> {
    val shifted = epochMs + IST_OFFSET_MS
    val days = Math.floorDiv(shifted, 86_400_000L)
    val minuteOfDay = (((shifted % 86_400_000L) + 86_400_000L) % 86_400_000L / 60_000L).toInt()
    return LocalDate.ofEpochDay(days) to minuteOfDay
}

fun isTradingDay(date: LocalDate, holidays: Set<String>): Boolean {
    val weekend = date.dayOfWeek.value >= 6
    return !weekend && date.toString() !in holidays
}

fun nextTradingDay(date: LocalDate, holidays: Set<String>): LocalDate {
    var cursor = date.plusDays(1)
    while (!isTradingDay(cursor, holidays)) cursor = cursor.plusDays(1)
    return cursor
}

/**
 * The session the imported plans must be for.
 * On a trading day before 15:35 IST, that day. After the close, or on a closed day, the next trading day.
 */
fun expectedSession(epochMs: Long, holidays: Set<String>): String {
    val (date, minute) = istDateAndMinute(epochMs)
    val session = if (isTradingDay(date, holidays) && minute < 15 * 60 + 35) date else nextTradingDay(date, holidays)
    return session.toString()
}

fun isStaleSession(bundleSession: String?, epochMs: Long, holidays: Set<String>): Boolean {
    if (bundleSession.isNullOrBlank()) return true
    return bundleSession < expectedSession(epochMs, holidays)
}

fun phaseWords(phase: SessionPhase): String = when (phase) {
    SessionPhase.ASLEEP -> "Market closed"
    SessionPhase.PREOPEN -> "Before the open"
    SessionPhase.OPEN -> "Open"
    SessionPhase.AUCTION -> "Auction close"
    SessionPhase.DONE -> "Session over"
}

fun sessionPhase(epochMs: Long, holidays: Set<String>): SessionPhase {
    val (date, minute) = istDateAndMinute(epochMs)
    if (!isTradingDay(date, holidays)) return SessionPhase.ASLEEP
    return when {
        minute < 9 * 60 + 15 -> SessionPhase.PREOPEN
        minute < 15 * 60 + 15 -> SessionPhase.OPEN
        minute < 15 * 60 + 35 -> SessionPhase.AUCTION
        else -> SessionPhase.DONE
    }
}

fun feedHealth(lastTickEpochMs: Long?, nowEpochMs: Long, socketOpen: Boolean): FeedHealth {
    if (!socketOpen || lastTickEpochMs == null) return FeedHealth.DOWN
    val age = nowEpochMs - lastTickEpochMs
    return when {
        age < 5_000L -> FeedHealth.LIVE
        age < 30_000L -> FeedHealth.DELAYED
        else -> FeedHealth.DOWN
    }
}

/** Reconnect delays in ms. Index 0 is the first wait. */
fun reconnectDelayMs(attempt: Int): Long {
    val steps = longArrayOf(1_000L, 2_000L, 4_000L, 8_000L, 30_000L)
    val i = attempt.coerceIn(0, steps.lastIndex)
    return steps[i]
}

fun epochMs(year: Int, month: Int, day: Int, hour: Int, minute: Int): Long {
    return java.time.LocalDateTime.of(year, month, day, hour, minute).toInstant(IST).toEpochMilli()
}
