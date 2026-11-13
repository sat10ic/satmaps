#!/usr/bin/env python3
"""Forward paper ledger for the asymmetry leader lanes (round 2, 13 Nov 2026). The owner's spec makes frozen forward paper the only
judge. No real orders. Separate from paper_ledger.py (whose rows and rules are untouched).
Every evening every qualifying name in each lane is recorded (paper is free). `picked` marks the names the portfolio rule of
tools/research/asym_portfolio.py would have taken: walking the lane's list in rank order at the entry open, at most 2 new a day, at
most 8 picked positions open in the lane, no second position in a name held, skipping names not fillable or too wide. Equity, the 25%
cap and the 12% heat cap are NOT modelled here (no money); picked is set once the entry open is known (null while waiting).
Rows: waiting -> not fillable / too wide / open -> half sold -> closed. A finished row (closed, not fillable, too wide) is kept as first
written; it may gain the same-day BASE fields once, when they become known (40 sessions after the entry). Open rows are re-marked.
Usage: BHAV=<folder> python web/tools/paper_ledger_asym.py
"""
# ============================================================================================================== FROZEN 13 Nov 2026
# Lanes, entry, stop, exit and cost are FROZEN as of the 13 Nov 2026 close. Do not edit this block, or the asym_core functions and
# fund lists it relies on (fingerprint below), without starting a NEW ledger file.
LANES = {"LEADER_95": "63-session strength rank 95+ (all universe stocks)",
         "MOTION_20": "IN_MOTION type and a 5-session move of 20%+",
         "NEARHIGH_95": "NEAR_HIGH type and 63-session strength rank 95+"}
FIRST_SIGNAL = "2026-11-13"            # signals dated before this are not recorded
ENTRY = "next session's open"; STOP = "LOW3 with floor 0.5 / ceiling 2.5 normal days"; EXIT = "HALF3_TRAIL, 40-session limit"; COST_PCT = 0.40
PICKS_A_DAY, MAX_PICKED_OPEN = 2, 8
UNIVERSE_FINGERPRINT = "4dbc9b1467406bf2"   # sha256 of asym_core fund seed, clause (c) settings, floor, ceiling, horizon, cost
REFROZEN = ("Re-frozen twice on 13 Nov 2026 (same close), each time before any forward row had an entry (all rows recorded were still waiting): "
            "(1) the data-driven fund screen replaced the round-2 substring screen; (2) after the second audit found MODEFENCE in the universe, the basket clause (d) "
            "was added and MODEFENCE, GROWWDEFNC and GROWWPOWER joined the seed. Tonight's rows were regenerated on the corrected universe each time.")
READ_RULE = ("Judge a lane at 60 closed picked trades or 200 closed trades in all, whichever comes first, on net R (HALF3_TRAIL, after the 0.40% cost): "
             "keep it only if the mean net R has a 90% range (10-session block bootstrap over signal days) above zero AND the mean of (net R - the same-day BASE mean net R) "
             "has a 90% range above zero. Set 13 Nov 2026, before any trade closed.")
# ==================================================================================================================================
import hashlib, json, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
from stalk_core import load_panel, score_day, PUB, DATA
import engine_rules as ER
import asym_core as A
OUT, KEEP = PUB / "paper_ledger_asym.json", DATA / "paper_ledger_asym.json"
FINISHED = ("closed", "not fillable", "too wide")


def fingerprint():
    return hashlib.sha256(repr((A.FUND_SEED, A.CORR_MIN, A.CORR_LAG_MIN, A.CORR_RANGE_MAX, A.CORR_MIN_OVERLAP, A.TURNOVER_MAX_LAKH, A.BASKET_N, A.BASKET_MIN, A.FLOOR_ADR, A.CEIL_ADR, A.HORIZON, A.COST)).encode()).hexdigest()[:16]


def lane_mask(lane, ty, rs, r5):
    if lane == "LEADER_95": return rs >= 95
    if lane == "MOTION_20": return (ty == 2) & (r5 >= 0.20)
    if lane == "NEARHIGH_95": return (ty == 3) & (rs >= 95)
    raise ValueError(lane)


def base_same_day(P, t, S):
    """mean net R (HALF3_TRAIL, LOW3) of every universe trade entered at the open of t+1; None until 40 sessions have passed"""
    e = t + 1
    if e + A.HORIZON - 1 > P.T - 1: return None
    js = np.where(A.universe(P, t, S))[0]; adr = S["adr"][js]; o = P.AO[e, js]
    st = A.stop_raw(P, "LOW3", t, js, o, adr); st, _, tw, _ = A.apply_bounds(o, st, adr)
    ok = np.isfinite(o) & np.isfinite(P.AC[e, js]) & np.isfinite(adr) & (P.AH[e, js] != P.AL[e, js]) & ~tw & (o - st > 0)
    v = A.simulate(P, js[ok], e, o[ok], st[ok], exits=("HALF3_TRAIL",))
    return {"mean_net_r": round(float(np.mean(v["gross"]["HALF3_TRAIL"] - A.cost_r(o[ok], o[ok] - st[ok]))), 4), "trades": int(ok.sum())}


def main():
    if fingerprint() != UNIVERSE_FINGERPRINT: raise SystemExit("asym_core's frozen universe / stop / exit constants changed: start a new ledger file instead")
    P = load_panel(); T = P.T; dates = [str(d) for d in P.dates]; first = ER.prep(P)["first"]
    old = {}
    if KEEP.exists(): old = {(r["lane"], r["sym"], r["signal_date"]): r for r in json.loads(KEEP.read_text(encoding="utf-8"))["rows"]}
    rows = []; held = {ln: {} for ln in LANES}            # lane -> {sym: exit date or None}
    for t in range(T):
        if dates[t] < FIRST_SIGNAL: continue
        S = score_day(P, t)
        if S is None: continue
        uni = A.universe(P, t, S); ty = A.stock_types(P, t, S, first)
        with np.errstate(invalid="ignore", divide="ignore"): r5 = P.AC[t] / P.AC[t - 5] - 1
        order = A.rank_order(P, t, S, np.where(uni)[0]); e = t + 1; base = None; base_done = False
        for lane in LANES:
            m = lane_mask(lane, ty, S["rs"], r5); names = [j for j in order if m[j]]; day_rows = []
            for rank, j in enumerate(names, 1):
                key = (lane, P.syms[j], dates[t])
                if key in old and old[key]["status"] in FINISHED:
                    row = old[key]
                else:
                    row = {"lane": lane, "sym": P.syms[j], "signal_date": dates[t], "rank": rank, "market": S["state"], "type": A.TYPES[ty[j]], "signal_close": round(float(P.C[t, j]), 2), "picked": None}
                    if e > T - 1: row["status"] = "waiting"
                    else:
                        o = P.AO[e, j]; adr = S["adr"][j]
                        if not (np.isfinite(o) and np.isfinite(P.AC[e, j]) and np.isfinite(adr)) or P.AH[e, j] == P.AL[e, j]: row["status"] = "not fillable"
                        else:
                            st = A.stop_raw(P, "LOW3", t, np.array([j]), np.array([o]), np.array([adr]))
                            st, wid, tw, _ = A.apply_bounds(np.array([o]), st, np.array([adr])); st = float(st[0]); f = float(P.C[e, j] / P.AC[e, j])
                            row.update({"entry_date": dates[e], "entry": round(o * f, 2), "stop": round(st * f, 2), "risk_pct": round(100 * (o - st) / o, 3), "widened_to_floor": bool(wid[0])})
                            if tw[0]: row["status"] = "too wide"
                            else:
                                ht = A.HalfTrail(P, j, e, o, st); xu = None
                                for u in range(e, min(e + A.HORIZON - 1, T - 1) + 1):
                                    ht.step(u)
                                    if ht.done: xu = u; break
                                cr = A.cost_r(o, o - st)
                                if ht.done:
                                    row.update({"status": "closed", "exit_reason": ht.reason, "last_date": dates[xu], "sessions": xu - e + 1, "r_now": round(ht.exit_r, 4), "r_final_net": round(ht.exit_r - cr, 4)})
                                else:
                                    row.update({"status": "half sold" if ht.half else "open", "r_now": round(ht.mark_r(), 4), "r_now_net": round(ht.mark_r() - cr, 4), "trail_stop": round(ht.cur * f, 2), "last_date": dates[T - 1]})
                if row.get("base_same_day") is None and row["status"] not in ("waiting",):
                    if not base_done: base = base_same_day(P, t, S); base_done = True
                    if base is not None:
                        row["base_same_day"] = base
                        if row.get("r_final_net") is not None: row["r_net_vs_base"] = round(row["r_final_net"] - base["mean_net_r"], 4)
                day_rows.append(row)
            # picks: walk the list in rank order at the entry open
            if e <= T - 1:
                hd = {s: x for s, x in held[lane].items() if x is None or x >= dates[e]}; n_new = 0
                for row in day_rows:
                    can = n_new < PICKS_A_DAY and len(hd) + n_new < MAX_PICKED_OPEN and row["sym"] not in hd and row["status"] not in ("not fillable", "too wide", "waiting")
                    if row.get("picked") is None: row["picked"] = bool(can)
                    if row["picked"]:
                        n_new += 1; held[lane][row["sym"]] = row.get("last_date") if row["status"] == "closed" else None
                held[lane] = {s: x for s, x in held[lane].items() if x is None or x >= dates[e]}
            rows += day_rows
    seen = {(r["lane"], r["sym"], r["signal_date"]) for r in rows}
    rows += [r for k, r in old.items() if k not in seen and r["status"] in FINISHED]
    rows.sort(key=lambda r: (r["signal_date"], r["lane"], r.get("rank", 0)), reverse=True)
    summ = []
    for lane, words in LANES.items():
        rs = [r for r in rows if r["lane"] == lane]; cl = [r for r in rs if r["status"] == "closed"]; pc = [r for r in cl if r.get("picked")]
        mean = lambda xs: round(float(np.mean(xs)), 4) if xs else None
        summ.append({"lane": lane, "rule": words, "signals": len(rs), **{s.replace(" ", "_"): sum(r["status"] == s for r in rs) for s in ("waiting", "not fillable", "too wide", "open", "half sold", "closed")},
                     "picked": sum(bool(r.get("picked")) for r in rs), "closed_picked": len(pc), "mean_r_final_net": mean([r["r_final_net"] for r in cl]), "mean_r_final_net_picked": mean([r["r_final_net"] for r in pc]),
                     "mean_r_net_vs_base": mean([r["r_net_vs_base"] for r in cl if r.get("r_net_vs_base") is not None]), "read_at": "60 closed picked or 200 closed"})
    out = {"_meta": {"built_by": "web/tools/paper_ledger_asym.py", "session": dates[-1], "frozen_on": "2026-11-13", "first_signal": FIRST_SIGNAL, "lanes": LANES, "entry": ENTRY, "stop": STOP, "exit": EXIT,
                     "cost_pct": COST_PCT, "picks": f"{PICKS_A_DAY} a day, {MAX_PICKED_OPEN} open per lane, rank by 63-session strength then turnover", "universe": "asym_core.universe (liquid; clause (a) fund-like ranges and clauses (b, c) of the data-driven fund screen removed)",
                     "universe_fingerprint": UNIVERSE_FINGERPRINT, "refrozen": REFROZEN, "read_rule": READ_RULE, "paper_only": True,
                     "no_leak": "The asymmetry map's test window ends with signals on 2026-09-15; this ledger records signals from 2026-11-13 only, so no signal from the test window is in it.",
                     "statuses": "waiting (entry session not yet printed), not fillable (no print or high == low on the entry session), too wide (LOW3 risk over 2.5 normal days at the open), open, half sold (+3R reached, half sold, rest trailing), closed",
                     "r_fields": "r_now = gross R so far (open) or at the exit (closed); r_now_net / r_final_net = after the 0.40% cost in R; base_same_day = the mean net R of every universe trade entered the same morning with the same stop and exit (known 40 sessions after the entry)"},
           "summary": summ, "rows": rows}
    txt = json.dumps(out, indent=1); OUT.write_text(txt, encoding="utf-8"); KEEP.write_text(txt, encoding="utf-8")
    print(f"asym paper ledger {dates[-1]}: " + "; ".join(f"{s['lane']} sig {s['signals']} waiting {s['waiting']} open {s['open']} closed {s['closed']}" for s in summ))


if __name__ == "__main__":
    main()
