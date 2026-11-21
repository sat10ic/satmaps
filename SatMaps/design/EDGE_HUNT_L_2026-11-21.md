# Edge hunt L: absorption days and distribution days (21 Nov 2026)

Registration: `design/EDGE_HUNT_L_PREREG_2026-11-21.md` (md5 e4a908548de170e8d6dfb75b91dd22e1), committed before the run (1a91680). Numbers: `design/data/edge_hunt_l.json`. Prices 2020-04-01 .. 2026-11-17 (1640 sessions). Design = entries to 31 Dec 2024, holdout = from 1 Jan 2025. Not recomputed by a second route; no positive finding rests on it.

**Nothing is shown. Heavy delivery with a close above the day's average traded price does not mark a better stock, and the mirror sign does not mark a worse one.**

| Test | Events | to 2024 / from 2025 | to 2024 | from 2025 | Reading |
|---|---|---|---|---|---|
| L1 | a new absorption day | 8,445 / 5,238 | -0.63% (-0.83 to -0.44) | -0.35% (-0.61 to -0.10) | **the opposite is shown on history** |
| L2 | a new absorption cluster (3 in 10 sessions) | 4,875 / 2,987 | -0.55% (-0.81 to -0.29) | -0.07% (-0.41 to +0.28) | **not shown here** |
| L3 | a new distribution day | 7,592 / 4,862 | -0.07% (-0.28 to +0.12) | +0.15% (-0.11 to +0.41) | **not shown here** |
| L4 | a new distribution cluster (3 in 10 sessions) | 5,985 / 3,561 | +0.11% (-0.14 to +0.34) | +0.23% (-0.09 to +0.57) | **not shown here** |
| L5 | absorption day in the 10 sessions before a named institutional buy (2026) | 97 | 67.0 against 50.9 in 100 | lift 1.32 (1.17 to 1.46) | **not shown here** |

L1 and L2 are 20 sessions against the average liquid stock from the next open, after 0.40% cost. L3 and L4 are the same before cost (a warning costs a holder nothing to hear).

## What it means

- **Absorption days**: after cost the stock lagged the average stock in both periods (-0.63% and -0.35%), which by the rule set beforehand reads "the opposite is shown on history". Before cost that is -0.23% and +0.05%: about nothing. The honest sentence is that the sign carries no lean and trading it costs the round trip.
- **Distribution days**: no lag afterwards (-0.07% and +0.15%; clusters +0.11% and +0.23%). As a danger sign for a held stock it is not shown.
- **These signs are everywhere.** On an average evening 8.05 in 100 liquid stocks print an absorption day and 10.97 a distribution day; 50.9 in 100 have had an absorption day in the last ten sessions. A sign that half the market carries cannot single anything out.
- **Before a named institutional buy** the sign was a little more common than usual (lift 1.32), short of the 1.5 set beforehand. The plain accumulation footprint did better on the same events (1.53, edge hunt J).

## What this changes in the tool

Nothing is added to the daily screens. The supplied document's microstructure pillar (its section 3) is recorded as tested and not shown here; its free-float version could not be run (no share counts on file) and is not expected to differ while a company's share count is unchanged. Result goes on the LAB card with edge hunts J and K.

## Limits

One window, 2021 to 2026, shared with edge hunts J and K. The day's average price covers the whole session and the close the last half hour, so the sign partly restates "closed strong". Signals of nearby evenings overlap.
