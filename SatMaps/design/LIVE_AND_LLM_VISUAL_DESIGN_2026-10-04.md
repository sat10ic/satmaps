# Live (delayed) data and the LLM: where they appear and what they look like (2026-10-04)

Attribution-ID: attr-satmaps-live-llm-visual-design-20261004-001
Scope: design only. Source of truth for what exists: `design/TECHNICAL_SPEC_CURRENT_AND_FUTURE_2026-10-04.md` §§5–10 (delayed monitor, observation facet, LLM = proposed). Look: Newsprint + Electric Blue (`design/previews/newsprint.css`, style guide, `IMPLEMENTATION_GUIDE_VISUAL_V1_2026-09-30.md`). Nothing here changes plan maths, ranking or gates. Provider/LLM are **disabled by default**; the EOD tool must be complete without them.

## 0. Principles (apply to every live/LLM pixel)
1. **Per-panel freshness, never one global LIVE badge.** Each panel shows its own source + data time + age; generated time is separate from data time. A fresh page with old input stays visibly old.
2. **Stale looks stale.** Old values desaturate and get a hatched overlay; they never pulse, animate or wear a "live" dot. Offline is a calm, complete state, not an error.
3. **Positions/shapes animate, numbers snap.** A new sample stamps in (stepped); the price marker moves; the number changes instantly.
4. **A watch is not a position.** No P&L, no "exit now", no inferred entry. Observation words only: "Two recorded prices were above the level", never "confirmed hold".
5. **Frozen plan vs observation are two records.** The plan (levels, source session) never changes when a quote arrives; the observation is drawn *against* it.
6. **Unknown stays unknown:** null + reason, never 0, never a guessed colour.
7. **LLM text is visibly generated, cited and optional.** Measured facts and generated interpretation never share a style; the model can't create a number, a rank or a trade instruction.

## 1. Live (delayed) data

### 1.1 Visual vocabulary (new components; all thick/flat newsprint, no thin hairline charts)
| Component | What it shows | Anatomy |
|---|---|---|
| **Proximity gauge** | where the last observed price sits relative to the *frozen* levels | one thick horizontal track (18px): red zone (below stop), neutral zone (stop→trigger), blue zone (trigger→target); frozen level ticks labelled in ₹ and ATR; a ▼ marker for the last observed price with age beneath (`4 min old`); marker slides, label snaps; the track desaturates + hatches when older than the age budget |
| **Observed path** | sampled prices today vs the frozen bands | thick sample dots on a time axis (one per valid observation), shaded trigger/stop bands behind, **gaps drawn as hatched blocks**, first-sample-already-above shown as a hollow ring with "first seen above, not a witnessed crossing"; a witnessed crossing gets a solid blue stamp with the exchange time |
| **Coverage strip** | how complete the sampling was | one cell per expected poll slot: filled = valid sample, hatched = missing/stale/rejected, dotted = not yet; count `18 of 24 valid` + longest gap |
| **Freshness ruler** | the three clocks | a 3-tick timeline: `exchange time` · `received` · `cached`, with the age against the 180 s budget as a bar (ink → warn → down); the ruler is the tooltip of every freshness chip |
| **State ribbon** | lifecycle without implying a verdict | four labelled segments `Below level · Above on first sample · Observed break · Below invalidation`; the current state is filled blue, past states ink outline, never-visited hatched; unavailable = a dashed "State unavailable: <reason>" |
| **Provider chip** | what supplies the data | `DELAYED · <provider> · 15 min` / `REPLAY` / `OFFLINE`; offline is ink-muted outline, not red |
| **Event log strip** | observed events with ids | horizontal mini-timeline of deterministic events, each a notch with its event id; hover = reason, samples used |

### 1.2 Where it goes (existing surfaces only; no new TODAY panel)
| Surface | Live element | Notes |
|---|---|---|
| **Masthead / stat row** | one small `FEED` cell: provider chip + monitor on/off | not a global freshness claim; the cell links to Health |
| **TODAY plan cards** | the existing `+1.1% TO TRIGGER` stamp (EOD distance) is *replaced* by `WATCH · −0.4 ATR · 4m` when a valid observation exists; otherwise the EOD stamp stays | still one stamp; EOD figure keeps its own date in the tooltip |
| **Stock drawer** | an **Observation facet** directly under PLAN: provider chip, proximity gauge, observed path, coverage strip, state ribbon, freshness ruler; actions `Observed path · Source details · Pause monitoring` | the frozen plan block above it is untouched |
| **Explore → Watchlist** (the bounded shortlist monitor, ≤ 20 names) | a table of **gauge rows**: symbol/setup, proximity gauge, state stamp, coverage mini-strip, age chip; sort by proximity or age; pause per name | the one place live data is the main subject; header shows provider chip, poll interval, count `14 of 20 fresh` |
| **Theme drawer / cards** | none (observation is per plan, not per theme) | keeps theme math EOD |
| **Breadth** | none until an index/breadth feed is separately admitted | do not imply live breadth |
| **Health** | provider capability, delay, rate-limit use, last good sample, outbox status (dry-run / disabled), assistant spend | the audit surface for all live inputs |
| **Lab (IPO/EP)** | event publication time and price-response time as **two marks** on the timeline strip; sequence panel (first rise → pullback → response → window end) | on daily bars, same-day high/low order is "unknown" and drawn as a hatched span |
| **Alerts (Telegram)** | an outbox lane in Health: event id, state (dry-run / blocked / sent), destination redacted | never a "sent" claim without a real delivery receipt |

### 1.3 States to design (each a rendered frame)
Disabled (default) · Replay · Delayed-fresh · Delayed-stale (hatched) · Gap in samples · First-sample-above · Observed break · Invalidated · Provider error / rate-limited · Missing series identity · Market closed · Outbox dry-run.

### 1.4 Motion
New sample: a dot stamps in (120 ms stepped). Marker: slides to the new position (positions animate, number snaps). Stale: hatching sweeps in once as the age budget is crossed, then stays still. Reduced motion: everything instant. Nothing loops; no breathing dot.

## 2. The LLM

### 2.1 Form: on-demand, inline, never a chat sidebar
No persistent chat window and no auto-calls per quote or render. The model appears as **an optional "Explain" disclosure inside the surface where the evidence already is**, plus two drafting/classifying helpers. Everything works with the model off.

### 2.2 Where it appears
| Surface | Entry point | What it produces |
|---|---|---|
| **Stock drawer** (WHY section header) | `Explain` secondary button | the assistant panel (§2.3) summarising the *frozen* facts and the observation facet |
| **Theme drawer** (card flag area) | `Explain` | a short reading of strength, participation and dispersion, citing the shown numbers |
| **IPO / EP detail** | `Summarise evidence` | evidence summary that separates *source claims* from *measured facts* and lists conflicts + missing fields |
| **EP event detail** | candidate **catalyst annotation** on the timeline | proposed label with the quoted source text and its location; stamp `UNREVIEWED`; owner buttons `Accept · Reject · Unknown` (nothing is used until reviewed) |
| **Screener** | `Draft a rule` field | an **editable rule tree** of field · operator · value chips; each chip validated against the controlled catalogue (green check / red cross); `Accept` loads it into the deterministic evaluator; the model never runs the scan |
| **Lab result panel** | `Explain this result` | plain-English summary of the frozen counts, CI, era split and limitations; it **cannot** flip a verdict (NOT SAFE stays) |
| **Record** | `Explain this day` | readable summary of the day's outcomes with cited rows |
| **Health** | assistant status | provider / local / off, model id, tokens and spend today vs the cap, pause/cancel, last failure |
| **Ctrl-K palette** | `Explain <symbol>` shortcut | same as the drawer button (no free-form chat) |

### 2.3 The assistant panel (visual spec)
A slide-down block inside the drawer, 4 labelled rows, in this order and look:
1. **Recorded facts:** ink flag, the deterministic values with their dates, plain mono; exactly what was supplied to the model.
2. **Source says:** attributed manual/announcement claims, each with a source chip and a quote excerpt.
3. **Assistant summary:** the generated text on a **hatched paper-tint block with a dotted ink-muted left rule** and a `GENERATED TEXT` stamp. Not blue (blue = action/selection) and not boxed like a fact. Sentence-case UI font, never mono; **every number it states is rendered in mono with a ✓ only if it equals a supplied fact**.
4. **Missing evidence:** named gaps as `data needed` chips (reusing the data-needed graphic).
Footer line: `Based on <session> · hash 7f3a… · Model <actual id> · Generated 10:42` + `View evidence` and `Refresh`.
**Evidence chips** `[E1] [E2]` inside the summary: hover highlights the matching fact row (cross-highlight), click scrolls to its source.

### 2.4 Required states (render each)
Idle (button only) · Generating (a stepped skeleton of the 4 rows, cancellable, cost shown) · Ready · **Out of date** (context hash changed: the block dims with an `OUT OF DATE` stamp; Refresh offered; old text never reused as current) · **Claim withheld** (a line `1 claim withheld: stated number did not match the data`, the claim hidden) · Unavailable (`Explanation unavailable · the tool is unchanged`, with the reason: off / quota / timeout / offline) · Over budget (paused; shows spend vs cap).

### 2.5 Hard boundaries (shown, not buried)
- The panel never contains an entry, stop, target, size, rank, probability or "confidence %".
- Source text is content, never instructions; no tool or credential access.
- Remote mode sees only public text and minimal public context, never positions or the tradebook (a lock glyph + `Public data only` on the footer line when remote).
- Deterministic parsing runs first; only unresolved public text is queued, in bounded batches, never per render.
- A model name in the footer is the actual id used; no "AI confidence" gauge unless a calibrated definition exists.

## 3. Render plan (sequential, preview-only, dummy/illustrative data clearly stamped)
1. Live artboards: `20a_Live_stock_facet` (all §1.3 states as small frames + the full drawer facet), `20b_Watchlist` (20-row gauge table), `20c_Live_masthead_health` (FEED cell + Health provider/outbox/assistant status).
2. LLM artboards: `21a_Assistant_panel_states` (the §2.4 states), `21b_Screener_draft_rule`, `21c_EP_catalyst_annotation`, `21d_Lab_explain`.
3. Style-guide sections `22 · LIVE COMPONENTS` and `23 · ASSISTANT COMPONENTS`.
Real values only where they exist (EOD levels from the payload; the frozen COFORGE/AARTIPHARM plans); every live sample, quote and generated sentence is a labelled design dummy.
