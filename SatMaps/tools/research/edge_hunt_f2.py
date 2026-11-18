#!/usr/bin/env python3
"""Edge hunt F2 (18 Nov 2026): is the momentum result one lucky setting? A robustness sweep, not a search.
Registration: design/EDGE_HUNT_F2_PREREG_2026-11-18.md (md5-guarded). Engine and inputs are edge_hunt_f's, imported; lock rule on.
Usage, from SatMaps/: BHAV=<joined store> python3 tools/research/edge_hunt_f2.py"""
import hashlib, json, sys, warnings
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE)); warnings.simplefilter("ignore")
import edge_hunt_f as F
REG = ROOT / "design" / "EDGE_HUNT_F2_PREREG_2026-11-18.md"; REG_MD5 = "058108ee4fabbfedf49c99fc58e9507a"
OUT = ROOT / "design" / "data" / "edge_hunt_f2.json"; MD = ROOT / "design" / "EDGE_HUNT_F2_2026-11-18.md"
BASE = dict(look=252, k=15, buf=30, trend=False)


def row(D, spec, dates, all_by_year, all_yr):
    r = F.run_portfolio(D, spec, lock=True); start = D["reb"][0] + 1; s = F.summary(r["curve"], dates, start); full = [y for y in s["by_year_pct"] if "2011" <= y <= "2025" and y in all_by_year]
    return {"yearly_return_pct": s["yearly_return_pct"], "end_value_rs": s["end_value_rs"], "worst_drawdown_pct": s["worst_drawdown_pct"], "worst_year_pct": s["worst_year_pct"],
            "years_ahead": sum(s["by_year_pct"][y] > all_by_year[y] for y in full), "full_years": len(full), "trades_a_year": round(r["book"].trades / s["years"], 1), "ahead_by_points": round(s["yearly_return_pct"] - all_yr, 1)}


def main():
    h = hashlib.md5(REG.read_bytes()).hexdigest()
    if h != REG_MD5: raise SystemExit("registration changed; refusing to run")
    dates, syms, AC, AO, C, TO, RG, fund = F.stitch(); T = len(dates); a = (dates, AC, AO, C, TO, RG, fund)
    D0 = F.build_inputs(*a); start = D0["reb"][0] + 1; allc = F.summary(F.run_all_liquid(D0), dates, start); aby, ayr = allc["by_year_pct"], allc["yearly_return_pct"]
    rows = {"primary (top 15, 12-month, month-end, Rs 5 crore)": row(D0, BASE, dates, aby, ayr)}
    for k in (10, 20, 30): rows[f"{k} holdings"] = row(D0, dict(BASE, k=k, buf=2 * k), dates, aby, ayr)
    DL = F.build_inputs(*a, looks=((126, 21), (189, 21), (252, 0)))
    rows["6-month ranking"] = row(DL, dict(BASE, look=126), dates, aby, ayr); rows["9-month ranking"] = row(DL, dict(BASE, look=189), dates, aby, ayr); rows["12-month ranking, latest month not skipped"] = row(DL, dict(BASE, look="252_0"), dates, aby, ayr)
    months = [d[:7] for d in dates]; tenth = []
    for m in sorted(set(months)):
        idx = [t for t in range(T) if months[t] == m]
        if len(idx) >= 10 and idx[9] >= 253 and idx[9] < T - 1: tenth.append(idx[9])
    rows["rebalance on the 10th session of the month"] = row(F.build_inputs(*a, reb=tenth), BASE, dates, aby, ayr)
    for fl, nm in ((2000.0, "only stocks trading Rs 20 crore+ a day"), (5000.0, "only stocks trading Rs 50 crore+ a day")):
        Dx = F.build_inputs(*a, liq_floor=fl); ax = F.summary(F.run_all_liquid(Dx), dates, start); rows[nm] = dict(row(Dx, BASE, dates, aby, ayr), same_pool_all_stocks_yearly_pct=ax["yearly_return_pct"], liquid_stocks_now=int(Dx["liq"][Dx["reb"][-1]].sum()))
    rows["only stocks priced Rs 100+"] = row(F.build_inputs(*a, price_floor=100.0), BASE, dates, aby, ayr)
    rows["no buffer (sold on leaving the top 15)"] = row(D0, dict(BASE, buf=15), dates, aby, ayr)
    for step, nm in ((2, "rebalance every second month"), (3, "rebalance every third month")): rows[nm] = row(F.build_inputs(*a, reb=D0["reb"][::step]), BASE, dates, aby, ayr)
    # split history
    halves = {}
    cut = max(t for t in range(T) if dates[t] <= "2018-12-31")
    for nm, lo, hi in (("2011 to 2018", 0, cut + 1), ("2019 to 2026", cut - 300, T)):
        sl = slice(lo, hi); d2 = dates[sl]; reb = [r for r in F.month_ends(d2) if (nm == "2011 to 2018" or d2[r] >= "2018-12-31")]
        Dh = F.build_inputs(d2, AC[sl], AO[sl], C[sl], TO[sl], RG[sl], fund, reb=reb); st = Dh["reb"][0] + 1
        p = F.summary(F.run_portfolio(Dh, BASE, lock=True)["curve"], d2, st); al = F.summary(F.run_all_liquid(Dh), d2, st)
        halves[nm] = {"from": d2[st], "to": d2[-1], "primary_yearly_pct": p["yearly_return_pct"], "primary_end_value_rs": p["end_value_rs"], "primary_worst_drawdown_pct": p["worst_drawdown_pct"], "every_liquid_stock_yearly_pct": al["yearly_return_pct"],
                      "ahead_by_points": round(p["yearly_return_pct"] - al["yearly_return_pct"], 1)}
    one = {k: v for k, v in rows.items() if not k.startswith("primary")}; ok = sum(v["ahead_by_points"] >= 5 for v in one.values()); both = all(v["ahead_by_points"] >= 5 for v in halves.values())
    doc = {"_meta": {"built_by": "tools/research/edge_hunt_f2.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "lock_rule": True, "every_liquid_stock_yearly_pct": ayr, "every_liquid_stock_worst_drawdown_pct": allc["worst_drawdown_pct"]},
           "rows": rows, "halves": halves, "one_change_rows": len(one), "rows_5_points_ahead": ok, "both_halves_5_points_ahead": both, "verdict": "not one lucky setting" if (ok >= 10 and both) else "fragile",
           "failed_rows": [k for k, v in one.items() if v["ahead_by_points"] < 5]}
    OUT.write_text(json.dumps(doc, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n", encoding="utf-8"); doc = json.loads(OUT.read_text())
    p_ = lambda x: f"{x:+.1f}%"; L = ["# Edge hunt F2: is the momentum result one lucky setting? (18 Nov 2026)", "", "Attribution-ID: attr-satmaps-cloud-edge-hunt-f2-20261118-130", "",
         f"A robustness sweep, not a search: the primary rule stays as registered in edge hunt F. Rules committed first (`design/EDGE_HUNT_F2_PREREG_2026-11-18.md`). 2011 to 2026, Rs 1,50,000, 0.20% a side, no trading on locked days. "
         f"Every liquid stock, equal weight: {p_(ayr)} a year, worst fall {p_(allc['worst_drawdown_pct'])}. Generated from `design/data/edge_hunt_f2.json`.", "",
         f"## Verdict: **{doc['verdict']}**", "", f"{doc['rows_5_points_ahead']} of {doc['one_change_rows']} one-change versions are 5 points a year or more ahead of every liquid stock (needed 10); "
         f"both halves of the history are{'' if doc['both_halves_5_points_ahead'] else ' NOT'} 5 points or more ahead." + (f" Failed: {'; '.join(doc['failed_rows'])}." if doc["failed_rows"] else ""), "",
         "| Version | A year | Ahead of every liquid stock by | Rs 1,50,000 became | Worst fall | Worst year | Years ahead | Trades a year |", "|---|---|---|---|---|---|---|---|"]
    for k, v in doc["rows"].items(): L.append(f"| {k} | {p_(v['yearly_return_pct'])} | {v['ahead_by_points']:+.1f} pts | Rs {v['end_value_rs']:,} | {p_(v['worst_drawdown_pct'])} | {p_(v['worst_year_pct'])} | {v['years_ahead']} of {v['full_years']} | {v['trades_a_year']:.0f} |")
    L += ["", "## Two halves of the history (primary rule, each from Rs 1,50,000)", "", "| Period | Strongest 15 | Every liquid stock | Ahead by | Worst fall | Rs 1,50,000 became |", "|---|---|---|---|---|---|"]
    for k, v in doc["halves"].items(): L.append(f"| {v['from']} to {v['to']} | {p_(v['primary_yearly_pct'])} a year | {p_(v['every_liquid_stock_yearly_pct'])} a year | {v['ahead_by_points']:+.1f} pts | {p_(v['primary_worst_drawdown_pct'])} | Rs {v['primary_end_value_rs']:,} |")
    L += ["", "Bigger-stock rows, against every stock of their own pool: " + "; ".join(f"{k}: {p_(v['yearly_return_pct'])} against {p_(v['same_pool_all_stocks_yearly_pct'])} ({v['liquid_stocks_now']} stocks now)" for k, v in doc["rows"].items() if "same_pool_all_stocks_yearly_pct" in v) + ".", ""]
    MD.write_text("\n".join(L), encoding="utf-8"); print(doc["verdict"], doc["rows_5_points_ahead"], "of", doc["one_change_rows"], doc["halves"])


if __name__ == "__main__":
    main()
