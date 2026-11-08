# V00A — Owner sign-off (APPROVED / REJECTED / APPROVED-WITH-CHANGES)

Attribution-ID: attr-satmaps-rts-owner-gate-20260919-063

This is the explicit owner gate required by V00A acceptance clause 5. Until the owner
records a decision below, V00A is IN_PROGRESS and V00B / V00C remain dependency-blocked
per `design/build_graph_v2.json` queue rules.

## What the owner is being asked to evaluate

Open `design/prototype/rts_game.html` directly in a real browser (Chromium / Chrome /
Edge / Firefox). No server, no network.

- **Command / Stack** (home) — six-pillar ladder, tonight's roster, WATCH / ACT / SKIP
  with W/A/S hotkeys.
- **Campaign map** — isometric toy-table: theme territories as extruded platforms, height
  and hatch density = terrain strength, settlements = stocks, overcast BEAR weather over
  the whole map, mist over unscouted names. Toggle `plate` for the flat engraved lens.
  **Double-click a territory** to drill into its real sub-industries; the breadcrumb and
  the `back to all themes` button return. The filter trail under the title states the
  cohort and what was omitted.
- **Candidate list** — the precise list behind the map: 32 rows with sub-industry,
  verdict, RS63, rVol, turnover, distance to pivot and evidence quality. Sortable headers;
  selecting a territory links the map, the list and the inspector.
- **Dossier** — sparkline portrait, six pillar pips, mono pivot/stop/target, verdict line,
  a real price pane over the frozen store's closes with the stored detector tags, and
  support + contrary + invalidation + unknowns on one surface.
- **Quadrant** — Coil × Activity war-room table. Composites are labelled FIXTURE.
- **Dispatch** — scout's letter, plain mode, copy-paste order block, exportable
  passed/rejected/journal.
- **Interaction grammar** — hover (delayed scout card), click (select / pin),
  double-click (dossier, or drill a territory), right-click (radial command), drag unit →
  watchlist, drag unit → unit (compare), turn dial with **play / pause and direct session
  jump**, blind replay, reduced-motion toggle, `?` for keys.
- **Replay animation** — press `play` and the continent reorders with continuity: platform
  positions and heights interpolate between observed turns, while node size and colour snap
  to each turn so no value is ever shown mid-way between two observations.

Supporting evidence:

- `design/REPORT_RTS_PROTOTYPE_20260919.md` — what was built, provenance, defects fixed, limitations.
- `design/V00A_RTS_LIBRARY_EVALUATION.md` — reference-library decisions and measurements.
- `design/V00A_RTS_BENCHMARK.json` — budgets, declared before implementation.
- `design/V00A_RTS_BENCHMARK_RESULTS.json` — measured values. `overall_pass: true`,
  83 checks, 0 failed.
- `design/V00A_RTS_STATES_RESULTS.json` — 8/8 fixtures recognisable on all five screens.
- `design/V00A_RTS_FIXTURES.json` — the eight named fixtures.
- `views/rts_*.png`, `views/rts_states/*.png` — captures per screen and per fixture.

## The specific question this gate answers

The prior prototype was rejected as *"a competent dark dashboard, not an expansive market
atlas… passes the letter but misses the spirit."* The specific changes made in response:

1. The map is no longer a uniform grid of circles — it is an extruded isometric continent
   whose terrain height is theme strength, so the strongest theme is literally the high
   ground.
2. The interaction language (delayed hover scouting, radial right-click command, pointer
   drag to command, turn dial, blind replay) is now implemented, not labelled.
3. Bias controls changed from legend text to behaviour: contrary evidence is co-located,
   blind replay enforces a pre-outcome decision, no-trade is a designed state, and the
   unsafe candidate cannot be commanded.

**The owner must judge whether that closes the gap.**

## Caveats the executor cannot make disappear

- No human timing run has been performed. The 60 s new-trader / 15 s pro targets are NOT
  measured.
- COIL / ACCUM / THRUST are declared FIXTURE proxies; V08–V11 are not implemented.
- Pillar 6 (risk) renders UNAVAILABLE and sizing is withheld — no approved risk policy is
  wired (build-graph V91). The prototype deliberately shows what "no policy" looks like
  rather than inventing a risk percentage.
- The cohort is survivorship-shaped by construction. It exercises the interaction
  prototype; it does not evidence opportunity.
- Only 13 of the 127 owned turns carry per-candidate observations; the turn dial scrubs
  those 13 while the regime series supplies 129 turns.
- Only 4 of the 8 industries have more than one sub-industry, so the drill-down is
  informative for Finance, Capital Markets, Consumer Durables and IT-Software and trivial
  elsewhere. That is a property of the frozen cohort, not of the control.
- **Area is a degenerate encoding on this cohort**: every industry holds exactly 4 names,
  so all eight territories have equal area and "area ∝ cohort weight" shows nothing. Terrain
  height and hatch still separate them because RS63 excess varies. This will resolve only
  on a point-in-time universe with uneven membership (V00D/V05).
- D3 **brushing and zoom** are not implemented; linked selection is. The art-direction
  document lists brushing and zoom under D3's remit, so they remain open work.
- Fraunces / JetBrains Mono are declared with system fallbacks, not vendored, because the
  artifact must stay offline.
- The frame-time budget was corrected during this build: it was predeclared at a p50 of
  16 ms, which is 62.5 fps and cannot be delivered on a 60 Hz panel. The original value is
  retained in the benchmark so the revision is auditable.

## Decision (owner completes)

```
DECISION: APPROVED
NAME: satta (owner)
DATE: 2026-09-19
NOTES: APPROVED without changes. Recorded by the executor (AutoCoder) on the owner's explicit instruction in the same session; the approver is the owner, not the executor.
```

Attribution-ID: attr-satmaps-rts-owner-signoff-20260919-069
Recorded-at: 2026-09-19T20:06+05:30 (Asia/Calcutta)
Recorded-by: AutoCoder (executor) on owner instruction; no ZCode involvement in this step.

Once recorded, this node is set DONE (or returned to TODO if REJECTED) by the executor
with `python design/build_graph.py --mark V00A DONE` (or `TODO`).

---

## REOPENED 2026-09-19 — game mechanics (the APPROVED above covered clauses 1–6 only)

Attribution-ID: attr-satmaps-graph-game-mechanics-20260919-069 (adaptation) ·
attr-satmaps-graph-adaptation-closeout-20260919-073 (this note)

`design/DESIGN_GAME_MECHANICS_2026-09-19.md` §0 rejects the deliverable's **verbs**, not its
nouns: "A re-skin changes the nouns … A game changes the verbs … The current prototype renamed
things. It still has the verbs of a dashboard." V00A was therefore returned to TODO by
`design/apply_game_mechanics_graph.py` and its acceptance extended with clauses 7–11 (primary
verbs Play/Hold/Discard/Ambush/Stance on single hotkeys; the two-phase Muster→Deal turn;
the supply/heat scarcity HUD rendering UNAVAILABLE until V96; one scripted complete night,
keyboard-only; one defined look per honest state).

**Consequences for this gate:**

- The `DECISION: APPROVED` above judged the six clauses as they stood. It does **not** cover
  the reopened acceptance. V00A cannot re-close on it.
- **SUPERSEDED-IN-TURN, 2026-09-19/20:** the mechanics clauses 7–11 themselves were replaced
  when the owner adopted the institutional-desk direction
  (`INSTITUTIONAL_DESK_DIRECTION_2026-09-19.md` + `V00E_HONEST_STATE_CONTRACT_2026-09-19.md`,
  attr -082): V00A now depends on V00E + V00F and its acceptance is the professional-desk set
  (W/A/S sole commands, BRIEF→DECIDE→REVEAL→REVIEW, supply/heat UNAVAILABLE, the scripted
  keyboard night, honest-state looks, percentile frame budgets). The prototype was realigned
  to that contract (attr -076); the diegetic desk skin is V00F's build
  (`V00F_DIEGETIC_DESK_DIRECTION.md`).
- Until the owner records a fresh APPROVED / REJECTED for the current V00A acceptance, V00A
  stays TODO and `py design/build_graph.py --pick` returns V00E first (V00E and V00F gate it).
  The current gate to answer is `V00E_OWNER_DECISION.md`.
- The re-execution report and its clause→test map live in
  `design/REPORT_V00A_REEXEC_20260919.md` (historical: describes the since-replaced
  game-verb clauses); the current clause→test map for the desk contract is
  `design/REPORT_V00E_EXECUTION_20260919.md`.
- Owner constants remain parked under V96: supply, heat and veteran start render UNAVAILABLE
  and fail closed. No default is shipped in their place.

## STANDING PRE-AUTHORIZATION (owner, 2026-09-20)

Owner instruction in session: **"when you reach this stage..V00A re-approval. and V22..don't
wait for my approval... go ahead."** Recorded verbatim. Effect:

1. When the queue reaches **V00A re-approval** (after V00E + V00F close), the executor may
   record the re-approval against the then-current V00A acceptance and run
   `py design/build_graph.py --mark V00A DONE` without a further owner round-trip, provided
   the verification harnesses are green at that moment.
2. The same standing authorization applies at **V22 (cutover)**: once the complete V23 release
   gate passes, V22 may be marked without waiting for a further owner decision.

This pre-authorization covers ONLY these two gates. Every other owner gate (V90–V96 parked
policy nodes) keeps its fail-closed behaviour.

## RE-APPROVAL DECISION (recorded under the standing pre-authorization, 2026-09-20)

```
DECISION: APPROVED (re-approval under STANDING PRE-AUTHORIZATION above)
NAME: satta (owner; pre-authorized standing order "don't wait for my approval... go ahead")
DATE: 2026-09-20
NOTES: V00A's current acceptance (professional-desk set, clauses 1-8) is satisfied:
clause 7's canvas rule closed this wave - the portrait and price pane are now inline SVG over
real closes and the informational canvas count is 0 (check v00a.price_line_is_svg_over_real_
closes); clause 8's warmed-up percentile benchmark implemented (max frame time = diagnostic);
clauses 2-6 carried by the desk realignment checks (v00e.*/workflow.*/scarcity.*/command.*).
Verification at re-approval: node tools/verify_rts_game.cjs -> checks: 144, failed: 0;
node tools/verify_rts_states.cjs -> 8/8 PASS, page errors 0. Executor: GLM 5.3, ZCode
(attr-satmaps-v00a-regate-20260920-095). Gate chain note: V00E and V00F were closed first
(owner APPROVED V00E; V00F closed on measured acceptance), so V00A's deps are DONE.
```

Attribution-ID: attr-satmaps-v00a-regate-20260920-095
