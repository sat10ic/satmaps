# Todo List: Desk V2 Rebuild & Engine Lane

Spec: `SatMaps/design/HERMES_HANDOFF_DESK_V2_STEP_BY_STEP_2026-09-26.md`  
Plan: `tasks/plan.md`

## Phase 1: Foundations & Cleanup (Steps 0–1)
- [x] **Task 1: Housekeeping & Initial Baseline Verification (Step 0)**
  - [x] Verify unmounted sector-cards grid from Tonight s1 (W1 height <= 3500px)
  - [x] Verify D0 session key deduplicated to single build session (`2026-09-25`)
  - [x] Verify `tierForCard` TypeError guarded with 0 console errors
  - [x] Verify `ir_ui_probe.cjs` reading tooltip titles
  - [x] Verify `desk_audit.cjs` created with required checks
  - [x] Verify production rebuild exits 0 and payload session matches data date
- [x] **Task 2: Baseline Component Deletions (Step 1 / D1)**
  - [x] Delete K1 Tonight s1 brief paragraphs & heatmap mount
  - [x] Unmount K1b New-listings strip from Tonight
  - [x] Delete K4 trigger ladder, strength map, heat bar, LTBE lights, duplicate targets, Q chip
  - [x] Replace K6 Watchlist s4 content with pointer to Explore -> All setups
  - [x] Update K11 copy (worked -> hit, purge n= asides & raw field names)
- [x] **Checkpoint 1: Cleanup Verified**

## Phase 2: MBI Health & TODAY Core (Steps 2–3)
- [x] **Task 3: MBI Market Health Engine & Data Payload (Step 2 / D2)**
  - [x] Implement 6 MBI column calculations in `build_theme_matrix.py`
  - [x] Score sums >= +3 -> GREEN, <= -3 -> RED, else carried with warning flag
  - [x] Verify `tools/test_mbi.py` passes all synthetic and boundary cases
  - [x] Verify payload carries 60 `mbiDays` records with valid `dayColour`
- [x] **Task 4: TODAY Landing Screen Implementation (Step 3 / D3)**
  - [x] Implement `#today` host in `shell.html` driven by `ui/js/today.js`
  - [x] Render T0-T4 header/MBI health/regime sentence
  - [x] Render P0-P8 focus plan rows with sparklines and `computeLevels`
  - [x] Render M0-M6 positions container and R1 scorecard
  - [x] Enforce manifest in `desk_manifest.json` (0 unauthorized `data-el` elements)
  - [x] Verify clean DOM paint via `paint_probe.cjs` (0 page errors, fits height budget)
- [x] **Checkpoint 2: Core TODAY Active**

## Phase 3: Drawer & Dual-Mode Refinement (Step 4)
- [x] **Task 5: Drawer Structure & Target Deduplication (Step 4 / D4)**
  - [x] Rebuild `#drawer` order: Header -> 120-bar chart -> WHY -> PLAN -> Alerts -> Drop if -> Actions -> Details
  - [x] Deduplicate targets: ensure target price appears exactly ONCE across drawer
  - [x] Purge `.d-card` grid and redundant computed base levels boxes
  - [x] Ensure drawer height <= 1000px with Details collapsed
  - [x] Capture 3 drawer verification screenshots (EP, Breakout, IPO)
- [x] **Task 6: Words & Numbers Mode Parity Verification**
  - [x] Verify tradeable numbers identical across modes via `mode_parity_probe.cjs`
  - [x] Verify technical jargon excluded in Words mode and present in Numbers mode
  - [x] Verify toggle reversibility with 0 page errors
- [x] **Checkpoint 3: Drawer & Dual-Mode Verified**

## Phase 4: Explore Hub & Breadth Page (Step 5)
- [x] **Task 7: Explore Navigation & Sub-Screen Routing (Step 5.1–5.2 / D5)**
  - [x] Implement Explore dropdown in T0 routing to Market, Breadth, Setups, Record
  - [x] Verify each screen renders alone with dedicated purpose bar and back link
  - [x] Verify `explore_probe.cjs` passes all 5 destinations with 0 errors
  - [x] Rebuild All setups tabbed view (`Ready`, `Almost`, `Not tradeable`, `Watch`, `New listings`)
- [x] **Task 8: Breadth Page Full Rebuild & Dial Deletion (Step 5.3–5.4 / D5)**
  - [x] Rebuild Breadth screen with 8 chart/table blocks per Desk V2 §5
  - [x] Delete legacy K8 dials (XP dial, A/D river, thrust lamps, net-breadth gauge, ridgelines)
  - [x] Add Data health section (feed age, surveillance status, build session)
  - [x] Verify with `breadth_command_test.cjs` and visual capture
- [x] **Checkpoint 4: Explore & Breadth Complete**

## Phase 5: Positions & Journal Engine (Step 6)
- [x] **Task 9: Journal Client & Local Storage Persistence (Step 6.1 / D6)**
  - [x] Implement trade logging workflow from plan rows, drawer, and positions container
  - [x] Store open positions with `lastClose: null` (never render speculative P/L)
  - [x] Compute signed R on close; suppress R for inverted stops with plain reason
  - [x] Verify all scenarios via `journal_probe.cjs` with 0 page errors
- [x] **Task 10: Nightly Position Engine & Payload Integration (Step 6.2–6.4 / D6)**
  - [x] Implement builder-side journal ingestion from `design/data/journal.jsonl`
  - [x] Implement 7 nightly next-action rules with `tools/test_positions.py` fixtures
  - [x] Wire M rows on `#today` to builder payload and verify with `test_positions_today.cjs`
- [x] **Checkpoint 5: Positions & Journal Complete**

## Phase 6: Final Acceptance & Engine Lane (Step 7 & Part D)
- [x] **Task 11: Production Build & Full Gate Acceptance (Step 7 / D7)**
  - [x] Run production rebuild for 2026-09-25
  - [x] Verify `python tools/desk_v2_gate.py` passes 138/138 assertions
  - [x] Capture final audit screenshots for TODAY, Drawer, All setups, and Breadth
  - [ ] Await owner quoted approval for Look-and-Feel gates (no self-signing per contract §B.5)
- [x] **Task 12: Engine Lane Simulation & Edge Table V2 (Part D)**
  - [x] Join `regime_fc` from `history/regime_16y.parquet` into `tools/trade_sim.py`
  - [x] Apply episode deduplication (1 signal per sym x family within 10 sessions)
  - [x] Run full 16-year simulation writing `history/trades_16y.parquet`
  - [x] Author `design/REPORT_EDGE_TABLE_V2_2026-09-26.md` with 90% block-bootstrap CI
  - [x] Mark old `REPORT_EDGE_TABLE_2026-09-26.md` INVALID at top
