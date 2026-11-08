# V00E execution report — the professional desk contract, built and asserted

Written: 2026-09-19 · Node: V00E (`--pick`; left TODO — the node transition belongs to the
coordinating agent after review) · Executor: GLM 5.3 on ZCode.

Attribution-ID: attr-satmaps-v00e-execution-20260919-078

Contract source: `V00E_HONEST_STATE_CONTRACT_2026-09-19.md` +
`INSTITUTIONAL_DESK_DIRECTION_2026-09-19.md` (attr -082). Slice history:
`REPORT_DESK_REALIGN_20260919.md` (realignment) and `REPORT_V00E_SLICE1_20260919.md`
(vocabularies + records).

## Clause → evidence map (V00E acceptance, 12 clauses; `tools/verify_rts_game.cjs`, 138 checks)

| # | Clause (abridged) | Satisfied by |
|---|---|---|
| 1 | Three professional modes; Risk Review / Replay·AAR across them; one dominant task per screen | `#mode-select` + `#mode-note` (job + boundary stated per mode) + `#live-watch` panel; `v00e.three_professional_modes_with_jobs_and_boundaries`. Review/Replay surfaces = Dispatch journal + blind replay + turn dial (existing routes); each route keeps one dominant task (V00B focus order) |
| 2 | W/A/S sole public commands; ACT planType; Stance contextual; no competing vocabulary | `command.canonical_w_a_s_sole_visible_commands`, `grammar.hotkeys_w_a_s` (amended, disclosed), `command.skip_requires_reason`, `command.act_offers_plan_types`; Stance exists only as a Brief line, never a command |
| 3 | The seven vocabularies | `VOCAB` in `rts_game.js` (one source) + `v00e.vocabularies_frozen_verbatim` |
| 4 | reviewState = attention, separate from dataState | `v00e.review_state_is_attention_not_data_state` (REVIEWED records coexist with dataState MISSING subjects); journal rows carry `data-review-state` text |
| 5 | Append-only records with the contract fields; reveal never rewrites | `v00e.records_carry_the_contract_fields`, `v00e.reveal_attaches_without_rewriting_the_decision`, `night.decisions_are_append_only_records_with_reasons` |
| 6 | Supply/heat `{availability, reason}` no cap; plans claim no personal risk | `scarcity.hud_always_visible_and_unavailable`, `scarcity.fail_closed_values_are_withheld`; plan notes state "hypothetical training record: no personal-risk, holding, broker-order or actual-fill claim" (`night.reveal_names_execution_evidence_unavailable` asserts the text) |
| 7 | Live Monitor watches predeclared plans only; no orders; unapproved source → UNAVAILABLE | `v00e.live_watch_is_predeclared_plans_only_and_never_records`, `v00e.live_watch_monitors_predeclared_plans_as_planned`; `command()` refuses to record in live mode |
| 8 | Six-pillar T0/T1/T2 in each mode; composites UNAVAILABLE until approved | The tier system is mode-invariant by construction (the mode re-renders the same renderers; evidence keys are identical — see `density.same_evidence_reachable_in_both` for the invariance method); composites stay FIXTURE-labelled (`quadrant.fixture_labelled`, T1 notes) |
| 9 | Method borrowed as lenses only; licence constraints honoured | Written artefacts: contract doc §Research and direction doc §Source boundary (PolyForm Noncommercial lenses only, MIT workflow inform only, nothing copied). No third-party code/assets/text in the prototype (offline, vendored runtimes only — `load.vendored_runtime_pinned`, `load.no_external_network`) |
| 10 | Matched-session playtest protocol frozen | Written artefact: contract doc §Matched-session playtest protocol (paired by regime and candidate count, counterbalanced order, task time vs decision error, directional conclusions only) |
| 11 | Each honest state: one non-colour look + accessible text, all working surfaces | `honest.every_named_state_has_one_defined_look` (9 `hs-*`), `honest.states_identical_across_map_card_roster_dossier`, `honest.states_carried_on_all_five_routes` (stack row, map node, dossier card, quadrant member, dispatch line — each also carrying `data-data-state`), `honest.unreachable_states_are_not_fabricated_on_live_data` |
| 12 | Shell replaceable; data/honest-state/offline/a11y/behaviour contracts binding | `workflow.shell_debt_disclosed_in_the_brief` (every boot names the superseded fictional shell and V00F); the binding contracts stayed green throughout (`load.*`, `a11y.*`, `decision.*`, `bias.*`) |

## Verification (final state of this execution)

- `node tools/verify_rts_game.cjs` → exit 0; **checks: 138, failed: 0; overall_pass: true**
- `node tools/verify_rts_states.cjs` → 8/8 PASS, page errors 0
- `py tools/build_rts_data.py` → `rts_data.js` SHA256 `B7346C416C148E12F9189A5B02BABD8309167FF9948026539A35F07EF8AC883C`, byte-identical across the whole desk wave

## Defects found by the new checks during V00E execution

- `renderDispatch` accumulated duplicate journal blocks on re-render (caught by the
  review-state check: 6 marks after a fixture switch). Fixed: one `#dispatch-journal`,
  previous removed before rebuild.

## Limitations — what V00E execution does NOT claim

- V00E is **not marked DONE**. The completion boundary is the owner's/coordinating agent's.
- The three modes are desk chrome (a setting + note + the Live Watch panel), not three
  rebuilt products; full Live Monitor and Weekend Review screens are V12–V16/V25 work.
- `revealState.executionEvidence` is UNAVAILABLE tonight by design; MODELED needs V06,
  ACTUAL an approved source (V25/V95).
- Eight vocabulary values (WRONG_SESSION, DUPLICATE_SESSION, BUILD_DEGRADED, NOT_TRIGGERED,
  NO_FILL, FILL_UNKNOWN, LOCKED_MARKET, RESOLVED) have no live producer yet — frozen, never
  fabricated.
- The fictional shell (campaign map, settlements, scout letter) stands until V00F; disclosed
  every boot and asserted.
- The frame-budget intermittency stands as reported; its demotion to diagnostic-only (new V00A
  acceptance 8) is the coordinating agent's benchmark edit, not made here.
- No human playtest has run: the §10 protocol is frozen but unexecuted (needs a human with the
  artefact; the harness cannot measure decision error of a person).
