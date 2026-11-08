# SatMaps Aesthetic Preview Parity — Baseline & Discrepancy Map (2026-10-02)

**Attribution-ID:** `attr-satmaps-aesthetic-discrepancy-map-20261002-001`  
**Author:** Aesthetic Implementation Agent (Antigravity / Gemini 3.8 Flash)  
**Governing Hand-off:** `SatMaps/design/HANDOFF_AESTHETIC_PREVIEW_PARITY_2026-10-02.md`  
**Platform Scope:** PC/Laptop Only (`PLATFORM_SCOPE_PC_ONLY_2026-10-01.md`)  
**Pinned Candidate Baseline:** `views/staging/market_map_pc_usable_consolidated_20261002.html`  
**Candidate SHA-256:** `1B65D34C6A06B63E1116027A08D88CC1795C002EF3845CF26C1AB9ECC9108DB8` (31,093,074 bytes)  
**Historical Evidence Captures:** `views/audit/visual_v1_step5_root_20260930/drawer-states/current.png`, `views/audit/visual_v1_b6d44_root_20261001/lab-desktop.png`  
**Current Baseline Captures:** `views/audit/visual_fidelity_20261002_match/` (`01_today.png`, `01_card.png`, `03_drawer.png`, `05_map.png`)  

---

## 1. Executive Summary & Lane Discipline

Per owner direction and DEC-061, the product must **look like the approved previews**, eliminating both the cluttered stock chart and the non-conforming report-style Lab/heatmap. Feature work continues under Luna's lane; this aesthetic audit and patch are prepared under strict single-writer discipline. All financial mathematics, risk budgeting, and level definitions (`ui/js/levels.js`) remain 100% read-only.

This discrepancy map audits every major assigned surface against its approved reference artboard at desktop (1600×1000) and laptop (1280×800) viewports, identifying root causes and required layout/CSS/DOM fixes.

---

## 2. Multi-Surface Discrepancy Audit

| # | Surface / Screen | Approved Reference | Actual Baseline State | Observed Discrepancy & Root Cause | Severity | Fix Strategy & Target Owner |
|---|---|---|---|---|---|---|
| **D-01** | **Stock Drawer: Chart Anatomy & Candlesticks** | `design/previews/screens/03_stock_drawer.png`, `16_Drawer_night.png`, `newsprint_screens.html` (#screen-03) | `views/audit/visual_fidelity_20261002_match/03_drawer.png` | **Cluttered indicators & candle scaling:** Older builds rendered EMA, AVWAP, base box, and tight zones on top of the drawer chart. In the latest build, candle bodies appear as thin vertical ticks rather than distinct paper/ink boxes. Up-candles require hollow paper fill with 1px ink border; down-candles require solid red fill with 1px ink border. | **High** | In `ui/js/chart_tv.js`, enforce `applyDrawerChartChrome()`: default EMA/AVWAP/Vol/Base layers OFF in drawer; ensure minimum candle body width (barSpacing ≥ 7px in drawer recent window); align candle border/wick colors with tokens. (Aesthetic lane) |
| **D-02** | **Stock Drawer: Right Label Gutter** | `03_stock_drawer.png`, `newsprint_screens.html` lines 1520–1536 | `visual_fidelity_20261002_match/03_drawer.png` | **Inconsistent label stacking & typography:** Target/Trigger/Stop tags in the drawer gutter are single-line strings (`TRIGGER ₹1564.3`) rather than the approved two-line stack: line 1 = 10px bold uppercase label (`TARGET` / `TRIGGER` / `STOP`), line 2 = 11px monospace numeric value (`1989.70` / `1803.40` / `1758.10`), preceded by leader dot (`r=2.5`) and horizontal level guide lines. | **High** | In `ui/js/chart_tv.js` `drawDrawerGutterTags()`, format tags into two lines: name (10px bold in level color) and price (11px mono), with circle marker at plot boundary (`plotRight`). (Aesthetic lane) |
| **D-03** | **Stock Drawer: Risk / Reward Bar** | `03_stock_drawer.png` | `visual_fidelity_20261002_match/03_drawer.png` | **Marker shape & caption styling:** Caption reads `RISK / REWARD · LAST CLOSE ₹...` with a blue SVG triangle embedded inside the bar rather than a dedicated black ink indicator `▼` with uppercase caption `RISK / REWARD · ▼ LAST CLOSE ₹1784.00`. Red and green segment heights are 22px, with clean white text (`−₹risk · 1R` / `+₹reward · x.xR`). | **Medium** | In `ui/js/app.js` `paintPriceRuler()`, update marker geometry and caption to match `03_stock_drawer.png` SVG structure; ensure no target renders as diagonal hatched strip. (Aesthetic lane) |
| **D-04** | **Stock Drawer: 2×2 Decision Ticket** | `03_stock_drawer.png` | `visual_fidelity_20261002_match/03_drawer.png` | **Ticket layout & hidden progress bars:** Older builds injected four bulky progress-bar tracks (`ticket-viz`) and secondary gauges (`d-clrange`, `d-atrext`) that turned the ticket into a wall of bold text. `hero.css` patched this with `display: none !important`, but DOM emission and spacing should be clean and native. 4 cells must display 11px uppercase label + 22px bold primary numeral (or clean prose for Exit). | **Medium** | Reconcile `ui/js/app.js` `presentSignalPlanTickets()` and `shell.html`: ensure clean 2×2 grid with `E3 LIMIT ENTRY` \n `₹...`, `STOP (PIVOT LOW)` \n `₹... · %`, `SIZE` \n `... sh · risk ₹...`, `EXIT` \n `1/3 at +1R · ...`. Clean `WHY` (3 bullets) and `ALERTS` with `COPY` button. (Aesthetic lane) |
| **D-05** | **Lab: Overview (18a)** | `design/previews/screens/18a_Lab_overview.png`, `newsprint_lab.html` (#ab-18a) | `views/audit/visual_v1_b6d44_root_20261001/lab-desktop.png` | **CRITICAL: Unapproved report-style layout:** `ui/js/lab.js` and `ui/css/lab.css` implemented a generic text report with tabs `[Queue] [Self-check] ...` rather than the approved artboard: missing top warning banner (`ENGINE NOT SAFE ...`), missing 4-stage promotion funnel (`1 · SHADOW`, `2 · ADVISORY`, `3 · GATE`, `4 · RETIRED`), and missing 8-column categorized queue board (`POLICY`, `OVERLAY`, `CELL`, `FEATURE`, `REGIME`, `DETECTOR`, `STUDY`, `PROCESS`) with `.qc` status cards. | **Critical** | Rewrite `renderQueue()` in `ui/js/lab.js` and replace `ui/css/lab.css` with the canonical styles from `newsprint_lab.css`. (Aesthetic lane) |
| **D-06** | **Lab: Edge-Table Heatmap (18e)** | `design/previews/screens/18e_Lab_edge_heatmap.png`, `newsprint_lab.html` (#ab-18e) | `views/audit/visual_v1_b6d44_root_20261001/lab-desktop.png` | **CRITICAL: Missing 2D Heatmap matrix & inspector:** The current implementation renders a flat HTML table (`lab-policy-matrix`) without the approved 2D matrix anatomy: Setup Families vs Regimes × Entry Styles, cell aspect ratio, green fill for positive net-R KEEP, diagonal hatch for unknown/insufficient, blue active selection ring, and the right-hand inspector panel (`SELECTED`, `HOW TO READ`, `SYNC`). | **Critical** | Rewrite `renderEdgeReport()` in `ui/js/lab.js` to emit the approved 2D heatmap matrix and inspector pane using tokens from `newsprint_lab.css`. (Aesthetic lane) |
| **D-07** | **Lab: Sub-surfaces (18b–18d, 18f–18g)** | `design/previews/screens/18b`–`18g` | `visual_v1_b6d44_root_20261001/lab-desktop.png` | **Inconsistent framing & missing illustrative stamps:** 18b (forest plot) lacks era bars and proper CI alignment; 18c/18d lack explicit `ILLUSTRATIVE` framing stamps for unrun comparisons; 18f (shadow gallery) and 18g (ledger timeline) use ad-hoc report lists rather than newsprint card containers. | **Medium** | Realign 18b–18g renderers in `ui/js/lab.js` to match the exact DOM structure and status stamps from `newsprint_lab.html`. (Aesthetic lane) |
| **D-08** | **TODAY: Card Hero & Stock Chips** | `design/previews/screens/01_TODAY.png`, `02_TODAY_hover_tooltip.png` | `visual_fidelity_20261002_match/01_today.png`, `01_card.png` | **Missing sequence strip & chip clipping:** Theme cards in the actual build lack the 20-session theme sequence strip (`.sm-seq`) at the bottom of the card. Some stock chips exhibit font clipping at the top of tickers when line-height is too tight. | **Medium** | In `ui/js/app.js` and `ui/css/hero.css`: enforce `line-height: 1.25` on `.sm-chip-tag`; restore the 20-session sequence strip at the base of theme cards; keep max-2 top-right glyphs (`EP`, `IPO`, `E`, `■`, `·`) and 5-segment persistence strip. (Aesthetic lane) |
| **D-09** | **TODAY: Right Rail Tabs & Moves Entries** | `01_TODAY.png`, `01b_Moves_strip_closeup.png`, DEC-060 | `visual_fidelity_20261002_match/01_today.png` | **Rail density & tag clutter:** Rail tab header uses `MOVES` and `PLANS` (conforming to DEC-060). However, the Moves rows render boxed developer tags (`FORMATION`, `Breakout`, `withheld`) that create visual noise compared to the clean multi-clock glyphs and burst-share bars in the reference. | **Low** | In `ui/js/today.js`, simplify Moves row tags into plain muted text; preserve all five Moves rows and both tabs per DEC-060. (Aesthetic lane) |
| **D-10** | **Night Edition: Contrast & Semantics** | `design/previews/screens/15_TODAY_night.png`, `16_Drawer_night.png`, `18a_Lab_overview_night.png`, `18e_Lab_edge_heatmap_night.png` | Prior audit `visual_v1_71f_root_20261001` | **Night contrast compliance:** Prior root reviews noted pale Last canvas text and unreadable Breadth neutral cells. Contrast must measure ≥ 4.5:1 for every text pair in dark mode. Card flags in Night must render as newsprint bars with black text. | **High** | In `ui/css/app.css` and `ui/css/lab.css`, ensure composite tokens resolve cleanly under `[data-theme="dark"]` and `html[data-theme="signal"][data-edition="night"]`. (Aesthetic lane) |

---

## 3. Discrepancy Severity Distribution

- **Critical (2):** D-05 (Lab 18a overview layout/funnel/board), D-06 (Lab 18e Edge Heatmap matrix & inspector).
- **High (3):** D-01 (Drawer chart anatomy & candles), D-02 (Drawer right label gutter stacking), D-10 (Night Edition contrast).
- **Medium (4):** D-03 (Risk/reward bar markers & caption), D-04 (2×2 decision ticket clean-up), D-07 (Lab 18b–18g sub-surfaces), D-08 (Theme card sequence strip & chip line-height).
- **Low (1):** D-09 (Right rail Moves row tag clutter).

---

## 4. Protected Analytical & Structural Boundaries

1. **`ui/js/levels.js`:** 100% READ-ONLY. No alterations to `planFor()`, `computeLevels()`, entry/stop/target formulas, position sizing, or risk allocations.
2. **Cards / Flow / Map / Breadth:** Preserve existing data contracts, point counts, particles, and interactive tooltips. Flow renderer is strictly preserved and reskinned; defective E01 simulation is never imported.
3. **Tabs Contract (DEC-060):** Retain TWO Moves/Plans tabs with all FIVE Moves entries.
4. **Platform Scope:** PC/Laptop only (`PLATFORM_SCOPE_PC_ONLY_2026-10-01.md`). No mobile breakpoints or touch-specific layouts.
5. **Single-Writer Rule:** All code changes are produced as an isolated aesthetic patch, delivered to root/orchestrator for verification and merge.
