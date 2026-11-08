# Intraday and 1–2 day microstructure tactics: catalogue and NSE mapping

Compiled 2026-10-31. Scope: non-HFT tactics for a retail NSE cash trader with Dhan minute bars, live quotes, depth and daily bhavcopy.

**Markers.** Certain = read on a primary or official page this session. Likely = consistent across several secondary sources, or one source I could not cross-check. Unverified = single weak source, or I could not find it. Assumption = my design choice, to be tested.

**Honest limits.** NSE's own circulars (CMPT72373 and others) timed out, so every 2026 structural fact below is Likely at best; re-read them before coding. Paper results are the authors' backtests, and I did not open the full texts. I found no peer-reviewed NSE-specific test of ORB, gap-fill or last-half-hour momentum.

---

## 0. Regime break: 2026 NSE changes that invalidate naive backtests (Likely)

| Date | Change | Source |
|---|---|---|
| 26 Dec 2025 | Zerodha MIS auto square-off moved to 3:25 (equity) and 3:26 (F&O). Brokers set their own times. | [Zerodha Z-Connect](https://zerodha.com/z-connect/updates/changes-to-the-auto-square-off-timings-for-equity-and-fo) (Certain for Zerodha) |
| 3 Aug 2026 | Closing Auction Session (CAS) for "Category I" stocks, meaning stocks with F&O contracts. Continuous trading ends 3:15. CAS runs 3:15–3:35. | [Zerodha bulletin quoting NSE](https://zerodha.com/marketintel/bulletin/439989/introduction-of-closing-auction-session-cas-in-the-equity-cash-segment-and-certain-modifications-in-the-pre-open-auction-session), [SAHI](https://www.sahi.com/blogs/closing-auction-session-cas-explained-nse-bse-closing-price-rules-2026), [IIFL](https://www.indiainfoline.com/knowledge-center/online-share-trading/closing-auction-session-cas-explained) (Likely) |
| 3 Aug 2026 | F&O segment trades to 3:40. Cash post-close session 3:50–4:00 at the closing price. | [Zerodha bulletin](https://zerodha.com/marketintel/bulletin/439989/introduction-of-closing-auction-session-cas-in-the-equity-cash-segment-and-certain-modifications-in-the-pre-open-auction-session), [Angel One](https://www.angelone.in/news/market-updates/nse-extends-equity-derivatives-trading-hours-till-3-40-pm-starting-august-3-2026-set-to-introduce-closing-auction-session-in-equity-cash-segment) (Likely) |
| 7 Sep 2026 | Pre-open split: 9:00–9:05 market and limit orders, 9:05–9:10 limit only. Random close 9:08–9:10. Matching to 9:12. Normal trading 9:15. | [Zerodha bulletin](https://zerodha.com/marketintel/bulletin/439989/introduction-of-closing-auction-session-cas-in-the-equity-cash-segment-and-certain-modifications-in-the-pre-open-auction-session), [INDmoney](https://www.indmoney.com/blog/stocks/nse-pre-open-session-rules-changes) (Likely) |

**CAS mechanics (Likely, [SAHI](https://www.sahi.com/blogs/closing-auction-session-cas-explained-nse-bse-closing-price-rules-2026)).**
- Trades from 3:00 to 3:15 set the reference price.
- 3:20–3:25 takes market and limit orders, with an indicative price and imbalance published.
- 3:25–3:30 is limit orders only, with a random freeze between 3:28 and 3:30.
- Matching runs 3:30–3:35 at one equilibrium price.
- The band is ±3% of the reference price.
- Stop-loss orders are cancelled automatically when CAS starts.
- Non-F&O stocks trade to 3:30 and keep the VWAP-of-last-30-minutes close.

**Closing price before CAS.** The official close was the VWAP of trades in the last 30 minutes (Likely; [IIFL](https://www.indiainfoline.com/knowledge-center/share-market/what-is-the-closing-price), [SAHI](https://www.sahi.com/blogs/closing-auction-session-cas-explained-nse-bse-closing-price-rules-2026)). It still applies to non-F&O stocks. If there are no trades in that window, the last traded price is used.

**Consequences.**
1. Minute-bar history before 3 Aug 2026 (continuous to 3:30) and after it (F&O stocks stop at 3:15) are different regimes. Split train and test at that date. Do the same at 7 Sep for the open.
2. "Last half-hour" signals (§T6) must be redefined for F&O stocks.
3. Whether Dhan's candles include the auction print after 3:15 is Unverified. Check a live day.
4. The bhavcopy close is now an auction price for F&O stocks and a VWAP for the rest. Daily-close-based signals mix two definitions.

---

## 1. NSE facts the tactics depend on

### 1.1 Sessions, bands, series

| Item | Fact | Marker / source |
|---|---|---|
| Pre-open | 9:00–9:15 call auction; the equilibrium price becomes the open. If none is found, the first normal-market trade is the open. Covers equity, SME, REITs and InvITs. Older explainers say only Nifty 50 / Sensex 30, so eligibility is contested. | Likely: [INDmoney](https://www.indmoney.com/blog/stocks/nse-pre-open-session-rules-changes), [Tickertape (2022)](https://www.tickertape.in/blog/?p=3410) |
| Pre-open band | Same as the normal market; 20% in older sources. | Likely: [NSE page via search](https://www.nseindia.com/static/products-services/equity-market-pre-open) |
| F&O pre-open | Started 8 Dec 2025 for current-month single-stock and index futures. | Likely: [Angel One](https://www.angelone.in/news/market-updates/nse-to-start-pre-open-trade-in-equity-derivatives-from-december-8-2025) |
| Special pre-open | IPOs and relistings only. No price bands. | Likely: [NSE page via search](https://www.nseindia.com/static/products-services/equity-market-special-pre-open-session) |
| Continuous session | 9:15–15:30 (F&O stocks to 15:15 since 3 Aug 2026; see §0). | Likely |
| Price bands | Non-F&O stocks sit in 2%, 5%, 10% or 20% bands. F&O stocks have no fixed band but have a dynamic operating range; sources conflict on the detail. Re-banding is periodic, e.g. about 230 stocks on 22 May 2026. | Likely: [Business Standard](https://www.business-standard.com/amp/article/markets/nse-revises-circuit-limits-of-over-1-400-scrips-113110700488_1.html), [Kotak Neo](https://www.kotakneo.com/news/market-news/nse-price-band-revision-stock-volatility-update/) |
| T2T / BE | Trade-for-trade securities allow no netting, so an MIS round trip is not possible. Six securities moved to T2T with a 5% band on 13 Nov 2025. | Likely: [circular mirror](https://rhnvrm.github.io/stock-market-circulars/circulars/nse/2025/nse-2025-11-10-43c68fef9ae830d1-trade-for-trade) via search. Exclude T2T, BE, ASM and GSM names from any intraday universe. |
| F&O ban | A stock enters the ban at 95% of MWPL and exits below 80%. Since 8 Dec 2025, open interest is measured as futures-equivalent (delta-adjusted) and checked at least four random times a day. In ban: no fresh positions. Existing positions are squared off best-effort after 14:00 if the hedge breaches. | Certain/Likely: [Angel One](https://www.angelone.in/announcements/market/position-limits-for-stocks-in-ban-period-for-fo-segment-w-e-f-december-8-2025), [Angel One explainer](https://www.angelone.in/knowledge-center/futures-and-options/what-is-f-and-o-ban) |
| Impact cost | Nifty 50 membership needs average impact cost ≤0.50% on a ₹10 crore basket, 90% of observations. | Certain: [Nifty Indices methodology via search](https://niftyindices.com/resources/index-concepts/impact-cost) |
| Expiry | NSE's only weekly index contract is Nifty 50, expiring Tuesday since 1 Sep 2025. Bank Nifty, FinNifty and Midcap Select are monthly, last Tuesday. | Likely: [Angel One](https://www.angelone.in/news/market-updates/why-nifty-expiry-changed-to-tuesday), [Business Today](https://www.businesstoday.in/markets/stocks/story/nse-receives-sebi-nod-for-tuesday-expiry-bse-thursday-480736-2025-06-17) |

### 1.2 Square-off (evidence of a square-off effect)

- Dhan states equity MIS auto square-off at 15:10 (before CAS) and derivatives at 15:25 (Certain, [Dhan](https://dhan.co/support/general/market-session-status-and-timing/what-are-the-dhan-intraday-auto-square-off-timings/), [Dhan CAS FAQ](https://dhan.co/support/general/market-session-status-and-timing/can-i-place-an-mis-intraday-order-during-cas/)). SAHI lists 15:10 for CAS stocks and 15:23 for non-CAS stocks (Likely).
- Before CAS, brokers squared off equity MIS between about 15:10 and 15:25 ([Kotak](https://kotaksecurities.com/support/what-are-the-auto-square-off-timings-for-open-intraday-positions), [Zerodha](https://zerodha.com/z-connect/updates/changes-to-the-auto-square-off-timings-for-equity-and-fo)).
- **Evidence of a measurable square-off price effect on NSE: none found (Unverified).** The mechanism is plausible and unmeasured. Treat it as a hypothesis to test on your own minute bars.

### 1.3 Costs: current stack (round-trip arithmetic done two ways)

| Component | Delivery | Intraday | Source |
|---|---|---|---|
| STT | 0.1% buy and 0.1% sell | 0.025% sell only | Certain: [Zerodha charges](https://zerodha.com/charges); Likely: [Tax2Win](https://tax2win.in/guide/securities-transaction-tax-stt). Budget 2026 changed derivatives only. |
| NSE transaction charge | 0.00307% each side | 0.00307% each side | Zerodha page (Certain). A mirror of NSE/FA/73061 gives ₹306.99 per crore from 1 Mar 2026 (Likely, [mirror](https://rhnvrm.github.io/stock-market-circulars/circulars/nse/2026/nse-2026-02-27-f0042baf6ef37ea8-revision-in-transaction-charges)). It was 0.00297% from 1 Oct 2024 ([Zerodha](https://zerodha.com/marketintel/bulletin/391488/revision-in-transactions-charges-from-1st-october-2024)). |
| SEBI fee | ₹10 per crore | ₹10 per crore | Certain: Zerodha |
| Stamp duty (buy side) | 0.015% | 0.003% | Certain: Zerodha |
| GST | 18% on brokerage, SEBI fee and transaction charge | same | Certain: Zerodha |
| Brokerage (Zerodha reference) | ₹0 | lower of 0.03% or ₹20 per order | Certain: Zerodha. **Dhan's own schedule: Unverified (not fetched).** |
| DP charge | ₹15.34 per scrip on a delivery sell | none | Certain: Zerodha. Broker-specific. |

**Per ₹1 lakh traded each way (route 1, rupees):**
- Intraday: STT 25 + stamp 3 + transaction charge 6.14 + SEBI 0.20 + GST on (6.14 + 0.20) = 1.14 gives ₹35.48 statutory (about 3.55 bps round trip). Adding Zerodha brokerage of ₹40 plus ₹7.20 GST gives about ₹82.7, about 8.3 bps.
- Delivery: STT 200 + stamp 15 + transaction 6.14 + SEBI 0.20 + GST 1.14 + DP 15.34 gives about ₹237.9, about 23.8 bps. Without DP it is 22.25 bps.
- Route 2 (bps): intraday 2.5 + 0.3 + 0.614 + 0.02 + 0.114 = 3.548 bps, which matches. Delivery 20 + 1.5 + 0.614 + 0.02 + 0.114 = 22.25 bps, which matches.

**Implication.** Holding a cash position overnight costs about 22 bps round trip against about 3.5 bps statutory intraday. A 1–2 day cash strategy needs an average gross edge well above 25 bps per trade. Any overnight tactic (§T15) must clear this, or use futures, which have a different cost stack that is out of scope here.

### 1.4 What the SEBI intraday study shows

[SEBI study, July 2024, FY19/FY22/FY23](https://www.sebi.gov.in/reports-and-statistics/research/jul-2024/study-analysis-of-intraday-trading-by-individuals-in-equity-cash-segment_84946.html); [press release](https://www.sebi.gov.in/media-and-notifications/press-releases/jul-2024/sebi-study-finds-that-7-out-of-10-individual-intraday-traders-in-equity-cash-segment-make-losses_84948.html). I read the figures through a secondary mirror, [TaxGuru](https://taxguru.in/sebi/sebi-study-finds-7-10-individual-intraday-traders-equity-cash-segment-losses.html), which itself flags internal inconsistencies, so mark these Likely.

- 71% of individual intraday traders lost money in FY23 (65% in FY19, 69% in FY22).
- Loss-makers' trading costs were 57% of their losses. Profit-makers' costs were 19% of their profits.
- Very frequent traders (over 500 trades a year): 80% lost.
- Profit-makers averaged 51 trades a year against 72 for loss-makers. They had larger average trade size and lower cost ratios.
- Traders present in all three years: 54% were loss-makers.
- Over-60s: 53% were loss-makers. Under-20s: 81%. The under-30 figure is 76% in the summary and 81% in the detail.
- The sample is the top 10 brokers, about 86% of individual clients ([Business Standard](https://www.business-standard.com/amp/markets/news/over-70-intra-day-traders-incur-losses-during-fy23-reveals-sebi-study-124072401110_1.html)).
- **What distinguished winners:** lower frequency, larger size, and costs eating a smaller share of gross P&L. This is correlation from a cross-section, not a tested causal rule. It supports few, selective, cost-aware trades.

### 1.5 Retail algo rules (what a personal system may do)

- SEBI circular of 4 Feb 2025 ("Safer participation of retail investors in algorithmic trading"). Timeline extended by a 30 Sep 2025 circular. Full applicability from 1 Apr 2026 ([Taxscan](https://www.taxscan.in/top-stories/sebi-extends-timeline-for-retail-algo-trading-framework-full-implementation-from-apr-1-2026-1433982), [Upstox](https://upstox.com/news/market-news/financial-regulations/sebi-extends-timeline-for-retail-algo-trading-framework-sets-glide-path-for-brokers/article-182285/)) (Likely).
- Algo providers must work through registered brokers. Retail users register one primary and one backup static IP with the broker ([Antsheel](https://antsheel.com/blog/sebi-retail-algo-trading-rules-2026-india/)) (Likely).
- Algos below about 10 orders per second are treated as low-frequency and do not need separate exchange registration; the broker's checks still apply. Strategy-ID order tagging is broker-implemented (same source, Likely). The exact scope of the 10 OPS rule is Unverified.
- **Dhan-specific key and IP policy: Unverified. Read Dhan's current API terms before going live.**
- A minute-bar, few-orders-per-day personal system sits far below the threshold.

### 1.6 Dhan data available (Certain, [Dhan historical docs](https://dhanhq.co/docs/v2/historical-data/))

- Intraday candles: 1, 5, 15, 25 and 60 minute. Up to 5 years of history. 90 days per request. Fields: open, high, low, close, volume, timestamp, optional open interest for derivatives.
- Daily candles back to listing.
- An older Python client doc says 5 trading days only ([PyPI](https://pypi.org/project/dhanhq)); I trust the official REST page.
- Depth: 20-level NSE equity and derivatives depth over WebSocket, up to 50 instruments per connection; a 200-level feed for one instrument per connection ([Dhan 20-depth](https://dhanhq.co/docs/v2/20-market-depth), [full depth](https://dhanhq.co/docs/v2/full-market-depth/)) (Certain per search; byte layouts Unverified).
- **No historical depth was found (Unverified). Depth tactics need forward collection, which starts the clock from today.**
- Minute bars have no aggressor side. Order-flow measures from them are proxies only.

---

## 2. Common backtest harness (referenced by every test spec)

1. **Signals.** Compute only on completed bars. Entry at the next bar's open plus slippage. Never fill at the signal bar's close.
2. **Limit orders.** Fill only if price trades through the limit by at least one tick. No fill on touch. Add a queue-position haircut for passive orders (Assumption).
3. **Stops.** Stop-market triggers on a bar low or high crossing. Fill at the worse of the stop and the next open. If stop and target both lie inside one bar, assume the stop hit first.
4. **Slippage tiers (Assumption, calibrate with depth snapshots).** Tier A Nifty 50. Tier B other F&O stocks. Tier C non-F&O. Start grid 2 / 5 / 10 bps per side, plus half the 1-minute high–low range for market orders in the first 5 minutes and the last 15 minutes.
5. **Costs.** The §1.3 stack, exactly, with the broker brokerage.
6. **Forced exit.** All MIS flat by 15:10 (Dhan equity). Exits after 15:15 for CAS stocks are not available in continuous trading.
7. **Universe.** Exclude T2T, BE, ASM, GSM and ban-list names, bands of 5% or below, and anything failing a liquidity floor.
8. **Splits.** Walk-forward. Hard boundaries at 3 Aug 2026 and 7 Sep 2026. Report per-regime.
9. **Statistics.** Report net R per trade, trades per year, hit rate, and cost as a share of gross. SEBI winners had low cost-to-gross ratios, so report that ratio explicitly. Apply a multiple-testing correction across parameter grids (Assumption).

---

## 3. Tactic catalogue

### T1. Opening range breakout (ORB), Crabel / Zarattini–Aziz
- **Cites.** Crabel 1990, *Day Trading with Short-Term Price Patterns and Opening Range Breakout* ([listing](https://oxfordstrat.com/trading-strategies/narrow-range/)); [Zarattini & Aziz 2023, SSRN 4416622](https://papers.ssrn.com/abstract=4416622); [CXO review](https://www.cxoadvisory.com/technical-trading/day-trading-with-an-opening-range-breakout-strategy); [replication](https://www.mql5.com/en/blogs/post/776235). Crabel's original stretch formula: Unverified.
- **Mechanism.** Early order-flow imbalance after overnight news sets the day's direction; the range break confirms it.
- **Rule (paper, per the replication).** Direction = colour of the first 5-minute candle. Enter at the second candle's open. Stop at the first candle's far side. Target 10× risk or the close. On NSE: first candle 9:15–9:20, entry 9:20, flat by 15:10.
- **Evidence.** QQQ and TQQQ, 2016–2023; the authors assumed $0.0005 per share commission and no spread or slippage ([CXO](https://www.cxoadvisory.com/technical-trading/day-trading-with-an-opening-range-breakout-strategy)). Independent replication on NQ, SPX, Dow, DAX and FTSE CFDs, 2015–6/2026: gross +0.13 R on NQ, net after spread and slippage between −0.08 and +0.002 R, no market distinguishable from zero (single blog, Unverified). Indian tests found are blogs only ([marketcalls](https://www.marketcalls.in/?p=31235), Unverified).
- **NSE adaptation.** The 9:15 open is a pre-open auction print, so the first candle's open is not a continuous-market price. Use 5- and 15-minute bars. Minimum stop distance must exceed 2× round-trip cost: 8.3 bps with Zerodha-like brokerage, so skip any day where the opening-candle range is under about 20 bps. The ≥2× rule is the replication's own filter; the 20 bps figure is my arithmetic (Assumption). Stocks only. Index ORB needs futures.
- **Data.** Dhan 5-minute and 1-minute bars; pre-open price from live quotes, forward-collected. No depth.
- **Test spec.** Run the harness on F&O stocks, 2021 onward. Entry is the 9:20 bar open plus Tier-A/B slippage. Stop is the first-candle opposite extreme with a minimum-risk floor. Compare variants: 5/15/30/60-minute ranges, a target of 10R versus the close, and fixed R. Report net R by regime split. Reject if net R is not above zero with a confidence interval after the grid correction.
- **Grade.** Gross effect: Likely. Net after realistic costs: Unverified, and the replication points negative.

### T2. Stocks-in-Play ORB with relative volume (RVOL) filter
- **Cites.** [Zarattini, Barbon & Aziz 2024, SFI RP 24-98](https://ideas.repec.org/p/chf/rpseri/rp2498.html); [CXO summary](https://www.cxoadvisory.com/individual-investing/intraday-trading-of-overactive-stocks-via-opening-range-breakout/).
- **Mechanism.** News-driven stocks with abnormal early volume have persistent informed flow. Trading only those concentrates the ORB effect.
- **Rule.** Screen: price above $5, 14-day average volume at least 1M, ATR above $0.50. Rank by first-5-minute volume divided by the same-window average of the prior 14 days. Trade the top 20 with the 5-minute ORB (CXO and QuantConnect summaries, Likely). NSE analogue (Assumption): rank F&O stocks by the 9:15–9:20 volume ratio to the prior 14 days' same window, and take the top N.
- **Evidence.** More than 7,000 US stocks, 2016–2023. Top-20 portfolio: Sharpe 2.81, alpha 36%, net total return above 1,600% against 198% for passive S&P 500 (authors, "after transaction costs", assumptions not in the abstract). A 5-minute range beat 15, 30 and 60 minutes (QuantConnect thread, Unverified).
- **NSE adaptation and what breaks.** The universe is about 200 F&O stocks, not 7,000, so there are fewer high-RVOL names per day. Opening-window volume includes the auction print; define it consistently (Assumption). NSE has no easy "news" tag. Use bhavcopy and corporate-action calendars as a proxy.
- **Data.** Dhan 1-minute volume for the first five bars across 14 prior days. Bhavcopy for ADV.
- **Test spec.** Rank daily at 9:20 from the five 1-minute bars. Take top 5, 10 and 20. Enter at the 9:20 bar open. Stop at the first-candle extreme, exit at the close or 15:10. Use harness costs. Report net R by RVOL decile and check the decile slope is monotone. Compare against unfiltered T1 on the same days.
- **Grade.** Direction of effect: Likely. Net magnitude on NSE: Unverified.

### T3. Opening drive: gap-and-go versus gap-fade (1-day horizon)
- **Cites.** [CXO "Gap: reversal or continuation" (SPY 1993–2025; results paywalled)](https://cxoadvisory.com/technical-trading/gap-reversal-or-continuation); [Heston, Korajczyk & Sadka 2010](https://econpapers.repec.org/RePEc:bla:jfinan:v:65:y:2010:i:4:p:1369-1407).
- **Mechanism.** News-backed gaps continue; gaps from thin pre-open flow with no news revert. Practitioner claims say low-volume gaps fill more often ([Bitget wiki](https://www.bitget.com/wiki/do-stocks-fill-gaps), weak source).
- **Rule (Assumption, not from a source).** Gap = 9:15 auction open versus previous close, in multiples of 20-day ATR. Gap-and-go: gap ≥ 1 ATR and RVOL (T2) high; enter on the first 5-minute high break. Fade: gap ≥ 1 ATR with low RVOL; enter on the first 5-minute low break, target the previous close.
- **Evidence.** I could not retrieve verified gap-fill statistics. Fill rate depends on the definition of "fill" (any touch versus close), so quoted percentages are not comparable. **Do not use quoted fill rates.** Measure your own.
- **NSE adaptation.** The call auction is a real price-discovery event, but the 7 Sep 2026 change (limit orders only after 9:05) alters pre-open participation. Price bands cap gaps for 5% and 10% band stocks. Adjust previous closes for corporate actions.
- **Data.** Bhavcopy previous close, pre-open indicative prices (live quotes, forward-collected), Dhan 1-minute bars.
- **Test spec.** Bucket gaps by size, RVOL and regime (pre/post 7 Sep 2026). Measure open-to-15:10 return with entry at the 9:20 bar open, and fill rate under three definitions. A 1–2 day variant (hold if the close is in the top third of the day range) must clear the 22 bps delivery cost.
- **Grade.** Unverified on NSE. A design for a measurement, not a known edge.

### T4. VWAP trend, reclaim and pullback
- **Cites.** [Zarattini & Aziz, "VWAP: The Holy Grail for Day Trading Systems", SSRN 4631351](https://concretumgroup.com/volume-weighted-average-price-vwap-the-holy-grail-for-day-trading-systems/); [QuantConnect reproduction](https://www.quantconnect.com/terminal/cache/embedded_backtest_0cab7e083e99d5a372e02fe882bbf078.html); Berkowitz, Logue & Noser 1988 on VWAP as a benchmark (not retrieved).
- **Mechanism.** Institutions benchmarked to VWAP buy below it and sell above it, so VWAP acts as a flow anchor. A stock holding above VWAP with rising VWAP shows persistent net buying.
- **Rule.** The paper uses a VWAP crossover on QQQ and TQQQ (exact entry and exit rules: Unverified). My spec (Assumption): long when the 5-minute close is above VWAP and VWAP slopes up for 6 bars. Reclaim: price loses VWAP, then closes back above on volume above the 20-bar average. Pullback: touch within 0.25 ATR of VWAP and close back above. Stop below the pullback low. Exit at 15:10 or on a VWAP loss.
- **Evidence.** QQQ and TQQQ, 2018–2023. Reported results conflict: over 8,000% on a leveraged product ([Wikipedia](https://en.wikipedia.org/wiki/Andrew_Aziz)) versus Sharpe about 2.10 and about 671% on QQQ in a QuantConnect comment. Author-affiliated promotion exists. Treat as Unverified.
- **NSE adaptation.** Compute VWAP from the 09:15 open, excluding the pre-open auction volume (Assumption). Use the 1-minute bars' volume. Dhan bars carry volume but no per-trade data, so VWAP from bar typical price is an approximation.
- **Data.** Dhan 1- or 5-minute bars with volume. No depth.
- **Test spec.** Harness with next-bar fills. Limit entries at the VWAP touch fill only if price trades through by one tick. Report trades after 10:15 only versus all day, and measure turnover. Net edge must beat 8.3 bps per round trip.
- **Grade.** Unverified.

### T5. Anchored VWAP (Brian Shannon)
- **Cites.** Shannon, *Maximum Trading Gains with Anchored VWAP* ([listing](https://www.desertcart.com.ar/products/516402267); [AlphaTrends podcast notes](https://alphatrends.net/archives/podcast/cmt-associations-fill-the-gap-featuring-brian-shannon/)). Book rules: not retrieved.
- **Mechanism.** VWAP anchored at an event (earnings gap, swing low, breakout) is the average cost of everyone who bought since. Holders above it are in profit and tend to hold; a decisive close below flips them to sellers. Podcast notes credit the original idea to Paul Levine (Likely).
- **Rule (Assumption).** Anchor at the last earnings-gap day or the 52-week breakout bar. Buy a pullback to the AVWAP on a 15-minute close back above. Stop on a daily close below. Hold 1–2 days with a daily AVWAP stop.
- **Evidence.** None peer-reviewed found; practitioner method only (Unverified).
- **NSE adaptation.** Anchors can come from bhavcopy: results-day gaps, bulk-deal days, index inclusion days. Anchor on daily bars, enter on Dhan minute bars. An overnight cash hold pays delivery cost, so use it only for multi-day swings.
- **Data.** Daily and 5/15-minute bars; bhavcopy delivery quantity.
- **Test spec.** Event study of gap-up results days in the F&O universe. Record the next three pullbacks to the AVWAP and enter at the following bar's open. Compare with a random-level pullback control at matched distance, net of delivery cost if held overnight.
- **Grade.** Unverified.

### T6. Intraday momentum: first half-hour predicts the last half-hour
- **Cites.** [Gao, Han, Li & Zhou, JFE 129(2), 2018](https://econpapers.repec.org/RePEc:eee:jfinec:v:129:y:2018:i:2:p:394-414); [Alpha Architect summary](https://alphaarchitect.com/2014/08/attention-prop-traders-the-first-half-hour-of-trading-predicts-the-last-half-hour/); [Heston, Korajczyk & Sadka, JF 2010](https://econpapers.repec.org/RePEc:bla:jfinan:v:65:y:2010:i:4:p:1369-1407).
- **Mechanism.** Late-informed investors and rebalancers trade in the direction of the morning's move. Same-clock-time cross-sectional continuation also lasts about 40 days.
- **Rule.** Predictor: the return from the previous close to 10:00 (the first half-hour of the day, measured from the previous close). If positive, long the last half-hour; if negative, short or cash. NSE adaptation (Assumption): for F&O stocks, the last tradable half-hour is now 14:45–15:15 continuous trading, with MIS exit by 15:10 on Dhan.
- **Evidence.** S&P 500 ETF, 1993–2013: R² about 1.6% in sample and about 1.2% out of sample, stronger with volatility and volume. A gross strategy of 6.3% annualised against −0.5% for always holding (secondary, indicative). Cross-country: significant in 12 of 16 markets. A replication notes the effect is concentrated in extreme opening moves and too small to exploit after frictions ([search summary](https://www.cxoadvisory.com/?p=25481), Likely). No Nifty or NSE test found.
- **NSE adaptation and what breaks.** The CAS split removes the old 15:00–15:30 continuous window for F&O stocks, and the paper's "last half-hour" no longer exists. Square-off at 15:10 on Dhan means the final tradable entry is about 14:40. Test two horizons: 14:30–15:10 (MIS-tradable) and, for index-level, Nifty futures.
- **Data.** Dhan 1- or 5-minute bars, previous close from bhavcopy.
- **Test spec.** Pre-CAS: regress 14:45–15:15 return on the 9:15–9:45 return from the previous close, by stock and pooled. Post-CAS: re-estimate on 14:30–15:10. Trade only stocks above a volume floor. Use harness fills at the 14:30 bar open and exit at the 15:10 bar open. Costs 8.3 bps will likely dominate an R² of 1%; require net positive.
- **Grade.** Established on US ETFs (Likely). NSE: Unverified.

### T7. Closing auction, imbalance and "power hour"
- **Cites.** [Bogousslavsky & Muravyev, J. Financial Markets 2023](https://thepluto.substack.com/api/v1/file/06bdf231-3aea-4e3a-8ca1-d5ef6ead54f9.pdf); NSE CAS sources in §0.
- **Mechanism.** Index funds and benchmarked passive money trade the close. Auction prices can deviate from the closing quote midpoint and revert quickly, almost completely on average (Likely).
- **Rule (Assumption).** For F&O stocks, compare the indicative CAS price (published from 15:20) with the 15:15 reference VWAP. A large indicative gap with a one-sided imbalance may revert the next morning or be arbitraged by the auction itself. Orders in CAS are limit/market in 15:20–15:25, then limit only.
- **Evidence.** US only. Auction prices revert; imbalance information aids price discovery. NSE CAS is about three months old, so no usable history exists.
- **NSE adaptation and what breaks.** Dhan's 15:10 MIS square-off means an MIS trader cannot be in CAS; participation needs a CNC position at delivery cost. Stop orders are cancelled at CAS start. Whether Dhan streams the CAS indicative price and imbalance: Unverified.
- **Data.** Live quotes and depth 15:15–15:35, forward-collected; bhavcopy next-day open.
- **Test spec.** Collect 3 to 6 months of 15:15–15:35 snapshots for F&O stocks. Compute indicative-to-final difference and next-day return, and test fading the close relative to the reference VWAP at 22 bps overnight cost. A collection task before it is a backtest.
- **Grade.** Unverified; new regime.

### T8. NR7 / inside-bar breakout with an intraday trigger
- **Cites.** Crabel 1990 (above); [Oxford Strat NR7 testing](https://oxfordstrat.com/trading-strategies/narrow-range/); [Luxalgo NR4/NR7](https://www.luxalgo.com/library/concept/nr4-nr7-narrow-range-bars.md).
- **Mechanism.** Volatility contraction precedes expansion.
- **Rule.** NR7: today's range is the narrowest of the last 7 days. Next day, buy a break above the open plus a stretch, or sell below. Inside-bar: today's range is inside yesterday's. Intraday trigger (Assumption): the first 15-minute break of the NR7 day's high or low after 9:30. Stop at the opposite extreme or 1 ATR.
- **Evidence.** Oxford Strat reports NR7 is not tradeable alone after costs and does better with NR length 6 or more (Likely, vendor test).
- **NSE adaptation.** Daily setup from bhavcopy after close, intraday trigger next day. A 1 ATR target easily clears 8.3 bps when ATR is above about 1.5% (my arithmetic, Assumption).
- **Data.** Bhavcopy OHLC; Dhan 15-minute bars.
- **Test spec.** Flag NR4/NR7/inside-bar days over the F&O universe, enter at the open of the bar after the break, and compare with a non-NR control on the same days. Report net R and the share of failed breaks.
- **Grade.** Unverified after costs.

### T9. Failed-breakout fade, prior-day high/low sweeps, momentum ignition
- **Cites.** [Osler, NY Fed SR 125](https://fraser.stlouisfed.org/files/docs/publications/frbnysr/frbny_sr125.pdf) and [SR 150](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr150.html); [SEBI Jane Street order, Jul 2025 coverage](https://www.business-standard.com/amp/markets/news/sebi-bars-jane-street-orders-rs-4844-cr-disgorgement-market-manipulation-125070400081_1.html).
- **Mechanism.** Stop-loss orders cluster at round numbers and obvious extremes such as the prior day high and low; triggering them accelerates a move (Osler, FX). A sweep that finds no follow-through then reverses.
- **Rule (Assumption).** Price trades beyond PDH or PDL by at least a tick and 0.1 ATR, then closes back inside within 2 to 3 five-minute bars on volume above the 20-bar average. Enter the fade at the next bar's open. Stop beyond the sweep extreme. Target the VWAP or the opposite side of the opening range.
- **Evidence.** FX stop clustering and cascade speed (Osler). Equity evidence: none found. I retrieved no rigorous academic or SEC definition of momentum ignition (Unverified). Treat it as a risk to detect (a sharp thin-depth move that fully reverses), not a tactic to copy; inducing it is manipulation.
- **NSE adaptation.** Equity stops are broker-held, so clustering differs from FX. Check round-number clustering at ₹5, ₹10 and ₹50. Price bands truncate cascades.
- **Data.** Dhan 1- and 5-minute bars; depth only for confirmation.
- **Test spec.** Event study of every PDH/PDL breach. Label accepted (3 bars beyond) or failed, then measure the next 30-minute and close returns, entering at the next bar's open. Use only information available at the entry bar, since "failed" is obvious in hindsight.
- **Grade.** Unverified on equities.

### T10. Market Profile: initial balance, POC, value area, 80% rule
- **Cites.** Dalton, *Mind Over Markets* (1990); [value area and 80% rule overview](https://therighttrader.com/learn/volume-and-order-flow/value-area); [Marketcalls on the 80% rule](https://www.marketcalls.in/market-profile/market-profile-how-to-play-80-percentage-rule.html).
- **Mechanism.** Auction theory: price rotates toward fair value. The value area holds about 70% of volume (about one standard deviation by design). The initial balance (first hour) range sets the day's frame.
- **Rule.** 80% rule: the open is outside the prior value area, it re-enters, and holds inside for two consecutive 30-minute periods; the target is the opposite side of the prior value area. On NSE the initial balance is 9:15–10:15 (Assumption).
- **Evidence.** The "80%" success rate is claimed by educators and is Unverified. A skeptical source calls it a classroom checklist ([TheRightTrader](https://therighttrader.com/learn/volume-and-order-flow/value-area)).
- **NSE adaptation.** Minute bars have no price-level volume. Approximation: spread each bar's volume across its high–low range (Assumption), which blurs POC for gappy small caps. The 9:15 auction print can distort the first bar.
- **Data.** Dhan 1-minute bars.
- **Test spec.** Build the prior-day value area per stock. Count 80%-rule setups and the fraction reaching the opposite edge, entering at the bar after the second 30-minute hold. Compare with a shuffled-value-area control, net of costs.
- **Grade.** Unverified.

### T11. Order-flow proxies from bars (tick rule, bulk volume classification, delta)
- **Cites.** [Easley, López de Prado & O'Hara, RFS 2012 (BVC)](https://econpapers.repec.org/RePEc:oup:rfinst:v:25:y:2012:i:5:p:1457-1493); [Chakrabarty et al., JFE 2016 on tick rule versus BVC](https://econpapers.repec.org/RePEc:eee:jfinec:v:120:y:2016:i:2:p:269-285); Lee & Ready 1991 (not retrieved).
- **Mechanism.** The side of the aggressor, not the traded volume, carries information.
- **Rule (Assumption).** Bar delta ≈ volume × (2×Φ(Δclose/σ) − 1) (BVC form). Alternative: close-location value (close − low)/(high − low) × volume. Signal: price makes a new high while cumulative delta does not (divergence), used as a filter on T1, T4 or T9.
- **Evidence.** ELO report BVC up to 91% accurate; an independent critique found BVC inferior to the tick rule on individual trades and VPIN poor at signalling toxicity ([Andersen & Bondarenko via search](https://econpapers.repec.org/RePEc:eee:jfinec:v:120:y:2016:i:2:p:269-285)). Mixed.
- **NSE adaptation.** Bars give no aggressor side. Depth snapshots allow a better proxy (best bid versus ask depletion) but only going forward. Bar delta is a weak filter, not a standalone signal.
- **Data.** Dhan 1-minute bars (proxy); 20-level depth (forward only).
- **Test spec.** Add delta divergence as a condition to T1/T4/T9 and measure net R with and without it on the same signals. Reject if the gain is not out-of-sample significant.
- **Grade.** Unverified as an edge.

### T12. Midday reversal / lunch lull
- **Cites.** Indian volatility pattern: [Sampath & Gopalaswamy 2020, J. Emerging Market Finance](https://econpapers.repec.org/RePEc:sae:emffin:v:19:y:2020:i:3:p:271-295); [Singh & Gangwar, Nifty futures 2011–2018](https://mpra.ub.uni-muenchen.de/89689/1/MPRA_paper_89689.pdf); [Agarwalla & Pandey (IIMA)](https://www.iima.ac.in/publication/whether-cross-listing-stock-specific-and-market-wide-calendar-events-impact-intraday).
- **Mechanism.** Volume and volatility are high at the open and close and low midday (Nifty futures lowest 11:00–12:00). Moves that happen on thin volume mid-session revert; breakouts attempted in the lull fail more often.
- **Rule (Assumption).** Between 11:30 and 13:30, fade moves above 1.5× the stock's typical 30-minute range that occur on below-median time-of-day volume, targeting VWAP.
- **Evidence.** A U-shaped volume and volatility pattern is documented on NSE tick data (Likely); one older study reports a "reverse J" instead. A midday return reversal on NSE: no study found (Unverified).
- **NSE adaptation.** Thin midday volume widens slippage, so apply a worse tier here.
- **Data.** Dhan 5-minute bars, a 60-day time-of-day volume median.
- **Test spec.** Enter the fade at the bar after a qualifying move, target VWAP, time stop 45 minutes. Compare with the same signal in the first and last hours.
- **Grade.** Unverified.

### T13. Intraday mean reversion to VWAP bands
- **Cites.** Heston, Korajczyk & Sadka (short-term reversal from liquidity imbalances lasting under an hour, [arXiv](https://arxiv.org/pdf/1005.3535.pdf)).
- **Mechanism.** Temporary liquidity imbalances push price off VWAP and revert within the hour.
- **Rule (Assumption).** Band = VWAP ± k × rolling standard deviation of (price − VWAP). Fade a close outside k = 2 on a volume spike, target VWAP, stop at k = 3, time stop 30 minutes.
- **Evidence.** US stocks, in-sample (Likely). NSE: Unverified.
- **NSE adaptation.** Works on range days and loses on trend days (T1/T4 are the opposite bet), so it needs a regime filter, e.g. opening-range expansion.
- **Data.** Dhan 1-minute bars.
- **Test spec.** Grid k ∈ {1.5, 2, 2.5}, time stops, regime filter. Limit entries fill only if price trades through by a tick. Report trend-day tail losses separately.
- **Grade.** Unverified.

### T14. Pairs and sector rotation, intraday
- **Cites.** [Gatev, Goetzmann & Rouwenhorst, RFS 2006](https://econpapers.repec.org/RePEc:oup:rfinst:v:19:y:2006:i:3:p:797-827) (daily; up to 11% annualised excess return, 1962–2002).
- **Mechanism.** Co-moving stocks diverge on idiosyncratic flow and re-converge; sector leadership rotates through the day.
- **Rule (Assumption).** Rank sector groups by return from the open and go long the strongest names in leading sectors. Pairs: z-score of the log price ratio over 60 bars, enter at |z| ≥ 2, exit at 0.
- **Evidence.** Daily US pairs were profitable historically. Intraday studies exist for Brazil and oil stocks (Likely, abstracts only). NSE intraday: none found.
- **NSE adaptation.** Cash shorting is intraday-only via MIS, so both legs are flat by 15:10. Two legs double the cost (about 8.3 bps per leg, Zerodha-like). Long-only sector leadership is easier.
- **Data.** Dhan 5-minute bars for stocks and Nifty sector indices.
- **Test spec.** Pre-select pairs from a formation period with no look-ahead. Trade both legs at next-bar opens with tier slippage. The spread move must exceed two-leg cost.
- **Grade.** Unverified.

### T15. Overnight versus intraday returns; BTST (1–2 day)
- **Cites.** [Lou, Polk & Skouras, JFE 134(1), 2019](https://researchonline.lse.ac.uk/id/eprint/119010).
- **Mechanism.** Momentum profits accrue overnight; reversal and several other anomalies accrue intraday. Institutions prefer to trade intraday against momentum.
- **Rule (Assumption).** Hold winners overnight and flatten intraday reversal trades by the close. For stocks closing in the top decile of daily range on high volume, hold to the next day's 9:20 and exit.
- **Evidence.** US, 14 strategies. The authors warn that trading costs will make the overnight/intraday exploitation much less attractive (Likely).
- **NSE adaptation and what breaks.** The cost wall: delivery round trip is 22.25 bps (23.8 with DP) against about 3.5 bps statutory intraday, so a 1–2 day cash tactic needs over 25 bps average gross per trade. Overnight gaps also hit price bands and ban-list events. The F&O close is now an auction price (§0).
- **Data.** Bhavcopy, Dhan daily bars.
- **Test spec.** Close-to-open versus open-to-close decomposition for the F&O universe by signal decile. Enter at the price you can actually get (15:15 reference or the 15:35 auction), exit at the next 9:20 open, net of delivery cost. Report break-even edge and hit rate.
- **Grade.** US effect Likely; NSE net: Unverified, and the cost wall makes it unlikely in cash.

### T16. Expiry-day behaviour and index-linked stock moves
- **Cites.** [SEBI interim order on Jane Street, 3 Jul 2025 (coverage)](https://www.business-standard.com/amp/markets/news/sebi-bars-jane-street-orders-rs-4844-cr-disgorgement-market-manipulation-125070400081_1.html), [Business Today](https://www.businesstoday.in/markets/story/sebi-cracks-down-on-jane-street-in-landmark-derivatives-market-case-484348-2025-07-11); expiry rules in §1.1.
- **Mechanism.** SEBI alleged Bank Nifty was supported in the morning through constituents and futures, then pulled down in the afternoon, on 18 Bank Nifty expiry days and 3 Nifty days between Jan 2023 and Mar 2025 (allegation; Jane Street disputes it). It shows that expiry days can have large index-constituent flows. Whether that implies a tradable pattern is untested.
- **Rule.** None to copy. Use as a filter: skip or shrink T1, T4, T13 on Nifty heavyweights after 13:00 on Tuesday weekly expiry until measured.
- **Evidence.** Regulatory allegation only. No clean NSE study of expiry-day cash-stock behaviour found (Unverified).
- **NSE adaptation.** Weekly expiry is Nifty 50 only, on Tuesday, so Bank Nifty constituents lost weekly expiry from 20 Nov 2024 (Likely) and earlier data is another regime. The 15:40 F&O close also changes the late-session cash–futures link.
- **Data.** Dhan 1-minute bars for Nifty heavyweights, with expiry-day flags.
- **Test spec.** Compare T1/T4 signals on expiry versus non-expiry days, split at 20 Nov 2024 and 1 Sep 2025, looking at net R by hour.
- **Grade.** Unverified.

### T17. Price-band "magnet" and F&O-ban events
- **Cites.** [Chari & Inamdar, NSE price limits delay price discovery (abstract)](https://icmai-rnj.in/index.php/rb/article/view/117598); [Pacific-Basin Finance J. 2020 (China) via search](https://scholars.hkbu.edu.hk/en/publications/the-magnet-effect-of-circuit-breakers-and-its-interactions-with-p/); F&O ban sources in §1.1.
- **Mechanism.** Limits may attract price toward them as traders rush before they bind (magnet), or delay price discovery. An F&O ban stops new positions and forces unwinds.
- **Rule (Assumption).** Do not trade within 1% of a band limit. Do not initiate in stocks with futures-equivalent open interest near the ban threshold, since a ban removes liquidity and triggers best-effort square-offs after 14:00.
- **Evidence.** One Indian abstract says NSE price limits delay price discovery. Magnet evidence elsewhere is mixed; a Chinese study found a six-fold increase within 3% of the limit (Likely). A blog claims NSE tick data shows no magnet (Unverified).
- **NSE adaptation.** Bands change on NSE's schedule, so keep a dated band table per stock. Circuit-prone stocks are mostly outside F&O.
- **Data.** NSE band list, daily MWPL file, Dhan 1-minute bars.
- **Test spec.** Event study of price paths approaching 2%, 1% and 0.5% of the band, and around ban entry and exit. A band-hit exit cannot be filled, so model it as a gap loss.
- **Grade.** Unverified.

---

## 4. Priority for NSE (before testing)

Ranked by (a) fit to Dhan minute data, (b) survival of the 8.3 bps intraday cost, (c) whether the regime break kills the history, (d) the SEBI finding that winners trade less and keep costs small.

| Rank | Tactic | Why |
|---|---|---|
| 1 | T2 Stocks-in-Play ORB with RVOL | Selective (few trades a day), the only candidate with a published net-of-cost headline, uses F&O stocks that can fill |
| 2 | T3 Gap with RVOL, go versus fade | Pre-open auction gives a clean gap measure; costs are intraday; unmeasured on NSE, so cheap to test |
| 3 | T4/T5 VWAP and anchored VWAP | Low turnover, trend-aligned, usable on 5/15-minute bars |
| 4 | T8 NR7 / inside-bar with an intraday trigger | Daily setup from bhavcopy gives few trades |
| 5 | T9 PDH/PDL sweep and failed-breakout fade | Cheap to measure, simple events, no new data |
| 6 | T6 Intraday momentum, redefined to 14:30–15:10 | Strongest academic pedigree; needs the new window re-estimated |
| 7 | T14 Long-only sector leadership | Avoids short-leg constraints |
| 8 | T7 Closing auction (CAS) data collection | New, unarbitraged regime, but only a data-collection task for now |

Not recommended in cash: T15 (22 bps wall), T10/T11 as standalone signals (use as filters), T13 without a regime filter.

---

## 5. Gaps, conflicts and what to do next

1. NSE primary circulars (CMPT72373, FA/73061) not retrieved; check them against §0 and §1.3.
2. Dhan items unverified: equity brokerage, static-IP and API-key policy, whether candles include the post-15:15 auction, whether CAS indicative prices stream.
3. Conflicts: Zerodha square-off pages (3:20 / 3:25 / 3:26) versus Dhan 15:10; pre-open eligibility (all equity versus Nifty 50 only); SEBI under-30 loss share (76% versus 81%); VWAP-paper returns (8,000% versus 671%).
4. No NSE-specific peer-reviewed evidence for ORB, gap-fill, last-half-hour momentum, magnet effect or square-off pressure, and no verified gap statistics. Each is a measurement task.
5. No historical depth, so depth tactics start with forward collection. Slippage tier values in §2 are placeholders until calibrated.
