# V10 — Range Gauge, ADRMAX Thrust, Base Tightness: spec + fixtures + versioned experiments

Attribution-ID: attr-satmaps-v10-range-20260920-134
Date: 2026-09-20 · Node: V10 (P2) · Executor: GLM (ZCode) · Status: executor-complete

> **UPDATE 2026-09-20 (attr …-179):** the ADRMAX sensor was re-pinned to the owner-approved TV-parity spec (N=365 sessions incl. today, top decile of bullish-day ranges, percent of previous close; `ADRMAX_HISTORY=700` store load). The formula described below is the PRE-parity spec (N=20, points, top 25 pct) and is kept as the historical record. Current source of truth: `tools/v10_range_eval.py` docstring + `MODEL_WORK_LOG.jsonl` attr-satmaps-adrmax-parity-20260920-179.

## What shipped

`tools/v10_range_eval.py` — three independent sensors, each fully specified in the
file header (acceptance 1), each with its own numeric fixtures and its own seeded
experiment in the hash-chained ledger (acceptance 2):

- **RANGE_V1** — position within the trailing 20-session range
  `(close − min_low) / (max_high − min_low) × 100`; UPPER zone ≥ 70 (a position
  definition, never a prediction); degenerate span-0 windows → honest-None;
  missing high/low in-window → unavailable (no imputation); warmup < 25 sessions
  → unavailable.
- **THRUST_ADRMAX_V1** — the ADRMAX idea **to the author's stated intent**
  (FEATURE_MATRIX F11): top 25% of green-session (close > open) ranges over the
  20 completed sessions before today, one-sided projection anchored at today's
  low, `thrust_range = today_range > adrmax`. Evidence tag, not a gate.
- **BASE_RMV_V1** — v1's own `compute_rmv` imported unmodified (provenance:
  indicators/30_volatility/rmv.txt; ≤ 15 tight Stage II, ≤ 10 ultra-tight Stage I).

## The 1.5× ADR band — renamed (acceptance 2)

The old band (v1 `calculateADRMax`: a symmetric ±1.5×ADR20 envelope around close)
is **not reproduced** anywhere in the new sensors. In v1's UI it is honestly
renamed: chart price-line titles now read `ADR band ±X%`, and the doc comments
state plainly that it is a plain ADR band that was mis-named "ADRMax" — no
green-candle filter, no top-percentile, symmetric instead of one-sided. Function
and payload keys are unchanged (key renames belong to F14's single-source pass).

## Fixture → acceptance map (9/9 pass, standing harness check `v10.evidence_fixtures_pass`)

| Fixture | Case | Asserted |
|---|---|---|
| R1/R2 | close at top / bottom of range | pos 91.3 UPPER / 8.7 LOWER |
| R3 | perfectly flat window | span 0 → `range_pos` None (never 0/100 by fiat) |
| R4 | missing low | position None, sensor still available |
| R5 | short history | unavailable outright (warmup) |
| T1 | range-expansion day | **adrmax exactly 2.0** (top-3 of 12 green), thrust true, projection = low + 2.0 |
| T2 | quiet day vs same history | thrust false |
| B1 | sustained range decay | v1 RMV tight (rmv 0.0) |
| B2 | expanding ranges | not tight (rmv 52.1) |

Fixture note, disclosed: B1 initially failed twice — a linear shrink bottoms at
RMV 17.6 and a flat tail gives ratio exactly 1.0 (RMV 50.0), because RMV measures
today against the *recent peak*; the fixture now uses sustained geometric decay,
which is the shape the formula actually rewards. This is the formula's real
behavior, pinned, not a test bent to pass.

## Versioned experiments (acceptance 2/3)

Seeded into the hash-chained ledger (now 7 entries, chain valid, 0 problems):
`EXP-RANGE-V1`, `EXP-THRUST-ADRMAX-V1`, `EXP-BASE-RMV-V1` — all EXPERIMENTAL.
Nothing here is wired as a production influence (acceptance 3).

## Live run (frozen 32)

32 scored · 23 UPPER · 5 thrust days (incl. SANSERA adrmax ₹222.70, GCSL, WELENT)
· 1 tight base. One-command rerun: `py tools/v10_range_eval.py`.

## Verification

- `node tools/verify_rts_game.cjs` → **checks: 158, failed: 0** (157 + v10)
- `node tools/verify_rts_states.cjs` → 8/8 pass
- `py tools/experiment_ledger.py validate` → chain true, 0 problems

## Not done / open

- Threshold calibration (UPPER zone bar, thrust-tag follow-through value) rides
  V11's outcome composites — named in the ledger decision notes, not silently owed.
- v1 key renames (`adrmax` payload key etc.) deliberately deferred to F14.

## Honesty

Certain: fixture values, live aggregates, harness counts (reproducible via cited
commands). Likely: RMV peak-relative reading of B1's history. Unverified: none
within this slice; the ADRMAX green/top-percentile semantics trace to the
author's *stated* intent (FEATURE_MATRIX F11), not to verified source code —
the script is closed-source, and the report claims fidelity to the description,
which is all F11 asks.
