# Router history: root cause of the 194/802 disagreement and the canonical as-of rebuild

Attribution-ID: attr-satmaps-ds-router-history-20261104-001

Generated 2026-11-04 from the two polykit caches, the current nightly definition and the bhav store / index feed through **2026-11-03**. Model: deepseek-v4.1-flash; host: opencode run. Analysis and data-file production only: the router definition, the nightly path, `web/public/data`, the existing caches and the EP/IPO studies were not changed or rebuilt.

## 1. Answer in one screen

The 194 disagreeing sessions are **not** evidence of look-ahead, an input-data difference or an unexplained bug.

| Class | Sessions | What it is |
|---|---:|---|
| (a) warm-up / insufficient history | **53** | The old cache's single 700-row pass ending 2025-10-31 began 2023-01-02. Of the 194 disagreement sessions, 5 fall before that date and were not in the frame at all; 45 fall from 2023-01-02 to 2024-02-05 and had fewer than the 271 rows the W3 flush rule needs; and 3 fall on 2024-02-06..08, when the W3 state had just become known, so the reclaim state machine had no earlier `days_since_flush` and the bridge could not complete. |
| (b) look-ahead in one cache | **0** | The canonical as-of router equals the candidate router on all 1,047 common sessions (after mapping `UNKNOWN_WARMUP` to `UNKNOWN`), and the 5-session remove/append test passes. |
| (c) definition change | **141** | All are candidate `FAILED_RALLY` → canonical `UNKNOWN`, in the 1-20-session post-flush window: 124 have no NIFTY 500 index row at all (before 2023-11-01) and 17 have an index feed only 1-20 sessions old, so the 20-EMA is missing. The pre-2026-11-01 phase rule treated a missing close/20-EMA as "below the 20-EMA" and returned `FAILED_RALLY`; the current definition returns `UNKNOWN`. |
| (d) input-data difference | **0** | Same bhav store, same index feed, same breadth universe. The router values agree on every common date. |
| (e) bug | **0** | No chunk-boundary, timeline or coalescing bug was found. The only code defect is the already-documented pre-fix missing-index phase branch counted in (c). |

Total 194 = 53 + 141. By field: 9 router disagreements (all in class a) and 191 phase disagreements (50 in a, 141 in c). Three sessions (2024-02-06/07/08) disagree on the router only: the old cache had a known phase (`BOUNCE`) but not yet a known router.

The R5 audit's separate **372 `days_since_flush` disagreements** are the same warm-up effect, not another class: all 372 old values are null while the candidate has a number, and the dates run 2022-08-01..2024-02-05, the old pass's pre-W3-known window. They are counted in class (a).

The practical consequence is that neither cache was a valid history as written: the old cache's unknowns are warm-up truncation, while part of the candidate's populated phase history is the stale pre-fix phase semantics. The canonical rebuild in `design/data/market_state_history_asof.jsonl` resolves both.

## 2. Provenance and method

| Artifact | Sessions | Range | Role |
|---|---:|---|---|
| `design/data/polykit/states_cache_pre_r5.json` | 802 | 2022-08-01..2025-10-31 | The original single-pass history (superseded in the merged cache). |
| `design/data/polykit/states_cache.json` | 1,047 | 2022-08-01..2026-10-30 | Live polykit cache: old overlap kept verbatim, 245 candidate rows appended. |
| `design/data/polykit/states_cache_candidate_r5.json` | 1,047 | 2022-08-01..2026-10-30 | Full R5 chunked candidate. |
| `design/data/polykit/states_extend_r5.json` | — | — | The R5 audit: 194 router/phase disagreements, 372 `days_since_flush` disagreements, 0 both-known disagreements. |

Method:

1. Loaded `states_cache.json` and `states_cache_candidate_r5.json`; compared `(router, phase)` on the 1,047 common dates.
2. Built the canonical as-of series for 2022-08-01..2026-11-03 with the **current** definition (`web/tools/market_state.py`, default R81) using `web/tools/market_state_history.py` in 400-session chunks with 700-row lookbacks. This is the same rule code and the same `compute_series` path the nightly uses; every row reads only data dated on or before its own session.
3. Classified each disagreement against the canonical row and the known provenance of the two passes (the old pass endpoint, the R5 chunk endpoints, the 2023-11-01 index-feed start, and the 2026-11-01 phase fix documented in `design/agent_briefs/TERRA_PE_ROUTER_CACHE_REVIEW_2026-11-01.md`).
4. Ran the no-look-ahead test on five sampled real sessions and the persisted-nightly consistency check on the two sessions that were persisted at build time.

No cache was rewritten; no git command was used; no nightly path was executed or modified; `web/public/data` was not written.

## 3. Why the old cache was UNKNOWN where the candidate was populated

`market_state.load_inputs(session)` calls `regime.load_frames(session, sessions=700)`. The old `smoke.py` pass ended at 2025-10-31 and therefore loaded the 700 sessions starting 2023-01-02. Three separate effects follow:

- Any requested session before 2023-01-02 was not in the panel; `compute_states` returns `UNKNOWN` for those dates.
- Within the panel, `regime.FIRST_VALID_T = 270`; before the 271st panel row the W3 state is `UNKNOWN` and `market_state.compute_series` sets the router/phase to `UNKNOWN`. In that pass the first possible known W3 row was 2024-02-06.
- `compute_series` maps an unknown W3 `days_since_flush` to -1. `reclaim_states` treats -1 as "no flush", so the post-flush reclaim state machine cannot advance while W3 is unknown. Even after W3 turns known on 2024-02-06, the bridge has to rebuild its stage from that day; it cannot show a completion that happened on 2024-01-29.

The R5 candidate used 400-session chunks, each ending at its own last session. Its first chunk ended 2024-03-15 and loaded 700 sessions from 2021-05-20, so its overlap rows had hundreds of prior observations. That is why the candidate populated 2022-09-26..2024-02-08 while the old cache did not. The R5 audit then refused to substitute the candidate for the old overlap because the candidate's pre-2025-11-01 rows were treated as unvalidated warm-up; the merged cache kept the old unknowns instead.

## 4. Worked examples

### 4.1 `2022-09-26` — class (a), session outside the old frame

| Source | Router | Phase | `days_since_flush` |
|---|---|---|---|
| old `states_cache` | UNKNOWN | UNKNOWN | null |
| candidate R5 | UNKNOWN | FLUSH | 0 |
| canonical as-of | UNKNOWN_WARMUP | FLUSH | 0 |

The old pass's 700-row frame began 2023-01-02, so this session had no bars in the panel. The candidate's first chunk loaded from 2021-05-20, so the W3 flush rule saw the day. The router remains unresolved in both because the NIFTY 500 feed starts 2023-11-01; the canonical row says so in `warmup_inputs`.

### 4.2 `2024-01-29` — class (a), W3 warm-up resets the reclaim machine

| Source | Router | Phase | `days_since_flush` |
|---|---|---|---|
| old `states_cache` | UNKNOWN | UNKNOWN | null |
| candidate R5 | EXPANDING | BOUNCE | 3 |
| canonical as-of | EXPANDING | BOUNCE | 3 |

Canonical values: NIFTY 500 close 19,711.65; reclaim stage 3; bridge complete at panel index 666 (bridge on). The old pass's first known W3 row was 2024-02-06, so its `dsf` was -1 on 2024-01-29 and the bridge could not exist. On 2024-02-06..08 the old cache had `BOUNCE` but still `UNKNOWN` for the router: W3 had just turned known, and the bridge needed more sessions to complete from stage 0. This is a warm-up artifact, not look-ahead.

### 4.3 `2023-11-24` — class (c), pre-fix missing-20-EMA phase

| Source | Router | Phase | `days_since_flush` |
|---|---|---|---|
| old `states_cache` | UNKNOWN | UNKNOWN | null |
| candidate R5 | UNKNOWN | FAILED_RALLY | 20 |
| canonical as-of | UNKNOWN_WARMUP | UNKNOWN | 20 |

The index feed had only 17 usable sessions by 2023-11-24, so the 20-EMA was not seeded. The pre-fix `phase_at` evaluated the missing close/EMA as "below the 20-EMA" and returned `FAILED_RALLY`; the current definition returns `UNKNOWN`. The same mechanism explains the other 140: 124 sessions have no index row at all (e.g. 2022-09-29, candidate `FAILED_RALLY` with `dsf` 1, canonical `UNKNOWN`), and 17 have an index feed younger than 20 sessions (2023-11-01..2023-11-24). All 141 are `dsf` 1-20.

## 5. Canonical as-of history

### 5.1 Definition and implementation

- **Definition:** unchanged from the nightly (`web/tools/market_state.py`). Default R81; R55 stored as a variant. EXPANDING when a post-FLUSH reclaim bridge is active, or NIFTY 500 close > 200-session SMA and the 21-EMA cycle is ON, with the R83 stress test not failed. Otherwise CHOPPY. Phase follows the documented rule; `days_since_flush` is the W3 flush distance.
- **Implementation:** `web/tools/market_state_history.py` calls `market_state.compute_series(inp, upto=chunk_end)` for 400-session chunks and extracts the router/phase fields. Each chunk loads 700 rows ending at its own last session, so the first returned session has at least 300 prior rows (the W3 rule needs 271). The longest observed `days_since_flush` in the result is 74 sessions, well inside that 300-row margin, so every `days_since_flush` value is the true as-of value, not a reset caused by chunking.
- **Warm-up:** a router that cannot be measured because the inputs are short is `UNKNOWN_WARMUP`; `warmup_inputs` names the short input (for example `index_history: 53 of 200 usable sessions for the 200-session SMA (feed starts 2023-11-01)`). A missing current row or an alignment gap is not warm-up: it stays `UNKNOWN` and is explained in `input_gaps` (for example `index_history: no NIFTY 500 row for this session (feed ends 2026-10-30)`).
- **Persisted priority:** a row in `design/data/market_state/<session>.json` is authoritative and carries `provenance: persisted`; every other row is `recomputed_asof`.
- **No writes to the nightly outputs:** the builder writes only the new JSONL file and was run after the nightly's 2026-11-03 write, so the persisted rows are current as of build time.

### 5.2 Output

`design/data/market_state_history_asof.jsonl` has **742 rows**, 2023-11-01..2026-11-03:

| Provenance | Rows |
|---|---:|
| `persisted` | **2** (2026-10-30, 2026-11-03) |
| `recomputed_asof` | **740** |

| Router | Rows |
|---|---:|
| CHOPPY | 390 |
| EXPANDING | 184 |
| UNKNOWN_WARMUP | 168 |
| UNKNOWN | 0 |

| Phase | Rows |
|---|---:|
| BOUNCE | 267 |
| FAILED_RALLY | 167 |
| FLUSH | 88 |
| ROTATION | 117 |
| TREND | 60 |
| UNKNOWN | 43 |

The 168 warm-up rows are 40 in 2023 and 128 in 2024; the 200-SMA seeds on 2024-08-23. The phase `UNKNOWN` rows are 33 in 2023 and 10 in 2024, where the post-flush window needs a 20-EMA the index feed does not yet have. No row has a null `days_since_flush`.

## 6. Tests and consistency

### 6.1 No-look-ahead test

Five real sessions were recomputed twice from one `Inputs` snapshot: once with every observation after `t` removed, once with 60 later sessions present. The compared fields are router, phase, `days_since_flush` and `variant_R55`.

| Sample | Date | Why chosen | Result |
|---|---|---|---|
| flush | 2024-01-17 | `days_since_flush` 0, index 200-SMA still short | equal |
| reclaim | 2024-01-29 | post-flush bridge completion; EXPANDING / BOUNCE | equal |
| trend | 2024-09-06 | EXPANDING / TREND | equal |
| failed rally | 2024-10-08 | CHOPPY / FAILED_RALLY | equal |
| rotation | 2025-05-13 | CHOPPY / ROTATION | equal |

5/5 passed. Test: `web/tools/test_market_state_history.py::test_no_look_ahead_remove_and_append_real_data`.

### 6.2 Persisted-nightly consistency

Two sessions were persisted by the nightly at build time. Recomputed with `use_persisted=False`:

| Session | Recomputed | Persisted | Match |
|---|---|---|---|
| 2026-10-30 | CHOPPY / FAILED_RALLY / dsf 4 | CHOPPY / FAILED_RALLY / dsf 4 | yes |
| 2026-11-03 | CHOPPY / BOUNCE / dsf 6 | CHOPPY / BOUNCE / dsf 6 | yes |

Mismatches: none. If the nightly persists a later session, rerun `web/tools/market_state_history.py` to promote that row from `recomputed_asof` to `persisted`.

### 6.3 Test runs

- `web/tools/test_market_state_history.py tools/testlab/polykit/test_state_history_source.py`: **16 passed** in 149.8 s (includes the five real-data no-look-ahead tests).
- `web/tools/test_market_state.py web/tools/test_regime_asof.py`: **34 passed** in 23.62 s.
- `tools/testlab/polykit`: **119 passed** in 6.75 s.

## 7. EP / IPO state-join recovery

The join is recomputed from the existing study cells; the studies were not rebuilt. `UNKNOWN_HISTORY` is assigned at `web/tools/ep_study.py:304` and `web/tools/ipo_study.py:202`; `ep_study.load_router_history` is shared by both producers and still reads persisted files only. The new history file was used as the state source for this join.

| Study / cohort | Observations | Known before | Known after | Remaining unknown |
|---|---:|---:|---:|---:|
| EP (cohort `EP`) | 706 | 2 | **608** | 98 |
| dEP (cohort `dEP`) | 505 | 1 | **441** | 64 |
| EP ladder total | 1,211 | 3 | **1,049** | 162 |
| IPO observations | 20,723 | 177 | **20,723** | 0 |

The audit baseline for the 2026-10-30 files was 2 router-known of 705 EP events and 177 of 20,373 IPO observations. The current files (after the 2026-11-03 nightly) contain 706 EP-cohort observations and 20,723 IPO observations. All 162 remaining EP unknowns are dated 2024-05-31..2024-08-22, the index 200-SMA warm-up; no IPO observation remains unknown.

## 8. Plausibility check on the real history

### 8.1 Router by year

| Year | EXPANDING | CHOPPY | UNKNOWN_WARMUP | Known sessions | EXPANDING share of known |
|---|---:|---:|---:|---:|---:|
| 2023 | 0 | 0 | 40 | 0 | — |
| 2024 | 79 | 41 | 128 | 120 | 65.8% |
| 2025 | 39 | 209 | 0 | 248 | 15.7% |
| 2026 | 66 | 140 | 0 | 206 | 32.0% |

**2024's bull run reads mostly EXPANDING in its measurable part.** The 200-SMA only seeds on 2024-08-23, so 2024-01..2024-08 is largely warm-up; during that window the only way to a known EXPANDING is the post-flush bridge, while CHOPPY needs the 200-SMA. The measurable 2024 sample is therefore Aug-Dec plus bridge days: September 2024 is 21/21 EXPANDING, October 2024 is 2/22 (the October correction), and December 2024 is 14/21. That shape is plausible for a bull year with a sharp autumn pullback. It would be wrong to read the pre-September 2024 EXPANDING share as a clean measurement.

**2025 and 2026 read mostly CHOPPY**, as the owner's premise expects: 84.3% of known 2025 sessions and 68.0% of known 2026 sessions. 2025's September burst (17/22 EXPANDING) and 2026's February and July bursts (19/20 and 22/23) are short expansion windows inside the chop.

### 8.2 Phase by year

| Year | FLUSH | BOUNCE | FAILED_RALLY | ROTATION | TREND | UNKNOWN |
|---|---:|---:|---:|---:|---:|---:|
| 2023 | 2 | 5 | 0 | 0 | 0 | 33 |
| 2024 | 43 | 143 | 41 | 0 | 11 | 10 |
| 2025 | 16 | 56 | 57 | 96 | 23 | 0 |
| 2026 | 27 | 63 | 69 | 21 | 26 | 0 |

### 8.3 Flush dates

88 flush days:

- **2023 (2):** 2023-12-20, 2023-12-21
- **2024 (43):** 2024-01-17, 2024-01-18, 2024-01-23, 2024-02-09, 2024-02-12, 2024-02-13, 2024-02-28, 2024-02-29, 2024-03-06, 2024-03-07, 2024-03-11, 2024-03-12, 2024-03-13, 2024-03-14, 2024-03-15, 2024-04-15, 2024-04-16, 2024-05-07, 2024-05-08, 2024-05-09, 2024-05-30, 2024-06-04, 2024-07-19, 2024-07-22, 2024-08-05, 2024-08-06, 2024-08-07, 2024-09-19, 2024-10-03, 2024-10-04, 2024-10-07, 2024-10-21, 2024-10-22, 2024-10-23, 2024-10-24, 2024-10-25, 2024-11-11, 2024-11-12, 2024-11-13, 2024-11-14, 2024-11-18, 2024-12-20, 2024-12-23
- **2025 (16):** 2025-01-08, 2025-01-10, 2025-01-13, 2025-01-14, 2025-01-27, 2025-01-28, 2025-02-11, 2025-02-12, 2025-02-13, 2025-02-18, 2025-02-28, 2025-03-03, 2025-04-07, 2025-04-08, 2025-07-28, 2025-09-26
- **2026 (27):** 2026-01-09, 2026-01-12, 2026-01-20, 2026-01-21, 2026-03-02, 2026-03-04, 2026-03-05, 2026-03-13, 2026-03-16, 2026-03-17, 2026-03-23, 2026-03-30, 2026-05-12, 2026-05-13, 2026-05-14, 2026-06-01, 2026-07-08, 2026-09-15, 2026-09-16, 2026-09-28, 2026-10-08, 2026-10-09, 2026-10-19, 2026-10-21, 2026-10-22, 2026-10-23, 2026-10-26

The clusters line up with the known stress windows: the January 2024 selloff, the October 2024 correction, January-February 2025, March 2026 and the May/October 2026 pullbacks. No flush date is later than 2026-10-26, which is consistent with the index feed and the 2026-11-03 BOUNCE phase.

## 9. Limits and definition notes

- **Point-in-time provenance of the index feed is not proven.** The feed's first usable NIFTY 500 row is 2023-11-01, but its earliest `first_seen_at` is 2026-10-31 and revisions are not independently documented. The as-of claim in this history is about the **dates on the bars**, not about what a subscriber could have seen on the afternoon of each session.
- **2023 and most of 2024 cannot have a known router.** The 200-SMA needs 200 usable index sessions; the feed starts 2023-11-01, so the first known trend is 2024-08-23. The 168 warm-up rows are labelled, not backfilled. The pre-September 2024 EXPANDING share is bridge-only and should not be pooled with the post-seed sample.
- **The W3 flush universe is the current bhav store.** Symbols that delisted before the store was built may be absent, and the ETF list is current rather than dated. The router itself is index-based; the W3 flush and breadth inputs inherit that survivorship / membership assumption. This brief did not rebuild the bhav store or the ETF membership history.
- **The nightly's 700-row frame and the chunked rebuild differ in reach but not in the router.** A chunk ending after `t` has fewer pre-`t` rows than a nightly pass ending at `t`; with a 300-row minimum margin and a maximum observed `dsf` of 74, every router/phase value is invariant and every `dsf` is the true as-of value. If a future flush gap exceeds the margin, increase `CHUNK` or lower it so the margin stays above the gap.
- **No definition change was made.** Two properties are worth stating rather than changing silently: (i) the bridge overrides a missing trend test, which is why EXPANDING can exist during index warm-up; (ii) the `FAILED_RALLY` fallback outside the post-flush window when CHOPPY and below the 200-SMA is an explicit assumption in the source docstring, not a measured phase. The 141 class-(c) sessions show why the missing-index branch had to return UNKNOWN; that fix is already in the current code.
- **The study producers still read persisted rows.** `ep_study.load_router_history` and `ipo_study` assign `UNKNOWN_HISTORY` when the exact date is absent; they were not edited or rebuilt (per the brief's edit allowlist and "don't rebuild the studies"). The new polykit state reader (`tools/testlab/polykit/state.py`) consumes the new JSONL, with persisted rows winning and the legacy cache supplying fields the history does not carry. The EP/IPO numbers above are an external recomputation of the same join.

## 10. Reproduction

```text
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe web/tools/market_state_history.py --start 2023-11-01 --end 2026-11-03

C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe -m pytest web/tools/test_market_state_history.py tools/testlab/polykit/test_state_history_source.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_router

C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe -m pytest web/tools/test_market_state.py web/tools/test_regime_asof.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_router

C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe -m pytest tools/testlab/polykit -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_router_polykit
```
