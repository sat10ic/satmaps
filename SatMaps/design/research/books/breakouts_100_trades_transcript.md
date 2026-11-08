# "I Traded 100 Breakouts to Find Out What Actually Works" — rule ledger (NSE practitioner)

Source: `C:\Users\satta\Downloads\NoteGPT_Transcript_I Traded 100 Breakouts to Find Out What Actually Works.txt` (542 lines, read in full 2026-10-31). Indian retail swing trader reviewing ~100 of his own NSE breakout trades over ~4 quarters (Zerodha). Self-described "not SEBI registered", learner.

**Evidence grade: C** (single practitioner, self-reported, unaudited). Reported: 19% ROI in one quarter despite 5–6 consecutive losses; Sep–Oct (bear pocket) ≈ breakeven (net realised ~₹3,000) with the most losing trades. **Strong hindsight bias:** most "you could have entered here" examples are picked after the outcome; the failures he shows are mostly his own off-system trades. Treat every rule as a hypothesis for the funnel, never as tested.

Status vs SatMaps: **EXISTING** (already built/tested) · **VARIANT** (we have it, different dials) · **NEW** (not yet in any lane/queue). Timestamps refer to the transcript; "part 1" = lines 1–379 (read before the 31-Oct context break; no timestamps carried).

## A. Entry rules

| # | Rule (paraphrased) | Where | SatMaps status | Disposition |
|---|---|---|---|---|
| A1 | Never buy the breakout candle itself; wait for confirmation. "First day you don't trade, second day observe, third day you get a confirmation." | part 1; 01:16:50 | VARIANT — our breakout family enters E1 buy-stop / E2 next open on the breakout; Phase 1: breakout chase in chop −0.14R | → family BREAKOUT_CONFIRMED (new entry version: enter only after a confirmation bar 1–3 sessions after the breakout) |
| A2 | Confirmation signal (a): bottoming tail / hammer after the breakout, stop under it | part 1; 01:02:39, 01:04:24, 01:17:49, 01:18:17 | VARIANT — dials engine confirmation dial has "rejection wick" | → dial `confirm=hammer_after_bo` |
| A3 | Confirmation (b): bullish engulfing, often after narrow-range candles | part 1; 01:08:35, 01:11:55 | VARIANT — dial "engulfing" exists; NR precondition is new | → dial `confirm=engulf(+NR prior)` |
| A4 | Confirmation (c): gap up after the breakout ("sign of strength"); skip if the stop under the gap is too wide | part 1; 01:08:07, 01:16:50, 01:19:20 | VARIANT — `gap_go_eod_at` planned (EGE §C) | → dial `confirm=gap_up`, max-stop cap |
| A5 | Confirmation (d): pullback and bounce off the MAs after the breakout | part 1; 01:13:25 | VARIANT — MA-pullback lane / trend-pullback setup | → dial `confirm=ma_bounce` |
| A6 | Confirmation (e): reclaim of the MA after a failed breakout | part 1; 01:15:22 (failed in bad pocket) | VARIANT — EMA50 break-retest (Gemini §C) | → dial `confirm=ma_reclaim` |
| A7 | Context: prior move of 30–100% in 1–3 months (≥30%), then base/flag, then breakout on volume (Qullamägi) | part 1; 01:10:55 | VARIANT — Qullamägi flag named version in dials v2 addendum; our flag detector uses pole ≥3 ADR | → named-version prior-move dial {30%, 3 ADR-normalised}; mark 30% as US/practitioner threshold |
| A8 | Clean breakout candle: solid body, no upper wick (wick = supply); avoid breakouts with a wick | part 1; 00:59:35 (Rupa, wick → stopped) | NEW as a filter (we have DCR) | → dial `bo_candle: DCR ≥ {0.7, 0.85}` |
| A9 | Tight contracting base (VCP), slanting resistance preferred; avoid loose bases; never anticipate | part 1; 00:58:31 (V2 Retail "pathetic base"), 01:16:50 | VARIANT — VCP/tight base in TIGHT_BASE lane | → axis `base_tightness` |
| A10 | No trades inside the base or "in the middle of nowhere" (MA-bounce guesses inside a base lost repeatedly) | 01:01:25–01:02:42, 01:07:12–01:08:07, 01:16:20 | CONFLICT with our MA-pullback / WASHOUT lanes (WASHOUT is our only robust lift) | → conflict G1 |
| A11 | Big volume alone = "be alert", not an entry; wait for trend + base | 01:21:45 | EXISTING — matches Presence = WATCH (buy-stop −0.07R) | → supports current Presence call; no change |
| A12 | GTT / resting buy-stop at the breakout level failed repeatedly (filled then stopped next day) | 01:19:20–01:20:48, 01:21:16 | EXISTING evidence agrees: E1 buy-stop on presence −0.07R; breakout chase −0.14R | → entry version E1-at-level marked as baseline to beat, not default |
| A13 | Sector cluster: several stocks of one sector breaking out together (sugars) = money flowing in | 01:19:20 | EXISTING — theme_FT IC +0.0249 (NW t 2.96) | → axis `theme_breakouts_count` on BREAKOUT_CONFIRMED |
| A14 | Avoid large caps (small moves); CAN SLIM quarterly EPS + sales growth filter | part 1 | NEW filter (fundamentals feed partial) | → axes `cap_tier`, `eps_sales_growth` (DEFER until results backfill) |
| A15 | Avoid stocks under overhead distribution / far from 52-week high | part 1 | VARIANT — RS / near-high gates exist | → axis `dist_from_52wh` |
| A16 | Pyramid on later confirmations (second hammer/engulfing in trend) | part 1; 01:04:51, 01:08:35 | NEW | → exit/management version `add_on_reconfirm` |

## B. Exit / management

| # | Rule | Where | Status | Disposition |
|---|---|---|---|---|
| B1 | Stop ≈ 4–4.5% (earlier 6.25%); tiny 1.8–2.5% intraday stops got hit | part 1; 01:02:39, 01:04:02, 01:04:24, 01:17:49 | VARIANT — we use ADR-based stops | → named version uses fixed 4.5% ("as taught"); lab version uses ADR-equivalent; compare both |
| B2 | Target ≈ 12–14% | part 1; 01:08:35, 01:13:54 | VARIANT | → exit version `fixed_pct_12` vs R-multiples |
| B3 | Sell 1/3–1/2 after 3–5 days, stop to breakeven; offload every ~3 days if not moving (Qullamägi) | part 1; 01:12:57 | VARIANT — X3 thirds; breakeven conflict at `archetypes.py:328` | → exit version `qull_partials_3d_BE` |
| B4 | Time stop: no move in 3–4 days → out ("winning horses never go back to the starting point" — Zanger) | part 1; 01:12:57–01:13:25 | VARIANT — time-exit dial {5,10,20} | → add time exit {3,4} sessions with "no progress" condition |
| B5 | Don't take profit at 6–7% for instant gratification; let the runner run | 00:58:31 | VARIANT — let-run tranche X5 | → exit version keeps last tranche on trail |
| B6 | Gap-down after a confirmed entry can cost 2–3R; be prepared | 01:10:55 | EXISTING — gap scenarios 8/12/20% in W0 | → report gap-through-stop share for this family |

## C. Regime / "pockets"

| # | Rule | Where | Status | Disposition |
|---|---|---|---|---|
| C1 | Trade only in favourable pockets: Nifty **and midcap index** above their MAs, often after an oversold pivot with broad participation; Zanger trades 2–3 pockets a year | part 1; 01:11:55 (Aug-11/12 favourable) | VARIANT — regime engine (FLUSH/STRIKE/RECOVERY/NORMAL); midcap-index MA condition is new | → axis `pocket_on` = Nifty>MA & Midcap>MA |
| C2 | Index trend-line break = broader market not supportive; stop new entries | 01:09:34 | NEW | → axis `index_trendline_broken` (detector needed) |
| C3 | Stop trading after consecutive breakout failures (market telling you) | part 1; 01:12:57, 01:13:25 | NEW as a live brake | → axis `recent_bo_failure_rate` (universe-level, as-of) + process rule in WS5 brake |
| C4 | In bad pockets almost every pattern failed, incl. perfect ones (Sep–Oct 2026 examples) | 01:00:01, 01:11:26, 01:15:22–01:16:47, 01:19:20 | EXISTING evidence agrees: Phase 1 breakout −0.14R in chop, momentum-in-STRIKE −0.24R | → BREAKOUT_CONFIRMED must be reported per regime; STAND ASIDE default outside pockets |
| C5 | Bad pocket: small "tracking position" with ~2% stop, add only if it works | 01:20:47 | EXISTING — experiment sleeve at 0.25× risk (W0) | → process rule, maps to sleeve |

## D. Process / risk

| # | Rule | Where | Disposition |
|---|---|---|---|
| D1 | 5–6 positions max | part 1 | → mandate check (BAL 6 / HIGH 6 / ULTRA 8 — consistent) |
| D2 | Scale account gradually (1× → 5× → 20×) as the system proves itself | part 1 | → process rule: mandate upgrade only on forward evidence |
| D3 | Size experiments small so losing streaks don't blow up the account | 01:09:34–01:10:26 | → experiment sleeve (exists) |
| D4 | Keep it simple: daily-chart, end-of-day decisions; intraday range-high / ORB entries were noise and lost for him | 01:00:29–01:01:25, 01:03:34, 01:05:23, 01:22:44 | → conflict G2 |
| D5 | Copying Martin Luk (≈20% hit rate, very high returns) failed for him, partly because he tried it in a bear market; a system must fit the trader | 01:05:46–01:07:37 | → note in modern-traders catalogue: Luk's system requires fast rotation + loss tolerance; test, don't copy |

## E. Conflicts to settle by test (not by opinion)

- **G1 — "no trades inside the base" vs our only robust lift (WASHOUT, a buy-the-dip in strong stocks) and MA-pullback lanes.** Settle: BREAKOUT_CONFIRMED vs WASHOUT vs MA-pullback, same regime cells, absolute net R after costs.
- **G2 — "intraday ORB is noise" vs the owner's intraday ask (W9).** His sample is one person in a bear pocket with 1.8–2.5% stops. Settle in Stage 4 with Dhan bars; keep ORB in the intraday queue, report stop-size sensitivity.
- **G3 — fixed 4.5% stop vs ADR-based stop.** A 4.5% stop is < 1 ADR on volatile smallcaps and > 2 ADR on large caps. Settle: both versions in the funnel.
- **G4 — breakeven after the partial (Qullamägi) vs Pryzby / `archetypes.py:328`.** Already in the conflict list; this adds a third source.

## F. What goes where

1. **Dials engine named version `BO100_CONFIRM` (as taught):** setup = breakout of a base after a ≥30% prior move in ≤3 months; skip the breakout bar; enter next open after the first confirmation bar (hammer / engulfing / gap-up / MA bounce / MA reclaim) within 1–3 sessions; breakout candle DCR ≥ 0.7; stop 4.5% below entry (hard); sell 1/3 at day 3–5 and move stop to breakeven; time stop if no progress by day 3–4; remaining on a 10/20-EMA trail or 12–14% target; filter = pocket_on. Lab twin uses ADR stop.
2. **Master catalogue:** family BREAKOUT_CONFIRMED (aliases: breakout-and-confirm, Qullamägi breakout entry, "day-3 entry"); axes C1–C3, A13–A15; exit versions B3–B5, A16.
3. **WS5 brake:** C3 consecutive-failure brake, D2 progressive scaling.
4. **No change:** Presence stays WATCH (A11/A12 agree).
