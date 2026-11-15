#!/usr/bin/env python3
"""Live stalk list from NSE daily files (12 Nov 2026). Same scorer as the replay (stalk_core.score_day), run on the latest session
in the BHAV folder, so the list shown is the list that was tested. Writes web/public/data/stalk.json in the schema the DESK reads,
keeps each session's list in design/data/stalk_lists/<session>.json (so later sessions can grade it), and counts days on the list
by scoring the previous sessions the same way.

This is the cloud-side list: trigger = the prior 20-session high; themes = tonight's setups.json map. The local nightly's
build_stalk.py (plan pivots, payload features) writes the same file when it runs; _meta.mode says which one wrote it.
In a falling market the replay found no extra move for listed names: the output carries stand_aside = true and the DESK says so.
Usage: BHAV=<folder> python web/tools/build_stalk_live.py
"""
import json
from pathlib import Path
import numpy as np
from stalk_core import score_day, TOP_N, PUB, DATA
from panel_fixed import load_panel, PRICE_LOADER   # adjusted chain carried across missing sessions (15 Nov 2026)

LOOKBACK = 15
LABEL = {"rising": "BULL", "choppy": "CHOP", "falling": "BEAR"}

def top_of(P, S):
    g = np.where(S["gate"])[0]
    return g[np.argsort(-S["score"][g], kind="stable")][:TOP_N]

def main():
    P = load_panel(); t = P.T - 1; S = score_day(P, t)
    if S is None: raise SystemExit("latest session cannot be scored (too few liquid or gated names)")
    session = P.dates[t]; top = top_of(P, S); syms = P.syms
    # days on the list: consecutive earlier sessions whose own top 12 held the name
    prev, prevS = [], {}
    for u in range(t - 1, max(63, t - LOOKBACK) - 1, -1):
        Su = score_day(P, u); prev.append(set(syms[j] for j in top_of(P, Su)) if Su is not None else set()); prevS[u] = Su
    # fired: a listed name (top 12 in any of the 5 sessions before) that closed at or above its trigger in the top 30% of the day's
    # range, on any of the last 3 sessions. This is the event the replay's fire study measures.
    idx_of = {s_: j for j, s_ in enumerate(syms)}; fired = []
    for k in range(0, 3):
        u = t - k; Su = S if k == 0 else prevS.get(u)
        if Su is None: continue
        listed = set().union(*prev[k:k + 5]) if prev[k:k + 5] else set()
        for s_ in sorted(listed):
            j = idx_of[s_]
            if not (Su["liq"][j] and np.isfinite(P.AC[u, j]) and P.AC[u, j] >= Su["pivot"][j] and P.cir[u, j] >= 0.7): continue
            if any(x["s"] == s_ for x in fired): continue                      # keep the latest fire only
            fu = P.C[u, j] / P.AC[u, j]; trig = float(Su["pivot"][j] * fu); adr = float(Su["adr"][j]); low = float(P.L[u, j]); fc = float(P.C[u, j]); last = float(P.C[t, j])
            later_low = float(np.nanmin(P.L[u + 1:t + 1, j])) if u < t else None
            buy_to = round(trig * (1 + 0.5 * adr / 100), 2)
            fired.append({"s": s_, "theme": P.th_map.get(s_), "fired_on": P.dates[u], "sessions_ago": k, "fire_close": round(fc, 2), "trigger": round(trig, 2), "buy_up_to": buy_to, "stop": round(low, 2),
                          "risk_pct": round((fc - low) / fc * 100, 2), "last": round(last, 2), "since_pct": round((last / fc - 1) * 100, 2), "adr_pct": round(adr, 2),
                          "stopped": bool(later_low is not None and later_low <= low), "zone_now": "back under the trigger" if last < trig else "inside the buy zone" if last <= buy_to else "past the buy zone",
                          "days_listed_before": sum(1 for ps in prev[k:k + 5] if s_ in ps)})
    fired.sort(key=lambda x: (x["sessions_ago"], -x["since_pct"]))
    names_th = {v: k for k, v in P.theme_ids.items()}
    themes = []
    for g, q in S["tq"].items():
        m = S["liq"] & (P.th == g); qn = int((S["signs"][m] >= 3).sum()); hi = q >= S["qhi"] and qn >= 2
        themes.append({"theme": names_th[g], "n": int(m.sum()), "quiet_n": qn, "quiet_pct": round(float(q)), "move10_pct": round(float(S["tm"][g]) * 100, 2), "strong_pct": round(float(S["tsg"][g])),
                       "pocket_pct": None, "state": "quiet buying, price not moved" if hi and S["tm"][g] <= S["mkt_mv"] else "quiet buying, already moving" if hi else "no unusual buying"})
    tstate = {x["theme"]: x for x in themes}
    sd, fl = S["sign_detail"], S["sign_flags"]
    rows = []
    for j in top:
        s = syms[j]; f = P.C[t, j] / P.AC[t, j]; adr = float(S["adr"][j]); coil = float(S["coil"][j]); th = P.th_map.get(s); ts = tstate.get(th)
        sg = []
        if fl[0][j]: sg.append(f"strong closes beat weak closes by {int(sd['cpnet'][j])} in 20 sessions")
        if fl[1][j]: sg.append(f"up days {sd['asym'][j]:.2f}x the size of down days")
        if fl[2][j]: sg.append(f"beat the market by {sd['red'][j]:.2f} points on its red days")
        if fl[3][j]: sg.append(f"{int(sd['pp'][j])} up-days on volume above every recent down-day")
        if fl[4][j]: sg.append(f"volume on dips {sd['dry'][j]:.2f}x normal")
        run = 0
        for u in range(t, t - 20, -1):
            r = P.RET[u, j]
            if not np.isfinite(r) or abs(r) * 100 > 0.6 * adr: break
            run += 1
        days = 1
        for pset in prev:
            if s in pset: days += 1
            else: break
        lin = S["lin"][j]
        rows.append({"s": s, "theme": th, "score": int(S["score"][j]),
                     "parts": [{"k": "strong", "points": int(S["p_strong"][j]), "max": 25, "why": f"stronger than {round(float(S['rs'][j]))} in 100 liquid stocks over 3 months"},
                               {"k": "tight", "points": int(S["p_tight"][j]), "max": 20, "why": f"last 3 days span {coil:.2f} of a normal day's range" + ("; narrowest day in 7 or an inside day" if S["nr7"][j] or S["inside"][j] else "")},
                               {"k": "linear", "points": int(S["p_lin"][j]), "max": 20, "why": "straighter than " + (f"{round(100 * float(lin))} in 100 liquid stocks" if np.isfinite(lin) else "not read") + f" (efficiency {float(S['er'][j]):.2f}, up days {round(100 * float(S['upshare'][j]))}%)"},
                               {"k": "quiet buying", "points": int(S["p_quiet"][j]), "max": 20, "why": f"{len(sg)} of 5 quiet-buying signs" + (": " + "; ".join(sg) if sg else "")},
                               {"k": "theme", "points": int(S["p_theme"][j]), "max": 15, "why": (f"{th}: {ts['quiet_n']} of {ts['n']} members show quiet buying; {ts['strong_pct']}% are strong" if ts else "theme too small to judge")}],
                     "last": round(float(P.C[t, j]), 2), "trigger": round(float(S["pivot"][j] * f), 2), "below_adr": round(float(S["below"][j]), 2), "adr_pct": round(adr, 2), "coil3_adr": round(coil, 2),
                     "linear_pct": None if not np.isfinite(lin) else round(100 * float(lin)), "rs63": round(float(S["rs"][j]), 1), "quiet_signs": len(sg), "sas10": 0,
                     "early_stop_pct": round(coil * adr, 2), "plan_stop_pct": None, "quiet_run": run, "theme_state": ts["state"] if ts else None,
                     "adtv_cr": round(float(np.nanmedian(P.TO[t - 19:t + 1, j])) / 100, 2), "early_entry_tested": False, "plans": [], "days_on_list": days})
    for x in themes: x["stalk_names"] = [r["s"] for r in rows if r["theme"] == x["theme"]]
    themes.sort(key=lambda x: (not x["state"].startswith("quiet buying, price"), not x["state"].startswith("quiet buying"), -x["quiet_pct"], -x["n"]))
    hc_path = DATA / "stalk_hindcast.json"; hc = json.loads(hc_path.read_text(encoding="utf-8")) if hc_path.exists() else None
    evid = {}
    if hc and "fired_diff" in hc.get("all", {}):
        a = hc["all"]; word = lambda x: "measured: helps" if x and x["lo"] > 0 else "measured: hurts" if x and x["hi"] < 0 else "measured: no clear effect"
        for k, key in (("strong", "strong"), ("tight", "tight"), ("linear", "linear"), ("quiet buying", "quiet"), ("theme", "theme")):
            evid[k] = f"firing within 10 sessions: {word(a.get('icf_' + key))} (rank link {a['icf_' + key]['mean']:+.2f}); 10-session move: {word(a.get('ic_' + key))} (rank link {a['ic_' + key]['mean']:+.2f}); replay of {a['days']} sessions"
    book = json.loads((PUB / "edge_book.json").read_text(encoding="utf-8")) if (PUB / "edge_book.json").exists() else {}
    label = LABEL[S["state"]]; cheat = next((x for x in book.get("families", []) if x["family"] == "FLAT_BASE_CHEAT"), None); cell = (cheat or {}).get("by_regime", {}).get(label)
    out = {"_meta": {"built_by": "web/tools/build_stalk_live.py", "mode": "NSE daily file, replica scorer (the one replayed)", "price_loader": PRICE_LOADER, "session": session, "history_sessions": P.T,
                     "note": "Stalk score orders attention among strong stocks still under their trigger (the prior 20-session high). Not a probability; nothing is sized by it.",
                     "sources": ["NSE sec_bhavdata_full daily files", "setups.json (theme map only)", "design/data/stalk_hindcast.json"]},
           "regime": {"label": label, "breadth_pct": round(S["breadth"], 1), "rule": "share of liquid stocks above their 50-day average: 60 or more = rising, 40 or less = falling, else choppy (liquid = Rs 5 Cr a day median turnover)"},
           "stand_aside": S["state"] == "falling",
           "evidence": evid, "hindcast": hc,
           "gates": "liquid (Rs 5 Cr a day or more), 3-month strength 70 or more, last close under its trigger by at most 3 normal days, not stretched more than 1.5 normal days above its 10-day average, normal day between 2% and 9%",
           "early_entry": None if not cell else {"family": "FLAT_BASE_CHEAT", "name": cheat["name"], "regime": label, "verdict": cell.get("verdict"), "mean_net_r": cell.get("mean_net_r"), "n": cell.get("n")},
           "counts": {"liquid": int(S["liq"].sum()), "passed_gates": int(S["gate"].sum()), "listed": len(rows), "themes": len(themes), "themes_quiet_unmoved": sum(1 for x in themes if x["state"].startswith("quiet buying, price"))},
           "theme_cuts": {"quiet_pct_top_quarter": round(S["qhi"]), "market_move10_pct": round(S["mkt_mv"] * 100, 2), "rule": "quiet buying = the theme's share of members with 3 or more of 5 quiet-buying signs is in the top quarter of themes (and at least 2 such members); price not moved = the theme's median member rose no more than the median liquid stock over 10 sessions"},
           "sign_rule": "each sign = in the top third of liquid stocks tonight (volume on dips: bottom third)",
           "fired": fired, "fired_rule": "a name on the stalk list in any of the 5 sessions before, closing at or above its trigger in the top 30% of the day's range, in the last 3 sessions; stop = that day's low; buy-up-to = trigger plus half a normal day",
           "stocks": rows, "themes": themes}
    (PUB / "stalk.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    (DATA / "stalk_lists").mkdir(exist_ok=True); (DATA / "stalk_lists" / f"{session}.json").write_text(json.dumps({"_meta": out["_meta"], "regime": out["regime"], "stocks": rows}, indent=1), encoding="utf-8")
    print(session, S["state"], f"breadth {S['breadth']:.1f}", out["counts"])
    for x in fired: print(f"  FIRED {x['fired_on']} {x['s']:12} close {x['fire_close']:>9} trig {x['trigger']:>9} stop {x['stop']:>9} risk {x['risk_pct']}% now {x['last']} {x['since_pct']:+.2f}% {x['zone_now']}{' STOPPED' if x['stopped'] else ''}")
    for r in rows: print(f"  {r['score']:3} {r['s']:12} {str(r['theme'])[:28]:28} last {r['last']:>9} trig {r['trigger']:>9} below {r['below_adr']:.2f} adr {r['adr_pct']:.1f} coil {r['coil3_adr']:.2f} signs {r['quiet_signs']} day {r['days_on_list']}")
    for x in themes[:6]: print(f"  T {x['theme'][:34]:34} n {x['n']:3} quiet {x['quiet_n']} ({x['quiet_pct']}%) move10 {x['move10_pct']} {x['state']} {x['stalk_names']}")

if __name__ == "__main__":
    main()
