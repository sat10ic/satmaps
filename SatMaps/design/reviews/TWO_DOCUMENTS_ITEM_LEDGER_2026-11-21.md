# Item ledger for two owner-supplied documents (21 Nov 2026)

A reader's digest produced by a delegated reading session at the owner's request ("Use Opus to give you the detailed update"). It is model output, not a project finding: every item is a claim of the documents, not something measured here. The documents' text is saved beside this file. Decisions on each group of items are in `TASKS.md` (21 Nov, "Two documents").

Both documents are extracted and saved, and the report is below. Neither file is committed; the repo shows only these two new untracked files.

- /home/user/satmaps/SatMaps/design/reviews/INDIAN_SWING_TRADING_ALPHA_DIAGNOSTICS_2026-11-21.md
- /home/user/satmaps/SatMaps/design/reviews/ASYMMETRIC_INDIAN_EQUITY_BREAKOUT_FRAMEWORKS_2026-11-21.md

**How they were extracted.**
- I copied each upload into its own new folder under the scratchpad `docx_in/` and ran a zipfile/ElementTree script from `.../scratchpad/scripts/` with `python3 -I`.
- Inside the files there are no footnotes, endnotes, hyperlink relationships, images, comments or `docProps` metadata (so no author field). There is also no hidden-text or colour formatting.
- Headings are kept as `#` headings, lists as Markdown lists and all 14 tables as Markdown tables. Wording is unchanged. Bold and italic are not carried over.
- Each "Works cited" list was a single paragraph in the source. I split it into one line per numbered entry, with no wording change.

**Notation used below**
- Section: §0 is the untitled intro. §n.x is the x-th sub-heading of section n.
- Kind: STAT-SRC = statistic with a cited source; STAT-NS = statistic with no source; RULE = rule or setup definition; PROC = process advice; DS = data source; OPIN = opinion.
- Citation:
  - Neither text has inline citation markers. "WC#n" is **my match** of the claim to that numbered Works-cited entry, by title. It is an inference, not a link in the text.
  - "PROJ" means the figure is a restatement of SatMaps' own results with no outside source.
- Data needed:
  - OHLCV = daily open/high/low/close/volume
  - DELIV = delivery quantity and number of trades
  - RDATE = results filing dates and times
  - RNUM = results numbers
  - DEALS = bulk/block deals
  - INS = insider/promoter filings
  - SHP = quarterly shareholding
  - FLOW = FII/DII flows
  - OI = F&O open interest
  - ID = intraday or order-book data
  - IDX = index data
  - OTHER = something else, named
- D (repo coverage):
  - ER = `EDGE_REPORT_2026-11-17.md`
  - J = `EDGE_HUNT_J_2026-11-21.md`
  - DP = `DAILY_PATTERNS_2026-11-19.md`
  - FX = `EDGE_HUNT_F_EXECUTION_AUDIT_2026-11-21.md`
  - GS = `reviews/SWING_EDGE_REVIEW_GPT_SOL_2026-11-20.md`

====================================================================
**A. THE TWO DOCUMENTS**
====================================================================

**DOCUMENT 1: Indian_Swing_Trading_Alpha_Diagnostics.docx**

- **Title (first heading):** "Why Your Swing Trading Systems Keep Bleeding Alpha—and Where the Real Edge Lives in India"
- **Author/tool:** none stated, and no metadata. The zip entries are dated 2026-11-21 00:01.
  - Inference: it was written from SatMaps' own `EDGE_REPORT`. It addresses "you" and restates the project's internal numbers (0 of 487, Cupid, Edge Hunt F) almost word for word.
- **Length:** about 4,580 words of body text, 4 tables, and 47 works-cited entries.
- **Structure:**
  - §0 Intro (3 paragraphs)
  - 1. The Structural Wall Killing Daily Swing Trading in India
    - The Exact November 2026 NSE Delivery Cost Reality (cost table)
    - The Hidden Overnight and Opening-Auction Tax
  - 2. The Stop-Loss Paradox and India's Extreme Right-Tail Skewness
  - 3. Why the US Swing Playbook Fails on the NSE—and Why Choppy Markets Still Mint Doublers (US-vs-NSE table)
    - Why 2025–2026 Chopped Sideways While Pockets Doubled
    - Separating Tradable Movers From Illusionary Signals in Choppy Markets
  - 4. What Survived 16 Years of Unseen NSE Data—and the Honest Caveats
    - Independent Indian Evidence—and Four Sobering Caveats (risk-softener table)
  - 5. Where the Real Scope for Swing Trading in India Lives: A Practical Architecture
    - Pillar 1: Unblock the Fundamental "Reason Reader" (disclosure-lag table)
    - Pillar 2: Restrict Active Swing Triggers to Catalyst Gaps and Post-Washout Leaders
    - Pillar 3: Repair Execution Geometry, Liquidity Floors, and Cost Hygiene (4 numbered rules)
  - Works cited
- **Summary of its argument:**
  - The owner can pick strong stocks. What fails is the 5–20 session, tight-stop, next-open, price-only trade shape.
  - Over 5 sessions, noise swamps drift (√T argument). Indian delivery costs on ₹10–15k tickets are 0.33%–0.57% per side. Next-open fills give away about 0.56 ATR.
  - Indian returns are right-skewed (Multi-Act: 3.4% of firms made all wealth; 13 of 249 trades made 301% of profit). Tight stops cut that tail (Kaminski & Lo).
  - US playbook items fail on NSE: circuit bands, breakouts and volume surges reverse, promoter-held stocks with leakage, VCP gives no lift, and 0.5-ATR stops evict 76.8% of later winners.
  - The 2025–26 chop is attributed to FII selling absorbed by DII/SIP money. Doublers bunched after the March 2026 washout and in three industrial themes.
  - Only slow monthly momentum (Edge Hunt F) survived. It is backed by IIMA WML and Indian momentum papers. Four caveats follow: survivorship (Ranse: +4.94 pp/yr), overfitting, momentum crashes, and timing overlays doing worse than plain 70/30 cash or momentum+value blending.
  - Recommendation: add a filings "reason reader" (PEAD, catalysts) stamped by disclosure time. Keep active swings to gap-and-holds and post-washout leaders. Fix execution: no next-open chase, ₹20 cr+/day floor, 2.0–2.5 ATR or rank exits, contract-note costs, delisting audit, freeze in-sample mining.

**DOCUMENT 2: Asymmetric_Indian_Equity_Breakout_Frameworks.docx**

- **Title (first heading):** "Forensic Audit of Momentum Champions and an Asymmetric Playbook for Indian Equities"
- **Author/tool:** none stated, and no metadata. The zip entries are dated 2026-11-21 00:00.
  - The body contains the stray line "http://googleusercontent.com/visual_element_2", a placeholder for a chart that is missing.
  - Inference (Unverified): generated by a Google/Gemini-style research tool.
  - It names "SatMaps" and restates the project's figures.
- **Length:** about 8,470 words of body text, 10 tables, and 81 works-cited entries.
- **Structure:**
  - §0 Intro (3 paragraphs)
  - 1. Forensic Analysis of Market Wizards and USIC Champions
    - Championship Architecture and Verified Champion Records (7-trader table, provenance note)
    - Survivorship Bias, Selection Effects, and Regime Dependence (attrition table)
  - 2. Audit of Indian-Origin and India-Based USIC Traders (2020–2026) (table, Lokhandwala caveat)
    - Cross-Border Regulatory, Margin, and Cost Walls (4 points)
  - 3. Why Mechanical EOD Breakouts Fail on NSE While Slow Momentum and Re-Ratings Succeed
    - The Modeled US-to-India Expectancy Bridge (table, then five "features")
  - 4. Actionable Asymmetric Entry Frameworks for Indian Equities (NSE/BSE)
    - Archetype A: Catalyst Episodic Pivots (EPs) and Gap-and-Holds (catalyst-tier table)
    - Archetype B: Leader Pullbacks and Undercut-and-Reclaims (3 steps)
    - Archetype C: Post-Washout Breadth Thrusts
    - Intraday Execution Protocol: ORH vs. Closing-Hour Confirmation (execution-window table)
  - 5. Asymmetric Sizing, Scaling, and Trailing Exits to Capture Cupid-Style Multi-Baggers
    - Calibrating Initial Stops to First-Passage Barrier Physics (4 rules)
    - Portfolio-Level Drawdown Control: Honest Dilution vs. Whipsaw Filters (table)
  - 6. Early Danger Signs: Technical Failure and Exhaustion Diagnostics
    - Immediate Post-Entry Failure Signatures (Days 1–4) (5 items)
    - Mid-Trend Climax and Distribution Diagnostics (table)
  - 7. India-Specific Structural Red Flags and Live Tape-Feedback Protocols
    - India-Specific Structural Red Flags (table)
    - Market-Regime Tape-Feedback Protocol (3 steps, flow-regime table)
    - Bottom-Line Implementation Roadmap for Your SatMaps Desk (2 items)
  - Works cited
- **Summary of its argument:**
  - US champions' huge returns (Kullamägi, Luk, Kell, Minervini, Zanger, Adhikary, Gajjala, Vibha Jha) come from intraday entries with tight risk, margin/options/leveraged ETFs in bull regimes, and extreme skew. USIC itself is a survivorship filter: 83–92% of entrants show no profit.
  - Most Indian-origin winners trade US markets. The India-based one (Lokhandwala) has no public ticker audit.
  - Indian residents face LRS margin bans, an F&O loss rate of 87.7%, no naked shorts, costly MTF, and heavy delivery costs plus 20% STCG.
  - A modeled "expectancy bridge" turns +0.422R per trade (US intraday) into −0.277R (NSE EOD next-open) and −1.039R (0.5-ATR stops).
  - It then restates SatMaps' results as evidence and proposes a two-sleeve desk:
    - core: 60–70% of risk capital in the monthly Top-15 momentum rule with cash dilution
    - active sleeve: 30–40% in three archetypes (Reg-30 catalyst EPs, leader pullbacks/undercut-reclaims, post-washout thrusts), entered intraday at ORH, midday or the closing hour
  - Sleeve management: 0.50–0.75% risk, 1.0–1.5 or 2.0–2.5 ATR stops, a 15–25% trim at +3R, then a catalyst-gated 20/50-DMA trail. Add Day 1–4 failure cuts, climax signals, surveillance/pledge/IPO-unlock/MTF red flags, an index trend gate, progressive exposure and a four-quadrant FII/DII regime.

====================================================================
**B. ITEM LEDGER: DOCUMENT 1 (Alpha Diagnostics)**
====================================================================

Each item: section | quote | kind | citation | data needed | D (repo coverage).

1. §0 | "0 of 487 individual price-volume setups passed once newly-liquid stocks were excluded" | STAT-NS | PROJ | OHLCV | D: covered (ER §2: "0 of 487 setups pass").
2. §0 | "0 of 30 daily swing accounts held up across eleven unseen historical stretches from September 2011 to June 2025" | STAT-NS | PROJ | OHLCV | D: covered (ER §2b: "30 accounts: 0 hold").
3. §0 | leader account "+34.8% … +2.9% median out of sample, beating an equal-weight universe in only 4 of 11" | STAT-NS | PROJ | OHLCV | D: covered (ER §0.1).
4. §0 | "high-turnover, price-only, tight-stop, next-open swing trading (5–20 sessions) is structurally underwater on the NSE" | OPIN | – | OHLCV | D: partly (ER §0.3: "behaved like noise with a cost").
5. §0 | "151 separate doubling runs (100%+ within 60 sessions) … 137 tradeable stocks, roughly one in ten"; "median liquid NSE stock returned 0.0%"; June 2025–Aug 2026 | STAT-NS | PROJ | OHLCV | D: covered (ER §1.1, §5.7).
6. §0 | Cupid "flagging … for 262 sessions and buying it ten separate times … ₹14,100 … ₹37,500 into roughly ₹5.83 lakh (15.55x)" | STAT-NS | PROJ | OHLCV | D: covered (ER §3).
7. §0 | returns "governed by extreme right-tail skewness, steep statutory delivery friction, noisy opening auctions, static circuit bands, and short-term mean reversion" | OPIN | – | OHLCV, ID | D: partly.
8. §0 | tight stops "amputate the exact 3%–5% right tail that generates virtually all net profit" | STAT-NS | – | OHLCV | D: partly (ER §5.11: "13 of 249 trades made three times the account's whole profit").
9. §0 | pillar: "intermediate positional horizons (months) where cross-sectional momentum persists" | OPIN/PROC | – | OHLCV | D: covered (ER Edge hunt F).
10. §0 | pillar: "pairing price leadership with fundamental catalysts and … PEAD … held through 10%–15% shakeouts" | PROC | – | RNUM, RDATE | D: partly (J R0: filing alone −0.75%/−0.94% net; J Limits: "results feed has no numbers").
11. §0 | "wider structural exits (2.0–2.5 daily moves or rank-based exits)" | RULE | – | OHLCV | D: covered (ER §2b: "Exit price 2.5 moves away: positive in 8 of 11, worst -7.6%, middle +6.0%").
12. §0 | "strict liquidity floors (₹20 crore+ daily turnover)" | RULE | – | OHLCV | D: partly (ER F2: "only stocks trading Rs 50 crore+ a day, +16.5%"; the ₹20 cr floor itself is new).
13. §0 | "eliminating next-open chasing" | PROC | – | ID | D: partly (ER §2b D: resting limits did worse; ER §7b.7: intraday "Not possible here").
14. §1 | "expected directional return grows linearly with holding time (T), whereas random price noise grows with … (√T)" | OPIN (theory) | – | none | D: new.
15. §1 | "18% … alpha … 40% volatility … +0.36%, … ±5.66% … (a 52.5% chance of finishing positive)" | STAT-NS (worked example; I checked the arithmetic, it holds on 250 days) | – | none | D: new.
16. §1 | shorter holding "multiplies your annual cost hurdle linearly" | OPIN | – | – | D: partly (ER: cost "Decides everything").
17. §1.1 | "Most retail backtests assume 0.10%–0.20% per side" | STAT-NS | – | – | D: partly (ER §9: "0.20% a side is assumed").
18. §1.1 | Union Budget 2026–27 (Finance Act 2026, eff. April 1, 2026): "options-sell STT to 0.15% and futures-sell STT to 0.05%"; delivery STT "0.10% on both the buy and sell legs (0.20% round-trip)" | DS/RULE | WC#10, #11, #8 | OTHER (tax schedule) | D: new.
19. §1.1 | delivery STT "cannot be deducted … when computing capital gains tax" | RULE | – | OTHER | D: new.
20. §1.1 | stamp "0.015% on buys"; NSE transaction+IPFT "₹307 per crore, or 0.00307% each side" post-March 2026; SEBI "₹10 per crore each side"; "18% GST"; DP "₹13 + 18% GST = ₹15.34 … Zerodha … male … ₹15.05 for a female holder" | DS/RULE | WC#9, #12, #13 | OTHER (charge schedule; contract notes) | D: new (ER "Needs you: your contract notes").
21. §1.1 | spreads/impact "0.01%–0.05% in large caps, 0.05%–0.30% in midcaps, and 0.30%–3.00% in smallcaps" per "an Indian equity research guide"; "no official NSE-published smallcap spread benchmark" | STAT-SRC (blog) | WC#7 equityresearchindia.com | ID (order book) | D: new.
22. §1.1 table | statutory + DP round trip: ₹10,000 0.376%; ₹15,000 0.325%; ₹50,000 0.253%; ₹1,50,000 0.233% | STAT-NS (derived; I re-derived it and it holds) | – | OTHER (contract notes) | D: new.
23. §1.1 table | liquid midcap with 15 bps/side slippage: 0.676 / 0.625 / 0.553 / 0.533% RT | STAT-NS | – | OTHER | D: new.
24. §1.1 table | flat ₹20/order + 15 bps: 1.148 / 0.939 / 0.648 / 0.564% RT | STAT-NS | – | OTHER | D: new.
25. §1.1 table | smallcap with 35 bps/side: 1.076 / 1.025 / 0.953 / 0.933% RT | STAT-NS | – | OTHER | D: new.
26. §1.1 | "when costs rose from 0.20% to 0.50% per side, both of your daily swing candidates collapsed to roughly zero" | STAT-NS | PROJ | OHLCV | D: covered (ER §2 Cost; GS: "Median at 0.25% costs per side … −4.3%").
27. §1.1 | "0.35% to 0.55% per side is … standard live execution" | OPIN | – | OTHER (contract notes) | D: new.
28. §1.1 | "Rotating capital every 10 trading days at 0.35% per side imposes a 17.5% annual drag" | STAT-NS (arithmetic) | – | – | D: new.
29. §1.2 | "33 closed trades out of 3,660 logged calls … fills landed an average of 0.56 usual daily moves (ATR) above the stated entry" | STAT-NS | PROJ | OTHER (own calls/fills) | D: covered (ER §2; GS caveat: simulated fills, "only three dates").
30. §1.2 | "3.4% daily ATR … 1.89% per trade … (1.40% on a 2.5% ATR …; 2.24% on a 4.0% ATR midcap)" | STAT-NS (arithmetic) | – | OHLCV | D: partly.
31. §1.2 | Nifty 50 (2000–2016): "57% of opening-price return variance is pure opening noise—ranging from 27% to 95%" | STAT-SRC | WC#4 scirp 89803 | ID | D: new.
32. §1.2 | HF studies (2001–2009, 2018–2025): U-shape "peaking during the opening (09:15–09:45) and closing (15:00–15:30)"; 5-min absolute returns "0.3%–1.2% compared with 0.05%–0.10% on the S&P 500" | STAT-SRC | WC#14, #15 | ID | D: new.
33. §1.2 | US momentum "overnight CAPM alpha of +0.98% per month versus -0.02% intraday" | STAT-SRC | WC#16 "A Tug of War" | OTHER (US data). An Indian analogue needs only daily open vs close (OHLCV) | D: new.
34. §1.2 | SENSEX (1997–2021): cumulative overnight up, intraday "deeply negative"; Indian firm-level "overnight returns show short-term persistence" | STAT-SRC | WC#17 arXiv 2201.00223; WC#18 | IDX, OHLCV | D: new.
35. §1.2 | "Scanning after the 3:30 PM close and chasing the 9:15 AM open therefore forfeits overnight price discovery while paying peak opening noise" | OPIN | – | ID | D: partly (ER §6 judgement "Their entries are intraday").
36. §1.2 | SEBI: "over 70% of individual cash intraday traders lost money in FY23" | STAT-SRC | WC#19 | none (context) | D: new.
37. §1.2 | "87.7% of individual F&O traders lost money in FY26 (₹91,685 crore …)"; "99% of foreign institutional and proprietary desk profits captured by automated algorithmic entities"; "roughly 91% in year one to over 95% by year four" | STAT-SRC | WC#20, #21, #22 | none | D: new.
38. §2 | "random stock picks … lost money in 8 of 11 … leader list beat the random middle in 8 of 11" | STAT-NS | PROJ | OHLCV | D: covered (ER §5.10).
39. §2 | Kaminski and Lo (2014), JFM: under a random walk or mean reversion "imposing a stop-loss rule strictly reduces expected return"; a positive "stopping premium" only with momentum/regime switching, "primarily at longer sampling frequencies" | STAT-SRC (theory) | WC#1, #24 (#23 Scribd) | OHLCV | D: partly (ER barrier curve).
40. §2 | "daily and weekly Indian stock returns exhibit heavy noise and short-term mean reversion" | STAT-SRC? | WC#3, #25 likely | OHLCV | D: partly (DP: three patterns "fade").
41. §2 | "empirical NSE barrier curve tracks stochastic first-passage physics remarkably closely" | OPIN | – | OHLCV | D: partly (ER BARRIER_CURVE).
42. §2 | "winners … pulled back a median 9.4%"; Cupid "on 1 in 10 evenings … fell roughly 15% within the next 10 sessions" | STAT-NS | PROJ | OHLCV | D: covered (ER §5.4).
43. §2 | "A tight 5-session trailing low or 0.5-ATR stop treats a routine 10%–15% shakeout inside a 15x trend as a broken thesis" | OPIN | – | OHLCV | D: covered (ER §6b).
44. §2 | Multi-Act, "5,377 listed Indian companies from 1995 to October 2021 … only 22% beat … G-Secs … 40% delivered non-positive returns … only 15% beat the equity index … median lifetime return was just 43% against a mean of 3,276% … 187 companies (3.4%) generated 100% … top 18 firms generating over half" | STAT-SRC by name but **not in Works cited** | none | OTHER (full listed history including delisted firms) | D: new.
45. §2 | "13 of 249 trades (5.2%) produced +₹1,05,607 (301.3% of the account's ₹35,048 net profit) … remaining 236 trades lost -₹70,560" | STAT-NS | PROJ | OHLCV | D: covered (ER §2b).
46. §2 | "Any rule that prematurely ejects its top 5% outliers leaves nothing behind" | OPIN | – | – | D: covered (ER §5.11).
47. §3 table | non-F&O "2%, 5%, 10%, or 20% static daily price bands … ASM, GSM, and ±2% ESM"; F&O "flex dynamically from ±10% via 15–60 min cooling-off periods requiring ≥50 trades across 10 accounts and 3 brokers"; "explosive movers lock at upper circuit … stops fail to execute" | RULE | WC#2 groww | OTHER (band/surveillance lists), OHLCV | D: partly (ER §6: "Price limits" is "My judgement (not tested here)"; GS: "limit-style" label ≠ official band).
48. §3 table | dry-spell surge "-0.87% over 20 sessions (33.9% fell 10%+ vs. 23.4% baseline)"; 50-DMA volume cross "-0.87%"; 3-month high on heavy delivery "-0.23%" | STAT-NS | PROJ (WC#3 for the reversal claim) | OHLCV, DELIV | D: covered (DP: S1, T1, T2).
49. §3 table | "leaders nearest their 20-day high returned a median -6.0%, … furthest below it returned +39.0%" | STAT-NS | PROJ | OHLCV | D: covered (ER §6).
50. §3 table | promoters "roughly 50% … (49.3% in Nifty 500 per NSE's March 2026 Ownership Report; private promoter holdings … 41.93% in Sept 2026 per PRIME Database press reports)" | STAT-SRC | WC#33 (Univest) possibly; the NSE report is not in Doc 1's list | SHP | D: new.
51. §3 table | "Event studies find pre-announcement abnormal returns and front-running ahead of bulk deals, mergers, and bonuses" | STAT-SRC | WC#46 possibly | DEALS, OTHER (merger/bonus announcement dates), OHLCV | D: partly (J C1: footprint the evening before an institution's deal, "lift 1.53").
52. §3 table | "visible daily volume breakouts often print after informed hands have accumulated—leaving retail breakout buyers as exit liquidity" | OPIN | – | DEALS, DELIV | D: partly (J N1: following institution deals −1.83% net).
53. §3 table | "5,628 tested NSE VCP setups returned +2.71% per signal versus +2.46%" | STAT-NS | PROJ | OHLCV | D: covered (ER Edge hunt G).
54. §3 table | "Tight stops (0.5 ATR) stop out 76.8% of future +50% winners within 10 sessions" | STAT-NS | PROJ | OHLCV | D: covered (ER §2b).
55. §3 table | "smaller stocks (₹0.5–5 crore/day) lost a median -36.9% across all ten starts" | STAT-NS | PROJ | OHLCV | D: covered (ER §2).
56. §3.1 | "FIIs … short-term, positive-feedback traders … DIIs … contrarian, long-horizon stabilizers" | STAT-SRC | WC#26, #27, #28 | FLOW, IDX | D: new.
57. §3.1 | FY25–26 FIIs withdrew "₹2,64,819 crore on Ventura's tally"; "roughly ₹2.3 lakh crore across January–May 2026"; "above ₹1.2 lakh crore in March 2026 … US-Iran/Strait of Hormuz shock that knocked the Nifty 50 down 11.3%" | STAT-SRC (Ventura not in the list) | WC#29, #30, #31 | FLOW, IDX | D: new.
58. §3.1 | "Foreign ownership sank to a 14-year low of 15.57% by September 2026" | STAT-NS | WC#33? | SHP | D: new.
59. §3.1 | DIIs "₹8,43,206 crore in FY25–26 (+47% YoY)"; SIP "₹30,000–₹32,160 crore per month (official AMFI data for October 2026)" | STAT-SRC | WC#34, #35 (Vrid trackers, not AMFI) | FLOW, OTHER (AMFI) | D: new.
60. §3.2 | "Defensive Absorption" regime label | OPIN | – | FLOW | D: new.
61. §3.2 | Nifty 200 Momentum 30 "fell ~31% from its September 2024 peak to April 2025 and still sat at 86.0 on a rebased 100 scale by August 2026" | STAT-NS | WC#6 or #32 possibly | IDX | D: new.
62. §3.2 | "59 of the 151 runs launched in March 2026 alone, when just 11.8% of stocks were in uptrends" | STAT-NS | PROJ | OHLCV | D: covered (ER §5.2).
63. §3.2 | "Industrial Products (20), Electrical Equipment (14), and Industrial Manufacturing (13) producing 47 of the 151" | STAT-NS | PROJ | OHLCV, OTHER (industry map) | D: covered (ER §7.5).
64. §3.3 | "Scanning all 424,412 stock-evenings … descriptive on one 14-month stretch" | STAT-NS | PROJ | OHLCV | D: covered (ER §4).
65. §3.3 | "even the strongest signal fails nearly 96 times in 100"; "5x volume, 5x delivery, 2x order size, or 120-session highs fire thousands of times at near-random base rates" | STAT-NS | PROJ | OHLCV, DELIV | D: covered (ER §4, §5.1).
66. §3.3 | "two limit-style closes in 5 days) lost a median -25.1% … as a next-open trade because the unbuyable locked-circuit leg had already occurred" | STAT-NS | PROJ | OHLCV | D: covered (ER §2b D).
67. §3.3 | "gapping up 5%+ and holding … +9.7% typical 60-session gain with just an 8% tight-stop hit rate" | STAT-NS | PROJ | OHLCV | D: covered (ER §4).
68. §3.3 | an unclosed 5%+ gap "is usually driven by new fundamental information (earnings surprises, order wins, or corporate re-ratings)" | OPIN | – | RDATE, OTHER (announcements) | D: partly (J R0: filing alone loses).
69. §4 | "twelve slices from October 2011 to October 2026, all seven daily accumulation patterns … produced tiny pre-cost leans of +0.11% to +0.30% over 20 sessions … while three classic breakout triggers lagged" | STAT-NS | PROJ | OHLCV, DELIV | D: covered (DP). See flag C(i)-1: in DP only 4 of 7 are positive.
70. §4 | "New-listing breakouts and VCP patterns likewise failed to clear their pre-set margins" | STAT-NS | PROJ | OHLCV | D: covered (ER Edge hunt E, G).
71. §4 | Edge Hunt F rule: "top 15 liquid NSE stocks ranked by return from 12 months ago to 1 month ago … rebalancing once a month, selling only upon leaving the top 30, and using no stop-loss" | RULE | PROJ | OHLCV | D: covered (ER §2b).
72. §4 | "₹1,50,000 into ₹82,15,702 (54.77x) … +28.9% CAGR versus +10.9% … (₹7,67,101) and ₹6,25,719 for the median random portfolio" | STAT-NS | PROJ | OHLCV | D: partly. FX: "+20.9% to +28.9% a year … depending on how 13 renamed or merged holdings are treated".
73. §4 | "It beat all 200 random portfolios" | STAT-NS | PROJ | OHLCV | D: partly. ER line 14: 200 in the first run, "100 in the run with the locked-day rule, which is the run these figures come from".
74. §4 | "outperformed in 10 of 15 full years"; halves "2011–2018: +18.4% vs. +5.4%; 2019–2026: +41.0% vs. +16.7%"; "13 of 13"; "+23.3% even after deleting its five best stocks"; "+27.1% CAGR at 0.50%-per-side"; "3.0 full portfolio round-trips per year (about 92 trades/year across 15 slots; median holding period 52 sessions; 49.5% of positions profitable)" | STAT-NS | PROJ | OHLCV | D: covered (ER F, F2). FX under parity: "9 of 15 years", worst −47.8%.
75. §4.1 | IIMA library "383 monthly observations from January 1994 to December 2025 … WML, built on 12-to-2 month returns … 10.6% annualized with 24.5% volatility" | STAT-SRC (via a secondary site) | WC#6 RupeeCase | OTHER (IIMA factor series) | D: new (GS recommends comparing with the IIMA series).
76. §4.1 | Sehgal and Balakrishnan, Sehgal and Jain: "3-to-12 month price and earnings momentum profits of 1.1%–1.6% per month … underreaction to winners rather than losers" | STAT-SRC | WC#36, #37, #38 | OHLCV, RNUM | D: partly (price side covered by ER F; earnings momentum new).
77. §4.1 | "Nifty 200 Momentum 30 TRI compounded at 18.70% CAGR since its April 2005 base date (including back-calculated years; live 5-year CAGR was 11.02% vs. Nifty 200's 10.42% with a 1.19 beta)", through Aug 31 2026 | STAT-NS (no NSE factsheet in the list) | – | IDX | D: new.
78. §4.1 | "Value Research summary places … Nifty 500 Momentum 50 backtest CAGR near 25.2% since 2005" | STAT-SRC | WC#39 | IDX | D: new.
79. §4.1 caveat 1 | store "was not audited name-by-name against delisted tickers" | PROC | PROJ | OTHER (delisting list) | D: covered (ER §9; FX found 13 symbol-change/merger holdings).
80. §4.1 caveat 1 | Harjot Singh Ranse 2026: "1,437 stocks … Nifty Smallcap 250 over 2016–2025 (… 82.5% of index entrants were eventually removed) … +4.94 percentage points per year (26.17% vs. 21.23%) … 6.4-point understatement of maximum drawdown (-42.3% vs. -48.7%)" | STAT-SRC | WC#40, #41 arXiv 2603.19380 | OTHER (index constituent history + delisted prices) | D: partly (FX).
81. §4.1 caveat 1 | "mentally discount any unaudited NSE backtest by 3–5 percentage points" | PROC (extrapolation) | – | OTHER | D: partly (FX range 20.9 to 28.9 comes from symbol changes, not delistings).
82. §4.1 caveat 2 | "+34.8% collapsing to +2.9% … textbook illustration of backtest overfitting"; Bailey & López de Prado Deflated Sharpe; Harvey, Liu, Zhu "t-statistic hurdle near 3.0" | PROC/STAT-SRC | WC#42, #43 | – | D: partly (ER §9: "no correction for looking at many"; ER §11 prereg).
83. §4.1 caveat 2 | Fall Brake "passing its -40.0% cutoff at -39.5% while only 1 of 10 neighboring settings passed" vs "13 of 13" | STAT-NS | PROJ | OHLCV | D: covered (ER §11.2–3).
84. §4.1 caveat 3 | Top-15 "fell -54.9% (August 2018–March 2020), spent 504 sessions underwater, suffered 8 drawdowns of 20%+, … negative in 7 of 16 calendar years" | STAT-NS | PROJ | OHLCV | D: covered (ER Edge hunt H).
85. §4.1 caveat 3 | IIMA WML "-25.0% in May 2009 alone (while the market surged +33.6% on election results) and -52% over nine months, averaging -2.2% per month across all 82 rebound months" | STAT-SRC | WC#6 / #44 likely | OTHER (IIMA series) | D: new.
86. §4.1 caveat 3 | Nifty 200 Momentum 30 "September 2024–April 2025 slide erased 31% versus 17% for the Nifty 500" | STAT-NS | – | IDX | D: new.
87. §4.1 caveat 4 | 200-DMA breadth filter "cutting CAGR from 28.9% to 16.4% … worst drawdown to -62.1%" | STAT-NS | PROJ | OHLCV | D: covered (ER F variants).
88. §4.1 table | 70/30 "+20.7% CAGR with -40.9% max drawdown over 2011–2026" | STAT-NS | PROJ | OHLCV | D: covered (ER §0.4).
89. §4.1 table | momentum+value 50/50: "WML-HML correlation = -0.37 … retained 10.4% return (vs. 10.6%) while halving volatility (12.7% vs. 24.5%) and cutting worst 12-month loss from -44.2% to -19.9%"; caveat "pre-cost long-short" | STAT-SRC | WC#6 likely | OTHER (value metric, e.g. book-to-price, or the IIMA series) | D: new.
90. §4.1 table | "Barroso & Santa-Clara (2015) and Daniel & Moskowitz (2016) … scaling … by its own trailing realized volatility (e.g., 126-day variance)" | STAT-SRC | WC#44 (D&M only) | OHLCV | D: partly (ER H: stock-level "Size by calm … 47% to 54% falls"; portfolio-level is new).
91. §4.1 table | "Stock-level calm sizing failed in your test (47%–54% drawdowns)" | STAT-NS | PROJ | OHLCV | D: covered.
92. §5 | three mechanisms: "intermediate-horizon relative strength, filing-verified fundamental catalysts, and wide, low-turnover execution" | OPIN | – | – | D: partly.
93. §5 P1 | Cupid drivers: "70% H1 FY26 revenue growth, promoter transition, 2.5x capacity expansion, ₹127.5 crore block deal, and raised FY27 guidance" | STAT-NS | – | RNUM, DEALS, OTHER (announcements) | D: covered (ER §3, from news summaries).
94. §5 P1 | Harshita et al. (2018): Nifty 500 2002–2017, PEAD "days +2 to +64 … -2.7% … lowest surprise decile to +3.7% in the highest", robust to beta, size, valuation, illiquidity, idiosyncratic vol | STAT-SRC | WC#5, #45 | RNUM, RDATE (+ expectations or seasonal baseline) | D: partly (J R0; ER B: "Gap of 6 to 10% on results: +2.89 points"; GS §2 proposes this test).
95. §5 P1 | "Sharma and Chander did not find a broad SUE effect, and large-cap IT stocks … absorb news almost instantaneously" | STAT-SRC by name, not in the list | none | RNUM, RDATE | D: new.
96. §5 P1 | "sparse analyst coverage in Indian midcaps creates slow multi-quarter institutional re-ratings" | OPIN | – | OTHER (analyst coverage) | D: new.
97. §5 P1 | experiment: tag "earnings surprises, major order wins, capacity expansions, guidance raises, institutional block deals, and unpledged promoter buying"; hold catalyst-backed leaders as core, exit catalyst-free charts on standard rules | PROC/RULE | – | RNUM, RDATE, DEALS, INS, OTHER (announcement text) | D: partly (ER §7.1 same rule, "Blocked"; J N2 promoter buying +2.10% net, forward lane; J N1 institution deals −1.83%).
98. §5 P1 | "stamp signals by their public SEBI disclosure timestamp rather than the trade date" | PROC | – | RDATE, INS, DEALS | D: covered (J: "from the first open after the information was public"; J Limits: "Deals carry no publication time").
99. §5 P1 table | Bulk deals: "Single client trades >0.5% of total listed shares in a day"; same day | RULE | – | DEALS | D: partly (J N1).
100. §5 P1 table | Block deals: "Single trade ≥₹25 crore (eff. Dec 7, 2025) in 15-min window within ±3% reference price"; same day | RULE | – | DEALS | D: partly (J N1).
101. §5 P1 table | Substantial stake change: ">2% stake … Within 2 working days" | RULE | – | INS/OTHER (SAST filings) | D: new.
102. §5 P1 table | Insider/promoter: "Aggregate >₹10 lakh in a quarter (PIT Reg. 7) … Up to 4 trading days (2 days to firm + 2 days to exchange)" | RULE | – | INS | D: partly (J N2; J: "Promoter filings arrive after the trade").
103. §5 P1 table | Pledging: "Creation/invocation/release (Takeover Regs. 29 & 31) … Within 7 working days" | RULE | – | INS/OTHER (pledge disclosures) | D: new.
104. §5 P1 table | Shareholding: "Full promoter, FII, DII breakdown (LODR Reg. 31) … Within 21 days of quarter-end" | RULE | – | SHP | D: new (ER §7b.6: quarterly holders "still need feeds").
105. §5 P2 | "prune away … VCP coils, 5x volume spikes, 50-DMA crosses, and locked upper-circuit chases" | PROC | – | OHLCV | D: covered (ER G, §4; DP T1; ER D).
106. §5 P2 | focus on gap-and-hold "(including 6%–10% post-results gaps, which added +2.89 percentage points … in 20 sessions, and … +9.7% typical 60-day returns and an 8% tight-stop hit rate)" | RULE/STAT-NS | PROJ | OHLCV, RDATE | D: covered (ER §2, §4; gap account on paper, ER §7b.3).
107. §5 P2 | "liquid leaders emerging immediately after broad market washouts" | RULE | – | OHLCV | D: partly (ER §4: washout row +5.4%; ER D2: washout sizing "no clear effect").
108. §5 P2 | "forward hypotheses until your live paper accounts hit their 60-trade / 26-week evaluation counts" | PROC | PROJ | – | D: covered (ER §8).
109. §5 P3.1 | "Stop firing market orders into the noisy 09:15 AM opening auction … Test either late-session entry on the signal day … or … after 09:45 AM" | RULE/PROC | – | ID | D: partly (ER §7b.7: needs broker intraday data; GS §5: separate close-confirmation lanes).
110. §5 P3.2 | "at least ₹20 crore+ per day … avoiding the ₹0.5–5 crore/day tier" | RULE | – | OHLCV | D: partly (as item 12).
111. §5 P3.2 | "screening out non-F&O stocks hitting price circuits on ≥20% of days over six months and companies with >20% promoter share pledging" | RULE | – | OHLCV + OTHER (band list), INS/SHP (pledge) | D: new.
112. §5 P3.3 | monthly momentum: "exit only upon leaving the top 30 … no stop-loss"; swing stop "at least 2.0–2.5 ATR away, scaling position size down so rupee risk stays fixed … rather than … 0.5–1.0 ATR" | RULE | – | OHLCV | D: covered/partly (ER barrier; GS: "a wider stop at the same share count also increases rupee risk").
113. §5 P3.4 | "Measure true all-in round-trip friction … from your broker contract notes and require any candidate rule's expected edge to clear at least 3x realized cost" | PROC | – | OTHER (contract notes) | D: partly (ER "Needs you: your contract notes"; the 3x rule is new).
114. §5 P3.4 | audit delisted tickers point-in-time; "stop tweaking lookbacks (such as post-hoc 9-month momentum)"; "nine live paper accounts—especially the monthly Top-15, the 70/30 cash control, and the Gap-and-Hold account" as judge | PROC | PROJ | OTHER | D: covered (ER §8: nine-month "can only be judged forward"; FX "Not settled").
115. §5 closing | "slash turnover by 80%" | STAT-NS | – | – | D: new.
116. Works cited | 47 entries; no inline markers | DS | – | – | –.

====================================================================
**B. ITEM LEDGER: DOCUMENT 2 (Asymmetric Breakout Frameworks)**
====================================================================

1. §0 | champions' "three structural engines": intraday execution with ultra-tight risk; margin or options/leveraged ETFs "inside clustered high-beta bull regimes"; "a tiny handful of trades pay for 70%–80% losing rates" | OPIN/STAT-NS | – | – | D: partly (ER §6 judgement list).
2. §0 | "almost every Indian-origin trader on USIC leaderboards is a U.S. resident trading U.S. equities, U.S. equity options, or 3x leveraged U.S. ETFs" | STAT-SRC? | WC#6, #8 | OTHER (competition records) | D: partly. **GS §6 contradicts it**: Nishit Mehta "+79.1% in 2021 … +41.7% in 2022 … traded only Indian stocks"; Khandelwals "Two X Capital expressly identifies Indian equities".
3. §0 | Lokhandwala "lone prominent India-based Stock Division champion … no independent public brokerage audit of his exact ticker mix … realistic baseline expectations near 25% annually rather than 400%–500%" | STAT-SRC | WC#10, #11, #12, #25 | OTHER | D: partly (GS §6: rankings "do not establish how much … came from Indian shares").
4. §0 | "+0.422R per trade (+42.2% unleveraged annually) … flips to -0.277R per trade (-27.7% annually) … and -1.039R under tight 0.5-ATR stops" | STAT-NS (modeled) | – | – | D: new.
5. §0 | "0.63%–1.08% all-in delivery round-trip costs on ₹10,000–₹15,000 zero-brokerage tickets (up to 1.15% with ₹20/order brokerage), 0.56-ATR (~1.89% on a 3.38%-ATR midcap) … 57% opening-price noise variance, rigid 2%–20% non-F&O circuit bands" | STAT-NS (restated) | – | OTHER, ID | D: partly (0.56 covered, ER §2).
6. §0 | "SEBI's August 2026 market-wide study found 87.7% of individual F&O traders lost money in FY26 (₹91,685 crore …), with 99% … captured by automated algorithms" | STAT-SRC | WC#15, #28, #29 | none | D: new.
7. §0 | mechanism (1): early-burst entries "anchored to SEBI LODR Regulation 30 fundamental catalysts (Episodic Pivots / 5%+ gap-and-holds), leader pullbacks and undercut-reclaims into rising 10/21 EMAs, and post-washout breadth thrusts executed via Opening Range High (ORH) or closing-hour (14:45–15:25 IST) confirmation" | RULE | – | RDATE, OTHER (announcements), ID | D: partly.
8. §0 | mechanism (2): "noise-tolerant initial stops (1.0–1.5 ATR intraday or 2.0–2.5 ATR closing) with small +3R financing trims and catalyst-gated 20-DMA/50-DMA/rank-based core holds" | RULE | – | OHLCV, ID, RNUM | D: partly.
9. §0 | mechanism (3): "Day 1–4 failure bars, climax distribution signatures, NSE surveillance traps (ASM/GSM/ESM), promoter pledging, IPO/QIP supply overhangs, and live FII/DII tape-feedback rules" | RULE | – | OHLCV, OTHER, INS, FLOW | D: new.
10. §1.1 | USIC: "four distinct leaderboards … $20,000+ … $1,000,000+ in Money Manager Verified Ratings … dollar gains divided by the respective minimum"; Stock Division permits long/short stocks, ETFs, foreign equities, "full brokerage/portfolio margin", option credit spreads; excludes "futures, CFDs, and net-long options"; Enhanced Growth permits "long options and futures alongside margin" | RULE/DS | WC#9, #18 | none | D: new (GS cites the rules page).
11. §1.1 Kullamägi | "~$5k (2011) → $3.5M (Jan 2020) → $36M (Dec 2020, ~1,000%) → $105M (Nov 2021)"; "community-compiled Swedish tax summaries report +40.2M (2021), -$25.6M (2022), +$0.8M (2023)"; "$150M long exposure at $105M peak (~1.43x margin)" | STAT-SRC (weak) | WC#1, #20; book "Market Wizards: The Next Generation (2026)" | none | D: partly (GS: Swedish reporting "without auditing the full account trajectory").
12. §1.1 Kullamägi | "25%–30% (~27%) win rate; risks ≤0.5% (1% max); breakeven requires ≥2.7R avg win; 10–20R tails drive returns" | STAT-SRC (weak) | WC#1, #71 | none | D: new.
13. §1.1 Kullamägi | "3 full account blowups (2011–2013); -$60M (-57%) drawdown over ~8 months (Nov 2021–mid-2022) after violating 10/20-DMA filter" | STAT-SRC (weak) | WC#1 | none | D: new.
14. §1.1 Luk | "+283.1% (2024, 6th); +969.8% (2025, 1st — Stock Division record); +785.8% YTD (Sept 30, 2026)"; Hong Kong-based; "42% shorts"; ">50% of 2025 gains from portfolio margin (stated ~300%–400% unleveraged)" | STAT-SRC (weak) | WC#2, #21, #22 | none | D: new.
15. §1.1 Luk | "22.2% in 2025 (209/940 wins)"; "305/461 hit -1R, 211/461 stopped Day 1; 10 trades = +220R of +300R; GME = 54R" | STAT-SRC (Binance post; Reddit dataset) | WC#21, #2 | none | D: new.
16. §1.1 Luk | "Early GME blowup & 2-year drawdown (50% DD); -388.4pp drop in Dec 2025 (+1,358.2% at 11M → +969.8%); 33 consecutive losses" | STAT-SRC (weak) | WC#2 | none | D: new.
17. §1.1 Kell | "+941.1% (2020, 1st — prior Stock Division record); +335% by Oct"; Livongo, Tesla; "cash into Feb 2020 crash"; "risks ~0.5% initially; asymmetric pyramids on EMA Crossbacks"; Sept 2020 drawdown, March 2020 overtrading, mid-2022 false-breakout drawdown | STAT-NS | none clear (#73?) | none | D: new.
18. §1.1 Minervini | "+155% (1997, 1st, $250k acct); +334.8% (2021, 1st — $1M+ …; stood until Law Wai-Sum's +353.9% in 2024); only winner across both eras (24 yrs apart)"; "tight ~5% stops, trims half at 2x risk"; drawdown "not disclosed" | STAT-NS | none | none | D: new.
19. §1.1 Zanger | "$10,775 → $18M in 18 months (+164,000%, IRS/tax-receipt audited) → $42M in 23 months (1998–2000)"; "2:1 margin"; "wipeout down to $775"; "35%–40% drop on 2:1 margin leaves a trader 'close to broke'" | STAT-SRC | WC#4, #23 | none | D: new.
20. §1.1 Ryan | "Triple-digit Stock Division wins (1985–1987); Los Angeles Times reported $43k → $295k" | STAT-SRC (LA Times not in the list) | none | none | D: new.
21. §1.1 Soreide | "2019 USIC Winner … High Tight Flag (HTF) breakouts"; stats unavailable | STAT-NS | none | none | D: new.
22. §1.1 provenance note | standings from "Financial Competitions and CompleteTraderEdge"; Kullamägi from the book plus "a Reddit compilation"; Luk trade count from "a Binance Square market post", 2026 breakdown from "a Reddit community-compiled dataset" | DS (self-declared weak) | WC#1, #2, #18–21 | – | –.
23. §1.2 | "total USIC entrants expanded more than sevenfold from 96 to 712, yet 83% to 92% … failed to report a profit" | STAT-SRC | WC#18, #19 | none | D: new.
24. §1.2 table | 2022 10-month (S&P −19.4%): "8% … 26 of 316"; 2026 H1 (S&P +10.2%): "17% … 115 of 688"; 2026 9-month: "12% … 85 of 712" | STAT-SRC | WC#18, #19 | none | D: new.
25. §1.2 table | givebacks: Luk 2025 "+1,358.2% … -388.4pp"; Bob Doviak 2025 EG "+857.3% … +1,174.5% at 8 months … -317.2pp"; Leos Mikulka 2024 "+409.6% Final (3rd) … +960.4% at 11 months … -550.8pp in December"; Gowthaman Vijayan 2025 "+42.5% … +262.5% at 5 months … -220.0pp" | STAT-SRC | WC#18/#19 | none | D: new.
26. §1.2 table | vanished leaders "+431% to +2,854% Peaks": James Hatzigiannis (+584.9%, 6M 2024), Y. Chiu (+779.9%, 7M 2025), Dr. Terry Potter (+1,678.8%, 3M 2026), Tom Doub (+1,038%, 8M 2026), Omar Barkawi (+2,854%, 8M 2026) | STAT-SRC | WC#18/#19 | none | D: new.
27. §1.2 | repeatability: Luk three years; "Vibha Jha compounding four consecutive years … +155.2%, +100.4%, +69.7%, +78.2%"; Minervini 24 years apart | OPIN/STAT | WC#24 | none | D: new (see flag on the years).
28. §1.2 | Kullamägi "nine years compounding to $3.5 million, then … roughly 97% of his peak net worth during the 22-month 2020–2021 … before giving back $60 million in eight months"; Zanger "42M … on 2:1 margin" | STAT-SRC (weak) | WC#1 | none | D: new.
29. §1.2 | Luk: "portfolio margin generated more than half of his 969.8% return … short selling represented 42% of his trades and over half of his net R (23.5% win rate on shorts vs. 16.9% on longs)" | STAT-SRC (weak) | WC#2 | none | D: new.
30. §1.2 | expecting unleveraged long-only Indian delivery to replicate "is a structural category error" | OPIN | – | – | D: partly (ER §6: "Their record years were strong, broad uptrends, with borrowed money").
31. §2 table Adhikary | "+2,115.1% (2025, 1st — all-time USIC record); +1,919.5% (Sept 30, 2026, 1st)"; US equity options, EG; "Tesla & Apple"; "52% win rate, 2x profit factor; profits accrue from 4+ hr holds; wired out 1M in 2025 …; earlier $33k revenge loss (Dec 2021) & gave back full 90k run on Sept 2022 FOMC TSLA calls; 10%–15% Sept 2025 DD" | STAT-NS (no specific cite) | WC#6? | none | D: new.
32. §2 table Gajjala | "+805.1% (2023, 1st — $20k+ Stock Division)"; Dallas; low-float intraday; "H2 2023 stats: 165 trades, 28% win rate, 13% avg win vs. 4.06% avg loss … 17 consecutive losses and -44.4% single-month drawdown in June 2023 … +266.5% at 9M" | STAT-SRC | WC#8 TraderLion | none | D: partly (GS §6 Gajjala: US-listed, intraday).
33. §2 table Vibha Jha | "+155.2% (2020), +100.4% (2021, 2nd), +69.7% (2023, 2nd), +78.2% (2024) — $1M+"; "TQQQ in tax-free U.S. IRA"; "Buys TQQQ reclaiming 50-DMA/10-wk MA at Nasdaq rally turns; 6–8 core positions, 10% starter size; trims on 4–5 Nasdaq distribution days & exits below 21-EMA / 50-DMA" | STAT-SRC/RULE | WC#7, #24 | IDX (for an Indian analogue) | D: new.
34. §2 table Lokhandwala | "+447% (2022, 1st — $20k+ Stock); +500.2% (2023, 2nd …); also +145.2% (2023 Enhanced Growth)"; Gujarat, CA, SEBI-registered RA; "warns against F&O"; "Total Open Risk caps (≤3%)"; "~25%/year" | STAT-SRC/RULE | WC#10, #11, #12, #25 | none | D: partly (GS §6: same 447/500.2 figures).
35. §2 table Tanmay Khandelwal | "+129% (2023, 1st — $1M+ Stock Division)"; "exact residency & ticker mix not disclosed" | STAT-NS | none | none | D: partly (**GS contradicts**: Two X Capital identifies Indian equities; Tanmay "said his stocks belonged to the Nifty 500"; Aryan +123.5% in 2024).
36. §2 table Vijayan | "+42.5% (2025 …); +176.1% (Sept 30, 2026)" | STAT-NS | – | none | D: new.
37. §2 table others | Vikash Raniga +130.2% (2026 $1M+ EG); Deepak Uppal +259.2% (2023 Stock); Suresh Ganapathy +157.9% (2023 EG); Ashish Kumar +90.8% (2026 EG); Vishal B. Malkan +72.6% (2023 EG); Venu Ganipisetti +65.6% (2026 Stock); B.J. Patel +56.9% (2023 $1M+ Stock); "Ankur Shah / Ashva Capital LLC"; "USIC does not publish individual ticker sheets" | STAT-NS | WC#6? | none | D: new.
38. §2 caveat | Lokhandwala "first Indian to win the USIC in 2022 (+447%) … publicly praised SEBI's study … questioning how +447% was produced during the 2022 bear market" | STAT-SRC/OPIN | WC#10, #12, #25 | none | D: partly (GS).
39. §2.1.1 | LRS "$250,000 per financial year … 20% … TCS on investment remittances exceeding ₹10 lakh (exemption threshold raised from ₹7 lakh effective April 1, 2025 …)"; "Schedule FA"; "up to ₹10 lakh penalties under the Black Money Act"; RBI "prohibits LRS remittances for margins or margin calls" | RULE | WC#26, #27 | none | D: new.
40. §2.1.2 | SEBI Aug 2026: "87.7% of 87.5 lakh individual traders lost money (₹91,685 crore …; ₹1.17 lakh average loss), with options driving 92% of losses"; "99% of FPI and proprietary desk profits … algorithmic"; "~91% among first-year traders to >95% … four or more"; "just 0.5% profitable across all five years FY22–FY26 (65.6% lost every single year)"; option sellers "44% loss rate … ₹51.7 lakh" | STAT-SRC | WC#15, #28, #29 | none | D: new.
41. §2.1.2 | Finance Act 2026: "STT on options sold jumped from 0.10% to 0.15% of premium, and futures-sell STT rose from 0.02% to 0.05%"; SEBI July 2024: "over 70% of individual equity cash intraday traders lost money in FY22–23" | RULE/STAT-SRC | WC#40, #32 | none | D: new.
42. §2.1.3 | "SEBI prohibits naked short selling and restricts overnight cash short selling strictly to F&O-eligible stocks via … SLBM" | RULE | WC#33, #34, #35 | none | D: new.
43. §2.1.3 | MTF "up to 4x leverage at steep 9%–18% annualized interest"; "combined NSE/BSE MTF book hitting a record ₹1.53 lakh crore as of November 13, 2026 (two-thirds concentrated in mid- and small-caps)"; "Reuters reported on November 17, 2026 that SEBI is weighing curbs … once margin-funded holdings reach 5%–10% of a stock's free float" | STAT-SRC (Reuters not in the list) | WC#36–39 | OTHER (exchange MTF disclosures by stock) | D: new.
44. §2.1.4 | delivery costs restated: "0.10% STT … non-deductible", "0.015%", "0.00307% … (effective March 1, 2026)", "0.0001%", "18% GST", "₹15.34 … (Zerodha male …; ₹15.05 female)", "20% … STCG … under 12 months (12.5% LTCG above ₹1.25 lakh …)"; spreads "0.05%–0.30% in midcaps and 0.30%–3.00% in smallcaps"; "0.63% to 1.08% … up to 1.15%" | RULE/STAT-SRC | WC#30, #31, #40–44 | OTHER (contract notes) | D: new (taxes not modelled: FX "Taxes and market impact are not modelled").
45. §3 | restated: "0 of 487 … newly-liquid stocks (which had already rallied a median 21.3% and subsequently fell 0.7%)"; "0 of 30"; "+34.8% … +2.9% median … (-38.4% worst) … 4 of 11"; random "lost money in 8 of 11" | STAT-NS | PROJ | OHLCV | D: covered (ER §2, §2b).
46. §3.1 | bridge assumptions: "27% win rate … +4.5R gross average winner on a 0.5% equity risk budget (shifting to a 40% win rate and +3.2R … core-hold)"; "Friction in R = (RT Cost + Entry Slippage) / Stop Width"; "0.70% RT"; "0.56 ATR (modeled as 1.89% on a typical 3.38%-ATR NSE midcap)" | RULE (model) | – | – | D: new.
47. §3.1 table | US Intraday ORH (1.5x margin, 5.5R): stop 2.0%; 0.10R; +0.660R; breakeven 3.06R; size 37.5%; +123.8% pre-tax | STAT-NS (modeled) | – | – | D: new.
48. §3.1 table | US Intraday ORH (1x, 4.5R): 3.0%; 0.06R; +0.422R; 2.94R; 16.7%; +42.2% | STAT-NS | – | – | D: new.
49. §3.1 table | NSE Catalyst Core-Hold (40% WR, 3.2R, 50 trades): 6.8% (2.0 ATR); 0.13R; +0.548R; 1.83R; 11.0%; +20.5% / +16.4% | STAT-NS | – | – | D: new.
50. §3.1 table | NSE Intraday ORH / 3:15 PM (27% WR, 100 trades): 3.4% (1.0 ATR); 0.26R; +0.220R; 3.68R; 14.7%; +11.0% / +8.8% | STAT-NS | – | – | D: new.
51. §3.1 table | NSE Delivery EOD Next-Open (27% WR, 200 trades): 3.4%; 0.76R; −0.277R; 5.53R; 14.7%; −27.7% / −27.7% | STAT-NS | – | – | D: new.
52. §3.1 table | NSE Delivery Tight 0.5 ATR: 1.7%; 1.52R; −1.039R; 8.35R; 29.4%; −103.9% / −103.9% | STAT-NS | – | – | D: new.
53. §3.1 note | "modeled arithmetic stress-test projections … not historical backtest realizations"; NSE rows apply 20% STCG | PROC | – | – | –.
54. §3 feature 1 | "57% of opening-price return variance … (ranging from 27% to 95%)"; "NSE 500 stocks document persistent short-horizon overreaction and 10-day return reversals" | STAT-SRC | WC#14, #46 (#45) | ID, OHLCV | D: new (the reversal claim is partly covered by DP).
55. §3 feature 1 | restated: dry-spell "-0.87% … (33.9% … vs. 23.4%)", 50-DMA "-0.87%", 3-month high "-0.23%"; VCP "5,628 … +2.71% versus +2.46%" | STAT-NS | PROJ | OHLCV, DELIV | D: covered (DP; ER G).
56. §3 feature 2 | F&O "±10% dynamic price bands that flex in stepped ±5%/±3%/±2% increments after 15–60 minute cooling-off periods (requiring ≥50 trades across 10 accounts and 3 brokers, with sliding opposite bands automatically canceling stale orders)"; non-F&O "2%, 5%, 10%, or 20%" | RULE | WC#13, #47, #48, #49 | OTHER (band lists) | D: partly (ER §6 judgement).
57. §3 feature 2 | "two limit-style closes in 5 sessions, 4.3% doubling rate … -25.1% median loss when traded at the next open" | STAT-NS | PROJ | OHLCV | D: covered (ER §4, §2b).
58. §3 feature 3 | "promoters hold 50% … (49.3% in Nifty 500) … 41.93% in September 2026" | STAT-SRC | WC#50 (NSE report), #51 | SHP | D: new.
59. §3 feature 3 | front-running "ahead of NSE bulk deals, corporate mergers (beginning up to a month prior and intensifying in the final 10 days), and bonus announcements (peaking on day 0 before turning significantly negative by Day +4 to Day +7)" | STAT-SRC | WC#52, #53, #54 | DEALS, OTHER (merger/bonus dates), OHLCV | D: partly (J C1 "lift 1.53" before institution deals).
60. §3 feature 4 | Multi-Act restated ("5,377 … 22% … 40% … 43% … 3,276% … 187 companies (3.4%)") | STAT-SRC by name, not in the list | none | OTHER | D: new.
61. §3 feature 4 | restated "13 of 249 … ₹1,05,607 (301.3% of the ₹35,048 …) … ₹70,560"; Cupid "262 sessions … 15.55x (… ₹37,500 into ~₹5.83 lakh from June 26, 2025 to November 13, 2026) … 5-session trailing low and 40-day cap … ₹14,100 across ten" | STAT-NS | PROJ | OHLCV | D: covered (ER §2b, §3).
62. §3 feature 5 | restated Edge Hunt F: "₹1.50 lakh into ₹82.16 lakh (+28.9% CAGR vs. +10.9%) … all 200 random portfolios and 13 of 13 … +27.1% … 3.0 … (92 trades/year; median hold 52 sessions)"; IIMA "10.6%"; Sehgal and Balakrishnan "1.1%–1.6% per month"; survivorship "discount … by 3–5 percentage points … Ranse … +4.94pp … 1,437 stocks" | STAT-NS/STAT-SRC | PROJ; WC#55–59 | OHLCV, OTHER | D: partly (FX range +20.9% to +28.9%; ER: 100 random in the cited run).
63. §4 | Luk 2026 long book: "horizontal base breakouts accounted for just 2.3% of entries … pullbacks to rising 9/21 EMAs and Anchored VWAP (65.9%), intraday undercut-and-reclaims (21.2%), and catalyst gap-ups/Episodic Pivots (10.6%)" | STAT-SRC (Reddit) | WC#2 | none | D: new.
64. §4 | "strict ₹20 crore+ average daily traded value (ADTV) liquidity floor (where midcap spreads remain roughly 0.05%–0.30% …)"; "₹0.5–5 crore/day … -36.9% across all ten starts" | RULE | PROJ | OHLCV | D: partly (ER §2; ER F2).
65. §4A | gap-and-hold "+9.7% median 60-session gain vs. -2.3% baseline … 8% tight-stop hit rate (vs. 70% baseline)"; "6%–10% post-results gaps … +2.89 percentage points over 20 sessions" | STAT-NS | PROJ | OHLCV, RDATE | D: covered (ER §4, §2).
66. §4A | Harshita et al. (2018) restated, with controls "beta, size, P/B, illiquidity, and idiosyncratic volatility"; Sharma and Chander; large-cap IT | STAT-SRC | WC#60, #61 | RNUM, RDATE | D: partly (as Doc 1 item 94).
67. §4A | Cupid's "six public catalysts: 70% H1 FY26 revenue surge, promoter transition, 2.5x capacity expansion, Gulf investment, ₹127.5 crore block deal, and raised FY27 guidance" | STAT-NS | – | RNUM, DEALS, OTHER | D: covered (ER §3 lists these plus "a 4:1 bonus in March 2026").
68. §4A | LODR Reg 30 materiality: "lower of 2% consolidated turnover, 2% consolidated net worth, or 5% of 3-year average absolute PAT"; clocks "30 minutes post-board meeting [3 hours if ending after trading hours], 12 hours for internal events …, 24 hours for external notices" | RULE | WC#16, #63, #64 | RDATE, RNUM, OTHER (announcement timestamps) | D: new.
69. §4A table, Tier 1 earnings | "Quarterly results surprise (EPS/sales acceleration ≥25%–35% YoY) or explicit upward FY revenue/margin guidance revision"; "30 min (or 3 hr after-hours)"; "Opens +5% to +12% (not locked upper circuit), ideally emerging from a quiet/neglected base rather than an already-extended parabolic run" | RULE | – | RNUM, RDATE, OHLCV | D: partly (J R0 filing alone; ER B; GS §2 proposes a results-numbers test; J Limits: numbers not in the feed).
70. §4A table, Tier 1 orders/capex/control | "Regulation 30 Para A/B filing of major order wins, 2x+ capacity expansion, or strategic promoter/management change"; "Within 12 hours"; "Projected daily volume ≥3x 20-day average; must hold above opening-hour VWAP and close in top 35% of daily range" | RULE | – | OTHER (announcement text), ID, OHLCV | D: new (ER §7b.1: reason reader "Blocked").
71. §4A table, Tier 2 sponsorship | "Same-day Block Deal (≥₹25 crore, eff. Dec 7, 2025, within ±3% window) or Bulk Deal (>0.5% listed shares) by named mutual funds/AIFs/marquee funds; >2% stake buy"; "Same evening (Bulk/Block); 2 working days (>2% stake)"; "Deploy as a core-hold promotion tag rather than a blind chase … NSE pre-deal front-running documented by Rajvanshi (2021)" | RULE | WC#52 | DEALS, INS | D: partly (J N1: "-1.83% net over 82 events"; N3 "+4.85% … on 29 events … too few to read"; C1 lift 1.53).
72. §4A table, Disqualified | "Standalone bonus/split announcements without earnings inflection, unverified media rumors, or unexplained volume spikes without Reg. 30 filings"; "24-hr rumor verification duty for Top 250"; bonus "pre-event run-ups followed by statistically significant negative returns by Day +4 to Day +7" | RULE | WC#54 | OTHER (corporate-action dates), OHLCV | D: new.
73. §4B | "nearest their 20-day high … -6.0% … furthest below … +39.0%; buying leaders on a dip won 64.9% of 1,677 trades and finished positive in 9 of 11 … beating equal-weight in 5 of 11" | STAT-NS | PROJ | OHLCV | D: covered (ER §2, §6).
74. §4B.1 | universe "Top 15–30 liquid NSE leaders (6M–12M relative strength, ADTV ≥₹20 crore, ideally inside a leading sector theme … Industrial Products, Electrical Equipment, Industrial Manufacturing—which generated 47 of 151 doubling runs and lifted doubling odds from 2.1% to 2.9%)" | RULE | PROJ | OHLCV, OTHER (industry map) | D: partly (ER §7.5; ER §7b.5 themes "Not tested further"; group strength 1.07x).
75. §4B.2 | "orderly 3-to-10 session pullback or tight inside-day contraction on declining volume back into the rising 10-day EMA, 21-day EMA, or Anchored VWAP from the prior catalyst gap/swing low"; "reject any entry extended >20% above its 10-day EMA" | RULE | – | OHLCV | D: partly (ER Edge hunt C dip leaders; GS: "Not a proven standalone trade rule").
76. §4B.3 | undercut-and-reclaim: "flushes intraday below a prior 3-to-5 day swing low or the 21-EMA … reclaims that level plus intraday VWAP on rising volume", or "breaks above the prior session's high or a tight downward micro-trendline ('Wedge Pop')"; "5%–10% below the crowded headline breakout" | RULE | – | ID, OHLCV | D: new.
77. §4C | "59 of 151 … March 2026 … uptrend breadth troughed at 11.8% amid the ₹1.2 lakh crore FII / Strait of Hormuz shock" | STAT-NS | PROJ (FII figure unsourced) | OHLCV, FLOW | D: covered (ER §5.2).
78. §4C | "+10% burst on 3x volume flipped from a -2.7% loser … into a +5.4% median 60-session winner with just a 10% tight-stop hit rate"; "blindly increasing position sizing after every washout showed no clear backtest lift across SatMaps' four daily accounts" | STAT-NS | PROJ | OHLCV | D: covered (ER §4; ER §7b.4).
79. §4C | "after breadth dips below 15%, an explosive V-bottom … roughly 200 liquid stocks surge +30%+ within 17 sessions … January 2026 (60 stocks) and October 23, 2026 (12.4% breadth; 40 stocks …)"; first green-lights deployment, second caps exposure | RULE | PROJ | OHLCV | D: partly (counts covered by ER §7.4; the "<15%" trigger and the deployment rule are new and untested).
80. §4.4 | "NIFTY 50 Relative Volatility Index (RVI) peaks at 1.00 during 09:15–09:30 IST … drops to 0.52–0.59 during the midday calm (11:00–13:00 IST), and rebounds to 0.95–1.05 during closing-hour … (14:45–15:30 IST)"; "NSE's official closing price calculated as the last 30-minute VWAP"; "500 liquid NSE stocks (2001–2009) … 0.3%–1.2% versus 0.05%–0.10% on the S&P 500" | STAT-SRC | WC#66, #68 | ID | D: new.
81. §4.4 | "http://googleusercontent.com/visual_element_2" (placeholder, no chart) | – | – | – | –.
82. §4.4 table, ORH 09:20–09:45 | for Tier-1 EPs and thrusts: "Wait out the 09:00–09:15 pre-open auction and first 5–15 min bar; enter only on a clean break above the 5-min or 15-min Opening Range High (ORH) on expanding volume, with Day's Low stop ≤1.0–1.5 ATR. Circuit Guardrail: Skip if price sits within 2% of a static 5%–10% upper circuit band" | RULE | WC#67 | ID, OTHER (band list) | D: new (ER §7b.7).
83. §4.4 table, midday 10:30–13:30 | "Adapts Oliver Kell's 65-minute higher-low rule … lowest-volatility window (RVI 0.52–0.64), then enter as price prints a higher low above VWAP and reclaims the morning pivot" | RULE | – | ID | D: new.
84. §4.4 table, closing 14:45–15:25 | "Enter during the final 30–45 minutes only if price holds above intraday VWAP and trades in the top 30% of its daily range"; claimed "capturing overnight momentum drift and avoiding tomorrow's noisy open" | RULE | – | ID (the top-30%-of-range part can be approximated from OHLCV) | D: partly (GS §5: "Test close-confirmation versus next-session high-break entries in separate lanes").
85. §5 | Kaminski and Lo (2014) restated | STAT-SRC | WC#69, #70 | OHLCV | D: partly.
86. §5.1 | "579 NSE leader signals, … 0.5 ATR … 86.0% … 76.8% of stocks that subsequently rallied +50% … 2.5 ATR cut … to 16.8% overall and 14.5% on future +50% winners, lifting average 10-session expectancy from -0.7% to +3.1% … 8 of 11 unseen … (worst stretch -7.6%)" | STAT-NS | PROJ | OHLCV | D: covered (ER §2b).
87. §5.1 | "50,000-path fat-tailed Monte Carlo … (Student-t with df=5, ATR = 1.35σ ≈ 3.38%) tracks this empirical barrier curve closely"; "10,000-trade, 120-session Monte Carlo … (65% noise, 25% moderate winners, 8% doublers, 2% Cupid-class re-raters) … dramatically widens multi-bagger capture"; no results given | STAT-NS | none | none | D: new.
88. §5.1 | "core-hold rule blindly to every price-only EOD leader beat quick exits in only 6 of 12 historical comparisons by a few points" | STAT-NS | PROJ | OHLCV | D: covered (ER §1.4 correction).
89. §5.1 rule 1 | "Fix rupee risk per trade at 0.50%–0.75% … capping any single overnight position at 15%–20%, never above 30%"; "Shares = (Equity × Risk%) / (Entry − Stop)"; "1.0–1.5 ATR (Day's Low) … intraday ORH or midday …; 2.0–2.5 ATR on closing-hour entries"; pullbacks "median 9.4% … 15% dips on 1 in 10 Cupid evenings" | RULE | – | OHLCV, ID | D: partly (ER barrier; GS: whole-share floor).
90. §5.1 rule 2 | "Once unrealized profit hits +3R (roughly +15%–20% on a wider stop), trim just 15%–25% … (banking ~0.45R–0.75R …) and move the hard stop on the remaining 75%–85% core to breakeven"; "Avoid selling half prematurely at +10%" | RULE | – | OHLCV | D: partly (ER §7.2 "keep half as a core" after 3R, tested in ER D: "6 of 12").
91. §5.1 rule 3 | "turn off intraday stop triggers"; non-catalyst: "2 consecutive daily closes below the 20-DMA (or a single close below the 10-EMA if extended vertically)"; Tier-1 catalyst re-raters "once unrealized profit exceeds +5R … 2 consecutive daily closes below the 50-DMA (10-week MA) or … monthly Top-30 relative-strength rank buffer—provided quarterly earnings and guidance remain intact" | RULE | – | OHLCV, RNUM, RDATE | D: partly (ER §2b D: "core held to two closes under the 20-session average +43.8% against +34.8% … core to the 10-week average +30.2%"; catalyst gating is new).
92. §5.1 rule 4 | "enter 50%–60% … on the initial EP or undercut-reclaim, add a second 25%–30% tranche only on the first orderly low-volume pullback to the 10/21 EMA or tight multi-week base breakout, and lift the blended stop so total open risk stays flat"; "Avoid Dan Zanger's warned 'classic rookie error'" | RULE | WC#4/#23 | OHLCV | D: new.
93. §5.2 | restated: "-54.9% (August 2018–March 2020) … 504 sessions"; IIMA "-25.0% in May 2009 … -52% over nine months (averaging -2.2%/month across all 82 post-decline rebound months)"; Nifty 200 Momentum 30 "-31% … versus -17%" | STAT-NS/STAT-SRC | PROJ; WC#55 | OHLCV, IDX, OTHER | D: covered (project part); new (IIMA, index).
94. §5.2 table | 70/30 "+20.7% CAGR with -40.9%" | STAT-NS | PROJ | OHLCV | D: covered.
95. §5.2 table | momentum+value, IIMA 1994–2025: "-0.37 correlation … 10.4% … (vs. 10.6% WML) … (12.7% vs. 24.5%) … -44.2% to -19.9%" | STAT-SRC | WC#55 likely | OTHER | D: new.
96. §5.2 table | vol scaling, Barroso & Santa-Clara (2015), Daniel & Moskowitz (2016): "126-day variance … mitigates panic-state crashes across 48 markets"; "stock-level calm sizing failed in SatMaps (47%–54% DDs)" | STAT-SRC | none matched | OHLCV | D: partly.
97. §5.2 table | 200-DMA switch: "28.9% to 16.4% … -62.1%"; "SatMaps' -20% 'Fall Brake' passed only 1 of 10 neighboring settings"; "Reserve tape feedback strictly for active swing entries" | STAT-NS/OPIN | PROJ | OHLCV | D: covered (ER F variants, H).
98. §6.1 | "constructive 'squat'": pokes above resistance, pulls back intraday to close near the pivot on moderate volume, holds above initial stop, resumes next session | RULE | – | OHLCV, ID | D: new.
99. §6.1.1 | Breakout-day low violation: Luk "big movers don't revisit the breakout-day low" … "211 of 461 trades … exited cleanly on Day 1"; "a decisive break below Day 1's low invalidates" | RULE/STAT-SRC (weak) | WC#2, #74 | OHLCV | D: new.
100. §6.1.2 | Gap-and-crap: "gaps up ≥5% on earnings or order news, immediately slices beneath its 15-minute Opening Range Low, and closes in the bottom third of the day on heavy volume … exit immediately" (Minervini) | RULE | – | ID, OHLCV, RDATE | D: partly (ER §4 gap-and-hold is the opposite case; GS: 31 results examples with a top-third close "+8.28 points").
101. §6.1.3 | heavy-volume reversal through the pivot: breakout on tepid volume reverses inside the base on heavier volume closing near the low → "tighten the stop to the reversal bar's low or cut" | RULE | – | OHLCV | D: new (GS LAURUSLABS anecdote is related).
102. §6.1.4 | "3 to 4 consecutive lower lows, and closes below both your purchase price and the rising 20-DMA … cut at least half" | RULE | – | OHLCV | D: new.
103. §6.1.5 | time stop: "sits dead or underwater after 5–8 sessions while sector peers advance, close and recycle"; attributed to Market Wizards: The Next Generation | RULE | book (not in the list) | OHLCV, OTHER (sector map) | D: new.
104. §6.2 table | Exhaustion extension: "≥30% above its 10-day EMA … trim 25%–50% into strength" | RULE | WC#72, #75? | OHLCV | D: new.
105. §6.2 table | Exhaustion gap: "Wide upside opening gap … late in an already-extended trend … stalls or reverses intraday on climactic volume … sell at least half … tighten core stop to the gap-day low" | RULE | – | OHLCV | D: new.
106. §6.2 table | Heavy-volume churning: "Multiple consecutive sessions of heavy above-average volume with minimal net upward price progress … halt all pyramiding and trim" | RULE | – | OHLCV, DELIV | D: new.
107. §6.2 table | Largest down bar / character break: "Widest single-day or weekly drop on heaviest down volume since the trend began, or high-volume breakdown below the 20-DMA ('Wedge Drop') / 50-DMA followed by a weak low-volume bounce … exit the remaining core" | RULE | – | OHLCV | D: new.
108. §7.1 table ESM | "Mainboard & SME stocks <₹1,000 Cr mcap (extended Aug 2024; revised Jul 28, 2025 via NSE/SURV/69315 & Apr 2026 NSE/SURV/73771) showing ≥1 SD peer variation AND >75%/100%/150% high-low or >50%/75%/100% close-to-close move over 3/6/12M. Stage II triggers if Stage I stock rises ≥15% in 5d or ≥30% in 1m. (F&O stocks exempt)"; "Stage I: 100% margin T+2, Trade-for-Trade (T2T), 5% band (or 2%). Stage II: T2T, ±2% band, daily Periodic Call Auction only. Minimum 90-calendar-day stay"; "Hard Ban / Immediate Exit upon Stage I shortlist" | RULE | WC#17 tradingqna | OTHER (surveillance lists, market cap) | D: new.
109. §7.1 table ASM/GSM | "Long-Term ASM Stage IV: 100% margin, T2T, ≤5% band. GSM Stage II–IV: T2T, 50%–100% Additional Surveillance Deposit (ASD), escalating to weekly trading / square-off only … pledged collateral margin value to zero"; "Exclude GSM and LT-ASM Stage III/IV; halve or exit immediately if an open winner escalates to T2T or a 5% band contraction" | RULE | none | OTHER (surveillance lists) | D: new.
110. §7.1 table pledging/insider | "Promoter pledges … rising above 20% (NSE Nifty 500 Momentum 50 exclusion cutoff) or >50% (severe distress flag); clustered insider sales >₹10 lakh (4-trading-day lag under PIT Reg 7)"; "Hard-exclude stocks with >20% promoter pledge; exit core holds immediately on fresh pledge creation or sustained promoter selling" | RULE | – | INS, SHP (pledge) | D: new (J tested promoter buying, not selling or pledges).
111. §7.1 table IPO lock-ins | "Anchor lock-in unlocks at T+30 days (50%) and T+90 days (50%); pre-IPO non-promoter & excess promoter (>20%) unlock at 6 months (promoter min 20% at 18 months)"; "SEBI's Aug 2026 study of 242 mainboard IPOs … 3.2% at T+30, 17.3% at T+90 … smallest issues (₹0–250 Cr) see 9.1% exit at T+30 and 32.4% by T+90, FPIs exit ~35% more than MFs, and >10% T+30 exit drives negative price impact"; "₹3.29 lakh crore unlock cohort releasing 49%–70% … reported by ETBFSI"; "avoid launching new breakouts within 5 sessions ahead of major unlocks or OFS"; "SatMaps' EOD engines also miss listings <63 sessions old" | RULE/STAT-SRC (SEBI IPO study and ETBFSI not in the list) | none | OTHER (IPO dates, anchor/lock-in schedules), SHP | D: partly (ER Edge hunt E: "A stock listed under 63 sessions is invisible"; unlock rule new).
112. §7.1 table MTF | "₹1.53 lakh crore (Nov 2026), with ~2/3 … mid/small caps … caps … 5%–10% of free float"; "Treat vertical retail-favorite midcaps with surging MTF concentration and zero institutional block-deal sponsorship as climax-trim candidates" | RULE | WC#36–39 | OTHER (stock-level MTF data), DEALS | D: new.
113. §7.2 | "hard 200-DMA switches crippled slow monthly momentum (+16.4% CAGR, -62.1% DD) while ignoring a short-term market filter cost Kullamägi $60 million in 2022, separate your slow monthly core (… 70/30) from your active burst sleeve" | PROC | PROJ; WC#1 | – | D: partly (ER F variants).
114. §7.2 step 1 | Index Trend Gate: "Track Nifty 50 and Nifty Midcap 150 relative to their rising 10-day and 20-day EMAs alongside 4–5 high-volume index distribution days within 2–4 weeks … below its 10/20-EMA or a declining 50-DMA, halt new breakout entries; resume … after a confirmed Follow-Through Day (Day 4–7/10 of a rally attempt, index up >1.0%–1.7% on higher volume) or a March-scale breadth thrust" | RULE | WC#72, #75, #76? | IDX (with index volume), OHLCV | D: partly (the market filter hurt the slow rule, ER §6b; untested for the active sleeve).
115. §7.2 step 2 | Progressive exposure: "2–3 small pilot positions (0.25%–0.35% equity risk each) … scale up to full 0.50%–0.75% … after … +2R/+3R. If three consecutive fresh entries squat, break Day-1 lows, or stop out, cut new position sizes in half and pause" | RULE | – | OHLCV | D: new.
116. §7.2 step 3 | "provisional exchange figures released 5:30–6:30 PM IST"; FIIs "short-term positive-feedback", DIIs "contrarian … ₹30,000–₹32,160 crore/month in AMFI SIP inflows as of October 2026" | DS/STAT-SRC | WC#77–80 | FLOW | D: new.
117. §7.2 table, Twin Inflow | "FII Net Buy + DII Net Buy … Full deployment across all three archetypes" | RULE | – | FLOW | D: new.
118. §7.2 table, Defensive Absorption | "FII Net Sell + DII Net Buy (e.g., FY25–26 Ventura tally: FII -₹2.65L Cr vs. DII +₹8.43L Cr)"; "Skip broad horizontal breakouts; focus … Tier-1 Catalyst EPs, hot-theme midcap pullbacks, and post-washout bursts. Monitor FII Index Futures Long/Short Ratio <20% as an oversold short-covering inflection trigger" | RULE | – | FLOW, OI (participant-wise index futures) | D: new.
119. §7.2 table, Foreign Risk-On | "FII Net Buy + DII Net Sell (e.g., early-to-mid Nov 2026 Vrid tally: FII +₹88,363 Cr vs. DII -₹52,411 Cr)"; "Rotate … into liquid F&O / Nifty 200 leaders" | RULE/STAT-SRC | WC#77 | FLOW | D: new.
120. §7.2 table, Bearish Squeeze | "FII Net Sell + DII Net Sell … Drop active swing exposure to zero; hold cash until breadth washes below 15%" | RULE | – | FLOW, OHLCV | D: new.
121. §7.3.1 | Core engine "(60%–70% of Risk Capital)": Top 15, 12–1M, monthly, Top-30 buffer, no stop, "permanent cash dilution buffer such as 70/30 or a future preregistered Value+Momentum blend", "once delisted NSE tickers are audited point-in-time and exact contract-note costs are calibrated" | PROC | PROJ | OHLCV, OTHER | D: covered/partly (ER F; FX "Not settled").
122. §7.3.2 | Active sleeve "(30%–40% of Risk Capital)": "₹20 Cr+ ADTV, non-ESM/ASM, low-pledge (<20%)"; EPs/pullbacks/thrusts; "ORH (09:20–09:45 IST), midday higher-lows, or 14:45–15:25 IST closing confirmation"; "0.50%–0.75% equity risk across 1.0–1.5 ATR (intraday) or 2.0–2.5 ATR (closing) stops"; "Day 1–4 failure cuts"; "15%–25% trim at +3R"; "20-DMA / 50-DMA" | PROC | – | OHLCV, ID, INS, OTHER | D: new as a combined system.
123. Works cited | 81 entries; no inline markers | DS | – | – | –.

====================================================================
**C. FLAGS**
====================================================================

**(i) Surprising, internally inconsistent, or unsourced**

1. Doc 1 §4 says "all seven daily accumulation patterns … produced tiny pre-cost leans of +0.11% to +0.30%". The same sentence says three triggers lagged. Only four of the seven are positive: the three that lag are part of the seven, so "all seven" positive is wrong in the document's own sentence.
2. Doc 2 bridge table (my arithmetic):
   - The text says "0.5% equity risk budget". But the core-hold row's 11.0% size equals 0.75%/6.8%, and its +20.5% equals 50 × 0.75% × 0.548R. The US 1.5x row's 37.5% equals 0.75%/2.0%. So those rows use 0.75% risk, which is not stated.
   - Trade counts for the US rows are not stated. +42.2% matches 200 trades × 0.5% × 0.422.
   - Breakeven for US 1x by my arithmetic is (0.73 + 0.06)/0.27 = 2.93R, against 2.94R stated (rounding).
3. Doc 2 shows "-103.9% / -103.9%" as an annual return. A long-only unleveraged account cannot lose more than 100%. The figure is summed R, not compounded.
4. Doc 2 §1.2: Vibha Jha "compounding four consecutive years". The years listed are 2020, 2021, 2023, 2024, which are not consecutive.
5. Doc 2 vanished-leaders row: the range is "+431% to +2,854%", but no named trader has +431% (the lowest named is +584.9%).
6. Doc 2 Kullamägi: "+40.2M (2021)" has no currency, next to "-$25.6M" and "+$0.8M". The provenance note says "SEK/USD", so currencies may be mixed.
7. Doc 2 Zanger: "$10,775 → $18M … (+164,000%)". By my arithmetic that is about +166,950%. Minor.
8. Doc 2 midday volatility: the text says RVI "0.52–0.59" and the table says "0.52–0.64".
9. Doc 2 intro claims champions carry "70%–80% losing rates", with no source. Its own table gives Adhikary a 52% win rate.
10. Doc 2 §5.1 describes two Monte Carlo simulations (50,000 paths; 10,000 trades). There are no results, no source, and nothing to show who ran them.
11. No source given (STAT-NS):
    - "3%–5% right tail" (Doc 1)
    - "Most retail backtests assume 0.10%–0.20%" (Doc 1)
    - "0.35% to 0.55% per side is … standard" (Doc 1)
    - "slash turnover by 80%" (Doc 1)
    - "15.57%" foreign ownership (Doc 1)
    - Nifty 200 Momentum 30 TRI "18.70%" and "11.02% vs 10.42% … 1.19 beta" (Doc 1)
    - Kell and Minervini rows (Doc 2)
    - Adhikary details (Doc 2)
    - "+10.2%" and "-19.4%" S&P figures (Doc 2)
12. Named sources that are **missing from the Works cited lists**:
    - Multi-Act study (both docs)
    - Ventura tally (both)
    - PRIME Database (both)
    - Sharma and Chander (both)
    - Barroso & Santa-Clara (both)
    - Reuters, 17 Nov 2026 (Doc 2)
    - SEBI Aug 2026 IPO lock-in study of 242 IPOs (Doc 2)
    - ETBFSI "₹3.29 lakh crore" (Doc 2)
    - Los Angeles Times on Ryan (Doc 2)
    - Market Wizards: The Next Generation (2026), a book (Doc 2)
13. Doc 1 calls the SIP figure "official AMFI data for October 2026", but the matching citation is the Vrid tracker (WC#34), not AMFI.
14. Doc 2: FII +₹88,363 cr net buying in "early-to-mid Nov 2026" (Vrid). This is surprising next to Doc 1's "₹2.3 lakh crore" of selling in Jan–May 2026 and the 14-year-low ownership. It rests on one secondary tracker.
15. Both docs' "discount … by 3–5 percentage points" extrapolates from a smallcap-index study (Ranse) to a liquid universe, with no source for the extrapolation.
16. Doc 2's "after breadth dips below 15%" trigger and "Bearish Squeeze … until breadth washes below 15%" are thresholds the document introduces itself. The underlying 200/60/40 counts are the project's.
17. Doc 2 §4 calls the scan's +9.7% a "median"; the project table (ER §4) calls it the "Typical result".
18. Neither doc carries the 21 Nov corrections; see D.

**(ii) Where the two documents contradict each other**

1. **Entry timing.** Doc 1 P3.1 says to avoid the open and test "after 09:45 AM when opening-auction variance begins subsiding". Doc 2's main intraday trigger is an ORH break at "09:20–09:45 IST", inside Doc 1's avoid window.
2. **Stop width.** Doc 1 P3.3 wants swing stops "at least 2.0–2.5 ATR away … rather than choking future winners at 0.5–1.0 ATR". Doc 2 allows "1.0–1.5 ATR (Day's Low)" on intraday entries, and its NSE ORH row uses 1.0 ATR.
3. **Market-timing overlays.** Doc 1 §4 says "plain dilution and factor blending beat clever timing overlays". Doc 2 adds an Index Trend Gate, progressive exposure and a four-quadrant FII/DII switch (including "Drop active swing exposure to zero"). Doc 2 limits these to the active sleeve; Doc 1 makes no such distinction.
4. **Setup scope.** Doc 1 P2 limits active swing research "strictly" to two setups: gap-and-hold and post-washout leaders. Doc 2 adds a third archetype (leader pullbacks and undercut-reclaims) plus pyramiding.
5. **Cupid catalysts.** Doc 1 lists five (no Gulf investment). Doc 2 lists "six public catalysts" including "Gulf investment". (ER §3 lists seven, adding the 4:1 bonus.)
6. **Small differences:**
   - Multi-Act "15% beat the equity index" appears only in Doc 1.
   - Vol-scaling "across 48 markets" appears only in Doc 2.
   - SEBI intraday loss year: Doc 1 says "FY23", Doc 2 "FY22–23".
   - Opening-volatility peak: Doc 1 "09:15–09:45", Doc 2 RVI peak "09:15–09:30".
   - Closing window: Doc 1 "15:00–15:30", Doc 2 "14:45–15:30".

**(iii) Citations that look unverifiable or possibly invented** (not fetched)

1. Doc 2 WC#16 "https://httpsyouradvisiory.com/blog/…". The domain appears to merge "https" into the hostname, and "advisiory" looks like a misspelling. Likely garbled or fabricated.
2. Doc 1 WC#9 and Doc 2 WC#31 use "https://www.nseindia.in/…". Likely not NSE's official domain: the documents themselves elsewhere cite "nsearchives.nseindia.com", and the project uses nseindia.com.
3. Doc 2 has the bare "http://googleusercontent.com/visual_element_2". It is a generator placeholder, not a source.
4. Doc 2 WC#11: the title says "He did CA in 2019" but the URL slug says "he-left-ca-at-the-age-of-19". Title and URL disagree.
5. Doc 2 WC#5 (POEMS, a Singapore broker's candlestick glossary) has no apparent link to any claim.
6. Doc 1 WC#43 has a truncated title ("…and the Cross-Section of Expected Returns").
7. Weak or secondary sources carry key figures:
   - Reddit (Luk dataset, Kullamägi taxes, Lokhandwala reviews)
   - Binance Square (Luk's 209/940)
   - Scribd uploads (Zanger, O'Neil, Sehgal)
   - YouTube
   - Vrid and Multibagg AI trackers (flows, SIP)
   - RupeeCase, a learning site, for the IIMA factor figures instead of the IIMA library itself
8. Many items are dated 2026 and cannot be checked from here:
   - SEBI "aug-2026/1787233506209.pdf"
   - arXiv 2603.19380
   - Business Standard "…126111700421"
   - Business Today "…2026-11-14"
   - New Indian Express "2026/Nov/18"
   - NSE "India_Ownership_Report_March_2026_…pdf"
   - Reddit IDs
   - "TRU-Insights-Apr-2026"

   That is not proof they are invented, only unverifiable without fetching.
9. Neither text has inline citation markers, so which claim rests on which source is my inference throughout.

**(iv) Text that reads like an instruction to an AI or tool**

- None found. The XML has no hidden-text (`w:vanish`), coloured or tiny-font runs and no metadata, and the visible text has nothing addressed to an AI or a tool.
- The nearest items are imperatives addressed to the trader. Quoted as data:
  - Doc 1: "Your highest-priority experiment is unblocking corporate filing downloads locally to run a clean, preregistered split test". This touches the permission refusal recorded in CLAUDE.md. It is advice, not an authorisation.
  - Doc 2: "Run this operational checklist nightly against NSE/BSE surveillance circulars and SEBI corporate disclosures before carrying risk overnight"
  - Doc 2: "Every active NSE/BSE holding must clear a nightly structural audit alongside a live tape-feedback gate"
  - Doc 2 heading: "Bottom-Line Implementation Roadmap for Your SatMaps Desk"
- Inference: both documents were produced from the project's own report (they quote its internal figures and name SatMaps).

====================================================================
**D. REPO CONTEXT: what is already measured**
====================================================================

Tags are given per item in the ledgers above. Overall:
- About 45 of Doc 1's 116 items and about 25 of Doc 2's 123 items are SatMaps' own figures restated, and those are [covered].
- Almost all outside evidence is [new]: Multi-Act, opening noise and intraday volatility, IIMA WML, the champion records, regulation and costs, flows, surveillance, IPO lock-ins, MTF.
- So are Doc 2's intraday entries and its exit/danger rules.

Points where the repo files update or contradict what the documents say:

1. **Edge Hunt F headline.** Both docs quote "+28.9%" and "₹82,15,702 / ₹82.16 lakh".
   - FX: "+20.9% to +28.9% a year on 2011 to 2026 prices, depending on how 13 renamed or merged holdings are treated".
   - Under the parity treatment: Rs 3,011,958, worst fall −47.8%, ahead in 9 of 15 years, above 100 of 100 random portfolios.
   - FX: 13 of 708 sales were booked at a last close on a day with no opening price.
2. **"All 200 random portfolios"** (both docs). ER line 14: 200 "in the first run, 100 in the run with the locked-day rule, which is the run these figures come from". GS: "The figure of 200 in the combined report refers to the earlier run."
3. **Survivorship.** The docs propose a "3–5 point" haircut for delistings. FX found the store's issue was symbol changes and mergers (10 of 13 continue under a new symbol). Delistings proper remain "valued at its last close" (FX "Not settled").
4. **0.56 ATR next-open slippage** (both docs, used as a modelling input in Doc 2). GS: "The calls came from only three dates … These are simulated fills. Broker contract notes would be needed."
5. **Circuit-lock reading of "limit-style closes"** (both docs). ER §4 defines it as "closed at the day's high, up 4.8% or more". GS: "An official price band and an available fill require separate evidence."
6. **Indian-origin champions** (Doc 2 §0, §2). GS §6 contradicts the claim that almost all trade US markets:
   - Nishit Mehta, Mumbai: "+79.1% in 2021 and +41.7% in 2022 … he traded only Indian stocks"
   - Tanmay Khandelwal +129% (2023) and Aryan Khandelwal +123.5% (2024): "Two X Capital expressly identifies Indian equities … Nifty 500"
   - Doc 2 says Tanmay's residency and tickers are "not disclosed".
7. **Catalyst and owner-buying tags** (Doc 1 P1; Doc 2 Tier 2). J measured:
   - Promoter market purchases "+2.10% net over 127 events … worth a forward lane" (supports tagging promoter buying).
   - Institution bulk/block buyer "-1.83% net" over 82 events, "not shown here" (cuts against Doc 2's Tier 2 promotion tag).
   - Footprint before an institution deal "lift 1.53 … the footprint is a tell".
   - Institution deal plus footprint "+4.85% … 29 events … too few to read".
   - Every results filing at the next open "-0.75% / -0.94%" net.
8. **PEAD / results surprise** (both docs, Harshita et al.). Not yet testable here. J Limits: "The results feed has no numbers (sales, profit), only the fact and time of filing." GS §2 sets out the same diagnostic. Also ER B: 6–10% results gap "+2.89 points"; GS: best results rule "+0.17R net … 90% interval −0.22 to +0.57", "None of 12 fixed rules passed".
9. **Core-hold exits** (Doc 2 rule 3). ER §2b D: two closes under the 20-session average gave +43.8% against +34.8% "on the studied stretch"; "In the two unseen months every version was near zero or negative". ER §1.4 correction: core beat the quick exit "in 6 of 12 comparisons".
10. **Daily patterns** (Doc 1 §4 "all seven … +0.11% to +0.30%"). DP grades: A1 +0.11% (medium), A2 +0.14% (medium), A3 +0.12% (low), L1 +0.30% (low); T1 −0.87%, T2 −0.23%, S1 −0.87% ("fades"). In DP's latest slice all but T2 are negative (A1 −0.06% … T1 −2.60%).
11. **Intraday entry, ORH, closing hour, midday higher low, gap-and-crap with ORL, VWAP reclaims** (Doc 2). ER §7b.7: "Not possible here. Needs intraday data from your broker." These items are [new].
12. **Wider stop and rupee risk.** Both docs agree with GS: "Using a wider stop at the same share count also increases rupee risk … A practical alternative is a smaller position."
13. **Cost.** GS: leader median "−4.3%" at 0.25% per side versus 0.20%. This supports both docs' cost thesis; contract-note costs are still unmeasured (ER §8 "Needs you").

Risks:
- My matching of claims to works-cited entries is inference, because the texts carry no inline markers.
- I did not fetch any URL, so every 2026-dated figure is Unverified.
- Doc 2's bridge-table discrepancies come from my own arithmetic, and I have stated the assumptions I used.
