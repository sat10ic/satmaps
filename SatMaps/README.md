# SatMaps — NSE market map & tactical cockpit

A standalone, self-contained view of the Indian cash market for one trading session:
every traded NSE name, grouped by the Screener industry hierarchy, coloured by its
move or quantitative microstructure features, plus market breadth, sector rotation,
and an institutional EOD tactical setup radar.

Open `market_map_2026-09-16.html` in a browser. It needs no server, no network and no
database — the data is embedded in the file at build time (~2.1 MB).

---

## 1. What is in this folder

| Path | What it is |
|---|---|
| `market_map_<session>.html` | The tool. One file per session, data embedded. Open it directly. |
| `build_theme_matrix.py` | The builder. Reads the price store + taxonomy, computes every metric, writes the HTML. |
| `history/` | The builder's snapshot store: `snapshots/<session>.parquet` (symbol level), `themes/<session>.parquet` (theme level), `regime.parquet` (regime series). |
| `views/` | PNG captures of each view, produced by Playwright tools. |
| `tools/*.cjs`, `tools/*.py` | Playwright and Python scripts that verify DOM values and calculation correctness. |
| `indicators/` | Owner's collected TradingView Pine indicators/strategies, bucketed by theme. Catalog: `indicators/README.md`. Not read by the builder — reference material only. |
| `design/MODEL_WORK_LOG.jsonl` | This project's work ledger (append-only). |
| `CALIBRATION.md` | Empirical base rates, detector win rates (+1d/+3d/+10d), and regime/liquidity calibration. |
| `README.md` | This file — what each part does. |
| `BUILD_MAP.md` | How the tool was built: decisions, defects found, how each was verified. |
| `HANDOFF_BUILD_BRIEF.md` | Handoff brief and anti-hallucination contract. |
| `DESIGN_BEGINNER_V3.md` | Beginner-first redesign (V3): 4-step funnel (Tonight → Map → Stock Story → Watchlist & Calculator), plain-language narratives, RMV base coiling, and mode switcher. Implemented in Wave W9. |
| `HANDOFF_BEGINNER_REDESIGN.md` | Executor handoff for the V3 redesign: contract, audit phase, wave protocol, stop conditions. |
| `DESIGN_EARNINGS_AWARE_EP.md` | Spec + build status: true-event-anchored EP watchlists (EP_EVENT / EP_DELAYED / EP_AHEAD). Backend data pipeline BUILT (see §8); builder/UI patch pending per §9 contract. |
| `DESIGN_V2_ADAPTATIONS.md` | Spec: Unidesk v2 → SatMaps adaptations (outcome scorecard, risk heat, regime transition, vision shadow strip, watchlist transitions, payload schema). Plan only — not yet implemented. |


### Canonical constraints

- **One builder:** `build_theme_matrix.py`. There is no second map script — if one appears,
  one of them is wrong and the loser is deleted the same day.
- **One tool per session:** `market_map_<session>.html`, regenerated in place. A superseded
  map is **deleted, not archived** — a stale map left in the folder gets mistaken for
  current, and one built on bad input is worse than no map.
- **Stateful builder, offline output (Charter amendment 2026-09-16):** The generated
  `market_map_<session>.html` stays 100% self-contained and offline (zero runtime servers/APIs).
  The Python builder maintains a snapshot store in `history/` (`snapshots/<session>.parquet`,
  `themes/<session>.parquet`, `regime.parquet`) to compute multi-session rank deltas,
  setup age/persistence, and true regime flip dates. Retention rule: keep all snapshots
  (~200 KB/session; 253 sessions ≈ 50 MB). Builds can opt out via `--no-history` (yielding
  byte-identical HTML) or backfill held sessions in one pass via `--rebuild-history`.
- **No second implementation:** if a metric, detector, or formula exists, import it. Adding a second copy of the same computation fails review regardless of whether it works.
- **Inputs are owned elsewhere:** the taxonomy artefacts live in `unidesk/eval/gateA/` and
  the price store in `data/bhavcopy/`. This project consumes them; it does not own them.
- **Verification bar:** screenshots are not evidence; read the DOM. Every verified claim
  must be checked against real DOM properties and data structures.

---

## 2. The four views

Switch with the `cards | scatter | RRG | radar` buttons in the top header.

### cards (default)
The hierarchy as a grid: **sector** band → **industry group** → **industry** row →
**sub-industry cards** → **stock chips**. Every chip is the same size and carries the
ticker, value, and badge indicators (Strong Start ★, Reactor ⚡, Circuit !UC, IPO *).
- Card headers carry member count, median move, breadth (`b 47%`), turnover ₹ Cr,
  group RS excess, and Reactor activity.
- Cards showing more than 50 names state `+N more, largest by turnover shown`.
- Cards animate smoothly using 60fps FLIP transitions when sorted or filtered.

### scatter
4-Quadrant Strategic Momentum Leadership Scatter:
- **X-axis**: 3-Month Relative Strength vs Market Median (`RS63 pp`).
- **Y-axis**: 5-Day RS Acceleration (`pp`).
- **Bubble Size**: Proportional to $\sqrt{\text{ADTV ₹ Cr}}$.
- **Colour**: Sector.
- **Quadrants**: Leading Momentum (top-right), Emerging Reversals (top-left),
  Weakening Leaders (bottom-right), Laggards (bottom-left).
- Clicking any bubble opens that stock's Dossier Drawer.

### RRG
Relative Rotation Graph of Sector Composites:
- Each sector composite is plotted as `x = RS-Ratio`, `y = RS-Momentum`, normalised
  around 100 with a 10-session opacity-fading tail.
- Quadrants: **Leading** (x,y ≥ 100), **Weakening** (x ≥ 100 > y), **Improving**
  (y ≥ 100 > x), **Lagging** (both < 100).
- Construction: `RS = sector composite / benchmark composite`;
  `RS-Ratio = 100 × RS / SMA(RS, 14)`; `RS-Momentum = 100 × RS-Ratio / SMA(RS-Ratio, 14)`.
- Discloses excluded symbols and sectors in the footer (`N symbols / M sectors excluded`).
- Includes a quadrant status table with RS-Ratio, RS-Momentum, and Heading Angle.

### radar
4-Column Institutional EOD / Pre-Market Tactical Setup Detector:
1. **Episodic Pivots (EP & Delayed EP)**: Volume-backed catalysts ($rVol \ge 2.5x$, gap $\ge 3.5\%$ or return $\ge 7\%$). Delayed EPs identify post-EP consolidation holding $>70\%$ of the initial impulse range.
2. **IPO Base Breakouts & Setups**: Recent listings ($\le 365$ days) breaking out of tight consolidations ($\le 28\%$ base width) on volume expansion, or coiling within $4\%$ of pivot.
3. **High-RS Moving Average Pullbacks**: Established leaders ($RS_{63} \ge 6\text{ pp}$ or $RS_{20} \ge 3\text{ pp}$) above 50-DMA retesting 10/20-EMA on volume dry-up ($rVol \le 1.1x$).
4. **Coiling Volatility Squeezes**: Extreme range compression ($TR / ATR_{14} \le 0.65x$) above 20-DMA.
- Clicking any radar card opens its Stock Dossier Drawer.

---

## 3. Stock dossier drawer & LuxAlgo chart

Clicking any chip, bubble, or radar card slides out the Stock Dossier:
- **Tactical Trade Plan HUD**: Computes Breakout Pivot (`baseHi`), Risk Stop (`baseLo`),
  and 2.5R Target level on the fly. If no base is identified, displays `— (no base identified)`.
- **LuxAlgo Interactive Candlestick Engine**:
  - Canvas 2D rendering of 35-session daily OHLCV candlesticks.
  - Cyan 10-EMA and Gold 20-EMA trend ribbons.
  - Shaded consolidation base box (`[baseLo, baseHi]`) with neon cyan dashed pivot line and label.
  - Sub-chart volume pane with 20-session average volume dashed line.
  - Mousemove crosshair updating exact OHLCV values in header.
- **Microstructure Grid**: Close Price, Day Change %, Rupee Turnover, 20D ADTV (median),
  20D Volume Ratio ($rVol$), Delivery %, Reactor Scale Activity Score (⚡), Order Size
  Surge ($q$-ratio), 20D ADR %, Move in ADR units, 1M Relative Strength, 3M RS Percentile,
  Distance to 52W High, Circuit State, Strong Start (★ open drive), and F&O derivatives status.

---

## 4. Toolbar controls & filters

| Control | Effect |
|---|---|
| `today · 3D · 5D · 7D · 14D · 1M · 3M · 6M` | Window for return calculations (trading sessions, not calendar days). |
| `boxes` | Checkbox toggling per-session mini history boxes on chips in 3D/5D windows. |
| `universe` | Filter dropdown: `All Stocks`, `F&O Only (210)`, `Cash Market`, `Recent IPOs (1Y)`. |
| `theme sort` | Auto Thematic Flow, Highest Group RS, Turnover Surge (rVol), Breadth %, Alphabetical. |
| `chip color` | Nominal Return, Relative Strength, Reactor Activity (⚡), Range Util (ADR), Volume Action (Wealytics Churn/Move). |
| `sector` / `industry` | Hierarchy filters, dynamically cascading. |
| `ETFs` | Checkbox toggling Exchange Traded Funds visibility (collapsed by default). |
| `⚡ Flow Replay` | Simulates multi-session rotation with smooth FLIP layout animations. |

---

## 5. Market regime strip & hot themes ribbon

- **Regime Strip**: Displays top-level regime (`BULL`, `CHOP`, `BEAR`) and substate classification from unidesk Market Breadth V2.0 engine, breadth % (>50 DMA), 5-day breadth slope, net new-high/low ratio, and 25-session universe volume ratio.
- **Hot Themes Ribbon**: Particle flow stream header showing the top leading sub-industries with group RS excess, turnover volume multiple, and Reactor activity. Clicking a pill scrolls directly to that industry card.

---

## 6. Where the data comes from

| Input | Path | Note |
|---|---|---|
| Daily prices | `data/bhavcopy/` | Live store (4,045 files, 2010 → current session). |
| Industry taxonomy | `unidesk/eval/gateA/screener_symbol_join_report.json`, `symbol_taxonomy_fill.jsonl` | Gate-A taxonomy outputs. |
| 4-level hierarchy | `Downloads/Tradetm/screener_data/screener_industries.json` | sector → industry group → industry → sub-industry. |
| Owner workbook | `Downloads/Screener - Industry mapping.xlsx` | Symbol-joinable fallback taxonomy. |
| ETF list | `NSE_ETF_list.csv` (repo root) | NSE `eq_etfseclist.csv`: ETF symbol → underlying. |
| F&O universe | `SatMaps/fno_symbols.json` | 210 F&O-traded symbols extracted from Wealytics RVOL workbook. |
| NSE masters | `EQUITY_L.csv`, `SME_EQUITY_L.csv` (repo root) | Symbol names, ISINs and listing dates. |

---

## 7. Rebuilding & verifying

```bash
cd SatMaps
python build_theme_matrix.py
```

### Verification tools

```bash
cd C:/Users/satta/Downloads/koreanguy
NODE_PATH=unidesk_terminal/node_modules node SatMaps/tools/inspect_tactical.cjs \
  "file:///C:/Users/satta/Downloads/koreanguy/SatMaps/market_map_2026-09-15.html" \
  SatMaps/views/test_tactical_radar.png
```

| Tool | Purpose |
|---|---|
| `tools/inspect_tactical.cjs` | Validates all 4 view modes, tactical radar setup counts, drawer opening, Trade Plan HUD values, and LuxAlgo canvas rendering without errors. |
| `tools/inspect_views.cjs` | Switches through cards → scatter → RRG, reporting visible containers, canvas sizes, breadth tiles, and RRG note. |
| `tools/inspect_map.cjs` | Reads summary text, chip/box/IPO counts, ETF section state. |
| `tools/capture_map_section.cjs` | Screenshots the map scrolled to a named card. |
