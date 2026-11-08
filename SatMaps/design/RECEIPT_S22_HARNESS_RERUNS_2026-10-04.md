# RECEIPT - build-graph node S-22 (G3 - harness repair + high-impact reruns on corrected engine)

Attribution-ID: attr-satmaps-s22-harness-reruns-20261004-sub01
Date: 2026-10-04 (Asia/Calcutta)
Lane: engine only. No product build, no promotion, no spec_loop --record.
Status: harness repaired; 4 high-impact reruns recorded on the corrected-v2 composite
engine; check harness ALL PASS (52/52, exit 0) + 4 negative controls (exit 1).
Node left RUNNING for the orchestrator to audit + record.

## 1. Deliverables and evidence (absolute paths)

- Repaired harness:  C:/Users/satta/Downloads/koreanguy/SatMaps/tools/lab_harness.py
- Check harness:     C:/Users/satta/Downloads/koreanguy/SatMaps/tools/test_s22_harness_reruns.py
- Rerun outputs:     C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/S22_ROW01_POLICY_P1P7_2026-10-04.json
                     C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/S22_ROW29_SETUP_AGE_2026-10-04.json
                     C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/S22_ROW31_CONFLUENCE_2026-10-04.json
                     C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/S22_ROW41_OVERLAY_CB_2026-10-04.json
- Ledger:            C:/Users/satta/Downloads/koreanguy/SatMaps/design/lab/ledger.jsonl (7 S22 rows appended)
- Split instrument:  C:/Users/satta/Downloads/koreanguy/SatMaps/design/lab/split_usage.jsonl (7 lines)
- Result MDs:        C:/Users/satta/Downloads/koreanguy/SatMaps/design/lab/results/row_01.md
                     C:/Users/satta/Downloads/koreanguy/SatMaps/design/lab/results/row_29.md
                     C:/Users/satta/Downloads/koreanguy/SatMaps/design/lab/results/row_31.md
                     C:/Users/satta/Downloads/koreanguy/SatMaps/design/lab/results/row_41.md
- Config:            C:/Users/satta/Downloads/koreanguy/SatMaps/design/lab/rows/41.json (new overlay test)
                     rows 01/29/31 unchanged.
- Consoles:          C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S22_row01_console.txt
                     C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S22_row29_console_fixed.txt
                     C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S22_row31_console_fixed.txt
                     C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S22_row41_console_final.txt
                     C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S22_row29_console.txt (pre-fix, bug)
                     C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S22_row31_console.txt (pre-fix, bug)
- Check output:      C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S22_check_final.txt
- Tamper controls:   C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S22_tamper_ledger_result.txt
                     C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S22_tamper_row01_result.txt
                     C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S22_tamper_row41_result.txt
                     C:/Users/satta/Downloads/koreanguy/SatMaps/tmp/S22_tamper_split_result.txt
                     (+ tampered copies under tmp/S22_tamper/)

## 2. Harness repairs (what changed, why)

1. F9 split-reuse instrumentation (audit: 7 edge-table runs #3-#9 reused the 2020+
   split). Every validation-scoring run now appends one line to
   design/lab/split_usage.jsonl and prints the recorded reuse count; the ledger,
   result MD and JSON carry split_reuse_count. Reuse is instrumented, not hidden.
2. F12 seed-dependence scan. The keep test is re-run under seeds 7 / 42 / 20260926
   (seed 42 = recorded CI seed); per-cell ciLo/keep flags, keep counts and flips
   in/out are recorded in the MD/JSON/ledger. Base-seed recompute vs the harness's
   own verdicts: 0 mismatches.
3. P1-P7 regression (spec sec.9 G3). The policy study now verifies ALL 7 exit
   policies x the 3 self-check groups against the frozen net sidecar
   design/data/EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json (read-only): exact n,
   mean/CI within 1e-9 -> 21/21 cells match.
4. Hand arithmetic (spec sec.9 G3). Every reported cell mean is independently
   recomputed from the raw records (pure Python sum/count); max abs diff 0.0
   (row 1, 630 cells), 2.8e-16 (row 29), 1.7e-16 (row 31).
5. Overlay path un-stubbed (was FAIL-CLOSED): real execution via
   tools/lab_overlays.py; R-based metrics + month-block CI on r_weighted + a
   no-look-ahead perturbation test.
6. Ledger now carries row/session/n/CI/verdict + engine tag + split_reuse_count +
   seed-scan summary (session_min, session_max, n_val, meanR, ciLo, ciHi, verdict).
7. Interrupted-harness join bug (found and repaired this node): the signals `date`
   column is date32 (datetime.date objects) while the trades tape keys `session` as
   'YYYY-MM-DD' strings, so the row-29/31 joins silently missed 100% of rows (the
   old 2026-09-27 row-29 ledger recorded n_val=0/INSUFFICIENT). Repaired with ISO
   normalization on both sides + a fail-closed guard on a 100% miss + join_miss
   recorded in ledger/JSON. The first (buggy) S-22 runs remain in the ledger as
   honest history; the corrected reruns follow them.

## 3. Reruns on the corrected engine (results)

Engine: corrected-v2 composite (net_r_floored; keep rule ciLo>0 & n_val>=250;
validation 2020-01-01..2026-09-18; 2,971,234 trades). S-20 rules NOT applied
(frozen state; S-21 gates 6-7).

Row 1 - policy self-check + P1-P7 + seed scan (reuse #1):
  tally KEEP 74 / REJECT 458 / INSUFFICIENT 98 (matches S-18/S-21);
  3/3 V4 check cells exact; 21/21 P1-P7 sidecar cells exact;
  seed scan keep: seed 7 -> 73 (1 out / 0 in), seed 42 -> 74 (0/0),
  seed 20260926 -> 73 (2 out / 1 in).

Row 29 - setup-age buckets (first real result after the join fix; reuse #4):
  d1 n 2,373,591 mean -0.1707 ciLo -0.2190 REJECT
  d2 n 498,352   mean -0.0537 ciLo -0.0984 REJECT
  d3 n 99,291    mean -0.3415 ciLo -0.9024 REJECT
  (d1+d2+d3 = 2,971,234; setup_age domain on the tape is 1..3 only, so "d10+"
  cannot occur.) Hypothesis "R decays with setupAge; peak around d2-d4": d2 is the
  least negative bucket; NO bucket KEEPs - the hypothesis is not confirmed here.

Row 31 - confluence (reuse #5):
  1  n 1,381,576 mean -0.1946 ciLo -0.2556 REJECT
  2  n 1,138,899 mean -0.1120 ciLo -0.1585 REJECT
  3+ n 450,759   mean -0.1538 ciLo -0.2812 REJECT

Row 41 - overlay test, lab_overlays.circuit_breaker(loss_streak_n=3,
cooldown_sessions=5) on a stride-20 sample (reuse #7):
  n 148,562; blocked 148,200 (99.76%); sum r_weighted -12.4807R;
  mean r_weighted -0.000084 CI [-0.000248, 0.0]; mean r_net (no overlay) -0.1692R;
  max drawdown (exit-ordered cum R) -93.2383R; no-look-ahead violations 0/74,303
  compared; verdict TEST-OK.

## 4. Verification

- tools/test_s22_harness_reruns.py -> ALL PASS (52 checks), exit 0
  (tmp/S22_check_final.txt). Independent, from the recorded artifacts + tape:
  full tape recount (2,971,234 validation rows); 21/21 P1-P7 matrix cells n/mean
  recomputed AND matched to the frozen sidecar; row-29/31 bucket n/mean
  recomputed; row-41 stride sample, r_weighted arithmetic, business-day exit
  dates and max drawdown recomputed; ledger verdicts/means vs recount;
  seed-scan arithmetic recomputed from per-cell flags; split-count consistency;
  P8/P8h/P6 fixtures vs trade_sim.run_policy with hand-computed expectations +
  future-bar perturbation invariance; gates.json sha; sidecar sha.
- Negative controls (tampered copies -> exit 1, tmp/S22_tamper_*_result.txt):
  ledger meanR flip -> FAIL; row01 seed count 73->70 -> FAIL; row41 r_weighted
  truncated -> FAIL; split_usage line dropped -> FAIL.
- No promotion: config/gates.json sha256 ecae99a6ff5bd81dd3cd673fac70a15039e79c9a17c365cd31e5d2ad591297c7
  unchanged (v1, still sources the canonical gross sidecar); CONFIG_COUNTER count
  still 10; no S22/S-22 string in gates.json; canonical EDGE_TABLE_V2_CELLS.json
  untouched; tools/trade_sim.py NOT modified by this node (sha256
  5c1a03ed8bdaab45224d73f2146159e98f6e152db3ac1fcd3820f69acf27c3a6); the 1.5
  multiplier and signed denominators were not touched (trade_sim is read-only in
  this lane and was not edited).

## 5. Contradictions / unknowns (recorded, not smoothed)

- S-19 receipt records the seed-20260926 keep at 72 (flips "1/2"); this scan
  measures 73 (2 out / 1 in) on the same 74-cell net population. S-19's own flip
  tuple does not reconcile with its recorded 72 under either flip order; exact
  reconciliation OPEN. Direction agrees: the KEEP set is seed-sensitive at the
  margin (72-74 across seeds).
- circuit_breaker sticky lock: 99.76% of sampled entries blocked. Code-level
  cause (read, NOT modified): every loss exit while a >=3-loss streak is alive
  re-arms lock_release_session_count = len(seen_dates) + cooldown_sessions, so the
  breaker ratchets. Whether that is intended (hard breaker) or a defect is OPEN;
  S-22 records it and does not fix another lane's overlay file.
- wider_check.py: NOT FOUND anywhere in the repo (bounded search incl. git
  history). The orchestrator invariant "legacy roman pins 4578/4579/4599 in
  wider_check.py must not regress" is UNVERIFIABLE here: no such file exists to
  regress, and none was fabricated or created. If it lives outside this repo,
  nothing in this node touched it.
- exit_date approximation (entry + hold_days + 2 business days, weekend-start
  rolled forward per numpy semantics; NSE holidays not modelled) is an
  approximation; the +2 buffer delays outcome knowledge (conservative for
  no-look-ahead). 212 Saturday-session rows (2024-01-20) follow the roll-forward
  convention.
- S-20 rules (CA quarantine, circuit roll, BZ exclusion) NOT applied - frozen
  engine state records them tested-but-unapplied (S-21 evidence table gates 6-7).
- The check harness does not re-draw bootstrap resamples (stdlib route, no numpy
  RNG); means/verdicts/BH arithmetic are recomputed, CIs are verified by
  seed-scan recomputation + consistency, and the seed-42 recompute matches the
  harness verdicts with 0 mismatches.

## 6. Limitations

- Rows 29/31 are pooled first-pass bucket studies; every bucket REJECTs. No edge
  is claimed anywhere; nothing is promoted.
- Row 41 is an overlay path/metrics test on a documented deterministic stride
  sample (every 20th validation trade), not a full-tape portfolio study.
- The lab ledger retains the two pre-fix buggy rows (row 29/31, n_val=0,
  INSUFFICIENT) as honest history; the LAST row per row-number is authoritative.
- Bootstrap CIs are seed-dependent by construction (F12); the scan quantifies the
  movement rather than removing it.
- Delivered as research evidence only. Orchestrator audit and graph recording are
  required; this receipt does not claim S-22 closure.
