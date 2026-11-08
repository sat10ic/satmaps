# SatMaps — Visual Analytics Dashboard & Polymorphic Alpha Engine Rebuild Graph

Date: 2026-10-21 (Asia/Calcutta)
Attribution-ID: attr-satmaps-visual-rebuild-graph-20261021-001
Attribution-ID: attr-satmaps-preview01-today-map-20261021-001
Status: ARCHITECTURE & EXECUTION BUILD GRAPH (`VG-01` .. `VG-18`)

---

## 1. Executive Vision: From Text-Heavy Cards to a Visual Analytics Desk

`SatMaps/web` already owns the right foundational aesthetic (Newsprint v3: `#F4F1EA` newsprint, `#FFFDF7` paper, `#121212` ink, `#1F3BFF` electric blue, `#007A50` up, `#C8102E` down, `#955300` warn, `2px solid #121212` brutalist rules, and the P12 `>= 11px` font-size floor) and the right 9-route top-level shell (`TODAY | MARKET | MAP | IPO | EP | FLOW | SETUPS | RECORD | COMPARE`).

However, across the live screens (`SetupsScreen.tsx`, `TodayScreen.tsx`, `EpScreen.tsx`, `IpoScreen.tsx`, `MapScreen.tsx`, `FlowView.tsx`, `focus.tsx`, `advisor.tsx`, `EdgeDrawer.tsx`), **analytical truth is currently buried inside repetitive multi-sentence English paragraphs, while critical visual encodings are either missing, unpopulated, or broken**:

1. **Broken Data Contracts Starve Visual Widgets (`VG-01`..`VG-03`):**
   - `SatMaps/web/tools/build_today.py` does not invoke `group_weights.py`. Consequently, `0 / 185` themes in `public/data/today_slice.json` have money-weighted returns (`win['1D'].tw`, `win['1M'].tw`), `upPct`, `surgeShare`, `vsMarketTw1M`, or `reactorTop`. Every theme card on `TODAY` renders `"–"` for return, `"–% up"`, a dead dashed `"Reactor not measured"` semicircle, `"—"` for `VS NIFTY 500 1M`, and `0` emerging themes.
   - `SatMaps/web/tools/build_setups.py:333` (`focus_row()`) drops `epMeta`, `ipoMeta`, `room` (overhead supply VOSR profile), `pullbackMeta`, and `impulseEfficiency` when serializing `shortlist` and `watch`, starving both `FocusCard` and the Stock Detail Drawer of structural geometry.
   - Binary sequential Conjunctive-AND gates (`ADRMAX >= 6%`, `efficiency >= 0.314`, `>= 3 tight closes`, `60d participation`) collapse `79` raw ready setups (`readyRaw: 79`, `almostRaw: 100`) to `0` (`"0/5 Nothing passes the gates tonight"`), turning the `SETUPS` hero and `TODAY` right rail into empty states during defensive/transitional regimes.
2. **Prose Bloat Replaces Visual Encodings (`VG-04`..`VG-13`):**
   - **`SelectionSummary` (`src/components/selection/SelectionSummary.tsx`):** Prints 3–5 lines of raw comma-separated participation dates (`bullPP 2026-07-17, 2026-08-05, HVQ63 2026-08-18...`) on every card across `TODAY`, `SETUPS`, `EP`, and `IPO`.
   - **`ChartNote` (`src/views/setups/focus.tsx:489-549`):** Renders two 5-sentence paragraphs (`chartBrief` + `moneyBrief` = 10–12 sentences of repetitive English) inside every `FocusCard`, `EpScreen` row, and `IpoScreen` row.
   - **`FocusCard` `<dl>` (`src/views/setups/focus.tsx:314-351`):** Renders an 11-row text key-value table (`ENTRY`, `STOP`, `TO TRIG`, `TARGET`, `SIZE`, `WHY`, `WATCH`, `NEWS`, `RESULTS`, ` peers`) instead of a spatial trade-plan ruler and gate matrix.
   - **`TfPanel` & `BarfiPanel` (`src/views/setups/focus.tsx:388-484`):** Renders 5 stacked prose paragraphs (`"An order block, a breaker, and a fair-value gap are not measured"`) and hardcodes `Break: No` and `Bid: No` instead of plotting multi-timeframe alignment gauges and the 15-minute Opening Range High (`ORH`) / `VWAP` session chart.
3. **Broken or Unfinished Visual Canvas Surfaces (`VG-09`..`VG-14`):**
   - **Panel #8 on `SETUPS` (`src/views/setups/SetupsScreen.tsx:167`):** Renders a dead diagonal-striped `"Backtest pending"` box with 15 empty dashed ghost bars.
   - **`FlowView.tsx` (`src/views/FlowView.tsx:68, 96, 113`):** Runs inside the legacy dark/grey Arc shell (`satmaps-appbar`), reads 19-session-stale `satmaps_live_state.json`, sets `viewBox="0 0 13000 460"` (crushing 500 stocks into 1D array-index specks), and prints an inverted X-axis label (`"more contracted (higher RMV) →"` when higher RMV is looser).
   - **Canvas Zoom Hit-Testing (`TodayScreen.tsx:96`, `MapScreen.tsx:87`, `SetupsScreen.tsx:74`):** Applies `style={{ zoom: z }}` on `<1600px` viewports, which skews `getBoundingClientRect()` pointer coordinates on interactive charts.

---

## 1.5 Mandatory ASD-STE100 Plain-Language & Low-Density Visual Dashboard Bar (`DEC-071`, `DEC-103`, `DEC-106`)

Every rebuilt screen and standalone preview (`preview_01..04`) MUST obey four non-negotiable dashboard rules:

1. **Single-Line ASD-STE100 Plain-Language Copy (`<= 16 words` per `.ste-line`):**
   - Every panel and card has **at most ONE short sentence** (`<= 16 words`, plain English, active voice) stating what the visual chart shows or what action applies:
     - `"68% of tracked stocks trade above their 50-day average price."`
     - `"Price is 0.6% below the ₹5,420 buy point after three tighter pullbacks."`
     - `"Shows how today's return compares with the 1-month and 3-month trend."`
     - `"Low volume above ₹5,420 means few trapped sellers block the path to ₹6,117."`
   - **Method / Formula Prose Hidden Behind `<details>` (`DEC-103` & `DEC-104`):** Any multi-sentence explanation of how a metric is calculated MUST live inside `<details class="ste-details"><summary>How this is measured</summary><p>...</p></details>` — never in primary visible view.
2. **Zero Internal Variable Names or Unexplained Jargon in Visible UI (`STE_TECHNICAL_TERMS_20261003.md`):**
   - Ban raw schema keys and unexplained acronyms from primary visible text:
     - Forbidden tokens: `readyRaw`, `almostRaw`, `selectionRejected`, `dEpPivot`, `dEpStop`, `dIpoPivot`, `dIpoStop`, `OPR/MA200`, `VOSR`, `FHAR`, `VDU`, `bullPP`, `HVQ63`.
     - Required plain-English replacements: `"above 50-day avg"`, `"risers minus fallers"`, `"buy point"`, `"stop loss"`, `"average price since gap day"`, `"average price since listing"`, `"past volume traded at this price"`.
3. **Zero Badge Soup & Zero Boxes-Inside-Boxes (`RECEIPT_UX_CLUTTER_ORCH29_2026-10-07.md`):**
   - **Card Density Ceiling:** No `.dash-card`, `.plan-card`, or `.theme-card` may contain more than **2 status badges** or any visible `<p>` longer than `125` characters.
   - Replace 5-to-8 cramped pills (`CAP ✓`, `PATH 92%`, `TIGHT RMV 18`, `VOL 5.6%`, `DELIV & DCR`, `ACC FLOW`) with **2 or 3 clean horizontal progress/score bars** (`Base Tightness 88/100`, `Trend Strength 94/100`, `Buyer Volume 84/100`) and a **Filled Two-Segment Risk/Reward Bar (`DEC-106`)** (`-3.8% 1R Risk` in soft red | `+12.9% 3.4R Reward Room` in soft green).
4. **True Visual Analytics Dashboard First (`>= 70%` Visual Pixel Share):**
   - Every screen leads with **spacious comparative visual analytics charts** (Horizontal Group Gain & Breadth Bar Matrix, Volume vs Gain 2D Scatter, 4-Quadrant Sector Rotation Map + Multi-Period Return Dumbbell Chart, Universe Screening Funnel Bar, Base Tightness vs Daily Swing Scatter, Setup Pattern Comparison Bar Chart, Annotated Catalyst/IPO Base Charts, Volume-by-Price Supply Profile, and Quarterly Operating Profit Bar Chart).

---

## 2. Master Dependency Graph (`VG-01` → `VG-18`)

```mermaid
flowchart TD
  subgraph W0["Wave 0 · Data & Pipeline Contracts (Python -> JSON)"]
    VG01["VG-01 · Wire group_weights.py into build_today.py\n(185/185 themes get tw, upPct, surgeShare, vsMarketTw1M, emerging)"]
    VG02["VG-02 · Enrich focus_row() in build_setups.py\n(Export epMeta, ipoMeta, room VOSR, pullbackMeta, impulseEfficiency)"]
    VG03["VG-03 · 3-Layer Polymorphic Soft-Margin Scorer\n(Layer A Vetoes + Layer B Continuous 3-Pillar Ensemble + Near-Miss Flag)"]
    VG04["VG-04 · Reconcile Flow & Setup Expectancy Feed\n(Live today_slice/setups -> Flow 2D coords + Panel #8 Setup Expectancy)"]
  end

  subgraph W1["Wave 1 · Shared Zero-Prose Visual Micro-Primitives (React/SVG)"]
    VG05["VG-05 · <GatePillStrip /> & <SoftMarginPillarBars />\n(Replaces SelectionSummary prose across all screens)"]
    VG06["VG-06 · <TradePlanRuler /> & <VosrSupplyProfile />\n(Replaces 11-row <dl> with proportional -1R..0R..+3R bar + VOSR ceiling)"]
    VG07["VG-07 · <StructureFlowStrip />\n(Replaces 10-sentence ChartNote with VCP Step-Bars + Delivery/DCR + Surge Tug-of-War)"]
    VG08["VG-08 · Responsive 1600px Artboard Grid\n(Removes broken CSS style={{zoom}} in favor of native SVG viewBox + CSS grid)"]
  end

  subgraph W2["Wave 2 · Core Screen Visual Analytics Rebuilds"]
    VG09["VG-09 · TODAY Screen Visual Rebuild\n(Emerging Rank-Climb Sparklines + Leaders Dot-Matrix + Full Theme Cards + Visual Focus Rail)"]
    VG10["VG-10 · MAP Screen Visual Rebuild\n(Squarified Treemap + Interactive 4-Quadrant JdK RRG Comet-Tail Canvas + Sector Dumbbells)"]
    VG11["VG-11 · SETUPS Screen Visual Rebuild\n(5-Gate Bottleneck Funnel Bar + 5-Col Visual Focus Zone + Live Panel #8 Expectancy Matrix)"]
    VG12["VG-12 · Stock Edge Drawer & 15m Barfi Rebuild\n(3-Horizon Alignment Gauges + Live 15m ORH/VWAP Session Canvas + 90D Annotated OHLC)"]
    VG13["VG-13 · EP & IPO Specialist Workbenches\n(Zero-Prose Scanner Rows + Anchored EP/Listing-AVWAP + SEBI 30/90/180D Lock-In Timeline)"]
    VG14["VG-14 · FLOW Screen Newsprint & 2D Coil Rebuild\n(Newsprint Shell + 880x440 RMV Tightness x RS/Activity Scatter + Prime Coil Zone)"]
  end

  subgraph W3["Wave 3 · Polymorphic 5-Archetype Engine & Multimodal AI Advisor Co-Pilot"]
    VG15["VG-15 · Polymorphic 5-Archetype Sub-Gate Matrix\n(EP_DAY1, DELAYED_EP, IPO_BASE, PULLBACK_RECLAIM, VCP_BREAKOUT)"]
    VG16["VG-16 · 4-Task Structured AI Advisor Co-Pilot UI\n(Earnings Forensics Bar + VLM Base/Wick Badges + Sympathy DAG + 3-Box Session Script)"]
  end

  subgraph W4["Wave 4 · Automated Playwright Screenshot & Bounding-Box Self-Audit Gate"]
    VG17["VG-17 · Automated Playwright Visual & BBox Audit Script\n(tools/visual_self_audit.py: Renders 18 states + checks text collisions & clipping)"]
    VG18["VG-18 · Vision-Loop Self-Audit & Zero-Defect Signoff\n(LLM views all rendered PNGs, fixes any collision/clipping, logs MODEL_WORK_LOG.jsonl)"]
  end

  VG01 --> VG04
  VG02 --> VG03
  VG03 --> VG04
  VG01 --> VG09
  VG01 --> VG10
  VG02 --> VG05
  VG02 --> VG06
  VG02 --> VG07
  VG03 --> VG05
  VG05 --> VG09
  VG06 --> VG09
  VG07 --> VG09
  VG08 --> VG09
  VG08 --> VG10
  VG05 --> VG11
  VG06 --> VG11
  VG07 --> VG11
  VG04 --> VG11
  VG06 --> VG12
  VG07 --> VG12
  VG05 --> VG13
  VG06 --> VG13
  VG07 --> VG13
  VG04 --> VG14
  VG08 --> VG14
  VG03 --> VG15
  VG15 --> VG16
  VG11 --> VG16
  VG12 --> VG16
  VG09 --> VG17
  VG10 --> VG17
  VG11 --> VG17
  VG12 --> VG17
  VG13 --> VG17
  VG14 --> VG17
  VG16 --> VG17
  VG17 --> VG18
```

---

## 3. Non-Negotiable Design & Engineering Invariants

Every node in this build graph must obey these 8 standing invariants:

1. **Preserve the Authentic `SatMaps/web` Shell & Newsprint v3 Tokens:**
   - Top masthead (`.sm-masthead`) with the 9 canonical routes (`TODAY | MARKET | MAP | IPO | EP | FLOW | SETUPS | RECORD | COMPARE`), `FreshStrip` (`DATA AS OF ... | Prices ✓ | Index closes ✓ ... ALL SCREENS ALIGNED`), `.sm-statrow`, and `.sm-toolbar`.
   - Tokens from `src/views/today/newsprint_screens.scoped.css`: `--newsprint: #F4F1EA`, `--paper: #FFFDF7`, `--ink: #121212`, `--ink-muted: #6B6558`, `--blue: #1F3BFF`, `--up: #007A50`, `--down: #C8102E`, `--warn: #955300`, `--hover: #E8E3D8`, plus `[data-theme="dark"]` counterparts.
2. **P12 Accessibility Typography Floor:**
   - **Zero font sizes below `11px` (`font-size >= 11px`)** anywhere in CSS, inline styles, or SVG `<text>` attributes. Even if an SVG shrinks slightly on a smaller container, base SVG `viewBox` width must match its rendered pixel width (`1:1` coordinate ratio) so `font-size="11"` renders at a true `11px`.
3. **Zero Prose Walls Inside Cards or Scanner Rows:**
   - No card (`FocusCard`, `GroupCard`, `EpRow`, `IpoEntry`, `EdgeStockDrawer` summary tiles) may render multi-sentence prose paragraphs (`ChartNote`, `moneyBrief`, `chartBrief`, `SelectionSummary` date lists, `TfPanel` boilerplate).
   - Maximum prose allowed on any card is **one single-line verdict or catalyst subtitle (`<= 90 characters`)**. Every other signal must be encoded as a spatial bar, step-histogram, threshold marker, badge, or sparkline.
4. **Blue Drop-Shadow Discipline:**
   - The signature `4px 4px 0 #1F3BFF` / `6px 6px 0 var(--blue)` brutalist shadow belongs **only** on primary interactive cards (`.sm-card`, `.fz2-card.is-ready`, `.ep-list`, `.ip-list`, `.ip-tile`, `.mp-map`, `.mp-panel`). Never nest blue drop-shadows inside inner sub-boxes, pills, or table cells.
5. **No Pastel Background Soup:**
   - Inner cells and cards sit on crisp `var(--paper)` (`#FFFDF7`) or `var(--newsprint)` (`#F4F1EA`) with `1px` or `2px solid var(--ink)` borders. Color is reserved for data ink: high-contrast stamps (`.sm-stamp--up`, `.sm-stamp--down`, `.sm-stamp--warn`, `.sm-stamp--blue`), bar fills, and chart series.
6. **SVG Anti-Collision & Right-Edge Clearance Contract:**
   - Every OHLC or structural chart with right-hand price labels (`PIVOT`, `AVWAP`, `STOP`, `TARGET`, `SUPPLY`) must reserve **at least `130px`–`150px` of right margin** inside its `viewBox` (e.g., candles end at `x = W - 150`, right-hand callout pills sit at `x = W - 140 .. W - 6`), so labels never clip at the right border and never overlap price candles.
   - Multi-point scatter plots (`MAP` RRG, `SETUPS` Risk-vs-Room, `FLOW` Compression-vs-RS) must run a deterministic label-repulsion pass (`min_dy >= 16px` for vertically adjacent labels) so stock/theme names never collide.
7. **Unified Selection & Plan Geometry Hierarchy:**
   - Never show conflicting `READY` vs `REJECTED` badges or two different `R:R` numbers on the same card without explicit layer labels:
     - **Layer A (Hard Safety Vetoes):** Binary `PASS / VETO` (`Liquidity/Surveillance`, `Filing/Audit Integrity`, `Minimum Overhead Room >= 1.2R`).
     - **Layer B (Continuous Soft-Margin Quality):** `0–100` score across `Compression`, `Trend & Beta`, and `Participation` + `Strict 5/5` vs `Near-Miss (4/5 within 15% soft margin)` badge.
     - **Layer C (Archetype Execution Trigger):** Single authoritative `Entry Trigger (0R)`, `Structural Stop (-1R)`, `1st Overhead Supply Ceiling (+R)`, and `Target (+R)`.
8. **Honest Coverage & Provenance:**
   - Never fabricate live backtest numbers or substitute equal-weight medians while labeling them money-weighted. When `group_weights.py` enriches `today_slice.json`, label money-weighted returns `TW` and equal-weight breadth `EW`.

---

## 4. Detailed Node Specifications (`VG-01` .. `VG-18`)

### Wave 0 — Data & Pipeline Contracts (`SatMaps/web/tools/`)

#### `VG-01` · Wire `group_weights.py` into `build_today.py` & Restore Emerging Theme Rollups
- **Depends On:** None
- **Target Files:**
  - `SatMaps/web/tools/build_today.py`
  - `SatMaps/web/tools/group_weights.py`
  - `SatMaps/web/public/data/today_slice.json`
- **Problem Fixed:** `build_today.py` currently writes `today_slice.json` without invoking `group_weights.enrich_slice()`, leaving `0/185` themes with `win[p].tw`, `upPct`, `surgeShare`, `vsMarketTw1M`, `reactorTop`, or multi-window rank trajectories (`1D`, `1W`, `1M`, `3M`), which breaks `GroupCard` and forces `EmergingStrip` to show `0 themes`.
- **Implementation Spec:**
  1. Call `group_weights.enrich_slice(slice_payload, bhavcopy_df)` inside `build_today.py` before serializing `public/data/today_slice.json`.
  2. Populate for every theme (`59`) and industry (`185`) across windows `1D, 3D, 5D, 7D, 14D, 1M, 3M, 6M`:
     - `tw`: turnover-weighted return (capped at 25% max single-stock weight so one mega-cap does not distort a theme).
     - `upPct`, `upCount`, `downCount`: member breadth counts and percentage.
     - `surgeShare`, `reactorMed`, `reactorTop`: percentage of members with `reactorSurge == true`, median reactor score, and top surging ticker.
     - `vsMarketTw1M`: theme `1M` turnover-weighted return minus Nifty 500 `1M` return (in percentage points `pp`).
     - `rankTrajectory`: `[rank_3M, rank_1M, rank_1W, rank_1D]` integer ranks (`1 = strongest`) for sparkline rendering.
- **Pass/Fail Check:**
  - Run `python SatMaps/web/tools/build_today.py` and verify via Python assertion that `>= 95%` of mapped themes in `public/data/today_slice.json` have non-null `win["1D"]["tw"]`, `win["1M"]["tw"]`, `upPct`, `surgeShare`, and `rankTrajectory` of length 4.

#### `VG-02` · Enrich `focus_row()` in `build_setups.py` with Structural & Specialist Geometry
- **Depends On:** None
- **Target Files:**
  - `SatMaps/web/tools/build_setups.py` (specifically `focus_row()` around line `333`)
  - `SatMaps/web/public/data/setups.json`
- **Problem Fixed:** `focus_row()` drops `epMeta`, `ipoMeta`, `room` (overhead supply VOSR profile), `pullbackMeta`, `contractions` (`ls-depths` swing depths), and `impulseEfficiency` when building `shortlist` and `watch`, leaving the frontend cards unable to draw VCP contraction step-bars, anchored AVWAP curves, SEBI lock-in timelines, or overhead supply bands.
- **Implementation Spec:**
  1. Preserve `epMeta` (`eventDate`, `gapPct`, `eventRvol`, `epAvwap`, `epAvwapDistPct`, `dEpPivot`, `dEpStop`, `flagDays`, `flagRangePct`), `ipoMeta` (`listDate`, `ipoSess`, `issuePrice`, `day1High`, `listAvwap`, `listAvwapDistPct`, `dIpoPivot`, `dIpoStop`, `lockin30dSess`, `lockin90dSess`, `lockin180dSess`), `room` (`firstSupplyPrice`, `firstSupplyR`, `vosrRatio`, `supplyBins`: 4-bin volume-by-price array from `-1R` to `+4R`), and `vcpContractions` (array of up to 4 swing depth percentages, e.g. `[21.4, 10.2, 3.8]`, plus `vduRatio` volume dry-up ratio vs 50DMA) in `focus_row()`.
- **Pass/Fail Check:**
  - Run `python SatMaps/web/tools/build_setups.py` and assert that every record in `setups.json["shortlist"]`, `setups.json["watch"]`, and `setups.json["all"]` contains `room`, `vcpContractions`, and (where applicable) `epMeta` / `ipoMeta`.

#### `VG-03` · 3-Layer Polymorphic Soft-Margin Scorer & Gate Bottleneck Telemetry
- **Depends On:** `VG-02`
- **Target Files:**
  - `SatMaps/web/tools/shared_selection.py`
  - `SatMaps/web/tools/build_setups.py`
- **Problem Fixed:** Binary Conjunctive-AND gates (`ADRMAX >= 6.0%`, `efficiency >= 0.314`, `tightCloses >= 3`, `60d participation`) reject a setup with `ADRMAX = 5.85%`, `RMV = 14`, `RS = 96`, and `3.5R` clear overhead room just as harshly as an illiquid junk stock — producing `0/5` empty shortlists and hiding where the 911 universe is bottlenecked.
- **Implementation Spec:**
  1. Preserve existing strict `sharedSelection.status` (`READY` / `WATCH` / `REJECTED`) for backward compatibility, and add `softMargin`:
     - `layerAVetoes`: `{ liquidityOk: bool, surveillanceOk: bool, overheadRoomOk: bool, allClear: bool }` (hard binary safety vetoes: ADTV >= ₹5Cr, no ASM Stage-2+/GSM/T2T, `roomR >= 1.2R`).
     - `pillars`: `{ compression: 0..100, trendBeta: 0..100, participation: 0..100, alphaRankScore: 0..100 }` (geometric mean of the 3 continuous pillars so a near-zero pillar still penalizes the rank without a cliff edge at 5.9% ADRMAX).
     - `gates`: 5 structured gate objects `[{ id: "cap", label: "Cap", value: "₹26kCr", status: "PASS"|"NEAR"|"FAIL", pctOfThreshold: 1.0 }, { id: "path", ... }, { id: "tight", ... }, { id: "vol", ... }, { id: "room", ... }]` where `"NEAR"` means within 15% of the binary threshold (`ADRMAX 5.1%–5.99%`, `efficiency 0.27–0.313`, `RMV 35.1–40.0`).
     - `tier`: `"STRICT_READY"` (all 5 `PASS`), `"NEAR_MISS_READY"` (`layerAVetoes.allClear == true`, 4 `PASS` + 1 `NEAR`, `alphaRankScore >= 75`), `"FORMING_WATCH"`, or `"VETOED"`.
  2. Emit top-level `setups.json["gateBottleneck"]`: exact pass/near/fail counts for each of the 5 gates across the `readyRaw + almostRaw` cohort so `SETUPS` can render the interactive 5-Gate Bottleneck Funnel Bar.
- **Pass/Fail Check:**
  - Unit test in `SatMaps/web/tools/test_shared_selection.py` verifying that (a) any stock failing Layer A has `tier == "VETOED"`, (b) a stock with `ADRMAX = 5.7%` and strong compression/trend/participation is classified `"NEAR_MISS_READY"` with `gates[3].status == "NEAR"`, and (c) `gateBottleneck` counts sum to `readyRaw + almostRaw`.

#### `VG-04` · Reconcile `FLOW` Live Feed & `SETUPS` Panel #8 Setup-Family Expectancy Matrix
- **Depends On:** `VG-01`, `VG-03`
- **Target Files:**
  - `SatMaps/web/tools/build_setups.py`
  - `SatMaps/web/public/data/setups.json`
- **Problem Fixed:**
  1. `FlowView.tsx` reads `satmaps_live_state.json` (19 sessions stale, `2026-09-18`) instead of the current session's `today_slice.json` + `setups.json`.
  2. `SetupsScreen.tsx` Panel #8 (`WHICH SETUP TYPES WORK IN THIS MARKET`) is an empty `"Backtest pending"` placeholder even though `setups.json` already tracks recent triggers (`afterTrigger` 15-session paths) and setup-type cohorts (`byType`).
- **Implementation Spec:**
  1. In `build_setups.py`, compute `setupTypeEdge` for each of the 12 setup types across the rolling triggered cohort (and current `ready + nearMiss + almost` universe): `{ setupType, triggeredCount, winRate1R, medianR15d, avgRoomR, readyCount, nearMissCount, status: "MEASURED" | "LOW_SAMPLE" }`.
  2. Export `flowCohort` in `today_slice.json` (or `setups.json`): for all liquid universe stocks (`adtvCr >= 5`), export `{ s, name, ind, theme, rmv, rvol20, rsPct, ti, distToPivotPct, pocketPivotToday, vduQuiet, tier }` stamped with the current bhavcopy date.
- **Pass/Fail Check:**
  - Verify `setups.json["setupTypeEdge"]` is non-empty (`12` setup families with real numeric `readyCount`, `nearMissCount`, `avgRoomR`, and `medianR15d`) and `flowCohort` matches `today_slice.json["asOf"]`.

---

### Wave 1 — Shared Zero-Prose Visual Micro-Primitives (`SatMaps/web/src/components/visual/`)

#### `VG-05` · `<GatePillStrip />` & `<SoftMarginPillarBars />` (Replaces `SelectionSummary.tsx` Prose)
- **Depends On:** `VG-02`, `VG-03`
- **Target Files:**
  - Create `SatMaps/web/src/components/visual/GatePillStrip.tsx` & `visual_primitives.css`
  - Refactor `SatMaps/web/src/components/selection/SelectionSummary.tsx`
- **Visual Analytics Spec:**
  - Replaces the 3–5 line English rejection/participation paragraph in `SelectionSummary.tsx` with a single `24px`-high horizontal **5-Pill Gate Matrix**:
    - 5 equal-flex or auto-sized brutalist stamps (`border: 1.5px solid var(--ink)`, `font-family: var(--font-mono)`, `font-size: 11px`, `font-weight: 700`):
      - `[Cap ✓ ₹26kCr]` | `[Path ✓ .38]` | `[Tight ✓ RMV 18]` | `[Vol ~ 5.7%]` | `[Room ✓ 3.4R]`
    - Color coding:
      - `PASS`: `.sm-stamp--up` (`#007A50` fill, `#FFFDF7` text) or crisp green left-bar `[✓]`.
      - `NEAR` (within 15% soft margin): `.sm-stamp--warn` (`1.5px dashed #955300`, `#FFFDF7` paper fill, `#955300` text).
      - `FAIL`: `.sm-stamp--down` (`#C8102E` fill, `#FFFDF7` text).
  - Optional hover/expand popover (`<SoftMarginPillarBars />`): shows the 3 horizontal continuous 0–100 bars (`Compression`, `Trend & Beta`, `Participation`) + clickable participation event dots on a 60-day mini timeline strip instead of a comma-separated date sentence.
- **Prose Deleted:** Deletes the multi-line `SelectionSummary` paragraph (`"price path is not positive and suficientemente linear (efficiency 0.189; needs 0.314)... bullPP 2026-07-17..."`) from default card views.
- **Pass/Fail Check:**
  - Zero occurrences of comma-separated date strings (`bullPP 2026-`) visible on card surfaces; `<GatePillStrip />` height `<= 28px`, all text `>= 11px`.

#### `VG-06` · `<TradePlanRuler />` & `<VosrSupplyProfile />` (Replaces 11-Row `FocusCard` `<dl>`)
- **Depends On:** `VG-02`
- **Target Files:**
  - Create `SatMaps/web/src/components/visual/TradePlanRuler.tsx`
  - Refactor `SatMaps/web/src/views/setups/focus.tsx` (`FocusCard`)
- **Visual Analytics Spec:**
  - Replaces the 11-row `<dl class="fz2-dl">` (`ENTRY / STOP / TO TRIG / TARGET / SIZE / WHY...`) with a `58px`-tall **Proportional Horizontal R-Multiple Execution Ruler**:
    - **Row 1 (Header Readout, `16px`):** Left: `▼ LAST ₹5,405 (-0.3% to trig)` | Right: `48 sh · ₹1,480 risk (1R = ₹205)`.
    - **Row 2 (Proportional Track Bar, `18px`, `border: 2px solid var(--ink)`):**
      - Left segment (`25%` width, `--down` `#C8102E` fill, white mono text `11px`): `-1R RISK (-3.8%)`
      - Center divider (`3px solid var(--blue)`): `ENTRY TRIGGER (0R)`
      - Right segment (`75%` width, `--up` `#007A50` fill, white mono text `11px`): `+3.4R REWARD TO SUPPLY` with a dashed vertical tick at `1st Overhead Supply Ceiling` (`room.firstSupplyR`).
      - Dynamic `▼` Last-Price marker positioned proportionally along `[-1R .. +TargetR]`, placed cleanly on the top border (`top: -8px`) with zero text overlap.
    - **Row 3 (Price Anchors, `16px`, `display: flex; justify-content: space-between; font-size: 11px; font-family: var(--font-mono)`):**
      - `STOP ₹5,215` | `TRIG ₹5,420` | `1ST SUPPLY ₹6,117 (+3.4R)`.
- **Prose Deleted:** Deletes the 11-row `<dl class="fz2-dl">` prose instructions (`"Buy only if the price comes back to ₹3352.00. Limit order at that price, valid 3 sessions..."`).
- **Pass/Fail Check:**
  - Verified via bounding-box check that the `▼` marker never overlaps the `LAST` label (`dx >= 6px`), and `STOP`, `TRIG`, `TARGET` labels have zero horizontal collision.

#### `VG-07` · `<StructureFlowStrip />` (Replaces 10-Sentence `ChartNote` / `chartBrief` / `moneyBrief`)
- **Depends On:** `VG-02`
- **Target Files:**
  - Create `SatMaps/web/src/components/visual/StructureFlowStrip.tsx`
  - Refactor `SatMaps/web/src/views/setups/focus.tsx` (`ChartNote`)
- **Visual Analytics Spec:**
  - Replaces `ChartNote` (`chartBrief` 6 sentences + `moneyBrief` 5 sentences) with a `46px`-tall **3-Cell Visual Structure & Flow Micro-Strip** (`display: grid; grid-template-columns: 1.15fr 1fr 1fr; border: 1.5px solid var(--ink); background: var(--paper)`):
    - **Cell 1 — `VCP CONTRACTIONS & DRY-UP`:**
      - Mini 3- or 4-bar shrinking vertical step-histogram (`ls-depths` scaled to `22px` tall) + compact label `-21% → -10% → -3.8%` + green/amber dry-up dot (`0.42× vol`).
    - **Cell 2 — `DELIVERY & CLOSE RANGE`:**
      - Horizontal fill gauge (`width: 100%; height: 8px; border: 1px solid var(--ink)`) showing `Delivery %` (blue/green fill vs 50% tick) + readout `Deliv 66% · DCR 81%`.
    - **Cell 3 — `INSTITUTIONAL SURGE TUG-OF-WAR`:**
      - Opposing green vs red horizontal bar (`5A▲` strong-close volume surges in `--up` green vs `1D▼` weak-close surges in `--down` red).
- **Prose Deleted:** Deletes `ChartNote` (`chartBrief` and `moneyBrief` multi-sentence blocks) from `FocusCard`, `EpScreen` list rows, and `IpoScreen` list rows.
- **Pass/Fail Check:**
  - Card height drops by `>= 35%` while preserving 100% of VCP depth, dry-up, delivery, DCR, and accumulation/distribution surge counts in visual form.

#### `VG-08` · Responsive 1600px Artboard Grid Without Pointer-Skewing CSS `zoom`
- **Depends On:** None
- **Target Files:**
  - `SatMaps/web/src/views/today/TodayScreen.tsx`
  - `SatMaps/web/src/views/map/MapScreen.tsx`
  - `SatMaps/web/src/views/setups/SetupsScreen.tsx`
  - `SatMaps/web/src/views/ep/EpScreen.tsx`
  - `SatMaps/web/src/views/ipo/IpoScreen.tsx`
- **Problem Fixed:** `useArtboardZoom()` applies `style={{ zoom: z }}` on `<1600px` screens, breaking mouse hover/click coordinates (`getBoundingClientRect()`) and shrinking fonts below the P12 `11px` floor.
- **Implementation Spec:**
  - Replace `style={{ zoom: z }}` with a fluid CSS grid container (`max-width: 1600px; width: 100%; margin: 0 auto;`) and responsive SVG `viewBox` scaling (with `preserveAspectRatio="xMidYMid meet"`), keeping true CSS pixel font sizes `>= 11px` at both `1600px` and `1280px` widths.
- **Pass/Fail Check:**
  - Playwright check at both `1600×1150` and `1280×900` viewports confirms `document.documentElement.scrollWidth <= window.innerWidth` and zero `style.zoom` attributes on `.sm-root`.

---

### Wave 2 — Core Screen Visual Analytics Rebuilds (`SatMaps/web/src/views/`)

#### `VG-09` · `TODAY` Screen Visual Rebuild (`TodayScreen.tsx`)
- **Depends On:** `VG-01`, `VG-05`, `VG-06`, `VG-07`, `VG-08`
- **Target Files:**
  - `SatMaps/web/src/views/today/TodayScreen.tsx`
  - `SatMaps/web/src/views/today/leaders/LeadersByTheme.tsx`
  - `SatMaps/web/src/views/today/today.css`
- **Visual Analytics Spec (Reconciled to `v_today.png` & `v2_today.png`):**
  1. **Top Chrome:** Canonical `.sm-masthead` + `FreshStrip` + 5-cell `.sm-statrow` + `.sm-toolbar`.
  2. **Left Column (`.sm-main`) — Section 1: `EmergingStrip` (Now Populated + Visual Rank Sparklines):**
     - Uses the enriched `rankTrajectory` (`3M → 1M → 1W → 1D`) and `surgeShare` from `VG-01`.
     - Renders horizontal emerging theme cards (`border: 2px solid var(--ink)`), each showing: Theme Name, `1D` TW return (`+4.8%`), an **inline `64×20` SVG 4-Point Rank Climb Sparkline** (`#38 → #24 → #11 → #3` plotted with rising blue slope and end dot), and a `.sm-stamp--blue` surge pill (`2.3× SURGING`).
  3. **Left Column (`.sm-main`) — Section 2: `LeadersByTheme` (`.lt-board` Dot-Matrix Table):**
     - Preserves the signature `LEADERS BY THEME` dot-matrix (`v_today.png`), adding a deterministic horizontal label-offset check so adjacent stock dots on the same theme row (e.g., `STLTECH` and `BIRLACABLE` at `98–99`) never overlap (`min_dx >= 48px` or alternating `dy = -10 / +14`).
  4. **Left Column (`.sm-main`) — Section 3: `THEMES` / `INDUSTRIES` 2-Column `.sm-card` Grid:**
     - Every `.sm-card` is now 100% populated from `VG-01`:
       - `.sm-card-flag`: `01 · CAPITAL MARKETS · 19 STOCKS` | `RANK #1` | `SURGING` | `NOW #1 · 1W #2 · 1M #8`.
       - `.sm-card-top`: Title + turnover/50DMA subtitle + Hero TW return (`+4.82%`).
       - `.sm-reactor`: Semicircle SVG Reactor Gauge (`2.4×` busy, `58% surging`) + `.mb-row` (`VS NIFTY 500 1M` horizontal diverging bar `+6.4 pp`).
       - `.sm-breadth`: Proportional green/red horizontal breadth bar (`16▲` / `3▼` · `84% up`).
       - `.sm-chips`: 4-column leader stock chips, each with ticker, `% chg`, 3-bar `.ls-depths` VCP contraction glyph, dry-up dot, and `A` accumulation badge.
       - `.sm-seq`: 20-session daily return persistence barcode (`LAST 20 DAYS`) + `1D / 1W / 1M / 3M` rank badges.
     - **Deletes** the repetitive `"AI analysis · Pending for 2026-10-16"` text block from every theme card (moving AI theme commentary into an on-demand icon/drawer).
  5. **Right Rail (`.sm-rail`, `380px`) — `MarketLine` + Visual `Advisor` + Visual `FocusZone`:**
     - `MarketLine` (`.mv-line`): `DEFENSIVE` stamp + 4 market regime check bars.
     - `Advisor` (`.adv`): Header `ADVISOR | SOFT-MARGIN | DEFENSIVE` + compact 3-pillar readiness summary and `[Strict 5/5 (1)]` vs `[Ready + Near-Miss (4)]` toggle.
     - `FocusZone`: Renders the top `.fz2-card` cards using `.fz2-mini` OHLC SVG + `.rd-strip` (`THEME / TREND / COIL` 5-square readings) + `<GatePillStrip />` + `<TradePlanRuler />` + `<StructureFlowStrip />` (zero `<dl>` wall, zero `ChartNote` paragraphs!).

#### `VG-10` · `MAP` Screen Visual Rebuild (`MapScreen.tsx`)
- **Depends On:** `VG-01`, `VG-08`
- **Target Files:**
  - `SatMaps/web/src/views/map/MapScreen.tsx`
  - `SatMaps/web/src/views/map/map.css`
- **Visual Analytics Spec (Reconciled to `v_map.png`):**
  1. **Preserves the Squarified Sector › Industry › Stock Treemap (`.mp-map`)** and the right-rail `.mp-panel` analytics (`What changed this week?`, `Which sectors lead?` 1D/1M/3M dumbbell plot, and `Which industries are rising?` 20D rank slope chart).
  2. **Adds a Primary View Mode Toggle in `.sm-toolbar` (`[Treemap: Turnover & Return]` | `[4-Quadrant RRG Rotation Map]`):**
     - When `[4-Quadrant RRG Rotation Map]` is selected (or in split view), renders an **Interactive SVG 4-Quadrant JdK Relative Rotation Graph (`1140×640`)**:
       - X-axis: `JdK RS-Ratio (94 → 106, center 100.0)`
       - Y-axis: `JdK RS-Momentum (94 → 106, center 100.0)`
       - 4 Tinted Quadrants with corner `.sm-stamp` headers: Top-Right `POWERING UP (Leading)`, Bottom-Right `COOLING OFF (Weakening)`, Bottom-Left `FALLING BACK (Lagging)`, Top-Left `TURNING UP (Improving)`.
       - Plots the top 16 industries/themes with **5-session comet tails** (`T-4..T-1` hollow circles, `T0` solid circle scaled by `log(turnoverCr)`, connected by cubic Bezier spline, with collision-avoided ticker/industry labels).
       - Clicking any comet tail or treemap block opens `EdgeThemeDrawer` (`EdgeDrawer.tsx`) with its 6 visual charts (`Is the theme beating its parents?`, `Where does the theme's move come from?` waterfall, `Who is moving day by day?` 20D heatmap, `Which members are strong and trending?` bubble scatter).

#### `VG-11` · `SETUPS` Screen Visual Rebuild (`SetupsScreen.tsx`)
- **Depends On:** `VG-04`, `VG-05`, `VG-06`, `VG-07`, `VG-08`
- **Target Files:**
  - `SatMaps/web/src/views/setups/SetupsScreen.tsx`
  - `SatMaps/web/src/views/setups/focus.tsx`
  - `SatMaps/web/src/views/setups/setups.css`
- **Visual Analytics Spec (Reconciled to `fix_setups.png` & `00_full.png`):**
  1. **Top Verdict & Funnel Banner (`.mk-banner.su-banner`):**
     - Preserves `.su-verdict-box` + 4 `.su-tiles` boxes (`Ready now`, `Near-Miss (4/5)`, `15d Hit Rate`, `Stop Rate`) + interactive **5-Gate Bottleneck Strip** (`G1 Cap`, `G2 Path`, `G3 Tightness RMV`, `G4 Volatility ADRMAX`, `G5 Overhead Room`) showing stacked green/amber/red pass/near/fail bars across the `179` raw setups. Clicking any gate filters Panel #1 and Panel #7!
  2. **Panel `1 ACT NOW · TONIGHT'S FOCUS ZONE` (5-Column `.fz2-card` Row):**
     - Includes a header toggle `[Strict 5/5 + Near-Miss 4/5 (5 Cards)]` vs `[Strict 5/5 Only (1 Card)]` so the desk never stares at a dead empty screen when 4 elite leaders missed `ADRMAX >= 6%` by `0.2%`.
     - Each of the 5 `.fz2-card` cards renders:
       - `.fz2-top`: Rank badge `#1..#5`, Ticker, `.sm-stamp` (`READY` or `NEAR · 4/5`), setup family subtitle.
       - `.fz2-mini`: 60-session OHLC bar chart with shaded reward zone, `tgt`, `trig`, `stop` dashed lines and right-margin labels (`>= 65px` right margin so `tgt/trig/stop` never overlap bars).
       - `.rd-strip`: `THEME ■■■■■  TREND ■■■■■  COIL ■■■■□`.
       - `<GatePillStrip />` (5 gate pills).
       - `<TradePlanRuler />` (proportional `-1R .. 0R .. +3R` bar).
       - `<StructureFlowStrip />` (VCP step-bars + Delivery/DCR + Surge tug-of-war).
  3. **Panels `2`–`7` in `.su-grid` (Preserved from `00_full.png` with Label Polish):**
     - Panel 2: `WHERE THE SETUPS ARE · SETUP TYPE × THEME` blue heatmap table.
     - Panel 3: `HOW CLOSE TO THE TRIGGER` dot plot by setup type.
     - Panel 4: `RISK VS ROOM · READY + ALMOST` bubble scatter (with label repulsion so `MARINE`, `UNIVCABLES`, `UNIMECH` never collide).
     - Panel 5: `EVERY SETUP TYPE · ALL HITS TO READY` log-scale stacked funnel bars.
     - Panel 6: `AFTER THE TRIGGER · LAST 15 SESSIONS` step-line R-multiple trajectories.
     - Panel 7: `WHY THE REST WERE SKIPPED` horizontal bar chart (now highlighting the amber `Soft-Margin Near-Miss` slice separately from hard vetoes).
  4. **Panel `8 WHICH SETUP TYPES WORK IN THIS MARKET` (Replaces Dead `"Backtest pending"` Ghost Box):**
     - Powered by `VG-04` (`setupTypeEdge`).
     - Renders a **12-Row Setup Family Expectancy & Win-Rate Diverging Bar Matrix**:
       - Each row shows: Setup Type Name | `n` count | Horizontal Diverging Expectancy Bar (`-1.0R ← 0R → +2.0R` colored `--up` green for positive expectancy, `--down` red for negative) | `Win % (>= +1R)` mini progress pill | `Ready / Near` count badge.

#### `VG-12` · Stock Edge Drawer & 15m `BarfiPanel` Visual Rebuild (`EdgeDrawer.tsx` & `focus.tsx`)
- **Depends On:** `VG-06`, `VG-07`
- **Target Files:**
  - `SatMaps/web/src/views/today/edge/EdgeDrawer.tsx`
  - `SatMaps/web/src/views/setups/focus.tsx` (`StockPanel`, `TfPanel`, `BarfiPanel`)
- **Visual Analytics Spec (Reconciled to `04_stock_panel.png`):**
  1. **Preserves the `04_stock_panel.png` `.ed-root` layout:**
     - `.ed-head` (black bar with Ticker, Price, Sector › Industry › Theme breadcrumb, `[✕ CLOSE]`).
     - `.ed-verdict` banner + `.ed-signals` 5-column pass/near/fail threshold gauge strip (`LEADER`, `MOMENTUM`, `ACCUMULATION`, `ENTRY RISK / TIGHTNESS`, `CATALYST / ROOM`).
     - `.ed-metrics` 7-column sparkline strip (`PRICE · 1D`, `RS PERCENTILE`, `TREND INTENSITY`, `ADR vs ADRMAX`, `RVOL`, `REACTOR`, `DCR10`).
     - `.ed-chart` 90-session daily OHLC chart with shaded `ENTRY ZONE`, `PIVOT`, `RISK BELOW`, and `E = RESULTS` markers (adding volume-event callout pins directly on the volume subplot for `HVQ63`, `HVY252`, and `Pocket Pivot` bars!).
  2. **Rebuilds `.ed-trio` (The 3 Middle Diagnostic Boxes) to Eliminate Boilerplate Prose:**
     - **Box 1 — `TREND TEMPLATE (8/8)`:** 2-column visual checklist + `MA50 / MA150 / MA200` distance bullet bars.
     - **Box 2 — `BASE, PULLBACK BY PULLBACK (VCP GEOMETRY)`:** Replaces the prose sentence (`"pullbacks are not shrinking yet..."`) with an **SVG VCP Contraction Step-Chart** (`T1 -22% → T2 -11% → T3 -4.1%` shrinking depth bars + `Last 10D Volume Dry-Up: 0.42× of 50DMA` gauge + `Tight Closes: 4 of 10` square dots).
     - **Box 3 — `MULTI-TIMEFRAME ALIGNMENT & 15M BARFI SESSION EXECUTION` (Replaces `TfPanel` 5-paragraph prose & hardcoded `BarfiPanel`):**
       - **Top Half (`3-Horizon Alignment Strip`):** 3 horizontal visual alignment bars:
         - `Weekly`: `Stage 2 Markup (+18% > 30W MA · RS 94)` `[ALIGNED ✓]`
         - `Daily`: `VCP 3T Tight Base (RMV 18 · -0.4% to Pivot)` `[ALIGNED ✓]`
         - `15m Intraday`: `Above Session VWAP + 09:30 ORH Break` `[ALIGNED ✓]`
       - **Bottom Half (`Live 15m Barfi Session Canvas`):**
         - Dynamic computed badges: `[BREAK: YES (+0.4% > ORH ₹5,390)]` and `[BID: YES (2.6× 15m RVOL · U-Curve Active)]`.
         - Compact `340×110` SVG 25-bar `15m` session candlestick + volume U-curve subplot (`09:15 Open Burst` → `11:30–13:30 Midday Dry-Up` → `14:15–15:30 Institutional Closing Sweep`) with dashed blue `09:30 ORH` line and gold `Session VWAP` curve. All numeric readouts sit in dedicated HTML rows above/below the SVG so zero labels collide with candlesticks!

#### `VG-13` · `EP` & `IPO` Specialist Workbenches Visual Rebuild (`EpScreen.tsx` & `IpoScreen.tsx`)
- **Depends On:** `VG-02`, `VG-05`, `VG-06`, `VG-07`
- **Target Files:**
  - `SatMaps/web/src/views/ep/EpScreen.tsx`, `ep.css`
  - `SatMaps/web/src/views/ipo/IpoScreen.tsx`, `ipo.css`
- **Visual Analytics Spec (Reconciled to `v_ep.png` & `v_ipo.png`):**
  1. **Preserves the Exact `v_ep.png` & `v_ipo.png` Outer Architecture:**
     - Top 5-box `.ep-kpis` / `.ip-kpis` strip (with sparklines on `IPO`), `.ep-bar` / `.ip-bar` filter bar, Left `520px` `.ep-list` / `.ip-list` scanner with sticky black `.ip-lh` header, and Right 2-column `.iv-grid` of `.ip-tile` analytics cards.
  2. **Eliminates the 5-Paragraph Prose Stack Inside Every `.ep-row` and `.ip-entry`:**
     - Currently (`EpScreen.tsx:90-99`, `IpoScreen.tsx:126-135`), every list row renders `SelectionSummary` + `SpecialistNote` + `PiNote` + `ChartNote` (`chartBrief` + `moneyBrief`) = 14 lines of repetitive English per row (visible on the left edge of `scroll_EP_stock.png` and `scroll_IPO_stock.png`).
     - Replace those 5 prose blocks inside each row with a single compact `26px` **2nd-Line Visual Strip**:
       - On `EP` rows: `<GatePillStrip compact />` + `[+1.8% > EP-AVWAP]` blue pill + `[Flag 6d · -72% vol]` + `[Deliv 68%]`.
       - On `IPO` rows: `<GatePillStrip compact />` + `[+3.4% > List-AVWAP]` + `[VCP 18→9→4%]` + `[⚠ 12d to 90D Lock-In]` (or `[✓ Lock-Ins Clear]`).
  3. **Adds Interactive Selected-Stock Specialist Chart Card at Top of Right `.iv-grid`:**
     - **On `EP` (`EpStructuralCanvas`):** Clicking any row in `.ep-list` updates a top `.ip-tile` showing the **Daily OHLC + Day-0 Catalyst Gap Candle + Anchored `EP-AVWAP` Curve (`--blue` solid line from Day-0) + Post-EP Tight Flag Box (`dEpPivot` / `dEpStop`) + Overhead Supply Ceiling (`roomR`) + `<TradePlanRuler />`** (with `145px` right-margin clearance for `PIVOT`, `EP-AVWAP`, `STOP`, `SUPPLY` callouts). Below it sit the preserved `Which EPs can still be bought?` and `Does an EP pay here?` drift-study cards from `v_ep.png`.
     - **On `IPO` (`IpoLifecycleCanvas`):** Clicking any row in `.ip-list` updates a top `.ip-tile` showing the **IPO Lifecycle OHLC + Listing-Day `D1` Anchor + `Listing-AVWAP` Curve + Primary IPO Base Box (`dIpoPivot` / `dIpoStop`) + a `28px`-tall 3-Segment HTML/SVG SEBI Lock-In Expiry Timeline Bar (`D0 → 30D Anchor (50% Unlocked ✓)` | `30D → 90D Anchor (▲ Day 48 · 12d to Unlock Hazard)` | `90D → 180D Pre-IPO`) + `<TradePlanRuler />`**. Below it sit the preserved `Which IPOs are within 5% of the buy point?` and `Which IPOs lead the market before their price does?` cards from `v_ipo.png`.

#### `VG-14` · `FLOW` Screen Newsprint & 2D Compression Scatter Rebuild (`FlowView.tsx`)
- **Depends On:** `VG-04`, `VG-08`
- **Target Files:**
  - `SatMaps/web/src/views/FlowView.tsx`
- **Visual Analytics Spec (Reconciled to `v_flow.png`):**
  1. **Replaces the Legacy Arc Shell & Broken `13000px` 1D Index SVG:**
     - Wraps `FlowView` in `.sm-root` with the canonical `.sm-masthead` (`FLOW` active) + `FreshStrip` (live date from `VG-04`, zero 19-day lag!) + industry filter bar + sort bar (`v_flow.png`).
  2. **2-Column Main Body (`1fr` Left 2D SVG Compression × Leadership Scatter + `420px` Right Prime Coil Inspection Table):**
     - **Left SVG (`880×480` `viewBox="0 0 880 480"`):**
       - X-axis (properly oriented!): `Raw RMV Tightness (60 Loose on Left → 5 Ultra-Tight Coil on Right)` with explicit axis label `← LOOSER SWINGS (HIGH RMV) | TIGHTER VCP COIL (LOW RMV ≤ 25) →`.
       - Y-axis: `Activity (20D RVOL / Surge)` or `Relative Strength (RS 50 → 99)` (toggleable in toolbar), with Y-axis tick labels at `x="68" text-anchor="end"` cleanly to the left of the `x="80"` axis rule.
       - Shaded Top-Right **Prime Coil Zone (`RMV <= 25` & `RS >= 85`)** with header banner placed at `y="44..66"` strictly above all plotted nodes, and deterministic label-repulsion (`min_dy >= 18px`) so stock labels never overlap.
     - **Right Table (`.mm-sec`):** Interactive sorted table of stocks in the selected quadrant/industry showing `Ticker`, `RS`, `RMV` bar, `Dist to Pivot %`, `Pocket Pivot` badge, and `Gate Tier` stamp. Clicking any row opens `EdgeStockDrawer`.

---

### Wave 3 — Polymorphic 5-Archetype Engine & Multimodal AI Advisor Co-Pilot

#### `VG-15` · Polymorphic 5-Archetype Sub-Gate Matrix (`advisor.tsx` & `SetupsScreen.tsx`)
- **Depends On:** `VG-03`
- **Target Files:**
  - `SatMaps/web/src/views/setups/advisor.tsx`
  - `SatMaps/web/src/views/setups/advisor.css`
- **Visual Analytics Spec:**
  - Upgrades `Advisor` from a static refusal box (`"Take every Ready card whose stop is inside 1.5 normal days..."`) into an interactive **Polymorphic 5-Archetype Selector & Sub-Gate Matrix**:
    - 5 horizontal archetype tabs in `.sm-toolbar` style:
      1. `EP_DAY1` (`Gap >= 8%`, `Day-1 RVOL >= 3x`, `DCR >= 70%`, `Core Operating Beat`)
      2. `DELAYED_EP` (`Days 3–15 post-EP`, `Holding >= EP-AVWAP & 70% line`, `Flag VDU <= 0.65x`, `<= 15% above Day-0 close`)
      3. `IPO_BASE` (`Listed <= 180 sessions`, `Above Listing-AVWAP`, `Primary 2T/3T Base`, `>= 10d clear of SEBI 30D/90D Lock-In`)
      4. `PULLBACK_RECLAIM` (`Stage 2 Uptrend`, `Undercut & Reclaim of 10/20EMA or Rising AVWAP`, `Pullback VDU <= 0.55x`, `Stop <= 1.2 ADR`)
      5. `VCP_BREAKOUT` (`>= 3 Shrinking Contractions T1 > T2 > T3`, `RMV <= 28`, `Dry-Up Volume`, `Room >= 2.5R`)
    - Renders the **3-Layer Scoring Breakdown (`Layer A Hard Safety Vetoes 3/3` + `Layer B 3 Continuous Soft-Margin Pillar Bars` + `AlphaRankScore 0..100`)** for the active stock/archetype.

#### `VG-16` · 4-Task Multimodal AI Advisor Co-Pilot Panel (`EdgeDrawer.tsx` & `advisor.tsx`)
- **Depends On:** `VG-11`, `VG-12`, `VG-15`
- **Target Files:**
  - `SatMaps/web/src/components/advisor/StructuredAdvisorSection.tsx`
  - `SatMaps/web/src/views/today/edge/EdgeDrawer.tsx`
- **Visual Analytics Spec:**
  - Replaces the text-only `"AI analysis · Pending"` accordion inside `EdgeStockDrawer` and `Setups` with a **4-Panel Visual AI Co-Pilot Grid** (`.mm-sec` brutalist panels with black `.mm-h` headers, consuming structured JSON from `advisor_structured.py` — never altering canonical Layer A/B math):
    1. **Task #1 — Structured Earnings & Catalyst Forensics (`Panel B`):**
       - Stacked horizontal bar: `Core Operating EBITDA %` (`--up` green) vs `Other Income / Tax Write-back %` (`--down` red) so fake one-off beats are spotted in 0.5s.
       - 3 KPI tiles: `Margin Expansion (bps YoY/QoQ)`, `Order Book / Deleveraging`, `Institutional Drift Score`.
    2. **Task #2 — Multimodal VLM Chart Structural Audit (`Panel C Top`):**
       - 4 visual verification badges citing the inspected Chartforge PNG hash: `[✓ 1D Base: Clean 3T VCP Lineage]`, `[✓ Wick Audit: Upper Shadow 1.2%]`, `[✓ 15m: 09:15 4.8x RVOL Burst]`, `[✓ Overhead: Clear to ₹6,117]`.
       - **4-Row Horizontal VOSR Supply Density Profile** (`Stop -1R`, `Trigger 0R`, `1st Supply Shelf`, `Target +3R` with `ADTV` multiple bars).
    3. **Task #3 — Functional Ecosystem Sympathy Graph (`Panel C Bottom`):**
       - Clean `460×130` SVG directed node-link graph showing `Upstream Suppliers → Primary Catalyst Leader (Center Blue Node) → Peer Sympathy Laggards` with live `RS` and `1D %` badges on every node.
    4. **Task #4 — 3-Box Adversarial Desk Read & Session Execution Script (`Panel D`):**
       - `Box 1 (Convergence Edge)`: 1-line synthesis + `Beta+ / Beta-` & `Float Turnover` pills.
       - `Box 2 (Pre-Mortem #1 Kill Risk)`: Highlighted amber/red border naming the single structural invalidation condition and exact rupee stop.
       - `Box 3 (09:15–15:30 IST Conditional Session Track)`: 3-column timeline (`09:15–09:45 Auction Guard` | `10:30–13:30 Midday VWAP Defense` | `14:15–15:30 Institutional Closing Sweep`).

---

### Wave 4 — Automated Playwright Screenshot & Bounding-Box Self-Audit Gate

#### `VG-17` · Automated Playwright Visual, STE100 & DOM Bounding-Box Audit Script (`tools/visual_self_audit.py`)
- **Depends On:** `VG-09` .. `VG-16`
- **Target Files:**
  - `SatMaps/web/tools/visual_self_audit.py`
  - `SatMaps/web/tools/build_clean_visual_previews.py`
- **Implementation Spec:**
  - Launches headless Chromium via Python `playwright.sync_api` at `1600×1150` viewport against all preview / live artboards.
  - Captures full-page PNGs across all routes (`01_today`, `01_map`, `02_setups`, `03_ep`, `03_ipo`, `03_flow`, `04_advisor`).
  - Runs **6 Automated DOM Geometry, STE100 & Density Assertions** on every screen and exits non-zero if any fail:
    1. **Zero Console / Page Errors:** `pageerror` and `console.error` count `== 0`.
    2. **P12 Typography Floor:** Queries every visible text-bearing element (`*`) and SVG `<text>`, asserting `computedFontSize >= 10.9px`.
    3. **Zero Text-on-Text Bounding-Box Collisions:** For all visible `<text>` nodes inside every SVG chart, asserts 2D bounding-box intersection `== 0`.
    4. **Zero SVG Child Clipping:** For every `<svg>`, checks that every child `<text>`, `<rect>`, and `<circle>` stays inside the parent `<svg>` bounding box (`svgClips == 0`).
    5. **ASD-STE100 Plain-Language Guard (`steViolations == 0`):** Asserts every `.ste-line` sentence has `<= 16 words` and zero visible elements contain forbidden internal variable names or unexplained acronyms (`readyRaw`, `almostRaw`, `selectionRejected`, `dEpPivot`, `dEpStop`, `dIpoPivot`, `dIpoStop`, `OPR/MA200`, `VOSR`, `FHAR`, `VDU`, `bullPP`, `HVQ63`).
    6. **Low Card Density Guard (`denseCards == 0`):** Asserts no `.dash-card`, `.plan-card`, or `.theme-card` contains `> 4` badges or any visible `<p>` `> 125` characters outside `<details>`.

#### `VG-18` · Vision-Loop Self-Audit & Attribution Signoff
- **Depends On:** `VG-17`
- **Target Files:**
  - All screenshots in `SatMaps/web/audit_visual_rebuild/`
  - `SatMaps/design/MODEL_WORK_LOG.jsonl`
- **Implementation Spec:**
  - The executing LLM must **open and visually inspect every rendered PNG screenshot** using its image-viewing tool (`view_file` / `read_image`), grade each screenshot against the 12-Point Visual Audit Rubric, fix any visual defect found, re-run `visual_self_audit.py` until all programmatic + visual checks pass, and append the mandatory work-log record to `SatMaps/design/MODEL_WORK_LOG.jsonl`.

Attribution-ID: attr-satmaps-ste100-visual-dashboard-20261021-002

