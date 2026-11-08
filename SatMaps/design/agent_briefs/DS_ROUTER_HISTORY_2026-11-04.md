# DeepSeek brief: rebuild the as-of market-state (router) history 2023-11-01 → 2026-11-03 (SatMaps)

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`; pytest `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_router`.
Read first: `design/POLYMORPHIC_ENGINE_INTEGRATION_PLAN_2026-11-01.md` §0 + PE_STATE row; `web/tools/market_state.py`; `web/tools/regime.py`; `tools/testlab/polykit/state.py` and `r5_states.py`; `design/agent_briefs/TERRA_PE_ROUTER_CACHE_REVIEW_2026-11-01.md`; `design/research/AUDIT_LEDGER_CODEX_2026-11-04.md` (finding H2).

## Why (owner goal: find out why the tool builds no edge; every study so far was pooled across market states)
The router state (EXPANDING / CHOPPY) and phase are known only for sessions persisted since 2026-11-01. The EP ladder shows 2 router-known of 705 events; the IPO study 177 of 20,373; sprints S1–S5 cannot condition. Codex refused a recomputed history because two caches disagreed on 194 of 802 sessions, and kept persisted-only state.
The router is a function of index bars, breadth and feeds known on or before session t. Recomputing it per session from data ≤ t is point-in-time valid. The disagreement must be root-caused, not used to leave the history empty.

## Build
1. **Root-cause the 194/802 disagreement.** Load both caches (find them via r5_states.py / the router-cache review). Classify every disagreeing session:
   - (a) warm-up / insufficient history (e.g. 200-SMA needs 200 bars);
   - (b) look-ahead in one cache (it used data after t);
   - (c) a definition change (R55 vs R81, bridge rule, phase thresholds, 21-EMA cycle);
   - (d) an input data difference (index series source, breadth universe);
   - (e) a bug.

   Give counts per class and 3 worked examples with dates and values. Write `design/research/ROUTER_HISTORY_DISAGREEMENT_2026-11-04.md`.
2. **One canonical as-of history.** Add a function in `web/tools/market_state.py` (or a sibling module `market_state_history.py`) that computes, for each session t from 2023-11-01 to 2026-11-03, the same router state + phase + key vector fields that the nightly writes, using ONLY data with dates ≤ t.
   - The current nightly definition (R81 default) is canonical. Record R55 as a variant column.
   - Sessions in warm-up are labelled `UNKNOWN_WARMUP`, and the label says which input is short.
   - Index data must come from the same source the nightly uses. Check `stamps` / bhav store / index history in `market_state.py`.
3. **No-look-ahead test.** History for t is unchanged when bars after t are appended or removed. Test on 5 sampled sessions, including a FLUSH and a reclaim day.
4. **Consistency test.** For sessions persisted by the nightly since 2026-11-01 (design/data market_state history), the recomputed state must equal the persisted one. List any mismatch.
5. **Output.** Write `design/data/market_state_history_asof.jsonl`: one row per session, `{session, router, phase, days_since_flush, variant_R55, inputs_asof:{index_last, breadth_last, vix_last}, method_version, computed_at}`. Make `tools/testlab/polykit` read it as the router-state source.
   - Find where `UNKNOWN_HISTORY` is assigned and use the new file there.
   - Keep the persisted nightly rows authoritative where they exist; use recomputed rows elsewhere; tag each row's provenance (`persisted` | `recomputed_asof`).
6. **Report:**
   - counts by router state and phase per year;
   - how many EP events (ep.json study) and IPO observations now have a known state. Recompute just the state join; don't rebuild the studies.

## Rules
- Edit only: `web/tools/market_state.py` (new function only; the nightly path stays unchanged), a new `web/tools/market_state_history.py` if you prefer, `tools/testlab/polykit/` state-source readers, the new research doc, the new data file, and new tests.
- Do not change the router definition. If you think it's wrong, write that in the research doc instead.
- No git commands; never read `.env`; don't run the nightly (one is running now — don't write `web/public/data`); never stop processes on ports 8181/4173/5197/5198.
- Sanity-check on real data:
  - % of sessions CHOPPY vs EXPANDING per year: does 2024's bull run read mostly EXPANDING, and the 2025-26 chop mostly CHOPPY?
  - the dates of flushes.

  Say whether the results look plausible.
- Append ONE `design/MODEL_WORK_LOG.jsonl` line: `attr-satmaps-ds-router-history-20261104-001`, model deepseek-v4.1-flash, host opencode run.
- Final message: root-cause class counts, the history file row count by provenance, test results, EP/IPO known-state counts before → after, plausibility notes.
