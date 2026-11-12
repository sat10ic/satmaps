"""Conviction list: the few names worth watching tomorrow, each with a confidence score built only from
components that have measured evidence, and a plain instruction (what to watch, where it is wrong, when to drop it).

Runs on the cloud copy and locally. Reads:
  web/public/data/edge_book.json   (build_edge_book.py: setup families with after-cost edge in tonight's regime)
  web/public/data/setups.json      (tonight's plans: trigger, stop, close location, liquidity, theme, leader flag)
  web/public/data/features.json    (rs63, rs21, rsAccelerating)
  design/data/track_record_full.json (days a name has sat in the top 20 of the daily list)
Writes web/public/data/conviction.json and appends tonight's list to design/data/conviction_ledger.jsonl so the
score can be graded against outcomes later. No rank, rule or size elsewhere is changed.

Why these components (evidence, all on file):
  setup edge     design/data/EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json: after-cost net R by family x regime, 2020+.
  strong close   design/ENGINE_CORE_AUDIT_2026-09-27.md s2: the close-entry cells made +0.291 R at the close, +0.013 R next open.
  group          design/data/factor_ic_2026-10-26_v2.json: theme breadth IC10 +0.029 / +0.020 (t_nw 2.2 / 1.9) in two periods.
  strong not chased  same file: RS63 IC10 +0.029 / +0.021; RS acceleration -0.026 / -0.032 (t_nw -2.1 / -2.3);
                 theme leader -0.019 / -0.021 (t_nw -2.4 / -2.1). Strong over 3 months, not the leader, not just accelerated.
  freshness      design/data/track_record_full.json, 132 sessions: names 5+ days in the top 20 lagged the list by
                 1.73% over 10 sessions (CI90 -3.61 to -0.14, n 111); the tool's own rank 1-5 had no excess (-0.01%).
The composite itself is NOT backtested (per-trade features were not stored historically); the ledger fixes that forward.
"""
import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "design" / "data"
PUB = ROOT / "web" / "public" / "data"
FOCUS_N, BENCH_N, EXPIRE_SESSIONS, STALE_DAYS = 5, 7, 5, 5


def load(p):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def top20_streaks(session):
    """Consecutive sessions (ending tonight) a symbol has been ranked 1-20 on the daily list, any family."""
    tr = load(DATA / "track_record_full.json")
    if not tr:
        return {}, None
    hist = tr["history"]
    ci = {c: i for i, c in enumerate(hist["entry_cols"])}
    days = sorted((d for d in hist["days"] if d["n_entries"] > 0 and d["d"] <= session), key=lambda d: d["d"])
    prev = {}
    for d in days:
        cur = {}
        for e in d["entries"]:
            s, rank = (e.get("s"), e.get("rank")) if isinstance(e, dict) else (e[ci["s"]], e[ci["rank"]])
            if rank is not None and rank <= 20 and s not in cur:
                cur[s] = prev.get(s, 0) + 1
        prev = cur
    return prev, (days[-1]["d"] if days else None)


def theme_breadth(stocks, feats):
    """Share of a theme's liquid members beating the median stock over 21 sessions (rs21 >= 50); themes of 5+ only.
    Assumption: a proxy for the study's theme-breadth factor, whose exact member rule is not in the payloads."""
    by = collections.defaultdict(list)
    for sym, s in stocks.items():
        f = feats.get(sym) or {}
        if (s.get("adtv") or 0) >= 5 and f.get("rs21") is not None and s.get("th"):
            by[s["th"]].append(f["rs21"] >= 50)
    return {th: round(100 * sum(v) / len(v)) for th, v in by.items() if len(v) >= 5}


def main():
    book = load(PUB / "edge_book.json")
    setups = load(PUB / "setups.json")
    feats = (load(PUB / "features.json") or {}).get("stocks") or {}
    if not book or not setups:
        raise SystemExit("edge_book.json and setups.json are required (run build_edge_book.py first)")
    session = setups.get("session")
    regime = (book.get("regime") or {}).get("label")
    stocks = setups.get("stocks") or {}
    streaks, streak_asof = top20_streaks(session)
    breadth = theme_breadth(stocks, feats)

    rows = {}
    for fam in book["families"]:
        cell = (fam["by_regime"] or {}).get(regime) or {}
        if fam["tonight_word"] != "edge here":
            continue
        lo = cell.get("ci_low") or 0
        edge_pts = 35 if lo >= 0.25 else 28 if lo >= 0.10 else 22 if lo >= 0.05 else 16
        for sym, s in stocks.items():
            if s.get("hard") or (s.get("adtv") or 0) < 5:
                continue
            for plan_key, plan in (s.get("plans") or {}).items():
                if not isinstance(plan, dict):
                    continue
                if {"IPO_SETUP": "IPO", "IPO_BREAKOUT": "IPO", "EP_EVENT": "EP", "EP_DELAYED": "EP", "EP_AHEAD": "EP"}.get(plan_key, plan_key) != fam["family"]:
                    continue
                pivot, stop, past, px, dcr = plan.get("pivot"), plan.get("stop"), plan.get("pastAdr"), s.get("px"), s.get("dcr")
                if None in (pivot, stop, past, px) or stop >= pivot:
                    continue
                closed_strong = px >= pivot and 0 <= past <= 1.0 and (dcr or 0) >= 0.7
                at = plan.get("state") == "at" and -0.5 <= past < 0
                if not (closed_strong or at):
                    continue  # too far below, or already more than one normal day past the trigger
                f = feats.get(sym) or {}
                parts = []
                parts.append(("setup edge", edge_pts, f"{fam['name']} in a {regime} market: {cell.get('mean_net_r'):+.2f} R a trade after costs, {cell.get('n')} trades since 2020"))
                if closed_strong:
                    parts.append(("strong close", 20, f"closed above the trigger in the top {round(100 * (1 - dcr))}% of the day's range"))
                elif (dcr or 0) >= 0.7:
                    parts.append(("strong close", 10, "closed near the day's high, just under the trigger"))
                else:
                    parts.append(("strong close", 5, "at the trigger, did not close near the day's high"))
                tb = breadth.get(s.get("th"))
                parts.append(("group", 6 if tb is None else 15 if tb >= 60 else 9 if tb >= 45 else 3,
                              "group too small to judge" if tb is None else f"{tb} in 100 of {s.get('th')} names beat the median stock this month"))
                rs63 = f.get("rs63")
                pts = (8 if (rs63 or 0) >= 80 else 5 if (rs63 or 0) >= 60 else 0) + (4 if f.get("rsAccelerating") is False else 0) + (3 if s.get("leader") is False else 0)
                why = [f"stronger than {round(rs63)} in 100 stocks over 3 months" if rs63 is not None else "3-month strength not read"]
                why.append("not a fresh spike" if f.get("rsAccelerating") is False else "just accelerated (chased names lag)")
                why.append("not its group's leader" if s.get("leader") is False else "its group's leader (leaders lag the second line)")
                parts.append(("strong, not chased", pts, "; ".join(why)))
                stop_adr = plan.get("stopAdr")
                rpts = (6 if stop_adr is not None and stop_adr <= 1.0 else 3 if stop_adr is not None and stop_adr <= 1.5 else 0) + (4 if (s.get("adtv") or 0) >= 20 else 2)
                parts.append(("clean risk", rpts, f"stop {plan.get('stopPct')}% away ({stop_adr} normal days); trades Rs {s.get('adtv')} Cr a day"))
                days = streaks.get(sym, 0)
                fpts = -10 if days >= STALE_DAYS else 5 if days <= 2 else 0
                parts.append(("freshness", fpts, f"{days} session{'s' if days != 1 else ''} in the top 20 of the daily list" + ("; stale calls lagged" if days >= STALE_DAYS else "")))
                score = max(0, min(100, sum(p[1] for p in parts)))
                adr = s.get("adr") or 0
                max_chase = round(pivot * (1 + 0.5 * adr / 100), 2)
                # zone: where the last close sits against the buy zone (trigger to max_chase). "past" = the tested entry (today's close)
                # is gone and the price is above what may still be bought: the plan becomes "wait for a pullback", never "chase".
                zone = "before" if px < pivot else "in" if px <= max_chase else "past"
                if zone == "past":
                    watch = f"Closed strong above {pivot:g} today and already past {max_chase:g}: the tested entry was today's close. Do not chase. It is a buy again only on a strong close back inside {pivot:g} to {max_chase:g}."
                elif closed_strong:
                    watch = f"Closed strong above {pivot:g} today: that close was the entry. If you missed it, buy only on a later strong close that is still under {max_chase:g}; do not buy the open."
                else:
                    watch = f"Near 3:15 pm, buy only if it is above {pivot:g} and near the day's high. An intraday poke that fades is not a signal."
                row = {"s": sym, "family": fam["family"], "setup": fam["name"], "plan": plan_key, "score": score,
                       # high needs the strong close itself: that is where the measured edge sits
                       "confidence": "high" if score >= 85 and closed_strong else "medium" if score >= 70 else "low",
                       "past_adr": past, "zone": zone,
                       "parts": [{"k": k, "points": p, "why": w} for k, p, w in parts],
                       "trigger": pivot, "stop": stop, "last": px, "max_buy": max_chase, "risk_per_share": round(pivot - stop, 2),
                       "stop_pct": plan.get("stopPct"), "state": "closed strong" if closed_strong else "at trigger",
                       "theme": s.get("th"), "days_in_top20": days, "adtv_cr": s.get("adtv"),
                       "watch": watch,
                       "wrong": f"Out if it closes below {stop:g}.",
                       "drop": f"Drop the idea after {EXPIRE_SESSIONS} sessions without a strong close above the trigger.",
                       "manage": "Once a close is 1R up, trail the stop under the lowest low of the last 3 finished days. No early sale, no move to breakeven."}
                if sym not in rows or row["score"] > rows[sym]["score"]:
                    rows[sym] = row

    # ties: the strong close first, then the entry nearest its trigger, then the tighter stop
    ranked = sorted(rows.values(), key=lambda r: (-r["score"], r["state"] != "closed strong", abs(r["past_adr"]), r["stop_pct"] or 99))
    # 12 Nov 2026: the watch list is what can still be acted on. A name that closed past its buy zone keeps its score (the evidence
    # is unchanged) but moves to its own list with a wait-for-a-pullback plan; ranking it first told a late reader to chase.
    actionable, past_zone = [r for r in ranked if r["zone"] != "past"], [r for r in ranked if r["zone"] == "past"]
    focus, bench = actionable[:FOCUS_N], actionable[FOCUS_N:FOCUS_N + BENCH_N]
    out = {
        "_meta": {"built_by": "web/tools/build_conviction.py", "session": session, "streak_asof": streak_asof,
                  "note": "Confidence is a 0-100 sum of evidence-backed components, not a probability. The composite is not backtested; conviction_ledger.jsonl grades it forward.",
                  "sources": ["web/public/data/edge_book.json", "web/public/data/setups.json", "web/public/data/features.json", "design/data/track_record_full.json", "design/data/factor_ic_2026-10-26_v2.json"]},
        "regime": book.get("regime"), "special_session": book.get("special_session"),
        "components": [{"k": "setup edge", "max": 35}, {"k": "strong close", "max": 20}, {"k": "group", "max": 15},
                       {"k": "strong, not chased", "max": 15}, {"k": "clean risk", "max": 10}, {"k": "freshness", "max": 5, "min": -10}],
        "bands": {"high": 85, "medium": 70, "high_needs": "a strong close above the trigger"},
        "counts": {"considered": len(ranked), "high": sum(1 for r in ranked if r["confidence"] == "high"),
                   "medium": sum(1 for r in ranked if r["confidence"] == "medium"), "low": sum(1 for r in ranked if r["confidence"] == "low")},
        "focus": focus, "bench": bench, "past_zone": past_zone[:BENCH_N],
        "zone_counts": {"before": sum(1 for r in ranked if r["zone"] == "before"), "in": sum(1 for r in ranked if r["zone"] == "in"), "past": len(past_zone)},
        "zone_rule": "before = last close under the trigger; in = between the trigger and the buy-up-to price (trigger + half a normal day); past = above it. The watch list and next-in-line hold only before and in.",
        "rank_finding": {"text": "The daily list's own rank 1-5 beat the rest of the list by -0.01% over 10 sessions (CI90 -0.42 to +0.40), and names 5+ days in the top 20 lagged by 1.73%.",
                         "source": "design/data/track_record_full.json, 132 sessions, day-block bootstrap"},
    }
    (PUB / "conviction.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    ledger = DATA / "conviction_ledger.jsonl"
    seen = {json.loads(line).get("session") for line in ledger.open(encoding="utf-8")} if ledger.exists() else set()
    if session not in seen:
        with ledger.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"session": session, "regime": regime, "focus": [{k: r[k] for k in ("s", "family", "score", "confidence", "state", "trigger", "stop", "last")} for r in focus],
                                 "bench": [{k: r[k] for k in ("s", "family", "score", "state", "trigger", "stop", "last")} for r in bench]}) + "\n")
    print("considered", len(ranked), out["counts"])
    for r in focus + bench:
        print(f"  {r['score']:3} {r['confidence']:6} {r['s']:12} {r['setup']:22} {r['state']:13} trig {r['trigger']:<9} stop {r['stop']:<9} last {r['last']:<9} top20 days {r['days_in_top20']} | " + ", ".join(f"{p['k']} {p['points']}" for p in r["parts"]))


if __name__ == "__main__":
    main()
