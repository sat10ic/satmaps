JOB C — Presence hindcast + pipeline wiring (spec §3.1, §4.1, §4.5-3, §9.2e). Read design/PRESENCE_ENGINE_SPEC_2026-10-28.md §3, §4, §9 first, then web/tools/presence.py (Job B's module, already on disk) and its output web/public/data/presence.json.

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps (Windows).
- Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe
- Pytest: C:\Users\satta\AppData\Local\Programs\Python\Python314\Scripts\pytest.exe
- Run: `pytest web/tools/test_top_movers_audit.py web/tools/test_refresh_all*.py web/tools/test_presence*.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_presC` (grep for the actual refresh_all test file names first).

## 0. Actual presence.json field names (Job B's output, read it before coding)
Top level: `schema, session, status, regime, rows, windowRows, counts, hindcast (null now), params, notes, _meta`. Row: `s, tier (PRESENT|IGNITED|BUILDING; IGNITED rows have presentSet=true), presentSet, score, rank, parts, exceptions[], exceptionCount, chips[], footprintClass, retPct, adrPct, stackCount, direction, catalystKey (none|results_in_1..3|filed_today), liqTier, mdvtCr, lane, evidence, cell, entry{basis,level,alt}, stop{basis,level,note}, plain`. `windowRows[]` = every eligible name with results in 1-3 sessions (`s, sessionsAhead, ...`) — archive these too under `presenceWindow` (symbols + sessionsAhead). `counts.PRESENT` already includes IGNITED.

## 1. Archive (candidate_archive) — `web/tools/top_movers_audit.py`
The archive step (`design/data/candidate_archive/<session>.json`, written around `top_movers_audit.py:540-600`, grep `candidate_archive`) currently stores symbol lists for snipes / archetypes / in_play. Add key `presence`: list of `{s, tier, score, rank, exceptionCount, catalystWindow}` from presence.json (NOT just symbols — spec §9.2e: rank + status must be archived). Keep `all` as the union of symbols. If presence.json is missing or for another session, write `presence: null` and a `presenceNote`.

## 2. Hindcast buckets
- New bucket `PRESENCE_HIT` in the T-1 hindcast: mover present in yesterday's archive `presence` with tier in (PRESENT, IGNITED, BUILDING). Evaluate it BEFORE `CAUGHT_ON_T_MINUS_1` so a name in both is counted as PRESENCE_HIT and also flagged `alsoCaughtBy: [...]`.
- Split `OVERNIGHT_NEWS_SHOCK` into `OVERNIGHT_FILING` (filed after T-1 close, before T open) and `INTRADAY_FILING` (filed during T's session, timestamp from the feed row); keep the old name as an alias in the summary for backward compatibility (`OVERNIGHT_NEWS_SHOCK = OVERNIGHT_FILING + INTRADAY_FILING`).
- Inverse table per session: of yesterday's PRESENT+IGNITED rows, count `PRESENCE_HIT` (moved >= 1.75 ADR), `PRESENCE_MISS` (|ret| < 1 ADR), `PRESENCE_FALSE` (ret <= -1 ADR), `PRESENCE_OTHER`. Emit under `sessions[].presenceScore` and in `meta.summary.presence`.
- Write the same block back into `web/public/data/presence.json → hindcast` (read-modify-write; only the `hindcast` key) so the panel can show "yesterday's list: 6 of 31 moved, 9 fell". Keep `top_movers_audit.py` as the single writer of hindcast numbers.
- Precision = movers caught / rows shown; recall = movers caught / movers. Both in summary.

## 3. Wiring — `web/tools/refresh_all.py`
Add `('presence', 'presence.py', 'presence.json')` to `W2_WIRE_STEPS` AFTER theme_tells and features and after the W4c in_play step (presence reads features.json, in_play.json, footprint files, cluster_radar.json), and BEFORE build_setups/notify. Then the top_movers_audit step (if not already wired, wire it: `('top movers audit', 'top_movers_audit.py', 'top_movers_audit.json')` after presence, with `--sessions 2` for nightly speed; check how it is invoked today, grep refresh_all for top_movers). Update the existing ordering tests (`test_refresh_all*.py`) rather than weakening them. Non-fatal like the other W2-wire steps.

## 4. Tests
- Archive: a synthetic presence.json → archive file contains `presence` rows with rank/tier.
- Hindcast: synthetic T-1 archive with presence rows + synthetic T movers → PRESENCE_HIT / MISS / FALSE counts and precision/recall as hand-computed.
- Filing split: a mover with filing timestamp 12:50 on T → INTRADAY_FILING; 18:20 on T-1 → OVERNIGHT_FILING.
- Ordering: refresh_all step order test includes presence after features/theme_tells/in_play and before build_setups.
- Real run: `python web/tools/top_movers_audit.py --session 2026-10-27 --sessions 2` — report the PRESENCE_* counts for 27-Oct against the 26-Oct presence archive. NOTE: the 26-Oct archive currently has no `presence` key; Haiku is regenerating `presence.json` for 2026-10-26 and 2026-10-27 and re-archiving. If the key is absent when you test, say so and use your synthetic test; do not fabricate counts.

## Hard rules
Edit only: web/tools/top_movers_audit.py, web/tools/refresh_all.py, their tests. Do NOT edit presence.py (report needed changes instead), footprint.py, features.py, web/src. No git. Never read .env. No network. No refresh_all end-to-end run. No backtests.

## Final reply (≤ 300 words)
file:line per change; test names + counts; the 27-Oct PRESENCE_* numbers (or "archive key absent"); the exact new refresh_all step order; anything implausible.
