# Session-drift incident — S-70 staging build built against a superseded session (2026-10-05)

## What happened

Two S-70 staging builds (`s70_analyst_briefing_20261005_orch01`, `s70_retry_20261005_orch02`)
came out **16,937 KB / 2,934-traded → 8-traded** against the usual ~41 MB / 2,934 traded, with
`candleBuffer` at 5,788 chars instead of 5,142,804. The builder's own guard named it:

```
[warn] focus zone log: refusing to replace 3 existing row(s) for 2026-10-01
       with an EMPTY zone (degenerate build?) — existing rows kept as-is
```

## Root cause — NOT the S-70 code, and NOT file size

The **nightly build fired at 18:45–19:11** (`logs/nightly_20261005.log`) and advanced the repo's
live session:

| | before | after |
|---|---|---|
| live session | 2026-10-01 | **2026-10-05** |
| bhavcopy | `sec_bhavdata_full_02102026.csv` (sha `a59ef1a6…`) | `sec_bhavdata_full_05102026.csv` (sha `01d76017…`) |
| canonical | `market_map_2026-10-01.html` | `market_map_2026-10-05.html` (2,950 traded, 41,306 KB) |
| shared rewrites | — | `design/data/track_record{,_full,_gz}.json`, `ipo_identity.parquet`, `focus_zone_log.jsonl` (18:45–19:03) |

I invoked the build with the **S-28-era frozen input** (`--file .../sec_bhavdata_full_02102026.csv`,
sha `a59ef1a6…`), which is exactly the pin every prior staging build used. But the nightly had
already advanced the session and rewritten the shared derived state. Building Oct-01 prices
against Oct-05-era derived state produces an empty price join → 8 stocks → a 17 MB artifact
whose missing 25 MB is the absent payload, not padding.

The owner had already told me the size was fine ("no issues if the build htmls are big in size") —
that was correct and I did not treat size as the defect. Size was only the **symptom** that made
me check; the defect is the payload join.

## Fix

Rebuild against the CURRENT session input: `--file ../data/bhavcopy/sec_bhavdata_full_05102026.csv`
(sha `01d76017…`), matching the session the nightly established. Deliverable:
`views/staging/s70_analyst_briefing_20261005_orch03.html`.

## Rules adopted (DEC-090)

1. **Never hardcode the input path in a staging build.** Resolve the newest
   `data/bhavcopy/sec_bhavdata_full_*.csv` (or read it from the newest canonical's own payload)
   and print the resolved path + sha in the console. A frozen pin is only valid while no nightly
   has fired since it was taken.
2. **A build whose console says fewer than ~2,900 traded stocks is degenerate — refuse to accept it.**
   `stocks :` and the artifact size are the tripwires; a sub-20 MB staging artifact from this repo
   means an empty price join, not a small feature set.
3. **Check for a nightly fire before building.** `logs/nightly_<today>.log` newer than the input pin
   ⇒ re-resolve the input. The nightly is a concurrent writer for shared derived state.
4. **The artifact size delta is a payload check, not a style opinion.** When two builds differ by
   tens of MB, diff the embedded payload blobs (`candleBuffer`, `trackRecordGz`) before theorizing.

## What this was NOT

- Not the S-70 module: `analyst.js` / `analyst.css` are additive reads/writes of injected
  documents, touch no price data, and the UI + service suites (100/100, 161/161) are unaffected.
- Not a truncation of ui/ files: the builder's own tripwire (`APP_CSS < 30000 / APP_JS < 100000`)
  passed and all four payload families (trackRecordGz, candleBuffer, epEvent, positionMap) were
  present in the artifact.
- Not caused by the 429 incident (DEC-089) — no subagent was involved in these builds.