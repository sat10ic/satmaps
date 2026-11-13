#!/usr/bin/env python3
"""Asymmetry map (13 Nov 2026): every candidate group of trades re-measured in R (units of its own initial risk) as a first-passage
question, against a matched random control (every liquid stock entered the same morning with the same stop rule).
Rules, bins, stops, exits and the pass rule were fixed in the orchestrator's brief before any result was seen.

  A  BASE       every liquid stock-day, per (entry, stop) combination
  B  CELLS      six stock types x three market states (types judged on the signal evening, winners_polymorphic.py definitions)
  C  RULE SETS  engine_rules.day_signals with its 10-session lockout, own stop and ADR1; A_CORE with the strong-start entry;
                the stalk list's top 12 each evening; listed names on the day they fire (stalk_hindcast.py definitions)
  D  TRAITS     ten traits in fixed bins, on all liquid stock-days and inside NEAR_HIGH, IN_MOTION, QUIET
  E  STATISTICS per-day excess over BASE (same day, same entry, same stop, same exit), 10-session block bootstrap over days
                (2,000 draws, fixed seed), early 60% / late 40% of signal days, one-sided p (shifted-null bootstrap), BH q across
                every tested row of B, C and D on ONE primary measure: net mean R under HALF3_TRAIL with the LOW3 stop (rule sets: their
                own stop); placebo (outcomes taken 60 sessions BEFORE the signal)
Entry = next session's open unless stated; horizon 40 sessions; cost 0.40% round trip in R. Writes design/data/asym_map.json.
Usage: BHAV=<folder> python3 tools/research/asym_map.py
"""
import hashlib, json, sys, time, warnings
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(Path(__file__).resolve().parent))
from stalk_core import load_panel, score_day, DATA, TOP_N
import engine_rules as ER
import asym_core as A
import asym_null as NULLSIM
warnings.simplefilter("ignore", RuntimeWarning)

T_FIRST, PLACEBO_SHIFT = 126, 60
COMBOS = [("NEXT_OPEN", "ADR1"), ("NEXT_OPEN", "LOW3"), ("NEXT_OPEN", "ADR15"), ("NEXT_OPEN", "DAYLOW"), ("NEXT_OPEN", "MID"), ("NEXT_OPEN", "CL15"), ("NEXT_OPEN", "LOW5P"), ("STRONG_START", "MID")]
SETS = ["IGN", "GATED", "A_CORE", "A_GROUP", "ENGINE_B", "AVWAP", "AVWAP_TIGHT"]
OWN_STOP = {"IGN": "MID", "GATED": "MID", "A_CORE": "MID", "A_GROUP": "MID", "ENGINE_B": "CL15", "AVWAP": "LOW5P", "AVWAP_TIGHT": "LOW5P"}
TRAIT_BINS = {"coil3": [0, 0.8, 1.0, 1.3, 1.8, 99], "adr_pct": [0, 3, 4, 5, 6.5, 99], "ret5_pct": [-99, -5, 0, 5, 10, 20, 999], "rs63": [0, 30, 50, 70, 90, 95, 101],
              "below_adr": [-99, -0.5, 0, 1, 2, 3, 6, 99], "vol_x": [0, 0.8, 1.2, 2, 4, 999], "close_in_range": [0, 0.3, 0.7, 0.9, 1.01], "accum10": [0, 1, 2, 3, 4, 11],
              "theme_hot_other": [0, 1, 2, 3, 5, 99], "risk_low3_pct": [0, 1.5, 3, 4.5, 6, 9, 100]}
TRAIT_WORDS = {"coil3": "3-day span in normal days (tightness)", "adr_pct": "normal daily range %", "ret5_pct": "5-session move %", "rs63": "strength rank (63-session move, percentile)",
               "below_adr": "normal days under the prior 20-session high", "vol_x": "today's volume / 50-session median", "close_in_range": "close position in the day's range (0 low, 1 high)",
               "accum10": "up-closes on heavy delivery in 10 sessions", "theme_hot_other": "other theme members up 5%+ today", "risk_low3_pct": "LOW3 stop distance under the signal close %"}
D_UNIVERSES = ["ALL", "NEAR_HIGH", "IN_MOTION", "QUIET"]
PRIMARY_EXIT, MIN_TRADES = "HALF3_TRAIL", 30
EXCESS_EXITS = ("FIX3", "TRAIL_LOW5", "HALF3_TRAIL")
PASS_RULE = ("A row passes only if ALL hold on the primary measure (net mean R under HALF3_TRAIL; stop LOW3, or the rule set's own stop): "
             "(1) day-weighted net mean R above the measured null's gross mean R for HALF3_TRAIL with the same stop kind (ADR1 null for ADR1, LOW3 null for every structure stop); "
             "(2) excess over BASE on the same days with its 90% bootstrap range clear of zero (low end > 0); (3) BH q <= 0.10 across every tested primary row of B, C and D; "
             "(4) the late 40% of signal days' excess mean not negative.")

PASS_RULE_V2 = ("Tiers on the primary measure (net R under HALF3_TRAIL; stop LOW3, or the rule set's own stop). EDGE = all of: the row's own day-weighted net mean R has a 90% "
                "bootstrap range entirely above zero; its excess over BASE has a 90% range above zero; BH q <= 0.10; at least 20 signal days in the late 40% and the late 40%'s own net "
                "mean R not negative; signal days in at least 8 separate market-state episodes. LEAD = excess range above zero and q <= 0.10, but not EDGE. NONE = everything else "
                "(including every row outside the tested primary family).")


def main():
    t_start = time.time()
    P = load_panel(); T, N = P.T, P.N; AO, AH, AL, AC = P.AO, P.AH, P.AL, P.AC
    T_LAST = T - 42; T0P = T_FIRST - PLACEBO_SHIFT
    ctx = ER.prep(P); first = ctx["first"]
    Sc = {}
    for t in range(T0P - 1, T_LAST + 1): Sc[t] = score_day(P, t)
    t_load = time.time() - t_start
    # ------------------------------------------------------------------ outcome tables: every liquid stock-day, every combination
    cols = {k: [] for k in ("t", "j", "nodata", "locked", "adr")}; C = {c: {k: [] for k in ("valid", "risk", "wid", "tw", "under", "h", "mfe", "st3", "stopped", "amb", "stale", "cost", "stop", "entry", *[f"g_{x}" for x in A.EXITS])} for c in COMBOS}
    idx2 = np.full((T, N), -1, np.int64); nrow = 0; skipped_days = []; fund_excl = {}; fsym_excl = {}; fsym_seen = {}; fl_seen = {}; ever_liq = np.zeros(N, bool); liq_days = np.zeros(N, int); FS = A.fund_screen(P)
    for t in range(T0P, T_LAST + 1):
        S = Sc[t]
        if S is None: skipped_days.append(str(P.dates[t])); continue
        fl = A.fund_like(P, t) & S["liq"]; fund_excl[t] = int(fl.sum())
        if t >= T_FIRST:
            for j in np.where(fl & ~A.fund_symbol_mask(P))[0]: fl_seen[P.syms[j]] = fl_seen.get(P.syms[j], 0) + 1
            ever_liq |= S["liq"]; liq_days += S["liq"]
        fs = A.fund_symbol_mask(P) & S["liq"] & ~fl; fsym_excl[t] = int(fs.sum())
        if t >= T_FIRST:
            for j in np.where(fs)[0]: fsym_seen[P.syms[j]] = fsym_seen.get(P.syms[j], 0) + 1
        js = np.where(A.universe(P, t, S))[0]; e = t + 1; adr = S["adr"][js]; n = js.size
        idx2[t, js] = np.arange(nrow, nrow + n); nrow += n
        cols["t"].append(np.full(n, t)); cols["j"].append(js); cols["adr"].append(adr)
        locked = AH[e, js] == AL[e, js]
        for (en, sk) in COMBOS:
            px = AO[e, js] if en == "NEXT_OPEN" else AC[e, js]
            nod = ~np.isfinite(px) | ~np.isfinite(AC[e, js]) | ~np.isfinite(adr)
            if en == "NEXT_OPEN" and sk == "ADR1": cols["nodata"].append(nod); cols["locked"].append(locked & ~nod)
            st = A.stop_raw(P, sk, t, js, px, adr); st, wid, tw, under = A.apply_bounds(px, st, adr)
            valid = ~nod & ~locked & ~tw & np.isfinite(st) & (px - st > 0)
            d = C[(en, sk)]; vj = np.where(valid)[0]
            v = A.simulate(P, js[vj], e, px[vj], st[vj], fill="open" if en == "NEXT_OPEN" else "close")
            full = lambda arr, fill=np.nan, dt=float: (lambda z: (z.__setitem__(vj, arr), z)[1])(np.full(n, fill, dt))
            d["valid"].append(valid); d["risk"].append(np.where(valid, (px - st) / px * 100, np.nan)); d["wid"].append(wid & ~nod); d["tw"].append(tw & ~nod & ~locked); d["under"].append(under & ~nod)
            hh = np.zeros((len(A.KS), n), bool); hh[:, vj] = v["hit"]; d["h"].append(hh)
            d["mfe"].append(full(v["mfe"])); d["stopped"].append(full(v["stopped"], False, bool)); d["st3"].append(full(v["stopped"] & (v["t_exit"] <= 2), False, bool))
            d["amb"].append(full(v["ambiguous"], False, bool)); d["stale"].append(full(v["stale"], False, bool)); d["cost"].append(full(A.cost_r(px[vj], px[vj] - st[vj]))); d["stop"].append(full(st[vj])); d["entry"].append(full(px[vj]))
            for x in A.EXITS: d[f"g_{x}"].append(full(v["gross"][x]))
    for k in cols: cols[k] = np.concatenate(cols[k])
    for c in COMBOS:
        for k in C[c]: C[c][k] = np.concatenate(C[c][k], axis=1 if k == "h" else 0)
        for x in A.EXITS: C[c][f"n_{x}"] = C[c][f"g_{x}"] - C[c]["cost"]
    R_t, R_j = cols["t"], cols["j"]; t_sim = time.time() - t_start - t_load
    print(f"outcome tables: {nrow} stock-days x {len(COMBOS)} combinations, {time.time() - t_start:.0f}s")
    # ------------------------------------------------------------------ labels at the signal evening (t >= T_FIRST)
    win_days = [t for t in range(T_FIRST, T_LAST + 1) if Sc[t] is not None]
    state_of = {t: Sc[t]["state"] for t in range(T0P, T_LAST + 1) if Sc[t] is not None}
    run_id, rid, prev = {}, -1, None
    for t in win_days:
        if state_of[t] != prev: rid += 1; prev = state_of[t]
        run_id[t] = rid
    episodes_list = []
    for t in win_days:
        if not episodes_list or episodes_list[-1][0] != state_of[t]: episodes_list.append([state_of[t], 0])
        episodes_list[-1][1] += 1
    cut_t = win_days[int(len(win_days) * 0.6)]
    TY = np.full(nrow, -1); ST = np.full(nrow, -1); TR = {k: np.full(nrow, np.nan) for k in TRAIT_BINS}
    sig_rows = {s: [] for s in SETS}; ss_rows = []; top_rows = []; fire_rows = []; lock = ER.Lockout(); recent_top = []; own_check = {s: [0, 0] for s in SETS}
    for t in range(T_FIRST - 5, T_LAST + 1):
        S = Sc[t]
        if S is None: recent_top.append(np.array([], int)); recent_top = recent_top[-5:]; continue
        g0 = np.where(S["gate"])[0]; top = g0[np.argsort(-S["score"][g0], kind="stable")][:TOP_N]
        if t >= T_FIRST:
            rows = idx2[t]; js = np.where(rows >= 0)[0]; rr = rows[js]
            TY[rr] = A.stock_types(P, t, S, first)[js]; ST[rr] = A.STATES.index(S["state"])
            tv = A.traits(P, t, S, ctx["lDQ"])
            for k in TRAIT_BINS: TR[k][rr] = tv[k][js]
            top_rows += [int(idx2[t, j]) for j in top if idx2[t, j] >= 0]
            listed = np.zeros(N, bool)
            for a_ in recent_top: listed[a_] = True
            fire = S["liq"] & (AC[t] >= S["pivot"]) & (P.cir[t] >= 0.7) & listed
            fire_rows += [int(idx2[t, j]) for j in np.where(fire)[0] if idx2[t, j] >= 0]
            B = Sc.get(t - 1)
            if B is not None:
                sg = ER.day_signals(P, t, S, B, ctx)
                for s in SETS:
                    for j, stp, adr in sg[s]:
                        if not lock.take(s, t, j): continue
                        ref = A.stop_raw(P, OWN_STOP[s], t, np.array([j]), np.array([AO[t + 1, j]]), np.array([adr]))[0]
                        own_check[s][0] += 1; own_check[s][1] += int(abs(ref - stp) <= 1e-6 * max(1.0, abs(stp)))
                        if idx2[t, j] >= 0:
                            sig_rows[s].append(int(idx2[t, j]))
                            if s == "A_CORE":
                                en = ER.entry_for(P, "STRONG_START", t, j)
                                if en is not None and en[0] != "none": ss_rows.append(int(idx2[t, j]))
        recent_top.append(top); recent_top = recent_top[-5:]
    for s, (a, b) in own_check.items(): assert a == b, f"own stop mismatch in {s}: {b} of {a}"
    in_win = (R_t >= T_FIRST)
    # ------------------------------------------------------------------ per-day base means for every combination
    MEAS = [f"n_{x}" for x in A.EXITS] + [f"g_{x}" for x in A.EXITS] + ["cost"]
    def day_means(sel, c, key):
        d = C[c]; v = sel[d["valid"][sel]]
        vals = d[key][v]; ok = np.isfinite(vals); tt = R_t[v][ok]
        s = np.bincount(tt, weights=vals[ok], minlength=T); n = np.bincount(tt, minlength=T)
        with np.errstate(invalid="ignore", divide="ignore"): return np.where(n > 0, s / n, np.nan), n
    all_rows = np.arange(nrow)
    BASE_DAY = {c: {k: day_means(all_rows, c, k)[0] for k in MEAS} for c in COMBOS}
    # ------------------------------------------------------------------ the measured null (vectorised path; asym_null.py asserts it equals the reference loops)
    nP = NULLSIM.panel(); NULL = {"ADR1": NULLSIM.run_null("ADR1", nP), "LOW3": NULLSIM.run_null("LOW3", nP)}; null_meta = NULLSIM.meta(nP)
    null_for = lambda sk: NULL["ADR1"] if sk in ("ADR1", "ADR15") else NULL["LOW3"]
    # ------------------------------------------------------------------ row statistics
    def stats(sel, c, primary=False, with_excess=True):
        d = C[c]; sel = np.asarray(sel, np.int64); sel = sel[(R_t[sel] >= T_FIRST)] if sel.size else sel
        v = sel[d["valid"][sel]]; out = {"entry": c[0], "stop": c[1]}
        nod = cols["nodata"][sel] | (~np.isfinite(C[c]["risk"][sel]) & ~d["tw"][sel] & ~cols["locked"][sel] & ~cols["nodata"][sel])
        out["selected"] = int(sel.size); out["n"] = int(v.size)
        out["excluded"] = {"no_data": int(cols["nodata"][sel].sum()), "not_fillable_locked": int(cols["locked"][sel].sum()), "too_wide": int(d["tw"][sel].sum()),
                           "other": int(sel.size - v.size - cols["nodata"][sel].sum() - cols["locked"][sel].sum() - d["tw"][sel].sum())}
        out["widened_to_floor"] = int((d["wid"][sel] & d["valid"][sel]).sum()); out["open_at_or_under_stop"] = int((d["under"][sel] & d["valid"][sel]).sum())
        if v.size == 0: out["tested"] = False; return out
        tt = R_t[v]; days = np.unique(tt)
        out.update({"stocks": int(np.unique(R_j[v]).size), "days": int(days.size), "episodes": int(len({run_id[int(x)] for x in days})),
                    "p_hit_pct": {f"{k}R": round(100 * float(d["h"][i, v].mean()), 2) for i, k in enumerate(A.KS)},
                    "mean_mfe_r": round(float(np.mean(d["mfe"][v])), 3), "median_risk_pct": round(float(np.median(d["risk"][v])), 3),
                    "stopped_within_3_pct": round(100 * float(d["st3"][v].mean()), 2), "ambiguous_pct": round(100 * float(d["amb"][v].mean()), 3), "stale_marks": int(d["stale"][v].sum()),
                    "mean_cost_r": round(float(np.mean(d["cost"][v])), 4),
                    "gross_mean_r": {x: round(float(np.mean(d[f"g_{x}"][v])), 4) for x in A.EXITS}, "net_mean_r": {x: round(float(np.mean(d[f"n_{x}"][v])), 4) for x in A.EXITS}})
        if not with_excess: return out
        dm = {k: day_means(sel, c, k)[0] for k in [f"n_{x}" for x in A.EXITS]}
        dlist = [int(x) for x in days]
        raw = [dm[f"n_{PRIMARY_EXIT}"][x] for x in dlist]
        out["day_net_mean_r_primary_exit"] = A.boot(raw)
        out["day_weighted_net_mean_r"] = {x: round(float(np.nanmean([dm[f"n_{x}"][t] for t in dlist])), 4) for x in A.EXITS}
        out["excess"] = {}
        for x in EXCESS_EXITS:
            ex = [dm[f"n_{x}"][t] - BASE_DAY[c][f"n_{x}"][t] for t in dlist]
            out["excess"][x] = A.boot(ex)
        dmg = day_means(sel, c, f"g_{PRIMARY_EXIT}")[0]      # before cost: separates a real price edge from the cost-in-R channel (wide stops pay less cost in R)
        out["excess_gross_primary_exit"] = A.boot([dmg[t] - BASE_DAY[c][f"g_{PRIMARY_EXIT}"][t] for t in dlist])
        out["excess_mean_all_exits"] ={x: round(float(np.nanmean([dm[f"n_{x}"][t] - BASE_DAY[c][f"n_{x}"][t] for t in dlist])), 4) for x in A.EXITS}
        ex = {t: dm[f"n_{PRIMARY_EXIT}"][t] - BASE_DAY[c][f"n_{PRIMARY_EXIT}"][t] for t in dlist}
        out["excess_early"] = A.boot([ex[t] for t in dlist if t < cut_t]) or {"mean": round(float(np.mean([ex[t] for t in dlist if t < cut_t])), 4) if any(t < cut_t for t in dlist) else None, "days": sum(t < cut_t for t in dlist), "note": "fewer than 20 days"}
        out["excess_late"] = A.boot([ex[t] for t in dlist if t >= cut_t]) or {"mean": round(float(np.mean([ex[t] for t in dlist if t >= cut_t])), 4) if any(t >= cut_t for t in dlist) else None, "days": sum(t >= cut_t for t in dlist), "note": "fewer than 20 days"}
        late_raw = [dm[f"n_{PRIMARY_EXIT}"][t] for t in dlist if t >= cut_t]
        out["net_late"] = A.boot(late_raw) or {"mean": round(float(np.mean(late_raw)), 4) if late_raw else None, "days": len(late_raw), "note": "fewer than 20 days"}
        out["tested"] = bool(out["excess"][PRIMARY_EXIT] is not None and v.size >= MIN_TRADES)
        out["null_gross_mean_r_primary_exit"] = null_for(c[1])["gross_mean_r"][PRIMARY_EXIT]
        # placebo: the same stocks, outcomes of the trade that started 60 sessions BEFORE the signal, against that day's BASE
        ps = idx2[R_t[sel] - PLACEBO_SHIFT, R_j[sel]]; ps = ps[ps >= 0]
        pv = ps[d["valid"][ps]]
        if pv.size:
            pm, _ = day_means(ps, c, f"n_{PRIMARY_EXIT}"); pdays = np.unique(R_t[pv])
            out["placebo_excess"] = A.boot([pm[t] - BASE_DAY[c][f"n_{PRIMARY_EXIT}"][t] for t in pdays]) or {"mean": round(float(np.nanmean([pm[t] - BASE_DAY[c][f"n_{PRIMARY_EXIT}"][t] for t in pdays])), 4), "note": "fewer than 20 days"}
        return out
    rows = []; SEL = {}
    def add(group, rid_, label, sel, c, primary, select):
        SEL[rid_] = (np.asarray(sel, np.int64), c)
        r = {"id": rid_, "group": group, "label": label, "primary_family": primary, "select": select, **stats(sel, c, primary)}
        rows.append(r); return r
    # A. BASE
    base = {f"{en}|{sk}": stats(np.where(in_win)[0], (en, sk), with_excess=False) for en, sk in COMBOS}
    for c in COMBOS:   # day-weighted base (so cells can be compared on the same weighting)
        base[f"{c[0]}|{c[1]}"]["day_weighted_net_mean_r"] = {x: round(float(np.nanmean([BASE_DAY[c][f"n_{x}"][t] for t in win_days])), 4) for x in A.EXITS}
        base[f"{c[0]}|{c[1]}"]["day_net_mean_r_primary_exit"] = A.boot([BASE_DAY[c][f"n_{PRIMARY_EXIT}"][t] for t in win_days])
    # B. type x state
    for a, tn in enumerate(A.TYPES):
        for b, sn in enumerate(A.STATES):
            sel = np.where((TY == a) & (ST == b))[0]
            for sk in ("LOW3", "ADR1"): add("B", f"B|{tn}|{sn}|{sk}", f"{tn} in a {sn} market", sel, ("NEXT_OPEN", sk), sk == "LOW3", {"kind": "cell", "type": tn, "state": sn})
    # C. rule sets
    for s in SETS:
        sel = np.array(sig_rows[s], np.int64)
        add("C", f"C|{s}|own:{OWN_STOP[s]}", f"{s}, own stop ({OWN_STOP[s]})", sel, ("NEXT_OPEN", OWN_STOP[s]), True, {"kind": "set", "set": s, "entry": "NEXT_OPEN"})
        add("C", f"C|{s}|ADR1", f"{s}, ADR1 stop", sel, ("NEXT_OPEN", "ADR1"), False, {"kind": "set", "set": s, "entry": "NEXT_OPEN"})
    add("C", "C|A_CORE|STRONG_START|MID", "A_CORE, strong-start entry (close of t+1), stop at the signal day's midpoint", np.array(ss_rows, np.int64), ("STRONG_START", "MID"), True, {"kind": "set", "set": "A_CORE", "entry": "STRONG_START"})
    for nm, sel, words in (("STALK_TOP12", top_rows, "stalk list top 12 each evening"), ("STALK_FIRE", fire_rows, "stalk-listed names (top 12 in the previous 5 sessions) on the day they fire")):
        for sk in ("LOW3", "ADR1"): add("C", f"C|{nm}|{sk}", f"{words}, {sk} stop", np.array(sel, np.int64), ("NEXT_OPEN", sk), sk == "LOW3", {"kind": nm.lower()})
    # D. traits
    for uni in D_UNIVERSES:
        umask = in_win if uni == "ALL" else (TY == A.TYPES.index(uni))
        for k, edges in TRAIT_BINS.items():
            x = TR[k]; fin = np.isfinite(x); bb = np.digitize(x, edges[1:-1])
            for i in range(len(edges) - 1):
                sel = np.where(umask & fin & (bb == i))[0]
                lo_, hi_ = edges[i], edges[i + 1]
                for sk in ("LOW3", "ADR1"):
                    add("D", f"D|{uni}|{k}|{lo_:g}..{hi_:g}|{sk}", f"{TRAIT_WORDS[k]} in [{lo_:g}, {hi_:g}){'' if i not in (0, len(edges) - 2) else ' (open-ended)'}, {uni}", sel, ("NEXT_OPEN", sk), sk == "LOW3",
                        {"kind": "trait", "universe": uni, "trait": k, "lo": lo_, "hi": hi_, "bin": i, "first": i == 0, "last": i == len(edges) - 2})
    # E. BH on the primary family; pass rule v1 (kept for the record) and v2 tiers (round 2, fixed before the re-run)
    fam = [r for r in rows if r["primary_family"] and r.get("tested")]
    q = A.bh([r["excess"][PRIMARY_EXIT]["p"] for r in fam])
    for r, qq in zip(fam, q): r["q"] = round(float(qq), 4)
    for r in rows:
        if not (r["primary_family"] and r.get("tested")):
            why = ["not in the primary family" if not r["primary_family"] else f"not tested (needs {MIN_TRADES}+ trades on 20+ days)"]
            r["pass_v1"] = {"passes": False, "lacks": why}; r["tier"] = "NONE"; r["lacks_v2"] = why; continue
        ex = r["excess"][PRIMARY_EXIT]; late = r["excess_late"].get("mean"); own = r["day_net_mean_r_primary_exit"]; nl_ = r["net_late"]
        c1 = {"net mean R above the null": own["mean"] > r["null_gross_mean_r_primary_exit"], "excess range clear of zero": ex["lo"] > 0, "q <= 0.10": r["q"] <= 0.10, "late 40% not negative": late is not None and late >= 0}
        r["pass_v1"] = {"passes": all(c1.values()), "lacks": [k for k, v in c1.items() if not v], "conditions": c1}
        c2 = {"own net R range above zero": own["lo"] > 0, "excess range above zero": ex["lo"] > 0, "q <= 0.10": r["q"] <= 0.10,
              "20+ late days and late own net R not negative": nl_.get("days", 0) >= 20 and nl_.get("mean") is not None and nl_["mean"] >= 0, "8+ market-state episodes": r["episodes"] >= 8}
        r["conditions_v2"] = c2; r["lacks_v2"] = [k for k, v in c2.items() if not v]
        r["tier"] = "EDGE" if all(c2.values()) else "LEAD" if (c2["excess range above zero"] and c2["q <= 0.10"]) else "NONE"
    passing_v1 = [r["id"] for r in rows if r["pass_v1"]["passes"]]
    edge = [r for r in rows if r["tier"] == "EDGE"]; lead = [r for r in rows if r["tier"] == "LEAD"]
    near = sorted([r for r in fam if r["tier"] != "EDGE"], key=lambda r: (len(r["lacks_v2"]), r["q"]))[:3]
    # ------------------------------------------------------------------ C. robustness, EDGE and LEAD rows only (at most 15, largest excess)
    rob_ids = [r["id"] for r in sorted(edge + lead, key=lambda r: -r["excess"][PRIMARY_EXIT]["mean"])][:15]
    def mean_or_boot(xs):
        xs = [x for x in xs if np.isfinite(x)]
        return A.boot(xs) or ({"mean": round(float(np.mean(xs)), 4), "days": len(xs), "note": "fewer than 20 days"} if xs else None)
    def robust(rid_):
        sel, c = SEL[rid_]; d = C[c]; sel = sel[R_t[sel] >= T_FIRST]; v = sel[d["valid"][sel]]; out = {}
        # C1 horizon 80 vs 40 on the same trades (signals t <= T-82)
        v80 = v[R_t[v] <= T - 82]; H80 = {}
        for hz in (40, 80):
            g = {x: [] for x in ("TRAIL_LOW5", "TRAIL_EMA10", "HALF3_TRAIL")}; hits = []; mfe = []; alive = []; cst = []; tt_ = []
            for t in np.unique(R_t[v80]):
                ix = v80[R_t[v80] == t]
                sim = A.simulate(P, R_j[ix], t + 1, d["entry"][ix], d["stop"][ix], fill="open" if c[0] == "NEXT_OPEN" else "close", horizon=hz, ks=(2, 3, 5, 8, 10), exits=tuple(g))
                for x in g: g[x].append(sim["gross"][x])
                hits.append(sim["hit"]); mfe.append(sim["mfe"]); alive.append(~sim["stopped"]); cst.append(d["cost"][ix]); tt_.append(np.full(ix.size, t))
            if not hits: H80[str(hz)] = None; continue
            hits = np.concatenate(hits, axis=1); mfe = np.concatenate(mfe); cst = np.concatenate(cst); tt_ = np.concatenate(tt_)
            net = {x: np.concatenate(g[x]) - cst for x in g}
            day = lambda arr: [float(arr[tt_ == t].mean()) for t in np.unique(tt_)]
            H80[str(hz)] = {"trades": int(mfe.size), "signal_days": int(np.unique(tt_).size), "net_mean_r_per_trade": {x: round(float(net[x].mean()), 4) for x in net},
                            "net_mean_r_per_day": {x: mean_or_boot(day(net[x])) for x in net},
                            "p_hit_pct": {f"{k}R": round(100 * float(hits[i].mean()), 2) for i, k in enumerate((2, 3, 5, 8, 10))},
                            "mfe_r_quantiles": {q_: round(float(np.percentile(mfe, q_)), 2) for q_ in (50, 90, 99)}, "not_stopped_by_horizon_pct": round(100 * float(np.concatenate(alive).mean()), 2)}
        out["horizon"] = {"signals_t_max": "T-82", "last_signal": str(P.dates[T - 82]), "signal_days_available": sum(1 for t in win_days if t <= T - 82), **H80}
        # C2 cost 0.20% / 0.60% (own net and excess, day-weighted)
        dg = day_means(sel, c, f"g_{PRIMARY_EXIT}")[0]; dc = day_means(sel, c, "cost")[0]; days = [int(t) for t in np.unique(R_t[v])]
        out["cost"] = {}
        for cp in (0.20, 0.40, 0.60):
            k = cp / 0.40
            out["cost"][f"{cp:.2f}%"] = {"own_net_r": mean_or_boot([dg[t] - k * dc[t] for t in days]),
                                         "excess": mean_or_boot([(dg[t] - k * dc[t]) - (BASE_DAY[c][f"g_{PRIMARY_EXIT}"][t] - k * BASE_DAY[c]["cost"][t]) for t in days])}
        # C3 by market state and by episode
        dn = day_means(sel, c, f"n_{PRIMARY_EXIT}")[0]; ex = {t: dn[t] - BASE_DAY[c][f"n_{PRIMARY_EXIT}"][t] for t in days}
        out["by_state"] = {s_: {"days": sum(1 for t in days if state_of[t] == s_), "excess": mean_or_boot([ex[t] for t in days if state_of[t] == s_]), "own_net_r": mean_or_boot([dn[t] for t in days if state_of[t] == s_])} for s_ in A.STATES}
        eps = {}
        for t in days: eps.setdefault(run_id[t], []).append(ex[t])
        best = max(eps, key=lambda k_: sum(eps[k_]))
        rest = [ex[t] for t in days if run_id[t] != best]
        out["by_episode"] = {"episodes": len(eps), "share_with_positive_excess_pct": round(100 * sum(1 for v_ in eps.values() if np.mean(v_) > 0) / len(eps), 1),
                             "best_episode": {"state": state_of[next(t for t in days if run_id[t] == best)], "days": len(eps[best]), "mean_excess": round(float(np.mean(eps[best])), 4)},
                             "excess_without_best_episode": mean_or_boot(rest), "rule": "best episode = the one whose days add the most excess (sum over its days); excess is day-weighted"}
        # C4 all six exits on the same trades
        dmx = {x: day_means(sel, c, f"n_{x}")[0] for x in A.EXITS}
        dw = {x: round(float(np.nanmean([dmx[x][t] for t in days])), 4) for x in A.EXITS}
        out["exits"] = {"net_mean_r_per_trade": {x: round(float(np.mean(d[f"n_{x}"][v])), 4) for x in A.EXITS}, "net_mean_r_per_day": dw, "best_exit_per_day_weighting": max(dw, key=dw.get),
                        "note": "descriptive only; the primary measure stays HALF3_TRAIL"}
        # C5 concentration of gross R (HALF3_TRAIL)
        g = d[f"g_{PRIMARY_EXIT}"][v]; n5 = max(1, int(np.ceil(0.05 * g.size))); top = np.sort(g)[::-1][:n5]
        sj = {}
        for j_, x_ in zip(R_j[v], g): sj[j_] = sj.get(j_, 0.0) + x_
        top5 = sorted(sj, key=sj.get, reverse=True)[:5]; keep = ~np.isin(R_j[v], top5); nt = d[f"n_{PRIMARY_EXIT}"][v]
        out["concentration"] = {"total_gross_r": round(float(g.sum()), 2), "top_5pct_trades": n5, "top_5pct_trades_gross_r": round(float(top.sum()), 2),
                                "top_5pct_share_of_total": round(float(top.sum() / g.sum()), 3) if g.sum() > 0 else None,
                                "top_5_stocks": [P.syms[j_] for j_ in top5], "top_5_stocks_gross_r": round(float(sum(sj[j_] for j_ in top5)), 2),
                                "top_5_stocks_share_of_total": round(float(sum(sj[j_] for j_ in top5) / g.sum()), 3) if g.sum() > 0 else None,
                                "net_mean_r_per_trade_without_top_5_stocks": round(float(nt[keep].mean()), 4) if keep.any() else None,
                                "net_mean_r_per_day_without_top_5_stocks": mean_or_boot([float(nt[keep & (R_t[v] == t)].mean()) for t in days if (keep & (R_t[v] == t)).any()]),
                                "note": "shares are of the row's total gross R; when that total is not positive the share is undefined (null)"}
        # C6 the same selection with ADR1 and ADR15 stops
        out["stops"] = {}
        if c[0] == "NEXT_OPEN":
            for sk in ("ADR1", "ADR15"):
                st_ = stats(sel, ("NEXT_OPEN", sk))
                out["stops"][sk] = {k_: st_.get(k_) for k_ in ("n", "days", "median_risk_pct", "p_hit_pct", "day_net_mean_r_primary_exit", "excess")}
                if st_.get("excess"): out["stops"][sk]["excess"] = st_["excess"][PRIMARY_EXIT]
        else: out["stops"]["note"] = "strong-start entry: no ADR combination was built for close entries"
        return out
    robustness = {rid_: robust(rid_) for rid_ in rob_ids}
    fl_names = [{"sym": k, "days": v} for k, v in sorted(fl_seen.items())]
    rem = [(P.syms[j], FS[P.syms[j]]) for j in np.where(ever_liq)[0] if not FS[P.syms[j]]["clause"]]
    rem.sort(key=lambda x: -max(x[1]["corr"] if x[1]["corr"] is not None else -1, x[1]["lag_corr"] if x[1]["lag_corr"] is not None else -1))
    margin = [{"sym": s_, **v_} for s_, v_ in rem[:40]]
    near_line = sorted([{"sym": s_, **FS[s_], "liquid_stock_days_in_window": int(liq_days[j_])} for j_, s_ in enumerate(P.syms) if not FS[s_]["clause"] and FS[s_]["corr"] is not None and 0.85 <= FS[s_]["corr"] < A.CORR_MIN], key=lambda x: -x["corr"])
    clause_c = sorted([{"sym": s_, **FS[s_], "liquid_stock_days_in_window": int(liq_days[j_])} for j_, s_ in enumerate(P.syms) if FS[s_]["clause"].startswith("c")], key=lambda x: -x["corr"])
    print("margin (remaining liquid symbols closest to a seed fund):"); [print("  ", x["sym"], x["corr"], x["partner"], x["lag_corr"], x["median_range_pct"]) for x in margin]
    # ------------------------------------------------------------------ before / after the fund-symbol fix
    prev = json.loads((DATA / "asym_map.json").read_text(encoding="utf-8")) if (DATA / "asym_map.json").exists() else None
    if prev and "before_fund_symbol_fix" in prev["_meta"]: before = prev["_meta"]["before_fund_symbol_fix"]
    elif prev: before = {"base": {k: {"n": b["n"], "p_hit_pct": b["p_hit_pct"], "net_mean_r": b["net_mean_r"], "gross_mean_r": b["gross_mean_r"], "median_risk_pct": b["median_risk_pct"]} for k, b in prev["base"].items()},
                         "passing_rows_v1": prev["_meta"]["passing_rows"], "rows_tested": prev["_meta"]["rows_tested_in_bh_family"]}
    else: before = None
    if prev and "before_round3_fund_screen" in prev["_meta"]: before3 = prev["_meta"]["before_round3_fund_screen"]
    elif prev:
        pr = {r["id"]: r for r in prev["rows"]}; e_ = pr.get("D|IN_MOTION|ret5_pct|20..999|LOW3", {})
        before3 = {"base": {k: {"n": b["n"], "p_hit_pct": b["p_hit_pct"], "net_mean_r": b["net_mean_r"], "day_weighted_net_mean_r": b.get("day_weighted_net_mean_r")} for k, b in prev["base"].items()},
                   "tiers": prev["_meta"].get("tiers"), "edge_rows": prev["_meta"].get("edge_rows"),
                   "edge_row": {k: e_.get(k) for k in ("n", "stocks", "days", "episodes", "net_mean_r", "day_net_mean_r_primary_exit", "excess", "q", "tier")}}
    else: before3 = None
    amb = {f"{en}|{sk}": base[f"{en}|{sk}"]["ambiguous_pct"] for en, sk in COMBOS}
    excl = {f"{en}|{sk}": base[f"{en}|{sk}"]["excluded"] | {"widened_to_floor": base[f"{en}|{sk}"]["widened_to_floor"], "open_at_or_under_stop": base[f"{en}|{sk}"]["open_at_or_under_stop"], "stale_marks": base[f"{en}|{sk}"].get("stale_marks")} for en, sk in COMBOS}
    meta = {
        "built_by": "tools/research/asym_map.py", "core": "web/tools/asym_core.py (rules in its header; tests in web/tools/test_asym_core.py)", "generated_on_session": str(P.dates[-1]),
        "window": {"first_signal": str(P.dates[T_FIRST]), "last_signal": str(P.dates[T_LAST]), "signal_days": len(win_days), "first_entry": str(P.dates[T_FIRST + 1]), "last_outcome_session": str(P.dates[T_LAST + 41]),
                   "sessions_in_store": T, "store_first": str(P.dates[0]), "store_last": str(P.dates[-1]), "days_not_scored": [d for d in skipped_days if d >= str(P.dates[T_FIRST])],
                   "rule": "signal sessions t = 126 .. T-42 so every trade has 40 sessions after its entry and every exit rule sees the same trades",
                   "early_late_split": f"early = signal days before {P.dates[cut_t]} (first 60% of {len(win_days)} signal days), late = from it (last 40%)"},
        "market_state_episodes": {"count": len(episodes_list), "by_state": {s: sum(1 for e_ in episodes_list if e_[0] == s) for s in A.STATES}, "runs_in_order": [f"{n_} {s}" for s, n_ in episodes_list],
                                  "signal_days_by_state": {s: sum(1 for t in win_days if state_of[t] == s) for s in A.STATES}},
        "universe": {"rule": "score_day's liquid mask (20-session median turnover >= Rs 5 Cr, 15+ prints in 20 sessions, prints at t and t-62) minus fund-like instruments (median daily range under 0.4% over the trailing 250 sessions, as-of t: web/tools/regime.py's rule). Added after the first run showed cash ETFs (LIQUIDBEES etc., normal day 0.001-0.3%) where 0.40% cost = up to 400R. Index ETFs stay in (no ETF list in the cloud copy).",
                     "fund_like_excluded_per_day_median": float(np.median([fund_excl[t] for t in win_days])), "fund_like_excluded_stock_days_in_window": int(sum(fund_excl[t] for t in win_days)),
                     "fund_symbol_rule": ("round 3 (data-driven): a symbol is a fund if (a) its 250-session median daily range is under 0.4% as-of the evening (the per-day rule above), OR (b) it is on asym_core.FUND_SEED "
                                          "(exact tickers, no substring matching), OR (c) it is not on the seed, its median 20-session turnover over the store is under Rs 100 crore, its median daily range under 3.0%, and its daily return correlates 0.93+ with any seed fund (120+ shared sessions) "
                                          "or 0.80+ at a one-session lag either way, OR (d) with the same turnover and range guards, its daily return correlates 0.90+ with the equal-weight average of the 15 non-excluded ever-liquid stocks most correlated with it. (c) is computed ONCE over the whole store: an instrument-type label, not a trading signal; it uses data after the signal dates (listed under limits). "
                                          "ASK LOCAL: replace all of this with the real NSE ETF list (NSE_ETF_list.csv)."),
                     "fund_symbol_excluded_stock_days_in_window": int(sum(fsym_excl[t] for t in win_days)),
                     "fund_symbol_excluded": sorted([{"sym": k, "part": A.fund_symbol(k), "liquid_stock_days_in_window": v} for k, v in fsym_seen.items()], key=lambda x: (x["part"], x["sym"])),
                     "fund_symbol_lists": {"pattern": [], "rule_list": sorted(s_ for s_, v_ in FS.items() if v_["clause"]), "hand_list": [],
                                           "note": "rule_list = the FINAL exact list of clause (b) and (c) funds in the store (exact tickers); clause (a) is the per-day range rule"},
                     "fund_screen": {s_: v_ for s_, v_ in sorted(FS.items()) if v_["clause"]},
                     "fund_counts_by_clause": {"b seed (in the store)": sum(1 for v_ in FS.values() if v_["clause"] == "b seed"), "c corr": sum(1 for v_ in FS.values() if v_["clause"] == "c corr"), "d basket": sum(1 for v_ in FS.values() if v_["clause"] == "d basket"),
                                               "c lagged corr": sum(1 for v_ in FS.values() if v_["clause"] == "c lagged corr"), "a range (names ever caught in the window, not on (b)/(c))": len(fl_names)},
                     "fund_like_names_in_window": fl_names,
                     "margin_top40_remaining": margin,
                     "jetfreight": FS.get("JETFREIGHT"), "infy": FS.get("INFY"), "elmdiv": dict(FS.get("ELMDIV") or {}, note="unsure; under 120 shared sessions; left in the universe"),
                     "clause_c_history": "Clause (c) was first set at correlation 0.90 with no turnover guard. That wrongly caught INFY (an operating company: 0.9076 with AXISTECETF, median range 1.96%). On that evidence, and before any result on the new screen was seen, the orchestrator changed it to 0.93 plus the turnover guard (median 20-session turnover over the store under Rs 100 crore a day).",
                     "seed_added_round3": A.SEED_ADDED_R3,
                     "clause_d_history": "Clause (d), the basket test, was added after the second audit found MODEFENCE (a Nifty India Defence fund, 309 liquid stock-days) still in the universe: no defence fund was in the seed, so clause (c) could not see it. MODEFENCE, GROWWDEFNC and GROWWPOWER were added to the seed by name at the same time.",
                     "clause_d_caught": sorted([{"sym": s_, **FS[s_], "liquid_stock_days_in_window": int(liq_days[j_])} for j_, s_ in enumerate(P.syms) if FS[s_]["clause"] == "d basket"], key=lambda x: -x["basket_corr"]),
                     "basket_margin_top30_remaining_liquid": sorted([{"sym": s_, **FS[s_]} for s_ in P.syms if not FS[s_]["clause"] and FS[s_]["ever_liquid"] and FS[s_]["basket_corr"] is not None], key=lambda x: -x["basket_corr"])[:30],
                     "clause_c_caught": clause_c,
                     "near_line_085_to_093": near_line,
                     "excluded_symbols_total": sum(1 for v_ in FS.values() if v_["clause"]),
                     "excluded_symbols_md5": hashlib.md5("\n".join(sorted(s_ for s_, v_ in FS.items() if v_["clause"])).encode()).hexdigest(),
                     "final_list_key": "_meta.universe.fund_symbol_lists.rule_list (exact tickers, clauses b and c; clause a is per-day)"},
        "horizon_sessions": A.HORIZON, "exits": list(A.EXITS), "ks": list(A.KS), "cost": "0.40% of the entry price round trip, in R = 0.004 * entry / risk",
        "stops": {"ADR1": "entry x (1 - normal day)", "ADR15": "entry x (1 - 1.5 normal days)", "LOW3": "lowest low of t-2..t", "DAYLOW": "low of t", "MID": "midpoint of t (ignition sets' own stop)",
                  "CL15": "signal close x (1 - 1.5 normal days) (ENGINE_B's own stop)", "LOW5P": "lowest low of t-5..t-1 (AVWAP sets' own stop)",
                  "bounds": "every stop: risk under 0.5 normal days widened to 0.5 (includes an open at or under a structure stop); risk over 2.5 normal days = too wide, excluded"},
        "primary_measure": f"net mean R under {PRIMARY_EXIT}, stop LOW3 (rule sets: their own stop; strong start: MID)", "rows_tested_in_bh_family": len(fam),
        "rows_total": len(rows), "min_to_test": f"{MIN_TRADES}+ trades and 20+ signal days (two bootstrap blocks)",
        "statistics": "excess = per-day mean over the row's signal days of (row's mean R that day - BASE mean R that day, same entry, same stop, same exit, net of cost); 90% range from a 10-session block bootstrap over those days (2,000 draws, numpy default_rng seed 11); p one-sided for excess > 0 from the re-centred bootstrap; BH across the primary family. Trade-weighted means (gross_mean_r, net_mean_r) are also given; P(+kR) is trade-weighted.",
        "pass_rule_v1": PASS_RULE, "passing_rows_v1": passing_v1,
        "pass_rule_v2": PASS_RULE_V2, "tiers": {"EDGE": len(edge), "LEAD": len(lead), "NONE": len(rows) - len(edge) - len(lead), "NONE_among_tested": len(fam) - len(edge) - len(lead)},
        "edge_rows": [r["id"] for r in edge], "lead_rows": [r["id"] for r in lead],
        "nearest_misses_v2": [{"id": r["id"], "tier": r["tier"], "lacks": r["lacks_v2"], "q": r["q"], "excess": r["excess"][PRIMARY_EXIT], "own_net": r["day_net_mean_r_primary_exit"], "net_late": r["net_late"], "episodes": r["episodes"]} for r in near],
        "robustness_rows": rob_ids, "robustness_rule": "EDGE and LEAD rows under v2; if more than 15, the 15 with the largest primary excess",
        "before_fund_symbol_fix": before, "before_round3_fund_screen": before3,
        "null": {"model": null_meta, "ADR1": NULL["ADR1"], "LOW3": NULL["LOW3"], "note": "measured on synthetic driftless bars through the same code (tools/research/asym_null.py); used as the zero line for net expectancy"},
        "ambiguity_pct_by_combo": amb, "exclusions_by_combo_in_base": excl, "own_stop_check": {s: f"{b} of {a} signals' own stops equal the core stop formula" for s, (a, b) in own_check.items()},
        "signals_after_lockout": {s: len(v) for s, v in sig_rows.items()} | {"A_CORE_strong_start_entered": len(ss_rows), "STALK_TOP12": len(top_rows), "STALK_FIRE": len(fire_rows)},
        "look_ahead": {"selection_and_labels_at_or_before_t": "score_day(t) (liquidity, normal day, strength, below-high, gate, stalk score), stock_types(t), traits(t), engine_rules.day_signals(t, using score_day(t-1) for the ignition types), structure stops from bars <= t, the market state at t, the stalk list of t-5..t-1",
                       "decided_at_the_fill": "ADR stops, the floor and the too-wide exclusion use the entry price (the next open, or the strong-start close); the strong-start condition uses the bar of t+1 up to its close, which is the entry moment",
                       "outcomes_from_the_entry": "every bar from the entry session on (the entry bar from the fill for open entries; not at all for close entries)",
                       "soft_leak": "'not fillable' uses the entry session's full bar (high == low all day), which a trader at the open cannot know; counts are in exclusions",
                       "placebo": f"outcomes of the same stocks' trades that started {PLACEBO_SHIFT} sessions BEFORE the signal (signal-day selection, past outcomes); a label built only from the last few days should show about zero; labels built from 63-session strength or the 120-session high select on that past window by construction"},
        "limits": ["one 40-session horizon", "daily bars cannot order events inside a bar: stop assumed first when a bar holds both (rate above)", "theme map is tonight's (applied to the past)", "the fund screen's correlation clause (c) is computed over the whole store (an instrument-type label that uses data after the signal dates)", "the fund screen is a heuristic: it excludes INFY (a company, 0.908 with an IT fund) and may miss funds with short histories (ELMDIV); ASK LOCAL: the NSE ETF list", "no catalyst data",
                   "survivorship: a name that stops printing is marked at its last print (stale_marks), names delisted before the store are absent", "one store of 476 sessions; market-state episodes are few (above)",
                   "stops credited exactly at the stop price (no slippage beyond the 0.40% cost); the null shows the residual effect of this is about +0.01R",
                   "BASE is every liquid stock that morning (the matched control), not a stock matched on type or volatility; R units remove most of the volatility difference"],
        "runtime_seconds": None}
    out = {"_meta": meta, "base": base, "rows": rows, "robustness": robustness}
    meta["runtime_seconds"] = round(time.time() - t_start, 1)
    (DATA / "asym_map.json").write_text(json.dumps(out, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    # ------------------------------------------------------------------ console summary
    print(f"window {meta['window']['first_signal']} -> {meta['window']['last_signal']} ({len(win_days)} signal days); episodes {len(episodes_list)}; runtime {meta['runtime_seconds']}s (load {t_load:.0f}s, outcome tables {t_sim:.0f}s)")
    for k in ("NEXT_OPEN|ADR1", "NEXT_OPEN|LOW3", "STRONG_START|MID", "NEXT_OPEN|MID"):
        b = base[k]; print(f"BASE {k:17} n {b['n']} P {b['p_hit_pct']} risk {b['median_risk_pct']}% st3 {b['stopped_within_3_pct']}% net {b['net_mean_r']} amb {b['ambiguous_pct']}%")
    pf = lambda x: "n/a" if not x else f"{x['mean']:+.3f} [{x['lo']:+.3f},{x['hi']:+.3f}]"
    for r in rows:
        if r["group"] in ("B", "C") and r.get("n"):
            print(f"{r['id']:34} n {r['n']:6} d {r.get('days', 0):3} ep {r.get('episodes', 0):2} P3 {r['p_hit_pct']['3R']:5.1f} P5 {r['p_hit_pct']['5R']:5.1f} net {r['day_net_mean_r_primary_exit']['mean'] if r.get('day_net_mean_r_primary_exit') else float('nan'):+.3f} ex {pf(r['excess'][PRIMARY_EXIT])} q {r.get('q', '-')} tier {r['tier']} pl {pf(r.get('placebo_excess')) if r.get('placebo_excess') and 'lo' in r['placebo_excess'] else r.get('placebo_excess')}")
    print("PASSING v1:", passing_v1 or "none"); print("tested primary rows:", len(fam))
    print("EDGE:", [r["id"] for r in edge]); print("LEAD:", [r["id"] for r in lead])
    for r in near: print("NEAR v2", r["id"], r["tier"], r["lacks_v2"], r["q"])


if __name__ == "__main__":
    main()
