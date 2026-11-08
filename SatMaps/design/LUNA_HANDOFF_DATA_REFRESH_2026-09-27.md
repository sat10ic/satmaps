# Luna handoff — SatMaps data refresh (Track record + feeds) · 2026-09-27

**For:** Luna (`gpt-5.6-luna`, Codex). Fable Mode applies (see `AGENTS.md` model scope gate). Standing bar: `STANDING_INSTRUCTIONS.md`.
**Why:** the owner found Track record frozen at 2026-09-22 while the build session is 2026-09-25. The diagnosis is in `SatMaps/design/CORRECTION_PATH_DESK_V2_2026-09-27.md` Part G.
**Scope:** data refresh ONLY. **No UI/JS/CSS edits** (UI coding is paused by the owner). No git commits. Never touch ports 8181 / 4173. Never spend OpenRouter credits. Don't schedule anything (the owner schedules).

Use absolute interpreter paths (bare `python` fails in the Codex sandbox):
- `PY=C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe` (confirm it runs; if it fails, try `C:\Users\satta\AppData\Local\Programs\Python\Python312\python.exe` and note which one worked).
- Always set `PYTHONIOENCODING=utf-8` (the builder prints ₹ and crashes on cp1252 without it).
- Working dir: `C:\Users\satta\Downloads\koreanguy\SatMaps`.

## Facts already established (don't re-derive)
- Breadth/MBI are **current** (built from `..\data\bhavcopy\sec_bhavdata_full_25092026.csv`; 26–27 Sep is the weekend). Breadth needs no refresh, only the production build at the end.
- Track record is embedded verbatim from `design/data/track_record.json` + `design/data/track_record_gz.json`, written by `tools/build_track_record.py`, last run 2026-09-22 22:46. The builder only warns (`[warn] trackRecord stale …`).
- The surveillance (ASM) feed is read from `..\data\reference\chartsmaze_evidence\dataset=asm\evidence.parquet`, as_of 2026-09-23. `tools/fetch_surveillance.py` exists (it needs a browser User-Agent — see its header).
- The IPO identity csv is `design/data/ipo_in_year_2026-09-23.csv` (tools: `ipo_identity_probe.py`, `ipo_identity_reconcile.py`).

## Steps (each: run → check → one ledger line)

**L0. Preflight (read-only).**
- `history/snapshots/` exists; list its last 4 files. Track record days are built from these daily snapshots.
- If the 2026-09-23 / 24 / 25 snapshots are missing: they are written only by a build WITHOUT `--no-history`. The orchestrator's previews all used `--no-history`, so that is likely.
- Record which dates exist.

**L1. Surveillance feed.** Read `tools/fetch_surveillance.py`'s header for usage. Run it for the missing sessions (24 and 25 Sep).
- Pass: `evidence.parquet` has `event_date` max = 2026-09-25, OR the source genuinely has no newer file (quote the tool's output).
- If the network or the source fails, stop this step, report it and continue.

**L2. IPO identity.** Read `ipo_identity_probe.py` / `ipo_identity_reconcile.py` usage (`--help`) and refresh to a new `ipo_in_year_2026-09-25.csv` if the tool supports it; otherwise report "manual source".
- Pass: the build log's `ipoIdentity: ingest …` line names the new file with fileAgeDays ≤ 2.

**L3. Snapshots for 23–25 Sep (only if L0 found them missing).**
- Run the production build once per missing session, oldest first, WITH history:
  `%PY% -u build_theme_matrix.py --file ..\data\bhavcopy\sec_bhavdata_full_23092026.csv` (then 24, then 25).
- Each takes ~12 min; run them sequentially, never in parallel (one writer).
- Pass: `history/snapshots/2026-09-2{3,4,5}*.parquet` exist.
- If the builder refuses an older session or overwrites the production html with an old date, STOP and report; don't improvise flags.

**L4. Track record.**
```
%PY% tools/build_track_record.py --out design/data/track_record.json
%PY% tools/build_track_record.py --pack design/data/track_record_gz.json
```
- Pass: `design/data/track_record.json` has `"session_end": "2026-09-25"`; `python tools/test_track_record.py` passes.

**L5. Final production build.**
`%PY% -u build_theme_matrix.py --file ..\data\bhavcopy\sec_bhavdata_full_25092026.csv`
- Pass:
  - exit 0;
  - the log has **zero** `[warn] trackRecord stale` / `trackRecordGz stale` lines;
  - `[intel] ASM surveillance merged: … as_of=2026-09-25` (or the documented source limit);
  - the MBI log line is printed.
- Note: the UI source currently contains unreviewed partial V1-A edits (Part H of the correction path). If the build fails in the JS/CSS assembly, STOP and report — do not fix UI code.

**L6. Report.**
Append to `SatMaps/design/CORRECTION_PATH_DESK_V2_2026-09-27.md` Part F one line per step:
`time · step · command · result · evidence (log path / field value)`.
Append one JSON record to `SatMaps/design/MODEL_WORK_LOG.jsonl` with the real model signature `gpt-5.6-luna` and an `attribution_id`, and quote it in your completion reply. Reply to the owner in ≤ 10 lines: what is fresh now (with dates), what isn't and why.

## Not in scope (do NOT do)
- The `run_nightly.ps1` script and the `--refresh-track-record` flag (Part G1 items 1 and 3) — those are code changes and wait for the owner to unpause coding.
- Any change to the track-record screen wording (a V4′ UI item).
