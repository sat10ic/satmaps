# SatMaps algorithm reference and source catalog

Document date: 2026-10-14

Attribution-ID: attr-satmaps-technical-spec-20261014-001

Exact source excerpts below supplement the prose specification. They describe code, not validated trading efficacy. Original line numbers are included; functions may depend on module globals. Constants and hashes are in the registry. No builder was imported or executed to create this appendix.

## Production source catalog

| File | Lines | Top-level Python symbols |
|---|---:|---|
| [SatMaps/build_theme_matrix.py](../../SatMaps/build_theme_matrix.py) | 11728 | `etf_underlyings`:143, `file_date`:157, `content_date`:170, `_ohlc_crosscheck`:183, `session_files`:205, `latest_file`:226, `listing_dates`:233, `ipo_identity_path`:259, `ipo_identity_state_path`:263, `_ipo_price`:267, `_ipo_date`:279, `load_ipo_identity`:290, `apply_ipo_identity`:478, `session_series_map`:522, `ipo_origin_of`:556, `ipo_market_lots`:564, `ipo_lot_for`:604, `build_ipo_identity_block`:618, `log_ipo_refresh_checks`:692, `persist_ipo_identity`:739, `persist_ipo_identity_for_build`:816, `session_file_name`:830, `_ir_round`:901, `_ir_median`:905, `_ir_fmt`:910, `ipo_radar_bars`:917, `ipo_radar_position_data`:970, `ipo_position_state`:1123, `build_theme_position_map`:1136, `ipo_lifecycle_events`:1206, `build_ipo_lifecycle_cohort`:1245, `ipo_radar_inside`:1365, `ipo_radar_quiet`:1370, `ipo_radar_contraction_bars`:1381, `ipo_tight_run`:1398, `ipo_radar_pattern`:1434, `ipo_radar_supply`:1562, `ipo_age_supply_evidence`:1620, `ipo_radar_compound_pct`:1730, `ipo_radar_universe_changes`:1746, `_ir_turnover_cr`:1773, `ipo_capacity_rule`:1799, `ipo_rank_key`:1932, `ipo_radar_discovery_row`:1958, `ipo_radar_row`:2026, `ipo_radar_block`:2334, `hierarchy`:2527, `_norm_ws_spaces`:2544, `resolve_tree_meta`:2553, `norm_name`:2574, `market_caps`:2580, `symbol_labels`:2620, `load_canonical_data`:2650, `load_rme_warm_closes`:2730, `rme_warm_closes`:2767, `rme_warm_last_date`:2784, `rme250_last_from_closes`:2796, `generate_breadth_sparkline_svg`:2828, `compute_empirical_base_rates`:2851, `assert_payload_schema`:2959, `compute_outcome_scorecard`:3016, `load_vision_reads`:3113, `_ordered_matching_setups`:3146, `build_analogs`:3151, `build_replay_series`:3287, `load_market_intel`:3351, `compute_flip_consequence`:3476, `compute_transitions`:3523, `emit_breadth_regime_series`:3551, `midsml400_symbols`:3639, `xp_input_series`:3672, `xp_band_edges`:3764, `sector_above50_payload`:3797, `xp_replay`:3911, `xp_is_suspect`:3973, `market50_member_payload`:4000, `compute_breadth_and_regime`:4048, `compute_rrg`:4307, `_wilder_rma`:4425, `_rmv_true_range`:4443, `_is_finite`:4457, `_iso10`:4465, `compute_rmv_raw_series`:4471, `compute_rmv_series`:4519, `extract_tight_zones`:4535, `compute_rmv`:4579, `_rolling_mean`:4640, `_rolling_stdev_pop`:4649, `_series_to_list`:4662, `_linreg_slope`:4667, `compute_ttm_squeeze`:4684, `squeeze_state_string`:4759, `build_squeeze_row`:4786, `compute_ema_series`:4824, `compute_rme`:4845, `g63_defaults`:4884, `apply_g63_fields`:4898, `compute_stage_series`:4989, `weekly_stage_checks`:5165, `stage_state_string`:5202, `wib_state_string`:5219, `wtc3_state_string`:5232, `build_stage_row`:5245, `load_track_record`:5335, `load_track_record_gz`:5356, `load_track_record_gz_wrapper`:5386, `load_ipo_casebook`:5408, `_track_record_day`:5420, `check_track_record_freshness`:5438, `g65_defaults`:5494, `apply_g65_fields`:5508, `compute_pocket_pivot`:5521, `compute_burst_power`:5553, `compute_group_burst`:5569, `default_entry_style`:5705, `entry_style_note`:5713, `stamp_entry_style`:5738, `_fnum`:5778, `plan_owner`:5787, `compute_wide_base`:5799, `renormalised_confidence`:5816, `_ema_last`:5830, `_ma_pullback_levels`:5843, `signal_day_undercut`:5861, `sessions_since_listing`:5874, `target_ladder`:5912, `reset_target_guard_counts`:6018, `corporate_action_suspect`:6023, `guard_absurd_target`:6055, `compute_plan_fields`:6090, `_index_of`:6295, `load_ep_feed`:6395, `_fz_next_session`:6432, `build_ep_event`:6440, `ep_quality_verified`:6549, `_sha256_file`:6595, `_ep_source_file_state`:6607, `ep_feed_census`:6618, `build_ep_board`:6659, `ep_ft_rulebook`:7145, `ep_ft_release_index`:7213, `ep_ft_walk`:7268, `build_ep_followthrough`:7390, `_fz_ema_last`:7646, `fz_vcp`:7658, `fz_ipo_classify`:7692, `fz_ipo_base`:7870, `fz_entry_state`:7955, `fz_status`:7981, `fz_leader`:8080, `fz_cohort_of`:8093, `fz_common_gates`:8127, `fz_explain_empty_cohorts`:8153, `_fz_rs_miss`:8190, `_fz_ipo_miss`:8220, `fz_zone`:8247, `append_focus_zone_log`:8299, `apply_legacy_theme_rank_context`:8414, `build_payload_full`:8493, `build_payload`:10882, `_build_fonts_style_block`:10947, `_icon_root_attrs`:11030, `_inline_icons_into_shell`:11056, `save_snapshots`:11086, `rebuild_history`:11244, `main`:11311 |
| [SatMaps/live_server.py](../../SatMaps/live_server.py) | 515 | `load_env`:43, `to_fyers_symbol`:75, `to_bare_symbol`:85, `LiveMarketHub`:93, `startup_event`:391, `broadcast_ticks_task`:397, `broadcast_thematic_task`:418, `websocket_live_endpoint`:440, `get_intraday_history`:470, `get_status`:494, `main`:504 |
| [SatMaps/run_live.py](../../SatMaps/run_live.py) | 134 | `_embedded_session`:29, `select_market_map`:56, `is_server_running`:75, `main`:83 |
| [SatMaps/run_nightly.ps1](../../SatMaps/run_nightly.ps1) | 405 |  |
| [SatMaps/vendor/usic_setups.py](../../SatMaps/vendor/usic_setups.py) | 384 | `_sma`:15, `_ema_series`:21, `SetupResult`:32, `hvc_reclaim`:40, `ma_reclaim`:79, `flat_base_cheat`:121, `undercut_and_rally`:156, `three_bar_reset`:190, `base_on_base`:219, `d2_inside_day_continuation`:276, `avwap_pocket_pivot`:326 |
| [SatMaps/web/package.json](../../SatMaps/web/package.json) | 20 |  |
| [SatMaps/web/src/App.tsx](../../SatMaps/web/src/App.tsx) | 131 |  |
| [SatMaps/web/src/components/freshness/Freshness.tsx](../../SatMaps/web/src/components/freshness/Freshness.tsx) | 113 |  |
| [SatMaps/web/src/components/readings/Readings.tsx](../../SatMaps/web/src/components/readings/Readings.tsx) | 109 |  |
| [SatMaps/web/src/lib/groupStats.ts](../../SatMaps/web/src/lib/groupStats.ts) | 24 |  |
| [SatMaps/web/src/lib/leaders.ts](../../SatMaps/web/src/lib/leaders.ts) | 44 |  |
| [SatMaps/web/src/lib/pack.ts](../../SatMaps/web/src/lib/pack.ts) | 168 |  |
| [SatMaps/web/src/lib/panelScroll.ts](../../SatMaps/web/src/lib/panelScroll.ts) | 24 |  |
| [SatMaps/web/src/lib/store.ts](../../SatMaps/web/src/lib/store.ts) | 47 |  |
| [SatMaps/web/src/lib/stores.ts](../../SatMaps/web/src/lib/stores.ts) | 65 |  |
| [SatMaps/web/src/lib/todaySlice.ts](../../SatMaps/web/src/lib/todaySlice.ts) | 190 |  |
| [SatMaps/web/src/main.tsx](../../SatMaps/web/src/main.tsx) | 14 |  |
| [SatMaps/web/src/views/DetailView.tsx](../../SatMaps/web/src/views/DetailView.tsx) | 66 |  |
| [SatMaps/web/src/views/ep/epDiagrams.tsx](../../SatMaps/web/src/views/ep/epDiagrams.tsx) | 66 |  |
| [SatMaps/web/src/views/ep/EpScreen.tsx](../../SatMaps/web/src/views/ep/EpScreen.tsx) | 215 |  |
| [SatMaps/web/src/views/FlowView.tsx](../../SatMaps/web/src/views/FlowView.tsx) | 145 |  |
| [SatMaps/web/src/views/ipo/IpoCompare.tsx](../../SatMaps/web/src/views/ipo/IpoCompare.tsx) | 37 |  |
| [SatMaps/web/src/views/ipo/ipoDiagrams.tsx](../../SatMaps/web/src/views/ipo/ipoDiagrams.tsx) | 101 |  |
| [SatMaps/web/src/views/ipo/IpoScreen.tsx](../../SatMaps/web/src/views/ipo/IpoScreen.tsx) | 306 |  |
| [SatMaps/web/src/views/ipo/IpoTilesV2.tsx](../../SatMaps/web/src/views/ipo/IpoTilesV2.tsx) | 199 |  |
| [SatMaps/web/src/views/map/MapScreen.tsx](../../SatMaps/web/src/views/map/MapScreen.tsx) | 428 |  |
| [SatMaps/web/src/views/MapView.tsx](../../SatMaps/web/src/views/MapView.tsx) | 87 |  |
| [SatMaps/web/src/views/market/MarketLine.tsx](../../SatMaps/web/src/views/market/MarketLine.tsx) | 38 |  |
| [SatMaps/web/src/views/market/MarketScreen.tsx](../../SatMaps/web/src/views/market/MarketScreen.tsx) | 275 |  |
| [SatMaps/web/src/views/MatrixView.tsx](../../SatMaps/web/src/views/MatrixView.tsx) | 119 |  |
| [SatMaps/web/src/views/RecordView.tsx](../../SatMaps/web/src/views/RecordView.tsx) | 132 |  |
| [SatMaps/web/src/views/setups/advisor.tsx](../../SatMaps/web/src/views/setups/advisor.tsx) | 391 |  |
| [SatMaps/web/src/views/setups/focus.tsx](../../SatMaps/web/src/views/setups/focus.tsx) | 180 |  |
| [SatMaps/web/src/views/setups/SetupsScreen.tsx](../../SatMaps/web/src/views/setups/SetupsScreen.tsx) | 217 |  |
| [SatMaps/web/src/views/SetupsView.tsx](../../SatMaps/web/src/views/SetupsView.tsx) | 111 |  |
| [SatMaps/web/src/views/StockChart.tsx](../../SatMaps/web/src/views/StockChart.tsx) | 124 |  |
| [SatMaps/web/src/views/today/edge/EdgeDrawer.tsx](../../SatMaps/web/src/views/today/edge/EdgeDrawer.tsx) | 449 |  |
| [SatMaps/web/src/views/today/leaders/LeaderPanel.tsx](../../SatMaps/web/src/views/today/leaders/LeaderPanel.tsx) | 47 |  |
| [SatMaps/web/src/views/today/leaders/LeadersBoard.tsx](../../SatMaps/web/src/views/today/leaders/LeadersBoard.tsx) | 53 |  |
| [SatMaps/web/src/views/today/TodayScreen.tsx](../../SatMaps/web/src/views/today/TodayScreen.tsx) | 724 |  |
| [SatMaps/web/src/views/TodayView.tsx](../../SatMaps/web/src/views/TodayView.tsx) | 101 |  |
| [SatMaps/web/tools/advisor_analysis.py](../../SatMaps/web/tools/advisor_analysis.py) | 350 | `_safe`:27, `_finite`:37, `_stock_eligible`:41, `_stock_record`:48, `_theme_record`:77, `build_request`:89, `validate_response`:179, `build_output`:230, `revalidate_request`:251, `_read_sources`:262, `_write`:267, `_pending`:273, `main`:289 |
| [SatMaps/web/tools/advisor_gemini.py](../../SatMaps/web/tools/advisor_gemini.py) | 104 | `_env_file`:13, `key`:23, `pack`:31, `call`:47, `main`:79 |
| [SatMaps/web/tools/advisor_pi.py](../../SatMaps/web/tools/advisor_pi.py) | 124 | `chart_strip`:29, `facts_for`:50, `names_of`:72, `ask`:79, `parse`:85, `main`:93 |
| [SatMaps/web/tools/barfi_15m.py](../../SatMaps/web/tools/barfi_15m.py) | 116 | `ema`:14, `swings`:21, `load_bars`:28, `read`:40, `main`:95 |
| [SatMaps/web/tools/bhav_store.py](../../SatMaps/web/tools/bhav_store.py) | 188 | `_layout`:17, `_pdate`:23, `sessions`:30, `rows`:49, `_meta_path`:65, `_read_meta`:68, `_session_rows`:72, `_write_memmap`:84, `_frames`:103, `_missing`:112, `_append`:119, `_build_wide`:143, `load_wide`:162, `_main`:179 |
| [SatMaps/web/tools/build_edge.py](../../SatMaps/web/tools/build_edge.py) | 441 | `sma`:32, `ema_series`:33, `adr20`:40, `rvol20`:43, `dcr`:46, `adrmax`:49, `chop_bar`:61, `chopscore`:66, `ti_series`:70, `ti_bands`:78, `vscore`:87, `r2`:104, `ind_values`:105, `ema_last`:119, `_gaps`:124, `ca_check`:134, `_match`:148, `ca_check`:173, `stock_eval`:184, `capped`:243, `_old_capped`:244, `_clean`:255, `_rets`:258, `tw_ret`:260, `lead_ret`:264, `med_ret`:269, `n500_ret`:277, `ranks`:281, `breadth`:290, `theme_eval`:296, `mret`:330, `rel`:333, `phase_of`:336, `rel_walk`:341, `hyst`:347, `edge_core`:359, `phase_block`:364, `_share`:397, `idx`:417 |
| [SatMaps/web/tools/build_ep.py](../../SatMaps/web/tools/build_ep.py) | 216 | `constructive`:30, `load`:45, `news_days`:52, `phase_table`:66, `phase_of`:77, `main`:82 |
| [SatMaps/web/tools/build_ipo.py](../../SatMaps/web/tools/build_ipo.py) | 351 | `num`:29, `add_months`:33, `months_between`:37, `mean`:41, `med`:42, `main`:45, `constructive`:147, `load_n500`:162, `rs_rating`:168, `rs_block`:181, `trend_template`:208, `ipo_history`:224, `evaluate`:271 |
| [SatMaps/web/tools/build_leaders.py](../../SatMaps/web/tools/build_leaders.py) | 204 | `bars`:37, `sma`:41, `cp_series`:45, `swings`:55, `vcp`:68, `burst`:100, `newhigh_flags`:117, `gpass`:151, `why_group`:166, `readiness`:167 |
| [SatMaps/web/tools/build_monitor.py](../../SatMaps/web/tools/build_monitor.py) | 338 | `load`:29, `adjust`:40, `main`:56 |
| [SatMaps/web/tools/build_rts.py](../../SatMaps/web/tools/build_rts.py) | 29 |  |
| [SatMaps/web/tools/build_setups.py](../../SatMaps/web/tools/build_setups.py) | 540 | `bars`:76, `ema`:83, `detect`:88, `swing_highs`:154, `plan`:157, `_mkt`:177, `hz_block`:192, `hz_flag`:193, `band_of`:196, `results_ep`:197, `cushion`:296, `focus_row`:302, `wts`:367, `days_in_zone`:442, `card`:470, `hard_of`:508 |
| [SatMaps/web/tools/build_today.py](../../SatMaps/web/tools/build_today.py) | 41 | `J`:14, `base`:16, `final`:32 |
| [SatMaps/web/tools/chart_review.py](../../SatMaps/web/tools/chart_review.py) | 111 | `gate`:12, `clamp`:17, `_live`:27, `ask`:54, `review`:61, `main`:97 |
| [SatMaps/web/tools/check_median.py](../../SatMaps/web/tools/check_median.py) | 71 |  |
| [SatMaps/web/tools/check_stamps.py](../../SatMaps/web/tools/check_stamps.py) | 27 |  |
| [SatMaps/web/tools/export_today_slice.cjs](../../SatMaps/web/tools/export_today_slice.cjs) | 158 |  |
| [SatMaps/web/tools/focus_rank.py](../../SatMaps/web/tools/focus_rank.py) | 269 | `finite_number`:16, `json_safe_metric`:19, `validate_daily_history`:31, `path_linearity`:56, `tight_close_run`:73, `quality_decision`:91, `selection_decision`:155, `simple_volume_history`:173, `high_volume_history`:223, `focus_order`:256 |
| [SatMaps/web/tools/group_weights.py](../../SatMaps/web/tools/group_weights.py) | 83 | `capped`:20, `_old_capped`:21, `q`:32, `agg`:34, `main`:44 |
| [SatMaps/web/tools/readings.py](../../SatMaps/web/tools/readings.py) | 104 | `hurst`:20, `load`:23, `seg_cuts`:32, `band`:35, `r3`:39, `main`:40 |
| [SatMaps/web/tools/refresh_all.py](../../SatMaps/web/tools/refresh_all.py) | 146 | `log`:27, `run`:31, `bhav_exists`:39, `cf_max`:42, `clear_dir`:48, `snapshot`:52, `restore`:56, `main`:66 |
| [SatMaps/web/tools/run_refresh.ps1](../../SatMaps/web/tools/run_refresh.ps1) | 27 |  |
| [SatMaps/web/tools/stamps.py](../../SatMaps/web/tools/stamps.py) | 178 | `is_trading_day`:8, `prev_trading_day`:14, `expected_day`:19, `sessions_between`:24, `floor_session`:34, `_parquet_max`:40, `_bhav_max`:45, `_json`:54, `source_dates`:58, `file_asof`:103, `require_session`:110, `stamp_all`:116, `write_freshness`:134, `read_freshness`:168, `write_failure`:171 |
| [SatMaps/web/tools/test_advisor_analysis.py](../../SatMaps/web/tools/test_advisor_analysis.py) | 130 | `sources`:6, `test_request_includes_only_eligible_cards_and_explicit_review_examples`:24, `test_stale_source_session_fails_closed`:33, `test_chart_provenance_is_per_entity_and_timeframe_limited`:41, `test_manifest_rejects_stale_session_and_missing_image`:53, `test_manifest_requires_zoned_capture_timestamp`:66, `test_revalidation_detects_changed_sources_and_replaced_screenshot`:75, `test_response_cannot_claim_unseen_timeframe_or_unknown_evidence`:92, `test_timeframe_text_must_cite_matching_chart`:102, `test_import_output_keeps_shared_selection_separate_and_provenance_explicit`:116 |
| [SatMaps/web/tools/test_chart_review.py](../../SatMaps/web/tools/test_chart_review.py) | 19 | `test_waiting_page_is_not_a_chart`:3, `test_failed_fetch_is_not_a_chart`:6, `test_drops_a_rupee_price`:9, `test_drops_an_outside_symbol`:12, `test_keeps_a_plain_note`:15, `test_drops_a_promise_to_read`:18 |
| [SatMaps/web/tools/test_focus_rank.py](../../SatMaps/web/tools/test_focus_rank.py) | 191 | `test_legacy_generated_payload_without_selection_fails_closed`:7, `test_forming_wide_stop_does_not_lead`:12, `test_cap_and_ready_order`:20, `test_dull_range_does_not_lead_on_reward`:28, `test_simple_volume_uses_close_vs_previous_close_not_candle_color`:36, `test_simple_volume_average_includes_current_bar_and_dry_boundary`:48, `test_simple_volume_prior_ten_excludes_current_and_needs_opposite_color`:59, `test_simple_volume_no_opposite_bars_and_short_history_are_unknown_false`:70, `test_simple_volume_blue_streak_counts_raw_bull_pp_even_when_dry`:79, `test_simple_volume_rejects_malformed_rows`:91, `test_path_linearity_uses_up_to_60_changes_and_requires_positive_net_move`:100, `test_tight_close_run_uses_leaders_tolerance_and_three_close_minimum`:107, `test_quality_gate_requires_every_metric_and_rr_cannot_rescue_failure`:112, `test_quality_unknown_and_ready_are_session_bound`:121, `test_quality_treats_negative_path_as_rejected_and_nonfinite_metrics_as_unknown`:129, `test_quality_rejects_nonfinite_supplied_path_and_tightness`:138, `test_quality_needs_recent_participation_and_never_fills_cap`:150, `test_high_volume_priority_and_full_window_coverage`:156, `test_high_volume_upday_uses_candle_close_vs_open_and_positive_volume`:165, `quality_row`:171, `rank_row`:179, `bar`:187 |
| [SatMaps/web/tools/tf_read.py](../../SatMaps/web/tools/tf_read.py) | 108 | `bars`:12, `swings`:30, `structure`:37, `weekly`:46, `read_one`:60, `main`:98 |
| [SatMaps/web/tools/tt_rules.py](../../SatMaps/web/tools/tt_rules.py) | 95 | `_sma`:15, `trend_template`:18, `liquidity`:34, `price_pass`:38, `market_pct`:52, `eligible_symbols`:66, `market_series`:72, `_warm`:90 |
| [SatMaps/web/tools/weights.py](../../SatMaps/web/tools/weights.py) | 68 | `shares`:14, `cap_cr`:28, `set_ratio`:31, `raw_weight`:36, `capped`:41, `ca_match`:54, `bad_days`:57 |
| [SatMaps/web/vite.config.ts](../../SatMaps/web/vite.config.ts) | 35 |  |
| [unidesk/momentum/features/activity.py](../../unidesk/momentum/features/activity.py) | 125 | `_avg_trade_qty`:34, `_q_ratio`:41, `_d_ratio`:52, `_raw_score`:63, `activity_score`:73 |
| [unidesk/momentum/features/adr_atr.py](../../unidesk/momentum/features/adr_atr.py) | 100 | `adr`:29, `true_ranges`:46, `atr`:60, `atr_pct`:77, `today_move_adr`:90 |
| [unidesk/momentum/features/rs.py](../../unidesk/momentum/features/rs.py) | 145 | `window_return`:28, `rs_excess`:45, `percentile_rank`:53, `RSResult`:64, `rs_snapshot`:79, `_mean`:144 |
| [unidesk/momentum/regime_v2.py](../../unidesk/momentum/regime_v2.py) | 272 | `classify_substate`:76, `RegimeRowV2`:138, `RegimeClassifierV2`:150 |

## SatMaps/web/tools/focus_rank.py

[Source](../../SatMaps/web/tools/focus_rank.py)

### finite_number — lines 16–17

```python
   16  def finite_number(value):
   17      return not isinstance(value, bool) and isinstance(value, Real) and math.isfinite(float(value))
```

### json_safe_metric — lines 19–29

```python
   19  def json_safe_metric(value):
   20      """Keep rejected malformed diagnostics serializable without leaking NaN/Infinity."""
   21      if isinstance(value, dict):
   22          return {str(k): json_safe_metric(v) for k, v in value.items()}
   23      if isinstance(value, (list, tuple)):
   24          return [json_safe_metric(v) for v in value]
   25      if isinstance(value, bool) or value is None or isinstance(value, str):
   26          return value
   27      if isinstance(value, Real):
   28          return float(value) if math.isfinite(float(value)) else None
   29      return None
```

### validate_daily_history — lines 31–54

```python
   31  def validate_daily_history(rows, expected_dates=None):
   32      """Validate OHLCV and ordered exchange-session coverage before selection."""
   33      if not isinstance(rows, (list, tuple)) or not rows:
   34          return dict(valid=False, reason='daily history is empty')
   35      dates = []
   36      for row in rows:
   37          if not isinstance(row, dict) or not row.get('d'):
   38              return dict(valid=False, reason='daily bar is missing its session date')
   39          try:
   40              d = date.fromisoformat(str(row['d'])[:10]).isoformat()
   41          except (TypeError, ValueError):
   42              return dict(valid=False, reason='daily bar has an invalid session date')
   43          dates.append(d)
   44          vals = [row.get(k) for k in ('o', 'h', 'l', 'c', 'v')]
   45          if any(not finite_number(v) for v in vals):
   46              return dict(valid=False, reason='OHLCV contains a missing or non-finite value')
   47          o, h, l, c, v = vals
   48          if min(o, h, l, c) <= 0 or v < 0 or l > min(o, c) or h < max(o, c) or l > h:
   49              return dict(valid=False, reason='OHLCV values violate positive-price or candle bounds')
   50      if any(a >= b for a, b in zip(dates, dates[1:])):
   51          return dict(valid=False, reason='daily sessions are duplicated or out of order')
   52      if expected_dates is not None and dates != [str(d)[:10] for d in expected_dates]:
   53          return dict(valid=False, reason='daily bars do not cover the expected exchange sessions')
   54      return dict(valid=True, reason=None, count=len(dates), first=dates[0], last=dates[-1])
```

### path_linearity — lines 56–71

```python
   56  def path_linearity(closes, max_changes=MAX_PATH_CHANGES, min_changes=MIN_PATH_CHANGES):
   57      """Net positive close move divided by total absolute close movement."""
   58      if not isinstance(closes, (list, tuple)) or any(
   59          not finite_number(x) or x <= 0
   60          for x in closes
   61      ):
   62          return dict(status='UNKNOWN', window=0, ratio=None, positive=None)
   63      n = min(max_changes, len(closes) - 1)
   64      if n < min_changes:
   65          return dict(status='UNKNOWN', window=max(0, n), ratio=None, positive=None)
   66      path = closes[-n - 1:]
   67      net = path[-1] - path[0]
   68      total = sum(abs(b - a) for a, b in zip(path, path[1:]))
   69      if total <= 0:
   70          return dict(status='UNKNOWN', window=n, ratio=None, positive=None)
   71      return dict(status='KNOWN', window=n, ratio=net / total, positive=net > 0)
```

### tight_close_run — lines 73–89

```python
   73  def tight_close_run(closes, adr):
   74      """Apply Leaders' rolling close-range tolerance to up to its 15-close window."""
   75      if not isinstance(closes, (list, tuple)) or len(closes) < TIGHT_CLOSE_MIN:
   76          return dict(status='UNKNOWN', run=None, tolerance=None, window=0)
   77      if not finite_number(adr) or adr <= 0:
   78          return dict(status='UNKNOWN', run=None, tolerance=None, window=0)
   79      tol = max(TIGHT_PCT, TIGHT_ADR * adr)
   80      run = 0
   81      for n in range(1, min(TIGHT_CLOSE_MAX, len(closes)) + 1):
   82          sample = closes[-n:]
   83          if any(not finite_number(x) or x <= 0 for x in sample):
   84              return dict(status='UNKNOWN', run=None, tolerance=tol, window=n)
   85          if (max(sample) - min(sample)) / min(sample) * 100 <= tol:
   86              run = n
   87          else:
   88              break
   89      return dict(status='KNOWN', run=run, tolerance=tol, window=min(TIGHT_CLOSE_MAX, len(closes)))
```

### quality_decision — lines 91–153

```python
   91  def quality_decision(row):
   92      """Fail-closed stock-quality decision; source freshness is required."""
   93      failed, unknown, reasons = [], [], []
   94      if row.get('sourceCurrent') is not True:
   95          unknown.append('current source session is missing or mismatched')
   96      adrmax = row.get('adrmax')
   97      if not finite_number(adrmax):
   98          unknown.append('ADRMAX is unavailable for the current session')
   99      elif adrmax < ADRMAX_FLOOR:
  100          failed.append(f'ADRMAX {adrmax:g}% is below {ADRMAX_FLOOR:g}%')
  101      path = row.get('efficiency') or path_linearity(row.get('closes'))
  102      if not isinstance(path, dict): path = dict(status='UNKNOWN', window=0, ratio=None, positive=None)
  103      ratio = path.get('ratio')
  104      path_window = path.get('window')
  105      path_valid = (path.get('status') == 'KNOWN' and finite_number(ratio) and -1 <= ratio <= 1
  106                    and isinstance(path_window, int) and not isinstance(path_window, bool)
  107                    and MIN_PATH_CHANGES <= path_window <= MAX_PATH_CHANGES
  108                    and isinstance(path.get('positive'), bool))
  109      if not path_valid:
  110          unknown.append(f"path efficiency is unknown ({path.get('window', 0)} changes; needs at least {MIN_PATH_CHANGES})")
  111      elif not path['positive'] or ratio < STRAIGHTNESS_FLOOR:
  112          failed.append(f"price path is not positive and sufficiently linear (efficiency {ratio:.3f}; floor {STRAIGHTNESS_FLOOR:.3f})")
  113      tight = row.get('tightness') or tight_close_run(row.get('tightCloses', row.get('closes')), row.get('adr'))
  114      if not isinstance(tight, dict): tight = dict(status='UNKNOWN', run=None, tolerance=None, window=0)
  115      tight_run = tight.get('run')
  116      tight_valid = (tight.get('status') == 'KNOWN' and isinstance(tight_run, int)
  117                     and not isinstance(tight_run, bool) and 0 <= tight_run <= TIGHT_CLOSE_MAX
  118                     and finite_number(tight.get('tolerance')) and tight['tolerance'] > 0)
  119      if not tight_valid:
  120          unknown.append('current-base tightness is unavailable')
  121      elif tight_run < TIGHT_CLOSE_MIN:
  122          failed.append(f"current base has {tight_run} consecutive tight closes; needs {TIGHT_CLOSE_MIN}")
  123      raw_events = row.get('volumeEvents')
  124      if raw_events is None or row.get('volumeCoverage') is not True:
  125          unknown.append('historical participation volume coverage is unavailable')
  126          events = []
  127      else:
  128          events = [e for e in raw_events if isinstance(e, dict)
  129                    and e.get('type') in ('bullPP', 'HVY252', 'HVQ63', 'HVE')
  130                    and isinstance(e.get('d'), str)
  131                    and (e.get('type') != 'HVE' or row.get('lifetimeCoverage') is True)]
  132      if raw_events is not None and row.get('volumeCoverage') is True and not events:
  133          failed.append('no bullish pocket pivot, rolling 252-session high, or rolling 63-session high in the last 60 sessions')
  134      elif events:
  135          reasons.append('historical participation: ' + ', '.join(
  136              f"{e['type']} {e['d']}" for e in events))
  137      reasons = failed + unknown + reasons
  138      status = 'REJECTED' if failed else 'UNKNOWN' if unknown else 'QUALIFIED'
  139      if adrmax is not None and finite_number(adrmax) and adrmax >= ADRMAX_FLOOR:
  140          reasons.append(f'ADRMAX {adrmax:g}% meets {ADRMAX_FLOOR:g}% minimum')
  141      if path_valid and path['positive'] and ratio >= STRAIGHTNESS_FLOOR:
  142          reasons.append(f"price path efficiency {ratio:.3f} over {path_window} changes meets {STRAIGHTNESS_FLOOR:.3f}")
  143      if tight_valid and tight_run >= TIGHT_CLOSE_MIN:
  144          reasons.append(f"current base has {tight_run} consecutive tight closes within {tight['tolerance']:.1f}%")
  145      return dict(status=status, eligible=status == 'QUALIFIED', reasons=reasons,
  146                  metrics=dict(adrmax=adrmax if finite_number(adrmax) else None,
  147                               efficiency=json_safe_metric(path), tightness=json_safe_metric(tight),
  148                               volumeEvents=events or [], volumeCoverage=row.get('volumeCoverage') is True,
  149                               volumeEventDates=sorted({e['d'] for e in events or []}),
  150                               sourceSession=row.get('sourceSession'),
  151                               unsupportedVolumeLabels={'HVO': 'no authoritative acronym mapping',
  152                                                        'HVIPO': 'full listing history unavailable',
  153                                                        'HVE': 'full lifetime coverage unproven'}))
```

### selection_decision — lines 155–171

```python
  155  def selection_decision(row):
  156      quality = quality_decision(row)
  157      execution_reasons = []
  158      status = row.get('status')
  159      if status not in OK or row.get('light') != 'READY': execution_reasons.append('setup is not execution-ready')
  160      rr = row.get('rr')
  161      if not finite_number(rr) or rr <= 0: execution_reasons.append('reward:risk is unavailable')
  162      cushion = row.get('cushion')
  163      if not finite_number(cushion) or cushion < 0.5:
  164          execution_reasons.append('room to stop is below 0.5 normal days or unknown')
  165      stop_adr = row.get('stopAdr')
  166      if not finite_number(stop_adr) or not 0 < stop_adr <= 1.5:
  167          execution_reasons.append('planned stop exceeds 1.5 normal days or is unknown')
  168      execution = dict(status='READY' if not execution_reasons else 'WATCH', reasons=execution_reasons)
  169      overall = quality['status'] if quality['status'] != 'QUALIFIED' else execution['status']
  170      return dict(status=overall, eligible=quality['eligible'] and execution['status'] == 'READY',
  171                  reasons=quality['reasons'] + execution_reasons, quality=quality, execution=execution)
```

### simple_volume_history — lines 173–221

```python
  173  def simple_volume_history(rows, average_length=50, pocket_pivot_lookback=10,
  174                            dry_fraction=0.20, blue_streak_length=2):
  175      """Reproduce `40_volume/simple vol.txt` for ordered {d,o,c,v} bars.
  176  
  177      The Pine SMA includes the current bar and is unavailable before a full
  178      window. Pocket pivots compare against opposite-direction bars in the
  179      preceding lookback only. Return raw event flags even when dry coloring
  180      would take precedence in the indicator.
  181      """
  182      if average_length < 2 or pocket_pivot_lookback < 2 or blue_streak_length < 1:
  183          raise ValueError('volume indicator lengths are outside their allowed minimums')
  184      valid = validate_daily_history(rows)
  185      if not valid['valid']:
  186          raise ValueError(valid['reason'])
  187      bars = []
  188      for row in rows:
  189          if not isinstance(row, dict) or not row.get('d'):
  190              raise ValueError('each volume bar needs date, open, close, and volume')
  191          values = [row.get(k) for k in ('o', 'c', 'v')]
  192          if any(not finite_number(v) for v in values):
  193              raise ValueError('volume bar prices and volume must be finite numbers')
  194          o, c, v = values
  195          if v < 0:
  196              raise ValueError('volume cannot be negative')
  197          bars.append((row['d'], o, c, v))
  198  
  199      out = []
  200      for i, (day, open_, close, volume) in enumerate(bars):
  201          up = close >= open_ if i == 0 else close > bars[i - 1][2]
  202          down = close < open_ if i == 0 else close < bars[i - 1][2]
  203          prev = bars[max(0, i - pocket_pivot_lookback):i]
  204          down_vols = [b[3] for j, b in enumerate(prev, start=max(0, i - pocket_pivot_lookback))
  205                       if (b[2] < b[1] if j == 0 else b[2] < bars[j - 1][2])]
  206          up_vols = [b[3] for j, b in enumerate(prev, start=max(0, i - pocket_pivot_lookback))
  207                     if (b[2] >= b[1] if j == 0 else b[2] > bars[j - 1][2])]
  208          bull = up and bool(down_vols) and volume > max(down_vols)
  209          bear = down and bool(up_vols) and volume > max(up_vols)
  210          sample = bars[max(0, i - average_length + 1):i + 1]
  211          avg = sum(b[3] for b in sample) / average_length if len(sample) == average_length else None
  212          dry = avg is not None and avg > 0 and volume <= avg * dry_fraction
  213          out.append(dict(d=day, up=up, down=down, avg50=avg,
  214                          bullPP=bull, bearPP=bear, dry=dry,
  215                          highUp=up and avg is not None and volume > avg,
  216                          highDown=down and avg is not None and volume > avg,
  217                          blueStreak=False))
  218      for i, snap in enumerate(out):
  219          start = i - blue_streak_length + 1
  220          snap['blueStreak'] = start >= 0 and all(out[j]['bullPP'] for j in range(start, i + 1))
  221      return out
```

### high_volume_history — lines 223–254

```python
  223  def high_volume_history(rows, history_complete=False, yearly_window=252, quarterly_window=63):
  224      """Source-faithful HVE/HVY/HVQ hierarchy; HVE needs proven full history.
  225  
  226      These markers use close > open as their up-day test, distinct from local
  227      Simple Vol's previous-close direction. Full rolling windows are required
  228      for HVY/HVQ; inclusive ties take the highest applicable tier once.
  229      """
  230      valid = validate_daily_history(rows)
  231      if not valid['valid']:
  232          raise ValueError(valid['reason'])
  233      bars = []
  234      for row in rows:
  235          if not isinstance(row, dict) or not row.get('d'):
  236              raise ValueError('each high-volume bar needs date, open, close, and volume')
  237          values = [row.get(k) for k in ('o', 'c', 'v')]
  238          if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in values):
  239              raise ValueError('high-volume prices and volume must be finite numbers')
  240          if values[2] < 0:
  241              raise ValueError('volume cannot be negative')
  242          bars.append((row['d'], values[0], values[1], values[2]))
  243      out = []
  244      for i, (day, open_, close, volume) in enumerate(bars):
  245          label = None
  246          if volume > 0 and close > open_:
  247              if history_complete and (i == 0 or volume >= max(b[3] for b in bars[:i])):
  248                  label = 'HVE'
  249              elif i + 1 >= yearly_window and volume >= max(b[3] for b in bars[i - yearly_window + 1:i + 1]):
  250                  label = 'HVY252'
  251              elif i + 1 >= quarterly_window and volume >= max(b[3] for b in bars[i - quarterly_window + 1:i + 1]):
  252                  label = 'HVQ63'
  253          out.append(dict(d=day, label=label, basis='close>open'))
  254      return out
```

### focus_order — lines 256–269

```python
  256  def focus_order(rows, cap):
  257      elig = [r for r in rows if (r.get('selection') or {}).get('status') == 'READY'
  258              and (r.get('selection') or {}).get('eligible') is True]
  259      elig.sort(key=lambda r: r.get('s') or '')
  260      elig.sort(key=lambda r: (
  261          r.get('adrmax') or 0,
  262          (((r.get('selection') or {}).get('quality') or {}).get('metrics') or {}).get('efficiency', {}).get('ratio') or 0,
  263          bool((((r.get('selection') or {}).get('quality') or {}).get('metrics') or {}).get('volumeEvents')),
  264          (((r.get('selection') or {}).get('quality') or {}).get('metrics') or {}).get('tightness', {}).get('run') or 0,
  265          r.get('themeSeg') or 0,
  266          r.get('score') or 0,
  267          min(r['rr'], 10),
  268      ), reverse=True)
  269      return [r['s'] for r in elig[:cap]]
```


## SatMaps/vendor/usic_setups.py

[Source](../../SatMaps/vendor/usic_setups.py)

### _sma — lines 15–18

```python
   15  def _sma(values: list[float], span: int) -> float | None:
   16      if len(values) < span:
   17          return None
   18      return sum(values[-span:]) / span
```

### _ema_series — lines 21–28

```python
   21  def _ema_series(values: list[float], span: int) -> list[float] | None:
   22      if len(values) < span:
   23          return None
   24      k = 2 / (span + 1)
   25      out = [sum(values[:span]) / span]
   26      for v in values[span:]:
   27          out.append(v * k + out[-1] * (1 - k))
   28      return out
```

### SetupResult — lines 32–37

```python
   32  class SetupResult:
   33      setup_id: str
   34      present: bool
   35      reason: str
   36      spec_ref: str
   37      levels: dict = field(default_factory=dict)
```

### hvc_reclaim — lines 40–76

```python
   40  def hvc_reclaim(highs, lows, closes, volumes, *, vol_mult=2.5, window=15) -> SetupResult:
   41      """§3.1 HVC Reclaim — institutional cost-basis trap (spec §3.1)."""
   42      n = len(closes)
   43      if n < 35:
   44          return SetupResult("HVC_RECLAIM", False, f"needs 35 bars, has {n}", "§3.1")
   45      vma20 = [_sma(volumes[: i + 1], 20) for i in range(n)]
   46      anchor = None
   47      for i in range(n - 2, max(n - 1 - window, 0), -1):
   48          if vma20[i] and volumes[i] >= vol_mult * vma20[i]:
   49              anchor = i
   50              break
   51      if anchor is None:
   52          return SetupResult("HVC_RECLAIM", False, "no HVC anchor in window", "§3.1")
   53      level = closes[anchor]
   54      undercut = any(lows[k] < level for k in range(anchor + 1, n))
   55      reclaim = closes[-1] >= level and (closes[-2] < level or lows[-1] < level)
   56      present = undercut and reclaim
   57      # G-009: the anchor bar is cited structurally (index + level + undercut
   58      # extent) so the surface/export can show WHICH bar is the institutional
   59      # cost-basis anchor — not just a level in prose.
   60      undercut_depth = min(
   61          (level - lows[k]) / level * 100.0
   62          for k in range(anchor + 1, n) if lows[k] < level
   63      ) if undercut else 0.0
   64      return SetupResult(
   65          "HVC_RECLAIM", present,
   66          f"anchor {level:.2f} @{anchor}; undercut {undercut}; reclaim {reclaim}",
   67          "§3.1",
   68          levels={
   69              "hvc_level": level,
   70              "anchor_index": anchor,
   71              "anchor_volume": volumes[anchor],
   72              "anchor_vol_multiple": round(volumes[anchor] / vma20[anchor], 2) if vma20[anchor] else None,
   73              "undercut": undercut,
   74              "undercut_depth_pct": round(undercut_depth, 2) if undercut else 0.0,
   75              "reclaim": reclaim,
   76          })
```

### ma_reclaim — lines 79–118

```python
   79  def ma_reclaim(highs, lows, closes, volumes, *, ema_fast=10, ema_slow=20, sma_long=50) -> SetupResult:
   80      """§3.2 MAR — 10/20 EMA flush-and-reclaim in an uptrend (spec §3.2)."""
   81      e10 = _ema_series(closes, ema_fast)
   82      e20 = _ema_series(closes, ema_slow)
   83      n = len(closes)
   84      if n < sma_long + 1 or e10 is None or e20 is None:
   85          return SetupResult("MA_RECLAIM", False, f"needs {sma_long + 1} bars", "§3.2")
   86      sma50 = sum(closes[-sma_long - 1:-1]) / sma_long
   87      trend_ok = e10[-1] > e20[-1] > sma50
   88      # FIX 2026-10-11: the flush must be on a PRIOR bar (yesterday's low or close under its own 20 EMA) and the reclaim is
   89      # today's close back above today's 20 EMA - a single dip-and-close today no longer satisfies both tests.
   90      flushed = lows[-2] < e20[-2] or closes[-2] < e20[-2]
   91      reclaimed = closes[-1] > e20[-1] and closes[-2] <= max(e20[-2], closes[-1])
   92      vol_ok = n >= 2 and volumes[-1] > volumes[-2]
   93      present = trend_ok and flushed and reclaimed and vol_ok
   94      why = f"trend {trend_ok} · flush {flushed} · reclaim {reclaimed} · vol {vol_ok}"
   95      # G-010: cite the flush anchor bar structurally — the bar that broke the
   96      # 20EMA (the deepest flush session) is the reference for the reclaim.
   97      flush_idx = None
   98      flush_depth = None
   99      # e20 is tail-aligned but SHORTER than closes (n - span + 1 entries):
  100      # align by offset so absolute bar indices stay citable.
  101      offset = n - len(e20)
  102      for k in range(n - 2, max(n - 6, 0), -1):
  103          j = k - offset
  104          if j < 0 or e20[j] is None:
  105              continue
  106          if lows[k] < e20[j]:
  107              depth = (e20[j] - lows[k]) / e20[j] * 100.0
  108              if flush_depth is None or depth > flush_depth:
  109                  flush_idx, flush_depth = k, depth
  110      return SetupResult("MA_RECLAIM", present, why, "§3.2", levels={
  111          "ema20": round(e20[-1], 2),
  112          "flush_index": flush_idx,
  113          "flush_depth_pct": round(flush_depth, 2) if flush_depth is not None else None,
  114          "flushed": flushed,
  115          "reclaimed": reclaimed,
  116          "volume_confirm": vol_ok,
  117          "trend_ok": trend_ok,
  118      })
```

### flat_base_cheat — lines 121–153

```python
  121  def flat_base_cheat(highs, lows, closes, volumes, *, lookback=20, prox=0.97,
  122                      atr_mult=0.65, dry=0.70) -> SetupResult:
  123      """§3.3 Flat Base Cheat — compression at the ceiling (spec §3.3)."""
  124      n = len(closes)
  125      if n < lookback + 15:
  126          return SetupResult("FLAT_BASE_CHEAT", False, "insufficient bars", "§3.3")
  127      ceiling = max(highs[-lookback:-1])
  128      close = closes[-1]
  129      near = prox * ceiling <= close <= ceiling
  130      trs = [max(h - l, abs(h - c2), abs(l - c2)) for h, l, c2 in
  131             zip(highs[-15:], lows[-15:], closes[-16:-1])]
  132      atr14 = sum(trs) / len(trs)
  133      tight = (highs[-1] - lows[-1]) <= atr_mult * atr14
  134      vma = _sma(volumes[-21:-1], 20)
  135      dry_up = vma is not None and volumes[-1] < dry * vma
  136      present = near and tight and dry_up
  137      # G-011: cite the ceiling bar structurally — which session set the
  138      # flat-base ceiling and how close today sits to it.
  139      ceiling_idx = (len(highs) - lookback) + max(
  140          range(len(highs[-lookback:-1])),
  141          key=lambda k: highs[-lookback:-1][k])
  142      return SetupResult("FLAT_BASE_CHEAT", present,
  143                         f"near-ceiling {near} · tight {tight} · dry-up {dry_up}",
  144                         "§3.3", levels={
  145                             "ceiling": ceiling,
  146                             "ceiling_index": ceiling_idx,
  147                             "ceiling_bar": len(highs) - lookback + max(
  148                                 range(len(highs[-lookback:-1])),
  149                                 key=lambda k: highs[-lookback:-1][k]),
  150                             "distance_to_ceiling_pct": round(
  151                                 (ceiling - closes[-1]) / ceiling * 100.0, 2),
  152                             "near": near, "tight": tight, "dry_up": dry_up,
  153                         })
```

### undercut_and_rally — lines 156–187

```python
  156  def undercut_and_rally(highs, lows, closes, delivery_pct=None, *, swing_lookback=20) -> SetupResult:
  157      """§3.4 U&R — swing-low undercut + fast reclaim (spec §3.4). Delivery
  158      participation strengthens it when provided (advisory only)."""
  159      n = len(closes)
  160      if n < swing_lookback + 2:
  161          return SetupResult("UNDERCUT_RALLY", False, "insufficient bars", "§3.4")
  162      swing_low = min(lows[-swing_lookback:-2])
  163      undercut = lows[-2] < swing_low or lows[-1] < swing_low
  164      reclaimed = closes[-1] > swing_low
  165      present = undercut and reclaimed
  166      deliv = ""
  167      if delivery_pct is not None:
  168          deliv = f" · delivery {delivery_pct:.0f}%"
  169      # G-012: cite the undercut bar structurally — which session undercut the
  170      # swing low and how deep, plus the reclaim bar's position.
  171      undercut_idx = None
  172      undercut_depth = None
  173      if undercut:
  174          bars = [(len(lows) - 2, lows[-2]), (len(lows) - 1, lows[-1])]
  175          undercuts = [(idx, low) for idx, low in bars if low < swing_low]
  176          undercut_idx, worst = min(undercuts, key=lambda t: t[1])
  177          undercut_depth = (swing_low - worst) / swing_low * 100.0
  178      return SetupResult("UNDERCUT_RALLY", present,
  179                         f"swing {swing_low:.2f} undercut+reclaimed{deliv}", "§3.4",
  180                         levels={
  181                             "swing_low": swing_low,
  182                             "undercut_index": undercut_idx,
  183                             "undercut_depth_pct": (
  184                                 round(undercut_depth, 2)
  185                                 if undercut_depth is not None else None),
  186                             "reclaimed": reclaimed,
  187                         })
```

### three_bar_reset — lines 190–216

```python
  190  def three_bar_reset(highs, closes, volumes, *, expansion_pct=0.07, vol_mult=2.0, adr=None) -> SetupResult:
  191      """§3.6 3-Bar Reset — post-breakout pullback re-entry (spec §3.6)."""
  192      n = len(closes)
  193      if n < 6:
  194          return SetupResult("THREE_BAR_RESET", False, "insufficient bars", "§3.6")
  195      if adr: expansion_pct = 1.75 * adr / 100   # NSE calibration 2026-10-11: expansion bar >= 1.75x ADR20 (adr in %)
  196      expansion = (closes[-4] - closes[-5]) / closes[-5] if closes[-5] else 0
  197      # Decay is on the three PULLBACK bars (-3,-2,-1); the trigger bar's
  198      # volume legitimately spikes on the break. Lower highs likewise on the
  199      # pullback highs only.
  200      lower_highs = highs[-2] < highs[-3] < highs[-4]
  201      vol_decay = volumes[-2] < volumes[-3] < volumes[-4]
  202      trigger = closes[-1] > highs[-2]
  203      present = expansion >= expansion_pct and lower_highs and vol_decay and trigger
  204      # G-014: cite the structure bars structurally — the expansion bar that
  205      # launched the move and the pullback's fading volume sequence.
  206      return SetupResult("THREE_BAR_RESET", present,
  207                         f"expansion {expansion * 100:.1f}% · reset · trigger {'hit' if trigger else 'pending'}",
  208                         "§3.6", levels={
  209                             "expansion_bar_index": n - 5,
  210                             "expansion_pct": round(expansion * 100, 2),
  211                             "pullback_bars": [n - 3, n - 2, n - 1],
  212                             "vol_decay": vol_decay,
  213                             "lower_highs": lower_highs,
  214                             "trigger": trigger,
  215                             "trigger_level": highs[-2],
  216                         })
```

### base_on_base — lines 219–273

```python
  219  def base_on_base(highs, lows, closes, *, base1_breakage=15, base2_ratio=0.50, adr=None, small=False) -> SetupResult:
  220      """§3.11 Base-on-Base shelf reset (spec §3.11) — shallow Base 2 above a
  221      rising 50-day after a Base 1 breakout. Simplified: Base 1 = the deepest
  222      drawdown in bars [n-40, n-15]; Base 2 = drawdown since that trough."""
  223      if adr and small: base1_breakage = 4 * adr   # NSE calibration 2026-10-11: small caps break base 1 by <= 4x ADR20 (large caps keep 15%)
  224      n = len(closes)
  225      if n < 40:
  226          return SetupResult("BASE_ON_BASE", False, "insufficient bars", "§3.11")
  227      window = closes[-40:]
  228      trough1_i = window.index(min(window[:25]))
  229      trough1 = min(window[:25])
  230      leg_max_i = trough1_i + window[trough1_i:].index(max(window[trough1_i:]))
  231      leg_max = window[leg_max_i]
  232      depth1 = (leg_max - trough1) / trough1 * 100 if trough1 else 0
  233      # Base 2 = the shelf AFTER the leg high (drawdown from the leg max) —
  234      # measuring from the trough would fold Base 1 into Base 2.
  235      shelf = window[leg_max_i:]
  236      depth2 = (leg_max - min(shelf)) / leg_max * 100 if leg_max else 0
  237      shallow = depth2 <= base2_ratio * depth1
  238      holding = closes[-1] >= min(shelf)
  239      # A base requires an actual decline: on a flat series depth1 == 0 makes
  240      # "shallow" trivially true and every flat symbol fires. Require the leg
  241      # to have risen off the trough (the degenerate 0/0 case is not a base).
  242      # Calibration 2026-09-14 (619/1282 firings = no discrimination): add the
  243      # two §3.11 conditions the simplified version omitted, both deterministic:
  244      #   rising 50-day — the S2 shelf forms ABOVE a rising long average
  245      #   shelf above the leg midpoint — Base 2 holds the upper half of the
  246      #     Base-1 breakout leg, not merely above the trough
  247      n50 = min(50, n - 1)
  248      sma50_now = sum(closes[-n50:]) / n50
  249      sma50_prev = sum(closes[-(n50 + 10):-10]) / n50
  250      ma_rising = sma50_now > sma50_prev and closes[-1] > sma50_now
  251      leg_mid = trough1 + 0.5 * (leg_max - trough1)
  252      shelf_above_mid = min(shelf) >= leg_mid
  253      # NSE calibration 2026-10-11: base1_breakage was a dead parameter; it now caps the base-2 shelf depth (15% large caps, 4x ADR small caps)
  254      within_break = depth2 <= base1_breakage
  255      present = shallow and holding and leg_max > trough1 and ma_rising and shelf_above_mid and within_break
  256      # G-017: cite the structure bars — where Base 1's trough and the leg
  257      # high sit, and the Base-2 shelf floor.
  258      return SetupResult("BASE_ON_BASE", present,
  259                         (f"base1 {depth1:.0f}% deep · shelf {depth2:.0f}% · holding {holding}"
  260                          f" · ma50 rising {ma_rising} · shelf above leg mid {shelf_above_mid}"),
  261                         "§3.11", levels={
  262                             "base1_trough": round(trough1, 2),
  263                             "base1_depth_pct": round(depth1, 1),
  264                             "leg_high_index": leg_max_i,
  265                             "leg_high": round(leg_max, 2),
  266                             "base2_shelf_low": round(min(shelf), 2),
  267                             "base2_depth_pct": round(depth2, 1),
  268                             "ma50": round(sma50_now, 2),
  269                             "shallow": shallow,
  270                             "holding": holding,
  271                             "ma_rising": ma_rising,
  272                             "shelf_above_mid": shelf_above_mid,
  273                         })
```

### d2_inside_day_continuation — lines 276–323

```python
  276  def d2_inside_day_continuation(opens, highs, lows, closes, volumes,
  277                                 *, day1_min=0.07, day1_max=0.15,
  278                                 vol_mult=2.0, day2_vol_ratio=0.6, adr=None) -> SetupResult:
  279      """§3.8 D2 inside-day continuation — the SPEC's three-day sequence, which
  280      the generic inside_bar detector does NOT satisfy (it checks one bar, not
  281      the Day1 volume-explosion + Day2 enclosure + Day3 break triple).
  282  
  283      Day1: close-to-prior-close move between +7% and +15% on volume >= 2x SMA20.
  284      Day2: fully enclosed by Day1's range on volume < 0.6x of Day1.
  285      Day3: breaks Day1's high (the continuation trigger).
  286      """
  287      n = len(closes)
  288      if n < 3:
  289          return SetupResult("D2_CONTINUATION", False, f"needs 3 bars, has {n}", "§3.8")
  290      d1, d2, d3 = n - 3, n - 2, n - 1   # the LAST three bars are the sequence
  291      vma20 = _sma(volumes[:n - 2], 20)
  292      day1_move = (closes[d1] - (closes[d1 - 1] if d1 > 0 else opens[d1])) / (
  293          closes[d1 - 1] if d1 > 0 else opens[d1])
  294      day1_volume_ok = vma20 is not None and volumes[d1] >= vol_mult * vma20
  295      if adr: day1_min, day1_max = 2 * adr / 100, 4 * adr / 100   # NSE calibration 2026-10-11: day 1 = 2x-4x ADR20
  296      day1_locked = highs[d1] == lows[d1]   # a band-locked day 1 (high = low) is not a tradeable range
  297      day1_ok = day1_min <= day1_move <= day1_max and day1_volume_ok and not day1_locked
  298      enclosed = (highs[d2] <= highs[d1] and lows[d2] >= lows[d1]
  299                  and opens[d2] >= lows[d1])
  300      day2_vol_ok = volumes[d2] < day2_vol_ratio * volumes[d1]
  301      day3_break = closes[d3] > highs[d1]
  302  
  303      checks = {
  304          "day1_move_pct": round(day1_move * 100, 2),
  305          "day1_volume_ok": day1_volume_ok,
  306          "day1_move_ok": day1_min <= day1_move <= day1_max,
  307          "day2_enclosed": enclosed,
  308          "day2_volume_ok": day2_vol_ok,
  309          "day3_break": day3_break,
  310      }
  311      failures = [k for k, v in checks.items() if v is False]
  312      present = day1_ok and enclosed and day2_vol_ok and day3_break
  313      reason = "all three days conform" if present else "failed: " + ", ".join(failures)
  314      return SetupResult("D2_CONTINUATION", present, reason, "§3.8", levels={
  315          "day1_close": closes[d1],
  316          "day1_high": highs[d1],
  317          "day1_volume": volumes[d1],
  318          "day2_high": highs[d2],
  319          "day2_low": lows[d2],
  320          "day2_volume": volumes[d2],
  321          "day3_close": closes[d3],
  322          **checks,
  323      })
```

### avwap_pocket_pivot — lines 326–384

```python
  326  def avwap_pocket_pivot(opens, highs, lows, closes, volumes, *,
  327                         anchor_high=None, anchor_low=None, anchor_index=None,
  328                         vol_mult=1.5, prox_pct=2.0) -> SetupResult:
  329      """G-013 — AVWAP Pocket Pivot (USIC playbook): a pocket-pivot volume
  330      signature (up-day volume >= vol_mult x the max DOWN-day volume in the
  331      last 10 sessions) occurring AT the anchored VWAP (price within prox_pct
  332      of the AVWAP, closing above it). Both conditions asserted independently —
  333      each must be capable of failing alone."""
  334      n = len(closes)
  335      if n < 11:
  336          return SetupResult("AVWAP_PP", False, f"needs 11 bars, has {n}", "§3.12",
  337                             levels={"avwap": None, "pocket_pivot": False})
  338      if anchor_high is None or anchor_low is None:
  339          return SetupResult("AVWAP_PP", False,
  340                             "AVWAP anchor (high/low at the anchor bar) required",
  341                             "§3.12", levels={"avwap": None, "pocket_pivot": False})
  342  
  343      # pocket-pivot volume signature: today's volume >= vol_mult x the max
  344      # DOWN-day volume in the last 10 sessions
  345      down_vols = [volumes[k] for k in range(n - 11, n - 1) if closes[k] < opens[k]]  # bars -11..-2
  346      max_down_vol = max(down_vols) if down_vols else 0.0
  347      pocket_pivot = volumes[-1] >= vol_mult * max_down_vol and closes[-1] > opens[-1]
  348  
  349      # anchored VWAP from the anchor bar's typical price
  350      cum_pv = cum_v = 0.0
  351      avwap_val = None
  352      ah = anchor_high
  353      al = anchor_low
  354      # FIX 2026-10-11: a TRUE anchored VWAP - the sum starts AT the anchor bar (the 20-session swing low), not at bar 0 of the
  355      # whole history. Without anchor_index the old whole-series behaviour is kept for callers that pass none.
  356      a0 = 0 if anchor_index is None else max(0, min(int(anchor_index), n - 1))
  357      for k in range(a0, n):
  358          typical = (ah + al + closes[k]) / 3.0 if k == a0 else (
  359              (highs[k] + lows[k] + closes[k]) / 3.0)
  360          v = volumes[k]
  361          cum_pv += typical * v
  362          cum_v += v
  363          avwap_val = cum_pv / cum_v
  364      at_avwap = abs(closes[-1] - avwap_val) / avwap_val * 100.0 <= prox_pct         and closes[-1] >= avwap_val
  365  
  366      present = pocket_pivot and at_avwap
  367      failures = []
  368      if not pocket_pivot:
  369          failures.append("RULE_POCKET_PIVOT_VOLUME")
  370      if not at_avwap:
  371          failures.append("RULE_AT_AVWAP")
  372      return SetupResult("AVWAP_PP", present,
  373                         "pocket pivot at AVWAP" if present else "; ".join(failures),
  374                         "§3.12", levels={
  375                             "avwap": round(avwap_val, 2), "anchor_index": a0,
  376                             "pocket_pivot": pocket_pivot,
  377                             "at_avwap": at_avwap,
  378                             # the pocket-pivot volume signature itself: today's
  379                             # volume vs the max DOWN-day volume of the last 10
  380                             # sessions (None when there was no down day)
  381                             "vol_vs_down_max": (
  382                                 round(volumes[-1] / max_down_vol, 2)
  383                                 if max_down_vol > 0 else None),
  384                         })
```


## SatMaps/web/tools/tt_rules.py

[Source](../../SatMaps/web/tools/tt_rules.py)

### trend_template — lines 18–32

```python
   18  def trend_template(c, h, l, rs, end=None):
   19      """Per-stock checks on lists of closes/highs/lows. Returns ([[label, True/False/None] x 8], hi52, lo52)."""
   20      end = len(c) if end is None else end; p = c[end - 1]
   21      s50, s150, s200 = _sma(c, 50, end), _sma(c, 150, end), _sma(c, 200, end)
   22      s200m = _sma(c, 200, end - TT['ttRising']) if end >= 200 + TT['ttRising'] else None
   23      W = TT['win52']; hi52, lo52 = max(h[max(0, end - W):end]), min(l[max(0, end - W):end]); full = end >= W
   24      T = [["Price above 150 & 200-day", (p > s150 and p > s200) if s150 and s200 else None],
   25           ["150-day above 200-day", (s150 > s200) if s150 and s200 else None],
   26           ["200-day rising for a month", (s200 > s200m) if s200 and s200m else None],
   27           ["50-day above 150 & 200-day", (s50 > s150 and s50 > s200) if s50 and s150 and s200 else None],
   28           ["Price above 50-day", (p > s50) if s50 else None],
   29           ["30%+ above the 52-week low", (p >= lo52 * TT['ttLow']) if full or p >= lo52 * TT['ttLow'] else None],
   30           ["Within 25% of the 52-week high", p >= hi52 * TT['ttHigh']],
   31           ["RS rank 70+", (rs >= TT['ttRs']) if rs is not None else None]]
   32      return T, hi52, lo52
```

### price_pass — lines 38–50

```python
   38  def price_pass(C, H, L):
   39      """Wide frames (dates x symbols, NaN = no bar). Returns (pass7, bars): checks 1-7 on each stock's own bars, and its bar count."""
   40      P = pd.DataFrame(False, index=C.index, columns=C.columns); NB = pd.DataFrame(0, index=C.index, columns=C.columns, dtype='int64')
   41      for s in C.columns:
   42          m = C[s].notna().to_numpy()
   43          if not m.any(): continue
   44          c = C[s][m]; h = H[s][m]; l = L[s][m]
   45          s50, s150, s200 = (c.rolling(n, min_periods=n).mean() for n in (50, 150, 200))
   46          s200m = s200.shift(TT['ttRising'])
   47          hi = h.rolling(TT['win52'], min_periods=1).max(); lo = l.rolling(TT['win52'], min_periods=1).min()
   48          ok = (c > s150) & (c > s200) & (s150 > s200) & (s200 > s200m) & (s50 > s150) & (s50 > s200) & (c > s50) & (c >= lo * TT['ttLow']) & (c >= hi * TT['ttHigh'])
   49          P.loc[m, s] = ok.to_numpy(); NB.loc[m, s] = np.arange(1, m.sum() + 1)
   50      return P, NB
```

### market_pct — lines 52–58

```python
   52  def market_pct(C, H, L, liq, eligible):
   53      """Market-wide % passing checks 1-7 per day. eligible: wide bool frame (on the stock list and not SME); liq: liquidity() output (20-session median traded value, Rs Cr).
   54      Returns DataFrame(index=dates, columns=[pct, n, p])."""
   55      P, NB = price_pass(C, H, L)
   56      U = eligible & C.notna() & (liq >= TT['mktLiqCr']) & (NB >= TT['mktMinBars'])
   57      n = U.sum(axis=1); p = (U & P).sum(axis=1)
   58      return pd.DataFrame(dict(pct=(100 * p / n.replace(0, np.nan)).round(1), n=n, p=p))
```


## SatMaps/web/tools/build_edge.py

[Source](../../SatMaps/web/tools/build_edge.py)

### adr20 — lines 40–42

```python
   40  def adr20(b):   # unidesk adr(): mean(H-L) of the 20 bars BEFORE today, as % of today's close
   41      if len(b) < 21: return None
   42      return round(st.mean(x[2] - x[3] for x in b[-21:-1]) / b[-1][4] * 100, 2)
```

### rvol20 — lines 43–45

```python
   43  def rvol20(b):  # build_theme_matrix: today's volume / mean of the previous 20 sessions
   44      if len(b) < 21: return None
   45      m = st.mean(x[5] for x in b[-21:-1]); return round(b[-1][5] / m, 2) if m else None
```

### dcr — lines 46–47

```python
   46  def dcr(bar):   # (close-low)/(high-low); 1.0 when high == low (legacy clRange rule)
   47      rng = bar[2] - bar[3]; return round((bar[4] - bar[3]) / rng, 3) if rng > 0 else 1.0
```

### adrmax — lines 49–59

```python
   49  def adrmax(b, look=250, frac=0.15, green='candle', denom='low'):
   50      w = b[-look:]; g = []
   51      for i, x in enumerate(w):
   52          pc = b[len(b) - len(w) + i - 1][4] if len(b) - len(w) + i - 1 >= 0 else None
   53          is_g = x[4] > x[1] if green == 'candle' else (pc is not None and x[4] > pc)
   54          if not is_g: continue
   55          den = x[3] if denom == 'low' else pc
   56          if den: g.append((x[2] - x[3]) / den * 100)
   57      if len(g) < 4: return None, 0, 0
   58      g.sort(reverse=True); k = max(1, int(round(len(g) * frac)))
   59      return round(sum(g[:k]) / k, 2), len(g), k
```

### chop_bar — lines 61–65

```python
   61  def chop_bar(x):
   62      o, h, l, c = x[1], x[2], x[3], x[4]
   63      body = abs((o - c) / o) * 100 if c >= o else abs((c - o) / c) * 100
   64      lh = abs((h - l) / l) * 100 if l else 0
   65      return None if lh == 0 else 100 - body / lh * 100
```

### chopscore — lines 66–68

```python
   66  def chopscore(b, length=1000):
   67      v = [chop_bar(x) for x in b[-length:]]; v = [x for x in v if x is not None]
   68      return round(st.mean(v), 2) if v else None
```

### ti_series — lines 70–77

```python
   70  def ti_series(b, fast=5, slow=65, kind='ema'):
   71      c = [x[4] for x in b]
   72      if kind == 'ema':
   73          f, s_ = ema_series(c, fast), ema_series(c, slow)
   74      else:
   75          f = [sum(c[i-fast+1:i+1]) / fast if i >= fast - 1 else None for i in range(len(c))]
   76          s_ = [sum(c[i-slow+1:i+1]) / slow if i >= slow - 1 else None for i in range(len(c))]
   77      return [round(a / z, 4) if a and z else None for a, z in zip(f, s_)]
```

### ti_bands — lines 78–85

```python
   78  def ti_bands(series, look=500):
   79      """INFERRED reading of 'minimum bullish/bearish intensity from the previous 500 bars': the lowest TI seen while the stock was in an
   80      up-leg (TI>1 and rising for 5 bars) and the highest TI seen in a down-leg (TI<1 and falling 5 bars). Closed code: the real rule may differ."""
   81      s = [x for x in series[-look-1:-1] if x is not None]; ups, dns = [], []
   82      for i in range(5, len(s)):
   83          if s[i] > 1 and all(s[j] > s[j-1] for j in range(i-4, i+1)): ups.append(s[i])
   84          if s[i] < 1 and all(s[j] < s[j-1] for j in range(i-4, i+1)): dns.append(s[i])
   85      return (round(min(ups), 4) if ups else None, round(max(dns), 4) if dns else None, len(s))
```

### vscore — lines 87–102

```python
   87  def vscore(b, look=90):
   88      out = {'count': 0, 'score': 0.0, 'hv1y': 0, 'hvq': 0, 'ppv': 0, 'events': []}
   89      if len(b) < 64 + look: return None
   90      for i in range(len(b) - look, len(b)):
   91          x = b[i]
   92          if not x[4] > x[1]: continue  # author: candles with close < open are ignored; use close > open
   93          v = x[5]; v50 = st.mean(y[5] for y in b[i-50:i]); rv = v / v50 if v50 else 0
   94          hv1y = i >= 252 and v > max(y[5] for y in b[i-252:i])
   95          hvq = v > max(y[5] for y in b[i-63:i])
   96          downs = [y[5] for y in b[i-10:i] if y[4] < y[1]]
   97          ppv = rv >= 2 or (bool(downs) and v > max(downs))
   98          if hv1y or hvq or ppv:
   99              out['count'] += 1; out['score'] += rv; out['hv1y'] += hv1y; out['hvq'] += hvq; out['ppv'] += ppv
  100              out['events'].append([x[0], round(rv, 2), 'HV1Y' if hv1y else 'HVQ' if hvq else 'PPV'])
  101      out['score'] = round(out['score'], 1); out['hv1yAvail'] = len(b) >= 252 + look
  102      return out
```

### stock_eval — lines 184–218

```python
  184  def stock_eval(s):
  185      r, a = ROWS[s], IND.get(s)
  186      if not a or not a['adr20']: return None
  187      c = SER[s][-1][4]; adr = a['adr20']; plan = r.get('plan') or {}
  188      piv, src = plan.get('pivot'), 'plan pivot'
  189      if r.get('lcPivot'): piv, src = r['lcPivot'], 'base pivot'
  190      if piv is None: piv, src = round(ema_last([x[4] for x in SER[s][-160:]], 21), 2), '21-day average (no pivot)'
  191      unit = piv * adr / 100; ext = (c - piv) / unit
  192      zlo, zhi, stretch = r2(piv), r2(piv + RULES['zoneAdr'] * unit), r2(piv + RULES['stretchAdr'] * unit)
  193      state = 'below' if ext < RULES['inZoneLoAdr'] else 'in' if c <= zhi else 'near' if c <= stretch else 'stretched'
  194      hist = r.get('reactorHist') or []; nA = sum(h[2] == 'A' for h in hist); nD = sum(h[2] == 'D' for h in hist)
  195      target, stop = plan.get('target'), plan.get('stop'); rr = r2((target - c) / (c - stop), 1) if target and stop and c > stop else None
  196      ep, eS = (r.get('id') or {}).get('ep'), (r.get('id') or {}).get('eSess')
  197      stateTxt = {'in': f'in the entry zone ₹{zlo}–{zhi}', 'near': f'{ext:.1f} ADR above the pivot, just over the zone ₹{zlo}–{zhi}', 'stretched': f'stretched {ext:.1f} ADR above the pivot', 'below': f'{-ext:.1f} ADR below the pivot ₹{zlo}'}[state]
  198      chk = [
  199        dict(k='Leader', ok=(r.get('rs63Pctile') or 0) >= RULES['leaderRs'], v=f"RS {int(r.get('rs63Pctile') or 0)}"),
  200        dict(k='Momentum', ok=(a['ti'] or 0) >= RULES['tiStrong'] and a['tiRising'], v=f"TI {a['ti'] or 0:.2f} {'▲' if a['tiRising'] else '▼'}"),
  201        dict(k='Accumulation', ok=(nA > nD and nA >= 1) or (not hist and (a['deliv'] or 0) >= 60 and a['dcr10'] >= .6), v=f"{nA} strong / {nD} weak"),
  202        dict(k='Entry risk', ok=state == 'in' and (rr is None or rr >= RULES['minRr']), v=f"{ext:+.1f} ADR · {state}" + (f" · R:R {rr}" if rr is not None else '')),
  203        dict(k='Catalyst', ok=bool(ep) or (eS is not None and eS <= RULES['catalystSess']), v='EP' if ep else (f"results {eS}d ago" if eS is not None else 'none'))]
  204      passes = sum(x['ok'] for x in chk); L, M, A, E = (chk[i]['ok'] for i in range(4))
  205      risk = r2(stop) if stop else r2(piv - unit)
  206      ca = bool(r.get('caSuspect')) or bool(CA.get(s))
  207      hz = r.get('hazards') or []   # NSE calibration 2026-10-11: names that cannot be exited intraday never get an EDGE verdict
  208      blk = [z for z in hz if z in ('T2T', 'BE', 'BZ', 'CIRCUIT_2PCT', 'GSM') or (z.startswith('ASM') and z[3:].isdigit() and int(z[3:]) >= 2)]
  209      if blk and not ca: verdict = ['BLOCKED', f"hard to exit ({', '.join(blk)}): no plan card, no shortlist"]
  210      elif ca: verdict = ['CHECK', f"corporate action on {CA[s]} — prices adjusted, but the plan pivot may be in old units; check the chart" if CA.get(s) else "legacy corporate-action flag — prices may be unadjusted"]
  211      elif L and (M or A) and E: verdict = ['EDGE', f"leader {stateTxt} — risk below ₹{risk}"]
  212      elif L and (M or A) and state == 'near': verdict = ['WAIT', f"leader {stateTxt} — wait for ₹{zlo}–{zhi}"]
  213      elif L and (M or A) and state == 'stretched': verdict = ['WAIT', f"leader but {stateTxt} — wait for a pullback to ₹{zlo}–{zhi}"]
  214      elif L and (M or A): verdict = ['WATCH', f"leader {stateTxt} — needs to reclaim ₹{zlo}"]
  215      elif passes >= 3: verdict = ['WATCH', f"{passes}/5 signals but not a leader yet"]
  216      else: verdict = ['NO EDGE', f"{passes}/5 signals — " + ', '.join(x['k'].lower() for x in chk if not x['ok']) + ' failing']
  217      return dict(c=c, ind=a, checks=[[x['k'], x['ok'], x['v']] for x in chk], passes=passes, verdict=verdict, state=state, ext=r2(ext, 2),
  218                  pivot=r2(piv), pivotSrc=src, zone=[zlo, zhi], stretch=stretch, risk=risk, rr=rr, nA=nA, nD=nD, ep=bool(ep), eSess=eS, eDate=(r.get('id') or {}).get('eDate'), ca=ca, caDate=CA.get(s), adj=ADJ.get(s))
```

### theme_eval — lines 296–320

```python
  296  def theme_eval(k, G, RH, parent):
  297      g = G[k]; mem = [s for s in g['members'] if s in ROWS]; rk = RH[k]; i0 = len(DATES) - (NR + 1)
  298      br = [breadth(mem, i0 + j) for j in range(NR + 1)]
  299      climb = rk[-1 - RULES['climbWindow']] - rk[-1]; low_j = max(range(len(rk) - 1), key=lambda j: (rk[j], j)); since = W[low_j]
  300      sinceTxt = datetime.strptime(since, '%Y-%m-%d').strftime('%b %d')
  301      hist = [h for s in mem for h in (ROWS[s].get('reactorHist') or [])]; nA = sum(h[2] == 'A' for h in hist); nD = sum(h[2] == 'D' for h in hist)
  302      pm = parent(g); pl = 'sector' if G is INDS else 'ind'
  303      t20, i20 = tw_ret(mem, len(DATES) - 1, 20), tw_ret(pm, len(DATES) - 1, 20)
  304      ms = sorted((s for s in mem if s in EV and not EV[s]['ca']), key=lambda s: (-EV[s]['passes'], -(ROWS[s].get('rs63Pctile') or 0)))
  305      trad = [s for s in ms if EV[s]['passes'] >= RULES['tradeablePasses'] and EV[s]['checks'][0][1] and (ROWS[s].get('adtvCr') or 0) >= RULES['minAdtvCr']]
  306      b0, b10 = br[-1] or 0, br[-11] or 0
  307      chk = [
  308        ['Climbing', climb >= RULES['climbPlaces'], f"{climb:+d} places · #{rk[-1]}/{len(G)}"],
  309        ['Broadening', b0 >= RULES['broadPct'] and b0 >= b10, f"{b0}% > 50-day ({b0 - b10:+d} in 10d)"],
  310        ['Accumulation', nA > nD and nA >= RULES['minAccum'], f"{nA} strong / {nD} weak"],
  311        ['Beats parent', t20 is not None and i20 is not None and t20 > i20, f"{t20*100:+.1f}% vs {pl} {i20*100:+.1f}%" if t20 is not None and i20 is not None else 'n/a'],
  312        ['Tradeable', bool(trad), ', '.join(trad[:3]) or 'none']]
  313      p = sum(x[1] for x in chk)
  314      if len(mem) < 3: verdict = ['THIN', f"only {len(mem)} stock{'s' if len(mem) != 1 else ''} — judge the stock, not the group"]
  315      elif chk[0][1] and chk[1][1] and chk[2][1]: verdict = ['EDGE', f"money rotating in since {sinceTxt}, broadening with accumulation — " + (f"act in {', '.join(trad[:2])}" if trad else f"no member at a low-risk entry yet; watch {', '.join(ms[:2])}")]
  316      elif chk[4][1] and not chk[1][1]: verdict = ['NARROW', f"one-stock move — trade {trad[0]}, not the group"]
  317      elif chk[0][1]: verdict = ['WATCH', f"climbing since {sinceTxt} but " + ', '.join(x[0].lower() for x in chk if not x[1]) + ' failing']
  318      else: verdict = ['NO EDGE', f"{p}/5 signals — " + ', '.join(x[0].lower() for x in chk if not x[1]) + ' failing' + (f"; best member {ms[0]} ({EV[ms[0]]['verdict'][0]})" if ms else '')]
  319      return dict(checks=chk, passes=p, verdict=verdict, since=since, sinceTxt=sinceTxt, climb=climb, nA=nA, nD=nD, t20=r2(t20 * 100 if t20 is not None else None, 1), ind20=r2(i20 * 100 if i20 is not None else None, 1),
  320                  rank=rk, breadth=br, top=[[s, EV[s]['passes'], EV[s]['verdict'][0]] for s in ms[:3]], n=len(mem))
```

### hyst — lines 347–358

```python
  347  def hyst(seq, lb, db):  # hysteresis: keep the last level/direction unless the new reading clears the band on the other side
  348      L = D = None; st_ = []
  349      for x in seq:
  350          if x is None: st_.append(None); continue
  351          r, d = x
  352          if L is None: L, D = r >= 0, d >= 0
  353          if L and r < -lb: L = False
  354          elif not L and r > lb: L = True
  355          if D and d < -db: D = False
  356          elif not D and d > db: D = True
  357          st_.append('POWERING UP' if L and D else 'COOLING OFF' if L else 'TURNING UP' if D else 'FALLING BACK')
  358      return st_
```

### phase_block — lines 364–392

```python
  364  def phase_block(G, RH, EVAL):
  365      out = {}
  366      for k, g in G.items():
  367          mem = [s for s in g['members'] if s in ROWS and s in S]
  368          if not mem: continue
  369          rk = RH[k]; seq = rel_walk(mem); WALKS[(id(G), k)] = (len(mem), seq); hs = hyst(seq, PH['levelBand'], PH['dirBand']) if len(mem) >= PH['minN'] else [None] * len(seq)
  370          ph, phw = hs[-1], hs[-1 - PH['wk']]; r, d = (seq[-1] or (None, None))
  371          e = EVAL.get(k) if EVAL else None
  372          br = e['breadth'] if e else [breadth(mem, I_ - j) for j in (10, 0)]
  373          b0, b10 = br[-1], br[-11] if e else br[0]
  374          t20 = tw_ret(mem, I_, 20); t20 = None if t20 is None else t20 * 100
  375          hist = [h for s in mem for h in (ROWS[s].get('reactorHist') or [])]; nA = sum(h[2] == 'A' for h in hist); nD = sum(h[2] == 'D' for h in hist)
  376          db = None if b0 is None or b10 is None else b0 - b10
  377          warn = None
  378          if t20 is not None and db is not None:
  379              if nA >= 2 and nA > nD and db > 0 and t20 <= PH['accMaxT20']: warn = 'acc'
  380              elif ((nD >= 2 and nD > nA) or db <= -PH['brMove']) and t20 >= PH['distMinT20']: warn = 'dist'
  381          div = None
  382          if t20 is not None and db is not None:
  383              if t20 > 0 and db <= -PH['brMove']: div = 'narrowing'
  384              elif t20 <= 0 and db >= PH['brMove']: div = 'early'
  385          one = None
  386          rr = sorted(((S[s][DATES[I_]][3] / S[s][DATES[I_ - 20]][3] - 1) * 100, s) for s in mem if DATES[I_] in S[s] and DATES[I_ - 20] in S[s])
  387          P = sum(x for x, _ in rr if x > 0)
  388          if len(rr) >= PH['oneMinN'] and P > 0 and rr[-1][0] / P >= PH['oneShare']: one = [rr[-1][1], round(rr[-1][0] / P, 2)]
  389          out[k] = dict(few=len(mem) < PH['minN'], ph=ph, phWk=phw, rel=r2(r, 1), d10=r2(d, 1), rk=rk[-1], rk5=rk[-6] - rk[-1], rk20=rk[-21] - rk[-1], rkWk=rk[-6], n=len(G),
  390                        br=b0, dbr=db, t20=r2(t20, 1), nA=nA, nD=nD, warn=warn, div=div, one=one,
  391                        edge=(e['verdict'][0] == 'EDGE') if e else None, edgeWk=edge_core(rk, br, mem, -PH['wk']) if e else None)
  392      return out
```


## SatMaps/web/tools/weights.py

[Source](../../SatMaps/web/tools/weights.py)

### set_ratio — lines 31–35

```python
   31  def set_ratio(pairs):
   32      """pairs = [(cap, turnover)] over the universe -> median cap/turnover, used for names without a cap; the imputed cap is
   33      limited to the universe median cap (a hot unlisted-in-snapshot name must not borrow a large-cap weight from its turnover)."""
   34      v = [c / t for c, t in pairs if c and t]; _RATIO[0] = st.median(v) if v else 1.0
   35      cs = [c for c, _ in pairs if c]; _RATIO[1] = st.median(cs) if cs else None
```

### raw_weight — lines 36–40

```python
   36  def raw_weight(cap, turn):
   37      t = max(turn or 0.0, 0.0)
   38      c = cap if cap else min(t * (_RATIO[0] or 1.0), _RATIO[1] or float('inf'))
   39      if not c or not t: return 0.0
   40      return (c ** A_CAP) * (t ** A_TURN)
```

### capped — lines 41–52

```python
   41  def capped(w, cap_max=CAP_MAX):
   42      n = len(w); tot = sum(w)
   43      if not n: return []
   44      if not tot: return [1 / n] * n
   45      w = [x / tot for x in w]; c = max(cap_max, 1 / n)
   46      for _ in range(50):
   47          over = [x > c + 1e-12 for x in w]
   48          if not any(over): break
   49          ex = sum(x - c for x, o in zip(w, over) if o); free = sum(x for x, o in zip(w, over) if not o)
   50          if not free: break
   51          w = [c if o else x + ex * x / free for x, o in zip(w, over)]
   52      return w
```

### ca_match — lines 54–56

```python
   54  def ca_match(r):
   55      if not r or r <= 0: return None
   56      best = min(CANDS, key=lambda c: abs(log(r / c))); return best if abs(log(r / best)) < 0.06 else None
```

### bad_days — lines 57–68

```python
   57  def bad_days(dates, closes, opens=None, band=BAND):
   58      """Dates whose close-to-close move is beyond the band and not explained by a split/bonus (open/prev-close ratio match)."""
   59      out = []
   60      for i in range(1, len(closes)):
   61          a, b = closes[i - 1], closes[i]
   62          if not a or not b: continue
   63          m = b / a - 1
   64          if abs(m) <= band: continue
   65          if opens and opens[i] and ca_match(opens[i] / a): continue
   66          if ca_match(b / a) and m < 0: continue
   67          out.append((dates[i], round(m * 100, 1)))
   68      return out
```


## SatMaps/web/tools/build_leaders.py

[Source](../../SatMaps/web/tools/build_leaders.py)

### cp_series — lines 45–51

```python
   45  def cp_series(o, h, l, c, v):
   46      out = [0]
   47      for i in range(1, len(c)):
   48          va = v[max(0, i - 50):i]; avg = sum(va) / len(va); rg = h[i] - l[i]; loc = (c[i] - l[i]) / rg if rg > 0 else 0.5
   49          up, dn = c[i] > c[i - 1], c[i] < c[i - 1]
   50          out.append(1 if (up and loc >= .5) or (dn and v[i] < avg) else -1 if (up and loc < .5 and v[i] >= avg) or (dn and loc < .5 and v[i] > avg) else 0)
   51      return out
```

### swings — lines 55–66

```python
   55  def swings(h, l, k):
   56      """Alternating swing highs/lows (pivot = extreme of +-k bars), oldest first: [(i, 'H'|'L', price)]."""
   57      pts = []
   58      for i in range(k, len(h) - k):
   59          if h[i] == max(h[i - k:i + k + 1]): pts.append((i, 'H', h[i]))
   60          if l[i] == min(l[i - k:i + k + 1]): pts.append((i, 'L', l[i]))
   61      alt = []
   62      for p in pts:
   63          if alt and alt[-1][1] == p[1]:
   64              if (p[1] == 'H' and p[2] >= alt[-1][2]) or (p[1] == 'L' and p[2] <= alt[-1][2]): alt[-1] = p
   65          else: alt.append(p)
   66      return alt
```

### vcp — lines 68–98

```python
   68  def vcp(o, h, l, c, v, adr):
   69      W = R['vcpWin']; n = len(c)
   70      if n < W + 10 or not adr: return None
   71      off = n - W; hh, ll = h[off:], l[off:]
   72      sw = swings(hh, ll, R['vcpSwing'])
   73      # pullbacks: each swing high -> next swing low, depth %
   74      pb = []
   75      for a, b in zip(sw, sw[1:]):
   76          if a[1] == 'H' and b[1] == 'L': pb.append(dict(hi=a[2], lo=b[2], i=a[0] + off, j=b[0] + off, d=round((a[2] - b[2]) / a[2] * 100, 1)))
   77      # the base starts at the highest swing high of the window; keep the pullbacks from there on
   78      if not pb: return None
   79      top = max(range(len(pb)), key=lambda k: pb[k]['hi']); pb = pb[top:]
   80      # unfinished last leg: from the last swing high to the lowest low after it (counts while the pullback is still forming)
   81      last_hi_i = pb[-1]['i']; tail = [x for x in sw if x[0] + off > pb[-1]['j']]
   82      if tail and tail[-1][1] == 'H':
   83          i0 = tail[-1][0] + off; lo_after = min(l[i0:]); d = round((tail[-1][2] - lo_after) / tail[-1][2] * 100, 1)
   84          if d >= 1: pb.append(dict(hi=tail[-1][2], lo=lo_after, i=i0, j=l.index(lo_after, i0), d=d, open=True))
   85      depths = [x['d'] for x in pb][-R['vcpMaxC']:]
   86      contracting = len(depths) >= R['vcpMinC'] and all(b < a for a, b in zip(depths, depths[1:])) and depths[0] <= R['vcpMaxFirst'] and depths[-1] <= (R['vcpLastAdr'] * adr if adr else R['vcpLastMax'])   # NSE: last contraction <= 2.5x ADR
   87      pivot = round(pb[-1]['hi'], 2); dist = round((pivot / c[-1] - 1) * 100, 1)
   88      v10, v50 = sum(v[-10:]) / 10, sum(v[-60:-10]) / 50; dry = round(v10 / v50, 2) if v50 else None
   89      tol = max(R['tightPct'], R['tightAdr'] * adr)  # % band for "tight"
   90      run = 1
   91      for k in range(2, min(15, n) + 1):
   92          w = c[-k:]
   93          if (max(w) - min(w)) / min(w) * 100 <= tol: run = k
   94          else: break
   95      tight = run >= R['tightN']
   96      ready = (contracting or tight) and -1.0 <= dist <= (R['readyAdr'] * adr if adr else R['readyPivot'])   # NSE: within 1.25 normal days of the pivot and (dry is not None and dry <= R['vcpDryUp']) and c[-1] >= l[-1]
   97      return dict(depths=depths, n=len(depths), contracting=contracting, pivot=pivot, dist=dist, dry=dry, tightN=run, tightTol=round(tol, 1), tight=tight, ready=bool(ready),
   98                  baseDays=n - 1 - pb[0]['i'] if pb else None)
```

### burst — lines 100–114

```python
  100  def burst(o, h, l, c, v, adr, ds):
  101      """Stockbee momentum burst within the last mbDays sessions. Type '4%': close >= +4% on volume above the prior day, prior day quiet
  102      (|move| <= 1% or down), close in the top 40% of the range. Type '3d10': up 10%+ over 3 days with each day up."""
  103      out = None
  104      for back in range(R['mbDays']):
  105          i = len(c) - 1 - back
  106          if i < 25: break
  107          ch = (c[i] / c[i - 1] - 1) * 100; prev = (c[i - 1] / c[i - 2] - 1) * 100; rg = h[i] - l[i]; dcr = (c[i] - l[i]) / rg if rg > 0 else 1.0
  108          rng5 = st.mean((h[k] - l[k]) / c[k] * 100 for k in range(i - 5, i)); quiet = rng5 <= R['mbQuietAdr'] * (adr or 99) * 1.0
  109          if ch >= max(R['mbPct'], R['mbAdr'] * (adr or 0)) and v[i] > v[i - 1] and prev <= R['mbPrevMax'] and dcr >= R['mbDcr'] and quiet:
  110              out = dict(kind='4%', d=ds[i], ago=back, ch=round(ch, 1), dcr=round(dcr, 2), vx=round(v[i] / v[i - 1], 1), quiet=quiet); break
  111          r3 = (c[i] / c[i - 3] - 1) * 100
  112          if r3 >= max(R['mb3d'], R['mb3dAdr'] * (adr or 0)) and all(c[k] > c[k - 1] for k in range(i - 2, i + 1)):
  113              out = dict(kind='3 days', d=ds[i], ago=back, ch=round(r3, 1), dcr=round(dcr, 2), vx=round(v[i] / max(1, st.mean(v[i - 23:i - 3])), 1), quiet=quiet); break
  114      return out
```

### newhigh_flags — lines 117–124

```python
  117  def newhigh_flags(rl, c, last=120):
  118      """flags for the last `last` sessions (earlier ones False): value above the max of the previous rsHiWin sessions (needs 20+ before)."""
  119      n = len(c); W = R['rsHiWin']; a = np.array([np.nan if x is None else x for x in rl], float); p = np.array(c, float)
  120      fR, fP = [False] * n, [False] * n
  121      for i in range(max(20, n - last), n):
  122          lo_ = max(0, i - W); pr = a[lo_:i]; pr = pr[~np.isnan(pr)]
  123          fR[i] = bool(not np.isnan(a[i]) and pr.size and a[i] > pr.max()); fP[i] = bool(p[i] > p[lo_:i].max())
  124      return fR, fP
```


## SatMaps/web/tools/build_setups.py

[Source](../../SatMaps/web/tools/build_setups.py)

### detect — lines 88–152

```python
   88  def detect(s, ds, o, h, l, c, v, dp, adr, rvol, ipo_listed):
   89      """price-only tags with their plan levels {tag: (pivot, stop)}"""
   90      n = len(c); out = {}
   91      if n < 12: return out
   92      sma = lambda k: sum(c[-k:]) / k if n >= k else None
   93      s20, s50, s200 = sma(20), sma(50), sma(200); px = c[-1]
   94      a20, a50 = s20 is not None and px > s20, s50 is not None and px > s50
   95      a200 = (px > s200) if s200 is not None else None
   96      # IPO base (legacy §4.4; prior box excludes the listing day: FIX)
   97      if ipo_listed and n >= 12:
   98          hb, lb = (h[-20:-1], l[-20:-1]) if n >= 21 else (h[1:-1], l[1:-1])
   99          ph, pl = max(hb), min(lb); depth = (ph - pl) / ph if ph else 1
  100          if depth <= 0.28:
  101              turn = c[-1] * v[-1] / 1e7
  102              if px >= ph and c[-1] > c[-2] and (rvol is None or rvol >= 1.4 or turn >= 1.0): out['IPO_BREAKOUT'] = (ph, pl)
  103              elif pl <= px < ph and px >= ph * 0.96: out['IPO_SETUP'] = (ph, pl)
  104      # MA pullback: EXACT legacy rule (build_theme_matrix.py A4.3): above the 50 AND 200-day average (a young listing with
  105      # < 200 bars fails, as in legacy), price within 2% of EMA10 (seeded 20 bars back) / EMA20 (seeded 30 back) / SMA20,
  106      # rVol <= 1.2, 10-day high >= 2% above the close, RS vs the market median: 3M >= +2.5 pts or 1M >= +1.0 pt.
  107      if a50 and a200 is True and n >= 20:
  108          e10 = c[-20]
  109          for x in c[-19:]: e10 = x * 2 / 11 + e10 * 9 / 11
  110          e20 = c[-30] if n >= 30 else c[0]
  111          for x in c[(-29 if n >= 30 else 1):]: e20 = x * 2 / 21 + e20 * 19 / 21
  112          near = min(abs(px - e10), abs(px - e20), abs(px - s20)) / px <= (0.5 * adr / 100 if adr else 0.02)   # NSE: within 0.5 ADR
  113          rv = v[-1] / (sum(v[-21:-1]) / 20) if n >= 21 and sum(v[-21:-1]) else None
  114          c21 = (px / c[-22] - 1) * 100 if n >= 22 else None; c63 = (px / c[-64] - 1) * 100 if n >= 64 else None
  115          rsq = (c63 is not None and c63 - MKT[63] >= 2.5) or (c21 is not None and c21 - MKT[21] >= 1.0)
  116          if near and rv is not None and rv <= 1.2 and max(h[-10:]) >= px * (1 + (0.5 * adr / 100 if adr else 0.02)) and rsq:   # NSE: 10-day high >= 0.5 ADR above
  117              i = min(range(n - 5, n), key=lambda k: l[k]); stop = l[i]
  118              ma = min((e10, e20, s20), key=lambda m: abs(px - m))      # legacy _ma_pullback_levels: the MA that was tested
  119              if adr: stop = min(stop, ma - 0.25 * adr / 100 * px)
  120              out['MA_PULLBACK'] = (h[i], stop)
  121      # Squeeze (legacy §4.1)
  122      if n >= 26 and adr and adr >= 1.5:
  123          tr = [max(h[-i] - l[-i], abs(h[-i] - c[-i - 1]), abs(l[-i] - c[-i - 1])) for i in range(1, 25)]
  124          r0 = (sum(tr[:5]) / 5) / (sum(tr[:20]) / 20); r1 = (sum(tr[1:6]) / 5) / (sum(tr[1:21]) / 20)
  125          bh, bl = max(h[-10:]), min(l[-10:])   # NSE calibration: box <= 3x ADR (was a fixed 12%)
  126          if r0 < 0.78 and r1 < 0.82 and (bh - bl) / px * 100 <= 3 * adr and a20 and a50 and rvol is not None and rvol <= 1.25: out['SQUEEZE'] = (bh, bl)
  127      # High tight flag (NSE calibration 2026-10-11): +90% in 40 sessions (low -> peak), flag since the peak <= 25% deep,
  128      # close in the top 20% of the flag. Gated later like the noisy types (leader = TT >= 6/8 and RS 70+).
  129      if n >= 45 and adr:
  130          pk = max(range(n - 40, n), key=lambda k: h[k]); lo0 = min(l[n - 40:pk + 1])
  131          if pk < n - 2 and lo0 and h[pk] / lo0 - 1 >= 0.90:
  132              fl = min(l[pk:]); fh = h[pk]
  133              if (fh - fl) / fh <= 0.25 and (px - fl) / (fh - fl) >= 0.80: out['HTF'] = (fh, fl)
  134      if n >= 35:
  135          r = hvc_reclaim(h, l, c, v)
  136          if r.present: a = r.levels['anchor_index']; out['HVC_RECLAIM'] = (h[-1], min(l[a + 1:]))
  137          r = ma_reclaim(h, l, c, v)
  138          if r.present: fi = r.levels.get('flush_index'); out['MA_RECLAIM'] = (h[-1], min(l[fi] if fi is not None else l[-2], l[-1]))
  139          r = flat_base_cheat(h, l, c, v)
  140          if r.present: out['FLAT_BASE_CHEAT'] = (r.levels['ceiling'], min(l[-10:]))
  141          r = undercut_and_rally(h, l, c, dp[-1])
  142          if r.present: out['UNDERCUT_RALLY'] = (h[-1], min(l[-2:]))
  143          r = three_bar_reset(h, c, v, adr=adr)
  144          if r.present: out['THREE_BAR_RESET'] = (r.levels['trigger_level'], None)
  145          r = base_on_base(h, l, c, adr=adr, small=(sum(c[i] * v[i] for i in range(-20, 0)) / 20 / 1e7) < 25)
  146          if r.present: out['BASE_ON_BASE'] = (r.levels['leg_high'], r.levels['base2_shelf_low'])
  147          r = d2_inside_day_continuation(o, h, l, c, v, adr=adr)
  148          if r.present: out['D2_CONTINUATION'] = (r.levels['day1_high'], r.levels['day2_low'])
  149          sw = min(range(n - 20, n), key=lambda k: l[k])
  150          r = avwap_pocket_pivot(o, h, l, c, v, anchor_high=h[sw], anchor_low=l[sw], anchor_index=sw)
  151          if r.present: out['AVWAP_PP'] = (h[-1], min(r.levels['avwap'], l[-1]))
  152      return out
```

### plan — lines 157–175

```python
  157  def plan(tag, pivot, stop, h, px, adr, young):
  158      if pivot is None or stop is None or not (0 < stop < pivot): return None
  159      past = ((px - pivot) / pivot * 100) / adr if adr else None
  160      at, ext, chase = (R['ipoAt'], R['ipoExt'], R['ipoChase']) if young else (R['atBand'], R['extBand'], R['chaseBand'])
  161      at, ext, chase = at + SHIFT, ext + SHIFT, chase + SHIFT
  162      state = None if past is None else 'below' if past < R['below'] else 'at' if past <= at else 'extended' if past <= ext else 'chase' if past <= chase else 'wait'
  163      entry = px if state in ('extended', 'chase', 'wait') else pivot
  164      risk = entry - stop; stopPct = risk / entry * 100; stopAdr = stopPct / adr if adr else None
  165      cands = sorted(x for x in swing_highs(h) + ([max(h[-250:])] if len(h) >= 250 else []) if x > entry * 1.0025)
  166      tgt, src = None, None
  167      for x in cands:
  168          if (x - entry) / risk >= R['minRR']: tgt, src = x, 'swing high'; break
  169      if tgt is None: tgt, src = (entry * (1 + R['adrK'] * adr / 100), 'four normal days') if adr else (None, None)
  170      room = round((cands[0] - entry) / risk, 2) if cands else None
  171      nb, wb = (R['ipoStopNormal'], R['ipoStopWide']) if young else (R['stopNormal'], R['stopWide'])
  172      band = 'refuse' if stopPct > R['refusePct'] else 'normal' if stopAdr is not None and stopAdr <= nb else 'wide' if stopAdr is not None and stopAdr <= wb else 'too wide'
  173      return dict(pivot=round(pivot, 2), stop=round(stop, 2), target=round(tgt, 2) if tgt else None, tsrc=src, entry=round(entry, 2), state=state,
  174                  pastAdr=round(past, 2) if past is not None else None, stopPct=round(stopPct, 1), stopAdr=round(stopAdr, 2) if stopAdr is not None else None,
  175                  rr=round((tgt - entry) / risk, 2) if tgt else None, room=room, band=band)
```

### focus_row — lines 302–341

```python
  302  def focus_row(x):
  303      s = x['s']
  304      ind = ((EJ.get('stocks') or {}).get(s) or {}).get('ind') or {}
  305      tw = ((RD.get(s) or {}).get('tailwind') or {})
  306      qds, qo, qh, ql, qc, qv, _ = bars(s, limit=312)
  307      history = [dict(d=qds[i], o=qo[i], h=qh[i], l=ql[i], c=qc[i], v=qv[i]) for i in range(len(qds))]
  308      date_ix = {d: i for i, d in enumerate(DATES)}
  309      first_all = next((d for d in DATES if d in S[s]), None)
  310      first_ix = date_ix.get(first_all, len(DATES)) if first_all else len(DATES)
  311      current_ix = date_ix.get(SESSION, -1)
  312      expected = DATES[max(first_ix, current_ix - 311):current_ix + 1] if current_ix >= 0 else []
  313      history_ok = bool(history) and validate_daily_history(history, expected)['valid']
  314      recent = history[-60:]
  315      closes = [r['c'] for r in history[-61:]] if history_ok else []
  316      ep_source_current = EPJ.get('session') == SESSION
  317      is_fresh_breakout = x.get('status') == 'Breakout today' or (ep_source_current and bool((EPBY.get(s) or {}).get('age') == 0))
  318      tight_closes = closes[:-1] if is_fresh_breakout else closes
  319      volume_events, volume_coverage = [], history_ok
  320      if history_ok:
  321          pp, highs = simple_volume_history(history), high_volume_history(history)
  322          by_date = {}
  323          for snap in pp[-60:]:
  324              if snap['bullPP']: by_date.setdefault(snap['d'], set()).add('bullPP')
  325          for snap in highs[-60:]:
  326              if snap['label'] in ('HVE', 'HVY252', 'HVQ63'): by_date.setdefault(snap['d'], set()).add(snap['label'])
  327          volume_events = [dict(d=d, type=t) for d in sorted(by_date) for t in sorted(by_date[d])]
  328      current_sources = all((source.get('session') == SESSION) for source in (LD, SL, EJ))
  329      q = dict(s=s, sourceCurrent=history_ok and bool(qds) and qds[-1] == SESSION and current_sources,
  330               sourceSession=qds[-1] if qds else None, adrmax=ind.get('adrmax'),
  331               efficiency=path_linearity(closes), tightCloses=tight_closes, adr=x.get('adr'),
  332               volumeEvents=volume_events, volumeCoverage=volume_coverage and current_sources,
  333               status=x.get('status'), light=x.get('light'), rr=(x.get('plan') or {}).get('rr'),
  334               cushion=cushion(x), stopAdr=(x.get('plan') or {}).get('stopAdr'))
  335      decision = selection_decision(q)
  336      result = dict(q)
  337      result.update(selection=decision, score=x.get('score') or 0,
  338                    themeSeg=tw.get('seg') or 0, adrmax=ind.get('adrmax'),
  339                    efficiency=decision['quality']['metrics']['efficiency'],
  340                    volumeChar=bool(volume_events), tightness=decision['quality']['metrics']['tightness'])
  341      return result
```

### card — lines 470–503

```python
  470  def card(x):
  471      P_ = x['plan']; adr_ = x['adr'] or 0; piv, stp, ent = P_['pivot'], P_['stop'], P_['entry']
  472      rps = ent - stp; budget = CAPITAL * RISK_PCT / 100; sh = int(min(budget / rps, CAPITAL / ent)) if rps > 0 else 0
  473      near = round(piv * (1 - 0.5 * adr_ / 100), 2); gap = round(piv * (1 + 0.5 * adr_ / 100), 2)
  474      entry = {'E1': f'Buy-stop order at ₹{piv:.2f}: it fills only if the price trades through the trigger.',
  475               'E2': f'Buy only on a close above ₹{piv:.2f}, no higher than ₹{gap:.2f}.',
  476               'E3': f'Buy only if the price comes back to ₹{piv:.2f}. Limit order at that price, valid 3 sessions.'}[STYLE]
  477      EPS = ('EP_EVENT', 'EP_DELAYED', 'UNVERIFIED')
  478      if x['owner'] in EPS:   # NSE: the pre-open auction prices the news at the open; next-open buys lost money (NSE_CALIBRATION.md)
  479          e_ = EPBY.get(x['s']) or {}
  480          entry = (f"Event day: buy only above the opening-range high (first 15 minutes) once it holds - not at the next open."
  481                   if e_.get('age') == 0 else
  482                   f"Delayed EP: wait for the pullback to rest 3-15 sessions above ₹{stp:.2f}, then buy back through ₹{piv:.2f}. Never at the next open after the event.")
  483      warn = []
  484      if x.get('bandPct') and P_['stopPct'] > x['bandPct']:
  485          warn.append(f"Stop is {P_['stopPct']:.1f}% away, more than one {x['bandPct']}% price band: a locked day can jump it, the real loss can be bigger.")
  486      risk = piv - stp; r_to = round((piv - x['px']) / risk, 2) if risk > 0 else None
  487      cap_ok = P_['stopAdr'] is not None and P_['stopAdr'] <= 1.5
  488      if P_['stopAdr'] is not None and not cap_ok:
  489          warn.append(f"Stop is {P_['stopAdr']:.1f} normal days, over the 1.5-day anticipation cap.")
  490      watch_ = [f'closes above ₹{piv:.2f} on at least 1.5x usual volume', f'stays above ₹{stp:.2f}']
  491      if x['status'] == 'Tightening': watch_.append('daily ranges keep shrinking')
  492      if x['statusNote']: watch_.append(x['statusNote'])
  493      return dict(s=x['s'], light=x['light'], status=x['status'], note=x['statusNote'], flags=x['hflag'], warn=warn, selection=x['selection'], results=results_ep(x['s']) if x['owner'] in EPS else None, type=x['owner'], th=x['th'], px=x['px'], rr=P_['rr'],
  494                  day=days_in_zone(x['s']), watch=watch_,
  495                  alerts=[f'₹{near:.2f} getting close (half a normal day below)', f'₹{piv:.2f} trigger', f'₹{stp:.2f} stop'],
  496                  entry=entry, skip=f'Skip if it opens above ₹{gap:.2f} (more than half a normal day past the trigger).',
  497                  stop=dict(px=stp, pct=P_['stopPct'], adr=P_['stopAdr'], band=P_['band'], perShare=round(rps, 2), cap15=cap_ok),
  498                  rToTrigger=r_to,
  499                  target=dict(px=P_['target'], src=P_['tsrc'], rr=P_['rr']),
  500                  size=dict(shares=sh, loss=round(sh * rps), committed=round(sh * ent), basis=f'default account ₹{CAPITAL:,} · {RISK_PCT:g}% risk per trade'),
  501                  exit='Sell half at the target or +20%, whichever comes first; after +1R move the stop to the entry; sell the rest on a close under the 10-day line. (default, not validated)',
  502                  drop=[f'close under ₹{stp:.2f}', '10 sessions in the zone without a trigger', '3 sessions extended past the trigger'],
  503                  plan=P_)
```


## SatMaps/web/tools/build_ipo.py

[Source](../../SatMaps/web/tools/build_ipo.py)

### rs_block — lines 181–206

```python
  181  def rs_block(b, n500, rsr):
  182      """RS line = close / Nifty 500 (scaled to 100 on the listing day). RS new high before price: the RS line made a new high (since listing)
  183      in the last 10 sessions while the close did not (F5: thesetupfactory / Deepvue)."""
  184      d, c = b["d"], b["c"]; L = []; base = None
  185      for di, ci in zip(d, c):
  186          ix = n500.get(di)
  187          if ix is None or not ci: L.append(None); continue
  188          r = ci / ix
  189          if base is None: base = r
  190          L.append(round(r / base * 100, 2))
  191      nh = []
  192      hiR = hiC = -1
  193      for i, (r, ci) in enumerate(zip(L, c)):
  194          newR = r is not None and r > hiR and i >= 5; newC = ci > hiC and i >= 5
  195          if r is not None and r > hiR: hiR = r
  196          if ci > hiC: hiC = ci
  197          if newR: nh.append(i)
  198          b.setdefault("_newC", []).append(newC)
  199      n = len(c); recent = [i for i in nh if i >= n - 10]
  200      price_nh10 = any(b["_newC"][max(0, n - 10):])
  201      before = bool(recent and not price_nh10 and n >= 20)
  202      gap = round((max(c) / c[-1] - 1) * 100, 1) if c[-1] else None
  203      rp = (rsr or (None, False))
  204      return dict(line=L, nh=[i for i in nh if i >= n - 60],
  205                  item=dict(rsNh=bool(recent), rsNhBefore=before, rsNhDay=(d[recent[-1]] if recent else None), pxFromHigh=gap,
  206                            rsPct=rp[0], rsShort=not rp[1], rsChg20=(round(L[-1] - L[-21], 1) if n > 21 and L[-1] and L[-21] else None)))
```

### trend_template — lines 208–222

```python
  208  def trend_template(b, rs):
  209      """Minervini trend template, 8 checks. A check needs enough history; None = not checkable yet (young IPO)."""
  210      c = b["c"]; n = len(c); h, l = b["h"], b["l"]
  211      sma = lambda k, end=n: (sum(c[end - k:end]) / k) if end >= k else None
  212      p = c[-1]; s50, s150, s200 = sma(50), sma(150), sma(200); s200m = sma(200, n - 21) if n >= 221 else None
  213      hi52, lo52 = max(h[-250:]), min(l[-250:])
  214      T = [["Price above 150 & 200-day", (p > s150 and p > s200) if s150 and s200 else None],
  215           ["150-day above 200-day", (s150 > s200) if s150 and s200 else None],
  216           ["200-day rising for a month", (s200 > s200m) if s200 and s200m else None],
  217           ["50-day above 150 & 200-day", (s50 > s150 and s50 > s200) if s50 and s150 and s200 else None],
  218           ["Price above 50-day", (p > s50) if s50 else None],
  219           ["30%+ above the low", p >= lo52 * 1.30],
  220           ["Within 25% of the high", p >= hi52 * 0.75],
  221           ["RS rating 70+", (rs >= 70) if rs is not None else None]]
  222      return dict(checks=T, pass_=sum(1 for _, x in T if x), can=sum(1 for _, x in T if x is not None))
```

### evaluate — lines 271–348

```python
  271  def evaluate(b, k, it, listed, idx):
  272      """Evaluate one IPO as of bar k (0-based since listing)."""
  273      R = RULES; c, o, h, l, v, t = b["c"], b["o"], b["h"], b["l"], b["v"], b["t"]
  274      age = k  # sessions since the listing day
  275      close = c[k]; ldh, ldl = h[0], l[0]
  276      issue = it["issue"]
  277      retI = round((close / issue - 1) * 100, 2) if issue else None
  278      retL = round((close / c[0] - 1) * 100, 2)
  279      turn = med(t[max(0, k - 19): k + 1]); liq = turn is not None and turn >= R["minCr"]
  280      adr = mean([(h[i] - l[i]) / c[i] * 100 for i in range(max(0, k - 19), k + 1) if c[i]]) or 0
  281      top_i = max(range(0, k + 1), key=lambda i: h[i]); top = h[top_i]; since = k - top_i
  282      low_since = min(l[top_i: k + 1]); depth = round((top - low_since) / top * 100, 2) if top else None
  283      # buy point: prior 20-day high (fewer bars while young), pause = (20d high - 10d low) / 20d high
  284      p0 = max(0, k - 20); hi20 = max(h[p0:k]) if k >= 1 else None; lo10 = min(l[max(0, k - 9): k + 1])
  285      pause = round((hi20 - lo10) / hi20 * 100, 2) if hi20 else None
  286      sma20 = mean(c[max(0, k - 19): k + 1]) if k >= 9 else None
  287      va = v[max(0, k - 50): k]; rvol = round(v[k] / mean(va), 2) if len(va) >= 5 and mean(va) else None
  288      rng = h[k] - l[k]; cl = (c[k] - l[k]) / rng if rng > 0 else 0.5; chg = (c[k] / c[k - 1] - 1) * 100 if k >= 1 else 0
  289      circuit = c[k] > 0 and rng / c[k] * 100 <= 0.8 and cl >= 0.85 and any(abs(abs(chg) - x) <= 0.4 for x in (2, 5, 10, 20))
  290      dist = round((hi20 - close) / hi20 * 100, 2) if hi20 else None  # + = below the buy point
  291      bo = bool(hi20 and age >= R["minAge"] and pause is not None and pause <= R["pauseMaxPct"] and close > hi20 and rvol is not None
  292                and rvol >= R["boRvol"] and close > o[k] and sma20 is not None and close > sma20 and not circuit)
  293      # base shape (nse-base-map.pine:878-900; top = highest high since listing)
  294      shape, fast = None, False
  295      if it["kind"] == "ipo":
  296          r7 = c[max(0, k - 6): k + 1]; rh, rl = max(h[max(0, k - 6): k + 1]), min(l[max(0, k - 6): k + 1])
  297          right_tight = close > 0 and (rh - rl) / close * 100 <= max(R["rightTightPct"], adr * 2.2) and close >= rl + (rh - rl) * 0.55
  298          if age < R["minAge"]: shape = "Listing week"
  299          elif top_i <= 6 and top_i >= 2 and 5 <= since <= 7: shape = "IPO flag"
  300          elif 3 <= age <= 7 and right_tight: shape = "J-curve"
  301          elif depth is not None and depth > R["carveDepth"]: shape = "Bottom carving"
  302          elif depth is not None and 10 <= depth <= 20 and since <= 15: shape = "Shallow base"
  303          elif depth is not None and depth < 20 and 63 <= since <= 126: shape = "Shallow wide base"
  304          elif depth is not None and 30 <= depth <= 35 and 10 <= since <= 25: shape = "Deep base"
  305          elif depth is not None and 30 <= depth <= 35 and since >= 126: shape = "Deep wide base"
  306          elif top_i <= 25: shape = "IPO base"
  307          else: shape = "Late base"
  308          fast = bool(depth is not None and depth >= 30 and since < 10 and close >= top * 0.96)
  309      in_base = shape not in (None, "Listing week", "Bottom carving") and since >= R["minBaseDays"] and pause is not None and pause <= R["pauseMaxPct"]
  310      checks = [["Above issue", bool(issue and close >= issue), f"{retI:+.1f}% vs issue" if retI is not None else "issue price unknown"],
  311                ["Above listing-day high", close >= ldh, f"{(close / ldh - 1) * 100:+.1f}% vs day-1 high"],
  312                ["Base formed", in_base, (shape or "no base") + (f", {depth:.0f}% deep" if depth is not None and shape not in (None, "Listing week") else "")],
  313                ["Near buy point", bool(dist is not None and (bo or (0 <= dist <= R["nearPct"]))), "breaking out today" if bo else (f"{dist:.1f}% below" if dist is not None and dist >= 0 else (f"{-dist:.1f}% above" if dist is not None else "-"))],
  314                ["Tradeable", liq, f"₹{turn:.1f} Cr/day" if turn is not None else "-"]]
  315      # verdict
  316      if it["kind"] != "ipo":
  317          vd = ["—", "Not a real IPO (direct listing, demerger, relisting or not on the NSE IPO list yet). No IPO base is read."]
  318      elif age < R["minAge"]:
  319          vd = ["WATCH", f"Listing week (day {age + 1}). Price is still being discovered; no base yet."]
  320      elif not liq:
  321          vd = ["NO EDGE", f"Too thin to trade: about ₹{(turn or 0):.1f} Cr a day (need ₹{R['minCr']:.0f} Cr)."]
  322      elif close < ldl or (issue and close < issue):
  323          vd = ["NO EDGE", "Below the listing-day low or the issue price. Buyers from the listing are losing money."]
  324      elif shape == "Bottom carving":
  325          vd = ["WATCH", f"Bottom carving: {depth:.0f}% below its high. " + ("Wait for a developed bottom." if depth >= R["carveWait"] else "Too deep to buy yet.")]
  326      elif bo and dist is not None and -dist <= R["nearPct"]:
  327          vd = ["EDGE", f"Breaking out today above ₹{hi20:,.2f} on {rvol:.1f}x volume after a {pause:.0f}% pause."]
  328      elif fast:
  329          vd = ["WAIT", "Deep base came back to its high in under two weeks: too fast. Let it build a proper base."]
  330      elif in_base and dist is not None and 0 <= dist <= R["nearPct"] and sma20 and close >= sma20:
  331          vd = ["EDGE", f"{dist:.1f}% under the buy point ₹{hi20:,.2f}. Base: {shape.lower()}, {depth:.0f}% deep."]
  332      elif in_base and dist is not None and dist < 0:
  333          vd = ["WAIT", f"Above the buy point already ({-dist:.1f}%). Wait for a new pause."]
  334      elif in_base and dist is not None and dist <= R["waitPct"]:
  335          vd = ["WAIT", f"In a base, {dist:.1f}% under the buy point ₹{hi20:,.2f}. Wait until it is within 5%."]
  336      else:
  337          vd = ["WATCH", f"No usable base yet ({shape.lower() if shape else 'no shape'}{f', pause {pause:.0f}%' if pause is not None else ''})."]
  338      # volume trend: 10-day average volume vs the 40 days before it (<0.8 drying up, >1.25 rising)
  339      v10, v40 = v[max(0, k - 9): k + 1], v[max(0, k - 49): max(0, k - 9)]
  340      vtr = round(mean(v10) / mean(v40), 2) if len(v40) >= 10 and mean(v40) else None
  341      # weak closes near the high and failed breaks over the base (chartforge setupFocus.ts squats / failedPokes)
  342      sq = sum(1 for i in range(top_i + 1, k + 1) if h[i] >= top * 0.985 and (h[i] - l[i]) > 0 and (c[i] - l[i]) / (h[i] - l[i]) < 0.45)
  343      pk = sum(1 for i in range(top_i + 1, k + 1) if h[i] >= top and c[i] < top)
  344      return dict(d=b["d"][k], v=vd[0], why=vd[1], checks=checks, passes=sum(1 for x in checks if x[1]), age=age, close=close,
  345                  ldh=ldh, ldl=ldl, ldc=c[0], retI=retI, retL=retL, turn=round(turn, 2) if turn is not None else None, liq=liq,
  346                  top=top, since=since, depth=depth, shape=shape, fast=fast, pivot=round(hi20, 2) if hi20 else None, pause=pause,
  347                  dist=dist, rvol=rvol, bo=bo, sma20=round(sma20, 2) if sma20 else None, sq=sq, pk=pk, inBase=in_base,
  348                  aIssue=bool(issue and close >= issue), aLdh=close >= ldh, baseLow=low_since, volTrend=vtr)
```


## SatMaps/web/tools/build_ep.py

[Source](../../SatMaps/web/tools/build_ep.py)

### constructive — lines 30–43

```python
   30  def constructive(o, h, l, c, v):
   31      """Constructive (+1) / non-constructive (-1) / neutral (0) price action per day (Sattam's rule, 2026-10-11).
   32      Up day = close above the prior close. Top/bottom half = close location in the day's range. Average volume = prior 50-day average.
   33      +1: up day closing in the top 50% (any volume), or down day on below-average volume.
   34      -1: up day closing under 50% on average/above-average volume, or down day closing under 50% on above-average volume."""
   35      out = [0] * len(c)
   36      for i in range(1, len(c)):
   37          va = v[max(0, i - 50):i]; avg = sum(va) / len(va) if va else None
   38          rg = h[i] - l[i]; loc = (c[i] - l[i]) / rg if rg > 0 else 0.5
   39          up, dn = c[i] > c[i - 1], c[i] < c[i - 1]
   40          if avg is None: continue
   41          if (up and loc >= 0.5) or (dn and v[i] < avg): out[i] = 1
   42          elif (up and loc < 0.5 and v[i] >= avg) or (dn and loc < 0.5 and v[i] > avg): out[i] = -1
   43      return out
```

### main — lines 82–213

```python
   82  def main():
   83      D = load(); N = news_days(); ind_of, LEAD, D10 = phase_table(D)
   84      dates = sorted(D.date.unique()); session = dates[-1]; study_from = dates[-R["studySessions"]]; list_from = dates[-R["listSessions"]]
   85      didx = {d: i for i, d in enumerate(dates)}
   86      edge = json.load(open(os.path.join(OUT, "edge.json"), encoding="utf-8")); PH = (edge.get("phase") or {}).get("industries", {})
   87      nInd = len(PH)
   88      sl = {r["s"]: r for r in json.load(open(os.path.join(OUT, "today_slice.json"), encoding="utf-8"))["rows"]}
   89      events, series = [], {}
   90      for sym, g in D.groupby("symbol", sort=False):
   91          if len(g) < 70: continue
   92          o, h, l, c, pc, v = (g[k].to_numpy(float) for k in ("open", "high", "low", "close", "prev_close", "volume"))
   93          t = (g.turnover_lacs.to_numpy(float) / 100); d = g.date.to_numpy()
   94          n = len(c); rngp = (h - l) / np.where(l > 0, l, np.nan) * 100
   95          adr = pd.Series(rngp).rolling(20).mean().shift(1).to_numpy()
   96          vavg = pd.Series(v).rolling(50, min_periods=20).mean().shift(1).to_numpy()
   97          rvol = v / np.where(vavg > 0, vavg, np.nan)
   98          gap = (o / pc - 1) * 100; move = (c / pc - 1) * 100
   99          rg = h - l; cl = np.where(rg > 0, (c - l) / np.where(rg > 0, rg, 1), 0.5)
  100          hh15 = pd.Series(h).rolling(15).max().shift(1).to_numpy(); ll15 = pd.Series(l).rolling(15).min().shift(1).to_numpy()
  101          ctxr = (hh15 / ll15 - 1) * 100
  102          avgrg10 = pd.Series(rg).rolling(10).mean().shift(1).to_numpy()
  103          turn20 = pd.Series(t).rolling(20, min_periods=10).median().shift(1).to_numpy()
  104          sma20 = pd.Series(c).rolling(20).mean().to_numpy()
  105          circuit = (rg / c * 100 <= 0.8) & (cl >= 0.85) & np.any([np.abs(np.abs(move) - x) <= 0.4 for x in (2, 5, 10, 20)], axis=0)
  106          A = np.nan_to_num(adr, nan=99)
  107          base = (rvol >= R["rvol"]) & (c > o) & ~circuit & (turn20 >= R["minCr"])
  108          ctx = (ctxr <= R["ctxRange"]) | (ctxr <= R["ctxMult"] * move) | (rvol >= R["rvolCtx"])
  109          gapsig = base & (gap >= np.maximum(R["gapMin"], R["gapAdr"] * A)) & (move >= np.maximum(R["moveMin"], R["moveAdr"] * A)) & (cl >= R["closeLoc"]) & ctx
  110          hh5 = pd.Series(h).rolling(5).max().shift(1).to_numpy(); ll5 = pd.Series(l).rolling(5).min().shift(1).to_numpy()
  111          tight5 = (hh5 / ll5 - 1) * 100 <= R["tight5Adr"] * A
  112          burst = base & (move >= np.maximum(R["burstMin"], R["burstAdr"] * A)) & (cl >= R["burstLoc"]) & (rg > R["burstRng"] * avgrg10) & tight5 & ~gapsig
  113          sig = np.where(gapsig | burst)[0]; last = -99; keep = []
  114          for k in sig:
  115              if k - last >= R["gapSessions"] and d[k] >= study_from: keep.append(k); last = k
  116              elif k - last >= R["gapSessions"]: last = k
  117          if not keep: continue
  118          for k in keep:
  119              ev_d = str(d[k])[:10]; prev_d = str(d[k - 1])[:10] if k else None
  120              nd = N.get(sym, {}); tag = None
  121              if ev_d in nd: tag = nd[ev_d]
  122              elif prev_d and prev_d in nd and (nd[prev_d][2] in (None, "After") or str(nd[prev_d][2] or "") >= "15:30"): tag = nd[prev_d]
  123              covered = ev_d >= R["newsFrom"]
  124              typ = "EP" if tag else ("Thrust" if covered else "Unknown")
  125              lo, hi = l[k], h[k]; hold = lo + R["hold"] * (hi - lo)
  126              def state_at(j):
  127                  if j >= n: return None
  128                  if np.min(c[k + 1: j + 1], initial=np.inf) < lo: return "Broken"
  129                  if j == k: return "Holding"
  130                  return "Holding" if (c[j] >= hold and c[j] >= sma20[j]) else "Pulled back"
  131              fwd = {f: (round((c[k + f] / c[k] - 1) * 100, 2) if k + f < n else None) for f in FWD}
  132              fwd2 = {f: (round((c[k + 1 + f] / c[k + 1] - 1) * 100, 2) if k + 1 + f < n else None) for f in FWD}  # from the second day's close
  133              brk = {f: (state_at(k + f) == "Broken" if k + f < n else None) for f in FWD}
  134              j = n - 1; age = j - k; st = state_at(j)
  135              ft = None
  136              if k + 1 < n: ft = bool(c[k + 1] > c[k] and v[k + 1] > v[k] * 0.5 and (h[k + 1] - l[k + 1] <= 0 or (c[k + 1] - l[k + 1]) / (h[k + 1] - l[k + 1]) >= 0.5))
  137              ftHi = bool(k + 1 < n and c[k + 1] > h[k])
  138              indn = ind_of.get(sym); lead = d10 = None
  139              if indn is not None and indn in LEAD.columns and d[k] in LEAD.index:
  140                  lead = LEAD.at[d[k], indn]; d10 = D10.at[d[k], indn]
  141              e = dict(s=sym, d=ev_d, k=int(didx[d[k]]), type=typ, shape="Gap" if gapsig[k] else "Burst", tag=tag[0] if tag else None, q=tag[1] if tag else None,
  142                       gap=round(float(gap[k]), 1), move=round(float(move[k]), 1), rvol=round(float(rvol[k]), 1), cl=round(float(cl[k]), 2),
  143                       adr=round(float(adr[k]), 2) if adr[k] == adr[k] else None, o=o[k], h=hi, l=lo, c=c[k], hold=round(hold, 2), turn=round(float(turn20[k]), 2),
  144                       ph0=phase_of(lead, d10), fwd=fwd, brk=brk, ft=ft, ftHi=ftHi, fwd2=fwd2)
  145              if d[k] >= list_from:
  146                  cur = c[j]; e.update(age=int(age), state=st, close=cur, sma20=round(float(sma20[j]), 2) if sma20[j] == sma20[j] else None,
  147                      drift=round((cur / c[k] - 1) * 100, 2), adrNow=round(float(np.nanmean(rngp[-20:])), 2),
  148                      risk=round((cur - lo) / cur * 100, 2))
  149                  e["riskAdr"] = round(e["risk"] / e["adrNow"], 2) if e["adrNow"] else None
  150                  e["entryAdr"] = round(((cur / c[k] - 1) * 100) / e["adrNow"], 2) if e["adrNow"] else None
  151                  e["delayed"] = bool(R["dEpMin"] <= age <= R["dEpMax"] and st == "Holding" and e["drift"] <= R["dEpDrift"])
  152                  e["actionable"] = bool(st != "Broken" and ((e["entryAdr"] is not None and abs(e["entryAdr"]) <= 1) or e["delayed"]))
  153                  r = sl.get(sym) or {}; e["ind"], e["sub"], e["sector"] = r.get("ind"), r.get("sub"), r.get("sector")
  154                  p = PH.get(r.get("ind") or "") or {}; e["ph"], e["rk"], e["rk20"] = p.get("ph"), p.get("rk"), p.get("rk20")
  155                  e["rs"] = r.get("rs63Pctile")
  156                  cpa = constructive(o.tolist(), h.tolist(), l.tolist(), c.tolist(), v.tolist())
  157                  after = cpa[k + 1:]; e["cpUp"], e["cpDn"], e["cpN"] = after.count(1), after.count(-1), len(after)
  158                  L10 = cpa[-10:]; L20 = cpa[-20:]; e["cp10"] = round(100 * L10.count(1) / 10); e["cp20"] = round(100 * L20.count(1) / 20)
  159                  s0 = max(0, k - 60); sl_ = slice(s0, n)
  160                  series[sym] = dict(d=[str(x)[:10] for x in d[sl_]], o=o[sl_].tolist(), h=h[sl_].tolist(), l=l[sl_].tolist(), c=c[sl_].tolist(), v=v[sl_].tolist(), cp=cpa[sl_],
  161                                     ma20=[round(x, 2) if x == x else None for x in sma20[sl_]], ma50=[round(x, 2) if x == x else None for x in pd.Series(c).rolling(50).mean().to_numpy()[sl_]])
  162              events.append(e)
  163      # ---- drift study ----
  164      def stats(L, key="fwd"):
  165          o = {"n": len(L)}
  166          for f in FWD:
  167              X = [e[key][f] for e in L if e[key][f] is not None]
  168              B = [e["brk"][f] for e in L if e["brk"][f] is not None]
  169              o[f"n{f}"] = len(X); o[f"med{f}"] = round(float(np.median(X)), 2) if X else None
  170              o[f"avg{f}"] = round(float(np.mean(X)), 2) if X else None; o[f"win{f}"] = round(100 * sum(1 for x in X if x > 0) / len(X)) if X else None
  171              o[f"brk{f}"] = round(100 * sum(B) / len(B)) if B else None
  172          return o
  173      def bucket(name, fn, order):
  174          out = []
  175          for b in order:
  176              L = [e for e in events if fn(e) == b]
  177              if L: out.append(dict(dim=name, b=b, **stats(L)))
  178          return out
  179      gb = lambda e: "6-8%" if e["gap"] < 8 else "8-12%" if e["gap"] < 12 else "12-20%" if e["gap"] < 20 else "20%+"
  180      vb = lambda e: "2.5-4x" if e["rvol"] < 4 else "4-8x" if e["rvol"] < 8 else "8x+"
  181      covered = [e for e in events if e["d"] >= R["newsFrom"]]
  182      study = dict(all=stats(events), rows=bucket("Gap at the open", lambda e: gb(e) if e["shape"] == "Gap" else None, ["6-8%", "8-12%", "12-20%", "20%+"])
  183                   + bucket("Shape", lambda e: e["shape"], ["Gap", "Burst"])
  184                   + bucket("Volume vs normal", vb, ["2.5-4x", "4-8x", "8x+"])
  185                   + [dict(dim="News (since Apr 2026 only)", b=b, **stats([e for e in covered if e["type"] == t])) for b, t in (("With results/news", "EP"), ("No news found", "Thrust"))]
  186                   + bucket("Group phase on the day", lambda e: e["ph0"], ["POWERING UP", "TURNING UP", "COOLING OFF", "FALLING BACK"])
  187                   + [dict(dim="Second day (returns from day-2 close)", b=b, **stats([e for e in events if e["ft"] is t], "fwd2")) for b, t in (("Followed through", True), ("No follow-through", False))],
  188                   sessions=R["studySessions"], from_=str(study_from)[:10], to=str(session)[:10])
  189      recent = [e for e in events if "state" in e]
  190      cnt = lambda key, L: {str(k): sum(1 for x in L if x.get(key) == k) for k in sorted({x.get(key) for x in L}, key=str)}
  191      mature = [e for e in events if e["brk"][20] is not None]
  192      counts = dict(events=len(events), recent=len(recent), recentTypes=cnt("type", recent), recentStates=cnt("state", recent),
  193                    types=cnt("type", events), shapes=cnt("shape", events),
  194                    brokenShare20=round(100 * sum(e["brk"][20] for e in mature) / len(mature), 1) if mature else None, matured20=len(mature),
  195                    brokenShareRecent=round(100 * sum(1 for e in recent if e["state"] == "Broken") / len(recent), 1) if recent else None,
  196                    actionable=sum(1 for e in recent if e["actionable"]), delayed=sum(1 for e in recent if e["delayed"]),
  197                    topGroup=sum(1 for e in recent if e.get("rk") and e["rk"] <= 20 and e["state"] != "Broken"))
  198      for e in events: e.pop("k", None); e.pop("fwd2", None)
  199      os.makedirs(SER, exist_ok=True)
  200      for f in os.listdir(SER): os.remove(os.path.join(SER, f))
  201      for s, S in series.items(): json.dump(S, open(os.path.join(SER, f"{s}.json"), "w", encoding="utf-8"), separators=(",", ":"))
  202      def clean(x):
  203          if isinstance(x, float) and (math.isnan(x) or math.isinf(x)): return None
  204          if isinstance(x, (np.floating,)): return clean(float(x))
  205          if isinstance(x, (np.integer,)): return int(x)
  206          if isinstance(x, (np.bool_,)): return bool(x)
  207          if isinstance(x, dict): return {str(k): clean(v) for k, v in x.items()}
  208          if isinstance(x, list): return [clean(v) for v in x]
  209          return x
  210      out = clean(dict(session=str(session)[:10], rules=R, nInd=nInd, counts=counts, study=study, recent=sorted(recent, key=lambda e: e["d"], reverse=True),
  211                       sources=dict(prices=f"{CF}/data/daily/daily-<YYYY>.parquet", news=[f"{CF}/data/extra-ep/events.json", f"{CF}/data/extra-ep/earnings_pulse_cycle.json"])))
  212      json.dump(out, open(os.path.join(OUT, "ep.json"), "w", encoding="utf-8"), separators=(",", ":"))
  213      print(json.dumps(counts, indent=1)); print(json.dumps(study["all"])); [print(r) for r in study["rows"]]
```


## SatMaps/web/tools/readings.py

[Source](../../SatMaps/web/tools/readings.py)

### hurst — lines 20–22

```python
   20  def hurst(lc, win=120):
   21      M = [np.log((lc - lc.shift(q)).abs().rolling(win, min_periods=win - 20).mean()) for q in LAGS]
   22      mb = sum(M) / len(M); return sum((LQ[i] - XM) * (M[i] - mb) for i in range(len(LAGS))) / DEN
```

### main — lines 40–103

```python
   40  def main():
   41      ap = argparse.ArgumentParser(); ap.add_argument('--upto', default=os.environ.get('SATMAPS_ASOF') or '2099-12-31'); ap.add_argument('--ro', action='store_true'); a = ap.parse_args()
   42      SL = json.load(open(os.path.join(OUT, 'today_slice.json'), encoding='utf-8'))
   43      LD = json.load(open(os.path.join(OUT, 'leaders.json'), encoding='utf-8'))['stocks']
   44      MON = json.load(open(os.path.join(OUT, 'monitor.json'), encoding='utf-8'))['verdict']
   45      weak = MON.get('verdict') in ('DEFENSIVE', 'STAND ASIDE')
   46      wd = load(a.ro, a.upto); O, Hh, L, C, V = (wd[k] for k in ('open', 'high', 'low', 'close', 'volume'))
   47      T = wd['turnover_lacs'] / 100.0; d = C.index[-1]
   48      liq = T.rolling(20, min_periods=10).mean(); U = (liq >= 2.0) & (C >= 20)
   49      W = liq.clip(lower=0.01) ** 0.3; dr = (C / C.shift(1) - 1).clip(-0.2, 0.2)
   50      lc = np.log(C); HU = hurst(lc)
   51      S50, S200 = C.rolling(50).mean(), C.rolling(200).mean(); UP = (C > S50) & (S50 > S200)
   52      adr = ((Hh / L - 1) * 100).rolling(20, min_periods=15).mean()
   53      cs5 = (C.rolling(5).max() / C.rolling(5).min() - 1) * 100 / adr; sw5 = (Hh.rolling(5).max() / L.rolling(5).min() - 1) * 100 / adr
   54      nrm = lambda x: 100 * (x - x.rolling(50).min()) / (x.rolling(50).max() - x.rolling(50).min())
   55      VTS = (nrm(cs5) + nrm(sw5)) / 2
   56      clp = (C - L) / (Hh - L).replace(0, np.nan)
   57      KELL = (V >= 2 * V.rolling(50).mean()) & (clp >= 0.75) & (C > C.shift(1)) & ~UP
   58      groups = {}
   59      for kind, ch, ce in (('theme', CUT['thH'], CUT['thER']), ('industry', CUT['indH'], CUT['indER'])):
   60          out = {}
   61          for g in SL['groups'][kind]:
   62              mem = [s for s in (g.get('members') or []) if s in C.columns]
   63              if not mem: continue
   64              u = U[mem]; w = W[mem].where(u & dr[mem].notna()); w = w.div(w.sum(axis=1), axis=0)
   65              if len(mem) >= 10: w = w.clip(upper=0.10); w = w.div(w.sum(axis=1), axis=0)
   66              n = u.sum(axis=1); r = (dr[mem] * w).sum(axis=1).where(n >= min(3, len(mem)))
   67              idx = (1 + r.fillna(0)).cumprod().where(r.notna().cumsum() > 0)
   68              if idx.notna().sum() < 200: out[g['name']] = dict(n=int(n.iloc[-1]), seg=None, why='too few liquid members for a reading'); continue
   69              gh = hurst(np.log(idx)); er = (idx - idx.shift(60)).abs() / idx.diff().abs().rolling(60).sum(); d60 = (idx.iloc[-1] / idx.iloc[-61] - 1) * 100
   70              h_, e_ = float(gh.iloc[-1]), float(er.iloc[-1])
   71              if not np.isfinite(d60) or d60 <= 0: seg, why = 0, f'falling or flat over 60 sessions ({d60:+.1f}%) - no tailwind'
   72              else:
   73                  seg = min(5, 1 + sum(h_ >= c for c in ch) + sum(e_ >= c for c in ce)); why = f'up {d60:.1f}% in 60 sessions; trend keeps its direction {"strongly" if h_ >= ch[1] else "somewhat" if h_ >= ch[0] else "weakly"}, path {"straight" if e_ >= ce[1] else "fairly straight" if e_ >= ce[0] else "choppy"}'
   74                  if weak and seg > 2: seg, why = 2, why + f'; capped at 2 while the market is {MON.get("verdict").lower()}'
   75              out[g['name']] = dict(n=int(n.iloc[-1]), seg=seg, persist=r3(h_), straight=r3(e_), dir60=r3(d60), band=band(gh), why=why)
   76          groups[kind] = out
   77      th_of = {s: g['name'] for g in SL['groups']['theme'] for s in (g.get('members') or [])}
   78      in_of = {s: g['name'] for g in SL['groups']['industry'] for s in (g.get('members') or [])}
   79      stocks = {}
   80      for s in C.columns:
   81          if s not in LD or not np.isfinite(C[s].iloc[-1]) or C[s].index[C[s].notna()][-1] != d: continue
   82          hv = float(HU[s].iloc[-1]); tq = seg_cuts(hv, CUT['tq'])
   83          vc = LD[s].get('vcp') or {}; vts = r3(VTS[s].iloc[-1])
   84          coil = 0
   85          if vc.get('ready'): coil += 2
   86          elif vc.get('contracting'): coil += 1
   87          if vc.get('tight'): coil += 1
   88          if (vc.get('tightN') or 0) >= 4: coil += 1
   89          if vts is not None and vts <= 15: coil += 1
   90          coil = min(5, coil)
   91          coilWhy = ', '.join(x for x in (('VCP ready' if vc.get('ready') else 'contracting base' if vc.get('contracting') else 'no contracting base'),
   92                                         (f"{vc.get('tightN') or 0} tight closes"), (f'tightness score {vts:.0f}/100' if vts is not None else None)) if x)
   93          th = th_of.get(s); ind = in_of.get(s); tw = (groups['theme'].get(th) or {}) if th else {}
   94          k = bool(KELL[s].iloc[-1])
   95          stocks[s] = dict(theme=th, industry=ind,
   96                           tailwind=dict(seg=tw.get('seg'), src='theme', why=tw.get('why')),
   97                           tq=dict(seg=tq, persist=r3(hv), band=band(HU[s]), why=('holds its trend direction' if (tq or 0) >= 4 else 'trend direction is average' if (tq or 0) >= 3 else 'moves wander - trends do not persist') if tq else None),
   98                           coil=dict(seg=coil, vts=vts, vtsBand=band(VTS[s]), ready=bool(vc.get('ready')), tightN=vc.get('tightN'), why=coilWhy),
   99                           kell=dict(on=k, why=('heavy-volume up close while below trend - often sellers using the rally' if k else None)))
  100      res = dict(session=str(d), verdict=MON.get('verdict'), cuts=CUT, groups=groups, stocks=stocks,
  101                 confidence=dict(rule='score += 2 x (tailwind seg - 2.5) + 2 x (trend quality seg - 2.5); light unchanged', maxShift=10))
  102      json.dump(res, open(os.path.join(OUT, 'readings.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
  103      print('readings', res['session'], len(stocks), 'stocks', {k: len(v) for k, v in groups.items()}, 'kell today', sum(x['kell']['on'] for x in stocks.values()))
```


## SatMaps/web/tools/tf_read.py

[Source](../../SatMaps/web/tools/tf_read.py)

### structure — lines 37–44

```python
   37  def structure(h, l):
   38      hi, lo = swings(h, l)
   39      if len(hi) < 2 or len(lo) < 2: return 'not enough swings', None, None
   40      hh = h[hi[-1]] > h[hi[-2]]; hl = l[lo[-1]] > l[lo[-2]]
   41      if hh and hl: word = 'higher highs and higher lows'
   42      elif (not hh) and (not hl): word = 'lower highs and lower lows'
   43      else: word = 'mixed swings, not a clean trend'
   44      return word, float(h[hi[-1]]), float(l[lo[-1]])
```

### read_one — lines 60–96

```python
   60  def read_one(s, b, card):
   61      d_word, swing_hi, swing_lo = structure(b['h'], b['l'])
   62      w = weekly(b)
   63      w_word, _, _ = structure(w['h'], w['l']) if len(w['h']) >= 12 else ('not enough weekly bars', None, None)
   64      px = float(b['c'][-1])
   65      loc = None
   66      if swing_hi and swing_lo and swing_hi > swing_lo:
   67          loc = (px - swing_lo) / (swing_hi - swing_lo)
   68      bos = 'not confirmed'
   69      if swing_hi and px > swing_hi and b['c'][-1] > b['o'][-1]: bos = 'daily body closed above the last swing high'
   70      elif swing_hi and b['h'][-1] > swing_hi and px <= swing_hi: bos = 'a wick went above the last swing high, but the body did not close through it'
   71      prem = 'not measured'
   72      if loc is not None:
   73          prem = 'in the upper half of the last swing, so a fresh long is less attractive' if loc > 0.5 else 'in the lower half of the last swing'
   74      light = (card or {}).get('light'); note = ((card or {}).get('note') or '')
   75      wide = (card or {}).get('stop', {}).get('cap15') is False
   76      if not card: verdict, why = 'INSUFFICIENT CHART DATA', 'No plan card for this name.'
   77      elif 'sitting on stop' in note.lower() or wide: verdict, why = 'NO TRADE', 'The stop is already in the way, or it is wider than 1.5 normal days.'
   78      elif light != 'READY': verdict, why = 'WAIT', f"The plan is {(card or {}).get('status')}. The sequence is not at the trigger."
   79      elif 'lower highs' in w_word: verdict, why = 'NO TRADE', 'The weekly swings are down. The daily chart cannot override that.'
   80      elif 'higher highs' not in d_word: verdict, why = 'WAIT', 'The daily swings are not a clean higher-high sequence.'
   81      elif loc is not None and loc > 0.62: verdict, why = 'WAIT', 'Price is in the upper part of the last swing. Do not chase.'
   82      else: verdict, why = 'CONDITIONAL LONG', 'Daily structure is up and weekly structure is not down. A lower timeframe was not supplied, so this is not a strong long.'
   83      L = json.load(open(os.path.join(DATA, 'leaders.json'), encoding='utf-8'))['stocks'].get(s, {})
   84      v = L.get('vcp') or {}
   85      dry = v.get('dry') is not None and v['dry'] <= 0.85
   86      if verdict == 'CONDITIONAL LONG' and not (dry or v.get('tight')):
   87          verdict, why = 'WAIT', 'Daily structure can be up, but volume has not dried up and closes are not tight. The sequence is incomplete. Do not chase.'
   88      return dict(
   89          verdict=verdict, why=why,
   90          tf={'1W': w_word, '1D': d_word, '4H': 'NOT VISIBLE', '1H': 'NOT VISIBLE', '15m': 'NOT VISIBLE'},
   91          structure=f"Daily: {d_word}. Weekly: {w_word}. Body break of the last swing high: {bos}.",
   92          liquidity=(f"Last swing high {swing_hi:.2f}. Last swing low {swing_lo:.2f}. These are swing references, not a confirmed liquidity sweep." if swing_hi else 'Not enough swings to name liquidity.'),
   93          poi='Supply, demand, order block, breaker, and fair-value gap are not measured. They are not confirmed.',
   94          premium=prem,
   95          next=['Do not chase a rebound.', '4H, 1H and 15m were not supplied, so no lower-timeframe shift is confirmed.', 'A strong long needs those frames to agree. Until then the default is no trade.']
   96      )
```


## SatMaps/web/tools/barfi_15m.py

[Source](../../SatMaps/web/tools/barfi_15m.py)

### load_bars — lines 28–38

```python
   28  def load_bars(symbol):
   29      pair = D.creds()
   30      if not pair: raise RuntimeError('Dhan is not configured')
   31      sid = D.security_id(symbol)
   32      if not sid: raise RuntimeError('no security id')
   33      end = datetime.now(IST).date()
   34      start = end - timedelta(days=25)
   35      data = D.one_chunk(pair[0], pair[1], sid, '15m', start.isoformat(), end.isoformat())
   36      ts = data.get('timestamp') or []
   37      if len(ts) < 40: raise RuntimeError('not enough 15-minute bars')
   38      return dict(t=ts, o=data['open'], h=data['high'], l=data['low'], c=data['close'], v=data['volume'])
```

### read — lines 40–93

```python
   40  def read(symbol, b):
   41      c, h, l, v, t = b['c'], b['h'], b['l'], b['v'], b['t']
   42      n = len(c); last = n - 1
   43      e10, e20, e50 = ema(c, 10)[last], ema(c, 20)[last], ema(c, 50)[last]
   44      px = c[last]
   45      hi, lo = swings(h, l)
   46      swing_hi = h[hi[-1]] if hi else None
   47      swing_lo = l[lo[-1]] if lo else None
   48      prior_hi = h[hi[-2]] if len(hi) > 1 else None
   49      depths = []
   50      for i in hi[-4:]:
   51          later = [j for j in lo if j > i]
   52          if later: depths.append(round((h[i] - l[later[0]]) / h[i] * 100, 2))
   53      contracting = len(depths) >= 2 and all(b_ < a for a, b_ in zip(depths, depths[1:]))
   54      vol_ratio = (sum(v[-10:]) / 10) / (sum(v[-30:-10]) / 20) if sum(v[-30:-10]) else None
   55      tight = (max(c[-8:]) - min(c[-8:])) / px * 100 < 0.6
   56      stacked = e10 and e20 and e50 and e10 > e20 > e50 and px > e50
   57      bos = 'confirmed' if swing_hi and px > swing_hi else 'not confirmed'
   58      wick_sweep = bool(swing_lo and l[last] < swing_lo and px > swing_lo)
   59      loc = (px - swing_lo) / (swing_hi - swing_lo) if swing_hi and swing_lo and swing_hi > swing_lo else None
   60      vcp_like = contracting and tight and (vol_ratio or 9) <= 0.85
   61      if vcp_like and not stacked and bos != 'confirmed':
   62          verdict, why = 'WAIT', 'Compression against the averages is visible. A bullish break is not confirmed. Do not enter on the look alone.'
   63      elif bos == 'confirmed' and stacked:
   64          verdict, why = 'CONDITIONAL LONG', 'Price closed above the last swing high and the averages are stacked. A lower timeframe retest is not visible, so this is not a strong long.'
   65      else:
   66          verdict, why = 'WAIT', 'The 15-minute sequence is incomplete. Compression is not a trade.'
   67      when = datetime.fromtimestamp(t[last], IST).strftime('%d %b %H:%M')
   68      hours = {}
   69      for i, ts in enumerate(t):
   70          key = datetime.fromtimestamp(ts, IST).strftime('%Y-%m-%d %H')
   71          hours.setdefault(key, []).append(i)
   72      hh, ll = [], []
   73      for key in sorted(hours):
   74          ix = hours[key]
   75          hh.append(max(h[j] for j in ix)); ll.append(min(l[j] for j in ix))
   76      h_hi, h_lo = swings(hh, ll) if len(hh) > 8 else ([], [])
   77      if len(h_hi) >= 2 and len(h_lo) >= 2:
   78          hour = 'higher highs and higher lows' if hh[h_hi[-1]] > hh[h_hi[-2]] and ll[h_lo[-1]] > ll[h_lo[-2]] else 'mixed after the last push' if hh[h_hi[-1]] < hh[h_hi[-2]] else 'not a clean trend'
   79          hour_hi, hour_lo = round(hh[h_hi[-1]], 2), round(ll[h_lo[-1]], 2)
   80      else:
   81          hour, hour_hi, hour_lo = 'not enough hourly swings', None, None
   82      return dict(
   83          hour=hour, hourHigh=hour_hi, hourLow=hour_lo,
   84          verdict=verdict, why=why, asof=when, close=round(px, 2),
   85          input=f"15-minute bars from Dhan. Last close {px:.2f} at {when}. Weekly and lower-than-15-minute frames are not in this read.",
   86          structure=f"10 EMA {e10:.2f}. 20 EMA {e20:.2f}. 50 EMA {e50:.2f}. Price is {'above' if px > e50 else 'under'} the 50 EMA. Averages are {'stacked' if stacked else 'not stacked'}. Bullish break of the last swing high is {bos}. A change of character is not confirmed.",
   87          liquidity=f"Last swing high {swing_hi:.2f}. Last swing low {swing_lo:.2f}. These are swing references, not a confirmed sweep." + (" The last bar wicked under a swing low and closed back above it. A completed sweep is still not confirmed." if wick_sweep else " A sweep is not confirmed."),
   88          poi='An order block, a breaker, and a fair-value gap are not measured. They are not confirmed.',
   89          premium=('Close is in the upper half of the last swing.' if loc and loc > 0.5 else 'Close is in the lower half of the last swing.') if loc is not None else 'Swing range is not measured.',
   90          setup=f"Pullbacks {', '.join(str(x) + '%' for x in depths) or 'not measured'}. {'They shrink.' if contracting else 'They do not shrink.'} Last eight bars are {'tight' if tight else 'not tight'}. Volume is {vol_ratio:.2f} times the prior twenty bars." if vol_ratio else 'Volume is not compared.',
   91          next='A body close above the last swing high, then a hold, would be the next check. A close under the last swing low would weaken the long idea. Do not buy the compression.',
   92          vcpLike=vcp_like, tradeable=verdict == 'CONDITIONAL LONG'
   93      )
```


## SatMaps/web/tools/advisor_analysis.py

[Source](../../SatMaps/web/tools/advisor_analysis.py)

### build_request — lines 89–176

```python
   89  def build_request(sources, charts=()):
   90      """Build deterministic request data; no network/LLM calls occur here."""
   91      S = sources.get("setups") or {}
   92      session = S.get("session")
   93      source_sessions = {name: (doc or {}).get("session") for name, doc in sources.items() if name in {"setups", "readings", "today_slice", "ep", "ipo"}}
   94      mismatches = {k: v for k, v in source_sessions.items() if not v or v != session}
   95      if not session or mismatches:
   96          return {"schemaVersion": "satmaps-advisor-request-1", "status": "stale", "session": session,
   97                  "sourceSessions": source_sessions, "mismatches": mismatches, "inputId": None, "request": None}
   98  
   99      refs = [f"{name}:{source_sessions[name]}" for name in ("setups", "readings", "today_slice", "ep", "ipo")]
  100      chart_map = {}
  101      valid_charts = []
  102      for chart in charts or ():
  103          if not isinstance(chart, dict):
  104              raise ValueError("chart manifest rows must be objects")
  105          sym, tf, cid, path = chart.get("symbol"), chart.get("timeframe"), chart.get("id"), chart.get("path")
  106          if not all(isinstance(v, str) and v.strip() for v in (sym, tf, cid, path)) or tf not in TIMEFRAMES:
  107              raise ValueError("chart manifest needs id, symbol, supported timeframe, and path")
  108          if chart.get("session") != session or not isinstance(chart.get("capturedAt"), str):
  109              raise ValueError(f"chart {cid} must declare the current session and capture timestamp")
  110          try:
  111              captured = datetime.fromisoformat(chart["capturedAt"].replace("Z", "+00:00"))
  112          except ValueError as exc:
  113              raise ValueError(f"chart {cid} has an invalid capturedAt timestamp") from exc
  114          if captured.tzinfo is None:
  115              raise ValueError(f"chart {cid} capturedAt must include a timezone")
  116          image = Path(path).expanduser().resolve()
  117          if not image.is_file():
  118              raise ValueError(f"chart image does not exist: {image}")
  119          digest = hashlib.sha256(image.read_bytes()).hexdigest()
  120          if chart.get("sha256") and chart["sha256"] != digest:
  121              raise ValueError(f"chart {cid} sha256 does not match image bytes")
  122          row = {**chart, "path": str(image), "sha256": digest}
  123          valid_charts.append(row)
  124          chart_map.setdefault(sym, []).append(row)
  125  
  126      all_stocks = S.get("stocks") or {}
  127      included = sorted(sym for sym, row in all_stocks.items() if _stock_eligible(row))
  128      included.extend(sorted((sym for sym in REVIEW_EXAMPLES if sym in all_stocks and sym not in included)))
  129      stock_records = {}
  130      for sym in included:
  131          review_only = not _stock_eligible(all_stocks[sym])
  132          stock_records[sym] = _stock_record(sym, all_stocks[sym], sources["readings"], sources["today_slice"],
  133                                             sources["ep"], sources["ipo"], review_only=review_only,
  134                                             chart_rows=chart_map.get(sym, ()), refs=refs)
  135  
  136      theme_groups = sources["today_slice"].get("groups") or {}
  137      themes = {k: list(v or []) for k, v in theme_groups.items() if k in {"theme", "industry"}}
  138      top_theme_rows = sorted((r for r in themes.get("theme", [])
  139                               if _finite(((r.get("win") or {}).get("1M") or {}).get("median"))),
  140                              key=lambda r: (-float(r["win"]["1M"]["median"]), str(r.get("name", ""))))[:5]
  141      eligible_symbols = {s for s in included if not stock_records[s]["reviewOnly"]}
  142      focus_names = set()
  143      for sym in eligible_symbols | (REVIEW_EXAMPLES & set(included)):
  144          row = all_stocks[sym]
  145          focus_names.update(x for x in (row.get("th"), row.get("ind")) if isinstance(x, str) and x)
  146      review_names = {x for sym in (REVIEW_EXAMPLES & set(included)) for x in (all_stocks[sym].get("th"), all_stocks[sym].get("ind")) if isinstance(x, str) and x}
  147      requested_groups = {}
  148      for r in top_theme_rows:
  149          requested_groups["theme:" + r["name"]] = _theme_record("theme", r, "top 5 by available 1M member-return median; weighted ranking unavailable", refs)
  150      for kind, rows in themes.items():
  151          for r in rows:
  152              name = r.get("name")
  153              owner_example = name in {"Industrial Products", "LPG/CNG/PNG/LNG Supplier"}
  154              if name in focus_names or owner_example:
  155                  basis = "eligible focus member" if name in focus_names and name not in review_names else "owner-requested review example" if name in review_names else "owner-requested context example"
  156                  requested_groups[f"{kind}:{name}"] = _theme_record(kind, r, basis, refs)
  157  
  158      source_meta = {"sessions": source_sessions, "refs": refs, "chartCount": len(valid_charts),
  159                     "missingWeightedThemeInputs": True}
  160      request_body = {"session": session, "sourceMeta": source_meta, "stocks": stock_records,
  161                      "themes": {"topByOneMonthMedian": {"basis": "available 1M median; not weighted ranking",
  162                                                         "groups": [r["name"] for r in top_theme_rows]},
  163                                 "selected": requested_groups},
  164                      "charts": valid_charts,
  165                      "instructions": [
  166                          "Use only supplied metrics and attached chart images; cite evidenceRefs.",
  167                          "Do not claim visual review for metric-only entities or unseen timeframes.",
  168                          "Keep specialist and shared selection states separate. Never promote a non-READY shared decision or issue an order.",
  169                          "State conflicts, missing confirmations, and next checks. No win probabilities or invented price levels.",
  170                          "For themes, disclose missing weighted 1D/1M inputs and the actual ranking basis."
  171                      ]}
  172      canonical = json.dumps(request_body, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
  173      input_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]
  174      request_body["inputId"] = input_id
  175      return {"schemaVersion": "satmaps-advisor-request-1", "status": "ready", "session": session,
  176              "sourceSessions": source_sessions, "mismatches": {}, "inputId": input_id, "request": request_body}
```

### validate_response — lines 179–227

```python
  179  def validate_response(response, request):
  180      if not isinstance(response, dict) or response.get("inputId") != request.get("inputId"):
  181          raise ValueError("response inputId does not match current request")
  182      requested_stocks = request.get("stocks", {})
  183      requested_themes = request.get("themes", {}).get("selected", {})
  184      allowed = {"stocks": requested_stocks, "themes": requested_themes}
  185      out = {"stocks": {}, "themes": {}}
  186      for section, candidates in allowed.items():
  187          received = response.get(section, {})
  188          if not isinstance(received, dict) or set(received) - set(candidates):
  189              raise ValueError(f"response contains invalid {section} keys")
  190          for key, rec in received.items():
  191              if not isinstance(rec, dict):
  192                  raise ValueError(f"{section}.{key} must be an object")
  193              for field in ("summary", "thesis"):
  194                  if not isinstance(rec.get(field), str) or not rec[field].strip():
  195                      raise ValueError(f"{section}.{key}.{field} is required")
  196              for field in ("supportingEvidence", "conflicts", "missingConfirmations", "nextChecks"):
  197                  vals = rec.get(field)
  198                  if not isinstance(vals, list) or any(not isinstance(x, str) for x in vals):
  199                      raise ValueError(f"{section}.{key}.{field} must be a string list")
  200              refs = rec.get("evidenceRefs")
  201              entity_refs = set(candidates[key].get("evidenceRefs", []))
  202              if not isinstance(refs, list) or not refs or any(x not in entity_refs for x in refs):
  203                  raise ValueError(f"{section}.{key} has unknown evidence references")
  204              times = rec.get("timeframes")
  205              if not isinstance(times, dict) or set(times) - set(candidates[key].get("chartTimeframes", [])) or any(not isinstance(v, str) for v in times.values()):
  206                  raise ValueError(f"{section}.{key} claims a timeframe without an attached chart")
  207              chart_ids = {x["timeframe"]: x["id"] for x in candidates[key].get("chartEvidence", [])}
  208              if any(chart_ids.get(tf) not in refs for tf in times):
  209                  raise ValueError(f"{section}.{key} timeframe analysis must cite its chart evidence")
  210              if any(ref in {x["id"] for x in candidates[key].get("chartEvidence", [])} and ref not in {chart_ids[tf] for tf in times}
  211                     for ref in refs):
  212                  raise ValueError(f"{section}.{key} cites a chart without a matching timeframe observation")
  213              limits = {"summary": 360, "thesis": 700, "supportingEvidence": 8, "conflicts": 8,
  214                        "missingConfirmations": 8, "nextChecks": 8}
  215              for field, limit in limits.items():
  216                  value = rec[field]
  217                  items = value if isinstance(value, list) else [value]
  218                  if len(items) > limit if isinstance(value, list) else len(value) > limit:
  219                      raise ValueError(f"{section}.{key}.{field} exceeds its length limit")
  220              if any(len(text) > 360 for field in ("supportingEvidence", "conflicts", "missingConfirmations", "nextChecks") for text in rec[field]):
  221                  raise ValueError(f"{section}.{key} detail text exceeds its length limit")
  222              if any(len(value) > 360 for value in times.values()):
  223                  raise ValueError(f"{section}.{key} timeframe text exceeds its length limit")
  224              out[section][key] = _safe({k: rec.get(k) for k in ("summary", "thesis", "supportingEvidence", "conflicts", "missingConfirmations", "nextChecks", "timeframes", "evidenceRefs")})
  225          if set(received) != set(candidates):
  226              raise ValueError(f"response is missing requested {section} analyses")
  227      return out
```

### revalidate_request — lines 251–259

```python
  251  def revalidate_request(stored, sources):
  252      charts = (stored.get("request") or {}).get("charts") or []
  253      try:
  254          current = build_request(sources, charts=charts)
  255      except ValueError as exc:
  256          raise ValueError("prepared request is stale; run --prepare again before run/import") from exc
  257      if current.get("status") != "ready" or current.get("inputId") != stored.get("inputId"):
  258          raise ValueError("prepared request is stale; run --prepare again before run/import")
  259      return current
```


## SatMaps/build_theme_matrix.py

[Source](../../SatMaps/build_theme_matrix.py)

### xp_replay — lines 3911–3970

```python
 3911  def xp_replay(xp_inputs: dict, n_days: int, seed_xp: float = 15.0, seed_z: float = 20.0) -> tuple[list, dict]:
 3912      """Run manas_os's XP recursion over the constituent inputs (P0 XP FIX).
 3913  
 3914      The recursion is IMPORTED, never re-implemented (xp.py is formula-frozen).
 3915      Seeds are the manas defaults (15.0 / 20.0). Returns (series_xp, info).
 3916  
 3917      ``info['suspect']`` follows the uplift B0 rule, over the whole series: True
 3918      when any session equals xp.py's ``_XP_CAP``, or XP stays at or above 100 for
 3919      more than 20 consecutive sessions. A single reading above 60 is not enough.
 3920      The value is NOT clamped or rewritten here. ``suspect_reason`` quotes which
 3921      clause fired (or None). ``sessions_at_cap`` counts values that reached the cap.
 3922      """
 3923      from manas_os.regime.xp import compute_xp
 3924      from manas_os.regime.snapshot import xp_band
 3925  
 3926      series_xp: list = [None] * n_days
 3927      xp_prev: float = float(seed_xp)
 3928      z_prev: float = float(seed_z)
 3929      for _i in range(n_days):
 3930          rec = xp_inputs["per_session"][_i]
 3931          if rec is None:
 3932              continue  # warm-up gap: hold state, emit no value
 3933          _u45, _d45, _p10, _p20 = rec["up45"], rec["down45"], rec["p10"], rec["p20"]
 3934          if _u45 is None or _d45 is None or _p10 is None or _p20 is None:
 3935              continue
 3936          xp_prev, z_prev = compute_xp(float(_u45), float(_d45), float(_p10), float(_p20), xp_prev, z_prev)
 3937          series_xp[_i] = round(float(xp_prev), 2)
 3938  
 3939      known = [v for v in series_xp if v is not None]
 3940      delta20 = None
 3941      for _j in range(len(series_xp) - 21, -1, -1):
 3942          if series_xp[_j] is not None:
 3943              delta20 = round(float(xp_prev) - float(series_xp[_j]), 1)
 3944              break
 3945      suspect, suspect_reason = xp_is_suspect(series_xp)
 3946      at_cap = sum(1 for v in known if v >= XP_CAP_DISPLAY)
 3947      over = [v for v in known if v > XP_SUSPECT_ABOVE]
 3948      info: dict = {
 3949          "latest": round(float(xp_prev), 2) if known else None,
 3950          "band": xp_band(float(xp_prev)) if known else None,
 3951          "bands": xp_band_edges(),  # B1 (P3-30): arcs read from the payload, never hard-coded in JS
 3952          "delta20": delta20,
 3953          "z": round(float(z_prev), 2) if known else None,
 3954          "seeded": True,
 3955          "universe": "NIFTYMIDSML400",
 3956          "threshold_pct": XP_UP_THRESHOLD,
 3957          "suspect": suspect,
 3958          "suspect_reason": suspect_reason,
 3959          "sessions": len(known),
 3960          "sessions_over_60": len(over),
 3961          "sessions_at_cap": at_cap,
 3962          "xp_min": round(min(known), 2) if known else None,
 3963          "xp_max": round(max(known), 2) if known else None,
 3964      }
 3965      if suspect:
 3966          print(f"[warn] XP SUSPECT: {suspect_reason} "
 3967                f"(max {max(known):.2f}, latest {info['latest']}, at_cap {at_cap}) — "
 3968                f"value kept as xp.py returned it, never silently pinned",
 3969                file=sys.stderr)
 3970      return series_xp, info
```

### compute_breadth_and_regime — lines 4048–4304

```python
 4048  def compute_breadth_and_regime(dates: list[dt.date], data_by_sym: dict[str, dict],
 4049                                 sector_of: dict[str, str] | None = None) -> tuple[dict, dict]:
 4050      """Calculate breadth metrics and institutional regime_v2 state.
 4051  
 4052      `sector_of` (optional) is the CURRENT session's symbol→sector mapping — the
 4053      same resolver that writes each map row's `sector` field. It only feeds the
 4054      B4 `sectorAbove50` addition; callers that pass no mapping (tests, replays)
 4055      get `sectorAbove50 = null`.
 4056      """
 4057      n_days = len(dates)
 4058      if n_days == 0:
 4059          return {}, {}
 4060  
 4061      # Build matrix of daily changes and closes aligned by session date
 4062      syms = sorted(data_by_sym.keys())
 4063      chg_matrix = []
 4064      close_matrix = []
 4065  
 4066      for sym in syms:
 4067          s = data_by_sym[sym]
 4068          date_to_idx = {d: i for i, d in enumerate(s["dates"])}
 4069          c_row = [s["closes"][date_to_idx[d]] if d in date_to_idx else np.nan for d in dates]
 4070          chg_row = [s["changes"][date_to_idx[d]] if d in date_to_idx else np.nan for d in dates]
 4071          close_matrix.append(c_row)
 4072          chg_matrix.append(chg_row)
 4073  
 4074      chg_df = pd.DataFrame(chg_matrix, index=syms, columns=dates).T
 4075      close_df = pd.DataFrame(close_matrix, index=syms, columns=dates).T
 4076  
 4077      live = close_df.notna()
 4078      # A day with NO live symbols must read as unavailable, never as a division by
 4079      # zero and never as a fabricated 0. `replace(0, pd.NA)` did express that, but
 4080      # it promoted this int column to pandas' nullable dtype, so the division below
 4081      # produced `NAType` and `nums()`'s `.astype("float64")` raised
 4082      # "float() argument must be ... not 'NAType'" - a crash on the current session
 4083      # (2026-10-06) that killed the whole build. Mask the zero rows to NaN instead:
 4084      # float dtype, genuine NaN, and `nums()` already maps NaN to None.
 4085      universe = live.sum(axis=1).replace(0, np.nan)
 4086  
 4087      def nums(series_vals) -> list:
 4088          return [None if pd.isna(v) else round(float(v), 2) for v in pd.Series(series_vals).astype("float64")]
 4089  
 4090      def ints(series_vals) -> list:
 4091          return [None if pd.isna(v) else int(v) for v in pd.Series(series_vals)]
 4092  
 4093      adv = chg_df.gt(0).sum(axis=1)
 4094      dec = chg_df.lt(0).sum(axis=1)
 4095      up4 = chg_df.ge(4).sum(axis=1)
 4096      down4 = chg_df.le(-4).sum(axis=1)
 4097  
 4098      series: dict[str, list] = {
 4099          "advances": ints(adv),
 4100          "declines": ints(dec),
 4101          "up4": ints(up4),
 4102          "down4": ints(down4),
 4103          "netBreadth": nums(100 * (adv - dec) / universe),
 4104          "ratio5": nums(up4.rolling(5).sum() / down4.rolling(5).sum().replace(0, np.nan)),
 4105          "ratio10": nums(up4.rolling(10).sum() / down4.rolling(10).sum().replace(0, np.nan)),
 4106      }
 4107  
 4108      for window in (10, 20, 50, 200):
 4109          dma = close_df.rolling(window).mean()
 4110          ok = close_df.notna() & dma.notna()
 4111          series[f"above{window}dma"] = nums(100 * (close_df > dma).where(ok).sum(axis=1) / ok.sum(axis=1).replace(0, np.nan))
 4112          if window == 50:
 4113              market50_detail = market50_member_payload(dates, close_df, dma)
 4114  
 4115      hi = close_df.rolling(min(126, n_days), min_periods=min(60, n_days)).max()
 4116      lo = close_df.rolling(min(126, n_days), min_periods=min(60, n_days)).min()
 4117      nh = (close_df >= hi).where(close_df.notna()).sum(axis=1)
 4118      nl = (close_df <= lo).where(close_df.notna()).sum(axis=1)
 4119      series["newHighs"] = ints(nh)
 4120      series["newLows"] = ints(nl)
 4121      nh_pct = 100 * nh / universe
 4122      nl_pct = 100 * nl / universe
 4123      series["netNhNl"] = nums(nh_pct - nl_pct)
 4124      series["hlLogic"] = nums(pd.Series([min(a, b) if pd.notna(a) and pd.notna(b) else np.nan for a, b in zip(nh_pct, nl_pct)]).rolling(10).mean())
 4125      ret_5 = (close_df / close_df.shift(5) - 1.0) * 100.0
 4126      ret_20 = (close_df / close_df.shift(20) - 1.0) * 100.0
 4127      series["up15in5"] = ints(ret_5.ge(15.0).sum(axis=1))
 4128      series["down15in5"] = ints(ret_5.le(-15.0).sum(axis=1))
 4129      series["up25in20"] = ints(ret_20.ge(25.0).sum(axis=1))
 4130      series["down25in20"] = ints(ret_20.le(-25.0).sum(axis=1))
 4131  
 4132      # OWNER-REQUEST 2026-09-19 / P0 XP FIX 2026-09-23: XP dial + MBI ratios from
 4133      # manas_os. The formulas are reference-calibrated and marked never-tweak, so
 4134      # they are IMPORTED, not re-implemented. XP recurses on its OWN prior value,
 4135      # so it must be fed the inputs it was calibrated on: NIFTYMIDSML400
 4136      # constituents and the 4.5% move buckets — never the whole ~2,900-name map at
 4137      # 4% (that inflated the smoothed advancer count ~187 vs ~400-names' worth and,
 4138      # through the 0.592*log(XP_prev) term, compounded until it pinned at xp.py's
 4139      # 250 cap). The whole-map up4/down4/above*dma series above are deliberately
 4140      # UNCHANGED — they feed the ratios/MBI/lamps, which are not XP inputs.
 4141      series["xp"] = [None] * n_days
 4142      series["xp_inputs"] = [None] * n_days
 4143      xp_info: dict = {"latest": None, "band": None, "z": None, "seeded": True,
 4144                       "universe": "NIFTYMIDSML400", "suspect": False,
 4145                       "bands": xp_band_edges()}
 4146      mbi: dict | None = None
 4147      try:
 4148          from manas_os.regime.snapshot import compute_mbi
 4149  
 4150          _const = midsml400_symbols()
 4151          if not _const:
 4152              # No silent whole-map fallback: feeding the wrong universe is the P0 bug.
 4153              print("[warn] XP: NIFTYMIDSML400 constituent list missing — XP left empty "
 4154                    "(no whole-map fallback; that was the P0 bug)", file=sys.stderr)
 4155          else:
 4156              _xp_in = xp_input_series(dates, data_by_sym, _const)
 4157              series["xp_inputs"] = _xp_in["per_session"]
 4158              print(f"breadth XP inputs: {_xp_in['n_matched']}/{_xp_in['n_constituents']} constituents "
 4159                    f"matched, threshold {XP_UP_THRESHOLD}%, universe NIFTYMIDSML400")
 4160              if _xp_in["n_matched"] == 0:
 4161                  print("[warn] XP: no constituent has corpus data — XP left empty", file=sys.stderr)
 4162              else:
 4163                  series["xp"], xp_info = xp_replay(_xp_in, n_days)
 4164                  xp_info["constituents_matched"] = _xp_in["n_matched"]
 4165          mbi = compute_mbi({
 4166              "pct_above_10dma": series["above10dma"][-1],
 4167              "pct_above_20dma": series["above20dma"][-1],
 4168              "pct_above_50dma": series["above50dma"][-1],
 4169              "up_4pct": series["up4"][-1],
 4170              "down_4pct": series["down4"][-1],
 4171          })
 4172      except Exception as _exc:
 4173          print(f"[warn] XP/MBI unavailable: {_exc}", file=sys.stderr)
 4174  
 4175      breadth_out = {
 4176          "dates": [d.isoformat() for d in dates],
 4177          "universe": universe.astype("Int64").tolist(),
 4178          "series": series,
 4179          "market50Detail": market50_detail,
 4180          "xp": xp_info,
 4181          "mbi": mbi,
 4182          "labels": {
 4183              "xp": "XP breadth energy (MidSmallcap 400)",
 4184              "netBreadth": "net breadth: risers minus fallers, per 100",
 4185              "ratio5": "5-day ratio (Stockbee): stocks that rose 4% or more divided by stocks that fell 4% or more",
 4186              "ratio10": "10-day ratio (Stockbee): the same 4% move count over 10 sessions",
 4187              "above10dma": "share of stocks above their 10-day average",
 4188              "above20dma": "share of stocks above their 20-day average",
 4189              "above50dma": "share of stocks above their 50-day average",
 4190              "above200dma": "share of stocks above their 200-day average",
 4191              "netNhNl": "new highs minus new lows, 6-month window",
 4192              "hlLogic": "high-low logic index: 10-session mean of the smaller of the new-high and new-low shares (Fosback)",
 4193              "up15in5": "stocks >=15% up in 5 sessions (compounded)",
 4194              "down15in5": "stocks >=15% down in 5 sessions (compounded)",
 4195              "up25in20": "stocks >=25% up in 20 sessions (compounded)",
 4196              "down25in20": "stocks >=25% down in 20 sessions (compounded)",
 4197          }
 4198      }
 4199  
 4200      # V1 Phase 6 (§6.1): per-session regime history for the Breadth Command
 4201      # screen's heartbeat bands. Isolated on purpose — see the helper's docstring.
 4202      emit_breadth_regime_series(breadth_out)
 4203  
 4204      # B4 (P3-33): per-sector 50DMA participation over the last 60 sessions, joined
 4205      # to THIS session's sector mapping (the same resolver that writes each row's
 4206      # `sector` field). None when the mapping or the panel is unavailable — the
 4207      # client hatches what has no data; nothing here fabricates a value.
 4208      breadth_out["sectorAbove50"] = (
 4209          sector_above50_payload(breadth_out["dates"], sector_of) if sector_of else None)
 4210  
 4211      # B6 (P3-35, optional): index–breadth divergence flag — NOT built. No
 4212      # NIFTYMIDSML400 closes exist for the same 253 sessions anywhere this builder
 4213      # can reach (checked 2026-09-23: SatMaps/history/*.parquet carry no index
 4214      # closes, SatMaps/data/ has none, the breadth series is aggregate-only,
 4215      # koreanguy/data/market/reference/indices.parquet has no MIDSML400, and
 4216      # manas.db sector_index_prices stops at 2026-09-10 and misses 2026-01-01..23
 4217      # — 230/253 sessions). The flag would live HERE, next to this comment, as
 4218      # breadth_out["divergence"] = {"flag": bool, "text": "divergence: index up,
 4219      # fewer stocks joining"}; until an index close series covers the window:
 4220      # skipped: no index closes
 4221  
 4222      # Market Regime v2 Classification
 4223      curr_above50 = series["above50dma"][-1]
 4224      curr_above50_val = curr_above50 / 100.0 if curr_above50 is not None else 0.50
 4225      past_above50 = series["above50dma"][-6] if len(series["above50dma"]) >= 6 else curr_above50
 4226      slope_5d = (curr_above50 - past_above50) / 100.0 if (curr_above50 is not None and past_above50 is not None) else 0.0
 4227  
 4228      curr_nhnl = series["netNhNl"][-1]
 4229      curr_nhnl_ratio = (curr_nhnl / 100.0) if curr_nhnl is not None else 0.0
 4230  
 4231      # Direction & Participation Tape Metrics
 4232      med_ret = round(float(np.nanmedian(chg_df.iloc[-1])), 2)
 4233      adv_count = int(adv.iloc[-1])
 4234      dec_count = int(dec.iloc[-1])
 4235      net_breadth = adv_count - dec_count
 4236      
 4237      slope_pp = round(slope_5d * 100.0, 1)
 4238      slope_word = "narrowing" if slope_pp <= -3.0 else ("broadening" if slope_pp >= 3.0 else "stable")
 4239      
 4240      q75 = float(np.nanpercentile(chg_df.iloc[-1], 75))
 4241      q25 = float(np.nanpercentile(chg_df.iloc[-1], 25))
 4242      dispersion = round(q75 - q25, 2)
 4243  
 4244      # Volume ratio across the last 25 sessions with constant symbol set
 4245      w_vol = min(25, n_days)
 4246      if w_vol > 1:
 4247          const_syms = [s for s in syms if len(data_by_sym[s]["turnovers"]) >= w_vol]
 4248          if const_syms:
 4249              turnovers_daily = [
 4250                  sum(data_by_sym[s]["turnovers"][-w_vol + k] for s in const_syms)
 4251                  for k in range(w_vol)
 4252              ]
 4253              baseline_mean = sum(turnovers_daily[:-1]) / (len(turnovers_daily) - 1)
 4254              vol_ratio = (turnovers_daily[-1] / baseline_mean) if baseline_mean > 0 else 1.0
 4255          else:
 4256              vol_ratio = 1.0
 4257      else:
 4258          vol_ratio = 1.0
 4259  
 4260      top_regime = "BULL" if curr_above50_val >= 0.60 else ("BEAR" if curr_above50_val <= 0.40 else "CHOP")
 4261  
 4262      # Dynamic flip session and sessions since flip derived from breadth series
 4263      a50_series = series["above50dma"]
 4264      regs = [
 4265          "BULL" if (v is not None and v >= 60.0) else ("BEAR" if (v is not None and v <= 40.0) else "CHOP")
 4266          for v in a50_series
 4267      ]
 4268      flip_idx = 0
 4269      for k in range(len(regs) - 2, -1, -1):
 4270          if regs[k] != top_regime:
 4271              flip_idx = k + 1
 4272              break
 4273      flip_session = dates[flip_idx].isoformat()
 4274      sessions_since_flip = len(regs) - 1 - flip_idx
 4275  
 4276      substate = "BALANCED"
 4277      if classify_substate:
 4278          substate, _ = classify_substate(
 4279              regime=top_regime, slope=slope_5d, nhnl=curr_nhnl_ratio,
 4280              volume_ratio=vol_ratio, sessions_since_flip=sessions_since_flip, last_flip_to=top_regime
 4281          )
 4282      else:
 4283          substate = f"{top_regime}_EXPANSION" if top_regime == "BULL" else f"{top_regime}_CONSOLIDATION"
 4284  
 4285      regime_out = {
 4286          "regime": top_regime,
 4287          "substate": substate,
 4288          "slopeWord": slope_word,
 4289          "medianReturn": med_ret,
 4290          "advCount": adv_count,
 4291          "decCount": dec_count,
 4292          "netBreadth": net_breadth,
 4293          "breadthAbove50dma": round(curr_above50_val * 100, 1),
 4294          "breadthAbove20dma": round(float(series["above20dma"][-1]), 1) if series.get("above20dma") and series["above20dma"][-1] is not None else None,
 4295          "breadthAbove200dma": round(float(series["above200dma"][-1]), 1) if series.get("above200dma") and series["above200dma"][-1] is not None else None,
 4296          "breadthSlope5d": slope_pp,
 4297          "netNhnlRatio": round(curr_nhnl_ratio * 100, 1),
 4298          "returnDispersion": dispersion,
 4299          "volumeRatio": round(vol_ratio, 2),
 4300          "flipSession": flip_session,
 4301          "sessionsSinceFlip": sessions_since_flip
 4302      }
 4303  
 4304      return breadth_out, regime_out
```

### compute_rrg — lines 4307–4394

```python
 4307  def compute_rrg(dates: list[dt.date], data_by_sym: dict[str, dict], sector_of: dict[str, str], benchmark_window: int = 14, tails: int = 10) -> dict:
 4308      """Relative Rotation Graph: sector composites vs universe benchmark."""
 4309      if len(dates) < benchmark_window + tails:
 4310          return {"sectors": [], "quadrants": {}}
 4311  
 4312      # Map sector to symbols
 4313      sec_syms: dict[str, list[str]] = {}
 4314      for sym, sec in sector_of.items():
 4315          if sec and not sec.startswith("("):
 4316              sec_syms.setdefault(sec, []).append(sym)
 4317  
 4318      # Compute universe equal-weight composite
 4319      syms = [s for s in data_by_sym if s in sector_of]
 4320      if not syms:
 4321          return {"sectors": [], "quadrants": {}}
 4322  
 4323      # Normalized series per stock
 4324      norm_series: dict[str, list[float]] = {}
 4325      for s in syms:
 4326          closes = data_by_sym[s]["closes"]
 4327          if len(closes) == len(dates) and closes[0] > 0:
 4328              norm_series[s] = [c / closes[0] for c in closes]
 4329  
 4330      if not norm_series:
 4331          return {"sectors": [], "quadrants": {}}
 4332  
 4333      uni_comp = [sum(norm_series[s][i] for s in norm_series) / len(norm_series) for i in range(len(dates))]
 4334  
 4335      out_sectors = []
 4336      for sec, members in sorted(sec_syms.items()):
 4337          valid_m = [m for m in members if m in norm_series]
 4338          if len(valid_m) < 4:
 4339              continue
 4340          sec_comp = [sum(norm_series[m][i] for m in valid_m) / len(valid_m) for i in range(len(dates))]
 4341  
 4342          rs = [s / u if u > 0 else 1.0 for s, u in zip(sec_comp, uni_comp)]
 4343          rs_s = pd.Series(rs)
 4344          ratio_s = 100.0 * rs_s / rs_s.rolling(benchmark_window).mean()
 4345          mom_s = 100.0 * ratio_s / ratio_s.rolling(benchmark_window).mean()
 4346  
 4347          tail_pts = []
 4348          for i in range(len(dates) - tails, len(dates)):
 4349              if pd.notna(ratio_s.iloc[i]) and pd.notna(mom_s.iloc[i]):
 4350                  tail_pts.append({
 4351                      "date": dates[i].isoformat(),
 4352                      "x": round(float(ratio_s.iloc[i]), 2),
 4353                      "y": round(float(mom_s.iloc[i]), 2)
 4354                  })
 4355  
 4356          if not tail_pts:
 4357              continue
 4358  
 4359          last = tail_pts[-1]
 4360          quadrant = ("LEADING" if last["x"] >= 100 and last["y"] >= 100 else
 4361                      "WEAKENING" if last["x"] >= 100 else
 4362                      "IMPROVING" if last["y"] >= 100 else "LAGGING")
 4363  
 4364          # Heading angle in degrees
 4365          dx = tail_pts[-1]["x"] - tail_pts[0]["x"]
 4366          dy = tail_pts[-1]["y"] - tail_pts[0]["y"]
 4367          angle = round(math.degrees(math.atan2(dy, dx)), 1) if (dx != 0 or dy != 0) else 0.0
 4368  
 4369          out_sectors.append({
 4370              "sector": sec,
 4371              "members": len(valid_m),
 4372              "tail": tail_pts,
 4373              "quadrant": quadrant,
 4374              "x": last["x"],
 4375              "y": last["y"],
 4376              "angle": angle
 4377          })
 4378  
 4379      out_sectors.sort(key=lambda r: -(r["x"] + r["y"]))
 4380      total_sec_syms = sum(len(m) for m in sec_syms.values())
 4381      total_secs = len(sec_syms)
 4382      inc_syms = sum(s["members"] for s in out_sectors)
 4383      inc_secs = len(out_sectors)
 4384  
 4385      return {
 4386          "sectors": out_sectors,
 4387          "benchmark": "equal-weight universe composite (bhavcopy)",
 4388          "window": benchmark_window,
 4389          "tails": tails,
 4390          "excludedSymbols": total_sec_syms - inc_syms,
 4391          "excludedSectors": total_secs - inc_secs,
 4392          "totalSymbols": total_sec_syms,
 4393          "totalSectors": total_secs,
 4394      }
```

### compute_rmv_raw_series — lines 4471–4516

```python
 4471  def compute_rmv_raw_series(opens, highs, lows, closes) -> list[float | None]:
 4472      """Bar-by-bar RAW RMV (0-100), pine CORE CALCULATION, before the SMA — None during warmup.
 4473  
 4474      Pre-warmup bars return None exactly where pine returns na: bar i needs `atrLen` prior bars
 4475      for ta.atr(3)[1] and ta.highest(high-low, 3)[1], i.e. the first usable bar is index atrLen.
 4476      `opens` may be None / short: without it the body and rejection rules are unavailable, so the
 4477      numerator falls back to RANGE (never claims tightness the pine would not — see compute_rmv).
 4478      """
 4479      n = len(closes)
 4480      if n == 0:
 4481          return []
 4482      h = np.asarray(highs, dtype=float)
 4483      l = np.asarray(lows, dtype=float)
 4484      c = np.asarray(closes, dtype=float)
 4485      o = np.full(n, np.nan)
 4486      if opens is not None and len(opens) >= n:
 4487          o = np.asarray(opens, dtype=float)
 4488  
 4489      rng = h - l
 4490      body = np.abs(o - c)                                   # NaN where opens are unavailable
 4491      tr = _rmv_true_range(h, l, c)
 4492      atr_base = _wilder_rma(tr, RMV_ATR_LEN)                # ta.atr(3)
 4493      atr_abs = _wilder_rma(tr, RMV_ABS_TIGHT_ATR_LEN)       # ta.atr(5)
 4494      rng_safe = np.maximum(rng, RMV_MINTICK)                # pine rangeSafe
 4495      open_pos = (o - l) / rng_safe * 100.0                  # NaN when opens missing → rule False
 4496      close_pos = (c - l) / rng_safe * 100.0
 4497  
 4498      out: list[float | None] = []
 4499      for i in range(n):
 4500          if i < RMV_ATR_LEN:
 4501              out.append(None)                               # ta.atr(3)[1] / ta.highest(...)[1] still na
 4502              continue
 4503          a3_prior = float(atr_base[i - 1])                   # ATR(3)[1] — prior bars only
 4504          hl3_prior = float(np.max(rng[i - RMV_ATR_LEN:i]))   # MAX(high-low, 3)[1] — prior bars only
 4505          if not math.isfinite(a3_prior) or not math.isfinite(hl3_prior):
 4506              out.append(None)
 4507              continue
 4508          a5_prior = float(atr_abs[i - 1]) if i >= RMV_ABS_TIGHT_ATR_LEN else float("nan")
 4509          abs_tight = bool(math.isfinite(a5_prior) and rng[i] <= a5_prior * RMV_ABS_TIGHT_MULT)
 4510          strong_oc = bool(open_pos[i] > 50.0 and close_pos[i] > 50.0)   # NaN-safe: comparisons are False
 4511          use_body = (abs_tight or strong_oc) and math.isfinite(body[i])
 4512          numerator = float(body[i]) if use_body else float(rng[i])
 4513          denominator = max(a3_prior, hl3_prior)
 4514          epsilon = max(0.001, float(c[i]) * 0.0001)
 4515          out.append(min(numerator / max(denominator, epsilon) * 50.0, 100.0))
 4516      return out
```

### compute_rmv — lines 4579–4608

```python
 4579  def compute_rmv(highs: list[float], lows: list[float], closes: list[float],
 4580                  period: int = RMV_SMOOTH_LEN,
 4581                  opens: list[float] | None = None) -> tuple[float | None, bool]:
 4582      """Relative Measured Volatility (RMV) from indicators/30_volatility/rmv.txt — pine-exact.
 4583  
 4584      Hybrid BODY/RANGE numerator against a prior-bar baseline, then SMA(period):
 4585        numerator   = BODY  when today's range <= 0.75 * ATR(5)[1]  (absolute-tightness gate)
 4586                            or open AND close both land in the top half of today's range (rejection bar)
 4587                      = RANGE otherwise (real expansion)
 4588        denominator = max(ATR(3)[1], MAX(high - low, 3)[1]) — PRIOR bars only, today excluded
 4589        rmv         = min(numerator / max(denominator, epsilon) * 50, 100), epsilon = max(0.001, close*0.0001)
 4590        returned    = SMA(rmv, period) at the latest bar, rounded to 1dp; None when history < 15 bars.
 4591  
 4592      Tiers (pine GROUP 2 / header reading guide):
 4593        Very-tight RMV <= 10 · Tight RMV <= 15 (the A+ eligibility gate) · Warm RMV <= 20;
 4594        RMV ~50 neutral · RMV >= 75 expansion · RMV 100 = full expansion (capped).
 4595      is_tight is inclusive at the boundary (smoothed RMV <= 15.0 → True).
 4596  
 4597      `opens` is optional (older/degraded series may lack it): without it the body and rejection
 4598      rules cannot be evaluated, so the numerator falls back to RANGE — never claims tightness
 4599      the pine would not.
 4600      """
 4601      n = len(closes)
 4602      if n < RMV_MIN_BARS:
 4603          return None, False
 4604      series = compute_rmv_series(opens, highs, lows, closes, period=period)
 4605      current = series[-1] if series else None
 4606      if current is None:
 4607          return None, False
 4608      return round(current, 1), bool(current <= RMV_TIGHT_LEVEL)
```

### compute_ttm_squeeze — lines 4684–4756

```python
 4684  def compute_ttm_squeeze(highs, lows, closes) -> dict:
 4685      """TTM Squeeze per bar — public TTM Squeeze formula, ported to plain OHLC series.
 4686  
 4687      Per-bar series (all aligned 1:1, oldest → newest, to the input bars):
 4688        bbUpper / bbLower : SMA20(close) +/- 2 * STDEV20(close, POPULATION) — None during warmup
 4689        kcUpper / kcLower : SMA20(close) +/- 1.5 * ATR20 (Wilder RMA of true range) — None warmup
 4690        squeezeOn         : bool | None — BB inside the KC; None for the first 19 bars
 4691        release           : list[bool] — True exactly where squeezeOn[i-1] and not squeezeOn[i]
 4692        momentum          : float | None — linreg slope of (close - SMA20(typical)) over the last
 4693                            20 bars; None until TTM_SQZ_MOM_WARMUP (39) bars are available
 4694        sqzOn / sqzRel / sqzMom : today's values (sqzMom rounded 2dp; None during warmup)
 4695        bars              : number of bars actually used
 4696  
 4697      Never raises: short / empty / degenerate input comes back as None values, not exceptions.
 4698      """
 4699      closes = closes or []
 4700      h_in = highs if highs is not None else closes
 4701      l_in = lows if lows is not None else closes
 4702      n = min(len(closes), len(h_in), len(l_in))
 4703      if n <= 0:
 4704          return {"bbUpper": [], "bbLower": [], "kcUpper": [], "kcLower": [], "squeezeOn": [],
 4705                  "release": [], "momentum": [], "sqzOn": None, "sqzRel": False, "sqzMom": None,
 4706                  "bars": 0}
 4707      c = np.asarray(list(closes)[-n:], dtype=float)
 4708      hh = np.asarray(list(h_in)[-n:], dtype=float)
 4709      ll = np.asarray(list(l_in)[-n:], dtype=float)
 4710  
 4711      sma_c = _rolling_mean(c, TTM_SQZ_LEN)
 4712      sd_c = _rolling_stdev_pop(c, TTM_SQZ_LEN)
 4713      atr20 = _wilder_rma(_rmv_true_range(hh, ll, c), TTM_SQZ_LEN)
 4714      bb_u = sma_c + TTM_SQZ_BB_MULT * sd_c
 4715      bb_l = sma_c - TTM_SQZ_BB_MULT * sd_c
 4716      kc_u = sma_c + TTM_SQZ_KC_MULT * atr20
 4717      kc_l = sma_c - TTM_SQZ_KC_MULT * atr20
 4718  
 4719      squeeze_on: list[bool | None] = []
 4720      for i in range(n):
 4721          if (math.isfinite(bb_u[i]) and math.isfinite(bb_l[i])
 4722                  and math.isfinite(kc_u[i]) and math.isfinite(kc_l[i])):
 4723              squeeze_on.append(bool(bb_u[i] < kc_u[i] and bb_l[i] > kc_l[i]))
 4724          else:
 4725              squeeze_on.append(None)
 4726  
 4727      release: list[bool] = [False] * n
 4728      for i in range(1, n):
 4729          if squeeze_on[i - 1] is True and squeeze_on[i] is False:
 4730              release[i] = True
 4731  
 4732      typical = (hh + ll + c) / 3.0
 4733      diff = c - _rolling_mean(typical, TTM_SQZ_LEN)
 4734      momentum: list[float | None] = []
 4735      for i in range(n):
 4736          window = diff[i + 1 - TTM_SQZ_MOM_LEN:i + 1]
 4737          if len(window) < TTM_SQZ_MOM_LEN or not np.all(np.isfinite(window)):
 4738              momentum.append(None)
 4739              continue
 4740          slope = _linreg_slope(window)
 4741          momentum.append(slope if math.isfinite(slope) else None)
 4742  
 4743      today_mom = momentum[-1]
 4744      return {
 4745          "bbUpper": _series_to_list(bb_u),
 4746          "bbLower": _series_to_list(bb_l),
 4747          "kcUpper": _series_to_list(kc_u),
 4748          "kcLower": _series_to_list(kc_l),
 4749          "squeezeOn": squeeze_on,
 4750          "release": release,
 4751          "momentum": momentum,
 4752          "sqzOn": squeeze_on[-1],
 4753          "sqzRel": bool(release[-1]),
 4754          "sqzMom": None if today_mom is None else round(float(today_mom), 2),
 4755          "bars": n,
 4756      }
```

### compute_rme — lines 4845–4873

```python
 4845  def compute_rme(px, closes, adr20) -> dict:
 4846      """RME fields for one row: ext10Adr, ext10Pct, ext10Note (+ the diagnostic ema10).
 4847  
 4848      Publishes whichever values ARE computable and names the missing input in ext10Note —
 4849      the guard list is the RME_NOTE_* block above. Never raises.
 4850      """
 4851      out: dict = {"ext10Adr": None, "ext10Pct": None, "ext10Note": None, "ema10": None}
 4852      if not _is_finite(px):
 4853          out["ext10Note"] = RME_NOTE_PX
 4854          return out
 4855      series = compute_ema_series(closes)
 4856      ema10 = series[-1] if series else None
 4857      if ema10 is None:
 4858          out["ext10Note"] = RME_NOTE_NO_EMA
 4859          return out
 4860      out["ema10"] = float(ema10)
 4861      if float(ema10) <= 0.0:
 4862          out["ext10Note"] = RME_NOTE_EMA_ZERO
 4863          return out
 4864      pct = (float(px) / float(ema10) - 1.0) * 100.0
 4865      out["ext10Pct"] = round(pct, 2)
 4866      if not _is_finite(adr20):
 4867          out["ext10Note"] = RME_NOTE_NO_ADR
 4868          return out
 4869      if float(adr20) <= 0.0:
 4870          out["ext10Note"] = RME_NOTE_ADR_ZERO
 4871          return out
 4872      out["ext10Adr"] = round(pct / float(adr20), 2)
 4873      return out
```

### compute_stage_series — lines 4989–5162

```python
 4989  def compute_stage_series(highs, lows, closes, volumes, dates, rs_value=None) -> dict:
 4990      """Weinstein stage series + normalized RME + WIB/3WTC weekly flags for ONE symbol.
 4991  
 4992      Returns per-session arrays aligned 1:1 (oldest -> newest) to `closes`, plus the
 4993      today-levels. Never raises: insufficient history is a VALUE (None / named note),
 4994      exactly like the G62/G63 blocks.
 4995      """
 4996      closes = list(closes or [])
 4997      n = len(closes)
 4998      out: dict = {
 4999          "stage": [None] * n, "slopePct": [None] * n, "ma150": [None] * n,
 5000          "ma50": [None] * n, "ma200": [None] * n, "e50": [None] * n, "e20": [None] * n,
 5001          "rme250": [None] * n, "rme100": [None] * n,
 5002          "weekKey": [None] * n, "weekLast": [False] * n,
 5003          "wib": [False] * n, "wtc3": [False] * n,
 5004          "htf": [None] * n, "ltf": [None] * n, "ohtf": [None] * n, "oltf": [None] * n,
 5005          "note": (WST_NOTE_NO_HISTORY if n < WST_MIN_SESSIONS else None),
 5006          "rmeNote": (WST_NOTE_NO_RME if n == 0 else None),
 5007          "bars": n,
 5008      }
 5009      if n == 0:
 5010          return out
 5011      highs = list(highs or closes)
 5012      lows = list(lows or closes)
 5013      volumes = list(volumes or [0.0] * n)
 5014  
 5015      def sma_at(length: int, i: int):
 5016          if length < 1 or i + 1 < length:
 5017              return None
 5018          window = closes[i - length + 1: i + 1]
 5019          if any(not _is_finite(v) for v in window):
 5020              return None
 5021          return sum(float(v) for v in window) / length
 5022  
 5023      ma150 = [sma_at(WST_MA150_LEN, i) for i in range(n)]
 5024      ma50 = [sma_at(WST_MA50_LEN, i) for i in range(n)]
 5025      ma200 = [sma_at(WST_MA200_LEN, i) for i in range(n)]
 5026      ma20 = [sma_at(WST_MA20_LEN, i) for i in range(n)]
 5027      out["ma150"], out["ma50"], out["ma200"] = ma150, ma50, ma200
 5028  
 5029      # ── 1. stage hysteresis walk (oldest -> newest) ─────────────────────────────
 5030      stage_arr: list = [None] * n
 5031      slope_arr: list = [None] * n
 5032      last_regime = None            # 'strong+' | 'strong-' | 'weak'
 5033      last_non_flat = None
 5034      for i in range(n):
 5035          m = ma150[i]
 5036          if m is None or not _is_finite(m) or m <= 0 or i < WST_SLOPE_LEN:
 5037              continue
 5038          prev = ma150[i - WST_SLOPE_LEN]
 5039          if prev is None or not _is_finite(prev) or prev <= 0:
 5040              continue
 5041          slope = (float(m) / float(prev) - 1.0) * 100.0
 5042          slope_arr[i] = slope
 5043          if not _is_finite(closes[i]):
 5044              continue
 5045          px_above = float(closes[i]) > float(m)
 5046          move = None
 5047          if i >= WST_STRONG_LOOKBACK and _is_finite(closes[i - WST_STRONG_LOOKBACK]) \
 5048                  and float(closes[i - WST_STRONG_LOOKBACK]) > 0:
 5049              move = (float(closes[i]) / float(closes[i - WST_STRONG_LOOKBACK]) - 1.0) * 100.0
 5050          if move is None:
 5051              regime = "weak"
 5052          elif move >= WST_STRONG_MOVE_PCT:
 5053              regime = "strong+"
 5054          elif move <= -WST_STRONG_MOVE_PCT:
 5055              regime = "strong-"
 5056          else:
 5057              regime = "weak"
 5058          if abs(slope) > WST_ENTER_PCT:
 5059              if slope > 0 and px_above:
 5060                  stage_arr[i] = 2
 5061              elif slope < 0 and not px_above:
 5062                  stage_arr[i] = 4
 5063              else:
 5064                  stage_arr[i] = last_non_flat      # decided slope, price on the wrong side
 5065          elif abs(slope) <= WST_FLAT_PCT:
 5066              if regime == "strong-":
 5067                  stage_arr[i] = 1
 5068              elif regime == "strong+":
 5069                  stage_arr[i] = 3
 5070              else:
 5071                  stage_arr[i] = last_non_flat
 5072          else:
 5073              stage_arr[i] = last_non_flat          # no-flicker band 0.5 < |slope| <= 1.0
 5074          if stage_arr[i] is not None:
 5075              last_non_flat = stage_arr[i]
 5076          last_regime = regime
 5077      out["stage"], out["slopePct"] = stage_arr, slope_arr
 5078      if n >= WST_MIN_SESSIONS:
 5079          out["note"] = None if stage_arr[-1] is not None else WST_NOTE_NO_STAGE
 5080  
 5081      # ── 2. normalized RME — percentile rank of the extension e = px/MA - 1 ──────
 5082      # The rank window is the L e-values BEFORE today (self excluded): with today's own
 5083      # value counted, count(e_i <= e_t) >= 1 always and -100 would be unreachable; with
 5084      # the prior-L window both documented edges are exact — +100 when today's extension
 5085      # is >= every one of the prior L (a new extension high) and -100 when it is below
 5086      # every one of them. That window is also what makes the warmup rule exactly L + MA
 5087      # sessions: L prior e-values need MA warmup bars plus L bars of history.
 5088      for warm_len, ma_src, key in ((WST_RME_L250, ma50, "e50"), (WST_RME_L100, ma20, "e20")):
 5089          e_arr: list = [None] * n
 5090          for i in range(n):
 5091              m = ma_src[i]
 5092              if m is None or not _is_finite(m) or m <= 0 or not _is_finite(closes[i]):
 5093                  continue
 5094              e_arr[i] = float(closes[i]) / float(m) - 1.0
 5095          out[key] = e_arr
 5096          pct_arr: list = [None] * n
 5097          rk = "rme250" if warm_len == WST_RME_L250 else "rme100"
 5098          for i in range(n):
 5099              if e_arr[i] is None:
 5100                  continue
 5101              window = [v for v in e_arr[i - warm_len: i] if v is not None]
 5102              if len(window) < warm_len:
 5103                  continue                              # not enough warmup — no invented rank
 5104              pct = sum(1 for v in window if v <= e_arr[i]) / float(len(window))
 5105              pct_arr[i] = int(round(2.0 * pct * 100.0 - 100.0))
 5106          out[rk] = pct_arr
 5107      if n and out["rme250"][-1] is None:
 5108          out["rmeNote"] = WST_NOTE_NO_RME
 5109  
 5110      # ── 3. weekly aggregation (ISO weeks Mon-Fri, on the daily bar calendar) ────
 5111      week_key: list = [None] * n
 5112      week_last: list = [False] * n
 5113      seen: dict = {}
 5114      for i, d in enumerate(dates or []):
 5115          if d is None:
 5116              continue
 5117          iso = d.isocalendar()
 5118          key = (int(iso[0]), int(iso[1]))
 5119          week_key[i] = key
 5120          seen[key] = i
 5121      for key, idx in seen.items():
 5122          week_last[idx] = True                       # last STORED session of the week
 5123      out["weekKey"], out["weekLast"] = week_key, week_last
 5124      agg: dict = {}
 5125      for i in range(n):
 5126          key = week_key[i]
 5127          if key is None:
 5128              continue
 5129          rec = agg.setdefault(key, {"hi": None, "lo": None, "close": None, "idx": i})
 5130          if _is_finite(highs[i]):
 5131              rec["hi"] = float(highs[i]) if rec["hi"] is None else max(rec["hi"], float(highs[i]))
 5132          if _is_finite(lows[i]):
 5133              rec["lo"] = float(lows[i]) if rec["lo"] is None else min(rec["lo"], float(lows[i]))
 5134          if _is_finite(closes[i]):
 5135              rec["close"] = float(closes[i])
 5136          rec["idx"] = i
 5137      order = sorted(agg.keys())
 5138      wib_arr, wtc_arr = [False] * n, [False] * n
 5139      for j in range(1, len(order)):
 5140          cur, prev = agg[order[j]], agg[order[j - 1]]
 5141          idx = cur["idx"]
 5142          if not week_last[idx]:
 5143              continue                                 # nothing settles before the week closes
 5144          if None not in (cur["hi"], cur["lo"], prev["hi"], prev["lo"]) \
 5145                  and cur["hi"] < prev["hi"] and cur["lo"] > prev["lo"]:
 5146              wib_arr[idx] = True
 5147          if j >= 2:
 5148              triplet = [agg[k]["close"] for k in order[j - 2: j + 1]]
 5149              if all(v is not None for v in triplet):
 5150                  lo, hi = min(triplet), max(triplet)
 5151                  if lo > 0 and (hi - lo) / lo * 100.0 <= WST_WTC3_PCT:
 5152                      wtc_arr[idx] = True
 5153      out["wib"], out["wtc3"] = wib_arr, wtc_arr
 5154      if len(order) >= 2:
 5155          cur, prev = agg[order[-1]], agg[order[-2]]
 5156          out["htf"], out["ltf"] = cur["hi"], cur["lo"]
 5157          out["ohtf"], out["oltf"] = prev["hi"], prev["lo"]
 5158      triplet = [agg[k]["close"] for k in order[-3:]] if len(order) >= 3 else []
 5159      out["c3"] = triplet if len(triplet) == 3 and all(v is not None for v in triplet) else None
 5160      out["rs_positive"] = (bool(float(rs_value) > 50.0) if _is_finite(rs_value) else None)
 5161      out["checks"] = weekly_stage_checks(closes, volumes, ma150, ma50, ma200, out["rs_positive"])
 5162      return out
```

### weekly_stage_checks — lines 5165–5199

```python
 5165  def weekly_stage_checks(closes, volumes, ma150, ma50, ma200, rs_positive) -> dict:
 5166      """The 5 raw stage checks for the newest session — true / false / null, never guessed.
 5167  
 5168      vol_dryup  = mean(volume, 10) < 0.9 * mean(volume, 50) — the supply-dry-up tell.
 5169      """
 5170      n = len(closes or [])
 5171      m150 = ma150[-1] if ma150 else None
 5172      m50 = ma50[-1] if ma50 else None
 5173      m200 = ma200[-1] if ma200 else None
 5174      px = float(closes[-1]) if (n and _is_finite(closes[-1])) else None
 5175      if px is not None and m150 is not None and _is_finite(m150):
 5176          price_above = bool(px > float(m150))
 5177      else:
 5178          price_above = None
 5179      rising = None
 5180      if n > WST_SLOPE_LEN:
 5181          prev = ma150[n - 1 - WST_SLOPE_LEN] if len(ma150) == n else None
 5182          cur = ma150[-1] if ma150 else None
 5183          if cur is not None and prev is not None and _is_finite(cur) and _is_finite(prev):
 5184              rising = bool(float(cur) > float(prev))
 5185      if None in (m50, m150, m200):
 5186          align = None
 5187      else:
 5188          align = bool(float(m50) > float(m150) > float(m200))
 5189      vols = list(volumes or [])
 5190      v10 = vols[-10:] if len(vols) >= 10 else []
 5191      v50 = vols[-50:] if len(vols) >= 50 else []
 5192      dryup = None
 5193      if len(v10) == 10 and len(v50) == 50 and all(_is_finite(v) for v in v10 + v50):
 5194          m10 = sum(float(v) for v in v10) / 10.0
 5195          m50v = sum(float(v) for v in v50) / 50.0
 5196          if m50v > 0:
 5197              dryup = bool(m10 < 0.9 * m50v)
 5198      return {"price_above_ma150": price_above, "ma150_rising": rising,
 5199              "align_50_150_200": align, "rs_positive": rs_positive, "vol_dryup": dryup}
```

### compute_pocket_pivot — lines 5521–5550

```python
 5521  def compute_pocket_pivot(volumes: list[float], changes: list[float], lookback: int = 10) -> tuple[bool, int]:
 5522      """Pocket Pivot detection from indicators/40_volume/simple vol.txt.
 5523      Bullish pocket pivot = Up bar whose volume > max down-bar volume of the last 10 sessions.
 5524      Returns (is_pocket_pivot, streak_count).
 5525      """
 5526      n = len(volumes)
 5527      if n < lookback + 1:
 5528          return False, 0
 5529  
 5530      is_up_today = changes[-1] > 0
 5531      today_vol = volumes[-1]
 5532  
 5533      prior_down_vols = [volumes[-i] for i in range(2, lookback + 2) if i <= n and changes[-i] < 0]
 5534      max_down_vol = max(prior_down_vols) if prior_down_vols else 0
 5535      is_pp = bool(is_up_today and today_vol > max_down_vol and max_down_vol > 0)
 5536  
 5537      streak = 0
 5538      if is_pp:
 5539          streak = 1
 5540          for past_k in range(2, min(6, n)):
 5541              if changes[-past_k] > 0:
 5542                  past_vol = volumes[-past_k]
 5543                  p_downs = [volumes[-past_k - j] for j in range(1, lookback + 1) if past_k + j <= n and changes[-past_k - j] < 0]
 5544                  if p_downs and past_vol > max(p_downs):
 5545                      streak += 1
 5546                  else:
 5547                      break
 5548              else:
 5549                  break
 5550      return is_pp, streak
```

### compute_burst_power — lines 5553–5566

```python
 5553  def compute_burst_power(changes: list[float], lookback: int = 126) -> int:
 5554      """Burst Power Score from indicators/10_momentum_rs/Burst Power.txt.
 5555      Counts 5%+, 10%+, and 19%+ up-days over lookback.
 5556      power_value = count5/5 + count10/2 + count19/0.5
 5557      """
 5558      lb = min(lookback, len(changes))
 5559      if lb < 10:
 5560          return 0
 5561      recent = changes[-lb:]
 5562      c5 = sum(1 for x in recent if x >= 5.0 and x < 10.0)
 5563      c10 = sum(1 for x in recent if x >= 10.0 and x < 19.0)
 5564      c19 = sum(1 for x in recent if x >= 19.0)
 5565      score = int(round(c5 / 5.0 + c10 / 2.0 + c19 / 0.5))
 5566      return score
```

### compute_wide_base — lines 5799–5813

```python
 5799  def compute_wide_base(plan_pivot, plan_stop, close, adr20,
 5800                        base_hi=None, base_lo=None, limit_adr: float = 2.5) -> bool:
 5801      """T1: ONE wideBase computation, on the levels the row actually publishes —
 5802      planPivot/planStop (the pivot→stop risk, not the detector's box span; audit R3),
 5803      falling back to the published base box only for rows with no plan. The detector's
 5804      pre-store base_hi/base_lo never decide it."""
 5805      pivot = _fnum(plan_pivot if plan_pivot is not None else base_hi)
 5806      stop = _fnum(plan_stop if plan_stop is not None else base_lo)
 5807      px = _fnum(close)
 5808      adr = _fnum(adr20)
 5809      if pivot is None or stop is None or px is None or adr is None:
 5810          return False
 5811      if pivot <= 0 or px <= 0 or adr <= 0 or stop >= pivot:
 5812          return False
 5813      return ((pivot - stop) / px * 100.0) > limit_adr * adr
```

### target_ladder — lines 5912–6010

```python
 5912  def target_ladder(*, pivot, stop, highs, px=None, adr20=None, base_hi=None, base_lo=None,
 5913                    min_rr=None):
 5914      """The ascending candidate list + the chosen target (addendum §2.3).
 5915  
 5916      Returns {target, targetSource, overheadR, rrShortfall, targetFlag, candidates}.
 5917      Every candidate is a REAL observed price; nothing is interpolated. The entry
 5918      basis is the price the trade actually acts from — the pivot while it is
 5919      still ahead of price, the close once price has run past it — and a candidate
 5920      at or below the close is never published. `min_rr` is the profile's own
 5921      minimum (MIN_RR["standard"] when omitted); the ladder never inlines a literal.
 5922      """
 5923      res = {"target": None, "targetSource": None, "overheadR": None,
 5924             "rrShortfall": None, "targetFlag": None, "candidates": []}
 5925      pv = _fnum(pivot)
 5926      st = _fnum(stop)
 5927      if pv is None or st is None or not (pv > 0) or not (st > 0) or not (st < pv):
 5928          return res
 5929      if min_rr is None:
 5930          min_rr = MIN_RR["standard"]
 5931      pxv = _fnum(px)
 5932      entry = pxv if (pxv is not None and pxv > pv) else pv
 5933      risk = entry - st
 5934      if not (risk > 0):
 5935          return res
 5936      cands: list[tuple[float, str]] = []
 5937  
 5938      def _add(price, src):
 5939          p = _fnum(price)
 5940          if p is None or not (p > entry):
 5941              return
 5942          cands.append((round(p, 2), src))
 5943  
 5944      # c1 · every prior swing high (a bar whose high beats the 5 bars either side)
 5945      hs = [_fnum(v) for v in (highs or [])]
 5946      n = len(hs)
 5947      lo_i = max(TARGET_SWING_FLANK, n - TARGET_SWING_LOOKBACK)
 5948      for i in range(lo_i, n - TARGET_SWING_FLANK):
 5949          v = hs[i]
 5950          if v is None:
 5951              continue
 5952          left = [x for x in hs[i - TARGET_SWING_FLANK:i] if x is not None]
 5953          right = [x for x in hs[i + 1:i + 1 + TARGET_SWING_FLANK] if x is not None]
 5954          if not left or not right:
 5955              continue
 5956          if v > max(left) and v > max(right):
 5957              _add(v, "swing-high")
 5958      # c2 · the 52-week high
 5959      if n >= 252:
 5960          h252 = [x for x in hs[-252:] if x is not None]
 5961          if h252:
 5962              _add(max(h252), "52w")
 5963      # c3 · the measured move — SKIPPED when it is the degenerate identity
 5964      # (pivot == baseHi and stop == baseLo make it exactly 1R from the pivot: it
 5965      # carries no information and must never be republished as a target)
 5966      bh, bl = _fnum(base_hi), _fnum(base_lo)
 5967      if bh is not None and bl is not None and bh > bl:
 5968          degenerate = (abs(bh - pv) < 1e-9 and abs(bl - st) < 1e-9)
 5969          if not degenerate:
 5970              _add(entry + (bh - bl), "measured")
 5971      # c4 · the ADR projection (entryPrice + k × adr20% × entryPrice, k = 4)
 5972      a = _fnum(adr20)
 5973      if a is not None and a > 0:
 5974          _add(entry * (1.0 + TARGET_ADR_K * a / 100.0), "adr-proj")
 5975      # c5 · round-number magnets — TIE-BREAKERS ONLY: a magnet never invents a
 5976      # level (a ₹10 stock's next ₹50 step is not a target). When a structural
 5977      # candidate sits within TARGET_TIE_PCT of a round step above the entry, the
 5978      # magnet's price wins the tie and the structural source stays with it.
 5979      def _magnet_near(price):
 5980          for step in TARGET_ROUND_STEPS:
 5981              mag = math.ceil(entry / step) * step
 5982              if mag > entry and abs(price - mag) / price <= TARGET_TIE_PCT / 100.0:
 5983                  return round(mag, 2)
 5984          return None
 5985  
 5986      cands.sort(key=lambda c: c[0])
 5987      dedup: list[tuple[float, str]] = []
 5988      for c in cands:
 5989          if dedup and (c[0] - dedup[-1][0]) / dedup[-1][0] <= TARGET_TIE_PCT / 100.0:
 5990              continue
 5991          dedup.append(c)
 5992      dedup = [((_magnet_near(p) or p), src) for (p, src) in dedup]
 5993      res["candidates"] = dedup
 5994      if not dedup:
 5995          res["targetFlag"] = "no-overhead"
 5996          return res
 5997      # overheadR: the distance to the FIRST resistance in R — honest even when a
 5998      # farther target wins (it is the "how much room before it fights" number).
 5999      res["overheadR"] = round((dedup[0][0] - entry) / risk, 3)
 6000      for price, src in dedup:
 6001          if (price - entry) / risk >= min_rr:
 6002              res["target"] = price
 6003              res["targetSource"] = src
 6004              res["rrShortfall"] = False
 6005              return res
 6006      price, src = dedup[-1]
 6007      res["target"] = price
 6008      res["targetSource"] = src
 6009      res["rrShortfall"] = True
 6010      return res
```

### compute_plan_fields — lines 6090–6292

```python
 6090  def compute_plan_fields(*, setups, highs, lows, closes, opens=None, volumes=None,
 6091                          prevs=None, adr20=None, px=None, rvol20=None, base_hi=None, base_lo=None,
 6092                          base_start=None, dates=None, listed_sessions=None,
 6093                          setup_age: int = 1, ep_age: int | None = None,
 6094                          usic_levels: dict | None = None) -> dict:
 6095      """Per-setup trade plan from real candles (guide §2.1 / master §2.4).
 6096  
 6097      Returns planFamily / planPivot / planStop / planTarget / patternName / planNote /
 6098      listedSessions. Every level is a real observed price or None — never fabricated.
 6099      `base_hi`/`base_lo` are the FINAL PUBLISHED base levels (post base-store override);
 6100      `usic_levels` carries the detector's cited structure (avwap, swing_low, …) when the
 6101      USIC block ran.
 6102      """
 6103      out = {"planFamily": None, "planPivot": None, "planStop": None, "planTarget": None,
 6104             "patternName": None, "planNote": None, "listedSessions": listed_sessions,
 6105             # P3-61 (addendum §2.3): the ladder's own per-row fields — declared on
 6106             # EVERY row (the columnar packer takes its cols from rows[0].keys(), so
 6107             # a key missing here would drop the column for the whole payload).
 6108             "targetSource": None, "overheadR": None, "rrShortfall": None, "targetFlag": None,
 6109             "targetReason": None, "caSuspect": None,
 6110             # Hero-map §4.2: declared on EVERY row for the same column-packer reason.
 6111             # Populated by stamp_entry_style() once the regime default is known.
 6112             "entryStyle": None, "entryPriceE2": None, "styleNote": None}
 6113      family = plan_owner(setups)
 6114      if family is None:
 6115          return out
 6116  
 6117      hi = [_fnum(v) for v in (highs or [])]
 6118      lo = [_fnum(v) for v in (lows or [])]
 6119      cl = [_fnum(v) for v in (closes or [])]
 6120      op = [_fnum(v) for v in (opens or [])] or None
 6121      vol = [_fnum(v) for v in (volumes or [])] or None
 6122      n = len(cl)
 6123      if n < 2 or any(v is None for v in hi[-2:]) or any(v is None for v in lo[-2:]) or cl[-1] is None:
 6124          out["planFamily"] = family
 6125          out["patternName"] = None
 6126          out["planNote"] = "no plan: candle history unavailable"
 6127          return out
 6128  
 6129      px_val = _fnum(px) if px is not None else cl[-1]
 6130      adr = _fnum(adr20)
 6131      adr_rupees = (adr / 100.0 * px_val) if (adr and adr > 0 and px_val) else None
 6132      ul = usic_levels or {}
 6133      day = max(1, int(setup_age or 1))
 6134      pivot: float | None = None
 6135      stop: float | None = None
 6136      base_idx: int | None = None
 6137      label: str | None = None
 6138      notes: list[str] = []
 6139  
 6140      if family in ("BASE_ON_BASE", "MA_RECLAIM", "HVC_RECLAIM"):
 6141          # §2.4: above the LATEST base's pivot, stop under the LATEST base's low —
 6142          # the published (post base-store override) levels, not the whole span.
 6143          pivot, stop = _fnum(base_hi), _fnum(base_lo)
 6144          if family == "BASE_ON_BASE" and (pivot is None or stop is None):
 6145              # No published base box for this row: the detector's own cited Base-2
 6146              # structure IS the latest base (leg_high = Base 2's ceiling,
 6147              # base2_shelf_low = its floor) — real levels, never invented ones.
 6148              _bob = ul.get("BASE_ON_BASE") or {}
 6149              if pivot is None:
 6150                  pivot = _fnum(_bob.get("leg_high"))
 6151              if stop is None:
 6152                  stop = _fnum(_bob.get("base2_shelf_low"))
 6153          _bi = _index_of(dates, base_start)
 6154          base_idx = _bi if _bi is not None else max(0, n - 20)
 6155          label = {"BASE_ON_BASE": "base on base",
 6156                   "MA_RECLAIM": "MA reclaim · 10/20 EMA flush",
 6157                   "HVC_RECLAIM": "HVC reclaim · cost-basis reclaim"}[family]
 6158          if pivot is not None and stop is not None and stop >= pivot:
 6159              stop = None
 6160              notes.append("no plan stop: published base low is at/above its pivot")
 6161      elif family == "MA_PULLBACK":
 6162          # pivot = the pullback-day high; stop = min(pullback-day low, MA − 0.25×ADR)
 6163          span = min(5, n)
 6164          pull_i = min(range(n - span, n), key=lambda k: lo[k])
 6165          pivot = hi[pull_i]
 6166          stop = lo[pull_i]
 6167          ma = _ma_pullback_levels([v for v in cl if v is not None])
 6168          if ma is not None and adr_rupees:
 6169              ma_stop = ma - 0.25 * adr_rupees
 6170              if ma_stop < stop:
 6171                  stop = ma_stop
 6172                  notes.append("stop at the MA − 0.25 ADR (tighter than the pullback low)")
 6173          base_idx = pull_i
 6174          label = "MA pullback"
 6175      elif family == "UNDERCUT_RALLY":
 6176          # §2.4: above the reclaim-day high, stop under the undercut / thrust-day low
 6177          # (current logic, kept). swing_low comes from the detector's own citation.
 6178          swing = _fnum(ul.get("swing_low"))
 6179          if swing is None:
 6180              swing = min(lo[-22:-2]) if n >= 22 else min(lo[:-2]) if n > 2 else lo[-1]
 6181          undercut_bars = [lo[k] for k in range(max(0, n - 3), n) if lo[k] is not None and lo[k] < swing]
 6182          pivot = hi[-1]
 6183          stop = min(undercut_bars) if undercut_bars else lo[-1]
 6184          base_idx = n - 1
 6185          label = f"undercut & reclaim · thrust day {day}"
 6186      elif family == "UNVERIFIED":
 6187          # §2.4 / T7: signal-day high/low, stop capped at 2.5 ADR
 6188          pivot, stop = hi[-1], lo[-1]
 6189          if adr_rupees and (pivot - stop) > 2.5 * adr_rupees:
 6190              stop = pivot - 2.5 * adr_rupees
 6191              notes.append("stop capped at 2.5 ADR (signal day's range is wider)")
 6192          base_idx = n - 1
 6193          if rvol20 is not None and rvol20 < 2.0:
 6194              notes.append(f"no volume confirmation (rVol {rvol20:.1f} < 2)")
 6195          label = (f"undercut & reclaim · thrust day {day}"
 6196                   if signal_day_undercut([v for v in lo if v is not None])
 6197                   else f"unverified surge · thrust day {day}")
 6198      elif family == "EP":
 6199          # §2.4: above the EP-day high (daily bars — a day-2 opening range needs
 6200          # intraday data and is not invented here), stop under the EP-day low.
 6201          d = max(0, int(ep_age)) if ep_age is not None else 0
 6202          idx = max(0, n - 1 - d)
 6203          pivot, stop = hi[idx], lo[idx]
 6204          base_idx = idx
 6205          if d == 0:
 6206              label = "episodic pivot · results day 1"
 6207          else:
 6208              label = f"episodic pivot · drift day {d}"
 6209              notes.append("EP-day levels (day-2 opening range needs intraday data)")
 6210      elif family == "IPO":
 6211          # §2.4: above the prior-base high, stop under the prior-base low
 6212          pivot, stop = _fnum(base_hi), _fnum(base_lo)
 6213          base_idx = max(0, n - 20)
 6214          label = "IPO base breakout" if "IPO_BREAKOUT" in set(setups or []) else "IPO base setup"
 6215          if pivot is not None and stop is not None and stop >= pivot:
 6216              stop = None
 6217              notes.append("no plan stop: prior-base low is at/above its high")
 6218      elif family in ("SQUEEZE", "FLAT_BASE_CHEAT"):
 6219          # §2.4: above the box / cheat high, stop under the box / cheat low
 6220          span = min(10 if family == "SQUEEZE" else 20, n)
 6221          pivot = max(hi[-span:])
 6222          stop = min(lo[-span:])
 6223          base_idx = n - span
 6224          label = "volatility squeeze" if family == "SQUEEZE" else "flat base cheat"
 6225      elif family == "AVWAP_PP":
 6226          # O8 (revised): entry above the pocket-pivot high, stop under AVWAP or the
 6227          # pocket-pivot low. AVWAP is the detector's cited value when it ran.
 6228          avwap = _fnum(ul.get("avwap"))
 6229          pivot = hi[-1]
 6230          cands = [v for v in (avwap, lo[-1]) if v is not None]
 6231          stop = min(cands) if cands else None
 6232          base_idx = n - 1
 6233          label = "AVWAP pocket pivot"
 6234      elif family == "D2_CONTINUATION":
 6235          # FIX 2026-10-11: day-1 high is the trigger (day 3 closed above it), stop under the inside day-2 low.
 6236          d2 = ul.get("D2_CONTINUATION") or {}
 6237          pivot = _fnum(d2.get("day1_high")) if d2 else (hi[-3] if n >= 3 else None)
 6238          stop = _fnum(d2.get("day2_low")) if d2 else (lo[-2] if n >= 2 else None)
 6239          base_idx = max(0, n - 3)
 6240          label = "day-2 inside day continuation"
 6241      elif family == "EP_AHEAD":
 6242          # O8 (revised): entry above the pre-result range, stop under range low,
 6243          # flagged event risk.
 6244          pivot, stop = _fnum(base_hi), _fnum(base_lo)
 6245          if pivot is None and n >= 10:
 6246              pivot = max(hi[-10:])
 6247          if stop is None and n >= 10:
 6248              stop = min(lo[-10:])
 6249          base_idx = max(0, n - 10)
 6250          label = "EP ahead · pre-result range · event risk"
 6251          notes.append("event risk: entering ahead of results")
 6252  
 6253      out["planFamily"] = family
 6254      if pivot is not None and stop is not None and pivot > 0 and stop > 0 and stop < pivot:
 6255          out["planPivot"] = round(pivot, 2)
 6256          out["planStop"] = round(stop, 2)
 6257          # The target LADDER (P3-61 / addendum §2.3): the ascending candidate list
 6258          # above the price the trade acts from, the FIRST candidate that clears
 6259          # minRR, or the highest candidate + rrShortfall. Passed targets are
 6260          # retired, never republished; no candidate above the entry → target null
 6261          # + targetFlag "no-overhead" (the card's R-ladder still shows).
 6262          _lad = target_ladder(pivot=pivot, stop=stop, highs=hi, px=px_val, adr20=adr,
 6263                               base_hi=_fnum(base_hi), base_lo=_fnum(base_lo))
 6264          _ca = corporate_action_suspect(op, prevs, cl, dates, TARGET_GUARD_LOOKBACK)
 6265          out["caSuspect"] = _ca
 6266          _tgt, _why, _hits = guard_absurd_target(
 6267              _lad["target"], pivot, stop, px_val, _ca if _ca is not None else None)
 6268          out["planTarget"] = _tgt
 6269          if _hits:
 6270              out["targetSource"] = None
 6271              out["overheadR"] = None
 6272              out["rrShortfall"] = None
 6273              out["targetFlag"] = "unadjusted"
 6274              out["targetReason"] = _why
 6275              if _why:
 6276                  notes.append(_why)
 6277              for _hit in _hits:
 6278                  TARGET_GUARD_COUNTS[_hit] = TARGET_GUARD_COUNTS.get(_hit, 0) + 1
 6279              TARGET_GUARD_COUNTS["nulled"] = TARGET_GUARD_COUNTS.get("nulled", 0) + 1
 6280          else:
 6281              out["targetSource"] = _lad["targetSource"]
 6282              out["overheadR"] = _lad["overheadR"]
 6283              out["rrShortfall"] = _lad["rrShortfall"]
 6284              out["targetFlag"] = _lad["targetFlag"]
 6285      else:
 6286          if pivot is not None and stop is not None and stop >= pivot:
 6287              notes.append("no plan stop: the stop is at/above the pivot (locked day or no range)")
 6288          else:
 6289              notes.append("no plan: published pivot/stop unavailable for this family")
 6290      out["patternName"] = label
 6291      out["planNote"] = "; ".join(notes) if notes else None
 6292      return out
```

### fz_entry_state — lines 7955–7978

```python
 7955  def fz_entry_state(px, pivot, adr20, rvol20, regime, family, listed_sessions, setup_age) -> str | None:
 7956      """The §2.5 entry state, mirrored from ui/js/levels.js (standard risk profile).
 7957  
 7958      Bands: BASE_BANDS for a base, IPO_EP_BANDS while listed <= 90 sessions or on
 7959      an EP day 1–3. entryShift = 0.5 for a volume thrust + 0.5 in BULL − 0.5 in BEAR.
 7960      """
 7961      if not all(isinstance(v, (int, float)) for v in (px, pivot, adr20)) or pivot <= 0 or adr20 <= 0:
 7962          return None
 7963      wide = (isinstance(listed_sessions, (int, float)) and listed_sessions <= 90) or \
 7964             (family == "EP" and isinstance(setup_age, (int, float)) and 1 <= setup_age <= 3)
 7965      bands = {"at": 1.0, "extended": 2.5, "chase": 4.0} if wide else {"at": 0.5, "extended": 1.5, "chase": 3.0}
 7966      shift = (0.5 if (isinstance(rvol20, (int, float)) and rvol20 >= 3) else 0.0) \
 7967          + (0.5 if regime == "BULL" else 0.0) - (0.5 if regime == "BEAR" else 0.0)
 7968      past = ((px - pivot) / pivot * 100.0) / adr20
 7969      # F1: the same fixed −0.5 cutoff as ui/js/levels.js. Not the regime-shifted band.
 7970      if past < -0.5:
 7971          return "below"
 7972      if past <= bands["at"] + shift:
 7973          return "at"
 7974      if past <= bands["extended"] + shift:
 7975          return "extended"
 7976      if past <= bands["chase"] + shift:
 7977          return "chase"
 7978      return "wait"
```

### fz_status — lines 7981–8077

```python
 7981  def fz_status(r: dict, cohort: str | None, regime: str | None) -> dict:
 7982      """K2 · the ladder, first match wins — mirror of ui/js/card.js fzStatus."""
 7983      C = FZ_RULES
 7984      highs = list(r.get("_highs") or [])
 7985      lows = list(r.get("_lows") or [])
 7986      closes = list(r.get("_closes") or [])
 7987      n = min(len(closes), len(highs), len(lows))
 7988      px = r.get("px") if isinstance(r.get("px"), (int, float)) else (closes[-1] if n else None)
 7989      adr20 = r.get("adr20") if isinstance(r.get("adr20"), (int, float)) else None
 7990      pivot = r.get("planPivot") if isinstance(r.get("planPivot"), (int, float)) else None
 7991      stop = r.get("planStop") if isinstance(r.get("planStop"), (int, float)) else None
 7992      entry_state = r.get("_entryState")
 7993      # A close through the trigger with nothing un-crossed above it is not a
 7994      # breakout to buy. Same reading as ui/js/card.js fzBuyLevel.
 7995      if pivot is not None and isinstance(px, (int, float)) and px > pivot:
 7996          ep = r.get("epEvent") or {}
 7997          ipo = r.get("ipoBase") or {}
 7998          last_high = highs[-1] if (n and isinstance(highs[-1], (int, float))) else None
 7999          refs = [x for x in (ep.get("postBaseHigh"), ipo.get("ipoDayHigh"), last_high) if isinstance(x, (int, float)) and x > px]
 8000          rearm = f" Re-arm is above ₹{max(refs):.2f}." if refs else " Nothing un-crossed sits above the close."
 8001          return {"status": "Extended — wait", "tone": "caution",
 8002                  "why": "The close is already through the trigger." + rearm}
 8003      # 1 · Breakout today
 8004      if pivot is not None and n >= 2 and isinstance(px, (int, float)) and px > pivot \
 8005              and isinstance(closes[-2], (int, float)) and closes[-2] <= pivot:
 8006          return {"status": "Breakout today", "tone": "positive",
 8007                  "why": f"close ₹{px:.2f} above the pivot ₹{pivot:.2f} after yesterday's ₹{closes[-2]:.2f}"}
 8008      # 2 · Trigger tomorrow
 8009      if pivot is not None and isinstance(px, (int, float)) and adr20 and adr20 > 0:
 8010          past = ((px - pivot) / pivot * 100.0) / adr20
 8011          if C["triggerTomorrowAdr"][0] <= past <= C["triggerTomorrowAdr"][1]:
 8012              return {"status": "Trigger tomorrow", "tone": "accent",
 8013                      "why": f"{abs(past):.2f} ADR below the trigger ₹{pivot:.2f} — within half a normal day"}
 8014      # 3 · VCP
 8015      v = fz_vcp(highs, lows, adr20)
 8016      if v["vcp"]:
 8017          return {"status": "VCP", "tone": "accent", "why": v["why"]}
 8018      # 4 · Tightening
 8019      rmvR = r.get("rmv") if isinstance(r.get("rmv"), (int, float)) else None
 8020      rmvS = r.get("rmvS") if isinstance(r.get("rmvS"), list) else None
 8021      falling = 0
 8022      if rmvS:
 8023          tail = [x for x in rmvS if isinstance(x, (int, float))][-4:]
 8024          for i in range(1, len(tail)):
 8025              falling = falling + 1 if tail[i] < tail[i - 1] else 0
 8026      if rmvR is not None and rmvR <= C["tightenRmvMax"] and falling >= C["tightenFallSessions"]:
 8027          return {"status": "Tightening", "tone": "accent",
 8028                  "why": f"RMV {int(rmvR)} today and the 5-bar average has fallen {falling} sessions"}
 8029      # 5 · Coiling
 8030      ema20 = _fz_ema_last(closes, 20)
 8031      if r.get("sqzOn") is True and ema20 is not None and isinstance(px, (int, float)) and px > ema20:
 8032          return {"status": "Coiling", "tone": "caution",
 8033                  "why": f"squeeze on, price ₹{px:.2f} above the 20 EMA ₹{ema20:.2f}"}
 8034      # 6 · Potential delayed EP
 8035      ep = r.get("epEvent")
 8036      if cohort == "Delayed EP" and ep:
 8037          refs = [x for x in (ep.get("edHigh"), ep.get("postBaseHigh")) if isinstance(x, (int, float))]
 8038          if refs and isinstance(px, (int, float)):
 8039              ref = max(refs)
 8040              dist = (px - ref) / ref * 100.0
 8041              if C["epNearPct"][0] <= dist <= C["epNearPct"][1]:
 8042                  return {"status": "Potential delayed EP", "tone": "accent",
 8043                          "why": f"price {dist:+.1f}% from the post-EP reference ₹{ref:.2f} (earnings-day high ₹{ep.get('edHigh'):.2f})"}
 8044      # 7 · Potential IPO base breakout
 8045      b = r.get("ipoBase")
 8046      if cohort == "Young IPO" and b and b.get("measured"):
 8047          ipo = b
 8048          if ipo.get("admitted") and ipo.get("pivot") is not None and not ipo.get("vRecovery"):
 8049              dist_adr = ((ipo["pivot"] - px) / ipo["pivot"] * 100.0) / adr20 if (adr20 and adr20 > 0 and isinstance(px, (int, float))) else None
 8050              if dist_adr is not None and -1e-9 <= dist_adr <= C["ipoNearAdr"]:
 8051                  return {"status": "Potential IPO base breakout", "tone": "accent",
 8052                          "why": f"{ipo['type']}, {ipo['depth']}% deep, {ipo['duration']} sessions · pivot: {ipo['pivotKind']} ₹{ipo['pivot']:.2f}"}
 8053      # 8 · Pulling back (orderly)
 8054      if n >= 4 and ema20 is not None:
 8055          down, wide, below = 0, False, False
 8056          for k in range(1, 4):
 8057              i = n - k
 8058              if isinstance(closes[i], (int, float)) and isinstance(closes[i - 1], (int, float)) and closes[i] < closes[i - 1]:
 8059                  down += 1
 8060              else:
 8061                  break
 8062              rv = rmvS[i] if (rmvS and i < len(rmvS) and isinstance(rmvS[i], (int, float))) else rmvR
 8063              if isinstance(rv, (int, float)) and rv > C["pullbackRmvMax"]:
 8064                  wide = True
 8065              if isinstance(closes[i], (int, float)) and closes[i] < ema20:
 8066                  below = True
 8067          if down >= C["pullbackDownCloses"] and not wide and not below:
 8068              return {"status": "Pulling back (orderly)", "tone": "ink-2",
 8069                      "why": f"{down} down closes, none wider than RMV {C['pullbackRmvMax']}, none below the 20 EMA ₹{ema20:.2f}"}
 8070      # 9 · Extended — wait
 8071      if entry_state == "chase":
 8072          return {"status": "Extended — wait", "tone": "caution", "why": "past the chase band"}
 8073      # 10 · Failed — drops tomorrow
 8074      if stop is not None and isinstance(px, (int, float)) and px < stop:
 8075          return {"status": "Failed — drops tomorrow", "tone": "negative",
 8076                  "why": f"close ₹{px:.2f} below the plan stop ₹{stop:.2f}"}
 8077      return {"status": "Watching", "tone": "ink-2", "why": "no rule of the ladder fires tonight"}
```

### fz_common_gates — lines 8127–8145

```python
 8127  def fz_common_gates(r: dict) -> tuple[bool, str]:
 8128      """The common gates every cohort shares (K1)."""
 8129      adtv = r.get("adtvCr")
 8130      if not isinstance(adtv, (int, float)) or adtv < FZ_RULES["minAdtvCr"]:
 8131          return False, f"ADTV {'—' if not isinstance(adtv, (int, float)) else f'₹{adtv:.1f}Cr'} under the ₹{FZ_RULES['minAdtvCr']}Cr gate"
 8132      if r.get("isT2T") is True:
 8133          return False, "T2T (trade-to-trade) — cannot exit intraday"
 8134      if r.get("circuit") == "UC_RISK":
 8135          return False, "locked circuit — the day's volume is not comparable"
 8136      pivot, stop = r.get("planPivot"), r.get("planStop")
 8137      if not isinstance(pivot, (int, float)) or not isinstance(stop, (int, float)) or not (stop < pivot):
 8138          return False, "no plan (no pivot/stop in this row)"
 8139      if r.get("_stopBand") == "refuse":
 8140          return False, "plan refused by the stop bands"
 8141      if r.get("_stopBand") == "wide":
 8142          return False, "stop is wider than a normal day — too wide for the five-name zone"
 8143      if r.get("_entryState") == "wait":
 8144          return False, "price is past the chase band — entry state wait"
 8145      return True, ""
```


## unidesk/momentum/features/activity.py

[Source](../../unidesk/momentum/features/activity.py)

### _avg_trade_qty — lines 34–38

```python
   34  def _avg_trade_qty(volume: float, num_trades: float) -> Optional[float]:
   35      """Shares per trade. Missing/zero denominator -> None."""
   36      if volume <= 0 or num_trades <= 0:
   37          return None
   38      return volume / num_trades
```

### _q_ratio — lines 41–49

```python
   41  def _q_ratio(today_avg: float, prior_avg_qtys: Sequence[float]) -> Optional[float]:
   42      """Today's avg trade qty vs mean of prior 20 sessions (exclusive)."""
   43      if len(prior_avg_qtys) < WARMUP_PRIOR:
   44          return None
   45      window = list(prior_avg_qtys[-WARMUP_PRIOR:])
   46      mean = sum(window) / len(window)
   47      if mean <= 0 or today_avg <= 0:
   48          return None
   49      return today_avg / mean
```

### _d_ratio — lines 52–60

```python
   52  def _d_ratio(today_delivery: float, prior_delivery: Sequence[float]) -> Optional[float]:
   53      """Today's delivery% vs mean of prior 19 sessions (exclusive)."""
   54      if len(prior_delivery) < DELIVERY_PRIOR:
   55          return None
   56      window = list(prior_delivery[-DELIVERY_PRIOR:])
   57      mean = sum(window) / len(window)
   58      if mean <= 0 or today_delivery <= 0:
   59          return None
   60      return today_delivery / mean
```

### _raw_score — lines 63–70

```python
   63  def _raw_score(q_ratio: float, d_ratio: float) -> float:
   64      """Unrounded activity score."""
   65      return (
   66          Q_COEFFICIENT * q_ratio
   67          + D_COEFFICIENT * d_ratio
   68          + INTERACTION_COEFFICIENT * ((q_ratio * d_ratio) ** INTERACTION_EXPONENT)
   69          + INTERCEPT
   70      )
```

### activity_score — lines 73–125

```python
   73  def activity_score(
   74      *,
   75      volume: float,
   76      num_trades: float,
   77      delivery_pct: float,
   78      prior_volumes: Sequence[float],
   79      prior_num_trades: Sequence[float],
   80      prior_delivery_pcts: Sequence[float],
   81  ) -> Optional[dict]:
   82      """Compute Reactor Scale activity score for one symbol-date.
   83  
   84      Returns a dict with the score components, or None when any input is
   85      missing (warm-up, zero denominator, etc.) — never a fabricated value.
   86  
   87      ``prior_volumes``/``prior_num_trades``/``prior_delivery_pcts`` must be
   88      the chronological series of bars BEFORE the current session (strictly
   89      past). The function requires at least 20 prior sessions for q_ratio and
   90      19 for d_ratio.
   91      """
   92      today_avg = _avg_trade_qty(require_float(volume, "volume"),
   93                                  require_float(num_trades, "num_trades"))
   94      if today_avg is None:
   95          return None
   96  
   97      prior_avg_qtys = []
   98      for v, n in zip(prior_volumes, prior_num_trades):
   99          a = _avg_trade_qty(require_float(v, "prior_volume"),
  100                             require_float(n, "prior_num_trades"))
  101          if a is not None:
  102              prior_avg_qtys.append(a)
  103      if len(prior_avg_qtys) < WARMUP_PRIOR:
  104          return None
  105  
  106      q = _q_ratio(today_avg, prior_avg_qtys)
  107      if q is None:
  108          return None
  109  
  110      today_deliv = require_float(delivery_pct, "delivery_pct")
  111      if today_deliv <= 0:
  112          return None
  113      clean_prior_delivery = [require_float(d, "prior_delivery_pct") for d in prior_delivery_pcts
  114                             if d is not None]
  115      d = _d_ratio(today_deliv, clean_prior_delivery)
  116      if d is None:
  117          return None
  118  
  119      raw = _raw_score(q, d)
  120      return {
  121          "activity_score": round(raw, 2),
  122          "q_ratio": round(q, 6),
  123          "d_ratio": round(d, 6),
  124          "avg_trade_qty": round(today_avg, 4),
  125      }
```


## unidesk/momentum/features/adr_atr.py

[Source](../../unidesk/momentum/features/adr_atr.py)

### adr — lines 29–43

```python
   29  def adr(highs: Sequence[float], lows: Sequence[float], span: int = 20) -> list:
   30      h = _series(highs, "highs")
   31      l = _series(lows, "lows")
   32      if len(h) != len(l):
   33          raise ContractError("highs and lows must have equal length")
   34      out: list = []
   35      for i in range(len(h)):
   36          if i < span:
   37              out.append(None)
   38              continue
   39          window = [(h[j] - l[j]) for j in range(i - span, i)]
   40          if any(r < 0 for r in window):
   41              raise ContractError("negative daily range in input data")
   42          out.append(sum(window) / span)
   43      return out
```

### true_ranges — lines 46–57

```python
   46  def true_ranges(highs: Sequence[float], lows: Sequence[float], closes: Sequence[float]) -> list:
   47      """TR[i] for i >= 1 (needs the prior close): max(h-l, |h-pc|, |l-pc|).
   48      Index 0 is None (no prior close exists — never invented)."""
   49      h = _series(highs, "highs")
   50      l = _series(lows, "lows")
   51      c = _series(closes, "closes")
   52      if not (len(h) == len(l) == len(c)):
   53          raise ContractError("highs, lows, closes must have equal length")
   54      out: list = [None]
   55      for i in range(1, len(h)):
   56          out.append(max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])))
   57      return out
```

### atr — lines 60–74

```python
   60  def atr(highs: Sequence[float], lows: Sequence[float], closes: Sequence[float], span: int = 14) -> list:
   61      if span < 1:
   62          raise ContractError("span must be >= 1")
   63      trs = true_ranges(highs, lows, closes)
   64      n = len(trs)
   65      out: list = [None] * n
   66      if n <= span:
   67          return out
   68      seed = sum(trs[1:span + 1]) / span
   69      out[span] = seed
   70      prev = seed
   71      for i in range(span + 1, n):
   72          prev = (prev * (span - 1) + trs[i]) / span
   73          out[i] = prev
   74      return out
```

### atr_pct — lines 77–87

```python
   77  def atr_pct(atr_series: Sequence[Optional[float]], closes: Sequence[float]) -> list:
   78      c = _series(closes, "closes")
   79      if len(atr_series) != len(c):
   80          raise ContractError("atr_series and closes must have equal length")
   81      out: list = []
   82      for a, close in zip(atr_series, c):
   83          if a is None or close == 0:
   84              out.append(None)
   85          else:
   86              out.append(a / close * 100.0)
   87      return out
```

### today_move_adr — lines 90–100

```python
   90  def today_move_adr(closes: Sequence[float], adr_series: Sequence[Optional[float]]) -> list:
   91      c = _series(closes, "closes")
   92      if len(c) != len(adr_series):
   93          raise ContractError("closes and adr_series must have equal length")
   94      out: list = []
   95      for i in range(len(c)):
   96          if i < 1 or adr_series[i] is None or adr_series[i] == 0:
   97              out.append(None)
   98              continue
   99          out.append((c[i] - c[i - 1]) / adr_series[i])
  100      return out
```


## unidesk/momentum/features/rs.py

[Source](../../unidesk/momentum/features/rs.py)

### window_return — lines 28–42

```python
   28  def window_return(closes: Sequence[float], n: int) -> list:
   29      if n < 1:
   30          raise ContractError("n must be >= 1")
   31      out: list = []
   32      for i, close in enumerate(closes):
   33          close = require_float(close, f"closes[{i}]")
   34          if i < n:
   35              out.append(None)
   36              continue
   37          base = closes[i - n]
   38          base = require_float(base, f"closes[{i - n}]")
   39          if base <= 0:
   40              raise ContractError(f"close[{i-n}] must be positive for a return")
   41          out.append((close / base - 1.0) * 100.0)
   42      return out
```

### rs_excess — lines 45–50

```python
   45  def rs_excess(stock_return: Optional[float], benchmark_return: Optional[float]) -> Optional[float]:
   46      """Arithmetic excess return in percentage points. None if either side is
   47      missing — never zero-by-default."""
   48      if stock_return is None or benchmark_return is None:
   49          return None
   50      return require_float(stock_return, "stock_return") - require_float(benchmark_return, "benchmark_return")
```

### percentile_rank — lines 53–60

```python
   53  def percentile_rank(values: Sequence[float], v: float) -> float:
   54      """0..100 mid-rank percentile of ``v`` within ``values`` (inclusive of v)."""
   55      if not values:
   56          raise ContractError("percentile_rank needs a non-empty universe")
   57      vals = [require_float(x, "values[]") for x in values]
   58      below = sum(1 for x in vals if x < v)
   59      equal = sum(1 for x in vals if x == v)
   60      return (below + 0.5 * equal) / len(vals) * 100.0
```

### RSResult — lines 64–76

```python
   64  class RSResult:
   65      symbol: str
   66      window: int
   67      stock_return: Optional[float]
   68      benchmark_return: Optional[float]
   69      rs_market: Optional[float]
   70      rs_sector: Optional[float]
   71      sector_vs_market: Optional[float]
   72      rs_rank: Optional[float]           # percentile within the full universe
   73      peer_rank: Optional[float]         # percentile within the sector peers
   74      peer_count: int = 0
   75      sector_count: int = 0
   76      reasons: tuple = field(default_factory=tuple)
```

### rs_snapshot — lines 79–141

```python
   79  def rs_snapshot(
   80      symbol: str,
   81      window_returns: Mapping[str, Optional[float]],
   82      sector_of: Mapping[str, str],
   83      benchmark: str,
   84  ) -> RSResult:
   85      """One symbol's RS context at one instant.
   86  
   87      ``window_returns`` maps EVERY point-in-time universe member to its window
   88      return (None where the member has no qualifying history). ``sector_of``
   89      maps members to sector names; the stock's own membership must exist or
   90      sector/peer comparisons become None with reason ``NO_SECTOR_MEMBERSHIP``.
   91      """
   92      symbol = require_str(symbol, "symbol")
   93      if symbol not in window_returns:
   94          raise ContractError(f"{symbol} missing from the point-in-time universe")
   95      if benchmark not in window_returns:
   96          raise ContractError(f"benchmark {benchmark} missing from the universe")
   97  
   98      stock_return = window_returns[symbol]
   99      bench_return = window_returns[benchmark]
  100      rs_market = rs_excess(stock_return, bench_return)
  101  
  102      reasons = []
  103      sector = sector_of.get(symbol)
  104      rs_sector = sector_vs_market = peer_rank = None
  105      peer_returns: list = []
  106      sector_count = 0
  107      if sector is None:
  108          reasons.append("NO_SECTOR_MEMBERSHIP")
  109      else:
  110          peers = [s for s, sec in sector_of.items() if sec == sector and s in window_returns]
  111          sector_count = len(peers)
  112          sector_returns = [window_returns[s] for s in peers if window_returns[s] is not None]
  113          if sector_return_mean := _mean(sector_returns):
  114              sector_vs_market = rs_excess(sector_return_mean, bench_return)
  115              rs_sector = rs_excess(stock_return, sector_return_mean)
  116          else:
  117              reasons.append("NO_SECTOR_RETURNS")
  118          peer_returns = [window_returns[s] for s in peers
  119                          if s != symbol and window_returns[s] is not None]
  120          if len(peer_returns) >= 1 and stock_return is not None:
  121              peer_rank = percentile_rank(peer_returns + [stock_return], stock_return)
  122          else:
  123              reasons.append("NO_PEER_RETURNS")
  124  
  125      universe_returns = [v for v in window_returns.values() if v is not None]
  126      rs_rank = percentile_rank(universe_returns, stock_return) if stock_return is not None else None
  127  
  128      return RSResult(
  129          symbol=symbol,
  130          window=0,  # informational: caller owns the window length
  131          stock_return=stock_return,
  132          benchmark_return=bench_return,
  133          rs_market=rs_market,
  134          rs_sector=rs_sector,
  135          sector_vs_market=sector_vs_market,
  136          rs_rank=rs_rank,
  137          peer_rank=peer_rank,
  138          peer_count=len(peer_returns),
  139          sector_count=sector_count,
  140          reasons=tuple(reasons),
  141      )
```

### _mean — lines 144–145

```python
  144  def _mean(values: Sequence[float]) -> Optional[float]:
  145      return sum(values) / len(values) if values else None
```


## unidesk/momentum/regime_v2.py

[Source](../../unidesk/momentum/regime_v2.py)

### classify_substate — lines 76–134

```python
   76  def classify_substate(*, regime: str, slope: float | None, nhnl: float | None,
   77                        volume_ratio: float | None, sessions_since_flip: int,
   78                        last_flip_to: str | None) -> tuple[str, bool]:
   79      """Substate for one session, given the session's (already-hysteresised)
   80      regime and the same optional inputs the regime rule consumed.
   81  
   82      Returns (substate, degraded). A None input degrades the specific
   83      substate call but never blocks one: the fallback is the regime's plain
   84      first substate (BULL_EXPANSION / CHOP_BALANCED / BEAR_TREND) and the
   85      caller sees ``degraded=True``. Order of tests matters and is part of the
   86      frozen definition.
   87      """
   88      t = SUBSTATE_THRESHOLDS
   89      if sessions_since_flip < t["transition_window"] and last_flip_to is not None:
   90          if last_flip_to == "BULL":
   91              return "RECOVERY", False
   92          if last_flip_to == "BEAR":
   93              return "DETERIORATION", False
   94  
   95      def sharp_down() -> bool:
   96          return slope is not None and slope <= t["slope_sharp"]
   97  
   98      def volume_high() -> bool:
   99          return volume_ratio is not None and volume_ratio >= t["volume_spike"]
  100  
  101      if regime == "BULL":
  102          # slope_falling belongs to the frozen regime family; substates reuse it
  103          # rather than defining a second pullback threshold.
  104          if slope is not None and slope <= REGIME_V2_THRESHOLDS["slope_falling"]:
  105              return "BULL_PULLBACK", False
  106          if slope is None or nhnl is None:
  107              return "BULL_LATE", True       # cannot separate expansion from late
  108          if slope >= REGIME_V2_THRESHOLDS["slope_rising"] and nhnl >= REGIME_V2_THRESHOLDS["nhnl_confirm"]:
  109              return "BULL_EXPANSION", False
  110          return "BULL_LATE", False          # flat breadth, fading or mixed
  111  
  112      if regime == "BEAR":
  113          if sharp_down() and volume_high():
  114              return "BEAR_PANIC", False
  115          if slope is not None and slope >= REGIME_V2_THRESHOLDS["slope_rising"]:
  116              return "BEAR_RALLY", False
  117          if slope is None or nhnl is None:
  118              return "BEAR_TREND", True
  119          if (nhnl > -REGIME_V2_THRESHOLDS["nhnl_confirm"]
  120                  and slope > t["slope_sharp"]):
  121              return "BEAR_LATE_BASEBUILD", False
  122          return "BEAR_TREND", False
  123  
  124      # CHOP
  125      if sharp_down() and volume_high():
  126          return "CHOP_WASHOUT", False
  127      if nhnl is not None and nhnl <= -REGIME_V2_THRESHOLDS["nhnl_confirm"]:
  128          return "CHOP_DISTRIBUTIVE", False
  129      if nhnl is None:
  130          return "CHOP_BALANCED", True
  131      if (nhnl >= REGIME_V2_THRESHOLDS["nhnl_confirm"]
  132              or (slope is not None and slope >= REGIME_V2_THRESHOLDS["slope_rising"])):
  133          return "CHOP_BULLISH", False
  134      return "CHOP_BALANCED", False
```

### RegimeRowV2 — lines 138–147

```python
  138  class RegimeRowV2:
  139      session: date
  140      regime: str                # BULL / BEAR / CHOP
  141      substate: str              # spec §5 taxonomy; TRANSITION states land here
  142      breadth: float
  143      source: str                # which inputs participated, e.g. "breadth+slope+nhnl"
  144      rule_version: str          # REGIME_V2_VERSION
  145      substate_version: str      # SUBSTATE_VERSION
  146      degraded: bool             # True when any expected input was missing
  147      pending_days: int          # hysteresis counter toward a flip
```

### RegimeClassifierV2 — lines 150–272

```python
  150  class RegimeClassifierV2:
  151      """Deterministic multi-input regime with the v1 hysteresis machinery.
  152  
  153      Input contract: ``breadth`` is required (0..1). ``slope``, ``nhnl`` and
  154      ``volume_ratio`` are optional floats; ``midcap_above_sma50`` is an
  155      optional bool. A None input skips its rule for that session and marks the
  156      row degraded — it never silently passes the rule.
  157      """
  158  
  159      def __init__(self, thresholds: dict | None = None) -> None:
  160          t = thresholds or REGIME_V2_THRESHOLDS
  161          if t != REGIME_V2_THRESHOLDS:
  162              # Any override changes the rule version — there is no silent
  163              # variant of this classifier.
  164              raise ContractError(
  165                  "RegimeClassifierV2 is frozen; override attempt must go through "
  166                  "a new REGIME_V2_THRESHOLDS constant, not constructor args"
  167              )
  168          self.t = t
  169          self.current = "CHOP"
  170          self._pending: str | None = None
  171          self._pending_days = 0
  172          self._started = False
  173          self._sessions_since_flip: int | None = None   # None until first flip
  174          self._last_flip_to: str | None = None
  175  
  176      def _raw(self, *, breadth, slope, nhnl, volume_ratio, midcap_above_sma50):
  177          parts = ["breadth"]
  178          degraded = False
  179          if breadth >= self.t["bull_breadth"]:
  180              side, base = "BULL", "BULL"
  181          elif breadth <= self.t["bear_breadth"]:
  182              side, base = "BEAR", "BEAR"
  183          else:
  184              return "CHOP", parts, False
  185  
  186          # Slope confirmation (optional): the side must not be contradicted.
  187          if slope is None:
  188              degraded = True
  189          else:
  190              parts.append("slope")
  191              if base == "BULL" and slope < self.t["slope_rising"]:
  192                  return "CHOP", parts, degraded
  193              if base == "BEAR" and slope > self.t["slope_falling"]:
  194                  return "CHOP", parts, degraded
  195  
  196          # NH-NL confirmation (optional): must not contradict the side.
  197          if nhnl is None:
  198              degraded = True
  199          else:
  200              parts.append("nhnl")
  201              if base == "BULL" and nhnl < -self.t["nhnl_confirm"]:
  202                  return "CHOP", parts, degraded
  203              if base == "BEAR" and nhnl > self.t["nhnl_confirm"]:
  204                  return "CHOP", parts, degraded
  205  
  206          # Volume confirmation (optional): expansion needs participation;
  207          # contraction through heavy volume is a VALID bear signal, so volume
  208          # only ever vetoes BULL.
  209          if volume_ratio is None:
  210              degraded = True
  211          else:
  212              parts.append("volume")
  213              if base == "BULL" and volume_ratio < self.t["volume_confirm"]:
  214                  return "CHOP", parts, degraded
  215  
  216          # Midcap veto (spec §2, wired in v1): a BULL/BEAR call that disagrees
  217          # with the midcap index is forced to CHOP.
  218          if midcap_above_sma50 is None:
  219              degraded = True
  220          else:
  221              parts.append("midcap150")
  222              if base == "BULL" and not midcap_above_sma50:
  223                  return "CHOP", parts, degraded
  224              if base == "BEAR" and midcap_above_sma50:
  225                  return "CHOP", parts, degraded
  226  
  227          return base, parts, degraded
  228  
  229      def update(self, session: date, breadth: float, *, slope: float | None = None,
  230                 nhnl: float | None = None, volume_ratio: float | None = None,
  231                 midcap_above_sma50: bool | None = None) -> RegimeRowV2:
  232          if not 0.0 <= breadth <= 1.0:
  233              raise ContractError(f"breadth must be a 0..1 fraction, got {breadth}")
  234          raw, parts, degraded = self._raw(
  235              breadth=breadth, slope=slope, nhnl=nhnl,
  236              volume_ratio=volume_ratio, midcap_above_sma50=midcap_above_sma50,
  237          )
  238          if not self._started:
  239              self._started = True
  240              self.current = raw
  241              sub, sub_deg = classify_substate(
  242                  regime=self.current, slope=slope, nhnl=nhnl,
  243                  volume_ratio=volume_ratio, sessions_since_flip=10**9,
  244                  last_flip_to=None)
  245              return RegimeRowV2(session, self.current, sub, breadth,
  246                                 "+".join(parts), REGIME_V2_VERSION,
  247                                 SUBSTATE_VERSION, degraded or sub_deg, 0)
  248  
  249          if raw == self.current:
  250              self._pending, self._pending_days = None, 0
  251          else:
  252              if self._pending == raw:
  253                  self._pending_days += 1
  254              else:
  255                  self._pending, self._pending_days = raw, 1
  256              if self._pending_days >= self.t["hysteresis_days"]:
  257                  self.current = raw
  258                  self._pending, self._pending_days = None, 0
  259                  self._sessions_since_flip = 0
  260                  self._last_flip_to = raw
  261          if self._sessions_since_flip is not None:
  262              self._sessions_since_flip += 1
  263          sub, sub_deg = classify_substate(
  264              regime=self.current, slope=slope, nhnl=nhnl,
  265              volume_ratio=volume_ratio,
  266              sessions_since_flip=(self._sessions_since_flip
  267                                   if self._sessions_since_flip is not None else 10**9),
  268              last_flip_to=self._last_flip_to)
  269          return RegimeRowV2(session, self.current, sub, breadth,
  270                             "+".join(parts), REGIME_V2_VERSION,
  271                             SUBSTATE_VERSION, degraded or sub_deg,
  272                             self._pending_days or 0)
```

