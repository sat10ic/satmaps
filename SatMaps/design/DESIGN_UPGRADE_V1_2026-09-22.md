> **Status (2026-09-26): HISTORICAL.** Canonical plan: `SATMAPS_MASTER_SPEC_2026-09-26.md` (see its §9 index).

# SatMaps V1 — design upgrade direction

Author: Claude Opus 5 · Date: 2026-09-22 · Attribution-ID: `attr-satmaps-design-upgrade-20260922-012`
**Version 1 — partial evidence.** Written before the Unidesk screenshots and the full V1 slop catalogue were captured. To be redone as version 2 once both captures complete (see Risks).
Scope: V1 only (`market_map_*.html`, sources in `ui/`). Visual and interaction direction.
Builds on `FINETUNE_V1_2026-09-21.md`: §4 (motion, type, lights, graphs) and §6 (element-by-element table) still stand. This doc sets the **direction** and adds the Beginner redesign, the stock-card redesign and the live-feel layer.
Evidence: live V1 at 1600×1000 (09-21 build), Unidesk source (`CandidateCard.tsx`, `StockRiskGeometry.tsx`). The two Sonnet checks were stopped early to save credits, so no fresh Unidesk screenshots exist.

---

## 0. Direction in one paragraph

**A night-desk instrument, not a dashboard template.** Dark, precise, one accent colour, mono numerals everywhere a number lives. Every element earns its place by answering a trading question. Motion happens only when something *changed*. **One card grammar** serves both modes: Beginner reads words, Pro reads numbers, from the same row. Unidesk got the cards right; SatMaps got the charts right. The upgrade puts Unidesk's card structure around SatMaps' chart annotations.

## 1. Five design rules

1. **Every visible number carries its unit, window and `n`.** No bare "274 volume spikes".
2. **No sentence the data didn't write.** Copy comes from fixed templates over payload fields. Missing data renders `—` plus the reason.
3. **One grammar, two densities.** Beginner and Pro are the same component. Beginner swaps numbers for words; it never gets a separate layout.
4. **Motion follows change.** Enter, exit, reorder, value change. Nothing loops. Respects `prefers-reduced-motion`.
5. **Hierarchy through size, not boxes.** One hero per screen at 30px. Today the biggest text on a 4,440-node page is 18px, so nothing leads.

---

## 2. Beginner mode: why it reads as slop, and the replacement

### 2.1 What's wrong (from the live screen)

| Pattern | Example on screen | Why it fails |
|---|---|---|
| Generated narrative | "Indian equities closed in a danger session… Healthcare demonstrated the strongest relative strength…" | Reads like a news bot. Restates numbers already on screen, in more words |
| Emoji as icons | ⛈️ on DANGER, 🏛 🔥 ⚡ 🚀 🎯 on headers | Decoration, platform-inconsistent, announced verbatim by screen readers |
| Restating CTAs | "Tap for Stock Story & Trade Plan", "Explore Market Map (Step 2)", "(Tap to explore on Map)" | Instructions for what a card obviously does |
| Vague labels | "Unusual Activity & Bases", "Institutional Rotation" | No number, no definition, no window |
| Equal-weight tiles | Four identical stat tiles, then two identical lists, then eight identical setup cards | No hierarchy; the eye has nowhere to land |
| Duplicated facts | Leader sector named in the narrative, the tile, and the list | Same fact three times on one screen |
| Numbers without context | "274 volume spikes · 44 coiled" | Spikes by what measure, against what normal, over what window? |

### 2.2 The replacement: "Tonight" as an instrument, not an essay

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  CHOP · balanced                         window: today · Mon 21 Sep 2026       │  ← hero, 30px
│  ▁▂▃▅▆▅▃▂▂▃▄▃▂  breadth > 50DMA 30.9% (▼14.2pp / 5d)                           │  ← breadth ribbon behind
├──────────────────────────────────────────────────────────────────────────────┤
│  1  Tape      1,385 up · 1,510 down · median −0.04%                            │
│  2  Leaders   Healthcare +5.4pp · Commodities +1.4pp · Energy +1.1pp  (RS 63d) │  ← fixed 3-line brief,
│  3  Base rate EP in CHOP: 40.7% closed above pivot +3d  (n=413)                │    every clause a number
├──────────────────────────────────────────────────────────────────────────────┤
│  TONIGHT'S SHORTLIST  15 names · 3 new                    [ same rows as Pro ] │
│  01 CENTUM   ₹4,195   ▁▂▃▅▆█▇  −6.1% to pivot   stop room: tight   L● T◐ B○ E● │
│  02 JAYKAY   ₹  174   ▂▃▅▆▇█▇  +0.4% to pivot   stop room: OK      L● T● B● E● │
│  …                                                                              │
├──────────────────────────────────────────────────────────────────────────────┤
│  No qualifying setups is a valid night. Cash is a position.   (only when empty)│
└──────────────────────────────────────────────────────────────────────────────┘
```

- **Delete:** the narrative paragraph, all four stat tiles, the leading/lagging lists, the eight-card grid, every emoji, every "Tap for / Explore" line.
- **Keep:** the stepper (Tonight → Map → Stock → Watchlist), restyled as a real stepper rail.
- **The shortlist is the Pro row component** (§3) in word mode. A beginner learns the same screen a pro uses.

---

## 3. The stock card: Unidesk structure + SatMaps charts

### 3.1 What Unidesk does right (read from source)

| Pattern | Where |
|---|---|
| **One aligned row grammar**: rank · ticker+price · mini chart · RS · rVol · pivot distance · ADR · state | `CandidateCard.tsx` |
| **Zero-padded mono rank** (`01`, `02`), mono prices, tabular numerals | `font-mono-num` |
| **40 real mini-candles with the trigger line drawn on them** | `MiniCandles` |
| **Word meters**: `ScaleMeter` shows segments + a word — stop room "roomy / OK / tight / inside noise", cleanliness from ChopScore | `ScaleMeter` |
| **Same row, two voices**: Beginner "Top 3% · high volume"; Pro "RS 97 · RV 3.2x" | mode switch inside the row |
| **Quality shown with its coverage**: `Q 82 @75%` | `stockQuality.coverage` |
| **Plain consequence sentence**: "If the stop hits, you lose ₹X — that buys N shares" | `StockRiskGeometry.tsx` |
| **NSE stress loss**: "If locked −5%" worst-case one-day loss | same |
| **"Why this size"** in plain words, naming the binding constraint | same |
| **Named gaps**: "geometry unavailable (named gap, not invented)" | same |
| **One compact line per context** (sector, rotation, theme), numbers in the tooltip | density rule |

### 3.2 The new radar card

```
┌────────────────────────────────────────────────────────────────┐
│ 01  CENTUM  ₹4,195.00  ▼1.2%          L●  T◐  B○  E●   NEW     │ ← header: rank, symbol, price, lights
│     Industrial Products · theme #46 ▲3                         │ ← ONE context line
│ ┌────────────────────────────────────────────────────────────┐ │
│ │ ▌▐▌▐▐▌▌▐▐▌▐▌▌▐▐▐▌▐▌▌▐▐▌▐▌▐▐▌▌▐▐▌▐▌▐▐▌▐▌  ─ ─ pivot 4,450  │ │ ← 40 real candles
│ │                                          ─ ─ stop  3,723   │ │   pivot + stop lines drawn
│ └────────────────────────────────────────────────────────────┘ │
│  stop ├──────────────●────────────┤ pivot     4.2 ADR wide      │ ← geometry strip (G1)
│        3,723       4,195        4,450   −6.1% to trigger         │
│  stop room  ▰▰▱▱ tight     cleanliness ▰▰▰▱ clean   liquidity ▰▰▰▰ │ ← word meters
│  If stopped: −₹2,908 · 4 sh · if locked −5%: −₹839             │ ← consequence line
│  Why 4 sh: risk budget binds (2% of ₹1.5L)                      │
│  [ Watch ]  [ Act ]  [ Skip ]                     Q 71 @6/8     │ ← actions + quality with coverage
└────────────────────────────────────────────────────────────────┘
```

- The mini-candles come from SatMaps' own `CANDLE_STORE` (already shipped, gzip-packed). **No new data.**
- Pivot and stop lines use the drawer's annotation style, **the thing SatMaps does better than Unidesk.** Keep those colours and dash patterns.
- Beginner mode swaps `4.2 ADR wide` for `stop room: tight` and `Q 71 @6/8` for `quality: medium, 2 of 8 inputs missing`.
- **Fix `app.js:693` first:** the ADR figure is currently rupees ÷ percent (`184.5 ADR` where the truth is `4.15`). The geometry strip is worthless until that's right.

### 3.3 The drawer

Keep the chart pane and every annotation. Restructure the rest into three tiers:

1. **Plan** (large, mono): pivot · stop · target · size · consequence line · "why this size".
2. **Evidence** (medium): supporting and contrary side by side, never one without the other.
3. **Provenance** (small, muted): sources, dates, `n`, method links.

Today 46 values sit in one uniform grid, which is why the drawer feels like a spreadsheet.

---

## 4. The live / dynamic layer

Everything here is **relevant**: each piece shows a real state or a real change. None of it is decoration.

| # | Enhancement | What it shows | Motion |
|---|---|---|---|
| L1 | **NSE session clock** under the header: pre-open 9:00–9:08, market 9:15–15:30, post-close, bhavcopy expected ~18:00 | where "now" sits against the trading day, and when the next build is due | a progress line that advances in real time, IST |
| L2 | **Freshness heartbeat**: `built 19:57 · 2h 14m ago` | how old tonight's data is | relative time ticks each minute; goes amber past next session's open |
| L3 | **Diff-on-load**: `since last session: +3 new · 2 triggered · 1 ran away · Healthcare ▲2` | what changed overnight — the first thing a nightly user needs | slides in once; changed chips get a one-shot outline trace |
| L4 | **Gate funnel**: `2,593 universe → 1,078 setups → gates → 15 shortlist`, one bar per stage | *why* the shortlist is 15, and what each gate removed | counts roll up on load; click a stage to see its removals. This also fixes the suppression-count confusion |
| L5 | **Linked highlighting**: hover a sector pill → its chips light and the rest dim; hover a radar card → its chip pulses once on the map | where a name sits in its theme | 150ms opacity crossfade |
| L6 | **Rank odometers**: sector and theme ranks tick from yesterday's rank to today's | rotation as motion | digits roll, 400ms, once |
| L7 | **Approach meter** on each radar card, filling as price nears the pivot; within 1% it gets a steady soft glow | readiness at a glance | fill animates once on load; the glow is steady, never pulsing |
| L8 | **Regime ambience**: a barely visible background tint by regime (CHOP amber, BEAR deep red, BULL green) at ~4% opacity | the tape, felt peripherally | 600ms crossfade when the regime changes on replay |
| L9 | **Sparkline draw-in**: SVG strokes draw left to right on first appearance | trend direction | 400ms stroke-dashoffset |
| L10 | **Filter FLIP**: removed chips fade out, survivors glide to new positions | what a filter just removed | 200ms |
| L11 | **Command palette** (`Ctrl+K`): jump to symbol, sector, view or setting | speed for a nightly routine | scale-in 120ms |
| L12 | **Keyboard focus trail**: `j`/`k` walk radar cards with a sliding highlight | a no-mouse nightly pass | 150ms slide |
| L13 | **Toast with undo** on gate changes: "Wide-base gate removed 338 · undo" | consequences of a setting, reversibly | slide-up 180ms, auto-dismiss 5s |
| L14 | **Boot progress**: parse → decode candles → index → paint, each advancing on real completion | a 7 MB file isn't instant; show honest progress | determinate bar |
| L15 | **Price tick-flash** in live mode only (Fyers daemon present): a price that changes flashes its tint for 150ms | terminal-standard, and relevant when data is live | one flash per change, max once per second per element |

**On blinking:** L15 is the only acceptable version, a single flash tied to a real value change and throttled. Looping blinks are out: they breach WCAG 2.3.1's flash limits and act as an urgency cue, which feeds over-trading.

---

## 5. Visual system (tokens)

```css
:root{
  /* surfaces */
  --bg:#0a0e13; --surface-0:#0f141b; --surface-1:#141b24; --border:#1f2833; --border-subtle:#18202a;
  /* ink */
  --ink-1:#e6edf3; --ink-2:#b4c0cc; --ink-3:#8b98a6; --ink-muted:#6b7785;   /* all ≥4.5:1 on --surface-1 except muted, labels only */
  /* one accent, three states */
  --accent:#4cc2ff; --positive:#3fbf7f; --negative:#f0616d; --caution:#f2b84b;
  /* type */
  --fs-hero:30px; --fs-h1:20px; --fs-h2:15px; --fs-body:13px; --fs-micro:11px;
  --font-ui:"Inter",system-ui,sans-serif; --font-num:"JetBrains Mono",ui-monospace,monospace;
  /* shape + motion */
  --radius-card:10px; --radius-pill:999px;
  --dur-fast:120ms; --dur-base:200ms; --dur-slow:420ms; --ease:cubic-bezier(.2,.8,.2,1);
}
.num{ font-family:var(--font-num); font-variant-numeric:tabular-nums; }
```

- **Colour carries three states only** (positive / negative / caution) plus the accent for selection. Sectors get no colours on cards; that job belongs to the map.
- **Traffic lights (L T B E)** use fill shape as well as colour: ● pass, ◐ caution, ○ fail, ⊘ unknown.
- **Fonts must be vendored** (woff2 inlined) to keep the file offline; otherwise fall back to system stacks.
- **Replace emoji with inline SVG icons** inheriting `currentColor`, driven by a small `icons.manifest.json`.

---

## 6. Build order

1. **Correctness under the visuals** (from FINETUNE §2): ADR units `app.js:693/:811`, the 200DMA gate `build_theme_matrix.py:2070`, canvas DPR, suppression count, the WebSocket retry loop.
2. **Tokens + type scale + icons.** Everything else sits on these.
3. **The row/card component (§3)**, used in Pro radar **and** Beginner Tonight. This one component does most of the visible upgrade.
4. **Beginner Tonight rebuild (§2.2).** Mostly deletion.
5. **Live layer, cheapest first:** L2, L3, L4, L1, L5, L10, then the rest.
6. **Drawer three-tier restructure (§3.3).**

Steps 1–3 are one working session and change how the tool feels immediately.

---

## 7. Every screen element: visual tweak + information tweak

Two tweaks per element. **Visual** is how it looks. **Info** is what it should say: what to add, what to cut, what to replace. The last column is the knowledge the change buys. Selectors come from the live 09-21 DOM. `FINETUNE_V1_2026-09-21.md` §6 has more visual detail on several of these.

### 7.1 Global header

| Element | Visual tweak | Info tweak | Knowledge gained |
|---|---|---|---|
| Title bar (`h1`, counts) | shrink to 13px; counts in `.num` muted | replace "2942 traded · 2574 mapped · 349 ETFs" with **coverage**: `2,574 of 2,942 mapped (87%)` | how much of the market the map actually covers |
| Mode switch `#btn-mode-*` | segmented pill with sliding indicator | label as **Words / Numbers**, not Beginner / Pro | removes the stigma of "beginner"; says what actually changes |
| Live pill `#live-status-*` | status dot (hollow offline, breathing live, dashed stale) | add data age: `EOD · built 19:57` | whether you're looking at tonight's data |
| Window label `#window-label` | readout: session count large, dates small | add **what follows the window** as an icon row (returns, breadth) and what doesn't (regime, radar) | ends the "why didn't this change?" confusion |
| Banners `#surv-banner` etc. | one notice stack, max two visible | each banner states **impact**: "ASM flags unavailable → no per-stock surveillance check tonight" | the consequence, not just the fact |
| Session clock (new, L1) | thin progress line under the header | market phase + next bhavcopy ETA, in IST | where "now" is in the trading day |

### 7.2 Tape band

| Element | Visual tweak | Info tweak | Knowledge gained |
|---|---|---|---|
| Regime tile `#regimestrip` | hero 30px word, breadth ribbon watermark | add **days in regime** and **last flip date**; cut "chop balanced" wording in favour of the measured substate | how long this tape has lasted |
| Direction/participation rows `.tape-row` | 2-col grid, `.num` values, delta arrows | every value gets its **5-session change** and window | direction of travel, not just level |
| Breadth sparkline `#tape-breadth50` | 60-session ribbon with regime bands shaded behind | mark the 50% line and today's percentile in its own range | "is 30% low *for this cycle*?" |
| Volume ratio `#tape-volratio` | meter against the normal band | state the baseline: `0.95× vs 20-session mean` | whether today was participation or apathy |
| Base-rate line `#tape-baserate-text` | big number + `n` + baseline on a second line | show **the comparison** visually: a two-bar mini chart (this state vs all states) | the edge (or lack of it) in this regime, at a glance |
| Breadth tiles `.btile` ×15 | add 32×12px sparkline per tile | group into **Direction / Participation / Thrust** (3 groups of 5); drop any tile without a reference line | turns 15 numbers into 3 stories |

### 7.3 Themes

| Element | Visual tweak | Info tweak | Knowledge gained |
|---|---|---|---|
| Sector pills `.sec-pill` | rank medallion, sliding selection underline | add **rank change over 5 sessions** and breadth (`b 53%`) on each pill | leadership *and* whether it's broad |
| Industry ticker `#ind-ticker` | **delete the marquee** | replace with a static top-8 strip + expander | the same info, clickable, no motion noise |
| Slope-graph (new, G5) | one line per industry, top 10 labelled | rank 5 sessions ago → now | rotation — the real "where is money moving" |
| Card header (sub-industry) | name at `--fs-h2`, stats right-aligned `.num` | add **concentration** (`led by 2 of 18`) and **setup count** | whether a theme is broad, and how much is tradeable in it |

### 7.4 Map view (chips)

| Element | Visual tweak | Info tweak | Knowledge gained |
|---|---|---|---|
| Chip `.chip` | `.num` %, left status rail, luminance ink | one badge max; `▲/▼` glyph with the % | readable at a glance in any colour vision |
| Chip sparkline (new) | 28×10px micro-chart at M/L density | last 10 sessions | persistence vs one-day noise |
| `·thin` tag | hatched background, AA contrast | add ADTV on hover: `ADTV ₹0.4Cr` | how thin, not just "thin" |
| Legend row | compact, one line, collapsible | show only encodings active in the current colour mode | legend matches what you're looking at |

### 7.5 Other views

| View | Visual tweak | Info tweak | Knowledge gained |
|---|---|---|---|
| **Matrix** | sticky header, zebra rows at 3% opacity, right-aligned `.num` columns | columns 1D/5D/20D/63D side by side, **shape token** (accelerating / fading) per row | acceleration and deterioration in one scan |
| **Scatter** | default to **industry grain** (≈94 points, not 2,500); size by √ADTV; label outliers only | quadrant labels with counts; zero lines drawn | where leaders cluster, instead of an unreadable blob |
| **RRG** | fade older tail segments; small multiples toggle | quadrant table beside the plot, with direction of travel | which sectors are rotating *in*, not just where they sit |
| **Radar** | columns as lanes with counts; `Group by stage` as tabs | the **gate funnel** (L4) above the lanes | why these 15, and what was removed |

### 7.6 Radar card and drawer

Covered in §3.2 and §3.3. The info tweaks in short:

- **Add:** mini-candles with pivot/stop lines, stop width in ADR (after the unit fix), the consequence sentence, locked −5% stress loss, "why this size", quality with coverage.
- **Cut:** duplicate badges, repeated disclaimers, anything restated from the header.
- **Replace:** the 46-value uniform grid in the drawer with the plan / evidence / provenance tiers.

### 7.7 Beginner screens

| Screen | Visual tweak | Info tweak | Knowledge gained |
|---|---|---|---|
| **Tonight** (`#screen-s1`) | hero regime + 3-line brief + shortlist rows (§2.2) | delete narrative, tiles, lists and emoji; every clause a number | the night in under 30 seconds |
| **Map** (step 2) | same map as Pro, lighter chrome | default to top 5 sectors expanded, rest collapsed | where to look first, without scrolling 20 screens |
| **Stock Story** (`#screen-s3`) | the §3.2 card at full width + drawer chart | lead with the consequence line and the plan; history and analogs below | "what do I risk, and what's the plan" before anything else |
| **Watchlist** (`#screen-s4`) | compact rows, same grammar | add distance to trigger and days on list; flag names that **ran away** or **went stale** | which watched names still matter |

### 7.8 Settings, filters, suppression

| Element | Visual tweak | Info tweak | Knowledge gained |
|---|---|---|---|
| Settings modal `.sm-*` | three groups: Policy / Gates / Services | each gate shows **what it removes tonight** (`ADTV ≥ ₹2Cr → removes 466`) | the cost of every setting, before you change it |
| Filter bar `#filterbar` | active filters as removable chips; `/` hint on search | inline result count per filter | how narrow your view is |
| Suppression line | a proportional breakdown bar, click-through | corrected total (805, not 467), one segment per reason | exactly what the tool hid from you, and why |

`Unverified:` the Beginner Stock Story and Watchlist rows (§7.7) are based on the screen IDs and the 09-19 design, not a fresh capture of those two screens in the 09-21 build. Confirm against the version 2 captures.

---

## Risks

- **`Unverified:`** the Unidesk visual details (exact widths, colours, hover behaviour) come from reading source, not rendered screenshots; the capture was stopped early. The structural patterns in §3.1 are read directly from the components and are reliable.
- **`Assumption:`** the colour tokens in §5 are a proposed palette, not measured from Unidesk. Check every text/background pair for 4.5:1 after applying them.
- **The card is taller than today's.** Adding 40 candles, the strip and meters grows each radar card by roughly 60–80px. With ~15 names that's acceptable; if the shortlist grows, add a compact row variant (Unidesk's single-line row) as the default and expand on focus.
- **L1 and L2 need the local clock and timezone right.** Render everything in IST explicitly, never the browser's local zone.
- **L15 only makes sense with the Fyers daemon running**, which today is the exception. Build it last.
