# Receipt — owner-authorized arc-library dashboard module (`web/`)

Attribution-ID: attr-satmaps-web-arc-dashboard-20261010-002

Reconstructed on 2026-10-10 from work-log record `attr-satmaps-web-arc-dashboard-20261010-002`, which was
appended with `completion_report: None` and therefore failed the AGENTS.md round trip. This file closes
that gap. It records only what was re-verified in this fire plus the claims carried from the record.

## What was re-verified in this fire (2026-10-10, cron `satmaps-loop-continue`)

Commands run from `C:/Users/satta/Downloads/koreanguy/SatMaps/web`, Node runtime
`C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe` (v24.19.0):

| Check | Command | Result |
| --- | --- | --- |
| Type check | `npx tsc --noEmit` | exit 0, no diagnostics |
| Production build | `npx vite build` | exit 0, `✓ 2338 modules transformed`, `✓ built in 1.51s` |
| Built JS | `dist/assets/index-DthfTLGH.js` | 430,791 bytes, sha256 `e11f4dc55d921c68…` |
| Built CSS | `dist/assets/index-B0lSg7MM.css` | 46,106 bytes, sha256 `27f3933cd2788de5…` |
| Entry HTML | `dist/index.html` | 453 bytes, sha256 `9519ca768b7be002…` |

The content hashes embedded in the asset filenames (`DthfTLGH`, `B0lSg7MM`) were unchanged by this
rebuild, so the committed `dist/` and the rebuilt `dist/` are the same build. **Certain.**

Vite emits one non-blocking warning: `vite.config.ts:1:1` uses ESM syntax in a file loaded as CommonJS
under the `configLoader: 'native'` plan. It did not affect the build. **Unverified:** whether a future
Vite major makes that a hard error.

## Delivered scope (carried from the work-log record, not re-measured here)

React 19 + Vite + TypeScript strict under `web/`, Arc components installed via the shadcn `@uiarc`
registry. Three views over the real frozen RTS pack exported from `design/build/desk.html`: Today (metric
cards with ascending/descending ordering across five declared metrics, membership untouched), Map (Arc
treemap, area = per-name `adtv_cr`, drill + breadcrumb back, member chips into a shared selection), and
Compare (Arc sortable table + filter toolbar, tier filter, CSV export of exactly the displayed rows),
plus a shared-selection detail rail. Skin is the preview-locked newsprint-B mapping onto Arc tokens
(Space Grotesk + IBM Plex Mono vendored locally, no CDN).

Source tree present and accounted for: `web/src/{main.tsx,App.tsx,app.css,skin.css,vite-env.d.ts}`,
`web/src/components/arc/{animated-counter,filter-toolbar,metric-card,segmented-control,sortable-data-table,treemap}` plus
`components/arc/foundation.css` and `components/arc/lib/motion-tokens.ts`, `web/src/lib/{pack.ts,store.ts}`,
`web/src/views/{TodayView,MapView,MatrixView,DetailView}.tsx`.

## Not verified in this fire

- The live task paths (ordering asc/desc flips, drill → chips → detail, sort/filter/export CSV header and
  rows, zero console errors) were exercised by the authoring slice, not re-run here. `tsc` and `vite build`
  prove it compiles and bundles; they do not prove the interactions.
- The MapView `membersOf` duplicate-key fix was not re-checked against the console.
- No trading-math admission, canonical promotion or release is claimed by this receipt.

Risks: the `web/` module is a parallel surface, not the canonical Desk v2 artifact; the round-trip gap it
carried meant its acceptance was never independently re-read until now.