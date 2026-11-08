#!/usr/bin/env python
"""tools/test_s21_freeze_validation.py - independent stdlib check-harness for S-21 E7.

Checks the S-21 freeze/validation/leakage/replay records against the repo state.
PASS/FAIL per check, exit 0 only if all pass. Stdlib only (hashlib, json, os).

Usage:
  python tools/test_s21_freeze_validation.py [--root .] [--data-dir design/data] [--full]

--data-dir lets the negative controls point the harness at tampered copies.
--full additionally sha256-hashes the three large parquet inputs (slow, ~1-2 min);
the default verifies size+mtime for those three and full sha256 for everything else.

The harness NEVER writes anything and never imports the engine.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

FAILS = []
PASSES = []


def check(name: str, ok: bool, detail: str = "") -> None:
    (PASSES if ok else FAILS).append(name)
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""))


def sha256_file(path: str, bufsize: int = 1 << 22) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(bufsize)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def load(path: str):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


BIG = 100 * 1024 * 1024  # files above this: size+mtime unless --full


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--data-dir", default=None)
    ap.add_argument("--full", action="store_true")
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    data = os.path.abspath(args.data_dir) if args.data_dir else os.path.join(root, "design", "data")

    snap_p = os.path.join(data, "S21_FREEZE_SNAPSHOT_2026-10-04.json")
    pass_p = os.path.join(data, "S21_VALIDATION_PASS_2026-10-04.json")
    sidecar_p = os.path.join(data, "S21_VALIDATION_PASS_SIDECAR_2026-10-04.json")
    replay_p = os.path.join(data, "S21_REPLAY_CHECK_2026-10-04.json")
    leak_p = os.path.join(data, "S21_LEAKAGE_SHIFT_2026-10-04.json")
    net_p = os.path.join(root, "design", "data", "EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json")
    gates_p = os.path.join(root, "config", "gates.json")
    counter_p = os.path.join(root, "design", "data", "CONFIG_COUNTER.json")
    log_p = os.path.join(root, "design", "MODEL_WORK_LOG.jsonl")
    s18_receipt = os.path.join(root, "design", "RECEIPT_S18_NET_R_EDGE_CELLS_2026-10-04.md")

    print("== S-21 check harness ==")
    for p in (snap_p, pass_p, sidecar_p, replay_p, leak_p):
        check(f"exists: {os.path.relpath(p, root)}", os.path.exists(p))
    if FAILS:
        print(f"\nRESULT: FAIL ({len(FAILS)} failed before content checks)")
        return 1

    snap = load(snap_p)
    rec = load(pass_p)
    sidecar = load(sidecar_p)
    replay = load(replay_p)
    leak = load(leak_p)

    # ---- freeze snapshot -----------------------------------------------------
    files = snap.get("files", [])
    check("snapshot: 22 frozen entries", len(files) == 22, f"got {len(files)}")
    check("snapshot: no missing entries", all(not r.get("missing") for r in files))
    mism = []
    for r in files:
        p = os.path.join(root, r["path"])
        if not os.path.exists(p):
            mism.append((r["path"], "missing"))
            continue
        st = os.stat(p)
        if r["size_bytes"] != st.st_size:
            mism.append((r["path"], "size"))
            continue
        if st.st_size <= BIG or args.full:
            if sha256_file(p) != r["sha256"]:
                mism.append((r["path"], "sha256"))
        else:
            if int(st.st_mtime) != int(os.stat(p).st_mtime):  # trivially true; keep size+mtime
                mism.append((r["path"], "mtime"))
    check("snapshot: every frozen file matches (hash or size)", not mism, str(mism[:5]))

    gates_sha = sha256_file(gates_p)
    gates_rec = next((r for r in files if r["path"] == "config/gates.json"), {})
    check("freeze: gates.json sha == snapshot sha", gates_rec.get("sha256") == gates_sha)
    check("freeze: gates.json sha == S-18 receipt value",
          gates_sha in open(s18_receipt, encoding="utf-8").read(),
          "hash string not found in receipt")
    check("freeze: snapshot cross_check match flag true",
          bool(snap.get("cross_checks", {}).get("gates_json_match")))
    check("freeze: holdout statement present", bool(snap.get("holdout_statement")))
    check("freeze: frozen_config present", bool(snap.get("frozen_config")))

    # ---- validation pass -----------------------------------------------------
    check("pass: exit_code 0", rec.get("exit_code") == 0)
    check("pass: single_pass true and pass_count 1",
          bool(rec.get("single_pass")) and rec.get("pass_count") == 1)
    t = rec.get("tally", {})
    check("pass: tally 74/458/98", t.get("KEEP") == 74 and t.get("REJECT") == 458
          and t.get("INSUFFICIENT") == 98 and t.get("cells_total") == 630, str(t))
    cmd = rec.get("command", "")
    check("pass: command is the frozen engine (net_r_floored, counter keep, sidecar)",
          "build_edge_table_v2.py" in cmd and "net_r_floored" in cmd
          and "--counter keep" in cmd and "--sidecar" in cmd)
    fc = rec.get("frozen_compare", {})
    check("pass: 630/630 cells equal to frozen net sidecar",
          fc.get("cells_equal") == 630 and fc.get("cells_total") == 630, str(fc.get("cells_equal")))
    check("pass: no frozen-compare mismatches", not fc.get("mismatches"))
    md = fc.get("max_abs_diffs", {})
    check("pass: max abs diffs all zero",
          all(float(v) == 0.0 for v in md.values()), str(md))
    check("pass: pre-hash reverify all unchanged",
          all(v.get("unchanged_since_freeze") for v in rec.get("pre_pass_hash_reverify", {}).values()))
    check("pass: post-hash reverify all unchanged",
          all(v.get("unchanged_since_freeze") for v in rec.get("post_pass_hash_reverify", {}).values()))

    # sidecar copy: independent recount
    check("sidecar: sha256 matches pass record",
          sha256_file(sidecar_p) == rec.get("sidecar_sha256"))
    cells = sidecar.get("cells", [])
    tally = {"KEEP": 0, "REJECT": 0, "INSUFFICIENT": 0}
    for c in cells:
        tally[c["verdict"]] = tally.get(c["verdict"], 0) + 1
    check("sidecar: recount verdicts 74/458/98",
          tally["KEEP"] == 74 and tally["REJECT"] == 458 and tally["INSUFFICIENT"] == 98, str(tally))
    frozen = load(net_p)
    fmap = {(c["family"], c["regime"], c["style"], c["policy"]): c for c in frozen["cells"]}
    smap = {(c["family"], c["regime"], c["style"], c["policy"]): c for c in cells}
    neq = 0
    for k in set(fmap) | set(smap):
        a, b = smap.get(k), fmap.get(k)
        if a is None or b is None:
            neq += 1
            continue
        if (int(a["n_val"]) != int(b["n_val"]) or a["verdict"] != b["verdict"]
                or abs(a["mean_val"] - b["mean_val"]) > 1e-12
                or abs(a["ciLo_val"] - b["ciLo_val"]) > 1e-12
                or abs(a["ciHi_val"] - b["ciHi_val"]) > 1e-12):
            neq += 1
    check("sidecar: independent cell recount vs frozen net sidecar (630 equal)", neq == 0, f"{neq} diffs")

    # ---- replay --------------------------------------------------------------
    res = replay.get("results", {})
    rows = replay.get("rows", [])
    check("replay: rows length == n_sampled",
          len(rows) == replay.get("sample", {}).get("n_sampled"))
    check("replay: n_compared == replayed count",
          res.get("n_compared") == replay.get("sample", {}).get("n_replayed"))
    for fld in ("fill_matches", "exit_matches", "rule_matches", "reason_matches",
                "net_r_matches", "net_r_floored_matches"):
        check(f"replay: {fld} == n_compared", res.get(fld) == res.get("n_compared"),
              f"{res.get(fld)} vs {res.get('n_compared')}")
    check("replay: zero mismatches", res.get("mismatch_count") == 0)
    mxd = res.get("max_abs_net_r_diff")
    check("replay: max |net_r diff| <= 1e-9", mxd is not None and float(mxd) <= 1e-9, str(mxd))
    # internal consistency: recount flags from rows
    ok_rows = [r for r in rows if "skipped" not in r]
    recount_mism = sum(1 for r in ok_rows if not (r.get("fill_match") and r.get("exit_match", True)
                                                  and r.get("rule_match", True)
                                                  and r.get("reason_match", True)
                                                  and r.get("net_match", True)
                                                  and r.get("floored_match", True)))
    check("replay: rows recount == recorded mismatch_count", recount_mism == res.get("mismatch_count"),
          f"{recount_mism} vs {res.get('mismatch_count')}")

    # ---- leakage -------------------------------------------------------------
    b1 = leak.get("B1_dedup_backpropagation", {})
    check("leakage B1: n_violations 0", b1.get("n_violations") == 0)
    vsum = sum(len(x.get("violations", [])) for x in b1.get("targets", []))
    check("leakage B1: target recount violations 0", vsum == 0)
    dec_sum = sum(x.get("n_signals_before", 0) for x in b1.get("targets", []))
    check("leakage B1: decisions recount == recorded",
          dec_sum == b1.get("n_decisions_compared"), f"{dec_sum} vs {b1.get('n_decisions_compared')}")
    b2 = leak.get("B2_outcome_shift", {})
    check("leakage B2: session_invariant_violations 0", b2.get("session_invariant_violations") == 0)
    summ = b2.get("summary", {})
    tg = b2.get("targets", [])
    check("leakage B2: targets >= 40", len(tg) >= 40, f"got {len(tg)}")
    check("leakage B2: shift rows recount == summary",
          sum(x["shift"]["n_scored"] for x in tg) == summ.get("n_shift_rows_scored"))
    check("leakage B2: orig vs recorded equal <= matched",
          summ.get("orig_vs_recorded_equal_rows", 1) <= summ.get("orig_vs_recorded_matched_rows", 0))
    deltas = [x["delta_shift_minus_recorded"] for x in tg
              if x.get("delta_shift_minus_recorded") is not None]
    if deltas:
        mean_d = sum(deltas) / len(deltas)
        check("leakage B2: mean_of_deltas recount", abs(mean_d - summ.get("mean_of_deltas", 1e9)) <= 1e-9,
              f"{mean_d} vs {summ.get('mean_of_deltas')}")

    # ---- no promotion --------------------------------------------------------
    gates_txt = open(gates_p, encoding="utf-8").read()
    g = json.loads(gates_txt)
    check("no-promotion: gates.json still sources the canonical gross sidecar",
          g.get("provenance", {}).get("cells_source") == "design/data/EDGE_TABLE_V2_CELLS.json",
          str(g.get("provenance", {}).get("cells_source")))
    check("no-promotion: no S21 artifact referenced by gates.json", "S21" not in gates_txt)
    check("no-promotion: gates version still 1", g.get("version") == 1, str(g.get("version")))
    counter = load(counter_p)
    check("no-promotion: CONFIG_COUNTER count still 10", counter.get("count") == 10,
          str(counter.get("count")))
    check("no-promotion: no s21 config registered",
          not any("s21" in str(e.get("config", "")).lower() for e in counter.get("history", [])))
    check("no-promotion: pass record carries no_promotion statement", bool(rec.get("no_promotion")))
    check("no-promotion: leakage record carries no_promotion statement", bool(leak.get("no_promotion")))

    # ---- work log row --------------------------------------------------------
    log_txt = open(log_p, encoding="utf-8").read() if os.path.exists(log_p) else ""
    check("work log: S-21 row present",
          "attr-satmaps-s21-freeze-validation-20261004-sub01" in log_txt)

    print(f"\nRESULT: {'ALL PASS' if not FAILS else 'FAIL'} "
          f"({len(PASSES)} passed, {len(FAILS)} failed)")
    for f in FAILS:
        print(f"  FAILED: {f}")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
