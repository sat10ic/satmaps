# SatMaps Build Graph & Visual Screen Audit (All Closed Gates)

Attribution-ID: attr-satmaps-audit-fullgraph-20261004-001

**Date:** 2026-10-04  
**Audit Scope:** All closed gates (**G0, G1, G4, G5, LIVE, G6** — 31 `DONE` nodes) in `SatMaps/design/build_graph_spec_v1.json`, plus comprehensive visual inspection of all screens and primary UI components.  
**Audit Artifacts:** Headless Playwright Chromium captures (1600×1050 and component viewports) in `SatMaps/views/audit/full_graph_audit_20261004/`.

---

## 1. Executive Summary & Graph Health

```
Total Nodes: 63 | DONE: 31 | RUNNING: 3 (S-16, S-47, S-48) | BLOCKED: 1 (S-38) | TODO: 28
```

* **Contract Integrity:** 30 of 31 `DONE` nodes strictly satisfy the evidence existence test.
* **Gate Violation Found (S-33):** Node `S-33` recorded descriptive prose with parentheticals instead of file paths in its `evidence` array, causing `python design/spec_loop.py --verify` to report `missing artifact` and trigger automated demotion to `TODO`.
* **Visual Audit Result:** The core Newsprint aesthetic (masthead, ladders, cards, and Day/Night editions) is sharp and distinctive. However, **critical visual regressions** exist on recent staging builds:
  1. **Raw 16-decimal IEEE floating-point leak** in S-41 member table (`5.509887962314768`).
  2. **Severe label clipping and suffix collision** in S-44 breadth heatmap (`Commoditi... lates`).
  3. **Stuck focus rings & header text truncation** across S-32 and S-44 stat bars (`STOCKS ABOVE 50-DAY MOVING AVER...`).

---

## 2. Gate-by-Gate Code & Contract Audit

| Gate | Nodes Audited | Status | Findings / Violations |
| :--- | :--- | :--- | :--- |
| **G0: Preflight & Adjudication** | `S-01`, `S-02` | **PASS** | Hashes, runtime dependencies (Playwright 1.62.1), and DEC-001..018 grants verified. |
| **G1: Discovery & Ranking** | `S-03`, `S-04`, `S-05`, `S-06`, `S-07`, `S-15` | **PASS** | Moves strip ranking verified (23/23 pass); Sugar/Welspun receipts intact; theme bump chart 27/27 cold report passes. |
| **G4: Integration & Formatting** | `S-12` | **PASS** | Industry-join whitespace bug resolved; single-space sub count verified. *(Note: S-28 final sweep remains TODO)*. |
| **G5: Visual Design & Effects** | `S-08`, `S-09`, `S-10`, `S-11`, `S-13`, `S-14`, `S-14b`, `S-14c`, `S-14d`, `S-14e`, `S-14f`, `S-46` | **PASS** | Night contrast $\ge 5.08:1$; Space Grotesk fonts embedded offline (152KB); drawer morph 10-frame transition verified; DEC-053 bounded effects accepted. |
| **LIVE: Shortlist & Delivery** | `S-30`, `S-31`, `S-32`, `S-33` | **DEFECT on S-33** | `S-30`–`S-32` pass. `S-33` fails graph verification due to malformed evidence paths (see Section 4). |
| **G6: Descriptive Labs & Lineage** | `S-35`, `S-36`, `S-41`, `S-42`, `S-43`, `S-44` | **PASS (Code) / DEFECT (UI)** | Provenance, payload hashes, and cold test oracles pass. Visual rendering exhibits decimal leaks and clipping. |

---

## 3. Screen-by-Screen Visual Audit & Defect Log

### A. Screen 01 / 01b: Today Hero & Moves Strip
* **Artifact:** `views/audit/full_graph_audit_20261004/screen_01_today_hero.png`, `screen_01b_moves_strip.png`
* **Observations:**
  * Market regime hero (`BEAR`) with health score (`RED DAY`, score -5, warning) renders cleanly.
  * 6-box moving average ratio ladder (R10, R20, R50, R200, NHNL, 4.5R) provides immediate scanability.
  * Moves Worth Inspection cards (`KABRAEXTRU`, `ARCIL`) display Stage 2 advancing criteria and explicit verification checkmarks (`3/3 evidenced`).
* **Suggested Improvement:** The warning callout box ("Small size, at most 3 new trades...") has identical left padding to the outer frame; add a 2px left accent border (`var(--warn)`) to improve hierarchy.

### B. Screen 05 & 06: Map Treemap & Flow Scatter
* **Artifact:** `views/audit/full_graph_audit_20261004/screen_05_map_treemap.png`, `screen_06_flow_violin.png`
* **Observations:**
  * Treemap scales effectively across Services, Consumer Discretionary, FMCG, and Commodities.
  * Flow violin plot with turnover-sized dots (e.g. `KAYNES` ₹372.09 Cr tooltip) accurately separates positive vs negative return momentum.
* **Defect:** On Screen 05 (Treemap), sub-industry labels inside narrow tiles (`Refineries &am`) have unescaped HTML entities or truncated text.
* **Suggested Improvement:** Sanitize ampersands (`&amp;` $\to$ `&`) and ensure `text-overflow: ellipsis` on nested treemap tiles.

### C. Screen 15: Today Night Edition
* **Artifact:** `views/audit/full_graph_audit_20261004/screen_15_today_night.png`
* **Observations:**
  * Strict contrast ratio compliance: deep black background `#000` with muted gray grid borders and high-visibility neon accent fills (`var(--blue)`, `var(--up-fill)`).
  * Moves strip cards maintain crisp separation without color bleed.

### D. Staging S-41: Selected Sector/Theme Cohort
* **Artifact:** `output/playwright/s41_theme_cohort_20261003_luna02-sector-1600.png`
* **CRITICAL DEFECT — Unrounded Float Leak:**
  * In the right member table (`Selected group members`), column `Daily ATR` leaks raw IEEE 754 floating point numbers directly to the UI:
    * `OILCOUNTUB`: `5.509887962314768`
    * `ABAN`: `1.3719384288655185`
    * `COALINDIA`: `-0.0026148149294874033`
    * `VEEDOL`: `-1.282482020127883`
* **Correction Required:** Clamp all ATR output values via `val.toFixed(2)` or `formatAtr(val)`.

### E. Staging S-44: Breadth Detail & Sector Share
* **Artifact:** `views/audit/full_graph_audit_20261004/staging_s44_breadth.png`, `output/playwright/s44_breadth_detail_20261003_luna01-full-1600.png`
* **CRITICAL DEFECT — Label Truncation & Suffix Collision:**
  * In *Section 7: SECTOR SHARE · ABOVE 50-DAY AVERAGE*, the left sector list displays:
    `Healthcare lates`, `Energy lates`, `Commoditi... lates`, `Industrials lates`, `Financial S... lates`.
  * The label string `"latest"` was improperly concatenated or clipped into `"lates"`, and collides into sector titles (`Commoditi...`), even though there is over 400px of open horizontal whitespace.
* **CRITICAL DEFECT — Stat Bar Text Truncation:**
  * In the top stat bar, fourth box: `STOCKS ABOVE 50-DAY MOVING AVER... 26.5%`.
* **Correction Required:**
  1. Increase sector label container width from `120px` to `180px`.
  2. Move `"latest"` into a dedicated column header or separate badge.
  3. Shorten the stat bar label to `ABOVE 50 DMA` (matching Screen 01).

### F. Staging S-43: 8-Week Pivot Hypothesis Registration
* **Artifact:** `views/audit/full_graph_audit_20261004/staging_s43_hypothesis.png`, `output/playwright/s43_hypothesis_registration_20261003_luna03-full-1600.png`
* **Defect — Card Header Overlaps & Stuck Outline:**
  * In the 18A Lab overview board, multiple queue cards in Column 1 have top text collision (`+ 2% hard-stop fallback...`).
  * The `#85` hypothesis registration panel has an unstyled browser blue focus outline around `<summary>`.
* **Correction Required:** Add `line-height: 1.35; margin-top: 2px` on `.qc .i` and `outline: none` on `<details summary>` with custom chevron rotation.

### G. Staging S-32: Live Shortlist Monitor
* **Artifact:** `views/audit/full_graph_audit_20261004/staging_s32_shortlist.png`
* **Defect — Prominent Focus Ring & Unformatted Dashes:**
  * The expandable bar (`▼ Review sampled observations`) loads with an active full-width blue outline ring.
  * Columns `DISTANCE IN DAILY RANGE UNITS (ADR)` and `PRICE RISING?` show unstyled raw dashes (`—`) without explanatory tooltips or muted formatting.

---

## 4. Component-by-Component Audit

| Component | Audit Artifact | Visual Evaluation | Improvements |
| :--- | :--- | :--- | :--- |
| **Masthead** | `comp_masthead_today.png` | **Excellent.** Authentic newspaper banner, blue brand box, clear EOD timestamp and shortcut badges (`Ctrl K`, `Words/Numbers`). | None. Ready for production. |
| **Lab Ladder** | `comp_lab_ladder.png` | **Good.** 4-stage funnel (1·Shadow $\to$ 2·Advisory $\to$ 3·Gate $\to$ 4·Retired) with active funnel breakdown bar. | Add a tooltip showing count breakdown (`K 1 · INS 1 · BLK 24 · QUE 56`). |
| **Queue Cards** | `comp_lab_queue_cards.png` | **Good.** Rest, hover, and selected states clearly defined. `.st-keep` green bar and `.sm-stamp` give high legibility. | Ensure text length >45 chars uses `text-overflow: ellipsis`. |
| **Glyph Catalogue** | `comp_id_glyph_catalogue.png` | **Excellent.** EP, IPO, E, other setup square, and thin liquidity dot clearly documented with variants. | None. Standard source of truth. |
| **Stock Chips** | `comp_id_chips_surface.png` | **Good.** Compact chip with glyphs aligned top-right, clear symbol ticker, and price delta percentage. | Ensure chip height remains uniform when no glyphs exist. |

---

## 5. Actionable Corrections & Priorities

### Priority 0: Build Graph Contract Fix
In `SatMaps/design/build_graph_spec_v1.json`, update node `S-33` evidence:
```json
// Replace descriptive comments with clean repo file paths:
"evidence": [
  "tools/live_shortlist/delivery.py",
  "tools/live_shortlist/test_delivery.py",
  "views/audit/s33/DRYRUN_SUMMARY.txt",
  "design/RECEIPT_S33_PRIVATE_DELIVERY_20261004.md"
]
```

### Priority 1: Visual Defect Patches in Staging Builds
1. **Patch S-41 Member Table (`ui/js/cohort.js` or inline generator):**
   ```javascript
   // Change:
   td.textContent = row.dailyAtr;
   // To:
   td.textContent = (typeof row.dailyAtr === 'number') ? row.dailyAtr.toFixed(2) : '—';
   ```
2. **Patch S-44 Sector Breadth (`views/staging/s44_breadth_detail_*.html`):**
   * Change label container width from `120px` to `180px`.
   * Remove the clipped `"lates"` string from sector name elements.
   * Rename `STOCKS ABOVE 50-DAY MOVING AVER...` to `ABOVE 50 DMA`.
3. **Patch S-32 Shortlist Overlay (`views/staging/s32_live_shortlist_*.html`):**
   * Add `tabindex="-1"` and `outline: none` to the summary toggle to remove the stuck focus ring on load.

---

## 6. Complete Screenshot Manifest

All 25 captures are stored in `SatMaps/views/audit/full_graph_audit_20261004/`:
* `screen_01_today_hero.png` — Today screen hero & right rail
* `screen_01b_moves_strip.png` — Moves worth inspection close-up
* `screen_03_stock_drawer.png` — Stock inspection drawer
* `screen_05_map_treemap.png` — Market sector treemap
* `screen_06_flow_violin.png` — Flow turnover-sized violin distribution
* `screen_07_breadth.png` — Market breadth overview
* `screen_08_setups.png` — Setup scanner board
* `screen_15_today_night.png` — Today Night Edition (high contrast)
* `lab_s20_identifiers.png` — §20 Identifiers catalogue & chip surfaces
* `lab_18a_overview_board.png` — 18a Lab queue board & ladder
* `lab_18b_row_result_cell.png` — 18b Row result & cell study
* `lab_18c_policy_compare.png` — 18c Policy comparison lane
* `lab_18e_heatmap.png` — 18e Edge-table heatmap
* `lab_ep_news_driven.png` — EP news-driven event board
* `lab_ipo_overview_map.png` — IPO Lab position map & screener
* `staging_s32_shortlist.png` — Live shortlist monitor replay
* `staging_s36_ipo_lab.png` — Descriptive IPO Lab
* `staging_s43_hypothesis.png` — 8-Week pivot hypothesis registration
* `staging_s44_breadth.png` — Descriptive breadth drill-down
* `comp_masthead_today.png` — SatMaps brand masthead & controls
* `comp_market_health_bear.png` — Market health bear regime card
* `comp_lab_ladder.png` — 4-Stage Lab funnel ladder
* `comp_lab_queue_cards.png` — Queue card states (rest, hover, selected)
* `comp_id_glyph_catalogue.png` — Glyph legend table
* `comp_id_chips_surface.png` — Stock chip glyph placement
