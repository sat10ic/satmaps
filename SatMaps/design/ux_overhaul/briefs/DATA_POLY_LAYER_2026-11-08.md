# Data layer for the polymorphic UI (un-parked 8 Nov 15:20) — graded funnel, DVWAP120 chip, L0–L7 backdrop, in-state labels

Owner, 8 Nov: "no input from the polymorphic direction at all… there's no sign of these in the 'new' UI." The screens cannot show graded scores, the state-vector backdrop or in-state verdicts because the payloads do not carry them. This brief builds that thin layer. It is product code on the nightly path.

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`; Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`; tests `python -m pytest web/tools -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_poly` (expect ≥ 1,038 green before you start; record the number). Rules: no git; never `.env`; never stop ports 8181/4173/5197/5198; keep commands under 600 MB RAM; nothing here may change a call's status, size or ranking of the live lanes (shadow + context only); no constants without a `feature_registry.json` entry (`status: "UNTESTED"`, `source`, `fit_hook: null`); never default a number when a feed is missing (emit `null` + `not_covered` reason); work yourself; report what was not done.

## Read first
1. `design/agent_briefs/DS_P3_GRADED_FUNNEL_PRESENCE_2026-11-08.md` — deliverables 1, 2, 3, 5 are yours exactly as written (4 and 6 belong to the UI briefs).
2. `design/research/POLYDOC_V2_AUTHOR_CODE2_RECONCILED_2026-11-08.md` §1 and §2 — ADOPT / ADAPT / SKIP per function; follow it.
3. The author's drop-in code, v2.6 §13.3: `C:\Users\satta\Downloads\satmaps_v2_6_master_specification (1).md` lines 617–661 (`footprint.py` extension + `funnel_graded.py`). Use it as the starting structure, with the reconciliation's adaptations.
4. `web/tools/build_setups.py` (the legacy boolean funnel you shadow), `web/tools/footprint.py`, `web/tools/market_state.py`, `web/tools/refresh_all.py` (nightly order), `web/public/data/{setups.json, presence.json, market_state.json}` top-level keys.

## Deliverables
1–3 and 5 from the P3 brief (funnel_graded shadow A/B with `design/data/funnel_ab/<session>.json`; `avg_price` in the daily store with coverage by year; DVWAP120 chip fields in `footprint.py`; MBI / Landry / TLR context lines in `market_state.py`).

6. **L0–L7 backdrop in payloads.** Add `backdrop` to `market_state.json`: `{L0: {id, word}, L1: {...}, …, L5: {...}}` with plain words computed from fields that already exist there (L0 world/rates from the macro inputs if present else `null`; L1 nerves from VIX own-year percentile: calm / normal / high; L2 flows from the flow panel payload: domestic buying / foreign buying / mixed / `null`; L3 market mood from the router state + phase; L4 leading sector from `monitor.json` secHeat top row; L5 foreign holdings trend from shareholding if present else `null`). Per candidate row in `setups.json` (`stocks[sym]`) and `presence.json` rows add `L6` (pattern / archetype word from the existing `owner`/`tags`/archetype fields) and `L7` (IPO class from `ipo.json` `baseClass` when the name is a recent listing, else `null`). Also `backdrop_sentence`: the joined phrase of the non-null parts ("World: neutral · Nerves: calm · Domestic funds buying · Market: choppy-recovering · Capital goods leading · Pattern: cheat entry"). Nulls are omitted, never shown as "unknown".
7. **In-state labels carried in payloads.** Wherever a payload carries an evidence verdict (decision_strip lanes `evidence_word`, setups `setupTypeEdge[]`, presence maturity, lab provenance), add `state_used` (the router state the verdict was conditioned on, from `evidence_cells.json` / the study row) next to it so the UI can render "works in choppy markets". Where a verdict was pooled across states, `state_used: "pooled"`.
8. **Graded score on candidate rows.** From deliverable 1, write per candidate in `setups.json` `stocks[sym].graded = {score_0_100, base, nature, readiness, presence, not_covered: [...], rescued_by_graded: bool, legacy_pass: bool}`; `deskBoard[]` rows get the same; the ranked list order stays the legacy order (shadow), `graded_rank` added.
9. **Nightly wiring**: `refresh_all.py` steps after `build_setups` and `footprint`, non-fatal, stamped in `freshness.json`; run the nightly for the latest session so the dev server at 5197 shows real values; copy the resulting JSON into `web/public/data/` the way the nightly does.

## Done-test
- `python -m pytest web/tools …` ≥ the starting count + your tests (kernels, booleans, A/B cohort, backdrop words, state_used presence, graded fields); `npx tsc --noEmit` untouched (no TSX in this brief).
- `web/public/data/setups.json` shows `graded` on every desk row with four sub-scores in [0,1] and `score_0_100`; `market_state.json` has `backdrop` and `backdrop_sentence`; `presence.json` rows have `dvwap120` fields and `L6`; `decision_strip.json` lanes have `state_used`.
- A/B first-night counts printed: boolean survivors, graded top-15, rescued list (names), dropped list.
- Registry entries added (count, all UNTESTED with sources).
- Report `design/ux_overhaul/briefs/_DATA_POLY_LAYER_report.md`; work-log line id `attr-satmaps-poly-data-layer-20261108-001` with your real model name.
