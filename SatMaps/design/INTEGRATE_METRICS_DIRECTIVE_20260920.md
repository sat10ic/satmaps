# Directive - Surface the real metrics; composites summarize, never erase

Attribution-ID: attr-satmaps-metrics-directive-20260920-046
Date: 2026-09-20 - From: Kimi (analysis) - To: the agent executing the v2 node graph
Priority: HIGH - Type: correction of a design over-reach - REVISED after live verification

## 0. The owner ruling (read first)

> Yes, I asked for composites and easier views, but that does not mean the individual scores and metrics
> do not get displayed at all - especially important ones like ADR, rVol. The V1 tool was very good already.

Rule going forward: a composite is a summary layer on top of the raw metrics, never a replacement. Raw values
are the evidence the composite is built from; hiding them breaks the no-fabrication rule (you cannot audit a
number you cannot see) and the owner trust. Composites answer glance. Raw metrics answer verify. Both ship.

## 1. Verified ground truth (all three layers checked live)

v1 payload - RICH (confirmed). Extracted window.DATA from market_map_2026-09-18.html: rows.cols has 91 columns
/ 2575 names. Present per name: adr20 atrp14 atrp20 clRange rangeUtil moveAdr rvol20 adtvCr reactor reactorSurge
reactorStreak reactorHist accum qRatio dRatio rs20 rs63 rs20Pctile rs63Pctile accel5 above20/50/200 distHi distLo
dist52Hi dist52Lo circuit circuitBand isT2T hazards ss fno baseHi baseLo baseYoung stage stagePrior setupAge z
thrust rmv tight wideBase eff20 rturn20 tradesRel20 deliveryConf pp ppStreak burst epCatalyst confidence
confFactors divergent closeVsVwap. v1 is NOT the problem - the data is all there.

v1 rendering - has the same disease v2 has. In build_theme_matrix.py:~2350-2376 (rendered by ui/js/app.js, not computed there)
is an 8-factor linear blend of rs_strength, volume, liquidity, base_quality, trend, delivery, close_strength,
catalyst. Grep confirms zero reads of rmv, reactor, reactorStreak, tight, thrust, stage, closeVsVwap, pp, burst
inside the scorer. They are emitted to the payload, rendered as tags/badges, but never combined. So the orphan
problem I flagged lives in v1 too - v2 inherited it.

v2 prototype - a fixture, not a build. design/prototype/rts_data.js:
- universe.symbols_in_cohort = 32 and units length 32 - a 32-name frozen fixture, not the 2575-name universe.
- composite_registry marks every composite EXPERIMENTAL / INSUFFICIENT - correctly labelled, but not real.
- proxy_formulas: coil=100*(1-min(atrp20,8)/8), accum=100*min(rvol20,3)/3, thrust=100*min(max(c1,0),8)/8.
  Toy linear rescales of real fields - no chop, no reactor, no VSCR, no slope, no divergence.
- rts_histories.js is cohort-frozen REAL computation (build_rts_histories.py imports v1 compute_rmv + unidesk activity_score); the gap is full-universe nightly regeneration, not fabrication.

Net: v1 has all the raw data but does not fuse it; v2 has the fusion shape but on fake data and a 32-name subset.
Neither currently shows the real composites computed from the real 2575-name universe.

## 2. The 15 scripts - exact logic (fetched, not skimmed)

| Script | Real formula / metrics | From bhavcopy? |
|---|---|---|
| Swing Data (jfsrev) | ADR%=(avgH-avgL)/price*100; ATR (Wilder); LoD dist=(price-dayLow)/ATR; Float%; Avg$Vol=avgVol*avgPrice; Projected Vol (intraday); sector RS rating | ADR/ATR/LoD/AvgVol YES. Float% NO - needs float feed. Projected Vol intraday-only - skip (EOD). |
| VARS (jfsrev, closed) | RS vs index calibrated to index volatility (hist-vol adjusted), histogram option, RS immediacy+persistence for low-risk entry | YES - need index series + hist-vol. Closed-source - reconstruct honestly, label UNCALIBRATED. |
| ATR% mult from 50-MA (jfsrev/Fred6724) | A=ATR%/price; B=%gain from 50SMA; multiple=B/A. Author takes partials at 7-10x | YES - pure OHLCV. Cheap, high value (overextension gauge). |
| AIO (SelfUnmade) | EMA10/20/50 deviation; RVol; ADR; 52wk-high proximity; 5-wk range; 50d avg vol + value(Cr); Bull Snort (vol+breakout candle); Inside Bar; Young Trend (EMA20xEMA300); low-RVol marker; VWAP; BSE-vs-NSE listing check | Mostly YES. BSE/NSE needs exchange listing data - if absent, omit. |
| ChopScore (SelfUnmade, open) | body/range ratio, smoothed over lookback. <50 clean, 50-55 moderate, 55-60 messy, >=60 very choppy | YES - pure OHLCV. Complements RMV (structure vs range). |
| Volume Score / VSCR (SelfUnmade) | RVol(50d); HV1Y / HVQ; Pocket-Pivot Vol (>2x avg, > highest down-vol in 10d); VSCR = cumulative Sum(RVol/100) over 90d, up-day candles only | YES - pure OHLCV. Long-window accumulation sibling to reactorStreak. |
| Trend Intensity (SelfUnmade) | 5EMA/65EMA ratio; min bullish/bearish intensity from 500-bar history, per-stock; green/red/yellow regime | YES - needs 65EMA + 500-bar history. Upgrades binary above/below to intensity. |
| DTC-Intra (rohit, open) | Strong Start = gap-and-hold (open>priorClose, low never back below by tolerance); Burst ranker (count of 5/10/17% days); RVol; ADR; session boxes | Intraday - borrow the gap-hold concept only; skip session mechanics. Burst ranker YES from daily. |
| DTC-AIO-India (rohit) | Multi-TF ADR; RVol in Cr; proprietary Strength (burst freq/magnitude); quarterly EPS+sales YoY/QoQ; industry peer ranking (fetch-then-rank pool) | ADR/RVol/peer-rank YES (peer pool = own taxonomy). EPS/sales growth NO - needs fundamentals feed; omit. |
| PB Prior-Up-Move (UrgencyTrader) | swing high over lookback; prior up-move % from prior swing low; green-bar count in up-leg; PB% from high to current low | YES - pure OHLCV. Sharpens base_quality. |
| Swing Pullback % (UrgencyTrader) | PB% from swing high scanned strictly after peak; 8-12% sweet spot near rising 10/20EMA; weekly base-depth tiers (15-25% healthy, 40%+ loose) | YES - pure OHLCV. Base-depth tier maps to your base store. |
| SVRO Dashboard (UrgencyTrader) | BUY confluence: price>VAH, price>OR-high, dayLow>=priorClose, RVol>=1.2x; dynamic qty to constant rupee-risk; SL%-too-wide filter | Confluence pattern YES. VAH needs volume-profile (skip); ORB intraday (skip). Take the SL%-width + const-rupee-risk guards. |
| PDH/CDL Sizer (UrgencyTrader) | qty=floor(capital*risk%/(entry-stop)); PDH entry, CDL stop; 3R target; Entry-Triggered-Already anti-chase warning; SL%>3% red flag | YES - pattern confirms your V01 sizing + adds 2 guards. |
| Flexible Sizer (UrgencyTrader) | same qty logic, manual/auto entry+stop, 3R target, triggered warning | YES - same pattern. |


## 2b. ADRMAX - called out separately (currently mis-implemented, grade F)

Author intent (TradingView script jtmullSY, from release notes - closed source, so this is the authoritative
spec): look back N days, take the biggest BULLISH (green-candle) intraday ranges, average the TOP X% of them
= ADR Max; project a dotted line off the DAY LOW; mark candles whose range EXCEEDS ADR Max. Use = a thrust-power
gauge: what is this stock realistically capable of in a day, and is today exceeding it.

Local implementation (ui/js/indicators.js:55-66, calculateADRMax) is NOT that:
    adrValue = close * (adr20Pct/100)
    upper = close + 1.5*adrValue;  lower = close - 1.5*adrValue
A plain symmetric +/-1.5x ADR20 band around close. It misses every load-bearing piece: no green-candle filter,
no top-percentile average (the Max is the whole point), anchored on close not the day low, no range>ADRMax
marker. Consequence: as a thrust gauge it is blind - an ultra-tight coil and a stock that just thrust 12% get
identical-width bands. It cannot detect range expansion, which is the entire reason ADRMAX exists.

Required:
1. REUSE FIRST: the author-intent sensor already exists at tools/v10_range_eval.py (adrmax_thrust, THRUST_ADRMAX_V1, ledger EXP-THRUST-ADRMAX-V1) — import it, do not write a second implementation.
   Re-implement to author intent in PYTHON (build_theme_matrix.py), one source of truth (F14): per name,
   adrMax = mean of top X% of green-candle daily ranges over N sessions (calibrate N, X on the snapshot store
   via V07; start N=20, X=25% as provisional constants labelled UNCALIBRATED).
2. Emit adrMax (absolute), adrMaxPct (of price), and rangeVsAdrMax = today_range / adrMax to the payload.
   rangeVsAdrMax > 1.0 = today exceeded the stock own proven thrust ceiling = the range-expansion sensor that
   feeds THRUST (P-B) alongside burst + gap-hold.
3. Chart rendering (dossier): dotted projection line off the day low at low + adrMax; marker on bars whose
   range exceeds it. Toggleable, default on in the dossier only.
4. Rename the method + caller (already docstring-renamed); it is numbers-only on the desk per owner ruling.
5. Acceptance: grep payload for adrMax + rangeVsAdrMax on the full universe; a synthetic series with one 3x
   green range day must produce rangeVsAdrMax > 1 on that day and the marker rendered; the old 1.5x band is
   either gone or renamed.

## 3. What to build (priority order)

P-A - stop the regression (do first): render v1 existing 91 raw fields in v2. Card T1 metric strip + dossier
T2 grid. No new compute - just surface adr20, rvol20, rs63Pctile, baseDepth, distPivot, adtvCr, rmv, reactor,
thrust, stage. This alone fixes the owner complaint.

P-B - make the 4 composites REAL on the full universe: replace the 32-name fixture proxies in rts_data.js with
the true clusters, computed in Python over all 2575 names, fed through the snapshot store:
- COIL = RMV level + RMV slope (5/10/20d) + tight + ChopScore (new) + InsideBar
- ACCUM = reactor + reactorStreak + VSCR (new) + pp/burst + HV1Y/HVQ
- THRUST = thrust + burst + honest-ADRMAX (V10 range gauge) + gap-hold (from DTC-Intra)
- BASE = prior-up-move% + pullback% (8-12% tier) + base-depth tier + stage

P-C - add the pure-OHLCV sensors (cheap, high value): ATR%-multiple-from-50MA (overextension), VARS
(vol-adjusted RS, reconstruct honestly), Trend Intensity (5/65EMA), ChopScore, VSCR, Burst ranker,
prior-up-move%, pullback%, LoD distance. All computable tonight from bhavcopy.

P-D - wire the fusion (the actual edge): the conjunction COIL.ACCUM.BASE-good.near-pivot must move the Edge
Stack. Fix the v1 scorer too - it has the same orphan bug. And add the two sizer guards (anti-chase +
SL%-too-wide) to V01.

P-E - honest omissions (do NOT fabricate): Float%, EPS/sales growth, BSE/NSE listing check, VAH, ORB, projected
(intraday) volume. If a feed is not wired, the field is absent with a stated reason - never a placeholder.
  UPDATE 2026-09-20 (Fyers API v3 planned): Fyers carries market data only (quotes/depth/history/websocket) - Float%/EPS stay source-blocked (need a shareholding/fundamentals feed); projected intraday volume becomes computable but belongs to the parked V95 live mode only.

## 4. Hard rules (still binding)

- Every metric traces to a computed field; null -> -, never smoothed.
- New sensors labelled UNCALIBRATED until V07/V11 promotion clears them.
- No single metric is a buy/sell trigger (B4 eligibility-vs-opportunity stands).
- Composites cite their inputs inline (T1 shows the raw values under each bar).
- Closed-source scripts (VARS, DTC-AIO strength) - reconstruct from the described logic, label as
  reconstruction, never claim it is the author exact formula.

## 5. Acceptance (grep-verifiable)

1. Card T1 renders ADR / rVol / RS / depth / delta-pivot as raw numbers from the 2575-name payload (not fixture).
2. Dossier T2 renders the full raw grid incl. real RMV slope + net-pressure + divergence (not RTS_HISTORIES).
3. ATR%-mult-from-50MA, VARS, ChopScore, VSCR, Trend-Intensity, prior-up-move%, pullback% present in payload
   for every name with sufficient history.
4. Float% / EPS / BSE-check either wired to a real feed or explicitly omitted-with-reason.
5. Each composite bar shows its source metrics beside it; the conjunction (COIL.ACCUM.BASE.near-pivot) feeds
   the Edge Stack; the v1 scorer reads rmv/reactor/tight/thrust/stage.
6. rts_data.js composite_registry shows real experiment IDs on the full universe; proxy_formulas removed;
   universe.symbols_in_cohort = real count, not 32.
