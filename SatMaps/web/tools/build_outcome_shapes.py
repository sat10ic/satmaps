#!/usr/bin/env python3
"""Outcome shapes (16 Nov 2026): what past trades of each kind of setup looked like, for the v3 screens' dot pile and path fan
(design/LAYMAN_DESIGN_V3_2026-11-16.md sections 4 and 6). DESCRIPTIVE DATA ONLY: no tier, no rating word, nothing about what to do.

For every signal evening of study 1's window (2025-06-17 .. 2026-09-15, asym_map.json _meta.window: t = 126 .. T-42 on the 13 Nov store,
held fixed by date here) every universe stock (asym_core.universe) is routed to one of the engine's ten playbooks exactly as
build_poly_read.compute routes tonight (poly_core.overlays + poly_core.route on explosion_core.day_features and asym_core.stock_types;
RESULTS_OUT from poly_core.results_tonight on the same results feed and the same coverage rule). Each routed stock-day is then traded
with its playbook's own plan, through the frozen cores:
  type playbooks and MOTION_20   buy at the next session's open, LOW3 stop with floor 0.5 / ceiling 2.5 normal days
                                 (asym_core.stop_raw / apply_bounds; a stop over the ceiling is no trade), not fillable on a locked or
                                 missing entry bar, HALF3_TRAIL exit over 40 sessions: asym_core.simulate, as tools/research/asym_map.py
  DAY_TWO                        buy-stop at the evening's high x 1.001 for the next session only, stop = the evening's low with the
                                 bounds measured from the trigger (explosion_core.order / fill), pessimistic entry-day bound
                                 (asym_core.simulate, fill="open", as explosion_core.capture's "pess"), HALF3_TRAIL, 40 sessions
  RESULTS_OUT, JUST_EXPLODED     no study holds a trade record for them: their shapes are null with the reason (counts are given)
Cost: 0.40% of the entry for the round trip, in R (asym_core.cost_r). Results are in rupees per Rs 100 risked (= R x 100).

The path fan needs the trade's value at every close, which simulate does not return. half3_path below is the HALF3_TRAIL branch of
asym_core._exit_vec with the value recorded on every bar; the builder asserts, for every trade, that its last value equals
asym_core.simulate's HALF3_TRAIL result exactly, and the test checks bar k against simulate run with horizon k + 1.

Seasoned = the stock had been in the liquid list on 20 or more evenings before the signal evening (web/tools/liquid_age.py); the
'seasoned' shapes drop the rest (first_entry_check_s12: newly-liquid entries raised study 1's results).

Two price loaders. The published shapes use the corrected loader (web/tools/panel_fixed.py). The audited studies ran on
stalk_core.load_panel; the builder runs that loader too, only for _meta.reproduction (the audited means, counts and the corrected-loader
values side by side).
Store pinned (16 Nov, after the audit): both passes read the store cut at PIN_STORE (2026-11-13) whatever BHAV holds, so a later session
cannot move a past shape (the whole-store fund label and the adjusted-price scale stay fixed). --no-audit-loader (the evening step) skips
the audited-loader pass; its reproduction columns are then null, never copied from an earlier run.
Usage, from SatMaps/: BHAV=<folder> python3 web/tools/build_outcome_shapes.py [--out FILE] [--no-audit-loader]
Test: BHAV=<folder> python3 web/tools/test_build_outcome_shapes.py
"""
import argparse, json, os, sys, time, warnings
from pathlib import Path
import numpy as np

H = Path(__file__).resolve().parent; ROOT = H.parents[1]
sys.path.insert(0, str(H))
warnings.simplefilter("ignore", RuntimeWarning)
import stalk_core as SC
import panel_fixed as PF
import asym_core as A
import explosion_core as X
import poly_core as PC
import liquid_age as LA
import wave_core as W
from stalk_core import score_day

PUB, DATA = ROOT / "web" / "public" / "data", ROOT / "design" / "data"
OUT = PUB / "outcome_shapes.json"
F_RES = DATA / "feeds" / "ep_earnings_merged.jsonl"
FIRST_SIGNAL, LAST_SIGNAL = "2025-06-17", "2026-09-15"     # asym_map.json _meta.window first_signal / last_signal
AUDITED_STORE_LAST = "2026-11-13"                          # the store the audited study files were computed on (476 sessions from 2024-12-11)
PIN_STORE = AUDITED_STORE_LAST                              # both passes read the store cut here (fund label and price scale fixed): see pinned()
S2_FIRST, S2_LAST = 125, 435                                # explosion_signs.py: T_SIG0 .. T-1-HORIZON (full horizon) on the 476-session store
MIN_TRADES = 60
NK = 21                                                     # sessions 0..20 of the path fan
QLEV = list(range(1, 100, 2))                               # the 50 quantile levels of the dot pile
FAN_Q = (10, 25, 50, 75, 90)
KS1 = (1, 2, 3, 5, 8)                                       # first-passage levels (+1R added for 'stopped before +100')
STATE_KEYS = A.STATES + ["all"]
NO_TRADE = {"RESULTS_OUT": "no study holds a trade record for this sign (study 2 measured only how often the next session exploded); the plan's buy-stop was never tested as a trade",
            "JUST_EXPLODED": "no study holds a trade record for this sign (study 2 measured only how often the next session exploded); the plan's buy-stop was never tested as a trade"}
STUDY_CHECK_CELLS = [(ty, s) for ty in A.TYPES for s in A.STATES]


def r1(x): return None if x is None or not np.isfinite(x) else round(float(x), 1)
def r2(x): return None if x is None or not np.isfinite(x) else round(float(x), 2)
def r4(x): return None if x is None or not np.isfinite(x) else round(float(x), 4)


# ---------------------------------------------------------------- per-bar HALF3_TRAIL value (asym_core._exit_vec, HALF3_TRAIL branch, recorded)
def half3_path(P, js, e, entry, stop0, horizon=A.HORIZON):
    """(marks n x horizon gross R, exit bar or -1 when held to the horizon). Mark on bar k: the realised result once the trade is out,
    else the open position at the last printed close (half sold at +3R counts its sale)."""
    # fable: a line-for-line copy of the frozen _exit_vec HALF3_TRAIL rules that also records each bar; asserted equal to simulate below
    js = np.asarray(js, int); entry = np.asarray(entry, float); stop0 = np.asarray(stop0, float); r = entry - stop0; n = js.size
    last = min(e + horizon - 1, P.T - 1); tgt = entry + 3 * r
    cur = stop0.copy(); alive = np.ones(n, bool); out = np.full(n, np.nan); half = np.zeros(n, bool); got = np.zeros(n); trail = np.zeros(n, bool)
    lastc = entry.copy(); marks = np.full((n, horizon), np.nan); kx = np.full(n, -1)
    with np.errstate(invalid="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for k, u in enumerate(range(e, last + 1)):
            o, h, l, c = P.AO[u, js], P.AH[u, js], P.AL[u, js], P.AC[u, js]
            ok = alive & np.isfinite(c)
            lo5 = np.nanmin(P.AL[max(0, u - 5):u, js], axis=0)
            cur = np.where(trail & ok & np.isfinite(lo5), np.maximum(cur, lo5), cur)
            of = ok & np.isfinite(o); px = np.full(n, np.nan)
            gap = of & (o <= cur); px = np.where(gap, o, px)
            hs = of & ~gap & ~half & (o >= tgt); got = np.where(hs, (o - entry) / r, got); half |= hs
            rem = ok & ~np.isfinite(px)
            sl = rem & (l <= cur); px = np.where(sl, cur, px); rem &= ~sl
            hs = rem & ~half & (h >= tgt); got = np.where(hs, (tgt - entry) / r, got); half |= hs
            trail |= rem & (c >= entry + 2 * r)
            lastc = np.where(rem, c, lastc)
            dn = ok & np.isfinite(px); x = (px - entry) / r
            out = np.where(dn, np.where(half, 0.5 * got + 0.5 * x, x), out); alive &= ~dn; kx = np.where(dn, k, kx)
            xm = (lastc - entry) / r
            marks[:, k] = np.where(alive, np.where(half, 0.5 * got + 0.5 * xm, xm), out)
    return marks, kx


# ---------------------------------------------------------------- one pass over the window on one panel
def window_t(P):
    d = [str(x) for x in P.dates]
    return d.index(FIRST_SIGNAL), d.index(LAST_SIGNAL)


def results_feed():
    rows = [json.loads(l) for l in open(F_RES, encoding="utf-8")] if F_RES.exists() else []
    last = max((r.get("filing_day") or "" for r in rows), default=None) or None
    by_day = {}
    for r in rows: by_day.setdefault(r.get("filing_day"), []).append(r)      # file order kept within a day (results_tonight keeps the first per symbol and day)
    return by_day, last


def run_pass(P, with_s2=False, log=print):
    """every routed stock-day of the window traded by its plan. Returns dict of per-trade arrays and per-stock-day route counts."""
    t0, t1 = window_t(P); T, N = P.T, P.N
    ev = X.events(P); Xc = X.precompute(P, ev); A.fund_symbol_mask(P)
    by_day, feed_last = results_feed()
    Ul = np.zeros((T, N), bool); SS = {}
    for t in range(LA.T_LO, T):                        # liquid list = liquid_age.liquid_list's own rule, built in the same loop
        S = score_day(P, t)
        if S is None: continue
        Ul[t] = X.universe_mask(P, t, S)
        if t <= max(t1, S2_LAST if with_s2 else t1): SS[t] = S
    AGE = LA.liquid_age(Ul)
    log(f"  scored {len(SS)} evenings")
    TR = {k: [] for k in ("t", "j", "state", "pb", "ty", "age", "kind", "net", "cost", "st3", "hit1", "hit3", "stopped", "exit_k", "never_w", "faller", "risk_pct")}
    MK = []; routes = {pb: np.zeros(3, int) for pb in PC.PLAYBOOK_IDS}; excl = {"next_open": {"no_data": 0, "locked": 0, "too_wide": 0, "other": 0}, "buy_stop": {"orders_not_placed_too_wide": 0, "orders": 0, "not_filled": 0}}
    S2 = {"net": [], "hit3": [], "t": []}
    pb_idx = {pb: i for i, pb in enumerate(PC.PLAYBOOK_IDS)}
    def add(t, js, state, pbs, ty, kind, e, entry, stop, adr):
        sim = A.simulate(P, js, e, entry, stop, fill="open", ks=KS1, exits=("HALF3_TRAIL",))
        marks, kx = half3_path(P, js, e, entry, stop)
        g = sim["gross"]["HALF3_TRAIL"]
        assert np.array_equal(marks[:, -1], g, equal_nan=True), "half3_path disagrees with asym_core.simulate"
        cost = A.cost_r(entry, entry - stop)
        Wn = W.windows(P, js, np.full(js.size, e)); M = W.path_measures(Wn, entry, adr)
        n = js.size
        TR["t"].append(np.full(n, t)); TR["j"].append(js); TR["state"].append(np.full(n, state)); TR["pb"].append(np.array([pb_idx[x] for x in pbs], int))
        TR["ty"].append(ty); TR["age"].append(AGE[t, js]); TR["kind"].append(np.full(n, kind)); TR["net"].append(g - cost); TR["cost"].append(cost)
        TR["st3"].append(sim["stopped"] & (sim["t_exit"] <= 2)); TR["hit1"].append(sim["hit"][0]); TR["hit3"].append(sim["hit"][2]); TR["stopped"].append(sim["stopped"])
        TR["exit_k"].append(np.where(kx >= 0, kx, A.HORIZON - 1)); TR["never_w"].append(M["faller15"] & ~M["up10_beforef"]); TR["faller"].append(M["faller15"])
        TR["risk_pct"].append((entry - stop) / entry * 100)
        MK.append(marks[:, :NK] - cost[:, None])
    for t in range(t0, t1 + 1):
        S = SS.get(t)
        if S is None: continue
        date = str(P.dates[t]); st = A.STATES.index(S["state"])
        U = A.universe(P, t, S); Ux = X.universe_mask(P, t, S); js = np.where(U)[0]
        f = X.day_features(P, t, S, Ux, Xc, ev)          # hot_tape is not a routing input (overlays read ret5, ret_today, vol_x, cir, locked_today, since10_split)
        tyN = A.stock_types(P, t, S, Xc.first)
        covered = feed_last is not None and feed_last >= date
        res = PC.results_tonight(by_day.get(date, []), date, P.syms) if covered else None
        pbN = PC.route(PC.overlays(f, tyN, res), tyN)
        for pb in PC.PLAYBOOK_IDS: routes[pb][st] += int((pbN[js] == pb).sum())
        # next-open LOW3 trades for every universe stock (the study's rows), whatever the route
        e = t + 1; adr = S["adr"][js]; px = P.AO[e, js]
        nod = ~np.isfinite(px) | ~np.isfinite(P.AC[e, js]) | ~np.isfinite(adr); locked = P.AH[e, js] == P.AL[e, js]
        sto, wid, tw, under = A.apply_bounds(px, A.stop_raw(P, "LOW3", t, js, px, adr), adr)
        valid = ~nod & ~locked & ~tw & np.isfinite(sto) & (px - sto > 0)
        excl["next_open"]["no_data"] += int(nod.sum()); excl["next_open"]["locked"] += int((locked & ~nod).sum()); excl["next_open"]["too_wide"] += int((tw & ~nod & ~locked).sum())
        excl["next_open"]["other"] += int((~valid).sum() - nod.sum() - (locked & ~nod).sum() - (tw & ~nod & ~locked).sum())
        v = np.where(valid)[0]
        if v.size: add(t, js[v], st, pbN[js[v]], tyN[js[v]], 0, e, px[v], sto[v], adr[v])
        # DAY_TWO: the study-2 buy-stop for the stocks routed there
        d2 = js[pbN[js] == "DAY_TWO"]
        if d2.size:
            trig, stp, ok = X.order(P.AH[t, d2], P.AL[t, d2], S["adr"][d2])
            fl, entry, _skip = X.fill(P.AO[e, d2], P.AH[e, d2], P.AL[e, d2], P.AC[e, d2], trig); fl &= ok
            excl["buy_stop"]["orders"] += int(ok.sum()); excl["buy_stop"]["orders_not_placed_too_wide"] += int((~ok).sum()); excl["buy_stop"]["not_filled"] += int((ok & ~fl).sum())
            fi = np.where(fl)[0]
            if fi.size: add(t, d2[fi], st, ["DAY_TWO"] * fi.size, tyN[d2[fi]], 1, e, entry[fi], stp[fi], S["adr"][d2[fi]])
    if with_s2:                                        # study 2's S5 list on its own window and universe (reproduction only)
        for t in range(S2_FIRST, S2_LAST + 1):
            S = SS.get(t)
            if S is None: continue
            Ux = X.universe_mask(P, t, S); js = np.where(Ux)[0]; d = t + 1
            f = X.day_features(P, t, S, Ux, Xc, ev); s5 = X.stacks({k: v[js] for k, v in f.items()})["S5"]; m = js[np.asarray(s5, bool)]
            if not m.size: continue
            trig, stp, ok = X.order(P.AH[t, m], P.AL[t, m], S["adr"][m])
            fl, entry, _ = X.fill(P.AO[d, m], P.AH[d, m], P.AL[d, m], P.AC[d, m], trig); fl &= ok; fi = np.where(fl)[0]
            if not fi.size: continue
            sim = A.simulate(P, m[fi], d, entry[fi], stp[fi], fill="open", exits=X.EXITS)
            S2["net"].append(sim["gross"]["HALF3_TRAIL"] - A.cost_r(entry[fi], entry[fi] - stp[fi])); S2["hit3"].append(sim["hit"][list(A.KS).index(3)]); S2["t"].append(np.full(fi.size, t))
    out = {k: np.concatenate(v) for k, v in TR.items()}; out["marks"] = np.concatenate(MK, axis=0)
    out["s2"] = {k: (np.concatenate(v) if v else np.array([])) for k, v in S2.items()}
    out["routes"] = routes; out["excluded"] = excl; out["t0"], out["t1"] = t0, t1; out["dates"] = [str(x) for x in P.dates]
    out["feed_last"] = feed_last; out["syms"] = list(P.syms)
    return out


# ---------------------------------------------------------------- shapes
def shape(R, sel):
    n = int(sel.sum())
    cell = {"trades": n, "stocks": int(np.unique(R["j"][sel]).size), "too_few": n < MIN_TRADES}
    if n < MIN_TRADES:
        cell["dot_pile"] = None; cell["path_fan"] = None; return cell
    x = R["net"][sel] * 100; mk = R["marks"][sel] * 100; ek = R["exit_k"][sel]; lost = x < 0
    cell["dot_pile"] = {"quantiles_per_100": [r1(q) for q in np.percentile(x, QLEV)], "mean_per_100": r2(x.mean()), "median_per_100": r2(np.median(x)),
                        "lost_pct": r1(100 * lost.mean()), "stopped_within_3_sessions_pct": r1(100 * R["st3"][sel].mean()),
                        "reached_3x_risk_pct": r1(100 * R["hit3"][sel].mean()), "median_cost_per_100": r1(np.median(R["cost"][sel]) * 100)}
    fan = {f"p{q}": [r1(v) for v in np.percentile(mk, q, axis=0)] for q in FAN_Q}
    fan["open_pct"] = [r1(100 * (ek > k).mean()) for k in range(NK)]
    fan["stop_level_per_100"] = -100
    fan["never_worked_pct"] = r1(100 * R["never_w"][sel].mean())
    fan["stopped_before_up_100_pct"] = r1(100 * (R["stopped"][sel] & ~R["hit1"][sel]).mean())
    le = ek[lost]
    fan["losers"] = {"trades": int(lost.sum()), "median_exit_session": r1(np.median(le)) if le.size else None,
                     "out_by_session_2_pct": r1(100 * (le <= 2).mean()) if le.size else None, "out_by_session_5_pct": r1(100 * (le <= 5).mean()) if le.size else None,
                     "out_by_session_10_pct": r1(100 * (le <= 10).mean()) if le.size else None}
    cell["path_fan"] = fan
    return cell


def playbook_sel(R, pb):
    i = PC.PLAYBOOK_IDS.index(pb)
    return (R["pb"] == i) & (R["kind"] == (1 if pb == "DAY_TWO" else 0))


def state_sel(R, s):
    return np.ones(R["net"].size, bool) if s == "all" else (R["state"] == A.STATES.index(s))


def build_playbooks(R):
    out = {}
    seas = LA.seasoned(R["age"])
    for pb in PC.PLAYBOOK_IDS:
        bk = PC.PLAYBOOKS[pb]
        rs = R["routes"][pb]
        d = {"name": bk["name"], "what": bk["what"], "entry": bk["entry"]["words"], "stop": bk["stop"]["words"], "exit": bk["exit"]["words"],
             "routed_stock_days": {"rising": int(rs[0]), "choppy": int(rs[1]), "falling": int(rs[2]), "all": int(rs.sum())}}
        if pb in NO_TRADE:
            d["states"] = None; d["null_reason"] = NO_TRADE[pb]; out[pb] = d; continue
        sp = playbook_sel(R, pb); d["states"] = {}
        for s in STATE_KEYS:
            ss = sp & state_sel(R, s)
            cell = {"all_stocks": shape(R, ss), "seasoned": shape(R, ss & seas)}
            cell["newly_liquid_share_pct"] = r1(100 * (~seas[ss]).mean()) if ss.any() else None
            if pb in A.TYPES and s != "all":
                row = (R["ty"] == A.TYPES.index(pb)) & (R["kind"] == 0) & state_sel(R, s)
                cell["study_row"] = f"B|{pb}|{s}|LOW3"; cell["study_row_trades"] = int(row.sum()); cell["routed_to_an_overlay"] = int((row & ~sp).sum())
            d["states"][s] = cell
        out[pb] = d
    return out


def below_minus_100(R, sel):
    """why the middle result sits under -100 (added 16 Nov after the audit): exits at the stop level, gaps through it, and the cost"""
    g = (R["net"][sel] + R["cost"][sel]) * 100; c = R["cost"][sel] * 100; at = np.abs(g + 100) < 1e-9; gap = g < -100 - 1e-9
    return {"trades": int(sel.sum()), "out_at_the_stop_price_pct": r1(100 * at.mean()), "out_below_the_stop_price_pct": r1(100 * gap.mean()),
            "below_stop_exits_average_extra_loss_per_100": r1(-100 - g[gap].mean()) if gap.any() else None,
            "cost_per_100_median": r1(np.median(c)), "risk_pct_of_entry_median": r2(np.median(R["risk_pct"][sel])),
            "median_before_cost_per_100": r1(np.median(g)), "median_after_cost_per_100": r1(np.median(g - c))}


# ---------------------------------------------------------------- reproduction (audited loader and corrected loader)
def repro_numbers(R):
    """the figures the audited files print, recomputed from a pass: MOTION_20 (row and seasoned), average stock, 18 type x state cells, S5"""
    k0 = R["kind"] == 0; seas = LA.seasoned(R["age"]); m20 = k0 & (R["pb"] == PC.PLAYBOOK_IDS.index("MOTION_20"))
    f = lambda sel: {"trades": int(sel.sum()), "net_r_per_trade": r4(R["net"][sel].mean()) if sel.any() else None,
                     "stopped_within_3_pct": r2(100 * R["st3"][sel].mean()) if sel.any() else None, "reached_3r_pct": r2(100 * R["hit3"][sel].mean()) if sel.any() else None}
    out = {"MOTION_20": f(m20), "MOTION_20_seasoned": f(m20 & seas), "average_stock": f(k0)}
    for ty, s in STUDY_CHECK_CELLS:
        out[f"B|{ty}|{s}|LOW3"] = f(k0 & (R["ty"] == A.TYPES.index(ty)) & (R["state"] == A.STATES.index(s)))
    s2 = R["s2"]
    if s2["net"].size: out["S5_whole"] = {"trades": int(s2["net"].size), "net_r_per_trade": r4(s2["net"].mean()), "reached_3r_pct": r4(100 * s2["hit3"].mean())}
    return out


def audited_numbers():
    am = json.loads((DATA / "asym_map.json").read_text(encoding="utf-8")); rows = {r["id"]: r for r in am["rows"]}
    fe = json.loads((DATA / "first_entry_check_s12.json").read_text(encoding="utf-8")) if (DATA / "first_entry_check_s12.json").exists() else None
    es = json.loads((DATA / "explosion_signs.json").read_text(encoding="utf-8"))
    g = lambda r: {"trades": r["n"], "net_r_per_trade": r["net_mean_r"]["HALF3_TRAIL"], "stopped_within_3_pct": r["stopped_within_3_pct"], "reached_3r_pct": r["p_hit_pct"]["3R"]}
    out = {"MOTION_20": dict(g(rows[PC.MOTION_ROW]), source=f"design/data/asym_map.json rows {PC.MOTION_ROW}"),
           "average_stock": dict(g(am["base"]["NEXT_OPEN|LOW3"]), source="design/data/asym_map.json base NEXT_OPEN|LOW3")}
    sea = next((r for r in ((fe or {}).get("study1") or {}).get("rows") or [] if r.get("key") == "MOTION_20"), None)
    if sea:
        out["MOTION_20_seasoned"] = {"trades": sea["without"]["trades"], "net_r_per_trade": sea["without"]["net_r_per_trade"],
                                     "source": "design/data/first_entry_check_s12.json study1.rows[key=MOTION_20].without (newly-liquid stock-days removed)"}
    for ty, s in STUDY_CHECK_CELLS:
        k = f"B|{ty}|{s}|LOW3"; out[k] = dict(g(rows[k]), source=f"design/data/asym_map.json rows {k}")
    w = es["capture"]["S5"]["take"]["whole"]
    out["S5_whole"] = {"trades": w["fills_full_horizon"], "net_r_per_trade": w["net_pess_HALF3_TRAIL_per_trade"], "reached_3r_pct": w["p3R_pess_pct"],
                       "source": "design/data/explosion_signs.json capture.S5.take.whole (pessimistic)"}
    return out


def reproduction(old, new):
    aud = audited_numbers(); out = {}
    for k, a in aud.items():
        o, n = old.get(k), new.get(k)
        row = {"audited": a, "audited_loader": o, "corrected_loader": n}
        if o:
            row["audited_loader_equals_audited"] = all(o.get(f) == a.get(f) for f in ("trades", "net_r_per_trade") if a.get(f) is not None) and \
                all(o.get(f) is None or abs(o[f] - a[f]) < 0.006 for f in ("stopped_within_3_pct", "reached_3r_pct") if a.get(f) is not None)
        if o and n and o.get("net_r_per_trade") is not None and n.get("net_r_per_trade") is not None:
            row["corrected_minus_audited_loader_r"] = r4(n["net_r_per_trade"] - o["net_r_per_trade"]); row["trades_difference"] = n["trades"] - o["trades"]
        out[k] = row
    return out


# ---------------------------------------------------------------- the file
def meta(R, rep):
    d = R["dates"]
    return {"session": d[-1], "built_by": "web/tools/build_outcome_shapes.py", "uses_no_data_after": d[-1],
            "store": {"first": d[0], "last": d[-1], "sessions": len(d), "pinned": f"cut at {PIN_STORE} on every build (later sessions are not read): the window's last outcome session is inside it, and the whole-store fund label and the adjusted-price scale stay fixed, so the past shapes do not change night to night"},
            "window": {"first_signal": d[R["t0"]], "last_signal": d[R["t1"]], "signal_evenings": R["t1"] - R["t0"] + 1, "first_entry": d[R["t0"] + 1],
                       "last_outcome_session": d[R["t1"] + 1 + A.HORIZON - 1],
                       "rule": "study 1's signal window (design/data/asym_map.json _meta.window), held fixed by date: every trade has its 40 sessions inside the store"},
            "price_loader": PF.PRICE_LOADER, "price_loader_note": PF.LOADER_NOTE + " The audited study files were computed on the earlier loader (stalk_core.load_panel); _meta.reproduction has both.",
            "definitions": {
                "playbooks": "the engine's ten kinds of setup (web/tools/poly_core.py PLAYBOOK_IDS); each past stock-evening is routed exactly as tonight's read routes it (first of MOTION_20, DAY_TWO, RESULTS_OUT, JUST_EXPLODED that holds, else the stock's type)",
                "market state": "rising / choppy / falling on the signal evening (stalk_core.score_day: share of liquid stocks above their 50-day average at least 60 rising, at most 40 falling); 'all' pools the three",
                "trade": "each playbook's own plan: entry, exit price if wrong (stop) and exit as in the playbook's entry / stop / exit words; 40 sessions at most; cost 0.40% of the entry for the round trip",
                "per_100": "rupees made or lost per Rs 100 risked: (exit value - entry) / (entry - stop) x 100, after cost. -100 = the full amount risked",
                "dot_pile.quantiles_per_100": "50 values: the 1st, 3rd, 5th, ..., 99th percentile of the trades' results (each stands for 2 of every 100 past trades)",
                "dot_pile.mean_per_100 / median_per_100": "average and middle result per Rs 100 risked",
                "dot_pile.lost_pct": "trades that ended below zero after cost, out of 100",
                "dot_pile.stopped_within_3_sessions_pct": "trades that hit the first exit price on the entry session or the 2 sessions after it (sessions 0-2), out of 100 (study 1's stopped_within_3)",
                "dot_pile.reached_3x_risk_pct": "trades whose price reached the entry plus 3 times the risk before the first exit price, out of 100 (study 1's 3R first passage)",
                "path_fan.p10..p90": "for sessions 0 (the entry session) to 20: the 10th, 25th, 50th, 75th and 90th percentile of the trade's value at that session's close, per Rs 100 risked, after cost. A trade that has exited keeps its realised result from its exit session on; a session with no print keeps the last close",
                "path_fan.session_0": "session 0 is marked at the entry session's close (after cost), not at zero: a trade bought at the open has already moved by that close, and one stopped that session already shows its realised result",
                "path_fan.open_pct": "trades still holding at least half the position at that session's close, out of 100",
                "path_fan.stop_level_per_100": "the first exit price, always -100 on this scale before cost; a trade stopped there shows -100 minus its cost (dot_pile.median_cost_per_100 is the cell's middle cost), and a gap through the stop ends lower",
                "dot_pile.median_cost_per_100": "the middle round-trip cost of the cell's trades, per Rs 100 risked (0.40% of the entry is a larger share of a tight risk)",
                "path_fan.never_worked_pct": "ride the wave's definition (web/tools/wave_core.path_measures): the close fell 15% or more under the entry within 40 sessions and the price had not traded 10% above the entry on an earlier session; counted on the stock's path whatever the trade did, out of 100",
                "path_fan.stopped_before_up_100_pct": "trades that hit the first exit price before the price ever traded at the entry plus 1 times the risk (+100), out of 100",
                "path_fan.losers": "of the trades that ended below zero: the middle exit session and how many were out by sessions 2, 5 and 10 (session 39 = held to the end)",
                "seasoned": "the same with stocks in their first 20 evenings in the liquid list removed (web/tools/liquid_age.py: liquid age under 20 on the signal evening); the screen draws this one by default",
                "all_stocks": "every routed trade, newly-liquid stocks included",
                "newly_liquid_share_pct": "of the cell's routed trades, those by stocks in their first 20 liquid evenings, out of 100",
                "too_few": f"true when the cell has fewer than {MIN_TRADES} trades: the shapes are null and the screen says not enough past trades to draw this",
                "study_row": "type playbooks: the study 1 row of the same type and state; study_row_trades counts all of that type's trades, routed_to_an_overlay those that tonight's routing sends to MOTION_20, DAY_TWO, RESULTS_OUT or JUST_EXPLODED instead (so they are not in this cell)",
                "routed_stock_days": "universe stock-evenings routed to the playbook in the window, before any trade rule (a stop wider than 2.5 normal days, a locked or missing entry bar or an unfilled buy-stop is no trade)",
                "null_reason": "why a playbook has no shapes"},
            "quantile_levels": QLEV, "fan_sessions": list(range(NK)),
            "results_feed": {"file": "design/data/feeds/ep_earnings_merged.jsonl", "last_filing_day": R["feed_last"], "rule": "as build_poly_read: an evening counts as covered when the feed's last filing day is on or after it"},
            "excluded": R["excluded"],
            "sources": ["web/tools/poly_core.py (routing, playbook words)", "web/tools/asym_core.py (simulate, stop_raw, apply_bounds, cost_r, universe, stock_types)",
                        "web/tools/explosion_core.py (events, day_features, stacks, order, fill)", "web/tools/liquid_age.py", "web/tools/wave_core.py (windows, path_measures)",
                        "web/tools/panel_fixed.py and web/tools/stalk_core.py (price loaders)", "NSE daily files (BHAV folder)", "design/data/asym_map.json, explosion_signs.json (reproduction)"],
            "what_this_is_not": "Not a forecast and not a rating of any setup: the spread and path of past trades of one window (Jun 2025 to Sep 2026) as the studies measured them. "
                                "No tier or ranking is read or written here; the studies' own records are in poly_read.json. A cell's numbers are past trades on one 15-month window, "
                                "where a few stocks can carry a cell's average.",
            "below_minus_100": {
                "words": "Why the middle trade shows a loss bigger than the Rs 100 risked: about 7 in 10 of these trades end at the first exit price, which is "
                         "exactly -100 before cost. The round-trip cost (0.40% of the entry) is then taken from the amount risked: a stop 2.5% under the entry "
                         "makes the cost about 16 per Rs 100 risked, so a stopped trade shows about -116. A few trades open below the exit price and end lower "
                         "still. Risk is measured from the actual entry price (the next session's open, or the buy-stop fill) to the first exit price, and the "
                         "cost is taken once.",
                "all_next_open_trades": below_minus_100(R, R["kind"] == 0),
                "by_playbook_all_states": {pb: below_minus_100(R, playbook_sel(R, pb)) for pb in PC.PLAYBOOK_IDS if pb not in NO_TRADE and playbook_sel(R, pb).any()}},
            "reproduction": rep}


def pinned(loader):
    """load with the store cut at PIN_STORE (or at an earlier STALK_UNTIL already set, for cut-store tests). Added 16 Nov after the audit:
    on the 16 Nov store the whole-store fund label changed one symbol (ABSLPSE, no trade) and the rescaled adjusted prices flipped exact
    low-equals-stop ties on 7 trades (exit session moved, result unchanged), which moved one open_pct value by 0.1. The window's trades all
    end by 2026-11-12, so pinning the store keeps every past shape byte-stable night to night."""
    keep = os.environ.get("STALK_UNTIL"); os.environ["STALK_UNTIL"] = min(keep, PIN_STORE) if keep else PIN_STORE
    try: return loader()
    finally:
        if keep is None: os.environ.pop("STALK_UNTIL", None)
        else: os.environ["STALK_UNTIL"] = keep


def build(log=print, old_loader=True):
    t_ = time.time()
    P = pinned(PF.load_panel); log(f"corrected panel {P.T}x{P.N} {P.dates[0]}..{P.dates[-1]} ({time.time()-t_:.0f}s)")
    R = run_pass(P, with_s2=True, log=log); log(f"corrected pass: {R['net'].size} trades ({time.time()-t_:.0f}s)")
    new = repro_numbers(R); pbs = build_playbooks(R)
    old = {}
    if old_loader:
        del P
        Po = pinned(SC.load_panel)                                                                 # the studies' own store as well as their own loader
        Ro = run_pass(Po, with_s2=True, log=log); old = repro_numbers(Ro); log(f"audited-loader pass: {Ro['net'].size} trades ({time.time()-t_:.0f}s)")
        del Po, Ro
    rep = {"rule": f"each figure the audited files print, recomputed: audited_loader = the studies' own loader (stalk_core.load_panel) on their own store (cut at {AUDITED_STORE_LAST}), which must equal the audited file; corrected_loader = panel_fixed on this file's store, the loader of the shapes in this file",
           "audited_loader_run": bool(old_loader),
           "audited_loader_note": ("run in this build" if old_loader else
                                   "not run in this build (--no-audit-loader, the evening step): audited_loader columns are null rather than copied from an earlier run; "
                                   "the last full run is checked by test_build_outcome_shapes.py and tools/research/v3_data_audit.py"),
           "cells": reproduction(old, new),
           "note": "Type cells here are the study's rows (every stock of the type); the published type shapes route MOTION_20, DAY_TWO, RESULTS_OUT and JUST_EXPLODED stocks out first, so their means differ from these by design"}
    doc = {"_meta": None, "playbooks": pbs}
    doc["_meta"] = meta(R, rep)
    return doc, R


def dumps(doc):
    return json.dumps(doc, separators=(",", ":"), ensure_ascii=False)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=str(OUT)); ap.add_argument("--no-audit-loader", action="store_true"); a = ap.parse_args()
    doc, _ = build(old_loader=not a.no_audit_loader)
    from atomic_io import write_text_atomic
    n = write_text_atomic(a.out, dumps(doc))
    print(f"wrote {a.out} ({n} bytes)")


if __name__ == "__main__":
    main()
