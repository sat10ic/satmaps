# Follow-up tests: pre-registration (14 Nov 2026)

Written before any of the three tests below was run. Its md5 is recorded in `design/data/followup_tests.json` (`_meta.prereg_md5`) by `tools/research/followup_tests.py`, which refuses to run if this file has changed since the md5 written into the script.

Owner approval, 14 Nov 2026: decisions 3, 5 and 6 of `design/ASYMMETRIC_EDGE_STUDIES_2026-11-14.md` section 22.

## 0. Status of every result: EXPLORATORY

All three hypotheses were formed after looking at the same 15-month window (store 2024-12-11 to 2026-11-13) that they are tested on. Every result is therefore **EXPLORATORY**. None can be tiered MAKES MONEY or EDGE from this window, whatever it shows. The word EXPLORATORY is printed beside every result in the JSON and the report. The only judges are (a) the re-run on the store from 2010 (part C below) and (b) forward paper.

## 1. Shared rules (taken unchanged from study 3, `tools/research/combo_factors.py` and `web/tools/combo_core.py`)

- Data: NSE's public daily file, adjusted prices with corporate-action carry, through `stalk_core.load_panel`.
- Universe: `explosion_core.universe_mask` (score_day's liquid mask, minus `asym_core.universe`'s fund screens including the 243-symbol exclusion, raw close Rs 20+) for A1 and A3; `asym_core.universe` (no Rs 20 floor) for A2, as in study 1.
- First entry (A1, A3): `combo_core.first_entry`, the first evening a stock is in the pool after 20 evenings out of it, the 20 evenings known.
- Event evenings (A1, A3): evenings from session 209 (`T_STAGE0 + GAP`) to T-21 with a score, as study 3; early = first 60% of those evenings, late = last 40%. R is counted for signal evenings up to T-50 (a fill on the 10th session still has its 40 sessions).
- Exit HALF3_TRAIL (half at +3R, the rest trailed under the lowest low of the prior 5 sessions), 40 sessions, cost 0.40% of the entry round trip counted in R.
- Fill day: both bounds from `explosion_core.capture` (pessimistic = the day's low may come after the fill; optimistic = before). **Every headline figure is the pessimistic bound**; the optimistic is also stored.
- Controls: the same order placed on every universe stock the same evening ("any stock"), and on universe stocks in the same normal-daily-range band (0-2, 2-3, 3-4, 4-5, 5-6.5, 6.5-9, 9%+; at least 3 stocks in the band that evening) ("same volatility"). Averages, not medians.
- Statistics: per day = mean over signal evenings of that evening's mean; 90% range from `asym_core.boot` (10-session block bootstrap over days, 2,000 draws, seed 11). Concentration: the five stocks with the largest total gross R, their share of the total, and net R per trade without them, beside every return.
- Stopped within 3 sessions: stopped (pessimistic bound) on the fill session or the two after it (`t_exit <= 2`, as study 1).

## 2. A1: VCP2 with a buy-stop at the 10-session high

**Hypothesis.** Study 3's two-contraction pool (VCP2) raised explosions against same-volatility stocks (1.50x) but lost in R with a buy-stop at the 20-session high (-0.193R per trade, 152 fills). The 20-session high usually sits in the wider, earlier contraction, so the trigger is far above the tight range. A trigger at the 10-session high (the top of the last contraction) enters earlier, with a smaller stop, and should turn the rate lift into R.

**Rule.** Pool VCP2 (and VCP3) exactly as `combo_core.evening_flags` defines it, AND the universe; first entries only. Three orders on each first-entry evening t, each valid for the 10 sessions t+1..t+10:

- BS20_L5 (study 3's order, re-computed as the reference): trigger = highest high of t-19..t x 1.001; stop = lowest low of the 5 sessions before the fill session.
- BS10_L5: trigger = highest high of t-9..t x 1.001; stop as BS20_L5.
- BS10_C10: trigger as BS10_L5; stop fixed on evening t at the lowest low of t-9..t (the last 10-session contraction block, `combo_core`'s B3).

All three: the stop's floor (0.5 normal day) and ceiling (2.5 normal days) are measured from the trigger with evening t's normal day (`asym_core.apply_bounds`); a day whose stop would be too wide is not a working day; fills on the first working session whose high reaches the trigger and that is not locked, at the trigger or at the open if the open is above it.

**Reported per order, for VCP2 and VCP3:** orders, fills, fill rate, median risk % of entry, P(+3R), stopped within 3 sessions, net R per trade (pessimistic and optimistic), net R per day with 90% range, excess per day over the same-volatility control with range, the same over any stock, net R per trade without the top five stocks and their names and share, by quarter of the signal, early and late. Also: the share of first-entry evenings on which the 10-session high equals the 20-session high (if high, BS10 and BS20 are mostly the same order and the test changes little).

**Counts as support (EXPLORATORY):** for BS10_L5 or BS10_C10 on VCP2: 30+ fills, AND own net R per day 90% range above zero, AND excess over the same-volatility control per day 90% range above zero, AND net R per trade without the top five stocks above zero.
**Counts as no support:** 30+ fills and any of those fails. If net R per trade is above BS20_L5's but the support test fails, the report says "better than the 20-session-high order, not shown to make money".
**Too few to read:** under 30 fills. VCP3 (70 first entries in study 3) is expected to land here; the report says so.

## 3. A2: a wider stop floor in study 1

**Hypothesis.** In study 1, tight stops lost more in R, mostly through cost (0.40% is a larger share of a small stop) and early stop-outs. Raising the minimum stop distance should raise net R. But a wider stop also makes each R bigger in rupees, so a higher net R can be a relabelling. The test must separate the two.

**Rule.** Study 1's main measure: entry at the next session's open, LOW3 stop (lowest low of t-2..t), HALF3_TRAIL, 40 sessions, 0.40% cost, signal evenings 126..T-42, universe `asym_core.universe`. Three floor variants, through a new wrapper (`web/tools/followup_core.py: apply_bounds_floor`), not by editing `asym_core`:

- F05 (study 1 as published): risk under 0.5 normal days widened to 0.5 normal days.
- F10: risk under 1.0 normal day widened to 1.0 normal day.
- P35: risk under max(0.5 normal days, 3.5% of the entry) widened to that.

The ceiling (raw LOW3 risk over 2.5 normal days = too wide, no trade) is judged on the raw stop in every variant, so all three variants hold exactly the same trades; only the stop moves. Row membership is fixed on evening t from the raw LOW3 distance and the evening's traits, so it does not change with the variant either.

**Rows:** the average liquid stock (all universe stock-days); the five 3-day-span bins of study 1 section 6 (under 0.8, 0.8-1, 1-1.3, 1.3-1.8, 1.8+ normal days; the brief's "tightness terciles" are these bins, kept as study 1 cut them so old and new compare row for row); the six stop-distance bands of section 6 (LOW3 distance under the signal close: under 1.5%, 1.5-3, 3-4.5, 4.5-6, 6-9, 9%+); MOTION_20 (IN_MOTION and a 5-session move of 20%+); LEADER_95 (63-session strength rank 95+, all universe stocks).

**Reported per row and variant:** trades, median risk %, stopped within 3 sessions, P(+3R), net R per trade, net R per day with 90% range, excess per day over the same variant's average stock with range, and **average net return in % of the entry per trade** (gross R x risk % minus 0.40), plus the paired per-day difference of each variant minus F05 in net R and in net % of entry, with 90% ranges. F05 must reproduce study 1's published figures (average stock: 274,062 trades, -0.272R per trade) or the run stops.

**Counts as support (EXPLORATORY):** for the average-stock row, the paired per-day difference (variant minus F05) in **net % of entry** has a 90% range above zero. That is a real improvement per rupee deployed.
**Counts as "relabels R only":** net R per trade rises but the paired difference in net % of entry does not have a range above zero.
**Counts as no support:** net R per trade does not rise.
Each row also gets one of these three words.

## 4. A3: who is buying, crossed with a history of big moves; and the insider pool split by how far the stock had already risen

**Hypothesis 1.** Insider purchases (PI) and rising foreign holding (PS_FII) were the only short-window leads in study 3; the history of big moves (C3R) was the strongest price factor. Together they should pick the subset of volatile stocks that someone informed is buying.

**Rule 1.** Pools, first entries only: PI_C3R = PI AND C3R; PSF_C3R = PS_FII AND C3R; WHO_C3R = (PI OR PS_FII) AND C3R; C3R alone as the reference. PI, PS_FII and C3R exactly as study 3 (`combo_core.pi_flags`: an insider or promoter market purchase of equity FILED in the last 60 sessions; `combo_factors.shareholding_flags`: the latest shareholding filing published by evening t shows the foreign holding up quarter on quarter, published after 15:30 = from the next evening; C3R: three or more +10% days in the prior 250 sessions, none in the last five). A pool is defined from the later of its parts' first defined evenings. Entry BS10_L5 (primary) and BS20_L5 (for comparison with study 3).

**Hypothesis 2.** Study 3's audit found that 41% of PI events were stocks already up 5%+ after the insider's trade, and that most fills came from them. Stocks that have not yet moved since the insider bought should do better.

**Rule 2.** For each PI first entry (t, stock): the triggering filing = the insider market purchase with the latest filing session k in t-59..t (ties: latest trade date, then file order). Trade session kt = the first session on or after that filing's `trade_to` date (capped at k). risen = adjusted close of k / adjusted close of kt - 1. Cohorts: under5 (risen under 5%) and 5plus (5% or more); events with no trade date or no close are "unknown" and counted. Entry BS20_L5 (primary, comparable with study 3's 47 fills) and BS10_L5. (The audit measured the rise to the event evening; it equals this one when the event evening is the filing evening; the share of events where they differ is reported.)

**Reported:** counts first (first entries, orders, fills), then for each cell with 30+ fills: net R per trade and per day with range, excess over the same-volatility control with range, without the top five stocks, by quarter, early and late, median risk, stopped within 3. A cell with under 30 fills prints "too few to read" in the report instead of an R figure; the raw figures stay in the JSON.

**Counts as support (EXPLORATORY):** hypothesis 1: a pool with 30+ fills whose own net R per day and excess over same-volatility stocks per day both have 90% ranges above zero. Hypothesis 2: both cohorts have 30+ fills, and under5's own net R per day has a range above zero while 5plus's does not, or under5's net R per trade exceeds 5plus's by more than 0.2R with under5's range above zero.
**No support:** 30+ fills and the test fails. **Too few to read:** under 30 fills in a needed cell.

## 5. What these tests cannot do

They cannot establish an edge (section 0). They share study 3's limits: one 476-session window, deals and insider filings only from 2026, two quarters of shareholding change, inferred circuits, daily bars only (both fill-day bounds given), the heuristic fund screen.

## 6. Part C: the local re-run on the store from 2010 (decision 3)

`tools/research/run_local_2010.py` runs, on the owner's machine only, studies 1, 2 and 3 and these follow-up tests on the store from 2010, with these inputs (every one required; the script stops with a message naming each missing or unreadable input and runs nothing):

| Flag | Input |
|---|---|
| `--store` | folder of NSE daily files (sec_bhavdata_full / cm...bhav), 2010 onward |
| `--fund-list` | the official NSE ETF / fund list (CSV with a symbol column) |
| `--board-meetings` | board-meeting intimation dates (JSONL or CSV: symbol, intimation date, meeting date, purpose) |
| `--deals` | bulk and block deals including the years before 2026 (JSONL, the `deals.jsonl` schema) |
| `--insider` | insider filings including the years before 2026 (JSONL, the `insider.jsonl` schema) |
| `--shareholding` | multi-year per-company shareholding (JSONL, the `shareholding.jsonl` schema with quarter-on-quarter changes) |
| `--intraday` | folder of intraday bars for the fill days (one CSV per symbol and day: time, open, high, low, close) |
| `--out` | an empty output folder; nothing in the repository's result files is overwritten |

Command, from `SatMaps/`:

`python tools/research/run_local_2010.py --store <bhav folder from 2010> --fund-list <NSE_ETF_list.csv> --board-meetings <board_meetings.jsonl> --deals <deals_all.jsonl> --insider <insider_all.jsonl> --shareholding <shareholding_all.jsonl> --intraday <intraday folder> --out <empty folder>`

How each input is used: the store replaces the 15-month window; the fund list replaces the heuristic fund screen (exact tickers; the per-day range rule stays); deals, insider filings and shareholding replace the feed files the studies read; intraday bars decide, for every follow-up-test fill they cover, whether the day's low came before or after the trigger (instead of the two bounds); board-meeting dates are checked and staged beside the feeds, but no study reads them yet (study 2's "results due" bin needs a code change to use them; recorded in `TASKS.md`). The 2010 re-run is a confirmation run on new years: the rules above do not change for it.
