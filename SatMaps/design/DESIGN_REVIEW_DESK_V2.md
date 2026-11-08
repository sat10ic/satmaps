# Desk v2 — Design Review Protocol (orchestrator's design hat)

Attribution-ID: attr-satmaps-desk-v2-design-review-20260921-216

**Standing order (owner, 2026-09-21):** the orchestrator does not stop at code correctness. Every
slice is visually reviewed by the orchestrator — screenshots in hand, judged against the rubric
below — and the orchestrator DIRECTS changes (steers/re-opens agents) until the fit is right.
Green tests are a pass condition, not an acceptance.

---

## 1. The review loop (mandatory at every node boundary)

1. Node lands → **I rebuild the artifact myself** (never trust the child's build claim).
2. **I capture the matrix** (mine, not the child's): desktop 1440×900, mid 1024×768, narrow 420×900;
   200% zoom pass; reduced-motion pass; keyboard-focus pass (tab + ROI states). Save under
   `design/desk_v2/reviews/<node-id>/`.
3. **I LOOK at every capture** (vision, not greps) and grade against §2/§3.
4. Findings written to `design/DESIGN_REVIEW_LOG_DESK_V2.md` (append-only), each with severity:
   **BLOCKER** (beginner cannot complete the core task / unreadable / contract violation),
   **MAJOR** (clutter, hierarchy collapse, misleading presentation), **MINOR** (taste, alignment, copy).
5. **I steer the agent** with the finding list (or re-open the slice). No acceptance while a
   BLOCKER or MAJOR is open.
6. Re-shoot after fixes; findings close only with a new capture proving it.

The child's self-reported "looks good" or a DOM grep is never the evidence. Pixels are the evidence.

## 2. Grading rubric (what "fit" means)

| # | criterion | good | fails |
|---|---|---|---|
| 1 | **Task gravity** | hero answers "what deserves inspection?" in <10s; one dominant question per screen | entry screen is a wall of candidates/dense chrome; user must read to find the task |
| 2 | **Beginner legibility** | 16px+ body everywhere; comfortable measure; 1.5 line-height; plain words before jargon; jargon always coach-linked | 8px anything as body; ALL-CAPS sentences; unlabeled acronyms |
| 3 | **Density & calm** | whitespace between groups; ≥8px scale steps; no more than ~7±2 competing elements per viewport; progressive disclosure ≤2 clicks to raw | edge-to-edge boxes, competing borders, everything same weight |
| 4 | **Hierarchy** | exactly one primary action visible; type scale (16/18/22/28/36) signalling importance; secondary chrome quiet | multiple equal-weight buttons; the loudest thing is not the task |
| 5 | **Truthful presentation** | every number carries unit/window/cohort/source; missing = `—` + reason; deltas direction-worded; one metric = one colour | ambiguous numbers, alarm-colour semantics, silent rescale, scale that changes per tile |
| 6 | **Guided comparison** | at most one visual variable hot per surface; compare is deliberate, labelled, shared-scale declared | everything coloured at once; implicit ranking through layout order |
| 7 | **Interaction affordance** | next action obvious without hover; focus visible; 44px targets; state (selected/hover) in outline+text, never colour alone | hidden hover affordances, colour-only state, dead-looking tiles |
| 8 | **Emotional register** | calm desk; game feel in identity/motion only; no P&L glow, no urgency, no confetti | dopamine chrome, streaks, alarm reds, casino effects |

## 3. Beginner-fit specifics for the hero (EOD first screen)

- The first screen shows: regime context (1 line, sourced), the heat hero, and **one** prompt
  ("inspect the strongest groups" / explicit next action). Not a candidate list. Not a chart.
- A tile must be readable at a glance: name, ONE magnitude, one availability marker. Details on
  selection/inspect, not on the tile.
- Drill path visibly signposted: market → industry → sub-industry → constituent, breadcrumb back
  always present, never a dead end.
- Analytics copy: "median RS 63d vs universe · +104pp · 32 members (29 valid)" — units, window,
  cohort, denominator. Never a number alone. No adjective claims ("hot!", "strong!") — the number
  is the claim; the word "hot" exists only as the versioned PROPOSED detector label with components.

## 4. Legacy pain → v2 must-be-better (grounded in the 2026-09-21 audit)

| legacy pain (measured) | v2 requirement |
|---|---|
| 8px body, dense chrome (1,604+ text nodes, share_below_13 = 0.976) | 16px body; pixel only for identity/labels/glyphs; fewer nodes per screen |
| hand wall of 32 tickets as the primary task | heat hero first; candidates only after group selection |
| GURU page 17,101px; Name 8,925px; Intraday 7,192px | no page over ~2 viewport-heights without collapse; progressive disclosure built-in |
| atlas hidden by a 1×1 clip; "BAFNAPH everywhere" inspector | hero IS the map; inspector follows selection; rest state teaches ("scout a theme") |
| 18px topbar targets; 200% zoom overflow (786px content in 629px) | 44px targets; reflow at 200%; narrow-420 layout graded |
| turn/date repeated 3×; "— of —" broken templating | each fact said once; zero placeholder glyphs in shipped UI |
| charts: colour-only candles; missing ticks/volume scale | shape+text carry meaning; ticks/volume/labels present; readout always available |
| supply/heat as fake game numbers ("—/—") | removed: honest unavailable, or nothing at all |

## 5. Analytics presentation standard (graded)

1. A number never appears without: label · unit · window · cohort/denominator · version (hover or
   inline). 2. Directional deltas carry words ("up 8.4pp vs 5 sessions ago"). 3. Comparisons are
   against a NAMED baseline (universe median / prior session / matched set), never implied.
   4. Missing members are shown as `valid/total` next to the number. 5. Distributions render as
   distributions (sorted dots/quantiles), never fake histograms. 6. No metric is "good"/"bad"
   coloured; magnitude is the encoding; the reader decides. 7. If two sources disagree (e.g. the
   7.31% vs 6.8% depth conflict), both render side-by-side labelled — never one silently.

## 6. What this does NOT change

SPEC contracts (honesty, ledger, W/A/S, no-P&L, accessibility gates) are binding; design review can
tighten presentation but never sand off a contract. Stop conditions from the brief stay active.
