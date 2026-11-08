# Umang / StocksGeeks rule ledger (UM-001 to UM-153)

Source: `C:/Users/satta/Downloads/Tradetm/anthology/others\definitive_umang_stocksgeeks_trading_manual.md` (3938 lines, read in full). Line numbers are 1-based file lines; each rule's span was located by script anchor match (0 anchor errors).

Legend. Type: context / setup / entry / stop / exit / sizing / time / market / breadth-model / process. Doc delta vs architecture doc `design/research/POLYMORPHIC_ENGINE_ARCHITECTURE_SOURCE_2026-11-01.md` section 2 (Tier 2 or Tier 3 for this teacher only): CONFIRM, REFINE, CONTRADICT, NEW (not in doc). Codability: EOD, intraday, discretionary, each with a proxy.

## Summary

| ID | Type | Delta | Codability | Lines | Label |
|---|---|---|---|---|---|
| UM-001 | process | NEW | discretionary | L11-78 | Hierarchical filter ordering |
| UM-002 | process | NEW | discretionary | L80-111 | Five-layer trade-quality model; 7-8 of about 10-11 factors |
| UM-003 | process | NEW | discretionary | L113-144 | Pattern matching is not the edge |
| UM-004 | context | NEW | discretionary | L146-164 | Supply and demand as unifying language |
| UM-005 | context | NEW | EOD | L168-188 | Base strength has three components |
| UM-006 | context | NEW | EOD | L190-206 | Area of Interest; stage 2 vs stage 4 |
| UM-007 | context | NEW | EOD | L208-247 | Up base vs down base |
| UM-008 | context | NEW | EOD | L249-285 | Down base is more problematic when |
| UM-009 | context | NEW | EOD | L249-285 | Down base may be acceptable when |
| UM-010 | market | NEW | discretionary | L287-309 | Context can override the base default |
| UM-011 | context | NEW | EOD | L311-328 | Distance from high (40-50% example) |
| UM-012 | context | NEW | EOD | L332-357 | RS is most informative in weak markets |
| UM-013 | context | NEW | EOD | L359-372 | Benchmark should resemble the stock's beta |
| UM-014 | context | NEW | EOD | L374-404 | RS can emerge later in a decline |
| UM-015 | context | NEW | EOD | L406-425 | Peer RS prioritises leaders |
| UM-016 | setup | NEW | EOD | L429-447 | Volume: strong up, weak down; location and progression |
| UM-017 | setup | NEW | EOD | L449-468 | Left-side selling is normal; right side must dry |
| UM-018 | setup | NEW | EOD | L470-484 | Right-side profile near final pivot |
| UM-019 | entry | NEW | EOD | L486-516 | Rising right-side volume near resistance is a warning |
| UM-020 | setup | NEW | EOD | L518-541 | HVQ / HVY / HVE exceptional volume |
| UM-021 | context | NEW | EOD | L545-559 | Stock nature uses history as a prior |
| UM-022 | context | NEW | EOD | L561-584 | Linearity: respects a short MA (often 20 EMA) |
| UM-023 | context | NEW | EOD | L586-619 | Linearity economics |
| UM-024 | context | NEW | discretionary | L621-629 | Time value is technical quality |
| UM-025 | context | NEW | EOD | L631-678 | Thrust power: history of large expansion candles |
| UM-026 | sizing | NEW | EOD | L680-698 | High thrust preferred; low thrust secondary |
| UM-027 | entry | NEW | EOD | L700-738 | Pivot cutter: avoid; wait or switch |
| UM-028 | context | NEW | discretionary | L740-775 | Clean vs messy price action |
| UM-029 | setup | NEW | EOD | L779-804 | Setup readiness: four components |
| UM-030 | setup | NEW | EOD | L806-824 | Pattern families list (nine) |
| UM-031 | setup | NEW | EOD | L826-855 | VCP: progressive contraction, trigger at final |
| UM-032 | setup | NEW | EOD | L857-904 | VCP strength hierarchy |
| UM-033 | setup | NEW | EOD | L906-929 | Pivot location: upper half preferred |
| UM-034 | setup | NEW | EOD | L931-947 | Volume dry-up near pivot |
| UM-035 | setup | NEW | EOD | L949-969 | Final tightness forms |
| UM-036 | setup | NEW | EOD | L971-997 | Too loose bad; too tight can mean low urgency |
| UM-037 | entry | NEW | discretionary | L999-1012 | Low tightness can still work in a great stock |
| UM-038 | setup | NEW | EOD | L1016-1028 | Crow bar |
| UM-039 | setup | NEW | EOD | L1030-1047 | Hook |
| UM-040 | setup | NEW | EOD | L1049-1071 | Fast flag |
| UM-041 | setup | NEW | EOD | L1073-1090 | Crow bar vs hook vs fast flag |
| UM-042 | entry | NEW | EOD | L1092-1110 | Multi-hit resistance |
| UM-043 | setup | NEW | EOD | L1112-1131 | Fakeout / shakeout / reset |
| UM-044 | context | NEW | EOD | L1135-1148 | X-factor: needs one extra driver, not all |
| UM-045 | context | NEW | EOD | L1150-1161 | Sector strength: several signals together |
| UM-046 | context | NEW | EOD | L1163-1179 | Sector breadth denominators |
| UM-047 | context | NEW | EOD | L1181-1197 | Multiple breakouts beat multiple setups |
| UM-048 | setup | NEW | discretionary | L1199-1219 | Sector strength can justify imperfect setups (discretionary) |
| UM-049 | market | CONFIRM | EOD | L1223-1239 | IPO and EP work when the broad market is poor |
| UM-050 | setup | REFINE | EOD | L1241-1279 | EP definition |
| UM-051 | setup | NEW | EOD | L1249-1257 | EP forms: immediate, gap, hidden |
| UM-052 | setup | NEW | EOD | L1259-1263 | Meaningful gap about 2.5%+ |
| UM-053 | context | NEW | EOD | L1281-1297 | EP / IPO bonus decays with time and distance |
| UM-054 | context | NEW | EOD | L1301-1321 | IPO quality = pattern + candles + optional theme |
| UM-055 | process | NEW | discretionary | L1323-1333 | Patterns are behaviour, not geometry |
| UM-056 | setup | NEW | EOD | L1335-1349 | IPO pattern families |
| UM-057 | context | NEW | EOD | L1351-1362 | IPO listing candle: what to watch |
| UM-058 | setup | NEW | EOD | L1364-1384 | 50% retracement heuristic on strong candles |
| UM-059 | setup | NEW | EOD | L1386-1402 | Long lower tail near an important region |
| UM-060 | setup | NEW | EOD | L1404-1428 | Bottom spring: outside-engulfing recovery |
| UM-061 | entry | NEW | EOD | L1430-1441 | Right-side IPO trigger: compressed range break |
| UM-062 | time | CONFIRM | intraday | L1443-1461 | Timeframe hierarchy: daily > 75 min > 15 min |
| UM-063 | process | NEW | intraday | L1463-1481 | 15 minutes is enough for most traders |
| UM-064 | stop | CONFIRM | intraday | L1483-1499 | IPO stop: wider than about 4% is unattractive |
| UM-065 | entry | NEW | EOD | L1501-1511 | First inside bar after listing |
| UM-066 | entry | NEW | EOD | L1513-1523 | IPO pullback after breakout forms a hook |
| UM-067 | breadth-model | REFINE | EOD | L1527-1545 | MBI purpose: aggressive, defensive or sitting out |
| UM-068 | process | NEW | discretionary | L1547-1571 | Objective breadth vs subjective watchlist |
| UM-069 | breadth-model | NEW | EOD | L1573-1586 | MBI raw inputs (universe percentages) |
| UM-070 | breadth-model | NEW | EOD | L1588-1596 | 52-week high/low breadth flag |
| UM-071 | breadth-model | NEW | EOD | L1598-1629 | MA oversold zones (10/20/50/200 EMA) |
| UM-072 | breadth-model | NEW | EOD | L1631-1653 | 20-EMA breadth ratio R20 |
| UM-073 | breadth-model | NEW | EOD | L1655-1675 | 50-EMA breadth ratio R50 |
| UM-074 | breadth-model | NEW | EOD | L1677-1692 | Rate of change in breadth ratios |
| UM-075 | breadth-model | NEW | EOD | L1694-1712 | 4.5R burst ratio |
| UM-076 | breadth-model | NEW | EOD | L1714-1739 | 4.5R MBI colour zones |
| UM-077 | breadth-model | REFINE | intraday | L1725-1739 | 4.5R intraday bands (interview) |
| UM-078 | context | NEW | EOD | L1741-1761 | Why 4.5R over A/D ratio |
| UM-079 | breadth-model | NEW | EOD | L1763-1785 | Daily MBI score: six scored columns |
| UM-080 | breadth-model | NEW | EOD | L1787-1814 | Warning Day and resumption rule |
| UM-081 | process | NEW | discretionary | L1816-1827 | MBI is a tool, not a commandment |
| UM-082 | market | NEW | EOD | L1831-1852 | Three price environments |
| UM-083 | sizing | NEW | EOD | L1854-1882 | Green deployment: starter, then deploy by setup response |
| UM-084 | sizing | NEW | EOD | L1884-1905 | Why he moved away from slow progressive exposure |
| UM-085 | sizing | NEW | EOD | L1907-1918 | Personal portfolio drawdown limit about 3% |
| UM-086 | breadth-model | NEW | EOD | L1920-1942 | Maximum aggression: three aligned conditions |
| UM-087 | market | CONFIRM | EOD | L1946-1958 | Falling market: IPO, EP, gap or event strength |
| UM-088 | market | NEW | EOD | L1960-1972 | Early recovery: add high-RS and held-up names |
| UM-089 | setup | NEW | EOD | L1974-1986 | Do not drop a name on the last panic day |
| UM-090 | setup | NEW | EOD | L1988-2000 | Oversold reversal framework (five conditions) |
| UM-091 | setup | NEW | EOD | L2002-2027 | Oversold count: each attempt more extreme |
| UM-092 | setup | NEW | EOD | L2029-2043 | Panic day: real flush |
| UM-093 | entry | NEW | EOD | L2045-2061 | Prior-low undercut then reclaim |
| UM-094 | setup | NEW | EOD | L2063-2073 | Enormous gap-down invalidates reversal |
| UM-095 | entry | NEW | discretionary | L2077-2092 | Anticipation favoured in favourable markets |
| UM-096 | entry | NEW | EOD | L2094-2112 | MBI state gates anticipation |
| UM-097 | sizing | NEW | intraday | L2114-2134 | Tranches: anticipation, confirmation, optional add |
| UM-098 | stop | NEW | EOD | L2136-2150 | Tight stop requires tight entry |
| UM-099 | process | NEW | discretionary | L2154-2166 | Intraday is not his primary identity |
| UM-100 | time | NEW | intraday | L2168-2210 | Three intraday windows |
| UM-101 | market | NEW | EOD | L2212-2232 | Intraday universe filter: ADR above about 3% |
| UM-102 | time | NEW | intraday | L2234-2251 | Intraday liquidity: 1-minute value about Rs 0.5 crore |
| UM-103 | setup | NEW | intraday | L2253-2263 | Three opening setup families |
| UM-104 | setup | NEW | intraday | L2265-2285 | VWAP pullback |
| UM-105 | entry | NEW | intraday | L2287-2300 | Below-VWAP reclaim is weaker |
| UM-106 | setup | NEW | intraday | L2302-2331 | Spot Burst requirements |
| UM-107 | setup | NEW | intraday | L2333-2357 | Spot-base quality ranking |
| UM-108 | entry | NEW | intraday | L2359-2381 | Opening anticipation ok; mid-market needs confirmation |
| UM-109 | market | NEW | intraday | L2383-2397 | VWAP respect as market filter |
| UM-110 | market | NEW | intraday | L2399-2418 | Intraday 4.5R gate |
| UM-111 | entry | NEW | intraday | L2420-2440 | Limit orders only; tranches in thin liquidity |
| UM-112 | sizing | NEW | intraday | L2442-2457 | Intraday sizing guidelines (personal) |
| UM-113 | process | NEW | intraday | L2459-2482 | Stop trading after two consecutive stop-outs |
| UM-114 | exit | NEW | intraday | L2484-2506 | Intraday trailing references |
| UM-115 | exit | CONFIRM | intraday | L2508-2525 | Parabolic move near 20% upper circuit: take profit near 18-19% |
| UM-116 | exit | CONFIRM | EOD | L2529-2542 | Swing trail: 20 EMA close break |
| UM-117 | exit | REFINE | EOD | L2544-2560 | Sell into strength and trail the runner |
| UM-118 | exit | CONTRADICT | EOD | L2562-2581 | IPO management example: +15-20% sell half |
| UM-119 | exit | NEW | intraday | L2583-2600 | Objective changes the trail (intraday vs swing) |
| UM-120 | sizing | NEW | EOD | L2604-2624 | Account risk = position size x stop % |
| UM-121 | sizing | NEW | EOD | L2626-2646 | Large position size is the point of better selection |
| UM-122 | sizing | NEW | EOD | L2648-2661 | Practical size cap: liquidity, concentration, execution |
| UM-123 | sizing | NEW | EOD | L2663-2686 | Risk ceiling before conviction |
| UM-124 | process | NEW | EOD | L2690-2762 | Swing candidate decision tree |
| UM-125 | process | NEW | intraday | L2764-2809 | Intraday decision tree |
| UM-126 | process | NEW | discretionary | L2813-2893 | Scorecards are checklists, not weighted scores |
| UM-127 | process | NEW | discretionary | L3129-3159 | Quantitative scores need documented formulas |
| UM-128 | process | NEW | discretionary | L2895-2912 | Objective: portfolio impact per unit of risk, time and attention |
| UM-129 | context | NEW | discretionary | L2914-2940 | Latent factor: urgency |
| UM-130 | setup | NEW | discretionary | L2942-2968 | Perfect visuals can underperform |
| UM-131 | breadth-model | REFINE | EOD | L2972-2982 | MBI objective data; thresholds are personal |
| UM-132 | setup | NEW | EOD | L3008-3031 | Volume importance changes by setup |
| UM-133 | setup | NEW | EOD | L3033-3050 | ADR and thrust differ |
| UM-134 | setup | REFINE | EOD | L3052-3065 | Tightness has an optimum (later view) |
| UM-135 | context | NEW | EOD | L3067-3083 | IPO / EP X-factor decays after a major run |
| UM-136 | breadth-model | CONTRADICT | EOD | L3085-3106 | MBI is a risk regime, not a ban on longs |
| UM-137 | process | NEW | discretionary | L3285-3303 | Explanation over opaque score |
| UM-138 | setup | NEW | intraday | L3305-3325 | Spot Burst detector steps (proposed) |
| UM-139 | process | NEW | EOD | L3379-3403 | Research test: up-base vs down-base |
| UM-140 | process | NEW | EOD | L3405-3422 | Research test: linearity metrics |
| UM-141 | process | NEW | EOD | L3424-3440 | Research test: thrust metrics beyond ADR |
| UM-142 | process | NEW | EOD | L3442-3461 | Research test: pivot cutter count |
| UM-143 | process | NEW | EOD | L3463-3485 | Research test: too-tight hypothesis (inverted U) |
| UM-144 | process | NEW | EOD | L3487-3499 | Research test: sector X-factor |
| UM-145 | process | NEW | EOD | L3501-3524 | Research test: MBI validation dimensions |
| UM-146 | process | NEW | EOD | L3526-3548 | Research test: 4.5R monotonicity by bins |
| UM-147 | process | NEW | EOD | L3710-3728 | End-of-day checklist |
| UM-148 | process | NEW | discretionary | L3730-3749 | Before-entry checklist |
| UM-149 | process | NEW | intraday | L3751-3768 | Intraday opening checklist |
| UM-150 | process | NEW | EOD | L3770-3801 | Post-trade review |
| UM-151 | process | NEW | discretionary | L3914-3938 | Edge is urgent demand entered with efficient risk |
| UM-152 | breadth-model | REFINE | EOD | L3161-3180 | MBI calculation spec in the 140 example YAML fails its own formula |
| UM-153 | process | NEW | discretionary | L3182-3283 | Sector breadth display and dashboards (proposals) |
| UM-154 | context | NEW | EOD | FM L2369-2375 | Sector state LEADING from five counts (figure example; cut-point unspecified) |
| UM-155 | context | NEW | EOD | FM L2347-2353 | Stock-nature character label from a metric panel (FAST LINEAR CLEAN example; cut-points unspecified) |
| UM-156 | breadth-model | REFINE | Not codable without inference | FM L1377-1389 | Six scored MBI components are not identified in any source (unresolved) |

## Rules

### UM-001 Hierarchical filter ordering
- Type: process | Section: Opening | Lines: L11-78 | Doc delta: NEW
- Rule: Layers in order: market health, base strength, stock nature, setup readiness, X-factor, entry tactic, stop and position, management. A pattern is not a trade.
- Exact numbers: none
- Intended market state: all
- Mechanism: Each layer filters before the next.
- Codability: discretionary. Proxy: Ordered gates.

### UM-002 Five-layer trade-quality model; 7-8 of about 10-11 factors
- Type: process | Section: 1 | Lines: L80-111 | Doc delta: NEW
- Rule: Five layers: base strength; stock nature; setup readiness; X-factor; market health. A high-quality trade need not satisfy every factor. Working heuristic: about 10-11 factors across the framework; a setup meeting about 7-8 good factors is high quality. Not a validated score.
- Exact numbers: 7-8 of about 10-11 factors (heuristic)
- Intended market state: all
- Mechanism: Combination, not checklist.
- Codability: discretionary. Proxy: Factor count (factor list unspecified as a total).

### UM-003 Pattern matching is not the edge
- Type: process | Section: 2 | Lines: L113-144 | Doc delta: NEW
- Rule: Ask why this stock should produce a large move from this setup in this environment. Pattern + breakout volume + indicator is not sufficient; requires several dimensions.
- Exact numbers: none
- Intended market state: all
- Mechanism: Edge from multi-dimension fit.
- Codability: discretionary. Proxy: None.

### UM-004 Supply and demand as unifying language
- Type: context | Section: 3 | Lines: L146-164 | Doc delta: NEW
- Rule: Up-base vs down-base = overhead supply; high RS = demand under pressure; right-side dry-up = absorption; higher lows = buyers defend sooner; high-volume pole = demand; pivot cutter = demand not urgent; Strong Start = demand shock; VWAP respect = buyers defend average cost; shakeout = breakdown fails.
- Exact numbers: none
- Intended market state: all
- Mechanism: Visual shapes are shortcuts for supply-demand.
- Codability: discretionary. Proxy: None.

### UM-005 Base strength has three components
- Type: context | Section: 4 | Lines: L168-188 | Doc delta: NEW
- Rule: Base strength = Area of Interest (is overhead supply favourable) + Relative Strength (is the stock unusually strong) + Strong Volume Activity (is meaningful demand visible).
- Exact numbers: none
- Intended market state: all
- Mechanism: Three questions.
- Codability: EOD. Proxy: Three scores (not defined in manual).

### UM-006 Area of Interest; stage 2 vs stage 4
- Type: context | Section: 5 | Lines: L190-206 | Doc delta: NEW
- Rule: For a swing trader the main distinction is constructive advancing structure (stage 2) vs weak declining structure (stage 4). Core tool: Area of Interest.
- Exact numbers: stage labels only
- Intended market state: stage 2 vs stage 4
- Mechanism: Overhead supply context.
- Codability: EOD. Proxy: Stage definition unspecified.

### UM-007 Up base vs down base
- Type: context | Section: 6 | Lines: L208-247 | Doc delta: NEW
- Rule: A consolidation is an up base when it forms above the previous meaningful weekly consolidation; a down base forms below it. Umang generally prefers up bases because there is less overhead supply from trapped holders.
- Exact numbers: 'previous meaningful weekly consolidation' (boundary unspecified)
- Intended market state: all
- Mechanism: Less trapped supply overhead.
- Codability: EOD. Proxy: Weekly consolidation box.

### UM-008 Down base is more problematic when
- Type: context | Section: 7 | Lines: L249-285 | Doc delta: NEW
- Rule: Down base is more problematic when: prior weekly base was very long; current base much shorter than prior base; stock fell very far from previous high; fall occurred on heavy volume; many trapped holders may remain overhead.
- Exact numbers: 'very long', 'much shorter' unspecified
- Intended market state: down base
- Mechanism: Large trapped supply above.
- Codability: EOD. Proxy: Base-length ratio (threshold unspecified).

### UM-009 Down base may be acceptable when
- Type: context | Section: 7 | Lines: L249-285 | Doc delta: NEW
- Rule: Down base may be less problematic when: prior base small; decline not severe; selling volume relatively low; current consolidation long enough to absorb supply; market rewards depressed or down-base names.
- Exact numbers: all unspecified
- Intended market state: down base
- Mechanism: Supply already absorbed.
- Codability: EOD. Proxy: Decline depth and selling-volume tests (thresholds unspecified).

### UM-010 Context can override the base default
- Type: market | Section: 8 | Lines: L287-309 | Doc delta: NEW
- Rule: No single rule is absolute. If the market rewards depressed names, a down base can still work. Swing holding: down base usually lower priority. Intraday: may still be acceptable.
- Exact numbers: none
- Intended market state: rotation into depressed names
- Mechanism: Objective-dependent acceptability.
- Codability: discretionary. Proxy: Market-rotation tag.

### UM-011 Distance from high (40-50% example)
- Type: context | Section: 9 | Lines: L311-328 | Doc delta: NEW
- Rule: A stock down 40-50% from a major peak carries different overhead supply. A small base right after a very deep decline should not automatically be treated as a fresh Stage-2 continuation base.
- Exact numbers: 40-50% (illustrative); threshold unspecified
- Intended market state: post-deep-decline
- Mechanism: Deep declines need more time to repair trapped supply.
- Codability: EOD. Proxy: Drawdown from peak.

### UM-012 RS is most informative in weak markets
- Type: context | Section: 10 | Lines: L332-357 | Doc delta: NEW
- Rule: Real RS usefulness appears when the market falls. Examples: benchmark -20% vs stock +20%; benchmark -19% with stock 0% still counts as strong relative behaviour.
- Exact numbers: -20/+20; -19/0 (illustrative)
- Intended market state: weak market
- Mechanism: Divergence in down tape reveals demand.
- Codability: EOD. Proxy: Stock vs benchmark return during benchmark drawdown.

### UM-013 Benchmark should resemble the stock's beta
- Type: context | Section: 11 | Lines: L359-372 | Doc delta: NEW
- Rule: For small and mid caps compare with something closer to the universe, e.g. Nifty 500 or Nifty MidSmall 400, rather than only a heavyweight index.
- Exact numbers: Nifty 500; Nifty MidSmall 400
- Intended market state: all
- Mechanism: Beta and universe match.
- Codability: EOD. Proxy: Benchmark mapping.

### UM-014 RS can emerge later in a decline
- Type: context | Section: 12 | Lines: L374-404 | Doc delta: NEW
- Rule: Phase 1 everything falls; Phase 2 leader stops falling; Phase 3 leader rises while market still weak. The improvement itself matters; do not require outperformance from the market top.
- Exact numbers: none
- Intended market state: late-decline
- Mechanism: Leader resilience appears before market turn.
- Codability: EOD. Proxy: Leader slope during benchmark decline.

### UM-015 Peer RS prioritises leaders
- Type: context | Section: 13 | Lines: L406-425 | Doc delta: NEW
- Rule: Compare a stock with direct peers. If the sector is strong and Stock A is at highs while Stock B lags, Stock A is the leader. A stock can beat the index but trail the sector's best names.
- Exact numbers: none
- Intended market state: strong sector
- Mechanism: Leadership within a group.
- Codability: EOD. Proxy: Peer rank.

### UM-016 Volume: strong up, weak down; location and progression
- Type: setup | Section: 14 | Lines: L429-447 | Doc delta: NEW
- Rule: Up moves: prefer strong volume. Down moves: prefer weaker volume. The goal is the location and progression of volume within the structure, not green good and red bad.
- Exact numbers: none
- Intended market state: advancing structure
- Mechanism: Demand on advances, lack of supply on declines.
- Codability: EOD. Proxy: Up-volume vs down-volume ratio (threshold unspecified).

### UM-017 Left-side selling is normal; right side must dry
- Type: setup | Section: 15 | Lines: L449-468 | Doc delta: NEW
- Rule: After a big advance heavy left-side selling can be normal as participants book profit. What matters is whether selling diminishes toward the right side.
- Exact numbers: none
- Intended market state: base
- Mechanism: Supply dries as base matures.
- Codability: EOD. Proxy: Volume trend across base.

### UM-018 Right-side profile near final pivot
- Type: setup | Section: 16 | Lines: L470-484 | Doc delta: NEW
- Rule: Near the final pivot want: lower volume; lower volatility; small down candles; few heavy distribution bars; strong demand bars when expansion occurs. If supply absorbed, very little volume needed in the final tight region.
- Exact numbers: none
- Intended market state: final pivot
- Mechanism: Supply absorbed.
- Codability: EOD. Proxy: Right-side volume and range ratios (thresholds unspecified).

### UM-019 Rising right-side volume near resistance is a warning
- Type: entry | Section: 17 | Lines: L486-516 | Doc delta: NEW
- Rule: If the right side becomes more active and volatile near resistance, supply may not be absorbed. He may wait for a decisive expansion followed by a smaller dry hook, crow bar or flag, rather than buy inside the noisy base.
- Exact numbers: none
- Intended market state: near resistance
- Mechanism: Unabsorbed supply; choppy breakout.
- Codability: EOD. Proxy: Right-side volume trend near resistance.

### UM-020 HVQ / HVY / HVE exceptional volume
- Type: setup | Section: 18 | Lines: L518-541 | Doc delta: NEW
- Rule: HVQ = highest volume in a quarter; HVY = highest in a year; HVE = highest ever. Exceptional volume inside a constructive base or pole is a positive X-factor. HVE after a huge mature rally near all-time highs can be a topping warning. Location changes the reading.
- Exact numbers: quarter; year; ever (rank windows)
- Intended market state: constructive base or pole vs mature rally
- Mechanism: Accumulation in right location; exhaustion in wrong location.
- Codability: EOD. Proxy: Volume rank over quarter/year/all-time; location tag.

### UM-021 Stock nature uses history as a prior
- Type: context | Section: 19 | Lines: L545-559 | Doc delta: NEW
- Rule: Ask: is it easy to ride; easy to time; can it produce large candles; does it shake traders out repeatedly; does it waste time. Chart shows the present; stock nature uses prior moves.
- Exact numbers: none
- Intended market state: all
- Mechanism: Past behaviour predicts tradeability.
- Codability: EOD. Proxy: Historical move statistics (see research tests).

### UM-022 Linearity: respects a short MA (often 20 EMA)
- Type: context | Section: 20 | Lines: L561-584 | Doc delta: NEW
- Rule: A linear stock advances substantially while respecting a chosen short-term MA, often the 20 EMA. Most attractive: trends strongly, pulls back modestly, rarely closes decisively below the average.
- Exact numbers: 20 EMA (often); 'rarely' unspecified
- Intended market state: trend
- Mechanism: Persistent respect of trend average.
- Codability: EOD. Proxy: Closes above 20 EMA ratio; excursion below (thresholds unspecified).

### UM-023 Linearity economics
- Type: context | Section: 21 | Lines: L586-619 | Doc delta: NEW
- Rule: A linear stock allows one good entry, one long hold, large portfolio impact. A non-linear stock needs entry, stop, re-entry, stop, re-entry, costing multiple R, time, attention, fatigue and re-entry difficulty even if it ends higher.
- Exact numbers: none
- Intended market state: all
- Mechanism: Repeated stop-outs cost R.
- Codability: EOD. Proxy: Count of stop-and-re-entry cycles.

### UM-024 Time value is technical quality
- Type: context | Section: 22 | Lines: L621-629 | Doc delta: NEW
- Rule: Time is a trading resource. A stock that takes weeks to do nothing while another leader moves immediately carries opportunity cost. A setup that eventually works can still be inferior.
- Exact numbers: weeks (qualitative)
- Intended market state: all
- Mechanism: Opportunity cost of capital and attention.
- Codability: discretionary. Proxy: Days-to-move metric.

### UM-025 Thrust power: history of large expansion candles
- Type: context | Section: 23-24 | Lines: L631-678 | Doc delta: NEW
- Rule: Thrust power = demonstrated ability to produce large expansion candles. Not identical to ADR. A stock emerging from a long base may show low current ADR yet repeated 10-15% expansion bars in history. ADR is a current-volatility filter; use historical thrust for expansion capacity.
- Exact numbers: 10-15% expansion bars (history)
- Intended market state: all
- Mechanism: Historical expansion capacity.
- Codability: EOD. Proxy: Largest 1D gain over 1Y; count of big days (research proposals in section 151).

### UM-026 High thrust preferred; low thrust secondary
- Type: sizing | Section: 25 | Lines: L680-698 | Doc delta: NEW
- Rule: High thrust stocks can give meaningful portfolio impact without concentrating capital. A slow large cap with a tiny stop may allow huge size mathematically, but practical limits (concentration, liquidity) make that inefficient.
- Exact numbers: none
- Intended market state: all
- Mechanism: Practical size limit.
- Codability: EOD. Proxy: Thrust rank.

### UM-027 Pivot cutter: avoid; wait or switch
- Type: entry | Section: 26-27 | Lines: L700-738 | Doc delta: NEW
- Rule: A pivot cutter breaks the trigger, fails, tightens, breaks again, and may finally work. He generally dislikes it. After repeated pivot cutting wait for a later setup or trade another name. The trader may lose 1R, another 1R, time and attention. No count given.
- Exact numbers: no count of failed breaks given
- Intended market state: all
- Mechanism: Failed breaks cost R and time.
- Codability: EOD. Proxy: Failed-break count within band (research proposal in section 152).

### UM-028 Clean vs messy price action
- Type: context | Section: 28 | Lines: L740-775 | Doc delta: NEW
- Rule: Clean: advances quickly, corrects weakly, tightens efficiently, resumes. Messy: many candles to advance, erases gains quickly, repeated upper wicks, crosses the pivot repeatedly, refuses to lift. Question: can I time this without paying for repeated false starts?
- Exact numbers: none
- Intended market state: all
- Mechanism: Cost of false starts.
- Codability: discretionary. Proxy: Count of pivot crosses; upper-wick count (thresholds unspecified).

### UM-029 Setup readiness: four components
- Type: setup | Section: 29-30 | Lines: L779-804 | Doc delta: NEW
- Rule: Readiness = pattern + pivot location + volume dry-up + final tightness. Pattern is a timing structure, not the whole trade.
- Exact numbers: none
- Intended market state: all
- Mechanism: Four readiness dimensions.
- Codability: EOD. Proxy: Four sub-scores (definition unspecified).

### UM-030 Pattern families list (nine)
- Type: setup | Section: 30 | Lines: L806-824 | Doc delta: NEW
- Rule: Families: 3T VCP; inverted head-and-shoulders; inverted head-and-shoulders on trendline; hook; crow bar; fast flag; normal flag; multi-hit resistance; fakeout / shakeout / reset.
- Exact numbers: nine families
- Intended market state: all
- Mechanism: Timing structures.
- Codability: EOD. Proxy: Shape classifiers (no numeric rules).

### UM-031 VCP: progressive contraction, trigger at final
- Type: setup | Section: 31 | Lines: L826-855 | Doc delta: NEW
- Rule: Range contracts progressively T1, T2, T3; trigger at the final contraction. Ideal: higher lows, decreasing supply, final squeeze.
- Exact numbers: 3T (count)
- Intended market state: base
- Mechanism: Supply shrinks; demand rising lows.
- Codability: EOD. Proxy: Successive contraction depth; higher-low count.

### UM-032 VCP strength hierarchy
- Type: setup | Section: 32 | Lines: L857-904 | Doc delta: NEW
- Rule: Strongest: flat highs with rising lows. Neutral: lower highs with higher lows. Weaker: lower highs with flat lows. Context can change the conclusion.
- Exact numbers: three geometries
- Intended market state: base
- Mechanism: Demand rising against fixed or falling resistance.
- Codability: EOD. Proxy: Swing-high slope and swing-low slope.

### UM-033 Pivot location: upper half preferred
- Type: setup | Section: 33 | Lines: L906-929 | Doc delta: NEW
- Rule: Divide the base vertically: high pivot preferred; mid pivot usable; low pivot avoid. Final pivot near the top or upper half of the base: less distance to highs, less overhead supply, less time value lost, stronger evidence buyers reclaimed structure.
- Exact numbers: upper half (qualitative)
- Intended market state: base
- Mechanism: Less overhead and time cost.
- Codability: EOD. Proxy: Pivot percentile in base range.

### UM-034 Volume dry-up near pivot
- Type: setup | Section: 34 | Lines: L931-947 | Doc delta: NEW
- Rule: If the final right side stays active and noisy, supply may not be finished. Preferred: tight price action with volume shrinking into the pivot.
- Exact numbers: none
- Intended market state: final pivot
- Mechanism: Supply exhausted.
- Codability: EOD. Proxy: Volume vs trailing average into pivot.

### UM-035 Final tightness forms
- Type: setup | Section: 35 | Lines: L949-969 | Doc delta: NEW
- Rule: Tightness forms: inside bar; triple tight closing; several-day low-volume pullback; mini coil (one larger candle containing multiple smaller candles).
- Exact numbers: 'triple' count implied; inside-bar count unspecified
- Intended market state: final pivot
- Mechanism: Compression before trigger.
- Codability: EOD. Proxy: Inside-bar and close-range tests.

### UM-036 Too loose bad; too tight can mean low urgency
- Type: setup | Section: 36 | Lines: L971-997 | Doc delta: NEW
- Rule: More tightness is not always better. Too loose: bad. Good tightness: ideal. Too tight: can imply insufficient urgency, because extremely high-demand stocks move rather than give endless tightness. Observational, not a law.
- Exact numbers: none
- Intended market state: all
- Mechanism: Urgency versus perfect compression.
- Codability: EOD. Proxy: Range-percentile bins (see research test).

### UM-037 Low tightness can still work in a great stock
- Type: entry | Section: 37 | Lines: L999-1012 | Doc delta: NEW
- Rule: If demand is very high, volume structure is excellent, stock nature is strong and the market is good, the stock may launch before the textbook squeeze is visually perfect. Waiting for one more tight day can cost the trade.
- Exact numbers: none
- Intended market state: strong demand, good market
- Mechanism: Urgency beats perfect tightness.
- Codability: discretionary. Proxy: Multi-factor flag; no threshold.

### UM-038 Crow bar
- Type: setup | Section: 38 | Lines: L1016-1028 | Doc delta: NEW
- Rule: A strong expansion candle followed by roughly 1-3 small candles. Small candles show the expansion is being digested without meaningful retracement.
- Exact numbers: 1-3 small candles
- Intended market state: continuation
- Mechanism: Digestion without retrace.
- Codability: EOD. Proxy: Candle-count and retrace-depth tests.

### UM-039 Hook
- Type: setup | Section: 39 | Lines: L1030-1047 | Doc delta: NEW
- Rule: A strong move followed by a small pullback toward a moving average; price comes to the EMA.
- Exact numbers: none
- Intended market state: continuation
- Mechanism: Price returns to the average.
- Codability: EOD. Proxy: Distance to EMA at pullback.

### UM-040 Fast flag
- Type: setup | Section: 40 | Lines: L1049-1071 | Doc delta: NEW
- Rule: After the expansion price stays relatively high while the MA catches up. Typical duration about 5-10 days, or roughly 1-2 weeks. Shorter is generally preferred.
- Exact numbers: about 5-10 days (1-2 weeks); shorter preferred
- Intended market state: continuation
- Mechanism: MA rises to meet price.
- Codability: EOD. Proxy: Days since expansion; MA slope.

### UM-041 Crow bar vs hook vs fast flag
- Type: setup | Section: 41 | Lines: L1073-1090 | Doc delta: NEW
- Rule: Crow bar: price barely waits. Hook: price comes to the EMA. Fast flag: the EMA comes to price. These are general continuation behaviours, used beyond IPOs.
- Exact numbers: none
- Intended market state: continuation
- Mechanism: Which element moves: price or MA.
- Codability: EOD. Proxy: Classifier on price-to-MA distance.

### UM-042 Multi-hit resistance
- Type: entry | Section: 42 | Lines: L1092-1110 | Doc delta: NEW
- Rule: A repeatedly tested resistance can weaken. He trades this in some contexts but generally prefers a real breakout followed by a continuation structure, because repeated tests consume time.
- Exact numbers: hit count unspecified
- Intended market state: resistance
- Mechanism: Repeated tests erode the level.
- Codability: EOD. Proxy: Test count at resistance (threshold unspecified).

### UM-043 Fakeout / shakeout / reset
- Type: setup | Section: 43 | Lines: L1112-1131 | Doc delta: NEW
- Rule: Structure: breakout, failure, shakeout, then a reset that forms a new trigger. More useful in difficult or bearish markets; less enthusiastic in strong bull markets where cleaner setups exist.
- Exact numbers: none
- Intended market state: difficult or bearish market
- Mechanism: Failed breakout clears supply, then new trigger.
- Codability: EOD. Proxy: Breakout-failure then reclaim test.

### UM-044 X-factor: needs one extra driver, not all
- Type: context | Section: 44 | Lines: L1135-1148 | Doc delta: NEW
- Rule: The setup needn't have every X-factor, but needs something extra explaining why it may become an outlier. Four named: sector strength; IPO, EP or meaningful gap; high relative strength; exceptional volume activity.
- Exact numbers: four categories
- Intended market state: all
- Mechanism: Outlier explanation.
- Codability: EOD. Proxy: X-factor flags.

### UM-045 Sector strength: several signals together
- Type: context | Section: 45 | Lines: L1150-1161 | Doc delta: NEW
- Rule: A sector is interesting when several appear together: many stocks within about 15-20% of 52-week highs; multiple valid setups; multiple breakouts; strong volume activity.
- Exact numbers: 15-20% of 52-week high
- Intended market state: sector leadership
- Mechanism: Group demand concentrated.
- Codability: EOD. Proxy: Count of sector stocks within 15-20% of 52w high; setups; breakouts; volume.

### UM-046 Sector breadth denominators
- Type: context | Section: 46 | Lines: L1163-1179 | Doc delta: NEW
- Rule: Do not call a sector strong because two stocks moved. Count: sector size; stocks near highs; quality setups; breakouts; exceptional volume. Sector size changes the denominator.
- Exact numbers: none
- Intended market state: sector
- Mechanism: Denominator-aware breadth.
- Codability: EOD. Proxy: Ratio counts over sector size.

### UM-047 Multiple breakouts beat multiple setups
- Type: context | Section: 47 | Lines: L1181-1197 | Doc delta: NEW
- Rule: Setups become breakouts, which become follow-through. Ten setups is promising; setups that actually break out and follow through is stronger evidence.
- Exact numbers: none
- Intended market state: sector
- Mechanism: Evidence accumulates from setup to follow-through.
- Codability: EOD. Proxy: Setup-to-breakout-to-follow-through counts.

### UM-048 Sector strength can justify imperfect setups (discretionary)
- Type: setup | Section: 48, 131 | Lines: L1199-1219 | Doc delta: NEW
- Rule: When a theme is extremely strong he sometimes accepted structures that were not his textbook ideal. He does not resolve this mechanically; sector strength is an additional probability factor. No formula gives how much override is allowed; treat as discretionary and needing validation.
- Exact numbers: override amount unspecified
- Intended market state: very strong theme
- Mechanism: Theme urgency overrides setup purity.
- Codability: discretionary. Proxy: None (validate before coding).

### UM-049 IPO and EP work when the broad market is poor
- Type: market | Section: 49 | Lines: L1223-1239 | Doc delta: CONFIRM
- Rule: General market engine weak plus stock-specific engine strong equals individual opportunity. IPOs and EPs should receive extra priority when structure is good.
- Exact numbers: none
- Intended market state: weak broad market
- Mechanism: Stock-specific engine independent of index.
- Codability: EOD. Proxy: Stock-specific event flag.
- Doc delta note: Doc Tier 2 describes catalyst-driven regimes; the doc does not state the weak-tape point.

### UM-050 EP definition
- Type: setup | Section: 50 | Lines: L1241-1279 | Doc delta: REFINE
- Rule: Episodic Pivot: earnings or news produces an unusually strong price and volume reaction that can change the stock's character.
- Exact numbers: none
- Intended market state: post-event
- Mechanism: Repricing from information.
- Codability: EOD. Proxy: Event-day volume rank and range.
- Doc delta note: Doc Tier 2 defines EP/PEAD around gap-up earnings with multi-week continuation. Manual defines EP by strong price/volume reaction; gap is one form; no multi-week requirement.

### UM-051 EP forms: immediate, gap, hidden
- Type: setup | Section: 50 | Lines: L1249-1257 | Doc delta: NEW
- Rule: Immediate: earnings -> gap or big bar -> setup. Hidden EP: small immediate reaction, then steady improvement, then a major base breakout later.
- Exact numbers: none
- Intended market state: post-event
- Mechanism: Immediate or delayed repricing.
- Codability: EOD. Proxy: Post-event improvement and later base breakout.

### UM-052 Meaningful gap about 2.5%+
- Type: setup | Section: 50 | Lines: L1259-1263 | Doc delta: NEW
- Rule: A meaningful gap is itself evidence of a change. Umang uses roughly 2.5% or more as a meaningful-gap heuristic in some discussions.
- Exact numbers: about 2.5%+ (heuristic)
- Intended market state: post-event
- Mechanism: Gap signals urgency.
- Codability: EOD. Proxy: Open vs prior close >= 2.5%.

### UM-053 EP / IPO bonus decays with time and distance
- Type: context | Section: 51, 136 | Lines: L1281-1297 | Doc delta: NEW
- Rule: After a large run following the event, judge the later setup as a normal continuation setup. Example: fresh IPO base gets IPO X-factor; stock already up 100% many months later is a normal mature setup. Do not award IPO or EP bonus indefinitely.
- Exact numbers: +100% (illustrative)
- Intended market state: post-run
- Mechanism: Narrative value expires.
- Codability: EOD. Proxy: Days since event; run since event.

### UM-054 IPO quality = pattern + candles + optional theme
- Type: context | Section: 52 | Lines: L1301-1321 | Doc delta: NEW
- Rule: Fresh IPOs have little history, so broader stock-nature tools are unavailable. IPO quality = pattern + candles + theme (optional bonus). Volume matters less than in a mature weekly base.
- Exact numbers: none
- Intended market state: IPO
- Mechanism: Pattern carries more information when history is short.
- Codability: EOD. Proxy: Pattern and candle tests.

### UM-055 Patterns are behaviour, not geometry
- Type: process | Section: 53 | Lines: L1323-1333 | Doc delta: NEW
- Rule: Live patterns rarely look like textbook drawings. A slightly imperfect head-and-shoulders or contraction can represent the same behaviour. Use geometry to visualise behaviour, not for pixel matching.
- Exact numbers: none
- Intended market state: all
- Mechanism: Behaviour over shape.
- Codability: discretionary. Proxy: None.

### UM-056 IPO pattern families
- Type: setup | Section: 54 | Lines: L1335-1349 | Doc delta: NEW
- Rule: Recurring IPO structures: VCP; inverted head-and-shoulders; inverted head-and-shoulders on trendline; crow bar; hook; fast flag; later or larger flag structures. These also appear on other timeframes and non-IPO stocks.
- Exact numbers: seven families
- Intended market state: IPO
- Mechanism: Same behavioural structures.
- Codability: EOD. Proxy: Shape classifiers.

### UM-057 IPO listing candle: what to watch
- Type: context | Section: 55 | Lines: L1351-1362 | Doc delta: NEW
- Rule: Watch: whether price holds the upper part of the first listing candle; whether 50% of a strong listing candle is defended; whether long lower tails form; whether the IPO-day low is violated and reclaimed.
- Exact numbers: 50% of listing candle
- Intended market state: post-listing
- Mechanism: First-day demand and supply record.
- Codability: EOD. Proxy: Listing-candle levels.

### UM-058 50% retracement heuristic on strong candles
- Type: setup | Section: 56 | Lines: L1364-1384 | Doc delta: NEW
- Rule: If a strong IPO-day candle is not retraced more than about half, that is continued strength. A large bearish candle whose 50% level is reclaimed can indicate the bearish move is being negated. Heuristic, not a law.
- Exact numbers: about 50%
- Intended market state: post-listing
- Mechanism: Half-candle defence shows demand.
- Codability: EOD. Proxy: Candle midpoint test.

### UM-059 Long lower tail near an important region
- Type: setup | Section: 57 | Lines: L1386-1402 | Doc delta: NEW
- Rule: A long lower wick: price pushed lower and demand pulled it back. A long tail near an important lower region is more useful than a random wick. Context matters.
- Exact numbers: none
- Intended market state: near important lower region
- Mechanism: Demand absorbed the push.
- Codability: EOD. Proxy: Tail-to-range ratio near support (threshold unspecified).

### UM-060 Bottom spring: outside-engulfing recovery
- Type: setup | Section: 58 | Lines: L1404-1428 | Doc delta: NEW
- Rule: Day 1 bearish decline; Day 2 strong outside or engulfing recovery. Demand overwhelms the prior selling impulse.
- Exact numbers: two-day pattern
- Intended market state: bottoming
- Mechanism: Recovery absorbs prior decline.
- Codability: EOD. Proxy: Engulfing test on two consecutive days.

### UM-061 Right-side IPO trigger: compressed range break
- Type: entry | Section: 59 | Lines: L1430-1441 | Doc delta: NEW
- Rule: The final right side often uses an inside bar, double inside bar, mini coil or tight VCP. The trigger is the break of that compressed range.
- Exact numbers: none
- Intended market state: post-listing right side
- Mechanism: Break of compression.
- Codability: EOD. Proxy: Break of inside-bar or mini-coil range.

### UM-062 Timeframe hierarchy: daily > 75 min > 15 min
- Type: time | Section: 60 | Lines: L1443-1461 | Doc delta: CONFIRM
- Rule: Higher timeframe sets context; lower timeframe optimises risk. Do not take a random attractive 15-minute pattern if the 75-minute and daily structure are poor.
- Exact numbers: daily > 75 min > 15 min
- Intended market state: all
- Mechanism: Context from higher timeframe.
- Codability: intraday. Proxy: Multi-timeframe gate.
- Doc delta note: Doc Tier 2 mentions multi-timeframe IPO structures; the doc gives no hierarchy.

### UM-063 15 minutes is enough for most traders
- Type: process | Section: 61 | Lines: L1463-1481 | Doc delta: NEW
- Rule: He may go lower personally, but says most traders do not need to. Lower timeframes give more entries, more false signals and more cognitive load. 15 minutes captures most useful IPO structures.
- Exact numbers: 15 min
- Intended market state: all
- Mechanism: Signal frequency vs false signals.
- Codability: intraday. Proxy: Timeframe setting.

### UM-064 IPO stop: wider than about 4% is unattractive
- Type: stop | Section: 62 | Lines: L1483-1499 | Doc delta: CONFIRM
- Rule: For a fresh listing, if the stop becomes much wider than roughly 4%, the trade becomes mathematically less attractive. He searches lower timeframes for structural stops near 1.4%, 1.5%, or 2%.
- Exact numbers: about 4% cap; 1.4%, 1.5%, 2% targets
- Intended market state: fresh IPO
- Mechanism: Stop width sets size and efficiency.
- Codability: intraday. Proxy: Stop percent from structural low.
- Doc delta note: Doc Tier 2 says initial structural stop; the 4% cap and 1.4/1.5/2% targets are not in the doc.

### UM-065 First inside bar after listing
- Type: entry | Section: 63 | Lines: L1501-1511 | Doc delta: NEW
- Rule: The first inside bar after listing or initial expansion is repeatedly highlighted as an important trigger: first meaningful compression, early in the lifecycle, often before the setup is obvious.
- Exact numbers: first inside bar
- Intended market state: post-listing
- Mechanism: Early compression.
- Codability: EOD. Proxy: First inside-bar detector after listing.

### UM-066 IPO pullback after breakout forms a hook
- Type: entry | Section: 64 | Lines: L1513-1523 | Doc delta: NEW
- Rule: A first pullback toward a short MA can form a hook. Same rules: original IPO strength intact; no major downside follow-through; a smaller timeframe creates the tight trigger.
- Exact numbers: short MA (unspecified)
- Intended market state: post-breakout
- Mechanism: Hook as re-entry.
- Codability: EOD. Proxy: Hook detector.

### UM-067 MBI purpose: aggressive, defensive or sitting out
- Type: breadth-model | Section: 65 | Lines: L1527-1545 | Doc delta: REFINE
- Rule: MBI is not designed to predict the Nifty. It answers: should I be aggressive, defensive, or sitting out? Thresholds were built against his own trading P&L, not as universal market direction theory.
- Exact numbers: three states
- Intended market state: all
- Mechanism: Exposure regime, not forecast.
- Codability: EOD. Proxy: Regime label.
- Doc delta note: Doc says MBI-EM is an exposure model that maps participation across market structures. Manual never expands MBI as Exposure Model.

### UM-068 Objective breadth vs subjective watchlist
- Type: process | Section: 66 | Lines: L1547-1571 | Doc delta: NEW
- Rule: Watchlist and price-action feedback are valuable but subjective (bias, selection, interpretation). MBI gives an objective reference. When MBI, 4.5R and watchlist feedback all agree he becomes materially more aggressive.
- Exact numbers: three-way agreement
- Intended market state: all
- Mechanism: Objective plus subjective concordance.
- Codability: discretionary. Proxy: Watchlist score (not defined).

### UM-069 MBI raw inputs (universe percentages)
- Type: breadth-model | Section: 67 | Lines: L1573-1586 | Doc delta: NEW
- Rule: Inputs as universe percentages: stocks at 52-week highs; at 52-week lows; up 4.5% or more; down 4.5% or more; above and below 10 EMA; above and below 20 EMA; above and below 50 EMA; above and below 200 EMA.
- Exact numbers: 4.5%; 10/20/50/200 EMA
- Intended market state: all
- Mechanism: Breadth and burst inputs.
- Codability: EOD. Proxy: Universe daily OHLC; fully codable.

### UM-070 52-week high/low breadth flag
- Type: breadth-model | Section: 68 | Lines: L1588-1596 | Doc delta: NEW
- Rule: If new 52-week lows exceed new 52-week highs, the indicator flags bearish breadth. Contextual evidence only; other MBI components matter more for decisions.
- Exact numbers: new lows > new highs (no percent threshold)
- Intended market state: bearish breadth
- Mechanism: Net new highs and lows.
- Codability: EOD. Proxy: Daily new-high and new-low counts.

### UM-071 MA oversold zones (10/20/50/200 EMA)
- Type: breadth-model | Section: 69 | Lines: L1598-1629 | Doc delta: NEW
- Rule: Percent above 10 EMA: under 15 green (oversold), under 10 orange (more oversold). Above 20 EMA: under 20 green, under 15 orange. Above 50 EMA: under 25 green, under 20 orange. Above 200 EMA: described as the same broad thresholds as the 50 EMA. Used for oversold reversal work, not ordinary buy signals.
- Exact numbers: 10EMA <15/<10; 20EMA <20/<15; 50EMA <25/<20; 200EMA same as 50 (described)
- Intended market state: oversold
- Mechanism: Broad participation at extreme low.
- Codability: EOD. Proxy: Percent above each EMA.
- Doc delta note: 200 EMA thresholds are stated only as 'same broad thresholds' in the described implementation; treat as ambiguous.

### UM-072 20-EMA breadth ratio R20
- Type: breadth-model | Section: 70 | Lines: L1631-1653 | Doc delta: NEW
- Rule: R20 = 100 x (percent above 20 EMA) / (percent below 20 EMA). Green above 75 (favourable); red below 50 (unfavourable); white 50-75 (intermediate). Personalised thresholds from his own P&L study. Derived equivalents: R20 = 75 corresponds to about 42.9% above; R20 = 50 to about 33.3% above.
- Exact numbers: >75; <50; 50-75; derived 42.9% and 33.3%
- Intended market state: all
- Mechanism: Above vs below ratio.
- Codability: EOD. Proxy: Ratio from breadth counts.

### UM-073 50-EMA breadth ratio R50
- Type: breadth-model | Section: 71 | Lines: L1655-1675 | Doc delta: NEW
- Rule: R50 = 100 x (percent above 50 EMA) / (percent below 50 EMA). Working thresholds: above about 85 green (favourable); below 60 red (unfavourable); middle white. Derived equivalents: 85 corresponds to about 46.0% above; 60 to about 37.5% above.
- Exact numbers: >~85; <60; derived 46.0% and 37.5%
- Intended market state: all
- Mechanism: Above vs below ratio.
- Codability: EOD. Proxy: Ratio from breadth counts.

### UM-074 Rate of change in breadth ratios
- Type: breadth-model | Section: 72 | Lines: L1677-1692 | Doc delta: NEW
- Rule: Sudden changes in the ratios are scored. Change above +20 is positive; below -20 is negative. Direction of improvement matters, not only absolute level.
- Exact numbers: +20; -20 (lookback unspecified)
- Intended market state: all
- Mechanism: Momentum of breadth.
- Codability: EOD. Proxy: Ratio change over lookback (lookback unspecified).

### UM-075 4.5R burst ratio
- Type: breadth-model | Section: 73 | Lines: L1694-1712 | Doc delta: NEW
- Rule: 4.5R = 100 x (percent of stocks up 4.5% or more) / (percent down 4.5% or more). Measures burst asymmetry: are large upside moves dominating large downside moves.
- Exact numbers: 4.5%; x100
- Intended market state: all
- Mechanism: Burst asymmetry.
- Codability: EOD. Proxy: Count ratio at 4.5% daily move.
- Doc delta note: Arithmetic check: section 147 dashboard inputs 4.8% and 0.7% give 4.8/0.7 x 100 = 685.7; displayed 684 is within rounding of one-decimal inputs (derived).

### UM-076 4.5R MBI colour zones
- Type: breadth-model | Section: 74 | Lines: L1714-1739 | Doc delta: NEW
- Rule: Under 50 red; 50-200 white; 200-400 green; above 400 orange (strong). Boundary inclusivity not stated.
- Exact numbers: <50; 50-200; 200-400; >400
- Intended market state: all
- Mechanism: Burst asymmetry bands.
- Codability: EOD. Proxy: Band mapping.

### UM-077 4.5R intraday bands (interview)
- Type: breadth-model | Section: 74 | Lines: L1725-1739 | Doc delta: REFINE
- Rule: The intraday interview simplifies: below about 400 avoid ordinary mid-market intraday trades; 800-900 or more is a powerful environment; values around 1000 are described as especially strong. Personal thresholds from his universe and P&L.
- Exact numbers: below ~400 avoid; 800-900+ powerful; ~1000 especially strong
- Intended market state: intraday
- Mechanism: Burst asymmetry needed for intraday follow-through.
- Codability: intraday. Proxy: 4.5R threshold gates.
- Doc delta note: Section 74 colours 200-400 as green, while this interview rule says below 400 is avoid for intraday. Two gates coexist; manual does not say which governs swing.

### UM-078 Why 4.5R over A/D ratio
- Type: context | Section: 75 | Lines: L1741-1761 | Doc delta: NEW
- Rule: A normal advance/decline ratio counts up vs down. 4.5R asks whether big upside bursts dominate big downside bursts. For momentum traders this better reflects whether breakout-style expansion is rewarded.
- Exact numbers: none
- Intended market state: momentum regime
- Mechanism: Expansion vs net count.
- Codability: EOD. Proxy: Burst ratio.

### UM-079 Daily MBI score: six scored columns
- Type: breadth-model | Section: 76 | Lines: L1763-1785 | Doc delta: NEW
- Rule: Green or orange component = +1; red = -1; white = 0. Score >= +3 is GREEN; score <= -3 is RED; otherwise neutral / carry prior state. The six scored fields are not listed in the transcript and must be validated against the original code.
- Exact numbers: six columns; +1/-1/0; +3 and -3 thresholds
- Intended market state: all
- Mechanism: Summed state across components.
- Codability: EOD. Proxy: Six fields UNSPECIFIED; candidate pool of seven components with colour rules: 4.5R, R20, R50, and %above 10/20/50/200 EMA.
- Doc delta note: Blocker for coding: which six of the candidate components are scored is not in the manual.

### UM-080 Warning Day and resumption rule
- Type: breadth-model | Section: 77 | Lines: L1787-1814 | Doc delta: NEW
- Rule: Warning Day: at least three of the six scored components turn red while overall MBI is not yet red. Action: stop initiating; become cautious. Resume before full red only if the warning-day high is closed above, or 4.5R is above 400. If MBI later turns red, wait for the next GREEN state.
- Exact numbers: three of six red; 4.5R > 400
- Intended market state: transition
- Mechanism: Early breadth deterioration signal.
- Codability: EOD. Proxy: Component count; warning-day high close.
- Doc delta note: 'Turn red' is ambiguous: transition on the day or state held. 'Warning-day high' bar definition not stated.

### UM-081 MBI is a tool, not a commandment
- Type: process | Section: 78 | Lines: L1816-1827 | Doc delta: NEW
- Rule: MBI can be a primary timing rule or a confluence tool. He follows it strongly because it correlates with his results. Another trader should validate the same relationship against their own system.
- Exact numbers: none
- Intended market state: all
- Mechanism: Validation required.
- Codability: discretionary. Proxy: Validation test.

### UM-082 Three price environments
- Type: market | Section: 79 | Lines: L1831-1852 | Doc delta: NEW
- Rule: Uptrend: higher highs and higher lows. Downtrend: lower highs and lower lows. Sideways: no clean sequence. Sideways phases whipsaw MBI because breadth components oscillate around thresholds; situational interpretation still matters.
- Exact numbers: none
- Intended market state: up / down / sideways
- Mechanism: Sideways breaks threshold logic.
- Codability: EOD. Proxy: Swing-sequence classifier (definition unspecified).

### UM-083 Green deployment: starter, then deploy by setup response
- Type: sizing | Section: 80 | Lines: L1854-1882 | Doc delta: NEW
- Rule: EOD green: starter position. If next-day setups work, deploy faster; if not, slow down. Personal example: about 10% starter, reaching about 80% deployment within roughly one trading day when MBI green, setups available and watchlist feedback worked. Full build may take roughly 2-4 days when strong. Personal, not generic.
- Exact numbers: about 10% starter; about 80% in about 1 day; 2-4 days full build (personal)
- Intended market state: green
- Mechanism: Exposure follows setup response.
- Codability: EOD. Proxy: Deployment schedule (levels are personal examples).
- Doc delta note: Exposure levels for RED, WARNING and SITTING_OUT are not numeric in the manual.

### UM-084 Why he moved away from slow progressive exposure
- Type: sizing | Section: 81 | Lines: L1884-1905 | Doc delta: NEW
- Rule: With only slow progressive exposure the largest size is added near the market top. MBI recognises the first breadth turn earlier and lets him deploy sooner. Intent: be largest while opportunity is expanding, not after the move matures.
- Exact numbers: none
- Intended market state: green
- Mechanism: Earlier deployment.
- Codability: EOD. Proxy: Deployment timing.
- Doc delta note: Contradicts Sakata progressive-exposure template (open 2, de-risk, add).

### UM-085 Personal portfolio drawdown limit about 3%
- Type: sizing | Section: 82 | Lines: L1907-1918 | Doc delta: NEW
- Rule: He describes a personal portfolio limit of roughly 3%. He does not want to keep adding risk beyond that drawdown or risk boundary. Stated personal policy, not a universal cap.
- Exact numbers: about 3%
- Intended market state: all
- Mechanism: Stops risk add-on past a boundary.
- Codability: EOD. Proxy: Portfolio drawdown tracker.

### UM-086 Maximum aggression: three aligned conditions
- Type: breadth-model | Section: 83 | Lines: L1920-1942 | Doc delta: NEW
- Rule: Three conditions: MBI GREEN; 4.5R strong; watchlist or price-action feedback working. When all three align he deploys rapidly. 'Strong' 4.5R threshold not given numerically in this section.
- Exact numbers: 4.5R 'strong' unspecified (dashboard example 684; intraday 800-900+)
- Intended market state: green + strong burst + PA working
- Mechanism: Concordance of breadth, burst and feedback.
- Codability: EOD. Proxy: Three-condition AND gate; 4.5R strong threshold needs a choice.

### UM-087 Falling market: IPO, EP, gap or event strength
- Type: market | Section: 84 | Lines: L1946-1958 | Doc delta: CONFIRM
- Rule: Preferred opportunities in a falling market: IPO; EP; gap or event-driven strength. Treated as stock-specific engines that can work independently of a weak general tape.
- Exact numbers: none
- Intended market state: falling market
- Mechanism: Stock-specific demand.
- Codability: EOD. Proxy: Event flag.
- Doc delta note: Doc Tier 2 places EP/PEAD in transitional and catalyst-driven regimes.

### UM-088 Early recovery: add high-RS and held-up names
- Type: market | Section: 85 | Lines: L1960-1972 | Doc delta: NEW
- Rule: Add: high-RS stocks; stocks that held during the decline; strong sectors; high-volume flags; combinations. Best recovery candidates often showed strength before the market turned.
- Exact numbers: none
- Intended market state: early recovery
- Mechanism: Leaders lead the turn.
- Codability: EOD. Proxy: RS during decline; held-up flag.

### UM-089 Do not drop a name on the last panic day
- Type: setup | Section: 86 | Lines: L1974-1986 | Doc delta: NEW
- Rule: A stock can hold through most of a correction and print one ugly candle on the final panic day. Do not automatically remove it from the list. That candle may be a market-wide shakeout. If it immediately reclaims that candle the pattern can be powerful.
- Exact numbers: none
- Intended market state: final panic day
- Mechanism: Shakeout clears supply.
- Codability: EOD. Proxy: Reclaim of panic-day candle.

### UM-090 Oversold reversal framework (five conditions)
- Type: setup | Section: 87 | Lines: L1988-2000 | Doc delta: NEW
- Rule: Bottom-fishing tactic, not trend trading. Conditions: (1) current oversold reading more extreme than the previous oversold reading in the same decline; (2) a panic day is preferred; (3) later attempts require increasingly extreme conditions; (4) a prior-low undercut is preferred; (5) very large gap-down volatility can make the setup untradeable.
- Exact numbers: none numeric in this section; see panic-day rule
- Intended market state: bear trend; oversold
- Mechanism: Capitulation then reversal.
- Codability: EOD. Proxy: Oversold metric: presumed to be MA-zone percent (assumption, see note).
- Doc delta note: Assumption: the 'oversold reading' is the MA-zone percent in section 69; manual does not name the metric here.

### UM-091 Oversold count: each attempt more extreme
- Type: setup | Section: 88 | Lines: L2002-2027 | Doc delta: NEW
- Rule: Oversold #1, bounce, lower-high/lower-low sequence, then oversold #2 must be more extreme, then another decline, then oversold #3 must be even more extreme. As the bear trend matures oversold can remain oversold; the tactic becomes progressively more dangerous.
- Exact numbers: no numeric threshold
- Intended market state: bear trend
- Mechanism: Each bear leg needs deeper washout.
- Codability: EOD. Proxy: Count of oversold events in decline.

### UM-092 Panic day: real flush
- Type: setup | Section: 89 | Lines: L2029-2043 | Doc delta: NEW
- Rule: He wants a real flush: a meaningful broad panic or large red session. The exact percentage is garbled in the transcript, so the threshold is UNSPECIFIED.
- Exact numbers: threshold unspecified (garbled)
- Intended market state: capitulation
- Mechanism: Flush clears weak holders.
- Codability: EOD. Proxy: Broad red-session threshold (unspecified).

### UM-093 Prior-low undercut then reclaim
- Type: entry | Section: 90 | Lines: L2045-2061 | Doc delta: NEW
- Rule: Preferred: undercut the previous low, then reclaim. Reason: early bottom-fishers are shaken out before the reversal entry.
- Exact numbers: none
- Intended market state: oversold
- Mechanism: Early bids shaken out.
- Codability: EOD. Proxy: Undercut and reclaim test.

### UM-094 Enormous gap-down invalidates reversal
- Type: setup | Section: 91 | Lines: L2063-2073 | Doc delta: NEW
- Rule: If the next session opens with an enormous gap, volatility is too high, stop geometry is poor and normal reversal logic is unreliable. He may simply pass.
- Exact numbers: 'enormous' unspecified
- Intended market state: post-capitulation
- Mechanism: Stop geometry breaks.
- Codability: EOD. Proxy: Gap threshold (unspecified).

### UM-095 Anticipation favoured in favourable markets
- Type: entry | Section: 92 | Lines: L2077-2092 | Doc delta: NEW
- Rule: He increasingly favours anticipation when conditions are favourable. Earlier entry gives a smaller stop, which gives larger size at the same account risk and larger portfolio impact. Works only when the environment supports it.
- Exact numbers: none
- Intended market state: favourable
- Mechanism: Smaller stop allows bigger size.
- Codability: discretionary. Proxy: Environment gate.

### UM-096 MBI state gates anticipation
- Type: entry | Section: 93 | Lines: L2094-2112 | Doc delta: NEW
- Rule: When MBI is red, anticipated entries often fail to reach the pivot, so demand more confirmation. When MBI turns green, the pivot is hit much more often, so anticipation becomes more viable.
- Exact numbers: none
- Intended market state: red vs green
- Mechanism: Environment changes fill rate.
- Codability: EOD. Proxy: MBI state gate.

### UM-097 Tranches: anticipation, confirmation, optional add
- Type: sizing | Section: 94 | Lines: L2114-2134 | Doc delta: NEW
- Rule: With a larger account, waiting for obvious confirmation creates slippage and full size may be impossible to get. He may use an anticipation tranche, a confirmation tranche and an optional final add instead of buying everything at one breakout price.
- Exact numbers: three tranches (no split given)
- Intended market state: larger account
- Mechanism: Execution cost of obvious breakouts.
- Codability: intraday. Proxy: Tranche split (unspecified).

### UM-098 Tight stop requires tight entry
- Type: stop | Section: 95 | Lines: L2136-2150 | Doc delta: NEW
- Rule: A late entry with an artificially tight stop is inefficient. Do not force a 1% stop anywhere; find the earlier low-risk pivot.
- Exact numbers: 1% (rejected as a forcing target)
- Intended market state: all
- Mechanism: Stop follows entry location.
- Codability: EOD. Proxy: Earlier pivot search.

### UM-099 Intraday is not his primary identity
- Type: process | Section: 96 | Lines: L2154-2166 | Doc delta: NEW
- Rule: He describes himself as primarily a swing trader. He leaned more on intraday because the swing environment was poor and he wanted to avoid overnight risk. Do not treat the intraday framework as the whole methodology.
- Exact numbers: none
- Intended market state: poor swing environment
- Mechanism: Context of intraday use.
- Codability: discretionary. Proxy: None.

### UM-100 Three intraday windows
- Type: time | Section: 97 | Lines: L2168-2210 | Doc delta: NEW
- Rule: Opening about 9:15-10:15: highest liquidity, volatility, opportunity; most intraday profits expected here. Mid-market about 10:30 to 12:30 / 1:00 / 1:30: lower liquidity, fatigue, more selective. End of day 1:30-3:30: volatility can rise again; he rarely trades it, a known blind spot.
- Exact numbers: 9:15-10:15; 10:30 to 12:30/1:00/1:30 (end unspecified); 1:30-3:30
- Intended market state: session
- Mechanism: Liquidity and volatility by window.
- Codability: intraday. Proxy: Time-of-day gate.
- Doc delta note: Mid-market end time is inconsistent in the source (12:30, 1:00 or 1:30).

### UM-101 Intraday universe filter: ADR above about 3%
- Type: market | Section: 98 | Lines: L2212-2232 | Doc delta: NEW
- Rule: Avoid low ADR, low-thrust and illiquid stocks. Working preference ADR above about 3%; avoid names around 2-2.5% ADR for this style. ADR is a current-volatility filter, not a substitute for thrust history.
- Exact numbers: ADR > ~3%; avoid ~2-2.5%
- Intended market state: intraday
- Mechanism: Enough range to pay costs.
- Codability: EOD. Proxy: ADR window (unspecified).

### UM-102 Intraday liquidity: 1-minute value about Rs 0.5 crore
- Type: time | Section: 99 | Lines: L2234-2251 | Doc delta: NEW
- Rule: Practical 1-minute volume value threshold about Rs 0.5 crore. Below it: reduce size or avoid. Opening is an exception because liquidity can temporarily expand. Verify the definition before coding.
- Exact numbers: Rs 0.5 crore (1-minute volume value)
- Intended market state: intraday
- Mechanism: Executable size.
- Codability: intraday. Proxy: 1-min traded value.

### UM-103 Three opening setup families
- Type: setup | Section: 100 | Lines: L2253-2263 | Doc delta: NEW
- Rule: Three preferred opening families: VWAP pullback; below-VWAP test and reclaim; 10/20 EMA small base or 2T-3T VCP. Less emphasis on ordinary ORB, though EP plus ORB can be valid.
- Exact numbers: 2T-3T
- Intended market state: opening
- Mechanism: Opening liquidity families.
- Codability: intraday. Proxy: Pattern detectors.

### UM-104 VWAP pullback
- Type: setup | Section: 101 | Lines: L2265-2285 | Doc delta: NEW
- Rule: Strong opening, controlled pullback, VWAP defended, demand resumes. Best version has all four.
- Exact numbers: none
- Intended market state: opening
- Mechanism: Average-cost defence.
- Codability: intraday. Proxy: Pullback to VWAP and reclaim.

### UM-105 Below-VWAP reclaim is weaker
- Type: entry | Section: 102 | Lines: L2287-2300 | Doc delta: NEW
- Rule: This is weaker than a clean above-VWAP base and requires stronger confirmation.
- Exact numbers: none
- Intended market state: opening
- Mechanism: Lower quality reclaim.
- Codability: intraday. Proxy: Stronger confirmation rule (unspecified).

### UM-106 Spot Burst requirements
- Type: setup | Section: 103 | Lines: L2302-2331 | Doc delta: NEW
- Rule: Requirements: (1) an initial up-leg must already exist; (2) stock forms a tight base; (3) preferred base above VWAP; (4) breakout resumes the move. Without the first leg he does not consider it the same setup.
- Exact numbers: four requirements
- Intended market state: intraday
- Mechanism: Continuation of an existing thrust.
- Codability: intraday. Proxy: First-leg test; VWAP position; base tightness.

### UM-107 Spot-base quality ranking
- Type: setup | Section: 104 | Lines: L2333-2357 | Doc delta: NEW
- Rule: Highest: up-base above VWAP. Lower: price dips below VWAP and reclaims (needs stronger volume confirmation). Avoid: down-base below VWAP, not a proper Spot Burst.
- Exact numbers: three tiers
- Intended market state: intraday
- Mechanism: Base location vs VWAP.
- Codability: intraday. Proxy: Base vs VWAP tag.

### UM-108 Opening anticipation ok; mid-market needs confirmation
- Type: entry | Section: 105 | Lines: L2359-2381 | Doc delta: NEW
- Rule: Opening: anticipation can work. Mid-market: anticipation is less reliable; wait for a volume-confirmation candle. Stop can then sit below the confirmation candle low or the last swing low. Time of day changes execution rules.
- Exact numbers: none
- Intended market state: opening vs mid-market
- Mechanism: Liquidity and confirmation by time.
- Codability: intraday. Proxy: Time-of-day rule; confirmation-candle definition.

### UM-109 VWAP respect as market filter
- Type: market | Section: 106 | Lines: L2383-2397 | Doc delta: NEW
- Rule: Watch whether multiple leaders touch VWAP, defend it and bounce. If many candidates break VWAP in the first minutes he reads the environment as weak and may sit out.
- Exact numbers: 'many' unspecified
- Intended market state: opening
- Mechanism: Real-time tape proxy.
- Codability: intraday. Proxy: Share of leaders defending VWAP in first minutes.

### UM-110 Intraday 4.5R gate
- Type: market | Section: 107 | Lines: L2399-2418 | Doc delta: NEW
- Rule: For ordinary mid-market intraday setups: 4.5R below about 400 is often not worth trading. He is much more active when 4.5R is 800-900 or more, because expansion and follow-through are stronger. Opening trades may occur before the breadth reading becomes useful.
- Exact numbers: <~400 avoid; 800-900+ active
- Intended market state: mid-market
- Mechanism: Follow-through needs burst breadth.
- Codability: intraday. Proxy: 4.5R intraday reading.

### UM-111 Limit orders only; tranches in thin liquidity
- Type: entry | Section: 108 | Lines: L2420-2440 | Doc delta: NEW
- Rule: He uses limit orders, not market orders, because of slippage. When liquidity is thin he uses tranche 1, 2, 3 instead of one aggressive order. Limit orders create missed fills; he accepts that as the cost.
- Exact numbers: three tranches
- Intended market state: all
- Mechanism: Slippage control at cost of missed fills.
- Codability: intraday. Proxy: Order type rule.

### UM-112 Intraday sizing guidelines (personal)
- Type: sizing | Section: 109 | Lines: L2442-2457 | Doc delta: NEW
- Rule: Personal guidelines: 25-30% position size in a liquid stock; maximum about 3 simultaneous positions, occasionally 4 if prior positions are protected; daily maximum risk about 1-1.5%. Not universal safe defaults.
- Exact numbers: 25-30%; ~3 (4 if protected); daily risk 1-1.5%
- Intended market state: intraday
- Mechanism: Position and daily risk caps.
- Codability: intraday. Proxy: Caps as constants.

### UM-113 Stop trading after two consecutive stop-outs
- Type: process | Section: 110, 132 | Lines: L2459-2482 | Doc delta: NEW
- Rule: After 2 consecutive stop-outs, stop or materially reduce trading. He acknowledges violating this and taking a third stop in a fast sequence. Preserve the gap between stated rule and real execution; encode the rule mechanically if the goal is preventing emotional override.
- Exact numbers: 2 consecutive stop-outs
- Intended market state: losing sequence
- Mechanism: Circuit breaker against tilt.
- Codability: intraday. Proxy: Consecutive stop counter.

### UM-114 Intraday trailing references
- Type: exit | Section: 111 | Lines: L2484-2506 | Doc delta: NEW
- Rule: Trail references: 50 EMA, VWAP, 10 EMA, 20 EMA. Want more room: VWAP. Want less room: 50 EMA. Weak breadth or poor 4.5R: sometimes tighten toward 10/20 EMA.
- Exact numbers: VWAP (more room); 50 EMA (less room); 10/20 EMA (tighten)
- Intended market state: intraday
- Mechanism: Room matched to conditions.
- Codability: intraday. Proxy: Trail selector.

### UM-115 Parabolic move near 20% upper circuit: take profit near 18-19%
- Type: exit | Section: 112 | Lines: L2508-2525 | Doc delta: CONFIRM
- Rule: If an intraday stock makes a parabolic move toward the 20% upper-circuit band, he discusses taking profits around 18-19% rather than risking the whole move for the last 1-2%. For structurally strong upper-circuit candidates the 50 EMA may be a trail, because they can pause and break out again.
- Exact numbers: 18-19%; 20% circuit; 50 EMA trail
- Intended market state: parabolic
- Mechanism: Circuit cap on upside.
- Codability: intraday. Proxy: Price vs circuit band.
- Doc delta note: Doc Tier 2 names upper-circuit momentum candidates; the 18-19% and 50 EMA rules are not in the doc.

### UM-116 Swing trail: 20 EMA close break
- Type: exit | Section: 113 | Lines: L2529-2542 | Doc delta: CONFIRM
- Rule: A common swing structure: a 20 EMA close break is the exit or trail trigger, especially for linear stocks. A stock that repeatedly respects the 20 EMA can be held through a large move.
- Exact numbers: 20 EMA close
- Intended market state: swing, linear stock
- Mechanism: Trend average defines hold.
- Codability: EOD. Proxy: Close vs 20 EMA.
- Doc delta note: Doc says trail on closing moving-average violations; manual specifies 20 EMA close.

### UM-117 Sell into strength and trail the runner
- Type: exit | Section: 114 | Lines: L2544-2560 | Doc delta: REFINE
- Rule: Partial sell into strength; retain a trailing runner (10 or 20 EMA trail). The exact partial percentage varies by trade and is not one universal rule.
- Exact numbers: partial % varies (unspecified)
- Intended market state: extended
- Mechanism: Lock partial, keep runner.
- Codability: EOD. Proxy: Partial % parameter (unspecified).
- Doc delta note: Doc says quantified selling into strength; manual says partial % is not universal.

### UM-118 IPO management example: +15-20% sell half
- Type: exit | Section: 115 | Lines: L2562-2581 | Doc delta: CONTRADICT
- Rule: Example framework: +15-20% consider selling half; remainder trails the 10 or 20 EMA. His own trailing can be looser when price action is strong and the market supportive. Treat 15-20% as an example, not the definition of an IPO exit.
- Exact numbers: +15-20% (example); half; 10 or 20 EMA
- Intended market state: IPO runner
- Mechanism: Lock gain, trail runner.
- Codability: EOD. Proxy: Gain % from entry.
- Doc delta note: Doc Tier 2 says rapid partials via quantified ADR multiples above the 5/10/21 EMA. Manual uses a percent-gain example and 10/20 EMA; no ADR multiples and no 5 or 21 EMA.

### UM-119 Objective changes the trail (intraday vs swing)
- Type: exit | Section: 116 | Lines: L2583-2600 | Doc delta: NEW
- Rule: Intraday: faster and tighter; 1-minute or 3-minute structure; VWAP or 50 EMA. Swing: 20 EMA, larger structure, more room. The same stock can be traded differently by intended duration.
- Exact numbers: 1-min / 3-min; VWAP / 50 EMA; 20 EMA
- Intended market state: by duration
- Mechanism: Duration sets trail.
- Codability: intraday. Proxy: Duration tag.

### UM-120 Account risk = position size x stop %
- Type: sizing | Section: 117 | Lines: L2604-2624 | Doc delta: NEW
- Rule: Account risk = position size x stop percent. Smaller stop allows larger position; larger stop forces smaller position. Hence the effort to find low-timeframe tight triggers.
- Exact numbers: identity
- Intended market state: all
- Mechanism: Size equals risk over stop.
- Codability: EOD. Proxy: Formula.

### UM-121 Large position size is the point of better selection
- Type: sizing | Section: 118 | Lines: L2626-2646 | Doc delta: NEW
- Rule: He wants portfolio impact. Ideal stock combines high demand, high thrust, linearity, clean timing and a nearby stop, so he can build meaningful size without arbitrarily raising account risk.
- Exact numbers: none
- Intended market state: all
- Mechanism: Selection quality buys size.
- Codability: EOD. Proxy: Composite of five properties.

### UM-122 Practical size cap: liquidity, concentration, execution
- Type: sizing | Section: 119 | Lines: L2648-2661 | Doc delta: NEW
- Rule: Even if the maths allows 50-60% position in a slow stock with a tiny stop, capital concentration, liquidity, execution and slippage can make that unrealistic. This is another reason he prefers high-thrust names.
- Exact numbers: 50-60% (maths example)
- Intended market state: all
- Mechanism: Market-impact cap.
- Codability: EOD. Proxy: Liquidity-based cap.

### UM-123 Risk ceiling before conviction
- Type: sizing | Section: 120 | Lines: L2663-2686 | Doc delta: NEW
- Rule: Sizing respects: stop distance; portfolio drawdown boundary; maximum daily risk; number of concurrent positions; liquidity. Great setup moves size toward the upper end inside predefined limits. Not unlimited size.
- Exact numbers: five constraints
- Intended market state: all
- Mechanism: Limits precede conviction.
- Codability: EOD. Proxy: Limit checks.

### UM-124 Swing candidate decision tree
- Type: process | Section: 121 | Lines: L2690-2762 | Doc delta: NEW
- Rule: Market red: only IPO, EP or exceptional RS, else PASS. Market green: area of interest (good up base; acceptable repaired down base; bad overhead supply = PASS), then base strength, stock nature (linear, thrust, clean, pivot cutter), setup ready (pattern, pivot, volume dry, tightness), X-factor, entry geometry (no = WAIT or PASS), size from stop and portfolio risk, trade.
- Exact numbers: none
- Intended market state: swing
- Mechanism: Ordered filter.
- Codability: EOD. Proxy: Decision tree code.

### UM-125 Intraday decision tree
- Type: process | Section: 122 | Lines: L2764-2809 | Doc delta: NEW
- Rule: Liquid and high-thrust stock; window (opening: anticipation can work; mid-market: more confirmation; EOD: rarely traded). First leg up present, or not a preferred Spot Burst. Base above VWAP = priority; reclaim = secondary; below = avoid. 4.5R and tape supportive. Limit order and structural stop. Trail or exit.
- Exact numbers: windows; VWAP tiers
- Intended market state: intraday
- Mechanism: Ordered intraday filter.
- Codability: intraday. Proxy: Decision tree code.

### UM-126 Scorecards are checklists, not weighted scores
- Type: process | Section: 123-126 | Lines: L2813-2893 | Doc delta: NEW
- Rule: Base strength (area of interest, RS, volume); stock nature (linearity, thrust, pivot behaviour, cleanliness); readiness (pattern, pivot, supply, tightness); X-factor (sector, multi-breakout, IPO, EP, gap, RS, HVQ/HVY/HVE). Items are tick-boxes; no weights or numeric scores given.
- Exact numbers: none
- Intended market state: all
- Mechanism: Checklist discipline.
- Codability: discretionary. Proxy: Tick-box fields.

### UM-127 Quantitative scores need documented formulas
- Type: process | Section: 139, 141, App C | Lines: L3129-3159 | Doc delta: NEW
- Rule: All quantitative scores require documented formulas. Do not fabricate them in the UI. Proposed engineering scores (linearity score, thrust score, pivot-cut count, sector composite, setup readiness score) are not source formulas and must be validated before being called Umang's formula.
- Exact numbers: none
- Intended market state: all
- Mechanism: Provenance of scores.
- Codability: discretionary. Proxy: Formula registry.

### UM-128 Objective: portfolio impact per unit of risk, time and attention
- Type: process | Section: 127 | Lines: L2895-2912 | Doc delta: NEW
- Rule: The system accepts stop-outs, missed fills, imperfect patterns and failed anticipations. It maximises portfolio impact per unit of risk, time and attention, not win rate.
- Exact numbers: none
- Intended market state: all
- Mechanism: Impact-based objective.
- Codability: discretionary. Proxy: Impact metric.

### UM-129 Latent factor: urgency
- Type: context | Section: 128 | Lines: L2914-2940 | Doc delta: NEW
- Rule: High thrust, linear trend, few pivot cuts, strong sector, high RS, high 4.5R and early EP or IPO all point to one idea: demand does not want to wait. That urgency makes large size and fast follow-through possible.
- Exact numbers: none
- Intended market state: urgent demand
- Mechanism: Demand urgency drives follow-through.
- Codability: discretionary. Proxy: Composite urgency flags.

### UM-130 Perfect visuals can underperform
- Type: setup | Section: 129 | Lines: L2942-2968 | Doc delta: NEW
- Rule: A textbook chart may have taken too long to become textbook, with too many false starts and too little urgency. A slightly imperfect visual with strong demand and immediate follow-through can be better.
- Exact numbers: none
- Intended market state: all
- Mechanism: Urgency beats visual purity.
- Codability: discretionary. Proxy: Urgency tests.

### UM-131 MBI objective data; thresholds are personal
- Type: breadth-model | Section: 130 | Lines: L2972-2982 | Doc delta: REFINE
- Rule: Data are objective; thresholds are not universal. Derived against Umang's historical results. Another strategy may need different thresholds.
- Exact numbers: none
- Intended market state: all
- Mechanism: Calibration is strategy-specific.
- Codability: EOD. Proxy: Re-calibrate per system.
- Doc delta note: Doc presents MBI-EM as quantified gating without this caveat.

### UM-132 Volume importance changes by setup
- Type: setup | Section: 133 | Lines: L3008-3031 | Doc delta: NEW
- Rule: Long mature weekly bases: volume structure is important. Fresh IPOs: pattern and candle behaviour often dominate; volume gets less weight. Intraday mid-market: a volume-confirmation candle can be required. There is no universal volume rule.
- Exact numbers: none
- Intended market state: by setup
- Mechanism: Volume weight depends on setup maturity.
- Codability: EOD. Proxy: Setup-type-specific volume rule.

### UM-133 ADR and thrust differ
- Type: setup | Section: 134 | Lines: L3033-3050 | Doc delta: NEW
- Rule: Intraday filter: prefer ADR above about 3%. Swing selection: historical thrust can remain high even when base compression lowers ADR. Both teachings coexist.
- Exact numbers: ADR > ~3% (intraday)
- Intended market state: by horizon
- Mechanism: Current volatility vs history.
- Codability: EOD. Proxy: ADR and thrust metrics.

### UM-134 Tightness has an optimum (later view)
- Type: setup | Section: 135 | Lines: L3052-3065 | Doc delta: REFINE
- Rule: Later view: too loose is bad; tight is good; extremely tight for too long may be worse than expected. A departure from simplistic VCP scoring. Observational; test before turning into a rejection rule.
- Exact numbers: none
- Intended market state: base
- Mechanism: Optimum, not monotonic.
- Codability: EOD. Proxy: Range-percentile bins (see research test).
- Doc delta note: Adds 'extremely tight for too long' to the earlier section 36 view.

### UM-135 IPO / EP X-factor decays after a major run
- Type: context | Section: 136 | Lines: L3067-3083 | Doc delta: NEW
- Rule: Fresh event: high relevance. After a major run: evaluate as an ordinary stock. Prevents permanent narrative bias.
- Exact numbers: none
- Intended market state: post-run
- Mechanism: Narrative bias control.
- Codability: EOD. Proxy: Run since event.

### UM-136 MBI is a risk regime, not a ban on longs
- Type: breadth-model | Section: 137 | Lines: L3085-3106 | Doc delta: CONTRADICT
- Rule: Broad red MBI: ordinary swing setups get lower priority. But IPO, EP, high RS and special-sector names can still work. MBI is a risk regime, not a ban on every long trade.
- Exact numbers: none
- Intended market state: red
- Mechanism: Regime lowers priority, not permission.
- Codability: EOD. Proxy: Priority tiers by setup type.
- Doc delta note: Doc says MBI-EM mandates cash or contrarian reversal plays in weak regimes. Manual says it is not a ban.

### UM-137 Explanation over opaque score
- Type: process | Section: 145, 148 | Lines: L3285-3303 | Doc delta: NEW
- Rule: X-factors are shown explicitly, not collapsed into one opaque AI score. The user should understand why a setup is prioritised.
- Exact numbers: none
- Intended market state: all
- Mechanism: Transparent ranking.
- Codability: discretionary. Proxy: Explanation list.

### UM-138 Spot Burst detector steps (proposed)
- Type: setup | Section: 146 | Lines: L3305-3325 | Doc delta: NEW
- Rule: Steps: initial upward impulse; price above VWAP; short consolidation; range contracts; minimum liquidity met; thrust-history filter met; 4.5R valid for the time window; trigger = consolidation high; stop = confirmation bar or swing low. Do not call every base above VWAP a Spot Burst.
- Exact numbers: liquidity and thrust-filter thresholds unspecified
- Intended market state: intraday
- Mechanism: Ordered detector.
- Codability: intraday. Proxy: Detector code; thresholds needed.

### UM-139 Research test: up-base vs down-base
- Type: process | Section: 149 | Lines: L3379-3403 | Doc delta: NEW
- Rule: Test up-base vs down-base, conditioned on depth from high, old base duration, current base duration and decline volume. Outcomes: breakout success, 5D and 10D MFE, MAE, time to follow-through.
- Exact numbers: 5D and 10D horizons
- Intended market state: research
- Mechanism: Conditional test.
- Codability: EOD. Proxy: Study design.

### UM-140 Research test: linearity metrics
- Type: process | Section: 150 | Lines: L3405-3422 | Doc delta: NEW
- Rule: Candidate metrics: percent of closes above 20 EMA; max excursion below 20 EMA; trend return before first 20 EMA break; number of re-entry events. Question: are historically linear stocks easier to ride?
- Exact numbers: 20 EMA
- Intended market state: research
- Mechanism: Operationalise linearity.
- Codability: EOD. Proxy: Metric definitions.

### UM-141 Research test: thrust metrics beyond ADR
- Type: process | Section: 151 | Lines: L3424-3440 | Doc delta: NEW
- Rule: Do not use ADR alone. Candidates: largest 1D gain over 1Y; count of over-8% days; count of over-10% days; top-5 positive range percentile; event-day thrust. Test incremental value over ADR.
- Exact numbers: 8%; 10%
- Intended market state: research
- Mechanism: Thrust beyond current volatility.
- Codability: EOD. Proxy: Metric definitions.

### UM-142 Research test: pivot cutter count
- Type: process | Section: 152 | Lines: L3442-3461 | Doc delta: NEW
- Rule: Count failed breaks within plus or minus X% of the base pivot before a successful expansion. Hypothesis: more pivot cuts give lower expectancy and higher time cost. X unspecified.
- Exact numbers: X unspecified
- Intended market state: research
- Mechanism: Cost of false starts.
- Codability: EOD. Proxy: Failed-break count.

### UM-143 Research test: too-tight hypothesis (inverted U)
- Type: process | Section: 153 | Lines: L3463-3485 | Doc delta: NEW
- Rule: Bins: loose; moderate contraction; strong contraction; extreme contraction. Compare expectancy, trigger probability, time to breakout and failed-break rate. Umang's claim predicts an inverted-U relationship. Test before accepting.
- Exact numbers: four bins (edges unspecified)
- Intended market state: research
- Mechanism: Tests the tightness optimum.
- Codability: EOD. Proxy: Contraction bins.

### UM-144 Research test: sector X-factor
- Type: process | Section: 154 | Lines: L3487-3499 | Doc delta: NEW
- Rule: Compare stock setup alone vs stock plus strong sector. Sector strength must be point-in-time and breadth-based.
- Exact numbers: none
- Intended market state: research
- Mechanism: Isolates sector contribution.
- Codability: EOD. Proxy: Point-in-time sector breadth.

### UM-145 Research test: MBI validation dimensions
- Type: process | Section: 155 | Lines: L3501-3524 | Doc delta: NEW
- Rule: Because MBI thresholds were calibrated to his system, test them independently across MBI state x setup family x regime x market-cap bucket x entry style. Measure expectancy, win rate, MAE, MFE, follow-through and stop frequency.
- Exact numbers: none
- Intended market state: research
- Mechanism: Out-of-calibration test.
- Codability: EOD. Proxy: Stratified backtest.

### UM-146 Research test: 4.5R monotonicity by bins
- Type: process | Section: 156 | Lines: L3526-3548 | Doc delta: NEW
- Rule: Test whether outcome improves monotonically across 4.5R bins: under 50; 50-200; 200-400; 400-800; 800 or more. Run separately for intraday opening, intraday mid-market, swing, IPO and EP; he says 4.5R matters differently by window and setup.
- Exact numbers: <50; 50-200; 200-400; 400-800; 800+
- Intended market state: research
- Mechanism: Tests burst thresholds.
- Codability: EOD. Proxy: Bin test per setup.

### UM-147 End-of-day checklist
- Type: process | Section: 166 | Lines: L3710-3728 | Doc delta: NEW
- Rule: Read MBI state and 4.5R; check Warning Day; sectors near highs; count valid sector setups; count breakouts and follow-through; scan high RS; identify fresh IPO, EP or gaps; classify area of interest; review stock nature; check readiness; mark trigger and stop; calculate size.
- Exact numbers: none
- Intended market state: EOD
- Mechanism: Daily routine.
- Codability: EOD. Proxy: Checklist.

### UM-148 Before-entry checklist
- Type: process | Section: 167 | Lines: L3730-3749 | Doc delta: NEW
- Rule: Market suits setup family? Up base or justified exception? RS good? Volume constructive? Historically linear? Thrust? Pivot cutter? Clean? Pivot high enough? Right-side supply dried? Tightness sufficient but not excessive? X-factor? Logical small stop? Final size liquid and within portfolio risk?
- Exact numbers: 14 items
- Intended market state: pre-entry
- Mechanism: Gate before execution.
- Codability: discretionary. Proxy: Checklist.

### UM-149 Intraday opening checklist
- Type: process | Section: 168 | Lines: L3751-3768 | Doc delta: NEW
- Rule: High-thrust stock; ADR sufficient; liquidity sufficient; sector or theme active; strong opening; first leg present; above VWAP; tight base; anticipation or confirmation chosen; limit order prepared; stop defined; daily loss count within rule.
- Exact numbers: 12 items
- Intended market state: opening
- Mechanism: Gate before opening trades.
- Codability: intraday. Proxy: Checklist.

### UM-150 Post-trade review
- Type: process | Section: 169 | Lines: L3770-3801 | Doc delta: NEW
- Rule: Review market (MBI, 4.5R supportive?), base (area of interest), stock (nature), setup (ready?), X-factor (genuine?), entry (anticipation justified?), risk (size appropriate?), management (intended trail followed?), process (variance or mistake?).
- Exact numbers: eight areas
- Intended market state: post-trade
- Mechanism: Attribution by layer.
- Codability: EOD. Proxy: Journal fields.

### UM-151 Edge is urgent demand entered with efficient risk
- Type: process | Section: Closing | Lines: L3914-3938 | Doc delta: NEW
- Rule: The system searches for urgent demand that can be entered with efficient risk: right market, right location, right stock character, right pattern, right catalyst or sector, right entry geometry, so the stock moves quickly, cleanly and far enough for real portfolio impact.
- Exact numbers: six conditions
- Intended market state: all
- Mechanism: Combined conditions.
- Codability: discretionary. Proxy: None.

### UM-152 MBI calculation spec in the 140 example YAML fails its own formula
- Type: breadth-model | Section: 140 | Lines: L3161-3180 | Doc delta: REFINE
- Rule: Example values: ratio20 84 with pct_above_20ema 58 implies R20 = 100 x 58/42 = about 138; ratio50 93 with pct_above_50ema 54 implies R50 = 100 x 54/46 = about 117. Example YAML is not self-consistent with the formulas in sections 70-71; do not use as a test fixture.
- Exact numbers: implied 138 vs stated 84; implied 117 vs stated 93
- Intended market state: example only
- Mechanism: Formula check.
- Codability: EOD. Proxy: Unit test on R20/R50 formulas.
- Doc delta note: Derived check, not a source rule. Flagged so no one uses the example as a fixture.

### UM-153 Sector breadth display and dashboards (proposals)
- Type: process | Section: 141-148 | Lines: L3182-3283 | Doc delta: NEW
- Rule: Engineering display proposals (stock nature panel, area-of-interest fields, sector engine display, MBI dashboard, candidate explanation). Not trading rules, except that the candidate explanation must show reasons, as noted in the explanation rule.
- Exact numbers: none
- Intended market state: all
- Mechanism: Presentation spec.
- Codability: discretionary. Proxy: None.

## MBI-EM codable spec (extracted in full)

- Name in source: Market Breadth Indicator (MBI). Expansion 'Exposure Model' is not in the manual.
- Inputs (universe percentages): % stocks at 52-week high; % stocks at 52-week low; % stocks up 4.5% or more; % stocks down 4.5% or more; % stocks above and below 10 EMA; % above and below 20 EMA; % above and below 50 EMA; % above and below 200 EMA
- R20: formula 100 x pct_above_20EMA / pct_below_20EMA; colour green >75; white 50-75; red <50; derived_equivalent R20 75 = 42.9% above; R20 50 = 33.3% above
- R50: formula 100 x pct_above_50EMA / pct_below_50EMA; colour green >~85; white 60-85; red <60; derived_equivalent R50 85 = 46.0% above; R50 60 = 37.5% above
- 4.5R: formula 100 x pct_up_4.5 / pct_down_4.5; colour red <50; white 50-200; green 200-400; orange >400; intraday_gate below ~400 avoid ordinary mid-market; 800-900+ active; ~1000 especially strong
- ROC of ratios: formula change in R20 or R50 over lookback (unspecified); threshold > +20 positive; < -20 negative
- MA oversold zones (reversal work only): 10EMA <15 green, <10 orange; 20EMA <20 green, <15 orange; 50EMA <25 green, <20 orange; 200EMA described as same broad thresholds as 50EMA. Used only for oversold reversal work.
- 52-week signal: new lows > new highs = bearish breadth flag; contextual only; threshold not given
- Daily score: six scored components (fields UNSPECIFIED); green or orange = +1, red = -1, white = 0; score >= +3 GREEN; score <= -3 RED; else neutral or carry prior state; initial state unspecified. Candidate pool with defined colour rules: 4.5R, R20, R50, %above 10/20/50/200 EMA.
- Warning Day: at least 3 of the 6 components red while overall MBI not red -> stop initiating, become cautious. Resume before full red only if warning-day high closed above OR 4.5R > 400. If MBI later turns red, wait for next GREEN.
- Exposure levels:
  - GREEN: starter about 10% (personal example); deploy faster if next-day setups work; about 80% within about 1 trading day when strong (personal); full build 2-4 days when strong (personal)
  - RED: ordinary swing setups lower priority; IPO, EP, gap/event, high-RS and special-sector names can still work. Numeric exposure: UNSPECIFIED
  - WARNING_DAY: stop initiating; numeric exposure UNSPECIFIED
  - SITTING_OUT: named option (section 65); no numeric exposure
  - MAX_AGGRESSION: MBI GREEN + 4.5R strong (threshold UNSPECIFIED) + price-action feedback working -> deploy rapidly
  - PORTFOLIO_LIMIT: personal drawdown or risk boundary about 3%; no further risk added beyond it
- Intraday sizing (personal): 25-30% in a liquid stock; max about 3 positions (4 if prior protected); daily max risk about 1-1.5%; stop trading after 2 consecutive stop-outs
- Not codable without: six scored component list; exposure level for RED / WARNING / SITTING_OUT; lookback for ROC of ratios; 'strong' 4.5R threshold for max aggression; initial state of carry rule; definition of 'turn red' and 'warning-day high'

## Recursions and spurts

- Recursions: UNSPECIFIED. Term not in manual. No definition, thresholds or entry rule.
- Spurts: UNSPECIFIED. Term not in manual. No definition, thresholds or entry rule.
- Nearest manual constructs (mapping only, not source definitions): crow bar (section 38): one expansion then 1-3 small candles; hook (section 39): pullback to EMA; fast flag (section 40): EMA catches up to price, about 5-10 days; first inside bar after listing (section 63); mini coil (section 35): larger candle containing smaller candles; Spot Burst first-leg structure (section 103)
- Status: Architecture doc definitions have no manual source. Do not code recursions or spurts from the doc.

## Architecture-doc claims checked against the manual

| Claim | Status | Evidence |
|---|---|---|
| MBI-EM: Market Breadth Indicator Exposure Model | REFINE | Manual names it Market Breadth Indicator (MBI). 'Exposure Model' is not in the manual. |
| MBI-EM maps internal participation across market structures and dictates aggressive vs cash or contrarian plays | REFINE | Manual: aggressive/defensive/sitting-out regime (section 65); contrarian oversold framework (section 87); three price environments (section 79). The 'mandates cash' part conflicts with section 137. |
| Recursions: fractal micro-pullbacks and inside-bar contractions nested in an emerging impulse | NOT_IN_MANUAL | Term absent. Nearest manual constructs are crow bar, hook, fast flag, first inside bar, mini coil (sections 35, 38-41, 63). Mapping only; not a source definition. |
| Spurts: sudden velocity expansions off key MA confluences; enter with a fraction of traditional stop distance | NOT_IN_MANUAL | Term absent. Spot Burst (section 103) is a VWAP-based first-leg structure, not the same construct. |
| EP / PEAD: post-earnings drift with multi-week continuation | PARTIAL | EP defined in section 50 (strong price/volume reaction; gap about 2.5%+ heuristic; hidden EP). PEAD term and multi-week continuation are not in the manual. |
| Triple-layered capital protection: initial structural stop, rapid partials, trailing on closing MA violations | PARTIAL | Parts exist separately: structural stop (sections 62, 95), partial into strength (section 114-115), 20 EMA close trail (section 113). No 'triple-layer' construct. |
| Rapid partial profit-taking via quantified ADR multiples above the 5/10/21 EMA | CONTRADICTED | Manual uses +15-20% gain example (section 115), 10/20 EMA trails (sections 113-115), 18-19% circuit take-profit (section 112). No ADR multiples; no 5 or 21 EMA. |
| Strategy-Constraint Compatibility: retail small accounts suit low-frequency swing; institutional high-frequency models do not | NOT_IN_MANUAL | No discussion of algorithmic or institutional model comparison. |
| Transitional and catalyst-driven regimes; 3-15 day velocity bursts | NOT_IN_MANUAL | No 3-15 day burst window in manual. Catalyst regimes partly covered by section 84. |
| Multi-timeframe IPO structures and upper-circuit momentum candidates | PARTIAL | Multi-timeframe in section 60; upper-circuit management in section 112. Specific parameters not in doc. |
| Larger size in big movers | CONFIRM | Section 118 (portfolio impact via selection quality; size constrained by practicality, section 119). |
| Upgrades to regime.py breadth gating, EP_EVENT, EP_DELAYED, archetypes.py stretch trims | OUT_OF_SCOPE | Codebase claims not checked; this pass reads only the manual. |

## Unspecified in source (do not code)

- Six scored MBI components (section 76)
- Exposure levels for RED, WARNING_DAY and SITTING_OUT (sections 65, 77, 137)
- Strong 4.5R threshold for maximum aggression (section 83)
- Lookback for ROC of breadth ratios (section 72)
- Initial state of MBI carry rule (section 76)
- 'Turn red' definition and warning-day high definition (section 77)
- 200 EMA oversold thresholds (section 69)
- Panic-day percentage (section 89; garbled)
- Gap-down size that makes reversal untradeable (section 91)
- Mid-market window end time (section 97)
- Liquidity value definition (section 99; verify before coding)
- ADR window (section 98)
- Minimum liquidity and thrust-history filter thresholds for Spot Burst (section 146)
- Confirmation-candle definition (section 105)
- Override amount for sector strength (section 48)
- Tranche split for anticipation/confirmation (section 94)
- Failed-break band X for pivot cutter research (section 152)
- Recursions and spurts definitions (absent from manual)

## Cross-teacher conflicts

- [CONTRADICT] Progressive exposure: Sakata open 2, de-risk, add 2 (Sakata section 94) vs Umang deploy faster under green and progressive-only reaches largest size near top (Umang section 81)
- [CONTRADICT] Red or no-money market: Sakata go fishing, no new longs (Sakata section 174) vs Umang IPO, EP, high-RS names still work (Umang section 137)
- [REFINE] Single breadth metric: Sakata never let one breadth metric set state (Sakata section 130) vs Umang MBI as primary timing rule (Umang section 78)
- [REFINE] Anticipation: Sakata anticipation costs certainty (Sakata section 27) vs Umang anticipation favoured under green (Umang sections 92-93)
- [CONFIRM] Late-upswing stop volume (Sakata section 105) vs Umang HVE after mature rally = topping warning (Umang section 18)
- [CONFIRM] Breadth thresholds personal or universe-dependent: Sakata section 126 vs Umang section 130
- [CONFIRM] Stop width: Umang IPO cap about 4% (section 62) vs Sakata TIB 0.5% below IB low (Sakata section 70); different structures, no conflict

## Derived arithmetic checks

- Derived: R20 and R50 equivalents recomputed from ratio formula: 75 -> 42.9%, 50 -> 33.3%, 85 -> 46.0%, 60 -> 37.5%.
- Derived: section 147 dashboard 4.8/0.7 x 100 = 685.7 vs displayed 684 (rounding of one-decimal inputs).
- Derived: section 140 example fails the formula: 100 x 58/42 = 138.1 vs 84 stated; 100 x 54/46 = 117.4 vs 93 stated.
- Derived: section 62 stop targets 1.4%, 1.5%, 2% are source-stated; no arithmetic involved.

## Counts

- Rules: 153
- By type: breadth-model 16, context 27, entry 13, exit 6, market 8, process 29, setup 39, sizing 10, stop 2, time 3
- By doc delta: CONFIRM 6, REFINE 7, CONTRADICT 2, NEW 138
- By codability: EOD 106, discretionary 23, intraday 24
- Doc claims checked: 12
- Anchor errors: 0 (source 3938 lines)

## All REFINE and CONTRADICT items

- UM-050 [REFINE] EP definition: Doc Tier 2 defines EP/PEAD around gap-up earnings with multi-week continuation. Manual defines EP by strong price/volume reaction; gap is one form; no multi-week requirement.
- UM-067 [REFINE] MBI purpose: aggressive, defensive or sitting out: Doc says MBI-EM is an exposure model that maps participation across market structures. Manual never expands MBI as Exposure Model.
- UM-077 [REFINE] 4.5R intraday bands (interview): Section 74 colours 200-400 as green, while this interview rule says below 400 is avoid for intraday. Two gates coexist; manual does not say which governs swing.
- UM-117 [REFINE] Sell into strength and trail the runner: Doc says quantified selling into strength; manual says partial % is not universal.
- UM-118 [CONTRADICT] IPO management example: +15-20% sell half: Doc Tier 2 says rapid partials via quantified ADR multiples above the 5/10/21 EMA. Manual uses a percent-gain example and 10/20 EMA; no ADR multiples and no 5 or 21 EMA.
- UM-131 [REFINE] MBI objective data; thresholds are personal: Doc presents MBI-EM as quantified gating without this caveat.
- UM-134 [REFINE] Tightness has an optimum (later view): Adds 'extremely tight for too long' to the earlier section 36 view.
- UM-136 [CONTRADICT] MBI is a risk regime, not a ban on longs: Doc says MBI-EM mandates cash or contrarian reversal plays in weak regimes. Manual says it is not a ban.
- UM-152 [REFINE] MBI calculation spec in the 140 example YAML fails its own formula: Derived check, not a source rule. Flagged so no one uses the example as a fixture.

## Field-manual pass (2026-11-01)

Source: src/umang_stocksgeeks_definitive_field_manual.md (2,930 lines, read in full) and its docx (66 media, all embedded). Every figure viewed: 1-30, 37-46 and 66 as contact sheets; 31-36 and 47-65 individually. Counts after pass: 156 rules.

### New rules

### UM-154 Sector state LEADING from five counts (figure example; cut-point unspecified)
- Type: context | Section: XXII-144 sector strength engine; figure img059_image59.png | Lines: FM L2369-2375 | Doc delta: NEW
- Rule: Sector panel inputs: share of the sector near its 52-week high, valid setups, breakouts, follow-through count, exceptional-volume events. Figure example for sector DEFENCE: 78% near highs, 9 valid setups, 6 breakouts, 5 follow-through, 4 exceptional-volume events, sector state LEADING. The source gives no numeric cut-point for LEADING and does not define the follow-through count.
- Exact numbers: 78% near highs; 9 setups; 6 breakouts; 5 follow-through; 4 exceptional volume; LEADING cut-point UNSPECIFIED
- Intended market state: Sector-level strong-sector regime; not a market-wide state.
- Mechanism: Sector evidence counts only when the counts are high relative to sector size (denominator, VIII-46).
- Codability: EOD Proxy: Per sector: fraction of constituents within 15% or 20% of 52-week high (the source does not say which; record the choice), count of valid setups, breakouts, follow-through and HVQ/HVY/HVE events. The LEADING cut-point must be validated, not chosen.
- Source: Field manual md XXII-144 (FM L2369-2375); figure img059_image59.png (sector panel). Text basis VIII-45/46 (FM L907-929).
- Doc delta note: Architecture doc Tier 2 has no sector-state label; NEW.

### UM-155 Stock-nature character label from a metric panel (FAST LINEAR CLEAN example; cut-points unspecified)
- Type: context | Section: XXII-141 stock-nature analytics; figure img057_image57.png | Lines: FM L2347-2353 | Doc delta: NEW
- Rule: Stock-nature panel holds a linearity score, a 20EMA respect grade, largest one-day thrust %, count of thrust events in 90 days, pivot cuts since the last base, failed breakout count, and median breakout delay. Figure example: Linearity 91; 20EMA respect Strong; largest 1D thrust +14.2%; 90D thrust events 4; pivot cuts 0; failed breakouts 1; median breakout delay 1D; character label FAST - LINEAR - CLEAN. The figure gives no cut-points for the label, the grades, or the 0-100 linearity score.
- Exact numbers: Linearity 91; largest 1D +14.2%; 90D thrust events 4; pivot cuts 0; failed breakouts 1; median delay 1D; label and grade cut-points UNSPECIFIED
- Intended market state: Stock-level; applies to a single name.
- Mechanism: The label summarises four stock-nature sub-tests (linearity, thrust, pivot behaviour, cleanliness) for quick reading.
- Codability: EOD Proxy: Linearity: percent of closes above 20EMA and maximum excursion below it (XXIII-150 candidate metrics). Thrust: largest 1D gain and counts of days above 8% and 10% (XXIII-151). Pivot cuts and failed breakouts from base history. Label cut-points to be validated.
- Source: Field manual md XXII-141 (FM L2347-2353; display proposal, md L2351-2353 says not source formulas); XXIII-150/151 (FM L2453-2473); figure img057_image57.png.
- Doc delta note: Architecture doc Tier 2 names linearity and thrust as concepts only; no label; NEW.

### UM-156 Six scored MBI components are not identified in any source (unresolved)
- Type: breadth-model | Section: XI-76 daily MBI score; Appendix B item 1; figures img056_image56.png and img060_image60.png | Lines: FM L1377-1389 | Doc delta: REFINE
- Rule: Daily MBI score: six colour-scored columns; green or orange = +1, red = -1, white = 0; total >= +3 GREEN, <= -3 RED, otherwise neutral or carry prior state. The six column names are absent from the manual text (FM L1377-1389; L2855), from all 66 figures, and from the docx media. Figure img056_image56.png lists 11 keys (state, warning_day, ratio20, ratio50 and their changes, burst_4_5r, pct_above_10/20/50/200 EMA). Figure img060_image60.png lists 7 items (MBI, 4.5R, 20 Ratio, 50 Ratio, Warning Day, +4.5% participation, -4.5% participation). Neither is labelled as the scored six. Seven colour-zoned candidates exist (R20, R50, 4.5R and the four MA oversold zones), so the scored six are a subset of seven; which one is excluded is not stated (Derived).
- Exact numbers: six components; +1 / -1 / 0; GREEN at +3; RED at -3; six names UNSPECIFIED
- Intended market state: All market states.
- Mechanism: Tally of colour votes across the six columns, then threshold.
- Codability: Not codable without inference. Proxy: None. The seven-candidate set is an Assumption: validate against the original indicator before use (Appendix B item 1).
- Source: Field manual md XI-76 (FM L1377-1389); Appendix B item 1 (FM L2855); XXII-140 (FM L2343-2345); figures img056_image56.png, img060_image60.png.
- Doc delta note: Architecture doc Tier 2 presents MBI-EM as a quantified exposure model; the six-field definition it would need is absent from the source. REFINE.

### Field-manual refinements (existing rules; no renumbering)

- UM-033: field_manual_refinement (img051_image51.png, readiness checklist): PIVOT block reads high pivot preferred; mid pivot acceptable; low pivot rejected. Confirms the upper-half preference and makes mid pivots explicitly acceptable.
- UM-075: field_manual_refinement (img060_image60.png dashboard): 4.5R 684 is shown labelled STRONG; 684 is inside the >400 band (XI-74). Derived: 4.8 / 0.7 x 100 = 685.7 vs 684 shown (one-decimal rounding of inputs).
- UM-077: field_manual_refinement (img031_image31.png): intraday values below ~400 read as avoid ordinary mid-market intraday trades; 800-900+ reads as powerful environment. Matches XV-107; no new threshold.
- UM-083: field_manual_refinement (img033_image33.png): EOD green -> starter position -> next-day setups work? no -> slow down; yes -> deploy faster. The figure makes the no branch explicit.
- UM-086: field_manual_refinement (img034_image34.png): MBI GREEN + 4.5R HIGH + PA WORKING -> AGGRESSIVE. 4.5R HIGH has no numeric value in the figure; img060 labels 684 as STRONG (see UM-075).
- UM-114: field_manual_refinement (img042_image42.png): want more room -> VWAP; want less room -> 50 EMA; weak breadth or poor 4.5R -> sometimes tighten toward 10/20 EMA. Confirms the mapping exactly.
- UM-118: field_manual_refinement (img044_image44.png): wording is +15-20% -> consider selling half; remainder trails 10 or 20 EMA. Consider is the source word; the half-sale is an example, not a mandatory step.
- UM-134: field_manual_refinement (img053_image53.png): too loose -> bad; tight -> good; extremely tight for too long -> may be worse than expected. Confirms UM-134.
- UM-152: field_manual_refinement (img056_image56.png): the figure is the same YAML example. Stated ratio20 84 and ratio50 93 do not match pct_above_20ema 58 and pct_above_50ema 54 (Derived: 138.1 and 117.4). Confirms the inconsistency; do not use as a formula fixture.

### Worked examples (test fixtures; this manual has no dated named trade)

| ID | Source | Symbol | Date | Pattern / state | Entry | Stop | Outcome / check |
|---|---|---|---|---|---|---|---|
| WE-U01 | img031_image31.png | none | none | 4.5R intraday gate: below ~400 avoid ordinary mid-market; 800-900+ powerful | none | none | Parameter fixture only. |
| WE-U02 | img060_image60.png | none | none | MBI dashboard: MBI GREEN, 4.5R 684 STRONG, 20 Ratio 81 GREEN, 50 Ratio 91 GREEN, Warning Day NO, +4.5% stocks 4.8%, -4.5% stocks 0.7% | none | none | OPERATING MODE AGGRESSIVE. Derived: 81 -> 44.75% of stocks above 20EMA; 91 -> 47.64% above 50EMA; 4.8/0.7 x 100 = 685.7 vs 684 shown. |
| WE-U03 | img056_image56.png | none | none | MBI YAML: state green, warning_day false, ratio20 84, ratio50 93, ratio20_change +24, ratio50_change +18, burst_4_5r 640, pct above 10/20/50/200 EMA 61/58/54/67 | none | none | Internally inconsistent (Derived: pct 58 -> R20 138.1; pct 54 -> R50 117.4). ROC: +24 passes the +20 positive test; +18 does not. |
| WE-U04 | img055_image55.png | ABC (placeholder) | none | Candidate record: up_base, 3t_vcp, pivot high, right-side dry, linearity high, thrust high, pivot cutting low, cleanliness high, sector_strength + hvy, entry anticipation; rs_market 92, rs_peer 88, burst_ratio_4_5r 612 | none | technical_stop_pct 1.9 | Schema example only; no trade outcome. |
| WE-U05 | img057_image57.png | none | none | Stock-nature panel: linearity 91, 20EMA respect Strong, largest 1D +14.2%, 90D thrust events 4, pivot cuts 0, failed breakouts 1, median breakout delay 1D | none | none | Character label FAST - LINEAR - CLEAN. |
| WE-U06 | img059_image59.png | sector DEFENCE | none | Sector panel: 78% near highs, 9 valid setups, 6 breakouts, 5 follow-through, 4 exceptional volume | none | none | Sector state LEADING. |
| WE-U07 | img061_image61.png | none | none | Candidate ranking list: up-base above prior weekly consolidation; RS improved during decline; 7 simultaneous sector setups; HVY accumulation bar in base; multiple 10%+ days; linear prior move on 20EMA; final 3T VCP; high pivot; right-side volume dry-up; MBI green, 4.5R 640 | none | none | Composite explanation example. No outcome stated. |
| WE-U08 | FM XXI-132 (text) and XV-110 | none | day not stated | Three stops taken in the same stock in one intraday report, despite a two-stop rule | not stated | not stated | Execution-drift fixture for the stop-after-two rule. Amounts and symbol not given. |
| WE-U09 | FM XII-80 (text) | none | none | Personal MBI-green deployment: starter ~10%, ~80% deployed within ~1 trading day when setups and feedback work; full build 2-4 days when strong | starter ~10% | none | Personal example, not a generic rule; no symbol. |
| WE-U10 | img044_image44.png / FM XVI-115 (text) | none | none | IPO management example: +15-20% gain | not stated | remainder trails 10 or 20 EMA | Example framework only; the manual says it is not the definition of an IPO exit. |

### Recursions and spurts (complete codable definitions)

Recursions and spurts: ABSENT from the field manual. Searched: (1) md text, all 2,930 lines (no hit for recurs or spurt); (2) docx paragraph text, 1,754 paragraphs including text boxes (no hit); (3) all 66 figures viewed (contact sheets for 1-30, 37-46, 66; individual views for 31-36, 47-65); (4) docx media: 66 of 66 embedded, zero orphans. The architecture doc (Tier 2) names 'Recursions & Spurts (early fractal entries)'; that claim has no field-manual source. Complete codable definitions cannot be written from this source. Nearest manual constructs already in the ledger, NOT equivalents: crow bar UM-038, hook UM-039, fast flag UM-040, mini coil UM-035, first inside bar UM-063, Spot Burst UM-138.

### MBI six scored fields (full exposure model)

MBI six scored fields: ABSENT. Complete and codable from source: 4.5R formula and zones (UM-075, UM-077); R20 and R50 formulas and zones (UM-070, UM-071); MA oversold zones (UM-069); ROC +/-20 test (UM-072); warning-day rule (UM-080); score rule (+1 / -1 / 0, GREEN at +3, RED at -3); aggression trio (UM-086); deployment ladder (UM-083, personal). Not complete: the six component names, the exposure level for RED and WARNING, the ROC lookback, the 'strong' 4.5R threshold for max aggression, and the initial carry state. Candidate set: seven colour-zoned fields (R20, R50, 4.5R, four MA oversold zones); the six are a subset of these seven, which one is excluded is unknown (Assumption; tell me if wrong).

### Architecture-doc claims checked in this pass

- Tier 2 Recursions & Spurts (early fractal entries): UNSUPPORTED (no source text, no figure).
- Tier 2 MBI-EM as quantified exposure model: REFINE (six fields absent; UM-156).
- Tier 2 quantified partials via ADR multiples above 5/10/21 EMA: not in source; UM-118 (figure: consider selling half at +15-20%, trail 10 or 20 EMA) is the source version.

