# Research: scouting edge via the polymorphic route in India (Oct 2026), and how EPs and IPO bases can be run by a deterministic + AI system

Attribution-ID: attr-satmaps-research-edge-20261018-001
Signed: **SatCodes (Grok Bot) @ sat10ic, 2026-10-18 (IST)**
Status: **research and design only. No code, data, threshold or HTML was changed.** All market numbers are as of the 2026-10-16 session (the last trading day before this was written) unless stated otherwise.
Repo: `C:\Users\satta\Downloads\koreanguy\SatMaps`, branch `ipo-ep-rebuild`, HEAD `ec27458bf`. Code references are `file:line` on that tree.
Companions: `design/SATMAPS_SYSTEM_SPEC_2026-10-18.md` (what the engine does today), and the outside "Polymorphic Alpha Engine Blueprint" (two versions reviewed on 2026-10-18; its confirmed bugs are listed in §6.1).

> **How to read this.** Every figure has a source: a web link, an NSE MCP tool call (named, with its as-of date), or a SatMaps file. Where I could not find a source, it says **UNSOURCED**. "In-house evidence" means SatMaps' own studies. Those are stronger than generic literature for NSE mechanics, but most are flagged by their authors as exploratory.

---

## 0. Executive summary

1. **The market today is risk-off at the index level, domestically supported, and narrow.**
   - RBI hiked the repo rate to 5.50% on 7 Oct 2026, its first hike since Feb 2023, and moved to "calibrated tightening".
   - CPI was 4.8% in August and is projected at 6.0% in Q3 FY27.
   - The rupee is about 94.9/$ after RBI defended the 96.96 record low.
   - FPIs have sold about ₹3.04 lakh crore of Indian equities in 2026. DIIs and record SIPs (₹32,490 crore in September) absorb that selling.
   - Nifty 50 P/E is 19.77, at the 5th percentile of its 2-year range. Small caps still trade at 36.5x and the Nifty IPO index at 99.7x.
   - SatMaps' own regime stamp is **STAND ASIDE** (since 2026-10-13): 29% of stocks above their 50-day average, 9 distribution days in 25 sessions.
2. **Leadership is narrow and rotating.**
   - IT (+11.2% over 3 months), Media and Telecom lead.
   - Rate-sensitive groups lag over 3 months: Hospitals −16.9%, small finance banks/MFIs, Cement, Power, Construction, Housing Finance.
   - That fits a rate-hike regime with a weak rupee, where exporters win.
3. **Q2 FY27 results season is live** (TCS 8 Oct, HCLTech 12 Oct, HDFC Bank 17 Oct, Infosys 23 Oct). Brokers expect 21–27% Nifty profit growth, but earnings breadth is narrowing. That is the classic setting for **stock-specific EPs to beat index-level setups**.
4. **The polymorphic idea is right, but the evidence decides the weights, not intuition.** SatMaps already has a 16-year in-house edge table (`config/gates.json`). Of 630 setup × regime cells it admits 60. In the **BEAR/weak regime that applies now**, only two families are admitted, both with a close-based (E2) entry:
   - **EP**: n=643, mean +0.81, lower 90% CI +0.46
   - **UNDERCUT_RALLY**: n=2,222, mean +0.84, lower CI +0.48

   Base/VCP families are admitted only in BULL/CHOP. IPO bases have **no validated edge** in-house (S37: the development split is positive but not significant, and the holdout reverses).
5. **The single most important NSE-specific finding is already in the repo:** a gap-up EP **bought at the next day's open loses money**, −1.79% over 20 days (`web/audit_20261010/setups/NSE_CALIBRATION.md`). The pre-open auction prices the news in. So the EP engine must enter **on the event day after the opening range holds**, or **on the delayed-EP pullback**, never next-open.
6. **Most actionable edges now** (all subject to the validation plan in §6):
   - (a) results-season EPs with a verified results filing, entered on the event day or as delayed EPs
   - (b) leader-gated Undercut & Rally on support in the weak tape
   - (c) relative-strength leaders inside the leading groups (IT, Telecom, Media/Digital, and Defence equal-weight +2.5% in 1 month)
   - (d) IPOs: mainboard only, **avoid the day-30 anchor unlock window**, and buy bases only after the base forms (26+ sessions), never SME froth
   - (e) leader-gated high-tight-flags (+4.42% over 20 days in-house, filtered), which are rare in this tape
7. **Hard prerequisites before any of this goes live:**
   - fix the confirmed wiring bugs (VCP dry-up commented out, `room` not gated, `group_weights` not run, advisor lookup broken, ASM2+ not blocked, IPO list 25 days stale, results ingest snapshot ends 2026-09-21)
   - run the new selection **in parallel** with the current one before switching

---

## 1. India macro and market backdrop (as of 16–18 Oct 2026)

### 1.1 Policy, inflation, currency

| Item | Value | Source |
|---|---|---|
| RBI repo rate | **5.50%** (+25 bp on 7 Oct 2026, unanimous). SDF 5.25%, MSF 5.75%. Stance moved to "calibrated tightening"; cuts are "off the table in the near term" | [RBI press release](https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=63742), [The Hindu](https://www.thehindu.com/business/rbi-monetary-policy-meeting-decision-on-repo-rate-live-updates-october-7-2026/article71554262.ece), [Reuters via Investing.com](https://www.investing.com/news/economy-news/india-raises-policy-rate-by-25-bps-in-first-hike-in-nearly-four-years-4935589) |
| CPI | **4.8%** in Aug 2026 (4.5% in July). Core 4.2%. FY27 projection 5.2%, with **Q3 6.0%** and Q4 5.7% | same RBI release; [BusinessLine](https://www.thehindubusinessline.com/economy/rbi-ups-real-gdp-cpi-inflation-forecasts-for-fy27-amid-repo-rate-hike/article71555915.ece) |
| Growth | Q1 FY27 GDP **7.8%**. FY27 projection raised to 7.1% | Reuters (above); BusinessLine (above) |
| Drivers | Oil shock from the West Asia/Iran conflict, deficient monsoon, El Niño | RBI release; Reuters |
| Brent | About **$101/bbl** (cited in the Emkay strategy note, 9 Oct) | [Emkay India Strategy Q2FY27 preview (PDF)](https://investmentguruindia.com/editorial/uploads/news-pdf/0789624f_India%20Strategy%20Q2FY27%20Preview_091026_Others.pdf) |
| INR | Neared the **96.96 record low** (May). RBI measures from 10–12 Oct: a 20% cash reserve on large FX derivatives, an OMC dollar window, and a $5 mn no-proof hedge limit. Closed **94.92** on 16 Oct | [ET](https://economictimes.indiatimes.com/news/economy/finance/rbi-steps-in-to-support-rupee-as-currency-nears-record-low-tightens-forex-rules/articleshow/134851766.cms), [Moneycontrol](https://www.moneycontrol.com/news/business/commodities/rbi-measures-intervention-spark-rupee-s-sharpest-rally-in-six-months-14050206.html), [The Hindu](https://www.thehindu.com/business/markets/rupee-rises-7-paise-to-close-at-9492-against-us-dollar-on-rbi-intervention/article71592196.ece) |
| Cost of the defence | Liquidity is tight and bond yields are at more than a 3-year high | [Business Standard](https://www.business-standard.com/finance/news/rbi-s-rupee-defence-comes-at-a-cost-as-liquidity-dries-up-yields-rise-126101600196_1.html) |

**Read-through for setups.** Tightening plus a weak rupee hurts rate-sensitive sectors (housing finance, NBFC/MFI, real estate, cement, power and construction capex) and importers. It favours exporters (IT and pharma exporters, auto exports) and energy-linked earnings. Higher hedging costs and outflows keep foreign money out of mid and small caps. That is what the index tape shows (§1.4).

### 1.2 Flows

| Item | Value | Source |
|---|---|---|
| FPI, October to date | **−₹39,368 crore** to 16 Oct (NSE provisional, cash market). DII **+₹39,154 crore**. Net −₹215 crore | [Hypernext, NSE provisional table](https://hypernextsolutions.com/dii-fii/history/2026/10) |
| FPI 2026 YTD | **−₹3.04 lakh crore**, against −₹1.66 lakh crore in all of 2025. September −₹35,861 crore | [Moneycontrol, NSDL data](https://www.moneycontrol.com/news/business/fpis-pull-out-rs-44-166-crore-from-indian-equities-in-october-2026-outflows-cross-rs-3-lakh-crore-14049398.html) |
| DII, September | **+₹76,030 crore** | [AMFI monthly note, Sep 2026 (PDF)](https://www.amfiindia.com/uploads/AMFI_Monthly_Note_September2026_554f6604b6.pdf) |
| SIP | **₹32,490 crore** in September, a record (+10.7% YoY). 10.06 crore active SIP accounts. Equity MF net inflow ₹38,307 crore, the 67th straight month | AMFI note (above); [The Hindu](https://www.thehindu.com/business/Industry/sips-register-recorded-32490-crore-of-inflows-in-september-2026/article71574295.ece) |
| Index, September | Nifty −6.1% MoM to 22,620 | [Motilal Oswal Fund Folio Oct-2026 (PDF)](https://investmentguruindia.com/editorial/uploads/news-pdf/d00980df_FUND%20FOLIO%20-%20Indian%20MF%20Tracker%20-%20October_2026.pdf) |

**Read-through.** DII and SIP money flows mostly into large and mid caps through funds. It cushions index drawdowns, but it does not create broad breadth. Stock-specific catalysts (EPs) and sector leaders are where edge concentrates when FPIs sell and DIIs absorb.

### 1.3 Earnings season (Q2 FY27, Jul–Sep 2026 quarter)

- **Timing.**
  - TCS opened the season on **8 Oct 2026** ([TCS press release](https://www.tcs.com/who-we-are/newsroom/press-release/tcs-financial-results-q2-fy-2027)).
  - HCLTech reported on 12 Oct, HDFC Bank on 17 Oct, and Infosys reports on **23 Oct** ([Kalkine](https://www.kalkine.co.in/article/technology/tcs-nse-tcs-and-hcltech-nse-hcltech-report-q2-fy27-results-as-infosys-nse-infy-awaits-23-october), [Kotak Neo](https://www.kotakneo.com/news/stocks/it-q2-earnings-fy-2026-27-tcs-hcltech-infosys-results-dates/)).
  - By the usual Indian pattern, the season runs to about mid-November (the SEBI LODR 45-day limit for quarterly results). The exact last date of this season is **UNSOURCED**.
- **Expectations.**
  - Nifty 50 PAT growth: +21% (Kotak), +23.7% (Axis), +27% (Motilal Oswal, the highest in 17 quarters).
  - Leaders: banks/financials, autos, metals, oil & gas, telecom. IT is moderate.
  - Sources: [Axis Direct preview (PDF)](https://simplehai.axisdirect.in/app/index.php/insights/reports/downloadReport/file/Earnings%2BPreview%2B-%2BQ2FY27%2B-%2BConsolidated_09-10-2026_09.pdf/type/fundamental), [NDTV Profit](https://www.ndtvprofit.com/markets/q2-results-preview-nifty-50-earnings-may-jump-27-percent-financials-metals-telecom-to-lead-says-motilal-oswal-12149195), [The Hindu](https://www.thehindu.com/business/india-inc-eyes-20-22-q2-earnings-growth-as-banks-autos-and-metals-lead/article71563729.ece).
- **Breadth of earnings is narrowing.**
  - The share of Emkay's coverage with PAT growth above 10% fell to **54% from 67%**.
  - BSE500 ex-BFSI PAT growth is 10.6%, against 21.6% for the Nifty ex-BFSI.
  - Margins are compressing on input costs ([Emkay note](https://investmentguruindia.com/editorial/uploads/news-pdf/0789624f_India%20Strategy%20Q2FY27%20Preview_091026_Others.pdf); [Mint](https://www.livemint.com/market/stock-market-news/nifty-q2-earnings-crude-oil-prices-consumer-demand-metals-banks-auto-11791867332031.html)).
  - **Implication:** dispersion between beats and misses should be high this season, which is good for EP selection and bad for buying baskets.

### 1.4 Tape, breadth, sectors and valuations (NSE MCP tools, as of 2026-10-16)

| Measure | Value | Tool |
|---|---|---|
| Nifty 50 / Nifty 500 | 23,146.15 (+0.65%) / 22,270.05 (+0.40%) | `get_market_mood` |
| Nifty 500 returns | 1W +1.84%, **1M −1.16%, 3M −4.14%, 1Y −5.49%**. 7.76% below its 52-week high (5 Jan 2026), 9.24% above its 52-week low (2 Apr 2026) | `get_index_performance` |
| 3M by size | Nifty 50 −3.85%, Nifty 500 −4.14%, **Midcap 100 −5.67%**, Smallcap 100 −1.07%, Nifty IPO +2.99%, **SME Emerge +6.53%** | `compare_indices` (base 2026-07-16) |
| Valuation (NSE P/E) | Nifty 50 **19.77** (P/B 2.84). Nifty 500 21.89, Midcap 100 27.77, **Smallcap 100 36.49**, **Nifty IPO 99.67**, SME Emerge 23.18 | `compare_indices` |
| Nifty 50 P/E percentile | **5.0th percentile** of 2024-10-07..2026-10-16 (min 19.02 on 8 Oct 2026, median 21.76). Dividend yield at the 98.8th percentile | `get_index_valuation` (24-month window only, not a long-term history) |
| Stock breadth, 16 Oct | NSE all series: 2,058 adv / 1,502 dec (A/D 1.37). Mainboard EQ/BE/BZ: 1,711 up / 1,191 down (58%, "mixed"). 103 of 144 equity indices up | `get_market_breadth`, `get_market_mood` |
| India VIX | **14.06**, the 66th percentile of its 1-year range (9.15–27.89). −2.2% over 1 week, +6.8% over 1 month | `get_market_mood` |
| 1M index leaders | **Nifty IT +9.75%**, Media +8.79%, MidSmall IT & Telecom +4.71%, Sugar & Ethanol +3.21%, Defence EW +2.49%, Telecom +2.04% | `get_index_movers(1M)` |
| 1M index laggards | **Hospitals −12.40%**, NBFC −5.87%, MidSmall Financials −5.17%, MNC −5.14%, SFB & MFI −5.08%, Metal −4.76%, Consumer Durables −4.58%, Auto −4.18% | `get_index_movers(1M)` |
| 3M leaders / laggards | IT +11.15%, Media +8.34%, Digital +5.72%, IPO +2.99% / **Hospitals −16.93%**, SFB&MFI −11.35%, **Cement −11.23%, Power −10.89%, Construction −10.37%, Housing Finance −9.96%** | `get_index_movers(3M)` |
| SatMaps regime (web) | **STAND ASIDE** since 2026-10-13. Breadth checks: NH−NL 10-day −17; 29% above the 50-day average; 4%-ratio 1.70 (the only check passing); Nifty 500 below its 50-day average with 9 distribution days in 25 sessions. Hysteresis K = 8 | `web/public/data/monitor.json` |
| SatMaps legacy regime | 29% above the 50-day average is **≤ 40%**, so the legacy rule gives **BEAR** (`build_theme_matrix.py`, regime rule in the system spec §5.1) | derived |

**Brokerage valuation context.**
- Nifty forward P/E is about 15.5x FY28E, below −1 standard deviation ([Emkay](https://investmentguruindia.com/editorial/uploads/news-pdf/0789624f_India%20Strategy%20Q2FY27%20Preview_091026_Others.pdf)).
- Small and mid caps stay expensive. Defence trades at about 34x against a long-term average of about 19x (cited in the search synthesis of [PL Quant](https://plindia.com/ResReport/Quant-5-10-26-PL.pdf)). The defence multiple is **UNSOURCED-direct**: I did not open the PDF.
- **Read-through:** large caps are cheap and small caps rich, while FPIs are selling. Prefer liquid leaders and catalyst names over small-cap breakouts. Small-cap base breakouts in a BEAR regime have no admitted edge in `gates.json` (§2.2).

### 1.5 IPO market: pipeline, listings, froth

| Item | Value | Source |
|---|---|---|
| 2026 YTD | **96 IPOs, over ₹1.1 trillion raised**; 35 issues in September alone | [Business Standard](https://www.business-standard.com/markets/ipo/ipo-rush-continues-jio-zetwerk-among-cos-set-to-tap-primary-market-in-oct-126101100192_1.html) |
| Big supply now | **Jio Platforms IPO opens 21–23 Oct**, "expected to be India's largest IPO". Zetwerk about ₹5,000 crore (15–19 Oct). 9 IPOs worth ₹10,506 crore in the week of 12 Oct | Business Standard (above); [Moneycontrol](https://www.moneycontrol.com/news/business/ipo/action-returns-to-primary-market-9-ipos-worth-over-rs-10-500-crore-to-hit-dalal-street-this-week-14049940.html/amp) |
| Pipeline | 167 DRHP "stories" in October to day 11 (activity, not companies). 46 mainboard drafts awaiting SEBI, 6 approved, 3 with price bands | [IPO Guru](https://www.ipoguru.in/news/ipo-market-trend-pipeline-drhp-filings-october-2026) |
| Mainboard vs SME | Of 161 SME IPOs in 2026, **81 trade below issue** and 24 have lost half or more. **SME median −0.2% against mainboard +24%**. Half of SMEs are below issue, against 32% of mainboard. Jul–Sep SME median −0.7%. Nifty SME Emerge −2.63% over 1 year against Nifty IPO +10.5% | [Business Standard](https://www.business-standard.com/markets/news/sme-listings-sink-as-mainboard-ipo-index-delivers-over-10-annual-return-126100400367_1.html), [Rediff](https://www.rediff.com/business/report/sme-ipos-vs-mainboard-why-small-listings-are-underperforming-in-india/20261006.htm) |
| Index nuance | Over the last 3 months SME Emerge is **+6.53%** (`compare_indices`). That is a short window and an index of survivors, so it does not contradict the issue-level median above. | MCP |

**Read-through.**
- A record supply wave, including Jio, competes for the same domestic liquidity. Large IPOs can drain secondary-market liquidity around their subscription dates. I found no 2026 measurement of this drain: **UNSOURCED**.
- The mainboard/SME split is stark, so **SME IPO bases should stay out of the shortlist by default**.

### 1.6 SEBI and exchange rules that change setup mechanics

| Rule | What it says | Source | Engine impact |
|---|---|---|---|
| Anchor lock-in | **50% of anchor shares locked 30 days, 50% locked 90 days** (issues opening on or after 1 Apr 2022) | [SEBI board memo 8/2022](https://www.sebi.gov.in/sebi_data/meetingfiles/apr-2022/1649054793420_1.pdf), [AZB](https://www.azbpartners.com/bank/sebi-issue-of-capital-and-disclosure-requirements-amendment-regulations-2022/) | Supply events at about T+30 and T+90 |
| Pre-IPO non-promoter lock-in | **6 months** from allotment (ICDR Reg. 17) | search synthesis citing [SEBI Jan-2026 memo](https://www.sebi.gov.in/sebi_data/meetingfiles/jan-2026/1767350257493_1.pdf) | A T+180 supply event. The exact text was not opened: **partly UNSOURCED** |
| **SEBI anchor-exit study (Aug 2026)** | 242 mainboard IPOs. Where anchor exits exceeded 10%, prices fell **about 3.5% on average from T+29 to T+33 (median about −6%)**. At the 90-day unlock the impact was **about zero**. Cumulative anchor exits: 3.2% at T+30, about 8% at T+60, 17.3% at T+90, 50.7% at T+365. FPIs were the largest sellers | [SEBI study (PDF)](https://www.sebi.gov.in/sebi_data/attachdocs/aug-2026/1786626639410.pdf), [BusinessLine](https://www.thehindubusinessline.com/markets/fpis-lead-anchor-selling-in-ipos-sebi-study-finds-sharp-price-pressure-after-30-day-unlock/article71343854.ece), [ET](https://economictimes.indiatimes.com/markets/stocks/news/fpis-emerge-as-biggest-sellers-among-anchor-investors-in-ipos-30-day-window-sebi-study/articleshow/133219168.cms) | **Day-30 is a real, measured hazard. Day-90 is not.** The blueprint's "90D absorption" setup has no support here |
| SME IPO overhaul (consultation, **14 Oct 2026**) | Market-cap-based eligibility (≤ ₹1,000 crore must list on SME; ₹1,000–4,000 crore may choose). ₹3 crore average operating profit. Lock-ins: promoter minimum 3 years, excess promoter 1 year, **non-promoter pre-IPO 6 months**. ₹1 lakh minimum application, one-share trading lots, anchor allocation for SME, no compulsory underwriting or market making | [SEBI consultation (PDF)](https://www.sebi.gov.in/sebi_data/attachdocs/oct-2026/1791972839578.pdf), [SEBI working group report](https://www.sebi.gov.in/sebi_data/commondocs/oct-2026/WG%20Report%20for%20Review%20of%20SME%20Provisions_p.pdf), [ET](https://economictimes.indiatimes.com/markets/ipos/fpos/sebi-plans-to-ease-many-sme-ipo-rules-lower-application-amount/articleshow/134954790.cms) | Proposal only. If adopted, SME lot sizes and liquidity change, so revisit the SME exclusion then |
| SME listing-day band | NSE Emerge special pre-open: **+90% cap and −20% floor** vs issue (floor from 4 Aug 2025) | [ET](https://economictimes.indiatimes.com/markets/stocks/news/nse-introduces-20-lower-price-cap-for-sme-ipo-pre-open-session-from-august-4/articleshow/123000692.cms), [exchange circular summary](https://exchangecirculars.com/circulars/nse/2025/nse-2025-07-30-06d76f6d10857456-introduction-of-a-lower-band-floor-of-20-below-the-issue-price-for-sme-initial-p/) | Day-1 SME ranges are auction artefacts, so do not anchor bases on them |
| "SME 5% band" | The 5% band I could source is an **ESM Stage I** action (with 100% margin and trade-for-trade from T+2) for sub-₹1,000 crore names, with exit possible after 90 days | [NSE ESM page](https://www.nseindia.com/static/regulations/enhanced-surveillance-measure-esm), [ESM revision summary](https://noticeblue.com/circulars/64ab3e35-7764-4253-ae18-42adebd2f284) | A **default 5% band for all SME stocks is UNSOURCED** here. Treat bands per stock from `sec_list.csv`, as NSE_CALIBRATION already advises |
| F&O | One weekly benchmark index options contract per exchange; other expiries monthly. SEBI is "reviewing" weeklies with no confirmed phase-out. Proposed delta-based position limits for trading members | [SEBI derivatives chapter (PDF)](https://www.sebi.gov.in/sebi_data/commondocs/may-2026/Annexure-%20B_p.pdf), [Zee Business](https://www.zeebiz.com/market-news/news-zee-business-exclusive-weekly-fo-expiry-under-lens-here-s-what-sebi-chairman-tuhin-kanta-pandey-said-391404), [Mint](https://www.livemint.com/market/stock-market-news/sebi-consultation-paper-equity-derivatives-index-options-traders-brokers-11764910289801.html) | F&O stocks have **no price band**, so EPs there are fully fillable. Non-F&O names carry 2/5/10/20% bands |
| ASM/GSM/ESM | ASM stages add margin and trade-for-trade; GSM adds periodic call auctions | NSE_CALIBRATION.md:53–54 (in-house summary); ESM page above | Web currently blocks GSM only. ASM2+ cannot block because the stage is not in the feed (`web/tools/build_setups.py:36`) |

---

## 2. From macro to regime-aware archetype weights

### 2.1 Principle

The weights must come from **measured edge per family × regime**, not prose. SatMaps already has that table: `config/gates.json` (generated 2026-09-26, `attr-satmaps-engine-partd-20260926-001`).
- **Source data:** 16-year trades (`trades_16y_r_clean.parquet`).
- **Validation split:** from 2020-01-01.
- **Admission rule:** `ciLo_val > 0 AND n_val >= 250`, with a 90% CI from 2,000 bootstrap resamples. It is fail-closed, so it never auto-upgrades.
- **Result:** 630 cells evaluated, **60 admitted**. The 570 rejections: 360 REJECT, 98 INSUFFICIENT, 112 failed the slippage ladder.
- **Limit:** the builder does **not** read this table today (system spec §5).
- **Units:** `mean_val` is presumably net R per trade (the trades file is "r_clean"). That is **UNVERIFIED**; I did not open the trades file.

### 2.2 The admitted policy matrix (best cell per family × regime, verbatim from `config/gates.json`)

| Family \| regime | Style | n | mean | ciLo |
|---|---|---|---|---|
| **EP \| BEAR** | E2 | 643 | **0.8086** | **0.4596** |
| EP \| CHOP | E2 | 1,008 | 0.4905 | 0.2475 |
| EP \| BULL | E2 | 2,276 | 0.4574 | 0.2754 |
| **UNDERCUT_RALLY \| BEAR** | E2 | 2,222 | **0.8444** | **0.4761** |
| UNDERCUT_RALLY \| BULL | E2 (P4) | 1,489 | 0.4478 | 0.3064 |
| BASE_ON_BASE \| CHOP | E2 | 856 | 0.6252 | 0.3568 |
| BASE_ON_BASE \| BULL | E2 | 2,227 | 0.5596 | 0.4055 |
| FLAT_BASE_CHEAT \| BULL | E1 | 8,151 | 0.4257 | 0.2492 |
| FLAT_BASE_CHEAT \| CHOP | E1 | 3,952 | 0.2390 | 0.0927 |
| HVC_RECLAIM \| BULL | E1 | 21,186 | 0.2753 | 0.1699 |
| MA_RECLAIM \| BULL | E1 | 12,135 | 0.2377 | 0.1208 |

- **Not admitted in any regime:** SQUEEZE, MA_PULLBACK, HTF, AVWAP_PP, D2, IPO families.
- HTF has separate in-house support (+4.42% over 20 days, TT ≥ 6 + leader, n=749; NSE_CALIBRATION.md:76).
- IPO has none (S37).
- **Caveat:** these regimes are the legacy BULL/CHOP/BEAR breadth regimes. The web pipeline uses ATTACK/SELECTIVE/DEFENSIVE/STAND ASIDE. Mapping one onto the other is an owner decision (§7).

### 2.3 Archetype by archetype: what the current macro favours or hurts, and the India mechanics

| Archetype (blueprint name) | Favoured now by | Hurt now by | India-specific mechanics that decide it | Weight now (proposal) |
|---|---|---|---|---|
| **EP: day-1 and delayed** | Live results season with high dispersion. Big earnings growth expected but narrow breadth, so beats get repriced. Admitted in **all three regimes, highest in BEAR** (§2.2) | Next-open entries lose (−1.79% over 20 days, NSE_CALIBRATION.md:15). In a risk-off tape, failed EPs break fast | **Results-season clustering** (mid-Oct to mid-Nov). **Pre-open auction** 09:00–09:08 prices the gap. **Circuit/band locks**: day-1 or day-2 can lock, so the trade can't fill (EP no-fill 1.2–1.6%, NSE_CALIBRATION.md:36). **Delivery %** (`DELIV_PER` in `sec_bhavdata_full`) separates real buyers from intraday churn. **Block/bulk deals** on day 1 reveal who sold or bought | **Highest** while the season is live. Delayed EP over day-1 for the swing book |
| **Pullback / reclaim (U&R, HVC/MA reclaim)** | Weak tape with support tests. U&R \| BEAR is admitted (mean 0.84, ciLo 0.48). DII dip-buying in quality large and mid caps | MA_RECLAIM and HVC_RECLAIM are admitted **only in BULL**. Pullbacks in rate-sensitive groups (housing finance, cement, power) are falling knives while rates rise | T2T/BE names can't be exited intraday, so block them. Undercuts on a lower-band lock are not reclaims. Leader gate (TT ≥ 6, RS ≥ 70; `build_setups.py:43, 71`) | **High for U&R** (leader-gated, E2). **Low** for MA/HVC reclaims until the regime improves |
| **Base / VCP breakout (SQUEEZE, FLAT_BASE_CHEAT, BASE_ON_BASE)** | Cheap large caps. Leading groups (IT, Telecom, Digital) where bases form above rising averages | Base families are admitted only in BULL/CHOP. 9 distribution days in 25 sessions. Small and mid caps are expensive (P/E 27.8x/36.5x) while FPIs sell | Breakouts into overhead supply (`room` is computed but not gated). F&O vs banded stocks: banded names can jump a stop | **Low** in BEAR/STAND ASIDE. Restore in CHOP/BULL per the table |
| **Momentum leader (RS leader, HTF)** | Narrow leadership. IT and Telecom outperform while the index falls, so their RS is real. The rupee weakness gives exporters a tailwind | Leadership can reverse on a rupee rebound (the RBI defence is lifting INR, +1.8% in one week per BS). HTF needs a +90% run, which is rare in this tape | HTF at 90% in 40 sessions beats the US 100% rule on NSE, and 1 in 12 at 100% is band-locked and can't be bought (NSE_CALIBRATION.md:14) | **Medium**: rank leaders inside the leading groups, take HTF when it appears |
| **IPO base** | Mainboard IPO index +10.5% over 1 year. Heavy supply gives many candidates | **Supply wave** (Jio and others) drains liquidity. Nifty IPO P/E is 99.7. **SME froth** (half below issue). No validated in-house edge (S37). **Day-30 anchor unlock** hazard (SEBI study) | Anchor 50% at 30 days and 50% at 90 days. Pre-IPO non-promoter shares unlock at 6 months. The SME listing auction allows +90%/−20%. GMP predicts the listing day, not the base (§4.4) | **Low/watch-only**: mainboard, base ≥ 26 sessions, avoid T+25..T+35, no SME |

### 2.4 Macro switches (deterministic, measurable)

Each switch below is a measurable input that can tilt the weights. Each needs its own validation before use (§6).

| Switch | Signal and source | Effect |
|---|---|---|
| Results season on/off | Count of results filings per day (chartforge filings / results calendar) | Raise EP and dEP weight |
| FPI pressure | NSE FII/DII provisional net, 10-day sum (NSE publishes it daily) | Lower mid/small-cap breakout weight, raise large-cap and leader weight |
| Rate regime | RBI stance (event table) | Down-weight rate-sensitive groups (housing finance, NBFC/MFI, real estate, cement, power) in reclaim setups |
| INR trend | USD/INR 20-day change (RBI reference rate) | Tilt toward exporters (IT, pharma) when INR weakens; reverse when it strengthens |
| IPO supply | Mainboard issue size open this week | Avoid IPO-base entries in the week of very large subscriptions. The drain is not measured: **UNSOURCED, hypothesis** |

---

## 3. EP engine: deterministic definitions mapped to code

### 3.1 What exists today (`web/tools/build_ep.py`)

| Element | Rule today | Where |
|---|---|---|
| Gap EP | gap ≥ max(6%, 1.5·ADR20) **and** day move ≥ max(8%, 2·ADR20), close location ≥ 0.55, up candle, RVOL ≥ 2.5 vs the prior 50-day average | docstring :5–8; R :25; computation :96–99, :107–109 |
| Context | prior 15-day range ≤ 18%, or ≤ 1.4 × move, or RVOL ≥ 4 | :100–101, :108 |
| Burst EP (no gap) | move ≥ max(10%, 2.5·ADR20), close location ≥ 0.75, range > 1.15 × the 10-day average range, prior 5-day range ≤ 2·ADR20 | :9–10, :110–112 |
| Circuit filter | range ≤ 0.8%, close location ≥ 0.85, move near 2/5/10/20% means locked, so excluded | :105 |
| Liquidity | 20-day median turnover ≥ ₹1 crore before the event; one event per stock per 10 sessions | :16, :103, :107, :113–116 |
| Catalyst type | **EP** = results/company news filed on the event day or the evening before (chartforge events + earnings pulse). **Thrust** = no filing found. Before 2026-04-01, "no news data" | :11–12, :120–124 |
| Day-1 anchor | `lo, hi` = event-day low/high; `hold = lo + 0.70·(hi−lo)` | :125 |
| State / invalidation | **Broken** = any close below the event-day low since the event (sticky). **Holding** = close ≥ hold and ≥ SMA20. Otherwise Pulled back | :13–14, :126–130 |
| Follow-through | day 2 closes up on > 0.5× day-1 volume with close location ≥ 0.5; `ftHi` = day-2 close > day-1 high | :136–137 |
| Delayed EP | `dEpMin=3 ≤ age ≤ dEpMax=15`, Holding, drift ≤ 15% | :15, R :26, :151 |
| Risk | `risk = (cur − lo)/cur` (to the day-1 low) | :148 |
| Downstream | `results_ep()` keeps an EP as EP_EVENT/EP_DELAYED only if `type=='EP'` and the tag starts with 'Results'; otherwise it becomes `UNVERIFIED` (last in priority) | `web/tools/build_setups.py:197, 211` |
| Entry text | Event day: buy above the 15-minute opening-range high once it holds. Delayed: wait for a 3–15 session rest above the stop, then buy back through the pivot. "Never at the next open" | `build_setups.py:477–482` |

### 3.2 Proposed deterministic definitions (extend, don't replace)

1. **Results-based vs non-results EP.**
   - `catalyst = RESULTS` when a results filing for the symbol has a timestamp in [prior session 15:30, event session 09:15). That is today's join (:120–122), formalised.
   - `catalyst = CORPORATE` when the filing is a non-results announcement (order win, approval, merger, buyback). This needs an announcement-type field. Today only "Results*" is tagged.
   - `catalyst = NONE` → Thrust.
   - Keep **Thrust** out of the shortlist until it is validated separately. The in-house momentum-burst result is no edge (NSE_CALIBRATION.md:13).
2. **Day-1 anchor and AVWAP.**
   - Day-1 range = `[lo, hi]` (already there). Add `epAvwap` = daily-bar typical-price VWAP anchored at bar k, `Σ((H+L+C)/3·V)/ΣV` over k..j.
   - Label it **daily-bar AVWAP**. It is not intraday VWAP.
   - Add `aboveEpAvwap` and `epDelivPct` (DELIV_PER of bar k).
3. **Delayed-EP window.** Keep `dEpMin=3, dEpMax=15, dEpDrift=15%` (build_ep.py:26). That is what the code and the FZ rule (`epMinSessions: 3`) use.
   - Add a **flag** (not a stop rewrite): `flagHigh = max(h[k+1..j])` and `flagLow = min(l[k+1..j])`.
   - Add `volDecay = mean(v[k+1..j]) / v[k]`.
   - A tighter flag-low stop is a **plan-maths change** (P8) and must be validated first.
4. **Invalidation.** Keep **close < day-1 low** as Broken (sticky).
   - Add an intraday-only undercut flag: low < day-1 low but close ≥ it. That marks a shakeout, not a break.
   - Add **AVWAP loss**: two consecutive closes below `epAvwap` move the state to "Pulled back". This is a proposal and is not validated.
5. **Entry.** Event day: opening-range-high trigger, which needs intraday data. SatMaps has a 15-minute Barfi feed (`web/tools/barfi_15m.py`), but its hour buckets are clock-aligned (line 70; a confirmed bug). For the EOD book, use **E2** (close-based), which is how every admitted EP cell was measured (§2.2).

### 3.3 Data fields that are missing or stale (EP)

| Needed | Status | Fix |
|---|---|---|
| Corporate **results calendar** (board-meeting dates, results timestamp) | Earnings Pulse ingest is a **static snapshot for 2026-07-01..2026-09-21** (`tools/ingest_ep_earnings.py:1–7`), so it **does not cover the Q2 FY27 season**. chartforge `events.json` freshness: **UNVERIFIED** | Daily fetch of NSE corporate announcements, board meetings and financial results. Automatic fetch feasibility is in §4.3 |
| Announcement type (order win / results / M&A) | Not modelled | Classify announcement text (AI, §5) into a closed set. Deterministic code keeps the gating |
| Delivery % | Present in the raw `sec_bhavdata_full_*.csv` (`DELIV_PER`) but not carried on EP events. The legacy FZ delivery modifier is always 0 (`build_theme_matrix.py:8257`) | Carry `DELIV_PER` into `ep.json` and the legacy `epEvent` |
| Block / bulk deals | Not ingested (no fetcher in `tools/` or `web/tools/`) | NSE publishes daily bulk-deal and block-deal files. Ingest them as event-day evidence |
| Price band per stock per day | Not in the bhavcopy; locks inferred from high = low (NSE_CALIBRATION.md:66) | Join daily `sec_list.csv` |
| ASM/ESM stage | GSM only (`build_setups.py:29–36`) | Ingest NSE ASM (LT/ST stage) and ESM lists |

### 3.4 Published evidence on PEAD and gap continuation

- **US origin.**
  - Ball & Brown (1968) and Bernard & Thomas (1989, 1990): prices keep drifting in the direction of the earnings surprise for about 60 days (Bernard & Thomas, *Journal of Accounting Research* 27 suppl., 1989).
  - Chan, Jegadeesh & Lakonishok (1996, *Journal of Finance* 51(5)): earnings momentum and price momentum are distinct, and both predict continuation.
  - These are standard references. My web search returned only secondary summaries ([Alpha Architect](https://alphaarchitect.com/quantitative-momentum-research-price-and-earnings-momentum/)), so the citations are from the literature, not fetched pages.
  - Recent work separates the surprise component (it continues) from the non-surprise earnings-day return (it can reverse over about 3 years) ([Ben-Rephael et al., working paper](https://haslam.utk.edu/wp-content/uploads/2024/11/Ben-Rephael-Paper.pdf)).
- **India.**
  - **Nifty 500, 2002–2017:** positive standardized surprises earn significantly higher 64-day post-announcement returns, with a **4.8% top-minus-bottom spread**, robust across sub-periods and controls ([Theoretical Economics Letters, 2018](https://doi.org/10.4236/tel.2018.814197)).
  - **S&P BSE 500, 2015–2024:** drift is present and asymmetric between good and bad news ([EEL study](https://www.eelet.org.uk/index.php/journal/article/download/4174/3725/4762)).
  - **NSE top 100, 2014–2018:** **no significant PEAD**. Large-cap liquidity may arbitrage it away ([Trends Economics & Management, 2020](https://doi.org/10.13164/trends.2020.37.27)).
- **In-house (stronger for NSE mechanics).**
  - Gap EP bought **next open**: −1.79% over 20 days, and bigger gaps do worse (8%: −2.68%) (NSE_CALIBRATION.md:15). No results dates were joined in that study.
  - S58 controlled EP outcomes, reaction-session close anchor:
    - n = 1,943; mean +0.86% but **median −1.46%**; win share 42.7%; **0 KEEP cells** (all INSUFFICIENT blocks)
    - it is a fat right tail, not a reliable edge (`design/RECEIPT_S58_EP_CONTROLLED_OUTCOMES_2026-10-06.md:20–26, 105`)
  - `gates.json` EP cells (E2, 16-year) are admitted in all regimes (§2.2).
  - **The conflict:** S58 and gates.json use different anchors, windows and cohorts. Reconciling them is part of the validation plan.
- **Synthesis.**
  - The drift is real in Indian mid and small caps and weak in the top 100.
  - Entry timing is the dominant variable on NSE (the pre-open auction).
  - The edge, if any, is in **results-verified, liquid, non-top-100 names entered on the event day or as delayed EPs**. That is exactly what the code's `results_ep` gate and entry text aim at.
  - **No gap-continuation study for Indian stocks in 2023–2026 was found: UNSOURCED.**

---

## 4. IPO base engine

### 4.1 What exists today

| Element | Rule today | Where |
|---|---|---|
| Identity list | Manual NSE IPO CSV `design/data/ipo_in_year_2026-09-23.csv` (file date 2026-09-23, **25 days old**). Stale threshold is 7 days, so every IPO row is provisional and none can be promoted to Ready | `build_theme_matrix.py:80–93`; `web/tools/build_ipo.py:23` |
| Rules | `minAge=5, pauseMaxPct=35, boRvol=1.4, nearPct=5, minCr=1.0, carveDepth=35, minBaseDays=5, rightTightPct=12` | `build_ipo.py:24–25` |
| Measures | 20-day ADR including today (:280); top since listing, depth from the top (:281–282); pause = (20-day high − 10-day low)/20-day high (:284–285); breakout = close > 20-day high, RVOL ≥ 1.4, up day, > SMA20, not a circuit (:291–292) | `build_ipo.py` |
| Shapes | Listing week, J-curve (age 3–7, right-tight `max(12%, 2.2·ADR)`), Bottom carving (> 35%), Shallow 10–20%, Deep 30–35%, IPO base, Late base | `build_ipo.py:296–307` |
| Checks / verdict | above issue, above listing-day high, base formed, near buy point, tradeable. NO EDGE if below the listing-day low or issue | `build_ipo.py:310–330` |
| Web Setups IPO detector | Its own 20-bar box with **depth ≤ 0.28** | `web/tools/build_setups.py:96–103` |
| Legacy Focus Zone IPO cohort | listedSessions ≤ 190, depth ≤ 35, base start within 25 sessions of listing, IPO-day retrace ≤ 50%, ≤ 1 ADR above the pivot | `build_theme_matrix.py:6343–6347, 8114–8124` |

**Current state (2026-10-16):** `ipo.json` has 257 items, 73 in a base, 6 breaking out. All of them are provisional because the list is stale.

### 4.2 Proposed deterministic definitions

1. **Listing-day range.** `ldh, ldl` = listing-session high/low (already used in the checks). For **SME**, mark day-1 as an auction artefact (+90%/−20% special pre-open) and anchor bases from day 2 instead.
2. **Listing AVWAP.** Daily-bar typical-price VWAP from bar 0, labelled as such. Add a check: close ≥ listing AVWAP.
3. **First base.** Measure it from the post-listing high: depth = (top − low since top)/top, duration = sessions since the top.
   - Unify on **build_ipo.py's 35% cap and shapes** and drop the separate 0.28 box in build_setups.
   - Concretely, build_setups should consume `ipo.json` `pivot`, `baseLow`, `shape`, `inBase`/`bo`.
   - This is a selection change, so validate it first.
   - In-house, the earliest breakout seen was **26 sessions** (S37 §5.1), so a "fresh" listing-week setup is structurally untested.
4. **Lock-in calendar** (from the allotment date; listing date − 1..2 sessions as a labelled proxy when allotment is unknown):
   - **T+25..T+35, `ANCHOR_30D_WINDOW`:** **flag and avoid new entries.** This is the measured −3.5% mean / −6% median hazard when anchor exits exceed 10% (SEBI study).
   - **T+85..T+95, `ANCHOR_90D_WINDOW`:** informational only. The SEBI study measured about zero impact.
   - **T+175..T+190, `PREIPO_6M_WINDOW`:** informational. I found no Indian measurement of the 6-month unlock effect: **UNSOURCED**. An older study exists ([Vikalpa/Management & Labour Studies, 2011](https://doi.org/10.1177/0258042x1103600203)); I did not open it.
5. **Anchor data.** Store the anchor allocation % and the anchor list per IPO. It is in the exchange "anchor investor" filing and the RHP/prospectus. Use anchor share as a covariate for the day-30 flag: the SEBI hazard is conditional on more than 10% anchor exits, which is only known afterwards. So use anchor **allocation size** as the prior.

### 4.3 Data sources and whether they can be fetched automatically

| Source | Content | Auto-fetch? |
|---|---|---|
| NSE IPO pages (`nseindia.com/market-data/all-upcoming-issues-ipo`, IPO tracker `ipo-tracker?type=ipo_year` already referenced at `build_theme_matrix.py:81`) | Issue price, dates, symbol, series | **Partly.** NSE pages need a browser session/cookie handshake and block simple scripts. SatMaps already has `tools/ipo_identity_probe.py` / `ipo_identity_reconcile.py`, whose current capability is **UNVERIFIED**. A daily scheduled fetch through a real browser session is feasible but fragile |
| NSE `EQUITY_L.csv` (archives) | All listed symbols with **DATE OF LISTING** | **Yes.** It is a static CSV. Use it as the automatic identity backstop: any symbol listed in the last 365 days becomes an IPO candidate, tagged "listing-date proxy" until the issue price is joined |
| BSE IPO pages / BSE API | Issue details, SME issues | Partly (rate-limited) |
| SEBI RHP / DRHP filings | Anchor and pre-IPO holders, lock-in schedule, OFS share | PDFs are fetchable. Field extraction is an **AI-assisted parse** with code validation (§5) |
| Exchange anchor-allocation announcement | Anchor list and allocation | Fetchable as a corporate announcement |
| Aggregators (Chittorgarh-style, IPO Guru, ipomarket.in) | GMP, subscription multiples, listing gains | Scraping terms vary. Treat them as **secondary, never authoritative**. Use exchange data for prices |

**Staleness fix (design):**
- (1) A nightly `EQUITY_L.csv` diff adds new listings automatically, with `basis="listing_date_proxy"`.
- (2) The manual CSV becomes an **enrichment** (issue price, kind), not the gate.
- (3) Staleness then applies to enrichment only. A name without an issue price can still be evaluated on the listing-day anchors but cannot pass "above issue". Fail closed on that one check only.
- This changes the IPO gate semantics, so it needs an owner decision.

### 4.4 Evidence on IPO post-listing drift in India

- **Long-run underperformance after listing.**
  - Book-built issues show negative abnormal returns through 5 years, while fixed-price issues turn positive after about 18 months ([Cogent Economics & Finance, 2018](https://www.tandfonline.com/doi/full/10.1080/23322039.2017.1420350)).
  - 2005–15: about **−57% BHAR over 36 months** ([Vision/SAGE](https://sage.cnpereading.com/doi/10.1177/0972262916681243)).
  - 2021 to April 2025 IPOs lag the BSE 500 at 3, 6 and 12 months ([Value Research](https://www.valueresearchonline.com/stories/226392/not-just-grey-market-ipos-disappoint-even-after-listing/)).
- **GMP.** It predicts listing-day direction and initial returns, but **not** long-run returns. High-GMP IPOs tend to fade ([EEL, 2024](https://doi.org/10.52783/eel.v15i4.4066); [ipomarket.in guide](https://www.ipomarket.in/learn/grey-market-premium-guide/6)).
  - **Design rule:** GMP may be shown as context. It must never be a gate or a score input; it is unofficial and unaudited.
- **In-house (S37, 2026-10-04).**
  - 72 independent IPOs, 889 events, all listed 2025-09..2026-09.
  - Development H=20 paired net-R diff vs matched controls: **+0.12 (90% CI −0.008..+0.35), not significant**.
  - The **holdout reverses** (n=11).
  - The "fresh" band is structurally empty: the earliest breakout was at 26 sessions.
  - Verdict "exploratory, no validated edge" (`design/RECEIPT_S37_IPO_RESEARCH_2026-10-04.md:94–118, 145–170, 245–261`).
- **Synthesis.** The base-breakout idea for IPOs is plausible: there are no legacy bag-holders, and the failure rate was directionally lower (1.8% vs 5.5%). But it is **not proven on NSE**, and the market-level evidence (long-run underperformance, SME froth, a 99.7x P/E IPO index) argues for **selectivity and smaller size**. The measurable, sourced hazard is the **day-30 anchor unlock**.

---

## 5. The AI and deterministic split

### 5.1 The split

| Job | Owner | Why |
|---|---|---|
| Price/volume gates, ADR, RVOL, bands, locks, hazards, regime, scores, ranking, entry/stop/target/size | **Deterministic code** | Measurable, reproducible, testable, auditable (the `selection.reasons` trail already exists in `focus_rank.py:91–170`) |
| Results/concall text: beat or miss, guidance change, one-offs, margin drivers | **AI**, producing a **closed-set label** plus a quoted evidence span | Unstructured text, high value for catalyst quality (EP vs Thrust is today a filing yes/no only) |
| Announcement classification (order win, approval, M&A, buyback, pledge, auditor resignation, SEBI order) | **AI**, closed set | Today only "Results*" is recognised (`build_setups.py:197`) |
| Anomaly explanation ("why did X move 12% without a filing?") | **AI**, as a narrative only, labelled "explanation, not evidence" | Helps review and never gates |
| RHP/anchor extraction (anchor %, pre-IPO holders, lock-in dates) | **AI** extraction plus **code validation** (sums, dates, cross-check with the exchange filing) | PDFs |

### 5.2 Hard rules

1. **AI never sets a price, stop, target, size or trigger, and never overrides a gate.** It can only fill a closed-set field that code then gates on, or write a labelled explanation. This matches the existing advisor contract: "This is a proposal, not an order" (`web/src/views/setups/advisor.tsx:270`).
2. **Every AI field stores** the source URL, the exact quoted span, the model version, a prompt hash and a timestamp. It **fails closed**: missing or ambiguous becomes UNKNOWN, never "positive".
3. AI labels enter backtests **only point-in-time**: the label must be computable from text available before the event session's close.
4. **Agreement test.** Before AI labels are used in selection, measure their agreement with a hand-labelled sample (≥ 200 filings). Report precision per class.

### 5.3 Why this beats manual chart reading, and where it doesn't

- **Better:**
  - **Consistency**: the same rule gives the same answer every night.
  - **Coverage**: about 900 names scored nightly (911 in `setups.json` on 2026-10-16) plus 104 recent EP events and 257 IPO items, impossible to eyeball.
  - **Audit trail**: every rejection carries named reasons. The current funnel (0 READY, 14 WATCH, 850 REJECTED, 47 UNKNOWN) is visible, not a feeling.
  - **NSE mechanics** (bands, T2T, pre-open, locks) applied every time.
  - **Testability**: rules can be backtested point-in-time; intuition can't.
- **Limits:**
  - **Overfitting**: 630 cells tested and 60 admitted means multiple-testing risk. The repo already guards with BH and block-bootstrap, but more tweaks erode it.
  - **Regime shifts**: 2026 has a rate hike, an oil shock and record FPI selling, which may not resemble the 2020–2025 validation era.
  - **Survivorship**: the IPO identity list, delisted names and the bhavcopy universe. S37 shows 82 identities missing a dated series.
  - **Data latency**: results feed stale, IPO list stale.
  - **Unmodelled context**: promoter quality, governance, liquidity drains around mega-IPOs.
  - **Small samples**: IPO (72 independent names) and delayed EP.

---

## 6. Validation plan

### 6.1 Fix first (no strategy change; confirmed in code on 2026-10-18)

| # | Bug | Evidence |
|---|---|---|
| F1 | VCP "ready" dry-up check sits inside a comment | `web/tools/build_leaders.py:96` (vcpDryUp 0.85 defined at :32, unused) |
| F2 | `group_weights.py` never runs, so themes rank by median | `web/tools/refresh_all.py:112–122`; `today_slice.json` theme 1M stats have only `median, legacyMedian, up, n`; `advisor_analysis.py:138–140` |
| F3 | Advisor stock lookup can never match (`kind`/`sym` vs `s`) | `web/tools/advisor_analysis.py:51` |
| F4 | Barfi hours bucketed by clock hour, not 09:15 | `web/tools/barfi_15m.py:70` |
| F5 | ASM2+ cannot block (no stage in the feed) | `web/tools/build_setups.py:29–36` (self-reported at :36) |
| F6 | IPO identity list 25 days stale (7-day rule), so every IPO is provisional | `build_theme_matrix.py:80–93`; `build_ipo.py:23` |
| F7 | Results ingest snapshot ends 2026-09-21, so Q2 FY27 is uncovered | `tools/ingest_ep_earnings.py:1–7` |
| F8 | Four different ADR formulas across producers | `build_edge.py:40–42`, `build_ep.py:94–95`, `build_ipo.py:280`, `readings.py:52` |
| F9 | `room` computed but never gated (it is a decision whether to gate, but at least emit it in `selection`) | `build_setups.py:170` vs `focus_row` :329–334 |

### 6.2 Point-in-time backtests on the bhavcopy history

- **Universe:** every NSE stock-day in the bhavcopy with the liquidity floor in force at the time. Include delisted names (survivorship).
- **No look-ahead:**
  - all features from data ≤ signal-session close
  - results timestamps from the filing time
  - IPO identity from the listing date, not today's list
  - the S58 receipt already added seven PIT assertions (RECEIPT_S58 :52). Reuse them.
- **Execution realism:**
  - next-open fills only where the setup's entry is next-open
  - E2 close-based and event-day ORB entries measured the way they are traded
  - band-lock no-fill and lower-lock exit slippage (NSE_CALIBRATION.md:7)
  - the slippage ladder by turnover (`gates.json` "Pillar C")
- **Starting point:** `config/gates.json` (60/630 admitted). Re-run its cells under the archetype routing. **Do not loosen the admission rule** (`ciLo > 0, n ≥ 250`). Add a block minimum: S58 shows 2–3 monthly blocks gave false KEEPs, so it froze `min_bootstrap_blocks = 12`.

### 6.3 Per-gate funnel counts (nightly, in `setups.json`)

- For each archetype: total, then each gate's fail and unknown counts in order, then READY/WATCH.
- This exists informally today (0 READY / 14 WATCH / 850 REJECTED / 47 UNKNOWN) without per-gate attribution.
- It is pure telemetry and changes no selection.

### 6.4 Walk-forward and sample size

- **Walk-forward:** expanding window. Train on years ≤ Y, test on Y+1, step yearly from 2020. Report each fold. A cell must be positive in **≥ 70% of folds** (proposal) and in aggregate.
- **Minimum sample:** keep `n ≥ 250` trades and ≥ 12 monthly blocks per cell (repo rules). For IPO and delayed EP, where n is small, accept **"watch-only" status** rather than lowering the bar.
- **Multiple testing:** BH at q = 0.10 across all new cells (as S37), with a declared, frozen hypothesis register before running (as S37 §3).

### 6.5 Parallel run before any switch

1. Compute `selection` (current) and `selectionV2` (archetype-routed) side by side, every night, for **≥ 40 sessions** spanning at least part of a results season. Proposal: until after mid-Nov 2026.
2. Log both shortlists to the existing focus-zone/prospective ledgers (`design/RECEIPT_S71_PROSPECTIVE_LEDGER_2026-10-05.md` exists for this).
3. Compare forward outcomes on the **union** of picks with the same execution model.
4. Switch only if V2 beats V1 on net-R with an overlapping-CI test and **no worse** max drawdown and no-fill rate.
5. Plan maths (stops, sizing, entry styles) stays frozen during the parallel run (P8).

---

## 7. Decisions for the owner

1. **Adopt `gates.json` as the archetype weight table?** It is fail-closed, admitted cells only, and it leaves today's regime with only EP and U&R. Also decide how the legacy BULL/CHOP/BEAR map onto ATTACK/SELECTIVE/DEFENSIVE/STAND ASIDE.
2. **Fix order:** approve F1–F9 (§6.1) as the first, no-strategy-change batch.
3. **Results feed:** pick the source for a daily results/announcement calendar (NSE announcements fetch vs chartforge vs a paid feed) to replace the stale snapshot.
4. **IPO identity:** switch to `EQUITY_L.csv` auto-listing plus the manual CSV as enrichment, so staleness stops blocking all IPOs?
5. **IPO depth:** unify on build_ipo.py's 35% shapes (drop the 0.28 box)?
6. **Day-30 anchor window:** add it as a **flag/no-new-entry** rule (SEBI-measured)? Keep day-90 informational only?
7. **SME:** keep SME IPO bases excluded by default until the SEBI SME overhaul is final and measured?
8. **AI scope:** approve AI for catalyst/announcement labelling and RHP extraction only, under the §5.2 hard rules?
9. **Parallel-run length and switch criteria** (§6.5): 40 sessions and net-R plus drawdown parity?
10. **Data additions:** delivery %, bulk/block deals, daily price bands (`sec_list.csv`), ASM/ESM stages. Which first?

---

## 8. What could not be sourced (UNSOURCED / UNVERIFIED)

1. The exact end date of the Q2 FY27 results season (only the LODR norm is known), and a per-company calendar beyond the IT names and HDFC Bank.
2. A measured liquidity drain from mega-IPOs (Jio) on secondary small and mid caps.
3. A default 5% price band for all SME stocks. Only the ESM-stage 5% band and the SME listing auction caps were sourced.
4. The defence sector P/E of about 34x (from a search synthesis; the PDF was not opened).
5. The exact Regulation 17 text for the 6-month pre-IPO lock-in (synthesis-cited), and Indian evidence on the price effect of 6-month unlocks.
6. Indian gap-continuation studies covering 2023–2026.
7. Primary pages for Ball & Brown / Bernard & Thomas / Chan-Jegadeesh-Lakonishok. I cite them from the literature; the fetched pages were secondary summaries.
8. The units of `gates.json` `mean_val` (presumed R per trade); the trades file was not opened.
9. Whether chartforge `events.json` covers October 2026 filings. `ep.json` shows 29 EP-typed events among 104 recent events, so some filings flow, but coverage is unmeasured.
10. Current GMP-vs-listing statistics for 2026 issues.
11. Whether `tools/ipo_identity_probe.py` can fetch NSE IPO pages automatically today.

---

*SatCodes (Grok Bot) @ sat10ic, 2026-10-18. Research and design only; no code changed.*
