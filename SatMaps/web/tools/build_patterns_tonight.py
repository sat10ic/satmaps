#!/usr/bin/env python3
"""Tonight's daily patterns (19 Nov 2026): the seven patterns of web/tools/patterns_core.py looked for on the latest evening, each beside its measured grade.
Registration: design/DAILY_PATTERNS_PREREG_2026-11-19.md. Grades and numbers: design/data/daily_patterns.json (tools/research/daily_patterns.py), read, never typed.
A noticing layer: close to close, no cost, no exit price. Not a trade rule, not an order.
Usage, from SatMaps/: BHAV=<nightly store> python3 web/tools/build_patterns_tonight.py [--out FILE]
Output: web/public/data/patterns_tonight.json (the per-evening counts are kept from the last file and only new evenings are computed)."""
import hashlib, json, sys, warnings
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(H)); warnings.simplefilter("ignore")
import patterns_core as PC
import panel_ca, asym_core as A
STUDY = ROOT / "design" / "data" / "daily_patterns.json"; OUT = ROOT / "web" / "public" / "data" / "patterns_tonight.json"
HISTORY = 250                                   # evenings of counts kept: tonight's count is read against their median
LEAN = {"high": "has tended to go on rising more than the average stock", "medium": "a slight lean up against the average stock, small and not in every period", "low": "no reliable lean either way",
        "fades": "has tended to lag the average stock afterwards", "too few": "too few past cases to say"}


def main(argv):
    out_path = Path(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    study = json.loads(STUDY.read_text(encoding="utf-8")); core_md5 = hashlib.md5((H / "patterns_core.py").read_bytes()).hexdigest()
    if study["_meta"]["core_md5"] != core_md5: raise SystemExit("patterns_core.py changed since the study that graded the patterns: re-register and re-run the study first")
    P = panel_ca.load_panel(); fund = A.fund_symbol_mask(P); dates = [str(d) for d in P.dates]; T = P.T; t = T - 1
    old = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {}; counts = {d: v for d, v in (old.get("counts_by_evening") or {}).items() if d in set(dates)}
    first = max(PC.LEAD, T - HISTORY); todo = [s for s in range(first, T) if dates[s] not in counts or s >= T - 1]
    start = max(PC.LEAD, min(todo) - PC.GAP) if todo else t; last = {c: {} for c in PC.PATTERNS}; new_tonight = {c: [] for c in PC.PATTERNS}; showing = {c: 0 for c in PC.PATTERNS}; u_t = None; meas = {}
    for s in range(start, T):
        u = PC.universe(P, s, fund); f = PC.flags(P, s); row = {}
        for c in PC.PATTERNS:
            fl, me = f[c]; n_new = 0
            for j in np.nonzero(fl & u)[0]:
                j = int(j); prev = last[c].get(j, -999); last[c][j] = s
                if s - prev > PC.GAP:
                    n_new += 1
                    if s == t: new_tonight[c].append(j)
            row[c] = n_new
            if s == t: showing[c] = int((fl & u).sum()); meas[c] = me
        if s >= first and (dates[s] not in counts or s == t) and s - start >= PC.GAP: counts[dates[s]] = row
        if s == t: u_t = u
    counts = dict(sorted(counts.items())[-HISTORY:])
    with np.errstate(all="ignore"):
        ch1 = P.AC[t] / P.AC[t - 1] - 1; ch10 = P.AC[t] / P.AC[t - 10] - 1; to_now = float(np.nansum(P.TO[t][u_t])) / 100.0; tos = [float(np.nansum(P.TO[s][PC.universe(P, s, fund)])) / 100.0 for s in range(t - 20, t)]
    pats = []
    for c, name in PC.PATTERNS.items():
        g = study["patterns"][c]["graded"]; js = sorted(new_tonight[c], key=lambda j: -float(meas[c][j])); hist = [v[c] for d, v in counts.items() if d != dates[t] and c in v]
        pats.append({"code": c, "name": name, "plain": PC.PLAIN[c], "measure": PC.MEASURE[c], "grade": g.get("grade", "too few"), "lean": LEAN[g.get("grade", "too few")],
                     "past": {k: g.get(k) for k in ("signals", "mean_r20_pct", "base_r20_pct", "mean_excess_pct", "excess_range90_pct", "up10_per_100", "base_up10_per_100", "dn10_per_100", "base_dn10_per_100", "slices_above_zero", "slices_counted")},
                     "new_tonight": len(js), "showing_tonight": showing[c], "usual_new_per_evening": float(np.median(hist)) if hist else None, "evenings_in_usual": len(hist),
                     "stocks": [{"sym": str(P.syms[j]), "measure_x": round(float(meas[c][j]), 2), "close": round(float(P.C[t, j]), 2), "change_1d_pct": round(100 * float(ch1[j]), 2), "change_10d_pct": round(100 * float(ch10[j]), 2),
                                 "turnover_cr": round(float(P.TO[t, j]) / 100.0, 1)} for j in js]})
    doc = {"_meta": {"built_by": "web/tools/build_patterns_tonight.py", "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "session": dates[t], "registration": "design/DAILY_PATTERNS_PREREG_2026-11-19.md",
                     "study": "design/data/daily_patterns.json", "study_md5": hashlib.md5(STUDY.read_bytes()).hexdigest(), "core_md5": core_md5, "graded_on": study["_meta"]["graded_on"],
                     "note": "A noticing layer. Grades come from what prices did after each pattern on 2011-2026 prices, close to close, with no cost and no exit price: not a trade rule and not an order.",
                     "stocks_looked_at": int(u_t.sum()), "new_signal": f"a stock counts for a pattern only after {PC.GAP} sessions without it"},
           "market": {"session": dates[t], "money_traded_cr": round(to_now), "usual_20_sessions_cr": round(float(np.median(tos))), "against_usual_x": round(to_now / float(np.median(tos)), 2),
                      "note": "money traded today in the stocks looked at, against the median of the 20 sessions before: a description, not graded"},
           "patterns": pats, "counts_by_evening": counts}
    out_path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"patterns tonight {dates[t]}: " + "; ".join(f"{p['code']} {p['new_tonight']} new (usual {p['usual_new_per_evening']}), {p['grade']}" for p in pats) + f"; money traded {doc['market']['against_usual_x']}x usual; {len(todo)} evenings computed")
    return doc


if __name__ == "__main__":
    main(sys.argv[1:])
