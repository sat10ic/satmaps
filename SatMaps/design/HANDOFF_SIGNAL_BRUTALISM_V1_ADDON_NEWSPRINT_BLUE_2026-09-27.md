# Add-on to `HANDOFF_SIGNAL_BRUTALISM_V1_2026-09-27.md` — owner's chosen look: **Newsprint + Electric Blue**

Attribution-ID: attr-satmaps-signal-brutalism-addon-newsprint-blue-20260927-001
Author: Claude Opus 5.5 (orchestrator). Date: 2026-09-27.

## 0. How this add-on relates to the main handoff (read first)

- **The owner chose variant B, "Newsprint + Electric Blue", on 2026-09-27** ("i like the newsprint and electric blue one") from two brutalist previews:
  - interactive: `design/previews/brutalist_previews.html` → the block labelled **B**;
  - screenshots: `design/previews/brutal_B_light.png` (default) and `design/previews/brutal_B_dark.png`.
  - Open the HTML and hover/click it: the motion grammar is part of the spec.
- **What this add-on OVERRIDES in the main handoff:**
  - §3 "Thesis" is narrowed to one look (below).
  - §3 "Starter palette" is **replaced**: the bone + cobalt + acid-yellow + coral + lime + violet multi-pigment palette is dropped. One signal colour (electric blue) + ink + newsprint + up/down/warn only.
  - Task 1 therefore builds THIS token set.
- **What STAYS exactly as the main handoff says:**
  - §1 read order;
  - §2 done-definition;
  - §3 "Three signature motions" and all its motion bans (no ambient blinking, no infinite regime glow, no shimmer after content exists, no animated numerals);
  - §4 safety procedure;
  - §5 task order, checkpoints and owner gates;
  - §6 build/verification recipe (always `--out market_map_preview_signal.html`);
  - §7 release boundary;
  - §8 stop-and-ask.
- The main handoff's rejections also stand: no Sankey, no price waterfall, no quality radar, no confidence band, no Flow box-plot footer, no cross-view hover bus in this visual-only brief.
- Cards and Flow: **visual treatment only**.
- If this add-on and the main handoff conflict on anything **other than** look/palette/type/element styling, the main handoff wins.

## 1. The look in one paragraph

A **printed market broadsheet that became a terminal**:
- cream newsprint paper;
- solid black ink rules;
- **inverted black header bars** on every card and panel, like newspaper section flags;
- square corners everywhere;
- **hard offset shadows in electric blue** on the things you can act on;
- one loud colour — electric blue — reserved for "this is selected / this is the action / this is the level";
- big raw numerals in mono;
- up/down in dark ink-green / ink-red, never decorative.

It must feel exact and editorial, not cartoonish.

The main test for the first viewport: someone glancing at it should say "that's SatMaps". The whole identity rests on three things together: the blue masthead block, black section flags, and the blue shadow offsets.

## 2. Tokens (primitive → semantic → component)

Contrast ratios below were computed (WCAG 2.x relative luminance) on 2026-09-27. The preview HTML used `#00875A`/`#E0142B` for up/down; those FAIL 4.5:1 on newsprint (4.04 / 4.33), so the shipped values are darkened here. Re-measure in the browser after building.

### 2.1 Primitives
| Name | Light (default) | Dark | Notes |
|---|---|---|---|
| `newsprint` | `#F4F1EA` | `#000000` | page canvas |
| `paper` | `#FFFDF7` | `#0E0E0E` | raised surfaces: cards, rail, inputs, drawer |
| `ink` | `#121212` | `#F4F1EA` | text, rules, section-flag fill (16.6:1 / 18.6:1) |
| `ink-muted` | `#6B6558` | `#9A9486` | captions, axis labels (5.13:1 / 6.95:1) |
| `blue` | `#1F3BFF` | `#4D6BFF` | THE signal (5.95:1 on newsprint; white text on blue 6.71:1; dark: black on `#4D6BFF` 4.86:1) |
| `up` | `#007A50` | `#2EE59D` | 4.77:1 on newsprint, 5.29 on paper; dark 12.8:1 |
| `down` | `#C8102E` | `#FF4058` | 5.22:1 on newsprint; dark 6.13:1 |
| `warn` | `#955300` | `#FFB020` | 5.30:1; dark 11.5:1 |
| `hover` | `#E8E3D8` | `#1C1C1C` | hover wash for rows/buttons |

### 2.2 Semantic
- `--sig-select` = blue: the selected tab, the active window, focus ring, the action button, the trigger line, the #1 rank stamp.
- `--sig-shadow` = blue: the offset shadow on interactive cards and primary buttons. Inputs/secondary controls use an ink shadow.
- `--state-up` / `--state-down` / `--state-warn` = up/down/warn: **text colour for signed numbers and state words only**, and full-bleed fills only for the MBI health blocks and mood/state stamps (white text on up 5.39:1, on down 5.88:1).
- Regime: BULL = up, BEAR = down, CHOP = warn. It is used for the regime stamp text and the regime word in the stat row; no background washes.
- Diverging ramp for returns (Map tiles, chip underbars, heat strips), light: `#8E0C22 #C8102E #E8707F #F3C2C8 #ECE8DF #BFE3D2 #5FB892 #007A50 #004F34`; dark: `#FF4058` family mirrored on black (derive stops, check each tile's label contrast ≥ 4.5 or switch the label to ink/paper per stop).
- Keep the categorical/brand colour (blue) separate from state colours. Blue never means up; blue is "selected/action/level".

### 2.3 Component tokens (examples)
- `--card-bg: paper`, `--card-border: 2px solid ink`, `--card-shadow: 8px 8px 0 var(--sig-shadow)`, `--card-shadow-hover: 11px 11px 0`, `--card-flag-bg: ink`, `--card-flag-fg: newsprint`.
- `--rule-structural: 3px solid ink` (masthead underline, main/rail divider, stat-row underline);
- `--rule-inner: 2px solid ink` (inside components);
- `--rule-hair: 1px solid ink-muted@35%` (table rows only).
- `--radius: 0` everywhere. No exceptions except circular status dots.

### 2.4 Type
- **Display/UI: Space Grotesk 700/500/400** — APPROVED + FETCHED 2026-09-27 (owner: "ok to fetch space grotesk"). Files on disk, SIL OFL 1.1: `ui/fonts/space-grotesk-latin-{400,500,700}-normal.woff2` (13,388 / 13,312 / 12,840 bytes, from `@fontsource/space-grotesk@5` via jsDelivr) + `ui/fonts/LICENSE-space-grotesk.txt`. **To do (coding tool):** add them to `_build_fonts_style_block()` in `build_theme_matrix.py` (~L8695) as `font-family:"Space Grotesk"` 400/500/700 `@font-face` rules, the same base64 path as Public Sans (keep the escaped-brace fix: the block is spliced into `HTML_SHELL` before `.format()`, so `{`/`}` must be doubled), and set `--font-ui`/display to `"Space Grotesk", "Public Sans", system-ui, sans-serif`. Verify with `document.fonts.check('13px "Space Grotesk"')` on a cold offline load. The ₹ glyph is not in the Latin subset — confirm it falls back cleanly (numbers/₹ are in IBM Plex Mono anyway).
- **Numbers: IBM Plex Mono** (embedded), `font-variant-numeric: tabular-nums`, always.
- Scale:
  - 11 (labels, uppercase, letter-spacing .10–.12em, mono);
  - 12–13 (UI/body);
  - 16 (card titles, uppercase);
  - 22 (stat values, mono);
  - 40 (card hero numeral, mono, letter-spacing −.04em);
  - 52 (regime stamp, display 700, letter-spacing −.06em, line-height .9).
- Labels are UPPERCASE mono micro-caps. Sentences (T2 guidance, withheld reasons, tooltips) are sentence-case UI font, never mono.

## 3. Structural grammar (applies everywhere)
1. **Square corners**, no radius, no glass, no blur, no gradients, no soft drop shadows.
2. **Section flags:** every card and panel starts with a full-width **black bar with newsprint text** (the "flag"). This is the single strongest signature: use it on theme cards, rail blocks, drawer sections, breadth panels and tables' header rows.
3. **Hard offset shadows only on interactive/primary objects** (theme cards, plan cards, primary buttons, the open drawer's edge): blue on cards/primary, ink on inputs/secondary buttons. Static information panels get **no** shadow — just a 2–3px ink border.
4. **Rules, not boxes, for numbers:** don't box every value. Use one 2px ink rule between stat cells; tables use hairline row rules.
5. **One signal colour:** if more than ~3 blue things compete in one viewport, the extras become ink.
6. **Density:** Map and Today are loud; tables (Setups, Record, Matrix) are calmer (paper body, ink flag header, hairline rows, blue only for selection).

## 4. Motion grammar (on top of main handoff §3's three signature motions)
- **Timing: 120–180ms, `steps(3)` or linear. No springs, no overshoot, no floaty ease.** It should feel like a mechanical stamp.
- **Hover (cards, plan cards):** `translate(-3px,-3px)` and the shadow grows from 8px to 11px in the same step count, so the object "lifts off the page".
- **Press (`:active`):** `translate(+4px,+4px)` and the shadow shrinks to 2px, so it "sinks into its shadow". Primary buttons: sink fully (shadow 0).
- **Hover (nav tabs, window buttons, chips, table rows):** instant **colour inversion** (ink bg / newsprint text), with no movement.
- **Selection:** the selected item fills blue. Changing selection switches the fill instantly; no sliding pill (a sliding pill reads as "app", not "print").
- **Navigation wipe** (signature motion 1): a black bar wipes across the content area left→right (≈160ms) while the new screen's content is already present underneath. Focus lands on the new screen's first heading.
- **Window re-rank** (signature 2): the existing `renderWithFlip()` path; cards move with the same stepped timing (≈220ms total, `steps(4)`), values final on frame 1.
- **Map select** (signature 3): the selected tile gets a 3px blue outline + 6px blue offset shadow stamped on in one step.
- Reduced motion: all of the above become instant. Cancel in-flight animations on rapid clicks.

## 5. Element-by-element direction

### 5.1 Masthead (top bar, 60px)
- **Left block:** a solid **blue** rectangle (full bar height) containing the SatMaps mark (3×3 grid of 7px squares; two squares in newsprint at 100%, one at 35%) + wordmark **"SatMaps"** in display 700, 24px, letter-spacing −.03em, white on blue. Replace every visible "NSE market map" with "SatMaps"; the page `<title>` is `SatMaps · <session>`.
- **Nav:** a row of uppercase 13–14px UI tabs, each separated by a 2px ink rule. Today · Map · Flow · Breadth · Setups · Record · More ▾.
  - Selected = blue fill + white text.
  - Hover = ink fill + newsprint text.
  - No underline, no pill. The tabs call the existing Explore routes.
- **Right cluster** (separated by 3px rule, cells by 2px rules), in mono 12px:
  - `25 SEP 2026 · EOD` (session stamp);
  - `Ctrl K` in a 2px-bordered key cap with a 2px ink offset shadow;
  - `WORDS / NUMBERS` toggle as a two-cell segmented control (the selected cell inverted);
  - the settings icon;
  - the status as `OFFLINE · EOD` text (no pulsing dot).
- 3px ink rule under the whole masthead.

### 5.2 Stat row (replaces the pulse strip; all screens)
- 5 equal cells separated by 2px ink rules, a 3px rule underneath.
- Each cell: an 11px mono uppercase label in `ink-muted` over a 22px mono value.
- Cells:
  - REGIME (the word in the regime colour + a static ● dot, no pulse);
  - XP (value + band word 13px);
  - NET BREADTH (signed, up/down colour, ▲/▼ glyph);
  - ABOVE 50DMA (value; optional 60×16 ink sparkline, static);
  - RISK / CAP.
- Staleness goes here as an extra cell only when present:
  - `SURV FEED 2 SESSIONS BEHIND` in warn text, with the detail in a tooltip;
  - the same for a stale track record (see CORRECTION_PATH Part G).

### 5.3 Today — layout
- Two columns under the stat row: **main (cards hero)** and a **330–380px rail**, divided by a 3px vertical ink rule.
- Main gets newsprint as its ground; the rail sits on newsprint with its blocks separated by 3px rules.
- At 390px the rail stacks below the cards; the toolbar wraps.

### 5.4 Cards toolbar
- **Window control:** one bordered segmented strip (2px ink border, 2px internal rules). Cells 1D 3D 5D 7D 14D 1M 3M 6M in mono 13px bold. Selected = **ink fill + newsprint text** (the ink, not blue, keeps blue for actions); hover = hover wash.
- Existing sort + filter controls:
  - the filter is a paper input with a 2px ink border and mono placeholder "filter theme / ticker";
  - focus = a 2px blue outline offset 2px.
- The window caption "returns & breadth follow this window" goes into the control's tooltip.

### 5.5 Theme card (PROTECTED structure — visual only)
Keep header → HUD → chip grid → sequence strip, all fields, sorting and the click path.
- **Frame:** paper background, 2px ink border, **8px blue offset shadow**; hover/press per §4.
- **Header → section flag:** a full-width **ink bar**, newsprint text.
  - Contents: the rank stamp (a 2px newsprint-bordered box `#1`; **#1 is blue-filled with white text**, #2+ outline only); the theme name in UI 700, 16px, UPPERCASE, truncated with a title tooltip; the mood stamp at the right (STRONG = up fill + white text; MIXED = outline; FADING = down fill + white text; 11px mono uppercase).
  - The existing HUD pills (median, breadth, turnover, RS, reactor) are NOT deleted.
- **Hero line under the flag:**
  - the **median return as the hero numeral**: 40px mono, up/down colour, letter-spacing −.04em;
  - at the right, a stacked mono 12px meta column with the remaining HUD facts (`b 71%`, `₹4,210 Cr`, `RS +6pp`, reactor).
  - Same facts as today, re-laid out; nothing dropped.
- **Breadth bar:** a 12px two-segment bar (up | down share) inside a 2px ink border, full card width minus 12px margins.
- **Chip grid:** a strict grid inside the card with 2px internal rules (4 per row desktop, 3 at narrow).
  - Each chip: the ticker in mono 12px bold; the move in mono 12px, up/down colour; a **4px underbar at the chip bottom whose width ∝ |return|/span** in the up/down colour.
  - Setup-name chips get a small blue ■ before the ticker (no glow).
  - Hover = inversion. The chip click opens the same drawer.
  - Long tickers truncate with a title tooltip; never clip silently.
- **Sequence strip:** a row of 7px square cells, gap 2px, coloured from the diverging ramp, with a 1px ink outline on the latest session.
- LEADING/hot themes: no glow. Instead, an extra 4px blue top rule above the flag.

### 5.6 Today rail
- **Regime block:**
  - a flag bar `MARKET · SINCE 24 SEP`;
  - then the **regime stamp**: display 700, 52px, letter-spacing −.06em, in the regime colour, static;
  - underneath, **6 health blocks** (R10 R20 R50 R200 NHNL 4.5R): 2px ink-bordered squares, 40px tall. The state fill is the full up/down colour with white text, and neutral = paper with ink text. They are coloured from `DATA.mbiDays[-1].colours`. Hover shows the value + threshold in a tooltip; the "why ▸" popover stays reachable.
  - The **20-day ribbon (T3):** 14px square cells with 2px gaps and no radius. The warning day gets a 2px warn underline.
- **Guidance sentence (T2):** UI 600 15px, sentence case, on paper, with a 6px blue left rule. The "(rule of thumb · not validated)" qualifier stays as a 12px ink-muted line underneath.
- **Plans tonight (P0–Pn):** a flag bar `PLANS TONIGHT · 1 PLAN · 2 WITHHELD`, then plan cards:
  - paper, 2px ink border, 4px ink offset shadow (blue shadow only on hover);
  - title row: the ticker in display 700 uppercase + a **distance-to-trigger stamp** at the right (blue fill, white mono 11px, `+1.1% TO TRIGGER`);
  - a mini price chart 100% width × 36px: ink polyline, **dashed blue trigger line, dashed down-red stop line**;
  - the mono 12px plan line (`RETEST ₹1,803.40 · STOP ₹1,758.10 · 20 SH · RISK ₹906`);
  - a primary button `OPEN PLAN` (blue fill, white text, 3px ink offset shadow, sinks on press).
  - **Withheld plans:** 60% opacity, **dashed** 2px border, no shadow, the stamp `WITHHELD` in ink-muted, and the plain-language reason as a UI sentence. Never make a withheld plan look actionable.
- **Positions (M) / Scorecard (R1):** flag bars, then mono rows; the empty state is a full sentence ("No positions. Open a plan and press Log to start a journal."). The scorecard shows "no measured edge yet" as a warn-outlined stamp, not hidden.

### 5.7 Map (treemap)
- A near-full-canvas colour field using the diverging ramp.
- Tile borders are 1px newsprint (light) / 1px black (dark) gutters, so tiles read as a printed grid.
- **Sector labels:** UPPERCASE UI 700 on an **ink flag strip** across the top of each sector block, with the sector return in mono at the right.
- Tile labels: ticker mono bold + return; the label colour switches ink/paper per tile stop to keep ≥ 4.5:1; hide labels below the size threshold instead of shrinking under 11px.
- Selection: a 3px blue outline + 6px blue offset shadow (signature motion 3).
- **Legend:** a horizontal strip of the 9 ramp stops as squares with mono tick labels, bottom-left, in a paper box with a 2px ink border.
- Inspector: a paper panel with a flag bar, which must not permanently crush the map (collapsible).
- Breadcrumb: ink-bordered segments `ALL › FINANCIAL SERVICES`, the last one inverted.

### 5.8 Flow (PROTECTED — visual only)
- Canvas ground = newsprint with faint vertical column rules (1px ink at 12%).
- Particles: filled circles in the up/down ramp at 90% opacity with a **1px ink outline** (light) / no outline (dark). No additive blend, no glow.
- Column headers: mono uppercase on ink flag strips; footers keep the existing stats in mono.
- Selected/hovered particle: a 2px blue ring. Lenses: segmented control like the window control.
- Tooltip per §5.15. Algorithm, lenses, encodings and interactions unchanged.

### 5.9 Breadth (preserve the instruments and order)
- Each instrument panel: paper, 2px ink border, **ink flag bar** with the instrument name UPPERCASE + the "window" caption in mono at the right. No shadow (not an action).
- **MBI table:** an ink header row (newsprint mono caps); rows with hairline rules; cell fills at 18% tint of up/down with the full-colour text, instead of the current dark tints; the SCORE column is mono bold; the COLOUR column is a stamp; WARNING rows get a warn left rule.
  - NH vs NL now shows "95 / 83" (fixed in `tools/mbi.py`).
- Charts: ink axes 1px, mono 11px ticks (fix the 50 tiny-label hits: minimum 11px), gridlines ink at 10%, series lines 2px. Regime bands are flat 10% tints of the regime colour, and the legend swatches use the same colours (fixes the grey swatches).
- Gauges/dials: square-cornered frames, ink needle, a blue marker for the current value.
- `pin date` is a secondary button (paper, ink border, ink shadow).

### 5.10 Setups / new listings (decision screen — no decision changes)
- A table system:
  - ink flag header row;
  - paper body with hairline rows;
  - right-aligned mono numbers;
  - the family as an outlined stamp;
  - readiness as a stamp (READY = up fill; FORMING = outline; WITHHELD = dashed warn outline; UNAVAILABLE = ink-muted text).
- Row hover = hover wash; the selected row = a blue 4px left rule. Fresh-IPO vs SME are separated by ink flag sub-headers.

### 5.11 Drawer
- It slides in from the right with a stepped 160ms wipe; its left edge carries a **12px blue offset shadow**; paper background.
- **Header flag:** the ink bar with the ticker display 700 24px newsprint + price mono 22px + day change stamp (up/down fill).
- Chart: keep the existing TV chart; restyle it to newsprint ground, ink candles (up hollow ink, down filled down-red, or the existing convention recoloured), and a blue trigger level line with the label box in blue; stop in down-red; target in up only if the value exists and is valid (never invent a target).
- **WHY:** a flag sub-header, then bullets as ■ ink squares.
- **PLAN = the decision ticket:**
  - a 2×2 grid with 2px internal rules: ENTRY / STOP / SIZE / EXIT;
  - each cell = a mono caps label + a 22px mono value;
  - click-to-copy with a one-step blue flash on the copied cell;
  - optional single linear price ruler (from existing values only).
- ALERTS: mono lines with a `COPY` secondary button. DROP-IF: a warn-outlined box.
- Actions: `LOG` primary (blue, magnetic not required — just the stamp press), `WATCH`/`SKIP` secondary.
- Details: collapsed; when open, 4 ink sub-flags grouping the existing 20 facts.

### 5.12 Chart workspace dialog
- Same frame as the drawer (ink flag header, blue offset edge). Layer pills become three segmented controls (Overlays / Plan / Data) with inversion hover and blue selection.
- The HUD is a mono strip on a paper bar with an ink bottom rule. The plan pane is styled like the drawer's decision ticket.

### 5.13 Record
- Lead with observed outcomes in the stat-row style (big mono numbers, labels in caps) + the honest coverage line.
- The day list: left column rows with an ink flag for the selected day (inverted), published/reconstructed/snapshot as outlined stamps (published = blue outline).
- The per-family aggregate table and the stock table use the §5.10 table system.
- Remove developer internals from view (CORRECTION_PATH Part G item 4).
- No equity curve / confidence band (main handoff).

### 5.14 RRG · Matrix · Themes · Health · Settings
- **RRG:**
  - square plot frame 2px ink;
  - quadrants as flat 6% tints (Leading up, Weakening warn, Lagging down, Improving blue) with UPPERCASE mono labels inside each quadrant;
  - tails as 2px ink polylines with square markers;
  - the selected sector's tail in blue.
- **Matrix / Themes:** the §5.10 table system; heat cells use the diverging ramp at 30% with ink text; sort indicators ▲▼ in blue on the active column.
- **Health:** a list of feeds as rows with an OK (up stamp) / STALE (warn stamp) / MISSING (down stamp) and the date in mono. This is where freshness is explained.
- **Settings:** a form sheet on paper, ink flag sections, 2px ink-bordered inputs with a blue focus, toggles as two-cell segmented controls. No hardcoded identity (already removed).

### 5.15 Shared components
- **Tooltip:** paper, 2px ink border, 4px ink offset shadow, mono 12px; a title row as a mini ink flag. It appears instantly (no fade) and stays inside the viewport.
- **Popover / menus (More ▾, why ▸, Ctrl K):** the same as the tooltip but larger; selected item = inverted; keyboard ↑↓/Enter/Esc.
- **Buttons:** primary = blue fill, white UI 700 uppercase 12px, 3px ink offset shadow, sinks on press; secondary = paper, ink border, ink shadow; ghost = text only with an underline on hover.
- **Inputs:** paper, 2px ink border, mono text; focus = a 2px blue outline offset 2px (no glow).
- **Focus ring (all):** a 2px blue outline, offset 2px, always visible on keyboard focus.
- **Empty / stale states:** a dashed 2px ink-muted box with a one-sentence explanation + what to do. Never a blank panel.
- **Banners (stale feed, degraded):** a full-width warn-outlined strip with a mono caps label + sentence; stack at most 2; the rest go to Health.
- **Scrollbars:** thin, square, ink thumb on a newsprint track.
- **Footer disclaimer:** mono 11px ink-muted, padded 12px 16px, a 2px rule above.

### 5.16 Dark mode ("Night Edition")
- The same grammar inverted:
  - black canvas;
  - `#0E0E0E` raised surfaces;
  - newsprint-coloured ink rules and text;
  - section flags become **newsprint bars with black text**;
  - blue `#4D6BFF` shadows/selection (black text on blue fills: 4.86:1 — use white only on large text, or keep black);
  - up/down/warn per §2.1 dark.
- A toggle in Settings + the masthead; persisted in `localStorage satmaps_theme`; first visit follows `prefers-color-scheme`. `viz.js` ramp cache invalidation on toggle (main handoff Task 1.3).

## 6. Don'ts (specific to this look)
- No rounded corners, pills, glass, blur, gradients, soft shadows, glows, neon.
- No second loud colour (no acid yellow, coral, lime, violet from the old starter palette).
- No blue for "up". No colour-only state (every state also has a word/sign/shape).
- No sliding pills or spring/overshoot easing.
- No looping animation (remove `atlas-regime` from `hero.css`).
- No mono for sentences; no UI font for numbers.
- No shrinking labels below 11px to make things fit; hide or truncate with a tooltip instead.

## 7. Evidence the owner expects at Checkpoint A (main handoff §5 Task 2)
- The first viewport at 1600×1000 in light and dark, **side by side with `design/previews/brutal_B_light.png`**, plus 390×844.
- A 10-second recording: hover card (lift), press (sink), window change (stepped re-rank, numbers final at frame 1), nav wipe, chip → drawer.
- The contrast table re-measured in the browser for every text/background pair used.
- The Card/Flow parity result vs the baseline.
- A byte delta (and the font-substitution note if Space Grotesk isn't approved yet).

---

### 5.17 Theme drawer — industry / sub-industry analytics pop-up (owner-approved 2026-09-27: "yes, please")

**What:** clicking a theme card's **header flag** (or Enter on a focused card) opens a right-side **theme drawer** in the same frame as the stock drawer (§5.11: paper, ink flag sections, 12px blue offset edge, stepped 160ms wipe). Chip clicks keep opening the stock drawer. Esc closes. Inside, clicking a member opens the stock drawer with a `‹ <Theme>` back link at its top. It is **on demand only**: nothing is added to the card or to TODAY. It adds no new ranking, scoring or gate: display + member roll-ups only.

**Data (all already in the payload):**
- `DATA.themes[i]` fields: `name, grain (sub_industry|industry|sector), sector, ind, count, turnoverCr, themeRvol, adtvCoverage, medianC, breadth, groupRs, medianRel1d/5d/20d/63d, medianRvol, adtvSum, nEligible, setupCount, reactor, score, state, concentration, rankRs63, rankRs20, rankDelta5d, stateToken`.
- `DATA.themeRanks[name]`;
- `DATA.rrg.sectors[].tail` (sector level);
- member rows = `DATA.rows` filtered by the same theme key the card uses (reuse the card builder's grouping — do not invent a new membership);
- member candles via `getStockCandles(row)`.

**Wireframe (drawer ~520px wide):**
```
┌─ HEALTHCARE › MEDICAL EQUIPMENT & SUPPLIES ───────── [×] ┐  ink flag, newsprint text
│ #1  [PERSIST]  [STRONG]        1D  +0.54%  (40px mono)   │  rank stamp (blue if #1), state + mood stamps
│ 12 names · ₹4,210 Cr · rVol 1.4×   · data 25 Sep 2026    │  mono 12px ink-muted
├─ STRENGTH ───────────────────────────────────────────────┤
│ vs Nifty  1D +0.4 | 5D +2.1 | 20D +6.3 | 63D +9.7 (pp)   │  4 cells, up/down text + 4px underbar
│ RS63 rank #7 ▲5 in 5d   RS20 rank #3   ▁▂▃▅▆ rank spark   │  spark only if a rank history exists, else omit
│ Sector RRG: LEADING · heading NE                          │  parent sector quadrant from rrg tail
├─ PARTICIPATION ──────────────────────────────────────────┤
│ adv 8 / dec 4   ████████░░░░                             │  from member returns (window = card window)
│ above 20DMA 67% · 50DMA 58% · 200DMA 75%  · 52w highs 2  │  member roll-up; n/a if < 5 members with history
│ spread  ·  ·· ·•••  ·  (dot strip of member returns)     │  shows broad move vs 1–2 names carrying it
├─ MONEY ──────────────────────────────────────────────────┤
│ turnover ₹4,210 Cr · rVol 1.4× · delivery 52% (20d 47%)  │  delivery only if the field exists
│ burst habit: 3 members  [shadow · not validated]         │  Lab row 33
├─ STRUCTURE ──────────────────────────────────────────────┤
│ in setups: Breakout 3 · Pullback 2 · EP 1 · IPO 0         │  from member setups / planFamily
│ tight coils: 2  [shadow · not validated]                  │  Lab row 36 (RMV-based)
│ LEADERS (RS)   KAYNES +4.0 [BO]  HAL +0.5  BEL +0.4 …     │  top 5 by rs63Pctile; click → stock drawer
│ LAGGARDS       DATAPAT -0.9  …                            │  bottom 3
├─ CHECKLIST (PIN-15-002) [shadow · not validated] ────────┤
│ [✓ RVOL>2] [✗ RS>90] [✓ near 52w hi] [✓ group RS top10%]  │  4 stamps; Lab row 53
├─ TIMING ─────────────────────────────────────────────────┤
│ state since: 6 sessions · market cycle day: n/a           │  cycle day needs Lab row 43; show n/a until built
└──────────────────────────────────────────────────────────┘
 footer: "Shadow items are Lab candidates, not signals." · LOW_SAMPLE warning when state = LOW_SAMPLE
```

**Element rules:**
- Section flags are ink bars with UPPERCASE mono labels. Numbers are IBM Plex Mono, signed, up/down text colour. Each stamp carries a word, not colour alone.
- `[shadow · not validated]` is a warn-outlined mono 11px stamp next to every Lab-derived item (rows 33, 36, 43, 53). It is removed only when that Lab row is promoted.
- LOW_SAMPLE themes (`state === "LOW_SAMPLE"` or `count < 5`): a warn banner at the top, "Only N names — read with care"; participation % and the dot strip show "n/a (fewer than 5 names)".
- Missing history: any per-member roll-up needing ≥ 200 sessions (52w highs, 200DMA) counts only the eligible members and prints "of M eligible".
- Window: every window-dependent number uses the card toolbar's current window (`STATE.period`), labelled in the header.
- Keyboard: focus trap inside the drawer; Tab order: close → sections → leaders; Esc closes and returns focus to the card.
- Motion: the stepped wipe in; content present at frame 1; reduced motion snaps.

**Pass checks:**
- For 3 themes (one large, one LOW_SAMPLE, one young-IPO-heavy): every number equals a hand recompute from `DATA.themes` / member rows;
- member counts equal the card's count;
- the leader click opens the right stock drawer and "back" returns;
- no console errors;
- 1600×1000 screenshots in light and dark.

**Build order:** after the current patch wave closes (drawer restyle §5.11 first, since this reuses its frame).
