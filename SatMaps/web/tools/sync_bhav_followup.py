#!/usr/bin/env python3
"""Bhavcopy follow-up for the cloud copy (12 Nov 2026, owner: "can't you download latest bhavcopy and sync").

What a bhavcopy-only sync can honestly do here. The builders that write triggers and plans (build_setups, build_leaders,
market_state, build_today) need the monorepo's price-and-index store, so the payload set stays on its own session. This tool
adds two things on top of it, from NSE's public daily file (sec_bhavdata_full_DDMMYYYY.csv) alone:

  bars/<SYMBOL>.json   real daily open/high/low/close/volume with 20- and 50-day averages for every name on the desk lists
                       (watch list, next in line, past zone, stalk list), so their charts are candles, not close-to-close bars.
  followup.json        for the same names, each session AFTER the payload session: close, range, and what it means against
                       the list's own levels (closed strong above the trigger, inside / past the buy zone, closed under the stop).

Prices are raw (not adjusted for splits or bonuses): a corporate action inside the window would show as a gap; the output says so.
Usage: BHAV=<folder of bhavcopy csv files> python web/tools/sync_bhav_followup.py
Download (public file, one a session): https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_DDMMYYYY.csv
"""
import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bhav_store as B

ROOT = Path(__file__).resolve().parents[2]
PUB = ROOT / "web" / "public" / "data"
BARS_N = 250

def sma(xs, n):
    out, s = [], 0.0
    for i, x in enumerate(xs):
        s += x
        if i >= n: s -= xs[i - n]
        out.append(round(s / n, 2) if i >= n - 1 else None)
    return out

def main():
    cv = json.loads((PUB / "conviction.json").read_text(encoding="utf-8")); base = cv["_meta"]["session"]
    # the stalk list graded is the one made on the base session (kept in design/data/stalk_lists/), not tonight's fresh list
    snap = ROOT / "design" / "data" / "stalk_lists" / f"{base}.json"; live = json.loads((PUB / "stalk.json").read_text(encoding="utf-8"))
    sk = json.loads(snap.read_text(encoding="utf-8")) if snap.exists() else live if live.get("_meta", {}).get("session") == base else {"stocks": []}
    names = {}
    for lst, key in (("watch list", "focus"), ("next in line", "bench"), ("past its buy zone", "past_zone")):
        for r in cv.get(key) or []: names.setdefault(r["s"], {"list": lst, "trigger": r["trigger"], "max_buy": r["max_buy"], "stop": r["stop"], "base_close": r["last"]})
    for r in sk.get("stocks") or []:
        names.setdefault(r["s"], {"list": "stalk list", "trigger": r["trigger"], "max_buy": None, "stop": None, "base_close": r["last"], "early_stop_pct": r["early_stop_pct"]})
    ss = B.sessions()
    if not ss: raise SystemExit("no bhavcopy files under BHAV=" + B.BHAV)
    extra = [r["s"] for r in live.get("stocks") or [] if r["s"] not in names]      # tonight's fresh stalk names: candles only, no follow-up row
    hist = {s: [] for s in list(names) + extra}
    for d, path in ss:
        for row in B.rows(path):
            if row.get("sym") in hist and row.get("ser") in ("EQ", "BE") and None not in (row.get("o"), row.get("h"), row.get("l"), row.get("c")):
                hist[row["sym"]].append((d, row["o"], row["h"], row["l"], row["c"], row.get("v"), row.get("dp")))
    (PUB / "bars").mkdir(exist_ok=True)
    after = [d for d, _ in ss if d > base]
    out_rows, n_bars = [], 0
    for s in list(names) + extra:
        meta = names.get(s); h = sorted(set(hist[s]))
        if len(h) < 30: continue
        closes = [x[4] for x in h]; m20, m50 = sma(closes, 20), sma(closes, 50)
        cut = h[-BARS_N:]; k = len(h) - len(cut)
        (PUB / "bars" / f"{s}.json").write_text(json.dumps({"d": [x[0] for x in cut], "o": [x[1] for x in cut], "h": [x[2] for x in cut], "l": [x[3] for x in cut], "c": [x[4] for x in cut], "v": [x[5] for x in cut],
                                                             "ma20": m20[k:], "ma50": m50[k:], "source": "NSE sec_bhavdata_full (raw, not adjusted for corporate actions)", "asof": h[-1][0]}), encoding="utf-8")
        n_bars += 1
        if meta is None: continue
        days = []
        for d, o, hi, lo, c, v, dp in h:
            if d <= base: continue
            top30 = hi > lo and (c - lo) / (hi - lo) >= 0.7
            ev = []
            if c >= meta["trigger"] and top30: ev.append("closed strong above the trigger")
            elif c >= meta["trigger"]: ev.append("closed above the trigger, not near the day's high")
            elif hi >= meta["trigger"]: ev.append("poked above the trigger intraday, closed back under")
            if meta["stop"] is not None and c < meta["stop"]: ev.append("closed under the stop")
            days.append({"d": d, "o": o, "h": hi, "l": lo, "c": c, "deliv_pct": dp, "close_in_range": None if hi <= lo else round((c - lo) / (hi - lo), 2), "events": ev})
        if not days: continue
        last = days[-1]["c"]
        zone = "under the trigger" if last < meta["trigger"] else "past the buy zone" if meta["max_buy"] is not None and last > meta["max_buy"] else "inside the buy zone" if meta["max_buy"] is not None else "above the trigger"
        stopped = any("closed under the stop" in d["events"] for d in days)
        fired = next((d["d"] for d in days if "closed strong above the trigger" in d["events"]), None)
        was_under = meta["base_close"] < meta["trigger"]
        status = ("stopped: closed under the stop" if stopped else (f"triggered on {fired}" + ("" if last >= meta["trigger"] else ", back under the trigger")) if fired and was_under
                  else "above the trigger on a weak close" if was_under and last >= meta["trigger"] else zone)
        out_rows.append({"s": s, **meta, "last": last, "move_pct": round((last / meta["base_close"] - 1) * 100, 2), "zone_now": zone, "status": status, "fired_on": fired, "stopped": stopped, "days": days})
    order = {"watch list": 0, "next in line": 1, "stalk list": 2, "past its buy zone": 3}
    out_rows.sort(key=lambda r: (order[r["list"]], -r["move_pct"]))
    doc = {"_meta": {"built_by": "web/tools/sync_bhav_followup.py", "base_session": base, "sessions_after": after, "asof": ss[-1][0], "history_sessions": len(ss),
                     "note": "Follow-up from NSE's public daily file only. The lists themselves are still the base session's; triggers, stops and scores are not rebuilt here. Raw prices, not adjusted for corporate actions."},
           "counts": {"names": len(out_rows), "bars_files": n_bars, "triggered": sum(1 for r in out_rows if r["status"].startswith("triggered")),
                      "by_list": {k: {"n": sum(1 for r in out_rows if r["list"] == k), "triggered": sum(1 for r in out_rows if r["list"] == k and r["status"].startswith("triggered")), "stopped": sum(1 for r in out_rows if r["list"] == k and r["stopped"]),
                                      "up": sum(1 for r in out_rows if r["list"] == k and r["move_pct"] > 0)} for k in ("watch list", "next in line", "stalk list", "past its buy zone")}, "stopped": sum(1 for r in out_rows if r["stopped"])},
           "rows": out_rows}
    (PUB / "followup.json").write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print(doc["_meta"]["base_session"], "->", doc["_meta"]["asof"], after, doc["counts"])
    for r in out_rows: print(f"  {r['list']:18} {r['s']:12} {r['base_close']:>9} -> {r['last']:>9} {r['move_pct']:+6.2f}%  trig {r['trigger']:<9} {r['status']}")

if __name__ == "__main__":
    main()
