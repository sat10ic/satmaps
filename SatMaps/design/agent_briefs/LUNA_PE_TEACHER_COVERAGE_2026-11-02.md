# PE teacher rule coverage — 2026-11-02

Attribution-ID: attr-satmaps-luna-pe-teacher-coverage-20261102-001

## Scope

Executor: gpt-6-luna, host_verified, Codex desktop. Added one partial grading check for UM-061's single-inside-bar branch. No setup detector, dispatcher gate, veto, threshold, or UI behavior changed.

## Source and behavior

`design/research/teachers/umang_rules.json`, UM-061 (manual lines 1430–1441): “The final right side often uses an inside bar, double inside bar, mini coil or tight VCP. The trigger is the break of that compressed range.” The existing `features.compression` predicate defines an inside day as today's high below yesterday's high and today's low above yesterday's low. The grade check reuses that strict geometry and grades the next session's high crossing the inside-bar high.

The check applies only to UMANG grading. A detected inside bar without a high break fails this grade component; a break passes. No inside bar or unavailable bars returns `None`, which the grading layer records as missing rather than failure. This is explicitly partial: double-inside, mini-coil, and tight-VCP branches remain `NOT_YET`. UM-061 is not a hard veto.

The generated map reports UM-061 as `PARTIAL` before setup citations or full grade mappings. The denominator remains all 755 EOD rules; `PARTIAL` and `NOT_SCORED` are excluded from both percentage numerators. Existing summary keys remain unchanged; labels now say “Code-mapped (not full manual implementation)” and state the denominator semantics.

## Verification

- Red test first failed because `UMANG_INSIDE_BAR_BREAK` did not exist.
- `C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe -m pytest -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_um061_teacher_1102b web/tools/test_teachers.py web/tools/test_teachers_r2.py web/tools/test_teachers_r3.py web/tools/test_teachers_review_fixes.py` — **80 passed**.
- Fixtures cover pass, no-break failure, valid data without an inside bar (not applicable/missing), and missing inside-bar data. Map tests verify PARTIAL priority and that it does not enter either percentage numerator.
- Regenerated `design/research/teachers/RULE_IMPLEMENTATION_MAP.md`. It lists 755 EOD rules: 143 fully code-mapped (18.9%), 255 code-mapped plus routine (33.8%), 1 PARTIAL, 2 NOT_SCORED, and 497 NOT_YET. Independently recomputed the ratios from generated per-status counts.

## Limits

- This grades one UM-061 branch only; it does not detect or grade double-inside, mini-coil, or tight-VCP breaks.
- The check uses daily high crossing for the break. It does not identify intraday order execution or claim queue-level fillability.
- Remaining rules keep their existing `NOT_YET` reasons. No teacher coverage claim is made for rules outside this branch.
