# SatMaps setup-selection funnel: PRE-CHANGE BASELINE (control group)

Captured 2026-10-26T04:53:42+05:30. Read-only. Input: `design/data/baseline_20261026/setups.json` (frozen; sha256 `52cf136f6f967186...`, identical to live `web/public/data/setups.json` at capture, `web/data/setups.json` does not exist). Session **2026-10-16**, verdict **STAND ASIDE**, file written 2026-10-21T07:43:15+05:30. Full detail, per-stock rows and every line ref: `funnel_baseline_2026-10-26.json`. Code analysed is the uncommitted working tree.

## Cross-tab: setup tag (owner) x selection.status, all 911 rows
| Setup tag (owner) | Rows | READY | WATCH | UNKNOWN | REJECTED | readyRaw | readyRaw->quality OK | readyRaw->READY | almostRaw |
|---|---|---|---|---|---|---|---|---|---|
| IPO_BREAKOUT | 3 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 |
| IPO_SETUP | 13 | 0 | 0 | 2 | 11 | 0 | 0 | 0 | 0 |
| HVC_RECLAIM | 181 | 0 | 1 | 12 | 168 | 14 | 0 | 0 | 5 |
| MA_RECLAIM | 38 | 0 | 0 | 3 | 35 | 13 | 0 | 0 | 2 |
| BASE_ON_BASE | 274 | 0 | 12 | 11 | 251 | 11 | 1 | 0 | 64 |
| MA_PULLBACK | 102 | 0 | 1 | 2 | 99 | 18 | 0 | 0 | 9 |
| SQUEEZE | 5 | 0 | 0 | 1 | 4 | 0 | 0 | 0 | 3 |
| FLAT_BASE_CHEAT | 8 | 0 | 0 | 0 | 8 | 1 | 0 | 0 | 3 |
| AVWAP_PP | 25 | 0 | 0 | 1 | 24 | 7 | 0 | 0 | 5 |
| UNDERCUT_RALLY | 203 | 0 | 0 | 11 | 192 | 13 | 0 | 0 | 8 |
| EP_AHEAD | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| UNVERIFIED | 8 | 0 | 0 | 0 | 8 | 2 | 0 | 0 | 1 |
| (none: signal-only, no plan) | 50 | 0 | 0 | 4 | 46 | 0 | 0 | 0 | 0 |
| **Total** | 911 | 0 | 14 | 47 | 850 | 79 | 1 | 0 | 100 |

Zero detections this session (cannot be measured): EP_EVENT, EP_DELAYED, HTF, D2_CONTINUATION, THREE_BAR_RESET, ACCUM_IN_BASE. THREE_BAR_RESET, REACTOR_SURGE (86 stocks carry it), ACCUM_IN_BASE are evidence tags and never own a plan (build_setups.py:74, :224); the 50 "(none)" rows are REACTOR_SURGE-only. `selection.eligible` is false for all 911. Fields `decision` / `sharedDecision` do not exist; the decision field is `selection.status`.

## Gate sequence (web/tools/focus_rank.py, evaluated for every row, no short-circuit)
| # | Gate | Rule | file:line |
|---|---|---|---|
| 0 | G0_source_current | sourceCurrent must be True | web/tools/focus_rank.py:94-95 |
| 1 | G1_adrmax | adrmax >= 6.0 (ADRMAX_FLOOR) | web/tools/focus_rank.py:7, web/tools/focus_rank.py:96-100, web/tools/focus_rank.py:99 |
| 2 | G2_path_efficiency | path ratio (net close move / sum abs close moves over last min(60,n-1) changes) >= 0.314 AND net positive; needs 20..60 changes else UNKNOWN | web/tools/focus_rank.py:8, web/tools/focus_rank.py:9, web/tools/focus_rank.py:10, web/tools/focus_rank.py:56-71, web/tools/focus_rank.py:101-112, web/tools/focus_rank.py:111 |
| 3 | G3_tight_close_run | consecutive trailing closes within tol=max(1.5%, 0.6*ADR) (window max 15) run >= 3 | web/tools/focus_rank.py:11, web/tools/focus_rank.py:12, web/tools/focus_rank.py:13, web/tools/focus_rank.py:14, web/tools/focus_rank.py:73-89, web/tools/focus_rank.py:79, web/tools/focus_rank.py:113-122, web/tools/focus_rank.py:121 |
| 4 | G4_volume_event_60d | >=1 volume event of type bullPP/HVY252/HVQ63 (HVE only with lifetimeCoverage, never set) in last 60 sessions | web/tools/focus_rank.py:123-126, web/tools/focus_rank.py:128-131, web/tools/focus_rank.py:132-133 |
| 5 | E1_execution_ready_status_light | status in OK=('Breakout today','Trigger tomorrow','Tightening','Forming') AND light=='READY' | web/tools/focus_rank.py:6, web/tools/focus_rank.py:159 |
| 6 | E2_reward_risk | rr finite and > 0 | web/tools/focus_rank.py:160-161 |
| 7 | E3_cushion_min_0.5 | cushion (price->stop in ADR units) >= 0.5 | web/tools/focus_rank.py:162-164 |
| 8 | E4_stop_max_1.5_adr | 0 < stopAdr <= 1.5 | web/tools/focus_rank.py:165-167 |

Verdict: REJECTED if any of G1-G4 fails; else UNKNOWN if any unknown; else QUALIFIED -> execution decides WATCH/READY (focus_rank.py:138, :168-170). Final sort: focus_rank.py:260-268, first key ADRMAX.

## readyRaw 79 -> ready 0: which gate killed each row
| Gate (code order) | readyRaw 79: fail/unk | cohort 179: fail/unk | all 911: fail/unk |
|---|---|---|---|
| G0_source_current | 0 | 1 | 48 |
| G1_adrmax | 14 | 21 | 92 |
| G2_path_efficiency | 76 | 170 | 868 |
| G3_tight_close_run | 50 | 123 | 541 |
| G4_volume_event_60d | 0 | 1 | 52 |
| E1_execution_ready_status_light | 0 | 100 | 822 |
| E2_reward_risk | 0 | 0 | 50 |
| E3_cushion_min_0.5 | 14 | 59 | 260 |
| E4_stop_max_1.5_adr | 27 | 108 | 514 |

| Step (code order) | Survivors | Eliminated here first |
|---|---|---|
| start | 79 |  |
| G0_source_current | 79 | 0 |
| G1_adrmax | 65 | 14 |
| G2_path_efficiency | 2 | 63 |
| G3_tight_close_run | 1 | 1 |
| G4_volume_event_60d | 1 | 0 |
| E1_execution_ready_status_light | 1 | 0 |
| E2_reward_risk | 1 | 0 |
| E3_cushion_min_0.5 | 1 | 0 |
| E4_stop_max_1.5_adr | 0 | 1 |

| Failed-gate combination (readyRaw) | Rows |
|---|---|
| G2_path_efficiency+G3_tight_close_run | 19 |
| G2_path_efficiency | 13 |
| G2_path_efficiency+G3_tight_close_run+E4_stop_max_1.5_adr | 13 |
| G1_adrmax+G2_path_efficiency+G3_tight_close_run+E4_stop_max_1.5_adr | 7 |
| G2_path_efficiency+G3_tight_close_run+E3_cushion_min_0.5 | 7 |
| G2_path_efficiency+E3_cushion_min_0.5 | 6 |
| G2_path_efficiency+E4_stop_max_1.5_adr | 5 |
| G1_adrmax+G2_path_efficiency | 3 |
| G1_adrmax+G2_path_efficiency+G3_tight_close_run | 2 |
| G1_adrmax+G3_tight_close_run | 1 |
| G3_tight_close_run+E4_stop_max_1.5_adr | 1 |
| E4_stop_max_1.5_adr | 1 |
| G1_adrmax+G2_path_efficiency+E3_cushion_min_0.5 | 1 |

Sole killer: {'G2_path_efficiency': 13, 'E4_stop_max_1.5_adr': 1}. First failing gate in code order: {'G2_path_efficiency': 63, 'G1_adrmax': 14, 'G3_tight_close_run': 1, 'E4_stop_max_1.5_adr': 1}.

## Reject / skip reasons, descending (rows, non-exclusive)
| Layer | Gate | Reason (numbers normalised) | Rows |
|---|---|---|---|
| selection-execution | E1_execution_ready_status_light | setup is not execution-ready | 822 |
| selection-fail | G2_path_efficiency | price path is not positive and sufficiently linear (efficiency N; floor N) | 820 |
| selection-execution | E4_stop_max_1.5_adr | planned stop exceeds N normal days or is unknown | 514 |
| selection-fail | G3_tight_close_run | current base has N consecutive tight closes; needs N | 493 |
| bucket-skip-why |  | not a leader | 447 |
| bucket-skip-why |  | thin | 421 |
| selection-execution | E3_cushion_min_0.5 | room to stop is below N normal days or unknown | 260 |
| bucket-skip-why |  | hard to sell | 121 |
| bucket-skip-why |  | already ran | 116 |
| selection-fail | G1_adrmax | ADRMAX N% is below N% | 92 |
| bucket-skip-why |  | stop too wide | 56 |
| selection-execution | E2_reward_risk | reward:risk is unavailable | 50 |
| bucket-signal |  | signal only | 50 |
| selection-unknown | G2_path_efficiency | path efficiency is unknown (N changes; needs at least N) | 48 |
| selection-unknown | G3_tight_close_run | current-base tightness is unavailable | 48 |
| selection-unknown | G0_source_current | current source session is missing or mismatched | 48 |
| selection-unknown | G4_volume_event_60d | historical participation volume coverage is unavailable | 48 |
| selection-fail | G4_volume_event_60d | no bullish pocket pivot, rolling N-session high, or rolling N-session high in the last N sessions | 4 |
| bucket-skip-why |  | far below trigger | 2 |
| bucket-skip-why |  | selling into rallies | 1 |

## `room` and posture
- `room` does NOT reach strict selection: `q` (build_setups.py:365-370) has no room key; focus_rank.py never reads it (only the word in the cushion string, :164). It reaches only the advisory softMargin layer (shared_selection.py:85-88, :116-125).
- Posture does NOT zero the list: focus_rank.py has no posture input; CAP is output-only; FCAP=5 (build_setups.py:300). SHIFT=-0.5 (build_setups.py:43, :165) narrows the `at` band upstream.
