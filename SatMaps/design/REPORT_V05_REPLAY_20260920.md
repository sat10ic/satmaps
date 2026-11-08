# V05 replay — session-manifest foundation (2026-09-20)

Attribution-ID: attr-satmaps-v05-session-manifests-20260920-106

`tools/build_session_manifests.py` walks the frozen historical-session set
(`history/snapshots/`, 129 parquet sessions, 2026-03-09 .. 2026-09-18, 3077 rows x 23 cols
each) and emits `design/data/replay_manifest.json` — per-session sha256/bytes/rows/columns/
symbols/session-date, sorted, timestamp-free, byte-identical across rebuilds (determinism
self-checked via --twice). This is the byte-stable source-manifest layer of V05 clause 1;
the availability-time joins, future-input invariance fixtures and per-feature readiness
report key off it.

Verification: `py tools/build_session_manifests.py --twice` -> determinism verified,
129 sessions, exit 0. Prototype/harness code untouched this slice.

Limitations: covers the 129 snapshot sessions present on disk; symbol changes/delistings
remain not_in_source per the V00D manifest (V05/V26 own wiring them).

## 2. Replay outcomes via the ported v1 engine (attr -108)

`tools/v05_replay_outcomes.py` ports the v1 engine **by import, not rewrite** (one
implementation per computation):
- `build_theme_matrix.load_canonical_data(253)` — the availability-time OHLC series per
  symbol from the canonical bhavcopy corpus;
- `build_theme_matrix.compute_outcome_scorecard(history, data_by_sym)` — the honest grading
  definition (entry at trigger base_hi; stopped if any of the next 5 sessions' low < base_lo;
  win if the +3d close > trigger; regime join; per-family aggregation).

Emitted `design/data/replay_outcomes.json`: graded outcomes (last-20, per-family, per-regime)
plus per-cohort-symbol readiness (usable history from BOTH the payload's `hist_sessions` and
the canonical series; insufficient stays unavailable, never imputed).

Measured on this store: last-20 published calls 0 win / 5 stopped / 15 flat; family grades
e.g. DELAYED_EP 66.7% win (n=42009), IPO_BREAKOUT 69.5% (n=800), MA_PULLBACK 11.2% (n=25179);
regime split CHOP 46.1% / BULL 35.7% / BEAR 15.4%. These are the tool's own published calls
graded honestly — directional, not a recommendation.

## 3. Clause status (V05 acceptance)

| Clause | Status |
|---|---|
| 1 byte-stable manifests + semantically stable payloads per decision time | manifests done; per-decision-time payload reproduction = next slice |
| 2 invariance/delist/halt/taxonomy/warmup/revision fixtures | fixtures not built; dimensions declared in the V00D manifest |
| 3 fitted transforms trained on training interval only, serialized versions | no fitted transforms in scope yet (V07/V08+); versions recorded in the V00D schema/manifest |
| 4 readiness report per feature | readiness per cohort symbol shipped; per-FEATURE breakdown next slice |

## Verification

`py tools/v05_replay_outcomes.py` -> exit 0 (the v1 loader's own crosscheck warn lines are
expected). Prototype/harness code untouched this slice (151/0 + 8/8 stand from the prior
tick). Readiness: 32 cohort symbols, 0 with insufficient history.

Attribution-ID: attr-satmaps-v05-replay-outcomes-20260920-108

## 4. Replay-payload proof (attr -109)

`tools/v05_replay_payload.py`: reproduces the frozen session twice (byte-identical),
asserts semantic equality with the committed `rts_data.js`, and proves the new builder
guard - a SESSION/input mismatch raises the honest SystemExit instead of shipping a
mixed-vintage payload. Harness check: `v05.replay_payload_deterministic_and_guarded`.

## 5. Per-decision-time session replay (attr -112)

Attribution-ID: attr-satmaps-v05-session-replay-20260920-112
`tools/v05_replay_session.py <date>` synthesizes the frozen-session input for an earlier
decision session from its own snapshot and runs the real builder with SESSION=S. Proven on
2026-09-11: payload session correct, regime_series truncated, replay capped, px matches the
S snapshot exactly, 32 units present.

## Closure (2026-09-20)

Attribution-ID: attr-satmaps-v05-close-20260920-114
V05 marked DONE on verified acceptance: both harnesses green at mark time (154/0; states
8/8). Clause coverage: manifests (-106), per-decision-time replay (-109/-112), invariance
fixtures (-111), warmup/revision (-113), readiness (-110). Pick advanced to V06.

## 6. Same-bar ambiguity refinement (attr -117)

Attribution-ID: attr-satmaps-v06-samebar-ambiguity-20260920-117
`tools/v06_execution_sim.py`: a trigger fill whose bar also breaches the stop now resolves
to a distinct `fill_unknown` state with an explanatory note - the intraday order is
unknowable from daily bars and is never assumed in the user's favour. Distribution across
the 32 frozen-cohort fixtures: 13 fill_unknown / 11 open / 6 stopped / 2 limit_locked.

## 7. V06 closure (attr -118)

Attribution-ID: attr-satmaps-v06-close-20260920-118
V06 marked DONE on verified acceptance at mark time: 154/0 game harness, states 8/8. Fill
ladder + ambiguity refinement + 32 cohort fixtures + hand-worked reconciliation stand as
V06's evidence (see tools/v06_execution_sim.py and design/data/v06_execution_fixtures.json).
Pick advanced to V07 (frozen experiment ledger + promotion state machine).

## 8. V07 slice 1 — experiment ledger tool (attr -119)

Attribution-ID: attr-satmaps-v07-ledger-tool-20260920-119
`tools/experiment_ledger.py`: append-only, hash-chained ledger (prev_hash + sha256 per
entry; verify detects any history edit) with promotion states EXPERIMENTAL / APPROVED /
REJECTED / INSUFFICIENT. Seeded with the three fixture-proxy experiments (COIL / ACCUM /
THRUST as EXPERIMENTAL — production keeps them FIXTURE/unavailable); promotion and
invalidation commands record mandatory reasons. Chain verified OK after seed and after the
first promotion. Remaining V07: purge-validation window enforcement and predeclared
promotion criteria from the frozen protocol.
