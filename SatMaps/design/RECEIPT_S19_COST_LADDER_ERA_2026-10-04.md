# RECEIPT - build-graph node S-19 (G2 E2/E3/E4: cost ladder, era+multiplicity, E2b next-open)

Attribution-ID: attr-satmaps-s19-cost-ladder-era-20261004-sub02
Date: 2026-10-04 (completion pass over the sub01 prior artifacts; verified, not rebuilt)
Lane: engine only. No product build, no promotion, no spec_loop --record.
Status: all three steps executed with result files; contradictions recorded, not smoothed.

## Deliverables and evidence (absolute paths)

- Engine (E2/E3):   C:/Users/satta/Downloads/koreanguy/SatMaps/tools/s19_cost_ladder_era.py
- Engine console:   C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S19_ladder_console.txt
- E2/E3 outputs:    C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/EDGE_TABLE_V2_COST_LADDER_2026-10-04.json
                    C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/EDGE_TABLE_V2_ERA_MULTIPLICITY_2026-10-04.json
- E4 script:        C:/Users/satta/Downloads/koreanguy/SatMaps/tools/s19_e2b_next_open.py
- E4 console:       C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S19_e2b_console.txt
- E4 output:        C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/E2B_NEXT_OPEN_2026-10-04.json
- Check harness:    C:/Users/satta/Downloads/koreanguy/SatMaps/tools/test_s19_cost_ladder_era.py
- Harness evidence: C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S19_harness_final.txt
                    C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S19_harness_on_buggy_e4.txt  (negative control, pre-fix E4 state)
                    C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S19_tamper_era_q10_43.json   + tmp/S19_tamper_era_result.txt
                    C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S19_tamper_ladder_2x_flag.json + tmp/S19_tamper_ladder_result.txt
- Determinism:      C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S19_determinism_run2.txt / tmp/S19_determinism_run3.txt
- Pre-fix E4 kept:  C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S19_e2b_console_buggy_nan_20261004.txt
                    C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S19_e2b_output_buggy_nan_20261004.json
- Prior console:    C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S19_ladder_console_prior_20261004_1527.txt

## Method (parameters read from spec/audit/simulator; nothing invented here)

- Split: validation >= 2020-01-01; sub-eras 2020-01-01..2022-12-31 and 2023-01-01..data end.
- min episodes 250; 90% two-sided calendar-month block CI; n_bootstrap 2000; seed 42;
  round trip 0.35% + 2 x bucket slippage per side (trade_sim table); p floored at 1/2000.
- E2 arms: 1x net_r (already inside net_r), 2x declared (primary, simulator cost form),
  2x price-shift (secondary, slippage_ladder form), 2x dominant-bucket (audit reconciliation,
  every row charged the cell's dominant bucket rate).
- E3: discovery mean > 0 AND both validation sub-era means > 0; BH q=0.10 across cells;
  correlated 7-policy variants collapsed into one finding (family, regime, style).
- E4: fill = next session open after the signal day; exit RE-WALKED with
  tools/trade_sim.run_policy on forward bars; stop unchanged (plan level); risk =
  next_open - stop; cost and 0.10-ADR floor recomputed on the new risk; HORIZON 70;
  rows whose next open is at or below the stop are dropped and counted (tradability
  question, not modelled as filled). D1 (owner closing-price execution) stays OPEN.

## E2 - validation-split month-block 2x cost ladder (net R)

On the S-18 74 KEEP cells (and identical over all 532 testable cells):
  survive 1x (net_r as recorded) : 74
  survive 2x (declared cost form): 31
  survive 2x (price-shift form)  : 10
  survive 2x (dominant-bucket)   : 23
Every row charged its own bucket rate (the primary arms); dominant-bucket variant is the
audit-reconciliation arm (tools/slippage_ladder.py charged dominant rates - audit F3).

## E3 - era sign consistency + multiplicity (BH q=0.10, findings collapsed)

S-18 KEEP population (74): 29 positive in discovery + both sub-eras; 45 negative/zero in
discovery; 20 survive era consistency AND BH q<=0.10. All testable (532): 30 all-three-
positive, 20 era+BH survivors.

Multiplicity, both routes recorded side by side (neither presented as the audit's):
  family   route                        m    q10  q05  Holm
  cells    bootstrap p (floor 1/2000)   532  44   14   0
  cells    normal approx (mean/blocksE) 532  23   15   4
  findings bootstrap p                 76   16   -    5
  findings normal approx               76   11   -    4

F12 seed scan of the 1x keep test (recorded in the E2 output): seed 7 -> keep 73 (flips
0 in / 1 out), seed 42 -> 74 (0/0), seed 20260926 -> 72 (1/2). The 1x KEEP set is
seed-sensitive at the margin; seed 42 is the recorded CI seed.

## E4 - E2b exact next-open beside close-fill E2 (no promotion)

Pooled P1/P6/P7, validation (all E2 rows, month-block CI):
  close-fill: n 64,126  mean -0.0040  CI [-0.1236, +0.1057]
  next-open : n 63,855  mean -0.8470  CI [-1.4538, -0.3309]   delta -0.8430R
Per policy (close -> next-open, all next-open REJECT at ciLo>0):
  P1 -0.0411 -> -0.8869 | P2 +0.0277 -> -0.8210 | P3 -0.0187 -> -0.8602 | P4 +0.0019 -> -0.8520
  P5 -0.0377 -> -0.8830 | P6 +0.1740 -> -0.6952 | P7 -0.1433 -> -0.9574
Sub-era split (P1/P6/P7; sum of n_next_open == pooled, 33,924 + 29,931 = 63,855):
  2020-2022: close +0.2174 (n 34,086) -> next +0.0174 (n 33,924), delta -0.1999
  2023-2026: close -0.2552 (n 30,040) -> next -1.8268 (n 29,931), delta -1.5716
Denominators: 301,513 next-open rows scored (149,427 in validation); excluded below risk
floor 742, open at/below stop 6,181, still open at horizon 1,468; close read skipped
3,463,269 non-finite R values (counted, not silent). Direction agrees with the audit's
D1 finding (E2's edge mostly does not survive a next-open fill); magnitudes are NOT the
audit's KEEP-only figures because this pool is ALL E2 rows and the exits are re-walked
(the audit's arm kept recorded exits) - compared by direction only, never asserted equal.
The audit reconciliation target (KEEP close 0.291 -> next-open 0.013) is recorded inside
the E4 output as a target, not as an equality claim.

## Contradictions vs the audit (RECORDED, NOT SMOOTHED)

Headline, as printed by the engine console and kept as-is:
  BH q=0.10 across 532 testable cells: 44  (audit published 38)
  Holm 0.05 (bootstrap route, cell family): 0  (audit 5)

Full sec.6 crosscheck (in E3_era_multiplicity.audit_crosscheck of the era output):
  BH q=0.05 bootstrap p   audit 18 -> measured 14 (cell family, seed 42, p floored)
  BH q=0.10 bootstrap p   audit 38 -> measured 44 (cell family)
  BH q=0.05 normal approx audit 12 -> measured 15 (cell family)
  Holm 0.05 normal approx audit 5  -> measured 4 (cell) and 4 (finding)
  Holm 0.05 bootstrap     audit not stated -> measured 0 (cell); 5 (finding)
  F4 negative-in-discovery (45) and sec.7 positive-in-both (29): both reproduce exactly.
  sec.7 top-10 six with a sub-era ciLo<=0: not computed, recorded as null (open).

Best-effort explanation (recorded, NOT resolved; exact reconciliation OPEN):
  - This rebuild reproduces the seed-42 net-R cell family bit-for-bit against the S-18
    sidecar (n, mean, both CI bounds), so the means match the audit's; the deltas are a
    p-value ROUTE and FAMILY question, not arithmetic.
  - The bootstrap p depends on the audit's own (unstated) seed for its throwaway mt.py
    pass, and on whether the p is floored before or after BH; many cells sit on the
    1/2000 floor, so tie order moves q-values.
  - The audit does not state its block-SE definition behind the normal route, nor its
    exact testable-cell universe / multiplicity family per figure. This rebuild reports
    cells (532) and collapsed findings (76) separately on both routes; no combination
    was found that reproduces the full audit tuple, and nothing was force-matched.
  - Exact reconciliation stays OPEN until the audit's seed and SE definition surface.

## Completion-pass fixes and disclosures (prior art touched, with reasons)

Engine (tools/s19_cost_ladder_era.py), minimal:
  1. seed_scan (audit F12) was computed but never serialized or printed; now recorded as
     E2_cost_ladder.seed_scan_1x_keep_test + printed. Its lookups also used a flattened
     6-tuple key against the ((family,regime,style,policy), era, arm) accumulator, so it
     silently returned all zeros; keys fixed. Real numbers now recorded (see above).
  2. Outputs regenerated twice after the fix; exit 0 both times; normalized-JSON sha256
     (minus the "generated" stamp) byte-equal across runs:
     ladder 350825fc01d3319d51ffb9a105bf10da670ed3121ba64d9504cd40463bee83fb,
     era    1ff301ae0e6ad0236839a4854008ab8581d1b83cb8caa60e18d2ad144af733f6.

E4 (tools/s19_e2b_next_open.py), minimal, disclosed because the first E4 run shipped
close-fill means of +NaN:
  3. Close-fill join bug: `keys` was built by a set comprehension reading `s` from the
     enclosing loop's scope, collapsing to the LAST row's month - the close arm read one
     month only (verified: its n equaled exactly the 2020-06 row count, 7,148/policy).
     Fixed to set(base). Close-fill now spans all scored (policy, month) keys.
  4. NaN-vs-null bug: the trades artifact stores excluded net_r_floored as NaN, not null,
     so `r is None` let NaN rows into every close sum. Fixed with the engine's own
     is_finite filter; skips counted (3,463,269 main read).
  5. Chunk-counter bug: counters.update(cnt) across multiprocessing chunks kept only the
     last chunk (console/JSON said 32,014 scored; truth 301,513). Now accumulated.
  6. Sub-era block: era_of() mislabelled discovery rows into "validation_2023_2026" (and
     had the same NaN leak); discovery now returns None (skipped), finite filter added,
     skips counted. Sub-era next-open n now partitions the pooled figure exactly.
  No silent NaNs remain anywhere in the E4 output (harness scans the whole file).

## Verification

- tools/test_s19_cost_ladder_era.py -> ALL PASS (27/27), exit 0. Stdlib-only; independent
  recomputation: full recount of E2/E3 counts, ladder/era booleans re-derived from the
  recorded numbers, BH/Holm re-implemented and recomputed from recorded p-values on both
  families and both routes, finding collapse re-derived (76 groups, sum n_variants 532),
  partitions (630 = 532 + 98), source sha256 freshness, no-promotion checks on gates.json
  (read-only), F12 seed scan, console headline, E4 guard (no NaN/inf, denominator sums,
  sub-era partition). Bootstrap draws themselves are NOT re-drawn (stdlib-only harness;
  needs numpy + the parquet) - stated, not hidden.
- Negative controls (prove the gate can fail): tampered era q10 44->43 -> exit 1; tampered
  ladder 2x flag -> exit 1; pre-fix E4 NaN state -> exit 1 (tmp/S19_harness_on_buggy_e4.txt).
- No promotion: config/gates.json still sources design/data/EDGE_TABLE_V2_CELLS.json
  (KEEP 172); none of the S-19 output filenames referenced by it; both S-19 outputs carry
  the no_promotion statement. Canonical cells, NET_R sidecars/diffs, ui/ and staging
  untouched.

## Limitations and open items

- Audit reconciliation OPEN (see above): seed/SE definition unstated; not force-matched.
- sec.7 top-10 "six with a sub-era ciLo<=0" not computed (recorded null).
- E4 close-fill arm shares (policy, month) keys, not rows: its n is the recorded finite
  net_r rows (64,126 pooled P1/P6/P7) vs 63,855 scored next-open rows; the residual
  difference is the next-open gate drops. Direction is the finding.
- Bootstrap CIs are seed-dependent (audit F12); seed scan quantifies the movement.
- S-02 D1 remains an owner question; no E2 promotion anywhere.
- Corporate actions (F7), locked circuits (F8), BZ (F11) remain S-20 scope and would move
  both E4 arms.
