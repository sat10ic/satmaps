#!/usr/bin/env python3
"""Tests for build_tool_signals_daily (run as a script with BHAV set: BHAV=<folder> python3 web/tools/test_build_tool_signals_daily.py).
Builds twice on the same panel: byte-identical, under 1.5 MB, the MBI read equals teachers.market.mbi_em called directly, 250-session
history, Reactor fields present exactly when the study's reproduction passed, no verdict words in the fields."""
import json, re, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import panel_fixed
import asym_core as A
import toolsig_core as TS
import build_tool_signals_daily as BD
from teachers.market import mbi_em
from teachers.dispatcher import liquid_universe

FAILS = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond: FAILS.append(name)


P = panel_fixed.load_panel()
a = BD.dumps(BD.build(P)); b = BD.dumps(BD.build(P)); doc = json.loads(a)
check("byte-stable rebuild", a == b)
check("under 1.5 MB", len(a.encode()) < 1.5e6)
check("250-session MBI history ending on the latest session", len(doc["market"]["mbi_history"]) == 250 and doc["market"]["mbi_history"][-1][0] == P.dates[-1])
close, turn = TS.frames(P); t = P.T - 1
fund = {s for s, m in zip(P.syms, A.fund_symbol_mask(P)) if m}
uni, _ = liquid_universe({"close": close, "turnover_lacs": turn}, P.dates[t]); uni = [s for s in uni if s not in fund]
d = mbi_em(close[uni], uni)
check("MBI state, score, warning and component values equal teachers.market.mbi_em called directly",
      doc["market"]["mbi"]["state"] == d["state"] and doc["market"]["mbi"]["score"] == d["score"] and doc["market"]["mbi"]["warning_day"] == d["warning_day"]
      and all(doc["market"]["mbi"]["components"][k]["value"] == v["value"] and doc["market"]["mbi"]["components"][k]["colour"] == v["colour"] for k, v in d["components"].items()))
check("seven MBI components", len(doc["market"]["mbi"]["components"]) == 7)
var, _ = BD.reactor_status(); any_row = next(iter(doc["stocks"].values()))
check("Reactor fields present exactly when the study's reproduction passed", ("reactor" in any_row) == (var is not None) and doc["_meta"]["reactor"].startswith("included" if var else "omitted"))
check("every stock row has mswing fields", all({"mswing", "mswing_line", "vs_market", "vs_market_chg20"} <= set(r) for r in doc["stocks"].values()))
fields = json.dumps(doc["stocks"]) + json.dumps(doc["market"])
check("no verdict words in the data fields", not re.search(r"\b(buy|sell|edge|proven|act)\b", fields.lower()))
check("_meta has definitions, sources and what_this_is_not", all(k in doc["_meta"] for k in ("definitions", "sources", "what_this_is_not")))
from teachers import market as M
ZE = doc["_meta"]["mbi_zone_edges"]["zones"]
check("zone edges for all seven components", set(ZE) == set(doc["market"]["mbi"]["components"]))
COL = {"R20": M._colour_r20, "R50": M._colour_r50, "4.5R": M._colour_45, **{f"pct_above_{s}ema": (lambda s_: lambda v: M._colour_oversold(v, s_))(s) for s in (10, 20, 50, 200)}}
check("every zone's colour = market.py's colour inside it, and the colour changes at each edge",
      all(COL[k](((z[0] or 0) + (z[1] if z[1] is not None else (z[0] or 0) + 10)) / 2) == z[2] for k, zs in ZE.items() for z in zs)
      and all(COL[k](z[1] - 1e-3) != COL[k](z[1] + 1e-3) for k, zs in ZE.items() for z in zs if z[1] is not None))
check("R20 zones are the manual's 50 / 75", [z[1] for z in ZE["R20"]] == [50.0, 75.0, None])
EB = doc["_meta"]["mbi_zone_edges"]["edge_belongs_below"]
check("an edge value takes the colour of the zone above it, except the edges listed as belonging below (R20 75, R50 85, 4.5R 400)",
      all(COL[k](zs[i][1]) == (zs[i][2] if zs[i][1] in EB[k] else zs[i + 1][2]) for k, zs in ZE.items() for i in range(len(zs) - 1))
      and EB["R20"] == [75.0] and EB["R50"] == [85.0] and EB["4.5R"] == [400.0] and all(not EB[k] for k in EB if k.startswith("pct_")))
SC = doc["_meta"]["state_changes"]
stud = json.loads(BD.STUDY.read_text(encoding="utf-8"))["A_mbi"]["describe"]
check("study state-change counts read by key", SC["study"]["mbi_changes"] == stud["mbi_changes"] and SC["study"]["breadth_changes"] == stud["breadth_changes"] and SC["study"]["evenings"] == stud["evenings"])
hist = doc["market"]["mbi_history"]
mch = sum(1 for a_, b_ in zip(hist[:-1], hist[1:]) if a_[1] and b_[1] and a_[1] != b_[1])
check("daily-history MBI changes recount from mbi_history", SC["daily_history"]["mbi_changes"] == mch and SC["daily_history"]["sessions"] == sum(1 for h in hist if h[1]))
print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED'}")
sys.exit(1 if FAILS else 0)
