# Stock strength and group strength: registration (written before any run, 16 Nov 2026)

Owner's question (16 Nov 2026, verbatim): "You asymmetric studies... Did it consider RS of stocks as well? And thematic strength?"

**Status of every result: EXPLORATORY.** This window (NSE daily files 2024-12-11..2026-11-13) has been looked at many times by the earlier studies (asymmetry map, upper-circuit precursors, combined factors, ride the wave, follow-up tests). Nothing here can be tiered (no EDGE, LEAD, MAKES MONEY or BEATS RANDOM ONLY), and no cell may be called an edge. A cell that meets the support rule (section 8) is at most "a candidate for forward paper". The only judge is forward paper trading on sessions after this registration.

The run script `tools/research/rs_group_strength.py` stores this file's md5 and refuses to run if the file changes. The md5, this file's modification time and the run's start time are written into `design/data/rs_group_strength.json`. Any change after registration is listed in the report under "changed after registration".

## 1. Data, loader, universe, window

- Prices: NSE daily files in `$BHAV`, loader `web/tools/panel_fixed.load_panel` (adjusted chain carried across missing sessions).
- Universe on evening t: `explosion_core.universe_mask(P, t, S)` (stalk_core's liquid mask, 20-session median turnover Rs 5 crore+, minus the `asym_core.universe` fund screens, raw close Rs 20+), with `S = stalk_core.score_day(P, t)`. An evening counts only when score_day scores it. "Liquid member" below always means a member in this universe that evening.
- Market state of evening t = score_day's state (share of liquid stocks above their 50-day average: 60%+ rising, 40% or less falling, else choppy).
- Normal day (ADR) of evening t = score_day's `adr` (20-session mean of high / low - 1, in %).
- Signal evenings: t from the first session dated 2025-06-17 or later (study 1's first signal day) to `T - 1 - 39 - 10` (the wide-trail buy-stop can fill on its 10th session and still have 40 sessions). Cell membership is also computed on the 20 scored evenings before the first signal evening so that the first-entry rule can be applied from the first signal evening.
- Early / late: the first 60% / last 40% of signal evenings.

## 2. Group membership

- Levels: **sector**, **industry**, **sub-industry** = the `sector`, `ind`, `sub` fields of `web/public/data/today_slice.json` rows (session 2026-11-08), read exactly as `web/tools/build_cloud_daily.taxonomy()` reads them. **Theme** (fourth level, only where a stock has one) = `config/super_themes.json` by the same rule as `build_cloud_daily.taxonomy()` (a theme's members are the stocks in its listed sub-industries or industries, plus listed symbols, minus excluded symbols); a stock in two or more themes is assigned to the first such theme in the file's order (the count of such stocks is reported).
- **Membership is the 8 Nov 2026 map applied to every past evening.** A stock that left the market before 8 Nov has no group; a stock's group is assumed not to have changed.
- Coverage reported for each level: share of universe stock-days on signal evenings with a group label, and with a group that counts that evening (section 3).
- Sensitivity for the map: symbols whose first print in the store is after 2025-06-30 (they joined the market inside the window). Count reported; the headline industry cells (section 5) are re-run with these symbols removed from the groups AND from the cells.

## 3. Group strength on evening t (data at or before the close of t only)

For stock j in group g at a level, using only the OTHER liquid members of g that evening (leave-one-out: j never counts in its own group's figures):

- **Group counts** on evening t when g has 5+ liquid members with a finite 60-session return, so each member's figures rest on 4+ other members. A stock whose group does not count has no group strength that evening (it is outside every group cell at that level).
- r20 / r60 = AC[t] / AC[t-20] - 1 and AC[t] / AC[t-60] - 1 (adjusted closes; NaN if either is missing). Group return = equal-weight mean over the other liquid members with a finite value.
- Group full value v_g = the same mean over ALL liquid members (used only to rank OTHER groups against j's group).
- **Group rank** (percentile) for j: G = number of groups that count that evening; pct = 100 x (1 + number of counting groups g' other than g with v_g' < j's leave-one-out value) / G. Computed for r60 (headline) and r20 (reported). Top quintile = pct > 80; top two quintiles = pct > 60; bottom two quintiles = pct <= 40; bottom quintile = pct <= 20.
- **Group breadth** = share (%) of the other liquid members with AC[t] above the mean of AC[t-49..t] (NaN-skipping, as score_day). **Breadth thrust** = breadth on t minus breadth on t-10, each leave-one-out on that evening's universe; NaN unless g counts on both evenings and j's group has 4+ other liquid members on t-10.

## 4. Stock strength

- (a) **Market rank** = score_day `rs`: percentile of the 63-session move (AC[t] / AC[t-62] - 1) among liquid stocks, 0-100.
- (b) **Rank inside its group**: among the liquid members of g (j included), by AC[t] / AC[t-62] - 1. Top-2 = fewer than two other members with a higher value. In-group percentile = 100 x (1 + members with a lower value) / members; bottom half = in-group percentile <= 50.
- (c) **Strength change** = rs[t] - rs[t-20] (NaN when the stock was not liquid on t-20). +10 points or more = rising, -10 or less = fading, else flat (`build_stock_axes.py` RS_VELOCITY_v1 cuts).
- **Strength decile** (for the same-strength control) = min(9, floor(rs / 10)), over universe rows with a finite rs.
- 60-session high: AC[t] >= 0.90 x the highest adjusted high of t-59..t = "within 10% of its 60-session high".

## 5. Cells (fixed; membership on evening t, ANDed with the universe)

Headline level = industry. "Group strong" = group r60 pct > 80.

| Cell | Member on evening t |
|---|---|
| SS_GS | rs >= 80 AND group strong |
| SS_GN | rs >= 80 AND group counts AND not group strong |
| SN_GS | rs < 80 AND group strong |
| SN_GN | rs < 80 AND group counts AND not group strong |
| GROUP_STRONG | group strong (control: group alone) |
| GROUP_WEAK | group r60 pct <= 20 |
| LEADER_IN_LEADER | rs >= 90 AND top-2 inside its group AND group strong |
| LAGGARD_IN_LEADER | in-group percentile <= 50 AND group strong |
| LEADER_IN_LAGGARD | rs >= 90 AND group r60 pct <= 40 |
| GROUP_THRUST | breadth thrust >= 25 points AND within 10% of its 60-session high |
| RISING_STRENGTH | 60 <= rs < 90 AND strength change >= +10 AND group r60 pct > 60 |
| STOCK_STRONG | rs >= 80 (control: stock alone; no level) |
| ALL | every universe row (reference; not tested; no first-entry rule) |

Secondary levels: sector, sub-industry and theme, each with SS_GS, GROUP_STRONG, GROUP_WEAK, LEADER_IN_LEADER, LAGGARD_IN_LEADER, GROUP_THRUST, RISING_STRENGTH (7 x 3 = 21).

**Tested cells: 12 headline (all above but ALL) + 21 secondary = 33.** The FDR family is these 33 cells on the primary test (section 6). A secondary family (the same 33 cells on the reference recipe's excess over same-strength stocks per day) is reported beside it.

**Unit:** the first entry, `combo_core.first_entry(member, defined_from)` (in the cell on t and in none of the 20 evenings before; `defined_from` = the first evening on which membership is computed), for every cell but ALL.

## 6. Rates (outcomes after t; `combo_core.outcomes` on `explosion_core.events`)

- **Explosion within 20 sessions** = `x20` (an explosion, study 2's definition, in t+1..t+20). **15% fall** = `fall20` (a close at or under 0.85 x the close of t in t+1..t+20).
- Expected count for a first entry on evening t = the rate among ALL universe rows on the same evening (**ALL**), in the same normal-day band `combo_core.adr_band` (**SAME-VOLATILITY**), or in the same strength decile (**SAME-STRENGTH**). A matched cell with fewer than 3 rows that evening gives no expectation and the entry is left out of that lift.
- **Lift** = observed count / expected count over the cell's first entries. 90% range: 10-session block bootstrap over the series of signal evenings (2,000 draws, seed 11, blocks of evenings in order as `asym_core.boot` draws them), lift recomputed as a ratio on each draw. One-sided p for "lift > 1" = `asym_core.boot` on the per-evening series (observed minus expected count).
- **Primary test** of every cell: explosion-within-20 lift against SAME-STRENGTH, p as above. BH (`asym_core.bh`) over the 33 cells; q <= 0.10 counts.
- Reported beside: lifts against ALL and SAME-VOLATILITY, the 15% fall lifts, early / late lifts, by market state (lift against same-strength; "too few" under 30 first entries), share of the cell's explosions in its top five stocks.

## 7. Traded (two recipes fixed now)

- **REF** (study 1's reference): signal evening t; entry = adjusted open of t+1 (not taken if t+1 has no open or close or is locked high = low); stop = LOW3 = lowest low of t-2..t, `asym_core.apply_bounds` from the entry with the ADR of t (risk under 0.5 normal days widened to 0.5; over 2.5 normal days no trade); exit HALF3_TRAIL (`wave_core.walk(..., "X1")`, which the wave tests assert equals `asym_core.realized` HALF3_TRAIL); 40 sessions; cost 0.40% round trip in R.
- **WIDE** (ride-the-wave `E1S3X4A0`): buy-stop at the highest high of t-19..t x 1.001 working t+1..t+10 (`wave_core.entry_e1(..., "S3")`); stop 2 normal days (ADR of t) under the entry, not active on sessions 0..2 (`wave_core.stop_levels("S3")`, `free = 3`); exit X4 (close 3 normal days under the highest close, or not up 3% after 7 sessions, out next open); no add-on; 40 sessions; pessimistic fill-day bound; cost 0.40%.
- Each recipe is run on every universe row of every signal evening (the controls) and read on the cells' first entries.
- Per cell: fills, net R per trade, net R per day with 90% range (`asym_core.boot` over the per-evening means), net % of entry per trade, median risk % of entry, excess over the same recipe on SAME-STRENGTH stocks (per trade: net R minus the mean net R of that evening's same-decile universe trades, 3+ needed) per day with 90% range, excess against ALL beside it, top five stocks by summed gross % with net R per trade and excess without them, early / late, by market state ("too few" under 30 fills).

## 8. What counts as support (per cell; all must hold)

1. explosion lift against SAME-STRENGTH with a 90% range above 1.00 AND BH q <= 0.10 (primary family of 33);
2. late 40% explosion lift against SAME-STRENGTH above 1.00;
3. REF excess over SAME-STRENGTH per day with a 90% range above zero;
4. REF excess over SAME-STRENGTH per trade still above zero without the cell's top five stocks;
5. 60+ first entries.
A cell meeting all five is "a candidate for forward paper (not an edge)"; otherwise "no support". The 15% fall lift, the WIDE recipe, by-state rows and the levels' agreement are reported, not scored.

## 9. Placebo for group strength (industry level)

200 shuffles (seeds 1..200). On each signal evening (and the evenings needed before them), the industry labels of universe rows are permuted at random among rows of the same strength decile (an unlabelled row keeps its place in the shuffle as a label "none"); group figures and cells are recomputed from the shuffled labels exactly as in sections 3 and 5. Because shuffled membership changes from evening to evening, the placebo and the real figure are compared on ALL member rows (every evening in the cell, no first-entry rule). Statistics: (i) GROUP_STRONG explosion lift against SAME-STRENGTH; (ii) SS_GS explosion lift against SAME-STRENGTH; (iii) GROUP_STRONG REF excess over SAME-STRENGTH per trade; (iv) GROUP_STRONG WIDE excess over SAME-STRENGTH per trade. Reported: the real value, the placebo's 5th / 50th / 95th percentiles and the share of shuffles at or above the real value. If the real value sits inside the placebo's middle 90%, the report says plainly that group strength adds nothing measurable beyond stock strength on that statistic.

## 10. The account (Rs 1,50,000, 1% risk)

- Lanes: the two best headline tested cells by the ranking below, and STOCK_STRONG (control). Each lane on REF and on WIDE.
- Ranking: among SS_GS, SS_GN, SN_GS, SN_GN, GROUP_WEAK, LEADER_IN_LEADER, LAGGARD_IN_LEADER, LEADER_IN_LAGGARD, GROUP_THRUST, RISING_STRENGTH with 60+ REF fills: first those whose REF excess over SAME-STRENGTH per day has a range above zero, then by that excess's mean, high to low.
- Rules: `wave_core.Account` (at most 6 open, a position at most 25% of equity, risk 1% of previous-close equity, whole shares at the raw entry price, no leverage, 0.20% cost each side), candidates on each fill session in strength order (rs of the decision evening, then 20-session median turnover), marked at the store's last close.
- Reported: return and max drawdown from the first signal evening; ten staggered starts (every 15th of the first 150 signal evenings) median / worst / best and worst drawdown and starts beating holding every stock; without the lane's top 3 / 5 / 10 stocks (by rupee result in the full run); holding every universe stock equal weight from each start; 200 random-pick runs (seeds 1..200: every universe trade of the same recipe, in random order on each fill session) with their 5 / 50 / 95th percentiles and the share ending lower than the lane.

## 11. Description (no test)

- Evenings (per market state) with at least one counting industry in the top quintile, and with at least one top-quintile industry that is also up over 60 sessions with breadth 50%+ ("strong in plain terms").
- Persistence: of industries in the top quintile (full value) on evening t, the share still top-quintile on t+20 and t+60 (among industries counting on both), against the 20% that chance gives.
- 13 Nov 2026 (the store's last evening): the five strongest and five weakest industries by r60 (members, r20, r60, breadth, thrust), and the names each headline cell holds that evening (membership, not first entry), as counts and names: description only, no verdict.

## 12. What this cannot show

- Membership is tonight's map; delisted stocks have no group (coverage reported).
- 63-session strength selects on past return; the placebo in study 1 could not clear it of that, and this study does not either: it asks only whether the group adds anything beyond the stock's own strength.
- One 17-month window, after many looks; every result is exploratory.
