#!/usr/bin/env python3
"""Stalk list (12 Nov 2026, owner: "difficult to decide what's worth stalking for a few days, or even taking an early risk in
given its tightness, linearity, ADR (stocks) and money flowing in recent days showing silent accumulation (themes)").

Answers two questions the trigger lists do not: which strong stocks are still UNDER their trigger and coiling in a straight,
quiet way (worth stalking, or an early entry with a small stop), and which themes have quiet buying across their members while
the group's price has not moved yet.

Reads only web/public/data (runs in the cloud copy): features.json, setups.json, leaders.json, member_history.json, edge_book.json.
Writes web/public/data/stalk.json and appends one line a session to design/data/stalk_ledger.jsonl (persistence: days on the list).

Stalk score, 0-100, a sum of parts. Evidence for each part is stated in the output; only "strong" and "theme breadth" have a
measured (small) information coefficient in this repo (design/data/factor_ic_2026-10-26_v2.json); tight, linear and quiet buying
are UNTESTED here and say so. The score orders attention; it is not a probability and nothing is sized or gated by it.
  strong        25  3-month strength percentile (rs63)
  tight         20  3-day span in normal days (coil3Adr), narrow-range or inside day, contracting base
  linear        20  universe percentile of trend straightness (Clenow slope x R2, efficiency ratio, share of up days, low wick noise)
  quiet buying  20  five signs, 4 points each: strong closes beat weak closes, up days bigger than down days, holds up on
                    market red days, up-days on standout volume, volume dries up on dips (each = top third of liquid stocks)
  theme         15  share of the theme's liquid members with quiet buying, and theme strength breadth
Gates (physical or definitional, not edge claims): liquid (>= Rs 5 Cr a day), no hard block, rs63 >= 70, last close under its
trigger by at most 3 normal days, not stretched more than 1.5 normal days above its 10-day average, ADR between 2 and 9 percent.
"""
import json, statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUB, DATA = ROOT / "web" / "public" / "data", ROOT / "design" / "data"
TOP_N, THEME_MIN = 12, 5
EVID = {"strong": "measured, small: 3-month strength IC +0.029 (factor study)", "tight": "untested here", "linear": "untested here",
        "quiet buying": "untested here", "theme": "theme breadth measured, small (factor study); quiet-buying share untested"}

def load(n): return json.loads((PUB / n).read_text(encoding="utf-8"))

def pct_rank(vals):
    xs = sorted(v for v in vals.values() if v is not None); n = len(xs)
    import bisect
    return {k: (None if v is None else bisect.bisect_right(xs, v) / n) for k, v in vals.items()}

def main():
    feats, setups, leaders, mh, book = load("features.json")["stocks"], load("setups.json"), load("leaders.json")["stocks"], load("member_history.json"), load("edge_book.json")
    stocks, session = setups["stocks"], load("features.json")["session"]
    regime = (book.get("regime") or {}).get("label")
    cheat = next((f for f in book.get("families", []) if f["family"] == "FLAT_BASE_CHEAT"), None)
    cheat_cell = (cheat or {}).get("by_regime", {}).get(regime) if regime else None
    liquid = {s: v for s, v in stocks.items() if (v.get("adtv") or 0) >= 5 and not v.get("hard") and s in feats}
    # linearity: mean universe percentile of four straightness measures (higher = straighter)
    r_cl = pct_rank({s: feats[s].get("clenowSlopeR2") for s in liquid}); r_er = pct_rank({s: feats[s].get("stockEr15") for s in liquid})
    r_up = pct_rank({s: feats[s].get("smoothUpShare") for s in liquid}); r_wk = pct_rank({s: (None if feats[s].get("wickNoise") is None else -feats[s]["wickNoise"]) for s in liquid})
    def linear(s):
        xs = [r[s] for r in (r_cl, r_er, r_up, r_wk) if r.get(s) is not None]
        return sum(xs) / len(xs) if xs else None
    # quiet buying: five signs, each "in the top third of liquid stocks" on a populated measure (cuts come from tonight's universe,
    # not fixed numbers). The nightly sas10 count is kept in the output but not used: on 8 Nov it was 0 for 1,274 of 1,522 stocks.
    def third(vals, top=True):
        xs = sorted(v for v in vals if v is not None)
        return (xs[int(len(xs) * 2 / 3)] if top else xs[int(len(xs) / 3)]) if xs else None
    cpnet = {s: (None if s not in leaders or leaders[s].get("cp20") is None else leaders[s]["cp20"] - (leaders[s].get("cpw20") or 0)) for s in liquid}
    CUT = {"closes": third(cpnet.values()), "asym": third(feats[s].get("stepAsymmetry") for s in liquid), "red": third(feats[s].get("ddr20Excess") for s in liquid),
           "pocket": third(feats[s].get("pocketPivot20") for s in liquid), "dry": third((feats[s].get("pullbackVdu") for s in liquid), top=False)}
    def signs(s):
        f = feats[s]; out = []
        if cpnet.get(s) is not None and cpnet[s] >= CUT["closes"]: out.append(f"strong closes beat weak closes by {cpnet[s]} in 20 sessions")
        if (f.get("stepAsymmetry") or 0) >= CUT["asym"]: out.append(f"up days {f['stepAsymmetry']:.2f}x the size of down days")
        if f.get("ddr20Excess") is not None and f["ddr20Excess"] >= CUT["red"]: out.append(f"beat the market by {f['ddr20Excess']:.2f} points on its red days")
        if (f.get("pocketPivot20") or 0) >= max(1, CUT["pocket"]): out.append(f"{f['pocketPivot20']} up-days on volume above every recent down-day")
        if f.get("pullbackVdu") is not None and f["pullbackVdu"] <= CUT["dry"]: out.append(f"volume on dips {f['pullbackVdu']:.2f}x normal")
        return out
    SG = {s: signs(s) for s in liquid}
    def ret10(s):
        d1 = (mh["members"].get(s) or {}).get("d1") or []
        if len(d1) < 10: return None
        x = 1.0
        for r in d1[-10:]: x *= 1 + (r or 0) / 100
        return round((x - 1) * 100, 2)
    # ---- themes: quiet buying across members vs how far the group's price has moved in 10 sessions ----
    by_theme = {}
    for s, v in liquid.items(): by_theme.setdefault(v.get("th") or "?", []).append(s)
    themes = {}
    for th, mem in by_theme.items():
        if th == "?" or len(mem) < THEME_MIN: continue
        acc = [s for s in mem if len(SG[s]) >= 3]
        r10 = [x for x in (ret10(s) for s in mem) if x is not None]
        strong = [s for s in mem if (feats[s].get("rs63") or 0) >= 70]
        themes[th] = {"theme": th, "n": len(mem), "quiet_n": len(acc), "quiet_pct": round(100 * len(acc) / len(mem)), "move10_pct": round(statistics.median(r10), 2) if r10 else None,
                      "strong_pct": round(100 * len(strong) / len(mem)), "pocket_pct": round(100 * sum(1 for s in mem if (feats[s].get("pocketPivot20") or 0) >= 1) / len(mem))}
    qs = sorted(t["quiet_pct"] for t in themes.values()); q_hi = qs[int(len(qs) * 0.75)] if qs else 0
    allmv = sorted(x for x in (ret10(s) for s in liquid) if x is not None); mv_med = allmv[len(allmv) // 2] if allmv else 0   # the median liquid stock's 10-session move
    for t in themes.values():
        hi = t["quiet_pct"] >= q_hi and t["quiet_n"] >= 2
        t["state"] = "quiet buying, price not moved" if hi and t["move10_pct"] is not None and t["move10_pct"] <= mv_med else "quiet buying, already moving" if hi else "no unusual buying"
    # ---- stocks ----
    rows = []
    for s, v in liquid.items():
        f, L = feats[s], leaders.get(s) or {}
        rs, adr, coil = f.get("rs63"), f.get("adrPct"), f.get("coil3Adr")
        pivot = (v.get("plan") or {}).get("pivot") or v.get("basePivot") or ((L.get("vcp") or {}).get("pivot"))
        px = v.get("px")
        if None in (rs, adr, coil, pivot, px) or rs < 70 or not (2 <= adr <= 9): continue
        below_adr = (pivot / px - 1) * 100 / adr          # normal days from the last close up to the trigger
        if not (0 < below_adr <= 3): continue              # under the trigger, within reach
        if (f.get("stretchEma10Adr") or 0) > 1.5: continue
        lin = linear(s)
        th = themes.get(v.get("th") or "")
        p_strong = 25 if rs >= 90 else 20 if rs >= 80 else 12
        p_tight = (12 if coil <= 0.8 else 8 if coil <= 1.2 else 4 if coil <= 1.6 else 0) + (4 if f.get("nr7") or f.get("insideDay") else 0) + (4 if (L.get("vcp") or {}).get("contracting") else 0)
        p_lin = round(20 * lin) if lin is not None else 0
        p_quiet = 4 * len(SG[s])
        p_theme = 0 if not th else (9 if th["state"].startswith("quiet buying, price") else 6 if th["state"].startswith("quiet buying") else 0) + (6 if th["strong_pct"] >= 50 else 3 if th["strong_pct"] >= 30 else 0)
        score = p_strong + p_tight + p_lin + p_quiet + p_theme
        span_pct = round(coil * adr, 2)                    # the last 3 days' high-to-low span, percent of price
        plans = list((v.get("plans") or {}).keys())
        d1 = (mh["members"].get(s) or {}).get("d1") or []
        quiet_run = 0
        for r in reversed(d1):
            if r is None or abs(r) > 0.6 * adr: break
            quiet_run += 1
        rows.append({"s": s, "theme": v.get("th"), "score": score,
                     "parts": [{"k": "strong", "points": p_strong, "max": 25, "why": f"stronger than {round(rs)} in 100 stocks over 3 months"},
                               {"k": "tight", "points": p_tight, "max": 20, "why": f"last 3 days span {coil:.2f} of a normal day's range" + ("; narrowest day in 7 or an inside day" if f.get("nr7") or f.get("insideDay") else "") + ("; base contracting" if (L.get("vcp") or {}).get("contracting") else "")},
                               {"k": "linear", "points": p_lin, "max": 20, "why": "straighter than " + (f"{round(100 * lin)} in 100 liquid stocks" if lin is not None else "not read") + f" (efficiency {f.get('stockEr15')}, up days {round(100 * (f.get('smoothUpShare') or 0))}%)"},
                               {"k": "quiet buying", "points": p_quiet, "max": 20, "why": f"{len(SG[s])} of 5 quiet-buying signs" + (": " + "; ".join(SG[s]) if SG[s] else "")},
                               {"k": "theme", "points": p_theme, "max": 15, "why": (f"{th['theme']}: {th['quiet_n']} of {th['n']} members show quiet buying; {th['strong_pct']}% are strong" if th else "theme too small to judge")}],
                     "last": px, "trigger": round(pivot, 2), "below_adr": round(below_adr, 2), "adr_pct": round(adr, 2), "coil3_adr": round(coil, 2), "linear_pct": None if lin is None else round(100 * lin),
                     "rs63": round(rs, 1), "quiet_signs": len(SG[s]), "sas10": f.get("sas10") or 0,
                     "early_stop_pct": span_pct, "plan_stop_pct": (v.get("plan") or {}).get("stopPct"), "quiet_run": quiet_run,
                     "theme_state": th["state"] if th else None, "adtv_cr": v.get("adtv"),
                     "early_entry_tested": bool("FLAT_BASE_CHEAT" in plans and cheat_cell and cheat_cell.get("verdict") == "KEEP"), "plans": plans})
    rows.sort(key=lambda r: (-r["score"], r["below_adr"]))
    top = rows[:TOP_N]
    # persistence: sessions in a row on the list, from the ledger (one line a session; a rebuild of the same session replaces its line)
    ledger = DATA / "stalk_ledger.jsonl"
    lines = [json.loads(x) for x in ledger.read_text(encoding="utf-8").splitlines() if x.strip()] if ledger.exists() else []
    lines = [x for x in lines if x.get("session") != session]
    prior = sorted(lines, key=lambda x: x["session"])
    for r in top:
        days = 1
        for x in reversed(prior):
            if r["s"] in x.get("names", []): days += 1
            else: break
        r["days_on_list"] = days
    lines.append({"session": session, "names": [r["s"] for r in top], "scores": {r["s"]: r["score"] for r in top}})
    ledger.write_text("\n".join(json.dumps(x) for x in sorted(lines, key=lambda x: x["session"])) + "\n", encoding="utf-8")
    for t in themes.values(): t["stalk_names"] = [r["s"] for r in top if r["theme"] == t["theme"]]
    tlist = sorted(themes.values(), key=lambda t: (not t["state"].startswith("quiet buying, price"), not t["state"].startswith("quiet buying"), -t["quiet_pct"], -t["n"]))
    # replay evidence, when web/tools/stalk_hindcast.py has been run (design/data/stalk_hindcast.json): carried whole, never recomputed here
    hc_path = DATA / "stalk_hindcast.json"; hc = json.loads(hc_path.read_text(encoding="utf-8")) if hc_path.exists() else None
    if hc and "fired_diff" in hc.get("all", {}):
        a = hc["all"]
        word = lambda x: "measured: helps" if x and x["lo"] > 0 else "measured: hurts" if x and x["hi"] < 0 else "measured: no clear effect"
        for k, key in (("strong", "strong"), ("tight", "tight"), ("linear", "linear"), ("quiet buying", "quiet"), ("theme", "theme")):
            EVID[k] = f"firing within 10 sessions: {word(a.get('icf_' + key))} (rank link {a['icf_' + key]['mean']:+.2f}); 10-session move: {word(a.get('ic_' + key))} (rank link {a['ic_' + key]['mean']:+.2f}); replay of {a['days']} sessions"
    out = {"_meta": {"built_by": "web/tools/build_stalk.py", "session": session, "ledger_sessions": len(lines),
                     "note": "Stalk score orders attention among strong stocks still under their trigger. Parts other than 'strong' and theme breadth are untested in this repo. Not a probability; nothing is sized by it.",
                     "sources": ["features.json", "setups.json", "leaders.json", "member_history.json", "edge_book.json"]},
           "regime": book.get("regime"), "evidence": EVID, "hindcast": hc,
           "gates": "liquid (Rs 5 Cr a day or more), 3-month strength 70 or more, last close under its trigger by at most 3 normal days, not stretched more than 1.5 normal days above its 10-day average, normal day between 2% and 9%",
           "early_entry": None if not cheat_cell else {"family": "FLAT_BASE_CHEAT", "name": cheat["name"], "regime": regime, "verdict": cheat_cell.get("verdict"), "mean_net_r": cheat_cell.get("mean_net_r"), "n": cheat_cell.get("n"), "ci_low": cheat_cell.get("ci_low"), "ci_high": cheat_cell.get("ci_high")},
           "counts": {"liquid": len(liquid), "passed_gates": len(rows), "listed": len(top), "themes": len(themes), "themes_quiet_unmoved": sum(1 for t in themes.values() if t["state"].startswith("quiet buying, price"))},
           "theme_cuts": {"quiet_pct_top_quarter": q_hi, "market_move10_pct": mv_med, "rule": "quiet buying = the theme's share of members with 3 or more of 5 quiet-buying signs is in the top quarter of themes (and at least 2 such members); price not moved = the theme's median member rose no more than the median liquid stock over 10 sessions"},
           "sign_cuts": {k: (None if v is None else round(v, 3)) for k, v in CUT.items()}, "sign_rule": "each sign = in the top third of liquid stocks tonight (volume on dips: bottom third)",
           "stocks": top, "themes": tlist}
    (PUB / "stalk.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(out["counts"], "cuts", out["theme_cuts"]["quiet_pct_top_quarter"], out["theme_cuts"]["market_move10_pct"], out["sign_cuts"])
    for r in top: print(f"  {r['score']:3} {r['s']:12} {str(r['theme'])[:26]:26} below {r['below_adr']:.2f} adr {r['adr_pct']:.1f} coil {r['coil3_adr']:.2f} lin {r['linear_pct']} signs {r['quiet_signs']} early stop {r['early_stop_pct']}% plan stop {r['plan_stop_pct']} quiet {r['quiet_run']} cheat {r['early_entry_tested']} | " + " ".join(f"{p['points']}" for p in r['parts']))
    for t in tlist[:10]: print(f"  T {t['theme'][:34]:34} n {t['n']:3} quiet {t['quiet_n']:2} ({t['quiet_pct']}%) move10 {t['move10_pct']} strong {t['strong_pct']}% {t['state']} {t['stalk_names']}")

if __name__ == "__main__":
    main()
