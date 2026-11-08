# SatMaps chart audit, 2026-10-26

Scope: every chart on COMMAND, RADAR, TODAY, MARKET, MAP, EP, IPO, LAB and the stock / theme drawer (`web/src/**`).
Sources read before any code (not just names): `lieflat-charts/SKILL.md`, `catalog.md` (105 lines), `mono-tokens.js`, `color-presets.js`, the gallery cards and `// ════` render blocks named per row below
(`templates/basics-gallery.html`, `lupi-gallery.html`, `glance-gallery.html`); `visualization-builder` (`SKILL.md`, `references/chart_selection_guide.md`, `references/visual_design_principles.md`);
`dashboard-specification` (`SKILL.md`, `references/dashboard_design_principles.md`, `references/dashboard_requirements_guide.md`).

Palette (lieflat custom-palette rule, SKILL.md 6.5): paper / ink ladder from `web/src/theme/tokens.css`, Electric Blue (`--signal`) as the single HERO. Lieflat fonts and 24 px radius yield to the brutalist identity.

## Rules used (numbers appear in the Violations column)

| # | Rule | Source |
|---|------|--------|
| 1 | Card anatomy: conclusion title, subtitle = legend · range, chart, small uppercase source line | lieflat SKILL.md section 2; visualization-builder step 5 and "five-second test" |
| 2 | Data shape picks the catalogue ID; port the gallery template's structure and encoding, no library-default styling | lieflat SKILL.md section 0 (rules 1 to 5), `catalog.md` |
| 3 | At most 2 pre-attentive attributes per chart | visualization-builder `visual_design_principles.md` |
| 4 | Colour-blind safe: never red/green alone for good/bad; add glyph / sign / position / pattern | `visual_design_principles.md` "Accessibility"; lieflat 6.5 rule 6 |
| 5 | Signal-to-noise: no plot-area borders, light or no grid, direct labels, no decoration, lightness = importance, solid fills, bars never break the axis, area proportional to value via sqrt | `visual_design_principles.md`; lieflat section 2 "Mono grammar" |
| 6 | Reading speed: COMMAND, RADAR and screen-top heroes use <10 s (Glance-speed) forms; drawer and LAB may use ~30 s Lupi forms | lieflat section 3 (two style families); dashboard-specification "information hierarchy" |
| 7 | Interaction: hover only on marks backed by real records; > 50 marks need a hover/pin hit area; quartic-out entrance with stagger; `prefers-reduced-motion` respected | lieflat section 5, `mono-tokens.js` MOTION |

Verdicts: **keep** (correct as is, or the catalogue has no honest ID), **restyle** (right form, rules broken), **replace** (wrong form or a catalogue form is the honest one).
"Built" = the component under `web/src/components/lieflat/` that now draws it.

## COMMAND (screen is 1600 x 1000, no scroll: Glance-speed forms only)

| ID | Chart (file) | Data shape | Current form | Correct catalogue ID and reason | Violations | Verdict | Built |
|----|--------------|-----------|--------------|--------------------------------|-----------|---------|-------|
| C01 | Regime phase strip (`components/regime/RegimeClock.tsx` PhaseStrip) | position in a fixed 12-step sequence (days since the flush) | 12 coloured cells + opacity + marker triangle | **F11 Tick Gauge** (one tick = one day, inked up to today; F11 = single-value progress, <10 s) | 1, 3 (hue + opacity + marker), 4 (red FLUSH vs blue STRIKE vs ink), 7 | replace | F11TickGauge `TickGaugeSvg` |
| C02 | Regime 3-day index vs flush cut and index vs 50-day (RegimeClock `rc-track`) | two values on one scale (actual vs a threshold), signed | grey track + tick + red/ink dot | **F12 Dumbbell Queue** (hollow = the line, solid = where it is, beads = the gap) | 1, 3, 4 (red dot), 7 | replace | F12DumbbellQueue |
| C03 | Regime breadth bar (RegimeClock) | one value 0 to 100 | blue bar on a track | **F11 Tick Gauge** (single value 0 to 100 %; `catalog.md`: "单值进度") | 1, 5 | replace | F11TickGauge |
| C04 | Regime edge sparkline (EdgeRow) | rolling net R, 40 points, signed | polyline, red/green by sign of the mean | **F2 Hairline Line** (mini; zero rule) | 3, 4 (red vs green line) | restyle | F2HairlineLine `F2Spark` |
| C05 | Exits: leader slip bar (`CommandScreen` `cm-slip`) | one count per row (ADR slipped, 0 to 3) | red bar, opacity .7 | **F5 Tick Rows** (one tick = 0.25 ADR; rows of a queue) | 4, 5 (red fill), 3 | replace | F5TickRows `TickInline` |
| C06 | Snipe rank (`SnipeTable` "#" cell) | ordered list with a strength measure (RS63 0 to 100) | bare number | **F5 Tick Rows** (rank row = queue of RS-point ticks; catalogue: "排名比较，可数单位") | 1, 2 | replace | F5TickRows `TickInline` |
| C07 | Snipe plan ruler (`PlanRuler`) | 4 ordered price levels on one line (stop, entry, +1R, first supply) | red bar + green bar + ink line + amber/grey diamond | no catalogue ID (a bullet/number line); closest is F12 | 4 (red vs green, no glyph), 3 | restyle | PlanRuler (ink / hero marks, shape-coded) |
| C08 | Snipe "Room" bar (`cm-room`) | one value 0 to 2 R | green bar, amber when < 1 R | **F5 Tick Rows** (one tick = 0.25 R) | 4, 5 | replace | F5TickRows `TickInline` |
| C09 | 20-day footprint strip (`components/visual/FootprintStrip.tsx`) | 20 daily readings: delivery-value z (continuous), class (5), late strength (signed) | bar height + 5 colours + dot (filled / hollow) | **L3 Barcode Lollipop** (daily reading, one dot per day, barcode floor) | 3 (colour + height + dot), 4 (green vs red vs amber), 2 (5 classes) | replace | L3BarcodeLollipop |
| C10 | Leader-pullback map (`PullbackMap`) | <= 20 points, two continuous axes | Plot-style SVG with grid, bordered band, labels in a band | **F8 Plumb Scatter** (comment said F8 but nothing was ported; `catalog.md`: "二维散点 ≤20 点") | 1, 2, 5 (gridlines, frame), 3 | replace | F8PlumbScatter |
| C11 | Cluster radar sparkline | score over 10 sessions | polyline | **F2 Hairline Line** (mini) | 1 | restyle | F2Spark |
| C12 | Cluster radar "k of n" bar (`cm-acc`) | k of n stocks | green bar + "k/n" | **F5 Tick Rows** (one tick = one stock, inked = big buyers adding) | 4, 5 | replace | F5TickRows `TickInline` |
| C13 | In play: EP hold bar (`HoldBar`, `EpScreen.tsx`) | close inside the jump-day range, with the 70 % line | grey bar + dashed line + dot coloured by state | no catalogue ID (bullet); keep the form | 4 (dot red / blue / amber carries state) | restyle | HoldBar (dot shape + ink) |
| C14 | In play: IPO distance bar (`cm-dist`) | distance to the buy point, % | bar width = 100 - 20 x distance (a made-up scale) | **F5 Tick Rows** (one tick = 0.25 % still to go) | 5 (width is not the value), 1 | replace | F5TickRows `TickInline` |

## RADAR (Glance-speed)

| ID | Chart (file) | Data shape | Current form | Correct catalogue ID and reason | Violations | Verdict | Built |
|----|--------------|-----------|--------------|--------------------------------|-----------|---------|-------|
| R01 | Seismograph (`RadarScreen` Seismograph) | groups x 30 sessions, one score each, 450 marks | dots: radius + opacity + blue frame + hollow | **F10 Dot Heat** (grid of dots, area = value, silence stays visible, one peak ringed) | 3 (size + opacity + frame), 5 (opacity as a 2nd value channel), 7 (>50 marks, no hit area) | replace | F10DotHeat |
| R02 | Lifecycle board | ~90 groups with a state in 5 states over time | 5 columns of text chips | **G21 Rank Strip** (the radar history carries per-session rank and state; rank trajectory per group, state sections kept). `catalog.md` shape "排名随离散时间变化" fits the history; the *current-state* membership alone would be L12 Type Colonnade, which is a ~30 s Lupi form and breaks rule 6 on RADAR | 1, 2, 6 | replace | G21RankStrip |
| R03 | Treemap (`rd-tm`) | one level of groups, area = traded value, fill = unusual score | SVG rects, colour-mix fill, blue edge | **F13 Nested Treemap** rules | 1, 3 (area + fill + blue edge), 4 (none) | restyle | F13NestedTreemap |
| R04 | Detail: big buyers / big sellers (`cm-acc`) | k of n stocks | green / red bars | **F5 Tick Rows** (one tick = one stock) | 4 (green vs red), 5 | replace | F5TickRows `TickInline` |
| R05 | Detail: excess return by window (`rd-ex`) | 5 signed values vs the market | diverging bars, green / red | no catalogue ID better than the current diverging bar; add pattern + glyph | 4 | restyle | CSS (hatched negative, glyph) |
| R06 | Micro / illiquid lens bars (`rd-bar1`) | one score per row | ink bar | **F5 Tick Rows** | 5 | restyle | F5TickRows `TickInline` |

## TODAY

| ID | Chart (file) | Data shape | Current form | Correct catalogue ID and reason | Violations | Verdict | Built |
|----|--------------|-----------|--------------|--------------------------------|-----------|---------|-------|
| T01 | Regime clock, compact and full (shared `RegimeClock`) | see C01 to C04 | see C01 to C04 | see C01 to C04 | see C01 to C04 | replace | shared with COMMAND |
| T02 | "Above 50-day avg" 30 bars (`Spark`) | 30 daily values | grey bars | **F2 Hairline Line** (mini) | 5 (bars of a level series), 1 | restyle | F2Spark |
| T03 | Emerging dial (`ReactorDial`) | one value on 0 to 6 with two thresholds (usual 3.15, surge 5.0) | half arc, needle, two ticks | **F11 Tick Gauge** (30 ticks of 0.2, marks at the thresholds) | 3, 5, 4 | replace | F11TickGauge |
| T04 | Theme row "stocks up" bar (`MiniBar` breadth) | u of n stocks | green bar | **F5 Tick Rows** (one tick = one stock) | 4, 5 | replace | F5TickRows `TickInline` |
| T05 | Theme row 20-session strip (`td-seq`, `sm-seq`) | 20 signed daily moves | 20 cells, red / green by sign, no position | **L3 Barcode Lollipop**, diverging (position carries the sign) | 4 (red vs green only), 3 | replace | L3BarcodeLollipop |
| T06 | Group card mini-bars (`MiniBar` rvol, rs) | signed / centred values | green / red fill from a centre line | keep form (centre-line bar); pattern + sign already printed | 4 (partly) | restyle | CSS (hatched negative) |
| T07 | Legacy v1 rail (`HealthGauge`, `LookRow`, `PlanCard`, `RiskReward`, `MiniCandles`) | legacy | collapsed `details`, not on the default screen | n/a (frozen legacy, not part of the daily view) | n/a | keep | none |

## MARKET

| ID | Chart (file) | Data shape | Current form | Correct catalogue ID and reason | Violations | Verdict | Built |
|----|--------------|-----------|--------------|--------------------------------|-----------|---------|-------|
| M01 | Market health gauge (`MarketHero` HealthGauge) | one value 0 to 100, plus the value 5 sessions ago, plus a typical level | arc in red / amber / green + needle + ghost needle | **F11 Tick Gauge** (hero, <10 s; hollow bead = 5 sessions ago) | 4 (red / amber / green arcs), 3, 5 | replace | F11TickGauge |
| M02 | 60-day advance/decline strip (`DayStrip`) | 60 signed daily readings | 60 cells, green / red + opacity | **L3 Barcode Lollipop**, diverging | 4, 3 (hue + opacity) | replace | L3BarcodeLollipop |
| M03 | Nifty 500 chart (`MarketScreen` option `n500`) | two daily index series, 250 to 2,500 points, event markers | ECharts, two y axes (Smallcap on the right), 5 marker kinds | **F2 Hairline Line** (catalogue limit is ~30 days; here the per-day dots are dropped, events stay as record-backed marks; one axis, both series rebased to 100) | 3 (dual axis, markers in 3 colours), 4, 7 | replace | F2HairlineLine |
| M04 | Breadth KPI tiles (LAB) (`Spark`, `mk-range`) | value + 120-point sparkline + percentile | polyline + red-to-blue gradient track | **F2 Hairline Line** mini; track kept | 4 (red to blue gradient), 5 | restyle | F2Spark |
| M05 | Breadth charts: advances/declines, 4 % days, % above 20/50/200-day, highs/lows, trend template, 25 % movers (LAB, 6 ECharts) | 250 to 2,500 daily points, bands "usual range" | ECharts bars + lines, light grid, direct end labels, shared crosshair | none honest: F2 stops at ~30 days, L3 at 90 days. The charts are already hairline, band-referenced, directly labelled; sign is carried by above / below the axis | 4 (green / red bars but position carries the sign) | keep | none (justified) |
| M06 | Sector breadth heat (`heatOption`, LAB) | 14 sectors x 30 sessions, one value each | ECharts heatmap, red-to-blue ramp | **F10 Dot Heat** | 4, 5 (colour ramp as the only channel) | replace | F10DotHeat |
| M07 | Theme clusters of 4 % movers (`clusterOption`, LAB) | 12 themes, count of stocks | ECharts bar | **F5 Tick Rows** (one tick = one stock) | 5 | replace | F5TickRows |
| M08 | 30-day table shading (`OldTable`) | table | cell background blue / red | n/a (a table) | 4 (values are printed, shade is a second cue) | keep | none |

## MAP

| ID | Chart (file) | Data shape | Current form | Correct catalogue ID and reason | Violations | Verdict | Built |
|----|--------------|-----------|--------------|--------------------------------|-----------|---------|-------|
| P01 | Treemap (`MapScreen`) | 3-level hierarchy sector > industry > stock, area = traded value, fill = return | solid tiles in a 9-step red/green ramp, black sector bars, black gaps, acc/dist inset ring, "1" marker, verdict stamp | **F13 Nested Treemap** rules (paper gaps and parent bands; colour is a second variable named in the legend) | 3 (area + fill + ring + marker + stamp), 4 (red vs green with only a value on mid tiles), 5 (black bars as decoration) | restyle | F13NestedTreemap |
| P02 | "Which sectors lead?" (`SectorDots`, Plot) | sector x 3 windows (1D, 1M, 3M), signed % | dot plot with a connecting rule | none (F12 holds two points, not three); the dot plot is honest | 5 (grid lines) | keep | none |
| P03 | "Which industries are rising?" (`RankSlope`, Plot) | 8 categories, rank at two times | slope chart (lines cross) | **F12 Dumbbell Queue** (the catalogue's replacement for the removed Slope Beads: "交叉过多的斜率图会显著降低可读性") | 2, 5, 3 | replace | F12DumbbellQueue |
| P04 | "What changed this week" lists, value table | lists / table | text | n/a | n/a | keep | none |

## EP

| ID | Chart (file) | Data shape | Current form | Correct catalogue ID and reason | Violations | Verdict | Built |
|----|--------------|-----------|--------------|--------------------------------|-----------|---------|-------|
| E01 | Hold-state flow (`ep-flow`, 86 jumpers in 3 states) | composition of N=86 records, 3 classes | three coloured blocks with squares inside | **G4 Dot Waffle** (one dot = one stock; the whole is N, not forced to 100; L14 is the editorial version) | 3, 4 (blue / amber / red blocks) | replace | G4DotWaffle |
| E02 | "What happens after a jump" bars (`ep-ebars`) | 2 signed medians | diverging bar, green / red | **F12 Dumbbell Queue** (0 to the median, glyph + sign) | 4 | replace | F12DumbbellQueue |
| E03 | Row hold bar (`HoldBar`) | close inside the jump-day range | grey bar + dashed + dot | no ID (bullet) | 4 | restyle | HoldBar |
| E04 | Drawer pass-band strip (`Strip`, `Bullet`) | value against a pass band | bullet bars | no ID (bullet chart); PASS / FAIL words carry the state | none | keep | none |
| E05 | Drawer price chart (Plot OHLC) | OHLC, 60 to 300 sessions + levels | blue up / pink down bars | **F17 Candlestick** (hollow = up, solid = down, no red/green) | 4, 3, 5 (grid) | replace | F17Candlestick |
| E06 | Drawer volume + constructive-day strips | volume per day, 3-class day label | blue / pink bars, 3-colour cells | volume: F17 encoding (hollow up / solid down); day class: **L3** diverging | 4 | replace | F17 / L3 |
| E07 | LEARN diagrams (`epDiagrams`) | flowchart / state diagram | editorial SVG | n/a (a diagram, not a data chart) | n/a | keep | none |

## IPO

| ID | Chart (file) | Data shape | Current form | Correct catalogue ID and reason | Violations | Verdict | Built |
|----|--------------|-----------|--------------|--------------------------------|-----------|---------|-------|
| I01 | IPO dot strip (`ipoPlain` DotStrip) | ~120 records, one value each (% vs IPO price), 3 state classes | beeswarm, 3 colours (grey / green / red) + ring | **G15 Jitter Strip** (one dot per record, rows = the 3 states, shared axis; `catalog.md`: "逐条记录分布") | 3 (hue + ring + dashed), 4 (green vs red), 7 | replace | G15JitterStrip |
| I02 | Row range bar (`RangeBar`) | issue, day-1 range, close, buy point on one scale | grey bar + rule + dot | no ID (bullet) | 4 (dot red under issue price) | restyle | RangeBar |
| I03 | "Closest to a buy point" mini range (`MiniRange`) | base low to buy point, close | bar + rule + dot | no ID (bullet) | 4 (green dot on breakout) | restyle | MiniRange |
| I04 | Funnel (LEARN, `Funnel`) | 5 stages, counts | bars + drops | L13 Hourglass Stream is the catalogue funnel (~30 s, LEARN allows it); the clickable bar funnel is kept | none | keep | none |
| I05 | `Tiles`: cohort chart, distance scatter, shape treemap (ECharts) | n/a | defined in `IpoScreen.tsx` but **never rendered** (dead code since the v2 tiles) | n/a | n/a | keep (dead) | none |
| I06 | Drawer price chart (Plot OHLC + issue, listing range, buy point, base box) | OHLC + levels | blue / pink bars | **F17 Candlestick** | 4, 3 | replace | F17Candlestick |
| I07 | Drawer RS line | one daily series | Plot line | F2 Hairline Line | 5 | keep (30 s form allowed in the drawer) | none |

## LAB

| ID | Chart (file) | Data shape | Current form | Correct catalogue ID and reason | Violations | Verdict | Built |
|----|--------------|-----------|--------------|--------------------------------|-----------|---------|-------|
| L01 | Live ledger (`LabScreen` Dumbbell) | per regime: mean net R for two cuts (all history, last 40) + 95 % interval | two columns of dot + whisker, red / green | **F12 Dumbbell Queue** (the code comment claimed F12 but drew a point + interval; the honest F12 is hollow = all history, solid = last 40, beads = 0.05 R, interval as a whisker) | 4 (red / green), 1, 2 | replace | F12DumbbellQueue |
| L02 | Size-brake history (`BrakeHistory`) | 40-point rolling net R, zero line | polyline + red tint block | **F2 Hairline Line** (40 days, inside its limit; zero rule + a flat band) | 4, 5 (colour block), 3 | replace | F2HairlineLine |
| L03 | Feature registry table | table | text | n/a | n/a | keep | none |

## Stock / theme drawer (`views/today/edge/*`, shared by COMMAND, RADAR, TODAY, MAP, MARKET, EP, IPO)

| ID | Chart (file) | Data shape | Current form | Correct catalogue ID and reason | Violations | Verdict | Built |
|----|--------------|-----------|--------------|--------------------------------|-----------|---------|-------|
| D01 | Hero price chart (`EdgeStockDrawer` hero, Plot OHLC) | OHLC 90 sessions + MA lines + zones + pivot + reactor markers | thick bars blue / pink, grid, red zones | **F17 Candlestick** (hollow / solid, labelled levels, no red/green) | 3, 4, 5 | replace | F17Candlestick |
| D02 | Volume pane (`volPlot`) | volume per day | blue / pink bars | F17 encoding (hollow up / solid down) | 4 | restyle | volPlot |
| D03 | Footprint pane under the volume (`footprintPlot`) | 60 daily readings, class + dvz + late strength | rect bars, 5 colours, dot | **L3** (height = dvz, colour = 3 classes, late strength in a thin separate row) | 3, 4, 2 | replace | L3BarcodeLollipop |
| D04 | Constructive-day strip (`cpPlot`) | 3-class daily label | 3-colour cells | **L3** diverging (position + class) | 4 | replace | L3BarcodeLollipop |
| D05 | Footprint tile in Details (60 sessions) | as D03 | Plot bars | **L3** | 3, 4 | replace | L3BarcodeLollipop |
| D06 | Rebased lines tile ("beating its theme and the market?") | 3 rebased daily series, 120 sessions | Plot lines, direct labels | **F2 Hairline Line** (multi-series, direct labels) | 5 (grid) | replace | F2HairlineLine |
| D07 | Other Details tiles: stretch line, DCR dots, ADR histogram, surge follow-through, peers scatter, entry ruler | various | Plot, some green / red fills | histogram F14, peers F8, etc. are 30 s forms the drawer may keep; the red / green fills carry a sign in their labels | 4 (partly) | keep | none |
| D08 | Theme drawer: rank step line, breadth area, leaders lollipops, waterfall, day-by-day cell map, top-3 sparklines | various | Plot | 30 s forms allowed in the drawer; top-3 sparklines (green / red polyline) -> F2 mini; the day-by-day cell map is colour-only up/down, so it gets a ▲ / ▼ glyph in every cell of 1.5 % or more | 4 | keep (sparklines and cell-map glyphs fixed) | F2Spark |
| D09 | Pass-band bullets (`Strip`) | value against a pass band | bullets + PASS / FAIL | no ID | none | keep | none |

## Colour-blind pass (rule 4, app-wide, beyond the charts)

Colour-only up/down appeared in: regime chips and state chips (word present, glyph added), `mm-chip` up / down left borders (value is signed), Map tile ramp (glyph + sign added to every tile label),
EP state stamps (words present), table cells `.up` / `.down` (signed numbers already). A deuteranopia filter screenshot of COMMAND is in `scratchpad/charts/`.

## Final status (what shipped)

Counts over the 65 charts / chart groups above: **replace 36, restyle 15, keep 14** (keep = M05 (six ECharts breadth charts), M08, P02, P04, E04, E07, I04, I05 (dead code), I07, L03, T07, D07, D08 (sparklines and cell-map glyphs fixed), D09).
Everything marked replace or restyle is built; nothing is listed as built that is not. The M05 charts, P02 and the drawer Details tiles are the only data charts left on Plot / ECharts, each with a stated reason.

### Ported components (web/src/components/lieflat/, one file per catalogue ID; each header names its gallery file, card title and block)

| ID | File | Gallery source | Used by |
|----|------|----------------|---------|
| F2 Hairline Line | F2HairlineLine.tsx | basics-gallery.html, "Thirty days of sign-ups", B2 | MARKET Nifty chart, LAB brake history, drawer rebased lines, mini sparks (COMMAND, TODAY, MARKET KPIs, regime edge) |
| F5 Tick Rows | F5TickRows.tsx | basics-gallery.html, "Six teams, shipped and counted", C1 | COMMAND strength / room / exits / groups / in play, RADAR detail, TODAY theme rows, MARKET clusters |
| F8 Plumb Scatter | F8PlumbScatter.tsx | basics-gallery.html, "Price against satisfaction, twelve products", C4 | COMMAND leader-pullback map |
| F10 Dot Heat | F10DotHeat.tsx | basics-gallery.html, "When support gets loud", C6 | RADAR seismograph, MARKET sector heat |
| F11 Tick Gauge | F11TickGauge.tsx | basics-gallery.html, "How far to the quarter's goal", C7 | regime clock (dial + phase ticks), MARKET health gauge, TODAY reactor dials |
| F12 Dumbbell Queue | F12DumbbellQueue.tsx | basics-gallery.html, "Onboarding, before and after the redesign", C8 | regime index rows, LAB ledger, MAP rank climbers, EP drift |
| F13 Nested Treemap | F13NestedTreemap.tsx | basics-gallery.html, "Where the work went", C9 + SKILL.md F13 hard rules | MAP treemap, RADAR treemap |
| F17 Candlestick | F17Candlestick.tsx | basics-gallery.html, "Six weeks of the token, candle by candle", F17 | stock drawer hero, EP panel, IPO panel |
| L3 Barcode Lollipop | L3BarcodeLollipop.tsx | lupi-gallery.html, "Ninety days as a barcode", block 2 | footprint strip (COMMAND + drawer), MARKET 60-day strip, TODAY 20-session strips |
| G4 Dot Waffle | G4DotWaffle.tsx | glance-gallery.html, "Where sign-ups come from", mono-redesign waffle | EP hold-state flow |
| G15 Jitter Strip | G15JitterStrip.tsx | glance-gallery.html, "Response times, spread out", mono-fancy3 jitter | IPO dot strip |
| G21 Rank Strip | G21RankStrip.tsx | glance-gallery.html, "Flows climbs to the top", G21 | RADAR lifecycle board |

Shared layer: core.tsx (palette roles = brutalist tokens, ChartCard = card anatomy, LfChart = obsReveal with once-in-view entrance, quartic-out easing, reduced-motion fallback, Readout), lf.css.
Side-by-side check: `/#lieflat` renders every component with the gallery card's own demo data (src/views/lieflat/LieflatGallery.tsx).

### Where the catalogue did not fit (decisions)

1. F2 is for ~30 days. The Nifty chart needs 250 to 2,500 sessions, so the per-day dots and the calendar floor are dropped above 90 days and only event days are dots; the hairline, the labelled peaks, the direct labels and the hit area are kept. Both index series are rebased to 100 so there is one axis (the old chart used two).
2. Lifecycle board: L12 Type Colonnade is the honest form for "which state is each group in right now", but it is a ~30 s Lupi form and RADAR is Glance-speed. The radar history carries a rank and a state per group per session, so G21 Rank Strip (rank trajectory, grouped by current state) is used and is faithful to its own data shape.
3. Ledger: the old "F12" drew a point and an interval, which is not F12. F12 is before / after; it now compares all history (hollow) with the last 40 trades (solid), and the 95 % interval of the last 40 is a whisker.
4. F13 is an ECharts template; the app's treemap has drill-down, folding and tooltips driven by its own squarify layout, so the template's grammar (paper gaps, paper parent bands, flat leaves, ink emphasis) is ported as a painter, not the ECharts series. Rule 3 forced the accumulation / distribution ring, the one-stock marker and the verdict stamp off the tile face (they stay in the hover).
5. L3: the template spends the dot fill on weekend / weekday. Here it is the day class (3 classes max), and late strength moves to its own thin row, so the footprint strip has exactly two attributes (height, class colour). Stems run to the zero line in diverging mode (value) and keep the template's short gravity stem in level mode.
6. G4: the whole is N = 86 stocks, not 100, so the caption says one dot = one stock.
7. F11 on a 54 px reactor dial uses 30 ticks of 0.2 (100 ticks would be 1 px apart).
8. G15 is an ECharts template; it is redrawn in SVG with the same encoding (row per group, deterministic jitter, r 3.5 to 4.2, opacity .62 to .7).
9. G21 and F10 say "darker = more"; in the dark theme the ladder inverts (brighter = more important), so the app copy says "stronger shade".

### Round 2 (LIVE_AUDIT_BACKLOG P0-1, P1-4 to P1-6, P2-1, P2-2, new snipe flags)

- Drawer judges by the archetype it was opened from: COMMAND passes the snipes candidate (or the blocked record); the drawer shows the leader-pullback verdict, plan, flag chips and the 3 LP gates, and never the breakout REJECTED / NO EDGE banner. The 8 stock tiles sit in a collapsed "Layer 2" details block.
- F17 right-edge labels are de-collided (sorted, at least 12 px apart, hairline leader when moved); the headline moved above the plot. F11 is now a symmetric half dial with full-length un-inked ticks. F8 zone caption sits above the band. PlanRuler is an R-scale two-tone bar (hatched risk, solid blue reward, same scale on every row, printed "+0.23R").
- IPO: column widths and list heights fixed; SEBI lock-in chips (clean window, anchor unlock watch, pre-IPO lock-in cliff) from calendar days since listing on rows, the buy-point tile and the strip (dashed ring). EP waffle verified at 86 dots, F12 keeps one decimal. FLOW pins out-of-axis names to the edge so no label clips.
- COMMAND In play reads in_play.json (IN PLAY + buyable + liquid only); Exits reads positions_copilot.json (NO_POSITIONS shows the how-to-add line; positions show action, damage, hard stop, reclaim price). New snipe flags (supplyWall, timeStopAboveSupply, gaveItBack, trigger) render as chips only when present.
