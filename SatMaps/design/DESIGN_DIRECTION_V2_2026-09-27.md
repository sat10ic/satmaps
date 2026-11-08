# SatMaps Design Direction V2 — new visual aesthetic (2026-09-27)

> **OWNER REJECTED 2026-09-27: "i don't want the 'swiss' one...it's over-used everywhere".** §2 (Paper Terminal / Swiss) and the Swiss wording in §2.3–2.4 and §5 are VOID. What survives: §1 scope (retain cards/flow/breadth), §3 motion rules, §4 chart choices, §6 wave order, light-default + dark toggle. The aesthetic is to be re-chosen with the owner.


**Owner order (verbatim):** "I asked for a complete design upheaval/change...i.e. new 'visual' aesthetics... see what you can use from [design-resources-for-developers] for the 'advanced level visualizations'.. the cards and flow section needs to be retained... only 'visual tweaks' allowed for those..not replacement...others are free game...you can even choose to retain some things that are already good...like the breadth screen? ...dark mode doesn't need to be a default...it can be a light based terminal as well. [ui-ux-pro-max-skill]".
**Status:** design spec only — coding is PAUSED (owner, 06:05). It supersedes the *aesthetic* parts of `VISUAL_UPGRADE_PLAN_2026-09-27.md` (§2.1 palette, §3, §10 card styling). That plan's rules (§1: look ≠ load, numbers snap, reduced motion, offline, per-wave verification), V0 plumbing (one token system, embedded fonts, `viz.js`) and wave process stay.

Sources used (read 2026-09-27, MIT-licensed data; nothing copied into the product except the colour values and rules cited):
- `nextlevelbuilder/ui-ux-pro-max-skill`:
  - `data/ui-reasoning.csv` rows 6 (Financial Dashboard), 7 (Analytics Dashboard), 14 (Fintech);
  - `data/colors.csv` rows 6, 7, 42 (Banking/Traditional Finance);
  - `data/styles.csv` rows 1 (Swiss), 28 (Data-Dense), 36 (Financial Dashboard), 39 (Bento), 50 (Swiss Modernism 2.0);
  - `data/charts.csv` (25 chart types);
  - `data/motion.csv` (17 motion patterns).
- `bradtraversy/design-resources-for-developers`: the chart and animation libraries (ECharts, ApexCharts, Chart.js, Anime.js, GSAP, Motion One), Heroicons/Feather icons.

---

## 1. Retain vs free (binding scope)

| Surface | Scope | What may change |
|---|---|---|
| **Theme cards** (the hero) | RETAIN — visual tweaks only | Surface, border, type, colour, spacing, medal, micro-bars, hover/motion. The structure (header → HUD pills → chip grid → seq strip), the data and the sort logic stay. No replacement. |
| **Flow (beeswarm)** | RETAIN — visual tweaks only | Palette to the new ramps; particle styling; column footers; tooltip; hover cue. The layout, algorithm and lenses stay. |
| **Breadth screen** | RETAIN (owner suggested; I agree) — re-skin + fix known defects | New theme tokens; fix the tiny text (50) and overlaps (26) from the audit; legend swatches in regime colours; thrust lamps. The instrument set and order stay. |
| Header, Today rail, drawer, chart workspace, All setups, Track record, RRG, Matrix, Themes, Health, Settings | FREE | Redesign per §4. |

---

## 2. The aesthetic: "Paper Terminal" (light default) + "Night Terminal" (dark option)

**Style choice:** Swiss Modernism 2.0 + Data-Dense Dashboard (styles.csv 50 + 28), laid out as a Bento grid on Today (39).
- Why: styles.csv lists Swiss for "dashboards, SaaS, professional tools", Data-Dense for "financial analytics", Bento for "dashboards".
- Rejected:
  - Neubrutalism: its own "do not use" list says finance.
  - AI-Native UI: "data-heavy dashboards" is on its do-not-use list.
  - Glassmorphism as a base: accessibility risk; kept only for overlays (tooltip, palette, drawer header).
- Character: hairline rules, strict 12-column grid, generous white space around dense numbers, one accent. Colour carries MEANING only (up/down/warn/regime), never decoration.

**Light default — conflict noted:** ui-reasoning row 6 lists "Light mode default" as an anti-pattern for *real-time* financial dashboards. SatMaps is an end-of-day tool, so that rule doesn't bind. The owner explicitly allows light. Ship **Paper (light) as default + Night (dark) toggle** in the header, persisted in localStorage `satmaps_theme`; `prefers-color-scheme` decides the first visit only.

### 2.1 Paper palette (light) — from colors.csv row 42 (Banking: trust navy + gold) + row 7 (Analytics: blue data + amber)
| Token | Hex | Role |
|---|---|---|
| `--bg` | `#F6F7F9` | page (not pure white — row 91 anti-pattern "pure white backgrounds") |
| `--surface-1` | `#FFFFFF` | cards / panels |
| `--surface-2` | `#F0F2F5` | toolbars, table header, inset |
| `--surface-3` | `#E8ECF1` | hover, selected row (row 42 "Muted") |
| `--border` | `#E2E8F0` | hairlines (row 42) |
| `--ink-1` | `#0F172A` | titles, numbers (row 42 navy) |
| `--ink-2` | `#334155` | body |
| `--ink-3` | `#64748B` | captions (≥ 4.5:1 on #FFFFFF — verify) |
| `--brand` | `#0F172A` | SatMaps wordmark, primary buttons |
| `--accent` | `#A16207` | the ONE accent: gold for rank #1, focus of attention, selected tab underline (row 42 accent) |
| `--info` | `#1E40AF` | links, data series 1 (row 7 primary) |
| `--up` | `#15803D` | gains (AA on white) |
| `--down` | `#B91C1C` | losses (AA on white) |
| `--warn` | `#B45309` | warnings, withheld |
| regime | BULL `#15803D` · CHOP `#B45309` · BEAR `#B91C1C` | — |
| diverging ramp (returns) | `#991B1B #DC2626 #F87171 #FECACA #F1F5F9 #BBF7D0 #4ADE80 #16A34A #166534` | heatmap, chips, cards |

### 2.2 Night palette (dark) — from colors.csv row 6 (Financial Dashboard)
`--bg #020617` · `--surface-1 #0E1223` · `--surface-2 #1A1E2F` · `--border #334155` · `--ink-1 #F8FAFC` · `--ink-3 #94A3B8` · `--up #22C55E` · `--down #EF4444` · `--accent #D4A017` (gold kept for brand continuity) · `--info #3B82F6`. Glow effects exist ONLY in Night (styles.csv 7: "minimal glow").

### 2.3 Type
- Keep the embedded **Public Sans** (a Swiss-leaning grotesque; already in the V0 build) + **IBM Plex Mono** for numbers.
- Scale: 11/12/13/15/18/24/40. The regime word and the hero numerals take 40/800.
- Labels: 11px uppercase, tracking .08em (the Swiss voice).
- Tabular numerals everywhere.

### 2.4 Shape and depth
- Radius 8 (Swiss is tighter than the V0 14).
- Paper uses hairline borders instead of shadows (`0 1px 0` rule lines). One elevation shadow `0 8px 24px rgba(15,23,42,.08)` only for floating layers (drawer, popover, palette).
- Night uses surface steps + a 1px top highlight.

---

## 3. Motion and interaction language — from motion.csv (implemented with the native Web Animations API; no GSAP/Anime.js vendor needed)

| Pattern (motion.csv row) | Where in SatMaps | Spec |
|---|---|---|
| Hover micro, subtle (1) | buttons, chips, table rows | 150–200ms, ease-out, ≤ 2px lift, transform/opacity only |
| Hover standard (2) | theme cards, plan cards | 200–300ms, lift 3px + border to `--ink-3`; a mouseleave reverse always runs (no stuck state) |
| Magnetic (3) | **only** the primary action in the drawer ("Log") and the Ctrl-K button — max 2 per screen, per the row's rule | 300–500ms elastic, pull clamped to the hit box |
| Stagger list, subtle (7) | theme cards entrance, plan cards | 20–40ms per item, **cap 8 staggered**, the rest appear together (row 5: >8 feels laggy) |
| Stagger standard (8) | Today bento tiles | 300–450ms back-out overshoot allowed on tiles; **never on tables** (row 8 "don't") |
| Shared element (12) | chip → drawer header morph (View Transitions API) | 500–800ms, exactly ONE element pair |
| Page transition subtle (10) | nav between screens | 200–300ms cross-fade, exit faster than enter; navigation never blocked |
| Skeleton (15) | mini charts before the candles decode | 1200–1600ms shimmer, one synced loop, paused offscreen/hidden |
| FLIP re-rank | window change on the cards | 450ms; **numbers final at frame 1** (our honesty rule overrides motion.csv/styles.csv 36 "number count-up": SatMaps never counts up) |
| Reduced motion | everything | 0ms; `document.getAnimations().length === 0` after 1s |

**Interaction cues** (the "smart" layer):
- **Cross-highlight bus:** hover a theme or stock anywhere and it lights up in every visible view.
- **Ctrl-K palette.**
- **J/K keyboard focus.**
- **Hover tooltips everywhere with a spark** (ui-reasoning 7: "hover tooltips + chart zoom + filter animations").
- **Filter animations:** filtered-out items fade to 20% for 150ms, then collapse.
- **Chart zoom on click** (breadth instruments → fullscreen modal).
- **Empty states that explain why** (no blank panels).

---

## 4. Advanced visualisations — chosen from charts.csv, mapped to SatMaps data (canvas-2D via `viz.js`; no new vendor)

| SatMaps need | Chart type (charts.csv #) | Where | Data (existing fields only) |
|---|---|---|---|
| MBI 6 columns vs their thresholds | **Bullet chart** (#18 "multiple KPIs side-by-side, with target") | Today rail, replacing the "Health n of 6" sentence | `mbiDays[-1].cols` value vs the §4.2 thresholds (ratio >75/85, NH vs NL, burst) |
| Share of the market above its MAs | **Waffle 10×10** (#19) | Today bento tile + Breadth | `%>50DMA`, `%>200DMA` |
| 60-session regime history | **Calendar heat strip** (#5) | Today (replaces the 20-cell ribbon) + Breadth | `mbiDays[].dayColour`, `regime` history |
| Sector return spread | **Box plot per sector** (#17) as a thin overlay in Flow footers (visual tweak) | Flow (retained) | per-sector returns already in flow |
| Money rotation between sectors | **Sankey** (#12, d3-sankey ~6KB would be the only new vendor — optional; canvas fallback = ribbon arcs) | new Explore "Rotation" screen (free game) | the turnover share by sector, session t−5 → t |
| Plan risk ladder | **Waterfall** (#13) of the stop → entry → target in ₹ | Drawer PLAN | `computeLevels` |
| Track record over time | **Line + confidence band** (#9) | Track record hero (only when the edge table has an admitted cell) | cumulative corrected R + block-bootstrap CI |
| Setup quality profile | **Radar** (#14, ≤ 6 axes) | Drawer details: RS, rVol, tightness, liquidity, base quality, stop room | existing row fields |
| Candles | Candlestick (#15) — Lightweight Charts (already vendored) | drawer / workspace | unchanged |
| Market map | Treemap (#11) — kept | Map | unchanged |
| Anomalies | **Line + highlight** (#10) | Breadth heartbeat: mark thrust days / warning days as dots | `mbiDays[].warning`, thrust flags |

Rejected from charts.csv: pie (#3, high a11y risk), 3D scatter (#22), word cloud (#24), sunburst (#20). The WebGL pilot (plan §7) stays optional/last.

**Icons:** replace the mixed icon set with **Heroicons outline** (MIT, inline SVG, 1.5px stroke — matches Swiss hairlines). Only the ~30 icons used, inlined via the existing icons manifest.

---

## 5. Screen-by-screen direction

1. **Header (free):**
   - A 56px Paper bar with a hairline bottom rule: SatMaps mark (3×3 treemap glyph) + "SatMaps" wordmark in navy 800;
   - the session as mono text;
   - one nav (Today · Map · Flow · Breadth · Setups · Record · More) with a gold 2px underline that slides;
   - right side: theme toggle (sun/moon), Words/Numbers, Ctrl-K, settings, status dot.
   - The stat row becomes 5 Swiss "KPI cells" separated by hairlines: 11px label caps over a 18px mono value, plus a tiny trend glyph.
2. **Today (free layout, retained cards):**
   - Bento grid, 12 columns.
   - Left 8 columns = the theme cards hero (retained), with its window control + sort + filter toolbar.
   - Right 4 columns = bento tiles:
     - regime tile (40px word, calendar strip);
     - health tile (6 bullet charts);
     - participation tile (waffle);
     - plans tile (plan cards with mini charts + distance chip);
     - positions / scorecard tile.
3. **Theme cards (tweaks only):**
   - Paper: white card, hairline border, 8px radius, 4px left rule in the theme-state colour.
   - Rank medal: #1 gold `--accent`, #2–3 navy outline, others a plain number.
   - Median return as a 24px mono hero with a diverging-ramp background bar.
   - Chips re-coloured to the Paper diverging ramp, with lighter tints so the tickers read.
   - HUD pills become Swiss label/value pairs.
   - Hover = standard lift.
4. **Flow (tweaks only):** Paper background with faint grid rules; particles in the Paper ramp at 85% opacity with a 1px white stroke (Paper) / glow (Night); the box-plot overlay in the footers; the tooltip restyled.
5. **Breadth (retain + fix):** re-skin to tokens; fix tiny text/overlaps; legends in regime colours; instruments get click-to-zoom; add the waffle + calendar strip at the top.
6. **Drawer (free):**
   - Swiss sheet;
   - header with the symbol 24/800 + price hero + day spark;
   - candles;
   - PLAN as a waterfall + 2×2 values;
   - quality radar;
   - details in 4 grouped sections;
   - a magnetic "Log" button.
7. **All setups / Record / Matrix / Themes / Health (free):** a Swiss data-dense table system:
   - sticky header;
   - zebra-free hairline rows;
   - right-aligned mono numbers;
   - inline heat underlines;
   - row hover highlight + cross-highlight;
   - filter chips with the filter animation.
   - Track record also gets the plain-language pass in `CORRECTION_PATH` Part G.
8. **RRG (free):** quadrant fields as 4% tints of up/warn/down/info, labelled inside; tails as fading polylines; the click-a-dot snaps values.
9. **Settings (free):** a Swiss form sheet; the Paper/Night toggle lives here too.

---

## 6. Build order when coding resumes (replaces plan §8 V1+)
- **V1′ theme foundation:** `[data-theme=paper|night]` token sets (§2.1/2.2) on the V0 token plumbing; theme toggle; Heroicons swap; the Paper palette checked for contrast (probe prints the ratios).
- **V2′ header + Today bento:** with the cards retained and tweaked (§5.1–5.3).
- **V3′ drawer.**
- **V4′ tables system:** Setups/Record/Matrix/Themes/Health.
- **V5′ breadth re-skin + fixes.** Flow tweaks. RRG.
- **V6′ new charts:** bullet, waffle, calendar, waterfall, radar, box-plot overlay, then Sankey rotation.
- **V7′ interaction layer:** palette, cross-highlight, FLIP, shared-element morph.
- Each wave: cold load → audit (exit 0) → screenshots in **both themes** at 1600 and 390 → my review → owner closes.

## 7. Open item needing the owner
- Sankey needs d3-sankey (~6 KB, BSD-3) as the only new vendor, or a hand-rolled canvas ribbon version. My recommendation: the hand-rolled canvas version, to stay vendor-free.

---

## 8. Owner leaning (2026-09-27): "something in brutalist theme?"

It was given as the owner's answer to the 4-option aesthetic question (Atlas / Avionics / Editorial / Risograph), then the owner moved on to another topic. It is **not yet locked**; confirm before any build.
- Note: ui-ux-pro-max `styles.csv` #38 Neubrutalism lists "finance" under do-not-use. That targets the playful Gen-Z variant (yellow/pink flats, 45° cartoon shadows). The owner's call overrides it.
- The candidate direction to present: **"Data Brutalism"**, the raw/honest variant rather than Gen-Z neubrutalism:
  - exposed grid;
  - thick 2–3px ink rules;
  - zero radius;
  - hard offset shadows (4px 4px 0 ink) on interactive elements only;
  - a heavy grotesque + monospace pairing;
  - big raw numerals;
  - one loud signal colour plus pure up/down;
  - off-white concrete paper in light mode and true black in dark mode;
  - motion that is snappy and mechanical (steps/linear, 120–180ms, no floaty springs).
  - The cards and flow keep their structure (§1).
- Next step: show 2 brutalist variants as previews (e.g. "concrete + signal orange" vs "newsprint + electric blue") and let the owner lock one.
