# V3 data field guide (16 Nov 2026)

Two new payloads for the pictures in `design/LAYMAN_DESIGN_V3_2026-11-16.md` that no file carried before. Both hold descriptive data only: no tier, no rating word, nothing about what to do. Both are byte-stable (no build time inside) and under 1.5 MB.

| File | Builder | Test | Size (13 Nov store) |
|---|---|---|---|
| `web/public/data/outcome_shapes.json` | `web/tools/build_outcome_shapes.py` | `web/tools/test_build_outcome_shapes.py` | about 130 KB |
| `web/public/data/group_history.json` | `web/tools/build_group_history.py` | `web/tools/test_build_group_history.py` | about 397 KB |

Words on screen follow section 5 of the design: "kind of setup" for playbook, "rupees made per Rs 100 risked" for R, "exit price if wrong" for stop, "actively traded stock" for liquid.

## 1. `outcome_shapes.json`: dot pile (step 3) and path fan (step 4)

What it is: the trades of each kind of setup in study 1's window (signals 17 Jun 2025 to 15 Sep 2026, entries from 18 Jun 2025, outcomes up to 12 Nov 2026; the store is read to 13 Nov 2026 on every build, so later sessions never move a past shape), routed and traded exactly as tonight's read would route and trade them, with each kind's own buy, exit-price-if-wrong and exit rule, 0.40% round-trip cost. The prices come from the corrected loader (`panel_fixed`). The audited studies' own loader is used only for the check in `_meta.reproduction`.

### Shape

```json
{
  "_meta": {
    "session": "2026-11-13",
    "window": {"first_signal": "2025-06-17", "last_signal": "2026-09-15", "signal_evenings": 309, "first_entry": "2025-06-18", "last_outcome_session": "2026-11-13"},
    "price_loader": "panel_fixed",
    "quantile_levels": [1, 3, 5, "...", 99],
    "fan_sessions": [0, 1, 2, "...", 20],
    "definitions": {"...": "one plain line per field"},
    "reproduction": {"rule": "...", "cells": {"MOTION_20": {"audited": {"trades": 716, "net_r_per_trade": 0.1614}, "audited_loader": {"trades": 716, "net_r_per_trade": 0.1614}, "corrected_loader": {"trades": 716, "net_r_per_trade": 0.1614}, "audited_loader_equals_audited": true}}},
    "what_this_is_not": "..."
  },
  "playbooks": {
    "NEAR_HIGH": {
      "name": "Strong, resting near its high", "what": "...", "entry": "...", "stop": "...", "exit": "...",
      "routed_stock_days": {"rising": 18393, "choppy": 19249, "falling": 10625, "all": 48267},
      "states": {
        "choppy": {
          "newly_liquid_share_pct": 2.9, "study_row": "B|NEAR_HIGH|choppy|LOW3", "study_row_trades": 19316, "routed_to_an_overlay": 470,
          "all_stocks": {"trades": 18846, "stocks": 1082, "too_few": false, "dot_pile": {}, "path_fan": {}},
          "seasoned": {
            "trades": 18295, "stocks": 1028, "too_few": false,
            "dot_pile": {"quantiles_per_100": [-180.9, -141.2, "... 50 values ..."], "mean_per_100": -27.34, "median_per_100": -111.49,
                         "lost_pct": 74.7, "stopped_within_3_sessions_pct": 41.5, "reached_3x_risk_pct": 22.2, "median_cost_per_100": 14.8},
            "path_fan": {"p10": [-119.6, -123.7, "... 21 values ..."], "p25": [], "p50": [-22.1, -31.8, -47.4, "..."], "p75": [], "p90": [],
                         "open_pct": [81.4, 67.3, 58.4, "..."], "stop_level_per_100": -100,
                         "never_worked_pct": 23.8, "stopped_before_up_100_pct": 52.2,
                         "losers": {"trades": 13659, "median_exit_session": 2.0, "out_by_session_2_pct": 55.2, "out_by_session_5_pct": 74.0, "out_by_session_10_pct": 86.7}}
          }
        },
        "rising": {}, "falling": {}, "all": {}
      }
    },
    "RESULTS_OUT": {"name": "Results just filed", "routed_stock_days": {}, "states": null, "null_reason": "no study holds a trade record for this sign ..."}
  }
}
```

(The example is the real NEAR_HIGH choppy seasoned cell of the 13 Nov build, with arrays shortened. Playbook order: MOTION_20, DAY_TWO, RESULTS_OUT, JUST_EXPLODED, YOUNG, BOUNCE, IN_MOTION, NEAR_HIGH, PULLBACK, QUIET. State keys: rising, choppy, falling, all.)

### Fields, one line each, and the picture that uses it

| Field | Plain meaning | Picture |
|---|---|---|
| `playbooks.<id>.name` / `what` | the kind of setup in plain words (from `poly_core.PLAYBOOKS`) | dot pile and path fan titles |
| `entry` / `stop` / `exit` | the buy rule, the exit price if wrong and the exit rule the trades used | "how to read this" line, timeline (step 4) |
| `routed_stock_days` | how many past stock-evenings fell into this kind, before any trade rule | caption ("from 18,846 past trades") |
| `states.<state>` | the same kind in rising, choppy or falling markets, or all together | pick tonight's state; the switch "all market conditions together" |
| `seasoned` | trades with stocks in their first 20 actively traded evenings removed; **draw this by default** | dot pile, path fan |
| `all_stocks` | every trade, newly traded stocks included | optional "include newly traded stocks" switch |
| `newly_liquid_share_pct` | how many of 100 trades were by newly traded stocks | footnote under the switch |
| `trades`, `stocks` | number of past trades and of different stocks in the cell | caption |
| `too_few` | true under 60 trades: shapes are null; show "not enough past trades to draw this" | dot pile, path fan empty state |
| `dot_pile.quantiles_per_100` | 50 values, one per dot: each dot stands for 2 of every 100 past trades, at its result per Rs 100 risked | **dot pile** (amber left of 0, teal right) |
| `dot_pile.mean_per_100` | the average result per Rs 100 risked | the one marked tick on the dot pile |
| `dot_pile.median_per_100` | the middle trade's result | hover |
| `dot_pile.lost_pct` | trades that ended below zero, out of 100 | dot pile title ("75 of 100 lost") |
| `dot_pile.stopped_within_3_sessions_pct` | trades out at the exit price within the entry session and the 2 after it, out of 100 | dot pile pointer, path fan pointer |
| `dot_pile.reached_3x_risk_pct` | trades whose price reached 3 times the risk above the buy before the exit price, out of 100 | dot pile pointer at +300 |
| `dot_pile.median_cost_per_100` | the middle cost per Rs 100 risked; why a stopped trade sits left of -100 (by about 9 to 20 in the type cells, about 4 in MOTION_20) | "how to read this" line |
| `path_fan.p50` | the middle path, sessions 0 to 20 after the buy | **path fan** line |
| `path_fan.p25` / `p75` | the darker band: where half of past trades were at each close | path fan dark band |
| `path_fan.p10` / `p90` | the lighter band: where most (80 of 100) were | path fan light band |
| `path_fan.open_pct` | trades still holding at each close, out of 100 | path fan under-strip or hover |
| `path_fan.stop_level_per_100` | the exit price on this scale, always -100 | path fan horizontal line "exit price if wrong" |
| `path_fan.never_worked_pct` | ride-the-wave's "never worked": closed 15%+ under the buy within 40 sessions without first trading 10% above it, out of 100 | path fan pointer "never worked" |
| `path_fan.stopped_before_up_100_pct` | hit the exit price before ever being up Rs 100 per Rs 100 risked, out of 100 | path fan pointer (alternative wording) |
| `path_fan.losers` | of the losing trades: the middle exit session and how many were out by sessions 2, 5, 10 | path fan pointer "losers usually fail early" |
| `study_row`, `study_row_trades`, `routed_to_an_overlay` | the study row of the same type and state, its trade count, and how many of its trades tonight's routing sends to another kind instead | table view, footnote |
| `null_reason` | why RESULTS_OUT and JUST_EXPLODED have no shapes | empty state ("never tested as a trade") |
| `_meta.quantile_levels` / `fan_sessions` | the percentile of each dot (1, 3, ..., 99) and the session of each fan value (0..20) | axes |
| `_meta.reproduction` | the audited figures, recomputed on the studies' loader and on the corrected loader; `audited_loader_run` false (the evening build) leaves the studies'-loader columns null | verifier only |
| `_meta.below_minus_100` | plain words and counts for why the middle trade shows a loss bigger than Rs 100 per Rs 100 risked: share out at the exit price (exactly -100 before cost), share out below it (gap) and their extra loss, the middle cost per Rs 100 risked | "how to read this" line under the dot pile |
| `_meta.definitions["path_fan.session_0"]` | session 0 is the entry session's close, so the fan does not start at zero | fan axis note |
| `_meta.store.pinned` | the store is cut at 13 Nov 2026 on every build | verifier only |

Rules to state on screen: a trade that has exited keeps its realised result on the fan from its exit session on; values are after the 0.40% cost; a gap through the exit price can end below -100; session 0 is the entry day's close.

Why the middle dot sits under -100 (independent audit 16 Nov, `tools/research/v3_data_audit.py`): about 7 in 10 trades end at the first exit price, exactly -100 before cost; the 0.40% round trip is 0.40 / risk% of the amount risked, about 15 to 20 per Rs 100 for a typical 2-2.7% LOW3 risk in the type cells (4 in MOTION_20, whose risks are about 10%); 3-6 in 100 open below the exit price and lose about 40-70 more. Risk is measured from the real entry (next open or buy-stop fill), cost is taken once.

## 2. `group_history.json`: rank race, dot rows, rotation quarters, market map, peer row (steps 2 and 4)

What it is: for sector, industry, sub-industry and theme groups (cloud_groups.json's taxonomy and rules, membership as of the 8 Nov 2026 taxonomy file applied to the past), 26 weekly snapshots (last session of each Monday-to-Sunday week, newest = the store's last session), and the latest session's members.

### Shape

```json
{
  "_meta": {"session": "2026-11-13", "weeks": ["2026-05-22", "...", "2026-11-13"], "window": {"first_week": "2026-05-22", "last_week": "2026-11-13", "weeks": 26, "extra_weeks_for_momentum": 4},
            "definitions": {"...": "one plain line per field"}, "what_this_is_not": "..."},
  "market": {"ret60_pct": [8.1, "... 26 values ...", -0.28], "turnover_today_cr": 102088.72, "universe_stocks_today": 983},
  "levels": {
    "sector": {
      "membership": {"taxonomy_file": "web/public/data/today_slice.json", "as_of": "2026-11-08", "rule": "membership as of 2026-11-08 applied to every past week ..."},
      "groups": 11, "ranked_latest": 11, "quadrants_latest": {"fading": 3, "improving": 1, "lagging": 4, "leading": 3},
      "rows": {
        "Healthcare": {
          "weekly": {"members": [94, 97], "ret20_pct": [3.98, 6.61], "rank20": [1, 1], "ret60_pct": [3.95, 5.38], "rank60": [2, 2],
                     "above50_pct": [52.1, 59.8], "rel_strength": [5.22, 5.65], "momentum": [2.67, 3.72], "quadrant": ["leading", "leading"]},
          "rank20_change_12_weeks": 3,
          "latest": {"members": ["AARTIDRUGS", "AARTIPHARM", "..."], "turnover_today_cr": 7028.07, "turnover_share_of_market_pct": 6.88}
        }
      }
    },
    "industry": {}, "sub_industry": {}, "theme": {}
  },
  "stocks": {"360ONE": {"ret_1d_pct": -1.18, "ret_5d_pct": 2.78, "ret_20d_pct": 9.67, "turnover_20d_median_cr": 82.74, "turnover_today_cr": 34.22}}
}
```

(Weekly arrays have 26 values, oldest first, aligned with `_meta.weeks`; the example shows the last two. `null` = the group had fewer than 4 actively traded members that week.)

### Fields, one line each, and the picture that uses it

| Field | Plain meaning | Picture |
|---|---|---|
| `_meta.weeks` | the date of each weekly snapshot, oldest first | rank race x-axis, rotation tails |
| `weekly.rank20` | the group's place among its level by 20-session return that week, 1 = strongest | **rank race** lines (last 12 values) |
| `rank20_change_12_weeks` | places climbed in 12 weeks (rank 12 weeks before the latest minus the latest) | rank race: the three biggest climbers in colour |
| `weekly.ret20_pct` | the group's average 20-session move that week, % | rank race hover; **peer row** (group among all groups) |
| `weekly.ret60_pct` / `rank60` | the same over 60 sessions | hover, table |
| `weekly.above50_pct` | members above their 50-day average, out of 100 | hover ("in an uptrend, out of 100") |
| `weekly.members` | actively traded members that week | hover |
| `weekly.rel_strength` | the group's 60-session move minus the whole market's, percentage points | **rotation quarters** x |
| `weekly.momentum` | change of that over the last 4 weeks, percentage points | **rotation quarters** y |
| `weekly.quadrant` | leading / fading / lagging / improving by the signs of the two above (0 counts with the minus side) | quarter labels, tail colour |
| `quadrants_latest` | how many groups sit in each quarter this week | rotation caption |
| `latest.members` | today's actively traded members | **dot rows** (one dot per member), peer row |
| `latest.turnover_today_cr` | money traded in the group today, Rs crore | **market map** box size |
| `latest.turnover_share_of_market_pct` | that over the whole market's, out of 100 (themes overlap) | market map hover |
| `stocks.<sym>.ret_1d_pct` | the stock's move today, % | dot rows (dot position), market map colour (group average from members) |
| `stocks.<sym>.ret_5d_pct` / `ret_20d_pct` | its 5- and 20-session move, % | peer row (20-day dot), hover |
| `stocks.<sym>.turnover_20d_median_cr` | its usual daily money traded (median of 20 normal sessions), Rs crore | busy map, dot size |
| `stocks.<sym>.turnover_today_cr` | its money traded today, Rs crore | market map (stock level), busy map |
| `market.ret60_pct` | the whole market's average 60-session move each week (the base of rel_strength) | rotation "how to read this" |
| `market.turnover_today_cr` | every actively traded stock's turnover today | market map total |

Rules to state on screen: equal weight (every member counts the same); a group needs 4 actively traded members; membership is today's list applied to the past; the latest week may be part-week: `_meta.newest_week.part_week` says so (true when the last session falls before Friday).

## 3. Checks that back these files

* `test_build_outcome_shapes.py`: on the studies' own loader and store, the 20%+ in-motion kind reproduces +0.1614 per Rs 1 over 716 trades and +0.1228 over 577 with newly traded stocks removed; the average stock and all 18 type x state cells equal `design/data/asym_map.json`; study 2's day-two list equals `explosion_signs.json`; the per-session values equal the core's own simulation cut at each session; liquid ages and routing equal `liquid_age.py` and `build_poly_read.compute`; byte-stable rebuild; with later daily files present and no cut set the build still reads to 13 Nov and gives the same playbooks; an evening build (`--no-audit-loader`) leaves the studies'-loader columns null.
* `test_build_group_history.py`: the latest week equals `cloud_groups.json` for every group (148); 10 groups recomputed by plain loops; a store cut at 3 earlier week-ends gives the same week; byte-stable rebuild.
