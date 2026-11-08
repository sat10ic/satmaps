---
template: doc
theme: blueprint
lang: en
title: 03 Footprints of market elephants
subtitle: Spec section 3. How SatMaps sees the big buyers
---
Big funds are elephants. They cannot hide. They leave footprints across days and weeks. SatMaps reads those footprints from the exchange's own daily data.

## Why big buyers leave tracks

An elephant cannot buy a huge stake in one print. The price would lock at its daily limit. So the elephant buys a little each day for weeks. That smears its footprint over time.

The exchange publishes three useful daily facts: the share count actually taken home (delivery), the number of trades, and the average price paid. SatMaps uses all three.

```callout info Why this matters to you
You want to buy near where the big buyers bought, and not on the day the news hits. These footprints show who is in the share and at what price.
```

## Delivery share and ticket size

**Delivery** means shares moved into a buyer's account and held. A day trader squares up the same day, so it is not delivery.

**Ticket size** means the average size of one order. A big ticket means a fund. A small ticket means the crowd.

SatMaps does not trust a raw delivery percentage. Some calm industries always show high delivery. Instead it compares each share with its own past. A jump above its own normal is the signal. The code names are `Deliv_Z` and `Ticket_Z` (how unusual today is for this share).

The spec also asks for a strong close and a close above the day's average price. That shows buyers stayed in control to the end.

For smaller companies, SatMaps cross-checks the exchange's block-deal list. That tells it whether a spike is a real fund or one pre-arranged swap.

| Footprint | Everyday analogy | Status |
| :-- | :-- | :-- |
| Delivery unusual versus own history (`Deliv_Z`) | Footprints deeper than usual | ok BUILT |
| Ticket size unusual (`Ticket_Z`) | Big shopping carts, not small baskets | warn PARTLY BUILT |
| Close above the day's average price | Buyers won the day | warn PARTLY BUILT |
| Block-deal cross-check for small companies | Checking the receipt | no PLANNED |

## The price big buyers paid

SatMaps tracks the average price paid by big holders over about six months. The code name is `PRESENCE_DVWAP120` (delivery-weighted average price over 120 sessions). Analogy: you learn the elephant's average cost. If the price sits near that cost, you buy near the elephants.

The spec also names a "stealth accumulation" chip. It fires when price sits close to that cost while delivery grows quietly.

| Item | Status |
| :-- | :-- |
| 6-month big-buyer average price | no PLANNED |
| Stealth-accumulation chip and ruler | no PLANNED |

The audit lists the daily average-price column as missing from the SatMaps price store. This feature waits for that column.

## Wait for day 2

When a share shows a sudden burst of big-holder activity, do not buy that day. The informed buyers started the move. You would buy from them.

SatMaps puts a day-one burst on a watch list. It checks on day two. A buy on day one scored worse than zero in the author's own test.

| Item | Status |
| :-- | :-- |
| Day-one burst goes to the watch list | ok BUILT |

## The staircase and the lunch anomaly

The trading day splits into 13 half-hour blocks. SatMaps compares each block with the same block on recent days. That removes the normal busy open and close.

The **staircase** is several blocks in a row with rising volume. A fund is working its orders quietly. The **lunch anomaly** is heavy volume in the midday lull while price holds above the day's average. Retail traders are away at lunch, so this is the cleanest tell of an institution buying. The **closing ramp** is a late lift into the close, which passive funds drive.

All three need minute-level data from the broker. The author parked them until the broker token is re-authorised.

| Item | Status |
| :-- | :-- |
| Staircase | no PLANNED |
| Lunch anomaly | no PLANNED |
| Closing ramp | no PLANNED |

## Accumulation versus distribution

Over a base of several weeks, SatMaps counts two kinds of day.

- **Accumulation day:** high volume, high delivery, the share closes up, near its high.
- **Distribution day:** high volume with big delivery while price falls, or a rise with very low delivery. That is the crowd churning, not funds buying.

More accumulation than distribution says the elephants are loading up. The spec also flags a share that makes a new high on volume, then rests quietly for a few weeks while red-day volume dries up.

| Item | Status |
| :-- | :-- |
| Accumulation and distribution day counts | no PLANNED |
| Volume step-up and record-volume flags | no PLANNED |

## FII and DII convergence

FII means foreign institutions. DII means Indian institutions. When foreigners sell and Indian funds absorb the supply, the spec calls it the DII cushion (a cushion under the market).

SatMaps reads the final evening numbers for cash trades, scaled against the market's size. The spec gives example readings. Those readings colour the picture. They never trigger a trade. Page 06 covers this in full.

| Item | Status |
| :-- | :-- |
| FII and DII flows as background only | ok BUILT |
| Flow scaled by market size over 60 sessions | warn PARTLY BUILT |

## Freshness and time in base

A late-stage, crowded share is riskier than a fresh leader. SatMaps asks three questions.

1. **Stage:** is the share in its healthy second stage (a rising long-term trend after a flat base)?
2. **Base count:** is this the first or second base? Later bases get less weight. The spec bars breakout buys on a fourth base or later.
3. **Touch count:** the first pullback to the average line after a breakout is the best reload. Later touches fail more often.

The spec also describes the "beach ball under water". This share holds up when the index falls. Its strength line makes a new high before its price does.

| Item | Status |
| :-- | :-- |
| Base count and stage weighting | no PLANNED |
| Relative strength new high before price | warn PARTLY BUILT |
| Base score on the list | no PLANNED |
