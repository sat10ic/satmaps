# Paper portfolio LEADER_DIP_ACCOUNT: pre-registration (17 Nov 2026)

Attribution-ID: attr-satmaps-cloud-paper-portfolio-dip-20261117-119

Written before any forward row exists: the store ends at the 16 Nov 2026 close and this account counts only evenings after it. PAPER ONLY: no real order is ever placed. Code: `web/tools/paper_portfolio_dip.py` (refuses to run if this file's md5 changes; carries a fingerprint over its rule text, constants and the source of every imported rule function: a change means a new ledger file, not an edit). Output `web/public/data/paper_portfolio_dip.json` and `design/data/paper_portfolio_dip.json`, the same document shape as `paper_portfolio_leaders.json`.

## Plain statements

1. The candidate is the primary cell of edge hunt C (`design/EDGE_HUNT_C_2026-11-17.md`), **exploratory**: it passed its registered rule on signals 2025-06-17..2026-09-15 and **lost on the unseen stretch** 2026-09-16..2026-10-29 (217 trades, 53.9% wins, -0.77% a trade). Only new data can judge it.
2. This file never calls the account proven. The decisive reads are the local 2010 re-run and the forward rows.
3. Nothing before the start counts. Dry runs with an earlier start are checks only and are written outside the repository.

## The rule (edge hunt C's primary account, unchanged)

- Engine: `tools/research/edge_hunt_c.py` `run_account_c`, `signs`, `QuickExit`, imported, never re-implemented; per-evening inputs from `tools/research/edge_hunt_a.py` `prepare`. Prices `web/tools/panel_fixed.load_panel`; liquid age `web/tools/liquid_age.py`.
- **Start:** signal evenings strictly after the 16 Nov 2026 close; first entries at the next session's open. Rs 1,50,000.
- **Universe on evening t:** `asym_core.universe` (20-session median turnover Rs 5 crore+, fund screens out), liquid age 20+.
- **Leader in an uptrend:** 63-session strength rank 80+ and the close above its 50-session average.
- **Dip:** 2-session RSI 10 or less (as registered in `design/EDGE_HUNT_C_PREREG_2026-11-17.md`).
- **Order:** lowest RSI first, ties by 20-session median turnover high to low.
- **Entry:** the next session's open. Skip (and keep walking) a name already held, with no print or a locked bar (high = low) on the entry session.
- **Stop:** 3 usual daily moves under the entry (an open under it sells at the open; a touch sells at the stop).
- **Exit:** the first session whose close is above the previous session's high; sold at the next session's open. Limit: the close of the 10th session.
- **Size:** risk 1% of equity (cash + open positions at the previous close); position value at most 25% of equity; total open risk at most 12%; whole shares; no borrowing. At most 2 new a day and 8 open. Cost 0.20% of value on every buy and sale.
- **Tonight's orders** (the latest evening, whose next open is not known) are a plan, not a row: entry estimated at the latest close, stop from that estimate, size from the account as it stands.
- **Benchmark:** holding every seasoned universe stock from the first entry open (equal weight, never rebalanced, no costs).

## Finality

An equity point is final once its session has printed; an evening's orders once its next session has printed; a trade once closed. The account is replayed from the start on every run; final rows already in the kept file are kept as first written and any replayed final row that differs is counted in `_meta.replay_conflicts` (expected 0).

## Read rules

1. **Kill check**, at the first run with 26+ weeks run (calendar days from the first signal evening to the latest session / 7) AND 100+ closed trades: **"stopped"** if the max drawdown (equity line from Rs 1,50,000) is beyond -20%, or the whole 90% range of net % per closed trade is below zero (`asym_core.boot` over the closed trades' net % of the buy value in exit order (exit session, signal evening, symbol), blocks of 10, 2,000 draws, seed 11; upper end < 0). Otherwise "kill check passed: keep running". Written once, kept as written.
2. **Forward read**, on the first 200 closed trades in exit order, once 200 are closed: **"holds forward (exploratory)"** only if the win rate is 60% or more AND the 90% range of net % per closed trade (same bootstrap) is above zero; otherwise "does not hold forward". Written once, kept as written.
3. Always reported beside the study's numbers: win rate (study account, first start: 68.0%; study per trade: 64.9%), net % per closed trade, max drawdown (study worst of ten starts: -10.6%), cost paid.

Labels used: "not started", "running: kill check at 26 weeks and 100 closed", "kill check passed: keep running", "stopped", then the forward read's label. Never "proven" or "edge".

## Checks (scratch only)

(i) Start moved back to the first evening of edge hunt C's window on a store cut at 2026-11-13: the ledger's ten-starts first-start account equals edge hunt C's `account_primary.first_start` (431 trades, win rate 68.0%). (ii) Grow the store (two earlier cuts, then full): no final row or past equity point changes; 0 replay conflicts. (iii) Tonight's pool on a past evening equals that evening's real candidates in the same order.
