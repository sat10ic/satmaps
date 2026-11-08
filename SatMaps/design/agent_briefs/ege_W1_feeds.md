EGE WAVE 1 — official NSE flow feeds + results backfill. Plan: design/EDGE_GENERATION_ENGINE_PLAN_2026-10-31.md §B (flow data) and §I row W1. Read those first.

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps (Windows).
- Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe
- Pytest: ...\Scripts\pytest.exe, always `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_w1`
- Polite NSE client: `tools/feeds/nse_http.py` (≤1 req/s, 4 retries). Use it for every NSE call. Never bypass bot checks / CAPTCHAs; if an endpoint returns a challenge or 403, record it and stop on that feed.

## Scope (W1 only)
1. **Results feed backfill Dec-2025 → Jun-2026.** `design/data/feeds/ep_earnings_merged.jsonl` has no rows in that window (Certain). Board-meeting intimations start 2025-12-01. Find why: read `tools/feeds/results_nse.py`, `tools/feeds/announcements.py`, `design/data/feeds/results_backfill.jsonl` + `results_backfill.meta.json`, `results_nse.meta.json`. Backfill from NSE corporate announcements / financial-results filings (the same source family the feed already uses). Done = every month Oct-2025 → Oct-2026 has results rows; print a month-coverage table (rows, distinct symbols per month).
2. **Short-selling leg** in `tools/feeds/deals.py` (`KINDS` at :36 only requests bulk and block). Same endpoint, short-selling optionType — probe the live endpoint for the exact parameter value before coding. Store rows with kind `SHORT`, same schema conventions.
3. **New feeds** (each a module in `tools/feeds/`, same pattern as `deals.py` / `insider.py`: fetch → normalise → jsonl in `design/data/feeds/` → `<feed>.meta.json` with status/asof/row_count/lag/source_urls → registered in the feed registry):
   - `shareholding.py`: quarterly shareholding pattern per symbol — promoter, FPI, MF, insurance, other DII, public %, promoter pledge %, and QoQ deltas. Plan lists NSE `api/corporate-share-holdings-master` + per-filing XBRL as Unverified: probe, record the real endpoint. Backfill last 4 quarters for the liquid universe (symbols from `web/public/data/features.json` stocks keys).
   - `pledge.py`: NSE pledged-data (corporate-filings-pledged-data) — pledged % of promoter holding, depository column updated daily. Probe for a scriptable JSON/CSV; if none, say so and stop.
   - `sast.py`: SAST Reg 29 disclosures (acquirer, % before/after, mode, date). Probe the endpoint; last 12 months.
4. Tests: fixtures (saved small real responses, sanitised) + parser tests in `tools/feeds/test_feeds.py`; a no-network test path like the existing feeds. One real backfill run per feed.

## Hard rules
Edit only `tools/feeds/` and `design/data/feeds/` (+ the feed registry file wherever it lives under those). Another agent is editing `web/tools/` (snipe_ledger, registry, snipes, build_setups, profile.py) and `config/risk.json` right now — never touch them, nor `web/src`, `presence.py`, `refresh_all.py`. Never read `.env`. No git. Don't run `refresh_all.py`. Everything ingested is UNTESTED; no registry promotions. Append one record to `design/MODEL_WORK_LOG.jsonl` when done (real model signature).

## Final reply (≤ 300 words)
Per feed: endpoint verified (Certain) or not scriptable (and why), row counts, date coverage table (month or quarter), lag. File:line of changes. `pytest tools/feeds/test_feeds.py` count before/after. Gaps that remain.
