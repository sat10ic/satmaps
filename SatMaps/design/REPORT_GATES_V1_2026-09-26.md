# config/gates.json v1 - completion report

Attribution-ID: attr-satmaps-gates-v1-20260926-001

## What was built
- `tools/build_edge_table_v2.py` now also writes `design/data/EDGE_TABLE_V2_CELLS.json`
  (160,983 bytes) from the SAME cells it renders - so no consumer parses prose.
- `tools/build_gates_json.py` builds `config/gates.json` v1 from those cells.
- `tools/check_gates_integrity.py` - the single checker for the spec's pre-commit hook
  AND nightly hash check.
- `tools/test_gates_integrity.py` - 10 attack cases, all confirmed to bite.

## Computed result (not parsed from any report)
630 cells evaluated, **64 admitted**, 566 not (468 REJECT, 98 INSUFFICIENT).
64+468+98 = 630. 15 family x regime policies, ordered by **ciLo_val** (G1 admits on the
CI lower bound, so the ordering uses the same statistic). Example policy:
BASE_ON_BASE|BEAR -> E2/P6, n=418, mean=+56.06, CI [+0.357, +145.55].

## Fail-closed, proven
- `--dry-run` with no sidecar exits 2 and refuses to write, rather than emitting an
  empty allow-list that reads as "all clear".
- `payload_sha256` is stamped INSIDE the payload; `provenance.cells_sha256` pins the
  exact cell set, so a recomputed edge table makes a stale gates file detectable.
- Shape checks are NOT hash-covered: a fail-open file or `auto_upgrade=true` is rejected
  even when correctly re-stamped (attack cases C and D).
- **Gates NOT RUN, stated as such:** `stop_sweet_spots`, `character`, `stock_dna` are
  ABSENT (not yet computed) and listed in `unavailable_gates` with the per-gate
  consequence. They are the next engine work.

## Correction carried in this wave
DEC-018 was RETRACTED: the handoff's 64/468/98 was correct. My "134 KEEP" was a
whole-file grep that double-counted the 9 subset/bucket tables, which re-count the same
cells under a different filter. The sidecar now makes the tally computed, so this class
of error cannot recur.

## Not done / open
- The three absent studies (stop sweet spots, character, Stock DNA) block gates G3 and G5.
- `tools/check_gates_integrity.py` is written but not yet WIRED into a pre-commit hook or
  the nightly cron - the spec asks for both and only the checker exists.
