# DeepSeek brief R3-fix: reproduce the sim scaling bug, fix it, re-run the chop studies (2026-11-07)

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`; pytest `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_r3fix`.
Read first: `design/agent_briefs/DS_R3_CHOP_STUDIES_2026-11-04.md` (the full study brief, still binding), `tools/research/alpha/studies_chop.py`, `tools/research/alpha/sim.py` (R2's simulator, which handles adjustment correctly), `tools/research/alpha/panel.py` (adjustment flags), the rejected draft `design/data/diagnostics/chop_edge_studies_2026-11-04.json` and `design/research/CHOP_EDGE_STUDIES_2026-11-04.md`.

## The bug fingerprint (Certain, from the draft JSON)
- A1d worst5: R = **−750.996 on five different entry dates** (2022-07-06, 07-14, 07-18, 07-20, 07-22), all `exit: stop`.
- A5c best5: R = 734.03, 733.02, 732.02, 731.02, 730.01 on 2022-04-08, 04-11, 04-12, 04-13, 04-18, all `exit: ema9`, **falling by ~1.0035 per entry day**.
- A5a best5: 417.6, 316.7, 307.4, 297.3, 255.8, all Oct 2022.
- Every extreme is in **2022**, and every `symbol` in best5/worst5 is `null`.
Reading: one or a few symbols with a corporate-action rescale (split/bonus) inside the trade window; entry/stop in one price scale, the exit path in another (`_trade_path_hit` rescales adjusted bars with `close/adj_close` per bar while entry and stop stay fixed), so the R denominator is tiny or the exit price is off by the split factor. Identical R across days = same stock, same stop, same exit price. The null symbol is a separate key bug in `best5/worst5` (the row key is not `symbol`).

## Do, in order
1. **Reproduce.** Dump the per-trade rows for A1d and A5c in 2022 with symbol, entry day, entry price, stop, exit day, exit price, raw vs adjusted close on both days, and any `ca_events` within the window. Name the symbols and the corporate action. Put the dump in `design/data/diagnostics/r3_bug_repro_2026-11-07.json` and a 10-line summary in the report.
2. **Fix.** One price scale per trade: convert entry, stop, targets and every path bar to the **same** adjusted basis as of the entry day (or use R2's `sim.py` for the path, which already does this). Any trade whose window contains a flagged corporate-action event stays excluded (brief rule), but the fix must hold even when the flag misses an event: assert `abs(R) <= 60` per trade and route anything above to an `anomalies` list with the reason instead of the statistics. Fix the `symbol` key in best5/worst5.
3. **Regression tests:** a hand fixture with a 1:5 split inside the window (R must equal the no-split R), the identical-R-across-days fingerprint must not recur, best5 symbols non-null.
4. **Verify on 2022 only** (fast): rerun A1d, A5a, A5c for the E4_2022 episode and show before/after mean, min, max, n, excluded, anomalies.
5. **Full rerun, memory-gated.** Before starting the full study, check free RAM with `powershell -NoProfile -Command "(Get-Counter '\Memory\Available MBytes').CounterSamples.CookedValue"`; start only when ≥ 6000 MB (a nightly and another job may be running; poll every 5 minutes, up to 3 hours, and say how long you waited). Keep peak under 3 GB (one year at a time, needed columns, float32). Produce every output the original brief asks for, with the residual-α column, DVWAP120 and GARCH added as axes if cheap (if not, say so; do not block the rerun on them).

## Rules
- Analysis code only (`tools/research/alpha/**`, its tests, diagnostics, report). No product code. No `web/public/data`. No nightly. No git. Never read `.env`. Never stop processes on ports 8181/4173/5197/5198.
- Verdict words only; never REJECTED.
- Append ONE MODEL_WORK_LOG line `attr-satmaps-ds-r3-fix-20261107-001`.
- Final message: the bug (symbols, action, mechanism, file:line), tests, the 2022 before/after table, then the full study's chop edge book top 5 with out-of-episode headline, ablation headline, runtime, RAM wait time, caveats.


## Addendum from the orchestrator's read of r3_bug_repro_2026-11-07.json (7 Nov, 23:30): THREE faults, all must be fixed
1. **Pinned / near-zero-ADR instruments in the universe.** `LIQUIDETF` (price pinned at 1000.00, ADR 0.002%) produced the -698R rows: risk per share 0.0108. Exclude ETFs (use `data.load_etf_symbols`) and any row with ADR20 < 0.5% or risk < 0.25 x ADR20 in price terms; report the exclusion counts. `riskPctLt01` = 89 rows in A1d alone.
2. **Circuit-locked entry bars were filled.** `UNITEDPOLY`, `4THDIM`, `RAJRILTD`, `KEEPLEARN` entered on bars with rawHigh == rawLow == rawClose (locked, lt10cr, ADR 0.1-0.9%). The brief's rule says locked days are unfillable; the sim ignored it. Fix the fill check (high == low, or close at the band limit from `price_bands`), and exclude the whole A5 cohort row when the listing-window bars are mostly locked (> 50% of sessions) - these are not tradeable IPO bases.
3. **Raw/adjusted scale mix on exit.** `RAJRILTD` entry 8.45 (raw), exit 79.80 (adjusted scale, 9.4x) -> +473R; `UNITEDPOLY` scale 11.23. Same fault as diagnosed: one price basis per trade.
After the fix, re-check: the per-variant `absRgt60` must be 0 (anomalies listed separately), `riskPctLt01` 0, and no entry bar with high == low.
