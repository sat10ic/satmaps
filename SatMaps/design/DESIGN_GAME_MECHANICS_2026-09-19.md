# SatMaps RTS — game mechanics for selection and trade management

Author: Claude Opus 5 · Date: 2026-09-19 · Attribution-ID: `attr-satmaps-game-mechanics-20260919-010`
Scope: **stock selection** and **trade management** only. Mentors / practitioner layer: deferred by owner.
Status: brainstorm → proposal. No code. Slots into `build_graph_v2` nodes V12–V16 (see §6).

---

## 0. The one idea

A re-skin changes the **nouns** (stocks → settlements, sectors → territories). A game changes the **verbs**, and adds **scarcity**, **persistence** and a **win condition**.

The current prototype renamed things. It still has the verbs of a dashboard: look, hover, open, click a button.

So the design rule for everything below:

> **The market is terrain, not the enemy. The enemy is your own leaks.**
> Your resources are capital, risk heat, position slots and attention.
> You win a turn by spending them well, not by making money that night.

Your four named leaks are late entries, late exits, micro-sizing and over-trading. Every mechanic below is built to attack at least one of them, and each one says which.

---

## 1. The turn has two phases

```
                    ┌───────────────────────── ONE TURN = ONE EVENING ─────────────────────────┐
                    │                                                                          │
  bhavcopy lands ─► │  PHASE 1 · MUSTER (management)        PHASE 2 · DEAL (selection)        │ ─► End Turn
                    │  units in the field report            tonight's hand is dealt            │     orders lock
                    │  status effects resolve               play / hold / discard              │     Dispatch prints
                    │  give stance orders                   set ambushes on held cards         │
                    │  retreats + captures logged           supply & heat enforce limits       │
                    └──────────────────────────────────────────────────────────────────────────┘
                                                   │
                            next session resolves ▼  ambushes fill / miss / gap → units spawn
```

**Management comes first.** Every RTS player checks their army before building new units, and every good trader reviews open positions before scanning. The game enforces that order: the Deal phase does not open until the Muster is acknowledged.

---

## 2. Selection mechanics

### S1 · The Deal: tonight's candidates arrive as a hand of cards

The gated shortlist (the roughly 18 that survive the radar gates) is **dealt** as cards, in rank order.

- **Hand size is limited:** `open slots + 2`, so with 2 of 4 slots free you get 4 cards, not 18.
- **Every card must be resolved before End Turn:**
  - **Play**: commit to an ambush (S5).
  - **Hold**: goes to your reserve pile and stays visible next turn.
  - **Discard**: one-tap reason chip (`late` · `wide stop` · `weak theme` · `thin` · `no catalyst` · `regime` · `other`).
- Unresolved cards block End Turn. There is no "I'll look later".

**Attacks over-trading.** You can't play 18 cards; you get a hand and have to choose. Every discard reason feeds the journal for free.

*Feel:* Balatro / Slay the Spire. The satisfaction is in the choosing.

### S2 · Supply cap = maximum concurrent positions

HUD, always visible: **`SUPPLY 2 / 4`**.

- At ₹1.5L, supply is roughly 3–4 real positions. The number is an owner decision (see §7).
- **Full supply means cards can only be Held.** The Play button greys out with the reason `supply full — retreat or wait`.
- Supply frees up when a unit retreats (stop) or is fully captured (exit).

**Attacks over-trading.** StarCraft players never argue with supply block; they plan around it.

### S3 · Heat bar = total open risk

Each deployed unit burns heat equal to its risk (planned stop × size ÷ capital).

```
HEAT ▓▓▓▓▓▓░░░░  4.1% / 6.0%        regime cap: CHOP 6% · BULL 8% · BEAR 4%
```

- **The regime sets the cap.** A BEAR chapter shrinks it, so the tape changes how hard you can push, mechanically and not as a warning label. This finally connects the TAPE band to action.
- A card whose risk would overflow heat can't be played at full size. It shows `fits at 62% size`, or `does not fit`.

**Attacks micro-sizing and regime blindness.** Size becomes what heat allows, not a gut number. And undersizing becomes visible, because unused heat sits there like unspent mana.

### S4 · Card anatomy: the card *is* the selection checklist

```
┌──────────────────────────────────┐
│ VIJIFIN            ◐ forming 4w  │  ← stage glyph + base age
│ Finance · NBFC                   │
│──────────────────────────────────│
│ trigger ₹ 71.40   +1.8% · 0.6 ADR│  ← distance to pivot, % AND ADR
│ stop    ₹ 68.10   −4.6% · 1.3 ADR│  ← stop width in ADR
│ fits    420 sh · heat 1.9%       │  ← size that fits supply + heat
│──────────────────────────────────│
│ EP · DELIV+ · THEME ▲#3          │  ← keywords (glossary on hover)
│ against: close range 48% (wick)  │  ← contrary line, always present
└──────────────────────────────────┘
    frame = EVIDENCE QUALITY (n, coverage) — never signal strength
```

- **Keywords** work like card-game keywords: `EP`, `VCP`, `POCKET PIVOT`, `DELIV+`, `LADDER`, each with a one-line glossary. New users learn the vocabulary by playing.
- **Rarity frame = evidence quality.** A thin-data 6/6 card gets a plain frame; a well-evidenced 4/6 gets an engraved one. This is the spec's "richness scales with evidence, not signal", made into a card frame.
- **Cracked cards.** A card whose stop exceeds the ADR ceiling renders cracked and **cannot be played**, with the reason on its face. It isn't hidden; it's visibly broken. That turns the G47 gate into something you can see and learn from.

### S5 · Ambush orders: fix late entries by deciding at night

The single mechanic that most directly attacks **late entries**.

- Playing a card doesn't buy anything. It **sets an ambush**: a buy-stop at the trigger, a stop, and a size, locked at End Turn.
- The next session **resolves** the ambush:

| Next session | Resolution | Card fate |
|---|---|---|
| high ≥ trigger, open < trigger | **filled** at trigger + slippage | spawns a unit (M1) |
| open ≥ trigger (gap-through) | **filled at open**, or **refused** if > X ADR past pivot (G4 no-chase) | unit, or card → *gone* |
| high < trigger | **not triggered** | returns to hand, ambush can re-arm |
| high = low (limit lock) | **no fill** | returns, `locked` status |

- The decision is made calmly at night, with the full picture, and the order block exports through Dispatch. At 9:15 there's nothing to decide.
- **A card that runs away is gone.** It flips to a greyed `ran without you — don't chase` state. There's no "buy it anyway" button. Missing a trade is shown as a normal outcome, not a failure.

*Feel:* the RTS order queue. You plan the attack and the turn plays it out.

### S6 · Scouting and fog regrowth: selection coverage

- Territories you haven't opened in **N turns** fog back over, and the mist thickens gradually.
- Opening a territory (drilling into its sub-industries) **lifts the fog** and reveals its forming bases as face-down cards.
- A small line in the Muster: `blind spots: Energy (14 turns), Utilities (22 turns)`.

This catches the classic selection leak of only ever looking where you already look. The fog stops being just a missing-data metaphor and becomes a record of *your attention*.

### S7 · Card lifecycle across turns = the setup stages

Cards persist, so stages become something you *see happen*:

```
face-down (forming, base building)  →  ready (within 0.5 ADR of pivot)  →  triggered (breaking)
        │ progress bar = base maturity (weeks, tightening)                        │
        └──────────── failed base / played out ──► card crumbles, logged ◄─────────┘
```

The Hold pile becomes a living watchlist. Cards in it tick along each turn, and you watch bases mature toward readiness instead of re-scanning from scratch every night.

### S8 · Selection training: "Night Replay" puzzles

Built entirely on `history/snapshots/` (128 sessions):

- You're dropped into a **past night** with that night's real hand, and the future stays hidden (blind-replay control).
- Play, hold or discard, and set ambushes.
- **Reveal:** the next 10 turns play out; you see R outcomes for your plays **and for your discards**.
- Scored on **process** (were the levels within the rules, was the discard reason valid) plus **outcome in R across many puzzles**, never on a single outcome.

This is the Lichess-puzzle mechanic for stock selection, and pattern recognition gets trained with zero money at risk. It's the most "game" thing on this list and probably the most useful.

---

## 3. Trade-management mechanics

### M1 · Units in the field: open positions have an HP bar

Each open position is a **unit** standing in its theme territory on the map, and in a roster panel.

```
 VIJIFIN  ⚑ Finance         stance: ADVANCE
 HP  ████████░░  +1.4R      fence ₹70.10 (breakeven+)   turn 6
 status: ◆ Overextended (2.3 ADR above 10EMA)
```

- **HP** = distance from price to the current stop, in R. Full means comfortably above the fence; empty means at the fence.
- **Fence line** = the stop, drawn on the unit's chart and as a fence around the unit on the map.
- Units **carry across turns**. That persistence is what makes it a campaign.

### M2 · Stances: trailing rules as orders

Each night in the Muster you confirm a stance for every unit. The tool **proposes** from the rules; you **confirm or override, with a reason**.

| Stance | Rule | When proposed |
|---|---|---|
| **Hold ground** | initial stop stays | until +1R |
| **Advance** | stop → breakeven + costs | after +1R |
| **Pursue** | trail under 10EMA / higher lows | trend intact, after +2R |
| **Take ground** | sell ⅓ at target | plan's first target hit |

Overrides are allowed, logged, and tracked in the character sheet (P1). **Attacks late exits.** The trailing decision is made each night by rule, not in the moment.

### M3 · Status effects: exit conditions you can *see*

Instead of numbers you have to notice, units visibly carry conditions computed from data the tool already has:

| Status | Trigger (from existing fields) | Proposed order |
|---|---|---|
| ◆ **Overextended** | > X ADR above 10EMA | take ground (partial) |
| ⌛ **Stalled** | N turns, < 0.5R progress | time stop, retreat |
| ▼ **Wounded** | close below 10EMA or key MA | tighten fence |
| ☁ **Fatigued** | rally on falling volume / distribution day (`deliveryConf`, `rvol20`) | tighten fence |
| ⛓ **Supply cut** | theme territory flips to FADE / DETER (`themeState`) | tighten fence / reduce |
| ⚠ **Surrounded** | > Y% of heat in one theme (`setupCount` / theme exposure) | no new cards from that theme |
| 🔒 **Locked** | circuit band / T2T / surveillance change | exit plan note |

**This is the heart of trade management as a game.** Late exits happen because the exit condition is a number you didn't look at. Here it's a condition the unit visibly *has*, with a proposed order attached.

### M4 · Retreat is an order, not a death

- Stop hit → the unit **retreats** with its R logged. Neutral animation; no explosion, no red flash.
- **Honouring a stop earns process XP** (P2). Moving a stop *down* is allowed, but it's a logged override that dents the Discipline stat.
- Captured ground (partials, full exits at target) plants a small flag on the territory: a quiet map history of where you actually made progress.

### M5 · After-action report per closed unit

When a unit leaves the field, a one-card AAR:

```
VIJIFIN · 9 turns · +2.1R net of costs
entry   planned ₹71.40  actual ₹71.55   (patience ✓  +0.2% / 0.07 ADR)
size    planned 420     actual 420      (sizing ✓)
exit    plan: trail 10EMA → exited ₹78.90 on rule   (discipline ✓)
giveback from peak: 0.6R
```

Every AAR feeds the character sheet. Over time, the AARs *are* your trade audit, the kind you had to do by hand across 420 trades, now built automatically.

### M6 · Management training: "Hold or Fold" puzzles

From the snapshot store: pick a historical breakout and walk it forward one turn at a time. Each turn you choose a stance. At the end, compare your path against:
- the pure rule path,
- buy-and-hold,
- the best possible exit (shown last, labelled hindsight).

Scored in R. This trains the late-exit leak with no money at risk.

---

## 4. Progression: only these two processes, never P&L

### P1 · Character sheet = your leaks as stats

```
 ─── COMMANDER · level 7 · chapter: BEAR SIEGE ───────────────
 PATIENCE      ████████░░  entries avg 0.2 ADR past pivot      (late-entry leak)
 SELECTIVITY   ██████░░░░  1.4 plays / turn · 31% of hands     (over-trading leak)
 SIZING        ███████░░░  actual = 88% of planned size        (micro-size leak)
 DISCIPLINE    █████████░  stops honoured 19/20                 (stop integrity)
 EXIT TIMING   █████░░░░░  giveback from peak 1.3R avg         (late-exit leak)
 COVERAGE      ██████░░░░  2 blind-spot territories             (selection breadth)
```

**The character sheet is the leak audit**, recomputed every night from your own decisions. That's what makes the progression feel earned: the stats that go up are exactly the habits you said you want to fix.

### P2 · XP and levels: earned for process, unlock complexity

- **XP comes from:** resolving the hand with reasons; setting ambushes rather than chasing; honouring stops; confirming stances; completing puzzles; justified no-trade nights in a BEAR chapter.
- **Never from:** profit, number of trades, win streaks.
- **Levels unlock tools, never risk.** Examples: Quadrant screen, the screen atelier, custom stance rules, a larger puzzle library. They never unlock bigger supply, bigger heat, or leverage.
- **Veteran start:** you can begin at a high level with everything unlocked. Progression is for learning, not a paywall on your own tool.

### P3 · Chapters = regimes, each with its own win condition

| Chapter | Regime | Rule change | Win condition |
|---|---|---|---|
| **Siege** | BEAR | supply −1, heat cap 4% | preservation: no unit loses > 1R, journal every discard |
| **Skirmish** | CHOP | heat cap 6% | selectivity: ≤ 1 play per turn, zero chases |
| **Expansion** | BULL | heat cap 8% | pressing: size plays to full heat, pursue winners |

The chapter flips with `regime.parquet` (with the 3-session hysteresis already specified). A chapter-end card summarises your conduct in it, e.g. *"Turn 118: sat in cash through the correction"*, as the spec already imagines.

### P4 · Achievements: process only

`Iron Fence`: 10 stops honoured in a row · `Patient Hunter`: 5 fills within 0.25 ADR of pivot · `Siege Survivor`: finish a BEAR chapter with no unit below −1R · `Clean Hands`: 20 turns, zero chases · `Full Muster`: 30 turns with every unit's stance confirmed.

**No achievement ever references money.**

---

## 5. Hard anti-casino rules (acceptance tests, not guidelines)

1. XP, levels, achievements and chapter wins are **computed from process fields only**. A test asserts that no P&L field is an input.
2. **Nothing punishes not trading.** No streaks that break on rest days, no "you haven't played in 3 days".
3. **No random rewards.** Nothing like loot boxes or variable-ratio payouts.
4. **Supply and heat are hard caps**, and no unlock raises them. Only the owner risk policy can.
5. **Outcomes appear only after a decision is locked** (blind replay, ambush resolution).
6. **Win and loss animations are identical in weight.** A retreat and a capture both get a quiet, neutral acknowledgement.
7. **The game never offers the "exciting" card first.** The deal order is the rank order from the gates, never a novelty or volatility order.

---

## 6. Where this slots into `build_graph_v2`

| Mechanic | Node | Needs |
|---|---|---|
| S1 Deal · S2 Supply · S3 Heat · Muster→Deal order | **V12** Command-Stack | owner risk policy (**V91** parked) for supply/heat constants |
| S4 card anatomy · cracked cards · S7 card lifecycle | **V13** roster rows | G47/G50 gates; G48 stages |
| S6 fog regrowth + scouting · units on the map | **V14** campaign map | view log in the journal |
| M1–M5 units · stances · status effects · retreat · AAR · P1 character sheet | **V15** dossier / holdings lifecycle / journal | a fills source (see §7) |
| S5 ambush resolution · S8 + M6 puzzles · P3 chapters | **V16** turn dial / blind runs | **V06** execution simulator (fill ladder) |
| P2 XP/levels · P4 achievements · §5 tests | new node after V15/V16 | — |

The ambush resolver (S5) and the puzzles (S8, M6) run on **the same fill ladder as the backtest engine** (V06). One implementation, used for both the game and the evidence.

---

## 7. Decisions that block this (owner)

1. **Supply cap** at ₹1.5L: 3 or 4?
2. **Heat caps per regime:** is 4% / 6% / 8% right?
3. **Fills source for your own trades.** `traderlog` holds practitioners' positions, not yours. Options: (a) SatMaps journal going forward only; (b) import the broker tradebook CSV nightly; (c) both. Without fills, M1–M5 can't know actual entry/exit, and the character sheet has to run on planned values only.
4. **Veteran start:** yes or no by default.

---

## 8. Suggested first slice: most "game" per unit of effort

1. **The Deal + Supply + Heat HUD** (S1–S3): turns the roster into choices under scarcity.
2. **Ambush orders** (S5): the late-entry fix, and it makes End Turn meaningful.
3. **Units with HP, fence and status effects** (M1, M3): the late-exit fix, and it makes positions persist.
4. **Character sheet** (P1): makes the whole thing about your leaks from the first night.
5. **Night Replay puzzles** (S8): the training loop, on data you already own.

Everything else (chapters, achievements, fog regrowth, Hold or Fold) layers on once these five exist.

**What to demote from the current prototype:** the radial right-click menu and drag-to-command stay as secondary input. The primary verbs are **Play / Hold / Discard / Ambush / Stance**, each on a single hotkey.

---

## Risks

- **Engagement risk is real.** Games are built to be sticky, and stickiness is how over-trading happens. §5 exists because of that; treat its seven rules as failing tests, not intentions.
- **Gamified progression can reward gaming the metric.** If Patience only measures entry distance, you could "improve" it by setting ambushes on names that never trigger. Pair every stat with its opposite: Patience with the missed-winner count, Selectivity with discarded-winner R.
- **`Assumption:`** supply 4, heat 4/6/8%, and the ADR thresholds in M3 are placeholders. All of them are owner policy (V91) or calibration (V11/G53). None should ship as a hard-coded default.
- **`Assumption:`** "the gated shortlist ≈ 18" is today's count on the legacy radar. The hand-size rule (`open slots + 2`) works at any count.
- **`Unverified:`** that the snapshot store carries enough per-session OHLC for puzzle walk-forward. Snapshots hold `px`; walk-forward needs bhavcopy OHLC joined by session, which exists but hasn't been wired for this.

---

## 9. Judging any game idea against the craft (added 2026-09-19)

Owner direction: the focus is the craft itself (discovery, entry, exit, trade management), not the owner's own open trades. Sections 3 and 4.1 above, which cover the positions-as-units layer and the character sheet built from fills, are **parked for later**.

Use this to judge any proposed mechanic, whoever proposes it.

### 9.1 Rubric: a mechanic must pass all eight, or it is a re-skin

| # | Test | Reject if |
|---|---|---|
| 1 | **One skill.** It trains exactly one of discovery, entry, exit, management. | it trains none; that's decoration |
| 2 | **Real truth source.** Every outcome shown comes from recorded NSE data: bhavcopy, `history/snapshots/`, the earnings store. | it needs invented outcomes |
| 3 | **Commit before reveal.** The player decides before seeing the result. | the result is visible at decision time; that's hindsight |
| 4 | **Rewards the process, not the result.** It scores rule-following, whether or not that trade made money. | it rewards activity, streaks or P&L |
| 5 | **Hits a named leak.** It states which leak it reduces (late entry, late exit, micro-size, over-trading) and the number that proves it. | no leak or no metric is named |
| 6 | **Time budget.** It declares the seconds it adds to the nightly loop. | it pushes the pro loop over 15 s |
| 7 | **Can be switched off.** Turning it off loses no analytical capability. | the analysis depends on it |
| 8 | **One engine.** It reuses the existing fill rules, stages and gates. | it needs a second implementation of an existing rule |

### 9.2 Playtest protocol: keep a mechanic only if it moves the number

1. Pick **20 frozen past sessions** from `history/snapshots/`. Split them into two sets of 10 so memory doesn't carry over.
2. **Set A:** make decisions with the mechanic **off**. **Set B:** with it **on**.
3. Measure:
   - the leak the mechanic claims to fix. For entries, median distance from pivot in ADR; for over-trading, plays per night.
   - seconds per night.
4. **Keep** the mechanic only if the leak number improves **and** time stays inside budget. Otherwise drop it or rework it.
5. Record each playtest in `MODEL_WORK_LOG.jsonl`: the mechanic, both sets' session dates, the leak metric for A and B, time for A and B, and the decision.

`Assumption:` 10 sessions per arm is enough to catch a large effect and too few for a small one. Treat the result as directional, not as proof.

---

## 10. Scenario bank: how should the tool show…?

These are concrete situations the tool has to render honestly. Each one is a design problem. For each: why it matters, what data detects it, and a suggested plain treatment. Treatments are starting points. Run each through the §9.1 rubric and the §9.2 playtest before building it.

"Data" column: **have** = the field already exists in the payload or stores; **partial** = exists but stale or incomplete; **missing** = not captured today.

### 10.1 Discovery

| # | How should the tool show… | Why it matters | Detect with | Data | Suggested treatment |
|---|---|---|---|---|---|
| D1 | …that a "leading theme" is really one or two names carrying the median? | a narrow theme looks broad; you buy the laggards | theme `concentration`, member returns | have | Theme header shows `led by 2 of 18`; the other members render faded |
| D2 | …a top-decile RS stock sitting in a bottom-quartile industry? | could be a true leader, could be an outlier about to revert | `divergent`, industry rank | have | Neutral tag `leader in weak group`, with the industry's rank beside it; no colour judgement |
| D3 | …a base whose history is too short for a 200DMA verdict? | a "young" stock silently skipping the trend gate | `above200 = null`, `hist` | have | Separate `young: 165/200 sessions` badge; never merged into pass or fail |
| D4 | …that a candidate's inputs are stale or missing? | a clean-looking card built on holes | nulls, surveillance `as of` date | have | Coverage line on the card, `2 of 9 inputs missing: delivery, surveillance (stale 09-05)` |
| D5 | …that two candidates are effectively the same bet? | two positions, one risk | same sub-industry + return correlation | partial (correlation not computed) | Pair marker `moves with X`; the second card shows `adds to existing theme exposure` |
| D6 | …a name that has sat on the watchlist for weeks and never triggered? | dead watchlist, attention drain | `setupAge`, stage history | have | Age counter `28 sessions, no trigger`; after N sessions, suggests retiring it with one click |
| D7 | …that a theme just turned weak while its names still look fine individually? | the group usually drags them down later | theme state change across snapshots | have | Every card in that theme carries `theme weakened since <date>` |
| D8 | …why a stock you expected isn't in the shortlist? | trust: the user thinks the scan missed it | gate rejection reasons | have (counts only; per-symbol reason not surfaced) | Searching a symbol shows `filtered: base 3.2 ADR > 2.5 limit` instead of nothing |
| D9 | …a setup that only qualifies because of one outlier day? | fragile signal | contribution of the latest bar to the metrics | missing | `signal depends on today` flag when removing the last bar drops it out of the screen |

### 10.2 Entry

| # | How should the tool show… | Why it matters | Detect with | Data | Suggested treatment |
|---|---|---|---|---|---|
| E1 | …**that a trigger ran away?** | the late-entry leak starts here | next session open/high vs pivot, in ADR | have | Card flips to a greyed `ran away +2.1 ADR past trigger, no entry`. No buy action exists on it. It stays visible for 3 sessions so missing it is a normal, visible outcome |
| E2 | …a trigger that hit on weak volume? | low-conviction breakouts fail more often (needs calibration) | trigger-day `rvol20`, `deliveryConf`, `closeVsVwap` | have | Trigger marker carries `volume 0.8×, delivery weak`; same icon, dimmer weight |
| E3 | …a gap that opened straight past the pivot? | an EOD tool can't pretend you got the pivot price | open vs pivot in ADR | have | `opened 1.4 ADR above trigger: realistic fill = open, not pivot`; the plan recalculates R at the open price |
| E4 | …a stock locked at the upper circuit on trigger day? | no fill was possible, which is different from "didn't trigger" | high = low, circuit band | partial (band inferred, not looked up) | Distinct state `locked: no fill possible`, never merged with `not triggered` |
| E5 | …results due inside the expected holding window? | event risk you didn't choose | earnings store `filed_session` | have (past); forward dates missing | `results expected in ~N sessions` on the card when known; `results date unknown` when not |
| E6 | …that full-risk size exceeds what liquidity allows? | untradeable size gets printed as tradeable | position vs ADTV | have | Size line `capped by liquidity: 38 sh (1% of ADTV), not 120` |
| E7 | …a stock already above its pivot that never gave a clean trigger? | buying mid-air with no defined risk | close > pivot with no trigger event | have | `already through pivot, no clean entry: wait for a new base or pullback` |
| E8 | …a trigger that fires on the day the regime flips to BEAR? | context conflict the user should weigh | regime change + trigger on the same session | have | Card shows both facts side by side, `triggered · regime turned BEAR today`, with no verdict |
| E9 | …a near-miss where the high came within a whisker of the trigger? | re-arm or drop? | high vs pivot | have | `missed by 0.3%: re-arm?` with the base still valid, or `base broken` if the low undercut it |
| E10 | …an SME name whose minimum lot is bigger than the risk budget? | the size shown is impossible | lot size | missing (no lot size in payload) | `1 lot = ₹1.2L, exceeds risk budget: not tradeable at this size` |

### 10.3 Exit

| # | How should the tool show… | Why it matters | Detect with | Data | Suggested treatment |
|---|---|---|---|---|---|
| X1 | …a stop breached intraday while the close recovered? | EOD data can't know whether the stop order filled | low ≤ stop < close | have | Honest ambiguity: `low breached stop; with daily data, fill unknown`. Never assumes the favourable case |
| X2 | …a gap below the stop? | real loss > planned 1R | open < stop | have | `gapped through stop: exit at open, −1.6R, not −1R`; the extra loss is shown as a separate segment |
| X3 | …target reached while the trend is still intact? | selling everything cuts winners short; holding everything gives back gains | plan target hit + trend state | have | `target 1 reached: plan says trim ⅓, trail rest`, taken from the plan chosen at entry |
| X4 | …a trade that has gone nowhere for many sessions? | dead money, attention cost | sessions held, R progress | have | Counter `12 sessions, +0.2R`; `time-stop rule reached` if the plan has one |
| X5 | …a trailing reference now far below price after a sharp run? | a trail at the 10EMA could give back a lot | distance from price to trail, in R | have | `trail is 2.3R below price: potential giveback 2.3R`, shown before the giveback happens |
| X6 | …an exit that was forced by a circuit lock (couldn't sell)? | the plan and reality diverged through no choice of the user's | lower-circuit lock days | partial | `locked down: exit blocked N sessions`, recorded as a market event, not a user error |

### 10.4 Trade management

| # | How should the tool show… | Why it matters | Detect with | Data | Suggested treatment |
|---|---|---|---|---|---|
| M1 | …a stock moving into T2T or ASM mid-trade? | the rules just changed (no intraday exit, higher margin) | series change, surveillance stage by date | partial (surveillance stale) | Event marker on the chart `moved to T2T on <date>` plus a plain note of what changed |
| M2 | …the theme selling off while the stock holds? | early warning, or genuine relative strength | stock vs theme return divergence | have | Side-by-side mini line, stock vs its theme since entry; no alarm colour |
| M3 | …a split or bonus during the trade? | pivot, stop and target are all wrong unless adjusted | `PREV_CLOSE ≠ prior CLOSE` | have (detectable; not yet applied to levels) | Levels restated with `adjusted for 1:2 bonus on <date>`; the original shown struck through |
| M4 | …an undercut of the pivot that recovered the same day? | panic exit vs rule-based hold | low < pivot, close > pivot | have | `undercut and recovered: stop not hit`, shown calmly on the chart |
| M5 | …an F&O stock in expiry week? | pinning distorts price for a few sessions | `fno` flag + expiry calendar | partial (calendar not wired) | `expiry week` band shaded on the chart |
| M6 | …results day arriving while in a trade? | hold, reduce or exit is a decision to make before the day | earnings store | have (past); forward partial | `results in 2 sessions: decide before`, with the plan's rule if one exists |

### 10.5 The whole night

| # | How should the tool show… | Why it matters | Detect with | Data | Suggested treatment |
|---|---|---|---|---|---|
| N1 | …a night where nothing qualifies? | forcing trades on empty nights is over-trading | shortlist count = 0 | have | Designed state `no qualifying setups tonight: this is a result, not an error`, plus the closest near-misses and why they failed |
| N2 | …that tonight's build itself is degraded? | every number could be wrong | build warnings: failed import, stale inputs, missing session | partial (warnings go to stderr only) | Full-width banner `build degraded: volatility metrics unavailable (unidesk import failed)`; affected fields show `—` |
| N3 | …that the market data is from the wrong or a duplicate session? | the phantom-session trap already hit this repo once | content `DATE1` vs expected session | have | Header shows the content date; a mismatch blocks the night with a clear message |
| N4 | …how tonight differs from yesterday? | fresh eyes miss changes; tired eyes miss them too | snapshot diff | have | `since yesterday: 3 new setups, 2 triggered, 1 ran away, theme X weakened` as the first line of the night |

### 10.6 Principles shared by every treatment

- **Honest states beat convenient ones.** `fill unknown`, `locked`, `young`, `stale` are real states and need their own look. Never fold them into pass or fail.
- **Show the fact, not a verdict,** when the evidence conflicts (E8, M2). The user weighs it.
- **Missing outcomes are outcomes.** Ran away (E1), no qualifying setups (N1) and exit blocked (X6) are normal results with their own display.
- **Anything an EOD tool can't know is labelled as unknowable,** never guessed in the user's favour (X1, E3).

`Assumption:` field names in the "Detect with" column reflect the 2026-09-18 payload. Verify each against the current schema (`ui/payload_schema.json`) before building.

---

## 11. External references reviewed (2026-09-19)

Three repositories were proposed. Each was read at README level only; the individual skill files were not opened. Verdicts are about fit for **SatMaps**: an offline, single-file HTML tool whose "game" is the trading craft.

| Repo | Verdict | Licence | Why |
|---|---|---|---|
| [Stanestane/game-design-skills-bundle](https://github.com/Stanestane/game-design-skills-bundle) | **Yes. Use as audit lenses.** | PolyForm **Noncommercial** 1.0.0 | 75+ design-audit skills; about a dozen map directly onto SatMaps' problems (below) |
| [zenstory-ai/novel-to-game](https://github.com/zenstory-ai/novel-to-game) | **Mostly no. Borrow one QA idea.** | MIT | Built to adapt novels into games; SatMaps has no narrative substrate. Its playthrough QA pattern transfers |
| [guiguiyan930-source/game-ui-design-workflow](https://github.com/guiguiyan930-source/game-ui-design-workflow) | **Mostly no. Borrow the contract and manifest pattern.** | MIT | An art-asset pipeline for game engines (sprite sheets, 9-slice, atlases). SatMaps is SVG/HTML with an engraved-type look |

### 11.1 game-design-skills-bundle: which lenses to run, on what

These are **audits to run against SatMaps**, not features to build. Each one answers a question this design already has open.

| Skill | Run it on | The question it answers here |
|---|---|---|
| `game-design-perceived-randomness-audit` + `game-design-attribution-audit` + `game-design-fairness-frustration-audit` | entry/exit feedback (§10.2, §10.3) | **The most important fit.** Markets are noisy: a correct-process trade can lose, and a sloppy one can win. Does the feedback attribute the outcome to process or to variance correctly? Target language: `process ✓ · outcome −1R · within normal variance`. This backs rubric test 4 (§9.1) |
| `game-design-failure-loop-audit` | ran away (E1), gap through stop (X2), empty night (N1) | What happens emotionally and procedurally after a miss or a loss? A good recovery loop prevents revenge trading |
| `game-design-friction-journey-audit` | every deliberate friction: commit-before-reveal, resolving every card, hard caps | Separates meaningful friction (it teaches) from harmful friction (it only slows). Gives rubric test 6 (time budget) a method |
| `game-design-thinking-fast-and-slow-audit` | the nightly loop | The nightly decision should be slow and deliberate. Flags any screen that invites fast, reactive clicking |
| `game-design-flow-audit` | historical replay difficulty (§9.2 playtests) | Challenge-to-skill ramp, so replays neither bore nor overwhelm |
| `game-design-one-thing-to-remove` | the visual clutter findings (2,873 badges; ~25 header controls) | Subtractive pass: which element, if removed, makes the screen better? |
| `game-design-peak-end-audit` | the Dispatch / end of night | The ending is what's remembered. It should be the summary of *decisions made*, never P&L |
| `game-design-zeigarnik-effect-audit` | the whole tool, **as a guardrail** | Unfinished business pulls people back compulsively. Use it to *find and remove* open loops that would feed over-trading (§5 anti-casino rule 2) |
| `design-red-team-audit` | the RTS redesign as a whole | Pre-mortem: how does this redesign fail in six months? |
| `game-design-core-loop-extractor` · `game-design-design-pillars-extractor` | SPEC_RTS_GAME | Makes the loop and pillars explicit and testable |
| `game-design-one-page-design-doc` | the RTS spec | Forces the whole design onto one page, which is a good check for bloat |
| `game-design-feature-prioritization` | the §10 scenario bank | Impact-cost-fit-timing ranking of the 35 scenarios |

**Do not use** (they conflict with §5 anti-casino rules): `game-design-leaderboard-audit`, `game-design-leaderboard-builder`, `game-design-premium-pass-audit`, and re-engagement framing aimed at bringing a lapsed player back. Not trading on a given night is a valid outcome in this tool, not churn.

**Caveats:**
- **Licence:** PolyForm Noncommercial. Fine for a personal tool. If SatMaps is ever sold or offered commercially, these skills need a commercial licence from the author.
- **Format:** written for OpenClaw/ClawHub agent workflows, not Claude Code. `Unverified:` whether they load as Claude Code skills unchanged; expect some adaptation.
- **Before installing any of them:** skill files are instructions an agent will follow. Read each one before adding it to `~/.claude/skills/`, the same as any third-party code.

### 11.2 novel-to-game: borrow the playthrough check

Its QA stage runs a full automated playthrough and records six checks: launch, render, input, core loop, outcome, restart. SatMaps' prototype harness (`tools/verify_rts_game.cjs`, 83 checks) tests screens and interactions one at a time, but has **no end-to-end "complete one night" check**.

**Borrow:** add one scripted night to the harness. Open the tool → review tonight's candidates → resolve every candidate → see the outcomes on the next session → confirm the journal recorded every decision with its reason → restart cleanly. Fail if any step can't be completed by keyboard alone.

Its decision discipline (compare alternatives, record rejected options with explicit vetoes, stop for the owner at decision points) is already practised here through the build graph and owner gates. Nothing new to take.

### 11.3 game-ui-design-workflow: borrow the contract and manifest pattern

The sprite-sheet, 9-slice, atlas and engine-export stages don't apply: SatMaps draws in SVG and HTML, and stays offline in one file. Two patterns do transfer:

- **Visual contract across screens.** Their `contracts/` hold one screen's look consistent with the next. SatMaps' `rts_tokens.css` already does this for colour and type. Extend it to component states: every honest state from §10.6 (`fill unknown`, `locked`, `young`, `stale`, `ran away`) gets one defined look, used identically on every screen.
- **Asset manifest with semantic names.** Directly useful for the open emoji → SVG icon work (G23 in the old graph): one `icons.manifest.json` listing each icon's name, meaning, `aria-label` or decorative flag, and where it's used. That also resolves the G23 concern that badges carrying real text (`1.8×`) must not be hidden from screen readers.

`Unverified:` all three were read via their README pages. Skill contents, script behaviour and current maintenance were not checked beyond the listed stars and licences.

---

## 12. Wall Street Raider: what to borrow (2026-09-20)

**What it is:** a deep US corporate-finance simulation, first released for DOS in 1986 by Michael Jenkins (a tax attorney and CPA). It was remastered for Steam in 2026 by Ben Ward, with Jenkins involved, and is in Early Access at ₹899. It simulates about 1,600 companies in 71 industry groups. The player is a **raider**: takeovers, M&A, junk bonds, lawsuits, derivatives, and even spreading rumours. Reviews are 93% positive, praising depth and realism; the main complaints are UI and bugs.

**The core mismatch:** WSR's fantasy is *moving the market*. SatMaps' user is a **price-taker swing trader** whose craft is reading the market and acting with discipline. Most of WSR's systems are the wrong fantasy. A handful of its ideas transfer directly.

### 12.1 Borrow

| # | WSR idea | SatMaps version | Craft stage | Data |
|---|---|---|---|---|
| W1 | **"Who Owns What"** ownership screen and shareholder graph | A **"who holds it"** panel in the dossier: promoter / FII / DII / public %, **quarter-on-quarter change**, and **promoter pledge %**. Rising FII + DII over two quarters counts as institutional-sponsorship evidence; a rising pledge is a risk flag | discovery, risk | **missing.** NSE quarterly shareholding-pattern filings, the same corporate-filings archive the earnings store already reads |
| W2 | Corporate ownership graph between companies | A **business-group overlay** on the map (Tata, Adani, Bajaj, Murugappa…). When one group name has an event, its siblings get a `group event` marker. Indian group contagion is real and invisible in a sector-only map | discovery, management | **missing.** Needs a symbol → promoter-group mapping |
| W3 | **Karma counter:** consequences are *modelled, not narrated* | Don't *tell* the user that chasing is bad. In historical replays, log every rule break (chased entry, stop moved down, trade over the supply cap) next to **its measured R consequence**. The lesson comes from their own numbers | entry, exit | **have** (snapshot store + fill ladder, V06) |
| W4 | Players asked for a **"Rags to Riches" small-bankroll mode** | **Account-size lens:** view the same night at ₹1.5L, ₹15L and ₹1.5Cr. Watch which setups stay tradeable under the 1%-of-ADTV and SME-lot rules. This teaches an NSE nuance most tools hide: *the tradeable universe depends on your size* | discovery, sizing | **have** (ADTV); SME lots **missing** |
| W5 | **"Real tax implications"** modelled (US IRS) | Show outcomes in **R after costs and tax**: STT, exchange and SEBI fees, stamp duty, GST, flat DP charges, and short-term capital-gains tax on swing trades. After-tax R is what the account actually keeps | exit | rates **must come from a dated `costs.yaml`**, verified against a real contract note and current tax rules. Do not hard-code them from memory |
| W6 | Remaster lesson: **a bridge, not a rewrite.** Earlier full rewrites destabilised the engine; the successful remaster kept the 40-year-old engine and put a new front end over a stable interface | **Directly applicable to the RTS redesign.** Keep the proven builder, detectors and snapshot store; the game layer consumes them through the payload schema contract (U6 / V00D). **No second engine for the game** | architecture | **have** (`assert_payload_schema`, `ui/payload_schema.json`) |
| W7 | Remaster UX: **hotkeys for every button and tab**, **contextual tooltips**, a **searchable help system** built from the 271-page manual, and a **guided tutorial** | A searchable in-app help built from the existing methodology knowledge digests; a tooltip on every term, with a one-line gloss, *nested* where one term uses another (players explicitly asked for nested tooltips); a guided walkthrough of **one real night** as onboarding (spec C4) | onboarding | knowledge digests **have** (`Likely:` under `manas_os/design/knowledge/`) |
| W8 | Praised: reports that **update with the current state** so players "can feel the sim breathing" | Every panel reflects the **current turn and window**, with no stale panel beside a live one. This is the W15-A state-consistency bug, reframed as the thing that makes a sim feel alive | all | **have** (fix is W15-A labelling and scoping) |

### 12.2 Heed the complaints: they're warnings for SatMaps too

| WSR player complaint | SatMaps equivalent | Status |
|---|---|---|
| *"Every button placement was an afterthought"* | ~240px header, two rows of controls, a test-harness `FIXTURE` dropdown in the product UI | open (§11 review of `views/`) |
| **Autopilot** made costly decisions without warning | Rules that *propose* must never *act*. SatMaps already states "the rule proposes; your decision stands, never overwritten". **Keep this as a hard acceptance test** | done. Protect it |
| Steep learning curve without a finance background | Formula text and disclaimers on primary cards | open (§11 review of `views/`) |
| Hidden state (litigation, cash transfers were hard to find) | Why a stock you expected is missing (scenario D8) | open |

### 12.3 Do not borrow

- **Market-influencing mechanics** (spreading rumours, pumping). In India, manipulation is prohibited under SEBI's fraud and unfair-trade-practices rules. It's also the wrong fantasy: this user is a price-taker.
- **Takeovers, M&A, corporate control, leverage and derivatives depth.** Out of scope for a cash-segment swing tool. Leverage conflicts with the parked owner risk policy (V91).
- **An open-ended sandbox with no purpose per session.** Each SatMaps night has a job: resolve tonight's candidates.
- **Spreadsheet-first presentation.** WSR succeeds *despite* it, and its players complain about it. SatMaps is already fighting text overload.

Sources: [Steam store page](https://store.steampowered.com/app/3525620/Wall_Street_Raider/) · [official site](https://www.wallstreetraider.com/) · [Outsider Gaming on the remaster](https://outsidergaming.com/wall-street-raiders-second-act-how-a-cult-finance-sim-is-getting-a-new-life-on-steam/) · [Steam top-rated reviews](https://steamcommunity.com/app/3525620/reviews/?browsefilter=toprated) · [Wikipedia](https://en.wikipedia.org/wiki/Wall_Street_Raider).

`Unverified:` WSR's detailed mechanics (turn pacing, news generation, exact karma rules) are not documented on any page read here. The table uses only what these sources state. Nothing was played.
