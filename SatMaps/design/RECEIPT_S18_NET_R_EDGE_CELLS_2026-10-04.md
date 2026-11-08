# RECEIPT S-18 - net-R edge cells (net_r_floored) rebuild

Date: 2026-10-04 (Asia/Calcutta)
Attribution-ID: attr-satmaps-s18-net-r-edge-cells-20261004-sub01
Node: S-18 "G2 E1 - net-R edge cells (net_r_floored)" in design/build_graph_spec_v1.json
Status: DELIVERED, pending orchestrator audit and record. The graph node state is unchanged
(status RUNNING, attempts 1, evidence []); no spec_loop --record was run by this work.

## 1. Located: node, audit E1, engine

Node S-18 (design/build_graph_spec_v1.json): spec_ref "spec sec.5; audit sec.9 E1";
acceptance "Locate the edge-table engine; rebuild cells on net_r_floored per audit E1;
retain gross only diagnostically; produce before/after cell-count diff (172 vs 74-class
reconciliation) with recomputation receipts. No promotion anywhere."

Audit E1 located: design/ENGINE_CORE_AUDIT_2026-09-27.md.
- Section 1 "74 vs 172 - which run, which column, which is right" is the reconciliation
  text: 74 KEEP / 458 REJECT / 98 INSUFFICIENT on net_r_floored is the correct count for
  the spec keep rule; 172 KEEP is the r_geo_floored (gross, cost-free, partial-blind) run.
- Section 9 "Verdict" minimal fix list item 1 is the directive this node executes:
  "Rebuild EDGE_TABLE_V2_CELLS.json on net_r_floored. Delete r_geo from every admission
  path, or restrict it to diagnostics."
- Search terms used against design/*.md: net_r_floored, net-R, edge table, 172, 74.
  Hits: design/ENGINE_CORE_AUDIT_2026-09-27.md, design/AUTONOMOUS_DECISIONS_2026-09-26.md
  (DEC-032/DEC-036 history of the 172/74 flip), design/BUILD_GRAPH_SPEC_V1.md,
  design/HANDOFF_CODING_AGENT_2026-10-04.md (runbook section "S18 - corrected net-R cells").

Engine located: tools/build_edge_table_v2.py. It groups validation trades by
family x regime x style x policy over the frozen 2020-01-01+ split, min 250 episodes,
90% month-block bootstrap (2,000 resamples, seed 42), keep rule ciLo > 0.

net_r_floored definition (tools/derive_r_clean.py; trade_sim.py cost formula; audit sec.4):
net R = gross R - (0.35% + 2 x bucket slippage) x fill/(fill-stop), with the 0.10-ADR
risk floor applied. Bucket slippage per side: ADTV 0.5-2 Cr 0.50%, 2-5 Cr 0.30%,
5-10 Cr 0.15%, 10-50 Cr 0.05%, 50+ Cr 0.02%. The gross diagnostic column r_geo is
(exit-fill)/(fill-stop) with zero costs and no partial-exit accounting.

## 2. Commands executed (from repo root, full interpreter)

C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe

1) BEFORE-state reproduction on the canonical column, counter kept:
   python tools/build_edge_table_v2.py --trades history/trades_16y_r_clean.parquet
     --r-col r_geo_floored --counter keep
     --sidecar tmp/S18_gross_recompute_sidecar_2026-10-04.json
     --report tmp/S18_gross_recompute_report_2026-10-04.md
     --out tmp/S18_gross_recompute_run_2026-10-04.json
   Result: KEEP 172 / REJECT 360 / INSUFFICIENT 98; 2,971,234 validation trades;
   cell-for-cell identical to the preserved canonical sidecar (630/630 cells equal on
   n_val, verdict, mean_val, ciLo_val, ciHi_val).

2) AFTER rebuild on net_r_floored, versioned sidecar, config #10 registered:
   python tools/build_edge_table_v2.py --trades history/trades_16y_r_clean.parquet
     --r-col net_r_floored --counter bump
     --sidecar design/data/EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json
     --report tmp/S18_net_report_2026-10-04.md
     --out tmp/S18_net_run_2026-10-04.json
   Result: KEEP 74 / REJECT 458 / INSUFFICIENT 98; 2,971,234 validation trades.

3) Deterministic rebuild driver (runs both passes above plus the diff, re-runnable):
   python tools/rebuild_s18_net_r_cells.py
   Exit 0; checks PASS: before_reproduction_exact, audit_example_cells_match,
   gates_admitted_51_keep_9_fail, v4_net_keep_set_identical, after_tally_matches_audit_net.
   Re-runs use --counter keep and do not append new configs.

4) Independent check harness:
   python tools/test_s18_net_r_cells.py
   ALL PASS 13/13; exit 0. Console: tmp/S18_test_console_2026-10-04.txt

## 3. Before/after cell-count diff (172 vs 74-class reconciliation)

| item             | BEFORE (preserved canonical)             | AFTER (rebuilt net-R)                          |
|------------------|------------------------------------------|------------------------------------------------|
| file             | design/data/EDGE_TABLE_V2_CELLS.json     | design/data/EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json |
| r_column         | r_geo_floored (gross, cost-free)         | net_r_floored (after costs, 0.10-ADR floor)    |
| config counter   | 9                                        | 10                                             |
| KEEP             | 172                                      | 74                                             |
| REJECT           | 360                                      | 458                                            |
| INSUFFICIENT     | 98                                       | 98                                             |
| cells total      | 630                                      | 630                                            |
| validation trades| 2,971,234                                | 2,971,234                                      |

KEEP-set diff: overlap 74; gross-KEEP dropped by net 98; net-KEEP not present in
gross-KEEP 0. The 74 net-KEEP cells are a strict subset of the 172 gross-KEEP cells.
Mean shift per cell (net minus gross, all 630 cells): median -0.104R, mean -0.379R;
among the 98 dropped cells: median -0.106R, mean -0.232R.

Why the two classes exist (audit sec.1): r_geo carries zero costs and mis-scores partial
policies; the spec keep rule is on Net R (ciLo > 0, n >= 250). Subtracting the cost term
drops 98 of the 172 gross-KEEP cells; the remaining 74 also reproduce the historical
net-R run history/edge_table_v4.json (config #7) exactly.

Cross-checks performed (all PASS):
- Fresh r_geo recompute reproduces the canonical before-state cell-for-cell (630/630).
- Net rebuild tally 74/458/98 equals audit E1's published independent recompute and
  equals history/edge_table_v4.json (config #7): identical 74-cell KEEP set, and the
  four audit example cells equal to 4 dp (table in section 4).
- gates.json 60 admitted cells: 51 are net-KEEP, 9 fail net R (section 5).
- Seed sensitivity (audit F12): the r_geo tally moves 168<->172 across bootstrap seeds;
  the net tally is 74 at the audit's seed 7 and at this rebuild's seed 42.

## 4. Independent recomputation receipts (tools/test_s18_net_r_cells.py)

13/13 PASS, exit 0. The harness never imports the engine; it recomputes from
history/trades_16y_r_clean.parquet by a second route (arrow row-group filter +
pure-Python accumulation, no numpy):
- n_val exact and mean_val within 1e-9 for all 630 cells.
- verdict logic re-derived for all 630 cells from n_val and ciLo_val.
- tally recomputed from verdicts == sidecar tally == audit E1 published 74/458/98.
- 4 audit example cells reproduce the audit's published net means (tol 0.001):

| cell                          | n     | mean (rebuild) | ciLo (rebuild) | audit published mean |
|-------------------------------|-------|----------------|----------------|----------------------|
| UNDERCUT_RALLY/BEAR/E2/P6     | 2222  | +0.6541        | +0.2804        | +0.654               |
| EP/BEAR/E2/P3                 | 645   | +0.3909        | +0.0831        | +0.391               |
| FLAT_BASE_CHEAT/BULL/E1/P6    | 8151  | +0.2680        | +0.0641        | +0.268               |
| HVC_RECLAIM/BULL/E1/P6        | 21186 | +0.1874        | +0.0815        | +0.187               |

- before-state reproduction: gross recompute == canonical cell-for-cell, tally
  172/360/98.
- no-promotion checks: gates.json still sources the preserved gross sidecar; the
  canonical cells array hash still equals gates.json provenance cells_sha256
  (cc89a9ee7de9cf5da6d46f7df180c102c9f5d284158620b2964276ae1da24937); the new net-R
  sidecar is referenced by none of the admission-path consumers
  (tools/build_edge_table_v2.py, tools/build_gates_json.py, tools/slippage_ladder.py,
  tools/portfolio_study.py).

## 5. gates.json admitted-cell overlap (audit sec.1 cross-check)

All 60 cells admitted by config/gates.json, scored on the rebuild: 51 net-KEEP, 9 fail.
The 9 failing cells (all REJECT in the net sidecar; same set as audit E1):

| cell                        | n    | net mean | net ciLo |
|-----------------------------|------|----------|----------|
| FLAT_BASE_CHEAT/BULL/E1/P1  | 8249 | -0.0046  | -0.2000  |
| FLAT_BASE_CHEAT/BULL/E1/P2  | 8235 | +0.0482  | -0.1450  |
| FLAT_BASE_CHEAT/BULL/E1/P3  | 8235 | +0.0020  | -0.1718  |
| FLAT_BASE_CHEAT/BULL/E1/P7  | 8249 | -0.0970  | -0.2482  |
| FLAT_BASE_CHEAT/BULL/E3/P1  | 3941 | -0.3600  | -1.0099  |
| FLAT_BASE_CHEAT/BULL/E3/P6  | 3895 | -0.1684  | -0.7923  |
| FLAT_BASE_CHEAT/BULL/E3/P7  | 3941 | -0.3578  | -1.0078  |
| FLAT_BASE_CHEAT/CHOP/E3/P1  | 2111 | +0.0039  | -0.0509  |
| EP/CHOP/E2/P7               | 1031 | +0.0705  | -0.0065  |

## 6. Files written and modified (hashes sha256)

New:
- design/data/EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json
  44e296ff9f34628b6422d9c91c846d9aacfd26577fad4f00b37df8d8446dac58
- design/data/EDGE_TABLE_V2_NET_R_DIFF_2026-10-04.json
  e1b1ec6b5a125031ade9316d8b44f248642802178f9d305ee221415070339ddd
- tools/rebuild_s18_net_r_cells.py
  5b3bdd56f8e3fa7553d0abf8da4686b0ad4a3c195da662da168069c8433c38ff
- tools/test_s18_net_r_cells.py
  0f453f9c6951bd0fdbbb087022effff5fa1da4c4c51f6b62ff4130f89558566f
- design/RECEIPT_S18_NET_R_EDGE_CELLS_2026-10-04.md (this file)

Modified:
- tools/build_edge_table_v2.py (c3977b953bdae9439a1116eb6000432aa48eb9d536e011b9a13b126800a060cd
  before -> bed2936f0afc4ef448db69d80a90d85a0a21b54184f9d230e9dec7d6f9702704 after):
  added --sidecar (default keeps the canonical path) and --counter {bump,keep}; replaced
  the r-column trust metadata with a column-aware mapping per audit E1: net_r_floored is
  trusted=True (spec keep-rule column; the DEC-031/DEC-036 "net_r DEFECTIVE" note is
  superseded by DEC-034), gross columns are marked DIAGNOSTIC ONLY.
- design/data/CONFIG_COUNTER.json (4caff08a... before -> a22afc60... after): append-only,
  entry n=10 registered for the net_r_floored rebuild of the frozen validation split.
- design/MODEL_WORK_LOG.jsonl: one row appended, id attr-satmaps-s18-net-r-edge-cells-20261004-sub01.

Scratch outputs in tmp/ (regenerable via tools/rebuild_s18_net_r_cells.py):
tmp/S18_gross_recompute_sidecar_2026-10-04.json, tmp/S18_gross_recompute_run_2026-10-04.json,
tmp/S18_gross_recompute_report_2026-10-04.md, tmp/S18_gross_recompute_console_2026-10-04.txt,
tmp/S18_net_run_2026-10-04.json, tmp/S18_net_report_2026-10-04.md,
tmp/S18_net_console_2026-10-04.txt, tmp/S18_rebuild_driver_console_2026-10-04.txt,
tmp/S18_test_console_2026-10-04.txt

Unchanged (verified by hash before and after this work):
- design/data/EDGE_TABLE_V2_CELLS.json
  4eba42205166c1238c2dd0fb27283121618fa3a0352a0ba78d18dadf0cb6d509
- config/gates.json
  ecae99a6ff5bd81dd3cd673fac70a15039e79c9a17c365cd31e5d2ad591297c7
- design/build_graph_spec_v1.json
  cea1e72dee78ae92b43d320befc35cabb46a8379c843d37626a664aba858e3d9
- history/trades_16y_r_clean.parquet
  03f301321ac263e8a122590b608fea45fc78929bb2aa7a295be912866a25c839

## 7. No promotion

- config/gates.json is untouched and still sources the preserved gross sidecar
  (provenance.cells_source = design/data/EDGE_TABLE_V2_CELLS.json, source_tally KEEP 172).
- The canonical sidecar is untouched; its cells array hash still equals gates.json
  provenance.cells_sha256.
- The new net-R sidecar is not referenced by any admission-path consumer, the UI, the
  build, or the nightly pipeline. No rankings, plans, signals, gates or product surfaces
  changed. The graph node S-18 is left as RUNNING for the orchestrator to audit and record.

## 8. Limitations

- Bootstrap CI bounds are seed-dependent (audit F12). The rebuild uses the engine's
  seed 42. Independent recomputation covers n_val, mean_val and the verdict logic
  exactly; CI bounds were cross-checked against the audit's independent seed-7 recompute
  (means equal to 3 dp; bounds differ within seed noise) and against history/edge_table_v4.json
  (identical at seed 42), but no second bootstrap implementation was written.
- The rebuild scores the same frozen 2020+ validation split as configs #3-#9; audit F9
  flags that split reuse. No new admission decision is made here.
- Audit E1 remains a read-only external audit; its numbers are used only as cross-check
  oracles, never as rebuild inputs. The 74 and 172 counts are computed from source, not
  hardcoded.
- Large per-cell mean shifts concentrate in INSUFFICIENT cells (n < 250) with
  collapsed-risk geometry, where the cost multiplier fill/(fill-stop) is extreme; for
  example AVWAP_PP/CHOP/E2/P5 n=121 gross +1.394 -> net -10.469. Such cells do not enter
  any KEEP/REJECT admission question.
- Corporate actions, circuit/BZ rules, next-open fills, era stability and multiplicity
  control remain open per audit F4-F8 and F11; those are S-19/S-20/S-21 scope and are not
  addressed by this receipt.
- The engine metadata change (net trusted; gross diagnostic-only) alters what future
  engine runs on gross columns write into their sidecars (tools/slippage_ladder.py fails
  closed on untrusted sidecars). No existing file's semantics changed.
- Delivered as research evidence only. Independent orchestrator audit and graph
  recording are still required; this receipt does not claim S-18 closure.
