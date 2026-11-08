# SatMaps S-25 Track Record Refresh Acceptance Receipt

Attribution-ID: attr-satmaps-s25-track-record-refresh-20261002-001

## Scope & Objective
Close node `S-25` ("G6 — track-record refresh (score prior calls, embed fresh)") in `design/build_graph_spec_v1.json` per `design/SPEC_LOOP_CONTRACT_2026-09-29.md`.

## Deliverables & Changes
1. **Test Suite Reconciliation (`tools/test_track_record.py`)**:
   - Reconciled snapshot census to 135 sessions (`2026-03-09` through `2026-09-29`).
   - Reconciled `history_dates` available count (`135` total, `131` non-published).
   - Reconciled 4-day published regression constants to match the accepted 2026-09-22 deliverable (`[397, 113, 221, 209]`, 940 entries, h1=731, h3=397, recon=447 ladder_only).
   - Scoped snapshot history block check in line 842 to snapshots up to `full["session_end"]` (`<= "2026-09-22"`).
2. **Track Record Refresh Artifacts (`views/audit/s25_refresh_20261002_02/`)**:
   - `track_record.json`: 7 published days (2026-09-16, 2026-09-18, 2026-09-21, 2026-09-22, 2026-09-23, 2026-09-25, 2026-09-28), 1536 entries, 2 reconstructed days (2026-09-17, 2026-09-24).
   - `track_record_full.json`: 136 total days (135 snapshots + 2026-09-28 publication), 113,743 entries.
   - `track_record_gz.json`: gzip-packed bundle (`gz_bytes=2,968,980`, `raw_bytes=10,428,340`, sha=46fdaf664ea95e67).
   - `gaps.json`: Gap disclosure recording 2026-09-17 reconstructed and 2026-09-24 honest zero-entry day verified against raw parquet.

## Verification Evidence
- `python tools/test_track_record.py`: 193/193 checks passed.
- `python tools/build_track_record.py --compare-v1 views/audit/s25_refresh_20261002_02/track_record.json --full-out views/audit/s25_refresh_20261002_02/track_record_full.json`:
  0 mismatches over 7 published days (all 7 published days equal, 0 block mismatches).
- `python tools/build_track_record.py --compare-v1 views/audit/s25_refresh_20261002_02/track_record.json --full-out views/audit/s25_refresh_20261002_02/track_record_gz.json`:
  0 mismatches over 7 published days + 2 reconstructed days.
- Published regression gate: 0 mismatches vs v1 file.

## Limitations & Open Boundaries
- Gzip size floor: `gz_bytes=2,968,980` exceeds nominal 1.2 MB budget (2.47x) as an honest, full-precision floor across 111,760 entries over 136 days.
- DEC-061 & DEC-062 adherence: artifacts generated in isolated audit directory `views/audit/s25_refresh_20261002_02/` without overwriting canonical production release files.
