# SOURCE ASSESSMENT — The Quant Science script family (24 scripts) for SatMaps

Attribution-ID: attr-satmaps-tqs-assessment-20260921-156
Date: 2026-09-21 · Author: GLM-5.3-Flash (ZCode) · Method: all 24 pages fetched live;
16 of 24 are OPEN-SOURCE and were read at code level (Pine v6/v5 source captured);
1 invite-only (description-only, marked); every verdict below distinguishes
code-verified facts from author claims. Owner directive: proper study, no shortcuts;
context = swing + occasional intraday equity (NSE/India), as support to the desk.

## Family A — the ML cluster (6 scripts)

1. **XGBoostMini (library)** — OPEN. A genuine gradient-boosted binary classifier in
   424 lines of pure Pine: logistic-loss gradients, quantile pre-binning, row/column
   subsampling, holdout validation with early stopping and rollback to the best tree
   count. No jdehorty imports — self-contained. **This is the mechanically strongest
   artifact in the whole set.**
2. **XGBoost Mini Strategy** — OPEN. Uses (1) with 6 features (RSI, EMA-distance, ROC,
   ATR%, volume ratio, stochastic), retrains every 50 bars on a **50-sample window
   with 3 trees**, label = forward 2-bar sign. Statistically a toy (50 training
   samples), non-deterministic (`math.random` subsampling), and the author's own
   disclaimer says "research purposes… not ready for live deployment."
3. **Advanced kNN Dip Pattern** — OPEN. Dip detection + 4 candle-anatomy features fed
   to their kNN library; **label = 1-bar contemporaneous direction** (`close > close[1]`
   on the labeled bar) — a contemporaneous label, not predictive. Crypto-framed.
4. **Bias Detector Terminal** — OPEN. Day-of-week bullish/bearish win rates; daily
   chart enforced by code. Calendar-effect stats: cheap to grade, famously fragile prior.
5. **kNNLorentzianMachineLearning (library)** — OPEN. Their kNN engine: the SAME
   Lorentzian distance we use, min-max normalization (identical to our declared
   primitive), and a **zero-leakage loop that excludes the current bar** — cleaner than
   jdehorty's original (which includes the self-neighbor) and cleaner than our
   faithful port in exactly one respect. Confidence = neighbor up-fraction.
6. **k-NN Lorentzian Supervised Learning** — OPEN. **The family's signature pathology,
   confirmed again in a second author's code**: description claims forward prediction
   ("rise or fall in 2 candles"); the code trains on `close[10] > close` — the
   TRAILING 10-bar direction — and the description's feature names don't match the
   code's actual features. Same trailing-label finding as our jdehorty PDF read,
   independently reproduced.

## Family B — regime/statistics (4)

7+8. **Return Dispersion Matrix (+ Strategy)** — OPEN. 1-lag autocorrelation quadrants
   (prev-return × current-return), dominant-quadrant regime → conditional strategy:
   Q1 trend-follow, Q2 mean-revert, Q3/Q4 stand down. The strategy's hardcoded
   TP5%/SL15% is poor; **the adoptable idea is regime-conditional strategy switching by
   autocorrelation quadrant** — philosophically our H3/regime-era grading, as a
   per-symbol sensor instead of market-wide.
9. **GARCH Volatility Estimation** — OPEN. A real GARCH(1,1): grid-search MLE over
   (α, β, ν), EWMA backcast, Student-t innovations, persistence + half-life table,
  h-step forecast. Volatility only, no direction. Honest engineering (confirmed-bars
   fitting, no intrabar refit); the intraday annualization factor is crypto-calibrated
   (24×365 — wrong for NSE session assets, fix at adoption).
10. **Bias Detector** — see 4.

## Family C — forecasting/probability (5)

11. **Autocorrelation Price Forecasting** — OPEN. Correlates price *levels* (not
    returns) with their own lags — structurally near-1 on unit-root series; the
    "forecast" re-anchors to each bar's close. **Meaningless as signal. Skip.**
12. **Trend Forecasting** — OPEN, and broken: the declared period input is never used,
    and a v5 integer-division bug means the "probability" can only render 0 or 100.
    **Skip.**
13. **Price Scenarios** — OPEN. Up/down bar-count probability with contrarian band
    coloring; flickers intrabar (no confirmed-bar guard). Thin, but adjacent to (15).
14. **Quantitative Price Forecasting** — OPEN. The best idea in the family: **frozen
    target cycles** — at cycle start, fix targets close±X%, then tally over history
    whether up-target / down-target / expiry hit first, as an explicit percentage
    table. Declared non-repainting by construction (targets frozen at cycle start).
    Daily + 1H only (description-vs-code mismatches noted). **The empirical
    conditional-probability pattern is adoptable as an evidence sensor.**
15. **Premium Linear Regression** — OPEN. linreg ± average-deviation bands, MTF.
    We already emit distance-from-mean fields. Skip.

## Family D — grid trading (5: Hulk V2, Grid Spot V2, Rocket, Grid Indicator, Mean-Reverse [invite-only])

All OPEN except Mean-Reverse (invite-only; description-only). Verified: fixed
10-level ladders with geometric sizing, basket exits, and in Rocket's case a literal
`runtime.error("BANKRUPTCY")` when the martingale sizing math goes under. **Skip the
family for NSE equity**: (a) grids harvest range oscillation with no directional
claim — the opposite of our evidence-first charter; (b) NSE delivery round-trip costs
(STT + charges ≈ 0.2–0.3%) eat 0.5–0.6% grid steps alive; (c) no automation without
the parked V95 broker lane; (d) our entry ladders already render the only useful
kernel (a declared accumulation ladder). Code red flags noted: an always-true entry
gate (Grid Spot V2), stale descriptions contradicting current code (Hulk).

## Family E — portfolio/visualization (3)

22. **Master Portfolio Lab PRO** — portfolio equity simulator with an arithmetic-
    return bug (sums % instead of compounding). Disqualified as reference. Skip.
23. **Chart Box Session** — intraday session-range boxes, intraday-only by code.
    The opening-range concept is legitimate for the occasional-intraday lane, but
    that lane is V95-parked. Park with it.
24. **Ratio To Average** — distance-from-mean histogram; our dist_hi/dist_pivot
    fields already carry it. Skip.

## On "jev" (jdehorty)

**None of these scripts import jdehorty libraries** — The Quant Science ships their
own two libraries (XGBoostMini, kNNLorentzianMachineLearning). jdehorty's relevance
remains what it already was: our Lorentzian lane ported his distance/label semantics
and his trailing-label pathology is independently confirmed here by script #6.

## Merged-together assessment

Individually the scripts are thin (two broken, one buggy, one meaningless, one
invite-only, five cost-prohibited grids). The merges that are actually worth
something all merge **into our desk**, not with each other:

- **M1 — empirical-probability sensor** (from 13/14/7): frozen-target conditional
  hit-rate tallies as a T2 evidence tag ("in this state, up-target hit X% of N
  cycles"). Gradeable under our protocol; matches the evidence-tag charter exactly.
- **M2 — their zero-leakage kNN selection as an engine arm** (from 5): removes the
  self-neighbor quirk from our faithful port; gradeable as another arm of the
  existing protocol (the Part 3b/4 harness runs it as-is).
- **M3 — XGBoostMini port as the ML-v2 arm** (from 1): the library is pure math and
  portable to Python without new dependencies (with a fixed RNG seed for the
  subsampling, restoring determinism their Pine loses). Graded identically. Given
  Parts 3b/4, the honest prior is INSUFFICIENT — the value is the graded answer.
- **M4 — GARCH(1,1) conditional volatility** (from 9): a real upgrade candidate for
  stop-width and sizing context (T2 display; sizing influence stays V91-gated).
  NSE-calibrated annualization at adoption.
- **M5 — regime-conditional per-symbol switching** (from 7/8): maps to our existing
  H3/regime-era machinery; adopt as a per-symbol autocorrelation-quadrant evidence
  tag, not a strategy switch.

## Adoption shortlist (pre-registration ready, awaiting owner go)

| # | item | grade vehicle | prior |
|---|---|---|---|
| M1 | cycle hit-rate evidence tag | Protocol V2 arm | thin but novel |
| M2 | zero-leakage selection arm | Protocol V2 arm | engine-hygiene |
| M3 | XGBoostMini python port | Protocol V2 arm | INSUFFICIENT likely |
| M4 | GARCH vol context | T2 context field (not graded — no directional claim) | sound math |
| M5 | autocorr-quadrant tag | Protocol V2 arm | weak-moderate |

Skip list with reasons: 11, 12, 15, 22, 24 (broken/redundant/meaningless); family D
(5 scripts — NSE cost + philosophy); 23 (V95-parked); 10 (buggy toy); 2 (toy training
regime — but its library (1) is the M3 port source); 3 (contemporaneous label); 4
(fragile prior — optional cheap grade if the owner wants calendar effects tested).

## Honesty

Certain: every "OPEN" script's algorithm summary above is from captured source (three
independent agents, live fetches, code quoted); the invite-only one is description-
only and marked. Likely: the statistical criticisms of 3/11/12 (label semantics,
unit-root correlation, division bug) are code readings, not executions. Unverified:
none of these have been graded on our data — no performance claims are made or
imported from their pages; TradingView backtest stats on the pages were ignored by
policy (author-run, no protocol).
