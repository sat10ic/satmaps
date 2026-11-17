# Edge hunt D: hold the core, enter without chasing, and a first reason reader (pre-registration, 18 Nov 2026)

Attribution-ID: attr-satmaps-cloud-edge-hunt-d-20261118-122

Owner, 18 Nov 2026: run three focused tests, with the bonus / split day loader bug fixed first; let the four paper accounts run untouched.

Written before any run. Code: `web/tools/panel_ca.py` (loader), `tools/research/edge_hunt_d.py` (refuses to run if this file's md5 changes), `tools/research/reason_reader.py`; tests `web/tools/test_panel_ca.py`, `tools/research/test_edge_hunt_d.py`; output `design/data/edge_hunt_d.json`, `design/data/reason_reader.json`; report `design/EDGE_HUNT_D_2026-11-18.md` (generated). Binding beside `design/STUDY_METHOD_ADDENDUM_2026-11-16.md`. Main session alone; second-route checks, no independent auditor.

## Plain statements, before any result

1. **The window is used.** Signals 2025-06-17..2026-09-15, store cut 2026-11-13: the window on which the leader rule was chosen (edge hunt A), the dip tercile was seen (A), and the gap and limit-close signs were seen (the 17 Nov scan). Every result is **EXPLORATORY** and biased upward by that history. The 2010 re-run on the local machine and the forward paper accounts decide.
2. **The Cupid example motivated the core-hold exit.** Each core-hold account is therefore also reported with CUPID removed from all signals.
3. Seasoned only (liquid age 20+). Rs 1,50,000, risk 1%, 25% position cap, 12% open-risk cap, 2 new a day, whole shares, as edge hunt A.
4. The paper ledgers are not touched: they keep the loader and rules they were frozen with.

## Part 0. Loader: bonus and split days (`web/tools/panel_ca.py`)

`stalk_core` treats a day more than 25% away from NSE's unadjusted previous close as a corporate action and assumes the adjusted price did not move that day. The new loader estimates the share ratio instead: q = previous printed raw close / the day's raw open; the ratio r is the member of {1.1, 1.2, 1.25, 1.333, 1.5, 1.667, 2, 2.5, 3, 4, 5, 6, 8, 10, 20} nearest q in log terms, accepted when the open is within 12% of previous close / r; the day's return is then close / (previous close / r) - 1 and the price chain uses it. Days with a rise beyond 25%, and days where no ratio is accepted, stay as before (flat). **Amended 18 Nov before any account was run**, after the loader's own diagnostics showed the old rule also wipes real crashes: a stock on the futures-and-options list (no daily price limit; `design/data/feeds/fno_symbols.jsonl`, the 8 Nov 2026 snapshot) whose accepted ratio is 1.5 or less, on a day that traded 5x or more of its 20-session median value, keeps its raw return for the day (IEX 2025-07-24, INDUSINDBK 2025-03-11, POLICYBZR 2026-09-24: 15x to 17x; a bonus day trades about its usual value, MOTHERSON 2025-07-18 0.9x). Everything else is `panel_fixed`'s. Reported: corporate-action days found, resolved, left flat; CUPID 2026-03-09 (expected ratio 5); edge hunt A's baseline ten starts on both loaders. The test requires: with no day resolved the arrays equal `panel_fixed`'s exactly; a store cut at an earlier date gives the same ratios on the days it holds.

All of Parts 1 and 2 run on this loader.

## Part 1 and 2. Accounts: 7 entries x 3 exits

**Entries (signal on evening t, seasoned universe of edge hunt A):**
- LEADER: strength rank 95+, walked rank high to low, bought at the next open (edge hunt A's baseline).
- DIP: LEADER candidates whose close is 1.637 or more usual daily moves under the 20-session high (edge hunt A's far-third cut, fixed). Two fills: DIP_OPEN (next open) and DIP_LIMIT.
- GAP: the stock opened 5%+ above the previous close today and closed at or above its open; walked by strength rank. GAP_OPEN and GAP_LIMIT.
- LIMIT2: two limit-style closes (closed at the day's high, up 4.8%+) in the last five sessions including today; walked by strength rank. LIMIT2_OPEN and LIMIT2_LIMIT.

**Limit fill:** a resting buy at tonight's close for the next session only: filled if that session's low is at or under it, at the lower of the open and the limit. Orders are placed only for as many names as there are free new-buy slots that evening (2 at most, fewer if the account is near 8 open), in walking order; an unfilled order uses its slot for that evening.

**Stops:** LEADER and DIP: under the 3-session low (0.5 / 2.5 usual-move bounds, too wide skipped). GAP and LIMIT2: the signal day's low, same bounds.

**Exits (3):**
- SWING: edge hunt A's (half at 3x risk, the rest trailed under the 5-session low once a close is 2x risk up, 40-session limit).
- CORE10W: identical until half is sold at 3x risk. From then the remaining half has no time limit and no 5-session trail: it is sold at the open after a week's last close under the average of the last ten weekly closes; the original stop stays as a floor. Trades that never reach 3x risk follow SWING entirely.
- CORE_E20: the same, with the core sold at the open after two consecutive closes under the 20-session exponential average.

**Costs:** 0.20% a side (main, as edge hunt A); every account also at 0.125% and 0.25% a side.

**Reported per account:** ten starts (worst / median / best, worst drawdown), first-start trades, win rate, average win and loss, longest losing run, +5R and +10R trades, cost paid, average sessions held, open positions at the end and their share of the result; holding every seasoned stock from the same starts; CUPID removed (core exits); the unseen stretch (signals 2026-09-16 to the store's end on the full store, one account from Rs 1,50,000, open trades marked).

**Extra rows (LEADER entries only):** CORE10W with 12 open slots; WASHOUT sizing on SWING and CORE10W: risk 1.5% on evenings when the share of liquid stocks above their 50-session average has been 20 or less at some point in the last 20 sessions and is higher tonight than 5 sessions ago, otherwise 0.75%.

**Luck check:** for each of LEADER x CORE10W and the account with the best median, 200 random-order accounts (seeds 1..200) drawing from every seasoned stock with the same fill, stop, exit and cost, at the median start; position = share ending lower.

**Support rule: "worth a paper account, exploratory" only if ALL hold, against LEADER x SWING on the same loader and cost:**
- D1 median of ten starts above the baseline's;
- D2 worst start above zero;
- D3 worst drawdown no deeper than -35%;
- D4 (where the luck check is run) the median-start account ends above 95% of the random accounts;
- D5 median of ten starts above zero at 0.25% a side;
- D6 (core exits) median of ten starts above the baseline's with CUPID removed.

## Part 3. A first reason reader (`tools/research/reason_reader.py`)

What is in this copy: `design/data/feeds/announcements.jsonl` (category and subject line of each NSE announcement; dense only for about the last 90 days before 8 Nov 2026) and `design/data/feeds/deals.jsonl` (bulk and block deals from January 2026). The filings' text itself is not here, and fetching it from the cloud is not permitted. So this part is a baseline tagger, not a language-model reading:
- Six reasons tagged from category and subject words: orders won; capacity or new plant; new owner, stake or acquisition; money raised (preferential issue, warrants, QIP); bonus or split; guidance, press release or investor presentation. A seventh from the deals file: a block or bulk BUY by a fund, insurer, bank or foreign investor.
- Output: tonight's leaders with their fresh reasons (last 30 calendar days of the feed), counts, and CUPID's tagged rows as a check.
- One measured split, deals only (the one reason with history): LEADER first-time signals from January 2026 with and without a fund-type buy in the previous 20 sessions: doubled / up 50% / typical 60-session result. Descriptive.
- Not claimed: that reasons separate winners. That test needs the full announcements archive on the local machine; the script takes the archive path so the same code runs there.
