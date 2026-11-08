# Implementation guide: turn the Newsprint previews into the live SatMaps tool (2026-09-30)

> OWNER SCOPE OVERRIDE — 2026-10-01: PC/laptop only. Read `PLATFORM_SCOPE_PC_ONLY_2026-10-01.md`. All mobile/tablet-specific instructions and acceptance clauses below are superseded, not implementation work. Preserve shared desktop behavior and historical evidence; remove mobile-only developments. DEC-043 mobile Flow key is cancelled.

Attribution-ID: attr-satmaps-visual-impl-guide-20260930-001
Author: Claude Opus 5.5 (orchestrator). Audience: the coding LLM that will edit the product.
Authority: `design/SATMAPS_V1_CONSOLIDATED_SPEC_2026-09-28.md` wins on any conflict; this guide is its §6 turned into ordered work. The render agents were **paused by the owner on 2026-09-30**; §4 lists what was rendered and what was not.

---

## 0. Before you touch anything (30 minutes, mandatory)

1. **Read:**
   - consolidated spec §§1–3, **§6 (all of it: 6.1 pack, 6.2 viz contract + chip redesign + chart weight/risk bar + effects layer, 6.3 identifiers, 6.4 Lab)**, §9 gates;
   - the add-on `design/HANDOFF_SIGNAL_BRUTALISM_V1_ADDON_NEWSPRINT_BLUE_2026-09-27.md` §2 (tokens + contrast), §4 (motion), §5 (every element).
2. **Open and look at the reference pictures** (§1 below). You are building *to these pictures*.
3. **Rules that have been violated before, so they are listed first:**
   - **Never regress an advanced visual** (Flow beeswarm + violins, Map treemap, Breadth instruments, RRG tails). Owner, 2026-09-28: "i have kept asking everyday for advanced level animations/effects/visualizations … you keep ignoring that".
   - **No analytic rendered as bare numbers** when a visual exists for it.
   - **Thick bars, not thin lines,** in cards and rails.
   - **Numbers never animate** (they snap); shapes and positions do.
   - **Mockup numbers are illustrative.** The payload / `planFor()` / `computeLevels()` values win. Panels stamped **DESIGN DUMMY DATA** or **ILLUSTRATIVE** must be wired to real fields, never copied.
   - **No plan-maths, ranking, gate or risk changes** in visual work (`ui/js/levels.js` is read-only).
   - Never touch ports 8181/4173. No git commits unless the owner asks. The owner closes visual gates; you mark "READY FOR OWNER".
4. **Concurrency:** other tools have edited `ui/js/app.js` and `ui/js/today.js` recently (discovery strip, D1). Before each edit, re-read the region you're changing; merge, never overwrite. Line numbers below are **approximate as of 2026-09-30**; always `grep` the function name.
5. **Baseline:** build once before any change and screenshot every screen (§3), so you have a before/after pair for each screen.

**Build** (about 12 minutes, one writer at a time, always a NEW preview name):
```
cd SatMaps
$env:PYTHONIOENCODING='utf-8'
& 'C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe' -u build_theme_matrix.py --file ..\data\bhavcopy\sec_bhavdata_full_25092026.csv --out market_map_preview_visual.html --no-history
```
**Audit:** `$env:NODE_PATH='C:\Users\satta\Downloads\koreanguy\unidesk_terminal\node_modules'; node tools/desk_audit.cjs views/audit/visual_<step> market_map_preview_visual.html` (it must exit 0), then **look at every PNG yourself**.

---

## 1. Reference pack: picture → product file map

Everything is in `design/previews/`. HTML pages open in a browser from `SatMaps/` (`python -m http.server 8795`; never 8181/4173).

| Reference | What it is | Product files you will change |
|---|---|---|
| `newsprint.css` | **Canonical tokens + component classes** (`.sm-*`, forced-state classes `.is-hover/.is-active/.is-focus/.is-disabled`) | Port the tokens into `ui/css/app.css` (the `html[data-theme="signal"]` block ~L118–165 already remaps V0 tokens; align the values) and component rules into `ui/css/hero.css`. **Do not rename product ids/classes that audits use**; map `.sm-*` styles onto the existing selectors |
| `newsprint_styleguide.html` + `styleguide/NN_*.png` (01–19, 19_01…19_23) | Every component, state and chart type, light + Night | See the per-step table in §2 |
| `newsprint_screens.html` + `newsprint_screens.css` + `screens/01…17*.png` | Full-screen targets at 1600×1000 (real 25-Sep values unless stamped) | See §2 |
| `newsprint_screens_extra.html` + `screens/07b, 07c, 04b(+inset), 08b, 10b, 19–22_motion_*.png` | Breadth instruments, full theme drawer, Setups mini-candles, RRG multiples, motion stills | **DESIGN DUMMY DATA:** wire to real fields |
| `newsprint_effects.html` + `effects_data.json` + `effects/eNN.webm` + stills | Live effects on real data (GSAP 3 + Flip, d3 v7 from CDN) | Effects layer (step 15). **Known defect: E01 is broken** (dots collapse to 0%, violins pinned at ±8%, 1.8 s blocking sim). Use E02–E12 as references; for Flow use the **real product renderer** re-skinned (step 7), not E01 |
| `brutalist_previews.html` block B, `brutal_B_light/dark.png` | The owner-chosen look | Character reference only |

---

## 2. Ordered steps

Each step: **build → audit → screenshot → compare with its reference PNG → note differences → fix → READY FOR OWNER.** Do one step per build where practical; steps 1–2 can share one build.

### Step 1: Tokens, fonts, base
- **References:** `styleguide/01_colour_tokens.png`, `02_type_scale.png`, `03_rules_shadows_structure.png`, `18_night_edition.png`.
- **Do:**
  - Align the `html[data-theme="signal"]` token values in `ui/css/app.css` with `newsprint.css` (newsprint `#F4F1EA`, paper `#FFFDF7`, ink `#121212`, ink-muted `#6B6558`, blue `#1F3BFF`, up `#007A50`, down `#C8102E`, warn `#955300`, and the diverging ramp).
  - Night block: **re-declare every composite token inside the dark scope.** This was the invisible-text root cause, because CSS `var()` resolves where the variable is declared.
  - **Wire Space Grotesk:** `ui/fonts/space-grotesk-latin-{400,500,700}-normal.woff2` into `_build_fonts_style_block()` in `build_theme_matrix.py` (~L8904). Double the `{}` braces: the block is spliced into `HTML_SHELL` before `.format()`, and an unescaped brace crashed a build on 2026-09-27. Set the display font to `"Space Grotesk","Public Sans",system-ui`.
- **Pass:**
  - `document.fonts.check('13px "Space Grotesk"')` is true offline;
  - contrast ≥ 4.5:1 for every text pair in both themes (measure it; don't eyeball it);
  - no remote requests.

### Step 2: Masthead + stat row
- **References:** `styleguide/04_masthead_nav.png`, `05_stat_row.png`, `screens/01_TODAY.png` (top), `15_TODAY_night.png`.
- **Files:** `ui/html/shell.html` (masthead), `ui/css/hero.css`, `ui/js/app.js` (`pulseItemsHtml`, `surveillanceMessage` → short `SURV FEED N SESSIONS BEHIND` label + tooltip).
- **Do:**
  - blue SatMaps block, tabs with blue selected / ink hover inversion;
  - Words/Numbers two-cell toggle, Ctrl K keycap, `OFFLINE · EOD` as plain text;
  - stat row cells with the regime word in the regime colour;
  - **>50DMA as a thick-column spark** (not a line).
- **Pass:** it matches the PNG; no "NSE market map" text anywhere.

### Step 3: Theme cards + stock chips (protected structure, skin only)
- **References:** `styleguide/08_stamps_chips.png`, `09_theme_card.png`, `screens/01_TODAY.png`, `02_TODAY_hover_tooltip.png`.
- **Files:** `ui/js/app.js` → `function chip(` (~L2954: `thinTag`, `identBadges`, seq strip) and the card head builder (grep `head.className = "cardhead"`, ~L7241); `ui/css/hero.css` chip/card rules.
- **Do (owner's chip redesign, spec §6.2):**
  - **Remove** the magnitude underbar and the boxed `RESULTS −NS` / `IPO` badges (they covered nearly every chip because there was no age rule), and drop the `*` suffix on IPO tickers.
  - **5-segment persistence strip** at the chip bottom: the last 5 values of `r.seq` (oldest left → today right), up/down in 3 intensity buckets (<1%, 1–3%, >3%), neutral when |r| < 0.25%, hatched when missing, a tooltip with dates and %. It always shows 5 days.
  - **Glyphs** top-right, max 2, 11px mono, no boxes (spec §6.3):
    - `EP` when an EP setup is present (filled, the only filled glyph);
    - `IPO` when listed ≤ 60 sessions;
    - `E` when `epEvent.filingSession` is ≤ 10 sessions old;
    - priority EP > IPO > E > ■;
    - thin liquidity = a `·` dot.
  - **Card hero without inner boxes:** flag bar (rank stamp, name, mood stamp), then one line with the median numeral + a mono meta stack (b %, ₹Cr (rVol), RS pp, reactor), then the breadth bar.
  - The old legend row moves into a `?` popover on the Cards toolbar.
  - The grid fills the width.
- **Pass:**
  - card/chip DOM facts and counts equal the baseline (structure parity);
  - count the chips showing E / IPO / EP and sanity-check them against the payload;
  - no overlap in the audit.

### Step 4: TODAY rail
- **References:** `screens/01_TODAY.png`, `01b_Moves_strip_closeup.png`, `15_TODAY_night.png`, `17_Mobile_TODAY.png`, `styleguide/10_rail_blocks.png`, `19_13_bullet_chart.png`, `19_15_calendar_heat.png`, `19_16_multiclock.png`.
- **Files:** `ui/js/today.js` (`renderT1` ~L315, `sparklineSvg` ~L437, `renderP` ~L891, and the Moves strip code already added by another tool), `ui/css/hero.css`.
- **Do:**
  - regime stamp;
  - **MBI as 6 bullet charts** (value vs threshold) + the 20/60-day calendar heat strip;
  - the guidance sentence with a blue left rule;
  - **Moves worth inspection** (consolidated spec §4 D1–D1c: max 5 rows, burst-share bar / multi-clock glyph, the strongest two reasons, `observed · not validated`, timing `unknown` or a raw distance only);
  - **plan cards:**
    - a mini chart of **thick day-columns** with trigger/stop as **shaded bands**;
    - the blue `+x.x% TO TRIGGER` stamp;
    - an `OPEN PLAN` primary button;
    - withheld plans = dashed + dimmed + reason.
- **Pass:**
  - the `data-el` ids T0–T4, P*, M*, R1 are unchanged (`tools/desk_v2_gate.py`);
  - COFORGE reads *retest ₹1,803.40 · stop ₹1,758.10 · 20 sh · risk ₹906* on the 25-Sep build;
  - DIVGIITTS is withheld with "bottom 28%".
  - **Owner decision (2026-09-30):** use **Moves / Plans tabs**. Implement layout-only tabs: keep all five Moves, existing ranking, all Plans and math, `T0–T4`, `P*`, `M*`, and `R1` data-el identities; preserve keyboard and accessible tab navigation; keep regime, health, and guidance visible. Do not reinterpret content or hide plan/risk facts beyond the inactive tab panel.

### Step 5: Stock drawer
- **References:** `screens/03_stock_drawer.png`, `16_Drawer_night.png`, `styleguide/14_drawer_ticket_ruler.png`.
- **Files:** the drawer render in `ui/js/app.js` (grep `d-plan`, `drawer-section`), `function paintPriceRuler(` (~L938), `ui/js/chart_tv.js` (drawer chart theme, legend row, band labels), `ui/css/app.css` drawer rules.
- **Do:**
  - ink flag header (ticker, price = payload `px`, day-change stamp);
  - real candles with trigger/stop/target as **shaded bands**, and the band labels in a **right-hand label gutter** (never over the candles);
  - **risk/reward bar** replaces the ruler:
    - thick bar from stop to target;
    - red segment labelled inside `−₹risk · 1R`, green segment labelled inside `+₹reward · x.xR` (from `computeLevels`), or hatched "no target";
    - ▼ last close;
  - WHY from the real why builder;
  - PLAN as a 2×2 decision ticket, where EXIT = the rule text (e.g. "⅓ at +1R · breakeven after a close above +1R · trail the 10-day average"), never a price;
  - ALERTS with COPY;
  - DROP-IF as a warn outline;
  - LOG primary, WATCH/SKIP secondary.
- **Pass:**
  - hand-check COFORGE: reward 1989.70 − 1803.40 = 186.30; R = 186.30 / 45.30 = 4.11;
  - no label collisions (`tools/test_chart_annot.cjs` green);
  - withheld plans show their reason in the ENTRY cell without overflowing.

### Step 6: Theme drawer (§5.17, owner-approved)
- **References:** `screens/04_theme_drawer.png`, `04b_Theme_drawer_full.png`, `04b_inset_LOW_SAMPLE.png`, `styleguide/19_14_waffle.png`, `19_18_rank_bump.png`, `19_19_slope_chart.png`, `19_20_member_dot_strip.png`, `19_23_month_heat_ring.png`.
- **Files:** a new drawer module (reuse the stock-drawer frame), the card-flag click handler in `ui/js/app.js`.
- **Do:**
  - Click the card flag or press Enter to open it; chip clicks keep opening the stock drawer; Esc closes; a member click opens the stock drawer with `‹ Theme` back navigation.
  - Sections:
    - strength bars 1D/5D/20D/63D;
    - rank bump chart;
    - parent-sector RRG mini tail;
    - participation waffles + adv/dec;
    - member dot strip;
    - turnover/rVol bars;
    - setup-family stacked bar;
    - leaders/laggards slope chart;
    - state age;
    - **seasonality heat-ring** (Lab row 83, shadow);
    - PIN-15-002 checklist.
  - Stamp shadow items. LOW_SAMPLE shows `n/a`.
- **Pass:** hand-recompute 3 themes (large, low-sample, young-IPO-heavy); member counts equal the card counts; keyboard/Esc works.

### Step 7: Flow (protected: re-skin the existing renderer, do NOT rewrite it)
- **References:** `screens/06_Flow.png`, `06b_Flow_play_comet.png`, and the **pre-wave real render** `design/archive/audit_signal_orch2_20260927/E_flow.png`.
- **File:** `ui/js/breadth_flow.js` (paint styles only).
- **Do:**
  - newsprint ground and faint column rules;
  - violins in paper-grey, dots on the up/down ramp with a 1px ink outline (light);
  - ink column flags;
  - mono footers;
  - blue selection ring;
  - the newsprint tooltip.
  - Keep every element: violins, turnover-sized dots, clamp edge stacks, brush, lens, Play trails, shortlist, footers, null tray.
- **Pass:** a side-by-side with `E_flow.png` shows **no dropped element**; the point count equals the baseline.

### Step 8: Map (treemap)
- **Reference:** `screens/05_Map.png`, `effects/e02*` (zoom + colour-wave), pre-wave `E_market.png`.
- **File:** `ui/js/heatmap.js`.
- **Do:**
  - ink sector flag strips;
  - diverging ramp with per-tile label contrast;
  - blue selection outline + offset;
  - legend strip;
  - breadcrumb pills;
  - keep the zoom and the window wave.
- **Pass:** tile hit-testing is correct; no label under 11px (hide instead of shrinking).

### Step 9: Breadth (keep the instruments and their order; re-skin)
- **References:** `screens/07_Breadth.png`, **`07b_Breadth_instruments.png`**, `07c_Breadth_night.png`, `styleguide/19_03`–`19_11`, `19_13`, `19_14`, pre-wave `E_breadth_full.png`.
- **File:** `ui/js/breadth_command.js` (the `injectV2Styles` block for CSS).
- **Do:**
  - an ink flag header per instrument;
  - the MBI table (NH/NL shows "95 / 83", n/a with a tooltip when history is short);
  - every instrument re-skinned: heartbeat + regime bands, net gauge, A/D river, ridgelines, NH−NL bars, thrust lamps, both dials, McClellan, regime timeline;
  - add the MBI bullets + participation waffles;
  - labels ≥ 11px.
- **Open owner decision D6:** band opacity 10% (add-on) vs 6% (locked tests). Don't change the tests to pass.
- **Pass:** the 07b PNG layout is matched with **real** data; the breadth tests stay green.

### Step 10: Setups / New listings
- **References:** `screens/08_Setups.png`, `08b_Setups_minicandles.png`, `styleguide/11_tables.png`.
- **Do:**
  - the table system (ink header, hairline rows, right-aligned mono numbers);
  - **thick mini-candles** per row with shaded trigger/stop bands (reuse the existing mini-candle painter);
  - an identifier column (§6.3);
  - status stamps from the real decision states (no new "Ready" semantics);
  - SME/mainboard separation;
  - a "Lab setups" tab with shadow stamps.

### Step 11: Record
- **References:** `screens/09_Record.png`, `styleguide/19_21_outcome_beeswarm.png`.
- **Do:**
  - outcome KPIs;
  - an **outcome beeswarm** (each past call by R);
  - a calendar rail of days;
  - per-family small multiples;
  - a stale banner when `session_end < DATA.session`;
  - developer internals only behind a "Technical details" disclosure;
  - **no equity curve** until an edge exists.

### Step 12: RRG
- **References:** `screens/10_RRG.png`, `10b_RRG_multiples.png`, `21_motion_rrg_comet.png`, `effects/e07*`.
- **Do:** tinted quadrant fields labelled inside, tails with heading arrows, blue selection, the multiples toggle, Play comet tails.

### Step 13: Matrix / Themes / Health / Settings / Ctrl-K / mobile
- **References:** `screens/11_Matrix.png`, `12_Health.png` (freshness timeline), `13_Settings.png`, `14_CtrlK.png`, `17_Mobile_TODAY.png`, `styleguide/19_22_freshness_timeline.png`.

### Step 14: Night Edition pass
- **References:** `15_TODAY_night.png`, `16_Drawer_night.png`, `07c_Breadth_night.png`, `styleguide/18_night_edition.png`.
- **Pass:** a measured contrast table for every text pair (≥ 4.5:1). Card flags in Night = newsprint bars with black text.

### Step 15: Effects layer (spec §6.2 "Effects layer")
- **References:** `newsprint_effects.html` + `effects/e02…e12.webm` + stills, `screens/19–22_motion_*.png`, `styleguide/17_motion.png` (chrome only).
- **Owner approval needed first** for vendoring GSAP 3 + Flip (~80 KB) and d3 modules (inline, offline rule). Without it, implement with the Web Animations API + the existing `motion.js`.
- **Do (in this order):**
  1. card FLIP re-rank on a window change (numbers final at frame 1);
  2. chip → drawer shared-element morph;
  3. staggered fills (bullets, waffles, calendar);
  4. line/area draw-in with a leading dot (heartbeat);
  5. treemap zoom + colour wave;
  6. RRG/Flow Play comet trails;
  7. cross-highlight bus (`vz.highlight` in `ui/js/viz.js`);
  8. halftone texture option;
  9. ticker tape (pauses offscreen).
- Reduced motion = instant; pause effects offscreen and on hidden tabs; measure frame time at ~2,500 dots/tiles (target < 16 ms per frame; chunk simulations across `requestAnimationFrame`).

---

## 3. Verification per step (copy this into each report)
1. `node --check` on every touched JS file; `node tools/test_levels.cjs` (96/96), `node tools/test_chart_annot.cjs`, `node tools/breadth_command_test.cjs`, `python tools/desk_v2_gate.py` (it is hard-coded to the canonical file: run it on the preview or mark it "not run on preview").
2. The build; `desk_audit` exits 0; zero console errors; zero remote requests.
3. Screenshots at 1600×1000 (+ 390×844 for TODAY) of the step's screens, **next to the reference PNG and the baseline**. List every visible difference and whether it's intended.
4. For numbers: 3 hand-checked values per screen against the decoded payload.
5. Report: files + line ranges, before/after PNG paths, test counts, the open owner questions. Mark it READY FOR OWNER. **The owner closes it.**

---

## 4. Pending screens: NOT rendered (the owner paused rendering); build them from these specs

For each, first make a static preview in `design/previews/` (1600×1000, newsprint tokens, real data or stamped dummy data), get the owner's look approval, then implement.

### 4.1 Identifier glyph panel (consolidated spec §6.3)
Not rendered (the agent was stopped before output). Spec is complete in §6.3. Style-guide section "20 · IDENTIFIERS" showing:
- `IPO`, `IPO·12`, `IPO SME` (outline), unverified `IPO` (muted);
- `E`, `E·3`;
- `EP` (filled), `EP·E`;
- `■`, `·`;
- on chip / table ID column / drawer header / Moves row / `?` legend popover, light + dark.

### 4.2 Lab screen (spec §6.4), artboards 18a–18g
Not rendered. Build per §6.4:
- 18a overview: NOT-SAFE banner, promotion-ladder funnel, queue board of 82 rows from `design/lab/queue.json`;
- 18b cell-study result: forest plot with 90% CI, BH/Holm markers, era bars, n bars;
- 18c policy compare: R violins per policy + a dot matrix; ILLUSTRATIVE until run;
- 18d overlay compare: equity in R + underwater + skipped ticks; ILLUSTRATIVE;
- 18e edge-table heatmap: family × regime × style from `REPORT_EDGE_TABLE_V4` net-R KEEP rows, others unknown;
- 18f shadow feature gallery;
- 18g ledger timeline from `design/lab/ledger.jsonl`.
- Real data sources: `design/lab/queue.json`, `design/lab/ledger.jsonl`, `design/lab/results/row_01.md`, `row_29.md` (PROVISIONAL / VOID FOR DECISIONS).

### 4.3 New views requested by the owner on 2026-09-30 (screenshots shared: a leaders-since-correction table, a Momentum-100 table, a seasonality calendar grid)
The owner's words: "why can't the cards be visualized better with graphics rather than raw text? the entry/exit etc is also so bland? … some more views that are helpful..especially for sectors (seasonality)". **Render these as graphics-first views, not the plain tables in the owner's reference screenshots.**

- **(a) Post-correction leaders** (Explore → Leaders):
  - pick a down-day (a dropdown of recent index down-days; the universe is Nifty 500 / Midcap 150 / Smallcap 250 / Microcap 250 / All NSE);
  - rank by % move since the down-day close, benchmarked against its own index;
  - **visual:** a slope/bump chart of the top 20 from the fall day → today, plus a bar chart of "since fall" vs index;
  - the table is secondary (sortable; columns: fall-day %, vs N50/N500 (fall), since fall, vs index (since), 1D/1W/1M/3M/6M/1Y, RS ST/LT, ADR%, turnover, RVOL, Mansfield RS; F&O tag).
  - Data: bhavcopy closes + index closes (check that the index series exists in the payload; if not, it's a builder addition).
  - Label: `observed · not validated`.
- **(b) Momentum 100 (vol-adjusted):**
  - the top 100 by risk-adjusted momentum (12-1-month return ÷ volatility), inverse-vol weighted, gated for liquidity, no circuit or pump names, confirmed by Stage 2 + Minervini ≥ 6;
  - **visual:** a scatter of 12-1 momentum vs volatility, dots sized by ADV, coloured by stage, the top-100 frontier highlighted; plus a stage-mix bar;
  - the table is secondary (RAM, 12-1 mom, 1Y, vol, beta, RS, RS-ST, RS-LT, stage, Mansfield RS, Minervini score, ADV).
  - This is a **new Lab/feature row** (risk-adjusted momentum); add it to `design/lab/queue.json` as row 84 before building. Descriptive until validated.
- **(c) Seasonality** (extends Lab row 83; theme-drawer ring + a full Explore view):
  - scope Index / **Sector** / Sub-industry (per-stock seasonality is NOT adopted: spec §8 reason 1; if the owner insists, show it only with a strong "single series, noise" warning);
  - calendar vs financial year;
  - **visual:**
    - the calendar grid heatmap, years × months (like the owner's screenshot), with **row sparkline totals**;
    - a **month radial ring** of avg / median / % positive years;
    - a **sector × month heatmap** (sectors as rows) with dispersion hatching when years < 10 or spread is high;
    - a "this month" recommender strip listing sectors whose current-month history is strongest, **with year count and hit rate, stamped `observed history · not a forecast`**;
  - multiplicity note: 2,256 cells → BH before any decision use (spec §8 row 83).
- **(d) Swing Data metrics** (TradingView "Swing Data — ADR, RVol, PVol, Float, Avg Vol", https://www.tradingview.com/script/uloAa2EI-Swing-Data-ADR-RVol-PVol-Float-Avg-Vol/):
  - the capture into `indicators/17_swing_data/` was **aborted** (not saved); re-fetch with the headless grabber (copy `scratchpad/tvgrab.cjs`, change OUT + URL) and catalogue it in `indicators/README.md`;
  - candidate fields from the title: ADR %, RVol (relative volume), PVol (confirm the definition from the source), float (needs a shareholding/free-float source; NSE bhavcopy has none, so it's a data gap), average volume;
  - **visual:** a compact "swing data" strip in the stock drawer header (ADR% gauge, RVol bar vs 1.0, avg-volume bar), not text.

### 4.4 "Cards and entry/exit are bland": what to change
The owner, with the drawer screenshot: "why can't the cards be visualized better with graphics rather than raw text? the entry/exit etc is also so bland?"
- **Decision ticket (drawer PLAN):** keep the 2×2, but lead with graphics:
  - ENTRY = a price ladder glyph showing the close → trigger distance in ADR units (a short thick bar with a ▼ close marker);
  - STOP = the % distance as a red bar scaled to ADR (e.g. "4.7% = 1.6 ADR");
  - SIZE = shares × price as a bar against the capital-at-risk budget (₹ risk / ₹ budget), with a 0-shares state for withheld plans;
  - EXIT = a 3-step exit ladder (⅓ at +1R → breakeven → trail 10-day) drawn on the risk/reward bar as tick marks.
- **Withheld plans:** the ENTRY cell becomes a compact "gate failed" graphic (the close-location bar showing the close at 28% of the day's range vs the 55% requirement), with the sentence below in small text. Today it's a wall of bold mono text.
- **Theme card:**
  - the median numeral stays;
  - the meta stack becomes 3 mini bars (breadth %, rVol vs 1.0, RS pp vs 0);
  - the reactor score becomes a small gauge.
- All of these are pure display. Values come from the existing fields (`clRange`, ADR, `computeLevels`, `planFor`).
- Add these to the pending style-guide sections 21 "Decision ticket graphics" and 22 "Card meta mini-bars" before implementing.

---

## 5. Open owner decisions that block steps (don't guess)
| # | Decision | Blocks |
|---|---|---|
| O1 | Rail overflow: owner chose Moves / Plans tabs on 2026-09-30; layout-only implementation, preserve all current data and interactions. | Step 4 — authorized |
| O2 | Vendor GSAP + Flip and d3 modules inline (~200 KB)? | Step 15 (else WAAPI-only) |
| O3 | Regime band opacity 10% vs 6% (tests) | Step 9 |
| O4 | Per-stock seasonality: exclude (spec), or show with a warning? | §4.3(c) |
| O5 | Free-float data source for Swing Data | §4.3(d) |
| O6 | Look approval of the §4 previews before implementation | §4 |

Risks:
- Line numbers drift because other tools are editing `app.js`/`today.js`; always grep.
- Effects E01 is broken, so use the real Flow renderer instead.
- Extras panels are dummy data, so wire them to real fields.
- The rail Moves/Plans tabs are owner-authorized; preserve data-el identities, accessible keyboard behavior, existing ranking, and all current calculations.
- Nothing here changes trading logic. Any number that disagrees with `planFor()` is a bug in the mockup, not the product.

## 6. State note for the implementer (2026-09-30)
- A product chip/card fix agent (2026-09-28) was interrupted twice and then stopped. It may have left **partial edits** in `chip()` (`ui/js/app.js`), `sparklineSvg` (`ui/js/today.js`) and the chip rules in `ui/css/hero.css`. Both JS files pass `node --check` (verified 2026-09-30), but **read those regions first**, finish or revert them consciously, and never assume they're complete. Its intended preview `market_map_preview_chipfix.html` was never built.
- Files were last modified on 2026-09-29 (`app.js` 15:56, `hero.css` 15:55, `today.js` 12:32), possibly by another tool. Check `git diff` and the task ledger before editing.
- The effects page (`newsprint_effects.html`) may contain a half-rewritten `buildE01`. Treat E01 as broken; E02–E12 were recorded before the interruption.

## 7. Review of the sequential run (2026-09-30), open defects for the implementer
Built `market_map_preview_chipfix.html` (session 2026-09-29); shots in `design/previews/chipfix/`. Done: the 5-day persistence strip, small 11px glyphs (1,304 chips: EP 8 · IPO 88 · E 3 · ■ 610, max 2 per chip), boxless card hero, `?` legend, thick-column plan chart, the risk/reward bar (AARTIPHARM −₹2983 · 1R / +₹5394 · 1.8R; the FCL no-target hatch), MBI bullets and participation waffles in the rail. Orchestrator review found:
1. **Clipped tickers:** chip ticker text is cut at the top (MOLBIO reads "MOLBTO", SYMBIOTEC reads "SYMBTOTEC", OMSMEDT…). This is a line-height/padding/overflow clip on the ticker row in `hero.css` chip rules (~L1425–1640). Fix: give the ticker row line-height ≥ 1.25 and don't clip the glyph row.
2. **Duplicated ₹ in the decision ticket:** SIZE reads "23 shares · ₹ ₹20.6k · risk ₹ ₹3.0k". The currency symbol is prefixed twice (the formatter already adds ₹). Fix at the drawer SIZE builder in `app.js`.
3. **The ticket is still a wall of bold text** (ENTRY "E3 limit entry — ₹894.70", STOP "₹765.00 (structure low) · 14.5%"). Apply §4.4: graphic ENTRY/STOP/SIZE/EXIT. The close-location and ATR-extension mini bars already added above the ticket are the right direction.
4. **Raw codes as tags in the Moves strip:** `T2T`, `COLLAR_2PCT`, `CIRCUIT_2PCT`, `FORMATION`, `DEVELOPING` are developer enums shown as boxed tags (the owner's complaint about "clunky tags"). Map them to plain words in one small warn line ("T2T · 2% circuit") or glyphs, with a tooltip; no boxed enum strings.
5. **Unexplained dashed chip borders** (green/red dashed = coiled / oversold Swing-Z). Either explain them in the `?` legend or replace them with a glyph; dashed boxes read as clutter.
6. **Unlabelled burst chip `17/128 · 3X`** on the card: label it ("burst 17/128 · thrust 3") or show it as a burst-share mini bar.
7. **Uneven card heights leave blank space** (a card with 8 chips gets the same height as one with 12). Use `align-items:start` on the grid, or masonry-style packing.
8. **COFORGE could not be re-verified:** the 09-29 build withholds it. The hand-check pattern holds on AARTIPHARM (reward/risk from `lv.rr`). Re-verify on any row with a plan.
9. **Build note:** the agent reports that `--file sec_bhavdata_full_25092026.csv --no-history` produced only 2 stocks on 2026-09-30; the data tree has changed. Use the latest session without `--file` for previews, and record the session.
10. **Lab:** row 1's KEEP (a harness self-check) is shown in green. Until engine gate G2 closes, render every pre-fix verdict as muted "PROVISIONAL KEEP" so it can't be read as an edge.

## 8. IPO / EP / Live / LLM references (added 2026-10-04)
Specs: `DATA_NEEDED_GRAPHIC_2026-10-04.md` (data-needed graphic + IPO/EP changes), `LIVE_AND_LLM_VISUAL_DESIGN_2026-10-04.md` (live-data visuals, placement, states; LLM form, panel, states, limits). Facts: `TECHNICAL_SPEC_CURRENT_AND_FUTURE_2026-10-04.md`.
Renders (design/previews/): `newsprint_ipo_lab.html` -> screens/22a-22d (+_night); `newsprint_ep_lab.html` -> 23a-23d (+_night); `newsprint_live_llm.html` -> 24a Live stock facet (+_night), 24b Watchlist, 24c Masthead FEED + Health, 25a Assistant states (+_night), 25b Screener draft rule, 25c EP catalyst annotation, 25d Lab explain. CSS: `newsprint_needed.css` (sm-needed*), `newsprint_live.css`.
Rules: every live sample, provider, model id, token/spend figure and generated sentence in those renders is a DESIGN DUMMY; wire real fields, never copy values. Only the frozen COFORGE plan is real. IPO map values are real (session 2026-10-01 saved payload). Provider/LLM are disabled by default; the EOD tool must work without them.
Build order after the 15 steps: (16) data-needed component; (17) IPO position scatter + stock detail; (18) EP timeline strips + detail; (19) Observation facet + Watchlist + FEED cell (needs an admitted provider; behind the disabled flag until then); (20) assistant panel (Explain) + Screener draft + EP annotation (needs an admitted model; deterministic validator first).

## 9. Correction found during the Analyst render review (2026-10-04)
- **Unit mismatch in the risk/reward bar mockups (03_stock_drawer, 16_Drawer_night, and my Step 5 wording):** the red segment shows total risk (`-₹906`, 20 shares x 45.30) but the green segment shows `+₹186`, which is the reward **per share** (1989.70 - 1803.40 = 186.30). Both segments must use the same unit. For COFORGE the total reward is 20 x 186.30 = **₹3,726** (= 4.1 x ₹906). Label the bar `-₹906 · 1R` / `+₹3,726 · 4.1R`, or show both segments per share (`-₹45.30` / `+₹186.30`). In the product, read both from the same `computeLevels()` fields (`riskRupees` and the matching reward-in-rupees), never mix per-share and total.
- The Analyst renders (26a-26g) already avoid the mix by labelling the green segment `+4.1R to target`.
- Analyst design: `design/LLM_ANALYST_DESIGN_2026-10-04.md`; renders `newsprint_analyst.html` -> screens/26a-26g (+_night for 26a, 26e).

### Exact-unit clarification / graph integration — DEC086

The §9 parenthetical uses a rounded4.1R label, not an exact equality: 4.1×906=3714.6, while exact total reward is3726 and the exact ratio is3726/906. Use unrounded ratio for geometry and rounded display only. S45 corrects03/16 and all corresponding product bars; never preserve their mixed-unit label as a fidelity requirement. New designs are executable as S60–S73; see BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md. Provider/model-off stub paths can be implemented before admission; no real calls until contract gates pass.

### Owner repeated clarity/fidelity bar — 2026-10-04

The owner reports visual clutter, advanced prose and missed preview fidelity in market_map_2026-10-01.html. Enforce the existing bar on the complete visible reading path after all feature additions; tooltip coverage is not plain-language acceptance. Keep preview visual anatomy but apply short direct STE-based default copy, first-use technical definitions, explicit details and exact numerical meaning. Preserve safety/input transparency, Cards/Flow and all five Moves/two tabs. See AUDIT_MARKET_MAP_2026-10-01_VISUAL_COPY_2026-10-04.md for current static defects and saved-image findings. Current fresh visual review remains incomplete because file navigation is blocked; do not claim acceptance from these saved images.
