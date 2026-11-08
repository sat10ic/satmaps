# Review of the author's two modules (`reg30_order_drift.py`, `r3_exit_variants.py`), 2026-11-07

Input: code pasted by the owner from the doc author. Not dropped into the repo. Reviewed line by line against `tools/research/alpha/sim.py`, `panel.py`, `studies_chop.py`, the feeds and the house rules. Markers: Certain / Likely.

## Decision
- **Not added as files.** Both would create a **second simulator and a second statistics stack** next to `sim.py` / `studies_chop.py`, with different fill conventions, no costs, no scale handling and no data loaders. Two engines that disagree is the exact failure R3 just hit.
- **Adopted as specifications.** The four exit variants (exact triggers below) go into the R3c brief to be implemented **inside `sim.py`'s `ExitPlan`** (one price scale, one fill convention, tier costs). The Reg 30 module's timestamp/fillability/dual-shock logic goes into the `REG30_DRIFT_STUDY` node as the builder's spec, with the fixes below.

## `reg30_order_drift.py`: findings
| # | Finding | Severity | Fix in our build |
|---|---|---|---|
| 1 | `REGEX_CRORE_VALUE` ends in `\b` after `crore|cr\.?`, so **"crores" (plural) never matches**; most NSE filings write "crores" | Certain, high (regex baseline would under-count) | `crores?|cr\.?` |
| 2 | Composite shock = 0.5·(order/mcap) + 0.5·(annualised order/sales): the two live on different scales (≈0.05–0.5 vs ≈0.1–2), so the sales term dominates | Certain | rank-normalise each within the event sample, then average; report both separately |
| 3 | `upper_circuit` column assumed per bar; the repo has `price_bands.jsonl` (band % per symbol, `upper_limit` null) | Certain | upper limit = prev close × (1 + band); `high == low` remains the primary lock test |
| 4 | Verdict `CONTRADICTED` from a history study (CAAR < −1%, t < −1.5) | Rule conflict | CONTRADICTED is reserved for live forward paper; history negatives are WEAK-IN-STATE/UNPROVEN |
| 5 | `fillable_share < 0.5 → WEAK-IN-STATE` overrides a positive result | Author's kill flag | kept as a separate reported flag, not a verdict override |
| 6 | N_eff from lag-1 autocorrelation of trade returns | Likely wrong for overlapping 20-day event windows | N_eff by clustering events per date (house method in `studies_chop.py`) |
| 7 | `log_study_summary` writes `{ts, node, …}` to MODEL_WORK_LOG via a relative path | Schema mismatch | use the house record (id/completed_at/wave/deliverable/role/model/host_tool/identity_basis/scope), absolute path |
| 8 | `StateVectorL0L7` is eight string labels; nothing computes them | Skeleton | stamp from `market_state_history_asof`, breadth regime, sector RS, shareholding/deals, as R3 does |
| 9 | No PDF fetch/text, no Nifty 500 point-in-time list, no bhav loader | Skeleton (~60% of the node) | builder wires `announcements.jsonl` attachments (polite `nse_http`, cached), bhav store, and a PIT list (prerequisite) |
| 10 | Day-0 logic (filing < 15:30 on a trading day → t, else next session), fillability loop t0+1..t0+5, series EQ only, 5%-of-turnover size cap | Correct | keep |
| 11 | `classify_teacher_post_event_l6`: entries placed after the classifying bar (no look-ahead); shelf high not updated with later bars; `EP_IMMEDIATE` needs d0_ret ≥ 4% and DCR ≥ 0.70 | Minor | update shelf high; keep thresholds as pre-registered |
| 12 | BH-FDR step-up and OLS residual α (plain SEs) | Correct | reuse house implementations |

## `r3_exit_variants.py`: findings
| # | Finding | Severity | Fix |
|---|---|---|---|
| 1 | Duplicate simulator: own gap-through fill, own MTM, no costs (`round_trip_friction_pct` defined, never applied), no corporate-action scale | Certain, structural | implement variants as `ExitPlan` rules in `sim.py` |
| 2 | `risk_per_share = max(entry − stop, 0.5% × entry)` silently floors tiny stops | Likely masks the R3 tiny-risk cases | no floor; tiny-risk rows go to the anomalies list (R3-fix rule) |
| 3 | Luk trim books `0.15 × max(close_r, 3.0)` when triggered intrabar | Optimistic fill | book at the trigger price (+3.5R or the 20%-above-EMA5 level), not 3R minimum |
| 4 | Manas variant needs `sma20`; panel has ema10/21, sma50/150/200 | Certain | add sma20 and ema5 to the panel/sim bars |
| 5 | Stop check precedes trims within a bar (stop-first) | matches house convention | keep |
| 6 | Exits realise at the signal bar's close; house convention is next open | Convention | next open |
| 7 | Variant logic itself (triggers, fractions, MA switches) | reads correctly | adopt as the spec table below |

## Exact exit-variant table (pre-registered for R3c; implement in `sim.py`)
| Variant | Breakeven | Trim | Trail / exit | Extra |
|---|---|---|---|---|
| CHOP_HARVEST_1R_BE (baseline = current archetypes) | at +1R (intrabar) | 1/3 at +1R; 1/3 when high ≥ EMA21 + 2.0 ADR | close < EMA10 → exit | — |
| PRYZBY_LUK_R55 | at +1.5R in CHOPPY, +2.5R in EXPANDING | 15% at the first of: close ≥ 20% above EMA5, or +3.5R (booked at that level) | respected MA (R11: best pullback-hold of EMA10/EMA21/SMA50 over 250 sessions); exit after 2 consecutive closes below | — |
| PRYZBY_LUK_R81 | same | same | same MA; exit when 2 consecutive closes below AND the second close < prior bar low | — |
| MANAS_DUAL_TRAIL_20_10_5 | none; original stop until the rising 20-MA is above it | 60% on a vertical climax (≥ 25% gain in ≤ 4 bars, or close ≥ 22% above EMA5) | SMA20 close trail; EMA10 once gain ≥ 30%; EMA5 after the climax trim; exit on the 2nd consecutive close below the active MA | emergency stop ratchets to the last confirmed 3-bar swing low × 0.998 and is always live |
| SAKATA_CHHIRAG_DERISK_4R | none; original stop kept | day-1 squat: in CHOPPY/FLUSH, if day-1 closes below entry with DCR ≤ 0.25, sell 50%; 25% at +4R (= +1R banked) | 2 consecutive closes below EMA21 | — |
Compare with X-LUK and the rule of thirds already in the grid; all by state; payoff, top-5% share, MAE, drawdown per episode; portfolio at ULTRA_HIGH (2/12/8), 1% and a 0.5% shadow.

## What is good and kept
- The Day-0 / fillability discipline and the dual shock are exactly right.
- The four exit variants are faithful to the manuals (Pryzby 42/44/45, R55 vs R81, Manas §77–81, Sakata x = 1/(m+1), Chhirag +4R) and give R3c precise, pre-registrable rules instead of prose.
- The verdict words (minus the CONTRADICTED misuse) match the house standard.
