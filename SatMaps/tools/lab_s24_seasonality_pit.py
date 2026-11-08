#!/usr/bin/env python
"""tools/lab_s24_seasonality_pit.py - build-graph node S-24,
"G3 - seasonality Lab row 83: PIT sector-month panels".

WHAT THIS DOES (per the node acceptance + design/lab/queue.json row 83)
-----------------------------------------------------------------------
Builds DESCRIPTIVE point-in-time sector / sub-industry month-return panels
from the frozen 16y bhavcopy panel + the current industry mapping:

  * month returns per symbol = 100*(last close of month M / last close of
    month M-1 - 1) inside the symbol's OWN panel series (consecutive months
    only; suspension gaps are skipped and counted, never bridged);
  * equal-weight group-month returns per sub-industry and per parent sector
    (groups need >= min_members_group_month members with a return that month;
    thinner months are recorded as low-member, never scored);
  * per-group month series in the JSON (month -> [mean, members] for every
    month with >=1 member; scored flag = members >= min_members_group_month);
  * per-cell (group x calendar month) year count + mean/median/spread
    (std, min, max) + positive-year rate, over scored years only;
  * two-era stability: discovery era (months <= 2019-12) vs validation era
    (months >= 2020-01) means per cell + sign agreement, with a summary;
  * multiplicity NOTE only: BH q=0.10 across testable cells on two routes
    (cell mean vs 0; cell mean vs the group's own all-month baseline), with
    the expected false count - descriptive, NOT a gate, per queue row 83
    ("apply BH ... before any decision use");
  * 'unknown' stays unknown: cells with < min_years_cell scored years carry
    null stats + status "unknown";
  * a deterministic PIT spot-check pack (symbol month-end closes + member
    return + group-month value) that tools/test_s24_seasonality_pit.py
    re-derives from the RAW bhavcopy CSVs (not from the panel).

Membership: the ONLY mapping in this checkout is the CURRENT screener
workbook + screener_industries.json (mtime 2026-09-14; the GATEA taxonomy
fill files are absent - S-23 recorded the same). Industry classification is
therefore NOT point-in-time and is applied as-of symbol presence only:
a symbol contributes from its first panel appearance to its last (listing /
delisting bounds ARE as-of; industry history is not derivable). Recorded,
never smoothed.

REUSE (no fork): tools/lab_harness.py helpers (config_hash, file_sha16,
append_ledger, SCAN_SEEDS) and tools/s23_burst_forward.py statistics
(block_bootstrap, bh_survivors - S-19/S-21 conventions: 2000 draws, seed 42,
90% two-sided percentile CI, p floor 1/2000). lab_harness.py itself is NOT
modified; its write_result_md is NOT used because its header hard-codes
trade-tape keep-rule text (results md is written here with the same banner).

READ-ONLY LANE. No builds, no promotion, no spec_loop --record.
config/gates.json, tools/trade_sim.py, tools/build_edge_table_v2.py,
history/ parquets and EDGE_TABLE_V2_* are read-only; build_theme_matrix.py
is never read or executed here. ui/ and staging untouched.

Dependencies (disclosed): pyarrow + pandas + numpy (data work; pandas only
for the workbook parse - the same loader s23_burst_forward uses).

Run (project interpreter):
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/lab_s24_seasonality_pit.py
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import statistics
import sys
import time

import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import lab_harness as lh          # reuse: config_hash, file_sha16, append_ledger, SCAN_SEEDS  # noqa: E402
import s23_burst_forward as s23   # reuse: block_bootstrap, bh_survivors (S-19 conventions)    # noqa: E402

PANEL = os.path.join(ROOT, "history", "panel_16y.parquet")
WORKBOOK = "C:/Users/satta/Downloads/Screener - Industry mapping.xlsx"
SCREENER = "C:/Users/satta/Downloads/Tradetm/screener_data"
GATES = os.path.join(ROOT, "config", "gates.json")
TRADE_SIM = os.path.join(ROOT, "tools", "trade_sim.py")
THEME_BUILDER = os.path.join(ROOT, "build_theme_matrix.py")
ROW_CFG = os.path.join(ROOT, "design", "lab", "rows", "83.json")
OUT_JSON = os.path.join(ROOT, "design", "data", "S24_SEASONALITY_PIT_PANELS_2026-10-04.json")
RESULTS_MD = os.path.join(ROOT, "design", "lab", "results", "row_83.md")

ATTRIBUTION_ID = "attr-satmaps-s24-seasonality-pit-20261004-sub01"
BANNER = ("PROVISIONAL - descriptive seasonality panel study (PIT membership NOT derivable; "
          "current mapping applied with caveat); research only, no gate, no promotion")
ENGINE_TAG = ("descriptive-panel (equal-weight group-month means; month-block bootstrap 90% seed 42; "
              "BH q=0.10 note only; no gate; no ranking weight)")
VAL_START = "2020-01-01"           # era split boundary (S-21 frozen split)
ERA1 = ("2010-01", "2019-12")      # discovery era months
ERA2 = ("2020-01", "9999-12")      # validation era months
MIN_MEMBERS_GROUP_MONTH = 3
MIN_YEARS_CELL = 5                 # cells below -> status "unknown"
MIN_YEARS_ERA = 3                  # per-era minimum years for an era mean
Q_LEVEL = 0.10
P_FLOOR = 1.0 / 2000.0             # S-19 convention (BH ranking only)
SPOT_MONTHS = ["2013-06", "2016-06", "2019-12", "2022-06", "2025-12", "2026-09"]
GATES_SHA_EXPECTED = "ecae99a6ff5bd81dd3cd673fac70a15039e79c9a17c365cd31e5d2ad591297c7"
MONTH_NAMES = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
               "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


def sha256_full(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def mtime_iso(path):
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(path)))


def r4(x):
    return None if x is None else round(float(x), 4)


def r6(x):
    return None if x is None else round(float(x), 6)


def month_key(d):
    return f"{d.year:04d}-{d.month:02d}"


def month_index(mk):
    y, m = mk.split("-")
    return int(y) * 12 + int(m)


def era_of_month(mk):
    return "discovery" if mk <= "2019-12" else "validation"


def normal_two_sided_p(mean, se):
    if se is None or se <= 0:
        return P_FLOOR if (mean or 0.0) != 0 else 1.0
    z = abs(mean) / se
    p = math.erfc(z / math.sqrt(2.0))
    return max(P_FLOOR, p)


def cell_stats(years):
    """years: list of (year:int, value:float) -> stats dict (rounded)."""
    vals = [v for _, v in years]
    n = len(vals)
    if n == 0:
        return {"n_years": 0, "mean": None, "median": None, "std": None,
                "min": None, "max": None, "pos_year_rate": None}
    mean = statistics.fmean(vals)
    return {
        "n_years": n,
        "mean": r4(mean),
        "median": r4(statistics.median(vals)),
        "std": r4(statistics.stdev(vals)) if n >= 2 else None,
        "min": r4(min(vals)),
        "max": r4(max(vals)),
        "pos_year_rate": r4(sum(1 for v in vals if v > 0) / n),
    }


def main():
    t0 = time.time()
    ap = argparse.ArgumentParser()
    ap.add_argument("--panel", default=PANEL)
    ap.add_argument("--out", default=OUT_JSON)
    ap.add_argument("--row-cfg", default=ROW_CFG)
    args = ap.parse_args()

    print(f"# lab_s24_seasonality_pit - build-graph S-24 - {BANNER}")

    # ── config (design/lab/rows/83.json; S-22 row shape) ─────────────────────
    if not os.path.exists(args.row_cfg):
        print(f"FAIL-CLOSED: no row config at {args.row_cfg}", file=sys.stderr)
        return 2
    with open(args.row_cfg, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["_config_path"] = args.row_cfg
    cfg_hash = lh.config_hash(cfg)
    print(f"  row config {os.path.relpath(args.row_cfg, ROOT)} hash {cfg_hash}")

    # ── membership (reuse s23 loader; current mapping, not PIT) ──────────────
    print("  loading membership (current workbook + screener_industries.json)...")
    sym_sub, tree = s23.load_membership()
    labels_unresolved = sorted({s for s in sym_sub.values() if s not in tree})
    print(f"  mapped symbols {len(sym_sub):,}; sub-industry labels {len(set(sym_sub.values())):,}; "
          f"labels not resolvable in the tree: {len(labels_unresolved)}")

    # ── panel pass: per-symbol month-end closes (mapped syms) + presence ─────
    print(f"  reading {os.path.relpath(args.panel, ROOT)} (columns date,sym,c; row-group streaming)...")
    pf = pq.ParquetFile(args.panel)
    month_last = {}            # sym -> {month_key: (date_str, close)}
    sym_first = {}
    sym_last = {}
    sym_era = {}               # sym -> {"discovery": bool, "validation": bool}
    all_sessions = set()
    n_rows = 0
    n_skip_null = 0
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg, columns=["date", "sym", "c"])
        dates = t.column("date").to_pylist()
        syms = t.column("sym").to_pylist()
        closes = t.column("c").to_pylist()
        for d, sym, c in zip(dates, syms, closes):
            n_rows += 1
            if sym is None or d is None:
                continue
            ds = d.isoformat()
            all_sessions.add(ds)
            if sym not in sym_first or ds < sym_first[sym]:
                sym_first[sym] = ds
            if sym not in sym_last or ds > sym_last[sym]:
                sym_last[sym] = ds
            e = sym_era.setdefault(sym, {"discovery": False, "validation": False})
            e["discovery"] = e["discovery"] or (ds <= "2019-12-31")
            e["validation"] = e["validation"] or (ds >= VAL_START)
            if c is None:
                n_skip_null += 1
                continue
            mk = month_key(d)
            slot = month_last.setdefault(sym, {})
            prev = slot.get(mk)
            if prev is None or ds >= prev[0]:
                slot[mk] = (ds, float(c))
        if (rg + 1) % 5 == 0:
            print(f"    row group {rg + 1}/{pf.num_row_groups} ({n_rows:,} rows)")
    print(f"  panel rows {n_rows:,}; sessions {len(all_sessions):,}; syms with month data "
          f"{len(month_last):,} (mapped {sum(1 for s in month_last if s in sym_sub):,}); "
          f"null closes skipped {n_skip_null:,}")

    # ── member month returns (consecutive months only) ───────────────────────
    sym_returns_all = {}   # sym -> list[(month_key, return_pct)]
    n_gap_skips = 0
    for sym, mm in month_last.items():
        keys = sorted(mm)
        rets = []
        for k1, k2 in zip(keys, keys[1:]):
            if month_index(k2) - month_index(k1) != 1:
                n_gap_skips += 1
                continue
            c1, c2 = mm[k1][1], mm[k2][1]
            if c1 > 0:
                rets.append((k2, 100.0 * (c2 / c1 - 1.0)))
        sym_returns_all[sym] = rets
    sym_returns = {s: r for s, r in sym_returns_all.items() if s in sym_sub}
    unmapped_with_returns = sum(1 for s, r in sym_returns_all.items()
                                if s not in sym_sub and r)
    print(f"  member month returns {sum(len(v) for v in sym_returns.values()):,} (mapped); "
          f"unmapped syms with returns {unmapped_with_returns:,}; "
          f"gap-skipped month pairs {n_gap_skips:,}")

    # ── group-month aggregation (sub-industry + sector) ──────────────────────
    acc = {}      # (level, group, month) -> [member returns]
    group_members = {}   # (level, group) -> set(sym)
    for sym, rets in sym_returns.items():
        sub = sym_sub[sym]
        meta = tree.get(sub, {})
        sector = meta.get("sector") or ""
        for mk, r in rets:
            acc.setdefault(("sub_industry", sub, mk), []).append(r)
            group_members.setdefault(("sub_industry", sub), set()).add(sym)
            if sector:
                acc.setdefault(("sector", sector, mk), []).append(r)
                group_members.setdefault(("sector", sector), set()).add(sym)

    group_month = {}   # (level, group, month) -> {"mean": float, "members": int, "scored": bool}
    for key, vals in acc.items():
        group_month[key] = {"mean": statistics.fmean(vals), "members": len(vals),
                            "scored": len(vals) >= MIN_MEMBERS_GROUP_MONTH}

    # hand arithmetic: recompute every scored mean via a second, independent pass
    max_hand_diff = 0.0
    for key, vals in acc.items():
        if len(vals) >= MIN_MEMBERS_GROUP_MONTH:
            diff = abs(statistics.fmean(vals) - (sum(vals) / len(vals)))
            max_hand_diff = max(max_hand_diff, diff)
    print(f"  group-month observations {len(group_month):,} "
          f"(scored {sum(1 for v in group_month.values() if v['scored']):,}); "
          f"hand-arith max diff {max_hand_diff:.3e}")

    # ── groups summary + cells (group x calendar month) ──────────────────────
    groups = {}
    for (level, group), members in sorted(group_members.items()):
        scored_months = sorted(k[2] for k in group_month
                               if k[0] == level and k[1] == group and group_month[k]["scored"])
        any_months = sorted(k[2] for k in group_month if k[0] == level and k[1] == group)
        base_vals = [group_month[k]["mean"] for k in group_month
                     if k[0] == level and k[1] == group and group_month[k]["scored"]]
        groups[(level, group)] = {
            "key": group, "level": level,
            "sector": (tree.get(group, {}).get("sector") or "") if level == "sub_industry" else "",
            "members_ever": len(members),
            "months_total": len(any_months),
            "months_scored": len(scored_months),
            "months_low_members": len(any_months) - len(scored_months),
            "first_month": any_months[0] if any_months else None,
            "last_month": any_months[-1] if any_months else None,
            "baseline_mean_pct": r4(statistics.fmean(base_vals)) if base_vals else None,
            "months": [[k[2], r4(group_month[k]["mean"]), group_month[k]["members"]]
                       for k in sorted(kk for kk in group_month
                                       if kk[0] == level and kk[1] == group and kk[2])],
        }

    cells = []
    for (level, group), g in sorted(groups.items()):
        for m in range(1, 13):
            mk_tag = f"{m:02d}"
            years = []
            years_low = 0
            for k, gm in group_month.items():
                if k[0] != level or k[1] != group or not k[2].endswith(f"-{mk_tag}"):
                    continue
                if gm["scored"]:
                    years.append((int(k[2][:4]), gm["mean"]))
                elif gm["members"] >= 1:
                    years_low += 1
            years.sort()
            st = cell_stats(years)
            era1 = [(y, v) for y, v in years if y <= 2019]
            era2 = [(y, v) for y, v in years if y >= 2020]
            e1_mean = r4(statistics.fmean([v for _, v in era1])) if len(era1) >= MIN_YEARS_ERA else None
            e2_mean = r4(statistics.fmean([v for _, v in era2])) if len(era2) >= MIN_YEARS_ERA else None
            agree = (e1_mean is not None and e2_mean is not None
                     and (e1_mean > 0) == (e2_mean > 0))
            status = "ok" if st["n_years"] >= MIN_YEARS_CELL else "unknown"
            cells.append({
                "group": group, "level": level, "sector": g["sector"],
                "month": m, "month_name": MONTH_NAMES[m - 1],
                "status": status,
                **st,
                "era1_years": len(era1), "era1_mean": e1_mean,
                "era2_years": len(era2), "era2_mean": e2_mean,
                "era_agree": agree if (e1_mean is not None and e2_mean is not None) else None,
                "years_low_members": years_low,
                "years": [[y, r6(v)] for y, v in years],
            })
    n_cells = len(cells)
    n_ok = sum(1 for c in cells if c["status"] == "ok")
    n_unknown = n_cells - n_ok
    print(f"  groups: sub-industry {sum(1 for g in groups.values() if g['level'] == 'sub_industry')}, "
          f"sector {sum(1 for g in groups.values() if g['level'] == 'sector')}; "
          f"cells {n_cells} (ok {n_ok}, unknown {n_unknown})")

    # ── two-era stability summary ────────────────────────────────────────────
    stab = {"cells_total": n_cells, "cells_ok": n_ok,
            "agree": sum(1 for c in cells if c["era_agree"] is True),
            "disagree": sum(1 for c in cells if c["era_agree"] is False),
            "era_insufficient": sum(1 for c in cells
                                    if c["status"] == "ok" and c["era_agree"] is None)}
    stab["agree_share_of_ok"] = (r4(stab["agree"] / n_ok) if n_ok else None)
    print(f"  era stability (ok cells): agree {stab['agree']}, disagree {stab['disagree']}, "
          f"era-insufficient {stab['era_insufficient']}")

    # ── multiplicity NOTE (BH q=0.10, two routes; NOT a gate) ────────────────
    testable = [c for c in cells if c["status"] == "ok" and c["std"] and c["std"] > 0]
    for c in cells:
        c["p_zero"] = None
        c["p_centered"] = None
    base_by_group = {g["key"]: g["baseline_mean_pct"] for g in groups.values()}
    p_zero, p_cent = [], []
    for c in testable:
        se = c["std"] / math.sqrt(c["n_years"])
        pz = normal_two_sided_p(c["mean"], se)
        p_zero.append(pz)
        c["p_zero"] = round(pz, 9)
        base = base_by_group.get(c["group"])
        d = None if base is None else c["mean"] - base
        pc = normal_two_sided_p(d, se) if d is not None else 1.0
        p_cent.append(pc)
        c["p_centered"] = round(pc, 9)
    surv_z, _ = s23.bh_survivors(p_zero, Q_LEVEL)
    surv_c, _ = s23.bh_survivors(p_cent, Q_LEVEL)
    m = len(testable)
    multiplicity = {
        "note": ("BH q=0.10 across testable group-month cells; NOTE ONLY - not a gate, no "
                 "ranking weight, per queue row 83 ('before any decision use'). The null model "
                 "ignores cross-sectional correlation between groups (sector members share the "
                 "market factor) and uses a normal approximation on year-block SE; survivors "
                 "will overstate independent findings. Expected false = q*m."),
        "q": Q_LEVEL, "m_testable": m,
        "testable_rule": f"status ok (n_years >= {MIN_YEARS_CELL}) and std > 0",
        "excluded_unknown": n_unknown,
        "per_cell_p": "p_zero / p_centered stored on each cell (rounded 9dp)",
        "route_zero": {"p": "cell mean vs 0 (normal approx, year-block SE)",
                       "survivors": surv_z, "expected_false": r4(Q_LEVEL * m)},
        "route_centered": {"p": "cell mean minus group all-month baseline (normal approx)",
                           "survivors": surv_c, "expected_false": r4(Q_LEVEL * m)},
    }
    print(f"  multiplicity note: m {m}; survivors zero-route {surv_z}, centered-route {surv_c} "
          f"(expected false {Q_LEVEL * m:.1f})")

    # ── headline cell + seed scan; pooled anchor ─────────────────────────────
    ok_cells = [c for c in cells if c["status"] == "ok"]
    headline = max(ok_cells, key=lambda c: (c["n_years"], abs(c["mean"]), c["group"], c["month"]))
    hl_years = {str(y): [v] for y, v in headline["years"]}
    hl_ci42 = s23.block_bootstrap(hl_years, seed=42)
    seed_scan = {}
    for s in lh.SCAN_SEEDS:
        seed_scan[str(s)] = s23.block_bootstrap(hl_years, seed=s)["ciLo"]
    print(f"  headline cell: {headline['group']} {headline['month_name']} n_years {headline['n_years']} "
          f"mean {headline['mean']} ci42 [{hl_ci42['ciLo']}, {hl_ci42['ciHi']}]")

    pooled_vals = {}
    for k, gm in group_month.items():
        if k[0] == "sub_industry" and gm["scored"]:
            pooled_vals.setdefault(k[2], []).append(gm["mean"])
    pooled = s23.block_bootstrap(pooled_vals, seed=42)
    pooled_mean = statistics.fmean([v for vs in pooled_vals.values() for v in vs])
    print(f"  pooled sub-industry scored months {len(pooled_vals)}; mean {pooled_mean:+.4f} "
          f"ci42 [{pooled['ciLo']}, {pooled['ciHi']}]")

    # ── PIT spot-check pack (raw-bhavcopy re-derivation targets) ─────────────
    per_sym_ret = {}
    for sym, rets in sym_returns.items():
        for mk, r in rets:
            per_sym_ret.setdefault(mk, []).append((sym, r))
    spot_pack = []
    for mk in SPOT_MONTHS:
        cands = sorted(per_sym_ret.get(mk, []))
        if not cands:
            continue
        picks = [cands[0], cands[len(cands) // 3]]
        seen = set()
        for sym, r in picks:
            if sym in seen:
                continue
            seen.add(sym)
            sub = sym_sub[sym]
            mm = month_last[sym]
            keys = sorted(mm)
            prev_mk = keys[keys.index(mk) - 1]
            gkey = ("sub_industry", sub, mk)
            gm = group_month.get(gkey)
            spot_pack.append({
                "sym": sym, "month": mk, "prev_month": prev_mk,
                "close_date": mm[mk][0], "close": r4(mm[mk][1]),
                "prev_close_date": mm[prev_mk][0], "prev_close": r4(mm[prev_mk][1]),
                "member_return_pct": r6(r),
                "group": sub, "level": "sub_industry",
                "group_month_return_pct": r4(gm["mean"]) if gm and gm["scored"] else None,
                "group_month_members": gm["members"] if gm else None,
                "era": era_of_month(mk),
            })
    print(f"  spot-check pack entries {len(spot_pack)} across months {SPOT_MONTHS}")

    # ── coverage ─────────────────────────────────────────────────────────────
    mapped_syms_with_returns = set(sym_returns)
    cov = {
        "panel_sessions": len(all_sessions),
        "panel_first_session": min(all_sessions), "panel_last_session": max(all_sessions),
        "panel_symbols_total": len(sym_first),
        "mapped_symbols": len(sym_sub),
        "mapped_symbols_with_returns": len(mapped_syms_with_returns),
        "unmapped_symbols_with_returns": unmapped_with_returns,
        "coverage_by_era": {},
    }
    for era, cond in (("discovery", lambda ds: ds <= "2019-12-31"),
                      ("validation", lambda ds: ds >= VAL_START)):
        panel_syms = [s for s in sym_first if sym_era[s][era]]
        mapped = [s for s in panel_syms if s in sym_sub]
        with_ret = [s for s in mapped if s in sym_returns]
        cov["coverage_by_era"][era] = {
            "panel_symbols": len(panel_syms), "mapped_symbols": len(mapped),
            "mapped_with_returns": len(with_ret),
            "mapped_share": r4(len(mapped) / len(panel_syms)) if panel_syms else None,
        }
    print(f"  coverage: {cov['mapped_symbols_with_returns']:,} mapped syms with returns; "
          f"era shares {[v['mapped_share'] for v in cov['coverage_by_era'].values()]}")

    # ── scope analysis (prepared for the owner DEC; NOT logged here) ─────────
    scope = {
        "node": "S-24", "owner_gate": True, "dec_prepared_not_logged": True,
        "existing_dec": ("DEC-017 (2026-09-29): Lab-only descriptive; PIT sector-month panels, "
                         "per-cell year counts + spread, two-era stability, multiplicity note; "
                         "drawer facet only after minimum proof; no gate, no ranking weight, "
                         "never outranks an observed move."),
        "reopened_by": ("AUTONOMOUS_DECISIONS_REVIEW_2026-09-30 (DEC-017): the current guide "
                        "extends reviewable Index/Sector/Sub-industry graphics; old 'Lab-only' "
                        "wording cannot silently suppress that requested surface. Counts, "
                        "dispersion, eras and multiplicity remain necessary."),
        "derivable_as_of": [
            "listing/delisting bounds: a symbol contributes only between its first and last "
            "panel appearance (both eras counted; see coverage_by_era)",
            "data-era bounds: every month value carries its scored year; 2026 is partial "
            "(panel ends 2026-09-21) and is counted as such",
            "all per-cell numbers carry their own year lists (years) - recomputable evidence",
        ],
        "not_derivable": [
            "industry classification history: only the CURRENT workbook + screener_industries.json "
            "(mtime 2026-09-14) exist; GATEA taxonomy fill files are absent in this checkout; "
            "reclassification moves historical membership - never invent history",
            "symbol renames / mergers are not derivable",
            "index-level series: no index close series exists in this checkout (breadth_16y is "
            "counts, not closes) - the Index level of guide 4.3(c) is NOT built, recorded as a gap",
            "corporate actions: prices are unadjusted (census 9 / audit F7); ex-date drops inflate "
            "single months for dividend payers",
        ],
        "facet_min_proof": {
            "criteria": [
                "(i) PIT-capable membership OR a quantified reclassification sensitivity bound",
                "(ii) multiplicity-controlled survivors beyond the expected false count on a "
                "FROZEN cell family (this study computes the BH note; selection was not frozen "
                "before seeing it)",
                "(iii) an out-of-sample holdout with selection frozen before the holdout (queue "
                "row 83: 'descriptive until multiplicity control and an out-of-sample holdout "
                "are complete')",
                "(iv) the index level of guide 4.3(c) has data",
            ],
            "assessment": "criteria (ii) partially met as a NOTE only; (i), (iii), (iv) NOT met. "
                          "The panel is descriptive evidence, not a validated pattern.",
            "recommendation": "lab_only",
            "reversal_path": [
                "obtain a dated industry-membership source (or bound the reclassification effect) "
                "and re-run the panels",
                "freeze a cell family + holdout split, then show survivors beyond expected false "
                "on the holdout",
                "add an index close series for the Index level",
                "then the orchestrator/owner may open the drawer facet - rendered ONLY as a "
                "stamped shadow surface ('observed history - not a forecast'), never as a gate, "
                "ranking weight, or move-ranking input (DEC-017 terms)",
            ],
        },
        "note": "orchestrator adjudicates + logs the DEC; this lane does not log it and does not "
                "touch product UI (ui/, staging off-limits).",
    }

    # ── no-promotion evidence ────────────────────────────────────────────────
    gates_sha = sha256_full(GATES)
    trade_sim_sha = sha256_full(TRADE_SIM)
    assert gates_sha == GATES_SHA_EXPECTED, "gates.json sha changed - refusing"
    print(f"  gates.json sha {gates_sha[:16]}... unchanged (v1); trade_sim sha {trade_sim_sha[:16]}...")

    payload = {
        "attribution_id": ATTRIBUTION_ID,
        "node": "S-24", "row": 83,
        "title": "G3 - seasonality Lab row 83: PIT sector-month panels (descriptive)",
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "banner": BANNER, "engine": ENGINE_TAG,
        "descriptive_only": True, "no_gate": True,
        "params": {"min_members_group_month": MIN_MEMBERS_GROUP_MONTH,
                   "min_years_cell": MIN_YEARS_CELL, "min_years_era": MIN_YEARS_ERA,
                   "fdr_q": Q_LEVEL, "scan_seeds": list(lh.SCAN_SEEDS),
                   "era_split": "discovery <= 2019-12 | validation >= 2020-01 (S-21 frozen split boundary)"},
        "config": {"path": os.path.relpath(args.row_cfg, ROOT), "hash": cfg_hash},
        "inputs": {
            "panel": {"path": os.path.relpath(args.panel, ROOT), "sha16": lh.file_sha16(args.panel),
                      "mtime": mtime_iso(args.panel), "rows": n_rows},
            "workbook": {"path": WORKBOOK, "sha256": sha256_full(WORKBOOK),
                         "mtime": mtime_iso(WORKBOOK)},
            "screener_industries": {"path": os.path.join(SCREENER, "screener_industries.json"),
                                    "sha256": sha256_full(os.path.join(SCREENER, "screener_industries.json")),
                                    "mtime": mtime_iso(os.path.join(SCREENER, "screener_industries.json"))},
            "gates_sha256": gates_sha, "trade_sim_sha256": trade_sim_sha,
            "build_theme_matrix_sha256": sha256_full(THEME_BUILDER),
        },
        "membership": {
            "sources": "CURRENT screener workbook (screener_symbols sheet) + screener_industries.json",
            "mapped_symbols": len(sym_sub),
            "sub_industry_labels": len(set(sym_sub.values())),
            "labels_unresolved_in_tree": labels_unresolved,
            "pit_status": {"listing_asof": "derivable (panel presence bounds)",
                           "industry_asof": "NOT derivable (single current mapping; no dated "
                                            "taxonomy in checkout)",
                           "renames": "not derivable"},
            "caveat": "industry classification applied as-if current across all history; "
                      "reclassification moves historical members (S-23 recorded the same; S-24 "
                      "scope is the PIT-membership question - it remains open)",
        },
        "coverage": cov,
        "groups": sorted(groups.values(), key=lambda g: (g["level"], g["key"])),
        "cells": cells,
        "era_stability": stab,
        "multiplicity_note": multiplicity,
        "headline_cell": {"group": headline["group"], "month_name": headline["month_name"],
                          "n_years": headline["n_years"], "mean": headline["mean"],
                          "ci42": {"ciLo": hl_ci42["ciLo"], "ciHi": hl_ci42["ciHi"]}},
        "seed_scan_headline_ciLo": seed_scan,
        "pooled_sub_industry": {"n_months": len(pooled_vals), "mean_pct": r4(pooled_mean),
                                "ci42": {"ciLo": pooled["ciLo"], "ciHi": pooled["ciHi"]},
                                "caveat": "months are cross-correlated across groups; the "
                                          "month-block CI understates joint uncertainty"},
        "spot_check_pack": spot_pack,
        "hand_arithmetic": {"kind": "group-month mean recompute (second pass, sum/count)",
                            "checked": sum(1 for v in group_month.values() if v["scored"]),
                            "max_abs_diff": max_hand_diff},
        "scope_analysis": scope,
        "contradictions": [
            "queue row 83 plans 2,256 group-month cells (188 groups); the actual mapped group "
            "count differs and is recorded here as-is (see groups/cells counts)",
            "guide 4.3(c) scopes Index/Sector/Sub-industry; the Index level is not derivable in "
            "this checkout (no index close series) - recorded as a gap, not built",
            "S-23 recorded membership coverage 41.7-52.9% of panel rows; this study's symbol-level "
            "era shares are in coverage_by_era (row-level share is not recomputed here)",
        ],
        "limitations": [
            "membership current, not PIT; delisted/unmapped names excluded -> survivorship",
            "unadjusted prices (F7): ex-date drops inflate single months",
            "equal-weight group means; groups with few members are noisy (min 3 members per "
            "scored group-month; low-member months counted, never scored)",
            "year cells are thin (10-17 years); bootstrap CIs are seed-dependent (F12) - seed "
            "scan recorded; BH note ignores cross-group correlation",
            "2026 partial (panel ends 2026-09-21): OCT-DEC 2026 absent from year lists",
            "S-20 rules (CA quarantine / circuit roll / BZ exclusion) NOT applied - frozen state",
            "no corporate-action adjustment; no costs; descriptive only - no gate, no signal, "
            "no threshold, no ranking weight",
        ],
        "verification": "tools/test_s24_seasonality_pit.py (independent recount + raw-bhavcopy "
                        "spot checks + negative controls)",
    }

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=1)
    print(f"  wrote {args.out}")

    # ── results md (same banner/hash format as the S-22 results; see docstring) ─
    md = [
        "# Lab Row 83 - Sector / sub-industry seasonality (PIT sector-month panels)",
        "", f"**{BANNER}**", "",
        f"- Config: `{os.path.relpath(args.row_cfg, ROOT)}` (hash `{cfg_hash}`)",
        f"- Study type: `panel` (descriptive; no gate) - see tools/lab_s24_seasonality_pit.py",
        f"- Split (era boundary only, S-21): discovery <= 2019-12 vs validation >= 2020-01",
        f"- Multiplicity: BH q={Q_LEVEL} NOTE ONLY across {m} testable cells (not a gate)",
        f"- Data: {os.path.relpath(args.panel, ROOT)} + current workbook mapping (not PIT)",
        "", "---", "",
        f"Groups: sub-industry {sum(1 for g in groups.values() if g['level'] == 'sub_industry')}, "
        f"sector {sum(1 for g in groups.values() if g['level'] == 'sector')}. "
        f"Cells: {n_cells} total ({n_ok} ok, {n_unknown} unknown - short history).",
        "",
        f"Two-era stability (ok cells): agree {stab['agree']}, disagree {stab['disagree']}, "
        f"era-insufficient {stab['era_insufficient']} "
        f"(agree share {stab['agree_share_of_ok']}).",
        "",
        f"Multiplicity note: m={m} testable; survivors zero-route {surv_z}, centered-route "
        f"{surv_c}; expected false {Q_LEVEL * m:.1f}. Note only - no gate, no decision use.",
        "",
        f"Headline cell: {headline['group']} {headline['month_name']} (n_years "
        f"{headline['n_years']}, mean {headline['mean']}, ci42 [{hl_ci42['ciLo']}, "
        f"{hl_ci42['ciHi']}]; seed scan {seed_scan}).",
        "",
        f"Pooled sub-industry scored months {len(pooled_vals)}: mean {r4(pooled_mean)}, "
        f"ci42 [{pooled['ciLo']}, {pooled['ciHi']}] (cross-correlation caveat).",
        "",
        "## Caveats",
        "- Membership is the CURRENT workbook mapping, not point-in-time (industry history is "
        "not derivable in this checkout); listing/delisting bounds ARE as-of.",
        "- Unadjusted prices (F7); 2026 partial; equal-weight group means; thin year cells.",
        "- Descriptive only: no gate, no signal, no threshold, no ranking weight, no promotion.",
        f"- `{BANNER}`",
    ]
    os.makedirs(os.path.dirname(RESULTS_MD), exist_ok=True)
    with open(RESULTS_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print(f"  wrote {RESULTS_MD}")

    # ── ledger (S-22 append_ledger key shape; trade-tape fields overridden) ───
    lh.append_ledger(83, cfg, headline["n_years"], headline["mean"],
                     hl_ci42["ciLo"], hl_ci42["ciHi"], "DESCRIPTIVE", "n/a (note only)", extra={
                         "study": "panel", "descriptive_only": True, "no_gate": True,
                         "engine_audit": "N/A - descriptive seasonality panel study (no trade-tape scoring; S-22 trade split not re-scored)",
                         "engine": ENGINE_TAG, "rerun": False,
                         "session_min": min(all_sessions), "session_max": max(all_sessions),
                         "split_reuse_count": None,
                         "split_reuse_note": "n/a - panel study does not score the trade-tape validation split; design/lab/split_usage.jsonl intentionally NOT appended (F9 instrumentation is for trade-tape scoring runs)",
                         "headline_cell": f"{headline['group']}|{headline['month_name']}",
                         "headline_cell_n_years": headline["n_years"],
                         "n_subgroups": sum(1 for g in groups.values() if g["level"] == "sub_industry"),
                         "n_sectors": sum(1 for g in groups.values() if g["level"] == "sector"),
                         "cells_total": n_cells, "cells_ok": n_ok, "cells_unknown": n_unknown,
                         "pooled_mean_pct": r4(pooled_mean),
                         "pooled_ciLo": pooled["ciLo"], "pooled_ciHi": pooled["ciHi"],
                         "era_agree": stab["agree"], "era_disagree": stab["disagree"],
                         "era_insufficient": stab["era_insufficient"],
                         "multiplicity": {"m_testable": m, "survivors_zero_route": surv_z,
                                          "survivors_centered_route": surv_c,
                                          "expected_false": r4(Q_LEVEL * m)},
                         "seed_scan_headline_ciLo": seed_scan,
                         "hand_arithmetic_max_abs_diff": max_hand_diff,
                         "facet_recommendation": "lab_only",
                     })

    print(f"  done in {time.time() - t0:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
