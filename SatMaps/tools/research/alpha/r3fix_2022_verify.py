"""R3-fix step 4: 2022-only before/after for A1d/A5a/A5c (fast verification).

Reads the rejected draft JSON and the pre-fix repro dump, then reruns the three
affected variants on E4_2022 with the fixed simulator and the anomaly guard.
Writes design/data/diagnostics/r3_2022_before_after_2026-11-07.json and preserves
the rejected 2022-only draft as chop_edge_studies_2026-11-04_rejected_2022only.json.
"""
from __future__ import annotations

import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SAT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
if SAT not in sys.path:
    sys.path.insert(0, SAT)

from tools.research.alpha import data as D
from tools.research.alpha import studies_chop as SC
from tools.research.alpha.panel import load_panel

DRAFT = os.path.join(SC.DIAG, "chop_edge_studies_2026-11-04.json")
DRAFT_COPY = os.path.join(SC.DIAG, "chop_edge_studies_2026-11-04_rejected_2022only.json")
REPRO = os.path.join(SC.DIAG, "r3_bug_repro_2026-11-07.json")
OUT = os.path.join(SC.DIAG, "r3_2022_before_after_2026-11-07.json")
VARIANT_IDS = ("A1d", "A5a", "A5c")


def _draft_stats():
    d = json.load(open(DRAFT, encoding="utf-8"))
    out = {}
    for v in d.get("variants", []):
        if v["id"] in VARIANT_IDS:
            m = v.get("metrics") or {}
            out[v["id"]] = {"source": "rejected draft (2022-only run, generated 2026-11-05T06:26)",
                            "n": m.get("n"), "meanR": m.get("meanR"), "minR": m.get("minR"),
                            "maxR": m.get("maxR"), "excludedCA": m.get("excludedCA"),
                            "anomalies": None}
    return out


def _repro_stats():
    d = json.load(open(REPRO, encoding="utf-8"))
    out = {}
    for vid in VARIANT_IDS:
        b = d["variants"][vid]
        out[vid] = {"source": "current HEAD rerun before this fix (same 2022 slice)",
                    "n": b.get("n"), "meanR": b.get("meanR"), "minR": b.get("minR"),
                    "maxR": b.get("maxR"), "excludedCA": b.get("excludedCA"),
                    "anomalies": b.get("absRgt60"), "riskPctLt01": b.get("riskPctLt01")}
    return out


def main():
    if os.path.exists(DRAFT) and not os.path.exists(DRAFT_COPY):
        shutil.copyfile(DRAFT, DRAFT_COPY)
    draft = _draft_stats()
    before = _repro_stats()
    print("building market data...", flush=True)
    md, ca_events = SC.build_market_data()
    ca = SC.ca_index(md, ca_events)
    cal = SC.load_calendar()
    idx = SC.load_index_history()
    flow = SC.load_flow()
    blocks = SC.build_block_events(flow)
    dual, dual_events, block_syms, _ = SC.build_sponsorship(flow)
    sector_map = D.load_sector_map()
    ipo_map, _ = SC.build_ipo_map(md)
    cal_ep = {(r.session, "chop_any"): r.chop_any for r in cal.itertuples(index=False)}
    variants = [v for v in SC.load_variants() if v["id"] in VARIANT_IDS]
    p = load_panel(2022)
    p = p[p["session"] >= SC.START]
    enrich = SC.enrich_year(2022, md, p, idx, sector_map, ipo_map, dual, block_syms, cal)
    del p
    after, anomalies = {}, {}
    for v in variants:
        sigs = SC.signals_for_variant(enrich, v, dual_events)
        sigs = [s for s in sigs if cal_ep.get((s.session, "chop_any"), False)]
        for s in sigs:
            s._family = v["family"]
            s._variant = v["id"]
            if s.stop.min_adr is None:
                s.stop.min_adr = 1.0 if v.get("tight_stop") else 0.5
        rows, keep = SC.simulate_signals(md, sigs, ca, keep_path=False)
        clean = [r for r in rows if r.get("filled") and r.get("anomaly") is not True and not r.get("caExcluded")]
        m = SC._variant_metrics(clean)
        m["excludedCA"] = sum(1 for r in rows if r.get("caExcluded"))
        m["anomalies"] = sum(1 for r in rows if r.get("anomaly"))
        m["unfilled"] = sum(1 for r in rows if not r.get("filled"))
        m["riskPctLt01"] = sum(1 for r in clean if SC._finite(r.get("riskPct")) and float(r["riskPct"]) < 0.10)
        m["universeExclusions"] = {reason: sum(r.get("universeExcluded") == reason for r in rows)
                                   for reason in ("etf", "adr20_lt_0.5", "listing_mostly_locked",
                                                  "risk_lt_0.25_adr", "risk_pct_lt_0.1")}
        m["absRgt60"] = sum(abs(r["rMultiple"]) > SC.MAX_ABS_R for r in clean)
        m["lockedEntries"] = sum(md.bar(r["symbol"], r["entryDay"])["high"] ==
                                  md.bar(r["symbol"], r["entryDay"])["low"] for r in clean)
        assert m["absRgt60"] == m["riskPctLt01"] == m["lockedEntries"] == 0
        after[v["id"]] = m
        anomalies[v["id"]] = SC._anomaly_export([r for r in rows if r.get("anomaly")])
        print(f"{v['id']}: signals {len(sigs)}; n {m.get('n')}, mean {m.get('meanR')}, "
              f"min {m.get('minR')}, max {m.get('maxR')}, excl {m['excludedCA']}, "
              f"anomalies {m['anomalies']}, unfilled {m['unfilled']}", flush=True)
    out = {"builtAt": SC._now(), "episode": "E4_2022",
           "notes": ("before = existing 2022 reproduction; draft retained separately because its "
                     "sample counts differ. after = tradeability filters, entry-basis simulator, "
                     "whole-window CA exclusion and |R| > 60 anomaly guard."),
           "before": before, "draft": draft, "after": after, "anomalies": anomalies}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(SC._jsonable(out), fh, indent=1)
    print(OUT)


if __name__ == "__main__":
    raise SystemExit(main())
