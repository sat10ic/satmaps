# RECEIPT - build-graph node S-21 (G2 E7/E8: freeze, untouched validation, stamp decision PREPARED)

Attribution-ID: attr-satmaps-s21-freeze-validation-20261004-sub01
Date: 2026-10-04 (Asia/Calcutta)
Lane: engine only. No product build, no promotion, no spec_loop --record.
Status: E7 executed with records on disk; E8 PREPARED (evidence table + recommendation).
The gates.json stamp decision is NOT made here - the orchestrator adjudicates it as owner.
config/gates.json was NOT modified or versioned (sha256 unchanged, see section 7).

## 1. Deliverables and evidence (absolute paths)

- Engine tool:     C:/Users/satta/Downloads/koreanguy/SatMaps/tools/s21_freeze_validation.py
- Check harness:   C:/Users/satta/Downloads/koreanguy/SatMaps/tools/test_s21_freeze_validation.py
- Freeze snapshot: C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/S21_FREEZE_SNAPSHOT_2026-10-04.json
- Validation pass: C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/S21_VALIDATION_PASS_2026-10-04.json
- Pass sidecar:    C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/S21_VALIDATION_PASS_SIDECAR_2026-10-04.json
- Replay check:    C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/S21_REPLAY_CHECK_2026-10-04.json
- Leakage check:   C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/S21_LEAKAGE_SHIFT_2026-10-04.json
- Engine console:  C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S21_validation_pass_console_2026-10-04.txt
                  (+ tmp/S21_validation_pass_report_2026-10-04.md, tmp/S21_validation_pass_run_2026-10-04.json)
- Harness console: C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S21_harness_final.txt
- Tamper controls: C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S21_tamper_{tally,freeze_hash,replay_count,leak_viol}_result.txt
- Work log row:    C:/Users/satta/Downloads/koreanguy/SatMaps/design/MODEL_WORK_LOG.jsonl
                   (id attr-satmaps-s21-freeze-validation-20261004-sub01, row 771)

## 2. E7 step 1 - the freeze (what is frozen, how the holdout stayed untouched)

S21_FREEZE_SNAPSHOT_2026-10-04.json: sha256 + size + mtime for 22 files, written
BEFORE the pass and re-verified before AND after it (all unchanged, pass record
pre_pass_hash_reverify / post_pass_hash_reverify).

Frozen set (kinds):
- config:   config/gates.json (hashed as evidence only; NOT modified; v1 gross r_geo;
            sha256 ecae99a6ff5bd81dd3cd673fac70a15039e79c9a17c365cd31e5d2ad591297c7,
            equal to the S-18 receipt's recorded value)
- counter:  design/data/CONFIG_COUNTER.json (count 10; kept, no new config registered)
- code:     tools/trade_sim.py, tools/build_edge_table_v2.py, tools/derive_r_clean.py,
            tools/rebuild_s18_net_r_cells.py, tools/s19_cost_ladder_era.py,
            tools/s19_e2b_next_open.py, tools/s20_corporate_actions.py,
            tools/s20_circuit_rules.py, tools/s21_freeze_validation.py
- inputs:   history/trades_16y_r_clean.parquet, history/panel_16y.parquet,
            history/signals_16y.parquet
- artifacts: design/data/EDGE_TABLE_V2_CELLS.json (canonical, read-only),
            EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json, EDGE_TABLE_V2_NET_R_DIFF_2026-10-04.json,
            EDGE_TABLE_V2_COST_LADDER_2026-10-04.json, EDGE_TABLE_V2_ERA_MULTIPLICITY_2026-10-04.json,
            E2B_NEXT_OPEN_2026-10-04.json, S20_CORP_ACTION_QUARANTINE_2026-10-04.json,
            S20_CIRCUIT_BZ_2026-10-04.json

The frozen config is the S-18..S-20 composite ("corrected-v2 candidate"): admission
column net_r_floored; cost form net_r = gross_r - (0.35% + 2 x bucket slippage) x
fill/(fill-stop) with the 0.10-ADR risk floor; engine keep rule ciLo_val > 0 and
n_val >= 250; S-19 overlay (discovery mean > 0 and both validation sub-era means > 0;
BH q=0.10 with collapsed findings; Holm beside it); S-20 rules (CA quarantine branch,
locked-circuit roll, BZ exclusion).

Holdout statement (recorded in the snapshot): the validation split is sessions
>= 2020-01-01 of the frozen parquet (2,971,234 trades). It was not re-tuned after
this freeze - every rule was fixed in S-18/S-19/S-20 before the snapshot; the E7
pass is a single recorded run of the frozen engine on frozen inputs. CAVEAT, recorded
not smoothed (audit F9): the split was already reused across earlier engine runs
(configs #3-#10); "untouched" here means no tuning after THIS freeze, not virgin data.

Freeze revision note: the snapshot was regenerated once after a fix to the CHECKS
part of tools/s21_freeze_validation.py (not the pass part). The snapshot's
previous_snapshot_compare records exactly one changed file between the two freezes
(tools/s21_freeze_validation.py); every engine/config/input hash is identical, and
the single validation pass ran on the frozen engine inputs.

## 3. E7 step 2 - ONE untouched validation pass

Command (single invocation, recorded once; console in tmp/):
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/build_edge_table_v2.py
    --trades history/trades_16y_r_clean.parquet --r-col net_r_floored --counter keep
    --sidecar tmp/S21_validation_pass_sidecar_2026-10-04.json
    --report tmp/S21_validation_pass_report_2026-10-04.md
    --out tmp/S21_validation_pass_run_2026-10-04.json

Result: exit 0, 38s. Tally KEEP 74 / REJECT 458 / INSUFFICIENT 98 (630 cells).
Cell-for-cell comparison against the frozen S-18 net sidecar: 630/630 equal,
max abs diffs n_val 0, mean_val 0.0, ciLo_val 0.0, ciHi_val 0.0 (bit-exact).
Normalized sidecar sha256 (minus "generated"):
  dc857d91cc0ba875862437655885366b72a8175a6c95d55c25683d8d6e0c2762
No tuning after seeing results; nothing was changed because of this pass;
--counter keep so no new config was registered. The pass sidecar is copied to
design/data/S21_VALIDATION_PASS_SIDECAR_2026-10-04.json (sha256 recorded in the pass JSON).

## 4. E7 step 3 - leakage-shift + replay checks

### 4a. Leakage-shift (engine adaptation of master spec sec.11.2: "shifting [a signal]
one session earlier must not change any simulator result dated before the original
effectiveSession"). Spec basis: audit sec.9 item 7; consolidated spec sec.5 E7.

B1 - dedup back-propagation invariance (the simulator's only cross-signal coupling
is episode dedup, tools/trade_sim.should_dedup_episode, window=10 sessions per
sym x family; everything else is computed per signal from its own forward bars):
  70 streams checked, 5,384 decisions compared, 0 violations.
  50 streams skipped by design (collision: a signal already sits at t-1; shift
  would be ambiguous). Tape check: per-stream file order is date-ascending for
  ALL 30,914 streams (the global column is non-monotonic only because the tape is
  sym-blocked), so the replay matches the simulator's own iteration order.

B2 - outcome sensitivity (one-session-early recompute via trade_sim.simulate_one):
  40 targets; 434 shifted rows scored; 0 session-invariant violations (every
  produced row dated t-1; nothing manufactured before it).
  Orig recompute vs recorded rows for the same signals: 469/469 equal.
  Shifted-earlier arm mean delta vs recorded: -0.109R (39 targets with delta;
  21 worse, 18 better; min -1.604, median ~0.000, max +0.706). Direction recorded,
  not smoothed: on this sample the one-session-early arm is on average worse, which
  is consistent with (but not proof of) causal signal timing.

### 4b. Replay spot-check (audit fix list item 7 "replay spot-check")
  276 sampled trades (stride across all 23 row groups, row_status "" and not open;
  136 discovery / 140 validation era; E1 184, E3 82, E2 10) recomputed from
  history/panel_16y.parquet with tools/trade_sim.fill_price + run_policy (imported,
  not reimplemented), cost and 0.10-ADR floor recomputed with the same formulas.
  276/276 rows reproduced EXACTLY: fill, exit, rule, reason, net_r, net_r_floored
  all match; max abs net_r diff 4.44e-16 (float epsilon). 0 mismatches.
  Note: trade_sim.py mtime (2026-09-27) postdates the trades parquet (2026-09-26)
  and the file is untracked in git (no baseline) - the replay is the empirical
  check of that drift risk, and it reproduced every sampled row.

## 5. E8 - EVIDENCE TABLE (every stamp gate) + RECOMMENDATION

Stamp target: config/gates.json v2. Current file: v1, scoring gross r_geo.
"Stamp gate" = a condition from the audit's verdict + minimal fix list.

| # | stamp gate (source) | frozen evidence | result | verdict |
|---|---|---|---|---|
| 1 | Admission column is net_r_floored (audit E1 F1/F2; fix 1) | S-18 rebuild 74/458/98; S-21 pass reproduces 630/630 bit-exact | corrected pipeline scores net_r_floored | PASS for the corrected pipeline; gates.json v1 still scores gross r_geo, so the STAMP TARGET fails as it stands |
| 2 | Costs: survive the validation 2x ladder (F3; fix 2) | S-19: of 74 KEEP, 31 survive 2x declared, 10 survive 2x price-shift, 23 survive 2x dominant-bucket | majority do not survive | FAIL |
| 3 | Era stability (F4; fix 3) | S-19: 45/74 negative in discovery; 29 positive in discovery + both sub-eras; 20 survive era + BH q=0.10 | reproduced exactly (45, 29) | FAIL |
| 4 | Multiplicity control (F6; fix 3) | S-19: BH q=0.10 cells 44 (audit 38), q=0.05 14 (audit 18), Holm 0 (audit 5); normal route 23/15/4; findings route q10 16 / Holm 5 | audit tuple not reproduced by any route/family combination; reconciliation OPEN | FAIL/OPEN - and no FDR control exists in the admission path |
| 5 | E2 fill executability (F5; fix 4; S-02 D1) | S-19 E4: close-fill pooled -0.0040 vs next-open -0.8470; all 7 policies reject at next open | edge does not survive a next-open fill; close-fill execution unproven | FAIL/OPEN (owner question D1) |
| 6 | Corporate actions (F7; fix 5) | S-20 E5: fetch FAILED spot verification (0/6 named ex-dates explained; window outside panel range) -> quarantine branch; 2,523 suspect events; exclusions if applied: 46,625 signals / 250,530 trade rows (68,537 filled); net-KEEP+val overlap 2,345 window / 38 spanning | quarantine documented, NOT applied to a cell rebuild (adjustment_applied=false) | NOT PASSED (partial) |
| 7 | Circuits + BZ (F8/F11; fix 6) | S-20 E6: locked exit bars 9,075 (8.20% of 110,660 E2 stop exits); rolled 9,014; censored 61; roll delta -1.21R mean on affected; BZ 38,311 filled trades excluded (BE kept) | rule implemented and tested, NOT applied to a cell rebuild | NOT PASSED (partial) |
| 8 | Leakage (spec sec.11.2; fix 7) | S-21 B1 0/5,384 violations; B2 0 session violations; replay exact | no leakage found by the runnable test | PASS (detectors not re-run - code-read only) |
| 9 | Replay/reproducibility (fix 7) | pass 630/630 bit-equal; replay 276/276 exact; B2 orig-vs-recorded 469/469 | full reproducibility | PASS |
| 10 | Split hygiene (F9) | validation split reused across configs #3-#10 | recorded caveat | CAVEAT |
| 11 | Seed robustness (F12) | S-19 seed scan: 1x keep set 73 / 74 / 72 at seeds 7 / 42 / 20260926 | cells near ciLo=0 flip with the seed | CAVEAT |
| 12 | Concentration (audit sec.7) | S-18/S-19 reproduce 45 negative-discovery and 29 positive-both exactly; "top-10 six with a sub-era ciLo<=0" not computed (null, OPEN) | concentration risk partially quantified | CAVEAT/OPEN |
| 13 | No promotion (spec; S-21 constraint) | gates.json sha unchanged (ecae99a6...), v1, still sources the canonical gross sidecar; CONFIG_COUNTER 10; no S21 reference in gates.json; harness verifies | nothing promoted | PASS |

### RECOMMENDATION: KEEP NOT SAFE

Retain ENGINE NOT SAFE. Do NOT version or stamp gates.json v2 in this node.
Reasons (evidence above):
1. Gates 2, 3, 4 fail: the majority of the 74 KEEP cells do not survive the 2x
   validation cost ladder (31/74; 10/74 under the price-shift form), 45/74 lose
   money in the discovery decade, and no multiplicity route reproduces the audit's
   own figures (BH 44-vs-38, Holm 0-vs-5 stay OPEN), so the effective false-KEEP
   rate is uncontrolled.
2. Gate 5: the E2 edge is the overnight gap; it does not survive a next-open fill
   (pooled -0.847R; every policy rejects). The close-fill basis (S-02 D1) is still
   an open owner question.
3. Gates 6-7: the corporate-action quarantine and the circuit/BZ rules are
   quantified and tested but NOT applied to a cell rebuild - applying them would
   move results (quarantine touches 250,530 trade rows; the circuit roll costs
   about -1.2R on each affected locked stop exit), so any stamp now would freeze
   known-unapplied corrections out of the numbers.
4. Gate 1: even where evidence passes, gates.json itself still scores gross r_geo;
   the corrected net-R artifact is not the admission source.
What would change the recommendation (minimum path to a future v2 stamp): apply
the S-20 quarantine + circuit/BZ rules in an engine rebuild; put the era-consistency
+ BH q=0.10 (collapsed findings) rules into the admission path; resolve the audit
BH/Holm reconciliation (audit seed + block-SE definition); owner decision on S-02 D1;
then re-freeze, one pass, and the stamp decision again. No silent promotion of any
family/risk/badge; the UI may keep showing "research only - not a measured edge".

## 6. Contradictions (recorded, not smoothed)

- Audit BH q=0.10 44 (measured) vs 38 (audit); Holm 0 vs 5; q=0.05 14 vs 18;
  normal-approx 15 vs 12 / 4 vs 5. Exact reconciliation OPEN (audit seed and
  block-SE definition unstated). Nothing force-matched.
- Audit sec.7 "top-10 six with a sub-era ciLo<=0": not computed, recorded as null
  (open item, carried from S-19).
- F9: the validation split was already reused across configs #3-#10; "untouched"
  is scoped to no-tuning-after-this-freeze.
- F12: bootstrap CIs are seed-dependent; the 1x KEEP set moves 72-74 across seeds.
- trade_sim.py postdates the trades parquet (and is untracked); the replay check
  found no drift on 276 sampled rows + 469 target rows, but this is a sample.
- B2's shifted-arm delta is informational sensitivity, not a leakage proof; the
  10 detectors were not re-run (code-read only, audit sec.2).
- The CA quarantine and circuit roll are NOT applied to a cell rebuild; their
  deltas above are what-if counts from S-20, not new cell results.

## 7. No promotion (verified)

- config/gates.json untouched: sha256 ecae99a6ff5bd81dd3cd673fac70a15039e79c9a17c365cd31e5d2ad591297c7
  before and after; still version 1; provenance.cells_source still
  design/data/EDGE_TABLE_V2_CELLS.json; no "S21" string anywhere in it.
- CONFIG_COUNTER.json count still 10; no s21 config registered; --counter keep used.
- Canonical cells, NET_R sidecars, S-18/S-19/S-20 outputs, tools/trade_sim.py,
  ui/, staging: read-only throughout; hash-verified unchanged where frozen.
- No spec_loop --record; graph node left RUNNING for the orchestrator.

## 8. Verification

Harness (stdlib only):
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s21_freeze_validation.py --full
  -> ALL PASS (52 passed, 0 failed), exit 0 (tmp/S21_harness_final.txt).
  Independent recounts: pass sidecar vs frozen net sidecar (630/630, verdict
  recount 74/458/98), per-row replay recount, B1/B2 recounts, freeze hashes
  (--full hashes all 22 files including the three parquet inputs), gates.json sha
  equals snapshot equals S-18 receipt value, CONFIG_COUNTER 10, no S21 reference
  in gates.json, work-log row present.
Negative controls (tampered copies -> exit 1, tmp/S21_tamper_*_result.txt):
  pass tally 74->75 rc 1; freeze snapshot gates hash flipped rc 1; replay
  fill_matches 276->275 rc 1; leakage B1 violations 0->1 rc 1.

## 9. Limitations and open items

- E7 proves process hygiene + reproducibility, not profitability. The evidence
  table's FAIL gates are the substantive finding.
- Audit F9/F12 caveats above; audit reconciliation OPEN; sec.7 top-10 check not
  computed (null).
- Detectors not re-run; E2 close-fill executability unproven (D1 open);
  corporate actions unadjusted (quarantine log only); circuits/BZ not applied.
- The freeze snapshot's script hash is the post-fix tooling version (see the
  revision note in section 2); engine/config/input hashes are identical across
  both freezes.
- Delivered as research evidence only. Orchestrator audit and graph recording
  are required; this receipt does not claim S-21 closure and does not decide the
  stamp - it recommends KEEP NOT SAFE for the owner to adjudicate.
