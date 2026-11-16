#!/usr/bin/env python3
"""Independent audit of edge hunt B, results reactions (16 Nov 2026). Usage, from SatMaps/:
    BHAV=<folder> python3 tools/research/edge_hunt_b_audit.py [out.json]
Re-derives in its OWN code, with plain loops: the price arrays from the raw daily CSVs (csv module; EQ/BE rows, -RE rights dropped, the
corrected adjusted chain carried across missing sessions), the event list from the raw feed design/data/feeds/ep_earnings_merged.jsonl
(earliest timestamp per stock and results period, IST timing classes, special session), the reaction measures, the drift map with
block-bootstrap 90% ranges, the growth rows, the path after the strongest reactions, every entry / exit / control of the 12 cells
(one trade, one bar at a time), the bootstrap, BH, jackknife and support rule, the post-hoc control (b) window, the Rs 1.5 lakh account
with random picks, the market-hours filings (descriptive, NOT registered), and 40 hand-check events.
From the shared code it uses ONLY the universe (stalk_core.score_day via panel_fixed.load_panel, explosion_core.universe_mask) and the
score's `rs` (account ranking); tools/research/edge_results_reaction.py and web/tools/results_reaction_core.py are NOT imported.
Prints claimed vs recomputed and PASS / FAIL. Tolerances: counts exact; shares 0.05 points; % and points 0.005; R 0.0005; ranges 0.005;
account 0.05 points; random-pick median 1.5 points and percentile 5 points (own random draws)."""
import bisect, csv, glob, hashlib, re, json, os, sys, time, warnings
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools"))
warnings.simplefilter("ignore", RuntimeWarning); np.seterr(all="ignore")
JPATH = Path(os.environ.get("AUDIT_JSON") or ROOT / "design" / "data" / "edge_results_reaction.json")      # override: audit a scratch re-run
MDPATH = Path(os.environ.get("AUDIT_MD") or ROOT / "design" / "EDGE_HUNT_B_2026-11-16.md")
J = json.loads(JPATH.read_text(encoding="utf-8"))
PREREG = ROOT / "design" / "EDGE_HUNT_B_PREREG_2026-11-16.md"
FEED = ROOT / "design" / "data" / "feeds" / "ep_earnings_merged.jsonl"
IST = timezone(timedelta(hours=5, minutes=30))
TOL = {"count": 0, "share": 0.05, "pct": 0.005, "R": 0.0005, "range": 0.005, "acct": 0.05, "rnd_med": 1.5, "rnd_pct": 5.0}
FAILS, NPASS, LOG = [], [0], {}
OUTF = next((Path(a) for a in sys.argv[1:] if not a.startswith("--")), None)
MINE = {}


def chk(name, claimed, mine, kind):
    tol = TOL[kind]
    ok = claimed is not None and mine is not None and np.isfinite(float(mine)) and abs(float(claimed) - float(mine)) <= tol + 1e-9
    (NPASS.__setitem__(0, NPASS[0] + 1) if ok else FAILS.append(name))
    LOG[name] = {"claimed": claimed, "mine": None if mine is None else round(float(mine), 4), "ok": ok}
    print(f"  {'PASS' if ok else 'FAIL'}  {name:84s} claimed {claimed!s:>10}  mine {mine if mine is None else round(float(mine), 4)!s:>10}", flush=True)


def fin(x):
    return x is not None and np.isfinite(x)


t0 = time.time()
# ================================================================ 0. registration integrity
print("\n0. REGISTRATION")
md5 = hashlib.md5(PREREG.read_bytes()).hexdigest()
print(f"  md5 {md5}; JSON {J['registration']['md5']}; prereg mtime {J['registration']['mtime']}; run started {J['registration']['run_started']}")
chk("registration md5 == 2a6ffc01... (file)", 1, int(md5 == "2a6ffc014ef695faf0a4b70c4ee9b804"), "count")
chk("registration md5 == JSON md5", 1, int(md5 == J["registration"]["md5"]), "count")
chk("registration written before the run", 1, int(J["registration"]["mtime"] < J["registration"]["run_started"]), "count")
chk("status EXPLORATORY", 1, int(J["status"] == "EXPLORATORY"), "count")

# ================================================================ 1. raw prices, own parse
BHAV = os.environ["BHAV"]
files = {}
for p in sorted(glob.glob(os.path.join(BHAV, "*.csv"))):
    with open(p, encoding="utf-8", errors="ignore") as fh:
        r = csv.reader(fh); hdr = [h.strip() for h in next(r)]
        row = next(r, None)
    if "DATE1" not in hdr or row is None: continue
    d = datetime.strptime(row[hdr.index("DATE1")].strip(), "%d-%b-%Y").strftime("%Y-%m-%d")
    if d not in files: files[d] = p
dates = sorted(files); T = len(dates); DIX = {d: i for i, d in enumerate(dates)}
raw = []; symset = {}
for d in dates:
    day = {}
    with open(files[d], encoding="utf-8", errors="ignore") as fh:
        r = csv.reader(fh); hdr = [h.strip() for h in next(r)]; ix = {h: i for i, h in enumerate(hdr)}
        for row in r:
            g = lambda k: row[ix[k]].strip() if ix[k] < len(row) else ""
            sym, ser = g("SYMBOL"), g("SERIES")
            if ser not in ("EQ", "BE") or sym.endswith("-RE") or sym.endswith("-RE1"): continue
            vals = []
            for k in ("PREV_CLOSE", "OPEN_PRICE", "HIGH_PRICE", "LOW_PRICE", "CLOSE_PRICE"):
                s = g(k)
                try: vals.append(float(s) if s not in ("", "-") else None)
                except ValueError: vals.append(None)
            if None in vals or vals[4] <= 0 or vals[0] <= 0: continue
            def num(k):
                try: return float(g(k))
                except ValueError: return None
            v, to = num("TTL_TRD_QNTY"), num("TURNOVER_LACS")
            day[sym] = (vals[0], vals[1], vals[2], vals[3], vals[4], v if v else np.nan, to if to else np.nan)
            symset.setdefault(sym, len(symset))
    raw.append(day)
print(f"\nraw files {T} sessions {dates[0]}..{dates[-1]}, {len(symset)} symbols ({time.time()-t0:.0f}s)")

import panel_fixed, explosion_core as X
from stalk_core import score_day
P = panel_fixed.load_panel(); syms = [str(s) for s in P.syms]; N = len(syms); SIX = {s: j for j, s in enumerate(syms)}
chk("sessions: own parse == loader", P.T, T, "count")
chk("symbols: own parse == loader", P.N, len(symset), "count")
chk("every own symbol is in the loader", 0, len(set(symset) - set(SIX)), "count")
PRV, O, H, L, C, V, TO = (np.full((T, N), np.nan) for _ in range(7))
for t, day in enumerate(raw):
    for s, (pv, o, h, l, c, v, to) in day.items():
        j = SIX[s]; PRV[t, j], O[t, j], H[t, j], L[t, j], C[t, j], V[t, j], TO[t, j] = pv, o, h, l, c, v, to
del raw
RET = C / PRV - 1; CA = np.abs(RET) > 0.25; RETc = np.where(CA, np.nan, RET)
# own adjusted chain: carried from the next session WITH a print; across a corporate-action day the level is carried unchanged
AC = np.full((T, N), np.nan)
for j in range(N):
    nxt_ac = None; nxt_ret = None; nxt_ca = None
    for t in range(T - 1, -1, -1):
        if not np.isfinite(C[t, j]): continue
        if nxt_ac is None: AC[t, j] = C[t, j]
        else: AC[t, j] = nxt_ac if nxt_ca else nxt_ac / (1 + nxt_ret)
        nxt_ac, nxt_ret, nxt_ca = AC[t, j], RET[t, j], bool(CA[t, j])
F = AC / C; AO, AH, AL = O * F, H * F, L * F
print(f"  own chain vs loader: max |AC/P.AC-1| {np.nanmax(np.abs(AC / P.AC - 1)):.2e}, raw O diff {np.nanmax(np.abs(O - P.O)):.2e}, "
      f"V diff {np.nanmax(np.abs(np.nan_to_num(V) - np.nan_to_num(P.V))):.2e}")
chk("own adjusted close == loader's (1e-9)", 1, int(np.nanmax(np.abs(AC / P.AC - 1)) < 1e-9 and np.array_equal(np.isfinite(AC), np.isfinite(P.AC))), "count")

# ---- universe (shared score), own seasoning, own ADR, own turnover median
U = np.zeros((T, N), bool); SCORED = np.zeros(T, bool); RS = np.full((T, N), np.nan)
for t in range(62, T):
    S = score_day(P, t)
    if S is None: continue
    SCORED[t] = True; U[t] = X.universe_mask(P, t, S); RS[t] = S["rs"]
AGE = np.zeros((T, N), int); AGE[1:] = np.cumsum(U[:-1], axis=0); SEAS = U & (AGE >= 20)
RNG = (H / L - 1) * 100
ADR = np.full((T, N), np.nan)
for t in range(19, T):
    if SCORED[t]: ADR[t] = np.nanmean(RNG[t - 19:t + 1], axis=0)
TO20 = np.full((T, N), np.nan)
for t in range(19, T): TO20[t] = np.nanmedian(TO[t - 19:t + 1], axis=0)
print(f"universe done ({time.time()-t0:.0f}s)")

# ---- reaction measures, own
GAP = O / PRV - 1; GAP[CA] = np.nan
if "--builder-gap" in sys.argv:     # reproduction of the builder's float path: previous close rebuilt as close / (1 + file return)
    GAP = O / (C / (1 + RETc)) - 1
print(f"  gaps exactly 0 (raw prev): {int((O / PRV - 1 == 0).sum())}; rebuilt-prev gap in (-1e-12, 0): {int(((O / (C / (1 + RETc)) - 1 < 0) & (O / (C / (1 + RETc)) - 1 > -1e-12)).sum())}")
CIR = np.where(H > L, (C - L) / (H - L), np.where(RET > 0, 1.0, np.where(RET < 0, 0.0, 0.5))); CIR[~np.isfinite(C)] = np.nan
VX = np.full((T, N), np.nan)
for t in range(50, T):
    w = V[t - 50:t]; ok = np.isfinite(w).sum(0) >= 30
    VX[t] = np.where(ok, V[t] / np.nanmedian(w, axis=0), np.nan)
GAPE = [-np.inf, -0.03, 0.0, 0.03, 0.06, 0.10, np.inf]; GAPL = ["down 3%+", "-3..0%", "0..3%", "3..6%", "6..10%", "10%+"]


def gb(x):
    if not fin(x): return -1
    for i in range(6):
        if GAPE[i] <= x < GAPE[i + 1]: return i
    return -1


def third(c):
    if not fin(c): return -1
    return 0 if c < 1 / 3 else (2 if c >= 2 / 3 else 1)


def vb(x):
    if not fin(x): return -1
    return 0 if x < 2 else (1 if x < 4 else 2)


# ================================================================ 2. events, own
print("\n1. EVENTS AND TIMING")
SPECIAL = "2026-11-08"
first_by = {}; nrows = 0; filing_sess = defaultdict(set); feed_rows = []
for line in open(FEED, encoding="utf-8"):
    r = json.loads(line); nrows += 1
    s, ts = r.get("symbol"), r.get("event_ts")
    if s in SIX and ts is not None:
        dd = datetime.fromtimestamp(ts / 1000, IST).strftime("%Y-%m-%d")
        i = bisect.bisect_left(dates, dd)
        if i < T: filing_sess[SIX[s]].add(i)
    if not s or ts is None: continue
    key = (s, r.get("quarter_label") or r.get("period_end") or r.get("filing_day"))
    if key not in first_by or ts < first_by[key]["event_ts"]: first_by[key] = r
chk("feed rows", J["coverage"]["feed_counts"]["rows"], nrows, "count")
chk("one event per stock per results period", J["coverage"]["feed_counts"]["events_one_per_stock_quarter"], len(first_by), "count")


def classify(ts):
    dt = datetime.fromtimestamp(ts / 1000, IST); d = dt.strftime("%Y-%m-%d"); sec = dt.hour * 3600 + dt.minute * 60 + dt.second + dt.microsecond / 1e6
    if d == SPECIAL: return "special session", None
    if d in DIX:
        i = DIX[d]
        if sec < 9 * 3600 + 15 * 60: cls, k = "pre-open", i
        elif sec <= 15 * 3600 + 30 * 60: return "during", i
        else: cls, k = "evening", i + 1
    else:
        k = bisect.bisect_right(dates, d); cls = "non-trading day"
    if k >= T: return "after the store", None
    if dates[k] == SPECIAL: return "special session", None
    return cls, k


cnt = Counter(); events = []; during = []
for (s, q), r in first_by.items():
    if s not in SIX: cnt["not_in_price_store"] += 1; continue
    dt = datetime.fromtimestamp(r["event_ts"] / 1000, IST)
    if dt.strftime("%Y-%m-%d") < dates[0]: cnt["before_store"] += 1; continue
    cls, k = classify(r["event_ts"]); cnt[cls] += 1
    e = {"sym": s, "j": SIX[s], "q": q, "ts": r["event_ts"], "dt": dt, "fd": dt.strftime("%Y-%m-%d"), "cls": cls, "k": k, "row": r}
    if cls == "during": during.append(e)
    elif k is not None: events.append(e)
for nm in ("not_in_price_store", "before_store", "during", "evening", "non-trading day", "pre-open", "special session"):
    chk(f"feed class: {nm}", J["coverage"]["feed_counts"].get(nm, 0), cnt.get(nm, 0), "count")
HOLD_K = max(i for i, d in enumerate(dates) if d <= "2026-11-13")
keep = []; drop = Counter()
for e in events:
    k, j = e["k"], e["j"]
    if k < 1 or not SCORED[k - 1]: drop["evening before not scored"] += 1; continue
    if not U[k - 1, j]: drop["not in the liquid universe the evening before"] += 1; continue
    if not SEAS[k - 1, j]: drop["newly liquid (liquid age under 20)"] += 1; continue
    per = "design" if e["fd"] <= "2026-05-31" else ("holdout" if k <= HOLD_K else None)
    if per is None: drop["after holdout"] += 1; continue
    e.update(per=per, gap=GAP[k, j], cir=CIR[k, j], vx=VX[k, j], ret=RETc[k, j], adr=ADR[k - 1, j], lowk=AL[k, j], highk=AH[k, j])
    keep.append(e)
for nm, v in J["coverage"]["dropped"].items(): chk(f"dropped: {nm}", v, drop.get(nm, 0), "count")
des = [e for e in keep if e["per"] == "design"]; hol = [e for e in keep if e["per"] == "holdout"]
chk("kept", J["coverage"]["kept"], len(keep), "count")
chk("design events", J["coverage"]["design_events"], len(des), "count")
chk("holdout events", J["coverage"]["holdout_events"], len(hol), "count")
chk("newly-liquid share %", J["coverage"]["newly_liquid_share_pct"], 100 * drop["newly liquid (liquid age under 20)"] / (drop["newly liquid (liquid age under 20)"] + len(keep)), "share")
print(f"  design filings {min(e['fd'] for e in des)}..{max(e['fd'] for e in des)}; holdout {min(e['fd'] for e in hol)}..{max(e['fd'] for e in hol)}")
chk("design first filing 2025-04-16", 1, int(min(e['fd'] for e in des) == J["coverage"]["design_first_filing"]), "count")
chk("holdout last filing", 1, int(max(e['fd'] for e in hol) == J["coverage"]["holdout_last_filing"]), "count")
D0 = min(e["k"] for e in des); D1 = max(e["k"] for e in des); H0 = min(e["k"] for e in hol); H1 = max(e["k"] for e in hol)
# feed's own timing label against the class
xt = Counter((e["cls"], e["row"].get("timing")) for e in keep); print("  class x feed timing label (kept):", dict(xt))
MINE["class_vs_feed_timing"] = {f"{a}|{b}": n for (a, b), n in xt.items()}
# same filing twice (two period labels): kept events of one stock within 5 days of each other
bysym = defaultdict(list)
for e in keep: bysym[e["sym"]].append(e)
dups = sum(1 for v in bysym.values() for a in v for b in v if a is not b and a["ts"] < b["ts"] and (b["dt"] - a["dt"]).days <= 5)
print(f"  kept events of one stock within 5 days of another (period-label duplicates): {dups}"); MINE["dup_within_5d"] = dups

# ---- 40 hand checks
print("\n  40 HAND-CHECK EVENTS (filed IST | weekday | feed label | class | prior session | reaction day | raw prev->open (gap) | checks)")
rs_ = np.random.default_rng(7)
fri = [e for e in keep if e["dt"].weekday() == 4 and e["cls"] == "evening"]
hol_ = [e for e in keep if e["cls"] == "non-trading day" and e["dt"].weekday() < 5]
pre_hol = [e for e in keep if e["cls"] == "evening" and e["dt"].weekday() < 4 and (datetime.strptime(dates[e["k"]], "%Y-%m-%d") - datetime.strptime(e["fd"], "%Y-%m-%d")).days > 1]
mid = [e for e in keep if e["dt"].hour >= 23 or e["dt"].hour < 1]
pre = [e for e in keep if e["cls"] == "pre-open"]
pick = []
for grp, n in ((fri, 8), (hol_, 6), (pre_hol, 6), (mid, 8), (pre, 4), (keep, 8)):
    if grp: pick += [grp[i] for i in rs_.choice(len(grp), size=min(n, len(grp)), replace=False)]
bad = 0
for e in pick[:40]:
    k, j = e["k"], e["j"]; dt = e["dt"]
    react_open = datetime.strptime(dates[k] + " 09:15", "%Y-%m-%d %H:%M").replace(tzinfo=IST)
    prior = dates[k - 1]; prior_close = datetime.strptime(prior + " 15:30", "%Y-%m-%d %H:%M").replace(tzinfo=IST)
    c1 = dt < react_open                                    # results public before the reaction day's open
    c2 = e["cls"] == "pre-open" or dt > prior_close           # and after the previous session's close
    c3 = e["cls"] != "pre-open" or (dt.strftime("%Y-%m-%d") == dates[k])
    lastp = max([t for t in range(k) if np.isfinite(C[t, j])], default=None)
    pv_ok = lastp is not None and np.isfinite(PRV[k, j]) and abs(PRV[k, j] - C[lastp, j]) <= 0.01 * C[lastp, j]
    nfa = e["row"].get("nse_filed_at") or e["row"].get("published_at") or ""
    c4 = (not nfa) or nfa[:16].replace("T", " ") == dt.strftime("%Y-%m-%d %H:%M")
    ok = c1 and c2 and c3 and c4; bad += not ok
    print(f"   {e['sym']:12s} {dt.strftime('%Y-%m-%d %H:%M:%S')} {dt.strftime('%a')} {str(e['row'].get('timing')):7s} {e['cls']:15s} {prior} -> {dates[k]} "
          f"{PRV[k, j]:.2f}->{O[k, j]:.2f} ({100 * GAP[k, j]:+.2f}%) prev=lastclose:{'Y' if pv_ok else 'n'} src:{e['row'].get('source')[:5]} {'OK' if ok else 'BAD'}")
chk("hand checks: filing public before the reaction open and after the prior close (40)", 0, bad, "count")
MINE["hand_checks"] = {"n": len(pick[:40]), "bad": bad, "groups": {"friday": len(fri), "weekday_holiday": len(hol_), "before_holiday": len(pre_hol), "midnight": len(mid), "pre_open": len(pre)}}

# ================================================================ 3. drift map with ranges
print("\n2. DRIFT MAP (design, excess over the same-day average seasoned stock)")
HZ = (1, 3, 5, 10, 20, 60)
MK = np.full((T, 6), np.nan); DM = np.full((T, 6, 10), np.nan); DEC = np.full((T, N), -1)
for k in range(D0, T):
    m = SEAS[k] & np.isfinite(ADR[k]) & np.isfinite(AC[k])
    if m.sum() < 50: continue
    qs = np.quantile(ADR[k][m], np.linspace(0, 1, 11)[1:-1])
    dk = np.searchsorted(qs, ADR[k], side="right"); DEC[k] = np.where(m, dk, -1)
    for hi, h in enumerate(HZ):
        if k + h > T - 1: continue
        mv = AC[k + h] / AC[k] - 1; ok = m & np.isfinite(mv); MK[k, hi] = mv[ok].mean()
        for q in range(10):
            o2 = ok & (dk == q)
            if o2.sum() >= 5: DM[k, hi, q] = mv[o2].mean()


def drift(e, hi):
    k, j = e["k"], e["j"]; h = HZ[hi]
    if k + h > T - 1 or not np.isfinite(AC[k + h, j]): return (np.nan, np.nan, np.nan)
    mv = AC[k + h, j] / AC[k, j] - 1; d = DEC[k, j]
    return (100 * mv, 100 * (mv - MK[k, hi]), 100 * (mv - DM[k, hi, d]) if d >= 0 else np.nan)


def boot(vals, days, D, n=2000, block=10, seed=11):
    """own block bootstrap: per-trade (per-event) mean, sessions 0..D-1 resampled in 10-session blocks; draws carry their events"""
    v = np.asarray(vals, float); d = np.asarray(days, int); ok = np.isfinite(v)
    if ok.sum() == 0: return None
    S_ = np.bincount(d[ok], weights=v[ok], minlength=D); K_ = np.bincount(d[ok], minlength=D).astype(float)
    m = S_.sum() / K_.sum()
    rng = np.random.default_rng(seed); nb = -(-D // block); st = rng.integers(0, max(1, D - block + 1), size=(n, nb))
    ms = []
    for g in range(n):
        ix = np.concatenate([np.arange(a, a + block) for a in st[g]])[:D]
        kk = K_[ix].sum()
        if kk > 0: ms.append(S_[ix].sum() / kk)
    ms = np.array(ms); lo, hi = np.percentile(ms, [5, 95]); p = (1 + int(((ms - m) >= m).sum())) / (len(ms) + 1)
    return {"mean": float(m), "lo": float(lo), "hi": float(hi), "p": float(p), "n": int(ok.sum())}


def boot_diff(va, da, vb_, db, D, n=2000, block=10, seed=11):
    va, vb_ = np.asarray(va, float), np.asarray(vb_, float); da, db = np.asarray(da, int), np.asarray(db, int)
    oa, ob = np.isfinite(va), np.isfinite(vb_)
    Sa = np.bincount(da[oa], weights=va[oa], minlength=D); Ka = np.bincount(da[oa], minlength=D).astype(float)
    Sb = np.bincount(db[ob], weights=vb_[ob], minlength=D); Kb = np.bincount(db[ob], minlength=D).astype(float)
    m = Sa.sum() / Ka.sum() - Sb.sum() / Kb.sum()
    rng = np.random.default_rng(seed); nb = -(-D // block); st = rng.integers(0, max(1, D - block + 1), size=(n, nb)); ms = []
    for g in range(n):
        ix = np.concatenate([np.arange(a, a + block) for a in st[g]])[:D]
        if Ka[ix].sum() > 0 and Kb[ix].sum() > 0: ms.append(Sa[ix].sum() / Ka[ix].sum() - Sb[ix].sum() / Kb[ix].sum())
    lo, hi = np.percentile(ms, [5, 95]); return {"mean": float(m), "lo": float(lo), "hi": float(hi)}


DD = D1 - D0 + 1
DRF = [{"e": e, "g": gb(e["gap"]), "c": third(e["cir"]), "v": vb(e["vx"]), **{h: drift(e, hi) for hi, h in enumerate(HZ)}} for e in des]


def dcell(rows, h, which=1, rng_=True, D=DD, k0=D0):
    x = [r[h] for r in rows if np.isfinite(r[h][0])]
    if not x: return {"n": 0}
    vals = [a[which] for a in x]; days = [r["e"]["k"] - k0 for r in rows if np.isfinite(r[h][0])]
    out = {"n": len(x), "mean": float(np.mean([a[0] for a in x])), "ex": float(np.nanmean(vals))}
    if rng_: b = boot(vals, days, D); out.update(lo=b["lo"], hi=b["hi"])
    return out


DMINE = {}
def show(name, rows, h, claimed_ex=None, claimed_n=None, which=1):
    c = dcell(rows, h, which); DMINE[name] = c
    if claimed_n is not None: chk(f"drift n: {name}", claimed_n, c["n"], "count")
    if claimed_ex is not None: chk(f"drift excess: {name}", claimed_ex, c["ex"], "pct")
    print(f"       -> {name}: n {c['n']}, excess {c['ex']:+.2f} (90% {c.get('lo', np.nan):+.2f} to {c.get('hi', np.nan):+.2f})")
    return c


DJ = J["drift"]
show("all, 20", DRF, 20, DJ["all"]["h20"]["ex_market"], DJ["all"]["h20"]["n"])
for b in range(6):
    m = DJ["margins"]["gap"][b]
    show(f"gap {GAPL[b]}, 20", [r for r in DRF if r["g"] == b], 20, m["h20"]["ex_market"], m["h20"]["n"])
    show(f"gap {GAPL[b]}, 60", [r for r in DRF if r["g"] == b], 60, m["h60"]["ex_market"])
    show(f"gap {GAPL[b]}, 20, same-volatility", [r for r in DRF if r["g"] == b], 20, m["h20"]["ex_samevol"], which=2)
for c in range(3):
    m = DJ["margins"]["close"][c]; show(f"close third {c}, 20", [r for r in DRF if r["c"] == c], 20, m["h20"]["ex_market"], m["h20"]["n"])
for v in range(3):
    m = DJ["margins"]["volume"][v]; show(f"volume {v}, 20", [r for r in DRF if r["v"] == v], 20, m["h20"]["ex_market"], m["h20"]["n"])
for x in DJ["gap_x_close"]:
    g, c = GAPL.index(x["gap"]), ["bottom third", "middle", "top third"].index(x["close"])
    rows = [r for r in DRF if r["g"] == g and r["c"] == c]
    if x["h20"]["n"]: show(f"gap {x['gap']} x close {x['close']}, 20", rows, 20, x["h20"].get("ex_market"), x["h20"]["n"])
show("gap 6-10% x top third, 60", [r for r in DRF if r["g"] == 4 and r["c"] == 2], 60)
show("gap 6-10% x top third x 2x+ volume, 20", [r for r in DRF if r["g"] == 4 and r["c"] == 2 and fin(r["e"]["vx"]) and r["e"]["vx"] >= 2], 20)
show("gap 6-10% x top third x 2x+ volume, 60", [r for r in DRF if r["g"] == 4 and r["c"] == 2 and fin(r["e"]["vx"]) and r["e"]["vx"] >= 2], 60)
show("gap 6-10% x top third, 20, same-volatility", [r for r in DRF if r["g"] == 4 and r["c"] == 2], 20, which=2)
# the same big day WITHOUT results (descriptive): seasoned stock-days, gap 6-10%, top third, no filing in k-5..k, design calendar
nr_rows = []
for k in range(D0, D1 + 1):
    if not SCORED[k - 1]: continue
    for j in np.where(SEAS[k - 1] & (GAP[k] >= 0.06) & (GAP[k] < 0.10) & (CIR[k] >= 2 / 3))[0]:
        if any(k - 5 <= f <= k for f in filing_sess.get(j, ())): continue
        e = {"k": k, "j": j}; nr_rows.append({"e": e, **{h: drift(e, hi) for hi, h in enumerate(HZ)}})
show("NO results: gap 6-10% x top third, 20 (descriptive)", nr_rows, 20)
show("NO results: gap 6-10% x top third, 60 (descriptive)", nr_rows, 60)
nr2 = [r for r in nr_rows if fin(VX[r["e"]["k"], r["e"]["j"]]) and VX[r["e"]["k"], r["e"]["j"]] >= 2]
show("NO results: gap 6-10% x top third x 2x+ volume, 20 (descriptive)", nr2, 20)
# path after the strongest reactions
sp = [e for e in des if fin(e["gap"]) and e["gap"] >= 0.06 and third(e["cir"]) == 2 and fin(e["vx"]) and e["vx"] >= 3]
up, b5, b20, pulls, d20, d5 = [], [], [], [], [], []
for e in sp:
    k, j = e["k"], e["j"]
    if k + 20 <= T - 1 and np.isfinite(AC[k + 20, j]):
        up.append(float(AC[k + 20, j] > AC[k, j])); d20.append(k - D0)
        hw = AH[k + 1:k + 21, j]; bi = int(np.nanargmax(hw)); pulls.append((np.nanmin(AL[k + 1:k + 2 + bi, j]) / AC[k, j] - 1) * 100)
        b20.append(float(np.nanmin(AL[k + 1:k + 21, j]) < e["lowk"]))
    if k + 5 <= T - 1: b5.append(float(np.nanmin(AL[k + 1:k + 6, j]) < e["lowk"])); d5.append(k - D0)
PS = J["path_strong"]
chk("strongest reactions: events", PS["events"], len(sp), "count")
bu, bb5, bb20 = boot([100 * x for x in up], d20, DD), boot([100 * x for x in b5], d5, DD), boot([100 * x for x in b20], d20, DD)
chk("strongest: higher after 20 sessions %", PS["keeps_going_pct"], bu["mean"], "share")
chk("strongest: low broken within 5 %", PS["low_broken_5_pct"], bb5["mean"], "share")
chk("strongest: low broken within 20 %", PS["low_broken_20_pct"], bb20["mean"], "share")
chk("strongest: median worst pullback %", PS["worst_pullback_before_best_median_pct"], np.median(pulls), "pct")
print(f"       ranges: higher {bu['lo']:.1f}-{bu['hi']:.1f}; broken 5 {bb5['lo']:.1f}-{bb5['hi']:.1f}; broken 20 {bb20['lo']:.1f}-{bb20['hi']:.1f}")
MINE["path_strong"] = {"higher": bu, "broken5": bb5, "broken20": bb20}

# ---- growth (earningspulse rows), own matching, correct event-to-drift pairing
print("\n   growth rows")
epr = defaultdict(list)
for line in open(FEED, encoding="utf-8"):
    r = json.loads(line)
    if r.get("source") == "earningspulse" and (r.get("revenue_yoy") is not None or r.get("eps_yoy") is not None):
        epr[r["symbol"]].append((r["filing_day"], r.get("revenue_yoy"), r.get("eps_yoy")))
from scipy.stats import spearmanr
allrows = {id(r["e"]): r for r in DRF}
for e in hol: allrows[id(e)] = {"e": e, **{h: drift(e, hi) for hi, h in enumerate(HZ)}}
matched = []
for e in keep:
    best = None
    for fd, rv, ep in epr.get(e["sym"], []):
        dd = abs((datetime.fromisoformat(fd) - datetime.fromisoformat(e["fd"])).days)
        if dd <= 3 and (best is None or dd < best[0]): best = (dd, rv, ep)
    if best: matched.append((e, best))
chk("growth: matched events (whole window)", J["growth"]["all"]["matched"], len(matched), "count")
chk("growth: matched in design", J["growth"]["design"]["matched"], sum(e["per"] == "design" for e, _ in matched), "count")
MINE["growth"] = {}
for gi, nm in ((1, "revenue_yoy"), (2, "eps_yoy")):
    xs = [(b[gi], e) for e, b in matched if b[gi] is not None and np.isfinite(b[gi])]
    vals = np.array([x[0] for x in xs], float); cuts = np.quantile(vals, [1 / 3, 2 / 3]); terc = np.searchsorted(cuts, vals, side="right")
    gp = np.array([e["gap"] for _, e in xs]); rt = np.array([e["ret"] for _, e in xs]); og, orr = np.isfinite(gp), np.isfinite(rt)
    G = J["growth"]["all"][nm]
    chk(f"growth {nm}: n", G["n"], len(xs), "count")
    chk(f"growth {nm}: rank corr with gap", G["spearman_gap"], spearmanr(vals[og], gp[og]).statistic, "R")
    chk(f"growth {nm}: rank corr with day return", G["spearman_day_return"], spearmanr(vals[orr], rt[orr]).statistic, "R")
    tt = []
    for q in range(3):
        rows = [allrows[id(e)] for (_, e), tc in zip(xs, terc) if tc == q]
        x20 = [r[20][1] for r in rows if np.isfinite(r[20][0])]
        tt.append(float(np.nanmean(x20)))
        chk(f"growth {nm}: 20-session excess, tercile {q}", G["terciles"][q]["h20"]["ex_market"], tt[-1], "pct")
    MINE["growth"][nm] = tt
    # reproduce the builder's pairing: zip(keep in feed order, design rows + holdout rows)
order_ok = all(a["per"] == "design" for a in keep[:len(des)])
print(f"   builder's growth pairing zip(keep, DR + DRH) aligned only if every design event precedes every holdout event in the list: {order_ok}")
MINE["growth_pairing_aligned"] = order_ok

# ================================================================ 4. market-hours filings (descriptive, NOT registered)
print("\n1b. MARKET-HOURS FILINGS (09:15-15:30 on a session; NOT registered, descriptive)")
mh = []; mdrop = Counter()
for e in during:
    d = DIX[e["fd"]]; j = e["j"]
    if d < 1 or not SCORED[d - 1]: mdrop["evening before not scored"] += 1; continue
    if not U[d - 1, j]: mdrop["not liquid"] += 1; continue
    if not SEAS[d - 1, j]: mdrop["newly liquid"] += 1; continue
    per = "design" if e["fd"] <= "2026-05-31" else ("holdout" if d <= HOLD_K else None)
    if per is None: mdrop["after holdout"] += 1; continue
    e.update(k=d, per=per, gap=GAP[d, j], cir=CIR[d, j], vx=VX[d, j], ret=RETc[d, j], adr=ADR[d - 1, j], lowk=AL[d, j], highk=AH[d, j]); mh.append(e)
mhd = [e for e in mh if e["per"] == "design"]
hrs = Counter(("09:15-12:00" if e["dt"].hour < 12 else "12:00-14:30" if (e["dt"].hour, e["dt"].minute) < (14, 30) else "14:30-15:30") for e in mh)
print(f"  during-market filings in the feed: {len(during)}; seasoned liquid kept: {len(mh)} (design {len(mhd)}, holdout {len(mh) - len(mhd)}); dropped {dict(mdrop)}; by time {dict(hrs)}")
MR = [{"e": e, "g": gb(e["ret"]), "c": third(e["cir"]), **{h: drift(e, hi) for hi, h in enumerate(HZ)}} for e in mhd]
mhres = {"feed_during": len(during), "kept": len(mh), "design": len(mhd), "holdout": len(mh) - len(mhd), "by_time": dict(hrs)}
mhres["all_20"] = show("market-hours, all, 20", MR, 20)
for b in range(6): mhres[f"dayret {GAPL[b]} 20"] = show(f"market-hours, day return {GAPL[b]}, 20", [r for r in MR if r["g"] == b], 20)
mhres["dayret 6-10 top third 20"] = show("market-hours, day return 6-10% x top third, 20", [r for r in MR if r["g"] == 4 and r["c"] == 2], 20)
mhres["dayret 6-10 top third 60"] = show("market-hours, day return 6-10% x top third, 60", [r for r in MR if r["g"] == 4 and r["c"] == 2], 60)
MINE["market_hours"] = mhres


# ================================================================ 5. trades, own plain loops
def has_bar(t, j):
    return np.isfinite(AO[t, j]) and np.isfinite(AC[t, j]) and AH[t, j] != AL[t, j]


def ent_open(j, k, stop):
    e = k + 1
    if e > T - 1: return "no session"
    if not (np.isfinite(AO[e, j]) and np.isfinite(AC[e, j])) or AH[e, j] == AL[e, j]: return "no print / locked"
    o = AO[e, j]
    if not fin(stop) or o <= stop: return "gapped under"
    if (o - stop) / o * 100 < 1.0: return "risk under 1%"
    return (e, float(o), False, float(stop))


def ent_bstop(j, k, trig, stop):
    if not (fin(trig) and fin(stop)): return "no print"
    for e in range(k + 1, min(k + 5, T - 1) + 1):
        if not (np.isfinite(AH[e, j]) and np.isfinite(AC[e, j]) and np.isfinite(AO[e, j])) or AH[e, j] == AL[e, j]: continue
        if AH[e, j] >= trig:
            px = max(AO[e, j], trig)
            if (px - stop) / px * 100 < 1.0: return "risk under 1%"
            return (e, float(px), bool(AO[e, j] < trig), float(stop))
    return "not triggered"


def ent_pull(j, k, adr, lowk):
    if not (fin(adr) and fin(lowk)): return "no print"
    for s in range(k + 1, min(k + 15, T - 1) + 1):
        c = AC[s, j]
        if not np.isfinite(c): continue
        if c <= lowk: return "low broken"
        sma = np.nanmean(AC[s - 9:s + 1, j])
        if abs(c - sma) <= adr / 100 * c:
            st = float(np.nanmin(AL[k + 1:s + 1, j]))
            return ent_open(j, s, st)
    return "no pullback"


HZX = {"TRAIL3": 60, "HOLD20": 20, "HALF3_LOW10": 60}
HZL = dict(HZX, TRAIL3_20=20)     # the forward-lane proposal: trail 3 ADR, at most 20 sessions (descriptive only)


def walk(j, e, entry, stop, adr, rule, intrabar):
    """one trade, one bar at a time. Returns (gross_r, gross_pct, exit session, open?, sales list)"""
    hz = HZL[rule]; nv = min(hz, T - e); r = entry - stop; cur = stop; half = None; hc = -np.inf; lastc = entry; tgt = entry + 3 * r
    def done(px, u, op):
        x = (px - entry) / r
        if half: gr = 0.5 * (half[0] - entry) / r + 0.5 * x; gp = (0.5 * (half[0] / entry - 1) + 0.5 * (px / entry - 1)) * 100
        else: gr = x; gp = (px / entry - 1) * 100
        sales = ([(e + half[1], 0.5, half[0])] if half else []) + [(e + u, 1.0, px)]
        return gr, gp, e + u, op, sales
    for u in range(nv):
        t = e + u
        if np.isfinite(AC[t, j]):
            if rule == "HALF3_LOW10" and half:
                lows = [AL[x, j] for x in range(t - 10, t) if x >= 0 and np.isfinite(AL[x, j])]
                if lows: cur = max(cur, min(lows))
            o = AO[t, j]
            if np.isfinite(o) and not (u == 0 and intrabar):
                if o <= cur: return done(o, u, False)
                if rule == "HALF3_LOW10" and not half and o >= tgt: half = (o, u)
            if AL[t, j] <= cur: return done(cur, u, False)
            if rule == "HALF3_LOW10" and not half and AH[t, j] >= tgt: half = (tgt, u)
            hc = max(hc, AC[t, j]); lastc = AC[t, j]
            if rule.startswith("TRAIL3"): cur = max(cur, hc * (1 - 3 * adr / 100))
        if u == nv - 1: return done(lastc, u, nv < hz)
    return done(lastc, nv - 1, True)


GAP_HI = [0.10]


def lane(r): return fin(r["gap"]) and 0.06 <= r["gap"] < GAP_HI[0] and third(r["cir"]) == 2 and fin(r["vx"]) and r["vx"] >= 2


def strong(r): return fin(r["gap"]) and r["gap"] >= 0.04 and third(r["cir"]) == 2 and fin(r["vx"]) and r["vx"] >= 2
def quiet(r): return fin(r["gap"]) and 0 <= r["gap"] < 0.04 and third(r["cir"]) == 2 and fin(r["vx"]) and r["vx"] >= 2


def nonres(filt, k0, k1):
    out = []; last = {}
    for k in range(k0, k1 + 1):
        m = SEAS[k - 1] & np.isfinite(GAP[k]) & np.isfinite(VX[k]) & (VX[k] >= 2) & (CIR[k] >= 2 / 3)
        m &= (GAP[k] >= 0.04) if filt == "S" else ((GAP[k] >= 0) & (GAP[k] < 0.04))
        for j in np.where(m)[0]:
            if any(k - 5 <= f <= k for f in filing_sess.get(j, ())): continue
            if j in last and k - last[j] <= 20: continue
            last[j] = k
            out.append({"sym": syms[j], "j": int(j), "k": k, "gap": GAP[k, j], "cir": CIR[k, j], "vx": VX[k, j], "adr": ADR[k - 1, j], "lowk": AL[k, j], "highk": AH[k, j]})
    return out


def trades(rows, en, filt, rule):
    out = []
    for r in rows:
        if filt == "S" and not strong(r): continue
        if filt == "Q" and not quiet(r): continue
        if filt == "L" and not lane(r): continue
        j, k = r["j"], r["k"]
        if en in ("E-A", "E-C"): x = ent_open(j, k, r["lowk"])
        elif en == "E-B": x = ent_bstop(j, k, r["highk"], r["lowk"])
        else: x = ent_pull(j, k, r["adr"], r["lowk"])
        if isinstance(x, str): continue
        e, px, ib, st = x
        gr, gp, xs, op, sales = walk(j, e, px, st, r["adr"], rule, ib)
        out.append({"sym": r["sym"], "j": j, "k": k, "e": e, "entry": px, "stop": st, "risk": (px - st) / px * 100, "gr": gr, "gp": gp,
                    "nr": gr - 0.004 * px / (px - st), "np": gp - 0.4, "x": xs, "open": op, "sales": sales, "rank": (-np.nan_to_num(RS[e - 1, j], nan=-1), -np.nan_to_num(TO20[e - 1, j], nan=-1))})
    return out


def bench(e, x):
    m = SEAS[e - 1]; mv = AC[x] / AO[e] - 1; ok = m & np.isfinite(mv)
    return float(mv[ok].mean() * 100) if ok.any() else np.nan


def quarter(d): return f"{d[:4]}Q{(int(d[5:7]) - 1) // 3 + 1}"


print("\n3-4. TRADE CELLS (design; own entries, own bar-by-bar exits, own bootstrap)")
FILT = {"E-A": "S", "E-B": "S", "E-C": "Q", "E-D": "S"}
CELLS = {}
for per, es, k0, k1 in (("design", des, D0, D1), ("holdout", hol, H0, H1)):
    rr = [{"sym": e["sym"], "j": e["j"], "k": e["k"], "gap": e["gap"], "cir": e["cir"], "vx": e["vx"], "adr": e["adr"], "lowk": e["lowk"], "highk": e["highk"]} for e in es]
    NR = {"S": nonres("S", k0, k1), "Q": nonres("Q", k0, k1)}
    for en in ("E-A", "E-B", "E-C", "E-D"):
        for rule in HZX:
            CELLS[(per, en, rule)] = {"cell": trades(rr, en, FILT[en], rule), "a": trades(rr, en, None, rule), "b": trades(NR[FILT[en]], en, FILT[en], rule), "k0": k0, "D": k1 - k0 + 1}
    print(f"  {per} trades done ({time.time()-t0:.0f}s)")


def bh(ps):
    ps = np.asarray(ps, float); m = len(ps); o = np.argsort(ps); q = np.empty(m); run = 1.0
    for rank in range(m - 1, -1, -1):
        run = min(run, ps[o[rank]] * m / (rank + 1)); q[o[rank]] = min(run, 1.0)
    return q


res = {}
for per in ("design", "holdout"):
    for c in J["cells"][per]:
        en, rule = c["entry"], c["exit"]; X_ = CELLS[(per, en, rule)]; tt = X_["cell"]; k0, D = X_["k0"], X_["D"]
        d = lambda ts: [t["k"] - k0 for t in ts]
        o = {"fills": len(tt)}
        if tt:
            o["net_r"] = boot([t["nr"] for t in tt], d(tt), D); o["net_pct"] = boot([t["np"] for t in tt], d(tt), D)
            o["win"] = 100 * np.mean([t["nr"] > 0 for t in tt]); o["open"] = sum(t["open"] for t in tt)
            o["med_risk"] = float(np.median([t["risk"] for t in tt]))
            for nm in ("a", "b"):
                ct = X_[nm]; o[f"{nm}_n"] = len(ct); o[f"{nm}_mean"] = float(np.mean([t["nr"] for t in ct])) if ct else None
                o[f"ex_{nm}"] = boot_diff([t["nr"] for t in tt], d(tt), [t["nr"] for t in ct], d(ct), D) if ct else None
            o["ex_c"] = boot([t["gp"] - bench(t["e"], t["x"]) for t in tt], d(tt), D)
            byq = defaultdict(list)
            for t in tt: byq[quarter(dates[t["k"]])].append(t)
            drop_ids = set()
            for q, v in byq.items():
                tot = defaultdict(float)
                for t in v: tot[t["sym"]] += t["nr"]
                bs = max(tot, key=tot.get); drop_ids |= {id(t) for t in v if t["sym"] == bs}
            rest = [t["nr"] for t in tt if id(t) not in drop_ids]; o["jack"] = float(np.mean(rest)) if rest else None
            o["by_q"] = {q: (len(v), float(np.mean([t["nr"] for t in v]))) for q, v in sorted(byq.items())}
        res[(per, en, rule)] = o
ps = [res[("design", c["entry"], c["exit"])]["net_r"]["p"] for c in J["cells"]["design"]]
qs = bh(ps)
npass = 0
for c, q in zip(J["cells"]["design"], qs):
    o = res[("design", c["entry"], c["exit"])]; nm = f"{c['entry']} / {c['exit']}"
    chk(f"{nm}: fills", c["fills"], o["fills"], "count")
    chk(f"{nm}: net R", c["net_r"]["mean"], o["net_r"]["mean"], "R")
    chk(f"{nm}: net R 90% lo", c["net_r"]["lo"], o["net_r"]["lo"], "range")
    chk(f"{nm}: net R 90% hi", c["net_r"]["hi"], o["net_r"]["hi"], "range")
    chk(f"{nm}: net %", c["net_pct"]["mean"], o["net_pct"]["mean"], "pct")
    chk(f"{nm}: win %", c["win_rate_pct"], o["win"], "share")
    chk(f"{nm}: over (a) R", c["excess_ctrl_a_r"]["mean"], o["ex_a"]["mean"], "R")
    chk(f"{nm}: over (a) lo", c["excess_ctrl_a_r"]["lo"], o["ex_a"]["lo"], "range")
    chk(f"{nm}: over (b) R", c["excess_ctrl_b_r"]["mean"], o["ex_b"]["mean"], "R")
    chk(f"{nm}: over (b) lo", c["excess_ctrl_b_r"]["lo"], o["ex_b"]["lo"], "range")
    chk(f"{nm}: over (b) hi", c["excess_ctrl_b_r"]["hi"], o["ex_b"]["hi"], "range")
    chk(f"{nm}: control (a) n", c["ctrl_a_n"], o["a_n"], "count")
    chk(f"{nm}: control (b) n", c["ctrl_b_n"], o["b_n"], "count")
    chk(f"{nm}: over (c) %", c["excess_ctrl_c_pct"]["mean"], o["ex_c"]["mean"], "pct")
    chk(f"{nm}: without best stock per quarter R", c["jackknife_best_stock_per_quarter"]["net_r"], o["jack"], "R")
    chk(f"{nm}: one-sided p", c["net_r"]["p"], o["net_r"]["p"], "range")
    chk(f"{nm}: FDR q", c["fdr_q"], q, "range")
    fail = []
    if not o["net_r"]["lo"] > 0: fail.append("1 own range")
    if not o["ex_a"]["lo"] > 0: fail.append("2 vs (a)")
    if not o["ex_b"]["lo"] > 0: fail.append("3 vs (b)")
    if not (o["jack"] is not None and o["jack"] > 0): fail.append("4 jackknife")
    if o["fills"] < 60: fail.append("5 fills")
    if not q <= 0.10: fail.append("6 FDR")
    o["fail"] = fail; npass += not fail
    claimed_codes = sorted({"own net R range not above zero": "1", "does not beat control (a) with a range above zero": "2", "does not beat control (b) with a range above zero": "3",
                            "not positive without the best stock per quarter": "4", "under 60 fills": "5", "does not survive FDR": "6"}[x] for x in c["support_failed"])
    chk(f"{nm}: failed conditions {','.join(claimed_codes)} == mine {','.join(f[0] for f in fail)}", 1, int(claimed_codes == [f[0] for f in fail]), "count")
chk("cells passing the support rule", 0, npass, "count")
for c in J["cells"]["holdout"]:
    o = res[("holdout", c["entry"], c["exit"])]; nm = f"HOLDOUT {c['entry']} / {c['exit']}"
    chk(f"{nm}: fills", c["fills"], o["fills"], "count")
    chk(f"{nm}: net R", c["net_r"]["mean"], o["net_r"]["mean"], "R")
    chk(f"{nm}: open trades", c["open_trades"], o["open"], "count")
# post-hoc window for control (b) of E-B / HALF3_LOW10
cb = CELLS[("design", "E-B", "HALF3_LOW10")]["b"]; ce = CELLS[("design", "E-B", "HALF3_LOW10")]["cell"]
w0, w1 = DIX["2026-03-24"], DIX["2026-04-10"]
inw = [t for t in cb if w0 <= t["k"] <= w1]; outw = [t for t in cb if not (w0 <= t["k"] <= w1)]
CB = next(c for c in J["cells"]["design"] if c["entry"] == "E-B" and c["exit"] == "HALF3_LOW10")["ctrl_b_cluster_posthoc"]
print(f"  post-hoc window in JSON: {CB['window']}")
chk("post-hoc: control (b) trades in 24 Mar-10 Apr 2026", CB["ctrl_b_in_window"], len(inw), "count")
chk("post-hoc: control (b) net R outside the window", CB["ctrl_b_net_r_outside"], np.mean([t["nr"] for t in outw]), "R")
chk("post-hoc: cell trades in the window", CB["cell_in_window"], sum(w0 <= t["k"] <= w1 for t in ce), "count")
print(f"       control (b) in window mean {np.mean([t['nr'] for t in inw]):+.2f}R; all {np.mean([t['nr'] for t in cb]):+.2f}R; cell {np.mean([t['nr'] for t in ce]):+.2f}R")
# the same in % (sanity): control (b) vs cell outside the window
MINE["posthoc"] = {"in": len(inw), "n": len(cb), "out_r": float(np.mean([t["nr"] for t in outw])), "in_r": float(np.mean([t["nr"] for t in inw]))}
MINE["cells"] = {f"{p}|{e}|{r}": {k: v for k, v in o.items() if k != "by_q"} for (p, e, r), o in res.items()}

# ================================================================ 6. account, own loop
print("\n6. ACCOUNT (Rs 1,50,000; own day loop)")


def account(trs, s, end, risk=0.01, cap0=150000.0):
    by = defaultdict(list)
    for t in trs:
        if s <= t["e"] <= end: by[t["e"]].append(t)
    cash = cap0; pos = []; eq = cap0; peak = cap0; mdd = 0.0; taken = 0; ent_days = []
    for u in range(s, end + 1):
        for t in sorted(by.get(u, []), key=lambda x: x["rank"]):
            if len(pos) >= 6: continue
            q = int(min(risk * eq / (t["entry"] - t["stop"]), 0.25 * eq / t["entry"], cash / (t["entry"] * 1.002)))
            if q < 1: continue
            cash -= q * t["entry"] * 1.002; pos.append([t, q, q, t["entry"]]); taken += 1; ent_days.append(u)
        nxt = []
        for p in pos:
            for (su, fr, px) in p[0]["sales"]:
                if su == u:
                    sq = p[2] if fr >= 0.999 or round(p[1] * fr) >= p[2] else int(round(p[1] * fr))
                    cash += sq * px * 0.998; p[2] -= sq
            if p[2] > 0: nxt.append(p)
        pos = nxt; val = 0.0
        for p in pos:
            c = AC[u, p[0]["j"]]
            if np.isfinite(c): p[3] = c
            val += p[2] * p[3]
        eq = cash + val; peak = max(peak, eq); mdd = max(mdd, (peak - eq) / peak)
    return (eq / cap0 - 1) * 100, mdd * 100, taken, ent_days


def hold_all(s, end):
    eq = 1.0
    for u in range(s + 1, end + 1):
        m = SEAS[u - 1] & np.isfinite(AC[u]) & np.isfinite(AC[u - 1]); eq *= 1 + np.mean(AC[u][m] / AC[u - 1][m] - 1)
    return (eq - 1) * 100


FILLOK = np.isfinite(AO) & np.isfinite(AC) & (AH != AL)
rngA = np.random.default_rng(99)
ACC = {}
for per, k0 in (("design", D0), ("holdout", H0)):
    for res_ in J["account"][per]:
        lab = res_["label"]
        if lab.startswith("control (a) for "): en, rule = lab[len("control (a) for "):].split(" / "); tt = CELLS[(per, en, rule)]["a"]
        else: en, rule = lab.split(" / "); tt = CELLS[(per, en, rule)]["cell"]
        end = min(max(max(s_[0] for s_ in t["sales"]) for t in tt), T - 1)
        mons = sorted({dates[t["k"]][:7] for t in tt})[:10]
        starts = [min(u for u in range(k0, T) if dates[u][:7] == m) for m in mons]
        chk(f"account {per} {lab}: start dates", 1, int([dates[s] for s in starts] == res_["start_dates"]), "count")
        runs = [account(tt, s, end) for s in starts]; rets = [x[0] for x in runs]
        v = res_["by_risk"]["1%"]
        chk(f"account {per} {lab}: median %", v["median"], np.median(rets), "acct")
        chk(f"account {per} {lab}: worst %", v["worst"], min(rets), "acct")
        chk(f"account {per} {lab}: worst drawdown %", v["max_dd_worst"], max(x[1] for x in runs), "acct")
        h_ = hold_all(starts[0], end)
        chk(f"account {per} {lab}: hold every stock (first start) %", v["runs"][0]["hold_every_stock"]["ret_pct"], h_, "acct")
        s0 = starts[0]; months = sorted({dates[u][:7] for u in range(s0, end + 1)})
        tpm = runs[0][2] / len(months)
        chk(f"account {per} {lab}: trades a month (first start)", v["runs"][0]["trades_per_month"], tpm, "pct")
        # own random picks
        if lab.startswith("control"):
            ACC[f"{per}|{lab}"] = {"median": float(np.median(rets)), "worst": min(rets), "dd": max(x[1] for x in runs), "hold": h_}; continue
        rr = []; CAND = {}
        for _ in range(500):
            rt = []
            for t in tt:
                e = t["e"]
                if e not in CAND: CAND[e] = np.where(SEAS[e - 1] & FILLOK[e] & np.isfinite(ADR[e - 1]))[0]
                cand = CAND[e]
                if cand.size == 0: continue
                j = int(rngA.choice(cand)); ent = float(AO[e, j]); st = ent * (1 - t["risk"] / 100)
                gr, gp, xs, op, sales = walk(j, e, ent, st, ADR[e - 1, j], rule, False)
                rt.append({"e": e, "entry": ent, "stop": st, "j": j, "rank": t["rank"], "sales": sales})
            rr.append(account(rt, s0, end)[0])
        rr = np.array(rr); real = runs[0][0]
        RP = res_["random_picks_1pct_first_start"]
        chk(f"account {per} {lab}: random median % (own draws)", RP["median"], np.median(rr), "rnd_med")
        chk(f"account {per} {lab}: real's percentile (own draws)", RP["real_percentile"], 100 * np.mean(rr < real), "rnd_pct")
        ACC[f"{per}|{lab}"] = {"median": float(np.median(rets)), "worst": min(rets), "best": max(rets), "dd": max(x[1] for x in runs), "hold": h_, "tpm": tpm,
                               "rnd_median": float(np.median(rr)), "pctile": float(100 * np.mean(rr < real))}
        print(f"  ({time.time()-t0:.0f}s)")
MINE["account"] = ACC

# ================================================================ 9. cut-store finding: events only on the full store
print("\n9. CUT-STORE FINDING")
cut = DIX["2026-06-01"]; firstp = {j: int(np.argmax(np.isfinite(C[:, j]))) for j in range(N)}
extra = [e for e in events if e["k"] <= cut - 1 and firstp[e["j"]] > cut]
chk("events with a reaction day before the cut whose stock has no print on or before 2026-06-01", 73, len(extra), "count")
chk("none of those is kept", 0, sum(1 for e in keep if e["k"] <= cut - 1 and firstp[e["j"]] > cut), "count")

# ================================================================ next season dates
fd = sorted(e["fd"] for e in keep if e["fd"][:7] in ("2026-01", "2026-02", "2026-03"))
print(f"\nnext-season history (Jan-Mar 2026, kept): p10 {fd[int(0.1 * len(fd))]}, median {fd[len(fd) // 2]}, p90 {fd[int(0.9 * len(fd)) - 1]}, n {len(fd)}")
allfd = sorted(datetime.fromtimestamp(r["event_ts"] / 1000, IST).strftime("%Y-%m-%d") for r in first_by.values() if r.get("event_ts"))
for yr in ("2024", "2025", "2026"):
    x = [d for d in allfd if d[:7] in (f"{yr}-01", f"{yr}-02", f"{yr}-03")]
    if x: print(f"  feed, Jan-Mar {yr} (all stocks): p10 {x[int(0.1 * len(x))]} median {x[len(x) // 2]} p90 {x[int(0.9 * len(x)) - 1]} n {len(x)}")
    MINE[f"season_{yr}"] = [x[int(0.1 * len(x))], x[len(x) // 2], x[int(0.9 * len(x)) - 1], len(x)] if x else None
x = [d for d in allfd if d[:7] in ("2025-10", "2025-11")]; MINE["season_oct_nov_2025"] = [x[int(0.1 * len(x))], x[len(x) // 2], x[int(0.9 * len(x)) - 1], len(x)]
print(f"  feed, Oct-Nov 2025: {MINE['season_oct_nov_2025']}")

MINE["drift"] = DMINE

# ================================================================ 10. lane proposal sanity (POST-HOC, descriptive: the band was chosen after the drift map)
print("\n10. LANE SANITY (post-hoc; gap 6-10%, top third, 2x+ volume; next open; stop reaction low)")
LANE = {}
for per, es, k0, k1, ghi in (("design", des, D0, D1, 0.10), ("holdout", hol, H0, H1, 0.10), ("design gap 6%+", des, D0, D1, np.inf), ("holdout gap 6%+", hol, H0, H1, np.inf)):
    GAP_HI[0] = ghi
    rr = [{"sym": e["sym"], "j": e["j"], "k": e["k"], "gap": e["gap"], "cir": e["cir"], "vx": e["vx"], "adr": e["adr"], "lowk": e["lowk"], "highk": e["highk"]} for e in es]
    nrl = []
    last = {}
    for k in range(k0, k1 + 1):
        m = SEAS[k - 1] & np.isfinite(GAP[k]) & (GAP[k] >= 0.06) & (GAP[k] < ghi) & (CIR[k] >= 2 / 3) & np.isfinite(VX[k]) & (VX[k] >= 2)
        for j in np.where(m)[0]:
            if any(k - 5 <= f <= k for f in filing_sess.get(j, ())): continue
            if j in last and k - last[j] <= 20: continue
            last[j] = k; nrl.append({"sym": syms[j], "j": int(j), "k": k, "gap": GAP[k, j], "cir": CIR[k, j], "vx": VX[k, j], "adr": ADR[k - 1, j], "lowk": AL[k, j], "highk": AH[k, j]})
    for rule in ("TRAIL3_20", "HOLD20"):
        a = trades(rr, "E-A", "L", rule); b = trades(nrl, "E-A", "L", rule); D = k1 - k0 + 1
        ba = boot([t["nr"] for t in a], [t["k"] - k0 for t in a], D) if a else None
        bb = boot([t["nr"] for t in b], [t["k"] - k0 for t in b], D) if b else None
        LANE[f"{per}|{rule}"] = {"n": len(a), "net_r": ba, "no_results_n": len(b), "no_results_net_r": bb, "events": sum(1 for r in rr if lane(r)),
                                 "win": 100 * np.mean([t["nr"] > 0 for t in a]) if a else None, "open": sum(t["open"] for t in a)}
        f = lambda x: "n/a" if not x else f"{x['mean']:+.2f}R ({x['lo']:+.2f} to {x['hi']:+.2f})"
        if rule == "HOLD20":
            ev = [{"e": {"k": r["k"], "j": r["j"]}, **{h: drift({"k": r["k"], "j": r["j"]}, hi) for hi, h in enumerate(HZ)}} for r in rr if lane(r)]
            if ev: LANE[f"{per}|drift20"] = dcell(ev, 20, D=k1 - k0 + 1, k0=k0); print(f"  {per}: lane events' 20-session excess (no stop) {LANE[per + '|drift20']}")
        print(f"  {per:8s} {rule:10s} results: events {LANE[per + '|' + rule]['events']}, fills {len(a)} (open {LANE[per + '|' + rule]['open']}), net {f(ba)}  |  same day WITHOUT results: fills {len(b)}, net {f(bb)}")
MINE["lane"] = LANE

# ================================================================ 8. the report: every number traces to the JSON; length; answer first
print("\n8. REPORT TRACE")
md = MDPATH.read_text(encoding="utf-8"); words = len(md.split())
chk("report under 2,200 words", 1, int(words < 2200), "count"); print(f"  words {words}")
vals = set()
def walk(o):
    if isinstance(o, dict): [walk(v) for v in o.values()]
    elif isinstance(o, list): [walk(v) for v in o]
    elif isinstance(o, bool) or o is None: pass
    elif isinstance(o, (int, float)):
        for dd in (0, 1, 2): vals.add(f"{abs(o):.{dd}f}")
        vals.add(str(abs(o)))
    elif isinstance(o, str):
        for tok in re.findall(r"\d[\d,]*(?:\.\d+)?", o): vals.add(tok.replace(",", ""))
walk(J)
DEFN = {"0", "1", "2", "3", "4", "5", "6", "8", "9", "10", "12", "15", "16", "20", "25", "30", "50", "60", "90", "95", "0.40", "0.20", "1.5", "150000", "2010", "2025", "2026", "2027", "3x", "2x", "1000"}
body = re.sub(r"`[^`]*`", " ", md)
body = re.sub(r"\d{4}-\d{2}-\d{2}", " ", body); body = re.sub(r"\d{4}Q\d", " ", body); body = re.sub(r"[A-Za-z_][A-Za-z_]*\d+[A-Za-z_\d]*", " ", body)
body = re.sub(r"E-[A-D]", " ", body); body = re.sub(r"md5 [0-9a-f]+", " ", body)
toks = re.findall(r"(?<![\w.])\d[\d,]*(?:\.\d+)?", body)
untraced = sorted({t for t in toks if t.replace(",", "") not in vals and t.replace(",", "") not in DEFN and not re.fullmatch(r"[1-6](,[1-6])+", t)})     # "1,3,4,6" = failed-condition codes
print(f"  number tokens {len(toks)}; not found in the JSON (and not a fixed definition): {untraced}")
chk("every number in the report is in the JSON (or a fixed definition)", 0, len(untraced), "count")
first = md.split("## The plain answer", 1)[1].split("##", 1)[0]
chk("the answer to the owner comes first", 1, int(md.index("## The plain answer") < md.index("## What a beginner")), "count")
bad_words = [w for w in ("no edge exists", "there is no edge", "proven", "PROVEN", "MAKES MONEY", "LEAD ") if w in md]
chk("no 'no edge exists' / proven / tier words", 0, len(bad_words), "count"); print(f"  {bad_words}")
chk("says 'not shown here'", 1, int("not shown here" in first), "count")
print(f"\n{NPASS[0]} PASS, {len(FAILS)} FAIL ({time.time()-t0:.0f}s)")
for f in FAILS: print("  FAIL:", f)
if OUTF: OUTF.write_text(json.dumps({"log": LOG, "mine": MINE, "fails": FAILS}, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
