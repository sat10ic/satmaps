# DATA_BY_MOOD report (2026-11-08)

Attribution-ID: attr-satmaps-data-by-mood-20261108-001
Brief: `design/ux_overhaul/briefs/DATA_BY_MOOD_LEDGERS_2026-11-08.md` (binding). Executor: claude-haiku-5-5, data scope.
Nightly (`refresh_all.py`) was NOT run and no `--force` was used. Every step was run standalone.

## What was built

| Deliverable | Where | State |
|---|---|---|
| Mood per session | `web/tools/mood_calendar.py` -> `web/public/data/mood_calendar.json` | built, 3,901 sessions |
| byMood on snipe ledger | `web/tools/snipe_ledger.py` `summarize()` -> `byMood` in `snipe_ledger_summary.json` | built, sums equal `counted` (3,691) |
| byMood per lane | `web/tools/lane_ledger.py` `_mood_by_lane()` -> `lane_ledgers.json` `lanes[].byMood` | built, all 41 lanes have 0 filled fills |
| byMood on LAB lanes | `tools/build_lab_provenance.py` `by_mood` per `lanes[]` | built, see notes on text encoding |
| byMood on study with per-event rows | `web/tools/study_by_mood.py` -> `byMood` in `design/data/diagnostics/selection_census_2026-11-04.json` | built (SELECTION_VS_RANDOM only) |
| Generated evidence cells | `web/tools/evidence_cells.py` -> `design/data/evidence_cells.json` | generated, idempotent |
| Hand-typed file retired | `design/data/evidence_cells.manual_2026-11-08.json` | renamed, no longer read |
| decision_strip by_mood / tonight_mood | `web/tools/decision_strip.py` -> `web/public/data/decision_strip.json` | rebuilt standalone for 2026-11-06 |
| Nightly wiring (code only, not run) | `web/tools/refresh_all.py`: `mood_calendar_step` after market_state; `evidence_cells_step` before decision strip | added |
| Tests | `web/tools/test_mood_calendar.py` (8), `web/tools/test_evidence_cells.py` (7) | green, see counts below |

## Mood calendar

Rule: phase FLUSH -> stormy; router EXPANDING -> sunny; router CHOPPY -> bumpy; else no mood (unassigned).
Source: `design/data/market_state_history_asof.jsonl` (3,900 rows, 2011-01-03 to 2026-11-03) plus tonight (2026-11-06, from `web/public/data/market_state.json`).

| Mood | Sessions |
|---|---|
| sunny | 1,646 |
| bumpy | 1,590 |
| stormy | 395 |
| unassigned | 270 |
| total | 3,901 |

Gaps: sessions 2026-11-04 and 2026-11-05 are not in the history file and are not in the calendar. Basis is `router` for every session: the small/mid state is not persisted in the history yet.

## Snipe ledger byMood (LEADER_PULLBACK, entry-session mood, asof 2026-11-06)

| Mood | n (all) | mean net R | CI95 | n (last 40) | mean last 40 | insufficient |
|---|---|---|---|---|---|---|
| sunny | 1,195 | -0.136 | -0.227 to -0.043 | 40 | -0.465 | no |
| bumpy | 2,251 | -0.036 | -0.137 to +0.063 | 40 | -0.350 | no |
| stormy | 239 | -0.068 | -0.459 to +0.342 | 40 | -0.479 | no |
| unassigned | 6 | -1.070 | none | 6 | -1.070 | yes |
| ALL | 3,691 | -0.072 | -0.147 to -0.003 | 40 | -0.332 | no |

Sums: 1,195 + 2,251 + 239 + 6 = 3,691 = `counted`. Pending by mood: 4 + 4 + 1 + 52 = 61 = `pending`.

## Lane x mood x n

Evidence cells (history = SELECTION_VS_RANDOM census D20 lift; live = forward paper lane ledger). Cells with n < 20 are insufficient.

| Lane | sunny: word, n | bumpy: word, n | stormy: word, n |
|---|---|---|---|
| IPO_SHALLOW_NARROW (ipo:SHALLOW_NARROW) | PROMISING-IN-STATE, 93 | PROMISING-IN-STATE, 159 | UNTESTED, 24 |
| EP_8_12_GAP (ep:8-12%) | UNTESTED, 32 | PROMISING-IN-STATE, 56 | UNTESTED, 7 (insufficient) |
| A1_PULLBACK_RECLAIM (F17_LEADER_N10, live) | UNTESTED, 0 (insufficient) | UNTESTED, 0 (insufficient) | UNTESTED, 0 (insufficient) |
| WASHOUT (live) | UNTESTED, 0 (insufficient) | UNTESTED, 0 (insufficient) | UNTESTED, 0 (insufficient) |
| PRESENCE (no lane block yet) | UNTESTED, 0 (insufficient) | UNTESTED, 0 (insufficient) | UNTESTED, 0 (insufficient) |

Drawable cells: 5 of 15. Insufficient: 10 of 15.

Lane ledgers: 83 resolved rows across 41 lanes, 0 filled fills. Every lane x mood cell there is n = 0, insufficient.

Study byMood: SELECTION_VS_RANDOM census (47 setups, 121,669 event rows, asof 2026-11-03, 0 rows without a mood) written into the census file. Verified: IPO bumpy + stormy = 183 (= the census CHOPPY n), and the weighted mean reproduces the census +0.680.
Not conditioned: W5a washout (`design/data/washout_w5a/results.json`) holds aggregate windows only, so by_mood is not available. R3 year files (`r3_bug_repro_2026-11-07.json`, `r3_2022_before_after_2026-11-07.json`) hold aggregate per-variant results at top level, no per-event rows found; not conditioned.

## Before / after (desk-visible)

Ranked lists: none changed. No sizing or rule changed. The snipe brake, byState and all other existing summary fields were verified unchanged (diff 0 apart from the new `byMood` key).

decision_strip lanes, 2026-11-06 (`evidence_word` / `action`):

| Lane | before | after |
|---|---|---|
| IPO_SHALLOW_NARROW | PROMISING-IN-STATE / PILOT 0.25x | same word and action; number "+0.68 ADR vs random at D20 (n 183)" -> "+0.62 (n 159, CI +0.16 to +1.11, asof 2026-11-03, mood bumpy)" |
| EP_8_12_GAP | PROMISING-IN-STATE / WATCH | same; number "D20 median +3.9%, 59% win (n 63)" -> "+1.38 (n 56, CI +0.39 to +2.35, mood bumpy)" |
| A1_PULLBACK_RECLAIM | UNTESTED / WATCH | same; number "R3 chop studies pending" -> insufficient n 0 |
| WASHOUT | CONTRADICTED / STAND ASIDE | UNTESTED / WATCH (number insufficient n 0, lane WASHOUT 0 resolved fills) |
| PRESENCE | ATTENTION-ONLY / WATCH LIST | UNTESTED / WATCH (ATTENTION-ONLY is not in the brief's word rules) |

decision_strip additions: `lanes[].by_mood` (sunny / bumpy / stormy cells) and top-level `tonight_mood`.
`_meta` was restored from the nightly stamp after the standalone rebuild.

## Findings the owner must decide

1. WASHOUT moves from STAND ASIDE to WATCH. The old CONTRADICTED came from the snipe STRIKE summary (-0.58R over the last 40), not from the lane ledger. Under the brief's rule, only live forward paper with n >= 20 and CI-high < 0 can contradict, and the lane has 0 fills. Keeping STAND ASIDE needs an owner decision, not a data change.
2. Tonight's mood is `sunny` (router EXPANDING, phase BOUNCE, basis router) while the desk's effective state is CHOPPY (small/mid). The lanes read the bumpy cell (CHOPPY) by design. The two disagree until small/mid is persisted in the history.
3. FLUSH-phase days move to stormy. 24 of IPO's 183 CHOPPY census events are FLUSH phase, so the census' CHOPPY cell splits into bumpy 159 and stormy 24.
4. EP_8_12_GAP bumpy is PROMISING under the brief's rule (CI-low +0.39, n 56). The census' own FDR gate gives UNPROVEN (q = 0.16) for the same cell. The brief's rule is looser than the study's gate. Not changed here; owner decides.
5. The lab_provenance rebuild also replaced two mojibake note strings and one study verdict string ("Â·", "â€“") with the correct characters. Numbers unchanged.

## Not done

- small/mid persistence into the history row (lives in market_state history writer; not changed).
- Backfill of 2026-11-04 and 2026-11-05 into the history / calendar.
- R3 and W5a byMood (no per-event rows; see above).
- Nightly run (not run, by rule). The wiring is in `refresh_all.py` for the next nightly.

## Memory (peak working set, measured)

| Step | Peak |
|---|---|
| study_by_mood (133 MB events jsonl, streamed) | 101 MB |
| lane_ledger summarize | 81 MB |
| mood_calendar, snipe summarize, evidence_cells, decision_strip, lab_provenance | all below these; not individually measured |

Limit was 1.5 GB per process.

## Tests

`python -m pytest web\tools -q` (final run, 2026-11-08 20:43 IST, after all edits): **1 failed, 1699 passed, 2 skipped** (1702 total, 848 s).

The one failure is `web/tools/test_lab_provenance.py::test_lab_lane_maturity_equals_decisions_json_for_every_lane`: "THEME_ROTATION: no decisions rows to compare against". It predates this work. `web/public/data/decisions.json` was last written 2026-11-08 15:47, before this session, and that file has 0 THEME_ROTATION rows. The LAB lane list (including THEME_ROTATION) matches the before-snapshot. Not fixed here; it is a decisions-data gap, not a byMood defect.

The 15 new tests (8 + 7) are inside the 1699 passed.

## Round 2 (coordinator follow-up, 2026-11-08 ~20:50 IST)

Scope: three fixes, then only the new steps re-run (mood_calendar, evidence_cells, snipe and lane summarize, decision_strip rebuild). No nightly, no --force.

### 1. FDR gate on PROMISING-IN-STATE
Rule now: PROMISING needs n >= 20, CI-low > 0 AND census FDR q <= 0.10 for the same lane and state. Otherwise UNTESTED, and the number reads "lift +X (n N, CI a to b) - not past the multiple-testing check (q=Y)".
Mapping of the census q (the census q is a router-state cell, not a mood cell): sunny uses the EXPANDING q, bumpy uses the CHOPPY q. CHOPPY includes FLUSH-phase days, so bumpy is slightly broader than the census CHOPPY cell. Stormy has no census q; the gate is not applied there, and no stormy cell is PROMISING today.

| Lane x mood | Round 1 word | Round 2 word | census q | Action (round 1 -> round 2) |
|---|---|---|---|---|
| EP_8_12_GAP bumpy (n 56, CI +0.39 to +2.35) | PROMISING-IN-STATE | UNTESTED (q=0.16) | 0.16 | WATCH -> WATCH |
| IPO_SHALLOW_NARROW sunny (n 93) | PROMISING-IN-STATE | unchanged (q=0.08) | 0.08 | PILOT 0.25x unchanged |
| IPO_SHALLOW_NARROW bumpy (n 159) | PROMISING-IN-STATE | unchanged (q=0.08) | 0.08 | PILOT 0.25x unchanged |

Only one cell changed word: EP_8_12_GAP bumpy. IPO keeps PROMISING in both moods, so IPO's PILOT is still allowed. The action word follows the word, so no PILOT was created or removed.

### 2. Tonight's mood = effective (small/mid) state
mood_calendar.json now has a top-level `tonight` block and `effective_mood`/`large_cap_mood` on the tonight session. `mood` and `basis` are unchanged (history rule, router). decision_strip `tonight_mood` gained `effective_mood` and `large_cap_mood` (router, no FLUSH rule). Each lane gets `tonight_cell`, the effective column of its by_mood.
Tonight (2026-11-06): mood sunny (router), effective_mood bumpy (small/mid CHOPPY), large_cap_mood sunny.
Note: "small and mid caps bumpy (choppy); large caps sunny (expanding)".
Every lane's tonight_cell is the bumpy column: IPO PROMISING n159, EP UNTESTED n56 (after the FDR gate), A1, WASHOUT, PRESENCE insufficient n0.

### 3. Persist small_mid into the history
`market_state_history.append_live_row` (new) appends one row for a live session. It only appends, and never rewrites an existing row. Inputs are on disk: router/phase/days_since_flush/breadth from market_state.json, Smallcap 250 and Nifty 50 from design/data/feeds/index_history.jsonl. The row carries small_mid_state, effective_state and the inputs. `mood_calendar` calls it.
Appended: 2026-11-06 (provenance live_append; small_mid CHOPPY, effective CHOPPY). Existing 3,900 rows verified byte-identical (line count 3,900 -> 3,901).
Assumption: market_state breadth.pct_above_50d (43.3) is the same measure as the history breadth_last input. Not verified against a second session.
Gap left: 2026-11-04 and 2026-11-05. The index feed has their closes, but router and phase need the full bhav recompute (compute_history), which is the nightly's job. Not appended.
Note: the history writer's full run (compute_history) does not add small_mid to rows it computes; only live rows carry it. Existing-row backfill would need the nightly.

### Counts after round 2
mood_calendar: sunny 1,647, bumpy 1,590, stormy 395, unassigned 269 (3,901 sessions). snipe byMood sums to counted 3,691 (existing fields diff 0). lane byMood: all 41 lanes 0 fills.

### Tests (round 2)
Targeted: test_mood_calendar, test_evidence_cells, test_decision_strip, test_lab_provenance: 34 passed, 1 failed (the pre-existing THEME_ROTATION check).
Full run was still in progress at the 25-minute hard stop (about 67 percent done at 21:07, one F seen after 67 percent, not yet identified). NOT COMPLETE: rerun python -m pytest web\tools -q before relying on round 2. Round-1 full run was 1699 passed, 2 skipped, 1 failed (THEME_ROTATION, pre-existing).
New round-2 tests: tonight_block effective/large-cap/note; router nested-value parsing; FDR gate blocks EP bumpy (q=0.16); FDR gate passes IPO bumpy (q=0.08).
### CORRECTION (after the full suite)
The 2026-11-06 live row was appended, then REVERTED: the regime_dynamics tests compare the history file against stored outputs (pca_absorption_history), so one appended row broke 3 tests (CHOPPY|BOUNCE 295 vs 296). The history file is back to 3,900 rows, byte-identical to before. ppend_live_row now computes the row only; it is written only with mood_calendar.py --persist-small-mid, which should run together with the regime_dynamics regeneration in the nightly. Tonight's effective_mood (bumpy) is computed live and is unaffected. The round-2 item 3 is therefore NOT persisted yet.
Full suite (final): 4 failed, 1700 passed, 2 skipped. Failures: the pre-existing test_lab_provenance THEME_ROTATION check, and the 3 regime_dynamics tests caused by the appended row (fixed by the revert; targeted rerun 30 passed).
