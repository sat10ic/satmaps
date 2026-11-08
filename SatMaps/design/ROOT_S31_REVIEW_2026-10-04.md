# S31 observed-state replay — independent review

Attribution-ID: attr-satmaps-root-s31-review-20261004-001

## First stable packet — unavailable interval repair required

Root read actual state evaluator/event writer and all21fixture checks. Independently ran focused suite:21/21PASS. Source handles first-above versus observed cross, hold/failure/reclaim, absolute-age/closed-session refusal, exact frozen symbol/series and wrong-plan rejection, versioned event IDs and single-batch/restart deduplication. Explicit top-level open-session metadata can cover rows without repeated status; that is not an acceptance blocker. The caller must provide verified metadata, not infer it from weekdays or a successful fixture.

Independent counterexample failed the missing-interval invariant: below99 at10:00, unavailable price sample at10:01, above101 at10:02, as-of10:02:01, same declared session2026-10-02 and default180-second age budget. Source emitted OBSERVED_ABOVE while skipping the unavailable row. No crossing/failure/reclaim can be established through that known unavailable interval. Required bounded repair sent to sole Luna: reset the same-stream continuity chain on unavailable/invalid evidence, retain the reason, and test cross/failure/reclaim refusal across gaps. Duplicate polls do not create gaps or increment confirmation. No graph DONE, build, live-provider action or alert acceptance.

Second independently reproduced transition defect: consecutive fresh89then88 below invalidation90 emit two INVALIDATION_BREACHED events without a state change. First breach must remain immediate; repeated same-state observations must not generate repeated breach transitions. Required focused regression and guard sent as consolidated source feedback; no inferred fill or recovery rule authorized.

## Executor final repair receipt

Attribution-ID: attr-satmaps-s31-state-repair-20261003-001

Sole Luna changed tools/live_shortlist/states.py and tools/live_shortlist/test_states.py only. New gap and repeated-breach regressions failed before repair and pass afterwards. Same-stream unusable evidence now records the rejection reason and resets the continuity state/counters; wrong-symbol rows are ignored, duplicate polls do not advance or break the chain. First invalidation remains immediate; later observations in the same breach state do not reemit a transition. No invented recovery/fill path. Executor focused suite23/23PASS and Python compilation PASS; no build/provider/graph/worklog action. Final SHA256states.py:0CAD740D4644CF80EC241C2490D95783712692B037F6F83A663D11027E66BCD7;test_states.py:0352235A671DF1E0C0F2A59FD63D96CE331E2128B51FA04C1DF275DD55A85E0A.

## Independent bounded acceptance

Root read the actual repaired suppress_and_break, rejection paths and immediate breach guard. Timestamp high-water mark remains preserved across a broken chain; invalid intervals do not permit accepting older samples. Independently reran23/23focused fixtures and rehashed both sources: match. Separate root counterexample command confirms below→unavailable→above yields only ABOVE_ON_FIRST_OBSERVATION, consecutive below-invalidation prices yield one breach event, and valid fresh below→above still yields OBSERVED_ABOVE. Tests also establish held→gap→below does not infer failure and failed→gap→above does not infer reclaim, while duplicate polls do not manufacture hold counters. Existing same-batch/restart event-ID dedup preserves corrupt historical ledger text.

Accept S31's deterministic replay/state and event identity scope; source and replay evidence meet the bounded node. All samples are supplied fixtures, not real continuous market observations. Thresholds remain provisional; top-level session/open status and replay clock are supplied verified-context prerequisites, not discovered by this module. No candles, exact crossing time, continuous holding, fills, tested edge, enabled feed or Telegram delivery established. Invalidation is a frozen-level observation, not proof of an executed position/exit. Single-writer append_events is not concurrent-writer/crash-atomic exactly-once delivery. UI copy/current source and final integration gates remain unaccepted. No HTML build needed for backend-only changes. Graph recording and immediate next PICK follow.
