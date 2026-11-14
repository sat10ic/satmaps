#!/usr/bin/env python3
"""Combined factors (14 Nov 2026). Owner: "What about combining factors like the stage (1&2), history of big moves, already some presence
being spotted by DIIs and FIIs etc?" + "Also factors like high ADR, base formation, VCP like signs, valid RHS". Does a slower POOL built
from several factors together go on to make big moves over the following weeks at a rate, and with a risk-to-reward, that no single factor
gives? Definitions: web/tools/combo_core.py (fixed in the orchestrator's brief before any result was seen). Writes design/data/combo_factors.json
and web/public/data/combo_pool.json. Usage: BHAV=<folder> python3 tools/research/combo_factors.py
"""
import hashlib, json, sys, time, warnings
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(ROOT / "tools" / "research"))
from stalk_core import load_panel, score_day, DATA, PUB
import asym_core as A
import explosion_core as X
import combo_core as K
warnings.simplefilter("ignore", RuntimeWarning)

T_ROW0 = 149                     # first evening with rows (placebo reads outcomes 60 sessions before the first event evening, 209)
PLACEBO = 60
SPLIT = 0.6
H20 = 20
MIN_EVENTS = 60
OUTS = ("x10", "x20", "xv20", "run20", "runv20", "fall20")
ENTRIES = ("open", "bs20", "pivot")
SEED = 11
FEEDS = DATA / "feeds"


def r4(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 4)


def md5_list(xs): return hashlib.md5("\n".join(sorted(xs)).encode()).hexdigest()


def jl(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")] if path.exists() else []


def boot_lift(h, e, n=2000, block=10, seed=SEED):
    """lift = sum h / sum e over evenings in order; 90% range from the 10-session block bootstrap over evenings"""
    h, e = np.asarray(h, float), np.asarray(e, float); D = h.size
    if D < 2 * block or e.sum() <= 0: return None
    rng = np.random.default_rng(seed); nb = int(np.ceil(D / block))
    st = rng.integers(0, D - block + 1, size=(n, nb)); idx = (st[:, :, None] + np.arange(block)[None, None, :]).reshape(n, -1)[:, :D]
    with np.errstate(all="ignore"):
        L = h[idx].sum(1) / e[idx].sum(1)
    lo, hi = np.nanpercentile(L, [5, 95])
    return {"lift": r4(h.sum() / e.sum()), "lo": r4(lo), "hi": r4(hi), "hits": int(h.sum()), "expected": r4(e.sum())}


def runs_of(seq):
    out = []
    for s in seq:
        if not out or out[-1][0] != s: out.append([s, 0])
        out[-1][1] += 1
    return out


def inventory():
    """institutional data in this copy: coverage, rows by month, classes"""
    inv = {}
    deals = jl(FEEDS / "deals.jsonl")
    cls = {}; cls_rt = {}; mon = {}
    for r in deals:
        cls[r.get("client_class")] = cls.get(r.get("client_class"), 0) + 1
        k = f"{r.get('client_class')}|round_trip={r.get('round_trip')}"; cls_rt[k] = cls_rt.get(k, 0) + 1
        mon[r["date"][:7]] = mon.get(r["date"][:7], 0) + 1
    inst = [r for r in deals if r.get("client_class") in K.INST_CLASSES and r.get("round_trip") is not True]
    inv["deals.jsonl"] = {"rows": len(deals), "first": min(r["date"] for r in deals), "last": max(r["date"] for r in deals), "rows_by_month": dict(sorted(mon.items())),
                          "client_class_rows": dict(sorted(cls.items(), key=lambda kv: -kv[1])), "client_class_by_round_trip": dict(sorted(cls_rt.items())),
                          "distinct_symbols": len({r["symbol"] for r in deals}), "kinds": {k: sum(1 for r in deals if r.get("kind") == k) for k in ("BULK", "BLOCK")},
                          "institutional_rows_used": len(inst), "institutional_buy_rows_used": sum(1 for r in inst if r.get("side") == "BUY"),
                          "institutional_symbols": len({r["symbol"] for r in inst}),
                          "rows_with_publication_time": sum(1 for r in deals if r.get("published_at")),
                          "classes_used": {"institutional": list(K.INST_CLASSES), "DII-type": list(K.DII_CLASSES), "FII-type": list(K.FII_CLASSES),
                                           "not used": "BROKER_PROP (broker proprietary desks), CORPORATE, INDIVIDUAL, UNKNOWN (mixed: small funds, AIF-like names, individuals; cannot be split without a client list), and every round_trip row"},
                          "note": "the file has no separate pension or alternative-fund class; BANK (19 rows) mixes Indian and foreign banks and is put with DII-type"}
    ins = jl(FEEDS / "insider.jsonl"); mon = {}; modes = {}
    for r in ins:
        mon[r["filed_date"][:7]] = mon.get(r["filed_date"][:7], 0) + 1; modes[r.get("mode")] = modes.get(r.get("mode"), 0) + 1
    buys = [r for r in ins if K.insider_buy(r)]
    inv["insider.jsonl"] = {"rows": len(ins), "first_filed": min(r["filed_date"] for r in ins), "last_filed": max(r["filed_date"] for r in ins), "rows_by_filing_month": dict(sorted(mon.items())),
                            "modes_top": dict(sorted(modes.items(), key=lambda kv: -kv[1])[:12]), "market_purchases_used": len(buys), "market_purchase_symbols": len({r["symbol"] for r in buys}),
                            "promoter_rows_among_purchases": sum(1 for r in buys if r.get("is_promoter")), "distinct_symbols": len({r["symbol"] for r in ins}),
                            "dating": "filed_date (and filed_at with a time) are separate from trade_from / trade_to; PI uses the filing date"}
    fc = jl(FEEDS / "fiidii_cash.jsonl")
    inv["fiidii_cash.jsonl"] = {"rows": len(fc), "dates": sorted({r["date"] for r in fc}), "note": "market-level FII / DII cash flow; only five sessions (2026-10-30 .. 2026-11-08): cannot give a backdrop over the window"}
    fp = jl(FEEDS / "fpi_investment.jsonl")
    inv["fpi_investment.jsonl"] = {"rows": len(fp), "first": min(r["date"] for r in fp), "last": max(r["date"] for r in fp), "rows_in_store_window": sum(1 for r in fp if r["date"] >= "2024-12-11"),
                                   "note": "NSDL daily FPI equity net investment by reporting date (market level, foreign only); used for the flow-backdrop thirds. There is no domestic-institution series over the window."}
    sh = jl(FEEDS / "shareholding.jsonl"); q = {}
    for r in sh: q[r["quarter_end"]] = q.get(r["quarter_end"], 0) + 1
    inv["shareholding.jsonl"] = {"rows": len(sh), "quarters": dict(sorted(q.items())), "first_published": min(r["published_at"][:10] for r in sh if r.get("published_at")),
                                 "last_published": max(r["published_at"][:10] for r in sh if r.get("published_at")), "distinct_symbols": len({r["symbol"] for r in sh}),
                                 "rows_with_quarter_change": sum(1 for r in sh if r.get("d_fpi_pp") is not None),
                                 "note": "PER-STOCK quarterly shareholding (FPI %, mutual fund %, insurance %, other DII %) from the NSE XBRL filings, four quarters (Dec 2025 .. Sep 2026), each with its publication time. The brief expected no such file; it IS in this copy. Quarter-on-quarter changes exist only from the March 2026 filings (published April-May 2026), so it covers about the last 130 sessions. Used here ONLY as a labelled supplementary measure (PS), not in the tiers or the q family, because it was not in the pre-registered pools."}
    return inv


def shareholding_flags(P, U_all):
    """supplementary PS: the latest shareholding filing PUBLISHED on or before evening t shows a quarter-on-quarter rise in institutional
    holding (FPI + MF + insurance + other DII percentage points > 0). Also the FII-only and DII-only versions. T x N bool, and the first
    evening every stock with a March-2026 filing could carry a change (2026-05-15: the last March-quarter publication)."""
    rows = jl(FEEDS / "shareholding.jsonl"); idx = {s: j for j, s in enumerate(P.syms)}; T, N = P.T, P.N
    ps = np.zeros((T, N), bool); psf = np.zeros((T, N), bool); psd = np.zeros((T, N), bool)
    by = {}
    for r in rows:
        j = idx.get(r["symbol"])
        if j is None or not r.get("published_at"): continue
        k = K.date_to_session(P.dates, r["published_at"][:10])
        if k is None: continue
        hm = r["published_at"][11:16]
        if hm > "15:30" and k < T and P.dates[k] == r["published_at"][:10]: k += 1         # published after the close: from the next evening
        if k >= T: continue
        by.setdefault(j, []).append((k, r))
    for j, lst in by.items():
        lst.sort(key=lambda x: x[0])
        for i, (k, r) in enumerate(lst):
            k2 = lst[i + 1][0] if i + 1 < len(lst) else T
            if r.get("d_fpi_pp") is None: continue
            di = sum(float(r.get(c) or 0) for c in ("d_fpi_pp", "d_mf_pp", "d_insurance_pp", "d_other_dii_pp"))
            dd = sum(float(r.get(c) or 0) for c in ("d_mf_pp", "d_insurance_pp", "d_other_dii_pp"))
            ps[k:k2, j] = di > 0; psf[k:k2, j] = float(r.get("d_fpi_pp") or 0) > 0; psd[k:k2, j] = dd > 0
    k0 = K.date_to_session(P.dates, "2026-05-15")
    return ps & U_all, psf & U_all, psd & U_all, k0


def fpi_flow(P):
    rows = jl(FEEDS / "fpi_investment.jsonl"); T = P.T; v = np.zeros(T); seen = np.zeros(T, bool)
    for r in rows:
        if r["date"] < P.dates[0]: continue
        k = K.date_to_session(P.dates, r["date"])
        if k is None: continue
        v[k] += float(r.get("fpi_net_cr") or 0); seen[k] = True
    c = np.concatenate([[0.0], np.cumsum(v)]); out = np.full(T, np.nan)
    for t in range(10, T): out[t] = c[t + 1] - c[t - 9]
    return out, seen


def main():
    t0 = time.time()
    ac_path = ROOT / "web" / "tools" / "asym_core.py"
    P = load_panel(); T, N = P.T, P.N; syms = np.array(P.syms)
    ev = X.events(P); Xc = X.precompute(P, ev); Po = X.OptPanel(P)
    fundmask = A.fund_symbol_mask(P); excluded = [s for s, m in zip(P.syms, fundmask) if m]
    fund_n, fund_md5 = len(excluded), md5_list(excluded)
    print(f"panel {T}x{N} {P.dates[0]}..{P.dates[-1]}; fund screen {fund_n} md5 {fund_md5} ({time.time()-t0:.0f}s)")
    deals = jl(FEEDS / "deals.jsonl"); insider = jl(FEEDS / "insider.jsonl")
    C = K.context(P, Xc, deals, insider)
    print(f"context: PD from {P.dates[C.pd_from]}, PI from {P.dates[C.pi_from]} ({time.time()-t0:.0f}s)")

    # ---------------- per evening: universe, flags, rows, outcomes, orders
    FL = {f: np.zeros((T, N), bool) for f in K.FLAGS}; U_all = np.zeros((T, N), bool)
    ADR = np.full((T, N), np.nan); STATE = {}; PPP = {k: np.zeros((T, N), bool) for k in ("pp_acc", "pp_ds", "pp_tk")}
    HB = np.full((T, N), np.nan)                     # base high H (pivot trigger / 1.001)
    base_info = {}
    rows = {k: [] for k in ("t", "j", "adr", "band", "full20") + OUTS + ("n20",)}
    RI = np.full((T, N), -1, np.int64); nrow = 0
    opn = {k: [] for k in ("ok", "hit3", "hit5", "net", "gross", "risk", "too_wide", "locked")}
    queue = {"bs20": {}, "pivot": {}}; ordr = {e: {k: [] for k in ("filled", "d", "entry", "stop", "work", "expired", "complete")} for e in ("bs20", "pivot")}
    n_liq = n_removed = 0
    for t in range(T_ROW0, T):
        S = score_day(P, t)
        if S is None: continue
        U = X.universe_mask(P, t, S); U_all[t] = U; STATE[t] = S["state"]; ADR[t] = S["adr"]
        n_liq += int(S["liq"].sum()); n_removed += int((S["liq"] & ~U).sum())
        js = np.where(U)[0]; n = js.size
        if t >= K.T_STAGE0:
            f, extra = K.evening_flags(P, t, S, U, C)
            for k in K.FLAGS: FL[k][t] = f[k]
            for k in PPP: PPP[k][t] = extra[k]
            HB[t] = extra["base"]["H"]
            if t == T - 1: base_info = extra["base"]
        RI[t, js] = np.arange(nrow, nrow + n); nrow += n
        adr = S["adr"][js]
        rows["t"].append(np.full(n, t)); rows["j"].append(js); rows["adr"].append(adr); rows["band"].append(K.adr_band(adr))
        full = t + H20 <= T - 1; rows["full20"].append(np.full(n, full))
        if full:
            o = K.outcomes(ev, P.AC, adr, t, js)
            for k in OUTS + ("n20",): rows[k].append(o[k].astype(float))
        else:
            for k in OUTS + ("n20",): rows[k].append(np.full(n, np.nan))
        # next-open entry, LOW3 stop with floor / ceiling (the asymmetry map's rule)
        z = {k: np.full(n, np.nan) for k in opn}
        if t + 1 <= T - 1:
            e = t + 1; o_ = P.AO[e, js]; st = A.stop_raw(P, "LOW3", t, js, o_, adr); st, wid, tw, _ = A.apply_bounds(o_, st, adr)
            locked = P.AH[e, js] == P.AL[e, js]
            ok = np.isfinite(o_) & np.isfinite(P.AC[e, js]) & np.isfinite(adr) & ~locked & ~tw & (o_ - st > 0)
            z["too_wide"] = tw.astype(float); z["locked"] = locked.astype(float); z["ok"] = ok.astype(float)
            ii = np.where(ok)[0]
            if ii.size:
                res = A.simulate(P, js[ii], e, o_[ii], st[ii], fill="open", exits=("HALF3_TRAIL",))
                ks = list(A.KS); r_ = o_[ii] - st[ii]
                z["hit3"][ii] = res["hit"][ks.index(3)]; z["hit5"][ii] = res["hit"][ks.index(5)]
                z["gross"][ii] = res["gross"]["HALF3_TRAIL"]; z["net"][ii] = res["gross"]["HALF3_TRAIL"] - A.cost_r(o_[ii], r_)
                z["risk"][ii] = r_ / o_[ii] * 100
        for k in opn: opn[k].append(z[k])
        # standing buy-stops
        for ename in ("bs20", "pivot"):
            zz = {k: np.full(n, np.nan) for k in ordr[ename]}
            if t + 1 <= T - 1 and (ename == "bs20" or t >= K.T_STAGE0):
                trig = K.trig_bs20(P.AH, t, js) if ename == "bs20" else K.trig_pivot(HB[t, js])
                so = K.standing_order(P.AO, P.AH, P.AL, P.AC, t, js, trig, adr, look=5 if ename == "bs20" else 10)
                zz["filled"] = so["filled"].astype(float); zz["d"] = so["d"].astype(float); zz["entry"] = so["entry"]; zz["stop"] = so["stop"]
                zz["work"] = so["working_days"].astype(float); zz["expired"] = so["expired"].astype(float); zz["complete"] = np.full(n, float(so["window_complete"]))
                for i in np.where(so["filled"])[0]:
                    queue[ename].setdefault(int(so["d"][i]), []).append((int(RI[t, js[i]]), int(js[i]), float(so["entry"][i]), float(so["stop"][i])))
            for k in ordr[ename]: ordr[ename][k].append(zz[k])
        if t % 50 == 0: print(f"  t={t} {P.dates[t]} rows {nrow} ({time.time()-t0:.0f}s)")
    R = {k: np.concatenate(v) for k, v in rows.items()}
    for k, v in opn.items(): R["open_" + k] = np.concatenate(v)
    for e in ordr:
        for k, v in ordr[e].items(): R[f"{e}_{k}"] = np.concatenate(v)
    tt, jj = R["t"].astype(int), R["j"].astype(int); NR = tt.size
    print(f"rows {NR} ({time.time()-t0:.0f}s)")

    # ---------------- capture both bounds for every standing-order fill (unique stock per call: capture patches one copy per stock)
    for e in ("bs20", "pivot"):
        for k in ("hit3_p", "hit3_o", "hit5_p", "hit5_o", "net_p", "net_o", "gross_p", "gross_o", "risk", "day_r", "saved", "fd_expl"): R[f"{e}_{k}"] = np.full(NR, np.nan)
        for d in sorted(queue[e]):
            items = queue[e][d]
            while items:
                seen = set(); layer = []; rest = []
                for it in items:
                    (rest if it[1] in seen else layer).append(it); seen.add(it[1])
                items = rest
                ri = np.array([x[0] for x in layer]); js_ = np.array([x[1] for x in layer]); en = np.array([x[2] for x in layer]); sp = np.array([x[3] for x in layer])
                out = X.capture(P, Po, d, js_, en, sp)
                R[f"{e}_hit3_p"][ri] = out["pess"]["hit3"]; R[f"{e}_hit3_o"][ri] = out["opt"]["hit3"]; R[f"{e}_hit5_p"][ri] = out["pess"]["hit5"]; R[f"{e}_hit5_o"][ri] = out["opt"]["hit5"]
                R[f"{e}_net_p"][ri] = out["pess"]["net"]["HALF3_TRAIL"]; R[f"{e}_net_o"][ri] = out["opt"]["net"]["HALF3_TRAIL"]
                R[f"{e}_gross_p"][ri] = out["pess"]["gross"]["HALF3_TRAIL"]; R[f"{e}_gross_o"][ri] = out["opt"]["gross"]["HALF3_TRAIL"]
                R[f"{e}_risk"][ri] = (en - sp) / en * 100; R[f"{e}_day_r"][ri] = (P.AC[d, js_] - en) / (en - sp); R[f"{e}_saved"][ri] = out["opt"]["saved"]
                R[f"{e}_fd_expl"][ri] = ev["expl"][d, js_]
        print(f"capture {e}: {int(np.isfinite(R[f'{e}_net_p']).sum())} trades ({time.time()-t0:.0f}s)")

    # ---------------- windows
    t_ev0 = K.T_STAGE0 + K.GAP
    ev_days = [t for t in range(t_ev0, T - H20) if t in STATE]                 # event evenings with a full 20-session outcome window
    cut = int(len(ev_days) * SPLIT); t_late0 = ev_days[cut]
    # next open: entry t+1 plus 40 sessions inside the store; buy-stops: a fill on t+10 still has its 40 sessions (t + 10 + 39 <= T - 1)
    cap = {"open": T - 1 - A.HORIZON, "bs20": T - 1 - 39 - K.VALID, "pivot": T - 1 - 39 - K.VALID}
    st_days = [t for t in range(K.T_STAGE0, T - H20) if t in STATE]
    runs = runs_of([STATE[t] for t in st_days]); run_id = {}; k_ = 0
    for ri_, (s_, n_) in enumerate(runs):
        for _ in range(n_): run_id[st_days[k_]] = ri_; k_ += 1
    print(f"event evenings {P.dates[ev_days[0]]}..{P.dates[ev_days[-1]]} ({len(ev_days)}), late from {P.dates[t_late0]}; R caps open {P.dates[cap['open']]}, buy-stop {P.dates[cap['bs20']]}")

    # ---------------- controls per evening (plain and ADR-band matched)
    NB = len(K.ADR_BANDS) - 1; band = R["band"].astype(int); bok = band >= 0
    def day_means(val, ok):
        s = np.bincount(tt[ok], weights=val[ok], minlength=T); c = np.bincount(tt[ok], minlength=T)
        kk = tt[ok & bok] * NB + band[ok & bok]
        sb = np.bincount(kk, weights=val[ok & bok], minlength=T * NB).reshape(T, NB); cb = np.bincount(kk, minlength=T * NB).reshape(T, NB)
        with np.errstate(invalid="ignore", divide="ignore"):
            return s / np.where(c > 0, c, np.nan), np.where(cb >= 3, sb / np.maximum(cb, 1), np.nan), c
    CTRL = {}
    full20 = R["full20"].astype(bool)
    for o in OUTS + ("n20",): CTRL[o] = day_means(R[o], full20 & np.isfinite(R[o]))
    tr_ok = {"open": np.isfinite(R["open_net"]) & (tt <= cap["open"]),
             "bs20": np.isfinite(R["bs20_net_p"]) & (tt <= cap["bs20"]), "pivot": np.isfinite(R["pivot_net_p"]) & (tt <= cap["pivot"])}
    for e in ENTRIES:
        if e == "open":
            CTRL[("open", "p")] = day_means(R["open_net"], tr_ok["open"]); CTRL[("open", "p3")] = day_means(R["open_hit3"], tr_ok["open"])
        else:
            for b in ("p", "o"):
                CTRL[(e, b)] = day_means(R[f"{e}_net_{b}"], tr_ok[e]); CTRL[(e, b + "3")] = day_means(R[f"{e}_hit3_{b}"], tr_ok[e])

    # ---------------- pools
    PS, PS_F, PS_D, ps0 = shareholding_flags(P, U_all)
    FL["PS"] = PS; FL["PS_FII"] = PS_F; FL["PS_DII"] = PS_D
    supp = {"PS": (("PS",), "supplementary", "shareholding filing: institutional % rose quarter on quarter (NOT pre-registered)"),
            "PS_FII": (("PS_FII",), "supplementary", "shareholding: FPI % rose (NOT pre-registered)"), "PS_DII": (("PS_DII",), "supplementary", "shareholding: MF + insurance + other DII % rose (NOT pre-registered)"),
            "OC_PS": (("STAGE12", "C3R", "PS"), "supplementary", "OWNER_COMBO with the shareholding rise instead of PP (NOT pre-registered)"),
            "S3": (("S3",), "descriptive", "stage 3"), "S4": (("S4",), "descriptive", "stage 4 decline")}
    ALLP = dict(K.POOLS); ALLP.update(supp)
    def p_from(name):
        fs = ALLP[name][0]; return max((ps0 if f.startswith("PS") else K.flag_from(f, C)) for f in fs)
    MEM, EVT, FROM = {}, {}, {}
    for name, (fs, grp, words) in ALLP.items():
        m = FL[fs[0]].copy()
        for f in fs[1:]: m &= FL[f]
        fr = p_from(name); m[:fr] = False
        MEM[name] = m; EVT[name] = K.first_entry(m, fr); FROM[name] = fr
    cnt = K.factor_count([FL[f] for f in K.COUNT_FLAGS]); cnt_def = np.zeros((T, N), bool); cnt_def[K.T_STAGE0:] = U_all[K.T_STAGE0:]
    for k in range(8):
        m = cnt_def & (cnt == k); MEM[f"COUNT_{k}"] = m; EVT[f"COUNT_{k}"] = K.first_entry(m, K.T_STAGE0); FROM[f"COUNT_{k}"] = K.T_STAGE0
    print(f"pools built ({time.time()-t0:.0f}s)")

    # ---------------- evaluation
    quarter = np.array([P.dates[t][:4] + "Q" + str((int(P.dates[t][5:7]) - 1) // 3 + 1) for t in range(T)])
    def rows_of(mask2d, days):
        dm = np.zeros(T, bool); dm[days] = True
        m = mask2d & dm[:, None]; ri = RI[m]; return ri[ri >= 0]

    def rates(ri, days, ctrl_t=None):
        """lifts against plain and matched controls; ctrl_t: evening whose control is used (placebo), default the row's own"""
        out = {}
        if ri.size == 0: return out
        tr = tt[ri] if ctrl_t is None else ctrl_t
        for o in OUTS + ("n20",):
            y = R[o][ri]; ok = np.isfinite(y)
            cp = CTRL[o][0][tr]; cm = CTRL[o][1][tr, np.maximum(band[ri], 0)]; cm = np.where(band[ri] >= 0, cm, np.nan)
            okm = ok & np.isfinite(cm)
            dpos = np.full(T, -1); dpos[np.asarray(days, int)] = np.arange(len(days)); pos = dpos[tr]; inw = pos >= 0
            def agg(v, msk):
                return np.bincount(pos[msk & inw], weights=v[msk & inw], minlength=len(days))
            h = agg(y, ok); ep = agg(cp, ok); hm = agg(y, okm); em = agg(cm, okm)
            out[o] = {"n": int(ok.sum()), "rate": r4(np.nanmean(y[ok])) if ok.any() else None, "control_rate": r4(ep.sum() / max(1, ok.sum())),
                      "control_matched_rate": r4(em.sum() / max(1, okm.sum())), "lift": boot_lift(h, ep), "lift_matched": boot_lift(hm, em)}
        return out

    def rblock(ri, e, days, bound="p", ctrl_t=None):
        """R for one entry: per trade, per day (own, excess plain, excess matched), with bootstrap"""
        net = R["open_net"] if e == "open" else R[f"{e}_net_{bound}"]
        h3 = R["open_hit3"] if e == "open" else R[f"{e}_hit3_{bound}"]; h5 = R["open_hit5"] if e == "open" else R[f"{e}_hit5_{bound}"]
        gross = R["open_gross"] if e == "open" else R[f"{e}_gross_{bound}"]
        tr = tt[ri] if ctrl_t is None else ctrl_t
        dm = np.zeros(T, bool); dm[np.asarray(days, int)] = True
        ok = np.isfinite(net[ri]) & dm[tr] & (tr <= cap[e])
        if not ok.any(): return {"trades": 0}
        ri2, tr2 = ri[ok], tr[ok]; x = net[ri2]
        key = (e, bound)
        cp = CTRL[key][0][tr2]; cm = CTRL[key][1][tr2, np.maximum(band[ri2], 0)]; cm = np.where(band[ri2] >= 0, cm, np.nan)
        ud = np.unique(tr2); s = np.bincount(tr2, weights=x, minlength=T); c = np.bincount(tr2, minlength=T)
        own = s[ud] / c[ud]; exp_ = own - CTRL[key][0][ud]
        okm = np.isfinite(cm); sm = np.bincount(tr2[okm], weights=(x - cm)[okm], minlength=T); cmn = np.bincount(tr2[okm], minlength=T); udm = np.where(cmn > 0)[0]
        o = {"trades": int(ok.sum()), "days": int(ud.size), "p3R_pct": r4(100 * np.nanmean(h3[ri2])), "p5R_pct": r4(100 * np.nanmean(h5[ri2])),
             "net_per_trade": r4(x.mean()), "control_net_per_trade_same_days": r4(np.nanmean(cp)), "control_matched_net_per_trade": r4(np.nanmean(cm)),
             "control_p3R_pct": r4(100 * np.nanmean(CTRL[(e, (bound + "3") if e != "open" else "p3")][0][tr2])),
             "net_per_day": A.boot(own), "excess_plain_per_day": A.boot(exp_), "excess_matched_per_day": A.boot(sm[udm] / cmn[udm]),
             "excess_matched_per_trade": r4(np.nanmean((x - cm)[okm])) if okm.any() else None, "episodes": int(len({run_id[t] for t in ud if t in run_id}))}
        g = gross[ri2]; js_ = jj[ri2]; per = np.bincount(js_, weights=g, minlength=N); top5 = np.argsort(-per)[:5]; keep = ~np.isin(js_, top5); tot = g.sum()
        o["concentration"] = {"total_gross_R": r4(tot), "top5_stocks": [str(syms[j]) for j in top5], "top5_gross_R": r4(per[top5].sum()),
                              "top5_share_of_total_gross": r4(per[top5].sum() / tot) if tot > 0 else None, "net_per_trade_without_top5": r4(x[keep].mean()) if keep.any() else None,
                              "distinct_stocks": int(np.unique(js_).size)}
        qq = quarter[tr2]; o["by_quarter_net_per_trade"] = {q: {"trades": int((qq == q).sum()), "net": r4(x[qq == q].mean())} for q in sorted(set(qq))}
        if e != "open":
            o["median_risk_pct"] = r4(np.nanmedian(R[f"{e}_risk"][ri2])); o["share_risk_under_5pct"] = r4(100 * np.mean(R[f"{e}_risk"][ri2] < 5))
            o["fill_day_R_close_vs_entry"] = {"mean": r4(np.nanmean(R[f"{e}_day_r"][ri2])), "median": r4(np.nanmedian(R[f"{e}_day_r"][ri2]))}
            o["fill_day_explosion_pct"] = r4(100 * np.nanmean(R[f"{e}_fd_expl"][ri2]))
            if bound == "o": o["rescued_by_optimistic_pct"] = r4(100 * np.nanmean(R[f"{e}_saved"][ri2]))
        else:
            o["median_risk_pct"] = r4(np.nanmedian(R["open_risk"][ri2])); o["share_risk_under_5pct"] = r4(100 * np.mean(R["open_risk"][ri2] < 5))
        return o

    def orders_block(ri, e, days):
        dm = np.zeros(T, bool); dm[np.asarray(days, int)] = True; m = dm[tt[ri]] & (tt[ri] <= cap[e]); r2 = ri[m]
        if r2.size == 0: return {"orders": 0}
        fl = R[f"{e}_filled"][r2] == 1; dc = np.zeros(T, bool); dc[np.unique(tt[r2])] = True; cr = dc[tt] & np.isfinite(R[f"{e}_filled"])
        return {"orders": int(r2.size), "filled": int(fl.sum()), "fill_share_pct": r4(100 * fl.mean()), "expired_unfilled": int((R[f"{e}_expired"][r2] == 1).sum()),
                "never_working_risk_over_ceiling": int((R[f"{e}_work"][r2] == 0).sum()), "control_fill_share_pct_same_days": r4(100 * np.mean(R[f"{e}_filled"][cr] == 1))}

    def size_block(name, days):
        m = MEM[name]; e = EVT[name]; d = np.array(days)
        per = m[d].sum(axis=1); fe = e[d].sum()
        return {"names_per_evening": {"median": float(np.median(per)), "p10": float(np.percentile(per, 10)), "p90": float(np.percentile(per, 90)), "mean": r4(per.mean())},
                "first_entries": int(fe), "first_entries_per_week": r4(fe / (len(days) / 5)), "distinct_stocks_events": int(e[d].any(axis=0).sum()),
                "distinct_stocks_stock_days": int(m[d].any(axis=0).sum()), "stock_days": int(per.sum()), "evenings": len(days)}

    def evaluate(name, unit="first_entry", with_r=True, entries=ENTRIES):
        fr = FROM[name]; days = [t for t in ev_days if t >= fr + (K.GAP if unit == "first_entry" else 0)]
        if not days: return {"evenings": 0}
        late = [t for t in days if t >= t_late0]; early = [t for t in days if t < t_late0]
        src = EVT[name] if unit == "first_entry" else MEM[name]
        o = {"window": f"{P.dates[days[0]]}..{P.dates[days[-1]]}", "evenings": len(days), "late_evenings": len(late)}
        ri = rows_of(src, days)
        o["n"] = int(ri.size)
        o["rates"] = {"whole": rates(ri, days), "late": rates(rows_of(src, late), late) if late else {}, "early": rates(rows_of(src, early), early) if len(early) >= 20 else {}}
        if with_r:
            o["R"] = {}
            for e in entries:
                rr = {}
                for wn, ds in (("whole", days), ("late", late), ("early", early)):
                    if not ds: continue
                    rw = rows_of(src, ds)
                    rr[wn] = {"pess": rblock(rw, e, ds, "p")} if e == "open" else {"pess": rblock(rw, e, ds, "p"), "opt": rblock(rw, e, ds, "o"), "orders": orders_block(rw, e, ds)}
                o["R"][e] = rr
        return o

    out = {"pools": {}, "stock_day": {}, "dose": {}}
    names_main = list(ALLP)
    for name in names_main:
        fs, grp, words = ALLP[name]
        ent = ENTRIES if any(f in K.BASE_FLAGS for f in fs) else ("open", "bs20")
        o = evaluate(name, "first_entry", True, ent); o["size"] = size_block(name, [t for t in ev_days if t >= FROM[name] + K.GAP]) if o.get("evenings") else None
        o.update({"flags": list(fs), "group": grp, "words": words, "defined_from": P.dates[FROM[name]] if FROM[name] < T else None})
        out["pools"][name] = o
        sd = evaluate(name, "stock_day", True, ("open", "bs20")); out["stock_day"][name] = sd
        x20 = (o.get("rates", {}).get("whole", {}).get("x20") or {}).get("lift") or {}
        b = (o.get("R", {}).get("bs20", {}).get("whole", {}).get("pess") or {})
        print(f"{name:14} ev {o.get('n')} X20 lift {x20.get('lift')} bs20 trades {b.get('trades')} net/tr {b.get('net_per_trade')} ({time.time()-t0:.0f}s)")
    for k in range(8):
        nm = f"COUNT_{k}"
        out["dose"][nm] = {"first_entry": evaluate(nm, "first_entry", True, ("open", "bs20")), "stock_day": evaluate(nm, "stock_day", True, ("open", "bs20")),
                           "size": size_block(nm, ev_days)}
    print(f"dose done ({time.time()-t0:.0f}s)")

    # ---------------- BH, tiers
    family = [n for n, v in ALLP.items() if v[1] not in ("supplementary", "descriptive")]
    def prim(n, kind):
        b = (out["pools"][n].get("R", {}).get("bs20", {}).get("whole", {}).get("pess") or {})
        x = b.get("excess_matched_per_day" if kind == "m" else "excess_plain_per_day"); return x
    pm = [(prim(n, "m") or {}).get("p", 1.0) for n in family]; pp_ = [(prim(n, "p") or {}).get("p", 1.0) for n in family]
    qm, qp = A.bh(pm), A.bh(pp_)
    tiers = {}
    for i, n in enumerate(family):
        po = out["pools"][n]; nev = po.get("n", 0)
        bw = (po.get("R", {}).get("bs20", {}).get("whole", {}).get("pess") or {}); bl = (po.get("R", {}).get("bs20", {}).get("late", {}).get("pess") or {})
        own_w, own_l, exm, exp_ = bw.get("net_per_day"), bl.get("net_per_day"), bw.get("excess_matched_per_day"), bw.get("excess_plain_per_day")
        fills, eps = bw.get("trades", 0), bw.get("episodes", 0)
        why = [f"first-entry events {nev}", f"own net R per day whole {own_w}", f"own net R per day late {own_l}", f"excess over the volatility-matched control {exm}",
               f"q (matched) {qm[i]:.4f}", f"excess over the plain control {exp_}", f"q (plain) {qp[i]:.4f}", f"fills {fills}", f"episodes {eps}"]
        if nev < MIN_EVENTS: tier = f"cannot be judged: {nev} events"
        else:
            money = bool(own_w and own_w["lo"] > 0 and own_l and own_l["lo"] > 0 and exm and exm["lo"] > 0 and qm[i] <= 0.10 and fills >= 60 and eps >= 8)
            beats = bool(exp_ and exp_["lo"] > 0 and qp[i] <= 0.10)
            tier = "MAKES MONEY" if money else "BEATS RANDOM ONLY" if beats else "NOTHING"
        tiers[n] = {"tier": tier, "p_matched": r4(pm[i]), "q_matched": r4(qm[i]), "p_plain": r4(pp_[i]), "q_plain": r4(qp[i]), "why": "; ".join(why)}
    out["tiers"] = tiers
    print("TIERS", {k: v["tier"] for k, v in tiers.items()})

    # ---------------- interaction
    inter = {}
    for n, (fs, grp, _) in ALLP.items():
        if len(fs) < 2: continue
        comps = list(dict.fromkeys(fs)); po = out["pools"][n]["rates"]["whole"]; d = {}
        for o in ("x20", "xv20", "run20", "runv20", "fall20"):
            for kind in ("lift", "lift_matched"):
                pl = (po.get(o) or {}).get(kind) or {}
                cl = {c: ((out["pools"][c]["rates"]["whole"].get(o) or {}).get(kind) or {}).get("lift") for c in comps}
                vals = [v for v in cl.values() if v is not None]
                prod = float(np.prod(vals)) if len(vals) == len(comps) else None
                best = (min if o == "fall20" else max)(vals) if vals else None
                verdict = None
                if pl.get("lift") is not None and best is not None:
                    if o == "fall20": verdict = "fewer falls than its calmest part" if pl["hi"] is not None and pl["hi"] < best else "not fewer falls than its calmest part"
                    else: verdict = "more than its strongest part" if pl["lo"] is not None and pl["lo"] > best else "not shown to beat its strongest part"
                d[f"{o}_{kind}"] = {"pool": pl, "components": cl, "product_of_components": r4(prod) if prod is not None else None, "best_component": r4(best) if best is not None else None, "verdict": verdict}
        pb = (out["pools"][n].get("R", {}).get("bs20", {}).get("whole", {}).get("pess") or {}).get("excess_matched_per_day")
        cb = {c: ((out["pools"][c].get("R", {}).get("bs20", {}).get("whole", {}).get("pess") or {}).get("excess_matched_per_day") or {}).get("mean") for c in comps}
        d["bs20_pess_excess_matched_per_day"] = {"pool": pb, "components": cb}
        inter[n] = d
    out["interaction"] = inter

    # ---------------- recall
    rec = {}; Ud = U_all
    expl_rows = []
    for u in range(t_ev0 + 1, T):
        js = np.where(Ud[u - 1] & ev["expl"][u] & ev["valid"][u])[0]
        for j in js: expl_rows.append((u, j))
    for n in ["OWNER_COMBO"] + [k for k, v in ALLP.items() if v[1] == "single" or k in ("FULL_A", "FULL_B", "FULL_VCP", "SETUP_BOTH", "OC_S2L", "PS")]:
        fr = FROM[n]; m = MEM[n]; sub = [(u, j) for u, j in expl_rows if u - 10 >= fr]
        hit = sum(1 for u, j in sub if m[u - 10:u, j].any())
        rec[n] = {"explosions": len(sub), "in_pool_on_one_of_prior_10_evenings": hit, "share_pct": r4(100 * hit / max(1, len(sub))), "from": P.dates[fr + 10] if fr + 10 < T else None}
    out["recall"] = rec

    # ---------------- placebo (OWNER_COMBO: the same stocks, outcomes 60 sessions before the signal)
    def placebo(name):
        days = [t for t in ev_days if t >= FROM[name] + K.GAP]; ri = rows_of(EVT[name], days)
        pr = np.array([RI[tt[i] - PLACEBO, jj[i]] if tt[i] - PLACEBO >= T_ROW0 else -1 for i in ri]); keep = pr >= 0
        pr = pr[keep]; ctrl_t = tt[pr]
        pdays = sorted(set(int(x) for x in ctrl_t))
        o = {"rule": "same first-entry events; outcomes and orders measured on the evening 60 sessions earlier, against that evening's controls", "events_with_a_row_60_sessions_earlier": int(keep.sum()),
             "events": int(ri.size), "rates": rates(pr, pdays)}
        o["R_bs20_pess"] = rblock(pr, "bs20", pdays, "p"); o["R_open"] = rblock(pr, "open", pdays, "p")
        return o
    out["placebo"] = {n: placebo(n) for n in ("OWNER_COMBO", "FULL_A", "FULL_B")}

    # ---------------- flow backdrop (market-level foreign flow over the last 10 sessions, thirds of the event evenings)
    flow, seen = fpi_flow(P); fv = np.array([flow[t] for t in ev_days]); q1, q2 = np.nanquantile(fv, [1 / 3, 2 / 3])
    terc = {t: (0 if flow[t] <= q1 else 1 if flow[t] <= q2 else 2) for t in ev_days}
    def by_flow(name):
        days = [t for t in ev_days if t >= FROM[name] + K.GAP]; res = {}
        for k, lab in enumerate(("outflow third", "middle third", "inflow third")):
            ds = [t for t in days if terc[t] == k]
            if not ds: continue
            ri = rows_of(EVT[name], ds); ra = rates(ri, ds) if ri.size else {}
            b = rblock(ri, "bs20", ds, "p") if ri.size else {}
            res[lab] = {"evenings": len(ds), "events": int(ri.size), "x20_rate": (ra.get("x20") or {}).get("rate"), "x20_control_rate": (ra.get("x20") or {}).get("control_rate"),
                        "fall20_rate": (ra.get("fall20") or {}).get("rate"), "fall20_control_rate": (ra.get("fall20") or {}).get("control_rate"),
                        "bs20_pess_trades": b.get("trades"), "bs20_pess_net_per_trade": b.get("net_per_trade"), "bs20_control_net_per_trade": b.get("control_net_per_trade_same_days")}
        return res
    out["flow_backdrop"] = {"cuts_cr_10_session_fpi_net": [r4(q1), r4(q2)], "pools": {n: by_flow(n) for n in ("OWNER_COMBO", "STAGE12", "C3R", "PP", "FULL_A", "FULL_B", "FULL_VCP")}}

    # ---------------- stage distribution and transitions, factor shares
    sd = np.array(st_days); Um = U_all[sd]
    stage_share = {s: r4(100 * (C.stage[sd][Um] == i).mean()) for i, s in enumerate(K.STAGES)}
    stage_share["undefined"] = r4(100 * (C.stage[sd][Um] < 0).mean())
    trm = np.zeros((5, 5), int)
    for t in sd[1:]:
        a, b2 = C.stage[t - 1], C.stage[t]; ok = U_all[t] & U_all[t - 1] & (a >= 0) & (b2 >= 0); np.add.at(trm, (a[ok], b2[ok]), 1)
    shares = {f: r4(100 * FL[f][sd][Um].mean()) for f in list(K.FLAGS)}
    pdw = [t for t in sd if t >= C.pd_from]; shares_pd = {f: r4(100 * FL[f][pdw][U_all[pdw]].mean()) for f in ("PD", "PD_DII", "PD_FII", "PDorPP", "PI")}
    psw = [t for t in sd if t >= ps0]; shares_ps = {f: r4(100 * FL[f][psw][U_all[psw]].mean()) for f in ("PS", "PS_FII", "PS_DII")}
    out["factors"] = {"stage_share_of_universe_stock_days_pct": stage_share, "stage_transitions_universe_both_days": {"order": list(K.STAGES), "matrix": trm.tolist()},
                      "stage_undefined_censored_stock_days": int((C.cens[sd] & U_all[sd] & (C.stage[sd] < 0)).sum()),
                      "share_of_universe_stock_days_pct": shares, "share_in_deal_window_pct": shares_pd, "share_in_shareholding_window_pct": shares_ps,
                      "pp_parts_share_pct": {k: r4(100 * PPP[k][sd][Um].mean()) for k in PPP},
                      "universe_stock_days": int(Um.sum()), "evenings": len(sd)}

    # ---------------- account test
    out["account"] = account_test(P, out, EVT, ev_days, t0)

    # ---------------- latest session
    tL = T - 1; tiers_ = out["tiers"]; pool_json = {"_meta": {}, "pools": {}}
    for n in family:
        tier = tiers_[n]["tier"]; po = out["pools"][n]
        b = (po.get("R", {}).get("bs20", {}).get("whole", {}).get("pess") or {}); x20 = ((po.get("rates", {}).get("whole", {}).get("x20") or {}).get("lift") or {})
        rec_ = {"first_entry_events": po.get("n"), "x20_lift_vs_all": x20.get("lift"), "x20_lift_vs_same_volatility": (((po.get("rates", {}).get("whole", {}).get("x20") or {}).get("lift_matched") or {}).get("lift")),
                "buy_stop_trades": b.get("trades"), "buy_stop_net_R_per_trade_pessimistic": b.get("net_per_trade"), "window": po.get("window")}
        ent = {"tier": tier, "words": ALLP[n][2], "tonight_count": int(MEM[n][tL].sum()), "first_entries_tonight": int(EVT[n][tL].sum()), "record": rec_}
        if tier == "MAKES MONEY": ent["names"] = [str(syms[j]) for j in np.where(EVT[n][tL])[0]]
        else: ent["note"] = "has not been shown to make money"
        pool_json["pools"][n] = ent
    pool_json["_meta"] = {"session": P.dates[tL], "built_by": "tools/research/combo_factors.py (nightly: web/tools/build_combo_pool.py)", "study": "design/COMBINED_FACTORS_2026-11-14.md",
                          "rule": "names are listed only for a pool whose tier is MAKES MONEY; every other pool shows counts only",
                          "deals_last": C.deals_last, "insider_last_filed": C.ins_last,
                          "caveat": f"PD / PI use deals up to {C.deals_last} and insider filings up to {C.ins_last}; sessions after those dates carry no new deal or filing in this copy"}
    (PUB / "combo_pool.json").write_text(json.dumps(pool_json, indent=1), encoding="utf-8")

    # ---------------- meta / honesty
    out["inventory"] = inventory()
    out["_meta"] = {
        "built_by": "tools/research/combo_factors.py", "core": "web/tools/combo_core.py", "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "store": f"{P.dates[0]}..{P.dates[-1]} ({T} sessions)",
        "stage_line": f"the 150-session line and its 40-session slope need 190 sessions: the stage exists from {P.dates[K.T_STAGE0]} (session index {K.T_STAGE0}); "
                      f"{len([t for t in range(K.T_STAGE0, T) if t in STATE])} evenings to the store's end, {len(st_days)} with a full 20-session outcome window; first-entry events need 20 known evenings "
                      f"before them, so events run {P.dates[ev_days[0]]}..{P.dates[ev_days[-1]]} ({len(ev_days)} evenings)",
        "signal_evenings": {"stage_defined": len([t for t in range(K.T_STAGE0, T) if t in STATE]), "with_20_session_outcome": len(st_days), "event_evenings": len(ev_days),
                            "early": f"{P.dates[ev_days[0]]}..{P.dates[ev_days[cut - 1]]} ({cut})", "late": f"{P.dates[t_late0]}..{P.dates[ev_days[-1]]} ({len(ev_days) - cut})"},
        "R_windows": {"next_open": f"signal evenings up to {P.dates[cap['open']]} (entry + 40 sessions inside the store)", "buy_stop": f"signal evenings up to {P.dates[cap['bs20']]} (a fill on the 10th session still has 40 sessions)"},
        "universe": "score_day liquid mask (Rs 5 crore median turnover, 15 of 20 prints, 63 sessions of history) minus asym_core.universe's fund screens, raw close Rs 20+ on the evening (explosion_core.universe_mask)",
        "fund_screen": {"excluded_symbols": fund_n, "md5_sorted_tickers_newline": fund_md5, "asym_core_md5": hashlib.md5(ac_path.read_bytes()).hexdigest(),
                        "liquid_stock_days_removed_as_funds_or_price_under_20": n_removed, "liquid_stock_days": n_liq},
        "coverage": {"PD": f"deals {C.deals_first}..{C.deals_last}; PD exists from {P.dates[C.pd_from]} (the 60th session of 2026); first-entry events from {P.dates[min(T - 1, C.pd_from + K.GAP)]}: a short-window result",
                     "PI": f"insider filings {C.ins_first}..{C.ins_last}; PI exists from {P.dates[C.pi_from]}; same short window",
                     "PS": f"shareholding changes exist from the March-2026 filings; PS used from {P.dates[ps0]} (last March-quarter publication); supplementary only",
                     "PP": "whole window (daily file)", "flow_backdrop": "NSDL FPI daily net (foreign only); fiidii_cash.jsonl has five sessions and cannot be used"},
        "look_ahead": {"stage": "150-session average and its slope from closes at or before t", "character": "10%+ days counted through t; RESTING uses t-4..t",
                       "PP": "delivery, volume, turnover and trades at or before t", "PD": "deals by their trade date; NSE publishes bulk and block deals the same evening, before the next open; the file carries no publication time (published_at empty in every row), so a deal on t is used from evening t",
                       "PI": "insider rows by their FILING date (filed_date), not the trade date; a filing on t is used from evening t (it may land after the close; it is public before the next open)",
                       "PS": "shareholding rows by publication time; published after 15:30 = from the next evening",
                       "ADR / BASE / RHS / VCP": "highs, lows, closes and volumes at or before t", "outcomes": "start at t+1; entries at t+1 or later",
                       "flow_backdrop_cuts": "the thirds' cut points are computed over all event evenings (a context split, not a factor)"},
        "excluded": {"rows_without_full_20_session_window": int((~full20).sum()), "next_open_not_fillable_or_too_wide": int(((R['open_ok'] == 0) & np.isfinite(R['open_ok'])).sum()),
                     "stage_undefined_censored": "see factors.stage_undefined_censored_stock_days"},
        "episodes": {"runs": len(runs), "by_state_evenings": {s: sum(1 for t in st_days if STATE[t] == s) for s in X.STATES}, "runs_list": [[s, n_] for s, n_ in runs]},
        "tiers_rule": "MAKES MONEY = own net R per day (standing buy-stop at the 20-session high, PESSIMISTIC entry-day bound, HALF3_TRAIL, cost included) with a 90% range above zero on the late window AND on the whole window, AND excess over the volatility-matched control (same evening, same ADR band, same order) with a range above zero, AND BH q <= 0.10 on that excess across the pre-registered pools, AND 60+ fills, AND signal evenings in 8+ market-state episodes. BEATS RANDOM ONLY = excess over the PLAIN control (every universe stock that evening, same order) with a range above zero and its own BH q <= 0.10, but not MAKES MONEY. NOTHING = the rest. A pool with fewer than 60 first-entry events is 'cannot be judged' and not tiered.",
        "bh_family": family, "per_trade_vs_per_day": "'per trade' = mean over trades; 'per day' = mean over signal evenings of that evening's mean; 90% ranges from a 10-session block bootstrap over evenings, 2,000 draws, seed 11",
        "judgments": ["S1 takes precedence over S2E / S2L when both hold (0 < slope <= 2% and near the line): such a stock is in a base",
                      "the 150-session line needs 135 of its 150 closes", "a censored 'sessions above the line' count of 60 or less is undefined (the stock may have been above for longer)",
                      "H and the base low are the LATEST sessions that printed them", "'since the base low' for the volume test = sessions after the low", "the buy-stop's floor and ceiling use the normal day of the signal evening, measured from the trigger; on a day whose stop would be too wide the order is not working",
                      "BEATS RANDOM ONLY uses the BH q of the plain-control excess (a second family over the same pools)", "first-entry events need 20 known evenings before them, so events start 20 evenings after a pool's first defined evening",
                      "the dose-response levels use the first-entry rule on 'exactly k factors on'", "interaction: 'best single' = the component with the highest lift (lowest for FALL20); verdict needs the pool's 90% range to clear it",
                      "the account test uses asym_portfolio's own engine, universe and random control (its universe has no Rs 20 floor)"],
        "limits": ["one 476-session window; R windows end in September 2026", "deals and insider data begin 2026-01-01: PD / PI results are short-window results",
                   "no per-stock FII / DII holdings test is pre-registered; the shareholding file is used only as a supplementary measure", "theme map not used",
                   "circuit bands are inferred (explosion_core)", "daily bars cannot order intraday events: both buy-stop bounds are given", "PP is a footprint in the tape, not a record of who bought"],
        "runtime_s": round(time.time() - t0)}
    (DATA / "combo_factors.json").write_text(json.dumps(out, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    print(f"wrote design/data/combo_factors.json and web/public/data/combo_pool.json ({time.time()-t0:.0f}s)")


def account_test(P, out, EVT, ev_days, t0):
    """the Rs 1.5 lakh simulation (tools/research/asym_portfolio.py, unchanged) with first-entry names as lanes"""
    import asym_portfolio as AP
    T = P.T; t_lo = ev_days[0]
    inputs_all = AP.build_inputs(P); inputs = {t: v for t, v in inputs_all.items() if t >= t_lo}
    u_first, u_last = min(inputs) + 1, T - 1
    single = max(("STAGE12", "C3R", "PP"), key=lambda n: (((out["pools"][n].get("R", {}).get("bs20", {}).get("whole", {}).get("pess") or {}).get("excess_matched_per_day") or {}).get("mean") or -9))
    lanes = ["OWNER_COMBO", single] + [n for n in ("FULL_A", "FULL_B") if out["pools"][n].get("n", 0) >= MIN_EVENTS]
    res = {"best_single_by_excess": single, "lanes": {}, "window": f"signals {P.dates[min(inputs)]}..{P.dates[max(inputs)]}, simulated {P.dates[u_first]}..{P.dates[u_last]}"}
    def cands(name, sub=None):
        o = {}
        for t, d in inputs.items():
            if sub is not None and t not in sub: continue
            keep = set(np.where(EVT[name][t])[0].tolist()); pos = {j: i for i, j in enumerate(d["js"])}
            o[t] = [(int(j), float(d["entry"][pos[j]]), float(d["stop"][pos[j]]), float(d["f"][pos[j]]), str(d["status"][pos[j]])) for j in d["order"] if j in keep]
        return o
    days_sorted = sorted(inputs); starts = [days_sorted[i] for i in range(0, 150, 15)]
    for name in lanes:
        cd = cands(name); base = AP.run_portfolio(P, cd, u_first, u_last, 0.01); sm = AP.summarise(base)
        sm["top_trades"] = sorted(({"sym": P.syms[x["sym_j"]], "entry": str(P.dates[x["entry_session"]]), "pnl": x["pnl"], "r_net": x["r_net"]} for x in base["trades"]), key=lambda x: -x["pnl"])[:5]
        L = {"one_percent_risk": sm, "names_offered": int(sum(len(v) for v in cd.values())), "evenings_with_names": int(sum(1 for v in cd.values() if v))}
        runs = []
        for s0 in starts:
            sub = {t: v for t, v in cd.items() if t >= s0}; s_ = AP.summarise(AP.run_portfolio(P, sub, s0 + 1, u_last, 0.01))
            runs.append({"start_signal": str(P.dates[s0]), "return_pct": s_["total_return_pct"], "max_drawdown_pct": s_["max_drawdown_pct"], "trades": s_["trades"]})
        rr = [x["return_pct"] for x in runs]
        L["start_dates"] = {"runs": runs, "min": min(rr), "median": float(np.median(rr)), "max": max(rr)}
        by = {}
        for x in base["trades"]: by[x["sym_j"]] = by.get(x["sym_j"], 0.0) + x["pnl"]
        ranked = sorted(by, key=by.get, reverse=True)
        for k in (3, 5, 10):
            top = ranked[:k]; sub = {t: [c for c in v if c[0] not in top] for t, v in cd.items()}; s_ = AP.summarise(AP.run_portfolio(P, sub, u_first, u_last, 0.01))
            L[f"without_top{k}"] = {"removed": [P.syms[j] for j in top], "their_pnl": [round(by[j], 0) for j in top], "return_pct": s_["total_return_pct"], "max_drawdown_pct": s_["max_drawdown_pct"], "trades": s_["trades"], "expectancy_r_net": s_["expectancy_r_net"]}
        res["lanes"][name] = L
        print(f"ACCOUNT {name}: {sm['total_return_pct']}% dd {sm['max_drawdown_pct']} trades {sm['trades']}; starts {min(rr)}..{max(rr)}; w/o top3/5/10 " + "/".join(str(L[f'without_top{k}']['return_pct']) for k in (3, 5, 10)) + f" ({time.time()-t0:.0f}s)")
    ends, dds, exps = [], [], []
    for seed in range(1, AP.N_CONTROL + 1):
        s_ = AP.summarise(AP.run_portfolio(P, AP.cands_for(inputs, rng=np.random.default_rng(seed)), u_first, u_last, 0.01)); ends.append(s_["end_equity"]); dds.append(s_["max_drawdown_pct"]); exps.append(s_["expectancy_r_net"])
    ends, dds = np.array(ends), np.array(dds)
    res["control"] = {"runs": AP.N_CONTROL, "end_equity_pct": {q: round(float(np.percentile(ends, q)), 0) for q in (5, 25, 50, 75, 95)}, "share_of_runs_that_grew_pct": round(100 * float((ends > AP.EQ0).mean()), 1),
                      "max_drawdown_pct": {q: round(float(np.percentile(dds, q)), 2) for q in (5, 50, 95)}, "mean_expectancy_r_net": round(float(np.mean(exps)), 4)}
    for name, L in res["lanes"].items():
        e_ = L["one_percent_risk"]["end_equity"]; L["vs_control_end_equity_percentile"] = round(100 * float((ends < e_).mean() + 0.5 * (ends == e_).mean()), 1)
    t_first = min(inputs); js = inputs[t_first]["js"]; e = t_first + 1; px0 = P.AO[e, js]; ok = np.isfinite(px0); last = px0.copy(); vals = []
    for u in range(e, u_last + 1):
        c = P.AC[u, js]; last = np.where(np.isfinite(c), c, last); vals.append(float(np.mean((last / px0)[ok])))
    vals = np.array(vals); pk = np.maximum.accumulate(vals)
    res["benchmark"] = {"names": int(ok.sum()), "return_pct": round(100 * (vals[-1] - 1), 2), "max_drawdown_pct": round(100 * float(((vals - pk) / pk).min()), 2)}
    print(f"control: grew {res['control']['share_of_runs_that_grew_pct']}%; benchmark {res['benchmark']} ({time.time()-t0:.0f}s)")
    return res


if __name__ == "__main__":
    main()
