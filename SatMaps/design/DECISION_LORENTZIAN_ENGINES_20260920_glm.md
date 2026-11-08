# DECISION — Lorentzian engines: keep glm, archive Kimi lane; data reality + test cocktail

Attribution-ID: attr-satmaps-lorentzian-takeover-20260920-149
Date: 2026-09-20 · Decision by owner directive ("take over… archive the worse one, go
ahead with the better one") · Executor: GLM-5.3-Flash (ZCode)

## Decision

**Engine of record: `tools/lorentzian_*_glm.py`.** Reasons: verbatim-faithful mechanism
(the source's path-dependent ANN, quirk-pinned by fixtures), single-source house features
(real V08/V09/V10 sensors incl. delivery), frozen normalization + NSE censoring layer,
pre-registered 32-arm protocol. The Kimi lane's engine is a clean exact-kNN that no longer
reproduces the source's diversity trick, used proxy features (ATR5/ATR20 as "rmv",
rvol20 as "reactor" — dropping delivery), deferred normalization (their first backtest
ran with dist_hi dominating the distance), and no verdict protocol.

**Archived (preserved, not deleted): `ml/archive_kimi_20260920/`** — their engine,
backtests, tests, cross-sectional script, USIC cross-tab, votes CSVs, run outputs.
Owner-released takeover; nothing deleted.

**Absorbed from their lane into Part 3 (credited):** the `manas.db` data loader pattern
(daily_prices 2021-07→2026-09, 4,031 symbols — richer than my canonical 253-session
store), `regime_snapshots.market_mode` as the PIT regime eras (DEFENSIVE 149 /
NO_TRADE 147 / SELECTIVE 975 sessions), cross-sectional corpus as a declared arm,
NeighborHit provenance for T2 drill-down, votes-CSV export.

## Data reality (correcting the 16y assumption)

- `manas.db daily_prices`: **5.2 years** (2021-07-12 → 2026-09-10), 4,031 symbols,
  delivery_qty present. This is the primary graded store.
- `data/bhavcopy/`: **4,048 daily CM files ≈ 16.2 years** (raw NSE CSVs, back to ~2010).
  The true 16y corpus — usable via a separate streaming ingest job if a deeper arm is
  ever wanted; NOT ingested for the first graded run.
- `outcomes` table: 14 months of recorded deterministic-setup results (19 setups,
  28,824 rows, forward_return_pct + forward_r) — direct comparison material in the
  overlap window.
- HAL appears in daily_prices only from 2024-09 despite trading earlier → a store
  data-quality probe kept in the cocktail.
- No |single-day| > 19% moves anywhere in daily_prices → its prices appear adjusted or
  CA-filtered at ingest; the corp-action censor stays (it guards the bhavcopy arm and
  any store that does contain raw prints).

## Test cocktail (owner-directed; archetype-picked from live data)

| archetype | names | what it stresses |
|---|---|---|
| the eye-opener | **SUZLON** (5.3→84.7→? parabolic, 16 locks) | classifier chasing a parabola; round-trip discipline |
| circuit-locks | **M&MFIN** (81 locks), **TTML** (70), **RPOWER** (29) | censoring rules under zero-discovery tape |
| compounder | **DIXON** | deterministic-friendly trending name |
| largecap chop | **COFORGE** | regime whipsaw; the USIC-neutral-dominant name |
| young IPO | **NETWEB** (2023 listing, 8 locks) | thin-history warmup edge |
| youngest | **ETERNAL** (309 sessions) | minimum-history boundary |
| cyclic round-trip | **IREDA** (10 locks) | post- Listing boom-bust |
| data-quality probe | **HAL** (store gap 2024-09) | ingest-gap honesty |

Pooled arms still run across ALL 4,031 symbols where compute-cheap; the cocktail is the
targeted lens, not the whole sample.

## Grading design (Part 3, frozen with this note)

- Regime eras: `regime_snapshots.market_mode` PIT rows (SELECTIVE / DEFENSIVE /
  NO_TRADE) + `breadth_daily` for shape; every headline metric reported per era —
  no blanket multi-year pooling without the per-era split (owner directive).
- Deterministic baseline: OHLCV-computable setups recomputed over the full store
  (pocket pivot; tight-coil breakout via RMV≤15 + 20d-high; Donchian-20; thrust day
  per V10 ADRMAX; gap-up-hold) PLUS the recorded `outcomes` rows in the overlap window
  as ground truth. The question is three-way: deterministic vs classifier vs both,
  per era, with base-rate denominators per cell (the cross-tab lesson).
- All SPEC 9.2 censoring (corp-action, circuit locks, liquidity, surveillance) +
  long-only primary + exec-lag arm. Verdicts APPROVED/REJECTED/INSUFFICIENT per the
  V11 pattern; `EXP-LORENTZIAN-V1` stays EXPERIMENTAL.

## Honesty

Certain: file moves, table spans, cocktail traits (queried live). Likely: the
daily_prices adjustment observation needs one known-CA name to confirm. Unverified:
no graded results yet.
