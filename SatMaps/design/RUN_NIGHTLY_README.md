# SatMaps nightly runner — `run_nightly.ps1`

Implements CORRECTION_PATH_DESK_V2_2026-09-27.md Part G item G1.1 (master spec Wave 0).
One owned script, no agent cron. The owner (or Luna, when asked) runs it manually or
wires it into Windows Task Scheduler — this script never schedules itself.

## What it does, in order (stops on first fatal failure)

1. **Fetch latest bhavcopy** — `tools/fetch_bhavcopy.py` (defaults to today, IST; a 404
   because NSE hasn't published yet is NOT an error).
2. **Surveillance ASM/ESM/GSM fetch** — `tools/fetch_surveillance.py`. Exit 0 = full
   success, exit 2 = partial (some lists missing, artifact still written — treated as a
   warning, not fatal), exit 1 = total failure (fatal).
3. **IPO identity refresh** — **logged as "manual", nothing is run.**
   `tools/ipo_identity_probe.py` and `tools/ipo_identity_reconcile.py` are read-only
   REPORT/reconcile tools; neither fetches or writes a new
   `design/data/ipo_in_year_<date>.csv`. There is no non-interactive refresh path today.
   The owner drops a new dated CSV by hand when one is available.
4. **Production build WITH history** — `build_theme_matrix.py` with no `--file` (it
   auto-picks the newest bhavcopy in `../data/bhavcopy` via `latest_file()`) and no
   `--out` (so it writes `market_map_<session>.html` in `SatMaps/` and snapshot history
   under `history/snapshots/`). It also passes `--prev-strip` pointing at the latest
   `design/data/discovery_prev_*.json` when one exists (S-05; see "S-05 prev-strip
   wiring & cadence" below) — without the flag the payload's `discPrev` key stays
   absent and the Moves strip renders no new/moved arrows.
5. **`score_calls`** for the new session — only if a previously published
   `market_map_<prev_session>.html` exists for the session immediately before the one
   just built. `prev_session`/`session` are derived from the two newest
   `sec_bhavdata_full_DDMMYYYY.csv` files under `data/bhavcopy`. Skipped (logged, not
   fatal) if there's no prior artifact or fewer than 2 bhavcopy sessions on disk.
6. **`build_track_record.py`** — `--out design/data/track_record.json`, then
   `--pack design/data/track_record_gz.json`.
7. **Second production build** — re-runs step 4's command (same `--prev-strip`
   argument included). This is required, not
   optional: `build_theme_matrix.py`'s `load_track_record()` /
   `load_track_record_gz()` read `design/data/track_record*.json` fresh off disk at
   build time (`build_theme_matrix.py` ~line 8640), but step 4 ran *before* step 6
   refreshed those files, so step 4's artifact embeds the pre-refresh record. One build
   does not suffice given this ordering — hence step 7.
8. **Post-checks** — greps step 7's build output for any `[warn] ... stale` line
   (`trackRecord stale` / `trackRecordGz stale`); if one remains, the run ends with a
   flagged, non-zero exit. Also prints the `session : ...` line the builder emits, i.e.
   the artifact's `DATA.session`.

## S-05 prev-strip wiring & cadence

The Moves strip can only print new / moved up / moved down when the built payload
carries `DATA.discPrev`, and `build_theme_matrix.py` embeds that key **only when it
is passed `--prev-strip`** pointing at a JSON extracted from the *previous published
artifact* (`tools/sb_extract_strip.cjs`). Without the flag the key stays **absent**
and the strip renders **no arrows** (unknown, never invented). A bare nightly build
therefore drops the feature on every rebuild — this wiring fixes that route.

- **Steps 4 and 7 pass `--prev-strip` automatically.** The script scans
  `design/data/discovery_prev_*.json`, keeps only names matching
  `discovery_prev_YYYY-MM-DD.json`, and picks the **latest by filename session
  order** (ISO dates sort correctly). The resolved path is logged before the plan
  (`S-05 prev-strip resolved: ...`) and shown in the step-4/7 plan lines.
- **Graceful when absent.** If no strip exists (or the directory is missing), the
  script logs a clear `[WARN] S-05 prev-strip: none found ...` line and runs steps
  4/7 *without* `--prev-strip`. A missing strip never fails the build — the arrows
  simply stay unknown for that artifact.
- **Extraction is NOT part of this nightly.** After each canonical build/tick the
  orchestrator/loop extracts the strip for the *next* session, one command:
  `node tools/sb_extract_strip.cjs market_map_<session>.html --out design/data/discovery_prev_<session>.json`
  — currently run by the orchestrator/loop after a canonical tick, **not** inside
  `run_nightly.ps1`. The nightly only *reads* the newest strip; it never runs
  `node` and never writes one.
- `-StripDir <path>` is a test hook (used by `tools/test_nightly_prev_strip.ps1`)
  that scans another directory instead of `design/data`; not needed for a normal run.

## Interpreter resolution

Prefers `C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe`; falls back
to the Python312 install at the sibling path only if 314 is missing. Either candidate is
rejected unless `import pandas, pyarrow` succeeds in it — **Python312's install lacks
pyarrow and silently drops parquet history**, so this check is not skippable. If neither
candidate qualifies, the script fails loudly and exits 1 before touching the network.

`$env:PYTHONIOENCODING = 'utf-8'` is set for every step (the builder prints ₹ and
crashes on cp1252 without it).

## Logging

Every run appends to `SatMaps/logs/nightly_<yyyyMMdd>.log` (created if missing). Each
step is bounded by `---- <label> ----` / `---- <label> exit=<n> elapsed=<ts> ----`
lines with timestamps, so step timings and the exact failing step are both readable
straight from the log.

## `-DryRun`

`powershell -NoProfile -File run_nightly.ps1 -DryRun` resolves and prints the
interpreter and the full command plan (no network calls, no builds, no writes besides
the log itself), then exits 0. The step-4/7 commands in the plan include the
resolved `--prev-strip` path when a strip exists (and the `S-05 prev-strip resolved:
...` / `none found` line is printed above the plan either way). Use it to sanity-check
the interpreter resolution and paths before a real run. It also prints the
producer-lease status READ-ONLY (it never
acquires the lease).

## Producer lease (DEC-068)

Every real run acquires a shared producer lease BEFORE any fetch/build step:
`logs/producer_lease.lock`, held as an exclusive file handle
(`tools/producer_lease.ps1`). Manual direct builds of `build_theme_matrix.py` go
through the same lease via `tools/run_manual_build.ps1`, so the scheduled nightly
and a manual producer can never write the same artifacts
(`market_map_<session>.html`, `history/snapshots/*`, `design/data/track_record*.json`)
concurrently:

- conflict -> the run REFUSES to start (fail-closed: exit 3, nothing fetched or
  built) and logs the holder's metadata;
- release is automatic when the process exits - normal, error, kill or crash -
  because the OS closes the handle; there is no stale-lock deadlock;
- `-LeaseProbe` is a test hook: acquire-or-refuse + release, no network, no build
  (`tools/test_producer_lease.ps1` exercises the concurrent + kill-recovery cases).

## What it never does

- Never creates or touches a Windows Task Scheduler task.
- Never stops, kills, or otherwise touches processes on ports 8181 (Desk API) or 4173
  (Preview) — or any process at all.
- Never runs `git`; makes no commits.
- Never runs `node` and never writes `design/data/discovery_prev_*.json` — it only
  *reads* the newest strip for the steps 4/7 `--prev-strip` argument (extraction is
  an orchestrator/loop step; see "S-05 prev-strip wiring & cadence").
- Never edits any file outside `logs/nightly_*.log` and the artifacts the existing
  tools themselves write (`market_map_<session>.html`, `history/snapshots/*`,
  `design/data/track_record*.json`, `design/data/surveillance_asm_esm.json`,
  `design/data/fetch_log.jsonl`, `design/REPORT_CALLS_*.md`,
  `design/data/call_scores.jsonl`).

## Scheduling (owner does this — text only, not executed here)

Example Task Scheduler action (run as the owner's own user, "Run whether user is
logged on or not" unchecked unless desired):

```
Program/script:   powershell.exe
Add arguments:    -NoProfile -ExecutionPolicy Bypass -File "C:\Users\satta\Downloads\koreanguy\SatMaps\run_nightly.ps1"
Start in:         C:\Users\satta\Downloads\koreanguy\SatMaps
Trigger:          Daily, after NSE bhavcopy publish time (~18:30 IST) on trading days
```

Or via `schtasks` (also owner-run, not executed by this session):

```
schtasks /Create /TN "SatMaps Nightly" /TR "powershell.exe -NoProfile -ExecutionPolicy Bypass -File \"C:\Users\satta\Downloads\koreanguy\SatMaps\run_nightly.ps1\"" /SC DAILY /ST 18:45
```

## Known gap

Step 3 (IPO identity) has no non-interactive refresh tool today. If the owner wants
this automated, a new fetch/ingest tool would need to be built for
`design/data/ipo_in_year_<date>.csv` — out of scope for this script.
