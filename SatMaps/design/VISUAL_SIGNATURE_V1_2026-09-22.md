> **Status (2026-09-26): HISTORICAL.** Canonical plan: `SATMAPS_MASTER_SPEC_2026-09-26.md` (see its §9 index).

# SatMaps V1 — visual signature redesign

Author: Claude Opus 5 · Date: 2026-09-22 · Attribution-ID: `attr-satmaps-visual-signature-20260922-014`
Supersedes the visual sections of `V1_MASTER_2026-09-22.md` (§7) and `DESIGN_UPGRADE_V1_2026-09-22.md`. The master doc's trade-plan and correctness sections still stand.

Earlier visual suggestions were incremental polish. This doc is the opposite: **four signature experiences** that change what the tool feels like to use, plus a motion system that makes everything move with physical weight.

---

## 0. The concept: a living market

The market is ~2,600 moving things. The tool should *show them moving*: particles that flow, settle, split and regroup under real forces, not cells that change colour.

**Four signatures:**

| # | Signature | Replaces | Answers |
|---|---|---|---|
| S1 | **Breadth Flow** — sector columns of live particles, animated across timeframes | the scatter (noise today) | *Where is money flowing, how broad is it, and is it accelerating?* |
| S2 | **Breadth Command** — breadth promoted to a first-class screen of instruments | the collapsed "Market breadth (expand)" panel | *Should I be aggressive tonight?* |
| S3 | **Heatmap** — a Finviz-style nested treemap for Beginner mode | the Beginner map step | *What happened today, at a glance?* |
| S4 | **Morph & physics system** — spring motion, shared-element transitions, magnetic hover | every transition in the app | *Makes the whole tool feel like one physical object* |

**One honesty rule governs every animation:** *positions may interpolate; values may not.* A particle can glide between two places, but the number it shows snaps to real observations and is never shown half-way between two sessions. (The dropped RTS prototype proved this rule works.)

---

## S1 · Breadth Flow — the scatter replacement

### What it is

Each **sector is a vertical column**. Each **stock is a particle** in its column, positioned **vertically by its return** over the selected window. A zero line runs across all columns. Above the line = up, below = down.

The column *shape* is the breadth: a column bulging above the line is broad strength; a thin spike of a few names above a mass below is narrow leadership.

```
  +12% ┤        ·                    ·
       │       ·•·        ·         •·•
   +6% ┤      •••••      •·•       •••••               ·
       │     •••••••    •••••     •••••••     •       •••
    0% ┼━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  zero line
       │      •••••     •••••••    •••        •••••   •••••
   −6% ┤       •••     •••••••••    •         •••••••  •••••••
       │        ·       •••••••               •••••••••••••••
  −12% ┤                  •                     •••     •••
       └──────┬─────────┬─────────┬──────────┬─────────┬──────
            Health    Finance    Energy     IT       Metals
            ▲78% ↑    ▲41%       ▲70%       ▲22% ↓   ▲19% ↓↓     ← breadth % + direction vs prior window
            med +2.1  med −0.4   med +1.6   med −1.8 med −3.2
```

### Encodings

| Channel | Meaning |
|---|---|
| Column (x) | sector; click drills to industry, click again to sub-industry |
| Vertical position (y) | return over the window (1D → 6M), clamped to a robust range with the clamped names drawn as edge markers |
| Horizontal spread within a column | collision avoidance (a beeswarm), so every stock is visible and density *is* the visual |
| Particle size | √ADTV: liquid names are bigger |
| Particle colour | neutral by default; one accent lens at a time (RS percentile, setup present, NEW tonight, stage) |
| Column footer | breadth % up, median return, and an arrow for the change in breadth versus the previous window |
| Column background | a soft vertical density glow (a violin shape) behind the particles, so the distribution reads even when zoomed out |

### The timeframe animation (the core of it)

Press **1D → 3D → 5D → 7D → 14D → 1M → 3M → 6M**, or hold **Play**:

- Every particle **springs** to its new height. The column visibly swells, sinks, splits or tightens.
- Short windows show **churn**; long windows show **trend**. Watching the same column across 1D → 6M shows whether today's move is fresh (1D up, 6M flat) or late-stage (6M up, 1D fading).
- **Flow trails:** with Play on, each particle leaves a fading 400ms trail, so the direction of motion is visible as streaks. Particles that moved furthest leave the longest streaks: the eye goes straight to real movers.
- Values on hover always show the **real** return for the selected window. Only the position animates in between.

### Interactions

| Gesture | Behaviour |
|---|---|
| **Hover a particle** | it lifts (scale 1.6, glow), neighbours repel slightly, and a floating mini-card shows ticker, return for every window as a tiny bar strip, RS, ADTV, setup |
| **Hover a column** | the column brightens and others dim to 30%; a rail on the side shows that sector's breadth history as a sparkline |
| **Click a column** | the column **explodes** into its industries: particles fly apart into new columns with springs, headers re-form. Breadcrumb `All › Health › Pharma` |
| **Click a particle** | the particle **morphs** into the stock card (S4 shared-element transition) |
| **Drag vertically on the axis** | brushes a return band (e.g. +3% to +8%); everything outside fades; the count per column updates live |
| **Toggle lens** | colour re-flows as a wave travelling left to right (60ms stagger per column) |
| **"Shortlist" toggle** | the ~15 shortlisted names get a steady halo and every other particle drops to 15% opacity |

### Why this beats the scatter

The scatter plots RS against acceleration for 2,600 names and becomes one orange blob. Breadth Flow asks one question per column, *how are this group's members moving*, and makes the answer the shape. It also doubles as a breadth view: a whole row of columns sinking together **is** a breadth washout, visible in one frame.

### Build notes

- **Rendering:** Canvas 2D (WebGL only if profiling demands it). 2,600 particles with springs run comfortably at 60fps on Canvas.
- **Layout:** `d3-force` with `forceX` (column centre), `forceY` (return), `forceCollide` (radius). Vendor `d3-force` (~20KB, pinned) next to the already-vendored `d3-hierarchy`.
- **Data:** `c, c3, c5, c7, c14, c21, c63, c126`, `sector / grp / ind / sub`, `adtvCr`, `rs63Pctile`, `setups`, `isNew`, `stage`. **All present in the payload today.**
- **Budget:** timeframe transition ≤ 700ms to settle; ≥ 55fps during it; hover response ≤ 16ms.

---

## S2 · Breadth Command — breadth as a first-class screen

Breadth decides how hard to push. Today it's a collapsed panel of 15 equal tiles with sparklines. It becomes **its own screen** (a top-level tab, and the first thing Pro mode shows after the tape).

### Layout

```
┌──────────────────────────────────────────────────────────────────────────────────┐
│  MARKET HEARTBEAT                                                    253 sessions │
│  ╭──────────────────────────────────────────────────────────────────────────╮    │
│  │ ▁▂▃▅▇▆▅▃▂▁▁▂▄▆▇█▇▅▃▂▁▂▃▄▅▄▃▂▁▁▁▂▃▂▁   % above 50DMA  ░░ regime bands behind  │    │
│  ╰──────────────────────────────────────────────────────────────────────────╯    │
│  scrubbable: drag across it and every instrument below replays that day          │
├──────────────────────────────┬──────────────────────────────┬────────────────────┤
│  DIRECTION                   │  PARTICIPATION               │  THRUST            │
│   ◖ Net breadth gauge ◗      │   ridgeline: % above         │   ▲ 52  ≥15% up/5d │
│      −4.25                   │   10 / 20 / 50 / 200 DMA     │   ▼ 19  ≥15% dn/5d │
│   ◖ A/D river ◗              │   stacked, animated          │   ▲113  ≥25% up/20d│
│   advances ↑ / declines ↓    │   NH − NL diverging bars     │   ▼ 30  ≥25% dn/20d│
│   as a flowing river         │   123 highs / 64 lows        │   thrust lamps     │
│                              │                              │   light when       │
│   5d ratio 0.97  10d 1.20    │   HL Logic 2.56              │   a threshold hits │
├──────────────────────────────┴──────────────────────────────┴────────────────────┤
│  XP DIAL (own-map replay) 250  ▲0/20d  ·  10R 77 · 20R 50 · 50R 62 · burst 286    │
│  a large radial dial, needle springs to value, history arc behind it              │
└──────────────────────────────────────────────────────────────────────────────────┘
```

### The instruments

| Instrument | Visual | Data (all present) |
|---|---|---|
| **Market Heartbeat** | a wide, scrubbable area chart of % above 50DMA with regime bands shaded behind; the hero of the screen | `breadth.series.above50dma`, regime history |
| **Net breadth gauge** | semicircular gauge, needle springs to value, zero at 12 o'clock, the last 20 sessions as a faint arc of ticks | `netBreadth` |
| **A/D river** | advances flow up and declines flow down from a centre line as a streamgraph over 60 sessions; the river widens on big days | `advances`, `declines` |
| **Participation ridgeline** | four stacked ridgelines (above 10/20/50/200 DMA) sharing a time axis; the gap between them shows whether short-term strength is broadening into long-term | `above10dma … above200dma` |
| **NH − NL** | diverging bars, highs up in green and lows down in red, with the net as a line | `newHighs`, `newLows`, `netNhNl` |
| **Thrust lamps** | four lamps (15% up/down in 5 days, 25% up/down in 20 days). A lamp **lights** with a single bloom when its count crosses its historical 90th percentile | `up15in5`, `down15in5`, `up25in20`, `down25in20` |
| **Stockbee ratios** | two needles on a shared dial (5-day, 10-day) with the 1.0 line marked | `ratio5`, `ratio10` |
| **XP dial** | a large radial dial with the needle on a spring and a history arc | XP dial fields |

### The scrub

Dragging across the **Heartbeat** replays history: every instrument below animates to that session (needles swing, the river re-shapes, lamps relight). This turns 253 sessions of breadth into something you can *feel*: how the last correction looked, how the last thrust looked, and how tonight compares.

---

## S3 · Heatmap — the Beginner map (Finviz-style)

The Beginner map becomes a **nested treemap**: sectors are large blocks, industries are blocks inside them, and stocks are tiles inside those. Tile size is **liquidity** and tile colour is **return**. This is the most readable "what happened today" picture there is, and every beginner already knows how to read it.

```
┌─ FINANCIAL SERVICES ─────────────────────────┬─ HEALTHCARE ───────────────┬─ IT ────────┐
│┌─ Banks ─────────────────┐┌─ NBFC ──────────┐│┌─ Pharma ──────────────┐   │┌─ Software ┐│
││ HDFCBANK │ ICICIBANK     ││ BAJFINANCE      │││ SUNPHARMA │ DIVISLAB  │   ││ TCS  INFY ││
││  +1.2%   │   +0.8%       ││   −0.4%         │││  +3.1%    │  +2.4%    │   ││ −1.8 −2.1 ││
││──────────┼───────────────││─────────────────│││───────────┼───────────│   ││───────────││
││ SBIN     │ KOTAK │ AXIS  ││ CHOLAFIN│MUTHOOT│││ CIPLA │LUPIN│ LAURUS  │   ││WIPRO HCL  ││
│└─────────────────────────┘└─────────────────┘│└───────────────────────┘   │└───────────┘│
└──────────────────────────────────────────────┴────────────────────────────┴─────────────┘
    ■ −3%  ■ −2%  ■ −1%  ■ 0  ■ +1%  ■ +2%  ■ +3%          size: 20-day turnover   window: 1D ▾
```

| Design choice | Why |
|---|---|
| **Size by 20-day turnover (ADTV), not market cap** | market-cap coverage in SatMaps is incomplete; turnover covers every row. Offer market cap as a toggle only where coverage allows, and say so |
| **Diverging colour, clamped at ±3% for 1D** (scaled per window) | a single +40% microcap can't wash out the palette |
| **Labels scale with tile area** | large tiles show ticker + return; small ones show the ticker only; tiny ones show nothing and reveal on hover |
| **Hover** | the tile lifts with a soft shadow and grows ~8% (neighbours don't move); a tooltip shows name, returns across windows, and setup if any |
| **Click a sector header** | **zoom**: the treemap animates so the sector fills the screen (tiles grow from their current positions, not a cut); breadcrumb and Esc to zoom back out |
| **Click a stock** | the tile **morphs** into the stock card (S4) |
| **Timeframe switch** | colours re-flow in a diagonal wave from top-left (400ms total), so the change is visible as a sweep rather than a flicker |
| **ETF and unmapped rows** | excluded by default with a disclosed count |

Build: `d3.treemap` with `treemapSquarify`. `d3-hierarchy` is **already vendored** in the repo. Canvas render for ~2,600 tiles, with a DOM layer only for the hovered tile and its tooltip.

---

## S4 · The morph & physics system

This is what makes it feel stunning rather than decorated: **everything is one physical object.** Nothing appears from nowhere; it grows out of what you clicked.

### Springs, not durations

Replace every `transition: 200ms ease` with spring physics: stiffness, damping and mass. Springs overshoot slightly and settle, so objects feel weighted, and interrupting a spring mid-motion stays smooth.

```js
// ~30 lines, no library: a critically-damped spring step
function spring(x, v, target, k = 170, c = 26, dt = 1/60){
  const a = -k * (x - target) - c * v;   // Hooke + damping
  v += a * dt; x += v * dt; return [x, v];
}
```

Three presets cover everything: **snappy** (k 300, c 30) for hover · **smooth** (k 170, c 26) for layout · **heavy** (k 90, c 20) for drawers and zooms.

### Signature transitions

| Transition | What happens |
|---|---|
| **Chip / tile / particle → stock card** (shared element) | the clicked element's rectangle **expands and morphs** into the card: position, size, radius and colour spring from the origin to the final panel while the content fades in behind. Closing reverses it back into the exact tile it came from |
| **Card → full chart** | the card's mini-candles **grow** into the full chart; the candles stay the same candles, just larger, so the eye never loses them |
| **Drill-down (column or sector)** | members fly from the parent into the new layout on springs; the parent's header shrinks into the breadcrumb |
| **Filter change** | removed items **fall away** (drift down, fade, shrink) and the survivors spring into their new positions |
| **Timeframe change** | position springs everywhere; values snap (the honesty rule) |

### Hover and cursor physics

- **Magnetic hover:** interactive targets pull toward the cursor by a few pixels as it approaches, then snap back. It makes a dense screen feel responsive.
- **Cursor spotlight** on dense canvases (Breadth Flow, heatmap): a soft radial light follows the cursor and the rest of the canvas dims slightly. It helps you find your place in 2,600 items.
- **Tilt on cards:** radar cards tilt a few degrees toward the cursor with a moving highlight, so they read as objects.
- **Press feedback:** buttons compress (scale 0.96) on press and spring back on release.
- **Ripple on click** for primary actions (Watch / Act / Skip), emanating from the click point.

### Depth and light

- **Layered depth:** the background, the canvas layer and cards float on three depth planes with soft shadows. Opening a card pushes the layer behind it back slightly (scale 0.98, dim).
- **Bloom on meaning only:** the shortlist halo in Breadth Flow, lit thrust lamps, and NEW badges on first paint. Nothing else glows.
- **Regime ambience:** a very low-opacity tint across the whole app by regime, crossfading when the replay crosses a regime change.

### Guardrails, so it stays a tool

- **`prefers-reduced-motion`:** every spring becomes an instant jump; every capability remains.
- **No looping motion anywhere** except the live-mode breathing dot. No flashing (WCAG 2.3.1).
- **Performance budget:** ≥ 55fps during any transition on the owner's laptop; hover response within one frame; nothing blocks input.
- **Physics serves reading:** every animation must answer "what just changed?" If it doesn't, it's cut.

---

## 5. Stock card, restated under the new system

Keep the card specified in `V1_MASTER_2026-09-22.md` §5.3 (Unidesk grammar, SatMaps chart annotations, one sign convention, pattern named, plan withheld when stale or too wide). Under S4 it gains:

- It **arrives by morphing** out of whatever was clicked (particle, tile, chip, radar row).
- Its mini-candles **draw in** left to right on arrival.
- The geometry strip's marker **springs** to the price position; the stop-room meter fills with a spring.
- **Tilt and highlight** on hover.
- Expanding to the full chart **grows** the same candles.

---

## 6. Build order

| Step | Deliverable | Why this order |
|---|---|---|
| 1 | **Spring + morph core** (`motion.js`: spring solver, shared-element transition, reduced-motion switch) | every signature uses it |
| 2 | **S1 Breadth Flow** (replaces scatter) | the biggest analytical gain, and the most "wow" |
| 3 | **S3 Heatmap** in Beginner mode | uses `d3-hierarchy`, already vendored; high clarity, low risk |
| 4 | **S2 Breadth Command** screen | promotes the most important hidden section |
| 5 | **Card morph + chart grow** (S4 transitions on the existing card) | ties it together |
| 6 | Cursor spotlight, magnetic hover, tilt, depth | the polish layer, last |

The trade-plan fixes in `V1_MASTER_2026-09-22.md` §2 remain P0 and run in parallel. A stunning card around a 13% stop is still a 13% stop.

**Offer:** Breadth Flow can be prototyped as a standalone offline HTML against tonight's payload, so the physics can be felt and tuned before it's wired into the builder.

---

## Risks

- **Performance** is the real risk: 2,600 particles with collision springs, plus a 2,600-tile treemap, on one page. Canvas rendering, one active canvas at a time, and the declared budgets are the mitigation. Profile on the owner's actual laptop, not a dev machine.
- **Bundle size:** `d3-force` adds ~20KB pinned and offline. WebGL (PixiJS, ~450KB) only if Canvas misses the budget.
- **Motion can mislead:** a particle mid-flight looks like a value. The honesty rule (positions interpolate, values snap) plus hover showing only real window returns is the guard. Add a harness check that no rendered number is an interpolated value.
- **`Assumption:`** the Finviz reference is its sector treemap (size + diverging colour + nested sectors/industries), described from general knowledge of that map rather than a fresh capture of the linked page.
- **`Assumption:`** market-cap coverage is incomplete (earlier project docs say so), which is why turnover is the default treemap size. Check coverage in tonight's payload before offering the market-cap toggle.
