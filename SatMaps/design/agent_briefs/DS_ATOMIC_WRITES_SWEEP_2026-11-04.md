# DeepSeek brief: every Python producer writes public/data atomically (SatMaps) — Windows Errno 22 sweep

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`; pytest `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_atomic`.

## Failure (2026-11-04 19:05, scheduled nightly for session 2026-11-04 rolled back)
```
web/tools/build_monitor.py line 173: json.dump(J, open(os.path.join(DAYS, d + '.json'), 'w', encoding='utf-8'), ...)
OSError: [Errno 22] Invalid argument: '...\web\public\data\monitor_days\2026-10-19.json'
```
Windows refuses to open a file for writing while another process (dev server on 5198 / a browser tab) has it open or mapped. Same family as B1 (Node exporter, fixed with tmp + rename + retry). The Python helper exists: `web/tools/atomic_io.py` (`write_text_atomic(path, text)`, `replace_with_retry(src, dst, …)`) — read it; extend it with `write_json_atomic(path, obj, **json_kwargs)` if missing (tmp in the same dir → `replace_with_retry`; always remove the tmp; same retry semantics as `write_text_atomic`).

## Sweep
Grep `web/tools/*.py` (not tests) for direct writes: `json.dump(..., open(...,'w'))`, `open(..., 'w'/'wb')`, `.write_text(`, `.write_bytes(`, `shutil.copy*` INTO `web/public/data` (or any path derived from DATA / `public/data`). Candidates found by the orchestrator: advisor_gemini, advisor_pi, archetypes, barfi_15m, bhav_store, build_clean_visual_previews, build_edge, build_ep, build_ipo, build_leaders, build_monitor, build_rts, build_setups, chart_review, check_median, cluster_radar, decisions, edge_stats, event_guard, readings, refresh_all, registry, snipe_ledger, tf_read, visual_self_audit. For each write site: if the target is under `web/public/data` → switch to `atomic_io.write_json_atomic` / `write_text_atomic`; if it is a cache/scratch outside public/data (e.g. `tools/.bhav_*`, design/data logs) → leave it, but list it. Report a table: file:line → target → changed / left (reason).
Preserve exact output bytes where possible (same `ensure_ascii`, `separators`, `indent`, trailing newline) — add a test that `build_monitor`'s day file is byte-identical before/after the change on a fixture.

## Tests
- `write_json_atomic`: target held open by another handle on Windows → retried and succeeds once released (simulate with a monkeypatched `os.replace` raising `OSError(22)` / `PermissionError` 3× then succeeding); always-fail → raises naming the path, no tmp left.
- A grep-based guard test: no direct `open(..., 'w')` / `json.dump(..., open(` / `.write_text(` into a `public/data` path remains in `web/tools/*.py` (allow-list the documented exceptions).
- Run: `python -m pytest ... web/tools` (full web/tools suite) and paste the tail; it must not regress below today's counts (1,789 passed earlier across suites; compare to your own baseline run before editing).

## Rules
Edit only write call sites in `web/tools/*.py`, `web/tools/atomic_io.py`, and tests. Never change computed content. No git; never read `.env`; don't run the nightly; never stop processes on ports 8181/4173/5197/5198. Append ONE MODEL_WORK_LOG line `attr-satmaps-ds-atomic-sweep-20261104-001`. Final message: the change table summary (counts changed / left), test tails.
