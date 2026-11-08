# DATA_POLY_LAYER_2 report (2026-11-08)

Scope: `design/ux_overhaul/briefs/DATA_POLY_LAYER_2_2026-11-08.md`, plus the no-new-data items from the coordinator's correction (step 1).

## Step 1 (no new data)
- Lanes-ledger tag: `web/tools/funnel_graded.py` `tag_lanes_ledger()`. Existing rows only, never appended, no value changed. 236 rows of the 2026-11-09 decisions (source session 2026-11-06, via `design/data/decisions/lanes_index.jsonl`) carry `funnel: "graded_shadow"` and `funnel_graded_top15: bool`. Line count unchanged (2604).
- Lab provenance `state_used`: `tools/build_lab_provenance.py` sets `state_used: "pooled"` on every study and lane row before writing (all key paths read pooled windows). Rebuilt; 53 rows tagged.
- Full suite: see the final reply for the result of the single re-run.

## Deliverables in `web/public/data/market_state.json` (as-of 2026-11-06)
1. `transitions` (mood duration): `web/tools/regime_dynamics.py` `transitions_at()`. Current state `EXPANDING|BOUNCE`, `n_runs` 125, `p_holds` {5: 0.495507, 10: 0.240885, 20: 0.0}, `median_run_sessions` 4.0. Built from the persisted state history (ends 2026-11-03) plus per-session snapshots dated after it (2026-11-04, 2026-11-06). 2026-11-05 has no snapshot and is not a trading session in the store. Null with `not_covered` when fewer than 10 completed runs (`MOOD_MIN_RUNS`).
2. `absorption` (herd): `absorption_at()`. `pc1_share_20d` 0.258866, `mean_pairwise_corr_20d` 0.209544, `tercile_label` mid (cuts 25.49 / 32.9 percent, house terciles of as-of history), `fixed_bucket_label` DISPERSION (author's fixed cuts 55 / 35, UNTESTED). The 2026-11-06 row is computed live from a 90-session panel (`PCA_LOOKBACK`), not the 300-session chunk, and is never written to the history file. 2026-11-04 has no PCA row (gap in `pca_absorption_history.jsonl`, which ends 2026-11-03); the tercile history therefore skips that day.
3. `vol`: null with `not_covered` "GARCH axis not built as-of (web/tools/garch_vol_axis.py absent; reconciliation section 4: DEFER)". No look-ahead value stamped.
4. `stop_trust`: `band_active` null. Reason: no stop-trust definition in `tools`, `web/tools` or `design/data` (only a registry note).

As-of: all blocks read rows dated <= session. Test `test_transitions_asof_unchanged_by_later_sessions` and `test_absorption_labels_and_asof` check that the value at t is unchanged when later sessions are appended.

Wiring: the four blocks are computed inside `market_state.build()` (`mood_blocks()`), so they run in the existing non-fatal `market_state` nightly step. No second writer of `market_state.json`. Stamped in `freshness.json` (`stamp_step_output`).

Tests: `web/tools/test_mood_absorption.py`, 8 tests, all pass (run on this session's code).

Registry: 5 new UNTESTED entries (`mood_min_runs`, `mood_horizons`, `absorption_fixed_systemic_pct`, `absorption_fixed_moderate_pct`, `absorption_tercile_rule`), `fit_hook` null, with source.

## Not done / Unverified
- Second-route check of the mood counts (125 runs; p_holds): Unverified, not recomputed independently.
- PCA row for 2026-11-04 not computed; history file not updated for 2026-11-04 or 2026-11-06 (live row only).
- 2026-11-05 absent from the state history (not a trading session in the store); no gap-fill logic beyond the snapshots.
- `vol` and `stop_trust` are null by design (no module, no definition).
