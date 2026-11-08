# V00C execution report — component grammar and named fixtures (2026-09-20)

Attribution-ID: attr-satmaps-v00c-components-20260920-097

V00C ("Freeze professional desk component and interaction grammar") — executor-side complete;
node left TODO for the coordinating agent.

## Component markers (acceptance 1/5)

Every acceptance-1 component carries a stable marker and renders over the real app:
plan-card (`#dossier-card`), command panel (`#commandbar`), evidence/counterevidence
(`#evidence-support`, `#evidence-counter`), freshness (`#src-chip[data-component=freshness]`),
filter trail (`#trail[data-component=filter-trail]`), plan (`[data-component=plan]`,
leads the T1 body), normalized risk (`[data-component=normalized-risk]` — stop width in %
and ADR over stored geometry), gap exposure (`[data-component=gap-exposure]` — presented
honestly as unknowable before the session), missingness (`[data-component=missingness]`,
the dossier unknowns block), comparison (`#dock-grid[data-component=comparison]`),
provenance (`[data-component=provenance]`, the T2 tag strip). ACT planType and contextual
Stance per the desk contract; evidence/counterevidence/invalidation/unknowns co-located;
activity labelled a proxy; weakest pillar named; calm checklist treatment (no reward CSS).

## Named fixtures (acceptance 3)

`v00c.components_render_named_fixtures_with_accessible_text` drives the REAL app through the
four named states (normal / null fields / source error / overflow) and asserts every
component renders non-empty accessible text in each — 11 components × 4 states, all via
`setFixture`/`setScreen`, no cloned markup. Keyboard and reduced-motion equivalents are the
standing checks (`grammar.*`, `night.*` keyboard-only night, `honest.*`).

## Acceptance → evidence summary

| Clause | Evidence |
|---|---|
| 1 component coverage + planType/Stance | markers above + `v00c.components_render_named_fixtures_with_accessible_text`, `command.act_offers_plan_types` |
| 2 reason-required SKIP, canonical records, no alt grammar | `command.skip_requires_reason`, `command.skip_cancel_records_nothing`, `command.canonical_w_a_s_sole_visible_commands`, `v00e.records_carry_the_contract_fields` |
| 3 named fixtures + accessible text | the matrix check; `honest.*` for the state looks |
| 4 co-located evidence + weakest pillar + proxy labels + calm | `v00e.audit_prose_at_t2_plan_leads_the_card`, `feedback.weakest_pillar_is_named_with_its_count`, `bias.*`, `feedback.activity_is_labelled_a_proxy_at_every_bar` |
| 5 card checklist (trigger/stop, normalized risk, gap exposure, evidence quality, data state, contrary) + UNAVAILABLE supply/heat | `v00a.price_line_is_svg_over_real_closes` context, stop-width/gap stats asserted in the component matrix, `scarcity.*`, dossier evidence blocks (`bias.*`) |

## Verification

`node tools/verify_rts_game.cjs` → 146/0; `node tools/verify_rts_states.cjs` → 8/8.
`anim.native_tween_within_frame_budget` PASSED in the final run (p95 21.2 ms warmed-up) after
the `.map-wrap` gradient fix — root-caused this tick: the full-area radial pin gradients
inflated tween p95 ~2×; pins re-added as tiny composited corner dots (bisect documented in
`REPORT_V00F_GATE_CLOSURE_20260920.md` follow-ups and the CSS notes).

## Limitations

- The four fixture kinds are the app's whole-screen states applied per component; a component
  gallery PANEL (visual side-by-side) is not built — the desk contract's screen-first rule
  argues against a gallery route, and the harness matrix is the audit artefact.
- V00C stays TODO for the coordinating agent (executor does not self-mark).
