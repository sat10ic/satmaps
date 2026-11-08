# PROTOCOL — Family-Rule Calibration Study (predeclared criteria)
**Date:** 2026-09-21 · **attr:** attr-satmaps-family-study-20260921-206
**Study:** `tools/family_rule_study.py` → `design/data/family_rule_study.json`
**Ledger reference for:** EXP-FAMILY-RULE-V1

The desk declares the candidate-family rule but labels it "declared, uncalibrated prototype rule
— no scorecard run-id. Calibrating the thresholds is V08-V11 work." This study runs that
calibration. Criteria fixed before the run:

## Declared population
All EQ symbols in `data/bhavcopy`, sessions 2024-01-01 … 2026-08-25, with a computable
observation at the session. Outcomes: forward +3 / +10 sessions, close-to-close, percent.
Baseline = all pooled observations at the same horizons.

## Declared conditions (ported exactly where computable)
- `rvol20 = volume / mean(volume, 20)` ≥ 1.2
- `above200 = close > SMA200`
- `rs63_pp = (close/close[-64]−1)×100 − median(universe same)` ; `rs63_pctile` = the day's rank
  percentile of rs63_pp within the full EQ universe (0–100)
- `accel5 = (c21 − past_c20)`, c21 = 21-session compound return here, past_c20 = **20**-session
  compound return measured 5 sessions ago (the build_theme_matrix rs_accel_5d formula; the
  market-median term cancels)
- `fresh = (young OR accel5 > 0) AND rvol20 ≥ 1.2` · `proven = above200 AND rs63_pctile ≥ 90 AND
  −15 ≤ dist_hi ≤ −10`
- **Declared deviations (never silent):** (a) `young` = the symbol's sessions seen since
  2022-06-01 < 253 AND its first appearance is after 2022-06-30 — an approximation of the store's
  `hist_sessions < 253` (symbols present on day one are conservatively NOT young);
  (b) the `IPO_SETUP in setups` disjunct is not replicable from these stores — the study tests
  the (young OR accel5) subset and says so; (c) `dist_hi` is proxied as close versus the trailing
  60-session high (declared approximation of the store's base-pivot distance).

## Declared decision rule
- Sample floor **n ≥ 30** per arm.
- A family **carries signal** iff its member arm beats the pooled baseline on **both +3d and
  +10d** (win rate, with mean direction agreeing) at n ≥ 30. The study reports every arm it
  measures, including the individual conditions, and the direction actually found.
- Membership remains an **evidence tag, never a gate** (the desk's existing contract) — this
  study can change the STATUS COPY, never the selection rule.

## Recorded outcome (reference — not part of the criteria)
See `design/data/family_rule_study.json`; the ledger decision note quotes it.
