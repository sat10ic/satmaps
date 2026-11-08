# indicators/ — catalog of collected TradingView Pine scripts

This folder holds the owner's collected TradingView Pine Script indicators and
strategies — study material and idea sources for the SatMaps tactical cockpit, not
imported or executed code. Nothing in SatMaps reads these files at build time.

Every file is catalogued below in two registers:

- **In plain English** — what it does for a trader, no jargon.
- **For a model** — the mechanics an LLM needs to reason about the file without
  reading it: language/version, kind, core calculation, signal logic, NSE/India
  specifics, and known quirks.

The folder is bucketed into numbered theme directories (numbers leave room for
insertions; do not renumber). Filename → location changes from the original
flat layout are logged at the bottom.

---

## Folder map

| Bucket | Contents |
|---|---|
| `10_momentum_rs/` | Momentum scoring and relative-strength-vs-index oscillators |
| `15_stockbee_mericourt/` | TradingView author mericourt's Stockbee-methodology + PEAD/volume-analytics suite (6 files, saved 2026-09-27 for local study) |
| `16_primetrading/` | PrimeTrading gitbook (Alex, TradersLab) open-source Pine tools: 21dma-structure, its cycle counter, ATR extensions/sizing (3 files, saved 2026-09-27 for local study) |
| `20_trend/` | Trend persistence and MA-regime tracking |
| `30_volatility/` | Chop/expansion regime gauges, tightness (VCP) scanners |
| `40_volume/` | Volume signatures: RVOL, pocket pivots, dry-up, event-anchored VWAP |
| `50_market_structure/` | Swing statistics and support/resistance zones |
| `60_dashboards/` | Multi-symbol market monitors (no signals, tables only) |
| `70_ml_statistical/` | Machine-learning and statistical classifiers in Pine |
| `80_strategies/` | Full entry/exit strategies (broker-emulation backtestable) |
| `90_reference/` | Non-Pine artifacts: printed PDFs of other scripts, a saved web page, its duplicate |

One empty placeholder sits at the root: `closed scripts.txt` (0 bytes, owner's file,
left untouched).

Quick index (34 Pine files):

| File (new location) | Kind | One-line role |
|---|---|---|
| `10_momentum_rs/Burst Power.txt` | indicator v5 | Counts 5/10/19%+ up-days over a lookback into one "power" score |
| `15_stockbee_mericourt/industry_group_strength_v2.txt` | indicator v6 | Ranks a US stock's same-industry peers on YTD/RS/return/Volume Buzz, color ribbon |
| `15_stockbee_mericourt/stockbee_chart_indicator.txt` | indicator v6 | TI65 background, 9M-volume bars, ±4% volume-confirmed move triangles |
| `15_stockbee_mericourt/stockbee_screener_mb_ep.txt` | indicator v6 | Stockbee EP fundamentals scans + Ants TTT/Bullish/Combo patterns + reliability score |
| `15_stockbee_mericourt/volume_confirmed_trend_thrust.txt` | indicator v6 | ADX + volume-weighted MACD (TTI) + Net Accumulation Flow composite buy/sell |
| `15_stockbee_mericourt/pead_screener.txt` | indicator v6 | Post-earnings D0 anchor + SUE/SURGE/SUV + 3-tier institutional-buying detector |
| `15_stockbee_mericourt/clean_volume_suv.txt` | indicator v6 | SUV/VASUV/CLV/VWAPDev volume-analytics engine + IFS composite, CumSUV, BGU/PEG gaps |
| `16_primetrading/21dma_structure_v7.3.pine.txt` | indicator v6 | Triple-MA (high/close/low) structure bands, gray/pink trend-state center line |
| `16_primetrading/21dma_structure_cycle_counter_v1.1.pine.txt` | indicator v6 | Counts consecutive bars above the 21dma-structure, σ-band vs 10y cycle-length history |
| `16_primetrading/atr_extensions_sizing_v7.pine.txt` | indicator v5 | ATR%/ADR% + ATR-normalized distance from 21/50 MA, extension targets, position-size calculator |
| `10_momentum_rs/mswing.txt` | indicator v6 | Stock momentum score vs index score, IPO-aware |
| `10_momentum_rs/MARs.txt` | indicator v5 | Stock-vs-index MA-distance relative strength, 6 states |
| `20_trend/persistency.txt` | indicator v6 | Consecutive closes above/below 4 MAs, max streaks, run returns |
| `30_volatility/chop.txt` | indicator v5 | Single-number choppiness gauge (body/range ratio) |
| `30_volatility/rmv.txt` | indicator v5 | Relative Measured Volatility 0–100 + VCP-style A+ tightness ranks |
| `40_volume/Purple dot code.txt` | indicator v4 | Dot on bars with both ≥5% 1-bar move and ≥1M volume |
| `40_volume/evwap.txt` | indicator v5 | VWAPs anchored on earnings day and the day after |
| `40_volume/simple vol.txt` | indicator v6 | Volume column coloring: dry-up, pocket pivots, streak flag |
| `40_volume/ss rvol.txt` | indicator v6 | 40-symbol RVOL + "Strong Start" opening dashboard |
| `50_market_structure/sl.txt` | indicator v5 | Z-score of price vs average of recent swing pivots |
| `50_market_structure/snr.txt` | indicator v5 | S/R zones from KDE over pivots + distribution profile |
| `60_dashboards/Market Monitor.txt` | indicator v6 | 20 NSE sector-index returns over 1D–12M, sortable table |
| `70_ml_statistical/dml.txt` | indicator v6 | Real feed-forward NN with backprop, "Oracle" oscillator |
| `70_ml_statistical/lorentzian open.txt` | indicator v6 | Lorentzian-distance KNN direction classifier (modified v2.0) |
| `70_ml_statistical/mfe.txt` | indicator v5 | Market Fractal Entropy: surprise score vs learned wave shapes |
| `70_ml_statistical/rp.txt` | indicator v5 | KNN probability of pivot low/high (reversal) — needs cleanup |
| `70_ml_statistical/supertrend.txt` | indicator v5 | AI-SuperTrend: KNN confirms/vetoes SuperTrend flips |
| `80_strategies/agni.txt` | strategy v6 | Stoch-RSI cross + VWAP filter, ATR stop, 3R target, EOD flat |
| `80_strategies/ema pullback strat.txt` | strategy v6 | EMA50/200 regime pullback continuation, volume+RSI confirmed |
| `80_strategies/momentum sequence.txt` | strategy v6 | N bull candles holding above a bear candle's low |
| `80_strategies/newrange.txt` | strategy v5 | Opening-range breakout (0915–0930) + PDH/PDL, ATR bracket |
| `80_strategies/nse breakout reclaim.txt` | indicator v6 | Breakout→retest→reclaim signal engine on quality-filtered breakouts |
| `80_strategies/quantflow.txt` | strategy v6 | Bull/bear TR-weighted momentum scores, ATR trails, auto-reverse |
| `80_strategies/str.txt` | strategy v6 | Regime-adaptive SuperTrend flips gated by 0–100 confluence score |

---

## 10_momentum_rs/

### Burst Power.txt — "Burst Power"
**In plain English:** Over the last 3 months to 5 years (pick one), it counts how many
days a stock jumped 5%+, 10%+, or 19%+ in a single day, and boils that into one
"power" number. Big one-day bursts are the footprint of institutional buying; a high
score marks names with a habit of exploding upward. Score ≥15 green, 10–15 orange,
<10 red. Daily timeframe only.

**For a model:** Pine v5 `indicator("Burst Power", overlay=true, precision=0)`
(© finallynitin, MPL 2.0). Per daily bar computes `move=(close-close[1])/close[1]*100`,
gates by an optional close-near-high filter, and buckets into ≥5<10, ≥10<19, ≥19
counts with last-occurrence dates. `power_value = count5/5 + count10/2 + count19/0.5`
(a 19% day weighs 10× a 5% day). Table shows max move, three counts, score dot;
circle markers on first registration of each tier. Thresholds 5/10/19 are consistent
with Indian daily circuit-band tiers (Likely intentional for NSE). Cutoff uses
`timenow`, so the table is mildly non-deterministic across reloads; only positive
moves counted (up-burst score, not symmetric); the score plot itself is
`display.none` (debug leftover).

### mswing.txt — "Mswing Homma"
**In plain English:** Compares a stock's recent momentum (average % change over the
last 20 and 50 bars) against the same score for a benchmark index. Green line =
stock is moving more than the index; red = less. It has an IPO fix: young listings
with less than 50 days of history still get a valid, shorter-window score. Default
benchmark is the NSE MidSmallCap 400.

**For a model:** Pine v6 `indicator("Mswing Homma", overlay=false)` (© finallynitin).
`f_momentum(src,len)` scans back to the first non-na bar so young symbols use the
effective length; classic `(src-src[len])*100/src[len]/len` otherwise.
`mswing = momo_20 + momo_50`; the same is computed for the index via
`request.security` fed by a free-text symbol input (default bare `NIFTYMIDSML400` —
a bad symbol silently yields na). Line color: green (positive and ≥ index), orange
(mixed), red (negative and < index); EMA(9) smoothing; single-cell ticker-vs-index
table. Zero line hardcoded black (ignores dark mode). Conceptually the
momentum-based sibling of MARs.txt (same author, same table style).

### MARs.txt — "Moving Average Relative Strength"
**In plain English:** Measures how far a stock sits above or below its own 50-day
average, subtracts the same reading for a benchmark index, and plots the difference.
Positive and rising = the stock is outperforming the index; the plot is split into
six states (e.g. "index is falling but this stock is above its average" = relative
outperformance in a weak market). Default benchmark: NIFTY MidSmall 400.

**For a model:** Pine v5 `indicator('Moving Average Relative Strength', shorttitle="MARS")`
(© finallynitin; concept from dman103). `val = (close-ma)/ma*100 - (closeIdx-maIdx)/maIdx*100`
with selectable MA type/length (default SMA 50), NSE index dropdown
(NIFTY / MIDCAP150 / SMALLCAP / MIDSML400 / CNX500 / custom), EMA(9) smoothing.
Six states combine stock-above/below-MA × index-above/below-its-MA × sign(val);
verbose status table explains the current state in words. Uses deprecated legacy
`input()` style; `request.security` called 3× on the same symbol. All-NSE benchmark
list; no other India-specific logic.

---

## 15_stockbee_mericourt/

Six Pine v6 scripts by TradingView author **mericourt**, saved 2026-09-27 for local
study only (TradingView House Rules + author licence apply — not redistributed;
SatMaps reimplements ideas, never copies code). Reviewed in
`design/MERICOURT_SCRIPTS_REVIEW_2026-09-27.md`, which cross-checks each script
against the codebase and proposes Lab-queue rows 54–74.

### industry_group_strength_v2.txt — "Industry Group Strength v2"
**In plain English:** Open any US stock and it shows every major company in the same
industry as a color-graded strip, ranked strongest-to-weakest on whichever measure you
pick (year-to-date return, performance vs an index, plain % return, or "Volume Buzz" —
today's volume compared to the pace it usually keeps by this time of day). Your
stock is highlighted in yellow so you always see where it stands.

**For a model:** Pine v6 `indicator('Industry Group Strength', overlay=false,
dynamic_requests=true)`. A hardcoded ~150-industry, US-ticker-only map (`indArr`) keyed
by `syminfo.industry` (TradingView's US FactSet classification); ranks up to 40 peers
via `request.security()` fan-out on the selected measure and renders a `table.new`
ribbon, sorted with `percentrank`-based color gradient. Volume Buzz pace-adjusts
today's volume by session-elapsed fraction (linear or a piecewise U-shaped intraday
curve) to match TC2000's convention. **Not NSE-transferable**: the industry map and
`syminfo.industry` lookup are US-only by construction (script errors/blanks on
non-US symbols); Volume Buzz's pace-adjustment needs live intraday volume, which
SatMaps doesn't have (EOD-only). The ranking measures themselves duplicate SatMaps'
existing group RS (RS63 percentile + RRG).

### stockbee_chart_indicator.txt — "Stockbee Chart Indicators"
**In plain English:** A lightweight sub-pane with three Stockbee-style flags: a
background color for trend intensity (TI65 — is the short-term average pulling well
away from the long-term one), bars marking 9-million-share-plus volume days, and
green/red triangles on 4%+ single-day moves that also had rising volume.

**For a model:** Pine v6 `indicator("Stockbee Chart Indicators", overlay=false,
max_bars_back=500)`. `TI65 = SMA(close,7)/SMA(close,65)`, background green ≥1.05 /
red ≤0.95. `is9mVol = volume>=9,000,000 and volume>volume[1] and close>=1.04*close[1]`.
`±4%` triangles both require `volume > volume[1]` (volume-confirmed, not a bare %
move). All local calc, no `request.*`. **NSE note:** the 9M-share floor is a flat
USD-market liquidity level and must be re-derived (ADR%- or turnover-relative) for
NSE's ~2,900-name spread from micro-cap to mega-cap; TI65 and the 4% rule are
dimensionless and transfer as-is. Extends the existing TI65/MB4 Lab row (§7.2 row 38)
with exact thresholds and the volume-confirmation clause.

### stockbee_screener_mb_ep.txt — "Stockbee Screener" (Momentum Burst / Episodic Pivot)
**In plain English:** A Pine-Screener-only tool (not a chart overlay) combining
Stockbee's momentum-burst scans: 4 fundamentals-driven "episodic pivot" filters
(extreme sales growth, sales growth, growth/turnaround, earnings+sales growth), three
"Ants" consolidation patterns (tight, controlled-momentum, and a candle-pattern combo),
an ATR-based extension-risk gauge, and a "Reliability" score that combines trend
strength with how tight the stock currently is — with a live CONFIRMED / CAUTION /
EMERGING / AVOID read so you know if a good setup is *still* actionable today.

**For a model:** Pine v6 `indicator("Stockbee Screener", overlay=true,
max_bars_back=500)`. Fundamentals scans pull `request.financial`
("TOTAL_REVENUE","TOTAL_SHARES_OUTSTANDING") and `request.earnings` accumulated in
arrays for YoY comparison, gated on USD floors (`close>=10`, `annualSalesMil>=25`,
`mktCap<=11e9`, `avgVol50K>=100/200`) and a bar-count IPO-within-10y proxy
(`last_bar_index<2520`). Ants TTT = 3-bar `|%chg|<=1.5%` + today `<=0.3%` + zero
gap-bars in a 100-bar window (running-counter implementation). Ants Bullish (MWG) =
(`close/lowest(close,30)>=1.20` OR `TI65>=1.05`) AND no gaps AND controlled daily
move. Bullish Combo (BMS) = 2%+ candle body or 4%+ breakout, both requiring
close-location-value `(close-low)/(high-low)>=0.70`. Extension risk =
`(close-SMA(close,50))/ATR(14)`, banded; a "51% retracement at >=7 ATR" comment cites
no dataset (**Unverified**, do not reuse as a calibrated fact). Reliability =
`TI65_normalized(0-1) × tightness_percentile(126d, ATRP or BBW variant)`, with a
20-day confirmation window. **NSE note:** every USD/US-liquidity floor above needs
₹/NSE-relative re-derivation (owner's dynamic ADR-relative-threshold preference
applies directly); the IPO proxy is moot for SatMaps, which already has exact listing
dates. Ants/extension/Reliability patterns are new vs the codebase (grep-confirmed);
fundamentals scans need a feed with quarterly actuals, not just an event date.

### volume_confirmed_trend_thrust.txt — "Volume-Confirmed Trend Thrust Indicator" (VCTTI)
**In plain English:** Only signals a buy when three things line up: a strong trend
(ADX), bullish momentum on a volume-weighted MACD variant (TTI), and evidence
institutions are accumulating (NAF — Net Accumulation Flow, a rolling tally of
whether each day's volume happened on a meaningfully up or down move). Sells when NAF
turns negative (distribution).

**For a model:** Pine v6 `indicator("Volume-Confirmed Trend Thrust Indicator",
"VCTTI", overlay=true)`. `TTI = VWMA(close,13)×mult - VWMA(close,26)/mult` where
`mult = (VWMA13/VWMA26)²`, signal = `SMA(TTI,9)`. NAF buckets each bar's volume as
Accumulation/Distribution/Neutral by whether `hlc3` moved more than `0.1×ATR(14)`,
sums over 30 bars, normalizes, EMA(3)-smooths. Buy = `ADX>30 and TTI>signal and
NAF>16`; sell = `NAF<-9`. Percentile calibration (16/28/35/-9/-22) is cited to "717
stocks/360k observations" with no dataset disclosed (**Unverified** — must be
recalibrated on NSE data, not imported). All local calc on daily OHLCV; fully
NSE-transferable (no USD floors). New composite vs the codebase (ADX today only
appears inside an ML feature vector, never as a standalone trend-thrust signal).

### pead_screener.txt — "PEAD Screener" (Post-Earnings Announcement Drift)
**In plain English:** Anchors on the day a stock reacted to its earnings (D0), then
tracks whether the move keeps drifting afterward and whether the volume/close pattern
looks like real institutional buying — split into Early (days 0-4), Mid (5-9), and
Late (10+) accumulation tiers — plus 6 other earnings-surprise and volume metrics.

**For a model:** Pine v6 `indicator(title="PEAD Screener", overlay=false,
max_bars_back=150)`. D0 detection: finds the TradingView-marked earnings bar via
`request.earnings`, then refines ±1 bar by `max(volumeZ,0)×rangeExpansion` (a hard ±1
cap from the TV-marked bar). SUE/SURGE (earnings/revenue surprise z-scores) need
`earnings.estimate`/`"SALES_ESTIMATES"` — **consensus analyst estimates**, a stronger
data requirement than an event date. SUV (volume z-score, ported from Clean Volume,
duplicate of that file's SUV — count once), % from D0 High, Pocket-Pivot count since
D0, and the Institutional-Buying 3-tier detector (Early: D0 relvol>3 + D0/D1
close-location-value gates; Mid: post-D0 volume ratio>1.5 + positive consistent D5
drift; Late: D10+ drift with either elevated or below-normal volume) all need only an
**earnings-date marker**, not estimates — a materially lower bar. Strong ATR Drift =
`(close-D0_close)/D0_ATR_dollars > 1.5` after 5+ days. **NSE note:** no USD floors
anywhere in this file; the D0-anchored machinery is fully transferable *if* the
owner's earnings/results feed actually covers event dates (coverage is uncertain —
check before committing effort). New vs the codebase: no event-anchored institutional
tier or ATR-normalized drift exists today.

### clean_volume_suv.txt — "Clean Volume (SUV)"
**In plain English:** The volume-analytics engine the other scripts borrow from.
Colors a volume bar by how statistically unusual it is for *this* stock (SUV), adds a
version that also accounts for how big the price move was (VASUV), tracks whether a
volume surge on a gap day turns into weeks of sustained accumulation or fizzles out in
one day (CumSUV), flags Morales/Kacher-style "Buyable Gap Up" and IBD-style "Power
(Earnings) Gap" days by gap size relative to volatility (not a flat %), and rolls
several of these into one "Institutional Footprint Score."

**For a model:** Pine v6 `indicator("Clean Volume (SUV)", shorttitle="CleanVol",
overlay=false)`. SUV = `(volume-SMA(volume[1],30))/stdev(volume[1],30)`. VASUV = a
rolling 30-bar OLS regression of `log(volume)` on `|log(return)|`, VASUV is the
standardized residual (volume surprising *given the move size*, distinct information
from SUV). CLV and VWAP-deviation are each z-scored against their own 30-day history
(VWAP is approximated on daily bars by `VWMA(close,5)` — no true intraday VWAP
available). IFS = `(SUV×0.30 + CLV_z×0.29 + VWAPDev_z×0.26 + VASUV×0.15) ×
directionSign × deltaMult`; the weights are cited to "IC analysis on 4,500+ PEAD
events" with no dataset disclosed (**Unverified** — do not import the weights as-is).
CumSUV accumulates `max(0, SUV-0.5 noise floor)` per day since a qualifying gap,
penalizes closes below the prior low, expires after 40 days — the one mechanism here
that separates a one-day spike from sustained accumulation. BGU = gap above prior high
`>=0.75×ATR(40)` + volume z-score gate + above 50-SMA + green candle. PEG/Power
Earnings Gap = IBD-canonical 10%+ gap / 2×+ volume / upper-third close, optionally
requiring a coincident earnings event. Coil detection = Ants-TTT-style tightness plus
`SUV<1` and a minimum-average-volume liquidity floor (illiquid names can't fake
"tight"). Footprint-derived features (delta ratio, POC, order-flow BGU filter) need
`request.footprint()` (TradingView Premium/Ultimate order-flow data) — **not
NSE-transferable**, no equivalent data source. Projected/intraday RVOL — **not
transferable** (EOD-only, no intraday feed). **NSE note:** the core volume-analytics
stack (SUV/VASUV/CLV/VWAPDev/CumSUV/coil) has no USD floors and transfers cleanly;
BGU/PEG extend the existing EP/gap setup family with ATR- and volume-z-relative
sizing instead of the family's current flat-% gap gate.

---

## 16_primetrading/

Three Pine scripts from the PrimeTrading gitbook (Alex, TradersLab —
`https://traderslab.gitbook.io/primetrading/`), saved 2026-09-27 for local study
only. All three are offered as direct, unauthenticated `.txt` downloads on their
gitbook pages; the 21dma-structure page states explicitly that "the creator of
this script has made it open-source, so that traders can review and verify its
functionality" — the other two carry no explicit licence statement but are
distributed the same way. TradingView House Rules + author licence apply: not
redistributed beyond this local copy; SatMaps reimplements ideas, never copies
code. Reviewed in `design/knowledge/PRIMETRADING_GAP_ANALYSIS_2026-09-27.md`,
which cross-checks each idea against the codebase and the mericourt review
(`design/MERICOURT_SCRIPTS_REVIEW_2026-09-27.md`, rows 54–74) and proposes
Lab-queue rows 75–82 (two PrimeTrading ideas — the ATR-extension bands — merge
into mericourt's existing row 68 rather than duplicating it).

### 21dma_structure_v7.3.pine.txt — "ADJUSTABLE MA STRUCTURE" (`ADJ-MA-STRUCT`)
**In plain English:** Draws three moving averages at once — one through the
day's highs, one through the closes, one through the lows — around a default
21-day EMA. When all three are climbing, the middle line turns gray (uptrend);
when all three are falling, it turns pink (downtrend); anything mixed just
keeps the last color, so it doesn't flicker on you. The gap between the top
and bottom line is shaded as a "structure zone" — price bouncing around inside
it is chop, not real trend. This is the author's own primary chart indicator:
"aside from a few key lines to help define structure and pivots," it's the
only thing left on his charts.

**For a model:** Pine v6 `indicator('ADJUSTABLE MA STRUCTURE', shorttitle='ADJ-MA-STRUCT',
overlay=true, max_lines_count=500)`. Original by BalarezoCapital, modified by
PrimeTrading. Three bands: MA of `high`, `close`, `low`, independently
configurable daily length/type (`dailyLength` default 21, `dailyType` default
EMA) and weekly length/type (`weeklyLength` default 10, `weeklyType` default
SMA) — auto-switches by chart timeframe. Trend state: all 3 MAs rising →
center line gray; all 3 falling → pink; mixed → holds `lastBarColor`. Optional
bar-coloring (`changebarcol`): bullish when close is above all 3 MAs; bearish
either when high is below the lowest MA (`useHighBelowCondition` on) or only
when close is below all 3 MAs (off); everything else gray. Structure zone =
gray-shaded fill between the high-MA and low-MA lines. No alerts, no
`request.*` calls — pure local OHLC math, fully NSE-transferable. Conceptually
the input construct for both `16_primetrading/21dma_structure_cycle_counter_v1.1.pine.txt`
(counts bars in the "above structure" state) and Lab row 75 (colour-state as
an edge-table feature) and row 39 (P8 exit trail, which tests the low band as
a trail line against a 10-EMA trail).

### 21dma_structure_cycle_counter_v1.1.pine.txt — "21DMA Structure Counter (EMA/SMA Option)"
**In plain English:** Takes the same triple-MA structure above and counts how
many days in a row price has stayed above it — a running "how long has this
trend been going" clock. It then compares today's count to the stock's own
10-year history of such runs (via a z-score) and colors the bar gray/yellow/
orange/red/fuchsia as the run gets more and more statistically extreme. A very
long run (red/fuchsia) is a trend that's been going for longer than almost any
prior run in this stock's history — worth asking whether it's due for a rest.
Can optionally shade the background using NASDAQ breadth or VIX as a second
context signal.

**For a model:** Pine v6 `indicator("21DMA Structure Counter (EMA/SMA Option)",
overlay=false)`. Rebuilds the same triple-MA structure locally (`ma_type`
EMA/SMA, `ma_len` default 21) rather than importing the sibling script. State
machine: increments a run counter while `close` (or `high`, per
`use_high_below`) stays above the lowest of the three MAs; resets after
`reset_days` (default 4, range 1–10) consecutive bars below. On each reset,
the completed run length is pushed into a history array capped at 2,500
entries (~10 years of daily bars); the live count is z-scored against that
history's mean/stdev, with +1σ/+2σ/+3σ threshold lines (colors configurable).
Optional breadth overlay via `request.security` on one of NDFI (NASDAQ
%>50DMA), NDTH (%>200DMA), NDTW (%>20DMA), or VIX, with configurable
high/low shading thresholds (default high threshold 70) — **not NSE-relevant
as-is**: these are NASDAQ-specific breadth tickers and would need an
India-market breadth substitute (e.g. SatMaps' own MBI) before the shading
half of the script means anything locally; the core per-stock cycle-counter
math has no USD/US-index dependency and is fully NSE-transferable. Feeds Lab
row 76 (per-stock cycle-age z-score as a late-entry/late-exit feature,
extending master-spec row 43's index-level cycle clock to individual names).

### atr_extensions_sizing_v7.pine.txt — "ALEX - ATR Extensions + ADR + Table + Position Sizing"
**In plain English:** A data-table overlay for one question: "how stretched is
this stock right now, and by how much?" It shows ATR% and ADR% (how big a
day's range typically is, as a percentage of price), how far price sits from
its low of day, and — the main event — how many ATRs away price currently is
from its 21-day and 50-day moving averages. It also draws optional
horizontal lines at configurable ATR-multiple "extension" targets, changes
color when a distance crosses a threshold, and includes a built-in
position-size calculator.

**For a model:** Pine v5 `indicator(title="ALEX - ATR Extensions + ADR + Table
+ Position Sizing", overlay=true)`. Metrics: ATR% of price; ADR% (average
daily range as % of price); Low-of-Day distance/price; ATR-normalized distance
from a configurable "Short MA" (default 21) and "10 WMA" (weekly, default),
each independently EMA/SMA-selectable, computed on **daily-timeframe data
regardless of chart timeframe** (`request.security(...,"D",...)`-style daily
anchoring per the page's own description). Extension-target lines are drawn
at configurable ATR multipliers (page default 2.0×) from each MA; colour
thresholds default to 2.0 and 5.0 (ATR-distance units) for automatic colour
changes and optional chart-symbol plotting when a threshold is breached.
Includes a position-sizing calculator (inputs not confirmed beyond the
feature-list text — **Unverified**: read the actual input block in this file
before wiring any UI to it). No explicit open-source licence statement on the
gitbook page (unlike the sibling `21dma_structure_v7.3.pine.txt`), but
distributed the same way (direct unauthenticated `.txt` download) —
**Assumption: treated as open-source on that basis — tell me if wrong.**
Author's own "Best Practices" (not a validated NSE rule): primary extension
targets 1.5–2.0× ATR, secondary 2.5–3.0×, avoid chasing beyond 3×. Feeds Lab
row 68 in `design/MERICOURT_SCRIPTS_REVIEW_2026-09-27.md` (ATR-multiple
extension-risk banding) as an additional band-parameterisation to sweep, not
a separate row — mericourt's `stockbee_screener_mb_ep.txt` already proposes
the same `(close-MA)/ATR` construct for that row.

---

## 20_trend/

### persistency.txt — "Persistency with Moving Averages"
**In plain English:** For four moving averages (EMA 10/21/50/200 by default) it
counts how many days in a row price has closed above (or below) each one. Long
streaks = a persistent, institutional-quality trend; a flip after a streak is a
"decisive exit" signal. A table shows the current streak, the longest streak over
1/3/5/10 years, and the return since the current run began. Has hidden data-window
outputs so TradingView's Pine Screener can scan on the counts.

**For a model:** Pine v6 `indicator("Persistency with Moving Averages", overlay=true,
max_bars_back=5000)` (© finallynitin). `updatePersistency()` state machine per MA:
in a positive run, a crossover arms a pending exit at the trigger bar's low; `low <
exitLevel` flips the count to −1 (exit), otherwise the run extends (decisive-exit
mode; non-decisive mode is plain above/below counting). Max persistency =
`ta.highest(count, barsInPeriod)` with bars/day estimated from 10-bar time deltas
(assumes 24×7 calendar — inflated intraday, but gated to daily+ TFs). Per-MA run
return since last signal; hardcoded benchmarks (10→21, "20"→42, 50→63, 200→252
bars) — the 20MA benchmark applies to MA slot 2 even at length 21. Hidden
`display.data_window` plots expose the counts "for Pine Screener". Four
copy-pasted per-MA state blocks; no alertconditions. Generic (no NSE logic).

---

## 30_volatility/

### chop.txt — "ChopScore"
**In plain English:** One number that says how choppy (directionless) the recent
market is: it looks at how much of each day's range actually went somewhere (body)
versus wick, averaged over ~1000 bars. Blue <50 = trending, green 50–55, orange
55–60, red ≥60 = maximally choppy. High chop kills breakout strategies; this is the
"should I even trade today" gauge.

**For a model:** Pine v5 `indicator("ChopScore", overlay=true)` (© SelfUnmade, MPL 2.0).
`bw_ratio = body_pct/lh_pct*100`, `choppiness = 100 − bw_ratio`, SMA-smoothed over
`length` (default 1000, clamped to `last_bar_index` on short charts). NOT the
standard Choppiness Index — a homegrown proxy, and the body% denominator switches
between open (up bars) and close (down bars), making the metric slightly
inconsistent bar-to-bar. Single table cell output, color-coded; no alerts.

### rmv.txt — "Relative Measured Volatility (RMV)" *(renamed from rmv.md — it is Pine v5 code, not notes)*
**In plain English:** Rates today's bar from 0–100 for how "loud" it was versus the
loudest of the last few bars. Very low scores mean the stock has gone quiet and
tight — the coiled-spring look (VCP) that often precedes a big breakout. It layers
on top a full A+ setup scanner that mirrors popular Indian Chartink "Tightness" and
volume dry-up (VDU) scans, and grades setups ➊–➍ by confluence. Built and
validated for NSE daily charts per its header.

**For a model:** Pine v5 `indicator("Relative Measured Volatility (RMV)", overlay=false)`
(© 2026 Triyambak). Numerator: body if today's range ≤0.75×ATR(5)[1] or a rejection
bar (both open+close in upper half of range), else full range. Denominator:
`max(ATR(3)[1], max(range,3)[1])` — today excluded so expansion doesn't inflate its
own baseline. `RMV = min(ratio×50, 100)`, SMA(5) smooth. Zones: very-tight 10 /
tight 15 / warm 20. A+ = mirrored Chartink Tightness scan (range ≤ ATR(3), low ≤
EMA10×1.04, close ≥ EMA10×0.99 and ≥ EMA21/50/200, notRunaway, close ≥ open×0.985,
day ≤ +4%, ≥ −1%, prev day ≤ 7.5%, 2-day sum ≤ 7, close ≥ 0.9×7-day high, not 9
up-days) OR VDU dry-up scan (volume ≤ 0.5×EMA21 vol-EMA or 90/365-day lowest, EMA
stack, close ≤ EMA10×1.06, no ≤−5% day in 7), gated by RMV ≤ 15. Ranks ➊ (A+
AND RMV trough) … ➍; 10 boolean screener columns exported to data window; alerts on
tightness crossunders and A+ formation. Header documents the reading guide and
states it was independently validated for VCP-style setups on NSE. Universe filters
intentionally omitted (scan-side responsibility). No known bugs.

---

## 40_volume/

### Purple dot code.txt — "Combined Up down with volume"
**In plain English:** The simplest file here (14 lines): paints a purple dot under
any bar that moved 5%+ in one day **on** at least a million shares — the
unusual-volume big-move flag. Superseded in spirit by `simple vol.txt` but kept.

**For a model:** Pine v4 `study("Combined Up down with volume", overlay=true)`.
Inputs: volume threshold (1,000,000), % threshold (5), combine toggle. Purple circle
below bar iff `abs(roc(close,1)) ≥ per AND volume ≥ vol`. No alerts, no screener
output. 1M-share default fits liquid NSE cash names.

### evwap.txt — "EVWAP"
**In plain English:** Draws two special VWAPs anchored on earnings: one starting on
the earnings day, one starting the day after. Institutions re-price a stock around
earnings, so these lines often act as support/resistance for weeks after the
report. Also marks the earnings bar with an "E".

**For a model:** Pine v5 `indicator("EVWAP", overlay=true)` (© SelfUnmade, MPL 2.0).
Earnings detection via `request.security('ESD:'+prefix+';'+ticker+';EARNINGS','D',
close[1], gaps_on, lookahead_on)` — the standard non-repainting daily pattern; only
for `syminfo.type` stock/dr. EVWAP 1 anchored on the earnings day; EVWAP 2 on the
first session strictly after. Pairs conceptually with the earningspulse.ai page
dump in `90_reference/EP.*`. Depends on TradingView's ESD earnings feed — verify it
resolves for NSE symbols before relying on it on Indian charts. The "E" marker
prints on every bar of earnings day, not just the first.

### simple vol.txt — "Adv Simple Volume With Pocket Pivots"
**In plain English:** Colors the volume bars to tell you four things at a glance:
unusually quiet (dry-up — often precedes a move), a bullish or bearish "pocket
pivot" (an up/down day whose volume beats all the opposite-direction days of the
last two weeks — a Wyckoff/Morales-Kacher accumulation tell), or just heavy
buying/selling. Can also flag when the last N days were all bullish pocket pivots
(streak = strong accumulation), and that streak is exported for Pine Screener
scanning.

**For a model:** Pine v6 `indicator("Adv Simple Volume With Pocket Pivots",
shorttitle="Simple Vol PP", overlay=false, format=format.volume)`. Bull PP = up bar
with volume > max down-bar volume of last 10 bars (Gil Morales/Chris Kacher
definition); bear mirrored. Dry = volume ≤ 20% of SMA50(volume). Color priority dry
> bullPP > bearPP > high-down > high-up > noise. `blueStreak` (default 2
consecutive bull PPs) exported as 1/0 data-window column. Alerts for all four
events. "Consecutive blue days" marked NEW in comments — likely the owner's own
addition to a base script (no external author header). Clean.

### ss rvol.txt — "Strong Start RVOL Dashboard"
**In plain English:** A paste-in watchlist table (up to 40 NSE tickers) that shows
each name's relative volume and % change at the open and awards a ★ "Strong Start"
when a stock opens up and never dips meaningfully below yesterday's close —
heavy-volume names holding gains in the first minutes. Rows are tinted and sorted
so the heaviest-volume movers float to the top. Built around Chartink output (bare
tickers auto-prefixed with NSE).

**For a model:** Pine v6 `indicator("Strong Start RVOL Dashboard", overlay=true)`
(© finallynitin; credits @FreeThinkEd original, Manas Arora for the Strong Start
concept). RVOL = volume / SMA(volume[1],20) on daily data via one `request.security`
per symbol (up to ~40 — sits at TradingView's security-call budget). Strong Start =
open > prior close AND day low ≥ prior close × 0.995 (hardcoded `SS_LOWMULT`).
Sorts by RVOL / Chg% / SS-first; top 50% by RVOL tinted green/red/amber at Chg%
±1.5 thresholds; corner box reports the chart symbol itself. NSE default exchange;
no alerts.

---

## 50_market_structure/

### sl.txt — "Swing-Level Z-Score Oscillator"
**In plain English:** Measures how stretched price is versus the average of its own
recent swing highs/lows, in standard deviations. Beyond +2 = price is far above
where swings have been clustering (extended); below −2 = washed out; the zero line
is the momentum pivot. Presets for short/standard/long-term swing definitions.

**For a model:** Pine v5 `indicator("Swing-Level Z-Score Oscillator", overlay=false)`.
Stores the last N+1 close pivots (ta.pivotlow/high); expected value = mean of all
pivots except the newest; error = close − expected; `z = error / sqrt(SMA(error[1]²,
stdDevLength))`. Presets: Short (pivots 1/1, σlen 10, N 5), Standard (10/10, 100,
10), Long (20/20, 200, 20). Gradient histogram + line, ±1/±2σ hlines with fills,
alerts on ±2 crosses and zero-crosses plus a generic state-change `alert()`.
Variance uses `error[1]` (one-bar lag) and SMA-of-squares rather than true rolling
variance; dropping the newest pivot is deliberate. No external attribution header.

### snr.txt — "Support & Resistance KDE"
**In plain English:** Scans the last ~400 bars for swing highs and lows, finds where
they cluster (kernel density), and draws the five strongest clusters as
support/resistance zones, plus a distribution profile on the chart's right edge
showing where price has historically pivoted most. Zones separated by at least
1.5×ATR so they don't overlap.

**For a model:** Pine v5 `indicator("Support & Resistance KDE", overlay=true)`
(© Satoh.K). Collects pivots (10 left/5 right) with each pivot's bar range as
bandwidth, prunes beyond lookback 400; on `barstate.islast` scans the price range
in 100 steps accumulating triangular kernel weight `1−|Δp|/width`; local maxima of
density sorted, rejected within 1.5×ATR(100) of an accepted level, top 5 drawn as
labeled boxes; dashed Range High/Low. The kernel is linear/triangular — KDE in name
only. Heavy O(steps×pivots) loop runs once on the last bar; O(n²) bubble sort on a
tiny N. Same author as supertrend.txt (related but distinct).

---

## 60_dashboards/

### Market Monitor.txt — "Market Monitor"
**In plain English:** A table of 20 NSE sector indices (Metal, Pharma, IT, Bank,
Power, Defence, Realty…) showing each one's return over 1 day to 12 months,
color-coded and sortable. Use it to see where money is rotating — which sectors
lead this week/month and which lag. It displays; it never signals.

**For a model:** Pine v6 `indicator("Market Monitor", overlay=true)` (© finallynitin).
20 symbol inputs defaulting to `NSE:CNX*`/`NSE:NIFTY_*` sector indices (plus
`BSE:OILGAS`, `BSE:POWER`); per-symbol return = `request.security(symbol, tf, close)`
vs `close[1]` on the selected timeframe (default 1W). Bubble-sorts symbols for
desc/asc/alphabetical modes; theme/position/size inputs; NSE prefixes stripped in
display. The "Alphabetically" path converts titles via `str.tonumber` — a dead code
path for text titles. 1D mode repaints intrabar by construction. No plots, no
alerts — pure table.

---

## 70_ml_statistical/

Five scripts attempt learning-in-Pine. Two are genuine gradient-trained networks
(dml, mfe-adjacent), three are KNN-family classifiers (lorentzian, rp, supertrend).
Treat all as reference implementations, not validated edges.

### dml.txt — "Deep Machine Learning [SatohK]"
**In plain English:** A real neural network (with layers, backprop, and an Adam
optimizer) written entirely inside a TradingView script. Every bar it trains a
little on recent history and then outputs its guess of where the market is headed,
with an uncertainty band. The most ambitious file here; also the heaviest to run.

**For a model:** Pine v6 `indicator("Deep Machine Learning [SatohK]", overlay=false,
max_bars_back=3000)`, imports TradingView/ta/9 (personal/private use only per
header). Custom dense-layer NN: optimizer SGD/Momentum/RMSprop/Adam (default Adam,
lr 0.001, L2 1e-4), 2 hidden layers × 8 nodes, Sigmoid activation, dropout 0.2 with
MC-Dropout (10 samples) for a 95% CI box projected 5–20 bars ahead. Features
Z-scored over 500 bars: RSI(14), CCI(20), BB %B on by default; Stoch/MFI/CHOP off.
Target: pivot-state classification (pivots 20/20 → HH/LL wave states ±1/±2 encoded),
lag-corrected; per-bar online training on a random historical sample, Kalman-smoothed
output. Plots Oracle stepline + histogram with 2σ gradient, signal EMA(9) circles,
buy/sell labels, `alert()`/`alertcondition` at ±0.5, full network dashboard table.
Hardcoded `predict_period=0` and `hh_ll_mult=1.0` (the ±2 state is dead code);
pivot targets are hindsight-derived; computationally heavy. Same author as mfe/snr/
supertrend.

### lorentzian open.txt — "Machine Learning: Lorentzian Classification v2.0"
**In plain English:** A k-nearest-neighbours classifier: it looks for the 8 moments
in history that most resemble "now" (measuring similarity in a way that weights
big differences less — the Lorentzian trick) and votes on whether the next 4 bars
go up or down. Filters remove low-quality regimes; a kernel-smoothed trend line
must agree before a signal prints. One of the most popular public ML indicators on
TradingView; this copy is a modified variant focused on entry signals.

**For a model:** Pine v6, imports jdehorty/MLExtensions/2 + KernelFunctions/2.
Features (up to 5): RSI(14,1), WT(10,11), CCI(20,1), ADX(20,2), RSI(9,1) default;
neighbors=8, max bars back 2000; approximate NN loop steps every 4th bar; distance
= Σ log(1+|Δfeature|); label = src[4] < src ? short : long. Filters: volatility
(on), regime (on, −0.1), ADX/EMA200/SMA200 (off). Signal gated by Nadaraya-Watson
rational-quadratic kernel (h=8, r=8, x=25, lag=2) when "Trade with Kernel" on; exits
fixed 4-bar or kernel-flip dynamic. 8 alertconditions; hidden `backTestStream` plot
(±1/±2) for external backtest adapters; live win-rate table via `ml.backtest`
(self-described as calibration-only). This txt is a MODIFIED variant of the public
script — the "Solid" bar-color mode states it matches the MQL5 port (not in the
original). Known bugs: calls `ml.init_table()` but defines local `init_table()`;
`update_table()` takes an unused `stopLosses` param; per-bar label.new spam
(capped at 500). The unmodified original is printed in
`90_reference/lorentzian_classification_jdehorty_original.pdf`.

### mfe.txt — "MFE (Market Fractal Entropy)"
**In plain English:** Learns what a stock's "normal" waves look like (how steep,
how deep the pullbacks, how far the extensions) in four market personalities, then
scores how surprising the current wave is. Positive = familiar bullish territory;
negative = familiar bearish; extremes (beyond ±90) = statistically unusual
conditions. Think of it as a lie detector for the current move: is this wave
business as usual, or something the stock never does?

**For a model:** Pine v5 `indicator("MFE (Market Fractal Entropy)", overlay=false)`
(© SatohK; header asks to be contacted before modification). Learns per-quadrant
(uptrend HH_HL / expansion HH_LL / contraction LH_HL / downtrend LH_LL) distributions
of pivot-wave features (slope, retracement, extension, distance, residual drift)
into `FeatureHist` arrays; robust z = (val − med)/(MAD×1.4826) tanh-clamped ±5;
per-feature information = sign(z)·z²/(2·ln2); adopts the quadrant with least total
surprise; evaluation uses provisional pivots so the score updates before pivot
confirmation. Total info Tukey-fenced, soft-clipped, scaled ±100, Kalman-smoothed,
EMA(20) signal line; fills at ±90/±50. Pivot detection 2/2 with ATR(10)×2.0 filter,
strict alternation. No alerts. Redundant unreachable ternary in the negative-fill
branch; scale/pivot offsets hardcoded.

### rp.txt — "Reversal Probability & Signals" *(renamed from rp.md — still wrapped in chat/Notion markdown artifacts (`**`, `\_`, `&#x20;`) and will NOT compile until de-markdowned)*
**In plain English:** Watches eight slow/fast CCI-style gauges and answers one
question as a percentage: how likely is it, based on similar past patterns, that
the current bar is THE bottom (or top) before a new swing starts? When the
estimated probability spikes past 80% and then fades, it prints a reversal signal
triangle on the chart.

**For a model:** Pine v5 `indicator("Reversal Probability & Signals", overlay=false)`
(author requests contact beyond personal use). KNN classifier: 8 custom CCIs
(lengths 20/25/30/40/50/100/200/400) on `low` (BOTTOM) or `high` (TOP) mode;
custom CCI = (src − SMA(src[1],len)) / mean-abs-dev(src[1],len) — no 0.015 scaling
constant despite the comment. Targets: `ta.pivotlow/pivothigh(src, 5, 10)`, labeled
only when the new pivot is an LL/HH; features shifted back by right_bars=10 so
training is not look-ahead. K=80 (dynamic, forced odd), 200 samples/class balanced,
10% random acceptance for non-target sampling (non-reproducible runs), Euclidean
distance; probability = target share of neighbors ×100. Histogram with 80/50/20
hlines; signal = prob crosses under 80 after being ≥ 80; triangle on price pane via
`force_overlay`. BOTTOM colored red / TOP blue (swapped-looking defaults). Needs
de-markdown-ing before any use.

### supertrend.txt — "AI-SuperTrend (KNN Machine Learning)"
**In plain English:** A standard SuperTrend (the popular trailing-stop trend line),
but every flip must be confirmed by a small k-NN model that checks twelve market
features (RSI at three lookbacks, price-vs-average, choppiness) against history.
If the model's confidence in the new direction is under 90%, the flip is vetoed.
Fewer whipsaws than a plain SuperTrend.

**For a model:** Pine v5 `indicator("⚡AI-SuperTrend (KNN Machine Learning)",
overlay=true, max_bars_back=2000)` (© SatohK). Base `ta.supertrend(2.0, 10)`;
supervised labels = ST direction neutralized to 0 within 5 bars of flips; 12
Z-normalized features over 1000 bars: RSI(20) at t/t−10/t−20, close-vs-MA(20)%
deviation at 3 horizons (MA type selectable incl. HMA/ZLSMA), RSI-vs-its-SMA(10)
distance at 3 horizons, Choppiness(14) at 3 horizons. "PCA compression" (default
on) is a misnomer — a fixed weighted sum of 4 normalized groups, not eigendecomposition.
KNN: K=10, window 1000 stride 10, Minkowski p=2, Gaussian neighbor weighting
(σ = median of K distances); signal when prob_up crosses 0.9 merged with ST
direction state. Plots colored ST line, flip labels, "Pred xx.x%" labels,
confidence-gradient barcolors; long/short alertconditions (message typo "Siganl").
Same author as dml/snr/mfe; KNN pattern shared with rp.txt but different
features/target. Contrast with `80_strategies/str.txt`, which gates a SuperTrend
with a transparent rules-based score instead of KNN.

---

## 80_strategies/

Full `strategy()` scripts — TradingView's broker emulation can backtest them.
Default sizing/fees are the author's, not the owner's; do not read their P&L as
evidence. Two of the seven have NSE session logic (agni, newrange); nse breakout
reclaim is a signal engine (no exits) rather than a strategy.

### agni.txt — "AGNI MOMENTUM - Ultimate Swing Strategy"
**In plain English:** Enters when the Stoch-RSI lines cross in the direction of the
day's VWAP (above VWAP = buy, below = sell), keeps a stop 1.5× the average daily
range, aims for 3× the risk, trails the stop under recent lows, and forces flat
before the 15:29 IST close. Long-only by default. The one strategy here hardwired
for Indian session hours.

**For a model:** Pine v6 strategy (© — no header license), IST `GMT+530`,
`entrySession "0015-0000"`, forced `strategy.close_all` at 1529. Long:
`crossover(stochK, stochD) and close > vwap and in_session` (StochRSI 14/3/3);
short mirrored but disabled by default. SL = close ∓ 1.5×ATR(14); TP = 3R;
optional trailing ratchets `entry_sl := max(entry_sl, low[1])` — can jump the stop
above price on volatile bars (no cap). 100% of equity sizing. VWAP plot is
`display.none` dead code. Despite the "swing" title it force-exits EOD (intraday
behavior).

### ema pullback strat.txt — "EMA Pullback Trend Continuation"
**In plain English:** In an uptrend (50-day average above the 200-day), waits for
the stock to dip back to its 50-day average and then close back above it on strong
volume — the classic "buy the dip in a trend" entry. Stop under the recent swing
low; target 2.5× the average range. Shorts are the mirror image. No session logic —
timeframe-agnostic.

**For a model:** Pine v6 strategy, 10% equity per trade, 0.05% commission.
Regime `ema50 > ema200`; pullback = prior bar's low/close touched EMA50 from above;
confirmation = close back above EMA50 with `volume > sma(volume,20)` and RSI(14) > 40
(shorts: RSI < 60); `barstate.isconfirmed` gated. SL = 5-bar lowest low − 0.5×ATR(14);
TP = close ± 2.5×ATR — a fixed ATR multiple, so realized R varies with stop
distance. Regime bgcolor, PB↑/PB↓ markers, per-trade P&L labels, alert templates.
Clean; distinct logic from agni.txt.

### momentum sequence.txt — "Momentum Sequence Strategy [Herman]"
**In plain English:** A candle-pattern strategy: after a strong down candle, if the
next 5 candles are all green, all hold above that down candle's low, and each closes
higher than the last — that's an orderly absorption of selling → buy. Stop under
the original down candle's low; take profit at 1.5× risk. Long-only by default.

**For a model:** Pine v6 strategy (Herman), fixed qty, USD currency, commission
2.50/contract, slippage 1. Long setup: `close[N] < open[N]` AND N (2–5, default 5)
following candles each bullish, `low[i] > low[N]`, strictly ascending closes; short
mirrored against the main candle's high, disabled by default. SL = main candle
low/high; TP = entry ± risk × rr (0.5/1/1.5/2R). Entries fill next bar open while
SL/TP reference signal-bar close, so realized R deviates slightly from configured.
The "Statistics Table" only displays settings, not stats. No alerts, no NSE logic.

### newrange.txt — "Strategy: ORB"
**In plain English:** Opening-range breakout for the Indian market: builds the
high/low of the first 15 minutes (0915–0930 IST), then buys a confirmed break above
that range (or yesterday's high) when RSI is bullish and volume is above average;
mirror for shorts. Stop under the 7-bar low minus ATR, target 2× risk, and flattens
everything at 15:00 IST. Also plots VWAP and yesterday's levels as context, and can
fire alerts carrying stop/target text.

**For a model:** Pine v5 strategy (`'Strategy: ORB'`, ₹1,00,000 capital). ORB
accumulated in session; PDH/PDL/PDC via `request.security(...,"D",[high[1],low[1],
close[1]], lookahead_on)` — repaint-prone pattern. Long: cross of orb_high or PDH +
green candle + RSI(14) > 50 + volume > 1.0×SMA20 (both togglable); SL = 7-bar low −
ATR(14); TP = RR 2.0; `strategy.close_all` at 1500 IST (toggle). EOD alert can emit
ORB/PDH/PDC/PDL/VWAP summary. Known typos ("ignoreMementumVolume", "Strengh
Settings"), an RSI tooltip contradicting its own default, mislabeled exit comments
when SL/target both true, dead `is_newbar()`. The older, simpler sibling of nse
breakout reclaim.txt (same session/level vocabulary).

### nse breakout reclaim.txt — "NSE Breakout Retest Reclaim v6"
**In plain English:** Not a strategy — a signal engine for the classic 3-step
breakout play: (1) a quality BREAKOUT above yesterday's high / the day's opening
range / a 10-day high on 1.5× volume, (2) a RETEST of the breakout zone that holds,
then (3) the BUY when price reclaims the zone. Each stage has a bar deadline, and
the whole setup is voided if the opening gap was too big, volume fades, or price
loses VWAP. Fires Setup / Retest / Entry alerts; exits are yours to manage.

**For a model:** Pine v6 indicator (`"NSE Breakout Retest Reclaim v6"`, NSE BRR v6).
Session 0915–1530, skips first 5 bars; levels PDH / first-5-bar high / ORB15 /
10-day high (all on); zone = level ± 0.20×ATR(14); quality gate = gap in −3%..+4%
(vs prev daily close via `request.security`) + close>VWAP with VWAP rising + bar
RVOL ≥ 1.5 (len 20) + day-pace RVOL ≥ 1.1 (cumulative volume vs same-bar-of-day
average of last 5–10 days) + breakout candle not > 2.0×ATR. State machine (per-day
reset): setup → retest (zone touch, holds zone low and VWAP, ≤ 8 bars) → entry
(reclaim of zone high AND retest high within 4 bars, RVOL ≥ 1.2). Plots levels,
VWAP, teal zone, SET/RT/BUY shapes; 3 alertconditions. No SL/target logic — pure
entry signaling. Day-pace lookback assumes identical bar counts across days
(half-days skew it); unrolled near-duplicate prevCum1..10 blocks. The most
sophisticated NSE-specific file in the folder.

### quantflow.txt — "BE-QuantFlow: Adaptive Momentum Trading"
**In plain English:** Builds two scores from each day's candle: how much of the
true range closed "bullishly" vs "bearishly", weighted over the last 50 bars. When
a score escapes its recent statistical band, it enters; stops trail by ATR, it can
flip position on an opposite signal, takes half off at 1R, and has a "ghost mode"
that re-enters the next morning if the prior direction still holds after the 15:10
IST square-off. Shorts off by default.

**For a model:** Pine v6 strategy (`BE-Q_MT_1`, overlay=false), capital 9.9M,
fixed qty 2, `calc_on_every_tick`. Scores: bull_w = TR×(close−low)/range on up
closes, bear_w mirrored, linearly weighted over 50 bars, normalized to 0–100 by TR
sum. Entry zones = rolling mean ± 1.75σ of the last 30 cross-levels (armed after 30
crosses); sustain-confirm mode needs 5 bars plus candle agreement. Exits: ATR(14)
trailing stop (long 3.0× / short 2.0×) plus a hard stop one ATR(300) beyond;
opposite-signal-while-stopped prints "W" and auto-reverses within a 5-bar window;
partial 50% at 1R. `varip` arrays + `request.security_lower_tf(...,"1")` for the
15:10 IST square-off; ghost mode remembers qty across the square-off and resumes
next day if direction and the open candle agree. Dead code: `stoppedThisBar == 2`
never occurs (short-stop reversal goes via `trigger_buy` instead). Heavy per-bar
array math.

### str.txt — "SuperTrend Regime Confluence"
**In plain English:** Trades flips of a SuperTrend that adapts its width to the
market's mood: wider in volatile regimes, tighter in ranges. Every flip is then
scored 0–100 on five transparent checks (volume, price displacement, EMA alignment,
regime quality, distance from the band) — only flips scoring ≥ 65 are taken. Stops
and targets in ATR or percent, risk-based position sizing, no-leverage cap. The
script itself insists the score is rules, not machine learning.

**For a model:** Pine v6 strategy (© DefinedEdge), 5% equity/trade, 0.06% commission,
slippage 2. Regime from ADX(14) + ATR ratio (ATR/SMA(ATR,40)): >1.4 volatile (ST
multiplier ×(1+(ratio−1)×0.4), capped 0.5–2×), ADX<20 & <0.9 ranging (×0.85), else
trending. Hand-rolled ST (ATR 10, mult 3.0) with band ratchet; entries only on
bar-confirmed flips, 5-bar cooldown. Score 0–100: volume vs SMA20 (0–20),
displacement beyond band in ATR (0–25), EMA50 alignment/distance (0–20), regime
(0–15), prior band distance (0–20); threshold 65. SL modes ATR 6.0× / 3% / ST-flip;
TP RR 2.5 / 6% / none; optional ATR trail; sizing risk-% (5%) over stop distance /
equity-% / fixed, capped 90% of equity. Hidden data-window plots (score, mult, ADX,
regime). Comment explicitly disclaims ML — pair conceptually with
`70_ml_statistical/supertrend.txt` (KNN-gated sibling). Clean v6.

---

## 90_reference/

Non-Pine artifacts kept for provenance. Nothing here is executable.

| File | What it is |
|---|---|
| `lorentzian_classification_jdehorty_original.pdf` *(renamed from `793b80e2ac1472c5.pdf`)* | 18-page print of the ORIGINAL jdehorty "Lorentzian Classification" Pine v5 source (title line verified on page 1). Companion to the modified variant in `70_ml_statistical/lorentzian open.txt`. |
| `premium_lux_algo.pdf` *(renamed from `f267d3572fc4e354.pdf`)* | 14-page print of a Pine v5 indicator declaring itself "Premium Lux ALGO" — an all-in-one overlay (Smart Trail, TP Points, Reversal Cloud, Trend Tracker, S/R, PSAR, Range Filter, SuperIchi, TBO, ~16 SMAs). Commonly circulated paid/community script; treat as third-party reference only. |
| `EP.json` | 4,291,315-byte saved Next.js/RSC flight payload of the earningspulse.ai `/earnings` page (NOT valid JSON). Documents that site's default screener/chart settings: sort by filing_day desc, table mode, filters (indexMembership, optionable, opportunityRating, briefQuality), chart MAs 20/50/200. Reference for an earnings-date idea; pairs with `40_volume/evwap.txt`. |
| `EP.txt` | Byte-identical duplicate of `EP.json` (both MD5 `620407e1ec7afd7e8ae67f6868cae446`, verified 2026-09-16). Kept both rather than delete — pick one to keep and delete the other manually if you want the 4.3 MB back. |

---

## Housekeeping / provenance log (2026-09-16 reorganization)

The folder was originally flat (all files at root). Moves and renames, none of
which changed file content (EP pair MD5 re-verified after the move):

| Original name | Now at |
|---|---|
| `Burst Power.txt` | `10_momentum_rs/Burst Power.txt` |
| `mswing.txt` | `10_momentum_rs/mswing.txt` |
| `MARs.txt` | `10_momentum_rs/MARs.txt` |
| `persistency.txt` | `20_trend/persistency.txt` |
| `chop.txt` | `30_volatility/chop.txt` |
| `rmv.md` | `30_volatility/rmv.txt` *(extension fix: file is clean Pine v5 code, not markdown)* |
| `Purple dot code.txt` | `40_volume/Purple dot code.txt` |
| `evwap.txt` | `40_volume/evwap.txt` |
| `simple vol.txt` | `40_volume/simple vol.txt` |
| `ss rvol.txt` | `40_volume/ss rvol.txt` |
| `sl.txt` | `50_market_structure/sl.txt` |
| `snr.txt` | `50_market_structure/snr.txt` |
| `Market Monitor.txt` | `60_dashboards/Market Monitor.txt` |
| `dml.txt` | `70_ml_statistical/dml.txt` |
| `lorentzian open.txt` | `70_ml_statistical/lorentzian open.txt` |
| `mfe.txt` | `70_ml_statistical/mfe.txt` |
| `rp.md` | `70_ml_statistical/rp.txt` *(extension fix; still needs de-markdowning before compile)* |
| `supertrend.txt` | `70_ml_statistical/supertrend.txt` |
| `agni.txt` | `80_strategies/agni.txt` |
| `ema pullback strat.txt` | `80_strategies/ema pullback strat.txt` |
| `momentum sequence.txt` | `80_strategies/momentum sequence.txt` |
| `newrange.txt` | `80_strategies/newrange.txt` |
| `nse breakout reclaim.txt` | `80_strategies/nse breakout reclaim.txt` |
| `quantflow.txt` | `80_strategies/quantflow.txt` |
| `str.txt` | `80_strategies/str.txt` |
| `793b80e2ac1472c5.pdf` | `90_reference/lorentzian_classification_jdehorty_original.pdf` |
| `f267d3572fc4e354.pdf` | `90_reference/premium_lux_algo.pdf` |
| `EP.json` | `90_reference/EP.json` |
| `EP.txt` | `90_reference/EP.txt` |
| `closed scripts.txt` | unchanged at root (0-byte placeholder, owner's file — intent unknown) |

Reading-order tip for models: this README first, then any file the task touches.
Strategy P&L defaults, ML claims, and "AI" labels in these files are the original
authors' marketing — none of it is verified on NSE data by this project; the
empirical base rates that DO govern SatMaps live in `SatMaps/CALIBRATION.md`.

Attribution-ID: attr-satmaps-indicators-catalog-20260916-001
