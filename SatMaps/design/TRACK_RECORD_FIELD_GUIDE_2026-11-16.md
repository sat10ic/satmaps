# Track record payload: field guide, 16 Nov 2026

File: `web/public/data/track_record.json`, built by `web/tools/build_track_record.py` (test: `web/tools/test_build_track_record.py`). A record of saved calls, not a backtest. All percentages are of the fill price after the 0.40% round-trip cost unless a field says otherwise.

## `_meta`

- `latest_price_session`, `first_price_session`, `price_sessions`: the span of NSE daily files the scores use.
- `sessions_after_30_oct`, `no_session_on`, `muhurat_session`: the sessions that matter for these calls; 10 Nov has no session in the store.
- `sources.S1`, `sources.S2`: where the two kinds of saved call come from and why each counts as written before its outcome.
- `provenance_groups`: the two save-time evidence groups and their evidence. "git shows it was saved before the session" (all 9 Nov calls: the snapshot commit and the Muhurat-plans commit, both pushed to GitHub on 8 Nov evening); "saved before the session per its own file stamp only (git cannot show it)" (the 2 and 5 Nov frozen calls: those sessions had traded before the repository's first commit). Never add the two groups into one headline number.
- `recent_calls_rule`: how the recent-calls list is chosen (below).
- `uniform_rule`: the one scoring rule applied to every call, in plain words.
- `stated_rule`: the lane's own scorer, kept beside the uniform one (audit JSON only).
- `what_this_is_not`: five plain caveats (only three call days; stamp-only save times for 2 and 5 Nov; most calls marked, not closed); show them on the screen.
- `normal_day`, `bootstrap`, `min_n`, `constants`: definitions and the numbers behind them; under `min_n` calls a block says "too few to judge".

## `counts`

- `calls_total`, `calls_with_plan`: all saved rows, and those with an entry and stop.
- `by_status`: CLOSED, OPEN (marked at the latest close), NOT_FILLED, WAITING (order still working), VOID (corporate action or missing bars), NO_PLAN.
- `by_source`: S1 frozen lane calls, S2 plans written on the Muhurat evening.
- `by_provenance`: calls with a plan in each save-time evidence group. `closed_under_lane_rule`: calls the lane's own rule has closed (a full window). `marked_at_latest_close`: calls still running, valued at the latest close. Show these two apart.

## `recent_calls[]` (the latest three call sessions, most recent first, up to 20 each)

For 9 Nov, a session with both kinds of call, 10 frozen lane calls and 10 Muhurat-evening plans; inside a kind, the tool's attention rank where it has one (the plans), else a fixed spread ordered by a hash of the call id (neither the best nor the worst).


- `id`, `symbol`, `lane`, `setup`, `teacher`: which call this is and which lane or teacher made it.
- `provenance.source / file / builder / rule_id`: the file it was read from, the program that wrote it, the lane and version.
- `provenance.data_date`: the last session the call could see. `made_at`: when it was written. `first_session`: the session it was for.
- `provenance.group`: its save-time evidence group (see `_meta.provenance_groups`).
- `plan.entry_rule`: how the entry fills, in words (28 Muhurat plans are buy limits at a pivot, "valid 3 sessions"; they fill on a trade-through at the entry or a lower open). `plan.entry`, `plan.stop`: the stated prices. `plan.target`: +1R for X5 lanes, else null.
- `plan.exit`: the exit in words. `plan.horizon_sessions`, `plan.expiry`: how long the plan stays live.
- `fill.status`: same values as `status`. `fill.price`, `fill.date`: the realistic fill. `fill.gap_pct`, `fill.gap_normal_days`: how far above the stated entry it filled (below it for a limit).
- `status`: where the call stands today.
- `result.pct_of_entry`: gain or loss in % of the fill. `result.per_rupee_risked`: the same in units of the fill-to-stop distance.
- `result.basis`: "closed" or "marked at the latest close". `result.exit`, `result.exit_date`: how and when it ended (or the mark date). `result.risk_per_share`: fill minus stop, in rupees.
- `same_day_average_stock.pick_pct`: the stock bought at the call's open and held `sessions` sessions. `average_stock_pct`: the average liquid stock bought and held the same way. `same_volatility_pct`: the same for stocks of a similar normal day.
- `liquid_age`: evenings the stock had been in the liquid list before the data date.
- `flags.special_session`, `stale_data`, `never_filled`, `both_in_bar`, `newly_liquid`: yes/no markers for the six weakness families.
- `notes`: the same markers as plain sentences, with dates.

## `summary` blocks and the drawing for each

| Block | Fields | Drawing |
|---|---|---|
| `data` | `series[]` (group, calls, share_pct, excess_mean, lo90, hi90), `window_includes_muhurat` | three horizontal bars of call counts by data kind, each with a dot-and-whisker for its excess against the average stock |
| `selection` | `by_session[]` (pick_mean, avg_stock, excess_mean), `excess_hist`, `vs_average_stock`, `vs_same_volatility`, `beat_average_share` | paired bars per session (pick against average stock); a histogram of excess with zero marked |
| `entry` | `gap_nd_hist`, `gap_nd`, `filled_after_gap_one_nd`, `never_filled`, `prior20_hist`, `liquid_age_hist`, `newly_liquid` | entry gap as a dot plot (one dot per call, normal days above the entry) or its histogram; prior move and liquid age as small histograms with the 20% and 20-evening lines |
| `fill` | `both_in_bar`, `gap_through_stop_at_open` | one stacked bar: decided calls, the share with stop and target in one bar highlighted |
| `follow_through` | `mfe_hist`, `mae_hist`, `best_gain_nd`, `worst_loss_nd`, `never_worked`, `sessions_seen_hist` | mirrored histogram: best gain up, worst loss down, in normal days; a note of how many sessions each call has had |
| `exit` | `paired[]` (stated, wide trail, hold), `by_horizon[]`, `n`, `judge` | paired bars on the same calls, one group per horizon; grey out horizons with fewer than 30 calls |

The recent-calls list suits a call timeline: one row per call on a date strip (data date, made, first session, fill, exit), with a result bar in % of entry beside it and the average-stock result as a tick on the same bar.

Every share block carries `n`, `k` or `clusters`; every mean carries `lo90` and `hi90` and `judge`. Show the count beside every number.
