# S36 Plain-Copy Staging Receipt

Attribution-ID: attr-satmaps-s36-plain-map-copy-build-20261004-001

## Deliverable

Bounded IPO Lab plain-copy and detail-layout repair, followed by one cleared staging build. No production promotion or graph status change is included in this receipt.

Changed product/test files:

- `ui/js/lab.js` — use direct map/count/plan wording; keep exact source reason in its disclosure.
- `ui/css/lab.css` — span the plan source-reason disclosure across both detail-grid columns.
- `tools/test_lab_ipo_cohort.cjs` — assert the plain copy and source-disclosure grid geometry.

The DOM regression failed before the CSS repair: the disclosure computed `grid-column: auto`, measured 675 px against a 1,366 px detail body, and the next label began in the second column before the disclosure bottom. It passes after the scoped full-width rule. The copy delta changes no input data, formulas, thresholds, dates, ranks, or plan values.

## Verification and candidate

Focused checks passed:

- `node tools/test_lab_ipo_cohort.cjs`
- `node --check ui/js/lab.js`
- Root independently ran the actual luna02 cold browser/numerical suite at 1600×1000 and 1280×800. Root confirmed current Lab JS/CSS inclusion, corrected grid geometry, and reviewed the map/detail captures.

Command (exit 0):

```text
C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe build_theme_matrix.py --file ../data/bhavcopy/sec_bhavdata_full_02102026.csv --out views/staging/s36_ipo_plain_acceptance_20261004_luna02.html --no-history --no-persist
```

Candidate: `views/staging/s36_ipo_plain_acceptance_20261004_luna02.html`  
Bytes: 35,065,408  
SHA-256: `6EA026298C7B7ACC544AACC22DD49FECC528751EA536998EF6F479B51AC34937`

The builder reported session `2026-10-01`, 2,934 traded stocks, and 2,553 industry-mapped stocks. It reported focus-zone log writes suppressed by `--no-persist` and IPO identity table writes suppressed by `--no-persist`. Repeated content-date crosscheck warnings reported missing `CLOSE_PRICE` and retained the official bhavcopy file for the colliding date. IPO identity remained stale: file age 11 days, latest listing date 2026-09-21 (10 days before session), and all 199 rows provisional. No stale-data repair or verification claim is made.

Root’s actual cold review verified 199 IPO rows: 116 mainboard, 74 SME, 9 unknown; 65 plotted points; 40 daily and 65 weekly measures independently rederived; no browser errors. Root confirmed `ipoRadar` and the six market payload fields were unchanged versus the preserved prior candidate. IPO identity’s `ingestedAt` changed between builds. Against the earlier S44 candidate, the known additional IPO metadata deltas were `fileAgeDays` 10→11, its stale-reason strings/count, and `ingestedAt`; listing-date age, source date, session, and formulas did not change.

## Source and protected-state hashes

Pre- and post-build hashes match for the product sources, explicit input, identity files, track-record files, and focus log:

| File | SHA-256 |
|---|---|
| `build_theme_matrix.py` | `6EC7B436B540FA1B3816E5A50C5737F02A8D1B5512DBEA19DE4AD28D5DAB612A` |
| `ui/js/lab.js` | `CBDA2D6793614A3026A06E7E94AEBE58FA026DCA29F772DF702E2C859A9819AF` |
| `ui/css/lab.css` | `F1BBA2ACC49A9FAE7DA1D9FC4CA6CFEB9A460F53CF451F410EE4DC3D39641DF3` |
| `tools/test_lab_ipo_cohort.cjs` | `E852AEB15564F34BDF1D2C91AF3C7501CD20210E65853831684A033FF006223F` |
| `../data/bhavcopy/sec_bhavdata_full_02102026.csv` | `A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336` |
| `design/data/ipo_identity.json` | `F1F3BC1CA9E250FBE53D5BF814893BC72258F662F4A4A82A9C8E3831F5045CC9` |
| `design/data/ipo_identity_ingest_state.json` | `BEC5E8B8C35F05AF380BD1972AE3B08E4C4091DBBD4C80AA73411E6F217A2104` |
| `design/data/ipo_identity.parquet` | `756674E6CCCBE6DBF90E9F7CE13F5D31E55DA1BC015B87998201139A9CF2A4DC` |
| `design/data/track_record.json` | `AFC0C6699C0C201A8142F39A521EC5B6F186E1099435994E6ED339DA8FC06C1A` |
| `design/data/track_record_full.json` | `EE75B8081B7DEE1532C7D45EB780FD8507B05640613451EB0B4EDB5E3151D745` |
| `design/data/track_record_gz.json` | `C80E336C712AC75A8EED0D53475DC4C3027B25D46EA3BBCBEEE646E1524A4DE3` |
| `design/data/focus_zone_log.jsonl` | `88A6C65863D6166CB9CC500B138EA77FF49B386BF0C1534D8D851F94E7CF78D7` |

History was checked by metadata inventory only, not rehashed: 367 files, 5,230,432,950 bytes, latest file timestamp 2026-10-03 13:40:43 UTC, unchanged before and after. Therefore this receipt does not claim full history content-hash equality.

The nightly task was `Ready`; its next scheduled run was 2026-10-04 18:45 local time. No competing producer or wrapper was found before or after the build. The prior candidate `views/staging/s36_ipo_plain_acceptance_20261004_luna01.html` (35,065,336 bytes, SHA-256 `47C2EAC1293BE32058F7079FD0114659EAEF0716C335A7F87E610B52209D7F87`) and its screenshots remain preserved as pre-repair evidence.

## Limits

This is a dated, no-history, no-persist staging artifact only. It does not establish S36 acceptance, source freshness, verified IPO identities, lifecycle outcomes, trading edge, canonical promotion, or release readiness. Root owns final acceptance and graph/work-log updates.
