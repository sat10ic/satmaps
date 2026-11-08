# V00F style/screen/component contract — DRAFT (consolidating skeleton)

Attribution-ID: attr-satmaps-v00f-style-contract-20260920-085
Status: **DRAFT** — consolidates the shipped style slices; two owner calls are open (§5) and
the diegetic skin's wider application is gated on the owner's verdict for the slice-3 proof.
When closed, this document is what V00F freezes.

## 1. Style contract (tokens = the enforced layer)

The style contract IS `design/prototype/rts_tokens.css`: every colour a surface uses resolves
through a token, and the harness re-computes all rendered contrast pairs from that file on
every run — a style change that breaks a pair fails the build. Frozen by the light-base flip
(attr -081): warm ivory paper field, near-white cards, ink-navy text, darkened semantic inks
(action dark-amber, evidence teal, calm forest, hazard red, experimental violet, absent grey),
brand coral (`--brand`) for the brand chip and active route pill, light terrain ramp (darker =
richer), paper-appropriate engrave/hatch/fog/weather tokens, `color-scheme: light`.

Type (OPEN, owner call): display stays Fraunces serif today; the open question is whether
column/section headings move to a heavy ink-navy sans (Sparkboard-style) or stay serif
(WanderNote-style).

## 2. Screen contract (one dominant task per route)

Inherited from the V00B freeze, restated for the desk: Stack = decide tonight's candidates;
Campaign map = secondary theme/geography context (never the primary surface — direction doc
§Decision); Dossier = one candidate's full evidence; Quadrant = coil × activity placement
audit; Dispatch = the journal and the night's record. The Brief panel and Live Watch panel are
mode/workflow chrome on the Stack route, not routes.

### 2.1 Per-route screen contracts (V00F prose)

Each route states its dominant task, its diegetic object, its keyboard path, and its designed
states. One dominant task per route: everything else is one click down (FEATURE_MATRIX D1).

- **Command / Stack — "decide tonight."** Object: the rank file of ruled index cards, dealt
  in trigger-distance order. Dominant task: turn each card into a stamped decision. Keyboard:
  Enter acknowledges the Brief and lands on card 1; ArrowDown/Up walk the file; Enter pins;
  W watches; A opens the plan-type menu; S opens the reason menu (arrows+Enter, Esc cancels);
  stamps record. States: brief gate (cards outlined, decide closed), no-trade night (designed
  empty ledger line), all-passed note, per-card stamp states.
- **Campaign map — "where is the action."** Object: a paper chart pinned to the desk
  (isometric plates, pin dots, chart ruling). Dominant task: theme/geography context for the
  decision already in hand; linked selection highlights across list and inspector; the rest
  recedes, never disappears. Never the primary surface (direction doc §Decision).
- **Dossier — "show me the evidence."** Object: a single candidate's full file — stamped
  card, plan, stop width in % and ADR, support/contrary/invalidation/unknowns, the price
  pane, and the T2 audit prose. Dominant task: audit one subject before or after stamping.
- **Quadrant — "what kind of night is this."** Object: the coil × activity war-room table
  (declared FIXTURE proxies). Dominant task: placement audit; a unit with an unavailable
  proxy is not placed, so counts never absorb a missing value.
- **Dispatch — "the ledger and the letter."** Object: the scout's filed letter plus the
  ledger of stamped decisions (reviewState shown per line), passed/rejected blocks, and the
  copy-paste order block with quantity withheld. Dominant task: review and export.

### 2.2 The risk-matched whitebox loop (spec)

Whitebox: every displayed judgement is inspectable one click away — a stamp's evidence is the
card's T1 plan and T2 raw fields; the badge and scarcity counters disclose their own limits;
nothing auto-gates (membership is a tag; eligibility is separate). Risk-matched: the loop
never sizes, never orders, never claims a fill — supply/heat counters read UNAVAILABLE and
fail closed, plans are hypothetical training records, and execution evidence stays
UNAVAILABLE until an approved source exists (V95/V96; MODELED awaits V06). The loop's four
phases, all keyboard-complete:

1. **BRIEF** — the telex: open plans (0 tonight), field report (none assumed), execution
   evidence (UNAVAILABLE), stance (contextual). Decide is mechanically closed. Ack: Enter.
2. **DECIDE** — the hand: ≤3 coiled candidates, trigger-distance order, every card resolved
   with WATCH / ACT (plan type) / SKIP (reason). Unresolved cards block nothing silently —
   the workflow note names what remains.
3. **REVEAL** — the next session: reveals attach `executionEvidence: UNAVAILABLE` and never
   rewrite the decision; plans hold at PLANNED (NOT_TRIGGERED / NO_FILL / FILL_UNKNOWN /
   LOCKED_MARKET / RESOLVED await the V06 ladder).
4. **REVIEW** — the ledger: presented revealed decisions become REVIEWED (attention only),
   the export block copies the night, and a fresh boot returns to BRIEF with a clean slate.

## 3. Component contract (inventory + states)

The fifteen V00C components (territory … provenance) keep their V00B/V00C contracts; the desk
wave added: command panel (canonical W/A/S; non-sticky per owner call -084), brief panel,
skip-reason menu, plantype menu, scarcity HUD, Live Watch panel, weakest-pillar line,
eligibility chip, honest-state carriers (`hs-*` + `data-honest-state` + `data-data-state` on
five routes), decision stamp (slice-3 proof). Every component renders its named states and
carries an accessible text equivalent (V00C clause 4 checks).

### 3.1 Source-to-QA pipeline (V00F acceptance 3), mapped to what exists

| Stage | Where it lives |
|---|---|
| Source analysis | `FEATURE_MATRIX_2026-09-19.md` (Groups 1–9, orphan audit) + the historical-session corpus |
| Concept | `VISION_V2_2026-09-19.md`, `INSTITUTIONAL_DESK_DIRECTION_2026-09-19.md` §Decision |
| World/system design | `DESIGN_GAME_MECHANICS_2026-09-19.md` §1–§7 (mechanics absorbed), `V00E_HONEST_STATE_CONTRACT_2026-09-19.md` (state/command vocabularies) |
| Risk-matched whitebox loop | this contract §2.2 + the shipped prototype (brief → decide → reveal → review, all inspectable one click away) |
| Art direction | the V00F style slices (light diegetic desk, `REPORT_V00F_STYLE_SLICE1_20260919.md`, `V00F_DIEGETIC_DESK_DIRECTION.md`) + `rts_tokens.css` |
| Production | `design/prototype/` (offline, token-only, vendored runtimes) |
| QA | `tools/verify_rts_game.cjs` (142 checks), `tools/verify_rts_states.cjs` (8 fixtures), `tools/test_build_graph.py` (18 tests) |

Asset contract: `design/prototype/assets.manifest.json` — no binary assets, no webfonts, no
CDN; every recurring SVG/CSS mark enumerated with meaning + accessible treatment; new marks
must land in the manifest in the same change.

## 4. Diegetic desk (direction, gated)

`V00F_DIEGETIC_DESK_DIRECTION.md` maps every component to a physical object (index card,
rubber stamp, telex, ledger, pinned chart, date stamp). **Slice-3 proof shipped** (roster
index cards + decision stamps, `views/desk_stamps.png`); wider application (card file, ledger,
telex, map, dial) is gated on the owner's verdict for the feel. Hard lines frozen there:
contrast ≥ 4.5 always; stamps never rewards; reduced-motion safe; one implementation per
computation.

## 5. Open owner calls (blocking this contract's closure)

1. **Diegetic verdict** — **CLOSED 2026-09-20: APPROVED** ("style is ok...approved...go ahead
   now"); the desk skin rolled out (attr -090).
2. **Type merge** — **CLOSED 2026-09-20: keep Fraunces serif as shipped**; the owner approved
   the shipped look, and the serif display is part of it. A heavy-sans heading tier would be a
   new look call.
3. Standing parked policy nodes (V96 constants, V95 live source, V24 curriculum) — not part of
   V00F, listed so the gate's full decision set is one page.

## 6. Evidence

Attribution-ID: attr-satmaps-v00f-style-contract-20260920-085 (this contract)
Attribution-ID: attr-satmaps-v00f-style-contract-20260920-086 (hygiene slice: benchmark
colour-scheme revision + V00A decision-file supersession pointer)
Attribution-ID: attr-satmaps-v00f-style-contract-20260920-091 (§2.1 per-route screen
contracts + §2.2 whitebox loop spec — completes the V00F written deliverables)
Attribution-ID: attr-satmaps-v04-analytics-20260920-102 (module extraction 2: desk_analytics)
Attribution-ID: attr-satmaps-v04-tiers-20260920-103 (module extraction 3: disclosure-tier builders)

Light base: attr -081 (report `REPORT_V00F_STYLE_SLICE1_20260919.md`), map pass: -082,
diegetic direction + stamp proof: -083, un-stick: -084, skin roll-out: -090. Harness state at
draft time: `checks: 142, failed: 0`, states 8/8. Captures under `views/`:
`light_{boot,decide,map,dossier,quadrant,dispatch}.png`,
`desk_stamps.png`, `ref_{ideaintake,wandernote,pulse}.png`.

Attribution-ID: attr-satmaps-v06-execution-sim-20260920-116 (V06 slice: execution simulator + fixtures; completion report for the -116 ledger record)
