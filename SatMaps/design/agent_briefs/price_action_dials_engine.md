PRICE-ACTION "DIALS" ENGINE for NSE — a large-scale, honest test of price-action and SMC concepts. Adapted from a published method (YouTube, "Brendan": ~100k price-action variants on 5 years of NQ/ES 1-minute data, layered harness, random-line controls, same-bar stop-first, locked 2-year holdout, cross-market consistency). His headline findings are claims to RE-TEST on NSE, not facts: levels beat random lines (51.1% hold); extra touches did not strengthen a level (1 touch +9 pp vs random, 4 touches +6.1 pp; 3+ touches broke more); **flip zones** (old resistance becomes support, first retest) were strongest (+11.5 / +10.9 pp); **change of character (CHoCH) without a prior sweep**, entry at the close, stop past the last swing, 1R target, on the 4-hour chart, was the only setup that held in the locked years (39 of 48 standard versions profitable); waiting for a sweep first lost out of sample; a confirmation candle helped on one market; a close-based stop was worse than a hard stop; higher timeframes had far more profitable versions (4h ~45% vs 1-min ~9%); skipping trades in the direction of a 3-day run helped; win rate correlated only 0.27 with profit.

Deliverables: `tools/testlab/pa_dials/` package (`levels.py`, `structure.py`, `setups.py`, `engine.py`, `funnel.py`, `report.py`), tests `tools/testlab/test_pa_dials.py`, outputs `design/data/pa_dials/{prereg.json,funnel.json,results.parquet or .json}`, report `design/PA_DIALS_STUDY_2026-11.md`. Exploratory; no production or registry change.

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps. Python C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe; pytest `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_pad`. RAM is shared with other jobs: vectorise per stock, stream results to disk, float32.

## Phase A (now): build + unit tests + a SMALL smoke run only
Do NOT run the full variant sweep until the orchestrator says so (another heavy study is running). Smoke run = 50 variants × 100 stocks.

## Data and splits (write into prereg.json + sha256 before any outcome)
- Daily bars from `web/tools/bhav_store.py` (split/bonus-adjusted series as the existing studies use), liquid EQ universe (median 20-day turnover ≥ ₹5 Cr, as of each date), no BE/BZ, no circuit-locked entry bars.
- Timeframes now: daily and weekly (aggregated). Later (when Dhan minute bars exist): 75-minute and 15-minute — design the engine so a timeframe is just another dial.
- **Discovery:** 2023-11-01 → 2025-10-31. **Locked holdout:** 2025-11-01 → 2026-10-27 — never read during discovery, opened once at the end. (These price-action families were never tested in Phase 1, so this year is unseen for them.)
- **Consistency split (the NQ/ES analogue):** randomly assign stocks (fixed seed) to universe A and B. A setup passes consistency only if profitable after costs in BOTH halves during discovery. Also report large (≥ ₹50 Cr) vs mid (₹10–50 Cr) as a second consistency view.

## Concepts → dials (all computed with information available at bar close; pivots become known only after their right-hand confirmation bars — record the knowable bar)
- **Swing pivots:** left/right lookback k ∈ {2,3,5,8}.
- **Levels:** prior swing highs/lows; line vs zone (zone half-width ∈ {0.1, 0.25, 0.5} ADR); minimum touches ∈ {1,2,3,4}; max age ∈ {20, 60, 120} bars; plus **random control lines** at the same distance distribution (to measure "levels beat random").
- **Flip zone:** a level that was broken by a close beyond it and later retested from the other side; first retest only vs any retest.
- **Trend structure:** HH/HL vs LH/LL from confirmed pivots; **BOS** (close beyond last same-direction pivot) and **CHoCH** (first close beyond the last opposite pivot after a trend).
- **Sweep:** wick beyond a level/pivot by ∈ {0.05, 0.15, 0.3} ADR with close back inside; "sweep required before signal" yes/no.
- **Confirmation:** none / next bar closes beyond the signal bar / strong-close bar (DCR ≥ 0.6).
- **Long setups (long-only engine):** level bounce, flip-zone retest, BOS continuation, CHoCH reversal (after a down sequence), sweep-and-reclaim, CHoCH+flip combo, plus whatever of the 10 classic setups maps cleanly to long-only.
- **Entry:** signal-bar close is NOT fillable for an EOD tool → next open; or buy-stop above the signal-bar high next session; or limit at the level with **trade-through** fill (low ≤ limit − 1 tick).
- **Stop:** past the last swing low (− {0, 0.1, 0.25} ADR) / below the level zone / fixed {1.0, 1.5} ADR; hard stop vs close-based stop.
- **Target:** {1R, 1.5R, 2R, 3R} / next opposing level / time exit {3, 5, 10} bars.
- **Filters:** regime (SatMaps regime engine state as of t), market breadth > / < 40%, skip trades in the direction of a 3-day run (and the opposite), stock above/below rising SMA50, liquidity tier.
- **Costs:** delivery round trip ≈ 0.24% (STT 0.1% each side + stamp 0.015% + exchange/SEBI/GST) plus tiered slippage (`snipe_ledger.tier_costs`); same-bar stop+target → stop; gap through stop → open.

## Sampling (pre-registered)
- Uniform random sample of N_rand = 20,000 dial combinations across all dials (fixed seed) **plus** a "common settings" bucket enumerated fully (k ∈ {3,5}, touches ≥ 2, stop past swing, targets 1–2R, next-open or buy-stop entry, no/one filter).
- Each version must have ≥ 30 trades in discovery to be graded.

## Funnel (fixed now)
1. Graded (≥ 30 trades) → 2. net-profitable after costs → 3. Sharpe (per-trade mean/sd × √trades-per-year) ≥ 0.5 → 4. consistency: profitable in universe A AND B → 5. family-level robustness: share of a setup family's versions passing 1–4 (a family passes only if ≥ 50% of its common-settings versions pass) → 6. **locked holdout**, opened once: per family, share of versions profitable and the pooled net R with a date+stock clustered CI.
Report the whole funnel counts like the source video, plus: levels vs random-line hold rates; touch count vs hold rate; flip-zone vs plain level; sweep vs no sweep; confirmation vs none; hard vs close stop; timeframe comparison; win rate vs profit correlation. Every comparison against its random control.

## Tests
Pivot knowability (a pivot is not usable before its right-side bars close); no look-ahead (append future bars → all signals at t unchanged); fill rules (trade-through, gap, same-bar stop-first); level/flip/BOS/CHoCH/sweep detectors on hand-drawn synthetic series; random-control generator matches the level distance distribution; funnel arithmetic; holdout guard (runner refuses to touch holdout dates unless `--open-holdout` and the prereg hash matches).

## Hard rules
Edit only the deliverable paths (+ a MODEL_WORK_LOG.jsonl record). Do not modify study_candidates.py, snipe_ledger.py, presence.py, web/src, tools/feeds/. No git, no .env, no network. Never write PROVEN.

Final reply (Phase A) ≤ 200 words: modules built, test count, smoke-run timing and an estimate for the full sweep (CPU minutes, peak RAM), and the prereg hash.
