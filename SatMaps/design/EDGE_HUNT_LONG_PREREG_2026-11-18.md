# The long-history test: every candidate on 2010 to 2024 (pre-registration, 18 Nov 2026)

Attribution-ID: attr-satmaps-cloud-edge-hunt-long-20261118-126

Owner, 18 Nov 2026: "Can't you start doing all the work that needs machine here? I cannot access it." Every report since 14 Nov has named one decisive test: the same rules on years they were not chosen on. NSE serves its public daily file back to 2010, so it is run here. **Written before any price before 11 Dec 2024 has been loaded.** Code `web/tools/fetch_bhav_history.py` (download), `tools/research/edge_hunt_long.py` (md5 guard on this file), output `design/data/edge_hunt_long.json`, report `design/EDGE_HUNT_LONG_2026-11-18.md` (generated). Main session alone; no independent auditor.

## Data

- NSE daily files 2010-01-04 to 2024-12-10 (the zipped layout before October 2019, the full layout after), joined to the store already here (to 17 Nov 2026). Weekend special sessions before December 2024 are not fetched. The old layout has no delivery figures; nothing below uses them.
- Loader `web/tools/panel_ca.load_panel` (bonus and split days by estimated ratio). Known weak points in old years, stated now: the futures-and-options list used to tell a crash from a small bonus is the 8 Nov 2026 snapshot; a renamed stock is two symbols; the liquidity line (20-session median turnover Rs 5 crore) is not adjusted for inflation, so early years have fewer stocks. None of the rules is changed for the old years.

## Windows

Store slices of 476 sessions, counted back from the slice ending 2026-11-13 (the window every study so far used) in steps of 309 sessions, so the signal evenings (sessions 126 to 434 of each slice) tile the history without overlap. The slice ending 2026-11-13 is **window 0, already seen**; every earlier slice is **unseen**. A window with fewer than 200 evenings that can be scored is reported as "too thin" and not counted.

Inside each window everything is as in edge hunt D: seasoned stocks only, Rs 1,50,000, risk 1%, 25% cap, 12% open risk, 2 new a day, 8 open, ten starts (every 15th of the first 150 evenings), 0.20% a side (0.25% a side also reported).

## Accounts (all rules fixed as written in edge hunts A, C, D, D2)

- Entries: LEADER (rank 95+, next open), DIP (leaders 1.637+ usual moves under the 20-session high, next open), GAP (gapped 5%+ and held, next open).
- Exit prices: the structure stop with the standard floor (0.5 move), with the wide floor (1.0 move or 3.5%), and a fixed distance of 2.0 and of 2.5 usual daily moves under the entry.
- Exits: SWING; CORE_E20 (half at 3x risk, core to two closes under the 20-session average); CORE10W (core to a weekly close under the 10-week average; standard and wide floor only).
- DIP_BOUNCE: edge hunt C's primary account (leader in an uptrend, 2-session RSI 10 or less, sold on the first bounce), with its per-trade win rate.
- Benchmarks: holding every seasoned stock from each start; 100 random-order accounts (LEADER entry rules on every seasoned stock, SWING exit) at the median start.

## Reading rules (pre-set)

For one account over the counted unseen windows:
- **"holds over the long history"** only if ALL: its median of ten starts beats holding every stock in at least three windows of every four; the median across windows of its median-of-ten is above zero; its worst window's median-of-ten is above -20%.
- Otherwise the report says which condition failed and in which windows.

For a design choice (A against B on the same entry): the number of windows where A's median-of-ten is above B's, the median difference, and a two-sided sign-test p. **"A is better"** only if A wins at least three windows of every four and the median difference is above zero. Choices read: wide floor against standard; fixed 2.0 and 2.5 moves against standard; CORE_E20 against SWING; CORE10W against SWING; DIP against LEADER; GAP against LEADER; LEADER SWING against random picks (position above 95 in at least three windows of every four).

DIP_BOUNCE: "a high win rate holds" only if its per-trade win rate is 60% or more in at least three windows of every four AND its account passes the "holds over the long history" rule.

Whatever the result, it is reported in full, window by window, and the paper accounts keep running. A candidate that fails here is not carried forward as a candidate; one that passes is still exploratory until the forward accounts agree.
