package app.satmaps.live.core

/** Locked types for M1. Implementations live in auth/, bundle/, feed/, ui/. Do not add fields here without the orchestrator. */

data class TokenRecord(
    val clientId: String,
    val accessToken: String,
    val expiryEpochMs: Long,
)

data class PlanCard(
    val subject: String,
    val lane: String,
    val variant: String,
    val lifecycle: String,
    val entry: Double?,
    val stop: Double?,
    val target: Double?,
    val triggerPrice: Double?,
    val maturity: String,
    val sizingLabel: String?,
    val shares: Int?,
)

data class DeskBundle(
    val session: String?,
    val regimeState: String?,
    val daysSinceFlush: Int?,
    val breadthPct: Double?,
    val exitMode: String?,
    val profileName: String?,
    val plans: List<PlanCard>,
    val stale: Boolean,
    val staleReason: String?,
)

enum class FeedHealth { LIVE, DELAYED, DOWN }

data class Quote(
    val symbol: String,
    val securityId: Int,
    val ltp: Double,
    val prevClose: Double?,
    val tickEpochMs: Long,
)

/** One parsed binary frame. ltp set for codes 2 and 4. prevClose set for code 6. */
data class FeedFrame(
    val code: Int,
    val securityId: Int,
    val ltp: Double?,
    val prevClose: Double?,
)

val INDEX_TILES: List<Pair<String, List<String>>> = listOf(
    "Nifty" to listOf("NIFTY"),
    "Nifty 500" to listOf("NIFTY 500", "NIFTY500"),
    "Midcap" to listOf("NIFTY MIDCAP 100", "MIDCPNIFTY"),
    "Smallcap" to listOf("NIFTY SMLCAP 100", "NIFTY SMALLCAP 100"),
)
