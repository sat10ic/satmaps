---
template: doc
theme: blueprint
lang: en
title: 06 Where the money flows
subtitle: Spec section 9 (read from copy 1), plus sections 3 and 12.1
---
Money flows tell you who is buying and who is selling the whole market. SatMaps shows them as background. They never trigger a trade.

## The two big camps

FII means foreign institutional investors. DII means domestic institutional investors, such as Indian mutual funds and insurers.

**What matters to you:** when foreigners sell and Indian funds absorb, the market often holds. When both sell, risk rises. This is the backdrop for every trade.

**Analogy:** two rivers feeding one lake. You want to know which one runs faster this week.

```callout ok The governing rule
Flows are conditioning axes (background context). They are never triggers and never size a trade. The banner reads "Context, not a trigger".
```

| Item | Status |
| :-- | :-- |
| Flows demoted to background only | ok BUILT |
| Final evening FII and DII cash numbers | warn PARTLY BUILT |

## FII and DII cash, scaled to the market

The old way used a fixed rupee band, such as plus or minus 1,500 crore. That band is out of date. The market has grown, and one day now moves far more than that.

SatMaps scales each day's flow by the exchange's total cash turnover. It also compares each day with its own last 60 sessions (a "Z-score": how unusual today is). So a big number in a big market no longer looks like a shock.

The spec also reads the **DII cushion**: foreigners sell in cash while Indian funds absorb the supply.

| Item | Status |
| :-- | :-- |
| Flow as a share of market turnover, 60-session comparison | warn PARTLY BUILT |
| The 60-session reading shown on the flow panel | no PLANNED |
| Streak words (days of selling or buying in a row) | warn PARTLY BUILT |
| A study of what follows a long foreign-selling streak | no PLANNED |

The spec once claimed that buying after a selling streak gives "three times the alpha". The audit found no proof and dropped the constant. It became a test instead.

## Index-futures positioning

FII also holds bets on index futures. Much of that is hedging against their cash holdings, so it reads differently from cash buying.

The spec watches the foreigners' long share of those bets. When it falls to the bottom tenth of its own history, a short squeeze can follow. Short covering means shorts buy back and lift the price. SatMaps marks that zone on a small chart. It says "squeeze can follow", not "buy".

**Analogy:** a crowd leaning hard one way. A small push the other way tips it.

| Item | Status |
| :-- | :-- |
| Long-share sparkline on the flow panel | warn PARTLY BUILT |
| Shaded bottom-tenth band and rarity dot | warn PARTLY BUILT |
| Five-day turn word ("recovering") | warn PARTLY BUILT |

## Large companies versus small companies

The spec shows the Nifty 50 (the biggest companies) against the Smallcap 250 over 20 days. A gap tells you who leads.

In the spec's example, large companies led and small companies lagged. Domestic funds absorbed large-company blocks. That is only an example.

There is one more split. Large-cap mutual funds keep little cash. Small-cap funds hold much more, because SEBI liquidity rules push them to. The spec shows both numbers side by side on the flow panel.

| Item | Status |
| :-- | :-- |
| Large versus small 20-day spread with a bar | ok BUILT |
| A sentence on who is accumulating | ok BUILT |
| Mutual-fund cash by fund category | warn PARTLY BUILT |
| Net block flow split by company size | warn PARTLY BUILT |

## Block deals

A block deal is one very large trade between big players. The exchange publishes a list. For smaller companies SatMaps checks it, so a delivery spike is not a single pre-arranged swap.

The spec also watches the first ten minutes after a block deal. Prices there often move away from fair value for a short time.

| Item | Status |
| :-- | :-- |
| Block-deal list as a cross-check | no PLANNED |
| Ten-minute block dislocation | no PLANNED |

## New listings and the swap

The spec notes a rotation. Foreigners sell large, old index names. They buy new listings through the primary market. You can see this in the shareholding data.

| Item | Status |
| :-- | :-- |
| A rotation line on the IPO or flow panel | no PLANNED |

## Indian open-source ideas, ported in plain

The author took patterns from two public Indian projects. SatMaps copies the idea, not a package.

- **Delivery-weighted cost over six months.** This comes from a project called `myra`. SatMaps ports it into its own footprint code. Page 03 covers it.
- **Announcement, participant-position and daily-price ingestion.** These come from `NseKit-MCP` and `MrChartist`. They feed the flow data.

| Item | Status |
| :-- | :-- |
| The six-month cost port | no PLANNED |
| The ingestion patterns | warn PARTLY BUILT |
