# S-32 replay session separation fix

Attribution-ID: attr-satmaps-s32-replay-session-separation-20261004-001

## Change

`make_staging_fixture.py` now builds the replay document through `build_replay_document` and explicitly retains the frozen end-of-day shortlist date (`2026-10-01`). Observation/source session remains `2026-10-02`. The adapter had rebuilt the frozen plan from the later source session, so the previous replay mislabeled the EOD snapshot as Oct 2.

Changed files:

- `tools/live_shortlist/make_staging_fixture.py`
- `tools/live_shortlist/test_adapter.py`

## Verification

- Regression-first: before the fix, `test_adapter.py` reported `19/20 PASS`; the new check failed because `build_replay_document` did not exist.
- After the fix: `Python314/python.exe tools/live_shortlist/test_adapter.py` → `20/20 PASS`.
- Generated `views/staging/s32_live_shortlist_replay_20261004_luna02.html` from the unchanged raw candidate and extracted its embedded payload: frozen plan sessions `2026-10-01`; source session `2026-10-02`; observation sessions `2026-10-02`; 2 frozen rows; 4 observations; `research_only`.
- Exact generation command: `C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe tools/live_shortlist/make_staging_fixture.py views/staging/s32_live_shortlist_20261004_luna01.html views/staging/s32_live_shortlist_replay_20261004_luna02.html` (exit code 0).
- The existing raw candidate was not rebuilt or modified. The failed replay sibling `luna01` is preserved.

## Artifacts and hashes

- Raw candidate `views/staging/s32_live_shortlist_20261004_luna01.html`: 35,069,611 bytes; SHA-256 `DF8481874838B8C2652358F8C3A2307480A5706A0463E41DF4A8010862CDD6BA`.
- Failed replay `views/staging/s32_live_shortlist_replay_20261004_luna01.html`: 35,030,111 bytes; SHA-256 `FBCC428C7604ADD6B2BAADF8FE07C891A272355D139A37A9B0608B521C4C008F`.
- Corrected replay `views/staging/s32_live_shortlist_replay_20261004_luna02.html`: 35,030,111 bytes; SHA-256 `4EB5B142DDACE3A62EA6BFEF97C3FCFB1DED3AC1DFF7AA5DFDA0F57DC9F26B89`.
- Source `make_staging_fixture.py`: SHA-256 `200CA632CC5C86298034A42662C5F1D62E00AF42CF31E5C381EA401265E33187`.
- Source `test_adapter.py`: SHA-256 `E7ACC90714A918C3C8FFB8173C6FBFA271FF6CADF6830A87934950AFCA759BBF`.
- Frozen input `../data/bhavcopy/sec_bhavdata_full_02102026.csv`: 401,205 bytes; SHA-256 `A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336`.

## Protected-state check

The canonical market artifact, Record V1/full/gzip files, IPO identity and ingest state, focus log, and launchers retain the pre-build hashes recorded in the S-32 build preflight. No canonical or protected file was written by this replay regeneration. Full history content was not rehashed in this bounded fixture-only repair.

## Limits

This verifies replay document/session labeling and fixture generation only. The new replay sibling has not yet passed the root cold-browser harness. No second product build, provider action, alert send, or canonical promotion was performed. Root owns the corresponding work-log entry and acceptance decision.
