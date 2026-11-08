# Addendum — target/R:R fix, and the card quality bar

Author: Claude Opus 5 · Date: 2026-09-22 · Attribution-ID: `attr-satmaps-addendum-targets-card-20260922-016`
Amends `BUILD_GUIDE_V1_REDESIGN_2026-09-22.md` §2.1 (planTarget) and §3 (card), and `V1_MASTER_2026-09-22.md` §2.4.
Measured on `market_map_2026-09-22.html`.

---

## 1. What the coding agent got right (verified)

All five modules exist, are inlined by the builder (`build_theme_matrix.py:4999-5027`) and are reachable in the artifact: `motion.js` (1,111 lines), `heatmap.js` (1,127), `breadth_flow.js` (1,866), `breadth_command.js` (1,287), `card.js` (943), plus `tools/visual_audit.cjs` (1,185) and `tools/test_levels.cjs` (255), with checkpoint folders from `00_baseline` through `C2`.

- `flow` and `breadth` view buttons exist; the scatter is gone.
- The Beginner **Map** step renders the treemap (`#hm-canvas`), and it reads like the Finviz reference: nested sectors, 1px gaps, flat colours, bold tickers.
- Breadth Flow renders sector columns with violin density, beeswarm particles, a zero line, a lens selector, Play, a shortlist toggle, and an honest count line: `2,573 rows shown · 2,550 plotted + 0 in trays · 23 excluded (unmapped 17 / lookup failed 6)`.

**Conclusion: the build guide worked.** The remaining problems are a specification error of mine (§2) and a quality bar I under-specified (§3).

---

## 2. The R:R defect — my spec caused it

### 2.1 Evidence (live, 09-22 build, 931 plans with a target)

| Measure | Value |
|---|---|
| Plans with **R:R exactly 1.00** | **266 of 931 = 29%** |
| Rows where `planPivot == baseHi` **and** `planStop == baseLo` | **622** |
| Median R:R — BASE_ON_BASE (n=382) | **1.00** (52% of them exactly 1.00) |
| MA_RECLAIM (n=63) | 1.00 (41% exactly 1.00) |
| IPO (n=56) | 0.99 (32% exactly 1.00) |
| HVC_RECLAIM (n=125) | 0.96 (26% exactly 1.00) |
| FLAT_BASE_CHEAT (n=9) | 0.89 |
| AVWAP_PP (n=5) | 0.71 |
| EP_AHEAD (n=1) | 0.16 |
| Healthy families | UNDERCUT_RALLY 5.32 · UNVERIFIED 2.21 · EP 1.85 · SQUEEZE 1.79 · MA_PULLBACK 1.59 |

Worked example, `AAKASH`: pivot 9.98, stop 8.18, target 10.60 → **R:R 0.34**. The tool published it.

### 2.2 Root cause

My build guide §2.1 said: *"structural target: the highest high of the 60 bars before the base if above the pivot; else the measured move `pivot + (baseHi − baseLo)`"*. The coder implemented exactly that (`build_theme_matrix.py:2985-2997`). Both branches are wrong:

1. **The measured-move fallback is an identity.** When the family's stop *is* the base low and the pivot *is* the base high — true for 622 rows — then `target − pivot = baseHi − baseLo = pivot − stop`, so **R:R is mechanically 1.00**. It carries no information.
2. **The "prior 60-bar high" branch is unbounded below.** If the nearest prior high sits just above the pivot, the target is a few percent away against a wide stop, producing 0.1–0.9 R:R plans.
3. **Entry-state re-planning compounds it.** When price has run past the pivot, `entryPrice = px` correctly shrinks the reward, so extended names publish sub-1 R:R (`20MICRONS` 0.76, `AAREYDRUGS` 0.70).

The arithmetic in `levels.js:173` is correct: `rr = (target − entryPrice) / (entryPrice − stop)`. The inputs were wrong.

### 2.3 The fix: a target **ladder**, not one rule

Replace the §2.1 target block with this, in the builder:

```
Build an ascending list of candidate targets above entryPrice:
  c1  each prior swing high above entryPrice (pivot highs of the last 250 bars,
      a bar whose high exceeds the 5 bars either side), nearest first
  c2  the 52-week high (dist52Hi), when above entryPrice
  c3  measured move: entryPrice + (baseHi − baseLo)
  c4  ADR projection: entryPrice + k × adr20% × entryPrice, k = 4 (swing default)
  c5  round-number magnets above entryPrice (next 50/100/500 step) — tie-breaker only

Choose the FIRST candidate that yields rr >= minRR, where
  minRR = 1.5 (standard profile) | 2.0 (aggressive profile)
If none qualifies:
  target      = the highest candidate available
  rrShortfall = true              → the card shows "thin overhead: best target only x.xR"
  NEVER drop the plan for this. It is a flag, not a gate (V1_MASTER §2.7).
Always: target > entryPrice. If no candidate is above entryPrice, target = null,
  flag "no overhead level found", and show the R-ladder instead (§2.4).
```

**Also emit, per row:**
- `targetSource` — which candidate won (`swing-high` / `52w` / `measured` / `adr-proj`), shown on the card as `target ₹X (prior swing high)`.
- `overheadR` — distance to the **first** resistance in R, even when a farther target is chosen. This is the honest "how much room before it fights" number.

### 2.4 Swing traders trail, so show an R-ladder too

A single fixed target is not how these trades are managed. On the card, under the plan, show:

```
 1R ₹312   2R ₹336   3R ₹360        first overhead ₹318 (1.2R)
```

R-multiples are computed from entry and stop and are always defined. The named target becomes a *reference*, not the promise.

### 2.5 Acceptance tests (add to `tools/test_levels.cjs`)

| Test | Expectation |
|---|---|
| No plan may have `rr` exactly 1.00 by construction | share of plans with `|rr − 1.00| < 0.005` **< 5%** (was 29%) |
| Every family's median R:R | **≥ 1.3** |
| `AAKASH`-style case (pivot 9.98, stop 8.18) | target picks a candidate giving ≥ 1.5R, or flags `rrShortfall` with `overheadR` shown |
| `target > entryPrice` | 100% of non-null targets |
| Degenerate check | for rows where pivot == baseHi and stop == baseLo, `target ≠ pivot + (baseHi − baseLo)` unless that value clears minRR |
| R-ladder | 1R/2R/3R present on every card with a plan, including when `target` is null |

---

## 3. Why the card still isn't Unidesk-grade

Current card (`ARVEE`, live text): rank, symbol, price, change, four lights, `d4`, `THIN`, sector, theme, `base on base`, catalyst line, delivery, `RS63 97 · rVol 11.7× · ADR 6.0% · ADTV ₹5L`, the refusal reason, then meters. The **content** is right. Three things keep it below the reference:

### 3.1 Defects still present

| # | Defect | Evidence | Fix |
|---|---|---|---|
| D1 | **Stop room shows a negative ADR** | `stop room −0.8 ADR` | stop room is a *distance*, always positive. Negative means price is below the stop, which is a different state: render `price below stop — plan void` |
| D2 | **Liquidity line reads as a contradiction** | `liquidity ₹9.4k of ₹5.0k` | state it as a cap: `position ₹9.4k · cap ₹5.0k (1% of ADTV) — over cap`, and colour it as a breach |
| D3 | **No R:R and no R-ladder on the card** | absent from the card text | add the row from §2.4 |
| D4 | **Cleanliness renders `—` with no reason** | `cleanliness —` | every blank states its reason (`chop score not computed`) |

### 3.2 The quality gap: it's typographic, not structural

Unidesk's row reads better because of four things the guide didn't pin down:

1. **A strict column grid.** Every row's cells begin at the same x. The current card is a stack of free-flowing lines, so the eye has no rails. **Fix:** a 12-column grid inside the card; every number cell right-aligned and `.num`; the same field at the same x on every card.
2. **Three weights, not nine colours.** Unidesk uses `--ink-1/2/3` plus one accent, and lets *weight* and *position* carry hierarchy. The card currently leans on colour. **Fix:** cap the card at 4 text colours: primary, secondary, muted, one state colour.
3. **Breathing room.** Unidesk pads rows to ~14px vertical rhythm. The card packs 9 lines with ~4px gaps. **Fix:** 8px between logical groups, 4px within a group. Fewer lines: merge sector+theme, merge catalyst+delivery.
4. **One glance-anchor per card.** In Unidesk it's the symbol plus the mini-chart. Here five elements compete at similar weight. **Fix:** symbol 15px/700 and the chart are the anchors; everything else steps down at least one level.

### 3.3 Add these to the visual audit (they were missing)

| Check | Threshold |
|---|---|
| `alignmentAudit` for every numeric cell class across all cards | ≤ 1px deviation |
| distinct text colours per card | ≤ 4 |
| distinct font sizes per card | ≤ 4 |
| vertical gaps: between-group vs within-group | ratio ≥ 1.8 |
| `textCount(card, /—/)` without an adjacent reason string | 0 |
| **side-by-side parity**: render `ud_row_crop.png` and the current card crop at the same width | answer 6 questions below in the log |

**Parity questions** (answer yes/no in the log; three "no"s means iterate):
1. Do the numbers form visible columns?
2. Can you find the entry, stop and size in under two seconds?
3. Is any value repeated?
4. Does any blank lack a reason?
5. Are there at most four text colours?
6. Is there one obvious anchor per card?

---

## 4. Why "it doesn't feel cool" even though it shipped

The signature features are built but **buried and muted**:

1. **Discoverability.** `flow` and `breadth` sit as small text buttons among seven others; the heatmap only appears at Beginner step 2. **Fix:** make `flow` the default Pro view for one session, and add a one-line caption under each view's title stating what it answers.
2. **The flow view is monochrome by default** (`lens: None`), so 2,550 particles render as grey dots. **Fix:** default the lens to *day return* (the same diverging scale as the heatmap), so the columns are immediately red/green, and raise the particle radius floor from 2px to 3px.
3. **Density glow too faint** to read as shape. **Fix:** violin opacity 8% → 14%, and draw a 1px median tick per column.
4. **No motion on arrival.** The spec's staggered spring entry is what makes it feel alive. **Fix:** on first render of flow and heatmap, animate from a flat zero line (flow) or from uniform grey (heatmap) into position over ~600ms, once.

---

## 5. Instruction lessons (for my next guide)

1. **A formula that can degenerate must be tested for degeneracy.** I gave a target rule whose two branches collapse to R:R = 1.00 for the most common family. The guide's fixture table never asserted a *distribution*, only individual cases. **Now added:** "share of plans with R:R ≈ 1.00 < 5%", and "median R:R per family ≥ 1.3".
2. **Numeric checkpoints don't capture craft.** Every Phase C check passed while the card still read worse than the reference. **Now added:** side-by-side parity questions and typographic limits (colours, sizes, rhythm, alignment).
3. **"Built" is not "reachable".** Specify the default view, the entry point and the caption for every new surface, not just its implementation.
4. **Specify the resting state, not only the interaction.** The flow view's default lens, particle size and glow opacity determine the first impression, and none of those were in the guide.

---

## Risks

- **`Verified`:** every number in §2.1 and the module inventory, read from the live 09-22 build.
- The §2.3 ladder will **raise** published targets, so expect R:R to rise and some plans to gain an `rrShortfall` flag. That is the point: the flag is information, never a block (V1_MASTER §2.7).
- `minRR` of 1.5 / 2.0 is a starting value; the §2.6 backtest should set it per family.
- **`Unverified:`** I have not re-run the Phase D/E checkpoints on the 09-22 build; the flow and heatmap observations here are from two screenshots at 1600×1000.
