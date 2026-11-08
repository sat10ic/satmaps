# Mericourt (TradingView) Pine Script Review — 2026-09-27

Read-only study of 6 Pine v6 scripts by TradingView author **mericourt**, saved at
`indicators/15_stockbee_mericourt/`. Cross-checked against
`design/TV_SCRIPT_INVENTORY_2026-09-27.md`, `design/SATMAPS_MASTER_SPEC_2026-09-26.md`
§7.2 (Lab queue rows 1–53), `indicators/README.md`, and the live codebase
(`build_theme_matrix.py`, `tools/*.py`) via grep, not memory.

No code was copied into SatMaps. No builds were run. This file does not edit the
master spec — the orchestrator merges accepted rows.

---

## 1. Per-script review

### 1.1 `stockbee_chart_indicator.txt` — "Stockbee Chart Indicators"

**What it computes** (all local, no `request.*`):
- `TI65 = SMA(close,7) / SMA(close,65)`; background green when `TI65 >= 1.05`, red when `<= 0.95` (`stockbee_chart_indicator.txt:52-56,69-70`).
- `9M Volume`: `volume >= 9,000,000 and volume > volume[1] and close >= 1.04*close[1]` (line 59).
- `+4%/-4%` triangles: `pctChangeToday >= 4.0 and volume > volume[1]` (breakout), mirrored for breakdown (lines 61-65).

**Data needed:** daily OHLCV only. **NSE-transferability:** the `9,000,000` share
floor is a hardcoded USD-market liquidity level (line 59) — must be re-derived as an
ADR%-relative or ₹-turnover-relative threshold for NSE, not a flat share count (SatMaps
already runs ~2,900 stocks spanning micro-cap to mega-cap; a flat share count would
misfire in both directions). TI65 and the 4% rule are dimensionless and transfer as-is.

**Verdict:** **EXTENDS** row 38 (Stockbee TI65 + MB4/2Lynch, already queued) — this
script is the "sharper params" version: it adds the *volume-confirmation* clause
(`volume > volume[1]`) to the bare 4% move that row 38's "MB4" doesn't currently spell
out, and gives TI65 exact thresholds (1.05 / 0.95) rather than a bare ratio. Also
**EXTENDS** row 47 (HV screen — already flags the US-floor re-derivation problem) for
the 9M-volume rule specifically.

### 1.2 `industry_group_strength_v2.txt` — "Industry Group Strength v2"

**What it computes:** ranks ~5–40 same-industry US tickers on a chosen metric —
YTD return, benchmark-relative return (`ta.roc` of stock vs index, market-relative %,
lines 262-267), plain % return/change over 1D/1W/1M, or "Volume Buzz" (today's volume
÷ N-bar average, pace-adjusted for intraday session elapsed, lines 269-372) — and
renders a color-graded ribbon with the current symbol highlighted.

**Data needed:** a **hardcoded US industry-to-ticker map** (`indArr`, lines 83-207,
~150 industries × US tickers only) plus `request.security()` fan-out (up to ~40 calls)
and `syminfo.industry` (TradingView's US FactSet classification) to find the chart
symbol's group. **NSE-transferability:** the ticker map and `syminfo.industry` lookup
are **not transferable** — there is no NSE-equivalent industry taxonomy exposed the
same way, and the list is US-only by construction (line 32: "It works on United States
stocks... on other symbols... the display will be blank"). Volume Buzz's intraday
pace-adjustment (`getVolumeCurveFactor`, lines 285-307) needs live intraday volume,
which SatMaps does not have (EOD-only).

**Verdict:** **NOT-TRANSFERABLE** as a ribbon (US taxonomy + intraday pace). The
*underlying ranking measures* (YTD %, benchmark-relative %, N-bar % return) are
**DUPLICATE** of SatMaps' existing group RS in theme/industry cards (owner's
methodology backbone already computes group RS via RS63 percentile and RRG — no new
capability here). Recommend not queuing a Lab row; owner already has this covered per
`design/TV_SCRIPT_INVENTORY_2026-09-27.md`.

### 1.3 `stockbee_screener_mb_ep.txt` — "Stockbee Screener" (Momentum Burst / Episodic Pivot)

**What it computes**, all local except the fundamentals block:
- **4 fundamentals-driven EP scans** (`request.financial`/`request.earnings`
  accumulated in arrays for YoY comparison, lines 137-241): Extreme Sales Growth (99S:
  `salesGrowthPct >= 99`), Sales Growth (39S/39S), Growth/Turnaround (39S/39S + `close
  >= 10` + `mktCap <= 11e9` USD + IPO-within-10y proxy via bar count), Earnings+Sales
  (39E39E: EPS YoY ≥39% twice + sales YoY ≥20% twice). All gated on `close >= 10`
  (USD), `annualSalesMil >= 25` ($25M), `avgVol50K >= 100` or `200` (100K/200K shares).
- **Ants TTT** (tight consolidation): min 3-day volume floor, `|3-bar % change| <=
  1.5%`, `|today's % change| <= 0.3%`, zero gap-bars (`close > 1.2×close[1]` and range
  `< 0.04×close`) in a 100-bar lookback, running-counter implementation (lines
  269-299).
- **Ants Bullish (MWG)**: momentum confirmed by `close/lowest(close,30) >= 1.20` OR
  `TI65 >= 1.05`, AND no gaps in lookback, AND `|today's %| <= 0.4%` (lines 301-331).
- **Bullish Combo (BMS)**: candle body ≥2% with volume > 1M AND continuation AND
  prior-2-day stability ≤2%, OR a 4%+ breakout with volume surge + stability, both
  requiring close-location-value `(close-low)/(high-low) >= 0.70` (lines 333-357).
- **ATR-vs-MA extension risk**: `(close - SMA(close,50))/ATR(14)`, banded <7 normal /
  7–10 elevated / 10+ severe; comment claims "51% retracement rate" at ≥7 ATR from an
  unspecified "PEAD analysis" (line 119) — **Unverified**, no methodology or n given in
  the script.
- **Reliability score** (v1 ATRP, v2 BBW): `TI65_normalized (0-1, saturates at 1.15) ×
  tightness_percentile (126-day, inverted)`, with a 20-day *confirmation* tightness
  check yielding 4 states: CONFIRMED / CAUTION / EMERGING / AVOID (lines 401-458).
- **Entry**: `close >= MA(70) + 2.0×ATR(14)` AND DI/TTT/MWG/BMS/ATR-MA filters.
  **Exit**: 3+ consecutive closes below `MA(10)`.

**Data needed:** daily OHLCV for everything except the 4 fundamentals scans, which
need `request.financial`("TOTAL_REVENUE","TOTAL_SHARES_OUTSTANDING") and
`request.earnings` — i.e. **quarterly analyst-estimate-free actuals plus a market-cap
proxy**. **NSE-transferability:** `$10` price floor, `$25M` annual-sales floor, `$11B`
market-cap ceiling, `100K`/`200K` average-volume floors are all USD/US-liquidity
specific and must be re-derived in ₹ and NSE-relative-volume terms (owner's dynamic
ADR-relative-threshold preference applies directly here — flat rupee floors would be
just as wrong as flat dollar floors). The IPO-within-10-years proxy (`last_bar_index <
2520`, line 179) is a TradingView history-cap artifact with no NSE equivalent; SatMaps
already has true listing dates (`listed_sessions`), so this proxy is **moot for
SatMaps** — a strict improvement is trivial (own data is exact, not a proxy).

**Verdict:** **NEW** for Ants TTT / Ants Bullish / Bullish Combo / ATR-extension-risk /
Reliability score (none of these composite patterns exist in the codebase today —
confirmed via grep for `pocket_pivot`, `ADX`, gap-related functions in
`build_theme_matrix.py` and `tools/*.py`). **EXTENDS** row 36 (TIGHT_COIL) for Ants
TTT's gap-free consolidation clause. The 4 fundamentals scans are **"needs
fundamentals feed"** — owner's earnings/results feed has uncertain coverage and no
mention of consensus analyst estimates, and `request.financial`/`request.earnings`
here pull *actuals*, not surprises, so they need a revenue/EPS actuals history, not
just an event date.

### 1.4 `volume_confirmed_trend_thrust.txt` — "Volume-Confirmed Trend Thrust Indicator" (VCTTI)

**What it computes**, entirely local, no `request.*`:
- **ADX** (Wilder, custom re-implementation, lines 107-116) — trend-strength filter,
  threshold 30.
- **TTI** (Trend Thrust Indicator): a volume-weighted MACD variant —
  `VEFA = VWMA(close,13) × (VWMA13/VWMA26)²`, `VESA = VWMA(close,26) / (VWMA13/VWMA26)²`,
  `TTI = VEFA - VESA`, signal = `SMA(TTI,9)` (lines 118-127). Bullish when `TTI >
  signal`.
- **NAF** (Net Accumulation Flow, ported from Katsanos VPN, TASC April 2021): over a
  30-bar lookback, each bar's volume is bucketed Accumulation/Distribution/Neutral by
  whether `hlc3` moved more than `0.1×ATR(14)` up/down; `NAF = (sumVP - sumVN) /
  avgVol / lookback × 100`, EMA(3)-smoothed (lines 139-166).
- **Composite buy**: `ADX>30 AND TTI>signal AND NAF>16` (fires once on state change).
  **Sell**: `NAF < -9`.
- **Calibrated NAF percentile bands** (lines 60-65, repeated in §1.6): ≥35 P95, ≥28
  P90, ≥16 P75 (default buy), -9..+16 neutral, claimed from "717 stocks / 360,000
  observations" — **Unverified**: no dataset, universe, or date range named, so this
  cannot be checked or reused as-is; treat as a directional prior only until
  recalibrated on NSE data.

**Data needed:** daily OHLCV only — no fundamentals, no footprint/intraday data.
**NSE-transferability:** fully transferable; all math is dimensionless (ratios,
z-like normalized flow). The percentile calibration must be redone on NSE's ~2,900
names — the US-calibrated 16/28/35 thresholds are **not assumed valid** for NSE
volume distributions (different microstructure, delivery %, circuit bands).

**Verdict:** **NEW.** No ADX+volume-weighted-momentum+accumulation-flow composite
exists in SatMaps today (confirmed: `ADX` appears only inside an ML feature vector in
`tools/lorentzian_eval_glm.py`, never as a standalone trend-thrust signal). TTI and
NAF are each independently useful; the 3-way AND composite is the most defensible cut
since ADX alone is well-known and low-novelty.

### 1.5 `pead_screener.txt` — "PEAD Screener" (Post-Earnings Announcement Drift)

**What it computes**, keyed off a detected earnings-reaction day (D0):
- **D0 detection**: finds the TradingView-marked earnings bar via `request.earnings`,
  then *refines* ±1 bar by `max(volZ,0) × rngExp` (volume z-score × range-expansion vs
  prior ATR(14)) to find the true reaction bar, with a hard ±1-bar cap from the
  TV-marked bar (lines 202-266). This only needs an **earnings-date event marker**,
  not analyst estimates.
- **SUE** (earnings surprise z-score, `(actual-estimate)/stdev(forecast errors, 8Q)`)
  and **SURGE** (same for revenue) — **need analyst estimates**
  (`earnings.estimate`, `"SALES_ESTIMATES"`), i.e. consensus data, not just actuals
  (lines 296-353).
- **SUV** (volume z-score vs 30-day mean/stdev, raw or log-space, clamped [-10,20],
  lines 355-378) — needs OHLCV only.
- **% From D0 High** (drift of current close from the reaction-day high, lines
  380-388) — OHLCV only.
- **# Pocket Pivots since D0** (Morales/Kacher signature with configurable MA-proximity
  /extension/trend filters, counter reset on each new earnings event, lines 390-452) —
  OHLCV only.
- **Institutional Buying 3-tier** (lines 458-550): **Early** (D0-D4): D0 relative
  volume >3× and D0 close-location-value >0.5, AND D1 CLV >0.6 with D1/D0 volume ratio
  >0.7. **Mid** (D5-D9): post-D0 avg volume ÷ pre-D0 20-day avg >1.5, D5 drift >0, ≥60%
  up-days in D1-D5. **Late** (D10+): either D10 drift >0 with volume-ratio >1.5, OR
  D10 drift >0 with volume-ratio <0.96 (quiet accumulation). All OHLCV-only, keyed off
  D0.
- **Strong ATR Drift**: `(close - D0_close) / D0_ATR_dollars > 1.5` after ≥5 days
  (lines 552-569) — OHLCV only.

**Data needed:** OHLCV for everything *except* SUE/SURGE, which need consensus
estimates. Everything else needs only an **earnings-event date marker** — a much
lower bar than "estimates," and one the owner's existing (uncertain-coverage)
earnings/results feed is more likely to actually clear.

**NSE-transferability:** the D0-anchored drift/institutional-tier/ATR-drift machinery
is **fully transferable given event dates** — no USD-denominated floors anywhere in
this file. SUE/SURGE are **"needs fundamentals feed"** (consensus estimates
specifically, a stronger requirement than the earnings-actuals-only scans in §1.3).

**Verdict:** **NEW** for the D0-anchored institutional-tier detector, Strong ATR
Drift, and the Days-Since-D0 windowing (Early ≤5 / Mid ≤10 / Late >10) as a reusable
"earnings clock" dimension — this is materially different from setup-age decay (row
29, entry-anchored) because it's *event*-anchored, which is the right clock for
post-earnings continuation specifically. SUV is **DUPLICATE** of the same metric in
§1.6 (ported "from Clean Relative Volume" per the script's own comment, line 355) —
count once. SUE/SURGE: **"needs fundamentals feed"** (consensus estimates).

### 1.6 `clean_volume_suv.txt` — "Clean Volume (SUV)"

The largest file (1,285 lines); the volume-analytics engine the other scripts port
from. All computed locally on OHLCV except the optional footprint block.

- **SUV**: same z-score as §1.5, `(volume - SMA(volume[1],30)) / stdev(volume[1],30)`
  (lines 293-344).
- **VASUV** (Volume-Adjusted SUV): a rolling OLS regression of `log(volume)` on
  `|log(return)|` (30-bar window, closed-form via `mean(XY)-mean(X)mean(Y)` covariance,
  lines 830-909); VASUV is the standardized residual — i.e. volume that's surprising
  *given the size of the price move*, not surprising in isolation. Distinct
  information from SUV (script explicitly notes SUV-high/VASUV-low = "large crowd but
  expected for the move" vs SUV-low/VASUV-high = "small crowd, unusually heavy for
  move size," lines 825-828).
- **CLV z-score**: `(close-low)/(high-low)` normalized against its own 30-day
  mean/stdev, clamped ±3 (lines 971-979).
- **VWAP deviation z-score**: on daily bars, VWAP is approximated by `VWMA(close,5)`
  (no true intraday VWAP available), deviation normalized the same way (lines
  911-931).
- **IFS** (Institutional Footprint Score v2): `ifs = (SUV×0.30 + CLV_z×0.29 +
  VWAPDev_z×0.26 + VASUV×0.15) × directionSign × deltaMult` (line 993-994). The
  0.30/0.29/0.26/0.15 weights are claimed from "IC analysis on 4,500+ PEAD events" —
  **Unverified**, no dataset or methodology disclosed; treat as an untested prior, not
  a validated weighting, until independently reproduced on NSE data.
- **CumSUV** (sustained-accumulation tracker, lines 480-625): on a qualifying gap-up
  (3 configurable modes — simple %, BGU, Power Gap), starts a cycle anchored at that
  day's low; each subsequent day adds `max(0, SUV - 0.5 noise floor)` unless the close
  breaks the 20-day MA (cycle killed) or the low (structural stop, cycle expires after
  40 days). A close below the prior day's low with `SUV > 1.0` applies a `SUV×0.5`
  penalty. This is the one mechanism in the whole corpus that **directly separates a
  one-day volume spike from multi-week institutional accumulation** — exactly the
  distinction the owner's late-entry leak needs (a trader chasing day-1 volume vs.
  spotting week-2 continuation).
- **BGU** (Buyable Gap-Up, Morales/Kacher): gap above prior high `>= 0.75×ATR(40)`,
  volume z-score (vs 50-day mean/stdev) above a configurable threshold, close above
  50-SMA, green candle (lines 493-517) — **ATR-relative gap sizing**, not a flat %.
- **PEG / Power Earnings Gap** (IBD canonical, cited to source doc
  `CRV_CALIBRATION.md`): gap ≥10% vs prior close, volume ≥2×50-day avg, close in upper
  33% of range, green candle; "Power Earnings Gap" additionally requires the day to
  coincide with a detected earnings event (lines 519-542).
- **Coil detection**: sliding-window version of Ants TTT that also requires `SUV <
  1.0` (volume compression) and a minimum average-volume liquidity floor to avoid
  false "tight" reads on illiquid/wide-spread names (lines 440-477) — the liquidity
  floor is the one thing Ants TTT (§1.3) doesn't have.
- **Footprint-derived features** (delta ratio, POC location, order-flow-based BGU
  filter, `deltaSuv`) all require `request.footprint()`, a TradingView
  Premium/Ultimate-only order-flow reconstruction with no NSE equivalent data source.
  **NOT-TRANSFERABLE.**
- **Projected RVOL / intraday volume curve** requires live intraday volume.
  **NOT-TRANSFERABLE** (EOD-only).

**Data needed:** OHLCV for SUV/VASUV/CLV/VWAPDev/IFS/CumSUV/BGU/PEG/coil; footprint
data (unavailable) for delta-based features; intraday feed (unavailable) for
projected RVOL.

**NSE-transferability:** the core volume-analytics stack transfers cleanly — no USD
floors. `PEG`'s 10%/2× thresholds are IBD-canonical (US large/mid-cap convention) and
should be checked against NSE gap-and-volume distributions before reuse, same
caution as the NAF percentiles.

**Verdict:** **NEW** for VASUV, CLV z-score, VWAP-deviation z-score, CumSUV,
liquidity-gated coil. **DUPLICATE** of §1.5 for bare SUV (count once).
**EXTENDS** the EP setup family (owner confirmed SatMaps already has an EP family
plus `gap_open_pct`/`post_earnings_gap_pct` fields in `build_theme_matrix.py` and
`tools/build_history_panel.py`) for BGU and PEG — these are IBD/Morales-Kacher
canonical **gap-quality rules** that sharpen an existing gap-based entry rather than
introduce a new setup type. IFS is a **candidate composite** but its published
weights are unverified and must be re-derived, not imported. Footprint and
projected-RVOL features: **NOT-TRANSFERABLE** (no data source).

---

## 2. Candidate Lab rows (continuing the master-spec §7.2 numbering from 53)

Format matches `SATMAPS_MASTER_SPEC_2026-09-26.md` §7.2. All rows below are
computable on NSE EOD data unless marked otherwise.

| # | Idea (script, rule) | Hypothesis | Test / keep rule | Depends on | Annex |
|---|---|---|---|---|---|
| 54 | SUV — Standardized Unexpected Volume (`clean_volume_suv.txt`/`pead_screener.txt`, ported once) | a volume z-score (accounting for each stock's own volume stability) flags genuine anomalies that a flat RVOL misses | feature ablation: SUV vs current RVOL on forward R; SUV needs 30-day recalibration per stock | W3 | MERICOURT §1.5–1.6 |
| 55 | VASUV — volume-vs-price-move residual (`clean_volume_suv.txt`) | volume that's surprising *given the size of the move* (not just surprising) marks stronger institutional conviction than SUV alone | pair with row 54; edge-table cell on SUV-high/VASUV-high vs SUV-high/VASUV-low | 54 | MERICOURT §1.6 |
| 56 | CLV z-score — close-location-value normalized to the stock's own history (`clean_volume_suv.txt`) | a close near the day's high that is *unusual for this stock* (not just >0.7 in absolute terms) predicts continuation better than a flat CLV cutoff | feature ablation vs existing close-strength gates (BMS's flat 0.70, PEG's flat 67%) | W3 | MERICOURT §1.6 |
| 57 | VWAP deviation z-score, daily proxy = 5-bar VWMA (`clean_volume_suv.txt`) | buyers paying persistently above the recent volume-weighted average price (normalized per-stock) signals urgency/aggression | feature ablation; no true intraday VWAP available — daily VWMA(5) proxy only, must validate proxy quality before trusting the signal | 54 | MERICOURT §1.6 |
| 58 | IFS — composite institutional footprint score (SUV 30%+CLV 29%+VWAPDev 26%+VASUV 15%, `clean_volume_suv.txt`) | a single composite outperforms any one volume/price component alone | recalibrate weights on NSE data via IC analysis (author's 4,500-event weights are Unverified, not reusable as-is) before any threshold adoption; family verdict vs component-only cells | 54, 55, 56, 57 | MERICOURT §1.6 |
| 59 | CumSUV — sustained-accumulation tracker anchored on a qualifying gap (`clean_volume_suv.txt`) | separating a one-day volume spike from multi-week accumulation (noise floor + breakdown penalty + 40-day cap) predicts continuation better than same-day volume alone, and gives a live "still accumulating" read that counters late entries | family verdict; feature = cumSUV level + days-since-reset as an edge-table cell | 54 | MERICOURT §1.6 |
| 60 | NAF — Net Accumulation Flow, ATR-classified rolling volume flow (`volume_confirmed_trend_thrust.txt`/`clean_volume_suv.txt`) | classifying each bar's volume as accumulation/distribution/neutral by ATR-relative price move, then summing over 30 bars, tracks institutional flow better than a raw OBV/AD-line style running total | recalibrate the 16/28/35/-9/-22 percentile bands on NSE (author's 717-stock calibration is Unverified for NSE); family verdict | W3 | MERICOURT §1.4, §1.6 |
| 61 | TTI — volume-weighted MACD variant (VWMA-based, `volume_confirmed_trend_thrust.txt`) | a VWMA-based MACD crossover confirms momentum direction better than a close-only MACD when volume is trending with price | feature ablation vs existing momentum features | W3 | MERICOURT §1.4 |
| 62 | ADX+TTI+NAF 3-way composite trend-thrust signal (`volume_confirmed_trend_thrust.txt`) | requiring trend strength (ADX), volume-weighted momentum (TTI), and net accumulation (NAF) to align simultaneously cuts false starts vs any single filter | shadow detector; family verdict vs existing detectors, corrected R | 60, 61 | MERICOURT §1.4 |
| 63 | Volume-confirmed TI65 + 4% burst refinement (`stockbee_chart_indicator.txt`) — extends row 38 | requiring `volume > volume[1]` on the trigger day (not just the bare 4% move) improves MB4's hit rate | param sweep on row 38's existing MB4/2Lynch study, with/without the volume-confirmation clause | 38 | MERICOURT §1.1 |
| 64 | Ants TTT — gap-free tight consolidation (`stockbee_screener_mb_ep.txt`) — extends row 36 | requiring zero gap-bars in the lookback (not just tight 3-bar range) filters out coils that are actually post-gap drift, not genuine accumulation | shadow detector vs existing TIGHT_COIL; family verdict | 36 | MERICOURT §1.3 |
| 65 | Liquidity-gated coil (`clean_volume_suv.txt`) — extends row 36 | adding a minimum average-volume floor to a tightness/coil detector prevents illiquid wide-spread names from false-flagging as "tight" | same shadow-detector test as row 64, ablate the liquidity floor in/out | 36, 64 | MERICOURT §1.6 |
| 66 | Ants Bullish — momentum-without-gaps pattern (`stockbee_screener_mb_ep.txt`) | a stock that is either 20%+ above its 30-day low OR shows TI65≥1.05, with zero gaps and controlled daily moves, marks "stair-step" institutional buying distinct from both breakout and coil patterns | family verdict vs BO_5STAR and TIGHT_COIL; check for overlap/redundancy with rows 36 and 64 first | 36 | MERICOURT §1.3 |
| 67 | Bullish Combo candle pattern — CLV-gated entry candle (`stockbee_screener_mb_ep.txt`) | an entry candle requiring both a 2%+ body AND close in the upper 30% of range (CLV≥0.70), OR a volume-surging breakout with the same close-strength gate, outperforms either condition alone | feature ablation; check overlap with row 56 (CLV z-score) — may fold into it as a threshold rule | 56 | MERICOURT §1.3 |
| 68 | ATR-multiple extension-risk banding (`stockbee_screener_mb_ep.txt`) | `(close-MA)/ATR` extension bands (normal/elevated/extended/danger) mark a numeric "too late to enter" line that directly targets the late-entry leak — sharper than a flat %-above-MA rule | sweep the ATR multiple and MA period against forward R by extension band; author's "51% retracement at ≥7 ATR" claim is Unverified and must be re-derived on NSE data, not assumed | W3 | MERICOURT §1.3 |
| 69 | Reliability score — trend × tightness composite, with a 4-state actionability read (`stockbee_screener_mb_ep.txt`) | combining trend intensity (TI65) with current volatility-percentile tightness, and separately checking a SHORTER window to catch "was reliable, now loosening," answers "is this actionable *today*" better than either signal alone — directly targets late entries (CAUTION state) and over-trading (AVOID state suppresses low-quality setups) | family verdict: CONFIRMED-state forward R vs CAUTION/EMERGING/AVOID; both ATRP (v1) and BBW (v2) tightness variants, pick the better on NSE data | W3 | MERICOURT §1.3 |
| 70 | D0-anchored institutional-buying 3-tier detector (Early/Mid/Late, `pead_screener.txt`) — needs an earnings/results **date** marker only, not analyst estimates | post-earnings volume/CLV/drift signatures (large block + D1 accumulation for Early; sustained elevated volume + positive consistent drift for Mid; D10+ drift with either high or quiet volume for Late) mark genuine institutional accumulation windows after results, and the tier itself is a read on how early/late the current entry is | family verdict per tier vs plain post-earnings drift; gate on the owner's earnings/results feed actually covering the event date (coverage is uncertain — check hit rate before committing to this row) | earnings/results feed (date only) | MERICOURT §1.5 |
| 71 | Strong ATR Drift — post-event drift normalized by D0's own ATR-in-dollars (`pead_screener.txt`) | normalizing post-earnings drift by the stock's own volatility on the reaction day (not a flat % threshold) gives a comparable "is this drift unusually strong" read across stocks of different volatility | feature ablation vs plain %-drift-from-D0; threshold (1.5) and min-days (5) both swept | 70 | MERICOURT §1.5 |
| 72 | Days-Since-D0 windowing as a reusable earnings-clock dimension (Early≤5/Mid≤10/Late>10, `pead_screener.txt`) | an *event*-anchored age clock (vs row 29's *entry*-anchored setupAge) is the right clock specifically for post-earnings continuation trades | edge-table cell by DSE bucket on earnings-anchored setups only, kept separate from row 29 | 70 | MERICOURT §1.5 |
| 73 | BGU / Power (Earnings) Gap — ATR-relative and volume-z-relative gap-quality rules (`clean_volume_suv.txt`) — extends the existing EP/gap setup family | gating an EP-style gap entry on `gap >= 0.75×ATR(40)` above the prior high (not a flat %) and on a volume z-score (not a flat volume multiple) admits genuinely unusual gaps earlier and rejects routine ones that happen to clear a flat % bar | family verdict: BGU/PEG-gated EP subset vs the current gap_open_pct/post_earnings_gap_pct-gated EP family, same forward-R test | EP family (existing) | MERICOURT §1.6 |
| 74 | SUE / SURGE — earnings & revenue surprise z-scores (`pead_screener.txt`) | **needs fundamentals feed** — specifically consensus analyst estimates (`earnings.estimate`, `"SALES_ESTIMATES"`), a stronger requirement than an earnings-date marker; do not attempt without confirming an NSE consensus-estimate source exists | source availability check first (owner's earnings/results feed does not obviously carry estimates); if unavailable, DROP, do not approximate with actuals-only YoY (that changes the metric's meaning) | NSE consensus-estimates source (unconfirmed) | MERICOURT §1.5 |

Not queued as rows (documented in §1 instead, no new row needed):
- Industry Group Strength ribbon and its ranking measures — **DUPLICATE**/**NOT-TRANSFERABLE** (US industry taxonomy + intraday pace; ranking measures already covered by existing group RS).
- 4 fundamentals-driven EP scans in `stockbee_screener_mb_ep.txt` (99S/39S/39S/39E39E) — **needs fundamentals feed** (quarterly actuals + market-cap), and largely overlaps rows 73/74 and the existing EP family once the USD floors are re-derived; flag for the orchestrator to fold into row 73/74's scope rather than open 4 more rows.
- Footprint-derived features (delta ratio, POC, footprint-filtered BGU) and projected/intraday RVOL — **NOT-TRANSFERABLE** (no NSE data source: no footprint/order-flow feed, no intraday feed).

---

## 3. Top rules by incremental value

Ranked against the owner's documented leaks (late entries, late exits, micro-size,
over-trading) and against what's *already* queued, not just novelty:

1. **Row 69 — Reliability score (trend × tightness, 4-state actionability).** This is
   the single most direct hit on the **late-entry leak**: it explicitly distinguishes
   "was a good setup, now loosening" (CAUTION) from "good and still tight right now"
   (CONFIRMED), which a raw TI65 or a raw squeeze reading can't do alone. It also cuts
   **over-trading** by construction — the AVOID state is a built-in reason to skip a
   name, not just a missing green light.
2. **Row 59 — CumSUV sustained-accumulation tracker.** Targets **late entries** from
   the other direction: it tells a trader when a name is still in an active
   multi-week accumulation cycle (vs. day-1 spike already priced in), which is exactly
   the information that would let someone enter on day 5–10 of a move instead of
   chasing day 1 or missing it. The noise floor and breakdown penalty also give a
   principled **exit** signal (cycle killed) that's more informative than a bare MA
   cross.
3. **Row 68 — ATR-multiple extension-risk banding.** Turns "is this too extended to
   buy" into a swept numeric threshold rather than a gut call — directly answers the
   late-entry question at the point of decision, and (once validated) gives a
   mechanical reason to pass on a chase, which is the over-trading lever.
4. **Row 60 — NAF (Net Accumulation Flow).** A genuinely different volume-flow lens
   (ATR-gated accumulation/distribution over a rolling window) from anything in the
   corpus today; strongest complement to existing pocket-pivot/RVOL features because
   it reads *sustained* flow direction rather than single-bar spikes — useful for
   both entry timing and spotting distribution before a late exit.
5. **Row 70 — D0-anchored institutional-tier detector.** The only mechanism here that
   explicitly reasons about *post-earnings* accumulation windows with a real Early/
   Mid/Late clock — if the owner's earnings feed actually covers the event dates (not
   guaranteed, see the row's own caveat), this is a sharp, low-cost addition since it
   needs only a date, not consensus estimates.

---

## Risks

- **Unverified author claims used as-is would poison calibration.** The NAF
  percentile bands (717 stocks/360k obs), the IFS component weights (4,500+ PEAD
  events), and the "51% retracement at ≥7 ATR" extension-risk claim are all asserted
  in the scripts' comments with no disclosed dataset, universe, or methodology. Every
  row above that touches these (54, 58, 60, 68) is written to require NSE
  recalibration — if that recalibration step is skipped and the US thresholds are
  imported directly, the resulting signals will be silently miscalibrated for NSE's
  different volume/gap/volatility distributions.
- **Fundamentals-feed rows (74, and the 4 EP scans) may simply be undoable.** The
  owner's earnings/results feed has "uncertain coverage" and there is no confirmation
  anywhere in this review that it carries consensus estimates (vs just actuals or
  just event dates). Row 70/71/72 only need a date and should be checked against the
  feed's actual coverage before committing effort; row 74 needs estimates and should
  not proceed without confirming a source.
- **Overlap risk between new rows and each other / existing rows.** Rows 56/67 (CLV)
  and rows 36/64/65/66 (coil-family) have real conceptual overlap noted inline; the
  edge-table work should check for redundancy before running 4-5 near-duplicate
  family studies.
- **I did not execute or backtest anything.** All verdicts (NEW/EXTENDS/DUPLICATE/
  NOT-TRANSFERABLE) are from reading the Pine source and grepping the existing
  codebase, not from running either. Grep-based duplicate-detection can miss a
  differently-named implementation of the same idea — worth a second look if a "NEW"
  row surprises anyone who knows the codebase better.
- **Scope discipline:** I did not edit `SATMAPS_MASTER_SPEC_2026-09-26.md` per
  instruction; rows 54–74 above are candidates for the orchestrator to merge, not a
  committed backlog.
