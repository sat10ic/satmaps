# SatMaps S-26 Nightly Dry-Run, Real Run & Schedule Acceptance Receipt

Attribution-ID: attr-satmaps-s26-nightly-schedule-20261002-001

## Scope & Objective
Close node `S-26` ("G6 — nightly dry-run + real run + schedule decision") in `design/build_graph_spec_v1.json` per `design/SPEC_LOOP_CONTRACT_2026-09-29.md`.

## Deliverables & Changes
1. **Pipeline Hardening (`run_nightly.ps1`, `tools/score_calls.py`, `tools/check_track_freshness.py`)**:
   - `run_nightly.ps1`: Scoped `$ErrorActionPreference = 'Continue'` inside `Invoke-PyTool` to prevent PowerShell `NativeCommandError` / `RemoteException` on warning stderr streams while faithfully preserving exit codes and log captures.
   - `run_nightly.ps1`: Hardened Step 5 session derivation to read `$session` from Step 4 build output and `$prevSession` from `Get-BhavSessions`.
   - `tools/score_calls.py`: Reconfigured `sys.stdout` and `sys.stderr` to UTF-8 on Windows to eliminate cp1252 unicode crashes.
   - `tools/check_track_freshness.py`: Adjusted `real_next_day` to strictly exceed both `session_end` and `generated_at` (22/22 checks pass).
2. **Supervised Overnight-Equivalent Run (`logs/nightly_20261002.log`)**:
   - Step 1 (bhavcopy): EXIT 0 (`sec_bhavdata_full_02102026.csv` present).
   - Step 2 (surveillance fetch): EXIT 0 (ASM=194, ESM=234, GSM=77 as of 2026-10-02).
   - Step 3 (IPO identity): Manual notice logged.
   - Step 4 (production build): EXIT 0 (`market_map_2026-10-01.html`, 31,178 KB, `history/snapshots/2026-10-01.parquet`).
   - Step 5 (score calls): EXIT 0 (evaluated 472 liquid plans).
   - Step 6a (track record refresh): EXIT 0 (`design/data/track_record.json`, 137 days, 1659 published entries, session_end 2026-10-01).
   - Step 6b (track record pack): EXIT 0 (`design/data/track_record_gz.json`, 137 days, gz_bytes=2,988,773).
   - Step 7 (rebuild): EXIT 0 (`market_map_2026-10-01.html`, 31,186 KB, embedding fresh track record).
   - Step 8 (post-checks): EXIT 0 (0 stale warnings remaining; DATA.session confirmed 2026-10-01).
3. **Owner Decision & Scheduled Task Activation**:
   - Logged `DEC-063` in `design/AUTONOMOUS_DECISIONS_2026-09-29.md` adjudicating owner-gate S-02 D11 / DEC-012.
   - Registered Windows Scheduled Task `SatMaps_Nightly` in Ready state (`tools/register_task.ps1`).
   - Exported exact task configuration to `design/data/scheduled_task_satmaps_nightly.json`.

## Verification Evidence
- `powershell -NoProfile -ExecutionPolicy Bypass -File .\run_nightly.ps1`: Complete run exited 0 (`logs/nightly_20261002.log`).
- `python tools/check_track_freshness.py`: 22/22 checks passed.
- `powershell -Command "Get-ScheduledTask -TaskName 'SatMaps_Nightly'"`: State = Ready.
- `market_map_2026-10-01.html`: Standalone artifact compiled and verified with fresh embedded track record.

## Limitations & Open Gaps
- Step 3 (IPO identity) remains manual until an automated fetch/ingest tool is created for `design/data/ipo_in_year_<date>.csv`.
- Single-writer safety: Scheduled task runs at 18:45 IST post-market; task is reversible via `Unregister-ScheduledTask -TaskName 'SatMaps_Nightly' -Confirm:$false`.
