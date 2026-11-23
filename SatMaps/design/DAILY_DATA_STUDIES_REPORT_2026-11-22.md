# Every study on the daily data, 12 to 22 November 2026: the complete record

Written 22 Nov 2026 for the owner, who asked: "Can you also write a comprehensive report on every study done by you on this 'daily data'?"

"Daily data" here means NSE's end-of-day file (bhavcopy: open, high, low, close, volume, delivered quantity, trade count, average traded price) and the dated feeds on file (results filings, bulk and block deals, insider filings, quarterly shareholding). "Done by you" means this cloud session's research from 12 to 22 November 2026. Studies done before 12 Nov by other sessions on the local machine are listed by file name only (Appendix A).

Every number below is copied from a report, registration or JSON file in this repository; the file is named in each block. Where a report's prose and its JSON differ, the JSON is used and the difference is listed in Appendix B. Nothing was re-run or recomputed for this report. This is a record of studies on past prices. It is not advice to buy or sell anything.

**A few words used throughout**

- **Leader**: a liquid stock in the strongest 5 in 100 by its rise over the last 63 sessions (about three months).
- **Slow list / slow strength**: stocks ranked by their rise over the past year, leaving out the latest month.
- **Usual daily move**: the stock's average high-to-low range over the last 20 sessions, in percent.
- **R**: a trade's own risk, the distance from the entry to its first exit price. +3R = made three times what it risked; -1R = stopped as planned.
- **Excess**: a result minus the average liquid stock bought the same way on the same day.
- **90% range**: the spread inside which the true figure would fall 9 times in 10 if the past were re-drawn. A range that includes zero means the result cannot be told apart from zero on this data.
- **Registration**: the rules and the reading of a test, written and committed before the run, so the result cannot bend the rule.
- **Design period / holdout / unseen**: the years the rule was looked at on, and the later years it was scored on without changes.
- **Newly liquid / seasoned**: a stock in its first 20 evenings on the liquid list (it has usually just run up), against one that has been on it longer.
- **Runner**: a stock that closed a set distance higher before it closed a set distance lower (each study states its distances).

---

## 1. The short answer

**Updated 23 Nov 2026** with three more studies (#43 to #45: the TradingView "ML composite" indicator, the X-post checklists, the slow rule after Indian tax), a final recommendation for SatMaps (section 6) and the X posts the owner shared, set against the evidence (section 7).

The master table holds **45 studies on past prices** and **11 forward paper ledgers and accounts**, still recording, none yet at its registered read.

| Result word | Studies |
|---|---|
| Shown | 4 (one slow strength rule and three checks of it, the last after Indian tax and costs) |
| Leads (found by looking) | 7 |
| Unproven | 5 |
| Not shown here (on that study's data and scoring) | 29 |
| Still running | 0 (the two that were running when this report was first written, P part 2 and Q, finished the same evening and are in) |

To carry away: **one rule held on 2011 to 2026 prices, and it is slow. Hold the 15 liquid stocks that rose most over the past year (leaving out the latest month), change them monthly, no stop-loss: +20.9% to +28.9% a year against +10.9% for holding every liquid stock, with one 54.9% fall; after Indian tax and Rs 10,000-trade costs +23.1% against +9.7% (#45).** Rules that buy and sell within days or weeks on this end-of-day data were not shown here to beat holding every liquid stock; leaders carry more big runners than other stocks (25.8 against 15.8 in 100 rose 30% within 60 sessions) and also more big falls (40.5 against 29.6 fell 15%). The last two studies add one thing worth knowing: a model given every measure together does find more runners and more short bursts than the plain lists, in every year it was scored, but in money terms it was behind the slow list over 60 sessions (#41) and under its cost over 3 sessions (#42).

---

## 2. Master table

### Part A. Studies on past prices (in date order)

| # | Date | Study | Question, in a few words | Period | Result word | The one number that matters | Report |
|---|---|---|---|---|---|---|---|
| 1 | 12 Nov | Stalk score replay and fire study | Does the stalk list move more than other candidates? | 2025-03-12 .. 2026-10-29 | Not shown here | fires more (41.6 vs 34.6 in 100) but 10-session excess -0.1% (-0.5 to +0.4) | TASKS.md 12 Nov; HIGH_MOVERS_STUDY_2026-11-12.md section 2 |
| 2 | 12 Nov | Chartink "Quantum Fresh Stage 2 BO" replay | Does the owner's scan beat the average stock? | 2026-01-01 .. 2026-10-29 | Not shown here | +0.35% (-0.30 to +0.92) over 10 sessions from the next open | TASKS.md 12 Nov; HIGH_MOVERS section 2 |
| 3 | 12 Nov | High-movers study (winners, types, day-one) | Can the big movers be seen the evening before? | 2025-06-16 .. 2026-10-29 | Not shown here | picks found movers 8.9% vs 2.3% chance, crashes 13.8% vs 3.3%; excess +0.4% (-0.7 to +1.4) | HIGH_MOVERS_STUDY_2026-11-12.md |
| 4 | 12 Nov | Contraction above anchored VWAP replay | Is the posted base-and-coil setup real? | 2025-05-05 .. 2026-10-29 | Not shown here | 81 cases, +0.43% (-0.84 to +2.26) | TASKS.md 12 Nov |
| 5 | 12 Nov | Entry and exit harness (trailing exits, critique's rules, owner's patch) | Does any entry or exit make these setups pay? | 2025-06-17 .. 2026-10-27 | Lead | first push + strong second day, midpoint stop: +1.10% (+0.25 to +2.19), chosen in sample | TASKS.md 12 Nov |
| 6 | 13 Nov | Asymmetry map (study 1) | Does any setup make money in units of its own risk? | signals 2025-06-17 .. 2026-09-15 | Not shown here | 1 of 487 rows passed, 0 after the 16 Nov correction | ASYMMETRY_MAP_2026-11-13.md |
| 7 | 14 Nov | Explosion signs (study 2) | What did upper-circuit stocks show the evening before? | 2025-06-16 .. 2026-11-12 | Not shown here | best lists right 3.25 to 4.63 in 100 vs 0.51; no list makes money | EXPLOSION_SIGNS_2026-11-14.md |
| 8 | 14 Nov | Combined factors (study 3) | Does stage + big-move history + footprint find the movers? | first entries 2025-10-15 .. 2026-10-15 | Not shown here | 2.56x explosions vs any stock, 1.37x vs same-volatility stocks; 0 of 43 pools make money | COMBINED_FACTORS_2026-11-14.md |
| 9 | 14 Nov | Follow-up tests A1 to A3 | Contraction entry, wider stop floor, who is buying | 2025-10-15 .. 2026-10-15 | Not shown here | "no support" on every arm; one arm "too few to read" | FOLLOWUP_TESTS_2026-11-14.md |
| 10 | 14 Nov | Ride the wave | Can smart entries and exits ride the volatile pools? | signals 2025-10-15 .. 2026-09-02 | Not shown here | 0 of 576 cells survive the many-tests correction | RIDE_THE_WAVE_2026-11-14.md |
| 11 | 16 Nov | Stock strength x group strength | Does a strong group add to a strong stock? | 2025-06-17 .. 2026-09-02 | Not shown here | strong group 1.07x (1.00 to 1.11) big-move odds; no cell earns R | RS_GROUP_STRENGTH_2026-11-16.md |
| 12 | 16 Nov | Tool signals (Mswing, MBI-EM, Reactor) | Can the tool's own indicators be leveraged? | 2025-10-15 .. 2026-10-15 | Unproven | combined look -0.01R a day (-0.21 to +0.27) | TOOL_SIGNALS_2026-11-16.md |
| 13 | 16 Nov | First-entry check of studies 1 and 2 | Did newly-liquid stocks flatter the results? | as studies 1 and 2 | Not shown here | the one passing row falls from EDGE to LEAD | FIRST_ENTRY_CHECK_STUDIES_1_2_2026-11-16.md |
| 14 | 16 Nov | Track record audit | How did the tool's saved calls do? | calls for 2, 5, 9 Nov; prices to 2026-11-13 | Unproven | 33 of 2,604 frozen calls closed: too early | TRACK_RECORD_AUDIT_2026-11-16.md |
| 15 | 16 Nov | Edge hunt A (leader account) | Is the leader portfolio repeatable? | signals 2025-06-17 .. 2026-09-15 | Not shown here | +28.4% over holding, range -15.3% to +90.9%; later +2.9% median on 11 older windows | EDGE_HUNT_A_2026-11-16.md |
| 16 | 16 Nov | Edge hunt B (results reactions) | Can the reaction to results be traded? | filings 2025-04-16 .. 2026-11-05 | Not shown here | 0 of 12 rules passed; best +0.17R (-0.22 to +0.57) | EDGE_HUNT_B_2026-11-16.md |
| 17 | 17 Nov | Doubler signatures and the Cupid case | What did stocks that doubled look like on the way in? | evenings 2025-06-17 .. 2026-08-20 | Lead | two limit-style closes: 4.3 in 100 doubled vs 0.6 for any stock | EDGE_REPORT_2026-11-17.md |
| 18 | 17 Nov | Edge hunt C (dip rule, smaller stocks) | A high-win-rate rule; the leader rule on thin stocks | signals 2025-06-17 .. 2026-09-15 | Not shown here | 64.9% wins in the window; unseen weeks -0.77% a trade | EDGE_HUNT_C_2026-11-17.md |
| 19 | 18 Nov | Edge hunt D (core hold, no-chase entries) | Hold a core, enter without chasing? | signals 2025-06-17 .. 2026-09-15 | Not shown here | 4 of 20 accounts passed on a used window; unseen two months flat or down | EDGE_HUNT_D_2026-11-18.md |
| 20 | 18 Nov | Reason reader | Do tonight's leaders have a filed reason? | filings 2026-09-12 .. 2026-11-08 | Unproven | 16 of 43 leaders had a fresh reason; splits too few to print | REASON_READER_2026-11-18.md |
| 21 | 18 Nov | Edge hunt D2 (wider stop floor, washout throttle) | Does a wider floor or a throttle help? | as D | Lead | wide floor: leader median +34.8% to +52.8% (used window) | EDGE_HUNT_D2_2026-11-18.md |
| 22 | 18 Nov | Barrier curve | How far must the exit price be? | signals 2025-06-17 .. 2026-09-15 | Lead | at 0.5 usual moves 76.8 of 100 later winners stopped first; at 3.0, 8.7 | BARRIER_CURVE_2026-11-18.md |
| 23 | 18 Nov | Long-history test | Do the candidates hold on 2011 to 2025? | 11 unseen windows 2011-09-07 .. 2025-06-16 | Not shown here | 0 of 30 accounts hold; leader rule median +2.9% | EDGE_HUNT_LONG_2026-11-18.md |
| 24 | 18 Nov | Edge hunt E (new listings) | Do IPO-style setups hold? | 2011-09-07 .. 2025-06-16 | Not shown here | 3 of 3 setups "does not hold" | EDGE_HUNT_E_2026-11-18.md |
| 25 | 18 Nov | Edge hunt F (slow momentum portfolio) | Does a slow monthly strength rule hold? | 2011-02-01 .. 2026-11-17 | Shown | +28.9% a year vs +10.9% (later quoted +20.9% to +28.9%) | EDGE_HUNT_F_2026-11-18.md |
| 26 | 18 Nov | Edge hunt F2 (robustness of F) | Is F one lucky setting? | as F | Shown | 13 of 13 one-change versions 5+ points ahead | EDGE_HUNT_F2_2026-11-18.md |
| 27 | 18 Nov | Edge hunt G (tightening ranges, drying volume) | Does a VCP-like setup hold? | 2011-09-07 .. 2025-06-16 | Not shown here | setup +2.7% a signal vs a leader's +2.5%: "does not hold" | EDGE_HUNT_G_2026-11-18.md |
| 28 | 18 Nov | Edge hunt H (softening F's fall) | Can the 55% fall be softened? | as F | Not shown here | fall brake -39.5% worst fall, passes "only just"; 1 of 10 nearby settings pass | EDGE_HUNT_H_2026-11-18.md |
| 29 | 19 Nov | Daily patterns | Do accumulation, liquidity, trend-forming patterns lead anywhere? | 2011-10-10 .. 2026-10-16 | Unproven | best lean +0.30% (+0.08 to +0.51) over 20 sessions; none graded high | DAILY_PATTERNS_2026-11-19.md |
| 30 | 21 Nov | Edge hunt F execution audit | Was F's selling of vanished stocks fair? | as F | Shown | parity run +20.9% a year, above 100 of 100 random | EDGE_HUNT_F_EXECUTION_AUDIT_2026-11-21.md |
| 31 | 21 Nov | Edge hunt J (named buyers, results, footprint) | Who is buying, why now? | prices 2020-04-01 .. 2026-11-17; named data 2026 | Lead | promoter purchases +2.10% net (+0.75 to +3.43), 127 events | EDGE_HUNT_J_2026-11-21.md |
| 32 | 21 Nov | Edge hunt K (stretch at entry, overnight gap) | Does buying a stretched leader hurt? | 2021 .. 2026 | Not shown here | sign flipped between periods; gap 0.13 and 0.06 usual moves | EDGE_HUNT_K_2026-11-21.md |
| 33 | 21 Nov | Edge hunt L (absorption and distribution days) | Do these days mark better or worse stocks? | 2021 .. 2026 | Not shown here | absorption day -0.63% and -0.35% net | EDGE_HUNT_L_2026-11-21.md |
| 34 | 21 Nov | Edge hunt M (six exit rules) | Does any extra reason to leave help? | 2021 .. 2026 | Not shown here | none helped; two closes under the 20-day average -0.147R and -0.106R | EDGE_HUNT_M_2026-11-21.md |
| 35 | 21 Nov | Edge hunt N (ratio charts) | Do ratio-line highs mark better stocks? | 2021 .. 2026 | Not shown here | line-leads-price +0.78% then -0.96% (reversed) | EDGE_HUNT_N_2026-11-21.md |
| 36 | 22 Nov | Situation map | Where did the runners come from? | 2020-04-01 .. 2026-11-17 | Lead | leaders 1.63x runners (25.8 vs 15.8 in 100), lift 1.44 to 2.14 every year | SITUATION_MAP_2026-11-22.md |
| 37 | 22 Nov | Edge hunt O (combination model) | Does a free combination beat plain strength? | test years 2023 .. 2026 | Not shown here | ahead of both strength lists in 1 of 4 years | EDGE_HUNT_O_2026-11-22.md |
| 38 | 22 Nov | Edge hunt O2 (same, own units) | Same question, jumpiness removed | test years 2023 .. 2026 | Unproven | +2.76 runners in 100 over the slow list; corrected range -1.36 to 8.41 | EDGE_HUNT_O2_2026-11-22.md |
| 39 | 22 Nov | Recent IPO bases and earnings plays | Did they pay in recent weeks and Q3 + Nov? | 2026-01-01 .. 2026-11-20 | Lead | last few weeks: IPO breakouts -12.7% middle at 20 sessions (9 cases) | RECENT_IPO_EARNINGS_CHECK_2026-11-22.md |
| 40 | 22 Nov | Edge hunt P part 1 (market-state lead on 2011 to 2020) | Does O2's market lead repeat in an older decade? | 2011 .. 2020 | Not shown here | runners +1.70 (-0.31 to +3.81), early falls +1.74 (wrong way) | EDGE_HUNT_P_2026-11-22.md |
| 41 | 22 Nov | Edge hunt P part 2 (combination model on 2014 to 2020) | Does the model beat plain strength in that decade? | scored years 2017 .. 2020 | Not shown here | 4 of 7 years could be scored (5 needed); ahead of both lists in all 4; 60-session result +2.81% against the slow list's +4.51% | EDGE_HUNT_P_2026-11-22.md |
| 42 | 22 Nov | Edge hunt Q (short-burst tells, 2 to 5 sessions) | What shows before a 2-3 session burst? | test years 2023 .. 2026 | Not shown here (to pay after cost) | finds bursts (4.65 against 1.74 in 100, 4 of 4 years) but -0.30% after cost (-0.41 to -0.20) | EDGE_HUNT_Q_2026-11-22.md |
| 43 | 23 Nov | Edge hunt R1: the TradingView "ML composite" indicator rebuilt | Do five trend votes with learned weights pay on NSE daily bars? | 2011-03-01 .. 2026-11-17 | Not shown here | each vote 49.3-50.6% right; -0.51% and -0.46% a trade against the average stock after cost | EDGE_HUNT_R_2026-11-23.md |
| 44 | 23 Nov | Edge hunt R2: the X-post checklists | Do the posts' checklists add to the combination model, or pick better stocks as written? | test years 2023 .. 2026; rules 2021 .. 2026 | Not shown here | runners -0.2 in 100 (-0.9 to 0.7); Haseeb 3Q 25.8 runners in 100 against 26.1 for any stock | EDGE_HUNT_R2_2026-11-23.md |
| 45 | 23 Nov | Edge hunt F3: slow rule after Indian tax, itemised costs, symbol continuity | Does the slow rule survive tax and Rs 10,000-trade costs? | 2011-02-01 .. 2026-11-17 | Shown | +23.1% a year after tax against +9.7%; above 100 of 100 random portfolios (continuity caution) | EDGE_HUNT_F3_2026-11-23.md |

### Part B. Forward paper ledgers and accounts (still recording; state as of the 20 Nov 2026 session, the last evening run)

| # | Started | Ledger or account | Lanes | Registered read | State | File |
|---|---|---|---|---|---|---|
| B1 | 12 Nov | Forward paper ledger | A_CORE, ENGINE_B, AVWAP | at 30 closed forward trades per rule | 2, 1 and 1 closed | `web/public/data/paper_ledger.json` |
| B2 | 13 Nov | Leader lanes of study 1 | LEADER_95, MOTION_20, NEARHIGH_95 | 60 closed picked or 200 closed | 110, 2 and 60 closed (5, 1, 6 picked) | `paper_ledger_asym.json` |
| B3 | 14 Nov | Who-is-buying lanes | PI, PS_FII (and the PI_under5 cohort) | 60 closed each | 0 rows (feeds stale) | `paper_ledger_who.json` |
| B4 | 14 Nov | Ride-the-wave lanes | C3R_REF, C3R_TRAIL, C3R_TRAIL_NOTIME, COMBO_REF, COMBO_CONFIRM_TRAIL, VOL_TRAIL | first 60 filled trades per lane | 0 closed in every lane | `paper_ledger_wave.json` |
| B5 | 16 Nov | Results-gap lane | RESULTS_GAP6 (GAP6_NO_RESULTS beside it) | first 30 trades | 0 rows | `paper_ledger_results.json` |
| B6 | 16 Nov | Leader accounts (Rs 1,50,000 each) | LEADER_ACCOUNT, LEADER_ACCOUNT_GATE, LEADER_ACCOUNT_ATR2 | kill check at 26 weeks and 40 closed (ATR2: 30) | -5.27%, -5.27%, -1.11% after 3 signal evenings | `paper_portfolio_leaders.json` |
| B7 | 17 Nov | Leaders on a dip account | LEADER_DIP_ACCOUNT | kill check at 26 weeks and 100 closed | -0.88%, 0 closed | `paper_portfolio_dip.json` |
| B8 | 18 Nov | Core-hold accounts | LEADER_CORE20, LEADER_WIDE, DIP_CORE20_WIDE, GAP_CORE20 | kill check at 26 weeks and 40 closed (GAP_CORE20: 30) | -3.3%, -1.91%, -1.99%, 0.0% | `paper_portfolio_core.json` |
| B9 | 18 Nov | Slow strength account | MOMENTUM_15 | kill check after 12 monthly changes | not started (first change at the first month-end after 17 Nov) | `paper_portfolio_momentum.json` |
| B10 | 18 Nov | Softer versions of MOMENTUM_15 | MOMENTUM_15_BRAKE, MOMENTUM_15_CASH70 | once, after a 20% fall regained by half, or after 36 monthly changes | not started | `paper_portfolio_momentum_soft.json` |
| B11 | 22 Nov | COMBO_FORWARD_LANE | the frozen O2 model's 20 against the slow list's 20 | once at 283 evenings; one early stop at 142 | not started, 0 rows | `paper_combo_lane.json` |

All Part B files are in `web/public/data/` (copies in `design/data/`).

---

## 3. The results, grouped

### What is shown

Only one rule, the slow strength rule, with two checks of it:

- **#25 Edge hunt F**: the strongest 15 by the past year's rise, changed monthly, no stop-loss: "HOLDS by all five pre-set conditions" on 2011 to 2026.
- **#26 Edge hunt F2**: "not one lucky setting": 13 of 13 one-change versions and both halves of the history stay 5 points a year or more ahead.
- **#30 F execution audit**: its registered reading is "changed" (the figure moved by more than a point): with 13 renamed or merged holdings frozen for ever, +20.9% a year, still ahead of holding every stock and above all 100 random portfolios. The rule is now quoted as +20.9% to +28.9% a year.

- **#45 Edge hunt F3**: after Indian tax (current law applied to every year), itemised costs of a Rs 10,000 trade and renamed stocks followed into new symbols: "holds after tax and costs", +23.1% a year against +9.7% for holding every liquid stock, above 100 of 100 random portfolios; worst fall -56.9%. Caution: by name, 3 of the 10 matched renamed holdings went to a different company; NSE's official symbol-change list is a local-machine check.

"Shown" here means shown on one history of past prices. It has not been traded; its paper account (B9) has not made its first monthly change.

### Leads (found by looking, not confirmed)

- **#5** First push plus a strong second day, stop at the push's midpoint (12 Nov harness): +1.10% (+0.25 to +2.19), rules chosen on the same window; now forward lane B1.
- **#17** Limit-style closes and gaps that hold, in the doubler scan; two limit-style closes later tested as a trade and lost (#19).
- **#21** A wider stop floor (D2), on a used window; the long-history test later found a far exit price "the one steady improvement" (#23).
- **#22** The barrier curve: a far exit price stops far fewer later winners.
- **#31** Promoter market purchases (+2.10% net over 127 events; forward lane earned, not yet running); the footprint before a named institutional deal (lift 1.53).
- **#36** Leaders carry about 1.6 times the runners of any stock, every year 2021 to 2026, and also more falls; the "breadth rose for five sessions" cells did worst.
- **#39** Recent IPO breakouts did poorly in the last few weeks and well in January to June; market state on the breakout evening separated them (small counts).

### Unproven

- **#12** Tool signals: "UNPROVEN, not rejected"; some states too rare to test.
- **#14** Track record audit: 33 of 2,604 frozen calls closed; "not a verdict on the tool's calls".
- **#20** Reason reader: the splits are "too few to print".
- **#29** Daily patterns: two "medium", two "low", three "fades"; none high.
- **#38** Edge hunt O2: ahead of plain strength in 2 of 4 unseen years; once neighbouring evenings are respected the overall lead is not clear of zero.

### Not shown here

Each of these is "not shown" on that study's own data and scoring (named in its block), not shown to be absent: #1 stalk replay, #2 Chartink scan, #3 high movers, #4 AVWAP contraction, #6 asymmetry map, #7 explosion signs, #8 combined factors, #9 follow-up tests, #10 ride the wave, #11 group strength, #13 first-entry check, #15 edge hunt A, #16 B, #18 C, #19 D, #23 long-history test, #24 E, #27 G, #28 H, #32 K, #33 L, #34 M, #35 N, #37 O, #40 P part 1, #43 the ML composite indicator, #44 the X-post checklists, #41 P part 2 (ahead in every year that could be scored, too few years to meet its bar, and behind the slow list in money), #42 Q (finds bursts; not shown to pay after cost).

### Still running

- **B1 to B11**: the forward paper ledgers and accounts; none has reached its registered read.
- No study on past prices is still running. #41 and #42 finished on the evening of 22 Nov, after this report was first written; their blocks were then filled in by the main session from their JSON files.

---

## 4. Cautions that apply across studies

1. **End-of-day data only.** Every study uses daily bars. Nothing is known about the order of events inside a day: where a day touched both the stop and the target, the studies took the loss first (or gave both bounds). No intraday entry was tested.
2. **One history.** The 12 to 17 Nov studies used one store of about 476 sessions (December 2024 to November 2026), read many times. The 18 Nov studies onward used NSE's files back to 2010, which is still one market path. The slow rule's results rest on one path with one deep fall.
3. **Named-buyer feeds cover 2026 only.** Bulk and block deals and insider filings start on 2026-01-01 and end on 7 to 8 Nov 2026 (the insider feed ends 2026-11-07, the shareholding feed 2026-10-30, the announcements feed 2026-11-08). The who-is-buying lanes (B3) cannot fill until the local machine refreshes them.
4. **The results feed ends 2026-11-07 20:25.** Most of the October to November results season is missing, and the feed has the time of a filing, not its numbers (sales, profit).
5. **Estimated split and bonus ratios.** The daily file does not adjust prices for splits and bonuses; the loaders estimate the ratio from prices (edge hunt D, Part 0: 341 flagged days, 213 resolved with a ratio, 3 restored as real crashes, 125 left flat). A renamed stock appears as two symbols.
6. **No independent auditor since 17 Nov.** The 13 to 16 Nov studies had an independent audit (each report names it); the 12 Nov audit of the high-movers study was the session's own; from 17 Nov the main session worked alone, with its own second-route checks (stated in each report).
7. **Costs.** Most studies from 13 Nov take 0.40% a round trip (0.20% a side); older years had higher charges. Taxes and market impact are not modelled. The 12 Nov studies (#1 to #4, and the harness #5) are before costs, and several 20- and 60-session figures (daily patterns, O, O2, P, the recent IPO check) take no cost at all.
8. **Today's group map applied to the past**, and an equal-weight line of liquid stocks stands in for the index (no index series in the daily file).
9. **Ranges and neighbouring evenings** (`design/COMBO_FORWARD_LANE_READ_AMENDMENT_2026-11-22.md`; TASKS.md entry RANGES_RESPECT_NEIGHBOURS). When each evening's outcome runs 20 or 60 sessions, neighbouring evenings share most of their result. A bootstrap that redraws evenings one by one, as if independent, gives a range that is too narrow. On O2's own evenings the difference was correlated 0.73 with the next evening's; O2's range went from 1.0 to 4.55 (evenings independent) to -1.36 to 8.41 (blocks of 20 evenings). Checked in each study's script for this report:
   - **Evenings redrawn one by one, outcomes overlapping (the kind the amendment names):** #29 daily patterns (20-session outcomes), #31 J, #32 K, #33 L, #34 M (20 to 60 sessions), #35 N, #37 O and #38 O2 (60 sessions), #40 P part 1 (60 sessions).
   - **Blocks of 10 consecutive sessions or evenings (5 in two cases):** #1, #2, #3 (blocks of 10), #4 and #5 (blocks of 5), #6, #7, #8, #9, #10, #11, #12 (blocks of 10), #15 (blocks of 5 on the account curve), #16, #18, #24, #27 (blocks of 10). These respect neighbours in part. Where the outcome window (20, 40 or 60 sessions) is longer than the block, the range may still be too narrow; this was not checked.
   - **No bootstrap over evenings:** #13 (uses the studies' own code), #14 (resamples whole stocks), #17, #19, #20, #21, #22, #23, #25, #26, #28, #30, #36, #39 (account paths over ten start dates, random portfolios, or counts).
   - **The last two:** #41 P part 2 redraws evenings one by one with 60-session outcomes (same kind as O2; its ranges are too narrow and have not been re-read). #42 Q uses blocks of 10 consecutive test evenings for 2- to 5-session outcomes, which is longer than its outcome window.
   - **What this means:** a "not shown" reading is unaffected (a wider range only makes it harder to show anything). The positive readings of the first group have **not yet been re-read**: the leader tail lift (#36, though its lift in each year does not depend on a range), the footprint-before-deal lift 1.53 and the promoter-purchase +2.10% (#31), and the pooled leads of P part 2 (#41; its count of years ahead does not depend on a range). O2 (#38) has been re-read and corrected. Nothing was recomputed for this report.
10. **First entries and newly-liquid stocks** (`design/STUDY_METHOD_ADDENDUM_2026-11-16.md`). A rule that counts a stock's first evening in a pool catches stocks that have just joined the liquid list. Those had usually already run: first-time turnover crossers rose a median +21.3% in the 20 sessions before joining and moved -0.7% in the 20 after. They flattered studies 1 and 3, ride the wave and the group study; corrections are in those blocks. Every study from 16 Nov reports their share or leaves them out.
11. **The price loader fix (15 Nov)** (`design/LOADER_FIX_2026-11-15.md`, `design/data/chain_fix_comparison.json`). The shared loader restarted its split adjustment at a missed session. Studies 1 to 3 and the leader account simulation were re-run on the fixed loader: 0 tier or verdict changes across the four result files. The study files keep the audited old-loader numbers.

---

## 5. The study blocks, in date order

### #1 Stalk score replay and fire study (12 Nov)

1. **Question.** Do the 12 names on the stalk list close strong above their trigger more often than other candidates, and do they then move more? The stalk score was built on the owner's ask: "difficult to decide what's worth stalking for a few days, or even taking an early risk in given its tightness, linearity, ADR (for stocks) and money flowing in recent days showing silent accumulation (for themes)".
2. **Data.** NSE daily files; 402 scored days, 2025-03-12 to 2026-10-29 (152 rising, 141 choppy, 109 falling), 10-session outcomes; a replica of the score (trigger = prior 20-session high).
3. **Scoring.** Listed 12 against the other candidates that passed the gates that day; fire = a close at or above the prior 20-session high in the top 30% of the day's range; 90% ranges from a 10-session block bootstrap; before costs.
4. **What came out (corrected run).** Fired within 10 sessions 41.6 against 34.6 in 100 (difference +7.1, range +4.8 to +9.3). 10-session excess over the average candidate -0.1% (-0.5 to +0.4). Listed names that fired, bought at the next open: +0.14% (-0.66 to +1.07), 874 fires. Tightness and firing: rank link -0.010 (-0.021 to -0.001); tight inside a base near the trigger fired 47.9 against 50.4 for loose. The DESK card now states that firing more often did not become a bigger move.
5. **Not covered.** 11 to 19 months of prices, a replica trigger, tonight's theme map, no costs.
6. **Correction.** The first version (TASKS.md, 12 Nov) reported +0.6% (+0.1 to +1.1) and +1.04% for fires; the 12 Nov audit found unadjusted splits and a median-stock benchmark; corrected figures above (HIGH_MOVERS section 2).
7. **Files.** `web/tools/stalk_hindcast.py`, `web/tools/stalk_core.py` -> `design/data/stalk_hindcast.json`; record in TASKS.md (12 Nov entries) and `design/HIGH_MOVERS_STUDY_2026-11-12.md` section 2. No registration.

### #2 Chartink "Quantum Fresh Stage 2 BO" scan replayed (12 Nov)

1. **Question.** Does the scan the owner pasted (four blocks joined by OR) pick stocks that beat the average stock?
2. **Data.** NSE daily files, replayed 2026-01-01 to 2026-10-29 (203 days in the JSON: 83 rising, 60 choppy, 60 falling); weekly bars built from daily closes; market-cap clause not replicated.
3. **Scoring.** 10-session move from the next open over the average liquid stock; 90% ranges by 10-session block bootstrap; before costs.
4. **What came out (corrected run, from the JSON).** Whole scan: median 91 hits a day, a repeat share of 0.636 (hits that were hits the day before), excess +0.35% (-0.30 to +0.92). Blocks: A weekly cross -0.02%, B burst day -0.06%, C trend and up-close +0.05%, D leader state +0.83% (-0.38 to +1.75). The chat claim "the Chartink scan has a small real tilt" was withdrawn.
5. **Not covered.** One window of under a year; before costs.
6. **Correction.** First version +0.81% (+0.06 to +1.36) against the median stock; corrected to the average stock (HIGH_MOVERS section 2).
7. **Files.** `tools/research/chartink_quantum_replay.py` -> `design/data/chartink_quantum_replay.json`; TASKS.md 12 Nov. No registration.

### #3 High-movers study: winner-first, stock types by market state, day-one ignitions (12 Nov)

1. **Question.** Owner: "1% over 10 sessions is hardly any edge... stocks doing 10-15%+ in a few days and 30-40% in 10-14 days, even in choppy markets... study why those are doing so well, and if we can spot the moves before they happen"; then "adopt a polymorphic nature"; then the day-one study.
2. **Data.** NSE daily files 2025-06-16 to 2026-10-29: 340 sessions, 333,399 liquid stock-days. FAST = a close 15%+ higher within 5 sessions; BIG = 30%+ within 10; crash = a close 10% lower within 5. Weights fitted on the first 60% of sessions, scored on 2026-04-15 to 2026-10-29 (136 sessions).
3. **Scoring.** 10-session move over the average liquid stock; 10-session block bootstrap; before costs.
4. **What came out.** About 20 FAST winners a day (about 8 new). Only 28.7% of winners passed the stalk gates. Pooled ranking, top 12 a day on unseen sessions: held a FAST mover 8.9% (chance 2.3%), crashed 13.8% (chance 3.3%), excess +0.4% (-0.7 to +1.4). Day-one ignitions (6,111): -0.44% (-0.81 to +0.03). Three cells clear of zero, "each on thin ground" (choppy cells rest on one 21-session episode). Verdict: "No return edge is established."
5. **Not covered.** Costs, catalysts, more than one time split, exits other than 10 sessions, history before December 2024.
6. **Corrections.** The 12 Nov audit fixed unadjusted splits (18.72% of "Bounce" stock-days were stocks that had merely split) and the median-stock benchmark; every table is the corrected one. "Large daily range" as a sign was mostly arithmetic.
7. **Files.** `design/HIGH_MOVERS_STUDY_2026-11-12.md`; `web/tools/winners_study.py`, `winners_polymorphic.py`, `winners_dayone.py` -> `design/data/winners_study.json`, `winners_polymorphic.json`, `winners_dayone.json`. No registration.

### #4 "Contraction above AVWAP" setup replayed (12 Nov)

1. **Question.** The owner sent a trader's post (strong uptrend, 3 to 4 weeks of base, price contracted above the anchored VWAP, range expansion as the buy; CUPID and AARTIPHARM) and asked: "Is this also just fake, then".
2. **Data.** NSE daily files; triggers 2025-05-05 to 2026-10-29: 9,505 triggers with an outcome; 81 met all four rules (78 stocks, 62 days).
3. **Scoring.** Buy at the next open; 10-session move over the average stock; blocks of 5 days; corrected prices; before costs.
4. **What came out (JSON).** All four rules: 10-session excess +0.43% (-0.84 to +2.26); median case -0.64%; 46.9% beat the average stock; crash 6.2%. Triggers missing a rule: -0.005% (-0.37 to +0.45). Only the BASE rule alone was clear of zero (+0.51%, +0.15 to +0.90, per TASKS.md). Very tight variant: 19 cases, too few to rely on. Both of the trader's examples were detected on 12 Nov. Reading: "the pattern is real and the examples are genuine... as a mechanical rule over every occurrence its average result is not distinguishable from zero here."
5. **Not covered.** Riding winners beyond 10 sessions with a trail, discretion in what counts as a healthy base, costs.
6. **Correction.** None found.
7. **Files.** `tools/research/avwap_contraction_replay.py` -> `design/data/avwap_contraction_replay.json`; TASKS.md 12 Nov. No registration.

### #5 Entry and exit harness: trailing exits, the critique's rules, the owner's patch (12 Nov)

1. **Question.** Owner: "Yes, test it with a trailing exit", plus a pasted critique proposing an anti-crash gate, Engine A, Engine B, a strong-start entry and a harvest exit.
2. **Data.** Signals 2025-06-17 to 2026-09-10 (40 sessions after each entry); 8 entry sets x 2 entries x 5 exits. The owner's patch file ran unchanged, 2025-06-17 to 2026-10-27.
3. **Scoring.** Excess = trade minus the average liquid stock over the same window; blocks of 5 days; before costs. The rules were chosen from full-period tables, so early and late halves are "not a clean out-of-sample test".
4. **What came out (JSON).** AVWAP setup, 58 trades: no exit clear of zero (10-day-average exit +0.36%, -1.72 to +3.28). Engine A with a strong second day and the stop at the push's midpoint, 205 trades: **+1.10% (+0.25 to +2.19)**; early half -0.49%, late half +1.99%: "not stable". Engine B, 194 trades: +0.89% (-0.43 to +2.29). Harvest exit cut both tails and raised nothing. Owner's patch Engine A: 44 signals, +1.63% over control (+0.24 to +2.72): "a lead, not a result". Reading: best of 12 Nov, "selected in-sample. It needs forward evidence."
5. **Not covered.** Costs in the harness; out-of-sample years.
6. **Later.** A_CORE, ENGINE_B and AVWAP became the forward ledger B1 (owner's yes, 12 Nov). After 0.40% cost against the average stock: A_CORE +0.73%, ENGINE_B +0.74%, AVWAP -0.47% (`frozen_oos_check40.json`).
7. **Files.** `tools/research/asymmetry_engines.py` -> `design/data/asymmetry_engines.json`; `tools/research/run_asymmetric_patch.py` -> `design/data/asymmetric_patch_run.json`; `tools/research/frozen_oos.py` -> `design/data/frozen_oos_*.json`; TASKS.md 12 Nov.

### #6 Asymmetry map: every setup in units of its own risk (study 1, 13 Nov)

1. **Question.** Measured in R, does any setup, stock type, trait or list reach its target before its stop often enough to make money?
2. **Data.** Store 2024-12-11 to 2026-11-13 (476 sessions); signals 2025-06-17 to 2026-09-15 (309 signal days); 487 rows (setups x stops); entry at the next open; 40-session horizon. A measured zero line from 20,000 synthetic driftless trades.
3. **Scoring.** Rule v2 (`_meta.pass_rule_v2`, set in rounds 2 to 4 of 13 Nov): EDGE needs its own net R range above zero, excess over the average stock above zero, many-tests q 0.10 or less, late days not negative and 8+ market episodes; LEAD = beats the average stock only. Cost 0.40%. 10-session block bootstrap.
4. **What came out (JSON).** 1 EDGE, 98 LEAD, 388 NONE. The EDGE row (in motion, up 20%+ in 5 sessions, 716 trades): own net +0.19R a day (+0.04 to +0.44), but five stocks carried 84.1% of its gain. The average liquid stock lost -0.272R a trade. Tightest stocks: stopped within 3 sessions 57.92% of the time, -0.464R a trade. On Rs 1.5 lakh: MOTION_20 +26.1%, LEADER_95 +70.0%, against +6.9% for holding every stock; without top 5 stocks -7.4% and +7.0%. Random-pick accounts grew in 5.0% to 7.5% of runs.
5. **Not covered.** Another window, real fills, catalysts; LEAD rows "only beat a losing average stock".
6. **Corrections.** 15 Nov loader fix: 0 tier changes. **16 Nov:** 19.4% of the EDGE row's trades were newly liquid; without them +0.123R a trade, own +0.076R a day (-0.072 to +0.293): LEAD. "Rows passing the pre-set rule: 1 before, 0 after." LEADER_95 account +70.0% falls to +29.6%; MOTION_20 +26.1% to +2.4%.
7. **Files.** `design/ASYMMETRY_MAP_2026-11-13.md`; `tools/research/asym_map.py`, `asym_portfolio.py`, `web/tools/asym_core.py` -> `design/data/asym_map.json`, `asym_portfolio.json`; correction in `design/data/tier_corrections.json` and `design/ASYMMETRIC_EDGE_STUDIES_2026-11-14.md` section 25.

### #7 Explosion signs: the evening before an upper circuit or a 10% day (study 2, 14 Nov)

1. **Question.** Owner: "good stocks hit UC... need to spot their signs."
2. **Data.** Store 2024-12-11 to 2026-11-13; signal evenings 2025-06-16 to 2026-11-12 (350); 319,484 stock-days; 1,483 next-day explosions (about 4.2 a day in the liquid universe). The results calendar is the only catalyst feed covering the window.
3. **Scoring.** Lift = explosion rate with a sign against without; lists fixed in advance and a learned score fitted on early evenings, scored on the last 40%; buy-stop trades in R; 10-session block bootstrap; tiers MAKES MONEY / BEATS RANDOM ONLY / NOTHING.
4. **What came out.** Best lists right 3.25 (learned top 20) and 4.63 (day-two list) in 100 against 0.51 for any stock. Results filed after the close by midnight: 9.26x, but 53% of those explosions gapped 5%+ at the open. Up 10%+ today: 11.1x. Compression lowers the odds (3-day span under 1 usual move 0.69x). Lists by tier (JSON): MAKES MONEY none; BEATS RANDOM ONLY S4, S5, S6, LEARNED_TOP20; NOTHING S1, S2, S3, S7, S8. The learned list's advantage "is its stop width" and disappears against a risk-matched control.
5. **Not covered.** Results content, announced dates, intraday fill order; the circuit is inferred, not printed.
6. **Corrections.** 15 Nov loader fix: 0 tier changes. 16 Nov first-entry check: "none of 9" signs move materially; no list's label changes.
7. **Files.** `design/EXPLOSION_SIGNS_2026-11-14.md`; `tools/research/explosion_signs.py`, `web/tools/explosion_core.py` -> `design/data/explosion_signs.json`. No registration file; lists and stacks fixed in advance per the report.

### #8 Combined factors: stage, big-move history, footprint, ADR, base, right side, contraction (study 3, 14 Nov)

1. **Question.** Owner: "What about combining factors like the stage (1&2), history of big moves, already some presence being spotted by DIIs and FIIs etc?" and "Also factors like high ADR, base formation, VCP like signs, valid RHS".
2. **Data.** Store 2024-12-11 to 2026-11-13; first-entry events 2025-10-15 to 2026-10-15 (247 evenings); 43 pools registered in advance; deals and insider files from 2026-01-01.
3. **Scoring.** Explosion within 20 sessions against every stock and against same-volatility stocks; buy-stop at the 20-session high in R; placebo 60 sessions earlier; tiers as in study 2.
4. **What came out (JSON tiers).** The owner's combination (207 first entries): 2.56x (2.04 to 3.18) against any stock but 1.37x (1.12 to 1.65) against same-volatility stocks; also 15% falls 2.15x as often; buy-stop +0.034R a trade over 94 fills; Rs 1.5 lakh account -0.1%. Of 43 pools: 1 BEATS RANDOM ONLY (PI, insider purchases), 37 NOTHING, 5 cannot be judged. Reading: "Most of that lift is volatility."
5. **Not covered.** One year of events; two quarters of shareholding change; pools under 60 first entries not judged.
6. **Correction, 16 Nov (section 19).** Newly-liquid entries: PI had 25 of 123; without them +0.374R falls to +0.280R a trade, and -0.222R without its five best stocks. Loader fix: 0 tier changes.
7. **Files.** `design/COMBINED_FACTORS_2026-11-14.md`; `tools/research/combo_factors.py`, `web/tools/combo_core.py` -> `design/data/combo_factors.json`.

### #9 Follow-up tests A1 to A3 (14 Nov)

1. **Question.** A1: two or three contractions in a base, bought at the 10-session high. A2: a wider stop floor. A3: who is buying, crossed with a history of big moves (owner decisions 3, 5, 6 of 14 Nov).
2. **Data.** Store 2024-12-11 to 2026-11-13 (476 sessions); first entries 2025-10-15 to 2026-10-15.
3. **Scoring.** Registered before the run (md5 0354650095842848e8cd25adccb73fff); buy-stop pessimistic bound; net R after 0.40%; under 30 fills = "too few to read". "Every result below is EXPLORATORY" (hypotheses formed on the same window).
4. **What came out.** A1: "no support" for VCP2 and VCP3 with either stop; the contraction-low stop was "better than the 20-session-high order, not shown to make money" (VCP2 -0.079R a trade over 141 fills). A2: a wider floor "relabels R, it does not improve the trade". A3: insiders with big-move history "too few to read"; foreign holding with it "no support"; only 16 of 123 insider events had risen 5%+ by the filing evening.
5. **Not covered.** The 2010 store; new quarters of filings.
6. **Later.** The PI and PS_FII lanes became forward lane B3 (0 rows: feeds end 7 Nov and 30 Oct).
7. **Files.** `design/FOLLOWUP_TESTS_2026-11-14.md`, `design/FOLLOWUP_TESTS_PREREG_2026-11-14.md`; `tools/research/followup_tests.py` -> `design/data/followup_tests.json`.

### #10 Ride the wave: entries, stops and exits inside the volatile pools (14 Nov)

1. **Question.** Owner: "Can't we plan our entry and exit in a smart way to ride the moves and exit with lower loss/risk? ... For asymmetric gains we can't we over safe, right?"
2. **Data.** Signal evenings 2025-10-15 to 2026-09-02 (218); six volatile pools; 96 recipes; 576 cells.
3. **Scoring.** Registered (md5 b489fdef9e38c40eb0f8989e05996fcd); net % of entry and R after 0.40%; many-tests correction (q 0.10); 10-session blocks; account on Rs 1.5 lakh, ten starts.
4. **What came out (JSON).** 0 of 576 cells survive the correction and 0 meet the support rule. Most big falls "were trades that never worked": of 127 big-move-history entries that closed 15%+ down, only 15.0% had first traded 10% above the entry. A rider sat through a median -9.4% pullback on closes before the peak. A wider trail (3 usual moves) was in the top three of all 6 pools: "a candidate for forward paper, not a finding". Bigger risk per trade "scales the average and the drawdown; it never creates an edge".
5. **Not covered.** A window already mined by three studies; buy-stop fill order unknown.
6. **Correction, 16 Nov.** Without 96 newly-liquid entries the big-move-history reference goes from -0.018R to +0.045R a trade, the wide trail +0.180R to +0.240R (+0.003R without its five best stocks).
7. **Files.** `design/RIDE_THE_WAVE_2026-11-14.md`, `design/RIDE_THE_WAVE_PREREG_2026-11-14.md`; `tools/research/ride_the_wave.py`, `web/tools/wave_core.py` -> `design/data/ride_the_wave.json`. Forward lanes B4.

### #11 Stock strength and group strength (16 Nov)

1. **Question.** Owner: "Did it consider RS of stocks as well? And thematic strength?"
2. **Data.** Signal evenings 2025-06-17 to 2026-09-02 (301); 271,519 liquid stock-evenings; 59 industry groups (8 Nov map); the stock left out of its own group.
3. **Scoring.** Registered (md5 6932ef44f65fec94dba754aa59456841); big moves within 20 sessions against stocks of the same own strength; R beyond same-strength stocks; 200 label shuffles; 10-evening blocks.
4. **What came out.** Any stock in a top-fifth group: 1.07x (1.00 to 1.11) big-move odds; a weaker stock in a strong group 1.10x (1.02 to 1.17); a strong stock in a strong group 1.02x (0.94 to 1.07). "No cells earn R beyond same-strength stocks with a range clear of zero." Group strength persists weeks, not months. Reading: "Nothing here is an edge; forward paper on new sessions decides."
5. **Not covered.** Tonight's group map applied to the past; one window.
6. **Correction (in the report).** The four cells the registered rule marked for forward paper "lean on stocks just added to the liquid list"; with those removed from both sides a weaker stock in a strong group is 1.27x (1.09 to 1.42). This audit found the newly-liquid trap behind caution 10 and the corrections in #6, #8, #10.
7. **Files.** `design/RS_GROUP_STRENGTH_2026-11-16.md`, `design/RS_GROUP_STRENGTH_PREREG_2026-11-16.md`; `tools/research/rs_group_strength.py`, `web/tools/group_core.py` -> `design/data/rs_group_strength.json`; audit `design/data/rs_group_audit_extra.json`.

### #12 Tool signals: Mswing, MBI-EM, Reactor Scale (16 Nov)

1. **Question.** Owner: "The tool also has other things computed like Mswing, MBI/EM, reactor scale... Can't they also be leveraged?"
2. **Data.** Store 2024-12-11 to 2026-11-13; signal evenings 2025-10-15 to 2026-10-15 (247).
3. **Scoring.** Registered (md5 17d8aa10b1b320208447008f746442d0); big-move lifts against same-strength and same-volatility stocks; trade lists in net R; 39-cell many-tests family; 10-session blocks.
4. **What came out.** "None of the three, as tested here, made money as an entry, and none separated good from bad evenings as a market gate. That is UNPROVEN, not rejected." Mswing ranks much like the 63-session strength rank (correlation 0.78); against same-volatility stocks its top 10% is 0.88x. MBI-EM was RED on only 11 of 267 evenings: "too few to test (not 'no difference')". Reactor accumulation surge: 2.02x big moves the next day, 0.85x over 20 sessions. Combined look: 450 trades, -0.01R a day (-0.21 to +0.27) (JSON -0.0081). 6 of 39 cells had q 0.10 or less, 0 of them money results.
5. **Not covered.** MBI from October 2025 only; the Reactor formula recovered from text (ASK LOCAL to confirm).
6. **Correction.** After the audit the ChopScore inventory row was corrected; no rule or number changed.
7. **Files.** `design/TOOL_SIGNALS_2026-11-16.md`, `design/TOOL_SIGNALS_PREREG_2026-11-16.md`; `tools/research/tool_signals.py`, `web/tools/toolsig_core.py` -> `design/data/tool_signals.json`.

### #13 First-entry check of studies 1 and 2 (16 Nov)

1. **Question.** Did stocks in their first 20 evenings on the liquid list flatter the asymmetry map and the explosion signs? "A descriptive check, not a new study."
2. **Data.** Each study re-run through its own unchanged code and loader (the unchanged run reproduced the audited file exactly), then with newly-liquid stock-days removed from the rows and from their benchmark.
3. **Scoring.** A figure "moves materially" if a lift or rate moves by 10% of its value, an R figure by 0.05R, or it changes sign.
4. **What came out (JSON summary).** Study 1: the in-motion row (19.4% newly liquid) moves materially; "its tier falls from EDGE to LEAD"; rows passing the pre-set rule "1 with, 0 without". Accounts: LEADER_95 +70.0% to +29.6%, MOTION_20 +26.1% to +2.4%, NEARHIGH_95 -12.7% to -1.8%. Study 2: none of 9 signs moves materially; 4 of 9 lists move on their late hit rate; no list's label changes.
5. **Not covered.** Study 3 and later studies were checked by the group-strength audit instead.
6. **Consequence.** Decision on the owner's behalf (16 Nov): "the tool stops saying any setup made money"; corrections kept as a dated layer (`design/data/tier_corrections.json`).
7. **Files.** `design/FIRST_ENTRY_CHECK_STUDIES_1_2_2026-11-16.md`; `tools/research/first_entry_check_s12.py` -> `design/data/first_entry_check_s12.json`; audit `first_entry_check_s12_audit.json`.

### #14 Track record audit (16 Nov)

1. **Question.** What did the tool's own saved calls do, scored by their own rules and by one uniform rule?
2. **Data.** 3,660 calls with a plan from the frozen lane ledgers and the 8 Nov Muhurat decisions; NSE daily files to 2026-11-13 (476 sessions); calls for 2, 5 and 9 Nov.
3. **Scoring.** Uniform rule: the call's own entry, 0.40% cost, stop first on a two-sided day, the lane's exit; ranges by resampling whole stocks; under 30 calls "too few to judge".
4. **What came out (JSON counts).** "Only 33 of the 2604 frozen lane calls have closed under their own lane's rule by 2026-11-13; the 1056 Muhurat-evening plans have no machine exit. Three call days, a small early sample: not a verdict on the tool's calls." Under the uniform rule 667 closed, 2,320 still open. 69.74% of the frozen 9 Nov calls had already reached their entry on the one-hour Muhurat session.
5. **Not covered.** Any verdict; calls on one day share the market's move, so every range understates the uncertainty.
6. **Correction.** The report was frozen to `design/data/track_record_audit_2026-11-16.json` (16 Nov).
7. **Files.** `design/TRACK_RECORD_AUDIT_2026-11-16.md`; `web/tools/build_track_record.py`, `build_track_record_report.py` -> `design/data/track_record_audit_2026-11-16.json`; plan `design/TR_PATCH_PLAN_PREREG_2026-11-16.md` (a plan, not run).

### #15 Edge hunt A: is the leader portfolio repeatable? (16 Nov)

1. **Question.** Owner, 16 Nov: "You need to find me the edge..." Is buying the strongest 5% of stocks (LEADER_95) a repeatable way to make money?
2. **Data.** Signals 2025-06-17 to 2026-09-15, simulated to 2026-11-13; seasoned stocks only; Rs 1,50,000 from ten start dates.
3. **Scoring.** Registered (md5 5739e4490736ad75f3c6bf9a67910f84) with conditions C1 to C5; C3 = gain over holding every stock with a 90% range above zero (blocks of 5 sessions on the account curve).
4. **What came out (JSON).** Median start +33.9% (worst +23.9%) against +4.5% for holding every stock; all ten starts beat holding. Gain over holding at the median start +28.4%, range **-15.3% to +90.9%**: "zero is inside, so registered condition C3 fails". The best tenth of trades made Rs 1,54,423; all 219 trades together Rs 48,934. Reading: "EXPLORATORY, registered rule not passed".
5. **Not covered.** Any other window; costs above 0.20% a side.
6. **Corrections.** Edge hunt D's bonus/split loader (18 Nov) moved the worst start from +23.9% to +7.1% (median +34.8%). The long-history test (#23): median +2.9% across 11 earlier windows. The learnings report: "My 'strong candidate' of 16 Nov was wrong."
7. **Files.** `design/EDGE_HUNT_A_2026-11-16.md`, `design/EDGE_HUNT_A_PREREG_2026-11-16.md`; `tools/research/edge_hunt_a.py` -> `design/data/edge_hunt_a.json`; audit `edge_hunt_a_audit.json`. Forward accounts B6.

### #16 Edge hunt B: trading the market's reaction to results (16 Nov)

1. **Question.** Owner (16 Nov): "You need to find me the edge..." (the full sentence is in the registration). Can results filed out of hours be traded on the next day's reaction?
2. **Data.** 3,586 out-of-hours results events in seasoned liquid stocks: design 2,536 (filings 2025-04-16 to 2026-05-31), holdout filings 2026-06-11 to 2026-11-05.
3. **Scoring.** Registered (md5 2a6ffc014ef695faf0a4b70c4ee9b804); 12 fixed rules; six conditions (own range above zero, beats two controls, positive without the best stock per quarter, 60+ fills, many-tests q 0.10); 10-session blocks.
4. **What came out (JSON).** "An edge in trading results reactions is not shown here", and the report adds that this is not the same as its absence. 0 of 12 rules passed. Best: buy the day-one high, half at 3R then trail, 72 trades, +0.17R (-0.22 to +0.57) (JSON +0.1665). The same big day without results did better (+0.84R). Holdout: 23 trades, -0.26R. The reaction does carry information: a 6-10% gap kept beating the average stock, +5.21 points over 60 sessions on 86 events.
5. **Not covered.** Results content; filings during market hours; 2010 history.
6. **Correction, 16 Nov.** A gap of exactly zero was bucketed as negative (7,481 stock-days); headline numbers and verdicts unchanged.
7. **Files.** `design/EDGE_HUNT_B_2026-11-16.md`, `design/EDGE_HUNT_B_PREREG_2026-11-16.md`; `tools/research/edge_results_reaction.py`, `web/tools/results_reaction_core.py` -> `design/data/edge_results_reaction.json`. Forward lane B5.

### #17 Doubler signatures and the Cupid case (17 Nov; learnings report updated 19 Nov)

1. **Question.** Owner, 17 Nov: "write a comprehensive report building on your MD ... we have to move past traditional methods". What did stocks that doubled within 60 sessions look like on the way in, and what did the tool do with Cupid?
2. **Data.** Store 2024-12-11 to 2026-11-17; evenings 2025-06-17 to 2026-08-20 (292); 424,412 stock-evenings; 21 signs, each counted the first time in 20 sessions.
3. **Scoring.** Descriptive, no correction for many looks: doubled within 60 sessions (best close, not a trade), up 50%+, median 60-session result, tight stop hit within 10 sessions.
4. **What came out (JSON).** 151 doubling runs in 137 stocks. Any evening: 0.6 in 100 doubled. Two limit-style closes in 5 sessions: 4.3 in 100; a gap of 5%+ that held: 2.0 in 100 with a median +9.7% after 60 sessions; volume or delivery 5x usual, or average order size 2x usual: near the base rate (0.5 to 0.7 in 100). Cupid: on the leader list from 25 Jun 2025, traded ten times by the audited rule (about Rs 14,100); held from 26 Jun 2025 the price multiplied 15.55 times.
5. **Not covered.** "One 14-month stretch... evenings overlap"; Cupid's reasons are from news summaries, not filings.
6. **Corrections, 19 Nov (in the report).** Two limit-style closes bought at the next open lost (median -25.1%, #19); "holding a core helps" corrected; the slow rule's figure corrected on 21 Nov to +20.9% to +28.9%; "200 random" corrected to the 100 used in the locked-day run.
7. **Files.** `design/EDGE_REPORT_2026-11-17.md`; `tools/research/doubler_signatures.py` -> `design/data/doubler_signatures.json`; `tools/research/doublers_scan.py` -> `design/data/doublers_scan.json`.

### #18 Edge hunt C: a high-win-rate rule, and the leader rule on smaller stocks (17 Nov)

1. **Question.** Owner, 17 Nov: "I still am not find any edge, high win rate for swing trading? If nothing works for a small account figure out what would, for me?"
2. **Data.** Signals 2025-06-17 to 2026-09-15 (309 evenings), prices to 2026-11-13; unseen weeks 2026-09-16 to 2026-10-29.
3. **Scoring.** Registered (md5 9729817dcee85de1db71d3ff3d1e15ae); 18 cells (dip x filter x exit) with five conditions against a same-kind, same-volatility control; blocks of 10 evenings; 0.40% cost.
4. **What came out.** Leaders in an uptrend after a sharp dip, sold on the first bounce: 64.9% of 1,677 trades won, +0.78% a trade (+0.29 to +1.30); 3 of 18 rules passed, all on leaders. Account: median +17.1%, worst drawdown -10.6%. **Unseen weeks: 217 trades, 53.9% wins, -0.77% a trade** (JSON). At 0.50% a side the account median falls to +0.6%. Leader rule on stocks trading Rs 0.5 to 5 crore a day: lost in all ten starts (median -36.9%).
5. **Not covered.** Slower, wider rules on thin stocks.
6. **Later.** Long-history test (#23): the dip rule "does not hold": win rate 60%+ in 8 of 11 windows, but less than holding every stock in most. Forward account B7.
7. **Files.** `design/EDGE_HUNT_C_2026-11-17.md`, `design/EDGE_HUNT_C_PREREG_2026-11-17.md`; `tools/research/edge_hunt_c.py` -> `design/data/edge_hunt_c.json`.

### #19 Edge hunt D: hold the core, enter without chasing (18 Nov)

1. **Question.** Owner, 18 Nov: run three focused tests with the bonus/split loader bug fixed first, and let the paper accounts run untouched.
2. **Data.** Signals 2025-06-17 to 2026-09-15, prices to 2026-11-13; a new loader that estimates share ratios on bonus and split days.
3. **Scoring.** Registered (md5 62d2ce1480d0e42c3e21205bad1525d9, amended once before any account ran); 20 accounts (entries x exits), Rs 1,50,000, ten starts, 0.20% a side. "EXPLORATORY, on a used window."
4. **What came out.** The fixed prices moved the leader baseline's worst start from +23.9% to +7.1%: "treat any gap under about 15 points between two rows below as noise." Without Cupid the swing account's median is +19.7%, not +34.8%. Best row (dip entry, core held to two closes under the 20-session average): median +68.9%, "the most flattered number in the report". Limit orders did worse. Two limit-style closes bought next open: median -25.1%. 4 of 20 accounts passed every pre-set condition. **Unseen two months: leaders swing +1.1%, leaders core -0.3%, dip core -7.8%, gap core -5.9%; holding every stock -0.7%** (JSON: +1.09, -0.28 and -0.68).
5. **Not covered.** Any other window.
6. **Later.** The long-history test: 0 of 30 accounts hold; "holding a core beat the swing exit in 6 of 12" comparisons.
7. **Files.** `design/EDGE_HUNT_D_2026-11-18.md`, `design/EDGE_HUNT_D_PREREG_2026-11-18.md`; `tools/research/edge_hunt_d.py` -> `design/data/edge_hunt_d.json`. Forward accounts B8.

### #20 A first reason reader (18 Nov)

1. **Question.** For tonight's leaders, has anything changed at the company (orders, capacity, money raised, a stake changing hands)?
2. **Data.** Category and subject line of 1,802 tagged filings, 2026-09-12 to 2026-11-08 (the filing text is not in this copy), and 1,037 fund purchases in bulk and block deals; prices to 2026-11-17.
3. **Scoring.** A baseline tagger with 7 reasons; two descriptive splits.
4. **What came out (JSON).** 43 leaders on 2026-11-17; 16 with at least one fresh reason, 7 with two or more, 27 with none. It found Cupid's filings (12 tagged). Splits: any tagged reason before a new leader signal: only 10 signals: "Too few to print"; "Neither split can carry a conclusion."
5. **Not covered.** Whether a reason separates the Cupids from ordinary strong charts; that needs the full archive and the filing text.
6. **Correction.** None found.
7. **Files.** `design/REASON_READER_2026-11-18.md`; `tools/research/reason_reader.py` -> `design/data/reason_reader.json`. Registration shared with edge hunt D.

### #21 Edge hunt D2: a wider stop floor and a washout throttle (18 Nov)

1. **Question.** Does a stop floor of the larger of 1.0 usual daily move and 3.5% help? Does risking 0.5% normally and 1.0% on washout ("press") evenings help?
2. **Data.** As edge hunt D (used window; corrected loader); Rs 1,50,000; ten starts; 0.20% a side.
3. **Scoring.** Registered (`design/EDGE_HUNT_D2_PREREG_2026-11-18.md`); "a gap under 15 points between two medians is noise on this data".
4. **What came out (JSON).** Leaders, swing exit: median +34.8% (worst +7.1%) with the old floor, **+52.8% (worst +36.5%, drawdown -21.9%) with the wide floor**: "worth carrying into a paper account; misses the under-25 target". Leaders on a dip with the wide floor: median +70.9%, same reading. Two other accounts: "no clear effect here". The throttle: "no clear effect here" in all four accounts; a 0.5%-always row separates it from simply risking less.
5. **Not covered.** Any other window.
6. **Later.** On 2011 to 2025 (#23) a far exit price was "the one steady improvement", still below holding every stock in 5 of 11 windows. Forward accounts LEADER_WIDE and DIP_CORE20_WIDE (B8).
7. **Files.** `design/EDGE_HUNT_D2_2026-11-18.md`, `design/EDGE_HUNT_D2_PREREG_2026-11-18.md`; `tools/research/edge_hunt_d2.py` -> `design/data/edge_hunt_d2.json`.

### #22 Barrier curve: how far must the exit price be? (18 Nov)

1. **Question.** At what distance does ordinary noise stop touching the exit price, and how many later winners does a close exit throw out?
2. **Data.** Signals 2025-06-17 to 2026-09-15; corrected prices; each stock's first signal of each kind in 20 sessions; 60 sessions; 0.40% round trip.
3. **Scoring.** "Descriptive, one used window... No rule is tested."
4. **What came out (JSON).** Leaders, 579 signals, 69 later traded 50%+ higher, usual daily move 4.93%: with the exit 0.5 usual moves under the entry, 86.0 in 100 were touched within 10 sessions and 76.8 in 100 later winners were stopped first (average -0.7% a signal); at 3.0 moves, 10.5 and 8.7 (average +3.8%); with no exit price at all, +4.7% a signal. Leaders on a dip and gaps that held show the same shape. The best 5% of trades made more than an account's whole profit (leaders, swing exit: Rs 105,607 against a net Rs 35,048).
5. **Not covered.** Any test; any other window.
6. **Correction.** None found.
7. **Files.** `design/BARRIER_CURVE_2026-11-18.md`; `tools/research/barrier_curve.py` -> `design/data/barrier_curve.json`. No registration (descriptive).

### #23 The long-history test: every candidate on 2010 to 2024 (18 Nov)

1. **Question.** Owner, 18 Nov: "Can't you start doing all the work that needs machine here? I cannot access it." Do the candidates hold on years they were never chosen on?
2. **Data.** NSE daily files back to 2010, downloaded here; 11 unseen windows of 476 sessions each, 2011-09-07 to 2025-06-16; Rs 1,50,000, ten starts a window, 0.20% a side.
3. **Scoring.** Registered and committed before any old price was loaded (05d9f03). An account "holds" if it beats holding every stock in at least 9 of 11 windows (3 of 4) and its worst window is above -20%.
4. **What came out (JSON).** "Accounts that hold over the long history: 0 of 30." The leader rule: median across windows +2.9%, worst -38.4%, best +81.3%, beat holding in 4 of 11; in the studied window +34.8%. Above 95% of random-pick accounts in 2 of 11 windows (9 needed). Random picks under the same rules lost money in 8 of 11 windows: "The trade shape... is a headwind before any picking." The far exit price (2.5 usual moves) was "the one steady improvement".
5. **Not covered.** Estimated share ratios; today's futures list; the Rs 5 crore line is not inflation-adjusted; no auditor.
6. **Reading word.** The leader rule's registered reading in the JSON: holds false, failed "beats holding every stock in 3 of 4 windows" and "worst window above -20%" (see Appendix B on the report's wording).
7. **Files.** `design/EDGE_HUNT_LONG_2026-11-18.md`, `design/EDGE_HUNT_LONG_PREREG_2026-11-18.md`; `tools/research/edge_hunt_long.py` -> `design/data/edge_hunt_long.json`.

### #24 Edge hunt E: new listings (18 Nov)

1. **Question.** Owner, 18 Nov, on Kanohar Electricals (listed 16 Sep 2026, invisible to every engine that needs 63 sessions): "That's a big miss then, if it is an IPO setup".
2. **Data.** New listings aged 10 to 120 sessions trading Rs 5 crore+ a day; signals 2011-09-07 to 2025-06-16 (11 unseen windows); 1,904 base-rate signals.
3. **Scoring.** Registered before any old price was analysed; next open, 60 sessions, exit 2.5 usual moves under; 0.40%; blocks of 10 evenings. Holds only if above zero with its range, positive in two thirds of years, and above the new-listing base rate by more than its half-range.
4. **What came out (JSON).** New high after a 10-session rest: 363 signals, +4.1% (+1.4 to +6.7): "does not hold". Pullback of 15%+ that turned up: 339, +0.5% (-2.4 to +3.6): "does not hold". Break of a tight 10-session range: 550, +2.6% (+0.2 to +5.2): "does not hold". Any new listing: +2.5% a signal; a seasoned leader's first signal: +2.5%.
5. **Not covered.** Listings in a window's first 30 sessions; renamed stocks can slip through.
6. **Correction.** None found.
7. **Files.** `design/EDGE_HUNT_E_2026-11-18.md`, `design/EDGE_HUNT_E_PREREG_2026-11-18.md`; `tools/research/edge_hunt_e.py` -> `design/data/edge_hunt_e.json`.

### #25 Edge hunt F: a slow momentum portfolio, no stop-losses (18 Nov)

1. **Question.** Owner, 17 Nov: "If nothing works for a small account figure out what would, for me? Other markets, other ways of trading like systematic or quant".
2. **Data.** One continuous run 2011-02-01 to 2026-11-17, 190 monthly changes, Rs 1,50,000, whole shares, 0.20% a side; 214 liquid stocks at the start, 875 now.
3. **Scoring.** Registered before any run (`design/EDGE_HUNT_F_PREREG_2026-11-18.md`): five conditions against every liquid stock equal-weighted and against random portfolios.
4. **What came out (JSON).** Top 15 by 12-month strength (latest month left out), sold only when it leaves the top 30: **"HOLDS by all five pre-set conditions."** With the lock rule (no trade on a day pinned at its limit; "This is the figure to use"): Rs 8,215,702, **+28.9% a year against +10.9%**, worst fall **-54.9%**, worst year -21.5%, ahead in 10 of 15 full years, above 100.0% of 100 random portfolios, +23.3% without its five best stocks, +27.1% at 0.50% a side. It lost money in 7 of 16 calendar years.
5. **Not covered.** Estimated ratios; delistings not modelled; taxes; one history; no auditor.
6. **Correction, 21 Nov (#30).** "+20.9% to +28.9% a year on 2011 to 2026 prices, depending on how 13 renamed or merged holdings are treated." Figure in the registered run before the lock rule: Rs 8,304,501, worst fall -54.1%.
7. **Files.** `design/EDGE_HUNT_F_2026-11-18.md`, `design/EDGE_HUNT_F_PREREG_2026-11-18.md`; `tools/research/edge_hunt_f.py` -> `design/data/edge_hunt_f.json`. Write-up (no new study): `design/SLOW_STRENGTH_RULE_2026-11-22.md`. Forward account B9.

### #26 Edge hunt F2: is the momentum result one lucky setting? (18 Nov)

1. **Question.** Does F's result survive changing one setting at a time, and does it hold in both halves of the history?
2. **Data.** As F; with the lock rule.
3. **Scoring.** Registered (`design/EDGE_HUNT_F2_PREREG_2026-11-18.md`): 10 of 13 one-change versions must be 5 points a year ahead of every liquid stock, and both halves 5 points ahead.
4. **What came out (JSON).** Verdict **"not one lucky setting"**: 13 of 13 versions are 5+ points ahead; both halves are. Range across versions: +16.5% a year (only stocks trading Rs 50 crore+) to +30.4% (no buffer). 2011 to 2018: +18.4% a year against +5.4%; 2019 to 2026: +41.0% against +16.7%. Worst falls between -43.4% and -60.9%.
5. **Not covered.** Settings beyond one change at a time; other markets.
6. **Correction.** The renamed-holding issue (#30) applies to every version; not re-run per version.
7. **Files.** `design/EDGE_HUNT_F2_2026-11-18.md`, `design/EDGE_HUNT_F2_PREREG_2026-11-18.md`; `tools/research/edge_hunt_f2.py` -> `design/data/edge_hunt_f2.json`.

### #27 Edge hunt G: tightening ranges with drying volume (18 Nov)

1. **Question.** Owner, 18 Nov, after the Kanohar reel: "And if the tool spotted the VCP with volumes tightening".
2. **Data.** Signals 2011-09-07 to 2025-06-16 (11 unseen windows); setup = three 10-session ranges each narrower (the last at most 0.6 of the first), last 10 sessions' volume at most 0.7 of before, stock in an uptrend.
3. **Scoring.** Registered (`design/EDGE_HUNT_G_PREREG_2026-11-18.md`); next open, 60 sessions, exit 2.5 usual moves; 0.40%; same three conditions as E against a leader's first signal or any new listing.
4. **What came out (JSON).** Seasoned setup: 5,628 signals, +2.7% a signal (+1.6 to +3.9), positive in 7 of 15 years: "does not hold" (a leader's first signal: +2.5%). Seasoned breakout: 739, +3.5%: "does not hold". New-listing setup: 301, +3.9%: "does not hold". New-listing breakout: 41 signals: "too few to read". Kanohar on 2026-11-17: "The setup is not present by this rule."
5. **Not covered.** "One mechanical definition of a pattern people draw by eye."
6. **Correction.** None found.
7. **Files.** `design/EDGE_HUNT_G_2026-11-18.md`, `design/EDGE_HUNT_G_PREREG_2026-11-18.md`; `tools/research/edge_hunt_g.py` -> `design/data/edge_hunt_g.json`.

### #28 Edge hunt H: can the momentum rule's 55% fall be softened? (18 Nov)

1. **Question.** Can F's -54.9% worst fall be made shallower without giving up more than plain dilution (keeping part of the account in cash) would?
2. **Data.** As F, 2011 to 2026, lock rule, cash earning nothing.
3. **Scoring.** Registered (`design/EDGE_HUNT_H_PREREG_2026-11-18.md`): four tests, among them a worst fall no deeper than -40% and 2+ points a year above plain dilution at the same worst fall.
4. **What came out (JSON).** Seven softeners. Only FALL-BRAKE passed all four, "and only just": +22.5% a year, worst fall -39.5% (line -40.0%), +2.6 points over dilution (2.0 needed). Checked after the run: 1 of 10 nearby settings pass; a rougher calculation puts its fall at -40.3%. Honest reading: **"not shown to beat simply keeping part of the account in cash."** A steady 70/30 split: +20.7% a year, worst fall -40.9%.
5. **Not covered.** Cash earning interest (shown for information only, at 6%).
6. **Correction.** A second route caught "a fall-softening calculation that charged the first buys twice" (learnings report section 11).
7. **Files.** `design/EDGE_HUNT_H_2026-11-18.md`, `design/EDGE_HUNT_H_PREREG_2026-11-18.md`; `tools/research/edge_hunt_h.py` -> `design/data/edge_hunt_h.json`. Forward accounts B10.

### #29 Daily patterns: seven patterns, each with a measured confidence (19 Nov)

1. **Question.** Owner, 19 Nov: "I need you to still check the daily data to notice short term patterns, trends forming (accumulation, liquidity etc) and be confident about it..."
2. **Data.** Twelve slices of 309 evenings, 2011-10-10 to 2026-10-16; delivery and trade-size patterns need data from late 2019. The latest slice (from 2025-07-17) is shown apart and not graded.
3. **Scoring.** Registered (`design/DAILY_PATTERNS_PREREG_2026-11-19.md`); 20-session return from the next open minus every stock looked at that evening; no cost, no exit price: "a lean, not a trade"; grade from the range and the share of slices above zero.
4. **What came out (JSON).** Quiet accumulation "medium", +0.11% (-0.11 to +0.31); more volume on up days "medium", +0.14% (+0.01 to +0.26); bigger tickets "low", +0.12%; liquidity building "low", +0.30% (+0.08 to +0.51); trend forming "fades", -0.87%; new three-month high on heavy delivery "fades", -0.23%; dry then a surge "fades", -0.87%. None graded high. In the latest slice every pattern but one had a negative excess.
5. **Not covered.** Costs, exits, trades.
6. **Correction.** None found. The range redraws evenings one by one with 20-session outcomes (caution 9).
7. **Files.** `design/DAILY_PATTERNS_2026-11-19.md`, `design/DAILY_PATTERNS_PREREG_2026-11-19.md`; `tools/research/daily_patterns.py` -> `design/data/daily_patterns.json`.

### #30 Edge hunt F execution audit (21 Nov)

1. **Question.** An outside review of 20 Nov (saved in `design/reviews/`) said the slow rule sold stocks at a stale price while the benchmark did not. Was that so, and what did it change?
2. **Data.** As F.
3. **Scoring.** Registered before the run (md5 292ddb94d3c0a5de5bfea3e20e73d23d, commit 0a84dd1): rerun with a holding that has no opening price carried unsold until it trades; "stands" within 1.0 point of +28.9%, "changed" if it moved more and the other two conditions hold.
4. **What came out (JSON).** **"Registered reading: changed."** Rs 3,011,958, **+20.9% a year**, worst fall -47.8%, ahead in 9 of 15 years, above 100 of 100 random portfolios (their middle +8.3%, best +16.5%). 13 of 708 sales (1.84%) were booked at a last close. After the run (labelled, not registered): all 13 symbols never price again; for 10 a new symbol starts within five sessions at a similar price (for example MERCK to PGHL, GET&D to GVT&D): renames and mergers. The benchmark was on the same terms after all.
5. **Not covered.** Following a stock into its new symbol (needs a table of symbol changes, to be registered).
6. **Consequence.** The rule is quoted as +20.9% to +28.9% a year from now on; the learnings report and Step 5 were corrected.
7. **Files.** `design/EDGE_HUNT_F_EXECUTION_AUDIT_2026-11-21.md`, `design/EDGE_HUNT_F_EXECUTION_AUDIT_PREREG_2026-11-21.md`; `tools/research/edge_hunt_f_execution_audit.py` -> `design/data/edge_hunt_f_execution_audit.json`.

### #31 Edge hunt J: who is buying, why now, and the footprint (21 Nov)

1. **Question.** Do results filings, named institutional and promoter buying, or the accumulation footprint, followed from the first price a person could get, beat the average stock?
2. **Data.** Prices 2020-04-01 to 2026-11-17 (1,640 sessions); results filings from the merged results feed (8,779 events to 2024, 4,198 from 2025); named deals and insider filings 1 Jan to 8 Nov 2026 only. Design to 2024, holdout from 2025.
3. **Scoring.** Registered (md5 baf0312f5f8a825aa8249cad18809940, commit fc8ac4b); 20 sessions from the first open after the information was public, against the average liquid stock, 0.40% off; evenings redrawn one by one.
4. **What came out (JSON).** Every results filing: -0.75% and -0.94% net ("context"). Footprint before results: +0.85% (+0.40 to +1.28) to 2024, -0.08% (-0.75 to +0.66) from 2025: "not shown here". Institution net bulk/block buyer: 82 events, -1.83%: "not shown here". **Promoter market purchase filed: 127 events, +2.10% net (+0.75 to +3.43), both halves positive: "worth a forward lane".** Footprint the evening before an institution's deal: 37.1 against 24.2 in 100, lift 1.53 (1.16 to 1.91): "the footprint is a tell". Before a promoter began buying: 1.16: "not shown here". Two cells "too few to read". Report: "Nothing here is proven."
5. **Not covered.** Ten months of named data; deals carry no publication time; results have no numbers.
6. **Correction / caution.** After the run: without its five best events the promoter figure is +0.97%. The lift 1.53 and the +2.10% are on the RANGES_RESPECT_NEIGHBOURS list to be re-read with blocks.
7. **Files.** `design/EDGE_HUNT_J_2026-11-21.md`, `design/EDGE_HUNT_J_PREREG_2026-11-21.md`; `tools/research/edge_hunt_j.py` -> `design/data/edge_hunt_j.json`. The promoter lane needs a fresh insider feed (B3 holds the older PI lane).

### #32 Edge hunt K: stretch at entry and the overnight gap (21 Nov)

1. **Question.** From two owner-supplied documents: "reject any entry extended >20% above its 10-day EMA", and "0.56 of a usual move lost at the next open". Do they hold for leaders?
2. **Data.** Prices 2020-04-01 to 2026-11-17; 2,575 leader signals (2,504 with 20 sessions after); design to 2024, holdout from 2025.
3. **Scoring.** Registered (md5 09ec24a126de967f6495635b5d20414c); 20 sessions against the average stock; 200 signals needed a side; evenings redrawn one by one.
4. **What came out (JSON).** Overnight gap: +0.70% and +0.34% (0.13 and 0.06 usual moves), "about a tenth of a usual daily move, not half". Near its average against stretched: +0.98% (-0.75 to +2.69) to 2024, -2.30% (-4.20 to -0.40) from 2025: "not shown here" (the sign flipped). The documents' 20% rule: 156 and 47 extended signals: "too few to read". Headline: "Neither idea from the supplied documents is shown here."
5. **Not covered.** "A stretched stock is also a stronger stock; the comparison does not separate the two." A buyer several days after the signal.
6. **Correction.** None found.
7. **Files.** `design/EDGE_HUNT_K_2026-11-21.md`, `design/EDGE_HUNT_K_PREREG_2026-11-21.md`; `tools/research/edge_hunt_k.py` -> `design/data/edge_hunt_k.json`.

### #33 Edge hunt L: absorption days and distribution days (21 Nov)

1. **Question.** From an owner-supplied flow document: does a day of heavy delivery closing above the day's average traded price (absorption) mark a better stock, and the mirror (distribution) a worse one?
2. **Data.** Prices 2020-04-01 to 2026-11-17; design to 2024, holdout from 2025; 2026 named institutional buys for one test.
3. **Scoring.** Registered (md5 e4a908548de170e8d6dfb75b91dd22e1); 20 sessions against the average stock from the next open; 0.40% for buy signs, none for warnings; evenings redrawn one by one.
4. **What came out (JSON).** New absorption day: 8,445 / 5,238 events, -0.63% (-0.83 to -0.44) and -0.35% (-0.61 to -0.10): "the opposite is shown on history" (before cost about nothing). Absorption cluster: "not shown here". Distribution day and cluster: "not shown here". Absorption before a named institutional buy: lift 1.32 (1.17 to 1.46), short of the 1.5 set: "not shown here". On an average evening 50.9 in 100 liquid stocks had an absorption day in the last ten sessions.
5. **Not covered.** The free-float version (no share counts on file).
6. **Correction.** None found.
7. **Files.** `design/EDGE_HUNT_L_2026-11-21.md`, `design/EDGE_HUNT_L_PREREG_2026-11-21.md`; `tools/research/edge_hunt_l.py` -> `design/data/edge_hunt_l.json`.

### #34 Edge hunt M: six exit rules against the plain exit (21 Nov)

1. **Question.** The owner's late exits: does any extra reason to leave (from the supplied document and the same author's notes pasted on 21 Nov) improve the same trades?
2. **Data.** Prices 2020-04-01 to 2026-11-17; 2,431 leader trades bought at the next open (1,587 to 2024, 844 from 2025); exit price 2.0 usual moves under the entry.
3. **Scoring.** Registered (md5 a42e8e0b2ebcba280533242df85e2955); paired difference in R after 0.40% against the plain exit on the same trades; simulator checked on seven hand-made paths.
4. **What came out (JSON).** "No extra reason to leave improved these trades." Early-failure cut: -0.064R then +0.037R (sign flipped): "not shown here". Lower lows, dead after 8 sessions, climax day: within about 0.01R: "not shown here". **Two closes under the 20-session average: -0.147R (-0.217 to -0.079) and -0.106R (-0.187 to -0.022): "the opposite is shown on history".** Sell a fifth at +3R: no difference. Plain holds: to 2024 +0.091R at 20 sessions, +0.259R at 60; from 2025 at or under zero at every length.
5. **Not covered.** The owner's own trades; other entries.
6. **Correction.** None found.
7. **Files.** `design/EDGE_HUNT_M_2026-11-21.md`, `design/EDGE_HUNT_M_PREREG_2026-11-21.md`; `tools/research/edge_hunt_m.py` -> `design/data/edge_hunt_m.json`.

### #35 Edge hunt N: ratio charts (21 Nov)

1. **Question.** Owner: "Do ratio charts have any edge".
2. **Data.** Prices 2020-04-01 to 2026-11-17; ratio = a stock's adjusted close over an equal-weight line of liquid stocks; 168 industry groups (today's map); design to 2024, holdout from 2025.
3. **Scoring.** Registered (md5 7efa7760fbe65670240bfb7c05f1a031); 20 sessions from the next open against the average stock; 200 events a side needed.
4. **What came out (JSON).** Ratio at a new 250-session high, net: -0.03% (-0.50 to +0.44) and +0.33% (-0.27 to +0.90): "not shown here". Line leads the price: +0.78% to 2024, -0.96% (-1.76 to -0.17) from 2025: "not shown here", "the clearest reversal in this study". Ratio high in a group at its own ratio high, against an ordinary group: +1.40% and +1.15%, both ranges just touching zero, 165 events from 2025: "too few to read", "the one thing here worth a larger test".
5. **Not covered.** The Nifty line (an equal-weight line stands in).
6. **Correction.** None found.
7. **Files.** `design/EDGE_HUNT_N_2026-11-21.md`, `design/EDGE_HUNT_N_PREREG_2026-11-21.md`; `tools/research/edge_hunt_n.py` -> `design/data/edge_hunt_n.json`.

### #36 Situation map: where the runners came from (22 Nov)

1. **Question.** Owner, 22 Nov: "find the edge cases from within the randomness". "An exploratory map, not a pass/fail test."
2. **Data.** 2020-04-01 to 2026-11-17; 2,413 leader signals (JSON: 1,322 evenings in the window, 1,114 in its all-signals row; Appendix B); from the next open; cuts written in the script before any number was seen.
3. **Scoring.** Rose 30%+ within 60 sessions and fell 15%+, leaders against any stock; 20- and 60-session result against the average; no cost; no ranges.
4. **What came out (JSON).** Leaders: **25.8 against 15.8 in 100 rose 30% (1.63x)**, and 40.5 against 29.6 fell 15%; lift between 1.44 and 2.14 in each year 2021 to 2026. The average leader was about level (+0.22% at 60 sessions); the middle leader lost 4.11%. Lead: leaders that came after breadth had risen for five sessions did worst at 60 sessions in all three kinds of market. "No two-way cell here stands clear of" chance.
5. **Not covered.** Catalysts, named buyers, intraday data.
6. **Caution.** On the RANGES_RESPECT_NEIGHBOURS list; its each-year lift does not depend on a range.
7. **Files.** `design/SITUATION_MAP_2026-11-22.md`; `tools/research/situation_map.py` -> `design/data/situation_map.json`. No registration.

### #37 Edge hunt O: a model free to combine every measure (22 Nov)

1. **Question.** Owner, 22 Nov: "evaluate non mechanical ways ... different permutation and combinations ... liquidity, gaps, market situational awareness, institutional footprints ... which you keep testing in mechanical unidimensional ways only".
2. **Data.** 299,134 stock-evenings on 421 evenings; 38 measures together; a tree model trained on earlier years only and scored on 2023, 2024, 2025, 2026 (299 test evenings). Runner = a close 30% up before a close 15% down within 60 sessions of the next open.
3. **Scoring.** Registered (md5 987a98909708c9831fb07b377d22fe8f, commit 1de552a); the model's top 20 each evening against the 20 strongest over 63 sessions and over the year to a month ago; must lead both in 3 of 4 years with pooled ranges clear of zero.
4. **What came out (JSON).** **"Not shown that combining adds to plain strength (ahead of both strength lists in 1 of 4 test years)."** Runners in 100: model 28.8, 63-session list 28.2, slow list 30.6, any stock 16.2. Model minus slow list -1.82 (-3.04 to -0.62). The model leaned first on how much a stock moves; no footprint or gap measure was in its first twelve.
5. **Not covered.** No cost; picks overlap night to night.
6. **Fault found in its own question.** "The target '+30% before -15%' rewards jumpiness by itself"; the follow-up O2 measures the runner in each stock's own units.
7. **Files.** `design/EDGE_HUNT_O_2026-11-22.md`, `design/EDGE_HUNT_O_PREREG_2026-11-22.md`; `tools/research/edge_hunt_o.py` -> `design/data/edge_hunt_o.json`.

### #38 Edge hunt O2: the same model, runner in each stock's own units (22 Nov)

1. **Question.** With jumpiness taken out (runner = a close 6 usual moves up before 3 down, within 60 sessions), does the combination beat plain strength?
2. **Data.** As O: same 38 measures, model, seed and test years (299 test evenings).
3. **Scoring.** Registered after O's result and labelled a follow-up (md5 6be9238f4dca78f0614883cc5e87892c); same reading as O.
4. **What came out (JSON).** **"Not shown that combining adds to plain strength (ahead of both strength lists in 2 of 4 test years, where 3 were required)."** Runners in 100: model 33.9, slow list 31.1, 63-session list 25.5, any stock 26.2. Model minus slow list +2.76. Once jumpiness is out, the 63-session list is no better than any stock. The model's 20 fell first more often (44.0 in 100 against 37.5 for the slow list) and made less on average at 60 sessions (+2.1% against +5.1%). It leaned first on the market's own 20-session move.
5. **Not covered.** A second look at the same test years; no cost.
6. **Correction, 22 Nov (end of the report).** The range 1.0 to 4.55 treated evenings as independent; neighbouring evenings are correlated 0.73. In blocks of 20 evenings the range is **-1.36 to 8.41**: "the overall lead is not clear of zero: read it as unproven." "Ahead in 2 of 4 unseen years" is unchanged.
7. **Files.** `design/EDGE_HUNT_O2_2026-11-22.md`, `design/EDGE_HUNT_O2_PREREG_2026-11-22.md`; `tools/research/edge_hunt_o.py --own` -> `design/data/edge_hunt_o2.json`. Forward lane B11.

### #39 Recent IPO bases and earnings plays (22 Nov)

1. **Question.** Owner, 22 Nov: "run parallel check if recent IPO bases and earnings plays have yielded good returns, in last few weeks, or the Q3 + Nov period".
2. **Data.** NSE daily files 2024-12-11 to 2026-11-20 (481 sessions), bonus and split adjusted; windows read as 1 Oct to 20 Nov 2026 ("last few weeks"), 1 Jul to 20 Nov 2026 ("Q3 + Nov"), and January to June 2026 for comparison. Results feed to 2026-11-07 20:25.
3. **Scoring.** Definitions fixed before any outcome; entry at the next open; middle and average lead over ordinary liquid stocks at 10 and 20 sessions; runner = a close 3 usual moves above the entry within 20 sessions; no cost. "A description... nothing here is a tested rule."
4. **What came out (JSON).** IPO base breakouts: last few weeks 22 cases, of 9 with 20 sessions -12.7% middle, -9.9% average lead, 0 of 9 ahead; Q3 + Nov 54 cases, -3.8% middle, +0.5% average lead, 17 of 40 ahead; January to June 60 cases, +3.7% middle, +2.9% average lead. Lead (small counts): market state on the breakout evening; in 2026 "hurting" evenings gave -11.0% middle (17 with data). Results gap-ups of 5%+: "about ordinary"; most of a good results move was on the reaction day itself.
5. **Not covered.** Results filed after 7 Nov; November entries have fewer than 20 sessions; "store only" listings before 29 Sep 2025 are not confirmed as IPOs.
6. **Correction.** None found; a second route from raw files matched every named case.
7. **Files.** `design/RECENT_IPO_EARNINGS_CHECK_2026-11-22.md`; `tools/research/recent_ipo_earnings_check.py` -> `design/data/recent_ipo_earnings_check.json`. No registration.

### #40 Edge hunt P, part 1: the market-state lead on 2011 to 2020 (22 Nov)

1. **Question.** O2's lead: after the market line rose more than 2.76% over 20 sessions, stocks had more runners and fewer early falls. Does that repeat in 2011 to 2020?
2. **Data.** NSE files from 4 Jan 2010; 605 evenings with entries from 2011 to 2020; 177,546 stock-evenings; runner in own units as O2.
3. **Scoring.** Registered before any outcome (md5 d686c211ebd9fdfa8aa8a936b70fc549, commit f04c289); more runners in 7 of 10 years and fewer early falls in 7 of 10, for any stock and for the slow list.
4. **What came out (JSON).** **"Not shown here, for any stock and for the slow strength list."** Any stock: runners +1.70 in 100 (-0.31 to +3.81), early falls **+1.74 (-1.58 to +5.08), the opposite of the lead**. Slow list: +1.15 (-1.07 to +3.35) and +2.03 (-1.48 to +5.49). More runners in 3 of 10 years and fewer falls in 1 of 10 (any stock); 4 and 4 (slow list). "So the 2.76% rule is a 2023-2026 pattern that this decade does not repeat."
5. **Not covered.** Delivery data empty before late 2019; 2011 to 2013 keep only 20, 22 and 8 evenings; part 1 computed by one code path.
6. **Correction.** None; the range redraws evenings within each group one by one (caution 9).
7. **Files.** `design/EDGE_HUNT_P_2026-11-22.md`, `design/EDGE_HUNT_P_PREREG_2026-11-22.md`; `tools/research/edge_hunt_p.py` -> `design/data/edge_hunt_p.json` (`part1`).

### #41 Edge hunt P, part 2: the combination model on 2014 to 2020 (22 Nov)

1. **Question.** Does the O2 combination model beat both strength lists in an older decade (test years 2014 to 2020), and does it lean on the market's state first?
2. **Data.** As part 1: 177,546 stock-evenings on 605 evenings; the same 38 measures and own-unit runner (6 usual daily moves up before 3 down within 60 sessions). Delivery measures are empty before late 2019, so the model never had them in this decade.
3. **Scoring.** Registered (md5 d686c211ebd9fdfa8aa8a936b70fc549): "the combination adds something" if the model's 20 hold more runners than both strength lists in 5 or more of the 7 test years with pooled ranges clear of zero; otherwise "not shown here". A year is scored only with 50,000 training rows.
4. **What came out (JSON `part2`).** **"Not shown here"**: only 4 of the 7 years could be scored (2014 to 2016 had 10,614, 21,080 and 42,710 training rows), so 5 could not be reached. In all 4 scored years the model's 20 were ahead of both lists. Runners in 100, model / 63-session list / slow list / any stock: 2017 39.0 / 28.5 / 36.1 / 30.9; 2018 20.8 / 16.3 / 14.3 / 11.1; 2019 30.8 / 21.5 / 22.0 / 20.6; 2020 43.0 / 27.7 / 35.8 / 32.6. Pooled over 330 evenings: 33.4 / 23.5 / 27.1 / 23.9; model minus the slow list +6.33 (5.03 to 7.56), minus the 63-session list +9.92 (8.45 to 11.35). **In money it was not ahead:** the result after 60 sessions against the average stock was +2.81% for the model, +3.84% for the 63-session list and +4.51% for the slow list; early falls in 100 were 40.1 / 34.9 / 37.6. "Leans on the market first": **no**; its heaviest measure is the stock's own usual daily move (it prefers calmer stocks), the market's breadth second.
5. **Looks added after the run (labelled in the JSON, not registered).** With folds scored down to 10,000 training rows the model is ahead of both lists in 7 of 7 years (pooled 32.5 / 22.1 / 25.3). These are leads.
6. **Not covered, and cautions.** The pooled ranges redraw evenings one by one with 60-session outcomes, so they are too narrow (caution 9) and have not been re-read; the count of years ahead does not depend on them. A "runner" is counted in each stock's own usual moves, so a calm stock's runner is a smaller gain in percent: more runners did not mean more money here. One run; no separate-code recomputation of part 2.
7. **Files.** `design/EDGE_HUNT_P_2026-11-22.md`, `design/EDGE_HUNT_P_PREREG_2026-11-22.md`, `tools/research/edge_hunt_p.py`, `design/data/edge_hunt_p.json` (`part2`, `after_the_run_not_registered_small_training`). Commit 9829fa7.

### #42 Edge hunt Q: the tells before a short burst, 2 to 5 sessions (22 Nov)

1. **Question.** Owner, 22 Nov: "study other such situations which also showed some pattern in short burst type sessions 2-3 days, or other shorter timeframes ... Do the dynamic testing now to find some tells."
2. **Data.** Joined NSE store 2020-04-01 .. 2026-11-17; 951,223 stock-evenings on 1,317 evenings (13 Jul 2021 to 9 Nov 2026), every evening; edge hunt O's 38 measures plus 28 short-horizon ones (66), including results filings with exact times. Deals and insider filings are described, not modelled.
3. **Scoring, fixed before any outcome** (md5 11dffe817eaf8983937d86b4d5f7faad). Four outcomes: a close 3 usual moves up before 1.5 down within 3 sessions (the main one), the same within 2 and within 5, and a 10% day within 3. Test years 2023 to 2026, trained only on earlier evenings. The model's 20 against every stock, today's 20 biggest gainers and the 20 strongest over 63 sessions. Ranges by blocks of 10 consecutive test evenings. Reading 1 "the model finds bursts"; reading 2 "worth trading after cost" (0.40%).
4. **What came out (JSON).** Reading 1, all four outcomes: **"the model finds bursts"**, ahead of both simple lists in 4 of 4 years. Reading 2, all four: **"not shown to pay after cost"**.

| Outcome | Any stock, in 100 | Model's 20 | Today's gainers | Strongest 63 | Model's result after cost, against the average stock |
|---|---|---|---|---|---|
| Burst within 3 | 1.74 | 4.65 | 2.69 | 1.36 | -0.30% (-0.41 to -0.20); above zero in 0 of 4 years |
| Burst within 2 | 0.79 | 2.74 | 1.48 | 0.50 | -0.389% (-0.485 to -0.295) |
| Burst within 5 (held 5 sessions) | 4.42 | 9.88 | 5.69 | 4.27 | -0.06% (-0.22 to +0.10); above zero in 2 of 4 years (3 needed) |
| 10% day within 3 | 1.23 | 5.61 | 3.53 | 2.60 | -0.52% (-0.65 to -0.38) |

   Before cost the model's 20 were a little ahead of the average stock (+0.10% over 3 sessions, +0.34% over 5); the 0.40% cost is larger than that. Its picks also fell early more often (burst within 3: 15.82 early falls in 100 against 8.94 for any stock). Both simple lists lost more after cost (gainers -0.72%, strongest 63 -0.59%).
5. **Tells (found by looking at the test years: leads).** The model leaned most on the stock's usual daily move and on today's delivery against its 20-session normal. In a market that was hurting (245 evenings) its 20 came closest to even after cost: -0.08% (-0.24 to +0.11). The report lists the situations and how each faded year by year.
6. **Stated limits.** The test years were already used by O and O2; daily closes only (no exit on the jump day itself, which needs intraday data); flat 0.40% cost; four outcomes read; the report states a fault in its own burst measure (the usual move trails a stock that has just woken up, so early falls rose with bursts). Reported by its author; the headline figures above were checked against the JSON by the main session, the tells and interaction figures were not.
7. **Files.** `design/EDGE_HUNT_Q_2026-11-22.md`, `design/EDGE_HUNT_Q_PREREG_2026-11-22.md`, `tools/research/edge_hunt_q.py`, `design/data/edge_hunt_q.json`. Commit 2656789.

### #43 Edge hunt R1: the TradingView "ML composite" indicator (23 Nov)

1. **Question.** Owner, 22 Nov: "You have all this bhavcopy data, you can run the ML part, right?" The indicator (SuperTrend 10/3, 20-EMA, VWAP, 14-bar regression slope, CPR; weights moved toward each vote's accuracy) rebuilt from its published text.
2. **Data.** Every liquid NSE stock, 2011-03-01 to 2026-11-17, two slices; its own daily setting (learning 200 bars, horizon 10).
3. **Scoring.** Registered (md5 3fbe97868a63883780ca8501ccd9f63f): long only, Buy at 0.60, Sell at 0.40, next open, 0.40% cost; against equal weights, 20-EMA alone, SuperTrend alone; ranges by 60-session blocks.
4. **What came out (JSON).** Both readings **not shown here**. Learned minus equal weights: -0.006% and +0.012% a trade. Against the average stock: -0.508% (-0.577 to -0.409) in 2011-2018, -0.459% (-0.523 to -0.380) in 2019-2026. Each vote right 49.3-50.6% of the time; weights stayed 0.197-0.204. About 15 trades per stock a year; under 3 in 10 made money.
5. **Not covered.** Intraday bars (its promoted use); the closed script's exact details.
6. **Correction.** After-run check (labelled): the daily-rebalanced average line ran 3.6 points a year ahead of buy-and-hold; on that yardstick about -0.34% a trade, reading unchanged.
7. **Files.** `design/EDGE_HUNT_R_2026-11-23.md`, `design/EDGE_HUNT_R_PREREG_2026-11-23.md`, `tools/research/edge_hunt_r1.py`, `design/data/edge_hunt_r1.json`.

### #44 Edge hunt R2: the X-post checklists (23 Nov)

1. **Question.** Owner: "Also tuned to some of these photos I shared?" (section 7 shows them).
2. **Data.** O2's rows (299,134 on 421 evenings, 2020-2026) for the model; every evening 2021-2026 for the rules as written.
3. **Scoring.** Registered: 14 checklist measures added to O2's 38 (PLUS against BASE, test years 2023-2026); three rules as written (Haseeb 3Q, the quality checklist, Yash's small-account recipe) described by year and market state.
4. **What came out (JSON).** **Not shown here**: PLUS ahead of BASE in 3 of 4 years but pooled -0.2 runners in 100 (-0.9 to 0.7). Leads: early falls -1.0 in 100, 20-session result after cost +0.19 points. Rules: Haseeb 3Q 256 signals, runners 25.8 against 26.1, early falls 45.3 against 41.9; quality checklist 22 signals in six years; Yash recipe 2,469 signals, runners 24.6 against 25.4. The slow list made more money over 60 sessions (+5.11% against +2.36% for PLUS).
5. **Not covered.** Company size and free float; intraday "room left"; the posters' own stops and sizing.
6. **Correction.** None.
7. **Files.** `design/EDGE_HUNT_R2_2026-11-23.md`, `tools/research/edge_hunt_r2.py`, `design/data/edge_hunt_r2.json`.

### #45 Edge hunt F3: the slow rule after Indian tax and small-account costs (23 Nov)

1. **Question.** An owner-supplied specification: does the only surviving rule hold after tax, Rs 10,000-ticket costs and renamed stocks?
2. **Data.** Joined store 2011-02-01 to 2026-11-17; the rule, the equal-weight benchmark and 100 random portfolios.
3. **Scoring.** Registered (md5 b85613f7b859cb8b5b3fbcdd6493aacc): short-term 20.80%, long-term 13.00% above Rs 1,25,000, set-off and 8-year carry-forward, tax paid each 31 March; STT 0.10% each side, levies, Rs 16 DP charge, 0.15% slippage; delisted holdings at last close / half / zero; the specification's bars (+16% a year, 5 points over the benchmark, above 98 of 100 randoms, 10 of 13 renamed holdings joined).
4. **What came out (JSON).** **"Holds after tax and costs."** Rule +23.1% a year after tax (Rs 39,90,269; before tax +25.8%) against +9.7%; randoms' middle +6.9%; above 100 of 100. Tax Rs 4,57,681, 82.4% of gains short-term. Worst fall -56.9%; worst financial year FY2022-23 -28.7%. Delisting arms +23.3% / +23.1% / +22.7%. The engine reproduces F to the rupee with every change switched off.
5. **Not covered.** NSE's official symbol-change list (local); surcharge, basic exemption, other income; contract-note costs.
6. **Correction.** Continuity bar met at exactly 10 of 13, but by name 3 of those joins went to a different company; read honestly as "holds, continuity unsettled".
7. **Files.** `design/EDGE_HUNT_F3_2026-11-23.md`, `design/EDGE_HUNT_F3_PREREG_2026-11-23.md`, `tools/research/edge_hunt_f3_isin_tax.py`, `tools/research/indian_tax_ledger.py`, `design/data/edge_hunt_f3_isin_tax.json`.

### The forward paper ledgers and accounts (B1 to B11)

These record on evenings after their freeze and are read once, at a count set before any row existed. None has reached its count. "Paper" means no order goes to a broker. State is as of the 20 Nov 2026 session. Since 16 Nov each lane is also read on its seasoned rows only (`design/PAPER_READ_COHORTS_PREREG_2026-11-16.md`, `paper_read_cohorts.json`): a lane counts as supported only if both reads pass.

- **B1 Forward paper ledger** (frozen 12 Nov; from #5). A_CORE (first push plus a strong second day, stop at its midpoint), ENGINE_B (quiet buying near the high, stop 1.5 usual moves), AVWAP (stop at the coil low); exit at the stop or the 10th close; 0.40%. Read: "Judge at 30 closed forward trades". Forward signals 24, 10, 3; closed 2, 1, 1.
- **B2 Leader lanes of study 1** (frozen 13 Nov; from #6). LEADER_95, MOTION_20, NEARHIGH_95; next open, stop under the 3-day low, half at +3R then trail, 40 sessions. Read: at 60 closed picked trades or 200 closed, net R and net R over the same-day average stock both with ranges above zero. Closed 110, 2, 60 (picked 5, 1, 6).
- **B3 Who-is-buying lanes** (frozen 14 Nov; from #8, #9). PI (insider or promoter purchase filed in 60 sessions), PS_FII (foreign holding up quarter on quarter), PI_under5 read apart. Read at 60 closed. 0 rows: the insider feed ends 2026-11-07, shareholding 2026-10-30.
- **B4 Ride-the-wave lanes** (frozen 14 Nov; from #10). C3R_REF and COMBO_REF (references), C3R_TRAIL, C3R_TRAIL_NOTIME, COMBO_CONFIRM_TRAIL (candidates), VOL_TRAIL (control, reported only). Read on each lane's first 60 filled trades. 0 closed in every lane.
- **B5 Results-gap lane** (registered 16 Nov; from #16). RESULTS_GAP6 (gap 6%+, top-third close, 2x volume; stop at the reaction day's low; trail 3 usual moves or 20 sessions), beside GAP6_NO_RESULTS. Read at the first 30 trades. 0 rows (it takes filings after 16 Nov; the results feed ends 2026-11-07).
- **B6 Leader accounts** (registered 16 Nov; from #15). LEADER_ACCOUNT, LEADER_ACCOUNT_GATE (no new buys in a falling market), LEADER_ACCOUNT_ATR2 (stop 2 usual moves). Kill check at 26 weeks and 40 closed trades (ATR2: 30). After 3 signal evenings: -5.27%, -5.27%, -1.11%; holding every seasoned stock -0.7%.
- **B7 Leaders on a dip** (registered 17 Nov; from #18). LEADER_DIP_ACCOUNT. Kill check at 26 weeks and 100 closed. -0.88%, 0 closed.
- **B8 Core-hold accounts** (registered 18 Nov; from #19, #21). LEADER_CORE20, LEADER_WIDE, DIP_CORE20_WIDE, GAP_CORE20. Kill check at 26 weeks and 40 closed (GAP_CORE20: 30). -3.3%, -1.91%, -1.99%, 0.0%.
- **B9 MOMENTUM_15** (registered 18 Nov; from #25). F's rule with the lock rule. Kill check after 12 monthly changes ("stopped" if more than 60% under its high, or 25+ points behind every liquid stock). Not started: first change at the first month-end after 17 Nov. The execution audit notes that a held stock that changes symbol would be booked as sold at its last close.
- **B10 MOMENTUM_15_BRAKE and MOMENTUM_15_CASH70** (registered 18 Nov; from #28). Read once, after MOMENTUM_15 falls 20% and regains half, or after 36 monthly changes. Not started.
- **B11 COMBO_FORWARD_LANE** (registered 22 Nov; from #38). The frozen O2 model's 20 against the slow list's 20, own-unit runners over 60 sessions. Read once at 283 evenings (early stop at 142), range by blocks of 20 evenings (amendment). The amendment states: at a true lead of 2.76 "the chance of a range clear above zero at 283 evenings... is about 24 in 100, not 80", so "a 'not shown' at 283 evenings will mean 'this lane could not tell', not 'no lead'". Not started, 0 rows.

Files: registrations `design/PAPER_PORTFOLIOS_PREREG_2026-11-16.md` (B5, B6), `PAPER_PORTFOLIO_DIP_PREREG_2026-11-17.md`, `PAPER_PORTFOLIO_CORE_PREREG_2026-11-18.md`, `PAPER_PORTFOLIO_MOMENTUM_PREREG_2026-11-18.md`, `PAPER_PORTFOLIO_MOMENTUM_SOFT_PREREG_2026-11-18.md`, `PAPER_READ_COHORTS_PREREG_2026-11-16.md`, `COMBO_FORWARD_LANE_PREREG_2026-11-22.md` and `COMBO_FORWARD_LANE_READ_AMENDMENT_2026-11-22.md`; read rules of B1 to B4 in each file's `_meta.read_rule` and in the reports of #5, #6, #9, #10.

---

## 6. Final recommendation for SatMaps (23 Nov 2026)

What 45 studies on 15 years of NSE daily data support, and what the tool should be for a Rs 1.5 lakh account. A description of evidence and a tool plan, not advice to buy or sell anything.

1. **Stop searching daily data for an entry or exit tell.** Short-horizon rules, indicators, setups and checklists were not shown to beat holding every liquid stock after cost (#1-#24, #27, #32-#35, #37, #40-#44). Models given everything at once sort stocks a little (more runners, more bursts, every year: #38, #41, #42) but that did not turn into money after cost. More tests on the same data are now mostly noise.
2. **The one rule that held is slow.** Hold the 15 liquid stocks that rose most over the past year (leaving out the latest month), change monthly, sell only when one leaves the top 30, no stop-loss: +23.1% a year after Indian tax and costs against +9.7% (#45), with one fall of -56.9% and losing years in runs. It asks for one sitting a month and holding through a halving. Written up in `design/SLOW_STRENGTH_RULE_2026-11-22.md`; its paper account (B9) makes its first change at the end of November 2026.
3. **The biggest controllable cost is the owner's own trading.** His 420-trade broker audit: 86 late exits costing about Rs 4,381 and one unmanaged -91% position; leaks: late entries, late exits, micro-size, over-trading. The new screen **Trade › Your trades** (`#journal`, built 23 Nov) measures each leak on every trade in rupees: write a plan before, import fills after.
4. **The tool's three jobs**, everything else kept but secondary:
   - **Market state tonight** (helping / mixed / hurting; a lead for timing new buys, never a gate: #36, #39, #40).
   - **The slow list once a month** (#25, #26, #30, #45), with its after-tax figure now on Step 5, the paper accounts and LAB.
   - **Your trades against your plan** (the journal), fed by the plan step's buy price, exit price and highest acceptable fill (next build: PLAN_ROOM_AND_MAX_FILL).
5. **Keep every forward paper lane running**; they cost nothing nightly and read themselves at their registered counts (B1-B11).
6. **Reopen research only with new data:** intraday bars (the intraday gate, Phase 1 built: `design/INTRADAY_GATE_SPEC_ADAPTED_2026-11-23.md`), NSE's symbol-change list, fresh named-buyer and results feeds, contract notes. All are local-machine steps behind the owner's logins.
7. **Growing a small account fast:** at this size, money added from income moves the total more than any rule found here; the slow rule's history doubled the account in some years and halved it once. Speed beyond that comes from the owner's own execution, which the journal now measures.

## 7. The X posts the owner shared, against the evidence

Screenshots saved in `design/reviews/x_posts_2026-11-22/`. Each post describes what winners looked like; the studies ask whether the same description, applied to every stock on every evening, picked better stocks after cost.

| Post | Claim | What the studies showed |
|---|---|---|
| Haseeb Badar, rules 1-3 | Market gives permission; trade leaders near highs; only the 3Q setup | Permission: a lead, mixed (#39, #40, #45's cash version did worse). Leaders: real both ways (#36). 3Q rule as written: runners 25.8 against 26.1 in 100, more early falls (#44). |
| Haseeb Badar, who is buying | Repeated heavy days = footprint; count rupees; Rs 3 cr to 100 cr | Liquidity building +0.30% over 20 sessions, graded low (#29); absorption days not shown (#33); stocks crossing the liquidity line had already risen a median 21.3% and moved -0.7% after (caution 10). |
| Haseeb Badar, urgency and "footprint comes first" | Money against company size; volume before headlines | Company size is not in the daily file (not tested); results plus footprint failed its holdout (#31); footprint before a named institutional deal lift 1.53, a lead (#31). |
| Yash, high ADR recipe; Spitty, ADR room left | High ADR + liquidity rush + MA undercut + VCP + RHS | Recipe as written: 2,469 signals, runners 24.6 against 25.4 (#44); stretch at entry not shown (#32); tightening ranges with drying volume "does not hold" (#27). |
| Siddharth Porwal, Hiren Gabani, Kaushal Thapa | Linear, smooth, liquid, leading sector, stage 2, contraction, above EMAs | Quality checklist fired 22 times in six years (#44); calm stocks were the models' top measure but did not out-earn the slow list (#41, #42); strong group 1.07x (#11). |
| Chhirag Kedia, yay or nay at first glance | A trained eye decides in a fraction of a second | Not testable with fixed rules; the journal measures whether trades follow the plan. |
| TradingView "ML composite" indicator | AI-tuned weights, 60-77% accuracy | On NSE daily stocks each vote 49.3-50.6% right; learning added nothing; -0.46% to -0.51% a trade after cost (#43). |

What the posts leave out: stops, size, win rate, the failures. The examples are picked after the move; some link to paid sites. As discipline (trade only in a healthy market, only leaders, few names, say no fast) they fit the owner's leaks; as stock pickers they were not shown to add anything on this data.

![Haseeb Badar: rules 1-3](reviews/x_posts_2026-11-22/01_haseeb_rules_permission_universe_3q.jpg)
![Haseeb Badar: who is buying, count rupees](reviews/x_posts_2026-11-22/02_haseeb_who_is_buying_rupees.jpg)
![Haseeb Badar: urgency, footprint comes first](reviews/x_posts_2026-11-22/03_haseeb_urgency_footprint_first.jpg)
![Yash: high ADR recipe; Spitty: ADR room left](reviews/x_posts_2026-11-22/04_yash_high_adr_spitty_room_left.jpg)
![Siddharth Porwal: linear stocks](reviews/x_posts_2026-11-22/05_linear_stocks_siddharth.jpg)
![Hiren Gabani checklist; Chhirag Kedia yay or nay](reviews/x_posts_2026-11-22/06_hiren_checklist_kedia_yay_nay.jpg)
![Kaushal Thapa: quality setup checklist](reviews/x_posts_2026-11-22/07_kaushal_quality_checklist.jpg)
![ML composite indicator: its panel](reviews/x_posts_2026-11-22/08_ml_composite_indicator_panel.jpg)
![ML composite indicator: the post](reviews/x_posts_2026-11-22/09_ml_composite_indicator_post.jpg)
![ML composite indicator: on the owner's chart](reviews/x_posts_2026-11-22/10_ml_composite_indicator_owner_chart.jpg)

---

## Appendix A. Earlier studies, not done by this session and not re-read for this report

These files in `design/` predate 12 Nov 2026 and were done by other sessions on the local machine. They were not re-read for this report and nothing in it rests on them. The list is chosen by file name (study, backtest and report files); build, interface and visual reports are left out.

BACKTEST_PLAN_CHOP_2026-10-28.md, BATCH1_CATALOGUE_STUDY_2026-11.md, BATCH2_STUDY_2026-11.md, BATCH3_STUDY_2026-11.md, CANDIDATE_SETUPS_STUDY_2026-10-28.md, CATALYST_W5_STUDY_2026-11.md, LORENTZIAN_BACKTEST_RESULTS_20260920.md, PAYOFF_MODEL_STUDY_2026-10-31.md, PA_DIALS_PHASE_A_REVIEW_2026-11.md, PA_DIALS_STUDY_2026-11.md, POLYMORPHIC_AI_STUDY_2026-10-31.md, PRESENCE_PULLBACK_STUDY_2026-10-31.md, RECEIPT_S18_NET_R_EDGE_CELLS_2026-10-04.md, RECEIPT_S21_FREEZE_VALIDATION_2026-10-04.md, RECEIPT_S71_PROSPECTIVE_LEDGER_2026-10-05.md, REPORT_CALLS_2026-09-22_vs_2026-09-23.md, REPORT_CALLS_2026-09-23_vs_2026-09-24.md, REPORT_CALLS_2026-09-25_vs_2026-09-28.md, REPORT_CALLS_2026-10-01_vs_2026-10-02.md, REPORT_CALLS_2026-10-05_vs_2026-10-06.md, REPORT_CHARACTER_2026-09-26.md, REPORT_CHARACTER_V2_2026-09-26.md, REPORT_CHARACTER_V3_2026-09-26.md, REPORT_EDGE_TABLE_2026-09-26.md, REPORT_EDGE_TABLE_V2_2026-09-26.md, REPORT_EDGE_TABLE_V3_2026-09-26.md, REPORT_EDGE_TABLE_V4_2026-09-26.md, REPORT_EDGE_V3_2026-09-26.md, REPORT_G3_2026-09-26.md, REPORT_G5A_2026-09-26.md, REPORT_G5B_2026-09-26.md, REPORT_GATES_V1_2026-09-26.md, two REPORT_LORENTZIAN_* files of 20 Sep 2026 (EVAL and PART4; their full names carry the name of the tool that wrote them and are left off here), REPORT_PORTFOLIO_2026-09-26.md, REPORT_R_CLEAN_2026-09-26.md, REPORT_SLIPPAGE_LADDER_2026-09-26.md, REPORT_STOCK_DNA_2026-09-26.md, REPORT_STOCK_DNA_V2_2026-09-26.md, REPORT_STOCK_DNA_V3_2026-09-26.md, REPORT_STOP_PATH_SWEEP_2026-09-26.md, REPORT_STOP_SWEET_SPOTS_2026-09-26.md, REPORT_V05_REPLAY_20260920.md, REPORT_V10_RANGE_THRUST_20260920.md, REPORT_V11_H_EVAL_20260920.md, RESEARCH_POLYMORPHIC_EDGE_INDIA_2026-10-18.md, ROOT_CURRENT_PARTITION_REPLAY_2026-10-01.md, ROOT_NIGHT_BREADTH_ROUTE_FINDINGS_2026-10-01.md, SMC_POLY_STUDY_2026-11.md, WASHOUT_W5A_STUDY_2026-11.md.

---

## Appendix B. What could not be sourced, files left out, and where sources disagree

**Files dated 12 to 22 Nov left out of the master table, and why**

- `ASYMMETRIC_EDGE_STUDIES_2026-11-14.md`: a consolidated report of studies #6 to #13 (and later sections), not a new study. Its corrections are carried in those blocks.
- `SLOW_STRENGTH_RULE_2026-11-22.md`: a write-up of edge hunt F; TASKS.md: "No new number".
- `EDGE_REPORT_2026-11-17.md`: a learnings report; kept in the table only for its new descriptive doubler scan and the Cupid case (#17).
- `LOADER_FIX_2026-11-15.md` and `STUDY_METHOD_ADDENDUM_2026-11-16.md`: a price-loader correction and a method rule; carried as cautions 10 and 11.
- Field guides and build or interface documents, not studies: `CLOUD_DAILY_FIELD_GUIDE_2026-11-15.md`, `STOCK_AXES_FIELD_GUIDE_2026-11-15.md`, `TRACK_RECORD_FIELD_GUIDE_2026-11-16.md`, `V3_DATA_FIELD_GUIDE_2026-11-16.md`, `LAYMAN_DESIGN_V3_2026-11-16.md`, `LOCAL_CHECKLIST_2026-11-16.md`, `PAYLOAD_FRESHNESS_2026-11-15.md`, `BUILD_GRAPH_RECONCILE_2026-11-15.md`, `READER_AUDIT_TRADER_2026-11-12.md` (a screen-by-screen reading audit), `TR_PATCH_PLAN_PREREG_2026-11-16.md` (a registered plan, "Nothing is run").
- Data fetches that produced no study: the NSE results-documents fetcher (blocked here) and the BSE results fetch of 22 Nov (HTTP 403, "no data").

**Studies found beyond the list given for this report**

- #1 stalk score replay, #2 Chartink replay, #4 AVWAP contraction replay and #5 the entry and exit harness (all 12 Nov) are recorded in TASKS.md and their JSON files, with no report of their own. #1 and #2 were corrected inside `HIGH_MOVERS_STUDY_2026-11-12.md` section 2.
- The doublers scan (`design/data/doublers_scan.json`, 17 Nov) and doubler signatures were folded into #17.

**Where a report's prose and its JSON (or another source) disagree**

1. **Situation map, evenings (resolved from the script).** The report says 2,413 leader signals "on 1,322 evenings"; the JSON's `_meta.evenings` is 1,322 and its `all` row gives `evenings: 1114`. In `tools/research/situation_map.py` the first counts every evening looked at, the second the evenings that had at least one new leader signal. The report's sentence uses the first where the second is meant.
2. **Long-history test, the leader rule's verdict sentence.** The report prints "does not hold: beats holding every stock in 3 of 4 windows; worst window above -20%". The JSON shows these are the conditions that **failed** (`failed: ["beats holding every stock in 3 of 4 windows", "worst window above -20%"]`; beat holding in 4 of 11, worst window -38.35%). The prose can be misread as saying they were met.
3. **TASKS.md RANGES_RESPECT_NEIGHBOURS versus the scripts.** The entry says "every earlier study drew its range by a bootstrap over evenings with outcomes that overlap". The scripts show that the 12 to 18 Nov studies listed under caution 9 used blocks of 10 (or 5) consecutive sessions; the one-by-one bootstrap starts with daily patterns (19 Nov) and edge hunts J to P. Whether blocks of 10 are long enough for 20- to 60-session outcomes was not checked.
4. **Edge hunt P, part 2.** When this report was first written the P report said part 2 had not run. It finished the same evening (commit 9829fa7) and block #41 was then filled in from the JSON.
5. **Chartink replay, day count.** TASKS.md (12 Nov, before the audit) says 201 sessions (82 / 58 / 61); the JSON written after the audit re-run has 203 days (83 / 60 / 60). The JSON was used.
6. **Stalk replay, counts.** TASKS.md gives fires 41.7 against 34.5 in 100 and 884 listed fires (first version); the corrected JSON gives 41.6 against 34.6 and 874. The JSON was used.

No disagreement was found between the headline numbers of the other reports and their JSON files at the points checked.

**Could not be sourced**

- The owner's own words for #6 (asymmetry map), #13, #14, #19 (the registration paraphrases the owner) and #40: no quote was found in the report or in TASKS.md.
- A separate registration file for #1 to #5, #7, #8, #17, #20, #22, #36 and #39: none exists. Each was descriptive, or built before registration files became the rule; the explosion and combined-factor reports (#7, #8) call their lists and pools fixed in advance.

**Verified for this report.** The headline number of every block from #1 to #8, #10, #12 to #19 and #21 to #40 was checked against its JSON file (read-only). Blocks #9 (follow-up tests) and #11 (the group-strength lifts), the leader counts in #20, the Cupid figures in #17 and the secondary figures of #16 (the drift map) rest on the reports' prose; each of those reports says it is generated from its JSON. #41 and #42 were filled in afterwards by the main session: every figure in them was read from `design/data/edge_hunt_p.json` and `design/data/edge_hunt_q.json`.
