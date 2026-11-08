# Handoff — SatMaps RTS game layer (V00A reopened → V00E)

Attribution-ID: attr-satmaps-rts-handoff-20260919-067
Attribution-ID: attr-satmaps-rts-handoff-20260919-068
Attribution-ID: attr-satmaps-rts-handoff-20260919-070
Attribution-ID: attr-satmaps-graph-game-mechanics-20260919-071
Written: 2026-09-19 · for: the next executing agent (any model)
Revision note: -067 is the first revision of this handoff (it pointed at the owner gate).
-070 is this revision, written after that gate was passed and V00A/V00B were reopened for the
game-mechanics scope. Both ids are carried so the ledger record that points at -067 still
resolves. Two ids in one file follows the precedent in `VISUAL_AND_BIAS_DIRECTION_2026-09-19.md`.

---

## 0. State in one paragraph

`V00A` and `V00B` were marked DONE, then **reopened to TODO** because
`design/DESIGN_GAME_MECHANICS_2026-09-19.md` rejects the prototype's *verbs*, not its screens:
*"A re-skin changes the nouns … it still has the verbs of a dashboard: look, hover, open, click
a button."* The prototype is built, green (83 checks) and on disk. What it lacks is the game
layer — a two-phase turn, the five primary verbs, scarcity, and the honest states. `V00E` is a
new node freezing the rubric and contracts that gate that work. The graph has been adapted,
its tests pass, and `python design/build_graph.py --pick` returns **V00A**.

**Read §1 and §3 before writing code. Read §4 before debugging anything.**

---

## 1. The exact next action

```bash
cd C:/Users/satta/Downloads/koreanguy/SatMaps
python design/build_graph.py --pick     # prints V00A and its FULL acceptance — read all of it
```

`--pick` output is the done-test. Do not work from this summary; the JSON is canonical.
The five clauses appended to V00A are, in short:

1. **Primary verbs.** Play / Hold / Discard / Ambush / Stance, each on a single hotkey. The
   radial right-click menu and drag-to-command become **secondary** input, not primary verbs.
2. **Two-phase turn.** Muster (units report, status effects resolve, stances confirmed) then
   Deal (tonight's candidates arrive as a hand). The Deal does not open until the Muster is
   acknowledged.
3. **Scarcity on screen.** A supply counter and a heat bar, always visible. **Until the owner
   approves the constants (V96) both render UNAVAILABLE with a reason and fail closed.** Do not
   hard-code 4 positions or 4/6/8% heat — that is the exact failure the parked node exists to
   prevent.
4. **One scripted complete night** in the harness: open → review candidates → resolve every
   candidate with a reason → see outcomes on the next session → confirm the journal recorded
   every decision → restart cleanly. Completable by keyboard alone. (Borrowed from the
   `novel-to-game` playthrough-QA pattern; the current harness tests screens one at a time and
   has no end-to-end night.)
5. **One look per honest state**, used identically on map, card, roster and dossier.

The mechanics document's suggested first slice (§8) is: Deal + Supply + Heat HUD, then Ambush
orders, then units with HP/fence/status, then the character sheet, then the replay puzzles.
Clauses 1–3 are the first two of those.

### Why V00B reopened too

Not a direct instruction — a consequence, flagged so you can push back. The document's §1
changes the **state model** (two phases, and a card lifecycle: hand → reserve pile → resolved →
crumpled). V00B's acceptance is *"freeze five game-screen routes, disclosure tiers and state
model"*. Leaving it DONE would let V04 build a shell against a state model the design has
already superseded. If the owner disagrees, `--mark V00B DONE` is one command.

---

## 2. What already exists — do not rebuild it

Paths relative to `C:/Users/satta/Downloads/koreanguy/SatMaps/`.

| File | What it is |
|---|---|
| `design/prototype/rts_game.html` | Shell: command bar, five screens, overlays. Opens via `file://`. |
| `design/prototype/rts_tokens.css` | Token layer. **Single source of truth** — the harness reads its `CONTRAST-PAIRS` and `SIZE-BUDGET` blocks. |
| `design/prototype/rts_app.css` | Presentation. No raw hex; every colour resolves through a token. |
| `design/prototype/rts_atlas.js` | Campaign map: iso + plate lenses, industry + sub-industry levels, D3 treemap, rAF layout tween, label culling. |
| `design/prototype/rts_game.js` | State, routing, render, interaction grammar. |
| `design/prototype/rts_data.js` | **GENERATED.** `window.RTS`. Never hand-edit. |
| `ui/vendor/d3-hierarchy.min.js` + `.LICENSE` | Pinned d3-hierarchy 3.1.2 (ISC). The atlas layout needs it. |
| `ui/vendor/lightweight-charts.standalone.production.js` | Drives the Dossier price pane. |
| `tools/build_rts_data.py` | Data builder: frozen session + `history/regime.parquet` → tagged payload. |
| `tools/verify_rts_game.cjs` | 83-check behaviour / a11y / perf harness. |
| `tools/verify_rts_states.cjs` | Eight-fixture recognition harness. |
| `design/V00A_RTS_*.json` / `.md` | Fixtures, benchmark, results, library evaluation. |
| `design/REPORT_RTS_PROTOTYPE_20260919.md` | Build report: provenance, the 8 defects fixed, limitations. |

**Do not confuse this with `design/archive/v00a_astra_light_2026-09-19/`** — a superseded wave
holding two rejected prototypes. Useful as input, not the current artefact.

### Reproduce the verification before you change anything

```bash
cd C:/Users/satta/Downloads/koreanguy/SatMaps
python tools/build_rts_data.py          # regenerates rts_data.js
node tools/verify_rts_game.cjs          # expect: checks: 83, failed: 0, overall_pass: true
node tools/verify_rts_states.cjs        # expect: 8/8 PASS, page errors: 0, pass: true
```

Playwright resolves by absolute path to
`C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright`. Python has pandas
and pyarrow. **No server is needed** — everything works over `file://`.

### Changing the build graph

```bash
python design/build_graph.py --pick        # next actionable node + full acceptance
python design/build_graph.py --show        # every node
python design/build_graph.py --mark ID STATUS
python design/build_graph.py --sync        # regenerate BUILD_GRAPH_V2.md from the JSON
cd design && python test_build_graph.py    # 9 invariants; run after EVERY graph edit
```

`design/apply_game_mechanics_graph.py` is the script that adapted the graph to the mechanics
document. It is idempotent and documents each change with its reason — **read it before editing
the graph by hand**, and prefer extending it over ad-hoc JSON edits.

**Two graph invariants that will bite you:**
- `BUILD_GRAPH_V2.md` must be a byte-exact render of the JSON. Edit the JSON, then `--sync`. A
  test asserts this.
- V23's deps must **exactly** equal the set in `test_build_graph.py`. Adding a release domain
  means updating both. The parked-node exclusion is now derived from the graph, not hardcoded.

---

## 3. The queue after V00A

Work strictly in dependency order. V01, V02, V03 are DONE — do not regress them.

| Node | Title | Deps | Notes |
|---|---|---|---|
| **V00A** | Approve game visual system and measurable RTS prototype | — | **Reopened.** The five clauses above. |
| **V00B** | Freeze five game-screen routes, disclosure tiers and state model | V00A | **Reopened.** Must carry the two-phase turn and card lifecycle. |
| **V00C** | Freeze RTS component and interaction grammar | V00A | Extended: primary verbs; card-as-checklist; cracked cards. |
| **V00E** | Freeze the mechanic rubric, honest-state contract and playtest protocol | V00A | **New.** See below. |
| **V00D** | Version source, security and screen data contracts | V00B | Untouched. |

**V00E is the gate you will be tempted to skip.** It freezes:
- the **eight-test rubric** — every proposed mechanic must train exactly one skill, trace to
  recorded NSE data, commit before reveal, reward process not result, name the leak *and* the
  metric that proves it, declare its seconds added to the nightly loop, be switchable off
  without losing analytical capability, and reuse existing fill rules rather than adding a
  second implementation. A mechanic failing any test is a re-skin and is rejected in writing.
- the **keep-or-drop playtest** — 20 past sessions, 10 with the mechanic off and 10 on, the leak
  metric and seconds-per-night measured for both, kept only if the leak improves inside the time
  budget. Directional, not proof.
- the **honest-state contract** — one look per state, identical on every screen.
- the **icon manifest** and the **design audit lenses** to run.

V00E gates V12–V16 by dependency. That is deliberate: it is cheaper to reject a mechanic on paper
than after it is built.

### After V00E

V04 (shell), V05 (replay + availability-time joins), V06 (honest execution simulator), V07
(experiment ledger), V08–V11 (evidence experiments) → V12–V16 (screens), then the new nodes:

- **V24** — progression: XP, levels, chapters, achievements, anti-casino suite (deps V00E, V15, V16).
- **V26** — the scenario bank's 35 honest states, rendered consistently (deps V00E, V15, V20).
- **V96** — **PARKED** owner decisions: supply cap, heat caps, fills source, veteran start.

Read `design/BUILD_GRAPH_V2.md` for every node's full acceptance text.

---

## 4. Traps already paid for — do not repay them

| Trap | What happened | Guard |
|---|---|---|
| **Stale rAF tween** | A layout tween still in flight when a structural render happened kept writing geometry, silently replacing the new layout with the previous target. Made the replay reorder appear not to work at all. | `render()` cancels any in-flight tween first. |
| **Order in the structural key** | Keying on territory *order* made a re-ranking rebuild the DOM instead of tweening — correct but not *continuous*. | Key is the sorted identity set. |
| **Ranking riding on library order** | The layout ranking was carried by D3's leaf order. Now D3 owns the geometry and the ranking owns the position. | `anim.layout_reorders_between_turns`. |
| **`display` beats `[hidden]`** | `.radial { display: grid }` out-specified the UA `[hidden]` rule, so the command dial floated over the Dossier permanently. | `ui.hidden_overlays_are_hidden`. |
| **Hidden screens measured** | `getComputedStyle(child).display` does not report a hidden ancestor, so the type histogram measured all five screens. | Histogram tests `getClientRects().length`. |
| **HTML5 drag on SVG** | SVG elements do not participate in native drag-and-drop, so `dragstart` never fired. | Drag is pointer-based. One implementation only. |
| **Hatch through glyphs** | Hatch and contour strokes ran through SVG labels and read as a strikethrough. | Labels paint last with a halo. |
| **Unmeasurable budget** | `frame_time.p50 ≤ 16 ms` is 62.5 fps on a 60 Hz panel. | Restated at 17.5 ms; original retained. **Tell the owner — V00A clause 5 asserts budgets were predeclared and met.** |

### House conventions the harness depends on

- **`#atlas .terr-top`** is the territory polygon; **`.terr-rect`** is the flat-lens rect. Both
  carry `.terr` — use the specific class for geometry.
- **Observability is exported on purpose**: `window.RTSAtlas.isTweening()`,
  `window.RTSAtlas.lastRender()`; and `window.__RTS_STATE` / `window.__RTS_API` with `setScreen`,
  `setFixture`, `setTurn`, `setLens(lens)`, `drillTo(id)`, `selectTerritory(idOrNull)`,
  `startPlay`, `stopPlay`, `territoriesAtTurn(turn, level, drill)`, `tierFor(pp)`,
  `unitBy(symbol)`, `verdictOf(unit)`, `command(action, symbol)`, `hoverDelay()`. Drive tests
  through these, not through coordinates.
- **Let the atlas settle before timing pointer interactions** — a running tween makes a moving
  target and Playwright waits for stability, corrupting a latency measurement. The harness has a
  `settle()` helper; reuse the pattern.
- **Tiers come from data, not code.** `window.RTS.richness_tiers` and `proxy_formulas` are
  emitted by the builder so the browser never carries a second copy. Same rule for anything new.
- **One implementation per computation.** When d3-hierarchy was adopted, the hand-rolled squarify
  was deleted in the same change. Do the same.

---

## 5. Standing constraints — violations are blockers

From `design/PROMPT_EXECUTOR_VNEXT_2026-09-19.md` and `AGENTS.md`:

1. Evidence tags, never auto-gates.
2. **No fabricated values.** Missing data renders `—` with a reason, never a synthetic fallback.
3. Calibrated-not-opinion: every threshold carries a scorecard run-id or a visible UNCALIBRATED label.
4. Disclose everything a score is made of, including uncertainty.
5. Regime is honest: it gates size/risk, not just a banner.
6. Eligibility (can-I-trade) is a hard verdict separate from opportunity (should-I). Never blend.
7. Offline self-containment: vendor and pin any runtime. The harness asserts **zero external
   network requests** — a CDN link or `fetch` fails the build.

### Specific to this artefact and the new mechanics layer

- **Pillar 6 (risk) renders UNAVAILABLE and no quantity appears anywhere.** No approved risk
  policy is wired (V91). Do not "fix" this by hard-coding a risk percentage.
- **Supply and heat are the same class of problem.** V96 is PARKED. Render them UNAVAILABLE and
  fail closed. A hard-coded 4-position supply or a 4/6/8% heat cap is a blocker, not a default.
- **COIL / ACCUM / THRUST are FIXTURE proxies** because V08–V11 are unimplemented. Every surface
  that draws them says `FIXTURE`.
- **The frozen cohort is survivorship-shaped by construction.** It exercises interaction; it does
  not evidence opportunity.
- **The seven anti-casino rules are failing tests, not intentions** (V24): nothing punishes not
  trading; no random or variable-ratio rewards; supply and heat are hard caps no unlock raises;
  outcomes appear only after a decision is locked; win and loss animations carry identical
  weight; the deal order is gate rank, never novelty or volatility.
- **Game design is not exempt from the honesty rules.** A stat that can be gamed must be paired
  with its opposite — Patience with the missed-winner count, Selectivity with discarded-winner R.
- **Two external skill packs are licence-constrained.** `game-design-skills-bundle` is PolyForm
  **Noncommercial**: fine for a personal tool, needs a commercial licence if SatMaps is ever sold.
  Read any third-party skill file before installing it into `~/.claude/skills/` — skill files are
  instructions an agent will follow.

### Repo process rules

- **Caveman replies to the user**: terse, answer in line 1, mandatory `Risks:` line, claim markers
  `Certain` / `Likely:` / `Assumption:` / `Unverified:`. Never shorten code, paths, commands or
  identifiers. Written deliverables keep a full register.
- **Work log is mandatory**: append one JSON record to `design/MODEL_WORK_LOG.jsonl`
  (append-only; never rewrite or reorder) with your real `model` identifier, `host_tool`,
  `identity_basis`, exact `files`, tests run, pass/fail, and honest `notes_limitations`.
  `completion_report` must point at a real file carrying a matching `Attribution-ID: <id>` line.
- Do not terminate ports 8181 (Desk API) or 4173 (Preview).

---

## 6. Open items deliberately not done

1. **The verb layer itself** — this is the reopened work, not a gap in it.
2. **D3 brushing and zoom** are not implemented; only linked selection ships.
3. **Fraunces and JetBrains Mono are not vendored** — declared with system fallbacks, because the
   artefact must stay offline. Vendoring woff2 is V04 packaging work.
4. **No human timing run.** The 60 s beginner / 15 s pro targets are unmeasured, and the mechanics
   document adds a third budget: every mechanic must declare the seconds it adds to the nightly
   loop and keep the pro loop under 15 s.
5. **Area is a degenerate encoding on this cohort** — every industry holds exactly 4 names, so all
   eight territories have equal area. Height and hatch still separate them.
6. **Only 4 of 8 industries have more than one sub-industry**, so the drill-down is informative
   for Finance, Capital Markets, Consumer Durables and IT-Software and trivial elsewhere.
7. **The price pane has pan and zoom disabled** to satisfy the "no endless motion, moving click
   targets" rule. Enabling them is an owner decision.
8. **No fills source exists**, so units, stances, retreat, AAR and the character sheet can only run
   on planned values until V96 answers §7 question 3 — and they must say so on every surface that
   shows one.

---

## 7. Definition of done for the next wave

1. `python design/build_graph.py --pick` returns a node whose deps are all DONE — no hand-waving
   past a blocked dependency.
2. That node's acceptance, read verbatim from `--pick`, is satisfied clause by clause, each clause
   mapped to a test or a written artefact.
3. `python tools/build_rts_data.py && node tools/verify_rts_game.cjs && node tools/verify_rts_states.cjs`
   are green from a clean state, plus the new scripted-night check.
4. `cd design && python test_build_graph.py` passes after any graph edit.
5. One appended `MODEL_WORK_LOG.jsonl` record per node touched, with the matching
   `Attribution-ID` line present in the report it points to.
6. Every clause you did **not** satisfy is named in `notes_limitations` — an honest partial beats
   a false complete.
