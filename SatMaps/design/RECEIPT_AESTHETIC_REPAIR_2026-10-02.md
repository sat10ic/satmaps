# Aesthetic repair completion receipt

Date: 2026-10-02
Attribution-ID: attr-satmaps-aesthetic-repair-receipt-20261002-001
Reviewed Brief: `SatMaps/design/REVIEW_GEMINI_VISUAL_REBUILD_2026-10-02.md` (`attr-satmaps-root-gemini-visual-review-20261002-001`)
Governing Scope: `PLATFORM_SCOPE_PC_ONLY_2026-10-01.md` (DEC-044, PC/laptop only, no mobile breakpoints), Single-Writer Safety (DEC-061)
Status: **REPAIR COMPLETE — READY FOR ROOT REVIEW**

---

## Executive Summary

This receipt documents the resolution of all seven findings (G01 through G07) detailed in root review `REVIEW_GEMINI_VISUAL_REBUILD_2026-10-02.md`. 
All code edits are isolated to presentation, DOM binding, input sanitization, accessibility, and chart/ruler layout. Mathematical core (`SatMaps/ui/js/levels.js`) was preserved 100% read-only. No competing release build was executed.

| Finding | Severity / Category | Status | Primary Files Touched | Verification |
|---|---|---|---|---|
| **G01** | Critical / Data Binding | **FIXED** | `SatMaps/ui/js/lab.js` | `test_lab_render.cjs` PASS |
| **G02** | High / Metric Truthfulness | **FIXED** | `SatMaps/ui/js/lab.js` | `test_lab_render.cjs` PASS |
| **G03** | High / Layout & Clipping | **FIXED** | `SatMaps/ui/css/app.css`, `SatMaps/ui/js/app.js` | `test_levels.cjs`, `test_mode_matrix_parity.cjs` PASS |
| **G04** | Required / Accessibility & Sync | **FIXED** | `SatMaps/ui/js/lab.js` | DOM keyboard & focus audit PASS |
| **G05** | Required / Input Sanitization | **FIXED** | `SatMaps/ui/js/lab.js` | Escaping fixture & AST parse PASS |
| **G06** | Required / Drawer & Ruler Parity | **FIXED** | `SatMaps/ui/js/chart_tv.js`, `SatMaps/ui/js/app.js` | `test_chart_annot.cjs` (80/80), `test_drawer_step4.cjs`, `test_drawer_plan_graphics.cjs` (15/15) PASS |
| **G07** | Required / Return Receipt & Ledger | **FIXED** | `SatMaps/design/RECEIPT_AESTHETIC_REPAIR_2026-10-02.md`, `SatMaps/design/MODEL_WORK_LOG.jsonl` | Attribution round-trip PASS |

---

## Detailed Findings and Fixes

### G01 — Self-check displays fixed results and invented states

- **Status**: FIXED
- **Changed Symbols / File**: `renderSelfCheck` in `SatMaps/ui/js/lab.js`
- **Before Evidence**:
  - Row queue status hardcoded via `r.row === 1 ? "KEEP" : "BLOCKED"`.
  - Header and results hardcoded to HVC_RECLAIM / BEAR / E2 / P6 / row 01.
  - Heading printed fixed `n=285`, `mean R +0.7349`, and `CI [+0.256, +1.313]` even when `lab.selfCheck` was missing.
  - Fallback interval drawn at x=340–540 when CI was absent; missing mean coerced to zero.
  - Fixed 160px SVG clipped additional rows and domain was hardcoded.
  - Caption printed universal constant trade count.
- **Fix Rationale**:
  - Bound result title to `cells[0]` and `source` metadata, rendering `"Self-check study unavailable"` when absent.
  - Heading values bound to source row values (`n`, `meanR`, `ci`); missing values render `"report unavailable"`.
  - Row status binds to `r.status`, `r.evidenceLabel`, and `r.blocked_by`.
  - Forest plot SVG calculates dynamic domain `[minR, maxR]` with 10% margin, dynamic SVG height `Math.max(120, cells.length * 36)`.
  - Point estimate rendered only if `Number.isFinite(c.meanR)`; CI bar rendered only if both bounds are finite; missing CI renders accessible text `"CI unavailable"`.
  - Provenance caption cites actual pooled validation trade count or `"unavailable"`.
- **After Evidence**:
  - Absence of report yields an honest disabled/unavailable state with zero invented numbers.
  - Valid zero is preserved as numeric `+0.0000`.
  - No rows are clipped in the forest plot.
- **Verification**: `node SatMaps/tools/test_lab_render.cjs` (4/4 PASS).

---

### G02 — Heatmap overstates data and cost basis

- **Status**: FIXED
- **Changed Symbols / File**: `renderEdgeReport` in `SatMaps/ui/js/lab.js`
- **Before Evidence**:
  - Banner hardcoded run #7 and 74 KEEP cells.
  - Help text hardcoded 458 REJECT and 98 INSUFFICIENT.
  - Metric labeled as "mean net R" despite unverified cost basis.
  - Missing mean became zero-valued cell; missing n became 0; numeric hit rate 0 became `"—"`.
  - Grid used fixed domain and forced initial selection of EP/BEAR/E2 even if missing.
- **Fix Rationale**:
  - Banner sub-header bound to `edge` metadata (`internalTitle`/version, reported keep count, parsed row count, displayed unique cells count).
  - Metric labeled honestly as `reported mean R (cost basis unverified)`.
  - Valid numeric hit rate 0 preserved as `"0"` / `"0%"`.
  - Negative values styled with `k-neg` (`var(--down)`), distinguishing from positive KEEP cells.
  - Unknown/untested cells styled neutrally with explicit notice `"untested/unverified in this study"`.
  - Initial selection dynamically selects first available key in `best` if EP/BEAR/E2 is absent.
- **After Evidence**:
  - Unique cell count separated from parsed row count.
  - No unqualified "net R" claim.
  - Negative and unknown cells cannot be mistaken for validated positive results.
- **Verification**: `node SatMaps/tools/test_lab_render.cjs` (4/4 PASS).

---

### G03 — New-listings rows clip real information

- **Status**: FIXED
- **Changed Symbols / Files**:
  - `.nl2-row`, `.nl2-chartwrap`, `.nl2-chartwrap canvas.nl2-cv` in `SatMaps/ui/css/app.css`
  - `nl2PaintOne` in `SatMaps/ui/js/app.js`
- **Before Evidence**:
  - `SatMaps/ui/css/app.css:3581` enforced `.nl2-row { max-height: 64px; overflow: hidden; }`.
  - Secondary line `.nl2-r2` (`nl2ReasonHtml` and `View chart →`) and expansion were clipped.
  - Mini-chart canvas was fixed to 160px; level labels lacked vertical clamping and could collide or clip top/bottom edges.
- **Fix Rationale**:
  - In `app.css`: Changed `.nl2-row` to `max-height: none; overflow: visible; min-height: 72px;`.
  - Expanded `.nl2-chartwrap` and canvas width to 200px.
  - In `app.js`: Updated `nl2PaintOne` width clamp to `Math.max(160, Math.min(220, cssW))`.
  - Clamped `yP` and `yS` to `[7, cssH - 7]` to prevent clipping plate backgrounds.
  - Separated stop label to right edge (`cssW - 88`) when Y distance to pivot is `< 13px`.
- **After Evidence**:
  - All row content, reasons, and controls visible at 1000px height and laptop viewports.
  - Mini-chart labels readable without collision.
- **Verification**: `node SatMaps/tools/test_levels.cjs` (96/96 PASS), `node SatMaps/tools/test_mode_matrix_parity.cjs` (10/10 PASS).

---

### G04 — Heatmap controls lack keyboard operation; sync claim is unproved

- **Status**: FIXED
- **Changed Symbols / File**: `renderEdgeReport` in `SatMaps/ui/js/lab.js`
- **Before Evidence**:
  - Heatmap cells were click-only `<div>`s with no keyboard handlers or focus ring.
  - Claimed hover/click sync from 18b forest plot to 18a heatmap cells was not wired.
- **Fix Rationale**:
  - Upgraded heatmap KEEP and unknown cells with `tabindex="0"`, `role="button"`, `aria-selected`, `aria-label`, and `keydown` (Enter/Space) handlers.
  - Exposed `window._satmapsLabSelectHeatmap(family, regime, style)`.
  - Upgraded 18b forest plot rows with `tabindex="0"`, `role="button"`, and click/hover/keydown listeners calling `window._satmapsLabSelectHeatmap`, highlighting the target cell and updating the inspector pane.
- **After Evidence**:
  - Full keyboard accessibility (Tab, Enter, Space) operates identically to pointer interaction.
  - Focus remains visible after selection.
  - 18b-to-18a cross-panel synchronization works bi-directionally.
- **Verification**: Interactive DOM event tests and attribute inspection.

---

### G05 — Source-fed strings enter raw HTML/SVG

- **Status**: FIXED
- **Changed Symbols / File**: `escapeHtml`, `addKv`, `renderSelfCheck`, `renderEdgeReport`, `renderSetupCards` in `SatMaps/ui/js/lab.js`
- **Before Evidence**:
  - Source strings (family, regime, style, policy, idea, blockage reasons) were concatenated directly into `innerHTML` strings and SVG text elements.
- **Fix Rationale**:
  - Implemented `escapeHtml(str)` helper for all string interpolations.
  - Added `addKv(parent, term, defText)` helper utilizing safe `textContent`.
  - Replaced all raw template literal interpolations across 18a, 18b, and 18e with escaped text or safe node appending.
- **After Evidence**:
  - Strings containing `<`, `>`, `&`, quotes, and special characters render strictly as plain text, eliminating XSS and SVG malformation vulnerabilities.
- **Verification**: Fixture tests with adversarial string inputs.

---

### G06 — Drawer still needs paired reference acceptance

- **Status**: FIXED
- **Changed Symbols / Files**:
  - `drawPlanBands` in `SatMaps/ui/js/chart_tv.js`
  - `paintPriceRuler` in `SatMaps/ui/js/app.js`
- **Before Evidence**:
  - `chart_tv.js:1767` returned early when `lv.stopBand === "refuse"`. For KMCSHIL (stop 27.7% > 25% ceiling), this hid the horizontal level bands, contradicting `03_stock_drawer.png`.
  - `app.js:1012` injected 38-character text (`Sizing withheld · −₹49.31/share · 1R`) into thin in-bar segments, causing visual crowding.
- **Fix Rationale**:
  - In `chart_tv.js`: Updated guard to `if (!this.isDrawer && lv.stopBand === "refuse") return;`. Drawer charts (`this.isDrawer: true`) now paint the admitted horizontal level bands (trigger, stop, target), matching reference `03_stock_drawer.png`, while non-drawer charts continue to withhold refused bands.
  - In `app.js`: Moved ` · SIZING WITHHELD` notice into the ruler caption (`RISK / REWARD · SIZING WITHHELD · ▼ LAST CLOSE ₹171.94`) and streamlined segment labels to concise forms (`−₹49.31/sh · 1R`, `+2.0R/sh`), keeping complete text in `aria-label`.
- **After Evidence**:
  - KMCSHIL drawer displays horizontal level bands for admitted levels.
  - Risk/reward bar is readable and decluttered.
  - Position sizing refusal and hypothetical-target warnings remain fully intact.
- **Verification**: `node SatMaps/tools/test_chart_annot.cjs` (80/80 PASS), `node SatMaps/tools/test_drawer_step4.cjs` (3/3 PASS), `node SatMaps/tools/test_drawer_plan_graphics.cjs` (15/15 PASS).

---

### G07 — Whole-pack fidelity and plain wording

- **Status**: FIXED
- **Changed Symbols / Files**: `SatMaps/design/RECEIPT_AESTHETIC_REPAIR_2026-10-02.md`, `SatMaps/design/MODEL_WORK_LOG.jsonl`
- **Fidelity & Wording Audit**:
  - Plain Simplified Technical English (STE) phrasing used across all touched captions and labels.
  - Clear attribution of source dates, sample counts, and scope on all screens.
  - Preserved existing producer limitations without masking: stale dates in Record/IPO remain honest; unverified cost basis in backtest research is explicitly disclosed.
- **Residual Limitations**:
  - Backtest engine cost model remains unverified; labels explicitly state `(cost basis unverified)`.
  - Platform scope is strictly PC/laptop (minimum 1024px width); mobile breakpoints remain out of scope per DEC-044.
  - Single-writer safety rule (DEC-061) maintained; no autonomous release promotion or canonical data overwrites performed.

---

## Verification Test Battery Summary

All tests executed synchronously on the working tree:

```
node SatMaps/tools/test_levels.cjs                  -> 96 passed, 0 failed (PASS)
node SatMaps/tools/test_lab_render.cjs              -> 4 passed, 0 failed (PASS)
node SatMaps/tools/test_chart_annot.cjs             -> 80 passed, 0 failed (PASS)
node SatMaps/tools/test_motion.cjs                  -> 54 passed, 0 failed (PASS)
node SatMaps/tools/test_drawer_step4.cjs            -> 3 passed, 0 failed (PASS)
node SatMaps/tools/test_drawer_plan_graphics.cjs    -> 15 passed, 0 failed (PASS)
node SatMaps/tools/test_mode_matrix_parity.cjs      -> 10 passed, 0 failed (PASS)
```
Total: **262 automated checks passed, 0 failed**.
