---
template: doc
theme: blueprint
lang: en
title: 02 The four coaches
subtitle: Spec section 2. Four teachers, each with one specialty
---
Think of four cricket coaches. They are not rivals. Each one coaches a different skill. SatMaps picks the coach that fits the weather and the share.

## The ladder of four coaches

The coaches climb from simple to subtle. The first coach protects your money. The last coach reads crowd psychology.

```tree
Four coaches, simplest to subtlest
  Tier 1: Manas | mechanical survival
    Fixed risk, evening scan, safety orders
  Tier 2: Umang | market health and news
    Breadth, earnings surprises, early entries
  Tier 3: Sakata and Dalton | tug of war over days
    Candle stories and the daily auction
  Tier 4: Chhirag | behaviour and new listings
    Nested patterns, IPO shapes, cheat entries
```

All four share one base rule: risk a small, fixed part of the account on each trade. The spec gives 2% of the account per trade as the owner's main profile. Page 04 explains it.

## Coach 1: Manas Arora, the 15-minute routine

**Edge:** a part-time worker can trade well with 15 minutes at the open and 15 minutes after the close. The method fixes the loss before the trade starts.

**Analogy:** a seatbelt before the car moves.

| Setup | In plain words | Status |
| :-- | :-- | :-- |
| Strong Start | The share opens above yesterday's close, holds its low, and clears yesterday's high in the first minutes. Skip it if it gaps up too far | no PLANNED |
| Busted | The share dips under a support line on the 15-minute chart, then reclaims it within a few bars. A false breakdown | no PLANNED |
| Dual Trail exit | Keep your first stop. Then trail the 20-day average line. A 3-bar swing low acts as an emergency stop | warn PARTLY BUILT |
| Pullback to the 20-day line | A rising share rests back to its average line on drying volume | warn PARTLY BUILT |
| Runaway-gap veto | If the share opens too far above the buy point, the reward-to-risk is ruined. The plan says skip | no PLANNED |
| Tighten the trail after a big gain | Move to a closer line once the gain is large | no PLANNED |
| Sell most into a vertical climax | Sell about 60% when the share rockets, trail the rest | no PLANNED |

## Coach 2: Umang (StocksGeeks), market health and news

**Edge:** big news moves a share for weeks. And a breakout fails when the market's breadth is weak.

**Analogy:** check the whole team's form before you bet on one player.

| Setup | In plain words | Status |
| :-- | :-- | :-- |
| Episodic Pivot (EP) | A share gaps up on a real earnings or news shock. Big funds keep buying for weeks. Traders call the drift after earnings PEAD (post-earnings drift) | warn PARTLY BUILT |
| Market breadth gauge (MBI-EM) | Counts how many stocks rise versus fall, to say when to press and when to sit in cash | warn PARTLY BUILT |
| Recursions and spurts | Enter early inside a rising move: a small pullback (recursion) or a burst off an average line (spurt). The stop sits much closer | no PLANNED |
| Triple-layered protection | Three layers: a starting stop, partial profit-taking into strength, and a trail on the rest | no PLANNED |
| Stock-nature quartet | Four traits: straight-line trend, strong bursts, clean pivots, few ugly gaps | no PLANNED |
| Area of interest | Is the share above its old base (up base) or does it still need repair (down base)? | warn PARTLY BUILT |

```callout info Earnings-surprise status
The EP card shows the gap and the result in words. The screen does not yet show the result at one, three, five, ten and twenty days with the count of past cases next to each.
```

## Coach 3: Sakata and Dalton, the multi-day tug of war

**Edge:** one candle tells you little. A story over several days tells you who holds the shares.

**Analogy:** a tug of war. You watch who gives ground over days, not one pull.

| Setup | In plain words | Status |
| :-- | :-- | :-- |
| San-po (Rising Three Methods) | One big up day. Three or four small, quiet days inside its range. Then a push higher. Volume and delivery must shrink in the quiet days. That shows holders are not selling | no PLANNED |
| Auction tug-of-war | Reading each day as a market auction: who accepted the price, who rejected it | warn PARTLY BUILT |
| Squat rule | If day one closes weak, below your entry, in a choppy market, cut half | no PLANNED |
| 1/(m+1) de-risk | A fixed ladder to sell parts as the gain grows, so the trade becomes free of risk | no PLANNED |
| Tandem Low Range | Two very quiet bars near the top of a base | no PLANNED |
| Rising strength | Prefer a relative-strength line that is rising now, not one that is merely high | no PLANNED |

The spec quotes a 94% result for a Dalton pattern. The ledger marks it Unverified. Treat it as a hypothesis, not a fact.

## Coach 4: Chhirag Kedia, behaviour and new listings

**Edge:** read the crowd's mood bar by bar. A short pattern means little alone. The same pattern inside a bigger setup means a lot.

**Analogy:** Russian nesting dolls. The small doll only matters if the right big doll holds it.

| Setup | In plain words | Status |
| :-- | :-- | :-- |
| Mother and child nesting | A tiny pause (child) sits at the right spot inside a 4-to-8 week base (middle), inside a multi-month pattern (mother). The child gives an early entry with a tiny stop | no PLANNED |
| IPO shapes | Five shapes for new listings: flag or J-curve, shallow and narrow, shallow and wide, deep and wide, and bottom carving (a very deep repair) | warn PARTLY BUILT |
| Three IPO clocks | Days since listing, days actually traded, days in the current base | warn PARTLY BUILT |
| Time-compression penalty | A deep base that recovers too fast gets a lower score, because a V shape traps buyers | warn PARTLY BUILT |
| +4R de-risk | Sell a quarter of the position when the gain reaches four times your risk. That locks in one unit of profit | no PLANNED |
| Pocket pivot check | First pocket pivot beats a repeat one. Rising wedges get a veto | no PLANNED |
| Cheat entry | An early entry inside a calm pocket, below the old high | no PLANNED |

## The three-pane stock card

One screen can show all four coaches at once: a weekly mother pane, a daily child pane, and a footprint pane. The audit lists it as partly present on the stock card.

| Item | Status |
| :-- | :-- |
| Stock card with weekly, daily and footprint panes | warn PARTLY BUILT |
| Teacher name shown on each list row | warn PARTLY BUILT |
| Verdict word on each lane row | ok BUILT |
