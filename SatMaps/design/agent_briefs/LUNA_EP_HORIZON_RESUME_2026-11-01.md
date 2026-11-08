# EP horizon backend — persisted-only export validation

Attribution-ID: attr-satmaps-luna-ep-horizon-20261101-001

Executor: gpt-6-luna, Codex desktop subagent, host_verified by dispatch configuration.

Changed: `web/tools/build_ep.py`, new `web/tools/ep_study.py`, new `web/tools/test_ep_study.py`.

The backend adds `study.ladder` while retaining legacy study construction. It groups EP/dEP by exact-date persisted router state, gap bucket and shape; missing state history is explicit. It supports next-open and day-1-high-touch entries and horizons D1/D3/D5/D10/D20/D60 from the actual fill. dEP is anchored at its first eligible formation close rather than backdated to the original event. Per-horizon available samples, split-scale exclusions and immature observations are tracked. The high-touch convention explicitly lacks a historical tick increment; it does not establish exact above-high order execution.

After the executor stopped, parent review corrected the ADR target to use signal-day ADR in rupees and added a gap-entry regression. The canonical `adr.py` definition is mean prior-20-bar high-minus-low divided by signal-day close; rebasing that percentage to a gapped entry changes the intended rupee range. This parent change has separate attribution below.

Parent ran the final combined EP/testkit suite: **110 passed** (six EP tests and 104 testkit tests). Parent independently recomputed ADR, D1/D5 returns, D1/D5 MFE and target-before-close-stop checks from raw parquet for LTTS 2026-10-21, HBLENGINE 2026-10-16 and TARIL 2026-10-14. Evidence: `PARENT_EP_THREE_EVENT_CHECK_2026-11-01.json`. Those checks establish arithmetic, not independent event eligibility.

## Follow-up export and router coverage decision

The persisted-only router policy is enforced in `web/tools/ep_study.py`: cache inputs are ignored, and absent exact-date files stay `UNKNOWN_HISTORY`. The 2026-11-01 export rebuilt through `web/tools/build_ep.py` and wrote `web/public/data/ep.json` with additive `study.ladder`; legacy top-level keys and `study.all`, `study.rows`, `study.sessions`, `study.from_`, and `study.to` remain present. Exported ladder has 120 cells, horizons D1/D3/D5/D10/D20/D60, and full per-cell/per-horizon sample counts.

Export window: 2024-05-29 through 2026-10-30. EP candidate count is 705; dEP candidate count is 504. Exact persisted state coverage is only three candidate placements: two EP and one dEP in CHOPPY; the other 1,206 placements are UNKNOWN_HISTORY. EP fills: 703 next-open and 482 day-1-high-touch; dEP fills: 503 next-open and 232 day-1-high-touch. The day-1-high-touch rule has no tick increment and is not exact above-high execution. Split-scale check flagged 37 candidates; per-horizon counts separately report exclusions and immature bars. This is a valid sparse-history export, not evidence that router-state-conditioned outcomes are adequately sampled.

Cache provenance remains unresolved. `tools/testlab/polykit/r5_states.py` explains the 400-session chunk recompute: `market_state` only loads 700 frames and the initial whole-pass left 617 sessions UNKNOWN. Audit `design/data/polykit/states_extend_r5.json` reports 194/802 combined overlap disagreements; review split is 9 router + 191 phase, plus 372 days-since-flush differences. The sampled 2022-09-26–2022-10-03 records show router UNKNOWN on both sides while phase changes from UNKNOWN to FLUSH/FAILED_RALLY. Old cache first usable W3 day is 2024-02-06; candidate has earlier warm-up from a chunk ending 2024-03-15. Index feed begins 2023-11-01, so early candidate FAILED_RALLY can be generated with missing index close/EMA. Audit `saved_to` says `states_cache.json` while `_states_r5_run.log` says candidate; current `r5_states.py` saves candidate when disagreements exist. Cache agreement remains excluded from primary cells pending owner resolution and input provenance validation.

Validation run: targeted `test_ep_study.py` passed (7 passed), including a persisted-only/cache-exclusion regression. Full producer rebuilt and JSON parsed; legacy keys, 120 cells, all six horizon slots, explicit UNKNOWN_HISTORY, and per-cell denominator identity (`n_filled + unfilled_n + missing_fill_n = n_candidates`) were checked for both entry modes. Parent independently raw-bar recomputed three events as recorded above; that validates arithmetic only, not event eligibility. Existing parent ADR correction uses signal-day ADR rupees. No independent dEP eligibility audit, UI/screenshot acceptance, IPO ladder, cache-derived router coverage, or holdout validation was performed. The period is spent historical data; no holdout claim or strategy promotion follows.

Frontend contract: `study.ladder.cells[]` uses `{cohort, router_state, gap_bucket, shape, n_candidates, candidate_dates, day2_open, day2_high_touch}`. Each mode has `n_filled`, `unfilled_n`, optional `trigger_basis`, and `horizons`; each horizon has `{n, median_return_pct, win_pct, median_mfe_pct, plus_2adr_before_low_close_pct, target_n, target_stopped_n, target_unknown_adr_n, scale_break_excluded_n, not_mature_n}`. Keep low-N presentation on the frontend; backend preserves all cells and n values.

Attribution-ID: attr-satmaps-parent-ep-target-review-20261101-001

Parent reviewer: gpt-6.1-sol, Codex desktop, host_verified from session model metadata. Scope: ADR target correction and gap regression only, plus independent raw-bar verification. Live trade sizing and selection are unchanged.
