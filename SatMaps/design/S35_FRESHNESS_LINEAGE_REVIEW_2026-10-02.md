# S35 — Freshness lineage and release-selection review

Attribution-ID: attr-satmaps-s35-freshness-lineage-20261002-001

Status: executor evidence packet; independent root acceptance pending.

## Before

`run_live.py` selected `sorted(HERE.glob("market_map_*.html"), reverse=True)[0]`. Preview filenames could outrank a dated release, and file order did not establish payload freshness. The current staging candidate was not a launcher release and must not be promoted by this diagnostic.

The freshness test's real-file branch hard-coded an older expected Track Record endpoint. The on-disk record has since advanced from that fixture date, so the test failed despite matching the file's actual endpoint.

## Bounded changes

- `run_live.py` now considers only exact `market_map_YYYY-MM-DD.html` names whose embedded `DATA.session` matches the filename; it compares these with `market_map.html` by embedded session, prefers stable only on equal dates, and ignores preview/staging names. If a candidate is unreadable or mismatched, it is not selected. This is selector logic only; `main()` and live-server startup were not executed.
- `tools/test_run_live_selection.py` exercises preview exclusion, content/name mismatch, corrupt candidates, stable tie behavior, no usable candidate, and the staged candidate's embedded date.
- `tools/check_track_freshness.py` now derives real-file expectations from the parsed Track Record endpoint instead of a stale fixed date. Synthetic old/fresh/unknown cases remain separate.

## Source-to-payload reconciliation

| Surface | Source / endpoint | Candidate payload or visible surface | Result |
|---|---|---|---|
| Current session | `../data/bhavcopy/sec_bhavdata_full_01102026.csv`; SHA-256 `a59ef1a612abd664c4d002b2819c8e4e6764ad6bb8923764b3070bed2d10e336`; `DATE1=01-Oct-2026` | `DATA.session=2026-10-01`; `DATA.source=data/bhavcopy/sec_bhavdata_full_01102026.csv` | Exact session match. NSE's 2026 equities holiday list identifies 02-Oct-2026 as Mahatma Gandhi Jayanti, so 01-Oct is the expected latest session for the build date. Source: [NSE Market Timings & Holidays](https://www.nseindia.com/resources/exchange-communication-holidays?apiversion=v2). |
| Universe / prices | CSV: 3,534 records total; 2,934 usable EQ/BE/BZ rows, 2,934 unique symbols, no duplicate symbols or invalid/nonpositive close/previous-close values | `rows=2,586` + `etfRows=348` = 2,934; `mapped=2,553`, `unmapped=33`, `traded=2,934` | Independent Python CSV + payload JSON comparison found 0 missing, 0 extra, 0 duplicate payload symbols, and 0 close-price mismatches across the 2,934-symbol union. This is the builder's canonical EQ/BE/BZ universe plus ETF rows, not all exchange listings. |
| Session history / breadth | `build_theme_matrix.session_files(8)` returned 2026-09-22 through 2026-10-01 | `sessionDates` ends 2026-10-01; Breadth has 253 sessions and `breadth.dates[-1]=2026-10-01`; `mbiDays` has 60 values and ends 2026-10-01 | Source helper and payload endpoints agree. No separate authoritative session calendar is embedded in the payload. NSE holiday source was checked for the current 02-Oct boundary; this does not classify every historical gap. |
| Matrix / map | Same source and build session | A real visible Map-tab click rendered the 2026-10-01 map; payload has 2,586 map rows and 185 sub-industry themes | Cold view loaded at 1600×1000, document width 1600, no page/console errors or failed requests. |
| Track Record | `design/data/track_record.json`: `session_end=2026-09-22`; packed wrapper generated 2026-09-22 | Real Record-tab click rendered 209 table rows and the warning “Track record ends 2026-09-22 — 7 sessions behind this build.” | Record is stale while Breadth/Matrix are current. No Record refresh or recomputation was run. |
| IPO Radar / identity | Radar is joined to the current Oct-01 map; identity CSV is `design/data/ipo_in_year_2026-09-23.csv`, SHA-256 `bc19109e6f595c266b0350ad1cef78c679d92492e32f0a272f42d00156e20ee4`, own `sourceAsOf=2026-09-21`, `stale=true`; download/fetch time is unknown. Local ingest time `2026-10-02T12:46:29` is not source acquisition time. | A real Setups → New listings tab click showed session Oct-01, Mainboard 13 (3 rows displayed), SME Watch-only 0, “No fresh IPO ready to watch tonight,” and 658 suppressed. | Current Radar session does not make the older identity source fresh. No IPO identity fetch/refresh was performed. |

`session_files(8)` emitted a same-content-date collision warning for 2026-09-11: the alternate file lacked `CLOSE_PRICE` for its OHLC cross-check, and the helper retained `sec_bhavdata_full_11092026.csv`. The direct Oct-01 source-name check found one matching file. This packet does not claim a full-corpus duplicate-session audit; the warning is retained for follow-up.

The cold payload also preserves per-symbol warm-up gaps: `c63` is populated for 2,324/2,586 map rows and `c126` for 2,179/2,586. These are null/missing history values, not zero-filled returns; this packet does not independently classify each missing value's cause.

## Launcher state

`select_market_map()` currently returns the existing root release `market_map_2026-09-28.html`, whose embedded session is 2026-09-28. The cold-checked Oct-01 candidate is `views/staging/market_map_pc_usable_consolidated_20261002.html`, SHA-256 `1b65d34c6a06b63e1116027a08d88cc1795c002ef3845cf26c1ab9ecc9108db8`. It remains staging-only; the launcher was not run, no live server was started, and no artifact was promoted or published. Therefore the selector bug is corrected, but the current release still predates the staging candidate. S25/S26 own refresh, supervised scheduling, recomputation, and release.

## Verification and captures

- `python tools/test_run_live_selection.py -v` — 5/5 passed.
- `python tools/check_track_freshness.py` — 22/22 passed.
- `python tools/test_spec_loop_stall.py -v` — 8/8 passed; live graph readback remains S35 RUNNING, round 17. The fixture's printed isolated `RECORD S-14e DONE` is not a canonical graph update.
- `python -m py_compile run_live.py tools/check_track_freshness.py` — passed.
- Cold interactive captures, all from the unchanged staging candidate: `views/audit/s35_freshness_cold_20261002_02/today-1600x1000.png`, `map-1600x1000.png`, `breadth-1600x1000.png`, `setups-1600x1000.png`, `new-listings-1600x1000.png`, `record-1600x1000.png`; route/data receipt `interactive-panels.json`, IPO receipt `new-listings.json`.
- Independent source/payload check used Python's stdlib CSV reader and `tools.sb_payload_extract.find_payload`; result: exact 2,934-symbol/close match as tabulated above.

## Limits / next acceptance

This packet does not refresh Track Record, surveillance, earnings, or IPO identity sources; it does not classify every missing historical date as a holiday; it does not establish that the staged artifact is the current released artifact; and it does not identify what an already-open user tab displays. No builder, daemon, release, or publication ran. Root must independently review these receipts before S35 is recorded.

## Selector acceptance-boundary correction (supersedes the selector paragraph above)

Root review found that content-date agreement is not an acceptance receipt: an unaccepted, newer date-named build could still displace an older accepted stable release. The first packet's selector description and 5-test count are preserved as the intermediate state, not the final selector contract.

The corrected launcher now selects `market_map.html` when its embedded session is parseable. If the stable path is absent or invalid, it may fall back only to the exact previously accepted `market_map_2026-09-28.html` with both the recorded embedded session and pinned SHA-256; no other dated or preview file can take over. The fallback is grounded in `design/PREFLIGHT_SPEC_COMPLETION_2026-09-29.md` §1 and `design/HANDOFF_SIGNAL_WAVE1_GLYPHS_2026-09-28.md` §22.6. This preserves the existing accepted root release while waiting for §14's accepted stable `market_map.html`; it does not promote the Oct-01 staging candidate.

Updated checks: `python tools/test_run_live_selection.py -v` — 6/6 passed, including stable path ahead of newer dated/preview files, exact legacy fallback, altered or wrong-session fallback rejection, corrupt stable with no unaccepted-date takeover, and the real root release hash/session. `python tools/check_track_freshness.py` remains 22/22; `python tools/test_spec_loop_stall.py -v` remains 8/8; py_compile passes. The isolated spec-loop test prints `RECORD S-14e DONE` for its temporary fixture; a separate live-graph readback still shows S-35 RUNNING, round 17.

Attribution-ID for this correction: `attr-satmaps-s35-accepted-release-selector-20261002-001`. Independent root review pending; no graph record, builder, daemon, release, or publication was run.

## Root independent raw-source reconciliation — prior candidate only

Attribution-ID: attr-satmaps-root-s35-raw-oracle-20261002-001

Root independently compared `../data/bhavcopy/sec_bhavdata_full_01102026.csv` to the existing `views/staging/market_map_pc_usable_consolidated_20261002.html`, not an as-yet-unbuilt corrected candidate. CSV SHA256 is `a59ef1a612abd664c4d002b2819c8e4e6764ad6bb8923764b3070bed2d10e336`. Python stdlib `csv.DictReader` stripped headers/values and filtered EQ/BE/BZ with positive previous close; a separate PowerShell `Import-Csv` route confirmed 3534 total records, 2934 eligible records and 2934 unique symbols. Payload extraction used `tools.sb_payload_extract.find_payload`, unpacking both `rows` and `etfRows` with their own `cols` and `data`. This yielded 2586 stock rows plus348 ETF rows, 2934 unique symbols, no missing/extra/duplicate symbols, and zero close-price mismatches (`px` versus `CLOSE_PRICE`).

Daily instrument-count semantics are important: Python `round(100*(close/previous_close-1),2)` and independent PowerShell `[Math]::Round(...,2)`/sorting both yield 649 advances,2243 declines,42 flat, median -1.26%. These match published regime fields; net is649-2243=-1594. Direct unrounded price comparisons instead yield651/2245/38, with the same net. Thus count labels must not imply exact-price direction or silently change rounding. The source fixture's +0.04% is an illustrative test input, not this build's actual median. Builder source derivation and independent raw oracle both establish -1.26% for this candidate.

Breadth ends2026-10-01; IPO identity sourceAsOf remains2026-09-21 with stale=true. Price/session agreement does not refresh IPO identity or Record. This is bounded source/payload verification, not current screen/runtime acceptance, a live NSE feed, complete historical-calendar validation, or a passed engine gate. The raw-data validation skills guided grain, exclusions, symbol conservation and separate rounded/unrounded definitions. Initial diagnostic commands used a wrong PowerShell header name and wrong payload price key; those failed checks were corrected and rerun, never counted as evidence. Re-run this reconciliation against the unique corrected candidate before acceptance.

## Root DEC062 source-boundary review

Attribution-ID: attr-satmaps-root-no-persist-review-20261002-001

Root independently reviewed `persist_state` propagation from CLI to identity loading, focus-log projection and IPO-table suppression, plus the history-write guard and incompatible rebuild rejection. PortablePython312 ran `tools/test_build_no_persist.py`:8/8 pass; `tools/test_spec_loop_stall.py`:8/8 pass; `node tools/test_freshness_readouts.cjs` passes actual IPO-strip cases. Argparse's expected error for the incompatible flags is a tested refusal, not a failing build. Existing/missing focus and ingest-state fixtures remain unchanged in dry-run, default persistence is separately exercised. IPO emits `identityTableWrite.status=not_written`, not a fabricated persisted path; focus header is explicitly an in-memory projection.

Frozen builder SHA256: `7534C579E96B9F8417873D62829A3B6C4BB1F56DF9DE2856CD1A314D259E2661`. Current manifest is `views/audit/s35_freshness_source_20261002_01/input-manifest-no-persist-frozen.json`, SHA256 `13C35BD3936368F4D4620721852DDA0569315F2F2CDFF8759E8870B5BCCC2D62`; earlier `input-manifest-frozen.json` remains a separate historical preflight with SHA78B016…848E. Root confirmed both exact filenames/hashes rather than accepting the ambiguous update. No matching builder was active when dispatch was authorized.

Source-boundary acceptance authorizes the same sole Luna's ONE unique unaccepted cold staging build with `--no-persist --no-history`, newest store session, no prior-artifact overwrite or release promotion. All protected state/history bytes and absent paths must remain unchanged. New runtime screenshots/interactions, full current numerical/core-field parity and corrected source freshness acceptance remain pending; these unit checks do not mark S35DONE or accept the external aesthetic patch.

## Root cold-candidate bounded review — 4767E8

Attribution-ID: attr-satmaps-root-s35-cold-review-20261002-001

Candidate `views/staging/market_map_s35_no_persist_20261002.html` has SHA256 `4767E8AC6007D5635DBDF8704914BE6C1849319E47B12089062C32C10F299618`. Root independently checked the253session/829other-input manifest against actual files: no missing or changed recorded inputs; all seven protected-state targets retain their hashes or recorded absence. The executor reports no new/missing files in canonical data/history; root's independent check here covers recorded paths, not a separately saved full pre-build directory inventory.

Root independently extracted both this and the prior1B65candidate: full rows,ETF rows,themes,breadth,regime andIPO radar compare exactly. Gzip/base64 candle bytes differ as containers, but decompressed candle bytes compare exactly. Focus differs only inheader(writeSuppressed); IPO identity differs only iningestedAt andexplicitidentityTableWrite. These differences are expected provenance/projection changes, not refreshed identity content.

Whole-payload equality FAILS:37analogsymbol values differ. Sorting each analog's setup-tag list removes35differences, but two selected tag sets still differ: KREBSBIO's MUKANDLTD/2026-09-23 analog substitutes BASE_ON_BASE forHVC_RECLAIM; SOLARA's ALIVUS/2026-09-23 analog substitutes BASE_ON_BASE forMA_PULLBACK. Distances,forward returns,RS andrvol remain unchanged in these examples. This is the previously diagnosed unordered-intersection/truncation defect, not harmless tag order. Existing S25/S26/S21 corrective ownership remains; no whole-payload/math-preservation acceptance inferred.

Root viewed actual1600×1000 screenshots in `views/audit/s35_runtime_stable_20261002_luna02/`: Today has visible net-1594; IPO clearly discloses source2026-09-21,stale versus build2026-10-01,fetch-time unknown; Record clearly ends2026-09-22 with7-session stale warning; DataHealth separately shows source ages; Lab remains engine-not-safe/provisional; KMCSHIL opens a clean drawer with withheld entry/size. These are actual product images, not preview substitutes. Root reviewed the harness's visible locator navigation; executor reports no pageerrors/failedrequests, but root has not independently rerun browser interaction (prior in-app file-navigation policy limitation remains). Map/Breadth current runtime receipts and saved interaction JSON remain requested.

Hidden DOM is not visible acceptance: correctedDirection median/count rows under `#band-tape` have zero rectangles, so-1.26% and649/2243 are not shown in these screenshots. Do not unhide the obsolete whole band merely to satisfy a probe. The IPO rows also visibly clip secondary text and mini-chart labels; this is unresolved product readability, carried toIPO/current-reference work, not certified by the external aesthetic receipt. No S35DONE or release promotion. Same soleLuna resumed with Map/Breadth packet completion and safe S25refresh/scoring preflight while root reviews; no duplicate builder.

## Root resumed source/runtime review — 2026-10-02

Attribution-ID: attr-satmaps-root-resume-source-review-20261002-001

Root independently reran the analog hash-seed regression (1/1), picker/stall tests (8/8), accepted-release selector tests (9/9), no-persist tests (8/8) and freshness source/render fixtures (pass). The temporary `RECORD S-14e DONE` printed by stall tests is a fixture, not live graph progress. Builder hash at analog review was `477686D4822DB6A8537AD828761129438D5E285084EA1073675508026C333EB1`; helper/test review does not establish rebuilt artifact parity.

Source inspection confirms `_ordered_matching_setups` sorts the same set intersection. Both eligibility and emitted first-two tags use it; scored distance, candidate ordering and output return fields in the reviewed path are unchanged. Additional empty/single/multi-overlap and actual caller coverage were requested from the same Luna. No new build is authorized by this source check.

Root now viewed actual `map.png` and `breadth.png` in `views/audit/s35_map_breadth_20261002_luna02/`. Breadth visibly selects 2026-10-01 and shows current MBI history, including honest missing NH/NL values on older sessions. Map shows the current market state. Saved runtime receipt has empty page-error and failed-request arrays; its hidden Direction booleans remain false. This is independently reviewed image/source evidence, not a root browser rerun or whole-screen parity approval. Direction visibility and IPO clipping remain open.

Root identified an S25 admission defect before producer execution: `published_files` in `tools/build_track_record.py:1383` uses `root.glob("market_map_*.html")`, admitting preview filenames as published inputs. Independent directory inspection found seven exact dated files (Sep16/18/21/22/23/25/28) and six matching preview files. The cleanup manifest retains the dated files; the root is not empty. A normal root refresh could turn a preview session into a published Record day. Same Luna was instructed to repair/test exact dated-name and payload-session admission, then propose a bounded isolated output command and input manifest. No Record refresh or canonical write has run. Staging Oct1 remains unaccepted, not a published-history source.

User explicitly resumed continuous work. Root is reviewing and same Luna is coding; no duplicate writer/build, graph DONE, stable promotion or external-data BLOCKED inference.

## Root Record admission source boundary and isolated-run authorization

Attribution-ID: attr-satmaps-root-record-admission-review-20261002-001

Root independently extracted the thirteen root matching HTML payloads: seven canonical dated filenames match their embedded sessions through Sep28; six previews include Sep29 and three Oct1 payloads. Thus the old broad glob could introduce preview-only published days. Current admission producer hash `991D5E77A05C640035A698A70FE1A91FDA6D80EEF2CF8B1485E8E0355223DBD3` and test hash `40D75F72E8D3FFE47C205F6D41CDD664AA0C16700A737D85BEE771A12479E0D2` independently match the frozen packet. Root inspected exact canonical filename/calendar validation, is_file filtering, payload-session equality, unsupported/error disclosure, first-source duplicate handling and sorted days. These are accepted source-boundary repairs, not full Record acceptance.

Root reran `tools/test_track_record.py` using bundled Python: 187/191 pass. Four red checks remain: fixed snapshot count/end expectations, history-date census expectations, old published regression constants, and stored history versus current snapshot census. Packed/v1 published regression remains 0 mismatches; the full-precision packed size budget remains OPEN (2,876,362 gzip bytes versus 1,200,000). Root does not certify these four failures harmless or update constants without source reconciliation.

Independent raw MEESHO oracle: canonical EQ Sep22 close 240.19; Sep23 close/high/low 236.37/244.37/230.94. Both Python CSV and PowerShell Import-Csv arithmetic produce h1 fraction mv=-0.0159, mfe=+0.0174, mae=-0.0385, elapsed=1/open=false. Old canonical Record has this Sep22 EP entry with null horizons/elapsed0. New isolated output must match the matured horizon; a changed session_end alone is not proof of rescoring. Raw files resolve under parent repository `../data/bhavcopy`, not SatMaps/data/bhavcopy.

Same sole Luna authorized ONE isolated Record producer with explicit output paths under `views/audit/s25_refresh_20261002_luna01/` (or a disclosed unique successor if collision), pinned generated_at2026-10-02T14:35:38Z, admitted historical sources only, and before/after source/protected-state hashes. No canonical Record copy, release promotion or market-map build is authorized here. Producer output/reconstruction fidelity/numerical acceptance still pending. Direction and analog caller fixtures continue under same writer; no graph DONE.
