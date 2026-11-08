# SatMaps Visual Upgrade Plan (2026-09-27)

**Owner order (2026-09-27):** "have sonnet do a upheaval of each and every visual aspect of the tool... it is a complete mess... just a visual AI slop... i have been requesting smart and visually attractive ui elements since the start" + Tier 1/2/3 list (pasted, recorded verbatim in §9).
**This overrules** `CORRECTION_PATH_DESK_V2_2026-09-27.md` Part E (the rejected visual items). Part E is amended: the visual items are no longer rejected. They are built here under the rules in §1.
**Executor:** Sonnet (one wave per agent, max 2 files per agent where possible). **Reviewer:** Claude (code diff + cold-load screenshots vs this plan). **Closer:** the owner (quoted words). No wave self-closes.

---

## 0. Diagnosis — why it looks like "AI slop" (measured on `market_map_preview_orch.html`, 2026-09-27 05:27, session 2026-09-25)

| # | Symptom | Evidence |
|---|---|---|
| S1 | **Two competing token systems.** `--surface-0/--ink-1/--accent` and a second set `--panel/--text/--accent-blue/--accent-green…` plus a third `--calm-*`. Different greys, blues, greens on the same screen. | `ui/css/app.css` L12–41, L1507 |
| S2 | **Fonts never load.** `--font-ui: "Inter"`, `--font-num: "JetBrains Mono"` are declared but not embedded; the offline file falls back to Segoe UI / Consolas. | app.css L17–18; no `@font-face` in the build |
| S3 | **No hierarchy.** TODAY is 11–13px grey text in thin boxes; regime word, day colour, plans and positions all have the same visual weight. | cold-load screenshot 05:27 |
| S4 | **60% of the 1600px screen empty.** `#today { max-width:1180px }` with content in the left third; right side black. | app.css L3364 |
| S5 | **Flat, boxy surfaces.** One border colour, no elevation, no depth, no focus state. | screenshot |
| S6 | **Charts are afterthoughts.** 40×16 sparkline with no trigger/stop context; ribbon squares 8px; health is a sentence. | today.js |
| S7 | **Per-view styling drift.** Each view (heatmap, flow, RRG, breadth, cards) was styled by a different wave; no shared chart grammar (axis, gridline, label, highlight, tooltip). | 14 JS modules, 29.6k lines |
| S8 | Footer disclaimer flush to x=0; raw-text popovers; legend swatches grey instead of regime colours; thrust lamps never light. | screenshot; ledger §3 |

Fixing S1–S2 and S7 first is what turns "slop" into "designed". The wow elements (Tiers 1–3) sit on top of that foundation.

---

## 1. Rules (binding on every wave)

1. **Look ≠ load.** Attractive and advanced, but the TODAY element manifest (T0–T4, P0–P8, M0–M6, R1) does not grow. A new graphic must **replace** text or a weaker graphic, never sit beside it. Explore screens may be dense; TODAY stays one screen, no scroll at 1600×1000.
2. **Honesty rule.** Positions/shapes may animate; **numbers snap** (no count-ups, no interpolated values). No invented data: every graphic reads a real payload field; missing data renders an explicit empty state, never a fake.
3. **Reduced motion.** Every animation has a `prefers-reduced-motion` snap path. Audit checks it.
4. **Offline single file.** No CDN at runtime. Anything vendored is inlined and weighed.
   - Correction to the pasted "~8 MB budget": the current artifact is **28.4 MB** (the payload is most of it). The budget rule is **delta-based**: the visual code for each wave adds ≤ 150 KB, fonts ≤ 250 KB total, and a WebGL pilot adds ≤ 40 KB.
5. **Performance.** 60 fps on hover and animation at 2,900 tiles/particles (measured with `performance.now()` frame timing in the probe); no animation runs offscreen (IntersectionObserver + `visibilitychange` pause).
6. **One chart grammar** (§2.3) used by every view. No per-view colours outside the tokens.
7. **Verification per wave:** cold load (fresh tab, 8 s, no manual calls) → `tools/desk_audit.cjs` exit 0 → the wave's own probe → before/after screenshots at 1600×1000 and 390×844 into `views/audit/visual_<wave>/` → Claude review against this file → "READY FOR OWNER" → owner closes.

---

## 2. V0 — Design system foundation (do first; everything else depends on it)

### 2.1 Tokens (one system; delete the others)
Rewrite the `:root` block in `ui/css/app.css` as the ONLY palette. Map every use of `--panel/--text/--text-muted/--accent-*/--calm-*` to the new names, then delete the old definitions (grep count of old names = 0).
- **Surfaces (4 elevations):** `--bg #07090d` · `--surface-1 #0d1117` · `--surface-2 #131a23` · `--surface-3 #1a2330` (popover/modal). Each raised surface gets a 1px top highlight `inset 0 1px 0 rgba(255,255,255,.04)` and shadow `--shadow-1/2/3`.
- **Ink:** `--ink-1 #e8edf3` (numbers, titles) · `--ink-2 #aeb9c6` (body) · `--ink-3 #7c8896` (captions; ≥ 4.5:1 on surface-1 — verify).
- **Semantic:** `--up #22c55e` · `--down #f04e5e` · `--warn #f5b83d` · `--info #4cc2ff` · `--neutral #64748b`. Regime: `--bull`, `--chop`, `--bear` (= up / warn / down) + `--regime` set on `<body data-regime>`.
- **Data ramps:** one diverging ramp (down → neutral → up, 9 stops) for returns and one sequential ramp (for RS/percentiles, 7 stops). Heatmap, flow, RRG, breadth and cards all read these ramps (currently each has its own).
- **Type scale:** 11 / 12 / 13 / 15 / 18 / 24 / 34. **Numbers are always tabular mono.** Weight 600 for labels, 700–800 for hero numbers only.
- **Spacing:** 4-pt grid (4, 8, 12, 16, 24, 32). **Radii:** 6 (chips), 10 (cards), 14 (panels).
- **Motion tokens:** keep `motion.js` springs; add `--dur-snap 0ms` for the reduced-motion path.

### 2.2 Fonts (fix S2)
Embed fonts already on disk (no download; SIL OFL 1.1): **Public Sans** 400/600/800 (UI) + **IBM Plex Mono** 400/700 (numbers), Latin woff2 from `manas_os/desk/node_modules/@fontsource/{public-sans,ibm-plex-mono}/files/*-latin-{wt}-normal.woff2` (≈ 74 KB total). Copy them to `SatMaps/ui/fonts/` with their LICENSE files; the build inlines them as base64 `@font-face` (the same way it inlines the vendor JS). `--font-ui: "Public Sans", system-ui…`; `--font-num: "IBM Plex Mono", ui-monospace…`. The ₹ glyph falls back to the system font if it's absent from the Latin subset (check it; if it looks bad, add the latin-ext file).
Display (the regime word, screen titles) = Public Sans 800. No third family.
Verify: `document.fonts.check('13px "Public Sans"')` is true on cold load, offline.

### 2.3 Chart grammar (shared helper, new `ui/js/viz.js`, ≤ 600 lines)
One module every view calls:
- `vz.axis`, `vz.grid` (1px `--surface-3`, labels `--ink-3` 11px mono);
- `vz.tooltip` (single glass tooltip component: surface-3 at 92% opacity + `backdrop-filter: blur(8px)`, mono values, colour dot);
- `vz.highlight(sym)` (cross-highlight bus, §6.2);
- `vz.spark(ctx, series, opts)` (line/area/bar with optional trigger/stop dashes);
- `vz.horizon(ctx, series, bands=3)`;
- `vz.glow(ctx, color, blur)`;
- `vz.ramp(name, t)`.
All canvases are DPR-aware (`devicePixelRatio`, crisp at 1× and 2×).

### 2.4 Components (CSS + small JS, used everywhere)
`.chip` (6px radius, tinted bg at 14% + text in full colour) · `.stat` (label 11px caps ink-3 over mono value 18–34px) · `.bar-inline` (value bar behind a number, fill ∝ value/span) · `.panel` (surface-2, radius 14, header row) · `.seg` (segmented control) · `.banner` (one banner-stack component, severity colour) · `.kbd`.

**V0 pass checks:**
- grep: old token names = 0;
- `document.fonts.check` is true;
- every view still renders (audit exit 0);
- contrast check (ink-3 on surface-1 ≥ 4.5:1) printed by the probe;
- before/after screenshots of all screens (the only change should be cohesion).

Also in V0 (carried from the correction path):
- **D1 privacy:** strip the FYERS App ID, name and client ID from `shell.html`;
- **C6:** delete the legacy DOM rather than hiding it;
- footer padding.

---

## 3. V1 — TODAY redesign (SUPERSEDED by §10, owner direction #2; kept only as the right-rail content spec)

Use the full 1600px width. Three columns at ≥ 1280px, stacked below 900px.

```
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│ T0  BEAR  (34px, --bear, soft regime glow)   session 25 Sep · health 2/6 · [Explore ▾] [⌘K]  │
├───────────────────────────┬──────────────────────────────────────────────┬────────────────────┤
│ T1 HEALTH (6 blocks)      │ P0 PLANS TONIGHT   1 plan · 2 withheld        │ M0 POSITIONS       │
│ ┌──┬──┬──┬──┬──┬──┐       │ ┌──────────────────────────────────────────┐ │  none — "Log a plan │
│ │10│20│50│200│NH│4.5R│   │ │ COFORGE  Pullback  RS top 16%   [+0.4%]  │ │  to start"          │
│ └──┴──┴──┴──┴──┴──┘       │ │ ▁▂▃▅▃▂▃▄ 120×40 chart, trigger ─ stop ─  │ │                    │
│ GREEN DAY (carried)       │ │ Buy the retest ₹1803.40 · stop ₹1758.10 · │ │ R1 SCORECARD        │
│ T3 20-day ribbon (16px    │ │ 20 sh · risk ₹906                    [▸]  │ │  yesterday −1.62%   │
│    cells, hover = date)   │ └──────────────────────────────────────────┘ │  vs mkt −1.28%      │
│ T2 "Hold course: normal   │ ┌ DIVGIITTS (withheld, dimmed 55%, reason) ┐ │  [tiny bar pair]    │
│    size, no chasing."     │ └──────────────────────────────────────────┘ │  no measured edge   │
│ T4 why ▸ (popover)        │                                               │                    │
└───────────────────────────┴──────────────────────────────────────────────┴────────────────────┘
 footer: disclaimer (padded, 11px ink-3) · build session chip
```

- **T0:** regime word 34px weight 800 in the regime colour, with a 6% radial regime glow behind the header (the "ambient wash", header only). Session and health shown as `.stat` chips.
- **T1:** 6 health blocks, 56×44 each. Column label on top (10 / 20 / 50 / 200 / NH·NL / 4.5R), value in mono, fill = column state (up / neutral / down at 18% tint, border in full colour). The sentence moves below as the caption. Data from `DATA.mbiDays` (last day) — no new fields.
- **T3:** ribbon cells 16×16, radius 3, gap 3. Hover shows the date and the day score via `vz.tooltip`. The warning day gets a 2px `--warn` underline.
- **P rows → plan cards:**
  - 120×40 mini chart (last 40 closes as an area with a gradient fill, dashed trigger in `--info` and stop in `--down`, last-price dot);
  - family chip (family colour);
  - RS chip;
  - **distance-to-trigger chip** (`(trigger − close) ÷ close`, 1 decimal);
  - the plan sentence at 13px ink-1 with mono prices;
  - withheld cards dimmed to 55% with the reason in `--warn`.
  - Hover: 2px lift + shadow-2. Click opens the drawer (unchanged).
- **M / R1:** position cards (signed P/L bar, closed-only); scorecard shows two thin bars (plans vs market) and the "no measured edge" chip.
- **Entrance:** cards stagger in (`waveDelay`, 40ms steps, transform/opacity only); reduced motion snaps them.

**V1 pass:**
- manifest ids unchanged (the `desk_v2_gate.py` 140/140 check and the TODAY audit check still pass);
- no scroll at 1600×1000;
- block colours equal the MBI column states for the last day (probe compares DOM to `DATA.mbiDays`);
- the distance chip equals the drawer levels;
- screenshots at 1600 and 390 widths.

---

## 4. V2 — Drawer + chart workspace

- **Drawer:**
  - header: symbol 22px/800, price hero mono, day-change chip, 60px day spark;
  - chart: volume bars at 20% height, ±1σ AVWAP band (translucent), scenario readout as a glass chip ON the chart;
  - WHY bullets get an icon rail;
  - PLAN becomes a 2×2 bento (Entry / Stop / Size / Exit), each value click-to-copy;
  - Details: 20 rows under 4 subheads (Quality / Liquidity / Theme / Structure);
  - actions as a segmented control;
  - backdrop blur on open.
- **Workspace:**
  - day-range slider under the price;
  - layer pills grouped into 3 segmented controls (Overlays / Plan / Data);
  - HUD as a glass strip on the chart;
  - session-volume clock (today's volume vs 20D average, radial) in a corner;
  - R-ladder as a stepped glowing line;
  - plan pane styled as an order ticket.
- **Scenario cursor (Tier 3, built here):** drag the entry/stop lines on the drawer and workspace charts → live ₹ risk and shares readout. Values come from `computeLevels` on the dragged values; the numbers snap.

Pass:
- the 20 detail facts are all present (label diff before vs after);
- drag readout = `computeLevels(row, {entry, stop})` for 3 test drags (probe);
- no annotation collisions (`test_chart_annot` green).

---

## 5. V3 — Tier 1 canvas upgrades (one Sonnet agent per view, in this order)

| View | Build | Pass check |
|---|---|---|
| **Heatmap** | hover fisheye (hovered tile 1.12, neighbours pushed 4px, the same helper as flow); sector zoom animates rects with the heavy spring; glow outline on the top-5 RS tiles; the colour-wave on window change sweeps by direction; 1px top-light on tiles; zoomed-out sectors dimmed to 0.18; breadcrumb as a pill trail | 60 fps hover at 2,900 tiles; top-5 glow = top-5 by `rs63Pctile`; zoom/Esc still work |
| **Flow beeswarm** | Voronoi hover (d3-delaunay is NOT vendored — implement a grid-bucket nearest-neighbour, O(1) per move); brush band → radar filters live (the brush-link); comet trails coloured by direction; additive-blend halo on setup names; the default lens dims non-setups to 15%; tiny median sparkline per column footer | nearest pick correct for 20 random probe points; brush count = radar filtered count |
| **RRG** | quadrant glow fields (Leading up 8%, Lagging down 8%, others 3%) with labels IN the field; heading arrows; the selected sector gets an additive comet tail (others at 0.35); click a tail dot → that session's values snap into the table (positions glide, values snap); spark-trail cell in the table | the clicked dot's values = the payload for that session |
| **Breadth** | participation lines → horizon charts (3 mirrored bands, 40px, `vz.horizon`); a regime calendar strip (60 blocks, click = scrub); a returns histogram with setup-overlay markers; heartbeat area + glow dot + ±2σ envelope; net gauge 240° sweep with labelled ticks; McClellan zero-line glow + crossover dots; **fix** grey legend swatches and thrust lamps that never light (see the ledger) | horizon band values match the series; the calendar click scrubs the same date as the existing scrub; lamps light when the thrust condition is true for a known date |
| **Cards (radar / Focus)** | meters row → 3 spark horizon bars (RS, rVol, breadth, 40×12). The paths are **precomputed at build** (~200 bytes/card, new payload field `sparkPaths`); family-colour gradient border; header rank medal top-3; card chart volume bars + base-box hatch; tilt reduced to 2° | payload delta ≤ 600 KB for all cards; the spark endpoints equal the card's values |
| **Map / Matrix / Track** | sticky glass sector bar + value-bar chips; matrix heat underlines + sized ▲▼; track record hero stats + calendar rail + r-cell heat. **Equity curve only when the edge table has an admitted cell** (otherwise the empty state says why) | no fake curve; the heat colours come from the ramp |

---

## 6. V4 — Tier 3 interaction layer

1. **Ctrl+K command palette** (new `ui/js/palette.js`):
   - fuzzy search over symbols / themes / setups / regime pages / Explore screens, plus recent items;
   - keyboard only (↑↓ Enter Esc); `?` opens help.
   - Pass: typing "cofo" + Enter opens the COFORGE drawer.
2. **Cross-highlight bus** (`vz.highlight`): hovering a symbol or theme in any view lights it in every visible view (heatmap outline, flow halo, RRG tail, matrix row, TODAY card). Pass: probe hovers one symbol and checks the highlight state in ≥ 3 views.
3. **Compare mode:** pin 2–4 names → overlaid normalised candles/lines + RS + breadth on one workspace chart (reuses the TV engine). Pass: the overlay series equal each name's candles normalised to 100.
4. **Global session scrubber:** one transport bar drives map + breadth + radar together (replaces the per-view scrubs; delete them). Pass: scrubbing to date D shows D in all three.
5. **PNG export** of the stock story (`canvas.toDataURL`, G32). Pass: the file downloads (the owner triggers the download).
6. Scenario cursor → V2.

---

## 7. V5 — Tier 2 WebGL pilot (behind the `--gpu` build flag; off by default until the owner approves)

- **Choose ONE first:** "Sector Landscape":
  - bars: height = RS excess, colour = breadth ramp, emissive glow = rVol;
  - orbit on drag; hover raycasts (offscreen ID framebuffer) to the stock card.
  - Raw WebGL2, ~200-line shader, no three.js, ≤ 40 KB inlined.
- **Then, only if the first passes:**
  - the shader heatmap (the same build-time layout drawn as WebGL quads, ID-pass picking, bloom);
  - the GPU particle ribbon (5–10k additive particles for theme flow in the Explore header — **not on TODAY**, rule 1; velocity ∝ turnover; paused offscreen).
- **Fallback:** no WebGL2 or reduced motion → the canvas-2D version renders.
- **Pass:** 60 fps at 2,900 items on the owner's machine; picking correct for 20 probe points; the flag off gives a byte-identical build to one without the pilot.

---

## 8. Order, agents, gates

| Wave | Sonnet agents (parallel where the files don't overlap) | Gate |
|---|---|---|
| V0 | A: tokens + components (`app.css`) · B: fonts inlined (`build_theme_matrix.py`) + `viz.js` skeleton · C: D1 privacy + C6 legacy-DOM delete (`shell.html`, `app.js`) | Claude review; owner looks at before/after |
| V1 | A: TODAY layout + T0/T1/T3 (`today.js`, css) · B: plan cards + mini chart (`today.js` P section — sequential after A, same file) | owner closes |
| V2 | A: drawer (`app.js` drawer section, `chart_tv.js`) · B: workspace | owner closes |
| V3 | one agent per view: heatmap.js / breadth_flow.js / RRG (app.js section) / breadth_command.js / card.js | owner closes each |
| V4 | A: palette.js · B: highlight bus in viz.js + view hooks · C: compare + scrubber | owner closes |
| V5 | one agent, behind the flag | owner decides default-on |

**Prompt contract for every Sonnet agent:**
- the files in scope (≤ 2), the section of this plan, the pass checks;
- "do not add TODAY elements";
- "numbers snap";
- "reduced-motion path";
- "no silent `catch {}`";
- "cold-load before reporting";
- report the file:line of changes, the probe output, and the screenshot paths.

Claude reviews the diff and looks at every screenshot against this plan before the owner sees anything.

**Correction-path items still open alongside:**
- C5 owner screenshots for fix pass 2;
- C7 builder isNew;
- C8 housekeeping;
- D3 Lab wave L1 (Engine lane, independent of visuals).

---

## 9. Owner's pasted list (verbatim record, 2026-09-27)
Tier 1 — Canvas-2D wow: heatmap fisheye + spring sector-zoom + glow on top-5 RS tiles; flow Voronoi hover + brush-link to radar; RRG glow fields, heading arrows, additive comet, click-tail-dot snaps values; breadth horizon charts, regime calendar strip (click = scrub), returns histogram with setup markers; cards: meters → 3 spark horizon bars (40×12, precomputed, ~200 B).
Tier 2 — WebGL pilot: Flow or Sector Landscape (raw WebGL2, ~15 KB); GPU particle ribbon (5–10k, IntersectionObserver pause); shader heatmap (ID-pass picking, bloom).
Tier 3 — interaction: Ctrl+K palette; cross-highlight; compare mode (2–4 names); scenario cursor; global session scrubber; PNG export.
Roadmap: P0 polish → P1 canvas → P2 WebGL behind `--gpu` → P3 palette/cross-highlight/compare. Risks as stated by the owner: vendor weight, animated values violate honesty, reduced-motion required.


---

## 10. Owner direction #2 (2026-09-27, after the V0 review) — SUPERSEDES §3 (V1)

Owner, verbatim: "the header panel can be made better? it should be called Satmaps instead of NSE market Map... the today, 3D, 5D, etc buttons only made sense for the cards...which was supposed to be the hero of the tool...and you've made it completely disappear... the tool looks good in terms of minimality, but completely very plain in design...when i asked for a visually brilliant tool, with advanced level animations and interaction cues".

Facts behind it:
- The owner already ordered "the CARDS are the hero" on 2026-09-26 (comment at `ui/js/app.js` ~L412).
- Desk V2 (the TODAY text screen) then hid the theme-card view (`STATE.view === "classic"/"cards"`, rendered at app.js ~L5700). Explore has no entry for it; "Market map" opens the treemap.
- The window chips (today/3D…6M) drive `STATE.period`, which only the cards/chips use, so on TODAY they are orphaned.

**New V1 = header + cards hero. The minimal information level stays; the visual level goes up sharply.**

### 10.1 V1-A Header ("SatMaps" bar) — replaces the 3-row header + pulse strip
One 56px glass bar (surface-2 at 80% + blur(12px), sticky, 1px bottom hairline tinted by `--regime`) + one 36px stat row.
- **Left:** a SatMaps mark (inline SVG: a small 3×3 treemap glyph whose tiles take the regime colours) + wordmark "SatMaps" (Public Sans 800, 18px, letter-spacing −0.01em) + a session chip `25 Sep 2026 · EOD`.
- **Centre:** the primary nav as ONE segmented control. Tabs: Today · Map · Breadth · Setups · Record · More ▾. "More" holds flow, RRG, matrix, themes and health, from `SATMAPS_EXPLORE.SCREENS`. A **sliding active pill** animates between tabs (transform-only, spring). Tab hover shows a 2px underline preview. The legacy `.viewmodes` strip and its duplicate tab buttons are deleted; the Explore ▾ menu on TODAY is replaced by this nav.
- **Right:**
  - the Words/Numbers toggle (the same sliding-pill control);
  - a `Ctrl K` search button (opens a stub that focuses a symbol search box; the full palette is V4);
  - a settings gear icon button;
  - a status dot (OFFLINE (EOD) as a dot + tooltip, not a pill).
- **Stat row (replaces the pulse strip):** 5 stat chips:
  - regime (word coloured, with a breathing glow dot);
  - XP value + band;
  - net breadth with a ▲/▼ glyph;
  - >50DMA % with a 60×16 spark drawn in (stroke-dashoffset, 600ms);
  - risk % / cap.
  - Numbers snap.
  - The surveillance-feed lag becomes one amber chip "surv feed 2 sessions behind" with the detail in a tooltip.
- **Window chips move OUT of the header** into the Cards hero toolbar (§10.2); they appear only where they act.

### 10.2 V1-B Cards hero
- **Nav default:** "Today" opens the **Cards hero** layout. Theme cards fill the main area (grid, 3–4 columns at 1600px). A right rail (380px, sticky) carries the TODAY essentials: the regime + 6 health blocks + the T2 sentence at the top, then "Plans tonight" as compact plan cards (mini chart with trigger/stop), then positions and the scorecard.
- **The TODAY manifest ids are kept** (they move into the rail), so `desk_v2_gate.py` and the TODAY audit check keep passing; if the gate asserts old layout positions, update the gate and say so.
- **Cards toolbar** (top of the hero):
  - the window segmented control 1D · 3D · 5D · 7D · 14D · 1M · 3M · 6M (sliding pill; drives `STATE.period`);
  - sort (return / breadth / RS / turnover);
  - a filter search box.
  - The caption "returns & breadth follow this window" becomes a tooltip.
- **Card design:**
  - glass surface-2 with a 1px gradient border (theme state colour at 35% top → transparent), radius 14;
  - header: rank medal (#1–#3 gold/silver/bronze ring, others muted), theme name 15px/700, mood chip (strong/mixed/fading);
  - hero numeral: the median return (24px mono, up/down colour) with an inline bar;
  - breadth as a thin segmented bar (advancers/decliners);
  - turnover / RS / reactor as small stat chips;
  - stock chips as value-bar tiles (fill ∝ |return|/span, ticker 11px/700), setup names get a dot and a glow ring;
  - a 7-session heat strip at the bottom.
  - LEADING themes get a one-time glow pulse on mount (then a steady glow border).
- **Motion and interaction cues (the "advanced" layer; all transform/opacity; reduced-motion snaps everything):**
  1. Entrance: cards stagger in by rank (30ms steps, rise 8px + fade).
  2. **Window change = FLIP re-rank:** cards glide to their new grid slots (spring, ~450ms) while their numbers snap to the new window at frame 1.
  3. Hover card: 3px lift + shadow-3 + border brightens; its member stocks light up in the plan rail (highlight bus `vz.highlight`).
  4. Hover chip: the glass tooltip (`vz.tooltip`) shows a 20-day spark, the window return, RS and the setup name; the chip scales 1.06.
  5. Click chip → the drawer opens with a **View Transition** morph from the chip to the drawer header (fallback: the existing slide).
  6. The sliding pills on the nav/window/toggle; the plan-card sparklines draw in; the health blocks fill left→right (40ms stagger) on load.
  7. The regime glow dot "breathes" (opacity .6↔1, 4s); nothing else loops.
  8. Skeleton shimmer on the mini charts until the candles decode.
  9. Focus-visible rings everywhere; `J/K` move the card focus, `Enter` opens it.
- **Pass checks:**
  - "Today" shows the theme cards on cold load;
  - the window control changes `STATE.period` and re-ranks the cards (the probe compares the card order to the sorted medians for 2 windows);
  - no FLIP changes a number mid-flight;
  - reduced-motion emulation gives zero running animations after 1 s (`document.getAnimations().length === 0`);
  - no long frames > 50ms during FLIP;
  - the TODAY check + `desk_v2_gate` pass;
  - screenshots at 1600×1000 and 390×844.

### 10.3 Order
- V1-A (header) and V1-B (hero) run in parallel. A owns the `shell.html` header markup + `app.css` + the header wiring in `app.js`/`explore.js`; B owns `today.js`, the card render in `app.js` (~L5690–5810) and a NEW `ui/css/hero.css` (the orchestrator adds it to the build inline).
- Then one build, the audit, screenshots and my review → owner.

---

## 11. Owner direction #3 (2026-09-27) — visual overhaul boundaries

Owner correction: the goal is a **complete change in visual aesthetics and screen composition**, not a polish pass on the present dark dashboard. This section overrides conflicting visual implementation suggestions in §§5, 7, 8, and 10; it does not waive the data-honesty, offline, accessibility, performance, or owner gates in §1.

1. **Retain Cards and Flow.** Keep their existing data, content, renderer behaviour, filters, sorting, click/drill paths, and role in the tool. These two surfaces may receive visual styling, layout, responsive, and motion refinements only; they are not replaced. In §10, moving the existing Cards surface into the Today hero is allowed, but rewriting the card product or dropping its current information is not. The §5 Flow brush-link and Cards payload/metric replacements are deferred unless the owner separately authorizes functional changes.
2. **Other views may be re-composed.** Map, Breadth, Setups, Record, drawer and supporting screens may get new layouts and visual hierarchies where that makes the data easier to read. Preserve useful current work: Breadth, in particular, is a candidate for selective retention rather than automatic replacement. Screen-by-screen before/after review decides what stays.
3. **Dark is not the required default.** A light-based terminal/market-atlas aesthetic is an acceptable direction; dark may be an alternate theme. Choose the default only after side-by-side desktop/mobile captures with real payload data and contrast checks. New styling uses semantic tokens so this choice does not require a second competing palette.
4. **Resources are references, not dependencies.** Review the owner's linked [design-resource catalog](https://github.com/bradtraversy/design-resources-for-developers) and [UI/UX skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) for visual patterns, chart grammar, iconography, and accessibility. No template/library/CDN enters the offline single-file build merely because it appears in a resource list. Any WebGL surface remains a measured, opt-in pilot with a faithful 2D fallback.
5. **Acceptance question for each view:** does the result feel like a new coherent SatMaps product while preserving its real analytical meaning? Rounded boxes, extra glow, or rearranged text alone do not pass.

## 12. Owner direction #4 (2026-09-27) — explore a vivid brutalist alternative

The owner asked whether SatMaps can move away from the Swiss/Paper theme toward **brutalist lines, abundant vibrant colour, and more prominent interactions and animations**. Treat this as a new visual-direction candidate, not approval to resume the paused coding or a final palette selection. The preceding Cards/Flow preservation, data-honesty, offline, accessibility, and verification rules remain binding.

- Prototype an **editorial brutalist market terminal**, not a playful finance template: assertive black rules, block geometry, oversized condensed/mono type, hard-offset depth used selectively, and saturated colour with deliberate data roles. A light bone/ink canvas and a deep-ink variant are both viable; dark need not be default.
- Colour can be plentiful at the level of *views and data marks*, but semantic mapping is stable across screens: price up/down, regime, warning/withheld, selection, and category identity must not exchange hues or rely on hue alone. Keep dense numeric tables calmer than the large visual surfaces.
- Motion can be **prominent and characteristic** when it explains an event: page-panel wipe, card re-rank, map drill, selection connection, and chart reveal. Values snap first; motion follows. No looping blink or fabricated loading/live activity on an end-of-day file. Provide a complete reduced-motion path and avoid unsafe flashing.
- Cards and Flow retain their current renderer, data, content, layout logic, sorting/filtering, and click/drill behaviour. Their new brutalist treatment is visual-only. Breadth's existing instrument set remains a candidate for retention with a bolder frame and repaired legibility.
- Compare this candidate against Paper/Night using the same real-data desktop/mobile captures before choosing a visual identity. `DESIGN_DIRECTION_V2_2026-09-27.md` remains an examined proposal, not a Swiss style lock.
