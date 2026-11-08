# Resume note — Presence build + UI revamp + chop backtests (paused 2026-10-28 ~02:00 IST by owner)

## Done and verified by the orchestrator
- Job A: `footprint.py` class `HEAVY_DELIVERY_UP` (ret>0, ret_adr≥0.5, c≥o, dvz≥2, DCR≥0.55); consumers in_play / rs_quality / registry / cluster_radar; 3 web/src class maps; 32 footprint tests; HILINFRA 26-Oct real bar = HDU. Strips re-emitted for 1,536 stocks (final rule).
- Job B: `web/tools/presence.py` + `test_presence.py` (24 tests: 19 synthetic + 5 real-data). Opus review fixes applied (dates truncation, wickNoise None reject, score clamp, stack chips, weekday copy, no "ACT" string, hindcast carried across rebuilds). 26-Oct replay: ACUTAAS #1 PRESENT, HILINFRA #5 IGNITED, ONESOURCE BUILDING, MAHLOG negative row. Files: `web/public/data/presence.json` (27-Oct, built BEFORE the last field additions — regenerate), `design/data/presence_archive/presence_2026-10-26.json`.
- Job C: `top_movers_audit.py` archive `presence`/`presenceWindow` keys, PRESENCE_HIT/MISS/FALSE, INTRADAY_FILING vs OVERNIGHT_FILING, writes `presence.json.hindcast`; `refresh_all.py` order … presence → readings → build_setups → top movers audit (`--sessions 2`). 73 tests. Follow-up (fallback to `presence_archive/presence_<session>.json`, `--presence-path`, `presence.json` in `stamps.OUTPUTS`) was sent and MAY still be running when you resume — check its report first.
- Docs: `PRESENCE_ENGINE_SPEC_2026-10-28.md` (+§9), `UI_FINAL_VISION_AUDIT_2026-10-28.md` (binding), `UI_ATTENTION_REVAMP_2026-10-28.md` (Opus draft), `BACKTEST_PLAN_CHOP_2026-10-28.md`, screenshots `design/screenshots/live_audit_2026-10-28/`.
- Baseline suite before the build: 943 passed, 1 skipped. Full suite NOT re-run after C/W1 — do it on resume.

## Still running at pause (let them finish; read their hand-back reports, do not relaunch)
1. Wave-1 UI (Sonnet): COMMAND + Presence panel + attention.ts + kills + bug B2 — brief `presence_W1_command_ui.md`, screenshots expected in `design/agent_briefs/shots_w1/`.
2. Phase 1 candidate-setups study (Sonnet): `tools/testlab/study_candidates.py` → `design/CANDIDATE_SETUPS_STUDY_2026-10-28.md`, `design/data/candidate_setups/results.json`.
3. Job C follow-up (Sonnet) — see above.

## On resume, in order
1. Read the three reports above. Verify: `tsc --noEmit`; open `localhost:5197` COMMAND and screenshot (1600×1000) — compare to UI_FINAL_VISION_AUDIT §4 wave-1 done-test; Opus review of the W1 diff.
2. Haiku: `python web/tools/presence.py --session 2026-10-27` (regenerates with meetingDate/intimated/rawScore), then `python web/tools/top_movers_audit.py --session 2026-10-27 --sessions 2` (writes archive presence rows + hindcast) — needs C's fallback for the 26-Oct archive.
3. Full suite (`pytest web/tools tools/feeds/test_feeds.py tools/testlab tools/test_dhan_token.py tools/test_fetch_bhavcopy_format.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_resume`), expect ≥ 943 + new.
4. Read the Phase 1 study; decide lanes; brief Phase 2 (`BACKTEST_PLAN_CHOP` §2).
5. Work log entries for W1 / C / study; TASKS.md update; then ask the owner about a checkpoint commit (nothing committed since 4b86611ee).

## Owner decisions open
Shorts lane (measure vs build); Dhan re-auth (unblocks intraday Phase 4); approve blue-for-ACT-only and the SETUPS inversion (UI_FINAL_VISION_AUDIT §2 items 1, 6) if not already.

## Update 2026-10-28 ~10:40 IST (paused again by owner; nothing running)
- Wave 1 COMMAND DONE + verified by orchestrator: tsc clean, vitest 53/53, live 1600×1000 no scroll, att3 3 / att2 5, no "Buy now", Presence calls = WATCH (buy-stop in hover with the −0.07R study figure), header "yesterday's list: 4/29 moved ≥1.75 ADR, 1 fell · caught 5 of 22 big movers (replay)", 0 console errors. Opus review fix pass (12 items) applied.
- Full suite 1,038 passed / 1 skipped. 26-Oct archive backfilled (labelled replay); first live hindcast = tonight's 28-Oct run.
- Chop study Phase 1 DONE: only WASHOUT_RSI2 (Connors RSI2 + Bandy limit, close>SMA5 exit) shows robust lift (+0.164R, n 1,085); Presence buy-stop entry loses (−0.07R). Report design/CANDIDATE_SETUPS_STUDY_2026-10-28.md.
- Next on resume: (1) WASHOUT watch lane + forward ledger; (2) backfill results feed Dec-2025→Jun-2026 (EP/dEP tests starved); (3) wave 2 UI (SETUPS inversion, TODAY, RADAR, MAP, drawer C1/C5); (4) Phase 2 ranking study; (5) TASKS.md + checkpoint commit ask. Open: MARKET gauge "typical" still old series; attLevel ignores stackCount.

## Update 2026-10-31 evening
The single controlling plan is now `design/SATMAPS_MASTER_REBUILD_PLAN_2026-10-31.md` (consolidates EGE v2, Presence, UI/UX, backtest plans, reconciliation, research wave). Read it first on resume; this file is history.
