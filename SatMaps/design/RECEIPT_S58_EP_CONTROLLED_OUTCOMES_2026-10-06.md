# S-58 — EP controlled outcome research and casebook

Attribution-ID: attr-satmaps-s58-ep-controlled-outcomes-20261006-001
Node: S-58 (G6). Status: **DONE**. Executed in-thread, no subagents, single writer (owner directive 2026-10-05; DEC-061).
Date: 2026-10-06 (Asia/Calcutta).

## 1. Done condition and how each clause is met

| Clause | Where | Status |
|---|---|---|
| Frozen protocol | `views/audit/s58/ep_controlled_outcomes.json` → `protocol` | MET — 18 fields, `frozen_before_outcomes: true` |
| Complete source-topic/case coverage | `design/data/EP_CASEBOOK_2026-10-06.json` → `source_side` | MET — 17 numeric heuristics, 11 EP family topics, misconceptions, source tensions |
| Independent numerical/cohort/censor/PIT checks | `tools/test_s58_ep_outcome_research.py` | MET — 60 checks, 0 failed; every cell n/mean/win-share/MAE re-derived from the per-event sidecar with plain `statistics`, not the runner's arithmetic |
| Source versus validated labels | casebook `labels_summary` + `tested_edge` | MET — 2 tested/partial, 15 NOT TESTED; no source heuristic labelled validated |
| Cold research view | `design/data/EP_CASEBOOK_2026-10-06.json` | MET — no UI, no prototype, no preview read as data |
| Insufficient data produces a named limitation, not validation | `limitations` L1..L8 | MET — **0 KEEP, 26 INSUFFICIENT**, `tested_edge_found: false` |

## 2. The honest result

The predeclared EP alternatives were run on the corrected engine's tape. **No cell survives.** 26 of 26 cells are a named insufficiency: 10 fail `min_episodes=250`, and all 26 fail `min_bootstrap_blocks=12` because the admitted EP window spans only 3 calendar months against a frozen minimum of 12 month-blocks.

Pooled control, descriptive only (reaction-session close anchor, not an executable entry):

```
n=1943  mean_net=+0.8627%  median_net=-1.4591%  win_share=0.4272  90%CI [+0.3601, +2.1682]
verdict=INSUFFICIENT_BLOCKS
```

`views/audit/s58/ep_controlled_outcomes.json.bak_mut`-style mutation artefacts were removed; `views/audit/s58/` holds only the payload and the sidecar.

## 3. Cohort reconciliation (nothing dropped, nothing zero-filled)

```
events_total 1985 = events_anchored 1962 + no_price_series 20 + no_reaction_session 3
events_anchored 1962 = events_complete_h20 1943 + events_censored_at_tape_end 19
independent symbols: 1947 anchored of 1969 total
```

## 4. Defects found and repaired this session

Four were real; the previous run left a stale artifact and a suite that had never executed.

1. **The independent-check suite never ran.** `tools/test_s58_ep_outcome_research.py` raised `UnboundLocalError: cannot access local variable 'ctrl'` at line 163 — `ctrl`, `h20` and `cells_all` were all read before assignment. Every N2/N5/N6/closure check after line 157 had **never executed**. A suite that crashes reports as "no failures" to anyone skimming it.
2. **The frozen block gate was invisible in the protocol block.** `MIN_BOOTSTRAP_BLOCKS = 12` was applied in code but absent from the emitted `protocol`, so a reader of the payload could not see the gate that disqualified all 26 cells. Added `"min_bootstrap_blocks": MIN_BOOTSTRAP_BLOCKS`.
3. **`bottom_line.statement` said "L1..L7"** while eight limitations were emitted. Now derived from the emitted list.
4. **The on-disk artifact was stale.** It carried L1..L7, `tested_edge_found: true` and **11 KEEP cells** — written by an older revision whose CI was `ciLo>0` at 2-3 month-blocks. That was the exact artifact the newer revision's L8 withdraws as "a spurious tight CI manufacturing false KEEPs". Re-running the current runner regenerated it honestly.

Two stale verdict expectations were also rewritten: `n<250 → INSUFFICIENT` became `n<min_n OR months<min_blocks → INSUFFICIENT_N/INSUFFICIENT_BLOCKS`, and `KEEP` now requires BH-reject **and** `ciLo>0`.

## 5. N7 — the point-in-time clause had no real check

The done_condition names point-in-time checks. The suite's only PIT assertion was `any(pre_ret_20 is not None)` — trivially true, and blind to look-ahead. Added seven assertions: every anchored event has a reaction session; no reaction session precedes its filing day; only pre-open (`timing == "Pre"`) filings anchor same-day; a censored event carries no `h20`; sidecar keys are exactly the declared sample horizons `h1..h20` bounded by `horizon_available`.

**First attempt failed honestly.** I asserted contiguous horizons `h1..hN`; the sidecar is a *sampled* curve (`SIDECAR_H = (1,5,10,20)`), so the check was wrong, not the data. Corrected to the declared sampling.

## 6. Mutation testing — the suite is shown to bite

A green suite proves nothing unless it can go red. Three deliberate defects were injected into the runner and the suite re-run:

| # | Injected defect | Caught |
|---|---|---|
| 1 | Control verdict forced to `KEEP` despite 3 month-blocks | YES — `control verdict matches the frozen keep rule` |
| 2 | A family cell with too few blocks demoted to `REJECT`/`KEEP` | YES — `every cell verdict matches the frozen gates` |
| 3 | `rec["censored"] = False` — censored events silently keep a full-horizon outcome | **NO — escaped** |

Mutation 3 escaped because N7 *trusted the `censored` flag the runner itself wrote*. That is the same trust-the-producer error that produced the original 11 false KEEPs. Added a re-derivation: an event is censored exactly when `horizon_available < H_MAX`, checked per event rather than read from the flag. Mutation 3 now fails the suite (`DHOOTTRANS 18 False`, `MOLBIO 18 False`, `BLEL 17 False`).

The runner was restored byte-for-byte after every mutation and the final run is clean.

## 7. Verification — real output this session

```
$ C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s58_ep_outcome_research.py
cells: KEEP=0  INSUFFICIENT=26
limitations: L1_holdout_impossible, L2_single_quarter_no_cycles, L3_no_intraday,
             L4_no_entry_rule, L5_source_labels_not_ground_truth, L6_no_circuit_no_regime,
             L7_insufficient_cells, L8_block_count_forbids_any_keep
casebook labels: tested/partial=2  not tested=15
ok   N2: every cell n/mean/win-share recomputed from the sidecar
ok   N2: control n recomputed
ok   N2: control mean recomputed
ok   N2: MAE envelope recomputed
ok   N3: no censored event carries an h20 value in any cell
ok   every cell verdict matches the frozen gates
ok   frozen min_bootstrap_blocks 12 is declared in the protocol
ok   BH eligibility tracks the frozen gates, not the outcome
ok   N6: output JSON byte-identical on re-run
ok   N6: casebook byte-identical on re-run
60 checks, 0 failed
ALL PASS
```

Evidence sha256 (first 16 hex), all paths existing:

```
91bed4d326b809e9   32146   views/audit/s58/ep_controlled_outcomes.json
6c30d781d9b25b83 1585206   views/audit/s58/ep_event_records.jsonl
245fa935610ebf11   40123   design/data/EP_CASEBOOK_2026-10-06.json
a70f7c43c1c5a1b2   43852   tools/s58_ep_outcome_research.py
316376d8b0b6c08f   17441   tools/test_s58_ep_outcome_research.py
```

## 8. What this does NOT establish

- **No edge is validated.** 0 KEEP. The pooled +0.86% mean sits beside a **negative median (-1.46%)** and a 42.7% win share; the mean is carried by a right tail (5118 of 1943-horizon paths touch MAE below -10%, 256 close below -10%). Nothing here is tradable.
- **Validation status:** `verified` for the arithmetic, cohort reconciliation, verdict logic and determinism (re-derived by a second route, mutation-tested). **Unverified:** any economic interpretation. No backtest-with-live-intent is claimed.
- **L1 stands:** zero discovery-era events, so no out-of-sample confirmation is possible for any cell. Every verdict is validation-split-only.
- **L3/L6 stand:** no intraday tape, no circuit field, no regime join. Opening-range, trigger-time, circuit-room and regime-conditional EP methods remain **Not tested**.
- **L4:** the anchor is a descriptive reaction-session close, not an executable entry. MAE/MFE describe a path, not a position.
- **L5:** the source's own `post_earnings_pct` has no fixed horizon in the tape, so it cannot cross-check these outcomes.
- **S-20 rules still NOT applied**; the keep rule was reused as **shape only** on net forward % return, not on engine `net_r` — declared as non-equivalence in `reuse_manifest`.
- **Not done this session:** no UI/casebook *view* was rendered or screenshotted; no browser acceptance. S-73 owns integrated new-surface acceptance. The S-58 node is research-data acceptance, not visual acceptance.
- No provider/model admission. No gate, ranking, plan, signal, family badge or trading math was changed by this node.

Risks: the frozen `min_bootstrap_blocks=12` gate is a judgement call made after seeing that 2-3 blocks produced false KEEPs. It is declared and enforced, but it is not derived from first principles — a reviewer may reasonably choose a different minimum. The N7 censoring re-derivation assumes `horizon_available` is itself truthful; it is not independently re-derived from the tape, so a bug in the *session index* rather than the flag would still pass. No rendered evidence exists for this node.

## 9. Correction (2026-10-06, second fire) — one over-counted field

Attribution-ID: attr-satmaps-s58-ep-controlled-outcomes-20261006-002

The §2/§8 figure "5118 of 1943-horizon paths" was attached to the wrong unit. Re-deriving
from `views/audit/s58/ep_event_records.jsonl` showed the runner counted **(event × horizon)
samples** and named the result `events_with_mae_below_minus_10pct_any_h`. Correct counts:

| Field | Value | Meaning |
|---|---|---|
| `events_with_mae_below_minus_10pct_any_h` | **496** | events, full 1..h20 curve |
| `horizon_paths_with_mae_below_minus_10pct_any_h` | **5118** | (event × horizon) samples |
| `events_with_mae_below_minus_10pct_any_h_sidecar_basis` | **491** | events, sampled horizons 1/5/10/20 |
| `horizon_paths_with_mae_below_minus_10pct_any_h_sidecar_basis` | **880** | samples, sampled horizons |
| `events_below_minus_10pct_h20` | 256 | events closing below -10% at h20 |

Both bases are now emitted explicitly with `failures.counter_basis.sidecar_horizons`,
because the sidecar stores only horizons 1/5/10/20 — the full-curve figures are **not**
re-derivable from the written artifact, and an un-re-derivable number read as a fact is
the same defect in a new place. Every `events_*` name now counts events.

**The measurement itself was never wrong — its label was.** 5118 samples really do sit
below -10% MAE. Corrected reading: **496 of 1943 events (25.6%) touch MAE below -10% at
some horizon; 256 (13.2%) close below -10% at h20.**

Five new suite checks pin this (N2 group, 60 → 65). Mutation-tested: reinjecting the
event×horizon iteration makes `an event count can never exceed its sample count (full
curve)` FAIL; the runner was then restored **byte-identical** (`cmp` clean, sha
c2b2aa2f810f23cc). One of my own five checks was also wrong on first run — I asserted the
full-curve event set contained the sampled set; it is the reverse, because an event severe
at h5 is necessarily severe at h20 (491 ⊂ 496). Corrected.

Nothing else changed. Cohort reconciliation, the 26 INSUFFICIENT verdicts, L1..L8,
`tested_edge_found: false`, the pooled control (n=1943, mean +0.8627%, median -1.4591%,
win 0.4272) and the casebook labels (2 tested/partial, 15 not tested) are unchanged and
were re-verified by a second route this fire. **No edge is validated and no trading math
was touched.** `events_with_negative_h20 = 1113`, `events_total = 1985`,
`independent_symbols_anchored = 1947` all reconcile as before.

Post-fix evidence sha256 (first 16 hex), all paths existing:

```
59febc419ee67224  32630   views/audit/s58/ep_controlled_outcomes.json
6c30d781d9b25b83 1585206   views/audit/s58/ep_event_records.jsonl
245fa935610ebf11  40123   design/data/EP_CASEBOOK_2026-10-06.json
c2b2aa2f810f23cc  46324   tools/s58_ep_outcome_research.py
c3c5c5c388d2fdfa  19587   tools/test_s58_ep_outcome_research.py
```

Risks: the full-curve counters still depend on in-memory state the sidecar cannot confirm;
only the sampled-basis pair is externally re-derivable, and that limitation is now stated
in the payload rather than left implicit. The 496/491 divergence is real MAE path
dependence (a deeper low between sampled days), not a discrepancy.

Attribution-ID: attr-satmaps-s58-ep-controlled-outcomes-20261006-001
