#!/usr/bin/env python
"""tools/test_s18_net_r_cells.py -- independent recomputation harness for S-18.

Build-graph node S-18 ("G2 E1 - net-R edge cells (net_r_floored)").
Deliverables under test:
  design/data/EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json  (rebuilt net-R cells)
  design/data/EDGE_TABLE_V2_NET_R_DIFF_2026-10-04.json   (before/after diff)
  design/data/EDGE_TABLE_V2_CELLS.json                   (preserved canonical before-state)

What this harness checks, independently of tools/build_edge_table_v2.py (it never
imports it) and of tools/rebuild_s18_net_r_cells.py:
  1. For EVERY cell in the net sidecar, n_val and mean_val are recomputed from
     history/trades_16y_r_clean.parquet by a second route: pyarrow row-group
     reads + arrow compute filtering + pure-Python accumulation (no numpy, no
     engine code). Tolerance: abs 1e-9 on the mean, exact on n.
  2. Verdict logic: every verdict equals the declared keep rule applied to the
     sidecar's own n_val / ciLo_val (INSUFFICIENT if n < 250; KEEP if ciLo > 0;
     else REJECT).
  3. Tally: counts recomputed from verdicts; compared to the sidecar tally and
     to the audit E1 published net reconciliation (74 / 458 / 98).
  4. Audit E1 example cells (4) reproduce the audit's published net means to
     0.001: UNDERCUT_RALLY/BEAR/E2/P6, EP/BEAR/E2/P3, FLAT_BASE_CHEAT/BULL/E1/P6,
     HVC_RECLAIM/BULL/E1/P6.
  5. The 9 gates.json-admitted cells that audit E1 says fail net R are NOT KEEP
     in the rebuild, and the admitted overlap is 51 keep / 9 fail of 60.
  6. Before-state reproduction: the fresh gross recompute (tmp scratch produced
     by tools/rebuild_s18_net_r_cells.py) equals the preserved canonical sidecar
     cell-for-cell on n_val, verdict, mean and both CI bounds.
  7. No promotion: config/gates.json still sources the preserved gross sidecar
     (provenance + tally), its cells_sha256 still matches the canonical file's
     cells array, and none of the admission-path consumers reference the new
     net-R sidecar filename.

Read-only. Prints PASS/FAIL lines; exit code 0 only if every check passes.
"""
import hashlib
import json
import os
import sys
from collections import defaultdict

import pyarrow.compute as pc
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRADES = os.path.join(ROOT, "history", "trades_16y_r_clean.parquet")
NET = os.path.join(ROOT, "design", "data", "EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json")
CANON = os.path.join(ROOT, "design", "data", "EDGE_TABLE_V2_CELLS.json")
GROSS_SCRATCH = os.path.join(ROOT, "tmp", "S18_gross_recompute_sidecar_2026-10-04.json")
GATES = os.path.join(ROOT, "config", "gates.json")
CONSUMERS = [
    os.path.join(ROOT, "tools", "build_edge_table_v2.py"),
    os.path.join(ROOT, "tools", "build_gates_json.py"),
    os.path.join(ROOT, "tools", "slippage_ladder.py"),
    os.path.join(ROOT, "tools", "portfolio_study.py"),
]
VAL_START = "2020-01-01"
MIN_EPISODES = 250
NET_FILENAME = "EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json"

# Audit E1 published reconciliation values (design/ENGINE_CORE_AUDIT_2026-09-27.md,
# section 1). Oracles only -- never inputs to any computation here.
AUDIT_NET_TALLY = {"KEEP": 74, "REJECT": 458, "INSUFFICIENT": 98}
AUDIT_EXAMPLE_CELLS = [
    ("UNDERCUT_RALLY", "BEAR", "E2", "P6", 0.654),
    ("EP", "BEAR", "E2", "P3", 0.391),
    ("FLAT_BASE_CHEAT", "BULL", "E1", "P6", 0.268),
    ("HVC_RECLAIM", "BULL", "E1", "P6", 0.187),
]
AUDIT_GATES_FAIL_NET = {
    ("FLAT_BASE_CHEAT", "BULL", "E1", "P1"), ("FLAT_BASE_CHEAT", "BULL", "E1", "P2"),
    ("FLAT_BASE_CHEAT", "BULL", "E1", "P3"), ("FLAT_BASE_CHEAT", "BULL", "E1", "P7"),
    ("FLAT_BASE_CHEAT", "BULL", "E3", "P1"), ("FLAT_BASE_CHEAT", "BULL", "E3", "P6"),
    ("FLAT_BASE_CHEAT", "BULL", "E3", "P7"), ("FLAT_BASE_CHEAT", "CHOP", "E3", "P1"),
    ("EP", "CHOP", "E2", "P7"),
}

FAILURES = []


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail else ""))
    if not ok:
        FAILURES.append(name)


def key_of(c):
    return (c["family"], c["regime"], c["style"], c["policy"])


def recompute_net_from_source():
    """Second route: arrow-filtered rows, pure-Python sums, grouped by cell key."""
    pf = pq.ParquetFile(TRADES)
    counts = defaultdict(int)
    sums = defaultdict(float)
    cols = ["session", "family", "regime", "style", "policy", "net_r_floored"]
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg, columns=cols)
        mask = pc.and_(pc.greater_equal(t.column("session"), VAL_START),
                       pc.is_finite(t.column("net_r_floored")))
        mask = pc.fill_null(mask, False)
        t = t.filter(mask)
        if t.num_rows == 0:
            continue
        for s, fa, re_, st, po, r in zip(
                t.column("session").to_pylist(), t.column("family").to_pylist(),
                t.column("regime").to_pylist(), t.column("style").to_pylist(),
                t.column("policy").to_pylist(), t.column("net_r_floored").to_pylist()):
            k = (fa or "UNKNOWN", re_ or "UNKNOWN", st, po)
            counts[k] += 1
            sums[k] += r
    return counts, sums


def main():
    for p in (TRADES, NET, CANON, GATES):
        if not os.path.exists(p):
            print(f"FAIL  required file missing: {p}")
            return 1

    net = json.load(open(NET, encoding="utf-8"))
    canon = json.load(open(CANON, encoding="utf-8"))
    gates = json.load(open(GATES, encoding="utf-8"))
    netk = {key_of(c): c for c in net["cells"]}

    check("net sidecar metadata (r_column=net_r_floored, trusted, 630 cells)",
          net.get("r_column") == "net_r_floored" and net.get("r_column_trusted") is True
          and net.get("tally", {}).get("cells_total") == 630,
          f"r_column={net.get('r_column')} trusted={net.get('r_column_trusted')} "
          f"cells_total={net.get('tally', {}).get('cells_total')}")

    # ---- 1. per-cell n/mean recomputation --------------------------------------
    counts, sums = recompute_net_from_source()
    n_bad, mean_bad, missing, extra = [], [], [], []
    for k, c in netk.items():
        if k not in counts:
            missing.append(k)
            continue
        if counts[k] != c["n_val"]:
            n_bad.append((k, c["n_val"], counts[k]))
        if abs(sums[k] / counts[k] - c["mean_val"]) > 1e-9:
            mean_bad.append((k, c["mean_val"], sums[k] / counts[k]))
    extra = [k for k in counts if k not in netk]
    check("cell recompute n_val (630 cells, exact)", not n_bad and not missing and not extra,
          f"n_bad={len(n_bad)} missing={len(missing)} extra={len(extra)}")
    for k, want, got in n_bad[:3]:
        print(f"      n mismatch {k}: sidecar {want} vs recomputed {got}")
    check("cell recompute mean_val (630 cells, abs tol 1e-9)", not mean_bad,
          f"bad={len(mean_bad)}")
    for k, want, got in mean_bad[:3]:
        print(f"      mean mismatch {k}: sidecar {want!r} vs recomputed {got!r}")

    # ---- 2. verdict logic -------------------------------------------------------
    v_bad = []
    for k, c in netk.items():
        n, lo = c["n_val"], c["ciLo_val"]
        expected = ("INSUFFICIENT" if (n is None or n < MIN_EPISODES)
                    else ("KEEP" if (lo is not None and lo > 0) else "REJECT"))
        if c["verdict"] != expected:
            v_bad.append((k, c["verdict"], expected))
    check("verdict logic (n>=250 and ciLo>0 => KEEP)", not v_bad, f"bad={len(v_bad)}")
    for k, want, got in v_bad[:3]:
        print(f"      verdict mismatch {k}: sidecar {want} vs rule {got}")

    # ---- 3. tally ----------------------------------------------------------------
    tally = defaultdict(int)
    for c in netk.values():
        tally[c["verdict"]] += 1
    t = {v: tally.get(v, 0) for v in ("KEEP", "REJECT", "INSUFFICIENT")}
    check("tally recomputed from verdicts == sidecar tally",
          t == {v: net["tally"][v] for v in ("KEEP", "REJECT", "INSUFFICIENT")},
          f"recomputed {t['KEEP']}/{t['REJECT']}/{t['INSUFFICIENT']}")
    check("tally == audit E1 published net reconciliation 74/458/98",
          t == AUDIT_NET_TALLY,
          f"got {t['KEEP']}/{t['REJECT']}/{t['INSUFFICIENT']}")

    # ---- 4. audit example cells ---------------------------------------------------
    ex_bad = []
    for fam, reg, sty, pol, audit_mean in AUDIT_EXAMPLE_CELLS:
        c = netk[(fam, reg, sty, pol)]
        if abs(c["mean_val"] - audit_mean) > 0.001:
            ex_bad.append(((fam, reg, sty, pol), c["mean_val"], audit_mean))
    check("audit E1 example cells (4) reproduce published net means (tol 0.001)",
          not ex_bad, f"bad={len(ex_bad)}")
    for k, want, got in ex_bad:
        print(f"      example mismatch {k}: rebuild {want!r} vs audit {got!r}")

    # ---- 5. gates.json admitted overlap --------------------------------------------
    admitted = [key_of(c) for c in gates.get("admitted_cells", [])]
    adm_keep = [k for k in admitted if netk[k]["verdict"] == "KEEP"]
    adm_fail = {k for k in admitted if netk[k]["verdict"] != "KEEP"}
    check("gates admitted 60 = 51 net-KEEP + 9 net-fail",
          len(admitted) == 60 and len(adm_keep) == 51 and len(adm_fail) == 9,
          f"admitted={len(admitted)} keep={len(adm_keep)} fail={len(adm_fail)}")
    check("the 9 net-failing admitted cells == audit E1 list",
          adm_fail == AUDIT_GATES_FAIL_NET, f"delta={sorted(adm_fail ^ AUDIT_GATES_FAIL_NET)}")

    # ---- 6. before-state reproduction ----------------------------------------------
    if not os.path.exists(GROSS_SCRATCH):
        check("before-state reproduction vs canonical", False,
              "tmp/S18_gross_recompute_sidecar_2026-10-04.json missing; run tools/rebuild_s18_net_r_cells.py")
    else:
        gross = json.load(open(GROSS_SCRATCH, encoding="utf-8"))
        gk = {key_of(c): c for c in gross["cells"]}
        bad = [k for k, c in ((key_of(c), c) for c in canon["cells"])
               if (k not in gk or (c["n_val"], c["verdict"], c["mean_val"],
                                   c["ciLo_val"], c["ciHi_val"]) !=
                   (gk[k]["n_val"], gk[k]["verdict"], gk[k]["mean_val"],
                    gk[k]["ciLo_val"], gk[k]["ciHi_val"]))]
        check("before-state: gross recompute == canonical cell-for-cell",
              not bad and gross["tally"] == canon["tally"],
              f"diffs={len(bad)} tally={gross['tally']['KEEP']}/{gross['tally']['REJECT']}/{gross['tally']['INSUFFICIENT']}")

    # ---- 7. no promotion --------------------------------------------------------------
    prov = gates.get("provenance", {})
    check("gates.json still sources the preserved gross sidecar (no promotion)",
          prov.get("cells_source") == "design/data/EDGE_TABLE_V2_CELLS.json"
          and gates.get("admission_tally", {}).get("source_tally", {}).get("KEEP") == 172,
          f"cells_source={prov.get('cells_source')} "
          f"source_KEEP={gates.get('admission_tally', {}).get('source_tally', {}).get('KEEP')}")
    canon_cells_sha = hashlib.sha256(
        json.dumps(canon["cells"], sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    check("canonical cells array hash still matches gates.json provenance",
          canon_cells_sha == prov.get("cells_sha256"),
          f"sha256={canon_cells_sha[:16]}...")
    wired = []
    for path in CONSUMERS:
        if os.path.exists(path):
            with open(path, encoding="utf-8", errors="replace") as f:
                if NET_FILENAME in f.read():
                    wired.append(os.path.relpath(path, ROOT).replace(os.sep, "/"))
    check("new net-R sidecar unreferenced by admission-path consumers", not wired,
          f"referenced by: {wired}" if wired else "not referenced")

    total = 13
    print()
    if FAILURES:
        print(f"FAILURES ({len(FAILURES)}/{total} failed): " + "; ".join(FAILURES))
        return 1
    print(f"ALL PASS ({total}/{total})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
