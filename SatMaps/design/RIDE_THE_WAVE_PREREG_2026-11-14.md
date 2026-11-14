# Ride the wave: registration (written before any run, 14 Nov 2026)

Owner's question (14 Nov 2026, verbatim): "For the findings you had about big moves and equally big crashes? Can't we plan our entry and exit in a smart way to ride the moves and exit with lower loss/risk? Trying to ride the big wave? For asymmetric gains we can't we over safe, right?"

**Status of every result: EXPLORATORY.** This window (NSE daily files 2024-12-11..2026-11-13) has been looked at many times by the earlier studies, and the pools below were chosen after seeing it. Nothing here can be tiered (no EDGE, LEAD, MAKES MONEY or BEATS RANDOM ONLY), and no recipe may be called an edge. The only judge is forward paper trading on sessions after this registration.

The run script `tools/research/ride_the_wave.py` stores this file's md5 and refuses to run if the file changes. The md5, this file's modification time and the run's start time are written into `design/data/ride_the_wave.json`. Any change after registration is listed in the report under "changed after registration".

## 1. Data, loader, universe, window

- Prices: NSE daily files in `$BHAV`, adjusted backwards for splits and dividends. Loader: `tools/research/chain_fix_rerun.load_panel_chainfix` (stalk_core.load_panel, then the chain carried across missing sessions; frozen files are not edited). For the reproduction check only (section 7), `stalk_core.load_panel` as published.
- Universe on evening t: `explosion_core.universe_mask` (stalk_core's liquid mask, 20-session median turnover Rs 5 crore+, minus the `asym_core.universe` fund screens, raw close Rs 20+). This is study 2's and study 3's universe; every pool is ANDed with it.
- An evening counts only when `stalk_core.score_day` scores it (it gives the market state and the normal day).
- Normal day (ADR) on evening u = score_day's 20-session mean of (high / low - 1) in %, for every session u (the same formula computed for all sessions, so the confirmation evening of E3 / E4 has one).
- Signal evenings: first entries on evenings t from `combo_core.T_STAGE0 + combo_core.GAP` to `T - 1 - 39 - 10` (study 3's buy-stop cap), so a buy-stop filled on its 10th session still has 40 sessions. E3 / E4 trades whose entry session would be later than `T - 40` are not taken (only the last evening can be affected).
- Market state of a trade = score_day's state on its signal evening t (share of liquid stocks above their 50-day average: 60%+ rising, 40% or less falling, else choppy).
- Early / late: the first 60% / last 40% of signal evenings in the window.

## 2. Pools (fixed; definitions imported, not re-typed)

Unit: the first entry, `combo_core.first_entry(member, combo_core.T_STAGE0)` (in the pool on t and in none of the 20 evenings before), for every pool.

| Pool | Member on evening t (ANDed with the universe) | Source |
|---|---|---|
| C3R | `combo_core.evening_flags(...)["C3R"]`: 3+ days of +10% in the prior 250 sessions, none in t-4..t | study 3 |
| OWNER_COMBO | `combo_core.pool_member(flags, "OWNER_COMBO")`: (S1 or S2E) and C3R and PP | study 3 |
| MOTION_20 | `poly_core.overlays(...)["MOTION_20"]`: asym_core type IN_MOTION and 5-session move 20%+ | study 1 row, as poly_core routes it |
| DAY_TWO | `poly_core.overlays(...)["DAY_TWO"]` = `explosion_core.stacks(...)["S5"]`: up 7%+ today on 3x+ volume, close in the top 15% of the range, not locked | study 2 S5 |
| JUST_EXPLODED | `poly_core.overlays(...)["JUST_EXPLODED"]`: last 10%+ day 2-5 sessions ago counted from the next session | study 2 sign bin |
| ALL_VOLATILE (control pool) | normal day at or above the 80th percentile (`np.percentile`, linear) of the universe's normal days that evening | this study |

`poly_core.overlays` gets `explosion_core.day_features(P, t, S, U, Xc, ev)` (hot tape left NaN: no overlay uses it) and `asym_core.stock_types(P, t, S, Xc.first)`.

## 3. Part 1: the map (descriptive; no rule can fail)

For every first entry: entry = adjusted open of t+1 (skipped, and counted, when t+1 has no open or close or is locked high = low). Sessions k = 0..39 are t+1..t+40; a session with no close is skipped. Normal day = ADR of evening t. All on adjusted prices.

a. **Path order.** Winner20 = some close at or above 1.20 x entry; its first such session k20. Of winners, the share whose low reached 8% / 10% / 15% under entry on a session BEFORE k20 (and, reported apart, only on k20 itself). Faller15 = some close at or under 0.85 x entry, first session kf. Of fallers, the share whose high reached 10% / 20% over entry on a session before kf (same-session apart). Beside both: the same shares over all first entries of the pool.
b. **Excursions.** Best gain (MFE) = highest high of k 0..39 / entry - 1; worst loss (MAE) = lowest low / entry - 1; in % and in normal days (% / ADR). Deciles (10..90) and mean, for all entries, winners (close of k 39, or the last close, above entry) and losers apart. Chart series = the decile lists.
c. **Rider's pullback.** Big winners = MFE 30%+. Peak = the session of the highest high (first one if tied). Before and including the peak: deepest close-to-highest-close pullback, min over k <= peak of (close_k / highest close of 0..k - 1), and deepest low-to-highest-high pullback, min over k <= peak of (low_k / max(entry, highest high of 0..k-1) - 1); in % and in normal days; deciles.
d. **Time to move.** Sessions from entry (k) to the first close 10%+ and 20%+ over entry (deciles among those that got there; count reached). Of Winner20, the share whose close at k 4 (after 5 sessions) and at k 9 (after 10 sessions) was under 1.03 x entry.
e. **The day of the fall.** Of Faller15: the share with one or more gap-downs of 5%+ (open k / close of the previous printed session within the trade, entry for k = 0 excluded, <= 0.95) on sessions 1..kf; the rest = grind. Also the share where the 15% level was first crossed on a gap (open of kf at or under 0.85 x entry).
f. Every table of a-e also split by market state, with counts; a cell with fewer than 30 entries prints "too few".

## 4. Part 2: the grid (4 entries x 3 stops x 4 exits x 2 add-ons = 96 recipes; x 6 pools = 576 cells)

Cost 0.40% of each lot's entry price, round trip. Horizon: 40 sessions from the fill session (k = 0..39), a still-open trade sold at the close of k 39 (or the last close if later sessions do not print). Buy-stop fill-day: pessimistic bound (the fill bar's low counts against the stop) is the headline; the optimistic bound (when the fill bar's low is at or under the stop and its close at or above the entry, the low is taken to come before the fill: explosion_core.optimistic's rule) is beside it. Next-open entries have one bound.

**Entries** (decision time in brackets; the order or entry uses nothing after it):
- E1 (reference): buy-stop at the highest high of t-19..t x 1.001, working t+1..t+10, fills on the first working session whose high reaches it and that is not locked or missing, at the trigger or at the open if the open is above it [evening t]. With S1 exactly `combo_core.standing_order(look=5)` (a session whose 5-session-low stop would be over 2.5 normal days from the trigger is not working). With S2 / S3 every session in the window is working.
- E2 (reference): the open of t+1 [evening t]; not taken when t+1 has no open or close or is locked.
- E3 confirmation: the first session u in t+1..t+10 with return (close / NSE previous close - 1) of 5%+ and volume / median volume of u-49..u of 1.5+; enter at the open of u+1 [evening u]. Not taken if u+1 is missing or locked (no further search).
- E4 pullback in strength: the first session u in t+1..t+10 with |close_u / 10-session average_u - 1| x 100 <= ADR_u and 20-session average_u > 20-session average_(u-5) (averages = `combo_core.moving_average(AC, n, n)`); enter at the open of u+1 [evening u]. Not taken if u+1 is missing or locked.
- Normal day used by the stops: ADR of the decision evening (t for E1 / E2, u for E3 / E4). Same-volatility band: ADR band of the signal evening t.

**Initial stops** (risk R per share = entry - stop level):
- S1 (reference): lowest low of the 5 sessions before the fill session; risk under 0.5 normal days widened to 0.5; over 2.5 normal days: no trade (E1: the order is not working that session). E1 measures the bounds from the trigger (study 3), the others from the entry.
- S2: entry x (1 - 2 x ADR / 100).
- S3: no price stop on k 0, 1, 2; from k 3 the S2 level. R is S2's. Gap risk shown as the worst loss and the share of trades losing more than 1R.

**Exits** (bar order on every session k: (1) a pending next-open exit sells at the open; (2) open at or under the stop: sell at the open; (3) a pending add buys at the open; (4) X1 half sale at the open if the open is at or above +3R; (5) low at or under the stop: sell at the stop, the stop assumed first when the same bar also reaches a target; (6) X1 half sale at +3R if the high reaches it; (7) close rules; (8) k 39: sell at the close):
- X1 (reference) HALF3_TRAIL: half at +3R; once a close is at or above +2R, from the next session the stop is the lowest low of the 5 sessions before that session, ratcheting up only (asym_core's rule).
- X2: on a close under the lowest low of the 10 sessions before that session, sell at the next open [close k]. No target.
- X3: on a close under (highest close from k 0 to that session) x (1 - 3 x ADR / 100), sell at the next open [close k]. No target.
- X4: X3, plus: if the close of k 6 (the 7th session) is under 1.03 x entry, sell at the next open [close k 6].
- The initial stop stays in force under every exit (S3: from k 3).

**Add-on:**
- A0: none.
- A1: one add. Signal at the close of k when the close is at or above entry + 1.5R and the high of k is above the highest high of the 10 sessions before k, no exit pending and no add yet [close k]. At the next open, if the open is at least entry + 1.0R, buy units = R / (open - entry) per initial unit (the same rupee risk to the new stop); otherwise the add is cancelled (one chance only). From that open the whole position's stop is max(current stop, first entry price). Exits act on the whole position; X1's half sale sells half of everything held.
- Units: R and % are per initial lot: net R = (profit - cost) / (initial units x R); net % of entry = (profit - cost) / (initial units x first entry) x 100.

**Measures per cell:** fills; win rate (net % > 0); average win and average loss in R and in %; payoff ratio (average win / |average loss|, in %); net R per trade; net R per day and net % of entry per day (day = signal evening, mean over its trades) with the 90% range from `asym_core.boot` (10-session blocks, 2,000 draws, seed 11); net % of entry per trade; excess over the same recipe on same-volatility stocks: per trade, its net minus the mean net of all universe stock-evenings in its ADR band (`combo_core.adr_band`) on the same evening with the same recipe (bands with fewer than 3 such trades are left out), averaged per evening, with the range (in % of entry and in R); top five stocks by summed gross % of entry, their share of the total gross, and the net per trade without them (% and R); worst single loss in R; share losing more than 1R; early 60% / late 40%; by market state (fewer than 30 fills: "too few").

**Many cells:** BH FDR (`asym_core.bh`) over all 576 cells on the one-sided p of the own net % of entry per day (cells with too few days for a range get p = 1 and still count); q <= 0.10 reported with the count.

**Registered ranking (inside a pool):** cells with 30+ fills; first those whose own net % of entry per day range is above zero, then the rest; within each group by mean net % of entry per day, high to low.

**What counts as support for forward paper (not an edge):** 30+ fills AND own net % of entry per day range above zero AND excess over same-volatility range above zero AND net % per trade without the top five stocks above zero AND q <= 0.10. A cell meeting all of these is only a candidate for a forward paper lane.

## 5. Part 3: the account (C3R and OWNER_COMBO)

Cells: the reference (E1 S1 X1 A0) plus the three highest-ranked other cells of that pool (registered ranking). Rs 1,50,000; risk per trade 0.5%, 1%, 2% of equity (previous close); at most 6 open positions; position value at most 25% of equity; whole shares at the raw entry price; no leverage (cash must cover a buy and its cost); cost 0.20% of traded value on every buy and sale; cash earns nothing; cash from a sale usable next session. Entries are taken on the fill session in order of 63-session strength on the decision evening (`asym_core.rank_order`); a name already held is skipped; a trade that cannot get a slot is skipped. An add buys floor(initial shares x add units), cut to fit the 25% cap and cash. Half sales sell floor(held / 2). Pessimistic bound. Anything open at the store's end is marked at the last close.
Reported: end return, max drawdown (on daily marked equity), trades, win rate, net R per trade, longest losing run (consecutive losing closed trades by exit date); ten staggered starts (every 15th signal evening of the first 150) with median, best, worst; without the top 3 / 5 / 10 stocks (by P&L in the full run at that risk); holding every universe name equal-weight from the first signal evening (next open, never rebalanced, no cost; mean of the names, not median), also per start; 200 random-pick runs (seeds 1..200) of the same recipe, each entry session's candidates being every universe stock-evening's trade with that fill session in random order: share that ended lower, share that grew.

## 6. Tests

`web/tools/test_wave_core.py`, run as a script: every entry, stop, exit and the add-on at its boundary; the vectorised walk equal to a plain per-trade loop on random synthetic paths; X1 with S1 / S2 equal to `asym_core.realized(..., "HALF3_TRAIL")`; E1 with S1 equal to `combo_core.standing_order`; a no-look-ahead test (changing every bar after a decision session changes no decision made on or before it).

## 7. Reproduction before reading

With `stalk_core.load_panel` (as study 3 ran), E1 S1 X1 A0 must give study 3's C3R 166 fills -0.018R (pessimistic) and OWNER_COMBO 94 fills +0.034R per trade (within 0.0006); otherwise the run stops.
