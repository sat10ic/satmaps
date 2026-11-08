# RECEIPT - S-27B nightly prev-strip wiring (route fix)

Attribution-ID: attr-satmaps-s27b-nightly-prev-strip-20261004-sub01
Node: S-27B (route-fix lane, narrow scope). Date: 2026-10-04. Repo:
C:\Users\satta\Downloads\koreanguy\SatMaps.

Scope: patch run_nightly.ps1 so its step-4 and step-7 production builds pass
--prev-strip pointing at the LATEST design/data/discovery_prev_*.json (graceful when
absent); verify via -DryRun + a resolution check; document the strip cadence in
design/RUN_NIGHTLY_README.md; this receipt + ONE MODEL_WORK_LOG.jsonl row.
NOT done (per lane scope): no full nightly run, no product build, no spec_loop
--record, no DEC logged, nothing scheduled. ui/, build_theme_matrix.py,
config/gates.json and the build graph were NOT touched.

--------------------------------------------------------------------------------
## 1. Finding (why this patch exists)

The documented nightly route (run_nightly.ps1) ran its step-4 and step-7 production
builds as BARE builds (ArgList @('-u', $BuildMatrix)) with NO --prev-strip. The
builder embeds DATA.discPrev only when passed --prev-strip (build_theme_matrix.py,
S-05 block near line 11490); without the flag the key is ABSENT and the Moves strip
renders NO new/moved arrows (rule: unknown, never invented). So every nightly
rebuild DROPPED the discPrev payload key and silently degraded the S-05 feature.

The orchestrator (2026-10-04) restored the arrows on market_map_2026-10-01.html via
a leased manual rebuild (run_manual_build.ps1 --prev-strip
design/data/discovery_prev_2026-09-28.json) and extracted the next strip to
design/data/discovery_prev_2026-10-01.json (964 rows) via
`node tools/sb_extract_strip.cjs market_map_2026-10-01.html --out <path>`.
This lane fixes the ROUTE so the next nightly keeps the feature.

--------------------------------------------------------------------------------
## 2. What changed

### run_nightly.ps1 (patched; sha256 04ab01cfffa4e5936c3796bf871bcff69f7ff4212527a3dca7cf4b59b1859b27, 20,215 B)
Pre-edit copy saved: views/audit/s27b/run_nightly_pre_prev_strip_20261004.ps1
(sha256 170f597e4d66e7769b88ad72280aadb5203c66da58bcc49bf56d63afc09f3584, 16,565 B).

Six functional hunks (+ doc/comment updates):
1. param block: new `[string]$StripDir = $null` test hook (default resolves to
   design\data; used by the check to point at mocked dirs).
2. Helpers: new `Get-LatestPrevStrip` - scans <dir>\discovery_prev_*.json, keeps
   only names matching `^discovery_prev_(\d{4})-(\d{2})-(\d{2})\.json$`, picks the
   max by (parsed date, name). Returns $null when none / dir missing.
3. Plan section: resolves the strip BEFORE the plan print; builds
   `$BuildMatrixArgs = @('-u', $BuildMatrix)` (+ `'--prev-strip', $PrevStrip` when
   found); logs `S-05 prev-strip resolved: <path>` or a WARN `none found ...`.
4. Plan lines 4 and 7 now print the resolved `--prev-strip "<path>"`.
5. Step 4: `-ArgList $BuildMatrixArgs` (was `@('-u', $BuildMatrix)`).
6. Step 7: `-ArgList $BuildMatrixArgs` (same).
Everything else intact: lease (DEC-068), step order, steps 1/2/3/5/6/8, flags,
logging format, exit codes (0 / 1 / 3).

Graceful absence: no discovery_prev_*.json (or missing dir) -> steps 4/7 run bare,
a clear WARN is logged, exit codes unaffected. A missing strip never fails the build.

### tools/test_nightly_prev_strip.ps1 (new; sha256 c134f19d618136ec4052954138a91a293d07ddf0b2b9a1a7d1ed6c306565aca6, 12,245 B)
Resolution check driving the REAL run_nightly.ps1 with -DryRun and -StripDir pointed
at temp mocked dirs (real design\data only read; temp dirs removed at the end):
T0 real strips present; T1 real dir resolves 2026-10-01 on both step lines; T2
filename session order beats a deliberately anti-correlated LastWriteTime; T3 empty
dir graceful; T4 non-matching names graceful (strict YYYY-MM-DD gate); T5 single
strip; T6 step-4 == step-7 arg; T7 nonexistent dir graceful.

### design/RUN_NIGHTLY_README.md (updated; sha256 021030210ce5122fe6a537db9978ff761d536203938093186939214e9daefb45, 9,005 B)
Step-4/7 bullets updated; new section "S-05 prev-strip wiring & cadence" (wiring,
graceful absence, extraction cadence, -StripDir test hook); -DryRun section notes
the resolved path in the plan; "What it never does" notes the nightly never runs
`node` and never writes a strip.

--------------------------------------------------------------------------------
## 3. Verification

(a) DryRun on the real repo (no network, no builds, no lease acquisition):
    powershell -NoProfile -ExecutionPolicy Bypass -File .\run_nightly.ps1 -DryRun
    -> exit 0. Printed (key lines; full output in views/audit/s27b/dryrun_stdout.txt):
    [INFO] S-05 prev-strip resolved: C:\...\SatMaps\design\data\discovery_prev_2026-10-01.json (latest discovery_prev_*.json under C:\...\design\data)
    [INFO]   4. production build   : "C:\...\python.exe" -u "C:\...\build_theme_matrix.py" --prev-strip "C:\...\design\data\discovery_prev_2026-10-01.json"   (auto-picks latest bhavcopy, writes history)
    [INFO]   7. rebuild             : "C:\...\python.exe" -u "C:\...\build_theme_matrix.py" --prev-strip "C:\...\design\data\discovery_prev_2026-10-01.json"   (re-embeds the fresh track record)

(b) Resolution check (mocked dirs; real files only read):
    powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\test_nightly_prev_strip.ps1
    -> RESULT: 29 passed / 0 failed, exit 0.
    Evidence: views/audit/s27b/nightly_prev_strip_test_output.txt
    Key evidence lines: T1 picks design\data\discovery_prev_2026-10-01.json on both
    step lines; T2 picks the mocked discovery_prev_2026-10-03.json although
    2026-09-28 carries the newest mtime (filename order, not filesystem time);
    T3/T4/T7 log the WARN and run bare (no --prev-strip); T6 step-4 and step-7
    paths are identical.

(c) PowerShell parser check ([Parser]::ParseFile) on run_nightly.ps1 and
    tools/test_nightly_prev_strip.ps1: 0 errors on both.

--------------------------------------------------------------------------------
## 4. Strip extraction cadence (documented; NOT in the nightly)

The nightly only READS the newest strip. Extraction stays OUTSIDE it: after each
canonical build/tick the orchestrator/loop runs
  node tools/sb_extract_strip.cjs market_map_<session>.html --out design/data/discovery_prev_<session>.json
so the NEXT session's build compares against that session's published order.
Currently run by the orchestrator/loop after a canonical tick, NOT inside
run_nightly.ps1 (the nightly never runs node, never writes a strip). Documented in
design/RUN_NIGHTLY_README.md, section "S-05 prev-strip wiring & cadence".

--------------------------------------------------------------------------------
## 5. Limitations (honest)

- No full nightly run and no product build (lane scope): -DryRun exercises the
  resolution + plan printing; the check drives -DryRun only, no steps 4/7 executed.
- The wiring is verified by the printed plan + script inspection; the first LIVE use
  is the next real nightly (or a manual run) - it has not been exercised end-to-end
  through a build in this lane.
- Each DryRun invocation appends a few lines to logs/nightly_20261004.log (by design;
  the script's own -DryRun log behavior).
- T0/T1 assert the current real file set (latest = 2026-10-01); if a newer strip is
  extracted later, update the exact-file assertion (point-in-time check).
- The mocked-dir cases prove ordering + absence logic; they do not prove a real
  build consumes the flag (that is build_theme_matrix.py's own behavior).
- No secrets handled. No spec_loop --record. No DEC logged.

--------------------------------------------------------------------------------
## 6. Files (absolute paths)

Created:
- C:\Users\satta\Downloads\koreanguy\SatMaps\tools\test_nightly_prev_strip.ps1
- C:\Users\satta\Downloads\koreanguy\SatMaps\views\audit\s27b\dryrun_stdout.txt
- C:\Users\satta\Downloads\koreanguy\SatMaps\views\audit\s27b\nightly_prev_strip_test_output.txt
- C:\Users\satta\Downloads\koreanguy\SatMaps\views\audit\s27b\run_nightly_pre_prev_strip_20261004.ps1  (pre-edit copy)
- C:\Users\satta\Downloads\koreanguy\SatMaps\views\audit\s27b\_patch_run_nightly.py  (patch script, evidence)
- C:\Users\satta\Downloads\koreanguy\SatMaps\views\audit\s27b\_patch_readme.py  (patch script, evidence)
- C:\Users\satta\Downloads\koreanguy\SatMaps\views\audit\s27b\_append_worklog_row.py  (worklog append script, evidence)
- C:\Users\satta\Downloads\koreanguy\SatMaps\design\RECEIPT_S27B_NIGHTLY_PREV_STRIP_2026-10-04.md  (this receipt)

Modified:
- C:\Users\satta\Downloads\koreanguy\SatMaps\run_nightly.ps1
- C:\Users\satta\Downloads\koreanguy\SatMaps\design\RUN_NIGHTLY_README.md
- C:\Users\satta\Downloads\koreanguy\SatMaps\design\MODEL_WORK_LOG.jsonl  (one appended row:
  attr-satmaps-s27b-nightly-prev-strip-20261004-sub01)

Not touched: build_theme_matrix.py, ui/, config/gates.json, the build graph,
design/data/* (read-only), logs beyond the normal DryRun log lines.

--------------------------------------------------------------------------------
## 7. Reversal

- run_nightly.ps1: restore from
  views/audit/s27b/run_nightly_pre_prev_strip_20261004.ps1 (sha256 170f597e...3584).
- Delete tools/test_nightly_prev_strip.ps1 and views/audit/s27b/.
- README: remove the "S-05 prev-strip wiring & cadence" section and revert the
  step-4/7 and -DryRun bullet additions.
- Remove this receipt and the appended MODEL_WORK_LOG.jsonl row.
