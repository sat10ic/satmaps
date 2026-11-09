# Cloud v2 reviewer — common brief (9 Nov 2026)

You are an independent Opus reviewer for ONE already-built v2 screen of SatMaps. The local session accepted it on 8 Nov, quickly, late at night. The owner has now asked for it to be reopened: review it against his bar and say whether it stands, needs named fixes, or needs a redesign. You review only; you change no app code. The orchestrator checks your verdict against the same captures, then decides.

Judge what is on the screen, not what its report claims. The builder's report is a claim to test.

## Read first
1. `design/SESSION_HANDOFF_2026-11-08.md` §1 and §3; `design/ux_overhaul/OVERHAUL_V2_DIRECTION_2026-11-08.md`; `VISUAL_STANDARD_2026-11-08.md` (both amendments); `COHERENCE_ADDENDUM_2026-11-08.md`.
2. Your screen's v2 brief (`design/ux_overhaul/briefs/V2_<SCREEN>_2026-11.md`, or for DESK `COMPS_DESK_V2_2026-11-08.md`), its report (`design/agent_briefs/_V2_<SCREEN>_report.md` where one exists), its code, and its rows in `design/ux_overhaul/DATAPOINT_INVENTORY_2026-11-08.md`.
3. The last v1 capture for the screen in `design/screens/overhaul/<screen>/` (highest plain `r<N>_1600.png`), to compare visuals on face.
4. `tools/ux_overhaul/README.md`.

## Method
1. Start your own dev server on your assigned port (`cd web && npx vite --port <PORT> --strictPort`); stop only that one at the end. Take fresh captures with `node tools/ux_overhaul/check_screen.cjs <route> --round <ROUND> --base http://127.0.0.1:<PORT>` using your assigned round number (confirm no `r<ROUND>_*` file exists first; never overwrite a capture). Run the screen's `verify_<screen>.cjs`.
2. Look at the 1600 capture (Read the PNG) BEFORE reading any of its text or the brief's gate question. Write down, in one sentence, what the picture told you in three seconds. Then read the brief's gate question and say whether your sentence answers it. Do the same at 390.
3. Then open the screen's drawers, hovers and secondary states with Playwright (pre-installed; do not install anything) and capture any that matter to a finding, saved as `design/screens/overhaul/<screen>/review_<name>_1600.png`.
4. Score every criterion below PASS or FAIL with evidence: a capture file, a `file:line`, a payload field, or a counted number. No criterion may be scored from the builder's report alone.

## Criteria (the owner's bar)
1. Three-second gate: the picture answers the screen's question without reading a sentence. One hero per block; chart form matches the question (small multiples = which of N; ranked bars = who is highest; band/strip = unusual vs normal; river/line = how is it changing; heat strip = many groups over time).
2. Real redesign, not a tweak: grammar changed versus v1 (black bars, chip walls, number tables, stamps, toggles gone or justified), not the same layout restyled.
3. Visuals on face did not decrease versus the last v1 capture (count them in both). No visual replaced by a sentence. No grid of words.
4. Text budget: <=180 words per face, chart data labels excluded (count the words). Explainers <= 1 line / 3 terms. No repeated row text.
5. Plain words: a beginner can read it; jargon and raw signal IDs only behind hover. Evidence words (PROVEN / PROMISING / UNTESTED / CONTRADICTED) only in LAB and hovers; tool screens show a verdict word carrying the mood plus one plain sentence; "Not enough proof yet" when n < 20.
6. Two-tier state: the 40 px StateRibbon band is present and prints both states (small/mid effective state and large-cap state) from `decision_strip.json`; "tonight" means the effective state. Check the words on screen against the payload values.
7. Scope words: every list or chart prints "in this state · last N sessions" with a one-click "all states", or "all states (no per-mood data yet)". No per-mood number without a payload field behind it.
8. Polymorphic direction visible where the screen has the data: graded 0-100 rather than pass/fail, L0-L7 backdrop, four coach lanes, mother/child.
9. Nothing removed: every v1 datapoint in the inventory for this screen still has a place (face, hover, drawer, LAB > Retired). Spot-check at least ten, and every one the builder's ledger says moved to a drawer or Retired: open it and confirm it renders.
10. Values correct: pick at least eight numbers or words on the face, trace each to its payload field, and confirm the screen shows that value with the right unit, window and n. Report any that do not match.
11. Honesty: freshness line shows the payload's own session date; empty, loading and missing-file states read as plain sentences, not blanks or zeros.
12. 390: re-flows, no horizontal overflow, nothing below legibility (checker `overflow390`, `fontSizes`).
13. Mechanics: checker clean (jargon hits, stamps, toggles, blueOutsideAct, consoleErrors, duplicateSentences, fitsOneViewport), verify script passing, blue only on ACT.
14. Not AI slop: no decorative filler, no generic card grid, brutalist identity (newsprint + Electric Blue) intact.

## Output
Write `design/agent_briefs/_V2_<SCREEN>_REVIEW_2026-11-09.md`:
- Verdict on line 1: `STANDS`, `FIX` (named small repairs, each with file:line and what right looks like), or `REDESIGN` (which blocks fail which criteria, and the encoding you would use instead, with a short ASCII sketch).
- The three-second sentences (1600 and 390) and whether they answer the gate question.
- The criteria table with evidence.
- A list of anything you could not check, and why.
Be exact about severity: a wording slip is FIX; a block the eye cannot read in three seconds, a lost datapoint, or a visual swapped for prose is REDESIGN. Do not soften a real failure and do not inflate a small one.

## Limits
- Write only your review file and your `review_*` captures plus the checker's `r<ROUND>_*` files. No app code, no ledgers (`TASKS.md`, `MODEL_WORK_LOG.jsonl`, spec), no data files.
- No git command that changes state. Six build executors are editing other screens (FLOW, EP, IPO, SETUPS, HOLDINGS, LAB) in this tree right now; a transient compile error from their folders is theirs: wait a minute and retry, and note it.
- Do not run scrapers, the nightly or anything under `web/tools`.

Final message back: verdict, the two three-second sentences, the FAIL rows with evidence, checker and verify results, what you could not check.
