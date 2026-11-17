#!/usr/bin/env python3
"""Edge hunt D2 (18 Nov 2026): a wider stop floor and a washout throttle on four accounts of edge hunt D. EXPLORATORY.
Registration: design/EDGE_HUNT_D2_PREREG_2026-11-18.md (md5-guarded). Engine, loader, orders and exits are edge_hunt_d's, imported.
Usage, from SatMaps/: BHAV=<folder> python3 tools/research/edge_hunt_d2.py [--md-only]"""
import argparse, hashlib, json, sys, warnings
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE)); warnings.simplefilter("ignore")
import edge_hunt_d as D
E, C = D.E, D.C
OUT = ROOT / "design" / "data" / "edge_hunt_d2.json"; MD = ROOT / "design" / "EDGE_HUNT_D2_2026-11-18.md"; REG = ROOT / "design" / "EDGE_HUNT_D2_PREREG_2026-11-18.md"
REG_MD5 = "4c22f1041d5427e1a51851538e2f7f79"
ACCOUNTS = (("LEADER", "SWING"), ("LEADER", "CORE_E20"), ("DIP_OPEN", "CORE_E20"), ("GAP_OPEN", "CORE_E20"))
NOISE, DD_GAIN, MED_GIVE = 15.0, 5.0, 5.0
r2 = E.r2


def wide_floor_days(P, days, stop_kind):
    """edge_hunt_d.make_days (OPEN fill) with the floor = max(1.0 usual move, 3.5% of entry) and the ceiling = max(2.5 usual moves, floor)"""
    import asym_core as A
    out = {}
    for t, d in days.items():
        js = d["js"]; e = t + 1; adr = d["adr"]; o = P.AO[e, js]
        with np.errstate(all="ignore"):
            nod = ~np.isfinite(o) | ~np.isfinite(P.AC[e, js]) | ~np.isfinite(adr); locked = P.AH[e, js] == P.AL[e, js]
            raw = A.stop_raw(P, stop_kind, t, js, o, adr); risk = (o - raw) / o * 100; floor = np.maximum(adr, 3.5); ceil = np.maximum(2.5 * adr, floor)
            st = np.where(np.isfinite(risk) & (risk < floor), o * (1 - floor / 100), raw); tw = np.isfinite(risk) & (risk > ceil)
            status = np.where(nod, 1, np.where(locked, 2, np.where(tw | ~(o - st > 0), 3, 0))).astype(np.int8)
        out[t] = dict(d, entry=o, stop=st, status=status)
    return out


def stopped10(res):
    tr = [x for x in res["trades"] if not x["open"]]
    return r2(100 * np.mean([x["reason"] in ("stop", "gap under stop") and x["exit_session"] - x["entry_session"] < 10 for x in tr]), 1) if tr else None


def block(P, dd, orders, u_last, mk, risk_fn=None, cfg=D.CFG):
    a, res = D.ten(P, dd, orders, u_last, mk, D.COSTS[0], risk_fn=risk_fn, cfg=cfg, keep=True); fs = a["first_start"]
    return {"worst_pct": a["worst_pct"], "median_pct": a["median_pct"], "best_pct": a["best_pct"], "worst_drawdown_pct": a["worst_drawdown_pct"], "trades": fs["trades"], "win_rate_pct": fs["win_rate_pct"],
            "avg_loss_pct": fs["avg_loss_pct"], "stopped_within_10_per_100": stopped10(res[0]), "plus5r": a["first_start_extra"]["plus5r"]}


def verdict(base, new):
    a = new["median_pct"] - base["median_pct"] > NOISE; b = new["worst_drawdown_pct"] - base["worst_drawdown_pct"] >= DD_GAIN and new["median_pct"] - base["median_pct"] >= -MED_GIVE
    return "worth carrying into a paper account" if (a or b) else "no clear effect here"


def study():
    import asym_core as A
    P, AGE = D.load(D.WINDOW_UNTIL); days = E.prepare(P, AGE); u_last = P.T - 1; evenings = sorted(days); wk, W10, E20 = D.slow_lines(P); Core = D.core_class(A, wk, W10, E20)
    mk = {"SWING": lambda j, u, entry, stop: A.HalfTrail(P, j, u, entry, stop), "CORE_E20": lambda j, u, entry, stop: Core(P, j, u, entry, stop, "E20")}
    O = D.build_orders(P, days); kind = lambda en: "LOW3" if en.split("_")[0] in ("LEADER", "DIP") else "DAYLOW"
    base_days = {k: D.make_days(P, days, k, "OPEN") for k in ("LOW3", "DAYLOW")}; wide_days = {k: wide_floor_days(P, days, k) for k in ("LOW3", "DAYLOW")}
    b = D.breadth_series(P)
    press = lambda t: 0.01 if (np.nanmin(b[t - 19:t + 1]) <= 15 and b[t] > b[t - 5]) else 0.005
    out = {"_meta": {"built_by": "tools/research/edge_hunt_d2.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "exploratory": True,
                     "window": f"{P.dates[evenings[0]]} .. {P.dates[evenings[-1]]}", "press_evenings": int(sum(press(t) > 0.0075 for t in evenings)), "evenings": len(evenings), "noise_points": NOISE}, "accounts": {}}
    for en, ex in ACCOUNTS:
        orders = O[en.split("_")[0]]; k = kind(en)
        base = block(P, base_days[k], orders, u_last, mk[ex]); wide = block(P, wide_days[k], orders, u_last, mk[ex])
        thr = block(P, base_days[k], orders, u_last, mk[ex], risk_fn=press); half = block(P, base_days[k], orders, u_last, mk[ex], cfg=dict(D.CFG, risk=0.005))
        out["accounts"][f"{en}|{ex}"] = {"as_in_d": base, "wide_floor": wide, "wide_floor_verdict": verdict(base, wide), "throttle": thr, "throttle_verdict": verdict(base, thr), "flat_half_risk": half,
                                         "wide_floor_meets_25_target": wide["stopped_within_10_per_100"] is not None and wide["stopped_within_10_per_100"] < 25}
    return out


def _p(x): return "n/a" if x is None else f"{x:+.1f}%"


def render(doc):
    m = doc["_meta"]; L = ["# Edge hunt D2: a wider stop floor and a washout throttle (18 Nov 2026)", "", "Attribution-ID: attr-satmaps-cloud-edge-hunt-d2-20261118-123", "",
         f"**EXPLORATORY on a used window** (signals {m['window']}; corrected price loader; Rs 1,50,000; ten starts; 0.20% a side). Rules written first (`design/EDGE_HUNT_D2_PREREG_2026-11-18.md`). "
         f"A gap under {m['noise_points']:.0f} points between two medians is noise on this data. Generated from `design/data/edge_hunt_d2.json`.", "",
         "## Stop floor: 0.5 usual daily moves (as now) against the larger of 1.0 move and 3.5%", "",
         "| Account | Floor | Worst | Median | Best | Worst drawdown | Stopped within 10 sessions, per 100 trades | Win rate | Avg loss | 5x-risk trades | Reading |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, a in doc["accounts"].items():
        nm = f"{D.EN[k.split('|')[0]]}; {D.EX[k.split('|')[1]].lower()}"
        for tag, lab, rd in (("as_in_d", "0.5 move", ""), ("wide_floor", "1.0 move / 3.5%", a["wide_floor_verdict"] + ("; meets the under-25 target" if a["wide_floor_meets_25_target"] else "; misses the under-25 target"))):
            v = a[tag]; L.append(f"| {nm} | {lab} | {_p(v['worst_pct'])} | {_p(v['median_pct'])} | {_p(v['best_pct'])} | {_p(v['worst_drawdown_pct'])} | {v['stopped_within_10_per_100']} | {v['win_rate_pct']}% | {_p(v['avg_loss_pct'])} | {v['plus5r']} | {rd} |")
    L += ["", f"## Washout throttle: 0.5% risk, 1.0% on press evenings ({m['press_evenings']} of {m['evenings']} evenings)", "",
          "| Account | Sizing | Worst | Median | Best | Worst drawdown | Reading |", "|---|---|---|---|---|---|---|"]
    for k, a in doc["accounts"].items():
        nm = f"{D.EN[k.split('|')[0]]}; {D.EX[k.split('|')[1]].lower()}"
        for tag, lab, rd in (("as_in_d", "1% always", ""), ("throttle", "0.5% / 1.0% on press", a["throttle_verdict"]), ("flat_half_risk", "0.5% always", "")):
            v = a[tag]; L.append(f"| {nm} | {lab} | {_p(v['worst_pct'])} | {_p(v['median_pct'])} | {_p(v['best_pct'])} | {_p(v['worst_drawdown_pct'])} | {rd} |")
    L += ["", "The 0.5%-always row separates the throttle from simply risking less.", ""]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--md-only", action="store_true"); a = ap.parse_args(argv)
    h = hashlib.md5(REG.read_bytes()).hexdigest()
    if h != REG_MD5: raise SystemExit(f"registration changed (md5 {h} != {REG_MD5}); refusing to run")
    if not a.md_only: OUT.write_text(json.dumps(C._clean(study()), indent=1) + "\n", encoding="utf-8")
    doc = json.loads(OUT.read_text(encoding="utf-8")); MD.write_text(render(doc), encoding="utf-8"); print("wrote", OUT.name, MD.name)


if __name__ == "__main__":
    main()
