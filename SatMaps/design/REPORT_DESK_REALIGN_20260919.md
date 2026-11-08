# Report — desk realignment of the RTS prototype (V00E contract, 2026-09-19)

Written: 2026-09-19 · Executor: GLM 5.3 on ZCode · Supersedes the game-mechanics prototype
behaviour described in `REPORT_V00A_REEXEC_20260919.md` (kept as history).

Attribution-ID: attr-satmaps-desk-realign-20260919-076

Scope: contract-level compliance with `INSTITUTIONAL_DESK_DIRECTION_2026-09-19.md` and
`V00E_HONEST_STATE_CONTRACT_2026-09-19.md` (attr -082). The five routes and the fictional
shell (campaign map, settlements, scout dispatch) are NOT rebuilt — the contract allows that
("the current visual shell may be replaced"); screen/style contracts are V00F/V00A work. The
brief panel discloses this shell debt on every fresh boot.

## 1. What changed

| Contract (V00E) | Now in the prototype |
|---|---|
| W/A/S sole public commands | `#verbbar` (PLAY/HOLD/DISCARD/AMBUSH/STANCE + P/H/D/B/T) removed; W/A/S cmdbtns are the only command buttons; keyhelp rewritten |
| SKIP requires a reason | `s` opens `#skip-menu` (7 reason chips, keyboard arrows+Enter, Esc cancels without recording); no default reason exists |
| ACT locks planType DIRECT \| CONDITIONAL | `a` opens `#plantype-menu`; the act record carries `planType`; CONDITIONAL arms `state.plans[symbol]` at the STORED base trigger/stop |
| workflowPhase BRIEF → DECIDE → REVEAL → REVIEW | `state.workflow` + `data-workflow` on body/html; `#muster` → `#brief` panel (desk language, Enter acknowledges, focus starts there on boot); forward turn step advances decide→reveal; opening the journal route advances reveal→review; monotonic; fresh boot = brief |
| cardLifecycle HAND/RESERVE/… | roster rows carry `data-lifecycle="hand|reserve"`; LOCKED/RESOLVED/CRUMBLED not modelled tonight (never implied) |
| visibility CONCEALED/REVEALED | `data-visibility` mirrors blind replay |
| append-only records with command/reason/planVersion/sourceMode | decision records now `{symbol, action, command, turn, session, ts, reason, planType, planVersion, sourceMode}` |
| executionEvidence UNAVAILABLE | plan notes say "execution evidence UNAVAILABLE: daily OHLC alone is never an actual fill" (replaces the V06/V16 ambush wording) |
| no fictional command vocabulary | zero occurrences of muster/discard/ambush/play/hold/stance as commands in the prototype (grep-verified); the CHECK `command.canonical_w_a_s_sole_visible_commands` asserts it against the live DOM |

Kept unchanged (already contract-compliant): scarcity HUD (`{availability, reason}`, no cap),
honest-state `hs-*` one-look across surfaces, protected-edit decision overlay, weakest pillar,
activity-proxy labelling, T0/T1/T2 tiers, focus-restore on re-render, territory keyboard
grammar, zero network / vendored runtimes / token-only colours.

## 2. Clause → verification map (130 checks total, `tools/verify_rts_game.cjs`)

| Contract clause | Checks |
|---|---|
| W/A/S sole visible commands, no competing vocabulary | `command.canonical_w_a_s_sole_visible_commands`, `command.radial_and_drag_remain_available_as_secondary_input` |
| BRIEF gates DECIDE; four-phase night, keyboard-complete | `workflow.boots_into_the_brief`, `workflow.decide_gated_until_acknowledged`, `workflow.ack_opens_decide_in_gate_rank_order`, `workflow.focus_follows_into_decide`, `night.reveal_names_execution_evidence_unavailable`, `night.review_prints_the_resolved_night`, `night.restarts_cleanly_into_the_next_brief`, `workflow.enter_acknowledges_the_brief` |
| cardLifecycle hand/reserve | `workflow.candidates_sit_in_hand_until_commanded` |
| SKIP requires a reason | `command.skip_requires_reason`, `command.skip_cancel_records_nothing`, `command.skip_records_the_reason`, amended `grammar.hotkeys_w_a_s` (see §3) |
| ACT locks planType; CONDITIONAL at stored levels | `command.act_offers_plan_types`, `command.act_locks_plan_type_at_stored_levels` |
| Append-only records | `night.decisions_are_append_only_records_with_reasons` |
| Supply/heat UNAVAILABLE, no cap | `scarcity.hud_always_visible_and_unavailable`, `scarcity.fail_closed_values_are_withheld` |
| Honest states, one look | `honest.every_named_state_has_one_defined_look`, `honest.states_identical_across_map_card_roster_dossier`, `honest.unreachable_states_are_not_fabricated_on_live_data` |
| Shell debt disclosed | `workflow.shell_debt_disclosed_in_the_brief` |

## 3. Disclosed check amendments (not silent weakenings)

| Old check | Disposition | Replacement / reason |
|---|---|---|
| `muster.*` (6) | REMOVED | the muster/deal model they asserted is rejected by the direction; replaced by the `workflow.*` checks above |
| `verbs.*` (7) | REMOVED | the primary-verb layer they asserted is rejected; replaced by `command.*` checks |
| `night.*` (4) | REWRITTEN | same keyboard-only night, re-keyed to BRIEF/DECIDE/REVEAL/REVIEW; the ambush note assertion became the execution-evidence assertion |
| `grammar.hotkeys_w_a_s` (pre-existing, 107-era) | AMENDED | `s` now opens the reason menu and the check completes it (menu opens + reason recorded asserted) — instant-skip is superseded by V00E "SKIP requires a reason"; the S key itself is still what is proven |
| `anim.native_tween_within_frame_budget` | UNCHANGED | V00A's new acceptance 8 demotes max frame time to diagnostic-only; the frozen benchmark is NOT retro-edited here — that change belongs to the coordinating agent |

## 4. Verification

| Check | Result |
|---|---|
| `node tools/verify_rts_game.cjs` | exit 0; `checks: 130, failed: 0; overall_pass: true` (the frame-budget check passed in this run; its known intermittency stands as reported) |
| `node tools/verify_rts_states.cjs` | 8/8 PASS, page errors 0 |
| `py tools/build_rts_data.py` | SHA256 `B7346C416C148E12F9189A5B02BABD8309167FF9948026539A35F07EF8AC883C` — byte-identical, the realignment touched no data |
| Residual vocabulary scan | no muster/discard/ambush/verbbar/runVerb/armAmbush/state.phase/data-dealt tokens in the prototype JS/HTML |
| `views/rts_brief.png` | fresh boot capture (brief panel, ack focused), errors: none |

## 5. Limitations

- The fictional shell stands: route names ("Campaign map", "Dispatch — from the scout"),
  settlements, territories, terrain remain until V00F freezes the screen/style contracts and
  V00A rebuilds the shell. Commands, workflow, records and states are canonical now; labels are
  not. The brief panel discloses this every boot, and a check asserts the disclosure.
- REVEAL is a phase transition on the first forward turn step; a per-decision reveal model
  (revealState on records) is contract vocabulary only, not yet a UI state.
- DIRECT plans lock with no resting level (they are at-market records); only CONDITIONAL arms
  stored trigger/stop levels tonight.
- The dispatch screen still renders the scout letter voice — presentation only, disclosed debt.
- The -082 work-log record carries `attribution_id: null`; append-only rules forbid editing it.
  Flagged for the coordinating agent to decide on a correcting record.
