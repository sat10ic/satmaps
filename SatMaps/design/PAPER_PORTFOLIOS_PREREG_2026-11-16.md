# Paper portfolios (leader accounts) and the results-reaction lane: pre-registration (16 Nov 2026)

Attribution-ID: attr-satmaps-cloud-paper-portfolios-20261116-118

Written before any forward row exists: the store ends at the 16 Nov 2026 close and every lane below counts only evenings after it. PAPER ONLY: no real order is ever placed. Code: `web/tools/paper_portfolio_leaders.py` (part A) and `web/tools/paper_ledger_results.py` (part B); each refuses to run if this file's md5 changes, and each carries a fingerprint over its rule text, constants and the source of every imported rule function (a change means a new ledger file, not an edit). Read-only reader: `web/tools/paper_read_cohorts.py` (part C).

## Plain statements

1. Both candidates come from **exploratory** studies on a re-used window: edge hunt A (`design/EDGE_HUNT_A_2026-11-16.md`, `design/data/edge_hunt_a.json`, audit `tools/research/edge_hunt_a_audit.py`; registered rule not passed, C3) and edge hunt B (`design/EDGE_HUNT_B_2026-11-16.md`; no cell passed; RESULTS_GAP6 is the auditor's post-hoc lane proposal). Only new data can judge them.
2. **No file built from this registration ever calls a portfolio or lane proven.** The decisive reads are the local 2010 re-run of the same rules and about 30 months of forward rows.
3. Nothing before the start date counts. Dry runs with an earlier start are checks only and are written outside the repository.

## Part A: three paper portfolios (`paper_portfolio_leaders.json`)

Each is one Rs 1,50,000 account (a portfolio, not an every-signal lane), run by the account engine audited in edge hunt A, imported from `tools/research/edge_hunt_a.py` and never re-implemented: `prepare` (per-evening entry, stops, status, ranks, market state, liquid age), `leader_orders` (pool and order), `run_account` (the account), `basket_curve` (holding every seasoned stock), with `asym_core.HalfTrail` as the exit. The ledger's own loop that records orders and skip reasons must give exactly the trades and equity of `run_account` on the same inputs, checked on every run (the run stops if not).

**Start.** Signal evenings strictly after the 16 Nov 2026 close (the first is the first session in the store dated after 2026-11-16); first entries at the next session's open. Prices: `web/tools/panel_fixed.load_panel` on the NSE daily files (BHAV). Liquid age: `web/tools/liquid_age.py`.

**LEADER_ACCOUNT** (the frozen baseline of `design/EDGE_HUNT_A_PREREG_2026-11-16.md`, seasoned):
- Universe on signal evening t: `asym_core.universe` (score_day liquid list: 20-session median turnover Rs 5 crore+, 63 sessions of prices; fund screens removed) and liquid age 20+ (seasoned).
- Pool: 63-session strength rank (score_day `rs`) 95 or more; order strength high to low, ties by 20-session median turnover high to low.
- Entry at the next session's open. Skip (and keep walking) a name already held, a name with no print or a locked bar (high = low) on the entry session, or whose stop is too wide.
- Stop LOW3: lowest low of t-2..t; risk under 0.5 usual daily moves widened to 0.5; over 2.5 = too wide (`asym_core.apply_bounds`). Usual daily move = mean (high - low) / close over t-19..t.
- Size: risk 1% of equity (cash + open positions at the previous close); position value at most 25% of equity; total open risk at most 12% of equity; whole shares; no borrowing (cash binds).
- At most 2 new a day and 8 open. Exit HALF3_TRAIL: half at +3R; once a close is +2R the rest trails under the lowest low of the previous five sessions; anything left is sold at the close of the 40th session. Cost 0.20% of value on every buy and sale. Cash earns nothing.

**LEADER_ACCOUNT_GATE**: the same, but no new buys on an evening whose market state is "falling" (score_day: 40% or fewer liquid stocks above their 50-session average, computed from data up to that evening's close).

**LEADER_ACCOUNT_ATR2**: the same as LEADER_ACCOUNT, with the stop at entry x (1 - 2 x usual daily move / 100), same floor and ceiling.

**Forward differences from the study (stated, not changes of rule).** An evening counts once its next session has printed (the study cut its window 42 sessions before the store's end). Open positions are marked at the latest close. "Tonight's orders" (the latest evening, whose next open is not known) are a plan, not a row: entry estimated at the latest close, stop from that estimate, size from the account as it stands; the real entry, stop and size come from the next open and replace the plan on the next run. Status "no print / locked" can only be known at the open.

**Stored for each portfolio.** Daily equity line and, beside it, the same-start line for holding every seasoned stock (equal weight in every seasoned universe name on the first signal evening, bought at the first entry open, never rebalanced, no costs: `basket_curve`); every order (signal evening, rank, planned entry, stop, shares, rupees at risk; when skipped, why: already held / no print or locked / stop too wide / position cap / risk cap / no cash / 2 new already that day / 8 open / market falling); every fill and exit with result in rupees, % of the buy value and per Rs 1 risked (net R); open positions marked at the latest close; counters (weeks run, closed trades, +5R trades per 100 closed, max drawdown, cost paid); tonight's orders as a plain list.

**Finality.** An equity point is final once its session has printed; an evening's orders are final once its next session has printed; a trade is final once closed. Final rows are kept exactly as first written: the account is replayed from the start on every run, and any replayed final row that differs from the kept one is counted in `_meta.replay_conflicts` (expected 0) with the kept row shown. A re-run on the same store is byte-stable apart from the build time.

**Read rules (A).**
1. **First read = kill check only**, at the first run on which the portfolio has run 26 weeks (calendar days from the first signal evening to the latest session, divided by 7) AND has 40 or more closed trades (LEADER_ACCOUNT_ATR2: 30). The portfolio is marked **"stopped"** if (a) its max drawdown (equity line from Rs 1,50,000) is beyond -35%, or (b) the whole 90% range of net R per closed trade is below zero (`asym_core.boot` over the closed trades' net R in exit order (exit session, signal evening, symbol): blocks of 10, 2,000 draws, seed 11; "whole range below zero" = upper end < 0). Otherwise "kill check passed: keep running". The first read is written once and kept as written. A stopped portfolio keeps recording (paper is free) under its label; this file never revives it.
2. Always reported: +5R trades per 100 closed trades, beside the study's 5.48 (edge hunt A median start) and random picks' 2.2 (control a, same start).
3. LEADER_ACCOUNT_GATE is compared with LEADER_ACCOUNT (return, max drawdown, closed trades, mean net R per closed trade, side by side; no verdict) only once 10 or more counted signal evenings were "falling".
4. The decisive read is the local 2010 re-run of these rules or about 30 months forward; it is not made by this file. Labels used here: "not started", "running: first read at 26 weeks and N closed", "kill check passed: keep running", "stopped". Never "proven", "supported" or "edge".

**Checks (A, scratch only).** (i) Dry run with the start moved back to 2026-06-01 on the full store: the ledger's trades and equity equal `edge_hunt_a.run_account` on the same inputs for all three portfolios; over the overlap with the audited window (signals to 2026-09-15, store cut 2026-11-13) the same entries, shares and closed results. (ii) Start moved to 2026-09-16: equal to the audited "unseen" block of `design/data/edge_hunt_a.json` (35 trades, +1.88%). (iii) Grow the store: cut at two earlier dates, then the full store: no finished row or past equity point changes. (iv) Gate, no look-ahead: on a store cut at an earlier date the gated evenings and the gate portfolio's final rows equal the full store's.

## Part B: the results lane (`paper_ledger_results.json`)

Built after the edge hunt B release commit, importing its committed `web/tools/results_reaction_core.py` (timing, reaction measures, entry and exit functions); where the core's definition of a term below is more exact, the core governs and the difference (if any) is printed in `_meta`.

**RESULTS_GAP6** (as the edge hunt B auditor proposed): a quarterly-results filing made out of hours (pre-open before 09:15 IST -> reaction that session; after 15:30:00 IST -> next session; non-trading day -> next session; during market hours and anything touching the 8 Nov 2026 special session excluded), one event per stock per quarter (earliest filing), **filed after 16 Nov 2026** (IST filing date 2026-11-17 or later); the stock on the liquid list (`explosion_core.universe_mask` on score_day) the evening before the reaction day; reaction-day gap (raw open / previous close - 1) of 6% or more; close in the top third of the day's range; volume at least 2x its median of the 50 sessions before the reaction day; buy at the next open; stop at the reaction day's low; exit by a trail three usual daily moves under the highest close, or at the close of session 20 (entry session = session 1); cost 0.40% round trip. Each row is tagged seasoned (liquid age 20+ on the reaction evening) or newly liquid.

**Comparison lane GAP6_NO_RESULTS** (reported, not judged): the same rule on reaction days (after 16 Nov 2026) with no results filing whose reaction day falls in the 5 sessions before or on that day; one entry per stock per 20 sessions; counted only on days on or before the results feed's last filing date (after it, "no filing" is unknown).

**Feed.** The results feed in this repository ends 7 Nov 2026, so both lanes stay empty until the feed is refreshed on the local machine; `_meta` states the feed's last filing date.

**Read rule (B).** First read on the first 30 trades of RESULTS_GAP6 in reaction-day order (then symbol), once all 30 are closed AND no row with an earlier or equal reaction day is still pending (finality guard). **Supported** only if ALL hold: (1) the 90% range of net R per trade is above zero (`asym_core.boot` over the 30 trades' net R in reaction-day order, blocks of 10, 2,000 draws, seed 11); (2) the 20-session excess (the stock's return from the entry open to the close of the 20th session, minus the same-day mean of every seasoned universe stock over the same sessions) has a 90% range above zero (same bootstrap); (3) the lane's mean net R per trade is at least the comparison lane's mean over its closed trades with reaction days up to the cohort's last (with fewer than 10 such comparison trades the read waits); (4) the same (1) and (2) on the cohort's seasoned rows pass (a range that cannot be formed, under 20 trades, does not pass). Verdicts: "not read yet" / "waiting for the comparison" / "supported (forward, exploratory)" / "passes on newly-liquid entries only" / "not supported".

**Checks (B, scratch only).** A dry run on the store's filings (Jun-Nov 2026, and the design period) must reproduce the auditor's post-hoc counts for the same rule (design 40 fills, holdout 16) within the rule's definition; any difference is reported.

## Part C

`web/tools/paper_read_cohorts.py` reads the two new files when present, additively: portfolios report their registered kill-check state and counters (no per-lane 60-trade read); the results lane reports its registered read and the seasoned read. No existing output field changes.
