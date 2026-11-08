# PE study backend continuation — 2026-11-02

Attribution-ID: attr-satmaps-luna-pe-studies-continue-20261102-001

## Scope and identity

Executor: gpt-6-luna, host_verified, Codex desktop. Backend-only. No UI, shared ledger, or full nightly run.

## Changes

- `web/tools/build_ipo.py`: default CLI now runs the existing IPO producer followed by `main_study_only()`. `--study-only` remains available. The study path is after the legacy writer, so a study exception exits nonzero and cannot leave an older ladder silently attached to the new IPO file. `web/tools/refresh_all.py` invokes `build_ipo.py` without arguments via its checked subprocess runner; nonzero exit raises and fails that step.
- `web/tools/test_ipo_study.py`: added a dispatch regression proving legacy build then study order and study-error propagation.
- Earlier in this task, these backend files and exports were also updated: `web/tools/ipo_study.py`, `web/tools/ep_study.py`, `web/tools/test_ep_study.py`, `web/public/data/ipo.json`, and `web/public/data/ep.json`.

## Verification

- `C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe -m pytest -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_luna_studies_dispatch_1102 web/tools/test_ipo_study.py web/tools/test_ep_study.py` — **18 passed**.
- The full `build_ipo.py` main and `refresh_all.py` were not run. The bounded `--study-only` IPO export succeeded earlier; default-path integration is verified by dispatch test and refresh runner source contract, not by a full nightly execution.
- Latest `ep.json` was produced by the full `build_ep.py` run. Ladder has 120 cells and 705 price-pattern events; event provenance counts are EP 166, Thrust 144, Unknown 395. Across all cells, day2-open partitions 1,203 filled + 0 unfilled + 3 missing fill + 3 execution evidence missing = 1,209 candidates. Day2-high-touch partitions 712 + 492 + 3 + 2 = 1,209. Legacy EP blocks remain present.
- Latest `ipo.json` has 239 reference rows, all 239 exact identity joins, and 192 ladder cells. Its raw CSV hash is `f04c04b0a0eed7906a0f5cffa32e15a0a2c8e5c38917098b16913ba797563f5e`; listing coverage is 144 observed listing-day bars, 91 missing listing-day bars, and 4 missing price histories. There are 20,373 signal attempts. With cooldown 0, these are repeated/correlated observations, not independent events.
- IPO mode outcome partition totals: 1,171 filled + 19,022 unfilled + 178 missing fill + 2 execution evidence missing = 20,373 attempts. Only 177 attempts have persisted router state (CHOPPY); 20,196 are `UNKNOWN_HISTORY`.
- Legacy `ipo.json` blocks remain: `_meta`, `adrDefinition`, `classRules`, `cohort`, `counts`, `history`, `items`, `nseListAsOf`, `rsBench`, `rules`, `session`, `sources`, and `windowFrom`; `study.ladder` is additive.

## Independent raw-bar checks

Recomputed from canonical daily parquet bars without importing the IPO study helper; these verify entry and return arithmetic, not eligibility or cohort completeness. D3 counts fill session as day 1.

| Symbol / signal | Fill / entry | D3 close return | D3 MFE | +2 ADR target | Target / stop |
|---|---|---:|---:|---:|---|
| STEAMHOUSE, base 2026-10-16 | 2026-10-19 / 133.33 | -3.2851% | 2.1301% | 148.6383 | no / no |
| ARCIL, initial-high 2026-10-09 | 2026-10-12 / 153.54 | -7.2098% | 1.9930% | 171.8457 | no / yes |
| PRASOLCHEM, base 2026-10-08 | 2026-10-09 / 914.90 | -11.6188% | 1.9893% | 1035.2134 | no / no |

Each fill bar had positive volume and was not all-OHLC locked. EP raw recomputation checks remain the three parent-selected samples documented in the existing handover: LTTS, HBLENGINE, TARIL; values were checked against raw bars and EP output.

## Limits

- IPO reference cohort is retrospective, not point-in-time certified or a complete IPO universe. Identity rows were first seen 2026-10-31 and carry replay label `counterfactual with today's identity file`; missing listing-day bars and missing price histories remain counted, not dropped.
- Persisted router history only: IPO has 177 state-known attempts and 20,196 `UNKNOWN_HISTORY`; no cache agreement is promoted. IPO class is the existing signal-day evaluator output and is not benchmark-conditioned because no verified as-of index mapping was wired into this study.
- Daily OHLCV cannot establish queue position or intraday order sequence; volume and locked-bar checks reduce false fill claims but do not certify execution. Trigger tick increments are unavailable; initial-high uses its existing recorded level.
- EP event cohort includes all 705 EP-shaped price events; provenance is not equivalent to 705 confirmed earnings catalysts.
- No trading selection/sizing rule, performance promotion, holdout claim, or UI change was made.
