# Cloud session briefs — paste one per session (claude.ai/code → New session → Cloud → repository `sat10ic/satmaps`)

Written 8 Nov 2026 by the local orchestrator. Each brief is self-contained; the knowledge behind it is in the repo (`CLAUDE.md`, `.claude/memory/`, `SatMaps/design/SESSION_HANDOFF_2026-11-08.md`). **Owner order 8 Nov 22:50: pick the Opus model for every session.** Brief A (state band on all screens) is withdrawn: the state band is now built per screen inside each screen's v2 pass. Use **C** per screen: before starting, `git pull`, read the `SCREEN OWNERSHIP` block at the top of `SatMaps/TASKS.md`, claim one free screen there (commit the claim), then build it. **B** (briefs) can still run alongside, documents only, but C executors write their own brief if B has not produced one yet.

---

## A — WITHDRAWN 8 Nov 22:50 (state band is built per screen in C)

```
First command: git pull --rebase (the local PC pushes payload and code updates). Then read CLAUDE.md, .claude/memory/MEMORY.md, SatMaps/design/SESSION_HANDOFF_2026-11-08.md (all sections, 1a ownership and 5 local log included) and SatMaps/TASKS.md. Write "CLOUD ACTIVE <date> v2-state-band" at the top of SatMaps/TASKS.md and commit it, so the local session knows you own SatMaps/web/src.

Task: overhaul v2 step 3 — the state band and in-state filtering on all 12 existing screens (TONIGHT, MARKET, TODAY, MAP, RADAR, COMMAND, FLOW, EP, IPO, SETUPS, HOLDINGS, LAB). Mount the reusable web/src/components/StateRibbon.tsx (built with the desk) as a 40 px band under the masthead on every screen, with the two-tier headline ("bumpy for small and mid caps · large caps sunny") from decision_strip.json state. Every list or chart on a screen is conditioned on the current effective mood by default and prints "in this state · last N sessions" with a one-click "all states"; where a payload has no per-mood field, the list stays pooled and prints "all states (no per-mood data yet)" — never hide rows, never invent per-mood numbers. Keep the desk and the stock card as they are. Add one checker rule to tools/ux_overhaul/check_screen.cjs: every list prints its state scope.

Working style the owner demands: caveman-terse replies; gate every round from a capture (Playwright, 1600x1000 and 390) before reading its text and write the three-second answer; npx tsc --noEmit 0 and npx vitest run green (bluelaw included) every round; captures to design/screens/overhaul/<screen>/r<N>_1600.png and _390.png (never overwrite r0); a report per screen in design/agent_briefs/_UX_<SCREEN>_STATEBAND_report.md; one work-log line per finished screen in design/MODEL_WORK_LOG.jsonl with your real model id; a sign-off row in design/ux_overhaul/UI_OVERHAUL_SPEC_2026-11-08.md; commit per screen and push to main. Do not run NSE scrapers, the nightly, or anything in web/tools that needs local data; if a payload field is missing, add an "ASK LOCAL" line in SatMaps/TASKS.md. Never read or commit .env or tokens. Done = all 12 screens carry the band and state-scope words, checker clean, suite green, pushed.
```

## B — v2 step 4 briefs: grammar pass per screen (documents only)

```
First command: git pull --rebase. Read CLAUDE.md, .claude/memory/MEMORY.md, SatMaps/design/SESSION_HANDOFF_2026-11-08.md, design/ux_overhaul/OVERHAUL_V2_DIRECTION_2026-11-08.md, VISUAL_STANDARD_2026-11-08.md, COHERENCE_ADDENDUM_2026-11-08.md, then the v1 brief + report + latest capture for each screen (design/ux_overhaul/briefs/, design/agent_briefs/, design/screens/overhaul/).

Task (documents only, no app code; another cloud session owns web/src): write the overhaul v2 step 4 brief for each of the 12 screens, in method order (TONIGHT, MARKET, COMMAND, TODAY, MAP, RADAR, FLOW, EP, IPO, SETUPS, HOLDINGS, LAB), as design/ux_overhaul/briefs/V2_<SCREEN>_2026-11.md. Each brief: the one question the screen answers; the kill list of v1 grammar on that screen (every black bar, chip row, number table, stamp, toggle, with its current file:line); the replacement encoding per block chosen by the question (small multiples for "which of these N", ranked bars for "who is highest", band/strip for "is this unusual vs normal", river/line for "how is it changing", heat strip for "over time, many groups"); an ASCII wireframe at 1600x1000 and the 390 stacking order; the datapoint ledger (every v1 datapoint -> its v2 place: face, hover, drawer, or LAB > Retired; nothing dropped); the element manifest for a verify_<screen>.cjs; the word budget per block; the three-second gate question; and "ASK LOCAL" lines for any payload field the design needs that does not exist (list them also in SatMaps/TASKS.md). Use the DESK (design/screens/overhaul/desk/r5_1600.png) and the round-4 desk comp as the house style. Commit after each brief and push to main; terse commit messages. Reply caveman-terse. Done = 12 briefs pushed, each self-contained enough that a cold executor could build the screen from it.
```

## C — v2 build, one screen per session (Opus; claim the screen in TASKS.md first)

```
First command: git pull --rebase. Read CLAUDE.md, .claude/memory/MEMORY.md, SatMaps/design/SESSION_HANDOFF_2026-11-08.md, then design/ux_overhaul/briefs/V2_<SCREEN>_2026-11.md for the screen named below. Write "CLOUD ACTIVE <date> v2-<screen>" at the top of SatMaps/TASKS.md and commit.

If `design/ux_overhaul/briefs/V2_<SCREEN>_2026-11.md` does not exist yet, write it first (question, kill list with file:line, encodings per block, ASCII wireframe 1600 and 390 order, datapoint ledger, element manifest, word budget, gate question). Then build that screen's v2 grammar pass exactly to its brief, including the 40 px StateRibbon band under the masthead and "in this state / all states" scope words on every list: kill list applied, replacement encodings, datapoint ledger honoured (nothing dropped; duplicates to drawers or LAB > Retired), verify_<screen>.cjs from the element manifest, checker clean, tsc 0, vitest green (bluelaw included), captures r0 (before) and r<N> (after) at 1600 and 390, three-second gate answered from the capture before reading text, report design/agent_briefs/_V2_<SCREEN>_report.md, work-log line, sign-off row in UI_OVERHAUL_SPEC. Commit and push to main. Screen: <SCREEN>.
```

## What the owner checks at each cloud session's end
- The capture answers the screen's question in three seconds without reading a sentence.
- No screen, panel or datapoint removed; `design/ux_overhaul/DATAPOINT_INVENTORY_2026-11-08.md` rows still have a place.
- `git log` shows the commit; `SatMaps/TASKS.md` carries the evidence line; `MODEL_WORK_LOG.jsonl` carries the attribution.
