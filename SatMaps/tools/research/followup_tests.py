#!/usr/bin/env python3
"""Follow-up tests A1, A2, A3 (14 Nov 2026), pre-registered in design/FOLLOWUP_TESTS_PREREG_2026-11-14.md BEFORE this script was run
(the script checks that file's md5 and refuses to run if it changed). Every result is EXPLORATORY: the hypotheses were formed after
looking at the same window. Owner approval 14 Nov 2026 (decisions 3, 5, 6).

  A1  VCP2 / VCP3 (combo_core) with a buy-stop at the 10-session high: stops = 5-session low before the fill, or the 10-session contraction low
  A2  study 1's main rows with the stop floor raised to 1.0 normal day, or to 3.5% of the entry (followup_core.apply_bounds_floor)
  A3  (PI or PS_FII) AND C3R on a 10-session-high buy-stop; the PI pool split by the move between the insider's trade and the filing

Reuses, unchanged: stalk_core.load_panel / score_day, asym_core (universe, stops, simulate, boot, cost), explosion_core (events, universe
mask, capture), combo_core (flags, first entry, standing orders), combo_factors (shareholding flags, feed reader). Writes
design/data/followup_tests.json. Usage, from SatMaps/: BHAV=<folder> python3 tools/research/followup_tests.py
Local re-run (part C): tools/research/run_local_2010.py imports this module and calls main() with other feed / output folders.
"""
import hashlib, json, os, sys, time, warnings
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(ROOT / "tools" / "research"))
from stalk_core import load_panel, score_day, DATA
import asym_core as A
import explosion_core as X
import combo_core as K
import combo_factors as CF
import engine_rules as ER
import followup_core as F
warnings.simplefilter("ignore", RuntimeWarning)

PREREG = ROOT / "design" / "FOLLOWUP_TESTS_PREREG_2026-11-14.md"
PREREG_MD5 = "0354650095842848e8cd25adccb73fff"
OUT_DIR = DATA                      # run_local_2010 points this elsewhere
INTRADAY = os.environ.get("FOLLOWUP_INTRADAY") or None
EXPL = "EXPLORATORY: the hypothesis was formed after looking at this same window; this result cannot be tiered MAKES MONEY"
SPLIT, H20, MIN_FILLS = 0.6, 20, 30
ORDERS = {"bs20_l5": "buy-stop at the 20-session high + 0.1%, stop at the lowest low of the 5 sessions before the fill (study 3)",
          "bs10_l5": "buy-stop at the 10-session high + 0.1%, stop at the lowest low of the 5 sessions before the fill",
          "bs10_c10": "buy-stop at the 10-session high + 0.1%, stop fixed at the lowest low of the last 10 sessions (the contraction block)"}
REPRO = {("VCP2", "bs20_l5"): (152, -0.193), ("C3R", "bs20_l5"): (166, -0.018), ("PI", "bs20_l5"): (47, 0.374)}
A2_VARIANTS = {"F05": (0.5, 0.0, "floor 0.5 normal day (study 1 as published)"), "F10": (1.0, 0.0, "floor 1.0 normal day"),
               "P35": (0.5, 3.5, "floor max(0.5 normal day, 3.5% of the entry)")}
A2_REPRO = (274062, -0.272)
COIL_BINS = [0, 0.8, 1.0, 1.3, 1.8, 99]; RISK_BINS = [0, 1.5, 3, 4.5, 6, 9, 100]


def r4(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 4)


def md5(p): return hashlib.md5(Path(p).read_bytes()).hexdigest()


def quarter(d): return d[:4] + "Q" + str((int(d[5:7]) - 1) // 3 + 1)


def concentration(gross, net, js, syms):
    per = {}
    for j, g in zip(js, gross): per[j] = per.get(j, 0.0) + g
    top = sorted(per, key=per.get, reverse=True)[:5]; tot = float(np.sum(gross)); keep = ~np.isin(js, top)
    return {"total_gross_R": r4(tot), "top5_stocks": [str(syms[j]) for j in top], "top5_gross_R": r4(sum(per[j] for j in top)),
            "top5_share_of_total_gross": r4(sum(per[j] for j in top) / tot) if tot > 0 else None,
            "net_per_trade_without_top5": r4(np.mean(net[keep])) if keep.any() else None, "distinct_stocks": len(per)}


# ====================================================================================================== A1 and A3
def run_buystops(P, t0):
    T, N = P.T, P.N; syms = np.array(P.syms)
    ev = X.events(P); Xc = X.precompute(P, ev); Po = X.OptPanel(P)
    deals = CF.jl(CF.FEEDS / "deals.jsonl"); insider = CF.jl(CF.FEEDS / "insider.jsonl")
    C = K.context(P, Xc, deals, insider)
    FLN = ("VCP2", "VCP3", "C3R", "PI")
    FL = {f: np.zeros((T, N), bool) for f in FLN}; U_all = np.zeros((T, N), bool); ADR = np.full((T, N), np.nan); STATE = {}
    RI = np.full((T, N), -1, np.int64); rows_t, rows_j, rows_band = [], [], []; nrow = 0
    cap = T - 1 - 39 - K.VALID
    od = {o: {k: [] for k in ("filled", "d", "entry", "stop", "work", "expired")} for o in ORDERS}; queue = {o: {} for o in ORDERS}
    for t in range(CF.T_ROW0, T):
        S = score_day(P, t)
        if S is None: continue
        U = X.universe_mask(P, t, S); U_all[t] = U; STATE[t] = S["state"]; ADR[t] = S["adr"]
        if t < K.T_STAGE0: continue
        f, _ = K.evening_flags(P, t, S, U, C)
        for k in FLN: FL[k][t] = f[k]
        js = np.where(U)[0]; n = js.size; RI[t, js] = np.arange(nrow, nrow + n); nrow += n
        adr = S["adr"][js]; rows_t.append(np.full(n, t)); rows_j.append(js); rows_band.append(K.adr_band(adr))
        for o in ORDERS:
            z = {k: np.full(n, np.nan) for k in od[o]}
            if t <= cap:
                trig = F.trig_high(P.AH, t, js, 20 if o == "bs20_l5" else 10)
                if o == "bs10_c10": so = F.standing_order_x(P.AO, P.AH, P.AL, P.AC, t, js, trig, adr, fixed_stop=F.contraction_low(P.AL, t, js))
                else: so = F.standing_order_x(P.AO, P.AH, P.AL, P.AC, t, js, trig, adr, look=5)
                z.update({"filled": so["filled"].astype(float), "d": so["d"].astype(float), "entry": so["entry"], "stop": so["stop"],
                          "work": so["working_days"].astype(float), "expired": so["expired"].astype(float)})
                for i in np.where(so["filled"])[0]:
                    queue[o].setdefault(int(so["d"][i]), []).append((int(RI[t, js[i]]), int(js[i]), float(so["entry"][i]), float(so["stop"][i])))
            for k in od[o]: od[o][k].append(z[k])
        if t % 50 == 0: print(f"  t={t} {P.dates[t]} rows {nrow} ({time.time()-t0:.0f}s)")
    R = {"t": np.concatenate(rows_t), "j": np.concatenate(rows_j), "band": np.concatenate(rows_band)}
    for o in ORDERS:
        for k, v in od[o].items(): R[f"{o}_{k}"] = np.concatenate(v)
    NR = R["t"].size
    for o in ORDERS:
        for k in ("net_p", "net_o", "gross_p", "gross_o", "hit3_p", "hit3_o", "st3_p", "risk", "fd"): R[f"{o}_{k}"] = np.full(NR, np.nan)
        for d in sorted(queue[o]):
            items = queue[o][d]
            while items:
                seen = set(); layer = []; rest = []
                for it in items:
                    (rest if it[1] in seen else layer).append(it); seen.add(it[1])
                items = rest
                ri = np.array([x[0] for x in layer]); js_ = np.array([x[1] for x in layer]); en = np.array([x[2] for x in layer]); sp = np.array([x[3] for x in layer])
                out = F.capture_ext(P, Po, d, js_, en, sp)
                R[f"{o}_net_p"][ri] = out["pess"]["net"]; R[f"{o}_net_o"][ri] = out["opt"]["net"]; R[f"{o}_gross_p"][ri] = out["pess"]["gross"]; R[f"{o}_gross_o"][ri] = out["opt"]["gross"]
                R[f"{o}_hit3_p"][ri] = out["pess"]["hit3"]; R[f"{o}_hit3_o"][ri] = out["opt"]["hit3"]
                R[f"{o}_st3_p"][ri] = out["pess"]["stopped"] & (out["pess"]["t_exit"] <= 2); R[f"{o}_risk"][ri] = (en - sp) / en * 100; R[f"{o}_fd"][ri] = d
        print(f"capture {o}: {int(np.isfinite(R[f'{o}_net_p']).sum())} trades ({time.time()-t0:.0f}s)")
    return dict(P=P, C=C, FL=FL, U_all=U_all, ADR=ADR, STATE=STATE, RI=RI, R=R, cap=cap, insider=insider, syms=syms, Po=Po)


def evaluate_buystops(B, t0):
    P, C, FL, U_all, STATE, RI, R, cap, syms = B["P"], B["C"], B["FL"], B["U_all"], B["STATE"], B["RI"], B["R"], B["cap"], B["syms"]
    T, N = P.T, P.N; tt, jj, band = R["t"].astype(int), R["j"].astype(int), R["band"].astype(int)
    ev_days = [t for t in range(K.T_STAGE0 + K.GAP, T - H20) if t in STATE]
    cut = int(len(ev_days) * SPLIT); t_late0 = ev_days[cut]
    st_days = [t for t in range(K.T_STAGE0, T - H20) if t in STATE]
    runs = CF.runs_of([STATE[t] for t in st_days]); run_id = {}; k_ = 0
    for ri_, (_, n_) in enumerate(runs):
        for _ in range(n_): run_id[st_days[k_]] = ri_; k_ += 1
    NB = len(K.ADR_BANDS) - 1; bok = band >= 0
    def day_means(val, ok):
        s = np.bincount(tt[ok], weights=val[ok], minlength=T); c = np.bincount(tt[ok], minlength=T)
        kk = tt[ok & bok] * NB + band[ok & bok]
        sb = np.bincount(kk, weights=val[ok & bok], minlength=T * NB).reshape(T, NB); cb = np.bincount(kk, minlength=T * NB).reshape(T, NB)
        with np.errstate(invalid="ignore", divide="ignore"):
            return s / np.where(c > 0, c, np.nan), np.where(cb >= 3, sb / np.maximum(cb, 1), np.nan)
    CTRL = {}
    for o in ORDERS:
        for b in ("p", "o"):
            ok = np.isfinite(R[f"{o}_net_{b}"]) & (tt <= cap); CTRL[(o, b)] = day_means(R[f"{o}_net_{b}"], ok)
    PS, PS_F, PS_D, ps0 = CF.shareholding_flags(P, U_all)
    FL = dict(FL); FL["PS_FII"] = PS_F
    pools = {"VCP2": (FL["VCP2"], K.T_STAGE0, "two contractions inside a base (combo_core VCP2)"),
             "VCP3": (FL["VCP3"], K.T_STAGE0, "three contractions inside a base (combo_core VCP3)"),
             "C3R": (FL["C3R"], K.T_STAGE0, "three or more +10% days in 250 sessions, none in the last five (reference)"),
             "PI": (FL["PI"], max(K.T_STAGE0, C.pi_from), "an insider or promoter market purchase filed in 60 sessions (study 3)"),
             "PS_FII": (FL["PS_FII"], max(K.T_STAGE0, ps0), "foreign holding rose in the latest quarterly filing (study 3)"),
             "PI_C3R": (FL["PI"] & FL["C3R"], max(K.T_STAGE0, C.pi_from), "PI and C3R"),
             "PSF_C3R": (FL["PS_FII"] & FL["C3R"], max(K.T_STAGE0, ps0), "PS_FII and C3R"),
             "WHO_C3R": ((FL["PI"] | FL["PS_FII"]) & FL["C3R"], max(K.T_STAGE0, C.pi_from, ps0), "(PI or PS_FII) and C3R")}
    EVT, FROM = {}, {}
    for n, (m, fr, _) in pools.items():
        m = m.copy(); m[:fr] = False; EVT[n] = K.first_entry(m, fr); FROM[n] = fr
    # PI cohorts by the move between the insider's trade and the filing evening
    ix = F.insider_index(B["insider"], P.dates, {s: j for j, s in enumerate(P.syms)})
    pi_days = [t for t in ev_days if t >= FROM["PI"] + K.GAP]
    coh = {c: np.zeros((T, N), bool) for c in ("under5", "5plus", "unknown", "ev_under5", "ev_5plus", "ev_unknown")}; risen_list = []; risen_ev = []; same_evening = 0
    for t in pi_days:
        for j in np.where(EVT["PI"][t])[0]:
            trg = F.pick_trigger(ix.get(j, []), t)
            rz = F.risen_since_trade(P.AC, P.dates, j, trg[0], trg[1]) if trg else None
            c = F.cohort(rz); coh[c][t, j] = True; risen_list.append(rz); same_evening += int(trg is not None and trg[0] == t)
            # descriptive, NOT pre-registered: the audit's measure (trade session to the EVENT evening t)
            re_ = F.risen_since_trade(P.AC, P.dates, j, t, trg[1]) if trg else None
            coh["ev_" + F.cohort(re_)][t, j] = True; risen_ev.append(re_)
    for c in coh: EVT["PI_" + c] = coh[c]; FROM["PI_" + c] = FROM["PI"]
    rl = np.array([x for x in risen_list if x is not None])
    pi_risen = {"events": len(risen_list), "with_a_trade_date": int(rl.size), "under5": int(coh["under5"].sum()), "5plus": int(coh["5plus"].sum()), "unknown": int(coh["unknown"].sum()),
                "median_risen_pct": r4(100 * np.median(rl)) if rl.size else None, "share_5plus_pct": r4(100 * np.mean(rl >= 0.05)) if rl.size else None,
                "event_evening_is_the_filing_evening": same_evening,
                "rule": "triggering filing = latest filing session k in t-59..t (ties: latest trade date, then file order); risen = adjusted close of k / adjusted close of the first session on or after trade_to (capped at k) - 1",
                "to_event_evening_descriptive": {"note": "NOT pre-registered: the audit's measure, from the trade session to the first-entry evening t (differs from the filing evening when the stock entered the pool later, e.g. at the start of the PI window or on re-entering the universe)",
                                                 "under5": int(coh["ev_under5"].sum()), "5plus": int(coh["ev_5plus"].sum()), "unknown": int(coh["ev_unknown"].sum()),
                                                 "share_5plus_pct": r4(100 * np.mean([x >= 0.05 for x in risen_ev if x is not None])) if any(x is not None for x in risen_ev) else None}}

    def rows_of(mask2d, days):
        dm = np.zeros(T, bool); dm[days] = True
        ri = RI[mask2d & dm[:, None]]; return ri[ri >= 0]

    def rblock(ri, o, days, b):
        net = R[f"{o}_net_{b}"]; dm = np.zeros(T, bool); dm[np.asarray(days, int)] = True
        ok = np.isfinite(net[ri]) & dm[tt[ri]] & (tt[ri] <= cap)
        if not ok.any(): return {"trades": 0}
        r2 = ri[ok]; t2 = tt[r2]; x = net[r2]
        cm = CTRL[(o, b)][1][t2, np.maximum(band[r2], 0)]; cm = np.where(band[r2] >= 0, cm, np.nan)
        ud = np.unique(t2); s = np.bincount(t2, weights=x, minlength=T); c = np.bincount(t2, minlength=T); own = s[ud] / c[ud]
        okm = np.isfinite(cm); sm = np.bincount(t2[okm], weights=(x - cm)[okm], minlength=T); cmn = np.bincount(t2[okm], minlength=T); udm = np.where(cmn > 0)[0]
        out = {"trades": int(ok.sum()), "days": int(ud.size), "episodes": int(len({run_id[t] for t in ud if t in run_id})),
               "net_per_trade": r4(x.mean()), "net_per_day": A.boot(own), "net_per_day_mean": r4(own.mean()),
               "excess_matched_per_day": A.boot(sm[udm] / cmn[udm]), "excess_matched_per_day_mean": r4(np.mean(sm[udm] / cmn[udm])) if udm.size else None,
               "excess_plain_per_day": A.boot(own - CTRL[(o, b)][0][ud]), "excess_plain_per_day_mean": r4(np.mean(own - CTRL[(o, b)][0][ud])),
               "control_matched_net_per_trade": r4(np.nanmean(cm)), "control_plain_net_per_trade": r4(np.nanmean(CTRL[(o, b)][0][t2])),
               "p3R_pct": r4(100 * np.nanmean(R[f"{o}_hit3_{b}"][r2])), "median_risk_pct": r4(np.nanmedian(R[f"{o}_risk"][r2])),
               "share_risk_under_5pct": r4(100 * np.mean(R[f"{o}_risk"][r2] < 5))}
        if b == "p": out["stopped_within_3_sessions_pct"] = r4(100 * np.nanmean(R[f"{o}_st3_p"][r2]))
        out["concentration"] = concentration(R[f"{o}_gross_{b}"][r2], x, jj[r2], syms)
        qq = np.array([quarter(P.dates[t]) for t in t2])
        out["by_quarter"] = {q: {"trades": int((qq == q).sum()), "net_per_trade": r4(x[qq == q].mean())} for q in sorted(set(qq))}
        return out

    def orders_block(ri, o, days):
        dm = np.zeros(T, bool); dm[np.asarray(days, int)] = True; r2 = ri[dm[tt[ri]] & (tt[ri] <= cap)]
        if r2.size == 0: return {"orders": 0}
        fl = R[f"{o}_filled"][r2] == 1
        return {"orders": int(r2.size), "filled": int(fl.sum()), "fill_rate_pct": r4(100 * fl.mean()), "expired_unfilled": int((R[f"{o}_expired"][r2] == 1).sum()),
                "never_working_stop_too_wide": int((R[f"{o}_work"][r2] == 0).sum())}

    def evaluate(name, orders):
        days = [t for t in ev_days if t >= FROM[name] + K.GAP]
        if not days: return {"evenings": 0}
        late = [t for t in days if t >= t_late0]; early = [t for t in days if t < t_late0]
        ri = rows_of(EVT[name], days)
        o_ = {"words": pools[name][2] if name in pools else f"PI events, cohort {name[3:]}", "window": f"{P.dates[days[0]]}..{P.dates[days[-1]]}", "evenings": len(days),
              "first_entries": int(ri.size), "exploratory": EXPL, "orders": {}}
        for o in orders:
            blk = {}
            for wn, ds in (("whole", days), ("early", early), ("late", late)):
                if not ds: continue
                rw = rows_of(EVT[name], ds)
                blk[wn] = {"pess": rblock(rw, o, ds, "p"), "opt": rblock(rw, o, ds, "o"), "orders": orders_block(rw, o, ds)}
            o_["orders"][o] = blk
        return o_

    def support(blk):
        p = blk.get("whole", {}).get("pess", {}); n = p.get("trades", 0)
        if n < MIN_FILLS: return "too few to read"
        a, e, w5 = p.get("net_per_day"), p.get("excess_matched_per_day"), (p.get("concentration") or {}).get("net_per_trade_without_top5")
        ok = bool(a and a["lo"] > 0 and e and e["lo"] > 0 and w5 is not None and w5 > 0)
        return "support" if ok else "no support"

    out = {"orders": ORDERS, "window": {"event_evenings": f"{P.dates[ev_days[0]]}..{P.dates[ev_days[-1]]} ({len(ev_days)})", "late_from": P.dates[t_late0],
                                       "R_signals_up_to": P.dates[cap]}}
    # ---- A1
    a1 = {}
    for name in ("VCP2", "VCP3"):
        e = evaluate(name, list(ORDERS))
        days = [t for t in ev_days if t >= FROM[name] + K.GAP]; eq = tot = 0
        for t in days:
            js = np.where(EVT[name][t])[0]
            if js.size:
                h10 = np.nanmax(P.AH[t - 9:t + 1, js], axis=0); h20 = np.nanmax(P.AH[t - 19:t + 1, js], axis=0); eq += int((h10 == h20).sum()); tot += js.size
        e["ten_high_equals_twenty_high"] = {"first_entries": tot, "equal": eq, "share_pct": r4(100 * eq / tot) if tot else None}
        ref = e["orders"]["bs20_l5"]["whole"]["pess"].get("net_per_trade")
        e["verdict"] = {}
        for o in ("bs10_l5", "bs10_c10"):
            v = support(e["orders"][o]); nt = e["orders"][o]["whole"]["pess"].get("net_per_trade")
            if v == "no support" and nt is not None and ref is not None and nt > ref: v = "no support: better than the 20-session-high order, not shown to make money"
            e["verdict"][o] = v
        a1[name] = e
        print(f"A1 {name}: " + "; ".join(f"{o} {e['orders'][o]['whole']['pess'].get('trades')} tr {e['orders'][o]['whole']['pess'].get('net_per_trade')}" for o in ORDERS) + f" ({time.time()-t0:.0f}s)")
    # reproduction of study 3
    repro = {}
    tmp = {n: evaluate(n, ["bs20_l5"]) for n in ("C3R", "PI")}; tmp["VCP2"] = a1["VCP2"]
    for (n, o), (tr, net) in REPRO.items():
        p = tmp[n]["orders"][o]["whole"]["pess"]; ok = p["trades"] == tr and abs(p["net_per_trade"] - net) <= 0.0006
        repro[f"{n}|{o}"] = {"study3_trades": tr, "study3_net_per_trade": net, "here_trades": p["trades"], "here_net_per_trade": p["net_per_trade"], "match": ok}
    out["reproduction_of_study3"] = repro
    if os.environ.get("FOLLOWUP_SKIP_REPRO") != "1" and not all(v["match"] for v in repro.values()):
        raise SystemExit(f"study 3 not reproduced: {repro}")
    out["A1"] = a1
    # ---- A3
    a3 = {"pools": {}, "pi_split": {}, "pi_risen": pi_risen}
    for name in ("C3R", "PI", "PS_FII", "PI_C3R", "PSF_C3R", "WHO_C3R"):
        e = evaluate(name, ["bs10_l5", "bs20_l5"]); e["verdict"] = {o: support(e["orders"][o]) for o in e["orders"]}; a3["pools"][name] = e
        print(f"A3 {name}: ev {e.get('first_entries')} " + "; ".join(f"{o} {e['orders'][o]['whole']['pess'].get('trades')} tr {e['orders'][o]['whole']['pess'].get('net_per_trade')}" for o in e["orders"]))
    for c in ("under5", "5plus", "unknown", "ev_under5", "ev_5plus"):
        e = evaluate("PI_" + c, ["bs20_l5", "bs10_l5"])
        if c.startswith("ev_"): e["note"] = "descriptive, NOT pre-registered: the audit's measure (to the event evening)"
        e["verdict"] = {o: support(e["orders"][o]) for o in e["orders"]}; a3["pi_split"][c] = e
        print(f"A3 PI {c}: ev {e.get('first_entries')} " + "; ".join(f"{o} {e['orders'][o]['whole']['pess'].get('trades')} tr {e['orders'][o]['whole']['pess'].get('net_per_trade')}" for o in e["orders"]))
    hv = {}
    for o in ("bs20_l5", "bs10_l5"):
        u, p_ = a3["pi_split"]["under5"]["orders"][o]["whole"]["pess"], a3["pi_split"]["5plus"]["orders"][o]["whole"]["pess"]
        if u.get("trades", 0) < MIN_FILLS or p_.get("trades", 0) < MIN_FILLS: hv[o] = "too few to read"
        else:
            ua, pa = u.get("net_per_day"), p_.get("net_per_day")
            ok = bool(ua and ua["lo"] > 0 and not (pa and pa["lo"] > 0)) or bool(ua and ua["lo"] > 0 and u["net_per_trade"] - p_["net_per_trade"] > 0.2)
            hv[o] = "support" if ok else "no support"
    a3["pi_split_verdict"] = hv
    a3["coverage"] = {"insider_filed": f"{C.ins_first}..{C.ins_last}", "PI_defined_from": P.dates[C.pi_from] if C.pi_from < T else None,
                      "PS_FII_defined_from": P.dates[ps0] if ps0 is not None else None}
    out["A3"] = a3
    if INTRADAY: out["intraday_fill_day"] = intraday_check(B, EVT, ev_days, cap)
    return out


def intraday_check(B, EVT, ev_days, cap):
    """LOCAL ONLY (part C): for fills of the A1 / A3 pools whose fill-day bars exist as <INTRADAY>/<SYMBOL>_<YYYY-MM-DD>.csv (columns time,
    open, high, low, close in raw rupees), decide the fill day's order with followup_core.fill_day_order and use the matching bound."""
    P, R, RI = B["P"], B["R"], B["RI"]; T = P.T; dm = np.zeros(T, bool); dm[ev_days] = True; res = {}
    for name in ("VCP2", "PI", "PI_C3R", "WHO_C3R"):
        for o in ("bs10_l5", "bs20_l5"):
            ri = RI[EVT[name] & dm[:, None]]; ri = ri[ri >= 0]; ri = ri[np.isfinite(R[f"{o}_net_p"][ri]) & (R["t"][ri] <= cap)]
            cnt = {}; nets = []
            for r in ri:
                j = int(R["j"][r]); d = int(R[f"{o}_fd"][r]); f = P.C[d, j] / P.AC[d, j]; p = Path(INTRADAY) / f"{P.syms[j]}_{P.dates[d]}.csv"
                if not p.exists(): cnt["no_bars"] = cnt.get("no_bars", 0) + 1; continue
                bars = []
                for line in p.read_text(encoding="utf-8").splitlines()[1:]:
                    x = line.split(",")
                    if len(x) >= 5: bars.append((x[0], float(x[1]), float(x[2]), float(x[3]), float(x[4])))
                k = F.fill_day_order(bars, float(R[f"{o}_entry"][r]) * f, float(R[f"{o}_stop"][r]) * f)
                cnt[k] = cnt.get(k, 0) + 1
                nets.append(R[f"{o}_net_o"][r] if k == "survived_fill_day" else R[f"{o}_net_p"][r])
            res[f"{name}|{o}"] = {"fills": int(ri.size), "by_order": cnt, "resolved_trades": len(nets), "resolved_net_per_trade": r4(np.mean(nets)) if nets else None}
    return res


# ====================================================================================================== A2
def run_a2(P, t0):
    T, N = P.T, P.N; syms = np.array(P.syms); first = ER.prep(P)["first"]
    T_FIRST, T_LAST = 126, T - 42
    cols = {k: [] for k in ("t", "j", "coil", "rlow3", "rs", "ty", "r5")}
    V = {v: {k: [] for k in ("risk", "hit3", "st3", "gross", "cost")} for v in A2_VARIANTS}
    win = []; states = {}
    for t in range(T_FIRST, T_LAST + 1):
        S = score_day(P, t)
        if S is None: continue
        win.append(t); states[t] = S["state"]
        js = np.where(A.universe(P, t, S))[0]; e = t + 1; adr = S["adr"][js]; o = P.AO[e, js]
        nod = ~np.isfinite(o) | ~np.isfinite(P.AC[e, js]) | ~np.isfinite(adr); locked = P.AH[e, js] == P.AL[e, js]
        raw = A.stop_raw(P, "LOW3", t, js, o, adr)
        valid = None
        for v, (fa, fp, _) in A2_VARIANTS.items():
            st, wid, tw, _ = F.apply_bounds_floor(o, raw, adr, floor_adr=fa, floor_pct=fp)
            ok = ~nod & ~locked & ~tw & np.isfinite(st) & (o - st > 0)
            if valid is None: valid = ok
            assert np.array_equal(ok, valid), "variants must hold the same trades"
            vj = np.where(valid)[0]
            sim = A.simulate(P, js[vj], e, o[vj], st[vj], exits=("HALF3_TRAIL",))
            V[v]["risk"].append((o[vj] - st[vj]) / o[vj] * 100); V[v]["hit3"].append(sim["hit"][list(A.KS).index(3)])
            V[v]["st3"].append(sim["stopped"] & (sim["t_exit"] <= 2)); V[v]["gross"].append(sim["gross"]["HALF3_TRAIL"]); V[v]["cost"].append(A.cost_r(o[vj], o[vj] - st[vj]))
        vj = np.where(valid)[0]; jv = js[vj]
        with np.errstate(all="ignore"):
            low3 = np.nanmin(P.AL[t - 2:t + 1, jv], axis=0)
            cols["t"].append(np.full(vj.size, t)); cols["j"].append(jv); cols["coil"].append(S["coil"][jv]); cols["rlow3"].append((P.AC[t, jv] - low3) / P.AC[t, jv] * 100)
            cols["rs"].append(S["rs"][jv]); cols["ty"].append(A.stock_types(P, t, S, first)[jv]); cols["r5"].append((P.AC[t, jv] / P.AC[t - 5, jv] - 1) * 100)
        if t % 50 == 0: print(f"  A2 t={t} {P.dates[t]} ({time.time()-t0:.0f}s)")
    for k in cols: cols[k] = np.concatenate(cols[k])
    for v in V:
        for k in V[v]: V[v][k] = np.concatenate(V[v][k]).astype(float)
        V[v]["net"] = V[v]["gross"] - V[v]["cost"]; V[v]["netpct"] = V[v]["gross"] * V[v]["risk"] - 100 * A.COST
    tt = cols["t"].astype(int); cut_t = win[int(len(win) * 0.6)]
    def dmean(x, sel):
        s = np.bincount(tt[sel], weights=x[sel], minlength=T); c = np.bincount(tt[sel], minlength=T)
        with np.errstate(invalid="ignore", divide="ignore"): return np.where(c > 0, s / c, np.nan), c
    allsel = np.ones(tt.size, bool)
    base_day = {v: dmean(V[v]["net"], allsel)[0] for v in V}
    rowdefs = [("BASE", "the average liquid stock (every universe stock-day)", allsel)]
    for i in range(len(COIL_BINS) - 1):
        lo, hi = COIL_BINS[i], COIL_BINS[i + 1]; rowdefs.append((f"SPAN_{lo:g}_{hi:g}", f"last 3 days' span {lo:g} to {hi:g} normal days" if hi < 99 else f"last 3 days' span {lo:g}+ normal days",
                                                               np.isfinite(cols["coil"]) & (np.digitize(cols["coil"], COIL_BINS[1:-1]) == i)))
    for i in range(len(RISK_BINS) - 1):
        lo, hi = RISK_BINS[i], RISK_BINS[i + 1]; rowdefs.append((f"RISK_{lo:g}_{hi:g}", f"LOW3 stop {lo:g}% to {hi:g}% under the signal close" if hi < 100 else f"LOW3 stop {lo:g}%+ under the signal close",
                                                                 np.isfinite(cols["rlow3"]) & (np.digitize(cols["rlow3"], RISK_BINS[1:-1]) == i)))
    # study 1's bins (asym_map TRAIT_BINS, np.digitize on the inner edges: the first and last bins are open-ended)
    rowdefs.append(("MOTION_20", "in motion and a 5-session move of 20%+", (cols["ty"] == A.TYPES.index("IN_MOTION")) & np.isfinite(cols["r5"]) & (np.digitize(cols["r5"], [-5, 0, 5, 10, 20]) == 5)))
    rowdefs.append(("LEADER_95", "63-session strength rank 95+", np.isfinite(cols["rs"]) & (np.digitize(cols["rs"], [30, 50, 70, 90, 95]) == 5)))
    rows = {}
    for rid, words, sel in rowdefs:
        days = np.unique(tt[sel]); r = {"words": words, "trades": int(sel.sum()), "days": int(days.size), "exploratory": EXPL, "variants": {}}
        for v in V:
            x = V[v]["net"]; dn, _ = dmean(x, sel); dp, _ = dmean(V[v]["netpct"], sel)
            ex = dn[days] - base_day[v][days]
            d = {"median_risk_pct": r4(np.median(V[v]["risk"][sel])), "stopped_within_3_sessions_pct": r4(100 * V[v]["st3"][sel].mean()), "p3R_pct": r4(100 * V[v]["hit3"][sel].mean()),
                 "net_R_per_trade": r4(x[sel].mean()), "net_R_per_day": A.boot(dn[days]), "excess_R_per_day_vs_same_variant_average_stock": A.boot(ex) if rid != "BASE" else None,
                 "net_pct_of_entry_per_trade": r4(V[v]["netpct"][sel].mean()), "gross_pct_of_entry_per_trade": r4((V[v]["gross"] * V[v]["risk"])[sel].mean()),
                 "net_pct_of_entry_per_day": A.boot(dp[days]), "mean_cost_R": r4(V[v]["cost"][sel].mean()),
                 "early_net_R_per_day": A.boot(dn[[t for t in days if t < cut_t]]), "late_net_R_per_day": A.boot(dn[[t for t in days if t >= cut_t]]),
                 "concentration": concentration(V[v]["gross"][sel], x[sel], cols["j"][sel], syms)}
            if v != "F05":
                d0n, _ = dmean(V["F05"]["net"], sel); d0p, _ = dmean(V["F05"]["netpct"], sel)
                d["paired_diff_net_R_per_day_vs_F05"] = A.boot(dn[days] - d0n[days]); d["paired_diff_net_pct_per_day_vs_F05"] = A.boot(dp[days] - d0p[days])
                up = d["net_R_per_trade"] > r["variants"]["F05"]["net_R_per_trade"]; pd = d["paired_diff_net_pct_per_day_vs_F05"]
                d["verdict"] = "support: improves the trade per rupee" if (pd and pd["lo"] > 0) else ("relabels R only" if up else "no support")
            r["variants"][v] = d
        rows[rid] = r
        print(f"A2 {rid:12} n {r['trades']:7} " + " | ".join(f"{v} risk {r['variants'][v]['median_risk_pct']} st3 {r['variants'][v]['stopped_within_3_sessions_pct']} R {r['variants'][v]['net_R_per_trade']} pct {r['variants'][v]['net_pct_of_entry_per_trade']}" for v in V))
    sid = {"MOTION_20": "D|IN_MOTION|ret5_pct|20..999|LOW3", "LEADER_95": "D|ALL|rs63|95..101|LOW3"}
    for i in range(len(COIL_BINS) - 1): sid[f"SPAN_{COIL_BINS[i]:g}_{COIL_BINS[i + 1]:g}"] = f"D|ALL|coil3|{COIL_BINS[i]:g}..{COIL_BINS[i + 1]:g}|LOW3"
    for i in range(len(RISK_BINS) - 1): sid[f"RISK_{RISK_BINS[i]:g}_{RISK_BINS[i + 1]:g}"] = f"D|ALL|risk_low3_pct|{RISK_BINS[i]:g}..{RISK_BINS[i + 1]:g}|LOW3"
    amap = DATA / "asym_map.json"; row_repro = {}
    if amap.exists() and os.environ.get("FOLLOWUP_SKIP_REPRO") != "1":
        mr = {r["id"]: r for r in json.loads(amap.read_text(encoding="utf-8"))["rows"]}
        for rid, s_id in sid.items():
            m = mr[s_id]; h = rows[rid]
            ok = m["n"] == h["trades"] and abs(m["net_mean_r"]["HALF3_TRAIL"] - h["variants"]["F05"]["net_R_per_trade"]) <= 0.0006
            row_repro[rid] = {"study1_row": s_id, "study1_trades": m["n"], "study1_net_per_trade": m["net_mean_r"]["HALF3_TRAIL"], "here_trades": h["trades"],
                              "here_net_per_trade": h["variants"]["F05"]["net_R_per_trade"], "match": ok}
            h["study1_row"] = s_id
        if not all(v["match"] for v in row_repro.values()): raise SystemExit(f"study 1 rows not reproduced: { {k: v for k, v in row_repro.items() if not v['match']} }")
    b = rows["BASE"]
    repro = {"rows": row_repro, "study1_trades": A2_REPRO[0], "study1_net_per_trade": A2_REPRO[1], "here_trades": b["trades"], "here_net_per_trade": b["variants"]["F05"]["net_R_per_trade"],
             "match": b["trades"] == A2_REPRO[0] and abs(b["variants"]["F05"]["net_R_per_trade"] - A2_REPRO[1]) <= 0.0006}
    if os.environ.get("FOLLOWUP_SKIP_REPRO") != "1" and not repro["match"]: raise SystemExit(f"study 1 not reproduced: {repro}")
    return {"variants": {k: v[2] for k, v in A2_VARIANTS.items()}, "window": f"signals {P.dates[win[0]]}..{P.dates[win[-1]]} ({len(win)} days); early before {P.dates[cut_t]}",
            "reproduction_of_study1": repro, "rows": rows,
            "rule": "same trades in every variant (the ceiling is judged on the raw LOW3 stop); only the stop moves. net % of entry = gross R x risk % - 0.40. Paired difference = per-day mean of the variant minus the per-day mean of F05 on the same days."}


def main():
    t0 = time.time(); started = datetime.now(timezone.utc)
    if md5(PREREG) != PREREG_MD5: raise SystemExit(f"{PREREG.name} changed since registration (md5 {md5(PREREG)} != {PREREG_MD5}): not running")
    pm = datetime.fromtimestamp(PREREG.stat().st_mtime, timezone.utc)
    P = load_panel(); print(f"panel {P.T}x{P.N} {P.dates[0]}..{P.dates[-1]} ({time.time()-t0:.0f}s)")
    out = {"_meta": {"built_by": "tools/research/followup_tests.py", "helpers": "web/tools/followup_core.py (tests web/tools/test_followup_core.py)",
                     "prereg": "design/FOLLOWUP_TESTS_PREREG_2026-11-14.md", "prereg_md5": PREREG_MD5, "prereg_modified_utc": pm.strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "run_started_utc": started.strftime("%Y-%m-%dT%H:%M:%SZ"), "prereg_predates_run": pm < started, "status": EXPL,
                     "store": f"{P.dates[0]}..{P.dates[-1]} ({P.T} sessions)", "asym_core_md5": md5(ROOT / "web" / "tools" / "asym_core.py"),
                     "combo_core_md5": md5(ROOT / "web" / "tools" / "combo_core.py"), "feeds": str(CF.FEEDS),
                     "fund_screen_excluded_symbols": int(A.fund_symbol_mask(P).sum()),
                     "statistics": "per day = mean over signal evenings of each evening's mean; 90% ranges from asym_core.boot (10-session block bootstrap over days, 2,000 draws, seed 11); headline = pessimistic fill-day bound",
                     "min_fills_to_read": MIN_FILLS}}
    out["A2"] = run_a2(P, t0)
    B = run_buystops(P, t0)
    out["buystops"] = evaluate_buystops(B, t0)
    out["_meta"]["runtime_s"] = round(time.time() - t0)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "followup_tests.json").write_text(json.dumps(out, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    print(f"wrote {OUT_DIR / 'followup_tests.json'} ({time.time()-t0:.0f}s)")


if __name__ == "__main__":
    main()
