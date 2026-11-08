# SatMaps Design V3 — Beginner-First Redesign

Status: PROPOSED (plan only — nothing here is implemented yet).
Supersedes the *layout* ambition of `DESIGN_COCKPIT_V2.md`; the cockpit views survive
as a Pro mode. Aligns with the findings of `REVIEW_COCKPIT_2026-09-16.md`.
Execution handoff: `HANDOFF_BEGINNER_REDESIGN.md`.

Attribution-ID: attr-satmaps-beginner-plan-20260916-001

---

## 0. The problem

SatMaps started as a colour-coded map of the market and grew into a 4-view cockpit
(cards, scatter, RRG, radar) with an 17-metric dossier grid, 11 toolbar controls,
regime substates, RS percentiles and Reactor scores. The independent review's
verdict applies doubly for a beginner: *"a cockpit needs memory and a funnel, and
SatMaps has neither."* The UI is four sibling tabs with no handoff between them; the
user re-does the filtering in their head at every step. A beginner cannot even start:
the landing view assumes they know what RS excess, rVol, breadth, EP, an ADR unit and
a Reactor are.

**Who the beginner is:** knows what a stock and a sector are; can read a price
chart's shape; does not know VWAP, RVOL, RS-ratio, RRG, EP, base width, or what a
"setup" is. They open the tool at night (it's an EOD tool) to answer four questions,
in order:

1. *What happened in the market today?* (and does it matter tomorrow?)
2. *Where is the action?* (which sectors/names, how strong, how unusual?)
3. *Is anything worth acting on — and what does history say about it?*
4. *If I act, what exactly do I do — and what would prove me wrong?*

Every design decision below serves these four questions. Everything that serves none
of them moves to Pro mode.

## 1. Evidence of the complexity (measured, not vibes)

- **Four sibling views** with unrelated vocabularies: `cards | scatter | RRG | radar`.
  A beginner must learn four grammars to use one tool.
- **Dossier drawer microstructure grid: 17 metrics on one panel** (close, day %,
  turnover, ADTV, rVol, delivery %, Reactor score, q-ratio, ADR %, move-in-ADR,
  1M RS, 3M RS percentile, distance to 52W high, circuit state, Strong Start, F&O
  status, trade plan HUD).
- **11 toolbar controls** (return window ×8, boxes, universe, theme sort, chip color,
  sector, industry, ETFs, Flow Replay).
- **Jargon census of the current HTML** (grep of `market_map_2026-09-16.html`):
  `breadth` ×308, `IPO` ×45, `regime` ×15, `BEAR/BULL/CHOP/NARROWING` ×24,
  `Reactor` ×7, `circuit` ×4, `RRG` ×4, `rank delta` ×2 — all unexplained on screen.
- **Review §3 confirmed defects that hit beginners hardest:** the drawer printed an
  *invented close price and invented trade plan* (§3.2, P0-fixed — must not regress);
  40–60% of radar rows are untradeable noise (§3.3); fabricated inputs fed
  institutional-looking outputs (§3.5); Flow Replay replayed the wrong axis (§3.8);
  the payload is 65% dead cargo (§3.11).
- **Calibration proved several visible metrics have no edge** (`CALIBRATION.md` §6):
  raw Day-1 EP chasing 43.1% win / −0.93% median; raw Squeeze 47.8%; raw MA Pullback
  45.2%; uncalibrated Theme Score uncalibrated opaque composite (figure withdrawn) with next-5-day returns. Showing a
  beginner a number we have proven meaningless is worse than showing nothing.

## 2. Design principles

1. **Answer first, evidence on tap.** Every screen opens with a plain-language
   sentence that answers its question. Numbers are the *supporting* layer, one tap
   away, never the headline.
2. **One question per screen.** The four beginner questions map 1:1 to four stops.
3. **The funnel is the product.** Each stop hands its selection to the next
   (regime → theme → setup → stock), exactly the funnel the review said was missing.
   No beginner ever has to filter twice.
4. **Zero jargon on beginner surfaces.** A word a beginner doesn't know either gets
   replaced by a sentence or gets a tap-to-explain. Enforcement is a test, not a
   hope (W0 jargon scan, same technique as the unidesk jargon-24→0 slice).
5. **Calibrated honesty over impressive numbers.** Any claim shown to a beginner
   carries its historical base rate from `CALIBRATION.md`, or it isn't shown.
   Proven-no-edge metrics are hidden from beginners entirely (§5 kill list).
6. **Guardrails beat freedom.** The tool volunteers what *not* to do (chop-day
   warnings, illiquidity, late-day chasing) before the user can hurt themselves.
7. **Pro is preserved, not deleted.** The cockpit views, dossier grid, and toolbar
   remain intact under a Pro switch — the owner's instrument panel. Beginner mode is
   the default landing; Pro is one click away. (Owner can flip the default; §9.)
8. **Offline charter holds.** All dynamism is client-side over embedded data
   (§6). No runtime APIs, no servers — the 2026-09-16 charter amendment stands.
9. **Payload shrinks, not grows.** Review §3.11 measured 65% dead cargo. Beginner
   mode must *reduce* what renders by default; every engine feature added must pay
   for itself (§6 budget rule).

## 3. Information architecture

```
                    ┌──────────────────────────────────────────────┐
                    │  Header: mode switch [Beginner ● Pro]        │
                    │  Weather strip: mood + one-line consequence  │
                    └──────────────┬───────────────────────────────┘
   BEGINNER (default)              │              PRO (existing, intact)
   ──────────────────              │              ─────────────────────
   S1 Tonight        ── next ──►   │              cards (as today)
     "What happened today?"        │              scatter
        │                          │              RRG
        ▼                          │              radar
   S2 Map            ── next ──►   │              + dossier drawer
     "Where is the action?"        │              + full toolbar
        │  (tap any chip)         │              + regime strip detail
        ▼                          │
   S3 Stock story    ── next ──►   │
     "What's the story, plan, risk?"│
        │                          │
        ▼                          │
   S4 Watch (shortlist) ────────── │
     "What deserves action tonight?"│
```

Flow notes:
- Arrows are literal buttons ("Where is the action? →"). The beginner never navigates;
  they are walked.
- Every S2 tap opens S3 pre-filtered to that stock. Every S3 "add to watch" feeds S4.
  This is the review's funnel, built.
- Pro mode renders the existing four views, dossier, and toolbar byte-for-byte in
  behaviour — the redesign must not regress them (W4 done-test).

## 4. Screen specifications (beginner surfaces)

### S1 — "Tonight" (default landing; replaces cards as the first thing seen)

- **Headline (generated sentence, builder-emitted):** one paragraph: market mood,
  breadth in words ("a bit more than half the market is in uptrends"), the day's
  leaders in words ("Metal and Power stocks led; IT lagged"), and one standout fact
  from the snapshot store ("Power has led 4 sessions in a row").
- **Market weather card** (regime, translated): `BULL/CHOP/BEAR` become
  **Good conditions / Wait-and-see / Danger** plus the *consequence* the review
  found missing: "Wait-and-see: breakout chases failed 52% of the time in the last
  126 sessions — favourites survive, chasers don't." The exact rates come from
  `CALIBRATION.md` §4 per-regime tables, embedded at build time.
- **Three callouts, not thirty numbers:** Breadth (as "X of every 10 stocks
  rising"), Biggest sector move, Unusual activity count ("N stocks traded on 3×
  normal volume").
- **Sector movers strip:** top 3 up / top 3 down sectors, tap = jump into S2 with
  that sector pre-filtered.
- **"New tonight" list:** setups that appeared today but weren't there yesterday
  (the review's single most valuable field, now computable from `history/`).

### S2 — "Map" (simplified cards)

- Same hierarchy the tool already renders (sector → industry group → industry →
  sub-industry → chips) — it's genuinely good (review §2 keeps-list). What changes
  is the *information per chip* and the header density.
- **Chip shows:** ticker, today's % move, one badge max (recoloured traffic-light:
  green = fresh high on heavy volume; amber = moving but ordinary; grey = quiet).
  Strong Start ★ survives; Reactor ⚡, Circuit !UC, IPO * move to tap-detail.
- **Card headers lose the stat spam** (member count, median move, breadth, turnover,
  RS excess, Reactor activity all hidden in beginner; they live in Pro). Header
  shows: industry name + one mood word derived from breadth ("strong", "mixed",
  "fading").
- **Tap a chip → S3**, not the 17-metric grid.
- **Interactions kept:** sorting, sector/industry filters — but reduced to three
  plain dropdowns: *Show me* (Everything / Big names only / Fresh highs),
  *Sort by* (Biggest winners / Most unusual volume / Freshest strength), *Window*
  (Today / This week / This month).

### S3 — "Stock story" (the beginner dossier)

Replaces the drawer for beginners; the full drawer remains in Pro. Four blocks:

1. **The story** (2–3 generated sentences): what happened today, how unusual the
   volume was ("3× a normal day"), the streak context from `history/` ("3rd day of
   buying", "first up day after a 5-day slide").
2. **The plan — only if a base actually exists** (P0 rule: never invent one):
   "Buy idea: above ₹1,240 (the top of its 3-week base). If it falls below ₹1,180
   (−4.8%), the idea is wrong. First target ₹1,375 (+10.9%, about 2.5× the risk)."
   Rendered as a labelled diagram on the existing LuxAlgo canvas chart — entry/
   stop/target lines drawn on real candles (§6.3), which also makes fabrication
   structurally impossible: no base, no lines, no plan.
3. **What history says** (calibration line, mandatory): the setup family's measured
   win rate and median forward return from `CALIBRATION.md` §3–§4, with the regime
   caveat ("in sideways weeks like this one, this pattern won 6 of 10").
   If the stock matches no calibrated family: "No history for this pattern — treat
   it as untested."
4. **Watch-outs** (guardrails): illiquidity ("thin trading — hard to exit, keep
   size small"), distance-to-pivot ("already +6% past the entry — chasing late
   historically halves the edge"), circuit/IPO flags, F&O availability in words
   ("can be shorted" / "cash only").

### S4 — "Watch" (the shortlist / tonight's checklist)

- Ranked, capped shortlist (top-8 capping invariant, `CALIBRATION.md` §7.2) of
  setup names that survive the quality filters — not the 40–60%-noise radar of
  review §3.3.
- Each row: name, one-line story ("broke 3-week base on 4× volume"), the
  calibration line, the stop level, and a checkbox. Checked items form a printable
  pre-market checklist.
- **Position size helper** (client-side, §6.4): "If you risk ₹2,000 on this trade
  (2% of ₹1L), buy N shares." Uses the §7.1 sizing spec, displayed for the owner's
  ₹1.5L account by default, editable inline.

### Guardrail banners (global, all beginner screens)

- Chop-day warning when regime = CHOP and setup quality is historically degraded.
- Late-day note driven by the client IST clock ("after 3:00 PM — new breakouts
  today have historically been poor holds overnight").
- Illiquid-day note when the filtered universe is dominated by thin names.
- Every banner states its evidence in one clause; none is decorative.

## 5. Metric tier policy & the kill list

| Tier | Where | Contents |
|---|---|---|
| **T1 — beginner headline** | S1–S4 headlines, chips | % move, volume-in-words, streaks, mood words, calibrated win-rate lines, plan levels |
| **T2 — beginner on-tap** | `<sat-word>` explainers (§6.2) | VWAP, RVOL, base, pivot, breadth, RS, delivery %, ADR — each with a one-sentence definition and its value |
| **T3 — pro only** | Pro mode views/drawer/toolbar | RS excess, Reactor, q-ratio, rank deltas, RRG internals, regime substates, theme sort, all 8 return windows |
| **KILL — hidden from beginners, marked experimental in Pro** | — | Uncalibrated Theme Score composite (uncalibrated opaque composite (figure withdrawn), `CALIBRATION.md` §6.4); raw Day-1 EP chase (43.1% win, §6.1) — delayed-EP (56.1%) is the promoted form; raw Squeeze without trigger (47.8%, §6.2); raw MA Pullback (45.2%, §6.3) |

**The dictionary** is the enforcement mechanism: one builder-side table mapping
every metric → plain sentence templates (EN), e.g.
`rVol: "traded {x}× the usual volume"` with bands (quiet / normal / busy / unusual
/ extreme). Beginner surfaces may only emit strings that pass through the
dictionary or are hand-written copy — the W0 jargon scan (grep beginner DOM
against the T1+T2 term whitelist) fails the build otherwise.

## 6. HTML5 engine opportunities (visual UX + trading)

The generated file is a self-contained app with embedded data — that is an engine,
and most of it is unused. Charter: everything below is offline, client-side,
zero-API. Budget rule from principle 9: any feature that grows the payload or
default render work must retire more than it costs.

### 6.1 Rendering & layout dynamics (visual UX)

- **View Transitions API** (same-document, Chrome-supported): the funnel steps
  S1→S2→S3 become animated morphs instead of tab swaps — one line of JS per
  transition, no framework.
- **CSS scroll-driven animations** (`animation-timeline: scroll()/view()`): the
  S1 story reveals section-by-section as you scroll; the weather strip shrinks to a
  sticky pill. Zero JS.
- **`popover` attribute + CSS anchor positioning** for tap-to-explain panels
  (T2 dictionary entries) — top-layer popups with no modal JS, focus-trap free.
- **`<details>/<summary>`** for tiered disclosure (story → evidence → raw numbers).
- **Inline SVG sparklines** per chip/row (path embedded at build; ~200 bytes each)
  instead of per-chip canvases — 2,900 chips stay cheap.
- **`content-visibility: auto` + `IntersectionObserver`**: off-screen cards render
  on demand — the single biggest fix for the 2,929-chip scroll problem and the
  65%-dead-cargo finding.
- **Virtual scrolling** for the Pro industry matrix table (P2 of the review).
- **`prefers-reduced-motion`** honoured globally (already a harness lesson in this
  repo); all FLIP/replay/transition effects degrade to instant swaps.
- **Web Components** (`<sat-chip>`, `<sat-word>`, `<sat-plan>`): define once in the
  template, emit everywhere — shrinks the duplicated HTML that produced the dead
  cargo, and makes the beginner/pro split a component attribute rather than two UIs.

### 6.2 The explainer engine (trading: education layer)

- `<sat-word term="rvol">` renders "3× the usual volume" inline; tap opens the
  popover with definition + where the number comes from + why it matters. The
  dictionary (§5) is the single source; builder compiles it into the file.
- Beginner tooltips are *contextual numbers*, not definitions alone: tapping
  "breadth" shows today's breadth, its 25-day range, and what the current level
  meant historically (per regime, from calibration).

### 6.3 The plan-on-chart engine (trading: see the trade)

- The dossier's LuxAlgo canvas (35-session candles) already renders; extend it to
  draw the **trade plan as geometry**: pivot line, stop line, target line, shaded
  risk (red) / reward (green) zones, and the 2.5R ladder. Only drawn when
  `baseHi/baseLo` exist — fabrication stays structurally impossible (P0-aligned).
- **Scenario cursor:** dragging on the canvas shows "if you enter here and it
  hits the stop, you lose ₹X (0.4% of a ₹1L account at 2% risk)" — live, client-side.
- **Analog finder** (needs `history/`, which now exists): the builder precomputes,
  per setup, the 3 closest historical analogs from the snapshot store ("Last 3
  times a name broke a 3-week base on 4× volume in a sideways market: +2.1%, +6.8%,
  −1.2% after 10 days"). Embedded as data; rendered as a small strip. This is the
  beginner version of the ML Lorentzian idea — real analogs, real outcomes, no
  black box.

### 6.4 Interactive tools (trading: act safely)

- **Position-size helper** (S4): pure JS, `qty = floor(risk₹ / (entry − stop))`,
  with the §7.1 account default and the top-8 cap as a visible constraint
  ("2 slots left in your top-8").
- **Session-clock guardrails:** `Intl.DateTimeFormat('en-IN', {timeZone:
  'Asia/Kolkata'})` + a one-tick timer drives time-of-day banners (opening range,
  15:00 chase warning, square-off reminder). Uses the viewer's clock only — no
  network, charter-safe.
- **Watchlist persistence:** `localStorage` for checked names, notes, and the
  beginner/pro preference. Offline, per-browser. Not a database — a notebook.
- **Print stylesheet** (`@media print`): S4 prints as a one-page morning checklist;
  `canvas.toDataURL()` exports a stock-story card as PNG for sharing.

### 6.5 Replay & motion (trading: build intuition)

- **Session replay scrubber:** the builder already persists `history/` snapshots;
  embed the last N sessions' rank/theme/breadth series and let a scrubber animate
  sector rotation across days (the fixed successor to the mis-axled Flow Replay of
  review §3.8). Pause on any day → the map shows that day.
- **Streak/lifecycle animations:** setup age ("day 3 of 5 in base") shown as a
  filling bar; rank deltas as eased arrows. Small, purposeful, reduced-motion-aware.
- **No decorative motion.** Every animation encodes data or state; anything else is
  cut by the payload budget rule.

### 6.6 Explicitly out of scope (charter)

A WebSocket/live-tick overlay (`WEBSOCKET_ARCHITECTURE.md`) would break the
2026-09-16 offline charter. Not in this plan. If the owner wants it, that is a
separate charter amendment decision — SatMaps would grow an explicit opt-in "live"
mode, and every beginner guarantee in this document would need re-verification
against it. Flagged, not designed.

## 7. Implementation waves (each independently verifiable)

| Wave | Deliverable | Done-test (DOM-verified, not screenshots) |
|---|---|---|
| **W0** | Dictionary + tier map + jargon scanner | Scanner runs against beginner DOM surfaces: 0 non-whitelisted jargon terms; every T2 term has a `sat-word` entry |
| **W1** | S1 Tonight landing (story, weather, callouts, movers, new-tonight) | Landing view = S1; every sentence traceable to embedded data (spot-check 10 claims against parquet); weather consequence cites a real calibration rate |
| **W2** | S2 Map simplification + chip traffic-light + plain filters | Beginner chip shows exactly ticker/%move/badge; card headers hide the 6 pro stats; 3 dropdowns replace 11 controls on beginner surfaces |
| **W3** | S3 Stock story + plan-on-chart + S4 Watch + size helper | No-base stock renders no plan (regression of P0 §3.2); plan lines drawn on canvas match HUD numbers; shortlist ≤ 8 rows; size helper math verified against a hand-computed case |
| **W4** | Mode switch, persistence, guardrail banners | Pro mode behaviour unchanged (existing `tools/inspect_*.cjs` all pass); localStorage survives reload; banners appear under mocked clock/regime data |
| **W5** | Perf + replay scrubber + analogs + print/export | Payload ≤ current (bytes) despite features; scroll jank measured acceptable; scrubber renders 10 sampled sessions with correct values; evidence pack at 1920×1080 |

Waves build on the review's P0/P1 which are already shipped (per `README.md` §1:
history store live, builder stateful). If any P0 regression is found (invented
price/plan reappears), all waves stop until fixed — stop condition in the handoff.

## 8. Constraints (canonical, unchanged)

- **One builder:** all beginner surfaces are emitted by `build_theme_matrix.py`.
  No second generator ever.
- **One tool per session,** regenerated in place, superseded files deleted.
- **Offline output:** zero runtime servers/APIs in the generated file (§6.6).
- **Inputs owned elsewhere** (`data/bhavcopy/`, `unidesk/eval/gateA/`): consume,
  never own.
- **Verification bar:** DOM reads are evidence; screenshots are not. Existing
  `tools/inspect_*.cjs` pattern extended per wave.
- **Calibration is the truth source:** beginner claims may only cite rates that
  exist in `CALIBRATION.md`; if a claim has no calibrated backing, it is not made.

## 9. Open decisions for the owner (plan proceeds on recommendations)

1. **Beginner = default landing, Pro one click away** (recommended). Alternative:
   Pro stays default — then S1 must be reached in one tap from it.
2. **localStorage watchlist** (recommended: yes, offline-only).
3. **Live mode** — out of scope; requires a charter amendment decision (§6.6).
4. **₹1.5L as the default account size** in the size helper (from
   `CALIBRATION.md` §7) — confirm or change.
