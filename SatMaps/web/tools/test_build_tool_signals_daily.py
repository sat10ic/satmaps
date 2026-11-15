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
print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED'}")
sys.exit(1 if FAILS else 0)
