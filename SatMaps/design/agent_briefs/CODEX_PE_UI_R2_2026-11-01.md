# Codex brief: PE_UI round 2 (SatMaps)

Repo root for this task: `C:/Users/satta/Downloads/koreanguy/SatMaps`. Frontend: `web/src` (React + TS). Data: `web/public/data/*.json`.
Read first, in full: `design/PE_UI_INTERLINK_SPEC_2026-11-01.md` (the controlling spec). Round 1 built `web/src/lib/polyEngine.ts`, `web/src/lib/useEngineFilter.ts`, `web/src/components/pe/PeEngine.tsx`, `PeLinks.tsx`, `pe.css`. Extend those; don't fork them.

## Hard rules (each violation fails the task)
- No screen, tab, panel, chart or feature removed or merged. Add or restyle only.
- Identity: brutalist newsprint + Electric Blue; blue ONLY for ACT. Engine elements are EXPERIMENTAL: ink/greys only.
- Never read `.env`, never run git write commands, never stop processes on ports 8181 / 4173 / 5197 / 5198.
- If apply_patch fails on a file: STOP and report. Do not try PowerShell/cmd/Node/git-restore workarounds.
- Absolute paths: python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`, npm `C:/Program Files/nodejs/npm.cmd`, npx `C:/Program Files/nodejs/npx.cmd`.

## Fixes from the orchestrator's screenshot review (MARKET at 1600×1000)
1. **Two contradictory regime stories on one screen.** The existing hero/regime box says "Rebound under way · Recovering, day 4" while the new engine line says "CHOPPY · failed rally · day 4 after flush". One source of truth = `market_state.json` (router + phase). Make the hero's regime box and every TopBand/regime label read the router + phase from market_state (plain words), and show the older regime label only in hover as "older label: Recovering". Find every consumer of the old regime label (grep `Recovering`, `regime` readers in web/src) and list them in your report.
2. **Switchboard is a wall of 51 cells, mostly hatched OFF.** Redesign within the same component:
   - per teacher column: ON setups first, sorted by fired count, as solid cells with a count bar;
   - OFF setups collapse into ONE hatched line per teacher: "11 off today (need EXPANDING) · would fire 291", expandable to the cell list;
   - "prov." on every cell is noise → provisional = dotted border only, explained once in the legend;
   - target: switchboard visible without scrolling past ~1 screen height at 1600×1000.
3. **State strip (10 text boxes)** → each box gets a small visual (tick gauge or percentile bar vs its own 1-year range) with the number beside it; plain-word meaning on hover. Reuse `components/lieflat` (F11TickGauge etc.) or existing viz primitives.

## Spec items not done in round 1 (build them)
4. `?eng=` filter + pill on COMMAND, RADAR and FLOW lists (as on SETUPS).
5. Switchboard hover → HoverBus publish `setup:<ID>` with member symbols; same-screen charts that already consume `useHoverGroup()` dim non-members.
6. `#market?panel=state` scrolls to and briefly outlines the engine block; the TONIGHT state line links there.
7. Decisions/lanes view: TEACHER:* lanes labelled "EXPERIMENTAL · attention only".
8. Per-state exit text: add a tiny producer export so the UI can read exit wording. In `web/tools/archetypes.py`, do NOT change logic; add a function `export_exit_versions()` + `__main__` flag `--export-exit-versions` that writes `web/public/data/exit_versions.json` = {version_id: {label, CHOPPY:{…}, EXPANDING:{…}}} from `EXIT_VERSIONS`, atomic write via `atomic_io`. Run it once. `ExitPlanLine` shows today's branch in plain words, other branch + legacy on hover.
9. HOLDINGS (TONIGHT step 4): find where positions/copilot data is read (`design/data/positions/copilot_state.json` → whatever public JSON the UI uses; `web/tools/copilot.py` now emits an `exit_policy` block). Show ExitPlanLine + SizingCell per position; if a field is genuinely absent, show the calm "not built yet" state and name the missing field in your report. Add the "Entered in EXPANDING · now CHOPPY → tighter exit applies" banner only when entry-state is available.

## Done-test (run all, paste the tails)
- `npx tsc --noEmit` clean; `npx vitest run` green with new tests for 1–9 (incl. missing-file fallbacks); `npm run build` OK.
- `python -m pytest -q -p no:cacheprovider web/tools/test_archetypes.py web/tools/test_pe_exits.py` green.
- `git diff --stat` (read-only) shows no deleted files under web/src and no nav entry removed (`components/nav/MastNav.tsx` NAV_GROUPS unchanged).
- Append ONE line to `design/MODEL_WORK_LOG.jsonl`: attribution_id `attr-satmaps-pe-ui-r2-20261101-001`, model `gpt-6.1-terra`, host `codex exec`, scope, tests.

Report (≤150 words): what changed per item 1–9 with file:line, test counts, anything not done and why.

## Resume note (orchestrator, 2026-11-01)
A previous run of this brief stopped early because the sandbox denied Python. That is fixed (Python now runs). Read your earlier partial work in the working tree (and design/PE_UI_R2_COMPLETION_2026-11-01.md if it exists), then FINISH EVERY numbered item. Do not stop at a partial report: a partial is only acceptable for an item that is genuinely blocked by missing data, and the report must name the exact missing field/file. Run the full done-test at the end.
