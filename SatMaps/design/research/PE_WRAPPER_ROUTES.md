# Wrapper archive routes

The 23 production wrappers use 21 forward-archive routes (B) and two unavailable routes (C). Archive capture preserves raw source bytes, SHA-256 hashes, bar session, actual UTC capture time and declared source provenance. It never reconstructs historical plans. The adapter requires caller-supplied bars ending on the source session, and reads no current files during evaluation.

| Wrapper | Route |
| --- | --- |
| CHHIRAG_AVWAP_POCKET_TAG | B |
| CHHIRAG_FLAT_BASE_CHEAT_TAG | B |
| CHHIRAG_IPO_BREAKOUT_TAG | B |
| CHHIRAG_IPO_SETUP_TAG | B |
| MANAS_BASE_ON_BASE | B |
| MANAS_D2_CONTINUATION | B |
| MANAS_HTF | B |
| MANAS_HVC_RECLAIM | B |
| MANAS_MA_PULLBACK | B |
| MANAS_SQUEEZE | B |
| SAKATA_MA_RECLAIM_TAG | B |
| SAKATA_UNDERCUT_RALLY_TAG | B |
| SAKATA_THREE_BAR_RESET_TAG | C: source produces no plan pivot/stop |
| UMANG_EP_AHEAD_TAG | B |
| UMANG_EP_DELAYED_TAG | B |
| UMANG_EP_EVENT_TAG | B |
| UMANG_UNVERIFIED_SURGE | C: disabled by catalyst rule |
| CHHIRAG_IPO_ARCH | B |
| CHHIRAG_SNAPBACK_ARCH | B |
| SAKATA_UR_ARCH | B |
| UMANG_DEP_ARCH | B |
| UMANG_EP_ARCH | B |
| UMANG_EP_SPRING_ARCH | B |

Eleven of these have possible future pure as-of replay routes; they are not implemented or certified. Their individual inputs and caveats are recorded in `design/agent_briefs/TERRA_PE_CONTINUE_REVIEW_2026-11-02.md`. B means an archive can supply a wrapper when its exact plan or candidate and context exist, not that absence constitutes a negative signal.

For every B route the common contract is the three same-session artifacts, declared dated source provenance, archived `market_state.router.state.value` and `phase.value`, and caller-supplied ordered finite OHLCV ending on the session. A tag requires `setups.stocks[symbol].plans[tag]` with finite `pivot > stop > 0`; missing plan or levels is UNAVAILABLE. An archetype requires a matching `archetypes.candidates[]` symbol (`s`), `archetype`, `state`, and active candidate `trigger.price > stop.price > 0`; missing candidate or fields is UNAVAILABLE. Explicitly terminal candidates return NO_SIGNAL. The adapter checks the wrapper's intended router before detection; a mismatch returns SUPPRESSED.

The exact tag keys are `CHHIRAG_AVWAP_POCKET_TAG` → `AVWAP_PP`, `CHHIRAG_FLAT_BASE_CHEAT_TAG` → `FLAT_BASE_CHEAT`, `CHHIRAG_IPO_BREAKOUT_TAG` → `IPO_BREAKOUT`, `CHHIRAG_IPO_SETUP_TAG` → `IPO_SETUP`, `MANAS_BASE_ON_BASE` → `BASE_ON_BASE`, `MANAS_D2_CONTINUATION` → `D2_CONTINUATION`, `MANAS_HTF` → `HTF`, `MANAS_HVC_RECLAIM` → `HVC_RECLAIM`, `MANAS_MA_PULLBACK` → `MA_PULLBACK`, `MANAS_SQUEEZE` → `SQUEEZE`, `SAKATA_MA_RECLAIM_TAG` → `MA_RECLAIM`, `SAKATA_UNDERCUT_RALLY_TAG` → `UNDERCUT_RALLY`, `UMANG_EP_AHEAD_TAG` → `EP_AHEAD`, `UMANG_EP_DELAYED_TAG` → `EP_DELAYED`, and `UMANG_EP_EVENT_TAG` → `EP_EVENT`. The strict undercut wrapper additionally requires at least 37 bars and applies its own swing-low, reclaim and volume tests.

The archetype keys are `CHHIRAG_IPO_ARCH` → `IPO`, `CHHIRAG_SNAPBACK_ARCH` → `STRETCH_SNAPBACK`, `SAKATA_UR_ARCH` → `UR_PULLBACK`, `UMANG_DEP_ARCH` → `dEP`, `UMANG_EP_ARCH` → `EP`, and `UMANG_EP_SPRING_ARCH` → `EP_SPRING`. This is the wrapper input contract, not proof that the upstream producer's full decision inputs were complete or contemporaneous.

Capture with `python tools/testlab/polykit/wrapper_archive_cli.py --source-session YYYY-MM-DD --known-by TIMESTAMP_WITH_TIMEZONE --setups PATH --archetypes PATH --market-state PATH --directory PATH --mode strict_session|forward_snapshot`. The direct script derives and trusts its repository root explicitly. The caller must choose a cutoff after actual capture. A reader calls `load(path, source_session=..., known_by=...)` or `evaluate(path, setup_id, stock, source_session=..., known_by=...)`. Each session can have multiple immutable content-addressed versions keyed by mode and source hashes; identical inputs are idempotent and changed inputs create a new version. Publication stages and fsyncs a complete same-directory file and uses an atomic hard link that fails if the destination exists; filesystems lacking hard-link support fail closed, without a copy fallback. Temporary staging is removed after success or failure.

The nightly calls this research-only CLI after the risk-locked setups and teachers steps, with explicit artifact paths and `forward_snapshot`. Its 120-second subprocess timeout also defines the capture command's deadline, not a trading or knowledge deadline. Each reader still supplies its own knowledge cutoff. A capture error is recorded as `wrapper research archive: FAILED` and degrades the build; no paper decision or trade approval follows from the archive.

Strict mode rejects declared source dates after the bar session. Forward mode allows later context through the capture date, records `contains_post_market_session_context`, and cannot be served to a cutoff before capture. Date-only source metadata establishes a date, not a precise intraday availability time. SHA-256 detects accidental changes, not a malicious actor who can rewrite both contents and hashes. Producer metadata may omit dependencies and does not establish historical completeness. Archives are research inputs; no historical replay, nightly wiring, frozen decision modification or live order is implied.
