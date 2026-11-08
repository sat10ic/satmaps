# Freshness and IPO graph reprioritization

Attribution-ID: attr-satmaps-freshness-ipo-priority-20261002-001

## Before

The owner’s 2026-10-02 correction in consolidated spec §15 called for freshness
lineage first, then reuse of the existing refresh path, then IPO-only descriptive
work, and finally IPO research after corrected-engine evidence. The graph picker
selected eligible nodes by numeric ID, so the already-running S-16 visual Lab work
preceded freshness. The graph had 39 nodes and the contract still named 39.

## Change

- Added S-35 for source-by-source freshness, reuse of S-25/S-26, and deterministic
  selection through the existing launcher; acceptance distinguishes source/event
  dates and does not claim all panels are stale.
- Added S-36 for descriptive IPO Lab work and S-37 for predeclared IPO research.
  S-37 depends on S-36, S-25/S-26, and existing engine nodes S-18–S-21.
- Assigned explicit priority values: S-35=10, S-25=20, S-26=30, S-36=40,
  S-37=50; deferred visual S-16/S-17 to 2000 without changing their status or
  dependencies.
- Updated the picker to order eligible nodes by valid nonnegative integer priority,
  then numeric ID. Missing/invalid priority retains the legacy order at priority
  1000; dependencies and BLOCKED handling remain authoritative.
- Updated the graph contract, expected node count (42), and generated board.

## After / verification

`python tools/test_spec_loop_stall.py -v` passed 7/7, including priority ordering,
legacy fallback, unmet-dependency handling, external BLOCKED skip behavior, and a
read-only assertion that historical DONE evidence and graph round/metadata remain
unchanged. `python design/spec_loop.py --sync` generated a 42-node board.
Independent `eligible_nodes()` inspection of the live graph begins with S-35,
S-25, S-18, S-24, S-30, S-16; S-26/S-36/S-37 correctly remain waiting for their
dependencies. JSON parsing passes. The initial `python -m unittest
tools.test_spec_loop_stall -v` command failed because `tools` is not an importable
package in that invocation; direct script execution is the passing test command.

## Limits

No live `--pick` or `--record` was run, so historical RUNNING/DONE statuses and the
round counter were not changed. No freshness pipeline, launcher, product, artifact,
or browser work was performed in this slice. The source review/graph patch is ready
for independent review; S-35 is not complete and no data freshness or IPO result is
claimed. Root review remains pending.
