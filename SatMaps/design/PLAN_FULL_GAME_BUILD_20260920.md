# SatMaps — Full Game Build Plan: Selection & Trade Management Mechanics

Attribution-ID: attr-satmaps-plan-game-build-20260920-145  
Date: 2026-09-20 · Model: Gemini 3.8 Flash · Host: Antigravity  
Status: IN EXECUTION — Autonomous Build Loop (Owner Authorized)  

## 1. Goal
Complete the full game build for SatMaps by transforming the light institutional desk into a high-discipline, turn-based trading simulation — implementing live portfolio scarcity (supply slots and heat), constrained hand selection with discard taxonomy, two-phase turn execution (Muster $\rightarrow$ Deal), active position lifecycle with R-buffer and trailing stances, V16 blind replay ambush resolution, and an automated trader leak scorecard, all expressed in institutional trading terms without fantasy tropes.

## 2. Alignment with Build Graph V2
- **V12/V13 Enrichment**: Unparks V91/V96. Connects the live Scarcity HUD (supply slots & regime risk heat) to the candidate hand, enforcing limited hand size (`open slots + 2`), discard reasons, and cracked-card stop gates.
- **Node V16 (Immediate Pick)**: Build Replay / AAR, blind runs, and pre-outcome decision controls. Ambush orders resolve via the V06 execution ladder on next-session advance.
- **Node V15 Enrichment (Trade Management M1–M5)**: Phase 1 Position Muster, R-buffer stop gauge, daily trailing stance confirmation, technical hazard tags, and neutral After-Action Reports (AAR).
- **Node V24 Integration (Trader Scorecard P1–P4)**: Automates the 5-axis leak audit (Patience, Selectivity, Sizing, Stop integrity, Exit giveback) from recorded decisions.
- **Feature Matrix Parts D, E, F**: The 4 Composites (COIL, ACCUM, THRUST, BASE) with 3-tier progressive disclosure and the 6-pillar Tonight's Stack screening funnel.

## 3. Milestones & Bite-Sized Execution Tasks

### Milestone 1: Live Portfolio Scarcity & Constrained Hand Selection
- **M1.1**: Define `RISK_POLICY` and `computePortfolioScarcity()` in `modules/desk_contracts.js`. (DONE)
- **M1.2**: Wire live `renderScarcity()` in `modules/desk_chrome.js`. (DONE)
- **M1.3**: Wire `state.positions`, `state.hand`, and `dealTonightHand()` in `rts_game.js` constraining dealt cards to `supplyAvailable + 2`.
- **M1.4**: Render cracked cards (`.card-cracked`) for wide-stop breaches (> 2.5 ADR) or illiquidity.

### Milestone 2: Node V16 Replay / AAR & Ambush Execution Engine
- **M2.1**: Implement `resolveAmbush(plan, nextBar)` in `modules/desk_analytics.js` reusing the V06 fill ladder. (DONE)
- **M2.2**: Wire turn advance in `rts_game.js` to resolve pending ambushes into active positions or ran-away states. (DONE)
- **M2.3**: Enforce blind replay masking: hide forward session data until hand decisions are committed. (DONE)

### Milestone 3: Active Position Management & Trailing Stances (M1–M5)
- **M3.1**: Insert `#muster-panel` in `rts_game.html` and wire `DeskGameplay.renderMuster()`. (DONE)
- **M3.2**: Render active positions with Stop Buffer (current R multiple) and proposed stance orders:
  - `HOLD GROUND` (maintain initial stop)
  - `ADVANCE TO BREAKEVEN` (after +1R)
  - `PURSUE TRAIL` (trail 10 EMA after +2R)
  - `TAKE PROFIT` (trim 1/3 at target) (DONE)
- **M3.3**: Position retreat on stop breach with After-Action Report (AAR) card comparing Planned vs Actual. (DONE)

### Milestone 4: Trader Discipline Scorecard / Leak Audit (P1–P4)
- **M4.1**: Compute the 5 leak metrics (Patience, Selectivity, Sizing, Stop discipline, Giveback) in `modules/desk_analytics.js`. (DONE)
- **M4.2**: Render `#discipline-gauges` in Journal / Dispatch screen. (DONE)

### Milestone 5: Feature Matrix Composites & 6-Pillar Screening Funnel
- **M5.1**: Compute 4 Composites (`COIL`, `ACCUM`, `THRUST`, `BASE`) in `modules/desk_analytics.js`. (DONE)
- **M5.2**: Render T0 Glance badges on cards, T1 0–100 progress meters, and T2 granular inspector. (DONE)
- **M5.3**: Add 6-pillar decision screening funnel in `modules/desk_gameplay.js` and `rts_game.html`. (DONE)

### Milestone 6: Release Gating & Verification
- **M6.1**: Run Playwright test harness `tools/verify_rts_game.cjs` (181/181 checks pass, 0 failed). (DONE)
- **M6.2**: Run honest states harness `tools/verify_rts_states.cjs` (8/8 pass). (DONE)
- **M6.3**: Validate experiment ledger `tools/experiment_ledger.py validate` (chain valid). (DONE)
- **M6.4**: Run gameplay mechanics test suite `tools/test_gameplay_mechanics.cjs` (13/13 pass). (DONE)
- **M6.5**: Recompile offline single-file desk `tools/build_desk.cjs` (inlined 12 assets, deterministic sha). (DONE)
- **M6.6**: Log completion to `SatMaps/design/MODEL_WORK_LOG.jsonl`. (DONE)

## 4. Verification Evidence Summary
- `tools/verify_rts_game.cjs`: 181 checks run, 181 passed, 0 failed. Overall pass: TRUE.
- `tools/verify_rts_states.cjs`: 8 states verified (normal, null, error, overflow, no_trade, stale_source, unsafe_candidate, missing_history). Pass: TRUE.
- `tools/test_gameplay_mechanics.cjs`: 13 checks covering card cracking, ambush ladder, position stances, portfolio scarcity, and 5-leak scorecard. Pass: TRUE.
- `tools/experiment_ledger.py validate`: Chain valid, 0 problems. Pass: TRUE.
- `tools/build_desk.cjs`: Build deterministic, 650,855 bytes, smoke pass, 0 network, 0 page errors.

