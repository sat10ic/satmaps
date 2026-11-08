# Codex brief: adversarial review of the new polymorphic-engine modules (SatMaps) — REVIEW ONLY, NO EDITS

Repo root: `C:/Users/satta/Downloads/koreanguy/SatMaps`. You have full access; use it only to READ and RUN. Do not edit, create (except your report + scratch under `design/agent_briefs/_codex_review_scratch/`), delete or move any file. No git writes. Never read `.env`. Never stop processes on ports 8181/4173/5197/5198.
Python: `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`. Pytest flags: `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_codex_review`.

Context: `design/POLYMORPHIC_ENGINE_INTEGRATION_PLAN_2026-11-01.md` (§0 owner rulings — read), `design/POLYMORPHIC_DOC_CODE_CLAIMS_CHECK_2026-11-01.md`.

## Scope (review these, in this order)
1. `web/tools/teachers/` (base, manas, umang, sakata_dalton, chhirag, shared, market, dispatcher, grade.py, rule_map.py) and its output `web/public/data/teachers.json`.
2. `web/tools/market_state.py` (+ `regime.py` usage) → `web/public/data/market_state.json`.
3. `web/tools/pe_survival.py` and its call sites in `snipes.py` / `build_setups.py`.
4. `web/tools/kalman.py`, `web/tools/stage.py`, the pe_* fields in `web/tools/footprint.py`.
5. `web/tools/archetypes.py` EXIT_VERSIONS / `poly_default` / `_poly_exit_plan` and `web/tools/copilot.py` exit_policy.
6. `web/tools/build_ipo.py` classify_ipo_base.
7. `web/tools/refresh_all.py` step order for the PE steps.

## What to hunt (correctness first)
- Look-ahead: any use of bars/fields after the as-of session (incl. today's file read for a historical session, rolling windows including t+1, `.shift(-1)`, full-series normalisation).
- Wrong numbers: recompute by a second route for 3 real symbols each — one teacher fire (e.g. a SAKATA_SHAKEOUT_RECLAIM row and a UMANG_DEP_ARCH row in teachers.json), the router state + phase for 2026-10-30, one pe_survival sizing (profile ULTRA_HIGH: 2% risk, 12% heat, 8 positions; capital from config/risk.json), one Kalman state. Say match / mismatch with numbers.
- Rule fidelity: for 5 setups, compare the code condition to the cited rule text in `design/research/teachers/*_rules.json` / field manuals in `design/research/teachers/src/`. Flag thresholds the code invented but labels as manual (precedence_notes should say so).
- The SAKATA undercut-rally tag: report said 216 builder names vs 1 strict — explain what fires, whether the count in teachers.json matches the strict rule, and whether the UI would show 216 or 1.
- Owner-rule violations: any setup/gate that blanket-blocks instead of grading (owner: grade, don't block, except explicit manual "never"); any engine lane that could size >0 or light ACT (all teacher lanes must be EXPERIMENTAL, 0 sized); ULTRA_HIGH risk silently reduced; long-only violated.
- Failure modes: missing input files, empty universe, holiday sessions, Windows file locks (atomic_io use), exceptions swallowed into silent zeros.
- Run the existing tests for these modules and report counts.

## Output
Write `design/agent_briefs/CODEX_PE_ENGINE_REVIEW_report.md`:
- Findings table: severity (BLOCKER / HIGH / MED / LOW), file:line, defect in one sentence, concrete failure scenario (input → wrong output), suggested fix in one line. Most severe first. Only findings you verified by reading the code AND (where possible) running it; mark each VERIFIED or PLAUSIBLE.
- Second-route number checks table.
- Test counts.
Keep it under ~250 lines. Final message: ≤120 words — count by severity + the top 3 findings.
