# S43 luna02 staging build receipt

Attribution-ID: attr-satmaps-s43-luna02-build-20261003-001

Status: staging candidate built successfully; root cold acceptance is pending. No graph/work-log entry or promotion was made by this executor.

## Command and result

```powershell
C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe build_theme_matrix.py --file ../data/bhavcopy/sec_bhavdata_full_02102026.csv --out views/staging/s43_hypothesis_registration_20261003_luna02.html --no-history --no-persist
```

Exit code: `0`. Session: `2026-10-01`, from `sec_bhavdata_full_02102026.csv`. Artifact: `views/staging/s43_hypothesis_registration_20261003_luna02.html`, 34,555,370 bytes, SHA-256 `A17FB6660D77B0D49DF81BAD64D8F5643188D8A49AF8B70549D5991D873DB2E1`.

## Preflight and protected state

Before build: target absent; frozen input SHA-256 `A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336`; no matching SatMaps builder, nightly, or live wrapper process. `SatMaps_Nightly` was `Ready`, last run `2026-10-03 18:45:01`, result `0`, next run `2026-10-04 18:45:00`. No matching producer remained after build.

All following protected-file hashes matched before and after:

- `market_map_preview_signal.html`: `AC0D0EC5E5DF9D080BC826EAC05ACD21C449CD1420F2634DEC9F63DC0B1478A8`
- `market_map_2026-10-01.html`: `182F5AD612BB2187D1768CEF68CD3E1E5C7B0E3F87DA24DBE25A3F537E13E00D`
- `design/data/track_record.json`: `AFC0C6699C0C201A8142F39A521EC5B6F186E1099435994E6ED339DA8FC06C1A`
- `design/data/track_record_gz.json`: `C80E336C712AC75A8EED0D53475DC4C3027B25D46EA3BBCBEEE646E1524A4DE3`
- `design/data/track_record_full.json`: `EE75B8081B7DEE1532C7D45EB780FD8507B05640613451EB0B4EDB5E3151D745`
- `design/data/ipo_identity.json`: `F1F3BC1CA9E250FBE53D5BF814893BC72258F662F4A4A82A9C8E3831F5045CC9`
- `design/data/ipo_identity.parquet`: `756674E6CCCBE6DBF90E9F7CE13F5D31E55DA1BC015B87998201139A9CF2A4DC`
- `design/data/ipo_identity_ingest_state.json`: `BEC5E8B8C35F05AF380BD1972AE3B08E4C4091DBBD4C80AA73411E6F217A2104`
- `design/data/focus_zone_log.jsonl`: `88A6C65863D6166CB9CC500B138EA77FF49B386BF0C1534D8D851F94E7CF78D7`
- `run_live.bat`: `7D1DEF7EB59859006F6779A6146FD395B2B6BD15D2599A4D82180B3B55D8A655`
- `run_nightly.ps1`: `2E08FC2126919AA9E63A8CA6BEF89FC41C00DF24E916EAC1F534055BFD5A91AB`

Input SHA and all 12 source/test hashes were unchanged across the build; current values:

- `design/lab/queue.json`: `4A6FFBB2725FE06A29BFDAFB4CD13EDF7DAD7C8670607741AA4B94BB61635EF9`
- `ui/css/lab.css`: `50D0CC13E4230D7F9337C7AAD020EC9C6D8613FB40C1D5A4853E7BE96816F662`
- `ui/js/lab.js`: `07236EFDAAC227289DEEB01711280D5124A2C1902CEC1153FA981D5777CDCDFB`
- `ui/js/app.js`: `F6960EFBF12592D1850F9A5B79C74EF7A446A3B956BFAA6684DED99666D5F4DF`
- `ui/js/setup_explanations.js`: `14E45F7E00D96493859229E0DD29ADFB614903F984FD891B3BA49B5D380C66FB`
- `build_theme_matrix.py`: `3A350A7A84F4BC72170B8F55868524E18E0BAB457D6AEE2DE493FB86B600E47B`
- `tools/lab_display_payload.py`: `F1905C3AE2E001AAB3E0D6CF5505A80CB508D906920A56C27E7A33CE64D5DBC0`
- `tools/test_lab_display_payload.py`: `BFE7E9A3385E624EEAF7466346EFD5DD09A064BF6E8CACFD6FA7AA6DB6DD573B`
- `tools/test_lab_render.cjs`: `E129F1923350E4E80FEC6F71C79A89404FD7F4F7D8CED0F08389109CE21117E1`
- `tools/lab_render_check.cjs`: `AC327A36615CD5A63F0CFF2B88A9E4568E9D0FEC1769B205A9DDD09FF70B3675`
- `tools/test_setup_explanations.cjs`: `58F5856972B581E47E94A8FD70D8EAEAE268F677CDE58BF5C90D804ED489FBA7`
- `tools/test_theme_analytics.cjs`: `410A4207A28BD2D0AD294336291D441AE62AC0FDF568C27A96F4AF8DCAEF2F04`

## History metadata and warnings

No full content-hash pass was run over the 5.23 GB history corpus. Metadata inventory used sorted SatMaps-relative forward-slash paths, byte lengths, and UTC modification times, tab-separated and LF-joined before SHA-256. Before = after: 367 files, 5,230,432,950 bytes, digest `1F90D01E7D131217CA3C7AB4504B7B9613E7143EBEC1557D9A6E0580E088453E`. This current baseline differs from the earlier luna01 receipt's metadata digest; the scheduled Oct 3 nightly run completed before this build. The inventory proves metadata equality across luna02 only, not content-level equality.

Warnings were preserved. The builder reported `CLOSE_PRICE` missing from content-date cross-check files and retained official bhavcopy files. IPO identity remained stale by 10 days: all 199 rows provisional, one invalid price, no Ready promotion. IPO identity and focus-zone writes were suppressed by `--no-persist`; history writes were disabled by `--no-history`. No warning was treated as a freshness repair.

Root owns actual desktop/laptop cold review of row 85 disclosure, clipping, and S41/S42 copy. This receipt does not claim visual acceptance, graph completion, or release promotion. luna01 and its rejected screenshots/artifact remain untouched.
