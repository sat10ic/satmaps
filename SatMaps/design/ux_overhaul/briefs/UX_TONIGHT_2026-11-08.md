# UX overhaul brief 1 — TONIGHT (and HOLDINGS, same component)

Repository: `C:/Users/satta/Downloads/koreanguy/SatMaps` (Windows). Web app in `web/` (React + Vite + TypeScript). A dev server is already running at `http://127.0.0.1:5197/` with hot reload: never stop, restart or start another one; never touch ports 8181, 4173, 5198. Python: `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`. Node/npx on PATH. Work yourself; do not ask questions; if something is impossible, do everything else and state exactly what was not done and why. No `git add/commit/push`. Never open `.env`, tokens or credentials. Keep each command under 600 MB RAM.

## Read first (in this order)
1. `design/ux_overhaul/UI_OVERHAUL_SPEC_2026-11-08.md` — the lens (§1), non-negotiables (§2), vocabulary map (§3), process and done-test (§4), TONIGHT wireframe (§5.1).
2. `design/ux_overhaul/DATAPOINT_INVENTORY_2026-11-08.md` section 1 (lines 56–164): every datapoint on TONIGHT with its source and file:line. **Every row keeps a place** (table below).
3. `design/screens/snapshot_2026-11-08/01_tonight.png` and `11_holdings.png` — the before.
4. `tools/ux_overhaul/README.md` and `check_screen.cjs` — the checker you run every round.

## The owner's words (the bar)
"data depth datapoints should not be wiped off.. everything needs to be just visualized better, for me (a beginner trader), to understand everything without having to struggle with the technicals... especially the Quant and advanced analytics."

## What to build

### A. Two shared pieces (used by every later screen; build them here)
1. `web/src/lib/plain.ts` — the vocabulary map from spec §3 as data: `plain(term) -> { body: string, hover: string }` plus helpers `verdictWord(evidenceWord)` mapping ledger verdicts (PROVEN, PROMISING-IN-STATE, WEAK-IN-STATE, UNPROVEN, INSUFFICIENT-N, CONTRADICTED, ATTENTION-ONLY, NOT YET PROVEN, UNDER_TEST, UNTESTED, STUDIED NOT LIVE, FAILED…) to the fixed set **Proven / Working so far / Being tested / Not working now / Watch only / Failed the test / Not enough proof yet**, `moodWord(routerState)` (CHOPPY→"choppy, be selective", TRENDING→"trending", EXPANDING→"expanding", RECOVERING/RECOVERY→"recovering", STRIKE→"strike day: the market is pushing", FLUSH→"washout day"), `sizeWord(multiplier)` (1→"Full size tonight", 0.5→"Half size tonight", 0.25→"Quarter size tonight", 0→"No new buys tonight"), `stateSentence(marketState)` producing e.g. "Market is recovering: 9 days since the washout, more stocks rising." from the existing `marketHead` / regime fields. Unit tests in `web/src/lib/plain.test.ts` (vitest) for every mapping and for unknown terms (returns the term unchanged in body, empty hover).
2. `web/src/components/HoverTerm.tsx` — renders body text with a hover card (`role="tooltip"`, class `hover-card`, keyboard-focusable) carrying the technical term and number. The checker ignores `.hover-card` content; that is where the jargon lives.
3. `HonestyLine.tsx` (shared chrome): body becomes one 13 px sentence: "<What this screen is>. <What to do here>. Data as of <session date> close." The current pieces (Producing status, N names, file names, built time, older inputs, decision-record note) move into its hover card and into a `<details>` labelled "Data behind this screen". Stale/failed states still show in body as plain words ("Data is from 5 Nov; last night's build did not run."). This applies to all screens automatically.

### B. TONIGHT step 1 (WEATHER) — the hero
- Hero sentence 24 px: `stateSentence(...)` (plain words; the router/regime ids go to hover). Next line 18 px: `sizeWord(sizeMultiplier)` with the brake reason in hover.
- ONE state visual (`StateCard.tsx`, new, reusable): a horizontal breadth strip 0–100 with the 40 and 60 marks, today's dot at breadthPct and the word (weak / mixed / strong), plus the existing 10-session phase ticks underneath (same data, same SVG logic from TonightView.tsx:67-78), plus the phase word row (words become "sell-off · bounce · recovering · normal", hover keeps the older labels FLUSH/STRIKE/RECOVERY). The dial gauge (TonightView.tsx:53-65) is replaced by this strip: same number, one visual. Keep the gauge component file but unmount it here (it moves to LAB › Retired later; note it in your report).
- The sentence "Tonight: only names with unusual buying are worth a look." at 16 px body.
- Lanes table (DecisionStrip.tsx): columns **Lane · Tonight · Status · Names**. Lane label through a label map (IPO shallow-narrow base → "New listings resting in a tight base"; EP gap 8-12% → "Jumped 8–12% on results"; Pullback reclaim (21/50 MA) → "Strong stocks that pulled back and recovered"; Washout dip → "Washout dip"; Presence / unusual buying → "Unusual buying"). Status = `verdictWord(evidence_word)` rendered as a word pill; its hover card = the full current evidence string (evidence_word + evidence_number + state_used, e.g. "PROMISING-IN-STATE (+0.68 ADR vs random at D20 (n 183)) (chop)") rewritten as a sentence per spec §3 **plus** the raw string. Action column words: WATCH→Watch, PILOT 0.25×→Small test size, STAND ASIDE→Stand aside, WATCH LIST→Watch only; names stay as buttons.
- Collapsed `<details>` drawers under the table, in this order: **Why this state** (decision_strip sentence.header, numbers, implication, the "why" evidence list, the context link, the forward-paper line), **Engine tonight** (the teacher bars from PeLinks.tsx:97-113 unchanged, caption "setups fired tonight · being tested"), **Market in detail** (link to #market).
- The top banner `EngineStateLineLive` (TonightScreen.tsx:55) duplicates the hero on this screen: render it only when the active step is not WEATHER, and render it through `stateSentence` + `sizeWord` (plain) when shown.
- Remove the phrase "Legacy dip-buy timeline · inferred from last flush" from body; the 10-tick history keeps its caption "last 10 sessions" and the old phrase goes into its hover.

### C. Steps 2–5 (UNUSUAL, MY LIST, HOLDINGS, DONE) — voice only, same data
- Badge "EXPERIMENTAL"/"SUPPORTED" → verdict word via `verdictWord` ("Being tested" / "Proven"); hindcast sentence stays.
- Row reasons: tier words PRESENT → "big buyers present", IGNITED n% → "big buyers and price moving (+n%)", BUILDING → "building"; micro-tell names (late lift, absorbed a washout, distribution streak, quiet coil, pocket pivot) stay as the plain phrases they already are; "THIN"/"FAR" risk words → "thin volume" / "far from the stop". Exception bar stays; its hover becomes "N of 10 signs are on today, each measured against this stock's own normal" + the per-sign list (raw z kept).
- Row hover (lib/presence.ts:129-144) keeps everything incl. "-0.07R (1,511 trades)" but prefixed by the plain sentence "Buying above yesterday's high lost ₹0.07 per ₹1 risked over 1,511 trades; size 0."
- "+N more (COMMAND)" → "+N more on the Unusual screen".
- HOLDINGS: "Entered in EXPANDING · now CHOPPY → tighter exit applies" → "Bought when the market was expanding; now it is choppy, so the exit is tighter." via `moodWord`; sizing "N sh · bound by ADTV" → "N shares (limited by daily volume)" with the survival ladder in hover; "Exit plan not built yet (exit_policy missing in positions_copilot.json)" → "Exit plan not built yet." with the file note in hover; "F&O ban: not served yet" → "F&O ban list: not tracked yet" (hover keeps the feed path); exit-policy "router"/"legacy rule" words → mood words / "older rule".
- DONE: unchanged except font sizes.

### D. Typography and layout
- Body ≥ 13 px, captions ≥ 12 px, hero 24 px, action 18 px; mono only for numbers, symbols and labels, never for sentences. Keep the newsprint palette and Electric Blue only on elements carrying `data-act`. The masthead brand and the active nav tab are allowed blue (identity).
- Everything must fit 1600×1000 without scrolling for steps 1–5 (drawers collapsed). At 390 wide: no horizontal overflow (spine stacks above the panel).

## Ledger: where every TONIGHT datapoint goes (fill the right column in your report; "missing" is a failure)

| inventory id(s) | new place |
|---|---|
| TN.spine.* , TN.count.trades | unchanged (rail), fonts ≥ 13 px |
| TN.head.title / TN.head.of | unchanged words, 16 px |
| TN.ans (all steps) | unchanged data; weather variant = `stateSentence` |
| TN.footer.keys / next | unchanged |
| TN.W.gauge (+ .none) | number → StateCard strip dot + word; gauge unmounted (file kept) |
| TN.W.breadthLine | StateCard word + hover with the 40/60 thresholds |
| TN.W.phase.strip | StateCard phase word row (plain words, hover = older labels) |
| TN.W.legacy.label | hover of the 10-tick history |
| TN.W.phase.hist | StateCard ticks (unchanged SVG + dates hover) |
| TN.W.brake | action line `sizeWord` + hover reason |
| TN.W.tonight | 16 px body sentence |
| TN.W.engine | drawer "Engine tonight" (unchanged bars) |
| TN.W.decision (sentence header/numbers/implication/why/context/forward paper) | drawer "Why this state" (all text kept) |
| TN.W.decision lanes table | main table, plain lane names, verdict word pill + hover with the full evidence string |
| TN.W.E1 | unchanged calm line, plain words |
| TN.U.hind / E2 / E3 | plain words, same data |
| TN.U.rows / cells / hover / more | plain words per §C, same data and hovers |
| TN.L.* | unchanged data; "reference only until the edge is proven" stays in hover |
| TN.H.* | per §C; every value kept |
| TN.D.* | unchanged |
| TN.hon | HonestyLine rewrite (shared) |
| TN.engine.line | hidden on step 1; plain elsewhere |
| TN.mast.* / TN.overlay | unchanged |

## Loop (every round)
1. Build; the dev server hot-reloads.
2. `node tools/ux_overhaul/check_screen.cjs tonight --round N` and `node tools/ux_overhaul/check_screen.cjs holdings --round N`. Read the table. Targets: fitsOneViewport PASS; jargonHits 0 (list any residual hit with a one-line justification, e.g. a plain English word the regex over-matches); toggles 0; stamps 0; min font ≥ 12 px and count<13px only for mono labels; blueOutsideAct 0 after you add a whitelist for `.mast` brand and the active nav tab inside the checker (allowed edit); overflow390 real offenders 0 (explain the clipped-by-design ones); duplicates 0.
3. Look at `design/screens/overhaul/tonight/rN_1600.png` yourself against spec §5.1 element by element; fix; repeat. Also `rN_390.png`.
4. `cd web && npx tsc --noEmit` (save output to `design/agent_briefs/_ux_tonight_tsc.txt`) and `npx vitest run src/lib/plain.test.ts src/views/tonight` (save to `_ux_tonight_vitest.txt`). Both must pass; do not change unrelated tests.

## Report (write `design/ux_overhaul/briefs/_UX_TONIGHT_report.md`)
Final checker tables for tonight and holdings; the ledger above with the right column confirmed per row (quote the file:line that now renders it); the list of files touched; residual jargon hits with justification; what was not done. Append one line to `design/MODEL_WORK_LOG.jsonl` with id `attr-satmaps-ux-tonight-20261108-001`, your real model name, and an honest deliverable sentence.


VISUAL STANDARD (8 Nov 18:50, binding): design/ux_overhaul/VISUAL_STANDARD_2026-11-08.md: text budget per face (textDensity <= 180 words), a visual per panel chosen by chart form, minimum visualsOnFace, the per-screen additions table, clutter removals; a round that lowers visuals on the face is rejected.
