# SatMaps technical specification — implemented system

Document date: 2026-10-14, Asia/Calcutta. Scope: the local SatMaps implementation, especially the React application accessed at localhost:5199, its Python producers, and the legacy builder it still consumes. This is an implementation specification, not a proposed redesign or a statement that the rules have profitable trading performance.

Attribution-ID: attr-satmaps-technical-spec-20261014-001

Evidence basis: source inspection, static dependency inspection, local JSON inspection and the verification receipt accompanying this document. Source locations are linked throughout. The companion source registry records hashes and symbol locations so this document can be checked against subsequent code changes. Source code takes precedence over comments, older design documents and displayed explanatory text when those disagree.

## 1. Purpose and system boundary

SatMaps is a local Indian equity discovery and analysis desk. It organizes stocks into sector → industry → sub-industry/theme, measures market participation and group leadership, detects stock structures, constructs conditional entry/stop/target plans, and presents deterministic decisions alongside optional LLM commentary. Its main analytical clock is an exchange trading session, normally end of day.

The React application is not a single original HTML page containing all calculations. [web/index.html](../web/index.html) mounts [main.tsx](../web/src/main.tsx); [App.tsx](../web/src/App.tsx) selects screen components. Most calculations run offline in Python and are published as JSON under `web/public/data`. React loads those files and performs additional sorting, aggregation, state mapping and presentation. Observable Plot renders the current detail charts; ECharts and SVG support other views. React, TypeScript and Vite versions are declared in [package.json](../web/package.json); version ranges are declarations, not independently verified installed versions.

There are three distinct layers:

1. **Legacy production builder:** [build_theme_matrix.py](../build_theme_matrix.py) reads bhavcopy, taxonomy, event/reference feeds and history. It writes session HTML and, depending on build options, persistent historical artifacts. Its legacy JavaScript calculates some discovery and plan fields that the new dashboard exports.
2. **Current React data pipeline:** [refresh_all.py](../web/tools/refresh_all.py) orchestrates current JSON builders. It reuses the legacy artifact for Today base data, then calculates newer edge, leaders, breadth, IPO, EP, readings and shared selection data.
3. **Optional commentary and external services:** Chartforge stores and renders prices; Dhan supplies an explicitly implemented intraday path; Pi can generate notes; structured advisor analysis has a prepare/run/import protocol. A separate Fyers live server exists for the legacy tool. These are not interchangeable data sources or decision engines.

No order-placement implementation is established by this inspection. Entry instructions and size numbers are local plan proposals. A rendered READY or EDGE badge does not establish that an order was submitted or a position was filled.

## 2. End-to-end architecture

```mermaid
flowchart TD
    NSE[NSE bhavcopy and reference feeds] --> RAW[Local bhavcopy store]
    TAX[Taxonomy and listing reference files] --> LEG[Legacy Python builder]
    RAW --> LEG
    RAW --> CF[Chartforge daily and index Parquet]
    LEG --> HTML[Session HTML with legacy JavaScript]
    HTML --> EXP[Today exporter]
    EXP --> SL[today_slice and candles]
    SL --> ED[Edge builder]
    ED --> LD[Leaders builder]
    LD --> MON[Market monitor]
    CF --> IPO[IPO builder]
    CF --> EP[EP builder]
    MON --> RD[Readings]
    LD --> RD
    SL --> RD
    ED --> SU[Setups and shared selection]
    LD --> SU
    MON --> SU
    IPO --> SU
    EP --> SU
    RD --> SU
    SU --> UI[React screens and detail panels]
    SL --> UI
    ED --> UI
    MON --> UI
    IPO --> UI
    EP --> UI
    SU --> REQ[Structured advisor request]
    RD --> REQ
    CH[Explicit chart image manifest] --> REQ
    REQ --> LLM[External model harness]
    LLM --> VAL[Response validator]
    VAL --> AI[advisor_analysis JSON]
    AI --> UI
```

The diagram describes data dependence, not parallel scheduling. The actual refresh order is sequential. Some producers import or execute another producer to reuse its data; this can perform more work than a simple dependency diagram suggests.

### 2.1 Publication artifacts

| Artifact | Producer / content | Consumers |
|---|---|---|
| `today_slice.json` | Legacy export: current stocks, group membership, window returns, plans, identifiers, activity | Today, Map, Market context, specialist joins |
| `candles/<symbol>.json` | Legacy candle export | stock detail and group daily strips |
| `edge.json`, `edge_series/` | indicators, stock/theme checks, rank and breadth histories, phase states, benchmark series | Today, Map, detail panels, downstream producers |
| `leaders.json`, `leaders_series/` | eight trend checks, RS line, VCP, constructive closes, leadership lists | Today, Setups, stock and theme detail |
| `monitor.json`, `monitor_days/` | market universe, breadth counts, regime verdict, events and historical context | Market, Today market line, setup regime |
| `ipo.json`, `ipo_series/`, `ipo_casebook.json` | recent listing identity, geometry, specialist verdicts, historical/reference cases | IPO, Setups, stock context |
| `ep.json`, `ep_series/` | price-event shapes, catalyst attribution, event-low state, drift study | EP, Setups, advisor request |
| `readings.json` | group tailwind, stock persistence, coil and selling-into-rallies warning | cards, detail panels, score adjustment |
| `setups.json` | setup tags, owner plan, shared selection, shortlist, cards, score history | Today Focus, Setups, selection badges, advisor |
| `freshness.json`, `_meta` sidecars | expected session, build IDs, source/screen dates, failure state | freshness strip and validation |
| `advisor.json` | legacy Pi notes per stock | legacy note display and group note echoes |
| `tf_read.json`, `barfi_15m.json`, `chart_review.json` | optional structure/intraday/image readings | advisor tape and detail observations |
| `advisor_analysis_request.json`, `advisor_analysis.json` | structured model request and validated report | shared AI stock/theme section |
| `rts_pack.json`, `rts_events.json`, `rts_histories.json`, `rts_metrics.json` | declared frozen prototype stores | Flow, Record, Compare |
| `rts_ohlc.json` | refreshed OHLC for the existing prototype symbol set | prototype stock-chart sidecar |

Schema bindings: [todaySlice.ts](../web/src/lib/todaySlice.ts), [focus.tsx](../web/src/views/setups/focus.tsx), [EdgeDrawer.tsx](../web/src/views/today/edge/EdgeDrawer.tsx), [pack.ts](../web/src/lib/pack.ts), [stores.ts](../web/src/lib/stores.ts). These interfaces are compile-time contracts; most fetches do not perform complete runtime schema validation.

### 2.2 Refresh protocol and failure behavior

[refresh_all.py:66](../web/tools/refresh_all.py:66) resolves expected day E, optionally overridden by `--asof`. [stamps.py](../web/tools/stamps.py) uses a holiday calendar and the 18:00 local cutoff to select the latest completed exchange day. Runtime `datetime.now()` uses the host timezone; it is not universally converted through an explicit timezone object.

Actual sequence:

1. If freshness already reports OK for E and `--force` is absent, exit without rebuilding.
2. Fetch missing trading-day bhavcopies through E. A missing publication can be retried until `--wait-until`; retry interval is 15 minutes. Missing final data exits with code 3 and records failure.
3. Fetch surveillance lists. Failure is logged and does not stop the price refresh.
4. Snapshot `web/public/data`, unless explicitly disabled.
5. Rebuild Chartforge daily/index stores if their maxima lag E; verify both cover E.
6. Clear current candle outputs, build Today base, then run Edge → Leaders → Monitor → IPO → EP → Readings → Setups. Series folders are cleared for builders that own them. Each principal producer must declare E.
7. Validate Today final; refresh the RTS OHLC sidecar.
8. Stamp files and source dates; write freshness and run stamp checks.
9. On a core failure, restore the public-data snapshot and write FAILED freshness. Raw stores, caches, staged HTML and other directories outside `public/data` are not rolled back by this mechanism.
10. After core publication, attempt legacy track-record rebuilding and Pi advisor notes. Their failures are logged without reverting current price screens.

Publication writes occur in place. Snapshot rollback is a recovery mechanism, not an atomic multi-file transaction; a browser loading during a refresh can observe different generations. Most React hooks cache fetched promises for the life of the page. Reloading is required to reliably load newly published data.

[build_today.py:16](../web/tools/build_today.py:16) reuses `views/staging/today_src_<E>.html` if it already exists. Its cache key is the session filename, not a source-code hash. It exports through [export_today_slice.cjs](../web/tools/export_today_slice.cjs), which executes the legacy page and reads `DATA`, `discoveryModel`, `planFor` and `CANDLE_STORE`. Thus changed legacy rules need regeneration of the staged source, not merely a JSON export. This specification inspects that exporter but does not run it.

The older [run_nightly.ps1](../run_nightly.ps1) remains a separate legacy producer: fetch, surveillance, legacy build, call scoring, track-record rebuild and second legacy build. It includes a producer lease. Do not assume the React refresh runner has identical locking or scheduling semantics.

## 3. Data semantics and provenance

### 3.1 Price ingestion and exchange sessions

[bhav_store.py](../web/tools/bhav_store.py) accepts full bhavcopy names and the newer UDiFF format. It derives the session from the file's date column, deduplicates by that date and prefers the `sec_` filename on duplicates. It maps OHLCV, previous close, turnover and delivery percentage to a common record. UDiFF traded value is converted from rupees to lakh; delivery is unavailable in that layout.

`load_wide` builds float64 date × symbol matrices for open/high/low/close/volume/turnover using memmaps. Missing observations are NaN. Cache metadata and session filenames support incremental extension; they do not constitute a content-hash audit of every input. Series preference is explicit in the calling loader: the market breadth path uses EQ/BE; the current edge tuple store also considers BZ/SM/ST. The legacy primary builder declares EQ/BE/BZ. Therefore these universes must not be described as identical.

Daily arrays are chronological, oldest first. A session count is not a calendar-day count. Percentage returns and percentage-point benchmark differences are distinct fields.

### 3.2 Taxonomy, identifiers and event feeds

The legacy builder resolves Screener-derived taxonomy plus workbook/reference material into the exported sector, industry and theme membership. React cards use `today_slice.groups`; Readings also uses that same group membership. An `(unmapped)` bucket is missing classification, not a coherent investable theme.

Listing identity is separate from first observed trading. The legacy identity layer has verified/provisional/conflict states and a seven-calendar-day staleness threshold for its source. The newer IPO specialist uses a dated NSE IPO list and its own `ipo/unconfirmed/other` classification. Those mechanisms must be documented separately; they are not one shared identity predicate.

EP catalyst attribution uses Chartforge's events and Earnings Pulse data. News coverage is explicitly bounded. Absence of a filing in a covered window means no filing was found; it does not prove that no catalyst exists.

### 3.3 Corporate actions and bad prices

Edge and market-monitor code recognize standard split/bonus factors from large price gaps and back-adjust historical prices. The edge path adjusts OHLC and inverse-adjusts volume. This is heuristic recognition, not a fully audited corporate-action ledger. The edge stock verdict becomes CHECK when a recent adjustment can leave an old plan in different price units.

[weights.py:57](../web/tools/weights.py:57) excludes an unexplained absolute close move beyond 20% from affected group-return windows. A recognized open/previous-close factor, or a negative close-ratio split/bonus match, can explain the gap. The market-monitor constant is **0.205**, despite prose describing 20%; its actual exclusion boundary is 20.5%. These guards are data-quality filters, not exchange-confirmed security-specific price-band records.

## 4. Deterministic metric engine

Notation: O/H/L/C/V are current open/high/low/close/volume; `C[-2]` is the preceding observed close. A preceding window excludes the current bar unless stated otherwise. `ADR` is stored in percent, not rupees.

### 4.1 Core stock metrics

| Metric | Implemented calculation / boundary | Source |
|---|---|---|
| Window return | `100 × (current close / window reference close − 1)`; standard dashboard windows 1,3,5,7,14,21,63,126 sessions | exporter, group/edge builders |
| Edge ADR20 | mean absolute H−L over the **20 bars before today**, divided by today's close ×100; requires 21 bars | [build_edge.py:40](../web/tools/build_edge.py:40) |
| Edge RVOL20 | current volume / mean volume of previous 20 bars | [build_edge.py:43](../web/tools/build_edge.py:43) |
| DCR | `(C−L)/(H−L)`; zero-range bar becomes 1.0 in Edge | [build_edge.py:46](../web/tools/build_edge.py:46) |
| DCR10 | arithmetic mean of last ten DCR values | `ind_values` |
| ADRMAX | last 250 bars; green means C>O; compute `100×(H−L)/L`; require ≥4 green observations; sort descending and average highest `max(1, round(0.15×greenCount))` | [build_edge.py:49](../web/tools/build_edge.py:49) |
| Trend intensity | EMA5(C)/EMA65(C); EMA seeded from first value, hidden until period warmup; rising means today exceeds its value five bars earlier | [build_edge.py:70](../web/tools/build_edge.py:70) |
| ChopScore | per bar, 100 minus percentage body/range; up-body denominator O, down-body denominator C, range denominator L; average valid values across available last 1000 bars; also last20 | [build_edge.py:61](../web/tools/build_edge.py:61) |
| ADTV | multiple definitions exist: setup mean of C×V/1e7 for last20; Edge rolling median reported turnover in crore; market universe prior60 mean | respective builders |

ADR is **not defined identically everywhere**. EP uses prior20 mean of `(H/L−1)×100`; its current ADR reading includes recent ranges. IPO uses mean `(H−L)/C×100`, including the evaluated bar and allowing short history. Consequently “one normal day” depends on the producer. An implementation that assumes one universal ADR formula would not reproduce current behavior.

`ti_bands` and the legacy-style `vscore` in Edge are explicitly inferred approximations of indicator descriptions. They must not be presented as an exact implementation of proprietary Pine code. Selection volume markers are a separate, source-faithful implementation described below.

### 4.2 Reactor activity

The imported [activity.py](../../unidesk/momentum/features/activity.py) calculates:

```text
averageTradeQuantity = volume / numberOfTrades
q = today's averageTradeQuantity / mean of previous 20 valid averageTradeQuantities
d = today's deliveryPercentage / mean of previous 19 valid deliveryPercentages
reactor = 1.165335*q + 1.04631*d + 1.152161*(q*d)^0.84 - 0.213928
```

It requires valid volume/trade inputs and positive delivery participation, with preceding-history warmup; missing/zero denominators produce unavailable output. A usual `q=d=1` day rounds to 3.15. Current dashboard surge threshold is 5.0. UI words are Quiet below2.5, Usual below4, Busy below5 and Surge at/above5. The gauge display ceiling of6 is a visualization limit, not a detector cap.

Reactor direction annotations use the close relative to the day's average price from the exported data. Strong-close A and weak-close D are observations, not literal measured institutional buying/selling. Raw OHLCV alone cannot reproduce the delivery/trade-count component.

### 4.3 Historical volume markers used by selection

[focus_rank.py:173](../web/tools/focus_rank.py:173) implements Simple Vol on validated daily history:

- Up/down normally means C versus previous C; on the first bar it falls back to C versus O.
- **Bullish PP:** up day with V greater than the largest down-day volume in the preceding ten bars, and at least one down-day comparison exists.
- **Bearish PP:** the mirror comparison against preceding up-day volumes.
- SMA50 includes the current bar and requires the full50 bars. Dry volume means V≤20% of this average. High-up/high-down means direction plus volume above the average.
- Blue streak means two consecutive bullish PP flags. Coloring precedence does not erase raw PP event flags.

[focus_rank.py:223](../web/tools/focus_rank.py:223) implements high-volume tiers using a different direction test, C>O:

1. HVE only when full lifetime history is positively declared and current V ties or exceeds all preceding volume.
2. Otherwise HVY252 when a complete inclusive252-bar window exists and V equals its maximum.
3. Otherwise HVQ63 with the corresponding complete inclusive63-bar window.

Ties qualify; only the highest applicable tier is emitted for that bar. Default selection does not assert lifetime completeness, so HVE cannot qualify from a merely truncated store. HVIPO and HVO are not computed: the former lacks proven complete listing history, the latter lacks an authoritative acronym definition. HVQ/HVY are rolling-session measures, not exchange-provided native fields.

The legacy Edge volume score scans90 bars for green C>O candles; sums prior50 RVOL on HV1Y/HVQ/PPV events, using strict prior-window high tests and an inferred PPV condition. Do not confuse that diagnostic with the canonical selection markers.

## 5. Group returns, ranks and phase engines

### 5.1 Current Python group weighting

[weights.py](../web/tools/weights.py), [group_weights.py](../web/tools/group_weights.py) and Edge use:

```text
estimated marketCap = dated share estimate × evaluated close
rawWeight = marketCap^0.7 × turnover^0.3
groupReturn = sum(normalizedCappedWeight × validMemberReturn)
perMemberCap = max(0.10, 1/memberCount)
```

The share estimate comes from market cap on a dated reference snapshot divided by a historical close at/before that snapshot. Missing market cap is imputed from turnover times the universe median cap/turnover ratio, limited by median universe cap. Weights with no positive turnover/cap contribute zero; if total weight is zero, equal weights are used. Excess above the member cap is redistributed pro rata for up to50 iterations.

Additional group fields: leaders' return = mean of the top `min(n, max(3, ceil(0.2×n)))` returns among members with liquidity≥₹1Cr, falling back to available members if none pass; spread = interpolated p75−p25 when at least4 observations; upPct = share of valid returns >0; relative return = group return minus Nifty500 return over the same window.

**Implementation differences:** current Python weights are cap/turnover hybrid with10% cap; [groupStats.ts](../web/src/lib/groupStats.ts) recomputes browser-filtered aggregates from turnover only with25% cap. Readings uses turnover^0.3 daily weights, clipping and renormalization, rather than the shared hybrid helper. Some labels still say25% even on Python-derived hybrid data. These differences are active, not resolved by this specification.

**Published-data wiring gap:** the inspected Today window records contain only `median`, `legacyMedian`, `n`, and `up`; they lack `tw` and `lead`. The exporter does not run `group_weights.py`, and the inspected refresh loop does not include it. Therefore the formulas above exist in Python and operate in Edge, but are not guaranteed to populate Today's window fields. Today strength sorting falls back to unavailable values; flow ranks need `.lead` and therefore cannot be computed from this inspected slice. This is an observed source/publication mismatch, not a claim that the displayed theme rankings have the newer intended weighting.

### 5.2 Three separate kinds of rank

1. Today “Strongest first” sorts by `group.win[selectedPeriod].tw`, with 1–2-member groups last. This is a window sort, not the Edge history rank.
2. [computeFlow](../web/src/lib/todaySlice.ts) ranks groups by `win[p].lead` across3M,1M,5D,1D. “Rising inflow” requires≥3 stocks, strict rank improvement3M→1M→5D, total climb≥ceil(15% of group count), today's rank≤3M rank, and ≥50% of valid members up over5D. The source comment saying money-weighted is stale relative to `.lead`.
3. Edge calculates a daily rank history over61 dates from the **leaders' 63-session return** across groups. Smaller rank is better. This supplies theme detail rank charts and climbing checks.

Emerging themes need≥3 stocks, known positive3M→5D rank climb, and either≥20% surging members or≥2 strong-close surges; strong surges must at least match weak surges. They sort by surge share, then climb. This is not the full rising-inflow predicate and not a shared-stock eligibility gate.

### 5.3 Theme/industry Edge checks

[build_edge.py:296](../web/tools/build_edge.py:296) evaluates five checks:

| Check | Predicate |
|---|---|
| Climbing | gained≥20 places over20 sessions |
| Broadening | latest share above50-day≥50% and not below its value10 sessions earlier |
| Accumulation | historical strong-close reactor surges > weak-close, strong count≥2 |
| Beats parent |20-session weighted theme return > parent industry return; industry compares with sector |
| Tradeable | at least one member passes≥3 stock-edge checks, passes Leader, has ADTV≥₹3Cr and is not a corporate-action CHECK |

Breadth samples members with at least45 closes in the50-session market window and compares last close with the mean of available closes. Missing breadth is treated as0 in the Boolean theme checks.

Verdict precedence: fewer than3 members→THIN; Climbing+Broadening+Accumulation→EDGE; tradeable member without broadening→NARROW; climbing alone→WATCH; otherwise NO EDGE. Beats parent and Tradeable are displayed but not mandatory in the primary theme EDGE branch. A theme can have EDGE with no member at a current low-risk entry. “Tradeable” here is not the shared selection decision.

### 5.4 Map phase engine

[build_edge.py:324](../web/tools/build_edge.py:324) derives group 63-session hybrid-weighted return minus Nifty500, in percentage points. Direction is the change in that gap over10 sessions. A40-session walk is passed through hysteresis:

- Initialize level from relative return≥0 and direction from gap-change≥0.
- A positive level turns negative only below `−levelBand`; negative turns positive only above `+levelBand`.
- Rising direction turns falling only below `−dirBand`; falling turns rising only above `+dirBand`.
- Positive+rising→POWERING UP; positive+falling→COOLING OFF; negative+rising→TURNING UP; negative+falling→FALLING BACK.
- Fewer than4 members produces no phase.

Bands are deterministically re-tuned on each build over level candidates2,3,4,5,6,8 and direction candidates4,6,8,10,12,15. Prefer a pair yielding10–20% weekly phase changes in both themes and industries, closest to15%; ties prefer smaller total bands. If none meets the interval, minimize distance to15% without the interval restriction. These are sample-adaptive display settings, not a frozen independently validated forecasting model.

Additional context flags: quiet accumulation when strong surges dominate, breadth rises and20-session return≤2%; distribution when weak surges dominate or breadth falls≥10points while return≥−1%; narrowing when positive return accompanies breadth loss≥10points; early when nonpositive return accompanies breadth gain≥10points. A one-stock flag appears when≥4 members exist and the largest positive20-session return accounts for≥60% of the sum of positive member returns. That last ratio is not a weighted contribution measure.

EP historical phase buckets are yet another calculation: median industry63-session return minus the market median, with10-session direction and no hysteresis. They cannot be pooled with the current Map phase as identical labels.

## 6. Market breadth and regime

[build_monitor.py](../web/tools/build_monitor.py) loads historical EQ/BE data, adjusts corporate actions, and reselects its liquid universe on the first trading session of each month. Selection uses the preceding60-session average traded value≥₹1Cr and at least40 traded observations. Today's observation must exist. This is distinct from the trend-template percentage universe and the raw Today advances/declines.

Daily measures:

- Advances/declines: valid positive/negative close return.
- Stockbee up4/down4: absolute direction move≥4% and V greater than previous V.
-5/10-session ratios: sum(up4)/sum(down4). Zero denominator is unavailable, not infinity.
- Quarter/month25% up: current close≥1.25×window closing low; down: current close≤0.75×window closing high. Windows65 and20. Bad-price windows excluded.
- Share above40/50/200-day SMA: eligible members with sufficient MA history; separate denominators per SMA.
- New high/low: strict closing breakout beyond previous252-session closing maximum/minimum, excluding current bar from the threshold.
- NH−NL and10-session average; advances−declines and10-session average.

Thin data day = universe below60% of a recent20-day median; excluded from the historical calibration sample.

Market events:

| Event | Rule |
|---|---|
| THRUST | up4 share≥97th percentile of eligible days since2016, or above40-day share moves from<20% to>50% within10 sessions |
| FTD | a closing low versus prior25 sessions starts a rally-attempt state; first up day starts count; day4+ with Nifty500≥+1.25% and higher volume confirms |
| DIST | Nifty500≤−0.2% on higher volume; retain25 sessions unless index subsequently exceeds that day's close by5% |

Four regime checks: NH−NL10>0; above50 share rises over10 sessions; up4/down4 ratio10≥1; Nifty500 aboveSMA50 with<5 active distribution days. Raw score4→ATTACK,3→SELECTIVE,2→DEFENSIVE,0–1→STAND ASIDE.

Displayed verdict changes only when a new raw state persists K consecutive sessions. K is selected from1,2,3,5,8,10,15 as the smallest yielding average state spell≥20 sessions in the historical calibration sample; fallback15. Thus a displayed verdict may differ from today's four-check count. Percentiles and event forward-return summaries use the full available historical sample; they are descriptive and are not a claim of point-in-time backtest purity.

Outputs include30-session tables and named-stock drilldowns,252-session breadth charts, sector participation, event forward20 returns, and change sentences. Ten-point confirmed reversals annotate breadth turns. Separate calculations inside `compute_breadth_and_regime` in the legacy builder retain legacy regime/substate semantics; current setup caps use Monitor's verdict.

## 7. Leaders, bases and readings

### 7.1 Trend template

[tt_rules.py:18](../web/tools/tt_rules.py:18) is shared by current Leaders and Market:

1. C>SMA150 and C>SMA200.
2. SMA150>SMA200.
3. SMA200 exceeds its value21 bars earlier.
4. SMA50>SMA150 and SMA50>SMA200.
5. C>SMA50.
6. C≥1.30×lowest low in250 bars; short history can satisfy this if the observed increase already clears the threshold, otherwise unknown.
7. C≥0.75×highest high in available last250 bars.
8. RS percentile≥70.

Unknown checks remain distinct from failure. The market-wide template percentage is **checks1–7 only**, because historical daily RS ranks are not stored. It uses the present SatMaps eligible symbol set, excludes SME, requires271 observed bars and rolling20-session median traded value≥₹1Cr. It is not a daily reconstituted historical all-NSE universe; this limits historical interpretation.

Leaders-of-leaders combines full8/8, RS≥90, within15% of high, liquidity≥₹5Cr and top3 within a leading theme; group selection incorporates top20 ranks and top20 climbs. Other lists show RS new highs preceding price, ready bases and qualified momentum bursts. Their exact list comprehensions are in [build_leaders.py:163](../web/tools/build_leaders.py:163).

### 7.2 RS line, VCP and constructive closes

RS line = stock C/Nifty500 C. New highs compare against preceding up-to250 bars, allowing detection after20 prior bars. “RS before price” means a recent10-session RS high with no price high over that interval; it does not directly measure absolute stock returns.

VCP uses60 bars and symmetric three-bar pivots, collapses consecutive same-type extremes, starts from the highest swing high, and collects descending high→low contraction depths. Keep the last up-to4 depths; require≥2, strictly shrinking depth, first≤35%, last≤2.5×ADR. An unfinished final pullback can be included when its depth≥1%. Pivot is the last contraction high. Tight closes use up-to15 observations and tolerance `max(1.5%,0.6×ADR)`, with≥3 qualifying closes. Volume dry ratio is last10 average versus prior50 average. Current base READY is `(contracting OR tight) AND pivot distance between −1% and 1.25×ADR`; the dry-volume condition is not active in that expression despite related explanatory text.

Constructive price action per day: +1 for an up close in upper half of range, or down close on below-average prior50 volume. −1 for up close in lower half on average-or-higher volume, or down close in lower half on above-average volume. Other days0; zero range uses location0.5. EP, IPO and Leaders contain implementations of this convention.

Momentum burst scans last3 sessions. A single-day branch requires move≥max(4%,ADR), higher volume, preceding move≤1%, DCR≥0.6, quiet preceding5-day ranges≤ADR. A three-day branch requires move≥max(10%,2.5×ADR) and all three closes up. List admission also uses trend and liquidity/RS gates; a detected burst is not automatically an entry plan.

### 7.3 Theme / Trend / Coil readings

[readings.py](../web/tools/readings.py) computes structure-function persistence on log series: for lags1,2,4,8,16, take log(mean absolute lagged log-price difference over120 sessions, minimum100); regress these values on log(lag). The regression slope is the reported Hurst-style persistence. It is not identical to every other Hurst estimator.

**Group tailwind:** liquid members mean turnover20≥₹2Cr and C≥₹20; daily returns clipped to±20%; daily weights turnover^0.3; group needs a sufficient liquid member count and≥200 usable index observations. Group index compounds weighted daily returns.60-session direction≤0 gives segment0. Otherwise segment=`1+persistenceThird+straightnessThird`, max5, with persistence cutoffs0.561/0.628 and absolute efficiency cutoffs0.157/0.314. Weak market DEFENSIVE/STAND ASIDE caps segment at2. These tailwind cutoffs are separate from stock selection's signed efficiency test.

**Stock trend quality:** same persistence estimator, segments1–5 at cutoffs0.45,0.481,0.545,0.60. **Coil:** +2 if VCP ready, else+1 if contracting; +1 for tight closes; +1 if tight run≥4; +1 if normalized tightness score≤15; cap5. Tightness score averages50-session min/max normalization of five-close range/ADR and five-bar high-low range/ADR.

**Kell warning:** V≥2×the inclusive50-volume SMA, upper-quarter close, up versus previous C, and not `C>SMA50>SMA200`. This fires for that session only; current Setups can block an otherwise ready stock. Readings also provides own-history p25/p75 and today's percentile over last250 valid values, requiring≥60 observations.

Score adjustment is `2×(tailwindSegment−2.5)+2×(trendQualitySegment−2.5)`, maximum absolute shift10. The readings do not generally overwrite selection lights; Kell is an explicit blocking exception. Historical return claims in comments are unverified here; they are not adopted as proof of efficacy.

## 8. Stock Edge diagnostic

[stock_eval](../web/tools/build_edge.py:184) uses base pivot if supplied, otherwise legacy plan pivot, otherwise EMA21. One ADR unit is pivot×ADR/100. Location: below if extension<−0.5ADR; in through pivot+1ADR; near through+2ADR; otherwise stretched.

Five checks: RS63 percentile≥80; TI≥1.05 and rising; strong reactor surges dominate with≥1 strong, or if no surge history delivery≥60% and DCR10≥0.6; in entry zone and R:R≥2 **or R:R unavailable**; EP flag or results within15 sessions. Edge R:R is computed from current close to target and stop, rather than the chosen-entry risk of Setups.

Verdict order: hard exit hazard→BLOCKED, except corporate-action flag takes CHECK; then Leader+(Momentum OR Accumulation)+Entry risk→EDGE; same leadership near/stretched→WAIT; same leadership otherwise→WATCH;≥3 total checks→WATCH; remaining→NO EDGE. Catalyst is not mandatory in the EDGE branch.

Hard hazards include T2T, BE, BZ,2% circuit, GSM and ASM stage≥2. CHECK indicates uncertain plan-price units, not an executable opportunity. **This diagnostic is independent of canonical shared quality.** Allowing unknown R:R in its entry check must not be generalized to shared READY, which requires finite positive R:R.

## 9. Setup detection, ownership and plans

### 9.1 Detectors and source boundaries

[build_setups.py:47](../web/tools/build_setups.py:47) declares18 setup tags. The detector is a set of factual conditions; it does not select a stock on its own.

| Tag | Detection / price-level contract |
|---|---|
| EP_EVENT / EP_DELAYED | Imported legacy tags, checked for a verified results event; absent verification becomes UNVERIFIED. Event/legacy pivot and stop feed plans. Current EP board has stricter separate shape rules. |
| UNVERIFIED | Imported surge with no verified results; a price event, not a verified earnings catalyst |
| EP_AHEAD | Imported legacy pre-results tag; fallback ten-day high/low |
| IPO_BREAKOUT / IPO_SETUP | Young legacy IPO flag,≥12 bars, prior box excluding listing/current bar where applicable,≤28% depth; breakout≥box high with up close and RVOL≥1.4 or sufficient turnover (or absent RVOL); near case within4% below |
| MA_PULLBACK | Above50/200, within0.5ADR of seeded EMA10/EMA20/SMA20, RVOL≤1.2, ten-day high≥0.5ADR overhead, excess return≥2.5pts over63 or≥1pt over21; trigger pullback low-bar high; stop below low/tested average |
| SQUEEZE |≥26bars, ADR≥1.5; current ATR5/ATR20<0.78 and preceding ratio<0.82; ten-day box≤3ADR; aboveSMA20/50; RVOL≤1.25 |
| HTF |≥45bars; low→high rise≥90% in40bars; peak at least two bars earlier; flag≤25% deep and close in top20% |
| HVC_RECLAIM | Vendored volume-anchor undercut/reclaim; today's high and low after anchor supply trigger/stop |
| MA_RECLAIM | Prior-bar flush below its20EMA, today's reclaim with volume confirmation and stacked trend; today's high/flush low |
| FLAT_BASE_CHEAT | Within3% below prior20 ceiling, current range≤0.65×computed true-range average, volume<70% prior20; ceiling / last10 low |
| UNDERCUT_RALLY | Prior/current low under preceding swing low, current close back above; current high / last2 low |
| BASE_ON_BASE | Shallower second shelf above rising long average and upper half of prior leg; leg high / shelf low |
| AVWAP_PP | Bullish pocket-pivot condition near swing-low anchored VWAP; current high / min(AVWAP,current low) |
| D2_CONTINUATION | Vendored three-day expansion → inside pause → close through expansion high; day1 high / day2 low |
| THREE_BAR_RESET | Expansion then lower highs/volume decay and reclaim; evidence-only, no own plan |
| REACTOR_SURGE / ACCUM_IN_BASE | Imported activity observations, evidence-only, no own plan |

Vendored functions in [usic_setups.py](../vendor/usic_setups.py) return `SetupResult(setup_id,present,reason,spec_ref,levels)`. They are explicitly research detectors. Exact optional arguments, indexing and inequality boundaries are reproduced in the algorithm appendix; descriptions above are not substitutes for those code predicates. Their import is outside the optional Unidesk feature import block, so missing vendored code fails rather than silently removing tags.

### 9.2 One owner plan per stock

Owner priority, first valid plan wins:

```text
EP_EVENT → EP_DELAYED → IPO_BREAKOUT → IPO_SETUP → HTF → HVC_RECLAIM
→ MA_RECLAIM → BASE_ON_BASE → MA_PULLBACK → SQUEEZE → FLAT_BASE_CHEAT
→ AVWAP_PP → D2_CONTINUATION → UNDERCUT_RALLY → EP_AHEAD → UNVERIFIED
```

Other tags remain visible. BASE_ON_BASE/FLAT_BASE_CHEAT/SQUEEZE/EP_AHEAD adopt Leaders' VCP pivot when available. Stops closer than0.5ADR are widened using the ten-day low and at least0.5ADR below pivot. This prevents artificially tiny risks and extreme R multiples.

### 9.3 Plan geometry and specialist status

For valid `0<stop<pivot`, extension=`((C−pivot)/pivot×100)/ADR`. Normal-stock at/extended/chase boundaries0.5/1.5/3ADR; young/EP boundaries1/2.5/4ADR. Regime adds+0.5 in ATTACK,0 in SELECTIVE,−0.5 otherwise; below starts under−0.5ADR. Entry uses pivot unless already extended/chase/wait, then current close.

Risk=entry−stop; stopPct=risk/entry×100; stopAdr=stopPct/ADR. Targets choose the nearest confirmed swing high above entry×1.0025 offering≥1.5R, otherwise entry+fourADR. Confirmed swing uses five bars on either side. Target construction therefore excludes unconfirmed end-of-series pivots. A target can still have<1.5R via the fallback; shared readiness only demands positive R:R.

Stop bands: normal≤2.5ADR, wide≤4ADR for normal stocks;≤3.5/5ADR for young/EP; refuse if stopPct>25%. These broad specialist bands are stricter later at Focus's1.5ADR gate.

Specialist blockers: setup mean ADTV<₹5Cr; hard exit hazard; noisy setup without TT≥6 and RS≥70; stop too wide; extended entry state. Evidence-only tags do not get their own plans. Status ladder: Blocked → Breakout today → Trigger tomorrow → Extended → Tightening → Forming → Far below, according to plan position and base. Breakout/Trigger map to specialist READY; other unblocked status maps WATCH. Volume above0.85 on MA pullbacks is a note, not a universal hold. Kell can turn READY into BLOCKED.

Score before canonical Focus ordering:

```text
30×TT/8 + 25×RS/100 + 15×themeRankQuality
+15×constructiveCloses10/10 +15×max(0,1−stopAdr/4)
+2×(tailwind−2.5)+2×(trendQuality−2.5)
```

Missing theme rank uses0.3; score does not use account capital. This score is not a calibrated win probability.

## 10. Canonical shared selection and Focus

[focus_rank.py](../web/tools/focus_rank.py) separates **quality** from **execution** through `quality_decision` and `selection_decision`. All downstream interpretation must preserve that separation.

### 10.1 Quality stage

Caller [focus_row](../web/tools/build_setups.py:302) requests up-to312 daily bars. It checks valid OHLCV, chronological unique session dates, complete expected exchange-session coverage from first available observation, last bar=current session, and matching Leaders/Today/Edge sessions. Data gaps fail closed.

| Gate | Actual requirement |
|---|---|
| Source | `sourceCurrent is True` |
| Range capacity | current ADRMAX≥6.0% |
| Positive straight path | signed efficiency=`(last C−first C)/sum(abs(C[i]−C[i−1]))`;20–60 changes; finite ratio≥0.314 and positive net |
| Tight base | longest suffix of up-to15 closes with `(max−min)/min×100≤max(1.5,0.6×ADR)`; run≥3 |
| Historical participation | ≥1 qualifying bullPP/HVQ63/HVY252 event in last60 sessions, with validated coverage; HVE only with lifetime coverage |

Fresh breakout/age-zero EP excludes today's expansion close from tightness measurement; the path still uses current closes. Current quiet volume is allowed: the participation event need not be today.

Quality state precedence: any known failing gate→REJECTED; otherwise any missing/invalid required evidence→UNKNOWN; otherwise QUALIFIED. Reasons retain both failures and unknown inputs. Thus missing evidence is not silently promoted.

### 10.2 Execution stage

Requires allowed specialist status, specialist light READY, finite positive R:R, current-price-to-stop cushion≥0.5ADR, and `0<plannedStopAdr≤1.5`. Overall selection inherits REJECTED/UNKNOWN when quality is not qualified; otherwise becomes READY or WATCH according to execution. Only overall READY with `eligible=true` is eligible for Focus.

**WATCH is a qualified stock whose execution is incomplete.** A weak-quality stock is REJECTED, not simply a watch candidate. This distinction controls structured advisor admission.

### 10.3 Ordering and list caps

Eligible READY names sort descending lexicographically by ADRMAX, efficiency, presence of participation, tight run, theme segment, setup score, and `min(R:R,10)`. Symbol ascending is the stable tie-break. R:R is therefore late in ordering and cannot rescue failed quality. The participation Boolean is normally true for every qualified stock and does not differentiate event strength/count.

Focus capacity8 in ATTACK,5 otherwise. The next12 eligible READY names become the list named “Watch next.” **That list is overflow READY, not the same as shared status WATCH.** `readyAll` is filtered from specialist ready rows by canonical eligibility. `almost` filters specialist almost rows by qualified quality. Plan cards are generated for shortlist plus overflow; shared selection records exist for all tagged current stocks.

The separate setup `cap` is8 ATTACK,5 SELECTIVE,3 otherwise, but `focusCap` follows8/5. Treat both fields by their actual purpose; do not claim that every defensive list is capped at3.

### 10.4 Size, entry and exits

Default capital₹150,000; per-trade risk1%. Shares=`floor(min((capital×riskPct/100)/(entry−stop),capital/entry))`. Proposed loss=shares×riskPerShare, committed=shares×entry. This ignores slippage, fees, lot restrictions and inability to exit during circuits.

E1 ATTACK: buy-stop trigger. E2 SELECTIVE: close above trigger no further than halfADR. E3 weaker market: limit retest at trigger, valid3sessions. Current EP-owned cards replace generic text with first15-minute opening-range hold on event day or delayed pullback/reclaim; EOD metrics do not prove this intraday condition occurred.

Default exit text: half at target or+20%, whichever first; after+1R move stop to entry; remainder on close below10-day line. Code labels this default **not validated**. Drop conditions: close under stop,10sessions in zone without trigger,3sessions extended. These are proposed management rules, not evidence of an executed position state machine.

## 11. EP specialist engine

[build_ep.py](../web/tools/build_ep.py) detects price shape first and attributes event type second. It scans EQ/BE data with≥70bars; preceding20 median turnover≥₹1Cr; events separated by at least10 observed stock bars.

Gap shape: RVOL against prior50 mean (minimum20)≥2.5; C>O; gap≥max(6%,1.5ADR); move≥max(8%,2ADR); DCR≥0.55; and prior15 range≤18% or≤1.4×move or RVOL≥4. Exclude circuit-like narrow days (range/close≤0.8%, close location≥0.85, return within0.4points of2/5/10/20%).

Burst shape: same basic volume/liquidity/up-candle gate; move≥max(10%,2.5ADR), DCR≥0.75, day range>1.15×prior10 mean range, prior5 box≤2ADR, and not already the gap branch.

Type EP if a filing exists on event day or eligible preceding-session after-hours filing; otherwise Thrust if news coverage exists from2026-04-01 onward, otherwise Unknown. A news-attributed EP need not be an earnings-attributed EP.

State after event: any later **close** under event-day low permanently marks Broken; otherwise Holding if close≥low+70% of event range and aboveSMA20; otherwise Pulled back. Event day itself starts Holding. Delayed flag requires age3–15, Holding and drift≤15%. Actual `actionable` is unbroken and within absolute1ADR of event close OR delayed; it does not itself require canonical stock quality. UI must show shared selection alongside it.

Follow-through next day requires up close versus event C, volume>half event V and upper-half close; separate flag measures next close above event high. Constructive-close counts and current risk/ADR are supplied. Recent list covers60 sessions; drift study600 sessions with5/20/60 forward close returns, broken-event shares, and shape/volume/news/phase/second-day buckets. These are descriptive event returns, not completed trade results net of execution costs.

## 12. IPO specialist engine

[build_ipo.py](../web/tools/build_ipo.py) loads last/current-year Chartforge data, uses eight calendar months for candidate discovery and six as normal UI window. First-seen days with≥15 new symbols are treated as data additions. Fund/right-like symbols are excluded from unconfirmed/other discovery by a symbol-pattern filter.

Identity: on dated NSE list→ipo; first seen after that list's newest date in EQ/SM/ST→unconfirmed; otherwise other. Only ipo gets geometry/verdict interpretation. Short store history can misidentify a mature first-seen stock, so first observation is not guaranteed listing date; the rule and reference provenance must stay visible. SME is explicitly flagged, not treated as equivalent execution liquidity.

Age starts0 on first bar; require≥5 before breakout. Top=highest high since first bar; since=bars from top; depth=(top−lowest low since top)/top. Buy point=prior up-to20-bar high; pause=(buyPoint−last10 low)/buyPoint. RVOL uses preceding up-to50 volumes with≥5 history. Breakout requires pause≤35%, C>buyPoint, RVOL≥1.4, C>O, C>available20 average and no circuit-like lock.

Shape precedence: listing week; early peak plus5–7-day pause→IPO flag; age3–7/right-tight→J-curve (subject to earlier listing-week branch); depth>35%→Bottom carving;10–20% depth within15bars from top→Shallow; depth<20% and63–126bars→Shallow wide;30–35% depth with10–25bars→Deep;30–35% with≥126bars→Deep wide; top within first25bars→IPO base; otherwise Late base. Right-tight range≤max(12%,2.2ADR) and close≥55% of range. `inBase` also requires≥5bars since top and pause≤35%.

Checks: above issue, above listing-day high, formed base, within5% below buy point or breakout, median turnover20≥₹1Cr. Verdict precedence: non-IPO→no IPO verdict; listing week→WATCH; illiquid→NO EDGE; below issue/listing low→NO EDGE; bottom-carving→WATCH; breakout within5% above→EDGE; fast deep return→WAIT; valid base within5% below and above average→EDGE; already above→WAIT; base within15% below→WAIT; else WATCH. Missing recent trading can override with NO EDGE.

Other fields: squats (weak close near top), failed pokes, volume10/prior40 ratio, Nifty500 RS line, constructive activity, listing-month cohorts and static casebook. The listing-return comparison benchmark built in main is compounded median EQ daily return; RS uses Nifty500. Both are deliberately recorded, not conflated. Shared selection can be UNKNOWN for young IPOs due to minimum path/ADRMAX/history requirements even when specialist says EDGE.

## 13. Screens and detailed cards

### 13.1 Today

[TodayScreen.tsx](../web/src/views/today/TodayScreen.tsx) combines monitor headline, selected-window group cards, emerging strip, leader chart, Focus and Advisor rail. Theme/industry switch, stock/group search, sorts, surge and edge-context filters are client state. Default renders top24 groups in pairs. Search/special filters can render all matches. A1600px artboard scales down with viewport width; large widths can expand the root. Escape closes panels.

Theme cards show window return, up-share, turnover rank, benchmark difference, volume, reactor, stock chips, recent daily strip, rule observation and shared AI analysis. Clicking the **group header** opens the expanded theme/industry panel; clicking a stock opens its stock panel. These are separate surfaces. A compact theme card export does not represent the expanded analytics.

### 13.2 Expanded theme/industry panel

[EdgeThemeDrawer / ThemeDetails](../web/src/views/today/edge/EdgeDrawer.tsx:323) renders Edge verdict/checks, phase/warnings, group trend-template context, tailwind, and derived indicator KPIs. Rank/breadth history shows61 dates with surge markers. Top3 members rank by diagnostic checks and RS, not canonical selection.

Detail tiles include120-session comparison against market/sector/industry, latest12 surge follow-through events, member return plot, equal-weight contribution waterfall,20-day member heatmap, RS-percentile versus TI bubble chart sized by daily traded value, and sortable indicator table. Large groups plot best15+worst15, with middle contribution aggregated in the waterfall. The equal-weight waterfall is intentionally different from weighted group return. The table's Signals column counts stock Edge checks.

Shared theme AI analysis is rendered through `AdvisorGroup` in the group presentation path; expanded sections may include that content via the previous-panel disclosure. Its exact placement must be distinguished from the compact card's immediate summary. This specification does not claim a newly redesigned expanded AI section.

### 13.3 Stock panel / Focus card

[EdgeStockDrawer](../web/src/views/today/edge/EdgeDrawer.tsx) shows price, taxonomy, source dates, shared selection, structured AI status, stock Edge diagnostic, trigger/stop, optional timeframe tape, readings, trend/VCP/RS context, indicators and price/volume chart. Additional tiles compare trend, volatility, delivery, DCR and reactor follow-through; a disclosure retains the previous plan panel. A primary stock panel can show a base diagnostic READY alongside overall selection REJECTED; that is mixed semantics, not proof that selection promotes the stock.

[focus.tsx](../web/src/views/setups/focus.tsx) renders canonical cards, shares the setup data with Today/Setups, and provides entry, stop, target, size and copy-plan actions. Cards are derived proposals, not broker-backed positions.

### 13.4 Market, Map, Setups, IPO, EP

- **Market:** monitor verdict, breadth curves,30-session daily table with named constituent drilldowns, clusters, new highs/lows and event history. Values are producer observations; view filters do not rewrite the historical regime.
- **Map:** hierarchy/treemap by sector/industry/theme/stock, selectable color metrics, liquidity filters, phase/rank/context graphics and drilldowns. [MapScreen.tsx](../web/src/views/map/MapScreen.tsx) squarifies weighted areas and folds small items to preserve minimum46×30px tiles. Filtered group returns use browser `groupStats`, with its distinct25% turnover rule.
- **Setups:** canonical Focus, overflow Watch next, ready/almost lists, type-specific observations, leader lists, setup/theme matrix, historical context and detail cards. Diagnostic type counts can include rejected stocks; counts must be named by their population.
- **IPO:** recent listings filtered by window/kind/state with geometry diagrams, specialist facts, history/cohorts and casebook. [IpoScreen.tsx](../web/src/views/ipo/IpoScreen.tsx) and [IpoTilesV2.tsx](../web/src/views/ipo/IpoTilesV2.tsx) also carry shared selection context.
- **EP:** recent events and state/drift/follow-through graphics, specialist notes, shared selection and historical event buckets. [EpScreen.tsx](../web/src/views/ep/EpScreen.tsx) is distinct from legacy event tags.

### 13.5 Frozen prototype screens

[App.tsx:100](../web/src/App.tsx:100) retains Flow, Record and Compare over `rts_pack`. Freshness explicitly labels them frozen. Do not infer a live session from a freshly rebuilt OHLC sidecar.

**Flow:** obtains RMV from metrics/history and RVOL20 from pack units, drops missing coordinates, filters/sorts names. Despite the scatter description, actual x coordinates are **ordinal positions in the sorted list**, not proportional RMV coordinates; y is proportional RVOL. It is an ordered distribution display.

**Record:** three separate boards: EP filing rows, listing rows, strict golden symbols. Sort by actual event date then symbol. It is an event board, not a trade P&L record.

**Compare:** territory/industry table, filters by richness tier and industry, numeric/name sort, CSV of exactly shown rows with quoted escaping. It reads frozen territory metrics; it is not the current weighted theme engine.

## 14. Advisor engines: deterministic versus LLM

### 14.1 Deterministic advisor

[advisor.tsx:260](../web/src/views/setups/advisor.tsx:260) first refuses unless shared selection READY+eligible. It also refuses stop>1.5ADR, sitting-on-stop notes or non-READY specialist light. `confirmed` requires dry VCP volume≤0.85 OR tight closes OR strong reactor dominance OR delivery≥60% with DCR10≥0.6.

`deskCall` applies timeframe verdicts before a positive engine proposal: NO TRADE refuses; WAIT/INSUFFICIENT CHART DATA waits; CONDITIONAL LONG also waits, explicitly not a strong long. Missing timeframe row does not itself block a take; other confirmation facts may suffice. The Advisor list sums proposed risk only for take rows.

Rule observations, chartBrief/moneyBrief, EP/IPO specialist sentences and this advisor are deterministic text templates. Labeling them “AI” would misrepresent their origin.

### 14.2 Deterministic structure and Dhan paths

[tf_read.py](../web/tools/tf_read.py) examines daily and ISO-week aggregated bars using symmetric two-bar swing pivots. Higher highs+higher lows→up, both nonhigher→down, mixed otherwise. It withholds lower timeframes it did not inspect. Weekly down/stop issues prohibit; incomplete daily trend, upper swing location>0.62 or missing dry/tight base waits. Valid up structure can produce CONDITIONAL LONG, never a proven strong multi-frame long. Order blocks/FVG/breakers are explicitly not measured.

[barfi_15m.py](../web/tools/barfi_15m.py) imports Chartforge's Dhan helper, resolves security ID, requests preceding25 calendar days of15m bars and requires≥40. It computes EMA10/20/50, swing highs/lows, shrinking pullback depths, eight-close spread<0.6%, last10 volume/prior20 volume≤0.85, stacking and swing-high breakout. Compression alone→WAIT; breakout plus stacking→CONDITIONAL LONG. Hourly structure aggregates by clock hour, not explicitly by exchange-session-open-aligned sixty-minute candles. Its provider text says Dhan because this path calls Dhan; a screenshot from another Chartforge path must retain its actual provider.

The compact tape's Break marker and Barfi board's Break/Bid text are hardcoded negative in current UI code. They must not be interpreted as a generic rendering of every backend breakout flag. Live five-level depth comes from local8790 and reports bid/ask quantity lean at a1.5ratio, closed/empty/error state and spread; it does not override Wait or establish historical volume participation.

### 14.3 Legacy Pi notes and image review

[advisor_pi.py](../web/tools/advisor_pi.py) supplies batched metrics to the Pi CLI and writes concise per-stock notes to `advisor.json`; default model is configurable through `SATMAPS_PI_MODEL`. [vite.config.ts](../web/vite.config.ts) supplies local-host-only `/api/advisor` and `/api/advisor/status` middleware for this legacy script. The middleware is a development-server integration; it is not a hosted production API or the structured analysis importer.

[chart_review.py](../web/tools/chart_review.py) is a separate image-commentary helper. It has its own gating/clamping and chart-evidence restrictions. A saved note is not proof of complete weekly/intraday review. Runtime harness availability and credentials were not exercised during this specification task.

### 14.4 Structured stock/theme analysis

[advisor_analysis.py](../web/tools/advisor_analysis.py) defines a stronger protocol:

1. Require matching sessions for Setups, Readings, Today, EP and IPO. Mismatch produces stale request.
2. Admit stocks overall READY+eligible or WATCH with qualified quality. PETRONET/SYRMA can be included as explicitly review-only examples.
3. Attach supplied image manifests only when symbol,timeframe,id,path,session and timezone-aware capture timestamp are valid. Allowed timeframes1W,1D,4H,1H,15M. Recompute image SHA256 and validate supplied hash. Existence/hash proves the file, not the truth of a manually declared provider/session.
4. Build source/evidence references, deterministic metrics and chart metadata; mark metric-only when no image exists.
5. Select top5 themes using available1M **median**, plus eligible-stock context and owner examples. Current request construction declares weighted inputs missing and does **not** implement the full current emerging-theme selection.
6. Canonical JSON with sorted keys gives a SHA256-derived24-character inputId. Prepare writes request and Pending report without model invocation.
7. Run Pi or import a separately generated response after revalidating current data/image hashes and inputId.
8. Validate exact entity key coverage, summary/thesis, string-list evidence/conflicts/missing/next checks, allowed references and image-backed timeframes. Summary≤360characters, thesis≤700; detail arrays≤8 items with each≤360; timeframe descriptions≤360. Claimed chart timeframe must cite its chart reference.
9. Publish ready report with session/model/runner/generated timestamp/inputId/provenance and `uncalibrated=true`, `notAnOrder=true`.

UI `SharedAnalysisStock/Theme` validates schema tag/session and renders Pending/Stale/Unavailable/ready details with thesis, evidence, conflicts, missing checks, timeframes and provenance. LLM response content cannot change canonical selection JSON. Validation checks structure and provenance consistency, not the semantic truth of every model sentence or every embedded number.

**Integration gap:** refresh currently invokes `advisor_pi.py`, not structured `advisor_analysis.py`, tf_read, barfi or image-review generation. Those outputs need explicit separate refresh/run/import. Request stock `todayMetrics` lookup uses `kind/sym` while normal Today rows use `s`; metrics can be absent from that field even though other supplied metrics exist. Theme request omits useful current fields and retains a median ranking basis. These are implementation findings, not completed fixes.

## 15. History, scoring and empirical boundaries

Legacy history includes symbol/theme snapshots and regime series; relevant functions are `save_snapshots`, `compute_outcome_scorecard`, `build_replay_series`, `build_analogs`, and IPO/EP lifecycle helpers in the registry. Legacy `build_track_record.py` and call-scoring utilities have their own data contracts. Current React Record does not automatically display all those trade-like results.

Setups maintains `web/data/focus_log.jsonl`. Current-session rows replace earlier same-session rows. Earlier sessions can be reconstructed with `backfill=true`; that reconstruction uses simplified detectors, no historical base-pivot mapping and cap5. A historical pick can trigger on a future high crossing pivot; subsequent low hitting stop assigns−1R, otherwise close-based R is shown. Same-bar intraday event order cannot be known from EOD bars. Observed daily highs/lows are not fills.

The current Setups output explicitly labels trade-level setup/regime backtest **pending**. Past-pick summaries, EP drift, IPO cohorts and breadth-event studies are different experiments, with different populations, entry definitions and costs. They cannot be pooled into one validated tool win rate.

The algorithm appendix supplies exact source for retained historical metric functions and detector helpers, rather than attempting to make undocumented legacy algorithms look identical to current rules.

### 15.1 Retained legacy indicator engines

These fields are retained by the legacy builder, dossier or prototype stores; they do not replace shared selection.

| Engine | Implemented logic and interpretation |
|---|---|
| Raw RMV | Compute current range/body, prior Wilder ATR3 and prior maximum three-bar range. Use body when absolute-tight or open/close positions are both in upper half, otherwise range. Raw value=`min(100,50×numerator/max(priorATR3,priorMaxRange,epsilon))`; absent open cannot assert body-based tightness. Smaller raw value means a smaller normalized range/body. Smoothed RMV is a separate series. |
| TTM squeeze | SMA20(C)±2×population stdev20 forms Bollinger bands; SMA20(C)±1.5×WilderATR20 forms Keltner bands. Squeeze means Bollinger strictly inside Keltner; release means prior squeeze true and current false. Momentum is regression slope of `C−SMA20(typical price)` over20 values; warmup remains unavailable. It differs from the current Setups ATR-ratio SQUEEZE detector. |
| EMA extension RME | `ext10Pct=100×(price/EMA10−1)` and `ext10Adr=ext10Pct/ADR`; unknown/nonpositive inputs retain reason fields. |
| Normalized RME | Extension against SMA50 or SMA20 is percentile-ranked against the preceding250 or100 extension values, excluding today. Value=`round(200×percentile−100)`; the full preceding window is required. |
| Weinstein stage | SMA150 slope and current position classify trending up/down; flat slope uses prior strong direction to distinguish base/top, with a no-flicker band retaining the last assigned stage. Exact constants are in the source registry and function excerpt. |
| Weekly inside / tight closes | ISO-week aggregation; weekly high strictly below prior high and low strictly above prior low marks inside week. Last three weekly closes inside the configured percent band mark tight closes. Flags settle on the last stored session of the week, which can be a partial current week. |
| Wide base | Published pivot-to-stop distance divided by close in percent exceeds2.5×ADR; fallback published base high/low only when plan levels are missing. Invalid levels return false rather than a fabricated geometry. |
| Legacy breadth/rotation | Separate breadth/regime and RRG routines construct legacy market/sector context. Exact benchmark construction, standardized RS ratio/momentum, tails and missing-data branches are supplied in the appendix; they are not the new Map phase rule. |
| Legacy plan / Focus | `compute_plan_fields`, `target_ladder`, `fz_common_gates`, `fz_entry_state` and `fz_status` retain older management and selection semantics. They can feed exported context but do not supersede the new `selection_decision`. |
| Breadth-energy replay | `xp_replay` maintains the legacy breadth-energy event/zone history. Its input series, band edges and state transitions are referenced by source rather than recast as the current Monitor four-check verdict. |

## 16. Freshness, state and error contracts

`freshness.status=OK` means the run's declared expected session passed its checks; it is not a continuously recomputed guarantee against today's date. A file can still declare an older expected session. Every current screen carries its own source composition. A frozen parent artifact governs freshness even if its OHLC sidecar is newer. Null and unknown are intended states, not zero.

Important exception behavior:

- Main pack fetch failure displays Data unavailable; current screen loaders often have their own loading/error path.
- Missing Edge series gives unavailable charts; missing shared selection should display UNKNOWN.
- Structured AI does not display a stale report as ready on a different session.
- Legacy notes and some optional timeframe loaders do not enforce the same full freshness/inputId protocol.
- Current JSON is fetched largely once; no general websocket subscription feeds the React deterministic pipeline.

[live_server.py](../live_server.py) implements a separate FastAPI/Fyers hub with subscriptions, live thematic deltas, websocket broadcasting, intraday-history and status endpoints. Its existence does not make the React Today/Focus engine streaming. [run_live.py](../run_live.py) is a separate legacy launcher path. Provider credentials and actual live subscription health are outside this read-only verification.

## 17. Observed integration differences and limitations

| Finding | Technical implication |
|---|---|
| Hybrid Python weights vs25% turnover-only browser weights vs turnover^0.3 Readings | identical “weighted” labels can describe different metrics |
| Today exporter/refresh omits the group-weights step; published windows have no tw/lead | current strength/flow UI expects data the inspected slice does not provide |
| Multiple ADR definitions and benchmark choices | cross-panel normalized distances can differ |
| Diagnostic EDGE/Base READY vs canonical READY | card status hierarchy must expose the actual selection decision |
| Theme tradeable/top3 remains stock-edge based | a featured member can be canonical REJECTED |
| Setup IPO detector and dedicated IPO specialist use different bases | specialize context; do not assume identical triggering |
| Current EP specialist versus imported legacy EP tags | event detection and setup ownership are not one detector |
| Market trend-template percentage is7 checks |8/8 marketing shorthand does not describe historical market percentage |
| Some current historic universes derive from present membership | survivorship/membership bias remains |
| Band/phase/market calming tuned on current available sample | determinism does not equal point-in-time calibration |
| Shared selection needs at least20 path changes and sufficient range/volume evidence | young IPOs can remain UNKNOWN despite geometry EDGE |
| Focus “Watch next” is overflow READY | distinguish it from qualified shared WATCH |
| Structured advisor separate from refresh; source mapping limitations | Pending/partial input is expected until explicitly handled |
| Local file export is static rendered HTML | no React actions, live refresh, hover engine or model invocation follows from opening it |
| Flow x position is sorted ordinal | not a quantitative two-axis scatter despite explanatory copy |
| Default exits and setup trade backtest unvalidated | do not treat proposals as calibrated outcomes |

This task does not change any of these behaviors. They are recorded so future harmonization work has an explicit target.

## 18. Verification and reproducibility contract

The companion [source registry](TECHNICAL_SPEC_SOURCE_REGISTRY_2026-10-14.json) records inspected production source hashes, Python symbol spans, literal rule assignments, JSON sessions and basic populations. The [algorithm appendix](TECHNICAL_SPEC_ALGORITHM_REFERENCE_2026-10-14.md) includes exact core function bodies with original line numbers. The [verification receipt](TECHNICAL_SPEC_VERIFICATION_2026-10-14.md) records checks actually run; proposed checks below are not claimed to have run.

For a reproducible engine release:

1. Preserve raw source session and input hashes, taxonomy/listing/corporate-action reference dates, producer code hashes and run ID.
2. Validate chronological prices, complete expected windows, NaN/zero handling and session joins.
3. Test equality boundaries: ADRMAX6, efficiency0.314, tightness3, cushion0.5, stop1.5, HV tie, PP directional distinction, HVE provenance and mixed unknown/failure precedence.
4. Compare Focus/Setups/cards/advisor selection by symbol and session; diagnostics retain separate field names.
5. Recompute a small stock/group/market sample by an independent route, particularly weights, ADR and risk.
6. Run specialist and advisor unit tests plus JSON/stamp integrity. Run browser QA through the supported browser tools when UI changes are made.
7. Reconcile static spec links/hashes before asserting that a future implementation still matches this document.

### Acceptance of this document

The delivered artifact must cover runtime architecture; source provenance; refresh and freshness; each navigable screen; compact versus expanded cards; metric formulas; group/rank/phase rules; market checks; leaders/readings; setup/plan/shared selection; IPO/EP; deterministic and LLM advisor boundaries; historical scoring; integration differences; and verification limitations. Companion files expose the exact source bindings for audit rather than replacing uncertainty with guessed formulas.

## 19. Risks

This is a static source-grounded specification. It does not execute the full refresh, call Dhan/Fyers/Pi, validate every historical result, prove market-calendar completeness, verify actual trade execution, or visually test every screen. Source and published JSON can differ if the tool has not been rebuilt after edits. The local data snapshot and source hashes in the registry define what was inspected; later changes require reconciliation. Read the verification receipt before treating a statement about code behavior as evidence that a particular runtime result passed an end-to-end test.
