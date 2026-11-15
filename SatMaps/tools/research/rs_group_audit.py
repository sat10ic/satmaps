#!/usr/bin/env python3
"""Independent audit of the stock-strength / group-strength study (16 Nov 2026). Usage, from SatMaps/:
    BHAV=<folder> python3 tools/research/rs_group_audit.py [log.json]
    python3 tools/research/rs_group_audit.py --trace          (MD trace and regeneration only; no prices needed)

Re-derives in its OWN code (plain loops over evenings, groups and stocks; group_core and rs_group_strength are not used on the
recomputation side): group labels from today_slice.json / super_themes.json, leave-one-out group strength, in-group rank, breadth and
thrust, the 13 cells at 4 levels, the first-entry rule, the 20-session outcomes, the three controls, lifts with the block bootstrap,
the reference (REF) and wide-trail (WIDE) trades on every universe row (wave_audit.py's own plain entry / walk loops, copied), the
excess over same-strength stocks, BH over 33 cells and the support rule, the placebo (own 200 shuffles), the account (wave_audit.py's
own account loop), persistence, coverage. From the builder's side it uses only the frozen inputs every study shares: the price loader
(web/tools/panel_fixed.load_panel; study 3 on stalk_core.load_panel, its own loader), stalk_core.score_day, explosion_core.universe_mask /
events / precompute, combo_core.context / evening_flags / pool_member / POOLS / flag_from (pool membership of the earlier studies) and
build_cloud_daily.taxonomy (only to compare with my own label reading). group_core.features is called ONLY to compare the builder's
code with mine on 30 sampled stock-evenings and on the cut-store test.

Also measures (DESCRIPTIVE, NOT PRE-REGISTERED): stocks newly crossing the liquidity line, and the share of newly-liquid stocks among
the first entries of study 3 (combined factors) and ride-the-wave, with their headline numbers recomputed without them. Writes
design/data/rs_group_audit_extra.json (read by tools/research/rs_group_report.py).
Tolerances: counts exact; shares 0.05 percentage points; lifts 0.005x; ranges 0.01; R 0.0005; R a day 0.005; p 0.002; account 0.05 points;
placebo percentiles 0.01x / 0.004R (my shuffles use my own random draws)."""
import bisect, hashlib, json, os, re, sys, time, warnings
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(ROOT / "tools" / "research"))
warnings.simplefilter("ignore", RuntimeWarning); np.seterr(all="ignore")
DATA = ROOT / "design" / "data"; PUB = ROOT / "web" / "public" / "data"
J = json.loads((DATA / "rs_group_strength.json").read_text())
OUTX = DATA / "rs_group_audit_extra.json"
FAILS, NPASS, LOG = [], [0], {}
TOL = {"count": 0, "share": 0.05, "lift": 0.005, "range": 0.01, "R": 0.0005, "Rday": 0.005, "p": 0.002, "acct": 0.05, "plc_l": 0.01, "plc_r": 0.004}
isf = lambda x: x == x


def chk(name, claimed, mine, kind):
    tol = TOL[kind]
    ok = claimed is not None and mine is not None and np.isfinite(float(mine)) and abs(float(claimed) - float(mine)) <= tol + 1e-9
    (NPASS.__setitem__(0, NPASS[0] + 1) if ok else FAILS.append(name))
    LOG[name] = {"claimed": claimed, "mine": None if mine is None else round(float(mine), 4), "ok": ok}
    print(f"  {'PASS' if ok else 'FAIL'}  {name:86s} claimed {claimed!s:>10}  mine {mine if mine is None else round(float(mine), 4)!s:>10}", flush=True)


def r4(x): return None if x is None or not np.isfinite(x) else round(float(x), 4)


# ====================================================================================================== MD trace (run with --trace too)
def trace_md():
    """every number in the MD must be a JSON value (rs_group_strength.json, rs_group_audit_extra.json and the three earlier-study JSON
    the generator reads) at the printed precision (also x100, abs, -x), a literal of rs_group_report.py's template text, or inside a JSON
    string. Returns the untraced tokens."""
    md = (ROOT / "design" / "RS_GROUP_STRENGTH_2026-11-16.md").read_text(); src = (ROOT / "tools" / "research" / "rs_group_report.py").read_text()
    nums, strs = [], []
    def walk(o):
        if isinstance(o, dict): [walk(v) for v in o.values()]; [strs.append(str(k)) for k in o]
        elif isinstance(o, list): [walk(v) for v in o]
        elif isinstance(o, bool): pass
        elif isinstance(o, (int, float)): nums.append(float(o))
        elif isinstance(o, str): strs.append(o)
    for fn in ("rs_group_strength.json", "rs_group_audit_extra.json", "asym_map.json", "asym_portfolio.json", "explosion_signs.json"):
        if (DATA / fn).exists(): walk(json.loads((DATA / fn).read_text()))
    cand = set()
    for v in nums:
        for w in (v, abs(v), 100 * v, abs(100 * v), -v):
            for nd in range(0, 5): cand.add(round(w, nd))
    num_re = r"\d+(?:,\d{2,3})*(?:\.\d+)?"
    lits = set(x.replace(",", "") for x in re.findall(num_re, re.sub(r"\{[^{}]*\}", " ", src)))
    instr = set(x.replace(",", "") for s_ in strs for x in re.findall(num_re, s_))
    body = md.split("\n", 1)[1]
    derived = derived_counts()
    bad = []
    for tok in re.findall(r"(?<![\w.])[-+]?\d+(?:,\d{2,3})*(?:\.\d+)?", body):
        t_ = tok.replace(",", "").lstrip("+"); v = abs(float(t_)); nd = len(t_.split(".")[1]) if "." in t_ else 0
        if t_.lstrip("-") in lits or t_.lstrip("-") in instr or round(v, nd) in cand or round(-v, nd) in cand or v in derived: continue
        bad.append(tok)
    return bad


def derived_counts():
    """small counts the generator derives from the JSON (n of m cells); recomputed here from the JSON"""
    CE = J["cells"]; d = set()
    d.add(sum(1 for v in CE.values() if v["level"] in ("industry", "none") and (v["traded"]["REF"].get("net_R_per_trade") or 0) < 0))
    d.add(sum(1 for v in CE.values() if v["level"] in ("industry", "none")))
    d.add(sum(1 for v in CE.values() if v["level"] not in ("industry", "none") and v["q_bh"] <= 0.10))
    d.add(sum(1 for v in CE.values() if v["level"] not in ("industry", "none")))
    for ln in J["account"]["lanes"].values():
        for s in ln.values(): d.add(len(s["start_dates"]["runs"]))
    return d


def regen_identical():
    import importlib, re as _re, tempfile, io, contextlib
    src = (ROOT / "tools" / "research" / "rs_group_report.py").read_text()
    reads = sorted(set(_re.findall(r'"([\w.]+\.json)"', src)))
    old = (ROOT / "design" / "RS_GROUP_STRENGTH_2026-11-16.md").read_text()
    tmp = Path(tempfile.mkdtemp()) / "x.md"
    s2 = src.replace('OUT = ROOT / "design" / "RS_GROUP_STRENGTH_2026-11-16.md"', f'OUT = Path({str(tmp)!r})')
    with contextlib.redirect_stdout(io.StringIO()): exec(compile(s2, "rs_group_report.py", "exec"), {"__name__": "__regen__", "__file__": str(ROOT / "tools" / "research" / "rs_group_report.py")})
    return reads, tmp.read_text() == old


if "--trace" in sys.argv:
    b = trace_md(); print(f"MD trace: {len(b)} untraced numbers {b[:60]}")
    reads, same = regen_identical(); print(f"generator reads {reads}; regenerated MD identical: {same}")
    sys.exit(1 if b or not same else 0)


# ====================================================================================================== panel-bound helpers (rebound per panel)
import panel_fixed as PF
import stalk_core
from stalk_core import score_day
import asym_core as A
import explosion_core as X
import combo_core as K
import combo_factors as CF

G_ = {}                                                                # current panel's arrays (set by bind())


def bind(P):
    T, N = P.T, P.N
    cols = lambda M: [list(map(float, M[:, j])) for j in range(N)]
    G_.update(P=P, T=T, N=N, O_=cols(P.AO), H_=cols(P.AH), L_=cols(P.AL), C_=cols(P.AC))
    ADR = np.full((T, N), np.nan)
    for u in range(19, T): ADR[u] = np.nanmean(P.rng[u - 19:u + 1], axis=0)
    G_["ADR"] = ADR


def score_all(P, t_lo):
    T, N = P.T, P.N; U = np.zeros((T, N), bool); RS = np.full((T, N), np.nan); STATE = {}; SADR = np.full((T, N), np.nan); mis = 0
    for t in range(t_lo, T):
        S = score_day(P, t)
        if S is None: continue
        STATE[t] = S["state"]; RS[t] = S["rs"]; SADR[t] = S["adr"]; U[t] = X.universe_mask(P, t, S)
        a1, a2 = S["adr"], G_["ADR"][t] if "ADR" in G_ else S["adr"]
        mis += int(((np.isfinite(a1) != np.isfinite(a2)) | (np.isfinite(a1) & (np.abs(a1 - a2) > 1e-9))).sum())
    return U, RS, STATE, SADR, mis


def band(a): return -1 if not isf(a) else sum(1 for e in (2, 3, 4, 5, 6.5, 9) if a >= e)


# ---------------------------------------------------------------- wave_audit.py's own plain loops (copied; globals via G_)
def fillable(d, j):
    T, O_, H_, L_, C_ = G_["T"], G_["O_"], G_["H_"], G_["L_"], G_["C_"]
    if d > T - 1: return False
    o, h, l, c = O_[j][d], H_[j][d], L_[j][d], C_[j][d]
    return isf(o) and isf(c) and isf(h) and h > l


def entry_e1(sk, t, j, adr_t):
    """wave_audit.entry_one for E1 (S1 or S3): (d, entry, stop) or None"""
    T, O_, H_, L_, C_ = G_["T"], G_["O_"], G_["H_"], G_["L_"], G_["C_"]
    trig = max((H_[j][s] for s in range(t - 19, t + 1) if isf(H_[j][s])), default=np.nan) * 1.001
    if not isf(trig) or not isf(adr_t): return None
    for d in range(t + 1, min(T, t + 11)):
        o, h, l, c = O_[j][d], H_[j][d], L_[j][d], C_[j][d]
        if sk == "S1":
            lows = [L_[j][s] for s in range(d - 5, d) if isf(L_[j][s])]
            if not lows: continue
            raw = min(lows); risk = (trig - raw) / trig * 100
            if risk > 2.5 * adr_t: continue
            st = trig * (1 - 0.5 * adr_t / 100) if risk < 0.5 * adr_t else raw
            if not st < trig: continue
        if isf(o) and isf(h) and isf(c) and h >= trig and h > l:
            en = max(trig, o)
            if sk == "S1": return (d, en, st)
            return (d, en, en * (1 - 2 * adr_t / 100))
    return None


def entry_ref(t, j, adr_t, combo_open=False):
    """study 1 reference: next open, LOW3 (lowest low of t-2..t) with the 0.5 / 2.5 normal-day floor / ceiling. combo_open: study 3's
    fill test (open and close printed, not locked high = low) instead of this study's (open, high, close printed, high > low)."""
    T, O_, H_, L_, C_ = G_["T"], G_["O_"], G_["H_"], G_["L_"], G_["C_"]
    d = t + 1
    if d > T - 1 or not isf(adr_t): return None
    o, h, l, c = O_[j][d], H_[j][d], L_[j][d], C_[j][d]
    if combo_open:
        if not (isf(o) and isf(c)) or h == l: return None
    elif not (isf(o) and isf(c) and isf(h) and h > l): return None
    lows = [L_[j][s] for s in (t - 2, t - 1, t) if isf(L_[j][s])]
    if not lows: return None
    raw = min(lows); risk = (o - raw) / o * 100
    if risk > 2.5 * adr_t: return None
    st = o * (1 - 0.5 * adr_t / 100) if risk < 0.5 * adr_t else raw
    if not st < o: return None
    return (d, o, st)


def walk1(j, d, e, s0, a, xk, add, free, opt=False):
    T, O_, H_, L_, C_ = G_["T"], G_["O_"], G_["H_"], G_["L_"], G_["C_"]
    r = e - s0; cur = s0; units = 1.0; pnl = -e; basis = e; half = False; trail = False; hc = -np.inf; lastc = e
    last_u = d; pend_x = pend_a = added = False; tgt = e + 3 * r; ev = []; out = None
    Oj, Hj, Lj, Cj = O_[j], H_[j], L_[j], C_[j]
    for k in range(40):
        u = d + k
        if u > T - 1: break
        o, hi, lo, c = Oj[u], Hj[u], Lj[u], Cj[u]
        if not isf(c): continue
        if opt and k == 0 and lo <= s0 and c >= e:
            lo = np.nextafter(s0, np.inf); o = e if o <= s0 else o
        act = k >= free
        if xk == "X1" and trail:
            l5 = [Lj[s] for s in range(u - 5, u) if s >= 0 and isf(Lj[s])]
            if l5: cur = max(cur, min(l5))
        px = None
        if pend_x: px = o if isf(o) else c
        elif act and isf(o) and o <= cur: px = o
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
    if out is None: pnl += units * lastc; out = (last_u, lastc)
    ev.append((out[0], "exit", 1.0, out[1]))
    cost = 0.004 * basis
    return {"gross_pct": pnl / e * 100, "net_pct": (pnl - cost) / e * 100, "gross_R": pnl / r, "net_R": (pnl - cost) / r, "r": r, "ev": ev}


def boot(xs, n=2000, block=10, seed=11):
    xs = np.array([x for x in xs if isf(x)], float); D = xs.size
    if D < 2 * block: return None
    rng = np.random.default_rng(seed); nb = -(-D // block); st = rng.integers(0, D - block + 1, size=(n, nb)); ms = np.empty(n)
    for g in range(n):
        ix = np.concatenate([np.arange(s, s + block) for s in st[g]])[:D]; ms[g] = xs[ix].mean()
    m = float(xs.mean()); lo, hi = np.percentile(ms, [5, 95]); p = (1 + int(((ms - m) >= m).sum())) / (n + 1)
    return {"mean": m, "lo": float(lo), "hi": float(hi), "p": p}


def boot_ratio(h, e, n=2000, block=10, seed=11):
    h, e = np.asarray(h, float), np.asarray(e, float); D = h.size
    if D < 2 * block or e.sum() <= 0: return None
    rng = np.random.default_rng(seed); nb = -(-D // block); st = rng.integers(0, D - block + 1, size=(n, nb)); L = np.empty(n)
    for g in range(n):
        ix = np.concatenate([np.arange(s, s + block) for s in st[g]])[:D]; L[g] = h[ix].sum() / e[ix].sum()
    lo, hi = np.nanpercentile(L, [5, 95]); return {"lift": float(h.sum() / e.sum()), "lo": float(lo), "hi": float(hi)}


def per_day(ts, xs):
    acc = {}
    for t, x in zip(ts, xs): acc.setdefault(t, []).append(x)
    return [sum(acc[t]) / len(acc[t]) for t in sorted(acc)]


def bh(ps):
    m = len(ps); o = sorted(range(m), key=lambda i: ps[i]); q = [0.0] * m; run = 1.0
    for rank in range(m, 0, -1):
        i = o[rank - 1]; run = min(run, ps[i] * m / rank); q[i] = min(run, 1.0)
    return q


def account(trs, u0, risk=0.01, eq0=150000.0, cs=0.002):
    """wave_audit.py's own account loop (<= 6 open, <= 25% of equity, risk of previous-close equity, whole shares, 0.20% a side)"""
    T, C_ = G_["T"], G_["C_"]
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
                if kind == "half":
                    n = q["held"] // 2
                    if n > 0: g = n * px * f * (1 - cs); cash += g; q["got"] += g; q["held"] -= n
                elif kind == "exit":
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


# ====================================================================================================== my own group strength (plain loops)
def ret(AC, t, k): return AC[t] / AC[t - k] - 1


def above50(AC, t): return AC[t] > np.nanmean(AC[t - 49:t + 1], axis=0)


def group_eve(AC, AH, t, lab, Ut, Ut10):
    """one evening, one level. Returns per-stock arrays and per-group full values. Plain loops over groups and members."""
    N = lab.size; r60 = ret(AC, t, 60); r63 = ret(AC, t, 62); ab = above50(AC, t)
    mem = {}
    for j in np.where(Ut & (lab >= 0))[0]: mem.setdefault(int(lab[j]), []).append(int(j))
    full = {}; fin = {}
    for g, js in mem.items():
        f = [j for j in js if isf(r60[j])]; fin[g] = f
        if len(f) >= 5: full[g] = sum(r60[j] for j in f) / len(f)
    Gc = len(full)
    pct = np.full(N, np.nan); br = np.full(N, np.nan); inp = np.full(N, np.nan); top2 = np.zeros(N, bool)
    thr_w = np.full(N, np.nan); thr_b = np.full(N, np.nan)
    if Ut10 is not None:
        r60_10 = ret(AC, t - 10, 60); ab10 = above50(AC, t - 10); mem10 = {}
        for j in np.where(Ut10 & (lab >= 0))[0]: mem10.setdefault(int(lab[j]), []).append(int(j))
    for g, v in full.items():
        f = fin[g]; s = sum(r60[j] for j in f); n = len(f); fs = set(f)
        nab = sum(1 for k in mem[g] if ab[k]); nm = len(mem[g])                # group totals; each member subtracts itself
        if Ut10 is not None and g in mem10:
            m10 = mem10[g]; s10 = set(m10); f10 = [k for k in m10 if isf(r60_10[k])]; sf10 = set(f10)
            nab_w = sum(1 for k in m10 if ab10[k]); nab_b = sum(1 for k in f10 if ab10[k])
        else: f10 = []
        for j in mem[g]:
            own = j in fs
            loo = (s - (r60[j] if own else 0.0)) / (n - (1 if own else 0))
            below = sum(1 for g2, v2 in full.items() if g2 != g and v2 < loo)
            pct[j] = 100.0 * (1 + below) / Gc
            br[j] = 100.0 * (nab - (1 if ab[j] else 0)) / (nm - 1)
            if len(f10) >= 5:
                iw = j in s10; nw = len(m10) - iw                              # registered words: other liquid members on t-10
                if nw >= 4: thr_w[j] = br[j] - 100.0 * (nab_w - (1 if iw and ab10[j] else 0)) / nw
                ib = j in sf10; nb_ = len(f10) - ib                            # builder: others with a finite r60 on t-10
                if nb_ >= 4: thr_b[j] = br[j] - 100.0 * (nab_b - (1 if ib and ab10[j] else 0)) / nb_
    for g, js in mem.items():
        m = [j for j in js if isf(r63[j])]; sv = sorted(r63[j] for j in m)
        for j in m:
            lo = bisect.bisect_left(sv, r63[j]); hi = len(sv) - bisect.bisect_right(sv, r63[j])
            inp[j] = 100.0 * (1 + lo) / len(m); top2[j] = hi < 2
    return {"pct": pct, "br": br, "thr_w": thr_w, "thr_b": thr_b, "in_pct": inp, "top2": top2, "full": full, "nfin": {g: len(fin[g]) for g in fin}}


def pct_vec(AC, t, lab, Ut, G):
    """vectorised version of the same leave-one-out rank (my own; used for the 200 shuffles, checked against group_eve)"""
    r60 = ret(AC, t, 60); ok = Ut & (lab >= 0) & np.isfinite(r60); L = np.where(ok, lab, G)
    s = np.bincount(L, weights=np.where(ok, r60, 0.0), minlength=G + 1)[:G]; n = np.bincount(L, minlength=G + 1)[:G]
    cnt = n >= 5; Gc = int(cnt.sum()); lc = np.clip(lab, 0, G - 1); own = ok.astype(float)
    if Gc == 0: return np.full(lab.size, np.nan)
    loo = (s[lc] - np.where(ok, r60, 0.0)) / (n[lc] - own); v = np.where(n > 0, s / np.maximum(n, 1), np.nan); vals = np.sort(v[cnt])
    below = np.searchsorted(vals, loo, side="left") - (v[lc] < loo)
    return np.where(Ut & (lab >= 0) & cnt[lc], 100.0 * (1 + below) / Gc, np.nan)


def cells_of(f, rs, chg, Ut, AC, AH, t, thrust_key="thr_w"):
    p = f["pct"]; has = np.isfinite(p)
    near = AC[t] >= 0.90 * np.nanmax(AH[t - 59:t + 1], axis=0)
    rsf = np.isfinite(rs); ss = Ut & rsf & (rs >= 80); sn = Ut & rsf & (rs < 80); gs = Ut & has & (p > 80); gn = Ut & has & ~(p > 80)
    th = f[thrust_key]
    return {"SS_GS": ss & gs, "SS_GN": ss & gn, "SN_GS": sn & gs, "SN_GN": sn & gn, "GROUP_STRONG": gs, "GROUP_WEAK": Ut & has & (p <= 20),
            "LEADER_IN_LEADER": Ut & rsf & (rs >= 90) & f["top2"] & gs, "LAGGARD_IN_LEADER": gs & np.isfinite(f["in_pct"]) & (f["in_pct"] <= 50),
            "LEADER_IN_LAGGARD": Ut & rsf & (rs >= 90) & has & (p <= 40), "GROUP_THRUST": Ut & np.isfinite(th) & (th >= 25) & near,
            "RISING_STRENGTH": Ut & rsf & (rs >= 60) & (rs < 90) & np.isfinite(chg) & (chg >= 10) & has & (p > 60)}


HEAD = ("SS_GS", "SS_GN", "SN_GS", "SN_GN", "GROUP_STRONG", "GROUP_WEAK", "LEADER_IN_LEADER", "LAGGARD_IN_LEADER", "LEADER_IN_LAGGARD", "GROUP_THRUST", "RISING_STRENGTH")
SECO = ("SS_GS", "GROUP_STRONG", "GROUP_WEAK", "LEADER_IN_LEADER", "LAGGARD_IN_LEADER", "GROUP_THRUST", "RISING_STRENGTH")
LEVELS = ("industry", "sector", "sub_industry", "theme")


def my_labels(syms):
    """my own reading of today_slice.json (sector / ind / sub) and config/super_themes.json (first theme in file order)"""
    ts = json.loads((PUB / "today_slice.json").read_text()); cfg = json.loads((ROOT / "config" / "super_themes.json").read_text())
    rows = {r["s"]: r for r in ts["rows"]}; idx = {s: j for j, s in enumerate(syms)}; N = len(syms); out = {}
    for lvl, key in (("sector", "sector"), ("industry", "ind"), ("sub_industry", "sub")):
        names = sorted({r.get(key) for r in rows.values() if r.get(key)}); nid = {g: i for i, g in enumerate(names)}; lab = np.full(N, -1)
        for s, r in rows.items():
            if s in idx and r.get(key): lab[idx[s]] = nid[r[key]]
        out[lvl] = (lab, names)
    lab = np.full(N, -1); names = []; seen = {}
    for i, th in enumerate(cfg["themes"]):
        names.append(th["name"]); subs, inds = set(th.get("subs") or []), set(th.get("inds") or [])
        mem = {s for s, r in rows.items() if r.get("sub") in subs or r.get("ind") in inds} | set(th.get("symbols") or [])
        mem -= set(th.get("exclude_symbols") or [])
        for s in mem:
            if s in idx:
                j = idx[s]; seen[j] = seen.get(j, 0) + 1
                if lab[j] < 0: lab[j] = i
    out["theme"] = (lab, names)
    return out, sum(1 for v in seen.values() if v >= 2), set(rows), ts.get("session")


# ====================================================================================================== PART A: this study
t00 = time.time()
md5 = lambda p: hashlib.md5(Path(p).read_bytes()).hexdigest()
P = PF.load_panel(); bind(P); T, N = P.T, P.N; dates = list(P.dates); syms = list(P.syms); AC, AH = P.AC, P.AH
print(f"panel (panel_fixed) {T}x{N} {dates[0]}..{dates[-1]} ({time.time()-t00:.0f}s)", flush=True)
U, RS, STATE, SADR, adr_mis = score_all(P, 62)
tf = next(i for i, d in enumerate(dates) if d >= "2025-06-17"); tl = T - 1 - 39 - 10
SIG = [t for t in range(tf, tl + 1) if t in STATE]; t_from = tf - 20; t_late0 = SIG[int(len(SIG) * 0.6)]
print(f"signal {dates[SIG[0]]}..{dates[SIG[-1]]} ({len(SIG)}), late from {dates[t_late0]}; unscored in {dates[tf-40]}..{dates[-1]}: {sum(1 for t in range(tf-40, T) if t not in STATE)} ({time.time()-t00:.0f}s)", flush=True)
ADR = G_["ADR"]
print("\n== 0. frame")
chk("signal evenings", 301, len(SIG), "count")
chk("ADR (my own 20-session mean range) mismatches vs score_day (expect 0)", 0, adr_mis, "count")

LB, multi, in_map_syms, tax_date = my_labels(syms)
import build_cloud_daily as BCD
tax, themes, _ = BCD.taxonomy()
SIDX = {s: j for j, s in enumerate(syms)}
nm_ = lambda lvl, j: LB[lvl][1][LB[lvl][0][j]] if LB[lvl][0][j] >= 0 else None
same_tax = all((tax[s]["sector"] or None, tax[s]["industry"] or None, tax[s]["sub_industry"] or None) == (nm_("sector", SIDX[s]), nm_("industry", SIDX[s]), nm_("sub_industry", SIDX[s])) for s in tax if s in SIDX)
thm = {}
for i, (_, (nm, mem)) in enumerate(themes.items()):
    for s in mem:
        if s in SIDX and SIDX[s] not in thm: thm[SIDX[s]] = i
same_tax = same_tax and all(LB["theme"][0][j] == thm.get(j, -1) for j in range(N))
chk("my label reading equals build_cloud_daily.taxonomy for every symbol [1 = yes]", 1, int(same_tax), "count")

# ---------------------------------------------------------------- features and cells per level
CELL = {lvl: {c: np.zeros((T, N), bool) for c in (HEAD if lvl == "industry" else SECO)} for lvl in LEVELS}
THR_B_GT = np.zeros((T, N), bool)                    # GROUP_THRUST under the builder's t-10 reading (industry), for comparison
PCT = {lvl: np.full((T, N), np.nan) for lvl in LEVELS}; FULL_IND = {}
for t in range(t_from, T):
    if t not in STATE or (t - 10) not in STATE: continue
    chg = RS[t] - RS[t - 20]
    for lvl in LEVELS:
        lab = LB[lvl][0]; f = group_eve(AC, AH, t, lab, U[t], U[t - 10]); PCT[lvl][t] = f["pct"]
        cs = cells_of(f, RS[t], chg, U[t], AC, AH, t)
        for c in CELL[lvl]: CELL[lvl][c][t] = cs[c]
        if lvl == "industry":
            FULL_IND[t] = f["full"]; THR_B_GT[t] = cells_of(f, RS[t], chg, U[t], AC, AH, t, "thr_b")["GROUP_THRUST"]
    if t % 60 == 0: print(f"  features t={t} {dates[t]} ({time.time()-t00:.0f}s)", flush=True)
SS = np.zeros((T, N), bool)
for t in range(t_from, T):
    if t in STATE: SS[t] = U[t] & np.isfinite(RS[t]) & (RS[t] >= 80)
print(f"features done ({time.time()-t00:.0f}s)", flush=True)

# ---------------------------------------------------------------- rows, outcomes, controls
ev = X.events(P); EX = ev["expl"] & ev["valid"]
RT, RJ = [], []
for t in SIG:
    js = np.where(U[t])[0]; RT += [t] * js.size; RJ += list(js)
RT, RJ = np.array(RT), np.array(RJ); NR = RT.size; RI = np.full((T, N), -1); RI[RT, RJ] = np.arange(NR)
rsr = RS[RT, RJ]; DEC = np.where(np.isfinite(rsr), np.minimum(9, np.floor(rsr / 10)), -1).astype(int)
BAND = np.array([band(a) for a in SADR[RT, RJ]]); STI = np.array([("rising", "choppy", "falling").index(STATE[t]) for t in RT])
X20 = np.zeros(NR, bool); F20 = np.zeros(NR, bool)
for t in SIG:
    ii = np.where(RT == t)[0]; js = RJ[ii]
    X20[ii] = EX[t + 1:t + 21, js].any(axis=0); F20[ii] = np.nanmin(AC[t + 1:t + 21, js], axis=0) <= 0.85 * AC[t, js]
print(f"rows {NR} ({time.time()-t00:.0f}s)", flush=True)
chk("universe rows on signal evenings", J["_meta"]["universe_rows"], NR, "count")


def ctrl(y, key, ok=None):
    """{(t, key): mean of y over rows of that evening and key, 3+ rows}; key None = ALL"""
    acc = {}
    for i in range(NR):
        if ok is not None and not ok[i]: continue
        k = -2 if key is None else key[i]
        if k == -1: continue
        a = acc.setdefault((RT[i], k), [0.0, 0]); a[0] += float(y[i]); a[1] += 1
    return {k: v[0] / v[1] for k, v in acc.items() if v[1] >= (1 if key is None else 3)}


CX = {"ALL": ctrl(X20, None), "VOL": ctrl(X20, BAND), "STR": ctrl(X20, DEC)}
CF20 = {"STR": ctrl(F20, DEC)}


def expect(ii, C, kind):
    return np.array([C.get((RT[i], -2 if kind == "ALL" else (BAND[i] if kind == "VOL" else DEC[i])), np.nan) for i in ii])


def lift(ii, kind="STR", y=X20, C=None, rng_=True):
    ii = np.asarray(ii, int); C = C or CX[kind]; e = expect(ii, C, kind); ok = np.isfinite(e); ii, e = ii[ok], e[ok]
    if ii.size == 0: return None
    ts = sorted(set(RT[ii].tolist())); pos = {t: k for k, t in enumerate(ts)}; o = np.zeros(len(ts)); x = np.zeros(len(ts))
    for i, ei in zip(ii, e): o[pos[RT[i]]] += y[i]; x[pos[RT[i]]] += ei
    out = {"lift": float(o.sum() / x.sum()) if x.sum() > 0 else None, "n": int(ii.size), "obs": int(o.sum()), "exp": float(x.sum())}
    if rng_:
        b = boot_ratio(o, x)
        if b: out.update(lo=b["lo"], hi=b["hi"]); bb = boot(o - x); out["p"] = bb["p"] if bb else 1.0
        else: out["p"] = 1.0
    return out


# ---------------------------------------------------------------- trades on every row (plain loops)
REF = {"ok": np.zeros(NR, bool), "net_R": np.full(NR, np.nan), "gross_pct": np.full(NR, np.nan), "trade": [None] * NR}
WIDE = {"ok": np.zeros(NR, bool), "net_R": np.full(NR, np.nan), "gross_pct": np.full(NR, np.nan), "trade": [None] * NR}
for i in range(NR):
    t, j = int(RT[i]), int(RJ[i]); a = ADR[t, j]
    x = entry_ref(t, j, a)
    if x is not None:
        w = walk1(j, x[0], x[1], x[2], a, "X1", False, 0); REF["ok"][i] = True; REF["net_R"][i] = w["net_R"]; REF["gross_pct"][i] = w["gross_pct"]; REF["trade"][i] = (x, w["ev"], w["r"])
    x = entry_e1("S3", t, j, a)
    if x is not None and x[2] < x[1]:
        w = walk1(j, x[0], x[1], x[2], a, "X4", False, 3); WIDE["ok"][i] = True; WIDE["net_R"][i] = w["net_R"]; WIDE["gross_pct"][i] = w["gross_pct"]; WIDE["trade"][i] = (x, w["ev"], w["r"])
    if i % 50000 == 0: print(f"  trades row {i} ({time.time()-t00:.0f}s)", flush=True)
print(f"REF {int(REF['ok'].sum())} WIDE {int(WIDE['ok'].sum())} trades ({time.time()-t00:.0f}s)", flush=True)
CT = {rc: ctrl(TR["net_R"], DEC, TR["ok"]) for rc, TR in (("REF", REF), ("WIDE", WIDE))}
XS = {}
for rc, TR in (("REF", REF), ("WIDE", WIDE)):
    xs = np.full(NR, np.nan)
    for i in np.where(TR["ok"])[0]:
        c = CT[rc].get((RT[i], DEC[i])) if DEC[i] >= 0 else None
        if c is not None: xs[i] = TR["net_R"][i] - c
    XS[rc] = xs


def tstats(ii, rc):
    TR = REF if rc == "REF" else WIDE; ii = np.asarray([i for i in ii if TR["ok"][i]], int); o = {"fills": int(ii.size)}
    if ii.size == 0: return o
    o["net_R_per_trade"] = float(TR["net_R"][ii].mean()); xs = XS[rc][ii]; okx = np.isfinite(xs)
    o["xs_trade"] = float(xs[okx].mean()) if okx.any() else None
    o["xs_day"] = boot(per_day(RT[ii][okx].tolist(), xs[okx].tolist())) if okx.any() else None
    per = {}
    for i in ii: per[RJ[i]] = per.get(RJ[i], 0.0) + TR["gross_pct"][i]
    top = set(sorted(per, key=per.get, reverse=True)[:5]); keep = np.array([RJ[i] not in top for i in ii])
    o["net_R_without_top5"] = float(TR["net_R"][ii][keep].mean()) if keep.any() else None
    o["xs_trade_without_top5"] = float(xs[keep & okx].mean()) if (keep & okx).any() else None
    return o


def rows_of(M):
    ii = RI[M]; return np.sort(ii[ii >= 0])


def first_entries(M):
    F = np.zeros((T, N), bool)
    for t in SIG:
        for j in np.where(M[t])[0]:
            if not M[max(0, t - 20):t, j].any(): F[t, j] = True
    return F


# ---------------------------------------------------------------- 1. coverage
print("\n== 1. coverage")
CV = J["coverage"]
for lvl in LEVELS:
    chk(f"{lvl}: groups in map", CV["levels"][lvl]["groups"], len(LB[lvl][1]), "count")
    chk(f"{lvl}: share of rows with a label (%)", CV["levels"][lvl]["share_with_label_pct"], 100 * (LB[lvl][0][RJ] >= 0).mean(), "share")
    chk(f"{lvl}: share of rows with a counting group (%)", CV["levels"][lvl]["share_with_counting_group_pct"], 100 * np.isfinite(PCT[lvl][RT, RJ]).mean(), "share")
chk("stocks in two or more themes", CV["stocks_in_two_or_more_themes"], multi, "count")
inm = np.array([s in in_map_syms for s in syms])
chk("liquid symbols missing from the map", CV["universe_symbols_not_in_map"], len(set(RJ[~inm[RJ]].tolist())), "count")
chk("rows missing from the map (%)", CV["universe_rows_symbol_not_in_map_pct"], 100 * (~inm[RJ]).mean(), "share")
first = np.where(np.isfinite(P.C).any(axis=0), np.argmax(np.isfinite(P.C), axis=0), T)
t_new = next(i for i, d in enumerate(dates) if d > "2025-06-30"); newsym = first >= t_new
chk("symbols first printed after 30 Jun 2025", CV["symbols_first_print_after_2025_06_30"], int(newsym.sum()), "count")
chk("of them liquid on a signal evening", CV["of_them_in_universe_on_a_signal_evening"], len(set(RJ[newsym[RJ]].tolist())), "count")
chk("their share of stock-evenings (%)", CV["their_share_of_universe_rows_pct"], 100 * newsym[RJ].mean(), "share")

# ---------------------------------------------------------------- 2. leave-one-out on 30 sampled rows + cut store
print("\n== 2. leave-one-out on 30 random stock-evenings; cut-store look-ahead test")
import group_core as GCB                                          # builder's code: ONLY compared against
rng = np.random.default_rng(20261116); lab_i = LB["industry"][0]; samp = []
cand_rows = np.where(np.isfinite(PCT["industry"][RT, RJ]))[0]
for i in rng.choice(cand_rows, 30, replace=False):
    t, j = int(RT[i]), int(RJ[i]); r60 = AC[t] / AC[t - 60] - 1
    others = [k for k in range(N) if U[t, k] and lab_i[k] == lab_i[j] and k != j and isf(r60[k])]
    loo = sum(r60[k] for k in others) / len(others)                 # the stock's group without it
    vals = {}
    for k in range(N):
        if U[t, k] and lab_i[k] >= 0 and isf(r60[k]): vals.setdefault(lab_i[k], []).append(r60[k])
    cnt = {g: sum(v) / len(v) for g, v in vals.items() if len(v) >= 5}
    mine = 100 * (1 + sum(1 for g, v in cnt.items() if g != lab_i[j] and v < loo)) / len(cnt)
    fb = GCB.features(AC, AH, t, U[t], U[t - 10], lab_i, len(LB["industry"][1]), RS[t])
    incl = sum(r60[k] for k in others + ([j] if isf(r60[j]) else [])) / (len(others) + (1 if isf(r60[j]) else 0))
    samp.append({"t": dates[t], "s": syms[j], "plain": mine, "vectorised_own": float(PCT["industry"][t, j]), "builder": float(fb["pct60"][j]),
                 "loo_r60": loo, "with_stock_r60": incl, "builder_loo_r60": float(fb["r60_loo"][j])})
chk("30 rows: plain leave-one-out rank equals my group function (max abs diff)", 0, max(abs(x["plain"] - x["vectorised_own"]) for x in samp), "lift")
chk("30 rows: plain leave-one-out rank equals the builder's pct60 (max abs diff)", 0, max(abs(x["plain"] - x["builder"]) for x in samp), "lift")
chk("30 rows: leave-one-out group return equals the builder's (max abs diff)", 0, max(abs(x["loo_r60"] - x["builder_loo_r60"]) for x in samp), "lift")
print(f"    info: rows where including the stock would move its group return by > 1 point: {sum(1 for x in samp if abs(x['with_stock_r60'] - x['loo_r60']) > 0.01)} of 30")
vec_mis = 0
for t in SIG[::10]:
    pv = pct_vec(AC, t, lab_i, U[t], len(LB["industry"][1])); pl = PCT["industry"][t]
    vec_mis += int(((np.isfinite(pv) != np.isfinite(pl)) | (np.isfinite(pv) & (np.abs(np.nan_to_num(pv) - np.nan_to_num(pl)) > 1e-9))).sum())
chk("vectorised shuffle rank equals the plain group function (31 evenings, mismatches)", 0, vec_mis, "count")
CUT = {}
for tc in (SIG[40], SIG[160], SIG[280]):
    os.environ["STALK_UNTIL"] = dates[tc]; P2 = PF.load_panel(); del os.environ["STALK_UNTIL"]
    t2 = P2.T - 1; assert P2.dates[t2] == dates[tc]; idx2 = {s: k for k, s in enumerate(P2.syms)}; mp = np.array([idx2.get(s, -1) for s in syms])
    S2 = score_day(P2, t2); S2b = score_day(P2, t2 - 10); U2 = X.universe_mask(P2, t2, S2); U2b = X.universe_mask(P2, t2 - 10, S2b)
    S2c = score_day(P2, t2 - 20)
    lab2 = np.full(P2.N, -1)
    for j in range(N):
        if mp[j] >= 0: lab2[mp[j]] = lab_i[j]
    f2 = group_eve(P2.AC, P2.AH, t2, lab2, U2, U2b); c2 = cells_of(f2, S2["rs"], S2["rs"] - S2c["rs"], U2, P2.AC, P2.AH, t2)
    fb2 = GCB.features(P2.AC, P2.AH, t2, U2, U2b, lab2, len(LB["industry"][1]), S2["rs"])
    fbf = GCB.features(AC, AH, tc, U[tc], U[tc - 10], lab_i, len(LB["industry"][1]), RS[tc])
    k = mp >= 0
    # same universe (the full store's, mapped onto the cut panel): isolates the group / cell code from the inherited fund screen
    Uf2 = np.zeros(P2.N, bool); Uf2[mp[k]] = U[tc][k]; Uf2b = np.zeros(P2.N, bool); Uf2b[mp[k]] = U[tc - 10][k]
    g3 = group_eve(P2.AC, P2.AH, t2, lab2, Uf2, Uf2b); c3 = cells_of(g3, S2["rs"], S2["rs"] - S2c["rs"], Uf2, P2.AC, P2.AH, t2)
    fb3 = GCB.features(P2.AC, P2.AH, t2, Uf2, Uf2b, lab2, len(LB["industry"][1]), S2["rs"])
    fsym = int((A.fund_symbol_mask(P2)[mp[k]] != A.fund_symbol_mask(P)[k]).sum())
    same_u = {"pct60_mine": int(np.nansum(np.abs(g3["pct"][mp[k]] - PCT["industry"][tc][k]) > 1e-9) + (np.isfinite(g3["pct"][mp[k]]) != np.isfinite(PCT["industry"][tc][k])).sum()),
              "pct60_builder_code": int(np.nansum(np.abs(fb3["pct60"][mp[k]] - fbf["pct60"][k]) > 1e-9) + (np.isfinite(fb3["pct60"][mp[k]]) != np.isfinite(fbf["pct60"][k])).sum()),
              "thrust_builder_code": int(np.nansum(np.abs(fb3["thrust"][mp[k]] - fbf["thrust"][k]) > 1e-9)),
              "cells": int(sum((c3[c][mp[k]] != CELL["industry"][c][tc][k]).sum() for c in HEAD))}
    for kk, v in same_u.items(): chk(f"cut store at {dates[tc]}, same universe: {kk} differences vs the full store", 0, v, "count")
    mis = {"fund_screen_symbols_differing": fsym, "same_universe": same_u,"universe": int((U2[mp[k]] != U[tc][k]).sum()), "rs": int(np.nansum(np.abs(S2["rs"][mp[k]] - RS[tc][k]) > 1e-9)),
           "pct60_mine": int(np.nansum(np.abs(f2["pct"][mp[k]] - PCT["industry"][tc][k]) > 1e-9) + (np.isfinite(f2["pct"][mp[k]]) != np.isfinite(PCT["industry"][tc][k])).sum()),
           "pct60_builder_code": int(np.nansum(np.abs(fb2["pct60"][mp[k]] - fbf["pct60"][k]) > 1e-9) + (np.isfinite(fb2["pct60"][mp[k]]) != np.isfinite(fbf["pct60"][k])).sum()),
           "thrust_builder_code": int(np.nansum(np.abs(fb2["thrust"][mp[k]] - fbf["thrust"][k]) > 1e-9)),
           "cells": int(sum((c2[c][mp[k]] != CELL["industry"][c][tc][k]).sum() for c in HEAD)), "symbols_absent_in_cut": int((~k).sum())}
    CUT[dates[tc]] = mis
    chk(f"cut store at {dates[tc]}: rs differences vs the full store", 0, mis["rs"], "count")
    print(f"    info (inherited, frozen asym_core fund screen clause (c) reads the whole store): at {dates[tc]} fund-screen symbols differing {fsym}, universe rows differing {mis['universe']}, "
          f"so whole-pipeline differences: my pct60 {mis['pct60_mine']}, builder pct60 {mis['pct60_builder_code']} (incl. non-universe stocks), cells {mis['cells']}")
    del P2
bind(P)

# ---------------------------------------------------------------- 3. the 2x2, all cells, first entries
print(f"\n== 3. cells ({time.time()-t00:.0f}s)")
CE = J["cells"]; DG = J["diagnostic_after_registration"]; AMR = DG["all_member_rows"]
FE = {}; MINE = {}
order = [("industry", c) for c in HEAD] + [(None, "STOCK_STRONG")] + [(lvl, c) for lvl in ("sector", "sub_industry", "theme") for c in SECO]
for lvl, c in order:
    M = SS if lvl is None else CELL[lvl][c]; FE[(lvl, c)] = first_entries(M)
ps = []
for lvl, c in order:
    key = c if lvl is None else f"{lvl}|{c}"; ii = rows_of(FE[(lvl, c)])
    l_ = lift(ii); late = lift(ii[RT[ii] >= t_late0], rng_=False); rt = tstats(ii, "REF"); wt = tstats(ii, "WIDE")
    MINE[key] = {"n": int(ii.size), "lift": l_, "late": late, "REF": rt, "WIDE": wt, "lift_ALL": lift(ii, "ALL", rng_=False), "lift_VOL": lift(ii, "VOL", rng_=False)}
    ps.append(l_["p"] if l_ else 1.0)
qs = bh(ps)
for k_, (lvl, c) in enumerate(order):
    key = c if lvl is None else f"{lvl}|{c}"; m = MINE[key]; m["q"] = qs[k_]; ref = m["REF"]
    conds = [bool(m["lift"].get("lo") is not None and m["lift"]["lo"] > 1 and qs[k_] <= 0.10), bool(m["late"]["lift"] and m["late"]["lift"] > 1),
             bool(ref.get("xs_day") and ref["xs_day"]["lo"] > 0), bool(ref.get("xs_trade_without_top5") is not None and ref["xs_trade_without_top5"] > 0), m["n"] >= 60]
    m["support"] = all(conds); m["conds"] = conds
bad = {"n": 0, "lift": 0, "range": 0, "q": 0, "ref_xs_day": 0, "support": 0}
for lvl, c in order:
    key = c if lvl is None else f"{lvl}|{c}"; m, b = MINE[key], CE[key]; bx = b["rates"]["x20"]["lift_vs_STR"]
    if m["n"] != b["rates"]["first_entries"]: bad["n"] += 1; print(f"    MISMATCH n {key} {b['rates']['first_entries']} vs {m['n']}")
    if abs(m["lift"]["lift"] - bx["lift"]) > TOL["lift"]: bad["lift"] += 1; print(f"    MISMATCH lift {key} {bx['lift']} vs {m['lift']['lift']:.4f}")
    if abs(m["lift"].get("lo", 9) - bx.get("lo", 9)) > TOL["range"] or abs(m["lift"].get("hi", 9) - bx.get("hi", 9)) > TOL["range"]: bad["range"] += 1
    if abs(m["q"] - b["q_bh"]) > 0.01: bad["q"] += 1; print(f"    MISMATCH q {key} {b['q_bh']} vs {m['q']:.4f}")
    be = b["traded"]["REF"].get("excess_vs_STR_per_day")
    if be and m["REF"].get("xs_day") and abs(be["mean"] - m["REF"]["xs_day"]["mean"]) > TOL["Rday"]: bad["ref_xs_day"] += 1; print(f"    MISMATCH REF xs/day {key} {be['mean']} vs {m['REF']['xs_day']['mean']:.4f}")
    if m["support"] != b["support"].startswith("candidate"): bad["support"] += 1; print(f"    MISMATCH support {key}")
for k_, v in bad.items(): chk(f"all 33 cells + control: {k_} mismatches (expect 0)", 0, v, "count")
chk("cells with q <= 0.10 (own BH on own p)", J["_meta"]["fdr"]["cells_q_le_0.10"], sum(1 for q in qs if q <= 0.10), "count")
mycand = [c if lvl is None else f"{lvl}|{c}" for lvl, c in order if MINE[c if lvl is None else f"{lvl}|{c}"]["support"]]
chk("candidates under the registered rule equal the builder's 4 [1 = same]", 1, int(sorted(mycand) == sorted(J["_meta"]["candidates_for_forward_paper"])), "count")
print(f"    info: my candidates {mycand}")
for c in ("SS_GS", "SS_GN", "SN_GS", "SN_GN"):
    m = MINE[f"industry|{c}"]; b = CE[f"industry|{c}"]
    chk(f"first-entry {c}: lift vs same strength", b["rates"]["x20"]["lift_vs_STR"]["lift"], m["lift"]["lift"], "lift")
    chk(f"first-entry {c}: lift range lo", b["rates"]["x20"]["lift_vs_STR"]["lo"], m["lift"]["lo"], "range")
    chk(f"first-entry {c}: REF excess per day", b["traded"]["REF"]["excess_vs_STR_per_day"]["mean"], m["REF"]["xs_day"]["mean"], "Rday")
    chk(f"first-entry {c}: REF excess per day lo", b["traded"]["REF"]["excess_vs_STR_per_day"]["lo"], m["REF"]["xs_day"]["lo"], "range")
    chk(f"first-entry {c}: REF fills", b["traded"]["REF"]["fills"], m["REF"]["fills"], "count")
    chk(f"first-entry {c}: REF net R per trade", b["traded"]["REF"]["net_R_per_trade"], m["REF"]["net_R_per_trade"], "R")
    chk(f"first-entry {c}: WIDE fills", b["traded"]["WIDE"]["fills"], m["WIDE"]["fills"], "count")
    chk(f"first-entry {c}: WIDE net R per trade", b["traded"]["WIDE"]["net_R_per_trade"], m["WIDE"]["net_R_per_trade"], "R")
gt_b = rows_of(first_entries(THR_B_GT)).size
print(f"    info: GROUP_THRUST first entries under the registered words (t-10 breadth over all other liquid members) {MINE['industry|GROUP_THRUST']['n']}; under the builder's reading (others with a finite 60-session return on t-10) {gt_b}; builder {CE['industry|GROUP_THRUST']['rates']['first_entries']}")
print("  -- like for like (every member evening)")
AMINE = {}
for c in list(HEAD) + ["STOCK_STRONG"]:
    M = SS if c == "STOCK_STRONG" else CELL["industry"][c]; M2 = np.zeros((T, N), bool); M2[SIG] = M[SIG]; ii = rows_of(M2)
    AMINE[c] = {"rows": int(ii.size), "lift": lift(ii), "f20": lift(ii, y=F20, C=CF20["STR"], rng_=False), "REF": tstats(ii, "REF"), "WIDE": tstats(ii, "WIDE")}
    b = AMR[c]
    if c == "GROUP_THRUST":
        M3 = np.zeros((T, N), bool); M3[SIG] = THR_B_GT[SIG]; nb_ = rows_of(M3).size
        chk("all rows GROUP_THRUST: member evenings under the builder's t-10 reading", b["rows"], nb_, "count")
        print(f"    info: GROUP_THRUST member evenings under the registered words {ii.size} vs the builder's reading {nb_} (t-10 breadth counted only over members with a finite 60-session return): a {ii.size - nb_}-row wording deviation, 0 first entries")
        DEV_THRUST = {"words": int(ii.size), "builder": int(nb_)}
        continue
    chk(f"all rows {c}: member evenings", b["rows"], ii.size, "count")
    chk(f"all rows {c}: lift vs same strength", b["x20_lift_vs_STR"]["lift"], AMINE[c]["lift"]["lift"], "lift")
    if c in ("SS_GS", "SN_GS", "GROUP_STRONG", "LAGGARD_IN_LEADER", "SS_GN", "SN_GN"):
        chk(f"all rows {c}: lift range lo", b["x20_lift_vs_STR"]["lo"], AMINE[c]["lift"]["lo"], "range"); chk(f"all rows {c}: lift range hi", b["x20_lift_vs_STR"]["hi"], AMINE[c]["lift"]["hi"], "range")
        chk(f"all rows {c}: REF excess per trade", b["REF"]["excess_vs_STR_per_trade"], AMINE[c]["REF"]["xs_trade"], "R")
        chk(f"all rows {c}: WIDE excess per trade", b["WIDE"]["excess_vs_STR_per_trade"], AMINE[c]["WIDE"]["xs_trade"], "R")
chk("all rows GROUP_STRONG: 15% fall lift vs same strength", AMR["GROUP_STRONG"]["fall20_lift_vs_STR"]["lift"], AMINE["GROUP_STRONG"]["f20"]["lift"], "lift")
amr_clear = [c for c in AMINE if c != "STOCK_STRONG" and AMINE[c]["REF"].get("xs_day") and AMINE[c]["REF"]["xs_day"]["lo"] > 0]
chk("like for like: cells with REF excess per day clear of zero (report: none)", 0, len(amr_clear), "count")

# ---------------------------------------------------------------- 4. the first-entry artefact and the newly-liquid stocks
print(f"\n== 4. newly liquid ({time.time()-t00:.0f}s)")
SEAS = np.zeros(NR, bool)
for i in range(NR): SEAS[i] = bool(U[RT[i] - 20:RT[i], RJ[i]].all())
ARS = DG["all_rows_by_seasoning"]
chk("seasoned share of stock-evenings (%)", ARS["seasoned_share_pct"], 100 * SEAS.mean(), "share")
lsea, lnew = lift(np.where(SEAS)[0], rng_=False), lift(np.where(~SEAS)[0])
chk("all rows, liquid 20+ evenings: lift vs same strength (0.94x)", ARS["seasoned_x20_lift_vs_STR"]["lift"], lsea["lift"], "lift")
chk("all rows, just joined: lift vs same strength (1.48x)", ARS["new_x20_lift_vs_STR"]["lift"], lnew["lift"], "lift")
SEA = DG["first_entries_by_seasoning"]; FES = {}
for c in list(HEAD) + ["STOCK_STRONG"]:
    ii = rows_of(FE[(None, "STOCK_STRONG")] if c == "STOCK_STRONG" else FE[("industry", c)]); s_ = ii[SEAS[ii]]; n_ = ii[~SEAS[ii]]
    FES[c] = {"first_entries": int(ii.size), "new_share_pct": 100 * n_.size / max(1, ii.size), "seasoned": lift(s_, rng_=False), "new": lift(n_, rng_=False),
              "seasoned_lift_range": lift(s_), "seasoned_REF": tstats(s_, "REF")}
    chk(f"first entries {c}: seasoned lift", SEA[c]["seasoned"]["x20_lift_vs_STR"]["lift"], FES[c]["seasoned"]["lift"], "lift")
    chk(f"first entries {c}: new-to-list lift", SEA[c]["new_to_the_list"]["x20_lift_vs_STR"]["lift"], FES[c]["new"]["lift"], "lift")
    print(f"    info {c}: newly-liquid share of first entries {FES[c]['new_share_pct']:.1f}% (of all stock-evenings {100 * (~SEAS).mean():.1f}%); seasoned first entries lift {FES[c]['seasoned_lift_range']}")

# my own crossing definitions
TO = P.TO; MED = np.full((T, N), np.nan)
for u in range(19, T): MED[u] = np.nanmedian(TO[u - 19:u + 1], axis=0)
ever = np.zeros((T, N), int); run = np.zeros(N, int)
for u in range(T): ever[u] = run; run = run + U[u]               # liquid evenings strictly before u
GRP = {"turnover_crossers": np.zeros(NR, bool), "age_gate_new_listings": np.zeros(NR, bool), "back_on_the_list": np.zeros(NR, bool)}
for i in np.where(~SEAS)[0]:
    t, j = int(RT[i]), int(RJ[i])
    below = all(isf(MED[t - k, j]) and MED[t - k, j] < 500 for k in range(1, 21)) and MED[t, j] >= 500
    if below and ever[t, j] == 0 and np.isfinite(AC[t - 82, j]): GRP["turnover_crossers"][i] = True      # history long before: not an age gate
    elif ever[t, j] < 20 and first[j] >= t - 90: GRP["age_gate_new_listings"][i] = True
    else: GRP["back_on_the_list"][i] = True
GRP["turnover_crossers_any_history"] = np.array([(not SEAS[i]) and MED[RT[i], RJ[i]] >= 500 and all(isf(MED[RT[i] - k, RJ[i]]) and MED[RT[i] - k, RJ[i]] < 500 for k in range(1, 21)) for i in range(NR)])
GRP["first_20_liquid_evenings"] = ever[RT, RJ] < 20
GRP["seasoned_20plus"] = SEAS.copy()
pr20 = AC[RT, RJ] / AC[RT - 20, RJ] - 1; po20 = AC[RT + 20, RJ] / AC[RT, RJ] - 1
EXP = np.array([bool(EX[RT[i] - 19:RT[i] + 1, RJ[i]].any()) for i in range(NR)])
ALLROWS = np.arange(NR); allref = tstats(ALLROWS, "REF"); allwide = tstats(ALLROWS, "WIDE")
NEWX = {"label": "DESCRIPTIVE, NOT PRE-REGISTERED: measured by the audit after the study; no test, no verdict on an edge",
        "definitions": {"turnover_crossers": "20-session median turnover reaches Rs 5 crore on evening t after 20 sessions below it, the stock had prices 82+ sessions earlier (not a new listing), first evening ever in the liquid list",
                        "turnover_crossers_any_history": "20-session median turnover reaches Rs 5 crore after 20 sessions below (any history), in the list that evening, not liquid on all of the 20 evenings before",
                        "age_gate_new_listings": "newly in the list because a recent listing completed the 63 sessions of history the list needs (first print within 90 sessions)",
                        "back_on_the_list": "the rest of the stocks not liquid on all of the 20 evenings before (dropped out and came back)",
                        "first_20_liquid_evenings": "fewer than 20 evenings in the liquid list before evening t (the contamination test's definition)",
                        "seasoned_20plus": "in the liquid list on each of the 20 evenings before (the builder's 'seasoned')"},
        "all_rows": {"rows": NR, "x20_rate_pct": 100 * X20.mean(), "prior20_return_median_pct": 100 * float(np.nanmedian(pr20)), "next20_return_median_pct": 100 * float(np.nanmedian(po20)),
                     "explosion_in_prior_20_pct": 100 * EXP.mean(), "REF_net_R_per_trade": allref["net_R_per_trade"], "REF_net_R_without_top5": allref["net_R_without_top5"],
                     "WIDE_net_R_per_trade": allwide["net_R_per_trade"], "median_adr_pct": float(np.nanmedian(ADR[RT, RJ]))}, "groups": {}}
for g, m in GRP.items():
    ii = np.where(m)[0]
    if ii.size == 0: NEWX["groups"][g] = {"rows": 0}; continue
    la, lv, ls = lift(ii, "ALL"), lift(ii, "VOL"), lift(ii, "STR"); rt, wt = tstats(ii, "REF"), tstats(ii, "WIDE")
    NEWX["groups"][g] = {"rows": int(ii.size), "stocks": len(set(RJ[ii].tolist())), "share_of_rows_pct": 100 * ii.size / NR, "x20_rate_pct": 100 * X20[ii].mean(),
                         "lift_vs_all": la, "lift_vs_same_volatility": lv, "lift_vs_same_strength": ls,
                         "prior20_return_median_pct": 100 * float(np.nanmedian(pr20[ii])), "next20_return_median_pct": 100 * float(np.nanmedian(po20[ii])),
                         "explosion_in_prior_20_pct": 100 * EXP[ii].mean(), "median_rs": float(np.nanmedian(rsr[ii])), "median_adr_pct": float(np.nanmedian(ADR[RT[ii], RJ[ii]])),
                         "REF": {"fills": rt["fills"], "net_R_per_trade": rt.get("net_R_per_trade"), "net_R_without_top5": rt.get("net_R_without_top5"),
                                 "excess_vs_same_strength_per_trade": rt.get("xs_trade"), "excess_vs_same_strength_per_day": rt.get("xs_day"), "excess_without_top5": rt.get("xs_trade_without_top5")},
                         "WIDE": {"fills": wt["fills"], "net_R_per_trade": wt.get("net_R_per_trade"), "net_R_without_top5": wt.get("net_R_without_top5"),
                                  "excess_vs_same_strength_per_trade": wt.get("xs_trade"), "excess_vs_same_strength_per_day": wt.get("xs_day")}}
    q = NEWX["groups"][g]
    print(f"    {g:32s} rows {q['rows']:6d} stocks {q['stocks']:4d} x20 {q['x20_rate_pct']:.2f}% lift all {la['lift']:.2f} vol {lv['lift']:.2f} ({lv.get('lo',0):.2f}-{lv.get('hi',0):.2f}) str {ls['lift']:.2f} ({ls.get('lo',0):.2f}-{ls.get('hi',0):.2f}) "
          f"prior20 {q['prior20_return_median_pct']:+.1f}% next20 {q['next20_return_median_pct']:+.1f}% expl-prior {q['explosion_in_prior_20_pct']:.1f}% rs {q['median_rs']:.0f} adr {q['median_adr_pct']:.2f} | REF {rt['fills']} {rt.get('net_R_per_trade')} w/o5 {rt.get('net_R_without_top5')} xs {rt.get('xs_trade')} | WIDE {wt['fills']} {wt.get('net_R_per_trade')} w/o5 {wt.get('net_R_without_top5')}", flush=True)
# 2x2 first entries with newly-liquid stocks removed from cell AND control
SEA_C = ctrl(X20, DEC, SEAS)
NEWX["first_entry_2x2_seasoned_only"] = {}
for c in ("SS_GS", "SS_GN", "SN_GS", "SN_GN", "GROUP_STRONG", "LAGGARD_IN_LEADER", "STOCK_STRONG"):
    ii = rows_of(FE[(None, "STOCK_STRONG")] if c == "STOCK_STRONG" else FE[("industry", c)]); s_ = ii[SEAS[ii]]
    NEWX["first_entry_2x2_seasoned_only"][c] = {"first_entries_all": int(ii.size), "newly_liquid_share_pct": 100 * (1 - SEAS[ii].mean()),
                                               "lift_all_first_entries_vs_all_rows": (MINE[c] if c == "STOCK_STRONG" else MINE[f"industry|{c}"])["lift"],
                                               "lift_seasoned_first_entries_vs_seasoned_rows": lift(s_, C=SEA_C), "REF_seasoned": {k: FES[c]["seasoned_REF"].get(k) for k in ("fills", "net_R_per_trade", "xs_trade", "xs_day")}}
    q = NEWX["first_entry_2x2_seasoned_only"][c]; print(f"    {c}: newly-liquid {q['newly_liquid_share_pct']:.1f}% of first entries; seasoned-vs-seasoned lift {q['lift_seasoned_first_entries_vs_seasoned_rows']}")
NEWX["rows_newly_liquid_share_pct"] = 100 * (~SEAS).mean()

# ---------------------------------------------------------------- 6. placebo (own 200 shuffles)
print(f"\n== 6. placebo, own 200 shuffles ({time.time()-t00:.0f}s)", flush=True)
EXPS = expect(ALLROWS, CX["STR"], "STR")
Gi = len(LB["industry"][1])
def plc_stats(get_lab):
    gs_i, ss_i = [], []
    for t in SIG:
        p = pct_vec(AC, t, get_lab(t), U[t], Gi); g = U[t] & np.isfinite(p) & (p > 80)
        a = RI[t][g]; gs_i.append(a[a >= 0]); b = RI[t][g & (RS[t] >= 80)]; ss_i.append(b[b >= 0])
    gs_i, ss_i = np.concatenate(gs_i), np.concatenate(ss_i)
    lf = lambda ii: float(X20[ii][np.isfinite(EXPS[ii])].sum() / EXPS[ii][np.isfinite(EXPS[ii])].sum())
    return {"GROUP_STRONG_x20_lift_vs_STR": lf(gs_i), "SS_GS_x20_lift_vs_STR": lf(ss_i),
            "GROUP_STRONG_REF_excess_vs_STR_per_trade": float(np.nanmean(XS["REF"][gs_i])), "GROUP_STRONG_WIDE_excess_vs_STR_per_trade": float(np.nanmean(XS["WIDE"][gs_i]))}
real = plc_stats(lambda t: lab_i)
DECT = {t: np.where(np.isfinite(RS[t]), np.minimum(9, np.floor(RS[t] / 10)), -1).astype(int) for t in SIG}
shuf = {k: [] for k in real}
for s in range(1, 201):
    rng = np.random.default_rng(1000 + s); LS = {}
    for t in SIG:
        L = lab_i.copy(); d = DECT[t]
        for dd in range(10):
            js = np.where(U[t] & (d == dd))[0]
            if js.size: L[js] = lab_i[js][rng.permutation(js.size)]
        LS[t] = L
    v = plc_stats(lambda t: LS[t])
    for k in shuf: shuf[k].append(v[k])
    if s % 50 == 0: print(f"  shuffle {s} ({time.time()-t00:.0f}s)", flush=True)
PL = J["placebo"]; PLM = {}
for k in real:
    xs = np.array(shuf[k]); lo, mid, hi = np.percentile(xs, [5, 50, 95]); kind = "plc_l" if "lift" in k else "plc_r"
    PLM[k] = {"real": real[k], "p5": lo, "p50": mid, "p95": hi, "inside": bool(lo <= real[k] <= hi), "share_at_or_above": 100 * float((xs >= real[k]).mean())}
    chk(f"placebo {k}: real value", PL[k]["real_all_member_rows"], real[k], "lift" if "lift" in k else "R")
    chk(f"placebo {k}: shuffle 5th pct", PL[k]["placebo_p5"], lo, kind); chk(f"placebo {k}: shuffle 95th pct", PL[k]["placebo_p95"], hi, kind)
    chk(f"placebo {k}: inside-the-middle-90 verdict equal [1 = same]", 1, int(PLM[k]["inside"] == PL[k]["inside_middle_90"]), "count")

# ---------------------------------------------------------------- 8. account (own loop)
print(f"\n== 8. account ({time.time()-t00:.0f}s)", flush=True)
starts = [SIG[i] for i in range(0, min(150, len(SIG)), 15)]; ACJ = J["account"]
# my ranking of lanes
cand = [c for c in ("SS_GS", "SS_GN", "SN_GS", "SN_GN", "GROUP_WEAK", "LEADER_IN_LEADER", "LAGGARD_IN_LEADER", "LEADER_IN_LAGGARD", "GROUP_THRUST", "RISING_STRENGTH") if MINE[f"industry|{c}"]["REF"]["fills"] >= 60]
rk = lambda c: (0 if (MINE[f"industry|{c}"]["REF"]["xs_day"] and MINE[f"industry|{c}"]["REF"]["xs_day"]["lo"] > 0) else 1, -(MINE[f"industry|{c}"]["REF"]["xs_day"]["mean"] if MINE[f"industry|{c}"]["REF"]["xs_day"] else -1e9))
myrank = sorted(cand, key=rk)
chk("account lanes ranked in advance: my top two equal the builder's [1 = same]", 1, int(myrank[:2] == ACJ["ranking"][:2]), "count")
def lane_of(F, rc):
    TR = REF if rc == "REF" else WIDE; out = []
    for i in rows_of(F):
        if not TR["ok"][i]: continue
        (d, e, s0), evs, r = TR["trade"][i]; t, j = int(RT[i]), int(RJ[i]); to = np.nanmedian(P.TO[max(0, t - 19):t + 1, j])
        out.append({"j": j, "d": d, "t": t, "e": e, "r": e - s0, "f": P.C[d, j] / P.AC[d, j], "rank": (-np.nan_to_num(RS[t, j], nan=-1), -np.nan_to_num(to, nan=-1)),
                    "ev": sorted(evs, key=lambda x: (x[0], {"add": 0, "half": 1, "exit": 2}[x[1]]))})
    return out
ACCM = {}
for lane, F, rc in (("STOCK_STRONG", FE[(None, "STOCK_STRONG")], "WIDE"), ("SN_GS", FE[("industry", "SN_GS")], "REF"), ("LAGGARD_IN_LEADER", FE[("industry", "LAGGARD_IN_LEADER")], "REF")):
    L_ = lane_of(F, rc); full = account(L_, SIG[0] + 1); per = {}
    for x in full["trades"]: per[x["j"]] = per.get(x["j"], 0.0) + x["pnl"]
    ranked = sorted(per, key=per.get, reverse=True)
    wo = {k: account([z for z in L_ if z["j"] not in set(ranked[:k])], SIG[0] + 1)["ret"] for k in (3, 5, 10)}
    runs = [account([z for z in L_ if z["t"] >= s], s + 1) for s in starts]; rr = [x["ret"] for x in runs]
    b = ACJ["lanes"][lane][rc]; sd = b["start_dates"]
    chk(f"account {lane} {rc}: full-run return %", b["return_pct"], full["ret"], "acct"); chk(f"account {lane} {rc}: max drawdown %", b["max_drawdown_pct"], full["dd"], "acct")
    chk(f"account {lane} {rc}: trades", b["trades"], len(full["trades"]), "count")
    for k in (3, 5, 10): chk(f"account {lane} {rc}: without top {k}", b[f"without_top{k}"]["return_pct"], wo[k], "acct")
    chk(f"account {lane} {rc}: ten starts median", sd["median_pct"], float(np.median(rr)), "acct")
    chk(f"account {lane} {rc}: ten starts worst", sd["worst_pct"], min(rr), "acct"); chk(f"account {lane} {rc}: ten starts best", sd["best_pct"], max(rr), "acct")
    chk(f"account {lane} {rc}: worst drawdown over starts", sd["worst_drawdown_pct"], min(x["dd"] for x in runs), "acct")
    ACCM[f"{lane}|{rc}"] = {"full": full["ret"], "dd": full["dd"], "median": float(np.median(rr)), "worst": min(rr), "best": max(rr), "without": wo}
s0 = starts[0]; js = np.where(U[s0])[0]; p0 = P.AO[s0 + 1, js]; ok = np.isfinite(p0); last = p0.copy()
for u in range(s0 + 1, T): c = P.AC[u, js]; last = np.where(np.isfinite(c), c, last)
chk("holding every liquid stock from the first start (%)", ACJ["hold_every_stock"][dates[s0]]["return_pct"], 100 * (np.mean((last / p0)[ok]) - 1), "acct")

# ---------------------------------------------------------------- 9. persistence (own)
print("\n== 9. persistence")
def top_set(t):
    f = FULL_IND.get(t)
    if f is None: return None, None
    v = list(f.values()); return set(g for g, x in f.items() if 100 * (1 + sum(1 for y in v if y < x)) / len(v) > 80), set(f)
for lag, claim in ((20, J["description"]["persistence"]["after_20"]["still_top_fifth_pct"]), (60, J["description"]["persistence"]["after_60"]["still_top_fifth_pct"])):
    kept = tot = 0
    for t in SIG:
        if t + lag > T - 1: continue
        a, ca = top_set(t); b, cb = top_set(t + lag)
        if a is None or b is None: continue
        a = a & cb; tot += len(a); kept += len(a & b)
    chk(f"persistence: top-fifth industries still top-fifth after {lag} sessions (%)", claim, 100 * kept / tot, "share")

# ====================================================================================================== PART B: ride the wave (same loader)
print(f"\n== 5a. contamination: ride the wave ({time.time()-t00:.0f}s)", flush=True)
CONT = {"threshold": "material = a headline lift or rate moving by 10% or more of its value, or a net R per trade moving by 0.05R or more or changing sign", "studies": {}}
def headline_wave(sig_list, label):
    """ride-the-wave headline cells on a list of (t, j) first entries (plain loops)"""
    out = {"first_entries": len(sig_list)}
    ok = [(t, j) for t, j in sig_list if fillable(t + 1, j)]; win = fal = 0
    for t, j in ok:
        e = G_["O_"][j][t + 1]; cl = [G_["C_"][j][t + 1 + k] for k in range(40) if t + 1 + k <= T - 1 and isf(G_["C_"][j][t + 1 + k])]
        win += any(c >= 1.2 * e for c in cl); fal += any(c <= 0.85 * e for c in cl)
    out["next_open_entries"] = len(ok); out["winners_close20_pct"] = 100 * win / max(1, len(ok)); out["fallers_close15_pct"] = 100 * fal / max(1, len(ok))
    for cid, sk, xk in (("E1S1X1A0", "S1", "X1"), ("E1S3X4A0", "S3", "X4")):
        nr, gp, js_ = [], [], []
        for t, j in sig_list:
            x = entry_e1(sk, t, j, ADR[t, j])
            if x is None or not x[2] < x[1]: continue
            w = walk1(j, x[0], x[1], x[2], ADR[t, j], xk, False, 3 if sk == "S3" else 0); nr.append(w["net_R"]); gp.append(w["gross_pct"]); js_.append(j)
        per = {}
        for j, g in zip(js_, gp): per[j] = per.get(j, 0.0) + g
        top = set(sorted(per, key=per.get, reverse=True)[:5]); keep = [x for x, j in zip(nr, js_) if j not in top]
        out[cid] = {"fills": len(nr), "net_R_per_trade": float(np.mean(nr)) if nr else None, "net_R_without_top5": float(np.mean(keep)) if keep else None}
    return out
ev_w = ev; Xc = X.precompute(P, ev_w); Cx = K.context(P, Xc, CF.jl(CF.FEEDS / "deals.jsonl"), CF.jl(CF.FEEDS / "insider.jsonl"))
capw = T - 1 - 39 - 10; MW = {"C3R": np.zeros((T, N), bool), "OWNER_COMBO": np.zeros((T, N), bool)}
for t in range(K.T_STAGE0, capw + 1):
    if t not in STATE: continue
    S = score_day(P, t); Ut = X.universe_mask(P, t, S); f, _ = K.evening_flags(P, t, S, Ut, Cx)
    MW["C3R"][t] = f["C3R"]; MW["OWNER_COMBO"][t] = K.pool_member(f, "OWNER_COMBO")
EVW = [t for t in range(K.T_STAGE0 + K.GAP, capw + 1) if t in STATE]
RW = json.loads((DATA / "ride_the_wave.json").read_text())
for p in ("C3R", "OWNER_COMBO"):
    sig_ = [(t, int(j)) for t in EVW for j in np.where(MW[p][t])[0] if not any(MW[p][s, j] for s in range(t - 20, t) if s >= K.T_STAGE0)]
    chk(f"ride the wave {p}: first entries", RW["_meta"]["first_entries"][p], len(sig_), "count")
    new = [(t, j) for t, j in sig_ if ever[t, j] < 20]; uns = [(t, j) for t, j in sig_ if not U[t - 20:t, j].all()]
    keep = [(t, j) for t, j in sig_ if ever[t, j] >= 20]
    a, b = headline_wave(sig_, p), headline_wave(keep, p)
    for cid in ("E1S1X1A0", "E1S3X4A0"): chk(f"ride the wave {p} {cid}: net R per trade (all)", RW["part2_grid"]["cells"][p][cid]["net_R_per_trade"], a[cid]["net_R_per_trade"], "R")
    CONT["studies"][f"ride_the_wave|{p}"] = {"first_entries": len(sig_), "in_first_20_liquid_evenings": len(new), "share_pct": 100 * len(new) / len(sig_),
                                            "not_liquid_on_all_20_before": len(uns), "share_not_seasoned_pct": 100 * len(uns) / len(sig_), "all": a, "without_newly_liquid": b}
    print(f"    {p}: {len(new)} of {len(sig_)} in first 20 liquid evenings ({100*len(new)/len(sig_):.1f}%); unseasoned {len(uns)}; all {a}; without {b}", flush=True)

# ====================================================================================================== PART C: study 3 (its own loader)
print(f"\n== 5b. contamination: study 3, combined factors (stalk_core.load_panel) ({time.time()-t00:.0f}s)", flush=True)
CFJ = json.loads((DATA / "combo_factors.json").read_text())
del CELL, PCT
P0 = stalk_core.load_panel(); bind(P0); T0_, N0 = P0.T, P0.N; ADR0 = G_["ADR"]
U0, RS0, ST0, SADR0, _ = score_all(P0, 62)
ev0 = X.events(P0); EX0 = ev0["expl"] & ev0["valid"]; Xc0 = X.precompute(P0, ev0)
C0 = K.context(P0, Xc0, CF.jl(CF.FEEDS / "deals.jsonl"), CF.jl(CF.FEEDS / "insider.jsonl"))
ever0 = np.zeros((T0_, N0), int); run = np.zeros(N0, int)
for u in range(T0_): ever0[u] = run; run = run + U0[u]
MC = {p: np.zeros((T0_, N0), bool) for p in ("OWNER_COMBO", "C3R", "PI")}
for t in range(K.T_STAGE0, T0_):
    if t not in ST0: continue
    S = score_day(P0, t); f, _ = K.evening_flags(P0, t, S, U0[t], C0)
    for p in MC: MC[p][t] = K.pool_member(f, p)
EVC = [t for t in range(K.T_STAGE0 + K.GAP, T0_ - 20) if t in ST0]
# per-evening controls (plain and same-volatility band) for x20
CTR0 = {}
for t in EVC:
    js = np.where(U0[t])[0]; x = EX0[t + 1:t + 21, js].any(axis=0); bd = np.array([band(a) for a in SADR0[t, js]])
    CTR0[t] = (float(x.mean()), {b: float(x[bd == b].mean()) for b in set(bd.tolist()) if b >= 0 and (bd == b).sum() >= 3})
def headline_combo(sig_):
    o = {"first_entries": len(sig_)}
    x = [bool(EX0[t + 1:t + 21, j].any()) for t, j in sig_]; o["x20_rate_pct"] = 100 * float(np.mean(x))
    ep = [CTR0[t][0] for t, j in sig_]; o["x20_lift_vs_all"] = float(sum(x) / sum(ep))
    m = [(xx, CTR0[t][1].get(band(SADR0[t, j]))) for (t, j), xx in zip(sig_, x)]; m = [(a, b) for a, b in m if b is not None]
    o["x20_lift_vs_same_volatility"] = float(sum(a for a, b in m) / sum(b for a, b in m))
    capo, capb = T0_ - 1 - A.HORIZON, T0_ - 1 - 39 - 10
    for nm, sk in (("open", None), ("bs20", "S1")):
        nr, gp, js_ = [], [], []
        for t, j in sig_:
            if t > (capo if sk is None else capb): continue
            a = SADR0[t, j]
            x_ = entry_ref(t, j, a, combo_open=True) if sk is None else entry_e1("S1", t, j, a)
            if x_ is None: continue
            w = walk1(j, x_[0], x_[1], x_[2], a, "X1", False, 0); nr.append(w["net_R"]); gp.append(w["gross_pct"]); js_.append(j)
        per = {}
        for j, g in zip(js_, gp): per[j] = per.get(j, 0.0) + g
        top = set(sorted(per, key=per.get, reverse=True)[:5]); kp = [v for v, j in zip(nr, js_) if j not in top]
        o[nm] = {"trades": len(nr), "net_R_per_trade": float(np.mean(nr)) if nr else None, "net_R_without_top5": float(np.mean(kp)) if kp else None}
    return o
for p in ("OWNER_COMBO", "C3R", "PI"):
    fr = K.pool_from(p, C0); M = MC[p].copy(); M[:fr] = False
    sig_ = [(t, int(j)) for t in EVC if t >= fr + K.GAP for j in np.where(M[t])[0] if not M[t - 20:t, j].any()]
    pj = CFJ["pools"][p]; chk(f"study 3 {p}: first entries", pj["n"], len(sig_), "count")
    a = headline_combo(sig_)
    chk(f"study 3 {p}: x20 lift vs all", pj["rates"]["whole"]["x20"]["lift"]["lift"], a["x20_lift_vs_all"], "lift")
    chk(f"study 3 {p}: x20 lift vs same volatility", pj["rates"]["whole"]["x20"]["lift_matched"]["lift"], a["x20_lift_vs_same_volatility"], "lift")
    chk(f"study 3 {p}: bs20 trades", pj["R"]["bs20"]["whole"]["pess"]["trades"], a["bs20"]["trades"], "count")
    chk(f"study 3 {p}: bs20 net R per trade", pj["R"]["bs20"]["whole"]["pess"]["net_per_trade"], a["bs20"]["net_R_per_trade"], "R")
    chk(f"study 3 {p}: open trades", pj["R"]["open"]["whole"]["pess"]["trades"], a["open"]["trades"], "count")
    chk(f"study 3 {p}: open net R per trade", pj["R"]["open"]["whole"]["pess"]["net_per_trade"], a["open"]["net_R_per_trade"], "R")
    new = [(t, j) for t, j in sig_ if ever0[t, j] < 20]; uns = [(t, j) for t, j in sig_ if not U0[t - 20:t, j].all()]; keep = [(t, j) for t, j in sig_ if ever0[t, j] >= 20]
    b = headline_combo(keep)
    CONT["studies"][f"study3|{p}"] = {"first_entries": len(sig_), "in_first_20_liquid_evenings": len(new), "share_pct": 100 * len(new) / len(sig_),
                                     "not_liquid_on_all_20_before": len(uns), "share_not_seasoned_pct": 100 * len(uns) / len(sig_), "all": a, "without_newly_liquid": b}
    print(f"    {p}: {len(new)} of {len(sig_)} new ({100*len(new)/len(sig_):.1f}%); unseasoned {len(uns)}; all {a}; without {b}", flush=True)
for k, v in CONT["studies"].items():
    a, b = v["all"], v["without_newly_liquid"]; mat = []
    for key in ("x20_lift_vs_all", "x20_lift_vs_same_volatility", "x20_rate_pct", "winners_close20_pct", "fallers_close15_pct"):
        if key in a and a[key] and b.get(key) is not None and abs(b[key] - a[key]) >= 0.10 * abs(a[key]): mat.append(key)
    for key in ("open", "bs20", "E1S1X1A0", "E1S3X4A0"):
        if key in a and a[key].get("net_R_per_trade") is not None and b[key].get("net_R_per_trade") is not None:
            x0, x1 = a[key]["net_R_per_trade"], b[key]["net_R_per_trade"]
            if abs(x1 - x0) >= 0.05 or (x0 > 0) != (x1 > 0): mat.append(key)
    v["material_changes"] = mat
    print(f"    {k}: material changes {mat}")

# ====================================================================================================== registration, MD, extra JSON
print("\n== 10. registration")
pr = ROOT / "design" / "RS_GROUP_STRENGTH_PREREG_2026-11-16.md"
chk("registration md5 unchanged [1 = 6932ef44...]", 1, int(md5(pr) == "6932ef44f65fec94dba754aa59456841" == J["_meta"]["prereg_md5"]), "count")
chk("registration saved before the run started [1 = yes]", 1, int(J["_meta"]["prereg_modified_utc"] < J["_meta"]["run_started_utc"]), "count")
for nm, p_ in (("asym_core", "asym_core.py"), ("combo_core", "combo_core.py"), ("wave_core", "wave_core.py"), ("explosion_core", "explosion_core.py"), ("group_core", "group_core.py")):
    chk(f"{nm} md5 equals the run's [1 = yes]", 1, int(md5(ROOT / "web" / "tools" / p_) == J["_meta"][f"{nm}_md5"]), "count")
chk("every result EXPLORATORY [1 = yes]", 1, int(J["_meta"]["status"].startswith("EXPLORATORY")), "count")
chk("no tier word in the JSON (EDGE / LEAD / MAKES MONEY / BEATS RANDOM) [count]", 0, len(re.findall(r'"tier"|MAKES MONEY|BEATS RANDOM', json.dumps(J))), "count")
chk("diagnostic labelled as added after registration [1 = yes]", 1, int("after the registered results" in J["diagnostic_after_registration"]["note"]), "count")

extra = {"_meta": {"built_by": "tools/research/rs_group_audit.py", "status": NEWX["label"], "audited": "design/data/rs_group_strength.json",
                   "built_at_utc": time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()), "loader": "panel_fixed.load_panel (study 3 contamination on stalk_core.load_panel, its own loader)"},
         "newly_liquid": NEWX, "contamination": CONT, "account_median_start": {k: v for k, v in ACCM.items()}, "cut_store": CUT,
         "group_thrust_member_evenings_words_vs_builder": DEV_THRUST}
def clean(o):
    if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.bool_, bool)): return bool(o)
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (float, np.floating)): return None if not np.isfinite(o) else round(float(o), 4)
    return o
OUTX.write_text(json.dumps(clean(extra), indent=1), encoding="utf-8"); print(f"wrote {OUTX}")
print(f"\nTOTAL: {NPASS[0]} PASS, {len(FAILS)} FAIL ({time.time()-t00:.0f}s)")
for f_ in FAILS: print("  FAIL:", f_)
if len(sys.argv) > 1 and not sys.argv[1].startswith("--"):
    Path(sys.argv[1]).write_text(json.dumps({"pass": NPASS[0], "fail": FAILS, "checks": LOG, "mine_cells": clean({k: {"n": v["n"], "lift": v["lift"], "q": v["q"], "support": v["support"], "conds": v["conds"], "REF": v["REF"]} for k, v in MINE.items()}),
                                             "all_rows": clean(AMINE), "placebo": clean(PLM), "samples": samp, "first_entries_seasoning": clean(FES), "account": clean(ACCM)}, indent=1, default=str))
