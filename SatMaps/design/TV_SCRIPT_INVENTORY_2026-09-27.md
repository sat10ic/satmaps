# TradingView / Pine Script & Indicator Idea Inventory — 2026-09-27

**Scope:** Catalogues every TradingView Pine script, Chartink idea, TQS/TradeINski concept, and third-party indicator the SatMaps project has collected, noting whether the tool actually computes and/or displays each one.

**Source Data:**
- Authoritative Pine file list: `indicators/README.md` (25 files in 9 folders)
- Design references: `design/*.md` (TQS assessment, TradeINski ingestion, Lorentzian decisions)
- Computation: `build_theme_matrix.py`, `tools/v10_range_eval.py`, others
- UI rendering: `ui/js/app.js`, `ui/js/card.js`, `ui/js/chart_tv.js`, others

---

## Inventory Table

| # | Script / Idea | Origin (Folder / Author) | Status | Computed (Field, File:Line) | Shown (File:Line) | Source Doc |
|---|---|---|---|---|---|---|
| 1 | Burst Power | `indicators/10_momentum_rs/` · finallynitin | COMPUTED-HIDDEN | `compute_burst_power()` at build_theme_matrix.py:4841 | Not referenced in UI | indicators/README.md:71–87 |
| 2 | mswing (Momentum vs Index) | `indicators/10_momentum_rs/` · finallynitin | SPEC-ONLY | No | No | indicators/README.md:89–104 |
| 3 | MARs (Moving Average Relative Strength) | `indicators/10_momentum_rs/` · finallynitin | SPEC-ONLY | No | No | indicators/README.md:106–120 |
| 4 | persistency (Consecutive MA Crosses) | `indicators/20_trend/` · finallynitin | SPEC-ONLY | No | No | indicators/README.md:126–144 |
| 5 | ChopScore | `indicators/30_volatility/` · SelfUnmade | SPEC-ONLY (Loaded) | No (external load) | card.js:466–473; breadth_command.js:1739 | indicators/README.md:150–162 |
| 6 | RMV (Relative Measured Volatility) | `indicators/30_volatility/` · Triyambak | SHOWN | `compute_rmv()` at build_theme_matrix.py:3887; `compute_rmv_series()` at 3827 | app.js:434,1021,1672–1673; card.js:466–473 | indicators/README.md:164–185 |
| 7 | Purple dot code (5% + 1M vol) | `indicators/40_volume/` · (v4, anonymous) | NOT STARTED | No | No | indicators/README.md:191–199 |
| 8 | EVWAP (Earnings VWAP) | `indicators/40_volume/` · SelfUnmade | NOT STARTED | No | No | indicators/README.md:201–214 |
| 9 | simple vol (Adv Simple Vol + Pocket Pivots) | `indicators/40_volume/` · (v6, no header) | COMPUTED-PARTIAL | `compute_pocket_pivot()` at build_theme_matrix.py:4809 | app.js:4322 (ppCount); breadth referenced as pocket pivots jargon | indicators/README.md:216–232 |
| 10 | ss rvol (Strong Start RVOL Dashboard) | `indicators/40_volume/` · finallynitin, Manas Arora | NOT STARTED | No | No | indicators/README.md:234–249 |
| 11 | sl (Swing-Level Z-Score Oscillator) | `indicators/50_market_structure/` · (v5) | NOT STARTED | No | No | indicators/README.md:255–268 |
| 12 | snr (Support & Resistance KDE) | `indicators/50_market_structure/` · Satoh.K | NOT STARTED | No | No | indicators/README.md:270–284 |
| 13 | Market Monitor (20 NSE sector indices) | `indicators/60_dashboards/` · finallynitin | NOT STARTED | No | No | indicators/README.md:290–303 |
| 14 | dml (Deep Machine Learning / NN) | `indicators/70_ml_statistical/` · SatohK | NOT STARTED | No | No | indicators/README.md:313–331 |
| 15 | lorentzian open (KNN Classification v2.0) | `indicators/70_ml_statistical/` · jdehorty (modified) | SPEC-ONLY (Planned) | No | No | indicators/README.md:333–354; DECISION_LORENTZIAN_ENGINES_20260920_glm.md |
| 16 | mfe (Market Fractal Entropy) | `indicators/70_ml_statistical/` · SatohK | NOT STARTED | No | No | indicators/README.md:356–374 |
| 17 | rp (Reversal Probability) | `indicators/70_ml_statistical/` · (needs de-markdown) | NOT STARTED | No | No | indicators/README.md:376–394 |
| 18 | supertrend (AI-SuperTrend KNN) | `indicators/70_ml_statistical/` · SatohK | NOT STARTED | No | No | indicators/README.md:396–416 |
| 19 | agni (Stoch-RSI + VWAP, IST session) | `indicators/80_strategies/` · (v6, no header) | NOT STARTED | No | No | indicators/README.md:427–441 |
| 20 | ema pullback strat (EMA Pullback Trend) | `indicators/80_strategies/` · (v6) | NOT STARTED | No | No | indicators/README.md:443–456 |
| 21 | momentum sequence (Candle Pattern) | `indicators/80_strategies/` · Herman | NOT STARTED | No | No | indicators/README.md:458–470 |
| 22 | newrange (ORB — Opening Range Breakout) | `indicators/80_strategies/` · (v5 strategy, NSE-specific) | SPEC-ONLY | No | No | indicators/README.md:472–488 |
| 23 | nse breakout reclaim (Breakout→Retest→Reclaim) | `indicators/80_strategies/` · (v6 indicator, NSE) | MENTIONED (Design only, not computed) | No | No | indicators/README.md:490–509 |
| 24 | quantflow (Adaptive Momentum Trading) | `indicators/80_strategies/` · DefinedEdge | NOT STARTED | No | No | indicators/README.md:511–530 |
| 25 | str (SuperTrend Regime Confluence) | `indicators/80_strategies/` · DefinedEdge | NOT STARTED | No | No | indicators/README.md:532–550 |
| — | TTM Squeeze (Momentum concept) | Implicit in compute_ttm_squeeze + squeeze state | SHOWN | `compute_ttm_squeeze()` at build_theme_matrix.py:3992 | app.js:2026,2070; card.js:2455; chart_tv.js:676 | build_theme_matrix.py:3992 (no external Pine link) |
| — | ADRMAX / THRUST (Range vs ADR) | From v10_range_eval.py + TB concept | SHOWN | `adrmax_thrust()` from tools/v10_range_eval.py (imported at build_theme_matrix.py:8313) | app.js:711,821–824,1003 | design/PROTOCOL_V11_H1_H7_20260920.md |
| — | Stockbee 4% Breadth Ratios (ratio5/ratio10) | Stockbee methodology (third-party) | SHOWN | Computed as `ratio5`, `ratio10` at build_theme_matrix.py:3493–3494 | breadth_command.js reports; breadth page Block 4 | build_theme_matrix.py:3493–3494 |
| — | TQS (TradeINski Quality Spectrum) — 24 scripts | Design doc, 5 adoptable merges M1–M5 | SPEC-ONLY (Planned) | No (M1–M5 not implemented) | No | design/SOURCE_ASSESSMENT_TQS_20260921_glm.md |
| — | TradeINski Deep-Dive Corpus + Indicators | 4 PDFs + 13 Pine scripts from GitHub | SPEC-ONLY (Ingested, not merged) | No | No | design/LAB_INGEST_TRADEINSKI_2026-09-26.md |
| — | Lorentzian (concept / deep investigation) | jdehorty original + variants; under eval | SPEC-ONLY (Decision phase) | No | No | design/DECISION_LORENTZIAN_ENGINES_20260920_glm.md |
| — | VCP / Minervini (Volatility Contraction Pattern) | Referenced in rmv.txt (Chartink mirror) | SPEC-ONLY (Rmv mirrors it, not explicit) | Implicit in `compute_rmv()` (VCP zone detection) | Implicit: app.js:1021,1673 (RMV ≤ 15 = coiled) | indicators/README.md:168–181 |

---

## Status Breakdown (by count)

| Status | Count | Notes |
|---|---|---|
| **SHOWN** | 4 | RMV, TTM Squeeze (via sqzS), ADRMAX/THRUST, Stockbee Ratios — computed and visible in UI |
| **COMPUTED-HIDDEN** | 1 (+1 partial) | Burst Power (computed, not shown); simple vol = PARTIAL (pocket-pivot count shown app.js:4322; dry-up + streak not built) |
| **SPEC-ONLY** | 10 | mswing, MARs, persistency, ChopScore (external load), newrange, nse breakout reclaim, TQS/M1–M5, TradeINski corpus, Lorentzian (decision), VCP (implicit in RMV) |
| **NOT STARTED** | 15 | Purple dot code, EVWAP, ss rvol, sl, snr, Market Monitor, dml, mfe, rp, supertrend, agni, ema pullback strat, momentum sequence, quantflow, str |
| **MENTIONED (No Compute)** | 1 | nse breakout reclaim (signal-engine design noted, not implemented) |

**Total indicators catalogued:** 31 (25 Pine files + 6 additional collected ideas)

---

## Key Findings

1. **Highest adoption:** RMV (full Chartink-mirror VCP scan, 13 boolean columns + tightness grades).
2. **Second tier:** ADRMAX/THRUST (range-breakout ceiling, NSE-native concept).
3. **Partial:** Pocket pivots extracted from `simple vol.txt`, but dry-up + streak logic not shown.
4. **Planned merges:** TQS M1–M5 queued; TradeINski corpus ingested for study, not integrated.
5. **No-start items:** Lorentzian deferred pending deep-dive; most strategies (agni, newrange, quantflow) are reference study material, not trading rules.

---

## Caveats

- **ChopScore:** Loaded from external source, not computed in the build. Field name inconsistency in UI (`chopscore`/`chopScore`/`chop`).
- **TTM Squeeze:** Computed as state machine (squeeze on/off/release) but NOT the original Pine v5 script — a homegrown state tracker (sqzS string).
- **Simple Vol:** Only pocket-pivot count is exposed; dry-up coloring and streak logic remain reference-only.
- **NSE Breakout Reclaim:** Signal-engine concept exists in design; indicator itself never built.
- **RMV:** Pine-exact replica validated on NSE daily bars; documented in rmv.txt header as NSE-validated.

---

**Attribution-ID:** attr-satmaps-tv-script-inventory-20260927-001  
**Timestamp:** 2026-09-27

> Orchestrator review 2026-09-27: ADRMAX confirmed shown in drawer (`d-adrmax`, app.js:711). Row 9 corrected to PARTIAL.
> Added by orchestrator (grep of build_theme_matrix.py, tools/*.py, ui/js/*.js: zero hits for qcoil/ti65/mb4/2lynch):

| — | Chartink QCOIL | Chartink screener | SPEC-ONLY | No | No | QCOIL md (design/) |
| — | Stockbee TI65 / MB4 / 2Lynch / 4% burst | Stockbee | SPEC-ONLY (Lab rows in master spec) | No | No | SATMAPS_MASTER_SPEC_2026-09-26.md |
