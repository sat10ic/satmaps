# RECEIPT - build-graph node S-23 (G2/G3 - burst forward-return validation)

Attribution-ID: attr-satmaps-s23-burst-forward-20261004-sub01
Date: 2026-10-04 (Asia/Calcutta)
Lane: engine only. No product build, no promotion, no spec_loop --record.
Status: burst forward-return study on disk; keep-rule decision recorded; burstValidated
retained false (recommendation recorded; no change made - the field lives in the
off-limits builder, build_theme_matrix.py:9825, and this lane does not promote).

## 1. Deliverables and evidence (absolute paths)

- Engine:           C:/Users/satta/Downloads/koreanguy/SatMaps/tools/s23_burst_forward.py
- Check harness:    C:/Users/satta/Downloads/koreanguy/SatMaps/tools/test_s23_burst_forward.py
- Result JSON:      C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/S23_BURST_FORWARD_RETURNS_2026-10-04.json
- Engine console:   C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S23_burst_console.txt
- Check output:     C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S23_check_final.txt
- Negative controls:C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S23_tamper_era_result.txt
                    C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S23_tamper_event_result.txt
                    C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S23_tamper_denom_result.txt
                    C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S23_tamper_bh_result.txt
                    (+ tampered copies under tmp/S23_tamper/)
- Work log row:     C:/Users/satta/Downloads/koreanguy/SatMaps/design/MODEL_WORK_LOG.jsonl
                    (id attr-satmaps-s23-burst-forward-20261004-sub01)

## 2. Method (every parameter traced; nothing invented)

- The burst decision uses the ACTUAL `compute_group_burst` lifted verbatim from
  build_theme_matrix.py (read-only; the same lift pattern as the repo's own
  _sb_test_burst.py). The builder was never executed and never modified.
- Reconstruction on the frozen panel (history/panel_16y.parquet, 6,920,537 rows):
  552,525 group-session combos (session x sub-industry) over 3,953 sessions.
  Members = panel rows mapped to a sub-industry via the CURRENT screener workbook
  ('screener_symbols' sheet) + screener_industries.json hierarchy; the GATEA fill
  files (symbol_taxonomy_fill.jsonl / screener_symbol_join_report.json) are absent
  in this checkout - recorded, not fabricated.
  Coverage: discovery 41.7% of rows / 850 symbols; 2020-22 51.9% / 1,089;
  2023-26 52.9% / 1,329. Membership is current, NOT point-in-time (S-24 scope).
- Member fields as-of t (all causal): rvol20 (panel column; 20-session prior
  baseline), c% = round(100*(close/prev_close-1),2) (the builder's own form),
  thrust = rvol20>=2.0 AND c%>=max(4.0, 1.5*adr20_pct) with the builder's 2.5
  fallback, eligible_n = members with adtv20_inr/1e7 >= 2.0 Cr (builder :9712).
- Events: burstState == "BURST" (the builder's size-aware trigger: n>=6 and
  burst_n >= max(3, ceil(n*0.25)) and (thrust_n >= 2 or frac_up5 >= 0.25)).
  2,508 events: discovery 1,127 / 2020-22 803 / 2023-26 578.
- Forward outcomes (percent): fwd5, fwd10, fwd20 computed the house way
  (100*(close[t+k]/close[t]-1) within the member's own panel series,
  build_history_panel.py:987); fwd21 taken from the panel column for horizon
  reconciliation with the tape; adverse excursion = mae21 (panel column: min low
  over the next 21 rows vs close t).
- Denominators per horizon: scored / censored (no k-th future row: data end or
  delisting) / missing (finite gap). Incomplete horizon is EXCLUDED and counted,
  never treated as zero. fwd20: 30,250 scored / 148 censored / 0 missing of
  30,398 member slots across events.
- Eras: discovery < 2020-01-01; validation sub-eras 2020-2022 and 2023+ (S-19 /
  audit sec.7 boundaries).
- Bootstrap: 2,000 draws, seed 42, 90% two-sided calendar-month blocks, p floored
  at 1/2000 (S-19 conventions). Seed scan at 7 / 42 / 20260926 (audit F12).
- Ablation (audit F10 context): same-session baseline = the session's mapped
  members EXCLUDING the members of that session's burst groups; per-event delta =
  event member mean - same-session baseline mean (paired ablation).
- Keep rule (S-21/S-22 Lab rule): ciLo_val > 0 AND n_val >= 250. n_val is the
  validation EVENT count (1370); the member-count interpretation (17,940 scored)
  is recorded alongside and agrees.
- Multiplicity: BH q=0.10 across sub-industries on pooled validation event means
  of fwd20, bootstrap-p route and normal-approx route (block SE = clustered
  variance of the mean), with the family minimum-events choice shown as a
  sensitivity (1 / 10 / 30) and the expected false count at q=0.10 recorded.

## 3. Results

### 3a. Pooled event means (all members, equal weight per event; percent)

| metric    | discovery | 2020-22 | 2023-26 | val CI [lo, hi]      | p(one) |
|-----------|-----------|---------|---------|----------------------|--------|
| fwd5      | +0.9409   | +1.8650 | +0.4896 | [+0.8119, +1.7031]   | 0.0005 |
| fwd10     | +1.2607   | +3.6120 | +0.7353 | [+1.5139, +3.2226]   | 0.0005 |
| fwd20     | +1.9239   | +5.2823 | +1.9632 | [+2.3541, +5.2737]   | 0.0005 |
| fwd21     | +1.9388   | +5.4047 | +2.1400 | [+2.4844, +5.4756]   | 0.0005 |
| mae21     | -9.9298   | -9.2104 | -8.7268 | [-9.8069, -8.3380]   | 1.0    |

Adverse excursion dwarfs the mean return (~ -9 to -10 percent vs ~ +2 percent at
20 sessions). The mae21 "keep" is not applicable (it is negative by construction).

### 3b. Ablation - same-session delta (fwd20, all members)

| era       | delta mean |
|-----------|------------|
| discovery | +0.2413    |
| 2020-22   | +0.1842    |
| 2023-26   | -0.4675    |
| validation CI | [-0.4982, +0.3727], p(one) 0.632 |

The pooled positive mean is NOT distinguishable from the same-session average:
the ablation FAILS (ciLo -0.4982 < 0; 2023-26 delta negative). Reading the two
together (recorded, not smoothed): the burst states sit on sessions/names whose
forward returns are about the session's own average; the burst adds no measured
increment over that average in this reconstruction.

### 3c. Other arms (fwd20)

- Firing members only (rvol20 >= 3): val ciLo +1.3376 (passes alone) but 2023-26
  ciLo -0.0287 (includes 0) and discovery +1.3683 / 2020-22 +3.7841 / 2023-26
  +1.5417 - the firing subset is not era-consistent at the margin.
- No-BZ arm: val ciLo +2.3272 (same direction as all-members; BZ member rows in
  events = 70 - BZ is not what drives this).

### 3d. Multiplicity (BH q=0.10 across sub-industries, pooled validation fwd20)

| family (min events) | m  | survivors bootstrap | survivors normal | expected false |
|---------------------|----|---------------------|------------------|----------------|
| >= 1 (>= 2 months)  | 76 | 30                  | 30               | 7.6            |
| >= 10               | 52 | 31                  | 30               | 5.2            |
| >= 30               | 12 | 10                  | 9                | 1.2            |

Substantially more groups survive than the expected false count, on both routes.
This is the pooled-mean effect again (not baseline-adjusted per group); the
ablation above is the counterweight. Both are recorded.

### 3e. Seed scan (audit F12; pooled validation fwd20 ciLo)

seed 7 -> 2.3711; seed 42 -> 2.3541; seed 20260926 -> 2.3144. Stable at the
margin; the mechanical pass does not depend on the seed.

### 3f. Reconstruction cross-checks (inside the engine)

- Vectorized recompute vs the lifted compute_group_burst: 0 mismatches on
  burstN / thrustN / flowUpFrac / burstMinFire / burstState over all 552,525
  combos.
- fwd5/fwd10 recompute vs the panel's stored columns: 0 mismatches above 1e-2
  (max abs diff 0.00097656 = float32 storage epsilon; the panel stores float32).

### 3g. Keep-rule decision (RECORDED before any burstValidated change)

- Primary metric fwd20 (all members): n_val 1370 events (>= 250), ciLo_val
  +2.3541 (> 0), era-consistent (all three era means > 0) -> rule mechanics PASS.
- Ablation: FAIL (ciLo -0.4982). Firing arm 2023-26 ciLo -0.0287 (marginal FAIL).
- Multiplicity: 31/52 survivors vs 5.2 expected (recorded; not a pass criterion
  in the rule).
- DECISION (as recorded in the JSON): verdict "PASS" on the rule mechanics, with
  the recommendation: retain burstValidated=false pending owner/orchestrator
  adjudication of the split evidence; any change remains an owner/orchestrator
  decision - NO promotion in this lane. burstValidated in the builder is still
  False and was not touched (build_theme_matrix.py is off-limits to this lane).

## 4. Contradictions vs the audit (recorded, NOT smoothed)

- The 2026-09-27 audit publishes NO burst forward-return numbers. Its contexts
  are recorded beside this study's analogous measures, never force-matched:
  F6 (532 net-R cells: BH q=0.05 18 / q=0.10 38 bootstrap; normal 12; Holm 5;
  ~26.6 expected false keeps) vs this study's burst-event family (different unit
  of analysis). F11 (BZ: 38,367 filled trades in the audit; 70 BZ member rows in
  burst events here; no-BZ arm similar). F7 (unadjusted prices) applies here to
  fwd/mae. F10: this node IS the forward test the audit said did not exist for
  the burst feature. F12: seed scan recorded above.
- Horizon wording: the node says 5/10/20-session; the repo tape records 5/10/21
  (fwd21). Both fwd20 (house-style recompute) and fwd21 (panel column) are
  reported; neither is presented as the other.
- Pooled PASS vs ablation FAIL: both are on disk; the receipt does not pick a
  winner - it records that the mechanical rule passes while the same-session
  ablation does not, and that the difference is the session average itself.
- Membership is CURRENT, not point-in-time; industry reclassification moves
  historical members (S-24 scope). Coverage 41.7-52.9% of panel rows.
- Burst events cluster in time (79 validation months); month-block CIs capture
  within-month clustering only (audit sec.6 dependence note).
- S-20 rules (CA quarantine / circuit roll / BZ exclusion) NOT applied - frozen
  state (S-21 gates 6-7); the no-BZ arm is the only BZ sensitivity computed.

## 5. Completion-pass fixes and disclosures (all found by the check harness)

1. First engine run mis-addressed rows: `df[masked].groupby(...).indices` returns
   positions into the FILTERED frame, and the first version indexed the full
   arrays with them. The harness's independent per-event recounts caught it
   (values mismatched); fixed by remapping through np.flatnonzero(masked).
   The first run (640 events) is superseded by the corrected run (2,508 events);
   both consoles remain on disk (tmp/S23_burst_console.txt holds the final one).
2. eligible_n compared adtv20_inr (INR) against the crore floor; fixed to
   adtv20_inr/1e7 >= 2.0. Field-only fix (eligible_n is reported, never used in
   the burst trigger); event set unchanged.
3. The fwd recompute vs the panel uses a 1e-2 tolerance because the panel stores
   float32 (max observed abs diff 0.00097656); recorded in the JSON.

## 6. Verification

- tools/test_s23_burst_forward.py -> ALL PASS (45/45 checks), exit 0
  (tmp/S23_check_final.txt). Independent of the engine's own claims:
  burst-set recount on 6 sampled sessions via a pure-python reimplementation of
  the burst decision over raw panel rows (exact match incl. burstN/thrustN/
  flowUpFrac/min-fire/eligible); fwd20 recounts on 18 sampled events recomputed
  from raw closes (plus fwd5/10/21/mae21 vs the stored columns); same-session
  baseline-delta recounts; pooled + per-group bootstrap re-drawn with
  numpy default_rng(42) (exact CI/p match, incl. seeds 7 and 20260926); BH
  survivor counts recomputed on both routes for all three family minima;
  denominator partitions; no-NaN scan of the whole JSON; gates.json sha256
  unchanged and equal to the S-21 recorded value; trade_sim.py sha unchanged;
  no S23 reference in gates.json; CONFIG_COUNTER still 10; work-log row present.
- Negative controls (tampered JSON copies -> exit 1, tmp/S23_tamper_*_result.txt):
  era event count +1; a sampled event fwd20 mean +0.5; fwd20 denominator
  scored +1; BH survivor count -1. Each must FAIL the corresponding check.
- No promotion: config/gates.json sha256
  ecae99a6ff5bd81dd3cd673fac70a15039e79c9a17c365cd31e5d2ad591297c7 unchanged
  (v1); tools/trade_sim.py sha256 5c1a03ed... unchanged; build_theme_matrix.py
  read/lifted only (sha recorded in the JSON, not modified); canonical
  EDGE_TABLE_V2_* artifacts, ui/ and staging untouched; no spec_loop --record.

## 7. Limitations and open items

- No edge is claimed anywhere; this is a validation study of an observational
  feature. burstValidated stays false unless the orchestrator/owner adjudicates
  otherwise on this evidence.
- Membership coverage 41.7-52.9% of rows (current workbook; delisted/unmapped
  names excluded) -> group sizes smaller than the live payload's; the trigger
  scales with membership so the reconstruction is self-consistent but not
  identical to live counts.
- Unadjusted prices (audit F7) and the house within-symbol fwd convention apply
  to every number; S-20 corrections are not applied (frozen state).
- The lifted function is executed as-is; its thrust input uses the panel's
  adr20_pct as the ADR proxy (the builder's unidesk adr() module is absent in
  this checkout) - recorded, not smoothed.
- Events are equal-weighted; no costs, no portfolio construction, no entry/exit
  net-R study on burst names (that would be a separate node).
- Bootstrap draws are seed-dependent (audit F12); the seed scan quantifies the
  movement (2.31-2.37 on the primary ciLo).
- Delivered as research evidence only. Orchestrator audit and graph recording
  are required; this receipt does not claim S-23 closure.
