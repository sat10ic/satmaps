# Session handoff — 8 Nov 2026 (local Claude Code session → cloud sessions)

Written by the orchestrator (Claude Fable 5.1) at 21:50 IST for whoever continues in the cloud. Read with `.claude/memory/MEMORY.md` and `SatMaps/TASKS.md`. Markers: Certain / `Likely:` / `Assumption:` / `Unverified:`.

## 1. Where the project is (Certain)

- **Standing order (owner, 8 Nov 12:20):** UI/UX overhaul only; no datapoint wiped; everything visualised for a beginner; screenshots every round; token-lean. Later corrections the same day, all binding: coherence before re-skin; polymorphic direction must be visible (graded 0–100, verdict words with the mood, L0–L7 backdrop, four coach lanes, mother/child); explain-don't-remove explainer (EPUB delivered); 3-second gate; text budget + visual standard; owner delegated sign-off to the orchestrator ("you know what I want by now").
- **8 Nov 20:00 owner challenge:** "rotating around the same screens with tweaks… why no major overhaul… no AI slop." Answer and plan: `design/ux_overhaul/OVERHAUL_V2_DIRECTION_2026-11-08.md`. Owner said "you decide" → decisions taken: **state-driven desk + the 12 screens as drill-downs (nothing removed); palette stays, grammar changes; comps before build.**
- **Comps exist** (`design/ux_overhaul/comps/`, builder `build_comps.py`, captures `design/screens/overhaul/comps/`): desk round 4 passes the 3-second gate on the orchestrator's read (phase ribbon, lane R-bars with whiskers, candidate swarm + ranked list). Owner has seen the round-4 desk capture; no owner verdict yet. The lane-matrix comp is a word grid and violates the no-grid rule (VISUAL_STANDARD amendment 21:10); it is a LAB table, not a desk block.
- **Screens under the old (v1) briefs:** TONIGHT r19, MARKET r10, COMMAND r15, FLOW r12 signed off by the owner 14:40; IPO r19, SETUPS r13, TODAY r7, MAP r5 signed off conditionally by the orchestrator; RADAR r7 structure accepted, not signed off (visuals on face decreased). Sign-off table: `design/ux_overhaul/UI_OVERHAUL_SPEC_2026-11-08.md` ~line 130. Their follow-ups (`briefs/UX_FOLLOWUPS_A_2026-11-08.md`, items 1–16) are **paused**; honesty items (evidence cells from ledgers, windows, n) move into v2 step 3, the rest are superseded by v2 step 4.
- **Data finding from the comps:** nothing conditions ledgers or studies by mood (sunny/bumpy/stormy), so the desk's "what works here" block is empty. Brief `briefs/DATA_BY_MOOD_LEDGERS_2026-11-08.md` was dispatched to a local Haiku executor at 21:40; result lands locally first (report `design/agent_briefs/_DATA_BY_MOOD_report.md`, marker `_ladder_data_by_mood.done`). **Cloud cannot run it** (needs local data). Until the local push, the cloud copy has no `mood_calendar.json`, no `byMood`.
- **Two-tier market state is real:** `decision_strip.state` router EXPANDING (large caps sunny) vs `small_mid_state` / `effective_state` CHOPPY (small/mid, where the tool trades). Every screen must print both; "tonight" = effective state.
- **Mean reversion question (owner 19:15):** answered from ledgers: lift vs random exists, absolute R does not (W5A −0.075R CI crosses 0; live dip-buy ledger last 40 −0.33R). The hand-typed "−0.58R over 40 trades" in `design/data/evidence_cells.json` is unsupported (lane ledger 0 fills) → replaced by generated cells in the by-mood brief.
- **Muhurat 8 Nov:** special session calendar + volume masking done on the data side (`web/tools/special_sessions.py`, `design/data/special_sessions.json`); UI flag pending; 7 Nov and 8 Nov bhavcopies not ingested. Local machine task.

## 1a. Who owns what while the owner travels (binding, 8 Nov 22:05)

- **Cloud sessions own `SatMaps/web/src`** (the desk route, state band, grammar pass) plus their briefs, reports, captures and ledger lines.
- **The local session owns the data side**: `web/tools`, `tools/`, `design/data`, `web/public/data` payloads, the nightly, feeds, studies, the by-mood ledgers, comps rebuilt on fresh data. It pushes to this repo after each landed piece (payloads included) with a note appended to §5 below.
- Neither edits the other's area. A cloud session that needs a payload field asks for it in `SatMaps/TASKS.md` under "ASK LOCAL"; the local session reads that list each wave. A local change to `web/src` happens only for a payload-contract fix and is named in §5.
- Pull before starting any wave (`git pull --rebase`); the local session does the same before pushing.

## 5. Local session log (append-only; newest last)

- 8 Nov 21:40 — per-mood ledger brief dispatched locally (Haiku). Expect `web/public/data/mood_calendar.json`, `byMood` in ledgers, generated `design/data/evidence_cells.json`, `decision_strip.lanes[].by_mood`.

- 8 Nov 21:05 — by-mood round 1 landed and gated; round 2 running (FDR gate on PROMISING, tonight = effective small/mid mood, small_mid persisted in history). Payloads not pushed yet; push follows round 2 + the Muhurat nightly.
- 8 Nov 21:30 — the local session builds the DESK route itself (web/src/views/desk, components/StateRibbon.tsx) and the STOCK CARD fix (card agrees with the row that opened it) because no cloud session has started; a cloud session that starts first writes 'CLOUD ACTIVE <date>' at the top of TASKS.md and takes the next step in §2 instead (state band on all screens), never these two.
- 8 Nov 22:05 — DESK route live in the app as default landing (web/src/views/desk, components/StateRibbon.tsx), accepted; stock card r1 landed (hero agrees with row), r2 running. v2 step 2 is DONE locally; a cloud session starts at step 3 (state band on all screens using StateRibbon) after `git pull`.
- 8 Nov 22:40 — stock card r2 accepted: the card leads with the row that opened it (report card, mood verdict, distance to buy point); old 5-signal score is one grey line. By-mood round 2 landed: FDR q<=0.10 gate on PROMISING (EP bumpy -> UNTESTED), tonight_mood carries effective_mood (bumpy) and large_cap_mood (sunny), 6 Nov history row persisted with small/mid state. Next local: Muhurat nightly, then push.
- 8 Nov 22:50 — OWNER ORDER: Opus designs and codes every screen from now on ("Haiku is not up to it"). Local session dispatches one Opus executor per screen in method order (TONIGHT, MARKET first, in parallel), each writing `design/ux_overhaul/briefs/V2_<SCREEN>_2026-11.md` then building it (state band + in-state scope included). Cloud sessions pick Opus in claude.ai/code. Screen ownership ledger: the `SCREEN OWNERSHIP` block at the top of `SatMaps/TASKS.md`; claim a screen there before touching its files.

## 2. What the cloud session should do next (in order)

1. Read `.claude/memory/MEMORY.md`, this file, `design/ux_overhaul/OVERHAUL_V2_DIRECTION_2026-11-08.md`, `VISUAL_STANDARD_2026-11-08.md` (both amendments), `COHERENCE_ADDENDUM_2026-11-08.md`.
2. **v2 step 2 — build the desk (DONE locally 8 Nov 22:05; skip)** as a new route (`/desk`, default landing) in `web/src`, from the round-4 comp, reusing `web/src/lib/plain.ts`, `StateCard`, the graded strip from SETUPS r13. Block 2 reads `evidence_cells.json` / `decision_strip.lanes[].by_mood` when present, else one grey line (no grid). Every block links to its drill-down screen. Gate: 3-second test on a capture at 1600×1000 and 390, checker `tools/ux_overhaul/check_screen.cjs`, a `verify_desk.cjs`, tsc 0, vitest green, blue only on ACT (`src/theme/bluelaw.test.ts`; blue rules live in `theme/act.css` under `[data-act="1"]`).
3. **v2 step 3 — state band + in-state filtering** on all 12 screens (one pass, one checker rule: every list prints "in this state" or "all states").
4. **v2 step 4 — grammar pass** per screen in method order (TONIGHT → MARKET → COMMAND → TODAY → MAP → RADAR → FLOW → EP → IPO → SETUPS → HOLDINGS → LAB), replacing black bars / chip walls / number tables with ribbons, heat strips, dot strips, small multiples. Restore RADAR's Quiet row and third dot row. Never remove a screen, panel or datapoint; duplicates go to drawers or LAB › Retired.
5. Keep the ledgers: every finished task appends a line to `design/MODEL_WORK_LOG.jsonl`; sign-offs go in the spec table; `TASKS.md` gets evidence-bearing entries; the build graph `design/build_graph_v2.json` node `UX_OVERHAUL_2026_11` gets an evidence line per gate.

## 3. Conventions the local session used (so the cloud matches)

- Executors: Opus for every screen design + build (owner order 8 Nov 22:50); Haiku only for mechanical, non-design work; the main thread gates every round from the capture before reading its text, and writes what the picture answered. Executor briefs live in `design/ux_overhaul/briefs/`, reports in `design/agent_briefs/_<NAME>_report.md`, done markers `design/agent_briefs/_ladder_<name>.done`, captures `design/screens/overhaul/<screen>/r<N>_1600.png` and `_390.png` (never overwrite r0).
- Words: verdict words carry the mood (`plain.ts verdictWord`); evidence words (PROVEN / PROMISING / UNTESTED / CONTRADICTED) only in LAB and hovers; "Not enough proof yet" when n < 20; CONTRADICTED only from live forward paper; studies are not vetoes.
- Text budget ≤180 words per face (chart data labels excluded); visuals on face never decrease; no grid of words; one hero per block; mobile 390 re-flows, never scales below legibility.
- Never: push the public `sat10ic/koreanguy` remote; read or print `.env`/tokens; run NSE scrapers from the cloud; change sizing/ranking/rules; place broker orders.

## 4. Open owner decisions

- Owner verdict on the round-4 desk comp (structure accepted by the orchestrator on delegation).
- TODAY emerging minimum count 3 (producer) vs 5 (display): needs a before/after list.
- Dhan order routing: default never; buttons read "Copy order".
- Codex / Grok credits; Kaggle run (`SatMaps/KAGGLE_COLAB_INSTRUCTIONS.md`).
