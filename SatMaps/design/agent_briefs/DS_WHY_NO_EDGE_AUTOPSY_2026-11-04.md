# DeepSeek brief: why does SatMaps build no edge? A call autopsy of every saved call (TR_CALL_AUDIT + TR_WEAKNESS_DIAGNOSTICS, analysis only)

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`; pytest `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_autopsy`. Raw bars: bhav store via `web/tools/bhav_store.py` (CSV files in `C:/Users/satta/Downloads/koreanguy/data/bhavcopy`; reading them is allowed only through that module from inside the repo).
Read first: `design/TRACK_RECORD_FEEDBACK_PLAN_2026-11-04.md`, graph nodes TR_CALL_AUDIT / TR_WEAKNESS_DIAGNOSTICS in `design/build_graph_v2.json` (their acceptance text binds), the producers `score_calls` / `build_track_record` (grep `web/tools`), `web/tools/snipe_ledger.py` (`resolve_trade`, `tier_costs`).

## The owner's question
"Why is our tool not doing anything to build edges?" Evidence on screen today: SETUPS "68% of recent triggers hit their stop", "15% of 129 recent triggers are up 1R+ (last 15 sessions)", 88 of 129 stopped, median −1.00R; LAB washout lane −0.58R over the last 40 strike-window buys; 3,657 trades in `design/data/snipe_ledger.jsonl`. Find **where in the chain the R is lost**, with numbers.

## Part A — call audit (reconcile before diagnosing)
For every saved call source (`design/data/track_record*.json`, `snipe_ledger.jsonl`, `design/data/decisions/*.jsonl|json`, `design/data/candidate_archive/`), report: count, date range, whether the call was recorded BEFORE the session it trades (published timestamp vs the session) or reconstructed afterwards, entry/fill rule, cost model, horizon. Define separately and compute: positive-return rate, target-before-stop rate, net profitable filled-trade rate. Reproduce 5 sample outcomes from raw bars by hand-style arithmetic in the report. Anything without provenance stays "unavailable" — never filled in.

## Part B — autopsy: decompose each resolved call into stages
For each resolved, fillable call (use the most trustworthy source from Part A; state which):
1. **Selection** — forward return from the signal-day close at 1/3/5/10/20 sessions in ADR units vs same-date, same-liquidity-tier matched random controls (≥10 controls per call, seeded). Positive lift here with a losing trade = the pick was fine, the trade mechanics lost it.
2. **Entry** — filled or not; trigger vs actual fill (slippage, gap-through); distance of fill from pivot/base high in % and ADR (late/chase); entry relative to the day's range (DCR).
3. **Stop** — stop distance in ADR; "stopped then recovered": hit the stop and later reached the +1R/+2R target or the prior high within 10 sessions (stop inside normal noise); MAE before MFE.
4. **Exit** — MFE in R, captured R / MFE ratio; gave-back after +1R; exits that came after a reversal.
5. **Context** — router state + phase at signal (join `design/data/market_state_history_asof.jsonl` if it exists — another job is building it now; if it doesn't exist yet, leave the column and write the join so a rerun fills it), setup/lane, teacher if any, liquidity tier, regime label the call carried, days since flush, results-season flag.
6. **Costs** — gross vs net R using `tier_costs`.

## Outputs
- Script `tools/testlab/diagnostics/call_autopsy.py` (re-runnable; `--source`, `--since`, `--out`), tests for the stage arithmetic on 3 hand fixtures, and a no-look-ahead test (control returns and context use only data ≤ the stated dates).
- `design/research/WHY_NO_EDGE_CALL_AUTOPSY_2026-11-04.md`:
  1. A one-screen answer: a **waterfall** from selection lift → entry loss → stop loss → exit loss → costs → net R, per source (median and mean with bootstrap CI, n).
  2. Tables by setup/lane, by liquidity tier, by router state (if joined), by regime label, by stop-distance bucket, by chase-distance bucket.
  3. "Stopped then recovered" share and its R cost.
  4. Ranked review candidates (biggest net R lost × evidence), each with 3 example calls (symbol, date, numbers) and counter-evidence; observations vs causal hypotheses kept separate; small cohorts marked INSUFFICIENT-N, never concluded.
  5. What would have to be true for an edge to show, in plain words.
- `design/data/diagnostics/call_autopsy_2026-11-04.json` (machine-readable rows + aggregates).

## Rules
- Analysis only: do NOT change any selection, entry, stop, exit, sizing or ranking code (owner rule: no automatic rule changes from diagnostics). Edit only the new files above.
- Owner rules: studies are not vetoes — never write "REJECTED"; verdict words: PROMISING / WEAK / UNPROVEN / INSUFFICIENT-N. Costs net of NSE tiers. No look-ahead.
- No git commands; never read `.env`; don't write `web/public/data`; don't run the nightly (one is running); never stop processes on ports 8181/4173/5197/5198.
- Sanity-check every headline number on real data (e.g. does your stopped count match "88 of 129" for the SETUPS window? if not, explain the denominator difference).
- Append ONE `design/MODEL_WORK_LOG.jsonl` line: `attr-satmaps-ds-call-autopsy-20261104-001`, model deepseek-v4.1-flash, host opencode run.
- Final message: the waterfall numbers, the top 3 review candidates, test results, anything not done.
