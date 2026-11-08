# The Trader's Handbook: rule ledger for SatMaps

Answer: 122 ledger rows from all 12 chapters (Ch12 is image-only, so its charts are unread). Primary SatMaps status: 32 EXISTING, 51 VARIANT, 28 NEW, 3 DEFERRED (intraday), 4 Unverified, 3 process-only, 1 GAP. Top 10 in section 5.

## 1. The book

The Trader's Handbook: Winning Habits and Routines of Successful Traders. Authors Richard Moglen, Nick Schmidt, Ross Haber and Ameet Rai; foreword by Dr. Eric Wish. Published by Harriman House, 2025 (Certain: copyright page). TraderLion practitioners teaching long-focused US growth-stock trading with price-volume charts, relative strength and CANSLIM-style screening, using their Deepvue software. Covers trader stages, edges, setups, entry tactics, risk, sell rules, market cycles, screens, post-analysis and study design. Many rules give no numeric threshold.

## 2. Marker and status key

- Markers: every item is stated in the book (Certain) unless tagged Likely (my inference) or Unverified (claim or number I could not check).
- Location: chapter number and section heading. The EPUB has no page map, so no page numbers are given. Scratch chapter files: Ch1=c07, Ch2=c08, Ch3=c09, Ch4=c10, Ch5=c11, Ch6=c12, Ch7=c14, Ch8=c15, Ch9=c16, Ch10=c17, Ch11=c18, Ch12=c19 (under the scratchpad `books\traders_handbook\chapters\`).
- Quotes: none. The copyright cap allows one short quote per response, so every item is paraphrased.
- SatMaps status: EXISTING = code found by grep (file named), VARIANT = similar code with different rule or threshold, NEW = no matching code found, DEFERRED = needs minute bars the EOD pipeline does not use. Status comes from grep and file reads only. No backtest was run.
- Data columns use NSE bhavcopy fields: OHLCV, AVG_PRICE, DELIV_QTY, NO_OF_TRADES, plus minute bars where needed.

## 3. Named traders and their rules

The text has no per-chapter bylines. Attribution is inline only (Certain for every row except the Likely note on Ross Haber's first-person chapters).

| Name (as written) | Role in book | Rule or contribution | Location |
|---|---|---|---|
| Ross Haber | Author; prior portfolio manager at William O'Neil + Co (foreword) | Consolidation pivot breakout, which he developed when running hedge fund capital (R38). "Up on volume" intraday scan, his go-to (R93). Likely: the first-person PM narrator in Ch1 and Ch11 is also Ross Haber | Ch5, Ch9, Ch1, Ch11 |
| Andre Neidich | Named as Ross's first hedge fund client | Origin credit for the Launch Pad setup (R31) | Ch4 |
| Richard Moglen | Author; TraderLion; uses Deepvue | Primary chart template: three moving averages, a volume average and relative measured volatility. Book says the 21 EMA reacts fastest and the 200 SMA slowest (R21a) | Ch3 |
| Nick Schmidt | Author | No individually attributed rule in the text | Preface sign-off; closing letter |
| Ameet Rai | Author | No individually attributed rule in the text | Preface sign-off; closing letter |
| Mark Minervini | Cited (2x US Investing Champion) | "Progressive exposure" sizing idea (R62). Trend template screen (folded into R89). Expectancy-metric inspiration (R103-R104) | Ch6, Ch9, Ch10 |
| Oliver Kell | Cited (US Investing Championship record holder) | Volume principle: big volume signals big accumulation (R13) | Ch3 |
| Larry Williams | Cited | Oops reversal (R40) | Ch5 |
| Dr. Eric Wish | Foreword author | Batting-average and risk-reward framework inspiration (R103-R104). His own track-record claims are Unverified | Foreword, Ch10 |
| Mike Webster, Charles Harris | Cited as co-builders of the 1998-2000 model book | Model-book method (R115) | Ch1, Ch11 |
| Stan Weinstein | Cited | Stage analysis, basis of the stage-analysis screen (R89 context) and of the opportunity zones | Ch3, Ch9 |
| Eve Boboch, Kurt Daill, Kathy Donnelly, Eric Krull | Lifecycle Trade team (cited) | "Institutional due diligence phase" after an IPO, basis of the Growth Transition zone (R21) | Ch3 |
| David Ryan | Quote only | None (learn-from-mistakes principle) | Ch10 |
| William O'Neil | Cited | CANSLIM criteria (R19), base breakouts (R33) | Ch3, Ch4, Ch7 |
| Others cited (Darvas, Livermore, Tudor Jones, Druckenmiller, Soros, Buffett, Simons, Sun Tzu, Einstein) | Quotes or examples | No rules attributed | Various |

## 4. Rule ledger

Columns: # | item | location | quote | testable spec | data | India note | SatMaps status. The quote column is "none" throughout (copyright cap).

### 4a. Foundations, stages, price and volume (Ch1-Ch3)

| # | item | location | quote | testable spec | data | India note | SatMaps status |
|---|---|---|---|---|---|---|---|
| R01 | Five principles: simplicity, one style, plan for failure, tight risk, think in cycles | Ch1 "Five key principles" | none | Framework, not testable | n/a | n/a | n/a (design principle) |
| R02 | Trader stages 1-4 read from equity-curve shape (higher lows mark progress) | Ch2 "The stages of trading" | none | Diagnostic on own fills: curve slope, drawdown depth, count of higher lows | Trade log | n/a | NEW (no curve-stage classifier; edge_stats is per regime, not per curve) |
| R03 | Rules must be written so a peer can follow them; rules in the head do not count | Ch10 "Building your rule set" | none | Process | n/a | n/a | n/a (process) |
| R04 | Closing range (DCR) = (Close - Low) / (High - Low) x 100. Over 50% = buyers in control. Worked example: H 100, L 90, C 98 gives 80% | Ch3 "Reading a single price bar" | none | DCR_t on EOD bar; set NA when High = Low | bhav OHLC | Circuit-locked days have High = Low (Likely). Exclude them | EXISTING: footprint.py (HDU_DCR), archetypes.py DCR veto 0.35 and EOD confirm 0.70 |
| R05 | Volume vs average: 20-day SMA for swing, 50-day for position. Above or below by 25% = abnormal | Ch3 "Volume analysis" | none | rvol_t = Vol_t / SMA20(Vol). Flag at >=1.25 or <=0.75 | bhav TOTTRDQTY | Use EQ series only | EXISTING: archetypes.py RVOL gates (3.0 confirm, 0.85 flag). 1.25 threshold is VARIANT |
| R06 | Intraday volume run rate: current volume vs time-of-day average | Ch3; Ch9 "Volume run rate" | none | Needs time-of-day volume profile | minute bars | 09:15-15:30 session (375 min) | DEFERRED (archetypes.py line 25 defers intraday filters) |
| R07 | Volume dry-up in tight areas precedes expansion; volume falls through a base | Ch3 "Tight areas on low volume" | none | Count of sessions with rvol <=0.75 in last 10 while range < 0.5 ADR | bhav | none | EXISTING: build_setups.py pullback VDU (features.pullback_vdu); SQUEEZE rvol <=1.25 |
| R08 | Price tightness: inside days and narrow ranges, a "coiled spring" | Ch3 "Price tightness" | none | Daily range / ADR20 < 0.5 for 3+ sessions | bhav | none | EXISTING: build_leaders.py vcp (tight closes); build_setups SQUEEZE (ranges < 80%) |
| R09 | Swing high or low = turning point not overtaken for at least three bars. Uptrend = higher highs and higher lows | Ch3 "Using market structure" | none | Likely reading: pivot high at t if H_t > max(H_t+1..H_t+3). Confirmed only after t+3 close | bhav OHLC | none | VARIANT: build_leaders.py vcp uses swing highs (line 74). 3-bar rule not verified |
| R10 | Trend by moving average: close above a rising MA. Pick MA by horizon: 5 SMA day, 10 SMA or 21 EMA swing, 50 or 200 SMA position | Ch3 "Using moving averages" | none | Close > MA and MA slope over 5 bars > 0 | bhav | none | EXISTING: archetypes.py (EMA10, EMA21, SMA50); trend template in build_leaders.py |
| R11 | Pick the MA the stock has respected before (per-stock "character") | Ch3 "Using moving averages"; "Learning the character" | none | For each MA: share of pullbacks in last 250 sessions that closed back above it. Use the highest | bhav | none | NEW |
| R12 | Multi-timeframe confluence: a weekly or monthly level aligned with the daily breakout strengthens it | Ch3 "Using multiple time frame analysis" | none | Weekly pivot within +/-1 ADR of the daily breakout level | bhav resampled weekly | none | NEW |
| R13 | Winning characteristics: volume step-up, huge volume spikes, tight low-volume areas, MA respect, prior powerful moves, gap-ups, relative strength | Ch3 "Winning characteristics" | none | Feature list for a scorecard; each item maps to R05, R08, R26, R29 | bhav, delivery | none | VARIANT: presence engine (delivery z, ticket z) covers some items. Volume step-up is NEW |
| R14 | Average-volume step-up as liquidity arrives (institutions) | Ch3; Ch4 "The high volume edge" | none | SMA50(Vol)_t / SMA50(Vol)_t-60 >= threshold. Book gives no number; tune it | bhav | none | NEW |
| R15 | ADR% of at least 3-5% for growth and momentum trading. ADR = mean daily range as % | Ch3 "Float, character, ADR" | none | ADR20 = mean((H-L)/C) x 100. Gate >= 3 | bhav | NSE circuit bands cap some daily ranges (which bands apply: Unverified) | EXISTING: build_leaders.py ADR (adrDefinition). Gate value VARIANT |
| R16 | Clean trenders vs choppy traders: choppy names gap up and down often and fail breakouts | Ch3 "Clean trenders versus choppy traders" | none | Gap-down count over 120 sessions (open < prior low). Prefer low counts | bhav | none | NEW |
| R17 | Float and lifecycle: low float is volatile; recent IPOs are volatile before lock-up; mature after lock-up and secondary offers | Ch3 "Learning the character" | none | Flag listing age and lock-up expiry | Listing date, lock-up schedule (not in bhav) | SEBI lock-in periods (Unverified) | EXISTING partial: build_ipo.py (age buckets) |
| R18 | Institutions do about 90% of volume (book cites Morgan Stanley) | Ch3 "What drives stock market moves" | none | Claim only; no spec | n/a | n/a | Unverified: cited figure, not tested, used in no spec |
| R19 | CANSLIM seven criteria: quarterly EPS >= 25% for last two quarters; annual EPS >= 25% over 3-5 years; new product or high; supply and demand; leader; sponsorship; market direction | Ch3 "Winning characteristics" and CANSLIM section | none | Quarterly YoY EPS >= 25% for last 2 quarters; 52-week high within 5% | Quarterly results; shareholding (not in bhav) | Results and shareholding via NSE filings or earningspulse.ai (Unverified which is live) | VARIANT: EP and leaders engines. Thresholds not checked |
| R20 | Revenue growth matters as much as EPS in current markets | Ch3 "How we've adapted CANSLIM" | none | Revenue YoY >= 25% as an alternative to EPS | Results | As R19 | VARIANT |
| R21 | Opportunity zones: IPO Boom (short, lock-up volatility), Growth Transition (about 6-12 months after IPO, first profits, often at the 200 SMA), New Momentum (new Stage 2 base after decline) | Ch3 "Opportunity zones" | none | Zone 2: age 6-12 months and close > SMA200. Zone 1 cut-off not given. Zone 3 spec is mine: base then close > rising SMA50 | Listing date, bhav | none | VARIANT: build_ipo.py buckets are 1, 2-3, 4-8 months. Zone 2 window differs |
| R21a | Richard Moglen's chart template: three moving averages (21 EMA fastest, 200 SMA slowest), a volume moving average to judge supply, and relative measured volatility to flag tight contractions | Ch3 "Reading price action" | none | Chart layout, not a trade rule; the MA set feeds R10 and R11 | bhav | none | VARIANT: chart indicators in ui/ (not checked) |

### 4b. Edges and setups (Ch4)

| # | item | location | quote | testable spec | data | India note | SatMaps status |
|---|---|---|---|---|---|---|---|
| R22 | S.N.I.P.E. pipeline: search, narrow, identify, plan, execute | Ch4 "S.N.I.P.E." | none | Process | n/a | n/a | EXISTING (process): shortlist, focus and plan stages in build_setups.py |
| R23 | High-volume edges: HVE (highest volume ever), HVIPO (highest since IPO week), HV1 (highest in a year) | Ch4 "The high volume edges" | none | HV1 flag: Vol_t > max(Vol over prior 250 sessions). HVIPO: max since listing week | bhav | none | VARIANT: HVC_RECLAIM uses 2.5x normal volume (vendor/usic_setups.py hvc_reclaim, vol_mult=2.5). No 250-session max found |
| R24 | HV1 screen: volume above 250-day max, close range > 40%, up on the day, dollar volume above a floor (book: 3 million, currency not stated) | Ch4 "The high volume edges" | none | HV1 and DCR > 0.40 and ret > 0 and turnover >= floor | bhav TOTTRDVAL | Convert floor to Rs. Floor value not set by the book (Unverified) | VARIANT |
| R25 | Avoid biotech gap-ups on trial news; prefer a game-changing catalyst | Ch4 "The high volume edges" | none | Sector tag filter | Sector map | Sector source: Unverified | VARIANT (theme tags exist; biotech filter not checked) |
| R26 | Relative strength line = stock/index ratio. Uptrend = outperformance. RS new high before price is a leader sign | Ch4 "The Relative Strength edge"; Ch11 | none | RS = P_stock / P_index. Flag RS new high in last N sessions while price is below its high | bhav + Nifty EOD | none | EXISTING: build_leaders.py rsBefore (RS new high and price not at new high, line 143); rsChg20 |
| R27 | RS day: stock beats the index on 60%+ of days during an index correction | Ch4 "The Relative Strength edge" | none | Share of correction-window days with stock return > index return. Threshold 60% | bhav + Nifty EOD | Define correction window (book uses visual judgment) | NEW |
| R28 | Holds its 21 EMA while the index undercuts it | Ch4 "The Relative Strength edge" | none | On index-undercut days, share of days stock closes above EMA21 | bhav + Nifty EOD | none | NEW |
| R29 | N-factor catalyst: EPS or revenue surprise with raised guidance; industry rule change; new technology; reinvention. Growth >= 25% and ideally triple-digit or accelerating | Ch4 "The n-factor edge" | none | Catalyst flag = EPS surprise + guidance raise + gap >= max(2.5%, 1 ADR) on volume | Results, bhav | Results source: Unverified | VARIANT: EP engine (EP_EVENT, EP_DELAYED); archetypes gap gate max(2.5%, 1 ADR). Guidance field not checked |
| R30 | Potential leadership groups: group strength lifts members; trade with market, group and stock aligned | Ch4 "Group/theme/market strength"; Ch9 | none | Group index: equal-weight theme; rank by 3-month RS; gate members on group rank | Theme map, bhav | NSE sector indices (availability Unverified) | EXISTING: theme_tells.py, build_theme_matrix.py (theme follow-through) |
| R31 | Launch pad: 10 SMA, 21 EMA, 50 SMA, 65 EMA and 200 SMA converge in a consolidation after a bear move. Whole groups set up together | Ch4 "The launch-pad setup" | none | Spread = (max - min of the 5 MAs) / close <= X% for N days (X not in book; tune). Group count of launch pads | bhav | none | NEW (no "launch pad" in code) |
| R32 | Gapper: gap up on heavy volume with a catalyst. Take the first 1-2 gappers of a move; later gaps are often sold into | Ch4 "The gapper setup" | none | Gap >= 2.5% or 1 ADR. Volume "large" (no number). Rank gap number since base | bhav + results | none | VARIANT: archetypes EP gate. First-1-2-gap filter NEW |
| R33 | Base breakout: at least 5 weeks in an uptrend, tighter left to right, breakout through resistance on rising volume. Focus on first 1-2 bases | Ch4 "Base breakout setup" | none | Base length >= 25 sessions; breakout close > pivot with rvol above threshold (no number in book) | bhav | none | EXISTING: build_setups FLAT_BASE_CHEAT, BASE_ON_BASE; build_leaders VCP pivot. First-base filter NEW |
| R34 | Breakout failures are more common now; enter as the stock approaches the pivot, not after a breach | Ch4 "The base breakout setup" | none | Entry at pivot minus X% (approach). Compare fill quality with breach entry | bhav | none | VARIANT (book claim Unverified; pivot logic exists) |
| R35 | Specialize: master one to three setups before adding more | Ch4 "Specialization"; Ch10 | none | Count of active setup types | n/a | n/a | VARIANT. build_setups.py lists 18 setup types, a direct conflict with the book's 1-3 advice (Likely: design tension, not a bug) |

### 4c. Entry tactics and execution (Ch5)

| # | item | location | quote | testable spec | data | India note | SatMaps status |
|---|---|---|---|---|---|---|---|
| R36 | Entry tactic = pivot (trigger) + risk level (stop) | Ch5 "Key components" | none | Plan must carry trigger and stop | n/a | n/a | EXISTING: plans in build_setups.py |
| R37 | Key support reclaim: undercut a base low or 50 MA, then close back above. Fails if level is lost. Stop < 5%, ideally < 3% | Ch5 "Key support level reclaim" | none | Low < level and close > level within k bars. Stop = higher low. Reject stop > 5% | bhav | none | VARIANT: MA_RECLAIM (10/20 EMA reclaim) and UNDERCUT_RALLY (swing low) |
| R38 | Consolidation pivot breakout (Ross Haber): buy resistance shelves and swing highs up the right side of a base before the breakout. Stop at nearest higher low or key MA. Stop < 5%, ideally < 3% | Ch5 "Consolidation pivot breakout" | none | Pivot = highest swing high in the contraction; trigger = buy-stop above pivot; stop = nearest higher low; stop% = (entry - stop) / entry | bhav | none | VARIANT: build_leaders.py vcp.pivot; build_setups.py one trigger per stock |
| R39 | Key MA pullback: gradual pullback on below-average volume to a 10, 21 or 50 MA that was respected. Stop just under the MA. Risk can be 1-2% | Ch5 "Key moving average pullback" | none | Pullback day count; rvol < 1; low within X% of MA; close back above. Stop below MA | bhav | none | EXISTING: MA_PULLBACK (10/20 line); archetypes.py UR_PULLBACK (2+ sessions touching EMA21/SMA50 with VDU) |
| R40 | Oops reversal (Larry Williams): gap below prior low, then reclaim it. Pivot = prior low. Stop = day low | Ch5 "Oops reversal" | none | EOD: open < L_t-1 and close > L_t-1. Buy-stop at L_t-1 next session. Stop = day low | bhav | Gap below prior low can hit lower circuit (Likely: no fill) | NEW |
| R41 | Key support pullback: same idea as R39 but to a prior consolidation or base pivot, on lower volume | Ch5 "Key support level pullback" | none | Pivot touched; close > pivot; stop below forming higher low | bhav | none | VARIANT: MA_RECLAIM, FLAT_BASE_CHEAT |
| R42 | Post-breakout adds: 10 SMA retest; 1-3 week rest while 21 EMA catches up; first touch of 50 SMA or 10-week after a base breakout is best; second and third touches are lower quality | Ch5 "After the breakout" | none | Count touches of SMA50 since breakout. Signal = first touch with close back above | bhav | none | VARIANT: MA_PULLBACK. Touch-count rule NEW |
| R43 | Gapper day-1 opening range breakout (3, 5 or 15 min) | Ch5 "Opening range breakout" | none | Buy above first N-minute high | Minute bars | 3-min and 5-min ORB need minute data | DEFERRED. build_setups.py EP_EVENT alert text uses 15-min opening-range high (line 709) |
| R44 | Intraday base on gap day 1: buy breakout of the intraday base; stop at recent higher low | Ch5 "The intraday base entry tactic" | none | Minute-bar base detection; trigger above base high | Minute bars | Same session window | DEFERRED (minute data) |
| R45 | High-volume close (HVC) pivot on day 2: continuation through close of gap day. Judge by volume and close range. Stop < 3% (breakout day low or intraday higher low) | Ch5 "High volume close (hvc) pivot" | none | Day-2 buy-stop at day-1 close, filled next session. Stop = day-2 low. Reject stop% > 3 | bhav | none | VARIANT: D2_CONTINUATION (build_setups); EP_EVENT no-next-open rule |
| R46 | Never buy a gap-day open; buy only above the opening-range high once it holds | Ch5 gapper section; Ch9 | none | Entry rule | n/a | n/a | EXISTING: build_setups.py line 709 (event day: buy only above opening-range high) |
| R47 | Entry proximity: buy within 1.5% of pivot. Entry 3% above pivot is a late entry | Ch10 "Entry Buy 1"; Ch10 "Position management" | none | fill_dist = (fill - pivot) / pivot. Flag > 1.5% as late | Fills and trade log | none | VARIANT: late-entry flag not verified in code |
| R48 | Set alerts at the pivot and slightly below it; confirm volume during the approach | Ch7 "Trade execution" | none | Alert levels = pivot and pivot minus X% | Alerts | none | EXISTING (notification channel: notify.py). Early-alert level not verified |
| R49 | Tight and logical stop: swing or position 1-4% is tight; up to 6% for volatile names. Stop at a technical level, not an arbitrary %. Entry can wait until a tight stop exists | Ch6 "The initial stop loss" | none | Stop% <= 4 (6 if ADR high). Stop at MA, range low or day low | bhav | none | VARIANT: build_setups stop placement; advisor_gemini.py stopAdr <= 1.5 prompt |
| R50 | Rule of three: tight stop% = average 6-month gain% / 3. Examples: day 3% gives under 1%, swing 10% gives under 3%, investor 30% gives under 10% | Ch6 "Setting and managing stop losses" | none | Cap stop% = mean winner gain (6 months) / 3. Arithmetic checked: 3/3=1, 10/3=3.3, 30/3=10 | Closed-trade history | Circular: the cap depends on the system's own gains (Likely) | NEW |
| R51 | Stop a few cents under the key level. Set a close-based stop and an intraday stop in advance (example: 4% close, 7% intraday) | Ch6 "Common stop loss questions" | none | Two stops, both fixed at entry. Intraday leg needs minute data | bhav; minute bars for intraday leg | Intraday stop needs minute data | VARIANT (close leg). Intraday leg DEFERRED |
| R52 | Gap through the stop: beginners honor the original stop. Advanced traders judge gap severity | Ch6 "What if a stock gaps down below my stop loss?" | none | Exit at next open if open < stop (fill = open) | bhav | Lower circuit can block the exit (Likely) | Unverified: check gap-through fill model |
| R53 | After a stop-out: stay watching if the setup is still valid. A shakeout can improve the setup. A distribution bar means wait for repair | Ch6 "Should I avoid the stock after I have been stopped out?" | none | Re-arm if pivot not invalidated and no distribution bar | bhav | none | NEW (re-arm rule not found) |
| R54 | Move stop to breakeven once profit = 2-3 times the initial stop in a strong market. Move faster in a weak market (a few % profit) | Ch6 "Adjusting stop losses to breakeven" | none | Close >= entry + k x R, k = 2-3 (strong) or lower (weak). Stop = entry | bhav | none | VARIANT: archetypes.py T1 at +1R then breakeven (CHOPPY); +2R (EXPANDING) |
| R55 | Trail under the 21 EMA (swing) or 50 SMA (position). Exit after two closes below | Ch6 "Trailing your stop loss"; Ch7 | none | Exit at the second consecutive close below EMA21 (SMA50 for position) | bhav | none | EXISTING partial: archetypes.py trails EMA21 and EMA10 on closes. Two-close rule Unverified |
| R56 | Trail under each new swing low after it forms | Ch6 "Trailing your stop loss" | none | Stop = swing low minus a few ticks, after a higher low confirms | bhav | none | VARIANT |
| R57 | Stage 3 trail switch: accelerating move = shorter MA or 2-day low; breakdown with failed breakouts = low of week or 21 EMA | Ch6 "Trailing your stop loss" | none | State-switch trail rule | bhav | none | NEW |

### 4d. Risk and position sizing (Ch6)

| # | item | location | quote | testable spec | data | India note | SatMaps status |
|---|---|---|---|---|---|---|---|
| R58 | Total open risk = sum of (position $ x stop %). Three levers: count, size, stop. Worked example: 40k x (5+15+3+8+10)% = 16,400 = 16.4% of 100k | Ch6 "Calculating total open risk" | none | Heat% = sum(size_i x stop%_i) / equity. Second route: 16,400 / 100,000 = 16.4% | Position book | Cash segment: no margin unless Unverified product | EXISTING: risk_limits.py (open_risk_pct), risk_profile.py (heat_pct) |
| R59 | Risk allowance moves with the market: index trend, breadth, leadership and last 10 trades | Ch6 "Managing this risk" | none | Allowance = f(regime, breadth, last-10 P&L) | Regime, trade log | none | VARIANT: regime states FLUSH, STRIKE, RECOVERY, NORMAL (regime.py line 57). Last-10 feedback NEW |
| R60 | Lower risk: cut lowest-grade names first (grade A-D by last month and outlook); sell half of an extended winner; cut starting size | Ch6 "Lowering risk" | none | Grade rule; trim rule | Trade log | none | NEW (grading is subjective) |
| R61 | Raise risk only after positive feedback: new positions working, watchlist names moving up | Ch6 "Increasing risk" | none | Scale-up gate on recent winners | Trade log | none | VARIANT |
| R62 | Progressive exposure (Minervini): trade largest when trading best, smallest when worst | Ch6 "Increasing risk" | none | Size multiplier = f(recent expectancy) | Trade log | none | VARIANT: regime brake. Expectancy-driven brake NEW |
| R63 | Starting size by market: 5k, 10k, 15k on 100k (5%, 10%, 15%) for weak, normal, strong | Ch6 "Decreasing position sizes" | none | size_pct by regime state | Regime | none | VARIANT: SatMaps sizes by risk per share (ACCT.size, build_setups.py line 694) |
| R64 | Max position % = allowed risk % / stop %. Book example: 3% / 4.1% = 73%, then capped at 20% for Stage 2. Second route: 3 / 0.041 = 73.2% | Ch6 "Determining the position size" | none | max_pos = risk_budget / stop%; cap 20% | bhav | none | EXISTING: ACCT.size(risk_per_share) in build_setups.py. Cap value Unverified |
| R65 | Base position 10%. Stage 1 stays at 10%. Stage 2 up to 20%. About 8-10 names fully invested | Ch6 "Position sizing" | none | base = 10%; cap = 20%; n = 8-10 | Portfolio | none | VARIANT |
| R66 | Scale in: 20% then 10% then 20% as the stock triggers new pivots | Ch6 "Position sizing" | none | Tranche schedule | Fills | none | VARIANT |
| R67 | Pilot trades: small size to test when choppy. Example: three pilot trades total 1.1% of 100k | Ch6 "Calculating total open risk" | none | Weak-state risk cap | Trade log | none | VARIANT |
| R68 | Conviction tweak: raise base 10% by 5 points for a B+ setup with edges (example 15%) | Ch6 "Determining the position size" | none | size = base +/- step by grade | Grade | none | NEW (grade input is subjective) |
| R69 | Set the initial stop before entry. If no tight, logical stop exists, do not enter | Ch6 "The initial stop loss" | none | Entry gate: stop% <= max and stop at technical level | Plan | none | EXISTING: plans require a stop (build_setups.py) |

### 4e. Sell rules and position management (Ch7)

| # | item | location | quote | testable spec | data | India note | SatMaps status |
|---|---|---|---|---|---|---|---|
| R70 | Stage 1-2 partial: at +5% sell half and move the rest's stop to breakeven. Then trail | Ch7 "Sell rules for Stage 1 and 2 traders" | none | At close >= entry x 1.05: sell 50%; stop = entry | bhav | none | VARIANT: rule of thirds at +1R or +2R (archetypes.py) |
| R71 | Thirds progression: 1/3 at 5%; 1/3 at the average gain of the last 20 trades; 1/3 on MA weakness | Ch7 "Guidelines" progressions | none | Rolling mean gain of last 20 closed trades | Trade log | none | NEW |
| R72 | Sell into strength at R multiples (R = initial stop distance). Example: 9% gain on 3% stop = 3R | Ch7 "Selling into strength at your average gain and R multiples" | none | R = entry - stop; sell at set R levels. Arithmetic: 9 / 3 = 3 | bhav | none | EXISTING: archetypes.py R-based thirds |
| R73 | Base extension: stock often pauses 20-25% above its base top. Trim there | Ch7 "Selling into strength at base extensions" | none | close >= base_top x 1.20 to 1.25: trim | bhav | none | NEW |
| R74 | Extension from MA: sell when stretched to the stock's own historical extent. Book's proprietary Relative Measured Extension indicator is not defined in text | Ch7 "Selling into strength using moving averages" | none | stretch = (C - EMA21) / ADR. Trim at stock's own 90th percentile (Likely: percentile choice is mine) | bhav | none | EXISTING: archetypes.py CHOPPY_T2 at 2.0 ADR above EMA21 or stock's own stretch percentile (rs_quality.json) |
| R75 | Key reversal cluster: extended at high; gap-up filled and reversed; closes below trend line of highs; volume highest since breakout; widest range since breakout; closes below prior low in low of range | Ch7 "Selling into strength on key reversals" | none | Count of six conditions >= K, then trim. K not given in book | bhav | none | NEW |
| R76 | Stage 3: let true leaders run. Secondary "performance enhancers" sell faster into strength | Ch7 "Stage 3 position management" | none | Leader vs secondary tag | Theme map | none | VARIANT |
| R77 | Track the average winner over last 20-30 trades. Rising = hold longer. Falling = shorten holds | Ch7 "Sell rules for Stage 3 traders" | none | Slope of average winner in R | Trade log | none | VARIANT: edge_stats.py avg win R exists |
| R78 | Earnings are a binary event. Sell a portion before results (example 25%). Accept a large gap either way | Ch10 "Sell 1" | none | Pre-event trim when results date within N sessions | Results calendar | Results dates via NSE board-meeting intimations (Unverified feed) | NEW (pre-event trim). Post-event EP engine EXISTING |
| R79 | No emotional exits before a rule fires. Book grades one early panic exit 2/10 | Ch10 "Sell 3" | none | Exit allowed only on rule trigger; log deviations | Trade log | none | NEW (process) |

### 4f. Market cycles and exposure (Ch8)

| # | item | location | quote | testable spec | data | India note | SatMaps status |
|---|---|---|---|---|---|---|---|
| R80 | Cycle ON: close above the 21 EMA of the index (book uses QQQ) | Ch8 "Creating a swing trading market cycle system" | none | Nifty close > EMA21 = ON | Index EOD | Nifty 50 EOD source: Unverified | VARIANT: regime.py (state logic at lines 150-152, day-count based). Exact ON test not compared |
| R81 | Cycle OFF: two closes below the 21 EMA, with the second close below the prior day's low | Ch8 same section | none | Two-bar condition on index | Index EOD | none | VARIANT (regime exit not compared; Unverified) |
| R82 | At cycle start the first 1-3 days are best. Stage 1-2 start at half size, then full size after positive feedback | Ch8 "The cycle begins" | none | size = 50% for first days, then scale | Regime | none | VARIANT: RECOVERY brake 0.5 appears as a test input (test_ege_w0_profiles.py line 121). Policy value Unverified |
| R83 | Stress test: a negative day in days 4-6 of a new cycle. Hold = higher low on equity | Ch8 "Stress tests" | none | Flag down day at index day 4-6 after ON; pass if index reclaims prior low within k days | Index EOD | none | VARIANT: build_monitor.py FOLLOW-THROUGH uses day 4+ of rally attempt (line 10) |
| R84 | Later in a cycle: stricter entries; a laggard breaking out months in is more prone to failure | Ch8 "Trading later in the cycle" | none | Age-of-cycle entry multiplier | Regime, setup | none | NEW |
| R85 | Downcycle: sit in cash or select RS shorts. Watch for index base (rounded bottom or capitulation recovery) and watchlist decoupling | Ch8 "Trading the market cycle" | none | Decoupling = gauge stocks make higher lows while index makes new lows | Index and gauge EOD | none | VARIANT: theme_tells.py and build_monitor.py breadth. Decoupling metric NEW |
| R86 | Market gauges: key institutional leaders above their MA point to healthy conditions. Holding round numbers counts | Ch8 "How do market gauges help" | none | Gauge score = count of gauges above MA | bhav | Gauge set for NSE not given (Unverified) | VARIANT: breadth in build_monitor.py. Gauge set NEW |

### 4g. Stock selection, screens, routines (Ch9)

| # | item | location | quote | testable spec | data | India note | SatMaps status |
|---|---|---|---|---|---|---|---|
| R87 | TIGERS filter: Theme, Innovation, Growth, Edges, Relative strength, Setup | Ch9 "The theory of stock selection" | none | Six-condition checklist. Innovation is qualitative | Mixed | none | VARIANT: Innovation not codable. Other five partly in leaders and EP engines |
| R88 | Growth: quarterly EPS or sales >= 25% YoY; triple digits preferred; accelerating (for example 25 to 40 to 80) | Ch9 "Growth" | none | YoY_q >= 25 for last two quarters; sequence rising (optional) | Quarterly results | earningspulse.ai per user memory (Unverified in code) | VARIANT: EP data exists. Thresholds not checked |
| R89 | Three-month RS rating: top of leaderboard. Stage analysis leaders screen: early Stage 2 in leading groups. Minervini trend template (8 checks) | Ch9 "Relative strength"; "Stage analysis leaders' screen"; "Minervini trend template screen" | none | RS rank 3M in top X% of universe. Stage 2 = close above rising long MA (Likely: 30-week MA is my reading) | bhav | none | EXISTING: trend template (TT8) in build_leaders.py. VARIANT: rsChg20 is nearest to 3M RS rank. 3M rank NEW |
| R90 | Screen design loop: purpose; model stock; fundamental and technical criteria; prototype; analyze; update | Ch9 "Structuring a screen" | none | Loop, not a rule | n/a | n/a | EXISTING (process) |
| R91 | Screen counts as breadth: a trend screen returned about 200 names normally and about 77 in a weak week | Ch9 "Objective 2" | none | Daily count of passers; rolling z-score vs 60 sessions | bhav | none | VARIANT: build_monitor.py breadth (a20, a50, a200 percentages, nhnl10) |
| R92 | Universe of about 400-500 names; weekly focus list at most about 15; daily focus 1-5 (ideally 1-3) | Ch9 "Building your stock universe"; Ch7 "Trade execution" | none | Universe size; focus caps | Watchlists | none | EXISTING partial: FCAP focus cap (build_setups.py line 531). Numbers Unverified |
| R93 | "Up on volume" scan (Ross Haber's go-to): names acting well on volume | Ch9 "Intraday screens" | none | EOD proxy: rvol >= threshold and ret > 0 and high DCR | bhav | none | VARIANT (EOD proxy; intraday version DEFERRED) |
| R94 | Gap-up screen: gap of at least 5% with volume run rate at least 25% above average | Ch9 "Gap ups" | none | gap = open / prior close - 1 >= 5%; rvol at close >= 1.25 | bhav | NSE circuit bands cap gaps (Unverified bands) | VARIANT: EP gate max(2.5%, 1 ADR) in archetypes.py |
| R95 | Power DCR: strong names on a down day by high DCR | Ch9 "Power DCR" | none | DCR >= 0.8 on index down day; rank | bhav | none | EXISTING: DCR (footprint.py). Named preset NEW |
| R96 | Above VWAP: institutions manage positions around VWAP; accumulated stocks stay above it | Ch9 "Above VWAP" | none | EOD: close > daily AVG_PRICE. Intraday version needs minute bars | bhav AVG_PRICE | none | EXISTING partial: AVWAP_PP (swing-low VWAP, build_setups.py); AVG_PRICE referenced in tools |
| R97 | Post-market routine: run a subset of screens for movers; build next-day focus list | Ch9 "Post-market screens" | none | Process | n/a | n/a | EXISTING (daily build pipeline) |
| R98 | Weekly routine: review week; index trend; universe screens; refine watchlist; build weekly focus | Ch9 "The weekly trading routine" | none | Process | n/a | n/a | EXISTING (process) |

### 4h. Post-analysis, rules, contingency (Ch10)

| # | item | location | quote | testable spec | data | India note | SatMaps status |
|---|---|---|---|---|---|---|---|
| R99 | Review top 5 and bottom 10 trades per period by % return; depth beats count | Ch10 "Picking trades to analyze" | none | Sort closed trades; pick 5 and 10 | Trade log | none | NEW (needs trade log) |
| R100 | Trade log fields: symbol, date, why (edges), setup and tactic, size and sizing reason, initial risk, management, grade out of 10 | Ch10 "Analyzing a single trade" | none | Field list | Trade log | none | NEW |
| R101 | Grade entry against pivot; check for an earlier lower-risk entry | Ch10 "Analyzing your trade on the chart" | none | Fill vs pivot; earlier trigger test | bhav + fills | none | NEW |
| R102 | Look 2-3 weeks past the exit: did the setup re-form? Separate shakeout from failure | Ch10 "Key Point" | none | Post-exit path 15-20 sessions; tag "re-formed" if pivot re-cleared | bhav | none | VARIANT: outcome probes (_probe_outcomes.py) |
| R103 | Batting average = winners / all trades. Optionally drop scratches (-1% to +1%) | Ch10 "Batting average" | none | winners / total; scratch band | Trade log | none | EXISTING: edge_stats.py win % |
| R104 | Average gain and loss in $, %, and equity contribution (position % x return %). Risk-reward target 2:1; swing traders lower ratio with higher win rate; position traders 4:1 to 6:1 | Ch10 "Average gain", "Risk/reward ratio" | none | Equity contribution = pos% x return%. R:R = avg gain / avg loss | Trade log | none | EXISTING partial: edge_stats.py (avg win R, avg loss R, expectancy). Equity-contribution view NEW |
| R105 | Max gain and max loss vs average loss; a max loss far above average needs a cause | Ch10 "Max gain", "Max loss" | none | Tail list above k x avg loss | Trade log | none | NEW (partial) |
| R106 | Average hold: winners should be much longer than losers | Ch10 "Average trade length" | none | Mean hold days winners vs losers | Trade log | none | NEW |
| R107 | Equity curve: staircase is the goal. Study the big-jump periods and replicate them | Ch10 "Equity curve analysis" | none | Curve shape diagnostic | Trade log | none | NEW |
| R108 | Do not change rules on one market cycle. After repeated losses in one setup, pause it 1-2 months and measure | Ch10 "Studying your trades"; "Equity curve" | none | Pause rule with measured before-and-after | Trade log | none | VARIANT: experiment ledger (polymorphic testing) |
| R109 | Rule set has seven sections: market analysis, selection and routines, edges and setups, risk and sizing, sell rules, post-analysis, contingency | Ch10 "Building your rule set" | none | Process | n/a | n/a | n/a (process) |
| R110 | Five market-state rule sets: uptrend on all timeframes; long-term up with short-term down; long-term down; long-term down with short-term up; choppy. Each sets size, setup and risk | Ch10 "Market analysis" | none | State matrix | Regime | none | VARIANT: regime engine has four states (FLUSH, STRIKE, RECOVERY, NORMAL). Different taxonomy |
| R111 | Contingency plan: gap through a stop, power or internet loss, broker lockout, where to store credentials | Ch10 "Section 7" | none | Runbook | n/a | Session token handling (Dhan) | VARIANT: Dhan token helper doc and 'Dhan Token Status.cmd' exist at repo root. No runbook found |

### 4i. Finding new edges and model books (Ch11)

| # | item | location | quote | testable spec | data | India note | SatMaps status |
|---|---|---|---|---|---|---|---|
| R112 | Trading study design: scope to about a month (book says 2-3 months in practice); define data first; collect examples across regimes; write testable hypotheses; plot; check outliers | Ch11 "Trading studies" | none | Process; study card | Study data | none | EXISTING (experiment ledger, polymorphic testing) |
| R113 | Earnings gap-down study data points: close range, % off low, undercut next 3 days, volume vs average, below 50 SMA, forward return at 1, 3 and 6 months | Ch11 "Collecting examples and data" | none | Event-study table | bhav + results | none | VARIANT: EP forward-return tracking (edge_stats) |
| R114 | Conditional statistics: gap-ups work better when the index is above its 21 EMA. The book's 70% vs 40% figures are illustrative, not data | Ch11 "Collecting examples and data" | none | Condition on regime; sample size required | bhav | none | Unverified: book example is hypothetical. Regime conditioning VARIANT |
| R115 | Model book method: scope, larger list, smaller list, fundamentals, annotate (incl. RS line new high before price), build | Ch11 "Building model books" | none | Process | Results, bhav | none | NEW (no model-book builder found; not searched exhaustively) |
| R116 | RS line new high before price as a leader signal | Ch11 "Step 5: Annotate the charts" | none | Same as R26 | bhav | none | EXISTING (rsBefore, build_leaders.py) |
| R117 | Consolidation pivot is the key entry takeaway from model books. A missed leader still offers a pullback to pivot or MA | Ch11 "Key takeaway" | none | Re-entry rule after a missed move | bhav | none | VARIANT (R38, R39) |
| R118 | Ch12 "Charts Worth Studying": over 120 annotated leaders (base breakouts, failed breakouts, gaps, failed gaps, 2016-2024 leaders) | Ch12 | none | Image-only; no text | n/a | n/a | GAP: unreadable in text extraction |

### 4j. Claims, anecdotes and figures (Unverified, not used in any spec)

| # | item | location | quote | testable spec | data | India note | SatMaps status |
|---|---|---|---|---|---|---|---|
| R119 | Top growth traders are right about 50% of the time in strong markets. US Investing Championship winners were right 30-40%. Many market wizards run a win rate near 40% | Ch6 "The initial stop loss"; Ch10 "Batting average" | none | Benchmark only | n/a | n/a | Unverified: stated, not tested. Use only as a benchmark for edge_stats output |
| R120 | Climax-top anecdote: a stock that rose about 400% in 24 weeks then formed a climax top; sold on the day. Later drops of 65% in six months and 87% in the 2000-2003 bear | Ch1 "A Look in the Mirror" | none | Climax rule candidate: gain of 400% or more over 24 weeks, then a wide-range top bar on very high volume | bhav | none | NEW (climax rule not in code; anecdote itself Unverified) |
| R121 | Market-cycle claim that the 21 EMA captures intermediate uptrends lasting weeks to months | Ch8 "Creating a swing trading market cycle system" | none | Covered by R80 | Index | Nifty EOD | VARIANT (see R80) |

## 5. Top 10 for SatMaps

1. R23-R24 HV1 gap-up edge (volume above 250-session max, DCR > 0.40, up day). Why: closest to SatMaps HVC_RECLAIM but with a 1-year extreme-volume gate. Testable on bhavcopy alone.
2. R80-R81 Market cycle switch on Nifty vs 21 EMA, with OFF = two closes below and the second below the prior low. Why: compare with the regime engine on the 1-year chop backtests already planned.
3. R83 Stress test on days 4-6 after cycle ON. Why: decides whether the cycle holds; sits next to build_monitor's FOLLOW-THROUGH logic.
4. R40 Oops reversal (gap below prior low, reclaim). Why: NEW setup, EOD-fillable, cheap to test.
5. R31 Launch-pad convergence of 10 SMA, 21 EMA, 50 SMA, 65 EMA and 200 SMA, with group counts. Why: NEW; tests whether post-correction group bottoms lead.
6. R55 and R70 Exit variants on identical entries: two closes below EMA21 vs current exit vs +5% half. Why: isolates late exits (the user's listed leak) without changing entries.
7. R73 and R120 Base-extension trim at 20-25% above base top, plus a climax-bar exit. Why: NEW exit-side rule for late exits and giveback.
8. R47 Entry distance from pivot (flag > 1.5%). Why: tests late entries, the user's listed leak, against SatMaps' Ready trigger distance.
9. R42 First touch of 50 SMA or 10-week after a base breakout, with second and third touches lower quality. Why: VARIANT of MA_PULLBACK; touch-count rule is measurable.
10. R62 and R63 Progressive exposure: size from regime and recent expectancy, with a base of 10% and a cap of 20%. Why: tests the user's micro-size leak against the current regime brake.

Also worth a test, not in top 10: R50 rule-of-three stop cap (Likely circular; test with out-of-sample trades only). R35 setup count (18 types in build_setups vs book's 1-3).

## 6. Gaps and things I could not read

- Ch12 (over 120 annotated charts) and chart images in Ch3-Ch8 (closing-range guide, volume and close guide, Ch4 starter-position breakdown by edge count, Ch5 entry diagrams, Ch8 cycle charts 2019-2024). Their content is image-only. The Ch4 edge-count position table is not in the text, so R-items for it are missing.
- Image-only text: Ch12 section captions only.
- Page numbers: none (EPUB has no page map).
- Quotes: none in this ledger (copyright cap). Rule text is paraphrased.
- Deepvue proprietary indicators (Relative Measured Extension, RMV, volume run rate formula) are named but not defined in text.
- External links not read: traderlion.com/handbook webinars, model books, free trade log.
- Garbled text in the book: closing-range formula typeset as "(Close - Low / High - Low)" (resolved by worked example); batting-average sentence ("winners by total number of trades losers") read as winners / total trades (Likely); chapter reference in TIGERS points to Chapter 3 for edges, which are in Chapter 4.
- Internal rule tension: Ch7 two-close exit vs Ch8 index exit adds a second-close-below-prior-low condition. Both recorded as stated.
- Currency: HV1 dollar floor (book: 3 million dollars) not converted (Unverified).
- SatMaps status: grep and file reads only. No code was run and no backtest was done. Status tags for VARIANT and EXISTING partial rest on the matched lines named in each row.

## 7. Risks

- Status calls are grep-based. A NEW tag can be a naming miss, so check before building on it.
- Thresholds the book gives as approximate (for example 5% and 25%) were kept as written. Thresholds I added (for example 1.25 volume, 60% RS-day, 1.5 volume step-up) are tuning starting points, not book facts.
- Circular or hindsight risk: R50 rule-of-three uses the system's own average gain (Likely). R119 figures come from sources that are likely survivorship-prone (Likely).
- Data-feed choices (Nifty EOD, results, lock-up dates, circuit bands) are Unverified for this repo.
- The book describes US markets; NSE differences (circuits, T2T, F&O bans, 375-minute session) apply to every row and were not individually re-checked.
