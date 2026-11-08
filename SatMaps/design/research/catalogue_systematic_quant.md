# Catalogue: systematic strategies, 1 day to ~4 weeks, translated for NSE daily data

Compiled 2026-10-31 by a delegated research pass. Search tools returned abstracts and secondary summaries, not full papers, so most effect sizes below are abstract-level.

## 0. How to read this

**Markers.** `[C]` Certain = the claim appeared in a source retrieved this session, cited as [Rn]. `[L]` Likely = consistent secondary signals, or standard knowledge not re-verified. `[U]` Unverified = from memory or not retrieved; test before relying on it. No number appears without one of these markers or a citation.

**Hard limits of this pass.**
- No full-text India paper on the 1-week reversal, volume premium, F&O-OI predictability or delivery-qty predictability was found. Those cells say "none found", which does not mean "no effect".
- Several India items are practitioner backtests (freefincal/BacktestIndia, Capitalmind, Quantpedia summaries). They are vendor-conflicted or secondary, and labelled so.
- Full fetches of SSRN, IIM and SAGE pages were blocked (403/timeouts). Where a number came from a search summary I say so.

**Global caveat.** McLean-Pontiff study 97 published predictors and report post-publication decay of the average anomaly. The search summaries gave about 32-35%, and I could not confirm the 26%/58% split often quoted [C, R33]. Treat every US effect size as an upper bound for 2026.

**Global India frictions (apply to every card)**
- **Delivery round-trip cost.** STT is 0.1% on each of buy and sell for delivery trades [C, R35]. Zerodha lists zero brokerage on delivery [C, R35]. The SEBI fee is Rs 10 per crore [C, R35]. Stamp duty is disputed: 0.015% on buy per third-party calculators versus 0.002% on one reading of Zerodha's page [Unverified, R35]. NSE transaction charge was about 0.0032% per side on one calculator [Unverified, R35]. GST applies to brokerage and exchange charges, not STT or stamp [C, R35].
- **My arithmetic, route 1.** 0.1+0.1+0.015+2×0.0032+0.0002 = 0.2216%. **Route 2.** 0.20 STT + 0.015 stamp + 0.0066 exchange/SEBI = 0.2216%. Both agree: **about 0.22% round trip before slippage and before the tax in the next bullet** [L].
- **Tax.** Short-term capital gains tax is 20% and long-term is 12.5% in the freefincal model [C, R1]. Rates are assumed current. Verify.
- **Slippage.** No retrieved source gives a small-cap spread. Assumption: 0.15-0.50% per side for small caps and under 0.10% for Nifty-100 names — tell me if wrong. Any 1-week strategy needs gross edge above about 0.6-1.2% per round trip in small caps.
- **Shorting.** Retail can short cash stocks only intraday, so square off the same day [C, R36]. Overnight shorts need SLB, which is illiquid and narrow [C, R36]. About 224 F&O stocks are eligible for short selling [Likely, R36]. SEBI announced a review of the framework in Nov 2025 with no changes confirmed [C, R36]. **Every strategy below is therefore specified long-only, with the short leg replaced by "don't buy" or by index/stock futures.**
- **Circuits.** Non-F&O stocks sit in 2/5/10/20% bands from previous close [C, R37]. F&O stocks have no fixed band but a dynamic one, with sources conflicting on the exact rule [C, R37]. Trade-to-trade and surveillance stocks have tighter bands [Likely, R37]. The unfillable-at-limit case must be modelled: if close is at upper circuit and volume is thin, assume no entry.
- **Trader context.** 91% of individual F&O traders lost money in FY25, with net losses of Rs 1,05,603 crore, per SEBI's study [C, R34]. This is the prior for retail-style short-horizon edge.

---

## 1. Master table

| ID | Strategy | Horizon | US evidence | India evidence | Long-only NSE call |
|---|---|---|---|---|---|
| S1 | Short-term reversal (1d/1w/1m) | 1d-4w | Strong, decayed | Weak, contradictory | Conditional only (S3) |
| S2 | Industry-adjusted reversal | 1w-4w | Moderate [L] | None found | Test; cheap |
| S3 | Liquidity-conditioned reversal (Nagel) | 1w-4w | Strong in stress | None found | Promising as a gate |
| S4 | Residual momentum | 1m ranking, hold 1-3m | Strong (gross) | None found | Test on NSE-500 |
| S5 | 52-week-high proximity | 1-12m | Strong | One SSRN paper, stable alpha | Promising |
| S6 | Frog-in-the-pan (information discreteness) | 1-12m | One paper [U] | None found | Test as a filter |
| S7 | Industry momentum | 1-12m | Strong | None found | Sector-ETF style; weak fit |
| S8 | TS/vol-managed momentum | overlay | Strong | None found | Promising overlay |
| S9 | Clenow slope×R² | rebalance weekly | Practitioner | Practitioner | Test as trend-quality score |
| S10 | Kaufman ER regime switch | overlay | Practitioner | none | Promising as a gate |
| S11 | MAX / lottery | 1m | Strong (but disputed) | Mixed | Avoid-list |
| S12 | Idiosyncratic vol | 1m | Strong | Mixed | Avoid-list |
| S13 | BAB / low-vol / quality | 1-12m | Strong | Moderate, India-specific | Promising filter |
| S14 | PEAD / EAR drift | 1-3m | Strong, decayed | Mixed; efficient in one study | Test with EAR proxy |
| S15 | Earnings announcement premium / pre-run-up | days | Strong, 46 countries | None found | Test with results dates |
| S16 | High-volume return premium / delivery | 1w-4w | Moderate | None found | Test |
| S17 | Overnight vs intraday | 1d | Strong | Index-level blog claims only | Test; execution-hard |
| S18 | Connors RSI2 / percent-rank / Varadi CSS | 2-10d | Blog-grade | None | Test with regime gate |
| S19 | Bandy limit-order MR | 1-5d | Book | None | Fill model is the whole question |
| S20 | Hou industry lead-lag | 1w-1m | Strong | None found | Test big-to-small |
| S21 | Economic links (Cohen-Frazzini, Menzly-Ozbas) | 1m | Strong | None found | Blocked by data |
| S22 | Insider purchases (opportunistic) | 1-6m | Strong | Moderate, old | Promising |
| S23 | Bulk/block deals | days | n/a | Several papers; run-up before | Promising with caveats |
| S24 | F&O OI/basis; short-interest proxy | days | Mixed | Thin; price discovery in cash | Test |
| S25 | Mutual-fund flow pressure | 1-3m | Strong | Moderate | Data-limited |
| S26 | Index inclusion/rebalance | days | Decayed | Reversal inside 60d | Event-trade; weak |
| S27 | Seasonality (TOM, pre-holiday, expiry) | days | Mixed | Day-of-week gone; TOM some | Low priority |
| S28 | Vol-scaled sizing | overlay | Strong | none | Do regardless |
| S29 | Triple-barrier / meta-labelling | labelling | Method | none | Use as test harness |

---

## 2. Reversal family

### S1. Short-term reversal (Jegadeesh 1990, Lehmann 1990)
- **Cites.** Jegadeesh (monthly) and Lehmann (weekly) are the canonical papers. Search summaries described prior-week losers outperforming prior-week winners, and about 2% per month for Jegadeesh over 1965-1989 [C as reported, R9]. The same summaries note much of it relates to bid-ask bounce and market frictions, and that momentum studies skip a week to avoid it [C, R9]. Lo-MacKinlay attribute part to delayed reaction to common factors [C, R9].
- **Mechanism.** Liquidity provision / inventory pressure plus overreaction. See S3.
- **Rule.** At close t, rank universe on 5-day (or 21-day) return. Buy the bottom decile among liquid stocks. Hold 5 trading days (or 1 day for the 1-day version). Exit at close t+5. Equal-weight.
- **US.** Strong historically. After McLean-Pontiff-type decay and cost it survives mostly in small, illiquid names [L].
- **India.** No weekly-reversal paper found [C, searches]. Evidence found points the other way. A 1997-2013 study reports significant short-term momentum and long-term overreaction [C, R31]. An NSE paper on 1995-2008 monthly data found 6-12 month momentum and long-run reversal [C, R31]. A 2002 paper (Sehgal-Balakrishnan) reports short-term momentum, long-term reversal [C as cited, R31]. An IUP paper says contrarian rules using return-percentile can earn high returns at short horizons, but its headline is that contrarian works best long-term [C, R31]. A 2023 arXiv paper on NSE-500 (2014-2021) reports the daily timescale shows the strongest reversal of the momentum effect, with one portfolio returning about 16× initial capital [C, R31]. No costs are stated in the abstract, so treat as gross.
- **NSE notes.** At 0.22% round trip plus slippage, a weekly reversal in small caps is likely eaten. A 1-day reversal paid 252 times a year is certainly eaten unless the gross edge is above about 1%. Losers can be stuck at lower circuit, so entry is often not fillable at the signal price.
- **Data.** Have all. Lack nothing.
- **Test spec.** Signal at close t: 5-day and 1-day returns, restricted to top-500 by 60-day median traded value, price over Rs 50, not in ASM/GSM/T2T. Entry at close t+1 VWAP (fillable proxy, not close t). Exit at VWAP t+6. Control: same-universe random picks matched on size and 60-day vol, plus the equal-weight universe. Report gross, net at 0.22% + 0.15% slippage, and split by Nifty regime (above/below 50-day average) and by India VIX tercile. Horizon 5 days; look for t > 3 given the number of trials.

### S2. Industry-adjusted reversal
- **Cites.** Nagel reports reversal strategies built on industry portfolios earn little on average but earn high returns when VIX is high [C, R10]. Huij-Lansdorp revisit residual momentum and reversal [C, R3]. Original industry-adjusted-reversal papers (e.g. Da-Liu-Schaumburg) were not retrieved [U].
- **Mechanism.** Strip out the sector move, so only idiosyncratic overreaction is traded.
- **Rule.** Residual = stock return minus equal-weighted return of its NSE industry (NSE-official mapping) over 5 or 21 days. Buy lowest residual decile. Hold 5-10 days.
- **US/India.** US effect modest on average [L]. India none found.
- **NSE notes.** Industry mapping must be NSE-official; point-in-time membership is hard (survivorship, per a ValuePickr caveat [C, R31]).
- **Test spec.** As S1 but residual = r_i − r_industry; entry next-day VWAP; exit t+6; control = raw-return reversal from S1. Success needs residual to beat raw net of cost.

### S3. Liquidity-conditioned reversal (Nagel 2012)
- **Cites.** Nagel, *Review of Financial Studies* 25(7), treats reversal returns as the return to liquidity provision; the VIX predicts them, and expected returns and Sharpe jump in turmoil [C, R10].
- **Rule.** Take S1's long-only losers portfolio only when India VIX is in its top tercile (trailing 2-year) or the Nifty fell more than a threshold over 5 days. Else hold cash. Exit t+5.
- **India.** None found. Related: a 2014 NSE-hosted working paper on FII selling price pressure notes the literature finds such pressure is transient and can take weeks to reverse [C, R20].
- **Why promising in a choppy regime.** The signal sits exactly in the whipsaw states where trend systems fail. Evidence is US-only; the VIX substitute is untested here.
- **Test spec.** Signal: S1 decile ∩ VIX top tercile, close t. Entry t+1 VWAP, exit t+6. Control: S1 without the VIX gate and VIX-top-tercile days with random stocks. Metric: net mean per trade and hit rate. Beware: only about 33% of days qualify, so sample is small. Use block bootstrap by week.

---

## 3. Momentum family

### S4. Residual momentum (Blitz-Huij-Martens 2011)
- **Cite.** *J. Empirical Finance* 18(3) [R3]. Ranking on Fama-French residual returns reduces time-varying factor exposure [C, R3]. CXO summary: gross Sharpe 0.90 residual vs 0.45 total-return, volatility 12.5% vs 22.7%, 1926-2009, long-short deciles, gross of costs [C, R3].
- **Rule.** Each month, regress 36-month stock excess returns on market/size/value factors. Use the 12-1 month sum of residuals divided by residual standard deviation. Buy top decile. Hold 1 month (monthly rebalance), or 4 weeks.
- **India.** None found. Factor inputs exist: IIMA publishes Indian market, size, value and momentum factors, 1993-2024, from Prowess data [C, R31]. The IIMA drawdown page quotes older-release annualised WML 11.34% with volatility 17.65% [C, R31].
- **NSE notes.** Holding period is long for "swing" but monthly turnover of 30-50% is plausible [L]. Use IIMA factors; we do not hold them locally (check).
- **Test spec.** Signal close of last trading day of month. Entry next-day VWAP. Exit after 20 days. Control: raw 12-1 momentum, same universe. Report net Sharpe, drawdown, and share of months with negative return. Success: residual momentum Sharpe above raw with fewer crash months.

### S5. 52-week-high proximity (George-Hwang 2004)
- **Cite.** *Journal of Finance* 59(5) [R4]. Nearness to the 52-week high dominates past returns in forecasting; forecasts do not reverse in the long run [C, R4].
- **Rule.** Ratio = close / 252-day high close. Buy top decile (ratio above ~0.95 [Assumption]). Hold 1 month. Rebalance monthly.
- **India.** One SSRN paper (Raju, Sept 2023; sample Oct 2004-Aug 2023). Quantpedia's summary says the 52-week-high approach has weaker long-term reversals and steadier alpha than academic momentum [C, R31]. Quantpedia lists indicative performance 20.39% at 13.68% volatility [C, R31]. Gross or net not stated. A Punjab Agricultural University thesis (2006-2010, 25 stocks per leg) found no 30-day momentum in 52-week-high stocks [C, R31]. Weak sample.
- **NSE notes.** Cheap to compute; 52-week-high stocks often have the highest delivery interest [U]. Gap-up risk on entry.
- **Test spec.** Signal at close t. Entry t+1 VWAP, exit 20 days later, with a 10-day alternative. Control: 12-1 momentum and random high-liquidity picks. Report by regime (Nifty over/under 200-day). Choppy-regime check: performance in months when Nifty ER(20) < 0.2 (S10).

### S6. Frog-in-the-pan (Da-Gurun-Warachka)
- **Cite.** *Review of Financial Studies* 2014, "Frog in the Pan: Continuous Information and Momentum" [C, exists in Duke catalogue]. Abstract not retrieved. Memory: momentum is stronger when past return arrived in many small daily moves than in few jumps [U].
- **Rule.** Information discreteness ID = sign(12-1 return) × (%negative days − %positive days) over formation window. Among momentum winners keep those with lowest ID (smooth). Hold 1 month.
- **India.** None found.
- **Test spec.** Within top-quintile 12-1 winners, compare smooth vs jumpy (ID median split) net 20-day returns. Entry next-day VWAP. Control: unsplit winners.

### S7. Industry momentum (Moskowitz-Grinblatt 1999)
- **Cite.** *J. Finance* 54(4); industry momentum explains much of stock momentum and is profitable after controls, 1963-1995 [C, R32]. Research Affiliates argues it is a by-product of factor momentum [C, R32].
- **India.** No NSE sector replication found [C, R32 search].
- **Rule.** Rank NSE sector indices on 6-1 month return; buy leading stocks of top 3 sectors. Hold 1 month.
- **Test spec.** Sector-level, 20-day hold, entry next-day VWAP; control: equal-weight Nifty-500. Few sectors means a noisy test; pool with S5.

### S8. Time-series and vol-managed momentum
- **Cites.** Barroso-Santa-Clara, *JFE* 116(1): scaling momentum by its predicted risk virtually eliminates crashes; Swedroe's summary gives Sharpe 0.53 → 0.97, 1927-2011 [C, R24]. Target vol 12% [C, R24]. Daniel-Moskowitz: crashes cluster in "panic" states after market declines with high volatility, coincident with rebounds; a dynamic strategy roughly doubles Sharpe [C, R24].
- **Rule.** Position scale = target_vol / realised_6m daily-return vol of the strategy. Cut gross exposure to near zero when Nifty is below its 12-month low and the trailing 21-day return is positive after a decline (panic rebound state).
- **India.** No India test found. The Freefincal momentum drawdowns are large: Momentum-30 base max drawdown 70.61% (2006-2025, hypothetical) [C, R1].
- **Test spec.** Apply to S4/S5 portfolios. Control: unscaled. Metric: Sharpe, max drawdown, worst month.

### S9. Clenow slope × R² ("Stocks on the Move")
- **Cites.** Practitioner. Score = annualised exponential-regression slope over 90 days × R², filter below 100-day average, exclude 15% single-day jumps (the two sources disagree on the exact gap rule), ATR sizing at 0.1% risk with ATR20, weekly rebalance [C as reported, R25]. The book was not accessed.
- **India.** No independent test found. Capitalmind markets a momentum product; its own backtest claims 12.6% a year vs 8.9% Nifty [C as reported, R31]. Vendor-conflicted.
- **Rule.** Weekly: compute score for liquid universe, buy top 10-20% not excluded; exit if below 100-day average, off the list, or on a >15% gap.
- **Test spec.** Run exactly as specified, weekly Wednesday close, entry Thursday VWAP. Control: S5 with same turnover. Charge 0.22% + slippage per round trip. Show turnover.

### S10. Kaufman efficiency-ratio regime switching
- **Cite.** ER = |close_t − close_{t−n}| / Σ|daily changes|, between 0 and 1; used as a regime filter (trend if high, hand over to mean-reversion if persistently low) [C, R26]. Default n=10 [C as stated by LuxAlgo, R26]. Book attribution unverified.
- **Rule.** On the Nifty (or each stock) compute ER(20). Trend sleeves (S5, S9) on only when ER(20) > threshold θ; mean-reversion sleeves (S1-S3, S18) on only when ER(20) < θ'. Calibrate θ on walk-forward data, not full sample.
- **Test spec.** Compare each sleeve's net return in ER terciles. If the sleeves do not separate by tercile, drop the switch.

---

## 4. Risk and lottery family

### S11. MAX / lottery
- **Cites.** Bali-Cakici-Whitelaw, *JFE* 99(2); NYSE/AMEX/NASDAQ July 1962-Dec 2005; high-MAX stocks (top decile of maximum daily return in a month) subsequently underperform [C, R5]. Gorman et al. (CFR 2022) argue overreaction rather than lottery preference, with the effect concentrated in past losers [C, R5].
- **Rule (long-only use).** Exclude stocks whose max daily return in the last 21 days is in the top decile. Equivalent to "don't chase the day-1 spike".
- **India.** Mixed. Sehgal-Vasishth-Deisting (*Borsa Istanbul Review* 2024; 2001-2021) find MAX has unique predictive power not subsumed by other risk measures [C, R6]. Sharma-Chakraborty (Jan 2003-Mar 2017) find Indian investors do not overpay for such stocks [C, R6]. A Springer 2022 paper shows the tail-risk anomaly disappears with MAX and idiosyncratic vol controlled, and MAX is associated with small stocks and high retail ownership [C, R6].
- **NSE notes.** Value is mainly as an exclusion filter.
- **Test spec.** Within S5/S4 candidates, split by MAX decile. Compare 20-day net returns of included vs excluded. Entry t+1 VWAP.

### S12. Idiosyncratic volatility
- **Cite.** Ang-Hodrick-Xing-Zhang, *J. Finance* 61(1): stocks with high idiosyncratic volatility relative to FF3 have "abysmally low" average returns, not explained by size, B/M, momentum or liquidity [C, R29].
- **Rule.** 60-day residual std from market-model regression. Exclude top decile from long lists.
- **India.** Not found directly; tail-risk paper controls for it [C, R6].
- **Test spec.** Same split design as S11.

### S13. BAB, low volatility, quality
- **Cites.** Frazzini-Pedersen: BAB factor long leveraged low-beta, short high-beta, positive risk-adjusted returns in US, 20 global equity markets, bonds, futures [C, NBER w16601 as reported in search summary, R29].
- **India.** Mixed on volatility. Joshipura-Joshipura (Nifty 200) and Peswani-Joshipura (2019) report low-vol earns high risk-adjusted returns over a full market cycle [C, R30]. Pandey-Samanta (S&P CNX 100, 2001-2014) found no significant anomaly [C, R30]. A Nifty-100 study says shorting high-vol did not give good returns [C, R30]. A 2023 freefincal/BacktestIndia study (Nifty 500, 2006-2025, annual rebalance, costs and tax modelled) finds low volatility the only factor whose results did not change with liquidity: Sharpe about 0.87 for the low-turnover half and 0.85 for the high-turnover half [C, R2]. Vendor-conflicted. Quality (QMJ-type), Jacob-Pradeep-Varma, Apr 1995-Mar 2021: QMJ monthly mean 1.69%, long-only quality 2.12%; four-factor alpha about 0.92% (QMJ) and 0.69% (LQ); authors say the alphas pass Harvey-Liu-Zhu thresholds; costs not discussed [C, R30]. Raju-Teli: monthly-rebalanced equal-weight long-only portfolios on the top 200 stocks, momentum/low-vol/quality alpha said to survive costs; no factor consistent winner [C as reported, R30]. Same authors' Conservative Formula screens 100 liquid stocks [C, R30].
- **Long-only rule.** Screen: beta (252-day, vs Nifty-500) in bottom half AND 60-day realised vol in bottom half AND quality proxy (e.g. promoter pledge low, ROE) [Assumption: fundamentals not in our data list]. Use as a gate on S5/S9 candidates.
- **Test spec.** Gate vs no gate on candidates, 20-day net returns, split by Nifty regime. Success: lower drawdown without losing more than a third of gross return. Hold 20 days.

---

## 5. Earnings family

### S14. PEAD and earnings-announcement-return drift
- **Cites.** Chan-Jegadeesh-Lakonishok 1996, *J. Finance* 51(5): past return and past earnings surprise each predict returns after controls; surprises measured three ways (SUE, announcement-window abnormal return, analyst-forecast revisions); little reversal [C, R12]. Spreads of 7.5% (SUE), 9.7% (revisions) and 15.4% (price) over a year come from the 1999 *FAJ* follow-up per the summary [C as reported, R12]. Brandt et al. "Earnings Announcements are Full of Surprises" is a 2008 Duke working paper; abstract not retrieved [C citation only, U content]. Its EAR measure is the three-day announcement return, which needs no analyst data [U].
- **Rule (analyst-free).** On results date d, EAR = cumulative abnormal return over days d−1 to d+1 versus Nifty-500 (or industry). Buy top-quintile EAR with volume above 2× its 20-day average on day d. Entry day d+2 VWAP. Hold 20-40 days; stop if close below day-d low.
- **India.** Mixed. A 469-company study (2002-2011) found strong earnings persistence [C, R13]. An IIM Bangalore 2014 thesis reports drift over two months, SUE the best surprise measure [C, R13]. A 2021 study of 100 NSE firms (2014-2018, 1,130 observations) concludes the market is broadly efficient on earnings news, and that any response varies with liquidity [C, R13]. A 2018 India PEAD study (2002-2017) is cited as finding no SUE effect [C as cited, R13].
- **NSE notes.** Results are filed with exact timestamps, often after market close; the first tradable price is the next day. Many small caps gap on the day.
- **Data.** Have results dates and OHLCV. Lack EPS history; use EAR instead.
- **Test spec.** Signal: EAR and volume ratio at close of first full trading session after results. Entry next-day VWAP (second day, so as to skip gap). Exit at t+20 and t+40. Control: stocks matched on size/momentum with no results in window. Split by liquidity tercile because the India evidence says liquidity matters.

### S15. Earnings announcement premium / pre-announcement drift
- **Cite.** Frazzini-Lamont: stock prices rise around scheduled earnings dates; the premium is large, robust and tied to volume surges; highest for stocks with high past announcement-period volume [C, R14]. Barber et al. report it across 46 countries [C, R14]. Oslo (1999-2007) found no significant premium [C, R14]. Savor-Wilson: early announcers earn higher [C, R14].
- **Rule.** Buy at close on day d−5 (results date known from the board-meeting intimation), sell at close on day d−1 or d. Restrict to stocks with high prior announcement-window volume.
- **India.** None found.
- **NSE notes.** Board-meeting dates are announced about a week ahead [L]. Round trip is only 5 days, so cost share is high.
- **Test spec.** Event-time return from d−5 to d−1 close (entry d−4 VWAP) versus matched non-event windows. Control: same stocks, random five-day windows. Report net of 0.22% plus slippage.

---

## 6. Volume, intraday and short-term technical systems

### S16. High-volume return premium; abnormal turnover; delivery
- **Cite.** Gervais-Kaniel-Mingelgrin, *J. Finance* 56(3): stocks with unusually high (low) volume over a day or a week appreciate (depreciate) over the following month; stronger when high volume is not accompanied by extreme returns; visibility explanation [C, R11].
- **Rule.** Volume ratio = today's volume / 20-day average. Buy volume ratio above 3 AND |1-day return| below 2%. Delivery variant: delivery qty / volume above the stock's own 60-day 80th percentile. Hold 20 days.
- **India.** Not found directly. Chordia-Swaminathan (US) report high-volume returns lead low-volume ones [C as cited]. Tick-level NSE studies report volume causing returns, horizon unstated [C, search result, core.ac.uk/works/4234104]. One 2017 Granger study on 13 banks cannot be read [C, R39]. Practitioners warn small-cap delivery spikes are distorted by thin float, expiry-time delivery, and bulk deals [C, R39].
- **Test spec.** Event study on volume-ratio spikes with muted price, entry next-day VWAP, hold 5/10/20 days. Control: same stocks, matched by size and prior-20-day return with no volume spike. Separately add delivery-percentile condition and test incremental value. Exclude days with bulk/block deals (S23) and F&O expiry week.

### S17. Overnight vs intraday returns
- **Cites.** Lou-Polk-Skouras, *JFE* 134(1): momentum, reversal and other strategies earn their profits entirely overnight or entirely intraday, with opposite signs; the smoothed spread forecasts variation in the strategy's close-to-close return [C, R7]. Alpha Architect (blog) reports momentum 3-factor alpha about 0.95% overnight vs 0.11% intraday [C as reported, R7]. Bogousslavsky (thesis): small and illiquid stocks earn high returns in the last 30 minutes, with large negative overnight returns [C, R7 search].
- **India.** Index-level only, and secondary: multiple blog posts claim most of Nifty's gain since 2000 came overnight (1,592 to 25,057 points, 39,084 points from overnight changes), unverified; one attributes part to the pre-open auction from Oct 2010 [C as reported, R8]. A paper on Nifty options finds day-time mean returns negative and insignificant, overnight positive [C, R8]. No stock-level India test found.
- **Rule (long-only).** Buy close, sell next open (overnight leg) for stocks in the momentum winner decile; skip days when the stock is already up more than 5% on the day.
- **NSE notes.** Close price is the last-30-minute VWAP, so buying "at the close" needs the closing auction; entry slippage is the key problem. STT on delivery is paid both sides every day, which kills a daily overnight strategy (0.22% per round trip versus an average overnight premium measured in basis points). **A daily version is almost surely not net-positive** [L]; the use is as a timing aid, e.g. enter late in the session.
- **Test spec.** Decompose each stock's close-to-close return into open-gap and intraday for NSE-500 over 5+ years. Test whether winners' gaps predict. Then test the executable rule at 0.22% per round trip. Expect fail; document it.

### S18. Connors/Alvarez RSI(2) and percent-rank; Varadi CSS
- **Cites.** Connors-Alvarez *Short Term Trading Strategies That Work* (2008): buy pullbacks (RSI(2) below about 5-10) in a long-term uptrend (above 200-day average), exit on RSI above 80-90 [C as reported, R27]. A SPY backtest (1993-present, Quantified Strategies via Pulse) shows about 9% CAGR with 28% time invested, max drawdown near 34% [C as reported, R27]. A Nasdaq-100 test (2016-2026, Backtrex) shows about 2.4% CAGR against about 20% buy-and-hold [C as reported, R27]. Both are vendor/blog grade. Cumulative RSI and Varadi's percent-rank work: no primary source retrieved [U].
- **India.** No rigorous test found. Indian trading-site claims are illustrative [C, R27].
- **Rule.** Stock above 200-day average, close above its 5-day average, RSI(2) < 10 → buy next day. Exit: close above 5-day average or day 10.
- **Test spec.** NSE-200 universe, 2012-2026, next-day VWAP entry, exit by rule. Control: buy-and-hold same stocks; random entry in uptrend. Report net of 0.22% + slippage, by ER regime (S10). Choppy-regime relevance: pullback systems work inside range-bound markets because they are not reliant on trend persistence [Assumption — tell me if wrong]; verify empirically.

### S19. Bandy limit-order mean reversion
- **Cite.** Bandy, *Quantitative Trading Systems*: not retrieved [U]. Idea (memory): place limit buy below prior close (e.g. at a fraction of ATR below), fill only if touched [U].
- **Rule.** Entry limit = prior close − k×ATR(10). Order lives one day. Exit at next close or after 3 days.
- **Test spec.** OHLC-only fill model: filled if low ≤ limit. Fill price = limit (optimistic) vs limit + 1 tick (realistic); in thin names assume fills happen only when low < limit by 1 tick (adverse selection). Compare to market-on-close entry. The key output: the gap between optimistic and realistic fills. Day VWAP and trade count help bound plausible volume at the limit.

---

## 7. Cross-asset links

### S20. Industry lead-lag (Hou 2007)
- **Cite.** *RFS* 20(4): lead-lag between large and small firms is mostly intra-industry; slow adjustment to negative news; stronger in small, less competitive, neglected industries [C, R15]. Bae-Ozoguz-Tan (2006) report supporting emerging-market evidence [C as cited, R15].
- **Rule.** Industry leader return (largest by market cap, or the industry's equal-weighted large-cap return) over the last 5 days; buy the lagging small-cap industry members when the leader return > +x. Hold 5-10 days.
- **India.** None found.
- **Test spec.** Predictive regression of small-cap industry-member next-week return on the large-cap industry return, controlling for own lagged return and market. Entry next-day VWAP. Control: unconditional.

### S21. Economic links (Cohen-Frazzini; Menzly-Ozbas)
- **Cite.** Cohen-Frazzini *J. Finance* 63(4): suppliers' returns follow customers' past returns; long-short alpha above 150 bp per month; about 1.55% per month in one summary; robust to own momentum, industry momentum and lead-lag [C, R16]. Menzly-Ozbas not retrieved [U].
- **Data.** We lack customer-supplier links in India. Disclosure is thin in Indian filings [Assumption]. Parked; revisit if a link table can be built from filings.

---

## 8. Informed flows and events

### S22. Insider purchases
- **Cites.** Cohen-Malloy-Pomorski *J. Finance* 2012: "routine" trades (over half of all) carry little information; "opportunistic" trades earn value-weight abnormal returns of 82 bp per month; routine about zero; opportunistic trades predict future earnings/management forecasts [C, R17]. Lakonishok-Lee not retrieved [U].
- **Rule.** Classify each insider by whether they traded in the same calendar month in each of the past 3 years (routine) or not (opportunistic). Buy after an opportunistic net purchase above a value threshold (e.g. Rs 25 lakh [Assumption]) at the filing date (public disclosure day, not trade day). Hold 20-60 days.
- **India.** NIT Karnataka PhD (BSE-listed, Apr 2007-Mar 2015, Carhart model): insider purchase portfolio earns positive abnormal returns after the event, sale portfolio negative [C, R18]. NSE-NYU work: positive and significant relation between net insider purchases and future returns; Indian insiders trade on "fads" more than fundamentals; Deuskar-Khatri-Sunder, 9,053 transactions, own-stock purchases profitable; strong governance reduces profitability [C, R18]. A 2026 working paper finds no market reaction to insider-trading enforcement announcements (176 SEBI orders) [C, R18]. These are thesis/working-paper grade and old.
- **NSE notes.** Filing lags (two trading days under PIT) matter; use disclosure date. Promoters vs directors differ. Small floats make fills tough.
- **Data.** Have insider filings. Need identity history for the routine test.
- **Test spec.** Event study with entry on the first open or VWAP after filing timestamp; exit t+20 and t+60. Control: matched by size, momentum and sector with no insider activity. Split opportunistic vs routine and promoter vs non-promoter. Net of cost.

### S23. Bulk and block deals
- **Cites.** Chaturvedula et al., *Emerging Markets Review* 23 (2004-2012): bulk trades significantly affect prices on BSE and NSE; buys show significant positive CAR; title points to manipulation/front-running [C, R19]. Rajvanshi-Paul (*Managerial Finance* 2022, NSE bulk deals 2010-2019): front-runners earn 5-7% within a week around the event; pre-deal abnormal returns are higher for buys [C, R19]. Rabada-Barretto: NSE bulk deals 2012-2021, Nifty Midcap Select only, considerable impact [C, R19]. IUP: 125 BSE block deals, 2006-2012, average price up about 1.32% on the date, with run-up before [C, R19].
- **Mechanism.** Information leakage and price impact; informed buyers.
- **Rule.** After the end-of-day bulk/block disclosure, buy where the net buyer is a named institution or promoter group, deal value above 0.5% of market cap [Assumption], stock not already up more than 8% over the prior 3 days (run-up already in). Hold 5-10 days.
- **NSE notes.** Because the run-up precedes disclosure, the post-disclosure edge may be much smaller than the headline CAR [L]. This is the key thing to test.
- **Test spec.** Signal at disclosure date t close. Entry t+1 VWAP. Exit t+6 and t+11. CAR measured from t+1, not from t−1. Control: matched stocks with abnormal volume but no bulk deal.

### S24. F&O open interest, basis, short-interest proxies
- **Cite.** Tse-Kumar (2009): in Indian single-stock futures, stock-market trades account for 72% of price discovery vs 28% for SSF trades; SSF quotes, but not trades, predict returns [C, R38]. An IIMB report finds SSF introduction lowered underlying returns [C, R38 search]. No study of OI changes predicting returns found.
- **Short interest.** India has no US-style reported short interest. Proxies: SLB open interest and F&O OI change with price [Assumption]; SLB is thin [C, R36].
- **Rule.** Classic four-way read: price up + OI up = long build-up (buy); price down + OI up = short build-up (avoid); price up + OI down = short covering; price down + OI down = long unwinding. Add basis (futures minus spot, annualised) rank. Hold 5 days.
- **Test spec.** For F&O stocks, daily classification, next-day VWAP entry, 5-day hold. Control: price-only sign with the same stocks. Does OI add incremental information over price and delivery? Also test "short covering" as a continuation signal and "ban-list entry" as an avoid signal.

### S25. Mutual-fund flow pressure (Coval-Stafford; Lou)
- **Cites.** Coval-Stafford *JFE* 86(2): flow-driven fund trades pressure prices of shared holdings, with later reversal [C, R20]. Lou: predictable price pressure moving from retail → funds → stocks, linked to momentum [C, R20].
- **India.** An IIMB study of open-ended equity funds (Jan 2004-Mar 2009) finds fund trading moves small-cap returns and is stabilising, with no later reversal [C, R20]. A 2013-2018 study found herding higher in bull markets [C, R20]. Causality between flows and returns runs both ways in other Indian studies [C, R20].
- **Data.** AMFI monthly portfolio disclosures with a lag; not in our list. Low priority.

### S26. Index inclusion and rebalancing
- **India.** Parthasarathy (1999-2010): significant positive permanent abnormal returns around announcement/inclusion; does not support price-pressure or downward-sloping demand [C, R21]. Chhatwani (IIM Indore, 2000-2016): abnormal returns reverse within 60 days after inclusion [C, R21]. Joshipura-Janakiramanan (2015): no significant announcement-day gains, effective-day gain does not sustain [C, R21]. Rahman-Rajib support price pressure [C, R21].
- **Rule.** Buy announced additions at announcement close; sell the day before effective date. Hold about 1-4 weeks.
- **Test spec.** Event study with announcement date known from NSE circulars. Entry next-day VWAP. Exit the close before effective date. Net of cost. Probably thin.

### S27. Seasonality
- **Day-of-week.** The Wednesday effect disappeared after the weekly-settlement era; Monday/Tuesday low returns became statistically indistinguishable [C, R22]. Sen (2013): the day-of-week effect vanishes after T+2 rolling settlement; some volatility effect remains [C, R22]. A 2011-2018 study finds no day-of-week effect in four Nifty indices [C, R22].
- **Turn-of-month.** Nifty 2004-2013: effect exists across the sample [C, R22]; 2002-2014: significant difference between turn half and mid half [C, R22]; another review says minimally visible and not statistically proven [C as reported, R22]. Mixed.
- **Expiry.** An IIMB 2006-2010 project reports higher volume, return and volatility on Nifty expiry dates [C, R23]. Post-weekly-option studies find intraday volatility up in Nifty [C, R23]. SEBI restricted weekly contracts to one per index in 2024 and by 2025 required benchmark expiries on Tuesday or Thursday; one source says Nifty weekly expiry moved to Tuesday on 1 Sept 2025 [C, R23]. **Regime changed; pre-2025 results are not safe.**
- **Pre-holiday:** not searched [U].
- **Test spec.** Stock-level TOM test: average next-day returns for the last 2 and first 3 trading days of the month vs others, NSE-500, 2010-2026, split pre/post-2020. Use as tiebreaker on entry timing, not a standalone strategy.

---

## 9. Process and risk-control methods

### S28. Volatility-scaled sizing
- **Cites.** Barroso-Santa-Clara [R24]; Moreira-Muir volatility-managed portfolios, results not retrieved [U]. Clenow's ATR-sizing (0.1% of equity / ATR20 per name) [C as reported, R25].
- **Rule.** Shares = risk_budget (e.g. 0.25% of equity) / (k × ATR20); portfolio gross exposure scaled to target vol / realised vol, capped at 1.0 for a long-only cash book.
- **Test spec.** Re-run each strategy with equal-weight vs ATR-sized positions; compare Sharpe, drawdown and cost. Choppy regime: sizing reduces damage from whipsaws [L].

### S29. Triple-barrier and meta-labelling (López de Prado)
- **Cite.** Horizontal barriers from daily volatility × multiple, a vertical barrier at T bars, labels +1/−1/0 by first touch; meta-label = does the primary signal's side win; a fixed minimum-return threshold below round-trip cost labels cost noise as signal [C as reported, R28]. Book not accessed.
- **Use here.** The test harness for every card: label each signal with barriers at ±1.5×ATR and a 10-day vertical; set the profit barrier above 0.22% + slippage; fit a small meta-model (logistic regression on ER, VIX, volume ratio, delivery) to filter primary signals. Walk-forward only. Purge overlapping labels.
- **Test spec.** Primary = S5/S18. Meta features known at close t. Compare precision and net expectancy with and without the meta filter, out of sample.

---

## 10. Cross-cutting India conclusions

1. **Momentum may be an illiquidity premium in India.** In a hypothetical Nifty-200 Momentum-30 study (Dec 2006-Jun 2025, annual rebalance), low-scaled-turnover momentum netted 19.43% CAGR versus 14.60% for the base, 10.41% for Nifty 50, and 8.51% for the high-turnover half; max drawdowns −66% to −75% [C, R1]. Author runs the platform used, so vendor-conflicted. Read: the bit of edge you can capture is in the stocks that are hardest to trade.
2. **Factor alphas in India are better documented at monthly+ horizons.** Quality (alpha ≈0.69-0.92% a month), momentum (IIMA WML 11.34% annualised in an older release), low volatility mixed [C, R30, R31]. The 1-day to 4-week swing zone has less published support than monthly.
3. **Event studies on India's flows (bulk/block, insider) have positive point estimates, but samples are small, old, and pre-disclosure run-ups complicate entry** [C, R18, R19].
4. **Efficient on results in one recent sample, drifting in older ones** [C, R13].
5. **Retail F&O losses** (91% lose, FY25) mean the retail-flow side of lottery and MAX effects exists, but it is mostly in derivatives, not in cash [C, R34].

## 11. Data gaps to close before testing

- Point-in-time index/constituent history and a corporate-action-adjusted price series (survivorship is flagged by practitioners) [C, R31].
- EPS or net-profit history (for true SUE). Otherwise use EAR (S14).
- NSE industry mapping, history of ASM/GSM/T2T lists, price-band history.
- Insider identity history, AMFI portfolio holdings, SLB open interest.
- Slippage estimates for small caps. Day VWAP, trade count and delivery qty allow an estimate of volume at price, but not spreads.

## 12. References

- R1 https://freefincal.com/is-indian-momentum-investing-just-a-liquidity-illusion/
- R2 https://freefincal.com/does-factor-investing-outperformance-fail-for-high-turnover-stocks/
- R3 https://www.cxoadvisory.com/momentum-investing/stripping-risks-from-a-stock-momentum-strategy/ ; https://econpapers.repec.org/RePEc:eee:empfin:v:18:y:2011:i:3:p:506-521
- R4 https://alphaarchitect.com/the-secret-to-momentum-is-the-52-week-high/
- R5 https://ideas.repec.org/p/nbr/nberwo/14804.html ; https://econpapers.repec.org/RePEc:eee:jfinec:v:99:y:2011:i:2:p:427-446 ; https://researchers.mq.edu.au/en/publications/it-could-be-overreaction-not-lottery-seeking-that-is-behind-bali-/
- R6 https://doaj.org/article/0dff6467df274c0cb53bf767281e0137 ; https://www.doi.org/10.1108/SEF-04-2018-0099 ; https://link.springer.com/article/10.1007/s00181-022-02355-w ; https://ojs.aut.ac.nz/applied-finance-letters/article/view/157
- R7 https://econpapers.repec.org/RePEc:eee:jfinec:v:134:y:2019:i:1:p:192-213 ; https://alphaarchitect.com/2015/02/overnight-momentum-vs-intraday-momentum/ ; https://infoscience.epfl.ch/handle/20.500.14299/138800
- R8 https://www.multibagg.ai/market-pulse/articles/nifty-overnight-intraday-returns-study-cmquu8ofy9pn1nz0j1dln1abo ; https://law-journals-books.vlex.com/vid/the-asymmetry-in-day-1115554990
- R9 https://alphaarchitect.com/quantitative-momentum-research-short-term-return-reversal/
- R10 https://www.nber.org/papers/w17653
- R11 https://ideas.repec.org/a/bla/jfinan/v56y2001i3p877-919.html
- R12 https://ideas.repec.org/a/bla/jfinan/v51y1996i5p1681-1713.html ; https://alphaarchitect.com/2015/02/03/quantitative-momentum-research-price-and-earnings-momentum/
- R13 https://repository.iimb.ac.in/handle/2074/17935 ; https://journals.lib.vutbr.cz/index.php/trends/article/view/541
- R14 https://www.nber.org/papers/w13090 ; https://en-coller.tau.ac.il/sites/nihul_en.tau.ac.il/files/media_server/Recanati/management/seminars/account/barber.pdf
- R15 https://econpapers.repec.org/RePEc:oup:rfinst:v:20:y:2007:i:4:p:1113-1138
- R16 https://www.aqr.com/Insights/Research/Journal-Article/Economic-Links-and-Predictable-Returns
- R17 https://www.nber.org/papers/w16454
- R18 https://idr.nitk.ac.in/handle/123456789/14150 ; https://archives.nseindia.com/research/content/nse_nyu/white_paper_2017_18_1.pdf ; https://blog.theleapjournal.org/2026/05/market-reaction-to-insider-trading.html
- R19 https://econpapers.repec.org/RePEc:eee:ememar:v:23:y:2015:i:c:p:26-45 ; https://emerald.com/insight/content/doi/10.1108/MF-08-2021-0374/full/pdf ; https://www.iupindia.in/1507/Applied%20Finance/Price_Impact_of_Block.html
- R20 https://www.nber.org/papers/w11357 ; https://ideas.repec.org/p/ehl/lserod/29310.html ; https://repository.iimb.ac.in/bitstream/123456789/258/1/E35638_39_DIS_FPM_IIMB_P11_07_Abstract.pdf ; https://archives.nseindia.com/research/content/BS1.pdf
- R21 https://ideas.repec.org/a/mth/ajfa88/v2y2010i2p55-80.html ; https://i-scholar.in/index.php/jcar/article/view/206932 ; https://psau.sa.elsevierpure.com/en/publications/associated-effects-of-index-composition-changes-an-evidence-from-
- R22 https://www.inderscience.com/offers.php?id=111999 ; https://publishingindia.com/archive/ijfm/an-investigation-of-the-day-of-the-week-effect-on-return-and-volatility-of-nse-nifty
- R23 https://www.outlookmoney.com/invest/equity/fo-trading-will-sebis-new-rules-on-equity-derivatives-expiry-days-reduce-volatility-and-trading-volumes-heres-what-experts-say ; https://www.angelone.in/news/futures-options/nse-revises-f-and-o-expiry-days-monthly-quarterly-and-weekly-contracts-shift-to-monday
- R24 https://econpapers.repec.org/RePEc:eee:jfinec:v:116:y:2015:i:1:p:111-120 ; https://www.nber.org/papers/w20439
- R25 https://www.quantconnect.com/forum/discussion/3136/andreas-f-clenow-momentum/ ; https://turingtrader-com.web.app/portfolios/clenow-stocks-on-the-move
- R26 https://www.luxalgo.com/library/concept/kaufman-efficiency-ratio.md
- R27 https://www.pulse.bot/stock-trading/news/rsi-2-strategy-explained-larry-connors-2-period-rsi-trading-rules-c24def76-2466-424f-84fa-6cdac590eab2/ ; https://backtrex.com/en/backtests/connors-rsi-2-nasdaq-100
- R28 https://hudsonthames.org/does-meta-labeling-add-to-signal-efficacy/
- R29 https://econpapers.repec.org/RePEc:bla:jfinan:v:61:y:2006:i:1:p:259-299 ; https://www.nber.org/system/files/working_papers/w10852/w10852.pdf ; Frazzini-Pedersen NBER w16601 (cited via search summary)
- R30 https://businessperspectives.org/images/pdf/applications/publishing/templates/article/assets/12360/IMFI_2019_03_Peswani.pdf ; https://www.sciencegate.app/document/10.21013/jmss.v4.n1.p6 ; https://factorinvestor.substack.com/p/factor-investor-report-jan-2022 ; https://quantpedia.com/performance-of-factor-strategies-in-india/ ; https://papers.ssrn.com/abstract=4163613
- R31 https://arxiv.org/abs/2302.13245 ; https://vvv.quantpedia.com/?p=31439 ; https://www.scribd.com/document/694152012/SSRN-id4587697 ; https://nsearchives.nseindia.com/content/research/res_paperfinal223.pdf ; https://www.iupindia.in/1201/Applied%20Finance/Return_Percentile.html ; https://www.publishingindia.com/archive/ijfm/a-study-of-contrarian-and-momentum-profits-in-indian-stock-market ; https://faculty.iima.ac.in/~iffm/Indian-Fama-French-Momentum/ ; https://www.capitalmind.in/insights/momentum-investing-basics-india ; https://forum.valuepickr.com/t/backtesting-volatility-adjusted-momentum-with-a-gold-regime-filter-2018-2026/218153
- R32 https://ideas.repec.org/a/bla/jfinan/v54y1999i4p1249-1290.html
- R33 https://ivey.uwo.ca/media/3775549/pontiff.pdf
- R34 https://www.business-standard.com/markets/news/net-losses-of-traders-in-fo-widens-in-fy25-sebi-study-125070701221_1.html
- R35 https://www.zerodha.com/charges
- R36 https://www.mondaq.com/india/securities/1608442/short-selling-and-securities-lending-borrowing-mechanism ; https://onetradejournal.com/glossary/short-selling
- R37 https://support.rupeezy.in/support/solutions/articles/21000004845-what-are-circuit-limits-or-price-bands
- R38 https://ideas.repec.org/a/eee/glofin/v20y2009i3p220-234.html ; https://repository.iimb.ac.in/handle/2074/19063
- R39 https://www.aminer.org/pub/61c754915244ab9dcb0da8bc/study-on-relationship-between-delivery-quantity-to-total-quantity-traded-and-stock
- R40 Jegadeesh-Titman 1993 https://ideas.repec.org/a/bla/jfinan/v48y1993i1p65-91.html (3-12 month momentum; used only as background)
