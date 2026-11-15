#!/usr/bin/env python3
"""Checks for build_stock_axes.py (15 Nov 2026). Script-style. Run: BHAV=<folder> python3 web/tools/test_build_stock_axes.py [--quick]
  1. hand cases: transitions / run lengths / sizing arithmetic / words at the cuts
  2. GARCH(1,1) fit on a simulated series with known parameters
  3. cut store: the rows and market block for 3 past sessions built from a store CUT at that session equal the full-store build at it
  4. 10 random stocks recomputed with independent plain loops (RS change, stop-trust rate, DVWAP120, group move, GARCH recursion)
  5. DVWAP120 of 5 liquid names recomputed by hand from the raw CSV rows (csv module, no loader)
  6. the published file: under 2 MB, no tier anywhere, sizing agrees with the engine's own plan shares
  7. rebuild byte-stable apart from built_at (two subprocess runs; skipped with --quick)
"""
import csv, json, math, os, random, re, subprocess, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; SAT = H.parent.parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(SAT / "tools" / "research"))
import warnings; warnings.simplefilter("ignore", RuntimeWarning)
import build_stock_axes as B
import bhav_store
import special_sessions as SS

QUICK = "--quick" in sys.argv
n_ok = 0
def check(cond, what):
    global n_ok
    if not cond: raise AssertionError(what)
    n_ok += 1
def close(a, b, rel=1e-6, ab=1e-6):
    return a is not None and b is not None and abs(a - b) <= max(ab, rel * max(abs(a), abs(b)))

# ---------------------------------------------------------------- 1. hand cases
seq = ["rising"] * 3 + ["choppy"] * 2 + ["rising"] + ["falling"] * 4 + ["choppy"]
tr = B.transitions(seq, 1)
# pairs: r-r, r-r, r-c, c-c, c-r, r-f, f-f, f-f, f-f, f-c  -> rising from 4 (2 r, 1 c, 1 f); choppy from 2 (1 c, 1 r); falling from 4 (3 f, 1 c)
check(tr["rising"]["from_count"] == 4 and tr["rising"]["to"]["rising"]["count"] == 2 and tr["rising"]["to"]["falling"]["count"] == 1, "next-session counts, rising row")
check(tr["falling"]["to"]["falling"]["p"] == 0.75 and tr["falling"]["to"]["falling"]["thin"], "p and the thin mark (3 < 20)")
tr5 = B.transitions(seq, 5)   # pairs (0,5) r-r, (1,6) r-f, (2,7) r-f, (3,8) c-f, (4,9) c-f, (5,10) r-c
check(tr5["rising"]["from_count"] == 4 and tr5["rising"]["to"]["falling"]["count"] == 2 and tr5["choppy"]["to"]["falling"]["count"] == 2, "5-ahead counts")
runs, rl = B.run_lengths(seq)   # runs r3 c2 r1 f4 c1: first (r3) and last (c1) dropped -> c2, r1, f4
check(runs == [["rising", 3], ["choppy", 2], ["rising", 1], ["falling", 4], ["choppy", 1]], "runs")
check(rl["choppy"]["lengths"] == [2] and rl["rising"]["lengths"] == [1] and rl["falling"]["median"] == 4.0, "completed runs only")
# sizing: entry 100, stop 95 (r 5), adv 10,000 shares. 2% of 150000 = 3000 / 5 = 600; 25% = 37500 / 100 = 375; 5% of adv = 500 -> 375 notional
check(B.size_one(100.0, 95.0, 10000.0, 2.0) == [375, 37500, 1875, "notional_25pct"], "ULTRA_HIGH capped by 25%")
check(B.size_one(100.0, 95.0, 10000.0, 0.5) == [150, 15000, 750, "risk"], "0.5% risk binds (750 / 5 = 150)")
check(B.size_one(100.0, 95.0, 2000.0, 1.0) == [100, 10000, 500, "volume_5pct"], "5% of 2,000 shares = 100 binds")
check(B.size_one(100.0, 100.0, 2000.0, 1.0) is None, "no risk -> no size")
check(B.size_one(100.0, 95.0, float("nan"), 1.0) == [300, 30000, 1500, "risk"], "unknown volume -> the two other caps")

# ---------------------------------------------------------------- 2. GARCH on a simulated series
rng = np.random.default_rng(20261115)
om, al, be, mu, n = 0.05, 0.08, 0.90, 0.05, 6000
r = np.empty(n); h = om / (1 - al - be); e_prev = 0.0
for i in range(n):
    h = om + al * e_prev ** 2 + be * h if i else h
    e = math.sqrt(h) * rng.standard_normal(); r[i] = mu + e; e_prev = e
g = B.garch_fit(r)
check(g["converged"], "simulated fit converges")
check(abs(g["alpha"] - al) < 0.025 and abs(g["beta"] - be) < 0.03 and abs(g["omega"] - om) < 0.03 and abs(g["mu"] - mu) < 0.05,
      f"recovers alpha {g['alpha']:.3f} beta {g['beta']:.3f} omega {g['omega']:.3f} mu {g['mu']:.3f}")
# forecast = omega + alpha (r_T - mu)^2 + beta sigma_T^2 (plain recursion on the fitted parameters)
f = g["omega"] + g["alpha"] * (r[-1] - g["mu"]) ** 2 + g["beta"] * g["cond"][-1] ** 2
check(close(math.sqrt(f), g["sigma"], rel=1e-6), "one-step forecast = the GARCH recursion")
print(f"GARCH sanity: true (omega, alpha, beta) = ({om}, {al}, {be}); fitted ({g['omega']:.4f}, {g['alpha']:.4f}, {g['beta']:.4f})")

# ---------------------------------------------------------------- panel
P = B.load_panel_chainfix(); T = P.T; t = T - 1; I = B.load_inputs()
full = B.build(P, t, I)

# ---------------------------------------------------------------- 3. cut store on 3 sessions
def diff(a, b, path="", out=None, rel=1e-6):
    out = [] if out is None else out
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b): out.append(f"{path}: keys {sorted(set(a) ^ set(b))[:5]}"); return out
        for k in a: diff(a[k], b[k], f"{path}.{k}", out, 1e-3 if k in ("garch",) else rel)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b): out.append(f"{path}: len {len(a)} vs {len(b)}"); return out
        for i, (x, y) in enumerate(zip(a, b)): diff(x, y, f"{path}[{i}]", out, rel)
    elif isinstance(a, float) or isinstance(b, float):
        if not (isinstance(a, (int, float)) and isinstance(b, (int, float)) and close(float(a), float(b), rel=rel, ab=0.011)): out.append(f"{path}: {a} vs {b}")
    elif a != b: out.append(f"{path}: {a!r} vs {b!r}")
    return out

cut_days = [T - 2, T - 6, T - 21]
for k in cut_days:
    d = str(P.dates[k]); os.environ["STALK_UNTIL"] = d
    Pc = B.load_panel_chainfix(); del os.environ["STALK_UNTIL"]
    check(Pc.T == k + 1 and str(Pc.dates[-1]) == d, f"cut store ends {d}")
    a = B.build(Pc, Pc.T - 1, I); b = B.build(P, k, I)
    dd = diff({"market": a["market"], "rows": a["rows"]}, {"market": b["market"], "rows": b["rows"]})
    check(not dd, f"cut store {d}: {len(dd)} differences, first {dd[:3]}")
    print(f"cut store {d}: {len(a['rows'])} rows identical to the full-store build at that session (GARCH within 0.1%)")
    del Pc

# ---------------------------------------------------------------- 4. 10 random stocks, plain loops
rows = full["rows"]; syms = sorted(rows); random.seed(83); pick = random.sample(syms, 10)
idx = {s: j for j, s in enumerate(P.syms)}
def med(xs):
    xs = sorted(xs); m = len(xs)
    return None if not m else (xs[m // 2] if m % 2 else (xs[m // 2 - 1] + xs[m // 2]) / 2)
def fin(x): return x is not None and isinstance(x, float) and math.isfinite(x) or (isinstance(x, (int, np.integer)))
def liquid_plain(u):
    out = set()
    for j in range(P.N):
        to = [float(P.TO[s, j]) for s in range(u - 19, u + 1) if math.isfinite(P.TO[s, j])]
        nc = sum(1 for s in range(u - 19, u + 1) if math.isfinite(P.C[s, j]))
        m = med(to)
        if m is not None and m >= 500 and nc >= 15 and math.isfinite(P.AC[u, j]) and math.isfinite(P.AC[u - 62, j]): out.add(j)
    return out
def rs_plain(u, L):
    vals = {j: P.AC[u, j] / P.AC[u - 62, j] - 1 for j in L}
    vals = {j: v for j, v in vals.items() if math.isfinite(v)}
    order = sorted(vals, key=lambda j: (vals[j], j))
    return {j: 100 * (i + 1) / len(order) for i, j in enumerate(order)}, vals
L_t, L_u = liquid_plain(t), liquid_plain(t - B.RS_LAG)
rs_t, _ = rs_plain(t, L_t); rs_u, _ = rs_plain(t - B.RS_LAG, L_u)
def adr_plain(j, u):
    xs = [(P.AH[s, j] / P.AL[s, j] - 1) * 100 for s in range(u - 19, u + 1) if math.isfinite(P.AH[s, j]) and math.isfinite(P.AL[s, j])]
    return sum(xs) / len(xs) if xs else float("nan")
def stop_rate_plain(j):
    """prices on tonight's raw scale rounded to 4 dp, as the builder (raw_scale) does so that a low equal to the stop reads the same in any store"""
    hits = n_ = 0; k = P.C[t, j] / P.AC[t, j]
    ac = lambda x: round(float(P.AC[x, j]) * k, 4); al = lambda x: round(float(P.AL[x, j]) * k, 4)
    for s in range(max(22, t - 3 - 120 + 1), t - 3 + 1):
        e = ac(s); lows = [al(x) for x in (s - 2, s - 1, s) if math.isfinite(P.AL[x, j])]
        a = adr_plain(j, s)
        if not (math.isfinite(e) and lows and math.isfinite(a) and a > 0): continue
        st = min(lows); risk = (e - st) / e * 100
        if risk > 2.5 * a: continue
        if risk < 0.5 * a: st = round(e * (1 - 0.5 * a / 100), 4)
        fut = [al(x) for x in (s + 1, s + 2, s + 3) if math.isfinite(P.AL[x, j])]
        if not fut: continue
        n_ += 1; hits += min(fut) <= st
    return hits, n_
spec = SS.volume_excluded([str(d) for d in P.dates])
def dvwap_plain(j):
    num = den = 0.0; obs = 0
    for s in range(t - 119, t + 1):
        if spec[s] or not math.isfinite(P.DQ[s, j]): continue
        f_ = P.AC[s, j] / P.C[s, j]
        if not math.isfinite(f_): continue
        av = P.AV[s, j]; px = av * f_ if (math.isfinite(av) and av > 0) else (P.AH[s, j] + P.AL[s, j] + P.AC[s, j]) / 3
        num += P.DQ[s, j] * av if (math.isfinite(av) and av > 0) else (P.DQ[s, j] / f_) * px     # DQ x AV is the same rupee amount adjusted or not
        den += P.DQ[s, j] / f_; obs += 1
    return (num / den) * P.C[t, j] / P.AC[t, j], obs
for s in pick:
    j = idx[s]; r_ = rows[s]
    # RS change
    if j in L_u:
        check(close(r_["rs_velocity"]["rs_change_20d"], round(rs_t[j] - rs_u[j], 1), ab=0.11), f"{s}: rs_change_20d")
    else: check(r_["rs_velocity"]["rs_change_20d"] is None, f"{s}: rs_change null when not liquid 20 sessions ago")
    hits, n_ = stop_rate_plain(j)
    check(r_["stop_trust"]["entries"] == n_ and r_["stop_trust"]["hits"] == hits, f"{s}: stop-trust {hits}/{n_} vs {r_['stop_trust']['hits']}/{r_['stop_trust']['entries']}")
    dv, obs = dvwap_plain(j)
    check(r_["dvwap120"]["obs"] == obs and close(r_["dvwap120"]["value"], round(dv, 2), ab=0.011), f"{s}: dvwap120 {dv:.2f} vs {r_['dvwap120']['value']}")
    gr = r_["backdrop"]["group"]
    if gr:
        key = I["th"].get(s) if gr["kind"] == "theme" else I["ind"].get(s)
        tab = full["market"]["groups"]["themes" if gr["kind"] == "theme" else "industries"][key]
        U = [jj for jj in range(P.N) if rows.get(P.syms[jj]) is not None]
        mem = [(P.AC[t, jj] / P.AC[t - 20, jj] - 1) * 100 for jj in U if (I["th"] if gr["kind"] == "theme" else I["ind"]).get(P.syms[jj]) == key and math.isfinite(P.AC[t - 20, jj])]
        check(len(mem) == tab["members"] and close(med(mem), tab["move_20d_median_pct"], ab=0.006), f"{s}: group {key} median move")
    gg = r_["garch"]
    if gg["status"] == "ok":
        ac = P.AC[:t + 1, j]; ii = [x for x in range(t + 1) if math.isfinite(ac[x])]
        rr = [round(100 * math.log(ac[b] / ac[a]), 6) for a, b in zip(ii, ii[1:]) if not P.CA[b, j]]
        check(len(rr) == gg["n_returns"], f"{s}: GARCH return count")
        mu_ = gg["mu"]; v = sum((x - mu_) ** 2 for x in rr) / len(rr)
        for x in rr: v = gg["omega"] + gg["alpha"] * (x - mu_) ** 2 + gg["beta"] * v
        check(close(math.sqrt(v), gg["sigma_pct"], rel=0.02), f"{s}: GARCH sigma by plain recursion {math.sqrt(v):.3f} vs {gg['sigma_pct']}")
print("10 random stocks recomputed by plain loops:", ", ".join(pick))

# ---------------------------------------------------------------- 5. DVWAP120 by hand from raw CSV rows
paths = dict(bhav_store.sessions())
def raw_rows(sym):
    out = []
    for d in [str(x) for x in P.dates[t - 119:t + 1]]:
        with open(paths[d], newline="", encoding="utf-8", errors="replace") as fh:
            rd = csv.reader(fh); hdr = [h.strip() for h in next(rd)]
            for row in rd:
                row = [c.strip() for c in row]
                if row and row[0] == sym and row[1] in ("EQ", "BE"):
                    out.append((d, dict(zip(hdr, row)))); break
    return out
hand = ["RELIANCE", "HDFCBANK", "INFY", "TCS", "ICICIBANK"]
for s in hand:
    rr = raw_rows(s)
    num = den = 0.0
    for d, x in rr:
        prev, c = float(x["PREV_CLOSE"]), float(x["CLOSE_PRICE"])
        check(abs(c / prev - 1) < 0.25, f"{s} {d}: no corporate action in the window (else a factor would be needed)")
        if d == "2026-11-08": continue                      # Muhurat session: volume excluded (special_sessions.json)
        try: q, a = float(x["DELIV_QTY"]), float(x["AVG_PRICE"])
        except ValueError: continue
        num += q * a; den += q
    v = round(num / den, 2)
    check(s in rows and abs(rows[s]["dvwap120"]["value"] - v) <= 0.01, f"{s}: hand dvwap120 {v} vs {rows.get(s, {}).get('dvwap120', {}).get('value')}")
    print(f"DVWAP120 by hand {s}: {v} (builder {rows[s]['dvwap120']['value']}, {len(rr)} raw rows)")

# ---------------------------------------------------------------- 6. the published file
txt = B.dumps(full)
check(len(txt.encode()) <= B.SIZE_LIMIT, f"under 2 MB ({len(txt.encode()) / 1e6:.2f} MB)")
check(not re.search(r'"tier":\s*"', txt), "no tier value anywhere")
check(all(set(r["dvwap120"].get("conditions", {})) <= {"zone", "atr", "deliv", "ticket"} for r in rows.values()), "dvwap condition keys")
m = 0
for s, r_ in rows.items():
    z = r_["sizing"]
    if not z: continue
    p = z["profiles"]["STANDARD_1PCT"]
    if p and p[3] != "volume_5pct": check(p[0] == z["engine_plan_shares"], f"{s}: STANDARD_1PCT (1%, 25% cap) = the engine's plan shares"); m += 1
check(m > 500, f"sizing compared on {m} plans")
pr = json.loads((B.PUB / "poly_read.json").read_text(encoding="utf-8"))
if (pr.get("_meta") or {}).get("session") == full["_meta"]["session"]:
    ext_ok = all((r["ext"].get(k) or {}).get("tier") is None and ((r["ext"].get(k) is None) or r["ext"][k].get("descriptive") is True) for r in pr["rows"] for k in ("base", "vcp", "presence"))
    check(ext_ok, "poly_read ext slots: descriptive, no tier")
    check(all(r["ext"]["stage"] is None and r["ext"]["rhs"] is None and r["ext"]["catalyst_dates"] is None for r in pr["rows"]), "stage / rhs / catalyst_dates stay null")

# ---------------------------------------------------------------- 7. byte-stable rebuild
if not QUICK:
    outs = []
    for _ in range(2):
        rr_ = subprocess.run([sys.executable, "-W", "ignore", str(H / "build_stock_axes.py")], capture_output=True, text=True)
        check(rr_.returncode == 0, f"builder run: {rr_.stderr[-300:]}")
        outs.append(re.sub(r'"built_at":"[^"]*"', '"built_at":""', B.OUT.read_text(encoding="utf-8")))
    check(outs[0] == outs[1], "two rebuilds byte-identical apart from built_at")
    print(f"rebuild byte-stable: {len(outs[0])} bytes")

print(f"test_build_stock_axes: {n_ok} checks passed")
