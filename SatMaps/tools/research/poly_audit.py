#!/usr/bin/env python3
"""Independent audit of the polymorphic read (14 Nov 2026). Recomputes web/public/data/poly_read.json from the daily files with its OWN
code (poly_core is NOT imported on the recomputation side) and compares, item by item:
  market   breadth share above the 50-session average, state, current run, explosions tonight and their 60-session rank
  routing  stock type, the four overlays and the routed playbook of every row
  evidence every number of every playbook x state cell (board.matrix, playbooks.by_state, each row's inline record) against the
           study file at the cited key; tier words; the 'pooled, all states' label on MOTION_20 / DAY_TWO; DAY_TWO's late-40% label
  plans    stop, floor / ceiling, +3R / +5R, shares (1% of Rs 1,50,000, 25% cap), cost in R, for 30 random rows + named rows;
           nothing_to_do
  wording  face strings: no number directly followed by a bare 'R'
  --cutstore  6 sessions the builder's replay did not use: build_poly_read.compute on the full store vs a store cut at the session,
              with stalk_core's loader AND with the chain-fixed loader (tools/research/chain_fix_rerun.fix_chain)
  --chain     minimal reproduction of the adjusted-chain defect on a synthetic store, and its reach on the real one
Allowed imports from the frozen cores: stalk_core.load_panel (loader) and asym_core.fund_symbol_mask (the instrument label, clauses
b-d, computed once over the store by design). Everything else here is re-derived.
Usage: BHAV=<folder> python3 tools/research/poly_audit.py [--cutstore] [--chain]
"""
import json, math, os, random, re, sys, tempfile, time, warnings
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(Path(__file__).resolve().parent))
import stalk_core
warnings.simplefilter("ignore", RuntimeWarning)
F_OUT = ROOT / "web" / "public" / "data" / "poly_read.json"
D = ROOT / "design" / "data"
TYPES = ["YOUNG", "BOUNCE", "IN_MOTION", "NEAR_HIGH", "PULLBACK", "QUIET"]
STATES = ["rising", "choppy", "falling"]
OVER = ["MOTION_20", "DAY_TWO", "RESULTS_OUT", "JUST_EXPLODED"]
WORDS = {"EDGE": "shown to make money", "MAKES MONEY": "shown to make money", "LEAD": "beats a random stock; not shown to make money",
         "BEATS RANDOM ONLY": "beats a random stock; not shown to make money", "NONE": "no advantage shown", "NOTHING": "no advantage shown"}
CAP, RISK, POSCAP, COST = 150000.0, 0.01, 0.25, 0.004
FAILS = []


def fail(item, msg):
    FAILS.append((item, msg))


# ---------------------------------------------------------------- own evening state (from the panel arrays only)
def ranks(x, m):
    out = np.full(x.shape, np.nan); ok = m & np.isfinite(x); v = x[ok]
    if v.size:
        o = np.argsort(v, kind="stable"); r = np.empty(v.size); r[o] = np.arange(1, v.size + 1); out[ok] = r / v.size * 100
    return out


def evening(P, t, fund_label):
    AC, AH, AL, C, TO, V, RET = P.AC, P.AH, P.AL, P.C, P.TO, P.V, P.RET
    e = {}
    with np.errstate(all="ignore"):
        liq = (np.nanmedian(TO[t - 19:t + 1], axis=0) >= 500) & (np.isfinite(C[t - 19:t + 1]).sum(axis=0) >= 15) & np.isfinite(AC[t]) & np.isfinite(AC[t - 62])
        adr = np.nanmean((AH[t - 19:t + 1] / AL[t - 19:t + 1] - 1) * 100, axis=0)
        rs = ranks(AC[t] / AC[t - 62] - 1, liq)
        ma50 = np.nanmean(AC[t - 49:t + 1], axis=0); breadth = 100 * np.mean((AC[t] > ma50)[liq])
        state = "rising" if breadth >= 60 else ("falling" if breadth <= 40 else "choppy")
        below = (np.nanmax(AH[t - 20:t], axis=0) / AC[t] - 1) * 100 / adr
        ema = AC[t - 30].copy()
        for u in range(t - 29, t + 1): ema = np.where(np.isfinite(AC[u]), (2 / 11) * AC[u] + (9 / 11) * np.where(np.isfinite(ema), ema, AC[u]), ema)
        stretch = (AC[t] - ema) / (adr / 100 * AC[t])
        gate = liq & (rs >= 70) & (adr >= 2) & (adr <= 9) & (below > 0) & (below <= 3) & (stretch <= 1.5)
        w = slice(max(0, t - 249), t + 1)
        fl = np.nanmedian((AH[w] - AL[w]) / AC[w], axis=0); fund_like = np.isfinite(fl) & (fl < 0.004)
        U = liq & ~fund_like & ~fund_label
        first = np.where(np.isfinite(C).any(axis=0), np.argmax(np.isfinite(C), axis=0), P.T)
        hi120 = (AC[t] / np.nanmax(AH[t - 119:t + 1], axis=0) - 1) * 100; r20 = (AC[t] / AC[t - 20] - 1) * 100; r5 = (AC[t] / AC[t - 5] - 1) * 100
        young = (t - first) <= 120
        ty = np.full(P.N, 5)
        ty = np.where((rs >= 70) & (below > 3), 4, ty); ty = np.where((rs >= 70) & (below > 0) & (below <= 3), 3, ty)
        ty = np.where((r20 >= 20) | ((rs >= 90) & (below <= 0)), 2, ty); ty = np.where((hi120 <= -30) & (rs < 50), 1, ty); ty = np.where(young, 0, ty)
        ret = RET[t] * 100; volx = V[t] / np.nanmedian(V[t - 49:t + 1], axis=0)
        cir = np.where(AH[t] > AL[t], (AC[t] - AL[t]) / (AH[t] - AL[t]), np.nan); locked = np.isfinite(AH[t]) & (AH[t] == AL[t])
        big = (RET * 100 >= 10) & np.isfinite(RET) & np.isfinite(C)
        a = max(0, t - 249); last = np.full(P.N, -1)
        for u in range(a, t + 1): last = np.where(big[u], u, last)
        since = np.where(last >= 0, t + 1 - last, 9999)
        ov = {"MOTION_20": (ty == 2) & (r5 >= 20), "DAY_TWO": (ret >= 7) & (volx >= 3) & (cir >= 0.85) & ~locked,
              "RESULTS_OUT": np.zeros(P.N, bool), "JUST_EXPLODED": (since >= 2) & (since <= 5)}
        tol = np.maximum(0.05, 0.0005 * C[t]); at_hi = np.isfinite(C[t]) & np.isfinite(P.Hh[t]) & (np.abs(P.Hh[t] - C[t]) <= tol + 1e-9)
        band = np.zeros(P.N, int)
        for b in (20, 10, 5): band = np.where((band == 0) & at_hi & (np.abs(ret - b) <= 0.15), b, band)
        expl = (band == 20) | (band == 10) | (ret >= 10)
        Ux = U & (C[t] >= 20)
    e.update(liq=liq, adr=adr, rs=rs, breadth=float(breadth), state=state, below=below, scorable=bool(liq.sum() >= 100 and gate.sum() >= 20), U=U, Ux=Ux, ty=ty,
             ov=ov, r5=r5, r20=r20, ret=ret, volx=volx, cir=cir, locked=locked, last=last, n_expl=int((expl & Ux).sum()))
    return e


def route(ov, ty):
    pb = np.array([TYPES[k] for k in ty], dtype=object)
    for o in reversed(OVER): pb = np.where(ov[o], o, pb)
    return pb


# ---------------------------------------------------------------- item 1 + 2
def audit_market_routing(P, out, fund_label):
    t = P.T - 1; m = out["market"]; E = evening(P, t, fund_label); js = np.where(E["U"])[0]
    res = {"session": str(P.dates[t]), "breadth": round(E["breadth"], 2), "state": E["state"], "file_breadth": m["breadth_pct_above_50d_average"], "file_state": m["state"]}
    if abs(res["breadth"] - m["breadth_pct_above_50d_average"]) > 0.005 or E["state"] != m["state"]: fail(1, f"breadth/state {res}")
    # current run (scorable sessions only; an unscorable one breaks the run, as the builder's None)
    run = 0
    for u in range(t, 61, -1):
        Eu = E if u == t else evening(P, u, fund_label)
        s = Eu["state"] if Eu["scorable"] else None
        if s != E["state"]: break
        run += 1
    res["run"] = run; res["file_run"] = m["current_run"]
    if run != m["current_run"]["sessions"] or m["current_run"]["state"] != E["state"]: fail(1, f"run {run} vs {m['current_run']}")
    n60 = []
    for u in range(t - 59, t + 1):
        Eu = E if u == t else evening(P, u, fund_label)
        n60.append(Eu["n_expl"] if Eu["scorable"] else np.nan)
    a = np.array(n60, float); x = a[-1]; ok = a[np.isfinite(a)]
    er = {"tonight": int(x), "sessions_with_fewer": int((ok < x).sum()), "sessions_with_more": int((ok > x).sum()), "median": float(np.median(ok)), "min": int(ok.min()), "max": int(ok.max()),
          "hot_tape": bool(x >= np.quantile(ok, 0.75))}
    res["explosions"] = er; fe = m["explosions_today"]
    for k, v in er.items():
        if fe.get(k) != v and not (isinstance(v, float) and abs(fe.get(k) - v) < 0.05): fail(1, f"explosions {k}: own {v} file {fe.get(k)}")
    res["universe"] = int(E["U"].sum())
    if res["universe"] != m["universe_stocks"] or res["universe"] != len(out["rows"]): fail(2, f"universe {res['universe']} vs {m['universe_stocks']} / {len(out['rows'])} rows")
    # routing
    pb = route(E["ov"], E["ty"]); idx = {s: j for j, s in enumerate(P.syms)}
    mism = []; file_syms = {r["sym"] for r in out["rows"]}; own_syms = {P.syms[j] for j in js}
    for s in sorted(file_syms ^ own_syms): mism.append((s, "in one universe only"))
    for r in out["rows"]:
        j = idx[r["sym"]]
        want = (TYPES[E["ty"][j]], sorted(o for o in OVER if E["ov"][o][j]), str(pb[j]))
        got = (r["state"]["type"], sorted(r["state"]["overlays"]), r["playbook"]["id"])
        if want != got: mism.append((r["sym"], {"own": want, "file": got}))
    counts = {p: int((pb[js] == p).sum()) for p in OVER + TYPES}
    res["routed_counts_own"] = counts; res["routing_mismatches"] = mism
    if counts != m["playbooks_tonight"]: fail(2, f"routed counts own {counts} file {m['playbooks_tonight']}")
    tys = {T_: int((E["ty"][js] == k).sum()) for k, T_ in enumerate(TYPES)}
    if tys != m["types_tonight"]: fail(2, f"types own {tys} file {m['types_tonight']}")
    ovc = {o: int(E["ov"][o][js].sum()) for o in OVER}
    if ovc != m["overlays_on_tonight"]: fail(2, f"overlays own {ovc} file {m['overlays_on_tonight']}")
    res["types_own"], res["overlays_own"] = tys, ovc
    if mism: fail(2, f"{len(mism)} row mismatches, e.g. {mism[:5]}")
    # rs63 / adr spot equality on every row
    bad = [r["sym"] for r in out["rows"] if r["state"]["rs63"] is not None and abs(r["state"]["rs63"] - E["rs"][idx[r["sym"]]]) > 0.051]
    bad += [r["sym"] for r in out["rows"] if r["state"]["normal_day_pct"] is not None and abs(r["state"]["normal_day_pct"] - E["adr"][idx[r["sym"]]]) > 0.0051]
    res["rs_or_adr_value_mismatch"] = bad
    if bad: fail(2, f"rs/adr values differ on {bad[:5]}")
    return res, E


# ---------------------------------------------------------------- item 3: expected evidence straight from the study files
def r4(x, n=4):
    return None if x is None else round(float(x), n)


def rng(d):
    return None if not d else {"mean": r4(d.get("mean")), "lo": r4(d.get("lo")), "hi": r4(d.get("hi")), "days": d.get("days")}


def expect_type_cell(amap, ty, s):
    rows = {r["id"]: r for r in amap["rows"]}; r = rows.get(f"B|{ty}|{s}|LOW3")
    if not r or not r.get("tested"): return {"tested": False, "tier": None, "tier_words_prefix": "not tested"}
    e = {"row": r["id"], "tested": True, "tier": r["tier"], "trades": r["n"], "stocks": r.get("stocks"), "days": r["days"], "market_phases": r["episodes"],
         "p_3r_before_stop_pct": r["p_hit_pct"]["3R"], "net_r_per_trade": r4(r["net_mean_r"]["HALF3_TRAIL"]), "net_r_per_day": rng(r["day_net_mean_r_primary_exit"]),
         "excess_over_random_per_day": rng(r["excess"]["HALF3_TRAIL"]), "q": r4(r.get("q")), "median_risk_pct": r4(r.get("median_risk_pct"), 3), "late_net_r_per_day": rng(r.get("net_late"))}
    best = None
    for sk in ("LOW3", "ADR1"):
        rr = rows.get(f"B|{ty}|{s}|{sk}")
        if not rr or not rr.get("tested"): continue
        for ex, v in rr["day_weighted_net_mean_r"].items():
            if v is not None and (best is None or v > best[0]): best = (v, sk, ex)
    e["_best"] = None if best is None else {"stop": best[1], "exit": best[2], "net_r_per_day": r4(best[0])}
    return e


def expect_motion(amap, aport, s):
    r = {x["id"]: x for x in amap["rows"]}["D|IN_MOTION|ret5_pct|20..999|LOW3"]; rb = amap["robustness"]["D|IN_MOTION|ret5_pct|20..999|LOW3"]; cc = rb["concentration"]
    bs = rb["by_state"][s]; lane = aport["lanes"]["MOTION_20"]
    return {"row": r["id"], "tested": True, "tier": r["tier"], "trades": r["n"], "days": r["days"], "market_phases": r["episodes"], "p_3r_before_stop_pct": r["p_hit_pct"]["3R"],
            "net_r_per_trade": r4(r["net_mean_r"]["HALF3_TRAIL"]), "net_r_per_day": rng(r["day_net_mean_r_primary_exit"]), "excess_over_random_per_day": rng(r["excess"]["HALF3_TRAIL"]),
            "q": r4(r["q"]), "concentration": {"top5_stocks": cc["top_5_stocks"], "top5_share_of_gross_r": r4(cc["top_5_stocks_share_of_total"]),
                                              "net_r_per_trade_without_top5": r4(cc["net_mean_r_per_trade_without_top_5_stocks"]),
                                              "net_r_per_day_without_top5": rng(cc["net_mean_r_per_day_without_top_5_stocks"]), "best_5pct_of_trades_share_of_gross_r": r4(cc["top_5pct_share_of_total"])},
            "tonight_state": {"state": s, "days": bs["days"], "net_r_per_day": rng(bs["own_net_r"]), "excess_over_random_per_day": rng(bs["excess"])},
            "_portfolio": {"without_top3_return_pct": lane["without_top3_stocks"]["return_pct"], "without_top5_return_pct": lane["without_top5_stocks"]["return_pct"],
                           "without_top10_return_pct": lane["without_top10_stocks"]["return_pct"]}}


def expect_day_two(esig, s):
    v = esig["verdict"]["S5"]; cl = esig["capture"]["S5"]["take"]["late"]; st = esig["stacks"]["S5"]["late"]; cc = v["concentration_late"]
    return {"row": "S5", "tested": True, "tier": v["label"], "trades": v["late_fills_full_horizon"], "days": v["own_net_pess_HALF3_per_day_late"]["days"],
            "p_3r_before_stop_pct": r4(cl["p3R_pess_pct"]), "net_r_per_trade": r4(v["net_pess_HALF3_per_trade_late"]), "net_r_per_day": rng(v["own_net_pess_HALF3_per_day_late"]),
            "excess_over_random_per_day": rng(v["excess_late"]), "q": r4(v["q_late"]),
            "concentration": {"top5_stocks": cc["top5_stocks"], "top5_share_of_gross_r": r4(cc["top5_share_of_total_gross"]), "net_r_per_trade_without_top5": r4(cc["net_pess_HALF3_per_trade_without_top5"])},
            "tonight_state": {"state": s, "trades": cl["by_state_trades"][s], "net_r_per_trade": r4(cl["by_state_net_pess_HALF3_per_trade"][s])},
            "explosion_next_day": {"p_pct": r4(st["p_pct"]), "base_pct": r4(st["base_pct"]), "lift": r4(st["lift"]["lift"])}}


def expect_sign(esig, pb):
    sign, lab = ("results_v1", "(i) results filed on evening t after the 15:30 close and by midnight IST") if pb == "RESULTS_OUT" else ("since10_split", "2-5 sessions ago")
    b = [x for x in esig["signs"][sign]["bins"] if x["bin"] == lab][0]
    return {"tested": False, "tier": None, "explosion_next_day": {"p_next_day_pct": r4(b["p_pct"]), "lift": r4(b["lift"]), "p_within_3_pct": r4(b["p_within3_pct"]),
                                                                   "share_of_stock_days_pct": r4(b["share_of_stock_days_pct"]), "recall_pct": r4(b["recall_pct"])}}


def cmp_tree(exp, got, path, errs, tol=5.001e-5):
    if isinstance(exp, dict):
        if not isinstance(got, dict): errs.append(f"{path}: missing (file {got!r})"); return
        for k, v in exp.items():
            if k.startswith("_"): continue
            cmp_tree(v, got.get(k), f"{path}.{k}", errs, 5.001e-4 if k == "median_risk_pct" else tol)
    elif isinstance(exp, float) or (isinstance(exp, int) and not isinstance(exp, bool) and isinstance(got, float)):
        if got is None or abs(float(got) - float(exp)) > tol: errs.append(f"{path}: file {got} source {exp}")
    elif exp != got: errs.append(f"{path}: file {got!r} source {exp!r}")


def audit_evidence(out, amap, esig, aport):
    tonight = out["market"]["state"]; errs = []; checked = 0; scope_missing = []
    for where, M in (("board.matrix", out["board"]["matrix"]), ("playbooks.by_state", {pb: v["by_state"] for pb, v in out["playbooks"].items()})):
        for pb in OVER + TYPES:
            for s in STATES:
                got = M[pb][s]; checked += 1
                exp = (expect_type_cell(amap, pb, s) if pb in TYPES else expect_motion(amap, aport, s) if pb == "MOTION_20" else expect_day_two(esig, s) if pb == "DAY_TWO" else expect_sign(esig, pb))
                # board.matrix holds the compact record (a fixed subset of keys): compare what it carries; the full record is in playbooks
                cmp_tree({k: v for k, v in exp.items() if where != "board.matrix" or k in got}, got, f"{where}.{pb}.{s}", errs)
                tw = got.get("tier_words") or ""
                if exp["tier"] is None:
                    if not tw.startswith("not tested"): errs.append(f"{where}.{pb}.{s}: untested but words {tw!r}")
                    if got.get("tier_class") != "not_tested": errs.append(f"{where}.{pb}.{s}: tier_class {got.get('tier_class')}")
                else:
                    if not tw.startswith(WORDS[exp["tier"]]): errs.append(f"{where}.{pb}.{s}: tier {exp['tier']} words {tw!r}")
                    if "make money" in tw and "not shown to make money" not in tw and exp["tier"] not in ("EDGE", "MAKES MONEY"): errs.append(f"{where}.{pb}.{s}: OVERSTATES {tw!r}")
                if pb in ("MOTION_20", "DAY_TWO"):
                    face = " ".join(str(got.get(k) or "") for k in ("scope", "tier_words"))
                    if "pooled, all states" not in face: scope_missing.append(f"{where}.{pb}.{s}")
                if pb == "DAY_TWO":
                    if "late 40%" not in (got.get("window") or "") or "late 40%" not in (got.get("scope") or got.get("tier_words") or ""): scope_missing.append(f"{where}.DAY_TWO.{s} (late 40% not on the face)")
                if where == "playbooks.by_state" and pb in TYPES and exp.get("_best"):
                    b = got.get("best_in_sample") or {}
                    if (b.get("stop"), b.get("exit")) != (exp["_best"]["stop"], exp["_best"]["exit"]) or abs((b.get("net_r_per_day") or 9) - exp["_best"]["net_r_per_day"]) > 5.001e-5:
                        errs.append(f"{where}.{pb}.{s}.best_in_sample: file {b.get('stop')}/{b.get('exit')}/{b.get('net_r_per_day')} own {exp['_best']}")
                    if "not selected in advance" not in (b.get("label") or ""): errs.append(f"{where}.{pb}.{s}.best_in_sample unlabelled")
                if where == "playbooks.by_state" and pb == "MOTION_20":
                    cmp_tree(expect_motion(amap, aport, s)["_portfolio"], got.get("portfolio_rs_150000"), f"{where}.MOTION_20.{s}.portfolio", errs)
    # every row: inline records equal the matrix cell, routed tier equal the routed playbook's cell
    rowerr = 0
    for r in out["rows"]:
        ev = r["evidence"]; st = r["state"]["market"]; cell = out["board"]["matrix"][r["state"]["type"]][st]
        strip = lambda d: {k: v for k, v in d.items() if k not in ("tier_class", "tonight", "stocks_routed_tonight")}
        if strip(cell) != ev["cell"]: rowerr += 1
        for o, v in ev["overlays"].items():
            if strip(out["board"]["matrix"][o][st]) != v: rowerr += 1
        g = out["board"]["matrix"][r["playbook"]["id"]][st]
        if (ev["tier"], ev["tier_words"], ev["tier_class"]) != (g.get("tier"), g.get("tier_words"), g.get("tier_class")): rowerr += 1
    if rowerr: errs.append(f"{rowerr} row-level evidence records differ from their matrix cell")
    if errs: fail(3, f"{len(errs)} evidence errors, e.g. {errs[:6]}")
    if scope_missing: fail(3, f"scope label missing on {len(scope_missing)} face cells, e.g. {scope_missing[:3]}")
    return {"cells_checked": checked, "errors": errs, "scope_label_missing": scope_missing, "rows_checked": len(out["rows"])}


# ---------------------------------------------------------------- item 4
def own_plan(P, t, j, kind, adr):
    to_raw = P.C[t, j] / P.AC[t, j]
    if kind == "NEXT_OPEN": e = P.C[t, j]; s0 = np.nanmin(P.AL[t - 2:t + 1, j]) * to_raw
    else: e = P.Hh[t, j] * 1.001; s0 = P.L[t, j]
    hi = np.nanmax(P.AH[t - 120:t, j]) * to_raw
    risk = (e - s0) / e * 100; o = {"entry": e, "stop0": s0, "risk_pct_raw": risk, "floor_pct": 0.5 * adr, "ceiling_pct": 2.5 * adr}
    if risk > 2.5 * adr: o.update(status="too_wide", stop=s0); return o
    s = e * (1 - 0.5 * adr / 100) if risk < 0.5 * adr else s0; r = e - s
    er, sr = round(e, 2), round(s, 2); rr = er - sr
    br = math.floor(CAP * RISK / rr + 1e-9); bc = math.floor(CAP * POSCAP / er + 1e-9)
    o.update(status="plan", stop=s, widened=risk < 0.5 * adr, plus3r=e + 3 * r, plus5r=e + 5 * r, shares=min(br, bc), by_risk=br, by_cap=bc, cost_r=COST * e / r,
             room=None if e >= hi else (hi - e) / r, position=min(br, bc) * er, risk_rs=min(br, bc) * rr)
    return o


def audit_plans(P, out, E, named=("MSTCLTD", "JYOTISTRUC", "ADANIPORTS")):
    t = P.T - 1; idx = {s: j for j, s in enumerate(P.syms)}; rows = {r["sym"]: r for r in out["rows"]}
    random.seed(20261114); pick = random.sample(sorted(rows), 30) + [s for s in named if s in rows]
    kinds = {"MOTION_20": "NEXT_OPEN", "DAY_TWO": "BUY", "RESULTS_OUT": "BUY", "JUST_EXPLODED": "BUY"}
    errs, detail = [], {}
    for s in pick:
        r = rows[s]; j = idx[s]; pl = r["plan"]; kind = kinds.get(r["playbook"]["id"], "NEXT_OPEN"); o = own_plan(P, t, j, kind, E["adr"][j])
        ok = True
        if o["status"] == "too_wide":
            ok &= pl["status"].startswith("stop too wide") and abs(pl["stop"] - o["stop"]) <= 0.006 and abs(pl["risk_pct"] - o["risk_pct_raw"]) <= 0.006
        else:
            ok &= pl["status"] == "plan"
            for k_f, k_o, tol in (("stop", "stop", 0.006), ("plus3r", "plus3r", 0.011), ("plus5r", "plus5r", 0.011), ("cost_r", "cost_r", 0.0006)):
                ok &= pl.get(k_f) is not None and abs(pl[k_f] - o[k_o]) <= tol
            ok &= (pl["shares"], pl["shares_by_risk"], pl["shares_by_cap"]) == (o["shares"], o["by_risk"], o["by_cap"]) and pl["stop_widened_to_floor"] == o["widened"]
            ok &= pl["capped_by_25pct"] == (o["by_cap"] < o["by_risk"])
            ok &= (pl["room_to_120_high_r"] is None) == (o["room"] is None) and (o["room"] is None or abs(pl["room_to_120_high_r"] - o["room"]) <= 0.051)
            ok &= pl["shares"] * round(o["entry"], 2) <= CAP * POSCAP + 1e-6 and pl["shares"] * (round(o["entry"], 2) - round(o["stop"], 2)) <= CAP * RISK + 1e-6
        if not ok: errs.append((s, pl, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in o.items()}))
        if s in named: detail[s] = {"playbook": r["playbook"]["id"], "own": {k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in o.items()}, "file": pl}
    # nothing_to_do: rows routed to a cell shown to make money tonight, with a plan
    st = out["market"]["state"]; m = out["board"]["matrix"]
    money = [r["sym"] for r in out["rows"] if (m[r["playbook"]["id"]][st].get("tier") in ("EDGE", "MAKES MONEY"))]
    money_plan = [s for s in money if own_plan(P, t, idx[s], kinds.get(rows[s]["playbook"]["id"], "NEXT_OPEN"), E["adr"][idx[s]])["status"] == "plan"]
    ntd = len(money_plan) == 0
    if ntd != out["board"]["nothing_to_do"]: fail(4, f"nothing_to_do own {ntd} file {out['board']['nothing_to_do']}")
    if errs: fail(4, f"{len(errs)} plan mismatches: {errs[:3]}")
    return {"checked": len(pick), "mismatches": errs, "named": detail, "money_routed": money, "money_with_plan": money_plan, "nothing_to_do_own": ntd}


# ---------------------------------------------------------------- item 8
NUM_R = re.compile(r"\d(?:\.\d+)?\s?R\b")


def face_strings(out):
    """strings a screen would show: headline, board sentences, playbook words, row why / tier words (not _meta)"""
    acc = [("headline", out["headline"])]
    def walk(x, p):
        if isinstance(x, dict):
            for k, v in x.items(): walk(v, f"{p}.{k}")
        elif isinstance(x, list):
            for i, v in enumerate(x): walk(v, f"{p}[{i}]")
        elif isinstance(x, str): acc.append((p, x))
    walk(out["board"], "board"); walk(out["playbooks"], "playbooks")
    for r in out["rows"][:]: acc += [(f"rows.{r['sym']}.why", r["playbook"]["why"]), (f"rows.{r['sym']}.tier_words", r["evidence"]["tier_words"] or "")]
    for r in out["rows"]:
        for k in ("reason", "entry_note", "entry_bar_note", "size_note", "status"):
            if r["plan"].get(k): acc.append((f"rows.{r['sym']}.plan.{k}", r["plan"][k]))
    return acc


def audit_wording(out):
    hits = [(p, s) for p, s in face_strings(out) if NUM_R.search(s)]
    uniq = sorted({s for _, s in hits})
    if hits: fail(8, f"{len(hits)} face strings with a number followed by a bare R ({len(uniq)} distinct), e.g. {uniq[:4]}")
    return {"hits": len(hits), "distinct": uniq[:20]}


# ---------------------------------------------------------------- --cutstore
def cut_store(sessions_n=6):
    import asym_core as A
    import build_poly_read as BP
    from chain_fix_rerun import fix_chain
    I = BP.load_inputs(); os.environ.pop("STALK_UNTIL", None)
    PF = stalk_core.load_panel(); T = PF.T; label = A.fund_symbol_mask(PF); fsym = {s: bool(m) for s, m in zip(PF.syms, label)}
    used = set(int(round(x)) for x in np.linspace(130, T - 2, 12))
    rnd = random.Random(7); cand = [t for t in range(130, T - 1) if all(abs(t - u) > 3 for u in used)]
    ts = sorted(rnd.sample(cand, sessions_n))
    PFx = fix_chain(stalk_core.load_panel()); PFx._FUNDSYM = label.copy()
    res = []
    for t in ts:
        d = str(PF.dates[t]); os.environ["STALK_UNTIL"] = d
        PT = stalk_core.load_panel(); PTx = fix_chain(stalk_core.load_panel()); os.environ.pop("STALK_UNTIL", None)
        assert PT.T == t + 1
        for Q in (PT, PTx): Q._FUNDSYM = np.array([fsym.get(s, s in A.FUND_SEED) for s in Q.syms])
        line = {"session": d}
        for tag, F_, C_ in (("stalk_core loader", PF, PT), ("chain-fixed loader", PFx, PTx)):
            a = BP.compute(F_, t, I); b = BP.compute(C_, C_.T - 1, I)
            fr = {r["sym"]: json.dumps(r, sort_keys=True) for r in a["rows"]}; tr = {r["sym"]: json.dumps(r, sort_keys=True) for r in b["rows"]}
            diff = sorted(set(fr) ^ set(tr)) + sorted(s for s in fr if s in tr and fr[s] != tr[s])
            rdiff = [s for s in diff if s in fr and s in tr and json.loads(fr[s])["playbook"]["id"] != json.loads(tr[s])["playbook"]["id"]]
            line[tag] = {"rows": len(a["rows"]), "rows_differing": len(diff), "routing_differs": rdiff, "examples": diff[:6],
                         "market_equal": json.dumps(a["market"], sort_keys=True) == json.dumps(b["market"], sort_keys=True),
                         "board_equal": json.dumps(a["board"], sort_keys=True) == json.dumps(b["board"], sort_keys=True)}
            if tag == "chain-fixed loader" and diff:
                # what differs: list the leaf keys
                ks = set()
                for s in diff[:20]:
                    if s in fr and s in tr:
                        x, y = json.loads(fr[s]), json.loads(tr[s])
                        def lv(u, p=""):
                            if isinstance(u, dict):
                                o = {}
                                for k, v in u.items(): o.update(lv(v, p + "." + k))
                                return o
                            return {p: u}
                        lx, ly = lv(x), lv(y); ks |= {k for k in lx if lx.get(k) != ly.get(k)}
                line[tag]["leaves"] = sorted(ks)[:20]
        res.append(line); print(json.dumps(line), flush=True)
    return res


# ---------------------------------------------------------------- --chain
def chain_repro():
    """synthetic two-stock store run through the REAL stalk_core.load_panel: X has no print on day 3 and a 1:2 split on day 5"""
    import bhav_store as B
    tmp = Path(tempfile.mkdtemp(prefix="chainrepro_", dir=os.environ.get("TMPDIR") or None))
    hdr = "SYMBOL, SERIES, DATE1, PREV_CLOSE, OPEN_PRICE, HIGH_PRICE, LOW_PRICE, LAST_PRICE, CLOSE_PRICE, AVG_PRICE, TTL_TRD_QNTY, TURNOVER_LACS, NO_OF_TRADES, DELIV_QTY, DELIV_PER"
    days = ["02-Jan-2001", "03-Jan-2001", "04-Jan-2001", "05-Jan-2001", "08-Jan-2001"]
    X = {0: (99, 100), 1: (100, 101), 3: (101, 103), 4: (103, 51.5)}          # (NSE previous close, close); day 3 missing; day 5 = 1:2 split
    for k, dd in enumerate(days):
        lines = [hdr, f"YYY, EQ, {dd}, 50, 50, 50.5, 49.5, 50, 50, 50, 1000, 5, 10, 500, 50"]
        if k in X:
            p, c = X[k]; lines.append(f"XXX, EQ, {dd}, {p}, {c}, {c}, {c}, {c}, {c}, {c}, 1000, 5, 10, 500, 50")
        dt = time.strptime(dd, "%d-%b-%Y"); (tmp / f"sec_bhavdata_full_{dt.tm_mday:02d}{dt.tm_mon:02d}{dt.tm_year}.csv").write_text("\n".join(lines) + "\n")
    oldB, oldI = B.BHAV, B._IDX; B.BHAV = str(tmp); B._IDX = str(tmp / "idx.json")
    try:
        from chain_fix_rerun import fix_chain
        out = {}
        for tag, until in (("full store (5 files)", None), ("store cut after day 4", "2001-01-05")):
            if until: os.environ["STALK_UNTIL"] = until
            P = stalk_core.load_panel(); Pf = fix_chain(stalk_core.load_panel()); os.environ.pop("STALK_UNTIL", None); j = P.syms.index("XXX")
            mv = float(P.AC[3, j] / P.AC[1, j] - 1) * 100
            out[tag] = {"stalk_core AC day2..day4": [round(float(x), 4) for x in P.AC[1:4, j]], "stalk_core adjusted move day2->day4 %": round(mv, 2),
                        "chain-fixed adjusted move day2->day4 %": round(float(Pf.AC[3, j] / Pf.AC[1, j] - 1) * 100, 2)}
        out["raw move day2->day4 % (no split between them)"] = round((103 / 101 - 1) * 100, 2)
        return out
    finally:
        B.BHAV, B._IDX = oldB, oldI; os.environ.pop("STALK_UNTIL", None)


def chain_reach():
    """the real store: (a) look-ahead reach: liquid stock-days in the studies' signal windows on which some adjusted ratio inside the
    250-session look-back differs between the full store and a store cut at that evening; (b) correctness reach (stalk_core vs the
    chain-fixed loader) over the look-back AND the 40-session outcome window; (c) type / overlay flips and strength-rank shifts."""
    import asym_core as A
    from chain_fix_rerun import fix_chain
    os.environ.pop("STALK_UNTIL", None)
    P = fix_chain(stalk_core.load_panel()); T, N = P.T, P.N; label = A.fund_symbol_mask(P)
    ACo, ACf, C = P.AC_orig, P.AC, P.C
    with np.errstate(all="ignore"):
        Fo = ACo / C; g = ACo / ACf
    present = np.isfinite(C)
    # a "gap boundary" for stock j at session u: u present, an earlier present session exists, and u-1 missing
    first = np.where(present.any(axis=0), np.argmax(present, axis=0), T)
    bnd = np.zeros((T, N), bool); bnd[1:] = present[1:] & ~present[:-1] & (np.arange(1, T)[:, None] > first[None, :])
    # jump of g across the boundary (stalk_core vs fixed differ in the cross-gap ratio)
    gprev = np.full(N, np.nan); jump = np.zeros((T, N), bool)
    for u in range(T):
        jump[u] = bnd[u] & np.isfinite(gprev) & np.isfinite(g[u]) & (np.abs(g[u] / gprev - 1) > 1e-9)
        gprev = np.where(present[u], g[u], gprev)
    cb = np.vstack([np.zeros((1, N), int), np.cumsum(bnd, axis=0)]); cj = np.vstack([np.zeros((1, N), int), np.cumsum(jump, axis=0)])
    win = {"study 1 (asym_map)": ("2025-06-17", "2026-09-15"), "study 2 (explosion_signs)": ("2025-06-16", "2026-11-12"), "study 3 (combo_factors)": ("2025-06-16", "2026-09-16")}
    ds = [str(d) for d in P.dates]; res = {"panel_stocks": N, "stocks_with_a_gap": int(bnd.any(axis=0).sum()), "gap_boundaries": int(bnd.sum()), "boundaries_where_ratio_differs": int(jump.sum())}
    liq_cache = {}
    for name, (a, b) in win.items():
        t0, t1 = ds.index(a) if a in ds else next(i for i, d in enumerate(ds) if d >= a), max(i for i, d in enumerate(ds) if d <= b)
        la = lj = lc = tot = 0; fl_ty = fl_ov = fl_pb = 0; rs_shift = []; evenings = 0; syms_la = set()
        for t in range(t0, t1 + 1):
            if t not in liq_cache:
                Pf, Po = P, _view(P, orig=True)
                Ef, Eo = evening(Pf, t, label), evening(Po, t, label); liq_cache[t] = (Ef, Eo)
            Ef, Eo = liq_cache[t]; L = Ef["liq"]; tot += int(L.sum()); evenings += 1
            lb = max(0, t - 249)
            gap_lb = (cb[t + 1] - cb[lb + 1]) > 0
            la_ = L & gap_lb & (np.abs(Fo[t] - 1) > 1e-9); la += int(la_.sum()); syms_la |= {P.syms[j] for j in np.where(la_)[0]}
            lj += int((L & ((cj[t + 1] - cj[lb + 1]) > 0)).sum())
            lc += int((L & ((cj[min(T, t + 41)] - cj[lb + 1]) > 0)).sum())
            U = Ef["U"] | Eo["U"]
            fl_ty += int((U & (Ef["ty"] != Eo["ty"])).sum())
            fl_ov += int(sum((U & (Ef["ov"][o] != Eo["ov"][o])).sum() for o in OVER))
            fl_pb += int((U & (route(Ef["ov"], Ef["ty"]) != route(Eo["ov"], Eo["ty"]))).sum())
            d_ = np.abs(Ef["rs"] - Eo["rs"])[L & (Ef["U"])]; rs_shift.append(float(np.nanmax(d_)) if d_.size else 0.0)
        res[name] = {"evenings": evenings, "liquid_stock_days": tot, "lookahead_stock_days_250": la, "lookahead_stocks": len(syms_la), "lookahead_examples": sorted(syms_la)[:12],
                     "wrong_ratio_stock_days_lookback_250": lj, "wrong_ratio_stock_days_lookback_or_outcome_40": lc,
                     "type_flips": fl_ty, "overlay_flips": fl_ov, "routing_flips": fl_pb, "max_strength_rank_shift": round(max(rs_shift), 3),
                     "evenings_with_rank_shift_over_0.05": int(sum(x > 0.05 for x in rs_shift))}
        print(name, json.dumps(res[name]), flush=True)
    return res


class _View: pass


def _view(P, orig):
    V = _View(); V.__dict__.update(P.__dict__)
    if orig: V.AC, V.AH, V.AL, V.AO = P.AC_orig, P.AH_orig, P.AL_orig, P.AO_orig
    return V


# ---------------------------------------------------------------- main
def main():
    t0 = time.time(); summary = {}
    if "--chain" in sys.argv:
        summary["chain_repro"] = chain_repro(); print(json.dumps(summary["chain_repro"], indent=1), flush=True)
        summary["chain_reach"] = chain_reach()
    if "--cutstore" in sys.argv:
        summary["cutstore"] = cut_store()
    if "--chain" not in sys.argv and "--cutstore" not in sys.argv:
        import asym_core as A
        out = json.loads(F_OUT.read_text(encoding="utf-8"))
        assert F_OUT.read_bytes() == (D / "poly_read.json").read_bytes(), "the two copies differ"
        amap = json.loads((D / "asym_map.json").read_text()); esig = json.loads((D / "explosion_signs.json").read_text()); aport = json.loads((D / "asym_portfolio.json").read_text())
        os.environ.pop("STALK_UNTIL", None); P = stalk_core.load_panel(); label = A.fund_symbol_mask(P)
        assert str(P.dates[-1]) == out["_meta"]["session"]
        summary["1_2_market_routing"], E = audit_market_routing(P, out, label)
        summary["3_evidence"] = audit_evidence(out, amap, esig, aport)
        summary["4_plans"] = audit_plans(P, out, E)
        summary["8_wording"] = audit_wording(out)
        rf = out["_meta"].get("results_feed") or {}
        summary["7_results_flag"] = {"meta": rf, "headline_mentions_results": "results" in (out["headline"] or "").lower()}
    print(json.dumps(summary, indent=1, default=str)[:20000])
    print(f"AUDIT {'PASS' if not FAILS else 'FAIL'}: {len(FAILS)} failure(s) {time.time() - t0:.0f}s")
    for f in FAILS: print("  FAIL item", f[0], "-", f[1][:600])
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
