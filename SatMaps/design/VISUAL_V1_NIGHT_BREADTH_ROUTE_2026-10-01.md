# Night Breadth primary-route and panel correction

Attribution-ID: attr-satmaps-night-breadth-route-20261001-001

## Scope

This slice addresses two reproduced defects only: the primary Breadth tab could leave Today active, and legacy Breadth Night panels used a light surface with dark-theme text. Breadth calculations, ordering, canvas renderers, and the existing eight-block sequence were not changed.

## Before

- Root reproduced the primary-navigation defect on the immutable `8B0` build: the Breadth tab highlighted while Today cards remained mounted and `#breadthwrap` had no rendered `.bc-block` content. Before evidence is preserved at `views/audit/visual_v1_8b0_breadth_root_20261001/modern-nav-night.png` and in `design/ROOT_NIGHT_BREADTH_ROUTE_FINDINGS_2026-10-01.md`.
- Root measured the lower legacy ratios panel on that same artifact at 1.108952495: paper-colored text against an opaque paper surface. Correlated screenshot and target facts remain at `views/audit/visual_v1_8b0_breadth_root_20261001/legacy-ratios-night.png` and `legacy-target.json`.

## Changes and evidence

- `ui/js/explore.js`: after the app's tab handler runs, the primary-tab route guard checks the stored screen, host visibility, Today exclusivity, and real Breadth block mount. It routes only when these conditions fail.
- `ui/css/hero.css`: all Breadth blocks receive the Night semantic surface; the MBI table's separate state treatments remain intact. A later CSS audit showed four children had explicit older ink rules, so Night overrides for `.bc-window`, `.bc-sector-n`, `.bc-sector-name`, `.bc-sector-label`, and `.bc-sector-val` were added.
- `tools/sb_night_edition_check.cjs`: primary navigation is preferred in the real-control test; the Breadth check requires route `breadth`, Today hidden, and non-empty rendered blocks. `--sync-css` creates a unique copy under `.sb_synccss/<wave>/` and records both source and capture hashes; it refuses to overwrite an existing copy.
- Source checks: `node --check ui/js/explore.js`, `node --check tools/sb_night_edition_check.cjs`; `node tools/breadth_command_test.cjs` passed 113/113 (21Sep fixture, not 30Sep payload proof).
- Unique cold build: `market_map_preview_visual_v1_night_breadth_route_20261001.html`, SHA256 `20C58B4F9CCA5ACE72E2C52EAFFA6C57031A9FA0B294375EDD4DA9325018D4AA`, 30,147 KB, session 2026-09-30. Source: `../data/bhavcopy/sec_bhavdata_full_30092026.csv`; `--no-history`; builder exit 0. It reported 2,930 traded, 2,552 mapped, 348 ETFs, and 30 unclassified. Existing warnings include stale IPO source and track-record snapshots plus historical `CLOSE_PRICE` cross-check schema mismatches; no freshness or historical-data validation is claimed.
- Cold Night browser run: `views/audit/visual_v1_night_breadth_route_20261001/night-edition/report.json`, matched to the build hash. The real primary control mounted 13 Breadth blocks, route was `breadth`, Today was hidden, and seven canvases mounted. 24 route/state captures completed; 0 console errors, 0 page errors, 0 remote requests. Initial text audit found 38 Breadth failures, identifying the still-explicit light-text child rules.
- CSS-synced recapture (diagnostic only, not a rebuilt product artifact): capture SHA256 `555822A12193E074844C019EAB54481FEF4A9867E744098BAA32CB3C82A7259B`, sourced from the build above and current CSS. In Breadth Night, 364 measured text rows had 0 below 4.5:1; minimum measured ratio 4.918:1. The four corrected classes measured minima 14.945 (`bc-sector-label`, 12 nodes), 10.64 (`bc-sector-n`, 12), 14.945 (`bc-sector-val`, 12), and 10.64 (`bc-window`, 2). Screenshot: `views/audit/visual_v1_night_breadth_route_csssync_20261001/night-edition/1600x1000/breadth-night.png`.

## Limitations

The CSS-synced capture is not a final builder artifact; the last builder output predates the child-text overrides and will need to be incorporated in a later coherent build. The full Night audit remains partial: the Breadth state still has unresolved SVG paint and seven canvases requiring pixel review. Other routes have their own unresolved SVG, canvas, input, offscreen, and contrast findings in the same report. No full Night, Breadth, or guide acceptance is claimed. Root owns issue status and independent review; no graph status was changed.
