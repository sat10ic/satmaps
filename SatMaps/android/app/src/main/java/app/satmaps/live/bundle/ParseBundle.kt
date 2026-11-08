package app.satmaps.live.bundle

import app.satmaps.live.core.DeskBundle
import app.satmaps.live.core.PlanCard
import app.satmaps.live.core.isStaleSession
import org.json.JSONArray
import org.json.JSONObject

private val HOLIDAY_DATE = Regex("""\d{4}-\d{2}-\d{2}""")

fun parseBundle(files: Map<String, String>, nowEpochMs: Long, holidays: Set<String>): DeskBundle {
    val decisions = pickDecisionsKey(files)?.let { JSONObject(files.getValue(it)) }
    val session = decisions?.let { stringOrNull(it, "session") }?.takeIf { it.isNotBlank() }
    val kept = keptRows(decisions)
    val plans = kept.map { row ->
        val plan = row.optJSONObject("plan")
        val trigger = row.optJSONObject("trigger")
        val sizing = row.optJSONObject("sizing")
        PlanCard(
            subject = stringOrNull(row, "subject") ?: "",
            lane = stringOrNull(row, "lane") ?: "",
            variant = stringOrNull(row, "variant") ?: "",
            lifecycle = stringOrNull(row, "lifecycle_state") ?: "",
            entry = doubleOrNull(plan, "entry"),
            stop = doubleOrNull(plan, "stop"),
            target = doubleOrNull(plan, "target"),
            triggerPrice = doubleOrNull(trigger, "price"),
            maturity = stringOrNull(row, "maturity") ?: "",
            sizingLabel = sizing?.let { stringOrNull(it, "label") },
            shares = intOrNull(sizing, "shares"),
        )
    }.sortedWith(compareBy<PlanCard> { if (it.lifecycle == "ARMED") 0 else 1 }.thenBy { it.subject })
    val setups = pickSetupsKey(files)?.let { JSONObject(files.getValue(it)) }
    val regimeState: String?
    val daysSinceFlush: Int?
    val breadthPct: Double?
    if (setups != null) {
        val regime = setups.optJSONObject("regime")
        regimeState = regime?.let { stringOrNull(it, "state") }
        daysSinceFlush = intOrNull(regime, "daysSinceFlush")
        breadthPct = doubleOrNull(regime, "breadthPct")
    } else {
        val regime = decisions?.opt("regime")
        regimeState = regime as? String
        daysSinceFlush = null
        breadthPct = null
    }
    val exitMode = kept.firstOrNull()?.let { row ->
        val policy = row.opt("exit_policy")
        if (policy is JSONObject) stringOrNull(policy, "mode") else null
    }
    val profile = decisions?.opt("profile")
    val profileName = if (profile is JSONObject) stringOrNull(profile, "name") else null
    val stale = isStaleSession(session, nowEpochMs, holidays)
    val staleReason = when {
        session.isNullOrBlank() -> "No session date"
        stale -> "Plans are from $session"
        else -> null
    }
    return DeskBundle(
        session = session,
        regimeState = regimeState,
        daysSinceFlush = daysSinceFlush,
        breadthPct = breadthPct,
        exitMode = exitMode,
        profileName = profileName,
        plans = plans,
        stale = stale,
        staleReason = staleReason,
    )
}

fun readHolidayDates(holidayJson: String): Set<String> {
    val root = JSONObject(holidayJson)
    val dates = linkedSetOf<String>()
    for (key in root.keys()) {
        val value = root.opt(key)
        if (value !is JSONArray) continue
        for (i in 0 until value.length()) {
            val item = value.opt(i)
            if (item is String && HOLIDAY_DATE.matches(item)) dates.add(item)
        }
    }
    return dates
}

private fun pickDecisionsKey(files: Map<String, String>): String? {
    val prefixed = files.keys.filter { it.startsWith("decisions_") }
    if (prefixed.isNotEmpty()) return prefixed.max()
    files.keys.firstOrNull { it == "decisions.json" }?.let { return it }
    return files.keys.filter { it.endsWith("decisions.json") }.maxOrNull()
}

private fun pickSetupsKey(files: Map<String, String>): String? {
    files.keys.firstOrNull { it == "setups.json" }?.let { return it }
    return files.keys.filter { key ->
        key.replace('\\', '/').substringAfterLast('/') == "setups.json"
    }.maxOrNull()
}

private fun keptRows(decisions: JSONObject?): List<JSONObject> {
    val rows = decisions?.optJSONArray("rows") ?: return emptyList()
    val kept = ArrayList<JSONObject>(rows.length())
    for (i in 0 until rows.length()) {
        val row = rows.optJSONObject(i) ?: continue
        val life = stringOrNull(row, "lifecycle_state")
        if (life == "ARMED" || life == "TRIGGERED") kept.add(row)
    }
    return kept
}

private fun stringOrNull(obj: JSONObject, key: String): String? {
    if (!obj.has(key) || obj.isNull(key)) return null
    return obj.opt(key) as? String
}

private fun doubleOrNull(obj: JSONObject?, key: String): Double? {
    if (obj == null || !obj.has(key) || obj.isNull(key)) return null
    return (obj.opt(key) as? Number)?.toDouble()
}

private fun intOrNull(obj: JSONObject?, key: String): Int? {
    if (obj == null || !obj.has(key) || obj.isNull(key)) return null
    return (obj.opt(key) as? Number)?.toInt()
}
