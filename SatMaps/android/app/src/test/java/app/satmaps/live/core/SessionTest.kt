package app.satmaps.live.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class SessionTest {
    private val holidays = setOf("2026-11-10")

    @Test
    fun sundayPointsAtMonday() {
        val t = epochMs(2026, 11, 1, 10, 0)
        assertEquals("2026-11-02", expectedSession(t, holidays))
        assertEquals(SessionPhase.ASLEEP, sessionPhase(t, holidays))
        assertTrue(isStaleSession("2026-10-30", t, holidays))
        assertFalse(isStaleSession("2026-11-02", t, holidays))
    }

    @Test
    fun mondayMorningIsToday() {
        val t = epochMs(2026, 11, 2, 8, 0)
        assertEquals("2026-11-02", expectedSession(t, holidays))
        assertEquals(SessionPhase.PREOPEN, sessionPhase(t, holidays))
        assertEquals("Before the open", phaseWords(SessionPhase.PREOPEN))
        assertEquals("Market closed", phaseWords(SessionPhase.ASLEEP))
    }

    @Test
    fun openAndAuctionAndClose() {
        assertEquals(SessionPhase.OPEN, sessionPhase(epochMs(2026, 11, 2, 9, 15), holidays))
        assertEquals(SessionPhase.AUCTION, sessionPhase(epochMs(2026, 11, 2, 15, 15), holidays))
        val after = epochMs(2026, 11, 2, 16, 0)
        assertEquals(SessionPhase.DONE, sessionPhase(after, holidays))
        assertEquals("2026-11-03", expectedSession(after, holidays))
    }

    @Test
    fun fridayAfterCloseSkipsTheWeekend() {
        val t = epochMs(2026, 10, 30, 18, 0)
        assertEquals("2026-11-02", expectedSession(t, holidays))
    }

    @Test
    fun holidaySkipsToTheNextWeekday() {
        val t = epochMs(2026, 11, 10, 10, 0)
        assertEquals("2026-11-11", expectedSession(t, holidays))
        assertEquals(SessionPhase.ASLEEP, sessionPhase(t, holidays))
    }

    @Test
    fun blankSessionIsStale() {
        assertTrue(isStaleSession(null, epochMs(2026, 11, 2, 10, 0), holidays))
    }

    @Test
    fun feedAgesAndBackoff() {
        val now = 1_000_000L
        assertEquals(FeedHealth.DOWN, feedHealth(null, now, true))
        assertEquals(FeedHealth.DOWN, feedHealth(now, now, false))
        assertEquals(FeedHealth.LIVE, feedHealth(now - 4_000L, now, true))
        assertEquals(FeedHealth.DELAYED, feedHealth(now - 5_000L, now, true))
        assertEquals(FeedHealth.DOWN, feedHealth(now - 30_000L, now, true))
        assertEquals(1_000L, reconnectDelayMs(0))
        assertEquals(8_000L, reconnectDelayMs(3))
        assertEquals(30_000L, reconnectDelayMs(4))
        assertEquals(30_000L, reconnectDelayMs(9))
    }
}
