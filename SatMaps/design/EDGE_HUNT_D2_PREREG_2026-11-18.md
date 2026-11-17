# Edge hunt D2: a wider stop floor and a washout throttle (pre-registration, 18 Nov 2026)

Attribution-ID: attr-satmaps-cloud-edge-hunt-d2-20261118-123

Owner, 18 Nov 2026 (plan table): "Limit-style closes & 1.0x ADR floor: cut 10-day stop-outs below 25%"; "trade 0.5% pilot risk in flat tape and press full size when breadth rebounds from below 15% uptrend share". Written before any run. Code `tools/research/edge_hunt_d2.py` (md5 guard), output `design/data/edge_hunt_d2.json`, report `design/EDGE_HUNT_D2_2026-11-18.md`. Same window, loader (`panel_ca`), engine, costs (0.20% a side) and ten starts as edge hunt D. **EXPLORATORY on a used window.** Edge hunt D measured that fixing the loader alone moved single starts by up to 23 points: a gap under 15 points between medians is treated as noise.

## Accounts changed

Three accounts from edge hunt D, each re-run with one change at a time:
- LEADER x SWING (the baseline), LEADER x CORE_E20, DIP_OPEN x CORE_E20, GAP_OPEN x CORE_E20.

## Change S: stop floor

The stop is the same structure stop as in D (3-session low for LEADER and DIP, the signal day's low for GAP). The floor on the risk is raised from 0.5 usual daily moves to **the larger of 1.0 usual daily move and 3.5% of the entry**; the ceiling is the larger of 2.5 usual daily moves and that floor. Everything else unchanged (risk 1% of equity, so a wider stop means fewer shares).

Reported for both floors: ten starts (worst / median / best / worst drawdown); at the first start: trades, win rate, the share of trades that hit their stop within 10 sessions of entry, average loss in % of the buy value, 5x-risk trades.

## Change T: washout throttle

Risk per trade 0.5% of equity, except on "press" evenings, when it is 1.0%: the share of liquid stocks above their 50-session average was 15 or less at some point in the last 20 sessions and is higher tonight than 5 sessions ago. Reported: ten starts; the number of press evenings; the same accounts at a flat 0.5% (to separate the throttle from simply risking less).

## Reading rule (pre-set)

A change is **"worth carrying into a paper account"** only if, against the same account without it, either (a) the median of ten starts is higher by more than 15 points, or (b) the worst drawdown is shallower by 5 points or more while the median is not lower by more than 5 points. For change S the 10-session stop-out share is reported against the owner's target (under 25 of 100) whatever the result. Otherwise: "no clear effect here".
