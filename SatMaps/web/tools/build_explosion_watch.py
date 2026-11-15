#!/usr/bin/env python3
"""Explosion watch (14 Nov 2026): tonight's names on each explosion stack (S1-S8) and the learned top 20, each with the buy-stop order
the study measured (trigger = tonight's high + 0.1%, stop = tonight's low inside 0.5-2.5 normal days), and the list's measured record
from design/data/explosion_signs.json (tools/research/explosion_signs.py). Same definitions as the study: web/tools/explosion_core.py.

Tiers (written rule, copied into _meta from the study): MAKES MONEY / BEATS RANDOM ONLY / NOTHING. Names are listed ONLY for MAKES MONEY
lists; a BEATS RANDOM ONLY list is shown as a count and a one-line record ("beats the same order on a random stock; has not been shown
to make money"); a NOTHING list as a count. When no list makes money the file's first key says so. Research for paper trading only; not a recommendation to trade.
Writes web/public/data/explosion_watch.json. Usage: BHAV=<folder> python3 web/tools/build_explosion_watch.py
"""
import json, sys, warnings
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stalk_core import score_day, PUB, DATA
from panel_fixed import load_panel, PRICE_LOADER   # adjusted chain carried across missing sessions (15 Nov 2026)
import asym_core as A
import explosion_core as X
warnings.simplefilter("ignore", RuntimeWarning)


def main():
    study = json.loads((DATA / "explosion_signs.json").read_text(encoding="utf-8"))
    P = load_panel(); T = P.T; t = T - 1
    ev = X.events(P); Xc = X.precompute(P, ev)
    nexp = []
    for u in range(t - 59, t + 1):
        S_ = score_day(P, u)
        nexp.append(np.nan if S_ is None else float((ev["expl"][u] & X.universe_mask(P, u, S_)).sum()))
    hot = float(nexp[-1] >= np.nanquantile(nexp, 0.75)) if np.isfinite(nexp).all() else np.nan
    S = score_day(P, t)
    out = {"headline": None, "_meta": {"built_by": "web/tools/build_explosion_watch.py", "price_loader": PRICE_LOADER, "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "session": P.dates[t],
                     "orders_for": "the next session", "study": "design/data/explosion_signs.json (" + study["_meta"]["built_at"] + ")",
                     "rule": study["_meta"]["pass_rule"] + " Names are listed only for MAKES MONEY lists; BEATS RANDOM ONLY lists show a count and a one-line record; NOTHING lists show a count.",
                     "order": "BUY-STOP at tonight's high + 0.1% (fills only if the stock trades through it; at the open if it opens above). Stop = tonight's low, widened to 0.5 normal days if tighter; no order when the risk would exceed 2.5 normal days. A session locked at one price cannot be bought.",
                     "tiers": {"MAKES MONEY": "names listed", "BEATS RANDOM ONLY": "beats the same order on a random stock; has not been shown to make money (count and record only, no names)", "NOTHING": "count only"},
                     "not_a_recommendation": True}}
    if S is None:
        out["_meta"]["note"] = "the latest session could not be scored"; out["lists"] = {}; out["headline"] = "The latest session could not be scored."
    else:
        U = X.universe_mask(P, t, S)
        f = X.day_features(P, t, S, U, Xc, ev, hot_tape=hot)
        st = X.stacks(f)
        lw = study["learned"]["weights"]; w = {k: np.array([lw[k][lab] for lab in list(X.SIGNS[k][1]) + ["n/a"]]) for k in study["learned"]["signs"]}
        sc = X.score_rows({k: X.bin_index(k, f[k]) for k in w}, w)
        js = np.where(U)[0]; to20 = np.nan_to_num(f["turnover"], nan=-1)
        top = js[np.lexsort((-to20[js], -sc[js]))[:20]]                 # top 20, ties by turnover, as in the study
        members = {s: np.where(U & st[s])[0] for s in X.STACK_NAMES}; members["LEARNED_TOP20"] = top
        trig, stop, ok = X.order(P.AH[t], P.AL[t], S["adr"])
        lists = {}; silent = []
        for nm, mem in members.items():
            v = study["verdict"][nm]; cl = study["capture"][nm]["take"]["late"]
            rec = {"label": v["label"], "tier_why": v["tier_why"], "words": X.STACK_WORDS.get(nm, "learned score: sum of shrunk log-lifts of " + ", ".join(study["learned"]["signs"]) + "; top 20 by score each evening"),
                   "late_precision": {"p_explosion_next_day_pct": (study["learned"]["late"] if nm == "LEARNED_TOP20" else study["stacks"][nm]["late"]).get("p_pct"),
                                      "base_pct": (study["learned"]["late"] if nm == "LEARNED_TOP20" else study["stacks"][nm]["late"]).get("base_pct"), "lift": v["lift_late"]},
                   "late_capture": {"fills": cl.get("fills_full_horizon"), "net_R_per_trade_pessimistic": cl.get("net_pess_HALF3_TRAIL_per_trade"), "net_R_per_trade_optimistic": cl.get("net_opt_HALF3_TRAIL_per_trade"),
                                    "net_R_per_day_pessimistic": cl.get("net_pess_HALF3_TRAIL_per_day"), "excess_over_control_per_day_pessimistic": v["excess_late"],
                                    "excess_over_control_per_day_optimistic": cl.get("excess_opt_HALF3_TRAIL_per_day"), "q": v["q_late"],
                                    "excess_vs_risk_matched_control_per_day": cl.get("excess_pess_HALF3_vs_risk_matched_control_per_day"),
                                    "top5_stocks_gross_R": (cl.get("concentration") or {}).get("top5_gross_R"), "total_gross_R": (cl.get("concentration") or {}).get("total_gross_R_pess_HALF3"),
                                    "net_R_per_trade_without_top5_pessimistic": (cl.get("concentration") or {}).get("net_pess_HALF3_per_trade_without_top5"),
                                    "median_risk_pct": cl.get("median_risk_pct"), "share_of_trades_risk_under_5pct": cl.get("share_risk_under_5pct"),
                                    "fill_day_R_close_vs_entry": cl.get("fill_day_R_close_vs_entry"), "by_quarter_net_R_per_trade_pessimistic": cl.get("by_quarter_net_pess_HALF3_per_trade"),
                                    "exit": "HALF3_TRAIL, horizon 40 sessions, cost 0.40% round trip"}}
            rec["names_tonight"] = int(len(mem))
            if v["label"] != "MAKES MONEY":
                rec["names"] = None
                rec["record"] = ("beats the same order on a random stock; has not been shown to make money" if v["label"] == "BEATS RANDOM ONLY" else "no measured advantage")
                lists[nm] = rec; continue
            names = []
            for j in mem:
                if not ok[j]: continue
                names.append({"sym": P.syms[j], "close": round(float(P.C[t, j]), 2), "trigger": round(float(trig[j]), 2), "stop": round(float(stop[j]), 2),
                              "risk_pct": round(float((trig[j] - stop[j]) / trig[j] * 100), 2), "normal_day_pct": round(float(S["adr"][j]), 2), "score": round(float(sc[j]), 3) if nm == "LEARNED_TOP20" else None})
            rec["names"] = sorted(names, key=lambda x: (-(x["score"] or 0), x["sym"])); rec["not_placed_risk_too_wide"] = int(sum(1 for j in mem if not ok[j]))
            lists[nm] = rec
        out["lists"] = lists
        money = [k for k, v in lists.items() if v["label"] == "MAKES MONEY"]; beats = [k for k, v in lists.items() if v["label"] == "BEATS RANDOM ONLY"]
        out["headline"] = (("Lists that make money: " + ", ".join(money)) if money else "No list makes money on this evidence: no names are listed.") + \
            (f" {', '.join(beats)} beat the same order on a random stock but have not been shown to make money." if beats else "")
        out["_meta"]["summary"] = out["headline"]
    (PUB / "explosion_watch.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(P.dates[t], out["headline"], {k: (v["label"], v.get("names_tonight"), None if v.get("names") is None else len(v["names"])) for k, v in out.get("lists", {}).items()})


if __name__ == "__main__":
    main()
