#!/usr/bin/env python3
"""First-entry / newly-liquid check of studies 1 and 2 (16 Nov 2026). A DESCRIPTIVE CHECK, not a new study: no tier is changed here.

The method addendum (design/STUDY_METHOD_ADDENDUM_2026-11-16.md) asks every study for the share of its entries made by stocks in their first
20 evenings in the liquid list ("newly liquid": liquid age under 20, web/tools/liquid_age.py) and for its headline with them removed from
BOTH the row and its benchmark. The audit at 03d32ce did this for study 3 and ride the wave only. Study 1 (asymmetry map) uses every
qualifying evening, not first entries, so the trap need not apply the same way; it is measured anyway.

How (tools/research/study_rerun.py): each study is re-run through its own unchanged code on its own loader (stalk_core.load_panel), first as
written ("orig": must reproduce the audited design/data/asym_map.json and explosion_signs.json; checked key by key and the run stops if not),
then with newly-liquid stock-days removed ("seasoned"): study 1 drops them from each evening's universe (so from every row AND from BASE,
the average-stock benchmark); study 2 drops them from its stock-day rows (so from every sign's numerator and base, every list, the control
and the learned score's fit). The account simulations (tools/research/asym_portfolio.py) are re-run with its own functions: the share of
trades taken that were newly liquid, and the account with newly-liquid signals removed (1% risk, the same ten start dates).
Materiality (as the 03d32ce audit): a lift or rate moving by 10% or more of its value, an R figure moving by 0.05R or more, or a sign
change (a lift crossing 1); a tier or label change is listed beside it.
Writes design/data/first_entry_check_s12.json and design/FIRST_ENTRY_CHECK_STUDIES_1_2_2026-11-16.md (generated from the JSON).
Usage, from SatMaps/: BHAV=<folder> python3 tools/research/first_entry_check_s12.py [--work DIR] [--md-only] [--data DIR --out-json F --out-md F]
"""
import argparse, json, os, sys, tempfile
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(HERE))
import study_rerun as SR

DATA = ROOT / "design" / "data"
OUT = DATA / "first_entry_check_s12.json"
MD = ROOT / "design" / "FIRST_ENTRY_CHECK_STUDIES_1_2_2026-11-16.md"
PX = "HALF3_TRAIL"
R_MAT, REL_MAT = 0.05, 0.10

S1_ROWS = [("MOTION_20", "in motion, up 20%+ in 5 sessions (passed)", "D|IN_MOTION|ret5_pct|20..999|LOW3"),
           ("LEAD_RS95", "strength rank 95+ (LEAD)", "D|ALL|rs63|95..101|LOW3"),
           ("NEARHIGH_RS95", "near high, strength 95+", "D|NEAR_HIGH|rs63|95..101|LOW3"),
           ("TIGHT_0_0.8", "tightest: 3-day span under 0.8 normal days", "D|ALL|coil3|0..0.8|LOW3"),
           ("TIGHT_0.8_1", "span 0.8-1", "D|ALL|coil3|0.8..1|LOW3"),
           ("TIGHT_1_1.3", "span 1-1.3", "D|ALL|coil3|1..1.3|LOW3"),
           ("TIGHT_1.3_1.8", "span 1.3-1.8", "D|ALL|coil3|1.3..1.8|LOW3"),
           ("TIGHT_1.8_UP", "loosest: span 1.8+", "D|ALL|coil3|1.8..99|LOW3")]
LANES = ("LEADER_95", "MOTION_20", "NEARHIGH_95")
S2_SIGNS = [("results filed after the close (strict)", ["results_sign", "results_v1"]),
            ("up 10%+ today", ["signs", "ret_today", "10+"]), ("last 10%+ day 2-5 sessions ago", ["signs", "since10_split", "2-5 sessions ago"]),
            ("three or more 10% days in 60 sessions", ["signs", "n10_60", "3+"]), ("no 10% day in 250 sessions", ["signs", "since10_split", "none"]),
            ("3-day span under one normal day", ["compression_summary", "3-day span under 1 normal day"]),
            ("volume under half its median", ["compression_summary", "today's volume under half its 50-session median"]),
            ("heavy delivery (z 2+)", ["signs", "deliv_z", "2+"]), ("volume 4x its median", ["signs", "vol_x", "4+"])]
S2_LISTS = ["S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "LEARNED_TOP20"]


def r4(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 4)


def diff_paths(a, b, p="", out=None):
    out = [] if out is None else out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b: out.append(f"{p}/{k} missing")
            else: diff_paths(a[k], b[k], f"{p}/{k}", out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b): out.append(f"{p} length {len(a)} vs {len(b)}")
        else:
            for i, (x, y) in enumerate(zip(a, b)): diff_paths(x, y, f"{p}[{i}]", out)
    elif a != b: out.append(f"{p}: {a!r} vs {b!r}")
    return out


def reproduce(study, audited, mine, skip_meta):
    keys = [k for k in audited if k != "_meta"]
    d = []
    for k in keys:
        a = audited[k]; b = mine.get(k)
        if k == "robustness": b = {r: (b or {}).get(r) for r in a}       # the re-run adds robustness for the check's extra rows; the audited ones must equal
        d += diff_paths(a, b, k)
    d += [x for x in diff_paths(audited["_meta"], mine["_meta"], "_meta") if not any(x.startswith(f"_meta/{s}") for s in skip_meta)]
    return {"study": study, "keys_compared": keys + ["_meta (except " + ", ".join(skip_meta) + ")"], "differences": len(d), "first_differences": d[:10], "exact": not d}


def moved_r(a, b):
    if a is None or b is None: return False
    return bool(abs(b - a) >= R_MAT - 1e-12 or (np.sign(a) != np.sign(b) and a != 0))


def moved_rel(a, b, cross=None):
    if a is None or b is None: return False
    if cross is not None and (a - cross) * (b - cross) < 0: return True
    return bool(a != 0 and abs(b - a) / abs(a) >= REL_MAT - 1e-12)


# ------------------------------------------------------------------ study 1
def s1_row(doc, rid):
    rows = {r["id"]: r for r in doc["rows"]}; r = rows[rid]; rb = doc["robustness"].get(rid, {}).get("concentration") or {}
    ex = r["excess"][PX]; own = r["day_net_mean_r_primary_exit"]
    return {"tier": r["tier"], "trades": r["n"], "stocks": r["stocks"], "days": r["days"], "net_r_per_trade": r["net_mean_r"][PX],
            "net_r_per_day": {k: own[k] for k in ("mean", "lo", "hi")}, "excess_per_day": {k: ex[k] for k in ("mean", "lo", "hi")},
            "q": r.get("q"), "lacks": r.get("lacks_v2"), "without_top5_per_trade": rb.get("net_mean_r_per_trade_without_top_5_stocks"),
            "without_top5_per_day": (rb.get("net_mean_r_per_day_without_top_5_stocks") or {}).get("mean"), "top5_stocks": rb.get("top_5_stocks")}


def s1_base(doc):
    b = doc["base"]["NEXT_OPEN|LOW3"]; own = b["day_net_mean_r_primary_exit"]
    return {"trades": b["n"], "stocks": b["stocks"], "net_r_per_trade": b["net_mean_r"][PX], "net_r_per_day": {k: own[k] for k in ("mean", "lo", "hi")}}


def study1(o, s):
    out = {"benchmark": {"label": "the average liquid stock (BASE, next open, LOW3 stop)", "with": s1_base(o), "without": s1_base(s)}, "rows": []}
    bw, bs = out["benchmark"]["with"], out["benchmark"]["without"]
    out["benchmark"]["newly_liquid_share_pct"] = round(100 * (bw["trades"] - bs["trades"]) / bw["trades"], 2)
    out["benchmark"]["material"] = moved_r(bw["net_r_per_trade"], bs["net_r_per_trade"]) or moved_r(bw["net_r_per_day"]["mean"], bs["net_r_per_day"]["mean"])
    for key, label, rid in S1_ROWS:
        w, x = s1_row(o, rid), s1_row(s, rid)
        why = []
        if moved_r(w["net_r_per_trade"], x["net_r_per_trade"]): why.append("net R per trade")
        if moved_r(w["net_r_per_day"]["mean"], x["net_r_per_day"]["mean"]): why.append("net R per day")
        if moved_r(w["excess_per_day"]["mean"], x["excess_per_day"]["mean"]): why.append("excess over the average stock")
        if moved_r(w["without_top5_per_trade"], x["without_top5_per_trade"]): why.append("without top five, per trade")
        out["rows"].append({"key": key, "label": label, "row": rid, "with": w, "without": x, "newly_liquid_share_pct": round(100 * (w["trades"] - x["trades"]) / w["trades"], 2),
                            "tier_changes": w["tier"] != x["tier"], "material": bool(why), "material_on": why})
    out["edge_rows_with"] = o["_meta"]["edge_rows"]; out["edge_rows_without"] = s["_meta"]["edge_rows"]
    out["tiers_with"] = o["_meta"]["tiers"]; out["tiers_without"] = s["_meta"]["tiers"]
    return out


def portfolios(work, data=DATA):
    """the account simulations through asym_portfolio's own functions: reproduce the audited 1% run and ten starts, then remove newly-liquid signals"""
    cache = Path(work) / "portfolio_check.json"
    fp = SR.fingerprint("asym_map") + str((HERE / "asym_portfolio.py").stat().st_size)
    if cache.exists():
        c = json.loads(cache.read_text(encoding="utf-8"))
        if c.get("_fingerprint") == fp: return c
    import asym_portfolio as AP
    import liquid_age as LA
    from stalk_core import load_panel
    aud = json.loads((Path(data) / "asym_portfolio.json").read_text(encoding="utf-8"))
    P = load_panel(); AGE = LA.liquid_age(LA.liquid_list(P))
    inputs = AP.build_inputs(P); u_first, u_last = min(inputs) + 1, P.T - 1
    days_sorted = sorted(inputs); starts = [days_sorted[i] for i in range(0, 150, 15)]
    res = {"_fingerprint": fp, "lanes": {}}
    for name in LANES:
        cd = AP.cands_for(inputs, lambda d, n=name: AP.lane_mask(n, d, []))
        cs = {t: [c for c in v if AGE[t, c[0]] >= SR.SEASONED_AT] for t, v in cd.items()}
        lane = {}
        for tag, cands in (("with", cd), ("without", cs)):
            full = AP.run_portfolio(P, cands, u_first, u_last, 0.01); sm = AP.summarise(full)
            tr = full["trades"]; nl = sum(1 for x in tr if AGE[x["entry_session"] - 1, x["sym_j"]] < SR.SEASONED_AT)
            runs = []
            for t0_ in starts:
                sub = {t: v for t, v in cands.items() if t >= t0_}; s2 = AP.summarise(AP.run_portfolio(P, sub, t0_ + 1, u_last, 0.01))
                runs.append({"start_signal": str(P.dates[t0_]), "return_pct": s2["total_return_pct"], "max_drawdown_pct": s2["max_drawdown_pct"], "trades": s2["trades"]})
            rr = [x["return_pct"] for x in runs]
            lane[tag] = {"end_equity": sm["end_equity"], "return_pct": sm["total_return_pct"], "max_drawdown_pct": sm["max_drawdown_pct"], "trades": sm["trades"],
                         "expectancy_r_net": sm["expectancy_r_net"], "newly_liquid_trades": nl, "newly_liquid_share_pct": round(100 * nl / max(1, len(tr)), 2),
                         "starts": runs, "starts_min_pct": min(rr), "starts_median_pct": float(np.median(rr)), "starts_max_pct": max(rr),
                         "starts_positive": sum(1 for x in rr if x > 0)}
            lane[tag]["signals_newly_liquid_share_pct"] = round(100 * sum(1 for t, v in cd.items() for c in v if AGE[t, c[0]] < SR.SEASONED_AT) / max(1, sum(len(v) for v in cd.values())), 2) if tag == "with" else None
        A_ = aud["lanes"][name]; a1 = A_["by_risk"]["1.0%"]
        lane["reproduces_audited"] = {"end_equity": a1["end_equity"] == lane["with"]["end_equity"], "return_pct": a1["total_return_pct"] == lane["with"]["return_pct"],
                                      "trades": a1["trades"] == lane["with"]["trades"], "expectancy_r_net": a1["expectancy_r_net"] == lane["with"]["expectancy_r_net"],
                                      "ten_starts": [x["return_pct"] for x in A_["start_dates"]["runs"]] == [x["return_pct"] for x in lane["with"]["starts"]]}
        w, x = lane["with"], lane["without"]
        why = []
        if moved_r(w["expectancy_r_net"], x["expectancy_r_net"]): why.append("net R per trade (expectancy)")
        if bool(np.sign(w["return_pct"]) != np.sign(x["return_pct"])): why.append("account result changes sign")
        if w["starts_positive"] != x["starts_positive"]: why.append("number of the ten starts that grew changes")
        lane["material"] = bool(why); lane["material_on"] = why
        res["lanes"][name] = lane
    cache.write_text(json.dumps(res, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    return res


# ------------------------------------------------------------------ study 2
def s2_get(doc, path):
    if path[0] == "signs":
        return next(b for b in doc["signs"][path[1]]["bins"] if b["bin"] == path[2])
    return doc[path[0]][path[1]]


def study2(o, s):
    signs = []
    for label, path in S2_SIGNS:
        a, b = s2_get(o, path), s2_get(s, path)
        signs.append({"label": label, "path": path, "with": {"stock_days": a["n"], "lift": a["lift"]}, "without": {"stock_days": b["n"], "lift": b["lift"]},
                      "newly_liquid_share_pct": round(100 * (a["n"] - b["n"]) / a["n"], 2), "material": moved_rel(a["lift"], b["lift"], cross=1.0)})
    lists = []
    for nm in S2_LISTS:
        def get(doc):
            st = doc["learned"]["late"] if nm == "LEARNED_TOP20" else doc["stacks"][nm]["late"]; v = doc["verdict"][nm]
            own, ex = v["own_net_pess_HALF3_per_day_late"] or {}, v["excess_late"] or {}
            return {"label": v["label"], "late_names": st.get("names"), "late_hit_rate_pct": st.get("p_pct"), "late_base_pct": st.get("base_pct"),
                    "late_fills": v["late_fills_full_horizon"], "own_r_per_day": {k: own.get(k) for k in ("mean", "lo", "hi")},
                    "excess_per_day": {k: ex.get(k) for k in ("mean", "lo", "hi")}, "q_late": v["q_late"]}
        a, b = get(o), get(s)
        why = []
        if moved_rel(a["late_hit_rate_pct"], b["late_hit_rate_pct"]): why.append("late hit rate")
        if moved_r(a["own_r_per_day"]["mean"], b["own_r_per_day"]["mean"]): why.append("own R per day")
        if moved_r(a["excess_per_day"]["mean"], b["excess_per_day"]["mean"]): why.append("excess over control")
        lists.append({"list": nm, "with": a, "without": b, "newly_liquid_share_of_late_names_pct": round(100 * (a["late_names"] - b["late_names"]) / a["late_names"], 2) if a["late_names"] else None,
                      "newly_liquid_share_of_late_fills_pct": round(100 * (a["late_fills"] - b["late_fills"]) / a["late_fills"], 2) if a["late_fills"] else None,
                      "label_changes": a["label"] != b["label"], "material": bool(why), "material_on": why})
    base = {"with": {"stock_days": o["base"]["stock_days"], "rate_pct": o["base"]["p_explosion_next_day_pct"]},
            "without": {"stock_days": s["base"]["stock_days"], "rate_pct": s["base"]["p_explosion_next_day_pct"]}}
    base["newly_liquid_share_pct"] = round(100 * (base["with"]["stock_days"] - base["without"]["stock_days"]) / base["with"]["stock_days"], 2)
    return {"base": base, "signs": signs, "lists": lists}


# ------------------------------------------------------------------ report
def f3(x, sign=True):
    return "n/a" if x is None else (f"{x:+.3f}" if sign else f"{x:.3f}")


def rng(d):
    return "n/a" if not d or d.get("mean") is None else f"{d['mean']:+.3f} ({d['lo']:+.3f} to {d['hi']:+.3f})" if d.get("lo") is not None else f"{d['mean']:+.3f}"


def write_md(doc, md=None):
    s1, pf, s2 = doc["study1"], doc["portfolios"], doc["study2"]; b = s1["benchmark"]
    yn = lambda r: "**yes**" if r["material"] else "no"
    ok = all(r["exact"] for r in doc["reproduction"].values())
    L = ["# First-entry check of studies 1 and 2 (16 Nov 2026)", "",
         "Generated by `tools/research/first_entry_check_s12.py` from `design/data/first_entry_check_s12.json`. **A descriptive check, not a new study: no tier is changed here.**", "",
         f"*Newly liquid* = a stock in its first {SR.SEASONED_AT} evenings in the liquid list (`web/tools/liquid_age.py`). Each study was re-run through its own code on its own price loader: "
         f"first unchanged ({'it reproduced its audited result file exactly' if ok else 'IT DID NOT reproduce its audited file'}), then with newly-liquid stock-days removed from the rows "
         f"AND from their benchmark. R = units of the trade's own risk; \"a day\" = average over evenings. A figure *moves materially* if a lift or rate moves by 10% of its value, "
         f"an R figure by 0.05R, or it changes sign.", "",
         "## What moves materially", ""] + [f"- {x}" for x in doc["summary"]] + ["",
         "## Study 1: asymmetry map", "",
         f"Study 1 uses every qualifying evening, not first entries. Newly-liquid stock-days are {b['newly_liquid_share_pct']}% of the average stock's trades; its result "
         f"barely moves ({f3(b['with']['net_r_per_trade'])} to {f3(b['without']['net_r_per_trade'])}R a trade).", "",
         "Each cell: with→without newly-liquid stocks.", "",
         "| Row | newly liquid | trades | net R a trade | net R a day | excess a day | without top five | tier | moves |", "|---|---|---|---|---|---|---|---|---|"]
    for r in s1["rows"]:
        w, x = r["with"], r["without"]
        L.append(f"| {r['label']} | {r['newly_liquid_share_pct']:.1f}% | {w['trades']:,}→{x['trades']:,} | {f3(w['net_r_per_trade'])}→{f3(x['net_r_per_trade'])} | "
                 f"{f3(w['net_r_per_day']['mean'])}→{f3(x['net_r_per_day']['mean'])} | {f3(w['excess_per_day']['mean'])}→{f3(x['excess_per_day']['mean'])} | "
                 f"{f3(w['without_top5_per_trade'])}→{f3(x['without_top5_per_trade'])} | {w['tier']}→{x['tier']} | {yn(r)} |")
    m = next(r for r in s1["rows"] if r["key"] == "MOTION_20")
    L += ["", f"Ranges for the row that passed: its own net R a day {rng(m['with']['net_r_per_day'])} with, {rng(m['without']['net_r_per_day'])} without; "
          f"excess {rng(m['with']['excess_per_day'])} with, {rng(m['without']['excess_per_day'])} without. Rows passing the pre-set rule: "
          f"{len(s1['edge_rows_with'])} with, {len(s1['edge_rows_without'])} without.", "",
          "**Account simulations** (Rs 1.5 lakh, 1% risk a trade, the ten fixed start dates; with→without):", "",
          "| Lane | trades taken newly liquid | return | net R a trade | ten starts that grew | moves |", "|---|---|---|---|---|---|"]
    for nm, l in pf["lanes"].items():
        w, x = l["with"], l["without"]
        L.append(f"| {nm} | {w['newly_liquid_trades']} of {w['trades']} ({w['newly_liquid_share_pct']:.1f}%) | {w['return_pct']:+.1f}%→{x['return_pct']:+.1f}% | "
                 f"{f3(w['expectancy_r_net'])}→{f3(x['expectancy_r_net'])} | {w['starts_positive']}→{x['starts_positive']} | {yn(l)} |")
    L += ["", "## Study 2: explosion signs", "",
          f"Newly-liquid stock-days are {s2['base']['newly_liquid_share_pct']}% of all stock-days; the base rate of a next-day explosion is {s2['base']['with']['rate_pct']:.3f}% with them, "
          f"{s2['base']['without']['rate_pct']:.3f}% without. Lift = the sign's rate over the base rate, both on the same stock-days.", "",
          "| Sign | newly liquid | lift | moves |", "|---|---|---|---|"]
    for r in s2["signs"]:
        L.append(f"| {r['label']} | {r['newly_liquid_share_pct']:.1f}% | {r['with']['lift']:.2f}x→{r['without']['lift']:.2f}x | {yn(r)} |")
    L += ["", "Lists, last 40% of evenings (hit rate = share of names exploding next day; R pessimistic, HALF3_TRAIL exit):", "",
          "| List | fills newly liquid | hit rate | own R a day | excess a day | label | moves |", "|---|---|---|---|---|---|---|"]
    for r in s2["lists"]:
        w, x = r["with"], r["without"]
        L.append(f"| {r['list']} | {r['newly_liquid_share_of_late_fills_pct']:.1f}% | {w['late_hit_rate_pct']:.2f}%→{x['late_hit_rate_pct']:.2f}% | {f3(w['own_r_per_day']['mean'])}→{f3(x['own_r_per_day']['mean'])} | "
                 f"{f3(w['excess_per_day']['mean'])}→{f3(x['excess_per_day']['mean'])} | {'same' if not r['label_changes'] else w['label'] + '→' + x['label']} | {yn(r)} |")
    L += ["", "Limits: one window (Dec 2024 to Nov 2026) on each study's old price loader, so the with-figures are the audited ones (the corrected loader's own effect: "
          "`design/LOADER_FIX_2026-11-15.md`). Removing stocks also changes each evening's universe, so study 2's learned score is refitted on seasoned stocks."]
    (md or MD).write_text("\n".join(L) + "\n", encoding="utf-8")


def summarise(doc):
    s1, pf, s2 = doc["study1"], doc["portfolios"], doc["study2"]; out = []
    def tier(r):
        if not r["tier_changes"]: return ""
        why = f", because '{'; '.join(r['without']['lacks'])}' no longer holds" if r["without"].get("lacks") else ""
        return f"; its tier falls from {r['with']['tier']} to {r['without']['tier']}{why}"
    mv = [r for r in s1["rows"] if r["material"]]; st = [r for r in s1["rows"] if not r["material"]]
    out.append("Study 1 moves materially on: " + ("; ".join(f"{r['label']} ({', '.join(r['material_on'])}{tier(r)})" for r in mv) if mv else "nothing")
               + ". Within the materiality line: " + (", ".join(r["label"] for r in st) if st else "nothing")
               + f", and the average stock{' (moves)' if s1['benchmark']['material'] else ''}. Rows passing the pre-set rule: {len(s1['edge_rows_with'])} with, {len(s1['edge_rows_without'])} without.")
    mp = [n for n, l in pf["lanes"].items() if l["material"]]
    lane = lambda n: (f"{n} {pf['lanes'][n]['with']['return_pct']:+.1f}% to {pf['lanes'][n]['without']['return_pct']:+.1f}% "
                      f"({', '.join(pf['lanes'][n]['material_on'])})")
    out.append("Account simulations move materially: " + ("; ".join(lane(n) for n in mp) if mp else "none")
               + ("; within the line: " + ", ".join(n for n in pf["lanes"] if n not in mp) if len(mp) < len(pf["lanes"]) else "") + ".")
    sm = [r["label"] for r in s2["signs"] if r["material"]]
    out.append(f"Study 2 signs: {len(sm) or 'none'} of {len(s2['signs'])} move materially" + (f" ({'; '.join(sm)})" if sm else "") + ".")
    lm = [r for r in s2["lists"] if r["material"]]
    out.append(f"Study 2 lists: {len(lm) or 'none'} of {len(s2['lists'])} move materially" + (" (" + "; ".join(f"{r['list']}: {', '.join(r['material_on'])}" for r in lm) + ")" if lm else "")
               + ("; no list's label changes." if not any(r["label_changes"] for r in s2["lists"]) else "; label changes: " + ", ".join(r["list"] for r in s2["lists"] if r["label_changes"]) + "."))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--work", default=os.environ.get("FIRST_ENTRY_WORK", str(Path(tempfile.gettempdir()) / "first_entry_check_s12")))
    ap.add_argument("--md-only", action="store_true")
    ap.add_argument("--data", default=str(DATA), help="folder holding the study results to reproduce (default design/data; run_local_2010 passes its own)")
    ap.add_argument("--out-json", default=str(OUT)); ap.add_argument("--out-md", default=str(MD)); a = ap.parse_args(argv)
    out_json, out_md, data = Path(a.out_json), Path(a.out_md), Path(a.data)
    if a.md_only:
        write_md(json.loads(out_json.read_text(encoding="utf-8")), out_md); return
    if not os.environ.get("BHAV"): raise SystemExit("BHAV (folder of NSE daily files) is required")
    missing = [n for n in ("asym_map.json", "explosion_signs.json", "asym_portfolio.json") if not (data / n).exists()]
    if missing: raise SystemExit(f"first_entry_check_s12: not run; missing in {data}: {missing}")
    aud = {"asym_map": json.loads((data / "asym_map.json").read_text(encoding="utf-8")), "explosion_signs": json.loads((data / "explosion_signs.json").read_text(encoding="utf-8"))}
    runs = {(st, v): SR.run(st, v, a.work)[0] for st in aud for v in SR.VARIANTS}
    rep = {"asym_map": reproduce("asym_map", aud["asym_map"], runs[("asym_map", "orig")], ["robustness_rows", "runtime_seconds", "before_fund_symbol_fix", "before_round3_fund_screen"]),
           "explosion_signs": reproduce("explosion_signs", aud["explosion_signs"], runs[("explosion_signs", "orig")], ["runtime_s", "built_at", "fund_screen/asym_core_mtime_utc"])}
    if not all(r["exact"] for r in rep.values()): raise SystemExit(f"re-run does not reproduce the audited file: {json.dumps(rep)[:2000]}")
    pf = portfolios(a.work, data)
    if not all(all(v.values()) for v in (l["reproduces_audited"] for l in pf["lanes"].values())): raise SystemExit(f"portfolio re-run does not reproduce: {[l['reproduces_audited'] for l in pf['lanes'].values()]}")
    pf.pop("_fingerprint", None)
    doc = {"_meta": {"built_by": "tools/research/first_entry_check_s12.py", "kind": "descriptive check, not a new study; no tier is changed by it",
                     "newly_liquid": f"liquid age under {SR.SEASONED_AT}: fewer than {SR.SEASONED_AT} evenings in the liquid list before the signal evening (web/tools/liquid_age.py)",
                     "loader": "each study's own (stalk_core.load_panel), so the with-figures are the audited ones", "store": aud["explosion_signs"]["_meta"]["store"],
                     "how": "tools/research/study_rerun.py: the study's own code, unchanged except the named substitutions; 'without' removes newly-liquid stock-days from the rows AND the benchmark",
                     "materiality": f"a lift or rate moving by {int(REL_MAT * 100)}%+ of its value, an R figure moving by {R_MAT}R+, or a sign change (a lift crossing 1); tier / label changes listed beside",
                     "units": "R = units of the trade's own risk; per day = mean over signal evenings of that evening's mean; ranges are the studies' own 90% block-bootstrap ranges"},
           "reproduction": rep, "study1": study1(runs[("asym_map", "orig")], runs[("asym_map", "seasoned")]), "portfolios": pf,
           "study2": study2(runs[("explosion_signs", "orig")], runs[("explosion_signs", "seasoned")])}
    doc["summary"] = summarise(doc)
    out_json.write_text(json.dumps(doc, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n", encoding="utf-8")
    write_md(doc, out_md)
    print("\n".join(doc["summary"])); print(f"wrote {out_json} and {out_md}")


if __name__ == "__main__":
    main()
