# SatMaps Product-Direction Audit — Discovery Before Management

Attribution-ID: attr-satmaps-product-direction-audit-20260920-149  
Date: 2026-09-20  
Reviewer: gpt-5.6-sol-900k · Hermes Agent desktop  
Status: VERIFIED ASSESSMENT — no implementation performed by this report

## Verdict

The owner's diagnosis is correct. The visible default Tonight screen still reads as a discovery desk, but the V16 implementation and the proposed Antigravity plan materially drift into personal portfolio and open-position management. That drift is hidden when `state.positions` is empty.

## Current graph state

- DONE: V16, V25, V17, V18
- Current pick: V20
- TODO after V20: V19, V26, V21, V23, V22
- PARKED: V24, V91, V95, V96

## Proven direction conflicts

1. `C:/Users/satta/.gemini/antigravity/brain/8dca5ec0-00e6-44d5-8442-ef83e305c16d/implementation_plan.md` proposes unparking V91 and V96 and assigning fixed capital/position/heat defaults.
2. `design/HANDOFF_MODEL_CONTINUATION_20260920.md` and `design/build_graph_v2.json` keep V91 and V96 owner-gated and PARKED.
3. `design/prototype/modules/desk_contracts.js` nevertheless hard-codes ₹150,000 capital, regime position caps, heat caps, and a default risk rule.
4. `design/prototype/modules/desk_gameplay.js` implements open-position muster, trailing stances, stop changes, manual exits, position promotion, closed-position accounting, and a discipline scorecard.
5. These are later-stage personal-position and journal mechanics. They should not precede completion of discovery, entry planning, and exit-rule selection.

## What should remain in the immediate core

- SATMAPS DESK light pixel-paperwork visual system.
- TAPE → HAND → STAMP → FILE with three candidates and WATCH / ACT / SKIP.
- Themes leader chips and compact RS heat cells, completed for hundreds of sub-industries.
- Candidate-family filters, eligibility separation, contrary evidence, invalidation, and no-trade states.
- V17 OHLC bars, volume, base overlays, and provenance-correct chart events.
- V18 RMV contraction and activity/net-pressure histories as inspectable evidence.
- V16 blind replay and decide-before-reveal using frozen observations and the one V06 execution ladder.
- V25 declared-plan monitoring as a secondary mode with no order or broker actions.

## What should be deferred or disabled by default

- Fixed bankroll, position slots, risk heat, and personal-risk defaults.
- Automatic ACT-plan promotion into open positions.
- Position Muster as a primary Tonight phase.
- Trailing stances, manual market exits, and closed-position accounting.
- Discipline grades, leak scorecards, XP, achievements, streaks, and journal gamification.
- Any V24/V91/V95/V96 behavior without an explicit owner decision and graph amendment.

## Corrected product loop

1. Discover market context and strong themes.
2. Scout sector → industry → sub-industry → stock leaders.
3. Narrow to three candidates and compare them.
4. Select entry rules: trigger type, buffer, no-chase limit, expiry, gap rule, liquidity condition, DIRECT versus CONDITIONAL.
5. Select exit rules before ACT: structural stop, intraday versus close-only behavior, gap handling, time stop, failed-breakout exit, target/partial/trailing choice.
6. Record WATCH / ACT / SKIP and a hypothetical plan.
7. Train that decision in blind replay without creating a personal holding.
8. Add open-position management and journal progression only after the core loop is complete and explicitly approved.

## Visual review

### Tonight

- Strong: coherent pixel desk; all three tickets visible; market → themes → candidates → decision sequence is understandable.
- Weak: FILE is visually larger than HAND; candidate cards leave unused space; entry/exit rules are still only partial facts.
- Hidden drift: Position Muster is absent only because no positions exist; it would compete with TAPE at the top once populated.

### Themes

- Strong: named leaders plus anonymous heat cells is the right scalable primitive.
- Weak: only 13 cells are demonstrated; names truncate; no visible RS legend, breadth, persistent selection, search, grouping, rank change, or clear theme → constituent workflow.
- Verdict: still a prototype summary, not a complete stock-discovery surface.

### Name

- Strong: pivot, stop, invalidation, base evidence, OHLC bars, volume, event/base overlays, RMV/activity histories.
- Weak: chart is below repetitive prose; liquidity is not prominent; stop versus close-based invalidation is ambiguous; target/time/failed-breakout/trailing exit rules are not selected before ACT.

### OHLC pane

- Correct Deepvue-style bars: high–low stem, open-left tick, close-right tick, plus volume.
- Needs larger marks, better axes, more right padding, and non-overlapping pivot labels.

## Corrected graph execution priority

1. Direction repair: keep V91/V96 PARKED; gate the personal-position subsystem off by default; retain only V16 historical replay behavior.
2. Finish Themes discovery and candidate drill-down.
3. Finish candidate comparison and near-miss/exclusion explanations.
4. Finish entry-rule selection.
5. Finish pre-entry exit-rule selection.
6. Move chart and decisive evidence above prose in Name.
7. Execute V20 disclosure unification on the corrected core.
8. Execute V26 honest-state matrix.
9. Execute V19 accessibility, performance, and timed-correctness gates.
10. Execute V21 only with point-in-time source; otherwise record INSUFFICIENT-SOURCE.
11. Execute V23 release closure.
12. Cut over at V22.

## Verification basis

- Live graph pick: `py design/build_graph.py --pick` → V20.
- Graph status parsed from `design/build_graph_v2.json`.
- Current implementation reviewed in `design/prototype/modules/desk_contracts.js`, `desk_gameplay.js`, `desk_analytics.js`, `desk_chrome.js`, `rts_game.js`, `rts_game.html`, and `rts_app.css`.
- Current screens captured and reviewed: `design/archive/captures_20260921/pixel_views/pixel_tonight_1080.png`, `pixel_themes_1080.png`, `pixel_name.png`, and `pixel_ohlc.png`.
- Independent delegated review reached the same conclusion.

## Risks and limitations

- The working tree contains extensive uncommitted changes across the monorepo. Do not use a broad checkout/reset to repair direction.
- V16/V17/V18/V25 are marked DONE in the graph even though later direction repair may need to gate or narrow parts of V16.
- This report does not modify behavior or graph status.
