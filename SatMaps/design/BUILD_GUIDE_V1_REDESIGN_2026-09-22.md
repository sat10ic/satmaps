> **Status (2026-09-26): BUILT — reference only.** Canonical plan: `SATMAPS_MASTER_SPEC_2026-09-26.md` (see its §9 index).

# SatMaps V1 redesign — step-by-step build guide

Author: Claude Opus 5 · Date: 2026-09-22 · Attribution-ID: `attr-satmaps-build-guide-20260922-015`
**Audience: the coding model that will implement this.** Read this whole file before writing code.
Specs this guide implements: `V1_MASTER_2026-09-22.md` (trade plans §2, card §5, Beginner §6) and `VISUAL_SIGNATURE_V1_2026-09-22.md` (S1–S4).
If this guide and those specs disagree, **this guide wins** (it was written after them, with verified facts).

---

## 0. Read first

### 0.1 Why this guide is so explicit

A previous attempt to build a Finviz-style map produced a haphazard result. Visual quality is hard to judge from code. So this guide:

- gives **exact numbers** (sizes, colours, spring constants, thresholds) instead of adjectives;
- turns every visual requirement into a **measurable check** you run with a toolkit you build first (Phase 0);
- places **Visual Audit Checkpoints** at the points where things usually go wrong;
- adds **owner review gates** where you must stop and wait.

**Rule: a phase is not done until its checkpoint passes with numbers in the log.** "Looks good" is not evidence. Do not describe a screenshot as correct unless the toolkit's measurements say so.

### 0.2 Environment (verified 2026-09-22)

| Fact | Value |
|---|---|
| Project | `C:\Users\satta\Downloads\koreanguy\SatMaps\` |
| Build | `cd SatMaps && python build_theme_matrix.py` (~60 s) → `market_map_<session>.html` |
| Front-end sources | `ui/html/shell.html`, `ui/css/app.css`, `ui/js/app.js`, `ui/js/levels.js`, `ui/js/chart_tv.js`, `ui/js/indicators.js` |
| Vendored libs | `ui/vendor/lightweight-charts.standalone.production.js`, `ui/vendor/d3-hierarchy.min.js` (+ LICENSE) |
| **How JS gets into the HTML** | `build_theme_matrix.py:4190-4194` builds `scripts_bundle` from lightweight-charts, indicators, levels and chart_tv **only**. **`d3-hierarchy` is vendored but NOT inlined.** Every new JS file you create must be added to that bundle, or it will not exist at runtime |
| d3-force | available at `traderlog/ui/node_modules/d3-force` (v3.0.0) if needed; this guide avoids needing it |
| Playwright | `unidesk_terminal/node_modules` — set `NODE_PATH` to it |
| Serving | open via `file:///…/market_map_<session>.html`, or `python -m http.server 8777` in `SatMaps/` |
| **Never touch** | ports **8181** and **4173** |
| Work log | append one JSON line per phase to `SatMaps/design/MODEL_WORK_LOG.jsonl` |

### 0.3 Payload facts you can rely on (verified on 2026-09-21 payload)

| Field / object | Notes |
|---|---|
| `DATA.rows[]` | 2,593 rows. Per row: `s` symbol, `px` close, returns `c` (1D), `c3`, `c5`, `c7`, `c14`, `c21` (1M), `c63` (3M), `c126` (6M), `sector`, `grp`, `ind`, `sub`, `adtvCr`, `adr20` (**percent**), `rvol20`, `rs63Pctile`, `setups[]`, `stage`, `isNew`, `baseHi`, `baseLo`, `above50`, `above200`, `distHi`, `hist`, `listed`, `ipo`, `cap`, `deliveryConf`, `epCatalyst` |
| Null rates | `c126` 15.9%, `c63` 10.6%, `c21` 3.6%, `c14` 2.9%, `c7` 2.0%, `c5` 1.7%, `c3` 1.2%, `c` 0% |
| Coverage | `adtvCr` 98.4%, `cap` **30.9% only** |
| Taxonomy | 14 sectors · 60 industries · 187 sub-industries |
| `DATA.breadth` | keys `dates` (253 sessions, 2025-09-08 → 2026-09-21), `universe`, `series`, `xp`, `mbi`, `labels` |
| `DATA.breadth.series` | `advances, declines, up4, down4, netBreadth, ratio5, ratio10, above10dma, above20dma, above50dma, above200dma, newHighs, newLows, netNhNl, hlLogic, up15in5, down15in5, up25in20, down25in20, xp` |
| `DATA.regime` | **tonight only**, no per-session history (see Phase 6) |
| Candles | `getStockCandles(row)` → array of `[o, h, l, c, v, date]`, ~40 bars |
| Mode toggle | `#btn-mode-beginner`, `#btn-mode-pro` exist |

### 0.4 Global rules

1. **No fabricated values.** A missing input renders `—` plus a reason. Never `|| 0`, never a default number.
2. **Positions may animate; values may not.** A number shown to the user is always a real observation, never an interpolated in-between value.
3. **`prefers-reduced-motion: reduce`** turns every animation into an instant jump, with every capability kept.
4. **No looping motion and no flashing** (WCAG 2.3.1). The only exception is the live-mode breathing dot.
5. **One implementation per formula.** Trade-plan maths lives in `levels.js` only.
6. **Keep the output one self-contained offline HTML file.**

---

## Phase 0 — Build the visual audit toolkit FIRST

You will use this at every checkpoint. Build it before touching the UI.

**Create** `SatMaps/tools/visual_audit.cjs` (Node + Playwright). CLI:

```
node tools/visual_audit.cjs <html_path> <checkpoint_id> [--out views/build_checkpoints/<checkpoint_id>/]
```

It must expose these checks (each returns numbers, and pass/fail against the thresholds given per checkpoint):

| Function | Measures | How |
|---|---|---|
| `contrastAudit(selector)` | WCAG ratio for every visible text node | composite background alpha up the ancestor chain; report count below 4.5:1 (3:1 for ≥ 18.66px or ≥ 14px bold) |
| `minFontSize(selector)` | smallest rendered font size | `getComputedStyle(el).fontSize` on visible leaf text nodes |
| `overflowAudit(selector)` | text clipped by its box | `el.scrollWidth > el.clientWidth + 1` |
| `overlapAudit(selector)` | pairwise overlap of boxes (labels, badges) | `getBoundingClientRect()` intersection area > 1px² |
| `alignmentAudit(selector)` | same-role elements share an x position | report max deviation in px across all instances |
| `canvasCrispness()` | every visible canvas sized for DPR | `canvas.width === round(clientWidth * devicePixelRatio)` (±1) |
| `sampleCanvas(canvasSel, x, y)` | pixel colour at a point | `getImageData` |
| `fpsProbe(action, ms)` | frame timing while an action runs | record `requestAnimationFrame` deltas; report median fps, p95 frame ms, max frame ms |
| `rectTrace(selector, ms)` | an element's rect every frame during a transition | for morph and zoom checks |
| `textCount(selector, regex)` | occurrences of a word or pattern in visible text | for "risk appears once", banned strings |
| `bannedAudit()` | forbidden strings and emoji in visible text | list in Appendix C |
| `screenshot(name, selector?)` | full page, viewport, or element crop | saved under `--out` |

Every run writes `report.json` (all numbers) and `report.md` (a readable table) into the checkpoint folder.

**Also capture baselines now:** run it on the current `market_map_2026-09-21.html` as checkpoint `00_baseline`. Later checkpoints compare against it.

---

## Phase 1 — Plumbing and the motion core

### 1.1 Bundle registration
1. Open `build_theme_matrix.py` at the `scripts_bundle` assembly (currently lines 4190-4194).
2. Add `ui/vendor/d3-hierarchy.min.js` to the bundle **before** any file that uses it.
3. Create empty new files and register each in the bundle, in this order:
   `ui/js/motion.js` → `ui/js/heatmap.js` → `ui/js/breadth_flow.js` → `ui/js/breadth_command.js` → `ui/js/card.js`.
4. Rebuild and confirm in the browser console: `typeof d3 !== "undefined" && typeof d3.treemap === "function"`.

### 1.2 Tokens
Add to the top of `ui/css/app.css` (replace existing duplicates; don't create a second set):

```css
:root{
  --bg:#0a0e13; --surface-0:#0f141b; --surface-1:#141b24; --border:#1f2833; --border-subtle:#18202a;
  --ink-1:#e6edf3; --ink-2:#b4c0cc; --ink-3:#8b98a6; --ink-muted:#6b7785;
  --accent:#4cc2ff; --positive:#3fbf7f; --negative:#f0616d; --caution:#f2b84b;
  --fs-hero:30px; --fs-h1:20px; --fs-h2:15px; --fs-body:13px; --fs-micro:11px;
  --font-ui:"Inter",system-ui,-apple-system,"Segoe UI",sans-serif;
  --font-num:"JetBrains Mono",ui-monospace,"Cascadia Mono",Consolas,monospace;
  --radius-card:10px; --shadow-1:0 1px 2px rgba(0,0,0,.4); --shadow-2:0 8px 24px rgba(0,0,0,.45);
}
.num{ font-family:var(--font-num); font-variant-numeric:tabular-nums; }
```

### 1.3 `motion.js` — the spring core
Implement exactly this API (no library):

```js
// Spring presets
const SPRING = { snappy:{k:300,c:30}, smooth:{k:170,c:26}, heavy:{k:90,c:20} };

// A spring value: call .set(target); read .x each frame; .settled tells when done.
function springValue(x0, preset = SPRING.smooth){ /* state: x, v, target */ }

// Step all live springs once per animation frame, dt clamped to 1/30 s.
// Integration: a = -k*(x - target) - c*v ;  v += a*dt ;  x += v*dt
// Settled when |v| < 0.01 and |x - target| < 0.1 (then snap x = target).

// Global loop: one requestAnimationFrame driving every registered spring;
// stops itself when nothing is moving (no idle rAF).

// Reduced motion: if matchMedia('(prefers-reduced-motion: reduce)').matches,
// set() snaps x = target immediately.

// Helpers:
morph(fromEl_or_rect, toEl, {preset, onDone})   // shared-element transition (Phase 7)
waveDelay(x, y, W, H, totalMs)                   // for colour waves: (x+y)/(W+H)*totalMs
```

### ✅ Visual Audit Checkpoint A — foundations
- `node tools/visual_audit.cjs … A`
- **Pass:** no console errors; `d3.treemap` present; token variables resolve (`getComputedStyle(document.documentElement).getPropertyValue('--accent')` non-empty); `contrastAudit(body)` failures ≤ baseline; `canvasCrispness()` all pass (fix any canvas left at the 300×150 default: set `width/height = clientWidth/clientHeight × dpr` and `ctx.setTransform(dpr,0,0,dpr,0,0)`).
- **Spring unit test** (Node, no browser): a spring from 0 → 100 with `smooth` settles within 0.9 s simulated, overshoot < 8%, and ends exactly at 100.

---

## Phase 2 — Trade-plan engine (P0: do this before visuals ship)

Spec: `V1_MASTER_2026-09-22.md` §2.4 rulebook, §2.5 dynamic rules, §2.7 over-caution sweep.

### 2.1 Builder: emit per-setup plan inputs
In `build_theme_matrix.py`, for every row with setups, emit these **new** fields, computed from the rulebook with real candles:

| Field | Meaning |
|---|---|
| `planFamily` | the setup family that owns the plan (priority: EP > IPO > UNDERCUT_RALLY > HVC/MA_RECLAIM > BASE_ON_BASE > MA_PULLBACK > SQUEEZE/FLAT_BASE_CHEAT > AVWAP_PP > EP_AHEAD > UNVERIFIED) |
| `planPivot` | entry level per rulebook for that family |
| `planStop` | stop level per rulebook for that family (e.g. UNVERIFIED → signal-day low; MA_PULLBACK → min(pullback-day low, MA − 0.25×ADR); BASE_ON_BASE → **latest** base's low, not the whole span) |
| `planTarget` | structural target: highest high of the 60 bars before the base, if above pivot; else measured move `pivot + (baseHi − baseLo)`; `null` if neither exists |
| `patternName` | human pattern label, e.g. `undercut & reclaim · thrust day 1`, `MA pullback`, `IPO base breakout` |
| `listedSessions` | sessions since listing (for IPO bands) |

**T1 fix:** compute `wideBase` **after** the base-store override (`build_theme_matrix.py` ~3239-3240), from the **final published** levels (`planPivot`, `planStop`), in one place.

Evidence tags `ACCUM_IN_BASE`, `THREE_BAR_RESET`, `REACTOR_SURGE` **never** set `planFamily`.

### 2.2 `levels.js`: one function for every surface
Rewrite `computeLevels(row, opts)` to return:

```js
{
  family, pattern,
  pivot, stop, target,                  // from planPivot/planStop/planTarget
  riskPerShare, stopPct, stopAdr,       // stopAdr = ((pivot-stop)/pivot*100)/adr20
  distPct, distAdr,                     // price → pivot; + means price must RISE to trigger
  entryState,                           // 'at' | 'extended' | 'chase' | 'wait'
  entryPrice,                           // pivot when 'at'; current px when extended/chase (re-plan)
  shares, capital, riskRupees, binding, // binding: 'risk' | 'exposure' | 'lot' | 'viability'
  rr,                                   // (target - entryPrice)/(entryPrice - stop), or null if no target
  stopBand,                             // 'normal' | 'wide' | 'refuse'
  flags: []                             // e.g. ['wide-stop','chase-zone','t2t','deliv-weak','locked']
}
```

Entry and stop bands come **only** from the table in V1_MASTER §2.5, applied as:

```
base bands (ADR past pivot):   at ≤ 0.5 · extended ≤ 1.5 · chase ≤ 3 · else wait
IPO (listedSessions ≤ 90) or EP day 1–3:  at ≤ 1.0 · extended ≤ 2.5 · chase ≤ 4 · else wait
+0.5 on every band if rvol20 ≥ 3;  +0.5 if regime BULL;  −0.5 if regime BEAR
+0.5 on every band if riskProfile === 'aggressive'
stop bands (ADR): normal ≤ 2.5 (IPO/EP 3.5) · wide ≤ 4 (IPO/EP 5) · refuse if stopPct > 25
aggressive: +1 ADR on stop bands
refuse also if shares < 1 or position fails the cost-viability floor
```

Add `STATE.riskProfile` (`'standard'` default, stored in `localStorage`), `riskPct` 2 (aggressive allows 2–3), `maxOpenRisk` 8% / 12%.

**Every** plan surface calls `computeLevels`: the radar card, the drawer, the Band-3 sizing panel (**delete its own share maths**, `app.js` ~2928-2935), and `chart_tv.js` plan lines (~614-663, **delete the hand-copied formula**).

### 2.3 Honest indicators
- The ✓ "sized to risk" line appears **only** when `stopBand === 'normal'`. Otherwise show `wide stop · sized down` (caution colour) or the refusal reason.
- Delete `calculateAdrBand` from `indicators.js`. In `calculateEMA`, a missing close returns `null` for that bar, never 0.
- The management line: breakeven at +1R; trail the **10 EMA** (continuation families) or **higher lows** (reversal families); no "upper ADR band" text.

### 2.4 Numeric fixtures (write these as a Node test: `tools/test_levels.cjs`)

| Case | Inputs | Expected |
|---|---|---|
| **REFEX** (UNVERIFIED, standard) | signal-day high 297.00, low 278.65, px 293.20, adr20 3.11, capital 150000, riskPct 2, maxExp 25% | pivot 297.00 · stop 278.65 · riskPerShare 18.35 · stopPct 6.18 · stopAdr 1.99 · distPct +1.30 (price must rise) · entryState `at` · shares **126** (risk alone allows 163; the 25% exposure cap binds: floor(37500/297)) · binding `exposure` |
| **CENTUM** (standard, not IPO) | pivot 4450.00, px 4739.20, adr20 3.94 | distPct **−6.50** (price already above) · distAdr **1.65** past · entryState `chase` if rvol20 < 3, `extended` if rvol20 ≥ 3 · entryPrice = px when extended or chase |
| **Wide stop** | pivot 100, stop 80, adr20 4 | stopAdr 5.0 · stopBand `wide` (standard, non-IPO) · ✓ line absent |
| **Refuse** | pivot 100, stop 70 | stopPct 30 > 25 → stopBand `refuse` |
| **Young IPO** | listedSessions 20, distAdr 2.2 | entryState `extended` (IPO bands), not `chase` |

### ✅ Visual Audit Checkpoint B — plan truth on screen
- Run `node tools/test_levels.cjs`: **all fixtures pass**.
- Rebuild; open the drawer and chart for REFEX and CENTUM.
- **Pass:** the pivot, stop and target numbers **match exactly** across radar card, drawer, sizing panel and chart price lines (read each from the DOM or chart API; any mismatch fails).
- **Pass:** `textCount('#drawer', /✓/)` is 0 when `stopBand !== 'normal'`.
- **Pass:** no card shows two different signs for the same distance: `textCount('.radar-card', /above trigger|below trigger/)` agrees in sign with the `distPct` shown.
- **Log** the four numbers per surface for both symbols.

---

## Phase 3 — The stock card

Spec: V1_MASTER §5.3 (layout) and §5.4 (rules). Implement in `ui/js/card.js` as **one** function `renderStockCard(row, {mode, density})` used by Pro radar **and** Beginner lists.

### 3.1 Structure (top to bottom, exact order)

| Row | Content | Style |
|---|---|---|
| 1 Header | rank (zero-padded, `01`, **position in this list**) · symbol · price · day change `▲/▼` · lights `L T B E` · at most **2** badges (priority: NEW, then the single most important hazard) | symbol 15px/700 `--ink-1`; price and change `.num` 13px; lights 12px glyphs |
| 2 Context | industry · theme rank + arrow · **`patternName`** | 11px `--ink-3`, one line, ellipsis |
| 3 Catalyst | catalyst status + delivery flag | 11px, only if present |
| 4 Chart | 40 real candles (`getStockCandles`), dashed trigger line (`--accent`, dash 3/3), dashed stop line (`--negative`, dash 3/3) | canvas 100% width × 64px, DPR-scaled |
| 5 Geometry strip | bar from stop to pivot with a price marker; left label `distPct / distAdr` (**one sign convention**: `+` = price must rise); right label `stop x.x ADR` + stop band word | bar 4px, marker 8px circle |
| 6 Consequence | `If stopped −₹X · N sh · if locked −5%: −₹Y` | 12px `--ink-1`: **the only place the word "risk"/"stopped" money appears** |
| 7 Why size | `Why N sh: <binding in words>` | 11px `--ink-3` |
| 8 Meters | stop room (4 bands: ≥1.5 roomy · 1.0–1.5 OK · 0.75–1.0 tight · <0.75 inside noise) · cleanliness · liquidity (`position is x% of ADTV`) · `Q score @n/8` | segmented bars as real `<span>`s, not glyphs |
| 9 Actions | Watch · Act · Skip · expand chart | buttons 28px high |

Entry state changes rows 5–7: `extended` / `chase` show the re-planned entry from current price and the flag; `wait` replaces rows 5–7 with `extended +x ADR — wait for a pullback or new base · re-arms above ₹Z`.

**Beginner mode** uses the same function: numbers are replaced by words (`Top 34%` instead of `RS63 34`, `stop room: tight` instead of `0.9 ADR`). Layout does not change.

### 3.2 Remove
The `?` after symbols (or give it a tooltip explaining it), `ADR MAX`, the RISK badge, the PRIOR RUNNING and FORMING pills (the stage becomes part of `patternName`), every duplicate of the plan numbers in the drawer header (the drawer shows them once).

### ✅ Visual Audit Checkpoint C — card
Capture: `C_radar.png`, crops of 3 cards, the same 3 in Beginner mode.

| Check | Threshold |
|---|---|
| `overflowAudit('.radar-card *')` | 0 |
| `overlapAudit('.radar-card .badge, .radar-card .lights')` | 0 |
| badges visible per card | ≤ 2 |
| `textCount('.radar-card', /\brisk\b/i)` per card | exactly 1 (in the consequence line) |
| `minFontSize('.radar-card')` | ≥ 11px |
| `contrastAudit('.radar-card')` | 0 failures |
| `alignmentAudit` of the geometry-strip left edge across all cards | ≤ 1px |
| numeric elements using `.num` | 100% (check `font-family` of every element whose text matches `/^[−+-]?[\d,.]+/`) |
| sign consistency | every card: sign of the displayed distance equals `sign(pivot − px)` |
| Beginner vs Pro | identical card height ±4px; no digits in Beginner meter labels |

**Answer in the log, yes/no, from the crops:** Does the eye land on symbol → pattern → chart → consequence, in that order? Is anything repeated? Is any element unexplained? (If you cannot answer yes / no / no, iterate.)

---

## Phase 4 — Beginner heatmap (Finviz-style)

Spec: VISUAL_SIGNATURE S3. Implement in `ui/js/heatmap.js`: `renderHeatmap(container, rows, {window, sizeBy})`.

### 4.1 Where it goes
Read `ui/html/shell.html` and find the Beginner **Map** step container (the stepper's step 2). **Do not guess the id; read it.** The heatmap replaces that step's current content in Beginner mode only.

### 4.2 Layout — exact parameters
```js
const root = d3.hierarchy({children: sectors})           // sector → industry (ind) → stock
  .sum(d => d.adtvCr ?? 0)                               // size = 20-day turnover (cap covers only 30.9%)
  .sort((a,b) => b.value - a.value);
d3.treemap()
  .tile(d3.treemapSquarify.ratio(1))
  .size([W, H])                                          // W = container width, H = max(520, W*0.52)
  .paddingOuter(2)
  .paddingTop(d => d.depth === 1 ? 18 : d.depth === 2 ? 13 : 0)  // sector bar 18px, industry bar 13px
  .paddingInner(1)
  .round(true)(root);
```
- Exclude ETFs and `(unmapped)`; show `n excluded` under the legend.
- Rows with `adtvCr == null` (1.6%) go in a small `no turnover data (n)` list below the map, never sized as 0.

### 4.3 Colour — Finviz-style diverging scale
| Return (1D) | −3% or less | −2% | −1% | 0% | +1% | +2% | +3% or more |
|---|---|---|---|---|---|---|---|
| Colour | `#f63538` | `#bf4045` | `#8b444e` | `#414554` | `#35764e` | `#2f9e4f` | `#30cc5a` |

Interpolate linearly between stops. For other windows scale the ±3% endpoints: 3D ±5, 5D ±6, 7D ±7, 14D ±9, 1M ±12, 3M ±20, 6M ±30. Null return for the window → tile colour `#2a2e36` with a diagonal hatch, label `—`.
Background / gap colour: `#262931`.

### 4.4 Labels
| Tile size | Content |
|---|---|
| w ≥ 60 and h ≥ 34 | ticker 13px/700 `#fff` centred, return 11px below |
| w ≥ 34 and h ≥ 16 | ticker 10px/700 only |
| smaller | nothing (shown on hover) |

Sector bars: uppercase, 11px/700, `#e6edf3` on `#1c2027`, left-aligned with 4px padding, and the sector's median return right-aligned. Industry bars: 10px, `--ink-3`.
Render tiles and text on **one canvas** (DPR-scaled). Only the hover tooltip is DOM.

### 4.5 Interaction
- **Hover a tile:** redraw it scaled 1.06 about its centre with `--shadow-2` and a 1px `#ffffff66` outline; a DOM tooltip shows name, industry, returns for all windows as a mini bar strip, ADTV, setup (if any). Hit-testing: a flat array of leaf rects; look up with a uniform grid index (40px cells).
- **Click a sector bar:** zoom. Recompute the treemap for that sector alone at full `W × H`. Animate every descendant rect from its current rect to its new one using `springValue` (`heavy` preset) on x, y, w, h. Show the breadcrumb `All › <Sector>`; `Esc` or clicking the breadcrumb springs back.
- **Click a stock tile:** open the card (Phase 7 morph; until then, open the drawer).
- **Window change:** recolour with a diagonal wave, where each tile changes colour after `waveDelay(x, y, W, H, 300)` ms. The colour switches **instantly** at its delay: values snap, only the timing is staggered.

### ✅ Visual Audit Checkpoint D — heatmap  ⛔ OWNER REVIEW GATE
Capture: `D_full.png` (1600×1000), `D_zoom_financials.png`, `D_hover.png`, `D_5D.png`.

| Check | Threshold |
|---|---|
| every leaf rect inside its parent rect | 100% |
| gap between sibling tiles | 1px (±0.5) everywhere |
| `sampleCanvas` at 20 random tile centres vs expected colour for that return | ΔRGB ≤ 6 per channel |
| no label wider than its tile (measure `ctx.measureText`) | 0 violations |
| sector-bar height | 18px ±1; industry bar 13px ±1 |
| zoom: `rectTrace` of 5 tiles | start = pre-zoom rect ±2px; end = post-zoom rect ±2px; no frame jumps > 20% of total travel |
| `fpsProbe(zoom)` | median ≥ 55 fps, max frame ≤ 50 ms |
| `fpsProbe(hover sweep across 50 tiles)` | median ≥ 58 fps |
| ETFs / unmapped / null-ADTV | excluded and counted on screen |

**Stop here.** Send `D_*.png` and `report.md` to the owner and wait for approval before Phase 5. Reference for the look: a Finviz sector map: dense tiles, 1px dark gaps, bold tickers, flat colours, no rounded corners, no gradients.

---

## Phase 5 — Breadth Flow (replaces the scatter)

Spec: VISUAL_SIGNATURE S1. Implement in `ui/js/breadth_flow.js`. It replaces the `scatter` view button's content in Pro mode (keep the button, rename its label to `flow`).

### 5.1 Layout — deterministic, not a force simulation
Deterministic layout makes the check reproducible.

1. **Columns:** one per sector (14), ordered by median return for the current window, descending. Column width = `(W − 60) / nColumns`; 60px left axis.
2. **y:** `yScale(return)` with the domain clamped to the 2nd–98th percentile of that window's returns across all rows; clamped rows are drawn **on the edge** with a small ▲/▼ marker.
3. **Radius:** `r = 2 + 4 * sqrt(adtvCr / maxAdtv)` → 2–6px.
4. **Beeswarm dodge (per column):** sort the column's particles by y. For each particle, try x offsets `0, +d, −d, +2d, −2d, …` (d = 1px) from the column centre, and take the first offset where it doesn't overlap any already-placed particle whose |Δy| < r₁ + r₂ + 0.5. Cap the offset at ±(colWidth/2 − 4); if no slot is free, stack at the cap (log the count).
5. **Null return for this window:** the particle goes into a **tray** under the column, a grey strip labelled `no 6M data (n)`. **Never at 0%.**

### 5.2 Rendering
Canvas 2D, DPR-scaled, one canvas. Draw order: column background density glow (a vertical violin from a kernel density of y, 8% opacity) → zero line (`--ink-muted`, 1px) → particles → hover layer. Particle fill: `--ink-2` at 70% opacity by default; with a lens active, the lens colour.

### 5.3 Column footer (DOM)
Under each column: breadth `▲ 78%` (share of the column's rows with return > 0, over rows with data), median return `.num`, and the change in breadth versus the previous window (`↑ +12pp`). The **sum of `n` across columns plus the trays must equal the rows shown**; display the total in the corner.

### 5.4 Motion
- **Window change:** compute the new layout (targets), then drive each particle's x and y with `springValue` (`smooth`). Staggered start: 0–120ms by column index.
- **Play:** step through 1D → 3D → 5D → 7D → 14D → 1M → 3M → 6M, holding each 1.2s after settle. With Play on, draw a **fading trail**: each particle keeps its last 12 positions, drawn as a line from 40% to 0% opacity.
- **Drill-down:** click a column → columns become that sector's industries (`ind`). Particles spring from the old column to their new one; the old header shrinks into the breadcrumb (`All › Health`). Click again → sub-industries (`sub`). `Esc` goes up one level.
- **Hover:** the hovered particle scales to 1.6 and gets a 6px `--accent` glow; neighbours within 20px are pushed out by up to 4px (spring, `snappy`) and return on leave. A DOM mini-card shows symbol, **real** return for every window as a bar strip, RS, ADTV, setup.
- **Brush:** drag on the left axis to select a return band; particles outside it drop to 15% opacity; footers show `n in band`.
- **Lens toggle:** None / RS percentile / has setup / NEW tonight / stage. Recolour as a left-to-right wave (60ms per column).
- **Shortlist toggle:** the radar's names get a steady 2px `--accent` ring; everything else drops to 15%.

### ✅ Visual Audit Checkpoint E — Breadth Flow  ⛔ OWNER REVIEW GATE
Capture: `E_1D.png`, `E_1M.png`, `E_6M.png`, `E_drill_health.png`, `E_hover.png`, `E_brush.png`, plus a 6-second screen recording of Play if your harness supports video.

| Check | Threshold |
|---|---|
| after settle, `|particle.y − yScale(value)|` | ≤ 1px for all particles |
| overlaps between particles in a column (distance < r₁ + r₂ − 0.5) | 0 (or logged capped stacks ≤ 1% of rows) |
| particles with null window return drawn inside the plot | 0 (all in trays) |
| Σ column n + Σ tray n | = rows shown |
| tooltip value **during** a transition vs `row[windowKey]` | exact match (values never interpolate) |
| `fpsProbe(window change)` | median ≥ 55 fps, max frame ≤ 50 ms |
| `fpsProbe(Play full cycle)` | median ≥ 50 fps |
| drill-down: every particle ends in the column of its `ind` | 100% |
| reduced motion on | window change completes in one frame; all features still reachable |

**Answer in the log, yes/no, from `E_1D.png` and `E_6M.png`:** can you tell which sector is broadest in each? Can you see that the column shapes changed between the two? If either is no, adjust the y-domain clamp or the particle radius and re-check.

**Stop here** and send the captures and `report.md` to the owner.

---

## Phase 6 — Breadth Command (breadth as a screen)

Spec: VISUAL_SIGNATURE S2. Implement in `ui/js/breadth_command.js`. Add a top-level view button `breadth` in Pro mode, placed first after the tape. Keep the old collapsible panel only until this passes, then delete it.

### 6.1 Builder addition (required)
The payload has **no per-session regime history**. In `build_theme_matrix.py`, read `history/regime.parquet` and emit `DATA.breadth.regimeSeries`: an array aligned to `DATA.breadth.dates`, with the regime string where known and `null` elsewhere. The store covers ~128 sessions of the 253, so **about half will be null: draw bands only where known.**

### 6.2 Instruments
| Instrument | Data | Visual spec |
|---|---|---|
| **Heartbeat** (hero, full width, 180px) | `series.above50dma` over `dates` | area chart, `--accent` line 1.5px, fill 12% opacity; regime bands behind (BULL `#3fbf7f` 6%, CHOP `#f2b84b` 6%, BEAR `#f0616d` 6%); 50% reference line dashed |
| **Net breadth gauge** | `series.netBreadth` | 180° gauge, needle on a `smooth` spring; last 20 sessions as faint ticks on the arc |
| **A/D river** | `series.advances`, `series.declines`, last 60 sessions | streamgraph around a centre line: advances up (`--positive`), declines down (`--negative`) |
| **Participation ridgeline** | `above10dma`, `above20dma`, `above50dma`, `above200dma` | four stacked ridgelines (40px each, shared x) |
| **NH − NL** | `newHighs`, `newLows`, `netNhNl` | diverging bars (highs up, lows down) with the net as a line |
| **Thrust lamps** | `up15in5`, `down15in5`, `up25in20`, `down25in20` | four lamps with the value; **lit** when the latest value ≥ its own 90th percentile over the 253 sessions (compute client-side); lighting = one 600ms bloom, then steady |
| **Stockbee ratios** | `ratio5`, `ratio10` | two needles on one dial; 1.0 marked |
| **XP dial** | `series.xp`, `DATA.breadth.xp` | large radial dial, needle on a spring, history arc |

### 6.3 Scrub
Pointer-down and drag on the Heartbeat selects a session index. Every instrument renders **that session's real values** (needles spring to them; numbers snap). A vertical cursor line and the date show on the Heartbeat. Release returns to today; a pin icon keeps the scrubbed date.

### ✅ Visual Audit Checkpoint F — Breadth Command
| Check | Threshold |
|---|---|
| every displayed number at scrub index i equals `series[key][i]` | exact, 10 random indices |
| regime bands drawn only where `regimeSeries[i] != null` | 100% |
| lamp lit ⇔ latest ≥ p90 | 4 of 4 |
| `fpsProbe(scrub drag across full width)` | median ≥ 55 fps |
| `overlapAudit` of instrument labels | 0 |
| `contrastAudit` | 0 failures |

---

## Phase 7 — Morph and physics layer

Spec: VISUAL_SIGNATURE S4.

### 7.1 Shared-element morph (the signature transition)
`morph(origin, targetEl)` in `motion.js`:
1. Measure the origin rect: a chip's `getBoundingClientRect()`, or for canvas items (heatmap tile, flow particle) the item's rect converted to page coordinates.
2. Create an overlay `div` at the origin rect, using the origin's background colour and radius.
3. Spring its `left, top, width, height, border-radius` to the target's rect (`heavy`), and its background to `--surface-1`.
4. At 70% of the travel, fade the target's content in (opacity 0 → 1, 150ms); then remove the overlay.
5. Close runs the reverse into the **same origin rect** (store it).
6. Behind the opened card, scale the page layer to 0.98 and dim it to 80%.

Apply to: radar card → drawer, heatmap tile → card, flow particle → card, card mini-chart → full chart (the canvas grows; the candles stay the same candles).

### 7.2 Micro-physics
| Effect | Spec | Where |
|---|---|---|
| Press | scale 0.96 on pointer-down, spring back (`snappy`) | all buttons |
| Magnetic hover | target shifts up to 3px toward the cursor inside a 24px radius, springs back | primary buttons, view switcher |
| Card tilt | up to 4° rotateX/rotateY toward the cursor, plus a moving highlight (radial gradient at 8% opacity) | radar cards |
| Cursor spotlight | a 160px radial light following the cursor; the rest of the canvas at 92% brightness | heatmap, Breadth Flow |
| Ripple | expanding circle from the click point, 400ms, 12% opacity | Watch / Act / Skip |

All disabled under reduced motion (the morph becomes an instant open).

### ✅ Visual Audit Checkpoint G — motion
| Check | Threshold |
|---|---|
| `rectTrace(morph)`: start = origin ±2px, end = target ±2px | pass |
| morph duration to settle | ≤ 650ms |
| close returns to the same origin rect | ±2px |
| `fpsProbe(morph)` | median ≥ 55 fps, max frame ≤ 40ms |
| reduced motion: open/close/drill all work, 0 animation frames | pass |
| no layout thrash: `PerformanceObserver` long tasks > 50ms during any transition | 0 |

---

## Phase 8 — Beginner rebuild and final polish

Spec: V1_MASTER §6.

1. **Tonight:** delete the narrative paragraph, the four stat tiles, the leading/lagging lists and the eight-card grid. Replace with the 30px regime word over a breadth mini-heartbeat, the fixed 3-line brief (each clause a number with its window and `n`; template in V1_MASTER §6.2), and the shortlist as `renderStockCard(row, {mode:'beginner'})`.
2. **Map:** the heatmap from Phase 4.
3. **Stock Story:** the card at full width, then the chart **always** (with or without a setup), then history. Lead with the consequence line.
4. **Watchlist:** card rows with days-on-list and `ran away` / `went stale` flags.
5. Mode button labels become **Words** / **Numbers**.
6. Replace every emoji icon with inline SVG (Appendix B).

### ✅ Visual Audit Checkpoint H — final
| Check | Threshold |
|---|---|
| `bannedAudit()` (Appendix C) | 0 hits |
| `contrastAudit(body)` | 0 failures |
| `minFontSize(body)` | ≥ 11px |
| `overflowAudit(body)` | 0 |
| `canvasCrispness()` | all pass |
| console errors | 0 |
| header height (top of page → first content) | ≤ 140px at 1600×1000 |
| every Phase A–G check re-run | all still pass |

---

## Appendix A — Spring and timing constants
`snappy {k 300, c 30}` hover and press · `smooth {k 170, c 26}` layout, particles, needles · `heavy {k 90, c 20}` morphs and zooms · colour wave 300ms total · column stagger 0–120ms · Play hold 1.2s · trail 12 positions.

## Appendix B — Icons
Create `ui/icons.manifest.json`: `{ name, svgPath, meaning, ariaLabel | decorative }`. Inline the SVGs at build time; icons use `currentColor`; decorative ones get `aria-hidden="true"`. Replace ⚡ 🚀 🎯 🌰 ⛈️ 🏛 🔥 and any other emoji in `shell.html` / `app.js`.

## Appendix C — Banned strings (Beginner and everywhere)
`Indian equities closed` · `demonstrated the strongest` · `Tap for` · `Explore Market Map` · `Treat as speculative momentum` · `Position sized to exact risk percentage` (unless `stopBand === 'normal'`) · any character matching `/\p{Extended_Pictographic}/u` in visible text.

## Appendix D — Performance budgets
| Interaction | Budget |
|---|---|
| boot to first meaningful paint | ≤ 1.5s |
| hover response | ≤ 1 frame |
| window change settle (Flow, heatmap recolour) | ≤ 700ms, ≥ 55 fps median |
| morph | ≤ 650ms, ≥ 55 fps median |
| any long task during interaction | none > 50ms |

## Appendix E — Log format (one line per phase)
```json
{"timestamp":"<ISO+05:30>","model":"<id>","attribution_id":"attr-satmaps-redesign-<phase>-<date>",
 "phase":"P4","checkpoint":"D","report":"views/build_checkpoints/D/report.json",
 "checks":{"<name>":{"value":…,"threshold":…,"pass":true}},
 "yes_no_answers":{"eye_order_ok":true},"skipped":[],"owner_gate":"waiting|approved"}
```

---

## Risks
- **Performance on the owner's laptop** is the biggest unknown. Run every `fpsProbe` there, not only on a dev machine. If Breadth Flow misses its budget at 2,600 particles, reduce draw cost first (skip glow, batch fills by colour) before considering WebGL.
- **The per-setup stop rules (Phase 2) change what the radar shows.** Expect the shortlist composition to shift. That's intended, and the §2.6 backtest sets the final bands.
- **`regimeSeries` covers ~half the breadth history.** Bands will be partial; that's correct, not a bug.
- **`Assumption:`** the Finviz colour stops in §4.3 are the commonly used Finviz palette, reproduced from general knowledge rather than sampled from the site. The owner's review at Gate D is the check.
