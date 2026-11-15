#!/usr/bin/env python3
"""Tests for tools/research/build_series_sidecars.py and tools/research/study_rerun.py (no store needed).
  - the N_eff formula here equals build_findings.n_eff (its source, extracted as test_build_findings does) on hand-worked series;
  - an entry with a failing check is not stored; study_rerun refuses a substitution anchor that is not found exactly once;
  - every stored sidecar entry: an INDEPENDENT re-aggregation of its stored series equals the audited value read from the audited file by
    its own key path (not the sidecar's copy), its audited-file md5 matches today's file, and its key is a stamp in findings.json.
Run: python3 tools/research/test_build_series_sidecars.py"""
import hashlib, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "web" / "tools"))
import build_series_sidecars as B
import study_rerun as SR

FAILS = []


def check(name, cond, info=None):
    print(("ok   " if cond else "FAIL ") + name + ("" if cond or info is None else f"  {info}"))
    if not cond: FAILS.append(name)


# ---- formula = build_findings.n_eff
src = (ROOT / "web" / "tools" / "build_findings.py").read_text(encoding="utf-8")
ns = {}; exec(src[src.index("def n_eff(series"):src.index("def xnum(")], ns)
for xs in ([1, 2, 3, 4], [1, -1, 1, -1], [0.3, 0.1, 0.5, 0.2, 0.9, 0.4, 0.0, 0.7], [5, 5, 5, 5]):
    check(f"rho_neff = build_findings.n_eff on {xs}", abs(B.rho_neff(xs)[1] - ns["n_eff"](xs)) < 1e-12, [B.rho_neff(xs), ns["n_eff"](xs)])
    ps = [0, 1, 4, 5, 6, 9, 10, 11][:len(xs)]
    check(f"rho_neff = build_findings.n_eff with gaps {ps}", abs(B.rho_neff(xs, ps)[1] - ns["n_eff"](xs, ps)) < 1e-12, [B.rho_neff(xs, ps), ns["n_eff"](xs, ps)])
r, ne = B.rho_neff([1, 2, 3, 4], [0, 1, 5, 6])          # pairs (1,2), (3,4) only: (0.75 + 0.75) / 5 x 3 / 2 = 0.45
check("hand-worked gap: rho 0.45, N_eff 4 * 0.55 / 1.45; a gap is never bridged", abs(r - 0.45) < 1e-12 and abs(ne - 4 * 0.55 / 1.45) < 1e-12, [r, ne])
check("N_eff never exceeds N (negative rho clamped)", all(B.rho_neff(xs)[1] <= len(xs) + 1e-12 for xs in ([1, -1, 1, -1], [3, -3, 3, -3, 3])))
r, ne = B.rho_neff([1, 2, 3, 4])                     # mean 2.5; lag-1 sum (-1.5)(-0.5)+(-0.5)(0.5)+(0.5)(1.5) = 1.25; var sum 5 -> rho 0.25
check("hand-worked rho 0.25, N_eff 4 * 0.75 / 1.25 = 2.4", abs(r - 0.25) < 1e-12 and abs(ne - 2.4) < 1e-12, [r, ne])

# ---- a failing check is not stored
ok, e = B.entry("trades", [{"date": "d1", "n": 3, "value": 0.1}, {"date": "d2", "n": 1, "value": -0.2}], [B.chk("x", 0.1, 0.10004), B.chk("y", 1, 2, False)], "t")
check("an entry with a failing check reports not ok", not ok and e["checks"][1]["equal"] is False)
cap = {"base": {"NEXT_OPEN|LOW3": [{"date": "d1", "n": 2, "mean": -0.5}]}, "rows": {}}
aud = {"base": {"NEXT_OPEN|LOW3": {"n": 3, "net_mean_r": {"HALF3_TRAIL": -0.5}, "day_net_mean_r_primary_exit": {"mean": -0.5, "days": 1}}}, "rows": []}
keep = B.ASYM_STAMPS
try:
    B.ASYM_STAMPS = {"average_stock.main": (None, "plain")}
    good, bad = B.asym_entries(cap, aud)
    check("a stamp whose series does not reproduce is listed under not_stored, not stored", not good and "average_stock.main" in bad and bad["average_stock.main"]["why"][0]["what"] == "trades (n)")
finally:
    B.ASYM_STAMPS = keep
try:
    SR._subst("abc abc", "abc", "x"); check("study_rerun refuses an anchor found twice", False)
except SystemExit as e_:
    check("study_rerun refuses an anchor found twice", "found 2 times" in str(e_))
try:
    SR._subst("abc", "zzz", "x"); check("study_rerun refuses a missing anchor", False)
except SystemExit as e_:
    check("study_rerun refuses a missing anchor", "found 0 times" in str(e_))

# ---- stored sidecars: independent re-aggregation against the audited files
FIND = json.loads((ROOT / "web" / "public" / "data" / "findings.json").read_text(encoding="utf-8"))["findings"]
PX = "HALF3_TRAIL"


def r4(x): return round(float(x), 4)


def asym_expected(aud, key):
    rid, kind = B.ASYM_STAMPS[key]
    if rid is None:
        b = aud["base"]["NEXT_OPEN|LOW3"]; return {"n": b["n"], "per_trade": b["net_mean_r"][PX], "per_day": b["day_net_mean_r_primary_exit"]["mean"]}
    if kind == "robust":
        c = aud["robustness"][rid]["concentration"]; return {"per_trade": c["net_mean_r_per_trade_without_top_5_stocks"], "per_day": c["net_mean_r_per_day_without_top_5_stocks"]["mean"]}
    r = next(x for x in aud["rows"] if x["id"] == rid); return {"n": r["n"], "per_trade": r["net_mean_r"][PX], "per_day": r["day_net_mean_r_primary_exit"]["mean"]}


def exp_expected(aud, key):
    if key.startswith("list_tiers."):
        v = aud["verdict"][key.split(".", 1)[1]]; return {"n": v["late_fills_full_horizon"], "per_trade": v["net_pess_HALF3_per_trade_late"], "per_day": v["own_net_pess_HALF3_per_day_late"]["mean"]}
    _, path, _ = B.EXP_STAMPS[key]
    a = next(b for b in aud["signs"][path[1]]["bins"] if b["bin"] == path[2]) if path[0] == "signs" else aud[path[0]][path[1]]
    return {"n": a["n"]}


n_stored = 0
for study, exp_fn in (("asym_map", asym_expected), ("explosion_signs", exp_expected)):
    p = B.SER / f"{study}_series.json"
    if not p.exists():
        print(f"skip {p.name}: not built here (needs BHAV)"); continue
    d = json.loads(p.read_text(encoding="utf-8")); aud_p = ROOT / "design" / "data" / f"{study}.json"; aud = json.loads(aud_p.read_text(encoding="utf-8"))
    check(f"{study}: sidecar names today's audited file (md5)", d["_meta"]["audited_md5"] == hashlib.md5(aud_p.read_bytes()).hexdigest())
    for key, e in d["stamps"].items():
        n_stored += 1; fid, sk = key.split(".", 1)
        check(f"{key}: a stamp in findings.json", fid in FIND and sk in (FIND[fid].get("stats") or {}))
        ser = e["series"]; want = exp_fn(aud, key); N = sum(s["n"] for s in ser)
        got = {"n": N, "per_trade": r4(sum(s["n"] * s["value"] for s in ser) / N), "per_day": r4(sum(s["value"] for s in ser) / len(ser))}
        if study == "explosion_signs" and not key.startswith("list_tiers."):
            hk = B.EXP_STAMPS[key][2]; bs = d["base_series"]
            got = {"n": N, "lift": r4((sum(s["hits"] for s in ser) / N) / (sum(x[hk] for x in bs) / sum(x["n"] for x in bs)))}
            _, path, _ = B.EXP_STAMPS[key]
            a_ = next(b for b in aud["signs"][path[1]]["bins"] if b["bin"] == path[2]) if path[0] == "signs" else aud[path[0]][path[1]]
            want["lift"] = a_["lift_run_mixed" if hk == "hits_run_mixed" else "lift"]
        check(f"{key}: series re-aggregates to the audited {', '.join(want)}", all(got[k] == v for k, v in want.items()), [got, want])
        ci = {d_: i_ for i_, d_ in enumerate(d["_meta"]["calendar"])}
        check(f"{key}: N = evenings in the series; N_eff from the series (neighbouring evenings of the calendar)", e["n_evenings"] == len(ser) and e["n_eff"] <= len(ser)
              and abs(B.rho_neff([s["value"] for s in ser], [ci[s["date"]] for s in ser])[1] - e["n_eff"]) < 1e-3)
        check(f"{key}: every stored check passed", all(c["equal"] for c in e["checks"]))
print(f"\n{n_stored} stored stamps checked")
print(f"{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED'}")
sys.exit(1 if FAILS else 0)
