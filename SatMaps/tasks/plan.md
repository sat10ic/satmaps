# Implementation Plan: Desk V2 Rebuild & Engine Lane

Attribution-ID: `attr-satmaps-deskv2-plan-20260926-001`
Spec reference: `SatMaps/design/HERMES_HANDOFF_DESK_V2_STEP_BY_STEP_2026-09-26.md`  
Supporting specs: `DESK_V2_REBUILD_SPEC_2026-09-26.md`, `SATMAPS_MASTER_SPEC_2026-09-26.md`, `ORCH_LEDGER_NUMBERS_2026-09-26.md`

## Overview

Complete the transition from legacy SatMaps multi-screen sprawl to Desk V2:
1. **One Landing Screen (`#today`)**: Clean, manifest-driven screen (T0-T4 header/MBI health/action sentence, P0-P8 focus trade plans, M0-M6 position tracking, R1 scorecard).
2. **Explore Navigation**: Clean router (`explore.js`) providing dedicated, single-purpose access to Market map, Breadth, All setups, and Track record.
3. **Drawer Rebuild**: Strict vertical sequence with 120-bar chart, why bullets, trade plan, alerts, and collapsible details with deduplicated targets.
4. **Positions & Journal**: Full workflow for logging trades, tracking active positions with zero invented P/L, and calculating correct risk multiples upon exit.
5. **Engine Lane**: Rebuilt simulation with deduplicated signals, proper regime joins, and 16-year edge table v2 generation.

## Architecture Decisions

- **DEC-005 Standing Order**: Autonomous decision-making on technical gates following conservative, reversible defaults; decisions documented in `design/AUTONOMOUS_DECISIONS_2026-09-26.md`.
- **Delete Before Add**: Legacy components (K1-K11) removed at root cause rather than hidden with CSS overrides.
- **Manifest-Enforced DOM**: Only allowed `data-el` elements rendered on `#today`, verified by `desk_manifest.json` and automated audit.
- **Evidence-First Gate Execution**: Every feature must pass live Chromium-driven probes (`paint_probe.cjs`, `mode_parity_probe.cjs`, `explore_probe.cjs`, `journal_probe.cjs`) before declaring gate success.
- **Zero Hallucination / Zero Invented P/L**: Open positions store `lastClose: null` and never render speculative unclosed P/L.
- **Single Artifact Writer**: All builds executed sequentially via `PYTHONIOENCODING=utf-8 python -u build_theme_matrix.py` with explicit session verification.

---

## Task List

### Phase 1: Foundations & Cleanup (Steps 0–1)

#### Task 1: Housekeeping & Initial Baseline Verification (Step 0)
**Description:** Verify completed Step 0 housekeeping items (sector-cards grid unmounted from Words Tonight, D0 session key deduplicated to single build session, `tierForCard` TypeError guarded, `ir_ui_probe.cjs` reading tooltip titles, `desk_audit.cjs` created, production build verified).  
**Acceptance criteria:**
- [x] W1 page height <= 3500px on clean build
- [x] Single session key in payload (`2026-09-25`)
- [x] `tierForCard` guarded with zero console errors on classic cards view
- [x] `tools/desk_audit.cjs` runs and captures screen audits
- [x] Production build exits 0 and payload session matches data date  
**Verification:**
- [x] `python tools/desk_v2_gate.py` passes Step 0 assertions
- [x] `node tools/test_levels.cjs` passes (96/96)  
**Dependencies:** None  
**Files touched:**
- `ui/js/app.js`
- `build_theme_matrix.py`
- `tools/ir_ui_probe.cjs`
- `tools/desk_audit.cjs`  
**Estimated scope:** Small (Verification of existing completed work)

#### Task 2: Baseline Component Deletions (Step 1 / D1)
**Description:** Remove legacy UI elements that require no replacement: K1 (Tonight s1 brief paragraphs & heatmap mount), K1b (New-listings strip unmounted from Tonight), K4 (radar list trigger ladder, strength map, heat bar, LTBE lights, duplicate target line, Q chip), K6 (Watchlist s4 card content replaced with pointer), K11 (copy sanitized: worked -> hit, remove n= asides & raw field names).  
**Acceptance criteria:**
- [x] Heatmap treemap and brief paragraphs unmounted from Tonight s1
- [x] Trigger ladder, strength map, heat bar, and LTBE indicators removed from radar rows
- [x] Watchlist s4 displays clean redirection to Explore -> All setups
- [x] Zero raw developer field names (`vsNiftyPct`, `rmvR`) in visible DOM copy  
**Verification:**
- [x] `tools/desk_v2_gate.py` passes Step 1 & Step 7 visible copy checks
- [x] Audit screenshots saved in `views/audit/step1/`  
**Dependencies:** Task 1  
**Files touched:**
- `ui/js/app.js`
- `ui/js/card.js`
- `ui/css/app.css`  
**Estimated scope:** Medium

---

### Checkpoint 1: Cleanup Verified
- [x] Step 0 and Step 1 deletions intact
- [x] Core test suites pass: `test_levels.cjs` (96/96), `test_trade_sim.py` (ALL PASS)
- [x] No regressions in build pipeline

---

### Phase 2: MBI Health & TODAY Core (Steps 2–3)

#### Task 3: MBI Market Health Engine & Data Payload (Step 2 / D2)
**Description:** Integrate 6-column MBI health matrix (ratio10, ratio20, ratio50, ratio200, NH vs NL, r45) in `build_theme_matrix.py` with score sum (+1/0/-1) determining day colour (GREEN/WHITE/RED) and warning threshold. Emit `DATA.breadth.mbiDays` for 60 sessions.  
**Acceptance criteria:**
- [x] 6 MBI column calculations implemented per spec thresholds
- [x] Score sums >= +3 -> GREEN, <= -3 -> RED, else carried with warning flag
- [x] `tools/test_mbi.py` passes all synthetic and boundary cases
- [x] Payload carries 60 `mbiDays` records with valid `dayColour`  
**Verification:**
- [x] `python tools/test_mbi.py` exits 0
- [x] `tools/desk_v2_gate.py` passes Step 2 assertions (>=20 days, T2 table inlined, shared `mbi.py`)  
**Dependencies:** Task 2  
**Files touched:**
- `build_theme_matrix.py`
- `tools/mbi.py`
- `tools/test_mbi.py`  
**Estimated scope:** Medium

#### Task 4: TODAY Landing Screen Implementation (Step 3 / D3)
**Description:** Implement `#today` container in `shell.html` driven by `ui/js/today.js`. Render T0-T4 header/MBI health/regime sentence, P0-P8 focus plan rows with sparklines and computeLevels execution, M0-M6 positions container, and R1 scorecard. Enforce manifest in `desk_manifest.json`.  
**Acceptance criteria:**
- [x] `#today` is the default landing screen for both Words and Numbers modes
- [x] T1 displays 6 market health columns; T2 renders regime sentence
- [x] P rows display symbol, family, relative strength, 40x16 sparkline, actionable trade sentence, and alert copy
- [x] Screen height <= 1000px at 1600x1000 viewport
- [x] Manifest validation passes with 0 unauthorized `data-el` elements  
**Verification:**
- [x] `node tools/paint_probe.cjs` reports clean DOM paint with 0 page errors
- [x] `python tools/desk_v2_gate.py` passes all Step 3 assertions  
**Dependencies:** Task 3  
**Files touched:**
- `ui/html/shell.html`
- `ui/js/today.js`
- `ui/desk_manifest.json`
- `tools/paint_probe.cjs`  
**Estimated scope:** Medium

---

### Checkpoint 2: Core TODAY Active
- [x] `#today` paints correctly on initial load
- [x] Market health columns render actual data
- [x] Focus trade plan rows match `computeLevels` outputs exactly

---

### Phase 3: Drawer & Dual-Mode Refinement (Step 4)

#### Task 5: Drawer Structure & Target Deduplication (Step 4 / D4)
**Description:** Rebuild `#drawer` in `app.js` and `shell.html` to follow Desk V2 §6 order: Header -> 120-bar candlestick chart -> WHY (<=3 bullets) -> PLAN (4 lines) -> Alerts (3 lines + Copy) -> Drop if (1 line) -> Actions (Log trade, Watch, Skip) -> Details (collapsed: Q-score, stop room, liquidity, theme rank). Purge `.d-card` grid and redundant target displays.  
**Acceptance criteria:**
- [ ] Target price printed exactly ONCE across the entire drawer view
- [ ] Drawer contents strictly ordered per §6 specification
- [ ] Height <= 1000px with Details section collapsed
- [ ] Clicking any Focus plan row opens the corresponding drawer cleanly with 0 console errors  
**Verification:**
- [ ] Capture 3 drawer verification screenshots (EP, Breakout, IPO)
- [ ] Verify target count in drawer DOM == 1  
**Dependencies:** Task 4  
**Files touched:**
- `ui/js/app.js`
- `ui/html/shell.html`
- `ui/css/app.css`  
**Estimated scope:** Medium

#### Task 6: Words & Numbers Mode Parity Verification
**Description:** Verify mode parity between Words and Numbers views on the rebuilt `#today` and drawer surfaces. Ensure tradeable facts (entry price, stop price, share count, risk) are identical while technical jargon (RS scores, style tokens) is appropriately gated.  
**Acceptance criteria:**
- [x] Tradeable numeric values identical between Words and Numbers modes
- [x] Words mode excludes technical jargon (no raw RS numbers, no E1/E2/E3 tokens)
- [x] Numbers mode includes precise quantitative attributes
- [x] Toggle is completely reversible without page reload or state corruption  
**Verification:**
- [x] `node tools/mode_parity_probe.cjs` passes with 0 mismatches
- [x] `tools/desk_v2_gate.py` Step 4 assertions pass 100%  
**Dependencies:** Task 5  
**Files touched:**
- `ui/js/today.js`
- `ui/js/card.js`
- `tools/mode_parity_probe.cjs`  
**Estimated scope:** Small

---

### Checkpoint 3: Drawer & Dual-Mode Verified
- [ ] Drawer displays cleanly with exactly one target price
- [ ] Mode toggle switches between plain language and quantitative readouts flawlessly

---

### Phase 4: Explore Hub & Breadth Page (Step 5)

#### Task 7: Explore Navigation & Sub-Screen Routing (Step 5.1–5.2 / D5)
**Description:** Implement Explore navigation dropdown in T0 header routing to: Market map (`#map`), Breadth (`#breadthwrap`), All setups (`#radarwrap`), and Track record (`#trackwrap`). Add one-line purpose bars and return button (`← Tonight`) to each screen. Ensure only ONE screen is visible at a time.  
**Acceptance criteria:**
- [x] Explore menu provides access to Tonight and 4 exploratory screens
- [x] Navigating to any screen hides `#today` and other views completely
- [x] Each Explore screen displays dedicated purpose statement and back link
- [x] `All setups` displays clean tabbed filtering (Ready, Almost, Not tradeable, Watch, New listings)  
**Verification:**
- [x] `node tools/explore_probe.cjs` passes all 5 destinations
- [x] `tools/desk_v2_gate.py` Step 5 routing assertions pass 100%  
**Dependencies:** Task 4  
**Files touched:**
- `ui/js/explore.js`
- `ui/css/app.css`
- `tools/explore_probe.cjs`  
**Estimated scope:** Medium

#### Task 8: Breadth Page Full Rebuild & Dial Deletion (Step 5.3–5.4 / D5)
**Description:** Rebuild Breadth screen per Desk V2 §5: 20-day MBI table, % above 50/200 DMA lines with date axes, XP line with band shading, Stockbee 5/10-day ratio lines with 1.0 reference, NH-NL bars with Fosback HL Logic line, McClellan oscillator, sector participation strip, and regime timeline. Delete legacy K8 dials (XP dial, A/D river, thrust lamps, net-breadth gauge, ridgelines).  
**Acceptance criteria:**
- [ ] 8 structured breadth sections render with explicit date x-axes and labeled y-axes
- [ ] K8 dial components completely removed from DOM and styles
- [ ] Data health section reports feed age, surveillance status, and build session
- [ ] Zero console errors on full breadth page interaction  
**Verification:**
- [ ] `node tools/breadth_command_test.cjs` passes
- [ ] Visual capture of breadth page at 1600x1000 viewport  
**Dependencies:** Task 7  
**Files touched:**
- `ui/js/breadth_command.js`
- `ui/css/app.css`
- `tools/breadth_command_test.cjs`  
**Estimated scope:** Large

---

### Checkpoint 4: Explore & Breadth Complete
- [ ] Explore router switches between screens seamlessly
- [ ] Breadth screen displays modern chart-based analytics with dials deleted

---

### Phase 5: Positions & Journal Engine (Step 6)

#### Task 9: Journal Client & Local Storage Persistence (Step 6.1 / D6)
**Description:** Implement trade logging workflow allowing users to log positions directly from Focus plan rows, drawer, or positions container. Enforce honest position tracking: open positions store `lastClose: null` and never render speculative unclosed P/L. On close, require explicit exit price and compute signed R multiple (or explain absence for inverted stops).  
**Acceptance criteria:**
- [x] Positions can be logged with shares, entry price, and stop
- [x] Open positions render zero P/L and survive page reload
- [x] Closing a position computes correct rupee P/L and R multiple
- [x] Inverted stop (stop > entry) publishes rupee P/L but suppresses R multiple with explicit explanation  
**Verification:**
- [x] `node tools/journal_probe.cjs` passes all scenarios (log, reload, close, inverted stop, normal R)
- [x] `tools/desk_v2_gate.py` Step 6 live assertions pass 100%  
**Dependencies:** Task 4  
**Files touched:**
- `ui/js/journal.js`
- `tools/journal_probe.cjs`  
**Estimated scope:** Medium

#### Task 10: Nightly Position Engine & Payload Integration (Step 6.2–6.4 / D6)
**Description:** Implement builder-side journal ingestion from `design/data/journal.jsonl`. Implement the 7 nightly next-action rules (trigger checks, stop checks, trail recommendations, time stops) and emit M rows into the payload. Add unit test suite `tools/test_positions.py`.  
**Acceptance criteria:**
- [ ] `build_theme_matrix.py` reads `design/data/journal.jsonl` if present
- [ ] 7 next-action rules implemented and covered by `tools/test_positions.py` fixtures
- [ ] M rows on `#today` populate from builder payload when positions exist  
**Verification:**
- [ ] `python tools/test_positions.py` passes all 7 rules
- [ ] Test build with synthetic journal displays expected next actions on `#today`  
**Dependencies:** Task 9  
**Files touched:**
- `build_theme_matrix.py`
- `tools/test_positions.py`
- `ui/js/today.js`  
**Estimated scope:** Medium

---

### Checkpoint 5: Positions & Journal Complete
- [ ] Trade logging, persistence, and closing operate with complete mathematical integrity
- [ ] Nightly position engine updates active trades deterministically

---

### Phase 6: Final Acceptance & Engine Lane (Step 7 & Part D)

#### Task 11: Production Build & Full Gate Acceptance (Step 7 / D7)
**Description:** Execute full production build for 2026-09-25. Run comprehensive verification battery (`desk_v2_gate.py`, `desk_audit.cjs`, Playwright visual captures). Ensure 0 console errors, 0 manifest violations, and compliance with all house constraints.  
**Acceptance criteria:**
- [ ] Production build generates fresh artifact newer than all source files
- [ ] `python tools/desk_v2_gate.py` passes 138/138 assertions
- [ ] Final audit screenshots captured for TODAY, Drawer, All setups, and Breadth  
**Verification:**
- [ ] `python tools/desk_v2_gate.py` exit code 0
- [ ] Checkpoint log recorded in `SatMaps/design/MODEL_WORK_LOG.jsonl`  
**Dependencies:** Tasks 5, 8, 10  
**Files touched:**
- `market_map_2026-09-25.html`
- `design/MODEL_WORK_LOG.jsonl`
- `design/ORCH_LEDGER_NUMBERS_2026-09-26.md`  
**Estimated scope:** Small

#### Task 12: Engine Lane Simulation & Edge Table V2 (Part D)
**Description:** Execute quantitative engine pipeline: join `history/regime_16y.parquet` `regime_fc` into `tools/trade_sim.py`; apply episode deduplication (1 signal per sym x family within 10 sessions); run full 16-year simulation across E1–E3 x P1–P7 writing `history/trades_16y.parquet`; generate `design/REPORT_EDGE_TABLE_V2_2026-09-26.md` with 90% block-bootstrap CI and liquidity subsets. Mark old report INVALID.  
**Acceptance criteria:**
- [ ] Signal tape joined with `regime_fc`
- [ ] Episode deduplication enforces 10-session window
- [ ] `history/trades_16y.parquet` generated from full run
- [ ] `design/REPORT_EDGE_TABLE_V2_2026-09-26.md` authored with validation CIs
- [ ] `REPORT_EDGE_TABLE_2026-09-26.md` marked INVALID at top  
**Verification:**
- [ ] `python tools/test_trade_sim.py` passes
- [ ] Parquet file exists and contains valid trade records  
**Dependencies:** Task 1  
**Files touched:**
- `tools/trade_sim.py`
- `design/REPORT_EDGE_TABLE_2026-09-26.md`
- `design/REPORT_EDGE_TABLE_V2_2026-09-26.md`  
**Estimated scope:** Large

---

## Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Multiple builds clashing | High | Single writer rule: never run concurrent builds; run sequentially with explicit session checks. |
| Stale probe reports passing gates | High | `desk_v2_gate.py` checks probe artifact size and name against exact HTML on disk; fails if mismatched. |
| Inverted stops generating false R | High | DEC-016 logic enforces positive delta `(entry - stop > 0)`; publishes rupee P/L with plain English reason if inverted. |
| Bloated HTML artifact size | Medium | Keep single-file artifact budget under control; purge dead SVG/canvas objects and prune unneeded cargo. |
| 16-year simulation resource hog | Medium | Run engine lane with optimized parquet batching; verify deduplication logic prior to full run. |

## Open Questions

- Owner decision on Edge Table v2 verdicts: UI defaults currently stay `not validated` pending owner confirmation of quantitative results.
