# Sakata/Homma (Prakash) rule ledger (SK-001 to SK-176)

Source: `C:/Users/satta/Downloads/Tradetm/anthology/others\definitive_sakatas_homma_prakash_trading_manual.md` (4854 lines, read in full). Line numbers are 1-based file lines; each rule's span was located by script anchor match (0 anchor errors).

Legend. Type: context / setup / entry / stop / exit / sizing / time / market / breadth-model / process. Doc delta vs architecture doc `design/research/POLYMORPHIC_ENGINE_ARCHITECTURE_SOURCE_2026-11-01.md` section 2 (Tier 2 or Tier 3 for this teacher only): CONFIRM, REFINE, CONTRADICT, NEW (not in doc). Codability: EOD, intraday, discretionary, each with a proxy.

## Summary

| ID | Type | Delta | Codability | Lines | Label |
|---|---|---|---|---|---|
| SK-001 | process | NEW | discretionary | L59-85 | Five-question system order |
| SK-002 | context | NEW | EOD | L87-123 | Price is primary evidence |
| SK-003 | process | NEW | discretionary | L125-161 | Probabilistic: react to evidence |
| SK-004 | process | NEW | discretionary | L163-201 | Learn, test, keep what fits |
| SK-005 | context | NEW | EOD | L332-370 | Market x stock x setup multiplier |
| SK-006 | context | NEW | EOD | L205-237 | Stage gate |
| SK-007 | context | NEW | EOD | L239-284 | Momentum as rate of change over lookback |
| SK-008 | process | NEW | discretionary | L286-328 | Absolute vs persistent momentum |
| SK-009 | market | NEW | EOD | L372-398 | Price-structure timing ladder |
| SK-010 | breadth-model | NEW | EOD | L400-426 | Percent-above-MA oscillators |
| SK-011 | breadth-model | NEW | EOD | L428-455 | Net 4% movers |
| SK-012 | breadth-model | NEW | intraday | L457-479 | ORBO vs ORBD internals |
| SK-013 | breadth-model | NEW | EOD | L481-496 | Shakeout-count spike |
| SK-014 | breadth-model | NEW | EOD | L498-529 | Momentum breadth bands |
| SK-015 | breadth-model | NEW | EOD | L531-570 | Landry hard-momentum count |
| SK-016 | breadth-model | NEW | EOD | L332-370 | Money state: level x direction |
| SK-017 | setup | NEW | EOD | L572-597 | Minervini 7-condition template |
| SK-018 | breadth-model | NEW | EOD | L589-593 | Minervini count regime (~400) |
| SK-019 | market | NEW | EOD | L599-622 | Breadth as risk dial |
| SK-020 | context | NEW | EOD | L626-660 | Trade leaders by timeframe RS |
| SK-021 | context | NEW | EOD | L662-700 | RS visual methods |
| SK-022 | context | NEW | EOD | L702-720 | Improving RS over high RS |
| SK-023 | context | NEW | EOD | L722-745 | Group confirmation |
| SK-024 | setup | NEW | EOD | L749-776 | Tightness is risk geometry |
| SK-025 | entry | NEW | discretionary | L778-805 | Low-risk recipe across patterns |
| SK-026 | setup | NEW | EOD | L807-827 | ATR-relative tightness |
| SK-027 | entry | NEW | discretionary | L831-848 | Four master entry types |
| SK-028 | entry | NEW | discretionary | L850-882 | Confirmation costs price |
| SK-029 | entry | NEW | EOD | L888-902 | O'Neil pivot breakout |
| SK-030 | entry | NEW | EOD | L904-932 | Cheat and low-cheat pivot |
| SK-031 | entry | NEW | EOD | L934-952 | DTL breakout is anticipation |
| SK-032 | entry | NEW | EOD | L954-960 | BOB (bullish-on-bullish) |
| SK-033 | entry | NEW | intraday | L962-982 | PBA vs PBC pullback entries |
| SK-034 | setup | NEW | EOD | L984-1018 | DTL quality numbers |
| SK-035 | setup | NEW | EOD | L1022-1044 | Flag anatomy |
| SK-036 | setup | NEW | EOD | L1046-1060 | Seven flag criteria |
| SK-037 | setup | NEW | EOD | L1062-1091 | High tight flag thresholds |
| SK-038 | setup | REFINE | EOD | L1073-1073 | Ordinary flag retrace ceiling 40% |
| SK-039 | entry | NEW | EOD | L1093-1116 | HTF pivot choice by mast slope |
| SK-040 | breadth-model | NEW | EOD | L1118-1130 | HTF count as breadth signal |
| SK-041 | setup | NEW | discretionary | L1134-1148 | Seven bullish reversal bases |
| SK-042 | entry | NEW | EOD | L1150-1179 | Ascending triangle: volume and timing |
| SK-043 | setup | NEW | EOD | L1181-1206 | Symmetrical triangle |
| SK-044 | setup | NEW | EOD | L1233-1242 | ACR prerequisites |
| SK-045 | entry | NEW | EOD | L1244-1279 | ACR entries and stop |
| SK-046 | exit | NEW | EOD | L1281-1297 | ACR management |
| SK-047 | market | NEW | EOD | L1315-1329 | IPO index RS filter |
| SK-048 | setup | NEW | discretionary | L1331-1348 | IPO base shapes |
| SK-049 | entry | NEW | EOD | L1350-1379 | IPO two entry paths |
| SK-050 | entry | NEW | EOD | L2956-2967 | IPO entry-day high breakout disfavoured |
| SK-051 | setup | NEW | EOD | L1383-1423 | Momentum Burst ingredients |
| SK-052 | setup | NEW | intraday | L1425-1437 | Strong Start inside Momentum Burst |
| SK-053 | setup | NEW | intraday | L1441-1459 | Strong Start definition |
| SK-054 | context | NEW | discretionary | L1461-1480 | Strong Start is not an EP or catalyst |
| SK-055 | process | NEW | intraday | L1482-1508 | Strong Start workflow filter |
| SK-056 | entry | NEW | intraday | L1510-1528 | First AVWAP bounce after Strong Start |
| SK-057 | setup | NEW | intraday | L4364-4382 | Strong Start first-minute volume example |
| SK-058 | process | NEW | intraday | L4384-4412 | Scanner is attention allocation |
| SK-059 | context | NEW | EOD | L1532-1547 | AVWAP reads control |
| SK-060 | setup | NEW | EOD | L1549-1577 | AVWAP anchors need a reason |
| SK-061 | entry | NEW | EOD | L1579-1590 | AVWAP as support |
| SK-062 | exit | NEW | EOD | L1592-1606 | AVWAP failure contributes to sell |
| SK-063 | setup | NEW | EOD | L1608-1626 | AVWAP squeeze |
| SK-064 | process | NEW | discretionary | L1630-1640 | Pullbacks need stronger support logic |
| SK-065 | setup | NEW | EOD | L1642-1665 | Confluence of ten support sources |
| SK-066 | entry | NEW | EOD | L1667-1693 | Pullback decision tree |
| SK-067 | entry | NEW | EOD | L1697-1711 | Five breakout confirmations |
| SK-068 | entry | NEW | EOD | L1713-1719 | Pivot-high confirmation |
| SK-069 | entry | NEW | EOD | L1721-1733 | AVWAP breakout confirmation |
| SK-070 | entry | NEW | EOD | L1735-1741 | 4-day EMA of highs breakout |
| SK-071 | entry | NEW | EOD | L1743-1756 | Supertrend confirmation |
| SK-072 | entry | NEW | EOD | L1758-1774 | Bollinger breakout after contraction |
| SK-073 | setup | NEW | EOD | L1778-1790 | Tandem inside bar definition |
| SK-074 | setup | NEW | EOD | L1792-1814 | TIB setup conditions and tightness numbers |
| SK-075 | market | NEW | EOD | L1816-1824 | TIB context filters |
| SK-076 | entry | NEW | intraday | L1826-1842 | TIB entry and stop |
| SK-077 | exit | NEW | intraday | L1844-1861 | TIB sell system |
| SK-078 | setup | NEW | EOD | L1865-1879 | Tandem low range pattern |
| SK-079 | setup | NEW | EOD | L1881-1897 | TLR range is relative |
| SK-080 | setup | NEW | EOD | L1899-1911 | TLR rejection filters |
| SK-081 | process | NEW | EOD | L1915-1921 | BBB purpose |
| SK-082 | time | NEW | EOD | L1923-1965 | BBB selection and scan time |
| SK-083 | sizing | NEW | EOD | L1923-1965 | BBB sizing sample |
| SK-084 | stop | NEW | intraday | L1923-1965 | BBB stop |
| SK-085 | exit | NEW | EOD | L1967-1983 | BBB de-risk goal at 2R |
| SK-086 | context | NEW | discretionary | L1987-2003 | Low risk means close, logical invalidation |
| SK-087 | setup | NEW | EOD | L2005-2028 | First pullback after major breakout |
| SK-088 | setup | REFINE | EOD | L2032-2051 | Shakeout definition (three conditions) |
| SK-089 | setup | NEW | EOD | L2070-2095 | Shakeout candle families |
| SK-090 | context | REFINE | discretionary | L2097-2114 | Shakeout mechanism is not testable |
| SK-091 | sizing | NEW | EOD | L2118-2132 | Loss-recovery asymmetry |
| SK-092 | process | NEW | discretionary | L2134-2159 | Four-quadrant objective order |
| SK-093 | sizing | NEW | EOD | L2161-2173 | Risk per trade cap |
| SK-094 | sizing | NEW | intraday | L2175-2204 | Risk-constant sizing formula |
| SK-095 | sizing | NEW | EOD | L2206-2226 | Size-constant alternative |
| SK-096 | sizing | NEW | EOD | L2228-2244 | Stop width and share count are linked |
| SK-097 | stop | NEW | EOD | L2246-2263 | Stop location styles |
| SK-098 | exit | NEW | intraday | L2267-2309 | De-risk arithmetic: minimum partial |
| SK-099 | exit | NEW | EOD | L2311-2321 | De-risk cost |
| SK-100 | sizing | NEW | EOD | L2323-2355 | Progressive exposure template |
| SK-101 | exit | NEW | EOD | L2357-2375 | Two de-risk methods |
| SK-102 | exit | NEW | EOD | L3025-3037 | De-risk depends on market context |
| SK-103 | process | NEW | EOD | L2379-2396 | Squat definition |
| SK-104 | exit | NEW | discretionary | L2398-2408 | Three squat responses |
| SK-105 | market | NEW | EOD | L2410-2432 | Squat response by market context |
| SK-106 | exit | NEW | EOD | L3265-3296 | Squat manager numbers |
| SK-107 | process | NEW | discretionary | L2436-2444 | Sell system must exist before entry |
| SK-108 | exit | NEW | EOD | L2446-2485 | Three sell systems and fixed-R ladder |
| SK-109 | exit | NEW | EOD | L2487-2506 | Hybrid sell |
| SK-110 | time | NEW | EOD | L2508-2535 | Time stops are conditional |
| SK-111 | exit | REFINE | discretionary | L2539-2559 | Sell-on-strength suitability |
| SK-112 | sizing | NEW | EOD | L2561-2571 | About 10% size minimum for partials |
| SK-113 | exit | NEW | EOD | L2573-2585 | Stop volume: late upswing only |
| SK-114 | exit | NEW | discretionary | L2587-2606 | Overextended indicator concept |
| SK-115 | exit | NEW | EOD | L2610-2646 | Structure-based trail |
| SK-116 | process | NEW | discretionary | L2648-2667 | Swing vs positional management split |
| SK-117 | process | NEW | discretionary | L2671-2691 | FOMO is greed; predefine qualification |
| SK-118 | process | NEW | discretionary | L2693-2715 | Deep dive before trusting a setup |
| SK-119 | process | NEW | EOD | L2717-2734 | Track core statistics |
| SK-120 | sizing | NEW | EOD | L2736-2754 | Portfolio impact over R |
| SK-121 | process | NEW | EOD | L4172-4194 | Expectancy formula |
| SK-122 | process | NEW | EOD | L4196-4222 | Absolute magnitude matters |
| SK-123 | process | NEW | EOD | L4251-4267 | Losing-streak diagnosis |
| SK-124 | market | NEW | EOD | L4271-4291 | Easy money state |
| SK-125 | market | NEW | EOD | L4293-4305 | Hard money: above threshold but falling |
| SK-126 | market | NEW | EOD | L4307-4325 | Hard money: below threshold but rising |
| SK-127 | market | CONTRADICT | EOD | L4327-4341 | No money: go fishing (long-only) |
| SK-128 | market | NEW | discretionary | L4343-4360 | Own trades as a breadth sensor |
| SK-129 | setup | NEW | EOD | L4477-4503 | Moving-average pullback references |
| SK-130 | entry | NEW | intraday | L4505-4521 | Support must produce demand |
| SK-131 | exit | NEW | discretionary | L4542-4552 | Three questions before selling strength |
| SK-132 | exit | NEW | EOD | L4554-4576 | Swing trader sell matrix |
| SK-133 | exit | NEW | EOD | L4578-4590 | Positional trader sell matrix |
| SK-134 | process | NEW | discretionary | L4592-4610 | Pullback traders sell strength more easily |
| SK-135 | process | NEW | discretionary | L4614-4649 | Error taxonomy |
| SK-136 | process | NEW | intraday | L4674-4803 | Engine output discipline |
| SK-137 | process | NEW | intraday | L3113-3161 | Market state before setup detection |
| SK-138 | breadth-model | REFINE | EOD | L3163-3184 | No single breadth metric sets state; rising beats level |
| SK-139 | process | NEW | discretionary | L3186-3216 | Low-risk ranking is not a formula |
| SK-140 | exit | NEW | EOD | L3298-3321 | Sell-system selector |
| SK-141 | market | NEW | EOD | L3325-3336 | Oversold is not a buy; overbought is not a sell |
| SK-142 | process | NEW | EOD | L3390-3399 | Pre-market checklist |
| SK-143 | process | NEW | discretionary | L3401-3416 | Pre-trade checklist |
| SK-144 | process | NEW | EOD | L3418-3430 | After-entry checklist |
| SK-145 | process | NEW | EOD | L3432-3448 | Post-trade record |
| SK-146 | process | NEW | EOD | L2822-2847 | Beginner after-close workflow |
| SK-147 | process | NEW | intraday | L2849-2879 | Intraday Strong Start workflow |
| SK-148 | process | NEW | EOD | L2881-2906 | Swing trade management workflow |
| SK-149 | process | NEW | intraday | L4740-4763 | Management state machine |
| SK-150 | context | NEW | discretionary | L3615-3639 | Base is a zone of control exchange |
| SK-151 | setup | NEW | EOD | L3641-3669 | Pivot definition |
| SK-152 | setup | NEW | EOD | L3671-3694 | VCP contraction |
| SK-153 | setup | NEW | EOD | L3696-3726 | VCP volume rules |
| SK-154 | context | NEW | EOD | L3728-3762 | Contraction count as anticipation |
| SK-155 | setup | NEW | EOD | L3764-3792 | Contraction in price and time (example) |
| SK-156 | setup | NEW | discretionary | L3794-3813 | VCP failure modes |
| SK-157 | setup | NEW | EOD | L3815-3834 | Right side of the base |
| SK-158 | stop | NEW | EOD | L3001-3023 | Stop width is not portfolio risk |
| SK-159 | stop | NEW | EOD | L3838-3864 | Stop is the intersection of several factors |
| SK-160 | stop | NEW | EOD | L3866-3889 | Structural stop by setup |
| SK-161 | entry | NEW | discretionary | L3891-3914 | Entry quality sets stop efficiency; pass over poor geometry |
| SK-162 | stop | NEW | discretionary | L3916-3934 | Ask the invalidation event; then the affordable size |
| SK-163 | sizing | NEW | intraday | L3936-3965 | Risk budget formula with floor |
| SK-164 | stop | REFINE | EOD | L3967-3981 | Expansion-day low stop conditions |
| SK-165 | stop | NEW | intraday | L3983-4006 | Intraday stop hierarchy (25-minute) |
| SK-166 | sizing | NEW | EOD | L4010-4039 | Constant risk vs constant size |
| SK-167 | sizing | NEW | discretionary | L4041-4073 | One-shot vs progressive build |
| SK-168 | sizing | NEW | EOD | L4075-4103 | Progressive exposure is financed by evidence |
| SK-169 | sizing | NEW | discretionary | L4105-4123 | Conviction only inside a risk ceiling |
| SK-170 | sizing | NEW | discretionary | L4125-4147 | Beginners optimise repetitions |
| SK-171 | process | NEW | discretionary | L4807-4851 | Do-not-misread list (12 items) |
| SK-172 | process | NEW | discretionary | L3087-3109 | Source lineage |
| SK-173 | process | NEW | EOD | L3070-3085 | Numbers are heuristics; validate before coding |
| SK-174 | process | NEW | EOD | L3569-3609 | Validation sample factors |
| SK-175 | stop | NEW | EOD | L3554-3567 | Risk-free claim caveat |
| SK-176 | process | NEW | discretionary | L1383-1398 | Momentum Burst: observational reconstruction |
| SK-177 | entry | NEW | Discretionary | FM L789-809 | Entry-family matrix: breakout or pullback x anticipation or confirmation |
| SK-178 | exit | NEW | Discretionary | FM L2155-2165 | No follow-through after entry: deterioration test first, then constructive test |
| SK-179 | process | NEW | Discretionary | FM L3455-3467 | Trade trigger and long thesis are separate decisions |

## Rules

### SK-001 Five-question system order
- Type: process | Section: 1 | Lines: L59-85 | Doc delta: NEW
- Rule: Build the system in this order: market timing, stock selection, entry, size and stop, exit. Answer each before the market forces an emotional answer.
- Exact numbers: none
- Intended market state: all
- Mechanism: Hierarchy stops a setup in a poor environment being traded like one in a broad expansion.
- Codability: discretionary. Proxy: Ordered gates: market state, then RS list, then entry class, then size, then exit policy.
- Doc delta note: Architecture doc Tier 3 has no decision hierarchy.

### SK-002 Price is primary evidence
- Type: context | Section: 2 | Lines: L87-123 | Doc delta: NEW
- Rule: Price is the primary signal. Breadth, momentum, RS, volume and AVWAP are confirmation or context. Breadth cannot override a broken chart.
- Exact numbers: none
- Intended market state: all
- Mechanism: Indicators lag and can disagree; price is the observable outcome.
- Codability: EOD. Proxy: Price-structure gate applied before any breadth reading.

### SK-003 Probabilistic: react to evidence
- Type: process | Section: 3 | Lines: L125-161 | Doc delta: NEW
- Rule: Anticipate possible paths but react to evidence. A valid setup can fail; a shakeout can become a breakdown; a DTL breakout can go sideways.
- Exact numbers: none
- Intended market state: all
- Mechanism: Prevents surprise-driven action.
- Codability: discretionary. Proxy: Pre-written bullish/bearish/sideways triggers per setup.

### SK-004 Learn, test, keep what fits
- Type: process | Section: 4 | Lines: L163-201 | Doc delta: NEW
- Rule: Learn from other traders, test, observe own results, keep what fits, discard the rest, then build an own system. A valid entry can be wrong for the trader.
- Exact numbers: none
- Intended market state: all
- Mechanism: Personal fit of style, execution and psychology.
- Codability: discretionary. Proxy: Journal tag per entry class (see journal rules).

### SK-005 Market x stock x setup multiplier
- Type: context | Section: 8 | Lines: L332-370 | Doc delta: NEW
- Rule: Good setup, good stock and good market together give better odds of follow-through. Market is an operating environment, not binary.
- Exact numbers: none
- Intended market state: all
- Mechanism: Follow-through odds compound across the three layers.
- Codability: EOD. Proxy: Market-state tag from breadth rules.

### SK-006 Stage gate
- Type: context | Section: 5 | Lines: L205-237 | Doc delta: NEW
- Rule: Stage 2 is primary long territory; Stage 1 acceptable only for patient or reversal trades; Stage 3 generally unattractive for fresh trend longs; Stage 4 avoid for long-only trend following. Best Stage-2 entries are early.
- Exact numbers: stage labels only; no numeric stage test in manual
- Intended market state: Stage 2 advancing; Stage 4 declining
- Mechanism: Early Stage 2 keeps the stop near a fresh structural pivot with room to run.
- Codability: EOD. Proxy: Stage definition unspecified; a proxy must be chosen and validated.

### SK-007 Momentum as rate of change over lookback
- Type: context | Section: 6 | Lines: L239-284 | Doc delta: NEW
- Rule: Momentum = (Close now - Close X sessions ago) / Close X sessions ago x 100, normalised by lookback. Swing 10-20 sessions; positional about 50 sessions. Match timeframe.
- Exact numbers: 10-20 sessions swing; about 50 sessions positional
- Intended market state: trend and momentum are separate axes
- Mechanism: Trend gives direction; momentum gives force. Mismatched lookbacks give opposite readings.
- Codability: EOD. Proxy: ROC(10-20) and ROC(50) on closes.

### SK-008 Absolute vs persistent momentum
- Type: process | Section: 7 | Lines: L286-328 | Doc delta: NEW
- Rule: Explosive (absolute) momentum and persistent (grinding) momentum need different execution. A tight stop suited to explosive moves repeatedly shakes persistent trends; a wide slow stop wastes capital on short velocity trades.
- Exact numbers: none
- Intended market state: explosive vs persistent
- Mechanism: Stop width must match the momentum character.
- Codability: discretionary. Proxy: Classify by short vs long ROC; cut-off unspecified.

### SK-009 Price-structure timing ladder
- Type: market | Section: 9 | Lines: L372-398 | Doc delta: NEW
- Rule: Long-only timing from price: higher low, break of prior swing high, higher high = trend confirmation. A major index breaking out of a prolonged base can justify materially more aggression.
- Exact numbers: none
- Intended market state: uptrend confirmation
- Mechanism: Observable structure needs no indicator.
- Codability: EOD. Proxy: Swing-pivot detector; index base-breakout test (threshold unspecified).

### SK-010 Percent-above-MA oscillators
- Type: breadth-model | Section: 10 | Lines: L400-426 | Doc delta: NEW
- Rule: Percent of universe above 20DMA (swing), 50DMA (positional), 200DMA (long term); bounded 0-100. Compression toward low values flags broad oversold; expansion toward high flags participation. 20/50/80 zones are heuristics.
- Exact numbers: 20/50/80 zones (heuristic)
- Intended market state: oversold vs broad participation
- Mechanism: Breadth of participation across the universe.
- Codability: EOD. Proxy: Percent of universe above each DMA from daily closes.
- Doc delta note: Umang uses 10/20/50/200 EMA zones with different values (see Umang file).

### SK-011 Net 4% movers
- Type: breadth-model | Section: 11 | Lines: L428-455 | Doc delta: NEW
- Rule: Net 4% Movers = count(stocks up >=4%) minus count(stocks down >=4%). Bounce confirmation when it crosses above 0. It confirms price; it does not replace price.
- Exact numbers: 4% threshold; cross > 0
- Intended market state: bounce confirmation
- Mechanism: Net count of upside vs downside bursts.
- Codability: EOD. Proxy: Close-to-close returns over the universe.
- Doc delta note: A count difference, not the ratio used in Umang 4.5R.

### SK-012 ORBO vs ORBD internals
- Type: breadth-model | Section: 12 | Lines: L457-479 | Doc delta: NEW
- Rule: Count opening-range breakouts (ORBO) vs breakdowns (ORBD). ORBO exceeding ORBD with an unusual spike against the preceding decline means internals improving. 5-minute view for early detection; 75-minute aggregation for broader confirmation.
- Exact numbers: 5-min; 75-min; spike threshold unspecified
- Intended market state: short-term internal improvement
- Mechanism: Intraday participation direction.
- Codability: intraday. Proxy: 5-min opening-range break counts; spike rule unspecified.

### SK-013 Shakeout-count spike
- Type: breadth-model | Section: 13 | Lines: L481-496 | Doc delta: NEW
- Rule: Shakeout count often spikes on the bounce day or the day before, not guaranteed. A mild correction may give no spike. Inspect index candles for long lower tails as support evidence.
- Exact numbers: spike threshold unspecified
- Intended market state: reversal
- Mechanism: Many stocks break pivots briefly and reclaim during a reversal.
- Codability: EOD. Proxy: Count of shakeouts (rule in shakeout section) over universe.
- Doc delta note: Presented as correlation evidence, not certainty.

### SK-014 Momentum breadth bands
- Type: breadth-model | Section: 14 | Lines: L498-529 | Doc delta: NEW
- Rule: >0 bullish bias; >0 and rising very bullish; about +0.8 to +1.0 overbought/pullback-prone; 5-SMA cross down = correction confirmation. Mirror: <0 bearish; about -0.8 to -1.0 oversold/bounce-prone; 5-SMA cross up = bounce confirmation.
- Exact numbers: 0; +/-0.8 to +/-1.0; 5-SMA cross
- Intended market state: cyclical
- Mechanism: Aggregate momentum mean-reverts at extremes.
- Codability: EOD. Proxy: Universe-average ROC; normalisation unspecified.
- Doc delta note: Scale depends on implementation; manual says tie it to the original indicator definition.

### SK-015 Landry hard-momentum count
- Type: breadth-model | Section: 15 | Lines: L531-570 | Doc delta: NEW
- Rule: Stock is hard momentum when ADX(14) >= 30 AND +DI(14) > -DI(14). Breadth = count or percent of tradable universe. Example: 200-250 qualifying, described as about >20% of universe. Bullish threshold is universe-dependent.
- Exact numbers: ADX(14)>=30; +DI>-DI; example 200-250; about >20%
- Intended market state: share of universe in strong trend
- Mechanism: Breadth of directional trend strength.
- Codability: EOD. Proxy: ADX/DI from daily OHLC.
- Doc delta note: Denominator not stated. The 200-250 vs about 20% pairing implies a universe of roughly 1,000-1,250 (derived, unverified).

### SK-016 Money state: level x direction
- Type: breadth-model | Section: 8 and 15 | Lines: L332-370 | Doc delta: NEW
- Rule: Money state from breadth level vs threshold and its direction: above + rising = EASY; above + falling = HARD; below + rising = HARD; below + falling = NO MONEY.
- Exact numbers: threshold unspecified in general
- Intended market state: four-state
- Mechanism: Rising breadth can outweigh a low level; falling breadth can outweigh a high level.
- Codability: EOD. Proxy: Level vs threshold series (Landry or Minervini) plus slope.
- Doc delta note: Four-state table is in the section 8 diagram and section 15; states used in 171-174.

### SK-017 Minervini 7-condition template
- Type: setup | Section: 16 | Lines: L572-597 | Doc delta: NEW
- Rule: Stock qualifies when: (1) close > 150SMA and 200SMA; (2) 150SMA > 200SMA; (3) 200SMA rising for at least about 3 months; (4) 50SMA > 150SMA and 200SMA; (5) close > 50SMA; (6) close within 25% of 52-week high; (7) close at least 30% above 52-week low.
- Exact numbers: 25% of 52w high; 30% above 52w low; about 3 months 200SMA rising (session count unspecified)
- Intended market state: Stage-2 stock
- Mechanism: Stage-2 characterisation by moving-average stack and range position.
- Codability: EOD. Proxy: Exact formulas on daily closes; 'about 3 months' = unspecified session count.

### SK-018 Minervini count regime (~400)
- Type: breadth-model | Section: 16, 126 | Lines: L589-593 | Doc delta: NEW
- Rule: Count of qualifying NSE stocks above about 400 = bullish regime; below about 400 = bearish. Valid only for the same universe. Use percentage if universe changes materially. Never hard-code a count without its denominator.
- Exact numbers: about 400 count
- Intended market state: bullish vs bearish
- Mechanism: Breadth of Stage-2 names.
- Codability: EOD. Proxy: Percent of universe meeting the template.

### SK-019 Breadth as risk dial
- Type: market | Section: 17 | Lines: L599-622 | Doc delta: NEW
- Rule: Breadth sets aggression: bull = hold squats more; dicey = partial de-risk faster; bear = do not initiate longs.
- Exact numbers: none
- Intended market state: bull / dicey / bear
- Mechanism: Environment sets tolerance for squats and initiation.
- Codability: EOD. Proxy: Money state to policy map.

### SK-020 Trade leaders by timeframe RS
- Type: context | Section: 18-19 | Lines: L626-660 | Doc delta: NEW
- Rule: Trade leaders, not just identify them. RS lookback must match trader timeframe: 20D RS swing, 50D positional, longer structural. Different RS tools should agree when on the same timeframe; if they disagree, suspect a timeframe or formula mismatch first.
- Exact numbers: 20D; 50D
- Intended market state: all
- Mechanism: RS is relative performance; the horizon sets its meaning.
- Codability: EOD. Proxy: RS = stock/benchmark ROC over 20 or 50 sessions.

### SK-021 RS visual methods
- Type: context | Section: 20 | Lines: L662-700 | Doc delta: NEW
- Rule: Stock/benchmark ratio rising = outperforming; falling = underperforming. Other valid views: naked-chart holding on weak days, side-by-side slopes, RS indicators, RRG. Understand RS rather than collecting indicators.
- Exact numbers: none
- Intended market state: all
- Mechanism: Relative performance; holding on weak days.
- Codability: EOD. Proxy: Ratio series vs benchmark.

### SK-022 Improving RS over high RS
- Type: context | Section: 21 | Lines: L702-720 | Doc delta: NEW
- Rule: Prioritise direction of RS improvement over current level. Example series 95-90-84 (high but weakening) vs 55-68-81 (lower start, strengthening); examples only.
- Exact numbers: examples only
- Intended market state: emerging leader
- Mechanism: Leadership change shows in slope before rank.
- Codability: EOD. Proxy: RS rank slope over N sessions (N unspecified).

### SK-023 Group confirmation
- Type: context | Section: 22 | Lines: L722-745 | Doc delta: NEW
- Rule: Hierarchy market, then sector/industry, then stock. Strength counts more when the group confirms. Used for setup priority, reversals, Momentum Burst, IPO themes, Strong Start filter and positional entries.
- Exact numbers: none
- Intended market state: group leadership
- Mechanism: Group tailwind.
- Codability: EOD. Proxy: Industry RS rank.

### SK-024 Tightness is risk geometry
- Type: setup | Section: 23 | Lines: L749-776 | Doc delta: NEW
- Rule: Tightness = reduced range, often with reduced volume. It is a risk geometry, not a pattern name: smaller uncertainty around the pivot allows a clearly defined stop.
- Exact numbers: none
- Intended market state: pre-breakout compression
- Mechanism: Narrower range shortens invalidation distance.
- Codability: EOD. Proxy: Range / ATR (see ATR-relative rule).

### SK-025 Low-risk recipe across patterns
- Type: entry | Section: 24 | Lines: L778-805 | Doc delta: NEW
- Rule: Low-risk entries across inside-bar breakouts, cheats, pullbacks, ACR, BBB and Strong Start pullbacks share four features: strong stock, logical location, tight price action, clear invalidation.
- Exact numbers: none
- Intended market state: all
- Mechanism: Common risk logic across entry shapes.
- Codability: discretionary. Proxy: Gate on RS, location tag, range/ATR and a defined stop.

### SK-026 ATR-relative tightness
- Type: setup | Section: 25 and 73 | Lines: L807-827 | Doc delta: NEW
- Rule: Judge tightness against the stock's own ATR, not a fixed percent. Use absolute range %, range/ATR and the recent historical range distribution together. A 3% bar can be large for one stock and small for another.
- Exact numbers: ATR(10) used in TIB rule; other ATR lengths unspecified
- Intended market state: all
- Mechanism: Normalises volatility per stock.
- Codability: EOD. Proxy: range/ATR(10); range percentile over a lookback (length unspecified).

### SK-027 Four master entry types
- Type: entry | Section: 26 | Lines: L831-848 | Doc delta: NEW
- Rule: Two axes: breakout vs pullback; anticipation vs confirmation. Anticipation = earlier, smaller stop, lower certainty. Confirmation = later, wider stop, more evidence.
- Exact numbers: none
- Intended market state: all
- Mechanism: Explicit certainty vs price trade-off.
- Codability: discretionary. Proxy: Tag each planned entry with its class.

### SK-028 Confirmation costs price
- Type: entry | Section: 27 | Lines: L850-882 | Doc delta: NEW
- Rule: Confirmation buys higher success probability at the cost of later price, wider stop and less upside. Anticipation buys better price and smaller stop at the cost of more failed attempts. Choose per setup, market, account size and trader.
- Exact numbers: none
- Intended market state: all
- Mechanism: Evidence vs price efficiency trade-off.
- Codability: discretionary. Proxy: Entry-class selection rule (unspecified).

### SK-029 O'Neil pivot breakout
- Type: entry | Section: 28.1 | Lines: L888-902 | Doc delta: NEW
- Rule: Entry as price breaks the pivotal resistance near the upper part of the base. Classic confirmation entry.
- Exact numbers: upper part of base (no percent)
- Intended market state: Stage-2 base
- Mechanism: Confirmed demand through resistance.
- Codability: EOD. Proxy: Pivot = high of the upper base zone (definition unspecified).

### SK-030 Cheat and low-cheat pivot
- Type: entry | Section: 28.2-28.3 | Lines: L904-932 | Doc delta: NEW
- Rule: Cheat pivot: breakout from a tight range inside the base, usually the middle third. Low-cheat: same logic in the lower third; earlier, lower risk, lower confirmation.
- Exact numbers: middle third; lower third
- Intended market state: base in progress
- Mechanism: Early entry inside the base before the final pivot.
- Codability: EOD. Proxy: Base position from base high and low (thirds).

### SK-031 DTL breakout is anticipation
- Type: entry | Section: 28.4 | Lines: L934-952 | Doc delta: NEW
- Rule: Break of a downward-sloping trendline. It is an anticipation entry and does not prove the higher-timeframe trend has reversed.
- Exact numbers: none
- Intended market state: downtrend turning
- Mechanism: Trendline break before the structural pivot.
- Codability: EOD. Proxy: Trendline through lower highs.

### SK-032 BOB (bullish-on-bullish)
- Type: entry | Section: 28.5 | Lines: L954-960 | Doc delta: NEW
- Rule: Break above the rising boundary of a very strong base that slopes upward.
- Exact numbers: none
- Intended market state: rising base
- Mechanism: Break of a sloped boundary.
- Codability: EOD. Proxy: Upper-boundary slope.

### SK-033 PBA vs PBC pullback entries
- Type: entry | Section: 28.6-28.7 | Lines: L962-982 | Doc delta: NEW
- Rule: PBA: enter at support before reversal is confirmed (lowest price, tightest risk, higher skill). PBC: wait for lower-timeframe confirmation (higher success, worse price, wider stop).
- Exact numbers: none
- Intended market state: pullback
- Mechanism: Anticipation vs confirmation applied to support.
- Codability: intraday. Proxy: Support touch plus lower-timeframe reversal candle.

### SK-034 DTL quality numbers
- Type: setup | Section: 29 | Lines: L984-1018 | Doc delta: NEW
- Rule: DTL quality: (a) at least one higher low already present; (b) latest pivot-high to pivot-low range small: under 5-6% attractive. DTL entry must give a meaningful price advantage; a 4-5% gap to the main pivot is questioned.
- Exact numbers: under 5-6%; about 4-5%
- Intended market state: base before reversal
- Mechanism: Half of the HH-HL sequence already present; small final leg means a close stop.
- Codability: EOD. Proxy: Pivot-to-pivot percent range.

### SK-035 Flag anatomy
- Type: setup | Section: 30 | Lines: L1022-1044 | Doc delta: NEW
- Rule: A flag = pole (shows demand), mast (digestion), breakout (tests whether demand resumes).
- Exact numbers: none
- Intended market state: continuation
- Mechanism: Demand, digestion, resumption.
- Codability: EOD. Proxy: Pole and mast detector (parameters unspecified).

### SK-036 Seven flag criteria
- Type: setup | Section: 31 | Lines: L1046-1060 | Doc delta: NEW
- Rule: Seven traits: (1) true pole, most candles making HH/HL; (2) massive pole volume (multiple unspecified); (3) orderly pullback with smaller candles and falling volatility; (4) pullback under about 20% of pole good, under about 10% exceptional; (5) volume lower and falling through pullback; (6) mast at least about one-fifth of pole candle count, over 20 bars called constructive; (7) higher relative volume at breakout.
- Exact numbers: 20%; 10%; 1/5 of pole candle count; over 20 bars; pole volume multiple unspecified
- Intended market state: continuation
- Mechanism: Strength of demand, quality of digestion.
- Codability: EOD. Proxy: Pole % gain; pullback % of pole; mast bar count; RVOL at breakout.

### SK-037 High tight flag thresholds
- Type: setup | Section: 32 | Lines: L1062-1091 | Doc delta: NEW
- Rule: HTF: pole gain over 100%; pole about 6-10 weeks; mast correction under 25%; mast about 3-5 weeks. Breakout volume above mast volume adds confidence.
- Exact numbers: over 100%; 6-10 weeks; under 25%; 3-5 weeks
- Intended market state: extreme strength
- Mechanism: Extreme momentum with shallow digestion.
- Codability: EOD. Proxy: Weekly bars.

### SK-038 Ordinary flag retrace ceiling 40%
- Type: setup | Section: 32 | Lines: L1073-1073 | Doc delta: REFINE
- Rule: Ordinary flag: a healthy mast should not retrace more than about 40% of the pole. Coexists with the 20% (good) and 10% (exceptional) tiers in section 31.
- Exact numbers: about 40% ceiling; under 20% preferred
- Intended market state: continuation
- Mechanism: Retrace depth as a health measure.
- Codability: EOD. Proxy: Retrace % of pole.
- Doc delta note: Two thresholds for flag depth (20%/10% vs 40%) are not reconciled by the manual.

### SK-039 HTF pivot choice by mast slope
- Type: entry | Section: 33 | Lines: L1093-1116 | Doc delta: NEW
- Rule: Flat mast: one pivot near pole high. Down-sloping mast: two possible pivots (descending mast resistance; pole high). Rising mast: ascending mast resistance can be preferred; rising masts can be faulty; volume character decides.
- Exact numbers: none
- Intended market state: flag
- Mechanism: Mast slope defines the resistance.
- Codability: EOD. Proxy: Mast slope and pivot list.

### SK-040 HTF count as breadth signal
- Type: breadth-model | Section: 34 | Lines: L1118-1130 | Doc delta: NEW
- Rule: Count of HTFs across the market: many during strong bull phases; falling count while the index stays high = divergence; very low count = no extreme momentum. Observational, no thresholds.
- Exact numbers: none
- Intended market state: bull phase
- Mechanism: Extreme-momentum participation.
- Codability: EOD. Proxy: Daily HTF scan count (criteria in the HTF rule).

### SK-041 Seven bullish reversal bases
- Type: setup | Section: 35 | Lines: L1134-1148 | Doc delta: NEW
- Rule: Seven structures: ascending triangle, symmetrical triangle, double bottom, triple bottom, rectangle, inverse head-and-shoulders, rounding bottom. Geometry encodes different supply/demand sequences.
- Exact numbers: none
- Intended market state: bottoming
- Mechanism: Different supply/demand sequences.
- Codability: discretionary. Proxy: Shape classifiers (no numeric rules in manual).

### SK-042 Ascending triangle: volume and timing
- Type: entry | Section: 36 | Lines: L1150-1179 | Doc delta: NEW
- Rule: Volume contracts on successive down legs; breakout on relatively higher volume. Prefer breakout around two-thirds of pattern length; breakouts near the apex are more failure-prone.
- Exact numbers: about two-thirds of pattern length
- Intended market state: bottoming
- Mechanism: Demand absorbs supply; late apex breaks fail more.
- Codability: EOD. Proxy: Pattern length in bars; breakout bar at about 2/3.

### SK-043 Symmetrical triangle
- Type: setup | Section: 37 | Lines: L1181-1206 | Doc delta: NEW
- Rule: Lower highs and higher lows with contracting volatility; volume contracts on down legs; expansion on breakout preferred; breakout too close to apex less attractive; more often continuation than reversal.
- Exact numbers: none
- Intended market state: balance
- Mechanism: Compression of two-sided supply and demand.
- Codability: EOD. Proxy: Distance to apex.

### SK-044 ACR prerequisites
- Type: setup | Section: 39 | Lines: L1233-1242 | Doc delta: NEW
- Rule: Confirmed early Stage 2; price above or around 50DMA and 200DMA; clear ascending channel; supporting trendline with at least two touch points.
- Exact numbers: >=2 touches; 50DMA; 200DMA
- Intended market state: early Stage 2
- Mechanism: Channel gives a repeatable support zone.
- Codability: EOD. Proxy: Channel fit on daily closes.

### SK-045 ACR entries and stop
- Type: entry | Section: 40 | Lines: L1244-1279 | Doc delta: NEW
- Rule: Anticipation: enter as price tests channel support, looking for lower wicks (smaller stop, more failed reversals). Confirmation: wait for a bullish reversal candle away from support (wider stop, more evidence). Stop about 0.5-1% below swing-low candle low; setup-specific, not a portfolio rule.
- Exact numbers: 0.5-1% below swing-low candle low
- Intended market state: channel support
- Mechanism: Support test vs confirmed reversal.
- Codability: EOD. Proxy: Touch tolerance unspecified.

### SK-046 ACR management
- Type: exit | Section: 41 | Lines: L1281-1297 | Doc delta: NEW
- Rule: At channel resistance: exit, partially exit, or hold if the long-term trend is intact. A later return to channel support can be an average-up for a winner. Do not sell the whole position at the top merely to rebuy lower. A channel break upward becomes BOB behaviour.
- Exact numbers: none
- Intended market state: channel top
- Mechanism: Partial de-risk plus re-entry at support.
- Codability: EOD. Proxy: Distance to channel top.

### SK-047 IPO index RS filter
- Type: market | Section: 43 | Lines: L1315-1329 | Doc delta: NEW
- Rule: Compare the IPO index with the broad market. If the IPO index / broad market ratio is rising, IPO base breakouts have a group tailwind.
- Exact numbers: none
- Intended market state: IPO group leadership
- Mechanism: Group relative strength applied to IPOs.
- Codability: EOD. Proxy: Ratio of IPO index to broad index (index not named).

### SK-048 IPO base shapes
- Type: setup | Section: 44 | Lines: L1331-1348 | Doc delta: NEW
- Rule: Shapes: flat, slightly sloped flat, ascending triangle, descending triangle, symmetrical triangle, inverse head-and-shoulders. Base length varies from days to years. Larger bases often move more; strong tailwinds can let small bases move a lot.
- Exact numbers: none
- Intended market state: post-listing base
- Mechanism: Group tailwind can dominate base size.
- Codability: discretionary. Proxy: Shape classifiers.

### SK-049 IPO two entry paths
- Type: entry | Section: 45 | Lines: L1350-1379 | Doc delta: NEW
- Rule: Path A: list, rise, base, break out -> normal base breakout at main pivot. Path B: list, fall, base, reverse -> cheat or low-cheat breakout inside a tight reversal area before the original IPO pivot is reclaimed.
- Exact numbers: none
- Intended market state: post-listing
- Mechanism: Path depends on whether listing trend was up or down.
- Codability: EOD. Proxy: IPO pivot level; reversal range.

### SK-050 IPO entry-day high breakout disfavoured
- Type: entry | Section: 120 | Lines: L2956-2967 | Doc delta: NEW
- Rule: An entry-day high breakout exists in IPO bases, but the manual says Prakash dislikes it.
- Exact numbers: none
- Intended market state: IPO listing
- Mechanism: Preference recorded; reason not stated.
- Codability: EOD. Proxy: Entry-day high.

### SK-051 Momentum Burst ingredients
- Type: setup | Section: 46-47 | Lines: L1383-1423 | Doc delta: NEW
- Rule: Eight ingredients: strong prior move; meaningful volume; proximity to 21EMA or 20SMA; volatility contraction; anticipatory early entry; tight initial stop; aggressive size enabled by tight risk; continued attempts while structure intact. Source is Prakash's observational interpretation of another trader, not guaranteed process.
- Exact numbers: 21EMA / 20SMA proximity (no percent band)
- Intended market state: early expansion
- Mechanism: Tight stop permits larger size for same risk.
- Codability: EOD. Proxy: Distance to 21EMA in percent (threshold unspecified).

### SK-052 Strong Start inside Momentum Burst
- Type: setup | Section: 48 | Lines: L1425-1437 | Doc delta: NEW
- Rule: Strong Start after a shakeout, an inside bar or tightness near a key MA is especially interesting. Strong Start is its own concept and must not be confused with Momentum Burst.
- Exact numbers: none
- Intended market state: early expansion
- Mechanism: Demand shock inside a compressed base.
- Codability: intraday. Proxy: Shakeout + inside-bar flags plus SS trigger.

### SK-053 Strong Start definition
- Type: setup | Section: 49 | Lines: L1441-1459 | Doc delta: NEW
- Rule: Unusually strong opening with meaningful volume. Practical form: early close above previous day's high plus unusually high early volume. Period: 1-minute or 5-minute.
- Exact numbers: close > previous-day high; 1 or 5 minute period; volume threshold varies
- Intended market state: overnight information
- Mechanism: Aggressive participants express new information immediately.
- Codability: intraday. Proxy: First-bar close vs prior high; first-bar volume vs average daily volume.

### SK-054 Strong Start is not an EP or catalyst
- Type: context | Section: 50, 178-179 | Lines: L1461-1480 | Doc delta: NEW
- Rule: A Strong Start can come from earnings, orders, news, management change, or unexplained demand. No Strong Start does not mean no catalyst; a Strong Start does not mean an important catalyst; meaningful events may produce delayed reactions.
- Exact numbers: none
- Intended market state: event context
- Mechanism: Price reveals information; scanner is not event detection.
- Codability: discretionary. Proxy: None.

### SK-055 Strong Start workflow filter
- Type: process | Section: 51 | Lines: L1482-1508 | Doc delta: NEW
- Rule: Scanner list (09:15-09:20) -> daily chart filter (flag, pullback, tightness, EP structure, leader) -> intraday structure -> enter only if a valid setup forms. Do not chase because the scanner fired.
- Exact numbers: 09:15-09:20 scan window
- Intended market state: all
- Mechanism: Scanner allocates attention, not entry.
- Codability: intraday. Proxy: Scanner -> daily filter -> intraday trigger.

### SK-056 First AVWAP bounce after Strong Start
- Type: entry | Section: 52 | Lines: L1510-1528 | Doc delta: NEW
- Rule: The first bounce after a Strong Start to AVWAP is particularly attractive; repeated bounces are less attractive (analogy: bounce 1 better than bounce 4). Source observation, not a statistical law.
- Exact numbers: first vs repeated
- Intended market state: post-Strong-Start pullback
- Mechanism: Demand is strongest at first test.
- Codability: intraday. Proxy: Bounce count since the Strong Start.

### SK-057 Strong Start first-minute volume example
- Type: setup | Section: 176 | Lines: L4364-4382 | Doc delta: NEW
- Rule: Example: first-minute volume about 10% of normal 20D/50D daily volume, or comparison with recent low-volume days. Spoken thresholds vary; production code must treat the threshold as configurable.
- Exact numbers: about 10% of 20D/50D daily volume (example)
- Intended market state: overnight information
- Mechanism: Unusual early volume.
- Codability: intraday. Proxy: First-minute volume / 20D average daily volume.

### SK-058 Scanner is attention allocation
- Type: process | Section: 177 | Lines: L4384-4412 | Doc delta: NEW
- Rule: The Strong Start scanner's value is attention allocation: it says what deserves immediate inspection, not what to buy. Pipeline: early strength -> early volume shock -> daily structure filter -> intraday entry.
- Exact numbers: none
- Intended market state: all
- Mechanism: Scanner ranks attention.
- Codability: intraday. Proxy: Pipeline stages as separate gates.

### SK-059 AVWAP reads control
- Type: context | Section: 53 | Lines: L1532-1547 | Doc delta: NEW
- Rule: Price above AVWAP: bulls from that anchor generally in control. Price below AVWAP: bears generally in control. A reference of positioning, not a complete signal.
- Exact numbers: none
- Intended market state: all
- Mechanism: Average cost of participants since the anchor.
- Codability: EOD. Proxy: Close vs AVWAP(anchor).

### SK-060 AVWAP anchors need a reason
- Type: setup | Section: 54 | Lines: L1549-1577 | Doc delta: NEW
- Rule: Anchor candidates: swing high, swing low, breakout candle, daily open, gap/event day, earnings candle, important pivot. Each anchor needs a reason; do not anchor randomly until the line fits the chart.
- Exact numbers: none
- Intended market state: all
- Mechanism: Anchor marks a meaningful participation event.
- Codability: EOD. Proxy: Anchor list from pivots and events.

### SK-061 AVWAP as support
- Type: entry | Section: 55 | Lines: L1579-1590 | Doc delta: NEW
- Rule: In strong stocks AVWAPs from important anchors repeatedly act as support. Useful for pullback anticipation, Strong Start bounces, confluence and positional re-entry.
- Exact numbers: none
- Intended market state: uptrend pullback
- Mechanism: Repeated defence of average cost.
- Codability: EOD. Proxy: Touch test on AVWAP.

### SK-062 AVWAP failure contributes to sell
- Type: exit | Section: 56 | Lines: L1592-1606 | Doc delta: NEW
- Rule: After a failure from below, an important AVWAP becomes resistance. A decisive failure of an important AVWAP can contribute to a sell decision.
- Exact numbers: 'decisive' unspecified
- Intended market state: breakdown
- Mechanism: Average-cost holders now underwater.
- Codability: EOD. Proxy: Close below AVWAP for N closes (N unspecified).

### SK-063 AVWAP squeeze
- Type: setup | Section: 57 | Lines: L1608-1626 | Doc delta: NEW
- Rule: Multiple AVWAPs from a swing high and a swing low compress price. A break out of the squeeze is a breakout / control-shift reference.
- Exact numbers: none
- Intended market state: compression
- Mechanism: Two participant groups compress price.
- Codability: EOD. Proxy: AVWAP spread.

### SK-064 Pullbacks need stronger support logic
- Type: process | Section: 58 | Lines: L1630-1640 | Doc delta: NEW
- Rule: Pullback trading is higher skill because you buy while price moves against you, so you need stronger confidence in the support logic.
- Exact numbers: none
- Intended market state: pullback
- Mechanism: Psychological difficulty.
- Codability: discretionary. Proxy: Confluence count.

### SK-065 Confluence of ten support sources
- Type: setup | Section: 59 | Lines: L1642-1665 | Doc delta: NEW
- Rule: Ten support sources: AVWAP from pivots; volume-profile high-volume zone; Supertrend; key MAs; prior pivot/breakout; Fibonacci retracement; middle/lower Bollinger band; bullish reversal candle, stop volume or hammer; gap boundaries; lower-timeframe consolidation. Several independent reasons at one price strengthen the case. No count threshold is given.
- Exact numbers: 10 sources; count threshold unspecified
- Intended market state: pullback
- Mechanism: Independent reasons identify the same area.
- Codability: EOD. Proxy: Count of sources touching the zone.

### SK-066 Pullback decision tree
- Type: entry | Section: 60 | Lines: L1667-1693 | Doc delta: NEW
- Rule: Strong stock? If no, pass. Pullback into logical support? If no, wait. Confluence weak: require more confirmation. Confluence strong: PBA (anticipation, tight risk) or PBC (confirmation, higher evidence).
- Exact numbers: none
- Intended market state: pullback
- Mechanism: Ordered gates for pullback entry.
- Codability: EOD. Proxy: Decision tree as rules.

### SK-067 Five breakout confirmations
- Type: entry | Section: 61 | Lines: L1697-1711 | Doc delta: NEW
- Rule: Five confirmation signals: pivot-high breakout; AVWAP breakout; 4-day EMA-of-high breakout; Supertrend breakout; Bollinger breakout after contraction. Each trades entry efficiency for evidence; none guarantees follow-through.
- Exact numbers: none
- Intended market state: breakout
- Mechanism: Evidence bought with price.
- Codability: EOD. Proxy: Per-signal rule.

### SK-068 Pivot-high confirmation
- Type: entry | Section: 62 | Lines: L1713-1719 | Doc delta: NEW
- Rule: Close above the prior pivot high = new higher high or continuation. Cleanest structure-based confirmation.
- Exact numbers: none
- Intended market state: breakout
- Mechanism: Structural break.
- Codability: EOD. Proxy: Close > prior pivot high.

### SK-069 AVWAP breakout confirmation
- Type: entry | Section: 63 | Lines: L1721-1733 | Doc delta: NEW
- Rule: Anchor AVWAP to the recent swing high, base high or a meaningful event. Price reclaiming and holding above signals a control shift. Source likes this on smaller flag breakouts.
- Exact numbers: 'holding' duration unspecified
- Intended market state: flag breakout
- Mechanism: Control shift on anchored average cost.
- Codability: EOD. Proxy: Anchored AVWAP reclaim and hold.

### SK-070 4-day EMA of highs breakout
- Type: entry | Section: 64 | Lines: L1735-1741 | Doc delta: NEW
- Rule: A short moving average of highs (4-day) acts as a dynamic flag boundary. Breakout above it confirms renewed expansion.
- Exact numbers: 4-day
- Intended market state: flag
- Mechanism: Dynamic flag boundary.
- Codability: EOD. Proxy: EMA(high,4) crossover.

### SK-071 Supertrend confirmation
- Type: entry | Section: 65 | Lines: L1743-1756 | Doc delta: NEW
- Rule: Presets 10/2 and 10/3; settings are personal. Close above the chosen Supertrend is confirmation.
- Exact numbers: 10/2; 10/3
- Intended market state: breakout
- Mechanism: Trailing volatility band.
- Codability: EOD. Proxy: Supertrend(10,2 or 3) close cross.

### SK-072 Bollinger breakout after contraction
- Type: entry | Section: 66 | Lines: L1758-1774 | Doc delta: NEW
- Rule: Use 10/2 Bollinger. Requirement: bands first contract. Attractive when BB width / contraction is below about 10%. Price crossing the upper band alone is insufficient.
- Exact numbers: 10/2; width/contraction under about 10%
- Intended market state: contraction then break
- Mechanism: Break from compressed volatility.
- Codability: EOD. Proxy: BB width percentile; width definition unspecified.

### SK-073 Tandem inside bar definition
- Type: setup | Section: 67 | Lines: L1778-1790 | Doc delta: NEW
- Rule: Two consecutive inside bars inside a larger consolidation (mother bar, IB1, IB2). Seeks compression inside a constructive context.
- Exact numbers: none
- Intended market state: consolidation in uptrend
- Mechanism: Nested compression.
- Codability: EOD. Proxy: IB1 and IB2 high <= mother high and low >= mother low.

### SK-074 TIB setup conditions and tightness numbers
- Type: setup | Section: 68 | Lines: L1792-1814 | Doc delta: NEW
- Rule: Conditions: in a flag or right side of a big base; prior uptrend; contracting volatility and drying volume; recent tightness; two consecutive inside bars; inside bars small. Tightness (any one): 5-day tightness under 5%, or recent IB range under 3%, or recent IB range under ATR(10). IB range under 5%, best under 2-3%.
- Exact numbers: 5-day tightness <5%; IB range <3% or <ATR(10); IB range <5%, best <2-3%
- Intended market state: flag or right side of base
- Mechanism: Low-range pair with volatility contraction.
- Codability: EOD. Proxy: As stated; 'recent' window and 5-day definition unspecified.

### SK-075 TIB context filters
- Type: market | Section: 69 | Lines: L1816-1824 | Doc delta: NEW
- Rule: Filters: high stock RS (example above 80); strong RS group; long trading only when breadth indicates an uptrend.
- Exact numbers: RS > 80 (example)
- Intended market state: uptrend breadth
- Mechanism: Quality and tailwind filters.
- Codability: EOD. Proxy: RS percentile; group RS; breadth state.

### SK-076 TIB entry and stop
- Type: entry | Section: 70 | Lines: L1826-1842 | Doc delta: NEW
- Rule: Entry: break above the recent inside-bar high. Stop: about 0.5% below the inside-bar low. Size must still respect maximum portfolio risk.
- Exact numbers: about 0.5% below IB low
- Intended market state: breakout of IB
- Mechanism: Tight stop from compression.
- Codability: intraday. Proxy: IB high trigger; IB low x 0.995 stop.

### SK-077 TIB sell system
- Type: exit | Section: 71 | Lines: L1844-1861 | Doc delta: NEW
- Rule: Published example: sell 50% at 2R or more; trail the remaining 50%. Trail options: Supertrend 10/3 on 25-minute; recent 25-minute swing low; key short-term MAs. Complete example, not a universal template.
- Exact numbers: 50% at >=2R; Supertrend 10/3 on 25-min
- Intended market state: profitable
- Mechanism: Partial locks gains; runner trails.
- Codability: intraday. Proxy: As stated.

### SK-078 Tandem low range pattern
- Type: setup | Section: 72 | Lines: L1865-1879 | Doc delta: NEW
- Rule: Two consecutive unusually small-range candles (need not be inside bars). Trigger above the combined high.
- Exact numbers: none
- Intended market state: compression
- Mechanism: Broader search than strict TIB.
- Codability: EOD. Proxy: Range percentile per bar.

### SK-079 TLR range is relative
- Type: setup | Section: 73 | Lines: L1881-1897 | Doc delta: NEW
- Rule: Do not blindly use 2-3% across all stocks. Use range % together with range / ATR; a high-ATR stock can print a larger percent bar that is still tight relative to itself.
- Exact numbers: 2-3% rejected as universal
- Intended market state: all
- Mechanism: Normalises range per stock.
- Codability: EOD. Proxy: range % and range/ATR.

### SK-080 TLR rejection filters
- Type: setup | Section: 74 | Lines: L1899-1911 | Doc delta: NEW
- Rule: Reject low-range pairs when: stock below important MAs; trend structurally weak; setup excessively extended; liquidity or ADR does not fit strategy; no logical higher-timeframe structure. Tightness does not rescue a bad stock.
- Exact numbers: none (extension and ADR fit unspecified)
- Intended market state: all
- Mechanism: Context gates on tightness.
- Codability: EOD. Proxy: MA position; extension measure unspecified.

### SK-081 BBB purpose
- Type: process | Section: 75 | Lines: L1915-1921 | Doc delta: NEW
- Rule: BBB is a systemised late-day approach that finds high-RS stocks in a low-risk pre-breakout state. Designed for traders who cannot watch the market all day.
- Exact numbers: none
- Intended market state: uptrend
- Mechanism: Scan at end of session.
- Codability: EOD. Proxy: End-of-day scan.

### SK-082 BBB selection and scan time
- Type: time | Section: 76 | Lines: L1923-1965 | Doc delta: NEW
- Rule: Long-only when breadth and trend are positive. High RS: Homma/Mswing RS above zero, preferably above 0.5 or 1, ideally top-ranked. Scan near end of session, about 3:20-3:25 PM onward.
- Exact numbers: RS > 0 (prefer > 0.5 or 1); scan 15:20 onward
- Intended market state: positive breadth
- Mechanism: Late scan finds pre-breakout names.
- Codability: EOD. Proxy: Homma/Mswing RS definition unspecified; any RS stand-in must be flagged.

### SK-083 BBB sizing sample
- Type: sizing | Section: 76 | Lines: L1923-1965 | Doc delta: NEW
- Rule: A sample system uses about 10% nominal position, up to about 10 names. Not an instruction to override risk-based sizing.
- Exact numbers: about 10% nominal; about 10 names
- Intended market state: all
- Mechanism: Sample portfolio construction.
- Codability: EOD. Proxy: Portfolio cap.

### SK-084 BBB stop
- Type: stop | Section: 76 | Lines: L1923-1965 | Doc delta: NEW
- Rule: Stop below day low, or about 0.5% below day low, or below a logical 25-minute swing low.
- Exact numbers: about 0.5% below day low
- Intended market state: all
- Mechanism: Day-low invalidation.
- Codability: intraday. Proxy: Day low; 25-min swing low.

### SK-085 BBB de-risk goal at 2R
- Type: exit | Section: 77 | Lines: L1967-1983 | Doc delta: NEW
- Rule: First objective: move the trade into the no-loss column. Example: at 2R, raise stop to protect gains, or sell half and trail the rest more loosely.
- Exact numbers: 2R
- Intended market state: profitable
- Mechanism: Converts risk to a free runner.
- Codability: EOD. Proxy: R multiple from entry and stop.

### SK-086 Low risk means close, logical invalidation
- Type: context | Section: 78 | Lines: L1987-2003 | Doc delta: NEW
- Rule: Low risk means the invalidation is close and logical, not high probability. A low-risk trade can fail immediately.
- Exact numbers: none
- Intended market state: all
- Mechanism: Geometry, not probability.
- Codability: discretionary. Proxy: None.

### SK-087 First pullback after major breakout
- Type: setup | Section: 79, 180 | Lines: L2005-2028 | Doc delta: NEW
- Rule: The first consolidation or pullback after a large base breakout is often particularly low risk: new trend starting, stop close to new structural pivot. Later pullbacks carry more accumulated supply and maturity risk.
- Exact numbers: none
- Intended market state: post-breakout
- Mechanism: Fresh trend, fewer trapped holders.
- Codability: EOD. Proxy: Index of pullback since breakout.

### SK-088 Shakeout definition (three conditions)
- Type: setup | Section: 80 | Lines: L2032-2051 | Doc delta: REFINE
- Rule: A shakeout requires: (1) price breaks an important level; (2) the break is quickly negated; (3) price returns back through the level. Important levels: established range, prior swing low, gap boundary, respected MA. A wick entirely inside an unimportant range is not a shakeout.
- Exact numbers: negation speed unspecified
- Intended market state: support test
- Mechanism: Stops below the level are triggered and reclaimed.
- Codability: EOD. Proxy: Break below level, reclaim within N bars (N unspecified).
- Doc delta note: Doc Tier 3 'Flush-and-Reclaim' matches the concept. Doc adds expanding volume on reclaim and a single-print tail; the manual states neither.

### SK-089 Shakeout candle families
- Type: setup | Section: 82 | Lines: L2070-2095 | Doc delta: NEW
- Rule: Single candle: hammer or bullish pin with tail at least about 3x body, or tail over about 4-6%. Two candle: bullish tweezers or bullish engulfing. Three candle: morning-star style.
- Exact numbers: tail >= about 3x body; tail > about 4-6%
- Intended market state: support
- Mechanism: Rejection candles at the level.
- Codability: EOD. Proxy: Tail/body ratio; tail percent of price.
- Doc delta note: Only multi-bar candle content in this manual. Doc Tier 3 'Sakata Goho' multi-bar psychology is not in the manual.

### SK-090 Shakeout mechanism is not testable
- Type: context | Section: 83 | Lines: L2097-2114 | Doc delta: REFINE
- Rule: Stops cluster below pivots; a break activates liquidity; larger buyers reverse price. Prakash says the institutional-intent story is not testable by him. Price behaviour is observable; intent is inference.
- Exact numbers: none
- Intended market state: all
- Mechanism: Liquidity narrative; unverified.
- Codability: discretionary. Proxy: None.
- Doc delta note: Doc asserts stop-clusters accumulate after 3-5 tests as fact. The manual disclaims intent; the 3-5 test count is not in the manual.

### SK-091 Loss-recovery asymmetry
- Type: sizing | Section: 84 | Lines: L2118-2132 | Doc delta: NEW
- Rule: Gain needed to recover: 10% loss -> 11.1%; 20% -> 25%; 50% -> 100%; 90% -> 900%. Arithmetic verified: gain = 1/(1-L) - 1.
- Exact numbers: 10/20/50/90% table
- Intended market state: all
- Mechanism: Asymmetry of losses.
- Codability: EOD. Proxy: Arithmetic.

### SK-092 Four-quadrant objective order
- Type: process | Section: 85 | Lines: L2134-2159 | Doc delta: NEW
- Rule: Sequential objectives: 1) eliminate big losses; 2) reduce small losses; 3) retain small gains; 4) allow big gains.
- Exact numbers: none
- Intended market state: all
- Mechanism: Priority of loss control.
- Codability: discretionary. Proxy: Outcome ranking.

### SK-093 Risk per trade cap
- Type: sizing | Section: 86 | Lines: L2161-2173 | Doc delta: NEW
- Rule: Avoid risking more than roughly 1-2% of portfolio on one trade. Beginners risk under 1%. One transcript value of 4.5% is an ASR-damaged sentence and is not authoritative.
- Exact numbers: 1-2% max; beginners under 1%
- Intended market state: all
- Mechanism: Survival across repetitions.
- Codability: EOD. Proxy: Portfolio risk per trade.

### SK-094 Risk-constant sizing formula
- Type: sizing | Section: 87, 158 | Lines: L2175-2204 | Doc delta: NEW
- Rule: Shares = (Equity x r) / |Entry - Stop|. Example: account Rs 10,00,000, risk 1%, entry Rs 100, stop Rs 95 gives 2,000 shares and Rs 2,00,000 position. Final: shares = floor(E x r / |P-S|), then check liquidity, concentration, circuit risk and position cap.
- Exact numbers: r about 1-2%; example 2,000 shares
- Intended market state: all
- Mechanism: Constant rupee risk per trade.
- Codability: intraday. Proxy: Formula.

### SK-095 Size-constant alternative
- Type: sizing | Section: 88 | Lines: L2206-2226 | Doc delta: NEW
- Rule: Fixed percent per position (example: 10 positions at 10% each). Rupee risk then varies with stop width. Both frameworks are presented as valid; know which variable is held constant.
- Exact numbers: 10% per position (example)
- Intended market state: all
- Mechanism: Simpler portfolio construction.
- Codability: EOD. Proxy: Parameter.

### SK-096 Stop width and share count are linked
- Type: sizing | Section: 89 | Lines: L2228-2244 | Doc delta: NEW
- Rule: Tighter stop -> more shares for the same portfolio risk. Wider stop -> fewer shares. A better entry raises account impact without raising portfolio risk.
- Exact numbers: none
- Intended market state: all
- Mechanism: Entry quality buys size.
- Codability: EOD. Proxy: Formula.

### SK-097 Stop location styles
- Type: stop | Section: 90 | Lines: L2246-2263 | Doc delta: NEW
- Rule: Stop styles: below day low; below inside-bar low; below swing low; below channel reversal low; below structural pivot; Supertrend; moving-average or trend break; tighter intraday swing. Governing principle: the stop is where the immediate thesis is invalid, within portfolio risk.
- Exact numbers: none
- Intended market state: all
- Mechanism: Stop = thesis invalidation.
- Codability: EOD. Proxy: Per-setup mapping.

### SK-098 De-risk arithmetic: minimum partial
- Type: exit | Section: 91-92 | Lines: L2267-2309 | Doc delta: NEW
- Rule: Initial max risk = (Entry - Stop) x shares. Sell fraction x at m R so that profit offsets a full 1R loss on the remainder: x = 1/(m+1). Table: 0.5R 66.67%; 1R 50%; 2R 33.33%; 3R 25%; 4R 20%. Arithmetic verified.
- Exact numbers: 0.5R 66.67%; 1R 50%; 2R 33.33%; 3R 25%; 4R 20%
- Intended market state: profitable
- Mechanism: Partial sale neutralises the original stop on the remainder.
- Codability: intraday. Proxy: Exact formula.

### SK-099 De-risk cost
- Type: exit | Section: 93 | Lines: L2311-2321 | Doc delta: NEW
- Rule: Selling half at 2R on an eventual 10R winner reduces final profit. That is the cost of reducing downside, a trade-off the trader chooses.
- Exact numbers: none
- Intended market state: profitable
- Mechanism: Insurance premium.
- Codability: EOD. Proxy: None.

### SK-100 Progressive exposure template
- Type: sizing | Section: 94 | Lines: L2323-2355 | Doc delta: NEW
- Rule: Example: max positions 5; risk per position 0.5%; max theoretical risk 2.5%. Open 2, de-risk them, open the next 2, de-risk, expand. Market feedback finances more exposure. Numbers are examples.
- Exact numbers: 5 positions; 0.5%; 2.5%; batches of 2
- Intended market state: unproven bounce
- Mechanism: Exposure is released by evidence.
- Codability: EOD. Proxy: Parameters.

### SK-101 Two de-risk methods
- Type: exit | Section: 95 | Lines: L2357-2375 | Doc delta: NEW
- Rule: Raise stop above entry once a new valid pivot forms, when technically justified. Or sell partials, e.g. half at about 2-3R. If the technical stop cannot yet move above cost, seek a new level that reduces the original risk.
- Exact numbers: half at about 2-3R
- Intended market state: profitable
- Mechanism: Raise stop or sell partial.
- Codability: EOD. Proxy: Pivot formation test.

### SK-102 De-risk depends on market context
- Type: exit | Section: 124 | Lines: L3025-3037 | Doc delta: NEW
- Rule: In a strong bull market with an excellent entry, avoid strangling the winner. In uncertain conditions, de-risk faster. Progressive exposure is useful when the bounce is not yet proven.
- Exact numbers: none
- Intended market state: bull vs uncertain
- Mechanism: Market context sets de-risk speed.
- Codability: EOD. Proxy: Money state.

### SK-103 Squat definition
- Type: process | Section: 96 | Lines: L2379-2396 | Doc delta: NEW
- Rule: On entry day: stop hit = loss; follow-through = profit; price below entry but above stop = squat. A squat is uncomfortable because the trade has neither failed nor validated.
- Exact numbers: none
- Intended market state: entry day
- Mechanism: Three-path outcome.
- Codability: EOD. Proxy: Close vs entry and stop.

### SK-104 Three squat responses
- Type: exit | Section: 97 | Lines: L2398-2408 | Doc delta: NEW
- Rule: Responses: do nothing (keep plan); sell partial (reduce open risk); sell full (take small loss, re-evaluate). Choice set by market context.
- Exact numbers: none
- Intended market state: squat
- Mechanism: Reduce or hold.
- Codability: discretionary. Proxy: Policy.

### SK-105 Squat response by market context
- Type: market | Section: 98 | Lines: L2410-2432 | Doc delta: NEW
- Rule: Raging bull: trust the original stop more readily. Dicey or momentum falling: partial reduction may be sensible. Recent trades failing: reduce aggressively or exit fully. Bear market: why initiate the long at all?
- Exact numbers: none
- Intended market state: bull / dicey / failing / bear
- Mechanism: Context as a risk input.
- Codability: EOD. Proxy: Money state plus recent win/loss.

### SK-106 Squat manager numbers
- Type: exit | Section: 134 | Lines: L3265-3296 | Doc delta: NEW
- Rule: Squat in easy money with rising momentum: follow original stop; alternative: reduce 25-50% if personal policy requires. Squat in hard money, momentum falling, 3 recent failures: reduce or exit. Suggestion must come from explicit deterministic policy, not opinion.
- Exact numbers: reduce 25-50%; 3 failures
- Intended market state: squat
- Mechanism: Policy keyed to market and trade history.
- Codability: EOD. Proxy: Money state + momentum + failure count.

### SK-107 Sell system must exist before entry
- Type: process | Section: 99 | Lines: L2436-2444 | Doc delta: NEW
- Rule: A sell system is mandatory and designed before entry. Beginner problem: knowing how to enter but not how to exit (Abhimanyu Syndrome).
- Exact numbers: none
- Intended market state: all
- Mechanism: Pre-commitment against greed and regret.
- Codability: discretionary. Proxy: Exit policy fixed at entry.

### SK-108 Three sell systems and fixed-R ladder
- Type: exit | Section: 100 | Lines: L2446-2485 | Doc delta: NEW
- Rule: Sell into strength: swing, monetise the burst. Sell into weakness: hold while HH/HL intact; exit when uptrend breaks; positional. Fixed R (example with 5% initial risk): 1R = +5%, 1.5R = +7.5%, 2R = +10%, 3R = +15%. Which R depends on market, personal stats and portfolio risk.
- Exact numbers: 1R=+5%, 1.5R=+7.5%, 2R=+10%, 3R=+15% (example, initial risk 5%)
- Intended market state: all
- Mechanism: Three exit families.
- Codability: EOD. Proxy: Parameter.

### SK-109 Hybrid sell
- Type: exit | Section: 101 | Lines: L2487-2506 | Doc delta: NEW
- Rule: Example hybrid: 50% sell into strength, 50% trail for a larger move. Combines immediate de-risking with retained exposure.
- Exact numbers: 50 / 50
- Intended market state: profitable
- Mechanism: Partial plus runner.
- Codability: EOD. Proxy: Parameter.

### SK-110 Time stops are conditional
- Type: time | Section: 102 | Lines: L2508-2535 | Doc delta: NEW
- Rule: A time exit can be valid when there is no follow-through, but there is no rigid calendar count. If the setup deteriorated: exit. If still constructive: wait. Price action and supply-demand override a fixed count.
- Exact numbers: no fixed count
- Intended market state: no follow-through
- Mechanism: Dead capital vs early exit.
- Codability: EOD. Proxy: Setup-deterioration test.

### SK-111 Sell-on-strength suitability
- Type: exit | Section: 103, 125 | Lines: L2539-2559 | Doc delta: REFINE
- Rule: Suits: swing trader; meaningful size; choppy or pullback-prone market; ability to re-enter; sufficiently extended position; willingness to trade actively. Less suitable: small positions where partials are meaningless; long-term positional trades; traders unable to re-enter; trends where early reduction destroys the edge. Later sections: positional traders may be better off not doing it; pullback traders find it easier.
- Exact numbers: none
- Intended market state: choppy / extended
- Mechanism: Matches sell-on-strength to style and size.
- Codability: discretionary. Proxy: Style flag.
- Doc delta note: Section 100 says sell-into-strength is best aligned with swing trading; section 125 makes it conditional. Doc did not cover this rule.

### SK-112 About 10% size minimum for partials
- Type: sizing | Section: 104 | Lines: L2561-2571 | Doc delta: NEW
- Rule: Practical minimum where partial selling begins to matter: about 10% position size, not a universal law. If the remaining position becomes too small to matter, partial selling defeats the reason for holding.
- Exact numbers: about 10%
- Intended market state: all
- Mechanism: Partial needs meaningful size.
- Codability: EOD. Proxy: Position percent of equity.

### SK-113 Stop volume: late upswing only
- Type: exit | Section: 105 | Lines: L2573-2585 | Doc delta: NEW
- Rule: Stop volume (very large bullish volume) flags potential exhaustion only late in an upswing when the move is mature or extended. A very large volume bar early in a fresh breakout is not automatically exhaustion. Context before candle.
- Exact numbers: volume multiple unspecified
- Intended market state: mature upswing
- Mechanism: Exhaustion appears late.
- Codability: EOD. Proxy: Volume rank and extension measure (both unspecified).

### SK-114 Overextended indicator concept
- Type: exit | Section: 106 | Lines: L2587-2606 | Doc delta: NEW
- Rule: The overextended indicator estimates when pullback probability is elevated enough to consider de-risking partially, on average. It is not a guaranteed top.
- Exact numbers: formula not in manual
- Intended market state: extended
- Mechanism: Elevated pullback probability.
- Codability: discretionary. Proxy: Unspecified.

### SK-115 Structure-based trail
- Type: exit | Section: 107 | Lines: L2610-2646 | Doc delta: NEW
- Rule: Entry -> new high -> pullback forms higher low -> new high confirms -> raise stop below the prior higher low -> repeat. Small initial risk can become a 10R or 20R trend without a target.
- Exact numbers: 10R-20R illustrative
- Intended market state: trend
- Mechanism: Stop follows the higher-low sequence.
- Codability: EOD. Proxy: Pivot-low trail.

### SK-116 Swing vs positional management split
- Type: process | Section: 108 | Lines: L2648-2667 | Doc delta: NEW
- Rule: Swing: enter full intended size, de-risk sooner, sell strength, tighter structure. Positional: build in chunks, tolerate wider swings, progressive exposure, sell weakness, trail longer structure. Do not mix entry and exit styles without understanding consequences.
- Exact numbers: none
- Intended market state: all
- Mechanism: Style consistency.
- Codability: discretionary. Proxy: Style flag.

### SK-117 FOMO is greed; predefine qualification
- Type: process | Section: 109 | Lines: L2671-2691 | Doc delta: NEW
- Rule: FOMO is fear that someone else gets the gain. Typical FOMO behaviours: chase after extension, abandon plan, enter outside the system, add size because the stock moved, switch methods midstream. Fix: a system defining qualification in advance.
- Exact numbers: none
- Intended market state: all
- Mechanism: Pre-defined rules replace in-trade judgement.
- Codability: discretionary. Proxy: None.

### SK-118 Deep dive before trusting a setup
- Type: process | Section: 110 | Lines: L2693-2715 | Doc delta: NEW
- Rule: Sequence: rule, then hundreds of examples, then variation and failure, then pattern recognition, then execution without reassurance.
- Exact numbers: 'hundreds' of examples (qualitative)
- Intended market state: all
- Mechanism: Deliberate practice.
- Codability: discretionary. Proxy: None.

### SK-119 Track core statistics
- Type: process | Section: 111, 166 | Lines: L2717-2734 | Doc delta: NEW
- Rule: Track: win rate or batting average; average gain; average loss; portfolio impact; holding period; risk per trade; average holding time. Three losses in ten trades do not prove failure.
- Exact numbers: 30% loss-rate example (3 of 10)
- Intended market state: all
- Mechanism: Stabilises decisions in losing streaks.
- Codability: EOD. Proxy: Trade journal.

### SK-120 Portfolio impact over R
- Type: sizing | Section: 112, 169 | Lines: L2736-2754 | Doc delta: NEW
- Rule: Track trade R, position size and portfolio contribution together. Approximation: portfolio impact % = allocation % x trade return %. Example: 20% allocation x 30% gain = +6% portfolio.
- Exact numbers: 20% x 30% = 6% (arithmetic verified)
- Intended market state: all
- Mechanism: Size times return drives account impact.
- Codability: EOD. Proxy: Formula.

### SK-121 Expectancy formula
- Type: process | Section: 167 | Lines: L4172-4194 | Doc delta: NEW
- Rule: Expectancy = W x AW - L x AL, with L = 1 - W. High win rate can still lose money; low win rate can still make money.
- Exact numbers: none
- Intended market state: all
- Mechanism: Probability times magnitude.
- Codability: EOD. Proxy: Journal statistics.

### SK-122 Absolute magnitude matters
- Type: process | Section: 168 | Lines: L4196-4222 | Doc delta: NEW
- Rule: Two systems can both have 2:1 average gain to loss: A (4% win, 2% loss) and B (54% win, 27% loss). Their volatility and compounding differ. Win rate, size and portfolio contribution also matter.
- Exact numbers: A 4%/2%; B 54%/27%; both 2:1 (arithmetic verified)
- Intended market state: all
- Mechanism: Magnitude and volatility, not ratio alone.
- Codability: EOD. Proxy: Journal statistics.

### SK-123 Losing-streak diagnosis
- Type: process | Section: 170 | Lines: L4251-4267 | Doc delta: NEW
- Rule: Diagnose a losing streak with the journal: normal variance, execution deterioration, or market-condition change. Example: 60% historical win rate does not imply failure after several losses.
- Exact numbers: 60% win-rate example
- Intended market state: losing streak
- Mechanism: Separates variance from drift.
- Codability: EOD. Proxy: Trade journal.

### SK-124 Easy money state
- Type: market | Section: 171 | Lines: L4271-4291 | Doc delta: NEW
- Rule: Conditions: uptrend; breadth above chosen threshold and rising; momentum expanding; leading groups broadening; setups following through. Behaviour: more aggression; more squat tolerance; more willingness to hold; slower de-risking.
- Exact numbers: threshold unspecified
- Intended market state: EASY
- Mechanism: Breadth and momentum both support longs.
- Codability: EOD. Proxy: Money state rule.

### SK-125 Hard money: above threshold but falling
- Type: market | Section: 172 | Lines: L4293-4305 | Doc delta: NEW
- Rule: Market still technically healthy but internal momentum weakening. Behaviour: avoid chasing; favour low-risk pullbacks; de-risk extended swing trades; reduce new simultaneous risk; watch for stop-volume exhaustion.
- Exact numbers: none
- Intended market state: HARD (above, falling)
- Mechanism: Momentum fading while price holds.
- Codability: EOD. Proxy: Money state rule.

### SK-126 Hard money: below threshold but rising
- Type: market | Section: 173 | Lines: L4307-4325 | Doc delta: NEW
- Rule: Early recovery: breadth still weak but direction improving. This is the progressive-exposure zone (toe-in, progressive risk). Do not assume full bull; do not stay frozen if leaders are already acting well.
- Exact numbers: none
- Intended market state: HARD (below, rising)
- Mechanism: Direction turns before level.
- Codability: EOD. Proxy: Money state rule.

### SK-127 No money: go fishing (long-only)
- Type: market | Section: 174 | Lines: L4327-4341 | Doc delta: CONTRADICT
- Rule: Breadth below threshold and falling: long-only approach is GO FISHING, meaning no new long initiation. Described as strategy alignment, not laziness.
- Exact numbers: none
- Intended market state: NO MONEY
- Mechanism: No long edge when breadth is falling and below threshold.
- Codability: EOD. Proxy: Money state rule.
- Doc delta note: Doc Tier 3 says it operates in All Regimes. Cross-teacher: Umang says IPO, EP and high-RS names can work in a broad red market.

### SK-128 Own trades as a breadth sensor
- Type: market | Section: 175 | Lines: L4343-4360 | Doc delta: NEW
- Rule: If several valid setups trigger, many squat, stops cluster and few become risk-free, the portfolio is signalling a poor environment. Live trades are a breadth sensor.
- Exact numbers: none
- Intended market state: poor environment
- Mechanism: Realised outcomes reveal the market.
- Codability: discretionary. Proxy: Squat rate; stop cluster count (journal).

### SK-129 Moving-average pullback references
- Type: setup | Section: 181 | Lines: L4477-4503 | Doc delta: NEW
- Rule: Common references: 10 SMA/EMA, 21 EMA, 50 DMA. The MA is not the setup. Setup = strong stock + respected trend + pullback + support behaviour + low-risk trigger.
- Exact numbers: 10 SMA/EMA; 21 EMA; 50 DMA
- Intended market state: pullback
- Mechanism: MA as support reference only.
- Codability: EOD. Proxy: MA distance and behaviour tests.

### SK-130 Support must produce demand
- Type: entry | Section: 182 | Lines: L4505-4521 | Doc delta: NEW
- Rule: A chart line is not enough. Evidence: lower tail; low-volume drift; tight base; reversal candle; AVWAP defence; PBC; Strong Start the following session. Support is meaningful only if buyers respond.
- Exact numbers: none
- Intended market state: pullback
- Mechanism: Observed buyer response.
- Codability: intraday. Proxy: Reversal-candle and volume tests.

### SK-131 Three questions before selling strength
- Type: exit | Section: 184 | Lines: L4542-4552 | Doc delta: NEW
- Rule: 1) Is the move extended? 2) Is the market likely to pull back? 3) Can I re-enter efficiently? If the answer to 3 is no, selling strength becomes more expensive.
- Exact numbers: none
- Intended market state: extended
- Mechanism: Re-entry capability gates the sale.
- Codability: discretionary. Proxy: Re-entry skill flag.

### SK-132 Swing trader sell matrix
- Type: exit | Section: 185 | Lines: L4554-4576 | Doc delta: NEW
- Rule: If position large: no -> partial may not matter. If yes: if move extended: no -> hold; yes -> if market pullback risk high: yes -> sell partial; no -> trail.
- Exact numbers: 'large' and 'extended' unspecified
- Intended market state: extended, large
- Mechanism: Decision matrix.
- Codability: EOD. Proxy: Size threshold; extension measure (unspecified).

### SK-133 Positional trader sell matrix
- Type: exit | Section: 186 | Lines: L4578-4590 | Doc delta: NEW
- Rule: If primary thesis intact: avoid over-managing. If not: reduce or exit. A 4% market pullback can be noise to a positional trade whose structural stop is much lower.
- Exact numbers: 4% (illustrative)
- Intended market state: positional
- Mechanism: Thesis, not price noise, governs.
- Codability: EOD. Proxy: Thesis test.

### SK-134 Pullback traders sell strength more easily
- Type: process | Section: 187 | Lines: L4592-4610 | Doc delta: NEW
- Rule: A pullback trader is already comfortable buying weakness, so sell extended strength then rebuy support can fit. A breakout-only trader may sell and be unable to rebuy lower.
- Exact numbers: none
- Intended market state: all
- Mechanism: Style fit for partial-sell and rebuy.
- Codability: discretionary. Proxy: Style flag.

### SK-135 Error taxonomy
- Type: process | Section: 188-194 | Lines: L4614-4649 | Doc delta: NEW
- Rule: Six categories: market error (aggressive in a no-money environment); stock-selection error (laggard traded because the pattern looked good); setup error (noise labelled as setup); entry error (chased beyond pivot, stop inefficient); sizing error (portfolio risk excessive); management error (positional winner sold on a swing rule); psychological error (system abandoned). Losing trade is not automatically a trading error; winning trade is not automatically good process.
- Exact numbers: none
- Intended market state: all
- Mechanism: Separates outcome from process.
- Codability: discretionary. Proxy: Post-trade tag.

### SK-136 Engine output discipline
- Type: process | Section: 196-200 | Lines: L4674-4803 | Doc delta: NEW
- Rule: Do not invent values when data is unavailable. money_state must come from explicit deterministic rules. Deterministic code controls stop, size, de-risk math, portfolio heat, circuit and liquidity gates and exit execution. AI may help with structure recognition, analogue retrieval, RS acceleration, setup ranking and event interpretation.
- Exact numbers: none
- Intended market state: all
- Mechanism: Keeps risk math deterministic.
- Codability: intraday. Proxy: Code gates; no LLM opinion in risk fields.

### SK-137 Market state before setup detection
- Type: process | Section: 129 | Lines: L3113-3161 | Doc delta: NEW
- Rule: A Homma-inspired engine should not start with setup detection. It computes market, sector, stock RS, stage, setup, entry, risk and management state in that order.
- Exact numbers: none
- Intended market state: all
- Mechanism: Environment first.
- Codability: intraday. Proxy: State object pipeline.

### SK-138 No single breadth metric sets state; rising beats level
- Type: breadth-model | Section: 130, 136 | Lines: L3163-3184 | Doc delta: REFINE
- Rule: Never let one breadth metric dictate the state alone. A rising breadth threshold is stronger than the threshold alone. Use timeframe-matched breadth.
- Exact numbers: none
- Intended market state: all
- Mechanism: Composite state reduces single-metric error.
- Codability: EOD. Proxy: Composite of breadth and slope.
- Doc delta note: Conflicts with Umang section 80/78 where MBI can be the primary timing rule.

### SK-139 Low-risk ranking is not a formula
- Type: process | Section: 131 | Lines: L3186-3216 | Doc delta: NEW
- Rule: Rank candidates by strong stock x right stage x logical location x tightness x stop efficiency. This is not a literal multiplicative formula unless validated. Output must explain why the trade is low risk.
- Exact numbers: none
- Intended market state: all
- Mechanism: Explanatory ranking.
- Codability: discretionary. Proxy: Explanation list.

### SK-140 Sell-system selector
- Type: exit | Section: 135 | Lines: L3298-3321 | Doc delta: NEW
- Rule: Swing: sell strength, fixed R or tight trail. Positional: sell weakness or trend trail. Hybrid: partial strength plus structural runner.
- Exact numbers: none
- Intended market state: by objective
- Mechanism: Objective picks the exit family.
- Codability: EOD. Proxy: Objective flag.

### SK-141 Oversold is not a buy; overbought is not a sell
- Type: market | Section: 136 | Lines: L3325-3336 | Doc delta: NEW
- Rule: Oversold is not itself a buy; overbought is not itself a sell. Wait for evidence of reversal.
- Exact numbers: none
- Intended market state: extremes
- Mechanism: Extremes need confirmation.
- Codability: EOD. Proxy: Reversal-evidence rule.

### SK-142 Pre-market checklist
- Type: process | Section: 142 | Lines: L3390-3399 | Doc delta: NEW
- Rule: Before the market: trend; momentum rising or falling; breadth reading; easy, hard or no money; leading sectors; stocks with rising RS.
- Exact numbers: none
- Intended market state: pre-market
- Mechanism: Environment first.
- Codability: EOD. Proxy: Checklist.

### SK-143 Pre-trade checklist
- Type: process | Section: 143 | Lines: L3401-3416 | Doc delta: NEW
- Rule: Before a trade: stage appropriate; leader; strong group; setup family; entry type; tightness present; entry low-risk; stop objectively defined; size calculated; portfolio risk acceptable; sell system selected; squat policy known.
- Exact numbers: none
- Intended market state: pre-trade
- Mechanism: Gate before execution.
- Codability: discretionary. Proxy: Checklist.

### SK-144 After-entry checklist
- Type: process | Section: 144 | Lines: L3418-3430 | Doc delta: NEW
- Rule: After entry: stop placed; no emotional widening; follow-through or squat; market context changed; de-risk opportunity; new structural pivot; partial-sale rule triggered; trail consistent with objective.
- Exact numbers: none
- Intended market state: in trade
- Mechanism: Ongoing management check.
- Codability: EOD. Proxy: Checklist.

### SK-145 Post-trade record
- Type: process | Section: 145 | Lines: L3432-3448 | Doc delta: NEW
- Rule: After exit record: entry type, stop type, account risk, R outcome, portfolio contribution; was market, stock selection, setup, execution and management correct; was the result merely variance.
- Exact numbers: none
- Intended market state: post-trade
- Mechanism: Attribution of outcome to each layer.
- Codability: EOD. Proxy: Journal fields.

### SK-146 Beginner after-close workflow
- Type: process | Section: 114 | Lines: L2822-2847 | Doc delta: NEW
- Rule: After close: check price structure, breadth direction, momentum; set environment (easy, hard or no money); scan leaders and RS; check leading groups; find only low-risk locations (tight breakouts, cheats, pullbacks, first post-breakout pullback, IPO bases, ACR, TIB/TLR); define tomorrow's trigger and stop; calculate size; decide management style before entry.
- Exact numbers: none
- Intended market state: after close
- Mechanism: Pre-commitment before the session.
- Codability: EOD. Proxy: Scheduled EOD job.

### SK-147 Intraday Strong Start workflow
- Type: process | Section: 115 | Lines: L2849-2879 | Doc delta: NEW
- Rule: 09:15 Strong Start list. If daily structure not interesting: ignore. If interesting: wait for micro structure (opening breakout, flag or tightness, AVWAP bounce, or PBC), and define the stop before entry.
- Exact numbers: 09:15
- Intended market state: opening
- Mechanism: Daily context filters intraday triggers.
- Codability: intraday. Proxy: Rule chain.

### SK-148 Swing trade management workflow
- Type: process | Section: 116 | Lines: L2881-2906 | Doc delta: NEW
- Rule: Entry -> initial stop active. Stop hit: exit. Squat: environment-dependent action. Follow-through: reach useful R -> partial de-risk, raise stop, or hybrid -> trail winner.
- Exact numbers: none
- Intended market state: in trade
- Mechanism: State chain for management.
- Codability: EOD. Proxy: State machine.

### SK-149 Management state machine
- Type: process | Section: 199 | Lines: L4740-4763 | Doc delta: NEW
- Rule: States: PLANNED -> TRIGGERED -> (stop hit -> CLOSED_LOSS; squat -> SQUAT with hold, partial or exit; follow-through -> PROFITABLE with derisked, partially sold or trailing).
- Exact numbers: none
- Intended market state: all
- Mechanism: Explicit state transitions.
- Codability: intraday. Proxy: State machine code.

### SK-150 Base is a zone of control exchange
- Type: context | Section: 146 | Lines: L3615-3639 | Doc delta: NEW
- Rule: A base is not automatically accumulation. It is a zone where buyers and sellers repeatedly exchange control. Read which side is gaining as structure moves left to right. Shape and behaviour are separate.
- Exact numbers: none
- Intended market state: base
- Mechanism: Behaviour over shape.
- Codability: discretionary. Proxy: None.

### SK-151 Pivot definition
- Type: setup | Section: 147 | Lines: L3641-3669 | Doc delta: NEW
- Rule: Pivot high: a high flanked by lower highs. Pivot low: a low flanked by higher lows. Used to define base, measure contractions, place stops, identify shakeouts, define cheat points, mark trend changes and trail winners.
- Exact numbers: none (flank window unspecified)
- Intended market state: all
- Mechanism: Local supply and demand turns.
- Codability: EOD. Proxy: Pivot detector (window unspecified).

### SK-152 VCP contraction
- Type: setup | Section: 148 | Lines: L3671-3694 | Doc delta: NEW
- Rule: Volatility Contraction Pattern: each contraction smaller than the one before. Volatility contracts left to right; supply becomes easier to absorb.
- Exact numbers: none
- Intended market state: base
- Mechanism: Supply absorbed progressively.
- Codability: EOD. Proxy: Successive pullback depth decreasing.

### SK-153 VCP volume rules
- Type: setup | Section: 149 | Lines: L3696-3726 | Doc delta: NEW
- Rule: Within a contraction volume shrinks down-leg by down-leg; total contraction volume falls from T1 to T2 to T3. A single quiet day inside a high-volume contraction is not the same as a quiet contraction.
- Exact numbers: none
- Intended market state: base
- Mechanism: Selling intensity diminishes.
- Codability: EOD. Proxy: Volume per leg and per contraction.

### SK-154 Contraction count as anticipation
- Type: context | Section: 150 | Lines: L3728-3762 | Doc delta: NEW
- Rule: A mature multi-contraction base can give a more informed anticipation point than a fresh first contraction. The casual percentages in the source are not hard-coded probabilities.
- Exact numbers: 1T / 2T / 3T / 4T+ (qualitative)
- Intended market state: base
- Mechanism: Maturity of compression.
- Codability: EOD. Proxy: Contraction count.

### SK-155 Contraction in price and time (example)
- Type: setup | Section: 151 | Lines: L3764-3792 | Doc delta: NEW
- Rule: A good base contracts in price and time. Example: price 20% -> 11% -> 5%; time 25 -> 12 -> 5 bars (illustrative). Volume behaviour can carry more weight than imperfect geometry.
- Exact numbers: 20/11/5% and 25/12/5 bars (example)
- Intended market state: base
- Mechanism: Final pivot narrower and faster.
- Codability: EOD. Proxy: Contraction depth and duration.

### SK-156 VCP failure modes
- Type: setup | Section: 152 | Lines: L3794-3813 | Doc delta: NEW
- Rule: Warnings: large late-base selling; rising volatility on the right side; repeated heavy closes near the lows; final contraction too loose for the stop; breakout while breadth deteriorates; RS weakens sharply; group leadership disappears; price already badly extended. A pattern is context plus behaviour, not geometry alone.
- Exact numbers: none
- Intended market state: base
- Mechanism: Failure signs.
- Codability: discretionary. Proxy: Partial.

### SK-157 Right side of the base
- Type: setup | Section: 153 | Lines: L3815-3834 | Doc delta: NEW
- Rule: Right-side tightness lets the trader define nearby invalidation, anticipate the breakout and avoid buying in the middle of noise.
- Exact numbers: none
- Intended market state: right side
- Mechanism: Supply better mapped on right side.
- Codability: EOD. Proxy: Right-side range.

### SK-158 Stop width is not portfolio risk
- Type: stop | Section: 123 | Lines: L3001-3023 | Doc delta: NEW
- Rule: No single stop percentage. Different sources use very tight intraday, day-low, 0.5% below pivot, inside-bar, wider structural, and 1-2% portfolio risk concepts. Stop width is a separate quantity from portfolio risk. Do not summarise as one X% rule.
- Exact numbers: many; none universal
- Intended market state: all
- Mechanism: Stop depends on setup and style.
- Codability: EOD. Proxy: Per-setup stop map.

### SK-159 Stop is the intersection of several factors
- Type: stop | Section: 154 | Lines: L3838-3864 | Doc delta: NEW
- Rule: A stop is the intersection of setup invalidation, timeframe, entry quality, volatility and portfolio risk. Stop width is not portfolio risk: a 7% stop with tiny size can risk less equity than a 2% stop with huge size. Illustrative.
- Exact numbers: 7% vs 2% (illustrative)
- Intended market state: all
- Mechanism: Stop width and size interact.
- Codability: EOD. Proxy: Formula chain.

### SK-160 Structural stop by setup
- Type: stop | Section: 155 | Lines: L3866-3889 | Doc delta: NEW
- Rule: Base breakout: below base, pivot or breakout-day low. Tandem IB: below IB low. ACR: below reversal swing low. Pullback: below support or reversal pivot. Strong Start intraday: below intraday pivot or AVWAP structure.
- Exact numbers: none
- Intended market state: all
- Mechanism: Stop equals the thesis invalidation point.
- Codability: EOD. Proxy: Setup-to-stop map.

### SK-161 Entry quality sets stop efficiency; pass over poor geometry
- Type: entry | Section: 156 | Lines: L3891-3914 | Doc delta: NEW
- Rule: A late entry has three choices: accept a wider stop; use a tight stop that is structurally meaningless; or pass. Prakash favours passing over forcing poor geometry.
- Exact numbers: none
- Intended market state: late entry
- Mechanism: Stop distance grows with late entry.
- Codability: discretionary. Proxy: Stop distance from pivot.

### SK-162 Ask the invalidation event; then the affordable size
- Type: stop | Section: 157 | Lines: L3916-3934 | Doc delta: NEW
- Rule: A 2% stop is not automatically better than 2.4%; a 7% stop is not automatically safer. Ask: what event would invalidate this trade? Can I afford the size that implies? If not, wait for a better entry.
- Exact numbers: 2% vs 2.4%; 7% (illustrative)
- Intended market state: all
- Mechanism: Invalidation first, then size.
- Codability: discretionary. Proxy: Invalidation event list.

### SK-163 Risk budget formula with floor
- Type: sizing | Section: 158 | Lines: L3936-3965 | Doc delta: NEW
- Rule: Risk budget = E x r; risk per share = |P - S|; shares = floor((E x r) / |P - S|). Then verify position value = shares x P against liquidity, concentration, available capital, circuit risk and personal cap.
- Exact numbers: floor(); verification checks
- Intended market state: all
- Mechanism: Size from risk.
- Codability: intraday. Proxy: Formula plus checks.

### SK-164 Expansion-day low stop conditions
- Type: stop | Section: 159 | Lines: L3967-3981 | Doc delta: REFINE
- Rule: Stop below the expansion-day low works when entry is early, the expansion day is meaningful and the day range is not absurdly wide. Do not mechanically use the day low after chasing a late breakout.
- Exact numbers: day-range width unspecified
- Intended market state: early entry
- Mechanism: Expansion day shows demand; its low is the thesis.
- Codability: EOD. Proxy: Entry-timing and range-width tests.
- Doc delta note: Doc Tier 3 uses stop below Day-1 Marubozu or Value Area Low. Manual gives expansion-day low with conditions; Marubozu and VAL are not in the manual.

### SK-165 Intraday stop hierarchy (25-minute)
- Type: stop | Section: 160 | Lines: L3983-4006 | Doc delta: NEW
- Rule: Prakash often uses 25-minute or similar intraday structure for trailing, tighter invalidation, Strong Start trades and BBB alternatives. Hierarchy: daily thesis, then intraday setup, then intraday pivot, then stop. The intraday stop must fit the daily thesis.
- Exact numbers: 25-minute
- Intended market state: intraday
- Mechanism: Intraday stop nested in daily thesis.
- Codability: intraday. Proxy: 25-minute swing pivot.

### SK-166 Constant risk vs constant size
- Type: sizing | Section: 161 | Lines: L4010-4039 | Doc delta: NEW
- Rule: Constant risk: same budget, so a 2% stop gets larger size and a 5% stop smaller. Constant size: actual portfolio risk varies with stop width. Neither is automatically right: constant risk gives consistent loss size; constant size gives simpler construction.
- Exact numbers: 2% vs 5% stop (illustrative)
- Intended market state: all
- Mechanism: Which variable is fixed.
- Codability: EOD. Proxy: Parameter choice.

### SK-167 One-shot vs progressive build
- Type: sizing | Section: 162 | Lines: L4041-4073 | Doc delta: NEW
- Rule: One-shot for swing trades, short holds and tight tactical entries. Progressive (starter, add 1, add 2, add 3) for positional moves, long trends, uncertain transitions, and traders who want market feedback before committing.
- Exact numbers: none
- Intended market state: all
- Mechanism: Feedback before commitment.
- Codability: discretionary. Proxy: Style flag.

### SK-168 Progressive exposure is financed by evidence
- Type: sizing | Section: 163 | Lines: L4075-4103 | Doc delta: NEW
- Rule: Starter fails -> cut. Starter works -> de-risk -> add. This is not averaging down (buying more because the price is cheaper after a loss).
- Exact numbers: none
- Intended market state: all
- Mechanism: Adds are funded by positive evidence.
- Codability: EOD. Proxy: Add-trigger rule.

### SK-169 Conviction only inside a risk ceiling
- Type: sizing | Section: 164 | Lines: L4105-4123 | Doc delta: NEW
- Rule: Conviction (setup quality, sector tailwind, market condition, trend age, stock behaviour) may influence allocation only inside a predefined risk ceiling. A compelling narrative never justifies unlimited risk.
- Exact numbers: none
- Intended market state: all
- Mechanism: Ceiling caps narrative-driven size.
- Codability: discretionary. Proxy: Ceiling constant.

### SK-170 Beginners optimise repetitions
- Type: sizing | Section: 165 | Lines: L4125-4147 | Doc delta: NEW
- Rule: Early objective: survive enough trades to build execution skill, not maximise rupee return. Small risk gives more samples, less emotional damage and more reliable personal statistics.
- Exact numbers: none
- Intended market state: beginner
- Mechanism: Sample size builds skill.
- Codability: discretionary. Proxy: None.

### SK-171 Do-not-misread list (12 items)
- Type: process | Section: 201-212 | Lines: L4807-4851 | Doc delta: NEW
- Rule: Tightness is not a prediction. Breadth is not a crystal ball. RS is not one indicator. Strong Start is not a buy signal. Shakeout is not every wick (must violate and reclaim a meaningful level). DTL breakout is not trend confirmation. De-risking does not remove all real-world risk. Sell-on-strength is not always superior. Early entry is not always better. High RS is not rising RS. A pattern is not a system. A great system is not yours until executed.
- Exact numbers: none
- Intended market state: all
- Mechanism: Guards against misreading.
- Codability: discretionary. Proxy: None.

### SK-172 Source lineage
- Type: process | Section: 128 | Lines: L3087-3109 | Doc delta: NEW
- Rule: Lineage: original source or influence -> Prakash's interpretation -> Prakash's systemisation -> your own validation. Minervini and Landry templates are attributed frameworks; O'Neil terminology is borrowed; ACR credits another trendline practitioner.
- Exact numbers: none
- Intended market state: all
- Mechanism: Attribution discipline.
- Codability: discretionary. Proxy: None.

### SK-173 Numbers are heuristics; validate before coding
- Type: process | Section: 127, App C | Lines: L3070-3085 | Doc delta: NEW
- Rule: Heuristic numbers (HTF 100%, 20% and 10% flag depth, 5-6% DTL tightness, 0.5-1% ACR stop, >80 TIB RS, 2-3R partial, 10% BBB size) belong in a tested rulebook. Validation list: flag pullback depth, mast duration, DTL final range, TIB range and RS thresholds, first AVWAP bounce, Strong Start volume threshold, Landry and Minervini thresholds, Net 4% reversal, shakeout breadth spike, BBB EOD entry, 2R partial, sell-on-strength trigger, stop-volume exhaustion.
- Exact numbers: see list
- Intended market state: all
- Mechanism: Heuristic vs validated.
- Codability: EOD. Proxy: Backtest plan.

### SK-174 Validation sample factors
- Type: process | Section: App C | Lines: L3569-3609 | Doc delta: NEW
- Rule: For each validated heuristic record: sample size, regime, market-cap bucket, liquidity, setup family, entry method, MFE, MAE, expectancy, failure rate, slippage.
- Exact numbers: none
- Intended market state: all
- Mechanism: Standard test fields.
- Codability: EOD. Proxy: Backtest schema.

### SK-175 Risk-free claim caveat
- Type: stop | Section: App B, 207 | Lines: L3554-3567 | Doc delta: NEW
- Rule: A position is risk-free after partial selling only if the remaining stop executes normally. Gap, circuit and slippage risk still exist. Low risk means favourable stop geometry, not low probability of loss.
- Exact numbers: none
- Intended market state: all
- Mechanism: Stop can fail to execute.
- Codability: EOD. Proxy: Gap and circuit limit checks.

### SK-176 Momentum Burst: observational reconstruction
- Type: process | Section: App B item 5, 128 | Lines: L1383-1398 | Doc delta: NEW
- Rule: The Momentum Burst article is an observational reconstruction of another trader's style, not a guaranteed reproduction of his process.
- Exact numbers: none
- Intended market state: all
- Mechanism: Provenance.
- Codability: discretionary. Proxy: None.

## Architecture-doc claims checked against the manual

| Claim | Status | Evidence |
|---|---|---|
| Sakata Goho multi-bar candlestick psychology (Tier 3) | NOT_IN_MANUAL | No 'Goho' or 'Five Methods' in manual. Only multi-bar candle content is shakeout families in section 82. |
| Dalton Market Profile: TPO, Value Area, Initial Balance, excess tails, open-drive, test-drive (Tier 3) | NOT_IN_MANUAL | Zero hits for Dalton, TPO, Market Profile, Value Area, Initial Balance, Excess. |
| San-po (Rising Three Methods): Day-1 marubozu with DCR >= 0.80, volume >= 1.5x SMA20, delivery 50-70%+, days 2-4 inside Day 1, Day-5 entry | NOT_IN_MANUAL | Zero hits for San-po, DCR, Marubozu, delivery. Numbers are doc-only and unsourced. |
| NSE delivery-volume footprint and delivery contraction | NOT_IN_MANUAL | Zero hits for delivery. |
| San-sen (Three Rivers) and San-ku (Three Gaps) | NOT_IN_MANUAL | Zero hits. |
| Flush-and-Reclaim (Wright W6.20) and Oops Reversal (Handbook R40) at multi-tested support; single-print buying tail (Dalton Row 6); reclaim on expanding volume | PARTIAL | Concept matches shakeout definition (section 80-81). Named sources, single-print tail and expanding-volume reclaim are not in the manual. Cited sources are outside this file and were not read. |
| Stop below Day-1 Marubozu or Value Area Low; early exit on 2 closes below entry candle low | PARTIAL | Expansion-day-low stop with conditions in section 159. Marubozu, VAL and 2-close exit are not in the manual. |
| 3-to-1 profile days: IB 09:15-10:15, 2+ TPO initiative tail, positive rotation factor, one-sided extension; trades above or within prior value 94% of first 90 minutes | NOT_IN_MANUAL | Zero hits for 3-to-1, rotation factor, IB value. The 94% statistic is UNVERIFIED: no source checked in this pass. |
| One-timeframing: daily lows rising consecutively (L_t >= L_t-1) | NOT_IN_MANUAL | Zero hits. |
| TAP30 periods A-M across the 375-minute session | NOT_IN_MANUAL | Zero hits. Arithmetic is internally consistent: 09:15-15:30 is 375 minutes, and 30-minute periods give 13 letters A-M (derived). |
| Tier 3 operates in All Regimes: trend continuation (San-po, 3-to-1) and range fade via auction failure | CONTRADICTED | Manual is long-only: section 5 (Stage 3-4 avoided), section 98 (bear: why initiate), section 174 (no money: go fishing). No range-fade or short logic in manual. |
| Tier 3 identity is a candlestick and auction-microstructure engine | CONTRADICTED | Manual is a breadth, RS, tightness, entry-taxonomy, risk and sell-system framework. Overlap with the doc is limited to shakeouts, day-low stops and de-risk arithmetic. |
| Institutional stop-clusters accumulate after 3-5 tests | NOT_IN_MANUAL | Section 83 says institutional intent is not testable; the 3-5 count is not in the manual. |
| Codebase mappings (footprint.py, barfi_15m.py, snipes.py, build_ipo.py, regime.py, archetypes.py) | OUT_OF_SCOPE | Codebase claims not checked; this pass reads only the manual. |

## Unspecified in source (do not code)

- Stage definition (no numeric stage test, section 5)
- Universe denominator for Landry count (section 15)
- Momentum breadth normalisation scale (section 14)
- ORBO spike threshold (section 12)
- Shakeout breadth spike threshold (section 13)
- Session count for 200SMA rising about 3 months (section 16)
- Bollinger width / contraction metric definition (section 66)
- Homma/Mswing RS indicator definition (section 76)
- Strong Start volume thresholds beyond the example (section 176)
- Overextended indicator formula (section 106)
- Stop-volume multiple (section 105)
- Massive pole volume multiple (section 31)
- Day-range width limit for day-low stop (section 159)
- Trade count and time window for AVWAP-failure exit (section 56)
- Negation speed for shakeout (section 80)
- Pivot flank window (section 147)

## Cross-teacher conflicts

- [CONTRADICT] Progressive exposure: open 2, de-risk, add 2 (this manual section 94) vs Umang deploys faster under green MBI and says progressive-only reaches largest size near the top (Umang section 81)
- [CONTRADICT] Red or no-money market: this manual says go fishing (section 174) vs Umang says IPO, EP and high-RS names can work in a broad red market (Umang section 137)
- [REFINE] Single breadth metric: this manual says never let one breadth metric set the state (section 130) vs Umang allows MBI as primary timing rule (Umang section 78)
- [REFINE] Anticipation: this manual says anticipation costs certainty (section 27) vs Umang favours anticipation when MBI is green (Umang section 92-93)
- [REFINE] Over-tightness: this manual treats tightness as improving risk geometry without an upper limit (section 23) vs Umang says too tight can imply low urgency (Umang section 36)
- [CONFIRM] Late-upswing stop volume (section 105) vs Umang huge-volume-after-mature-rally topping warning (Umang section 18)
- [CONFIRM] Breadth thresholds are universe-dependent (section 126) vs Umang MBI thresholds are personal (Umang section 130)

## Derived arithmetic checks

- Derived: 1/(m+1) table in section 92 recomputed: 0.5R 66.67%, 1R 50%, 2R 33.33%, 3R 25%, 4R 20%. Matches.
- Derived: loss-recovery table in section 84 recomputed. Matches.
- Derived: section 87 example 10,00,000 x 1% / 5 = 2,000 shares; position 2,00,000. Matches.
- Derived: section 168 System A 4/2 and System B 54/27 are both 2:1. Matches.
- Derived: section 169 example 20% x 30% = 6%. Matches.
- Derived: section 15 implied universe from about 20% wording: roughly 1,000 to 1,250 (unverified, wording ambiguous).

## Counts

- Rules: 176
- By type: breadth-model 10, context 14, entry 25, exit 20, market 11, process 36, setup 34, sizing 15, stop 9, time 2
- By doc delta: CONFIRM 0, REFINE 6, CONTRADICT 1, NEW 169
- By codability: EOD 119, discretionary 37, intraday 20
- Doc claims checked: 14
- Anchor errors: 0 (source 4854 lines)

## All REFINE and CONTRADICT items

- SK-038 [REFINE] Ordinary flag retrace ceiling 40%: Two thresholds for flag depth (20%/10% vs 40%) are not reconciled by the manual.
- SK-088 [REFINE] Shakeout definition (three conditions): Doc Tier 3 'Flush-and-Reclaim' matches the concept. Doc adds expanding volume on reclaim and a single-print tail; the manual states neither.
- SK-090 [REFINE] Shakeout mechanism is not testable: Doc asserts stop-clusters accumulate after 3-5 tests as fact. The manual disclaims intent; the 3-5 test count is not in the manual.
- SK-111 [REFINE] Sell-on-strength suitability: Section 100 says sell-into-strength is best aligned with swing trading; section 125 makes it conditional. Doc did not cover this rule.
- SK-127 [CONTRADICT] No money: go fishing (long-only): Doc Tier 3 says it operates in All Regimes. Cross-teacher: Umang says IPO, EP and high-RS names can work in a broad red market.
- SK-138 [REFINE] No single breadth metric sets state; rising beats level: Conflicts with Umang section 80/78 where MBI can be the primary timing rule.
- SK-164 [REFINE] Expansion-day low stop conditions: Doc Tier 3 uses stop below Day-1 Marubozu or Value Area Low. Manual gives expansion-day low with conditions; Marubozu and VAL are not in the manual.

## Field-manual pass (2026-11-01)

Source: src/sakatas_homma_prakash_definitive_field_manual.md (3,766 lines, read in full) and its docx (211 media: 142 embedded in body, 69 orphaned relationships). Every body figure viewed (12 contact sheets); the 69 orphans viewed and not rendered in the manual. Counts after pass: 179 rules.

### Dalton / San-po / delivery-volume status

Dalton / San-po / delivery-volume: ABSENT from the field manual. Searched: md text (3,766 lines), docx paragraph text (2,383 paragraphs including text boxes), all 142 body figures viewed (contact sheets), and 69 orphaned media parts (viewed; none contains this content). Terms searched: Dalton, San-po, delivery, auction, TPO, market profile, value area / VAL, Marubozu, one-timeframing, open-drive, test-drive, 3-to-1, rising three methods, excess tail. Only hit: 'Volume-profile high-volume zone' as item 2 of the support-confluence list (SK-065). The architecture doc Tier 3 claims for Rising Three Methods with NSE delivery confirmation, 3-to-1 profile days, One-Timeframing, Open-Drive/Test-Drive, Value Area Low stop, Day-1 Marubozu, San-po trend continuation and excess tails therefore have no field-manual source.

### New rules

### SK-177 Entry-family matrix: breakout or pullback x anticipation or confirmation
- Type: entry | Section: Entry taxonomy (26) and Entry Taxonomy UI (132); figure img090_image159.png | Lines: FM L789-809 | Doc delta: NEW
- Rule: Cell map from the entry-map figure: breakout + anticipation = Low Cheat or DTL breakout; breakout + confirmation = Main pivot or Cheat breakout; pullback + anticipation = PBA; pullback + confirmation = PBC. Use as an enum tag on each candidate entry.
- Exact numbers: none
- Intended market state: All market states.
- Mechanism: Two axes give four cells; the cell fixes the certainty versus price trade-off (SK-027).
- Codability: Discretionary; enum tag is codable. Proxy: entry_family enum: breakout_anticipation -> LOW_CHEAT | DTL; breakout_confirmation -> MAIN_PIVOT | CHEAT_BO; pullback_anticipation -> PBA; pullback_confirmation -> PBC.
- Source: Field manual md sec 26 (FM L789-793) and sec 132 (FM L2607-2609); figure img090_image159.png (ENTRY MAP table).
- Doc delta note: Architecture doc Tier 3 has no entry taxonomy; NEW.

### SK-178 No follow-through after entry: deterioration test first, then constructive test
- Type: exit | Section: 102 Time Stops; figure img071_image140.png | Lines: FM L2155-2165 | Doc delta: NEW
- Rule: After entry with no follow-through: (1) if the setup has deteriorated, exit. (2) If not deteriorated and still constructive, wait. The figure draws no branch for not-constructive and gives no numeric deterioration test.
- Exact numbers: none
- Intended market state: Post-entry, no follow-through.
- Mechanism: Two gates: thesis integrity first, then structure. Time alone is not the exit (SK-110).
- Codability: Discretionary. Proxy (Assumption; tell me if wrong): deteriorated = structural invalidation level (SK-160) hit; constructive = higher low intact (SK-115). Proxy: None.
- Source: Field manual md sec 102 (FM L2155-2165); figure img071_image140.png.
- Doc delta note: Architecture doc Tier 3 has no no-follow-through branch; NEW.

### SK-179 Trade trigger and long thesis are separate decisions
- Type: process | Section: 178 Why the catalyst need not be known; figure img130_image199.png | Lines: FM L3455-3467 | Doc delta: NEW
- Rule: For the trade trigger, price can be enough. For a longer-term thesis, story knowledge can still help. Keep the two in separate fields of the candidate record.
- Exact numbers: none
- Intended market state: All market states.
- Mechanism: Separates the entry decision from the holding-thesis decision.
- Codability: Discretionary. Proxy (Assumption; tell me if wrong): record trigger_source (price) and thesis_source (catalyst or story) as separate fields. Proxy: None.
- Source: Field manual md sec 178 (FM L3455-3467); figure img130_image199.png.
- Doc delta note: Architecture doc Tier 3 does not separate trigger and thesis; NEW.

### Field-manual refinements (existing rules; no renumbering)

- SK-011: field_manual_refinement (img015_image84.png): zone reading, no numbers. -4% movers dominate -> broad downside force; balance near zero -> pressure equalising; +4% movers dominate -> upside force gaining control.
- SK-027: field_manual_refinement: the two-axis matrix now has an explicit cell map in SK-177 (figure img090_image159.png).
- SK-092: field_manual_refinement (img060_image129.png): cells read small loss = acceptable; big loss = eliminate; small gain = acceptable; big gain = cultivate. Confirms SK-092 with the exact four cells.
- SK-098: field_manual_refinement (img091_image160.png, img092_image161.png): calculator inputs are entry, stop, shares, current price, desired partial %; for the risk-free check, initial R, current R multiple, profit on sold portion, worst-case P&L if the remainder hits the original stop; output = minimum partial.
- SK-106: field_manual_refinement (img093_image162.png, img094_image163.png): case A EASY MONEY + RISING momentum + healthy recent trades -> FOLLOW ORIGINAL STOP, alternative reduce 25-50% only if personal policy requires; case B HARD MONEY + FALLING momentum + 3 failures -> REDUCE / EXIT.
- SK-109: field_manual_refinement (img095_image164.png): hybrid = partial strength + structural runner. Confirmed.
- SK-115: field_manual_refinement (img073_image142.png): sequence HH1, HL1, HH2, HL2, HH3; after HH3 the stop sits below HL2. Likely: prior higher low means the most recent higher low confirmed by the next higher high.
- SK-154: field_manual_refinement (img108_image177.png): 1T still early; 2T more mature; 3T increasingly close to a possible resolution; 4T+ still possible but increasingly compressed. Qualitative only.
- SK-160: field_manual_refinement (img112_image181.png): confirms all five stop anchors (base/pivot/breakout-day low; IB low; reversal swing low; support or reversal pivot; intraday pivot or AVWAP structure).
- SK-173: field_manual_refinement (img101_image170.png): the 15-item calibration list in the figure matches the SK-173 validation list, including sell-on-strength trigger and stop-volume exhaustion. Confirmed.

### Worked examples (test fixtures; this manual has no dated named trade)

The Sakata manual has no dated, named trade with entry, stop and outcome. Examples are parameter fixtures or schema values. The 69 orphaned media parts are not rendered in the manual; they include a 5,000 / 4.30 = 1,162 shares example, which is excluded.

| ID | Source | Symbol | Date | Pattern / state | Entry | Stop | Outcome / check |
|---|---|---|---|---|---|---|---|
| WE-S01 | img062_image131.png | none | none | Risk sizing: account 10,00,000; risk 1%; risk budget 10,000; entry 100; stop 95; risk/share 5 | 100 | 95 | Shares 2,000; position value 2,00,000. Verified: 10,000 / 5 = 2,000; 2,000 x 100 = 2,00,000. |
| WE-S02 | img116_image185.png and img117_image186.png | none | none | Two trades, stops 2% (A) and 5% (B). Variant 1: same risk budget, so A is larger. Variant 2: same 10% allocation, so portfolio risk differs | not stated | 2% and 5% | Derived portfolio risk at 10% allocation: A 0.20%, B 0.50%. |
| WE-S03 | img133_image202.png | none | none | Confluence: 21EMA 100; AVWAP 100.5; prior pivot 99.8; gap boundary 100.2 | not stated | not stated | Zone 99.8-100.5 (Derived width 0.70%). Fixture for confluence reading. |
| WE-S04 | img140_image209.png | not given | not given | Pullback confirmation plan: trigger 100.50; invalidation 97.80; stop type swing_low; confirmations avwap_hold, 21ema_confluence, bullish_reversal | 100.50 | 97.80 | Planned position 18.4%; risk 0.50% portfolio. Derived: stop distance 2.69%; 18.4% x 2.69% = 0.49% (consistent with 0.50 within rounding). |
| WE-S05 | img138_image207.png | ABC (placeholder) | none | Tandem inside bar: 2 inside bars; tightness 5d 3.4%; ATR10 7.2; rs_rank 92; sector leading; early stage 2; entry breakout_confirmation | 104.50 trigger | 101.80 technical stop | Derived stop distance 2.58%. Outcome not stated. |
| WE-S06 | img139_image208.png | none | YYYY-MM-DD placeholder | Breadth snapshot: pct above 20/50/200 DMA 64.1 / 57.8 / 71.4; net 4% movers 38; ORBO/ORBD 1.6; landry 24.2; minervini 31.5; money easy | none | none | Schema values; not dated market data. |
| WE-S07 | img087_image156.png | none | none | Market state example: price UP; 20D and 50D breadth RISING; net 4% +34; ORBO/ORBD 1.7x; Landry HARD -> EASY; Minervini count rising | none | none | Money state EASY. |
| WE-S08 | img093_image162.png | none | none | Squat case A: EASY MONEY, momentum RISING, recent trades healthy | none | none | FOLLOW ORIGINAL STOP; alternative reduce 25-50% only under personal policy. |
| WE-S09 | img094_image163.png | none | none | Squat case B: HARD MONEY, momentum FALLING, 3 failures | none | none | REDUCE / EXIT. |
| WE-S10 | img069_image138.png | none | none | Initial risk = 5%; sell levels 1R +5%, 1.5R +7.5%, 2R +10%, 3R +15% | none | none | Fixed-R ladder example; no symbol. |
| WE-S11 | img065_image134.png / img066_image135.png | none | none | Progressive template: max 5 positions x 0.5% = 2.5% max risk; open 2, de-risk, open next 2, de-risk, expand | none | none | Template example, not a fixed rule. |
| WE-S12 | img070_image139.png | none | none | Hybrid: 50% sell into strength, 50% trail for larger move | none | none | Split example. |
| WE-S13 | img109_image178.png | none | none | VCP contraction example: price T1 20%, T2 11%, T3 5%; time T1 25 bars, T2 12, T3 5 | none | none | Contraction sequence example; no symbol. |
| WE-S14 | img059_image128.png / img125_image194.png (SK-122) | none | none | Loss-recovery table 10->11.1%, 20->25%, 50->100%, 90->900%; System A 4%/2%, System B 54%/27% (both 2:1) | none | none | Arithmetic verified (Derived: 1/0.9-1 = 11.1%; 1/0.8-1 = 25%; 1/0.5-1 = 100%; 1/0.1-1 = 900%). |
| WE-S15 | FM sec 169 (text) | none | none | 20% allocation x 30% stock gain | none | none | +6% portfolio contribution. Verified. |

### Architecture-doc claims checked in this pass

- Tier 3 Rising Three Methods; 3-to-1; One-Timeframing; Open-Drive / Test-Drive; VAL; Marubozu; San-po; excess tails: UNSUPPORTED (no source text, no figure).
- Tier 3 NSE delivery confirmation: UNSUPPORTED.

