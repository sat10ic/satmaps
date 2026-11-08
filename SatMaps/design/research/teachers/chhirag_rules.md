# Chhirag Kedia rule ledger for the SatMaps Chhirag teacher engine

Date: 2026-11-01. Scope: two supplied Chhirag files, read in full, plus the architecture doc sections that attribute rules to Chhirag. Read-only on sources; no network; .env not read.

Sources and coverage:
- M = C:/Users/satta/Downloads/Tradetm/anthology/others/definitive_complete_chhirag_trading_manual.md (9,595 lines, read l.1-9595 in full).
- A = C:/Users/satta/Downloads/Tradetm/anthology/others/ipo_base_chhirag_traderlion_addendum_technical_spec.md (2,176 lines, read l.1-2176 in full).
- Doc = C:/Users/satta/Downloads/koreanguy/SatMaps/design/research/POLYMORPHIC_ENGINE_ARCHITECTURE_SOURCE_2026-11-01.md. Read l.97-104 (s2 Tier 4), l.169-188 (s4 regime table), l.587-634 (s7.5), l.745-760 (s6). Every Chhirag-attributed term in s2, s4, s6 and s7.5 was then searched in M and A.
- FM = C:/Users/satta/Downloads/koreanguy/SatMaps/design/research/teachers/src/chhirag_kedia_definitive_field_manual.md (9,652 lines, read l.1-9652 in full; 101 docx images, 16 viewed; FM line refs are the FM's own printed lines).
- Line refs in this ledger are the printed line numbers of each file.

Keys:
- Type: context, setup, entry, stop, exit, sizing, time, market, ipo_class, psychology-process.
- Codability: EOD-codable = computable from daily OHLC, turnover, breadth or the trade log; needs-intraday = needs bar-level or intraday data; discretionary = a human judgement, with the closest measurable proxy given in the note.
- Doc delta vs the architecture doc: CONFIRM, REFINE (different numbers or scope), CONTRADICT, NEW (not in the doc's Tier 4, s6 or s7.5 content).
- 'unspecified' in the rule text means the source does not give the number. The ledger does not invent one.
- Numbers are quoted as written. Where a source gives an example, it is marked as an example.

Coverage: every rule, setup, context filter, entry trigger, stop rule, exit or trim rule, sizing rule, time-stop, market-condition rule and IPO base class in M and A is recorded below, except the excluded material listed near the end.

## Rules


### A Framework and objectives

**CK-001** [sizing] EOD-codable. 1R = planned loss if the original stop is hit. Expectancy = (win probability x average win) - (loss probability x average loss).
- State: any
- Mechanism: Defines the unit every R statement uses; expectancy, not win rate, is the test.
- Source: M:198-206
- Codability: EOD-codable. Computed from realised R in the trade log.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-002** [sizing] EOD-codable. With average loss = 1R, break-even win rate by average winner: 1R 50.0%, 2R 33.3%, 3R 25.0%, 4R 20.0%, 6R 14.3%.
- State: any
- Mechanism: High R lowers the win rate needed; pure arithmetic.
- Source: M:210-216
- Codability: EOD-codable. Arithmetic on logged R.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-003** [psychology-process] EOD-codable. The edge is the realised distribution of outcomes, not the target printed in the plan. A quoted 10R target is not a realised 10R winner; the system must survive failed breakouts, slippage, gaps, circuits, partial fills, premature exits and correlated losses.
- State: any
- Mechanism: Targets are not expectancy; execution frictions change the distribution.
- Source: M:222-239; M:8973-8984
- Codability: EOD-codable. Measure realised R and MFE/MAE per trade.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-004** [psychology-process] discretionary. Judge skill over a series of decisions. Review question: if the same decision could be replayed with the same information, would I take it again? Yes with a loss = variance; no = process error to fix.
- State: any
- Mechanism: Separates decision quality from outcome.
- Source: M:243-271; M:7646-7660
- Codability: discretionary. Judgement; proxy is a per-trade decision-review tag plus a process-error flag.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-005** [time] EOD-codable. Frequency matters with expectancy: capital recycled every 3-5 days has lower opportunity cost than capital locked for 40 days. Illustration only: +0.40R x 20 trades/yr vs +0.20R x 100 trades/yr. Frequency is not permission to overtrade.
- State: any
- Mechanism: Opportunity cost of capital and time; edge must recur independently.
- Source: M:275-315
- Codability: EOD-codable. Average holding days and trade count are logged.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Field-manual refinement: FM image4 (FM l.253-257): Strategy A expectancy +0.40R, 20 trades/yr, 8R theoretical gross edge units; Strategy B +0.20R, 100 trades/yr, 20R gross units. Gross units favour B; the net-of-friction ranking in doc l.621 must decide, and gross units are not an expectancy.

**CK-006** [time] EOD-codable. Velocity holding profile: losses resolve quickly; winners commonly 2-4 sessions; 5-10 sessions possible; 10-20 sessions described as exceptional.
- State: velocity
- Mechanism: Fast capital recycling is the velocity edge.
- Source: M:359-367; M:4375-4379
- Codability: EOD-codable. Sessions held per trade.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-007** [context] discretionary. Three operating modes chosen before entry: velocity (sell strength), magnitude (sell weakness), hybrid (enter like velocity, manage like magnitude). A hybrid must state explicitly when it switches from one exit logic to the other.
- State: any
- Mechanism: Velocity and magnitude have conflicting exit logic; mixing them silently changes the objective mid-trade.
- Source: M:319-388; M:8915-8918
- Codability: discretionary. Mode is a human choice at entry; proxy is a mode tag stored on the trade.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-008** [psychology-process] discretionary. Objective card before every entry: trade type, expected hold, primary setup, entry, invalidation, portfolio risk, initial target, scale-in allowed (yes/no), de-risk rule, trail rule, exit mode (strength/weakness/hybrid).
- State: any
- Mechanism: Prevents the exit being improvised emotionally after entry.
- Source: M:405-423; M:442-443
- Codability: discretionary. Fields are completed by the trader; the card itself is loggable.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-009** [psychology-process] discretionary. Strategy card: every setup needs ten answers - environment, stock, structure, trigger, invalidation, risk, management at +1R/+2R/+4R, exit mode, re-entry rule, review record. A setup alone is not a strategy.
- State: any
- Mechanism: A setup identifies structure only; the strategy adds permission, risk and management.
- Source: M:93-107; M:176-187
- Codability: discretionary. Structural requirement for each rule-set; completeness is checkable.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-010** [context] EOD-codable. Setup families by engine: continuation (momentum burst, dollar breakout, pocket-pivot/tight-area turn, short stroke, power play, linear pullback); reversal (parabolic long, undercut-and-rally, failure reversal); short-side (parabolic short, weak-structure short); event (episodic pivot).
- State: any
- Mechanism: The engine of success is the market tendency; the pattern name follows it.
- Source: M:446-485; M:4381-4405; M:8209-8227
- Codability: EOD-codable. Family labels map to the entry rules below; the label itself is a classification.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-011** [context] EOD-codable. Setup selection order: new value-unlocking event -> EP family; else clean established uptrend -> linear, pocket pivot, momentum burst, short stroke or power play; else base completing -> first pocket pivot, base breakout or IPO base; else unusually intense selling -> parabolic long or undercut reversal; else mature former leader breaking down -> weak structure or parabolic short; else no forced trade.
- State: any
- Mechanism: Routes by the stock state rather than by pattern shape.
- Source: M:8230-8264
- Codability: EOD-codable. Trend and base tests are EOD; the term unusually intense is not defined in the source.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)


### B Market state, breadth and participation

**CK-012** [market] EOD-codable. Broad bull priority: prefer continuation setups, EPs, momentum bursts, first bases, linear pullbacks, pocket pivots and breakouts; still reject poor geometry and late extension.
- State: bull
- Mechanism: Demand-dominant tape rewards continuation tendencies.
- Source: M:6627-6639
- Codability: EOD-codable. Regime label needs the breadth measures in the B section; the priority itself is a ranking.
- Doc delta: REFINE (doc l.73, l.751: doc gates bull/choppy by Hurst/VIX and lists VCP/C&H as bull setups, which the source does not.)

**CK-013** [market] EOD-codable. Pullback inside a bull: watch breadth compression, whether 50 and 200 DMA breadth stays healthy, leaders refusing to break, participation drying up and failed downside efforts. Priorities: strongest relative-strength names, pullback entries, reversals in leaders, new EPs that ignore weakness.
- State: bull pullback
- Mechanism: Leaders absorbing selling indicate the bull is intact.
- Source: M:6643-6658
- Codability: EOD-codable. Breadth and leader behaviour are EOD; failed downside effort is discretionary.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-014** [market] EOD-codable. Bear or broad deterioration: breakouts fail more often; 10/20/50/200 breadth deteriorates; fewer quality bases; bench strength falls. Priorities: protect capital, lower continuation aggression, watch reversal setups, focus on exceptional stock-specific situations rather than generic breakouts.
- State: bear
- Mechanism: Failing breakouts show supply absorbing demand across the universe.
- Source: M:6662-6676
- Codability: EOD-codable. Breadth is EOD; the priority list is a qualitative ranking.
- Doc delta: REFINE (doc l.751-753 hard-gates standard breakouts OFF in CHOPPY; the source only lowers aggression and prioritises, it does not give a hard OFF gate.)

**CK-015** [market] discretionary. Late bull swing: watch swing duration, saturation of participation, climactic leaders, rising extension, poor follow-through of new breakouts and narrowing leadership. Do not exit merely because the market feels extended.
- State: late bull
- Mechanism: Narrow, extended leadership with failing breakouts is the late-cycle signature.
- Source: M:6680-6695
- Codability: discretionary. Proxy: breakout follow-through rate and breadth saturation.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-016** [market] discretionary. Early bull participation bias: when evidence supports an early bull regime, default to participation in valid leaders rather than liquidating good positions on ordinary red index days. Honour the exit framework set before the pullback; separate index weakness from stock-specific failure. Not a licence to ignore stops or to assume a multi-year bull.
- State: early bull
- Mechanism: Early-cycle fear wastes the best part of the move.
- Source: M:7010-7031; M:9104-9116
- Codability: discretionary. Regime classification needs evidence (breadth, leadership, trade feedback); no threshold given.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-017** [market] discretionary. Bull phases: early (strongest new leaders emerge, confidence low); middle (participation broadens, liquidity abundant, often the easiest period); late (leadership narrows, extension rises, failures increase). Calling every advance exhaustion exits the best part of the cycle.
- State: bull
- Mechanism: Participation breadth changes through the swing.
- Source: M:6996-7006
- Codability: discretionary. Proxy: breadth level and leadership count; phase cut-offs unspecified.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-018** [market] EOD-codable. Use roughly a 4% advance/decline count rather than 5%, because many Indian stocks sit on 5% circuits that distort a 5% scan. Track the count of +4% and -4% stocks, the net difference, persistence over several days and whether the movers are liquid. Re-tune the threshold if the universe changes.
- State: any
- Mechanism: 4% avoids circuit prints while still catching meaningful moves.
- Source: M:1016-1029; M:1281-1298
- Codability: EOD-codable. Daily close-to-close change on the universe.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Note: Source adds: a tower of -4% stocks late in a bull pullback can be a reversal opportunity; inside a mature bear it confirms damage (discretionary).

**CK-019** [market] EOD-codable. Moving-average breadth ladder: first shakeout = 10 and 20 DMA breadth fall while 50 and 200 hold (short-term damage); deeper correction = 50 also falls while 200 is relatively stable; broad bear damage = 10/20/50/200 all fall. These are state descriptions, not buy or sell signals; calibrate on the actual universe.
- State: any
- Mechanism: Depth of the correction shows which horizon has been damaged.
- Source: M:1111-1150; M:1231-1279
- Codability: EOD-codable. Percent of universe above each moving average.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-020** [market] EOD-codable. Participation and extension are separate axes: high participation + low extension = healthy fresh move; high + high = powerful but possibly mature; low + low = basing; low + high = narrow, fragile leadership.
- State: any
- Mechanism: Many stocks moving is not automatically bullish; extension measures how far the move has already gone.
- Source: M:1154-1188; M:1322-1331
- Codability: EOD-codable. Participation = advance/decline and turnover counts; extension = share of stocks far above their averages (threshold for far unspecified).
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-021** [context] EOD-codable. Turnover is approximately VWAP x volume; relative turnover = current turnover / normal rolling turnover. Compare rupee activity across price levels; always read it with the price result.
- State: any
- Mechanism: Rupee activity shows where capital is unusually active; share volume alone misleads across prices.
- Source: M:1032-1111; M:1300-1320
- Codability: EOD-codable. Needs VWAP or average price and volume per day.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-022** [market] EOD-codable. Tool-specific participation zones of one normalised breadth tool: about 0.14-0.15 extremely low; below about 0.20 very low; about 0.24-0.35 improving; about 0.40-0.50 favourable; sustained above 1.0 or 1.5 in a mature bull = possibly late. Source says these are not universal: port the logic, not the numbers.
- State: any
- Mechanism: Participation normalisation of one dashboard.
- Source: M:1057-1071; M:8998-9011
- Codability: EOD-codable. Only valid if the identical normalisation is rebuilt; otherwise unspecified.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Field-manual refinement: FM l.1011-1015 gives relative turnover = current / normal rolling turnover with no lookback length; FM zones at l.1019-1033 match this ledger. No numeric change; the lookback is unspecified.

**CK-023** [market] EOD-codable. The slope and change in participation matter more than the absolute reading.
- State: any
- Mechanism: Direction of participation predicts better than its level.
- Source: M:1069-1071
- Codability: EOD-codable. Change of the breadth series over N days (N unspecified).
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-024** [market] EOD-codable. Remove distortions before reading breadth: index rebalancing, special high-volume days, holidays, isolated abnormal sessions, tiny industry groups, single stocks dominating a group, 5% circuit behaviour, manipulated illiquid names, and changing liquidity. Do not assume a historical threshold is stable when structure or universe has changed.
- State: any
- Mechanism: Raw breadth is contaminated by mechanical flows and thin names.
- Source: M:1192-1210
- Codability: EOD-codable. Needs calendar, index-rebalance dates and liquidity filters.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-025** [market] EOD-codable. Silent distribution: the headline index looks fine while high-quality setups thin out, breakouts stop following through, 4% advances shrink, downside participation grows, leadership narrows, recent trades fail faster and bench strength falls.
- State: any
- Mechanism: Distribution in the universe precedes index weakness.
- Source: M:1212-1227; M:2595-2608
- Codability: EOD-codable. 4% counts, breakout follow-through rate and bench count are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-026** [market] EOD-codable. Flash crash vs bear market: a flash crash is a very fast broad decline with panic, quick leadership recovery and intact long-term breadth; a bear is slow, leadership breaks, rallies fail, lower highs appear and long-term breadth weakens. The defining feature is speed and quality of recovery, not depth of the drop.
- State: any
- Mechanism: Sudden liquidity shocks reset weak holders; structural decay does not.
- Source: M:1333-1354; M:7086-7109
- Codability: EOD-codable. Recovery days, breadth and new-low counts.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-027** [market] discretionary. Treat a market-wide shakeout as a hypothesis to confirm with subsequent behaviour; do not buy every dramatic crash.
- State: any
- Mechanism: A crash resembles a shakeout only if the next sessions repair quickly.
- Source: M:7086-7109
- Codability: discretionary. Proxy: breadth recovery over a window after the washout (window unspecified).
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-028** [market] discretionary. Bear-market legs are an observational model, not a law of three. Future leaders use the bear to build a bottom (hold a prior low, carve Stage 1, tighten around a long average, show positive effort/result); laggards repair only during the later bull.
- State: bear
- Mechanism: Leadership before the next bull is visible inside the decline.
- Source: M:930-952
- Codability: discretionary. Proxy: relative strength versus the index during index drawdown.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-029** [market] EOD-codable. A low-participation day does not guarantee an immediate V-reversal; repair can take about 20-25 sessions after low participation (an example, not a clock).
- State: any
- Mechanism: Low participation describes conditions, not the exact path.
- Source: M:7067-7082
- Codability: EOD-codable. Duration is measurable; the 20-25 session figure is an example, so the rule has no fixed clock.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-030** [time] EOD-codable. Bull-swing age is context, not a sell signal: early swings can last months; later swings may run about 15-25 days. Do not sell because it is day 25; require actual deterioration in leadership, breadth, participation or stock behaviour.
- State: bull (late)
- Mechanism: A strong market can remain extended for a long time.
- Source: M:7113-7133; M:954-966
- Codability: EOD-codable. Swing age is a count; deterioration is discretionary.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-031** [market] EOD-codable. Breadth should use a broad tradable universe (midcaps and smallcaps), not a heavyweight index alone, because a few large stocks can make the index look healthy while the median stock is weak.
- State: any
- Mechanism: Index breadth can hide a weak median stock.
- Source: M:7137-7149
- Codability: EOD-codable. Universe definition; no threshold.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-032** [market] EOD-codable. Your own setup universe is a breadth gauge: percentage of qualified candidates advancing, percentage of triggered setups that follow through, percentage that fail immediately, and whether high-quality setups produce clean action.
- State: any
- Mechanism: The strategy's own success rate is a tailored breadth indicator.
- Source: M:7153-7169; M:890-901
- Codability: EOD-codable. Requires the scanner to log qualified candidates and triggers.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-033** [market] discretionary. Four-layer market read: market cycle, bench strength, objective breadth tools, and own trade feedback. No single layer decides; conflicting layers are read in combination.
- State: any
- Mechanism: Index can look fine while breadth, bench and feedback deteriorate.
- Source: M:835-928
- Codability: discretionary. Layered judgement; each layer has an EOD proxy.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-034** [market] discretionary. Daily situational-awareness note of 4-10 lines, including a falsification line (for example: momentum breakouts are favourable unless breadth deteriorates and the next five qualified breakouts fail). Horizon of 3-5 sessions; do not forecast the index precisely.
- State: any
- Mechanism: Written falsification stops narrative hindsight.
- Source: M:690; M:772-803; M:9287-9293
- Codability: discretionary. The note is human; the falsification test is checkable against logged breakouts.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-035** [market] discretionary. Actionability test for a macro view: state the expected event, the observable trigger, the invalidation, the strategy it changes and the time horizon. If none can be answered, classify it as contextual information, not a trading signal.
- State: any
- Mechanism: Stops persuasive narratives driving the regime process.
- Source: M:809-831
- Codability: discretionary. Checklist applied by the trader.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-036** [market] discretionary. Situational awareness changes strategy priority first, not individual trades: beginners learn market condition -> strategy preference before any size, stop or room change. Do not alter stops, targets or size because of a changing opinion of the market.
- State: any
- Mechanism: Over-management from opinion destroys bull participation.
- Source: M:746-768; M:954-980; M:8817
- Codability: discretionary. Process rule; checkable via change logs of stops and sizes.
- Doc delta: REFINE (doc l.751-753 hard-gates breakouts OFF in CHOPPY; source's first step is strategy priority, not a hard gate.)


### C Stock selection, themes and relative strength

**CK-037** [context] EOD-codable. Stocks-in-play discovery filters: gap of roughly 3%+; net move of roughly 4-5%+; relative turnover around 300%+ of normal. Formulas: Gap% = (Open/PrevClose - 1) x 100; Net% = (Close/PrevClose - 1) x 100; Range% = (High - Low)/Close x 100. These are discovery filters, not trade signals.
- State: any
- Mechanism: Unusual activity marks where money is going today.
- Source: M:1358-1393
- Codability: EOD-codable. Gap, net change and range are from daily OHLC; relative turnover from turnover history.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-038** [context] discretionary. After a stock appears in the scan, answer eight questions: why it moved; whether the catalyst was known; whether it is operationally important; catalyst size vs normal business; new cycle or late reaction; follow-through; whether peers move for the same reason; tradable setup or already extended.
- State: any
- Mechanism: Separates new information from stale or extended moves.
- Source: M:1395-1406; M:1742-1750
- Codability: discretionary. Proxy: catalyst field plus day-2 follow-through.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-039** [context] EOD-codable. Liquidity floor examples (not universal): about Rs 1 crore minimum daily turnover with Rs 3 crore preferred in one discussion; about Rs 5 crore bare minimum in another; Rs 25-30 crore or more preferred when capital needs depth. Source says these change with market structure and account size; the exit route matters more than the number.
- State: any
- Mechanism: Thin names let a small amount of money manufacture the pattern.
- Source: M:1416; M:1795-1799; M:6002-6007; M:9431
- Codability: EOD-codable. 20-day median turnover; the floor itself is unspecified.
- Doc delta: REFINE (doc l.601 sets cap-tier gates Rs 5 cr small / Rs 15 cr mid / Rs 30 cr large; source gives no cap-tier split and no Rs 15 or Rs 30 cr figure.)

**CK-040** [entry] EOD-codable. Exit-route test before entry: expected position / normal traded value / likely failure-day liquidity must allow exit without becoming the market. Check normal rupee turnover, bid-ask depth, slippage, circuit risk and whether the stock trades only on a thin venue. The entry is optional; the exit route is not.
- State: any
- Mechanism: A breakout creates temporary volume that is not an exit route.
- Source: M:1408-1426; M:1783-1826; M:1803-1808
- Codability: EOD-codable. Turnover and failure-day volume are EOD; depth and slippage need intraday data.
- Doc delta: REFINE (doc l.601: share cap min(risk/(E-S), 0.05 x daily volume / days-to-exit). Concept confirmed; the 0.05 factor and days-to-exit formula are not in the source.)

**CK-041** [context] discretionary. Theme test: common economic driver + multiple liquid stocks responding + relative strength + sustained follow-through + new setups appearing = actionable theme. Several stocks being green is not a theme.
- State: any
- Mechanism: Capital flows to a shared reason, not to coincidental moves.
- Source: M:1430-1456
- Codability: discretionary. Proxy: count of liquid group members breaking out within a window (window unspecified).
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-042** [context] EOD-codable. Industry-group screen: begin with roughly the top 30-50 groups; require enough stocks per group; remove groups whose rank is driven by one tiny or illiquid name; identify the real leader by size and relative performance; then wait for a proper setup.
- State: any
- Mechanism: Attention is limited; groups must be meaningful.
- Source: M:1464-1472
- Codability: EOD-codable. Group ranks and member counts are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-043** [context] discretionary. The group leader is not simply rank #1: weigh market cap, relative strength, actual influence on the group, liquidity and chart quality.
- State: any
- Mechanism: A tiny stock can post spectacular numbers without being the institutional leader.
- Source: M:1474-1485
- Codability: discretionary. Proxy: market cap x relative strength within group.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-044** [context] EOD-codable. Behavioural relative strength: judge the stock on the days the market or sector falls hard. Strong behaviour = market falls hard and the stock barely declines; sector weakens and the stock holds a tight range; bad day arrives and the stock refuses to undercut support.
- State: any
- Mechanism: RS is clearest under negative pressure.
- Source: M:1488-1512
- Codability: EOD-codable. Stock return on down-index days versus index return.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-045** [context] discretionary. Right-stock bias grows from: stock cycle stronger than the index; strong theme; unusual relative strength; credible catalyst; persistent demand; liquidity to build and exit the intended size; constructive behaviour before the obvious breakout; sustained attention. A right stock does not waive setup, entry or risk requirements.
- State: any
- Mechanism: Stock selection is a separate research problem from the setup.
- Source: M:1516-1557; M:1857-1872; M:9062-9084
- Codability: discretionary. Subset is EOD (RS, liquidity, theme); the composite is judgement.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Field-manual refinement: FM l.1455-1457 and l.1479: right-stock selection is a separate research problem, not a filter placed before the setup; an imperfect-looking setup in an exceptional stock can outrank a perfect pattern in an ordinary stock.

**CK-046** [psychology-process] discretionary. Extreme selectivity example: about 10-12 important trades a year. The exercise is ranking ideas that deserve scarce capital. Not a universal frequency target; frequency is part of each strategy's economics.
- State: magnitude
- Mechanism: Ranking forces selection over watchlist accumulation.
- Source: M:1551-1557; M:9120-9124
- Codability: discretionary. Trade count is logged; the target is unspecified.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Field-manual refinement: FM l.8889-8891: the 10-12 trades example belongs to a selective, high-conviction style and must not be imported into a velocity strategy whose edge depends on repetition.

**CK-047** [context] EOD-codable. Market-dependent stock vs stock in its own cycle: a stock with its own demand can resist a mediocre index, but it is not immune; breakout quality in market-dependent stocks falls quickly when the market weakens.
- State: any
- Mechanism: Stock-specific demand can temporarily outweigh the index.
- Source: M:1559-1575; M:1324-1331
- Codability: EOD-codable. Relative strength on weak-index days (see behavioural RS).
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Field-manual refinement: FM l.3509-3527: market, industry and stock cycles can conflict; a powerful stock-specific catalyst can temporarily dominate a weak industry or market; judge the actual price response.

**CK-048** [context] discretionary. Leader and laggard are cycle-specific labels, not permanent identities: a leader uses a weak market to carve its bottom and is ready when conditions improve; a laggard keeps falling and only repairs in the later bull. Ask whether it behaves like a leader in the cycle beginning now.
- State: any
- Mechanism: Old performance is not current evidence.
- Source: M:1577-1600; M:950-952
- Codability: discretionary. Proxy: relative strength inside the current cycle window.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-049** [exit] discretionary. Sell on Weakness (SOW) is acceptable only when the stock is highly selective, the objective is magnitude, the position was sized for wider normal reactions and the exit is tied to a meaningful behaviour change. Velocity trades usually sell strength; magnitude tolerates weakness. SOW is not permission to ignore invalidation.
- State: magnitude
- Mechanism: Holding through weakness is only rational for an exceptional stock sized for it.
- Source: M:1603-1617; M:6394-6415; M:9434
- Codability: discretionary. Behaviour change is judged; the sizing precondition is checkable.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-050** [context] EOD-codable. Bench strength = number of genuinely high-quality actionable setups ready to trade; a strong market produces many clean setups and a weak one produces ugly structures and repeated failure. Your watchlist quality is itself a market indicator.
- State: any
- Mechanism: Bench depth reflects the market's health before the index shows it.
- Source: M:1621-1642; M:8594-8596
- Codability: EOD-codable. Count of setups passing the scanner, if the scanner is defined.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)


### D Price behaviour

**CK-051** [context] discretionary. An uptrend is a period in which demand repeatedly dominates supply enough to create ease of upward movement. Higher highs and higher lows are a description, not the essence. Ask which side achieves more result for less effort.
- State: any
- Mechanism: Trend quality is domination plus ease of movement.
- Source: M:1877-1893
- Codability: discretionary. Proxy: progress per bar versus range and volume over a window.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-052** [context] EOD-codable. Ease of movement: judge time as a resource. +20% in 10 sessions with small reactions shows more ease than +20% in 80 sessions with repeated deep reactions. Ease is approximately price progress / time + opposing effort (a comparison, not a formal indicator).
- State: any
- Mechanism: Fewer opposing reactions mean less supply.
- Source: M:1927-1946
- Codability: EOD-codable. Net progress per session and reaction depth; formula is qualitative.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-053** [context] EOD-codable. Effort vs result anomalies. Bullish: large negative pressure with high selling yet the stock barely declines = downside effort failing. Bearish: high positive volume on an apparent breakout attempt with little progress or a poor close = upside effort failing. Use in bottoms, bases, breakouts and trend exits.
- State: any
- Mechanism: Result that contradicts the effort reveals who is no longer in control.
- Source: M:1950-1975
- Codability: EOD-codable. Volume versus range and close location; the thresholds for large or little are unspecified.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-054** [context] discretionary. Perception vs action: a very negative narrative plus selling that cannot make meaningful downside progress suggests selling is losing effectiveness; a very positive, widely known story plus no further upside progress suggests the news is already priced in.
- State: any
- Mechanism: Price response to known information reveals positioning.
- Source: M:1979-2014; M:2001-2005
- Codability: discretionary. Proxy: post-event range and close after a known positive or negative event.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-055** [context] EOD-codable. Volume is context, not a red/green vote. Four questions: how unusual is the volume vs this stock's normal; how wide is the spread; where did price close in its range; what result did the effort produce. Heavy decline volume with immediate recovery can be exhaustion. Heavy breakout volume with a poor close can mean supply absorbed the demand. Never let the colour of the bar decide.
- State: any
- Mechanism: Colour records where the bar closed relative to a reference, not who was buying.
- Source: M:2018-2073; M:2559-2593
- Codability: EOD-codable. Relative volume, spread and close location are EOD.
- Doc delta: CONTRADICT (doc l.101 makes drastic volume dry-up on red candles a non-negotiable trigger; doc l.757 uses Chhirag's Red-vs-Green VDU. Source says colour is a weak comparison.)
- Field-manual refinement: FM l.2373-2395 effort-result table: high volume + large positive spread + strong close = demand urgency; high volume + little upside progress = supply absorbing demand; high-volume decline + immediate recovery = possible exhaustion; high-volume breakout that fails = sellers exited into it; low-volume pullback constructive when downside progress is weak; low-volume advance constructive when supply has disappeared. Colour is never the test.

**CK-056** [context] EOD-codable. Action vs reaction: judge each pullback relative to the impulse that caused it. A small pullback in isolation can be large relative to a small preceding impulse; a strong impulse followed by an immediate wide high-volume selloff is a reason to question the move.
- State: any
- Mechanism: Reaction is measured against the action, not in absolute terms.
- Source: M:2077-2103; M:3392-3420
- Codability: EOD-codable. Ratio of reaction to impulse; the cut-off is unspecified.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-057** [setup] EOD-codable. Price action is the visible event (the breakout); price behaviour is the change that precedes it: volume drying up, candles tightening, red candles losing range, closes improving, green demand bars becoming more frequent, pullbacks failing to progress lower.
- State: any
- Mechanism: A breakout is the action; behaviour is the change in buyers and sellers beforehand.
- Source: M:2105-2127
- Codability: EOD-codable. Range, volume and close trends over bars.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-058** [context] discretionary. Change of character: bullish = decline slows, repeated downside effort stops making new lows, price tightens, support holds, green range expansion appears, and the reaction after it is weak. Bearish = a stock that respected 20 or 50 DMA starts violating it, bounces weaken, formerly weak pullbacks become impulsive, breakouts fail repeatedly, high-volume demand gains little, and an extended stock gaps up and sells off intraday. Behaviour change outranks pattern names.
- State: any
- Mechanism: The change in behaviour is the signal; the label is secondary.
- Source: M:2131-2153; M:6244-6258; M:6467-6475
- Codability: discretionary. Proxy: MA violations, failed breakout count and bounce strength.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-059** [context] discretionary. Multidimensional checklist before giving a chart event meaning: stock vs its own history; vs market; vs industry; current action vs preceding action; effort vs result; behaviour vs catalyst; price progress vs time; liquidity and volatility; objective (velocity or magnitude).
- State: any
- Mechanism: The same candle means different things in different contexts.
- Source: M:2193-2236
- Codability: discretionary. Each item has an EOD comparison; the combination is judgement.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-060** [context] discretionary. Conditional truth: read rules as IF context X AND behaviour Y THEN action Z is favoured. Same tight base: higher priority when market strong, sector leading, RS rising, fresh trend and volume drying; lower priority when market weak, sector lagging, RS falling, mature trend, distribution and repeated failed pivots. The shape is unchanged; the evidence changes its meaning.
- State: any
- Mechanism: Context changes the expected value of an identical shape.
- Source: M:2239-2301
- Codability: discretionary. Context labels are EOD-codable; the weighting is a judgement.
- Doc delta: REFINE (doc l.751-753 hard-gates standard breakouts OFF in CHOPPY; source expresses conditionality as priority weighting, not a hard OFF gate.)

**CK-061** [context] EOD-codable. Moving averages as rate-of-ascent gauges: repeated riding of 10/20 DMA = fast ascent; working around 50/60/70 DMA = slower ascent. The exact period matters less than the rhythm. Choose the average the stock has actually respected; do not choose by habit or search for a magic period.
- State: any
- Mechanism: An average summarises trend rhythm; it does not cause support.
- Source: M:2305-2327; M:2510-2531; M:6198-6213; M:9437
- Codability: EOD-codable. Respect test: share of pullbacks that held each average.
- Doc delta: REFINE (doc l.173 and l.181 use fixed averages (21 EMA two-close rule; 10 EMA trail) as rules; source says select the average per stock.)
- Field-manual refinement: FM l.2161 treats 60, 63, 65 and 70 as near-equivalent (exact period matters less than rhythm); FM l.2317 cites 10 for very fast stocks and l.2318-2319 cites 20 or 50 for slower ones.

**CK-062** [exit] discretionary. A moving-average break is an event, not a complete interpretation. Judge it with relative strength, the breadth collapse behind it, whether volume is proportional to downside, how fast the stock stabilises and whether its industry is still strong. A 50 DMA break can be relative strength when the market collapses and the stock barely falls.
- State: any
- Mechanism: Absolute events can carry relative meaning.
- Source: M:2189-2231; M:2531-2541
- Codability: discretionary. Breadth and relative-strength inputs are EOD; weighting is judgement.
- Doc delta: REFINE (doc l.173, l.181 treat a fixed MA break as the rule; source says it is context.)

**CK-063** [context] discretionary. Anticipative vs reactive: prepare for a possible turn when the rate of decline slows, downside effort stops working, a shakeout fails, tightness appears and a first demand impulse appears. Anticipation must be evidence-based; act only when a predefined trigger makes the risk acceptable.
- State: any
- Mechanism: Earlier recognition of developing behaviour, not prediction.
- Source: M:2331-2357; M:6700-6741
- Codability: discretionary. Each listed sign is EOD-checkable; the combination is judgement.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-064** [psychology-process] discretionary. Before adding a borrowed rule, ask: where it came from; what problem it solved; the author's horizon; whether I already measure the same thing; whether combining it improves decisions or only reduces the trade count. Do not require two rules that measure the same thing.
- State: any
- Mechanism: Stacked rules from different frameworks can contradict each other.
- Source: M:2361-2393; M:500-512
- Codability: discretionary. Governance step, checkable in the rule register.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Field-manual refinement: FM l.419-433: separate the assumption from the implementation. Example: assumption = rapid demand expansion after tightness can continue; implementations = buy after a 4% move, buy a prior-day high after volatility contraction, buy the intraday turn from a rising short MA. Keep the assumption; test the implementation.

**CK-065** [context] discretionary. Present behaviour outweighs old history: history gives context; recent and current behaviour show what is changing. A stock with terrible history that stops falling on fresh bad news may be discounting it; a stock with great history that stops rising on fresh good news may be signalling the opposite.
- State: any
- Mechanism: Price reveals new information the old history does not.
- Source: M:2397-2422; M:2543-2555
- Codability: discretionary. Proxy: reaction to the latest news versus prior news.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-066** [context] discretionary. Causal chain: a change in perceived value changes willingness to buy or sell; that creates a liquidity imbalance; price moves. Value can attract liquidity, and liquidity moves price. Price behaviour infers hidden changes in willingness to act; it cannot identify the participant.
- State: any
- Mechanism: Mechanism for why behaviour is read instead of valuation.
- Source: M:2426-2468; M:2470-2487
- Codability: discretionary. Mechanism, not a directly codable trigger.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-067** [entry] EOD-codable. A breakout is a change of behaviour from range to trend, not a horizontal line: it can occur through a pivot, a tight area around a moving average, a shakeout and turn, an intraday high, a narrow late-day range or an EP reassessment. Buying a turn out of a tight 20-day pullback is conceptually similar to a base breakout.
- State: any
- Mechanism: The transition from balance to directional demand is the edge.
- Source: M:2489-2508
- Codability: EOD-codable. Range transition is measurable from closes and ranges.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-068** [context] discretionary. Informed vs emotional behaviour is the distinction (not institution vs retail). Emotional anchors: how far the stock has already fallen, prior profit, the price paid, a famous opinion, fear after a headline, excitement after a large move. You cannot identify the participant from a candle.
- State: any
- Mechanism: Explains why identical price action can have different follow-through.
- Source: M:2470-2487; M:1921-1923; M:8955-8969
- Codability: discretionary. Interpretive; not a codable trigger.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)


### E Bases

**CK-069** [setup] discretionary. A base is a supply-absorption process, not a shape. Sequence: prior advance -> supply release -> selling exhaustion -> automatic rally -> time correction or frustration -> optional shakeout -> tightness and volume contraction -> first clear demand expansion -> right-side development -> breakout. Shape is secondary to whether fear, exhaustion, time correction, tightness and renewed demand occurred.
- State: any
- Mechanism: Supply must be absorbed; the base is evidence of absorption.
- Source: M:2756-2794; M:3075-3120
- Codability: discretionary. Depth, duration, contraction and demand expansion are EOD proxies; the sequence is judged.
- Doc delta: CONFIRM (doc l.101 requires depth-versus-time evaluation; the process framing matches.)

**CK-070** [context] EOD-codable. Confirm a real prior advance before calling a base: an actual trend exists; supply was created by prior profit; the stock is near an important transition; it is Stage 1 accumulation or a continuation base; there is a reason for demand to emerge. Without a prior advance, sideways structures become pattern matching.
- State: any
- Mechanism: A base consolidates something.
- Source: M:2798-2810
- Codability: EOD-codable. Prior-advance size is not specified in the source.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-071** [setup] EOD-codable. Price correction and time correction are different tools: price correction removes supply through loss and fear; time correction removes it through frustration and reduces urgency to sell. A strong base often needs both; a V-shaped recovery with no time for absorption can leave unstable positioning.
- State: any
- Mechanism: Fear and boredom each release supply.
- Source: M:2698-2750; M:3081-3085
- Codability: EOD-codable. Depth and duration are measurable; no threshold in the source for a valid base.
- Doc delta: CONFIRM (doc l.101 depth against consolidation time; matches. Doc's numeric depth thresholds are not in source.)
- Field-manual refinement: FM l.2839: a holder may tolerate a 10-20% drawdown for a while, and months without progress can still make them sell without a large price decline. Time correction is therefore measured partly in drawdown depth.

**CK-072** [setup] discretionary. Cup-and-handle behavioural zones: left side = larger, faster red candles on higher volume (supply); bottom = smaller ranges, overlapping candles, lower volume, support wicks (absorption); right side = more green candles, closes toward highs, pockets of tightness (demand returns); handle = final tight area near the upper right, which gives a tight invalidation and a lower-risk entry than chasing the breakout.
- State: any
- Mechanism: Each zone shows who controls the auction at that point.
- Source: M:2814-2860
- Codability: discretionary. Zones are EOD-observable; the handle depth is not specified.
- Doc delta: CONFIRM (doc l.103 lists Cup & Handle as a base type; the source base type matches. Mapping to an IPO deep-wide class is not in the source.)

**CK-073** [setup] discretionary. VCP: do not worship the contraction count. Each reaction should require less price damage, so supply is becoming less effective. The stylised -25%, -7%, -5% example is illustrative. Read declining volatility, reduced volume, shorter negative legs, improving support and less selling per unit of effort.
- State: any
- Mechanism: Declining effectiveness of supply, not a count.
- Source: M:2862-2886; M:3550-3562
- Codability: discretionary. Successive pullback sizes are measurable; no count rule exists.
- Doc delta: CONTRADICT (doc l.101 mandates successive contractions T1>T2>T3 for any base with depth above 10%; source says the count is not the point and gives no 10% trigger.)

**CK-074** [setup] EOD-codable. Flat base: works off supply through time more than through a deep correction. Desired characteristics: narrow range, repeated support, quiet volume, small candles, limited downward progress, clear upper boundary, orderly behaviour. Invalidation can remain relatively close.
- State: any
- Mechanism: Time and tightness release supply.
- Source: M:2890-2904
- Codability: EOD-codable. Range percent and volume ratio are EOD; thresholds unspecified.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-075** [entry] discretionary. Double bottom: the undercut matters more than the letter W. Study the first decline, the automatic rally, the second test, whether the second decline needed much effort, whether it made meaningful downside progress, whether an undercut flushed supply, and whether the turn shows decisive demand. Do not buy a W shape blindly.
- State: any
- Mechanism: A failed second breakdown is the tradeable information.
- Source: M:2908-2922; M:3156-3169
- Codability: discretionary. Proxy: second-low undercut then reclaim close.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-076** [entry] EOD-codable. Shakeout / spring: useful only if it undercuts an obvious support, triggers stops, fails to continue lower, reverses with strength and is followed by supportive action. The required element is failure of the breakdown; do not call every support break a shakeout.
- State: any
- Mechanism: Stops below support are harvested and the breakdown fails.
- Source: M:2926-2938
- Codability: EOD-codable. Close back above the undercut level after a breach.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-077** [setup] discretionary. Line of supply: a repeated reaction boundary; when price repeatedly reacts at a similar line, tightens underneath it, then breaks with decisive demand, character has changed. Progressively weaker reactions into the line matter more than the line itself.
- State: any
- Mechanism: Declining reactions into resistance show supply is weakening.
- Source: M:2942-2963
- Codability: discretionary. Line drawing is discretionary; proxy is successive reaction highs.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-078** [entry] EOD-codable. Inside bars are tightness tools, not automatic entries. Useful only in the right part of a valid base, after prior supply contraction, near a meaningful trigger, with appropriate context. Buying every inside-bar high is explicitly inconsistent with the framework.
- State: any
- Mechanism: An inside bar is a pause, which matters only inside a valid structure.
- Source: M:2967-2980
- Codability: EOD-codable. Inside-bar detection is EOD; the context tests are partly discretionary.
- Doc delta: REFINE (doc l.101 and l.179 use a WIB in a 4-8 week base as an early entry with micro-stop; the conditional logic is in the source, but the 4-8 week and micro-stop numbers are not.)

**CK-079** [exit] discretionary. Smaller-degree structures between major bases (small flag, short stroke, tight area, continuation pocket pivot) can be tradable but carry smaller expected objectives than a proper major base. Trade the degree of the setup actually entered; do not expect a full new Stage 2 campaign from a small swing setup.
- State: any
- Mechanism: Less time and price correction has absorbed less supply, so the move is smaller.
- Source: M:2984-3014; M:3171-3190
- Codability: discretionary. Degree classification is a judgement; proxy is base duration and depth.
- Doc delta: REFINE (doc l.101 and l.103 expect large objectives from short structures (WIB asymmetric, shallow-narrow +200%); source says smaller-degree structures have smaller objectives. Shallow-narrow is velocity in the addendum, so the claim is not fully contradicted.)

**CK-080** [context] EOD-codable. 200-DMA as a pivotal area: during a major bottoming process, a stock that refuses further downside near the long average, with rising turnover and no easy new lows, can be a line of least resistance. Context only; do not buy every 200-DMA touch; the trade still needs behavioural evidence and defined invalidation.
- State: bear to bottoming
- Mechanism: Relative strength during a bear is carving a bottom.
- Source: M:3016-3038; M:9175-9179
- Codability: EOD-codable. Distance to 200-DMA and turnover trend are EOD; the trigger is discretionary.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-081** [context] EOD-codable. Overhead supply has three sources: trapped holders above price (weakens with time, deep declines, ownership change, value-unlocking events); built-up supply from profitable holders below price (very relevant after a large advance); fresh event-driven supply. Recent trapped holders are relevant, very old deep-trapped holders may be gone, and round-number profit-taking is a reference effect.
- State: any
- Mechanism: Supply is dynamic, not a static horizontal line.
- Source: M:2647-2694; M:3042-3073
- Codability: EOD-codable. Recent-high distance and profit-holder proxies are partly EOD; holder age is not observable.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-082** [entry] EOD-codable. Effort-result bottom: when negative market or news pressure is strong and price spends effort trying to go lower but gains no downside result, the bottom may be maturing; wait for the turn before acting.
- State: any
- Mechanism: Repeated negative effort without a lower low exhausts sellers.
- Source: M:4892-4902
- Codability: EOD-codable. Count of lower lows despite high-volume down bars.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)


### F Pocket pivots

**CK-083** [entry] EOD-codable. Pocket pivot = early demand expansion out of tightness. Pattern: tightness + volume dry-up + decisive range expansion + strong close + weak reaction afterwards. A strong pocket pivot has a large body, strong close, heavy volume relative to the tight area, little upper rejection and one-way dominance. The bar is the confirmation, not necessarily the best entry.
- State: any
- Mechanism: Quiet-to-expansion transition shows renewed demand.
- Source: M:3194-3218; M:3505-3516
- Codability: EOD-codable. Range, close location and volume ratio are EOD; the volume multiple is not given.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-084** [entry] EOD-codable. Classical 10-day volume-signature rule: treat as an optional mechanical screen. The behavioural requirement is the transition from quiet to expansion. The manual does not reproduce the classical rule's exact formula beyond the 10-day reference.
- State: any
- Mechanism: The quiet-to-expansion transition is the traded behaviour.
- Source: M:3222-3248
- Codability: EOD-codable. Only codable if the classical formula is supplied; the formula itself is unspecified in this source.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-085** [entry] EOD-codable. Tightness before the first pocket pivot: working examples of 5, 7 or 10 days of sufficiently tight action. The principle matters more than the count: there must be enough quiet that the expansion is distinct from what came before it.
- State: any
- Mechanism: Quiet state must be distinct for the expansion to mean demand.
- Source: M:3280-3293; M:3246-3248
- Codability: EOD-codable. Count of tight-range days; the minimum count is an example.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-086** [entry] EOD-codable. First pocket pivot vs continuation pocket pivot: the first (FPP) comes after a base when 10/20/50 averages have converged, often after touching or briefly undercutting them; the continuation (CPP) comes after an established uptrend on a mild pullback toward a rising 10/20 zone. Upward wedging away from the average before the pivot is a warning, not a buy.
- State: FPP: base; CPP: established trend
- Mechanism: Lifecycle location decides which pivot it is.
- Source: M:3296-3388; M:3530-3548
- Codability: EOD-codable. Average slope and convergence are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-087** [entry] EOD-codable. Action-reaction test after a pocket pivot: healthy = big demand candle followed by a small low-volume pullback without losing the pivot; suspect = big demand candle followed by an immediate wide high-volume red bar and deep retracement (apparent demand did not establish control).
- State: any
- Mechanism: What follows the pivot is part of the signal.
- Source: M:3392-3420
- Codability: EOD-codable. Next-bar range, volume and retracement depth; depth threshold unspecified.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-088** [sizing] EOD-codable. Build a magnitude position through the right side with new evidence: first pocket pivot, then a tight-area break, then handle or cheat, then final breakout. This is pyramiding through new evidence, not averaging down. Velocity setups do not scale this way; a later trigger is a separate trade.
- State: magnitude
- Mechanism: Each add is a fresh tendency with its own invalidation.
- Source: M:3422-3433; M:3596-3623; M:6086-6091
- Codability: EOD-codable. Each add trigger is an EOD event; no universal quantity ladder exists in the source.
- Doc delta: REFINE (doc l.615 cites a leg 1 bought at support inside the base (Pryzby/Wright); this manual gives no leg-1-at-support rule and no universal add ladder.)

**CK-089** [sizing] EOD-codable. Adds only on a fresh valid setup, intact stock behaviour, a known invalidation and a plan for total portfolio risk. Do not add because price moved against you; that is averaging down, not pyramiding.
- State: any
- Mechanism: Averaging down on a losing position compounds the loss.
- Source: M:3614-3621; M:6101-6105
- Codability: EOD-codable. Add-below-entry test is EOD.
- Doc delta: CONFIRM (doc l.617 requires a hard code block on adds below initial entry; the principle matches. The block itself is the doc's implementation.)

**CK-090** [entry] EOD-codable. Entry on a confirmation-efficiency continuum: pre-emptive (strong right-stock bias, tightness, close invalidation, shakeout has tested supply; reduce initial risk), turn entry, prior-day or tight-area high, standard pivot breakout, late-day intraday breakout. Goal: enough confirmation before reward-to-risk collapses.
- State: any
- Mechanism: Earlier entries have cheaper stops and more false starts.
- Source: M:5302-5345
- Codability: EOD-codable. Levels are EOD; late-day breakout needs intraday data.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)


### G Episodic pivots

**CK-091** [context] discretionary. An EP is a value-unlocking event: new information (earnings surprise, order, policy, regulatory, corporate event, operational inflection, unexpected news) revises the stock's expected path sharply and the information was not discounted in the prior price.
- State: any
- Mechanism: Repricing from a new information shock.
- Source: M:3627-3645; M:3649-3674
- Codability: discretionary. Catalyst classification needs news data; surprise magnitude is a proxy.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-092** [context] EOD-codable. An EP is not defined by an overnight gap. One popular entry pattern is not the EP; the EP may appear as a gap, intraday news reaction, opening-range breakout, gap base, first daily pullback, flag, short stroke, tight continuation, undercut-and-rally or failure reversal. If the textbook opening entry is missed, wait for the next valid structure.
- State: any
- Mechanism: The event is the repricing; the gap is only one structure inside it.
- Source: M:3676-3722; M:3697-3701
- Codability: EOD-codable. Gap is EOD; event detection is not.
- Doc delta: CONTRADICT (doc l.595 defines EP_EVENT by next-day opening gap of 5% or more (Pryzby-attributed); the Chhirag source states an EP is not defined by an overnight gap.)

**CK-093** [entry] needs-intraday. EP entry method 1 (opening-range trigger): after a strong gap or reaction, define an opening range, buy a break of its high, and use the range beneath as invalidation. No sacred window: use a clearly defined rule that matches the strategy.
- State: EP
- Mechanism: The first auction defines immediate supply and demand.
- Source: M:3723-3736; M:4044-4046; M:9466
- Codability: needs-intraday. Opening range is intraday; duration not given.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-094** [entry] needs-intraday. EP entry method 2 (gap base): if the gap is too volatile, let price make its first intraday pullback or base, observe whether selling pushes materially lower, wait for reassessment, buy the break of the small base.
- State: EP
- Mechanism: Reassessment gives a cleaner invalidation than the first spike.
- Source: M:3740-3750
- Codability: needs-intraday. Intraday base structure.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-095** [entry] EOD-codable. EP entry method 3 (first daily pullback): after the event, wait for the first controlled pullback with weak reaction, then enter when demand reappears. Useful when the gap was missed or extended.
- State: EP
- Mechanism: Demand returning after a controlled reset.
- Source: M:3753-3764
- Codability: EOD-codable. Daily pullback and reclaim.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-096** [entry] EOD-codable. EP entry method 4 (flag or short stroke): the catalyst supplies the value change; the short flag or stroke after the fast impulse supplies a risk-defined entry at the renewed breakout.
- State: EP
- Mechanism: Fast impulse, short correction, renewed breakout.
- Source: M:3766-3776
- Codability: EOD-codable. Flag geometry is EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-097** [entry] EOD-codable. EP entry method 5 (undercut-and-rally): after the event, price pulls back below an obvious event or base low, fails to continue, reclaims, and the reversal becomes the entry. Not 'buy because it fell'; the edge is the failed breakdown after a genuine catalyst.
- State: EP
- Mechanism: Failed breakdown after a catalyst traps sellers.
- Source: M:3778-3793
- Codability: EOD-codable. Undercut then reclaim close.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-098** [entry] EOD-codable. EP entry method 6 (failure reversal): if the first attempt breaks down, exhausts selling, stops making downside progress, reclaims an important level and gives a strong turn, the reversal can be a trade. Price confirmation is required; the catalyst alone is not enough.
- State: EP
- Mechanism: Failed expectations can trap participants into a new imbalance.
- Source: M:3795-3811; M:4025-4031
- Codability: EOD-codable. Reclaim close and turn bar are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-099** [context] EOD-codable. Judge an earnings EP beyond EPS: surprise context (strong result matters more when prior quarters were weak); sales acceleration; operating margin expansion; operating leverage; quality of profit (operations, margins, real revenue vs tax, other income or exceptional items); consolidated numbers where they represent the business; QoQ and YoY.
- State: EP
- Mechanism: Catalyst quality decides whether the repricing is real.
- Source: M:3813-3870; M:4115-4156
- Codability: EOD-codable. Needs quarterly financials; thresholds not in source.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-100** [context] EOD-codable. Base effect: a headline growth rate can reflect a weak comparison quarter. Ask what the next quarter compares against, whether current momentum can beat that harder comparison, and whether price already discounts the improvement.
- State: EP
- Mechanism: Growth decays when the comparison base rises.
- Source: M:3873-3897; M:4077-4087; M:4162-4166
- Codability: EOD-codable. Prior-year quarter figures are needed.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-101** [exit] EOD-codable. Good earnings can produce a bad trade: strong results + breakout attempt + high volume + poor close or failure = possible distribution or priced-in event; event-day failure is objective evidence that large supply appeared despite favourable information. Do not argue with the price because the earnings were good.
- State: EP
- Mechanism: Expectations were already positioned; the announcement provided liquidity for sellers.
- Source: M:3901-3925; M:6554-6571
- Codability: EOD-codable. Volume, range and close on the event day.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-102** [context] EOD-codable. Anticipated vs unanticipated event: if the stock already ran into the event and then sells off or fails to advance on good news, the event was priced in. Observe the reaction to the event, not only the event.
- State: EP
- Mechanism: Pre-event run-up consumes the surprise.
- Source: M:6530-6552
- Codability: EOD-codable. Pre-event return versus post-event reaction.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-103** [context] EOD-codable. Setups after an EP: the EP is a repricing process. After a large move, price may base and break (reassessment), form a tight post-event shelf with no downside, or hold the earnings-day high as a reference. The earnings-day high remains useful only while price has not moved far away and the original thesis is alive; do not use it weeks later once character has changed.
- State: EP
- Mechanism: Digestion lets both sides reassess new information.
- Source: M:3968-4012; M:4004-4010
- Codability: EOD-codable. Distance from the event-day high is EOD; 'too far' is unspecified.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-104** [context] discretionary. Theme-level EP sequence: catalyst -> first leader explodes -> capital seeks related capacity -> secondary leaders -> late names participate -> theme crowded and upside narrows. Identify where you are in that sequence.
- State: EP theme
- Mechanism: Large capital cannot fit one stock and spills into related names.
- Source: M:4089-4111
- Codability: discretionary. Proxy: count of theme members breaking out in order.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-105** [context] discretionary. Fundamentals are selective: ordinary technical continuation does not need deep fundamentals; an EP or magnitude trade needs them to test whether the catalyst is a real shock. Fundamentals are catalyst-quality filters, not replacements for the price trigger. If price reaction is poor, do not argue with it.
- State: any
- Mechanism: Fundamentals explain the story; price shows whether capital agrees.
- Source: M:7173-7218; M:4187-4204
- Codability: discretionary. Catalyst-quality checks; price reaction is EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-106** [context] discretionary. Ignorance can be an opportunity, but do not romanticise it. Process: notice abnormal behaviour; investigate; look for a plausible catalyst or changing business context; evaluate liquidity and structure; trade only if risk geometry works. Never convert lack of information into certainty about insider buying.
- State: any
- Mechanism: Unexplained urgency suggests information, but it is not itself bullish.
- Source: M:4206-4222
- Codability: discretionary. Process rule; investigation is human.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)


### H Velocity and short-term setups

**CK-107** [context] EOD-codable. Momentum Burst is a velocity strategy: tight risk, fast movement, high R, quick capital recycling. Entry quality and stop distance dominate; scale-in rules differ from positional trades; selling into strength is natural.
- State: velocity
- Mechanism: Velocity trades need geometry, not only a pattern.
- Source: M:4226-4244
- Codability: EOD-codable. Stop and R are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-108** [stop] EOD-codable. Momentum Burst entry-to-stop distance of 2.5% or less (strategy-specific example). Geometry: a 1% stop needs about a 10% move for 10R; 2% needs 20%; 3% needs 30%. Wider stops need much larger absolute moves for the same R.
- State: velocity
- Mechanism: Stop width sets how far the stock must travel to reach a given R.
- Source: M:4248-4266; M:8365; M:6010
- Codability: EOD-codable. Entry-to-stop percent is EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-109** [exit] EOD-codable. Momentum Burst de-risk example: at about 4R, book about 25% of the position, realising about 1R. Alternatively move the stop to breakeven. Do not move the stop so tight that a normal reset removes the runner after a partial.
- State: velocity
- Mechanism: Realised profit offsets original risk while keeping a runner.
- Source: M:4282-4307; M:6026-6036; M:8371-8375; M:8890-8891
- Codability: EOD-codable. R multiple and position fraction are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-110** [entry] EOD-codable. Momentum Burst is a scanner, not a buy button: a large percentage move finds stocks capable of urgent movement; enter efficiently around tightness. The percentage should adapt to price, float, market cap, liquidity, ATR and circuits; a dollar-breakout variant suits high-priced, lower-volatility stocks.
- State: velocity
- Mechanism: Urgency is discovered by the move; entry is taken from tightness.
- Source: M:4309-4325; M:4409-4428; M:3566-3578
- Codability: EOD-codable. Percent thresholds per stock are not given; they must be calibrated.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Field-manual refinement: FM l.3913-3931 and l.4041-4045: the percentage adapts to price, float, market cap, liquidity and ATR. Example: a Rs 50 small-cap and a Rs 5,000 large-cap should not share one percentage; a dollar-breakout (absolute move) suits high-priced, lower-volatility stocks.

**CK-111** [setup] EOD-codable. 3-past-3 / tight daily scan: today's range roughly within 3% in a linear, constructive stock; looks for a next-day expansion. Validate the exact implementation; the name is not the point.
- State: velocity
- Mechanism: Very tight daily action in a constructive stock precedes expansion with a small invalidation.
- Source: M:4327-4339; M:9389
- Codability: EOD-codable. Daily range percent.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-112** [entry] needs-intraday. 2-at-2 tightness scan: stock still within roughly a 2% intraday range around 2:00 PM; a late break of the intraday high can be the entry (late-day expansion avoids morning noise). Treat 2% and 2:00 PM as the historical implementation, not a law.
- State: velocity
- Mechanism: Late-session compression before expansion.
- Source: M:4341-4365; M:5989-6000; M:9390
- Codability: needs-intraday. 2:00 PM range needs an intraday bar.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)


### I Linear, power play, short stroke

**CK-113** [setup] EOD-codable. Power Play: an exceptional impulse followed by a brief, controlled pullback in which buyers return quickly. The reaction must be disproportionately weak relative to the action, retracement limited relative to the surge, tightness rather than violent back-and-forth. The exact number of pullback days is less important than the action-reaction relationship. Not a climactic extension.
- State: velocity; fresh powerful move
- Mechanism: Demand was so forceful that supply never regained control.
- Source: M:4430-4443; M:4541-4577; M:8495-8506
- Codability: EOD-codable. Retracement as a share of the impulse is EOD; the threshold is not given.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-114** [entry] EOD-codable. Power Play entry: wait for the reaction to show supply is not taking control. Entry from a tight-area turn, prior-day-high break, continuation pocket pivot or brief flag break with a defined invalidation. Do not enter after a second large expansion has already destroyed reward-to-risk.
- State: velocity
- Mechanism: Enter when momentum restarts.
- Source: M:4578-4590; M:8510-8514; M:8522-8524
- Codability: EOD-codable. Break levels are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-115** [stop] EOD-codable. Power Play invalidation: the pullback becomes aggressive; range expands downward; selling effort starts producing large downside progress; momentum is not regained; the reaction consumes too much of the prior impulse; or the original move was already climactic. Stop sits below the reset or the level whose failure shows the reset is a real correction.
- State: velocity
- Mechanism: Brief reaction becomes a real correction when it consumes the impulse.
- Source: M:4592-4603; M:8516-8518
- Codability: EOD-codable. Consumed-impulse ratio is EOD; threshold unspecified.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-116** [setup] EOD-codable. Short stroke: very strong impulse plus very weak correction = continuation pressure. The correction is short, tight, with weak opposing volume, little retracement and rapid resumption. The same structure after a very long advance, parabolic acceleration or repeated extensions can be late and climactic; avoid short strokes after an extreme climax unless the strategy trades late-stage continuation.
- State: velocity; healthy trend
- Mechanism: Weak opposing urgency during a pause.
- Source: M:4787-4828; M:8445-8464
- Codability: EOD-codable. Retracement and volume ratio are EOD; thresholds unspecified.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-117** [context] EOD-codable. Linear stock: above 10, 20 and 50 DMA (200 DMA where history exists), moving averages aligned, impulsive upswings, controlled reactions, repeated respect of a moving-average rhythm, limited random gaps, enough liquidity. Linearity is a language the stock speaks, not simply an uptrend: a clean downtrend repeatedly rejected from 10/20 DMA is still linear.
- State: any
- Mechanism: The framework can interpret only structure the stock repeatedly expresses.
- Source: M:4628-4684; M:4734-4741
- Codability: EOD-codable. Moving-average stack and gap count are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-118** [entry] EOD-codable. Linear entry: identify a clean established trend, wait for an orderly pullback with small or weak reaction candles, watch 10/20/50 DMA as context, buy the turn when demand reappears, and invalidate if the behaviour defining the linear trend is decisively lost. Do not buy because price touched an average; you need the reaction.
- State: linear
- Mechanism: Renewed demand from the rhythm, not faith in a line.
- Source: M:4698-4711; M:4759-4770
- Codability: EOD-codable. Turn is EOD (close back above prior high or MA).
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-119** [exit] EOD-codable. Linear management example: take partial profit around 3-5R; trail the remainder with about the 10 DMA. This is an example, not a formula. Let the same behaviour that justified the trend define when it has changed.
- State: linear
- Mechanism: Trend defined by behaviour, so the exit uses the same behaviour.
- Source: M:4715-4726
- Codability: EOD-codable. R and 10-DMA close are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-120** [context] EOD-codable. Weekly operating universe: find a small list of clean linear stocks once a week and trade their orderly pullbacks repeatedly. Scan once, trade many times: one linear leader can yield a first pocket pivot, continuation pocket pivot, momentum burst, short stroke, 10/20 DMA pullback, tight shelf and base breakout.
- State: any
- Mechanism: Repeated trades in a familiar stock beat constant re-scanning.
- Source: M:4730-4757
- Codability: EOD-codable. Weekly screen on linearity criteria.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-121** [exit] EOD-codable. Trail each stock by its own character: a stock that respected the 20 DMA for months makes a meaningful break matter; a stock that violates the 20 DMA but respects the 50 DMA should not be exited on the 20 DMA. Trail derived from prior reactions, objective, stage and current market.
- State: any
- Mechanism: Calibration to each stock's history.
- Source: M:4772-4786; M:6198-6222
- Codability: EOD-codable. Respect test per average.
- Doc delta: REFINE (doc l.173 and l.181 use a fixed 21-EMA or 10-EMA trail; source derives the trail per stock.)


### J Reversals and climactic action

**CK-122** [entry] EOD-codable. Parabolic long / bottom bounce: a short-term reversal after intense selling. Market-level conditions: two or three intense down days; very negative 4% breadth; short-MA breadth washed out; 50/200 DMA breadth still showing bull structure; high turnover or panic. Stock-level: wait for selling deceleration, a turn, a reclaim, a small tight area or a failed continuation lower. Do not catch the falling knife.
- State: bull market with extended bear swing
- Mechanism: Shorts have large profits and stop adding; bottom buyers absorb the supply.
- Source: M:4481-4517; M:4834-4866
- Codability: EOD-codable. Down-day count, breadth and turn are EOD; intense is not quantified in the source.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-123** [exit] EOD-codable. Parabolic long is a short-term edge, not evidence the long-term downtrend ended. Variant 1 (intense selling inside a strong structure) offers better R:R; Variant 2 (inside an already weak structure) fizzles faster, so manage faster. Book most of the position rather than turning a dead-cat bounce into an investment.
- State: reversal
- Mechanism: Sponsorship in the stock determines whether the bounce lasts.
- Source: M:4483-4521; M:8435-8441
- Codability: EOD-codable. Structure test is EOD; 'most of the position' is unspecified.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-124** [entry] EOD-codable. Undercut-and-rally: an obvious low is undercut, stops are triggered, there is no continuation, price reclaims, and the reclaim is a potential long trigger. The failed breakdown is the information.
- State: reversal
- Mechanism: Sellers at the low are trapped by a failed breakdown.
- Source: M:4870-4888; M:3778-3791
- Codability: EOD-codable. Undercut then reclaim close.
- Doc delta: CONFIRM (doc l.73 and l.187 list Undercut & Rally as an active setup; the setup exists in the source. The choppy-only gate is not in the source.)

**CK-125** [entry] EOD-codable. Reversal safety: do not buy because a stock fell a lot. Require downside momentum deceleration, repeated selling failing to make new lows, a failed undercut, a strong turn candle, a reclaim of a reference level and improving action-reaction. Prefer behavioural confirmation over catching the exact low.
- State: reversal
- Mechanism: Confirmation separates a bounce from a base.
- Source: M:4853-4866
- Codability: EOD-codable. Each condition is an EOD check.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-126** [context] EOD-codable. Climactic action signs: price accelerates sharply, angle steepens, daily ranges expand, FOMO grows, bases shorten or vanish; in extreme examples price rises about 50-60% in only 5-10 sessions, sometimes in circuits. Climax is a change of behaviour, not extra bullishness forever.
- State: late bull, extended
- Mechanism: Late-stage emotional acceleration.
- Source: M:4906-4925
- Codability: EOD-codable. 5-10 session return and range expansion are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-127** [exit] discretionary. Take profit when climactic evidence appears: first large gap-up after a long extension; intraday selloff after that gap; first sharp reaction after a vertical run; a major round-number hit while highly extended; or behaviour no longer resembling the prior orderly trend. Rebuy after a proper new base.
- State: late bull, extended
- Mechanism: Strength exits capture the climax before the full reversal.
- Source: M:4927-4939
- Codability: discretionary. Gap, intraday reversal and behaviour change; partly EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-128** [exit] EOD-codable. Round numbers (examples 1,000 and 10,000): holders use them as profit targets, so the stock can face profit taking. Strongest when the stock is already highly extended, the level is reached for the first time, or the move is near-vertical. Not a law that round numbers reject price.
- State: late bull, extended
- Mechanism: Psychological reference points attract profit-taking.
- Source: M:4943-4966; M:8921-8923
- Codability: EOD-codable. Level list plus distance to level.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-129** [market] EOD-codable. Extension heuristic: about 12% above the 50 EMA in normal situations (an older rule of thumb); the 20 EMA is the faster short-term reference. Not a universal sell signal. It warns that supply had less chance to reset, R:R for fresh entries worsens, and a smaller continuation setup deserves a smaller objective.
- State: any
- Mechanism: Far from the trend rhythm means less base time to absorb supply.
- Source: M:4968-4996; M:9132-9138
- Codability: EOD-codable. Distance from 50 EMA is EOD; 12% is a historical reference.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Note: doc l.173 has an unlabelled trim rule at >20% above 5-EMA (not Chhirag-attributed); not the same figure.

**CK-130** [market] discretionary. '3 ISV extended' (older label): extension of three ISV while testing a psychological level. The ISV calculation is not defined well enough in the source to reconstruct. Preserved principle only: sharp prior run + substantial extension + psychological level can make a reaction more likely.
- State: any
- Mechanism: Reference-level profit taking after an extended run.
- Source: M:4992-4996; M:9140-9152; M:9463
- Codability: discretionary. ISV is undefined in the source; the rule cannot be coded. Numbers unspecified in source.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-131** [exit] EOD-codable. Shooting-star-type rejection (behavioural, not candle name): a high-volume bar pushes above a tested supply or psychological area and closes back down. Short-term reaction becomes more likely; if the larger trend is constructive, expect a base rather than a collapse. A bearish-looking candle can be a local reaction without a trend reversal.
- State: any
- Mechanism: Large effort above the level fails to hold the advance.
- Source: M:9154-9173; M:4992-4994
- Codability: EOD-codable. Bar shape and volume ratio; thresholds unspecified.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)


### K Weak-structure and short-side setups

**CK-132** [setup] EOD-codable. Weak structure short: fast decline -> weak bounce -> bounce turns down -> short the turn. Not a breakdown chase. Best candidates: exhausted former Stage 2 leaders, stocks that broke important structure, linear downtrends, late-bull or bear-market names, stocks with negative catalysts after a mature advance. Stop sits above the bounce structure or where bearish behaviour has clearly failed.
- State: bear or late bull (stock-specific)
- Mechanism: Weak bounce fails to repair damaged structure; continuation pressure remains.
- Source: M:4445-4469; M:5049-5117; M:8528-8559
- Codability: EOD-codable. Structure is EOD; shortability is not (see next rule).
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-133** [context] discretionary. India cash-market shorting is constrained: overnight shorting in cash is structurally limited, so short setups are derivatives-eligible ideas or market-structure studies, not a core long-only playbook. Do not force a short into an instrument that does not allow clean execution.
- State: any
- Mechanism: Market-structure restriction.
- Source: M:4475-4479; M:5135-5145; M:8555
- Codability: discretionary. Instrument eligibility is external data.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-134** [context] EOD-codable. Earnings caution for former growth leaders: do not short a former leader immediately before earnings (hope and positive information can cause a squeeze); reassess after results show whether the old growth thesis failed. Fresh weak-structure shorts are avoided right before major earnings.
- State: short side
- Mechanism: Binary gap risk around a catalyst.
- Source: M:4469-4473; M:5037-5039; M:5119-5123
- Codability: EOD-codable. Earnings calendar.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-135** [context] discretionary. Former-leader principle: the stocks that rose most in a bull cycle can become the largest decliners once growth and price structure fail. This is a directional principle, not a percentage guarantee; the old 80-50 heuristic is not a formula.
- State: late bull to bear
- Mechanism: Extended leaders carry large downside when the cycle breaks.
- Source: M:5017-5031; M:5125-5133; M:9050-9058
- Codability: discretionary. No numbers to code; use as direction only. Numbers unspecified in source.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-136** [context] EOD-codable. Parabolic short: a late-stage failure setup. Candidates: major prior leader + mature Stage 2 + climactic extension or weakening advance + negative catalyst or structural break + weak bounce after breakdown = possible next leg lower. Do not short fresh strength; new Stage 2 leaders stay overbought longer than shorts can stay solvent. Do not sell the first acceleration blindly.
- State: late bull, mature leader
- Mechanism: Parabolic phase can be the most profitable part of the trend.
- Source: M:5000-5035; M:4523-4539; M:9050-9058
- Codability: EOD-codable. Extension and weakening rate-of-ascent are EOD; catalyst is external.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-137** [exit] discretionary. Late-stage leader that breaks on bad news and produces only weak bounces should no longer be managed like an early Stage 2 winner.
- State: late bull to bear
- Mechanism: Rate of ascent has already weakened.
- Source: M:5041-5045
- Codability: discretionary. Judgement from behaviour.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)


### L Entry engineering

**CK-138** [entry] discretionary. Plan the chart before placing an order: mark plausible entry levels, invalidation levels and the defence level; compute stop distance; reject if geometry is poor; compute size; write the management plan; only then order.
- State: any
- Mechanism: Forces geometry and sizing before emotion.
- Source: M:5149-5171
- Codability: discretionary. Process step; checkable by the pre-trade record.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-139** [entry] needs-intraday. Bar-by-bar positional process: (1) observation of an interesting cycle, catalyst or linearity; (2) high priority when the decline slows and right-stock bias improves; (3) wait, do not buy because a bottom looks possible; (4) bar-by-bar reassessment as pullback weakens and a shakeout appears; (5) turn trigger, buy only when demand reappears; (6) structural stop below the turn; (7) early add only on a second valid tight area.
- State: any
- Mechanism: Long observation builds the thesis; short-term detail improves execution.
- Source: M:5175-5204
- Codability: needs-intraday. Bar-by-bar reading is intraday in practice; daily proxy is the daily close sequence.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-140** [entry] EOD-codable. Rate of descent falling before a turn: each selloff travels less distance, price interacts differently with the moving averages, heavy selling produces less result, and a shakeout fails to continue lower. This moves a stock to close observation; it does not force an entry.
- State: any
- Mechanism: Declining effectiveness of selling precedes a turn.
- Source: M:5206-5215
- Codability: EOD-codable. Decline distance and MA interaction are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-141** [entry] EOD-codable. Enter the turn, not the hope: possible bottom -> watch; failed downside -> become interested; demand turn -> execute. Accept a small loss of theoretical entry perfection for much better evidence.
- State: any
- Mechanism: Evidence beats prediction of the low.
- Source: M:5229-5239
- Codability: EOD-codable. Demand turn = EOD close trigger.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-142** [sizing] EOD-codable. Accumulate evidence first, then size: if the first entry works and a second valid tight area forms nearby, build while risk stays close to structural support. Late adds have wider stops, larger built-up supply and worse R:R.
- State: magnitude
- Mechanism: Adding near structure keeps geometry efficient.
- Source: M:5241-5249
- Codability: EOD-codable. Distance from structural support.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-143** [entry] EOD-codable. No entry inside an indecisive middle of a range without a trigger: prefer a prior reaction high breaking, a tight area breaking, a confirmed turn, or a failed breakdown reclaimed.
- State: any
- Mechanism: Mid-range has no evidence and poor invalidation.
- Source: M:5253-5267
- Codability: EOD-codable. Level breaks are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-144** [entry] EOD-codable. Do not chase an extended stock: a stock can be the right stock and still the wrong trade if the entry is too extended. Wait for the next base, pullback or pocket pivot.
- State: any
- Mechanism: Late entries have poor reward-to-risk and more reversal risk.
- Source: M:5271-5287; M:5361-5368
- Codability: EOD-codable. Distance above a moving average or base; threshold per 12% example in J.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-145** [entry] EOD-codable. Reward-to-risk is set at entry: reject entries that need a very wide stop, buy directly into extension, leave insufficient upside before a likely reaction, or chase a round-number or climactic level. Entry optimisation matters most for velocity trading.
- State: any
- Mechanism: An excellent stock can still produce a bad trade at a bad entry.
- Source: M:5289-5298; M:5357-5368
- Codability: EOD-codable. Stop and target distances are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-146** [entry] discretionary. A good entry must solve three problems: evidence (demand actually appears), invalidation (a nearby level says the thesis is wrong), and room (enough potential before obvious extension). If one is missing, the trade is fragile.
- State: any
- Mechanism: Three-part test for every entry.
- Source: M:5347-5355
- Codability: discretionary. Checklist; each part has an EOD proxy.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)


### M Stops

**CK-147** [stop] EOD-codable. Four stop methods: fixed percentage (about 7-8% below entry, O'Neil-style classical reference; simple but ignores structure); supply-demand or structural (preferred general method); moving average (for stocks with a persistent MA rhythm); ATR (adapts to volatility, can become very wide).
- State: any
- Mechanism: Each method suits a different structure and volatility.
- Source: M:5372-5435; M:6012; M:9395
- Codability: EOD-codable. All four are EOD computations.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-148** [stop] EOD-codable. Structural stop: place where the reason for the trade is no longer valid (below the handle, below the last contraction, below the pocket-pivot tight area, below a reclaim or undercut level, below the support that must hold). Superior to an arbitrary distance when the setup has a clear structural thesis.
- State: any
- Mechanism: Stop tied to the thesis, not to a percent.
- Source: M:5392-5408
- Codability: EOD-codable. Level is EOD; choice of structure is discretionary.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-149** [stop] EOD-codable. Moving-average stop: do not exit on one intraday tag. Wait for a decisive failure: a decisive close below, a failed reclaim, a next-day undercut of the failure low, or a behavioural loss of the average.
- State: any (stock with MA rhythm)
- Mechanism: Single-tag exits are noise.
- Source: M:5410-5421; M:6217-6220
- Codability: EOD-codable. Close-based and undercut tests are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-150** [stop] discretionary. Invalidation sentence before entry: 'I am wrong if price ___'. If the sentence is vague, the stop is arbitrary. Define what would turn a weak bounce into a genuine reversal before choosing the stop.
- State: any
- Mechanism: Stop must come from the thesis, not the other way round.
- Source: M:5439-5454; M:5113-5117
- Codability: discretionary. Explicit level stored with the trade.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-151** [stop] EOD-codable. Allow expected tests: if the stock is near the 20 or 50 DMA and normal behaviour includes testing it, a stop just above the obvious test causes avoidable stop-outs. If the thesis survives the test, the stop must sit beyond it, and size is reduced to keep portfolio risk constant.
- State: any
- Mechanism: Stops placed inside normal noise stop out valid trades.
- Source: M:5458-5466; M:8897
- Codability: EOD-codable. Distance to the tested average.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-152** [stop] EOD-codable. Do not move the stop because of fear: moving a planned stop closer after normal pullbacks begin is changing the plan after risk was accepted, not risk management.
- State: any
- Mechanism: Fear-driven tightening converts normal tests into losses.
- Source: M:5470-5483
- Codability: EOD-codable. Stop-change log versus the entry plan.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-153** [time] needs-intraday. Opening rules are strategy-specific. Panic open: an ordinary technical stop may be delayed briefly if the thesis is intact, the stock is liquid, broad panic explains the move and a catastrophic cap is still in force. Thesis failure or gap disaster (material catalyst, severe liquidity or circuit risk, price far through invalidation): execute the emergency plan immediately.
- State: any; panic open
- Mechanism: Opening forced selling can produce poor fills that recover.
- Source: M:5716-5774; M:5957-5971; M:9086-9090
- Codability: needs-intraday. Opening-minute price action and gap size; catastrophic cap is a parameter the source does not give.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-154** [time] needs-intraday. Euphoric open: for many velocity setups, waiting the first few minutes can improve signal quality because early breakout buying fails often. Fast execution in the first minute can be required for EP triggers. No universal five-minute rule: write the opening rule per strategy.
- State: velocity; euphoric open
- Mechanism: Opening emotion distorts breakout prints.
- Source: M:5763-5778; M:5973-5987
- Codability: needs-intraday. Requires intraday data.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-155** [time] discretionary. Catastrophic risk exists even in the opening exception: if a planned 2R loss is allowed to become 5R because the first five minutes 'do not count', the technique is uncontrolled risk. Use only where the plan defines permitted strategies, maximum tolerated gap, catastrophic exit, liquidity requirement and what counts as broad panic versus stock failure.
- State: any
- Mechanism: Stop delay adds a tail-risk path.
- Source: M:5751-5761; M:9086-9090
- Codability: discretionary. Gap and catastrophic cap need parameters the source does not give.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)


### N Sizing and portfolio risk

**CK-156** [sizing] EOD-codable. Portfolio risk sizing: risk budget = account equity x risk %; risk per share = entry - stop (long); raw quantity = budget / risk per share. Then cap for liquidity, gap or circuit risk, maximum allocation, concentration and correlation with existing positions.
- State: any
- Mechanism: Quantity is set by planned loss, not by conviction.
- Source: M:5493-5512; M:5844-5857
- Codability: EOD-codable. All inputs are EOD except intraday liquidity checks.
- Doc delta: CONFIRM (doc l.601 uses min(risk / (entry - stop), liquidity cap); the core formula matches. Source does not give the 0.05 liquidity factor.)

**CK-157** [sizing] EOD-codable. Capital life-cycle: at entry capital is at risk; as the trade works the stop improves and capital is protected (ignoring gaps and circuits); then profit is at risk and the question is how much giveback the objective allows.
- State: any
- Mechanism: Risk type changes as the trade progresses.
- Source: M:5514-5539
- Codability: EOD-codable. Stop distance versus entry and current price.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-158** [sizing] EOD-codable. Tight stops increase allocation for fixed portfolio risk: tighter stop -> larger quantity; wider stop -> smaller quantity. Tight is not automatically better: a stop inside normal noise only makes losses more frequent.
- State: any
- Mechanism: Stop width and quantity trade off at fixed risk.
- Source: M:5543-5556
- Codability: EOD-codable. Stop and quantity are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-159** [sizing] EOD-codable. Risk progression: about 0.05% portfolio risk as a training level; accumulate a substantial sample (80-100 trades mentioned; exact count unclear); then about 0.5% once edge and execution are shown; 1% is described as high with substantial drawdown potential. Increase risk only after a large enough sample proves edge and execution; a trader who has not executed about 100 live trades correctly should not jump to high risk.
- State: any
- Mechanism: Risk appetite is trained, not switched on.
- Source: M:5560-5575; M:5895-5905; M:9398-9399
- Codability: EOD-codable. Trade count and drawdown are EOD; sample size is unspecified.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Field-manual refinement: FM XII-6 l.9159-9173: 0.05% is a training level, 0.5% a later progression, and 1%+ is labelled an aggressive velocity example needing proof and drawdown tolerance.

**CK-160** [sizing] discretionary. Aggressive examples: a skilled trader with a small account and a proven system may choose about 1.5% or even 2% portfolio risk; extreme examples involve very large portfolio risk. These are different contexts, not one recommendation; treat extreme examples as philosophy, not a default playbook (about 10-20% is called not safe).
- State: any
- Mechanism: Conviction does not change the outcome distribution.
- Source: M:5577-5609; M:8988-8994; M:9401
- Codability: discretionary. Context-dependent; no default to code.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Field-manual refinement: FM l.8771: 10-20% portfolio risk cannot be made objectively safe by conviction. FM XII-6 l.9177-9181 records 20% as an extreme discussion, not a safe default.

**CK-161** [sizing] EOD-codable. Arithmetic: a 20% loss needs +25% to recover; two consecutive 20% losses leave 64% of starting capital.
- State: any
- Mechanism: Losses compound asymmetrically.
- Source: M:5601-5604
- Codability: EOD-codable. Arithmetic on the equity curve.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-162** [sizing] EOD-codable. High R does not license large losses: losers cluster, winners shrink in bad regimes, gaps exceed the stop, correlations rise and the strategy degrades. R is an expectancy tool, not proof that a 15-20% portfolio loss is harmless.
- State: any
- Mechanism: Clean recovery maths breaks under clustering.
- Source: M:5907-5934
- Codability: EOD-codable. Drawdown and cluster statistics are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-163** [sizing] EOD-codable. Concentration example: a 50% allocation with a 10% stock decline is about a 5% portfolio hit. Concentration requires exceptional preparation, liquidity awareness and its own risk process; do not copy a concentrated trader without copying the risk process.
- State: magnitude
- Mechanism: One position can dominate P&L.
- Source: M:5613-5637; M:5627-5631
- Codability: EOD-codable. Allocation x move.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-164** [sizing] EOD-codable. Track three separate numbers: capital allocation; planned open risk (every stop filled near plan); stress or gap risk (several positions gap through stops together). Allocation and risk-per-trade are separate controls. Example: 30% allocation with a 2% stock stop = about 0.6% nominal risk; 10% allocation with a 20% gap or circuit = about 2.0% stress loss.
- State: any
- Mechanism: Allocation can understate risk for illiquid or circuit-prone names.
- Source: M:5641-5673
- Codability: EOD-codable. Allocation, stop and gap assumption are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-165** [sizing] EOD-codable. Correlated positions are not independent risks: three defence names with the same catalyst and regime are one cluster. Sum open risk by cluster (theme, sector, regime), not by count of positions.
- State: any
- Mechanism: A regime shock hits all correlated positions at once.
- Source: M:5675-5686; M:5865-5869
- Codability: EOD-codable. Theme and sector tags.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-166** [sizing] EOD-codable. Stop width follows volatility: the same fixed percentage is not the same normal movement across stocks. Stop geometry considers price, ADR or ATR, market cap or liquidity, gap and circuit behaviour and horizon. If the stop must be wider, position size must fall; never keep a wide stop with the same quantity. Choose structure first, then size to portfolio risk.
- State: any
- Mechanism: Volatility converts a stop into a noise probability.
- Source: M:5690-5714; M:5936-5955; M:8908
- Codability: EOD-codable. ATR and stop distance are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-167** [sizing] discretionary. Progressive exposure can be backwards: do not add exposure just because the calendar advanced or an index is higher. Aggression is allowed when an early recovery shows high-quality setups and positive trade feedback; reduce when the market is extended, setups deteriorate and feedback turns negative.
- State: any; market
- Mechanism: Late breakouts fail more; the largest size arrives at the most mature point.
- Source: M:5778-5811; M:8910-8911
- Codability: discretionary. Feedback metrics are EOD; the weighting is judgement.
- Doc delta: REFINE (doc l.175 sets size multipliers by Hurst/VIX regime (Cold 0.5x, Neutral 0.75-1.5x, Hot 1.0-2.0x). Source ties aggression to setup quality and trade feedback, not to index level or a regime label.)

**CK-168** [sizing] discretionary. Risk is a resource, not the objective: define acceptable loss, know the strategy's distribution, size accordingly, and give the trade room to express its edge. Minimising every loss (microscopic size, over-tight stops, avoiding every uncertain trade) eliminates the opportunity.
- State: any
- Mechanism: Survival and expression of edge are balanced.
- Source: M:5815-5840
- Codability: discretionary. Process rule.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-169** [sizing] EOD-codable. Five risk levels: (1) trade risk = risk per share x quantity; (2) open portfolio risk if every stop hits; (3) correlation risk across the theme; (4) gap, circuit and execution risk (stop is not a guarantee); (5) drawdown regime, defined in advance.
- State: any
- Mechanism: Risk is a hierarchy, not one stop.
- Source: M:5844-5891
- Codability: EOD-codable. Levels 1, 2, 3 are EOD; level 4 needs gap history; level 5 needs thresholds.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-170** [sizing] EOD-codable. Drawdown design before trading: normal drawdown, warning drawdown, maximum tolerable drawdown, maximum open portfolio risk, what changes at warning, what evidence restores normal risk, and a hard stop at a defined drawdown to audit. Do not plan on a miracle recovery; a large winner's recovery speed is uncertain.
- State: any
- Mechanism: Survival is designed before the drawdown.
- Source: M:5882-5891; M:6932-6969; M:8048-8050
- Codability: EOD-codable. Equity drawdown levels; the thresholds must be set by the trader (not given in the source).
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-171** [sizing] EOD-codable. Pre-emptive IPO or magnitude starter: after a shakeout and reclaim, enter about half the normal risk; stop below the shakeout low (about 5-6% in one magnitude example is acceptable); build toward full size only on the next valid opportunity. A wider stock stop with smaller quantity keeps planned portfolio risk unchanged.
- State: magnitude; IPO
- Mechanism: Earlier entry is less confirmed, so it gets lower initial risk.
- Source: M:3439-3483; M:1682-1704; M:6011
- Codability: EOD-codable. Shakeout low and reclaim close are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-172** [time] EOD-codable. Time leverage: a high-ADR stock reaches targets and stops faster, releasing capital faster, but adds gap risk, slippage and noise. Use high ADR only when entry geometry and liquidity remain controllable.
- State: velocity
- Mechanism: Volatility compresses time to outcome.
- Source: M:6821-6841
- Codability: EOD-codable. ADR is EOD; no ADR threshold in the source.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-173** [time] discretionary. Opportunity cost trade-off: protecting existing capital aggressively can cost missed moves; protecting every opportunity aggressively costs wider stops and larger drawdowns. The plan must state which cost the strategy accepts: velocity accepts more missed long-term upside; magnitude accepts giveback and pullback time.
- State: any
- Mechanism: No free solution; the choice is explicit.
- Source: M:6797-6817; M:6766-6795
- Codability: discretionary. Plan statement.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-174** [psychology-process] discretionary. Performance target order: survive and execute consistently; then produce an edge; then optimise for the environment; only then pursue exceptional performance. No fixed annual return target; a fixed target independent of market regime encourages overtrading in poor regimes.
- State: any
- Mechanism: Targets should follow regime and edge, not the calendar.
- Source: M:6863-6884; M:6888-6907
- Codability: discretionary. Process rule.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-175** [market] discretionary. Regime-based growth: poor regime = preserve capital and learn; ordinary regime = execute the normal edge; exceptional regime = exploit a proven edge aggressively within risk limits. Strong regimes contribute disproportionately to lifetime returns.
- State: bear; ordinary bull; exceptional bull
- Mechanism: Opportunity is not uniformly distributed through time.
- Source: M:6888-6907; M:6973-6981
- Codability: discretionary. Regime label is judgement; proxy is breadth and feedback.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-176** [sizing] discretionary. Bull markets are scarce: do not waste a favourable regime through excessive fear; raise participation when a proven strategy works. Aggressiveness rises because setup quality, participation, follow-through and own trade feedback improve, not because the index is labelled a bull market; risk controls stay in place.
- State: bull
- Mechanism: Feedback, not labels, justifies aggression.
- Source: M:6973-6994; M:9104-9116
- Codability: discretionary. Proxy: setup follow-through and trade expectancy trend.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-177** [sizing] discretionary. Account size changes the problem: a very small account can compound faster in percentage terms (liquidity and concentration are easier); a large account faces liquidity, impact, capacity and concentration limits. Do not copy headline returns without the capital base.
- State: any
- Mechanism: Market impact grows with size.
- Source: M:6911-6928
- Codability: discretionary. Account and liquidity inputs.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)


### O Trade management and exits

**CK-178** [exit] discretionary. Know why you exit before choosing an exit tool. Five exit reasons: objective reached; structural invalidation; change of character; climactic extension; opportunity-cost exit (capital trapped in dead behaviour while better ideas exist, especially for turnover traders).
- State: any
- Mechanism: Each reason needs a different exit tool.
- Source: M:6453-6487; M:6111-6116
- Codability: discretionary. Reason is recorded at exit; reasons 1-2 are EOD-checkable.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Note: doc l.99 describes a four-part utility (Earn, Save Capital, Save Profit, Save Time) that does not appear in either source.

**CK-179** [exit] discretionary. Sell into strength (short-term realisation): natural for velocity, Momentum Burst, sudden extension, parabolic moves, a stock that reaches the intended move quickly, or one approaching a major reference level while extended. Book the strength, then re-enter if a new setup develops.
- State: velocity
- Mechanism: Future short-term R:R deteriorated after the move delivered.
- Source: M:6121-6146; M:6111-6116
- Codability: discretionary. Target or extension can be proxied.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-180** [exit] discretionary. Sell into weakness (major trend): do not guess the top; allow ordinary pullbacks; require actual behavioural failure; exit when weakness proves the trend changed. The cost is giving back open profit, which is the price of magnitude.
- State: magnitude
- Mechanism: Behavioural failure, not a price target, ends the trend.
- Source: M:6148-6177; M:6381-6392
- Codability: discretionary. Structure break and failure are partly EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-181** [stop] EOD-codable. Match the stop to the horizon: holding through a full base or major correction (about 20-25% in examples) needs a wider stock stop and a smaller position, not a 25% portfolio loss. A 10% stop may be too tight for that hold.
- State: magnitude
- Mechanism: Stock volatility is separated from portfolio risk.
- Source: M:6179-6196; M:6435-6449; M:6185; M:6437
- Codability: EOD-codable. Depth and stop percent are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-182** [exit] EOD-codable. Trailing by horizon: 10 DMA for fast trends, 20 DMA for broader swings, 50 DMA for larger positional moves; choose by whether the stock actually respected the average and matches the intended horizon. Exit style: a decisive break below, then exit when the next low is undercut or a reclaim fails.
- State: any
- Mechanism: Average matches the horizon being managed.
- Source: M:6198-6222
- Codability: EOD-codable. Respect test and break confirmation are EOD.
- Doc delta: REFINE (doc l.173 and l.181 use fixed 21-EMA and 10-EMA trails; source chooses the average by stock and horizon.)

**CK-183** [exit] EOD-codable. Other trailing methods (fixed percentage, ATR, prior support, structural trailing) are not universally superior. Short MA for fast linear trends, medium MA for slower magnitude moves, structural lows for clear impulse-pullback sequences, ATR or percentage trails for objectivity but less structure sensitivity, behavioural trail (exit when the stock violates its own rhythm) needs experience.
- State: any
- Mechanism: Match the method to behaviour, horizon, giveback and portfolio risk.
- Source: M:6224-6240; M:6489-6511
- Codability: EOD-codable. All but the behavioural trail are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-184** [exit] discretionary. Change-of-behaviour exit evidence: an average that always held now fails easily; bounce into it is rejected; downside candles expand; red volume grows; recovery slows; repeated breakouts fail; formerly weak reactions become impulsive; an orderly stock turns parabolic. More informative than selling because RSI is high.
- State: any
- Mechanism: Behaviour change is the reason; oscillator levels are not.
- Source: M:6244-6258; M:6507-6511
- Codability: discretionary. Several items are EOD-checkable (MA breaks, failed breakouts, volume).
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-185** [exit] discretionary. Core plus tactical overlay (advanced, optional): keep a core position; trim a predefined tactical quantity on material extension; rebuy after an orderly reset. Track its P&L against a simple hold; remove it if it does not improve results after friction and errors. Threshold for 'excessive extension' is not given in the source.
- State: magnitude
- Mechanism: Extracts R from a campaign without giving up the core.
- Source: M:6283-6336; M:6417-6433; M:9094-9100; M:9566
- Codability: discretionary. Extension threshold unspecified; overlay P&L is EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-186** [exit] EOD-codable. Re-entry is valid when a fresh valid setup appears after a sale or stop-out: a new clean base, a new pocket pivot, a real shakeout that recovers. Exiting is not a lifetime verdict. Refusing to re-enter because the stock hurt you is a psychological error.
- State: any
- Mechanism: New setups are new information.
- Source: M:6262-6279; M:6513-6527
- Codability: EOD-codable. New setup triggers are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-187** [exit] EOD-codable. Free-trade caveat: after a partial or breakeven stop, the original planned capital risk is reduced or offset; it is not zero risk. Gaps, circuits, liquidity shocks, slippage and giveback of unrealised profit still apply.
- State: any
- Mechanism: Risk reduced, not eliminated.
- Source: M:6040-6056
- Codability: EOD-codable. Gap and circuit history.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-188** [exit] EOD-codable. Runner room: after a partial, keep enough stop room for the chosen horizon (structure or the relevant MA). Do not manage a magnitude runner with a velocity stop; do not place the stop immediately under the current candle.
- State: any
- Mechanism: A velocity stop strangles a magnitude runner.
- Source: M:6060-6071; M:4303-4305
- Codability: EOD-codable. Stop distance versus horizon.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-189** [exit] discretionary. Momentum Burst has three legitimate paths: pure velocity (pre-set R objective, sell strength, recycle capital); partial plus trail (book a half or a third, trail the rest with 10/20 DMA or structure, useful in a linear leader); convert to a longer hold only after the stock proves magnitude traits. Do not convert because you dislike taking a small loss.
- State: velocity
- Mechanism: Path must be chosen before entry.
- Source: M:6373-6392
- Codability: discretionary. Path choice plus evidence for conversion.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-190** [exit] discretionary. Do not give away the climactic phase: the urge to sell because P&L became emotionally large can be exactly wrong when a trend enters its most rewarding phase. Look for evidence of failure after acceleration; sell strength according to the strategy, not because of the P&L size.
- State: magnitude; late trend
- Mechanism: Fear of losing open profit ends the best part of the move.
- Source: M:6356-6371
- Codability: discretionary. Strategy-based exit check.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-191** [exit] EOD-codable. A base inside a winner is not automatically a sell signal. A magnitude trader may need to tolerate a 15-25% correction or a full base; the answer is sizing (wider stock room x smaller quantity = controlled portfolio risk).
- State: magnitude
- Mechanism: Stock volatility is not portfolio risk.
- Source: M:6435-6449; M:6437
- Codability: EOD-codable. Depth and quantity are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-192** [exit] EOD-codable. De-risking has two common forms: move stop to breakeven when price is far enough in favour; or realise enough profit to offset the original risk (for example sell 25% at +4R). Neither makes every future outcome harmless.
- State: any
- Mechanism: Original capital risk offset.
- Source: M:6018-6036; M:6026-6036
- Codability: EOD-codable. R multiple and fraction sold.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-193** [context] discretionary. Trade management is where the return distribution changes: size, de-risking, adding, patience, trailing, willingness to sit through a normal base and recognising a true behaviour change separate two traders who buy the same stock at the same price. A setup only gets you into the opportunity.
- State: any
- Mechanism: Management shapes realised expectancy.
- Source: M:6340-6354
- Codability: discretionary. Process statement; each part is logged.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)


### P Events and catalysts

**CK-194** [exit] EOD-codable. Event-day failure is objective evidence that large supply appeared despite favourable information. Actionable on its own; the seller's identity is not known.
- State: any
- Mechanism: Supply absorbed favourable news.
- Source: M:6554-6571
- Codability: EOD-codable. Volume, range and close on the event day.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)


### Q Regimes and strategy priority

**CK-195** [context] discretionary. Setup priority depends on the stock and market lifecycle: climactic decline -> parabolic long or reversal; bottom or Stage 1 -> undercut-and-rally, effort-result reversal, early pocket pivot; value unlock -> EP; early Stage 2 -> first base, pocket pivot, momentum burst, breakout; mature Stage 2 -> linear pullback, continuation base, VCP, short stroke, inside-bar or tight-area entries; late stage -> parabolic acceleration, climactic action, sell strength and reversal awareness.
- State: any
- Mechanism: Each stage carries a different engine of success.
- Source: M:6577-6622
- Codability: discretionary. Stage classification is judgement; proxies are MA slope and time since base.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-196** [context] discretionary. Market tendencies matter more than labels: a mediocre rule aligned with a real tendency can beat a sophisticated rule without an economic or behavioural edge. For any setup, name the tendency: persistent demand continuation, short-covering after exhaustion, surprise repricing, supply contraction, relative strength under negative force, or capital turnover from volatility. If you cannot name it, the setup may be only a shape.
- State: any
- Mechanism: The tendency is the edge; the shape is evidence.
- Source: M:6741-6760
- Codability: discretionary. Naming the tendency is a documentation step.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-197** [market] EOD-codable. Watch the regime signals per state: broad bull (continuation, EPs, momentum bursts, first bases, pullbacks, pocket pivots); pullback in bull (breadth compression, 50/200 health, leader resilience); bear (breakouts fail, bench falls, protect capital); late bull (extension, narrowing leadership, failed breakouts). Use these to set priority, not to force trades.
- State: per regime
- Mechanism: Priority follows conditions.
- Source: M:6627-6696
- Codability: EOD-codable. Breadth and follow-through metrics are EOD.
- Doc delta: REFINE (doc l.751-753 hard-gates standard breakouts OFF in choppy/defensive; source sets priority only.)


### R Psychology, learning and process

**CK-198** [psychology-process] discretionary. Discipline before creativity: beginners follow rules, create stable behaviour and stop improvising; informed deviation is allowed only after understanding the rule being broken and its consequence.
- State: any
- Mechanism: Uncontrolled creativity produces inconsistency.
- Source: M:7240-7265
- Codability: discretionary. Process rule.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-199** [psychology-process] EOD-codable. Bread-and-butter first: learn one core strategy before collecting setups; take a 50-trade challenge on one core strategy and review; review about every 20 trades; a stable sample and feedback loop matter more than the exact cadence.
- State: any
- Mechanism: Repeated samples create judgement.
- Source: M:7343-7360; M:8938-8939
- Codability: EOD-codable. Trade count.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-200** [psychology-process] discretionary. Learning loop: observe, form a hypothesis, execute, review the outcome, update the rule, repeat. Watching many videos without this loop adds vocabulary rather than skill. Manual chart review on a shortlist keeps the system from becoming a black box.
- State: any
- Mechanism: Judgement comes from repeated decisions with feedback.
- Source: M:7364-7379; M:7289-7318
- Codability: discretionary. Process rule.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-201** [psychology-process] discretionary. Remove trading-adjacent busywork: test each activity by whether it improves selection, execution, risk, management or feedback. Endless scrolling, collecting indicators, making endless scanners, sharing charts without review are low-impact.
- State: any
- Mechanism: Activity is not progress.
- Source: M:7322-7339
- Codability: discretionary. Process test.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-202** [psychology-process] discretionary. Belief testing: for each important belief record why it should work, the market tendency it exploits, the evidence, when it should stop working and what observation would change your mind. Respect a teacher by testing the principle, not by freezing the rule forever.
- State: any
- Mechanism: Converts authority into testable hypotheses.
- Source: M:8087-8108; M:7398-7412
- Codability: discretionary. Belief register.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Field-manual refinement: FM l.6877-6891: challenge each rule both ways; a rule that survives gains conviction, one that fails is improved or discarded, and both are progress. FM l.7663-7675: self-leadership means changing a view because the market changed, not because someone with more followers disagreed.

**CK-203** [psychology-process] EOD-codable. Decision journal: record the reasons, the market context, the plan, the emotions, external influences and the after-action (followed plan? deviation? informed or emotional? what could be improved? which rule should change?). Automate raw data capture; keep reasoning manual.
- State: any
- Mechanism: Writing forces reflection on the decision.
- Source: M:7555-7642; M:7557-7574; M:7442-7448
- Codability: EOD-codable. Journal fields are EOD-recorded; reasoning is manual.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Field-manual refinement: FM l.6929-6941 asks four reflection questions and a mistake-class label (analytical, executional, random); see CK-308.

**CK-204** [psychology-process] discretionary. Instant feedback question after every meaningful decision: how could I have made this decision better? Not: did I make money? A good decision can lose and a bad one can win; separate decision quality from outcome.
- State: any
- Mechanism: Outcome bias corrupts learning.
- Source: M:7646-7660; M:8940-8941
- Codability: discretionary. Review tag per trade.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-205** [psychology-process] EOD-codable. Periodic review every 20-50 trades (depending on frequency): best and worst trades, missed trades, stop-outs, premature exits, overheld trades, false breakouts, regimes, setup variants, average hold, MFE/MAE, actual R distribution, profit factor, plan adherence. Change only a small number of rules at a time.
- State: any
- Mechanism: Too many simultaneous changes make the system unevaluable.
- Source: M:7664-7687; M:8942-8943
- Codability: EOD-codable. Trade-log statistics.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-206** [psychology-process] EOD-codable. Backtest hygiene: reject discretionary backtests that scroll backwards and pick examples. Use point-in-time universes, explicit setup definitions, pre-declared rules, out-of-sample validation, realistic slippage, delisted names, failed setups, all signals (not chosen winners) and regime segmentation. For discretionary price behaviour use blind labelling, screenshots without future candles and prospective paper trades. Do not worship a backtest, but do not replace evidence with memory.
- State: any
- Mechanism: Biased testing manufactures confidence.
- Source: M:7693-7779; M:7815-7839
- Codability: EOD-codable. Test design is EOD-checkable.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Field-manual refinement: FM l.7357-7363 and l.7413-7431: add hard-negative examples and regime segmentation; the stated goal is to discover where the strategy fails, not to prove it right.

**CK-207** [psychology-process] EOD-codable. Statistics traps: check outliers (median and result without the largest winners), low-base effects, ceiling effects, randomness in small samples, out-of-sample persistence, and P(feature | winner) is not P(winner | feature).
- State: any
- Mechanism: Numbers can look precise and mislead.
- Source: M:7720-7748; M:7783-7813
- Codability: EOD-codable. Statistics on the trade log.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-208** [psychology-process] discretionary. Trading plan blueprint: objective and timeframe; strategy set (environment, universe, criteria, shortlist, scan, watchlist); pre-entry (trigger, order type, stop method, size, allocation, expected R, management); risk (per-trade, correlated exposure, drawdown response, gap handling, liquidity); post-entry (breakeven, partials, adds, trail); exit (strength or weakness, parabolic, event, failure, re-entry); journal; review.
- State: any
- Mechanism: A plan prevents improvisation.
- Source: M:7479-7552
- Codability: discretionary. Plan document.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-209** [psychology-process] EOD-codable. Refusing to take a loss is the trapped-holder error: a stop is the cost of doing business. Do not convert a failed trade into an investment because selling is uncomfortable.
- State: any
- Mechanism: Hope converts a stop into a bag.
- Source: M:7843-7856
- Codability: EOD-codable. Stops honoured in the log.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-210** [psychology-process] discretionary. Name the fear before changing a position: what am I afraid will happen, and does that fear invalidate the original plan? Fear of loss refuses valid entries; fear of giving back profit exits trends early; fear of missing chases extension; fear of being wrong refuses stops; fear after drawdown over-tightens every new trade. If the fear does not invalidate the plan, do not let it rewrite the strategy.
- State: any
- Mechanism: Each fear produces a specific execution error.
- Source: M:7879-7897; M:8112-8144
- Codability: discretionary. Named-fear field in the journal.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-211** [psychology-process] EOD-codable. Fear after entry: size so the planned stop is tolerable; define invalidation before entry; do not renegotiate with yourself mid-trade without new information.
- State: any
- Mechanism: Pre-entry sizing prevents mid-trade renegotiation.
- Source: M:7860-7875
- Codability: EOD-codable. Stop changes logged against entry plan.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-212** [psychology-process] EOD-codable. FOMO: the stock can remain good while the current entry is bad; wait for the next structure rather than buying an extended vertical stock or copying another trader's concentrated position.
- State: any
- Mechanism: Chasing abandons the planned entry.
- Source: M:7901-7914; M:8136-8138
- Codability: EOD-codable. Distance from planned entry.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-213** [psychology-process] discretionary. Pattern perfectionism and perfectionism as fear: the goal is sufficient evidence plus defined risk plus tolerable size, not visual perfection. Perfect setups can fail and ugly setups can work; a correct process can still lose.
- State: any
- Mechanism: Waiting for perfection is risk avoidance.
- Source: M:7918-7931; M:7987-8011; M:8146-8160
- Codability: discretionary. Process standard.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-214** [psychology-process] discretionary. Ticker memory bias: a stock's past P&L must not drive the current decision. Test: if the ticker symbol were hidden, would I still take this setup? Use history only for objective facts (liquidity, normal volatility, trend rhythm, reaction behaviour around events).
- State: any
- Mechanism: Personal P&L history is not a technical indicator.
- Source: M:7935-7964; M:8162-8170
- Codability: discretionary. Blind review of setups.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-215** [psychology-process] discretionary. Crowded popular setups produce breakout failures, stop sweeps and shakeouts; visual popularity does not make a trade safer. Invalidation and re-entry must survive crowding.
- State: any
- Mechanism: Obvious patterns attract stop hunts.
- Source: M:7966-7983
- Codability: discretionary. Process check.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-216** [psychology-process] discretionary. Accept failure without worshipping it: after a bad outcome ask whether the process was violated. If yes, fix the process without drama. If no, accept variance without rewriting the system. A stopped-out trade that later works does not prove the stop was wrong; a drawdown is not proof the strategy died.
- State: any
- Mechanism: Separates process error from variance.
- Source: M:8015-8052; M:8172-8195
- Codability: discretionary. Plan-adherence flag.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-217** [psychology-process] discretionary. Train new behaviours at small size: simulation or tiny risk -> repeated correct execution -> evidence -> gradual size increase. Practise decisions you are not yet comfortable with (holding a valid winner, taking a correct loss, adding to a winner, taking a quality setup after three losses, doing nothing without a setup).
- State: any
- Mechanism: Future execution is trained now.
- Source: M:8054-8083; M:7464-7477
- Codability: discretionary. Size and sample log.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)


### S Daily workflow and decision trees

**CK-218** [context] EOD-codable. Pre-market checklist: broad index trend; 10/20/50/200 breadth; 4% advances and declines; new highs and lows; participation slope; extension; unusual distortions. Then the situational note, theme and group map, bench strength count, and portfolio review (open risk, correlated exposure, positions near stops, positions extended, events and earnings).
- State: any
- Mechanism: Market state is read before any candidate.
- Source: M:8563-8606
- Codability: EOD-codable. Breadth and portfolio data are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-219** [entry] needs-intraday. During the market: focus only on planned conditions. Sequence for each candidate: trigger? (no -> do nothing); structural stop clear? (no -> skip); reward-to-risk acceptable? (no -> skip); position size valid? (no -> resize or skip); otherwise execute. A stock does not become tradable by staring at it for an hour.
- State: any
- Mechanism: Gate order prevents improvisation.
- Source: M:8608-8643
- Codability: needs-intraday. Trigger is intraday for intraday entries.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-220** [psychology-process] EOD-codable. After market: review stocks in play (top gappers, gainers and losers, high relative turnover, catalysts, themes); review each decision (plan followed, behaviour as expected, management correct, emotional deviation, new observation); update watchlist (promote improving stocks, remove broken ideas, note re-entries).
- State: any
- Mechanism: Daily feedback loop.
- Source: M:8647-8671
- Codability: EOD-codable. Post-market data.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-221** [psychology-process] EOD-codable. Weekly review: compare the daily situational notes with the market path; review industry-group leadership, bench strength, all trades and missed trades; identify repeated mistakes; review average hold, profit factor and R distribution; update no more than a few rules; prepare next week's high-quality list.
- State: any
- Mechanism: Weekly cadence limits rule churn.
- Source: M:8677-8689
- Codability: EOD-codable. Weekly log statistics.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-222** [entry] EOD-codable. Breakout decision tree: valid trend or base context? no -> skip. Was supply absorbed? no -> skip. Tightness before the break? no -> wait. Demand expansion? no -> wait. Stop geometry valid? no -> skip; yes -> take the trade.
- State: any
- Mechanism: Ordered questions reject weak breakouts.
- Source: M:8695-8724
- Codability: EOD-codable. Each question has an EOD proxy (absorption, tightness, volume expansion, stop distance).
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-223** [context] EOD-codable. Good-earnings decision tree: a good headline result must first be a real surprise; if it is not, caution. If the improvement is operational, check the price reaction; if the reaction is strong, wait for a valid entry; if the reaction is weak, do not argue with the price.
- State: EP
- Mechanism: Price reaction is the final judge.
- Source: M:8728-8751
- Codability: EOD-codable. Reaction is EOD; surprise and operational quality are discretionary.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Field-manual refinement: FM image93 (FM l.8728-8751): the branch 'Is the improvement operational?' has a No path labelled lower quality; this ledger's CK-223 omitted that branch.

**CK-224** [exit] discretionary. Should-I-sell decision tree: velocity target or sudden extension -> sell into strength; magnitude trend -> trail and sell into weakness; structural invalidation -> exit; climactic acceleration -> take profit or reduce; fear only -> follow the original plan.
- State: any
- Mechanism: Exit reason selects the exit mode.
- Source: M:8755-8774
- Codability: discretionary. Reason field in the log.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-225** [entry] EOD-codable. Is-this-a-bottom decision tree: heavy decline -> has downside effort stopped producing result? no -> wait; yes -> tightness or support? no -> wait; yes -> reversal trigger? no -> wait; yes -> trade with defined stop.
- State: reversal
- Mechanism: No trade without effort exhaustion, support and trigger.
- Source: M:8778-8801
- Codability: EOD-codable. Each question is an EOD test.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-226** [psychology-process] EOD-codable. Pre-trade checklist (25 items): strategy named; timeframe named; market environment compatible; stock or theme reason understood; liquidity acceptable; stage and trend context; constructive behaviour; setup valid; trigger exact; stop exact; invalidation sentence completed; stop distance acceptable; portfolio risk calculated; correlated exposure checked; entry-to-stop geometry appropriate; scale-in rule defined; de-risk rule defined; exit mode defined; event risk checked; order prepared.
- State: any
- Mechanism: Forces completeness before execution.
- Source: M:9204-9227
- Codability: EOD-codable. Most items are checkable in the trade record.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Field-manual refinement: FM Appendix A (image98, FM l.8973-8975) lists 20 items. The '25 items' label above is not supported by the FM; the 20 listed items are the FM's list. No item removed.

**CK-227** [psychology-process] EOD-codable. Post-trade checklist: followed planned entry, size and invalidation; changed the stop emotionally?; added only on new evidence; de-risked per plan; used the correct exit mode; did behaviour change; was a loss good or a win bad; one change to improve; screenshot saved; emotional state recorded.
- State: any
- Mechanism: Outcome-independent review.
- Source: M:9231-9247
- Codability: EOD-codable. Log fields.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Field-manual refinement: FM Appendix B (image99, FM l.8975-8977) lists 13 questions, including separate size and invalidation checks and 'was the trade bad even if it won'. No content lost; count is 13.


### T Cautions, conflicts and legacy numbers

**CK-228** [psychology-process] discretionary. Institutional buying and selling is an inference: volume and price behaviour can show large demand or supply but cannot identify the participant. Do not build a trade on an imagined institution.
- State: any
- Mechanism: Behaviour is observable; identity is not.
- Source: M:8955-8969; M:1921-1923
- Codability: discretionary. Interpretive caution.
- Doc delta: CONTRADICT (doc l.103 cites institutional sponsorship as the mechanism for quiet accumulation in shallow bases; the source warns against inferring institutions.)

**CK-229** [context] EOD-codable. High R:R does not rescue a nonexistent edge: a 10R target is not a 10R average winner; stop-outs can rise as stops tighten; gap losses can exceed 1R; partial profits alter realised expectancy. Measure actual outcomes.
- State: any
- Mechanism: Targets are not realised distributions.
- Source: M:8973-8984
- Codability: EOD-codable. Realised R.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-230** [context] EOD-codable. Hindsight chart-picking is weak evidence; a strategy that cannot survive any prospective or point-in-time evaluation is not made safer by calling it discretionary. Use blind chart review, prospective logging, walk-forward samples, explicit definitions, all signals, hard negatives.
- State: any
- Mechanism: Selection bias.
- Source: M:9015-9030
- Codability: EOD-codable. Test design.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-231** [context] discretionary. Valuation stories explain urgency; they are not entry signals. Do not convert 'this looks undervalued' into 'price must rise'. The trade still needs price evidence.
- State: any
- Mechanism: Value attracts liquidity; price needs the liquidity.
- Source: M:9032-9046; M:2426-2451
- Codability: discretionary. Interpretive.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-232** [exit] discretionary. Climactic moves do not have to reverse immediately: use a strength exit if that is the plan, wait for weakness if trailing, but do not short simply because the chart looks vertical.
- State: late bull
- Mechanism: Irrational extension can last.
- Source: M:9050-9058
- Codability: discretionary. Plan-based exit.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-233** [exit] EOD-codable. Core and tactical management can become overtrading: the partial-sell and rebuy idea improves a campaign only when tactical decisions have measurable edge. Track the overlay separately before assuming it adds alpha.
- State: magnitude
- Mechanism: Turns one good decision into many mediocre ones.
- Source: M:9094-9100
- Codability: EOD-codable. Overlay P&L.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-234** [context] discretionary. Where sources evolved, keep both versions in context and do not average them into a false precise rule: liquidity floors differ by era and account; first-five-minute execution differs by strategy; risk examples range from 0.05% to extreme; SOW was once rejected and later accepted selectively; MA periods became less magical; the classical pocket pivot formula became a screen. The invariant concept is the rule; the numbers are implementation examples.
- State: any
- Mechanism: Context and era change implementation.
- Source: M:9409-9441
- Codability: discretionary. Documentation rule.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-235** [context] discretionary. Explicit withheld or unrecoverable material: the complete seven-setup EP framework (proprietary, not disclosed); RS rating formula; 3 ISV calculation; the NR7 plus IV contraction formula; the 200MA_LOLR complete scanner, entry and stop; pyramiding quantity ladder; opening-range duration; a universal turnover floor; a universal breadth normal; a single perfect moving average; a single depth for every base. Leave the gap visible; do not manufacture precision.
- State: any
- Mechanism: Gaps are recorded, not filled.
- Source: M:3953; M:9452-9472; M:9549-9570
- Codability: discretionary. By design the source withholds these. Numbers unspecified in source.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Field-manual refinement: FM XII-8 (l.9373-9375) adds the RBS / R-multiple management sheet: complete spreadsheet logic and target ladder not reconstructed. FM Appendix G (l.9595-9631) lists 16 open ambiguities, including the linear vs non-linear objective (l.9623-9624), tactical-trim threshold (l.9625-9626), annual trade count (l.9627-9628), risk level implied by the concentration examples (l.9629-9630) and first-five-minute delay outside its strategies (l.9620-9622).


### U IPO base (addendum)

**CK-236** [psychology-process] EOD-codable. Source-fidelity tags: SOURCE_CONVENTIONAL, SOURCE_CHHIRAG_OBSERVATION, SOURCE_INDIA_CONTEXT, RESEARCH_HYPOTHESIS, VALIDATED_PRODUCTION_RULE. Only VALIDATED_PRODUCTION_RULE may affect production ranking or hard filters. No IPO rule in this addendum is marked validated.
- State: any
- Mechanism: Keeps observations from silently becoming gates.
- Source: A:59-95
- Codability: EOD-codable. Tag field on each rule.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-237** [context] discretionary. IPO edge model: a value-price gap, limited institutional ownership and low float together drive the post-listing trend. Represent as context fields (issue price, listing price, premium, subscription, issue size, OFS, free float), not as an invented score. Do not require every field.
- State: IPO
- Mechanism: Value-price gap attracts liquidity once the listing is discovered.
- Source: A:150-164; A:166-197
- Codability: discretionary. Fields partly from the prospectus and exchange data; free float is often unavailable.
- Doc delta: REFINE (doc l.103: gap 'quantifiable via subscription multiples and issue pricing at top of band'. Source treats subscription as demand evidence only and gives no top-of-band rule.)

**CK-238** [context] discretionary. Demand evidence: subscription demand, institutional and public subscription, listing premium or discount, and continued open-market demand after listing. High subscription is not automatically positive, because IPO-market sentiment can distort pre-listing demand.
- State: IPO
- Mechanism: Demand before listing is partly sentiment.
- Source: A:201-222
- Codability: discretionary. Subscription data is external to EOD bars.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-239** [context] discretionary. Demand profile states: LOW, NORMAL, STRONG, EXTREME, MIXED, UNKNOWN. Never derived from a single number; supporting evidence: subscription, listing premium, first 3-5 sessions, post-listing price persistence. Research-only state.
- State: IPO
- Mechanism: Multi-factor demand reading.
- Source: A:225-249
- Codability: discretionary. No thresholds in source.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-240** [context] discretionary. Pre-listing crowding states: NORMAL, ELEVATED, EXTREME, UNKNOWN. Extreme oversubscription, extreme listing premium, immediate speculative advance, large issue size and high OFS share are context. High subscription does not mean reject. Research question: does extreme crowding reduce subsequent IPO-base expectancy in India?
- State: IPO
- Mechanism: Pre-listing excess can precede failure.
- Source: A:253-290
- Codability: discretionary. No thresholds; research question open.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-241** [context] discretionary. Mispriced listing candidate: a weak subscription or negative listing can be opportunity if poor market conditions caused mispricing and later stock behaviour proves strong. Do not label a listing mispriced merely because it listed below issue price; require later evidence (discount, weak market, RS improvement, base formation, post-listing demand).
- State: IPO
- Mechanism: Negative listing can be mispriced by weak market timing.
- Source: A:315-343; A:2079-2092
- Codability: discretionary. Needs later evidence; not an entry-day value.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-242** [psychology-process] discretionary. Context / Setup / Entry separation is mandatory: CONTEXT asks why a meaningful value-price gap may exist; SETUP asks whether the stock has absorbed post-listing supply; ENTRY asks whether the setup matured enough for a risk-efficient trigger. Must appear in both the data model and the trader UI.
- State: IPO
- Mechanism: Separates why, whether and when.
- Source: A:347-371; A:2160-2171
- Codability: discretionary. Structural requirement.
- Doc delta: CONFIRM (doc l.99 describes the engine as the interplay of Context, Setup and Entry; matches.)

**CK-243** [ipo_class] EOD-codable. Conventional IPO-base reference: formation starts within about 5 weeks after listing; depth commonly about 20-30%, extreme cases up to about 50%; duration traditionally short. These are reference ranges, not mandatory gates; store canonical_reference_match, not valid or invalid.
- State: IPO
- Mechanism: Conventional reference for comparison only.
- Source: A:375-405
- Codability: EOD-codable. Listing date and depth are EOD.
- Doc delta: REFINE (doc l.101 and l.759 place Bottom Carving above 40% and use 20-35% for Market-Adjusted VCP; source's conventional extreme is about 50% and its ranges are references, not gates. Doc has no 5-week formation window.)

**CK-244** [ipo_class] EOD-codable. Three base families: CANONICAL_IPO_BASE (conventional short base); EXTENDED_IPO_BASE_FAMILY (longer structures, prevents rejecting valid 6-9-month structures for not being textbook); NEW_LISTING_BASE.
- State: IPO
- Mechanism: Recognises long IPO bases as valid.
- Source: A:408-420
- Codability: EOD-codable. Listing age and base duration.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-245** [ipo_class] EOD-codable. Primary IPO base taxonomy (addendum section 12): J-Curve; IPO Flag; IPO Shallow Base; IPO Deep Base; IPO Bottom Carving. Separate from the lower-level pattern vocabulary.
- State: IPO
- Mechanism: Five primary families.
- Source: A:424-436
- Codability: EOD-codable. Classification from depth, duration and timing.
- Doc delta: CONTRADICT (doc l.69 lists J-Curve, Flag, Shallow-Narrow, Deep-Wide, Bottom Carving; doc l.103 merges Flag with J-Curve, lists Shallow-Wide and omits Deep-Narrow. Doc is internally inconsistent and differs from source in both lists.)

**CK-246** [ipo_class] EOD-codable. IPO Flag is not FAST_FLAG: keep separate identifiers. IPO Flag = early post-listing explosive pattern; Fast Flag = an existing continuation pattern in the broader manual. Merging them is a QA failure.
- State: IPO
- Mechanism: Names overlap but concepts differ.
- Source: A:440-466; A:2066
- Codability: EOD-codable. Separate pattern IDs.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-247** [ipo_class] EOD-codable. J-Curve: very early after listing (about 3-7 sessions after listing as source guidance, not a mandatory window); bar-by-bar urgency; range contraction; supply absorption; inside bars may define the pivot; explosive short-duration move. Velocity family.
- State: IPO; velocity
- Mechanism: Early urgency absorbs initial profit-taking.
- Source: A:468-489; A:1230
- Codability: EOD-codable. Sessions since listing.
- Doc delta: REFINE (doc l.103 places J-Curve 'shortly after listing' with +230% in 8 weeks; source gives a 3-7 session window and no performance figure.)

**CK-248** [ipo_class] EOD-codable. IPO Flag: initial gains after listing, then a short flag, then breakout. The article discusses the first 5-7 days after listing with a roughly 5-7-day flag; associated with fast, explosive continuation. Velocity family.
- State: IPO; velocity
- Mechanism: Short flag after explosive listing gains.
- Source: A:491-511; A:1231
- Codability: EOD-codable. Sessions since listing and flag length.
- Doc delta: REFINE (doc l.103 lists IPO Flags without the 5-7 day window.)

**CK-249** [ipo_class] EOD-codable. Depth reference classes (practitioner categories, boundaries configurable): Shallow about 15-20%; Deep about 30-35%; Bottom Carving above 35%.
- State: IPO
- Mechanism: Depth classes for depth x duration.
- Source: A:515-534
- Codability: EOD-codable. Base depth from high to low.
- Doc delta: REFINE (doc l.103 uses Shallow 10-20%, Deep 20-35%, Bottom Carving above 40%. Source's bottom boundary is about 35%, and its boundaries are configurable.)

**CK-250** [ipo_class] EOD-codable. Depth x duration matrix: two axes (depth SHALLOW or DEEP; duration NARROW or WIDE) give four cells, plus BOTTOM_CARVING. Duration must be judged in proportion to depth. This is a first-class feature family.
- State: IPO
- Mechanism: Duration needed to absorb supply scales with depth.
- Source: A:536-556; A:687-711
- Codability: EOD-codable. Depth and sessions are EOD.
- Doc delta: CONFIRM (doc l.101 and l.103 evaluate depth against consolidation time; matches the concept.)

**CK-251** [ipo_class] EOD-codable. SHALLOW_NARROW: depth about 10-20%; roughly 3 weeks or less, sometimes 7-8 sessions; low apparent supply; high velocity potential. Research tag SHALLOW_NARROW.
- State: IPO; velocity
- Mechanism: Little supply to absorb.
- Source: A:560-584
- Codability: EOD-codable. Depth and sessions are EOD.
- Doc delta: CONFIRM (doc l.103: 7-21 days and 10-20% depth; consistent with 'roughly 3 weeks or less'. The JYOTICNC example and the +200% advance are not in the source.)

**CK-252** [ipo_class] EOD-codable. SHALLOW_WIDE: depth below about 20%; can persist for months; low apparent supply; described as one of the most ideal forms. Research tag SHALLOW_WIDE. Magnitude family in the mapping.
- State: IPO; magnitude
- Mechanism: Long low-depth contraction absorbs supply quietly.
- Source: A:586-611; A:1233
- Codability: EOD-codable. Depth and sessions are EOD.
- Doc delta: REFINE (doc l.103: '3 to 8+ weeks with <20-25% depth'. Source says below about 20% and can persist months; no 3-8 week or 25% figure.)

**CK-253** [ipo_class] EOD-codable. DEEP_NARROW: about 2-5 weeks; up to about 35% depth; significant overhead supply with less time to absorb it; requires exceptional demand or contraction. Requires an explicit time-compression risk check.
- State: IPO
- Mechanism: Supply absorption time is compressed.
- Source: A:614-633
- Codability: EOD-codable. Depth and sessions are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Note: Not in the doc's class list; the mapping at A:1234-1236 omits Deep-Narrow.

**CK-254** [ipo_class] EOD-codable. DEEP_WIDE: up to about 35% depth; can extend for months; large correction plus sufficient time plus systematic contraction = potential supply absorption. Magnitude family in the mapping.
- State: IPO; magnitude
- Mechanism: Time and contraction absorb supply after a deep correction.
- Source: A:635-660; A:1234
- Codability: EOD-codable. Depth, duration and contraction are EOD.
- Doc delta: REFINE (doc l.103: '20-35% correction over 2 to 9 months' and Cup & Handle / Market-Adjusted VCP mapping; source gives up to about 35% and months, and does not map to Cup & Handle or Market-Adjusted VCP.)

**CK-255** [ipo_class] EOD-codable. BOTTOM_CARVING: very deep decline; prolonged correction; Stage-4 or Stage-1-like behaviour; long accumulation or recovery. Above about 35% depth. At some point the structure may no longer be meaningfully an IPO base: store ipo_family_relevance, not a binary cutoff.
- State: IPO; magnitude or structural
- Mechanism: Structural repair, not a short base.
- Source: A:515-527; A:664-683; A:1236
- Codability: EOD-codable. Depth is EOD.
- Doc delta: CONTRADICT (doc l.101 sets >40% as Bottom Carving and disqualifies it from standard breakouts; doc l.103 says 'multi-quarter'; doc l.759 hard-vetoes >40%. Source uses about 35% and a relevance score, not a veto.)

**CK-256** [ipo_class] EOD-codable. Time-compression risk: a deep base with rapid recovery from the low and little right-side contraction = time-compression risk. Expose raw features (sessions from low to left-high zone, sessions in right-side tight area, ATR, range and volume contraction); do not create a magic score initially.
- State: IPO deep bases
- Mechanism: Price returns to the breakout zone before supply is absorbed.
- Source: A:722-759; A:1680-1697
- Codability: EOD-codable. Session counts and contraction measures are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-257** [ipo_class] EOD-codable. Supply absorption for deep bases: never judge a deep base only by price recovery. Bar-by-bar evidence: range contraction, volatility contraction, overlap, successive lows, right-side tightness, volume contraction and failed downside progress. Depth x duration gives context; bar-by-bar gives evidence.
- State: IPO deep bases
- Mechanism: Recovery alone does not prove absorption.
- Source: A:786-806
- Codability: EOD-codable. Contraction measures are EOD; thresholds not given.
- Doc delta: REFINE (doc l.101 treats a drastic volume dry-up with red candles and extreme spread tightness as the single non-negotiable trigger; source requires multi-factor evidence.)

**CK-258** [ipo_class] EOD-codable. Do not substitute the taxonomy for structure analysis: depth x duration says how much supply may need absorption; the VCP and bar-by-bar engine tests whether absorption appears to be occurring. Existing IPO VCP and TVCP features remain.
- State: IPO
- Mechanism: Class is context, structure is evidence.
- Source: A:808-826
- Codability: EOD-codable. Structural features are EOD.
- Doc delta: CONTRADICT (doc l.759 defines Market-Adjusted VCPs by 20-35% depth alone; the source names no such class and forbids judging by depth alone (A:2068).)

**CK-259** [entry] EOD-codable. Entry hierarchy: low cheat; mid cheat; right-side tight area; left-side-high breakout; PDH refinement; ORB refinement. Show only entries that exist.
- State: IPO
- Mechanism: Multiple entry families for the same base.
- Source: A:828-841; A:950-966
- Codability: EOD-codable. Levels are EOD; PDH and ORB need intraday.
- Doc delta: REFINE (doc l.187 lists Chhirag Deep-Base Cheat as an active entry in choppy markets only; source lists cheats as entry families with conditions, not a regime gate.)

**CK-260** [entry] EOD-codable. Left-side-high breakout (conventional): break above the base's left-side high. Clear confirmation and simple structure; disadvantage is wider risk or later entry.
- State: IPO
- Mechanism: Confirmed breakout at the cost of distance.
- Source: A:845-865
- Codability: EOD-codable. Level is EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-261** [entry] EOD-codable. Low cheat: a tight area near the lower part of the base. Requires supportive context, a defined tight area and no uncontrolled downside expansion. Advantages: earlier entry, closer structural stop, better R efficiency.
- State: IPO
- Mechanism: Earlier tight entry with a nearer stop.
- Source: A:869-887
- Codability: EOD-codable. Tight-area definition is not given numerically.
- Doc delta: REFINE (doc l.187 uses the cheat as a choppy-only entry; the source's conditions differ.)

**CK-262** [entry] discretionary. Mid cheat: a tight area in the middle or recovery region of the base; earlier positioning before the full base breakout; must remain structure-led.
- State: IPO
- Mechanism: Positioning inside the base.
- Source: A:891-904
- Codability: discretionary. Area definition is structural judgement.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-263** [entry] EOD-codable. Right-side tight area: any mature tight area on the right side can be an entry candidate if supply appears absorbed, the pivot is clear and the stop is structurally definable. Represent it independently of whether it is called a cheat.
- State: IPO
- Mechanism: Right-side tightness absorbs supply.
- Source: A:906-916
- Codability: EOD-codable. Pivot and stop are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-264** [entry] EOD-codable. PDH refinement: a previous-day-high entry can refine a tight area, only when higher-timeframe structure already qualifies. Lower timeframe refines execution; it does not create the setup.
- State: IPO
- Mechanism: Execution refinement only.
- Source: A:920-933
- Codability: EOD-codable. Prior daily high is EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-265** [entry] needs-intraday. ORB refinement: an opening-range breakout may reduce risk inside an already-qualified IPO structure. ORB is not an IPO setup; it is an execution refinement.
- State: IPO
- Mechanism: Execution refinement only.
- Source: A:936-948
- Codability: needs-intraday. Opening range is intraday.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-266** [sizing] EOD-codable. Scaling: an earlier cheat entry plus a later main breakout can support scaling; total size is set by the risk engine, not by conviction.
- State: IPO
- Mechanism: Two-stage entry with one risk budget.
- Source: A:968-992
- Codability: EOD-codable. Entry levels and quantity are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-267** [stop] EOD-codable. Stop efficiency comparison: compare the left-side-high entry stop distance with the cheat entry stop distance to quantify whether the earlier entry materially improves risk geometry.
- State: IPO
- Mechanism: Earlier entry is only worth it if the stop is much tighter.
- Source: A:994-1006
- Codability: EOD-codable. Stop distances are EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-268** [context] discretionary. Theme context for each IPO: sector, industry, themes, theme state, freshness, breadth and peer confirmation. Theme is context or confirmation, not a hard gate, and not mandatory until internal research shows incremental value. Theme memberships must be point-in-time.
- State: IPO
- Mechanism: Theme may amplify demand but is not proven necessary.
- Source: A:1010-1074; A:2072; A:1538-1548 area; A:1520-1534
- Codability: discretionary. Theme state and freshness need a defined mapping; the source does not define one.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-269** [ipo_class] EOD-codable. IPO_EP is a formal cross-engine subtype (not a plain has_ep flag). IPO + EP thesis: even a struggling IPO can reprice after a new catalyst, moving from weak history to repricing to a new base or trend. Research separately from ordinary IPO base breakouts.
- State: IPO; event
- Mechanism: New information can reprice a weak IPO history.
- Source: A:1078-1134
- Codability: EOD-codable. EP event detection is discretionary (see main ledger).
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-270** [psychology-process] EOD-codable. IPO+EP research cohorts: IPO base without EP; IPO base + EP; deep IPO + EP; shallow IPO + EP; isolated EP; theme-confirmed EP. Measure trigger rate, worked rate, win rate, MFE, MAE, average R and trend persistence.
- State: research
- Mechanism: Separates EP effect from market conditions.
- Source: A:1138-1161; A:1776-1788
- Codability: EOD-codable. Requires outcome logging.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-271** [ipo_class] EOD-codable. Demerged entities behave like IPOs but must not be silently mixed. Use NEW_PRICE_DISCOVERY_SECURITIES with IPO and DEMERGED_LISTING subtypes; T4 v1 may cover IPOs only; then test whether IPO-base rules transfer.
- State: listings
- Mechanism: Different listing mechanics.
- Source: A:1165-1199
- Codability: EOD-codable. Listing type field.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-272** [exit] discretionary. Management varies by IPO subtype: do not apply one exit philosophy to all IPO bases.
- State: IPO
- Mechanism: Subtypes have different behaviour.
- Source: A:1203-1209; A:2075
- Codability: discretionary. Subtype-specific exit rules are not yet validated.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-273** [ipo_class] EOD-codable. Behaviour-family mapping (research framework, not frozen truth): J-Curve -> velocity; IPO Flag -> velocity; Shallow Narrow -> velocity or hybrid; Shallow Wide -> magnitude; Deep Wide -> magnitude; IPO + EP -> event-specific; Bottom Carving -> magnitude or structural. Deep Narrow is not mapped in the source.
- State: IPO
- Mechanism: Maps base class to management family.
- Source: A:1213-1239; A:1232-1236
- Codability: EOD-codable. Class assignment is EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Note: Gap: Deep Narrow has no mapping in the source.

**CK-274** [exit] discretionary. J-Curve and IPO Flag management: source guidance is to sell into strength or trail tightly, because explosive early moves can exhaust quickly, enter prolonged bases or round-trip. Store as SOURCE_MANAGEMENT_GUIDANCE, not an automatic exit rule.
- State: IPO velocity
- Mechanism: Explosive early moves round-trip.
- Source: A:1243-1264
- Codability: discretionary. Sell-into-strength trigger is not defined numerically.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)
- Field-manual refinement: FM l.1615-1621: an IPO base can behave like a flag, where profit into strength may fit. See CK-292 for the FM-stated flag-variation rule.

**CK-275** [exit] EOD-codable. Deep and wide management research candidates: EMA21 structural hold, base-breakout retest, trend persistence, partial sell versus trend hold. Exact rules must be validated before use; the source gives none.
- State: IPO magnitude
- Mechanism: Candidates only.
- Source: A:1268-1281; A:1805-1810
- Codability: EOD-codable. Candidate rules are EOD-testable after validation.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-276** [time] EOD-codable. Two IPO clocks remain mandatory: calendar age since listing and freely traded sessions (excluding locked circuits, abnormal auction sessions and other non-normal conditions where feasible). Freely traded age is more useful than calendar age alone.
- State: IPO
- Mechanism: Locked and auction sessions do not count as trading time.
- Source: A:1538-1555
- Codability: EOD-codable. Needs a circuit and auction calendar.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-277** [time] EOD-codable. Base clock: sessions since the current base began. Three clocks may matter (listing clock, traded clock, base clock); do not conflate listing age, base age and freely traded age.
- State: IPO
- Mechanism: Base age differs from listing age.
- Source: A:1557-1592
- Codability: EOD-codable. Base start date is discretionary; session count is EOD.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-278** [context] EOD-codable. Issue structure fields: issue size, fresh-issue share and OFS share, recorded because very large issues and high OFS proportions are potential concerns. Do not hard-gate until validated; OFS is not a deterministic bearish signal; do not infer OFS percentage from issue size.
- State: IPO
- Mechanism: Issue structure is a research feature.
- Source: A:294-313; A:1740-1756; A:2070-2071; A:2083-2085
- Codability: EOD-codable. Issue terms are external documents.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-279** [psychology-process] EOD-codable. Scanner: do not over-gate. The initial candidate generator must not require subscription above X, listing premium above Y, a strong theme or a specific base class. Flow: T4 candidate -> enrich with context -> classify base -> research outcomes.
- State: IPO
- Mechanism: Source has contradictory successful contexts.
- Source: A:1441-1466; A:1900-1921
- Codability: EOD-codable. Pipeline design.
- Doc delta: CONTRADICT (doc l.97-103 and l.759 apply static or hard-veto depth gates (static 28%, veto above 40%); source says do not over-gate.)

**CK-280** [psychology-process] EOD-codable. Production v1 may use: point-in-time listing date, traded-session age, price structure, base geometry, liquidity and validated entry rules. Research enrichment (subscription, crowding, OFS, issue size, mispricing, theme state, IPO subtype, time compression, external classifications) is promoted only after testing.
- State: IPO
- Mechanism: Production gates require validation.
- Source: A:1468-1493
- Codability: EOD-codable. Production field list.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-281** [psychology-process] EOD-codable. Point-in-time safety: subscription data, issue terms, listing data, theme membership and EP events must be available as of the decision timestamp. Do not attach later theme narratives to earlier IPO decisions without evidence.
- State: IPO
- Mechanism: Look-ahead bias prevention.
- Source: A:1520-1534
- Codability: EOD-codable. availableAt timestamps.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-282** [psychology-process] EOD-codable. Common outcome metrics: trigger rate; NO_TRIGGER, WORKED, WIN, STOPPED, FLAT; MFE; MAE; average R; median R; time to +1R and +2R; failure speed. IPO extras: 20-session and 60-session continuation; trend persistence. Do not show results until samples are sufficient.
- State: research
- Mechanism: Common scoring across IPO and magnitude families.
- Source: A:1631-1676
- Codability: EOD-codable. Outcome logging.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-283** [psychology-process] EOD-codable. Required research studies A-I: depth only vs depth x duration; deep with rapid recovery vs deep with wide recovery; left-side-high entry vs cheat entries; extreme subscription and premium vs moderate demand; high OFS and large issue vs small; negative or weak listing with strong RS vs ordinary; theme-confirmed vs non-theme; IPO+EP vs standard breakout; J-Curve or Flag management vs longer-base management.
- State: research
- Mechanism: Tests each claim before promotion.
- Source: A:1598-1629; A:1680-1788
- Codability: EOD-codable. Study design.
- Doc delta: NEW (not in doc Tier 4, s6 or s7.5)

**CK-284** [ipo_class] discretionary. Candidate ranking: no IPO Context Score yet. Show structured evidence instead (base class, demand, crowding, theme, time-compression risk, entry family). Individual features may be promoted only after research.
- State: IPO
- Mechanism: A composite score would hide the evidence.
- Source: A:1900-1921; A:757
- Codability: discretionary. Display policy.
- Doc delta: CONTRADICT (doc l.101: 'Score = f(Mother Stage, Intermediate Base, Child Trigger)'. The source forbids a magic score until research supports it.)

**CK-285** [psychology-process] EOD-codable. QA fail conditions: reject an implementation if conventional ranges become hard filters without validation; IPO Flag and Fast Flag are merged; deep bases are judged only by depth; time compression is ignored; extreme subscription is always treated positively; negative listings are automatically rejected; OFS is treated as a deterministic bearish signal; theme is made mandatory; EPs inside weak IPO histories are excluded; demerged entities are silently mixed with IPOs; management is identical across all IPO subtypes.
- State: IPO
- Mechanism: Implementation tests.
- Source: A:2061-2075
- Codability: EOD-codable. Test cases.
- Doc delta: CONTRADICT (doc l.759 (static 28% and hard-veto above 40%) and l.101 (single-factor volume trigger) hit at least two of these fail conditions.)

**CK-286** [psychology-process] discretionary. Anti-hallucination rules: no invented subscription data; no institutional-ownership inference without a source; no OFS percentage from issue size; no mispricing label merely for a below-issue listing; no theme called futuristic without a defined mapping; no absorption label without contraction evidence; no low-float inference without free-float data; article examples are not population-level proof; not every cheat area is valid; management guidance is not an automatic exit until tested.
- State: IPO
- Mechanism: Guards against narrative leakage.
- Source: A:2079-2092
- Codability: discretionary. Process rule.
- Doc delta: REFINE (doc l.103 and l.759 use named examples (JYOTICNC, QUADFUTURE, AWHCL) as class boundaries and cite institutional sponsorship; the source treats examples as non-proof.)

### V Field-manual extension (CK-287 to CK-315)

Added from the field manual (FM). Source labels: FM:line = field manual printed line; image N = docx figure imageN.png, viewed where stated. Doc delta is against design/research/POLYMORPHIC_ENGINE_ARCHITECTURE_SOURCE_2026-11-01.md (doc l.N).

**CK-287** [context] discretionary. Classify each rule and trade by participant archetype before use. Long-term compounder: holds through many earnings cycles, often 10-20 years; judged on sustainability, management, balance sheet and compounding. Capital allocator / magnitude: targets a major bull swing or Stage 2 move, about 6-18 months; judged on earnings acceleration, operating leverage, new orders, policy and fresh liquidity. Turnover / velocity: losses resolve quickly, winners commonly 2-4 sessions, 5-10 possible, 10-20 exceptional. Hybrid: enter like velocity, manage like magnitude, with the transition defined in advance. The same rule changes meaning by archetype: moving-average choice, base depth, stop width, holding through corrections, selling strength, pyramiding and market timing.
- State: any
- Mechanism: Different horizons solve different problems; a rule borrowed from one archetype misfires in another.
- Source: FM:459-489; 491-583 (10-20 years at 513; 6-18 months at 541)
- Codability: discretionary. Proxy: planned-hold bucket (velocity / magnitude / hybrid) stored in the objective card; SatMaps has no verified archetype field.
- Doc delta: NEW: doc l.99 utility function (earn, save capital, save profit, save time) has no horizon or archetype tag; doc l.101 and l.103 do not split magnitude from velocity.

**CK-288** [context] discretionary. Judge the thesis by horizon. For holds of many years, test sustainability: can the company survive, is the balance sheet sound, is management trustworthy, can capital compound. For a magnitude trade, test scalability during the active cycle: can sales grow rapidly, can margins expand, can a large order move earnings, can capacity produce a step-change, can a new policy or market create a profit pool. A slow sustainable business can be a poor momentum trade; a temporarily explosive business can be a strong magnitude trade and a poor permanent holding.
- State: any
- Mechanism: The two questions answer different horizons; mixing them mis-rates both kinds of trade.
- Source: FM:585-613
- Codability: discretionary. Proxy: sales growth and operating-margin trend from an EOD-available financials source; balance-sheet and management tests need a fundamentals source not verified in SatMaps.
- Doc delta: NEW: doc has no sustainability-versus-scalability split; doc l.99 is not horizon-specific.

**CK-289** [context] EOD-codable. Run five discovery scans, each answering a different question. (1) Daily action / stocks in play: gap %, net change %, daily range %, turnover, relative turnover, volume, market cap, theme, catalyst. (2) Weekly and two-week gainers, to catch trends whose one-day move is quiet; no single percentage for every market (a 10% weekly move can be exceptional in a muted tape and ordinary in a hot one). (3) Quarterly gainers and losers: established leaders, climactic candidates, leaders turning exhausted. (4) Distance from the 52-week high or low: within roughly 15% of an extreme is a broad discovery filter, not a setup. (5) Total-universe scan: first filter is liquidity, not chart pattern. No scan output is a trade signal.
- State: any
- Mechanism: Different windows catch different stages of a move; one-day scans miss quiet multi-week leaders.
- Source: FM:1627-1703; 1705-1745 (liquidity first); 1315 (gap and range formulas)
- Codability: EOD-codable. Proxy: OHLCV and turnover fields; gap = open / prior close - 1; 52-week extremes from the trailing 252-session high and low (proxy, not an FM number); market cap needed for scan 1.
- Doc delta: NEW: doc l.469 (Pryzby Row 34) uses only a 52-week-high list; no Chhirag five-scan architecture in doc Tier 4, s6 or s7.5.

**CK-290** [psychology-process] EOD-codable. Keep a why-did-it-move diary for each stock-in-play candidate with these fields: date, stock, move, gap, relative turnover, reason, catalyst type (earnings, order, policy, theme), business significance of the catalyst, whether the move followed through, and whether a clean setup formed later. Purpose: build the chain business change -> liquidity response -> price behaviour. Do not memorise news.
- State: any
- Mechanism: Repeated logging builds recognition of how this market responds to each catalyst type.
- Source: FM:1753-1797
- Codability: EOD-codable. Numeric fields (move, gap, relative turnover, follow-through, later setup) auto-filled from EOD; reason and significance entered manually (discretionary).
- Doc delta: NEW: doc l.245 requires four pre-entry journal fields only; no catalyst-response diary.

**CK-291** [context] EOD-codable. A new listing is not a setup by itself. Keep it on the watch list and wait for: a genuine base; tightness; evidence of supply absorption; a valid entry; liquidity sufficient to enter and exit; and a real catalyst or leadership reason where appropriate. Do not reject a listing merely because a 150-day or 200-day average does not exist yet. Judge the available history for enough liquidity, a coherent base rather than random listing volatility, tightening with reduced supply, relative strength in market weakness, and a clear trigger and invalidation. Standard trend templates need adapting for new listings.
- State: IPO (listed recently)
- Mechanism: Listing age removes long averages and overhead-supply history, so the trend template cannot be applied unchanged.
- Source: FM:1561-1605
- Codability: EOD-codable. Proxy for the liquidity, tightness and relative-strength checks: turnover floor (see CK-039), range contraction and reduced volume over trailing sessions, sessions since listing (see CK-276). Base judgement is discretionary.
- Doc delta: REFINE: doc l.103 replaces a static IPO rule with a five-class engine, but doc l.297 keeps a static IPO_BREAKOUT first-base depth of 28% or less; the FM adds that absent long averages are not a rejection.

**CK-292** [entry] discretionary. IPO-base flag variation: an IPO base can sometimes behave more like a flag after an initial move. In that variation taking some profit into strength may make more sense than in a slower magnitude-style IPO base. Test the question: is this new stock absorbing supply and preparing another leg, or is it volatile only because it is new? Do not turn this into a rigid pattern taxonomy.
- State: IPO (after initial move)
- Mechanism: A flag after an impulse is exhaustion-prone, so profit into strength is the matching exit tier.
- Source: FM:1615-1621
- Codability: discretionary. Proxy: distance from base low after the first impulse and tightness of the pause; the FM gives no threshold.
- Doc delta: NEW: doc l.103 names IPO Flag as a high-velocity class; doc has no profit-into-strength rule for the flag variation. Addendum CK-274 gives management guidance only.

**CK-293** [entry] needs-intraday. Enter from the completed contraction boundary, not from the confirmation bar. Sequence: identify the completed contraction; mark the recent high, prior-day high or tight-area boundary; enter as price turns through that level; keep invalidation close to the contraction; let the later range expansion confirm the thesis. If the confirmation bar has already expanded several percent, the stop is too far away. The same applies to a mechanical 4% Momentum Burst entry.
- State: any (after a contraction)
- Mechanism: Waiting for the expansion bar widens the stop, which breaks the R:R that justified the trade.
- Source: FM:3193-3211; 3195-3197
- Codability: needs-intraday. EOD proxy: next-session high exceeds the marked level, stop at the contraction low; the true turn through the level needs intraday data.
- Doc delta: NEW: doc l.179 names a WIB entry inside a 4-8 week Mother VCP but gives no contraction-boundary entry or stop rule.

**CK-294** [setup] EOD-codable. Volatility contraction exists at several scales: between major swings, inside the final swing, in daily ranges, in intraday ranges, in volume, in Bollinger-band width, and as NR7-style narrow-range days. A base can show swing contraction while its final days contract further; that last internal contraction is the most useful entry reference. Do not count contractions without reading their behaviour (see CK-073).
- State: any
- Mechanism: Each scale measures supply exhaustion; the finest scale locates the entry with the smallest stop.
- Source: FM:3171-3191; 2633-2657; 9619-9620 (NR7 + IV formula withheld)
- Codability: EOD-codable. Range, volume, Bollinger width and NR7 are computable from OHLCV; choosing the scale is discretionary. The IV term is withheld in the FM and not coded.
- Doc delta: REFINE: doc l.179 uses one scale (Mother VCP with ADR10/ADR50 <= 0.60 and Deliv_Z >= 2.0); the FM names several scales with no numbers.

**CK-295** [time] needs-intraday. Do not automatically treat a first-five-minute undercut as high-quality evidence of demand. An undercut right after the open can come from illiquidity, opening imbalance, or rebalancing and noisy flows.
- State: any (opening auction)
- Mechanism: Opening prints are often mechanically distorted; they are weak evidence until the auction settles.
- Source: FM:3107-3117
- Codability: needs-intraday. Needs first-five-minute bars; no EOD proxy.
- Doc delta: NEW: doc l.239 names the 09:00-09:30 opening-drive window only; no undercut-evidence rule.

**CK-296** [context] EOD-codable. EP on a bad market day: the stock can trade down on the event day even when the news is constructive. Watch three things: whether selling fails to continue; whether the stock closes better than expected; whether the next session reclaims the event-day structure. The event has not disappeared because the first reaction was messy.
- State: post-event (weak market day)
- Mechanism: A broad-market selloff can mask a stock-specific repricing; the next-session reclaim is the test.
- Source: FM:3571-3583
- Codability: EOD-codable. Proxy: close versus event-day range; next-session close above the event-day low or structure level as defined in the rule set.
- Doc delta: NEW: doc l.51 names EP_EVENT and EP_DELAYED variants; no bad-market-day reclaim rule.

**CK-297** [context] discretionary. Measure a catalyst against the company's normal business. Express an order as a multiple of normal sales: a Rs 3,000 crore order is very different for a company with Rs 4,000 crore annual sales than for one with Rs 50,000 crore. Compare the order with its execution period: an order executable over five years is not the same as one executable in a year. The ratio measures significance; the FM gives no cut-off.
- State: EP / catalyst
- Mechanism: Economic significance is relative size, so the same headline order can be irrelevant or transformational.
- Source: FM:3647-3653; 3761-3765
- Codability: discretionary. Proxy: order value from exchange announcements divided by trailing annual sales from financials; neither source is verified as a SatMaps feed.
- Doc delta: NEW: doc EP_EVENT (l.179) gates on gap and relative volume only; no order-to-sales significance measure.

**CK-298** [context] discretionary. Capacity and policy catalysts need tests before they count. New capacity matters only if demand exists, utilisation can rise, margins support the economics, and the market has not already priced it. For policy or regulation, ask who benefits directly, who benefits indirectly, and whether the benefit is temporary or structural.
- State: EP / theme
- Mechanism: Capacity without demand or utilisation is idle cost; a policy benefit already in price is not a repricing.
- Source: FM:3767-3781
- Codability: discretionary. No EOD proxy; utilisation and beneficiary lists need external sources.
- Doc delta: NEW: doc has no capacity-utilisation or policy-beneficiary test.

**CK-299** [context] EOD-codable. Linearity can emerge. A historically messy stock is not permanently disqualified: once it enters a major cycle with sustained participation, its behaviour can become orderly. Ask whether a repeatable behavioural rhythm has developed that was absent before; that transition is itself information. The FM gives no threshold for when linearity has emerged.
- State: linear (emerging)
- Mechanism: Sustained participation makes behaviour more orderly; a new rhythm is a state change, not noise.
- Source: FM:4301-4311
- Codability: EOD-codable. Proxy (research label only): count of moving-average touches followed by a reclaim over a trailing window, and gap frequency. No FM threshold.
- Doc delta: NEW: doc l.143 discusses moving-average lag and whipsaw; no linearity-emergence test in doc.

**CK-300** [context] EOD-codable. Keep two relative-strength readings apart. RS line: stock performance versus a benchmark. RS rating: performance versus the broader universe, combining several lookbacks with more weight on recent performance. The FM says exact rating weights are not needed for the behavioural reading; the deeper test is behavioural RS, where the stock refuses to fall under market or sector pressure. The rating formula is withheld (CK-235).
- State: any
- Mechanism: The line measures relative path; the rating ranks the universe; behaviour under pressure is the evidence.
- Source: FM:1419-1447
- Codability: EOD-codable. RS line: stock / benchmark ratio and its slope; multi-window percentile as a rating proxy. The FM rating formula is not reproduced.
- Doc delta: NEW: doc l.417 lists Relative Strength as one TIGERS factor; no RS-line versus RS-rating split.

**CK-301** [context] EOD-codable. List the resources each strategy consumes: capital, risk budget, time, market opportunity, a favourable regime, liquidity, the price move still available after entry, attention and portfolio capacity. Example: a position that makes 10% but ties up capital for 90 days can be less useful to a turnover trader than a 5% move completed in four days. The correct metric depends on the objective.
- State: any
- Mechanism: Each strategy spends a different scarce resource; the metric must match the resource being spent.
- Source: FM:6281-6315 (opportunity cost 6317-6327)
- Codability: EOD-codable. Proxy: capital-days per unit of R (days held times position size), computable from the trade log.
- Doc delta: NEW: doc l.99 'save time' (time-stops) is the nearest concept; no capital-days or resource inventory.

**CK-302** [market] needs-intraday. In a healthy bull market, a negative open driven by old, already-known news is an opportunity test, not a buy signal. Fresh deterioration in the underlying story is the disqualifier. The gap itself is not the signal; watch the market's reaction to it.
- State: healthy bull; negative open
- Mechanism: Known news already in price is absorbed by demand; a fresh break in the story is not.
- Source: FM:6533-6539
- Codability: needs-intraday. EOD proxy: next-session close versus open; news-age classification is discretionary.
- Doc delta: NEW: doc has no old-news gap test.

**CK-303** [market] EOD-codable. Do not classify a bull regime from a rally alone. The FM rejects the inference that a rally means the first year of a three-year bull, so hold everything. Use breadth, leadership, setup follow-through, stock behaviour and trade feedback as evidence; aggressiveness rises because setup quality, participation, follow-through and own trade feedback improve.
- State: bull regime classification
- Mechanism: A rally is one observation; regime needs several independent confirmations.
- Source: FM:8879-8887; 6487-6493
- Codability: EOD-codable. Proxy: breadth percentages, breakout follow-through rate, leadership count (all EOD-computable).
- Doc delta: CONFIRM: doc l.167 (Cold / Neutral / Hot sizing matrix) and l.169 (Persistent / Trending state: Hurst > 0.55, correlation < 0.40, VIX < 18, Nifty above 200 SMA and 21 EMA) already require measured regime evidence; the three-year inference is not in the doc.

**CK-304** [psychology-process] discretionary. Treat the learning path as horizons, not calendar promises. Year 1: learn the language and avoid catastrophic mistakes. Year 2: build repeatable execution and collect evidence. Years 3 to 5: refine judgement, sizing, management and regime adaptation. Beyond that keep updating, because markets change. The FM states these are not mandatory milestones.
- State: any
- Mechanism: Skill comes from repeated decisions under uncertainty; calendar time alone produces no evidence.
- Source: FM:6753-6765
- Codability: discretionary. Process rule; no measurable proxy.
- Doc delta: NEW: doc has no learning-horizon or live-sample requirement.

**CK-305** [psychology-process] discretionary. Use automation to narrow the universe and deliberate manual review on the shortlist. Manual chart review builds visual and procedural memory: what clean tightness looks like, how failed setups differ from healthy ones, how a stock normally reacts around moving averages, and what an unusual change of behaviour looks like. Do not scroll thousands of charts every day.
- State: any
- Mechanism: A shortlist reviewed by eye keeps the system from becoming a black box.
- Source: FM:6767-6785; 6909
- Codability: discretionary. Proxy: count of manually reviewed shortlist charts per week, logged in the journal.
- Doc delta: NEW: doc l.211 (Wright attention bottleneck) and l.215 (VLM chart audit) are different; no shortlist manual-review rule.

**CK-306** [psychology-process] discretionary. Read the authors of a method in chronological order. Later authors borrow and modify supply, relative strength, stages, bases, breakouts and position management from earlier ones. Understand the lineage so that two rules solving the same problem in different ways are not combined. The purpose is to understand why a rule exists, not to honour its history.
- State: any
- Mechanism: Combining rules from different lineages can contradict them; lineage shows which problem each rule solves.
- Source: FM:6855-6875
- Codability: discretionary. Process rule; no measurable proxy.
- Doc delta: NEW: extends CK-064 (where did this rule come from) with lineage ordering; doc has no lineage rule.

**CK-307** [psychology-process] discretionary. Build procedural recognition from repeated observation and live execution: normal versus abnormal pullback, healthy versus suspicious volume, late versus early trend, acceptable versus dangerous opening, and real versus weak tightness. Like a driver's steering corrections, these become recognition rather than calculation; they are learned through chart review and live trades, not reading alone.
- State: any
- Mechanism: Recognition is trained by outcome-linked repetition, which reading cannot supply.
- Source: FM:6893-6909
- Codability: discretionary. Proxy: a labelled bank of reviewed charts, labels fixed before outcomes are seen.
- Doc delta: NEW: doc has no procedural-recognition rule.

**CK-308** [psychology-process] discretionary. Label each losing or poor decision as analytical (the read was wrong), executional (the read was right and the execution was wrong) or random (a sound decision that lost to variance). Answer four written questions: why did I take it, what did I expect, what evidence would have changed my mind, what did I feel.
- State: any
- Mechanism: Separating the error class stops process errors being written off as variance, and variance being fixed as process errors.
- Source: FM:6929-6941
- Codability: discretionary. Label is discretionary; proxy: an error-class journal field plus MFE and MAE to separate variance.
- Doc delta: NEW: doc l.245 requires four pre-entry journal fields; no error-class label.

**CK-309** [psychology-process] discretionary. Research counts only if it changes a decision: which stock is selected, where to enter, how much to risk, how long to hold, or when to avoid the setup. A sophisticated explanation written after the fact that changes none of these is entertainment, not evidence.
- State: any
- Mechanism: A research item with no decision consequence cannot improve results.
- Source: FM:7397-7411
- Codability: discretionary. Gate: each research item logs the decision it changed, or 'none'.
- Doc delta: NEW: doc has no decision-change gate; doc l.621 ranks setups by net-of-friction expectancy, a different rule.

**CK-310** [psychology-process] EOD-codable. Journal template, 29 fields: Date; Symbol; Strategy; Setup; Market state; Theme/group; Catalyst; Entry; Stop; Stop %; Quantity; Allocation %; Portfolio risk %; Initial R target; Scale-in allowed; De-risk rule; Trail; Exit mode; Actual exit; Realized R; MFE; MAE; Hold time; Followed plan?; Emotional state; External influence; Best decision; Worst decision; One improvement.
- State: any
- Mechanism: A fixed schema makes trades comparable across periods and lets a review be run by query.
- Source: FM:8979-9041 (Appendix D)
- Codability: EOD-codable. EOD-codable (proxy from fills and logs): Date, Symbol, Entry, Stop, Stop %, Quantity, Allocation %, Portfolio risk %, Initial R target, Actual exit, Realized R, MFE, MAE, Hold time (14 fields). Discretionary: the other 15.
- Doc delta: NEW: doc l.245 names four pre-entry journal fields; no 29-field schema in doc.

**CK-311** [context] EOD-codable. Daily situational-awareness template (Appendix C) has four blocks. Broad market: trend; 10/20/50/200 breadth; 4% advances vs declines; new highs and lows; participation trend; extension; distortions and events. Leadership: top industries; top themes; strongest stocks; stocks resisting weakness; new IPO leadership. Setup quality: breakout follow-through; EP quality; momentum-burst quality; linear/pullback quality; reversal quality; bench strength. My portfolio: open risk; correlation; event exposure; positions extended; positions near invalidation. Conclusion: what is happening; why; what is likely next; priority strategy; aggressiveness; what would prove me wrong.
- State: any
- Mechanism: Writing each block daily forces the same observation on each market day, so later review can test the calls.
- Source: FM:8951-8977; image100
- Codability: EOD-codable. Broad market, leadership and setup-quality counts are EOD-computable proxies; the conclusion block is discretionary.
- Doc delta: NEW: doc has regime gates (l.167, l.193) but no setup-quality-by-family or aggressiveness field; CK-218 covers pre-market items only.

**CK-312** [setup] EOD-codable. Setup matrix keyed by engine, not appearance (FM X-1): engine, best context, typical entry, main failure. Eighteen rows. First Pocket Pivot: demand after base; Stage 1 or early Stage 2; turn through tightness; fails when demand does not sustain. Continuation Pocket Pivot: trend resumes after mild reaction; linear uptrend; turn from a rising 10/20 zone; fails on upward wedge or extension. Base Breakout: range to trend; completed base; pivot or tight-area break; fails when breakout runs into supply. Momentum Burst: short-term urgency; active stock in a bull swing; pre-expansion tightness; fails when bought after extension. Dollar Breakout: Momentum Burst logic with lower percentage volatility; high-priced liquid stock; absolute or relative expansion; fails on fixed-percentage rules. Short Stroke: strong impulse, weak correction; healthy trend; turn after tight correction; fails in late-stage exhaustion. Power Play: extreme demand, brief reset; fresh powerful move; first controlled reset; fails when climax is mistaken for strength. Linear Pullback: repeated trend rhythm; clean linear stock; turn near normal MA rhythm; fails on change of character. IPO Base: new-stock supply discovery; liquid new listing; base, flag or shakeout; fails with poor liquidity or no real base. Pre-emptive IPO Shakeout: early magnitude entry; right-stock IPO; shakeout reclaim or turn; fails on an illiquid opening fake-out. EP Immediate: value unlock reprices now; strong catalyst; opening or daily break; fails when the event is priced in. EP Reassessment: digestion after the event; post-event balance; base-and-break; fails without follow-through. EP Undercut Reversal: failed post-event selloff; catalyst intact; reclaim of green-bar high; fails when the thesis is broken. Parabolic Long: selling exhaustion; strong stock in a bear swing; turn after intense decline; fails when the bounce is treated as a new trend. Undercut-and-Rally: failed breakdown; obvious low; reclaim; fails on continuation lower. Parabolic Short: climactic late-stage extension; mature Stage 2; failure after acceleration; fails when fresh strength is shorted. Weak Structure Short: fast decline and weak bounce; bear or late-cycle stock; short the bounce turn; fails on squeeze or earnings. Core plus Tactical: monetise extension without losing the core; mature magnitude winner; trim and rebuy; fails through overtrading.
- State: any
- Mechanism: A lookup keyed by engine and failure mode stops visually similar patterns being traded as the same engine.
- Source: FM:7789-7981 (X-1 matrix)
- Codability: EOD-codable. Setup tag and failure-mode lookup are EOD-codable; assigning the engine to a chart is discretionary.
- Doc delta: REFINE: doc l.297 and l.333 record 18 flat setup types in build_setups.py against a 1-3 specialisation rule; the FM's 18 rows are keyed by engine and failure mode, not flat labels.

**CK-313** [entry] EOD-codable. Playbook failure and avoid lists (FM X-2). First Pocket Pivot fails when the expansion is reversed at once, when a high-volume downside reaction follows, or when the tight base is lost. Base Breakout avoids: a V-shape with no supply absorption, an extended chase, a weak reaction before the breakout, repeated failed breakout behaviour. Power Play avoids: buying after a second large expansion has stretched R:R; calling every large percentage advance a Power Play; confusing a late-stage climax with fresh urgency. Short Stroke avoids: an extreme climax, unless the strategy explicitly trades late-stage continuation.
- State: any
- Mechanism: Each playbook has a named way to fail; a trade that matches a failure list is not the setup.
- Source: FM:8085-8091; 8221-8223; 8249-8259; 8293-8299
- Codability: EOD-codable. Proxy: next-session close below the expansion-bar low; downside volume ratio on the reaction day; close below the tight-base low.
- Doc delta: NEW: doc has no playbook-level failure list; ledger CK-113 to CK-116 carry individual points only.

**CK-314** [psychology-process] EOD-codable. Minimal operating loop, 12 steps (FM XI-4 and image97): 1 define timeframe and strategy; 2 check market environment; 3 find where participation is expanding; 4 find the leader or stock in play; 5 read price behaviour; 6 identify a valid setup; 7 mark trigger and invalidation; 8 calculate stop distance and size; 9 define de-risk, add and exit before entry; 10 execute only if the trigger occurs; 11 journal action and reaction; 12 review and improve after a sample.
- State: any
- Mechanism: A fixed order removes the step where a trade is taken before its exit and size are defined.
- Source: FM:8937-8941; image97 (docx figure)
- Codability: EOD-codable. EOD-computable: steps 2, 3 and 8 (breadth, 4% counts, stop and size calculator). Steps 1, 4, 5, 6, 7, 9, 10, 11, 12 are discretionary or logging.
- Doc delta: NEW: doc has no minimal operating loop; doc s8.5 (l.727) is a build-sprint plan, not a trading loop.

**CK-315** [context] discretionary. Operating principle (FM XII-13): identify the right stock and interpret its behaviour in context; act only when the setup gives definable risk; size the position by portfolio risk rather than conviction; manage it according to the objective chosen before entry.
- State: any
- Mechanism: The chain orders selection, trigger, sizing and management; conviction is not an input to size.
- Source: FM:9647-9652
- Codability: discretionary. Summary rule; each clause maps to CK-138 (planning), CK-156 (sizing) and CK-007 (objective).
- Doc delta: CONFIRM (partial): doc l.99 lists capital-protection exits and time-stops; the doc does not state the sizing-by-portfolio-risk rule.

## Excluded material (not turned into rules)

- Reading guides and framing: M:1-130, M:9-33 (no trading rule).
- Glossary, recommended reading and provenance tables: M:9334-9378, M:9512-9545, M:9574-9584 (definitions and book names only).
- Worked cards and examples without new rules: A:761-782 (beginner and pro interpretations), A:1041-1074, A:1368-1418 (illustrative values such as Theme RS 91 or 31% depth), A:1925-1952.
- UI, stock-page, history-filter and terminology material: A:77-83, A:1836-1896, A:1956-2020.
- Data schemas and field lists, kept only where they carry a rule: A:166-195, A:1097-1112, A:1288-1301, A:1305-1364, A:1497-1516.
- Build sequence, architecture diagrams and the source-conflict matrix (summarised into rules): A:97-146, A:1820-1832, A:2024-2057, A:2096-2137.
- Research experiment detail (rule IDs keep the list; no outcome data exists): A:1598-1629, A:1680-1794 (kept as one study-design rule).
- Chhirag atomic coverage ledger (CSV) referenced at M:9508-9510: not supplied, not read.

## Open gaps the sources leave unresolved

- Full seven-setup EP framework is withheld as proprietary (M:3953, M:9460). Only six entry families are taught.
- RS rating weighting formula is not given (M:1495, M:9462).
- 3 ISV extension has no defined formula (M:9142, M:9463).
- NR7 plus IV contraction formula is not reproducible (M:9563).
- Classical 10-day pocket-pivot volume rule is referenced but not stated (M:3222-3224).
- No universal pyramiding quantity ladder (M:6075-6091, M:9465).
- No single opening-range duration for EP entries (M:3732, M:9466).
- No universal turnover floor (M:1416, M:9467); no universal breadth normal (M:1067, M:9468); no single moving-average period (M:2321, M:9469); no single base depth (M:9470).
- Tactical trim threshold ('excessive extension') is not given (M:9566).
- Trade-count step between 0.05% and 0.5% risk is not exact (M:5565, M:9554).
- Deep Narrow has no behaviour-family mapping (A:1213-1239).
- Subtype-specific management rules are candidates only; none validated (A:1268-1281).
- Only 2 of the 25 source files cited by the main manual are supplied (M:9517-9545). Doc claims attributed to Chhirag that are not in these files are unverified, not disproven.
- The TraderLion article the addendum is built on is not supplied (A:5).

## Doc claim check (architecture doc, Chhirag-attributed content)

- DC-01 (doc l.99): Chhirag engine is behavioural TA built on Context, Setup and Entry.. Verdict: CONFIRMED. Evidence: M:133-148, M:1885-1923; A:347-371
- DC-02 (doc l.99): Every action governed by a four-part utility: Earn Money, Save Capital, Save Profit, Save Time.. Verdict: NOT IN SOURCES. Evidence: No Earn/Save/utility framing in either file. The closest is the five-reason exit taxonomy at M:6453-6487.
- DC-03 (doc l.101): Hierarchical Mother-Child nesting; setup scored as f(Mother Stage, Intermediate Base, Child Trigger).. Verdict: NOT IN SOURCES (scoring CONTRADICTED for IPOs). Evidence: Term absent. Nesting is present as smaller-degree structures (M:2984-3014, M:3171-3190). Source defers any IPO score (A:757, A:1900-1921).
- DC-04 (doc l.101, 179): WIB is an asymmetric early entry inside a 4-8 week base nested in a multi-month mother pattern, with a micro-stop; a WIB alone is insufficient for a positional trade.. Verdict: REFINED. Evidence: Inside bars are conditional (M:2967-2980). Smaller-degree structures have smaller objectives (M:2984-3014). The 4-8 week, micro-stop and mother-pattern specifics are not in the sources.
- DC-05 (doc l.101): Base depth above 10%: a single bounce is untradeable because sharp falls trap buyers.. Verdict: NOT IN SOURCES. Evidence: No 10% rule. Sources treat 15-25% base corrections as normal to hold through (M:6185, M:6437) and mention tolerating 10-20% drawdowns (M:3081).
- DC-06 (doc l.101): Base depth above 10%: systematic volatility reduction with mandatory successive contractions T1>T2>T3.. Verdict: CONTRADICTED. Evidence: M:2862-2886: do not worship the contraction count; the requirement is that each reaction costs less price damage. No 10% trigger.
- DC-07 (doc l.101, 103, 759): Base depth above 40% is Bottom Carving and is disqualified from standard breakouts.. Verdict: CONTRADICTED. Evidence: A:526-527 and A:532: Bottom Carving is above about 35%; boundaries configurable. A:683: store relevance, not a binary cutoff. A:825 and A:2065-2068: classify, do not hard-gate.
- DC-08 (doc l.101): AWHCL formed a 52% deep, 2-year bottom-carving base before breaking out.. Verdict: NOT IN SOURCES. Evidence: Example not in either file. Article examples are not population proof (A:2079-2092, item 8).
- DC-09 (doc l.101): Stock drifting sideways without volatility tightening is overdoing the base and is rejected by a time filter.. Verdict: NOT IN SOURCES. Evidence: No time-reject rule. Sources say time correction is needed for absorption (M:2698-2720, M:3081-3085).
- DC-10 (doc l.101): Drastic volume dry-up on downswings and red candles plus extreme daily tightness is the non-negotiable trigger for every valid base.. Verdict: CONTRADICTED. Evidence: Volume is context, not a colour vote (M:2018-2073, M:2589-2593). Low-volume pullbacks are constructive only when downside progress is weak (M:2581-2583). IPO absorption is multi-factor (A:786-806). Conditional truth (M:2239-2301).
- DC-11 (doc l.103): IPO Flags and J-Curves produced +230% post-breakout advance in 8 weeks (+340% within 9 weeks of listing).. Verdict: NOT IN SOURCES. Evidence: No performance figures in either file. A:2079-2092 forbids treating examples as proof.
- DC-12 (doc l.103, 759): Shallow-Narrow: 7-21 days, 10-20% depth; JYOTICNC formed a 15% base over 8 days before +200%.. Verdict: CONFIRMED (depth and duration); JYOTICNC NOT IN SOURCES. Evidence: A:570-577: about 10-20% depth, roughly 3 weeks or less, sometimes 7-8 sessions. JYOTICNC and +200% not in either file.
- DC-13 (doc l.103): Shallow-Wide: 3 to 8+ weeks, below 20-25% depth.. Verdict: REFINED. Evidence: A:586-611: below about 20%; can persist for months. No 3-8 week or 25% figure.
- DC-14 (doc l.103): Deep-Wide (Cup and Handle / Market-Adjusted VCP): 20-35% correction over 2-9 months; QUADFUTURE 29% over 12 days.. Verdict: REFINED; C&H and Market-Adjusted VCP mapping NOT IN SOURCES. Evidence: A:635-660: up to about 35% depth, can extend for months. Cup and handle is a base type (M:2814-2860) but is not mapped to an IPO class. Market-Adjusted VCP and QUADFUTURE are not in either file.
- DC-15 (doc l.103): IPO Bottom Carving is deep corrections above 40% requiring multi-quarter repair.. Verdict: CONTRADICTED. Evidence: A:526-527 (above about 35%). Multi-quarter repair is not in either file.
- DC-16 (doc l.103): Five behavioural regimes based on depth-to-duration proportionality.. Verdict: REFINED. Evidence: Source has a depth x duration matrix (A:536-556) plus two timing families, J-Curve and IPO Flag (A:468-511). Five primary classes are listed at A:424-436.
- DC-17 (doc l.103): Shallow bases allow institutional sponsorship to accumulate quietly.. Verdict: CONTRADICTED. Evidence: Source warns against inferring institutions (M:1921-1923, M:8955-8969) and against inferring institutional ownership without a source (A:2079-2092, item 2).
- DC-18 (doc l.103): Value-price gap is quantifiable via IPO subscription multiples and issue pricing at the top of the band.. Verdict: REFINED. Evidence: A:201-222: subscription is demand evidence and is not automatically positive. No top-of-band rule in either file.
- DC-19 (doc l.103): Module avoids naively buying the listing-week high.. Verdict: CONFIRMED in spirit. Evidence: M:1646-1666: a new IPO is not itself a setup; wait for base, tightness, absorption and entry.
- DC-20 (doc l.99, 101): Engine dynamically evaluates base depth against consolidation time.. Verdict: CONFIRMED. Evidence: M:2698-2720 (price and time correction); A:722-759 (time-compression concept). The numbers in the doc are not in the sources.
- DC-21 (doc l.69): Five-class IPO taxonomy: J-Curve, Flag, Shallow-Narrow, Deep-Wide, Bottom Carving.. Verdict: CONTRADICTED (omits two source classes). Evidence: Source primary classes are J-Curve, IPO Flag, Shallow, Deep, Bottom Carving (A:424-436). The duration split gives Shallow-Wide and Deep-Narrow as well (A:560-633). The doc's list omits Shallow-Wide and Deep-Narrow.
- DC-22 (doc l.751, 171): When EXPANDING, activate Chhirag Shallow IPOs (regime gate).. Verdict: REFINED. Evidence: No regime gate for IPO classes in either file. Bull priorities (M:6627-6639) do list first bases and breakouts. Shallow-Narrow maps to velocity or hybrid (A:1232), not regime.
- DC-23 (doc l.753, 187): When CHOPPY, run Chhirag Deep-Base Cheat entries (cheat-only regime gate).. Verdict: REFINED. Evidence: Cheat entries exist (A:869-916) and their conditions are given. The term Deep-Base Cheat and the choppy-only gate are not in either file.
- DC-24 (doc l.757): Chhirag's Red-vs-Green VDU as a screen.. Verdict: CONTRADICTED. Evidence: M:2055-2073 and M:2589-2593: colour is a weak comparison and must not decide.
- DC-25 (doc l.757): Day-2 15-minute confirmation; abort on two 15-minute closes below the entry candle low on dead volume.. Verdict: NOT IN SOURCES. Evidence: No 15-minute day-2 rule in either file.
- DC-26 (doc l.757): Relative delivery Z >= 2.0; ticket-size Z >= 1.5; Close > AVG_PRICE; never buy the delivery-spike day.. Verdict: NOT IN SOURCES. Evidence: No delivery or ticket-size concept in either file. Turnover approximately VWAP x volume is in the source (M:1077-1085).
- DC-27 (doc l.759): Replace static 28% depth rule with Chhirag buckets; Market-Adjusted VCPs 20-35% depth when a tight right-side VDU cheat pocket forms.. Verdict: CONTRADICTED (class not in sources). Evidence: Depth x duration with a VCP engine, not depth buckets (A:808-826). A:2068 fails judging deep bases by depth only. The 28% figure is not in either file.
- DC-28 (doc l.179): Chhirag WIB in 4-8W Mother VCP with ADR10/ADR50 <= 0.60 and Deliv_Z >= 2.0.. Verdict: NOT IN SOURCES (thresholds). Evidence: No ADR10/ADR50 or delivery Z-score in either file.
- DC-29 (doc l.235): Chhirag Mother-Child nesting, right-side VDU cleanliness, and clean trender vs choppy gapper grading.. Verdict: REFINED. Evidence: Linearity concept exists (M:4628-4694); no grading scale; mother-child term absent.
- DC-30 (doc l.591): Bear-market benchmarks: 2008-09 (-78% in 60 weeks), 2010-13 (-46% in 146 weeks), 2015-16 (-31% in 43 weeks).. Verdict: NOT IN SOURCES. Evidence: No figures in either file. Main manual says do not treat three legs as a law (M:930-952). Main manual cites 25 supplied files but only two are supplied here (M:9517-9545); unverified, not disproven.
- DC-31 (doc l.593): Bear-grip volume ratio about 0.45x; green-open bull trap.. Verdict: NOT IN SOURCES. Evidence: No ratio in either file; see DC-30 on unsupplied files.
- DC-32 (doc l.601): Cap-tier turnover gates: smallcap >= Rs 5 cr; midcap >= Rs 15 cr; largecap >= Rs 30 cr.. Verdict: REFINED. Evidence: Rs 1-5 cr and Rs 25-30 cr appear only as examples (M:1416, M:1795-1799, M:9431). No cap-tier split and no Rs 15 cr or Rs 30 cr figure. Source says no universal floor (M:1791-1799, M:9415-9421).
- DC-33 (doc l.601): Share size = min(risk / (entry - stop), 0.05 x daily traded volume / estimated days to exit).. Verdict: REFINED. Evidence: Risk-based sizing (M:5493-5512) and exit-route test (M:1803-1808) are in the source. The 0.05 factor and days-to-exit formula are not.
- DC-34 (doc l.601): RSI momentum corridor 55-70.. Verdict: NOT IN SOURCES. Evidence: RSI appears only as a reason not to exit (M:6258).
- DC-35 (doc l.601): Quiet-base breakout: 20+ sessions in 10-12% band on declining volume; breakout on 3% green bar with volume >= 3.5x SMA20.. Verdict: NOT IN SOURCES. Evidence: No such base or numeric volume rule. The source says do not count contractions (M:2862-2886).
- DC-36 (doc l.175, 173, 181): Regime-based size multipliers (Cold 0.5x to Hot 2.0x) and fixed-MA trails (21 EMA two-close rule; trim 1/3 at +2R; 10 EMA trail). Not labelled Chhirag.. Verdict: REFINED (out of Chhirag attribution). Evidence: Source ties aggression to setup quality and trade feedback, not index or regime labels (M:5778-5811); MA choice is per stock (M:6198-6222); linear partials at 3-5R (M:4719).
- DC-37 (doc l.297, 759): IPO_BREAKOUT uses static <= 28% first-base depth to be replaced by Chhirag buckets.. Verdict: NOT IN SOURCES (28%); CONTRADICTED (hard gate). Evidence: 28% is not in either file. Source: do not hard-gate conventional ranges without validation (A:2065-2068; A:825).
- DC-38 (doc l.301): Chhirag IPO Study as the basis for the IPO taxonomy.. Verdict: SOURCE NOT SUPPLIED. Evidence: The addendum's basis is the TraderLion article of 8 March 2025 (A:5). The article itself is not in the supplied files; only the addendum spec is.
- DC-39 (doc l.591-633 (other attributions)): Section 7.5 items attributed to Pryzby, Dalton, Wright, Trader's Handbook, quant audits and repository governance.. Verdict: OUT OF SCOPE. Evidence: These are other teachers or governance items. Not checked against the Chhirag manuals.

## Counts by type and codability

Total rules: 286 (main manual and addendum combined; IPO rules are type ipo_class or are in section U).

| Type | Total | EOD-codable | needs-intraday | discretionary |
|---|---:|---:|---:|---:|
| context | 66 | 33 | 0 | 33 |
| setup | 11 | 7 | 0 | 4 |
| entry | 43 | 33 | 6 | 4 |
| stop | 10 | 9 | 0 | 1 |
| exit | 33 | 17 | 0 | 16 |
| sizing | 24 | 19 | 0 | 5 |
| time | 10 | 6 | 2 | 2 |
| market | 27 | 16 | 0 | 11 |
| ipo_class | 20 | 19 | 0 | 1 |
| psychology-process | 42 | 21 | 0 | 21 |
| **Total** | **286** | **180** | **8** | **98** |

Doc delta counts: CONFIRM 9, REFINE 26, CONTRADICT 10, NEW 241 (rules). Rules whose source numbers are unspecified and carried as discretionary: 3.
Doc claim verdicts: 39 claims checked (DC-01 to DC-39).

## REFINE and CONTRADICT items versus the architecture doc

Rule-level:
- CK-012 REFINE (M:6627-6639): doc l.73, l.751: doc gates bull/choppy by Hurst/VIX and lists VCP/C&H as bull setups, which the source does not.
- CK-014 REFINE (M:6662-6676): doc l.751-753 hard-gates standard breakouts OFF in CHOPPY; the source only lowers aggression and prioritises, it does not give a hard OFF gate.
- CK-036 REFINE (M:746-768; M:954-980; M:8817): doc l.751-753 hard-gates breakouts OFF in CHOPPY; source's first step is strategy priority, not a hard gate.
- CK-039 REFINE (M:1416; M:1795-1799; M:6002-6007; M:9431): doc l.601 sets cap-tier gates Rs 5 cr small / Rs 15 cr mid / Rs 30 cr large; source gives no cap-tier split and no Rs 15 or Rs 30 cr figure.
- CK-040 REFINE (M:1408-1426; M:1783-1826; M:1803-1808): doc l.601: share cap min(risk/(E-S), 0.05 x daily volume / days-to-exit). Concept confirmed; the 0.05 factor and days-to-exit formula are not in the source.
- CK-055 CONTRADICT (M:2018-2073; M:2559-2593): doc l.101 makes drastic volume dry-up on red candles a non-negotiable trigger; doc l.757 uses Chhirag's Red-vs-Green VDU. Source says colour is a weak comparison.
- CK-060 REFINE (M:2239-2301): doc l.751-753 hard-gates standard breakouts OFF in CHOPPY; source expresses conditionality as priority weighting, not a hard OFF gate.
- CK-061 REFINE (M:2305-2327; M:2510-2531; M:6198-6213; M:9437): doc l.173 and l.181 use fixed averages (21 EMA two-close rule; 10 EMA trail) as rules; source says select the average per stock.
- CK-062 REFINE (M:2189-2231; M:2531-2541): doc l.173, l.181 treat a fixed MA break as the rule; source says it is context.
- CK-073 CONTRADICT (M:2862-2886; M:3550-3562): doc l.101 mandates successive contractions T1>T2>T3 for any base with depth above 10%; source says the count is not the point and gives no 10% trigger.
- CK-078 REFINE (M:2967-2980): doc l.101 and l.179 use a WIB in a 4-8 week base as an early entry with micro-stop; the conditional logic is in the source, but the 4-8 week and micro-stop numbers are not.
- CK-079 REFINE (M:2984-3014; M:3171-3190): doc l.101 and l.103 expect large objectives from short structures (WIB asymmetric, shallow-narrow +200%); source says smaller-degree structures have smaller objectives. Shallow-narrow is velocity in the addendum, so the claim is not fully contradicted.
- CK-088 REFINE (M:3422-3433; M:3596-3623; M:6086-6091): doc l.615 cites a leg 1 bought at support inside the base (Pryzby/Wright); this manual gives no leg-1-at-support rule and no universal add ladder.
- CK-092 CONTRADICT (M:3676-3722; M:3697-3701): doc l.595 defines EP_EVENT by next-day opening gap of 5% or more (Pryzby-attributed); the Chhirag source states an EP is not defined by an overnight gap.
- CK-121 REFINE (M:4772-4786; M:6198-6222): doc l.173 and l.181 use a fixed 21-EMA or 10-EMA trail; source derives the trail per stock.
- CK-167 REFINE (M:5778-5811; M:8910-8911): doc l.175 sets size multipliers by Hurst/VIX regime (Cold 0.5x, Neutral 0.75-1.5x, Hot 1.0-2.0x). Source ties aggression to setup quality and trade feedback, not to index level or a regime label.
- CK-182 REFINE (M:6198-6222): doc l.173 and l.181 use fixed 21-EMA and 10-EMA trails; source chooses the average by stock and horizon.
- CK-197 REFINE (M:6627-6696): doc l.751-753 hard-gates standard breakouts OFF in choppy/defensive; source sets priority only.
- CK-228 CONTRADICT (M:8955-8969; M:1921-1923): doc l.103 cites institutional sponsorship as the mechanism for quiet accumulation in shallow bases; the source warns against inferring institutions.
- CK-237 REFINE (A:150-164; A:166-197): doc l.103: gap 'quantifiable via subscription multiples and issue pricing at top of band'. Source treats subscription as demand evidence only and gives no top-of-band rule.
- CK-243 REFINE (A:375-405): doc l.101 and l.759 place Bottom Carving above 40% and use 20-35% for Market-Adjusted VCP; source's conventional extreme is about 50% and its ranges are references, not gates. Doc has no 5-week formation window.
- CK-245 CONTRADICT (A:424-436): doc l.69 lists J-Curve, Flag, Shallow-Narrow, Deep-Wide, Bottom Carving; doc l.103 merges Flag with J-Curve, lists Shallow-Wide and omits Deep-Narrow. Doc is internally inconsistent and differs from source in both lists.
- CK-247 REFINE (A:468-489; A:1230): doc l.103 places J-Curve 'shortly after listing' with +230% in 8 weeks; source gives a 3-7 session window and no performance figure.
- CK-248 REFINE (A:491-511; A:1231): doc l.103 lists IPO Flags without the 5-7 day window.
- CK-249 REFINE (A:515-534): doc l.103 uses Shallow 10-20%, Deep 20-35%, Bottom Carving above 40%. Source's bottom boundary is about 35%, and its boundaries are configurable.
- CK-252 REFINE (A:586-611; A:1233): doc l.103: '3 to 8+ weeks with <20-25% depth'. Source says below about 20% and can persist months; no 3-8 week or 25% figure.
- CK-254 REFINE (A:635-660; A:1234): doc l.103: '20-35% correction over 2 to 9 months' and Cup & Handle / Market-Adjusted VCP mapping; source gives up to about 35% and months, and does not map to Cup & Handle or Market-Adjusted VCP.
- CK-255 CONTRADICT (A:515-527; A:664-683; A:1236): doc l.101 sets >40% as Bottom Carving and disqualifies it from standard breakouts; doc l.103 says 'multi-quarter'; doc l.759 hard-vetoes >40%. Source uses about 35% and a relevance score, not a veto.
- CK-257 REFINE (A:786-806): doc l.101 treats a drastic volume dry-up with red candles and extreme spread tightness as the single non-negotiable trigger; source requires multi-factor evidence.
- CK-258 CONTRADICT (A:808-826): doc l.759 defines Market-Adjusted VCPs by 20-35% depth alone; the source names no such class and forbids judging by depth alone (A:2068).
- CK-259 REFINE (A:828-841; A:950-966): doc l.187 lists Chhirag Deep-Base Cheat as an active entry in choppy markets only; source lists cheats as entry families with conditions, not a regime gate.
- CK-261 REFINE (A:869-887): doc l.187 uses the cheat as a choppy-only entry; the source's conditions differ.
- CK-279 CONTRADICT (A:1441-1466; A:1900-1921): doc l.97-103 and l.759 apply static or hard-veto depth gates (static 28%, veto above 40%); source says do not over-gate.
- CK-284 CONTRADICT (A:1900-1921; A:757): doc l.101: 'Score = f(Mother Stage, Intermediate Base, Child Trigger)'. The source forbids a magic score until research supports it.
- CK-285 CONTRADICT (A:2061-2075): doc l.759 (static 28% and hard-veto above 40%) and l.101 (single-factor volume trigger) hit at least two of these fail conditions.
- CK-286 REFINE (A:2079-2092): doc l.103 and l.759 use named examples (JYOTICNC, QUADFUTURE, AWHCL) as class boundaries and cite institutional sponsorship; the source treats examples as non-proof.

Claim-level (from the doc claim check):
- DC-04 (doc l.101, 179) REFINED: WIB is an asymmetric early entry inside a 4-8 week base nested in a multi-month mother pattern, with a micro-stop; a WIB alone is insufficient for a positional trade.
- DC-06 (doc l.101) CONTRADICTED: Base depth above 10%: systematic volatility reduction with mandatory successive contractions T1>T2>T3.
- DC-07 (doc l.101, 103, 759) CONTRADICTED: Base depth above 40% is Bottom Carving and is disqualified from standard breakouts.
- DC-10 (doc l.101) CONTRADICTED: Drastic volume dry-up on downswings and red candles plus extreme daily tightness is the non-negotiable trigger for every valid base.
- DC-13 (doc l.103) REFINED: Shallow-Wide: 3 to 8+ weeks, below 20-25% depth.
- DC-14 (doc l.103) REFINED; C&H and Market-Adjusted VCP mapping NOT IN SOURCES: Deep-Wide (Cup and Handle / Market-Adjusted VCP): 20-35% correction over 2-9 months; QUADFUTURE 29% over 12 days.
- DC-15 (doc l.103) CONTRADICTED: IPO Bottom Carving is deep corrections above 40% requiring multi-quarter repair.
- DC-16 (doc l.103) REFINED: Five behavioural regimes based on depth-to-duration proportionality.
- DC-17 (doc l.103) CONTRADICTED: Shallow bases allow institutional sponsorship to accumulate quietly.
- DC-18 (doc l.103) REFINED: Value-price gap is quantifiable via IPO subscription multiples and issue pricing at the top of the band.
- DC-21 (doc l.69) CONTRADICTED (omits two source classes): Five-class IPO taxonomy: J-Curve, Flag, Shallow-Narrow, Deep-Wide, Bottom Carving.
- DC-22 (doc l.751, 171) REFINED: When EXPANDING, activate Chhirag Shallow IPOs (regime gate).
- DC-23 (doc l.753, 187) REFINED: When CHOPPY, run Chhirag Deep-Base Cheat entries (cheat-only regime gate).
- DC-24 (doc l.757) CONTRADICTED: Chhirag's Red-vs-Green VDU as a screen.
- DC-27 (doc l.759) CONTRADICTED (class not in sources): Replace static 28% depth rule with Chhirag buckets; Market-Adjusted VCPs 20-35% depth when a tight right-side VDU cheat pocket forms.
- DC-29 (doc l.235) REFINED: Chhirag Mother-Child nesting, right-side VDU cleanliness, and clean trender vs choppy gapper grading.
- DC-32 (doc l.601) REFINED: Cap-tier turnover gates: smallcap >= Rs 5 cr; midcap >= Rs 15 cr; largecap >= Rs 30 cr.
- DC-33 (doc l.601) REFINED: Share size = min(risk / (entry - stop), 0.05 x daily traded volume / estimated days to exit).
- DC-36 (doc l.175, 173, 181) REFINED (out of Chhirag attribution): Regime-based size multipliers (Cold 0.5x to Hot 2.0x) and fixed-MA trails (21 EMA two-close rule; trim 1/3 at +2R; 10 EMA trail). Not labelled Chhirag.

## IPO base taxonomy as the manual and addendum define it

Primary five classes (addendum section 12, A:424-436): J-Curve, IPO Flag, IPO Shallow Base, IPO Deep Base, IPO Bottom Carving.
Geometry five combined classes (addendum section 23 enum, A:687-711): SHALLOW_NARROW, SHALLOW_WIDE, DEEP_NARROW, DEEP_WIDE, BOTTOM_CARVING.

Depth references: SHALLOW about 15-20% (A:519-521; practitioner category, boundary configurable); SHALLOW_NARROW about 10-20%; SHALLOW_WIDE below about 20%; DEEP about 30-35% (A:523-524); DEEP_NARROW up to about 35%; DEEP_WIDE up to about 35%; BOTTOM_CARVING above about 35% (A:526-527).
Duration references: SHALLOW_NARROW about 3 weeks or less; sometimes 7-8 sessions (A:573-577); SHALLOW_WIDE can persist months (A:603-604); DEEP_NARROW about 2-5 weeks (A:627-629); DEEP_WIDE can extend for months (A:651-653); BOTTOM_CARVING prolonged; no duration given.
Timing references: J-Curve about 3-7 sessions after listing (A:481-485), guidance not a window; IPO Flag first 5-7 days after listing with a roughly 5-7-day flag (A:505-509).
Behaviour-family mapping (A:1213-1239): J-Curve = velocity; IPO Flag = velocity; Shallow Narrow = velocity or hybrid; Shallow Wide = magnitude; Deep Wide = magnitude; IPO + EP = event-specific; Bottom Carving = magnitude or structural; Deep Narrow = NOT MAPPED in source.
Conventional reference: formation within about 5 weeks of listing; depth about 20-30%, extreme about 50%; duration traditionally short; reference only, store canonical_reference_match.
Main manual: The main manual has no IPO taxonomy and says a complete canonical IPO base checklist cannot be reconstructed (M:1714-1716).
Status: Source-labelled research framework. Every class is untested. The addendum's validation tags mean no class is a VALIDATED_PRODUCTION_RULE (A:59-95).

## Field-manual extension: worked examples (test fixtures)

Named stock examples in the field manual: 0. Checked by: all-caps tokens (only abbreviations: IPO, VCP, FPP, ATR, SOW, EPS, ADR, MFE, MAE, ISV, FOMO, NIFTY, CAGR, VWAP, P&L) and company-name patterns (Ltd, Limited, Industries, Motors, Bank, Power, Steel and similar): no company or ticker. All 101 figures are text diagrams. The addendum's named examples (JYOTICNC, QUADFUTURE, AWHCL) are not field-manual examples and are not added here.

Symbol, dates, base type, depth, duration, entry, stop and outcome are therefore not applicable to any field-manual example. The fixtures below are numeric worked examples as stated in the FM (or derived where marked).

| ID | FM line | Subject | Stated inputs -> stated output | Note |
|---|---|---|---|---|
| WE-01 | 161-181 | Expectancy break-even table | avg loss = 1R -> break-even win rate 1R 50.0%, 2R 33.3%, 3R 25.0%, 4R 20.0%, 6R 14.3% | numeric fixture; no stock |
| WE-02 | 253-257; image4 | Frequency comparison | Strategy A: +0.40R, 20 trades/yr, 8R gross edge units; Strategy B: +0.20R, 100 trades/yr, 20R gross edge units | numeric fixture; gross units, not net |
| WE-03 | 1049-1051 | Turnover vs share volume | Stock A: 20 lakh shares x Rs 40 = about Rs 8 crore; Stock B: 5 lakh shares x Rs 800 = about Rs 40 crore | numeric fixture; no stock named |
| WE-04 | 3869-3873 | Stop distance vs R multiple | stop 1% -> 10% move for 10R; stop 2% -> 20%; stop 3% -> 30% | numeric fixture |
| WE-05 | 3897-3901; 5561-5563 | De-risk arithmetic | at +4R sell 25% -> realised about +1R | numeric fixture |
| WE-06 | 3473-3477 | Base effect | old quarter EPS Rs 2, current Rs 6 -> YoY +200%; next quarter compares against about Rs 5 | numeric fixture |
| WE-07 | 5229-5231 | Allocation vs stress | 30% allocation x 2% stock stop = about 0.6% nominal risk; 10% allocation with a 20% gap or circuit = about 2.0% stress loss | numeric fixture |
| WE-08 | 5209-5211 | Concentration | 50% allocation x 10% stock decline = about 5% portfolio hit | numeric fixture |
| WE-09 | 5185-5187 | Drawdown arithmetic | 20% loss needs +25% to recover; two consecutive 20% losses leave 64% of capital | numeric fixture |
| WE-10 | 5399; 5153 | Risk progression | about 0.05% training level, about 0.5% later; 80-100 trades mentioned (count unclear) | no fixed trade count in FM |
| WE-11 | 2457-2459; image32 | Built-up supply example | bought at 100, price races to 150 -> holder has large short-term gain | numeric illustration; no stock named |
| WE-12 | 1985-1989; image23 | Action and reaction | strong upward impulse + small, slow, low-volume pullback = healthy; strong impulse + immediate wide-range high-volume selloff = question the move | behavioural; no numbers |
| WE-13 | 2995-3003 | Tightness before first pocket pivot | working examples 5, 7 or 10 days of sufficiently tight action | FM says principle over count |
| WE-14 | 2643-2645 | VCP contraction sequence (stylised) | contraction 1 -25%, contraction 2 -7%, contraction 3 -5% | stylised; FM says the numbers are not the point |
| WE-15 | 1611-1613; 3089-3099 | Pre-emptive IPO / magnitude starter | shakeout and reclaim -> enter about half normal risk; stop about 5-6% below in one magnitude example | one example; no name |
| WE-16 | 4609-4617 | Extension reference | about 12% above the 50 EMA in normal situations; 20 EMA as faster reference | FM says not a sell signal |
| WE-17 | 4553 | Climactic move (extreme examples) | about 50-60% in only 5-10 sessions | extreme example |
| WE-18 | 1021-1031 | Breadth zones (one tool) | ~0.14-0.15 extremely low; below ~0.20 very low; ~0.24-0.35 improving; ~0.40-0.50 favourable; sustained above 1.0 or 1.5 in a mature bull = possibly late | tool-specific; port the logic |
| WE-19 | 1315; 1319-1325 | Gap and range formulas; discovery filters | Gap % = (Open / Prior Close - 1) x 100; Net Change % = (Close / Prior Close - 1) x 100; Daily Range % = (High - Low) / Close x 100; discovery filters about 3%+ gap, about 4-5%+ net move, relative turnover about 300%+ of normal | formula fixture |
| WE-20 | 1875-1877 | Ease of movement | +20% in 10 sessions with small reactions vs +20% in 80 sessions with repeated deep reactions | comparison; no stock |
| WE-21 | 3649-3653 (derived) | Order significance (derived ratios) | Rs 3,000 crore order vs Rs 4,000 crore annual sales = 0.75 (derived); vs Rs 50,000 crore = 0.06 (derived) | derived ratios, not FM numbers |

## Field-manual extension: provenance, image check and doc delta

- FM XII-10 (l.9489-9593) maps 25 source files: ck1.txt, ck2.txt, ck3.txt, ck4.txt, ck5.txt, ck6.txt, ck8.txt, ck9.txt, ck10.txt, ck11.txt, ck12.txt, ck13.txt, ck14.txt, ck15.txt; Chhirag_Kedia_Trading_Advice_Report 2019-2020 (Expanded), 2021, 2022, 2023, 2024, 2025 and 2026_YTD (all _custom_rip.txt); psych.txt, risk.txt, charstaze.txt, akur.txt. ck7.txt is not in the FM's list. The FM claims all 25 are represented; that is the FM's own claim, not verified here.
- FM XII-9 (l.9433-9483) claims an atomic coverage ledger of 423 records: 386 FULLY_COVERED, 12 MERGED_DUPLICATE, 13 EVOLVED_CONFLICT, 11 SOURCE_AMBIGUOUS, 1 PROPRIETARY_WITHHELD. The companion CSV chhirag_atomic_teaching_coverage_ledger.csv is not in the supplied set.
- FM XII-12 (l.9633-9645) names two books: The Making of a Value Investor (author not normalised in the FM) and Fooled by Randomness. Not rules; recorded only.
- Glossary (FM XII-5, l.9043-9087) gives operational definitions for terms used in CK-287 onward; no separate glossary rules added.
- Numeric heuristic registry (FM XII-6, l.9089-9217): its numbers are already in this ledger; the 0.05% / 0.5% / 1%+ labels are carried by the CK-159 refinement and the 20% extreme by CK-160.

- Image check: Docx media: word/media/image1.png to image101.png (101 files), copied to src/img/chhirag/. Pixel-saturation test on a 100x100 downsample of all 101: no colour images; all monochrome text-diagrams, checklists or decision trees. No price charts.
- Image check: Viewed (16): image4 (frequency A/B), image15 (stocks-in-play fields), image23 (action and reaction), image32 (built-up supply, bought at 100 and price 150), image64 (bar-by-bar 7-step), image78 (lifecycle tree), image90 (setup selection tree), image91 (per-candidate sequence), image92 (breakout tree), image93 (good-earnings tree), image94 (should-I-sell tree), image95 (is-this-a-bottom tree), image97 (12-step loop), image98 (pre-trade checklist), image99 (post-trade checklist), image100 (daily SA template).
- Image check: Base depth, duration and volume pattern: none appears in any image. The only numbers from images are the arithmetic in WE-02 and WE-11.
- Image check: Not viewed individually (85): text diagrams, colour-tested only. Every text claim they illustrate is cited to FM text lines in the rules.

Ledger corrections found while checking figures (refinements, no rule deleted):
- CK-226 label '25 items' is not supported; FM Appendix A lists 20 (image98). See the refinement on CK-226.
- CK-223 omitted the 'lower quality' branch of the good-earnings tree (image93).

Doc delta summary for the field-manual rules: NEW for most; REFINE for CK-291, CK-294, CK-312; CONFIRM for CK-303, CK-315. Doc line numbers are the architecture doc's printed lines (l.21, l.51, l.99, l.101, l.103, l.143, l.167, l.169, l.179, l.193, l.211, l.215, l.239, l.245, l.297, l.333, l.417, l.469, l.621, l.727).

## Field-manual extension: counts

Field-manual extension: CK-287 to CK-315 added (29 rules). Refinement notes on 20 existing rules (no rule deleted, none renumbered). Named stock examples in the FM: 0.

- Rules total: 315 (before: 286).
- By type: {'sizing': 24, 'psychology-process': 51, 'time': 11, 'context': 78, 'market': 29, 'entry': 46, 'exit': 33, 'setup': 13, 'stop': 10, 'ipo_class': 20}
- By codability: {'EOD-codable': 194, 'discretionary': 110, 'needs-intraday': 11}
- By doc delta: {'NEW': 265, 'REFINE': 29, 'CONTRADICT': 10, 'CONFIRM': 11}
- Rules with a field-manual refinement note: 20.
- Rules with unspecified numbers (flagged): 8.

