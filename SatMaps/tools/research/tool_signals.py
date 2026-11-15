#!/usr/bin/env python3
"""Tool signals study (16 Nov 2026): can Mswing, MBI-EM and the Reactor Scale, already computed by the tool, be leveraged?
Registered in design/TOOL_SIGNALS_PREREG_2026-11-16.md BEFORE this script was run; the script checks that file's md5 and refuses to run
if it changed. Every result is EXPLORATORY (the window has been looked at many times); nothing can be tiered; no cell is an edge.

  A  MBI-EM as the market axis (describe; separation against the breadth state; the warning day)
  B  Mswing as a strength measure (against the 63-session strength rank, matched on its decile)
  C  Reactor surge as a footprint (only as far as the formula reproduces the stored values)
  D  one combined look fixed in advance
Machinery imported unchanged: panel_fixed.load_panel, stalk_core.score_day, asym_core (universe, stops, simulate, boot, bh),
explosion_core (events, precompute, universe_mask, day_features), combo_core (first_entry, outcomes, adr_band, T_STAGE0, GAP),
combo_factors.boot_lift, poly_core.overlays, wave_core (E1 S3 X4 A0), teachers.market / teachers.dispatcher (MBI-EM).
New code: web/tools/toolsig_core.py. Writes design/data/tool_signals.json.
Usage, from SatMaps/: BHAV=<folder> python3 tools/research/tool_signals.py
"""
import hashlib, json, os, sys, time, warnings
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(ROOT / "tools" / "research"))
import panel_fixed
from stalk_core import score_day, DATA, PUB
import asym_core as A
import explosion_core as X
import combo_core as K
import combo_factors as CF
import poly_core as PC
import wave_core as W
import toolsig_core as TS
warnings.simplefilter("ignore")

PREREG = ROOT / "design" / "TOOL_SIGNALS_PREREG_2026-11-16.md"
PREREG_MD5 = "17d8aa10b1b320208447008f746442d0"
PREREG_WRITTEN_UTC = "2026-11-15T13:12:55Z"
OUT = DATA / "tool_signals.json"
EXPL = "EXPLORATORY: this window has been looked at many times; cannot be tiered; not an edge; only forward paper judges"
SPLIT, MIN_EVE, MIN_FILLS, Q_FDR, H = 0.6, 30, 30, 0.10, 20
MBI_STATES = ["GREEN", "NEUTRAL", "RED"]
CUTS = (300, 400)
VAL = {"within": 0.1, "share_within": 0.90, "surge_agree": 0.97, "hist_recall": 0.90, "hist_precision": 0.90}


# Map for the next rounds (not tested here). history: "yes" = a daily series exists or can be rebuilt from the daily files in this copy;
# "snapshot" = only the 8 Nov payload is here; "local" = needs the owner's machine (monorepo code or git-ignored data).
INVENTORY = [
    ("Kalman level / velocity", "kalman.py", "snapshot", "yes after a replay", "pure on closes"),
    ("Footprint class", "footprint.py", "snapshot", "partly", "feed-cache fields need local"),
    ("RS quality (rsFp, rsCons, stretch, RS state)", "rs_quality.py", "snapshot", "yes after a replay", "daily-file inputs"),
    ("Structure detectors (bases, SMC)", "structure.py", "snapshot", "partly", "feed-based tells need local"),
    ("Presence score", "presence.py", "snapshot", "partly", "catalyst feeds need local"),
    ("Conviction score", "build_conviction.py", "snapshot", "no", "built on monorepo setups.json"),
    ("Teacher setup tags", "teachers/", "snapshot", "yes, costly", "one dispatcher run per past session"),
    ("Market router and phase", "market_state.py; flow_panel.jsonl", "yes (2010 to 2026-11-06)", "yes", "a second market axis"),
    ("Mood calendar", "mood_calendar.json", "yes (3,901 sessions)", "yes", "relabels router and phase"),
    ("MARs", "indicators/ (spec only)", "yes (daily files)", "yes", "not implemented"),
    ("persistency", "indicators/ (spec only)", "yes (daily files)", "yes", "not implemented"),
    ("ChopScore", "build_edge.py (chopscore, shipped in edge.json)", "yes (daily files)", "yes", "pure on daily bars; never tested"),
    ("RMV", "build_theme_matrix.py (monorepo)", "snapshot", "yes once ported", "builder needs unidesk"),
    ("TTM squeeze", "build_theme_matrix.py (monorepo)", "snapshot", "yes once ported", "monorepo builder"),
    ("Burst Power", "build_theme_matrix.py (hidden)", "yes (daily files)", "partly covered", "close to the C3R count of 10% days"),
    ("Theme tells, cluster radar", "theme_tells.py, cluster_radar.py", "snapshot", "yes after a replay", "theme map fixed at 8 Nov"),
    ("Leaders (trend template, RS-line high, VCP)", "build_leaders.py via build_edge.py", "snapshot", "no (local)", "reads chartforge (monorepo)"),
    ("Stock axes (GARCH, RS velocity, stop trust)", "build_stock_axes.py", "snapshot", "yes after a replay", "never a conditioning axis"),
]


def r4(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 4)


def md5(p): return hashlib.md5(Path(p).read_bytes()).hexdigest()


# ====================================================================================================== evenings and signals
def evenings(P, t0):
    T, N = P.T, P.N; ev = X.events(P); Xc = X.precompute(P, ev)
    STATE, RS, ADR = {}, np.full((T, N), np.nan), np.full((T, N), np.nan)
    U_asym = np.zeros((T, N), bool); U = np.zeros((T, N), bool); MOT = np.zeros((T, N), bool)
    VX, DZ, PK = (np.full((T, N), np.nan) for _ in range(3))
    for t in range(62, T):
        S = score_day(P, t)
        if S is None: continue
        STATE[t] = S["state"]; RS[t] = S["rs"]; ADR[t] = S["adr"]
        U_asym[t] = A.universe(P, t, S); U[t] = X.universe_mask(P, t, S)
        if t >= K.T_STAGE0:
            f = X.day_features(P, t, S, U[t], Xc, ev); ty = A.stock_types(P, t, S, Xc.first)
            MOT[t] = PC.overlays(f, ty)["MOTION_20"] & U[t]; VX[t] = f["vol_x"]; DZ[t] = f["deliv_z"]; PK[t] = f["pocket"]
        if t % 100 == 0: print(f"  t={t} {P.dates[t]} ({time.time()-t0:.0f}s)", flush=True)
    return dict(ev=ev, Xc=Xc, STATE=STATE, RS=RS, ADR=ADR, U_asym=U_asym, U=U, MOT=MOT, VX=VX, DZ=DZ, PK=PK)


def nifty500_level(P):
    path = ROOT / "design" / "data" / "feeds" / "index_history.jsonl"; by = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r.get("index") == "NIFTY 500" and r.get("close"): by[r["date"]] = float(r["close"])
    lev = np.array([by.get(d, np.nan) for d in P.dates]); last = max(by) if by else None
    return lev, last


# ====================================================================================================== Reactor validation
def reactor_validation(P):
    doc = json.loads((PUB / "today_slice.json").read_text(encoding="utf-8")); sess = doc["session"]
    if sess not in P.dates: return {"session": sess, "error": "stored session not in the store"}, None
    ts = P.dates.index(sess); sidx = {s: j for j, s in enumerate(P.syms)}
    stored = [(r["s"], float(r["reactor"]), r.get("reactorHist") or []) for r in doc["rows"] if r.get("reactor") is not None and r["s"] in sidx]
    DIR = TS.reactor_dir(P); res = {}; best = None
    for var in TS.VARIANTS:
        R = TS.reactor_panel(P, var); R1 = TS.round1(R)
        ok = within = surge = 0; diffs = []
        rec_n = rec_hit = 0; ours_n = ours_hit = 0
        for s, v, hist in stored:
            j = sidx[s]; x = R1[ts, j]
            if not np.isfinite(x): continue
            ok += 1; d = abs(x - v); diffs.append(d); within += d <= VAL["within"] + 1e-9; surge += (x >= TS.SURGE) == (v >= TS.SURGE)
            if hist:
                own = np.where(np.isfinite(P.C[:ts + 1, j]))[0][-40:]
                ours = {(P.dates[u], "A" if DIR[u, j] == 1 else "D" if DIR[u, j] == 0 else "U") for u in own if np.isfinite(R1[u, j]) and R1[u, j] >= TS.SURGE}
                st = {(h[0], h[2]) for h in hist}
                rec_n += len(st); rec_hit += len(st & ours); ours_n += len(ours); ours_hit += len(ours & st)
        n_all = len(stored)
        res["/".join(var)] = {"stocks_stored": n_all, "stocks_scored": ok, "share_within_0.1": r4(within / ok) if ok else None, "surge_flag_agree": r4(surge / ok) if ok else None,
                              "median_abs_diff": r4(float(np.median(diffs))) if diffs else None, "p90_abs_diff": r4(float(np.percentile(diffs, 90))) if diffs else None,
                              "hist_events_stored": rec_n, "hist_recall": r4(rec_hit / rec_n) if rec_n else None, "hist_events_ours": ours_n, "hist_precision": r4(ours_hit / ours_n) if ours_n else None}
        key = (res["/".join(var)]["share_within_0.1"] or 0, res["/".join(var)]["surge_flag_agree"] or 0)
        if best is None or key > best[0]: best = (key, var, R)
    b = res["/".join(best[1])]
    passed = bool((b["share_within_0.1"] or 0) >= VAL["share_within"] and (b["surge_flag_agree"] or 0) >= VAL["surge_agree"]
                  and (b["hist_recall"] or 0) >= VAL["hist_recall"] and (b["hist_precision"] or 0) >= VAL["hist_precision"])
    out = {"session": sess, "thresholds": VAL, "variants": res, "chosen": "/".join(best[1]), "passed": passed,
           "rule": "variant with the highest share within 0.1 (ties: surge agreement); passes only if every threshold holds (registration section 2)"}
    return out, (best[1], best[2]) if passed else (best[1], None)


# ====================================================================================================== rows, outcomes, recipes
def build_rows(P, E, ev_days, t_ref_cap, t_wave_cap):
    T = P.T; U, ADR, RS = E["U"], E["ADR"], E["RS"]; ev = E["ev"]
    RI = np.full((T, P.N), -1, np.int64); cols = {k: [] for k in ("t", "j", "adr", "band", "dec", "x1", "f1", "x20", "fall20", "x5", "x10", "r5", "r10",
                                                                     "ref_net", "ref_gross", "wave_net", "wave_gross")}
    n0 = 0
    for t in ev_days:
        js = np.where(U[t])[0]; n = js.size
        RI[t, js] = np.arange(n0, n0 + n); n0 += n
        adr = ADR[t, js]
        cols["t"].append(np.full(n, t)); cols["j"].append(js); cols["adr"].append(adr); cols["band"].append(K.adr_band(adr)); cols["dec"].append(TS.strength_decile(RS[t, js]))
        o = K.outcomes(ev, P.AC, adr, t, js, H)
        cols["x20"].append(o["x20"].astype(float)); cols["fall20"].append(o["fall20"].astype(float))
        ex = ev["expl"] & ev["valid"]
        cols["x1"].append(ex[t + 1, js].astype(float))
        with np.errstate(all="ignore"):
            c1 = P.AC[t + 1, js] / P.AC[t, js]
            cols["f1"].append(np.where(np.isfinite(c1), (c1 <= 0.95).astype(float), np.nan))
            cols["x5"].append(ex[t + 1:t + 6, js].any(axis=0).astype(float)); cols["x10"].append(ex[t + 1:t + 11, js].any(axis=0).astype(float))
            cols["r5"].append((P.AC[t + 5, js] / P.AC[t, js] - 1) * 100); cols["r10"].append((P.AC[t + 10, js] / P.AC[t, js] - 1) * 100)
        net = np.full(n, np.nan); gross = np.full(n, np.nan)
        if t <= t_ref_cap:
            e = t + 1; o_ = P.AO[e, js]; st = A.stop_raw(P, "LOW3", t, js, o_, adr); st, _, tw, _ = A.apply_bounds(o_, st, adr)
            locked = P.AH[e, js] == P.AL[e, js]
            ok = np.isfinite(o_) & np.isfinite(P.AC[e, js]) & np.isfinite(adr) & ~locked & ~tw & (o_ - st > 0); ii = np.where(ok)[0]
            if ii.size:
                rr = A.simulate(P, js[ii], e, o_[ii], st[ii], fill="open", exits=("HALF3_TRAIL",))
                gross[ii] = rr["gross"]["HALF3_TRAIL"]; net[ii] = gross[ii] - A.cost_r(o_[ii], o_[ii] - st[ii])
        cols["ref_net"].append(net); cols["ref_gross"].append(gross)
        wn = np.full(n, np.nan); wg = np.full(n, np.nan)
        if t <= t_wave_cap:
            e1 = W.entry_e1(P, t, js, adr, "S3"); ii = np.where(e1["ok"])[0]
            if ii.size:
                stp, okk = W.stop_levels(P, "S3", js[ii], e1["d"][ii], e1["entry"][ii], adr[ii]); ii2 = ii[okk]
                if ii2.size:
                    Wn = W.windows(P, js[ii2], e1["d"][ii2])
                    wk = W.walk(Wn, e1["entry"][ii2], stp[okk], adr[ii2], "X4", add=False, free=W.S3_FREE, opt=False)
                    wn[ii2] = wk["net_pct"]; wg[ii2] = wk["gross_pct"]
        cols["wave_net"].append(wn); cols["wave_gross"].append(wg)
    R = {k: np.concatenate(v) for k, v in cols.items()}
    R["t"] = R["t"].astype(int); R["j"] = R["j"].astype(int); R["band"] = R["band"].astype(int); R["dec"] = R["dec"].astype(int)
    return R, RI


def controls(R, T, key):
    """per evening: plain mean, ADR-band mean (T x NB), strength-decile mean (T x 10), each over finite values; groups need 3+"""
    tt, x = R["t"], R[key]; ok = np.isfinite(x); NB = len(K.ADR_BANDS) - 1; out = {}
    s = np.bincount(tt[ok], weights=x[ok], minlength=T); c = np.bincount(tt[ok], minlength=T)
    with np.errstate(all="ignore"): out["all"] = s / np.where(c > 0, c, np.nan)
    for name, g, ng in (("vol", R["band"], NB), ("str", R["dec"], 10)):
        m = ok & (g >= 0); kk = tt[m] * ng + g[m]
        sb = np.bincount(kk, weights=x[m], minlength=T * ng).reshape(T, ng); cb = np.bincount(kk, minlength=T * ng).reshape(T, ng)
        with np.errstate(all="ignore"): out[name] = np.where(cb >= 3, sb / np.maximum(cb, 1), np.nan)
    return out


def ctrl_vals(C, R, ri, kind):
    tt = R["t"][ri]
    if kind == "all": return C["all"][tt]
    g = R["band"][ri] if kind == "vol" else R["dec"][ri]
    return np.where(g >= 0, C[kind][tt, np.maximum(g, 0)], np.nan)


# ====================================================================================================== cell statistics
def rate_cell(R, CT, ri, key, days, t_late0):
    y = R[key][ri]; ok = np.isfinite(y); D = len(days); dpos = np.full(int(max(days)) + 2, -1); dpos[np.asarray(days)] = np.arange(D)
    pos = dpos[R["t"][ri]]; inw = pos >= 0; out = {"n": int((ok & inw).sum()), "rate": r4(np.nanmean(y[ok & inw])) if (ok & inw).any() else None}
    late = np.asarray(days) >= t_late0
    for kind in ("all", "vol", "str"):
        cv = ctrl_vals(CT[key], R, ri, kind); m = ok & inw & np.isfinite(cv)
        h = np.bincount(pos[m], weights=y[m], minlength=D); e = np.bincount(pos[m], weights=cv[m], minlength=D)
        lift = CF.boot_lift(h, e); b = A.boot(h - e)
        lt = CF.boot_lift(h[late], e[late])
        out[kind] = {"n": int(m.sum()), "control_rate": r4(e.sum() / m.sum()) if m.any() else None, "lift": lift, "p": b["p"] if b else 1.0, "late_lift": lt}
    return out


def trade_cell(P, R, CT, ri, key, gkey, t_late0, unit):
    y = R[key][ri]; ok = np.isfinite(y); ri = ri[ok]; y = y[ok]; n = ri.size; out = {"fills": int(n), "unit": unit}
    if n == 0: return out
    tt = R["t"][ri]; g = R[gkey][ri]; js = R["j"][ri]
    ud = np.unique(tt); dser = np.array([y[tt == u].mean() for u in ud])
    out["net_per_trade"] = r4(y.mean()); out["net_per_day"] = A.boot(dser); out["days"] = int(ud.size); out["worst"] = r4(y.min())
    for kind in ("vol", "str", "all"):
        cv = ctrl_vals(CT[key], R, ri, kind); m = np.isfinite(cv)
        if m.any():
            u2 = np.unique(tt[m]); ex = np.array([(y[m] - cv[m])[tt[m] == u].mean() for u in u2])
            out[f"excess_{kind}_per_day"] = A.boot(ex); out[f"excess_{kind}_per_day_mean"] = r4(ex.mean())
    per = {}
    for j, x in zip(js, g): per[int(j)] = per.get(int(j), 0.0) + float(x)
    top = sorted(per, key=per.get, reverse=True)[:5]; tot = float(np.nansum(g)); keep = ~np.isin(js, top)
    out["concentration"] = {"top5_stocks": [P.syms[j] for j in top], "top5_share_of_total_gross": r4(sum(per[j] for j in top) / tot) if tot > 0 else None,
                            "net_per_trade_without_top5": r4(y[keep].mean()) if keep.any() else None, "distinct_stocks": len(per)}
    for nm, m in (("early", tt < t_late0), ("late", tt >= t_late0)):
        if not m.any(): out[nm] = {"fills": 0}; continue
        u2 = np.unique(tt[m]); ds = np.array([y[m][tt[m] == u].mean() for u in u2])
        out[nm] = {"fills": int(m.sum()), "net_per_trade": r4(y[m].mean()), "net_per_day_mean": r4(ds.mean()), "net_per_day": A.boot(ds)}
    return out


def first_rows(member, RI):
    fe = K.first_entry(member, K.T_STAGE0); ri = RI[fe]; return ri[ri >= 0]


def day_series_by(vals_by_t, ts):
    return np.array([vals_by_t[t] for t in ts if t in vals_by_t and np.isfinite(vals_by_t[t])])


def per_eve_mean(R, ri, key):
    y = R[key][ri]; tt = R["t"][ri]; ok = np.isfinite(y); out = {}
    for u in np.unique(tt[ok]): out[int(u)] = float(y[ok][tt[ok] == u].mean())
    return out


# ====================================================================================================== main
def main():
    t_start = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"); t0 = time.time()
    got = md5(PREREG)
    if got != PREREG_MD5: sys.exit(f"registration changed: md5 {got} != {PREREG_MD5}; refusing to run")
    os.environ.pop("STALK_UNTIL", None)
    P = panel_fixed.load_panel(); T, N = P.T, P.N
    print(f"panel {T}x{N} {P.dates[0]}..{P.dates[-1]} ({time.time()-t0:.0f}s)", flush=True)
    E = evenings(P, t0); STATE = E["STATE"]
    fundmask = A.fund_symbol_mask(P); fund_syms = frozenset(s for s, m in zip(P.syms, fundmask) if m)
    t_ev0 = K.T_STAGE0 + K.GAP
    ev_days = [t for t in range(t_ev0, T - H) if t in STATE]; t_late0 = ev_days[int(len(ev_days) * SPLIT)]
    t_ref_cap, t_wave_cap = T - 42, T - 1 - 39 - K.VALID

    # ---------------- signals
    MS, MSE = TS.mswing_panel(P.AC)
    lev = TS.market_index(P.AC, E["U_asym"]); MM, MME = TS.market_mswing(lev)
    n5, n5_last = nifty500_level(P); M5, _ = TS.market_mswing(n5)
    print(f"mswing done ({time.time()-t0:.0f}s)", flush=True)
    mbi_ts = [t for t in range(t_ev0, T) if t in STATE]
    MBI = TS.mbi_series(P, mbi_ts, fund_syms)
    MST = {t: MBI[t].get("state") for t in MBI}
    print(f"MBI done ({time.time()-t0:.0f}s)", flush=True)
    rval, rsel = reactor_validation(P)
    print(f"reactor validation: chosen {rval.get('chosen')} passed {rval.get('passed')} ({time.time()-t0:.0f}s)", flush=True)
    RE = rsel[1] if rsel and rsel[1] is not None else None
    DIR = TS.reactor_dir(P)

    # ---------------- cut-store checks
    cut_checks = []
    for cut in CUTS:
        os.environ["STALK_UNTIL"] = P.dates[cut]; Pc = panel_fixed.load_panel(); os.environ.pop("STALK_UNTIL", None)
        assert Pc.T == cut + 1 and list(Pc.syms) == list(P.syms[:Pc.N])
        nc = Pc.N
        MSc, _ = TS.mswing_panel(Pc.AC)
        dm = np.nanmax(np.abs(np.nan_to_num(MSc - MS[:cut + 1, :nc], nan=0.0))); nanm = int((np.isfinite(MSc) != np.isfinite(MS[:cut + 1, :nc])).sum())
        Uc = np.zeros((cut + 1, nc), bool)
        for t in range(62, cut + 1):
            S = score_day(Pc, t)
            if S is None: continue
            Uc[t] = S["liq"] & ~A.fund_like(Pc, t) & ~fundmask[:nc]
        levc = TS.market_index(Pc.AC, Uc); MMc, _ = TS.market_mswing(levc)
        dmm = float(np.nanmax(np.abs(MMc - MM[:cut + 1])))
        mb = TS.mbi_series(Pc, [t for t in mbi_ts if t <= cut], fund_syms)
        mdiff = sum(1 for t in mb if mb[t].get("state") != MBI[t].get("state") or mb[t].get("warning_day") != MBI[t].get("warning_day"))
        rdiff = None
        if RE is not None:
            REc = TS.reactor_panel(Pc, rsel[0]); rdiff = float(np.nanmax(np.abs(np.nan_to_num(REc - RE[:cut + 1, :nc], nan=0.0))))
        cut_checks.append({"cut_session": P.dates[cut], "mswing_max_abs_diff": r4(dm), "mswing_missing_mismatch": nanm, "market_mswing_max_abs_diff": r4(dmm),
                           "mbi_sessions_compared": len(mb), "mbi_state_or_warning_differences": mdiff, "reactor_max_abs_diff": r4(rdiff) if rdiff is not None else None})
        print(f"cut {P.dates[cut]}: {cut_checks[-1]} ({time.time()-t0:.0f}s)", flush=True)
        if mdiff or nanm or dm > 1e-6 or dmm > 1e-6 or (rdiff is not None and rdiff > 1e-6): sys.exit("cut-store check failed: look-ahead; stopping")
        del Pc

    # ---------------- rows
    R, RI = build_rows(P, E, ev_days, t_ref_cap, t_wave_cap)
    CT = {k: controls(R, T, k) for k in ("x1", "f1", "x20", "fall20", "ref_net", "wave_net")}
    print(f"rows {R['t'].size} ({time.time()-t0:.0f}s)", flush=True)
    U, RS = E["U"], E["RS"]
    cells = {}                     # name -> (p, record path) for FDR

    # ================= A. MBI-EM
    A_out = {}
    st_days = [t for t in mbi_ts if MST.get(t)]
    cnt = {s: sum(1 for t in st_days if MST[t] == s) for s in MBI_STATES}
    runs = CF.runs_of([MST[t] for t in st_days])
    runs = [(r[0], r[1]) for r in runs]
    rl = {s: [n for (x, n) in runs if x == s] for s in MBI_STATES}
    warn_days = [t for t in st_days if MBI[t].get("warning_day")]
    agree = {m: {b: sum(1 for t in st_days if MST[t] == m and STATE[t] == b) for b in A.STATES} for m in MBI_STATES}
    # lead / lag at the last six breadth changes
    order_b = {"falling": 0, "choppy": 1, "rising": 2}; order_m = {"RED": 0, "NEUTRAL": 1, "GREEN": 2}
    bch = [(st_days[i], np.sign(order_b[STATE[st_days[i]]] - order_b[STATE[st_days[i - 1]]])) for i in range(1, len(st_days)) if STATE[st_days[i]] != STATE[st_days[i - 1]]]
    mch = [(st_days[i], np.sign(order_m[MST[st_days[i]]] - order_m[MST[st_days[i - 1]]])) for i in range(1, len(st_days)) if MST[st_days[i]] != MST[st_days[i - 1]]]
    pos = {t: i for i, t in enumerate(st_days)}; turns = []
    for tb, sg in bch[-6:]:
        cand = [(abs(pos[tm] - pos[tb]), pos[tb] - pos[tm], tm) for tm, sm in mch if sm == sg and abs(pos[tm] - pos[tb]) <= 20]
        if cand:
            cand.sort(key=lambda x: (x[0], -x[1])); _, lead, tm = cand[0]
            turns.append({"breadth_change": P.dates[tb], "to": STATE[tb], "direction": "up" if sg > 0 else "down", "mbi_change": P.dates[tm], "mbi_to": MST[tm], "mbi_lead_sessions": int(lead)})
        else:
            turns.append({"breadth_change": P.dates[tb], "to": STATE[tb], "direction": "up" if sg > 0 else "down", "mbi_change": None, "mbi_lead_sessions": None, "note": "no matching MBI change within 20 sessions"})
    lt = mbi_ts[-1]
    A_out["latest"] = {"session": P.dates[lt], "state": MBI[lt].get("state"), "score": MBI[lt].get("score"), "warning_day": MBI[lt].get("warning_day"), "breadth_state": STATE.get(lt)}
    A_out["describe"] = {"evenings": len(st_days), "first": P.dates[st_days[0]], "last": P.dates[st_days[-1]], "counts": cnt,
                         "share_pct": {s: r4(100 * cnt[s] / len(st_days)) for s in MBI_STATES},
                         "run_lengths": {s: {"runs": len(rl[s]), "median": r4(float(np.median(rl[s]))) if rl[s] else None, "longest": max(rl[s]) if rl[s] else None} for s in MBI_STATES},
                         "warning_days": len(warn_days), "agreement_mbi_x_breadth": agree, "last_six_breadth_changes": turns,
                         "mbi_changes": len(mch), "breadth_changes": len(bch)}
    # separation targets: per-evening series
    rows_ev = {t: np.where(R["t"] == t)[0] for t in ev_days}
    base = per_eve_mean(R, np.arange(R["t"].size), "ref_net")
    lead_ri = first_rows(U & (RS >= 95), RI); mot_ri = first_rows(E["MOT"], RI)
    lead = per_eve_mean(R, lead_ri, "ref_net"); mot = per_eve_mean(R, mot_ri, "ref_net")
    expl = {t: float(np.nanmean(R["x1"][rows_ev[t]])) for t in ev_days if rows_ev[t].size}
    targets = {"average_stock_ref_net_R": base, "LEADER_95_ref_net_R": lead, "MOTION_20_ref_net_R": mot, "explosions_per_day_share": expl}
    sep = {}
    for name, ser in targets.items():
        rec = {}
        for axis, lab, states in (("mbi", MST, MBI_STATES), ("breadth", STATE, A.STATES)):
            for win, cond in (("whole", lambda t: True), ("late", lambda t: t >= t_late0)):
                by = {}
                for s in states:
                    xs = [ser[t] for t in sorted(ser) if lab.get(t) == s and cond(t)]
                    b = A.boot(xs) if len(xs) >= MIN_EVE else None
                    by[s] = {"evenings": len(xs), "mean": r4(float(np.mean(xs))) if xs else None, "range": [b["lo"], b["hi"]] if b else None}
                ms_ = [by[s]["mean"] for s in states if by[s]["evenings"] >= MIN_EVE and by[s]["mean"] is not None]
                by["_separation"] = r4(max(ms_) - min(ms_)) if len(ms_) >= 2 else None
                rec[f"{axis}_{win}"] = by
        # non-overlap among MBI states (whole)
        w = rec["mbi_whole"]; rs_ = [(s, w[s]["range"]) for s in MBI_STATES if w[s]["range"]]
        nonover = any(a[1][0] > b[1][1] or b[1][0] > a[1][1] for i, a in enumerate(rs_) for b in rs_[i + 1:])
        sl, bl = rec["mbi_late"]["_separation"], rec["breadth_late"]["_separation"]
        rec["mbi_ranges_non_overlapping"] = bool(nonover); rec["late_separation_mbi_ge_breadth"] = bool(sl is not None and bl is not None and sl >= bl)
        rec["support"] = "support (exploratory)" if (nonover and rec["late_separation_mbi_ge_breadth"]) else "no support"
        g = [ser[t] for t in sorted(ser) if MST.get(t) == "GREEN"]; rr = [ser[t] for t in sorted(ser) if MST.get(t) == "RED"]
        c = TS.contrast(g, rr); rec["green_minus_red"] = c
        bc = TS.contrast([ser[t] for t in sorted(ser) if STATE.get(t) == "rising"], [ser[t] for t in sorted(ser) if STATE.get(t) == "falling"])
        rec["breadth_rising_minus_falling (comparator, not in FDR)"] = bc
        cells[f"A2|{name}|GREEN-RED"] = (c["p"] if c else 1.0, ("A", "separation", name))
        # joint table
        joint = {}
        for m in MBI_STATES:
            for b in A.STATES:
                xs = [ser[t] for t in sorted(ser) if MST.get(t) == m and STATE.get(t) == b]
                if len(xs) >= MIN_EVE:
                    bb = A.boot(xs); joint[f"{m}|{b}"] = {"evenings": len(xs), "mean": r4(float(np.mean(xs))), "range": [bb["lo"], bb["hi"]] if bb else None}
                else: joint[f"{m}|{b}"] = {"evenings": len(xs), "note": "too few"}
        rec["joint"] = joint; sep[name] = rec
    A_out["separation"] = sep
    # warning day
    wset = set(warn_days); wr = {}
    for key in ("r5", "r10", "x5", "x10"):
        ser = {t: float(np.nanmean(R[key][rows_ev[t]])) for t in ev_days if rows_ev[t].size and t in MST and MST[t]}
        a = [ser[t] for t in sorted(ser) if t in wset]; b = [ser[t] for t in sorted(ser) if t not in wset]
        c = TS.contrast(a, b); wr[key] = {"warning_evenings": len(a), "other_evenings": len(b), "warning_mean": r4(float(np.mean(a))) if a else None,
                                          "other_mean": r4(float(np.mean(b))) if b else None, "contrast": c}
        cells[f"A3|warning|{key}"] = (c["p"] if c else 1.0, ("A", "warning", key))
    A_out["warning"] = wr
    A_out["mbi_universe"] = {"rule": "teachers.dispatcher.liquid_universe (Rs 1 crore median turnover over the 20 sessions before, 15+ prints, a close) minus asym_core's fund symbols (the NSE ETF list is not in this copy)",
                             "closes": "panel_fixed adjusted closes from the store's first file (2024-12-11); the 200-EMA component is seeded there"}
    # stored 8 Nov comparison (teachers.json, raw closes, 420-day window, ETF list)
    try:
        tj = json.loads((PUB / "teachers.json").read_text(encoding="utf-8")); s8 = tj["session"]; t8 = P.dates.index(s8)
        ours = MBI.get(t8) or TS.mbi_at(*TS.frames(P), t8, fund_syms)
        A_out["stored_comparison"] = {"session": s8, "stored_state": tj["market"]["mbi"]["state"], "ours_state": ours.get("state"), "stored_score": tj["market"]["mbi"]["score"], "ours_score": ours.get("score"),
                                      "stored_universe_n": tj["market"]["mbi"].get("universe_n"), "ours_universe_n": ours.get("universe_n"),
                                      "components": {k: {"stored": v["value"], "stored_colour": v["colour"], "ours": (ours.get("components") or {}).get(k, {}).get("value"), "ours_colour": (ours.get("components") or {}).get(k, {}).get("colour")}
                                                     for k, v in tj["market"]["mbi"]["components"].items()}}
    except Exception as exc:  # noqa: BLE001
        A_out["stored_comparison"] = {"error": str(exc)}

    # ================= B. Mswing
    B_out = {}
    DIFF = MS - MM[:, None]
    with np.errstate(all="ignore"):
        TOP = np.zeros((T, N), bool); P70 = np.zeros((T, N), bool)
        for t in range(t_ev0, T):
            u = U[t] & np.isfinite(MS[t])
            if u.sum() >= 20:
                TOP[t] = u & (MS[t] >= np.percentile(MS[t, u], 90)); P70[t] = u & (MS[t] < np.percentile(MS[t, u], 70))
        ABOVE_R = U & (DIFF > 0) & (MS > MSE)
        CROSS = U & TS.cross_up_within(DIFF, 5)
    sets = {"M_TOP10": U & TOP, "M_ABOVE_RISING": ABOVE_R, "M_CROSS5": CROSS, "RS95": U & (RS >= 95), "RS80": U & (RS >= 80)}
    desc = {"MS_NOT_RS": U & TOP & (RS < 80), "RS_NOT_MS": U & (RS >= 95) & P70}
    ARI = {}
    for name, m in list(sets.items()) + list(desc.items()):
        ri = first_rows(m, RI); ARI[name] = ri
        rec = {"first_entries": int(ri.size), "in_fdr": name in sets}
        for key in ("x20", "fall20", "x1", "f1"): rec[key] = rate_cell(R, CT, ri, key, ev_days, t_late0)
        rec["ref"] = trade_cell(P, R, CT, ri, "ref_net", "ref_gross", t_late0, "net R")
        rec["wave"] = trade_cell(P, R, CT, ri, "wave_net", "wave_gross", t_late0, "net % of entry")
        x = rec["x20"]["str"]
        rec["rate_support"] = ("support (exploratory)" if (x["lift"] and x["lift"]["lo"] > 1 and x["late_lift"] and x["late_lift"]["lift"] > 1) else "no support") if name in sets else "descriptive (not in the FDR family)"
        B_out[name] = rec
        if name in sets:
            cells[f"B|{name}|x20_vs_same_strength"] = (x["p"], ("B", name, "x20"))
            cells[f"B|{name}|ref_net_R_per_day"] = ((rec["ref"].get("net_per_day") or {}).get("p", 1.0), ("B", name, "ref"))
            cells[f"B|{name}|wave_net_pct_per_day"] = ((rec["wave"].get("net_per_day") or {}).get("p", 1.0), ("B", name, "wave"))
    # rank correlation
    rhos = []
    for t in ev_days:
        u = U[t]; rho = TS.spearman(MS[t, u], RS[t, u])
        if np.isfinite(rho): rhos.append(rho)
    B_meta = {"spearman_mswing_vs_strength": {"evenings": len(rhos), "median": r4(float(np.median(rhos))), "q25": r4(float(np.percentile(rhos, 25))), "q75": r4(float(np.percentile(rhos, 75)))}}
    # NIFTY 500 cross-check
    tl = P.dates.index(n5_last) if n5_last in P.dates else T - 1
    okk = np.isfinite(MM) & np.isfinite(M5); okk[tl + 1:] = False
    corr = float(np.corrcoef(MM[okk], M5[okk])[0, 1]) if okk.sum() > 10 else None
    agree_n = agree_d = 0
    for t in ev_days:
        if t > tl or not (np.isfinite(MM[t]) and np.isfinite(M5[t])): continue
        u = U[t] & np.isfinite(MS[t]); agree_n += int(((MS[t, u] > MM[t]) == (MS[t, u] > M5[t])).sum()); agree_d += int(u.sum())
    with np.errstate(all="ignore"): AR5 = U & ((MS - M5[:, None]) > 0) & (MS > MSE)
    AR5[tl + 1:] = False; days5 = [t for t in ev_days if t <= tl]
    ri5 = first_rows(AR5, RI); ri_ar = ARI["M_ABOVE_RISING"]; ri_ar = ri_ar[R["t"][ri_ar] <= tl]
    B_meta["nifty500_cross_check"] = {"last_date": n5_last, "corr_market_mswing_proxy_vs_nifty500": r4(corr), "same_side_share": r4(agree_n / agree_d) if agree_d else None,
                                      "M_ABOVE_RISING_nifty500_x20_vs_same_strength": rate_cell(R, CT, ri5, "x20", days5, t_late0)["str"],
                                      "M_ABOVE_RISING_proxy_same_evenings_x20_vs_same_strength": rate_cell(R, CT, ri_ar, "x20", days5, t_late0)["str"]}
    B_meta["market_series"] = "equal-weight universe index (the script's NIFTYMIDSML400 is not in the daily files; the index feed here ends " + str(n5_last) + ")"
    B_out["_meta"] = B_meta

    # ================= C. Reactor
    C_out = {"validation": rval}
    A5 = None
    if RE is not None:
        R1 = TS.round1(RE)
        with np.errstate(all="ignore"):
            AS = U & (R1 >= TS.SURGE) & (DIR == 1); DS = U & (R1 >= TS.SURGE) & (DIR == 0)
        NOS = AS & ~((E["VX"] >= 4) | (E["DZ"] >= 2) | (E["PK"] == 1))
        for name, m in (("A_SURGE", AS), ("D_SURGE", DS), ("A_NOSIGN", NOS)):
            ri = first_rows(m, RI); rec = {"first_entries": int(ri.size)}
            for key in ("x20", "fall20", "x1", "f1"): rec[key] = rate_cell(R, CT, ri, key, ev_days, t_late0)
            if name != "A_NOSIGN":
                rec["ref"] = trade_cell(P, R, CT, ri, "ref_net", "ref_gross", t_late0, "net R"); rec["wave"] = trade_cell(P, R, CT, ri, "wave_net", "wave_gross", t_late0, "net % of entry")
                tt_, jj_ = R["t"][ri], R["j"][ri]
                rec["signs_share_pct"] = {"vol_4x": r4(100 * np.nanmean(E["VX"][tt_, jj_] >= 4)), "deliv_z_2": r4(100 * np.nanmean(E["DZ"][tt_, jj_] >= 2)), "pocket": r4(100 * np.nanmean(E["PK"][tt_, jj_] == 1)),
                                         "any": r4(100 * np.nanmean((E["VX"][tt_, jj_] >= 4) | (E["DZ"][tt_, jj_] >= 2) | (E["PK"][tt_, jj_] == 1)))}
                cells[f"C|{name}|x20_vs_same_strength"] = (rec["x20"]["str"]["p"], ("C", name, "x20"))
                cells[f"C|{name}|x1_vs_same_volatility"] = (rec["x1"]["vol"]["p"], ("C", name, "x1"))
                cells[f"C|{name}|ref_net_R_per_day"] = ((rec["ref"].get("net_per_day") or {}).get("p", 1.0), ("C", name, "ref"))
                cells[f"C|{name}|wave_net_pct_per_day"] = ((rec["wave"].get("net_per_day") or {}).get("p", 1.0), ("C", name, "wave"))
            else:
                cells["C|A_NOSIGN|x20_vs_same_strength"] = (rec["x20"]["str"]["p"], ("C", name, "x20"))
            x = rec["x20"]["str"]
            rec["rate_support"] = "support (exploratory)" if (x["lift"] and x["lift"]["lo"] > 1 and x["late_lift"] and x["late_lift"]["lift"] > 1) else "no support"
            C_out[name] = rec
        rhos = []
        for t in ev_days:
            u = U[t]; rho = TS.spearman(RE[t, u], E["VX"][t, u])
            if np.isfinite(rho): rhos.append(rho)
        C_out["spearman_reactor_vs_vol_x"] = {"evenings": len(rhos), "median": r4(float(np.median(rhos))) if rhos else None}
        A5 = np.zeros((T, N), bool)
        for t in range(T): A5[t] = AS[max(0, t - 4):t + 1].any(axis=0)
    else:
        C_out["not_run"] = "the formula did not reproduce the stored values to the registered thresholds; stored reactorHist covers 40 sessions to the stored session only"

    # ================= D. combined
    D_out = {}
    NR = np.zeros((T, N), bool)
    for t in MST:
        if MST[t] in ("GREEN", "NEUTRAL"): NR[t] = U[t]
    if A5 is not None:
        S80 = U & (RS >= 80)
        dsets = {"COMB": S80 & NR & A5, "RS80&NOT_RED": S80 & NR, "RS80&A5": S80 & A5, "NOT_RED&A5": NR & A5, "RS80": S80, "NOT_RED": NR, "A5": U & A5}
        for name, m in dsets.items():
            ri = first_rows(m, RI); rec = {"first_entries": int(ri.size), "ref": trade_cell(P, R, CT, ri, "ref_net", "ref_gross", t_late0, "net R"),
                                           "x20": rate_cell(R, CT, ri, "x20", ev_days, t_late0)}
            D_out[name] = rec; cells[f"D|{name}|ref_net_R_per_day"] = ((rec["ref"].get("net_per_day") or {}).get("p", 1.0), ("D", name, "ref"))
    else:
        D_out["not_run"] = "needs the Reactor surge (part C not run)"

    # ================= FDR
    names = sorted(cells); ps = [cells[n][0] if cells[n][0] is not None else 1.0 for n in names]; qs = A.bh(ps)
    fdr = {n: {"p": r4(p), "q": r4(q), "q_le_0.10": bool(q <= Q_FDR)} for n, p, q in zip(names, ps, qs)}
    # support words that need q
    for name in ("M_TOP10", "M_ABOVE_RISING", "M_CROSS5", "RS95", "RS80"):
        rec = B_out[name]; q = fdr[f"B|{name}|x20_vs_same_strength"]["q"]
        rec["rate_support"] = rec["rate_support"] if q is not None and q <= Q_FDR else "no support"
        for rk in ("ref", "wave"):
            c = rec[rk]; qq = fdr[f"B|{name}|{'ref_net_R_per_day' if rk == 'ref' else 'wave_net_pct_per_day'}"]["q"]
            a, e, w5 = c.get("net_per_day"), c.get("excess_str_per_day"), (c.get("concentration") or {}).get("net_per_trade_without_top5")
            c["support"] = "too few to read" if c["fills"] < MIN_FILLS else ("candidate for forward paper (not an edge)" if (a and a["lo"] > 0 and e and e["lo"] > 0 and w5 is not None and w5 > 0 and qq <= Q_FDR) else "no support")
    for name in ("A_SURGE", "D_SURGE", "A_NOSIGN"):
        if name in C_out:
            q = fdr[f"C|{name}|x20_vs_same_strength"]["q"]
            if not (q is not None and q <= Q_FDR): C_out[name]["rate_support"] = "no support"
    for k in sep:
        q = fdr[f"A2|{k}|GREEN-RED"]["q"]; sep[k]["green_minus_red_q"] = q
    if "COMB" in D_out:
        c = D_out["COMB"]["ref"]; q = fdr["D|COMB|ref_net_R_per_day"]["q"]; a = c.get("net_per_day")
        others = [D_out[k]["ref"].get("net_per_trade") for k in D_out if k != "COMB"]
        om = [(D_out[k]["ref"].get("net_per_day") or {}).get("mean") for k in D_out if k != "COMB"]
        w5 = (c.get("concentration") or {}).get("net_per_trade_without_top5")
        D_out["COMB"]["support"] = "too few to read" if c["fills"] < MIN_FILLS else ("support (exploratory)" if (a and a["lo"] > 0 and q <= Q_FDR and all(x is not None and a["mean"] > x for x in om) and w5 is not None and w5 > 0) else "no support")

    out = {"_meta": {"title": "Tool signals: Mswing, MBI-EM, Reactor (16 Nov 2026)", "status": EXPL,
                     "prereg": str(PREREG.relative_to(ROOT)), "prereg_md5": got, "prereg_written_utc": PREREG_WRITTEN_UTC,
                     "prereg_mtime_utc": datetime.fromtimestamp(PREREG.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "run_started_utc": t_start,
                     "store": [P.dates[0], P.dates[-1]], "sessions": T, "symbols": N, "loader": panel_fixed.PRICE_LOADER,
                     "evenings": {"rates": [P.dates[ev_days[0]], P.dates[ev_days[-1]], len(ev_days)], "late_from": P.dates[t_late0],
                                  "ref_cap": P.dates[t_ref_cap], "wave_cap": P.dates[t_wave_cap]},
                     "fund_symbols_excluded": len(fund_syms), "rows": int(R["t"].size), "cut_store_checks": cut_checks,
                     "cells_in_fdr": len(names), "cells_q_le_0.10": int(sum(1 for v in fdr.values() if v["q_le_0.10"])),
                     "changed_after_registration": ["after the first run (same rules, same numbers): the two descriptive disagreement rows (MS_NOT_RS, RS_NOT_MS) had been given a support word without an FDR q; they are now labelled descriptive", "after the first run: the inventory table (a map, not a test) and the latest MBI read were added to the JSON so the report is generated from it alone", "after the independent audit (no rule or number changed): the ChopScore inventory row corrected (it is computed in web/tools/build_edge.py, not a spec only)"],
                     "note_top5_share": "top5_share_of_total_gross = the top five stocks' summed gross over the cell's summed gross; above 1 means the top five exceed the cell's whole total; null when the total is at or under zero"},
           "inventory": [dict(zip(("signal", "where", "history_here", "testable_now", "why"), r)) for r in INVENTORY],
           "A_mbi": A_out, "B_mswing": B_out, "C_reactor": C_out, "D_combined": D_out, "fdr": fdr}
    OUT.write_text(json.dumps(out, indent=1, sort_keys=False, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({time.time()-t0:.0f}s); cells {len(names)}, q<=0.10: {out['_meta']['cells_q_le_0.10']}")


if __name__ == "__main__":
    main()
