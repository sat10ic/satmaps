"""R3-fix step 1: reproduce the 2022 sim scale bug on A1d/A5a/A5c (analysis only).

Builds the same market data and signals as studies_chop.run(), simulates the three
affected variants for 2022 only, and dumps per-trade detail around the extreme R
values: symbol, entry/exit dates and prices, stop, raw vs adjusted close on both
days, the raw/adjusted scale ratio, and corporate actions inside the window.

Writes design/data/diagnostics/r3_bug_repro_2026-11-07.json.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SAT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
if SAT not in sys.path:
    sys.path.insert(0, SAT)

from tools.research.alpha import data as D
from tools.research.alpha import studies_chop as SC
from tools.research.alpha.panel import load_panel
from tools.research.alpha.sim import simulate_trade

OUT = os.path.join(SAT, "design", "data", "diagnostics", "r3_bug_repro_2026-11-07.json")
VARIANT_IDS = ("A1d", "A5a", "A5c")


def _bar_scales(md, sym, day_str):
    d = md.day.get(day_str)
    if d is None:
        return None
    b = md.bar(sym, d)
    if not b:
        return None
    return {"date": day_str, "rawClose": b["close"], "adjClose": b["adj_close"],
            "rawOpen": b["open"], "adjOpen": b["adj_open"],
            "rawHigh": b["high"], "adjHigh": b["adj_high"],
            "rawLow": b["low"], "adjLow": b["adj_low"],
            "scale": (b["close"] / b["adj_close"]) if b["adj_close"] else None}


def _ca_in_window(md, ca_events, sym, start_day, end_day):
    out = []
    for s, d in ca_events:
        if s != sym:
            continue
        di = md.day.get(d)
        if di is not None and start_day <= di <= end_day:
            out.append(d)
    return out


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    print("building market data...", flush=True)
    md, ca_events = SC.build_market_data()
    ca = SC.ca_index(md, ca_events)
    cal = SC.load_calendar()
    idx = SC.load_index_history()
    flow = SC.load_flow()
    blocks = SC.build_block_events(flow)
    dual, dual_events, block_syms, sponsor_counts = SC.build_sponsorship(flow)
    sector_map = D.load_sector_map()
    ipo_map, ipo_meta = SC.build_ipo_map(md)
    cal_ep = {}
    for r in cal.itertuples(index=False):
        cal_ep[(r.session, "chop_any")] = r.chop_any
    variants = [v for v in SC.load_variants() if v["id"] in VARIANT_IDS]
    p = load_panel(2022)
    p = p[p["session"] >= SC.START]
    enrich = SC.enrich_year(2022, md, p, idx, sector_map, ipo_map, dual, block_syms, cal)
    yr_blocks = blocks[blocks["date"].str[:4] == "2022"] if not blocks.empty else blocks

    report = {"builtAt": SC._now(), "year": 2022, "variants": {}}
    for v in variants:
        sigs = SC.signals_for_variant(enrich, v, dual_events)
        if v["family"] == "A9" and not yr_blocks.empty:
            sigs.extend(SC._a9_signals(md, enrich, v, yr_blocks))
        sigs = [s for s in sigs if cal_ep.get((s.session, "chop_any"), False)]
        for s in sigs:
            s._family = v["family"]
            s._variant = v["id"]
            if s.stop.min_adr is None:
                s.stop.min_adr = 1.0 if v.get("tight_stop") else 0.5
        rows = []
        unfilled = 0
        for s in sigs:
            out = simulate_trade(md, s)
            if not out.get("filled"):
                unfilled += 1
                continue
            ed = md.day.get(out.get("entryDate") or "")
            xd = md.day.get(out.get("exitDate") or "")
            ea = _bar_scales(md, s.symbol, out.get("entryDate") or "")
            xa = _bar_scales(md, s.symbol, out.get("exitDate") or "")
            cas = _ca_in_window(md, ca_events, s.symbol, ed, xd) if ed is not None and xd is not None else []
            excluded = SC.ca_near(ca, s.symbol, ed, xd, 2) if ed is not None and xd is not None else False
            rows.append({
                "symbol": s.symbol, "signalSession": s.session,
                "entryDate": out.get("entryDate"), "exitDate": out.get("exitDate"),
                "entryPrice": out.get("entryPrice"), "initialStop": out.get("initialStop"),
                "exitPrice": out.get("exitPrice"), "exitReason": out.get("exitReason"),
                "rMultiple": out.get("rMultiple"), "netPnl": out.get("netPnl"),
                "daysHeld": out.get("daysHeld"), "tier": s.tier, "adrPct": s.adr_pct,
                "entryBar": ea, "exitBar": xa,
                "windowCA": cas, "caExcluded": bool(excluded),
                "riskPerShare": (out.get("entryPrice") or 0) - (out.get("initialStop") or 0),
                "riskPct": (((out.get("entryPrice") or 0) - (out.get("initialStop") or 0)) / out.get("entryPrice") * 100.0)
                            if out.get("entryPrice") else None,
                "scaleRatioExitVsEntry": (xa["scale"] / ea["scale"]) if ea and xa and ea["scale"] and xa["scale"] else None,
                "stopPlan": {"kind": s.stop.kind, "lookback": s.stop.lookback, "maxAdr": s.stop.max_adr,
                             "minAdr": s.stop.min_adr, "pct": s.stop.pct, "level": s.stop.level},
                "entryKind": s.entry.kind, "entryTrigger": s.entry.trigger,
            })
        rows_filled = [r for r in rows if r.get("rMultiple") is not None]
        clean = [r for r in rows_filled if not r["caExcluded"]]
        rows_ok = sorted(clean, key=lambda r: float(r["rMultiple"]))
        rs = np.array([float(r["rMultiple"]) for r in clean], dtype="float64")
        metrics = {
            "n": int(len(clean)),
            "meanR": float(np.mean(rs)) if len(rs) else None,
            "minR": float(np.min(rs)) if len(rs) else None,
            "maxR": float(np.max(rs)) if len(rs) else None,
            "excludedCA": int(sum(1 for r in rows_filled if r["caExcluded"])),
            "unfilled": int(unfilled),
            "absRgt60": int(sum(1 for r in clean if abs(float(r["rMultiple"])) > 60.0)),
            "riskPctLt01": int(sum(1 for r in clean if r.get("riskPct") is not None and float(r["riskPct"]) < 0.10)),
        }
        report["variants"][v["id"]] = {
            "label": v.get("label"), "nSignals": len(sigs), **metrics,
            "worst25": rows_ok[:25], "best25": list(reversed(rows_ok[-25:])),
            "rowsWithWindowCA": [r for r in clean if r["windowCA"]],
            "symbolsInAbsRgt60": sorted({r["symbol"] for r in clean if abs(float(r["rMultiple"])) > 60.0}),
        }
        print(f"{v['id']}: signals {len(sigs)}; n {len(clean)}, mean {metrics['meanR']}, "
              f"min {metrics['minR']}, max {metrics['maxR']}, excl {metrics['excludedCA']}, "
              f"unfilled {unfilled}, |R|>60 {metrics['absRgt60']}, risk<0.1% {metrics['riskPctLt01']}", flush=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(SC._jsonable(report), fh, indent=1)
    print(OUT)


if __name__ == "__main__":
    raise SystemExit(main())
