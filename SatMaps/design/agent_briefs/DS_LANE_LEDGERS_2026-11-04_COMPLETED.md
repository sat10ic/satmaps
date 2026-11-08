# DS lane ledgers — completion

Attribution-ID: attr-satmaps-ds-lane-ledgers-20261104-001

## Delivered

- New `web/tools/lane_ledger.py`:
  - one entry per row of every frozen pre-session decision file written before that session's 09:15 IST cut-off;
  - replay, late and unstamped files excluded and counted;
  - entries appended to `design/data/lane_ledgers/<LANE>.jsonl` (teacher lane `:` is `_` in the file name);
  - outcomes resolved with `snipe_ledger.resolve_trade` (same E1/E2/E3/E4 fill, exit rule and tier costs), plus fill price, exit, gross/net R,
    MAE/MFE and days held;
  - resolved entries are append-only (`type="resolution"`); `append_correction` appends a correction row and never rewrites the original;
  - up to 5 seeded-random, non-flagged, same-liquidity-tier, same-ADR-band controls per entry resolved with the same mechanics;
  - `web/public/data/lane_ledgers.json` summary with n frozen / filled / resolved / open / unresolvable, net R mean + date-bootstrap CI, paired
    lift vs controls + CI, first/last session, sizing mix and router-state counts.
- `web/tools/lanes.py`: teacher `TEACHER:*` rows are now carried into the frozen pre-session file as attention-only forward paper (E1 trigger,
  X5 trail). Setup rows also carry `row_id`, `kind`, `setup`, `exit_policy` and `router_state` for the ledger. Decision, sizing and selection
  modules were not changed.
- `web/tools/refresh_all.py`: new non-fatal `lane_ledger_step(E)` after `lanes_step` and before `lab_provenance_step` / `companion_step`; a failure
  is a named `FAILED` step and the previous files are kept.
- `web/tools/stamps.py`: `lane_ledgers.json` registered in `OUTPUTS` (non-fatal, `prices` source).
- `tools/build_lab_provenance.py` + `web/src/views/lab/LabScreen.tsx`: LAB lane rows now read the new summary; `EARNINGS_REACTION` reads the `EP`
  ledger and `LEADER_PULLBACK` reads `F17_LEADER_N10`; all `TEACHER:*` lanes from `decisions.json` are listed. Field read only, no layout change.
- Backfill run for `asof 2026-11-04`.

## Qualifying forward history

Only `design/data/decisions/decisions_2026-11-02.json` qualifies (written `2026-11-01T12:02:01+05:30`, before the `2026-11-02` 09:15 IST
cut-off; `replay=false`). No file was excluded.

| Lane | Qualifying sessions | Entries | Resolved | Open | Unresolvable (no entry/stop) |
|---|---:|---:|---:|---:|---:|
| EP | 1 | 43 | 21 | 22 | 21 |
| F17_LEADER_N10 | 1 | 5 | 0 | 5 | 0 |
| WASHOUT | 1 | 9 | 3 | 6 | 3 |

No filled trades yet: all X5 entries need 10 bars and only 2026-11-02..2026-11-04 are in the price store. Teacher lanes have 0 qualifying
entries because the only frozen file predates teacher capture; they are listed with `n_frozen=0` and `note="no lane ledger yet"`.

## Verification

- `python -m pytest web/tools/test_lane_ledger.py web/tools/test_lanes.py web/tools/test_lab_provenance.py web/tools/test_refresh_w2.py web/tools/test_core_audit_fixes.py web/tools/test_decisions.py -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_lanes -q` → 165 passed.
- `npx tsc --noEmit` (from `web/`) → no output (pass).
- `npx vitest run` (from `web/`) → 34 files, 427 tests passed.
- `test_zz_real_data_untouched.py` alone fails because a concurrent nightly process was writing `web/public/data/leaders_series` and left a
  `.rollback-*.tmp` file; this is environmental, not a test of this change. The same nightly rolled `web/public/data` back at 19:08:43 and deleted
  the first `lane_ledgers.json`; it was regenerated after the rollback.

## Limitations

- No independent second-reader review. The R numbers reuse `snipe_ledger.resolve_trade`; parity is covered by three fixtures (E2+X5, E1 not
  filled, E3+time3).
- Control flags use the current surveillance file (ASM/ESM/GSM), not a point-in-time flag history.
- The ADR band is computed on bars through the session before entry; the entry session's own move is never used.
- The 24 unresolvable rows are real frozen decisions with no entry/stop in the source. They are recorded and marked `UNRESOLVABLE`, not dropped.
- `tools/build_lab_provenance.py` is outside the brief's literal edit list; it was changed because the required LAB test can only pass by adding
  teacher lanes at the LAB data source.
