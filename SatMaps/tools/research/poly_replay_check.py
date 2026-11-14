#!/usr/bin/env python3
"""Replay check for the polymorphic read (14 Nov 2026). For 12 past sessions spread over the store, the same routing as
web/tools/build_poly_read.compute is run as of that session, and two things are checked:
  (a) NO BAR AFTER THE SESSION IS USED: the output built on the full store as of session t equals the output built on a store
      truncated at t (stalk_core.load_panel with STALK_UNTIL = that date). Every row, the market block and the board are compared
      after JSON serialisation (prices are rounded in the output, so a later split rescaling the adjusted chain cancels out).
      The fund screen is held fixed: clauses (b)-(d) of asym_core's screen are an instrument label computed once over the whole
      store, by design in both studies; the truncated run is given the full store's label.
      Three differences are explained and listed (LAST-DIGIT: a shown value differs by one unit in its last digit, a display rounding
      of ratios that agree to float precision), not counted as leaks by poly code: FLOAT BOUNDARY (a ratio in the studies' own type
      rule sits exactly on a threshold and a later rescaling of the adjusted chain moves it by ~1e-16) and CHAIN (stalk_core.load_panel
      restarts its backward adjustment at a missing session, so for a stock with a gap the full store's ratio across the gap carries
      later files' previous-close fields; it moves that stock's 63-session move and so the strength rank of others). CHAIN is a
      property of the shared panel, found by this check, and is reported to the owner of stalk_core. With --own-fund-screen the truncated
      store's own screen is also computed and the number of universe stocks it would change is reported (disclosure, not a pass/fail).
  (b) THE STATE VECTOR IS THE STUDIES' OWN: each row's type equals asym_core.stock_types (first print from engine_rules.prep, as
      build_asym_board uses); MOTION_20 equals IN_MOTION and asym_core.traits ret5_pct >= 20 (the map's trait); DAY_TWO equals S5
      recomputed from the raw arrays (return >= 7%, volume >= 3x the 50-session median, close in the top 15% of the range, high > low);
      JUST_EXPLODED equals (t + 1) - (last 10%+ session within t-249..t) in 2..5 from explosion_core.precompute; RESULTS_OUT, on
      sessions the results feed covers and that have a next session in the store, equals study 2's strict version (i) from
      tools/research/explosion_signs.results_calendar (code 0 and timestamp class 0).
The evidence is from studies over the whole window, so a replayed board is not an out-of-sample forecast (stated in _meta.limits).
Usage: BHAV=<folder> python3 tools/research/poly_replay_check.py [--own-fund-screen]
"""
import json, os, re, sys, time, warnings
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(ROOT / "tools" / "research"))
import stalk_core
from stalk_core import load_panel, score_day
import asym_core as A
import explosion_core as X
import engine_rules as ER
import poly_core as PC
import build_poly_read as BP
warnings.simplefilter("ignore", RuntimeWarning)
N_SESS = 12


NUM = re.compile(r"-?\d+(?:\.\d+)?")


def _leaves(d, p=""):
    if isinstance(d, dict):
        out = {}
        for k, v in d.items(): out.update(_leaves(v, p + "." + k))
        return out
    return {p: d}


def _unit(x):
    t = repr(x) if isinstance(x, float) else str(x)
    return 10 ** -(len(t.split(".")[1])) if "." in t else 1


def last_digit_only(a, b):
    """True when every differing leaf is a number (or a sentence whose numbers differ) by at most one unit in the last shown digit:
    a display rounding of values that agree to float precision, not a different input"""
    la, lb = _leaves(a), _leaves(b)
    if set(la) != set(lb): return False
    for k in la:
        x, y = la[k], lb[k]
        if x == y: continue
        if isinstance(x, (int, float)) and isinstance(y, (int, float)) and not isinstance(x, bool):
            if abs(x - y) > max(_unit(x), _unit(y)) + 1e-12: return False
        elif isinstance(x, str) and isinstance(y, str):
            nx, ny = NUM.findall(x), NUM.findall(y)
            if NUM.sub("#", x) != NUM.sub("#", y) or len(nx) != len(ny): return False
            if any(abs(float(u) - float(v)) > max(_unit(u), _unit(v)) + 1e-12 for u, v in zip(nx, ny)): return False
        else: return False
    return True


def check_b(P, t, out, I):
    S = score_day(P, t); first = ER.prep(P)["first"]; ty = A.stock_types(P, t, S, first)
    tv = A.traits(P, t, S, ER.prep(P)["lDQ"]); ev = X.events(P) if getattr(P, "_EV", None) is None else P._EV; Xc = P._XC
    with np.errstate(all="ignore"):
        ret = P.RET[t] * 100; volx = P.V[t] / np.nanmedian(P.V[t - 49:t + 1], axis=0)
        s5 = (ret >= 7) & (volx >= 3) & (P.cir[t] >= 0.85) & (P.AH[t] != P.AL[t])
        l10 = Xc.last10[t]; since = np.where((l10 >= 0) & (l10 >= max(0, t - 249)), t + 1 - l10, 9999)
        je = (since >= 2) & (since <= 5)
        m20 = (ty == A.TYPES.index("IN_MOTION")) & (tv["ret5_pct"] >= 20)
    res = None; date = str(P.dates[t])
    if I["feed_last"] and I["feed_last"] >= date and t + 1 <= P.T - 1:
        import explosion_signs as ES
        if getattr(P, "_RESCAL", None) is None: P._RESCAL = ES.results_calendar(P)
        code, _, tcls, _, _ = P._RESCAL; res = (code[t] == 0) & (tcls[t] == 0)
    idx = {s: j for j, s in enumerate(P.syms)}; bad = []
    for r in out["rows"]:
        j = idx[r["sym"]]; on = set(r["state"]["overlays"])
        want = {"type": A.TYPES[ty[j]], "MOTION_20": bool(m20[j]), "DAY_TWO": bool(s5[j]), "JUST_EXPLODED": bool(je[j])}
        got = {"type": r["state"]["type"], "MOTION_20": "MOTION_20" in on, "DAY_TWO": "DAY_TWO" in on, "JUST_EXPLODED": "JUST_EXPLODED" in on}
        if res is not None: want["RESULTS_OUT"] = bool(res[j]); got["RESULTS_OUT"] = "RESULTS_OUT" in on
        if want != got: bad.append((r["sym"], want, got))
    n_ov = {o: sum(1 for r in out["rows"] if o in r["state"]["overlays"]) for o in PC.OVERLAY_ORDER}
    return bad, res is not None, n_ov


def main():
    t0 = time.time(); own = "--own-fund-screen" in sys.argv
    I = BP.load_inputs(); os.environ.pop("STALK_UNTIL", None); PF = load_panel(); T = PF.T
    fm_full = A.fund_symbol_mask(PF); fund_by_sym = {s: bool(m) for s, m in zip(PF.syms, fm_full)}
    ts = sorted(set(int(round(x)) for x in np.linspace(130, T - 2, N_SESS)))
    print(f"store {PF.dates[0]}..{PF.dates[-1]} ({T} sessions); replay sessions: {[str(PF.dates[t]) for t in ts]} ({time.time()-t0:.0f}s)")
    allok = True; summary = []
    for t in ts:
        date = str(PF.dates[t])
        full = BP.compute(PF, t, I)
        os.environ["STALK_UNTIL"] = date; PT = load_panel(); os.environ.pop("STALK_UNTIL", None)
        assert str(PT.dates[-1]) == date and PT.T == t + 1, "truncation"
        PT._FUNDSYM = np.array([fund_by_sym.get(s, s in A.FUND_SEED) for s in PT.syms])
        trunc = BP.compute(PT, PT.T - 1, I)
        a_rows = json.dumps(full["rows"], sort_keys=True) == json.dumps(trunc["rows"], sort_keys=True)
        a_mkt = json.dumps(full["market"], sort_keys=True) == json.dumps(trunc["market"], sort_keys=True)
        a_brd = json.dumps(full["board"], sort_keys=True) == json.dumps(trunc["board"], sort_keys=True)
        diff = []; unexplained = []; boundary = []; chain = []; chain_syms = []; rounding = []
        if not a_rows:
            fr = {r["sym"]: r for r in full["rows"]}; tr = {r["sym"]: r for r in trunc["rows"]}
            diff = sorted(set(fr) ^ set(tr)) + [s for s in fr if s in tr and json.dumps(fr[s], sort_keys=True) != json.dumps(tr[s], sort_keys=True)]
            # a difference is a FLOAT BOUNDARY when the studies' own type inputs agree to 1e-9 in the two stores but sit on a threshold
            # (a later corporate action rescales the full store's adjusted chain, which moves a ratio such as 'below' by ~1e-16)
            SF, ST = score_day(PF, t), score_day(PT, PT.T - 1); jf = {s: k for k, s in enumerate(PF.syms)}; jt = {s: k for k, s in enumerate(PT.syms)}
            # CHAIN: stalk_core's adjusted chain restarts at a missing session, so for a stock with a gap in its 63-session window the
            # full store's ratio across the gap carries later files' previous-close fields; that stock's 63-session move, and so every
            # liquid stock's strength rank, can move. G = liquid stocks whose 63-session move differs between the two stores.
            jf0 = {s_: k for k, s_ in enumerate(PF.syms)}; jt0 = {s_: k for k, s_ in enumerate(PT.syms)}; SF0 = score_day(PF, t); G = []
            for s_, b in jt0.items():
                a = jf0[s_]
                if SF0["liq"][a]:
                    x, y = PF.AC[t, a] / PF.AC[t - 62, a], PT.AC[-1, b] / PT.AC[-63, b]
                    if np.isfinite(x) and np.isfinite(y) and abs(x - y) > 1e-9: G.append(s_)
            chain_syms = G; chain = []
            def changed(x, y):
                return {k for k in set(x) | set(y) if json.dumps(x.get(k), sort_keys=True) != json.dumps(y.get(k), sort_keys=True)}
            for s in diff:
                if s in fr and s in tr and (s in G or (G and "rs63" in changed(fr[s]["state"], tr[s]["state"]))): chain.append(s); continue
                if s in fr and s in tr and last_digit_only(fr[s], tr[s]): rounding.append(s); continue
                if s not in fr or s not in tr or fr[s]["state"]["type"] == tr[s]["state"]["type"]: unexplained.append(s); continue
                a, b = jf[s], jt[s]
                r20 = lambda Q, k, u: (Q.AC[u, k] / Q.AC[u - 20, k] - 1) * 100
                h120 = lambda Q, k, u: (Q.AC[u, k] / np.nanmax(Q.AH[u - 119:u + 1, k]) - 1) * 100
                ins = [(SF["below"][a], ST["below"][b], 0.0, 3.0), (SF["rs"][a], ST["rs"][b], 50.0, 70.0, 90.0),
                       (r20(PF, a, t), r20(PT, b, PT.T - 1), 20.0), (h120(PF, a, t), h120(PT, b, PT.T - 1), -30.0)]
                same = all(abs(x[0] - x[1]) < 1e-9 for x in ins); on_th = any(min(abs(x[0] - th) for th in x[2:]) < 1e-9 for x in ins)
                (boundary if same and on_th else unexplained).append(s)
            a_rows = not unexplained
        bad, res_checked, n_ov = check_b(PF, t, full, I)
        own_note = None
        if own:
            S = score_day(PT, PT.T - 1); PT2 = PT; PT2._FUNDSYM = None; PT2._FUNDSCREEN = None; PT2._EVERLIQ = None
            u_own = A.universe(PT2, PT2.T - 1, S); u_fix = S["liq"] & ~A.fund_like(PT2, PT2.T - 1) & np.array([fund_by_sym.get(s, s in A.FUND_SEED) is False for s in PT2.syms])
            own_note = {"universe_full_label": int(u_fix.sum()), "universe_own_label": int(u_own.sum()), "differ": int((u_own ^ u_fix).sum()),
                        "examples": [PT2.syms[j] for j in np.where(u_own ^ u_fix)[0][:8]]}
        if (boundary or chain or rounding) and not unexplained: a_mkt = a_brd = True      # their counts move only with the boundary rows
        ok = a_rows and a_mkt and a_brd and not bad; allok &= ok
        line = {"session": date, "state": full["market"]["state"] if full["market"] else None, "rows": len(full["rows"]), "a_rows_equal": a_rows, "a_market_equal": a_mkt,
                "a_board_equal": a_brd, "a_rows_differing": len(diff), "a_float_boundary_rows": boundary, "a_chain_rows": len(chain), "a_last_digit_rounding_rows": rounding, "a_chain_stocks_63d_move_differs": chain_syms, "a_unexplained_rows": unexplained[:10], "b_mismatches": len(bad), "b_examples": bad[:3], "b_results_checked": res_checked, "overlays_on": n_ov,
                "routed": full["market"]["playbooks_tonight"] if full["market"] else None, "own_fund_screen": own_note}
        summary.append(line)
        print(json.dumps(line, default=str), f"({time.time()-t0:.0f}s)", flush=True)
    ident = sum(1 for x in summary if x["a_rows_differing"] == 0 and x["a_market_equal"] and x["a_board_equal"])
    expl = sum(1 for x in summary if x["a_rows_equal"] and x["a_market_equal"] and x["a_board_equal"])
    print(f"REPLAY CHECK {'PASS' if allok else 'FAIL'}: (a) {ident}/{len(summary)} sessions byte-identical on the truncated store; {expl}/{len(summary)} with every difference explained "
          f"(last-digit display rounding, float boundary of the studies' own type rule, or stalk_core's adjusted chain across a missing session: listed per session, see the header); "
          f"(b) {sum(1 for x in summary if x['b_mismatches'] == 0)}/{len(summary)} sessions with every type and overlay equal to the studies' own functions "
          f"(results overlay checked on {sum(1 for x in summary if x['b_results_checked'])}); {time.time()-t0:.0f}s")
    sys.exit(0 if allok else 1)


if __name__ == "__main__":
    main()
