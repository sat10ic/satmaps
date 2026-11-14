#!/usr/bin/env python3
"""Independent audit of the follow-up tests A1-A3 (14 Nov 2026) and the who-is-buying paper lanes. Usage, from SatMaps/:
BHAV=<folder> python3 tools/research/followup_audit.py

Own code, NOT the builder's (followup_core.py / followup_tests.py are not imported): the universe, C3R, VCP2 / VCP3, PI, PS_FII, first
entry, the three standing buy-stops (vectorised over stocks, own loop over the 10 order sessions), the trade walk and HALF3_TRAIL
(tools/research/asym_audit.py's walk / half3_trail), the optimistic fill-day bound (combo_audit.py's patch), both controls, the PI
trigger / risen measure, and every A2 trade with its three floors (asym_audit.py's loop). From the builder's side it uses only
stalk_core.load_panel / score_day (audited loader and scorer), explosion_core's EXPLOSION-free parts are not needed, and asym_core.boot
for the 90% ranges (applied to MY per-day series, so ranges can be compared to the JSON exactly; my own bootstrap is printed beside it).
combo_core / paper_ledger_who are imported only in part B, to compare the builder's lane membership with mine.

Prints claimed vs mine and PASS / FAIL. Tolerances: counts exact; rates 0.05 percentage points; R and % of entry 0.005; range bounds 0.005
(same bootstrap routine on my series); shares 0.05 pp."""
import bisect, json, sys, time, warnings
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(ROOT / "tools" / "research"))
from stalk_core import load_panel, score_day, DATA, PUB
import asym_core as A                       # boot only (and universe for one cross-check)
from asym_audit import walk, half3_trail, type_of, my_boot as _mb


def my_boot(xs):
    xs = np.asarray([x for x in xs if np.isfinite(x)], float)
    return _mb(xs) if xs.size >= 20 else (float(xs.mean()) if xs.size else np.nan, np.nan, np.nan)
warnings.simplefilter("ignore", RuntimeWarning); np.seterr(all="ignore")
J = json.loads((DATA / "followup_tests.json").read_text(encoding="utf-8"))
FEEDS = DATA / "feeds"
FAILS, NCHK = [], [0]


def chk(name, claimed, mine, kind):
    tol = {"count": 0, "rate": 0.05, "R": 0.005, "pct": 0.005, "bool": 0}[kind]
    if kind == "bool": ok = bool(claimed) == bool(mine)
    else: ok = claimed is not None and mine is not None and np.isfinite(mine) and abs(float(claimed) - float(mine)) <= tol + 1e-9
    NCHK[0] += 1
    if not ok: FAILS.append(name)
    ms = mine if (mine is None or isinstance(mine, (bool, np.bool_))) else round(float(mine), 4)
    print(f"  {'PASS' if ok else 'FAIL'}  {name:86s} claimed {claimed!s:>10}  mine {ms!s:>10}", flush=True)


def chk_rng(name, cb, mb):
    """range from the JSON vs asym_core.boot on my per-day series"""
    if not cb or not mb: chk(name + " (range present)", bool(cb), bool(mb), "bool"); return
    chk(name + " mean", cb["mean"], mb["mean"], "R"); chk(name + " lo", cb["lo"], mb["lo"], "R"); chk(name + " hi", cb["hi"], mb["hi"], "R")


t00 = time.time()
P = load_panel(); T, N = P.T, P.N; dates = list(P.dates); syms = list(P.syms)
AO, AH, AL, AC, C, RET, V = P.AO, P.AH, P.AL, P.AC, P.C, P.RET, P.V
Oc, Hc, Lc, Cc = (X_.T.tolist() for X_ in (AO, AH, AL, AC))
print(f"panel {T}x{N} {dates[0]}..{dates[-1]} ({time.time()-t00:.0f}s)")

# ======================================================================== 0. registration integrity
import hashlib
print("0. REGISTRATION")
pr = ROOT / "design" / "FOLLOWUP_TESTS_PREREG_2026-11-14.md"
chk("prereg md5 == 0354650095842848e8cd25adccb73fff", True, hashlib.md5(pr.read_bytes()).hexdigest() == "0354650095842848e8cd25adccb73fff", "bool")
m = J["_meta"]; chk("JSON prereg_modified_utc < run_started_utc", True, m["prereg_modified_utc"] < m["run_started_utc"], "bool")
import datetime as _dt
mt = _dt.datetime.fromtimestamp(pr.stat().st_mtime, _dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
chk("prereg file mtime now == JSON prereg_modified_utc (file untouched since)", True, mt == m["prereg_modified_utc"], "bool")
chk("asym_core md5 in JSON == frozen", True, m["asym_core_md5"] == "a2d047777fffb92da615d2a8d8595ea2", "bool")
bad_expl = []
def walk_expl(node, path):
    if isinstance(node, dict):
        if ("orders" in node and "first_entries" in node) or ("variants" in node and "trades" in node):
            if "EXPLORATORY" not in str(node.get("exploratory", "")): bad_expl.append(path)
        for k, v in node.items(): walk_expl(v, path + "/" + k)
walk_expl(J, "")
chk("result blocks without the EXPLORATORY label", 0, len(bad_expl), "count")
txt = json.dumps(J)
chk("JSON keys named tier / tiers", 0, txt.count('"tier"') + txt.count('"tiers"'), "count")
chk("'MAKES MONEY' only inside the EXPLORATORY label", txt.count("EXPLORATORY: the hypothesis"), txt.count("MAKES MONEY"), "count")

# ======================================================================== universe (asym_audit's own definition) + raw close Rs 20
AM = json.loads((DATA / "asym_map.json").read_text(encoding="utf-8"))
FSET = set(AM["_meta"]["universe"]["fund_symbol_lists"]["rule_list"]); fundsym = np.array([s in FSET for s in syms])
rng_all = (AH - AL) / AC
U0 = np.zeros((T, N), bool); ADR = np.full((T, N), np.nan); STATE = {}; SC = {}
for t in range(126, T):
    S = score_day(P, t)
    if S is None: continue
    mf = np.nanmedian(rng_all[max(0, t - 249):t + 1], axis=0); fund = np.isfinite(mf) & (mf < 0.004)
    U0[t] = S["liq"] & ~fund & ~fundsym; ADR[t] = S["adr"]; STATE[t] = S["state"]
    SC[t] = {k: S[k] for k in ("rs", "below", "coil")}
U = U0 & (C >= 20)
diff = 0
for t in (200, 300, 400, T - 1):
    S = score_day(P, t); diff += int((U0[t] != A.universe(P, t, S)).sum())
chk("my universe vs asym_core.universe on 4 sample evenings (stock-evenings differing)", 0, diff, "count")
print(f"universe done ({time.time()-t00:.0f}s)")

# ======================================================================== A2 (own trade loop, three floors)
print("A2. STOP FLOOR")
T_FIRST, T_LAST = 126, T - 42
VAR = {"F05": (0.5, 0.0), "F10": (1.0, 0.0), "P35": (0.5, 3.5)}
first = np.array([int(np.argmax(np.isfinite(C[:, j]))) if np.isfinite(C[:, j]).any() else T for j in range(N)])
cols = {k: [] for k in ("t", "j", "coil", "rlow3", "rs", "ty", "r5")}
VV = {v: {k: [] for k in ("risk", "hit3", "st3", "gross", "cost")} for v in VAR}
win = []
for t in range(T_FIRST, T_LAST + 1):
    if t not in STATE: continue
    win.append(t); js = np.where(U0[t])[0]; e = t + 1; last = min(e + 39, T - 1); adr = ADR[t]; sc = SC[t]
    low3 = np.nanmin(AL[t - 2:t + 1], axis=0)
    hi120 = (AC[t] / np.nanmax(AH[t - 119:t + 1], axis=0) - 1) * 100; r20 = (AC[t] / AC[t - 20] - 1) * 100; r5 = (AC[t] / AC[t - 5] - 1) * 100
    for j in js:
        j = int(j); en = AO[e, j]; a = adr[j]
        if not (np.isfinite(en) and np.isfinite(AC[e, j]) and np.isfinite(a)) or AH[e, j] == AL[e, j] or not np.isfinite(low3[j]): continue
        s0 = low3[j]; risk = (en - s0) / en * 100
        if risk > 2.5 * a: continue
        O_, H_, L_, C_ = Oc[j], Hc[j], Lc[j], Cc[j]; prev = None
        for v, (fa, fp) in VAR.items():
            fl = max(fa * a, fp); s = en * (1 - fl / 100) if risk < fl else s0
            if prev is not None and s == prev[0]: res = prev[1]
            else:
                r = en - s; h3, _, stp, tx = walk(O_, H_, L_, C_, e, last, s, en + 3 * r)
                res = ((en - s) / en * 100, h3, bool(stp and tx <= 2), half3_trail(O_, H_, L_, C_, e, last, en, s), 0.004 * en / r)
                prev = (s, res)
            for k, x in zip(("risk", "hit3", "st3", "gross", "cost"), res): VV[v][k].append(x)
        cols["t"].append(t); cols["j"].append(j); cols["coil"].append(sc["coil"][j]); cols["rlow3"].append((AC[t, j] - s0) / AC[t, j] * 100)
        cols["rs"].append(sc["rs"][j]); cols["ty"].append(type_of(t, j, first, hi120, r20, sc["rs"], sc["below"])); cols["r5"].append(r5[j])
    if t % 50 == 0: print(f"  A2 t={t} {dates[t]} trades {len(cols['t'])} ({time.time()-t00:.0f}s)", flush=True)
X = {k: np.array(v, float) for k, v in cols.items()}; tt = X["t"].astype(int); jj = X["j"].astype(int)
for v in VV:
    for k in VV[v]: VV[v][k] = np.array(VV[v][k], float)
    VV[v]["net"] = VV[v]["gross"] - VV[v]["cost"]; VV[v]["netpct"] = VV[v]["gross"] * VV[v]["risk"] - 0.40
chk("A2 signal days", 309, len(win), "count")
def dmean(x, sel):
    s = np.bincount(tt[sel], weights=x[sel], minlength=T); c = np.bincount(tt[sel], minlength=T)
    return np.where(c > 0, s / np.maximum(c, 1), np.nan)
ROWS = [("BASE", np.ones(tt.size, bool))]
for i, (lo, hi) in enumerate(zip([0, 0.8, 1.0, 1.3, 1.8], [0.8, 1.0, 1.3, 1.8, 99])):
    c = X["coil"]; sel = np.isfinite(c) & ((c >= lo) if i > 0 else True) & ((c < hi) if hi < 99 else True)
    ROWS.append((f"SPAN_{lo:g}_{hi:g}", sel))
for i, (lo, hi) in enumerate(zip([0, 1.5, 3, 4.5, 6, 9], [1.5, 3, 4.5, 6, 9, 100])):
    c = X["rlow3"]; sel = np.isfinite(c) & ((c >= lo) if i > 0 else True) & ((c < hi) if hi < 100 else True)
    ROWS.append((f"RISK_{lo:g}_{hi:g}", sel))
ROWS.append(("MOTION_20", (X["ty"] == 2) & np.isfinite(X["r5"]) & (X["r5"] >= 20)))
ROWS.append(("LEADER_95", np.isfinite(X["rs"]) & (X["rs"] >= 95)))
JR = J["A2"]["rows"]; any_pos = []; A2M = {}
for rid, sel in ROWS:
    cr = JR[rid]; days = np.unique(tt[sel]); full = rid in ("BASE", "MOTION_20", "LEADER_95")
    chk(f"A2 {rid} trades", cr["trades"], int(sel.sum()), "count")
    d0n = dmean(VV["F05"]["net"], sel)[days]; d0p = dmean(VV["F05"]["netpct"], sel)[days]
    for v in VAR:
        cv = cr["variants"][v]; x = VV[v]
        mine = {"net": x["net"][sel].mean(), "pct": x["netpct"][sel].mean(), "st3": 100 * x["st3"][sel].mean(), "p3": 100 * x["hit3"][sel].mean(), "risk": np.median(x["risk"][sel])}
        A2M[(rid, v)] = mine
        chk(f"A2 {rid} {v} net R per trade", cv["net_R_per_trade"], mine["net"], "R")
        chk(f"A2 {rid} {v} net % of entry per trade", cv["net_pct_of_entry_per_trade"], mine["pct"], "pct")
        if full or v != "F05":
            chk(f"A2 {rid} {v} stopped within 3 sessions %", cv["stopped_within_3_sessions_pct"], mine["st3"], "rate")
        if full:
            chk(f"A2 {rid} {v} P(+3R) %", cv["p3R_pct"], mine["p3"], "rate"); chk(f"A2 {rid} {v} median risk %", cv["median_risk_pct"], mine["risk"], "rate")
            chk_rng(f"A2 {rid} {v} net R per day", cv["net_R_per_day"], A.boot(dmean(x["net"], sel)[days]))
        if v != "F05":
            dp = dmean(x["netpct"], sel)[days] - d0p; bp = A.boot(dp); dn = dmean(x["net"], sel)[days] - d0n
            if full: chk_rng(f"A2 {rid} {v} paired diff net % per day", cv["paired_diff_net_pct_per_day_vs_F05"], bp)
            else: chk(f"A2 {rid} {v} paired diff net % per day lo", cv["paired_diff_net_pct_per_day_vs_F05"]["lo"], bp["lo"], "pct")
            mb = my_boot(dp)
            if (bp and bp["lo"] > 0) or mb[1] > 0: any_pos.append((rid, v))
            up = round(mine["net"], 4) > round(A2M[(rid, "F05")]["net"], 4)      # the JSON compares its 4-dp values
            if (mine["net"] > A2M[(rid, "F05")]["net"]) != up: print(f"     NOTE {rid} {v}: net R rise {mine['net'] - A2M[(rid, 'F05')]['net']:+.6f}R is a tie at 4 dp")
            mv = "support: improves the trade per rupee" if bp["lo"] > 0 else ("relabels R only" if up else "no support")
            chk(f"A2 {rid} {v} verdict '{cv['verdict']}'", True, mv == cv["verdict"], "bool")
            if full: print(f"     {rid} {v}: paired diff net % per day {bp['mean']:+.3f} ({bp['lo']:+.3f} to {bp['hi']:+.3f}); my own bootstrap {mb[0]:+.3f} ({mb[1]:+.3f} to {mb[2]:+.3f}); net R diff/day {np.mean(dn):+.3f}")
chk("A2 rows x variants whose per-day change in net % of entry has a range above zero (asym_core.boot or my bootstrap)", 0, len(any_pos), "count")
# concentration (MOTION_20, LEADER_95)
for rid, sel in ROWS:
    if rid not in ("MOTION_20", "LEADER_95"): continue
    for v in ("F05", "F10"):
        g = VV[v]["gross"][sel]; per = defaultdict(float)
        for j_, g_ in zip(jj[sel], g): per[j_] += g_
        top = sorted(per, key=per.get, reverse=True)[:5]; keep = ~np.isin(jj[sel], top)
        cc = JR[rid]["variants"][v]["concentration"]
        chk(f"A2 {rid} {v} top5 share of gross %", 100 * cc["top5_share_of_total_gross"], 100 * sum(per[k] for k in top) / g.sum(), "rate")
        chk(f"A2 {rid} {v} net R w/o top5", cc["net_per_trade_without_top5"], VV[v]["net"][sel][keep].mean(), "R")
print(f"A2 done ({time.time()-t00:.0f}s)")
del VV, X, cols

# ======================================================================== flags (combo_audit's own code): C3R, VCP2, VCP3
T0 = 189
big10 = np.isfinite(RET) & np.isfinite(C) & (RET * 100 >= 10)
cb = np.vstack([np.zeros((1, N)), np.cumsum(big10, 0)])
F = {k: np.zeros((T, N), bool) for k in ("C3R", "VCP2", "VCP3")}
for t in range(T0, T):
    if t not in STATE: continue
    u = U[t]
    n10 = cb[t + 1] - cb[max(0, t - 249)]; rest = (cb[t + 1] - cb[max(0, t - 4)]) == 0
    F["C3R"][t] = u & (n10 >= 3) & rest
    lo = t - 119; Wh = np.where(np.isfinite(AH[lo:t + 1]), AH[lo:t + 1], -np.inf); H = Wh.max(0)
    for j in np.where(u & np.isfinite(H) & (H > -np.inf))[0]:
        hh = lo + max(k for k in range(120) if Wh[k, j] == H[j]); age = t - hh
        if age < 30 or age > 120: continue
        seg = AL[hh:t + 1, j]
        if not np.isfinite(seg).any(): continue
        L0 = np.nanmin(seg); pseg = AL[hh - 60:hh, j]
        if not np.isfinite(pseg).any(): continue
        c = AC[t, j]; Hf = H[j]; depth = (Hf - L0) / Hf
        if not (np.isfinite(c) and c <= Hf and 0.08 - 1e-12 <= depth <= 0.40 + 1e-12 and np.nanmin(pseg) <= 0.75 * Hf + 1e-12): continue
        r1 = np.nanmax(AH[t - 29:t - 19, j]) / np.nanmin(AL[t - 29:t - 19, j]) - 1
        r2 = np.nanmax(AH[t - 19:t - 9, j]) / np.nanmin(AL[t - 19:t - 9, j]) - 1; r3 = np.nanmax(AH[t - 9:t + 1, j]) / np.nanmin(AL[t - 9:t + 1, j]) - 1
        bv = np.nanmean(V[hh:t + 1, j]); v10 = np.nanmean(V[t - 9:t + 1, j])
        v2 = (r3 <= 0.75 * r2 + 1e-12) and (v10 < 0.8 * bv) and (c >= L0 + 0.5 * (Hf - L0) - 1e-12)
        F["VCP2"][t, j] = v2; F["VCP3"][t, j] = v2 and (r2 <= 0.75 * r1 + 1e-12)
print(f"flags done ({time.time()-t00:.0f}s)")


def first_entry(mem, fr, gap=20):
    out = np.zeros((T, N), bool)
    for t in range(max(fr + gap, gap), T): out[t] = mem[t] & ~mem[t - gap:t].any(0)
    return out


def sess(d):
    k = bisect.bisect_left(dates, d[:10]); return k if k < T else None


# PI (own)
ins = [json.loads(l) for l in open(FEEDS / "insider.jsonl", encoding="utf-8") if l.strip()]
buys = [(i, r) for i, r in enumerate(ins) if r.get("acq_disp") == "ACQ" and r.get("mode") == "Market Purchase" and str(r.get("security_type", "")).startswith("Equity") and r.get("filed_date")]
idx = {s: j for j, s in enumerate(syms)}
i0 = sess(min(r["filed_date"] for r in ins if r.get("filed_date"))); PI_FROM = i0 + 59
HITS = np.zeros((T, N), bool); FIL = defaultdict(list)
for i, r in buys:
    j = idx.get(r["symbol"]); k = sess(r["filed_date"]) if j is not None else None
    if k is None: continue
    HITS[k, j] = True; FIL[j].append((k, r.get("trade_to") or "", i))
PI = np.zeros((T, N), bool)
for t in range(T): PI[t] = HITS[max(0, t - 59):t + 1].any(0)
PI &= U; PI[:PI_FROM] = False
# PS_FII (own)
sh = [json.loads(l) for l in open(FEEDS / "shareholding.jsonl", encoding="utf-8") if l.strip()]
by = defaultdict(list)
for r in sh:
    j = idx.get(r["symbol"])
    if j is None or not r.get("published_at"): continue
    k = sess(r["published_at"][:10])
    if k is None: continue
    if r["published_at"][11:16] > "15:30" and dates[k] == r["published_at"][:10]: k += 1
    if k >= T: continue
    by[j].append((k, r))
PSF = np.zeros((T, N), bool)
for j, lst in by.items():
    lst.sort(key=lambda x: x[0])
    for i, (k, r) in enumerate(lst):
        k2 = lst[i + 1][0] if i + 1 < len(lst) else T
        if r.get("d_fpi_pp") is None: continue
        PSF[k:k2, j] = float(r["d_fpi_pp"] or 0) > 0
PS0 = sess("2026-05-15"); PSF &= U; PSF[:PS0] = False
POOLS = {"VCP2": (F["VCP2"], T0), "VCP3": (F["VCP3"], T0), "C3R": (F["C3R"], T0), "PI": (PI, PI_FROM), "PS_FII": (PSF, PS0),
         "PI_C3R": (PI & F["C3R"], max(T0, PI_FROM)), "PSF_C3R": (PSF & F["C3R"], max(T0, PS0)), "WHO_C3R": ((PI | PSF) & F["C3R"], max(T0, PI_FROM, PS0))}
EVT = {}
for n, (mm, fr) in POOLS.items():
    mm = mm.copy(); mm[:fr] = False; EVT[n] = first_entry(mm, fr)
EVD = [t for t in range(T0 + 20, T - 20) if t in STATE]; CAP = T - 1 - 39 - 10
cut = int(len(EVD) * 0.6); TLATE = EVD[cut]
DAYS = {n: [t for t in EVD if t >= fr + 20] for n, (_, fr) in POOLS.items()}
BAND = np.where(np.isfinite(ADR), np.digitize(ADR, (2, 3, 4, 5, 6.5, 9)), -1)

# ======================================================================== orders (own, vectorised over stocks) and trades
class Patched:
    def __init__(s): s.AO, s.AL = AO.copy(), AL.copy()
PO = Patched()


def orders(t, js, n_trig, fixed):
    """standing buy-stop placed on evening t: trigger = highest high of the last n_trig sessions x 1.001; stop = lowest low of the 5
    sessions before each order session (fixed=False) or the lowest low of t-9..t (fixed=True); floor 0.5 / ceiling 2.5 normal days of
    evening t, measured from the trigger, the ceiling on the raw stop. Returns {j: (d, entry, stop)} for the filled ones."""
    js = np.asarray(js, int); a = ADR[t, js]; trig = np.nanmax(AH[t - n_trig + 1:t + 1, js], axis=0) * 1.001
    fx = np.nanmin(AL[t - 9:t + 1, js], axis=0) if fixed else None
    filled = np.zeros(js.size, bool); out = {}
    for d in range(t + 1, min(T, t + 11)):
        raw = fx if fixed else np.nanmin(AL[d - 5:d, js], axis=0)
        risk = (trig - raw) / trig * 100
        st = np.where(risk < 0.5 * a, trig * (1 - 0.5 * a / 100), raw)
        ok = ~filled & np.isfinite(trig) & np.isfinite(raw) & np.isfinite(a) & ~(risk > 2.5 * a) & (st < trig)
        o, h, l, c = AO[d, js], AH[d, js], AL[d, js], AC[d, js]
        f = ok & np.isfinite(o) & np.isfinite(h) & np.isfinite(c) & (h >= trig) & (h > l)
        for i in np.where(f)[0]: out[int(js[i])] = (d, max(trig[i], o[i]), st[i])
        filled |= f
    return out


def trade(j, d, en, st):
    r = en - st; cost = 0.004 * en / r; last = min(d + 39, T - 1)
    gp = half3_trail(Oc[j], Hc[j], Lc[j], Cc[j], d, last, en, st)
    h3, _, stp, tx = walk(Oc[j], Hc[j], Lc[j], Cc[j], d, last, st, en + 3 * r)
    l, cc, op = AL[d, j], AC[d, j], AO[d, j]
    if l <= st and cc >= en:
        Lp = list(Lc[j]); Op = list(Oc[j]); Lp[d] = float(np.nextafter(st, np.inf))
        if op <= st: Op[d] = en
        go = half3_trail(Op, Hc[j], Lp, Cc[j], d, last, en, st)
    else: go = gp
    return {"gross": gp, "net": gp - cost, "net_o": go - cost, "hit3": h3, "st3": bool(stp and tx <= 2), "risk": r / en * 100}


OSPEC = {"bs20_l5": (20, False), "bs10_l5": (10, False), "bs10_c10": (10, True)}
CACHE = {}
def day_orders(t, o):
    """every universe stock's order of type o on evening t: {j: trade or None}, plus the order count"""
    if (t, o) not in CACHE:
        js = np.where(U[t])[0]; fo = orders(t, js, *OSPEC[o])
        CACHE[(t, o)] = {int(j): (trade(int(j), *fo[int(j)]) if int(j) in fo else None) for j in js}
    return CACHE[(t, o)]


CTRL = {}
def ctrl_band(t, o):
    if (t, o) not in CTRL:
        dd = day_orders(t, o); acc = defaultdict(list)
        for j, tr in dd.items():
            if tr is not None: acc[BAND[t, j]].append(tr["net"])
        CTRL[(t, o)] = {b: float(np.mean(v)) for b, v in acc.items() if len(v) >= 3 and b >= 0}
    return CTRL[(t, o)]


def rblock(EV, days, o, matched=True):
    ds = [t for t in days if t <= CAP]
    ords = sum(int(EV[t].sum()) for t in ds); trs = []
    for t in ds:
        for j in np.where(EV[t])[0]:
            tr = day_orders(t, o)[int(j)]
            if tr is not None: trs.append(dict(tr, t=t, j=int(j)))
    if not trs: return {"orders": ords, "fills": 0}
    x = np.array([z["net"] for z in trs]); tt_ = np.array([z["t"] for z in trs]); jj_ = np.array([z["j"] for z in trs])
    per = defaultdict(float)
    for z in trs: per[z["j"]] += z["gross"]
    top = sorted(per, key=per.get, reverse=True)[:5]; keep = ~np.isin(jj_, top); tot = sum(per.values())
    ud = sorted(set(tt_.tolist())); own = np.array([x[tt_ == t].mean() for t in ud])
    out = {"orders": ords, "fills": len(trs), "net": x.mean(), "net_o": np.mean([z["net_o"] for z in trs]), "wo5": x[keep].mean() if keep.any() else np.nan,
           "top5": [syms[j] for j in top], "share": (sum(per[j] for j in top) / tot if tot > 0 else None), "day": A.boot(own), "myday": my_boot(own),
           "p3": 100 * np.mean([z["hit3"] for z in trs]), "st3": 100 * np.mean([z["st3"] for z in trs]), "risk": float(np.median([z["risk"] for z in trs])),
           "early": np.mean([z["net"] for z in trs if z["t"] < TLATE]) if any(z["t"] < TLATE for z in trs) else None,
           "late": np.mean([z["net"] for z in trs if z["t"] >= TLATE]) if any(z["t"] >= TLATE for z in trs) else None}
    if matched:
        exs = []
        for t in ud:
            cbm = ctrl_band(t, o); vals = [z["net"] - cbm[BAND[t, z["j"]]] for z in trs if z["t"] == t and BAND[t, z["j"]] in cbm]
            if vals: exs.append(np.mean(vals))
        out["ex"] = A.boot(np.array(exs)); out["myex"] = my_boot(exs)
    return out


def support(b):
    if b["fills"] < 30: return "too few to read"
    ok = b["day"] and b["day"]["lo"] > 0 and b["ex"] and b["ex"]["lo"] > 0 and b["wo5"] > 0
    return "support" if ok else "no support"


def compare(label, cj, b, full=True):
    p = cj["whole"]["pess"]; od = cj["whole"]["orders"]
    chk(f"{label} orders", od["orders"], b["orders"], "count"); chk(f"{label} fills", od["filled"], b["fills"], "count")
    if b["fills"] == 0: return
    chk(f"{label} net R per trade (pess.)", p["net_per_trade"], b["net"], "R"); chk(f"{label} net R w/o top5", p["concentration"]["net_per_trade_without_top5"], b["wo5"], "R")
    if not full: return
    chk(f"{label} net R per trade (opt.)", cj["whole"]["opt"]["net_per_trade"], b["net_o"], "R")
    chk(f"{label} median risk %", p["median_risk_pct"], b["risk"], "rate"); chk(f"{label} P(+3R) %", p["p3R_pct"], b["p3"], "rate")
    chk(f"{label} stopped within 3 %", p["stopped_within_3_sessions_pct"], b["st3"], "rate")
    chk_rng(f"{label} net R per day", p["net_per_day"], b["day"]); chk_rng(f"{label} excess same-vol per day", p["excess_matched_per_day"], b["ex"])
    chk(f"{label} top5 names", True, p["concentration"]["top5_stocks"] == b["top5"], "bool")
    e_, l_ = cj.get("early", {}).get("pess", {}).get("net_per_trade"), cj.get("late", {}).get("pess", {}).get("net_per_trade")
    if e_ is not None: chk(f"{label} early net R per trade", e_, b["early"], "R")
    if l_ is not None: chk(f"{label} late net R per trade", l_, b["late"], "R")
    print(f"     {label}: my own bootstrap R/day {b['myday'][0]:+.3f} ({b['myday'][1]:+.3f} to {b['myday'][2]:+.3f}); excess {b['myex'][0]:+.3f} ({b['myex'][1]:+.3f} to {b['myex'][2]:+.3f}); share top5 {b['share']}")


# ======================================================================== A1
print("A1. VCP2 / VCP3 at the 10-session high")
BS = J["buystops"]
for n in ("VCP2", "VCP3"):
    cj = BS["A1"][n]; days = DAYS[n]
    chk(f"A1 {n} first entries", cj["first_entries"], sum(int(EVT[n][t].sum()) for t in days), "count")
    eq = tot = 0
    for t in days:
        js = np.where(EVT[n][t])[0]
        if js.size: eq += int((np.nanmax(AH[t - 9:t + 1, js], 0) == np.nanmax(AH[t - 19:t + 1, js], 0)).sum()); tot += js.size
    chk(f"A1 {n} share of first entries with 10-high == 20-high %", cj["ten_high_equals_twenty_high"]["share_pct"], 100 * eq / tot, "rate")
    res = {}
    for o in OSPEC:
        b = rblock(EVT[n], days, o); res[o] = b; compare(f"A1 {n} {o}", cj["orders"][o], b)
    for o in ("bs10_l5", "bs10_c10"):
        v = support(res[o])
        if v == "no support" and res[o]["net"] > res["bs20_l5"]["net"]: v = "no support: better than the 20-session-high order, not shown to make money"
        chk(f"A1 {n} {o} verdict '{cj['verdict'][o]}' (registered rule, my numbers)", True, v == cj["verdict"][o], "bool")
    print(f"   ({time.time()-t00:.0f}s)", flush=True)
# look-ahead check of the contraction low: it uses t-9..t only (by construction above); confirm against the builder's stored stops
print("     contraction-low stop: defined as min(AL[t-9 .. t]) on evening t, no bar after t (own code above, orders(fixed=True))")

# ======================================================================== A3
print("A3. who is buying x C3R")
A3J = BS["A3"]
for n in ("C3R", "PI", "PS_FII", "PI_C3R", "PSF_C3R", "WHO_C3R"):
    cj = A3J["pools"][n]; days = DAYS[n]
    chk(f"A3 {n} first entries", cj["first_entries"], sum(int(EVT[n][t].sum()) for t in days), "count")
    for o in ("bs10_l5", "bs20_l5"):
        b = rblock(EVT[n], days, o); compare(f"A3 {n} {o}", cj["orders"][o], b, full=(b["fills"] >= 30))
        if b["fills"] >= 30: chk(f"A3 {n} {o} verdict '{cj['verdict'][o]}'", True, support(b) == cj["verdict"][o], "bool")
        else: chk(f"A3 {n} {o} too few (<30 fills)", cj["verdict"][o] == "too few to read", True, "bool")
        # the registration's hypothesis-1 rule has no without-top-5 clause: does dropping it change the verdict?
        if b["fills"] >= 30:
            v1 = "support" if (b["day"] and b["day"]["lo"] > 0 and b["ex"] and b["ex"]["lo"] > 0) else "no support"
            if v1 != support(b): print(f"     NOTE {n} {o}: verdict differs without the top-5 clause: {v1}")
    print(f"   ({time.time()-t00:.0f}s)", flush=True)

# ---- PI split: own trigger and risen
print("A3. PI split by the rise since the insider's trade")
DPI = DAYS["PI"]; ev = [(t, int(j)) for t in DPI for j in np.where(EVT["PI"][t])[0]]
rows = []
for t, j in ev:
    c = [e for e in FIL[j] if t - 59 <= e[0] <= t]
    trg = max(c, key=lambda e: (e[0], e[1], -e[2]))                      # registered: latest filing session, then latest trade date, then file order
    k, td = trg[0], trg[1]; kt = sess(td) if td else None
    rk = (AC[k, j] / AC[min(kt, k), j] - 1) if kt is not None else np.nan
    re_ = (AC[t, j] / AC[min(kt, t), j] - 1) if kt is not None else np.nan
    # the earlier audit's selection (combo_audit.py section 6(c)): latest filed_date, first in file order on a tie
    ca = max([(e[0], e[2]) for e in c], key=lambda z: (z[0], -z[1])); ra = ins[ca[1]]; kta = sess(ra["trade_to"]) if ra.get("trade_to") else None
    rau = (AC[t, j] / AC[min(kta, t), j] - 1) if kta is not None and np.isfinite(AC[min(kta, t), j]) else np.nan
    rows.append({"t": t, "j": j, "k": k, "kt": kt, "rk": rk, "re": re_, "ra": rau, "inU_k": bool(U[k, j]), "same": k == t, "lag_s": (k - kt) if kt is not None else None})
rk = np.array([r["rk"] for r in rows]); re_ = np.array([r["re"] for r in rows]); ra = np.array([r["ra"] for r in rows])
pr_ = A3J["pi_risen"]
chk("PI events", pr_["events"], len(rows), "count")
chk("PI risen trade->filing under 5%", pr_["under5"], int((rk < 0.05).sum()), "count"); chk("PI risen trade->filing 5%+", pr_["5plus"], int((rk >= 0.05).sum()), "count")
chk("PI unknown (no trade date)", pr_["unknown"], int((~np.isfinite(rk)).sum()), "count")
chk("PI share 5%+ trade->filing %", pr_["share_5plus_pct"], 100 * np.mean(rk[np.isfinite(rk)] >= 0.05), "rate")
chk("PI median risen trade->filing %", pr_["median_risen_pct"], 100 * np.nanmedian(rk), "rate")
chk("PI event evening == filing evening", pr_["event_evening_is_the_filing_evening"], sum(r["same"] for r in rows), "count")
dv = pr_["to_event_evening_descriptive"]
chk("PI risen trade->event evening 5%+ (builder's trigger)", dv["5plus"], int((re_ >= 0.05).sum()), "count")
chk("PI share 5%+ trade->event evening %", dv["share_5plus_pct"], 100 * np.mean(re_[np.isfinite(re_)] >= 0.05), "rate")
print(f"     the earlier audit's measure (its trigger choice, trade_to -> event evening, share of all 123): {int(np.sum(ra >= 0.05))} of {len(rows)} = {100*np.mean(np.nan_to_num(ra, nan=-1) >= 0.05):.1f}%")
ka = sum(1 for r in rows if abs(r["re"] - r["ra"]) > 1e-12 if np.isfinite(r["ra"]))
print(f"     events where the two trigger choices give a different rise to the event evening: {ka}")
nz = sum(1 for r in rows if r["kt"] is not None and min(r["kt"], r["k"]) == r["k"])
print(f"     trade session == filing session (risen exactly 0): {nz} of {len(rows)}; sessions trade->filing median {np.median([r['lag_s'] for r in rows if r['lag_s'] is not None]):.0f}")
dif = [r for r in rows if not r["same"]]
print(f"     {len(dif)} events whose first-entry evening is after the filing evening: stock out of the universe on the filing evening {sum(not r['inU_k'] for r in dif)}; "
      f"sessions filing->event median {np.median([r['t'] - r['k'] for r in dif]):.0f}")
print(f"       5%+ trade->event among them {sum(r['re'] >= 0.05 for r in dif)} of {len(dif)}; among the {len(rows)-len(dif)} same-evening events {sum(r['re'] >= 0.05 for r in rows if r['same'])}")
print(f"       5%+ filing->event (the run after the filing, before the pool's evening) among them {sum(AC[r['t'], r['j']] / AC[r['k'], r['j']] - 1 >= 0.05 for r in dif)}")
COH = {c: np.zeros((T, N), bool) for c in ("under5", "5plus")}
for r in rows:
    if np.isfinite(r["rk"]): COH["under5" if r["rk"] < 0.05 else "5plus"][r["t"], r["j"]] = True
CB = {}
for c in ("under5", "5plus"):
    for o in ("bs20_l5", "bs10_l5"):
        b = rblock(COH[c], DPI, o); CB[(c, o)] = b; cj = A3J["pi_split"][c]["orders"][o]
        compare(f"A3 PI {c} {o}", cj, b, full=(b["fills"] >= 30))
for o in ("bs20_l5", "bs10_l5"):
    u_, p_ = CB[("under5", o)], CB[("5plus", o)]
    hv = "too few to read" if min(u_["fills"], p_["fills"]) < 30 else "check"
    chk(f"A3 PI split verdict {o} '{A3J['pi_split_verdict'][o]}'", True, hv == A3J["pi_split_verdict"][o], "bool")
print(f"A3 done ({time.time()-t00:.0f}s)")

# ======================================================================== B. paper_ledger_who
print("B. paper_ledger_who")
import combo_core as K, combo_factors as CF, explosion_core as XC, paper_ledger_who as LW
chk("fingerprint reproduces 90507c82955a2f3e", True, LW.fingerprint() == LW.FINGERPRINT == "90507c82955a2f3e", "bool")
# the ledger's lane construction (lines 130-138 of paper_ledger_who.main) run on the replay window, with study 3's defined-from evenings
UX = np.zeros((T, N), bool)
for t in range(K.T_STAGE0, T):
    if t in STATE: UX[t] = XC.universe_mask(P, t, score_day(P, t))
chk("explosion_core.universe_mask == my universe (stock-evenings differing, 189..T-1)", 0, int((UX[K.T_STAGE0:] != U[K.T_STAGE0:]).sum()), "count")
ins_all = CF.jl(CF.FEEDS / "insider.jsonl"); PIl = K.pi_flags(ins_all, P.dates, idx, T, N) & UX; PSl = CF.shareholding_flags(P, UX)[1]
PIl[:PI_FROM] = False; PSl[:PS0] = False
EL = {"PI": K.first_entry(PIl, PI_FROM), "PS_FII": K.first_entry(PSl, PS0)}
for n in ("PI", "PS_FII"):
    dd = np.zeros(T, bool); dd[DAYS[n]] = True
    chk(f"lane {n} (ledger code) vs study-3 pool (mine) on the replay window: events differing", 0, int(((EL[n] != EVT[n]) & dd[:, None]).sum()), "count")
    chk(f"lane {n} events on the replay window", A3J["pools"][n]["first_entries"], int((EL[n] & dd[:, None]).sum()), "count")
LG = json.loads((PUB / "paper_ledger_who.json").read_text(encoding="utf-8")); lm = LG["_meta"]
chk("ledger rows", 0, len(LG["rows"]), "count")
chk("read rule in JSON == read rule in file", True, lm["read_rule"] == LW.READ_RULE and "60 closed" in LW.READ_RULE, "bool")
chk("signals_after 2026-11-13", True, lm["signals_after"] == "2026-11-13" and LW.SIGNALS_AFTER == "2026-11-13", "bool")
li = max(r["filed_date"] for r in ins_all if r.get("filed_date")); lp = max(r["published_at"][:10] for r in sh if r.get("published_at"))
chk("insider feed latest filed 2026-11-07", True, li == "2026-11-07" == lm["feeds"]["insider.jsonl"]["latest_filed_date"], "bool")
chk("shareholding feed latest published 2026-10-30", True, lp == "2026-10-30" == lm["feeds"]["shareholding.jsonl"]["latest_published"], "bool")
chk("store ends on the 13 Nov session (no session after the start rule)", True, dates[-1] == "2026-11-13", "bool")
chk("stale-feed statement in _meta", True, "local machine" in lm["feeds"]["note"] and "starts_empty_when" in lm, "bool")
print(f"\n{NCHK[0] - len(FAILS)} PASS, {len(FAILS)} FAIL ({time.time()-t00:.0f}s)")
for f_ in FAILS: print("  FAIL:", f_)
