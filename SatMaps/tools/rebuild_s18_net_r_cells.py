#!/usr/bin/env python
"""tools/rebuild_s18_net_r_cells.py -- S-18: rebuild edge-table cells on net_r_floored.

Build-graph node S-18 ("G2 E1 - net-R edge cells (net_r_floored)") per audit E1
(design/ENGINE_CORE_AUDIT_2026-09-27.md, section 1 "74 vs 172" and the minimal
fix list item 1: "Rebuild EDGE_TABLE_V2_CELLS.json on net_r_floored ... restrict
r_geo to diagnostics"). Graph spec ref: spec section 5; audit section 9 E1.

What this driver does (deterministic, re-runnable):

  1. BEFORE-state reproduction. Re-runs tools/build_edge_table_v2.py on the
     canonical column r_geo_floored into tmp/ scratch outputs (--counter keep),
     then checks the tally and every cell against the preserved canonical
     sidecar design/data/EDGE_TABLE_V2_CELLS.json. The canonical file is never
     written by this script.
  2. AFTER rebuild. Re-runs tools/build_edge_table_v2.py on net_r_floored into
     the versioned, NON-canonical sidecar
     design/data/EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json.
  3. Writes the before/after cell-count diff and the 172-vs-74-class
     reconciliation (tally diff, KEEP-set diff, gates.json 60-admitted overlap,
     audit E1 example cells, historical V4 comparison, source hashes) to
     design/data/EDGE_TABLE_V2_NET_R_DIFF_2026-10-04.json.

No promotion: this script never writes config/gates.json, rankings, plans,
signals or any product surface. The canonical sidecar and gates.json are
read-only inputs. The only design/data writes are the two NEW versioned files
above; engine console transcripts and reports go to tmp/ scratch.

Config lineage: the S-18 rebuild was registered once as CONFIG_COUNTER n=10
(the net_r_floored evaluation of the frozen 2020+ validation split). Re-runs
of this driver pass --counter keep and do not append new configs; pass
--register-config to append a new counter entry instead.

Usage (full interpreter):
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/rebuild_s18_net_r_cells.py
"""
import hashlib
import json
import os
import statistics
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE = os.path.join(ROOT, "tools", "build_edge_table_v2.py")
TRADES = os.path.join(ROOT, "history", "trades_16y_r_clean.parquet")
CANON = os.path.join(ROOT, "design", "data", "EDGE_TABLE_V2_CELLS.json")
NET_OUT = os.path.join(ROOT, "design", "data", "EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json")
DIFF_OUT = os.path.join(ROOT, "design", "data", "EDGE_TABLE_V2_NET_R_DIFF_2026-10-04.json")
V4 = os.path.join(ROOT, "history", "edge_table_v4.json")
GATES = os.path.join(ROOT, "config", "gates.json")
GROSS_SCRATCH = os.path.join(ROOT, "tmp", "S18_gross_recompute_sidecar_2026-10-04.json")

# Audit E1 (design/ENGINE_CORE_AUDIT_2026-09-27.md) published reconciliation
# values, used as cross-checks only -- never as rebuild inputs.
AUDIT = {
    "net_tally": {"KEEP": 74, "REJECT": 458, "INSUFFICIENT": 98},
    "gross_tally": {"KEEP": 172, "REJECT": 360, "INSUFFICIENT": 98},
    "example_cells": [
        ("UNDERCUT_RALLY", "BEAR", "E2", "P6", 0.654),
        ("EP", "BEAR", "E2", "P3", 0.391),
        ("FLAT_BASE_CHEAT", "BULL", "E1", "P6", 0.268),
        ("HVC_RECLAIM", "BULL", "E1", "P6", 0.187),
    ],
    "gates_admitted_fail_net": [
        ("FLAT_BASE_CHEAT", "BULL", "E1", "P1"), ("FLAT_BASE_CHEAT", "BULL", "E1", "P2"),
        ("FLAT_BASE_CHEAT", "BULL", "E1", "P3"), ("FLAT_BASE_CHEAT", "BULL", "E1", "P7"),
        ("FLAT_BASE_CHEAT", "BULL", "E3", "P1"), ("FLAT_BASE_CHEAT", "BULL", "E3", "P6"),
        ("FLAT_BASE_CHEAT", "BULL", "E3", "P7"), ("FLAT_BASE_CHEAT", "CHOP", "E3", "P1"),
        ("EP", "CHOP", "E2", "P7"),
    ],
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_engine(label, extra, log_path):
    """Run the edge-table engine as a subprocess, tee console to a log file."""
    cmd = [sys.executable, ENGINE,
           "--trades", TRADES,
           "--sidecar", extra["sidecar"],
           "--report", extra["report"],
           "--out", extra["out"],
           "--r-col", extra["r_col"],
           "--counter", extra["counter"]]
    print(f"[{label}] {' '.join(cmd[1:])}")
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    with open(log_path, "w", encoding="utf-8") as f:
        f.write(p.stdout)
        if p.stderr:
            f.write("\n--- stderr ---\n" + p.stderr)
    tail = [ln for ln in p.stdout.splitlines() if "TALLY" in ln or "MAIN CELLS" in ln]
    for ln in tail:
        print(f"[{label}] {ln.strip()}")
    if p.returncode != 0:
        print(f"[{label}] ENGINE FAILED rc={p.returncode}; see {log_path}", file=sys.stderr)
    return p.returncode


def key_of(c):
    return (c["family"], c["regime"], c["style"], c["policy"])


def main():
    register = "--register-config" in sys.argv
    counter_mode = "bump" if register else "keep"
    if not os.path.exists(TRADES):
        print(f"FAIL-CLOSED: trades source missing: {TRADES}", file=sys.stderr)
        return 2

    rc = 0
    rc |= run_engine("before-repro", {
        "r_col": "r_geo_floored", "counter": "keep", "sidecar": GROSS_SCRATCH,
        "report": os.path.join(ROOT, "tmp", "S18_gross_recompute_report_2026-10-04.md"),
        "out": os.path.join(ROOT, "tmp", "S18_gross_recompute_run_2026-10-04.json"),
    }, os.path.join(ROOT, "tmp", "S18_gross_recompute_console_2026-10-04.txt"))
    rc |= run_engine("after-net", {
        "r_col": "net_r_floored", "counter": counter_mode, "sidecar": NET_OUT,
        "report": os.path.join(ROOT, "tmp", "S18_net_report_2026-10-04.md"),
        "out": os.path.join(ROOT, "tmp", "S18_net_run_2026-10-04.json"),
    }, os.path.join(ROOT, "tmp", "S18_net_console_2026-10-04.txt"))
    if rc != 0:
        print("ENGINE RUN FAILED; no diff written.", file=sys.stderr)
        return 1

    before = json.load(open(CANON, encoding="utf-8"))
    after = json.load(open(NET_OUT, encoding="utf-8"))
    gross = json.load(open(GROSS_SCRATCH, encoding="utf-8"))
    v4 = json.load(open(V4, encoding="utf-8"))
    gates = json.load(open(GATES, encoding="utf-8"))

    bk = {key_of(c): c for c in before["cells"]}
    ak = {key_of(c): c for c in after["cells"]}
    gk = {key_of(c): c for c in gross["cells"]}
    v4k = {key_of(c): c for c in v4["main_cells"]}

    keep_b = {k for k, c in bk.items() if c["verdict"] == "KEEP"}
    keep_a = {k for k, c in ak.items() if c["verdict"] == "KEEP"}
    keep_v4 = {k for k, c in v4k.items() if c["verdict"] == "KEEP"}

    # BEFORE reproduction: every cell of the fresh gross recompute must equal
    # the preserved canonical cell on n_val, verdict, mean and both CI bounds.
    repro_bad = []
    for k, c in bk.items():
        g = gk.get(k)
        if g is None or (c["n_val"], c["verdict"], c["mean_val"], c["ciLo_val"], c["ciHi_val"]) != \
                (g["n_val"], g["verdict"], g["mean_val"], g["ciLo_val"], g["ciHi_val"]):
            repro_bad.append(k)
    repro_ok = (not repro_bad) and (before["tally"] == gross["tally"])

    # Audit example cells: rebuild means must round to the audit's published values.
    ex = []
    ex_ok = True
    for fam, reg, sty, pol, audit_mean in AUDIT["example_cells"]:
        c = ak[(fam, reg, sty, pol)]
        ok = abs(c["mean_val"] - audit_mean) <= 0.001
        ex_ok &= ok
        ex.append({"cell": [fam, reg, sty, pol], "n_val": c["n_val"],
                   "mean_val": c["mean_val"], "ciLo_val": c["ciLo_val"],
                   "verdict": c["verdict"], "audit_published_mean": audit_mean, "match": ok})

    # gates.json admitted-cell overlap with the net rebuild.
    admitted = [key_of(c) for c in gates.get("admitted_cells", [])]
    adm_keep = [k for k in admitted if ak[k]["verdict"] == "KEEP"]
    adm_fail = [k for k in admitted if ak[k]["verdict"] != "KEEP"]
    gates_ok = (len(admitted) == 60 and len(adm_keep) == 51 and len(adm_fail) == 9
                and set(adm_fail) == set(AUDIT["gates_admitted_fail_net"]))

    # Mean shift statistics (diagnostic only).
    shifts = [ak[k]["mean_val"] - bk[k]["mean_val"] for k in bk]
    dropped = sorted(keep_b - keep_a)
    drop_shifts = [ak[k]["mean_val"] - bk[k]["mean_val"] for k in dropped]

    checks = {
        "before_reproduction_exact": repro_ok,
        "audit_example_cells_match": bool(ex_ok),
        "gates_admitted_51_keep_9_fail": bool(gates_ok),
        "v4_net_keep_set_identical": keep_v4 == keep_a,
        "after_tally_matches_audit_net": after["tally"]["KEEP"] == AUDIT["net_tally"]["KEEP"]
            and after["tally"]["REJECT"] == AUDIT["net_tally"]["REJECT"]
            and after["tally"]["INSUFFICIENT"] == AUDIT["net_tally"]["INSUFFICIENT"],
    }
    all_ok = all(checks.values())

    diff = {
        "attribution_id": "attr-satmaps-s18-net-r-edge-cells-20261004-sub01",
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "node": "S-18",
        "audit_ref": "design/ENGINE_CORE_AUDIT_2026-09-27.md section 1 + minimal fix list item 1",
        "engine": "tools/build_edge_table_v2.py",
        "source": os.path.relpath(TRADES, ROOT).replace(os.sep, "/"),
        "val_start": after["val_start"], "min_episodes": after["min_episodes"],
        "conf_level": after["conf_level"], "n_bootstrap": after["n_bootstrap"],
        "before": {
            "file": "design/data/EDGE_TABLE_V2_CELLS.json",
            "r_column": before["r_column"], "config_counter_n": before["config_counter_n"],
            "tally": before["tally"],
            "note": "preserved canonical artifact; NOT modified by this rebuild",
        },
        "after": {
            "file": "design/data/EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json",
            "r_column": after["r_column"], "r_column_trusted": after["r_column_trusted"],
            "config_counter_n": after["config_counter_n"],
            "tally": after["tally"],
            "note": "new versioned net-R cells; not wired to any consumer (no promotion)",
        },
        "diff": {
            "cells_total_before": before["tally"]["cells_total"],
            "cells_total_after": after["tally"]["cells_total"],
            "keep_before": len(keep_b), "keep_after": len(keep_a),
            "keep_overlap": len(keep_b & keep_a),
            "keep_dropped_by_net": len(keep_b - keep_a),
            "keep_only_net": len(keep_a - keep_b),
            "keep_dropped_cells": [list(k) for k in dropped],
            "mean_shift_all_cells": {
                "n": len(shifts), "mean": statistics.fmean(shifts),
                "median": statistics.median(shifts), "min": min(shifts), "max": max(shifts),
            },
            "mean_shift_dropped_cells": {
                "n": len(drop_shifts), "mean": statistics.fmean(drop_shifts),
                "median": statistics.median(drop_shifts),
            } if drop_shifts else None,
        },
        "reconciliation": {
            "before_reproduction_exact": repro_ok,
            "before_reproduction_cells_checked": len(bk),
            "audit_example_cells": ex,
            "gates_admitted": {"admitted": len(admitted), "net_keep": len(adm_keep),
                               "net_fail": [list(k) for k in adm_fail]},
            "v4_net_run": {"file": "history/edge_table_v4.json",
                           "config_counter": v4.get("config_counter"),
                           "keep_count": len(keep_v4),
                           "keep_set_identical_to_rebuild": keep_v4 == keep_a},
        },
        "checks": checks,
        "all_checks_pass": all_ok,
        "hashes": {
            "trades_parquet": sha256(TRADES),
            "canonical_cells": sha256(CANON),
            "net_r_cells": sha256(NET_OUT),
            "edge_table_v4": sha256(V4),
            "gates_json": sha256(GATES),
            "engine_script": sha256(ENGINE),
        },
        "promotion": "none; canonical cells and config/gates.json unmodified by this rebuild",
    }
    os.makedirs(os.path.dirname(DIFF_OUT), exist_ok=True)
    with open(DIFF_OUT, "w", encoding="utf-8") as f:
        json.dump(diff, f, indent=1)
    print(f"diff written -> {os.path.relpath(DIFF_OUT, ROOT)}")
    print(f"before: KEEP {len(keep_b)} / REJECT {before['tally']['REJECT']} / INSUFF {before['tally']['INSUFFICIENT']}")
    print(f"after:  KEEP {len(keep_a)} / REJECT {after['tally']['REJECT']} / INSUFF {after['tally']['INSUFFICIENT']}")
    for name, ok in checks.items():
        print(f"  {'PASS' if ok else 'FAIL'}  {name}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
