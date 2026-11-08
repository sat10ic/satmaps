# S43 queue-layout repair and luna03 staging build

Attribution-ID: attr-satmaps-luna-s43-queue-luna03-20261003-001

## Result

The expanded row 85 disclosure now spans the Lab queue columns as one box and wraps long source text. A local stylesheet-overlay preview of the preserved luna02 artifact passed the strengthened browser check at 1600px and 1280px: the card had one client rect, the disclosure text fit without vertical or horizontal clipping, keyboard open and pointer close/reopen worked, and there were no page errors. The preview did not rewrite luna02.

Changed files for this repair:

- `ui/css/lab.css` — expanded queue-card column spanning and wrapping.
- `tools/root_s43_cold_review.cjs` — optional CSS-overlay and screenshot-prefix arguments; default behavior remains unchanged.
- `design/RECEIPT_S43_QUEUE_REPAIR_LUNA03_20261003.md` — this receipt.

Preview images:

- `output/playwright/s43_queue_reflow_preview_20261003_luna-hypothesis-1280.png`
- `output/playwright/s43_queue_reflow_preview_20261003_luna-hypothesis-1600.png`
- Matching full-page captures use the same prefix and `-full-1280.png` / `-full-1600.png` suffixes.

## Staging build

After the root-cleared source freeze, the complete Python 3.12.10 runtime at the Python314 installation path ran exactly:

```text
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe build_theme_matrix.py --file ../data/bhavcopy/sec_bhavdata_full_02102026.csv --out views/staging/s43_hypothesis_registration_20261003_luna03.html --no-history --no-persist
```

Exit code: 0. The builder reported session `2026-10-01`, 2,934 traded stocks, 2,553 industry-mapped, 348 ETFs, and 33 unclassified. It wrote the unique luna03 staging artifact (34,555,591 bytes).

Artifact SHA-256: `744A3164CF826271424E12D8CBF997C06E5B120CA27DD7EC8429D4C1F5E0B9C7`.

Input SHA-256: `A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336`.

Frozen source SHA-256 after build: `ui/css/lab.css` `C1FF6881A67316997F9AB24CCD249784C3E97C3B75939E148655EC877215A13F`; `tools/root_s43_cold_review.cjs` `EEBB14FD828D08759C4B56FDDCE0C777B46528121B9E5060AF0BE60B8AAA0B3E`.

History metadata inventory after build: 367 files, 5,230,432,950 bytes, matching the known preflight count and byte total. No full history content hash was recomputed for this no-history presentation build. The scheduled `SatMaps_Nightly` task was Ready with its next run at 2026-10-04 18:45 local time; no matching builder/nightly producer process was present at preflight or after exit.

The build emitted existing content-date-collision warnings: cross-check files lacked `CLOSE_PRICE`, so the builder retained official bhavcopy files. It also reported the frozen IPO identity source as stale (10 days), with all 199 identities provisional; these warnings were preserved, not repaired.

Protected-file hashes captured after the build for root comparison:

- `design/data/ipo_identity_ingest_state.json`: `BEC5E8B8C35F05AF380BD1972AE3B08E4C4091DBBD4C80AA73411E6F217A2104`
- `design/data/ipo_identity.json`: `F1F3BC1CA9E250FBE53D5BF814893BC72258F662F4A4A82A9C8E3831F5045CC9`
- `design/data/track_record.json`: `AFC0C6699C0C201A8142F39A521EC5B6F186E1099435994E6ED339DA8FC06C1A`
- `design/data/track_record_gz.json`: `C80E336C712AC75A8EED0D53475DC4C3027B25D46EA3BBCBEEE646E1524A4DE3`
- `design/data/track_record_full.json`: `EE75B8081B7DEE1532C7D45EB780FD8507B05640613451EB0B4EDB5E3151D745`
- `design/data/focus_zone_log.jsonl`: `88A6C65863D6166CB9CC500B138EA77FF49B386BF0C1534D8D851F94E7CF78D7`

## Limits

The overlay preview proves the source CSS repair against luna02. Root independently cold-reviewed the newly built luna03 at 1600px and 1280px with no CSS overlay: the expanded card remained one fragment and readable, controls worked, and the eight compared payload fields matched luna01. Root also reran the affected S41 two-width and S42 six-case checks without errors. These results are root-reviewed source/candidate acceptance evidence, not a canonical promotion. No graph update or completion claim was made here.
