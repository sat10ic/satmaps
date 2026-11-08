> **Status (2026-09-26): ACTIVE ANNEX.** Canonical plan: `SATMAPS_MASTER_SPEC_2026-09-26.md` (see its §9 index).

# SatMaps — Hero map (semantic zoom + strata tiles) and entry styles

Author: Claude Opus 5.5 · Date: 2026-09-24 · Attribution-ID: `attr-satmaps-hero-map-entry-20260924-001`
**Audience: the coding agent.** Read the whole file first. `DESIGN_UPLIFT_V1_2026-09-23.md` Part 0 (rules R1–R13) is binding here.
**Why this file exists:** the owner said the market map is the hero element of the tool, and the Pro `cards` view (plain sector boxes of ticker + % tiles) is "too big and plain, carrying not much useful info". The last handoff (`HANDOFF_FIX_AND_0923_2026-09-23.md`) deliberately excluded visuals, so nothing changed on the map. This file covers **exactly two** map upgrades the owner picked: **(1) semantic zoom, (2) strata tiles**. It also adds **entry styles** to every plan surface. Nothing else: no skyline, film, arcs or constellation (R13).

**Builds on:** `ui/js/heatmap.js` (canvas treemap, 1,202 lines). It already has sector zoom on the `heavy` spring (`zoomTo` / `zoomOut`, ~lines 750–880), hover, and the Finviz colour scale. **Extend it; do not write a second map (R5).**

---

## 1. Placement

| Change | Spec |
|---|---|
| Pro view button `cards` | rename to **`map`** and render `renderHeatmap` with this file's features. The old sector-card grid moves behind `View ▸ classic cards` until the owner approves Gate HM, then **delete** it (no duplicate map in the product) |
| Pro default view | **`map`**. This overrides addendum §4.1, which said `flow`: the owner has named the map the hero. Keep the `localStorage` last-view memory |
| Beginner step 2 | same component, same features, Words-mode text |
| Size | full width; height `max(560, innerHeight − chrome − 40)` (chrome ≤ 140px per the handoff F5), so the whole map fits in the first screen at 1600×1000 |

---

## 2. Upgrade 1 — Semantic zoom (tiles become mini-cards as they grow)

### 2.1 Levels
| Level | How you get there | What tiles show |
|---|---|---|
| **L0 · All** | default | today's map (ticker + return), plus strata (§3) |
| **L1 · Sector** | click a sector bar (exists today) | each tile draws the **tier** its size allows (§2.2) |
| **L2 · Industry** (new) | at L1, click an industry bar → re-layout that industry alone at full W×H, with the same `heavy` spring on every rect. Breadcrumb `All › Healthcare › Pharmaceuticals`. `Esc` goes up one level | same tiers; most tiles reach Tier C |

### 2.2 Tiers (chosen per tile from its **settled** rect; never switch tiers mid-spring)
| Tier | Tile size | Content (canvas, DPR-scaled, clipped to the tile, 6px padding) |
|---|---|---|
| **A** | smaller than B | today's L0 label rules (unchanged) |
| **B** | w ≥ 96 and h ≥ 56 | row 1: ticker 13px/700 `#fff` + return `.num` 11px right-aligned. Bottom 45% of the tile: a **20-bar close sparkline** (last 20 closes from `getStockCandles(row)`), a 1.25px line in `rgba(255,255,255,.75)`, with a fill under it of `rgba(255,255,255,.10)`, y-scaled to those 20 closes |
| **C** | w ≥ 150 and h ≥ 92 | Tier B **plus**: (a) an **RS ring** top-right, 16px across, 2px stroke: track `rgba(255,255,255,.18)`, arc = `rs63Pctile/100` of a full turn, from 12 o'clock clockwise, `rgba(255,255,255,.85)`; no ring if RS is null. (b) a **status pill** bottom-left, only when the row has a setup: 10px/700 uppercase text on `rgba(0,0,0,.45)`, radius 3px, padding 1px 4px. Text = the Focus Zone K2 status if the name is in the zone, otherwise a short `patternName` (≤ 14 chars; max-width 60% of the tile, ellipsis). (c) a **trigger chip** bottom-right, only when `planPivot` exists: `↑2.1%` (needs to rise), `at trigger`, or `ext +1.2 ADR`; 10px `.num` on the same dark plate. (d) **Pro only**, row 2 under the ticker: `RS 94 · RV 2.1×` 10px `rgba(255,255,255,.8)`. Words mode: `top 6% · volume 2× normal` |
| **D** | w ≥ 220 and h ≥ 140 | Tier C **plus** row 3: `₹12 Cr/day · ADR 3.4%` (Words: `₹12 crore traded a day · moves ~3% a day`) and the entry-style line from §4 for setup names, e.g. `E2 close-confirm above ₹750.50` |

Sparkline, RS ring and chips sit **on top of** the tile colour, so every text/plate combination must pass the contrast audit (≥ 4.5:1 for text; the dark plates guarantee it).

### 2.3 Motion
- The zoom rect springs use the existing `heavy` preset (unchanged).
- When the spring settles, the Tier B–D content **fades in** over 150ms (canvas `globalAlpha` 0 → 1). On zoom out, it fades out before the rects move. **Values never animate** (R4): they appear complete.
- First paint of L0 keeps the addendum §4.2 tile wave.
- Reduced motion: instant re-layout, instant content, all features kept.

### 2.4 Performance
- Cache per symbol: the sparkline's normalised 20-point path (compute once per build); the RS arc angle.
- Draw only tiles intersecting the viewport. At L1/L2 (≤ 450 tiles) one full frame must take ≤ 8ms to draw (`performance.now()` around the draw, logged as a median of 60 frames).
- Zoom `fpsProbe`: median ≥ 55 fps, max frame ≤ 50ms (R12).

### 2.5 Interaction (unchanged except where noted)
- Hover → tooltip (existing).
- Click a tile → the card/drawer morph (existing).
- **New:** at L2, the `Tab` key cycles tiles in size order with a 2px white focus outline, and `Enter` opens the card (keyboard access to the zoomed map).

---

## 3. Upgrade 2 — Strata tiles (today vs week vs month in one tile)

### 3.1 Geometry
Tiles with `h ≥ 24` are split horizontally:

| Band | Height | Colour from |
|---|---|---|
| **main** (top) | 72% of the tile | the selected window (default 1D), today's scale |
| **week strip** | 14% | `c5` on the 5D scale (±6% endpoints) |
| **month strip** | 14% | `c21` on the 1M scale (±12% endpoints) |

- A 1px `rgba(38,41,49,.7)` line separates the bands.
- Tiles with `h < 24` stay a single colour (no strips).
- Labels, sparkline, chips and ring (§2) draw inside the **main** band only; the strips stay clean.
- A null window draws that band as the existing hatch.
- **When the selected window is 5D or 1M,** the strips show the other two windows, in order short → long. Example: selected 5D → strips are 1D and 1M. Tooltip and legend say which is which.

### 3.2 Legend and words
- **Legend** (under the map, left of the colour scale): a small 3-band tile diagram labelled `top: today · strips: 5 days | 1 month`.
- **Words mode caption:** `A green tile with red strips = up today but falling over the week and month (a bounce). All green = trend and today agree.`
- **Toggle:** `View ▸ strata`, on by default in both modes, stored in `localStorage` (a per-viewer convenience).

### 3.3 Checks
- `sampleCanvas` at the centre of each band on 20 random tiles vs the expected colour for `c`, `c5`, `c21`: ΔRGB ≤ 6 per channel.
- Band heights 72/14/14% ± 1px.
- Tiles with h < 24 have no strips.

---

## 4. Entry styles (added to every plan surface)

**Why:** on 2026-09-23, the 219 liquid names that hit their trigger intraday closed at a **median −0.05% from the fill, and only 48.4% closed above it** (09-22 plans scored against the 09-23 bhavcopy). The stock picks roughly matched the market (+0.56% vs +0.66%). The *entry* lost the edge. That is **one day**, so the styles below are shown as options with a regime default labelled **`not validated`**, until the trade simulator (`TRADE_EDGE_16Y_PLAN_2026-09-23.md` + handoff §4, entries E1–E3) returns verdicts.

### 4.1 The three styles
| ID | Name (Words / Numbers) | Rule | Stop, size and R |
|---|---|---|---|
| **E1** | `Buy the break` / `E1 intraday buy-stop` | buy-stop at the trigger. Skip if it opens above the trigger + 0.5 ADR (existing gap rule) | stop = plan stop. Size at the trigger price (today's `computeLevels`) |
| **E2** | `Buy a strong close` / `E2 close-confirm` | no order in the morning. After 15:15 IST, buy **only if** price ≥ trigger **and** price ≥ day low + 0.7 × (day high − day low) **and** price ≤ trigger + 0.5 ADR. Otherwise no trade that day; the setup stays armed | stop = plan stop. **Size at trigger + 0.5 ADR** (the worst allowed fill), so the ₹ risk can never exceed budget |
| **E3** | `Buy the retest` / `E3 retest limit` | after a **close** above the trigger, place a limit buy **at the trigger** for the next 3 sessions; cancel if unfilled | stop = plan stop. Size at the trigger. This gives the best R when it fills; it misses stocks that never come back |

### 4.2 `computeLevels(row, {entryStyle})` (in `levels.js` only, R5)
Returns `entryStyle`, `entryPrice` (E1/E3: the trigger; E2: the trigger + 0.5 ADR, for sizing), `shares`, `riskRupees`, `rr`, and `styleNote` (one sentence, below).

**Fixtures** (pivot 100.00, stop 94.00, adr20 3.0, capital 150000, standard profile, risk 2%):

| Style | entryPrice | risk / share | shares | riskRupees |
|---|---|---|---|---|
| E1 | 100.00 | 6.00 | min(3000/6 = **500**, exposure 37,500/100 = 375) → **375** (exposure binds) | 2,250.00 |
| E2 | 101.50 | 7.50 | min(3000/7.5 = 400, 37,500/101.5 = 369.46 → 369) → **369** (exposure binds) | 2,767.50 |
| E3 | 100.00 | 6.00 | **375** | 2,250.00 |

Check the arithmetic in the test comments.

### 4.3 Default style by regime (interim, until the simulator decides)
| Regime | Default | Why (label shown on hover) |
|---|---|---|
| BULL | E1 | breakouts follow through more often in trends |
| CHOP | **E2** | intraday breakouts faded on 2026-09-23 (median −0.05% from fill); the 16-year CHOP study found no edge buying at the trigger — `not validated` |
| BEAR | **E3** | only buy a pullback to a level already proven — `not validated` |

The owner can override the style per name (a 3-way toggle on the card), stored per viewer in `localStorage`.

### 4.4 Where styles appear
| Surface | Shows |
|---|---|
| Focus Zone card (Part K) | the ENTRY row becomes `Style: E2 Buy a strong close (default in CHOP · not validated)`, then the style's rule sentence with numbers. **ALERTS change with the style**: E1 → `buy-stop ₹X`; E2 → `₹X crossed — check after 15:15; buy only if the day closes in its top 30% and below ₹Y`; E3 → `limit buy ₹X, valid until <date +3 sessions>`. `[Copy alerts]` follows the style |
| Setups rows (Part A) | the plain sentence starts with the style verb: `Buy a strong close above ₹750.50 (max ₹761.76 = trigger + 0.5 ADR at ADR 3.0%) · stop …` |
| Map Tier D tiles (§2.2) | the one-line style note |
| Drawer / R-ladder | the entry tick moves to the style's `entryPrice` and is labelled `E2 max`, `E3 limit`, etc. |

### 4.5 Daily evidence (extends handoff §3 `score_calls.py`)
For every liquid plan name, record each style's outcome:
- **E1** — the triggered-day result `close / max(pivot, open) − 1`;
- **E2** — whether it qualified (close rule) and, if so, the **next-day** close vs that close;
- **E3** — whether the retest filled within 3 sessions and, if so, the close 3 sessions after the fill vs the trigger.

Append to `call_scores.jsonl`. The Track record screen shows a running line per style: `Last 20 sessions: E1 −0.1% (n=1,840) · E2 +0.4% (n=620) · E3 +0.2% (n=410)`, with `too early (n<200)` until enough accumulates. **The regime defaults in §4.3 are switched by the owner from this evidence plus the simulator; never automatically.**

---

## 5. Order and gates

1. §4.2 `computeLevels` entry styles + fixtures (maths first)
2. §3 strata tiles → capture `HM_strata_L0.png` (Pro and Words)
3. §2 semantic zoom (L1 tiers, then L2 industry level) → capture `HM_L1_healthcare.png`, `HM_L2_pharma.png`, and clips `HM_zoom_L0_L1.webm`, `HM_zoom_L1_L2.webm`
4. §1 placement (`map` view, Pro default, classic cards behind View)
5. §4.4 surfaces + §4.5 scorecard extension
6. **Rebuild last** (R6) → re-capture

### ✅ Checkpoint HM ⛔ OWNER GATE
| Check | Threshold |
|---|---|
| strata band colours (20 tiles × 3 bands) | ΔRGB ≤ 6 |
| tier chosen per tile = §2.2 size rule on the settled rect | 100% (log counts per tier at L0/L1/L2) |
| sparkline points = the last 20 candle closes (5 random tiles) | exact |
| RS ring angle = `rs63Pctile/100 × 360°` (5 tiles) | ± 1° |
| trigger chip text = the `pastAdr`/state rule | 100% |
| overlap audit (labels, pills, chips, ring) inside every tile | 0 |
| contrast audit of tile text and plates | 0 failures |
| draw time per frame at L1/L2 | median ≤ 8ms |
| zoom fps | median ≥ 55, max frame ≤ 50ms |
| entry-style fixtures §4.2 | exact |
| Words mode: no jargon on tiles (banned list) | 0 |
| map fits in the first screen at 1600×1000 | yes |
| owner watches the two zoom clips and the strata screenshot | ⛔ quoted approval |

## Risks
- **Canvas load at L1/L2** with sparklines and rings: if the 8ms budget is missed, drop the sparkline fill first, then batch-draw rings by colour. Do not drop tiers.
- **Strata can read as noise** at small tile sizes. The `h ≥ 24` rule and the owner gate are the checks; if the owner finds it busy, raise the threshold to 36px.
- **Entry-style defaults rest on one day plus a quick 16-year study.** They are labelled `not validated` everywhere, and only the owner switches them.
- **E2 needs the owner at the screen after 15:15 IST** (or a broker alert). If that isn't practical, E3 (a resting limit order) is the no-watch alternative.
