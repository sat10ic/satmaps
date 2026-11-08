# UX brief 10b — IPO, redesigned from the question up (visual template for every screen)

Owner, 8 Nov 16:05: "I see no improvements in usability, UI, UX, data viz… do you really think this IPO screen or EP screen is user friendly… do the data viz really make sense without adding to confusion". Correct. The round-10 IPO screen compresses the old panels into one viewport; its hero strip (133 grey dots on three rows by gain since IPO) answers no question a beginner has, and the two lists use range bars and "2/0" codes nobody can read. This brief replaces the top two-thirds of the screen with ONE question, ONE visual that answers it, and ONE list that says what to do. Everything else stays reachable in drawers (no datapoint wiped).

Same environment and rules as brief 1 (dev server 5197 untouched, no git, no secrets, RAM-bounded commands, work yourself) plus the coherence and polymorphic addenda. Reuse `plain.ts`, `HoverTerm`, `StateCard`, `HonestyLine`.

## The question this screen answers
**"Which new listings are worth watching tonight, and why?"**

## The screen (top to bottom; the first three blocks must fit 1600×1000 with nothing else)
```
nav · HonestyLine · compact StateCard line
HERO 26 px: "7 new listings are near a buy point tonight. 126 others are not."
14 px explainer: "A new listing is worth watching when it has rested after its listing run and is within 5% of its buy point (its highest close of the last 20 sessions)."

┌ HERO VISUAL: SEVEN SMALL CHARTS, one per name near a buy point (small multiples, 3–4 per row) ───────────────────────┐
│ each card 340×180: title "BONFIG · listed 10 days ago · +14% since the IPO price"                                     │
│   tiny price path since listing (close only, hairline), with three labelled rules drawn ON the chart:                 │
│     "IPO price ₹…" (grey dashed) · "buy point ₹… (highest close, 20 sessions)" (ink, solid) · today's close (dot)        │
│   a shaded band under the buy point = the 5% zone; the dot sits inside it, so the eye sees "close to the line"          │
│   one line under the chart: "1.2% below the buy point · rest: shallow (13% deep, 10 days) · volume drying up ✓"       │
│   verdict pill: Watch (IPO rules) · or Ready, untested · hover = the five checks as words                               │
│ the 126 others: ONE stacked bar under the cards, "126 not near a buy point: 68 resting · 40 rising · 18 falling"        │
│   (each segment opens that group's list in a drawer)                                                                    │
├ WHAT TO DO (table, the same seven rows): name · BUY AT ₹x · WRONG BELOW ₹y (−z%) · how far (1.2% to go) · why (one line) ┤
├ ▸ All 133 listings (the old board: range bars, chips, filters)  ▸ What changed since last week  ▸ IPOs leading before price  ▸ What usually happens after an IPO breakout  ▸ Learn │
└──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```
When zero names are near a buy point: the hero says "No new listing is near a buy point tonight. Wait." and the small multiples show the 4 closest instead, labelled "closest, not there yet".

## Data (all exists today)
- `ipo.json items[]`: `s, listed, age, issue, ldc/ldh/ldl, close, pivot (buy point), top, dist, shape, depth, since, bo, fast, inBase, checks, v, why, sme, kind`; `ipo_series/<SYM>.json` (o,h,l,c,v, ma21, ma50) for the paths; decisions.json IPO_WINDOW call words; `setups.json` selection for "Ready, untested".
- Near-buy-point rule = the existing `nearBuy` (ipoPlain.tsx); do not change rules.

## Chart rules (dataviz)
- Small multiples share one y-scale per card (% vs IPO price) and one x-scale (sessions since listing, 0 → today); ≤ 2 px hairline; ≥ 8 px dot; labels in words at the line ends, never a legend box; grid recessive; no colour except the shared ink/paper/rust; blue only on `data-act`.
- Every number names its window ("highest close, 20 sessions"; "+14% since the IPO price"); the "rest" words come from `shape`/`depth`/`since` via `plain.ts` ("shallow", "deep and wide", "too fast (V-shape)").
- No range bars, no "2/0" codes, no RESTING/RISING/FALLING rows on the face; they live in the "All 133 listings" drawer unchanged.

## 3-second gate (new, applies to every screen from now)
Before the report, write in the report: the question in one line; what a reader sees in the hero visual in three seconds without reading any sentence (one line); whether that answers the question (yes/no). If no, redesign before reporting. The orchestrator applies the same test on the capture.

## Loop and report
`check_screen.cjs ipo --round N` (continue numbering), `verify_ipo.cjs` updated (seven cards = nearBuy count; each card has three labelled rules; table rows = cards; stacked bar segments sum to 126; drawers), tsc, vitest; captures `r<N>_1600.png`, `r<N>_390.png` (cards stack 1 per row at 390). Report `_UX_IPO_V2_report.md` with the 3-second gate answers and the ledger (every element of round 10 → where it lives now). Work-log id `attr-satmaps-ux-ipo-v2-20261108-001`.


VISUAL STANDARD (8 Nov 18:50, binding): design/ux_overhaul/VISUAL_STANDARD_2026-11-08.md: text budget per face (textDensity <= 180 words), a visual per panel chosen by chart form, minimum visualsOnFace, the per-screen additions table, clutter removals; a round that lowers visuals on the face is rejected.
