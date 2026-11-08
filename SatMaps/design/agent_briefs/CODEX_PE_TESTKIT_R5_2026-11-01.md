# Codex brief: PE_TESTKIT round 5 — finish the kit and run sprints S1–S5 (SatMaps)

Repo root: `C:/Users/satta/Downloads/koreanguy/SatMaps`. Kit: `tools/testlab/polykit/` (read `__init__.py`, `design.py`, `sprints.py`, `exitfull.py`, `exits.py`, `asof_teachers.py`, `stageview.py`, `joints.py`, `verdict.py`, `smoke_r4.py` first).
Controlling docs (read): `design/POLYMORPHIC_ENGINE_INTEGRATION_PLAN_2026-11-01.md` (§0 rulings, PE_TESTKIT row), `design/research/POLYMORPHIC_ENGINE_ARCHITECTURE_SOURCE_2026-11-01.md` §8.5 (sprints S1–S5).

## Owner rulings that bind every number you report
- Studies are not vetoes. A setup/variant is never reported "REJECTED". Verdict words: PROMISING-IN-STATE / WEAK-IN-STATE / UNPROVEN / INSUFFICIENT-N. Forward paper is the final judge; history only ranks.
- Market dynamics first: every result is conditioned on router state (EXPANDING / CHOPPY) and phase; event-time anchors where the setup has one; never one pooled calendar average as the headline.
- Lift vs same-state matched controls (same date, router state, liquidity tier, random non-firing stocks, same exit version) is the headline column, absolute net R second. N_eff from autocorrelation; BH-FDR across ALL trials logged in `trials.py` (cumulative, including earlier smoke runs).
- Tiered NSE costs; stop-first on ambiguous bars; fills only at prices that were fillable (no close-entry after the bell unless the setup's trigger is a next-day order).
- Locked year 2025-11-01..2026-10-27 is SPENT (`design/data/LOCKED_YEAR_LOG.jsonl`): no holdout claims on it. Report the last 12 months as a separate column, labelled "recent (not a holdout)".
- Delisted symbols included (survivorship); corporate-action check already exists (`hygiene.py`).

## Build
1. **Sprints use the full exit simulator.** `sprints.py` still refuses everything except EMA21/HOLD. Wire `exitfull.py` (round 4: SELECT trail as-of, R1_OR_SUPPLY, causal Kalman, partials, trims) into `sprints.py` so `legacy_be1r`, `poly_default`, `poly_be_teacher_2r` and the rest of `archetypes.EXIT_VERSIONS` are simulable; update `BUILT_DIMS` and the docstring. BASELINE exit = `legacy_be1r` (in force before 2026-11-01); S1 variants include `poly_default`.
2. **Build the S2–S5 dimensions** as single-variable switches:
   - S2: reward floor to nearest prior supply (2.5R vs 5R) and pivot distance ≤1.5% (late-chase filter), both computed as-of;
   - S3: the two-state gate = only fire in the setup's `intended_states` from `market_state` history (recompute router state as-of via `web/tools/market_state.py` / `regime.py` library functions for every historical session; cache under `design/data/polykit_cache/`);
   - S4: footprint filter (`web/tools/footprint.py` pe_* signals as-of) and IPO taxonomy (`web/tools/build_ipo.py` classify_ipo_base as-of) as filters;
   - S5: survival sizing (`web/tools/pe_survival.py`) applied to the equity-curve simulation: report CAGR-free stats only — max drawdown, longest losing streak, risk-of-ruin proxy, 3-loss halving hits — for ULTRA_HIGH (2% / 12% heat / 8 positions) with vs without the survival layer.
3. **Wrappers (17 TagWrap + 6 ArchWrap)**: for each, decide route (a) re-run builder per session if its inputs are bar-derivable, (b) daily archive forward-only, (c) not testable now. Implement (a) where the builder exposes a pure function; otherwise document. Table in the report.
4. **Run S1–S5** over the native as-of teacher setups (28) + any wrappers you made as-of, on history from 2023-11-01 to 2026-10-30. Single variable per sprint vs BASELINE. Log every trial to `trials.py`.
5. **Write** `design/research/PE_SPRINTS_S1_S5_2026-11-01.md`: one table per sprint — rows = setup × router state (× phase where n allows), columns = n, N_eff, lift vs control (CI), net R (CI), recent-12m net R, FDR q, verdict word. Plus a top summary: which variants rank better in which state, in plain words. And a "what forward paper must confirm" list.
6. **Forward-paper hook**: make sure each PROMISING-IN-STATE (setup, state, exit_version) triple is written to `design/data/pe_forward_candidates.json` (schema: setup_id, state, phase|null, exit_version, sprint, evidence summary, created) so the lanes/decisions layer can freeze them as paper — do NOT edit lanes/decisions code; just the file.

## Rules
- Do NOT edit: `web/tools/refresh_all.py`, `web/tools/teachers/*` (import only), `web/src/**`, `web/tools/archetypes.py` (import only; another job adds an export function there).
- Never read `.env`; no git writes; never stop processes on ports 8181/4173/5197/5198. If apply_patch fails: STOP and report, no workarounds.
- Python: `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`. Long runs: run them, don't skip them; if a full run exceeds ~60 min, shard by year and say so.
- Tests: `python -m pytest -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_codex_tk tools/testlab/polykit` green, plus new tests for S2–S5 dims (no-look-ahead each).
- Sanity-check counts on real data (fires per setup per year, fills, control n) and say if any look wrong.
- Append ONE line to `design/MODEL_WORK_LOG.jsonl`: attribution_id `attr-satmaps-pe-testkit-r5-20261101-001`, model `gpt-6.1-terra`, host `codex exec`.

Report (≤200 words): what was built, wrapper routes count, sprint headline per S1–S5 in plain words, test counts, anything not done and why.

## Resume note (orchestrator, 2026-11-01)
A previous run of this brief stopped early because the sandbox denied Python. That is fixed (Python now runs). Read your earlier partial work in the working tree (and design/PE_UI_R2_COMPLETION_2026-11-01.md if it exists), then FINISH EVERY numbered item. Do not stop at a partial report: a partial is only acceptable for an item that is genuinely blocked by missing data, and the report must name the exact missing field/file. Run the full done-test at the end.
