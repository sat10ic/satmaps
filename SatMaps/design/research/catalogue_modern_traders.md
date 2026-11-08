# Catalogue: modern momentum / swing traders (active 2024-2026) as NSE test specs

Date 2026-10-31. Scope: Part 1 = JLaw M.E.T.S. local transcripts; Part 2 = web research on modern winners.
Markers: **Certain** = read in a primary file/page this session; **Likely:** = secondary source or inference; **Unverified:** = could not be confirmed. Quotes are verbatim, 15 words or fewer.
Nothing here is an edge claim. Every parameter is a hypothesis to be pre-registered, never a tuned number.

## 0. Method notes and limits (read first)

- **Corpus read in full (Certain):** all 11 `.md` transcripts plus `_ledger.jsonl` under `C:\Users\satta\OneDrive\Documents\JLaw Stock - M.E.T.S. Multiple Edge Trading System\Transcripts\`. `MASTER.md` is the same text concatenated; a paragraph-by-paragraph check found 0 of 298 paragraph openings missing from it, so it adds nothing. The `.srt` was used only for the Reversal tail.
- **Transcript quality:** machine speech-to-text (faster-whisper small; Screw-over used large-v3-turbo, per `_ledger.jsonl`). Words are garbled ("barrage" for bearish, "Kendo" for candle, "scoot-over"). Names and terms are left uncorrected; where I paraphrase I say so.
- **Reversal transcript is cut off** at about 00:17:53 (the `.srt` ends at the same sentence, "The context surrounding D is very different"). Candle D's lesson is missing. Certain.
- **The corpus names nine edges but teaches five:** trend and momentum (CTX 00:02:33), support and resistance, candlestick/price action/volume (REV 00:00:00), multiple time frames, relative strength (announced as next, MTF 00:22:37). Edges 6-9 are not in these files. Certain. METS 00:07:16 says "among the nine edges, not all are equally important."
- **Not in the 11 files but in SatMaps `jlaw_edges.py`:** sympathy and zero-cost point (they came from an earlier transcript). Certain (grep of corpus).
- **Blocked sources:** traderlion.com and businesswire.com returned 403 or a Cloudflare challenge; I did not bypass it. TraderLion speaker lists therefore come from search snippets and third-party transcripts and are incomplete. Certain.
- **Internal doc warning:** `manas_os/design/Feedback/Manas 2.0 USIC champion setups translated for India.md` [S6] describes J Law as a "CAN SLIM / trend template" trader. Nothing in the 11 local transcripts says that (they teach multiple edges plus breakout). Treat that section as Unverified. It also calls Luk's result "~1358%"; the organiser-reported final was +969.8% (1,358.2% was the 11-month interim) [W2].
- All trade examples in the transcripts are US tickers; nothing in them is India-specific. Certain.

## 1. Part 1 - JLaw M.E.T.S. rule ledger

File codes: **METS** Multiple Edge Trading Strategy M.E.T.S.; **CTX** Candlesticks...Context; **MOM** Momentum and Trend; **SR** Support and Resistance; **MTF** Multiple Time Frames; **LB** Long Body; **ENG** Engulfing; **GAP** Gap; **REV** Reversal; **SCR** Screw-over; **MRA** Measure Review and Adjust. Times are approximate paragraph starts (hh:mm:ss).
SatMaps status: **BUILT** / **PARTIAL** / **NOT BUILT** (as of `web/tools/jlaw_edges.py`, `archetypes.py`, `tt_rules.py`, `snipe_ledger.py`; the `jlaw_study/REPORT.md` result is that every confluence/weekly/momentum cell is UNPROVEN except two PROMISING weekly cells and momentum-in-STRIKE = HARMFUL, 5,332 events, 2024-10-28 to 2026-10-26). "Built" means a feature exists, not that it works.

### 1.1 Framework and trend (METS, CTX, MOM)

| ID | Rule / definition / threshold | Source @ time | Quote | SatMaps |
|---|---|---|---|---|
| M01 | Enter only where several independent supports (or resistances) overlap; one indicator alone is wrong most of the time | METS 00:01:56 | "any single indicator on its own usually has a low win rate" | BUILT: `confluence()` counts 6 floors |
| M03 | Minimum 2-3 edges; 5-7 edges = high win rate, rare setups; trade-off is win rate vs frequency | METS 00:07:16 | "You always trade off between win rate and frequency." | PARTIAL: band cut `ge3/mid/le1` only |
| M04 | Edges are not equal; two very strong edges can justify entry (discretion) | METS 00:07:16 | - | NOT BUILT (no edge weights) |
| M05 | Users may add own edges from their stats | METS 00:07:58 | - | NOT BUILT |
| M06 | Example SE entry 1: retest of breakout level with 10MA, 20MA, 20EMA all support at once; ~35% max move, 60-70% capturable | METS 00:03:53 | "catching 60 to 70% of that move in the middle is achievable" | PARTIAL (MA zone = EMA20/SMA20; no 10MA) |
| M07 | Example SE entry 2: 20EMA + prior swing high flipped + very light volume = 3 reasons; stop just below zone; ~32% in a month | METS 00:04:36 | "Volume here is very light" | PARTIAL (volume not an edge in `confluence`) |
| M08 | Why zones work: MA traders, trendline traders, Bollinger traders all buy the same area; if wrong, nobody defends it and exit is small | METS 00:06:00 | - | n/a |
| M09 | MET and breakout are both trend-following and complementary: breakout in hot markets, MET pullbacks when leaders are extended | METS 00:00:00 | - | PARTIAL (LP + EP lanes exist; no regime switch rule) |
| T01 | Context decides meaning: first edge is trend and momentum; 200DMA rising = bullish, falling = bearish, flat = consolidation | CTX 00:02:33 | "the first edge is trend and momentum" | PARTIAL: `tt_rules.py` check 3 (stock 200d rising); not as a candle filter |
| T02 | Same gap+outside bar candle: continuation if 200MA falling and lower highs (A); support if 200MA flat, 10/20/50 turning up, closes near 200 (B) | CTX 00:00:47-00:05:37 | - | NOT BUILT |
| T03 | Healthy pullback finds support at 10/20MA; a fast hard drop to the 50MA with big bearish bars is not healthy | CTX 00:05:37 | "In a normal pullback, price usually doesn't fall in such a aggressive way" | PARTIAL (EMA21/SMA50 touch in UR_PULLBACK) |
| T04 | Lower high then lower low = distribution; old uptrend line flipped, descending TL intersection, gap-down resistance, downtrend = 4 short edges | CTX 00:06:24-00:08:04 | - | NOT BUILT (shorts) |
| T05 | Target stocks that move 10-20% in days or 20-30% in a month; skip names needing a year to move 10-20% | MOM 00:00:00 | - | PARTIAL: `momentum_first` burst 2.5 ADR on 2.5x volume |
| T06 | Strong momentum = multi-day run with big green bars, small pullback, new leg; volume up on advances, down on pullbacks | MOM 00:01:16 | "Volume expands on the way up, contracts on the pullback" | PARTIAL (burst yes; pullback-volume contraction not scored) |
| T07 | Distinguish start from climax: parabolic extended run = euphoria and distribution; want momentum at or near the bottom | MOM 00:01:57 | "momentum that shows up at the bottom or near the bottom" | NOT BUILT (extension filter absent; see Sun 4x ATR rule) |
| T08 | Early entry shape: sell-off, rip, flag/tight base; buy breakout or the later pullback into the MET area | MOM 00:02:34 | - | PARTIAL (`momentum_first` + LP) |
| T09 | In momentum, price reacts at 5/10MA, at most 20MA/EMA; rides steeper 5MA on later legs | MOM 00:03:14 | - | PARTIAL |
| T10 | Catalysts: earnings, news, upgrade, partnership; or leaders suppressed by a correction that rip when the index bottoms | MOM 00:03:52 | - | PARTIAL (`momentum_first` takes results filings as catalyst) |
| T11 | Trend defined: momentum break of previous swing high/low; HH/HL or LH/LL; all MAs aligned and sloping together | MOM 00:04:31-00:06:31 | "the trend is officially in place" | PARTIAL (`tt_rules.py` MA stack) |
| T12 | Shorts: break of prior low, or retest of broken level under a falling 10-day; wait for MAs aligned; best risk/reward after the trend is obvious | MOM 00:05:12-00:07:07 | "When the moving averages start to align and point up together" (long mirror) | NOT BUILT |

### 1.2 Support and resistance (SR)

| ID | Rule / definition / threshold | Source @ time | Quote | SatMaps |
|---|---|---|---|---|
| S01 | Four sources: prior swing H/L, trendlines/channels, moving averages, gaps | SR 00:18:28 | - | PARTIAL: swing, trendline, MA, weekly built; gap-fill support absent |
| S02 | Levels are zones; entries are ranges, not one price | SR 00:05:10 | "I use ranges, not one single fixed price" | BUILT (band = 0.5 ADR) |
| S03 | A shallow or brief break of a swing level does not cancel it; a large break or a hold on the other side is a real breakout | SR 00:19:09 | "does not kill the level" | PARTIAL (`old_ceiling` requires a close above) |
| S04 | Broken resistance flips to support (and the reverse); retest on low volume with MAs underneath = MET | SR 00:02:35 | - | BUILT: `old_ceiling` (volume part absent) |
| S05 | Trend resistance line plus old swing high = double resistance; strong trend can override S/R | SR 00:03:12 | - | PARTIAL (rising trendline support only) |
| S06 | Channel: parallel copy of trendline through a third point to project reaction zone | SR 00:03:54 | - | NOT BUILT |
| S07 | MA slope matters: most MAs down = supply zone, most up = support | SR 00:19:50 | - | PARTIAL |
| S08 | Do not place stops right at an MA; overshoot shakeouts | SR 00:05:10 | "you do not want to put your stop loss right below" | PARTIAL (ADR-band stops) |
| S09 | Gaps are S/R: price reacts in the gap and after a small overshoot | SR 00:05:51 | - | NOT BUILT as support (EP uses gap as trigger) |
| S10 | Gap up closing below prior close is a red flag; breaking prior low = setup broken. Gap fill zone is where waiting buyers enter; gap-down holders sell into bounces | SR 00:07:50-00:10:24 | - | PARTIAL: `gap_crap` invalidation in EP |
| S11 | RXRX 2024-02-15: entry $11.38, stop ~5%; edges = gap-fill, flipped TRL, stock +4.22% near breakout zone on strong volume, MACD cross; peak ~+40%; +23% if sold at earnings open | SR 00:10:24 | - | NOT BUILT (MACD, gap-fill) |
| S12 | Earnings hold: sell half, hold half; hold through earnings only with profit cushion | SR 00:12:30 | "we usually only hold through earnings if we already have a decent profit cushion" | PARTIAL: `event_guard.py` exists; cushion rule not verified |
| S13 | OKLO 2024-10-15: breakout from flag clearing ~9.87 and reclaiming 200d on strong volume; add next day ~10.07 at breakout level + 200d + 10d; stop = prior day low; +107% and +104%; sell 70-75% into strength, keep 25% runner | SR 00:12:30-00:16:26 | - | NOT BUILT (add rule, runner split) |
| S14 | IONQ short 2024-04: low-volume bounce to ~9.25 at resistance + falling 10-day + bearish MA stack; second short on breakdown; cover at support (swing low, channel projection) | SR 00:16:26-00:18:28 | - | NOT BUILT (shorts) |

### 1.3 Multiple time frames (MTF)

| ID | Rule / definition / threshold | Source @ time | Quote | SatMaps |
|---|---|---|---|---|
| F01 | Higher time frame outranks lower: weekly > daily > hourly > 5-minute; reason = structure and institutional capital | MTF 00:01:40 | "signals from higher timeframes carry more weight" | PARTIAL: `weekly_support` only |
| F02 | Layers at least 4x apart (daily primary, weekly above, 1-hour below) | MTF 00:22:37 | "each layer should be separated by at least a factor of 4" | PARTIAL |
| F03 | Same MA lengths on every time frame; entry and exit on the same time frame | MTF 00:21:46 | "keep your entry and exit timeframes consistent" | NOT BUILT (exit time frame unspecified) |
| F04 | DXCM short 2024-08-06: hourly/5-min looked bullish; daily showed rebound into former swing low (now resistance) near falling 10MA on low volume | MTF 00:06:44 | - | NOT BUILT |
| F05 | Intraday use: mark daily resistance, wait for parabolic 5-min move into it, short | MTF 00:07:34 | - | NOT BUILT |
| F07 | 2024-02-21 long in a broken daily chart justified by weekly: HH/HL, MAs 10>20>50>200, 9-week rally, low-volume pullback onto prior high + 20MA; +7% in a week, +52% in 105 days; add at weekly bullish engulfing | MTF 00:10:44-00:14:02 | - | PARTIAL: weekly MA20 + weekly pivot = 2 floors |
| F08 | MSTR 2024-11-06: do not chase pre-market gap; wait ~1h for pullback into 4-edge zone (descending TL, gap fill, prior high, rising 20MA); +6% same day, >100% in 10 days | MTF 00:15:41-00:18:54 | - | NOT BUILT (intraday zone entry; gap-fill) |

### 1.4 Candlestick, price action, volume (REV, GAP, ENG, LB, SCR)

| ID | Rule / definition / threshold | Source @ time | Quote | SatMaps |
|---|---|---|---|---|
| C01 | Candle meaning depends on location, trend phase, sentiment, volume, before/after; large green bar in extended run on low volume = distribution; large green bar breaking resistance from a base on expanding volume = bullish | REV 00:02:18-00:03:50 | - | PARTIAL (DCR/RVOL gates in EP) |
| C02 | Close location outranks intraday move: broke prior low and 50MA but closed back above = support intact; wait for follow-through | REV 00:08:23-00:10:44 | "one candle alone is not enough to make a decision" | PARTIAL (DCR) |
| C03 | Breakout that closes back under the line on light volume is a false breakout; stop just under the day's low; low-volume breakout valid only with follow-through and later volume expansion | REV 00:11:27-00:14:35 | - | NOT BUILT |
| C04 | Volume bar colour is activity, not buyer/seller strength; heavy-volume bear bar closing off lows at prior low = two-way trade, not a short | REV 00:14:35-00:17:07 | "volume only tells you how active trading works" | PARTIAL |
| G01 | Gap = open outside prior day range; meaningless if < ~2%, filled same day, tiny body, low volume, full fill next day | GAP 00:05:36 | "if the gap is less than about 2%" | PARTIAL: EP gap >= max(2.5%, 1 ADR) |
| G02 | Meaningful gap: relatively large, large body, expanded volume, not quickly filled, follow-through with shallow low-volume pullbacks | GAP 00:13:31 | - | PARTIAL |
| G03 | Swing trader waits a few days after a meaningful gap before trading | GAP 00:14:16 | - | PARTIAL (dEP days 2-8) |
| G04 | Abnormal post-gap: next day gaps down or closes below gap-day open (stops #1) or gap-day low (stops #2), on high volume | GAP 00:15:48-00:20:27 | - | PARTIAL: `gap_crap`, day-2 dump invalidations |
| G05 | Gap filled same day against its direction = rejected; earnings gap-down that day-2 recovers above gap-day high and pre-gap high = reject the bad news; trade the opposite side | GAP 00:21:15-00:24:22 | - | PARTIAL: `EP_SPRING` |
| G06 | If long into a gap-down through all MAs on big volume, consider exit before/at the open | GAP 00:12:00 | - | NOT BUILT |
| E01 | Bullish engulfing = open below prior low, close above prior high; real logic = shakeout + reversal at a key level; may span 2+ candles | ENG 00:00:00-00:04:52 | - | NOT BUILT |
| E02 | CELH 2024-02-16 plan: pullback on low volume into breakout zone, supported by flipped descending TLs or rising 10MA, volume contracting; stop slightly below 10MA; +12% in 5 days then held earnings on cushion | ENG 00:05:39-00:07:20 | - | PARTIAL (UR_PULLBACK) |
| E03 | Earnings gap-down day dual plan: if it keeps falling, raise stop to entry; if it recovers, buy-stop near prior high and stop just under day open; 63% on 4% risk, 42% on 8% risk | ENG 00:10:00-00:11:39 | - | NOT BUILT |
| E04 | MIR 2024-09-20: gap down through TL, lows and 10MA at swing-low area, close above 10/20/50/200 on high volume; entry two days later on low-volume pullback holding 50/200; +43% in 16 days | ENG 00:11:39-00:15:42 | - | NOT BUILT |
| E05 | SOFI 2024-10-29: day-2 break of earnings-day high = signal, but stop would be > 10% so skipped; later low-volume retest of earnings-day high + 10MA gave ~4% risk; >30% in 5 days, >50% in 18 | ENG 00:15:42-00:21:14 | "a buying signal does not mean you can enter immediately" | PARTIAL (R/room ruler) |
| E06 | Day-1 earnings reaction can mislead; direction clears 1-2 days later | ENG 00:08:06, 00:16:32 | - | PARTIAL (dEP) |
| B01 | Long body judged by body size, not close-to-close; longer = more momentum; near trend start = stronger; late in trend = weaker and needs quicker profits and tighter risk | LB 00:00:00-00:05:17 | "what qualifies as long is relative rather than defined by fixed percentage" | NOT BUILT (body-relative size) |
| B02 | ACLS 2024-06: high-volume breakout day over 10/20/50, swing high, TL; buy low-volume pullback to breakout level with 10/20/200MA; stop below level and MAs (~4%); max ~+21% in ~12 days (~5R); strong bearish bar giving back 2 days' gains = sell into strength next day | LB 00:06:52-00:11:02 | - | PARTIAL |
| B03 | Swing against a falling daily 200MA allowed only if lower time frame is stacked up, short-term momentum strong, risk small; never core | LB 00:11:47-00:14:09 | "this should never become your core strategy" | NOT BUILT |
| X01 | Screw-over = market leads most traders wrong so large players accumulate/distribute; island reversal = gap + outside bar isolating an area | SCR 00:00:00-00:04:49 | - | NOT BUILT (no outside-bar/island detector; grep empty) |
| X02 | Gap-up-and-fail then gap-down outside bar (NOW) traps late buyers; first bar is warning, not confirmation | SCR 00:05:40-00:07:24 | - | NOT BUILT |
| X03 | Upper wick is not bearish if close holds above prior bar's open and 10/20MA for two days; resistance remaining is the next layer (50MA, prior high) | SCR 00:09:03-00:12:38 | "if price is at the wrong level the market will quickly push it back" | NOT BUILT |
| X04 | META: do not buy at the island (too early) or after the big confirm bar (risk/reward poor); buy-stop where price clears descending TL, 10-day and 50-day | SCR 00:14:13-00:18:36 | "a directional clue, not always the biased entry" | NOT BUILT |
| X05 | Reversal-then-reversal (Nasdaq Comp 2024-09-11): intraday break below prior low, close above prior day high and several prior highs, reclaim 10-day; traps buyers then sellers; same on SPY/QQQ/IWM | SCR 00:18:36-00:25:27 | - | NOT BUILT (index reversal day) |
| X06 | Bull market = price above 200MA and 200MA rising, on SPY/QQQ/IWM/DIA | SCR 00:22:11 | "price is above the 200 ma and the 200 ma itself is sloping upward" | PARTIAL: `regime.py` uses a flush index, not this |
| X07 | In an index pullback buy stocks printing HH/HL while index prints LH/LL, holding 200MA, reclaimed 50MA, near 10/20MA; enter when index turns and stock breaks TL + 10 + 20MA | SCR 00:23:01-00:29:26 | - | PARTIAL (RS gating exists; this exact test absent) |
| X08 | RKLB +6% day one, +60% in 11 days; APP after reversal-then-reversal, entry on break of prior high; avoid frequent hedging in bull-market pullbacks | SCR 00:28:36-00:32:38 | - | NOT BUILT |

### 1.5 Measure, Review, Adjust (MRA)

| ID | Rule / definition / threshold | Source @ time | Quote | SatMaps |
|---|---|---|---|---|
| R01 | Log every trade with entry triggers, strategy, tags (buy-list/position vs swing), media, notes | MRA 00:09:25-00:10:46 | "Your trading data is your most valuable information." | PARTIAL: `snipe_ledger` logs candidates, not owner trades with tags |
| R02 | Record which and how many edges were present at entry, then compare by count | MRA 00:10:04 | "we record whether there were certain edges present at the moment of entry" | NOT BUILT (edge count stored in candidates, no outcome-by-count review on real fills) |
| R03 | Stats count a trade closed only at stop/backstop, not at sell-into-strength or peak; most conservative view | MRA 00:04:34, 00:17:25 | - | PARTIAL (ledger resolves by stop rule) |
| R04 | Reported 2022-2024 sample (self-reported, HKD): 446 trades, win rate 41.9%, profit factor 2.57, winners held 37 days vs losers 10, mean hold 21 days; 2024 win 41.3%, PF 2.98 | MRA 00:12:05, 00:18:46 | "A win rate in the 40-50% range is acceptable." | n/a (benchmark) |
| R05 | Size from stop: 0.5% of account equity max loss per trade, slippage makes losers slightly larger | MRA 00:16:11 | "We use 0.5% of account equity as the MDD per trade" | PARTIAL: `risk_profile.py` (not read in detail) |
| R06 | Split win rate/PF per strategy: breakout win rate ~20% means forcing breakouts in a non-breakout market | MRA 00:19:30 | - | PARTIAL: rolling net R by lane/cell/regime |
| R07 | Split by tag, side, price bucket: swing PF ~2.08, position PF 6.35; 79 shorts; lost in $1-5; best $10-50 and $500+ | MRA 00:20:52-00:23:40 | - | NOT BUILT (price-bucket, holding-time split) |
| R08 | Prefer realised P&L curve over equity curve; do not cut size on unrealised drawdown if indexes are intact | MRA 00:13:37-00:15:31 | - | n/a (SatMaps has account-level loss locks, `risk_limits.py`: -2%/-4%/-8%/-15%) |
| R09 | Review monthly vs history; in a regime like past dull years, cut trading or pause | MRA 00:26:55 | - | PARTIAL (size brake in ledger) |
| R10 | Before each trade ask how it changes your numbers | MRA 00:28:11 | "how will it impact my numbers?" | NOT BUILT |
| R11 | Study price after exit to judge stop style and sell-into-strength vs weakness | MRA 00:08:06, 00:28:50 | - | NOT BUILT |

**Part 1 summary (Certain, counted from the tables):** 79 rows: 3 BUILT, 41 PARTIAL, 32 NOT BUILT, 3 benchmark/claim. Biggest NOT BUILT blocks: all candlestick/screw-over/island/engulfing/long-body logic; gap-fill support; MACD edge; volume contraction as a scored edge; shorts; index reversal day; MRA tagging by edge count and price bucket.

## 2. Part 2 - TraderLion speakers 2024-2026 (what could be verified)

- **2024** (live 20-21 and 27-28 July; Likely: TraderLion 2024 page via search snippets, fetch blocked): Stan Weinstein, Mark Minervini, Ross Haber, Agnieszka Wood, Steven Goldstein, Richard Moglen (host), Brian Feroldi, Linda Raschke, Jared Tendler, Pradeep Bonde, Marios Stamatoudis. Day-1 AI recap also names Eve Bobach, Matt Petrolia, Jason Shapiro (year unclear) [W32].
- **2025** (Likely): Jack Schwager, Linda Raschke, Pradeep Bonde, Leif Soreide (HTF masterclass); undated annual-page names Mark Ritchie II, Brett Steenbarger, Peter Robbins, Himanshu Sharma, Marios Stamatoudis, Ameet Rai, Eric Krull [W32]. Podcast guests 2025: Leos Mikulka (16 Feb), Martin Luk (6 Apr, 283% episode), Christian Flanders, Ty Rajnus, Steve McIntosh [W29, W31, W7].
- **2026** (3 July weekends; official page says lineup includes Market Wizards and US Investing Champions): Day 2 contained Ariel Hernandez, Brian Shannon, a Matt Caruso / Jason Shapiro panel [W21]; Martin Luk podcast 31 Jan 2026 (+969% episode) [W7]. Full 2026 list: **Unverified**.
- **J Law** and **Jeff Sun** did not appear in any TraderLion lineup I could verify. J Law has a TraderLion written interview ("11 Powerful Lessons", fetch blocked) [W9 is his own Chinese version]. Jeff Sun is cited by other speakers (2026 transcript) but I found no TraderLion appearance.

## 3. Part 2 - Evidence quality scale

**A** = placed in the US Investing Championship (USIC): returns time-weighted, checked against brokerage statements, sometimes walkthroughs; not a GIPS audit [W1]. J Law's own page says audited by Norman Zadeh [W10] (self-claim). **B** = self-reported with screenshots/interviews. **C** = third-party summary or AI recap only.

Verified USIC placings [W1], Certain unless noted: 2024 $1M+ stock: Law Wai-Sum +353.9%; $20k+ stock: Judy Lai +449.1%, Christian Flanders +433.5%, Leos Mikulka +409.6%; Martin Luk finished 6th, +283.1% [W3]. 2025 $1M+ stock: Law Wai-Sum +252.3%, Christian Flanders +167.5%; $20k+ stock: Martin Luk +969.8%, Rajnus Capital +382%. 2026 interim to 31 July: Luk +868.6% second in $20k+ stock (interim, not a result).

## 4. Part 2 - Trader sections

Common NSE test harness (applies to every spec below unless overridden):
- Signal on day t uses bars <= t (SatMaps `Bars` panel; `archetypes.py` states "every evaluation at bar k reads bars[<= k] only"). Fill at t+1 open, or a buy-stop/limit tested against that session's minute bars (`chartforge/tools/dhan_history.py` supplies Dhan history). When entry and stop touch on one bar assume the stop hit (as `archetypes.py` does).
- Costs: use `snipe_ledger.COST_BUY/COST_SELL` tiered costs; never invent rates. Report net R and gross R.
- India breakers: price bands of 2/5/10/20% or none for F&O-eligible stocks [W33]; a locked stock cannot fill stops (SatMaps `circuit_lock` marks UNBUYABLE); trade-for-trade (BE/BZ) names settle gross, 100% upfront [W33]; the 09:15-15:30 session is 375 minutes (Likely), so "first 5-min bar" = 1.3% of the day; F&O ban list (MWPL 95%, Unverified - not re-checked) blocks fresh derivative positions; cash-segment shorting is intraday-only (Likely); US-style 280% margin is not available.
- Controls: (a) same signal with trigger removed (random day, same stock), (b) same stocks, same day, filter flipped, (c) index-matched.

### 4.1 Martin Luk (verified: Certain)

**Who:** Hong Kong trader, 2025 USIC $20k+ stock champion, +969.8%, world record for that division; 2024 6th at +283.1% [W1, W2, W3]. The owner's "Martik Luuk" = Martin Luk. The 1,358.2% number is the 11-month interim; he gave back about 390 points in December [W2]. **Evidence: A.** Self-described not yet consistently profitable; 2021 about 50% drawdown, 2024 30% drawdown and an 18-trade losing streak [W3]. 2025: 940 trades, 209 wins, 731 losses (22%) [W6, W4]. Market US, daily plus 1/5-minute execution.

**Rules (primary = his guest article [W3]; others flagged):**
- Universe: ADR mostly > 5% (not hard) [W3]; theme-first: three scans - pre-market gappers, prior-day "potent" performers, weekend 30-day leaders [W3]; lists by EMA stack: Lead 9>21>50, Lag 9<21<50 [W3]. 30% run in 1/3/6 months [W5]; $50M+ turnover is the repo author's choice [W4].
- Setup: pullback to "at least the daily 9 EMA" (his words, per README), first pullback in a base best; support confluence AVWAP + 9/21 EMA, AVWAP + horizontal support, gap support + MA [W4, W5, W8].
- Entry: after a fast flush into support in the first hour, buy the break of the prior 1-minute (first 15 min) or 5-minute bar high, no more than 3% off the low [W4]. Earlier style: opening-range-high of 1 minute; stop at low of day [W3, W6].
- Stop: low of day; width < 5% and <= half ADR; 80%+ of 2024 trades had stops < 3.5%; cutting 3% to 1.5% adds about 8R on a 25% winner [W3]. Hard stop placed on fill [W3].
- Size: 0.5-1% risk per trade [W3]; positions 20-30%, gross exposure up to 280% in 2025, 3-4 core positions [W4, W8: Likely]. Progressive exposure: smaller after the mid-2024 drawdown; sat out Aug-Oct 2023 [W3].
- Exits: 9 EMA trail (admits he skipped it on SOUN) [W3]; partial 10-15% at 3-5R [W4: flagged as tendency]; "sell into strength typically 3R to 5R" [W6]. Winners 1-3 weeks, losers same day [W4].
- Regime: no longs when the index is under 9/21 EMAs and the setup needs many stocks up 30% in a month - both are the README author's coding, not quoted [W4]. Quick profit-taking in volatile periods [W6].
- Review: logs every entry/exit; re-reads old journals; December 2025 drawdown blamed on overtrading [W3, W7].

**Independent test already exists (Likely, unverified code):** the README backtests the pullback rule and reports Sharpe 0.83 equal to QQQ, about 290 trades in a decade, top ten trades = 111% of net P&L, per-trade edge halves if the support EMA moves from 9 to 5 or 13, and his stated morning trigger shows 13% win rate and loses after spreads [W4]. It is a US-data result.

**NSE test spec:**
- Signal t: adr20 > 5% (`adr.adr20_pct`), EMA9 > EMA21 > EMA50, close > AVWAP from last swing low, +30% over 63 sessions, low(t) <= EMA9(t-1) and >= EMA9 - 1 ADR.
- Entry: t+1, in the first 60 minutes, price flushes then trades above the prior 5-minute high within 3% of the session low (needs Dhan 1-min bars); fallback daily variant: buy-stop above t high.
- Stop: session low, rejected if > 0.5 ADR or > 5%. Exit: first daily close < EMA9; partial 12% at 3R (pre-register one).
- Control: same stack without pullback; EMA9 vs 5 vs 13 (his fragile parameter). Metrics: net R, win rate (expect 22-30%), top-10 share.
- India breaks: ADR > 5% names are mostly small caps with 5-10% bands and T2T risk; a 0.5 ADR stop on a 5% band stock can be unfillable; 1-min triggers cost more relative to a 375-min day.
- **Overlap:** `UR_PULLBACK`/LEADER_PULLBACK = variant (EMA21/SMA50 touch, DCR >= 0.58 reclaim, stop 3-day low); 9 EMA trail = new; ADR-capped stop = new; AVWAP confluence = variant (listing-day AVWAP for IPO and VWAP1 for dEP exist in `archetypes.py`).

### 4.2 J Law (Law Wai-Sum) - verified: Certain

**Who:** Hong Kong, ex-secondary-school teacher, full-time trader, runs J. Law Stock Limited; USIC $1M+ stock champion 2024 (+353.9%, beat Minervini's +334.8%) and 2025 (+252.3%); Judy Lai (Likely his wife; one search source) won 2024 $20k+ [W1, W10, W11, W12]. The two-year +1,499% claim comes from a press release whose issuer I could not confirm [W12]. **Evidence: A for yearly figures, C for claims.**

**Web material beyond transcripts [W9, his own Chinese interview, translated by fetch tool]:** risk per trade normally <= 0.5% of account, usually 0.3%, cut to 0.15% after a slump; after a bad stretch close all positions, shrink size, review emotional errors, reread rules; competition used leverage for a triple-digit target; enters full size at once, adds only in strong uptrends and never larger than the first entry; strong fundamentals + hot theme + strong chart = hold while momentum lasts, weak fundamentals + hot theme = swing; bear regime = short weak stocks into rallies or day trade; bull regime = buy dips, hold until trend weakens; weekend routine = review holdings, screen RS/volume/sector clustering, longs from strongest sector, shorts from weakest, decide direction, write plan with entries/stops/alerts; review monthly, deeper quarterly.

**Relation to the transcripts:** the 0.3% personal vs 0.5% MYT sizing [MRA 00:16:11] are different pools. His stops follow the MET zone (below flipped level and MAs, 4-8% in the examples: LB, SR, ENG). Exits: sell into strength, 70-75% (SR), backstop break (MRA), strong bearish bar (LB).

**NSE test spec (M.E.T.S.):**
- Signal t: close > SMA200 and SMA200 rising; prior breakout (close > 20-day swing high on volume >= 1.5x avg - threshold not given in transcripts, pre-register) within 20 sessions; pullback bar volume <= 0.7x 20-day avg (Assumption: threshold not given - tell me if wrong); count edges at the pullback low from {EMA20/SMA20, SMA50, flipped swing high, rising TL, weekly MA20, weekly pivot, gap-fill zone, 10MA, MACD cross with breakout}. Dose-response N = 1, 2, 3, 4+.
- Entry: limit in the zone range (upper half of band) filled only if the session low trades through it (use minute data, not close); stop below zone and major MAs; exit = sell 70% into first +2R strength, remainder on close below 20MA.
- Control: same pullback with <= 1 edge. Existing result for the N >= 3 vs rest cut: +0.01R difference, CI -0.09..+0.11, UNPROVEN [S2] - so the open question is whether volume contraction, gap-fill and 10MA edges add anything, and whether edge count helps only in some regimes (weekly cut had LP x RECOVERY +0.13R, CI 0.00..+0.25, UNPROVEN).
- India breaks: weekly MA20 needs >= 20 weeks (new listings fail); gap-fill support in a circuit-band stock distorts; 200MA-rising universe is small in drawdowns.
- **Overlap:** `confluence()` = existing (6 of ~9 edges); `weekly_support` = existing; screw-over/island/engulfing = new; MRA edge-count journal = new.

### 4.3 Jeff Sun (jfsrev) - identity: Likely

The owner wrote "jsrev". No X handle "jsrev" exists in anything I found. The matching trader is **jfsrev, Jeff Sun, CFTe**, Singapore-accredited investor, writes "My Market Diary" [W13]. Likely (handle spelling inferred; the substack and X links agree on jfsrev). **Evidence: B/A mix.** USIC 2021 rank 8, 2022 rank 7 per his page (self-listed; I did not locate the official tables) [W13]. Self-claims of $10M+ personal AUM and an $18M fund investment are Unverified [W13]. Market US, mostly longs (shorts via inverse ETFs), daily + intraday entries.

**Rules (hard rules from his guide [W14] and notes [W15, W16, W18]; most thresholds are in linked X posts I could not open):**
- Do not enter if low of day already exceeds 60% of ATR [W14]; entries within 50-60% of ATR of a LoD-based stop [W16, W18]; stop never > 1 ATR from entry [W16].
- Do not enter if the stock is > 4x ATR% extended from the 50MA; for caps < $500M 5x (garbled, Likely) [W14, W16].
- Wait ~30 minutes after the open unless RVOL extreme; no new entries around pre-market economic data or earnings; not against a falling 200MA; not into gap resistance; max 3 new positions a session; never chase [W14].
- Setup quality: relative strength first, then a volatility contraction in price or price and volume; only A-rated ideas [W14]. Weekly scan filter: sales and EPS growth > 25% YoY, price > 50DMA, 1-month volatility filter 3% [W16].
- Stops: three segregated stops (33%, 66%, final usually LoD) to cap losses near -0.6R to -0.8R [W15]. Day-3 breakeven, or earlier if > 4R; from day 4 the 10MA as mental stop, then stop to the 5-minute opening-range low after a close under it [W15].
- Sell into strength: 33% at > 2R in days 0-2 (or day 3), 33% at 10x ATR% from 50MA on entry day, 33% beyond day 4 at 8-10x [W15]; indicator text says start partials at 7-10x [W17].
- Exposure: reluctant to add new risk when SPY is about 4x ATR% from its 50MA (it historically pulled back around 5x) [W15]; daily/weekly cap on new positions, no number given [W15]; journal hyper-active entry periods [W15].

**NSE test spec (ATR-extension module):** signal t: ext = ((close/SMA50 - 1) / ATR%14); entry filter ext <= 4; partial at ext >= 7, 8, 10 (pre-register three arms); index gate: Nifty-500 ext vs its 50-day (no Indian threshold exists: derive from history, do not import 5x). Entry: t+1 after 30 minutes if LoD < 0.6 ATR; stop = LoD; three-tranche stops and day-3 breakeven simulated on minute bars. Control: same entries with single full stop; same entries without extension partial. Data: EOD + Dhan 1-min. India breaks: no inverse long ETFs for shorting; ATR% in small caps is large so 4x filter cuts the universe differently; T+1 settlement irrelevant to stops. **Overlap:** `STRETCH_SNAPBACK` measures close >= 2.5 ADR below EMA21 (the downside mirror) = variant; extension upside filter and partial ladder = new; rule-of-thirds `exitPlan` = variant.

### 4.4 Ariel Hernandez (RealSimpleAriel) - identity: Likely

Self-taught swing trader, X @RealSimpleAriel, founder of MarketPulse; moved from scalping to swing in 2022; claims $30,000 to over $10 million in five years; no brokerage statements on the page [W19]. A Reddit analysis of his shared trades claims ~0% average per trade (Unverified, not opened). **Evidence: C** (no USIC placing in W1). The owner's "Ariel H" = Ariel Hernandez with this identity (Likely; no other candidate surfaced).

**Rules:**
- Regime (2026 TraderLion talk [W21], Likely - auto transcript): risk-on = indexes above 50-day, 50-day above 200-day, breadth expanding; wait for a follow-through day but most fail, so exposure is progressive; top-40 industry groups; market cap > $1B; dollar volume >= $60M/day; avoid average daily range < 3%, 5-8% sweet spot; earnings/sales growth ~25%; RS rating 70+, ideally 80-90; watchlist 8-12 names. Setups: big move 30-100%+ then 2-8 weeks contraction; VCP; flags; EP / power earnings gap with five-minute opening range break; hold above 20-day with tight stop.
- Setup/stop table (ChartFanatics summary, not his words) [W20]: EP: entry above first 5-minute high, stop LoD; delayed high-volume-close; flat base breakout (stop prior-day low or breakout-day low); undercut-and-rally (stop at the new swing low); MA undercut-and-rally; high tight flag (50-100% rise, 2-5 weeks tight, stop LoD). Risk 0.5-1% of equity; partials "after three to five strong days", trail 10/20MA [W20].
- Himself [W19]: define risk first; wrong ~60% of the time; limit orders with stops at prior-day lows; trim into strength, trail the MA; read stop-outs as feedback on direction.
- Low-quality source [W22] gives a detailed rulebook (3% total heat, -1.5R gap exit, 50% cut when index < 20DMA and breadth < 40%, drop setups under 0.6R expectancy over 30 samples) on a broker-affiliate page; **Unverified**, not used elsewhere.

**NSE test spec (EP with 5-minute ORB):** see 4.5 (same EP engine, Ariel and Flanders share it). Group gate: stock's industry in top 40 groups by 1/3/6-month return (NSE sub-industry map, SatMaps taxonomy); RS rank >= 80 (`rs_rating` in `build_ipo.py` = percentile of 63-session return across all EQ names). Control: EP without group gate. **Overlap:** EP/dEP = existing; undercut-and-rally = existing (`UR_PULLBACK`, `SHAKEOUT_WATCH`); flat base = variant (`build_leaders` VCP); HVC reclaim, HTF, MA pullback, undercut-rally = existing tags in `build_setups.py` (lines 82, 91-92); MA undercut-and-rally = variant.

### 4.5 Christian Flanders - verified placings: Certain

Former poker player; USIC 2024 $20k+ stock 2nd (+433.5%), 2025 $1M+ stock 2nd (+167.5%) [W1]. **Evidence: A** for returns; method from a third-party write-up [W23] and TraderLion listings (Likely). 2024: 418 trades, 31% win rate, 3.5:1 payoff; top five trades gave nearly all profit; high-conviction trades ~60% win, >10:1 [W23]. The article's "cumulative 1,323%" does not match its own annual figures (Unverified).

**Rules [W23]:** EP from a VCP/high tight flag into all-time highs on exceptional volume (no numeric gap threshold given); accumulates near the 50-day then adds on breakout; 1 adjusted R = 1% of account, monthly drawdown cap about 5R, progressive exposure; every stock traded in three years had RS >= 98 (his observation); NVIDIA stop ~1%; trail 10/20 EMA (hindsight comparison, not a stated rule); opening-range-high buy with stop at LoD (thread secondhand) [search result, Likely].

**NSE test spec (EP):** reuse SatMaps EP gates (gap >= max(2.5%, 1 ADR), above 10-day high, prior 10-day run <= 12%, turnover >= Rs 20 Cr). New arms: entry at break of first 5-minute high vs 15-minute vs next-day open vs day-3 pullback (dEP-A); stop LoD; exit 10EMA/20EMA close; sell 1/3 at day 3 (the arm tested in [W26]). Control: EP with DCR < 0.35 veto removed. Data: EOD + Dhan 1-min + results timestamp (SatMaps `footprint_build.event_anchor`). India breaks: results after-market vs during-market define "day 1"; circuit-locked gap-ups unfillable; F&O ban; `archetypes.py` already marks locked non-F&O UNBUYABLE. **Overlap:** EP/dEP existing; ORB entry intraday = new (`archetypes.py` defers intraday ORB).

### 4.6 Leos Mikulka (USIC 2024 3rd, +409.6%)

Verified placing [W1]. 178 trades, average stop about 3%, sells a portion at a favourable R multiple (TraderLion write-up via search snippet, Likely) [W29]. Topics: IPO bases (ARM), SMR, "free rolling", selling into strength; no numeric entry/stop rule retrievable (Unverified) [W29]. **Evidence: A**; method C. No NSE spec beyond generic: IPO-base and partial-at-2R arms, covered by existing IPO windows (`ipo_windows`, d15-75, d95-150).

### 4.7 Leif Soreide (USIC 2019, High Tight Flag)

2019 champion [W24]. HTF: pole >= 90% within 8 weeks or less; flag depth < 25% (screener preset); entries in tight areas (inside-day break, just above support); prefers shakeout then reclaim; avoids sub-$5 stocks, prefers > $10; holds through earnings only with ~2R cushion; stops tight, size "with size" (podcast blurb 18% max, never above 22%: Unverified) [W24]. **Evidence: A (2019), method B/C.** NSE spec: pole >= 90% in 40 sessions (India upper bands 20% make 90% rare, so also test >= 60%), flag <= 25% for 10-25 sessions with volume dry-up, entry inside-day high break, stop flag low or 1 ADR, exit 10EMA close. Control: any 90% run without flag. **Overlap:** HTF = existing: `build_setups.py:82,147-153` uses +90% in 40 sessions, flag <= 25%, close in top 20% of flag, stop under flag low (NSE-calibrated 2026-10-11); trigger, trail and earnings-cushion rules = new.

### 4.8 Brian Shannon and Matt Caruso (TraderLion 2026 Day 2 [W21], Likely - auto transcript)

- **Shannon:** do not chase gaps; wait for price to reclaim VWAP, stop below LoD or gap; no stop edits in first five minutes; stop on structure (higher low on 10/15/30-minute); sell a quarter at daily R2; anchored VWAP from IPO, all-time high, peaks; 500k shares/day 20-day liquidity; ATR% for sizing.
- **Caruso:** long-only CAN SLIM style, 15-20 names, uptrends ~1/3 of the time, breakouts early in cycle, pullbacks late; same-percent sizing, add to winners.
- **NSE spec:** VWAP-reclaim-after-gap-down entry (Dhan 1-min bars; NSE `AVG_PRICE` in bhavcopy is a day VWAP, already used for VWAP1 in dEP). Control: gap-down buy at the open. Evidence **C**.

### 4.9 Others (thin, flagged)

- **Marios Stamatoudis** (2023 USIC, +291%): three setups (consolidation breakouts, EPs, parabolic shorts), stops often at entry-day low, average size 13-16%, 7-10 positions (TraderLion page via snippet, Likely) [W30]. Conference 2024 speaker.
- **Ty Rajnus** (2025 USIC 2nd, +382%): all shorts, nano/micro caps, 66% win rate over 238 trades, zero losing months (search snippet, Likely) [W31]; rules Unverified; not translatable to Indian cash (no overnight shorting).
- **Goverdhan Gajjala** (2023, +805%): small-cap setups (bull flag breakout, EMAs kiss-and-fly, horizontal fade), stop at prior bar low, 0.25% risk per trade, progressive exposure [W28].
- **Kristjan Kullamagi (Qullamaggie) and Pradeep Bonde:** originators, not new, but Luk credits ~80% of his style to Qullamaggie [W3]. EP rules as relayed: gap >= 8-10%, volume equal to a normal day within 15-20 minutes, neglected 3-6 months, entry at ORH (1-min, 5-min, 60-min), stop LoD <= 1-1.5 ADR, trail 10/20MA [W25, W27]. A fresh test on earnings gaps 2015-mid-2026 loosened six EP rules; best version selected from 320 combinations, out-of-sample 2022-26, results hidden behind a paywall [W26] - treat as Unverified.

## 5. Cross-trader table of recurring rules

Counts are traders in this catalogue whose sourced rules include the item. Grade = best evidence among them (A USIC-placed, B self-reported, C summary).

| # | Recurring rule | Traders (source) | n | Grade | SatMaps | NSE test arm |
|---|---|---|---|---|---|---|
| 1 | Stop at the low of the trigger day / bar or structural low, not an MA | Luk, Flanders, Ariel, Sun, Qullamaggie, Marios, Gajjala, Shannon, J Law (below zone) | 9 | A | PARTIAL (3-day low) | LoD vs 3-day low vs ADR-band |
| 2 | Small fixed risk per trade, 0.15-1% of equity | Luk 0.5-1, J Law 0.3 (0.15 slump), Gajjala 0.25, Flanders 1R=1%, Ariel 0.5-1, MRA 0.5, Sun 0.15 (X post) | 7 | A | PARTIAL | fixed-R sizing with R from stop |
| 3 | Progressive exposure: shrink after losses/drawdown, grow when working | Luk, J Law, Flanders, Gajjala, Ariel, MRA | 6 | A | PARTIAL (loss locks, size brake) | size multiplier on trailing 10-trade R |
| 4 | Sell partial into strength (2-5R, burst, or 3-5 strong days), then trail the rest | Luk, Sun, J Law (70-75%), Ariel, Mikulka, Qullamaggie | 6 | A | PARTIAL (rule of thirds) | partial at 2R / 3R / ext 8-10x |
| 5 | Theme/industry group first, stock second | Luk, Ariel, J Law, Flanders, Sun (sector list), Caruso | 6 | A | BUILT (theme tells) | group rank gate on/off |
| 6 | Trail with 9/10/20 EMA daily close | Luk 9, Sun 10MA, Ariel 10/20, Qullamaggie 10/20, Flanders (hindsight) | 5 | A | PARTIAL | EMA9 vs 10 vs 20 trail |
| 7 | Intraday trigger: ORH of 1/5/15/60-minute bar, or VWAP reclaim | Luk, Flanders, Ariel, Qullamaggie, Shannon; Sun waits 30 min | 5 | A | NOT BUILT (deferred) | ORB arms on Dhan 1-min |
| 8 | Relative strength gate (RS rank 70-98, or RS first) | Ariel 70+, Flanders 98+, Sun, Luk (leader scan), J Law | 5 | A | BUILT (`rs_rating`) | RS floor sweep |
| 9 | High ADR / volatility preferred, ADR-capped stop (<= 0.5-1.5 ADR/ATR) | Luk >5% / <= 0.5 ADR, Ariel 5-8%, Sun <= 1 ATR, Qullamaggie <= 1-1.5 ADR | 4 | A | PARTIAL (ADR in stops) | stop/ADR bucket |
| 10 | Index/regime gate on 50-day/200-day and follow-through, not bare price | Ariel, J Law (200MA bull), Sun (SPY 4x ATR), Luk (repo-coded) | 4 | A/C | PARTIAL | gate on/off by regime |
| 11 | Accept 22-40% win rate with 3-5:1 payoff; top few trades give most profit | Luk 22%, Flanders 31%, MRA 41.9%, 2026 unnamed speaker 35-40% | 4 | A | PARTIAL | report win rate and top-10 share |
| 12 | Confluence of supports (AVWAP + EMA, flipped level + MA + volume) | J Law, Luk, Shannon | 3 | A/B | BUILT | edge-count dose response |
| 13 | Do not buy extended: > 4x ATR% over 50MA, late-stage bases, climax moves | Sun, 2026 unnamed speaker, J Law (late-trend candles) | 3 | B/C | NOT BUILT | ext <= 4 filter |
| 14 | Earnings: hold only with cushion; day-1 reaction unreliable, trade day 2-5 | J Law, Soreide, Ariel, Flanders (EP) | 4 | A | PARTIAL (dEP days 2-8) | day-1 vs day-3 vs day-5 entry |
| 15 | Review loop with logged data, rules rewritten after drawdown | Luk, J Law (MRA), Sun, Ariel | 4 | A | PARTIAL | n/a |

**Top-10 for the owner (by trader count x evidence):** 1 stop at trigger-bar low; 2 small fixed risk; 3 progressive exposure; 4 partials into strength; 5 group-first; 6 EMA9/10/20 trail; 7 ORB/VWAP trigger; 8 RS gate; 9 ADR-capped stop; 10 regime gate.

## 6. Gaps and what I could not verify

- TraderLion's own lineup pages (403) so speaker lists are partial; 2026 days 1, 3, 4 unknown.
- Primary text for Luk's podcast, Flanders, Mikulka, Soreide, Rajnus, Marios not retrievable; their rules rest on summaries (grade C).
- Jeff Sun's X posts (exact thresholds) and the paid guide not read; "jsrev" as typed could not be matched.
- Ariel's own rules are only partly sourced; the one detailed rulebook is a low-quality affiliate page.
- No source gives an NSE-specific parameter; every threshold above is a US-derived hypothesis. The outstanding question is whether any of them survive costs, bands and T2T on Indian data.
- The 5,332-event JLaw study found no edge-count benefit overall [S2]; do not read this catalogue as evidence that the rules work.

## Sources

Local: [L] 11 transcript `.md` files and `_ledger.jsonl` in `C:\Users\satta\OneDrive\Documents\JLaw Stock - M.E.T.S. Multiple Edge Trading System\Transcripts\`. [S1] `SatMaps\web\tools\jlaw_edges.py`. [S2] `SatMaps\design\data\jlaw_study\REPORT.md`. [S3] `SatMaps\web\tools\archetypes.py`. [S4] `tt_rules.py`, `snipe_ledger.py`, `risk_limits.py`, `build_ipo.py` (same folder). [S6] `manas_os\design\Feedback\Manas 2.0 USIC champion setups translated for India.md`.
Web (fetched via search tool or fetch tool; status in text):
[W1] https://completetradersedge.com/us-investing-championship/ ; [W2] https://completetradersedge.com/?p=234485 ; [W3] https://tradingresourcehub.substack.com/p/martin-luk-283-usic-2024-key-lessons ; [W4] https://github.com/rootchunhe/martin-luk-backtesting ; [W5] https://www.financialwisdomtv.com/post/martin-luk-s-pullback-trading-strategy-how-the-2025-u-s-investing-champion-finds-low-risk-high-re ; [W6] https://magica.com/youtube-summarizer/how-a-trading-champion-achieved-a-969-return-in-one-year-using-a-winning-pullback-strategy-VKNEJA5r8zw ; [W7] https://podwise.ai/episodes/7650267 ; [W8] TraderLion podcast 969% listing (Pocket Casts, via search) ; [W9] https://www.jlawstock.com/blog/20250904 ; [W10] https://www.jlawstock.com/about-en ; [W11] https://finance.yahoo.com/news/first-hong-kong-trader-wins-051600568.html ; [W12] https://www.prnewswire.co.uk/news-releases/j-law-sets-two-year-record-with-1-499-return-in-us-investing-championship-302698531.html ; [W13] https://jfsrev.substack.com/about ; [W14] https://jfsrev.substack.com/my-trading-tools-process-routine ; [W15] https://tradingresourcehub.substack.com/p/risk-and-position-management-jeff-sun ; [W16] https://wonkmonksnotes.wordpress.com/2026/01/30/trading-jeff-sun/ ; [W17] https://in.tradingview.com/script/oimVgV7e-ATR-multiple-from-50-MA ; [W18] https://x.com/jfsrev/status/1788135099273281737 (search snippet) ; [W19] https://www.finwistic.com/person/ariel-hernandez ; [W20] https://www.chartfanatics.com/strategies/real-simple-strategy ; [W21] https://sozai.app/transcript/traderlion-conference-2026-market-wizards-champions/ ; [W22] https://www.forex.in.rs/miami-swing-blueprint ; [W23] https://www.financialwisdomtv.com/post/christian-flanders-trading-strategy-how-a-u-s-investing-championship-runner-up-generated-1-323-i ; [W24] https://tradingresourcehub.substack.com/p/leif-soreide-high-tight-flags and https://deepvue.com/screener/leif-soreide-screens/ ; [W25] https://www.tradingresearchub.com/p/research-article-44-kristjan-kullamagis ; [W26] https://whatworksintrading.substack.com/p/the-perfect-episodic-pivot-never ; [W27] https://app.tradingsim.com/?p=347962 (search snippet) ; [W28] https://retailtradersrepository.substack.com/p/goverdhan-gajjala-a-deep-dive-into ; [W29] https://podwise.ai/episodes/3678864 and https://traderlion.com/profile/leos-mikulka/how-leos-mikulka-returned-409-in-the-2024/ (snippet) ; [W30] https://traderlion.com/investing-champions/marios-stamatoudis-usic/ (snippet) ; [W31] https://traderlion.com/?p=429715 and TraderLion Rajnus podcast listing (snippets) ; [W32] https://traderlion.com/2024-trading-conference/ , https://traderlion.com/annual-trading-conference/ , https://traderlion.com/2026-traderlion-annual-trading-conference/ (all 403 to fetch; names from search snippets) ; [W33] https://www.nseindia.com/static/products-services/equity-market-price-bands , https://rhnvrm.github.io/stock-market-circulars/circulars/nse/2025/nse-2025-11-10-43c68fef9ae830d1-trade-for-trade , https://teamleaseregtech.com/updates/article/56591/nse-revises-price-bands-for-securities-from-june-05-2026/
