# SatMaps overhaul v2 — direction, not tweaks

Status: for owner decision · 8 Nov 2026 20:00 · written by the orchestrator after the owner's challenge ("rotating around the same screens with tweaks… why no major overhaul… I just don't want AI slop design").

Markers: Certain / `Likely:` / `Assumption:` / `Unverified:`.

---

## 1. Why it became tweaks (owned, not excused)

Certain, from the record:

1. **Owner rule 1 Nov: "merging 12 → 5 tabs killed my app; never remove or merge screens, panels, stock card without explicit OK."** I read that as "keep the 12-tab information architecture" and worked inside it. Result: every brief = same screen, same panels, new words, one hero visual. That is a restyle, not an overhaul.
2. **Owner rule 26 Oct: brutalist newsprint identity, "preview before any restyle".** I treated the grammar (black section bars, chip rows, mono tables, stamps) as part of the identity. The palette is the identity; the grammar is what makes every screen look like a data report.
3. **Order 8 Nov 12:20: "UI/UX overhaul only… no datapoint wiped."** I turned "no datapoint wiped" into a per-screen datapoint ledger (480 rows) and optimised for keeping rows, so screens stayed panel-shaped around the old data groupings.

The polymorphic data layer shipped today (graded 0–100, L0–L7 backdrop, transitions, absorption, lane `state_used`, mother/child), but the UI shows it as one word in a compact state card. The information architecture is still by **data source** (TODAY = themes file, MAP = treemap file, FLOW = flow file, EP = EP file…). The polymorphic model is a **state machine**: where is the market → what works in that state → who qualifies → how much → manage. Nothing on screen is laid out in that order. That is the gap, and no amount of per-screen polish closes it.

---

## 2. What the overhaul is

**One state-driven desk, with the 12 existing screens kept as drill-downs underneath it.** Nothing is removed (owner rule stands). The desk becomes the first screen of the day and every existing screen gets the state as its backdrop and filter.

### 2.1 The desk (new home, one viewport at 1600×1000, one scroll at 390)

Five blocks, in the method's order, each a visual first and words second:

| # | Question (beginner's words) | Hero visual (continuous, not chips) | Data already in payloads |
|---|---|---|---|
| 1 | **Where is the market?** | Phase ribbon: last 120 sessions as one band coloured by L0–L7 backdrop, transitions as ticks, today at the right edge; absorption as a thin gauge under it; one sentence from `backdrop_sentence`. | `market_state.json` backdrop, transitions, absorption, phase, vol, days_since_flush, calendar (Muhurat flag) |
| 2 | **What works here?** | Lane × state heat matrix: rows = lanes (incl. four teacher lanes), columns = states; cell shade = ledger mean R in that cell, cell size = n; today's column outlined; a cell reads "Not enough proof yet" when n < 20. | lane ledgers, `lab_provenance.json`, `snipe_ledger_summary.json` byState, `state_used` |
| 3 | **Who qualifies tonight?** | Graded strip: every candidate as a dot on a 0–100 axis, four sub-score ticks under each top name; mother/child: theme ribbon on top, member stocks as dots beneath, footprint buyers as filled dots. | `setups.json stocks[].graded`, `deskBoard[].graded`, presence footprint incl. DVWAP120, themes |
| 4 | **How much?** | Size dial: base × mood × evidence × brake drawn as four stacked segments ending at the size; "Copy order" button; blue only here (ACT). | sizeWord inputs, brake, profile |
| 5 | **What do I hold, and when do I leave?** | Holdings as small multiples vs the state ribbon; exit rule as a line on each. | holdings, lanes' exit rules |

Each block has one "open" link into the existing screen that holds the depth (block 1 → MARKET, 3 → SETUPS/COMMAND, etc.). Depth stays where it is; the desk answers first.

### 2.2 Every existing screen gets the state

- A one-line **state band** under the masthead (same ribbon, 40 px tall) on all 12 screens, so the state is never out of view.
- Every list and chart on a screen is **conditioned on the current state** by default ("in this state · last N sessions"), with a one-click "all states" view. Today the screens show pooled numbers with `state_used` buried.
- Verdict words carry the mood (already in `plain.ts`); the backdrop colour is the same across all screens.

### 2.3 Visual grammar v2 (the part newsprint was blocking)

Keep (identity): paper/ink palette, Electric Blue reserved for ACT, mono for numbers, the wordmark, flat surfaces, rules not shadows.

Drop (grammar): black solid section bars as the universal header; chip walls; number tables as the primary view; stamps/pills as the way to say a state; uppercase mono labels on everything; toggles to switch "views".

Add: continuous encodings (ribbons, heat matrices, dot strips, slope lines, small multiples); exactly one hero per block; typographic hierarchy from size and weight, not from boxes; motion only on state change (ribbon extends, matrix column shifts).

Models to borrow from (not copy): Financial Times / Economist graphics desks (one chart, one sentence, restrained colour), Tufte's sparkline density, the Bloomberg terminal's "every pixel is data" without its clutter. Not AI slop: no gradient cards, no rounded glass, no purple/teal, no icon rows, no illustration, no three-column feature grids.

**Is newsprint the blocker?** `Likely:` the palette is not; the grammar is. If the owner wants the full identity reconsidered, that is a separate decision (§4, decision 2); the desk works either way.

---

## 3. How it gets built (preview before build, per the 26 Oct rule)

1. **Three static comps on real data** (standalone HTML, no app code): the desk at 1600 and 390; SETUPS with the state band and in-state filtering; the lane × state matrix alone. Owner picks a direction or rejects. Executor: Haiku from a wireframe I draw; I gate each comp on the 3-second test before the owner sees it.
2. **Build the desk** as a new route (`/desk`, default landing), components reused from `plain.ts`, `StateCard`, the graded strip from SETUPS r13. No existing screen changes in this step.
3. **State band + in-state filtering** across the 12 screens, one executor pass with one checker rule (every list prints "in this state" or "all states").
4. **Grammar pass** per screen, in the method order, replacing bars/chips/tables with the v2 encodings. This is where the current briefs' content is reused — their datapoint ledgers and coherence tables stay valid; their wireframes are superseded.

Current queue: RADAR finishes on Haiku (already running, hard stop 20:45). The 20:57 Sol tweak queue (FOLLOWUPS_A items 1–16) is paused; items that are honesty fixes (evidence cells from ledgers, window words) move into step 3; the rest are superseded by step 4.

---

## 4. Decisions needed from the owner

1. **Desk + drill-downs (nothing removed), or a true re-architecture (screens merge under the five questions)?** My recommendation: desk + drill-downs now; merging only after the desk is used for two weeks and the drill-downs the owner never opens are known from use, not guesses.
2. **Identity scope:** keep paper/ink/Electric Blue and change the grammar (recommended), or reopen the palette and type too?
3. **Comps first (one evening of Haiku time, three HTML files), or build the desk directly?** Recommended: comps, because the 26 Oct rule says preview before restyle and because the last two "overhauls" were judged on screenshots only after the build.

---

## 4a. Findings from the first comps (8 Nov 20:40, Haiku round 3, orchestrator gate)

Certain, from `design/ux_overhaul/comps/*.html` built on the real payloads:
- **The phase ribbon works.** 120 sessions of router × phase from `market_state_history_asof.jsonl` reads in three seconds (first new visual in this overhaul). History ends 3 Nov; nightly must append the row.
- **The state is two-tier and the UI flattens it.** `decision_strip.state`: router EXPANDING (large caps sunny), `small_mid_state` / `effective_state` CHOPPY (small and mid, where the tool trades). The desk must print both; "tonight" = effective state.
- **The lane × state matrix is almost empty.** 45 lanes × 3 moods: two cells carry evidence (IPO shallow-narrow, EP gap 8–12, both "works in choppy"), 89 cells "Not enough proof yet", 101 "not computed yet" because no payload conditions a ledger or study by mood. The dip-buy ledger (`snipe_ledger_summary.json`, lane LEADER_PULLBACK) is split by day type (STRIKE/RECOVERY/NORMAL/FLUSH), a different axis. **Per-mood conditioning of every ledger and study is the data-layer prerequisite for block 2**, and it is polymorphic addendum item 6 work (data layer counts as UI work): `web/tools` builders emit `byMood` (sunny/bumpy/stormy, from `market_state_history_asof` joined on session) for the snipe ledger, lane ledgers and study cells; `evidence_cells.json` is generated from them nightly with n and date, never typed.
- No holdings payload, no exit-rule payload, backdrop L6/L7 absent, `alphaRank` on 8 rows only (graded 0–100 on 100 of 741).

- RADAR r7 (8 Nov 20:50) is the closest existing screen to grammar v2 (scatter + heat strips); its Quiet row and third theme-dot row were dropped to fit 1,000 px and come back in step 4.

## 5. Risks

- The lane × state matrix will show mostly "Not enough proof yet": the ledgers have few resolved fills per cell. That is the honest picture; it must not be filled with pooled numbers.
- The desk adds a screen; the rule against adding "today elements" (SatMaps overload, 26 Sep) applies: the desk replaces the morning routine, it does not add to it.
- Comps on real data need the nightly to be current (6 Nov close tonight; 7 Nov and Muhurat 8 Nov not ingested).
- `Unverified:` whether `deskBoard[].graded` carries all four sub-scores for every candidate or only the top 15.
