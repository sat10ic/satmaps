# Four more paper accounts: core-hold exit, wider stop floor, dip and gap entries (pre-registration, 18 Nov 2026)

Attribution-ID: attr-satmaps-cloud-paper-portfolio-core-20261118-124

Written before any forward row exists: the store ends at the 17 Nov 2026 close and these accounts count only evenings after it. PAPER ONLY: no real order is ever placed. Code `web/tools/paper_portfolio_core.py` (refuses to run if this file's md5 changes; fingerprint over its rule text, constants and the source of every imported rule function). Output `web/public/data/paper_portfolio_core.json` and `design/data/paper_portfolio_core.json`, the document shape of `paper_portfolio_leaders.json`.

## Plain statements

1. All four come from edge hunt D and D2 (`design/EDGE_HUNT_D_2026-11-18.md`, `design/EDGE_HUNT_D2_2026-11-18.md`): **exploratory, on a used window**. In that window the gaps between several of these variants were inside the noise (single starts moved up to 23 points when the price loader was corrected), and all of them were flat or down in the two unseen months. They are run on paper because paper is the only way left to tell them apart.
2. This file never calls an account proven. The local 2010 re-run and the forward rows decide.
3. The four accounts that started on 17 Nov (`paper_portfolio_leaders.json`, `paper_portfolio_dip.json`) are not changed. LEADER_ACCOUNT there is the comparison for accounts 1 and 2 here; it runs on the older loader, which is stated wherever they are shown side by side.

## Common rules

Engine: `tools/research/edge_hunt_d.py` (`run_account_d`, `build_orders`, `make_days`, `core_class`, `slow_lines`) and `tools/research/edge_hunt_d2.py` (`wide_floor_days`), imported. Prices `web/tools/panel_ca.load_panel` (bonus and split days resolved); per-evening inputs `tools/research/edge_hunt_a.py prepare`; liquid age `web/tools/liquid_age.py`. Start: signal evenings strictly after the 17 Nov 2026 close; entries at the next session's open. Rs 1,50,000; risk 1% of equity; position value at most 25%; open risk at most 12%; 2 new a day, 8 open; whole shares; 0.20% a side. Seasoned stocks only (liquid age 20+), 20-session median turnover Rs 5 crore+. No entry without a print or on a locked bar. Benchmark: holding every seasoned stock from the first entry open.

Exits: **SWING** = half sold at 3x risk, the rest trailed under the 5-session low once a close is 2x risk up, 40-session limit. **CORE** = the same until half is sold at 3x risk; the remaining half then has no time limit and no 5-session trail and is sold at the open after two consecutive closes under its 20-session exponential average; the original stop stays as a floor.

Stop floor: **standard** = risk at least 0.5 and at most 2.5 usual daily moves. **wide** = risk at least the larger of 1.0 usual daily move and 3.5% of the entry; at most the larger of 2.5 usual daily moves and that floor.

## The four accounts

| Account | Entry | Stop | Exit |
|---|---|---|---|
| LEADER_CORE20 | strength rank 95+, strongest first | under the 3-session low, standard floor | CORE |
| LEADER_WIDE | strength rank 95+, strongest first | under the 3-session low, wide floor | SWING |
| DIP_CORE20_WIDE | rank 95+ and the close 1.637 or more usual daily moves under the 20-session high, strongest first | under the 3-session low, wide floor | CORE |
| GAP_CORE20 | opened 5%+ above the previous close and closed at or above its open; by strength rank | the signal day's low, standard floor | CORE |

Tonight's orders (the latest evening) are a plan: entry estimated at the latest close, stop and size from that estimate.

## Finality

Equity points, an evening's orders and closed trades are final once their session has printed or the trade closed; the account is replayed from the start on every run, final rows in the kept file are kept as first written and any difference is counted in `_meta.replay_conflicts`. The futures-and-options list the loader uses to tell a crash from a bonus is a dated snapshot; a change in it shows up as a replay conflict, not a silent edit.

## Read rules

1. **Kill check** at the first run with 26+ weeks run AND 40+ closed trades (GAP_CORE20: 30): "stopped" if the max drawdown is beyond -35%, or the whole 90% range of net R per closed trade is below zero (`asym_core.boot`, closed trades in exit order, blocks of 10, 2,000 draws, seed 11). Otherwise "kill check passed: keep running". Written once.
2. **Side by side, no verdict**, once each of a pair has 40 closed trades: LEADER_CORE20 against LEADER_ACCOUNT (does holding the core add); LEADER_WIDE against LEADER_ACCOUNT (does the wider floor add): return, max drawdown, win rate, mean net R, 5x-risk trades per 100.
3. Decisive: the local 2010 re-run or about 30 months forward; not made by this file.

## Checks (scratch only)

(i) Start moved back to edge hunt D's first start on the store cut at 2026-11-13: each account's return and trade count equal edge hunt D / D2's first-start rows. (ii) Tonight's pool on past evenings equals that evening's real candidates in the same order, for each entry. (iii) Grow the store (two earlier cuts, then full): 0 replay conflicts, no final row changes. (iv) The real run twice is byte-identical apart from the build time.
