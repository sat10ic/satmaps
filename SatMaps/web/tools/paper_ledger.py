#!/usr/bin/env python3
"""Forward paper ledger (owner's yes, 12 Nov 2026). Three candidates, rules FROZEN in engine_rules.py, graded every evening on
NSE's daily file. No real orders. Each row: signal at a close -> entry -> initial stop, else the close of the 10th session.
  A_CORE    first push (Quiet / Near high stock, up 5-9% on 2-5x volume, gated) + strong second day: buy that day's close only if
            it is above the signal day's high and its low held the signal day's midpoint; stop = signal day's midpoint
  ENGINE_B  quiet buying near the high; buy next open; stop 1.5 normal days under the signal close
  AVWAP     tight above average cost + range-expansion day; buy next open; stop = the coil's low
Windows: "forward" = signal on or after 12 Nov 2026 (the only rows that count). "gap" = 28 Oct-11 Nov 2026: after every study
table ended but before the rules were frozen; shown, never counted.
Rows that are closed (or never entered) are kept as first written; open rows are re-marked each evening.
R FIELDS (13 Nov 2026): every entered row also carries risk_pct = 100 x (entry - stop) / entry (a percentage), r_now = ret_pct / risk_pct (the move in units
of the initial risk; current for open rows, final for closed ones) and r_net = (ret_pct - 0.40) / risk_pct. A finished row written before
these fields existed gains them once; no existing field of any row is changed. The summary adds avg_r / avg_r_net over closed rows.
READ RULE (set before any forward trade closed): judge a candidate at 30 closed forward trades. Keep it if its average gain over
the average stock, after 0.40% round-trip cost, is above zero with the 90% range clear of zero. Until then it is a list, not a result.
Usage: BHAV=<folder> python web/tools/paper_ledger.py
"""
import json, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
from stalk_core import load_panel, score_day, PUB, DATA
import engine_rules as ER
FREEZE, GAP_FROM = "2026-11-12", "2026-10-28"
OUT, KEEP = PUB / "paper_ledger.json", DATA / "paper_ledger.json"

def add_r(row):
    """add the R fields once to an entered row; never touches an existing field"""
    if "entry" not in row or row.get("ret_pct") is None or "risk_pct" in row: return row
    risk = 100 * (row["entry"] - row["stop"]) / row["entry"]
    row["risk_pct"] = round(risk, 3)
    row["r_now"] = round(row["ret_pct"] / risk, 3) if risk > 0 else None
    row["r_net"] = round((row["ret_pct"] - ER.COST_PCT) / risk, 3) if risk > 0 else None
    return row

def main():
    P = load_panel(); T = P.T; ctx = ER.prep(P); dates = [str(d) for d in P.dates]
    old = {}
    if KEEP.exists(): old = {(r["engine"], r["sym"], r["signal_date"]): r for r in json.loads(KEEP.read_text(encoding="utf-8"))["rows"]}
    t0 = next(i for i, d in enumerate(dates) if d >= GAP_FROM); lock = ER.Lockout(); rows = []; prevS = score_day(P, max(126, t0 - 30) - 1)
    for t in range(max(126, t0 - 30), T):                       # 30 sessions of warm-up so the 10-session re-entry rule is already running
        S = score_day(P, t)
        if S is None or prevS is None: prevS = S; continue
        sg = ER.day_signals(P, t, S, prevS, ctx)
        for eng, spec in ER.FROZEN.items():
            for j, stop, adr in sg[eng]:
                if not lock.take(eng, t, j) or t < t0: continue
                f = float(P.C[t, j] / P.AC[t, j]); key = (eng, P.syms[j], dates[t])
                row = {"engine": eng, "sym": P.syms[j], "signal_date": dates[t], "window": "forward" if dates[t] >= FREEZE else "gap", "market": S["state"], "signal_close": round(float(P.C[t, j]), 2), "signal_high": round(float(P.Hh[t, j]), 2), "stop": round(stop * f, 2), "normal_day_pct": round(adr, 1)}
                if key in old and old[key]["status"] in ("closed", "no entry"): rows.append(add_r(old[key])); continue
                en = ER.entry_for(P, spec["entry"], t, j)
                if en is None: row["status"] = "waiting"
                elif en[0] == "none": row["status"] = "no entry"
                else:
                    e, px, ce = en; r, x, why = ER.stop10(P, j, e, px, stop, ce); b = ER.bench(P, S["liq"], e, x, ce)
                    row.update({"status": "open" if why == "open" else "closed", "entry_date": dates[e], "entry": round(px * f, 2), "last_date": dates[x], "exit": why, "sessions": x - e + 1, "ret_pct": round(100 * r, 2),
                                "net_pct": round(100 * r - ER.COST_PCT, 2), "avg_stock_pct": round(100 * b, 2), "vs_avg_net_pct": round(100 * (r - b) - ER.COST_PCT, 2)})
                rows.append(add_r(row))
        prevS = S
    seen = {(r["engine"], r["sym"], r["signal_date"]) for r in rows}
    rows += [add_r(r) for k, r in old.items() if k not in seen and r["status"] in ("closed", "no entry")]      # never drop a finished row
    rows.sort(key=lambda r: (r["signal_date"], r["engine"], r["sym"]), reverse=True)
    summ = {}
    for eng, spec in ER.FROZEN.items():
        for w in ("forward", "gap"):
            rs = [r for r in rows if r["engine"] == eng and r["window"] == w]; cl = [r for r in rs if r["status"] == "closed"]
            summ[f"{eng}|{w}"] = {"engine": eng, "label": spec["label"], "window": w, "signals": len(rs), "waiting": sum(r["status"] == "waiting" for r in rs), "no_entry": sum(r["status"] == "no entry" for r in rs), "open": sum(r["status"] == "open" for r in rs), "closed": len(cl),
                                  "stopped": sum(r["exit"] != "10 sessions" for r in cl), "avg_net_pct": round(float(np.mean([r["net_pct"] for r in cl])), 2) if cl else None, "avg_vs_avg_net_pct": round(float(np.mean([r["vs_avg_net_pct"] for r in cl])), 2) if cl else None, "read_at": 30,
                                  "avg_r": (lambda v: round(float(np.mean(v)), 3) if v else None)([r["r_now"] for r in cl if r.get("r_now") is not None]),
                                  "avg_r_net": (lambda v: round(float(np.mean(v)), 3) if v else None)([r["r_net"] for r in cl if r.get("r_net") is not None])}
    out = {"_meta": {"built_by": "web/tools/paper_ledger.py", "session": dates[-1], "frozen_on": FREEZE, "gap_from": GAP_FROM, "cost_pct": ER.COST_PCT, "paper_only": True,
                     "read_rule": "Judge at 30 closed forward trades: keep if the average gain over the average stock, after cost, is above zero with the 90% range clear of zero.",
                     "exit_rule": "Initial stop, else the close of the 10th session."}, "summary": list(summ.values()), "rows": rows}
    txt = json.dumps(out, indent=1); OUT.write_text(txt, encoding="utf-8"); KEEP.write_text(txt, encoding="utf-8")
    print(f"paper ledger {dates[-1]}: " + "; ".join(f"{v['engine']} {v['window']} sig {v['signals']} open {v['open']} closed {v['closed']} net {v['avg_net_pct']} vs avg {v['avg_vs_avg_net_pct']}" for v in summ.values()))

if __name__ == "__main__":
    main()
