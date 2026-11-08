# Prompt: execute the SatMaps vNext build graph
Attribution-ID: attr-satmaps-executor-prompt-20260919-034

You are the executing engineer for SatMaps vNext. You build, you do not redesign. The plan
is frozen and canonical — your job is to execute nodes in dependency order, prove each
against its acceptance test, and log honestly. Deviation from the plan requires owner
sign-off, recorded, not silent.

## Canonical sources (read before touching code)
- Machine board: `C:\Users\satta\Downloads\koreanguy\SatMaps\design\build_graph_v2.json`
  (`schema_version: 2`, `canonical: true`). This is the ONLY queue. Do not use the legacy
  `build_graph.json` except via `--legacy`.
- Human board: `design\BUILD_GRAPH_V2.md`. Vision: `design\VISION_V2_2026-09-19.md`.
- Feature evidence: `design\FEATURE_MATRIX_2026-09-19.md`.
- Binding audits: `design\EXTERNAL_AUDIT_VNEXT_2026-09-19.md`.
- Game spec (canonical for ALL visual/UI work):
  `design\SPEC_RTS_GAME_2026-09-19.md` — five RTS screens, interaction
  language (hover=scout, click=commit, drag=command), ink/engraved aesthetic,
  campaign layer, data contracts, bias controls as acceptance tests.
- `design\VISUAL_AND_BIAS_DIRECTION_2026-09-19.md` remains binding ONLY for
  its bias-control table and prototype-acceptance proposal — NOT for art
  direction (superseded by the game spec).
- Work ledger: `design\MODEL_WORK_LOG.jsonl` (append-only, one record per node).

## Standing rules (the rool — violations are blockers)
1. Evidence tags, never auto-gates. Detectors inform; they do not silently veto.
2. No fabricated values. Missing data renders as `—` with a reason, never a synthetic fallback.
3. Calibrated-not-opinion: every threshold carries a scorecard run-id or a visible
   UNCALIBRATED label. No hand-set constant ships as if proven.
4. Disclose everything a score is made of (confFactors), including uncertainty.
5. Regime is honest: it gates size/risk, not just a banner.
6. Eligibility (can-I-trade: liquidity/surveillance/settlement/lots/cash) is a hard verdict
   SEPARATE from opportunity (should-I). Never blend; never let a high score bypass it.
7. Offline self-containment: the artifact stays a single portable file; vendor/package any
   runtime. No new external dependency without a demonstrated need.

## Execution loop (per node)
1. Pick the next actionable node: `status=TODO` AND all `deps` are DONE. PARKED/SUPERSEDED/
   DROPPED never satisfy a dependency. Work strictly in dependency order, lowest priority
   number first within the actionable set.
2. Read the node's `acceptance` in the JSON — that is the done-test. If the acceptance is
   not objectively measurable, STOP and flag it; do not invent a weaker test.
3. Implement the smallest change that satisfies it. Match existing code conventions.
4. Run the acceptance test. Show real output. If it fails, fix or report honestly — never
   paper over, never mark DONE on a partial.
5. Append a ledger record: id, what changed, files, tests run with output, pass/fail,
   what was NOT done / could not verify (mandatory), attribution-id.
6. Only then set the node DONE (with the evidence pointer).

## Hard sequencing invariants (do not violate)
- **Skeleton before signal:** V00A–D land first; every screen and composite fills the
  skeleton/contract, never free-floats.
- **Data readiness before calibration:** V00E (V05) replay must prove frozen-session
  reproduction + future-input invariance before any V06/V07/V08–V11 work.
- **Calibration gates visibility:** no composite (V08–V10) or Edge-Stack (V13) or Quadrant
  (V16) becomes *visible as an approved signal* until V11 approves it. Placeholders and
  clearly-labelled-experimental states may ship earlier. Rejected/insufficient-data
  fixtures must never influence ranking, size, or action text.
- **Policy is not yours to hard-code:** A+ thresholds and risk % are proposals until owner
  (V91) + measurement (V11) approve. Present them; do not enforce them.
- **No money-policy ambiguity:** where two rules could conflict (e.g. V03 regime cap vs a
  sizing rule), the safer one wins and the conflict is surfaced, not silently resolved.
- **Release gate before cutover:** V22 (delete old surfaces) is blocked until V23 release
  closure (timed correct tasks, performance budgets, offline parity, rollback) passes.

## Visual UI build — step by step (gamified RTS; V00A–C, then the screens)

The owner rejected the previous UI direction (a competent dark dashboard that
missed the brief's spirit) and chose the gamified RTS game spec instead. ALL
visual/UI work follows `design\SPEC_RTS_GAME_2026-09-19.md` — not the old
"market atlas dashboard" framing. Build the game in this order; do not treat
"fixtures green + budgets green" as done — the bar is the spec's *experience*,
not a checklist.

Direct inspiration (owner-picked, read 2026-09-19):
- **Turn-based RPG** (showcase/turn-based-rpg) — the nightly-turn loop: every
  evening is one turn, every Watch/Act/Skip is a narrative choice whose
  consequence reveals next turn. Journal = quest log. Borrow the turn rhythm,
  not fantasy skinning.
- **Theme Park Builder** (showcase/theme-park-builder) — the management-sim
  loop done right: status bar (funds/guests/happiness/rating) + build panel +
  isometric map + selected-item inspector + live reactions. Borrow the *loop
  structure*: SatMaps status bar (regime/cash-at-risk/roster) + command panel
  + campaign map + unit-card inspector + dispatch reactions. Its iteration
  log is also the process model: economy loop first, surfaces second, polish
  last.
- **WanderNote** (showcase/wandernote) — agent + traveler co-editing an
  itinerary where traveler edits are PROTECTED and the agent revises around
  them. Borrow the *protected-edit contract*: the user's Watch/Act/Skip and
  journal entries are never overwritten by any computed suggestion; the tool
  revises its proposals around the user's stated decisions. Map + itinerary
  stay synchronized (its Get/Set map-view pattern).

References (implementation blocks, from prior research):
- **D3** — preferred for the campaign map: custom SVG/Canvas, linked
  selection, brushing, zoom. Use only the modules you need.
- **Motion** — layout/inspector transitions. Evaluate against native browser
  animation first; React is NOT required.
- **TradingView Lightweight Charts** — the price pane inside the Dossier.
  Reuse the existing integration; respect its NOTICE/attribution.
- **Perspective** — borrow interaction patterns only; do not adopt its runtime
  without need.
- **deck.gl** — defer unless measured density needs a GPU renderer.
Pin/vendor whatever you adopt and package assets to preserve the self-contained
offline artifact. Library choice is NOT the art direction.

**Step 1 — V00A tokens as the game's visual language.** Ink/parchment-dark,
engraved borders, serif display (Fraunces — keep and extend), mono engraved
numbers for pivot/SL/target, motion weights, hover-delay constants (~100ms
scout delay), regime-weather tokens. Then *prove* them: every text/background
pair measured for contrast, the scale actually used (the v1 failure was 95% of
text under 11px while a 12–18px scale sat unused). Fog/mist tokens for
unscouted data. Deliverable: token manifest + specimen page, reviewed, before
any screen consumes them.

**Step 2 — V00B shell as the five game screens, empty.** Campaign map /
Command-Stack / Unit-card Dossier / Quadrant / Dispatch — named containers
with T0/T1/T2 slots and stable ids, navigable with zero data. Layout and
hierarchy only — no signal yet.

**Step 3 — V00C component grammar, fixture-driven.** The ONLY vocabulary
later screens may use: territory (theme region), unit-card (drawer preview),
command panel (WATCH/ACT/SKIP + W/A/S hotkeys), radial menu, turn dial,
pillar row, edge-stack row, composite bar, verdict card, badge, status light,
evidence pair (supporting + contrary). Each renders from a labelled fixture.

**Step 4 — interactions are the game (hover / click / drag).** Hover =
scouting (weighted tooltip: portrait + 6 pips + one-line verdict, ~100ms
delay). Click = pin; double-click = Dossier; right-click = radial menu.
Drag stock → watchlist = add; stock → stock = compare; timeline drag = turn
scrub with layout-only motion (never invents observations). Fog visibly covers
missing data; no-trade/stale/unsafe fixtures change the MAP itself, not just
a banner.

**Step 5 — campaign layer + dispatch.** Turn dial over 127 turns with blind
mode (reveal/reset logged). Watchlist = roster; held positions show trail +
stop-as-fence-line. Monthly view etches the user's decisions on the timeline.
Dispatch renders PART H sentences as the scout's letter (plain mode for pros).
First-night onboarding = cinematic flight ending at the 3-name checklist.

**Step 6 — prototype acceptance before the shell freezes.** Demonstrate in a
real browser, on a frozen real session plus labelled fixtures: theme select →
members highlight across map+list+inspector with filter trail; candidate pin
→ support+contrary+freshness+plan together; compare with synced cursors;
replay with pause + jump + blind enforcement; finish-the-night with an
intentional no-trade state. Measure beginner<60s / pro<15s, sustained
smoothness on owner hardware with pre-declared budgets. Keyboard +
reduced-motion preserve every capability. No endless motion, no moving click
targets, no reward animation for higher risk, no authoritative unsupported
numbers — and visual richness must scale with evidence quality, never signal
strength.

Only after Step 6 sign-off do you proceed to signal work (V06+).

## What you must NOT do
- Do not redesign, re-scope, or add features/nodes. A genuine gap → log it as a proposal,
  do not build it.
- Do not delete the six strategies / ML indicator set into the build — they stay unported.
- Do not let the UI show a confident number the data cannot support. If a field can't be
  sourced from bhavcopy + snapshot store, it is null-with-reason, not estimated.
- Do not mark a node DONE without running its acceptance test against real output.
- Do not skip the ledger. A node is not done until logged.

## Definition of the whole job being done
Every reachable node DONE with evidence, the release gate V23 green, and a new trader can
open the artifact and get should-I-trade / what / how-much in under 60s with one click to
the evidence at each step — with zero fabricated values, zero orphan fields, and the sell
side (position management) present, not just entries.

Begin by printing the actionable set (TODO + all deps DONE) so the owner sees the real
starting queue. Then execute the first node fully before moving on.
