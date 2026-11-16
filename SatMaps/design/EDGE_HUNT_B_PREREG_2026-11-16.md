# Edge hunt B, results reactions: registration (written before any run, 16 Nov 2026)

Owner (16 Nov 2026, verbatim): "You need to find me the edge... How can one say there's absolutely no edge in the equity market trading at all".

Attribution-ID: attr-satmaps-cloud-edge-hunt-b-20261116-115

The run script `tools/research/edge_results_reaction.py` stores this file's md5 and refuses to run if the file changes. The md5 and the run's start time are written into `design/data/edge_results_reaction.json`. Definitions live in one place, `web/tools/results_reaction_core.py`, tested by `web/tools/test_results_reaction_core.py`.

## 0. Plain statements

1. **Exploratory.** The 15-month window of daily files (2024-12-11 to 2026-11-16) has been examined before at the level of "results filed after the close -> explosive next day" (`design/ASYMMETRIC_EDGE_STUDIES_2026-11-14.md` section 11: 9.26x lift, 2,885 stock-days). The trade rules below were never run on it. Every result here is EXPLORATORY. Nothing may be called proven, an edge, LEAD or MAKES MONEY.
2. **Time holdout.** Every design choice is fixed in this file. The main tables are computed on results filed up to **31 May 2026** (the "design period"). The SAME frozen rules are then run once on filings from **1 Jun 2026** to the latest filing the feed holds whose reaction day is on or before 2026-11-13 (so the next-open entry exists on or before the last price session 2026-11-16) — the "holdout". Holdout trades still open on 2026-11-16 are marked at that day's close and counted as "open"; their share is reported. The run reports the holdout's first and last filing dates and its counts. The feed's last filing is about 7 Nov 2026 and June 2026 looks thin (results seasons are mid-Jan to mid-Feb, mid-Apr to end-May, mid-Jul to mid-Aug, mid-Oct to mid-Nov): the run measures coverage per calendar quarter FIRST (events per quarter; share of seasoned liquid stocks with any event in the quarter) and reports it before any outcome. Coverage cannot change a rule.
3. **What decides.** Forward paper trading and the local re-run on 2010 onward data decide. A pass here makes a cell a candidate only.

## 1. Data, universe

- Prices: NSE daily files in `$BHAV`, loader `web/tools/panel_fixed.load_panel`. Gap, day return and volume use the raw file (open / previous close from the file's own previous-close field, raw volume); range position uses the session's own high / low / close; paths use the adjusted arrays (AO, AH, AL, AC).
- Universe on evening t: `explosion_core.universe_mask(P, t, S)` with `S = stalk_core.score_day(P, t)` (liquid mask, `asym_core.universe` fund exclusion, raw close Rs 20+). **Seasoned**: `liquid_age` of 20+ on that evening (`web/tools/liquid_age.py`). An event or control row counts only when the stock is in the universe AND seasoned on the evening BEFORE its reaction day (k-1). The number of events dropped only for being newly liquid (in the universe at k-1 with age under 20) is reported (addendum rule 1).
- Usual daily move (ADR) = score_day's `adr` on evening k-1 (20-session mean of high/low - 1, %). Market state of the reaction day = score_day's state on evening k (rising / choppy / falling); "unknown" if not scored.

## 2. Events (no look-ahead)

- Feed: `design/data/feeds/ep_earnings_merged.jsonl` (read-only). Timestamp = `event_ts` (ms), converted to IST (+05:30).
- One event per stock per results period: rows grouped by (symbol, `quarter_label`; if missing, `period_end`; if both missing, `filing_day`); the row with the EARLIEST `event_ts` is the event (later copies, consolidated / revised filings, are ignored).
- Session calendar = the dates in the price store. Special session: **2026-11-08** (Sunday special session).
- Timing class of the filing (IST date d, time of day s):
  - d is a regular session: s < 09:15:00 -> **pre-open**, reaction day = d. 09:15:00 <= s <= 15:30:00 -> **during market** (excluded: the filing day already holds a partial reaction). s > 15:30:00 -> **evening** (by midnight; the audited strict version), reaction day = the next session after d.
  - d is not a session (weekend, holiday) -> **non-trading day**, reaction day = the first session after d.
  - Any filing whose reaction day would be the special session, or that is dated on the special session, is excluded ("special session") and counted. Reaction days are never the special session.
  - Filing after the last session in the store: no reaction day (excluded).
- **Results event** = an out-of-hours filing (pre-open, evening, non-trading day). Reaction day k = the first session whose open is after the filing became public. Period of an event = its filing date (design: up to 2026-05-31; holdout: from 2026-06-01).
- Calendar quarter of an event = the calendar quarter of its reaction day (one results season per quarter).

## 3. Reaction measures on the reaction day k

- Gap = raw open(k) / previous close(k) - 1 (previous close = close / (1 + file return)); NaN when the day is a corporate-action day (|file return| > 25%, `CA`).
- Close in range = (C - L) / (H - L) on k. If H == L (locked): 1 when the day's return > 0, 0 when < 0, 0.5 otherwise. Thirds: bottom < 1/3, middle, top >= 2/3.
- Volume vs normal = V(k) / median of V over the 50 sessions before k (k-50..k-1; at least 30 prints, else NaN).
- Day return = file return of k.

## 4. Describe first (no rule can fail here) — design period

1. **Drift map**: from the reaction day's CLOSE, the move to the close 1 / 3 / 5 / 10 / 20 / 60 sessions later, by gap bucket (down 3%+ = gap < -3%; -3..0; 0..3; 3..6; 6..10; 10%+; lower edge inclusive) x close third x volume (under 2x, 2-4x, 4x+). Against (i) the same-day average seasoned stock (mean over the seasoned universe on evening k of the same close-to-close move) and (ii) same-volatility stocks (the seasoned universe stocks in the same ADR decile on evening k). Each cell: count, mean move, median move, mean excess over (i) and (ii); under 30 = "too few". Margins (gap alone, close third alone, volume alone) also reported.
2. **Growth** (earningspulse rows with `revenue_yoy` / `eps_yoy`, matched to events by symbol and filing date within 3 days): drift at 5 / 20 / 60 sessions (excess over (i)) by revenue-growth and EPS-growth terciles of the matched set; Spearman rank correlation of each growth figure with the gap and with the day return. Small sample: said so.
3. **Path after the strongest reactions** (gap 6%+, close in the top third, volume 3x+): share with close(k+20) above close(k) ("keeps going") vs below ("fades"); worst pullback before the 20-session best (lowest low between k+1 and the session of the highest high in k+1..k+20, in % of close(k)); share whose low breaks the reaction day's low within 5 and within 20 sessions.

## 5. Trade rules (fixed), cells, controls

Reaction filter **STRONG** = gap >= 4%, close in the top third, volume 2x+. Filter **QUIET** = 0 <= gap < 4%, close in the top third, volume 2x+.

Entries (one trade at most per stock per results event, per cell):
- **E-A** buy the strong reaction next day: STRONG; buy at the open of k+1; stop = the reaction day's low (adjusted).
- **E-B** buy the day-one high: STRONG; a standing buy-stop at the reaction day's high for sessions k+1..k+5; fill at max(open, trigger) on the first session whose high reaches the trigger; a locked session (H == L) does not fill; stop = the reaction day's low. On the fill session the stop is checked against that session's low (conservative: a low at or under the stop is a stop-out).
- **E-C** the quiet beat: QUIET; buy at the open of k+1; stop = the reaction day's low.
- **E-D** pullback after the reaction: after a STRONG reaction, the first session s in k+1..k+15 whose close is within one usual daily move of its 10-session average (|AC(s) - mean AC(s-9..s)| <= ADR% x AC(s) / 100) while no close in k+1..s is at or below the reaction day's low; buy at the open of s+1; stop = the lowest low of k+1..s.
- Every entry at the open: not filled when the open is at or below the stop ("gapped under the stop"), when the session is locked or has no print. Not taken when the risk (entry - stop) is under 1% of the entry (counted). The entry session's whole bar counts for the stop.

Exits (all keep the initial stop; bars with no print are skipped; on each bar the open is checked first: an open at or under the stop exits at the open):
- **X1 TRAIL3** trail three usual daily moves under the highest close: after each close, stop = max(current stop, highest close since entry x (1 - 3 x ADR / 100)), active from the next bar; else the close of the 60th session (entry session = 1st).
- **X2 HOLD20** stop, else the close of the 20th session.
- **X3 HALF3_LOW10** sell half at entry + 3R (an open at or above fills at the open; else at the level), then the rest's stop = max(current stop, lowest low of the 10 sessions before the bar), ratcheting; before the half sale only the initial stop; else the close of the 60th session.
- Cost 0.40% of entry, round trip. Net % = gross % - 0.40. Net R = gross R - 0.004 x entry / (entry - stop).
- **Cells: 4 entries x 3 exits = 12.** BH FDR across the 12 at q <= 0.10, p = one-sided block-bootstrap p for net R per trade > 0 (shifted null, `asym_core.boot` method).

Controls (same entry and exits):
- **(a)** every results event regardless of reaction (E-A and E-C: next open, stop reaction-day low; E-B: buy-stop at the reaction high; E-D: the pullback rule after any results reaction day).
- **(b)** non-results days with the same reaction filter: seasoned universe stock-days with no results filing of any timing whose filing session (first session on or after the filing date) falls in k-5..k; one entry per stock within 20 sessions (first qualifying day; a repeat does not restart the clock).
- **(c)** the same-day average seasoned stock: for each trade, the mean move of the seasoned universe (evening before entry) from the entry session's open (for E-B: the entry session's close is not used; the open is used) to the exit session's close; excess = the trade's gross % minus that move.

Statistics: trades are grouped by reaction day; the 90% range of a per-trade mean is a 10-session block bootstrap over the calendar of sessions in the period (2,000 draws, seed 11): resampled sessions carry their trades, the mean is over the drawn trades. Excess over (a) / (b): the same draws for both sets, difference of the per-trade means. Per-day mean: mean over reaction days of the day's mean, `asym_core.boot`. Reported per cell: events, fills (and why not filled), median risk %, win rate, average win and loss in % and in R, net % and net R per trade with 90% ranges, per-day means, excess over (a), (b), (c) with ranges, by quarter, by market state, early / late halves (design reaction days split at the median day), share of trades above +5R and trades per +5R winner, quarters with at least one +5R trade, and the jackknife: net R per trade with the best stock of each quarter removed (best = highest summed net R in that quarter).

## 6. Support rule (exact)

A cell is **"a tradable candidate edge, exploratory"** only if, on the design period: its own net R per trade has a 90% range above zero AND it beats controls (a) and (b) (net R per trade) with ranges above zero AND it stays positive (net R per trade > 0) with the best stock per quarter removed AND it has 60+ fills AND it survives FDR (q <= 0.10). It is **"confirmed on the holdout"** only if the frozen cell's net R per trade is positive on the holdout with at least 20 fills (its 90% range is stated; with fewer than 20 fills: "too few to confirm"). Otherwise the failed conditions are listed. No cell may be called proven.

**Registered ranking** (for the account): the 12 cells by the lower end of the design-period 90% range of net R per trade, ties by the mean.

## 7. The account

Rs 1,50,000; risk 1% of equity a trade (also 0.5% and 2%); at most 6 open; position cap 25% of equity; shares = floor(min(risk x equity / (entry - stop), 0.25 x equity / entry, cash / entry)); 0.20% charged on each side. Equity = cash + open positions at the last close. Same-session candidates beyond free slots are taken in `asym_core.rank_order` order of evening k (63-session strength, then turnover). Run for the two best cells by the registered ranking and for control (a) with the same exit as each. Design period: ten staggered starts (the first session of each of the first ten calendar months that hold a design reaction day), each to the last exit of design-period trades. Holdout: one start per month while months remain (at most ten). Reported: final return worst / median / best, max drawdown, trades per month, idle months (no entry), against holding every stock (equal-weight seasoned universe, daily rebalanced, same dates) and 500 random-pick runs of the same recipe (each trade replaced by a random seasoned universe stock fillable at the same entry session, entry at its open, stop at the same risk % below, same exit with its own ADR; same account rules), as the percentile of the real run among them.

## 8. Reconciliation with what the tool has

Reported, not tested: the EP outcome ladder (`web/public/data/ep.json` study, built by `web/tools/ep_study.py` / `build_ep.py`: price-pattern EP days, results not required, no cost, no control) and the overlap of E-A fills with the frozen three-rule ledger's IGN condition (day return 5%+, volume 2x+ its 50-session median, close in the top 30% of the range; `web/tools/engine_rules.py`, read-only).

## 9. Outputs

`web/tools/results_reaction_core.py`, `web/tools/test_results_reaction_core.py`, `tools/research/edge_results_reaction.py`, `design/data/edge_results_reaction.json`, `design/EDGE_HUNT_B_2026-11-16.md` (generated from the JSON).
