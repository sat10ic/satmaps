# SatMaps delayed-data shortlist monitoring — graph addendum (2026-10-02)

Attribution-ID: attr-satmaps-root-delayed-monitor-graph-20261002-001

## Scope and priority

Owner authorized adding delayed-data monitoring and Telegram alerts to the graph. PC/laptop only: design/PLATFORM_SCOPE_PC_ONLY_2026-10-01.md remains binding. This adds S-30 through S-34; existing visual/engine work is not replaced. All new nodes start TODO. S-28 integration and S-29 closure must cover this addition before genuine completion.

This is a timestamped observation layer over frozen EOD shortlists and user watchlists/positions, not an automatic trade executor, a validated edge, a mobile project, or a new global scanner. Retain Cards/Flow and Moves/Plans with all five Moves. Never let missing live data hide an existing EOD discovery candidate.

## Verified source and unresolved contract

Official sources: [NSE MCP](https://www.nseindia.com/nse-mcp), [NSE paid real-time feed](https://www.nseindia.com/static/market-data/real-time-data-subscription), [Telegram Bot API](https://core.telegram.org/bots/api#sendmessage).

Root's read-only initialize/tools-list probe of https://mcp.nseindia.in/cmmkt/mcp exposed cm_get_stock_quote, cm_get_equity_stocks, cm_get_sme_stocks, cm_get_allstocks_status and movers/freshness tools. Quote schema describes LTP, daily OHLC, cumulative volume, series and latestTimestamp. Actual WELCORP response included updatedAt, latestTimestamp, daily OHLC, cumulative volume/value and previous close. It did not expose intraday candles or order-book/trade-event fields. allstocks status reported crawlIntervalMinutes=1; mover tool descriptions report five-minute refresh. Polling/crawl frequency does not establish exchange-data latency. The public page advertises 1–3-minute delay; do not turn that into a guaranteed service level.

The actual after-close quote had a later cache refresh than its exchange timestamp. Fresh cache is not fresh market observation. No order-flow/depth tool appeared in the inspected CM tool list; order flow is out of this scope, not invented from price/volume. Separate licensed vendor/broker feeds can later implement the same adapter.

NSE explicitly limits MCP to informational/noncommercial use and says it is not intended for real-time trading. S-30 must record source-use suitability before enabling operational entry/exit alert delivery. Do not relabel trading use as educational to evade restrictions. If MCP is unsuitable, retain it for permitted research and use an appropriately licensed provider for operational alerts. No licensed alternative, credentials or source permission is assumed available.

## S-30 — Source contract and isolated shortlist adapter

Inspect existing live client/transport first; reuse appropriate plumbing rather than installing a second feed architecture. Keep provider access and credentials in a local backend/bridge, not generated HTML or browser storage. Bind locally, reject unauthorized clients, keep secrets out of URLs/logs/evidence, and validate symbol/series identity against the current canonical universe. Exact-symbol quote lookup is preferable to prefix matching; do not treat a capped equity list as complete market breadth.

Freeze a shortlist snapshot containing symbol, series, setup ID/version, source session, plan version and existing trigger/invalidation levels. Include user-pinned names and explicitly recorded positions; a watchlist item is not an executed position. Refresh observations separately from the frozen plan. Optional bounded peer context is explicit, not a stealth whole-market scanner.

Normalize provider, exchange timestamp/timezone, receivedAt, cache updatedAt, session, LTP, daily OHLC, cumulative volume, value with verified units, previous close, availability and provenance. Keep unknown fields null. Do not guess timezone or value units. Persist redacted schema/source receipts and raw observation provenance for replay.

Provisional engineering defaults, not tested trading parameters: enabled=false until source configured; polling no faster than 60 seconds, bounded concurrency and provider-limit backoff; 20 monitored symbols by default, configurable explicitly without silently truncating user positions. Unknown rate limits require conservative behavior and documented measurement. A proposed 180-second exchange-age budget is configurable and must be reconciled to measured provider behavior, not asserted as a service guarantee. Holidays/special sessions come from verified session metadata; weekday clock alone is insufficient.

## S-31 — Deterministic observation states and failure monitoring

States: WATCHING, NEAR_LEVEL, OBSERVED_ABOVE, OBSERVED_HOLD, OBSERVED_FAILED, OBSERVED_RECLAIM, INVALIDATION_BREACHED, STALE/UNAVAILABLE. Separate position management from setup discovery; exit language applies only to recorded positions. Use immutable plan ID/version and explicit configured thresholds. Missing plan levels => inspect-only observation, not fabricated stops/targets.

First snapshot already above a level is ABOVE_ON_FIRST_OBSERVATION, not evidence of a crossing after monitoring began. A cross requires successive valid fresh observations from the same session/identity/plan with increasing distinct exchange timestamps. Duplicate polls do not increment confirmation counters. OBSERVED_HOLD means multiple qualifying observations (provisional default two distinct samples at least 60 seconds apart), not continuous trading above the level or a completed five-minute candle. Explicitly expose missing intervals; do not bridge stale gaps into crossings or failure/reclaim paths.

Failure requires an observed prior breakout and a later fresh move below its frozen level under configured tolerance/confirmation; oscillation should not spam state transitions. Tolerances/near-level bands are configurable and labeled provisional, not an implied edge-confidence score. A stop/invalidation breach remains timely observational information: never delay it merely to satisfy a hold counter, but clearly show source delay and require broker-quote verification.

Suppress action-like notifications on stale, future-dated, out-of-order, wrong-session, missing-timestamp or closed-session inputs. Preserve EOD cards with a live-unavailable badge. Handle cumulative-volume resets/corrections, restart persistence, reconnect storms and plan edits without fake positive volume or repeated historic crosses. Log deterministic events plus reasons, input timestamps and frozen levels.

## S-32 — Desktop delayed-data visuals and useful analytics

Add a compact shortlist overlay/detail facet, not replacement cards/Flow. Visible NEAR-LIVE / DELAYED badge, exchange timestamp, received age, source and frozen plan session. Daily values stay visibly separate from sampled intraday observations. Keyboard accessible, desktop/laptop only, reduced-motion compatible; numerical text snaps.

Build these descriptive uses from available observations:
1. Shortlist health: above/below frozen levels, distance in percent and existing daily ADR units, strengthening versus prior valid samples. Unknown ADR => percent only.
2. Breakout/reclaim watch: observed above/hold/failure/reclaim lifecycle and dwell between sampled timestamps, with gaps. Never claim precise crossing time.
3. Giveback/invalidation: retreat from observed post-monitoring high; daily-high giveback is separate and may include pre-monitoring movement. Unrealized P&L/MFE/MAE requires recorded fills and is labeled sampled rather than tick-exact.
4. Peer confirmation: bounded selected theme/group peers with same-age/session coverage counts; compare their changes since monitoring began and warn on timestamp skew. Shortlist breadth is not market breadth; no universal sector claim from a partial cohort.
5. Volume/turnover pulse: increments between valid cumulative observations, window duration and verified units. A true time-of-day rVol requires historical intraday baselines; until available show measured increments or explicitly labeled projected pace, never compare partial-day volume to full-day volume as equivalent rVol.
6. Alert/call review: append-only event ledger, forward observed returns and observed adverse excursion after events, time-to-failure and false-alert rate with definition, horizon, n, missingness and source delay. Evaluate only recorded observations prospectively; no backfilled intraday claims from daily OHLC. A triggered alert is not a fill or realized trade P&L.

Session VWAP, completed intraday bars, actual trade-side imbalance, bid/ask pressure, footprint and cumulative delta remain unavailable unless a separately verified provider supplies their necessary inputs. Do not reconstruct them from sporadic LTP snapshots or guess cumulative value units.

## S-33 — Private Telegram delivery, dry-run first

Use backend Bot API delivery, private allowlisted chat, locally supplied bot token/chat ID and enabled=false default. No tokens/chat IDs in HTML, screenshots, worklog or repository. Queue event-state changes only, prioritize recorded-position invalidation, separate optional setup alerts, and provide mute/pause/kill switch plus session summary.

Every alert contains symbol/series, frozen plan/event ID, observed state/reason, observed price/level, exchange timestamp, age/delay and source; say observation/check current broker quote, not executable buy/sell certainty. Deduplicate by persisted event identity; configurable cooldown does not lose a distinct invalidation. Bounded retries, 429/backoff and no replay flood after reconnect. Telegram network acknowledgement is not evidence the user saw or acted on the alert; ambiguous delivery timeout can produce duplicates, so include event ID and disclose this instead of promising exactly-once delivery.

First acceptance uses mocked transport and redacted dry-run outbox. Real private-chat test needs configured credentials, identified destination and explicit owner test-send authorization. Missing credentials/permission is an external prerequisite: record and continue other nodes, never send to a guessed recipient. NSE source-use restrictions must be resolved for operational delivery before enabling it.

## S-34 — Independent desktop integration and closure evidence

Replay recorded fixtures for normal crossing, first-above, multiple observations, failed/reclaimed, stale gap, wrong/future timestamp, duplicate samples, volume reset, holidays, plan edits, restarts, missing fields, limits and reconnect. Verify formulas independently and test no fabricated continuous holds/candles/order flow. Cold-load exact coherent desktop/laptop artifact, real controls, source stamps and delayed/offline states; inspect actual screenshots.

Show frozen EOD payload/plan/ranking parity with live disabled and observational overlay enabled, except explicitly authorized presentation differences. Verify live unavailability cannot hide discovery names. Record exchange-age distribution, missingness, sampled event delay and rate-limit behavior on available real sessions; market closure/source gaps remain explicit. No fabricated live-session measurement at night.

If the allowed provider or Telegram external prerequisites are unavailable, keep relevant nodes honestly BLOCKED(external), finish eligible dry-run/test/UI work and report limitations; do not call no-eligible or max rounds genuine closure. S-28 and S-29 cannot close while required new nodes lack terminal evidence. This graph patch alone implements no live feature, sends no messages, and validates no trading edge.

