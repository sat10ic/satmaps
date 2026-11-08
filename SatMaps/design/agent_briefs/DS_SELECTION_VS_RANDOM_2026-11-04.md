# DeepSeek brief: does ANY SatMaps pick engine beat random same-day stocks? (selection-edge census, analysis only)

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`; pytest `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_sel`.
Read first: `design/research/WHY_NO_EDGE_CALL_AUTOPSY_2026-11-04.md`, `design/research/MECHANICS_TEST_2026-11-04.md` (the snipe/pullback engine's picks do not beat random; wider stops help everything), `design/research/EP_IPO_STUDIES_ROUTER_JOIN_2026-11-04.md`, `tools/testlab/diagnostics/call_autopsy.py` + `mechanics_test.py` (reuse their control and cost machinery), `tools/testlab/polykit/` (as-of teachers, stageview, joints, controls, trials/FDR), `design/data/market_state_history_asof.jsonl`.

## Question
The edge must come from selection. For each pick engine, measured as-of (only data ≤ the signal session), does the set of names it flags beat **random same-date, same-liquidity-tier, same-ADR-band stocks** — inside the market state it is meant for?

## Engines (each a separate row; skip and say why if an engine cannot be reconstructed as-of)
1. **Presence footprint** — `web/tools/presence.py` PRESENT / BUILDING / IGNITED tiers; use the daily archives `design/data/presence_archive/` (forward-only, label it) and, where the scoring function is bar/feature-derivable, an as-of recompute.
2. **EP / dEP** — from the rebuilt ladder events (`ep.json` study, `build_ep.py`), by gap bucket and router state.
3. **IPO bases** — the 461 de-duplicated episodes (`ipo.json` study), by class × state (likely INSUFFICIENT-N; report anyway).
4. **Teacher setups** — the 28 natively as-of setups (`tools/testlab/polykit/asof_teachers.py`), each only in its intended states.
5. **Snipe / leader pullback** — the baseline already measured (copy its numbers for comparison).
6. **Footprint signals alone** — structure/footprint pe_* flags (HV1, volstep50, pe_absorb, pe_vdu, accdist) as standalone selections (`web/tools/footprint.py` / `structure.py` functions on as-of bars).

## Measurement (identical for every engine)
- Selection-only metric first: forward return from the signal-day close at D1/D3/D5/D10/D20, in ADR units, call minus matched-control mean (≥10 seeded controls per call), mean + bootstrap CI, N_eff (cluster by date), split by router state (CHOPPY / EXPANDING) and phase where n allows.
- Then a tradeable metric with one common mechanics baseline: buy-stop entry as recorded where an engine has a trigger (else next-session open), **stop = max(structure stop, 2.0 × ADR20 below entry)** at constant rupee risk, the mechanics test's time exit, tier costs — call vs control under the same mechanics.
- BH-FDR across all engine × state × horizon cells (log every trial in `tools/testlab/polykit/trials.py` if it fits; otherwise a local trial log and say so).
- Verdict words only: PROMISING-IN-STATE / WEAK-IN-STATE / UNPROVEN / INSUFFICIENT-N. Never REJECTED.

## Outputs
`tools/testlab/diagnostics/selection_census.py` (+ tests: control matching, as-of guard, one hand-computed cell), `design/research/SELECTION_VS_RANDOM_2026-11-04.md` (top: one table, engine × state, best horizon lift with CI and FDR q; then a plain-English "where, if anywhere, does SatMaps pick better than chance"), JSON in `design/data/diagnostics/`. Write the PROMISING-IN-STATE (engine, state, horizon) triples to `design/data/pe_forward_candidates.json` (schema: engine/setup_id, state, phase|null, horizon, mechanics baseline, evidence summary, created) for forward paper.

## Rules
Analysis only — no product selection/entry/stop/sizing code changes. No git; never read `.env`; don't write `web/public/data`; don't run the nightly; never stop processes on ports 8181/4173/5197/5198. If a run is long, run it fully (shard by year if needed), don't sample silently. Sanity-check counts on real data. Append ONE MODEL_WORK_LOG line `attr-satmaps-ds-selection-census-20261104-001`. Final message: the engine × state table headline, forward candidates written, test results, caveats.
