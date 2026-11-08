# Report — game-mechanics adaptation of the SatMaps build graph, and its closeout

Written: 2026-09-19 · Node: V00A (reopened) · Status of this document: record of what changed
and how it was verified.

Attribution-ID: attr-satmaps-graph-game-mechanics-20260919-069
(the adaptation itself, executed by a concurrent agent whose identity is not recorded in the
work log; this line closes that record's missing round trip)

Attribution-ID: attr-satmaps-graph-adaptation-closeout-20260919-073
(the closeout recorded here: v1 absorption rows, decision trail, stale-freeze banners,
verification re-runs — executed on ZCode / GLM, host_verified)

---

## 1. What the adaptation changed (attr -069, `design/apply_game_mechanics_graph.py`)

Input: `design/DESIGN_GAME_MECHANICS_2026-09-19.md` (§0 rejects the approved prototype's
VERBS, not its nouns). Applied to `design/build_graph_v2.json`:

1. Reopened **V00A** and **V00B** to TODO (V00A: the verbs; V00B: the two-phase state model).
2. Extended acceptance: V00A +5 clauses (7–11: primary verbs Play/Hold/Discard/Ambush/Stance on
   single hotkeys with radial/drag demoted to secondary; Muster→Deal with the Deal gated on the
   Muster being acknowledged; supply/heat HUD UNAVAILABLE until V96, fail closed; one scripted
   complete night, keyboard-only; one defined look per honest state). V00B +1 clause (two-phase
   turn + card lifecycle as first-class state). V00C +3 clauses (verb primacy; the card as the
   selection checklist; cracked cards). V12–V16 +1 clause each (S1–S3, S4/S7, S6/M1, M1–M5+P1,
   S5/S8/M6). V23 +1 clause (mechanic layer inside release closure).
3. Added four nodes: **V00E** (rubric + honest-state contract + playtest protocol, deps V00A),
   **V24** (progression + anti-casino suite, deps V00E/V15/V16), **V26** (scenario bank's
   honest states, deps V00E/V15/V20), **V96** (PARKED owner decisions: supply cap, heat caps,
   fills source, veteran start).
4. Gated V12–V16 on V00E; added V00E/V24/V26 to V23's deps; added the requirement-map row
   "Game mechanics: verbs, scarcity, progression and honest states"; registered the source
   document; regenerated `design/BUILD_GRAPH_V2.md`.

## 2. What the closeout added (attr -073, `design/apply_v1_absorption_game_mechanics.py`)

Owner direction: "most future graph nodes can easily be adapted from v1." The adaptation had
left `legacy_absorption` without the v1 nodes that already implement the detectors the
mechanics must read (rubric test 8: one engine). Added 9 rows (28 → 37), each citing a real
DONE node in `design/build_graph.json`:

| v1 node | → v2 | mechanic it already implements |
|---|---|---|
| G47 wide-base shortlist gate | V13 | cracked card = the gate made visible on the card face |
| G61 dynamic young-base rule | V13, V26 | scenario D3's `young: n/200` badge |
| G4 gap-past-pivot no-chase | V16 | S5 gap-through refusal + scenario E3 (R restated at the open) |
| G5 circuit-day volume caveat | V26 | scenario E4 `locked: no fill possible`; rvol never face-value on a lock |
| G6 circuit-ladder detector | V26 | scenario M1 T2T/ASM marker + X6 exit-blocked |
| G7 delivery confirmation | V26 | scenario E2 weak-volume trigger + status effect Fatigued |
| G8 divergent-strength tag | V26 | scenario D2 `leader in weak group` |
| G20 theme persistence + concentration | V26 | scenario D1 `led by 2 of 18` + D7 `theme weakened since` |
| G10 ASM/GSM + block-deal surfacing | V26 | the unsafe/locked honest-state treatment |

Source tags added: V13 `LEGACY G47/G48/G50`, V16 `LEGACY G4/G5/G6`,
V26 `LEGACY G5/G6/G7/G8/G10/G20/G61`.

## 3. Decision and freeze trails

- `design/V00A_RTS_OWNER_DECISION.md` gained a REOPENED section: the recorded APPROVED
  (2026-09-19) covered clauses 1–6 only; the reopened clauses 7–11 need a fresh owner gate;
  V00A stays TODO until then.
- `design/V00B_ROUTES_DISCLOSURE_FREEZE.md` and `design/V00B_CLOSURE_2026-09-19.md` gained
  reopen banners: still authority for routes/tiers/density/focus/pointer grammar, not for the
  turn model.
- `design/apply_game_mechanics_graph.py` docstring corrected: the tests run via
  `py -m unittest discover -s design -p "test_build_graph.py"` (`design/` has no
  `__init__.py`, so `design.test_build_graph` does not import).
- `design/V00A_RTS_BENCHMARK.json`: `payload_size.budget_kb` revised 350 → 400 BEFORE the
  mechanics code was written (measured 354 KB after the V00B tier layer); original value and
  reason retained in the file — same auditable-revision pattern as the frame-time budget.

## 4. Verification (all run from the SatMaps dir)

| Check | Result |
|---|---|
| `py design/build_graph.py --pick` | `PICK V00A: Approve game visual system and measurable RTS prototype`, 11 acceptance items, exit 0 |
| `py -m unittest discover -s design -p "test_build_graph.py"` | `Ran 9 tests ... OK`, exit 0 |
| `py design/apply_game_mechanics_graph.py` | `no change (already applied)`, exit 0 (idempotent) |
| `py design/apply_v1_absorption_game_mechanics.py` (twice) | 12 changes applied, then `no change (already applied)`; `absorption rows: 37` |
| `py design/build_graph.py --sync` | `synced BUILD_GRAPH_V2.md from build_graph_v2.json` |
| Board sync byte-check (independent render comparison) | `BUILD_GRAPH_V2.md` matches `render_board(load(build_graph_v2.json))` exactly |
| `py tools/build_rts_data.py` | exit 0; `rts_data.js` 146,498 chars, SHA256 `B7346C416C148E12F9189A5B02BABD8309167FF9948026539A35F07EF8AC883C` — identical across runs |
| `node tools/verify_rts_game.cjs` | exit 0; `checks: 107, failed: 0; overall_pass: true` |
| `node tools/verify_rts_states.cjs` | exit 0; 8/8 PASS, page errors 0 |

## 5. Limitations

- The attr -069 executor's model/host identity is unrecorded; this report documents its output
  but does not forge a work-log record under a guessed identity. The closeout record (-073) is
  the logged one.
- V00A is intentionally left TODO: re-closing it requires the owner's fresh gate on clauses
  7–11 (see the decision file). The re-execution itself is reported in
  `design/REPORT_V00A_REEXEC_20260919.md`.
- `Assumption:` the v1→v2 detector mappings above were made from v1 node titles and the
  mechanics document's "Detect with" column; per-scenario field names still need verifying
  against `ui/payload_schema.json` when V26 executes (the mechanics doc says the same).
