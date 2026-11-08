# DeepSeek brief R0: regime history back to 2010 (SatMaps alpha research)

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`; pytest `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_r0`.
Read first: `design/research/ALPHA_RESEARCH_PLAN_2026-11-04.md` (R0), `design/research/ROUTER_HISTORY_DISAGREEMENT_2026-11-04.md`, `web/tools/market_state_history.py`, `tools/feeds/index_history.py` (now merge-safe), `web/tools/bhav_store.py`.

## Build
1. **Index history 2010→2023-10:** run `tools/feeds/index_history.py --since 2010-06-01 --until 2023-10-31` (the feed MERGES; verify the file row count only grows; back up `design/data/feeds/index_history.jsonl` to `design/agent_briefs/_index_history_pre_r0.jsonl` first). The feed uses polite `tools/feeds/nse_http.py` with caching — keep defaults, no parallel hammering. If NSE refuses old ranges, record which indices/years are missing and continue.
2. **Router history 2011–2026:** extend `design/data/market_state_history_asof.jsonl` back with the same canonical as-of method (only data ≤ t), provenance `recomputed_asof`; warm-up rows `UNKNOWN_WARMUP`. Consistency: existing rows unchanged.
3. **Second regime lens — breadth regime from the stock universe** (small/mid-cap reality): for each session from the bhav store (liquid universe, survivorship-complete, as-of): % of stocks above their 50-day and 200-day averages, equal-weight universe index (median daily return chained), new 52-week highs − lows, and a simple 3-state label (EXPANDING / NEUTRAL / CONTRACTING) defined from the equal-weight index vs its 50/200 averages + % above 50-day (document thresholds; label PROVISIONAL). Write `design/data/breadth_regime_history.jsonl` and a function to read it.
4. **Sanity report** `design/research/REGIME_HISTORY_2010_2026.md`: per year % sessions by router state and breadth state; do the known episodes read right (2014 rally, 2015-16 correction, 2017 small-cap boom, 2018 small-cap crash, Mar-2020 crash, 2020-21 boom, 2022 chop, 2023-24 boom, 2025 correction)? Flag any year that reads implausibly and why.
5. Tests: no-look-ahead for the breadth regime (5 sampled sessions), merge-only feed (row count never shrinks), reader functions.

## Rules
Edit/create only: `web/tools/market_state_history.py` (extend), a new `web/tools/breadth_regime.py`, the two history data files, the report, tests. Don't change the router definition. No git; never read `.env`; don't run the nightly; never stop processes on ports 8181/4173/5197/5198. Append ONE MODEL_WORK_LOG line `attr-satmaps-ds-r0-regime-2010-20261104-001` (deepseek-v4.1-flash, opencode run). Final message: index rows before/after, router + breadth coverage per year, plausibility notes, tests.
