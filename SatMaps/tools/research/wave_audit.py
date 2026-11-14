#!/usr/bin/env python3
"""Independent audit of the ride-the-wave study (14 Nov 2026). Usage, from SatMaps/: BHAV=<folder> python3 tools/research/wave_audit.py
Re-derives in its own code, with PLAIN PER-TRADE LOOPS (one stock, one bar at a time; wave_core is not imported on the recomputation side):
the first entries, the Part 1 path measures, every entry (E1-E4), stop (S1-S3), exit (X1-X4) and the add-on of the grid, the per-trade and
per-day statistics, the same-volatility control, the without-top-five figure, the one-sided p and BH over all 576 cells, the ranking,
and the Rs 1.5 lakh account at 1% risk on the ten starts. From the builder's side it uses only the registered imports: the corrected
loader (chain_fix_rerun.load_panel_chainfix), stalk_core.score_day, explosion_core.universe_mask / events / precompute / day_features,
combo_core.context / evening_flags / pool_member (pool membership is defined by those functions in the registration), asym_core.stock_types
and poly_core.overlays. Everything else (first entry, ADR on every session, volume ratio, moving averages, bounds, walks, bootstrap, BH,
account) is re-coded here.
Prints claimed vs recomputed and PASS / FAIL. Tolerances: counts exact; shares 0.05 percentage points; % of entry 0.005; R 0.0005;
90% range bounds 0.005; p 0.002; account return and drawdown 0.05 percentage points."""
import json, sys, time, warnings
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(ROOT / "tools" / "research"))
from stalk_core import score_day, DATA
from chain_fix_rerun import load_panel_chainfix
import asym_core as A
import explosion_core as X
import combo_core as K
import combo_factors as CF
import poly_core as PC
warnings.simplefilter("ignore", RuntimeWarning); np.seterr(all="ignore")
J = json.loads((DATA / "ride_the_wave.json").read_text())
FAILS, NPASS = [], [0]
TOL = {"count": 0, "share": 0.05, "pct": 0.005, "R": 0.0005, "range": 0.005, "p": 0.002, "acct": 0.05, "R3": 0.001}
POOLS = ("C3R", "OWNER_COMBO", "MOTION_20", "DAY_TWO", "JUST_EXPLODED", "ALL_VOLATILE")
OUTF = next((Path(a) for a in sys.argv[1:] if not a.startswith("--")), None)
LOG = {}


def chk(name, claimed, mine, kind):
    tol = TOL[kind]
    ok = claimed is not None and mine is not None and np.isfinite(float(mine)) and abs(float(claimed) - float(mine)) <= tol + 1e-9
    (NPASS.__setitem__(0, NPASS[0] + 1) if ok else FAILS.append(name))
    LOG[name] = {"claimed": claimed, "mine": None if mine is None else round(float(mine), 4), "ok": ok}
    print(f"  {'PASS' if ok else 'FAIL'}  {name:78s} claimed {claimed!s:>10}  mine {mine if mine is None else round(float(mine), 4)!s:>10}  (tol {tol})", flush=True)


def trace_md():
    """every number printed in design/RIDE_THE_WAVE_2026-11-14.md must be (a) a JSON value at the printed precision (also x100, abs,
    100 - x, or the median of a JSON list of start-date drawdowns), (b) a literal in wave_report.py's template text, or (c) inside a
    JSON string (rules, recipe words, dates). Returns the untraced tokens."""
    import re
    md = (ROOT / "design" / "RIDE_THE_WAVE_2026-11-14.md").read_text(); src = (ROOT / "tools" / "research" / "wave_report.py").read_text()
    nums, strs = [], []
    def walk(o):
        if isinstance(o, dict): [walk(v) for v in o.values()]; [strs.append(str(k)) for k in o]
        elif isinstance(o, list): [walk(v) for v in o]
        elif isinstance(o, bool): pass
        elif isinstance(o, (int, float)): nums.append(float(o))
        elif isinstance(o, str): strs.append(o)
    walk(J)
    for pool in J["part3_account"]["pools"].values():
        for c in pool.values():
            for br in c["by_risk"].values(): nums.append(float(np.median([z["max_drawdown_pct"] for z in br["start_dates"]["runs"]])))
    cand = set()
    for v in nums:
        for w in (v, abs(v), 100 * v, abs(100 * v), 100 - v, -v):
            for nd in range(0, 5): cand.add(round(w, nd))
    num_re = r"\d+(?:,\d{2,3})*(?:\.\d+)?"
    lits = set(x.replace(",", "") for x in re.findall(num_re, re.sub(r"\{[^{}]*\}", " ", src)))
    instr = set(x.replace(",", "") for s_ in strs for x in re.findall(num_re, s_))
    body = md.split("\n", 3)[3]                                             # skip the title / attribution lines
    bad = []
    for tok in re.findall(r"(?<![\w.])[-+]?\d+(?:,\d{2,3})*(?:\.\d+)?", body):
        t_ = tok.replace(",", "").lstrip("+"); v = abs(float(t_)); nd = len(t_.split(".")[1]) if "." in t_ else 0
        if t_.lstrip("-") in lits or t_.lstrip("-") in instr or round(v, nd) in cand or round(-v, nd) in cand: continue
        bad.append(tok)
    return bad


def regen_identical():
    """wave_report.py reads only the JSON (one read_text of SRC); regenerate to a scratch path and compare byte for byte"""
    import importlib, re, tempfile
    src = (ROOT / "tools" / "research" / "wave_report.py").read_text()
    reads = re.findall(r"\w+\.read_text|open\(", src)
    WR = importlib.import_module("wave_report"); tmp = Path(tempfile.mkdtemp()) / "x.md"; WR.DST = tmp; WR.main()
    return reads == ["SRC.read_text"] or reads == ["d = json.loads(SRC.read_text"], reads, tmp.read_text() == (ROOT / "design" / "RIDE_THE_WAVE_2026-11-14.md").read_text()


if "--trace" in sys.argv:
    b = trace_md(); print(f"MD trace: {len(b)} untraced numbers {b[:40]}")
    ro, reads, same = regen_identical(); print(f"wave_report reads {reads}; regenerated MD identical to the file: {same}")
    sys.exit(1 if b or not same else 0)

t00 = time.time()
P = load_panel_chainfix(); T, N = P.T, P.N
print(f"panel (chain fixed) {T}x{N} {P.dates[0]}..{P.dates[-1]} ({time.time()-t00:.0f}s)", flush=True)
# per-stock python lists (fast scalar access in the plain loops)
cols = lambda M: [list(map(float, M[:, j])) for j in range(N)]
O_, H_, L_, C_ = cols(P.AO), cols(P.AH), cols(P.AL), cols(P.AC)
fin = np.isfinite
isf = lambda x: x == x


# ---------------------------------------------------------------- my own ADR (every session), volume ratio, moving averages
ADR = np.full((T, N), np.nan)
for u in range(19, T): ADR[u] = np.nanmean(P.rng[u - 19:u + 1], axis=0)
VX = np.full((T, N), np.nan)
for u in range(49, T): VX[u] = P.V[u] / np.nanmedian(P.V[u - 49:u + 1], axis=0)
def ma_all(n):
    M = np.full((T, N), np.nan)
    for u in range(n - 1, T):
        w = P.AC[u - n + 1:u + 1]; M[u] = np.where(fin(w).all(axis=0), w.mean(axis=0), np.nan)
    return M
M10, M20 = ma_all(10), ma_all(20)

# ---------------------------------------------------------------- evenings, universe, pools (registered imports), my own first entry
cap = T - 1 - 39 - 10
ev = X.events(P); Xc = X.precompute(P, ev)
Cx = K.context(P, Xc, CF.jl(CF.FEEDS / "deals.jsonl"), CF.jl(CF.FEEDS / "insider.jsonl"))
MEM = {p: np.zeros((T, N), bool) for p in POOLS}; U = np.zeros((T, N), bool); STATE = {}; RS = np.full((T, N), np.nan); adr_mis = 0
for t in range(K.T_STAGE0, T):
    S = score_day(P, t)
    if S is None: continue
    STATE[t] = S["state"]; RS[t] = S["rs"]
    a1, a2 = S["adr"], ADR[t]; adr_mis += int(((fin(a1) != fin(a2)) | (fin(a1) & (np.abs(a1 - a2) > 1e-9))).sum())
    if t > cap: continue
    Ut = X.universe_mask(P, t, S); U[t] = Ut
    f, _ = K.evening_flags(P, t, S, Ut, Cx)
    MEM["C3R"][t] = f["C3R"]; MEM["OWNER_COMBO"][t] = K.pool_member(f, "OWNER_COMBO")
    fd = X.day_features(P, t, S, Ut, Xc, ev); ty = A.stock_types(P, t, S, Xc.first); ov = PC.overlays(fd, ty)
    for p in ("MOTION_20", "DAY_TWO", "JUST_EXPLODED"): MEM[p][t] = ov[p] & Ut
    ua = ADR[t][Ut & fin(ADR[t])]
    if ua.size:                                    # my own 80th percentile (linear interpolation, written out)
        s_ = np.sort(ua); pos = 0.8 * (s_.size - 1); lo = int(np.floor(pos)); q80 = s_[lo] + (s_[min(lo + 1, s_.size - 1)] - s_[lo]) * (pos - lo)
        MEM["ALL_VOLATILE"][t] = Ut & fin(ADR[t]) & (ADR[t] >= q80)
print(f"evenings scored {len(STATE)}; ADR mismatches vs score_day {adr_mis} ({time.time()-t00:.0f}s)", flush=True)
EVD = [t for t in range(K.T_STAGE0 + K.GAP, cap + 1) if t in STATE]
FIRST = {}
for p in POOLS:
    F = np.zeros((T, N), bool)
    for t in EVD:
        for j in np.where(MEM[p][t])[0]:
            if not any(MEM[p][s, j] for s in range(t - 20, t) if s >= K.T_STAGE0): F[t, j] = True
    FIRST[p] = F
print("\n== 1. pools and counts (signal evenings %s..%s, %d)" % (P.dates[EVD[0]], P.dates[EVD[-1]], len(EVD)))
chk("signal evenings", 218, len(EVD), "count")
for p in POOLS: chk(f"{p} first entries (signals)", J["_meta"]["first_entries"][p], int(FIRST[p].sum()), "count")
chk("universe rows", J["_meta"]["universe_rows"], int(sum(U[t].sum() for t in EVD)), "count")
chk("ADR mismatches vs score_day (expect 0)", 0, adr_mis, "count")
BAND_EDGES = (2, 3, 4, 5, 6.5, 9)
def band(a): return -1 if not isf(a) else sum(1 for e in BAND_EDGES if a >= e)
SIG = {p: [(t, int(j)) for t in EVD for j in np.where(FIRST[p][t])[0]] for p in POOLS}


# ====================================================================================================== Part 1 (plain loop)
def fillable(d, j):
    if d > T - 1: return False
    o, h, l, c = O_[j][d], H_[j][d], L_[j][d], C_[j][d]
    return isf(o) and isf(c) and isf(h) and h > l


def path1(t, j):
    d = t + 1; e = O_[j][d]; a = ADR[t, j]; bars = []
    for k in range(40):
        u = d + k
        if u > T - 1: break
        if isf(C_[j][u]): bars.append((k, O_[j][u], H_[j][u], L_[j][u], C_[j][u]))
    k20 = next((k for k, o, h, l, c in bars if c >= 1.2 * e), -1); kf = next((k for k, o, h, l, c in bars if c <= 0.85 * e), -1)
    k10 = next((k for k, o, h, l, c in bars if c >= 1.1 * e), -1)
    r = {"k20": k20, "kf": kf, "k10": k10}
    for p in (8, 10, 15):
        r[f"dn{p}_pre"] = k20 >= 0 and any(l <= (1 - p / 100) * e for k, o, h, l, c in bars if k < k20)
        r[f"dn{p}_same"] = k20 >= 0 and not r[f"dn{p}_pre"] and any(l <= (1 - p / 100) * e for k, o, h, l, c in bars if k == k20)
        r[f"dn{p}_any"] = any(l <= (1 - p / 100) * e for k, o, h, l, c in bars)
        r[f"dn{p}_close_pre"] = k20 >= 0 and any(c <= (1 - p / 100) * e for k, o, h, l, c in bars if k < k20)
    for p in (10, 20):
        r[f"up{p}_pre"] = kf >= 0 and any(h >= (1 + p / 100) * e for k, o, h, l, c in bars if k < kf)
        r[f"up{p}_same"] = kf >= 0 and not r[f"up{p}_pre"] and any(h >= (1 + p / 100) * e for k, o, h, l, c in bars if k == kf)
        r[f"up{p}_close_pre"] = kf >= 0 and any(c >= (1 + p / 100) * e for k, o, h, l, c in bars if k < kf)
    hs = [h for k, o, h, l, c in bars]; r["mfe"] = 100 * (max(hs) / e - 1); r["mae"] = 100 * (min(l for k, o, h, l, c in bars) / e - 1)
    r["up_end"] = bars[-1][4] > e
    ip = hs.index(max(hs)); hc = -np.inf; hh = e; ddc = 0.0; ddl = 0.0
    for i, (k, o, h, l, c) in enumerate(bars[:ip + 1]):
        hc = max(hc, c); ddc = min(ddc, c / hc - 1); ddl = min(ddl, l / max(e, hh) - 1); hh = max(hh, h)
    r["pbc"], r["pbl"], r["pbc_adr"], r["pbl_adr"] = 100 * ddc, 100 * ddl, 100 * ddc / a, 100 * ddl / a
    byk = {k: c for k, o, h, l, c in bars}
    r["c4u"] = not (byk.get(4, np.nan) >= 1.03 * e); r["c9u"] = not (byk.get(9, np.nan) >= 1.03 * e)
    prev = e; gd = False
    for k, o, h, l, c in bars:
        if kf >= 0 and 1 <= k <= kf and isf(o) and o / prev <= 0.95: gd = True
        prev = c
    r["gd"] = gd and kf >= 0
    r["gap15"] = kf >= 0 and byk is not None and next(o for k, o, h, l, c in bars if k == kf) <= 0.85 * e
    return r


def pc(m, base): return 100 * sum(1 for x, b in zip(m, base) if x and b) / max(1, sum(base))


print("\n== 2-3. Part 1 path order, pullback, time, fall day (plain loop)")
P1MINE = {}
for p in POOLS:
    sig = SIG[p]; ok = [(t, j) for t, j in sig if fillable(t + 1, j)]
    R = [path1(t, j) for t, j in ok]; JP = J["part1_map"][p]; a = JP["whole"]["a_path_order"]
    chk(f"{p} not fillable at next open", JP["not_fillable_next_open"], len(sig) - len(ok), "count")
    chk(f"{p} Part 1 entries", a["entries"], len(ok), "count")
    w = [x["k20"] >= 0 for x in R]; f = [x["kf"] >= 0 for x in R]; al = [True] * len(R)
    chk(f"{p} winners close 20%+", a["winners_close20"], sum(w), "count"); chk(f"{p} fallers close 15%-", a["fallers_close15"], sum(f), "count")
    for q in (8, 10, 15):
        chk(f"{p} winners first down {q}% (by LOW, before k20)", a[f"winners_first_down{q}_pct"], pc([x[f"dn{q}_pre"] for x in R], w), "share")
        chk(f"{p} winners down {q}% same session", a[f"winners_down{q}_same_session_pct"], pc([x[f"dn{q}_same"] for x in R], w), "share")
        chk(f"{p} all entries ever down {q}% (by LOW)", a[f"all_entries_ever_down{q}_pct"], pc([x[f"dn{q}_any"] for x in R], al), "share")
    for q in (10, 20):
        chk(f"{p} fallers first up {q}% (by HIGH, before kf)", a[f"fallers_first_up{q}_pct"], pc([x[f"up{q}_pre"] for x in R], f), "share")
        chk(f"{p} fallers up {q}% same session", a[f"fallers_up{q}_same_session_pct"], pc([x[f"up{q}_same"] for x in R], f), "share")
    c = JP["whole"]["c_rider_pullback"]; big = [x["mfe"] >= 30 for x in R]
    chk(f"{p} big winners MFE 30%+", c["big_winners_mfe30"], sum(big), "count")
    if "pullback_close_pct" in c:
        for key, mk in (("pullback_close_pct", "pbc"), ("pullback_low_pct", "pbl"), ("pullback_close_adr", "pbc_adr"), ("pullback_low_adr", "pbl_adr")):
            v = np.array([x[mk] for x, b in zip(R, big) if b])
            chk(f"{p} {key} p50", c[key]["p50"], np.percentile(v, 50), "pct"); chk(f"{p} {key} p10", c[key]["p10"], np.percentile(v, 10), "pct")
    dt = JP["whole"]["d_time"]; r20 = [x["k20"] for x in R if x["k20"] >= 0]
    chk(f"{p} sessions to close +20% p50 (k index)", dt["sessions_to_close20"]["p50"], np.percentile(r20, 50), "pct")
    chk(f"{p} winners under +3% after 5", dt["winners_under3_after5_pct"], pc([x["c4u"] for x in R], w), "share")
    chk(f"{p} winners under +3% after 10", dt["winners_under3_after10_pct"], pc([x["c9u"] for x in R], w), "share")
    chk(f"{p} all under +3% after 5", dt["all_under3_after5_pct"], pc([x["c4u"] for x in R], al), "share")
    chk(f"{p} all under +3% after 10", dt["all_under3_after10_pct"], pc([x["c9u"] for x in R], al), "share")
    e_ = JP["whole"]["e_fall_day"]
    chk(f"{p} falls with a 5% gap-down", e_["with_gapdown5_pct"], pc([x["gd"] for x in R], f), "share")
    chk(f"{p} falls crossing -15% on a gap", e_["crossed_minus15_on_a_gap_pct"], pc([x["gap15"] for x in R], f), "share")
    P1MINE[p] = {"winners_first_down10_by_close_pct": pc([x["dn10_close_pre"] for x in R], w), "winners_first_down15_by_close_pct": pc([x["dn15_close_pre"] for x in R], w),
                 "fallers_first_up10_by_close_pct": pc([x["up10_close_pre"] for x in R], f), "fallers_first_up20_by_close_pct": pc([x["up20_close_pre"] for x in R], f),
                 "k20_mean_is_index": True}
    if p in ("C3R", "OWNER_COMBO"): print(f"    info {p}: same measures by CLOSE instead of low/high: {P1MINE[p]}")
print(f"  Part 1 done ({time.time()-t00:.0f}s)", flush=True)


# ====================================================================================================== entries (plain loops)
def entry_one(ek, sk, t, j):
    """(d, entry, stop, adr_used, dec) or None"""
    adr_t = ADR[t, j]
    if ek == "E1":
        trig = max((H_[j][s] for s in range(t - 19, t + 1) if isf(H_[j][s])), default=np.nan) * 1.001
        if not isf(trig) or not isf(adr_t): return None
        for d in range(t + 1, min(T, t + 11)):
            o, h, l, c = O_[j][d], H_[j][d], L_[j][d], C_[j][d]
            if sk == "S1":
                lows = [L_[j][s] for s in range(d - 5, d) if isf(L_[j][s])]
                if not lows: continue
                raw = min(lows); risk = (trig - raw) / trig * 100
                if risk > 2.5 * adr_t: continue                      # not working that session
                st = trig * (1 - 0.5 * adr_t / 100) if risk < 0.5 * adr_t else raw
                if not st < trig: continue
            if isf(o) and isf(h) and isf(c) and h >= trig and h > l:
                en = max(trig, o)
                if sk == "S1": return (d, en, st, adr_t, t)
                return (d, en, en * (1 - 2 * adr_t / 100), adr_t, t)
        return None
    if ek == "E2":
        d = t + 1; u = t
    else:
        u = -1
        for v in range(t + 1, t + 11):
            if v > T - 1: break
            if ek == "E3":
                hit = isf(P.RET[v, j]) and P.RET[v, j] >= 0.05 and isf(VX[v, j]) and VX[v, j] >= 1.5
            else:
                hit = isf(C_[j][v]) and isf(M10[v, j]) and isf(ADR[v, j]) and abs(C_[j][v] / M10[v, j] - 1) * 100 <= ADR[v, j] and M20[v, j] > M20[v - 5, j]
            if hit: u = v; break
        if u < 0 or u + 1 > T - 40: return None
        d = u + 1
    if not fillable(d, j): return None
    a = ADR[u, j]
    if not isf(a): return None
    en = O_[j][d]
    if sk in ("S2", "S3"): st = en * (1 - 2 * a / 100)
    else:
        lows = [L_[j][s] for s in range(d - 5, d) if s >= 0 and isf(L_[j][s])]
        if not lows: return None
        raw = min(lows); risk = (en - raw) / en * 100
        if risk > 2.5 * a: return None
        st = en * (1 - 0.5 * a / 100) if risk < 0.5 * a else raw
    if not (isf(st) and st < en): return None
    return (d, en, st, a, u)


# ====================================================================================================== the walk (plain loop, one trade)
def walk1(j, d, e, s0, a, xk, add, free, opt=False):
    r = e - s0; cur = s0; units = 1.0; pnl = -e; basis = e; half = False; trail = False; hc = -np.inf; lastc = e
    last_u = d; pend_x = pend_a = added = False; tgt = e + 3 * r; ev = []; out = None; open_gap_under = False
    Oj, Hj, Lj, Cj = O_[j], H_[j], L_[j], C_[j]
    for k in range(40):
        u = d + k
        if u > T - 1: break
        o, hi, lo, c = Oj[u], Hj[u], Lj[u], Cj[u]
        if not isf(c): continue
        if opt and k == 0 and lo <= s0 and c >= e:                    # optimistic fill-day bound: the low came before the fill
            lo = np.nextafter(s0, np.inf); o = e if o <= s0 else o
        act = k >= free
        if xk == "X1" and trail:
            l5 = [Lj[s] for s in range(u - 5, u) if s >= 0 and isf(Lj[s])]
            if l5: cur = max(cur, min(l5))
        px = None
        if pend_x: px = o if isf(o) else c
        elif act and isf(o) and o <= cur: px = o; open_gap_under = o < cur
        if px is None:
            if add and pend_a and isf(o):
                pend_a = False; added = True
                if o >= e + r:
                    au = r / (o - e); units += au; pnl -= au * o; basis += au * o; cur = max(cur, e); ev.append((u, "add", au, o))
            if xk == "X1" and not half and isf(o) and o >= tgt:
                pnl += 0.5 * units * o; units *= 0.5; half = True; ev.append((u, "half", 0.5, o))
            if act and lo <= cur: px = cur
        if px is None:
            if xk == "X1":
                if not half and hi >= tgt: pnl += 0.5 * units * tgt; units *= 0.5; half = True; ev.append((u, "half", 0.5, tgt))
                if c >= e + 2 * r: trail = True
            hc = max(hc, c); sig = False
            if xk == "X2":
                l10 = [Lj[s] for s in range(u - 10, u) if s >= 0 and isf(Lj[s])]
                sig = bool(l10) and c < min(l10)
            if xk in ("X3", "X4"): sig = c < hc * (1 - 3 * a / 100)
            if xk == "X4" and k == 6: sig = sig or c < e * 1.03
            if add and not added and not pend_a and not sig and not pend_x and c >= e + 1.5 * r:
                h10 = [Hj[s] for s in range(u - 10, u) if s >= 0 and isf(Hj[s])]
                if h10 and hi > max(h10): pend_a = True
            pend_x = pend_x or sig
            if k == 39: px = c
        lastc = c; last_u = u
        if px is not None:
            pnl += units * px; out = (u, px); break
    if out is None: pnl += units * lastc; out = (last_u, lastc)            # sold at the last printed close (registered)
    ev.append((out[0], "exit", 1.0, out[1]))
    cost = 0.004 * basis
    return {"gross_pct": pnl / e * 100, "net_pct": (pnl - cost) / e * 100, "gross_R": pnl / r, "net_R": (pnl - cost) / r, "r": r, "ev": ev,
            "add_basis_x": basis / e, "gap_under": open_gap_under}


# ====================================================================================================== statistics (own)
def boot(xs, n=2000, block=10, seed=11):
    """my own block bootstrap, the registered recipe: 10-session blocks, 2,000 draws, seed 11, 90% range, shifted-null one-sided p"""
    xs = np.array([x for x in xs if isf(x)], float); D = xs.size
    if D < 2 * block: return None
    rng = np.random.default_rng(seed); nb = -(-D // block); st = rng.integers(0, D - block + 1, size=(n, nb))
    ms = np.empty(n)
    for g in range(n):
        ix = np.concatenate([np.arange(s, s + block) for s in st[g]])[:D]; ms[g] = xs[ix].mean()
    m = float(xs.mean()); lo, hi = np.percentile(ms, [5, 95]); p = (1 + int(((ms - m) >= m).sum())) / (n + 1)
    return {"mean": m, "lo": float(lo), "hi": float(hi), "p": p}


def per_day(ts, xs):
    acc = {}
    for t, x in zip(ts, xs): acc.setdefault(t, []).append(x)
    return [sum(acc[t]) / len(acc[t]) for t in sorted(acc)]


def bh(ps):
    m = len(ps); o = sorted(range(m), key=lambda i: ps[i]); q = [0.0] * m; run = 1.0
    for rank in range(m, 0, -1):
        i = o[rank - 1]; run = min(run, ps[i] * m / rank); q[i] = min(run, 1.0)
    return q


ENT, STO, EXI, ADD = ("E1", "E2", "E3", "E4"), ("S1", "S2", "S3"), ("X1", "X2", "X3", "X4"), ("A0", "A1")
ROWS_POOL = sorted({tj for p in POOLS for tj in SIG[p]})
POOLSET = {p: set(SIG[p]) for p in POOLS}
print(f"\n== 4-5. grid: own loop over {len(ROWS_POOL)} pool rows x 96 recipes ({time.time()-t00:.0f}s)", flush=True)
MY = {}; EOPEN = {}
for ek in ENT:
    for sk in STO:
        trades = {}
        for (t, j) in ROWS_POOL:
            x = entry_one(ek, sk, t, j)
            if x is not None: trades[(t, j)] = x
        if ek == "E1": EOPEN[sk] = sum(1 for (t, j), (d, e, s0, a, u) in trades.items() if O_[j][d] <= s0)
        for xk in EXI:
            for ak in ADD:
                cid = f"{ek}{sk}{xk}{ak}"; res = {}
                for tj, (d, e, s0, a, u) in trades.items():
                    res[tj] = walk1(tj[1], d, e, s0, a, xk, ak == "A1", 3 if sk == "S3" else 0)
                for p in POOLS:
                    ks = [tj for tj in SIG[p] if tj in res]
                    np_ = [res[tj]["net_pct"] for tj in ks]; nr = [res[tj]["net_R"] for tj in ks]
                    MY[(p, cid)] = {"fills": len(ks), "keys": ks, "net_pct": np_, "net_R": nr, "gross_pct": [res[tj]["gross_pct"] for tj in ks],
                                    "basis_x": [res[tj]["add_basis_x"] for tj in ks], "trade": {tj: (trades[tj], res[tj]) for tj in ks} if p in ("C3R", "OWNER_COMBO") else None}
    print(f"  {ek} done ({time.time()-t00:.0f}s)", flush=True)
print(f"  info: E1 fills whose fill-bar open is at or under the stop (sold at that open, pessimistic convention inherited from study 3): S1 {EOPEN['S1']}, S2 {EOPEN['S2']}, S3 {EOPEN['S3']} (S3: no stop on k 0)")

ps = []; keys = []
for p in POOLS:
    for ek in ENT:
        for sk in STO:
            for xk in EXI:
                for ak in ADD:
                    cid = f"{ek}{sk}{xk}{ak}"; m = MY[(p, cid)]
                    b = boot(per_day([t for t, j in m["keys"]], m["net_pct"])) if m["fills"] else None
                    m["day"] = b; ps.append(b["p"] if b else 1.0); keys.append((p, cid))
qs = bh(ps)
G = J["part2_grid"]; GC = G["cells"]
chk("cells tested", G["fdr"]["cells_tested"], len(keys), "count")
chk("cells with q <= 0.10 (own BH on own p)", G["fdr"]["cells_q_le_0.10"], sum(1 for q in qs if q <= 0.10), "count")
print(f"    info: smallest own p {min(ps):.4f}, smallest own q {min(qs):.4f}")
# every cell's fills, net % / R per trade and per-day p against the JSON (all 576)
nbad = {"fills": 0, "pct": 0, "R": 0, "p": 0, "q": 0}
for (p, cid), q in zip(keys, qs):
    m, c = MY[(p, cid)], GC[p][cid]
    if m["fills"] != c["fills"]: nbad["fills"] += 1; print(f"    MISMATCH fills {p} {cid} {c['fills']} vs {m['fills']}")
    if m["fills"]:
        if abs(np.mean(m["net_pct"]) - c["net_pct_per_trade"]) > TOL["pct"]: nbad["pct"] += 1; print(f"    MISMATCH pct {p} {cid} {c['net_pct_per_trade']} vs {np.mean(m['net_pct']):.4f}")
        if abs(np.mean(m["net_R"]) - c["net_R_per_trade"]) > TOL["R"]: nbad["R"] += 1; print(f"    MISMATCH R {p} {cid} {c['net_R_per_trade']} vs {np.mean(m['net_R']):.4f}")
    cp = (c.get("net_pct_per_day") or {}).get("p", 1.0)
    if abs((m["day"]["p"] if m["day"] else 1.0) - cp) > TOL["p"]: nbad["p"] += 1
    if abs(q - c["q_bh"]) > 0.001: nbad["q"] += 1
for k_, v in nbad.items(): chk(f"all 576 cells: {k_} mismatches (expect 0)", 0, v, "count")

# ranking (registered) on my numbers
def rank_key(m):
    b = m["day"]; return (0 if (b and b["lo"] > 0) else 1, -(b["mean"] if b else -1e9))
MYRANK = {p: sorted([cid for (pp, cid) in keys if pp == p and MY[(pp, cid)]["fills"] >= 30], key=lambda cid: rank_key(MY[(p, cid)])) for p in POOLS}
for p in POOLS:
    chk(f"{p} best-ranked cell equals builder's ({G['ranking'][p][0]}) [1 = same]", 1, int(MYRANK[p][0] == G["ranking"][p][0]), "count")
    chk(f"{p} top-3 has an X3/X4 trail [1 = yes]", 1, int(any(c[4:6] in ("X3", "X4") for c in MYRANK[p][:3])), "count")
    print(f"    info {p} top 3 own: {MYRANK[p][:3]}  builder: {G['ranking'][p][:3]}")

# ---------------------------------------------------------------- full cells with control: named + 20 random
NAMED = ["E1S1X1A0", "E1S3X4A1", "E1S3X4A0", "E3S1X3A1", "E3S1X2A1", "E3S1X4A1"]
rng = np.random.default_rng(20261114); allc = [k for k in keys if not (k[0] in ("C3R", "OWNER_COMBO") and k[1] in NAMED)]
RAND = [allc[i] for i in rng.choice(len(allc), 20, replace=False)]
FULL = [(p, c) for p in ("C3R", "OWNER_COMBO") for c in NAMED] + RAND
print(f"\n== 4. full cells with the same-volatility control: {len(FULL)} cells ({time.time()-t00:.0f}s)", flush=True)
CTRL = {}
need = sorted({c[:4] for p, c in FULL})
ALLROWS = [(t, int(j)) for t in EVD for j in np.where(U[t])[0]]
for es in need:
    ek, sk = es[:2], es[2:]; trades = {}
    for (t, j) in ALLROWS:
        x = entry_one(ek, sk, t, j)
        if x is not None: trades[(t, j)] = x
    for xk_ak in sorted({c[4:] for p, c in FULL if c[:4] == es}):
        xk, ak = xk_ak[:2], xk_ak[2:]; sp, sr = {}, {}
        for (t, j), (d, e, s0, a, u) in trades.items():
            w = walk1(j, d, e, s0, a, xk, ak == "A1", 3 if sk == "S3" else 0); b = band(ADR[t, j])
            if b < 0: continue
            sp.setdefault((t, b), []).append(w["net_pct"]); sr.setdefault((t, b), []).append(w["net_R"])
        CTRL[es + xk_ak] = ({k: np.mean(v) for k, v in sp.items() if len(v) >= 3}, {k: np.mean(v) for k, v in sr.items() if len(v) >= 3}, len(trades))
    print(f"  control {es}: {len(trades)} universe trades ({time.time()-t00:.0f}s)", flush=True)

BUILDER = {("C3R", "E1S1X1A0"): (166, 0.23, -0.018), ("C3R", "E1S3X4A1"): (179, 2.35, 0.187), ("OWNER_COMBO", "E1S1X1A0"): (94, 1.55, 0.034), ("OWNER_COMBO", "E3S1X3A1"): (59, 9.69, 0.754)}
for p, cid in FULL:
    m, c = MY[(p, cid)], GC[p][cid]; lab = f"{p} {cid}"
    chk(f"{lab} fills", c["fills"], m["fills"], "count")
    if m["fills"] == 0: continue
    chk(f"{lab} net % of entry per trade", c["net_pct_per_trade"], np.mean(m["net_pct"]), "pct")
    chk(f"{lab} net R per trade", c["net_R_per_trade"], np.mean(m["net_R"]), "R")
    if (p, cid) in BUILDER:
        bf, bp, br = BUILDER[(p, cid)]
        chk(f"{lab} vs report text: fills", bf, m["fills"], "count"); chk(f"{lab} vs report text: % (2 dp)", bp, round(np.mean(m["net_pct"]), 2), "pct"); chk(f"{lab} vs report text: R (3 dp; 1-unit rounding allowed)", br, round(np.mean(m["net_R"]), 3), "R3")
    per = {}
    for (t, j), g in zip(m["keys"], m["gross_pct"]): per[j] = per.get(j, 0.0) + g
    top = sorted(per, key=per.get, reverse=True)[:5]; keep = [i for i, (t, j) in enumerate(m["keys"]) if j not in top]
    chk(f"{lab} net % per trade without top five", c["concentration"]["net_pct_per_trade_without_top5"], np.mean([m["net_pct"][i] for i in keep]) if keep else None, "pct")
    chk(f"{lab} net R per trade without top five", c["concentration"]["net_R_per_trade_without_top5"], np.mean([m["net_R"][i] for i in keep]) if keep else None, "R")
    if m["day"]:
        for k_ in ("mean", "lo", "hi"): chk(f"{lab} own net % per day {k_}", c["net_pct_per_day"][k_], m["day"][k_], "range")
    cp, cr, _ = CTRL[cid]; tsx, exp, exr = [], [], []
    for i, (t, j) in enumerate(m["keys"]):
        b = band(ADR[t, j])
        if (t, b) in cp: tsx.append(t); exp.append(m["net_pct"][i] - cp[(t, b)]); exr.append(m["net_R"][i] - cr[(t, b)])
    be = boot(per_day(tsx, exp)); ber = boot(per_day(tsx, exr))
    if c.get("excess_pct_per_day") and be:
        for k_ in ("mean", "lo", "hi"): chk(f"{lab} excess % per day {k_}", c["excess_pct_per_day"][k_], be[k_], "range")
        for k_ in ("mean", "lo", "hi"): chk(f"{lab} excess R per day {k_}", c["excess_R_per_day"][k_], ber[k_], "range")
    elif c.get("excess_pct_per_day") or be:
        chk(f"{lab} excess range presence [1 = both or neither]", 1, 0, "count")
    if cid[6:] == "A1":
        bx = np.array(m["basis_x"]); print(f"    info {lab}: add taken on {int((bx > 1).sum())} of {bx.size} trades; capital at the add up to {bx.max():.2f}x the first lot (median of adders {np.median(bx[bx > 1]) if (bx > 1).any() else float('nan'):.2f}x)")

# add-on base: the planned risk after an add stays R, so R is comparable; % of entry is per FIRST lot while capital can be up to 2x
for p, cid in (("C3R", "E1S3X4A1"), ("OWNER_COMBO", "E3S1X4A1"), ("OWNER_COMBO", "E3S1X3A1")):
    m = MY[(p, cid)]; bx = np.array(m["basis_x"]); npct = np.array(m["net_pct"])
    print(f"    info {p} {cid}: net % per trade on the FIRST lot {npct.mean():+.2f}; on capital actually deployed {np.mean(npct / bx):+.2f}")


# ====================================================================================================== 6. account (own loop)
print(f"\n== 6. account at 1% risk, ten starts, own loop ({time.time()-t00:.0f}s)", flush=True)
starts = [EVD[i] for i in range(0, min(150, len(EVD)), 15)]
ACC = J["part3_account"]["pools"]


def account(trs, u0, risk=0.01, eq0=150000.0, cs=0.002):
    by = {}
    for tr in sorted(trs, key=lambda z: z["rank"]): by.setdefault(tr["d"], []).append(tr)
    cash = eq0; pos = []; closed = []; curve = []
    for u in range(u0, T):
        eqp = curve[-1] if curve else eq0
        for tr in by.get(u, []):
            if len(pos) >= 6: break
            if any(q["j"] == tr["j"] for q in pos): continue
            er, rr = tr["e"] * tr["f"], tr["r"] * tr["f"]
            n = min(int(risk * eqp // rr) if rr > 0 else 0, int(0.25 * eqp // er), int(cash // (er * (1 + cs))))
            if n <= 0: continue
            cost = n * er * (1 + cs); cash -= cost
            pos.append({"j": tr["j"], "tr": tr, "sh0": n, "held": n, "spent": cost, "got": 0.0, "lc": tr["e"]})
        keep = []
        for q in pos:
            tr = q["tr"]; f = tr["f"]; gone = False
            for (s, kind, val, px) in tr["ev"]:
                if s != u: continue
                if kind == "add":
                    n = min(int(q["sh0"] * val), int(max(0.0, 0.25 * eqp - q["held"] * px * f) // (px * f)), int(cash // (px * f * (1 + cs))))
                    if n > 0: c_ = n * px * f * (1 + cs); cash -= c_; q["spent"] += c_; q["held"] += n
                elif kind == "half":
                    n = q["held"] // 2
                    if n > 0: g = n * px * f * (1 - cs); cash += g; q["got"] += g; q["held"] -= n
                else:
                    g = q["held"] * px * f * (1 - cs); cash += g; q["got"] += g; q["held"] = 0; gone = True
            if isf(C_[tr["j"]][u]): q["lc"] = C_[tr["j"]][u]
            if gone: closed.append({"j": tr["j"], "pnl": q["got"] - q["spent"], "r_net": (q["got"] - q["spent"]) / (q["sh0"] * tr["r"] * f), "tr": tr})
            else: keep.append(q)
        pos = keep; curve.append(cash + sum(q["held"] * q["lc"] * q["tr"]["f"] for q in pos))
    for q in pos:
        pnl = q["got"] + q["held"] * q["lc"] * q["tr"]["f"] - q["spent"]
        closed.append({"j": q["j"], "pnl": pnl, "r_net": pnl / (q["sh0"] * q["tr"]["r"] * q["tr"]["f"]), "tr": q["tr"]})
    cv = np.array([eq0] + curve); pk = np.maximum.accumulate(cv)
    return {"ret": 100 * (cv[-1] / eq0 - 1), "dd": 100 * float(((cv - pk) / pk).min()), "trades": closed}


ACCT = {}
for p, cid in (("C3R", "E1S1X1A0"), ("C3R", "E1S3X4A1"), ("OWNER_COMBO", "E1S1X1A0"), ("OWNER_COMBO", "E3S1X4A1")):
    m = MY[(p, cid)]; lane = []
    for (t, j), ((d, e, s0, a, u), w) in m["trade"].items():
        to = np.nanmedian(P.TO[max(0, u - 19):u + 1, j])
        ev_ = list(w["ev"])
        lane.append({"j": j, "d": d, "t": t, "e": e, "r": e - s0, "f": P.C[d, j] / P.AC[d, j], "rank": (-np.nan_to_num(RS[u, j], nan=-1), -np.nan_to_num(to, nan=-1)),
                     "ev": sorted(ev_, key=lambda x: (x[0], {"add": 0, "half": 1, "exit": 2}[x[1]])), "net_R": w["net_R"]})
    runs = [account([z for z in lane if z["t"] >= s], s + 1) for s in starts]
    rr = [x["ret"] for x in runs]; dd = [x["dd"] for x in runs]
    sd = ACC[p][cid]["by_risk"]["1.0%"]["start_dates"]; br = ACC[p][cid]["by_risk"]["1.0%"]
    for i, s in enumerate(starts):
        chk(f"{p} {cid} 1% start {P.dates[s]} return", sd["runs"][i]["return_pct"], rr[i], "acct")
        chk(f"{p} {cid} 1% start {P.dates[s]} max drawdown", sd["runs"][i]["max_drawdown_pct"], dd[i], "acct")
    chk(f"{p} {cid} 1% median start return", sd["median_pct"], np.median(rr), "acct"); chk(f"{p} {cid} 1% best", sd["best_pct"], max(rr), "acct"); chk(f"{p} {cid} 1% worst", sd["worst_pct"], min(rr), "acct")
    chk(f"{p} {cid} 1% full-run return (= first start)", br["return_pct"], rr[0], "acct")
    chk(f"{p} {cid} 1% full-run trades", br["trades"], len(runs[0]["trades"]), "count")
    chk(f"{p} {cid} 1% full-run net R per trade", br["net_R_per_trade"], np.mean([x["r_net"] for x in runs[0]["trades"]]), "R")
    ACCT[(p, cid)] = {"median": float(np.median(rr)), "best": max(rr), "worst": min(rr), "dd_median": float(np.median(dd)), "dd_worst": min(dd)}
    print(f"    info {p} {cid}: ten starts median {np.median(rr):+.1f}% (worst {min(rr):+.1f}, best {max(rr):+.1f}); drawdown median {np.median(dd):.1f}%, worst {min(dd):.1f}%")
    if cid == "E1S1X1A0" and p == "C3R":
        taken = runs[0]["trades"]; tk = {(x["tr"]["t"], x["j"]) for x in taken}
        walkR = np.mean([z["net_R"] for z in lane if (z["t"], z["j"]) in tk]); allR = np.mean([z["net_R"] for z in lane])
        chk("C3R ref account took N of the lane fills", 55, len(taken), "count")
        chk("C3R ref: walk net R of the taken trades (builder: account +0.225R)", 0.225, walkR, "acct")
        chk("C3R ref: walk net R of all fills (-0.018R)", -0.018, allR, "R")
        print(f"    info: account net R on its 55 trades {np.mean([x['r_net'] for x in taken]):+.4f}; same trades by the walk {walkR:+.4f}; untaken fills {np.mean([z['net_R'] for z in lane if (z['t'], z['j']) not in tk]):+.4f}")

b_ = trace_md(); ro_, reads_, same_ = regen_identical()
chk("MD numbers not traceable to the JSON / template (expect 0)", 0, len(b_), "count")
chk("MD regenerated from the JSON by wave_report.py is identical [1 = yes]", 1, int(same_ and ro_), "count")
print(f"\nTOTAL: {NPASS[0]} PASS, {len(FAILS)} FAIL ({time.time()-t00:.0f}s)")
for f_ in FAILS: print("  FAIL:", f_)
if OUTF:
    OUTF.write_text(json.dumps({"pass": NPASS[0], "fail": FAILS, "checks": LOG, "part1_by_close": P1MINE, "account_1pct": {f"{k[0]}|{k[1]}": v for k, v in ACCT.items()},
                                "random_cells": [f"{p}|{c}" for p, c in RAND], "e1_open_at_or_under_stop": EOPEN, "my_top3": {p: MYRANK[p][:3] for p in POOLS}}, indent=1, default=str))
