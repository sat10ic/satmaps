#!/usr/bin/env python
"""tools/test_s24_seasonality_pit.py - independent check harness for build-graph S-24
("G3 - seasonality Lab row 83: PIT sector-month panels").

Verifies, from the recorded artifact + the frozen panel + the RAW bhavcopy CSVs
(never from the builder's own claims):

  1. Structural integrity: cells == 12 x groups; ok/unknown partition follows the
     n_years >= 5 rule; months series sorted/unique; no NaN/inf anywhere; the
     descriptive flags + scope analysis are present.
  2. Cell self-consistency: n_years/mean/median/std/min/max/pos_year_rate and the
     two-era means/agreement recomputed in pure Python from each cell's own
     years list.
  3. Cell<-months chain: every cell's years list re-derived from the group's
     month series (scored months only), including years_low_members.
  4. Independent full recount: the raw panel is re-read and EVERY group-month
     value (sub-industry + sector) is recomputed with an independently
     re-implemented membership loader + month-return rule; member counts must
     match exactly, means within rounding.
  5. Bootstrap reproducibility: the headline cell CI + seed scan are re-drawn
     with numpy default_rng exactly as the builder (S-19 conventions), and the
     BH survivor counts (both routes) are recomputed with an independent BH.
  6. PIT reconstruction spot checks: the spot-check pack is re-derived from the
     RAW bhavcopy CSVs (symbol close + prev close + member return + group-month
     value), including a DATE1 content-date check on every file used.
  7. No-promotion: gates.json sha unchanged and equal to the S-21 recorded
     value; trade_sim.py sha unchanged; CONFIG_COUNTER still 10; work-log row
     present; ledger row 83 present; row config hash matches; input hashes
     (panel sha16, workbook sha256) match the recorded values.

Negative controls: --json is CLI-overridable; tampered copies (cell mean,
era agreement, BH survivor count, spot close, group-month mean) must make this
harness exit 1.

Exit 0 only if every check passes. Stdlib + pyarrow + numpy (bootstrap redraw)
+ pandas (workbook parse only).
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import os
import re
import statistics
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULTS = {
    "json": os.path.join(ROOT, "design", "data", "S24_SEASONALITY_PIT_PANELS_2026-10-04.json"),
    "panel": os.path.join(ROOT, "history", "panel_16y.parquet"),
    "workbook": "C:/Users/satta/Downloads/Screener - Industry mapping.xlsx",
    "screener": "C:/Users/satta/Downloads/Tradetm/screener_data",
    "bhavcopy": "C:/Users/satta/Downloads/koreanguy/data/bhavcopy",
    "log": os.path.join(ROOT, "design", "MODEL_WORK_LOG.jsonl"),
    "ledger": os.path.join(ROOT, "design", "lab", "ledger.jsonl"),
    "row_cfg": os.path.join(ROOT, "design", "lab", "rows", "83.json"),
    "gates": os.path.join(ROOT, "config", "gates.json"),
    "trade_sim": os.path.join(ROOT, "tools", "trade_sim.py"),
    "config_counter": os.path.join(ROOT, "design", "data", "CONFIG_COUNTER.json"),
}
GATES_SHA_EXPECTED = "ecae99a6ff5bd81dd3cd673fac70a15039e79c9a17c365cd31e5d2ad591297c7"
TRADE_SIM_SHA_EXPECTED = "5c1a03ed8bdaab45224d73f2146159e98f6e152db3ac1fcd3820f69acf27c3a6"
WORKLOG_ID = "attr-satmaps-s24-seasonality-pit-20261004-sub01"
MIN_MEMBERS = 3
MIN_YEARS_CELL = 5
MIN_YEARS_ERA = 3
Q_LEVEL = 0.10
P_FLOOR = 1.0 / 2000.0
N_BOOTSTRAP = 2000
SEEDS = (7, 42, 20260926)
VAL_START = "2020-01-01"
UNMAPPED = "(unmapped)"
TOL_CELL = 2e-4          # recompute vs 4dp-rounded stored stats
TOL_CHAIN = 1e-4         # cell year values (6dp) vs months means (4dp)
TOL_GROUP = 1e-4         # full group-month recount vs 4dp stored means
TOL_BOOT = 5e-5
TOL_P = 2e-3
TOL_CLOSE_REL = 1e-4
TOL_RAW_RET = 0.02       # percent points
CHECKS = []
FAILURES = []


def check(name, ok, detail=""):
    CHECKS.append((name, bool(ok), detail))
    if not ok:
        FAILURES.append((name, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""))


def sha256_full(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def file_sha16(path):
    return sha256_full(path)[:16]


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


def norm_ws(t):
    return re.sub(r"\s+", " ", str(t or "")).strip()


def load_membership(workbook, screener):
    """Independent re-implementation of the builder's membership load
    (same rules: suffix-stripped ASCII label, tree canonicalization with a
    whitespace-normalized fallback, UNMAPPED skipped)."""
    tree = {}
    for row in json.loads(open(os.path.join(screener, "screener_industries.json"),
                               encoding="utf-8").read()):
        sub = str(row.get("sub_industry") or "").strip()
        if sub:
            tree[sub] = {"sector": str(row.get("sector") or "").strip()}
    sheet = pd.ExcelFile(workbook).parse("screener_symbols")
    cols = [c for c in sheet.columns if str(c).startswith("Unnamed")]
    labels = {}
    for _, row in sheet.iterrows():
        label = re.sub(r"\s*Companies$", "", re.sub(r"[^\x00-\x7F]+", "",
                                                    str(row.get("Industry", "")).strip()))
        if not label:
            continue
        for v in row[cols]:
            if isinstance(v, str) and v.strip():
                labels[v.strip().upper()] = label
    sym_sub = {}
    for sym, label in labels.items():
        if not label or label == UNMAPPED:
            continue
        canon = label if label in tree else ""
        if not canon:
            for k in tree:
                if norm_ws(k) == norm_ws(label):
                    canon = k
                    break
        sym_sub[sym] = canon or label
    return sym_sub, tree


def month_index(mk):
    y, m = mk.split("-")
    return int(y) * 12 + int(m)


def read_bhav_row(path, sym, expected_iso):
    """Return (close, prev_close) for sym from a bhavcopy CSV if the row's DATE1
    matches expected_iso (content-date rule, never the filename)."""
    expected = dt.date.fromisoformat(expected_iso).strftime("%d-%b-%Y").upper()
    with open(path, encoding="utf-8", errors="replace") as f:
        header = f.readline()
        cols = [c.strip() for c in header.split(",")]
        try:
            si, di, ci, pi = (cols.index("SYMBOL"), cols.index("DATE1"),
                              cols.index("CLOSE_PRICE"), cols.index("PREV_CLOSE"))
        except ValueError:
            return None
        for line in f:
            parts = line.rstrip("\n").split(",")
            if len(parts) <= max(si, di, ci, pi):
                continue
            if parts[si].strip().upper() == sym:
                if parts[di].strip().upper() != expected:
                    return None
                return float(parts[ci]), float(parts[pi])
    return None


def resolve_bhav_row(bhavcopy, sym, iso_date):
    d = dt.date.fromisoformat(iso_date)
    cands = [f"sec_bhavdata_full_{d.strftime('%d%m%Y')}.csv",
             f"cm{d.strftime('%d%b%Y').upper()}bhav.csv"]
    for name in cands:
        p = os.path.join(bhavcopy, name)
        if os.path.exists(p):
            got = read_bhav_row(p, sym, iso_date)
            if got is not None:
                return name, got
    return None, None


def redraw_ci(values_by_month, seed):
    months = sorted(values_by_month)
    sums = np.array([float(np.sum(values_by_month[m])) for m in months])
    cnts = np.array([float(len(values_by_month[m])) for m in months])
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(months), size=(N_BOOTSTRAP, len(months)))
    draws = sums[idx].sum(axis=1) / cnts[idx].sum(axis=1)
    lo, hi = np.percentile(draws, [5.0, 95.0])
    return round(float(lo), 4), round(float(hi), 4)


def bh_count(pvals, q):
    m = len(pvals)
    if m == 0:
        return 0
    order = sorted(range(m), key=lambda i: pvals[i])
    qv = [0.0] * m
    prev = 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        prev = min(prev, pvals[i] * m / rank)
        qv[i] = prev
    return sum(1 for v in qv if v <= q)


def main():
    ap = argparse.ArgumentParser()
    for k, v in DEFAULTS.items():
        ap.add_argument(f"--{k.replace('_', '-')}", default=v)
    args = ap.parse_args()
    print(f"# test_s24_seasonality_pit - checking {args.json}")

    # ── 1. structural ────────────────────────────────────────────────────────
    d = json.load(open(args.json, encoding="utf-8"))
    need = ["attribution_id", "node", "params", "config", "inputs", "membership",
            "coverage", "groups", "cells", "era_stability", "multiplicity_note",
            "headline_cell", "seed_scan_headline_ciLo", "pooled_sub_industry",
            "spot_check_pack", "hand_arithmetic", "scope_analysis", "contradictions",
            "limitations", "descriptive_only", "no_gate"]
    missing = [k for k in need if k not in d]
    check("structural: required sections present", not missing, f"missing {missing}")
    check("structural: node/row/attribution", d.get("node") == "S-24" and d.get("row") == 83
          and d.get("attribution_id") == WORKLOG_ID, "")
    bad = scan_no_nan(d)
    check("structural: no NaN/inf anywhere", not bad, f"{len(bad)} bad: {bad[:5]}")
    check("structural: descriptive flags", d.get("descriptive_only") is True
          and d.get("no_gate") is True
          and d.get("scope_analysis", {}).get("facet_min_proof", {}).get("recommendation") == "lab_only",
          "")

    groups, cells = d["groups"], d["cells"]
    check("counts: cells == 12 x groups", len(cells) == 12 * len(groups),
          f"{len(cells)} vs 12*{len(groups)}")
    per_group = {}
    for c in cells:
        per_group.setdefault((c["level"], c["group"]), []).append(c["month"])
    ok_per_group = all(sorted(ms) == list(range(1, 13)) for ms in per_group.values())
    check("counts: every group has months 1..12 exactly once",
          ok_per_group and len(per_group) == len(groups), "")
    rule_ok = all((c["status"] == "ok") == (c["n_years"] >= MIN_YEARS_CELL) for c in cells)
    check("counts: ok/unknown follows n_years >= 5", rule_ok, "")
    n_ok = sum(1 for c in cells if c["status"] == "ok")
    check("counts: era_stability summary consistent",
          d["era_stability"]["cells_total"] == len(cells)
          and d["era_stability"]["cells_ok"] == n_ok
          and d["era_stability"]["agree"] + d["era_stability"]["disagree"]
          + d["era_stability"]["era_insufficient"] == n_ok, "")

    # ── 2. cell self-consistency ─────────────────────────────────────────────
    stat_bad, era_bad = [], []
    for c in cells:
        yrs = c["years"]
        vals = [v for _, v in yrs]
        n = len(vals)
        if n != c["n_years"]:
            stat_bad.append((c["group"], c["month_name"], "n_years"))
            continue
        if n == 0:
            if c["mean"] is not None or c["status"] != "unknown":
                stat_bad.append((c["group"], c["month_name"], "empty-not-null"))
            continue
        exp = {"mean": statistics.fmean(vals), "median": statistics.median(vals),
               "min": min(vals), "max": max(vals),
               "std": statistics.stdev(vals) if n >= 2 else None,
               "pos_year_rate": sum(1 for v in vals if v > 0) / n}
        for k, e in exp.items():
            got = c[k]
            if e is None or got is None:
                if (e is None) != (got is None):
                    stat_bad.append((c["group"], c["month_name"], k))
                continue
            if abs(got - round(float(e), 4)) > TOL_CELL:
                stat_bad.append((c["group"], c["month_name"], k))
        e1 = [v for y, v in yrs if y <= 2019]
        e2 = [v for y, v in yrs if y >= 2020]
        e1m = round(statistics.fmean(e1), 4) if len(e1) >= MIN_YEARS_ERA else None
        e2m = round(statistics.fmean(e2), 4) if len(e2) >= MIN_YEARS_ERA else None
        if c["era1_years"] != len(e1) or c["era2_years"] != len(e2):
            era_bad.append((c["group"], c["month_name"], "counts"))
            continue
        for got, e in ((c["era1_mean"], e1m), (c["era2_mean"], e2m)):
            if (got is None) != (e is None) or (e is not None and abs(got - e) > TOL_CELL):
                era_bad.append((c["group"], c["month_name"], "mean"))
        agree = (e1m is not None and e2m is not None and (e1m > 0) == (e2m > 0))
        if c["era_agree"] != (agree if (e1m is not None and e2m is not None) else None):
            era_bad.append((c["group"], c["month_name"], "agree"))
    check("cells: stats recomputed from years", not stat_bad, f"{len(stat_bad)} bad {stat_bad[:3]}")
    check("cells: era stats recomputed from years", not era_bad, f"{len(era_bad)} bad {era_bad[:3]}")

    # ── 3. cell <- group months chain (ALL cells) ────────────────────────────
    gmap = {(g["level"], g["key"]): g for g in groups}
    chain_bad = []
    for c in cells:
        g = gmap[(c["level"], c["group"])]
        mm = f"-{c['month']:02d}"
        want, low = [], 0
        for mk, mean, members in g["months"]:
            if not mk.endswith(mm):
                continue
            if members >= MIN_MEMBERS:
                want.append([int(mk[:4]), mean])
            elif members >= 1:
                low += 1
        want.sort()
        got = [[y, v] for y, v in c["years"]]
        if len(want) != len(got) or c["years_low_members"] != low:
            chain_bad.append((c["group"], c["month_name"], "len/low"))
            continue
        for (y1, v1), (y2, v2) in zip(want, got):
            if y1 != y2 or abs(v1 - v2) > TOL_CHAIN:
                chain_bad.append((c["group"], c["month_name"], "value"))
                break
    check("cells: years re-derived from group months (all cells)", not chain_bad,
          f"{len(chain_bad)} bad {chain_bad[:3]}")

    months_bad = []
    for g in groups:
        keys = [m[0] for m in g["months"]]
        if keys != sorted(keys) or len(set(keys)) != len(keys):
            months_bad.append((g["key"], "order/dup"))
        for mk, mean, members in g["months"]:
            if not (isinstance(members, int) and members >= 1) or mean is None:
                months_bad.append((g["key"], mk, "shape"))
        scored = sum(1 for m in g["months"] if m[2] >= MIN_MEMBERS)
        if scored != g["months_scored"]:
            months_bad.append((g["key"], "months_scored"))
    check("months: series sorted/unique/member>=1; scored counts", not months_bad,
          f"{len(months_bad)} bad {months_bad[:3]}")

    # ── 4. independent full recount from the raw panel ───────────────────────
    print("  reading raw panel for the full independent recount...")
    sym_sub, tree = load_membership(args.workbook, args.screener)
    check("membership: mapped symbol count matches artifact",
          len(sym_sub) == d["membership"]["mapped_symbols"],
          f"{len(sym_sub)} vs {d['membership']['mapped_symbols']}")
    pf = pq.ParquetFile(args.panel)
    month_last = {}
    first, last = {}, {}
    n_rows = 0
    sessions = set()
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg, columns=["date", "sym", "c"])
        for dd, sym, cc in zip(t.column("date").to_pylist(), t.column("sym").to_pylist(),
                               t.column("c").to_pylist()):
            n_rows += 1
            if sym is None or dd is None:
                continue
            ds = dd.isoformat()
            sessions.add(ds)
            if sym not in first or ds < first[sym]:
                first[sym] = ds
            if sym not in last or ds > last[sym]:
                last[sym] = ds
            if sym not in sym_sub or cc is None:
                continue
            slot = month_last.setdefault(sym, {})
            prev = slot.get(f"{dd.year:04d}-{dd.month:02d}")
            if prev is None or ds >= prev[0]:
                slot[f"{dd.year:04d}-{dd.month:02d}"] = (ds, float(cc))
    check("panel: row/session counts match inputs",
          n_rows == d["inputs"]["panel"]["rows"] and len(sessions) == d["coverage"]["panel_sessions"],
          f"rows {n_rows}, sessions {len(sessions)}")

    sym_returns = {}
    for sym, mm in month_last.items():
        keys = sorted(mm)
        rets = []
        for k1, k2 in zip(keys, keys[1:]):
            if month_index(k2) - month_index(k1) != 1:
                continue
            if mm[k1][1] > 0:
                rets.append((k2, 100.0 * (mm[k2][1] / mm[k1][1] - 1.0)))
        sym_returns[sym] = rets
    check("panel: mapped syms with returns matches coverage",
          len(sym_returns) == d["coverage"]["mapped_symbols_with_returns"],
          f"{len(sym_returns)} vs {d['coverage']['mapped_symbols_with_returns']}")

    acc_sub, acc_sec = {}, {}
    for sym, rets in sym_returns.items():
        sub = sym_sub[sym]
        sector = tree.get(sub, {}).get("sector") or ""
        for mk, r in rets:
            acc_sub.setdefault((sub, mk), []).append(r)
            if sector:
                acc_sec.setdefault((sector, mk), []).append(r)

    def compare_group(level, acc, groups_list):
        bad = []
        json_groups = {g["key"]: g for g in groups_list if g["level"] == level}
        if set(json_groups) != {k for k, _ in acc}:
            return [("groups", "set mismatch")]
        for key, g in json_groups.items():
            want = {}
            for mk, vals in acc.items():
                if mk[0] == key:
                    want[mk[1]] = vals
            got = {m[0]: m for m in g["months"]}
            if set(want) != set(got):
                bad.append((key, "month set"))
                continue
            for mk, vals in want.items():
                mean = statistics.fmean(vals)
                if len(vals) != got[mk][2] or abs(mean - got[mk][1]) > TOL_GROUP:
                    bad.append((key, mk, len(vals), got[mk][2]))
        return bad

    bad_sub = compare_group("sub_industry", acc_sub, groups)
    check("recount: ALL sub-industry group-months match", not bad_sub,
          f"{len(bad_sub)} bad {bad_sub[:3]}")
    bad_sec = compare_group("sector", acc_sec, groups)
    check("recount: ALL sector group-months match", not bad_sec,
          f"{len(bad_sec)} bad {bad_sec[:3]}")

    # coverage by era
    cov_bad = []
    for era, cond in (("discovery", lambda s: s <= "2019-12-31"),
                      ("validation", lambda s: s >= VAL_START)):
        panel_syms = [s for s in first if cond(first[s]) or cond(last[s])]
        mapped = [s for s in panel_syms if s in sym_sub]
        with_ret = [s for s in mapped if s in sym_returns]
        rec = {"panel_symbols": len(panel_syms), "mapped_symbols": len(mapped),
               "mapped_with_returns": len(with_ret)}
        for k, v in rec.items():
            if d["coverage"]["coverage_by_era"][era][k] != v:
                cov_bad.append((era, k))
    check("coverage: era counts recomputed", not cov_bad, f"{cov_bad[:3]}")

    # ── 5. bootstrap + BH reproducibility ────────────────────────────────────
    hl = d["headline_cell"]
    hl_cell = next(c for c in cells if c["group"] == hl["group"] and c["month_name"] == hl["month_name"])
    hl_vals = {str(y): [v] for y, v in hl_cell["years"]}
    lo, hi = redraw_ci(hl_vals, 42)
    check("bootstrap: headline ci42 re-drawn exactly",
          abs(lo - hl["ci42"]["ciLo"]) <= TOL_BOOT and abs(hi - hl["ci42"]["ciHi"]) <= TOL_BOOT,
          f"redrawn [{lo}, {hi}] vs stored [{hl['ci42']['ciLo']}, {hl['ci42']['ciHi']}]")
    seed_bad = []
    for s in SEEDS:
        lo_s, _ = redraw_ci(hl_vals, s)
        if abs(lo_s - d["seed_scan_headline_ciLo"][str(s)]) > TOL_BOOT:
            seed_bad.append((s, lo_s, d["seed_scan_headline_ciLo"][str(s)]))
    check("bootstrap: seed scan re-drawn exactly", not seed_bad, f"{seed_bad[:3]}")

    testable = [c for c in cells if c["status"] == "ok" and c["std"] and c["std"] > 0]
    m = len(testable)
    if m != d["multiplicity_note"]["m_testable"]:
        check("multiplicity: m_testable matches rule", False, f"{m} vs {d['multiplicity_note']['m_testable']}")
    else:
        check("multiplicity: m_testable matches rule", True, f"m={m}")
    pz = [c["p_zero"] for c in testable]
    pc = [c["p_centered"] for c in testable]
    check("multiplicity: BH survivors recomputed (both routes)",
          bh_count(pz, Q_LEVEL) == d["multiplicity_note"]["route_zero"]["survivors"]
          and bh_count(pc, Q_LEVEL) == d["multiplicity_note"]["route_centered"]["survivors"],
          f"zero {bh_count(pz, Q_LEVEL)} vs {d['multiplicity_note']['route_zero']['survivors']}; "
          f"centered {bh_count(pc, Q_LEVEL)} vs {d['multiplicity_note']['route_centered']['survivors']}")
    base_by_group = {g["key"]: g["baseline_mean_pct"] for g in groups}
    p_bad = 0
    for c in testable:
        se = c["std"] / math.sqrt(c["n_years"])
        z = abs(c["mean"]) / se
        p_r = max(P_FLOOR, math.erfc(z / math.sqrt(2.0)))
        base = base_by_group.get(c["group"])
        d_c = c["mean"] - base if base is not None else 0.0
        p_rc = max(P_FLOOR, math.erfc(abs(d_c) / se / math.sqrt(2.0)))
        if abs(p_r - c["p_zero"]) > TOL_P or abs(p_rc - c["p_centered"]) > TOL_P:
            p_bad += 1
    check("multiplicity: per-cell p recomputed from rounded stats", p_bad == 0,
          f"{p_bad} cells beyond tol {TOL_P}")

    # ── 6. PIT spot checks vs RAW bhavcopy ───────────────────────────────────
    pack = d["spot_check_pack"]
    pack_bad, verified, unverified = [], 0, []
    eras_verified = set()
    for e in pack:
        if e["member_return_pct"] is None or e["close"] is None or e["prev_close"] is None:
            pack_bad.append((e["sym"], e["month"], "null fields"))
            continue
        if abs(100.0 * (e["close"] / e["prev_close"] - 1.0) - e["member_return_pct"]) > 1e-3:
            pack_bad.append((e["sym"], e["month"], "internal return"))
        name, got = resolve_bhav_row(args.bhavcopy, e["sym"], e["close_date"])
        if got is None:
            unverified.append((e["sym"], e["month"], "close file/date"))
            continue
        _, got_prev = resolve_bhav_row(args.bhavcopy, e["sym"], e["prev_close_date"])
        if got_prev is None:
            unverified.append((e["sym"], e["month"], "prev file/date"))
            continue
        c_raw, pc_raw = got[0], got_prev[0]
        if abs(c_raw - e["close"]) / max(abs(c_raw), 1e-9) > TOL_CLOSE_REL or \
           abs(pc_raw - e["prev_close"]) / max(abs(pc_raw), 1e-9) > TOL_CLOSE_REL:
            pack_bad.append((e["sym"], e["month"], "close value"))
            continue
        r_raw = 100.0 * (c_raw / pc_raw - 1.0)
        if abs(r_raw - e["member_return_pct"]) > TOL_RAW_RET:
            pack_bad.append((e["sym"], e["month"], "return value"))
            continue
        g = gmap[("sub_industry", e["group"])]
        gm = {mk: (mean, members) for mk, mean, members in g["months"]}.get(e["month"])
        if gm is None or gm[1] != e["group_month_members"] or \
           abs(gm[0] - e["group_month_return_pct"]) > 1e-3:
            pack_bad.append((e["sym"], e["month"], "group-month value"))
            continue
        verified += 1
        eras_verified.add(e["era"])
    check("spot: pack internal consistency", not pack_bad, f"{len(pack_bad)} bad {pack_bad[:3]}")
    check("spot: raw bhavcopy re-derivation (>= 8 of 12 verified, all match)",
          verified >= 8 and not pack_bad,
          f"verified {verified}/{len(pack)}; unverified {unverified[:4]}")
    check("spot: verified entries span both eras", len(eras_verified) == 2,
          f"eras {sorted(eras_verified)}")

    # ── 7. no-promotion + provenance ─────────────────────────────────────────
    gates_sha = sha256_full(args.gates)
    gates_txt = open(args.gates, encoding="utf-8").read()
    check("no-promotion: gates.json sha unchanged (S-21 value)",
          gates_sha == GATES_SHA_EXPECTED, gates_sha[:16])
    check("no-promotion: no S24 reference in gates.json", "S24" not in gates_txt, "")
    check("no-promotion: trade_sim.py sha unchanged",
          sha256_full(args.trade_sim) == TRADE_SIM_SHA_EXPECTED, "")
    cc = json.load(open(args.config_counter, encoding="utf-8"))
    check("no-promotion: CONFIG_COUNTER still 10", cc.get("count") == 10, str(cc.get("count")))
    log_lines = open(args.log, encoding="utf-8").read().strip().split("\n")
    check("provenance: work-log row present", any(WORKLOG_ID in ln for ln in log_lines), "")
    led = [json.loads(ln) for ln in open(args.ledger, encoding="utf-8").read().strip().split("\n")
           if ln.strip()]
    row83 = [r for r in led if r.get("row") == 83]
    check("provenance: ledger row 83 present (study panel, descriptive)",
          len(row83) >= 1 and row83[-1].get("study") == "panel"
          and row83[-1].get("verdict") == "DESCRIPTIVE", f"{len(row83)} lines")
    cfg = json.load(open(args.row_cfg, encoding="utf-8"))
    clean = {k: v for k, v in cfg.items() if not k.startswith("_")}
    h = hashlib.sha256(json.dumps(clean, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    check("provenance: row cfg hash matches artifact", h == d["config"]["hash"],
          f"{h} vs {d['config']['hash']}")
    check("provenance: panel sha16 recorded matches file",
          file_sha16(args.panel) == d["inputs"]["panel"]["sha16"], "")
    check("provenance: workbook sha256 recorded matches file",
          sha256_full(args.workbook) == d["inputs"]["workbook"]["sha256"], "")

    # ── summary ──────────────────────────────────────────────────────────────
    n_pass = sum(1 for _, ok, _ in CHECKS if ok)
    total = len(CHECKS)
    if FAILURES:
        print(f"\nRESULT: FAIL - {total - n_pass}/{total} checks failed")
        for name, detail in FAILURES:
            print(f"  FAILED: {name} - {detail}")
        return 1
    print(f"\nRESULT: ALL PASS ({n_pass}/{total} checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
