# S-32 staging build and replay receipt

Attribution-ID: attr-satmaps-s32-staging-build-replay-20261004-001

## Build

Exact command:

```text
C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe build_theme_matrix.py --file ../data/bhavcopy/sec_bhavdata_full_02102026.csv --out views/staging/s32_live_shortlist_20261004_luna01.html --no-history --no-persist
```

Exit code: `0`. This was the single cleared full build. Source stayed frozen through the build. It used the explicit frozen CSV; its content SHA-256 is `A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336` (401,205 bytes; DATE1/session shown as 2026-10-01).

Build warnings retained: duplicate content date `2025-04-08` was reported and skipped; one optional `usecols` request for `CLOSE_PRICE` did not match the input columns, and the builder continued using the official bhavcopy; IPO identity freshness reported file age 11 days and maximum listing-date age 10 days/stale. These source/freshness warnings were not changed or suppressed. The builder reported session `2026-10-01`, 2,934 traded stocks, 2,553 mapped stocks, 348 ETFs, and 33 unclassified.

Raw artifact: `views/staging/s32_live_shortlist_20261004_luna01.html`, 35,069,611 bytes, SHA-256 `DF8481874838B8C2652358F8C3A2307480A5706A0463E41DF4A8010862CDD6BA`.

## Replay sibling

The first replay sibling (`luna01`) is preserved as failed evidence. The fixture correction is described in `S32_REPLAY_SESSION_FIX_2026-10-04.md`, Attribution-ID `attr-satmaps-s32-replay-session-separation-20261004-001`.

Corrected replay: `views/staging/s32_live_shortlist_replay_20261004_luna02.html`, 35,030,111 bytes, SHA-256 `4EB5B142DDACE3A62EA6BFEF97C3FCFB1DED3AC1DFF7AA5DFDA0F57DC9F26B89`. Embedded data inspection confirms 2 frozen plans at source session `2026-10-01`, source and 4 observations at session `2026-10-02`, and `research_only` admissibility.

## Source and test hashes

- `build_theme_matrix.py`: `6EC7B436B540FA1B3816E5A50C5737F02A8D1B5512DBEA19DE4AD28D5DAB612A`
- `ui/html/shell.html`: `13A0A2B19E13A9807085A2438D6E7289E09D16005D732224D2169A9AD784EDAE`
- `ui/css/live_facet.css`: `3FAC51DF085A145F1D44EB4EC70B3213208FE92D8F12EAA2728EDB91303DE56F`
- `ui/js/live_facet.js`: `E7E5CB7D9316D681F50A16CEEFF5BD5966DBD87A30852021DF8992ABFF31599F`
- `tools/live_shortlist/analytics.py`: `1F8516112C87BD524B42D48824B36AEFFD91AEF98BC8120CAAF4021315DC06F5`
- `tools/live_shortlist/adapter.py`: `E7384591B5A4378C0F946E53350023B4F70ED1BE996EB4362212459B19790B64`
- `tools/live_shortlist/make_staging_fixture.py`: `200CA632CC5C86298034A42662C5F1D62E00AF42CF31E5C381EA401265E33187`
- `tools/live_shortlist/test_analytics.py`: `83FE15B8CF55D423EC966B8B01816336B01BC56BB97F7423B03757224CD9026E`
- `tools/live_shortlist/test_live_facet.cjs`: `33BC2260AE25E97982FEB0AC8A293FBA90371518319606C318804F41EB477381`
- `tools/live_shortlist/test_adapter.py`: `E7ACC90714A918C3C8FFB8173C6FBFA271FF6CADF6830A87934950AFCA759BBF`

## Verification and protected state

- Adapter suite: `20/20 PASS` after the replay-session regression. Analytics: `15/15 PASS`; facet DOM checks: `9/9 PASS`; Python syntax and JavaScript syntax checks passed.
- Root's current-source cold review of raw and corrected replay passed at 1600 and 1280: supported Radar route, disabled/research-only states, current source inclusion, EOD payload conservation, chronological checks, no page errors, and screenshots. Settled disabled captures: `output/playwright/s32-root-settled-disabled-1600.png` and `...-1280.png`; replay captures: `output/playwright/s32-root-settled-replay-1600.png` and `...-1280.png`. The earlier apparent disabled-text clipping was a screenshot display/crop artifact: settled DOM geometry places the complete text inside the facet at both widths; no product CSS change was made.
- Pre/post critical protected hashes match: canonical map `182F5AD612BB2187D1768CEF68CD3E1E5C7B0E3F87DA24DBE25A3F537E13E00D`; prior S-32 raw/replay `DA279D92F700FCA446BD2D6AC5FFCFE5BF8E940A7A3B982AB762774FC8C55E51` / `23920BA6B5C2E17E6439870E4A79761A178836BA03E7B5CB81A1CC38AE5B91B9`; Record V1/full/gzip `AFC0C6699C0C201A8142F39A521EC5B6F186E1099435994E6ED339DA8FC06C1A` / `EE75B8081B7DEE1532C7D45EB780FD8507B05640613451EB0B4EDB5E3151D745` / `C80E336C712AC75A8EED0D53475DC4C3027B25D46EA3BBCBEEE646E1524A4DE3`; IPO identity/ingest `F1F3BC1CA9E250FBE53D5BF814893BC72258F662F4A4A82A9C8E3831F5045CC9` / `BEC5E8B8C35F05AF380BD1972AE3B08E4C4091DBBD4C80AA73411E6F217A2104`; focus log `88A6C65863D6166CB9CC500B138EA77FF49B386BF0C1534D8D851F94E7CF78D7`; launchers `F57CA3628C6A088D0B67F642BD340530ECB099899D93EF21709E9E9BA01E0E75` / `7D1DEF7EB59859006F6779A6146FD395B2B6BD15D2599A4D82180B3B55D8A655`.
- History inventory was 367 files / 5,230,432,950 bytes in preflight. It was not fully content-hashed again; `--no-history` was used and no history writes were intended.

## Limits

These are staging and research-replay checks only. Provider and operational alert paths remain disabled. No canonical promotion or stable-release claim was made. Root owns the final graph/work-log update and node status.
