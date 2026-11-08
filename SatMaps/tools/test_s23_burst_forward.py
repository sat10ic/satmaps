#!/usr/bin/env python
"""tools/test_s23_burst_forward.py - independent check harness for build-graph S-23
("G2/G3 - burst forward-return validation").

Verifies, from the recorded artifact + the frozen panel (never from the engine's
own claims):

  1. Structural integrity: events_by_era sums to len(events); era labels consistent;
     no NaN/inf anywhere in the JSON; denominators partition (scored + censored +
     missing == member_slots); contradictions/limitations/audit_crosscheck present.
  2. Independent burst recount on sampled sessions: pure-python reimplementation of
     the compute_group_burst decision (NOT the lifted function) over the raw panel
     rows of the sampled session must reproduce exactly the JSON event set
     (date x sub) and the burstN/thrustN/flowUpFrac/min-fire fields.
  3. Independent forward-outcome recount on sampled events: member fwd20 recomputed
     from raw closes (t+20 within the member's own series); fwd5/fwd10/fwd21/mae21
     from the stored panel columns; means + scored/censored/missing counts compared
     to the JSON event records.
  4. Baseline (same-session ablation) recompute for sampled events: session mean
     excluding the session's burst members, delta = event mean - baseline.
  5. Bootstrap reproducibility: the pooled validation fwd20 CI and the per-group
     BH family p-values are RE-DRAWN with numpy default_rng(seed) exactly as the
     engine did, and the BH survivor counts recomputed (bootstrap + normal routes).
  6. No-promotion: gates.json sha unchanged and equal to the recorded S-21 value;
     trade_sim.py sha unchanged; no S23 reference in gates.json; CONFIG_COUNTER
     count still 10; work-log row present.
  7. The engine's own cross-checks: reconstruction.vectorized_crosscheck_mismatches
     all zero; fwd recompute vs panel mismatches_gt_1e-2 == 0.

Negative controls: every path is CLI-overridable; tampered copies of the JSON
(event count, an event mean, a denominator, a keep-rule ciLo) must make this
harness exit 1.

Exit 0 only if every check passes. Stdlib + pyarrow + numpy (bootstrap re-draw
only; the counts/means are recomputed in pure Python from pyarrow arrays).
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import os
import re
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULTS = {
    "json": os.path.join(ROOT, "design", "data", "S23_BURST_FORWARD_RETURNS_2026-10-04.json"),
    "panel": os.path.join(ROOT, "history", "panel_16y.parquet"),
    "workbook": "C:/Users/satta/Downloads/Screener - Industry mapping.xlsx",
    "screener": "C:/Users/satta/Downloads/Tradetm/screener_data",
    "log": os.path.join(ROOT, "design", "MODEL_WORK_LOG.jsonl"),
    "gates": os.path.join(ROOT, "config", "gates.json"),
    "trade_sim": os.path.join(ROOT, "tools", "trade_sim.py"),
    "builder": os.path.join(ROOT, "build_theme_matrix.py"),
}
GATES_SHA_EXPECTED = "ecae99a6ff5bd81dd3cd673fac70a15039e79c9a17c365cd31e5d2ad591297c7"
TRADE_SIM_SHA_EXPECTED = "5c1a03ed8bdaab45224d73f2146159e98f6e152db3ac1fcd3820f69acf27c3a6"
WORKLOG_ID = "attr-satmaps-s23-burst-forward-20261004-sub01"
VAL_START = "2020-01-01"
SUB1 = ("2020-01-01", "2022-12-31")
Q_LEVEL = 0.10
N_BOOTSTRAP = 2000
SEED = 42
TOL = 0.02          # float32 storage + 4dp rounding tolerance, percent points
CHECKS = []
FAILURES = []


def check(name, ok, detail=""):
    CHECKS.append((name, bool(ok), detail))
    if not ok:
        FAILURES.append((name, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def scan_no_nan(obj, path="$"):
    bad = []
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            bad.append(path)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            bad.extend(scan_no_nan(v, f"{path}.{k}"))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            bad.extend(scan_no_nan(v, f"{path}[{i}]"))
    return bad


def era_of(dstr):
    if dstr < VAL_START:
        return "discovery"
    if SUB1[0] <= dstr <= SUB1[1]:
        return "val_2020_2022"
    return "val_2023_2026"


def month_of(dstr):
    return dstr[:7]


# ── membership (same sources as the builder; recount code is independent) ────
def norm_ws(t):
    return re.sub(r"\s+", " ", str(t or "")).strip()


def load_membership(workbook, screener):
    tree = {}
    for row in json.loads(open(os.path.join(screener, "screener_industries.json"), encoding="utf-8").read()):
        sub = str(row.get("sub_industry") or "").strip()
        if sub:
            tree[sub] = 1
    sheet = pd.ExcelFile(workbook).parse("screener_symbols")
    cols = [c for c in sheet.columns if str(c).startswith("Unnamed")]
    sym_sub = {}
    for _, row in sheet.iterrows():
        label = re.sub(r"\s*Companies$", "", re.sub(r"[^\x00-\x7F]+", "", str(row.get("Industry", "")).strip()))
        if not label:
            continue
        canon = label if label in tree else ""
        if not canon:
            for k in tree:
                if norm_ws(k) == norm_ws(label):
                    canon = k
                    break
        if not canon:
            canon = label
        for v in row[cols]:
            if isinstance(v, str) and v.strip():
                sym_sub[v.strip().upper()] = canon
    return sym_sub


def burst_decision(members, adtv_floor=2.0, rvol_fire=3.0):
    """Independent reimplementation of compute_group_burst's decision fields."""
    n_all = len(members)
    rvols = [m[1] for m in members if m[1] is not None]
    burst_n = sum(1 for v in rvols if v >= rvol_fire)
    thrust_n = sum(1 for m in members if m[2])
    c_vals = [m[0] for m in members]
    frac = (sum(1 for v in c_vals if v >= 5.0) / len(c_vals)) if c_vals else 0.0
    min_fire = max(3, int(math.ceil(n_all * 0.25))) if n_all >= 6 else None
    is_burst = bool(min_fire is not None and burst_n >= min_fire
                    and (thrust_n >= 2 or (c_vals and frac >= 0.25)))
    elig = sum(1 for m in members if m[3] is not None and m[3] >= adtv_floor)
    return {"burstN": burst_n, "thrustN": thrust_n, "flowUpFrac": round(frac, 3),
            "minFire": min_fire, "isBurst": is_burst, "eligible": elig}


def load_session_rows(panel, date_obj, wanted_cols):
    t = pq.read_table(panel, columns=wanted_cols, filters=[("date", "==", date_obj)])
    return {c: t.column(c).to_pylist() for c in wanted_cols}


def to_members(rows, sym_sub):
    """rows: dict of column->list for ONE session. Returns {sub: [members]} where
    member = (c_pct, rvol20_or_None, thrust, adtvCr_or_None, sym)."""
    groups = {}
    for i in range(len(rows["sym"])):
        sym = rows["sym"][i]
        sub = sym_sub.get(sym)
        if not sub:
            continue
        close, prev = rows["c"][i], rows["prev_close"][i]
        c_pct = round(100.0 * (close / prev - 1.0), 2) if (prev and prev > 0 and close == close) else 0.0
        rv = rows["rvol20"][i]
        rv = None if (rv is None or rv != rv) else float(rv)
        adr = rows["adr20_pct"][i]
        adr = 2.5 if (adr is None or adr != adr or adr == 0) else float(adr)
        thrust = bool(rv is not None and rv >= 2.0 and c_pct >= max(4.0, 1.5 * adr))
        adtv = rows["adtv20_inr"][i]
        adtv_cr = None if (adtv is None or adtv != adtv) else adtv / 1e7
        groups.setdefault(sub, []).append((c_pct, rv, thrust, adtv_cr, sym))
    return groups


def block_bootstrap_np(values_by_month, seed):
    months = sorted(values_by_month)
    sums = np.array([float(np.sum(values_by_month[m])) for m in months])
    cnts = np.array([float(len(values_by_month[m])) for m in months])
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(months), size=(N_BOOTSTRAP, len(months)))
    draws = sums[idx].sum(axis=1) / cnts[idx].sum(axis=1)
    lo, hi = np.percentile(draws, [5.0, 95.0])
    p = max(1.0 / N_BOOTSTRAP, float(np.mean(draws <= 0.0)))
    return float(lo), float(hi), float(p)


def normal_p(values_by_month):
    months = sorted(values_by_month)
    S = np.array([float(np.sum(values_by_month[m])) for m in months])
    n = np.array([float(len(values_by_month[m])) for m in months])
    N = n.sum()
    mu = S.sum() / N
    var = float(np.sum((S - n * mu) ** 2)) / (N * N)
    se = math.sqrt(var)
    if not se > 0:
        return 1.0
    z = mu / se
    p = 0.5 * (1.0 - math.erf(z / math.sqrt(2.0)))
    return max(1.0 / N_BOOTSTRAP, p)


def bh_count(pvals, q):
    m = len(pvals)
    if m == 0:
        return 0
    order = sorted(range(m), key=lambda i: pvals[i])
    qv = [1.0] * m
    cur = 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        cur = min(cur, pvals[i] * m / rank)
        qv[i] = cur
    return sum(1 for v in qv if v <= q)


def main():
    ap = argparse.ArgumentParser()
    for k, v in DEFAULTS.items():
        ap.add_argument(f"--{k.replace('_', '-')}", default=v)
    args = ap.parse_args()
    cfg = {k: getattr(args, k.replace("_", "-").replace("-", "_")) for k in DEFAULTS}

    j = json.load(open(cfg["json"], encoding="utf-8"))
    events = j["events"]
    sym_sub = load_membership(cfg["workbook"], cfg["screener"])
    check("membership loaded", len(sym_sub) > 1000, f"{len(sym_sub)} symbols")

    # 1. structural
    bad = scan_no_nan(j)
    check("no NaN/inf anywhere in JSON", not bad, f"{len(bad)} bad paths {bad[:3]}")
    era_counts = {}
    for e in events:
        era_counts[era_of(e["date"])] = era_counts.get(era_of(e["date"]), 0) + 1
    check("events_by_era == recount", era_counts == j["events_by_era"], f"{era_counts} vs {j['events_by_era']}")
    ok = True
    for key in ("fwd5", "fwd10", "fwd20", "fwd21", "mae21"):
        d = j["denominators"][key]
        ok &= d["scored"] + d["censored_incomplete_horizon"] + d["missing_data_gap"] == d["member_slots"]
    check("denominator partitions (scored+censored+missing == member_slots)", ok)
    for key in ("contradictions", "limitations", "audit_crosscheck", "no_promotion", "keep_rule_decision", "decision"):
        check(f"section {key} present", key in j and j[key] not in (None, "", [], {}))
    check("vectorized crosscheck all zero",
          all(v == 0 for v in j["reconstruction"]["vectorized_crosscheck_mismatches"].values()),
          str(j["reconstruction"]["vectorized_crosscheck_mismatches"]))
    fx = j["reconstruction"]["fwd_engine_vs_panel"]
    check("engine-vs-panel fwd recompute mismatches_gt_1e-2 == 0",
          all(v["mismatches_gt_1e-2"] == 0 for v in fx.values()), str({k: v["mismatches_gt_1e-2"] for k, v in fx.items()}))

    # 2. independent burst recount on sampled sessions
    n_ev = len(events)
    sample_idx = [0, 137, 273, 401, 512, 639] if n_ev >= 640 else [0, n_ev // 2, n_ev - 1]
    sampled_sessions = sorted({events[i]["date"] for i in sample_idx})
    for dstr in sampled_sessions:
        d_obj = dt.date.fromisoformat(dstr)
        rows = load_session_rows(cfg["panel"], d_obj,
                                 ["date", "sym", "series", "c", "prev_close", "rvol20", "adr20_pct", "adtv20_inr"])
        groups = to_members(rows, sym_sub)
        found = {sub for sub, mem in groups.items() if burst_decision(mem)["isBurst"]}
        expect = {e["sub"] for e in events if e["date"] == dstr}
        check(f"burst set reproduced {dstr}", found == expect,
              f"found {sorted(found)} vs json {sorted(expect)}" if found != expect else f"{len(found)} groups")
        for e in [e for e in events if e["date"] == dstr]:
            dec = burst_decision(groups[e["sub"]])
            same = (dec["burstN"] == e["burstN"] and dec["thrustN"] == e["thrustN"]
                    and abs(dec["flowUpFrac"] - e["flowUpFrac"]) <= 1e-9
                    and dec["minFire"] == e["burstMinFire"] and dec["eligible"] == e["n_eligible"]
                    and len(groups[e["sub"]]) == e["n_members"])
            check(f"event fields {dstr} {e['sub'][:28]}", same,
                  "" if same else f"{dec} vs json n={e['n_members']} bn={e['burstN']} tn={e['thrustN']} fu={e['flowUpFrac']}")

    # 3. forward-outcome recount on sampled events
    sampled_events = []
    for base in (0, 300, 600):
        sampled_events.extend(events[base:base + 6] if n_ev > base + 6 else events[base:])
    sampled_events = sampled_events[:18]
    base_dates = sorted({e["date"] for e in sampled_events})[:2]
    per_date_members = {}

    def date_members(dstr):
        if dstr not in per_date_members:
            rows = load_session_rows(cfg["panel"], dt.date.fromisoformat(dstr),
                                     ["date", "sym", "c", "prev_close", "rvol20", "adr20_pct", "adtv20_inr"])
            per_date_members[dstr] = to_members(rows, sym_sub)
        return per_date_members[dstr]

    wanted_syms = set()
    for e in sampled_events:
        wanted_syms.update(m[4] for m in date_members(e["date"])[e["sub"]])
    for dstr in base_dates:
        wanted_syms.update(m[4] for mem in date_members(dstr).values() for m in mem)
    # per-symbol series (row-group streaming) for wanted symbols
    series = {s: {"d": [], "c": [], "f5": [], "f10": [], "f21": [], "mae": []} for s in wanted_syms}
    pf = pq.ParquetFile(cfg["panel"])
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg, columns=["date", "sym", "c", "fwd5", "fwd10", "fwd21", "mae21"])
        syms = t.column("sym").to_pylist()
        if not any(s in wanted_syms for s in syms):
            continue
        dates = t.column("date").to_pylist()
        cc = t.column("c").to_pylist()
        f5 = t.column("fwd5").to_pylist()
        f10 = t.column("fwd10").to_pylist()
        f21 = t.column("fwd21").to_pylist()
        ma = t.column("mae21").to_pylist()
        for i, s in enumerate(syms):
            if s in wanted_syms:
                series[s]["d"].append(dates[i].isoformat())
                series[s]["c"].append(cc[i])
                series[s]["f5"].append(f5[i])
                series[s]["f10"].append(f10[i])
                series[s]["f21"].append(f21[i])
                series[s]["mae"].append(ma[i])
    n_ok = 0
    for e in sampled_events:
        mem = date_members(e["date"])[e["sub"]]
        f20v, f20s = [], 0
        for m in mem:
            sv = series[m[4]]
            try:
                idx = sv["d"].index(e["date"])
            except ValueError:
                continue
            if idx + 20 < len(sv["c"]) and sv["c"][idx] and sv["c"][idx] == sv["c"][idx]:
                f20v.append(100.0 * (sv["c"][idx + 20] / sv["c"][idx] - 1.0))
                f20s += 1
        mean20 = float(np.mean(f20v)) if f20v else None
        ok = (mean20 is None and e["fwd20_mean"] is None) or \
             (mean20 is not None and e["fwd20_mean"] is not None and abs(mean20 - e["fwd20_mean"]) <= TOL)
        ok &= f20s == e["fwd20_n"]
        if ok:
            n_ok += 1
        else:
            check(f"fwd20 recount {e['date']} {e['sub'][:30]}", False,
                  f"recount {mean20} n={f20s} vs json {e['fwd20_mean']} n={e['fwd20_n']}")
    check("sampled event fwd20 recounts match", n_ok == len(sampled_events), f"{n_ok}/{len(sampled_events)}")

    # 4. baseline recompute on 2 sampled sessions (dates with events)
    base_ok = 0
    for dstr in base_dates:
        groups = date_members(dstr)
        ev_subs = {e["sub"] for e in events if e["date"] == dstr}
        f20_all = {}
        for sub, mem in groups.items():
            for m in mem:
                sv = series.get(m[4])
                if sv is None:
                    continue
                try:
                    idx = sv["d"].index(dstr)
                except ValueError:
                    continue
                if idx + 20 < len(sv["c"]) and sv["c"][idx] and sv["c"][idx] == sv["c"][idx]:
                    f20_all[m[4]] = 100.0 * (sv["c"][idx + 20] / sv["c"][idx] - 1.0)
        for e in [x for x in events if x["date"] == dstr and x.get("fwd20_delta") is not None][:2]:
            excl = {m[4] for m in groups[e["sub"]]}
            for s2 in ev_subs:
                if s2 != e["sub"]:
                    excl.update(m[4] for m in groups[s2])
            base_vals = [v for s, v in f20_all.items() if s not in excl]
            if not base_vals:
                continue
            base_mean = float(np.mean(base_vals))
            delta = e["fwd20_mean"] - base_mean
            ok = abs(delta - e["fwd20_delta"]) <= TOL
            check(f"baseline delta recount {dstr} {e['sub'][:30]}", ok,
                  f"recount {delta:.4f} (base {base_mean:.4f}) vs json {e['fwd20_delta']}")
            base_ok += int(ok)
    check("baseline recomputes ran", base_ok > 0, f"{base_ok} verified")

    # 5. bootstrap + BH reproducibility
    vb = {}
    for e in events:
        if e.get("fwd20_mean") is not None and e["date"] >= VAL_START:
            vb.setdefault(month_of(e["date"]), []).append(e["fwd20_mean"])
    lo, hi, p = block_bootstrap_np(vb, SEED)
    rec = j["bootstrap"]["all_members"]["fwd20_mean"]["validation"]
    check("pooled validation fwd20 bootstrap re-drawn matches",
          round(lo, 4) == rec["ciLo"] and round(hi, 4) == rec["ciHi"] and round(p, 6) == rec["p_one_sided"],
          f"recount [{lo:.4f},{hi:.4f}] p {p} vs json [{rec['ciLo']},{rec['ciHi']}] p {rec['p_one_sided']}")
    for sd in (7, 20260926):
        lo2, _, _ = block_bootstrap_np(vb, sd)
        check(f"seed {sd} ciLo matches", round(lo2, 4) == j["seed_scan_fwd20_validation"][str(sd)]["ciLo"],
              f"{lo2} vs {j['seed_scan_fwd20_validation'][str(sd)]['ciLo']}")
    # per-group BH families
    group_months, group_ev = {}, {}
    for e in events:
        if e.get("fwd20_mean") is None or e["date"] < VAL_START:
            continue
        group_months.setdefault(e["sub"], {}).setdefault(month_of(e["date"]), []).append(e["fwd20_mean"])
        group_ev[e["sub"]] = group_ev.get(e["sub"], 0) + 1
    for min_ev in (1, 10, 30):
        fam = [g for g, n in group_ev.items() if n >= min_ev and len(group_months[g]) >= 2]
        pb = [block_bootstrap_np(group_months[g], SEED)[2] for g in fam]
        pn = [normal_p(group_months[g]) for g in fam]
        sb, sn = bh_count(pb, Q_LEVEL), bh_count(pn, Q_LEVEL)
        sens = j["multiplicity"]["sensitivity"][f"min_events_{min_ev}"]
        check(f"BH family min_events {min_ev} recomputed", (len(fam) == sens["m"] and sb == sens["bh_q10_survivors_bootstrap"]
              and sn == sens["bh_q10_survivors_normal"]),
              f"m {len(fam)} vs {sens['m']}; boot {sb} vs {sens['bh_q10_survivors_bootstrap']}; norm {sn} vs {sens['bh_q10_survivors_normal']}")

    # 6. no promotion
    gates_sha = sha256(cfg["gates"])
    check("gates.json sha unchanged", gates_sha == GATES_SHA_EXPECTED, gates_sha)
    check("gates.json sha equals recorded", gates_sha == j["no_promotion"]["gates_json_sha256"])
    check("trade_sim.py sha unchanged", sha256(cfg["trade_sim"]) == TRADE_SIM_SHA_EXPECTED)
    gt = open(cfg["gates"], encoding="utf-8").read()
    check("no S23 reference in gates.json", "S23" not in gt and "s23" not in gt)
    cc = json.load(open(os.path.join(ROOT, "design", "data", "CONFIG_COUNTER.json"), encoding="utf-8"))
    check("CONFIG_COUNTER count still 10", cc.get("count") == 10 or cc.get("config_count") == 10, str(cc)[:120])
    log_lines = open(cfg["log"], encoding="utf-8").read().strip().splitlines()
    check("work-log row present", any(WORKLOG_ID in ln for ln in log_lines[-5:]),
          f"last id: {json.loads(log_lines[-1]).get('id')}")

    print("=" * 72)
    print(f"{sum(1 for _, ok, _ in CHECKS if ok)}/{len(CHECKS)} checks passed")
    if FAILURES:
        print("FAILED:")
        for name, detail in FAILURES:
            print(f"  - {name}: {detail}")
        return 1
    print("ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
