#!/usr/bin/env python3
"""Edge hunt M (21 Nov 2026): exit rules on daily bars, each tested as the plain exit plus one more reason to leave, on the same leader-signal trades.
Registration: design/EDGE_HUNT_M_PREREG_2026-11-21.md (md5 checked before anything runs). patterns_core.py is used as frozen.
Usage, from SatMaps/: BHAV=<joined 2010-2026 store> EDGE_LONG_CACHE=<cache> python3 tools/research/edge_hunt_m.py
Output: design/data/edge_hunt_m.json"""
import hashlib, json, os, sys, warnings
from collections import defaultdict
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "web" / "tools")); warnings.simplefilter("ignore")
import edge_hunt_j as J
REG = ROOT / "design" / "EDGE_HUNT_M_PREREG_2026-11-21.md"; REG_MD5 = "a42e8e0b2ebcba280533242df85e2955"; OUT = ROOT / "design" / "data" / "edge_hunt_m.json"
GAP = 20; COST = 0.004; STOP_MOVES = 2.0; LONG = 60; TRIM = 0.2; PLAIN_H = (3, 5, 8, 10, 15, 20, 30, 40, 60)


def sim(tr, horizon, fail_n=None, lows_k=None, time_day=None, climax=False, ma_n=None, trim_r=None):
    """one trade under one rule -> (net R, sessions held, left at the exit price?)"""
    o, h, l, c, v, ma = tr["o"], tr["h"], tr["l"], tr["c"], tr["v"], tr["ma"]; entry, stop, R = tr["entry"], tr["stop"], tr["R"]
    left = 1.0; got = 0.0; cur = stop; lows = 0; under = 0; prev = None; worst = 0.0; vmax = -1.0; hit = False; held = horizon
    for i in range(horizon):
        if not (np.isfinite(o[i]) and np.isfinite(h[i]) and np.isfinite(l[i]) and np.isfinite(c[i])): continue
        if i > 0 and o[i] <= cur: got += left * (o[i] - entry); left = 0.0; hit = True; held = i + 1; break
        if l[i] <= cur: got += left * (cur - entry); left = 0.0; hit = True; held = i + 1; break
        if trim_r is not None and left == 1.0 and h[i] >= entry + trim_r * R: got += TRIM * (trim_r * R); left -= TRIM; cur = entry      # the new exit price applies from the next day
        go = False
        if prev is not None:
            lows = lows + 1 if l[i] < l[prev] else 0
            drop = c[i] / c[prev] - 1
        else: drop = c[i] / o[i] - 1
        under = under + 1 if (np.isfinite(ma[i]) and c[i] < ma[i]) else 0
        if fail_n is not None and 1 <= i <= fail_n and c[i] < l[0]: go = True
        if lows_k is not None and lows >= lows_k and c[i] < entry and np.isfinite(ma[i]) and c[i] < ma[i]: go = True
        if time_day is not None and i == time_day - 1 and c[i] < entry and np.isfinite(ma[i]) and c[i] < ma[i]: go = True
        vv = v[i] if np.isfinite(v[i]) else 0.0
        if climax and i >= 2 and drop < 0 and drop <= worst and vv >= vmax: go = True
        worst = min(worst, drop); vmax = max(vmax, vv)
        if ma_n is not None and under >= ma_n: go = True
        prev = i
        if go:
            nx = next((k for k in range(i + 1, len(o)) if np.isfinite(o[k])), None); px = o[nx] if nx is not None else c[i]
            got += left * (px - entry); left = 0.0; held = i + 1; break
    if left > 0:
        k = max((k for k in range(horizon) if np.isfinite(c[k])), default=None); px = c[k] if k is not None else entry; got += left * (px - entry)
    return got / R - COST * entry / R, held, hit


RULES = {"P20": dict(horizon=20), "P60": dict(horizon=LONG), "M1": dict(horizon=20, fail_n=4), "M2": dict(horizon=20, lows_k=3), "M3": dict(horizon=20, time_day=8), "M4": dict(horizon=20, climax=True),
         "M5": dict(horizon=LONG, ma_n=2), "M6": dict(horizon=LONG, ma_n=2, trim_r=3.0)}
CONTROL = {"M1": "P20", "M2": "P20", "M3": "P20", "M4": "P20", "M5": "P60", "M6": "M5"}
NEIGH = {"M1": [dict(horizon=20, fail_n=3), dict(horizon=20, fail_n=5)], "M2": [dict(horizon=20, lows_k=2), dict(horizon=20, lows_k=4)], "M3": [dict(horizon=20, time_day=6), dict(horizon=20, time_day=10)], "M4": [],
         "M5": [dict(horizon=LONG, ma_n=1), dict(horizon=LONG, ma_n=3)], "M6": [dict(horizon=LONG, ma_n=2, trim_r=2.5), dict(horizon=LONG, ma_n=2, trim_r=3.5)]}


def main():
    if hashlib.md5(REG.read_bytes()).hexdigest() != REG_MD5: raise SystemExit("the registration file changed: nothing is run")
    os.environ["STALK_SINCE"] = "2020-04-01"; os.environ["STALK_UNTIL"] = "2026-11-20"
    import panel_ca, patterns_core as PC, asym_core as A
    P = panel_ca.load_panel(); dates = [str(d) for d in P.dates]; T = P.T; AC, AO, AH, AL, V, RG = P.AC, P.AO, P.AH, P.AL, P.V, P.rng
    try: fund = A.fund_symbol_mask(P); fund_from = "asym_core.fund_symbol_mask on this panel"
    except Exception:
        import edge_hunt_f as F; fs = set()
        for f in sorted(F.CACHE.glob("b*.npz")):
            b = np.load(f, allow_pickle=False); fs |= {s for s, m in zip(b["syms"].tolist(), b["fund"].tolist()) if m}
        fund = np.array([str(s) in fs for s in P.syms]); fund_from = "edge hunt F's fund list (the frozen screen failed on this long panel)"
    last = np.full(AC.shape[1], -10 ** 9); trades = []; lo = PC.LEAD + 5; skipped = defaultdict(int)
    for t in range(lo, T - 1):
        u = PC.universe(P, t, fund)
        with np.errstate(all="ignore"):
            st = AC[t] / AC[t - 63] - 1; ok = u & np.isfinite(st)
            if ok.sum() < 100: continue
            cut = np.nanpercentile(st[ok], 95); lead = ok & (st >= cut); new = lead & (t - last > GAP); last[lead] = t
            usual = np.nanmean(RG[t - 19:t + 1], axis=0)
        e = t + 1
        for j in np.nonzero(new)[0]:
            if e + LONG >= T: skipped["fewer than 60 sessions of prices after it"] += 1; continue
            if not (np.isfinite(AO[e, j]) and np.isfinite(AH[e, j]) and np.isfinite(AL[e, j])) or AH[e, j] == AL[e, j]: skipped["no usable entry bar"] += 1; continue
            if not np.isfinite(usual[j]) or usual[j] <= 0 or STOP_MOVES * usual[j] >= 60: skipped["no usable exit distance"] += 1; continue
            entry = float(AO[e, j]); R = entry * STOP_MOVES * usual[j] / 100; sl = slice(e, e + LONG + 1)
            ma = np.array([np.nanmean(AC[d - 19:d + 1, j]) for d in range(e, e + LONG + 1)])
            trades.append({"t": t, "entry_day": dates[e], "entry": entry, "stop": entry - R, "R": R, "usual": float(usual[j]), "o": AO[sl, j].astype(float), "h": AH[sl, j].astype(float), "l": AL[sl, j].astype(float), "c": AC[sl, j].astype(float), "v": V[sl, j].astype(float), "ma": ma})
    rng = np.random.default_rng(20261121); per = {"design": [x for x in trades if x["entry_day"] <= "2024-12-31"], "holdout": [x for x in trades if x["entry_day"] >= "2025-01-01"]}
    def run(rows, **kw): return [sim(x, **kw) for x in rows]
    def stats(rows, res):
        r = np.array([a for a, _, _ in res]); tot = r.sum(); k = max(1, int(round(0.05 * len(r)))); g = defaultdict(list)
        for x, (a, _, _) in zip(rows, res): g[x["t"]].append(a)
        b = J.boot_mean(g, rng)
        return {"trades": len(r), "mean_R": round(float(r.mean()), 3), "range90_R": b[1:], "middle_R": round(float(np.median(r)), 3), "left_at_the_exit_price_per_100": round(100 * float(np.mean([s for _, _, s in res])), 1),
                "sessions_held": round(float(np.mean([hh for _, hh, _ in res])), 1), "share_of_total_R_from_best_5_in_100_pct": round(100 * float(np.sort(r)[-k:].sum() / tot), 1) if tot > 0 else None}
    def paired(rows, a, b):
        g = defaultdict(list)
        for x, (ra, _, _), (rb, _, _) in zip(rows, a, b): g[x["t"]].append(ra - rb)
        d = J.boot_mean(g, rng); return {"difference_R": d[0], "range90_R": d[1:]}
    out = {"_meta": {"built_by": "tools/research/edge_hunt_m.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "store": f"{dates[0]} .. {dates[-1]} ({T} sessions)", "fund_list": fund_from, "trades": len(trades), "skipped": dict(skipped),
                     "exit_distance_usual_moves": STOP_MOVES, "cost_pct_of_entry": 100 * COST,
                     "usual_daily_move_pct": {"mean": round(float(np.mean([x["usual"] for x in trades])), 2), "middle": round(float(np.median([x["usual"] for x in trades])), 2)}}, "rules": {}, "plain_by_holding_time": {}}
    res = {p: {k: run(rows, **kw) for k, kw in RULES.items()} for p, rows in per.items()}
    plain = {p: {hh: run(rows, horizon=hh) for hh in PLAIN_H} for p, rows in per.items()}
    for p, rows in per.items(): out["plain_by_holding_time"][p] = {str(hh): stats(rows, plain[p][hh]) for hh in PLAIN_H}
    for k in RULES:
        block = {p: stats(rows, res[p][k]) for p, rows in per.items()}
        if k in CONTROL:
            c = CONTROL[k]; block["against"] = c; block["paired"] = {p: paired(rows, res[p][k], res[p][c]) for p, rows in per.items()}
            block["neighbours"] = [{"setting": {a: b for a, b in kw.items() if a != "horizon"}, **{p: paired(rows, run(rows, **kw), res[p][c]) for p, rows in per.items()}} for kw in NEIGH[k]]
            match = {}
            for p, rows in per.items():
                hh = min(PLAIN_H, key=lambda q: abs(float(np.mean([x[1] for x in plain[p][q]])) - block[p]["sessions_held"])); match[p] = {"plain_held_to_session": hh, "plain_mean_R": out["plain_by_holding_time"][p][str(hh)]["mean_R"], "plain_sessions_held": out["plain_by_holding_time"][p][str(hh)]["sessions_held"]}
            block["plain_of_matching_holding_time"] = match
            los = [block["paired"][p]["range90_R"][0] for p in per]; his = [block["paired"][p]["range90_R"][1] for p in per]
            nb_ok = all(all(nb[p]["difference_R"] > 0 for p in per) for nb in block["neighbours"]); nb_neg = all(all(nb[p]["difference_R"] < 0 for p in per) for nb in block["neighbours"])
            beats_time = all(block[p]["mean_R"] > match[p]["plain_mean_R"] for p in per)
            if any(block[p]["trades"] < 300 for p in per): rd = "too few to read"
            elif all(x > 0 for x in los) and nb_ok and beats_time: rd = "shown on history"
            elif all(x < 0 for x in his) and nb_neg: rd = "the opposite is shown on history"
            else: rd = "not shown here"
            block["reading"] = rd; block["checks"] = {"range_clear_above_zero_both_periods": all(x > 0 for x in los), "neighbours_same_sign": nb_ok, "beats_plain_of_matching_holding_time": beats_time, "narrow": bool(all(x > 0 for x in los) and min(los) < 0.02)}
        out["rules"][k] = block
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out["_meta"], indent=1))
    for k, b in out["rules"].items(): print(k, {p: (b[p]["mean_R"], b[p]["sessions_held"], b[p]["left_at_the_exit_price_per_100"]) for p in per}, b.get("paired"), b.get("reading"), b.get("checks"))


if __name__ == "__main__":
    main()
