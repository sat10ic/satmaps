---
template: doc
theme: blueprint
lang: en
title: 01 Why rigid checklists fail, and the 0-to-100 report card
subtitle: Spec sections 1 and 12.1, in everyday words
---
A rigid checklist rejects a great share for missing one line by a hair. SatMaps grades shares smoothly instead. It keeps hard yes-or-no checks only for one question: can you actually buy it?

## The problem: the boundary cliff

Many trading tools use a checklist. A share must pass every item. The author calls this an AND-gate checklist (an all-or-nothing filter).

The trouble is the cliff at each line. Imagine a school that fails any student who scores 89.9 when the pass mark is 90. The student is nearly identical to one who scored 90. The checklist treats them as opposites.

The spec reports a real case. An old four-gate filter cut 124 shares down to 9. It dropped good shares on tiny misses.

The checklist has a second flaw. A pattern that worked in a rising market can fail when the market turns choppy. The people on the other side of your trade change. A checklist cannot notice that.

| Idea | What it protects you from | Status |
| :-- | :-- | :-- |
| Knowing why checklists fail | Throwing away good shares on a tiny miss | ok BUILT (a design rule) |
| Tighter rules make you miss the early move; looser rules pile up small losses | Fixing a weak checklist by adding rules | ok BUILT (a design rule) |

## The fix: a 0-to-100 report card

SatMaps scores each share from 0 to 100. The code calls this `FUNNEL_GRADED` (a graded funnel). A share at 89.9 now scores almost the same as one at 90.

Analogy: a school report card with marks, not a pass or fail stamp. The list shows the best 15 or so. You rank them. You do not gate them.

| Piece | In plain words | Status |
| :-- | :-- | :-- |
| Smooth scoring kernels | The curve that turns a measurement into a smooth mark | no PLANNED |
| One score from 0 to 100 per share | The report card itself | no PLANNED |
| Old-versus-new race | Run the old checklist and the new card side by side on frozen paper trades | no PLANNED |
| Score bar on the list | A bar you can read at a glance | no PLANNED |

```callout info What you see today
The graded list does not carry a 0-to-100 score yet. The ledger marks the score field and the score bar as not built. Shares appear with a plain verdict word instead.
```

## Hard checks versus soft scores

Some questions have a real yes or no. Those stay as hard checks. They ask only: can I really buy this today?

```flow LR
(Every share in the market) -> {Can I physically buy it?}
{Can I physically buy it?} -> Hard check fails: set aside: no
{Can I physically buy it?} -> Soft score 0 to 100: yes
Soft score 0 to 100 -> (Ranked list for you to judge)
```

The hard checks, in plain words:

- The share is in the normal trading series (called `EQ`).
- It is not frozen at its daily price limit (a circuit lock).
- It trades enough money each day for your size.
- Your order stays under 5% of its daily volume.

| Item | Status |
| :-- | :-- |
| Hard "can I actually buy it" checks | warn PARTLY BUILT |
| One plain sentence per row naming the checks passed | no PLANNED |

## The eight-layer backdrop

The spec stamps every share with the market around it. It calls this the L0 to L7 state vector (eight layers of context). Think of a stage set behind an actor. The actor is the share. The set is everything else.

```tree
The eight layers of backdrop
  Layers 0 to 2 | the wide world
    Global rates, volatility, institutional money flow
  Layer 3 | the market's mood
    Sunny, bumpy or stormy
  Layers 4 to 5 | sector and owners
    Which industry leads, and who holds the share
  Layer 6 | the share's own shape
    The setup, such as a calm pocket inside a base
  Layer 7 | not named in the spec
    Unverified: the spec's example stops at layer 6
```

The spec names the layers only loosely. The grouping above follows the spec's one example row. Unverified: the spec text never defines layer 7 in words.

| Item | Status |
| :-- | :-- |
| Market-level backdrop (mood, breadth, volatility, flows) | ok BUILT |
| The backdrop stamped on every share row | no PLANNED |

## Market weather: sunny, bumpy, stormy

Analogy: an all-terrain SUV that changes gear for the road. SatMaps reads the weather and changes what it allows.

| Weather | Code name | What SatMaps does |
| :-- | :-- | :-- |
| Sunny | `EXPANDING` | Trend-following setups can run. Full normal size. |
| Bumpy | `CHOPPY` | Fewer setups. Smaller size. Early partial exits. |
| Stormy | `FLUSH` | The system switches off standard breakouts. Pilot size or cash. |

The spec adds a recovery state after a washout, called `RECOVERY`. The home screen shows one plain sentence about it, such as "market is recovering, more stocks rising".

| Item | Status |
| :-- | :-- |
| Weather sentence on the home screen | ok BUILT |
| One router label on the state card | warn PARTLY BUILT |
| Smaller size on half-risk nights | ok BUILT |

## The one rule that never bends

```callout ok Context, not a trigger
Money-flow and macro readings colour the picture. They never open or close a trade by themselves. The spec has a banner that says so. It also says no screen hard-rejects a share: verdicts are words, not gates.
```

| Item | Status |
| :-- | :-- |
| "Context, not a trigger" banner | ok BUILT |
| No hard rejection gates | ok BUILT |
| Forward paper trading as the only judge of a rule | warn PARTLY BUILT |
