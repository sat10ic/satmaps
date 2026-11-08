# DeepSeek brief B1b: the stale-snapshot guard must ignore run-status files (SatMaps)

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`.

## Problem
`web/tools/refresh_all.py` `snapshot()` (B1, ~line 450) archives a leftover `web/.data_snapshot` only when every file is byte-identical to `web/public/data`. A failed run writes `freshness.json` (its FAILED status) AFTER the rollback, so a completed-but-unremoved rollback always differs in `freshness.json` and the guard refuses forever. Seen 2026-11-04 16:30: "previous snapshot differs from public/data in 1 file(s): freshness.json".

## Fix
- In `_snapshot_differences` (or `snapshot()`), ignore the run-status files that a failed run legitimately writes after rollback: `freshness.json` and any other file that `stamps.write_build_state` / the failure path writes (read `refresh_all.py` and `web/tools/stamps.py` to find the exact set; list them in a module constant with a comment). Everything else must still be byte-identical.
- Log which status files were ignored when archiving.
- Test in `web/tools/test_refresh_locks.py`: snapshot identical except `freshness.json` → archived and the run proceeds; snapshot differing in a data file (e.g. `setups.json`) → still refused.

## Second fix: stop the dev server locking the snapshot
`mv web/.data_snapshot web/.data_snapshot_archive/...` failed with "Permission denied" while the Vite dev server (port 5198, started from `web/`) was running — Vite watches the whole `web/` tree including dot-folders. In `web/vite.config.ts` (or `.js`; read it), add `server.watch.ignored` entries for `**/.data_snapshot/**` and `**/.data_snapshot_archive/**` (merge with any existing ignored list; keep everything else unchanged). Also make the guard's archive step robust: if `os.rename`/`shutil.move` of the snapshot raises `PermissionError`/`OSError`, fall back to `shutil.copytree` into the archive, verify every file copied, then `shutil.rmtree(SNAP)`; if removal still fails, log the locked paths and refuse with a message that names the likely holder (a dev server or other process with `web/` open) — never leave a half-moved snapshot.

## Rules
Edit only `web/tools/refresh_all.py` (snapshot guard only), `web/vite.config.*` (watch.ignored only) and `web/tools/test_refresh_locks.py`. Also run `npx tsc --noEmit` from `web/` if the vite config is TypeScript. Do not touch `web/.data_snapshot*` or `web/public/data`. No git commands, never read `.env`, never stop processes on ports 8181/4173/5197/5198. Do not run the nightly (one is running now).
Run `python -m pytest -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_b1b web/tools/test_refresh_locks.py web/tools/test_refresh_w2.py`. Append ONE `design/MODEL_WORK_LOG.jsonl` line (`attr-satmaps-ds-b1b-snapshot-status-20261104-001`, model deepseek-v4.1-flash, host opencode run). Final message: changed lines + test tail.
