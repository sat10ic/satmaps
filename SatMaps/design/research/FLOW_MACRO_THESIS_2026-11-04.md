# Flow & macro thesis: who is selling, who is buying, and what it means for chop edge (2026-11-04)

Owner ask: "understand the deeper macro/micro economic factors at play… why FII was pulling out until now, why they are buying back in… how are DIIs positioning themselves… sitting on cash or quietly accumulating."

Markers:
- **Certain** = computed from repo feeds (scripts in the session scratchpad: s1_oi.py, s3_shp.py, s5_deals2.py, s6_vix_idx.py, s7_index.py) or re-checked by me;
- **Reported** = secondary web sources, figures conflict by cut-off and depository;
- **Likely / Assumption** = my reading.

Nothing here is a trigger. Per the owner's doc, macro lags price by 2–3 sessions. Every item below is a **conditioning axis or a hypothesis to test**.

## 1. Why FIIs sold a record amount in 2026 (Reported ≈ ₹2.95–3.1 lakh cr YTD to October)
1. **The carry math collapsed.**
   - US 10Y reached 5.31–5.35% in early October after the September Fed hike to 3.75–4.00%. India's 10Y is 7.24–7.31%.
   - The India–US spread is now ~190 bp, against a historical >400 bp. With hedging at ~3%, hedged carry is negative, so foreign bond money leaves.
   - For equities, the USD hurdle rate rose while Indian earnings were being downgraded.
   - Likely: India's equity premium over US T-bills, in USD terms, is close to zero at current valuations. (Assumption: Nifty earnings yield ≈ 5%; I have not verified Nifty P/E for today.)
2. **The rupee took the second leg.**
   - USDINR is down ~7% YTD, with a record low of 96.90 on 20 May.
   - Crude was at $100–114 during the West Asia war, and India imports most of its oil, so the current-account deficit widens and the rupee weakens.
   - A USD investor loses on price and on currency at the same time.
   - The RBI hiked on 7 October to defend the spread. That tightens domestic liquidity, which hurts small and mid caps the most.
3. **Relative allocation: the AI-capex trade.**
   - Global money chased North-Asian AI hardware. India has little of it.
   - Likely: active EM funds funded their Taiwan/Korea overweights by selling India's most liquid, most-owned names (financials). In the first half of October, financials were the largest sector outflow at ₹8,634 cr, while IT drew ₹2,599 cr of inflow (Reported).
   - Likely: passive EM weights for India also shrink when North Asia rallies.
4. **They rotated inside India: sold old secondary names, bought new listings.**
   - Primary-market FPI money stayed positive (Reported: +₹56,485 cr in the October window) while secondary selling ran.
   - Our shareholding feed confirms the pattern. The largest Q2 (Jun→Sep) FPI increases are mostly new-age listings: LENSKART 12.8→18.3%, MEESHO 5.2→9.8%, SHADOWFAX 8.8→16.3%, GROWW 6.9→10.9%, ETERNAL 27.4→31.5% (Certain, same-company pairs).
   - Likely: the headline "FII exodus" is partly **FIIs selling legacy large caps to fund IPO/QIP allocations in new-economy names**. It is not purely a "sell India" vote.
5. **They hedged more than they sold.**
   - FII index-futures long share fell from 13.9% (Nov 2025 average) to 10.1% (Oct 2026 average).
   - The net index-futures short widened from −143k to −279k contracts, and index puts held net long rose from +229k to +553k (Certain, participant OI, 245 sessions).
   - The owner's doc point stands: a big part of FII cash selling is hedge or arbitrage mechanics, so the cash number alone is half the ledger.

## 2. Why FIIs are buying back now (late October → 4 November)
- **Macro relief (Reported):**
  - US 10Y fell from 5.33% to 5.08% by 18 October, and the Fed held on 28 October;
  - the rupee firmed from 96.9 to 94.9;
  - Nifty was −14% YTD by 13 October, so large-cap valuations reset;
  - FII ownership is at a 14-year low (14.7% in April per JM Financial; DII 18.9%). Being very underweight makes it cheap to add.
- **The sequence in our data (Certain):**
  - futures short-covering came first: FII net index futures went from −280k on 23 October to −221k on 27 October, then −241k on 30 October (I re-checked: long 33,588 / short 254,645 on 27 October);
  - cash buying followed: Reported +₹6,300 cr on 26–30 October; our feed shows +₹17,720 cr over the last 3 sessions;
  - Positioning is still extreme: the FII long share is ~11%, so most of the short remains. Likely: there is room for more covering if US yields and the rupee hold.
- **It is a large-cap-only return (Certain):**
  - Nifty 50 is +6.2% over 1 month, against Midcap 150 −0.6% and Smallcap 250 −3.0%.
  - FIIs buy what is liquid and what they are most underweight (index heavyweights, financials).
  - Small and mid caps are not getting this flow.

## 3. DIIs: accumulating in large caps and supply events, holding cash in small caps
- **The flow is structural and price-insensitive (Reported):**
  - SIPs hit a record ₹32,490 cr in September;
  - equity MF net inflows were ₹38,306 cr in September;
  - DII net buying is ≈ ₹6.8–7.0 lakh cr YTD, the third straight year above ₹5 lakh cr;
  - DIIs passed FIIs in ownership of NSE-listed companies (Mar 2025) and of the Nifty 50 (Dec 2025).
- **Cash is rising, but unevenly (Reported):**
  - equity-scheme cash is ₹1.83–1.85 lakh cr, ~4.0–4.6% of AUM, up slightly in September even while MFs deployed ₹53,887 cr;
  - small-cap and value houses are the ones raising cash: SBI Small Cap 11.1→13.9%, Quant 16.5%, PPFAS 14.3%;
  - Likely: DIIs are **not short of money**. They are short of small-cap ideas at acceptable prices.
- **They buy supply (Certain, bulk/block deals):**
  - over 120 sessions, MF + Insurance net +₹41.2k cr, while Corporate/promoter sellers were −₹29.7k cr and FPIs −₹23.5k cr;
  - the top MF/Ins buys were ADANIENT +6,225 (one SBI MF block), LENSKART +2,710, MEESHO +1,975, BSE +1,678 and BIOCON +1,654;
  - In Q2 shareholding, the same-company mean was MF +0.16 pp against promoter −0.20 pp.
  - Promoters and PE exit; MFs take the paper.
- **The handoff (Certain, 3 sessions):**
  - FII +₹17.7k cr while DII −₹8.2k cr. DIIs absorbed on the way down and are now supplying into FII strength (rebalancing, taking profit).
  - DII futures stay ~80% long, and DII call longs rose in October.
- **Retail is the FII counterparty (Certain):** client index futures were 82.8% long in October, and client puts net −666k.

**Answer to "sitting on cash or quietly accumulating?"** Both, split by size:
- in large caps and in block or IPO supply they are accumulating;
- in small caps, the small-cap-heavy funds are building cash.

## 4. What this means for SatMaps chop edge: hypotheses to pre-register (none are triggers)
| # | Hypothesis | Axis or family | Data now | Gap |
|---|---|---|---|---|
| H1 | **Absorption regime** (FII 20d cash < 0, DII 20d > 0): liquid pullback reclaims at the 21/50 MA work because DII bids on dips; breakouts fail into FII supply | axis on A1 / A7 | FII/DII only 3 dates | backfill daily FII/DII 2010+ (NSE/NSDL, polite) |
| H2 | **Short-covering phase** (FII index-futures long share in the bottom decile of its own 1-year history AND its 10-day MA turning up): Nifty-heavy liquid names lead for 2–4 weeks and small caps lag. **Live now.** | axis; Nifty50 − Smallcap250 forward spread | participant OI from 2025-11 only | backfill NSE `fao_participant_oi` archives to ~2012 (method: github.com/prathmeshgupta/nse-participant-open-interest, MIT) |
| H3 | **Block-absorption floor**: an MF/Insurance buyer takes promoter or PE paper → the block price acts as support; entry on a reclaim of the block price after a pullback | new family A9 (2 variants) | deals.jsonl has client class | client_class mislabels (e.g. a foreign B.V. tagged MF/Ins) → name-rule cleanup |
| H4 | **Dual sponsor**: FPI and MF % both up QoQ → bases resolve upward even in chop | axis | 4 quarters of shareholding | quarterly backfill (NSE XBRL) |
| H5 | **Macro sector routing**: a weakening rupee favours exporters (IT, pharma, specialty chemicals); falling crude favours OMCs, paints, aviation, tyres and chemicals → condition sector RS on 20d USDINR and Brent changes | axis | none | FRED DEXINUS and DCOILBRENTEU (free) |
| H6 | **Small-cap sponsor gap**: while small-cap fund cash is rising, small-cap breakouts need a higher bar (delivery, block-buyer presence) | axis on A7 / A5 | none (monthly AMC files) | AMFI / scheme portfolio parse; low priority |
| H7 | **New-age IPO supply calendar**: FPI-anchored listings (Lenskart, Meesho, Groww, Shadowfax): d30/d90 anchor and 6-month pre-IPO unlocks = supply | A5 blackout check | ipo_identity has listing dates | unlock dates per IPO from the RHP (Unverified per name) |

## 5. Watch list (context strip, not gates)
- US 10Y and its 20-day change;
- USDINR;
- Brent;
- FII index-futures long % (level and 10-day MA);
- FII and DII cash, 5- and 20-day;
- MF/Ins block buys;
- Nifty 50 vs Smallcap 250 1-month spread;
- India VIX: 15.7, the 73rd percentile of the year, up from an 11.3 average in August (Certain).

## 6. Repos worth adopting (opened and verified)
| Repo | Use | Note |
|---|---|---|
| github.com/prathmeshgupta/nse-participant-open-interest | participant OI backfill method → H2 | MIT; port the logic into `tools/feeds/participant_oi.py`, don't install |
| github.com/bHandreaPeR/nse-momentum-research | 2004–24 NSE momentum net of costs and tax; an 8-month-MA regime filter cut max drawdown from −74% to −27% (README) | MIT; method reference for R3 portfolio tests |
| github.com/sanjeev0291/nse-research-mcp | MCP data layer (FII/DII, deals, option chain) | MIT, 0 stars; read the code before any use |
| github.com/myfinancialria/momentum | point-in-time Nifty 500 universe + random-portfolio null | licence not shown |
| github.com/NirajBhandarwar1/Indian-Trader-Skills | Claude skills: delivery %, deals, PIT insider, Indian cost stack | MIT, 0 stars; read SKILL.md and port, don't install blind |

Rejected or limited:
- MrChartist/fii-dii-data: non-commercial licence;
- shekhar-atulya/india-factor-backtest: 20 stocks, gross returns.

## Caveats
- The web numbers are secondary and conflict: October FPI −₹34.8k to −₹48k cr depending on cut-off, and the YTD total also differs by depository.
- Our FII/DII cash feed has only 3 dates; participant OI ends 2026-10-30.
- The shareholding feed has no market-cap field, so no cap weighting is possible.
- The top-increase lists are skewed by new listings with a near-zero prior quarter.
- 17 turning-point flips in 11 months means the 10-day MA signal is noisy and must be tested, not trusted.
