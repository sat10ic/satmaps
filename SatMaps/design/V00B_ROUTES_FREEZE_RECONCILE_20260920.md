# V00B reconcile — professional working-surface routes, disclosure tiers and state model

Attribution-ID: attr-satmaps-v00b-reconcile-20260920-096
Node: V00B (pick; acceptance rewritten by the institutional-desk direction, attr -082)
Supersedes-in-part: `V00B_ROUTES_DISCLOSURE_FREEZE.md` (its §1 five-route table and §5 grammar
remain binding where not restated here; its turn-model lines were already voided by the game-
mechanics wave and are now replaced by the desk model below).

## 1. The working surfaces (acceptance 1)

Five routes carry the desk; the three professional modes select the dominant framing, and two
analytical surfaces are cross-route:

| Surface | Where it lives | Dominant task (declared on the route) |
|---|---|---|
| EOD Desk (Tonight) | `#screen-stack` (mode eod, home) | decide tonight's candidates |
| Live Monitor | `#screen-stack` (mode live) + `#live-watch` panel | monitor predeclared plans; never records |
| Weekend Research / Investment Committee | `#screen-dispatch` + journal (mode weekend) | inspect evidence, decisions, process |
| Risk Review | pillar ladder + scarcity HUD + eligibility chips (cross-route) | the hard can-I-trade verdicts and caps |
| Replay / AAR | turn dial + blind replay + journal export (cross-route) | replay the night, review the record |

Each route declares `data-dominant-task` and `data-availability="available"` on its section
(asserted by `route.routes_declare_dominant_task_and_availability`). No dense map-first route
exists or is required: the Campaign map is declared as theme-geography CONTEXT.

The T0/T1/T2 disclosure system is unchanged from the original freeze (§2 there) and is
mode-invariant (`v00e.disclosure_tiers_are_mode_invariant`); per-route availability is the
dataState contract (AVAILABLE / MISSING / STALE / …), carried per subject and per route.

## 2. EOD baseline first (acceptance 2)

The baseline is built and measured: `v00f.primary_action_recognizable_within_three_seconds`
(WATCH/ACT/SKIP named in the first viewport within ~41 ms of acknowledgement; budget 3 s).
Terminology is desk-professional; the anti-casino rules hold (`bias.no_reward_or_urgency_mechanics`).

## 3. Per-route behaviour (acceptance 3)

Focus order, page behaviour, focus return, direct links (`#<route>?unit=&turn=`), persistence
(in-session, decisions/journal/plans survive route and fixture changes; a reload is a new night
by design), and the empty/loading/error/unavailable/no-trade states carry over from the
original freeze §4 and the `route.*`/`link.*` checks. New declarations this wave: per-route
`data-lifecycle`/`data-honest-state`/`data-data-state` carriers and the workflow gate.

## 4. Canonical state (acceptance 4)

`state.workflow` (BRIEF→DECIDE→REVEAL→REVIEW, monotonic, explicit acknowledgement),
`data-lifecycle` (HAND/RESERVE modelled; LOCKED/RESOLVED/CRUMBLED pending V12/V16),
`reviewState` (attention only), and the append-only decision records (command, reason,
planType, planVersion, sourceMode, revealState) are state, not rendering: they survive
re-renders, fixture switches and route changes (`decision.*`, `night.*` checks).

## 5. Evidence organisation (acceptance 5)

Six-pillar ladder + weakest-pillar line + disclosed family union (overlap printed, never
hidden); composites stay FIXTURE and UNAVAILABLE-pending-calibration via the screen badge;
raw fields, provenance tags and safety states (eligibility, honest states) remain at T2.

## 6. Clause → evidence

| Clause | Evidence |
|---|---|
| 1 working surfaces + declarations + no map-first | `route.routes_declare_dominant_task_and_availability`, `route.five_routes_render_with_stable_containers`, mode checks (`v00e.three_professional_modes…`), map declared context |
| 2 EOD baseline validated | `v00f.primary_action_recognizable_within_three_seconds`, `bias.*` |
| 3 per-route behaviour + states | `focus.*`, `link.*`, `route.empty_loading_error_unavailable_no_trade_states`, `workflow.*`, `night.*` |
| 4 canonical state | `v00e.vocabularies_frozen_verbatim`, `v00e.records_carry_the_contract_fields`, `decision.*`, `night.decisions_are_append_only_records_with_reasons` |
| 5 pillars/families/T2 | `pillar.*`, `family.*`, `tier.*`, `v00e.audit_prose_at_t2_plan_leads_the_card` |

## 7. Limitations

- LOCKED/RESOLVED/CRUMBLED lifecycle values and executionState beyond PLANNED await V12/V16
  sources (declared, never fabricated).
- Weekend Review and Risk Review are framings of existing surfaces, not dedicated screens;
  dedicated surfaces are V13–V16/V20 work.
- Persistence is in-session only; cross-restart persistence of decisions is not claimed
  (restart = new night, asserted).
