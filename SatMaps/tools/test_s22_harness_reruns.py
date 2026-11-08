#!/usr/bin/env python
"""tools/test_s22_harness_reruns.py - independent check harness for build-graph S-22
("G3 - harness repair + high-impact reruns on corrected engine").

Verifies, from the recorded artifacts (never from the harness's own claims):
  1. The four S-22 rerun outputs exist and their scored counts match the tape:
     design/data/S22_ROW01_POLICY_P1P7_2026-10-04.json   (policy self-check + P1-P7 regression)
     design/data/S22_ROW29_SETUP_AGE_2026-10-04.json     (setup-age buckets)
     design/data/S22_ROW31_CONFLUENCE_2026-10-04.json    (confluence buckets)
     design/data/S22_ROW41_OVERLAY_CB_2026-10-04.json    (circuit-breaker overlay test)
  2. Independent recount from history/trades_16y_r_clean.parquet (pyarrow + pure
     Python only - no numpy, no engine imports for the recount): n and mean for
     the 21 P1-P7 matrix cells, the 3 self-check cells, the row-29 setup-age
     buckets and the row-31 confluence buckets; the row-41 stride sample
     (r_net / entry dates / r_weighted arithmetic / metrics / max drawdown).
  3. Seed-scan arithmetic (F12) recomputed from the recorded per-cell flags.
  4. Split-reuse instrumentation (F9): split_usage.jsonl consistency with the
     ledger's split_reuse_count values.
  5. Ledger row/session/n/CI/verdict completeness + verdict rule; the honest
     history of the interrupted join bug (a recorded INSUFFICIENT/join_miss=1.0
     row before the corrected rerun).
  6. New-policy hand arithmetic + no-look-ahead fixtures against
     tools/trade_sim.run_policy (imported, read-only): P8, P8h and a legacy P6
     fixture with hand-computed expectations; future-bar perturbation invariance.
  7. No promotion: config/gates.json sha256 unchanged (ecae99a6...), counter
     still 10, no S22 references in gates.json, frozen sidecar sha16 matches.
  8. NOTE on the wider_check.py invariant (file absent from the repo - recorded,
     not fabricated).

Negative controls: every path is CLI-overridable; tampered copies of the
ledger / a rerun output / split_usage must make this harness exit 1.

Read-only. Stdlib + pyarrow + (for fixtures) trade_sim. Exit 0 only if every
check passes.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import sys
from collections import defaultdict

import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

VAL_START = "2020-01-01"
STRIDE = 20
POLICIES = ["P1", "P2", "P3", "P4", "P5", "P6", "P7"]
MATRIX_GROUPS = [("HVC_RECLAIM", "BEAR", "E2"), ("EP", "BEAR", "E2"),
                 ("UNDERCUT_RALLY", "BEAR", "E2")]
GATES_SHA256 = "ecae99a6ff5bd81dd3cd673fac70a15039e79c9a17c365cd31e5d2ad591297c7"
SIDECAR_SHA16 = "e63560a6044c23ca"
EXPECT_VAL_COUNT = 2971234
TOL = 1e-9

FAILURES = []


def check(name, ok, detail=""):
    tag = "PASS" if ok else "FAIL"
    print(f"[{tag}] {name}" + (f" - {detail}" if detail else ""))
    if not ok:
        FAILURES.append(name)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def last_ledger_rows(path):
    last = {}
    order = []
    with open(path, "r", encoding="utf-8") as f:
        for ln in f:
            ln = ln.strip()
            if not ln:
                continue
            r = json.loads(ln)
            if r.get("engine", "").startswith("corrected-v2-composite"):
                last[r["row"]] = r
                order.append(r)
    return last, order


def recompute_seed_scan(scan):
    """Recompute keep counts and flips from the recorded per-cell flags."""
    base_seed = scan["base_seed"]
    seeds = [s for s in scan["seeds"]]
    keeps = {str(s): set() for s in seeds}
    for c in scan["per_cell"]:
        for s in seeds:
            if c.get(f"keep_{s}") is True:
                keeps[str(s)].add(c["key"])
    ok = True
    detail = []
    for s in seeds:
        recorded = scan["keep_counts"][str(s)]
        ok = ok and (recorded == len(keeps[str(s)]))
        detail.append(f"seed {s}: {recorded} vs {len(keeps[str(s)])}")
    base = keeps[str(base_seed)]
    for s in seeds:
        if s == base_seed:
            continue
        f_out = set(scan["flips_out_vs_base"].get(str(s), []))
        f_in = set(scan["flips_in_vs_base"].get(str(s), []))
        ok = ok and (f_out == (base - keeps[str(s)]))
        ok = ok and (f_in == (keeps[str(s)] - base))
    return ok, "; ".join(detail)


def add_bdays(iso, n):
    """Add n business days (Mon-Fri) to an ISO date - same convention as the
    engine's numpy busday_offset(roll='forward'): a non-business start date
    (e.g. the 2024-01-20 Saturday special session) is first rolled forward to
    the next business day, THEN the offset is applied."""
    d = dt.date.fromisoformat(iso)
    while d.weekday() >= 5:
        d += dt.timedelta(days=1)
    while n > 0:
        d += dt.timedelta(days=1)
        if d.weekday() < 5:
            n -= 1
    return d.isoformat()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", default=os.path.join(ROOT, "design", "lab", "ledger.jsonl"))
    ap.add_argument("--split", default=os.path.join(ROOT, "design", "lab", "split_usage.jsonl"))
    ap.add_argument("--row01", default=os.path.join(ROOT, "design", "data", "S22_ROW01_POLICY_P1P7_2026-10-04.json"))
    ap.add_argument("--row29", default=os.path.join(ROOT, "design", "data", "S22_ROW29_SETUP_AGE_2026-10-04.json"))
    ap.add_argument("--row31", default=os.path.join(ROOT, "design", "data", "S22_ROW31_CONFLUENCE_2026-10-04.json"))
    ap.add_argument("--row41", default=os.path.join(ROOT, "design", "data", "S22_ROW41_OVERLAY_CB_2026-10-04.json"))
    ap.add_argument("--sidecar", default=os.path.join(ROOT, "design", "data", "EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json"))
    ap.add_argument("--gates", default=os.path.join(ROOT, "config", "gates.json"))
    ap.add_argument("--counter", default=os.path.join(ROOT, "design", "data", "CONFIG_COUNTER.json"))
    ap.add_argument("--trades", default=os.path.join(ROOT, "history", "trades_16y_r_clean.parquet"))
    ap.add_argument("--signals", default=os.path.join(ROOT, "history", "signals_16y.parquet"))
    ap.add_argument("--results-dir", default=os.path.join(ROOT, "design", "lab", "results"))
    args = ap.parse_args()

    print("# S-22 check harness - independent verification of harness repair + reruns")
    print(f"# root {ROOT}")

    # ---------- 1. artifacts load ----------
    r01 = load_json(args.row01)
    r29 = load_json(args.row29)
    r31 = load_json(args.row31)
    r41 = load_json(args.row41)
    sidecar = load_json(args.sidecar)
    ledger_last, ledger_order = last_ledger_rows(args.ledger)
    check("four rerun outputs + ledger load",
          all(x.get("engine", "").startswith("corrected-v2-composite")
              for x in (r01, r29, r31, r41)),
          "engine tag on all four")

    # ---------- 2. independent recount from the tape ----------
    # signals joins (same normalization as the harness: ISO date strings)
    sig = pq.read_table(args.signals, columns=["date", "sym", "family", "setup_age"])
    age_map = {}
    nset_map = defaultdict(set)
    for dt, sym, fam, age in zip(sig.column("date").to_pylist(), sig.column("sym").to_pylist(),
                                 sig.column("family").to_pylist(), sig.column("setup_age").to_pylist()):
        iso = dt.isoformat() if hasattr(dt, "isoformat") else dt
        age_map[(sym, iso, fam)] = age
        nset_map[(sym, iso)].add(fam)
    print(f"# signals loaded: {sig.num_rows:,} rows, {len(age_map):,} age keys, {len(nset_map):,} sym/date keys")

    matrix_keys = {(f, rg, st, p) for (f, rg, st) in MATRIX_GROUPS for p in POLICIES}
    msum = defaultdict(float)
    mcnt = defaultdict(int)
    age_sum = defaultdict(float)
    age_cnt = defaultdict(int)
    ns_sum = defaultdict(float)
    ns_cnt = defaultdict(int)
    val_n = 0
    disc_n = 0
    stride_rows = []
    idx = 0
    pf = pq.ParquetFile(args.trades)
    cols = ["sym", "session", "family", "regime", "style", "policy", "net_r_floored", "hold_days"]
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg, columns=cols)
        d = {c: t.column(c).to_pylist() for c in cols}
        n = len(d["session"])
        for i in range(n):
            s = d["session"][i]
            nr = d["net_r_floored"][i]
            if s is None or nr is None:
                continue
            try:
                nr = float(nr)
            except (TypeError, ValueError):
                continue
            if nr != nr or nr in (float("inf"), float("-inf")):
                continue
            if s < VAL_START:
                disc_n += 1
                continue
            val_n += 1
            key = (d["family"][i], d["regime"][i], d["style"][i], d["policy"][i])
            if key in matrix_keys:
                msum[key] += nr
                mcnt[key] += 1
            age = age_map.get((d["sym"][i], s, d["family"][i]))
            if age is not None:
                b = f"d{int(age)}" if int(age) < 10 else "d10+"
                age_sum[b] += nr
                age_cnt[b] += 1
            ns = nset_map.get((d["sym"][i], s))
            if ns is not None:
                k = len(ns)
                b = "3+" if k >= 3 else str(k)
                ns_sum[b] += nr
                ns_cnt[b] += 1
            if idx % STRIDE == 0:
                stride_rows.append((s, d["hold_days"][i], nr))
            idx += 1
    check("tape recount: validation finite count", val_n == EXPECT_VAL_COUNT,
          f"{val_n:,} vs expected {EXPECT_VAL_COUNT:,}")
    check("outputs' n_val_scored == tape recount",
          all(x["n_val_scored"] == val_n for x in (r01, r29, r31, r41)))

    # matrix cells vs row01 + sidecar
    sc_by_key = {(c["family"], c["regime"], c["style"], c["policy"]): c for c in sidecar["cells"]}
    m_ok = True
    sc_ok = True
    for g in r01["p1p7_matrix"]["groups"]:
        for p in POLICIES:
            key = (g["family"], g["regime"], g["style"], p)
            cell = g["policies"][p]
            rec_mean = msum[key] / mcnt[key] if mcnt[key] else None
            m_ok = m_ok and (cell["got_n"] == mcnt[key]) and \
                (rec_mean is not None and abs(cell["got_mean"] - rec_mean) < TOL)
            sc = sc_by_key.get(key)
            sc_ok = sc_ok and sc is not None and cell["got_n"] == sc["n_val"] and \
                abs(cell["got_mean"] - sc["mean_val"]) < TOL and \
                abs(cell["got_ciLo"] - sc["ciLo_val"]) < TOL and \
                abs(cell["got_ciHi"] - sc["ciHi_val"]) < TOL
    check("P1-P7 matrix (21 cells): n/mean vs independent recount", m_ok)
    check("P1-P7 matrix (21 cells): values == frozen net sidecar", sc_ok and r01["p1p7_matrix"]["all_match"])
    check("row01 tally == sidecar tally",
          r01["tally"] == sidecar["tally"], json.dumps(r01["tally"]))

    # check cells
    cc_ok = True
    for c in r01["check_cells"]:
        key = (c["family"], c["regime"], c["style"], c["policy"])
        rec_mean = msum[key] / mcnt[key] if mcnt[key] else None
        cc_ok = cc_ok and c["got_n"] == mcnt[key] and \
            (rec_mean is not None and abs(c["got_mean"] - rec_mean) < TOL)
    check("row01 self-check cells vs independent recount", cc_ok)

    # row29 buckets
    a_ok = set(age_cnt) == {"d1", "d2", "d3"} and sum(age_cnt.values()) == val_n
    for c in r29["cells"]:
        b = c["bucket"]
        rec_mean = age_sum[b] / age_cnt[b] if age_cnt[b] else None
        a_ok = a_ok and c["n_val"] == age_cnt[b] and \
            (rec_mean is not None and abs(c["mean_val"] - rec_mean) < TOL)
    check("row29 setup-age buckets (d1/d2/d3) vs independent recount", a_ok,
          f"buckets {sorted(age_cnt)} sum {sum(age_cnt.values()):,}")

    # row31 buckets
    n_ok = set(ns_cnt) == {"1", "2", "3+"} and sum(ns_cnt.values()) == val_n
    for c in r31["cells"]:
        b = c["bucket"]
        rec_mean = ns_sum[b] / ns_cnt[b] if ns_cnt[b] else None
        n_ok = n_ok and c["n_val"] == ns_cnt[b] and \
            (rec_mean is not None and abs(c["mean_val"] - rec_mean) < TOL)
    check("row31 confluence buckets (1/2/3+) vs independent recount", n_ok,
          f"buckets {sorted(ns_cnt)} sum {sum(ns_cnt.values()):,}")

    # row41 overlay sample + metrics
    o_ok = len(r41["r_net"]) == len(r41["size_mult"]) == len(r41["r_weighted"]) == \
        len(r41["entry_date"]) == len(r41["exit_date"]) == len(stride_rows)
    check("row41 arrays length == stride sample recount", o_ok,
          f"{len(r41['r_net']):,} vs {len(stride_rows):,}")
    if o_ok:
        # df2 (overlay output) is sorted by entry_date, stable; the stride capture is
        # in tape order. Replicate the sort before positional comparison.
        cap_sorted = sorted(stride_rows, key=lambda t: t[0])  # stable by session
        rn = r41["r_net"]
        sm = r41["size_mult"]
        rw = r41["r_weighted"]
        n_bad_rn = sum(1 for i in range(len(rn)) if abs(rn[i] - cap_sorted[i][2]) > 1e-12)
        n_bad_ent = sum(1 for i in range(len(rn)) if r41["entry_date"][i] != cap_sorted[i][0])
        n_bad_rw = sum(1 for i in range(len(rw)) if abs(rw[i] - rn[i] * sm[i]) > 1e-12)
        check("row41 r_net/entry_date == stride recount (entry-sorted); r_weighted == r_net*size_mult",
              n_bad_rn == 0 and n_bad_ent == 0 and n_bad_rw == 0,
              f"bad rn {n_bad_rn}, bad entry {n_bad_ent}, bad rw {n_bad_rw}")
        n_bad_ex = sum(1 for i in range(len(rn))
                       if r41["exit_date"][i] != add_bdays(cap_sorted[i][0], int(cap_sorted[i][1]) + 2))
        check("row41 exit_date == entry + hold_days + 2 business days (recomputed)",
              n_bad_ex == 0, f"bad {n_bad_ex}")
        s = sum(rw)
        mean = s / len(rw)
        hit = sum(1 for x in rw if x > 0) / len(rw)
        msz = sum(sm) / len(sm)
        order = sorted(range(len(rw)), key=lambda i: r41["exit_date"][i])  # stable, df2 order ties
        cum = 0.0
        peak = float("-inf")   # numpy maximum.accumulate semantics: peak includes current
        dd = 0.0
        for i in order:
            cum += rw[i]
            peak = max(peak, cum)
            dd = min(dd, cum - peak)
        m = r41["metrics"]
        met_ok = abs(m["sum_r_weighted"] - s) < 1e-9 and abs(m["mean_r_weighted"] - mean) < 1e-9 \
            and abs(m["hit_rate"] - hit) < 1e-9 and abs(m["mean_size_mult"] - msz) < 1e-9 \
            and m["max_drawdown_R"] is not None and abs(m["max_drawdown_R"] - dd) < 1e-9
        check("row41 metrics recomputed from arrays", met_ok,
              f"max_dd recorded {m['max_drawdown_R']:.4f} vs recomputed {dd:.4f}")
        check("row41 no-look-ahead perturbation: 0 violations",
              r41["no_look_ahead"]["violations"] == 0 and
              r41["no_look_ahead"]["compared_rows"] > 0)

    # ---------- 3. seed scans ----------
    for tag, x in (("row01", r01), ("row29", r29), ("row31", r31)):
        ok, detail = recompute_seed_scan(x["seed_scan"])
        check(f"{tag} F12 seed scan recomputed from per-cell flags", ok, detail)
        check(f"{tag} seed-42 base recompute matches harness verdicts",
              len(x["seed_scan"]["base_recompute_mismatches"]) == 0)

    # ---------- 4. split instrumentation (F9) ----------
    split_lines = []
    with open(args.split, "r", encoding="utf-8") as f:
        for ln in f:
            if ln.strip():
                split_lines.append(json.loads(ln))
    today_rows = {r["row"] for r in split_lines if r["ts"] >= "2026-10-04"}
    check("F9 split_usage has today's runs for rows 1/29/31/41",
          {1, 29, 31, 41} <= today_rows, f"today rows: {sorted(today_rows)}")
    max_reuse = max(r.get("split_reuse_count", 0) for r in ledger_last.values())
    check("F9 max split_reuse_count == split_usage line count",
          max_reuse == len(split_lines), f"{max_reuse} vs {len(split_lines)}")
    check("F9 all four S22 ledger rows carry split_reuse_count",
          all("split_reuse_count" in r for r in ledger_last.values()))

    # ---------- 5. ledger completeness + honest bug history ----------
    need = {"session_min", "session_max", "n_val", "meanR", "ciLo", "ciHi", "verdict", "study"}
    for num in (1, 29, 31, 41):
        r = ledger_last.get(num)
        check(f"ledger row {num} present with session/n/CI/verdict fields",
              r is not None and need <= set(r), "")
    for num in (1, 29, 31):
        r = ledger_last[num]
        nv, lo, v = r["n_val"], r["ciLo"], r["verdict"]
        expect = "INSUFFICIENT" if nv < 250 else ("KEEP" if (lo is not None and lo > 0) else "REJECT")
        check(f"ledger row {num} verdict == keep rule", v == expect, f"{v} vs {expect}")
        # headline mean vs recount
        if num == 1:
            rec_mean = msum[("HVC_RECLAIM", "BEAR", "E2", "P6")] / mcnt[("HVC_RECLAIM", "BEAR", "E2", "P6")]
        elif num == 29:
            rec_mean = age_sum["d2"] / age_cnt["d2"]
        else:
            rec_mean = ns_sum["1"] / ns_cnt["1"]
        check(f"ledger row {num} meanR == independent recount",
              abs(r["meanR"] - rec_mean) < TOL, f"{r['meanR']:.6f} vs {rec_mean:.6f}")
    r41l = ledger_last.get(41, {})
    check("ledger row 41 verdict TEST-OK + NLA 0 + blocked_frac recorded",
          r41l.get("verdict") == "TEST-OK" and r41l.get("no_look_ahead_violations") == 0
          and isinstance(r41l.get("blocked_frac"), float))
    bug_rows = [r for r in ledger_order if r["row"] in (29, 31) and r["verdict"] == "INSUFFICIENT"
                and r["n_val"] == 0]
    check("honest history: interrupted-join INSUFFICIENT/n=0 rows recorded before the fix",
          len(bug_rows) >= 2, f"{len(bug_rows)} rows")
    fixed_rows = [r for r in ledger_order if r["row"] in (29, 31) and r.get("join_miss_frac") == 0.0]
    check("honest history: corrected rows record join_miss_frac 0.0",
          len(fixed_rows) >= 2, f"{len(fixed_rows)} rows")

    # ---------- 6. result MDs ----------
    def md(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    m1 = md(os.path.join(args.results_dir, "row_01.md"))
    m29 = md(os.path.join(args.results_dir, "row_29.md"))
    m31 = md(os.path.join(args.results_dir, "row_31.md"))
    m41 = md(os.path.join(args.results_dir, "row_41.md"))
    check("row_01.md has P1-P7 regression + seed scan + F9 sections",
          "P1-P7 regression" in m1 and "seed-dependence scan" in m1 and "split-reuse" in m1)
    check("row_29.md / row_31.md have seed scan + F9 sections",
          all("seed-dependence scan" in x and "split-reuse" in x for x in (m29, m31)))
    check("row_41.md has NLA test + behavioral finding",
          "No-look-ahead perturbation" in m41 and "Behavioral finding" in m41)

    # ---------- 7. hand arithmetic recorded ----------
    for tag, x in (("row01", r01), ("row29", r29), ("row31", r31)):
        ha = x["hand_arithmetic"]
        check(f"{tag} hand arithmetic all_match + max diff <= 1e-9",
              ha["all_match"] and ha["max_abs_diff"] <= 1e-9,
              f"max {ha['max_abs_diff']:.3e} over {ha['checked']} cells")

    # ---------- 8. new-policy fixtures + no-look-ahead invariance ----------
    import trade_sim  # noqa: E402  (read-only import; stdlib-only module)
    p8_bars = [{"o": 101, "h": 104, "l": 100, "c": 102, "ema10": 100.0},
               {"o": 102, "h": 103, "l": 100, "c": 99, "ema10": 100.0},
               {"o": 98, "h": 99, "l": 97, "c": 98, "ema10": 99.0},
               {"o": 98, "h": 98, "l": 98, "c": 98, "ema10": 98.0}]
    rp8 = trade_sim.run_policy("P8", "E2", p8_bars, -1, 100.0, 90.0)
    check("P8 fixture (hand arithmetic): exit 98 at idx 2, ema10 reason",
          rp8["final_price"] == 98.0 and rp8["final_idx"] == 2 and
          rp8["reason"] == "exit next open after a close below ema10",
          f"{rp8['final_price']} idx {rp8['final_idx']}")
    p8_bars2 = [dict(b) for b in p8_bars]
    p8_bars2[2] = {"o": 98, "h": 500, "l": 97, "c": 98, "ema10": 99.0}
    p8_bars2[3] = {"o": 50, "h": 50, "l": 50, "c": 50, "ema10": 50.0}
    rp8b = trade_sim.run_policy("P8", "E2", p8_bars2, -1, 100.0, 90.0)
    check("P8 no-look-ahead: future-bar perturbation leaves exit unchanged",
          rp8b["final_price"] == rp8["final_price"] and rp8b["final_idx"] == rp8["final_idx"])

    p8h_bars = [{"o": 101, "h": 106, "l": 100, "c": 105, "ema10": 103.0},
                {"o": 102, "h": 103, "l": 100, "c": 101, "ema10": 102.0},
                {"o": 101, "h": 102, "l": 99, "c": 100, "ema10": 101.0}]
    rp8h = trade_sim.run_policy("P8h", "E2", p8h_bars, -1, 100.0, 90.0)
    check("P8h fixture (hand arithmetic): 2% EMA hard stop 103*0.98=100.94 at idx 1",
          abs(rp8h["final_price"] - 100.94) < 1e-9 and rp8h["final_idx"] == 1 and
          rp8h["reason"] == "stop traded into",
          f"{rp8h['final_price']} idx {rp8h['final_idx']}")
    p8h_bars2 = [dict(b) for b in p8h_bars]
    p8h_bars2[2] = {"o": 50, "h": 50, "l": 50, "c": 50, "ema10": 50.0}
    rp8hb = trade_sim.run_policy("P8h", "E2", p8h_bars2, -1, 100.0, 90.0)
    check("P8h no-look-ahead: future-bar perturbation leaves exit unchanged",
          rp8hb["final_price"] == rp8h["final_price"] and rp8hb["final_idx"] == rp8h["final_idx"])

    p6_bars = [{"o": 101, "h": 112, "l": 100, "c": 111, "ema10": 100.0},
               {"o": 101, "h": 104, "l": 100.5, "c": 102, "ema10": 101.0},
               {"o": 100.2, "h": 101, "l": 99, "c": 99.5, "ema10": 100.0}]
    rp6 = trade_sim.run_policy("P6", "E2", p6_bars, -1, 100.0, 90.0)
    check("P6 fixture (legacy regression, hand arithmetic): BE armed, trail to 100, "
          "stop exit at 100 idx 2",
          rp6["final_price"] == 100.0 and rp6["final_idx"] == 2 and
          rp6["reason"] == "stop traded into",
          f"{rp6['final_price']} idx {rp6['final_idx']}")
    p6_bars2 = [dict(b) for b in p6_bars]
    p6_bars2[2] = {"o": 100.2, "h": 200, "l": 99, "c": 99.5, "ema10": 100.0}
    rp6b = trade_sim.run_policy("P6", "E2", p6_bars2, -1, 100.0, 90.0)
    check("P6 no-look-ahead: same-bar future values do not change the stop exit",
          rp6b["final_price"] == rp6["final_price"] and rp6b["final_idx"] == rp6["final_idx"])

    # ---------- 9. no promotion ----------
    gsha = sha256_file(args.gates)
    check("config/gates.json sha256 unchanged", gsha == GATES_SHA256, gsha[:16])
    counter = load_json(args.counter)
    check("CONFIG_COUNTER count still 10", counter.get("count") == 10)
    gtxt = open(args.gates, "r", encoding="utf-8").read()
    check("no S22/S-22 reference in gates.json",
          "S22" not in gtxt and "S-22" not in gtxt)
    scsha16 = sha256_file(args.sidecar)[:16]
    check("frozen net sidecar sha16 matches recorded", scsha16 == SIDECAR_SHA16, scsha16)

    # ---------- 10. wider_check.py invariant note ----------
    found = []
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "__pycache__")]
        if "wider_check.py" in files:
            found.append(os.path.join(base, "wider_check.py"))
    if found:
        print(f"[PASS] wider_check.py present: {found} (pins 4578/4579/4599 must be honored "
              f"by any future edit)")
    else:
        print("[NOTE] wider_check.py not found anywhere in the repo - the orchestrator's "
              "invariant 'legacy roman pins 4578/4579/4599 must not regress' is UNVERIFIABLE "
              "here (file absent; nothing was fabricated). Recorded, not smoothed.")

    print("")
    if FAILURES:
        print(f"S22 CHECK: {len(FAILURES)} FAILED:")
        for f in FAILURES:
            print(f"  - {f}")
        return 1
    print("S22 CHECK: ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
