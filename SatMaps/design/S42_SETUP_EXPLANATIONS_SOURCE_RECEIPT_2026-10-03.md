# S42 setup explanations — source checkpoint

Attribution-ID: attr-satmaps-s42-setup-explanations-20261003-001

Status: One cleared no-history/no-persist staging build completed. Root cold review and acceptance remain pending; no release/promotion claim.

## Before / change / after

- Before: the stock drawer showed setup labels, but had no “Explain this setup” control or explanation panel.
- Change: the existing WHY section now provides a keyboard-accessible disclosure. It separates the exact setup label and snapshot date from generic concept interpretation. Original two-step text-flow diagrams are labeled as illustrative; they contain no candle shapes, prices, or dates.
- After: only breakout, pullback, and retest tokens map to supported concept copy. Other labels stay unsupported. Every detector status is “Not evaluated” because current rows do not carry a frozen rule version and linked dated input candles. The copy does not infer a detector result, entry, continuation, or short-selling direction.

## Verification

- `node tools/test_setup_explanations.cjs` — PASS, 5 fixture groups (supported labels; source label/date facts; no short-direction inference; unsupported and absent labels; shell/app/builder wiring).
- `node --check ui/js/setup_explanations.js` — PASS.
- `node --check ui/js/app.js` — PASS.
- `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_shell_template_format.py` — PASS.
- `git diff --check` on the six source/test files — no whitespace errors; Git reported existing LF-to-CRLF normalization notices.

Rank/plan preservation: this slice adds a view-model helper, drawer markup/styles, the render call and builder inclusion only. It does not edit ranking reducers, level calculation, plan fields, or plan formulas. Existing S41-dirty `ui/js/levels.js` and `ui/js/card.js` were not edited by this slice. No numerical rank/plan recomputation was run.

## Changed files and SHA-256

- `build_theme_matrix.py` — `3A350A7A84F4BC72170B8F55868524E18E0BAB457D6AEE2DE493FB86B600E47B`
- `ui/html/shell.html` — `13A0A2B19E13A9807085A2438D6E7289E09D16005D732224D2169A9AD784EDAE`
- `ui/css/app.css` — `669EEAC8BDCD5A66600A5B4D529C64EBBFF78ED76614E364347F71765CC65953`
- `ui/js/app.js` — `32ED32FCCC1051B2061170C284725F0BDDAB2440A1A0CEBE4F87113E3845DC99`
- `ui/js/setup_explanations.js` — `5E6D102BCB41A5B1F8AE4ACEC02469561A5D5CCA587049F2C5F9140FCE0D1F5E`
- `tools/test_setup_explanations.cjs` — `379815D4CFD2C82DB5C63CBA45EE2ED1F1C19DF8B313A5F5836AF2E58ED085A2`

Limitations: no canonical/production build or cold desktop/laptop review by Luna. Generic explanation copy is not a validated detector definition. Because linked frozen detector versions and dated candles are absent from the current row contract, no setup can be reported as detected by this panel.

## Cleared staging build and preservation check

Command: `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe build_theme_matrix.py --file ../data/bhavcopy/sec_bhavdata_full_02102026.csv --out views/staging/s42_setup_explanations_20261003_luna01.html --no-history --no-persist`

Exit code 0. Artifact: `views/staging/s42_setup_explanations_20261003_luna01.html`, 34,539,438 bytes, SHA-256 `B7CA865DF029B49382CCCE8415BDB6D42110EB33480E25DB2C38CB813C86151E`. Builder reports session `2026-10-01` from `sec_bhavdata_full_02102026.csv`. Artifact contains the explanation disclosure, illustrative label, and `Not evaluated` status copy.

Warnings preserved: the builder emitted content-date collision cross-check warnings because candidate comparison files lack `CLOSE_PRICE`; it retained the preferred official bhavcopy. It also reported IPO identity source age 10 days, stale status, all 199 rows provisional, one invalid-price row, zero identity count delta, and disabled Ready state. These source warnings are unchanged and are not a claim of fresh data.

History conservation: SatMaps-relative, forward-slash paths, ordinal-sorted, each `path:length:uppercase-file-SHA256` joined by LF, UTF-8 without BOM, SHA-256. Before and after: 367 files / 5,230,432,950 bytes / `20183B44F683D9A59CFE94B9CF2FD05EB47D3FA81487202F585C9BBC9437D98C`. This is intentionally not compared to the differently rooted S41 `A220…` digest.

Protected hashes (before → after): canonical `market_map_preview_signal.html` `AC0D0EC5E5DF9D080BC826EAC05ACD21C449CD1420F2634DEC9F63DC0B1478A8` unchanged; existing dated `market_map_2026-10-01.html` `CB692DAF2D1EB9A4834E0D33BDC0A15C65E88B88981D24ADFE1DFA612FE9C595` unchanged; track record JSON `89A7FC53240485F11EB5CC3164A9270284B829D4824BD0623C02883A9F7C904B` unchanged; gzip `F41ED1699377F91361066264F47548588AA8FA17B25CC21CECD09943B01AD9EC` unchanged; full record `246191C139C9F5790FFFBA50F83EB70998AA34CF696A4C957E76868D522BBA6A` unchanged; IPO identity JSON `F1F3BC1CA9E250FBE53D5BF814893BC72258F662F4A4A82A9C8E3831F5045CC9` unchanged; IPO parquet `A8145CA07A538AEF21AEECC1B670FE24628F43653972737761AE29A6F21BB8FD` unchanged; focus log `88A6C65863D6166CB9CC500B138EA77FF49B386BF0C1534D8D851F94E7CF78D7` unchanged; `run_live.bat` `7D1DEF7EB59859006F6779A6146FD395B2B6BD15D2599A4D82180B3B55D8A655` unchanged; `run_nightly.ps1` `2E08FC2126919AA9E63A8CA6BEF89FC41C00DF24E916EAC1F534055BFD5A91AB` unchanged; frozen input `A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336` unchanged.

Unexpected protected-state delta: `design/data/ipo_identity_ingest_state.json` changed from `A923EDF1BBB91C5EC22F494B4C5BAD7707930BB7E746BBAD377862C777411FA9` to `BE5BC3049EAC05D526831515E48EE4C4E7A7DC5500CEB78CE3CE1742D0D89D9B`. No restoration was attempted. This needs root investigation; the `--no-persist` command was used and builder output said IPO identity table write was suppressed. No source or data edits were made after the build.

Cold browser review: root reports PASS for all 6 cases at 1600/1280, including supported ABDL, unsupported 21STCENMGM, absent 20MICRONS, Enter/Space/pointer disclosure, reset labels/date, overflow/page errors, and equality of eight raw payload fields with S41. Luna did not run the browser review. No S42 DONE or release claim from this executor.

## Persistence-delta diagnosis

The earlier post-build protected hash was a transient snapshot while another writer was active. The initial producer check searched only for a `build_theme_matrix.py`/S42 command and missed the PowerShell wrapper.

At 18:45:01, process 11992 started `powershell.exe -File C:\Users\satta\Downloads\koreanguy\SatMaps\run_nightly.ps1`. The script documents a production build with history and persistence in Step 4, record refresh in Step 6, and another production build in Step 7; neither build passes `--no-persist`. Its log is `logs/nightly_20261003.log`. The log showed Step 6b exiting 0 and Step 7 starting at 19:00:29; child process 28656 ran `python -u ...\SatMaps\build_theme_matrix.py`. During this run the identity-state hash changed again from `BE5BC3049EAC05D526831515E48EE4C4E7A7DC5500CEB78CE3CE1742D0D89D9B` to `BEC5E8B8C35F05AF380BD1972AE3B08E4C4091DBBD4C80AA73411E6F217A2104`, mtime 19:01:12. This establishes a concurrent normal-persistence writer as the cause of the protected-state delta; it does not establish that the S42 `--no-persist` command wrote the state.

The focused temporary-state suite `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_build_no_persist.py` passed all 8 tests, including dry-run existing-state immutability, absent-state non-creation, default persistence, and CLI rejection of `--no-persist --rebuild-history`. Source flow also passes `persist_state=not args.no_persist` into `build_payload_full`, then `persist_state` into `load_ipo_identity`; its only write is guarded by `if persist`. No product fix was justified by this reproduction. No file was restored or edited in response to the concurrent writer. The first post-build hashes for record/history and other protected data are not final conservation evidence because the nightly writer continued; root owns the incident correction and final stable-state inventory. No second S42 build was run.
