JOB H (Haiku, mechanical) — re-emit footprint strips with the new class, build presence.json for 26 and 27 Oct, archive.

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps (Windows). Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe. Run every command from the repo root. Do NOT edit any .py file. No git. Never read .env. No network. Do not run refresh_all.py, build_ep.py, notify.py or build_theme_matrix.py.

Steps, in order; stop and report if any step fails:
1. `python web/tools/footprint_build.py --upto 2026-10-27` (regenerates web/public/data/footprint/*.json with the new HEAVY_DELIVERY_UP class). Record wall time and the number of files written (count *.json in web/public/data/footprint before and after).
2. Verify: `python -c "import json;d=json.load(open('web/public/data/footprint/HILINFRA.json'));print([r for r in d['strip'] if r['d']=='2026-10-26'])"` must show `cls` = `HEAVY_DELIVERY_UP`. Also count classes across all files for session 2026-10-26 and 2026-10-27 (one python one-liner; print a dict of class → count for each date).
3. `python web/tools/presence.py --session 2026-10-26 --out design/data/presence_archive/presence_2026-10-26.json` then `python web/tools/presence.py --session 2026-10-27` (default out = web/public/data/presence.json). Record wall time for each and the `counts` block of each output.
4. Archive: `python web/tools/top_movers_audit.py --session 2026-10-27 --sessions 2` ONLY IF Job C has finished (the orchestrator will tell you); otherwise skip and say so.
5. Report (≤ 150 words): the counts from steps 1-3, the HILINFRA line from step 2, the class-count dicts, timings, and anything that failed. Do not interpret the results.
