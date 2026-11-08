> **Status (2026-09-26): BUILT — reference only.** Canonical plan: `SATMAPS_MASTER_SPEC_2026-09-26.md` (see its §9 index).

# SatMaps V1 redesign — build guide ADDENDUM (review of the first build + corrections)

Author: Claude Opus 5.5 · Date: 2026-09-23 · Attribution-ID: `attr-satmaps-build-guide-addendum-20260923-001`
**Audience: the coding model.** This file amends `BUILD_GUIDE_V1_REDESIGN_2026-09-22.md`. Where they disagree, **this file wins**.
Evidence: Playwright captures of `market_map_2026-09-22.html` at 1600×1000 (built 22:34), plus source reads of `levels.js`, `card.js`, `indicators.js`, and Unidesk `CandidateCard.tsx` / `lib/candidates.ts`.

---

## 0. Review verdict (what happened)

| Area | Built? | Verdict |
|---|---|---|
| Heatmap (S3) | yes | Good. Closest to spec. Label truncation (`BAJFINAN…`) where Finviz shrinks the font instead |
| Breadth Flow (S1) | yes | Works, but the plot is taller than the viewport: at 1600×1000 the part below 0% is off-screen, under ~390px of chrome |
| Breadth Command (S2) | yes | Instruments are small and mostly empty space; ratio-dial labels overlap (`0.0 1.0`, `2.5`); XP dial below the fold |
| Morph / physics (S4) | yes | Present but invisible in practice: card tilt measured at ~3.2°, magnetic hover 3px, press 0.96, highlight 8%. **The guide set these amplitudes too low. That was a guide error.** |
| Stock card | yes, to the guide | **Does not match Unidesk. That was a guide error:** §5.3 drew a tall 9-row card, but Unidesk is a **one-line dense row**. See §3 below |
| Plan maths | partly | 60/60 fixtures pass, but the fixtures miss three real bugs (§2) |
| Chart | unchanged | Label collisions and the 40-bar window from master §4 are still open |
| Owner gates | partial | Gate E approval is logged. **No Gate D approval is logged**, and P8/Checkpoint H has no closing log line |
| Build freshness | **stale** | `app.js` (23:28) and `card.js` (23:26) were edited **after** the 22:34 build. The owner is looking at older code |

**Why the owner saw "no cool visuals":** (1) no signature screen is the landing view: Beginner opens on a text brief, and Pro opens on the old `cards` view; (2) the micro-physics amplitudes are below the threshold of notice; (3) the old chrome (tape, sector pills, legend strip, filters) still takes 340–390px before any content; (4) nothing animates on first paint, so a static screenshot looks the same as before.

---

## 1. Process rules (new, binding)

1. **Rebuild last.** After the final source edit of any phase, run `python build_theme_matrix.py` and verify `mtime(market_map_*.html) > mtime` of every file in `ui/`. Log both timestamps. A phase whose artifact is older than its sources is **not done**.
2. **Owner gates are real.** Checkpoints D, E, and the new V and K gates (below) need the owner's words quoted in the log (`"owner_gate":"approved"`, `"owner_quote":"…"`). Silence is not approval.
3. **The owner test for visuals:** "Would the owner notice this without being told where to look?" Every visual phase ships a **first-paint recording** (Playwright `recordVideo`, 5 s from load) of each signature screen, and the owner judges it. The numeric checks stay, but they are no longer enough.
4. **Fixtures come from live rows.** Each maths fix below adds its fixture using the real row values quoted here.

---

## 2. Plan-maths fixes (P0, before any visual work)

### M1 — stop geometry must use the entry actually planned
`levels.js` computes `stopPct`, `stopAdr` and `stopBand` from `pivot`, even when `entryPrice = px` (extended/chase). Risk rupees are correct (they use `entryPrice`), but the band and label understate the stop.

```js
const stopPct = ((entryPrice - stop) / entryPrice) * 100;   // was: (pivot - stop) / pivot
const stopAdr = adrPct > 0 ? stopPct / adrPct : null;
// refusesWidth, stopBand and the ✓ line all read these entry-based values
```
Keep a separate `structStopPct` (pivot-based) only if a surface needs to label the structure itself.

| Fixture (live 2026-09-22) | Inputs | Expected after fix |
|---|---|---|
| **DMCC** | pivot 270.10, stop 256.90, px 290.65, adr20 4.4, state chase | stopPct **11.61** · stopAdr **2.64** · stopBand **wide** (was "1.1 ADR normal") · shares 88 · riskRupees 2,970 (unchanged) · ✓ line absent |
| **BLUESTONE** | pivot 904.0, stop 798.2, px 930.40, adr20 4.3, state extended | stopPct **14.21** · stopAdr **3.30** · stopBand wide · shares 22 · riskRupees 2,908 |

### M2 — "stop room" is entry→stop, not price→trigger
`card.js:337-347` fills the stop-room meter with `distAdr`, the signed price→trigger distance. That produces `stop room −1.7 ADR` and BLUESTONE's `stop room: inside noise` next to `stop width: wide`. The first guide never defined the formula; this is the definition, the same one Unidesk uses (`lib/candidates.ts` `stopRoomReading`):

```
stopRoomAdr = ((entryPrice − stop) / entryPrice × 100) / adr20      // = M1 stopAdr, always ≥ 0
bands: ≥ 1.5 roomy · 1.0–1.5 OK · 0.75–1.0 tight · < 0.75 inside noise
```
Stop room says whether the stop is **outside normal noise**. Stop band (`normal/wide/refuse`) says whether it is **too far to afford**. Both come from the same number, so they cannot contradict each other. Fixture: DMCC reads `2.6 ADR roomy`, never negative.

### M3 — liquidity must cap shares, not just print words
`scBindingWords` prints `liquidity binds (position is 122% of ADTV…)`, but `computeLevels` never reduces shares, and the percentage is really "% of the 1%-of-ADTV line". HAVISHA (₹1.36, ADTV shown `₹0L`) was sized at **21,428 shares** with no warning.

In `computeLevels`:
```js
const liqCapPct = profileName === 'aggressive' ? 2 : 1;             // % of 20-day ADTV
const liqCapRs  = adtvCr > 0 ? adtvCr * 1e7 * liqCapPct / 100 : null;
const sharesLiq = liqCapRs !== null ? Math.floor(liqCapRs / entryPrice) : 0;
shares = min(sharesRisk, sharesExposure, sharesLiq);
binding = argmin → 'risk' | 'exposure' | 'liquidity';  shares < 1 → stopBand 'refuse', flag 'refuse-illiquid'
adtvCr null → refuse with reason "no 20-day turnover — cannot size"
```
Card wording: `Why 26 sh: liquidity cap (position ₹13k = 1% of ₹13L daily turnover)`.
`Assumption:` 1% standard and 2% aggressive are my defaults. The owner may change them; they belong in Settings & Gates.

### M4 — show target and R:R on the card
`rr` is computed but no card shows it, while the Beginner brief says "8 of 8 quote a full plan (entry · stop · target)". Add `target ₹X · 2.1R` (or `no target — <reason>`) to the row and the expanded card. When `rr < 1`, show it in `--negative` with `!`, as Unidesk does.

### M5 — say the distance sign in words
The first guide's convention ("+ means price must rise") shows an above-trigger price as `−4.9% past trigger`, which a trader reads as *below*. **Drop signed distances from the UI.** Render `4.9% above trigger · 1.4 ADR` or `2.1% below trigger`. Keep `distPct` internal. Checkpoint: `textCount('.radar-card', /[−-]\d[\d.]*% .*(past|above) trigger/)` = 0.

### M6 — geometry-strip label collision
`past triggerstop 1.1 ADR` (DMCC, MEESHO): the left and right labels touch. Give each label `max-width: 50%` with ellipsis, or drop the right label to a second line when `left.right + 8 > right.left`. The overlap audit must include `.sc-geo *`.

---

## 3. The stock card = the Unidesk row (replaces first guide §3.1 and master §5.3)

### 3.1 Row layout (Pro): one line, fixed columns, full width
Source of truth: `unidesk_terminal/src/components/widgets/CandidateCard.tsx:65-260`. Copy the structure; use the SatMaps dark tokens.

| # | Column | Width | Content | Style |
|---|---|---|---|---|
| 1 | rank | 28px | `01` (position in this list) | `.num` 13px `--ink-muted`, right-aligned |
| 2 | identity | 160px | line 1 `SYMBOL ₹px` + freshness `d1`; line 2 industry; line 3 theme word + arrow (`LAGGING · trail falling` coloured); line 4 `patternName` | symbol 14px/700 `--ink-1`; lines 2-4 11px `--ink-3`, ellipsis |
| 3 | sparkline | 104px × 40px | 40 real candles plus a dashed trigger line. **y-range from candle highs/lows only**: if the stop is outside, draw a 4px arrow at the bottom edge labelled `stop ↓` | canvas, DPR-scaled |
| 4 | strength | 128px | `RS 72 · RV 1.2x` | `.num` 13px `--ink-2` |
| 5 | distance | 64px | `4.9% ↑` above / `2.1% ↓` below trigger (M5) | `.num` right; `--accent` when below trigger (still actionable) |
| 6 | ADR | 56px | `4.4%` | `.num` `--ink-muted`, tooltip "avg daily range" |
| 7 | cleanliness | 92px | 4 segments + word (`Clean/Fair/Loose`) | segments 6×10px `<span>`s |
| 8 | stop room | 92px | 4 segments + `2.6 ADR` (M2) | same |
| 9 | reward | 56px | `2.1R` or `—`; `0.7R !` in `--negative` | `.num` |
| 10 | quality | auto | `Q 64@75%` | `.num`; `@coverage` in `--ink-3` |
| 11 | status | right | one chip: `WATCH` / `ACT` / `LOW LIQ` / `REFUSE` / `WAIT` | 11px/700 uppercase, 1px border, radius 4 |

Row: height **76px** (±4), padding 12px 20px, `border-bottom:1px solid var(--border-subtle)`, `min-width:980px`, and horizontal scroll inside the list container only (never on the page). Hover: `translateY(-2px)`, background `--surface-1`, `--shadow-2`, springing on `snappy`.

### 3.2 Expansion (click the row → morph)
The row morphs (§4.3) into the **full card** below it, full width. That card holds everything the row can't: the 120-bar chart with trigger, stop and target lines; the consequence line `If stopped −₹2,970 · 88 sh · if locked −5%: −₹1,279`; `Why 88 sh: …`; the management line; the catalyst and delivery flags; and Watch / Act / Skip. This is the only place the consequence and the actions appear.

### 3.3 Radar layout
Delete the 4-column family grid. Show **one list per family**, stacked, each with an Unidesk-style section header (`IPO Base  4  0 actionable  <gate note>`), collapsible, and the **largest actionable family open first**. Section counts must equal the rows listed. (Today the header says `30 names` while the columns say 62/59/300/11.)

### 3.4 Beginner row
Same component and same columns. Columns 4–10 switch to words (Unidesk `ud_row_crop_beginner.png`): col 4 `Top 29% · quiet volume`, col 5 `just above` / `needs +2%`, col 8 `roomy`, col 9 `reward 2× risk`. Row height is identical (±4px), and the Beginner meter labels contain no digits.

### ✅ Checkpoint K — card vs Unidesk ⛔ OWNER GATE
Capture `K_pro_rows.png`, `K_beginner_rows.png` and `K_expanded.png`, and place them **side by side with** `views/design_ref/v2/ud_row_crop.png` in one composite image (`K_compare.png`).

| Check | Threshold |
|---|---|
| column left edges across all rows (`alignmentAudit`, per column) | ≤ 1px |
| row height | 76 ±4px, Pro = Beginner |
| stop room value ≥ 0 on every row | 100% |
| stop room word agrees with stop band (roomy/OK ⇏ refuse; inside noise ⇏ wide) | 0 contradictions |
| `shares × entryPrice ≤ liqCapRs` on every sized row | 100% |
| rows with `rr` non-null that show it | 100% |
| overflow / overlap audits inside `.cand-row` | 0 |

---

## 4. Make the visuals visible (replaces first guide §7.2 amplitudes; adds landing and first-paint rules)

### 4.1 Landing and chrome
| Change | Spec |
|---|---|
| Beginner landing | **Tonight** opens with the heatmap as its hero (full width, height `min(62vh, 620px)`), the 30px regime word overlaid top-left on a translucent `--bg` plate, and the 3-line brief and shortlist below it |
| Pro default view | `flow` (store the last choice in `localStorage`; the first-ever load uses `flow`) |
| Chrome budget | everything above the first content pixel is **≤ 140px** at 1600×1000 (first guide Checkpoint H, not yet met: Pro radar content starts at y≈340). Collapse the sector pills, legend strip and filters into one 36px row plus the `View` popover. Move the surveillance banner into a status chip |
| Flow fit | the plot height fits the viewport: `H = innerHeight − chrome − footer(56px)`. The zero line is never below the fold |
| Breadth Command | 2×3 grid. Each instrument is ≥ 360×240, and gauges fill ≥ 70% of their box. Fix the ratio-dial label overlap (put the labels outside the arc, 8px clear). The XP dial is in the first screen at 1600×1000 |

### 4.2 First-paint choreography (one-shot, never looping; skipped under reduced motion)
| Screen | On first paint |
|---|---|
| Heatmap | tiles scale 0.85→1 and fade in 0→1 along `waveDelay(x,y,W,H,500)`, each on `smooth`; colours are final from frame 1 (values never animate) |
| Flow | particles start on the zero line of their column, then spring to their y on `smooth`, with a column stagger of 0–240ms |
| Breadth Command | needles sweep from the dial minimum to the value (`smooth`); the heartbeat line draws left to right over 700ms (clip-path), and the readout shows the final value from frame 1 |
| Radar rows | rows slide up 12px and fade in, 30ms stagger, first 12 rows only |

### 4.3 Amplitudes (raised)
| Effect | Old | New |
|---|---|---|
| Card / row hover | tilt 4° | lift −2px + `--shadow-2` + a 1px `--accent` 35% border (tilt removed from rows; kept at **6°** only on expanded cards and heatmap-tooltip cards) |
| Cursor spotlight | 160px, rest at 92% | **260px**, rest at **78%** brightness, on the heatmap and Flow |
| Magnetic hover | 3px / 24px radius | **6px / 40px** |
| Press | 0.96 | 0.94 |
| Heatmap hover | 1.06 scale | 1.10 scale + a 2px white 60% outline, with neighbours dimmed to 70% |
| Flow hover | 1.6 scale, 6px glow | 2.2 scale, 12px `--accent` glow; neighbours push 8px |
| Morph dim | page 0.98 scale, 80% | 0.96 scale, **60%** brightness + 2px backdrop blur |
| Regime bands (heartbeat) | 6% | 14% |

### ✅ Checkpoint V — visibility ⛔ OWNER GATE
Record 5-second first-paint videos (`V_beginner.webm`, `V_flow.webm`, `V_breadth.webm`, `V_radar.webm`) and a hover/morph clip (`V_interact.webm`). Pass the numeric budgets (fps ≥ 55 median, no long task > 50ms), then **send the clips to the owner and wait**. The owner's question is the test: "does it feel different from before?"

---

## 5. Chart fixes (drawer and expanded card)

| # | Problem (seen) | Fix |
|---|---|---|
| C1 | EMA seeded on bar 1 of a 40-bar buffer; the 20-EMA is unconverged on the left half | seed with the SMA of the first `period` bars and draw nothing before it, **or** ship `ema10/ema20` from Python over the full history (preferred, already noted in `indicators.js`) |
| C2 | 40 bars can't show a base-on-base or a 60-bar prior high (the `planTarget` source) | drawer and expanded card show **120 bars** when the builder has them; the card sparkline keeps 40 |
| C3 | right-axis tags collide (`Base box top`, `AVWAP`, `10-EMA`, `20-EMA` stacked over candles, ARVEE) | stack the tags in a right-hand lane with leader lines, min 14px apart; never on top of candles |
| C4 | `base start` and `Base box low` labels overlap candles | put the labels in a clear lane above/below the box (master §4, still open) |
| C5 | target line missing | draw a dashed `--positive` target line with the `2.1R` tag when `target` is non-null |
| C6 | mini-chart candles squashed flat when the stop is far away (BLUESTONE, FEDDERSHOL) | §3.1 col 3 rule: y-range from the candles, with an edge arrow for an off-range stop |

Verified correct as written: AVWAP (HLC3 × volume, cumulative from anchor), EMA recurrence `k = 2/(n+1)`, missing close → null.

### ✅ Checkpoint B2 — maths and chart
`node tools/test_levels.cjs` includes DMCC, BLUESTONE and HAVISHA from §2, plus an M5 sign fixture, and all pass. The chart for ARVEE, DMCC and BLUESTONE passes an `overlapAudit` of its price tags (0 overlaps), and the target line is present when `target` is non-null.

---

## 6. Order of work
M1–M6 → B2 → card rows (§3) → **K gate** → landing, chrome and choreography (§4) → **V gate** → chart C1–C6 → re-run Checkpoint H → rebuild last (§1.1).

## Risks
- M1 and M3 **shrink or refuse more setups**: expect more `wide` and `LOW LIQ` rows tonight. That is intended; it is the honest reading.
- The Unidesk row needs `min-width: 980px`. Below that width the list scrolls sideways inside its container, so a phone layout needs a separate stacked variant (out of scope here).
- First-paint choreography adds ~0.7s before a screen feels "settled". The values are final from frame 1, so nothing is withheld.
- `Unverified:` whether the Gate D heatmap approval happened outside the log. If the owner never approved it, treat Gate D as open.
