# THEME HEAT, HYBRID — isometric + cards, one selection state
**Design doc · 2026-09-21 · attr-satmaps-themeheat-design-20260921-199 · for the Themes page**
Owner question: *"how can the heatmap be designed in a way..both isometric and cards..to do a visual and granular level check..of emerging thematic and sub industry level play for smart money?"*

## 0. The honesty line (non-negotiable, already the desk's own words)
The view surfaces **participation & structure evidence** — proxies over real inputs (rVol/ACCUM are
participation proxies, *never institutional intent*; the honesty badge says this and the view repeats
it). "Smart money" reads here as: where participation, strength and base-building are concentrating,
and what is *changing* — never a claim about who is buying.

## 1. Job to be done
At a glance: **which sub-industries are emerging** (not just strong today), then **granular check in
≤2 clicks**: the numbers behind the theme, its constituents, and the linkage to the night's
selection. The map gives geography; the cards give the audit trail; one selection state binds them.

## 2. Two layers, one state
**Layer A — the map (isometric atlas).** Territories = industries (top) / sub-industries (drill).
Existing encodings stay: extrusion height = strength, hatch = momentum pattern, area = cohort
weight, fog = no observation, ineligible ring. Additions, all word-carried:
- **Emergence notch** — a corner tick on territories whose ΔRS63pp (5 sessions) and breadth trend
  are both positive; hover says "climbing +18pp in 5, breadth 62→71%".
- **Catalyst flags** — ▲/○ glyphs when the sub-industry holds EP/IPO names (E1 store), with words.
- **Scouted transition** — a node leaving fog prints a one-turn "scouted" glyph (new observation).

**Layer B — the cards (granular check).** The theme matrix becomes sub-industry **cards** (one per
row today: 13 rows / 32 cells / 8 groups): name + RS63 pp + ramp cell; **emergence strip** (5
worded metrics); constituent **mini-tickets** (px, % to pivot, honest state word) that pin/dossier
on click; the whole card selects the theme.

**The binding.** `state.selTheme` already exists. Map→card: clicking a territory selects its card
(recede-not-disappear already ships). Card→map: selecting a card lifts its territory and dims the
rest. Both feed the right-hand inspector — **the inspector shows the SELECTED sub-industry** (its
strip + leaders); the pinned *name* card appears only when a name is selected. That is the fix for
"why is BAFNAPH showing up everywhere" — the pinned candidate stops hijacking every surface.

## 3. The emergence strip (deterministic, from frozen stores, all declared)
| metric | source | words shown |
|---|---|---|
| ΔRS63 pp (5d) | metrics payload (rs63 pp history per sub-industry) | "climbing +18.4pp in 5" |
| breadth — % constituents above 20-DMA | bars pane (33 sessions) | "62% above the 20-DMA" |
| coil/tight count | RMV bands (TIGHT/ULTRA) + base depth ≤ declared line | "3 coiling (RMV 13.9 tightest)" |
| participation median (ACCUM proxy + net pressure) | reactor payload | "activity 4.1 median — participation proxy" |
| catalysts | E1 store | "2 EP · 1 IPO in this sub-industry" |

A declared **EMERGING** word state (uncalibrated composite of the five) may be shown but **never
ranks or filters anywhere** until it passes the V31 evidence ladder — same rule as every composite.

## 4. Layout (1258–1440 wide, 8px face)
```
THEMES  [isometric|plate]                    ┌────────────┐
┌─ atlas (taller: ~520px) ─────────────────┐ │  INSPECTOR │
│  territories + emergence notches         │ │ selected   │
└──────────────────────────────────────────┘ │ sub-industry│
┌─ sub-industry cards (grid 2×) ───────────┐ │ card: strip │
│ [card][card][card][card]                 │ │ + tickets   │
└──────────────────────────────────────────┘ └────────────┘
```
Cards stay compact (kill the repeated column headers; one card = one block; 8px labels, 16px name).

## 5. Build slices
- **H1** — cards from today's matrix rows (pure re-layout; tags unchanged) + inspector follows
  selection. *(Fixes BAFNAPH-everywhere with it.)*
- **H2** — emergence strip metrics into the metrics pipeline + tests (deterministic).
- **H3** — map cues (notch, catalyst flags, scouted glyph) + map↔card sync.
- **H4** — EMERGING word-state declared, ledgered, display-only.

## 6. Absences / disclosures to carry on the screen
- Participation proxies: no intent claim, stated once at the top of the view.
- ΔRS63 reads over the desk's frozen pane (33 sessions), not full history.
- EMERGING is uncalibrated until promoted; it changes nothing it is not allowed to change.

---
Ships inside the existing Themes page; reuses `#atlas`, `#theme-heat`, the inspector, the legend,
the trail, `state.selTheme`. Nothing here adds a filter, a rank, or a reward.
