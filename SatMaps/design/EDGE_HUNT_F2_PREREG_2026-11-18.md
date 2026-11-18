# Edge hunt F2: is the momentum result one lucky setting? (pre-registration, 18 Nov 2026)

Attribution-ID: attr-satmaps-cloud-edge-hunt-f2-20261118-130

Edge hunt F's primary (top 15 by the return from 252 to 21 sessions ago, monthly, buffer, no stops) passed its five conditions. This is a **robustness sweep, not a search**: the primary stays the primary whatever comes out, and no setting from here replaces it. Written before any of these variants has been run. Code `tools/research/edge_hunt_f2.py` (md5 guard), output `design/data/edge_hunt_f2.json`, report `design/EDGE_HUNT_F2_2026-11-18.md`. Same stitched store, lock rule on (no trade on a locked bar), Rs 1,50,000, 0.20% a side.

## One change at a time from the primary

- Holdings: 10, 20, 30 (sold outside twice that rank).
- Ranking window: 126 and 189 sessions (each skipping the last 21); 252 without the skip.
- Rebalance day: the 10th session of each month instead of the last.
- Liquidity line: Rs 20 crore and Rs 50 crore median turnover instead of Rs 5 crore.
- Price floor: raw close Rs 100 instead of Rs 20.
- No buffer: sold as soon as it leaves the top 15.
- Rebalance every second month; every third month.

## Split history

The primary alone on 2011-02 to 2018-12 and on 2019-01 to 2026-11 (each from Rs 1,50,000), against every liquid stock over the same halves.

## Reading (pre-set)

Reported for every row: yearly return, worst fall, worst calendar year, years ahead of every liquid stock (of 15), trades a year. **"Not one lucky setting"** only if at least 10 of the 13 one-change rows have a yearly return 5 points or more above every liquid stock, AND the primary is 5 points or more above it in both halves. Otherwise the report says "fragile" and names the rows that failed.
