JOB B — Presence engine (spec §2, §3, §4.5 items 1-2-4, §9.1). Read design/PRESENCE_ENGINE_SPEC_2026-10-28.md fully first; §9.1 wins where it refines §2.2.

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps (Windows).
- Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe
- Pytest: C:\Users\satta\AppData\Local\Programs\Python\Python314\Scripts\pytest.exe
- Run your tests: `pytest web/tools/test_presence.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_presB`

## Deliverables
1. `web/tools/presence.py` — new module, same shape/idiom as `web/tools/in_play.py` and `web/tools/features.py` (argparse `--session`, `--out`, `--no-write`, `main()`, `build(session=None, ...)` pure function injectable for tests). Writes `web/public/data/presence.json` per spec §3.2 plus `_meta` block like archetypes.json (`as_of`, `built_at`, `builder`, `sources`).
2. `web/tools/test_presence.py`.
3. Registry: register `presence_score`, `presence_exception_count` as UNTESTED / role display via `registry.register(entries)` (`web/tools/registry.py:194`); keep the existing entry format in `design/data/feature_registry.json`.

## Inputs (all already on disk nightly; also computable as-of for tests)
- Footprint strips: `web/public/data/footprint/<SYM>.json` → `strip[]` rows `{d, cls, dvz, tz, ls, svz, dcr, ret}` (60 sessions). For as-of computation use `footprint_build.run(upto=session, write=False, ...)` or `footprint.stock_footprint` — read `web/tools/footprint_build.py:117-197` to pick the cheapest correct path. Note Job A is adding class `HEAVY_DELIVERY_UP` to footprint.py concurrently: do NOT edit footprint.py; treat `HEAVY_DELIVERY_UP` like ACCUMULATION if you see it.
- Features: `web/public/data/features.json` (`stocks{sym: {...}}`), as-of via `features.build(session=..., write=False)` (`web/tools/features.py:689`). Fields: adrPct, volumeZ, pocketPivot, rs21, rs63, nr7, insideDay, coil3Adr, wickNoise, sas10Gates, ddr20Excess.
- Results calendar: `in_play.board_meetings(rows, cal)` (`web/tools/in_play.py:164-178`) → `{sym: {meetingDate, sessionsAhead, purpose, intimated}}`; announcements rows from `design/data/feeds/announcements.jsonl` (see how in_play loads them, `in_play.py:134-160, 377-460`). Also `in_play.json` → `rows[].catalysts[]` for today's filed catalysts and `eventsAhead[]`.
- Liquidity / anti-operator gates: reuse `top_movers_audit.py` gate helpers (median turnover, trades, BE/BZ, circuit count, wickNoise) — import, don't copy. Visibility floor ₹5 Cr MDVT (spec §2.2 hard rejects), NOT ₹20 Cr.
- Regime: `regime.compute_regime` as archetypes.py does (`archetypes.py:1292`).

## Score (spec §2.2 + §9.1) — all constants `# PROVISIONAL - untested`
- `exceptions`: list of flags true today: `dvz>=2`, `tz>=1.5`, `ls>=0.5`, `dcr>=0.85`, `volumeZ>=2`, `pocketPivot`, `ret>=1.5*adrPct`, `rs21>=90`, `nr7 or insideDay`, `coil3Adr<=1.1`. `exceptionCount = len`.
- `score = 0.5*exceptionCount/10 + 0.25*mean(clip(dvz,0,4)/4, clip(tz,0,4)/4) + 0.10*clip(ls,0,2)/2 + 0.15*g(dcr)` where g maps [0.4,0.9]→[0,1]. Plus `persist` (count of last 5 sessions with dvz>=1 and dcr>=0.55) as a field; `+0.05*persist/5` in score.
- `catalystWindow`: results board meeting in next 1-3 sessions → string as in §3.2 and `+0.15`; a catalyst filed today (from in_play rows) → `+0.10`. Boost, never veto.
- `stack`: the §2.2 confirmations present (pocketPivot, volumeZ>=2, >=2 cluster peers with dvz>=1 today via cluster_radar.json groups if cheap else omit and say so, bulk/block deal buy, insider/promoter buy, F&O OI build-up from in_play catalysts, rs21>=80).
- Hard rejects: BE/BZ, >=3 circuit-locked sessions in 60, MDVT < ₹5 Cr, wickNoise >= 0.78, class DISTRIBUTION today (still emitted with `tier: "NOISE"`, `chips: ["DISTRIBUTION"]`, no entry — MAHLOG fixture), corporate-action break if the helper exists.
- Tiers: PRESENT = score in top 2% of eligible universe (min 20, max 40 rows); BUILDING = persist>=3 and top 10%; IGNITED = PRESENT and ret >= 2*adrPct; else NOISE (not written to rows, only counted).
- Entry/stop per §3.3: `entry.level = high + 0.05` (buy-stop next session), `entry.alt = "next open"`, `stop.level = low of today` (if risk > 2.5*adrPct say `stop.note = "wide"`). Rows carry `evidence: "UNTESTED"`, `lane: "PRESENCE"`, `cell` = `f"{regime}|{tier}|{catalystWindowKey}|{liqTier}"`, `plain` = one sentence, layman, from the chips (e.g. "Big buyers were here Monday: delivery 3.4x normal, closed near the high. Results due tomorrow.").
- Output `counts` per tier, `hindcast: null` (Job C fills it later).

## Tests (must all pass)
1. Replay 2026-10-26 (spec §4.5-1, §9.3): `build(session='2026-10-26')` → PRESENT contains ACUTAAS and HILINFRA; catalyst-window rows contain ACUTAAS, BBL, ONESOURCE; MAHLOG present with DISTRIBUTION chip and no entry; DRREDDY and SSWL are PRESENT (they are the honest false positives). If as-of recomputation of features is too slow for a test (>60 s), accept a `features=` doc injection and use `design/missed_signals_2026-10-28/reconstructed_26_features.json` for this test; say which you did.
2. No look-ahead: compute 2026-10-26 with data capped at 26-Oct vs with 27-Oct appended → identical rows (same pattern as `test_features.py` no-lookahead tests).
3. Synthetic: hand-built strip + features → expected exceptionCount, score, tier, entry/stop.
4. Counts sane on 2026-10-27 real data: PRESENT 20-40; report the top 10 with scores.

## Hard rules
New files only, plus the registry entries. Do NOT edit footprint.py, features.py, in_play.py, top_movers_audit.py, refresh_all.py, web/src. No git. Never read .env. No network. No backtests / study runs. Nothing may produce ACT. Don't run refresh_all.

## Final reply (≤ 300 words)
Files; test names + counts; 26-Oct replay result (tier + score for the 7 fixtures); 27-Oct top-10; runtime of build(); which input path you used for as-of features; anything implausible or skipped.
