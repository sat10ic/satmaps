# MARKET flow context — FLOW-P1, 2026-11-08

This full-width context panel precedes the existing MARKET weather and evidence.
All fields are session-dated; missing observations have a visible reason.

```text
+--------------------------------------------------------------------------+
| M-FLOW  Context, not a trigger                         session YYYY-MM-DD |
| M-FLOW-READ  One observed sentence; no forecast or instruction            |
+--------------------------------------------------------------------------+
| M-FLOW-OI   Foreign futures positioning     [sparkline + shaded low band] |
|             Long share / five-session change / source session            |
+--------------------------------------------------------------------------+
| M-FLOW-CASH Foreign vs domestic net, last 20 sessions [₹ cr][% turnover]  |
|             FII  <signed bar>  value    DII <signed bar> value   z hover   |
+--------------------------------------------------------------------------+
| M-FLOW-SPREAD Large caps led/lagged small caps by X points over 20 days    |
+--------------------------------------------------------------------------+
| M-FLOW-BLOCK MF/insurance block net by turnover tier: <10 / 10–50 / ≥50 cr |
| M-FLOW-MF    NOT-COVERED: AMFI category-split cash feed not built          |
+--------------------------------------------------------------------------+
```

Element manifest: `M-FLOW` governance/session header; `M-FLOW-READ` observed-only
holistic read; `M-FLOW-OI` FII index-futures long-share sparkline, expanding p10
band and five-session covering turn; `M-FLOW-CASH` accessible two-button units
toggle and signed FII/DII bars; `M-FLOW-SPREAD` plain-language cap spread;
`M-FLOW-BLOCK` signed MF/insurance block net by house turnover tiers;
`M-FLOW-MF` category cash coverage reason. Jargon explanation lives in titles.

Kill list: default MF cash numbers; market-cap labels on turnover tiers;
flow-derived ACT, gates or sizing; forecast copy; blue decorative ink;
percentile-only answers; stale observations presented as current;
research forward returns in the public payload.
