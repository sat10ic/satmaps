package app.satmaps.live.auth

import app.satmaps.live.core.TokenRecord
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.OffsetDateTime
import java.time.ZoneOffset
import java.time.format.DateTimeParseException
import org.json.JSONObject

private const val DAY_MS = 24L * 60L * 60L * 1000L
private val IST: ZoneOffset = ZoneOffset.ofHoursMinutes(5, 30)

fun parseLoginBody(body: String, clientId: String, nowEpochMs: Long): TokenRecord? {
    val root = try {
        JSONObject(body)
    } catch (ignored: Exception) {
        return null
    }
    val data = root.optJSONObject("data")
    val token = tokenFrom(root, data) ?: return null
    val expiry = parseExpiry(root.opt("expiryTime"))
        ?: data?.let { parseExpiry(it.opt("expiryTime")) }
        ?: (nowEpochMs + DAY_MS)
    return TokenRecord(clientId, token, expiry)
}

private fun tokenFrom(root: JSONObject, data: JSONObject?): String? {
    val sources = arrayOf<JSONObject?>(root, data)
    for (source in sources) {
        if (source == null) continue
        for (key in arrayOf("accessToken", "token")) {
            val token = usableToken(source.opt(key))
            if (token != null) return token
        }
    }
    return null
}

private fun usableToken(value: Any?): String? {
    if (value !is String || value.isEmpty()) return null
    for (ch in value) {
        if (ch.code !in 33..126 || ch == '"' || ch == '\'') return null
    }
    return value
}

private fun parseExpiry(value: Any?): Long? {
    if (value !is String) return null
    val text = value.trim().replace(' ', 'T')
    if (text.isEmpty()) return null
    return try {
        isoEpochMs(text)
    } catch (ignored: Exception) {
        null
    }
}

private fun isoEpochMs(text: String): Long {
    val zoned = if (text.endsWith("Z", ignoreCase = true)) text.dropLast(1) + "+00:00" else text
    try {
        return OffsetDateTime.parse(zoned).toInstant().toEpochMilli()
    } catch (ignored: DateTimeParseException) {
    }
    try {
        return LocalDateTime.parse(text).toInstant(IST).toEpochMilli()
    } catch (ignored: DateTimeParseException) {
    }
    return LocalDate.parse(text).atStartOfDay().toInstant(IST).toEpochMilli()
}
