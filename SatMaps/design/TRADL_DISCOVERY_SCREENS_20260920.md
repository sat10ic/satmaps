# tradl.in — Public Discovery Screens: Full Conditions List

> ATTR `attr-satmaps-tradl-screens-20260920-171` · captured 2026-09-20 18:05 IST
> Source: tradl.in → Discovery → **All Screens** (Public Screens = 50), read from the site's own
> authenticated API (`api.tradl.in/api/samples/queries?query_type=screening&limit=50`).
> Condition text (`query_text`) is **verbatim** — including tradl's own wording quirks, typos and
> copy-paste bugs (flagged in §Data quirks, not corrected).
> Raw JSON artifact: `C:\Users\satta\AppData\Local\hermes\cache\browser-use\workspace\20260920_165952_5e94a6\tradl_screens_compact.json` · sha256 `27206ad119b1d2809e62f427fbf34d4faf03bee6d8d6bcd0e8eacff88cb07720`

## Category counts

| Category | Screens |
|---|---|
| Chart Patterns | 10 |
| Momentum & Technical | 1 |
| Multi-Factor | 2 |
| Price & Volume Action | 10 |
| Technical Indicators | 22 |
| Value & Quality | 5 |
| **Total** | **50** |

## Screens by category

### Chart Patterns

**9. Near Breakout**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 5
- Tags: momentum, volume spike, pivot points, bullish breakout, all sectors
- **Conditions:** Show stocks that are breaking out above their Pivot Point resistance levels (R1, R2, or R3) today, where the current price has crossed above the resistance level with a volume spike at least 1.5x the average volume, signaling a strong bullish continuation or reversal from a consolidation phase.
- `query_id: 82c49cab-5578-49ae-8a58-c055d494c023`

**10. Triple Bottom**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 0
- Tags: technical analysis, momentum, volume surge, price pattern, strict filters
- **Conditions:** Show stocks showing triple bottom pattern where price is crossing above 50-day MA, volume > 1.5× 20-day average, RSI(14) > 55, MACD positive, 6-month return < -15%, current price within 10% of 52-week low
- `query_id: 1585d955-e343-4292-b476-a72c4d3cfbb4`

**11. Triple Top**  
- Universe label: Nifty 50 · Sentiment: bearish · Results at capture: 12
- Tags: technical analysis, momentum, volume surge, pattern recognition, medium term
- **Conditions:** Show stocks forming a triple top pattern with three peaks within 3% of each other over the past 2-6 months, now breaking below the support level with volume at least 1.3× the 20-day average, RSI below 40, MACD negative, and the stock was up at least 15% in the prior 6 months.
- `query_id: 45da7558-2849-4ef6-bc9b-6ce8121bec6b`

**12. Head & Shoulders**  
- Universe label: Nifty 50 · Sentiment: bearish · Results at capture: 19
- Tags: technical pattern, momentum, volume spike, head and shoulders, medium term
- **Conditions:** Show stocks forming a head and shoulders pattern with three peaks where the middle peak is highest, now breaking below the neckline support with volume at least 1.3× the 20-day average, RSI below 50, MACD showing bearish crossover, and the stock had at least 15% gain in the 3 months before the pattern formed.
- `query_id: 3f2fdf6e-a07e-4b93-a17c-e7acb08b14d6`

**13. Cup & Handle**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 20
- Tags: technical analysis, pattern breakout, volume surge, long-term trend, all stocks
- **Conditions:** Show stocks forming a cup and handle pattern where price made a rounded U-shaped bottom over the past weeks, followed by a small handle pullback of 5-15%, now breaking above the handle's resistance with volume at least 1.5× the 20-day average, price above 200-day SMA, and the cup depth between 15-35% from the prior high.
- `query_id: 9e59ed77-c8b0-4006-a4b7-97c34692c8d0`

**40. Death Crossover**  
- Universe label: Nifty 50 · Sentiment: bearish · Results at capture: 16
- Tags: momentum, technical analysis, bearish signal, short-term, moving averages
- **Conditions:** Show stocks where the 50-day moving average has crossed below the 200-day moving average recently, forming a death cross which signals a major bearish trend change.
- `query_id: 5ad5f5de-8471-4a4b-95a6-a00e3eef5df6`

**41. Golden Crossover**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 0
- Tags: momentum, technical analysis, moving averages, short term, bullish trend
- **Conditions:** Show stocks where the 50-day moving average has crossed above the 200-day moving average recently, forming a golden cross which signals a major bullish trend change.
- `query_id: 8fa041d2-330a-4cae-83f6-f62adf588584`

**48. Tight Range Consolidation**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 55
- Tags: consolidation, volume decline, price momentum, technical setup, mid-term
- **Conditions:** Show stocks consolidating in a tight range where the 20-day high-low spread is 10% or less, lasting 10-30 days with declining average volume, preceded by at least a 10% move (up or down) in the month before consolidation, with price currently near the range midpoint awaiting breakout.
- `query_id: 57f3a9ec-6217-4d69-a2d5-c1b94fa3ef0e`

**49. Rising Wedge (Bearish)**  
- Universe label: Nifty 50 · Sentiment: bearish · Results at capture: 3
- Tags: technical analysis, bearish pattern, momentum, nifty 500, volume surge, rsi divergence
- **Conditions:** Show stocks forming a rising wedge pattern where both highs and lows are rising but converging over the past 3-8 weeks, now breaking below the lower trendline with volume at least 1.3× the 20-day average, showing RSI bearish divergence (price making higher highs while RSI makes lower highs), and closing below the 20-day SMA.
- `query_id: ca08a256-0ed7-42f7-b7bd-a85a7a774e07`

**50. Triple Bottom - Breakout**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 87
- Tags: pattern recognition, momentum, volume surge, nifty500, technical analysis
- **Conditions:** Show stocks forming a triple bottom pattern with three troughs within 3% of each other over the past 2-6 months, now breaking above the resistance level with volume at least 1.5× the 20-day average, RSI above 55, MACD positive, and the stock was down at least 15% in the prior 6 months.
- `query_id: a7e26c55-ee44-4a20-906a-9de1465e181a`

### Momentum & Technical

**14. Bullish Crossover Sustained**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 4
- Tags: momentum, technical breakout, volume surge, short-term, trend following
- **Conditions:** Give me stocks where the price has crossed above its daily 200EMA within last 2 weeks and the price crossover was complemented with a surge in trading volume. Filter stocks where the price uptrend is still holding post the crossover and now the next resistance is at least 5% away and there should be at least 3 bullish candles within this week
- `query_id: a88806e9-ea5d-49f8-923c-eed50f09a6aa`

### Multi-Factor

**7. Quality + Momentum Fusion**  
- Universe label: Nifty 50 · Sentiment: neutral · Results at capture: 4
- Tags: quality investing, momentum investing, large cap, low debt, combined scoring
- **Conditions:** Rank all stocks on quality (ROE, ROA, gross margin, operating margin) and on momentum (6M and 12M returns), average the two scores, and pick the top 10% where debt‑to‑equity is 1 or less and market cap is above 1000 Cr
- `query_id: 09b28e56-4838-4ead-a94e-4d4a21175c2f`

**8. Risk‑Adjusted Momentum Rank**  
- Universe label: Nifty 50 · Sentiment: neutral · Results at capture: 72
- Tags: risk adjusted, large cap, momentum, volatility, medium term
- **Conditions:** Compute 6‑ and 12‑month returns divided by volatility for each stock, rank these risk‑adjusted returns, average the ranks, and select the top 20% where market cap is above 1000 Cr and price is above the 200‑day SMA.
- `query_id: d07cc83b-44de-45ba-8bff-fc35288c4c54`

### Price & Volume Action

**15. Top Losers**  
- Universe label: Nifty 50 · Sentiment: bearish · Results at capture: 23
- Tags: momentum, price decline, daily, short-term, selling pressure
- **Conditions:** Show stocks that are among the top losers today with price down more than 3%, indicating strong selling pressure.
- `query_id: 6043a66c-2a15-45ba-bd38-6440468b394d`

**16. Top Gainers**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 100
- Tags: momentum, top gainers, daily price change, short-term, high volatility
- **Conditions:** Show stocks that are among the top gainers today with price up more than 3%, indicating strong buying momentum.
- `query_id: d7a80bb9-980f-42da-ad9b-33ba35590471`

**20. Pullback in Uptrend**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 177
- Tags: momentum, technical analysis, buy the dip, moving averages, short-term
- **Conditions:** Show stocks in an uptrend (above 200-day SMA) that have pulled back to test the 50-day SMA or 20-day EMA, offering a potential buy-the-dip opportunity.
- `query_id: 200fe2e6-4b3e-4d7f-8270-42188f6a1ebd`

**21. Price Downtrend**  
- Universe label: Nifty 50 · Sentiment: bearish · Results at capture: 260
- Tags: momentum, downtrend, technical indicators, medium term, bearish
- **Conditions:** Show stocks in a clear downtrend where price is below both 50 and 200-day moving averages, with the 50-day below the 200-day, and RSI below 50.
- `query_id: d40c88e3-22f9-4895-b186-63d348c3f892`

**22. Price Uptrend**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 190
- Tags: momentum, technical analysis, moving averages, rsi, medium-term
- **Conditions:** Show stocks in a clear uptrend where price is above both 50 and 200-day moving averages, with the 50-day above the 200-day, and RSI above 50.
- `query_id: 01b15617-b4a7-4e45-ab56-df646aea7346`

**28. 52-Week Low**  
- Universe label: Nifty 50 · Sentiment: neutral · Results at capture: 57
- Tags: price proximity, value investing, momentum, short-term, quality check
- **Conditions:** Show stocks trading at or within 2% of their 52-week low, indicating either potential value opportunity or continued weakness.
- `query_id: dfb3638d-ac4c-46e9-afb6-c521c294561c`

**29. 52-Week High**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 57
- Tags: momentum, price breakout, technical screening, short-term, bullish
- **Conditions:** Show stocks trading at or within 2% of their 52-week high, indicating strong bullish momentum and potential breakout continuation.
- `query_id: 13f1f5f1-e912-49b5-a7bf-9af378f4bd49`

**31. Volume Spike**  
- Universe label: Nifty 50 · Sentiment: neutral · Results at capture: 39
- Tags: volume momentum, high volume, intraday activity, broad universe, short-term
- **Conditions:** Show stocks with unusually high trading volume today compared to their average, indicating significant buying or selling interest.
- `query_id: 9c04f519-77ac-4eeb-8a2c-7002f079e806`

**32. Volume Spike with Price Up**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 63
- Tags: momentum, volume surge, short-term, price action, equity screening
- **Conditions:** Show stocks that are up today with significantly higher than average volume, indicating bullish accumulation and strong buying interest.
- `query_id: 5df9b897-ed0d-49f1-abd6-60eddaf569d7`

**33. Volume Spike with Price Down**  
- Universe label: Nifty 50 · Sentiment: bearish · Results at capture: 81
- Tags: bearish, volume spike, price decline, short-term, momentum
- **Conditions:** Show stocks that are down today with significantly higher than average volume, indicating bearish distribution and strong selling pressure.
- `query_id: a37b09fd-bc2f-40aa-a797-58c6be52af99`

### Technical Indicators

**2. Indicator Confluence Breakout**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 19
- Tags: momentum, technical indicators, breakout, medium-term, bullish
- **Conditions:** Show stocks where price is above 50‑ and 200‑day SMA, MACD is on a bullish cross, Supertrend is bullish, RSI is between 50 and 70, and price is breaking above recent short‑term resistance
- `query_id: a6a44221-305e-43f5-839d-6bbd644306eb`

**17. ATR Expansion**  
- Universe label: Nifty 50 · Sentiment: neutral · Results at capture: 242
- Tags: volatility, momentum, atr, short-term, increasing volatility
- **Conditions:** Show stocks where ATR (Average True Range) is expanding and higher than recent levels, indicating increasing volatility and potential for a significant price move. Give stocks meeting this criteria in the last 7 trading sessions.
- `query_id: 334d2563-f1c5-4225-b598-a45f41a490b5`

**18. RSI Bearish Divergence**  
- Universe label: Nifty 50 · Sentiment: bearish · Results at capture: 91
- Tags: momentum, bearish divergence, technical analysis, short term, risk signals
- **Conditions:** Show stocks showing RSI bearish divergence where price made a higher high recently but RSI made a lower high, indicating weakening buying pressure and potential bearish reversal.
- `query_id: 129060ec-4d44-4730-b307-30907dd8bb69`

**19. RSI Bullish Divergence**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 614
- Tags: momentum, technical analysis, rsi divergence, short term, bullish reversal
- **Conditions:** Show stocks showing RSI bullish divergence where price made a lower low recently but RSI made a higher low, indicating weakening selling pressure and potential bullish reversal.
- `query_id: bd9ac111-b6bf-445a-92d5-c107cda4ec03`

**23. EMA 20 Crossover Bearish**  
- Universe label: Nifty 50 · Sentiment: bearish · Results at capture: 144
- Tags: momentum, short-term, ema crossover, bearish, technical analysis
- **Conditions:** Show stocks where price has crossed below the 20-day exponential moving average, signaling short-term momentum turning bearish.
- `query_id: 3719f966-63a3-4a67-928b-d2786d2ac565`

**24. EMA 20 Crossover Bullish**  
- Universe label: Nifty 50 · Sentiment: bearish · Results at capture: 30
- Tags: momentum, technical analysis, short-term, ema crossover, bearish signal
- **Conditions:** Show stocks where price has crossed below the 20-day exponential moving average, signaling short-term momentum turning bearish.
- `query_id: b5111989-5351-4c80-a70c-af29be154d5f`

**25. Stochastic Bullish Cross**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 82
- Tags: momentum, technical analysis, oversold, stochastic oscillator, short-term
- **Conditions:** Show stocks where Stochastic %K has crossed above %D from the oversold zone below 20, generating a bullish crossover signal.
- `query_id: d82ea6c8-9356-44fc-bfc3-ae06f098bc2e`

**26. Stochastic Overbought**  
- Universe label: Nifty 50 · Sentiment: bearish · Results at capture: 21
- Tags: momentum, technical indicator, overbought, stochastic oscillator, short-term
- **Conditions:** Show stocks with Stochastic oscillator above 80, indicating overbought conditions with potential for a pullback or consolidation.
- `query_id: fc01f7b3-12bd-4999-80bf-2eac10c24dea`

**27. Stochastic Oversold**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 91
- Tags: momentum, technical analysis, oversold, short-term, equity screening
- **Conditions:** Show stocks with Stochastic oscillator below 20, indicating oversold conditions with potential for a bounce or reversal.
- `query_id: 1e65def9-2214-4c17-b416-19ef9cc38af7`

**30. Bollinger Lower Band Touch**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 544
- Tags: momentum, technical analysis, bollinger bands, short-term, oversold
- **Conditions:** Show stocks that have touched or are near the lower Bollinger Band, indicating potential oversold conditions and a possible bounce opportunity.
- `query_id: 0f31b798-53f8-45b8-8bb0-5ba3515df53a`

**34. Bollinger Upper Band Breakout**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 49
- Tags: momentum, technical analysis, bollinger bands, breakout, short-term
- **Conditions:** Show stocks breaking above the upper Bollinger Band, indicating strong bullish momentum and potential trend continuation.
- `query_id: 606885d8-b645-49ab-bf31-74bbf0b15e8e`

**35. Bollinger Band Squeeze**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 26
- Tags: momentum, volatility squeeze, technical analysis, short-term, low volatility
- **Conditions:** Show stocks where Bollinger Bands are in a tight squeeze with low volatility, indicating a potential explosive breakout move is building.
- `query_id: 959323df-9e9e-4d98-8b39-7831984dae43`

**36. Supertrend Bullish Flip**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 24
- Tags: momentum, technical indicators, trend reversal, short-term, buy signals
- **Conditions:** Show stocks where the Supertrend indicator has just flipped from bearish to bullish, generating a fresh buy signal as trend reverses upward.
- `query_id: 6b6ded52-a26e-432c-bbc1-99693324b528`

**37. Supertrend Bullish**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 116
- Tags: momentum, technical indicator, supertrend, uptrend, price action
- **Conditions:** Show stocks where the Supertrend indicator is bullish with price trading above the Supertrend line, indicating an uptrend.
- `query_id: d40e1f2d-4b7d-4729-ae22-f96b18c3c422`

**38. Price Below All Moving Averages**  
- Universe label: Nifty 50 · Sentiment: bearish · Results at capture: 30
- Tags: momentum, bearish trend, technical analysis, moving averages, short to long term
- **Conditions:** Show stocks trading below their 20-day, 50-day, and 200-day moving averages, indicating a strong bearish trend with all timeframes aligned downward.
- `query_id: 801c533c-856e-4f17-be97-632b2a316159`

**39. Price Above All Moving Averages**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 72
- Tags: momentum, technical analysis, bullish trend, moving averages, short to long term
- **Conditions:** Show stocks trading above their 20-day, 50-day, and 200-day moving averages, indicating a strong bullish trend with all timeframes aligned upward.
- `query_id: 2b91f9fd-7c20-4ff0-b91e-42ebae468247`

**42. MACD Bearish Crossover**  
- Universe label: Nifty 50 · Sentiment: bearish · Results at capture: 11
- Tags: *(none)*
- **Conditions:** Show stocks where MACD line has just crossed below the signal line, generating a fresh bearish crossover signal indicating momentum turning negative.
- `query_id: 0a1d3a25-d5c5-4981-ad78-bad72cef7128`

**43. MACD Bullish Crossover**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 72
- Tags: momentum, technical analysis, macd crossover, short-term, bullish signal
- **Conditions:** Show stocks where MACD line has just crossed above the signal line, generating a fresh bullish crossover signal indicating momentum turning positive.
- `query_id: c5a409cb-88a0-4a79-ac5e-015354259b0e`

**44. MACD Bearish**  
- Universe label: Nifty 50 · Sentiment: bearish · Results at capture: 551
- Tags: momentum, technical analysis, bearish, macd, short-term
- **Conditions:** Show stocks where MACD line is below the signal line, indicating bearish momentum is building in the stock.
- `query_id: a2ca49ce-460f-47fd-b43c-981755595a08`

**45. MACD Bullish**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 241
- Tags: momentum, technical indicator, macd, bullish, equity screening
- **Conditions:** Show stocks where MACD line is above the signal line, indicating bullish momentum is building in the stock.
- `query_id: a3fd032a-a756-40a2-85bd-032e63d9fc26`

**46. RSI Oversold Bounce**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 277
- Tags: momentum, technical indicator, rsi, short-term, oversold bounce
- **Conditions:** Show stocks where RSI dropped below 30 recently and is now bouncing back above 30, indicating oversold conditions are reversing with potential upside.
- `query_id: d6f625cc-314d-4ba6-9c2b-ea5bf6e0b387`

**47. RSI Overbought Warning**  
- Universe label: Nifty 50 · Sentiment: bearish · Results at capture: 14
- Tags: momentum, rsi, overbought, short-term, technical analysis
- **Conditions:** Show stocks with RSI above 70, indicating overbought conditions where price may be extended and could see a pullback or consolidation.
- `query_id: b1cdb5cc-8cf4-4bda-8ff4-0b0050671a87`

### Value & Quality

**1. Balanced Trio: QVM Rank**  
- Universe label: Nifty 50 · Sentiment: neutral · Results at capture: 4
- Tags: value investing, quality investing, momentum investing, large cap, low debt
- **Conditions:** Rank all stocks separately on value, quality and momentum, average the three ranks into a composite score, and select the top 10% where debt‑to‑equity is at most 1.5 and market cap is above 1000 Cr
- `query_id: 30efeab4-0c64-406c-a0e5-1e7a042838c2`

**3. Efficient Capital Allocators**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 50
- Tags: growth investing, quality metrics, financial performance, medium capex, 3-year cagr
- **Conditions:** Show stocks with ROIC above 12% and ROE above 15%, sales or EBITDA growing at least 8% over 3 years, and capex‑to‑revenue in a healthy range around 5–25% (not zero and not excessive)
- `query_id: 8e76d3b6-dcf7-4323-b17d-1398a7c953ad`

**4. High Quality + Low PE**  
- Universe label: Nifty 50 · Sentiment: neutral · Results at capture: 43
- Tags: value investing, high profitability, low leverage, all sectors, fundamental screening
- **Conditions:** Show stocks in the cheapest 30% by PE with ROE above 15%, ROA above 8%, net profit margin above 10%, debt‑to‑equity below 1, and interest coverage of at least 3
- `query_id: d62aa82e-3f03-4c9f-9f9d-a0e51b3fa88e`

**5. High ROE + Earnings Momentum**  
- Universe label: Nifty 50 · Sentiment: bullish · Results at capture: 71
- Tags: growth investing, profitability, high roe, quarterly momentum, long-term growth
- **Conditions:** Show stocks with ROE above 15%, profit growing at least 10% in the last year and 8% over 3 years, sales growing at least 20% over 3 years, and preferably quarterly profit up at least 15% year‑on‑year
- `query_id: 755514ea-9dc7-4d8a-b23c-6b7dcc035ed7`

**6. Consistent Free Cashflow Generators**  
- Universe label: Nifty 50 · Sentiment: neutral · Results at capture: 57
- Tags: quality, cash flow, roe, all sectors, fundamental screening
- **Conditions:** Show stocks where at least 60% of operating cash flow becomes free cash flow, operating cash‑flow margin is positive, profit and cash flow are aligned (PAT‑to‑cash‑flow ratio between 0.8 and 1.3), and ROE is at least 12%
- `query_id: ac654e6d-3271-466a-9ad0-995a4e6606ae`

## Data quirks (verbatim, flagged — not corrected)

1. **#24 "EMA 20 Crossover Bullish" carries the BEARISH condition text** — the site's own copy-paste
   bug: its `query_text` says "price has crossed **below** the 20-day EMA… momentum turning bearish".
   Verbatim preserved above; the title says bullish, the text says bearish.
2. **Universe label "Nifty 50" is unreliable** — many screens return far more than 50 results
   (#19 RSI Bullish Divergence = 614, #44 MACD Bearish = 551, #30 Bollinger Lower Band = 544,
   #17 ATR Expansion = 242, #16 Top Gainers = 100). The label is stale/incorrect for those;
   actual scan universe is broader. #49/#50 even tag themselves "nifty500".
3. **Zero-result screens at capture**: #10 Triple Bottom (0) and #41 Golden Crossover (0).
4. **#42 MACD Bearish Crossover** has no tags at all.
5. Result counts are **point-in-time snapshots** (market data as of ~18:04 IST at capture);
   they are not part of the condition definition.
6. Conditions are written as natural-language prompts ("Show stocks …") — this product compiles
   free text into screens; the prompt text IS the condition of record, there is no separate
   structured rule list exposed on the public pages.

## Notes for our discovery work

- None of the 50 screens implements anything close to our detector families (RMV / EP / IPO base /
  base tightness / delivery / footprint). They are generic indicator screens (RSI/MACD/Stochastic/
  Bollinger/Supertrend/MA crosses), classic patterns (Cup&Handle, H&S, wedges, triple tops/bottoms),
  price&volume action, plus a Value & Quality fundamental family.
- The genuinely useful pickups for us remain the *mechanics*, already reviewed in
  `design/REVIEW_DISCOVERY_TRADL_20260920.md`: screen-confluence count as sort key,
  added/removed change feed, first-seen timestamps — **not** the individual screens.
- No Q/V/M/G letter definitions are exposed anywhere in the public data (still color-only,
  meaning hidden — consistent with the earlier ruling to leave them).
