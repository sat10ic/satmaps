package app.satmaps.live.bundle

import app.satmaps.live.core.epochMs
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ParseBundleTest {
    private val now = epochMs(2026, 11, 1, 10, 0)

    @Test
    fun sundayBundleIsCurrentRecoveryPlan() {
        val bundle = parseBundle(
            mapOf("decisions_2026-11-02.json" to decisions("2026-11-02"), "setups.json" to SETUPS),
            now,
            emptySet(),
        )
        assertFalse(bundle.stale)
        assertNull(bundle.staleReason)
        assertEquals("RECOVERY", bundle.regimeState)
        assertTrue(bundle.daysSinceFlush == 4)
        val card = bundle.plans.single()
        assertEquals(420.65, card.entry!!, 1e-6)
        assertEquals(372.04, card.stop!!, 1e-6)
        assertNull(card.target)
        assertTrue(card.shares == 7)
    }

    @Test
    fun session20261030IsStale() {
        val bundle = parseBundle(
            mapOf("decisions_2026-11-02.json" to decisions("2026-10-30"), "setups.json" to SETUPS),
            now,
            setOf("2026-11-10"),
        )
        assertTrue(bundle.stale)
        assertTrue(bundle.staleReason!!.contains("2026-10-30"))
    }

    @Test
    fun formingRowIsDropped() {
        val bundle = parseBundle(
            mapOf("decisions.json" to decisions("2026-11-02", forming = true), "setups.json" to SETUPS),
            now,
            emptySet(),
        )
        assertEquals(listOf("IGIL"), bundle.plans.map { it.subject })
        assertTrue(bundle.plans.none { it.lifecycle == "FORMING" })
    }

    @Test
    fun readHolidayDatesKeepsDateArraysOnly() {
        val dates = readHolidayDates("""{"2026":["2026-11-10"],"status":{"2026":"official"}}""")
        assertEquals(setOf("2026-11-10"), dates)
    }
}

private const val SETUPS =
    """{"regime":{"state":"RECOVERY","daysSinceFlush":4,"breadthPct":22.8}}"""

private fun decisions(session: String, forming: Boolean = false): String {
    val extra = if (forming) {
        """,{"subject":"AAA","lane":"L","variant":"v","lifecycle_state":"FORMING","plan":{"entry":1,"stop":2,"target":3},"trigger":{"price":9},"sizing":{"label":"PILOT","shares":1}}"""
    } else {
        ""
    }
    return """{"session":"$session","regime":"RECOVERY","profile":{"name":"ULTRA_HIGH"},"rows":[{"subject":"IGIL","lane":"EARNINGS_REACTION","variant":"dEP","lifecycle_state":"ARMED","maturity":"HISTORICALLY_STUDIED","plan":{"entry":420.65,"stop":372.04,"target":null},"trigger":{"price":420.65},"sizing":{"label":"PILOT","shares":7}}$extra]}"""
}
