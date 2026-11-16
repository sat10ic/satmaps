# Edge hunt A: is the leader portfolio a repeatable way to make money? (pre-registration, 16 Nov 2026)

Attribution-ID: attr-satmaps-cloud-edge-hunt-a-20261116-114

Written before any new run. Code: `tools/research/edge_hunt_a.py` (refuses to run if this file's md5 changes), test `tools/research/test_edge_hunt_a.py`, output `design/data/edge_hunt_a.json`, report `design/EDGE_HUNT_A_2026-11-16.md` (generated from the JSON). Binding beside `design/STUDY_METHOD_ADDENDUM_2026-11-16.md`.

## Plain statements, before any result

1. **This window is not fresh.** Signals 2025-06-17 to 2026-09-15, simulated to 2026-11-13, have been examined many times (study 1, its account simulation, the first-entry check). LEADER_95 was picked out of that window because it looked good there. Every result in this study on that window is **EXPLORATORY**, whatever the support rule says.
2. **The genuinely unseen data** are the sessions after the audited studies' last signal date (signals 2026-09-16 onward, test 7) and the forward-paper lane (`web/public/data/paper_ledger_asym.json`, LEADER_95, frozen 2026-11-13). Both are short.
3. **The decisive tests** are the re-run on the local store from 2010 (many more market episodes) and the forward-paper read. Nothing here replaces them.
4. **Newly-liquid stocks are excluded** (addendum rules 1, 2, 5): every new account below uses only signals whose liquid age (`web/tools/liquid_age.py`, evenings in the liquid list before the signal evening) is 20 or more ("seasoned"), and every control and benchmark is drawn from seasoned names only. The baseline with newly-liquid signals is reproduced and stated beside it.

## Data and loaders

- Store: `$BHAV` daily files, cut with `STALK_UNTIL=2026-11-13` (2024-12-11..2026-11-13, 476 sessions) for the window tests; the full store (to 2026-11-16) for test 7 only.
- **Reproduction** (on the loader the study used, `stalk_core.load_panel`): LEADER_95 through `tools/research/asym_portfolio.py`'s own `build_inputs`, `cands_for`, `run_portfolio`, `summarise`, 1% risk, ten starts; with newly-liquid signals: first start +70.05%, ten starts min +20.0 / median +41.67 / max +70.05; seasoned: +29.62%, min +23.9 / median +33.855 / max +53.14. The run stops if these are not reproduced exactly. The study engine's re-implementation in `edge_hunt_a.py` must give the same trades and curve as `run_portfolio` on both loaders (test).
- **Everything new** runs on the corrected loader `web/tools/panel_fixed.load_panel`, seasoned only.

## The frozen baseline rule (seasoned)

- Universe on signal evening t: `asym_core.universe` (score_day's liquid list: 20-session median turnover Rs 5 crore+, 63 sessions of prices; fund-like ranges and the fund screen removed), liquid age 20+.
- Pool: 63-session strength rank (score_day `rs`, percentile of the 63-session return among the liquid list) 95 or more.
- Order: strength high to low, ties by 20-session median turnover high to low (`asym_core.rank_order`).
- Entry: next session's open. Skip (and keep walking) a name already held, with no print or a locked bar (high == low) on the entry session, or whose stop is too wide.
- Stop LOW3: lowest low of t-2..t; risk under 0.5 normal days widened to 0.5; over 2.5 normal days = too wide (`asym_core.apply_bounds`). Normal day (ADR) = mean of the daily range over t-19..t.
- Size: risk 1% of equity (cash + open positions at the previous close); value capped at 25% of equity; total open risk capped at 12%; whole shares; no leverage.
- Max 2 new a day, 8 open. Exit HALF3_TRAIL (half at +3R, the rest trailed under the 5-session low once a close is +2R), 40-session limit. Cost 0.20% of traded value on every buy and sale. Cash earns nothing.
- Ten staggered starts: every 15th signal evening over the first 150 (as the study); each run starts with Rs 1,50,000 and ends at the last session (open positions marked).
- **Holding every stock** (benchmark): equal weight in every seasoned universe name on the start evening, bought at the next open, never rebalanced, no costs (names that stop printing keep their last price).
- **Median start** for the bootstrap, the controls and the big-winner rate: the start whose baseline return is the 5th lowest of ten (lower median). "Median of ten starts" for variants and quarter removals = `numpy.median` of the ten returns.

## Reported for every account

Worst / median / best of the ten starts; at the first start: return, max drawdown, trades, win rate, average win and loss in % of the entry value and in R (net), longest losing run (closed trades in exit order), months to recover from the worst drawdown (calendar days / 30.4 from the trough to the first close at or above the prior peak; "not recovered" if never), share of calendar months with a positive account return.

## Tests

1. **Knife edge: 15 one-at-a-time variants** (everything else as the baseline): rank threshold 90, 97; ranking window 126 sessions (AC[t]/AC[t-125]-1) and 12-1 style (AC[t-21]/AC[t-125]-1: 126 sessions skipping the last 21), each as a percentile among the liquid list, pool = that rank 95+, order by that rank; max open 5, 12; new per day 1, 3; risk 0.5%, 1.5%, 2%; stop ATR2 (entry x (1 - 2 ADR/100)) and LOW10 (lowest low of t-9..t, same 0.5 / 2.5 bounds as LOW3, too wide skipped); exit X3 (a close 3 normal days under the highest close since entry, out at the next open) and MA20 (a close under its 20-session average, out at the next open), both with the LOW3 stop and the 40-session limit. Reported: count positive at the worst start, count with the median of ten above zero, count beating holding every stock (median of ten above the median of the ten baskets).
2. **One stretch of time?** First-start account: return by calendar quarter against holding every stock; trades by entry quarter and by market state of the signal evening (score_day: rising = 60%+ of liquid stocks above their 50-session average, falling = 40% or less, else choppy): count, win rate, mean net R, rupees; leave-one-quarter-out (no new signals in that quarter, ten starts re-run, median of ten); equity against holding every stock, longest stretch under a previous peak (sessions). Weekly block bootstrap at the median start: daily account and benchmark returns paired, blocks of 5 consecutive sessions, 2,000 resamples (seed 7), statistic = compounded account return minus compounded benchmark return; 90% range = 5th..95th percentiles. The same against the median random-pick account (control a, same start, the run with the 250th of 500 sorted end equities).
3. **Selection or luck?** 500 random-order controls (seeds 1..500) for each start with the same rules, drawing from (a) RANDOM_ALL every seasoned universe name, (b) RANDOM_50_95 seasoned names with strength rank 50 to under 95; and (c) SHUFFLE: the seasoned rank-95+ pool in random order. Position = share of the 500 runs ending lower (+ half the ties), per start.
4. **Big winners.** Large winner = a trade with net R of +5 or more (also +10). At the median start: share of trades above +5R and +10R, the top decile's share of the account's total rupee result, large winners per 100 trades and per quarter (90% range: 2,000 resamples of trades in blocks by entry week, seed 7), by quarter and by industry (`web/public/data/today_slice.json` `ind`). Jackknife: each of the ten most profitable stocks (median-start run) removed alone from all signals, ten starts re-run (median of ten); the best stock of each entry quarter removed together, from all signals. Rate ratio = the real rate (bootstrap) over the pooled rate of control (a) and of control (b) at the same start (total +5R trades / total trades over 500 runs); 90% range from the real bootstrap.
5. **Regime gate** (state of the signal evening): NOT_FALLING (no new position when falling), RISING_ONLY, HALF_FALLING (risk 0.5% when falling). Ten starts each; drawdown and return against the baseline.
6. **Owner's leaks.** Lateness: stretch = (close - 20-session average) / (ADR x close / 100); distance from the 20-session high = (max high t-19..t / close - 1) x 100 / ADR. Terciles cut over all seasoned rank-95+ signals in the window (descriptive). Baseline trades split by tercile (count, win rate, mean net R, rupees) and an account using only each tercile's signals (ten starts). Micro-size: the 0.5% / 2% rows of test 1. Over-trading: the 1 / 3 new-a-day rows.
7. **Unseen data.** The frozen baseline (seasoned, corrected loader, full store to 2026-11-16) on signals 2026-09-16 onward (entries through the last session), one account from Rs 1,50,000, open trades marked at the last close, against holding every seasoned name from the same start. Reported however few trades. Forward paper: LEADER_95 rows of `paper_ledger_asym.json`, read only.
8. **Capacity** (first start): share of entries whose value exceeds 1% of the stock's 20-session median turnover on the signal evening; share bound by the 25% cap; names skipped as too expensive; mean holding sessions; traded value per month as a share of mean equity; cost per year as a share of mean equity.
9. **No look-ahead.** Candidates (raw entry, raw stop, status, ranks, state, liquid age) on every evening of a store cut at 2026-06-01 must equal the full window store's, except cells of the inherited whole-store fund label (counted).

## The support rule (all six, on the seasoned version; registered before any result)

The candidate counts as **"a tradable candidate edge, exploratory"** only if ALL hold:

- **C1** the worst of the ten starts is above zero and above holding every stock bought on that same start;
- **C2** at least 10 of the 15 one-at-a-time variants (two thirds) have a median of ten starts above zero;
- **C3** the excess over holding every stock at the median start has a weekly-block-bootstrap 90% range above zero;
- **C4** at the median start the real account sits above the 95th percentile of control (a) RANDOM_ALL and of control (b) RANDOM_50_95 (position above 95);
- **C5** no single quarter's removal turns the median of ten starts to zero or below;
- **C6** large winners (+5R) arrive at a higher rate than in control (a) and in control (b): the rate ratio's 90% range is above 1 for both.

Otherwise the report names each condition that failed, with its number. Whatever the outcome, the label stays exploratory and the 2010 re-run and forward paper decide. If it passes, the report adds the frozen rule as a spec ("If you traded this from tomorrow") and may propose, not create, a forward-paper lane for any variant that clearly beats the baseline (a better median of ten AND a better worst start AND a shallower or equal worst drawdown); the existing LEADER_95 lane already tests the baseline with newly-liquid names included, and its seasoned-cohort read (`design/PAPER_READ_COHORTS_PREREG_2026-11-16.md`) tests the seasoned version.
