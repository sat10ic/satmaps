"""Phase 1 pre-check: run the intraday gate day by day over the collector's 5-minute CSVs.

This is a contract and mechanics check (closed bars only, no look-ahead, missing bars, VWAP from bars.py, circuit
flags, atomic writes, Arms A/B/C, settlement). It is NEVER the registered read: the symbol list is fixed for every
day (chosen later than most of those days), seasoned_days is not known per day, there is no live depth or band,
and the registration md5 is frozen only before live Day 1 (Phase 2). Any paired figure it prints is descriptive.

Per day, everything the engine is given comes from bars before that day (previous close, ADR20, 20-session volume
curve, breadth set, 5-session breadth change) or from that day's bars one closed bar at a time.

Usage (owner's machine; the bars live in design/data/intraday/5m):
  python tools/intraday/replay.py --since 2026-09-01 --until 2026-11-20 --shortlist web/public/data/intraday_shortlist.json
  python tools/intraday/replay.py --since 2026-09-01 --until 2026-11-20 --symbols top50.txt --lookahead-check
Stdlib only. No network. No orders.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE.parent) not in sys.path:
    sys.path.insert(0, str(_HERE.parent))
from intraday import bars as B  # noqa: E402
from intraday import gate_config as G  # noqa: E402
from intraday import paper_ledger_intraday as L  # noqa: E402
from intraday.gate_adapter import CsvReplayAdapter, daily_from_bars, slot_ends  # noqa: E402
from intraday.gate_engine import GateEngine  # noqa: E402
from intraday.shortlist_export import pooled_shape, slot_medians  # noqa: E402

OUT_ROOT = B.DATA_ROOT / "gate_replay"
INDEX = ("NIFTY", "MIDCAP")


def store_symbols(root, tf="5m"):
    d = Path(root) / tf
    return sorted(p.name for p in d.iterdir() if p.is_dir()) if d.exists() else []


def adr20(prior: list):
    """stalk_core's ADR: mean(high / low - 1) over the last 20 sessions (here from collected bars)."""
    last = prior[-20:]
    if len(last) < 20 or any(r["low"] <= 0 for r in last):
        return None
    return sum(r["high"] / r["low"] - 1 for r in last) / 20


def median20(prior: list, key: str):
    vals = sorted(r[key] for r in prior[-20:])
    if len(vals) < 20:
        return None
    return (vals[9] + vals[10]) / 2


def breadth50(daily: dict, day: date):
    """Share of store stocks whose close on `day` is above their 50-session average (a store proxy of the daily breadth)."""
    n = up = 0
    for sym, rows in daily.items():
        if sym in INDEX:
            continue
        idx = [i for i, r in enumerate(rows) if r["day"] == day]
        if not idx or idx[0] < 49:
            continue
        i = idx[0]
        ma = sum(r["close"] for r in rows[i - 49:i + 1]) / 50
        n += 1
        up += rows[i]["close"] > ma
    return 100.0 * up / n if n >= 20 else None


def day_shortlist(day: date, symbols: dict, daily: dict, bars: dict, sessions: list) -> dict:
    """The shortlist the engine would have had on the evening before `day`, from bars before `day` only."""
    cands, skipped = [], []
    curves = {}
    for sym in symbols:
        prior = [r for r in daily.get(sym, []) if r["day"] < day]
        a = adr20(prior)
        if not prior or a is None:
            skipped.append({"symbol": sym, "reason": "fewer than 20 sessions of collected bars before this day"})
            continue
        curves[sym] = slot_medians(sym, bars[sym], day)
        turn = median20(prior, "turnover_rs")
        cands.append({"symbol": sym, "lane": symbols[sym], "side": "buy", "seasoned_days": None,
                      "prev_close": prior[-1]["close"], "adr20_pct": a,
                      "median_20d_turnover_cr": turn / 1e7 if turn else None,
                      "median_20d_volume": median20(prior, "volume"),
                      "upper_circuit_price": None, "lower_circuit_price": None})
    shape = pooled_shape(curves)
    for c in cands:
        cur = curves.get(c["symbol"])
        if cur:
            c["slot_median_cum_vol"], c["relvol_basis"] = cur, "own_20_sessions"
        elif shape and c["median_20d_volume"]:
            c["slot_median_cum_vol"] = {k: v * c["median_20d_volume"] for k, v in shape.items()}
            c["relvol_basis"] = "pooled_shape_x_median_volume"
        else:
            c["slot_median_cum_vol"], c["relvol_basis"] = None, "none"
    ranked = []
    for sym, rows in daily.items():
        prior = [r for r in rows if r["day"] < day]
        t = median20(prior, "turnover_rs") if sym not in INDEX else None
        if t:
            ranked.append((-t, sym, prior[-1]["close"]))
    ranked.sort()
    breadth_set = [{"symbol": s, "prev_close": pc} for _, s, pc in ranked[:G.BREADTH_TOP_N]]
    prev = [s for s in sessions if s < day]
    b5 = None
    if len(prev) >= 6:
        b_now, b_then = breadth50(daily, prev[-1]), breadth50(daily, prev[-6])
        if b_now is not None and b_then is not None:
            b5 = b_now - b_then
    return {"trade_date": str(day), "candidates": cands, "skipped": skipped, "breadth_set": breadth_set,
            "market_context": {"breadth_5d_surge_flag": None if b5 is None else b5 > G.BREADTH_5D_SURGE_PTS,
                               "breadth_change_5_sessions_pts": b5}}


def run_day(day, sl, bars_root, ledger=None, positions=(), cutoff=None, bench="NIFTY", bench_prev=None, preloaded=None):
    syms = [c["symbol"] for c in sl["candidates"]]
    prev_close = {c["symbol"]: c["prev_close"] for c in sl["candidates"]}
    prev_close.update({b["symbol"]: b["prev_close"] for b in sl["breadth_set"]})
    ad = CsvReplayAdapter(day, syms, prev_close, [b["symbol"] for b in sl["breadth_set"]], bench, bench_prev,
                          root=bars_root, cutoff_end=cutoff, preloaded=preloaded)
    eng = GateEngine(sl, ad, day, ledger=ledger, positions=positions)
    ends = [e for e in slot_ends(day) if cutoff is None or e <= cutoff]
    payloads = eng.run_day(ends)
    return eng, ad, payloads


def lookahead_check(day, sl, bars_root, events, bench, bench_prev, preloaded=None) -> list:
    """Re-run the day with every bar after each trigger hidden; the trigger must be identical."""
    out = []
    for e in events:
        if e["kind"] != "ACTIONABLE_ENTRY":
            continue
        t = datetime.fromisoformat(e["bar_end_ist"])
        eng, _, _ = run_day(day, sl, bars_root, cutoff=t, bench=bench, bench_prev=bench_prev, preloaded=preloaded)
        twin = [x for x in eng.events if x["kind"] == "ACTIONABLE_ENTRY" and x["symbol"] == e["symbol"]]
        same = bool(twin) and twin[0]["bar_end_ist"] == e["bar_end_ist"] and twin[0]["signals"] == e["signals"]
        out.append({"day": str(day), "symbol": e["symbol"], "bar_end_ist": e["bar_end_ist"], "identical": same})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Phase 1 pre-check replay of the intraday gate (never the registered read)")
    ap.add_argument("--since", required=True)
    ap.add_argument("--until", required=True)
    ap.add_argument("--shortlist", help="intraday_shortlist.json: symbols and lanes (gate lanes only)")
    ap.add_argument("--symbols", help="comma list or a .txt file, one symbol a line (lane LEADER_SEASONED)")
    ap.add_argument("--bars-root", default=str(B.DATA_ROOT))
    ap.add_argument("--bench", default="NIFTY")
    ap.add_argument("--out-dir")
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--lookahead-check", action="store_true")
    a = ap.parse_args(argv)
    since, until = date.fromisoformat(a.since), date.fromisoformat(a.until)
    root = Path(a.bars_root)
    symbols = {}
    if a.shortlist:
        for c in json.load(open(a.shortlist, encoding="utf-8"))["candidates"]:
            if c["lane"] in G.GATE_LANES:
                symbols[c["symbol"]] = c["lane"]
    if a.symbols:
        names = Path(a.symbols).read_text().split() if a.symbols.endswith(".txt") else a.symbols.split(",")
        for s in names:
            symbols.setdefault(s.strip().upper(), "LEADER_SEASONED")
    if not symbols:
        ap.error("give --shortlist or --symbols")
    store = store_symbols(root)
    if not store:
        print(f"no collected bars under {root / '5m'}: run tools/intraday/collect.py on the owner's machine first")
        return 2
    out_dir = Path(a.out_dir) if a.out_dir else OUT_ROOT / f"{since}_{until}"
    if out_dir.exists():
        if not a.overwrite:
            print(f"{out_dir} exists: pass --overwrite to replace this pre-check run")
            return 2
        shutil.rmtree(out_dir)
    lo = since - timedelta(days=120)
    load_syms = sorted(set(store) | set(symbols))
    bars = {s: B.load("5m", s, lo, until + timedelta(days=100), root) for s in load_syms}
    daily = {s: daily_from_bars(s, bars[s]) for s in load_syms}
    cal_src = a.bench if daily.get(a.bench) else max(daily, key=lambda s: len(daily[s]))
    sessions = [r["day"] for r in daily[cal_src]]
    days = [d for d in sessions if since <= d <= until]
    ledger = L.IntradayLedger(out_dir / "paper_ledger_intraday_replay.json", kind="replay_precheck")
    states, events, la, skipped, summaries = Counter(), [], [], [], {}
    basis, breadth_unknown, bench_basis, missing = Counter(), 0, Counter(), 0
    for d in days:
        sl = day_shortlist(d, symbols, daily, bars, sessions)
        skipped += [{"day": str(d), **s} for s in sl["skipped"]]
        if not sl["candidates"]:
            continue
        bprior = [r for r in daily.get(a.bench, []) if r["day"] < d]
        bench_prev = bprior[-1]["close"] if bprior else None
        open_pos = [r for r in ledger.rows if r["arm"] == L.ARM_A and r["status"] == L.OPEN]
        eng, ad, payloads = run_day(d, sl, root, ledger, open_pos, bench=a.bench, bench_prev=bench_prev, preloaded=bars)
        for p in payloads:
            breadth_unknown += p["live_vwap_breadth"] is None and p["market_veto"] is not None
            if p["market_veto"] is not None:
                bench_basis[str(p["benchmark_basis"])] += 1
            for r in p["rows"]:
                states[r["state"]] += 1
                missing += bool(r["missing_bar"])
        for c in sl["candidates"]:
            basis[c["relvol_basis"]] += 1
        events += [{"day": str(d), **e} for e in eng.events]
        summaries[str(d)] = eng.day_summary()
        ledger.set_audit_day1(str(d), summaries[str(d)])
        if a.lookahead_check:
            la += lookahead_check(d, sl, root, eng.events, a.bench, bench_prev, preloaded=bars)
    # settlement from collected bars: Day 1 and the 20/60-session holds where the store reaches that far
    for r in list(ledger.rows):
        s = summaries.get(r["trade_date"], {}).get(r["symbol"])
        if not s:
            continue
        low = s.get("low_after_fill") if r["arm"] == L.ARM_A else s["low"]
        if low is None:
            continue
        later = [x for x in daily[r["symbol"]] if x["day"] > date.fromisoformat(r["trade_date"])]
        ledger.settle(r["id"], low, {k: s[k] for k in ("high", "low", "close", "close_strength", "top30")}, later)
    ledger.save()
    rows = ledger.rows
    circuit_unchecked = sum(1 for e in events if e["kind"] == "ACTIONABLE_ENTRY" and not e.get("circuit_checked"))
    report = {
        "kind": "PHASE 1 PRE-CHECK - not the registered read",
        "why_not_a_read": ["one symbol list for every day, chosen later than most days (selection look-ahead)",
                           "seasoned_days not known per day in replay", "no live depth or price band (circuit check skipped and flagged)",
                           "previous close = last continuous 5-minute bar, not the exchange close",
                           "the registration md5 is frozen on the owner's machine before live Day 1 (Phase 2)"],
        "range": [str(since), str(until)], "sessions": len(days), "symbols": sorted(symbols),
        "states_bar_count": dict(states), "events": dict(Counter(e["kind"] for e in events)),
        "missing_bars_carried": missing, "breadth_unknown_bars": breadth_unknown, "benchmark_basis_bars": dict(bench_basis),
        "relvol_basis_symbol_days": dict(basis), "actionable_without_circuit_check": circuit_unchecked,
        "rows_by_arm": dict(Counter(r["arm"] for r in rows)), "rows_finished": sum(r["status"] == L.FINISHED for r in rows),
        "lookahead_check": {"checked": len(la), "identical": sum(x["identical"] for x in la),
                            "failures": [x for x in la if not x["identical"]]} if a.lookahead_check else None,
        "descriptive_only": {str(h): {m: L.read(rows, h, m) for m in ("net_r_itemised", "net_r_flat")} for h in G.HOLD_SESSIONS},
        "close_strength": L.close_strength_rates(rows, ledger.data["audit"]),
        "skipped_symbol_days": len(skipped), "config": G.snapshot(),
    }
    L.atomic_write_json(out_dir / "precheck_report.json", report)
    L.atomic_write_json(out_dir / "events.json", events)
    print(f"pre-check written to {out_dir} ({len(days)} sessions, {len(events)} events). Not the registered read.")
    if a.lookahead_check and report["lookahead_check"]["failures"]:
        print("LOOK-AHEAD CHECK FAILED: see precheck_report.json")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
