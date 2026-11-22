# Edge hunt O: combinations (22 Nov 2026)

Registration: `design/EDGE_HUNT_O_PREREG_2026-11-22.md` (md5 987a98909708c9831fb07b377d22fe8f), committed before the run (1de552a). Numbers: `design/data/edge_hunt_o.json`. 299,134 stock-evenings on 421 evenings, 38 measures given together (liquidity, gaps, today's bar, footprints, strength, character, group, market situation). A runner = a close 30% up before a close 15% down within 60 sessions of the next open. The model was trained only on earlier years and scored on 2023, 2024, 2025 and 2026.

**Registered reading: not shown that combining adds to plain strength (ahead of both strength lists in 1 of 4 test years).**

## What the 20 highest-scored stocks each evening did, on years the model had not seen

| Year | Any stock: runners in 100 | Model's 20 | 20 strongest over 63 sessions | 20 strongest over the year to a month ago | 60 sessions against the average stock (model / 63 / year) |
|---|---|---|---|---|---|
| 2023 | 22.7 | 39.4 | 38.8 | 41.1 | +6.9% / +7.4% / +8.3% |
| 2024 | 15.5 | 26.6 | 24.5 | 29.9 | +0.4% / -1.0% / +5.4% |
| 2025 | 10.4 | 19.5 | 17.8 | 18.0 | +0.6% / -0.7% / -1.5% |
| 2026 | 16.3 | 30.9 | 34.3 | 35.7 | +8.3% / +9.7% / +10.2% |
| **all four** | **16.2** | **28.8** | **28.2** | **30.6** | +3.6% / +3.2% / +5.1% |

- **The combination finds runners at nearly twice the rate of any stock** (28.8 against 16.2 in 100; difference 12.63, range 11.44 to 13.72), in every test year.
- **Plain strength does the same, and the slow kind does a little better**: the 20 strongest over the year to a month ago held 30.6 runners in 100; the model's lead over the 63-session list is 0.59 (-0.65 to 1.86) and against the year list it is behind by 1.82 (-3.04 to -0.62).
- The price of all three lists is the same: more of their stocks also fall 15% first (37.2, 42.3, 36.7 in 100 against 27.4 for any stock).

## Where the model looked (it was free to use anything)

1. usual daily move (%) (0.038)
2. distance from its 200-session average (%) (0.0119)
3. rise over the year to a month ago, rank (0.0104)
4. money traded a day (20-session middle, log) (0.0094)
5. market: 20-session move (%) (0.0088)
6. market: share of stocks above their 50-session average (0.0068)
7. price (log) (0.0057)
8. distance under its 250-session high (%) (0.0056)
9. market: how spread out stocks' 20-session moves are (0.0035)
10. market: sessions since a washout (capped at 60) (0.0026)
11. market: that share's change over 5 sessions (0.0023)
12. its group's 63-session rise, rank among groups (0.0019)

Not among its first twelve: any delivery, trade-size or up-day-volume footprint; any gap measure; the close against the day's average price. Given all of them at once and allowed to combine them freely, it leaned on how much a stock moves, where it stands against its long averages, slow strength, liquidity and price, and the state of the market.

## The model's own situations, in plain words, with what actually happened in the test years

| Situation | Stock-evenings | Runners in 100 | Fell 15% first, in 100 | 60 sessions against the average |
|---|---|---|---|---|
| usual daily move (%) over 3.38 and market: how spread out stocks' 20-session moves are at or under 10.71 and usual daily move (%) over 4.32 | 22,158 | 24.9 | 36.1 | +0.60% |
| usual daily move (%) at or under 3.38 and price (log) at or under 2.32 and distance from its 200-session average (%) over 1.06 | 6,978 | 21.0 | 17.4 | +3.44% |
| usual daily move (%) over 3.38 and market: how spread out stocks' 20-session moves are at or under 10.71 and usual daily move (%) at or under 4.32 | 18,788 | 16.6 | 31.1 | +0.12% |
| usual daily move (%) over 3.38 and market: how spread out stocks' 20-session moves are over 10.71 and distance from its 200-session average (%) over 13.65 | 49,343 | 24.1 | 34.5 | +1.90% |
| usual daily move (%) at or under 3.38 and price (log) at or under 2.32 and distance from its 200-session average (%) at or under 1.06 | 8,581 | 8.8 | 32.8 | -2.38% |
| usual daily move (%) over 3.38 and market: how spread out stocks' 20-session moves are over 10.71 and distance from its 200-session average (%) at or under 13.65 | 38,746 | 17.4 | 32.2 | -0.30% |
| usual daily move (%) at or under 3.38 and price (log) over 2.32 and usual daily move (%) over 2.50 | 52,483 | 10.2 | 24.7 | -0.91% |
| usual daily move (%) at or under 3.38 and price (log) over 2.32 and usual daily move (%) at or under 2.50 | 35,008 | 5.4 | 15.7 | -1.52% |

Any stock in the test years: 15.8 runners in 100. Two things stand out. Jumpiness is the first split everywhere: a stock that usually moves over 4.3% a day ran 24.9 times in 100 and fell first 36.1 times. And one calm corner has more runners than fallers: stocks that usually move 3.4% a day or less, priced under about Rs 210, above their 200-session average (21.0 runners against 17.4 fallers in 100, +3.44% at 60 sessions, 6,978 stock-evenings). That corner was found by looking and is a lead, not a result.

## A fault in the question, and the follow-up

The target "+30% before -15%" rewards jumpiness by itself: a stock that moves 6% a day gets to +30% and to -15% more often than one that moves 2%. The model duly spent most of its attention there. So this run cannot say that footprints, gaps and liquidity are useless in combination; it says they did not help with that question. Edge hunt O2 (registered, `design/EDGE_HUNT_O2_PREREG_2026-11-22.md`) asks the same model for a runner in each stock's own units (+6 usual daily moves before -3), which removes that pull.

## What this means for the tool

- The shortlist's backbone should be slow strength (the year to a month ago), which is what the slow rule already ranks by; the 63-session leader list is no better at finding runners and loses more of them to a 15% fall.
- No combination score is added: by the registered reading it did not beat plain strength.
- Goes on the LAB card with the earlier studies.

## Limits

Five and a half years; the model saw two before its first test year. Outcomes of nearby evenings overlap, and the same strong stocks are picked evening after evening, so "20 a night" is far fewer than 20 independent bets. No cost is taken off the 60-session figures. Today's group map. No intraday data, results numbers or named buyers.
