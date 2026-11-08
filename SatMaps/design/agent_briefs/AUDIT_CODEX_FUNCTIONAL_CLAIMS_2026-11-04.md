# Audit: Codex functional claims, SatMaps, 2026-11-01 to 2026-11-04

Scope: read-only audit of claims against code, data and tests. No product file edited, no git writes, no .env read, no process stopped. Only write: this file. Verdicts are from my own reads and runs, not from the Codex reports.

Tests run (Python 3.14, `-p no:cacheprovider`, basetemp under `design/agent_briefs/_pyt_claims1104/`):
- Web set (16 files: test_pe_survival, test_teachers, _r2, _r3, _review_fixes, test_decisions, test_w3_snipes, test_build_setups_ipo, test_refresh_w2, test_ep_study, test_ipo_study, test_build_ipo_pe, test_positions_nightly_order, test_w6_positions, test_market_state, test_regime_asof): **420 passed, 2 warnings** (stale/unverified NSE holiday calendar for 2025/2027).
- `tools/testlab/polykit` + `design/test_build_graph.py`: **135 passed, 0 failed**. Graph file alone: 19 passed.
- Note: the first runs failed with 387/21 errors only because the basetemp parent directory did not exist. Re-run after `mkdir` was clean.

## 1. Ledger

Legend: VERIFIED = matched by my own check. FALSE = contradicted. PARTIAL = true with a material qualifier. UNVERIFIABLE = I could not check it with what is in the repo.

| Workstream | Claim | Verdict | Evidence |
|---|---|---|---|
| PE_REVIEW_FIXES | F1: RC_t <= 0 gives 0 shares | VERIFIED | `web/tools/pe_survival.py:205-206` (rc_scale returns 0), `:587-589` refuse('RC') when gated. Test `test_exhausted_risk_capital_cannot_size` in web run. Applies in production because `config/risk.json` sets `risk_profile: ULTRA_HIGH`. Legacy AGGRESSIVE branch (`pe_survival.py` size_entry, `if not gated:`) skips RC. |
| PE_REVIEW_FIXES | F2: theme cap uses real open book in snipes and build_setups | VERIFIED | `snipes.py:755` open_book, `:843` theme_check, `:890` book_allocate; `build_setups.py:735` theme_book, `:759`, `:766`, `:846` book_reset. `pe_survival.py:453-482` reads `positions.json` via `_open_positions`. Test `test_open_book_skips_later_entries_and_prices_stop_risk_honestly` passes. |
| PE_REVIEW_FIXES | F3: dispatcher rejects non-as-of artifacts | VERIFIED, qualified | `teachers/dispatcher.py:391-412`: artifacts whose `session` differs are set to None and listed in `inputs_mismatch`. Frames clipped to session at `:413-415`. The run does not fail; it degrades and records the mismatch. Test `test_historical_run_skips_artifacts_from_another_session` passes. |
| PE_REVIEW_FIXES | F4: gates become grades, no silent drops | PARTIAL | Universal checks graded: `teachers/grade.py:207` UNIVERSAL_CHECKS, `:228-232` HARD_VETOES = {}. Rows are kept (`dispatcher.py` fired[] append). **But** `dispatcher.py:214-216` (`if not applies and not shadow: continue`) still hard-suppresses any setup outside its intended router/phase state. That is an ungraded block. |
| PE_REVIEW_FIXES | F5: wrapped builder setups flagged provisional | VERIFIED | `teachers.json`: 196 rows, all `provisional: true`; 117 BUILDER, 79 PROVISIONAL, 0 MANUAL-with-provisional-false. UMANG_DEP_ARCH and UMANG_EP_ARCH `params_status: BUILDER`. Test `test_wrapped_builder_setups_are_provisional_and_never_calibrated_to_manual` passes. |
| PE_REVIEW_FIXES | F6: SK-089 candle check | VERIFIED, scoped | `grade.py` REJECTION_CANDLE (`_rejection_candle`, `:187-200`) and `candle_checks` (`:242`) apply only to SAKATA_SHAKEOUT_RECLAIM and SAKATA_FLUSH_RECLAIM. Failing candle moves SK-089 to rules_failed. Tests `test_sk089_*` pass. |
| PE_REVIEW_FIXES | F7: missing liquidity not counted as passed | VERIFIED | `grade.py:170-171` returns None when adtv_cr is None, which becomes `missing`, and `rules_missing` is excluded from passed evidence (`:257-258`). Test `test_missing_liquidity_is_never_counted_as_passed_or_cited` passes. |
| PE_REVIEW_FIXES | Sizing arithmetic: 254 shares; RC=0 gives 0; theme headroom Rs 1,000 | VERIFIED (arithmetic) | 150000x2% = 3000; (100-89.75)x1.15 = 11.7875; floor(3000/11.7875) = 254. Theme: 30000x10% - 1500 - 500 = 1000. Production function output not re-run by me. |
| PE_REVIEW_FIXES | Rebuilt counts: teachers 145 rows (MANAS 2, SAKATA 113, CHHIRAG 14, UMANG 16); decisions 560 rows, run_status OK, 10 sized | VERIFIED | `teachers.json` counts.fired_rows 145, by_teacher matches. `decisions.json` run_status OK, 560 rows, 10 with shares > 0. |
| PE_REVIEW_FIXES | Teacher rows are attention-only | VERIFIED | 145 teacher-lane rows: 0 actionable, 0 sized. |
| PE_REVIEW_FIXES | Engine lanes not sized or lit ACT | **FALSE / owner-rule conflict** | 10 non-teacher rows (EARNINGS_REACTION, PULLBACK_REACCUM, SETUP) have `actionable.value = true` and `sizing.shares` 3 to 53 at PILOT. Maturity: 8 EXPERIMENTAL, 2 HISTORICALLY_STUDIED. Config says experimental cells may be sized only inside the experiment sleeve, so sizing may be authorised. The "lit ACT" part is not authorised by any document I read. UI lighting not checked. |
| PE_TESTKIT | S5 exit-before-open chronology repaired | VERIFIED | `tools/testlab/polykit/survival.py:57-143`: per day, entries reserve capacity and read halving state before that day's exits are applied. Test passes in polykit run. |
| PE_TESTKIT | Ruin proxy 0.5454843193824369, indicator 0 for 30 x -1R | VERIFIED | Ran `survival.ruin_proxy(np.full(30,-1.0), survival=False)` = 0.0. 0.98^30 = 0.5454843193824369. |
| PE_TESTKIT | Historical caches disagree 194/802 sessions | VERIFIED | `design/data/polykit/`: pre_r5 and candidate share 802 dates; 9 router, 191 phase, 194 dates with either. Current cache equals pre_r5 on all 802 (0 diffs). All disagreements are UNKNOWN in one file against a known value in the other; known-vs-known router diffs = 0. |
| PE_TESTKIT | Test counts: 104 polykit (Terra), 96 baseline (parent) | VERIFIED, count drifted up | polykit + graph now 135 passed, 0 failed. Terra's 104 was before later edits. |
| PE_TESTKIT | Full S4/S5 acceptance not claimed; node BLOCKED | VERIFIED | Graph `PE_TESTKIT` BLOCKED, `PE_SPRINTS` BLOCKED. Reports say S4 IPO taxonomy unavailable and S5 is halving-only. |
| EP_HORIZON_LADDER | ep.json has D1/D3/D5/D10/D20 ladder with fillable entries | VERIFIED | `web/public/data/ep.json` `study.ladder.horizons` = D1, D3, D5, D10, D20, D60. 120 cells. Per-cell n_filled, unfilled_n, missing_fill_n, execution_evidence_missing_n present. |
| EP_HORIZON_LADDER | Router-state splits present | PARTIAL, effectively empty | Candidates by state: UNKNOWN_HISTORY 1,206; CHOPPY 3; EXPANDING 0; UNKNOWN_STATE 0 (total 1,209). `router_history.sessions = 1`. Splits exist in the schema but carry no information. |
| EP_HORIZON_LADDER | 705 price-pattern events; 166 EP / 144 Thrust / 395 Unknown | VERIFIED | `counts.events` 705; `counts.types` EP 166, Thrust 144, Unknown 395. |
| EP_HORIZON_LADDER | Recompute one event from raw bars (LTTS, EP, signal 2026-10-21) | VERIFIED on fill basis | Raw `data/bhavcopy`: gap 3830.7/3611.3 = +6.08% (bucket 6-8%). Fill 2026-10-22 open 3960.9. Horizon D5 = 2026-10-28 close 4088.1, so +3.21%. MFE to D5 +5.78%. 2x ADR target 4197.5 not hit; no close below signal low 3787.5. ADR20 prior bars = 2.960%, matching `recent.adr` 2.96. |
| EP_HORIZON_LADDER | Recent-list 5-day return is a fill-basis return | FALSE, basis mismatch | `recent` LTTS fwd.5 = 2.30 = close 4088.1 / signal close 3996.3 - 1 (signal-close basis). The ladder defines return as fill-price to horizon close (+3.21%). Same field name, different base. |
| EP_HORIZON_LADDER | Cell aggregate (n, medians) reproduced | UNVERIFIABLE | Cells do not export event IDs; membership of LTTS in a cell cannot be checked from ep.json. Only one event recomputed, as the brief allowed. |
| IPO_OUTCOME_STUDY | 239 identities, 192 cells, 20,373 signals, 177 state-known, 20,196 UNKNOWN_HISTORY | VERIFIED | `ipo.json` study.ladder: n_reference_rows 239; cells 192; events 20,373; router_history_coverage CHOPPY 177, UNKNOWN_HISTORY 20,196, EXPANDING 0. Sums to 20,373. |
| IPO_OUTCOME_STUDY | Study is usable | PARTIAL, mostly unusable as a conditional study | 99.1% of rows are UNKNOWN_HISTORY; EXPANDING has zero rows, so no router split is possible. Rows are repeated attempts: 136 unique symbols; PACEDIGITK, BMWVENTLTD and GANESHCP have 466 rows each. Only 1,171 rows are `filled`. Evidence status UNPROVEN and "no holdout" caveat are stated (VERIFIED). |
| IPO_OUTCOME_STUDY | Recompute one event (STEAMHOUSE, base_breakout, signal 2026-10-16) | VERIFIED on fill and entry; horizon outcome UNVERIFIABLE | Trigger 133.33 = 2026-10-09 high. Fill 2026-10-19: high 136.17 >= trigger; entry = max(open 130.3, 133.33) = 133.33 (matches). Signal ADR20 (prior 20 real sessions) 5.847%, matching 5.85; signal_adr_rs = 130.84 x 5.847% = 7.654 (matches). Target 148.63 not reached. D3 (2026-10-22 close 128.95) = -3.28%. Per-event horizon outcomes are not exported; only cells hold them. |
| IPO_OUTCOME_STUDY | 91 of 239 listings missing listing-day bar | VERIFIED | `listing_coverage.statuses` missing_listing_day_bar 91, observed_listing_day 144, missing_price_history 4. |
| PE_WRAPPERS_ASOF | 17 TagWrap + 6 ArchWrap wrapped setups | VERIFIED | `isinstance` count over teachers modules: TagWrap 17, ArchWrap 6, total 23. |
| PE_WRAPPERS_ASOF | Immutable snapshot, capture time vs known_by kept separate, refuses capture after cutoff | VERIFIED | `tools/testlab/polykit/wrapper_archive.py:103-119` (load refuses capture after known_by), `:141-165` (capture refuses cutoff breach and future source session). Tests in `test_wrapper_archive.py` pass, including atomic-publication failures. |
| PE_WRAPPERS_ASOF | Nightly wiring, non-fatal | VERIFIED | `web/tools/refresh_all.py:309-330` wrapper_archive_step, called in main() before decisions_step; failure recorded as note_step FAILED and not raised. |
| PE_WRAPPERS_ASOF | "57 nightly-order tests" | UNVERIFIABLE | Count not reproduced; the relevant files pass in the web run. |
| PE_TEACHER_COVERAGE | UM-061 inside-bar branch, partial only | VERIFIED, mechanism described wrong | `grade.py:127-148`: inside bar from `compression(hist, n-2)`, passes when today's high > inside-bar high, returns None if no inside bar. Partial scope is stated and correct. The report says "next session's high"; code tests the bar in `s.n-1`, the signal day, which is known at the close. No future bar used. |
| PE_TEACHER_COVERAGE | RULE_IMPLEMENTATION_MAP counts: 755 rules; 143 (18.9%) code-mapped; 255 (33.8%) incl. routine; 1 PARTIAL; 2 NOT_SCORED; 497 NOT_YET | VERIFIED | `design/research/teachers/RULE_IMPLEMENTATION_MAP.md` status counts: IN_SETUP 103 + other IN_* = 143; ROUTINE 112; sum 755. |
| PE_TEACHER_COVERAGE | Graph states "coverage 19.2% code" | FALSE, stale | `design/build_graph_v2.json` PE_TEACHERS evidence says 19.2%. Map says 18.9%. |
| PE_TEACHER_COVERAGE | 80 tests pass | VERIFIED | Teacher test files pass within web run (420 total). |
| Integration / nightly | `--market-data-only` skips Dhan token check | VERIFIED | `refresh_all.py:626-629`: BLOCKED note; `refresh_dhan_token()` not called (`:630` is in the else branch). |
| Integration / nightly | Positions run with Dhan off, no DhanAdapter | VERIFIED | `refresh_all.py:549-558` allow_broker False gives dhan='off'. `positions.py:501-503` returns before `DhanAdapter()` (`:504`). `copilot.py:1276` passes mode through; `:1349` risk governor dhan='off'. |
| Integration / nightly | Notifications skipped | VERIFIED | `refresh_all.py:755-758` send_alerts not called in market-data-only. `cluster_radar notify` only with `--notify`, not passed by this pipeline. |
| Integration / nightly | Journal import skipped, bundle still written | VERIFIED | `refresh_all.py:777` import_journal False; `companion_step` still calls write_bundle (`:594-611`). |
| Integration / nightly | Manual positions and risk-lock guard still active | VERIFIED | `refresh_all.py:720` allow_broker False still calls refresh_positions; `apply_risk_lock` runs (`:584-592` region, `:548-556`). |
| Integration / nightly | Tests: 131 passed, 1 skipped | PARTIAL | I ran `test_positions_nightly_order`, `test_refresh_w2`, `test_companion` inside the 420-pass web set. The exact 131/1 count was not reproduced. |
| Integration / nightly | Stale token metadata is shown while skipped | PARTIAL (Terra disclosed) | `stamps.write_freshness` keeps the old `sources.dhanToken` status. A run with broker off can display an earlier VALID token as current. |
| Integration / nightly | Full refresh with --market-data-only | UNVERIFIABLE | Not run (scope). |
| Graph reconciliation | Canonical node count 124 (later 128, then the YOUNG_IPO node) | FALSE, stale | Current `build_graph_v2.json`: 129 nodes. Reconciliation claims 124. |
| Graph reconciliation | Status counts 79 DONE / 7 IN_PROGRESS / 24 TODO / 2 BLOCKED / 7 PARKED / 5 SUPERSEDED | PARTIAL | Actual: 79 DONE, 10 IN_PROGRESS, 24 TODO, 2 BLOCKED, 9 PARKED, 5 SUPERSEDED. DONE, TODO, BLOCKED and SUPERSEDED match. IN_PROGRESS and PARKED are off. |
| Graph reconciliation | DONE nodes have evidence | FALSE | 79 DONE nodes; 3 carry an `evidence` key (one of them empty). 75 have no non-empty evidence field. Several have only `acceptance` text. |
| Graph reconciliation | DONE nodes depend only on DONE nodes | VERIFIED | 0 violations. |
| Graph reconciliation | BLOCKED valid, not runnable, not dependency-satisfying | VERIFIED | `design/test_build_graph.py`: 19 passed. |
| Graph reconciliation | UI_MOBILE_NAV is TODO and P1-first | FALSE, stale doc | Graph: UI_MOBILE_NAV PARKED (owner correction 2026-11-04, desktop scope). Reconciliation doc still says TODO and first in queue. |
| Graph reconciliation | RB_FINAL_AUDIT waits for IMPECCABLE_RECHECK; recheck depends on repairs | VERIFIED | RB_FINAL_AUDIT deps include IMPECCABLE_RECHECK; IMPECCABLE_RECHECK deps include TR_REVIEW, TR_WEAKNESS_DIAGNOSTICS, UI_IPO_CONTRAST, UI_GROUP_KEYBOARD, UI_OHLC_KEYBOARD, UI_PE_DISCLOSURES, UI_STARTUP_PROFILE, PE_UI, EP_HORIZON_LADDER, IPO_OUTCOME_STUDY. No cycle found by inspection. |

## 2. Owner-rule checks

- **Method reported REJECTED:** none found in the audited reports. Testkit R5 states the rule explicitly ("never reported REJECTED").
- **Blanket block instead of grade:** one found. Setup intended-state gate in `dispatcher.py:214-216` (see F4 PARTIAL).
- **Engine lane sized > 0 or lit ACT:** 10 non-teacher rows sized and actionable (see ledger). Teacher lanes: 0.
- **Look-ahead:** none found in the items I read. EP fill uses next session open after an as-of signal; UM-061 uses signal-day bars; IPO fill uses next session; dEP eligibility uses bars through formation close (per docs).
- **Screens or features removed:** not checked.
- **ULTRA_HIGH risk silently reduced:** ULTRA_HIGH values confirmed at 2% risk, 12% heat, 8 positions (`web/tools/risk_profile.py:44-46`). RC scale and loss halving reduce size, but each appears in the `binding` text (`pe_survival.py` ~`:639`, `:645`). Not silent.

## 3. Top 10 issues

1. **HIGH.** 10 non-teacher decision rows are sized (3 to 53 shares, PILOT) and marked actionable (ENTRY_LANE) while maturity is EXPERIMENTAL or HISTORICALLY_STUDIED. Failure scenario: an entry marked "ARMED, defined for the next session" with unproven evidence is taken as a real order. Needs owner ruling: does the experiment sleeve allow ACT, or only attention?
2. **HIGH.** Graph DONE claims lack evidence: 75 of 79 DONE nodes have no non-empty evidence field. Failure scenario: a node is closed with no audit trail and is later relied on as verified.
3. **HIGH.** EP router-state splits carry no data: 1,206 of 1,209 candidates UNKNOWN_HISTORY, 0 EXPANDING, `router_history.sessions = 1`. Failure scenario: a user reads a CHOPPY cell (n=1 or 3) as a regime finding.
4. **HIGH.** IPO study N is inflated: 20,373 rows are repeated attempts over 136 symbols; three symbols have 466 rows each; only 1,171 rows filled; 177 state-known rows, all CHOPPY. Failure scenario: a reader treats 20k as sample size and the router split as tested.
5. **MED.** Setup intended-state gate is a hard suppression (`dispatcher.py:214-216`), not a grade. Failure scenario: a setup is silently absent from TONIGHT in a state mismatch, against the owner's grade-not-block rule.
6. **MED.** EP recent-list fwd return uses signal close; ladder uses fill price. LTTS shows +2.30% in the list and +3.21% in the ladder basis. Failure scenario: the card and the cell median disagree by about 1 point and the user cannot tell which is right.
7. **MED.** Stale status across docs: teacher coverage 19.2% (graph) vs 18.9% (map); reconciliation says 124 nodes and 7 IN_PROGRESS (actual 129 and 10); reconciliation says UI_MOBILE_NAV TODO first (graph PARKED). Failure scenario: the next session picks work from a wrong queue.
8. **MED.** `--market-data-only` leaves the old dhanToken status in freshness.json, so a broker-off run can display an earlier VALID token as current. Failure scenario: the owner believes broker access is live from a run where it was off.
9. **LOW.** Raw bhavcopy folder has holiday duplicate files (02, 04 and 20 Oct 2026 identical to 01 and 19 Oct). `bhav_store` dedupes by in-file date, so the store is safe. Filename-based tools create phantom sessions; my first recompute of LTTS ADR was wrong (3.17 vs 2.96) for this reason.
10. **LOW.** UM-061 report describes "next session's high"; code tests the signal-day high (`grade.py:127-148`). Failure scenario: a reviewer assumes the grade needs future data and rejects a valid check, or the reverse.

## 4. Method notes and limits

- Recomputes used raw CSVs in `C:/Users/satta/Downloads/koreanguy/data/bhavcopy`, deduplicated by in-file DATE1 (not filename). Files: LTTS and STEAMHOUSE 2026 sessions.
- One grep attempted a glob that matched environment files. The permission layer denied it. No .env content was read, and I did not retry that path.
- The `design/agent_briefs/_pyt_claims1104/` parent directory was created to make the requested basetemp work.
- MODEL_WORK_LOG.jsonl was not appended because this audit was declared read-only except for this file.
- Not run: full nightly, frontend tests, screenshot review, UI blue-state check, polykit full-panel sprints.
