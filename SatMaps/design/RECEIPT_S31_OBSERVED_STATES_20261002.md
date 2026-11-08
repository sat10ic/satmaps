# S-31 Receipt — Deterministic observed setup/position states (2026-10-02)

**Attribution-ID:** `attr-satmaps-s31-observed-states-20261002-001`

**Node:** S-31 (round 21, continuation from `HANDOFF_CONTINUE_V1_2026-10-02_CHECKPOINT.md`).
**Authority:** `design/DELAYED_SHORTLIST_MONITOR_SPEC_2026-10-02.md` §S-31; thresholds logged as **DEC-065**.

## Delivered
- `tools/live_shortlist/states.py` — deterministic replay state machine over normalized observations ×
  frozen plans. States: WATCHING · NEAR_LEVEL · ABOVE_ON_FIRST_OBSERVATION · OBSERVED_ABOVE ·
  OBSERVED_HOLD · OBSERVED_FAILED · OBSERVED_RECLAIM · INVALIDATION_BREACHED · STALE.
  Binding rules encoded: first-above ≠ crossing; crossings need successive fresh strictly-increasing
  timestamps; duplicate polls never increment; hold = ≥2 distinct samples ≥60 s apart; stale gaps are
  never bridged (chain counters reset, STALE_GAP event); failure requires a prior observed breakout then
  a later fresh move back below the frozen level; reclaim after failure; invalidation breaches timely
  (never gated by hold counters); out-of-order / future-dated / wrong-symbol / unavailable suppressed
  with reasons. No candle, continuous-hold, fill or order-flow claims are made anywhere.
- `tools/live_shortlist/test_states.py` — 10 checks including false-cross, stale-gap, gated-invalidation
  and restart-idempotence boundaries.
- Event identity: `event_id` = sha1(symbol | plan_version | kind | anchor_ts); `append_events()` is an
  append-only ledger, idempotent across restarts (replaying the same stream appends 0 new rows).

## Verification (real output)
```
py -3.14 tools/live_shortlist/test_states.py
... 10/10 PASS   (TEST_EXIT=0)
```
TDD note: one fixture initially mis-computed a gap (65 s vs the 60 s threshold — the machine was right
and the fixture wrong); corrected the fixture, not the rule.

## Not done / deferred (honest limitations)
- No UI wiring (that is S-32) and no delivery (S-33, BLOCKED-external until credentials/authorization).
- Ledger path convention to be fixed in S-32/S-34 (currently caller-provided path).
- Thresholds are provisional engineering defaults (DEC-065) — reconcile with measured provider behavior
  once a licensed source is admitted; changes go through a new DEC, never silent edits.
