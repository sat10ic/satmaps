# DeepSeek brief B1: nightly refresh must survive Windows file locks (SatMaps)

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`. Node `C:/Program Files/nodejs/node.exe`.
Audit source: `design/research/AUDIT_LEDGER_CODEX_2026-11-04.md` finding B1. Log of the failure: `design/agent_briefs/BHAVCOPY_APP_REFRESH_2026-11-04.log` (lines ~110-150).

## What broke
1. `web/tools/export_today_slice.cjs:154` writes `web/public/data/today_slice.json` with a direct `fs.writeFileSync`. A reader (the dev server on port 5198 or an open browser tab) held the file; Windows refused: `Error: UNKNOWN: unknown error, open ... errno -4094`. The whole `today base` step failed.
2. Rollback `web/tools/refresh_all.py` `restore()` (~line 451) does `shutil.copytree(SNAP, DATA, dirs_exist_ok=True)`; one file (`advisor_analysis.json`) hit `WinError 1224` (user-mapped section), copytree raised, and `web/.data_snapshot` was left behind.
3. The next run (scheduled 10:00) refused: "snapshot failed: previous snapshot exists; preserve or archive it before retry". The app has been frozen at 2026-10-30 since.

## Build
A. **Node atomic writer.** New `web/tools/atomic_write.cjs` exporting `writeJsonAtomic(path, obj | string)`: write to `<path>.tmp-<pid>-<rand>` in the same directory, then `fs.renameSync` over the target, retrying on `EPERM`, `EBUSY`, `EACCES`, `UNKNOWN`/errno -4094 up to 12 times with backoff (100 ms doubling, cap 2 s; use a synchronous sleep via `Atomics.wait` on a SharedArrayBuffer). On final failure throw an error naming the file and the last errno; remove the tmp file. Use it at `export_today_slice.cjs:154` and at **every** `writeFileSync` into `public/data` in `web/tools/*.cjs` (grep them; list each changed call site in your report).
B. **Python restore with retry.** In `refresh_all.py` `restore()`: copy file by file (walk the snapshot), each via a temp file + `atomic_io.replace_with_retry` (already in `web/tools/atomic_io.py` — read it, reuse it). Collect failures. Only remove the snapshot when **all** files restored. If any failed: keep the snapshot, log every failed file, and record `rollback_incomplete: [files]` in the build state / freshness so the UI honesty line can say so.
C. **Stale-snapshot guard.** Where the run refuses because a previous snapshot exists: if every file in the stale snapshot is byte-identical to `public/data` (a completed-but-unremoved rollback), move the snapshot to `web/.data_snapshot_archive/<timestamp>/` and continue; otherwise keep refusing (current behaviour) and print which files differ. Never delete a snapshot that differs from live data.
D. **Stale test** `web/tools/test_structure.py::test_structure_step_follows_the_w2_wire_steps_and_precedes_the_decision_record_and_is_non_fatal`: the nightly order is now deliberately structure → market_state → kalman → w2_wire (`refresh_all.py` ~line 705 comment: structure needs rs_quality, not presence). Update the assertion to the real contract: structure before w2_wire, before decisions_step and before build_setups; non-fatal.

## Tests (write them)
- Node: a test script (vitest is in `web/`; or a `node --test` file under `web/tools/`) where `fs.renameSync` fails 3× with EPERM then succeeds → file written, no tmp left; fails always → throws, no tmp left.
- Python: monkeypatch `atomic_io.replace_with_retry` / os.replace to fail for one file → restore reports it in `rollback_incomplete`, snapshot kept; all succeed → snapshot removed. Stale-identical snapshot → archived and run proceeds; differing snapshot → refusal names the files.
- Run: `python -m pytest -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_b1 web/tools/test_refresh_w2.py web/tools/test_structure.py <your new test>` and the Node test. Paste tails.

## Rules
- Edit only: `web/tools/atomic_write.cjs` (new), `web/tools/*.cjs` write call sites, `web/tools/refresh_all.py` (restore + snapshot guard only), `web/tools/test_structure.py` (that one test), new test files.
- Do NOT run the nightly, do NOT touch `web/.data_snapshot` or `web/public/data` yourself (the orchestrator does that after review). No git commands. Never read `.env`. Never stop processes on ports 8181/4173/5197/5198.
- When done, append ONE line to `design/MODEL_WORK_LOG.jsonl`: `{"id":"attr-satmaps-ds-b1-refresh-locks-20261104-001","completed_at":"<ISO+05:30>","model":"deepseek-v4.1-flash","host_tool":"opencode run (opencode-go)","scope":"<files>","tests":"<counts>","not_done":"<or empty>"}`.
- Final message: changed files with line numbers, test results, anything not done.
