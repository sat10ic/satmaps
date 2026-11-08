# Bhavcopy and app-data refresh — 2026-11-04

Attribution-ID: attr-satmaps-parent-bhavcopy-refresh-20261104-001

## Status

In progress. The equity and index stores reach 2026-11-03; the canonical app refresh is running. This is not yet a claim that the app screens are current. Read the final verification section before relying on completion.

## Authorized scope and preserved work

The owner requested the latest bhavcopy update before further UI work. Desktop-only priority is recorded in `design/PE_UI_INTERLINK_SPEC_2026-11-01.md`; mobile navigation and hero repairs are parked outside the desktop gate. Terra's IPO contrast/group-keyboard edits are preserved but unaccepted. Luna's disclosure changes had not begun when paused.

The existing app refresh pipeline is used, with an explicit `--market-data-only` option to skip broker/token access, outbound notifications and companion journal imports. Manual positions and risk guard remain in their normal path, with the broker adapter forced off. Prior token metadata retains its original timestamp and is not newly verified. Existing no-model `advisor_analysis.py --prepare` remains preparation only.

## Inputs and store verification

- Expected completed NSE session: 2026-11-03, confirmed by the existing session calendar/clock policy. Local Nov3 bhavcopy already existed and was preserved.
- Fetched missing Nov2 bhavcopy through `tools/fetch_bhavcopy.py` from NSE's official archive. Raw session dates were checked in DATE1, not inferred from filenames.
- Nov2 raw3553 rows, eligible3379; Nov3 raw3548 rows, eligible3387. Both raw files have no duplicate symbol/series keys. Independent full eligible-row joins to the rebuilt store show zero unmatched rows and zero OHLC/volume differences.
- Canonical `chartforge/tools/build_bhavcopy_db.py --quiet` exited0: one equity year rebuilt, sixteen retained; equity/index maximum dates both2026-11-03. Its index refresh fetched the two new sessions; a future Nov4 close was not fabricated.

Evidence: `BHAVCOPY_STORE_REFRESH_2026-11-04.log`, `BHAVCOPY_RAW_STORE_CHECK_2026-11-04.json`, and `BHAVCOPY_REFRESH_BEFORE_2026-11-04.json`. The before manifest fingerprints current public app data and saved decisions.

## Canonical app command and preflight

`C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe web/tools/refresh_all.py --asof 2026-11-03 --force --market-data-only`

Log: `design/agent_briefs/BHAVCOPY_APP_REFRESH_2026-11-04.log`. Only one producer pipeline is running. The snapshot and data targets were resolved inside the intended `SatMaps/web` tree before the pipeline's recursive snapshot/rollback operations. A rollback snapshot was taken; no existing service or unrelated process was stopped.

Parent source review confirmed skipped broker/notification paths and the manual-only positions path. Independent focused verification of positions/nightly-order, refresh-W2 and companion tests passed80 tests. Terra separately reports131 passed/1skipped for its broader scoped tests in `TERRA_MARKET_DATA_REFRESH_MODE_2026-11-04.md`.

## Open verification

- Wait for app producers, stamps and post-commit Track Record rebuilding.
- Independently inspect actual output sessions, degradation reasons and raw-price agreement.
- Check preservation of previously saved/frozen decisions without inventing missing provenance.
- Reload fresh desktop screens and inspect their session/data state.
- Record actual changed files and append attribution when this slice completes.

Public feeds reported existing limitations including manual Earnings Pulse quality labels and some optional stale/missing sources. Their specific build consequences must be taken from the completed freshness record, rather than treating price freshness as proof that every auxiliary source is fresh.
