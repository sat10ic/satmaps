JOB A — footprint classifier cliff (Presence spec §5.1). Spec: design/PRESENCE_ENGINE_SPEC_2026-10-28.md (read §0, §5.1, §9.1 first).

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps (Windows).
- Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe
- Pytest: C:\Users\satta\AppData\Local\Programs\Python\Python314\Scripts\pytest.exe
- Run: `pytest web/tools/test_footprint.py web/tools/test_features.py web/tools/test_w5_integrity.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_presA`

## Bug (Certain)
`web/tools/footprint.py:187-189` — ACCUMULATION requires `ls >= 0`. HILINFRA 2026-10-26: ret +12.86%, dvz 3.69, tz 2.01, svz 3.42, DCR 0.66, LS -0.24 → classed QUIET. A +12.9% day on 3.7σ delivery cannot be "quiet".

## Change
1. In `_classify`, add class `HEAVY_DELIVERY_UP` evaluated AFTER ACCUMULATION and BEFORE ABSORPTION: `ret > 0 and dvz >= 2.0 and dcr >= 0.55` (any LS). Constants `HDU_DVZ, HDU_DCR = 2.0, 0.55  # PROVISIONAL - untested`. Add it to `CLASSES`. `class_reason` stays None.
2. Audit every consumer of the class string so nothing breaks or silently changes meaning. Known consumers (grep to confirm, there may be more): `snipes.py:420,798` (DISTRIBUTION only — must stay DISTRIBUTION only), `in_play.py:83,324,333,426,466-492` (ACCUMULATION → CLUSTER_ACCUM catalyst and footprint multiplier: decide and state whether HEAVY_DELIVERY_UP gets the ACCUMULATION multiplier — recommended YES, same x1.5, since it is accumulation with a sub-VWAP close), `copilot.py:701-702,771,903,999` (DISTRIBUTION), `cluster_radar.py:451-459` (`breadth_flags` acc/dist: count HEAVY_DELIVERY_UP as acc), `footprint.py:277-287,334,366` (sas10 gates / FX_DIST_SHARE), `theme_tells.py` (grep 'ACCUMULATION'), `web/src` (grep -rn "ACCUMULATION\|QUIET" web/src — list files; UI colour map for the new class is NOT your job, just report the files so the UI job can add it).
3. Tests in `web/tools/test_footprint.py`: (a) HILINFRA-shaped synthetic bar → HEAVY_DELIVERY_UP; (b) same bar with LS +0.3 → ACCUMULATION (precedence unchanged); (c) DISTRIBUTION bar unchanged; (d) consumer regression: a snipes/in_play unit test that a HEAVY_DELIVERY_UP row is not vetoed and gets the accumulation multiplier (if you chose YES in step 2).
4. Do NOT run `footprint_build.py` over the universe (Haiku re-emits strips after you). You MAY run it with `--no-write --upto 2026-10-26` on a handful of symbols if the module allows; otherwise skip.

## Hard rules
Edit only: web/tools/footprint.py, web/tools/test_footprint.py, and the minimal consumer lines you list in step 2 (+ their tests). No git. Never read .env. No network. Don't run refresh_all. No backtests. Mark constants PROVISIONAL.

## Final reply (≤ 250 words)
file:line per change; test names + counts (before/after); the consumer decision table (file:line → unchanged / now treats HEAVY_DELIVERY_UP as acc); the list of web/src files that map class strings; anything implausible.
