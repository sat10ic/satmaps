# SatMaps — DESK V2: rebuild for a busy professional (subtract, then fix)

Author: Claude Opus 5.5 · Date: 2026-09-26 · Attribution-ID: `attr-satmaps-desk-v2-20260926-001`
**Supersedes** master spec §5 (the 4-screen Desk) and every Desk-facing section of the annexes (uplift Parts A/K layouts, hero-map placement, Focus card layout). Engine and Lab sections of the master stay valid.
**Audience:** the coding agent. **This spec is mostly deletions.** Read §0 and §8 first.

---

## 0. Verdict (owner's words, 2026-09-26: "each screen is a visual and info overload mess… not helpful… so buggy")

The owner is right. Evidence: screenshots at 1600×1000 of `market_map_2026-09-25.html` (built 2026-09-26 09:27):

| Screen | What a busy person sees |
|---|---|
| Words → Tonight | ~3,450px of page: 3 Focus cards (~480px each) → a full heatmap → a breadth sparkline → 3 dense paragraphs ("241 coiled at RMV ≤ 15 · 288 pocket pivots") → a new-listings block with developer text ("Nifty 50 unavailable — the NIFTY 50 close series is not loaded by this build — vsNiftyPct is null…") |
| Words → Stock Story (step 3) | opens on **BHAGERIA**, a name **not** in tonight's plan (the plan is DIVGIITTS / SUNDRMFAST / COFORGE). The page says `extended · 4.0 ADR above the trigger — wait`, yet shows ENTRY / STOP / TARGET boxes. The target ₹455.1 is printed **4 times** (right column, the line below, the big chart, the target box) and trigger/stop twice. `Historical evidence… 56.1% win rate` uses a different statistic from every other surface. *(Corrected 2026-09-26: an earlier line said this step was identical to Tonight; that came from Claude's test selector, not the tool.)* |
| Words → Watchlist (step 4) | a **third** card design; "nothing saved yet, showing the first 6 of tonight's shortlist"; records ending **2026-09-22**; `chop score not computed` on every card; the target printed twice |
| Words → Map (step 2) | a good treemap, under the **wrong caption** "Answers: what is worth trading tonight — one card per name, with its plan, size and reasons" |
| Numbers → radar | the Focus Zone, then new listings, then an unreadable ladder and strength map, then **231 "Ready" rows, each with a fully expanded card under it** (the page is > 5,000px) |
| Numbers → breadth | 10 instruments: a heartbeat with no date axis; an XP dial; a **regime "clock" with no start, direction or dates**; McClellan; an A/D river; ridgelines (the 200DMA line only covers the last few weeks); thrust lamps that never light; a **ratio dial whose needles sit at 0 on a 0–24.5 scale** while the values are 2.16 / 1.25; a **net-breadth gauge whose needle points straight down**; NH−NL; big empty areas |

**Why it happened** (process, not just code):
1. **Every spec added blocks; none removed any.** The master spec's Desk/Lab split was written but never implemented, so new things were layered on top of old ones.
2. **No wireframe per screen.** Specs described components, not *the screen*. The owner's standing rule (build to the ASCII wireframe, element for element) was not applied to the Desk.
3. **"Explain everything" leaked into the UI:** honesty notes, data caveats and developer reasons became visible text on the main screens.
4. **Defaults were maximal:** cards expanded by default, all views reachable from the daily path, 3 card designs alive at once.
5. **Checks measured presence, not usefulness:** fixtures passed, yet dials were broken and captions wrong.

---

## 1. Design principles (binding for Desk V2)
1. **One daily screen answers four questions in 30 seconds:** *Is the market OK? What do I buy tomorrow? What do I do with what I own? Is it working?*
2. **It fits one viewport at 1600×1000 with no scroll.** Everything else is one click away (a drawer or Explore).
3. **Sentences before charts; tables before dials.** A dial is allowed only if it has a scale, a value and a threshold legend, and beats a number in a sentence. None of today's dials qualify.
4. **One card design.** A plan row (one line) that opens one drawer. Nothing else shows a stock.
5. **Nothing "not computed" is shown.** If a value is missing, the element is hidden and the reason goes to the Explore data-health page, not the main screen.
6. **No developer text on the Desk:** no field names, no build caveats, no "snapshot owner-supplied", no "n=2,926" asides.
7. **Words / Numbers changes wording only, never layout.**

---

## 2. New structure
| Destination | Purpose | How reached |
|---|---|---|
| **TODAY** | the only daily screen (§3) | default landing, both modes |
| **Drawer** | one stock: chart + why + plan | click any plan / position row |
| **EXPLORE ▾** | everything else, each page self-contained: Map · Breadth (§5) · Themes · All setups · Track record · Flow · RRG · Matrix · Data health | a menu in the header |

**Removed:** the 4-step Beginner stepper; the Pro view-button bar; the window buttons (today/3D/…/6M) on the daily path (they move to the Map page only); the old Setups/radar page as a daily destination.

---

## 3. TODAY — wireframe (the done-test is screenshot vs this, element for element)

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│ SatMaps   Thu 25 Sep · data to 25 Sep ✓                          [Words | Numbers]  Explore ▾  ⚙ │  48px
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│ MARKET   ● RED DAY (warning)  ·  Health 2 of 6 green  ·  BEAR since 24 Sep                       │
│ What it means for tomorrow: small size, at most 3 new trades, buy only retests (E3).  [why ▸]   │  88px
│ Last 20 days  ▮▮▮▮▯▯▯▮▮▮▮▮▯▯▯▯▯▮▮▮  (green / white / red day colours; hover = date + score)      │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│ TOMORROW'S PLAN · 3 names                                                    [Copy all alerts]  │
│ DIVGIITTS   EP · RS 94   ─╱╲╱─   Buy retest ₹1,159.70 · stop ₹1,105.00 · 32 sh · risk ₹1,750   ▸ │
│ SUNDRMFAST  EP · RS 87   ─╱─╲─   Buy retest ₹1,190.30 · stop ₹1,166.00 · 31 sh · risk ₹753     ▸ │  3–8 rows
│ COFORGE     EP · RS 84   ─╲╱─╱   Buy retest ₹1,803.40 · stop ₹1,758.10 · 20 sh · risk ₹906     ▸ │  × 44px
│ (empty state: "Nothing worth buying tomorrow. That's a normal answer in a BEAR market.")        │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│ MY POSITIONS · 2 open · risk 2.8% of 8% cap                                        [+ Log trade] │
│ ABCLTD   +1.2R · day 4   → Move stop to breakeven ₹412.00                                [Done] ▸ │  0–6 rows
│ XYZLTD   −0.3R · day 2   → Hold, nothing to do                                                  ▸ │  × 40px
│ (none: "No open positions. Log a trade from any plan row.")                                     │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│ HOW IT'S GOING   Yesterday's plans +0.6% vs market +0.7% · Plan record: too early (8 names)  ▸  │  40px
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

**Element manifest (exhaustive; anything else visible on TODAY fails the build):**

| id | Element | Content rule |
|---|---|---|
| T0 | header | app name · weekday + date · `data to <session> ✓` (✗ + "2 sessions behind" in `--caution` when stale) · mode toggle · Explore menu · settings |
| T1 | market line 1 | MBI day colour word (§4) · `Health n of 6 green` · regime + since-date (plain date, no "1 sessions") |
| T2 | market line 2 | ONE sentence from a fixed lookup (§4.4) of day colour × regime → size / max new trades / entry style |
| T3 | day-colour ribbon | 20 cells, oldest left, newest right; hover shows date, colour, score |
| T4 | `why ▸` | opens a small popover: the 6-column health table for today (§4.1). Nothing else |
| P0 | plan header | `TOMORROW'S PLAN · n names` + Copy all alerts |
| P1…P8 | plan rows | symbol · house family short (EP / Breakout / Pullback / IPO) · RS (Numbers) or `top 6%` (Words) · 40×16 sparkline (20 closes) · **one plan sentence** (style verb + trigger · stop · shares · ₹ risk) · ▸ |
| M0 | positions header | count · open risk vs cap · `+ Log trade` |
| M1…M6 | position rows | symbol · open R · day N · **the next action** (master §5.3 rules) · [Done] when the action is a user task · ▸ |
| R1 | how it's going | yesterday's plans vs market · plan record (`too early (n)` until n ≥ 30) · ▸ opens Explore → Track record |

**Budgets (checked by the audit script):** page height ≤ 1000px; visible numbers ≤ 45; no paragraph longer than 2 lines; 0 developer strings (regex list in §8.3); font ≥ 12px except the ribbon's hover.

---

## 4. Market health = the MBI system (replaces the breadth instruments on TODAY)
Source: `manas_os/design/knowledge/SG_MBI_DIGEST.md` (Stocksgeeks MBI).

### 4.1 The six columns (per session)
| Column | Formula | GREEN | WHITE | RED |
|---|---|---|---|---|
| 10-DMA ratio | count above 10DMA ÷ count below × 100 | > 75 | 50–75 | < 50 |
| 20-DMA ratio | count above 20DMA ÷ count below × 100 | > 75 | 50–75 | < 50 |
| 50-DMA ratio | count above 50DMA ÷ count below × 100 | ≥ 85 | 60–85 | < 60 |
| 200-DMA ratio | count above 200DMA ÷ count below × 100 | ≥ 85 | 60–85 | < 60 |
| 52-week highs vs lows | NH count vs NL count | NH ≥ 2 × NL | between | NL > NH |
| 4.5R | count up ≥ 4.5% ÷ count down ≥ 4.5% × 100 | 200–400 (**ORANGE** > 400, counts as green) | 50–200 | < 50 |

`Assumption:` the digest gives thresholds for the 20-DMA, 50-DMA and 4.5R columns, and "red when NL > NH" for highs/lows. The 10-DMA (as 20) and 200-DMA (as 50) thresholds and "NH ≥ 2×NL = green" are Claude's fill-ins; the owner confirms.

**Data:** the payload has % above 10/20/50/200 DMA (ratio = p / (100 − p) × 100), new highs / lows, and 4% up/down counts. **Fix:** compute 4.5% counts (not 4%) for this column.

### 4.2 Day colour
- Each column scores −1 (red) / 0 (white) / +1 (green or orange).
- Sum ≥ +3 → **GREEN**; ≤ −3 → **RED**; otherwise **the previous day's colour carries forward**, shown as `WHITE (still green)` / `WHITE (still red)`.
- **Warning day** = 3 or more columns red, whatever the day colour; shown as `(warning)`.

### 4.3 The ribbon
The 20 most recent day colours, oldest on the left. A flip day is marked with a thin black border. It replaces the regime clock.

### 4.4 Guidance sentence (fixed table; not validated; labelled in the `why` popover)
| Day colour | Regime | Sentence |
|---|---|---|
| GREEN | BULL / CHOP | `Normal size, up to 5 new trades, buy the break (E1) or a strong close (E2).` |
| GREEN | BEAR | `Early green in a bear market: half size, up to 3 new trades, strong close (E2).` |
| WHITE (still green) | any | `Hold course: normal size, no chasing.` |
| WHITE (still red) | any | `Stay light: small size, retests only (E3).` |
| RED or warning | any | `Small size, at most 3 new trades, buy only retests (E3). Or stay out.` |

It is replaced by the edge table's verdicts once they exist (master §4.6).

---

## 5. EXPLORE → Breadth page (rebuild; not on the daily path)
Top to bottom, every chart with a **date x-axis, a y-axis with units, threshold bands and a one-line meaning**:
1. **MBI table**, last 20 sessions × 6 columns, coloured cells + a day-colour column + a warning column (a table traders already know).
2. **% above 50DMA and % above 200DMA** (two lines, one chart, 253 sessions), with the NIFTY 50 close as a thin grey line on a right axis once index closes are loaded (master §4.1).
3. **XP line**, 253 sessions, with band shading (LOW < 15 · BUILDING < 40 · STRONG < 100 · EXTREME).
4. **Stockbee 5-day / 10-day ratio** (two lines) with a 1.0 reference.
5. **NH − NL bars + the Fosback High-Low Logic index** (10-day mean of min(NH%, NL%)). New, from the Market Breadth V2 spec.
6. **McClellan (RANA)**: keep; add the date axis.
7. **Sector participation strip**: keep; add a date axis and full sector names (tooltip for long ones).
8. **Regime timeline**: a horizontal strip, dates underneath, BULL / CHOP / BEAR coloured. **Replaces the clock.**

Also from the Market Breadth V2 spec (`MARKET_BREADTH_V2_REVERSE.md` §1). Each needs a builder count; add in this order, each as one line chart:
- volatility ratio (stocks with range > 5% ÷ range < 3%);
- close-in-upper-half ratio;
- breakout successes vs failures;
- 52-week distance buckets (a stacked bar);
- the cumulative A-D line.

**Deleted from breadth:** the XP dial, the regime clock, the A/D river, the thrust-lamp grid + ratio dial, the net-breadth gauge, the participation ridgelines (replaced by chart 2), and the duplicate "pin pin" label.

---

## 6. The drawer (one stock; the only detailed view)
Width 520px, right side. Top to bottom:
1. **Header:** symbol · price · day change · house family · RS · `in plan since 23 Sep (+1.2%)`.
2. **Chart:** 120 bars, 10/20 EMA, trigger/stop/target lines. At most 4 annotations (C7 defaults: tight, breakout; plus the structure label). The R-ladder rail.
3. **WHY** (max 3 bullets): the setup in words · the catalyst (e.g. `Excellent results: EPS +183%, reaction +10.4%, 31 sessions ago`) · the structure (`quiet 3 days above the 20-day average`).
4. **PLAN** (4 lines): `Entry: E3 retest — limit ₹1,159.70, valid till 30 Sep` · `Stop: ₹1,105.00 (earnings-day low) · 4.7%` · `Size: 32 shares · ₹37,110 · risk ₹1,750` · `Exit: ⅓ at +1R · breakeven after a close above +1R · trail the 10-day average`.
5. **Alerts:** 3 short lines + Copy.
6. **Drop if:** one line.
7. **Actions:** Log trade · Watch · Skip.

**Nothing else.** Everything else about the stock moves to `Details ▾` at the bottom (collapsed): Q-score, stop room, liquidity, theme rank, model shadow chips.

---

## 7. Kill list (delete; the audit greps confirm 0)
| # | Where | Delete |
|---|---|---|
| K1 | Tonight / Words step 1 | the heatmap block, the breadth sparkline, the 3 breadth paragraphs, the new-listings block (moves to Explore → All setups as a tab), `Open the Map — step 2` button |
| K2 | new listings (anywhere on the Desk) | `Nifty 50 unavailable…`, `NSE-format snapshot (owner-supplied)…`, `Ready checks pending`, `what this means: names in their first 15 sessions…` |
| K3 | Focus cards | the whole large card (chart + 9 labelled rows) on the daily path → replaced by plan rows + drawer; `Next condition: the market gates stay clear into the open`; the run-on ALERTS sentence |
| K4 | radar / setups | default-expanded full cards under rows; the trigger ladder; the strength map; the heat bar; edge chips `no history for this setup type`; `1R … 2R … 3R … first overhead` row line; the duplicate target line; `L T B E` lights; `Q 34@100%` (moves to drawer Details) |
| K5 | every card | the `cleanliness ▯▯▯ — chop score not computed` meter (hidden until chop is computed) |
| K6 | Watchlist step 4 | the old card design and the `record ends 2026-09-22` / `on list 0 consecutive published sessions` lines. Watchlist = rows in Explore → All setups with a Watch filter |
| K7 | Map step 2 | the wrong caption `Answers: what is worth trading tonight…`; the floating `sector map · 1D` |
| K8 | breadth | as listed in §5 |
| K9 | pulse strip | the whole strip (its content moves into T0/T1); `BEAR 1 sessions`; `surv feed 2026-09-23 · 2 sessions behind the session · session 2026-09-25` → a data-health page item |
| K10 | navigation | the 4-step stepper; the Pro view-button bar; the window buttons on the daily path |
| K11 | copy everywhere | `worked` (use `hit`); `n=` asides on the Desk; field names in text (`vsNiftyPct`, `rmvR`, …) |

---

## 8. Process fixes (so this handoff doesn't fail like the last ones)

### 8.1 Manifest-enforced UI
Create `ui/desk_manifest.json` listing every allowed element id on TODAY and in the drawer (§3, §6). The audit script (`tools/desk_audit.cjs`) fails the build if:
- any **visible** element on TODAY has no `data-el` id from the manifest (a wrapper chain is allowed via `data-el-wrap`);
- page height > 1000px on TODAY;
- visible numbers > 45; a paragraph > 2 lines; any §8.3 developer string;
- any dead control (a click producing no DOM change and no navigation);
- any canvas blank, any label overlap, any text clipped, any font < 12px;
- any console error.

### 8.2 Delete before add
The first commit of this wave **only deletes** (K1–K11). `tools/desk_audit.cjs --kill-list` greps the built HTML for each killed string/class and must report 0 before any new element is added.

### 8.3 Developer-string ban (regex, case-insensitive, on visible text)
`vsNifty|null|NaN|undefined|not loaded|not computed|owner-supplied|snapshot|payload|n=\d|sessions behind the session|rmv|chop score|\bQ \d+@|record ends|consecutive published`

### 8.4 Review order
1. The agent's screenshots of TODAY (empty-state and 3-row variants), the drawer, and Explore → Breadth, each at 1600×1000, next to the §3/§5/§6 wireframes;
2. **Claude reviews against the wireframe before the owner sees anything;**
3. ⛔ the owner's gate, with quoted approval.

**Self-signing is not allowed for this wave** (master §10.1: a look-and-feel gate).

### 8.5 Freeze
No Lab feature reaches the Desk until Desk V2 passes. New work continues only in the Engine/Lab (simulator, data gates).

---

## 9. Build steps
| Step | Deliverable | Done when |
|---|---|---|
| D0 | session-integrity fix: the file named `market_map_2026-09-25.html` has a first `"session":"2026-09-24"` key (checked 2026-09-26). Fix the build so every session key equals the filename's session | `grep '"session"'` shows one value |
| D1 | **deletions K1–K11** | the kill-list grep = 0; the old screens still load without errors |
| D2 | MBI columns + day colour + ribbon (§4), builder + client, fixtures: one synthetic day per colour rule and a warning day | fixtures exact |
| D3 | TODAY (§3) + manifest + `desk_audit.cjs` | the audit passes all §8.1 checks |
| D4 | drawer (§6) | the audit passes on the drawer |
| D5 | Explore menu + Explore → Breadth rebuild (§5) | each chart has a date axis, units, bands, a meaning line; the audit passes on the page |
| D6 | Positions rows + Log trade (master §5.3 engine, 7 fixtures) wired into TODAY | fixtures exact; a logged trade appears as a row |
| D7 | ⛔ owner gate | quoted approval |

---

---

## Appendix A — automated audit evidence (2026-09-26, `market_map_2026-09-25.html`, 1600×1000)
Tool: a Playwright inventory + click-test per screen (Claude's scratch script; to become `tools/desk_audit.cjs`). **Caveat:** "not clickable" hits include elements covered by other layers or off-screen, so dead-control counts are noisy. Only the items marked **confirmed** were checked by eye.

| Screen | Page height | Visible words | Controls | Notes |
|---|---|---|---|---|
| Words → Tonight | 3,457px | 5,743 | 46 | dev string (confirmed); 3× `Next condition: the market gates stay clear into the open`; 3× the same exit sentence |
| Words → Map | 1,191px | 4,861 | 25 | wrong caption (confirmed) |
| Words → Stock Story | — | — | — | see §0 (confirmed by screenshot) |
| Words → Watchlist | 2,847px | 6,410 | 47 | 4× `catalyst: none filed (unverified volume/momentum surge)`; stale records (confirmed) |
| Numbers → radar | **9,849px** | **10,103** | 136 | 22× `no history for this setup type`. *(An earlier line reported 12 blank `Risk if stopped` templates; that was a false positive of the audit scraper, which skipped child elements. The values are present, `card.js:373`.)* |
| Numbers → breadth | 1,474px | 5,696 | 34 | broken ratio dial and net-breadth gauge (confirmed by screenshot); sector names overlap their `n=` labels |
| Numbers → track record | 1,251px | 8,504 | 169 | the `tr-agg-block` aggregate box renders **empty** |
| every screen | — | — | — | the closed drawer stays rendered **off-screen right with stale RELIANCE content** (its prev / next / copy / PNG / close / expand controls count as visible but can't be clicked); an empty `lux-chart-container` / `d-card` on every screen |
| every screen | — | — | — | 0 console errors; 0 fonts < 10.5px; header height OK (115–213px) except flow / RRG / matrix (≈ 479px to first content) |

**Rule for D1:** every row above that is not deleted by the kill list becomes a fix, re-checked by `desk_audit.cjs` with the same metrics. **Targets:** TODAY ≤ 1,000px and ≤ 45 numbers; no blank templates; no off-screen live content; no empty containers.

## Risks
- **Subtracting will feel like losing features.** Nothing computed is deleted from the Engine; it moves to Explore or the drawer's Details. Only *presentation* is removed from the daily path.
- **The MBI thresholds for the 10-DMA, 200-DMA and highs/lows columns are fill-ins** (§4.1); the owner should confirm them before D2.
- **The guidance sentences (§4.4) are rules of thumb until the edge table exists.** They are labelled `not validated` in the `why` popover.
- **A manifest test can be gamed** (tagging everything). Claude's wireframe review (§8.4) is the human-eye check on top.
