#!/usr/bin/env python3
"""Independent audit of the explosion-signs study (14 Nov 2026). Usage: BHAV=<folder> python3 tools/research/explosion_audit.py
Re-derives, in its own code, the event inference, the signs checked, the buy-stop fill, both entry-day bounds and HALF3_TRAIL, the
results-calendar sign (from the raw filing timestamps) and the learned top 20 (from the study's own weights). Calls only
stalk_core.load_panel / score_day and asym_core.universe (plus asym_core.realized as a cross-check of the walk) from the builder's code.
Prints claimed vs recomputed and PASS / FAIL. Tolerances: counts exact, rates 0.05 percentage points, R 0.005, lifts 0.05x."""
import hashlib, json, sys, time, warnings
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools"))
from stalk_core import load_panel, score_day, DATA, PUB
import asym_core as A
warnings.simplefilter("ignore", RuntimeWarning)
np.seterr(all="ignore")
IST = timezone(timedelta(hours=5, minutes=30))
J = json.loads((DATA / "explosion_signs.json").read_text())
WATCH = json.loads((PUB / "explosion_watch.json").read_text())
FAILS = []


def chk(name, claimed, mine, kind):
    tol = {"count": 0, "rate": 0.05, "R": 0.005, "lift": 0.05}[kind]
    ok = claimed is not None and mine is not None and np.isfinite(mine) and abs(float(claimed) - float(mine)) <= tol + 1e-9
    if not ok: FAILS.append(name)
    print(f"  {'PASS' if ok else 'FAIL'}  {name:70s} claimed {claimed!s:>12}  mine {mine if mine is None else round(float(mine), 4)!s:>12}")


def boot90(xs, block=10, n=2000, seed=5):
    xs = np.asarray([x for x in xs if np.isfinite(x)], float); D = xs.size
    if D < 2 * block: return (np.nan, np.nan, np.nan)
    rng = np.random.default_rng(seed); nb = -(-D // block); ms = np.empty(n)
    for g in range(n):
        st = rng.integers(0, D - block + 1, size=nb); ix = np.concatenate([np.arange(s, s + block) for s in st])[:D]; ms[g] = xs[ix].mean()
    return xs.mean(), np.percentile(ms, 5), np.percentile(ms, 95)


t0 = time.time()
P = load_panel(); T, N = P.T, P.N; dates = list(P.dates); syms = list(P.syms)
print(f"panel {T}x{N} {dates[0]}..{dates[-1]} ({time.time()-t0:.0f}s)")
C, Hh, L, O, RET, V, TO = P.C, P.Hh, P.L, P.O, P.RET, P.V, P.TO
AO, AH, AL, AC = P.AO, P.AH, P.AL, P.AC

# ---------------------------------------------------------------- universe per evening (asym_core.universe, raw close >= 20)
U, SS = {}, {}
for t in range(62, T):
    S = score_day(P, t)
    if S is None: continue
    U[t] = A.universe(P, t, S) & (C[t] >= 20)
    SS[t] = {k: S[k] for k in ("adr", "rs", "below", "coil", "state")}
fm = A.fund_symbol_mask(P); fl = sorted(s for s, m in zip(syms, fm) if m)
print(f"universe done ({time.time()-t0:.0f}s)")

# ---------------------------------------------------------------- events, my own inference
ret = RET * 100
valid = np.isfinite(ret) & np.isfinite(C)
tol = np.maximum(0.05, 0.0005 * C)
athigh = np.isfinite(C) & np.isfinite(Hh) & (np.abs(Hh - C) <= tol + 1e-9)
uc20 = athigh & (np.abs(ret - 20) <= 0.15)
uc10 = athigh & (np.abs(ret - 10) <= 0.15) & ~uc20
big10 = ret >= 10
expl = (uc20 | uc10 | big10) & valid
prev = C / (1 + RET); gap = (O / prev - 1) * 100
locked = np.isfinite(Hh) & (Hh == L)

SIGD = [t for t in range(125, T - 1) if t in U]
late0 = SIGD[int(len(SIGD) * 0.6)]; LATE = [t for t in SIGD if t >= late0]; EARLY = [t for t in SIGD if t < late0]
TFULL = T - 1 - 40
rows_t, rows_j = [], []
for t in SIGD:
    js = np.where(U[t] & valid[t + 1])[0]; rows_t.append(np.full(js.size, t)); rows_j.append(js)
rt = np.concatenate(rows_t); rj = np.concatenate(rows_j); y = expl[rt + 1, rj]
base = y.mean()
B = J["base"]
print("\n1. BASE RATE")
chk("evenings", B["signal_days"], len(SIGD), "count")
chk("stock-days", B["stock_days"], rt.size, "count")
chk("explosions next day", B["explosions_next_day"], int(y.sum()), "count")
chk("rate %", B["p_explosion_next_day_pct"], 100 * base, "rate")
d_, j_ = rt[y] + 1, rj[y]
chk("UC20", B["by_kind"]["UC20"]["count"], int(uc20[d_, j_].sum()), "count")
chk("UC10", B["by_kind"]["UC10"]["count"], int(uc10[d_, j_].sum()), "count")
chk("BIG10 not at a band", B["by_kind"]["BIG10 not at a band"]["count"], int((~uc20[d_, j_] & ~uc10[d_, j_]).sum()), "count")
g_ = gap[d_, j_]
chk("RUN share %", B["by_shape"]["RUN"]["share_pct"], 100 * (g_ < 3).mean(), "rate")
chk("MIXED share %", B["by_shape"]["MIXED"]["share_pct"], 100 * ((g_ >= 3) & (g_ < 5)).mean(), "rate")
chk("GAP share %", B["by_shape"]["GAP"]["share_pct"], 100 * (g_ >= 5).mean(), "rate")
chk("locked all session", B["locked_all_session"]["count"], int(locked[d_, j_].sum()), "count")
chk("distinct stocks", B["distinct_stocks"], np.unique(j_).size, "count")
chk("fund screen symbols", J["_meta"]["fund_screen"]["excluded_symbols"], len(fl), "count")
md5 = hashlib.md5("\n".join(fl).encode()).hexdigest()
print(f"  {'PASS' if md5 == J['_meta']['fund_screen']['md5_sorted_tickers_newline'] else 'FAIL'}  fund screen md5 {md5}")

# ---------------------------------------------------------------- 2. signs
print("\n2. SIGN LIFTS")
SG = {b["bin"]: b for b in J["signs"]["ret_today"]["bins"]}
m = ret[rt, rj] >= 10
chk("ret_today 10+: stock-days", SG["10+"]["n"], int(m.sum()), "count")
chk("ret_today 10+: rate %", SG["10+"]["p_pct"], 100 * y[m].mean(), "rate")
chk("ret_today 10+: lift", SG["10+"]["lift"], y[m].mean() / base, "lift")
is10 = big10 & valid
c10 = np.vstack([np.zeros((1, N)), np.cumsum(is10, axis=0)])
lastp = np.full((T, N), -1)
cur = np.full(N, -1)
for t in range(T):
    cur = np.where(is10[t], t, cur); lastp[t] = cur
a_ = np.maximum(0, rt - 249)
l10 = lastp[rt, rj]; since = np.where((l10 >= 0) & (l10 >= a_), rt + 1 - l10, 9999)
m = (since >= 1) & (since <= 5)
SB = {b["bin"]: b for b in J["signs"]["since10"]["bins"]}
chk("since10 1-5: size %", SB["1-5"]["share_of_stock_days_pct"], 100 * m.mean(), "rate")
chk("since10 1-5: lift", SB["1-5"]["lift"], y[m].mean() / base, "lift")
chk("since10 1-5: recall %", SB["1-5"]["recall_pct"], 100 * y[m].sum() / y.sum(), "rate")
SP = {b["bin"]: b for b in J["signs"]["since10_split"]["bins"]}
chk("since10 split 'today': stock-days", SP["today"]["n"], int((since == 1).sum()), "count")
chk("since10 split 'today': lift", SP["today"]["lift"], y[since == 1].mean() / base, "lift")
m25 = (since >= 2) & (since <= 5)
chk("since10 split '2-5 sessions ago': stock-days", SP["2-5 sessions ago"]["n"], int(m25.sum()), "count")
chk("since10 split '2-5 sessions ago': lift", SP["2-5 sessions ago"]["lift"], y[m25].mean() / base, "lift")
print(f"     note: since10 = 1 means the 10%+ day was TODAY; share of the 1-5 bin with since10 == 1: {100*(since[m]==1).mean():.1f}%; "
      f"lift of 2-5 alone (today not 10%+): {y[(since>=2)&(since<=5)].mean()/base:.2f}x")
n250 = c10[rt + 1, rj] - c10[a_, rj]
m = n250 == 0
NB = {b["bin"]: b for b in J["signs"]["n10_250"]["bins"]}
chk("n10_250 = 0: size %", NB["0"]["share_of_stock_days_pct"], 100 * m.mean(), "rate")
chk("n10_250 = 0: lift", NB["0"]["lift"], y[m].mean() / base, "lift")
# compression
adr_r = np.array([SS[t]["adr"][j] for t, j in zip(rt, rj)]) if False else None
ADR = np.full((T, N), np.nan); BEL = np.full((T, N), np.nan); RS = np.full((T, N), np.nan)
for t in SS: ADR[t] = SS[t]["adr"]; BEL[t] = SS[t]["below"]; RS[t] = SS[t]["rs"]
rngp = (AH / AL - 1) * 100
coil = np.full(rt.size, np.nan); nr7 = np.zeros(rt.size, bool); volx = np.full(rt.size, np.nan); belw = np.full(rt.size, np.nan)
for t in SIGD:
    ix = np.where(rt == t)[0]; js = rj[ix]
    adr = np.nanmean(rngp[t - 19:t + 1, js], axis=0)
    coil[ix] = (np.nanmax(AH[t - 2:t + 1, js], axis=0) / np.nanmin(AL[t - 2:t + 1, js], axis=0) - 1) * 100 / adr
    nr7[ix] = rngp[t, js] <= np.nanmin(rngp[t - 6:t + 1, js], axis=0)
    volx[ix] = V[t, js] / np.nanmedian(V[t - 49:t + 1, js], axis=0)
    belw[ix] = (np.nanmax(AH[t - 20:t, js], axis=0) / AC[t, js] - 1) * 100 / adr
CB = {b["bin"]: b for b in J["signs"]["coil3"]["bins"]}
m = coil < 0.6
chk("coil3 < 0.6: stock-days", CB["<0.6"]["n"], int(m.sum()), "count")
chk("coil3 < 0.6: explosions (claimed rate 0)", round(CB["<0.6"]["n"] * CB["<0.6"]["p_pct"] / 100), int(y[m].sum()), "count")
for lo_, hi_ in ((0.6, 0.8), (0.8, 1.0)):
    mm = (coil >= lo_) & (coil < hi_); print(f"     coil3 {lo_}-{hi_}: n {mm.sum()} explosions {y[mm].sum()} lift {y[mm].mean()/base:.2f}")
s7 = nr7 & (volx < 0.5) & (np.abs(belw) <= 0.5)
chk("S7 stock-days (whole)", J["stacks"]["S7"]["whole"]["names"], int(s7.sum()), "count")
chk("S7 explosions (whole)", J["stacks"]["S7"]["whole"]["hits"], int(y[s7].sum()), "count")
print(f"     S7: {s7.sum()} names, {y[s7].sum()} explosions; expected at base {s7.sum()*base:.1f}; P(0 | base) = {(1-base)**s7.sum():.3f}")
m = coil < 1.0
print(f"     coil3 < 1 (all three tight bins): n {m.sum()} rate {100*y[m].mean():.3f}% lift {y[m].mean()/base:.2f} | nr7: lift {y[nr7].mean()/base:.2f} | vol_x<0.5: lift {y[volx<0.5].mean()/base:.2f}")

# ---------------------------------------------------------------- 3. results sign
print("\n3. RESULTS SIGN (raw ep_earnings_merged.jsonl)")
idx = {s: j for j, s in enumerate(syms)}; darr = np.array(dates)
first_row = {}; all_ts = defaultdict(list); fields = Counter(); nrec = 0
for line in open(DATA / "feeds" / "ep_earnings_merged.jsonl", encoding="utf-8"):
    r = json.loads(line); nrec += 1
    for k in r: fields[k] += 1
    s, fd = r.get("symbol"), r.get("filing_day")
    if not s or not fd or s not in idx: continue
    ts = r.get("event_ts"); dt = datetime.fromtimestamp(ts / 1000, IST) if ts else None
    if dt: all_ts[(s, fd)].append(dt)
    if (s, fd) not in first_row: first_row[(s, fd)] = (r.get("timing"), dt, r.get("source"))
flag = np.zeros((T, N), bool); flag_src = {}
code = np.full((T, N), 4)
for (s, fd), (tm, dt, src) in first_row.items():
    if fd < dates[0] or fd > dates[-1]: continue
    k = int(np.searchsorted(darr, fd))
    if k < T and dates[k] == fd and tm not in ("Pre", "During"): k += 1
    if k >= T: continue
    j = idx[s]; known = fd < dates[k]
    for tt_, c_ in ((k - 3, 1), (k - 2, 1), (k - 1, 0 if known else 1), (k, 2), (k + 1, 3), (k + 2, 3), (k + 3, 3)):
        if 0 <= tt_ < T: code[tt_, j] = min(code[tt_, j], c_)
    if known and k - 1 >= 0: flag_src[(k - 1, j)] = (s, fd, tm, dt, src)
rf = code[rt, rj] == 0
RB = J["signs"]["results"]["bins"][0]
chk("results bin 0 (= version iii): stock-days", RB["n"], int(rf.sum()), "count")
chk("results bin 0 (= version iii): lift", RB["lift"], y[rf].mean() / base, "lift")
chk("results bin 0 (= version iii): recall %", RB["recall_pct"], 100 * y[rf].sum() / y.sum(), "rate")
# timing class of each flagged row
def tclass(t, dt):
    if dt is None: return "no timestamp"
    Dt, Dn = dates[t], dates[t + 1]; ds = dt.strftime("%Y-%m-%d"); hm = dt.hour * 60 + dt.minute
    if ds < Dt: return "before t (earlier day)"
    if ds == Dt: return "t before open" if hm < 555 else "t market hours" if hm <= 930 else "t after close"
    if ds < Dn: return "non-trading day between t and t+1"
    if ds == Dn: return "t+1 before open" if hm < 555 else "t+1 after open"
    return "after t+1"
cls = []; sub = Counter(); cls_y = Counter(); cls_n = Counter(); late_hr = Counter()
for t, j, yy in zip(rt[rf], rj[rf], y[rf]):
    s, fd, tm, dt, src = flag_src[(t, j)]; c_ = tclass(t, dt); cls.append(c_); cls_n[c_] += 1; cls_y[c_] += int(yy)
    sub[(c_, tm, src)] += 1
    if c_ == "t after close": late_hr["15:30-18:00" if dt.hour < 18 else "18:00-21:00" if dt.hour < 21 else "21:00-24:00"] += 1
cls = np.array(cls)
print("     timing of the flagged rows (filing timestamp vs session t): rows / next-day explosions / rate")
for c_ in sorted(cls_n, key=lambda x: -cls_n[x]): print(f"       {c_:38s} {cls_n[c_]:6d} {cls_y[c_]:5d}  {100*cls_y[c_]/cls_n[c_]:.2f}%")
print("     after-close filings by hour:", dict(late_hr))
print("     by (class, timing label, source):", {f"{k[0]}|{k[1]}|{k[2]}": v for k, v in sub.most_common()})
ok_eve = np.zeros(rf.size, bool); ok_eve[np.where(rf)[0]] = cls == "t after close"
ok_open = np.zeros(rf.size, bool); ok_open[np.where(rf)[0]] = np.isin(cls, ["t after close", "non-trading day between t and t+1", "t+1 before open"])
for nm, mm in (("public by the evening of t (15:30 < filed <= 23:59 on t)", ok_eve), ("public before the open of t+1", ok_open)):
    print(f"     lift, {nm}: n {mm.sum()} ({100*mm.mean():.2f}% of stock-days) explosions {y[mm].sum()} rate {100*y[mm].mean():.2f}% lift {y[mm].mean()/base:.2f}x recall {100*y[mm].sum()/y.sum():.1f}%")
ok_v2 = np.zeros(rf.size, bool); ok_v2[np.where(rf)[0]] = np.isin(cls, ["t after close", "non-trading day between t and t+1"])
is_ep = np.zeros(rf.size, bool); is_ep[np.where(rf)[0]] = [flag_src[(t, j)][4] == "earningspulse" for t, j in zip(rt[rf], rj[rf])]
gg0 = gap[rt + 1, rj]; yrm = y & (gg0 < 5); base_rm = yrm.mean()
RS_ = J["results_sign"]
for vk, mm in (("results_v1", ok_eve), ("results_v2", ok_v2), ("results_v3", rf)):
    c_ = RS_[vk]; nm = vk
    chk(f"{nm}: stock-days", c_["n"], int(mm.sum()), "count")
    chk(f"{nm}: explosions", c_["explosions"], int(y[mm].sum()), "count")
    chk(f"{nm}: lift", c_["lift"], y[mm].mean() / base, "lift")
    chk(f"{nm}: RUN/MIXED lift", c_["lift_run_mixed"], yrm[mm].mean() / base_rm, "lift")
    chk(f"{nm}: recall %", c_["recall_pct"], 100 * y[mm].sum() / y.sum(), "rate")
    chk(f"{nm}: explosions gapped 5%+", c_["flagged_explosions_gapped_5pct"], int((y & mm & (gg0 >= 5)).sum()), "count")
    chk(f"{nm}: rows from earningspulse", c_["rows_from_earningspulse"], int((mm & is_ep).sum()), "count")
    m2 = mm & ~is_ep
    chk(f"{nm}: lift without earningspulse rows", c_["lift_without_earningspulse_rows"], y[m2].mean() / base, "lift")
ep_cls = Counter(c_ for c_, e in zip(cls, is_ep[rf]) if e)
print("     earningspulse flagged rows by timing class:", dict(ep_cls))
e21 = np.zeros(rf.size, bool); e21[np.where(rf)[0]] = [(c_ == "t after close" and flag_src[(t, j)][3].hour < 21) for c_, t, j in zip(cls, rt[rf], rj[rf])]
print(f"     lift, filed after close and before 21:00 on t: n {e21.sum()} explosions {y[e21].sum()} lift {y[e21].mean()/base:.2f}x")
gg = gap[rt + 1, rj]
print(f"     flagged explosions that GAPPED 5%+ at the open: {int((y & rf & (gg >= 5)).sum())} of {int((y & rf).sum())}; RUN/MIXED lift {(y & rf & (gg < 5)).sum()/rf.sum()/((y & (gg < 5)).mean()):.2f}x")
# same-day filings handling
dur = sum(1 for (s, fd), (tm, dt, src) in first_row.items() if tm == "During" and dates[0] <= fd <= dates[-1])
mis = Counter()
for (s, fd), (tm, dt, src) in first_row.items():
    if not (dates[0] <= fd <= dates[-1]) or dt is None or fd not in set(dates): continue
    hm = dt.hour * 60 + dt.minute; intr = dt.strftime("%Y-%m-%d") == fd and 555 <= hm <= 930
    if intr and tm not in ("Pre", "During"): mis[tm] += 1
print(f"     same-day filings: {dur} 'During' filings get reaction = the filing session (not flagged the evening before); "
      f"filings stamped inside market hours but labelled {dict(mis)} are given reaction = NEXT session")
# (b) fields
later = [k for k in fields if any(w in k for w in ("post_earnings", "ed_", "gap", "move", "d1_", "cmp", "verdict", "quality", "target_raises", "concall"))]
print(f"     (b) {nrec} records; fields: {sorted(fields)}")
print(f"     (b) fields that look derived from prices at or after the filing: {sorted(later)} (present on {max(fields[k] for k in later)} rows at most)")
# (c) coverage
mon = Counter(); seas = defaultdict(set)
uni_ever = set(np.where(np.any(np.vstack([U[t] for t in SIGD]), axis=0))[0])
for (s, fd) in first_row:
    if "2024-12" <= fd[:7] and idx[s] in uni_ever: mon[fd[:7]] += 1
print("     (c) filings per month, symbols ever in the universe:", dict(sorted(mon.items())))
for (s, fd) in first_row:
    if fd < "2025-04-01" or idx[s] not in uni_ever: continue
    y_, m_ = int(fd[:4]), int(fd[5:7]); q = f"{y_ if m_ > 3 else y_ - 1}-{['Q4', 'Q4', 'Q4', 'Q1', 'Q1', 'Q1', 'Q2', 'Q2', 'Q2', 'Q3', 'Q3', 'Q3'][m_ - 1]}"
    q = {"04": "AprJun", "05": "AprJun", "06": "AprJun", "07": "JulSep", "08": "JulSep", "09": "JulSep", "10": "OctDec", "11": "OctDec", "12": "OctDec", "01": "JanMar", "02": "JanMar", "03": "JanMar"}[fd[5:7]]
    seas[f"{fd[:4]}-{q}"].add(s)
print("     (c) universe symbols (of", len(uni_ever), ") with 1+ filing per calendar quarter:", {k: len(v) for k, v in sorted(seas.items())})
mult = Counter()
for (s, fd) in first_row:
    if fd >= "2025-06-01": mult[(s, fd[:7])] += 1
print("     (c) (symbol, month) pairs with 2+ distinct filing days:", sum(1 for v in mult.values() if v >= 2), "of", len(mult))
mq = Counter(dates[t][:7] for t in rt[rf])
print("     (c) flagged stock-days by month:", dict(sorted(mq.items())))

# ---------------------------------------------------------------- buy-stop walk, my own
def order(t, js):
    trig = AH[t, js] * 1.001; st = AL[t, js].astype(float); adr = ADR[t, js]
    risk = (trig - st) / trig * 100
    st = np.where(risk < 0.5 * adr, trig * (1 - 0.5 * adr / 100), st)
    ok = np.isfinite(trig) & np.isfinite(st) & np.isfinite(adr) & ~(risk > 2.5 * adr) & (st < trig)
    return trig, st, ok


def walk(j, d, entry, stop, opt):
    """HALF3_TRAIL, 40 sessions from d, my own loop. Returns gross R and whether the optimistic bound changed the entry day."""
    r = entry - stop; tgt = entry + 3 * r; cur = stop; trail = False; half = False; got = 0.0; lastc = entry; last = min(d + 39, T - 1)
    rescued = False
    def done(px): x = (px - entry) / r; return 0.5 * got + 0.5 * x if half else x
    for u in range(d, last + 1):
        o, h, l, c = AO[u, j], AH[u, j], AL[u, j], AC[u, j]
        if not np.isfinite(c): continue
        if u == d and opt and l <= stop and c >= entry:
            rescued = True; l = max(l, np.nextafter(stop, np.inf)); o = o if o > stop else entry
        if trail:
            lo5 = AL[max(0, u - 5):u, j].copy()
            if u - 5 <= d < u and rescued: lo5[d - max(0, u - 5)] = max(lo5[d - max(0, u - 5)], np.nextafter(stop, np.inf))
            if np.isfinite(lo5).any(): cur = max(cur, float(np.nanmin(lo5)))
        if np.isfinite(o):
            if o <= cur: return done(o), rescued
            if not half and o >= tgt: half, got = True, (o - entry) / r
        if l <= cur: return done(cur), rescued
        if not half and h >= tgt: half, got = True, 3.0
        if c >= entry + 2 * r: trail = True
        lastc = c
    return done(lastc), rescued


def trades(member_rows, days):
    """member_rows: dict t -> stock indices. Returns list of dicts per fill."""
    out = []
    for t in days:
        js = member_rows.get(t)
        if js is None or len(js) == 0: continue
        d = t + 1; trig, st, ok = order(t, js)
        for j, tr, s_, k in zip(js, trig, st, ok):
            if not k: out.append({"t": t, "j": j, "placed": False}); continue
            o, h, l, c = AO[d, j], AH[d, j], AL[d, j], AC[d, j]
            filled = np.isfinite(o) and np.isfinite(h) and np.isfinite(c) and h >= tr and h > l
            rec = {"t": t, "j": j, "placed": True, "filled": bool(filled)}
            if filled:
                e = max(tr, o); r = e - s_; rec.update(entry=e, stop=s_, risk=r / e * 100, gapx=o > tr * 1.04, expl=bool(expl[d, j]), day_r=(c - e) / r,
                                                      cost=0.004 * e / r, full=t <= TFULL)
                if t <= TFULL:
                    gp, _ = walk(j, d, e, s_, False); go, resc = walk(j, d, e, s_, True)
                    rec.update(gp=gp, go=go, rescued=resc, np_=gp - 0.004 * e / r, no=go - 0.004 * e / r)
            out.append(rec)
    return out


def summarize(tr, label):
    F = [x for x in tr if x.get("filled") and x.get("full")]
    npv = np.array([x["np_"] for x in F]); nov = np.array([x["no"] for x in F]); gp = np.array([x["gp"] for x in F]); js = np.array([x["j"] for x in F])
    per = defaultdict(float)
    for x in F: per[x["j"]] += x["gp"]
    top5 = sorted(per, key=lambda j: -per[j])[:5]; keep = ~np.isin(js, top5)
    return {"n": len(F), "pess": npv.mean(), "opt": nov.mean(), "gross": gp.sum(), "top5": [syms[j] for j in top5], "top5_gross": sum(per[j] for j in top5),
            "pess_wo5": npv[keep].mean(), "F": F}


# ---------------------------------------------------------------- 4. S5
print(f"\n4. S5 'day two' (late from {dates[late0]} index {late0}; full horizon to index {TFULL})")
cir = np.where(AH > AL, (AC - AL) / (AH - AL), np.nan)
S5 = {}
for t in SIGD:
    js = np.where(U[t])[0]
    vx = V[t, js] / np.nanmedian(V[t - 49:t + 1, js], axis=0)
    m = (ret[t, js] >= 7) & (vx >= 3) & (cir[t, js] >= 0.85) & ~(AH[t, js] == AL[t, js])
    S5[t] = js[m]
nm_late = sum(len(S5[t]) for t in LATE); hits = sum(int((expl[t + 1, S5[t]] & valid[t + 1, S5[t]]).sum()) for t in LATE)
nv_late = sum(int(valid[t + 1, S5[t]].sum()) for t in LATE)
bl = np.mean(np.concatenate([y[rt == t] for t in LATE]))
CL = J["stacks"]["S5"]["late"]
chk("S5 late names", CL["names"], nm_late, "count")
chk("S5 late precision %", CL["p_pct"], 100 * hits / nv_late, "rate")
chk("late base %", CL["base_pct"], 100 * bl, "rate")
trS5 = trades(S5, SIGD)
late_set = set(LATE)
s5L = summarize([x for x in trS5 if x["t"] in late_set], "late"); s5W = summarize(trS5, "whole")
cap = J["capture"]["S5"]["take"]
chk("S5 late trades (full horizon)", cap["late"]["fills_full_horizon"], s5L["n"], "count")
chk("S5 late net R/trade pess", cap["late"]["net_pess_HALF3_TRAIL_per_trade"], s5L["pess"], "R")
chk("S5 late net R/trade opt", cap["late"]["net_opt_HALF3_TRAIL_per_trade"], s5L["opt"], "R")
chk("S5 late gross R total", cap["late"]["concentration"]["total_gross_R_pess_HALF3"], s5L["gross"], "R")
chk("S5 late top-5 gross R", cap["late"]["concentration"]["top5_gross_R"], s5L["top5_gross"], "R")
chk("S5 late net without top 5", cap["late"]["concentration"]["net_pess_HALF3_per_trade_without_top5"], s5L["pess_wo5"], "R")
print("     top 5 late:", s5L["top5"], "claimed", cap["late"]["concentration"]["top5_stocks"])
chk("S5 whole trades", cap["whole"]["fills_full_horizon"], s5W["n"], "count")
chk("S5 whole net R/trade pess", cap["whole"]["net_pess_HALF3_TRAIL_per_trade"], s5W["pess"], "R")
chk("S5 whole net without top 5", cap["whole"]["concentration"]["net_pess_HALF3_per_trade_without_top5"], s5W["pess_wo5"], "R")
print("     top 5 whole:", s5W["top5"])
# cross-check my walk with asym_core.realized (pessimistic)
diffs = [abs(A.realized(P, x["j"], x["t"] + 1, x["entry"], x["stop"], "HALF3_TRAIL") - x["gp"]) for x in s5W["F"]]
print(f"     my pessimistic walk vs asym_core.realized on {len(diffs)} S5 trades: max |diff| {max(diffs):.2e}")
print(f"     optimistic rescues among S5 full-horizon trades: {sum(1 for x in s5W['F'] if x['rescued'])}")
for nm, sm, days in (("late", s5L, LATE), ("whole", s5W, SIGD)):
    pd = defaultdict(list)
    for x in sm["F"]: pd[x["t"]].append(x["np_"])
    ds = sorted(pd); m_, lo_, hi_ = boot90([np.mean(pd[t]) for t in ds])
    print(f"     S5 own net R per day ({nm}, {len(ds)} days): mean {m_:+.3f}, 90% block-bootstrap ({lo_:+.3f} to {hi_:+.3f}) -> {'clears zero' if lo_ > 0 else 'does NOT clear zero'}")
    chk(f"S5 own net R per day {nm} (mean)", J["verdict"]["S5"][f"own_net_pess_HALF3_per_day_{nm}"]["mean"], m_, "R")
    if nm == "whole":
        mm_ = lo_ > 0 and S5_LATE_LO > 0
        print(f"  {'PASS' if not mm_ else 'FAIL'}  S5 does not reach MAKES MONEY by my bootstrap (late lo {S5_LATE_LO:+.3f}, whole lo {lo_:+.3f}); label {J['verdict']['S5']['label']}")
        if mm_ or J["verdict"]["S5"]["label"] == "MAKES MONEY": FAILS.append("S5 tier")
    else:
        S5_LATE_LO = lo_
    pdw = defaultdict(list)
    for x in sm["F"]:
        if x["j"] not in [syms.index(s) for s in sm["top5"]]: pdw[x["t"]].append(x["np_"])
    m2, l2, h2 = boot90([np.mean(pdw[t]) for t in sorted(pdw)])
    print(f"       without its top 5 stocks: mean {m2:+.3f} ({l2:+.3f} to {h2:+.3f})")
# extra: by state, quarter, gap fills, fill-day R
for nm, sm in (("late", s5L), ("whole", s5W)):
    F = sm["F"]; bys = defaultdict(list); byq = defaultdict(list)
    for x in F: bys[SS[x["t"]]["state"]].append(x["np_"]); byq[dates[x["t"]][:4] + "Q" + str((int(dates[x["t"]][5:7]) - 1) // 3 + 1)].append(x["np_"])
    print(f"     S5 {nm} net pess by state: " + ", ".join(f"{k} {np.mean(v):+.3f} (n {len(v)})" for k, v in bys.items()))
    print(f"     S5 {nm} net pess by quarter: " + ", ".join(f"{k} {np.mean(v):+.3f} (n {len(v)})" for k, v in sorted(byq.items())))
allf = [x for x in trS5 if x.get("filled")]
print(f"     S5 fills opening 4%+ above the trigger: {sum(x['gapx'] for x in allf)} of {len(allf)} ({100*np.mean([x['gapx'] for x in allf]):.1f}%); "
      f"fill-day close vs entry, mean {np.mean([x['day_r'] for x in allf]):+.3f}R, median {np.median([x['day_r'] for x in allf]):+.3f}R; "
      f"median risk {np.median([x['risk'] for x in allf if x['full']]):.2f}%")
LF = [x for x in s5L["F"]]
print(f"     S5 late: median risk {np.median([x['risk'] for x in LF]):.2f}% ; trades with risk under 5%: {sum(x['risk']<5 for x in LF)} of {len(LF)}; mean cost in R {np.mean([x['cost'] for x in LF]):.3f}")

# ---------------------------------------------------------------- 5. control + placebo
print("\n5. CONTROL (same order on every universe stock)")
ALLU = {t: np.where(U[t])[0] for t in U if 65 <= t <= T - 2}
trC = trades(ALLU, sorted(ALLU))
CLt = [x for x in trC if x["t"] in late_set]
cc = J["capture"]["CONTROL_ALL"]["take"]
orders = [x for x in CLt if x["placed"]]; fills = [x for x in orders if x["filled"]]
chk("control late orders", cc["late"]["orders"], len(orders), "count")
chk("control late fill share %", cc["late"]["fill_share_pct"], 100 * len(fills) / len(orders), "rate")
chk("control late fill-day explosion %", cc["late"]["fill_day_explosion_pct"], 100 * np.mean([x["expl"] for x in fills]), "rate")
cL = summarize(CLt, "late")
chk("control late trades", cc["late"]["fills_full_horizon"], cL["n"], "count")
chk("control late net pess", cc["late"]["net_pess_HALF3_TRAIL_per_trade"], cL["pess"], "R")
chk("control late net opt", cc["late"]["net_opt_HALF3_TRAIL_per_trade"], cL["opt"], "R")
sig_set = set(SIGD)
CW = [x for x in trC if x["t"] in sig_set]; ow = [x for x in CW if x["placed"]]; fw = [x for x in ow if x["filled"]]
chk("control WHOLE fill share % (MD sec. 6 '42.6%')", cc["whole"]["fill_share_pct"], 100 * len(fw) / len(ow), "rate")
chk("control WHOLE fill-day explosion % (MD sec. 6 '1.04%')", cc["whole"]["fill_day_explosion_pct"], 100 * np.mean([x["expl"] for x in fw]), "rate")
cmean = defaultdict(list)
for x in trC:
    if x.get("filled") and x.get("full"): cmean[x["t"]].append(x["np_"])
cm = {t: np.mean(v) for t, v in cmean.items()}
ex = defaultdict(list)
for x in s5L["F"]: ex[x["t"]].append(x["np_"])
m_, lo_, hi_ = boot90([np.mean(v) - cm[t] for t, v in sorted(ex.items())])
chk("S5 late excess over control per day", cap["late"]["excess_pess_HALF3_TRAIL_per_day"]["mean"], m_, "R")
# placebo: S5 membership on t, the order measured on t-60
keyC = {(x["t"], x["j"]): x for x in trC}
pv = defaultdict(list)
for t in SIGD:
    for j in S5[t]:
        x = keyC.get((t - 60, j))
        if x and x.get("filled") and x.get("full"): pv[t - 60].append(x["np_"])
pm = [np.mean(v) - cm[t] for t, v in sorted(pv.items())]
chk("S5 placebo (t-60) excess whole", J["placebo"]["lists"]["S5"]["whole"]["excess_pess_HALF3_per_day"]["mean"], np.mean(pm), "R")
print(f"     placebo own net R/trade {np.mean([v for vs in pv.values() for v in vs]):+.3f} on {sum(len(v) for v in pv.values())} fills; "
      f"share of S5 whole-window excess the placebo reproduces: {np.mean(pm)/J["capture"]["S5"]["take"]["whole"]["excess_pess_HALF3_TRAIL_per_day"]["mean"]:.0%}")

# ---------------------------------------------------------------- 6. learned top 20 from the study's weights
print("\n6. LEARNED TOP 20")
LW = J["learned"]["weights"]
INNER = {"n10_250": ([1, 2, 3, 6], False), "adr": ([2, 3, 4, 5, 6.5, 9], False), "price": ([50, 100, 250, 500, 1000], False),
         "turnover": ([10, 25, 50, 100, 300], False), "young": ([0.5], False), "below20": ([0, 0.5, 1, 2, 3], True), "rs63": ([30, 50, 70, 90, 95], False),
         "ret20": ([-10, 0, 10, 20, 40], False), "coil3": ([0.6, 0.8, 1.0, 1.3, 1.8], False), "vol3_x": ([0.5, 0.8, 1.2, 2, 4], False),
         "deliv_z": ([-1, 0, 1, 2], False), "ticket_x": ([0.8, 1, 1.25, 1.6], False), "ret_today": ([-3, 0, 3, 5, 7, 10], False), "theme_expl_other": ([1, 2], False)}
def binv(name, x):
    e, right = INNER[name]; out = np.zeros(x.shape, int)
    for v in e: out += (x > v) if right else (x >= v)
    return np.where(np.isfinite(x), out, len(e) + 1)
wv = {k: np.array(list(LW[k].values())) for k in INNER}
first = np.where(np.isfinite(C).any(axis=0), np.argmax(np.isfinite(C), axis=0), T)
lDQ = np.log(np.where(P.DQ > 0, P.DQ, np.nan)); TK = TO * 1e5 / P.NT
def feats(t, js, Ut):
    f = {}
    adr = ADR[t, js]
    f["n10_250"] = c10[t + 1, js] - c10[max(0, t - 249), js]; f["adr"] = adr; f["price"] = C[t, js]
    f["turnover"] = np.nanmedian(TO[t - 19:t + 1, js], axis=0) / 100; f["young"] = ((t - first[js]) <= 120).astype(float)
    f["below20"] = BEL[t, js]; f["rs63"] = RS[t, js]; f["ret20"] = (AC[t, js] / AC[t - 20, js] - 1) * 100
    f["coil3"] = (np.nanmax(AH[t - 2:t + 1, js], axis=0) / np.nanmin(AL[t - 2:t + 1, js], axis=0) - 1) * 100 / adr
    f["vol3_x"] = np.nanmean(V[t - 2:t + 1, js], axis=0) / np.nanmedian(V[t - 49:t + 1, js], axis=0)
    f["deliv_z"] = (lDQ[t, js] - np.nanmean(lDQ[t - 20:t, js], axis=0)) / np.nanstd(lDQ[t - 20:t, js], axis=0)
    f["ticket_x"] = np.nanmedian(TK[t - 4:t + 1, js], axis=0) / np.nanmedian(TK[t - 59:t - 4, js], axis=0)
    f["ret_today"] = ret[t, js]
    te = np.full(N, np.nan)
    for g in np.unique(P.th[Ut]):
        if g == P.q_id: continue
        mm = Ut & (P.th == g)
        if mm.sum() < 4: continue
        te[mm] = expl[t][mm].sum() if False else (((uc20[t] | uc10[t] | big10[t]))[mm]).sum()
    selfx = (uc20[t] | uc10[t] | big10[t])[js]
    f["theme_expl_other"] = te[js] - selfx
    return f
def top20(t, drop=None):
    js = np.where(U[t])[0]; f = feats(t, js, U[t])
    sc = sum(wv[k][binv(k, f[k])] for k in INNER if k != drop)
    to = np.nan_to_num(f["turnover"], nan=-1)
    return js[np.lexsort((-to, -sc))[:20]], f, js
for drop in (None, "ret_today"):
    H = Nn = 0; R7 = 0; sel = 0; Ht = 0
    for t in LATE:
        top, f, js = top20(t, drop); v = valid[t + 1, top]; H += int(expl[t + 1, top][v].sum()); Nn += int(v.sum()); sel += top.size
        R7 += int((ret[t, top] >= 7).sum()); Ht += int(y[rt == t].sum())
    if drop is None:
        chk("learned late names", J["learned"]["late"]["names"], Nn, "count")
        chk("learned late hits", J["learned"]["late"]["hits"], H, "count")
        chk("learned late precision %", J["learned"]["late"]["p_pct"], 100 * H / Nn, "rate")
        chk("learned late recall %", J["learned"]["late"]["recall_pct"], 100 * H / Ht, "rate")
        print(f"     share of top-20 names up 7%+ that day: {100*R7/sel:.1f}%")
    else:
        print(f"     same score WITHOUT ret_today: precision {100*H/Nn:.2f}% ({H} hits of {Nn}), names up 7%+ that day {100*R7/sel:.1f}%")

# ---------------------------------------------------------------- 7. S4, S6, learned: own net (my trades) and tiers
print("\n7. OWN NET R OF S4, S6, LEARNED_TOP20 (my own members and trades) AND TIERS")
Zm = np.full((T, N), np.nan)
for u in range(20, T): Zm[u] = (lDQ[u] - np.nanmean(lDQ[u - 20:u], axis=0)) / np.nanstd(lDQ[u - 20:u], axis=0)
accm = (Zm > 1) & (RET > 0)
S4m, S6m, LTm = {}, {}, {}
for t in SIGD:
    js = np.where(U[t])[0]; b = BEL[t, js]
    acc = accm[t - 9:t + 1, js].sum(axis=0)
    tk = np.nanmedian(TK[t - 4:t + 1, js], axis=0) / np.nanmedian(TK[t - 59:t - 4, js], axis=0)
    S4m[t] = js[(acc >= 3) & (tk >= 1.25) & (b > 0) & (b <= 2)]
    dv = np.where(RET[t - 10:t, js] < 0, V[t - 10:t, js], np.nan); mx = np.nanmax(np.where(np.isfinite(dv), dv, -1), axis=0)
    pk = (RET[t, js] > 0) & (V[t, js] > mx) & (mx > 0)
    S6m[t] = js[pk & (b > 0) & (b <= 3) & ((AC[t, js] / AC[t - 20, js] - 1) * 100 < 15)]
for t in LATE: LTm[t] = top20(t)[0]
for nm, mem, wins in (("S4", S4m, ("late", "whole")), ("S6", S6m, ("late", "whole")), ("LEARNED_TOP20", LTm, ("late",))):
    trs = trades(mem, sorted(mem))
    for wn in wins:
        sm = summarize([x for x in trs if x["t"] in late_set] if wn == "late" else trs, wn)
        pd = defaultdict(list)
        for x in sm["F"]: pd[x["t"]].append(x["np_"])
        m_, lo_, hi_ = boot90([np.mean(pd[t]) for t in sorted(pd)])
        chk(f"{nm} {wn} trades", J["capture"][nm]["take"][wn]["fills_full_horizon"], sm["n"], "count")
        chk(f"{nm} {wn} net R/trade pess", J["capture"][nm]["take"][wn]["net_pess_HALF3_TRAIL_per_trade"], sm["pess"], "R")
        chk(f"{nm} {wn} own net R per day (mean)", J["verdict"][nm][f"own_net_pess_HALF3_per_day_{wn}"]["mean"], m_, "R")
        neg = (m_ < 0) or (lo_ <= 0)
        if wn == "late" and not neg: FAILS.append(f"{nm} own late net")
        print(f"     {nm} {wn}: own net per day {m_:+.3f} ({lo_:+.3f} to {hi_:+.3f}) -> {'negative or range includes zero' if neg else 'POSITIVE, range above zero'}")
for k, v in J["verdict"].items():
    if v["label"] == "MAKES MONEY": FAILS.append(f"{k} labelled MAKES MONEY")
print("     tiers:", {k: v["label"] for k, v in J["verdict"].items()})

# ---------------------------------------------------------------- 9. watch file: no names, headline, tonight's counts
print("\n9. WATCH FILE (tonight =", dates[-1], ")")
t = T - 1; Sx = score_day(P, t); Ut = A.universe(P, t, Sx) & (C[t] >= 20)
ADR[t] = Sx["adr"]; BEL[t] = Sx["below"]; RS[t] = Sx["rs"]
js = np.where(Ut)[0]; vx = V[t, js] / np.nanmedian(V[t - 49:t + 1, js], axis=0)
s5t = set(js[(ret[t, js] >= 7) & (vx >= 3) & (cir[t, js] >= 0.85) & ~(AH[t, js] == AL[t, js])])
U[t] = Ut
tp, _, _ = top20(t); tps = list(tp)
k0 = list(WATCH)[0]; hl = str(WATCH[k0])
ok_h = k0 == "headline" and "No list makes money" in hl
if not ok_h: FAILS.append("watch headline")
print(f"  {'PASS' if ok_h else 'FAIL'}  first key '{k0}': {hl}")
for k, v in WATCH["lists"].items():
    bad = v["label"] != "MAKES MONEY" and bool(v.get("names"))
    if bad: FAILS.append(f"watch names listed for {k}")
    print(f"  {'FAIL' if bad else 'PASS'}  {k:14s} label {v['label']:18s} names listed: {bool(v.get('names'))}  names_tonight {v.get('names_tonight')}")
chk("watch S5 names tonight", WATCH["lists"]["S5"]["names_tonight"], len(s5t), "count")
chk("watch LEARNED_TOP20 names tonight", WATCH["lists"]["LEARNED_TOP20"]["names_tonight"], len(tps), "count")
print(f"     my S5 tonight: {sorted(syms[j] for j in s5t)}")

# ---------------------------------------------------------------- additional: results by state / quarter; explosions near filings
print("\nADDITIONAL")
for nm, mm in (("builder flag", rf), ("public by evening of t", ok_eve)):
    st_ = np.array([SS[t]["state"] for t in rt]); q_ = np.array([dates[t][:4] + "Q" + str((int(dates[t][5:7]) - 1) // 3 + 1) for t in rt])
    print(f"     results ({nm}) lift by state: " + ", ".join(f"{s} {y[mm & (st_ == s)].mean()/y[st_ == s].mean():.2f}x (n {int((mm & (st_ == s)).sum())})" for s in ("rising", "choppy", "falling")))
    print(f"     results ({nm}) lift by quarter: " + ", ".join(f"{q} {y[mm & (q_ == q)].mean()/y[q_ == q].mean():.2f}x (n {int((mm & (q_ == q)).sum())}, hits {int(y[mm & (q_ == q)].sum())})" for q in sorted(set(q_))))
fsess = defaultdict(list)
for (s, fd) in first_row:
    if dates[0] <= fd <= dates[-1]: fsess[idx[s]].append(int(np.searchsorted(darr, fd)))
near = 0
for d, j in zip(rt[y] + 1, rj[y]):
    if any(d - 2 <= k <= d + 1 for k in fsess.get(j, [])): near += 1
print(f"     explosions with a results filing in sessions d-2..d+1 (filing session = first session on/after the filing date): {near} of {int(y.sum())} ({100*near/y.sum():.1f}%)")
print(f"\n{len(FAILS)} FAIL(s): {FAILS}  ({time.time()-t0:.0f}s)")
