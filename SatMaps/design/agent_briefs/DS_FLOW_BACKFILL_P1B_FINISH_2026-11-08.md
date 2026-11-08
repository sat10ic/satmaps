# DS_FLOW_BACKFILL_P1B — finish FLOW-P1 (gaps from the 8 Nov review)

Repository: `C:/Users/satta/Downloads/koreanguy/SatMaps` (Windows). Python: `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`.
Parent brief (read first, it has the rules and the wireframe): `design/agent_briefs/DS_FLOW_BACKFILL_P1_2026-11-08.md`.
Review that produced this list: see section "Ledger" below. Work yourself; do not ask questions; if an item is impossible, do every other item and state exactly what was not done and why.

## Hard constraints (unchanged from the parent brief)
- Never open, print, copy or log any `.env`, token, cookie, credential or auth file. Never enter credentials anywhere. No CAPTCHA bypass.
- HTTP only through the polite, serial pattern already used by `tools/feeds/nse_http.py` (headers, delays, retries). One request at a time.
- Keep every command under 500 MB RAM and under 10 minutes; a research study holds the price panel in another process. Use `tools/research/flow/bounded.py` for pytest and feed runs as the parent did.
- Do not kill, stop or restart any process you did not start. A participant-OI writer (`tools.feeds.participant_oi_backfill`) may still be running; wait for its cursor file to stop changing before you resume it.
- Do not delete, rename or merge any screen, panel, tile or file. Do not use the blue ACT colour anywhere in the panel. Do not change any rule, sizing or ranking. Studies are not vetoes: never write CONTRADICTED or REJECTED; allowed verdict words are PROMISING-IN-STATE, WEAK-IN-STATE, UNPROVEN, INSUFFICIENT-N.
- No `git commit`, no `git push`, no `git add`.
- No invented numbers. Every number in a report or payload traces to a file; every threshold you introduce goes into `design/data/feature_registry.json` as UNTESTED with its provenance, never as a silent default.

## Ledger from the review (8 Nov 10:45 IST snapshot)
| # | item | status | evidence |
|---|---|---|---|
| 1 | Participant OI 2012→present | PARTIAL | `design/data/feeds/participant_oi.jsonl` 2012-2024 complete (~245 dates/yr); 2025 had 139 dates and the writer was still filling it; meta lists 13 invalid dates |
| 2 | FII/DII cash daily 2010→present, official archive, URL per row | MISSING | `fiidii_cash.jsonl` 8 rows / 4 dates (current API snapshot only); `fiidii_cash_backfill.meta.json` status PARTIAL, "NSE cash historical daily archive not yet validated" |
| 2b | NSDL FPI separate as fpi_net_cr | DONE | 4,059 rows 2010-01-04 → 2026-11-06 |
| 3 | nse_cash_turnover | DONE | 4,047 sessions |
| 4 | India 10Y | PARTIAL | index points only, yields NOT-COVERED (acceptable, keep the reason) |
| 6 | Streak study | PARTIAL | 90 cells all INSUFFICIENT-N because item 2 is missing; md has no HAC t / q / N / markers |
| 8b | FlowPanel.tsx vs wireframe | PARTIAL | FII/DII 20-day bars show NOT-COVERED; payload gives one session per side while the heading says 20 sessions; cap-tier strip is one sentence, no strip |
| 9 | nightly step wired | unverified | `web/tools/refresh_all.py:317` |
| T | existing suites green | NO | shards failed: `7_test_breadth_regime` (4), `31_test_lab_provenance` (1), `35_test_market_state_history` (1), `47_test_regime_dynamics` (1 + ArrowMemoryError), `66_test_zz_real_data_untouched` (1, caused by the live OI writer), `43_test_presence` and `56_test_top_movers_audit` MemoryError, `17_test_decisions` interrupted |
| L | work-log line | MISSING | — |

## Tasks, in order
1. **FII/DII cash history 2010→present (the blocker).** Build `tools/feeds/fiidii_cash_backfill.py` (extend if it exists) against official, public sources only, tried in this order, each probe logged into `fiidii_cash_backfill.meta.json` with URL pattern, HTTP status, rows parsed, and a verdict:
   a. SEBI statistics pages for FPI/FII and DII daily trading activity (sebi.gov.in → Statistics). Archive pages list dates; each date has gross purchase / gross sales / net for equity. Parse equity cash only.
   b. NSE "FII/DII trading activity" historical report pages and any daily CSV under the NSE archives host used by `nse_http.py`.
   c. BSE market statistics FII/DII activity (official exchange; the BSE API endpoint, if one exists, must be discovered from the public page, not guessed).
   Each row: `date, category (FII|DII), buy_cr, sell_cr, net_cr, source_url, source_kind, published_at, content_hash`. Validation: pick 12 random dates spread over 2010-2026 and cross-check FII and DII net against a second source; rows that match within 1% are Certain, single-sourced rows are Unverified (store `confidence`). If no source yields a validated daily series for a year range, write NOT-COVERED for that range with the reason, and stop; do not fill from unofficial aggregators (moneycontrol, trendlyne, etc.).
   The current-day snapshot rows already in `fiidii_cash.jsonl` must stay; the backfill appends with the same key (date, category) and must not duplicate.
2. **Participant OI 2025 gaps and the 13 invalid dates.** Wait until `design/data/feeds/participant_oi_backfill.cursor.json` has not changed for 5 minutes, then run `tools.feeds.participant_oi_backfill` through `bounded.py` for the missing 2025 sessions (compare against `design/data/feeds/nse_cash_turnover.jsonl` sessions). Re-fetch the 13 invalid dates once; if still invalid, leave them listed with the reason.
3. **Streak study re-run** after item 1: `bounded.py tools.research.flow.flow_streak_study`. Then make `design/research/FLOW_STREAK_STUDY_2026-11-08.md` carry, per cell: N, mean forward ADR, HAC (Newey-West) t, BH q, verdict, and a Certain / Likely / Unverified marker on every claim. If cells remain INSUFFICIENT-N, say why (coverage) in one line each.
4. **Payload and panel data shape.** `web/tools/flow_panel_payload.py` (cash block near line 119): emit the last 20 sessions per side (`date, net_cr, z`) when coverage allows, else `NOT-COVERED` with reason. `web/src/views/market/FlowPanel.tsx`: render the 20 bars from that series; the heading must state the real number of sessions present. Add the cap-tier strip the wireframe calls for (three tiers, one small bar or chip each) instead of the single sentence. Fix the read copy near line 133 to "24.6% of foreign index-futures contracts are long" (or the live value), never "hold". Update `FlowPanel.test.tsx` for both shapes.
5. **The existing MARKET tile "FII CASH NET ₹… cr".** Find its source in `web/src/views/market/` (grep for `FII` and the payload key it reads). Do not remove it. Label it with its coverage ("today only, 1 session" or the real span) so it no longer contradicts the panel's NOT-COVERED. Record the file:line in your report.
6. **Type check.** Run `npx tsc --noEmit` from `web/` under the memory cap (use `NODE_OPTIONS=--max-old-space-size=1536` if needed) and save the full output to `design/agent_briefs/_flowp1b_tsc.txt`. Fix errors in files you touched; list any pre-existing errors.
7. **Existing suites.** After the OI writer has stopped and your changes are in, re-run the failing shards listed in the ledger through `tools/research/flow/run_python_suite.py` logic (one file at a time, basetemp under `design/agent_briefs/_pyt_flowp1b/`). Compare with the baseline `design/agent_briefs/_flowp1_pytest_before.txt`. Fix regressions caused by FLOW-P1 or by you. Pre-existing failures: list file, test, assertion; do not change their expectations.
8. **Screenshots.** Re-capture MARKET at 1600×1000 and 390×1000 on real data into `design/agent_briefs/_shots_flowp1b/` with the same bounded Chromium approach as the parent; also capture the mobile top-nav overlap seen in `_shots_flowp1/market_390x1000.png` and report whether it is pre-existing (do not fix global nav CSS unless the fix is one line and provably local).
9. **Records.** Append one line to `design/MODEL_WORK_LOG.jsonl` with id `attr-satmaps-flow-backfill-p1b-20261108-001`, your real model name, host tool, and an honest deliverable sentence (PARTIAL if partial). Append evidence text (not status changes) to nodes `AR_FLOW_BACKFILL` and `UX_P1_FLOW_PANEL` in `design/build_graph_v2.json` (the orchestrator sets statuses). Write your final report to `design/agent_briefs/_flowp1b_report.md`: per task DONE / PARTIAL / NOT DONE with file paths, row counts by year for FII/DII cash, test pass/fail lines verbatim, and the list of pre-existing failures.
