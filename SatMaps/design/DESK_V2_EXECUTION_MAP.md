# Desk v2 — Execution Map (node → files, parallelism, review gates)

Attribution-ID: attr-satmaps-desk-v2-execution-map-20260921-217

Generated alongside the graph amendment (`design/apply_desk_v2_graph.py`, attr `-214`). The picker
(`python design/build_graph.py --pick`) sorts actionable TODO nodes **ascending by (priority, id)** —
the v2 subtree is pinned to priorities 21–36 so it runs in the intended order ahead of the older V31
backlog (70).

## Queue (priority → node → files owned)

| pri | node | files owned (ONE writer per file) | verify command (exit 0) |
|---|---|---|---|
| 21 | PRESENTATION_ADAPTER | `design/desk_v2/{desk_v2.html,desk_v2.css,desk_v2.js}`, `adapters/*.js`, `views/shell.js`, `tools/build_desk_v2.cjs`, `tests/{test_v2_structure,test_desk_presentation_state,test_v2_payload_parity}.cjs` | 3 tests + `node tools/build_desk_v2.cjs --twice` |
| 22 | V2_INTERFACES | `design/desk_v2/INTERFACES.md`, this file (map) | doc review |
| 23 | EOD_SHELL_SOURCE_STRIP | `views/shell.js`, `desk_v2.css` block `shell` | `node design/desk_v2/tests/test_v2_structure.cjs` |
| 24 | HEAT_FLAT_HERO ‖ | `views/heat_hero.js`, `desk_v2.css` block `heat` | `node design/desk_v2/tests/test_theme_heat_semantics.cjs` (flat subset) |
| 25 | CANDIDATE_WORKSPACE ‖ | `views/candidate.js`, `design/desk_v2/modules/chart.js`, `desk_v2.css` block `candidate` | `node design/desk_v2/tests/test_v2_e2e.cjs` (candidate subset) |
| 26 | EOD_THEME_HERO (umbrella) | — | children green + capture review |
| 27 | SELECTION_FABRIC | `desk_v2.js` (store wiring only), `desk_v2.css` block `selection` | `node design/desk_v2/tests/test_desk_presentation_state.cjs` |
| 28 | ANALYTICS_REDUCERS ‖ | `adapters/metrics_reducers.js`, `tests/test_metrics_reducers.cjs` | `node design/desk_v2/tests/test_metrics_reducers.cjs` |
| 29 | QUADRANT_SEMANTICS ‖ | `views/quadrant.js`, `tests/test_quadrant_semantics.cjs` | `node design/desk_v2/tests/test_quadrant_semantics.cjs` |
| 30 | THEME_HEAT_SEMANTICS | `views/heat_hero.js` (lenses/cards/detectors), `desk_v2.css` block `heat` | `node design/desk_v2/tests/test_theme_heat_semantics.cjs` |
| 31 | MONITOR_VIEW ‖ | `views/monitor.js` | `node design/desk_v2/tests/test_v2_e2e.cjs` (monitor subset) |
| 32 | REVIEW_JOURNAL_LIBRARY ‖ | `views/review.js`, `views/journal.js` | e2e subset |
| 33 | PRACTICE_PIT_BUNDLE | `tools/build_practice_pit_bundle.py`, `tools/verify_practice_pit_bundle.py`, `design/data/practice_pit_bundle.json`, `design/data/practice_bundle_manifest.json` | `python tools/verify_practice_pit_bundle.py` |
| 34 | PRACTICE_VIEW | `views/practice.js`, `tests/test_practice_pit.cjs` | `node design/desk_v2/tests/test_practice_pit.cjs` |
| 35 | PRACTICE_PIT (umbrella) | — | children green + capture review |
| 36 | HUMAN_USABILITY | `design/desk_v2/reviews/human_protocol/` | V00E protocol run; UNVERIFIED until participants |

## Rules

1. **One writer per file.** Two nodes may run in parallel only when their file sets are disjoint
   (‖ marks the sanctioned pairs: 24‖25, 28‖29, 31‖32). Two agents never touch `desk_v2.js` or the
   same css block simultaneously.
2. **CSS rules-block convention** in `desk_v2.css`:
   `/* BLOCK: shell */ … /* BLOCK: heat */ … /* BLOCK: candidate */ … /* BLOCK: selection */`.
   A node appends/changes rules only inside its named block.
3. **Interface changes** go through `design/desk_v2/INTERFACES.md` first (V2_INTERFACES node owns it).
4. **Design-review gate (orchestrator):** after each UI node's code gates pass, the orchestrator runs
   `node tools/capture_desk_v2.cjs <node-id>` and grades every capture against
   `design/DESIGN_REVIEW_DESK_V2.md`; findings are appended to `design/DESIGN_REVIEW_LOG_DESK_V2.md`
   with severity. A node closes only with no BLOCKER/MAJOR open. Tests green ≠ accepted.
5. **Delegation template** — every agent brief for a node must carry: (a) the node id + verbatim
   acceptance from `design/build_graph_v2.json`; (b) the file-ownership list above + "do not touch
   any other file"; (c) the verify command to run before reporting; (d) house rules: RED-first,
   plain foreground runs (`node x.cjs < /dev/null`), no legacy presentation imports, zero
   fabrication, deterministic build; (e) "run `node tools/capture_desk_v2.cjs <node-id>` at the end
   and leave the images for the orchestrator review; declare every deviation."
6. The legacy artifact (`design/build/desk.html`) stays frozen; it is rollback-only, never
   co-rendered.
