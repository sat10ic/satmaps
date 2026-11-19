#!/usr/bin/env python3
"""Tests for patterns_core.py, the daily-patterns study file and tonight's list (19 Nov 2026). Run: python3 web/tools/test_patterns_core.py
1. each of the seven patterns fires on a hand-made stock built to show it, and on no other; a plain stock shows none;
2. the universe keeps a liquid, long-listed stock and drops a thin one, a cheap one and a newly listed one; forward() by hand;
3. design/data/daily_patterns.json: made from today's patterns_core.py (md5), every stored grade = the grade rule applied to its own stored numbers;
4. web/public/data/patterns_tonight.json: each pattern's past numbers and grade = the study file; counts = the stocks listed; tonight's count is the last evening's row."""
import hashlib, json, sys, types
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "tools" / "research"))
import patterns_core as PC
n_ok = 0
def check(c, what):
    global n_ok
    assert c, what
    n_ok += 1

T, N = 320, 12; t = T - 22
base = 100.0 * np.cumprod(np.where(np.arange(T) % 2 == 0, 1.003, 0.998))                    # a gentle rise: up one day, down a little the next (as many up days as down days)
AC = np.tile(base[:, None], (1, N)); V = np.full((T, N), 1e5); TO = np.full((T, N), 1000.0); NT = np.full((T, N), 1000.0); DQ = np.full((T, N), 4e4)
A1, A2, A3, L1, T1, T2, S1, PLAIN, THIN, CHEAP, NEW = range(11)
DQ[t - 9:t + 1, A1] = 8e4                                                                    # twice the usual delivery for 10 sessions, price as before
ret = np.diff(AC[:, A2], prepend=AC[0, A2]); V[t - 19:t + 1, A2] = np.where(ret[t - 19:t + 1] > 0, 3e5, 1e5)   # heavy volume on up days only
NT[t - 9:t + 1, A3] = 500.0                                                                  # the same money in half the trades
TO[t - 19:t + 1, L1] = 3000.0; NT[t - 19:t + 1, L1] = 3000.0                                 # three times the money for 20 sessions, in trades of the same size
AC[t - 60:t, T1] = AC[t - 61, T1] * 0.90 * (0.9999 ** np.arange(60)); AC[t:, T1] = AC[t - 1, T1] * 1.04; V[t, T1] = 2.2e5   # 60 sessions 10% lower and slipping (under its average), then a jump on volume
AC[t, T2] = AC[t - 1, T2] * 1.01; DQ[t, T2] = 1.3e5                                           # a new closing high (the series rises anyway) on three times the delivery
V[t - 10:t, S1] = 0.5e5; V[t, S1] = 3e5; AC[t:, S1] = AC[t - 1, S1] * 1.04                    # 10 dry sessions, then a surge closing at the high
TO[:, THIN] = 100.0; AC[:, CHEAP] = AC[:, CHEAP] / 10.0; AC[:t - 100, NEW] = np.nan
AH = AC * 1.002; AL = AC * 0.998; AL[t, S1] = AC[t - 1, S1]; AH[t, S1] = AC[t, S1]; AO = AC.copy()
P = types.SimpleNamespace(AC=AC, AO=AO, AH=AH, AL=AL, C=AC.copy(), V=V, TO=TO, NT=NT, DQ=DQ, rng=(AH / AL - 1) * 100, T=T, N=N)
P.rng[:, :] = 1.0                                                                             # a normal daily range (the hand-made highs and lows above are tight)
f = PC.flags(P, t); want = {"A1": A1, "A2": A2, "A3": A3, "L1": L1, "T1": T1, "T2": T2, "S1": S1}
for c, j in want.items():
    check(bool(f[c][0][j]), f"{c} fires on the stock built to show it (measure {f[c][1][j]})")
    check(not f[c][0][PLAIN], f"{c} does not fire on a plain stock")
others = {c: [k for k in range(8) if f[c][0][k] and k != want[c]] for c in want}
check(others["A1"] == [] and others["A3"] == [] and others["L1"] == [] and others["S1"] == [] and others["T1"] == [], f"no pattern fires on another pattern's stock {others}")
check(set(others["T2"]) <= {S1} and set(others["A2"]) <= {S1, T1}, f"only the overlaps that are true by construction {others}")
check(abs(f["A1"][1][A1] - 2.0) < 1e-9 and abs(f["A3"][1][A3] - 2.0) < 1e-9 and abs(f["L1"][1][L1] - 3.0) < 1e-9, "measures by hand: delivery 2.0x, trade size 2.0x, turnover 3.0x")
check(abs(f["S1"][1][S1] - 3e5 / ((40 * 1e5 + 10 * 0.5e5) / 50)) < 1e-9 and abs(f["T2"][1][T2] - 1.3e5 / 4e4) < 1e-9, "measures by hand: surge volume and delivery ratios")
f2 = PC.flags(P, t - 1); check(not f2["T1"][0][T1] and not f2["S1"][0][S1] and not f2["T2"][0][T2], "the one-day patterns are not there the evening before")
u = PC.universe(P, t, np.zeros(N, bool)); check(bool(u[PLAIN]) and not u[THIN] and not u[CHEAP] and not u[NEW], f"universe: liquid long-listed stock kept; thin, cheap and newly listed dropped {u}")
check(not PC.universe(P, t, np.eye(N, dtype=bool)[PLAIN])[PLAIN], "a fund is dropped")
fw = PC.forward(P, t); e = t + 1; check(abs(fw["r20"][PLAIN] - (AC[e + 19, PLAIN] / AO[e, PLAIN] - 1)) < 1e-12 and abs(fw["r5"][PLAIN] - (AC[e + 4, PLAIN] / AO[e, PLAIN] - 1)) < 1e-12 and not fw["up10"][PLAIN] and not fw["dn10"][PLAIN], "forward(): 5 and 20-session returns by hand")
check(PC.forward(P, T - 5) is None, "forward(): nothing when the store ends first")
# 3. the study file
SP = ROOT / "design" / "data" / "daily_patterns.json"; S = json.loads(SP.read_text(encoding="utf-8")); core_md5 = hashlib.md5((HERE / "patterns_core.py").read_bytes()).hexdigest()
check(S["_meta"]["core_md5"] == core_md5, "the study was made from today's patterns_core.py")
import daily_patterns as DP
check(hashlib.md5(DP.REG.read_bytes()).hexdigest() == DP.REG_MD5 == S["_meta"]["registration_md5"], "registration md5")
for c in PC.PATTERNS:
    g = S["patterns"][c]["graded"]; check(g["grade"] == DP.grade(g), f"{c}: stored grade = the rule on its own numbers ({g['grade']})")
    check(g["signals"] == 0 or (g["excess_range90_pct"][0] <= g["mean_excess_pct"] <= g["excess_range90_pct"][1] and g["slices_above_zero"] <= g["slices_counted"] and abs(g["mean_excess_pct"] - (g["mean_r20_pct"] - g["base_r20_pct"])) < 0.02), f"{c}: mean inside its range, excess = return minus base")
g = dict(signals=400, excess_range90_pct=[0.1, 0.9], mean_excess_pct=0.5, slices_counted=8, slices_above_zero=6, up10_per_100=31.0, base_up10_per_100=28.0)
check(DP.grade(g) == "high" and DP.grade(dict(g, slices_above_zero=5)) == "medium" and DP.grade(dict(g, signals=299)) == "medium" and DP.grade(dict(g, excess_range90_pct=[-0.1, 0.9], slices_above_zero=4)) == "low"
      and DP.grade(dict(g, excess_range90_pct=[-0.9, -0.1], mean_excess_pct=-0.5)) == "fades" and DP.grade(dict(g, signals=149)) == "too few" and DP.grade(dict(g, up10_per_100=27.0)) == "medium", "the grade rule on hand-made numbers")
# 4. tonight's list
TP = ROOT / "web" / "public" / "data" / "patterns_tonight.json"
if TP.exists():
    Dn = json.loads(TP.read_text(encoding="utf-8")); check(Dn["_meta"]["core_md5"] == core_md5 and Dn["_meta"]["study_md5"] == hashlib.md5(SP.read_bytes()).hexdigest(), "tonight's list names today's definitions and study file")
    check([p["code"] for p in Dn["patterns"]] == list(PC.PATTERNS), "seven patterns, in order")
    for p in Dn["patterns"]:
        g = S["patterns"][p["code"]]["graded"]; check(p["grade"] == g["grade"] and all(p["past"][k] == g.get(k) for k in p["past"]), f"{p['code']}: grade and past numbers = the study file")
        check(p["new_tonight"] == len(p["stocks"]) == Dn["counts_by_evening"][Dn["_meta"]["session"]][p["code"]] and p["showing_tonight"] >= p["new_tonight"] and all(s["measure_x"] > 0 for s in p["stocks"]), f"{p['code']}: count = stocks listed = tonight's row")
    check(max(Dn["counts_by_evening"]) == Dn["_meta"]["session"] and len(Dn["counts_by_evening"]) <= 250, "the counts end at tonight")
print(f"{n_ok} checks pass")
