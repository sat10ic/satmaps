# INVALID (pre-fix simulator) — Edge table — 16-year outcome study (G1)

> **INVALID (pre-fix simulator)**: The simulator run that generated this report used an invalid exit walk (evaluated before fill bar) and premature exit rules. Superseded by `REPORT_EDGE_TABLE_V2_2026-09-26.md`.

- configuration **#2** (append-only counter)
- keep rule: **validation 90% CI lower bound > 0 AND n_val >= 250**
- split: frozen by distinct session, last 20% validation (cut 2013-04-11)
- cells measured: **30**

## KEEP — none

**No cell clears the keep rule.** No family, at any entry style, has a validation confidence-interval lower bound above zero. Per the spec this is a valid and final result for this configuration: nothing is promoted, and every exit/entry default stays labelled `not validated`.

## REJECT — measured, no edge

| family | style | n val | mean val | ciLo |
|---|---|---:|---:|---:|
| AVWAP_PP | E1 | 348 | -0.797 | -0.872 |
| BASE_ON_BASE | E1 | 28522 | -0.368 | -0.374 |
| BASE_ON_BASE | E2 | 10916 | -0.369 | -0.379 |
| BASE_ON_BASE | E3 | 12084 | -0.244 | -0.253 |
| EP | E1 | 810 | -0.301 | -0.322 |
| EP | E3 | 396 | -0.190 | -0.216 |
| FLAT_BASE_CHEAT | E1 | 2439 | -0.223 | -0.244 |
| FLAT_BASE_CHEAT | E2 | 988 | -0.185 | -0.199 |
| FLAT_BASE_CHEAT | E3 | 1256 | -0.443 | -0.692 |
| HVC_RECLAIM | E1 | 8769 | -0.333 | -0.340 |
| HVC_RECLAIM | E2 | 3195 | -0.330 | -0.340 |
| HVC_RECLAIM | E3 | 3664 | -0.198 | -0.207 |
| MA_PULLBACK | E1 | 11949 | -0.608 | -0.632 |
| MA_PULLBACK | E2 | 5111 | -0.671 | -0.712 |
| MA_PULLBACK | E3 | 6396 | -0.955 | -1.444 |
| MA_RECLAIM | E1 | 4433 | -0.402 | -0.413 |
| MA_RECLAIM | E2 | 1582 | -0.396 | -0.412 |
| MA_RECLAIM | E3 | 1758 | -0.244 | -0.257 |
| SQUEEZE | E1 | 3364 | -0.450 | -0.466 |
| SQUEEZE | E2 | 1421 | -0.441 | -0.461 |
| SQUEEZE | E3 | 1622 | -0.320 | -0.347 |
| UNDERCUT_RALLY | E1 | 11695 | -0.628 | -0.646 |
| UNDERCUT_RALLY | E2 | 4821 | -0.630 | -0.651 |
| UNDERCUT_RALLY | E3 | 5954 | -0.525 | -0.552 |

## INSUFFICIENT — under 250 validation episodes (6 cells)

## What this does and does not license

- It does NOT license any alpha claim, any gate change, or any live entry/exit change.
- A REJECT is evidence about THIS configuration (these exit rules, this cost model, this horizon), not a permanent verdict on the pattern.
- Cells marked INSUFFICIENT are not rejections: they were not measured to the bar.
- The configuration counter means the honest denominator: this is how many configurations were tried to get here.
