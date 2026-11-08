# Canonical public-market-data refresh mode

Attribution-ID: attr-satmaps-terra-market-data-refresh-mode-20261104-001

Model: gpt-6.1-terra; host: Codex desktop subagent; identity basis: host_verified by parent dispatch. Parent owns source validation, the single pipeline run, acceptance and ledger.

## Contract

`C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe web/tools/refresh_all.py --asof 2026-11-03 --force --market-data-only` from SatMaps runs the existing canonical refresh ordering, public feeds, producers, snapshot/rollback, stamps and downstream research outputs. The mode skips the Dhan token check, forces `copilot.run(..., dhan='off')`, leaves manual position reading and the risk-lock guard active, skips outbound notifications, and skips companion journal import while retaining companion bundle generation. The token, notification and journal skips are recorded as named BLOCKED steps; position freshness explicitly states the broker is disabled and manual positions only. Existing default invocation preserves its behavior. `advisor_analysis.py --prepare` builds a pending request only; no model is called.

Source inspection: `positions.load_positions_with_status` handles `dhan='off'` before creating `DhanAdapter`; `copilot.run` passes that mode to positions and invokes the risk governor with its already loaded positions. `cluster_radar.py` calls notify only when passed `--notify`, which this pipeline does not pass. `companion.write_bundle` builds/writes the generated bundle separately from `import_journal` and its manual position/trade mutations. No actual credentials, broker endpoints or journal contents were read for this review.

## Verification

`C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe -m pytest -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_terra_public_refresh web/tools/test_positions_nightly_order.py web/tools/test_companion.py web/tools/test_refresh_w2.py web/tools/test_feed_alert_hygiene.py` returned **131 passed, 1 skipped in 19.46s**. Tests exercise both main branches with mocked side effects, real copilot in a temporary workspace with a fake previously valid token and a forbidden Dhan adapter, continued risk guard invocation, and a forbidden journal import with bundle retained. Default broker and notification wiring remains covered. No live broker/model calls, user notifications or full refresh were run by the executor.

## Changed files and limits

- `web/tools/refresh_all.py`
- `web/tools/test_refresh_w2.py`
- `web/tools/test_positions_nightly_order.py`
- `web/tools/test_companion.py`
- This report.

`stamps.write_freshness` retains the pre-existing `sources.dhanToken` metadata and its original status/time. This mode does not check or refresh that historical token status; the new BLOCKED step and manual-only position reason distinguish the current run. Parent should evaluate that presentation before running. This is not proof every independent public producer or external service will succeed; a full production run, source coverage, actual data-session results and independent acceptance remain outstanding. Existing frozen decision history must not be overwritten or backfilled by inference.
