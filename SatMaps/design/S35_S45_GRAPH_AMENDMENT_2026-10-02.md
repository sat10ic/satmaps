# S-35 selector correction and current-reference graph amendment

Attribution-ID: attr-satmaps-s35-s45-graph-amendment-20261002-001

## S-35 correction retained

The launcher now selects the parseable stable `market_map.html`, or the exact previously accepted legacy `market_map_2026-09-28.html` only when its embedded session and pinned SHA-256 match. It no longer selects arbitrary newer previews or starts an implicit builder when no accepted release exists. Embedded session parsing is anchored to the root `const DATA = window.DATA =` JSON value and validates a canonical ISO date plus the assignment terminator.

Verification: `python tools/test_run_live_selection.py -v` — 9/9; `python tools/check_track_freshness.py` — 22/22. Mocked no-release test confirms exit code 2 without subprocess/build/server/browser startup. `design/S35_FRESHNESS_LINEAGE_REVIEW_2026-10-02.md` contains prior source, cold-candidate and known-staleness receipts. No artifact was built, promoted, or published by this correction.

## Before / change / after: graph ownership

Before: the graph had 49 nodes at round 17 with S-35 RUNNING. S-16/S-17 were open but accepted from feature presence/file existence language; S-28 called for the historical S-14c parity table to be MATCHED/FIXED, although that Sep29 table predates the Sep30 guide. Historical Lab and stock-drawer captures do not prove current preview fidelity.

Change: the graph now has one S-45 TODO node, priority 2500 after freshness/add-on feature work, for current-reference stock-chart and heatmap fidelity only. S-16 owns current Lab artboards; S-17 owns the product Lab, so S-45 does not duplicate them. S-16/S-17 now require current reference/product pairing and current-source truth. S-28/S-29 depend on S-16, S-17 and S-45, and S-28 cannot use S-14c as current parity proof. The graph cites five references: `newsprint_screens.html`, `newsprint_lab.html`, `screens/03_stock_drawer.png`, `screens/18a_Lab_overview.png`, and `screens/18e_Lab_edge_heatmap.png`.

After: `design/build_graph_spec_v1.json` has 50 unique IDs, `_meta.node_count_expected=50`, round 17, S-35 still RUNNING, S-16 still RUNNING, S-17 and S-45 TODO. `python tools/test_spec_loop_stall.py -v` — 8/8; it checks node uniqueness, expected count, DAG/dependencies, S-28/S-29 closure coverage, priorities and the new Lab/reference ownership conditions. `python design/spec_loop.py --sync` synchronized `design/BUILD_GRAPH_SPEC_V1.md` to 50 nodes. No `--pick` or graph status record was run.

## Current artifact and capture limits

Staging candidate remains `views/staging/market_map_pc_usable_consolidated_20261002.html`, SHA-256 `1B65D34C6A06B63E1116027A08D88CC1795C002EF3845CF26C1AB9ECC9108DB8`; it is not accepted or promoted. Current staging cold captures are in `views/audit/s35_freshness_cold_20261002_02/` (`today-1600x1000.png`, `map-1600x1000.png`, `breadth-1600x1000.png`, `setups-1600x1000.png`, `new-listings-1600x1000.png`, `record-1600x1000.png`, and `interactive-panels.json`). These establish bounded cold freshness surfaces, not visual parity.

Accepted S-15 artifact screenshots are `views/audit/root_s15_reload_dated_vision_20261002/theme-window-ranks/theme-drawer-window-ranks-and-history.png` and its three dated-history captures: `matrix-row-today-cards-dated-history.png`, `matrix-row-pharmaceuticals-dated-history.png`, `matrix-row-oil-equipment-services-dated-history.png`. They prove the accepted S-15 drawer/history slice, not full-screen preview parity. Available Lab product screenshots (`views/audit/visual_v1_ea3c_root_20261001/lab-desktop.png`, `views/audit/visual_v1_b6d44_root_20261001/lab-desktop.png`) are older artifacts and cannot be paired with the current staging candidate. No new current-artifact Lab/drawer captures or matched visual review were made in this graph-only slice.

Independent baseline limitation: no byte-for-byte pre-amendment graph snapshot was saved. The prior read-only state showed 49 nodes, round 17, S-35 RUNNING; the amendment does not claim bytewise conservation of all prior graph fields/evidence. Root review remains required. The lower DIRECTION panel's `+120` and `1495 / 1375` values are static literals in `ui/html/shell.html`; the live masthead and Breadth panel consume different source fields/units. This is a source-lineage finding only; no breadth formula or display was changed here.
