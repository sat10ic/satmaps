#!/usr/bin/env python3
"""Forward paper ledger for the two who-is-buying lanes (owner decision 6, 14 Nov 2026). No real orders. Separate from paper_ledger.py
and paper_ledger_asym.py (whose rows and rules are untouched). Modelled on paper_ledger_asym.py: same cost, R accounting, same-day
average-stock control and fingerprint check. Entry and stop as study 3's traded test (combined-factor study, design/COMBINED_FACTORS_2026-11-14.md),
so the forward result is comparable with the 47 (PI) and 119 (PS_FII) replay fills.

Every first-entry event of each lane is recorded (paper is free; there is no pick limit). Rows: waiting (the first order session has not
printed) -> order working -> expired / not working (stop too wide on every session) / open -> half sold -> closed. Finished rows (closed,
expired, not working) are kept as first written; they may gain the same-day control once, when it becomes known.

IMPORTANT: these lanes only get new events when the insider and shareholding feeds (design/data/feeds/insider.jsonl, shareholding.jsonl)
are refreshed, which happens on the local machine, not in the cloud copy. The JSON _meta records each feed's latest date and staleness.
Usage: BHAV=<folder> python web/tools/paper_ledger_who.py
"""
# ============================================================================================================== FROZEN 14 Nov 2026
# Lanes, entry, stop, exit, cost, the risen tag and the read rule are FROZEN as of 14 Nov 2026 (before any signal of these lanes exists).
# Do not edit this block, or the functions and constants in the fingerprint, without starting a NEW ledger file.
LANES = {"PI": "an insider or promoter market purchase of equity FILED in the last 60 sessions (combo_core.pi_flags), first entry",
         "PS_FII": "the latest quarterly shareholding filing published by the evening shows the foreign holding up quarter on quarter (combo_factors.shareholding_flags, PS_FII), first entry"}
SIGNALS_AFTER = "2026-11-13"      # a signal counts only if its evening AND its triggering filing's session are after the 13 Nov 2026 close
ENTRY = "standing buy-stop at the highest high of the last 20 sessions x 1.001, placed on the signal evening, working the next 10 sessions (combo_core.standing_order, study 3's BS20)"
STOP = "lowest low of the 5 sessions before the fill session; floor 0.5 / ceiling 2.5 normal days measured from the trigger with the signal evening's normal day; a session whose stop would be too wide is not a working session"
EXIT = "HALF3_TRAIL from the fill session (the fill bar counts: the pessimistic fill-day bound of study 3), 40 sessions"
COST_PCT = 0.40
UNIVERSE = "explosion_core.universe_mask: score_day's liquid mask minus asym_core.universe's fund screens, raw close Rs 20+"
RISEN_RULE = ("PI rows: risen_since_trade = adjusted close of the triggering filing's session / adjusted close of the first session on or after its trade_to date "
              "(capped at the filing session) - 1; triggering filing = the latest filing session in the 60 sessions to the signal evening (ties: latest trade date, "
              "then file order); tag under5 (< 5%) or 5plus (>= 5%), unknown without a trade date")
READ_RULE = ("Read a lane at 60 closed trades in the lane; read the PI under5 cohort separately at 60 closed trades of its own. Keep a lane (or the cohort) only if "
             "its own mean net R (after the 0.40% cost) AND its mean excess over the same-day average stock (the same order on every universe stock that evening) "
             "both have 90% ranges (10-session block bootstrap over signal days, asym_core.boot) above zero. Set 14 Nov 2026, before any signal of these lanes existed.")
FINGERPRINT = "90507c82955a2f3e"
# ==================================================================================================================================
import hashlib, inspect, json, sys
from datetime import date, datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[1] / "tools" / "research"))
from stalk_core import load_panel, score_day, PUB, DATA
import asym_core as A
import explosion_core as X
import combo_core as K
import combo_factors as CF
import followup_core as F
OUT, KEEP = PUB / "paper_ledger_who.json", DATA / "paper_ledger_who.json"
FINISHED = ("closed", "expired", "not working")
READ_AT = 60


def fingerprint():
    parts = (LANES, SIGNALS_AFTER, ENTRY, STOP, EXIT, COST_PCT, UNIVERSE, RISEN_RULE, READ_RULE, READ_AT,
             K.TRIG_X, K.VALID, K.PD_WIN, K.GAP, A.FLOOR_ADR, A.CEIL_ADR, A.HORIZON, A.COST, X.MIN_PRICE,
             hashlib.md5((H / "asym_core.py").read_bytes()).hexdigest(),
             *(inspect.getsource(f) for f in (K.insider_buy, K.pi_flags, K.standing_order, K.first_entry, K.trig_bs20, K.date_to_session, CF.shareholding_flags,
                                              F.risen_since_trade, F.pick_trigger, F.insider_index, F.cohort, F.shareholding_index, F.active_filing, X.universe_mask)))
    return hashlib.sha256(repr(parts).encode()).hexdigest()[:16]


def feed_status(rows_ins, rows_sh, session):
    li = max((r["filed_date"] for r in rows_ins if r.get("filed_date")), default=None)
    lp = max((r["published_at"][:10] for r in rows_sh if r.get("published_at")), default=None)
    lq = max((r["quarter_end"] for r in rows_sh if r.get("quarter_end")), default=None)
    days = lambda a, b: (date.fromisoformat(b) - date.fromisoformat(a)).days if a and b else None
    today = datetime.now(timezone.utc).date().isoformat()
    return {"insider.jsonl": {"latest_filed_date": li, "calendar_days_before_ledger_session": days(li, session), "calendar_days_before_build_date": days(li, today)},
            "shareholding.jsonl": {"latest_published": lp, "latest_quarter_end": lq, "calendar_days_before_ledger_session": days(lp, session), "calendar_days_before_build_date": days(lp, today)},
            "ledger_session": session, "build_date_utc": today,
            "note": "the lanes get new events only when these feeds are refreshed, which happens on the local machine (the nightly), not in the cloud copy"}


def control_same_day(P, t, S):
    """mean net R of the same order (BS20, 5-session-low stop, HALF3_TRAIL, pessimistic fill day) on every universe stock of evening t;
    None until every fill has its 40 sessions (t + 10 + 39 <= T - 1)"""
    if t + K.VALID + 39 > P.T - 1: return None
    js = np.where(X.universe_mask(P, t, S))[0]; adr = S["adr"][js]
    so = K.standing_order(P.AO, P.AH, P.AL, P.AC, t, js, K.trig_bs20(P.AH, t, js), adr, look=5); nets = []
    for d in np.unique(so["d"][so["filled"]]):
        m = so["filled"] & (so["d"] == d); en, sp = so["entry"][m], so["stop"][m]
        v = A.simulate(P, js[m], int(d), en, sp, fill="open", exits=("HALF3_TRAIL",)); nets.append(v["gross"]["HALF3_TRAIL"] - A.cost_r(en, en - sp))
    if not nets: return {"mean_net_r": None, "fills": 0}
    x = np.concatenate(nets); return {"mean_net_r": round(float(x.mean()), 4), "fills": int(x.size)}


def grade(P, t, j, adr):
    """order, fill and HALF3_TRAIL for one event. Returns a dict of row fields."""
    T = P.T; out = {}
    if t + 1 > T - 1: return {"status": "waiting"}
    trig = K.trig_bs20(P.AH, t, np.array([j])); so = K.standing_order(P.AO, P.AH, P.AL, P.AC, t, np.array([j]), trig, np.array([adr]), look=5)
    out["trigger"] = round(float(trig[0] * P.C[t, j] / P.AC[t, j]), 2); out["order_valid_to"] = P.dates[min(T - 1, t + K.VALID)] if t + K.VALID <= T - 1 else None
    if not so["filled"][0]:
        if not so["window_complete"]: out["status"] = "order working"
        else: out["status"] = "not working" if so["working_days"][0] == 0 else "expired"
        out["working_days"] = int(so["working_days"][0]); return out
    d = int(so["d"][0]); e, s = float(so["entry"][0]), float(so["stop"][0]); f = float(P.C[d, j] / P.AC[d, j])
    out.update({"fill_date": P.dates[d], "entry": round(e * f, 2), "stop": round(s * f, 2), "risk_pct": round(100 * (e - s) / e, 3)})
    ht = A.HalfTrail(P, j, d, e, s); xu = None
    for u in range(d, min(d + A.HORIZON - 1, T - 1) + 1):
        ht.step(u)
        if ht.done: xu = u; break
    cr = A.cost_r(e, e - s)
    if ht.done: out.update({"status": "closed", "exit_reason": ht.reason, "last_date": P.dates[xu], "sessions": xu - d + 1, "r_final": round(ht.exit_r, 4), "r_final_net": round(ht.exit_r - cr, 4)})
    else: out.update({"status": "half sold" if ht.half else "open", "r_now": round(ht.mark_r(), 4), "r_now_net": round(ht.mark_r() - cr, 4), "trail_stop": round(ht.cur * f, 2), "last_date": P.dates[T - 1]})
    return out


def read(rows):
    cl = [r for r in rows if r["status"] == "closed"]
    res = {"closed": len(cl), "read_at": READ_AT, "ready": len(cl) >= READ_AT, "mean_r_final_net": round(float(np.mean([r["r_final_net"] for r in cl])), 4) if cl else None,
           "mean_r_net_vs_control": (round(float(np.mean([r["r_net_vs_control"] for r in cl if r.get("r_net_vs_control") is not None])), 4)
                                     if any(r.get("r_net_vs_control") is not None for r in cl) else None)}
    if res["ready"]:
        days = sorted({r["signal_date"] for r in cl})
        own = [float(np.mean([r["r_final_net"] for r in cl if r["signal_date"] == d])) for d in days]
        ex = [float(np.mean([r["r_net_vs_control"] for r in cl if r["signal_date"] == d and r.get("r_net_vs_control") is not None])) for d in days
              if any(r.get("r_net_vs_control") is not None for r in cl if r["signal_date"] == d)]
        bo, be = A.boot(own), A.boot(ex)
        res.update({"own_net_r_per_day": bo, "excess_per_day": be, "keep": bool(bo and bo["lo"] > 0 and be and be["lo"] > 0)})
    return res


def main():
    if fingerprint() != FINGERPRINT: raise SystemExit(f"frozen rules or the code they rely on changed (fingerprint {fingerprint()} != {FINGERPRINT}): start a new ledger file instead")
    P = load_panel(); T, N = P.T, P.N; dates = [str(d) for d in P.dates]; idx = {s: j for j, s in enumerate(P.syms)}
    ins = CF.jl(CF.FEEDS / "insider.jsonl"); sh = CF.jl(CF.FEEDS / "shareholding.jsonl")
    k13 = int(np.searchsorted(np.array(dates), SIGNALS_AFTER, side="right")) - 1          # last session on or before 13 Nov 2026
    old = {}
    if KEEP.exists(): old = {(r["lane"], r["sym"], r["signal_date"]): r for r in json.loads(KEEP.read_text(encoding="utf-8"))["rows"]}
    rows = []; t_lo = max(K.T_STAGE0, k13 + 1 - K.GAP)
    if k13 + 1 <= T - 1:
        U = np.zeros((T, N), bool); SS = {}
        for t in range(t_lo, T):
            S = score_day(P, t)
            if S is None: continue
            SS[t] = S; U[t] = X.universe_mask(P, t, S)
        PI = K.pi_flags(ins, P.dates, idx, T, N) & U
        PSF = CF.shareholding_flags(P, U)[1]
        PI[:t_lo] = False; PSF[:t_lo] = False
        EV = {"PI": K.first_entry(PI, t_lo), "PS_FII": K.first_entry(PSF, t_lo)}
        iix = F.insider_index(ins, P.dates, idx); six = F.shareholding_index(sh, P.dates, idx)
        ctrl = {}
        for t in range(k13 + 1, T):
            if t not in SS: continue
            for lane in LANES:
                for j in np.where(EV[lane][t])[0]:
                    if lane == "PI":
                        trg = F.pick_trigger(iix.get(j, []), t)
                        if trg is None or trg[0] <= k13: continue
                        rz = F.risen_since_trade(P.AC, P.dates, j, trg[0], trg[1]); src = {"filed_session": dates[trg[0]], "trade_to": trg[1] or None,
                                                                                         "risen_since_trade": round(rz, 4) if rz is not None else None, "risen": F.cohort(rz)}
                    else:
                        af = F.active_filing(six.get(j, []), t)
                        if af is None or af[0] <= k13: continue
                        src = {"published_session": dates[af[0]], "published_at": af[1].get("published_at"), "quarter_end": af[1].get("quarter_end"), "d_fpi_pp": af[1].get("d_fpi_pp")}
                    key = (lane, P.syms[j], dates[t])
                    if key in old and old[key]["status"] in FINISHED: row = old[key]
                    else:
                        row = {"lane": lane, "sym": P.syms[j], "signal_date": dates[t], "market": SS[t]["state"], "signal_close": round(float(P.C[t, j]), 2), **src}
                        row.update(grade(P, t, j, float(SS[t]["adr"][j])))
                    if row.get("control_same_day") is None and row["status"] not in ("waiting", "order working"):
                        if t not in ctrl: ctrl[t] = control_same_day(P, t, SS[t])
                        if ctrl[t] is not None:
                            row["control_same_day"] = ctrl[t]
                            if row.get("r_final_net") is not None and ctrl[t]["mean_net_r"] is not None: row["r_net_vs_control"] = round(row["r_final_net"] - ctrl[t]["mean_net_r"], 4)
                    rows.append(row)
    seen = {(r["lane"], r["sym"], r["signal_date"]) for r in rows}
    rows += [r for k, r in old.items() if k not in seen and r["status"] in FINISHED]
    rows.sort(key=lambda r: (r["signal_date"], r["lane"], r["sym"]), reverse=True)
    statuses = ("waiting", "order working", "expired", "not working", "open", "half sold", "closed")
    def summ(name, words, rs):
        return {"lane": name, "rule": words, "signals": len(rs), **{s.replace(" ", "_"): sum(r["status"] == s for r in rs) for s in statuses}, "read": read(rs)}
    summary = [summ(l, w, [r for r in rows if r["lane"] == l]) for l, w in LANES.items()]
    summary.append(summ("PI_under5", "PI rows tagged under5 (the stock rose under 5% from the insider's trade to the filing evening): read separately", [r for r in rows if r["lane"] == "PI" and r.get("risen") == "under5"]))
    out = {"_meta": {"built_by": "web/tools/paper_ledger_who.py", "session": dates[-1], "frozen_on": "2026-11-14", "signals_after": SIGNALS_AFTER, "lanes": LANES, "entry": ENTRY, "stop": STOP,
                     "exit": EXIT, "cost_pct": COST_PCT, "universe": UNIVERSE, "risen_rule": RISEN_RULE, "read_rule": READ_RULE, "fingerprint": FINGERPRINT, "paper_only": True,
                     "comparable_replay": "study 3 (design/data/combo_factors.json): PI 47 fills, +0.374R per trade (+0.048R without its top five stocks); PS_FII 119 fills, +0.217R (+0.040R); same order, stop, exit and cost (pessimistic fill-day bound)",
                     "no_leak": "study 3's window ends with first entries on 2026-10-15; this ledger counts only signals whose evening and triggering filing are after the 13 Nov 2026 close",
                     "feeds": feed_status(ins, sh, dates[-1]),
                     "starts_empty_when": "no insider filing or shareholding publication after 13 Nov 2026 is in the feeds: that is correct, not a fault",
                     "statuses": "waiting (no session after the signal yet), order working (inside its 10 sessions, not filled), expired (10 sessions, never filled), not working (the stop was too wide on every session), open, half sold (+3R reached, half sold, rest trailing), closed",
                     "r_fields": "r_now / r_final = gross R; r_now_net / r_final_net = after the 0.40% cost in R; control_same_day = mean net R of the same order on every universe stock that evening (known 49 sessions after it)"},
           "summary": summary, "rows": rows}
    txt = json.dumps(out, indent=1); OUT.write_text(txt, encoding="utf-8"); KEEP.write_text(txt, encoding="utf-8")
    fs = out["_meta"]["feeds"]
    print(f"who paper ledger {dates[-1]}: " + "; ".join(f"{s['lane']} sig {s['signals']} closed {s['closed']}" for s in summary) +
          f"; insider to {fs['insider.jsonl']['latest_filed_date']}, shareholding to {fs['shareholding.jsonl']['latest_published']}")


if __name__ == "__main__":
    main()
