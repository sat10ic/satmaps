# PE and outcome ladder UI continuation — 2026-11-02

Attribution-ID: attr-satmaps-luna-pe-ui-continue-20261102-001

## Identity and scope

- Model: gpt-6-luna
- Identity basis: host_verified; Codex desktop subagent dispatch
- Role: executor
- Scope: PE hover/focus lifecycle; shared EP/IPO horizon ladder adapters and presentation; native newsprint styling across the ladder and PE MARKET/TONIGHT/WHY panels.
- Parent retains screenshots and visual acceptance. Shared graph, task log, and ledger were not edited.

## Changes

- Moved delayed hover clears to the shared HoverBus. A new focus publication cancels pending clears from other publishers; VizScope pointer leave respects focused descendants. Added a cross-publisher regression test.
- Kept the shared horizon ladder responsive and compact: native `.mk-panel` / `.mk-ph` framing, restrained facets, aligned plot/table, low-n marks, per-cell sample counts, explicit empty state, and separate unknown-history strata.
- Added/refined adapters for EP price-pattern cohorts and IPO class/listing-age/signal cohorts. IPO retains its D40 horizon, buy-stop entry convention, retrospective identity coverage, and unknown router-history stratum. Detailed provenance remains in the disclosure; the visible coverage line is concise.
- Reused native panel framing and typography for PE MARKET, TONIGHT teacher summary, and stock WHY blocks while retaining provisional/on-off marks and existing information.

## Files touched

- `web/src/components/viz/HoverBus.tsx`
- `web/src/components/viz/VizScope.tsx`
- `web/src/components/viz/viz.test.tsx`
- `web/src/views/radar/GroupConstellation.tsx`
- `web/src/components/outcomes/OutcomeHorizonLadder.tsx`
- `web/src/components/outcomes/OutcomeHorizonLadder.test.tsx`
- `web/src/components/outcomes/epLadderAdapter.ts`
- `web/src/components/outcomes/ipoLadderAdapter.ts`
- `web/src/components/outcomes/ipoLadderAdapter.test.tsx`
- `web/src/components/outcomes/outcome-ladder.css`
- `web/src/components/pe/PeEngine.tsx`
- `web/src/components/pe/pe.test.tsx`
- `web/src/components/pe/peR2.test.tsx`
- `web/src/components/pe/PeLinks.tsx`
- `web/src/components/pe/pe.css`
- `web/src/views/ep/EpScreen.tsx`
- `web/src/views/ep/ep.css`
- `web/src/views/ipo/IpoScreen.tsx`
- `web/src/views/ipo/ipo.css`
- `web/src/views/market/MarketScreen.tsx`
- `web/src/views/tonight/TonightView.tsx`

## Verification

- `npm.cmd run typecheck` — passed.
- `npm.cmd test` — passed, 34 test files / 426 tests.
- `npm.cmd run build` — passed. Vite reported the existing >500 kB bundle warning (2,675.55 kB JS) and a 38.2 s `prepare-out-dir` callback.
- Browser focus/hover regression on the parent preview at `http://127.0.0.1:5198/#market`: mouse brush dimmed 40/59 groups; keyboard focus dimmed 40/59; focus-away cleared to 0; refocus restored 40. 33 setup members had 19 matching groups; NEW view remained selected. Existing helper metrics: `design/data/rb_vision/pe_ui_continue_20261102/metrics.json`.
- Screenshot set (captured before the latest copy/style touch; parent must refresh for visual acceptance): `design/data/rb_vision/pe_ui_continue_20261102/ep_full_1600.png`, `ep_study_1600.png`, `ep_narrow_390.png`, `ipo_full_1600.png`, `ipo_study_1600.png`, `ipo_narrow_390.png`.

## Limits and remaining work

- The host Chrome DevTools connection was unavailable during the final styling pass, so no post-pass screenshot was captured here. Visual acceptance remains with the parent.
- Teacher chips still need the LAB setup-definition/evidence deep link. The parent requested that feature work wait until the native-style review is accepted.
- Stock chart trace and essential annotation contrast still need parent review and a small opacity adjustment if confirmed. No trade levels or selection policy changed.
- No EP/IPO backend data was edited. EP refreshed export was read from `web/public/data/ep.json`; its provenance reported 705 price-pattern events (166 EP, 144 Thrust, 395 Unknown). IPO coverage remains retrospective and not point-in-time certified, as shown in the adapter disclosure.
- No screenshots were refreshed after the final copy/style edit; no claim of visual acceptance or full PE_UI completion is made.
