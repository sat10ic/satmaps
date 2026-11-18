# Edge hunt G: tightening price ranges with drying volume ("VCP") (pre-registration, 18 Nov 2026)

Attribution-ID: attr-satmaps-cloud-edge-hunt-g-20261118-129

Owner, 18 Nov 2026, after the Kanohar reel: "And if the tool spotted the VCP with volumes tightening". Earlier results on this family, stated so they are not hidden: on the 2025-26 window a tight coil had no support and compression lowered the odds of an explosive day; those tests used a 3-session coil, not the multi-week contraction below, and never the long history. **Written before this rule has been run on any data.** Code `tools/research/edge_hunt_g.py` (md5 guard), output `design/data/edge_hunt_g.json`, report `design/EDGE_HUNT_G_2026-11-18.md`. Store, loader, windows and per-signal measures as edge hunt E (`design/EDGE_HUNT_E_PREREG_2026-11-18.md`).

## The setup, evening t

Three back-to-back blocks of 10 sessions ending tonight. Width of a block = highest high / lowest low - 1.
- **Tightening price:** width(oldest) > width(middle) > width(latest), and the latest is at most 0.6 of the oldest.
- **Drying volume:** mean volume of the last 10 sessions is at most 0.7 of the mean volume of the 50 sessions before them (for a new listing: of every session from the 6th after listing to 11 sessions ago, at least 10 of them).
- **Still in an uptrend, seasoned stock** (liquid age 20+, 20-session median turnover Rs 5 crore+): close above its 50-session average; 63-session strength rank 70 or more; close within 25% of the 120-session high.
- **New listing** (as defined in edge hunt E, age 30 to 120 sessions): close above the listing-day close and within 25% of the highest high since listing.

## Signals (a stock's first of each kind in 20 sessions; bought at the next open)

- **G1 SETUP, seasoned:** the setup is true tonight.
- **G2 BREAKOUT, seasoned:** the setup was true last night, and today's close is above the highest high of the previous 10 sessions on volume at least 1.5 times its 50-session mean.
- **G3 SETUP, new listing** and **G4 BREAKOUT, new listing:** the same two for new listings.

## Measures and reading rule

Per signal exactly as edge hunt E: result after 60 sessions with the exit price 2.5 usual daily moves under the entry (also 1.0 and none), 0.40% round trip; share touched within 10 sessions; share trading 50%+ and 100%+ higher within 60 sessions; by year. Compared with: a seasoned leader's first signal (rank 95+) and any new listing, from edge hunt E's own rows.

A signal **"holds"** only if ALL, on the unseen windows pooled: (1) mean result above zero with its 90% range above zero (evenings in blocks of 10, 2,000 draws, seed 7); (2) above zero in at least two thirds of the calendar years with 20+ signals; (3) its mean is above its comparison's (the leader's first signal for G1 and G2; any new listing for G3 and G4) by more than the comparison's own 90% half-range. Fewer than 100 signals: "too few to read".

Also reported, whatever the result: whether KANOHAR shows the setup on the latest evening, with its three widths and its volume ratio.
