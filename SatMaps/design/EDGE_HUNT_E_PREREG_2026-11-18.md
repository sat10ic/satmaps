# Edge hunt E: new listings (pre-registration, 18 Nov 2026)

Attribution-ID: attr-satmaps-cloud-edge-hunt-e-20261118-127

Owner, 18 Nov 2026, on Kanohar Electricals (listed 16 Sep 2026, invisible to every engine because each needs 63 sessions of prices): "That's a big miss then, if it is an IPO setup". **Written before any price before 11 Dec 2024 has been analysed** and before any new-listing rule has been run on any data here. Code `tools/research/edge_hunt_e.py` (md5 guard), output `design/data/edge_hunt_e.json`, report `design/EDGE_HUNT_E_2026-11-18.md`. Same joined store, loader (`panel_ca`) and windows as `design/EDGE_HUNT_LONG_PREREG_2026-11-18.md`; window 0 (ending 2026-11-13) is reported separately as recent, not unseen for the leader rules but never used for a listing rule.

## What counts as a new listing

A symbol whose first print in the window's store slice is at least 30 sessions after the slice begins, in series EQ or BE, and whose first-session turnover is at least 3 times its median turnover over sessions 2 to 20 (a listing day trades far more than the days after; this drops most renamed symbols, which is stated as imperfect). Age = sessions since the first print. A signal needs: age 10 to 120; raw close Rs 20 or more; median turnover of the last 10 sessions Rs 5 crore or more; not a locked bar today. Usual daily move = mean daily range over the last 10 sessions.

## Signals (first one per stock per 20 sessions; buy at the next open)

- **E0 ANY**: every new listing that meets the conditions (the base rate for new listings).
- **E1 BASE BREAKOUT**: today's close is the highest close since listing, and the previous highest close was set at least 10 sessions ago (the stock rested, then went to a new high).
- **E2 PULLBACK TURN**: the close is above the listing-day close; the stock has been at least 15% under its highest close since listing at some point in the last 10 sessions; today's close is above yesterday's high.
- **E3 TIGHT RANGE BREAK** (the shape of the reel's plan): the highest high and lowest low of the previous 10 sessions are within 3 usual daily moves of each other, and today's close is above that 10-session high.

## Measures

Per signal, exit price 2.5 usual daily moves under the entry (the distance the 18 Nov barrier curve pointed to), also 1.0 and no exit price: the result after 60 sessions (exit at the exit price if touched), 0.40% round trip taken off; share touched within 10 sessions; share that traded 50%+ and 100%+ above the entry within 60 sessions; all beside the same measures for a seasoned leader's first signal (strength rank 95+) in the same windows.

As an account, per window: Rs 1,50,000, risk 1%, 25% cap, 2 new a day, 8 open, 0.20% a side, exit price 2.5 moves, swing exit and core exit (two closes under the 20-session average), from the window's first signal evening.

## Reading rule (pre-set), on unseen windows pooled

A signal **"holds"** only if ALL: (1) its mean 60-session result with the 2.5-move exit price is above zero with a 90% range above zero (signal evenings resampled in blocks of 10, 2,000 draws, seed 7); (2) it is above zero in at least two thirds of the calendar years that have 20 or more signals; (3) its mean is above E0's by more than E0's own 90% half-range. Otherwise the failing condition is named. Fewer than 100 signals in all: "too few to read".

Whatever the result, the tool gets a new-listings read on screen (what a new listing has done, in plain words); a paper account is proposed only for a signal that holds.
