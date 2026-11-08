WAVE 4 — build from design/QUANT_EDGE_UPGRADE_SPEC.md, with the orchestrator's adjustments below. Read the spec first, then this file. Where they conflict, THIS FILE WINS.

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps (Windows).
- Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe
- Pytest: C:\Users\satta\AppData\Local\Programs\Python\Python314\Scripts\pytest.exe
- Run pytest with `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_w4_<job>`.

## Binding rules for all jobs

- Every new metric is UNTESTED. Use it for display and for rank tiers or chips ONLY. **Never as a hard gate.** Never change the PROVEN leader-pullback qualification or the ACT gating.
- Mark every constant `# PROVISIONAL - untested`. Register every new feature in design/data/feature_registry.json as UNTESTED, through web/tools/registry.py if it has a writer; otherwise append the entries yourself, keeping the existing format.
- **Past data only.** Add a no-lookahead test (appending future bars must not change today's values) and a hand-computed synthetic test per metric.
- Reuse existing loaders and helpers: regime.py Panel, bhav_store.rows (avg / trades / dq / last fields), adr.py, footprint.py zscore and classes, features.py. One implementation per metric: if something already exists (e.g. ER in snipes.efficiency), import it.
- **Never** run edge tests, backtests or study `--final`. The owner runs tests last.
- No git. Never read .env. No network.
- Don't run refresh_all.py end to end.
- Sanity-check every count on real data (session 2026-10-26), and say plainly if anything looks implausible.
- Final reply: at most 300 words. Give the files, exact test counts, real-run coverage and samples, implausibles, and assumptions.

## JOB A — Spec Part 2.2 + Part 6 + Part 3.1 metric

Files: web/tools/features.py, web/tools/footprint.py, web/tools/regime.py, and their tests. Another job owns theme_tells.py; another creates top_movers_audit.py.

- **sas10:** spec Part 2.2, all 4 gates. Output the gate count 0..4 plus the per-gate booleans.
- **clenowSlopeR2:** spec 6.1.
- **fip63, smoothUpShare and top3Concentration:** spec 6.2.
- **max20Adr and ivol20:** spec 6.3. The market factor is the regime equal-weight median return.
- **rsi2, consecDown and bandyLimitPrice:** spec 6.4.
- **stockEr15 in features, marketEr15 in regime.py:** spec 3.1. Market ER is computed on the regime's idx series; if a cumulative index level is needed, build it from idx returns. Emit marketEr15 plus a chopState label: TRENDING ≥ 0.35, CHOP < 0.22, MIXED otherwise. **Context only.** It must NOT change regime states, flush logic or anything snipes gates on.
- **F&O expiry-week delivery discount:** spec 2.3 row 2, in footprint.py. Inputs: the futures basis from tools/feeds fo_oi data, plus the expiry calendar if one exists in the repo; if no basis or price is available, skip it, report why, and do NOT invent data.
  - When the stock is F&O, it is expiry week (T-3..T0), ΔOI > 0 and basis > +0.6%, scale dvz by 0.5 for classification.
  - Expose a flag `arbDiscounted`.
  - Leave history files untouched unless footprint_build regenerates them normally.
- Regenerate features.json and report coverage for every new field, plus samples for ONEPOINT, SKYGOLD and SAMBHV.

## JOB B — Spec Part 5.1 items 1–2 (theme ignition)

Files: web/tools/theme_tells.py and its tests only.

- **themeLsBreadth:** spec 5.1(1). Needs per-member DCR, LS and dvz for the day. Get them from footprint (import its functions or read the per-stock footprint files in web/public/data/footprint/). Emit `basketIgnition` when the value is ≥ 0.50 with N ≥ 5, plus a plain-English chip: "Basket ignition today: big buyers lifted most of this group's closes (1–3 day follow-through window)".
- **leaderFiredPeersCoiled:** spec 5.1(2). List the coiled peers as `coiledSympathyPeers`, with a plain reason for each.
- Spec 5.1(3) (follow-through gate) is NOT a gate. Keep followThroughRate as it is.
- **Replay:** report the dates of basketIgnition / coiled peers for Sugar, Dairy and PSU banks from 2026-09-01 to 2026-10-26. Do the tells come before the radar's EMERGING dates? Report honestly.
- Regenerate theme_tells.json.

## JOB C — Spec Part 4 (top movers + catalyst attribution + T-1 hindcast)

New files only: web/tools/top_movers_audit.py, web/tools/test_top_movers_audit.py, output web/public/data/top_movers_audit.json.

- **Anti-operator gates:** spec 4.1.
  - median turnover ≥ ₹10 Cr;
  - median trades ≥ 2,000 (PROVISIONAL);
  - exclude BE/BZ series;
  - exclude names with 3 or more circuit-locked sessions in the last 60;
  - wickNoise < 0.78 from features.
  - Rank by ret_adr; movers need ret ≥ 4% AND ret_adr ≥ 1.75.
- **Catalyst join:** spec 4.2, using the existing feeds in design/data/feeds/ (results, announcements, deals, insider, fo_oi), cluster_radar groups for THEME_WAVE, and footprint for UNANNOUNCED_INST_ACCUMULATION. Several catalysts are allowed per mover.
- **T-1 hindcast:** spec 4.3, all 5 buckets. "Present yesterday" must use YESTERDAY's outputs, not today's.
  - Today's json files are overwritten nightly, so add a small archive step: on each run, copy the day's snipes, archetypes and in_play candidate symbols into design/data/candidate_archive/<session>.json.
  - For past sessions with no archive, recompute T-1 membership where possible: snipes and archetypes have pure functions callable as-of a date. Otherwise mark the bucket UNKNOWN_NO_ARCHIVE. Never guess.
- **MISSED_NEAR_THRESHOLD:** log the gate name and the miss distance.
- Run it for 2026-10-26 and for the 10 prior sessions. Report:
  - movers per day;
  - the bucket distribution;
  - the 3 most common miss reasons;
  - samples.

  These are the facts the owner most needs ("what are we missing and why"), so be careful and honest.
- Not wired into refresh_all yet; the orchestrator wires it after review.
