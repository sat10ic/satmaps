# Codex (gpt-6.1-sol) engine review: triage, 2026-10-26

- **Source report:** `C:\Users\satta\AppData\Local\Temp\claude\C--Users-satta-Downloads-koreanguy\787b6bc8-27e8-43d2-a344-185b0031da1a\scratchpad\codex\review_report.md`. It lists 21 findings: 8 high, 13 medium.
- **What was checked:** the main thread spot-checked the code for #1, #2, #4–#9 and #13. Everything else is still **Unverified**.
- **Status:** NOTHING HAS BEEN FIXED YET.

## Verified against code

| # | File:line | Verdict | Fix priority |
|---|---|---|---|
| 9 | cluster_radar.py:502 (also rs_quality.py:131, not opened) | **CONFIRMED.** `dd10Adr` divides by `max(hi10)`, but ADR% is relative to today's close. That understates the drawdown (8% → 1.48 instead of 1.6 ADR) and can miss the 1.5-ADR EXIT_WATCH trigger. | P1, trivial |
| 6 | snipe_ledger.py:135 | **CONFIRMED.** The stop check uses only `l`, so a missing low with the close below the stop never stops out. A missing day-3 close skips the time stop. | P1 |
| 2 | regime.py:199 | **CONFIRMED.** `known = t >= FIRST_VALID_T` ignores whether idx, idx3 and thr are finite. A missing or truncated market session reads NORMAL (fails open). | P1 |
| 5 | snipes.py:409 | **CONFIRMED.** The 5-day stop takes the min over finite lows only. A NaN low gives a partial stop. Fix: route to unknown (`wu`). | P2 |
| 13 | snipe_ledger.py:229 | **CONFIRMED.** The brake compares the rounded `meanR`, so −0.0004 rounds to −0.000 and the brake stays off. Compare unrounded instead. | P2, trivial |
| 1 | regime.py:110 | **CONFIRMED but low impact.** The `medrng` ≥ 0.4% filter uses a whole-panel median, which is look-ahead in universe membership. It exists to drop bond-like funds; few stocks cross it. | P3 |
| 8 | snipe_ledger.py:211, edge_stats.py:104 | **PARTIAL.** `summarize(asof)` ignores asof when filtering. Live runs pass the current session, so live output has no leak. It only leaks when called with a past asof. edge_stats `--upto` counts exits after the cutoff; that is a research tool. | P3 |
| 7 | snipe_ledger.py:133 | **LOW.** SPLIT_LO 0.55 is a −45% bar, beyond the 20% circuit bands for non-F&O stocks. Voiding is almost always a real corporate action. Keep; optionally confirm against the announcements feed. | P3 |
| 4 | snipes.py:375 | **REJECTED as a bug.** The rank base `ok = hist & ~jump` is the definition used to reproduce the PROVEN research (N 2,017, +0.240R). Changing it would invalidate that evidence. Document it in the W3 spec instead. | none |

## Not yet verified (plausible on reading the report)

- **#3** snipes.py:218/391: a partial surveillance artifact (ASM present but no GSM) still allows ACT. Fail-closed is wanted. **P1 once confirmed.**
- **#12** snipes.py:446: ADR of 0 → ZeroDivisionError crashes the scan. P1, trivial.
- **#14** in_play.py:458: FAILED feeds still score. P2.
- **#15** in_play.py:239 + feeds/insider.py:56: pledge REVOKE events are dropped. P2, trivial.
- **#16** feeds/fo_oi.py:73: missing OI counts as 0, producing false +100% buildup. P2.
- **#17/#18** feeds/results_nse.py:74/84: a missing holiday calendar, or a missing filing time, defaults to "During". P2.
- **#19** notify.py:138: the story merge isn't transitive, so duplicate stories appear. Mirror any fix in `web/src/lib/stories.ts`. P2.
- **#21** cluster_radar.py:562/589: emergent cluster IDs reset each run, which breaks cooldowns. P2.
- **#10/#11** adr.py:115, snipes.py:300: in-band bonus issues (3:2) aren't rescaled, and an aged split rescue gets dropped. Needs the corporate-action feed. P3.
- **#20** feeds/earnings_restore.py:89: an unescape bug. Low priority, since earnings timing now comes from NSE. P3.

## Next step

Hand P1 and P2 to Codex (gpt-6.1-sol, via the desktop `codex.exe exec`; see memory feedback-codex-abs-paths). Each fix needs a regression test, and nothing may be tuned. Then the main thread re-verifies.
