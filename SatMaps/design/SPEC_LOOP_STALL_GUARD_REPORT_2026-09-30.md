# Spec-loop stall guard repair

Attribution-ID: attr-satmaps-spec-loop-stall-guard-20260930-001

## Finding

The picker detected a repeated `--pick` with unchanged attempts, incremented the node's `stalls`, and on the second repeat changed its status to `BLOCKED`. It then re-entered the selection loop, where the newly blocked node was skipped; with no other eligible node the command returned `LOOP_EXHAUSTED`. This treated a process interruption as an external-data wait and could manufacture false exhaustion, contrary to `design/SPEC_LOOP_CONTRACT_2026-09-29.md`.

## Change

`design/spec_loop.py` now keeps repeated process stalls as recoverable code-3 `STALL` results. It records the stall counter, leaves the node status, note, attempts, round, and heartbeat unchanged, and tells the executor to resume the node; `BLOCKED` is reserved for genuine external-data waits. Existing blocked-node exclusion remains intact. Graph file I/O now closes handles deterministically.

## Verification

`python tools/test_spec_loop_stall.py` with Python 3.14 and `-W error::ResourceWarning`: 4 tests passed. Coverage: repeated stall remains `RUNNING` (including 3 consecutive repeats); stall does not advance attempts/round or rewrite notes; a true external `BLOCKED` node is skipped while the next eligible node is picked; recording completed progress clears stalls and permits the next pick.

Root independently ran the initial 2-test regression and reviewed the minimal picker diff, accepting the fix for this scope. The expanded 4-test suite passed afterward.

## Limits

No canonical graph `--pick`, `--record`, integrity transition, or live node status was changed. The test uses a temporary graph file. Full graph reconciliation and visual artifacts remain separate work.
