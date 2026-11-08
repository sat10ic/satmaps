[claude-code:unrecognized_model] {"model":"deepseek-flash","query_source":"sdk"}
Done — all 7 items, suite green.

1. Step order — `refresh_all.py:285` W4c loop → `:292` `w2_wire` → `:295` notify. Tests: `test_refresh_w2.py::test_w2_wire_runs_after_in_play_and_before_notify`, `::test_w2_wire_is_inside_the_try_that_owns_the_w4c_steps`.
2. `web/tools/bakeoff/conftest.py:8`. `web/tools` now collects 0 bakeoff files with no `--ignore`; test `test_wave2b_fixes.py::test_the_archived_bakeoff_tests_are_excluded_by_the_conftest`.
3.1 `build_setups.py:500` → `snipes.prior_impulse_er`. Tests `test_prior_impulse_er_measures_the_leg_into_the_peak_not_the_pullback`, `..._needs_ten_bars`.
3.2 `build_setups.py:459` → `features.pullback_vdu`; old value kept as `vduRatioBlind` `:496`. Test `test_pullback_vdu_reads_red_days_where_the_10_over_50_mean_is_blind`.
3.3 `focus_rank.py:7` `ADR_EXPANSION_MIN = 1.5` (PROVISIONAL), gate `:116`, ADRMAX now only a `adrProfile` label. Test `test_the_adr_level_is_a_label_and_only_the_expansion_ratio_rejects`.
3.4 `focus_rank.py:292` alphaRankScore first, room R second. `test_focus_order_ranks_by_alpha_rank_then_room`.
3.5 `shared_selection.py:22,114` → `SUPPLY_WALL` demotes to FORMING_WATCH. `test_a_supply_wall_under_one_r_demotes_and_never_vetoes`.
3.6 `build_setups.py:196` `pick_owner`. 3 tests.
3.7 `build_setups.py:264` `card_light`, `:255` `blocking_reason`, `:224` ASM/GSM chips, applied `:512`. 3 `test_raymond_*` tests.

Counts: `pytest web/tools` **674 passed, 1 skipped** (start of session: 652 passed, 1 skipped). 811 not reproducible: any run including `tools/` aborts at collection (`tools/test_character_fields.py` sys.exit) — pre-existing, outside my files.

READY: cards **10/10 → 0/10** (10 WATCH); selection-level ready 0 → 0; readyRaw 133 → 145.

RAYMOND: no live card on 2026-10-26 — no setup tag today. Its 10-23 inputs are pinned in the test.

Implausible: 989/1032 rejected (96%); second-route check on 2,397 panel names — only 1.0% pass the 60-change path gate. Structurally zero READY in this FLUSH tape; pre-existing, not from this wave. ADR relative gate rejects 70 where the old 6% floor rejected 137. `impulseEfficiency` is None for 42% (spec's 10-bar rule).

Risks: `ADR_EXPANSION_MIN=1.5` and `SUPPLY_WALL_R=1.0` are provisional and untested; notify now runs deeper into the run, so a crash after w2_wire but before `today final` sends alerts before the rollback.
