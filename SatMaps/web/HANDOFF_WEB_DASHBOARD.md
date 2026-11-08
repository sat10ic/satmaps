# Handoff — web/ Arc dashboard (session 2026-10-10)

Attribution-ID: attr-satmaps-web-cohort-views-20261010-003

State as of this session. Runs without this doc only if web/ and the data JSON stay in place.

## What exists

- `SatMaps/web/` — React 19 + Vite + TypeScript strict app installed by owner decision, using Arc components from the shadcn `@uiarc` registry (foundation, treemap, metric-card, sortable-data-table, filter-toolbar, segmented-control). Self-contained; not wired into the legacy build/graph.
- Six tabs over five real frozen stores extracted from `design/build/desk.html` (all carry their original attribution ids): `rts_pack.json` (pack, 32 units / 8 industries, BEAR 2026-09-18), `rts_ohlc.json`, `rts_histories.json`, `rts_metrics.json`, `rts_events.json` in `web/public/data/`.
- Views: Today (metric cards + asc/desc ordering over five declared metrics; membership untouched), Map (Arc treemap; leaf area = per-name adtv_cr traded value; drill + Arc breadcrumbs; member chips), Flow (RMV-vs-rvol scatter, 32/32 plotted, group/order/direction controls, symbol click → detail), Setups (one queue of 28 declared detector hits; Golden filter honestly empty — see limits), Record (EP filings 25 rows / new listings / golden-strict boards, every row with its own date), Compare (Arc sortable table + filter toolbar + CSV export of displayed rows only). Selecting a name anywhere fills the detail rail: pillars table + full session-history table + real OHLC candle chart with RMV tightness strip (tight/ultra markers, hover tooltip).
- Skin: preview-locked newsprint-B mapped onto Arc tokens (`web/src/skin.css`): Space Grotesk + IBM Plex Mono vendored in `web/public/fonts/` + `web/public/fonts.css`, backgrounds #F4F1EA/#FFFDF7, ink #121212, signal #1F3BFF.

## Verified (evidence)

- `npx tsc --noEmit` exit 0; `npx vite build` exit 0 (repeat-verified at end of session).
- Live browser (dev server :5199): all six tabs render; Today asc/desc flips verified numerically (asc 57.45→60.50→61.86; desc 138.44 first); Map drill Finance → sub-industry → chips → VIJIFIN/BLUESTONE detail rail with candle SVG; Compare header sort (desc first = Industrial Manufacturing 138.44), Tier-3 filter → exactly Pharma+Finance, CSV blob header + both rows correct; Flow has 32 points and click-through; Record 25 EP rows newest-first; Setups 28 rows; final console clean (vite debug + React DevTools notice only).
- Duplicate React keys fixed at the root (replay session carry-forward rows, OHLC same-date bars; no key weakened).

## Known limitations (also recorded in the work log)

1. Data is the frozen 2026-09-18 pack; no live feed, and stores won't update until re-extracted from a fresh desk build (extraction = the Python regex snippet recorded in the work-log wave; not yet a permanent tools/ script).
2. Graph-v1 build loop wasn't advanced by these nodes; the web/ module is a parallel surface the owner chose to build on Arc. S-14c RUNNING; v2 queue pick = THEME_HEAT_SEMANTICS.
3. Golden filter in Setups is intentionally empty for this cohort: the events store's golden list covers a wider universe and no cohort member carries the flag; UI discloses this in place of fake tags.
4. Flow x-axis uses ordered slots (distribution reading), not value-scaled x placement.
5. Dev server (5199) is transient; production build output is in `web/dist/` if a static host is wanted.
6. Detail rail truncates the source disclosure at 180 chars.

## Resumable next steps

- Add Watch/ACT/Skip append-only decision recording (mirrors the desk's record fabric).
- Rebuild the Lab/IPO+EP boards as two more tabs using `rts_events` listings + EP data (paged, adjacent detail).
- Make `web/` canonical: write a permanent `tools/export_web_stores.py` that regenerates `web/public/data/*.json` from a fresh `design/build/desk.html` after each nightly, or read the nightly parquet outputs directly.
- Width reflow sweep at 800/1600/2560 (owner's standing narrow/full-window complaint).
