# PROTOCOL — Lorentzian vs deterministic setups, regime-targeted (frozen)

Attribution-ID: attr-satmaps-lorentzian-protocol-20260920-150
Date frozen: 2026-09-20 · Executor: GLM-5.3-Flash (ZCode) · Node: Part 3 of the
Lorentzian build · Spec: `SPEC_LORENTZIAN_20260920_glm.md` (incl. Amendment 1)
Committed BEFORE any graded run. Post-results changes force a V07 rerun.

## Question

Three-way, per regime era: do the **deterministic setups**, the **Lorentzian analog
classifier**, or their conjunction carry forward-direction information on NSE EOD data —
and does the classifier add anything on days the deterministic stack is silent?

## Data

- Primary: `manas.db daily_prices` (2021-07-12 → 2026-09-10, 4,031 symbols, delivery_qty
  present). Regime eras: `regime_snapshots.market_mode` PIT rows (SELECTIVE / DEFENSIVE /
  NO_TRADE). Recorded-setup ground truth: `outcomes` (14 months, 19 setups).
- Cocktail lens (8 declared names): SUZLON, M&MFIN, TTML, RPOWER, DIXON, COFORGE,
  NETWEB, IREDA (+ HAL as a data-quality probe, excluded from headline verdicts).
- The 16.2y bhavcopy corpus is NOT in this protocol; it is a separate ingest arm.

## Deterministic setups (recomputed, OHLCV-only, all by import or declared formula)

1. **Pocket pivot** — `compute_pocket_pivot` (v1, by import).
2. **Tight-coil breakout** — RMV ≤ 15 AND close ≥ rolling 20-session high.
3. **Donchian-20 breakout** — close ≥ prior 20-session high (excluding today).
4. **Thrust day** — V10 `adrmax_thrust` (ADRMAX breach).
5. **Gap-up-hold** — open ≥ prev_close × 1.03 AND close ≥ open.
The recorded `outcomes` table (their `forward_return_pct` / `forward_r`) is joined in
the overlap window as ground-truth calibration of (1)-(5) where setup names align.

## Classifier arms (from the frozen SPEC)

Defaults: HOUSE-V1 features, Lorentzian distance, APPROX selection, k=8, trailing label.
Ablations pre-declared: FUTURE label · EUCLIDEAN · EXACT selection · PINE features.
Filters: regime ≠ BEAR for longs; RMV ≤ 50; above200 when present. Long-only primary
(§9.2.3); exec-lag arm (entry T+1 close → outcome T+5) reported beside the source basis.

## Event + censoring rules (SPEC 9.2, binding)

- Forecast at T requires ≥ 60 prior sessions; features from data ≤ T only.
- Censored sessions (excluded as neighbors AND as scored events): |1-day move| > 20%
  (suspected corp action), high == low (circuit lock), ADTV20 < ₹1 crore.
- Outcome for a forecast at T: `sign(close[T+4] − close[T])` (source basis) and
  `sign(close[T+5] − close[T+1])` (exec-lag); forecasts with T+4 beyond the store are
  unscored.

## Cells, denominators, verdicts (the cross-tab lesson, institutionalized)

Every reported cell carries: n, hit-rate, mean forward return, **the era's base rate
(unconditional up-fraction of scored events in that regime era), and the lift (hit −
base)**. Cells: per era × {det-any, cls-up, cls-down, cls-neutral, det+cls-up,
det-only-up, cls-only-up}. Headline comparisons:

- H-A: deterministic setups lift over base, per era.
- H-B: classifier-up lift over base, per era (primary verdict target).
- H-C: cls-up lift on det-silent days vs det days (the complementarity test, same era,
  same window — minimum 30 events per cell else INSUFFICIENT).
- H-D: HOUSE vs PINE features; TRAILING vs FUTURE labels.

Uncertainty: bootstrap 95% CI (seed 42, 1000 resamples) on hit-minus-base for the
headline cells. Verdict per era and pooled: APPROVED (CI floor > 0), REJECTED (CI
ceiling < 0), INSUFFICIENT otherwise. Floor: ≥ 100 scored events per verdict. No
threshold may be tuned after results (SPEC 9.1.2).

## Compute plan

`rmv_series` (vectorized mirror of the frozen `compute_rmv`, equality-fixture vs the
imported function at sample points) powers COIL/RMV at walk-forward scale. Cocktail
runs full features; a 200-symbol stratified sample extends pooled arms if the cocktail
verdicts are not INSUFFICIENT-by-floor.

## Honesty

Certain: protocol matches the owner's directives (regime-targeted, deterministic-vs-
classifier, no blanket pooling, cocktail lens) and the SPEC. Assumption: market_mode
rows are PIT-correct as stored (they are dated snapshot rows; not independently audited).
Unverified: no results exist yet — by design of a frozen protocol.
