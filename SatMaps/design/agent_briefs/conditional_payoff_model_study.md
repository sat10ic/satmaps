CONDITIONAL PAYOFF MODEL STUDY ("polymorphic engine", ranker only). Queued: launch only after the presence-pullback study reports (owner decision 2026-10-31). Deliverables: `tools/testlab/study_payoff_model.py`, `tools/testlab/test_study_payoff_model.py`, `design/data/payoff_model/{prereg.json,results.json}`, report `design/PAYOFF_MODEL_STUDY_2026-10-31.md`. Exploratory; no production or registry change.

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps (Windows). Python C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe; pytest `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_pm`. RAM ~15 GB shared: stream / downcast to float32; reuse the pool cache.

## Goal
For each candidate stock-day, estimate the probabilities of three outcomes — **target before stop**, **stop first**, **timeout** — given everything known at the close, and test whether ranking candidates by the model's expected net R beats the simple rules on months the model never saw. This is the conditional ("polymorphic") engine: one model sharing evidence across regimes, themes, catalysts and footprints instead of thousands of separately tested cells (Phase D: 14,280 cells, 0 survivors).

## Data (reuse, do not rebuild)
- `tools/testlab/study_candidates.py` pool + its pool cache (scratchpad `pool.npz` if still present; else rebuild with its `--pool-cache` option): ~209,523 liquid stock-days × entry/exit combos over 250 sessions to 2026-10-27, with the vectorised footprint (dvz, tz, LS, DCR, ADR) proven equal to the scalar code.
- Features as of the close only: footprint z-scores and class, the 10 presence flags + count, features.py fields (rsi2, consecDown, coil3Adr, nr7, insideDay, pocketPivot, volumeZ, rs21/rs63, ddr20Excess, wickNoise, clenowSlopeR2, fip63, max20Adr, ivol20, sas10, stockEr15, stepAsymmetry, ibor, floatVelocity), regime state + days since flush, market ER15 / chopState, breadth, liquidity tier, F&O flag, theme follow-through and theme-leader rank (from the factor_ic definitions), results-in-1..3 and filed-today flags (board-meeting window from 2025-12-31 only; mark missing before).
- Labels: for a fixed entry/exit policy — **E2 next open, stop entry − 1.0 ADR, target + 1.5 ADR, timeout close of day 3** (primary) and **target + 2.0 ADR / day 5** (secondary): outcome ∈ {TARGET, STOP, TIMEOUT} with net R after `tier_costs`. Same-bar target+stop → STOP. Gap through stop → open.

## Pre-registration (write `prereg.json` + sha256 BEFORE any model is fit)
- Model: gradient-boosted trees (LightGBM if installed, else sklearn HistGradientBoostingClassifier), multiclass, monotonic constraints none, max_depth ≤ 4, min_samples_leaf ≥ 200, ≤ 300 trees, early stopping on the inner validation fold. Baseline models: (a) multinomial logistic on 10 hand-picked features; (b) the presence exception count alone; (c) WASHOUT rule membership; (d) random.
- Validation: **purged walk-forward by month** — train on all months before m (minimum 4 months), purge 5 sessions before m, test on month m; repeat to the last complete month. Never shuffle across time. Normalisers fit on train only.
- Decision rule evaluated: each test day, take the top-K (K = 5 and 10) candidates by expected net R = P(T)·target_R − P(S)·1 + P(TO)·E[timeout R | train]; report their realised net R. Also a "trade only if expected net R > 0.10" variant.
- Metrics: realised mean net R of top-K vs baselines (absolute, with a date-and-stock clustered bootstrap CI); calibration (reliability table of predicted P(T) deciles vs realised); log-loss vs baselines; per-month table; feature importance (permutation on test folds) and the top 10 two-way interactions (SHAP if installed, else permutation pairs) — reported as **descriptive**, not as new rules.
- Verdict (fixed now): "CONDITIONAL EDGE (exploratory)" only if top-K mean net R CI-low > 0 across walk-forward test months AND beats every baseline AND ≥ 60% of test months positive; otherwise "NO CONDITIONAL EDGE SEEN" or "BEATS BASELINES, NOT PROFITABLE".

## Tests
No-look-ahead on features and labels (append future bars → features at t unchanged; labels only use bars > t); the walk-forward splitter never lets a training row's label window overlap the test month (purge); prereg written before fitting (runner refuses otherwise); expected-R arithmetic hand-checked.

## Report (≤ 1,500 words)
Window and data coverage; per-month walk-forward table; top-K vs baselines (absolute net R, CI); calibration table; what the model leans on (importances + interactions, plain English); 3-line answer: does a conditional model find tradable situations a simple rule misses — yes / no / not yet. Never write PROVEN. Markers Certain / Likely / Unverified.

## Hard rules
Edit only the 4 deliverable paths (+ a MODEL_WORK_LOG.jsonl record). Do not modify study_candidates.py, snipe_ledger.py, presence.py, web/src, tools/feeds/. No git, no .env, no network. If LightGBM/SHAP are not installed, do NOT pip install without saying so — use sklearn and permutation importance.

Final reply ≤ 250 words: walk-forward table condensed, top-K vs baselines, calibration summary, top 5 features/interactions in plain words, verdict, runtime, prereg hash.
