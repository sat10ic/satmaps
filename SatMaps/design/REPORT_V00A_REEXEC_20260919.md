# V00A re-execution report — game mechanics in the prototype (clauses 7–11)

Written: 2026-09-19 · Node: V00A (reopened by the game-mechanics adaptation; see
`REPORT_GRAPH_GAME_MECHANICS_ADAPTATION_20260919.md`) · Executor: GLM 5.3 on ZCode.

Attribution-ID: attr-satmaps-v00a-reexec-20260919-074

Status: the five reopened clauses are implemented and asserted. V00A is deliberately left
TODO — clause 6 (the owner gate) requires a fresh APPROVED/REJECTED on the mechanics clauses
recorded in `design/V00A_RTS_OWNER_DECISION.md` (REOPENED section). No `--mark` was run.

---

## 1. What shipped

Clause 7 — primary verbs. `#verbbar` carries PLAY / HOLD / DISCARD / AMBUSH / STANCE on single
hotkeys P / H / D / B / T (also `accesskey`). Play records an `act` decision and arms an
ambush at the stored base high; Hold records `watch` into the reserve pile; Discard opens
`#discard-menu` (role=menu, 7 reason chips: late, wide stop, weak theme, thin, no catalyst,
regime, other) and records `skip` with the chosen reason; Ambush arms a buy-stop at the stored
`base_hi` with stop `base_lo` (stored geometry, never recomputed, size withheld under the
no-policy rule); Stance reports the honest empty field. WATCH / ACT / SKIP (W/A/S) remain the
command panel's record vocabulary; the radial menu and drag-to-command still work and are
labelled secondary in the keyhelp. One record path: verbs, buttons, radial and drag all land
in `command()`.

Clause 8 — two-phase turn. `state.phase` is `muster` on every fresh boot (mirrored as
`data-phase` on `<body>`/`<html>`). `#muster` (inside the Stack route — the five routes of the
V00B freeze are unchanged) reports the field honestly: 0 units (no fills source, V96
decision 3 / V06 — fail closed, none assumed), no resolvable status effects, nothing to
stance. The deal is closed until acknowledgement (`M` or the button): every resolving verb is
gated in `command()` regardless of input path, the hand sits face-down (`data-dealt="false"`),
and `#deal-note` says so. Acknowledgement deals the hand in gate rank order and moves focus to
the first card, so the whole night stays keyboard-only (`Enter` pins, `ArrowDown/Up` walk the
hand, and a re-render returns focus to the same card).

Clause 9 — scarcity HUD. `#scarcity` in the command bar, always visible:
`SUPPLY — of — · HEAT — of —` with `data-supply-state`/`data-heat-state` = `unavailable` and
the visible reason "unavailable: no approved constants (V96) — fail closed". There is no code
path that substitutes a number; the withheld values render as em-dashes.

Clause 10 — scripted complete night. New harness section (`night.*`, plus the `muster.*`,
`verbs.*`, `scarcity.*`, `honest.*` checks): fresh open → deal blocked under the muster → `M`
→ hand dealt in gate rank order → every card resolved by keyboard (discard with a reason chip
picked by arrows+Enter, hold, play with ambush) → `[`/`]` to the next session where the played
card shows its ambush as *resolution unavailable: no fill ladder is wired (V06/V16)* → route
hotkey 5 shows the journal on the Dispatch with every decision's reason → fresh restart boots
back into the muster with a clean decision slate. Every step between the open and the restart
is a keyboard press.

Clause 11 — honest-state looks. Nine states carry one token-backed look each (`hs-null`,
`hs-stale`, `hs-young`, `hs-locked`, `hs-ranaway`, `hs-noqualifying`, `hs-exitblocked`,
`hs-degraded`, `hs-wrongsession`; dashed accent outline on HTML surfaces, dashed settlement
ring on the map). A subject's state is computed once (`honestStateOf` in `unitView`,
precedence locked > stale > young > null) and worn identically by the map node
(`data-honest`), the roster row, the dossier card and the map inspector
(`data-honest-state`). States that cannot occur tonight are defined but never applied to live
data (asserted).

## 2. Clause → verification map (reopened clauses 7–11)

| Clause | Asserted by (checks in `tools/verify_rts_game.cjs`) |
|---|---|
| 7 primary verbs, radial/drag secondary | `verbs.primary_verbs_present_with_single_hotkeys`, `verbs.discard_opens_a_reason_menu`, `verbs.discard_records_the_reason_chip`, `verbs.discard_hold_play_resolve_the_hand_keyboard_only`, `verbs.ambush_arms_at_the_stored_trigger`, `verbs.stance_reports_the_empty_field_honestly`, `verbs.radial_and_drag_remain_available_as_secondary_input` |
| 8 Muster before Deal, Deal gated | `muster.m_acknowledges_and_opens_the_deal`, `muster.boots_into_the_muster`, `muster.hand_is_facedown_until_acknowledged`, `muster.deal_blocked_until_acknowledged`, `muster.ack_opens_the_deal_in_gate_rank_order`, `muster.focus_follows_the_deal_for_keyboard_only_play` |
| 9 supply/heat visible, UNAVAILABLE, fail closed | `scarcity.hud_always_visible_and_unavailable`, `scarcity.fail_closed_values_are_withheld` |
| 10 scripted complete night, keyboard-only | `night.journal_records_every_decision_with_a_reason`, `night.next_session_shows_the_ambush_unresolved`, `night.dispatch_prints_the_resolved_night`, `night.restarts_cleanly_into_the_next_muster` (the section itself is the keyboard-only proof) |
| 11 one look per honest state | `honest.every_named_state_has_one_defined_look`, `honest.states_identical_across_map_card_roster_dossier`, `honest.unreachable_states_are_not_fabricated_on_live_data` |

The pre-existing 107 checks are untouched and stay green (`muster.m_acknowledges_and_opens_the_deal`
was inserted early so the sections that follow run in the deal phase, exactly as a reader who
acknowledged the muster would).

## 3. Verification runs (from the SatMaps dir)

| Check | Result |
|---|---|
| `py tools/build_rts_data.py` | exit 0; `rts_data.js` 146,498 chars; SHA256 `B7346C416C148E12F9189A5B02BABD8309167FF9948026539A35F07EF8AC883C` — byte-identical to the pre-change hash; the mechanics layer touched no data |
| `node tools/verify_rts_game.cjs` | 5 full runs: `checks: 129` each; failures: run A 7 (real defects found and fixed, see §4), run B 3, run C 1, run D 0, run E 0 — the only failing check in C was the frame budget |
| `node tools/verify_rts_states.cjs` | 8/8 PASS, page errors: 0, `pass: true` |
| payload size | 377 KB of authored files against the revised 400 KB budget (revised from 350 BEFORE the mechanics code was written; 354 KB was measured after V00B alone) |
| raw hex in `rts_app.css` | none (the mechanics section resolves every colour through tokens; two new verified pairs added to the CONTRAST-PAIRS block: text-secondary/ink-deep, text-muted/ink-deep, action/ink-deep — action-on-deep was already rendered by the brand chip, so the block now covers what the bar actually renders) |
| `views/rts_muster.png` | capture of the muster boot state, page errors: none |

## 4. Defects found by the new checks and fixed during this build

1. Reload carried the previous route hash, so the scripted night booted onto a non-stack
   route; the night now uses a fresh open (the hash is the route state — that is the V00B
   contract working as frozen).
2. A roster re-render dropped keyboard focus, stalling the hand walk; `renderStack` now
   returns focus to the same card after a rebuild.
3. The `setFixture` wipe of user decisions (found while verifying the carried-in V00C edits):
   switching fixture erased Watch/Act/Skip decisions, the exact overwrite the protected-edit
   contract forbids (V00B §8.8). Decisions, journal and watchlist now survive any fixture.
4. Carried-in V00C edits verified and kept: the decision overlay (a standing user decision
   takes the action slot, the computed proposal retained as `data-proposal`), the weakest
   pillar line (`#weakest-pillar`, declared rule over pillars 3–5 with the incomparable
   pillars named), the activity-proxy label at the ACCUM bar, and the territory keyboard
   grammar (Enter selects, Shift+Enter drills).

## 5. Limitations and honest partials

- `anim.native_tween_within_frame_budget` (pre-existing V00A budget, `max_frames_over_33ms:
  0`) failed 2 of the 5 full runs above (worst frame 33.3–36.1 ms) and passed 3 of 5. Same
  intermittent rate the V00B record measured. NOT counted as passing; the budget was not
  touched.
- Ambush OUTCOMES are not simulated: the next session renders "resolution unavailable: no
  fill ladder is wired (V06/V16)". Clause 10's "see the outcomes on the next session" is
  satisfied by the honest next-session state, not by fabricated fills; the V16 node owns the
  resolver.
- `night.*` proves decision → record → next session → restart. It does not prove a human can
  complete the night inside any time budget (the benchmark's 60 s / 15 s targets remain
  unmeasured by a human, as the V00A caveats already state).
- The `young` honest state's check is conditional: this cohort has at least one sub-200-session
  name (VELJAN) tonight, and the check verifies it when present.
- Stance, fog regrowth, units-in-the-field and status effects are honest-empty surfaces here;
  their real mechanics belong to V14/V15/V16 and are not pretended.
- The discard reason set is the mechanics document's S1 list rendered verbatim; "other" is a
  free label, not a free-text field.
