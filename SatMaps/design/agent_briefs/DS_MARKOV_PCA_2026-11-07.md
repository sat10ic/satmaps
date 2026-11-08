# DeepSeek brief: regime transition table + PCA absorption ratio (analysis-first, 2026-11-07)

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`; pytest `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_mkpca`. RAM is tight: keep each process under 2 GB; a nightly may be running at the same time, so never touch `web/public/data` or run the nightly.

Read first: `design/research/POLYDOC_V2_SECTIONS_9_11_READINESS_2026-11-07.md` (§2 rows REGIME_TRANSITION_TABLE and PCA_ABSORPTION, §3), `design/research/POLYMORPHIC_ENGINE_ARCHITECTURE_SOURCE_V2_2026-11-07.md` §11.2, `web/tools/market_state_history.py` (reader `study_router_history`, 3,900 rows 2011–2026), `web/tools/market_state.py` (`_correlation` at ~line 504: 20-session log returns of the 200 most liquid names), `web/tools/breadth_regime.py`, `web/tools/bhav_store.py`.

## Build (new module `web/tools/regime_dynamics.py`, no edits to market_state.py yet)
1. **Observable Markov transition table.** From `market_state_history_asof.jsonl`: states = router × phase (EXPANDING/CHOPPY × FLUSH/BOUNCE/FAILED_RALLY/ROTATION/TREND; warm-up/unknown rows excluded, transitions across them dropped). Compute:
   - the full-history matrix T_ij = N(i→j)/ΣN(i→k), with counts;
   - per chop episode (2011, 2015–16, 2018–19, 2022, 2025–26) and per calendar year;
   - a rolling 500-session matrix, as-of (only rows ≤ t);
   - for each state, the empirical distribution of **run length** (how many sessions the state persists) and P(state still the same after 5, 10, 20 sessions), as-of.
   Output `design/data/regime_transitions.json` (full + rolling as-of series keyed by session) and `read_transitions()`.
2. **PCA absorption ratio.** Reuse the same correlation matrix construction as `market_state._correlation` (import it or copy its exact inputs; do not change its definition). Per session back to 2011-07 (first known router row): eigen-decompose with `np.linalg.eigh`; write `pc1_share = λ1/Σλ`, `pc2_share`, `pc3_share`, and the top-10 names by absolute PC2 loading (as a theme-rotation hint). As-of only. Output `design/data/pca_absorption_history.jsonl` and `read_pca()`. If the 200-name window is too slow for 3,700 sessions, compute every session but cap the universe at the top 150 by 20-day turnover and say so.
3. **Plausibility report** `design/research/REGIME_DYNAMICS_2026-11-07.md`: the full T matrix in plain words ("after a FLUSH day, next day is BOUNCE x%, FLUSH y%"); run-length medians per state; PC1 share on Mar-2020, Oct-2026, Jan-2018, Jun-2022 vs calm months; a scatter description of PC1 share vs the mean pairwise correlation already stored (do they disagree anywhere, and where); five pre-registered hypotheses for R3 to test as **axes only** (e.g. "pullback reclaims in CHOPPY work only when P(state holds 10d) ≥ 0.6"; "breakouts fail when PC1 share > 55%"). Mark everything PROVISIONAL.
4. Tests: no-look-ahead on 5 sampled sessions for both outputs; T rows sum to 1; run-length arithmetic on a hand fixture; eigenvalues sum to N.

## Rules
- Never a gate. Nothing here changes any call, size or screen.
- Edit/create only: `web/tools/regime_dynamics.py`, its test, the two data outputs, the report.
- No git. Never read `.env`. Never stop processes on ports 8181/4173/5197/5198.
- Append ONE MODEL_WORK_LOG line `attr-satmaps-ds-markov-pca-20261107-001`.
- Final message: the T matrix (full history), run-length medians, PC1 share on the four named dates, the five hypotheses, tests, runtime, caveats.
