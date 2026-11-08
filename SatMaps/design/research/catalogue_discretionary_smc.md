# Catalogue: discretionary swing and SMC/ICT strategies, translated to NSE EOD tests

Date 2026-10-31. Scope per owner: depth on Qullamagi, Bonde, Kell and SMC/ICT; classical traders (Minervini, O'Neil, Zanger, Raschke, Williams) kept to one row each. Modern 2024-26 traders are covered by another agent and are not duplicated here.

Markers: **Certain** = read in a fetched page or contest release. **Likely:** = consistent across several secondary sources. **Unverified:** = single secondary source, snippet only, or not retrievable. Bracketed `[Sn]` = source list at the end. Nothing here is a measured result unless a number is quoted with its source. Parameter grids marked "proposed" are mine, not the trader's.

**Primary-source limits, stated up front.** Qullamagi's own blog (404 on two URLs), TraderLion pages (HTTP 403), Minervini/O'Neil/Williams/Raschke books and ICT's own recordings were NOT readable in this session. Rules below for those come from named secondary summaries. Stockbee's own blog posts WERE read. Treat every non-Stockbee rule as "reported", not "verbatim".

## 0. Shared NSE translation layer (applies to every test spec)

| Topic | Rule for all specs | Source / status |
|---|---|---|
| Fill: buy-stop | Fills at max(open, trigger) if high >= trigger. Skip the day if open==high==upper band with ~no volume (locked, unfillable). | Method note (mine). |
| Fill: limit | Fills only if low < limit by at least 1 tick (trade-through), at limit price. | Method note (mine). |
| Fill: next open | Fill at next session open; model open-auction gap risk as real. | Method note (mine). |
| Signal timing | Signal uses data <= t. Any condition known only at the close (close near high, volume > prior day, delivery %) cannot gate an intraday buy-stop on day t. This is the main look-ahead trap in Stockbee/Qullamagi scans (see B1). | Method note. |
| Circuit bands | Per-stock daily bands set by exchange and revised; common bands 2/5/10/20%. A 4%+ burst is impossible in a 2% band stock and capped in a 5% band stock; a gap larger than the band is impossible. Store the band per stock-day. | Likely: [S30], [S31]. |
| T2T / BE series | Trade-for-trade: no netting, each trade needs delivery. Exclude from any intraday or same-day exit test. | Certain: [S31] (circular summaries). |
| F&O ban | Restricts NEW derivative positions only; cash market stays open. Exit threshold conflicts between sources (80% vs 95% MWPL). Irrelevant for cash tests; relevant if shorts are done via futures. | Likely: [S32]; exit rule Unverified:. |
| Costs | Charge STT, brokerage, exchange/stamp, slippage on every trade. Current STT/stamp rates NOT verified here. | Unverified: pin rates from the repo cost model. |
| Pre-market | Owner premise: no pre-market for most stocks. Stockbee's edge in EP was buying in pre/post market [S3]; on NSE the equivalent fill is the open auction price, which is the gap itself. | Assumption: NSE pre-open applies only to a subset - tell me if wrong. |
| NSE flow fields | AVG_PRICE (day VWAP): close vs VWAP = late-session strength. DELIV_QTY/volume = delivery %. NO_OF_TRADES = participation breadth. Use as filters/controls, not as claimed parts of any trader's rule. | Method note. |
| Control standard | Every spec is compared against (a) same stocks on random dates matched on ADR20 and market regime, (b) same signal with the key condition removed, (c) buy-and-hold/index. Report net of costs, with block-bootstrap CI by month. | Method note. |

## 1. Master index

Status = relation to SatMaps today (code names from repo: `build_leaders.py`, `tt_rules.py`, `barfi_15m.py`, `usic_setups.py`, `build_theme_matrix.py`).

| ID | Strategy | Trader | Status | Evidence grade | Data |
|---|---|---|---|---|---|
| Q1 | Flag/HTF breakout + partial + 10/20 MA trail | Qullamagi | variant of existing VCP/HTF; exit stack new | backtest (third-party, 1) + anecdotal | EOD (+ intraday for ORB trigger) |
| Q2 | Episodic pivot (gap + volume + catalyst) | Qullamagi / Bonde | existing EP/dEP; entry/exit tests new | anecdotal | EOD, intraday for same-day entry |
| Q3 | Opening-range breakout on stocks in play | Qullamagi (concept) / Zarattini et al. | new | paper + failed net replication | intraday |
| Q4 | Parabolic short | Qullamagi | new | backtest (third-party, 1) | intraday; shorting limits on NSE |
| B1 | Momentum burst 4% | Bonde | existing scan (`build_leaders.py:104`); forward test new | anecdotal (no rate published) | EOD |
| B2 | Anticipation setup | Bonde | variant of existing squeeze | anecdotal | EOD |
| B3 | EP / "EP 9 million" / young EP | Bonde | existing EP; 9M and young-EP new | anecdotal | EOD + float/fundamentals |
| K1 | Wedge pop | Kell | new | anecdotal (contest) | EOD |
| K2 | EMA crossback | Kell | variant of existing MA 10/20 pullback | anecdotal | EOD |
| K3 | Base n' break | Kell | variant of existing VCP/flag | anecdotal | EOD |
| K4 | Exhaustion extension (exit overlay) | Kell | new | anecdotal | EOD |
| K5 | Reversal extension | Kell | variant of washout RSI2 | anecdotal | EOD + intraday |
| S1 | Liquidity sweep / stop run | ICT/SMC | descriptor only (`barfi_15m.py:68`, `tf_read.py:92`: "not confirmed"); rule new | event study (null) | EOD, then intraday |
| S2 | BOS / CHoCH | SMC | new | backtest (vendor) | EOD |
| S3 | Order block | SMC | new | event study (null) | EOD |
| S4 | Fair value gap | SMC | new | event study (null) | EOD |
| S5 | Premium/discount + OTE 62-79% | ICT | new | event study (null) | EOD |
| S6 | Killzones | ICT | new (NSE analogue is mine) | broker blog | intraday |
| S7 | Power of 3 / AMD / Judas swing | ICT | new | anecdotal | intraday |
| S8 | Market-maker models | ICT | not specified: no usable source | none | n/a |
| C1-C14 | Classical rows (section 4) | Minervini, O'Neil, Zanger, Raschke, Williams | mostly existing/variant | see section 4 | EOD |

Count: 20 deep entries (Q1-Q4, B1-B3, K1-K5, S1-S8; S8 is a documented gap) plus 13 distinct compact classical rows (C1-C14; C12 only cross-references C11) = 33 strategies.

## 2. Qullamagi, Bonde, Kell (depth)

### Q1 Flag / high-tight-flag breakout with partial and MA trail
| Field | Content |
|---|---|
| Sources | Rules as summarised from his blog by Goren [S6] and Alma [S9]; his blog itself unreadable. Attribution: a Complete Trader's Edge research sheet says the breakout and EP concepts come from Bonde and that he credits others (snippet only, Unverified:) [S11]. |
| Market | US small/mid-cap growth stocks, daily swing. |
| Mechanism | Continuation after a leader pauses; near-52-week-high stocks keep drifting up (anchoring) [S28: George-Hwang 2004, Certain for the factor, not for this rule]. Other side: anchored sellers and traders fading the breakout; shorts covering. |
| Entry | Likely: stock in top 1-2% performers over 1/3/6 months; a 30-100%+ move in the prior 1-3 months; 2 weeks-2 months of higher lows tightening on the 10/20 (sometimes 50) MA; buy a break above recent highs or a gap above them; opening-range or daily trigger; do not anticipate [S6]. Alma's scanner: ADR>5%, +25% 1m, +50% 3m, +150% 6m (author's own parameters) [S9]. |
| Stop | Day's low, capped at ADR or ATR [S6]. Risk 0.3-0.5% of equity, rarely >1% [S8, third-party]. |
| Exit / trail | Sell 1/3-1/2 after 3-5 days, stop to breakeven, trail rest on 10-day MA (fast) or 20-day MA (slow), exit on a close below [S6]. Goren found the 3-day partial "did not perform well" in his backtest and used only the MA trail [S6]. |
| Holding | Days to weeks. |
| Evidence | Certain (as reported by Goren): since end-2007, 2,382 trades, CAGR 19%, max drawdown -21%, SPY>140 EMA filter, costs not reported, win rate not in text [S6]. Anecdotal: "$9,100 to $82,000,000" is from a video the Substack author says he did not verify [S8]. Unverified: his 70-80% stop-out rate and 2.3R average best exit [S8] (the source's own numbers are internally inconsistent). |
| NSE: translates | ADR-based scans (Indian small caps have high ADR). Day's-low stop is a native stop. 10/20 MA trail is EOD. |
| NSE: breaks | Band-limited stocks cannot gap beyond the band; T2T names cannot be sold same day; no short side. Universe of "top 1-2%" must be percentile-ranked inside liquid NSE (Rs turnover floor). |
| Data | EOD for scan/exit; intraday only for opening-range entry. |
| Test spec | Signal day t: close within 10% of 20-day high, ADR20 above a stock-relative floor, rank in top 2% of 63-day return, 10 and 20 SMA both rising and price above both, 10-day range < 0.5 x ADR20-implied range (proposed). Entry: buy-stop at high_t + 1 tick on t+1, valid 3 sessions (fills at max(open, stop)). Stop: low of the entry day, skipped if stop distance > 1 x ATR14 (proposed). Exit: first close below SMA10 (fast, ADR20>5%) else SMA20; variant arms: (i) none, (ii) sell 1/3 at close of day 3 and stop to entry. Control: same signal with 63-day rank <80th percentile; also existing VCP/HTF entries with the same exit stack. Report whether the exit stack beats the existing exit, and the partial-vs-none difference. |

### Q2 Episodic pivot (EP)
| Field | Content |
|---|---|
| Sources | Bonde scan and process [S2], [S3]; gap sizes attributed to Qullamagi and Bonde at "8-10% or more" with volume 2x-4x+ average (TradingSim snippet, Likely:) [S10]; Sykes snippet: 10%+ gap, heavy first-half-hour volume (Unverified:). |
| Market | US stocks on earnings/news with neglect. |
| Mechanism | Underreaction to a genuine change of story; post-earnings drift (Bonde ties EP to PEAD, drift lasting 2-3 months) [S2]. Other side: neglecting institutions and fade-the-gap traders. |
| Entry | Bonde 2010 scan: gain >=8%, volume >3000 and >=300% of 100-day average, close >1 (also gain >=5 points on >10,000 volume) [S2]. Bonde 2014 scan: c/c1>1.04, v>3x 50-day average (prior-day basis), v>=300,000 [S3]. Buys "immediately in pre or post market", ATM orders [S3]. Neglect plus "game changing" earnings required [S3]. Float below 25M ideal, below 10M best; 100M+ tends to pull back [S2]. |
| Stop | Low of the EP day, set immediately [S3 comments]. A reader comment attributed to Bonde adds "low of last 2 days before entry" and exit in 4 parts, targets 20%+ [S2] (Unverified:). |
| Exit / hold | Not specified in the posts; holding 2-3 months (PEAD) [S2]. |
| Evidence | Anecdotal. Zero published win rate. A commenter claims an Amibroker reproduction gave ~6% CAR rising to ~50% after adding a flag filter [S2] (Unverified:, commenter). India PEAD evidence is mixed: drift over 120 days on NSE [S33], negative drift after bad news over about a week on BSE-500 2007-12 [S33], efficiency found on 100 NSE firms 2014-18 [S33]. |
| NSE: translates | EOD EP-day definition; delivery % and trades-count on the EP day are NSE-only confirmations of institutional participation; AVG_PRICE vs close shows whether the gap was bought into. |
| NSE: breaks | Results come after hours, so the gap is the open: you cannot buy "pre-market"; entry is the gap price or later. Band-limited gaps. "Neglect", float and fund-ownership data need a separate feed. |
| Data | EOD; intraday only to test same-day entry. |
| Test spec | Signal day t (EP day): gap = open_t/close_{t-1}-1 >= max(5%, 2 x ADR20); volume_t >= 3 x 50-day average ex-t; close_t >= VWAP_t (AVG_PRICE) and close in top 40% of range (known at close); announcement flagged from the existing EP feed. Entry (EOD-honest): buy-stop at high_t + 1 tick on t+1 (the "delayed EP"), valid 2 sessions. Arm B (intraday, only if bars exist): buy a 5-minute close above the first 15-minute high on day t, gap not filled. Stop: low_t. Exit: (i) close below SMA10 after day 5; (ii) fixed 20-session time exit; (iii) existing EP exit. Control: gaps of equal size with volume < 1.5x, and with close < VWAP_t. Key question: does "close >= VWAP and delivery % high" separate winners from gap-and-fade? Existing SatMaps EP/dEP is the baseline. |

### Q3 Opening-range breakout on stocks in play
| Field | Content |
|---|---|
| Sources | Zarattini, Aziz (SSRN 4416622) and Zarattini, Barbon, Aziz (SSRN 4729284) [S12]; independent net-of-cost replication [S13]. Qullamagi's use of opening-range triggers is reported in [S6]. |
| Market | US stocks 2016-2023 (7,000+ stocks), 5-minute ORB, "stocks in play" = unusually high relative volume [S12, Likely: from search summaries]. |
| Mechanism | News/volume stocks have directional order flow in the first minutes; the first 5-minute candle carries information. |
| Entry/stop/exit | Entry on break of the opening-range high/low; stop at the other side (R unit); exit at the close (paper's rule). Exact parameters of the SSRN paper were not retrieved (403/500): Unverified:. |
| Evidence | Paper reports gross profits; replication on five index CFDs 2015-06/2026: gross reproduces (NQ +0.131R, t +2.9), net of spread/slippage "no market is distinguishable from zero, four of five are negative", NQ net +0.002R; rule beats random direction by about +0.10-0.13R, which is about the size of round-trip cost; negative in all markets 2015-17; paper has no out-of-sample period [S13, Certain as reported]. |
| NSE | Translates: equity cash session, 15-minute NSE opening range proxy (a 5-minute candle is 1.3% of a 375-minute session). Breaks: intraday STT and costs likely eat the edge (same finding as [S13]); T2T/BE names unusable; shorting only intraday; circuit-hit stocks. |
| Test spec | Signal at 09:20 (first 5-minute bar complete): relative volume of the first bar vs 20-day same-minute average >= 2 (proposed) and gap >= 1 x ADR. Entry: stop order at OR high (long) filled at max(trigger, bar open) from 09:20 onward. Stop: OR low. Exit: 15:15 market. Control: same entries with random direction; costs at 2x modelled. Needs intraday bars; skip if unavailable. |

### Q4 Parabolic short
Via Goren [S7]: large caps +50-100%+, small caps +300-1000%+ in days/weeks, 3-5+ green closes; short on opening-range-low break (1 or 5 min); stop high of day; target 10/20 MA. Systematised: short open, cover close; tight stops beat wide; CAGR 27.7%, max DD -20.9%, 1,869 trades since end-2007; win rate and costs not in text [Certain as reported]. NSE: bands make +50% in 3 days rare; shorting is intraday/futures only. **Low priority; use as a long-side exit signal (K4).**

### B1 Momentum burst (4% breakout)
| Field | Content |
|---|---|
| Source | Stockbee, page read in full [S1]. |
| Mechanism | Range and volume expansion marks the start of a 3-5 day burst of 8-40% [S1]. |
| Entry | Scan: `c/c1>=1.04 and v>v1 and v>100000` [S1, Certain]. Qualifiers: close near high; narrow-range or negative bar before; not up 3 days in a row; shallow orderly prior consolidation; linear prior leg; first-to-third setup since the move began [S1]. Dollar variant: `c-o>=.90 and v>100000`, best above $40 [S1]. |
| Stop | Low of breakout day [S1]. |
| Exit | At least 50% on third-day close; if +8% sell 50% and stop to 25 cents below the high; sell at open if gap >=20%; no follow-through in 3 days: exit or stop to breakeven. "Guidelines for swing trade not absolute rules" [S1, Certain]. |
| Evidence | No win rate or expectancy on the page. "In good market conditions these setups can make 8 to 20% in just few days" is a claim, not a measured result [S1]. Narrow-range, close-near-high are not defined numerically. |
| NSE: translates | Whole thing is EOD; 3-5 day hold suits a choppy market; delivery % and trade count test whether the burst was real participation. |
| NSE: breaks | Fixed 4% is not volatility-adjusted: on high-ADR NSE small caps 4% is common, on large caps rare, and 2/5% band names cannot qualify. Use a burst threshold relative to ADR20 (proposed arms: 4%, 1.5 x ADR20, 2 x ADR20). |
| Look-ahead trap | `v>v1` and "close near high" are known only at the close, but Stockbee buys during the day. Two honest versions below. |
| Test spec | Arm A (anticipation, fillable): signal on day t-1 for stocks passing the B2 coil filter. Entry: buy-stop at close_{t-1} x 1.04 (or ADR arm) on day t, fill = max(open, trigger). Stop: low_t - applied as an intraday stop (skip if stop distance > 6%, proposed). Exit: close of day t+2 for 50%, rest at close of day t+4 or earlier stop; failure rule: if close_{t+2} < entry exit all. Arm B (EOD confirm): signal day t = Stockbee scan passes with close in top 30% of range and close >= VWAP_t; entry t+1 buy-stop at high_t + 1 tick; stop low_t; same exits. Control: same-ADR days with +4% close but volume < prior day; bursts that are 4th+ in the move. Existing `build_leaders.py:104` counts bursts descriptively but does not test forward returns. |

### B2 Anticipation setup
Stockbee [S1]: "low volatility in last 5 to 10 days" ideal, Bollinger band squeeze, "3 to 10 days consolidation/pullback", first or second anticipation setup in an established trend best, track only 3-5 ideas. Numeric thresholds not defined [S1, Certain]. Status: variant of existing squeeze (`build_theme_matrix.py:compute_ttm_squeeze`). Test spec: coil filter = 5-day range / ADR20 < 0.6 (proposed), up-leg in prior 20 days, price above SMA20; entry as B1 Arm A. Control: coil stocks vs non-coil with the same trigger.

### B3 EP "9 million", young EP, delayed-reaction EP
"EP 9 million": a Stockbee post names it as a setup to replicate but gives no definition [S5]; a third-party site says volume of at least 9 million shares (Unverified:). Young EP: IPO or incorporated within 10 years, cap under about $10-11B (page inconsistent), two quarters of revenue growth >=39%, 50%+ below IPO price, low fund ownership; no entry or stats [S4, Certain]. Also "80/20": sell 80% to lock profit, stop on the remaining 20% [S5]. NSE translation: replace 9M shares with an absolute-turnover and multiple-of-average rule (e.g., rupee turnover >= 8 x 50-day median, proposed); young EP = recent IPO + sales growth from quarterly results (repo has an IPO module). Test spec: as Q2 with the additional neglect filter (low delivery-holder history unavailable, so proxy = 6-month turnover rank in bottom half); control: same Q2 events without the neglect proxy.

### K1 Wedge pop
| Field | Content |
|---|---|
| Sources | TraderLion Cycle of Price Action and Anatomy-of-a-Trade pages (403; search-summary only) [S14]; blogger summary [S15]. |
| Definition | Likely: first move back above the 10/21 EMA after a downtrend, tight price action, relative strength [S14]. A blogger uses 10 and 20 EMA and "high volume" and 50/200 SMA as trend filters [S15] (Unverified:, paraphrase). |
| Mechanism | Dynamic-resistance reclaim traps shorts and re-engages trend followers. |
| Entry/stop/exit | Kell prefers to wait for a pivot to form and trade through the wedge pop [S14]. Stop below the 10 EMA or consolidation lows; risk 1-2% per trade; primary exit a close below both the 10 and 20 EMA after a sustained uptrend [S15, Unverified:]. |
| Evidence | Kell won the USIC 2020 stock division under $1M with +941.1% (contest release) [S16, Certain]; verification is brokerage statements, not an independent audit (CTE sheet, snippet) [S11, Unverified:]. No rule-level statistics. |
| NSE | Translates fully on EOD; EMA 10/20 indifferent to market. Breaks: down-trend definition needs a precise rule; the index-level regime matters. |
| Test spec | Signal day t: EMA10 < EMA20 for >=10 prior sessions, then close_t > EMA10 and > EMA20, first such close in 10 sessions, close_t within top half of range, volume_t > 1.0 x 20-day average (proposed). Entry: buy-stop high_t + 1 tick, valid 3 sessions. Stop: min(low_t, EMA10 at entry) minus 1 tick. Exit: first close below both EMA10 and EMA20, or 20-session time stop. Control: all closes above both EMAs that are not first in 10 sessions; same stocks random dates ADR-matched. |

### K2 EMA crossback
First pullback to the 10 or 20 EMA after a wedge pop; Kell treats the first crossback as highest probability (script description, Likely:) [S14]. Status: variant of existing "MA 10/20 pullback". Test spec: after a K1 pop, first day t with low_t <= EMA10 (or EMA20, separate arms) and close_t >= EMA20; entry buy-stop high_t + 1 tick on t+1; stop low_t; exit close below EMA20 or K4 overlay. Control: pullbacks that are the second or later touch; existing MA pullback rule.

### K3 Base n' break
Consolidation near the EMAs about 3-5 days then volume-expansion breakout [S15, Unverified:]; two breaks signal a late cycle with Exhaustion Extension next [S14, Likely:]. Variant of VCP/flag. Test: count of base-n-breaks since the pop as a conditioner on existing VCP signals; hypothesis 1st-2nd break beats 3rd+ (control: all). Entry/stop/exit as Q1.

### K4 Exhaustion extension (exit overlay)
| Field | Content |
|---|---|
| Rule | A sell-into-strength signal when price is far above the 10-day EMA; confirmed when also extended above the 10-week MA; the size of extension is at the trader's discretion and depends on the stock's personality [S14 webinar notes, Likely:]. A "1.5 x ATR above the MA" figure belongs to a third-party indicator, not Kell [S14, Certain]. |
| Mechanism | Buyers exhausted; fewer new buyers; the cycle rolls over. |
| Evidence | None quantitative. |
| NSE | Fully EOD. Useful because Indian leaders show sharp runs then air-pockets. |
| Test spec | Overlay on any long signal (Q1, Q2, B1, K1-K3). ext_t = (close_t - EMA10_t)/ATR14_t. Arms (proposed): sell half at the close when ext >= k for k in {2.5, 3.5, 4.5} or ext in the stock's own top-decile history; remainder on EMA10 close break. Control: same trades with no overlay, and with the Q1 partial-at-day-3 rule. Success = better net expectancy and lower drawdown, not hit rate. |

### K5 Reversal extension
Capitulation on heavy volume at key MAs; Kell prefers waiting for a pivot through a wedge pop or crossback [S14, Likely:]. Variant of washout RSI2. Test: washout day (RSI2<5, volume >2x) then K1 trigger within 10 sessions vs buying next open; control: washout alone.

## 3. SMC / ICT (depth)

### 3.1 Evidence base (read this before the specs)

| Evidence | What it is | Result | Grade |
|---|---|---|---|
| Osler, NY Fed SR150 (2002) [S17] | FX high-frequency data; stop orders cluster at round numbers; trends unusually rapid when rates reach clustered stop levels; stop-loss response larger and longer than take-profit; significant for hours, not days. | Supports that liquidity pools exist; effect horizon is hours. | Certain (abstract); data period 1996-98, three pairs: Likely: |
| StatOasis [S18] | SPY/QQQ/DIA/IWM daily 1993-2026, next-bar open, **frictionless**, 736 OB, 1,122 FVG, 547 sweep, 206 OTE events; 5-day forward edge on SPY: OB +0.121% (t +1.22), FVG -0.005% (t -0.08), sweep +0.119% (t +0.94), OTE -0.028% (t -0.17); 1 of 32 t-stats exceeded 2; no variant beat buy-and-hold net profit; OB beat a random-entry control in 81.5% (SPY), 66.7% (DIA), 59.3% (QQQ), 55.6% (IWM) of variants. BOS and killzones not tested. | Little forward edge on daily bars. | backtest, author-run |
| indicatoredge [S19] | 738 assets, "out-of-sample, cost-included" (parameters not stated on page). Avg alpha vs buy-and-hold: equal highs/lows -4.7%, BOS -5.4%, CHoCH -5.7%, OB -6.5%, sweep -7.4% (median win 71.9%), FVG -7.7%; only 6-13% of assets beat B&H. Conclusion: trend-following BOS held up better than fading sweeps. | "Win-rate trap". | vendor backtest |
| fxnx [S20] | Broker blog; 1,000 FX setups, multi-year, date range/trade counts/cost modelling not stated; baseline 38-45% hit; filtered model 58.4% win, expectancy +0.64R in killzones vs -0.22R outside; arithmetic internally inconsistent; publisher markets accounts. | Do not rely. | marketing |
| xs.com [S21] | "There is no peer-reviewed body of research validating order blocks or fair value gaps as predictive tools." | Certain that none was found by this broker; my own search found none either. | statement |

**Overall: Certain that no peer-reviewed test of ICT/SMC concepts was found. Likely: daily-bar versions have no reliable edge. Unverified: whether intraday versions do; Osler implies the relevant horizon is hours.** Also no NSE-specific study of stop clustering: NSE price clustering exists only at trade prints (Mishra and Tripathy 2018) [S34].

### 3.2 Definitions I will test (operational, NSE daily unless stated)

Definitions from [S21], [S22]; thresholds are mine.
- Swing high/low: bar high (low) greater (lower) than the n=3 bars each side. Confirmed only n bars later (use confirmation lag).
- BOS: close beyond the last confirmed swing in trend direction. CHoCH: close beyond the last confirmed swing against the trend [S21].
- Liquidity pool: prior confirmed swing high/low, equal highs/lows (two swings within 0.25 x ATR14, proposed), prior-day high/low [S22].
- Sweep: price trades beyond the pool then closes back inside the prior range; some require same-bar close back inside, others accept a few bars [S22].
- Order block: last opposing candle before an impulsive move [S21]; "displacement" and a structure break are required by the community (backtrex search snippet, Likely:).
- FVG: bullish = low_{i+1} > high_{i-1}, zone [high_{i-1}, low_{i+1}], many watch the 50% midpoint [S21].
- Premium/discount: upper/lower half of the current range (50% equilibrium) [S21]; OTE 62-79% retracement (midpoint 70.5%) of the impulse leg (Likely:; snippets) [S35].

### S1 Liquidity sweep / stop run (the one SMC concept with an Osler-type mechanism and a classical precursor, Turtle Soup, see C12)
| Field | Content |
|---|---|
| Mechanism | Resting stops/breakout orders beyond obvious levels fill, then there are no more buyers/sellers; price reverses [S17, S22]. Other side: stop-loss holders and breakout chasers who provide the liquidity. |
| Entry | After a bar trades beyond a pool and closes back inside; confirmation by displacement or CHoCH in the community version [S22]. |
| Evidence | SPY daily: +0.119% 5-day, t +0.94 (null) [S18]; asset-level: 71.9% win but -7.4% alpha [S19]. |
| NSE | Translates to daily as a failed-breakdown reversal; ADR-relative. NSE circuit and T2T unaffected for cash long. Intraday version needs 5/15-minute bars (`barfi_15m.py` currently flags "wick_sweep" as descriptive only). Delivery spike on the sweep day is an NSE-only flow test of capitulation. |
| Test spec (daily, long) | Signal day t: low_t < min(low over prior 20 days) with that prior low >=4 days old, and close_t > that prior low (Turtle Soup rule, C12), and (arm) delivery % >= 1.2 x its 20-day average, close >= VWAP_t. Entry: the old low is below close_t, so a buy-stop cannot be used; arms: (i) next open; (ii) limit at the old 20-day low (fills only if low_{t+1} < limit, trade-through). Stop: low_t - 1 tick (skip if distance > 1.5 x ATR14). Exit: close of day t+2, or close above prior 10-day high. Control: same 20-day lows where the close stays below the old low (break held); random-date long next open; existing undercut-and-rally (`usic_setups.undercut_and_rally`). Short side only via intraday/futures. |

### S2 BOS / CHoCH
Definitions [S21]. Best-surviving concept in indicatoredge ("trend-following structure held up better than reversal pieces") but still -5.4% / -5.7% alpha vs buy-and-hold [S19]. NSE: EOD. Test spec: BOS = first close above the last confirmed swing high within an uptrend defined by SMA50>SMA200; entry buy-stop at breakout level +1 tick next session; stop below last confirmed swing low; exit close below SMA20. CHoCH arm: first close below last higher low, as exit or short-signal; compare as exit overlay vs SMA20 exit. Control: random-day entry with same stop/exit; existing VCP pivot breakout.

### S3 Order block
Definition [S21]. SPY: +0.121% 5-day, t +1.22; beat random in >55% of variants in all four markets but not buy-and-hold [S18]. Broker blog: 43.1% bounce of standalone OBs [S20, marketing]. Test spec (daily long): OB = last down-close bar before a bar whose close > 1.5 x ATR14 above the OB high and breaks a swing high (displacement + BOS); zone = OB body. Entry: limit at OB high, trade-through fill, valid 10 sessions after the move; stop OB low - 1 tick; exit target = leg high or 10 sessions. Control: random down-close bars at same distance below the leg high; bars without displacement. Weight: low (marginal t-stat, ambiguous definition).

### S4 Fair value gap
Definition [S21]; SPY: -0.005% 5-day, t -0.08 [S18]; broker: 64.8% of EUR/USD 15-minute FVGs partly filled within 48 hours [S20, marketing, no baseline]. NSE note: stock opening gaps make daily FVGs frequent; need an equal-size random-gap baseline for fill probability. Test spec: bullish FVG formed on day t (size >=0.5 x ATR14); entry limit at zone midpoint, trade-through, valid 10 sessions; stop below zone low - 1 tick; exit zone top + 1 x gap size or 10 sessions. Control: random price level of equal distance below with the same stop/exit. Primary question is fill-rate lift over random, not P&L.

### S5 Premium / discount and OTE (62-79%)
Definitions Likely: [S21], [S35]. SPY: OTE -0.028% 5-day, t -0.17; 0% of OTE variants beat random; only OTE on DIA at 10 days crossed t=2.07 among 32 tests (multiple-comparison noise) [S18]. Test spec: confirmed impulse leg (swing low to swing high, >=3 x ATR14) in an SMA50>SMA200 stock; entry limit at 70.5% retracement (arm: any fill in 62-79% band), trade-through; stop below the swing low; exit leg high retest or 15 sessions. Control: entries at 30% and 50% retracement and at 62-79% of non-confirmed legs. Mechanically this is a Fibonacci pullback; compare with existing MA pullback.

### S6 Killzones
ICT windows relative to NY/London time: London 02:00-05:00 EST (snippet, Likely:) [S35]; broker blog uses London 07:00-10:00 GMT and NY 12:00-15:00 GMT [S20]. NY midnight open and 9:30 equity open used as anchors [S36]. No NSE definition exists; the analogue is mine: 09:15-10:15 IST (open), 14:45-15:30 IST (close), against midday 11:30-13:30. Test spec (intraday): compute any other signal (S1, Q3) conditioned on time bucket; statistic = net expectancy per bucket with month-block bootstrap. Control: buckets are the null against each other. Evidence: broker blog only (+0.64R inside vs -0.22R outside; inconsistent) [S20]. Cost: needs 5-minute bars.

### S7 Power of 3 / AMD / Judas swing
Wiki reconstruction citing ICT recordings by date [S36]: phases open -> manipulation (Judas swing against the true direction) -> expansion/distribution to the close; reference = NY midnight open (FX) or 09:30 RTH open (index futures, 2024 material); bullish day: buy at or near the open or 10-20 pips below; stops by 5-day average daily range; targets by range deviations [S36]. The wiki marks its "inferred conditions" as unvalidated [S36]. Unverified: all rules. NSE analogue (mine): reference = 09:15 open; "manipulation" = move of >=0.5 x ADR against the eventual direction within the first 60 minutes; hypothesis that days with such a counter-move that reclaims the open by 10:30 close in the reclaim direction more often than a matched control. Test spec: signal at 10:30 only (data <= 10:30); entry next 5-minute open; stop beyond the manipulation extreme; exit 15:15. Control: matched days with the same open-to-10:30 range but no reclaim; costs on. Intraday-only.

### S8 Market-maker buy/sell models
Not researched to a usable level: no retrievable operational definition in this session. Gap; do not test until the owner supplies the rules or a source.

## 4. Classical traders, compact rows (testable rule, brief)

| ID | Trader / setup | Reported rule (source) | NSE-testable rule | Evidence | Status |
|---|---|---|---|---|---|
| C1 | Minervini Trend Template | Price > 150 and 200 MA; 150 > 200; 200 rising vs ~1 month ago (22 bars); 50 > 150 and 200; price > 50; 25% (some say 30%) above 52w low; within 25% of 52w high; RS rating >= 70 [S37, Likely:; 25 vs 30 is Unverified:] | Use as a filter, RS = percentile of 63/126-day return vs NSE universe | Factor support: nearness to 52w high beats past returns, +0.45%/month, 18 of 20 markets positive [S28, Likely: from summaries]. | Existing (`tt_rules.py`, 8 checks) |
| C2 | Minervini VCP | 2-4 contractions, e.g. 20-10-5% as illustration not threshold; volume dries up at last contraction; buy through last tight pullback high; stop under last low [S38, Likely:]. No fixed % found. | Tests exist in repo; add fillable buy-stop entry and Q1 exit stack | None published | Existing |
| C3 | Minervini pivot / cheat entries and sells | Cheat-entry definition not retrieved: Unverified:. Stop typically 7-8% or tighter - this number is firmly O'Neil's, not Minervini's [S39]; "sell half on 20-EMA breach, all on 50-EMA breach" appears only on a user flashcard deck [S40, Unverified:]. | Test as exit arms against Q1 trail | Contest: 1997 +155%, 2021 +334.8% (>$1M stock division) real-money verified [S41, Certain]; multi-year 220% claims are promotional [S41, Unverified:]. | Variant |
| C4 | O'Neil cup-with-handle | >=7 weeks (to 65), depth <= ~33%, buy 10 cents above handle/pivot high, volume +40-50% [S42, Likely:]; 12% lower depth bound Unverified: | Weekly-bar detector; pivot = handle high + 1 tick | Pattern-recognition literature finds some patterns carry incremental information on US 1962-96 [S43, Certain from abstract] | Existing base logic (variant) |
| C5 | O'Neil flat base | >=5 weeks, depth <=15%, pivot +10 cents on volume >=40% above average [S42, Likely:] | Daily detector on 25-day box | None | Variant |
| C6 | 3-weeks-tight | Rule not retrieved. Unverified: (commonly three weekly closes within ~1%; owner to confirm) | Weekly closes within 1% | None | Variant of tight closes in `build_leaders.py` |
| C7 | O'Neil follow-through day | Day 4-7 (to 12) of a rally attempt, index up >=1% (older) / 1.25 / 1.5%, higher volume than prior day [S44, Likely:] | Nifty/Nifty500 index regime flag; test next 5-20 day breadth and signal hit rates | Quantifiable Edges: 64 FTDs, success or failure visible within a week with ~67% reliability, no baseline stated, return tables were images [S45, Certain as reported] | New as a gate |
| C8 | Zanger | Clear base + above-average-volume breakout; claim of $10,775 to ~$42M in 1998-2000 is repeated, IRS claim unsourced [S46, Unverified:]; 7%/15% levels come from a third-party tool [S46] | Nothing beyond C4/C5 | Anecdotal | Existing |
| C9 | Raschke Holy Grail | 14-period ADX > 30 and rising; pullback to 20 EMA; buy-stop above prior bar high (cancel if not filled); stop at new swing low, trailed; Street Smarts 1995 [S47, Certain as reported] | Daily; ADX14>30 rising, low <= EMA20 close >= EMA20; fill buy-stop | "no reliable published win rate" [S47] | Variant of MA pullback |
| C10 | Raschke 80-20 | Direction ambiguity: one reading is bullish setup day = open in bottom 20% of range, close in top 20%, next session buy-stop at setup low after a trade below it, stop at the day's low-to-fill -1 tick, exit at close [S47]; a Traders.com reading has the opposite day shape [S48, Unverified: which is the book's]. 80-90% follow-through claim vs ~50% close higher [S48, Unverified:] | Test both day-shapes on NSE; needs intraday for the next-session path | None | New |
| C11 | Raschke Turtle Soup / Plus One | New 20-day low with the prior 20-day low >=4 days old; buy-stop 5-10 ticks above the old low next; Plus One: prior low >=3 days older, close at/below old low, buy-stop at the old low next day [S49, Likely:]; the daily page version enters at close and exits next close [S47] | See S1 spec; fillable arms | "no reliable published win rate" [S47] | Variant of undercut-and-rally |
| C12 | Turtle Soup = SMC liquidity-sweep precursor | Same as C11 | S1 | See 3.1 | See S1 |
| C13 | Williams short-term swing points | Short-term high = high with lower highs both sides; short-term low mirror; trail stop at latest short-term low [S50, Likely:] | Swing-based trail as exit arm against EMA10 | None | New exit arm |
| C14 | Williams Oops | Gap beyond prior day's range then reversal back through prior low/high; enter on the cross; exit when a later open shows profit, with stop [S51, Certain as reported] | NSE gap-fills: buy-stop at prior low after open below it; needs intraday | DAX futures daily 2010-: any-gap scenario net ~EUR163,000, max DD ~EUR45,000; equity curve declining since ~Oct 2022; costs and trade counts not stated [S51, Certain as reported]. 93% claim is Unverified: | New |

Note: the task named "Mark Ritchie" with Raschke. Street Smarts is by Raschke and Connors [S47]; I found no source tying Ritchie to these setups: Unverified:.

## 5. Ranking: eight most testable and promising for a choppy Indian market

| Rank | ID | One line |
|---|---|---|
| 1 | B1 (Arm A/B) | Fully EOD, 3-5 day hold limits chop exposure, explicit stop and exit; forward test is missing though the scan already exists; look-ahead trap is the thing to fix. |
| 2 | Q2 | Highest-conviction information event; NSE adds delivery % and VWAP to separate bought gaps from gap-and-fade; existing EP/dEP gives a baseline. |
| 3 | K4 | An exit overlay improves every long signal, and chop punishes late exits; cheap to test with a few k values. |
| 4 | K1/K2 | EMA reclaim and first pullback give tight, native stops (low of day / EMA10) suited to range-bound tape; new vs. the existing 10/20 pullback. |
| 5 | S1/C11 | Failed breakdown (sweep) is the mean-reversion trade for chop and has an Osler-style mechanism; daily SPY evidence is null, so test with delivery/VWAP filters and a hard null. |
| 6 | Q1 exit stack | Partial plus 10/20 MA trail on existing VCP/HTF; the exit, not the entry, is the untested part. |
| 7 | C10 (80-20) | Intraday-defined one-session fade, bounded risk, no overnight; needs intraday bars and resolves the direction ambiguity empirically. |
| 8 | Q3 (NSE ORB, stocks in play) | Testable and pre-registered null expected: the net replication shows edge ~ cost; worth one disciplined run because NSE relative-volume leaders may differ. |

Dropped: S3/S4/S5 (null event studies), S7 (unverifiable rules), Q4 (shorting limits).

## 6. Gaps I could not resolve
1. Qullamagi's primary blog and TraderLion Kell pages were unreadable; all rules for them are second-hand.
2. No ICT primary text read; killzone and OTE specifics rest on snippets; market-maker models (S8) have no usable source.
3. Stockbee never published a win rate; "EP 9 million" is undefined in his own text.
4. 3-weeks-tight rule, Minervini cheat entry, and the 80-20 direction conflict are unverified.
5. STT and NSE pre-open applicability unverified; F&O ban exit threshold conflicting (80% vs 95%).
6. No NSE-specific evidence on stop clustering or on any of these discretionary setups.

## Sources
- [S1] Stockbee 2017/07 momentum burst page https://stockbee.blogspot.com/2017/07
- [S2] Stockbee, What are Episodic Pivots (2010) https://stockbee.blogspot.com/2010/02/what-are-episodic-pivots-and-how-to.html
- [S3] Stockbee, My process flow for EP (2014) https://stockbee.blogspot.com/2014/07/my-process-flow-for-episodic-pivots-ep.html
- [S4] Stockbee, Find the young EPs (2025) https://stockbee.blogspot.com/2025/09/find-young-episodic-pivots.html
- [S5] Stockbee Oct 2024 posts https://stockbee.blogspot.com/2024/10
- [S6] Goren, Modeling Kullamagi part 2 https://stonkscapital.substack.com/p/modeling-kullamagi-part-2-momentum
- [S7] Goren, Systemizing Kullamagi's parabolic short https://stonkscapital.substack.com/p/systemizing-kullamagis-parabolic
- [S8] ValueFund, one trader $9100 into $82M https://valuefund.substack.com/p/how-does-one-trader-turn-9100-into
- [S9] Alma, Qullamaggie swing trading setups https://tikamalma.substack.com/p/qullamaggie-swing-trading-setups
- [S10] TradingSim EP explainer https://tradingsim.com/blog/episodic-pivot-power-earnings-gap-buyable-gap-up-explained/
- [S11] Complete Trader's Edge research sheets https://completetradersedge.com/wp-content/uploads/2026/09/CTE-Research-Sheet-US-Investing-Championship-2.pdf (PDF text not extractable; snippet only)
- [S12] Zarattini and Aziz SSRN 4416622 https://papers.ssrn.com/abstract=4416622; Zarattini, Barbon and Aziz SSRN 4729284 https://abarbon.com/papers/a-profitable-day-trading-strategy-for-the-u-s-equity-market (full text not retrieved)
- [S13] ORB replication on five indices https://www.mql5.com/en/blogs/post/776235
- [S14] TraderLion Kell pages https://traderlion.com/technical-analysis/chart-patterns/cycle-of-price-action-by-oliver-kell/ and https://traderlion.com/?p=388347 (403; search snippets only)
- [S15] Kell EMA strategy blog summary https://juliachencoding.blogspot.com/2026/04/oliver-kells-ema-strategy-known-as.html
- [S16] USIC 2020 final standings https://www.businesswire.com/news/home/20210125005140/en/U.S.-Investing-Championship-2020-Final-Standings
- [S17] Osler, NY Fed SR150 https://www.newyorkfed.org/research/staff_reports/sr150.html
- [S18] StatOasis https://statoasis.com/overfit/research/ict-backtest-what-survives
- [S19] indicatoredge https://indicatoredge.io/smart-money
- [S20] FXNX broker blog https://fxnx.com/en/blog/smart-money-concepts-work-backtest-evidence
- [S21] XS.com SMC explainer https://www.xs.com/en/test-blog/smc-smart-money-concepts-explained/
- [S22] LuxAlgo liquidity sweep https://www.luxalgo.com/library/concept/liquidity-sweep.md
- [S28] George and Hwang, J. Finance 2004 (summaries) https://www.cxoadvisory.com/1284/technical-trading/the-52-week-high-as-a-momentum-indicator-for-individual-stocks/
- [S30] IIFL / Kotak circuit filters https://indiainfoline.com/knowledge-center/online-share-trading/what-are-circuit-filters-limits-and-how-are-they-used
- [S31] NSE T2T circular summaries https://rhnvrm.github.io/stock-market-circulars/circulars/nse/2026/nse-2026-05-14-3b648e688e750b68-trade-for-trade/
- [S32] F&O ban https://www.kotakneo.com/futures-and-options/nse-fno-ban-list
- [S33] India PEAD: IIM Bangalore https://repository.iimb.ac.in/handle/2074/17935 ; Nottingham https://eprints.nottingham.ac.uk/26569 ; NSE firms 2014-18 (search summary)
- [S34] Mishra and Tripathy 2018 https://ideas.repec.org/a/eee/quaeco/v68y2018icp63-72.html
- [S35] OTE and killzone summaries https://tradingfinder.com/education/forex/ict-optimal-trade-entry-pattern ; https://in.tradingview.com/script/yhuLsayn-ICT-Concepts-MML-Order-Blocks-FVG-OTE (snippets)
- [S36] ICT concept wiki (Power of 3) https://x10hop.pages.dev/concepts/power-three
- [S37] Trend template summaries https://www.chartmill.com/documentation/stock-screener/technical-analysis-trading-strategies/496-Mark-Minervini-Trend-Template-A-Step-by-Step-Guide-for-Beginners (403; snippet) ; https://trendlyne.com/fundamentals/stock-screener-history/401689
- [S38] VCP summaries https://therighttrader.com/learn/trading-strategies/volatility-contraction-pattern ; https://www.luxalgo.com/library/concept/volatility-contraction-pattern.md
- [S39] 7-8% rule attribution https://www.moomoo.com/au/learn/when-to-sell-stock-the-7-8-sell-rule
- [S40] Brainscape flashcards https://www.brainscape.com/flashcards/12584899/packs/21182195
- [S41] USIC 2021 release https://www.businesswire.com/news/home/20220124005241/en/2021-United-States-Investing-Championship-Winners-%E2%80%94-Minervini-Smashes-Record
- [S42] Cup/flat base summaries https://blog.marketsmithindia.com/?p=14307 ; https://www.luxalgo.com/library/concept/cup-with-handle-base.md (snippets)
- [S43] Lo, Mamaysky, Wang, J. Finance 2000 https://www.nber.org/papers/w7613
- [S44] FTD summaries https://traderlion.com/trading-strategies/follow-through-day/ (403; snippet)
- [S45] Quantifiable Edges https://quantifiableedges.blogspot.com/2008/02/short-term-implications-of-follow.html
- [S46] Zanger summaries https://skillsmp.com/creators/mahmoud20138/tradecraft/plugins-tradecraft-skills-dan-zanger-breakout-strategy (snippet)
- [S47] The Right Trader: Holy Grail, 80-20, Turtle Soup https://therighttrader.com/learn/trading-strategies/holy-grail-setup ; https://therighttrader.com/learn/trading-strategies/eighty-twenty-setup ; https://therighttrader.com/learn/trading-strategies/turtle-soup
- [S48] Technical Traders 80-20 article https://technical.traders.com/tradersonline/display.asp?art=2527 (403; snippet)
- [S49] Technical Traders Turtle Soup https://technical.traders.com/tradersonline/display.asp?art=2414 (403; snippet)
- [S50] Williams swing points https://www.hahn-tech.com/ans/short-intermediate-long-term-swing-points/ (snippet)
- [S51] Unger Academy Oops test https://ungeracademy.com/?p=7737
