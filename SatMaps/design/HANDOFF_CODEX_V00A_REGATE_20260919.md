# Handoff — Codex: V00A re-gate and the post-mechanics queue

> **SUPERSEDED 2026-09-19 ~22:30.** The institutional-desk direction
> (`INSTITUTIONAL_DESK_DIRECTION_2026-09-19.md` + `V00E_HONEST_STATE_CONTRACT_2026-09-19.md`,
> attr -082, gpt-5.6-terra/Codex) rejected the dense map-first RTS direction and rewrote the
> graph: `--pick` now returns **V00E**, V00A depends on V00E+V00F, and the game-verb clauses
> this handoff gated (Play/Hold/Discard/Ambush/Stance, Muster→Deal) no longer exist in the
> graph. Section 1's gate action is void. The prototype has since been realigned to the desk
> contract (canonical W/A/S, BRIEF→DECIDE→REVEAL→REVIEW, reason-required SKIP, plan-typed ACT)
> — see `REPORT_DESK_REALIGN_20260919.md`. Sections 2–3's verification figures and §5's
> traps/constraints remain useful; read the new direction documents first.

Attribution-ID: attr-satmaps-codex-handoff-v00a-20260919-075
Written: 2026-09-19 · from: GLM 5.3 on ZCode (executor of the V00A re-execution) · for: Codex
Session scope handed over: the game-mechanics adaptation closeout + the V00A re-execution
(clauses 7–11), both built, verified and **awaiting the owner's fresh gate**.

---

## 0. State in one paragraph

`DESIGN_GAME_MECHANICS_2026-09-19.md` was folded into `build_graph_v2.json` (V00A/V00B reopened
to TODO, clauses extended on V00A/B/C + V12–V16 + V23, new nodes V00E/V24/V26/V96). The
reopened V00A clauses 7–11 are now **implemented in the prototype and asserted**: primary verbs
PLAY/HOLD/DISCARD/AMBUSH/STANCE on P/H/D/B/T, the two-phase Muster→Deal turn with the deal
gated on acknowledgement, an always-visible supply/heat HUD that renders UNAVAILABLE and fails
closed until V96, a keyboard-only scripted complete night in the harness, and one honest-state
look per V00E state worn identically across surfaces. The harness grew from 107 to 129 checks
with the original 107 untouched and green. **V00A is deliberately left TODO** — clause 6 is the
owner gate, and the earlier APPROVED covered the pre-mechanics clauses only. Everything is
uncommitted (the prototype tree is untracked); verify before trusting, per §2.

## 1. The exact next action

1. Read `design/V00A_RTS_OWNER_DECISION.md` — the REOPENED section at the bottom explains why
   the earlier `DECISION: APPROVED` no longer closes the node.
2. Put the artefact in front of the owner: open `design/prototype/rts_game.html` (boots into
   the Muster; `M` opens the deal; `?` shows the keys). A capture of the boot state is at
   `views/rts_muster.png`.
3. Only after the owner records a fresh APPROVED/REJECTED in that file:
   ```bash
   cd C:/Users/satta/Downloads/koreanguy/SatMaps
   py design/build_graph.py --mark V00A DONE     # only after the fresh APPROVED
   py design/build_graph.py --pick               # expect PICK V00B
   ```
   REJECTED returns V00A to TODO with notes naming the required changes; do not invent work
   around the gate.

## 2. Reproduce the verification before you change anything

All commands from `C:/Users/satta/Downloads/koreanguy/SatMaps`. No server; everything runs
over `file://`. Playwright resolves from
`C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright`.

| Command | Expected |
|---|---|
| `py tools/build_rts_data.py` | exit 0; `rts_data.js` 146,498 chars; SHA256 `B7346C416C148E12F9189A5B02BABD8309167FF9948026539A35F07EF8AC883C`, byte-identical across runs |
| `node tools/verify_rts_game.cjs` | `checks: 129, failed: 0; overall_pass: true` (see the flake note, §6) |
| `node tools/verify_rts_states.cjs` | 8/8 PASS, page errors 0, `pass: true` |
| `py design/build_graph.py --pick` | `PICK V00A`, 11 acceptance items |
| `py -m unittest discover -s design -p "test_build_graph.py"` | `Ran 9 tests ... OK` (note: `py -m unittest design.test_build_graph` does NOT import — `design/` has no `__init__.py`) |
| `py design/apply_game_mechanics_graph.py` then `py design/apply_v1_absorption_game_mechanics.py` | both print `no change (already applied)` — they are idempotent adapters, re-running must change nothing |
| payload size | 377 KB authored files vs the revised 400 KB budget (`V00A_RTS_BENCHMARK.json`; revised from 350 BEFORE the mechanics code, original retained in-file) |

Two verification reports back this handoff, each carrying the Attribution-ID lines their work-log
records point at: `design/REPORT_GRAPH_GAME_MECHANICS_ADAPTATION_20260919.md` (adaptation +
closeout, attrs -069/-073) and `design/REPORT_V00A_REEXEC_20260919.md` (clauses 7–11 clause→test
map, attr -074).

## 3. What shipped this round — do not rebuild any of it

| File | What it is |
|---|---|
| `design/prototype/rts_game.html` | Muster panel, verb bar, discard-reason menu, scarcity HUD, updated keyhelp, `#weakest-pillar`, `#cmd-decision` |
| `design/prototype/rts_game.js` | Phase state (`muster`/`deal`, `data-phase`), verbs + `command()` muster gate + decision records carrying `verb`/`reason`, ambushes at stored levels, `honestStateOf` (one computation, four surfaces), protected-edit overlay (standing user decision takes the action slot, computed proposal kept as `data-proposal`), weakest-pillar rule (declared, pillars 3–5 only, incomparable pillars named), `setFixture` no longer wipes decisions/journal/watchlist, roster re-render keeps focus, territory Enter/Shift+Enter |
| `design/prototype/rts_atlas.js` | Label builders exported (`territoryLabel`/`nodeLabel` — one implementation, reused) |
| `design/prototype/rts_app.css` / `rts_tokens.css` | Mechanics section (muster, scarcity, verbbar, discard menu, `hs-*` looks); three new verified contrast pairs (`text-secondary|text-muted|action` on `ink-deep`); no raw hex anywhere |
| `tools/verify_rts_game.cjs` | 107 pre-existing checks untouched + 22 new (`muster.*`, `verbs.*`, `scarcity.*`, `night.*`, `honest.*`, `decision.*` via the overlay). The scripted-night section is keyboard-only by construction and uses a fresh `goto` (not reload) because the hash is the route state |
| `design/apply_v1_absorption_game_mechanics.py` | 9 legacy_absorption rows (G47→V13, G61→V13/V26, G4→V16, G5/G6/G7/G8/G10/G20→V26) + LEGACY source tags on V13/V16/V26 |
| `design/build_graph_v2.json` / `BUILD_GRAPH_V2.md` | Board is generated — never hand-edit the MD; change the JSON and run `py design/build_graph.py --sync` |
| `design/V00A_RTS_OWNER_DECISION.md`, `V00B_ROUTES_DISCLOSURE_FREEZE.md`, `V00B_CLOSURE_2026-09-19.md` | REOPENED / superseded-in-part banners — read before trusting either V00B doc for the turn model |
| `design/REPORT_V00A_REEXEC_20260919.md` | Clause→test map for 7–11 + defects found + limitations |

## 4. The queue after the gate

`py design/build_graph.py --pick` is the only queue. Expected order once V00A re-closes:
V00B → V00C → V00D → V00E, then V04 (deps V00B+V00C) unlocks.

- **V00B (reopened, 1 new clause).** Reconcile `V00B_ROUTES_DISCLOSURE_FREEZE.md` with clause 5:
  the two-phase turn and the card lifecycle (hand, reserve pile, resolved, crumbled) as
  first-class state. The Muster/Deal phase model already exists in the prototype (this round);
  what V00B still owes is the *frozen written contract* (amend the freeze doc with an explicit
  amendment section — do not diverge quietly) and the lifecycle state model (reserve pile
  persistence across turns is only partially modelled: `state.watched` today, no per-card
  stage). Assert with checks.
- **V00C (8 clauses).** Clauses 1–5 have substantial carried-in work already in the tree from
  this session (decision overlay, weakest pillar, activity-proxy label at the ACCUM bar,
  per-component contract groundwork) but **no freeze document and no dedicated harness section
  yet**; clause 4's per-component named fixtures were scaffolded only as far as the honest-state
  surfaces. Clauses 6–8 (verb primacy freeze, the card as selection checklist with trigger/stop
  in % and ADR, keyword chips with glossary, cracked cards under the G47 ADR-ceiling gate) are
  NOT implemented. Note the deliberate tension to resolve in the freeze: clause 1 still names
  the command panel WATCH/ACT/SKIP while clause 6 makes Play/Hold/Discard primary — the
  shipped resolution (game verbs primary, W/A/S the record layer, one `command()` path) is the
  recommended reading to freeze.
- **V00D** (schema/versioning contracts) and **V00E** (mechanic rubric, honest-state contract,
  playtest protocol) are untouched — nothing exists beyond their acceptance text.
- **V96** stays PARKED. Supply, heat, fills source and veteran start have NO defaults in the
  code; do not add any.

## 5. Traps already paid for (the guards are in the harness — do not weaken them)

- **Reload is not a fresh boot**: the hash is the route state, so a reload re-enters the last
  route. The scripted night uses `page.goto(PAGE)`. Any new end-to-end check must do the same.
- **`setFixture` used to erase user decisions** — the exact overwrite the protected-edit
  contract forbids. Fixed; `decision.*`/`night.*` checks catch a regression.
- **Roster re-renders dropped keyboard focus**, breaking hand-walking; `renderStack` restores
  focus to the same card. If you touch roster rendering, re-run `verbs.discard_hold_play_resolve_the_hand_keyboard_only`.
- **`display` beats `[hidden]`** — any new overlay needs an explicit `.x[hidden] { display:none }`
  (the discard menu inherits `.radial[hidden]`).
- **Atlas DOM is not rebuilt on fixture changes** (the structural key covers geometry only), so
  the honest-state attributes on map nodes are written in `renderMap`, not in the atlas. One writer.
- **className accumulation**: `renderDossier`/`renderInspector` reset `className` before adding
  `hs-*`; preserve that if you touch those renderers.
- **The discard menu owns the keyboard while open** — the document keydown returns early so no
  verb fires underneath it.
- Contrast: only render text whose fg/bg pair is in the `CONTRAST-PAIRS` block of
  `rts_tokens.css`, or add the pair and keep ≥4.5. `--absent` on `--ink-deep` is ~3.8:1 — do not
  use it for text on the command bar.

## 6. Known flaky check — report, never fix by weakening

`anim.native_tween_within_frame_budget` (pre-existing V00A budget `max_frames_over_33ms: 0`)
fails intermittently on this machine: 2 of 5 full runs during this round (worst frame
33.3–36.1 ms), same rate the V00B record measured. It was NOT counted as passing, the budget
was not touched, and the runs are logged in `REPORT_V00A_REEXEC_20260919.md` §3. Re-run before
concluding anything; report failures as failures.

## 7. Standing constraints (violations are blockers)

1. No fabricated values: a missing value renders `—` with a reason (`data-reason`); unknowns say
   `unknown`. Scarcity values are em-dashes until V96 — there is no code path that substitutes a
   number, keep it that way.
2. Pillar 6 renders UNAVAILABLE; no quantity anywhere on any surface.
3. COIL/ACCUM/THRUST keep their `FIXTURE` labels at every point of display; ACCUM additionally
   carries the activity-proxy line ("a proxy for participation, not institutional intent").
4. The frozen cohort is survivorship-shaped; never present it as evidence of opportunity.
5. Offline self-containment: zero network requests (the harness asserts it), no new dependency,
   no CDN, vendored runtimes only.
6. Token layer is the single source of truth; no raw hex in `rts_app.css`; terrain tiers and
   proxy formulas come from the payload, never re-derived in JS; one implementation per
   computation — delete what you replace.
7. Do not edit `design/archive/`; do not hand-edit `rts_data.js` (regenerate with
   `py tools/build_rts_data.py`); do not hand-edit `BUILD_GRAPH_V2.md` (use `--sync`).
8. No `--mark` on V00A (or anything downstream of it) without the owner's fresh gate recorded in
   `V00A_RTS_OWNER_DECISION.md`. Do not terminate ports 8181/4173.
9. Work log every completed task: append one JSON record to `design/MODEL_WORK_LOG.jsonl`
   (append-only), key `attribution_id`, real `completed_at` in `+05:30`, your real model id +
   `host_tool` + `identity_basis`, exact `files`, honest `notes_limitations`, and a
   `completion_report` pointing at a real file containing the matching `Attribution-ID:` line.
   The round trip is checked, not assumed.
10. The 107 pre-existing harness checks are a floor: all must stay green; new behaviour adds
    checks. Do not delete or weaken a check to make a change pass.

## 8. Open items deliberately not done (named, so they are not mistaken for omissions)

- Ambush **outcomes**: the next session renders "resolution unavailable: no fill ladder is wired
  (V06/V16)". Clause 10 is satisfied honestly; the resolver is V16's, on the V06 fill ladder.
- Human timing runs (60 s beginner / 15 s pro) remain unmeasured.
- Stance, fog regrowth, units-in-the-field and status effects are honest-empty surfaces; their
  mechanics belong to V14/V15/V16.
- The card checklist / cracked card (V00C clauses 7–8) and the verb-primacy freeze (V00C
  clause 6) are unbuilt.
- Per-component named fixture exhibition (V00C clause 4) is groundwork only.
- D3 brushing/zoom, vendored fonts, point-in-time universe — unchanged from the previous
  handoff's list (`HANDOFF_RTS_GAME_LAYER_2026-09-19.md` §6).

## 9. Definition of done for the next wave

1. The owner's fresh APPROVED/REJECTED recorded in `V00A_RTS_OWNER_DECISION.md`; V00A marked
   accordingly; `--pick` returns V00B.
2. Each picked node's acceptance satisfied clause by clause, each clause mapped to a test or a
   written artefact, with the freeze documents amended explicitly (never silently diverged).
3. `py tools/build_rts_data.py && node tools/verify_rts_game.cjs && node tools/verify_rts_states.cjs`
   green from a clean state, with the flake reported honestly per §6.
4. One work-log record per node touched, round trip verified.
5. Every unsatisfied clause named in `notes_limitations` — an honest partial beats a false
   complete.
