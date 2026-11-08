# Master Prompt for Coding LLM — SatMaps Visual Analytics Dashboard Rebuild & Playwright Screenshot Self-Audit

Date: 2026-10-21 (Asia/Calcutta)
Attribution-ID: attr-satmaps-visual-rebuild-graph-20261021-001
Companion Spec: [`SatMaps/design/VISUAL_ANALYTICS_REBUILD_GRAPH_2026-10-21.md`](./VISUAL_ANALYTICS_REBUILD_GRAPH_2026-10-21.md)

---

## Copy-Paste Prompt for Executing LLM

````markdown
# ROLE & MISSION

You are a Principal Frontend & Quantitative Visual-Analytics Engineer executing the **SatMaps Visual Analytics Dashboard & Polymorphic Alpha Engine Rebuild** (`VG-01` → `VG-18`).

Your mission is to upgrade `SatMaps/web` (`c:\Users\satta\Downloads\koreanguy\SatMaps\web`) and its Python data builders (`SatMaps/web/tools/`) from a text-bloated screen collection into a **high-density, zero-prose Visual Analytics Desk & Polymorphic 5-Archetype Alpha Engine** — while **strictly preserving the authentic `SatMaps/web` Newsprint v3 shell, DOM hierarchy, and brutalist design language** (`#F4F1EA` newsprint, `#FFFDF7` paper, `#121212` ink, `#1F3BFF` electric blue, `#007A50` up, `#C8102E` down, `#955300` warn, `2px solid #121212` borders, P12 `>= 11px` font-size floor).

**IRON LAW OF THIS SESSION:**
You are **FORBIDDEN** from claiming any screen, component, or preview is complete until you have:
1. Rendered it in headless Chromium via Python Playwright (`1600×1150`),
2. Run the automated DOM Bounding-Box, STE100 & Density Verifier (`SatMaps/web/tools/visual_self_audit.py`) with `0` errors (`jsErr=0 smallFont=0 svgClip=0 overlap=0 steViol=0 denseCard=0`), AND
3. **Visually inspected every rendered PNG screenshot yourself using your image-viewing tool (`view_file` / `read_image`)** against the 12-Point Visual Audit Rubric.

**MANDATORY ASD-STE100 PLAIN-LANGUAGE & LOW-DENSITY VISUAL DASHBOARD BAR (`DEC-071`, `DEC-103`, `DEC-106`):**
1. **Single-Line STE100 Sentences (`<= 16 words` per `.ste-line`):** Every panel and card gets **at most ONE short sentence** in plain English (`"68% of tracked stocks trade above their 50-day average price."`, `"Price is 0.6% below the ₹5,420 buy point after three tighter pullbacks."`). Put all formula/methodology text inside collapsed `<details class="ste-details"><summary>How this is measured</summary><p>...</p></details>`.
2. **Zero Raw Schema Keys or Unexplained Jargon:** Never print `readyRaw`, `almostRaw`, `selectionRejected`, `dEpPivot`, `dEpStop`, `dIpoPivot`, `dIpoStop`, `OPR/MA200`, `VOSR`, `FHAR`, `VDU`, `bullPP`, or `HVQ63` in visible UI.
3. **Zero Badge Soup & Zero Boxes-Inside-Boxes:** Maximum 2 status badges per card; replace 5–8 cramped pills with 2–3 clean horizontal progress/score bars (`Base Tightness`, `Trend Strength`, `Buyer Volume`) and a filled two-segment risk/reward bar (`DEC-106`).
4. **True Visual Analytics Dashboard (`>= 70%` Visual Pixel Share):** Lead every screen with spacious comparative SVG charts (Horizontal Group Gain & Breadth Bars, 2D Volume vs Gain Scatter, 4-Quadrant RRG + Multi-Period Dumbbell Chart, Universe Screening Funnel Bar, Base Tightness Scatter, Setup Pattern Comparison Bars, Annotated Gap/IPO Base Charts, Volume-by-Price Supply Histogram, and Quarterly Operating Profit Bars).

---

## 1. MANDATORY GROUND-TRUTH FILES TO READ FIRST

Before writing a single line of code, inspect these files:

1. **The Build Graph Specification (`VG-01` .. `VG-18`):**
   - `c:\Users\satta\Downloads\koreanguy\SatMaps\design\VISUAL_ANALYTICS_REBUILD_GRAPH_2026-10-21.md`
2. **Original `SatMaps/web` Reference Baseline Screenshots (View with `view_file`!):**
   - `TODAY`: `c:\Users\satta\Downloads\koreanguy\SatMaps\web\audit_20261010\setups\align\after\v_today.png` and `c:\Users\satta\Downloads\koreanguy\SatMaps\web\audit_20261010\breadth\build_v2\v2_today.png`
   - `MAP`: `c:\Users\satta\Downloads\koreanguy\SatMaps\web\audit_20261010\setups\align\after\v_map.png`
   - `SETUPS`: `c:\Users\satta\Downloads\koreanguy\SatMaps\web\audit_20261010\setups\align\after\fix_setups.png` and `c:\Users\satta\Downloads\koreanguy\SatMaps\web\audit_20261010\setups\build\00_full.png`
   - `STOCK EDGE DRAWER`: `c:\Users\satta\Downloads\koreanguy\SatMaps\web\audit_20261010\setups\build\04_stock_panel.png`
   - `EP`: `c:\Users\satta\Downloads\koreanguy\SatMaps\web\audit_20261010\setups\align\after\v_ep.png`
   - `IPO`: `c:\Users\satta\Downloads\koreanguy\SatMaps\web\audit_20261010\setups\align\after\v_ipo.png`
   - `FLOW`: `c:\Users\satta\Downloads\koreanguy\SatMaps\web\audit_20261010\setups\align\after\v_flow.png`
3. **Original `SatMaps/web` Source & Stylesheets:**
   - Stylesheets: `SatMaps/web/src/views/today/newsprint_screens.scoped.css`, `today.css`, `leaders/leaders.css`, `edge/edge.css`, `views/setups/setups.css`, `focus.css`, `advisor.css`, `views/map/map.css`, `views/ep/ep.css`, `views/ipo/ipo.css`, `components/readings/readings.css` (and compiled bundle `SatMaps/web/dist/assets/index-AAGxkP3w.css`).
   - Python Data Builders: `SatMaps/web/tools/build_today.py`, `group_weights.py`, `build_setups.py`, `shared_selection.py`, `advisor_structured.py`.
   - React Views: `TodayScreen.tsx`, `MapScreen.tsx`, `SetupsScreen.tsx`, `focus.tsx`, `advisor.tsx`, `EdgeDrawer.tsx`, `EpScreen.tsx`, `IpoScreen.tsx`, `FlowView.tsx`, `SelectionSummary.tsx`.

---

## 2. EXECUTION ORDER (NODE BY NODE, WAVE BY WAVE)

Execute the 18 nodes in strict dependency order from `VISUAL_ANALYTICS_REBUILD_GRAPH_2026-10-21.md`:

### Wave 0 — Fix Data & Pipeline Contracts (`VG-01` → `VG-04`)
- **`VG-01` (`build_today.py` + `group_weights.py`):** Wire `group_weights.py` into `build_today.py` so `185/185` industries and `59/59` themes in `public/data/today_slice.json` have non-null turnover-weighted returns (`win[p].tw`), `upPct`, `surgeShare`, `vsMarketTw1M`, `reactorTop`, and 4-point `rankTrajectory` (`[3M, 1M, 1W, 1D]`).
- **`VG-02` (`build_setups.py:333` `focus_row()`):** Export `epMeta`, `ipoMeta`, `room` (overhead supply VOSR bins + `firstSupplyPrice`, `firstSupplyR`), `vcpContractions` (`ls-depths` array + `vduRatio`), and `impulseEfficiency` into `shortlist`, `watch`, and `all` in `public/data/setups.json`.
- **`VG-03` (`shared_selection.py` + `build_setups.py`):** Add the 3-Layer Polymorphic Soft-Margin scorer (`softMargin.layerAVetoes`, `softMargin.pillars` 0–100 continuous scores, `softMargin.gates` 5 structured `PASS | NEAR | FAIL` objects, `softMargin.tier` unlocking `NEAR_MISS_READY` setups within 15% of binary thresholds when Layer A is 100% clear) + top-level `gateBottleneck` funnel telemetry.
- **`VG-04` (`build_setups.py`):** Export `setupTypeEdge` (12 setup families with live `triggeredCount`, `winRate1R`, `medianR15d`, `avgRoomR`, `readyCount`, `nearMissCount`) for Panel #8 and `flowCohort` for `FlowView.tsx`.
- **Wave 0 Gate:** Run `pytest` and rebuild `public/data/today_slice.json` and `public/data/setups.json`. Verify `0` missing theme `tw` values and `0` missing `focus_row` geometry keys.

### Wave 1 — Build Shared Zero-Prose Visual Micro-Primitives (`VG-05` → `VG-08`)
- **`VG-05` (`<GatePillStrip />` & `<SoftMarginPillarBars />`):** Replace the 3–5 line English `SelectionSummary` paragraph (`bullPP 2026-07-17...`) with a single `24px`-high 5-Pill Gate Matrix (`[Cap ✓ ₹26kCr]` `[Path ✓ .38]` `[Tight ✓ RMV 18]` `[Vol ~ 5.7%]` `[Room ✓ 3.4R]`) using `.sm-stamp--up`, `.sm-stamp--warn`, `.sm-stamp--down`.
- **`VG-06` (`<TradePlanRuler />` & `<VosrSupplyProfile />`):** Replace the 11-row `<dl class="fz2-dl">` prose table with a `58px`-tall proportional horizontal R-Multiple Execution Ruler (`Stop -1R` red segment | `Trigger 0R` blue divider | `+TargetR` green segment + `1st Supply Ceiling` tick + collision-free `▼ LAST` pointer + `Shares / ₹ Risk` readout).
- **`VG-07` (`<StructureFlowStrip />`):** Replace the 10-sentence `ChartNote` (`chartBrief` + `moneyBrief`) with a `46px`-tall 3-cell visual strip:
  - Cell 1: **SVG VCP Contraction Step-Bars** (`-21% → -10% → -3.8%` shrinking vertical bars + dry-up volume dot).
  - Cell 2: **Delivery & DCR Fill Gauge** (`Deliv 66%` bar vs 50% tick + `DCR 81%`).
  - Cell 3: **Accumulation Surge Tug-of-War Bar** (`5A▲` green vs `1D▼` red).
- **`VG-08` (Responsive 1600px Grid):** Remove `style={{ zoom: z }}` across screens so pointer hit-testing (`getBoundingClientRect()`) and P12 `>= 11px` font sizes remain exact at all viewport widths.

### Wave 2 — Rebuild Core Screens Around Visual Analytics (`VG-09` → `VG-14`)
- **`VG-09` (`TODAY` — `TodayScreen.tsx`):**
  - Preserve `.sm-masthead` + `FreshStrip` + `.sm-statrow` + `.sm-toolbar`.
  - Populate `EmergingStrip` with 4-point **SVG Rank-Climb Sparklines** (`3M → 1M → 1W → 1D`) + surge pills.
  - Keep `LeadersByTheme` (`.lt-board`) dot-matrix with anti-collision label spacing.
  - Populate all `.sm-card` theme cards (`tw` hero return, semicircle Reactor gauge, `VS NIFTY 500 1M` diverging bar, breadth split bar, 4-col `.sm-chips` with `.ls-depths` VCP bars, 20-day `.sm-seq` strip) and remove the repetitive `"AI analysis · Pending"` text banner from every card.
  - Upgrade the Right Rail (`.sm-rail`) with `MarketLine`, soft-margin `Advisor` toggle (`[Ready + Near-Miss]` vs `[Strict 5/5]`), and zero-prose `.fz2-card` Focus Cards.
- **`VG-10` (`MAP` — `MapScreen.tsx`):**
  - Preserve the Squarified Sector › Industry › Stock Treemap (`.mp-map`) and right-rail panels (`What changed this week?`, `Which sectors lead?` 1D/1M/3M dumbbell chart, `Which industries are rising?` 20D rank slope chart).
  - Add `[Treemap]` vs `[4-Quadrant RRG Rotation Map]` toggle in `.sm-toolbar` rendering an interactive SVG JdK Relative Rotation Graph (`RS-Ratio` × `RS-Momentum`, 4 labeled quadrants `POWERING UP`, `COOLING OFF`, `FALLING BACK`, `TURNING UP`, 5-node comet tails with Bezier splines and collision-free labels).
- **`VG-11` (`SETUPS` — `SetupsScreen.tsx` & `focus.tsx`):**
  - Add the interactive **5-Gate Bottleneck Funnel Bar** above Panel #1 (`G1 Cap`, `G2 Path`, `G3 Tightness RMV`, `G4 Volatility ADRMAX`, `G5 Overhead Room`).
  - Keep Panel #1 as the canonical 5-column horizontal row of `.fz2-card` cards (`fix_setups.png`), upgraded with `<GatePillStrip />`, `<TradePlanRuler />`, and `<StructureFlowStrip />` (zero `<dl>` wall, zero `ChartNote` prose).
  - Preserve Panels #2–#7 (`00_full.png`) with label repulsion on Panel #4 (`RISK VS ROOM`) and soft-margin near-miss highlighting on Panel #7 (`WHY THE REST WERE SKIPPED`).
  - Replace the dead `"Backtest pending"` ghost box in **Panel #8 (`WHICH SETUP TYPES WORK IN THIS MARKET`)** with the live **12-Row Setup Family Expectancy & Win-Rate Diverging Bar Matrix** (`VG-04`).
- **`VG-12` (`EdgeStockDrawer` & `BarfiPanel` — `EdgeDrawer.tsx` & `focus.tsx`):**
  - Preserve the `.ed-root` layout from `04_stock_panel.png` (`.ed-head`, `.ed-verdict`, `.ed-signals` 5-card pass/fail gauge strip, `.ed-metrics` 7-card sparkline strip, `.ed-chart` 90-session OHLC chart with volume-event pins).
  - Rebuild `.ed-trio` Box 2 (`BASE, PULLBACK BY PULLBACK`) as an SVG VCP Contraction Step-Chart + Dry-Up Gauge, and Box 3 as the **3-Horizon Alignment Strip (`Weekly` / `Daily` / `15m`) + Live 15m `BarfiPanel` Session Canvas** (`09:30 ORH` dashed band, `Session VWAP` curve, dynamic `BREAK: YES/NO` & `BID: YES/NO` stamps, and Intraday Volume U-Curve).
- **`VG-13` (`EP` & `IPO` — `EpScreen.tsx` & `IpoScreen.tsx`):**
  - Preserve the exact `v_ep.png` and `v_ipo.png` outer layout (5-box `.ep-kpis` / `.ip-kpis` strip, `.ep-bar` / `.ip-bar`, Left `520px` `.ep-list` / `.ip-list`, Right `.iv-grid`).
  - Delete the 5-paragraph prose stack inside every `.ep-row` and `.ip-entry`, replacing it with a 1-line visual strip (`<GatePillStrip compact />` + `EP-AVWAP` / `List-AVWAP` distance pill + `SEBI Lock-In` countdown pill).
  - Add the interactive **Selected EP Structural Chart** (`Day-0 Gap + Anchored EP-AVWAP Curve + Post-EP Tight Flag Box + Overhead Supply Band + <TradePlanRuler />`) and **Selected IPO Lifecycle Chart** (`Listing D1 + Anchored Listing-AVWAP + Primary Base Box + 28px-tall 3-Segment SEBI 30D/90D/180D Lock-In Timeline Bar + <TradePlanRuler />`) at the top of `.iv-grid`.
- **`VG-14` (`FLOW` — `FlowView.tsx`):**
  - Wrap in `.sm-root` Newsprint shell (`v_flow.png`), bind to live `flowCohort` (`VG-04`), and replace the broken `viewBox="0 0 13000 460"` 1D strip with an `880×480` 2D **Compression (`RMV 60 Loose → 5 Tight`) × Leadership (`RS / RVOL`) Scatter** with shaded top-right `Prime Coil Zone` and right-hand inspection table.

### Wave 3 — Polymorphic 5-Archetype Engine & Multimodal AI Advisor Co-Pilot (`VG-15` → `VG-16`)
- **`VG-15` (`advisor.tsx`):** Add the 5-Archetype selector (`EP_DAY1`, `DELAYED_EP`, `IPO_BASE`, `PULLBACK_RECLAIM`, `VCP_BREAKOUT`) + 3-Layer Soft-Margin Pillar Bars (`Layer A 3/3 Vetoes`, `Layer B Compression / Trend-Beta / Participation 0–100 bars`, `AlphaRankScore`).
- **`VG-16` (`StructuredAdvisorSection.tsx` & `EdgeDrawer.tsx`):** Render the 4-Task Multimodal AI Co-Pilot visual panels:
  1. `Task #1`: Core Operating EBITDA vs Other Income stacked bar + 3 forensic filing KPI tiles.
  2. `Task #2`: 4 VLM Chart Audit badges + 4-row VOSR Supply Density horizontal bar profile.
  3. `Task #3`: Directed SVG Ecosystem Sympathy Graph (`Suppliers → Primary Leader → Laggards`).
  4. `Task #4`: 3-Box Adversarial Desk Read (`Convergence Edge`, `Pre-Mortem #1 Kill Risk`, `09:15–15:30 IST Conditional Session Track`).

---

## 3. AUTOMATED PLAYWRIGHT SCREENSHOT & BOUNDING-BOX AUDIT PROTOCOL (`VG-17` & `VG-18`)

After completing each wave (and before final signoff), you **MUST** run the automated Playwright screenshot + DOM geometry verifier AND visually inspect every generated PNG screenshot yourself.

### Step 3.1 — Run the Automated Playwright Audit Script
Run:
```powershell
python c:\Users\satta\Downloads\koreanguy\SatMaps\web\tools\visual_self_audit.py
```
This script:
1. Renders full-page PNG screenshots (`1600×1150` and `1280×900`) of every screen/tab/drawer/mode into `SatMaps/web/audit_visual_rebuild/`.
2. Programmatically checks every rendered screen for:
   - **JS/Console Errors:** Fails if any `pageerror` or `console.error` fires.
   - **P12 Typography Floor:** Fails if any visible DOM node or SVG `<text>` has `computedFontSize < 10.9px`.
   - **Text-on-Text Bounding-Box Collisions:** Computes 2D bounding boxes (`getBoundingClientRect()`) for all visible text leaves, badges (`.sm-stamp`), buttons, and SVG `<text>` nodes; fails and prints the exact colliding text pair if two sibling/chart labels overlap by `> 2px` in both X and Y!
   - **SVG Right-Edge & Container Clipping:** Checks every `<svg>` child `<text>` and `<rect>` against its parent `<svg>` bounding box; fails if any label extends past the SVG right/left/top/bottom edge!
   - **Card Prose Bloat:** Fails if any `.fz2-card`, `.sm-card`, `.ep-row`, or `.ip-entry` contains a continuous prose block `> 160` characters.

### Step 3.2 — Mandatory LLM Vision Inspection Loop (12-Point Rubric)
Passing the script is necessary but **NOT sufficient**. You must call your image-viewing tool (`view_file` / `read_image`) on **every rendered PNG screenshot** in `SatMaps/web/audit_visual_rebuild/` and audit it against this 12-Point Checklist:

1. **Authentic `SatMaps/web` Masthead & Top Chrome:** Does the top of the screen match `v_today.png` / `fix_setups.png` (`SatMaps` blue brand square with 9-dot mark, 9 route tabs `TODAY..COMPARE`, `DATA AS OF...` freshness strip, `.sm-statrow`, `.sm-toolbar`)?
2. **Horizontal Toolbar Integrity:** Are all filter buttons/tabs in `.sm-toolbar` aligned in a clean horizontal flex row? (Zero vertical button stacking bleeding across banners!)
3. **Zero SVG Text-on-Line or Text-on-Candle Collisions:** Look closely at every OHLC chart, volume histogram, scatter plot, and RRG tail map. Does any text label sit on top of a candlestick wick, volume bar, dashed line, or axis rule? If yes, move the label to a dedicated HTML readout bar or add a `145px` right-hand callout gutter.
4. **Zero Right-Edge Callout Clipping:** On `EP`, `IPO`, `SETUPS`, and `EdgeDrawer` charts, do the right-hand price tags (`PIVOT`, `AVWAP`, `STOP`, `TARGET`, `SUPPLY`) have at least `8px` of breathing room inside their `<rect>` and inside the `<svg>` right border?
5. **Trade Plan Ruler (`.an-rr` / `<TradePlanRuler />`) Alignment:** Look at the `▼` Last-Price pointer above the red/green `-1R / +3R` bar. Does the `▼` triangle overlap the word `LAST` (`▼AST CLOSE`)? Does the red `-1R` segment show the true per-share rupee risk (never a buggy `-₹9840`)?
6. **Scatter & RRG Label Separation:** Look at `MAP` RRG, `SETUPS` Panel #4 (`RISK VS ROOM`), and `FLOW` (`Prime Coil Zone`). Are all stock/theme labels separated by at least `16px` vertically with zero overlapping words? Are Y-axis tick labels (`RS 90`, `RS 80`) positioned cleanly to the left of the Y-axis line (`x="68" text-anchor="end"`)?
7. **Visible Track Bars on Timelines & Gauges:** On the `IPO` SEBI Lock-In Expiry Timeline (`D0 → 30D → 90D → 180D`), is the 3-segment `28px`-high horizontal bar visibly rendered with borders, fills, and a `▲ DAY N` marker (never unstyled inline text running together)?
8. **100% Populated Theme & Setup Metrics:** On `TODAY`, do all theme cards show real numeric returns (`+4.8%`), breadth bars (`84% up`), semicircle Reactor dials (`2.3x`), `VS NIFTY 500 1M` bars, and `EmergingStrip` rank sparklines (zero `"–"` or `"Reactor not measured"` placeholders)?
9. **Zero Card Prose Bloat:** Are `SelectionSummary` date paragraphs, `ChartNote` 10-sentence blocks, and `FocusCard` 11-row `<dl>` tables completely replaced by `<GatePillStrip />`, `<TradePlanRuler />`, and `<StructureFlowStrip />`?
10. **Blue Drop-Shadow & Pastel Hygiene:** Is the `4px/6px` `#1F3BFF` shadow restricted strictly to top-level cards (`.sm-card`, `.fz2-card`, `.ep-list`, `.ip-tile`) with zero nested blue shadows inside sub-cells and zero non-token pastel backgrounds?
11. **P12 Typography Readability (`>= 11px`):** Is every axis tick, badge, table cell, and chart annotation crisp and readable at 100% zoom?
12. **Dark Mode (`[data-theme="dark"]`) Parity:** In the dark-mode screenshot, do all SVG backgrounds, text fills, and borders adapt via CSS variables (`var(--paper)`, `var(--ink)`) with zero black-on-black text?

**If ANY item on the 12-Point Checklist fails on ANY screenshot:**
- Fix the CSS/SVG/TSX immediately,
- Re-run `visual_self_audit.py` to regenerate the PNGs,
- Re-view the updated PNG with `view_file` to confirm the fix worked.
- Repeat until 100% of screenshots pass both the automated bounding-box verifier and your visual inspection.

### Step 3.3 — Mandatory Work Log & Attribution
Once all nodes (`VG-01`..`VG-18`) and all screenshots pass verification, append a complete JSONL record to `c:\Users\satta\Downloads\koreanguy\SatMaps\design\MODEL_WORK_LOG.jsonl` with your actual model ID, `host_tool`, `files` touched, `verification_status: "verified"`, and matching `Attribution-ID`.
````
