# S44 source and staging-build receipt

Attribution-ID: attr-satmaps-luna-s44-breadth-detail-20261003-001

## Deliverable

S44 adds dated market and sector member detail to the existing Breadth screen. Market member states use the same close and 50-session mean inputs as the existing `above50dma` series. Sector detail exposes its selected-date numerator and denominator, current-mapped cohort, member states, and missing/duplicate panel status. The existing sector percentages and latest-date `n` remain unchanged. The screen keeps market and sector populations separate, follows the main chart date, and provides above / at-or-below / not-counted filters. Missing counts, unsupported states, count mismatches, and duplicate member rows withhold detail. Exact formulas and source metadata remain available under “Source and calculation.”

## Changed files

- `build_theme_matrix.py`
- `ui/js/breadth_command.js`
- `ui/css/app.css`
- `tools/test_sector_above50.py`
- `tools/test_breadth_constituent_detail.py`
- `tools/breadth_command_test.cjs`

The matching Attribution-ID is also present in `tools/test_breadth_constituent_detail.py`.

## Verification

- `python tools/test_sector_above50.py` — 40 passed, 0 failed; 720 real panel cells matched across builder and independent route.
- `python tools/test_breadth_constituent_detail.py` — 2 fixture groups passed; the market detail reconciled to the existing series.
- `node tools/breadth_command_test.cjs` — 133 passed, 0 failed, including absent-sector/valid-market rendering and filter partition conservation.
- `node --check ui/js/breadth_command.js` — passed.
- `python -m py_compile build_theme_matrix.py tools/test_sector_above50.py tools/test_breadth_constituent_detail.py` — passed.

## Build

Command:

```text
C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe build_theme_matrix.py --file ..\data\bhavcopy\sec_bhavdata_full_02102026.csv --out views/staging/s44_breadth_detail_20261003_luna01.html --no-history --no-persist
```

The builder reported session `2026-10-01`. Candidate: `views/staging/s44_breadth_detail_20261003_luna01.html`, 35,065,193 bytes, SHA256 `1F8A7A45BBA1D92EF2C4BE3524CE4632CEA170D6308A26C3A079BA1433DB37DF`.

The builder logged repeated content-date collision warnings. Exact warning form:

```text
[warn] content-date collision {date}: crosscheck error: Usecols do not match columns, columns expected but not found: ['CLOSE_PRICE']; keeping {official bhavcopy file} (official bhavcopy preferred)
```

Dates observed across repeated loads: `2025-04-08`, `2025-04-09`, `2025-04-11`, `2025-04-15`, `2025-04-16`, `2025-04-17`, `2025-04-21` through `2025-04-25`, `2025-04-28` through `2025-04-30`, `2025-08-14`, `2025-08-26`, `2025-10-01`, `2025-10-21`, `2025-11-04`, `2025-12-24`, `2026-01-14`, `2026-01-23`, `2026-03-02`, `2026-03-25`, `2026-03-30`, `2026-04-02`, `2026-04-13`, `2026-04-30`, `2026-05-27`, `2026-06-25`, `2026-09-11`, and `2026-10-01`; some dates repeated. The official `cm…bhav.csv` or `sec_bhavdata_full_…csv` file was retained as logged.

The build also retained its source warnings: IPO identity file age 10 days versus the 7-day threshold; latest listing date `2026-09-21`, age 10 days; 199 rows remained provisional; one invalid issue/listing price remained null. Duplicate keys, future dates, listing-date conflicts, and source count delta were all zero. IPO table and focus-log writes were suppressed by `--no-persist`. No freshness correction or promotion was performed.

## Protected state

The explicit input SHA256 remained `A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336`.

| Path | Before / after SHA256 |
|---|---|
| `design/data/track_record.json` | `AFC0C6699C0C201A8142F39A521EC5B6F186E1099435994E6ED339DA8FC06C1A` |
| `design/data/track_record_gz.json` | `C80E336C712AC75A8EED0D53475DC4C3027B25D46EA3BBCBEEE646E1524A4DE3` |
| `design/data/track_record_full.json` | `EE75B8081B7DEE1532C7D45EB780FD8507B05640613451EB0B4EDB5E3151D745` |
| `design/data/ipo_identity.json` | `F1F3BC1CA9E250FBE53D5BF814893BC72258F662F4A4A82A9C8E3831F5045CC9` |
| `design/data/ipo_identity_ingest_state.json` | `BEC5E8B8C35F05AF380BD1972AE3B08E4C4091DBBD4C80AA73411E6F217A2104` |
| `design/data/ipo_identity.parquet` | `756674E6CCCBE6DBF90E9F7CE13F5D31E55DA1BC015B87998201139A9CF2A4DC` |
| `design/data/focus_zone_log.jsonl` | `88A6C65863D6166CB9CC500B138EA77FF49B386BF0C1534D8D851F94E7CF78D7` |
| `run_nightly.ps1` | `2E08FC2126919AA9E63A8CA6BEF89FC41C00DF24E916EAC1F534055BFD5A91AB` |
| `run_live.bat` | `7D1DEF7EB59859006F6779A6146FD395B2B6BD15D2599A4D82180B3B55D8A655` |

History check was metadata-only: 367 files, 5,230,432,950 bytes before and after. No history content rehash was performed. No producer remained after the build; the next `SatMaps_Nightly` scheduled run was `2026-10-04 18:45` local time.

## Independent cold review

Root reports no-overlay 1600/1280 checks passed. The review covered eight protected raw fields, previous breadth series/XP/sector aggregate conservation, 624 available sector cells, 60 market dates, exact member-count/value-precision checks, date selection by Enter and pointer, filter partitions, source disclosure, and no page errors. Root corrected its oracle harness to compare exact counts and the published 0.01 precision; source and baseline values did not change.

This receipt is not a graph/work-log update, DONE claim, canonical promotion, release, or provider action. Root owns those records and any subsequent node selection.
