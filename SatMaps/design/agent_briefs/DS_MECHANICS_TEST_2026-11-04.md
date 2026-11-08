# DeepSeek brief: single-variable test of trade mechanics on the saved calls (analysis only)

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`; pytest `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_mech`.
Read first: `design/research/WHY_NO_EDGE_CALL_AUTOPSY_2026-11-04.md`, `tools/testlab/diagnostics/call_autopsy.py`, `design/data/diagnostics/call_autopsy_2026-11-04.json`, `web/tools/snipe_ledger.py` (`resolve_trade`, `tier_costs`), `design/data/market_state_history_asof.jsonl` (router state per session).

## What the autopsy + the orchestrator's second route found (snipe ledger, 3,384 resolved fills)
- Net −0.155R/trade: selection +0.06R (CI crosses 0), entry −0.093R (62.6% of fills gapped through the trigger), costs −0.101R.
- Stop width (observational): 56% of trades have stops < 1 ADR. 0.5–1 ADR: n 1,862, net −0.221R, cost 0.126R, 48% stopped. 1–1.5 ADR: n 995, −0.117R, 24% stopped. 1.5–3 ADR: n 487, 0.000R, cost 0.053R, 9% stopped. 40% of stopped trades later reached +1R/+2R/prior high.
- By router state: CHOPPY n 2,272 net −0.126R; EXPANDING n 1,112 net −0.215R.
This is correlation (stop width tracks setup type). Test it properly: change ONE variable at a time on the SAME signals.

## Variants (each vs the recorded baseline, same signals, same rupee risk per trade so R stays comparable; size = risk ÷ new stop distance)
- **V1 stop floor:** stop = min(recorded stop, entry − k × ADR20) for k ∈ {1.0, 1.5, 2.0} (never tighter than recorded).
- **V2 no-chase entry:** skip the trade when the open gaps above the trigger by > g × ADR20, g ∈ {0.25, 0.5}; otherwise fill at max(open, trigger) as now.
- **V3 limit-at-trigger:** fill only if the day trades back to the trigger (low ≤ trigger) after an open above it; fill price = trigger; else no fill.
- **V4 = best V1 × best V2/V3** (one combined row, labelled as a second-order test).
Same exits as recorded (the ledger's exit rule), stop-first on ambiguous bars, `tier_costs` net, daily bars from the bhav store, no look-ahead (ADR20 and everything else from data ≤ the signal session).

## Report (`design/research/MECHANICS_TEST_2026-11-04.md` + JSON in `design/data/diagnostics/`)
Per variant: n filled, skipped, net R mean + bootstrap 95% CI, median, win %, stopped %, cost R, max drawdown in R on the sequential equity curve, last-12-months column (labelled "recent, not a holdout"); split by router state (CHOPPY / EXPANDING) and by lane; same-date matched random controls with the same mechanics (so a mechanics gain is separated from selection). BH-FDR across all variant×state cells. Verdict words only: PROMISING-IN-STATE / WEAK-IN-STATE / UNPROVEN / INSUFFICIENT-N — never REJECTED. A plain-English top section: which mechanics change, if any, turns the −0.155R into ≥ 0, in which state, with what uncertainty, and what forward paper must confirm.

## Rules
Analysis only — do NOT change any product selection/entry/stop/exit/sizing code (owner rule). New files only: `tools/testlab/diagnostics/mechanics_test.py`, its tests (3 hand fixtures: stop-floor re-size keeps ₹ risk constant; gap-skip; limit fill), the report, the JSON. No git; never read `.env`; don't write `web/public/data`; don't run the nightly; never stop processes on ports 8181/4173/5197/5198. Append ONE MODEL_WORK_LOG line `attr-satmaps-ds-mechanics-test-20261104-001` (deepseek-v4.1-flash, opencode run). Final message: the variant table headline, test results, caveats.
