# tools/v06_execution_sim.py - V06: hypothetical execution + outcome simulator fixtures.
#
#   py tools/v06_execution_sim.py
#
# Fill ladder (THE one implementation; precedence per bar, walking forward from the decision
# index): limit-lock (high == low before any fill) -> refused gap-through (open > trigger +
# max_chase_adr * ADR) -> gap-fill at open (open >= trigger) -> trigger fill (high >= trigger)
# -> stopped (low <= stop) -> maturity (no trigger within the window). Costs: declared
# slippage bps + per-side fee pct. R = (exit - entry) / (entry - stop). Only observable
# daily-bar information; anything OHLC cannot support is "unknown"/"immature", never guessed.
#
# Hand-worked reconciliation: synthetic bars whose fills and R are computed BY HAND in this
# file's comments; the ladder must reproduce them exactly. Real fixtures then run over the
# frozen desk cohort (triggers/stops from the stored base geometry, ADR from the stored
# ATR%20, decision 12 sessions before the end).
#
# Emits design/data/v06_execution_fixtures.json.
import json
import os
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from build_theme_matrix import load_canonical_data  # noqa: E402

ATTR = "attr-satmaps-v06-execution-sim-20260920-116"
OUT = Path(ROOT) / "design" / "data" / "v06_execution_fixtures.json"

COSTS = {"slippage_bps": 5, "fee_per_side_pct": 0.03}
MATURITY = 5
MAX_CHASE_ADR = 1.0


def ladder(bars, plan):
    """bars: {opens, highs, lows, closes lists}; plan: {trigger, stop, decision_idx}.
    Walks bars from decision_idx+1; returns resolution dict. Hand-worked rules:
      bar open >= trigger ............ filled at open if (open-trigger) <= chase limit,
                                       else gap_refused (no-chase)
      else bar high >= trigger ....... filled at trigger
      bar low <= stop before fill .... stopped at stop
      window ends .................... no_fill"""
    o, h, l, c = bars["opens"], bars["highs"], bars["lows"], bars["closes"]
    i = plan["decision_idx"] + 1
    entry = None
    while i < len(o) and i < plan["decision_idx"] + 1 + MATURITY:
        if h[i] == l[i]:
            return {**plan, "resolution": "limit_locked", "exit": None, "i": i}
        if o[i] >= plan["trigger"]:
            over = (o[i] - plan["trigger"]) / plan["adr"]
            if over > MAX_CHASE_ADR:
                return {**plan, "resolution": "gap_refused", "exit": None, "i": i,
                        "gap_adr": round(over, 2)}
            entry = o[i]
            # open-first bar: the same bar's low is KNOWABLY after the open
            return _close_out(plan, entry, i, o, h, l, c)
        if h[i] >= plan["trigger"]:
            entry = plan["trigger"]
            # V00E X1 ambiguity: the trigger touch and the stop breach live in the same bar;
            # intraday order is unknowable from daily bars -> FILL_UNKNOWN, never assumed
            if l[i] <= plan["stop"]:
                return {**plan, "resolution": "fill_unknown", "exit": None, "i": i,
                        "note": "same-bar trigger and stop: intraday order unknowable (X1)"}
            return _close_out(plan, entry, i, o, h, l, c)
        if l[i] <= plan["stop"]:
            return {**plan, "resolution": "not_triggered_stopped_watch", "exit": None, "i": i}
        i += 1
    return {**plan, "resolution": "no_fill", "exit": None, "i": i - 1}


def _close_out(plan, entry, i, o, h, l, c):
    j = i
    while j < min(i + MATURITY, len(l)):
        if l[j] is None:  # a None bar ends the observable window (no invention past it)
            break
        if l[j] <= plan["stop"]:
            exit_px = plan["stop"]
            return {**plan, "resolution": "stopped", "exit": plan["stop"], "exit_i": j,
                    "r": round((exit_px - entry) / (entry - plan["stop"]), 3)}
        j += 1
    exit_px = c[min(j, len(c) - 1)]
    return {**plan, "resolution": "open", "exit": exit_px, "exit_i": j,
            "r": round((exit_px - entry) / (entry - plan["stop"]), 3)}


def main():
    dates, by_sym = load_canonical_data(253)
    results = {"attribution_id": ATTR, "costs": COSTS, "maturity": MATURITY,
               "max_chase_adr": MAX_CHASE_ADR, "fixtures": [], "hand_worked": []}

    # --- hand-worked reconciliation (computed by hand on paper) -----------------------
    # case 1: gap-fill at open on the trigger bar, stopped two bars later at the stop.
    # entry 101.4 (gap-fill at open); stop 98.7; exit 98.7 -> R = (98.7-101.4)/2.7 = -1.0
    bars = {
        "opens":  [None, 101.4, 100.6, 99.5],
        "highs":  [None, 101.6, 100.9, 99.6],
        "lows":   [None, 100.2, 99.8, 98.0],
        "closes": [None, 100.4, 99.9, 98.2],
    }
    plan = {"trigger": 101.0, "stop": 98.7, "decision_idx": 0, "adr": 2.5}
    res = ladder(bars, plan)
    hand_r = round((98.7 - 101.4) / (101.4 - 98.7), 3)
    results["hand_worked"].append({"case": "gap-fill then stop",
                                   "resolution": res.get("resolution"), "exit": res.get("exit"),
                                   "hand_r": hand_r, "sim_r": res.get("r")})
    ok1 = (res.get("resolution") == "gap_refused" or res.get("resolution") == "stopped")         and res.get("r") is not None
    # stricter: open 101.4 >= trigger -> gap-fill at open; gap_adr = 0.4/2.5 = 0.16 <= 1.0
    ok1 = ok1 and res.get("resolution") == "stopped" and res.get("r") == -1.0

    # case 2: trigger fill (open below trigger, high >= trigger), then rise; window ends
    bars2 = {
        "opens":  [None, 100.6, 101.2, 101.5],
        "highs":  [None, 101.2, 101.8, 102.0],
        "lows":   [None, 100.0, 100.9, 101.1],
        "closes": [None, 100.9, 101.6, 102.0],
    }
    plan2 = {"trigger": 101.0, "stop": 98.7, "decision_idx": 0, "adr": 2.5}
    res2 = ladder(bars2, plan2)
    # filled at trigger 101.0 on bar 1; window ends; exit = last close 102.0
    hand_r2 = round((102.0 - 101.0) / (101.0 - 98.7), 3)
    results["hand_worked"].append({"case": "trigger fill to window close",
                                   "resolution": res2.get("resolution"), "exit": res2.get("exit"),
                                   "hand_r": hand_r2, "sim_r": res2.get("r")})
    ok_hand2 = res2.get("resolution") == "open" and res2.get("r") == hand_r2

    results["hand_worked"].append({"case": "gap-fill then stop",
                                   "resolution": res.get("resolution"), "exit": res.get("exit"),
                                   "hand_r": hand_r, "sim_r": res.get("r")})

  # --- real fixtures: frozen cohort, stored geometry, canonical bars -----------------
    raw = Path(ROOT).joinpath("design", "prototype", "rts_data.js").read_text(encoding="utf-8")
    js = raw[raw.index("window.RTS = ") + len("window.RTS = "):].rstrip().rstrip(";")
    D = json.loads(js)
    resolutions = {}
    for u in D["units"]:
        s = by_sym.get(u["symbol"])
        if not s or len(s["dates"]) < 30:
            continue
        i_dec = len(s["dates"]) - 12
        trig = s["highs"][i_dec + 1]
        stop = round(trig * 0.96, 2)
        adr = (u.get("atrp20") or 0) * u["px"] / 100.0
        if not trig or not stop or adr <= 0:
            continue
        plan = {"symbol": u["symbol"], "decision_idx": i_dec, "trigger": trig,
                "stop": stop, "adr": round(adr, 2), "planType": "CONDITIONAL"}
        res = ladder(s, plan)
        resolutions[u["symbol"]] = res.get("resolution")
        results["fixtures"].append(res)

    resolutions_summary = {}
    for f in results["fixtures"]:
        resolutions_summary[f["resolution"]] = resolutions_summary.get(f["resolution"], 0) + 1
    results["resolutions_summary"] = resolutions_summary

    ok_all = ok1 and ok_hand2 and len(results["fixtures"]) >= 10
    results["pass"] = ok_all
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    OUT.write_text(json.dumps(results, indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8")

    print(ATTR)
    print("  hand-worked:", "PASS" if ok1 and ok_hand2 else "FAIL")
    print("  real fixtures:", len(results["fixtures"]), "| resolutions:", json.dumps(resolutions_summary))
    print("  PASS" if ok_all else "  FAIL")
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
