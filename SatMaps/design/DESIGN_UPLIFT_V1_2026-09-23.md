> **Status (2026-09-26): ACTIVE ANNEX (Part 0 moved to master §3).** Canonical plan: `SATMAPS_MASTER_SPEC_2026-09-26.md` (see its §9 index).

# SatMaps — design uplift V1 (every screen)

Author: Claude Opus 5.5 · Date: 2026-09-23 · Attribution-ID: `attr-satmaps-design-uplift-v1-20260923-003` (supersedes `-002`, which covered the setups screen only)
**Audience: the coding model (DeepSeek).** Read the WHOLE file before writing code. Part 0 is binding on every other part.
**Depends on:** `BUILD_GUIDE_V1_ADDENDUM_2026-09-23.md`, which must land first: fixes M1–M6 (plan maths), §3 (the Unidesk row) and §4 (landing, chrome, first-paint, amplitudes). Every number below assumes those fixes are in.
**Order of this file:** Part 0 rules → Part A setups screen → Part B breadth (incl. the XP fix) → Part C drawer and chart → Part D heatmap → Part E flow → Part F RRG → Part G track record → Part H watchlist → Part I new cross-screen ideas → Part K Focus Zone → Part J build order and gates.

---

## Part 0 — Rules that stop the last build's mistakes (binding)

The first build passed its own checks yet missed the owner's intent. Each rule below closes one failure seen on 2026-09-22.

| # | Rule | Failure it prevents |
|---|---|---|
| R1 | **Every number on screen has a named source field and a written formula in this file.** If a formula is not written here, stop and ask; never infer one. | "stop room" was filled with the price→trigger distance because the guide never defined it |
| R2 | **Read element ids from `ui/html/shell.html`; never guess.** Quote the id you used in the log. | — |
| R3 | **Null is never zero.** A missing input renders `—` plus a reason in words (e.g. `— no 20-day turnover`). Never `|| 0`, never a default number. | fabricated values |
| R4 | **Values never animate; only positions, sizes, opacity and colour timing do.** Numbers are final from the first frame. | interpolated fake values |
| R5 | **One implementation per formula.** Plan maths only in `levels.js` (`computeLevels`); new analytics maths each in ONE named function listed in this file. No surface re-derives it. | the Band-3 panel and chart had their own share maths |
| R6 | **Rebuild last.** `mtime(market_map_*.html)` must be newer than every file in `ui/` and `build_theme_matrix.py`; log both. | owner looked at a stale build |
| R7 | **Visibility test.** Every visual item ships a 5-second first-paint clip and one hover/interaction clip. The owner, not the numeric audit, judges "does it look different". | effects existed but nobody could see them |
| R8 | **Owner gates need the owner's quoted words** in the log (`owner_quote`). Silence ≠ approval. | Gate D had no logged approval |
| R9 | **Fixtures from live rows.** Each analytic gets at least one test case using a real symbol/session from the current payload, with the expected number computed by hand in the test file's comments. | fixtures that could not catch real bugs |
| R10 | **Overlap and overflow audits include every new label**, measured with `tools/visual_audit.cjs`. 0 overlaps, 0 clipped text. | `triggerstop` label collision, ratio-dial labels on top of each other |
| R11 | **Reduced motion** (`prefers-reduced-motion: reduce`) keeps every feature and removes every animation. | — |
| R12 | **Performance budget:** interaction median ≥ 55 fps, no long task > 50 ms, measured with `fpsProbe`. If missed, cut draw cost (skip glows, batch fills) before cutting features. | — |
| R13 | **Scope.** Build exactly what a Part says. Anything extra goes in the log under `proposed`, not on screen. | — |

### Shared visual tokens for all new instruments
Use the tokens from the build guide §1.2 (`--bg`, `--surface-0/1`, `--ink-1..3`, `--accent #4cc2ff`, `--positive #3fbf7f`, `--negative #f0616d`, `--caution #f2b84b`). Instrument titles 11px/700 uppercase `--ink-3` letter-spacing .06em; hero values `.num` 20px/700 `--ink-1`; axis text 11px `--ink-3`; gridlines 1px `--border-subtle`. Canvases are DPR-scaled (`width = clientWidth × dpr`, `ctx.setTransform(dpr,0,0,dpr,0,0)`). Every instrument box: `--surface-0`, 1px `--border`, radius 10px, padding 14px, and a one-line **"what this means"** caption under the title (11px `--ink-3`), because the owner asked for every screen to explain itself.

---

## Part A — Setups screen (radar view)

This part replaces the 4-family-column grid of the radar view.

### A0. What is wrong today (measured on `market_map_2026-09-22.html`, 1600×1000)

| Problem | Evidence |
|---|---|
| Half the list is greyed out | 17 of 32 cards carry `.dimmed` (opacity 0.38) because they are too thin to trade (`card.js:1013`, `liqMode: "dim"` by default) |
| Duplicate stocks | SHIVAUM appears twice, once per family |
| Counts disagree | the header says `30 names · 5 NEW`, but the family columns say 62 / 59 / 300 / 11 |
| Jargon everywhere | RS63, rVol, ADR, ADTV, HVC, AVWAP, T2T, `Q 37 @8/8`, `theme #40 ACCEL`, `L T B E` lights, `d4` |
| Legend strip needed to decode it | 4 lines of legend above the cards |
| No single answer | the trade plan is spread across 9 card rows; nothing says "buy above X, stop Y, N shares" in one place |

### A1. Goal

The screen answers one question in 5 seconds:
**"What can I buy tomorrow, at what price, how many shares, and what do I lose if I'm wrong?"**

---

### A2. Three buckets, not four family columns

One row per stock, deduplicated. A stock's families become tags on that row.

| Bucket | Rule | Sort | Default |
|---|---|---|---|
| **READY** | `entryState` in {`at`,`extended`} and `stopBand` in {`normal`,`wide`} and liquidity cap not binding to zero | grade (A > B > C), then R:R descending | expanded |
| **ALMOST** | price below trigger (needs to rise), or `entryState === 'wait'` (ran too far; waiting for a pullback) | distance to trigger, ascending | one line per row |
| **NOT TRADEABLE** | too thin, stop refused, `chase`, T2T, locked | — | **collapsed** to one line |

Collapsed line format:
`17 hidden — 12 too thin to exit · 3 stop too wide · 2 chasing  [show]`

**Delete the dimmed state entirely.** No element on this screen may have opacity < 1 as a status signal. Hiding is better than greying out.

### A3. Summary line (top of screen, one sentence)

`Tonight: 4 ready · 6 almost · 17 hidden. Market BEAR → fewer, smaller trades.`

The counts come from the buckets themselves (never a separate query). The regime clause comes from `DATA.regime`: BULL → `normal size`, CHOP → `be selective`, BEAR → `fewer, smaller trades`.

### A4. One plain sentence per row

Every value comes from `computeLevels(row)`. Never recompute on this screen.

| Bucket | Sentence |
|---|---|
| READY | `Buy above ₹297 · stop ₹278.65 · 176 sh · lose ₹3,230 if wrong · target ₹340 (2.3R)` |
| READY, no target | `Buy above ₹297 · stop ₹278.65 · 176 sh · lose ₹3,230 if wrong · no target (no prior high or base range)` |
| ALMOST, below trigger | `Needs +1.3% to ₹297` |
| ALMOST, extended | `Ran 2.1 ADR past trigger — wait for a pullback · re-arms above ₹X` |
| NOT TRADEABLE (when shown) | the refusal reason in words, e.g. `₹5L traded/day — can't exit 1,200 sh` |

### A5. Jargon → words

Words mode shows the word version. Numbers mode keeps the numbers, but every column header gets a hover glossary with the word version. **Remove the legend strip.**

| Today | Words mode |
|---|---|
| `RS63 97` | stronger than 97% of stocks (3 months) |
| `rVol 11.7x` | volume 11.7× normal |
| `ADR 6.0%` | usually moves ~6% a day |
| `ADTV ₹5L` | ₹5 lakh traded per day |
| `stop 1.4 ADR` | stop is 1.4 normal days' move away |
| `L T B E` lights | 4 checks, each with a word on hover: Liquid · Trend up · Base built · Event/news |
| `Q 37 @8/8` | quality 37/100 (8 of 8 inputs known) |
| `theme #40 ACCEL` | industry ranked #40, improving |
| `HVC reclaim` | back above a big-volume day's price |
| `AVWAP` | average buyer's price since <anchor> |
| `T2T` | trade-for-trade: no intraday exit (hard to sell) |
| `d4` | on the list 4 days |
| `catalyst: none filed (unverified …)` | no news found for the move |
| `delivery weak` | most volume was intraday, not held |

### A6. Families become tags with a one-line explainer

| Tag | Hover explainer |
|---|---|
| IPO base | new listing breaking out of its first sideways range |
| MA pullback | strong stock dipping to its 10/20-day average |
| Coiling squeeze | range tightening, breakout pending |
| Earnings / episodic | big news gap; buying the first days after it |
| Base on base | second base built on top of an earlier one |
| Reclaim | back above a level it lost |

### A7. Layout

- Every row uses the Unidesk row (addendum §3.1).
- The grade chip (`A · 3%` / `B · 2%` / `C · 1%`) sits leftmost, after the rank.
- READY rows are expanded by default (the A4 sentence plus the mini chart). ALMOST rows are collapsed to one line.
- At most 12 rows are visible before `show more`.
- Click any row to morph into the full card (addendum §3.2).

### A8. Empty state

If READY is empty:
`Nothing ready tonight. That's a valid answer in a BEAR tape. Closest: DMCC needs +1.3%.`
Never pad the list to fill the space.

---

### ✅ Checkpoint S — setups screen  ⛔ OWNER GATE

Capture `S_words.png` and `S_numbers.png` at 1600×1000, plus `S_expanded_hidden.png` with the NOT TRADEABLE bucket opened.

| Check | Threshold |
|---|---|
| elements with a status-driven opacity < 1 | 0 |
| duplicate symbols across buckets | 0 |
| READY + ALMOST + NOT TRADEABLE counts | = unique shortlist symbols = summary-line counts |
| READY rows with the full A4 sentence | 100% |
| the 5 numbers in each sentence vs `computeLevels(row)` | exact match |
| `bannedAudit` in Words mode for `RS63`, `rVol`, `ADR`, `ADTV`, `HVC`, `AVWAP`, `T2T`, `/@\d\/8/`, `ACCEL` | 0 hits |
| legend strip present | no |
| first READY row fully visible without scrolling (chrome ≤ 140px) | yes |
| empty-state fixture (all rows forced to NOT TRADEABLE) | shows the A8 sentence, no padding |

Log one JSON line per the Appendix E format of the build guide. Send the captures to the owner and wait for the owner's quoted approval.

### A9. Trigger ladder — "who triggers tomorrow" in one picture
**Where:** directly under the A3 summary line. Full width, 96px high, drawn on a canvas.

**Data:** every READY and ALMOST row. Use `pastAdr = ((px − pivot) / pivot × 100) / adr20`. `computeLevels` already computes this internally (`levels.js`, `pastAdr`); **export it** as a returned field and do not recompute it here (R5).

**Scale:** linear x-axis from −3 to +4 ADR. A value outside that range sits on the edge with a 6px ▶/◀ arrow.

**Zones:** shaded bands behind the dots at 8% opacity. Draw the base bands for a normal setup **in tonight's regime**. Read the band edges from `levels.js` (`BASE_BANDS` plus the regime shift); never hard-code them. Zone labels sit in an 11px `--ink-3` lane at the top:
`needs to rise` (< 0) · `buy zone` (0 … at) · `extended` (at … extended) · `chase` (extended … chase) · `wait` (> chase).

Caption: `Zones shown for a normal setup in a BEAR tape; each dot is coloured by its own zone rule.`

**Dots:** 10px circles with a 1px `--bg` outline. Fill by grade: A `--positive`, B `--accent`, C `--caution`, no grade yet `--ink-2`.

**Labels:** symbol at 11px/700. Assign each label greedily to one of 3 lanes above or 3 below the axis. A label that fits no lane stays hidden until hover. 0 label overlaps (R10).

**Interaction:** hovering a dot highlights its row and scrolls the row into view. Clicking a dot morphs it into the card.

**First paint:** the dots drop from the top edge to their positions on `smooth`, 20ms apart.

**Check:** every dot is within 1px of `scale(pastAdr)`, and the dot count equals the READY + ALMOST count.

### A10. Portfolio heat bar — "how much am I risking if I take them all"
**Where:** one line under the ladder, 28px high.

**Formula:** one function, `portfolioHeat(rows, settings)`. Take the READY rows in bucket order, up to `maxPositions` (6 standard, 4 aggressive). `heatPct = Σ riskRupees / capital × 100`.

**Visual:** the bar's full width equals `maxOpenRisk` (8% standard, 12% aggressive). One segment per trade, coloured by grade, separated by 1px `--bg`; the symbol shows on hover. Any part over the cap is hatched `--negative`, with the text `over your 12% cap — take the top K only`, where K is the most trades that fit under the cap in list order.

**Text:** `Take all 4: 9.1% of your account at risk (cap 12%)`.

**Missing data:** if capital is not set, show `— set your account size in Settings & Gates` and no bar.

### A11. Edge chips — "has this setup type hit before?"
**Data:** `DATA.outcomes.families[key]` = `{n, win, stopped, flat, winPct}`, plus `DATA.outcomes.regimes[regime]` and `DATA.outcomes.definition`.

**Mapping:** print `Object.keys(DATA.outcomes.families)`, then write an explicit `planFamily → outcomes key` table in `card.js` and quote it in the log. An unmapped family shows `no history for this setup type`. **Never guess a mapping.**

**Chip on each family tag:** `hit 11% (n=25,861)`. Colour it `--caution` when `winPct < 20`. When `n < 100`, show `too few to judge (n=42)` and no percentage.

**Hover text:** `"hit" = closed above the entry 3 days later and did not break the base low within 5 days. Measured with the older base-high entry, not tonight's plan levels.`

**Summary line:** add `In BEAR, 16% of all setups hit (n=1,960).` from `outcomes.regimes`.

MA_PULLBACK shows 11.2% tonight. Show it as it is; do not soften it.

### A12. What changed since yesterday
**Where:** chips to the right of the summary line: `+5 new tonight · −0 dropped`.

**Data:** "new" is shortlist rows with `isNew === true`. "Dropped" is `DATA.transitionsGone`, which is empty tonight and so reads `−0 dropped`. Never hide the chip.

**Interaction:** clicking a chip filters the list to those names. On first paint the chips slide in 12px from the right.

### A13. Strength map — the shortlist on one quadrant
**Where:** a 320×320 panel to the right of the list at widths ≥ 1440px, and below the heat bar at narrower widths.

**Axes:** x = `rs63Pctile` (0–100, "strength over 3 months"). y = `rs20Pctile − rs63Pctile`, clamped to ±50 ("speeding up ↑ / slowing ↓").

**Quadrant labels** (11px `--ink-3`, in the corners): top-right `strong & speeding up` · bottom-right `strong, slowing` · top-left `weak, waking up` · bottom-left `weak & fading`.

**Dots:** READY and ALMOST rows, with the same colours and labelling rules as A9. Rows with null RS are left out and counted in the caption: `2 without RS data`.

**Check:** every dot is within 1px of its values, and 0 labels overlap.

### ✅ Checkpoint S2 — setups analytics
| Check | Threshold |
|---|---|
| A9 dots vs `pastAdr`, A13 dots vs RS values | ≤ 1px |
| A10 `heatPct` vs a hand sum over the same rows | exact to 0.01 |
| A11 every chip's n and % vs `DATA.outcomes` | exact; mapping table quoted in the log |
| A12 counts vs `isNew` count and `transitionsGone.length` | exact |
| overlap audit on every A9–A13 label | 0 |

---

## Part B — Breadth screen

### B0. XP fix (P0: do this before touching the XP dial)
The XP weights in `manas_os/regime/xp.py:61-69` match the source infographic exactly. **Do not edit `xp.py`.** The inputs are what's wrong:
- **Universe:** `build_theme_matrix.py:1289-1303` feeds the whole map (about 2,900 names). The formula is calibrated on the Nifty MidSmallcap 400, as the `xp.py` header says. Tonight `z_state` is 187, far above what 400 names produce.
- **Threshold:** `up4 = chg_df.ge(4)` (`build_theme_matrix.py:1249`) counts moves of 4% or more. The formula needs 4.5%.
- **Result:** tonight's XP is 250.0, which is `_XP_CAP`. `delta20` is 0.0, and the series sits between 100 and 250 for most of the year.

Fix:
1. Load `manas_os/data/niftymidsml400_constituents.csv` and compute these on the constituents only: `up45 = count(1D ret ≥ 4.5)`, `down45 = count(1D ret ≤ −4.5)`, `p10` = % above the 10DMA, `p20` = % above the 20DMA.
2. Call `compute_xp(up45, down45, p10, p20, xp_prev, z_prev)`. The whole-map `up4/down4/above*dma` series stay as they are for every other instrument.
3. Emit `DATA.breadth.xpInputs = {up45[], down45[], p10[], p20[], nMatched}`, aligned to `dates`.
4. Add a guard. If XP equals `_XP_CAP` on any session, or stays ≥ 100 (where the `EXTREME` band starts, `snapshot.py:35`) for more than 20 sessions in a row, raise a build warning and set `xp.suspect = true`. The dial then shows `check inputs` instead of a band.
5. Add the test `tools/test_xp.py`:
   - (a) One hand-computed step: `up45=20, down45=8, p10=55, p20=50, xp_prev=15, z_prev=20` gives `z_state = 20.0`. Assert `log_xp` to 1e-6 against the formula written out in the test.
   - (b) The full 253-session replay never hits the cap.
   - (c) `nMatched ≥ 380` on the latest session.
6. Label the dial `XP (MidSmallcap 400)` and drop `own-map replay`.

Survivorship caveat, shown in the dial's hover: the constituent list is today's, so older sessions are approximate.

### B1. XP dial rework (after B0)
- **Band arcs:** from `snapshot.py:33-35`: LOW < 15 · BUILDING < 40 · STRONG < 100 · EXTREME ≥ 100. Have the builder emit these as `DATA.breadth.xp.bands` and read them from the payload; never hard-code them in JS.
- **Scale and needle:** the dial runs from 0 to max(120, p99 of the series). The last 60 sessions show as faint ticks on the arc, and the needle moves on a `smooth` spring.
- **Hover:** shows the day's `up45 · down45 · p10 · p20`.
- **Caption:** `How hard the market is pushing: counts of big up-days vs down-days plus how many stocks sit above their short averages.`

### B2. McClellan oscillator (ratio-adjusted) — new instrument
**Formula:** one function, `mcclellanRana(adv, dec)`.
```
rana_t = (adv_t − dec_t) / (adv_t + dec_t) × 1000          // null if either is null or the sum is 0
ema19  = EMA with k = 0.10 ; ema39 = EMA with k = 0.05      // seed each with the first non-null rana
osc_t  = ema19_t − ema39_t                                   // draw only from the 40th non-null session on
```
**Data:** `DATA.breadth.series.advances` and `.declines`.

**Visual:** an area chart around a zero line, filled `--positive` 35% above zero and `--negative` 35% below, with a 1.5px `--ink-1` line and dashed guides at ±100. It follows the heartbeat scrub: the value snaps to the scrubbed session.

**Caption:** `Momentum of breadth: above 0 = advances gaining on declines; crossing 0 often marks a turn.`

**Fixture:** compute `osc` at index 100 by hand in Python from the payload series, and assert equality to 1e-6 in `tools/test_breadth_math.cjs`.

### B3. Regime clock
**Data:** `DATA.regime.{regime, substate, flipSession, sessionsSinceFlip}`, `DATA.breadth.regimeSeries`, and `DATA.baseRate.{stateWinRate, stateCount, baselineWinRate, baselineCount, insufficient}`.

**Visual:** a 180px ring of the last 60 sessions, one segment per session, coloured by `regimeSeries`: BULL `--positive`, CHOP `--caution`, BEAR `--negative`, null grey with a hatch. The regime word sits in the centre at 20px/700.

**Text under the ring:** `BEAR for 6 sessions (since 2026-09-11)` and `In this state 41% of EP setups hit (n=464) vs 67% normally (n=48,082).` When `insufficient` is true, show `too few sessions to judge` instead.

**First paint:** the segments light up clockwise over 600ms, once.

### B4. Sector participation strip (needs a builder addition)
**Builder:** emit `DATA.breadth.sectorAbove50 = {dates: last 60 sessions, sectors: {name: [pct | null × 60]}, n: {name: int}}`. `pct` is the share of the sector's mapped rows with close > 50DMA. Exclude ETFs, `(unmapped)` and `(lookup failed)`, and count only rows with at least 50 bars of history on that date.

**Visual:** a heat strip with one row per sector (sorted by the latest value) and one column per session. Cell width = available width / 60; row height 16px. The colour scale runs from `#f0616d` at 0% through `#414554` at 50% to `#3fbf7f` at 100%; null cells are hatched grey. Sector name and n on the left, the latest % on the right in `.num`.

**Interaction:** hovering a cell shows the date, %, and n. Scrubbing the heartbeat moves a 1px `--accent` cursor column.

**Caption:** `Which sectors are joining the move (green) or leaving it (red), over 60 sessions.`

### B5. Layout
Use the addendum §4.1 grid: 2×3, each instrument at least 360×240, gauges filling at least 70% of their box, and the XP dial in the first screen. Order:
1. Heartbeat (full width)
2. XP · Regime clock · McClellan
3. A/D river · Participation strip · Thrust lamps

Every other instrument stays reachable below these.

### B6. (Optional) Index–breadth divergence flag
Build this only if the builder can source NIFTYMIDSML400 closes for the same 253 sessions. If it cannot, skip it and log `skipped: no index closes`. Rule when the data exists: the index makes a 20-session high while `above50dma` sits at least 5pp below its own 20-session high. That lights `divergence: index up, fewer stocks joining`.

### ✅ Checkpoint BR — breadth  ⛔ OWNER GATE
| Check | Threshold |
|---|---|
| `test_xp.py` | all pass; latest XP ≠ cap |
| McClellan fixture | exact to 1e-6 |
| regime-clock segments vs `regimeSeries` | 60 of 60 |
| participation cells vs `sectorAbove50` | 20 random cells exact |
| every instrument's scrubbed value vs `series[key][i]` | 10 random indices |
| overlap / contrast audits | 0 / 0 |

Send `BR_*.png` and the first-paint clip, then wait for the owner.

---

## Part C — Drawer and chart

### C1. R-ladder rail
**Where:** a 64px DOM rail to the right of the chart's price scale. Align it with `series.priceToCoordinate(price)` and re-align on every visible-range change.

**Ticks:**
- stop (`--negative`)
- entry (`--accent`)
- +1R, the add-on level (`--ink-2`)
- +2R (`--ink-2`)
- target (`--positive`, only when non-null)

All values come from `computeLevels`; `+nR = entryPrice + n × riskPerShare`.

**Labels:** `₹315.35 · +1R`, 11px `.num`. Keep labels at least 14px apart; when they would collide, push them apart and connect each to its tick with a 1px leader line (R10).

### C2. Target line
A dashed `--positive` price line with a `2.3R` tag, drawn when `target` is non-null (addendum C5).

### C3. Analog outcome strip
Extend the existing `renderAnalogsStrip`; do not create a second one (R5).

**Data:** `DATA.analogs[symbol]` = up to 3 `{s, date, setups, dist, fwd10, rs63, rvol}`.

**Visual:** a horizontal axis from −20% to +20% with a zero tick; values outside it clamp to the edge with an arrow. One 8px dot per analog, green if `fwd10 > 0` and red if below, labelled `SYMBOL · Aug 10`. Mark the median with a 2px tick.

**Text:** `3 most similar past setups moved +7.0%, +3.5%, −1.2% over the next 10 days.` Always add `tiny sample — context, not a forecast`. With no analogs, show `no similar past setups found`.

### C4. Setup anatomy overlays
**Data:** `row.rmvZones[] = {s, e, hi, lo, min, tr}`, where `min` is the lowest RMV value in the zone (`build_theme_matrix.py:1882`). Also `baseHi`, `baseLo`, `baseStart`.

**Visual:** each zone is a `--accent` box at 10% opacity with a 1px hatched outline. Its label, `tight · RMV 8`, goes in the lane above the box, never on top of candles. A zone outside the visible bars is not drawn; show the note `1 tight zone before this window` instead.

### C5. Volume colouring
Up-day volume (close ≥ open) is `--positive` at 45% opacity; down-day volume is `--negative` at 45%. Bars at least 2× the 20-day average volume are drawn at 90% opacity with a 2px top cap. This uses the candles only; no new data.

### C6. From the addendum
Addendum C1–C6 (EMA seeding, 120 bars, label lanes, target line, mini-chart y-range) also apply here.


### C7. Replace the RMV strip with chart annotations (owner request 2026-09-23)

**Why the current strip looks like a flat line (measured on the 2026-09-22 payload):**
1. **It plots the smoothed line only.** `row.rmvS` is a 5-bar SMA of RMV (`build_theme_matrix.py:1848-1862`, emitted at `:4609`). Over the last 40 bars it spans only 16–53 (ENGINERSIN), 12–56 (DMCC) and 14–58 (REFEX). The spiky 0–100 raw RMV, the one the owner's reference charts show, is **not in the payload**.
2. **The rail is 26px tall** (`chart_tv.js:1090`, `const h = 26`). The 0–100 scale gets 22px, so a 40-point swing moves the line about 9px.
3. **It fabricates zeros.** `Number(v) || 0` (`chart_tv.js:1097`) draws a null as RMV 0 ("perfectly tight"). That breaks R3.
4. It is off by default (`rmvstrip: false`).

**Decision:** delete the RMV strip (`ensureRmvStrip`, `removeRmvStrip`, `drawRmvStrip`, the `rmvstrip` layer toggle and its label, and the `.tv-rmv-strip` CSS). In its place, annotate the **price chart** with plain-word callouts, in the style of the owner's reference charts (TSLA 2013, PTON 2020, ANF 2023): small rounded boxes with a thin leader line to the bar.

#### C7.1 Builder addition
Emit `row.rmvR` = **raw** RMV per bar (`compute_rmv_raw_series`, ints 0–100, null during warm-up), aligned to the same bars as the candles (40 today, 120 after addendum C2), next to `rmvS`. Also emit `row.ema10S`, `row.ema20S` and `row.ema50S` over the same bars (full-history EMAs, addendum C1). The annotation rules must not use the unconverged client-side EMA. Log the payload size delta.

#### C7.2 Annotation rules (one function, `chartAnnotations(row, bars)`, returning `[{barIdx, kind, text, anchor:'above'|'below'}]`)
Each rule is evaluated per bar `i`. `adr` = `row.adr20` (percent); `rng_i = h_i − l_i`.

| kind | Rule (all must hold) | Text (Words / Numbers) | Anchor |
|---|---|---|---|
| `tight` | `rmvR[i] ≤ 15` and `rmvR[i] ≤ rmvR[i−1]` and `rmvR[i] ≤ rmvR[i+1]` (local trough; the newest bar compares with `i−1` only) **and** uptrend context `ema10S_i > ema20S_i > ema50S_i` (long-only tool: a tight bar in a downtrend is a short setup, so it is not labelled) | `Tight` / `Tight · RMV 8` | below |
| `tight-zone` | an entry of `row.rmvZones` (existing: ≥ 2 consecutive smoothed RMV ≤ 15) | `Tight consolidation` / `Tight · 4 bars · RMV 9` (a bracket spanning `s`…`e`) | below |
| `pullback-tight` | `tight` holds **and** `|c_i − ema20S_i| / c_i × 100 ≤ 1.0 × adr` **and** `ema10S_i > ema20S_i` | `Tight range on pullback` (replaces `tight` on that bar) | below |
| `breakout` | `c_i > baseHi` **and** `c_{i−1} ≤ baseHi` **and** `volume_i ≥ 1.5 × avg(volume, i−20…i−1)`. Uses the row's current base only; only bars ≥ the `baseStart` index | `Breakout` / `Breakout · vol 2.3×` | above |
| `outside-bull` | `h_i > h_{i−1}` **and** `l_i < l_{i−1}` **and** `c_i ≥ l_i + 0.7 × rng_i` **and** within 5 bars after a `tight` or `tight-zone` | `Buy outside bullish` / `Outside day ↑` | below |
| `extended` | `(c_i − ema10S_i) / c_i × 100 / adr ≥ 2.5` (first bar of each run only) | `Extended — don't chase` / `Extended +2.8 ADR` | above |
| `wide-loose` | `rmvR ≥ 80` on ≥ 3 of bars `i−4…i` **and** `c_i < ema20S_i` (first bar of each run only) | `Getting wide — trend may be ending` / `Wide · RMV 80+ · below 20 EMA` | above |

`Assumption:` the thresholds (1.0 ADR pullback distance, 1.5× volume, 0.7 close position, 2.5 ADR extension, RMV ≥ 80 on 3 of 5 bars) are Claude's readings of the reference charts, not validated. Put them in one constants block `ANNOT_RULES` so the owner can tune them, and run them through the 16-year trade study (`TRADE_EDGE_16Y_PLAN_2026-09-23.md`, as an exploratory v2 policy input) before any of them affects grade or sizing. Annotations are **display only**.

**Not automatable (do not attempt):** discretionary labels in the owner's references, such as `Clear pivot, control risk`, `Another area to trade`, `Counter-trend rally`, `Relative tight consolidation` and hand-drawn pivot lines. They depend on the annotator's judgment. The tool's pivot line is its own `baseHi`, which will not always match a hand-drawn one.

#### C7.3 Density and placement (R10)
- **At most one callout per 5 bars.** If rules collide, keep the higher priority: `breakout` > `outside-bull` > `pullback-tight` > `tight-zone` > `extended` > `wide-loose` > `tight`.
- **At most 8 callouts per chart.** When over the limit, keep the most recent 8.
- Boxes: 11px, `--surface-1` fill, 1px `--border`, radius 6px, padding 3px 6px, and a 1px `--ink-3` leader line to the bar's high (`above`) or low (`below`), offset 10px from the wick.
- **Lanes:** 3 lanes above the highs and 3 below the lows. Assign greedily, left to right; a callout that fits no lane is dropped (not overlapped) and counted in the chart footnote `2 more signals hidden — zoom in`. Recompute on every pan/zoom (visible bars only).
- Colours (text only; boxes stay neutral): `tight*` `--accent`, `breakout`/`outside-bull` `--positive`, `extended` `--caution`, `wide-loose` `--negative`.
- Words mode uses the Words text; Numbers mode uses the Numbers text. Hover shows the rule in one line, e.g. `RMV 8 = today's range is small vs the last 3 bars`.

#### C7.4 Where RMV still shows as a number
- The crosshair HUD shows `RMV 8 (raw) · 14 (5-bar avg)` for the hovered bar.
- The card and row keep the stop room, cleanliness and pattern name; no RMV strip anywhere.

#### ✅ Checkpoint C7
| Check | Threshold |
|---|---|
| RMV strip code, toggle, label and CSS | fully deleted (grep for `rmvstrip`, `tv-rmv-strip`, `drawRmvStrip` = 0 hits) |
| `row.rmvR` for ENGINERSIN equals `compute_rmv_raw_series` recomputed in Python from its candles | exact (ints) |
| every callout's rule re-verified in a Node test on 5 fixture rows (ENGINERSIN, DMCC, REFEX + 2 synthetic: one breakout, one outside day) | 100% |
| callouts per 5 bars | ≤ 1 |
| overlap audit (callouts vs each other, candles' wicks, price tags) | 0 |
| null `rmvR` bars produce no `tight` callout | 100% |
| Owner visual check: `C7_ENGINERSIN.png`, `C7_DMCC.png` next to the owner's TSLA reference | ⛔ owner gate |
| **Agreement test** (before annotations ship ON by default): the owner hand-labels 10 NSE charts (120 bars each) with the same seven kinds; the rules must find ≥ 80% of the owner's labels (±1 bar) with ≤ 1 unmatched rule label per chart. Below that, ship only `tight` and `breakout` by default and keep the rest behind a toggle | ⛔ owner gate |

---

## Part D — Heatmap

| # | Change | Spec |
|---|---|---|
| D1 | Setup rings | Tiles whose row has `setups.length > 0` get a 2px `--accent` inset stroke. Toggle `show setups`, on by default in Words mode. Legend entry: `ring = has a setup tonight` |
| D2 | Size-by toggle | `turnover` (`adtvCr`, today's behaviour) or `equal` (`.sum(() => 1)`). Equal mode includes rows with null ADTV |
| D3 | Sector sparkline | The builder emits `DATA.breadth.sectorMedian1d = {dates: last 20, sectors: {name: [median 1D % \| null]}}` (same loop as B4). Draw it 48×12px in the sector bar, left of the median return: a 1px `--ink-2` line with a zero baseline. If the data is absent, draw nothing (no placeholder) |
| D4 | Fit labels, don't truncate | Try the ticker at 13, 12, 11, then 10px (`measureText`). Use an ellipsis only if even 10px doesn't fit |
| D5 | Theme momentum arrows | On industry bars, from `industryThemes[].rankDelta5d`. The builder defines this as `previous rank − current rank` (`build_theme_matrix.py:4356`), so **positive = improved**. Show `▲` if ≥ +5 and `▼` if ≤ −5; hover `ranked #40, up 5 places in 5 days`. Use one shared function, `themeMomentumArrow(delta)`, also used by E2 |
| D6 | Exclude `(lookup failed)` | 6 rows tonight. Exclude them and add the count to the `n excluded` note |

---

## Part E — Breadth Flow

| # | Change | Spec |
|---|---|---|
| E1 | Ghost of the previous window | When the window changes, keep the old violin outlines as 1px dashed `--ink-muted` at 50%. They stay until the next change. Toggle `show previous`, on by default |
| E2 | Column momentum arrow | Under each column header, `themeMomentumArrow(sectorThemes[sector].rankDelta5d)` (D5 rule) |
| E3 | Fit the viewport | Addendum §4.1: plot height = `innerHeight − chrome − 56px`, so the zero line never falls below the fold |

---

## Part F — RRG

| # | Change | Spec |
|---|---|---|
| F1 | Animated tails | Data: `DATA.rrg.sectors[].tail` (10 points). On Play, each sector's head springs from point to point (`smooth`) and holds 500ms at each, while the trail draws behind it fading from 40% to 100% opacity. Hover values snap to the point being passed (R4). Static default: the full tail with an arrowhead |
| F2 | Plain quadrant words | Leading · Weakening · Lagging · Improving, each with a one-line 11px caption, e.g. `Improving: weaker than the market but gaining` |

---

## Part G — Track record

| # | Change | Spec |
|---|---|---|
| G1 | Horizon small multiples | From `DATA.trackRecord.aggregates.by_family[fam].horizons[h] = {n, pct_pos, avg_mfe, avg_mae}`. For each family, 6 bars (h = 1, 3, 5, 10, 21, 63) with height = `pct_pos`, n printed under each bar, and a 50% guide line. When `n = 0`, show the label `open` and no bar |
| G2 | For-vs-against bars | Per family, at the largest horizon with n ≥ 20: a diverging bar with `avg_mfe` going up (`--positive`) and `avg_mae` going down (`--negative`). Caption: `how far trades went for you vs against you, on average` |
| G3 | Honesty line | `Full record covers 4 days; most horizons are still open.`, built from `trackRecord.days.length` and `gaps` |
| — | Equity curve | **Not built**: it needs per-trade R, which the payload doesn't have. Log it as `proposed` |

---

## Part H — Watchlist

| # | Change | Spec |
|---|---|---|
| H1 | Proximity ring | A 28px ring. Below the trigger: fill = `clamp(1 − (−pastAdr)/3, 0, 1)`, so a closer name has a fuller ring, in `--ink-2`. In the buy zone: full ring, `--accent`. Extended or chase: full ring, `--caution`. `pastAdr` shows in the centre, 10px `.num` |
| H2 | Days on list | A bar from `watchDaysOnList()`. Label `went stale` when a name has been on the list more than 10 days and never reached the buy zone (`Assumption:` 10 days; the owner may change this). Label `ran away` when `entryState === 'wait'` |

---

## Part I — New cross-screen ideas

### I1. Pulse strip (on every screen; replaces the tape, sector pills and legend)
**Height:** 36px, sticky under the top bar. This is how the chrome gets down to ≤ 140px (addendum §4.1).

**Items, left to right:**
1. Regime word + `6 sessions`
2. XP value + band (from B0)
3. Net breadth today
4. `% above 50DMA` with a 20-session sparkline
5. Portfolio heat from A10 (if capital is set)
6. Data chip `EOD 2026-09-22`, plus a surveillance-stale chip when that data is stale

**Interaction:** each item is a button that opens the Breadth screen scrolled to its instrument.

**Check:** header + pulse strip ≤ 140px at 1600×1000, and every item's value matches its source field.

### I2. Theme race (needs a builder addition)
**Builder:** emit `DATA.themeHistory = {dates: last 20 sessions, industries: {name: [median 1D % | null × 20]}, n: {name: int}}` over mapped rows, for industries with n ≥ 5 only.

**Client:** one function, `themeRaceFrames`. For each session, rank industries by the rolling 5-session sum of their median returns, and keep the top 12.

**Visual:** a horizontal bar race of 12 bars, 22px each. Bar length is the 5-session sum; the name sits on the left and the value in `.num` on the right. On Play, advance one session every 900ms. Bars **spring to their new rank positions** (`smooth`) while the values snap (R4). An industry entering the top 12 slides in from the bottom; one leaving slides out.

**Where:** the Beginner Map step (below the heatmap) and the bottom row of the Breadth screen.

**Caption:** `Which industries led each of the last 20 sessions (5-day rolling).`

### I3. Symbol search (Ctrl+K)
A 480px palette with fuzzy matching on `row.s`, and on the company name if the payload has one. Enter morphs the palette row into the full card (addendum §3.2); Esc closes. Show at most 8 results.

---

## Part K — Focus Zone (EOD): the next session's plan, without the noise

**Fresh-IPO extension:** [FRESH_IPO_FOCUS_ADDENDUM_2026-09-23.md](FRESH_IPO_FOCUS_ADDENDUM_2026-09-23.md) adds source reconciliation and an early-listing discovery radar above these plan cards. Read it with K1/K1.2 before implementing the Young IPO cohort; its discovery/watch path does not relax this Part's actionable risk gates or card cap.

**Why:** the tool fires about 1,050 signals per session (about 180 unique setups after merging repeats; 16-year data, 2026-09-23 quick study). The owner cannot act on that. The Focus Zone keeps **at most 8 names**, drawn only from the three cohorts the owner trades in this market. Each name comes with a complete plan for the next session: status, recent performance, what to watch, alerts to set, entry, stop, size and exit.

**Where:** the top of the Setups screen (above Part A's buckets) and the Beginner **Tonight** step, where it replaces the shortlist grid. It is the first thing on screen after the pulse strip (I1).

### K1. The three cohorts (nothing else enters)

| Cohort | Enters when (all hold, as of tonight's EOD) |
|---|---|
| **RS leader — tight pause / reclaim** | `rs63Pctile ≥ 90` · Leaders tag true (§7 of `TRADE_EDGE_16Y_PLAN_2026-09-23.md`) · `planFamily` in {FLAT_BASE_CHEAT, BASE_ON_BASE, HVC_RECLAIM, SQUEEZE, AVWAP_PP} · **not** MA_PULLBACK and **not** MA_RECLAIM in CHOP or BEAR (the 2026-09-23 study: RS 90+ MA pullbacks hit their stop 70% of the time in CHOP) |
| **Young IPO — IPO base family** (Kedia, see K1.2) | verified listing identity (`row.ipo` true, `listed` date present; BSE→NSE relistings and demergers count as IPOs when flagged) · the base **started within 25 sessions (≈ 5 weeks) of listing** · `listedSessions ≤ 190` (bases can run 6–9 months) · base depth ≤ 35% (deeper = bottom carving: not an IPO base; the name moves to EP watch) · the IPO-day candle's range not retraced more than 50% on any later close (Stocksgeeks) · price not more than 1 ADR above the pivot |
| **Delayed EP — after the surge settles** | an earnings filing 3–60 sessions ago with **quality Good/Great/Excellent**, or verdict BEAT/STRONG_BEAT, or EPS YoY ≥ 25% with revenue YoY ≥ 15% · a real reaction (gap ≥ 3% or first day ≥ +5%) · the earnings-day low **not** broken since (recomputed from our own candles, not the feed's snapshot flag) |

**EP quality modifiers (ranking inputs, not hard filters; 16-year EP study 2026-09-23, EP = volume-surge proxy, 21-session horizon, both periods unless noted):**
| Factor | Evidence | Use |
|---|---|---|
| RS 90+ | best band in both periods (median 21-session +0.08% in 2010–19, +1.30% in 2020–26 vs −0.69% / +0.20% for RS < 80) | cohort requirement (already) |
| ADR 3–5% | for RS 90+ EPs, the only ADR band positive in both periods (+0.54% / +1.44%). ADR ≥ 5% flips sign between periods (−3.72% / +2.22%) | rank boost for 3–5%; ADR ≥ 5% gets the caption `high ADR: unstable history — size down` |
| RVOL on the reaction day | 2–5× is better than 5×+ in both periods (5×+: −0.50% / −0.19% median; in CHOP −0.89% / −1.26%). Extreme spikes tend to give back | require ≥ 2× on the reaction day; flag ≥ 5× `blow-off risk — wait for the base` |
| Delivery ≥ 35% on the reaction day | 2020–26 only (no earlier delivery data): 50%+ median +1.96% vs −1.54% for < 35% in CHOP, but stop hits are higher (57.6%) | rank boost; mark `one-period evidence` in the hover |

**Common gates for all three:** `adtvCr ≥ 5` · not T2T or locked · `stopBand !== 'refuse'` · `entryState !== 'wait'` · regime cap: BULL 8 names, CHOP 5, BEAR 3.

**Leaders-tag IPO carve-out:** for `listedSessions < 200` there is no 200-day average, so the tag uses `c > ema10 > ema20` **and** `c > AVWAP from the listing day` instead of `maAlign === "50>150>200"`.

#### K1.2 IPO base types and rules (Chhirag Kedia, TraderLion 2025-03-08; digest `manas_os/design/knowledge/IPO_BASES_KEDIA_DIGEST.md`)
**Base measurement:** base start = the first bar after the listing-period high (the "left-side high") that begins a pullback; `depth = (leftHigh − baseLow)/leftHigh × 100`; `duration` = sessions from base start to today.

| `ipoType` | Rule | Card caption |
|---|---|---|
| `J-curve` | `listedSessions ≤ 7`; bar-by-bar range contraction (each of the last 3 ranges < the one before) and at least one inside bar | `J-curve: tightening right after listing — pivot = inside-bar high` |
| `IPO flag` | 3+ up-days within the first 7 sessions, then a 5–7 bar flag holding ≥ 50% of the up-move | `IPO flag after the listing run` |
| `Shallow & narrow` | depth 10–20%, duration ≤ 15 sessions | `Shallow & narrow — historically the most explosive type` |
| `Shallow & wide` | depth < 20%, duration 15–130 sessions, VCP (K2) true | `Shallow & wide with contraction — the ideal type` |
| `Deep & narrow` | depth 20–35%, duration 10–25 sessions | `Deep & narrow — needs clear contraction before entry` |
| `Deep & wide` | depth 20–35%, duration > 25 sessions, VCP true | `Deep & wide with contraction` |
| `Bottom carving` | depth > 35% | **not admitted**: `Too deep for an IPO base — watch for an EP instead` |

**V-recovery flag (hard WATCH, never ACT):** depth ≥ 25% **and** price rose from the base low to within 3% of the left-side high in ≤ 5 sessions. Caption: `V-shaped return from a deep base — high failure rate; wait for a tight area`. (Kedia p.18–20: BLSE, UNIECOM, TRACXN.)

**Entry pivots (first that exists):**
1. **tight area:** ≥ 3 consecutive bars with `rmvR ≤ 15`, or an inside bar, at the bottom or on the right side of the base. Pivot = that area's high; stop = that area's low (Kedia's low cheat / mid cheat);
2. **first inside bar** since listing (J-curve, flag). Pivot = its high;
3. the **left-side high** (conventional). Used to add to a position when an earlier tight-area entry exists.

The card says which pivot it used, e.g. `pivot: tight area (low cheat) ₹412.50`.

**Stop:** the tight-area / inside-bar low. **≤ 5% → ACT; > 5% → WATCH** with `stop 6.1% — wait for a tighter area`. (Stocksgeeks: keep IPO stops ≤ 4%; Kedia's example: 4.5%. 5% is the outer limit.)

**Exits:** J-curve and IPO flag → **sell into strength**: half on the first close ≥ +20%, or on the 3rd straight up-day, whichever comes first; trail the rest on the prior day's low (Kedia p.12: "sell into strength or trail tightly"). Base types → half at +15–20%, trail the rest on the 10/20 EMA (Stocksgeeks). All labelled `default, not validated` until `DATA.edge` has an IPO verdict.

**Listing-context flags (builder data gap):** issue price, subscription multiple, OFS share and issue size are **not in the payload**. Until an NSE IPO master is joined, the card shows `listing context: unknown`. Once joined:
- `mispriced listing` (listed below issue price) → positive flag (Kedia: AWL);
- `excessive demand` (subscription > 100× **and** listing premium > 50%) → caution flag (LATENTVIEW, APOLLO);
- `large / mostly OFS issue` → caution flag.

The flags are display and ranking only.

#### K1.1 Builder: earnings-feed join (required for the Delayed EP cohort)
- Source: `tools/ingest_ep_earnings.py` → `design/data/ep_earnings.jsonl` (already exists; parsed from `indicators/90_reference/EP.txt`, 1,985 filings from 2026-07-01 to 09-21).
- Join on `symbol` + filing session (the next NSE session on or after `filing_day`). Emit `row.epEvent = {filingSession, quality, verdict, epsYoy, revYoy, gapPct, firstDayPct, edHigh, edLow, edLowHeld, sessionsSince, sourceUrl}`, where `edLowHeld` is **recomputed from our candles**: no close below `edLow` since the filing.
- **Change what "verified EP" means:** a filing plus Good-or-better results (the cohort rule above). A filing with weak results becomes `catalyst: results filed, weak (EPS YoY −12%)`, not verified. Tonight only 8 of the 28 rows the tool calls "verified EP" had Good/Excellent results.
- Widen `EP_DELAYED` (`build_theme_matrix.py:3805`, today `2 <= age <= 15`) to 3–60 sessions, provided the earnings-day low held.
- The feed is a one-season snapshot. Log `epEvent coverage: n rows, filing range`. Rows without a feed match keep today's behaviour, labelled `results quality unknown`.

### K2. One status per name (first match wins, top to bottom)

| Status | Rule | Colour |
|---|---|---|
| `Breakout today` | `c > pivot` today and `c_{−1} ≤ pivot` | `--positive` |
| `Trigger tomorrow` | `pastAdr` between −0.5 and 0 (within half a normal day of the trigger) | `--accent` |
| `VCP` | split the last 30 bars into three 10-bar windows w1, w2, w3. Each range `r = (max h − min l)/max h × 100`. Holds when `r1 > r2 > r3`, `r3 ≤ 3 × adr20`, and `min l(w3) ≥ min l(w2)` (the low is defended) | `--accent` |
| `Tightening` | `rmvR` today ≤ 15, **and** the 5-bar average RMV (`rmvS`) has fallen for ≥ 3 sessions | `--accent` |
| `Coiling` | `sqzOn === true` (squeeze on) and price above `ema20S` | `--caution` |
| `Potential delayed EP` | cohort = Delayed EP, and price is within −8% … +2% of `max(edHigh, post-EP base high)` | `--accent` |
| `Potential IPO base breakout` | cohort = Young IPO, `ipoType` admitted (K1.2), a K1.2 entry pivot exists, price within 1 ADR below it, and no V-recovery flag. The why-line names the type and pivot, e.g. `Shallow & narrow, 14% deep, 9 sessions · pivot: first inside bar ₹412.50` | `--accent` |
| `Pulling back (orderly)` | 3+ down closes with `rmvR ≤ 40` on each and no close below `ema20S` | `--ink-2` |
| `Extended — wait` | `entryState` is `chase` | `--caution` |
| `Failed — drops tomorrow` | close below the plan stop today | `--negative` |

Each status carries a one-line **why** built from its rule's numbers, e.g. `VCP: ranges 14% → 9% → 5%, low held at ₹1,041`.

### K3. The Focus card (one per name)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ 1  DIVGIITTS  ₹1,118.90 ▲1.2%    [Potential delayed EP]   Delayed EP · RS 92 │
│    Q1 FY27 results: Excellent · EPS YoY +48% · reaction +14.4% · 28 sessions  │
│    Last 5 days: ▂ ▅ ▃ ▆ ▄   +3.1%   vol 0.8× avg   RMV 12 (tight)             │
│    [ mini chart 60 bars with C7 annotations + trigger/stop lines ]           │
│  WATCH   closes in the upper half of the day's range; volume under 1× until  │
│          the break; no close below ₹1,082 (earnings-day high, now support)   │
│  ALERTS  ₹1,131.50 buy-stop trigger · ₹1,082.25 support lost · ₹1,056.60 stop│
│  ENTRY   buy-stop ₹1,131.50 next session; skip if it opens above ₹1,148 (+0.5 ADR)│
│  STOP    ₹1,056.60 (earnings-day low) · 6.6% · 1.9 ADR · normal               │
│  SIZE    40 sh · lose ₹2,996 if stopped · ₹45,260 committed                  │
│  EXIT    ⅓ at +1R ₹1,206 · stop to breakeven after a close above +1R ·      │
│          trail: close under the 10 EMA · out if not +0.5R by day 3 (CHOP)    │
│  DROP IF closes under ₹1,056.60 · or 10 sessions without triggering          │
│  [Copy plan]  [Copy alerts]  [Watch]  [Skip]          in zone: day 2         │
└─────────────────────────────────────────────────────────────────────────────┘
```
The numbers above are **illustrative layout only**. Real values come from `computeLevels` and `row.epEvent`; build nothing from this sketch's numbers.

**Row rules:**
| Row | Source / rule |
|---|---|
| Header | rank in the zone · symbol · `px` · day change · status pill (K2) · cohort · RS |
| Catalyst line | Delayed EP: `epEvent` quality, EPS YoY, reaction, sessions since. IPO: `listed N sessions ago · IPO-day range ₹a–₹b · 50% line ₹c`. RS leader: `patternName` + theme rank |
| **Last 5 days** | 5 bars of daily % change from the candles (height ∝ |%|, green/red) · 5-day return · the last day's volume ÷ 20-day average volume · today's `rmvR` with its word (≤ 10 very tight, ≤ 15 tight, ≤ 40 normal, > 40 wide) |
| Mini chart | 60 bars (120 when available), C7 annotations, dashed trigger/stop/target lines |
| **WATCH** | 2–3 conditions generated from the status: VCP/Tightening → `range keeps shrinking; volume below 1× avg until the break`; Delayed EP → `no close below the earnings-day high ₹X`; IPO → `tight area holds; no close below the 50% line ₹Y; no V-shaped rush to the left-side high`; always → `market: regime still CHOP or better` |
| **ALERTS** | price alerts the owner sets at the broker, in this order: (1) trigger / buy-stop level, (2) warning level (the earnings-day high for EP, the 50% line for IPO, the 20 EMA for RS leaders), (3) stop. `[Copy alerts]` puts one line per alert on the clipboard: `DIVGIITTS · price crosses above 1131.50 · buy trigger` |
| **ENTRY** | a buy-stop at the trigger for the next session. **Gap rule:** skip if it opens above the trigger + 0.5 ADR (same rule as the trade simulator §4.2). IPO: the trigger is the **first inside bar's high**, or the base high |
| **STOP** | the `computeLevels` stop. EP: the earnings-day low or the post-EP base low, whichever is **higher**. IPO: per K1.2 (tight-area / inside-bar low; ≤ 5% → ACT, > 5% → WATCH; V-recovery → WATCH) |
| **SIZE** | `shares · lose ₹X if stopped · ₹Y committed` from `computeLevels` (with the risk profile and grade) |
| **EXIT** | from `DATA.edge[family][regime].policy` when APPROVED. Otherwise the default for tonight's regime, **labelled `default, not validated`**: CHOP → ⅓ at +1R, breakeven after a close above +1R, trail the 10 EMA, day-3 time stop; BULL → ⅓ at +2R, trail the 10 EMA. **IPO:** per K1.2 (J-curve/flag: sell into strength; bases: half at +15–20%, trail the 10/20 EMA) |
| **DROP IF** | close below the stop · 10 sessions in the zone without triggering · status becomes `Extended — wait` for 3 sessions |
| Footer | `[Copy plan]` (the whole card as plain text) · `[Copy alerts]` · Watch / Skip · `in zone: day N` |

### K4. Ranking and cap
Rank by: (1) the cohort's `DATA.edge` verdict in tonight's regime (APPROVED first; without `DATA.edge`, the order EP → RS leader → IPO from the 2026-09-23 evidence), (2) status priority (the K2 order), (3) RS, (4) EP modifiers above (ADR 3–5%, reaction RVOL 2–5×, delivery ≥ 35%), (5) result quality (EP) or tightness (`rmvR`, lower first). Cut at the regime cap (8/5/3). The rest of the cohort members are listed as one collapsed line: `6 more forming — show`.

**Empty zone:** `Nothing high-confidence for tomorrow. In a CHOP tape that is a normal answer. Closest: <name> — <status>, needs <condition>.`

### K5. Upcoming-days plan strip
Above the cards, one line per name sorted by how soon it could trigger: `Tomorrow: DIVGIITTS (trigger ₹1,131.50), RUBICON (₹1,688) · This week if tightening continues: KRBL, TIIL`. Tomorrow = `Trigger tomorrow`, `Breakout today` (follow-through) and `Potential …` statuses within 0.5 ADR; this week = VCP / Tightening / Coiling.

### K6. Zone scoreboard (how the owner learns to trust it)
Every name that enters the zone is logged to `design/data/focus_zone_log.jsonl` at EOD: `{date, sym, cohort, status, trigger, stop, target}`. On each later build, fill in: `triggered? (date)`, `stopped? (date)`, and the R at +5 and +10 sessions (using the K3 entry/stop rules, costs included). The Focus Zone header shows: `Zone record since <date>: 23 names · 9 triggered · 5 above +1R · 3 stopped · avg +0.21R at 10 days`. `n < 30` → `too early to judge (n=12)`.

### ✅ Checkpoint FZ — Focus Zone  ⛔ OWNER GATE
| Check | Threshold |
|---|---|
| names in the zone | ≤ regime cap; every one passes its cohort rule (re-verified in a Node test) |
| names outside the three cohorts | 0 |
| every status = the first matching K2 rule | 100% (test with 1 synthetic fixture per status, 10 total) |
| VCP fixture: windows with ranges 14/9/5% and the defended low → `VCP`; ranges 9/14/5% → not VCP | pass |
| every ENTRY/STOP/SIZE value = `computeLevels` | exact |
| IPO stop > 5% or V-recovery → WATCH, not ACT | 100% |
| `ipoType` fixtures: one synthetic series per type (7) + one V-recovery | 8 of 8 classified correctly |
| every EP card's quality/EPS/reaction = `row.epEvent` | exact |
| `[Copy alerts]` text = the ALERTS row values | exact |
| last-5-days bars = candle closes (5 values) | exact to 0.01% |
| zone log appended once per build per name (no duplicates) | pass |
| owner review of `FZ_tonight.png` + `FZ_copy_alerts.txt` | ⛔ quoted approval |

IPO rules source: Chhirag Kedia, *IPO Bases – A Comprehensive Study* (TraderLion, 2025-03-08), extracted locally from the owner's PDF (`manas_os/design/knowledge/IPO_BASES_KEDIA_DIGEST.md`), plus the Stocksgeeks IPO digest for the ≤ 4% stop and the 50% rule. `Assumption:` the numeric thresholds that turn his prose into rules (25-session start window, 190-session cap, the 3%/5-session V test, the 5% stop limit, the +20% / 3-up-day sell-into-strength trigger) are Claude's translation, not his numbers. The owner should confirm them before build.

---

## Part J — Build order and gates

1. Addendum M1–M6 + Checkpoint B2 (plan maths)
2. **B0 XP fix** + `test_xp.py`
3. Addendum §3 (the Unidesk row) → **Gate K**
4. **Part K Focus Zone** (incl. K1.1 earnings-feed join) → **Gate FZ**, then Part A (A2–A13) → **Gates S and S2**
5. Addendum §4 (landing, chrome, first paint, amplitudes) + **I1 pulse strip** → **Gate V**
6. Part B → **Gate BR**
7. Part C (incl. C7 RMV → annotations, owner gate) + addendum chart fixes C1–C6
8. Parts D, E, F → one combined owner gate with clips
9. Parts G, H, I2, I3
10. Re-run every checkpoint: A–H from the build guide, plus K, S, S2, V, BR. **Rebuild last** (R6)

**Builder additions in this file** (all in `build_theme_matrix.py`):
- C7: raw RMV `rmvR` + full-history `ema10S`/`ema20S`/`ema50S` per bar
- K1.1: `row.epEvent` from the earnings feed (`ep_earnings.jsonl`) + `EP_DELAYED` window 3–60 sessions
- K6: `design/data/focus_zone_log.jsonl` (append + outcome fill)
- B0: constituent-only XP inputs
- B1: `xp.bands`
- B4: `sectorAbove50`
- D3: `sectorMedian1d`
- I2: `themeHistory`
- addendum C2: 120-bar candles

Log the payload size before and after. Together these should add less than 300 KB (`Assumption:` a rough budget, not measured).

## Risks
- **Hidden thin names:** hiding them can bury a real small-cap mover. The collapsed line keeps the count and the reasons one click away.
- **Plain-word wording:** the wording in A5 and A6 is Claude's. The owner should check it against their own trading vocabulary before the build locks it in.
- **Grade chips:** A9, A10, A13 and the Part A layout need the aggressive-profile grading (shared in chat on 2026-09-23). If that isn't built yet, show no grade colour rather than a placeholder.
- **Old outcome definition:** the A11 edge chips use an older definition (base-high entry, +3 days), so they can disagree with tonight's plan levels. The hover text says so.
- **XP drop:** B0 moves XP from 250 down to its real range. Re-check any gate or rule that read the old XP.
- `Unverified:` the payload-size budget and the 380-constituent match count. Each is checked in its own test.
