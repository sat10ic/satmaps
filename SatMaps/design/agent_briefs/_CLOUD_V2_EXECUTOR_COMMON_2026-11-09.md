# Cloud v2 executor — common brief (9 Nov 2026)

You are the Opus executor for ONE screen of the SatMaps UI/UX overhaul v2. The cloud orchestrator gates your work from your captures, so the picture has to answer the screen's question in three seconds without reading a sentence. Five other executors are building other screens in this same working tree at the same time.

## Goal
Design and build the v2 grammar pass for your screen: brief first, then code, then proof. The owner's complaint that drives this: earlier rounds "rotated around the same screens with tweaks" and swapped visuals for sentences. He wants a real redesign in the existing brutalist identity (newsprint + Electric Blue; palette stays, grammar changes), readable by a beginner, with no datapoint removed.

## Read first (in this order; read line ranges, not whole large files)
1. `design/SESSION_HANDOFF_2026-11-08.md` (§1, §3)
2. `design/ux_overhaul/OVERHAUL_V2_DIRECTION_2026-11-08.md`, `VISUAL_STANDARD_2026-11-08.md` (both amendments), `COHERENCE_ADDENDUM_2026-11-08.md`
3. House style: `design/screens/overhaul/tonight/v2_r4_1600.png`, `web/src/views/tonight/TonightV2.tsx`, `tonight-v2.css`; its brief `design/ux_overhaul/briefs/V2_TONIGHT_2026-11.md` and report `design/agent_briefs/_V2_TONIGHT_report.md` are the template for yours. One more accepted v2 for a second reference: `_V2_COMMAND_report.md` or `_V2_MAP_report.md`.
4. Your screen's v1 brief and report (`design/ux_overhaul/briefs/UX_<SCREEN>*.md`, `design/agent_briefs/_UX_<SCREEN>*report.md`), its latest capture in `design/screens/overhaul/<screen>/`, and its rows in `design/ux_overhaul/DATAPOINT_INVENTORY_2026-11-08.md`.
5. `tools/ux_overhaul/README.md` (checker usage).

## Deliverables
1. `design/ux_overhaul/briefs/V2_<SCREEN>_2026-11.md`: the one question the screen answers; kill list of v1 grammar with file:line (black bars, chip rows, number tables, stamps, toggles); replacement encoding per block chosen by the question (small multiples = which of N; ranked bars = who is highest; band/strip = unusual vs normal; river/line = how is it changing; heat strip = many groups over time); ASCII wireframe at 1600x1000 and the 390 stacking order; datapoint ledger (every v1 datapoint -> face, hover, drawer, or LAB > Retired; nothing dropped); element manifest; word budget per block; three-second gate question.
2. The build, exactly to that brief, including the 40 px `StateRibbon` band under the masthead (two-tier headline from `decision_strip.json`: small/mid effective state and large-cap state) and scope words on every list: "in this state · last N sessions" with a one-click "all states" where the payload has per-mood data; otherwise the list stays pooled and prints "all states (no per-mood data yet)". Never hide rows, never invent per-mood numbers.
3. `tools/ux_overhaul/verify_<screen>.cjs` from the element manifest (extend the existing one if present).
4. Captures: before = `design/screens/overhaul/<screen>/v2_r0_1600.png` and `_390.png` (take them before editing; never overwrite any existing file), after = `v2_r<N>_1600.png` and `_390.png` per round.
5. Report `design/agent_briefs/_V2_<SCREEN>_report.md`: what the capture answers in three seconds (written from the picture before re-reading its text), kill list applied, datapoint ledger result (count in = count out), visuals-on-face before/after, word count per face, checker and verify output, tests run, every "ASK LOCAL" payload need, anything not done and why.

## Rules that the owner has already enforced (violations are rejected)
- Nothing removed: no screen, panel, datapoint. Duplicates go to a drawer or LAB > Retired (see `RetiredTonightViews.tsx` for the pattern).
- <=180 words per face (chart data labels excluded); visuals on face never decrease versus v1; no grid of words; one hero per block; 390 re-flows, never scales below legibility; fits one 1600x1000 viewport unless the brief justifies scroll.
- Tool screens show a verdict word + one plain sentence. Evidence words (PROVEN / PROMISING / UNTESTED / CONTRADICTED) appear only in LAB and hovers. "Not enough proof yet" when n < 20. Verdict words carry the mood (`web/src/lib/plain.ts verdictWord`). Plain words first, jargon behind hover; explainer <= 1 line / 3 terms.
- Blue only on ACT (`src/theme/bluelaw.test.ts`; blue rules live in `theme/act.css` under `[data-act="1"]`).
- Do not change sizing, ranking, rules or any number's definition. Display only. If a rule looks wrong, write it in the report.
- Data is read-only: do not edit `web/public/data`, `web/tools`, `tools/` (except `tools/ux_overhaul/verify_<screen>.cjs`), `design/data`. Do not run scrapers, the nightly or feed builders. A missing payload field = an "ASK LOCAL" line in your report plus the honest fallback on screen.
- Every number on screen must come from a payload field you can name. If you cannot point to the field, it does not go on the screen.

## Working in a shared tree (five other executors are live)
- Edit only your screen's folder under `web/src/views/<screen>/`, your brief, report, captures and verify script. New components go inside your screen's folder.
- Shared files (`App.tsx`, `web/src/lib/*`, `web/src/components/*`, `app.css`, `skin.css`, `theme/*`, `check_screen.cjs`): read freely; change only by a small additive Edit when unavoidable, and list each such edit in your report. Never rewrite or reformat them.
- Do not run any git command that changes state (no add, commit, stash, checkout, reset). The orchestrator commits.
- Do not write `TASKS.md`, `MODEL_WORK_LOG.jsonl`, `UI_OVERHAUL_SPEC_2026-11-08.md` or `build_graph_v2.json`; the orchestrator writes the ledgers from your report.
- Use only your assigned dev-server port: `cd web && npx vite --port <PORT> --strictPort`, and pass `--base http://127.0.0.1:<PORT>` to the checker. Stop only the server you started. `npm install` is already done.
- Playwright and Chromium are pre-installed; do not install them. Screenshots at deviceScaleFactor 1 for your own checks.

## Verification (every round)
- `cd web && npx tsc --noEmit` = 0. If an error is in another screen's folder, it is another executor mid-edit: note it, do not fix it, re-run later.
- `npx vitest run src/views/<screen> src/theme` green, then the full `npx vitest run` once at the end. Known baseline failure you must not touch: `src/views/lab/lab_provenance.test.ts` (source file `design/data/pa_dials/phaseb/selection.json` is not in the cloud snapshot). Never skip, delete or weaken a test.
- `node tools/ux_overhaul/check_screen.cjs <route> --round <N> --base http://127.0.0.1:<PORT>` clean, and your `verify_<screen>.cjs` passing. Note the checker writes `r<N>_*` files: pick a round number above the highest existing one in your screen's folder so nothing is overwritten, and copy the results to the `v2_r<N>_*` names.
- Look at your own capture (Read the PNG) at 1600 and 390 before reporting. If you cannot name the answer from the picture in three seconds, do another round.

## Final message back
Raw facts only: files changed, rounds run, checker/verify/tsc/vitest results with counts, the three-second answer, shared-file edits, ASK LOCAL lines, and what is unfinished or unverified. Do not claim anything you did not run.
