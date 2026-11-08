# PROTOCOL — Proxy-Outcome Study (predeclared criteria)
**Date:** 2026-09-21 · **attr:** attr-satmaps-proxy-outcome-20260921-203
**Study:** `tools/proxy_outcome_study.py` → `design/data/proxy_outcome_study.json`
**Ledger reference for:** EXP-BASE-RMV-V1, EXP-ACCUM-PROXY-V1, EXP-THRUST-PROXY-V1

This document is the **predeclared criteria reference** for the promotions recorded in the
experiment ledger. The criteria below were fixed in the study script **before it was run**; this
doc records them so the ledger's APPROVED events can cite them (V07 acceptance: an APPROVED entry
must reference predeclared criteria, never post-hoc reasoning).

## Declared population and horizons (fixed before the run)
- Cohort: the desk's frozen 32 (same names as the desk payload).
- Sessions: the canonical store's most recent 900 sessions (`PROXY_STUDY_SESSIONS`), ascending.
- Observation: every session i ≥ 25 with forward closes available; horizons **+1 / +3 / +10
  sessions**, close-to-close, percent.
- Baseline: all observations pooled across the cohort at the same horizons.
- Sample floor: **n ≥ 30** per band (the v11 floor, imported precedent).

## Declared formulas (exact, from the payload's proxy_formulas)
- atrp20 = mean(true range, 20 sessions) / close × 100
- rvol20 = volume / mean(volume, 20 sessions)
- coil = 100 × (1 − min(atrp20, 8) / 8); accum = 100 × min(rvol20, 3) / 3;
  thrust = 100 × min(max(c1, 0), 8) / 8; RMV = `compute_rmv` (v1 import, unmodified) on trailing
  60-session windows (declared approximation of the desk's own window).

## Declared bands and decision rule (fixed before the run)
- coil: ≥ 55 vs < 55 · accum: ≥ 45 vs < 45 · thrust: ≥ 50 vs < 50 · rmv: ≤ 10, (10, 15], > 15.
- Promotion is earned only where the band shows a **positive lift vs baseline at BOTH +3d and
  +10d** with n ≥ 30; a positive lift at one horizon only = EXPERIMENTAL retained / INSUFFICIENT
  recorded; no lift = INSUFFICIENT.

## Recorded outcome (attribute from the run, for reference — not part of the criteria)
n pooled = 21,318; baseline +3d 48.0% win. COIL ≥55: 47.3% (−0.7pp) → **INSUFFICIENT**.
ACCUM ≥45: 50.4% (+2.4pp) / +10d +2.8pp → **APPROVED**. THRUST ≥50: 55.2% (+7.2pp) / +10d +1.6pp
→ **APPROVED**, decay disclosed. RMV ≤10: 57.6% (+9.6pp) / +10d +3.6pp → **APPROVED** (ultra band
scoped; the ≤15 slice is mixed and not promoted).
