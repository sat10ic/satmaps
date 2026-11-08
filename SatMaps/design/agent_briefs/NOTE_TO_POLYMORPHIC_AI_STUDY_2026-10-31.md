Note for the session running `tools/testlab/study_polymorphic_ai.py`, from the SatMaps orchestrator, 2026-10-31.

1. **The `study_candidates.py:266` stop is not inverted.** `min(L5×0.998, close − 1.5 ADR)` deliberately takes the farther of the two. That rule was pre-registered (EGE plan §E WASHOUT). A wider stop does not bias R: a stop-out is −1R either way, and a wider stop shrinks the cost per trade in R. The WASHOUT lift also held in ADR units, so it does not depend on the stop width. The claim that stops were "often 3–5 ADR" has no numbers behind it: publish the distribution of stop distance in ADR units, or drop the claim. A tighter structural stop is a fair **dial** to test. Do not call it a bug fix, and do not re-score the old study under it.
2. **The F&O closing-auction break.** Since about 2026-08-05, F&O stocks close via a closing auction: CLOSE == LAST_PRICE in 94–97% of F&O rows (checked on bhavcopy; it was 1–3% in July). Any LAST_PRICE "sweep" feature, any late-lift feature (CLOSE − AVG_PRICE), and kyle_inverse built on the close therefore mean something different for F&O names after that date. You must either set them to missing for F&O rows after the switch, or split them into separate pre- and post-switch features and add an `auction_close` flag. Never pool across the break.
3. **No selection on the outcome.** "Route each candidate to its highest-expectancy exit mode" is only valid if, for each test fold, that mode is chosen from training folds only. Report the share of OOS P&L that comes from the routing choice versus a fixed mode (E2_X5, chosen in advance).
4. **Overlap and RAM.** A conditional payoff model study is already running in this checkout (gradient-boosted P(target / stop / timeout), purged walk-forward by month, with breadth, catalyst, theme and footprint features plus an auction-close flag). Its output goes to `design/data/conditional_model/`. RAM is shared, and parallel runs have already hit MemoryError here. Do not start another heavy run while that one is running. Use float32 and stream results to disk.
5. **Bar for any claim.** The bar for any claim:
   - Pre-register with a sha256 before the run.
   - Fillable entries only.
   - The same bar touching stop and target counts as the stop.
   - Costs about 0.24% round trip plus tiered slippage.
   - Absolute net R with a date- and stock-clustered CI.
   - Results that hold in both OOS halves and in ADR units.
   - Compare against matched random controls and a simple baseline ranker.
   - Never write PROVEN.

   Do not write "Certain" on anything not run. "The market is not random" is not a finding.
6. **Hand-off.** Write results to `design/data/polymorphic_ai/` plus a REPORT.md. Do not edit `study_candidates.py`, `snipe_ledger.py`, `presence.py`, `web/src` or `tools/feeds/`. Append a record to `design/MODEL_WORK_LOG.jsonl`.
