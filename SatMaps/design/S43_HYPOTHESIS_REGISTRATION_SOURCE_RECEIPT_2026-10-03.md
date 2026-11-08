# S43 source checkpoint — 8-week pivot hypothesis registration

Attribution-ID: attr-satmaps-s43-hypothesis-registration-source-20261003-001

Status: cleared staging candidate built; root cold UI review pending. No canonical promotion or graph/work-log write was performed.

## Before / change / after

- Before: the Lab queue contained 84 rows and no registration for the supplied 8-week pivot claim. The display payload copied only a subset of queue fields, so source attribution and definition requirements could not reach the Lab card details.
- Change: appended one `study` queue record (row 85) with source quote and attribution, `definition_needed` status, all required open definitions, separate IPO/non-IPO cohort requirement, and explicit no-detector/no-signal/no-result/no-Telegram wording. Extended the existing payload and Lab card status label to carry and display those fields. Added the registration to existing queue counts; retained the eight existing study categories.
- After: the existing Lab queue payload returns row 85 as “Definition needed / Not tested”; expanded details carry the source, quote, and requirements. No detector, signal, result, or alert fields are introduced. Rows 1–84 were preserved by an append-only queue edit.

## Source and scope

The source is the owner-supplied Image4 attributed to Elite Swing Traders (@1ChartMaster): “The 8-week pivot in momentum names is an under appreciated edge. Study it”. The UI labels it as a source claim, not a tested edge.

The registration requires frozen definitions for the pivot, lookback, eligible momentum universe, signal timing, minimum listing-history eligibility, and outcome measure/horizon. It requires IPO and non-IPO cohorts to stay separate before any comparison. It creates no rule or result.

Changed files:

- `design/lab/queue.json`
- `tools/lab_display_payload.py`
- `tools/test_lab_display_payload.py`
- `ui/js/lab.js`
- `tools/test_lab_render.cjs`
- `tools/lab_render_check.cjs`
- `tools/s35_freshness_runtime_check.cjs`

## Verification

- `tools/test_lab_display_payload.py`: 7 passed.
- `node tools/test_lab_render.cjs`: passed; status helper preserves existing Waiting/Blocked/Kept/Not-enough-evidence labels and adds the requested definition-needed label.
- `node tools/test_lab_ipo_cohort.cjs`: passed; existing Lab cohort/model and desktop selection checks remain green.
- `node --check ui/js/lab.js`, `tools/lab_render_check.cjs`, and `tools/s35_freshness_runtime_check.cjs`: passed.
- Queue JSON check: 85 rows; row 85 is a `study` with `definition_needed`; no signal/result data fields.
- The source-only packet was frozen for review before build clearance. The single cleared build and its protected-state comparison are recorded below. Executor did not run cold browser captures; root review remains pending.

## Current source hashes

SHA-256:

- `design/lab/queue.json`: `70E28110DCF27352FF97389AABC18EB4A4D8D08CDAFC94FABE4DCD1C2EC61AFA`
- `tools/lab_display_payload.py`: `F1905C3AE2E001AAB3E0D6CF5505A80CB508D906920A56C27E7A33CE64D5DBC0`
- `tools/test_lab_display_payload.py`: `32CC73C60C45CAEF3B9B3F24B9D887DACD483311F9F8244E9F74342A2973E416`
- `ui/js/lab.js`: `BCEB366C1F7B9DEA2D99FE83C16136312B50C30377EE7955EBA9A0167D2CA671`
- `tools/test_lab_render.cjs`: `0835BEF6EA545326F53118A45161FBBA2F4926ABAC85E216B60F5CA701052E6E`
- `tools/lab_render_check.cjs`: `3896525A24CD1A8B9D9E66BC328093F9E1390E075AF43DC52D3055CC2F0EB0B2`
- `tools/s35_freshness_runtime_check.cjs`: `8C917CF74081BA3FEF96BF31695DEB0FC89D39D00010ECEE05A9A36338A4BBAA`

## Execution record proposal (do not append until root review)

```json
{"attribution_id":"attr-satmaps-s43-hypothesis-registration-source-20261003-001","wave":"S43 round30","deliverable":"Source-attributed, untested 8-week pivot hypothesis registration in the existing Lab","role":"executor","scope":"Append one definition-needed study row and render its source/status/open requirements; no detector, result, signal, alert, or production promotion","files":["design/lab/queue.json","tools/lab_display_payload.py","tools/test_lab_display_payload.py","ui/js/lab.js","tools/test_lab_render.cjs","tools/lab_render_check.cjs","tools/s35_freshness_runtime_check.cjs","design/S43_HYPOTHESIS_REGISTRATION_SOURCE_RECEIPT_2026-10-03.md"],"status":"staging candidate built; root cold review pending","verification_status":"source tests and staging build passed; cold UI pending root review","completion_report":"design/S43_HYPOTHESIS_REGISTRATION_SOURCE_RECEIPT_2026-10-03.md","model":"exact-model-unavailable","host_tool":"Codex desktop","identity_basis":"unknown","notes_limitations":"Staging only; executor did not cold-capture or promote; no detector, signal, outcome, performance claim, or Telegram action; graph and work log remain root-owned."}
```

## Cleared staging build receipt

Preflight: all source hashes above matched, input was unchanged, target was absent, and no active SatMaps producer was found. The `SatMaps_Nightly` scheduled task was Ready for `2026-10-04 18:45 +05:30`, after this build window. The complete Python 3.14 runtime was used.

Command:

```powershell
C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe build_theme_matrix.py --file ../data/bhavcopy/sec_bhavdata_full_02102026.csv --out views/staging/s43_hypothesis_registration_20261003_luna01.html --no-history --no-persist
```

Exit code: `0`. Artifact: `views/staging/s43_hypothesis_registration_20261003_luna01.html`, 34,553,858 bytes, SHA-256 `6D98EAC7919F0422FFEBEBB8396A4B003B1F2280571E12D9C1DB82643368B9A7`. Builder session: `2026-10-01`, from `sec_bhavdata_full_02102026.csv`.

Warnings preserved, not treated as build errors: content-date cross-checks reported missing `CLOSE_PRICE` in comparison files and retained official bhavcopy files; IPO identity remains stale (10 days; all 199 rows provisional; one invalid price). Builder reported the IPO identity table write was suppressed by `--no-persist`. No other build error was emitted; exit was 0.

Critical protected SHA-256 values before → after were equal:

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
- Frozen input: `../data/bhavcopy/sec_bhavdata_full_02102026.csv`, `A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336`.

No full content hash pass was repeated across the 5.23 GB history corpus. Metadata-only inventory used sorted SatMaps-relative forward-slash path, byte length, and UTC modification time, tab-separated and LF-joined before SHA-256. Before = after: 367 files, 5,230,432,950 bytes, digest `458E02E6273BF2F9F2A859BFAD1B7309FA39CEE154F318D1AA59EFA401DCA287`. This proves metadata inventory equality for this build, not content-level equality.

The product sources stayed frozen during the build. No post-build browser capture was performed by this executor; root is reviewing the Lab registration in the built page at 1600/1280. No graph DONE, release promotion, or producer action is claimed here.
