# ENGINE CORE AUDIT — Wave 3 (simulator → edge table → gates.json)

Date: 2026-09-27 · Auditor: claude-opus-5-5 (adversarial, read-only) · Attribution-ID: -160
Scope: `history/signals_16y`, `regime_16y`, `trades_16y*` parquet + receipts, `tools/trade_sim.py`,
`tools/build_edge_table_v2.py`, `tools/derive_r_clean.py`, `tools/slippage_ladder.py`,
`tools/build_gates_json.py`, `config/gates.json` v1, edge-table reports V3/V4, master spec §4.5–4.6, §11.1, §11.3.
Analysis scripts (throwaway, not in the repo): session scratchpad `load.py, cells.py, conc.py, disc.py, e2ca.py, mt.py, s2.py`.

**Verdict: NOT SAFE to wire `config/gates.json` into the UI as a "measured edge" stamp.**
It encodes the 172-cell run. That run was scored on a gross, cost-free R column that also ignores partial exits.
The after-cost truth is 74 cells. Most of those 74 fail era stability, multiple-testing control, or executability.

---

## 0. Findings table (severity-ranked)

| # | Sev | Finding | Evidence |
|---|---|---|---|
| F1 | **BLOCKER** | gates.json was built from the **r_geo_floored** run (172 KEEP). `r_geo` = `(exit−fill)/(fill−stop)`: it has **zero costs** and ignores partial exits. The spec's keep rule is on Net R. | `design/data/EDGE_TABLE_V2_CELLS.json` → `r_column: r_geo_floored`, config #9; `gates.json.provenance.cells_source` = that file; `derive_r_clean.py:103` |
| F2 | **BLOCKER** | `r_geo` gets the partial policies wrong. In 95,021 of 95,361 P3 rows with a partial, r_geo differs from the simulator's gross_r, and it overstates R by a mean **+0.24R** (P5: +0.32R). This is why P2≡P3 and P4≡P5 print identically in the V3 table. | cells.py output; V3 report rows `EP/BEAR/E2/P2 = P3 = +0.6858` |
| F3 | **BLOCKER** | The admission "slippage ladder" is a different test from the edge table. It runs on r_geo (without the 0.35% cost), uses **all years 2010–2026** (no validation filter), uses an **iid** bootstrap instead of month blocks, and charges each cell at its dominant bucket's rate. 9 of the 60 admitted cells fail the correct net-R KEEP test. | `slippage_ladder.py:83-102, 145-229` (no session filter); `SLIPPAGE_LADDER.json r_column=r_geo_floored` |
| F4 | **BLOCKER** | **Era instability.** 45 of the 74 net-R KEEP cells have a **negative discovery (2010–19) mean**. The top cell, UNDERCUT_RALLY/BEAR/E2/P6, runs −0.48R (ciLo −0.60) over 4,284 discovery trades. Validation profit sits mostly in 2020–22, and 5 of the top 10 cells have a 2023–26 ciLo ≤ 0. | disc.py, conc.py (§7) |
| F5 | **BLOCKER** | **The E2 edge is the close→next-open gap.** Across the E2 KEEP rows (P1/P6/P7, 32,149 rows), the mean net R filled at the close is +0.291R. The overnight move alone is +0.314R. Filled at the next open, net R falls to **+0.013R**. So E2 pays only if the owner can buy *at the official close*, which on NSE means the post-close session. `Assumption:` that is feasible for his broker and names — tell me if wrong. | e2ca.py (§2) |
| F6 | **BLOCKER** | **Multiple testing is uncontrolled.** 532 testable cells, 90% two-sided CI. About 26.6 false KEEPs are expected by chance if the cells were independent. On net R, BH q=0.05 leaves **18** (bootstrap p) or **12** (normal approx). Holm leaves **5**, and all 5 are BASE_ON_BASE/BULL/E2 with different exits, which is one finding. | cells.py, mt.py (§6) |
| F7 | MAJOR | **Prices are unadjusted for corporate actions.** INFY, RELIANCE, TCS, HDFCBANK and WIPRO bonus/split days show about a −50% open against an unadjusted prior close. 2,343 panel rows open ≤ −30% (NSE bands cap at 20%). Between 6,760 and 20,505 filled trades span such a day, with mean gross −5.1R (fake stop-outs). 1,128 of them are in net-KEEP validation cells. | panel.py, e2ca.py (§3) |
| F8 | MAJOR | **Circuits are not modelled.** 8.27% of E2 stop exits (9,181 / 111,074) land on a locked bar (h==l). The sim books the stop or open price where no sell could fill. The spec §11.3 "circuit fills" are not implemented. | `trade_sim.py:246-262`; e2ca.py |
| F9 | MAJOR | **The validation split was reused.** 7 edge-table runs (#3–#9) scored the same 2020+ split while the R column was switched. Spec §4.5 says "used once per version". | `design/data/CONFIG_COUNTER.json` |
| F10 | MAJOR | Pillar A prerequisites are unmet: no replay validation, no leakage-shift test, no ablation. GATE_CHANGELOG admits this itself. | `GATE_CHANGELOG.md` last paragraph |
| F11 | MAJOR | BZ-series names (non-compliant/suspension-risk) are included: 38,367 filled trades. BE (T2T) accounts for 419,664. | e2ca.py |
| F12 | MAJOR | The KEEP set depends on the bootstrap seed. My seed-7 rerun of the r_geo column gives 168 KEEP, against 172 at seed 42. | cells.py |
| F13 | MINOR | File naming is inverted. "V4" is config #7 (19:12, net R, 74). "V3" is config #9 (21:24, r_geo, 172). Both carry the header "Edge Table V2". | report headers |
| F14 | MINOR | E1 cancels a gap-up above trigger + 0.5·ADR. A broker SL-M order would fill, so the owner must cancel pre-open by hand. | `trade_sim.py:151-163` |
| F15 | MINOR | 23,156 trades still OPEN at the data end are dropped, which censors late-2026 winners. P6 is labelled "use_be" but never moves the stop to breakeven. | receipt; `trade_sim.py:86, 317-321` |

---

## 1. 74 vs 172 — which run, which column, which is right

| | 74 KEEP / 458 REJECT / 98 INSUFF | 172 KEEP / 360 / 98 |
|---|---|---|
| Run | `build_edge_table_v2.py` config **#7**, 2026-09-26 19:12 | config **#9**, 2026-09-26 21:24 |
| Artefacts | `history/edge_table_v4.json`, `REPORT_EDGE_TABLE_V4_…md` | `history/edge_table_v3.json`, `design/data/EDGE_TABLE_V2_CELLS.json`, `REPORT_EDGE_TABLE_V3_…md`, `REPORT_EDGE_V3_…md` |
| R column | `net_r_floored` (after 0.35% + bucket slippage, 0.10-ADR risk floor). `Likely:` the v4 json carries no `r_column` field, but my recompute on net_r_floored reproduces it exactly. | `r_geo_floored` (gross, no cost, partial-blind) — sidecar field `r_column` |
| In gates.json? | no | **yes**. `admission_tally.source_tally = 172`, then 60 admitted after the ladder (151 tested → 60 survive 1x) |

**Which is correct per spec:** the keep rule is "validation mean **Net** R, ciLo > 0, n ≥ 250" (§4.6/§11.1, and the reports' own header). So **74 is the correct count** (Certain, given the column definitions). The "corrected R" story rested on a false premise. `derive_r_clean` receipt: `net_r_matches_declared_after_cost_formula: 1.0`. net_r was never defective; the 0.014% mismatch was the cost term (DEC-034). Replacing it with r_geo removed the costs.

**Second-route recompute.** I wrote an independent month-block bootstrap (seed 7, 2000 resamples) over `trades_16y_r_clean.parquet`, filled rows, sessions ≥ 2020-01-01.
- Full tally, net_r_floored: **74 / 458 / 98**, which matches V4 exactly.
- Full tally, r_geo_floored: 168 / 364 / 98 (V3 shows 172; the 4 borderline cells flip with the seed).
- Full tally, gross_r_floored: 167 / 365 / 98.

| cell | sidecar r_geo (gates) | mine r_geo | mine gross_r | mine net_r (= V4) |
|---|---|---|---|---|
| UNDERCUT_RALLY/BEAR/E2/P6 | n 2222, +0.844, lo +0.476 | +0.844, lo +0.471 | +0.844, lo +0.471 | **+0.654, lo +0.274** KEEP |
| EP/BEAR/E2/P3 | n 645, +0.686, lo +0.266 | +0.686, lo +0.264 | **+0.543** (partial fixed) | **+0.391, lo +0.088** KEEP |
| FLAT_BASE_CHEAT/BULL/E1/P6 | n 8151, +0.426, lo +0.249 | +0.426, lo +0.255 | +0.426 | **+0.268, lo +0.067** KEEP |
| HVC_RECLAIM/BULL/E1/P6 | n 21186, +0.275, lo +0.170 | +0.275, lo +0.158 | +0.275 | **+0.187, lo +0.072** KEEP |

The means match to 4 dp. The lower bounds differ only by seed. The EP/P3 row shows the partial-exit error: r_geo +0.686 against true gross +0.543.

Overlap: gates.json admits 60 cells, and 51 of them are net-KEEP. The 9 admitted cells that fail net R are FLAT_BASE_CHEAT/BULL/E1/{P1,P2,P3,P7}, FLAT_BASE_CHEAT/BULL/E3/{P1,P6,P7}, FLAT_BASE_CHEAT/CHOP/E3/P1 and EP/CHOP/E2/P7. Every `mean_val` in gates.json (and its `policy_matrix`) is gross r_geo. The UI would display gross R as the edge.

## 2. Look-ahead / leakage

- **Signal tape** (`build_signals_16y.py:252-588`): rolling windows end at t (`roll` fills `out[w-1:]`), `shift(k)` only looks back, `detect_base` gates on bars as of t (:328-363). **No forward reference found** in the 10 detectors. The tape carries fwd/mfe/mae columns; the simulator reads only panel o/h/l/c/ema10 (`trade_sim.py:436-443`). `Likely:` no leakage. `Unverified:` the spec's leakage-shift test has not been run.
- **regime_fc**: `_fc` means the **full-corpus causal replay** (`build_history_breadth.py:6-9, 59-65, 708-723`). It is % of names above their 50-DMA at session t, with BULL ≥ 60, BEAR ≤ 40 (`regime_from_series` :490-518), and uses only sessions ≤ t. The regime is known only after day t's close. That is consistent with an E2 close fill and conservative for E1/E3. `Likely:` causal (code read; I did not replay it).
- **E2 fill** (`trade_sim.py:165-172`): fills at the signal-day close when `c ≥ trigger` and `c ≥ l + 0.7(h−l)`. `fill == signal close` on 100% of E2 rows (checked). This is not a data leak, because qualifying and filling on the same close is internally consistent. For EP and UNDERCUT_RALLY, though, trigger = the day's high (`build_signals_16y.py:390, 518`), so E2 requires close == high. **The measured edge lives in the overnight gap:**

| E2 KEEP cell (validation) | n | net R at close | overnight R | net R at next open |
|---|---|---|---|---|
| UNDERCUT_RALLY/BEAR/P6 | 2222 | +0.654 | +0.236 | +0.458 |
| BASE_ON_BASE/BULL/P6 | 2227 | +0.478 | +0.205 | +0.247 |
| EP/BULL/P6 | 2276 | +0.304 | +0.510 | **−0.144** |
| EP/BEAR/P6 | 643 | +0.656 | +0.540 | +0.101 |
| BASE_ON_BASE/BULL/P1 | 2239 | +0.186 | +0.204 | −0.012 |
| all E2 KEEP rows, P1/P6/P7 | 32,149 | +0.291 | +0.314 | **+0.013** |

The next-open column is an approximation: fill = next open, exit and stop unchanged, rows whose open is below the stop dropped. `Assumption:` NSE's post-close session (15:40–16:00, trades at the closing price) makes a close fill possible. Its fill rates in small caps are unmeasured — tell me if wrong.
- **E1 buy-stop with a gap** (:151-163): opens at or above trigger fill at the open only if the open ≤ trigger·(1 + 0.5·ADR%); otherwise the order is cancelled. An intraday cross fills at trigger × 1.001. No look-ahead.
- **Stops**: a gap through the stop fills at the open, and the stop wins any same-bar tie (:246-262). This is conservative.
- **P6 trail** uses lows from bars strictly before the current bar (:308-315). No hindsight.

## 3. Corporate actions

**Prices are unadjusted (Certain).** The panel's `prev_close` equals the prior row's close on 98.66% of rows, so it is not NSE's adjusted previous close. Known ex-dates:
- INFY 2018-09-04: 1434.25 → open 722
- RELIANCE 2017-09-07: 1645.4 → 823
- TCS 2018-05-31: 3514 → 1734
- HDFCBANK 2019-09-19: 2187.75 → 1099.9
- RELIANCE 2024-10-28: 2655.7 → 1337
- WIPRO 2024-12-03: 584.55 → 295.35

Nothing adjusts them before signals, indicators or P&L. (`build_signals_16y.py:657` computes RS from `c/prev_close`, which is unadjusted as well.)

Quantified with open/prior-close ≤ −30% as the proxy. `Likely:` these are corporate actions, because stock bands are ≤ 20%; a few will be relistings or no-band days.
- 2,343 such panel rows, 1,517 of them ≤ −45%.
- Filled trades spanning one: **6,760** (E2 exact) to **20,505** (upper bound, E1/E3 fill-day unknown), out of 6,040,069. Mean gross R is −5.1; 75% are "gap through the stop". 1,128 are in net-KEEP validation cells.
- 3,092 of 595,904 distinct signals have such a gap in their prior 60 sessions, which contaminates pivots, EMAs and RS.

Direction: mostly fake losses, so cell means are biased *down*. The contamination of stops and pivots in the live drawer is a separate, UI-facing defect.

## 4. Costs and slippage

`net_r = gross_r − (0.35% + 2 × bucket slippage) × fill/(fill−stop)` (`trade_sim.py:58-59, 512-513`). The bucket slippage per side is ₹0.5–2 Cr 0.50%, 2–5 Cr 0.30%, 5–10 Cr 0.15%, 10–50 Cr 0.05%, 50+ Cr 0.02%. So the spec §11.3 ladder at 1x is **already inside net_r**. `Likely:` the statutory delivery costs are:
- STT 0.1% on each side
- stamp 0.015% on the buy
- exchange fees about 0.003% on each side
- SEBI fee, and GST on fees
- DP charge of about ₹15 per sell

That totals roughly 0.25–0.30% for zero-brokerage tickets of ₹30k or more, so 0.35% is adequate. The mean cost drag on validation trades is 0.167R.

The gates.json cells carry **no cost** (r_geo). The spec's 2x sensitivity on the 74 net-KEEP cells (extra slippage on top, month-block CI) leaves **31 of 74**. Not modelled: order size against ADTV (the 1%-of-ADTV cap), and circuit-locked exits (§5).

## 5. Survivorship / universe / circuits

- **Survivorship:** the panel has 4,317 symbols. 1,172 last traded before 2025-01-01 and 630 before 2020. Delisted and suspended names are present for their live periods. `Likely:` survivorship-free, since the panel is built from bhavcopy.
- **Series:** EQ 5.58M, BE 419,664 and BZ 38,367 filled trades. BZ should be excluded. BE (T2T) is fine for delivery swing trades.
- **Circuits:** there is no circuit logic in `trade_sim.py`. 9,181 of 111,074 (8.27%) E2 stop exits fall on an h==l bar, where the modelled exit price was not available.

## 6. Statistics

- Tests: 532 cells with n ≥ 250, each at a 90% two-sided CI (5% one-sided). If all were null and independent, **26.6** false KEEPs are expected. There is no FDR, Holm or deflated control anywhere in `build_edge_table_v2.py`.
- BH on the one-sided bootstrap p (floored at 1/2000):
  - r_geo: 115 cells at q=.05, 145 at q=.10
  - **net_r: 18 at q=.05, 38 at q=.10**
- Normal approximation on net_r (z = mean / block SE):
  - BH q=.05: 12
  - **Holm: 5**, all BASE_ON_BASE/BULL/E2 (P6, P5, P4, P3, P1)
- Dependence:
  - The 7 policies × 3 styles re-score the same signals, so the cells are highly correlated and the effective number of independent findings is far below the cell count.
  - Month blocks capture within-month clustering, but not regime persistence across months (for example the Apr–Dec 2020 rebound).
  - The validation split was reused across 7 runs (F9).

## 7. Concentration — top 10 net-KEEP cells by ciLo

| cell | disc 2010–19 mean (lo) | 2020–22 mean (lo) | 2023–26 mean (lo) | top-5 names share of R | Mar–Jun 2020 share | ex-Mar–Jun-2020 mean (lo) |
|---|---|---|---|---|---|---|
| BASE_ON_BASE/BULL/E2/P6 | +0.073 (−0.093) | +0.611 (+0.372) | +0.266 (+0.142) | 23% | 16% | +0.439 (+0.274) |
| EP/BEAR/E2/P6 | −0.099 (−0.249) | +1.141 (+0.478) | +0.272 (**−0.008**) | 52% | 28% | +0.518 (+0.218) |
| UNDERCUT_RALLY/BEAR/E2/P6 | **−0.480 (−0.599)** | +1.015 (+0.383) | +0.253 (+0.027) | 38% | **49%** | +0.392 (+0.134) |
| BASE_ON_BASE/CHOP/E2/P6 | +0.199 (+0.058) | +0.901 (+0.492) | +0.144 (**−0.046**) | 23% | 7% | +0.518 (+0.244) |
| HVC_RECLAIM/BEAR/E2/P6 | −0.862 (−1.878) | +1.242 (+0.399) | +0.217 (**−0.069**) | **67%** | **54%** | +0.380 (+0.111) |
| BASE_ON_BASE/BEAR/E2/P6 | −0.420 (−1.339) | +0.662 (+0.336) | +0.253 (+0.031) | 35% | 13% | +0.430 (+0.214) |
| BASE_ON_BASE/BULL/E2/P2 | +0.050 (−0.063) | +0.610 (+0.365) | +0.040 (**−0.038**) | 47% | 13% | +0.372 (+0.178) |
| UNDERCUT_RALLY/BULL/E2/P6 | −0.145 (−0.419) | +0.163 (**−0.157**) | +0.981 (+0.505) | 37% | 13% | +0.453 (+0.143) |
| BASE_ON_BASE/BULL/E2/P3 | +0.049 (−0.057) | +0.500 (+0.315) | +0.042 (**−0.030**) | 39% | 15% | +0.303 (+0.153) |
| BASE_ON_BASE/BULL/E2/P4 | +0.077 (−0.001) | +0.357 (+0.214) | +0.079 (+0.009) | 38% | 15% | +0.235 (+0.125) |

In 6 of the 10, one validation sub-era has ciLo ≤ 0. Across all 74 net-KEEP cells, 45 have a discovery mean ≤ 0, and only 29 are positive in both discovery and 2023–26. Removing Mar–Jun 2020 alone does not kill the cells. What drives them is the 2020–22 small-cap bull era, and the discovery decade contradicts them.

## 8. P6 and E2 — exact definitions (from code)

- **E2** (`trade_sim.py:165-172`): buy at the signal-day close iff `close ≥ trigger AND close ≥ low + 0.7·(high−low)` (and high > low). The exit walk starts on the next bar with no deferral. For EP and UNDERCUT_RALLY, trigger = the signal-day high (`build_signals_16y.py:390, 518`). For the other families it is the published base pivot.
- **P6** (`POLICY_OPTS` :86, `POLICY_HOLD` 63, logic :308-321):
  - The initial stop is the signal's stop.
  - Once a close ≥ fill + 1R occurs, the trail is armed. From the next bar, stop = max(stop, min(low of the 3 prior closed bars)).
  - There is no target and no partial.
  - Exit at the stop (gap → open), or at the close of session 63; the trade stays OPEN if the data runs out.
  - The stop is never moved to breakeven, despite `use_be: True`.
- **No hindsight** (Certain from code): the trail uses completed bars only, the exit is never at the highest close, and the target is unused (`resolve_plan_target` is informational only, :103-123).

## 9. Verdict

**NOT SAFE.** Blockers:
1. gates.json scores gross, cost-free R that is wrong for partial exits (F1, F2). The displayed "mean R" overstates the true after-cost figure by about 0.1–0.3R.
2. Admission uses a non-validation, iid, cost-light ladder (F3). 9 of the 60 admitted cells fail net R.
3. Era instability (F4): 45 of 74 cells lose money in 2010–19.
4. The E2 edge is the overnight gap (F5). It is not executable at the next open, and at the close its fills are unproven.
5. There is no multiple-testing control (F6). Holm leaves one family×regime×style.

### Minimal fix list (in order)
1. Rebuild `EDGE_TABLE_V2_CELLS.json` on **net_r_floored**. Delete r_geo from every admission path, or restrict it to diagnostics.
2. Make the slippage/2x ladder run on the validation split, with month-block CIs, on net_r (its 1x is already inside net_r, so run 2x only).
3. Add discovery-sign consistency to the keep rule (discovery mean > 0 and both validation sub-eras with mean > 0). Add BH q=0.10 across cells, and collapse same-signal policy variants into one finding.
4. Re-score E2 with a next-open fill arm (E2b) and show both. Promote E2 only if the owner confirms post-close-session execution.
5. Adjust prices for corporate actions: NSE CA file, or a ratio from the bhavcopy PREVCLOSE field. Until then, drop trades and signals within ±60 sessions of a ≤ −30% open.
6. Circuit rule: when the exit bar has h==l and is at or below the stop, roll the exit to the next tradable open. Exclude the BZ series.
7. Freeze the new config as a version, run it once on validation, and run the §11.2 leakage-shift test and a replay spot-check. Only then stamp gates.json v2.
8. Until then the UI may show "research only — not a measured edge". `Unverified:` whether any current UI surface already reads gates.json `mean_val`.

## Risks
- The next-open refill (§2) is an approximation. Exit prices were not re-walked from the new fill, and trades whose open was at or below the stop were dropped (208 rows). Its direction is robust; its magnitude is not exact.
- The corporate-action proxy (≤ −30% open) will include a few genuine crashes and relistings, and it misses small ratios such as 2:3 bonuses, which open at about −40%.
- Bootstrap lower bounds shift with the seed (F12). Cells near ciLo = 0 in my tables can flip.
- `Likely:` the statutory cost figures in §4 are from memory of 2024–25 NSE/SEBI schedules and were not re-fetched.
