# V00B — Freeze: five game-screen routes, disclosure tiers and state model

> **REOPENED 2026-09-19.** The game-mechanics adaptation
> (`design/apply_game_mechanics_graph.py`, DESIGN_GAME_MECHANICS_2026-09-19.md §0/§1) returned
> V00B to TODO and added acceptance clause 5: the frozen state model must carry the two-phase
> turn (Muster before Deal, Deal gated on the Muster being acknowledged) and the card lifecycle
> (hand, reserve pile, resolved, crumbled) as first-class state. Everything below is still the
> authority for routes, tiers, density, focus and the pointer grammar; it is **not** authority
> for the turn model, which the mechanics document now governs. This freeze must be reconciled
> with that clause before V00B re-closes — not silently diverged from.

Attribution-ID: attr-satmaps-v00b-freeze-20260919-068
Node: V00B · "Freeze five game-screen routes, disclosure tiers and state model" (deps: V00A)
Status of this document: **frozen contract.** The prototype (`design/prototype/rts_game.html`)
implements it, and `tools/verify_rts_game.cjs` asserts it. Where this document and any other
SatMaps document disagree, this document is authoritative for route shape, disclosure tiers,
density semantics, focus behaviour and candidate families.

Authority it reconciles (read in this order):

1. `design/build_graph_v2.json` → node V00B acceptance (the four clauses this freezes against).
2. `design/SPEC_RTS_GAME_2026-09-19.md` §3 (five screens), §4 (interaction language), §9 (bias controls).
3. `design/VISION_V2_2026-09-19.md` §2 (one funnel, two densities), §3 (screen inventory), §4 (progressive disclosure as law).
4. `design/FEATURE_MATRIX_2026-09-19.md` Part D1 (tier definitions), Part E3 (Edge Stack), Part E4 (pillar-4 split).
5. `design/EXTERNAL_AUDIT_VNEXT_2026-09-19.md` should-fix items 1 and 2 (consistency and both selection routes).
6. `design/VISUAL_AND_BIAS_DIRECTION_2026-09-19.md` (art direction, bias controls, prototype acceptance).
7. `design/HANDOFF_RTS_GAME_LAYER_2026-09-19.md` §3 (what already existed), §4 (paid-for traps), §5 (standing constraints).
8. `design/REPORT_RTS_PROTOTYPE_20260919.md` (what actually shipped and its honest limitations).

---

## 1. The five routes

There are exactly five routes. Each is a top-level `<section class="screen" data-screen="…">`
that is the sole visible child of `#stage`; the others carry the `hidden` attribute. A route is
never a lens, a tab inside another route, or a modal.

| # | Route name | `data-screen` | root container | frozen stable containers |
|---|---|---|---|---|
| 1 | Campaign map | `map` | `#screen-map` | `#atlas`, `#crumbs`, `#trail`, `#inspector-body`, `#dock-grid`, `#cand-table` + `#cand-body`, `#map-note` |
| 2 | Command / Stack | `stack` | `#screen-stack` | `#ladder`, `#ladder-note`, `#roster`, `#roster-rule`, `#commandbar`, `#cmd-who`, `#cmd-log` |
| 3 | Unit-card Dossier | `dossier` | `#screen-dossier` | `#dossier-card`, `#dossier-evidence` |
| 4 | Quadrant | `quadrant` | `#screen-quadrant` | `#quad-table`, `#quad-union` |
| 5 | Dispatch | `dispatch` | `#screen-dispatch` | `#letter`, `#dispatch-tiers`, `#passed-block`, `#rejected-block` |

The disclosure slots of every route are the `.tier` elements inside it; the density switch is
`#density-toggle` and its standing note is `#density-note` (see §3.3).

Navigation lives in `#screen-nav` (`role="tablist"`, one `role="tab"` button per route carrying
`data-screen`). The route order in the tablist, in the numeric hotkeys (`1`–`5`) and in the hash
grammar is the order in the table above with Command/Stack first: `stack`, `map`, `dossier`,
`quadrant`, `dispatch`.

### 1.1 Quadrant is a full fifth screen — not a Board lens

**Frozen: Quadrant ships as a full fifth screen**, reachable from the route tabs, as its own
hash route (`#quadrant`), with its own disclosure slots and its own state handling.

This **supersedes** `VISUAL_AND_BIAS_DIRECTION_2026-09-19.md`, line "Quadrant begins as a Board
lens; Dossier remains an inspector." That sentence is a proposal about where the Quadrant view
should initially live; the V00B acceptance text and `SPEC_RTS_GAME_2026-09-19.md` §3.4 require a
fifth screen, and `VISION_V2_2026-09-19.md` §3 item 5 lists Quadrant as one of the five screens.
The Board-lens proposal is **superseded** and must not be re-proposed without a new node.

### 1.2 Campaign map is not "Board"

The route named *Campaign map* in `SPEC_RTS_GAME_2026-09-19.md` §3.1 and in the V00B acceptance
text is the screen that `VISION_V2_2026-09-19.md` §3 calls *Board*. This freeze uses the
acceptance text's name, **Campaign map**, for a single route. There is no separate Board route.

---

## 2. The disclosure contract: T0 / T1 / T2

Every route exposes its evidence through exactly three tiers. A tier is a slot, not a screen:
the three slots for one subject are always mounted in the same route, and the route's subject is
the unit (a stock) or, on the Campaign map, the territory.

A tier slot is an element with `class="tier"` and `data-tier="t0" | "t1" | "t2"`. Every rendered
value inside a slot carries `data-fact="<key>"`. The tier of a fact is a property of the fact,
not of the screen: the same `data-fact` key never appears at a lower tier in one route than in
another.

### 2.1 The three tiers

| Tier | Name | Contains | Never contains |
|---|---|---|---|
| **T0** | glance | · **pillar status**: the six pillar pips for this subject, each with a non-colour `data-lit` state and a text equivalent<br>· **Edge-Stack count**: how many of the six pillars are lit, as `k of 6`<br>· **the one action**: exactly one verb — `WATCH` / `ACT` / `SKIP` / `NO-TRADE` / `INELIGIBLE` | any raw indicator. Not one. |
| **T1** | expand | · **composite bars**: COIL / ACCUM / THRUST on a 0–100 scale, each labelled `FIXTURE`<br>· **trade-plan verdict**: the conditional-plan sentence for this subject<br>· candidate-family membership | nothing that is already T0, and no raw source field |
| **T2** | inspect | every raw field the payload actually carries for this subject: `px`, `c1`, `rs20_pp`, `rs63_pp`, `rs20_pctile`, `rs63_pctile`, `rvol20`, `adtv_cr`, `adr20`, `atrp20`, `accel5`, `base_hi`, `base_lo`, `base_depth_pct`, `dist_pivot_pct`, `dist_hi`, `hist_sessions`, `stop_pct`, `setups`, `evidence`, and the per-field `provenance` tag | — |

**The rule, stated once and applied everywhere:** *a granular field never shows at T0.* A
granular field is any numeric indicator with a defined key in the T2 list above. The Campaign
map's settlement node, the roster row, the scout card and the Quadrant cell must not display one.

**Labels are not granular fields.** Three T2 entries are not numbers and are not covered by the
rule: `evidence` (a quality label — `full` / `partial` / `thin` / `fogged`), `setups` (detector
tag names) and `provenance` (a tag per value group). `VISION_V2_2026-09-19.md` §4 and
`SPEC_RTS_GAME_2026-09-19.md` §5 make evidence quality a first-class visual channel, so the
evidence chip is allowed at T0 — it is the "richness follows evidence quality" affordance, not
an indicator. Their *values* are still itemised at T2.

**One deviation in a rendered label, stated because it is a label and not a value:** `stop_pct`
is emitted at T2 under the descriptive label `px to base low %`, not `stop %`. It is base
geometry — `(price − stored base low) / price` — and the word "stop" would read as a risk-policy
quantity, which pillar 6 forbids (§8 item 2). The dossier continues to render `stop` as the
stored base low, unchanged.

**The 2-second test** (`VISION_V2_2026-09-19.md` §4, `FEATURE_MATRIX` Part D1): if a number
cannot change what the reader does within two seconds, it is T2. Applied to this freeze: the
edge count changes the decision (it is the Edge Stack); `rvol20` does not change the decision for
a beginner (it is one input to a composite), so it is T2.

### 2.2 T0 is the Edge Stack

The Edge-Stack count at T0 is `FEATURE_MATRIX` Part E3's counter: the number of the six pillars
that are lit for this subject tonight, read from the payload's per-unit `pillars` array. It is
never re-derived in JS from other fields; `pillars` is emitted by `tools/build_rts_data.py`.

**Disclosed ceiling:** pillar 6 (Risk) has no approved policy, so its `lit` state is `false` and
its `provenance` is `unavailable` for every subject. The reachable maximum tonight is therefore
`5 of 6`, and every surface that shows an edge count also shows why the ceiling is not 6. Part
E3's `A+ = 5–6 stacked`, `B = 4`, `below 4 not shown at T0` grading is **not** implemented here:
grading a setup is a policy statement, and no calibration exists. What ships is the count, not a
grade.

### 2.3 T1 carries no source values
The composite bars at T1 are declared proxies (`proxy_formulas` in the payload), not calibrated
measurements, and every bar is labelled `FIXTURE` at the point of display. The trade-plan verdict
at T1 is the same sentence that the route's own verdict function produces; it is prose over
payload fields, not a new computation.

### 2.4 T2 is the audit tier

T2 exists so that a reader can check a composite against its inputs. It is the only tier that may
show a raw number. T2 slots are collapsed by default in both densities so that the glance stays a
glance; nothing at T2 is required to make a decision, and nothing at T0 depends on T2 being opened.

### 2.5 Two T0 subjects, not one

A T0 slot's key set depends on what its subject is, and only on that. Both sets are frozen, both
hold exactly three keys, and both carry the one action:

| Subject | T0 keys | Where |
|---|---|---|
| a **unit** (a stock) | `pillar-status`, `edge-count`, `action` | Stack roster rows, Campaign map scout card and inspector, Dossier card, Dispatch |
| a **Quadrant cell** | `cell-status`, `quad-count`, `action` | each of the four `#quad-table` cells |

A Quadrant cell is a region of a 2×2, not a stock: it has no six pillars and no Edge-Stack count
of its own, so giving it `pillar-status` and `edge-count` would be a false label. Its status is
its quadrant name, its count is how many candidates fall in it tonight, and its action is the
cell's one verb (`act` / `watch` / `avoid` / `ignore`). Both sets are asserted by
`tier.t0_carries_only_the_frozen_glance_keys`.

---

## 3. Beginner and pro density

Mode is not a second product. **The same five routes, the same evidence behind every `data-fact`
key, the same verdicts, and the same command set exist in both densities.** Density selects how
that evidence is presented, and nothing else.

### 3.1 What density may change

| | `data-density="beginner"` | `data-density="pro"` |
|---|---|---|
| T0 form | the one action is rendered as its plain-English sentence | the one action is rendered as its terse label; the sentence is the same string, available at T1 |
| default-open tier | T0 only (T1 and T2 collapsed) | T0 and **T1 expanded** (T2 collapsed) |
| Campaign map settlements | node radius floor `--node-min-r: 5` | node radius floor `--node-min-r: 3.5` |
| type and leading ramp | roomier row rhythm | denser row rhythm |

### 3.2 What density may never change

- **Evidence.** The set of `data-fact` keys reachable in a route is identical in both densities.
  Nothing is added, removed, hidden beyond the default-collapsed state, or re-labelled.
- **Policy.** The roster rule, the verdict function, the eligibility rule, and every `NO_POLICY`
  withholding are computed identically. Sizing is withheld in both densities. Pillar 6 renders
  `UNAVAILABLE` in both densities.
- **Route semantics.** Five routes, the same tab order, the same hotkeys, the same direct-link
  grammar, the same pointer grammar. A pro click and a beginner click do the same thing.
- **Counts.** The roster, the candidate list and the territory counts are the same numbers.

**Pro density must not silently change evidence or policy** (`EXTERNAL_AUDIT_VNEXT_2026-09-19.md`
should-fix 1). If a future change wants pro density to expose a different verdict, that is a
policy change and needs its own node and an owner decision — not a density flag.

### 3.3 Settings stay outside primary decisions

The density switch, the fixture switch, the motion switch and the help toggle live in the command
bar's control cluster (`#density-toggle`, `#fixture-select`, `#motion-toggle`, `#help-toggle`),
physically separated from `#commandbar`, from the route tabs and from the turn dial. No setting is
required to reach a decision, and no decision surface reads a setting to decide what to show. This
is `VISION_V2_2026-09-19.md` §7's "settings-as-second-product" cut, made structural: settings are
chrome, not a route.

Switch state is read through `data-density` on `<html>` and `<body>`, which the presentation layer
consumes. The switch itself is `#density-toggle` with `aria-pressed` reflecting `beginner`.

---

## 4. Per-route behaviour

Common to every route (and so not repeated per route): the route tabs in `#screen-nav` come
first in the tab order, then the command bar's control cluster (`#density-toggle`, the fixture
select, `#motion-toggle`, `#help-toggle`), and only then the route's own contents in the order
given below.

- **Drawer vs page.** The Unit-card Dossier is a **route** (a page-level screen), not a drawer
  over another route, because the acceptance text enumerates it as one of the five routes and
  because a drawer over the Campaign map would steal the map's pointer grammar. `SPEC_RTS_GAME_2026-09-19.md`
  §3.3 calls it "drawer"; this freeze resolves that to *route with drawer-shaped internal layout*
  — the unit card is the left column of the route, and it is reached by the same double-click that
  the interaction grammar defines. The only true overlays in the artefact are `#scout` (a
  non-focusable tooltip, `role="tooltip"`) and `#radial` (a `role="menu"` popover). Both are
  closed by `Escape`, by a command, and by a click outside them.
- **Focus entry.** Entering a route moves focus to that route's focus anchor: the first element
  in the route carrying `data-focus-anchor`. Never to the document body, never to nowhere.
- **Focus return.** Each route remembers the element that was focused when the reader left it.
  Returning to the route restores focus to that element. If a route has no remembered element
  (first visit), the focus anchor is used. Closing `#radial` restores focus to the element that
  invoked it — the node, roster row or list row on which the context menu was opened.
- **Direct link.** The address hash is the route state. `#<route>` names the route;
  `?unit=`, `?turn=`, `?density=`, `?fixture=`, `?lens=` are its parameters. Loading the file with
  a hash boots into that state; reloading the page with the hash reproduces it. An unresolvable
  parameter renders the documented empty state for that route and never falls back to another
  subject's value.
- **States.** Each route must render these five states distinguishably: `empty`, `loading`,
  `error`, `unavailable`, `no-trade`. The prototype has no asynchronous load, so `loading` is
  represented by the pre-ready state (`body[data-ready]` absent) and is asserted as such rather
  than simulated with a spinner. `unavailable` is a per-fact state, not a per-route one: a single
  fact can be unavailable while its route renders normally.

### 4.1 Campaign map

- **Focus order.** `.lens-switch` buttons → `#crumbs` (the root crumb, then the leaf when
  drilled) → the atlas's focusable territory groups and settlement nodes in DOM order →
  `#inspector-body` (its T0 header, then the T1 disclosure, then the T2 disclosure) → the
  candidate table's sort buttons → the candidate rows. `#trail` steps are labels, not controls,
  and are not in the tab order.
- **Drawer vs page.** Page. Hovering a node opens `#scout`, which is a tooltip and is never
  focusable.
- **Focus return.** From a node: the same node (keyboard focus is not lost when the scout closes).
  From an inspector drill button (`[data-drill]`): the same button after `drillTo` renders the
  sub-industry level. From the map to another route and back: the last focused element in the map.
- **Direct link.** `#map?unit=<symbol>&turn=<n>&lens=<iso|plate>`. An unknown `unit` clears the
  pin and renders the inspector's empty state; an out-of-range `turn` clamps to the session range.
- **States.** *empty*: no unit pinned — the inspector says so and names how to pin one, and the
  compare dock shows its empty slots. *loading*: pre-`data-ready`. *error*: `#banner[data-kind=hazard]`
  plus `#src-chip[data-state=error]`, values are the last good read and labelled so. *unavailable*:
  a territory or unit whose field is null renders `—` with `data-reason`, and an unscouted territory
  renders as fog. *no-trade*: every node still draws (the map is geography, not a list), the
  candidate list stays, and the route states that nothing cleared readiness.

### 4.2 Command / Stack

- **Focus order.** `#ladder` pillar rows in pillar order 1→6 → `#roster` rows in rendered
  order, and inside a row its T0 anchor, then its T1 and T2 disclosures → `#commandbar`:
  `#cmd-who` is not focusable, then the WATCH / ACT / SKIP buttons in that order.
- **Drawer vs page.** Page; it is the home route and the default when no hash names another.
- **Focus return.** Recording a command leaves focus on the command button that was pressed.
  Returning to the route restores the last focused element. Opening the radial menu from a roster
  row and closing it returns to that row.
- **Direct link.** `#stack?turn=<n>&unit=<symbol>`.
- **States.** *empty*: no roster — an intentional `#roster` empty block that says the night is a
  no-trade night or that nothing cleared readiness, never a blank box. *loading*: pre-`data-ready`.
  *error*: the hazard banner; the ladder still renders with its per-pillar provenance. *unavailable*:
  pillar 6 renders its value as `policy not supplied` with `provenance="unavailable"`; a null
  sub-value renders `—` with a reason. *no-trade*: the empty roster plus the no-trade banner; the
  command buttons are disabled with a title that says why.

### 4.3 Unit-card Dossier

- **Focus order.** `#dossier-card`'s T0 anchor → the card's WATCH / ACT / SKIP buttons →
  `#dossier-evidence`: the T1 disclosure, then the T2 disclosure, then the price pane (which
  holds no controls).
- **Drawer vs page.** Page (see §4 common). Its internal layout is drawer-shaped.
- **Focus return.** Leaving the Dossier returns focus to whatever opened it — on the Campaign map
  that is the node or list row that was double-clicked; on the Stack it is the roster row.
- **Direct link.** `#dossier?unit=<symbol>`. With no pin and no `unit`, the route renders
  "no unit pinned" and offers the map.
- **States.** *empty*: no unit pinned. *loading*: pre-`data-ready`. *error*: the hazard banner; the
  price pane renders its own unavailable message rather than a blank canvas. *unavailable*: `stop`
  renders the stored base low; `target` renders `—` with the reason `no approved risk policy`;
  sizing appears nowhere. *no-trade*: the verdict line is the no-trade sentence and the action
  buttons stay available for recording a decision, because recording a skip is still a decision.

### 4.4 Quadrant

- **Focus order.** The four `.quad-cell` T0 headers in cell order (`tight-loud`, `tight-quiet`,
  `loose-loud`, `loose-quiet`); within a cell, its T1 disclosure then its T2 disclosure, then
  the next cell.
- **Drawer vs page.** Page. Cells are regions of the table, not drawers.
- **Focus return.** Leaving and returning restores the last focused cell header.
- **Direct link.** `#quadrant?unit=<symbol>` pins a unit, which highlights its cell; the route
  itself always renders all four cells.
- **States.** *empty*: a cell with no unit renders `— no unit falls here tonight`. *loading*:
  pre-`data-ready`. *error*: the hazard banner; composites are labelled `FIXTURE` regardless.
  *unavailable*: a unit whose COIL or ACCUM proxy is null is not placed in a cell, so the cell
  counts do not silently absorb it. *no-trade*: all four cells render; the route states that
  placement is a fixture proxy, not a recommendation.

### 4.5 Dispatch

- **Focus order.** `#dispatch-tiers` (the pinned unit's T0 anchor, then its T1 and T2
  disclosures) → each dispatch line's T1 disclosure in letter order, then that line's T2 →
  `#dispatch-mode` → the export button in the journal block. `#passed-block` and
  `#rejected-block` hold no controls.
- **Drawer vs page.** Page.
- **Focus return.** Leaving and returning restores the last focused element in the letter.
- **Direct link.** `#dispatch?turn=<n>`.
- **States.** *empty*: no roster — the line list renders `— no roster tonight (no-trade state)`.
  *loading*: pre-`data-ready`. *error*: the hazard banner; the letter's provenance note still
  claims no more than the payload says. *unavailable*: any clause whose field is null says
  `unknown`; the sentence is never smoothed. *no-trade*: the headline and the plan block carry the
  no-trade sentence, and the order block withholds the quantity.

---

## 5. The interaction grammar, reconciled

Two gestures in the prototype mean two different things depending on what is under the pointer.
This is the freeze of that grammar, not a change to it.

| Gesture | Target is a **unit** (a settlement node, a roster row, a candidate-list row, an inspector member) | Target is a **territory** (an industry region on the atlas, a breadcrumb) |
|---|---|---|
| hover | scout: the tooltip opens after the deliberate delay (`--hover-delay`) | territory focus preview: border, members shimmer, inspector cohort block |
| single click | **pin** the unit. Pinning changes what the inspector, the command bar and the Dossier show. It records no decision. | **select** the territory. Members highlight across map, list and inspector; the rest recede without disappearing; the filter trail updates. |
| double click | **open the Dossier** route for that unit | **drill** into the sub-industry level, when the territory has more than one sub-industry; otherwise announce that there is no breakdown |
| right click | **radial menu** (Watch / Act / Skip / Compare / Journal) | — (no radial for a territory) |
| drag | onto `#roster` = watch; onto another unit = compare | — (territories are not drag sources) |

**Why this is a reconciliation and not a supersession.** `SPEC_RTS_GAME_2026-09-19.md` §4 says
"Click = committing. Click pins the unit card. Double-click opens full Dossier"; the
`VISUAL_AND_BIAS_DIRECTION_2026-09-19.md` direction adds "Select a theme; related names highlight
across the map, shortlist and price inspector. Click pins it." Both are satisfied at once when the
gesture is read as a function of the target type: the pin half is the unit row, the select half is
the territory row. Neither document is superseded; the ambiguity is resolved by naming the target.

**Frozen consequences.** (a) A single click never opens the Dossier and never records a decision.
(b) A double click never records a decision. (c) Selecting a territory never changes the pinned
unit. (d) Pinning a unit never clears the territory selection. (e) Both gestures are available from
the keyboard: a focused row pins on `Enter`, and `Shift+Enter` opens its Dossier, so every pointer
capability has a keyboard equivalent.

---

## 6. The six pillars, and the two candidate families

### 6.1 The organizing model is unchanged

The six pillars are the information architecture and the Command/Stack ladder:

```
1 ENVIRONMENT → 2 THEME → 3 BASE → 4 FRESH + INSTITUTIONAL → 5 TRIGGER → 6 RISK
 (should I?)     (where?)   (what?)   (is it real?)             (when?)    (how much?)
```

Each pillar row keeps its `data-p`, its `data-lit` state, its non-colour provenance tag, its
value and its note. Pillar 6 continues to render *value* = `policy not supplied`,
*provenance* = `unavailable`, and no quantity anywhere in the artefact.

### 6.2 Pillar 4 splits into two candidate families — a union, not a funnel

`FEATURE_MATRIX` Part E4 and `EXTERNAL_AUDIT_VNEXT_2026-09-19.md` should-fix 2 require that the
selection model support two valid routes to a candidate and that the serial
coil → accum → near-pivot funnel not exclude the second one. **Frozen: pillar 4 carries two
candidate families, and a candidate qualifies if it satisfies family A OR family B.** There is no
universal serial funnel: family B never requires a contraction state, and family A never requires
proximity to a 52-week high.

**Family A — fresh momentum + institutional confirmation.** High octane; the owner's sizing
comment "size smaller" is noted but **not** implemented, because sizing is withheld entirely until
an approved risk policy exists (V91).

> **A** = *fresh basis* **and** *activity confirmation*, where
> *fresh basis* = `hist_sessions < 253` (a listing younger than the frozen window) **or** the
> setup tag `IPO_SETUP` (a fresh event) **or** `accel5 > 0` (5-day RS acceleration is positive);
> *activity confirmation* = `rvol20 >= 1.2` (the activity proxy is elevated).
>
> Activity is a proxy for participation. It is never evidence of institutional identity or of
> buying intent. Every surface that draws it says so.

**Family B — proven leader within 10–15% of the 52-week high, in a pullback.** Lower octane,
higher reliability.

> **B** = `above200 is true` (the long trend is intact) **and** `rs63_pctile >= 90` (a leader)
> **and** `-15.0 <= dist_hi <= -10.0` — that is, the name is between 10% and 15% below its 52-week
> high, which is the pullback zone the owner's own rule names, and it is measurably *in* a
> pullback rather than sitting at the high.

**The band is a resolved ambiguity, stated so it can be overruled.** "Within 10–15% of 52WH" can
be read as (i) the pullback depth is 10–15%, or (ii) the name is no more than 15% below the high.
This freeze takes reading (i), because a leader 2% off its high is not "in a pullback" and reading
(ii) would put 21 of 32 frozen names into family B, collapsing the union into a single funnel.
Reading (ii) is recorded here as **considered and not taken**; adopting it later is a threshold
change, not a re-freeze.

**The overlap is disclosed, not avoided.** The two families are **not** mutually exclusive by
construction: a name with at least a year of history, a fresh basis, elevated activity, an intact
200DMA, top-decile RS and a 10–15% pullback qualifies under both. Where that happens, the artefact
must say so — the Stack route renders the overlap count and the overlap symbol list next to the
pillar-4 split, and the candidate list marks such a row with both family letters. **Tonight's
overlap is empty, and that is reported as a measured fact with its reason** (the frozen cohort's
young listings have not accumulated the 200 sessions an `above200` observation needs, so no young
name can also be a proven leader). An empty overlap is disclosed; it is never hidden by making the
families disjoint.

**Membership is evidence, not a gate.** A family label never promotes a unit to the roster,
never reorders the roster, never changes a verdict and never disables a command. The roster rule
stays exactly what the payload declares (`roster_rule`), and `eligibility` stays a hard verdict
separate from opportunity. This is standing constraint 1: evidence tags, never auto-gates.

**Status of the rule.** The thresholds above are a **declared, uncalibrated prototype rule**,
computed once in `tools/build_rts_data.py` and emitted in the payload — the same register as
`roster_rule` and `richness_tiers`, so the browser never carries a second copy of the formula.
They carry no scorecard run-id, so every surface that shows a family states that it is declared,
not calibrated. Calibrating them is V08–V11 work.

### 6.3 Tonight, on the frozen cohort

Measured, not asserted by hand — the values are emitted by the builder and re-derived by the
harness:

| | count | symbols |
|---|---|---|
| Family A only | 7 | `3IINFOLTD`, `BLUESTONE`, `MACPOWER`, `PAISALO`, `SANSERA`, `SHAREINDIA`, `WELENT` |
| Family B only | 3 | `63MOONS`, `DPABHUSHAN`, `VIJIFIN` |
| Both (overlap) | 0 | — (reason: no young listing in this cohort carries a 200-session observation) |
| Union | 10 | of 32 candidates |

The cohort is survivorship-shaped by construction (top-4 by RS63 within each of 8 industries,
selected at the final session). These counts exercise the union; they are not evidence that
either family is profitable.

---

## 7. Superseded proposals and resolved conflicts

| Source | Proposal | Disposition |
|---|---|---|
| `VISUAL_AND_BIAS_DIRECTION_2026-09-19.md` | "Quadrant begins as a Board lens; Dossier remains an inspector." | **Superseded** on the Quadrant half: Quadrant is a full fifth screen (§1.1). The Dossier half is satisfied — the Dossier stays an inspector, expressed as a route whose internal layout is the inspector. |
| `FEATURE_MATRIX` Part D1 | "T0 GLANCE (always on card): one composite readiness badge + the ONE action." | **Superseded.** A composite number at T0 is a raw indicator. T0 carries the pillar status, the Edge-Stack count and the one action. Composite values are T1 (`VISION_V2` §4; audit should-fix 1). |
| `FEATURE_MATRIX` Part F1/F5 | "Mode-gated to beginner only (pro has the cockpit)" / "Not shown in pro mode". | **Superseded.** The Stack is the home route in **both** densities (`VISION_V2` §2–3). Only its T0 form, its default-open tier and its rhythm change with density. |
| `FEATURE_MATRIX` Part E6 / JSON V13 | composites rendered as bars on the row (at glance level). | **Superseded.** Bars are T1. |
| `FEATURE_MATRIX` Part E3 | `A+ = 5–6 stacked`, `B = 4`, `below 4 not shown at T0`. | **Not adopted.** The count ships; the grade does not, because grading is a policy statement and no calibration exists (§2.2). |
| `FEATURE_MATRIX` Part E4 / JSON V20 | restore a `confidence NN/100` headline score. | **Superseded.** No confidence score appears at T0 or T1. The Edge-Stack count is an auditable counter, not a blended score. |
| `FEATURE_MATRIX` Part F3 | the six rows read top-down as a funnel that "narrows". | **Qualified.** The ladder is a reading order, not a filter chain: it narrows nothing. Family B is reachable without passing rows 3–5 in sequence (§6.2). |
| `SPEC_RTS_GAME_2026-09-19.md` §3.3 | Dossier is a "drawer". | **Resolved** to route with drawer-shaped layout (§4 common). |
| `SPEC_RTS_GAME_2026-09-19.md` §4 vs `VISUAL_AND_BIAS_DIRECTION` | "click pins" vs "select a theme". | **Resolved** by target type (§5). Neither superseded. |

---

## 8. Invariants this freeze does not relax

1. **No fabricated values.** A missing value renders `—` with a reason, or `unknown` in prose.
   No synthetic fallback, no zero-fill, no interpolation.
2. **Pillar 6 renders `UNAVAILABLE`, and no quantity may be shown anywhere.** No size, no
   quantity, no stop width. `target` renders `—` with the reason.
3. **Composites stay labelled `FIXTURE`.** COIL / ACCUM / THRUST are declared proxies over real
   inputs; V08–V11 are not implemented.
4. **Eligibility stays a hard verdict, separate from opportunity.** Never blended into a family
   label or an edge count.
5. **No reward or urgency mechanics.** No confetti, no countdown, no leaderboard on returns.
6. **Offline self-containment.** No network request of any kind; no new external dependency.
7. **One implementation per computation.** The family rule, the roster rule, the richness tiers
   and the proxy formulas are emitted by the builder; the browser never re-derives them.
8. **Protected edits.** User Watch/Act/Skip decisions and journal entries survive any re-render,
   any fixture change and any turn change.

---

## 9. Clause → verification map

| V00B acceptance clause | Asserted by (checks in `tools/verify_rts_game.cjs`) |
|---|---|
| 1. Five routes render with stable containers and T0/T1/T2 slots; Quadrant is a full fifth screen | `route.five_routes_render_with_stable_containers`, `tier.t0_t1_t2_slots_present_per_route`, `tier.t0_carries_only_the_frozen_glance_keys`, `tier.no_granular_field_at_t0`, `tier.t2_carries_the_raw_payload_traceably`, `quadrant.four_cells` |
| 2. Beginner and pro share evidence, policy and route semantics; density changes presentation only | `density.switch_present_in_the_ui_and_it_flips`, `density.same_evidence_reachable_in_both`, `density.same_policy_and_counts_in_both`, `density.same_route_semantics_in_both`, `density.changes_presentation_only` |
| 3. Focus order, drawer/page, focus return, direct-link and the five states are specified for every route | `focus.order_frozen_per_route`, `focus.entry_lands_on_the_route_anchor`, `focus.returns_to_the_invoking_control`, `focus.radial_returns_to_its_invoker`, `link.hash_direct_link_survives_a_reload`, `link.unknown_target_renders_the_empty_state`, `route.empty_loading_error_unavailable_no_trade_states` |
| 4. Six pillars remain the organizing model; both families form a union with disclosed overlap | `pillar.six_remain_the_organizing_model`, `pillar.risk_unavailable_and_no_quantity_anywhere`, `family.union_declared_with_its_rule`, `family.both_families_non_empty_and_listed`, `family.overlap_disclosed_not_hidden`, `family.every_candidate_carries_its_label`, `family.membership_never_overrides_eligibility` |

The written half of each clause is this document; the executable half is the named checks in
`tools/verify_rts_game.cjs`. The pre-existing 83 checks stay green alongside them.

**One pre-existing check is timing-marginal and is not part of this freeze:**
`anim.native_tween_within_frame_budget` fails intermittently on a loaded machine, at the same
rate with and without the V00B tier rendering in place (measured: 1 of 3 runs with it, 2 of 5
runs with the per-render tier work stubbed out). It is reported as flaky rather than as passing.

---

## 10. Explicitly out of scope for V00B

Named here so they are not mistaken for omissions:

- **Per-component fixtures** (each component rendering its own normal/null/error/overflow render)
  and **naming the weakest pillar** are V00C scope.
- Grading the Edge Stack (`A+` / `B`) — needs calibration and an owner policy.
- Any sizing, target, or stop-width quantity — needs an approved risk policy (V91).
- Calibrating the family thresholds — V08–V11.
- Timeline brushing and zoom — V04/V05 scope (`REPORT_RTS_PROTOTYPE_20260919.md` §7 item 6).
- Point-in-time universe and the omitted-symbol accounting that would make the cohort
  non-survivorship-shaped — V00D/V05.
