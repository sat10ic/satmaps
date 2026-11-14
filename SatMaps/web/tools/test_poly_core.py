#!/usr/bin/env python3
"""Hand-made cases for poly_core (14 Nov 2026). Run: python3 web/tools/test_poly_core.py
Fake state arrays and fake study JSON; every expected value is worked out by hand in the comment beside it."""
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import asym_core as A
import explosion_core as X
import poly_core as PC

n_ok = 0
def check(cond, what):
    global n_ok
    assert cond, what
    n_ok += 1
def close(a, b, tol=1e-6): return a is not None and b is not None and abs(a - b) <= tol
TY = {t: A.TYPES.index(t) for t in A.TYPES}


def fake_f(n, **over):
    """neutral evening features for n stocks (no stack, no overlay holds), then the overrides (lists of length n)"""
    base = dict(below20=5.0, coil3=2.0, vol3_x=1.0, rs63=40.0, n10_60=0.0, above20=0.0, theme_expl_other=np.nan, ret_today=0.5, accum10=0.0,
                ticket_x=1.0, vol_x=1.0, cir=0.5, locked_today=0.0, pocket=0.0, ret20=0.0, nr7=0.0, n10_250=0.0, ret5=0.0, since10_split=9999.0)
    f = {k: np.full(n, v, float) for k, v in base.items()}
    for k, v in over.items(): f[k] = np.asarray(v, float)
    return f


# 1. tier words, exactly as the brief
check(PC.tier_words("EDGE") == "shown to make money", "EDGE words")
check(PC.tier_words("LEAD") == "beats a random stock; not shown to make money", "LEAD words")
check(PC.tier_words("NONE") == "no advantage shown", "NONE words")
check(PC.tier_words("MAKES MONEY") == PC.tier_words("EDGE") and PC.tier_words("BEATS RANDOM ONLY") == PC.tier_words("LEAD") and PC.tier_words("NOTHING") == PC.tier_words("NONE"), "study 2 tiers read the same")

# 2. market-state thresholds at the boundary (score_day: breadth >= 60 rising, <= 40 falling)
check(PC.classify_state(60.0) == "rising" and PC.classify_state(59.99) == "choppy", "60 is rising")
check(PC.classify_state(40.0) == "falling" and PC.classify_state(40.01) == "choppy", "40 is falling")

# 3. MOTION_20 at its boundary: IN_MOTION and ret5 >= 20 (the row's bin lo = 20, x >= lo)
f = fake_f(3, ret5=[20.0, 19.99, 25.0]); ty = np.array([TY["IN_MOTION"], TY["IN_MOTION"], TY["NEAR_HIGH"]])
ov = PC.overlays(f, ty)
check(list(ov["MOTION_20"]) == [True, False, False], "MOTION_20: 20.0 in, 19.99 out, NEAR_HIGH at 25 out")

# 4. DAY_TWO = S5 at each boundary: ret_today >= 7, vol_x >= 3, cir >= 0.85, not locked
f = fake_f(5, ret_today=[7.0, 6.99, 7.0, 7.0, 7.0], vol_x=[3.0, 3.0, 2.99, 3.0, 3.0], cir=[0.85, 0.85, 0.85, 0.849, 0.85], locked_today=[0, 0, 0, 0, 1])
ov = PC.overlays(f, np.full(5, TY["QUIET"]))
check(list(ov["DAY_TWO"]) == [True, False, False, False, False], "DAY_TWO boundaries")
check(np.array_equal(ov["DAY_TWO"], X.stacks(f)["S5"]), "DAY_TWO is explosion_core S5 itself")

# 5. JUST_EXPLODED = study 2's since10_split bin '2-5 sessions ago' (since10 counted from the next session): 2..5 in, 1 and 6 out
f = fake_f(5, since10_split=[1, 2, 5, 6, 9999])
ov = PC.overlays(f, np.full(5, TY["QUIET"]))
check(list(ov["JUST_EXPLODED"]) == [False, True, True, False, False], "JUST_EXPLODED boundaries")

# 6. RESULTS_OUT: None (feed not covering tonight) -> all False; a given mask passes through
check(not PC.overlays(fake_f(2), np.full(2, 5))["RESULTS_OUT"].any(), "results None -> off")
check(list(PC.overlays(fake_f(2), np.full(2, 5), np.array([True, False]))["RESULTS_OUT"]) == [True, False], "results mask passes through")

# 7. results_tonight: filed on the session date, timing not Pre/During, timestamp after 15:30 IST (minute 931+); first row per (symbol, day)
IST = timezone(timedelta(hours=5, minutes=30)); ms = lambda d, h, m: int(datetime(*d, h, m, tzinfo=IST).timestamp() * 1000)
feed = [{"symbol": "AAA", "filing_day": "2026-11-06", "timing": "Post", "event_ts": ms((2026, 11, 6), 15, 31)},     # in
        {"symbol": "BBB", "filing_day": "2026-11-06", "timing": "Post", "event_ts": ms((2026, 11, 6), 15, 30)},     # 15:30 exactly: out
        {"symbol": "CCC", "filing_day": "2026-11-06", "timing": "During", "event_ts": ms((2026, 11, 6), 16, 0)},    # During: out
        {"symbol": "DDD", "filing_day": "2026-11-05", "timing": "Post", "event_ts": ms((2026, 11, 5), 18, 0)},      # another day: out
        {"symbol": "EEE", "filing_day": "2026-11-06", "timing": "Post", "event_ts": ms((2026, 11, 6), 12, 0)},      # first row for EEE: 12:00, out
        {"symbol": "EEE", "filing_day": "2026-11-06", "timing": "Post", "event_ts": ms((2026, 11, 6), 19, 0)}]      # duplicate (EEE, day): ignored
check(list(PC.results_tonight(feed, "2026-11-06", ["AAA", "BBB", "CCC", "DDD", "EEE"])) == [True, False, False, False, False], "results_tonight boundaries")

# 8. routing order: overlay before type, and MOTION_20 > DAY_TWO > RESULTS_OUT > JUST_EXPLODED
ov = {"MOTION_20": np.array([1, 0, 0, 0, 0], bool), "DAY_TWO": np.array([1, 1, 0, 0, 0], bool), "RESULTS_OUT": np.array([0, 0, 1, 0, 0], bool),
      "JUST_EXPLODED": np.array([0, 1, 1, 1, 0], bool)}
r = PC.route(ov, np.array([TY["IN_MOTION"], TY["QUIET"], TY["NEAR_HIGH"], TY["YOUNG"], TY["PULLBACK"]]))
check(list(r) == ["MOTION_20", "DAY_TWO", "RESULTS_OUT", "JUST_EXPLODED", "PULLBACK"], f"routing order {list(r)}")

# 9. evidence lookup on fake study JSON
def brow(rid, tier, n, dw, tested=True, prim=None):
    return {"id": rid, "tier": tier, "n": n, "tested": tested, "stocks": 10, "days": 40, "episodes": 5, "p_hit_pct": {"3R": 22.0}, "stop": rid.split("|")[-1],
            "net_mean_r": {e: dw[e] - 0.01 for e in dw}, "day_weighted_net_mean_r": dw, "q": 0.05, "median_risk_pct": 3.0,
            "day_net_mean_r_primary_exit": {"mean": dw["HALF3_TRAIL"], "lo": dw["HALF3_TRAIL"] - 0.1, "hi": dw["HALF3_TRAIL"] + 0.1, "days": 40},
            "excess": {"HALF3_TRAIL": {"mean": 0.1, "lo": 0.05, "hi": 0.15, "days": 40}}, "net_late": {"mean": 0.0, "lo": -0.1, "hi": 0.1, "days": 20}}
EX6 = lambda h, best=None, bv=None: {e: (bv if e == best else h) for e in A.EXITS}
rows = [brow("B|NEAR_HIGH|rising|LOW3", "LEAD", 500, EX6(-0.10, "FIX5", -0.05)),           # best LOW3 exit: FIX5 -0.05
        brow("B|NEAR_HIGH|rising|ADR1", "NONE", 520, EX6(-0.20, "TIME10", -0.02)),          # best overall: ADR1 x TIME10 -0.02
        brow("B|NEAR_HIGH|choppy|LOW3", "NONE", 600, EX6(-0.30)),
        brow("B|YOUNG|falling|LOW3", "NONE", 12, EX6(0.5), tested=False),
        dict(brow(PC.MOTION_ROW, "EDGE", 716, EX6(0.19)), select={"lo": 20})]
amap = {"rows": rows, "robustness": {PC.MOTION_ROW: {"concentration": {"top_5_stocks": ["S1", "S2", "S3", "S4", "S5"], "top_5_stocks_share_of_total": 0.841,
                                                                         "net_mean_r_per_trade_without_top_5_stocks": -0.0151},
                                                       "by_state": {"choppy": {"days": 102, "own_net_r": {"mean": 0.15, "lo": -0.14, "hi": 0.51, "days": 102}}},
                                                       "exits": {"net_mean_r_per_day": {"HALF3_TRAIL": 0.19, "TRAIL_LOW5": 0.24}},
                                                       "stops": {"ADR1": {"day_net_mean_r_primary_exit": {"mean": 0.003, "lo": -0.15, "hi": 0.2}}}}}}
R = {r["id"]: r for r in rows}
e = PC.type_cell(R, "NEAR_HIGH", "rising")
check(e["row"] == "B|NEAR_HIGH|rising|LOW3" and e["tier_words"] == "beats a random stock; not shown to make money" and e["trades"] == 500, "type x state row picked")
check(close(e["net_r_per_day"]["mean"], -0.10) and close(e["excess_over_random_per_day"]["lo"], 0.05) and e["q"] == 0.05, "row numbers carried")
b = e["best_in_sample"]
check(b["stop"] == "ADR1" and b["exit"] == "TIME10" and close(b["net_r_per_day"], -0.02) and b["range"] is None and b["compared"] == 12, "best in sample over 2 stops x 6 exits")
check(b["label"] == "descriptive: best in sample, not selected in advance" and close(b["primary_net_r_per_day"], -0.10), "descriptive label and primary beside it")
check(PC.type_cell(R, "NEAR_HIGH", "falling")["tier_words"] == "not tested: 0 trades", "missing row -> not tested: 0 trades")
check(PC.type_cell(R, "YOUNG", "falling")["tier_words"] == "not tested: 12 trades", "untested row -> not tested: N trades")
m = PC.motion20_evidence(amap, None, "choppy")
check(m["tier_words"] == "shown to make money (pooled, all states)" and m["scope"].startswith("pooled, all states") and "not a choppy-market result" in m["scope"] and close(m["concentration"]["top5_share_of_gross_r"], 0.841) and close(m["concentration"]["net_r_per_trade_without_top5"], -0.0151), "MOTION_20 record and concentration")
check(m["tonight_state"]["days"] == 102 and m["best_in_sample"]["exit"] == "TRAIL_LOW5" and m["best_in_sample"]["range"] is None, "MOTION_20 by state and best exit")
esig = {"verdict": {"S5": {"label": "BEATS RANDOM ONLY", "late_fills_full_horizon": 357, "net_pess_HALF3_per_trade_late": 0.148, "q_late": 0.0015,
                           "own_net_pess_HALF3_per_day_late": {"mean": 0.2465, "lo": 0.1016, "hi": 0.5337, "days": 96},
                           "excess_late": {"mean": 0.58, "lo": 0.46, "hi": 0.81, "days": 96}, "concentration_late": {"top5_stocks": ["T"], "top5_share_of_total_gross": 0.6464, "net_pess_HALF3_per_trade_without_top5": 0.0276}}},
        "capture": {"S5": {"take": {"late": {"p3R_pess_pct": 20.0, "median_risk_pct": 9.29, "by_state_net_pess_HALF3_per_trade": {"choppy": 0.1}, "by_state_trades": {"choppy": 100},
                                             "net_pess_HALF3_TRAIL_per_day": {"mean": 0.2465, "lo": 0.1, "hi": 0.5}, "net_pess_FIX3_per_day": {"mean": 0.3, "lo": 0.1, "hi": 0.6}}}}},
        "stacks": {"S5": {"late": {"p_pct": 4.63, "base_pct": 0.508, "lift": {"lift": 9.12}}}},
        "signs": {"since10_split": {"bins": [{"bin": "2-5 sessions ago", "p_pct": 1.68, "lift": 3.63, "p_within3_pct": 4.58}]}}}
d2 = PC.day_two_evidence(esig, "choppy")
check(d2["tier_words"] == "beats a random stock; not shown to make money (pooled, all states; late 40% of evenings)" and "late 40%" in d2["scope"] and d2["trades"] == 357 and d2["best_in_sample"]["exit"] == "FIX3", "DAY_TWO record")
je = PC.sign_overlay_evidence(esig, "JUST_EXPLODED")
check(je["tested"] is False and je["tier_words"] == PC.NOT_TESTED_TRADE and close(je["explosion_next_day"]["lift"], 3.63), "untested overlay carries only the sign's odds")

# 10. the polymorphism itself: same stock, same type, tonight's market state changes the evidence row (and here the tier)
c1, _ = PC.evidence_for("NEAR_HIGH", "NEAR_HIGH", "rising", amap, esig, None)
c2, _ = PC.evidence_for("NEAR_HIGH", "NEAR_HIGH", "choppy", amap, esig, None)
check(c1["row"] == "B|NEAR_HIGH|rising|LOW3" and c2["row"] == "B|NEAR_HIGH|choppy|LOW3" and c1["tier"] != c2["tier"], "state changes the row and the tier")
c3, o3 = PC.evidence_for("MOTION_20", "IN_MOTION", "choppy", amap, esig, None)
check(o3["row"] == PC.MOTION_ROW and c3["row"] == "B|IN_MOTION|choppy|LOW3", "an overlay adds its own record beside the cell")

# 11. plan geometry: floor, ceiling, whole shares, 25% cap, room, cost
p = PC.plan("NEXT_OPEN", 100.0, 98.0, 5.0, 130.0)          # risk 2% < floor 2.5% -> stop 97.5, r 2.5
check(p["status"] == "plan" and close(p["stop"], 97.5) and p["stop_widened_to_floor"] and close(p["risk_pct"], 2.5), "floor widens to 0.5 normal days")
check(close(p["plus3r"], 107.5) and close(p["plus5r"], 112.5) and close(p["cost_r"], 0.16) and close(p["room_to_120_high_r"], 12.0), "R prices, cost 0.004*100/2.5, room (130-100)/2.5")
check(p["shares_by_risk"] == 600 and p["shares_by_cap"] == 375 and p["shares"] == 375 and p["capped_by_25pct"], "1500/2.5 = 600 by risk, 37500/100 = 375 by cap")
p = PC.plan("NEXT_OPEN", 100.0, 85.0, 5.0, 130.0)          # risk 15% > ceiling 12.5%
check(p["status"] == "stop too wide: no plan" and "12.50%" in p["reason"] and "plus3r" not in p, "ceiling: no plan")
p = PC.plan("NEXT_OPEN", 100.0, 87.5, 5.0, 90.0)           # risk 12.5% = ceiling: allowed; r 12.5
check(p["status"] == "plan" and p["shares"] == 120 and not p["capped_by_25pct"] and p["room_to_120_high_r"] is None and p["no_prior_supply_120"], "at the ceiling, 1500/12.5 = 120 shares, no prior supply")
p = PC.plan("NEXT_OPEN", 100.0, 88.0, 5.0, 130.0, to_raw=2.0)   # raw = 2 x adjusted: entry 200, r 24 raw
check(close(p["reference_entry"], 200.0) and close(p["stop"], 176.0) and p["shares"] == 62 and p["shares_by_cap"] == 187, "raw prices: 1500/24 = 62.5 -> 62; 37500/200 = 187.5 -> 187")
p = PC.plan("NEXT_OPEN", 100.0, 101.0, 5.0, 130.0)         # stop above the entry -> widened to the floor
check(p["status"] == "plan" and p["open_or_entry_at_or_under_stop"] and close(p["stop"], 97.5), "entry under a structure stop: floor")
check(PC.plan("NEXT_OPEN", 100.0, np.nan, 5.0, 130.0)["status"].startswith("no plan"), "no stop -> no plan")
# buy-stop: the same numbers as explosion_core.order
hi, lo, ad = 104.0, 101.0, 4.0
trig, st, ok = X.order(np.array([hi]), np.array([lo]), np.array([ad]))
p = PC.plan("BUY_STOP_DAY_HIGH", hi * X.TRIG_X, lo, ad, 200.0)
check(ok[0] and close(p["trigger"], round(trig[0], 2)) and close(p["stop"], round(st[0], 2)), "buy-stop plan = explosion_core.order")
trig, st, ok = X.order(np.array([110.0]), np.array([90.0]), np.array([4.0]))        # risk 18.2% > 10%: no order
check(not ok[0] and PC.plan("BUY_STOP_DAY_HIGH", 110.0 * X.TRIG_X, 90.0, 4.0, 200.0)["status"] == "stop too wide: no plan", "too wide in both")
p = PC.plan("NEXT_OPEN", 2000.0, 1990.0, 1.0, 3000.0)       # r 10 -> 150 by risk; cap 37500/2000 = 18
check(p["shares"] == 18 and p["capped_by_25pct"], "25% cap binds on an expensive stock")

# 12. board: counts equal the rows; nothing_to_do; names only in the first list
def row(sym, pb, cls, status="plan", rs=50.0):
    return {"sym": sym, "close": 10.0, "playbook": {"id": pb, "why": "w"}, "evidence": {"tier_class": cls}, "plan": {"status": status, "stop": 9.0}, "state": {"rs63": rs}}
mx = {pb: {s: {"tier_class": "money" if pb == "MOTION_20" else "beats", "concentration": {"top5_stocks": ["S1"], "top5_share_of_gross_r": 0.841, "net_r_per_trade_without_top5": -0.0151}} for s in A.STATES} for pb in PC.PLAYBOOK_IDS}
rs_ = [row("A", "NEAR_HIGH", "beats"), row("B", "NEAR_HIGH", "beats"), row("C", "QUIET", "none"), row("D", "JUST_EXPLODED", "not_tested"), row("E", "MOTION_20", "money", "stop too wide: no plan")]
bd = PC.board(rs_, "choppy", mx)
tot = bd["shown_to_make_money"]["count"] + bd["shown_to_make_money"]["routed_but_stop_too_wide"] + bd["beats_random_only"]["count"] + bd["no_advantage"]["count"] + bd["not_tested"]["count"]
check(tot == len(rs_) == bd["rows_counted"] and bd["beats_random_only"]["by_playbook"] == {"NEAR_HIGH": 2} and bd["no_advantage"]["count"] == 1 and bd["not_tested"]["count"] == 1, "board counts = rows")
check(bd["nothing_to_do"] and bd["shown_to_make_money"]["names"] == [] and "wider than 2.5" in bd["shown_to_make_money"]["why_empty"] and bd["nothing_to_do_sentence"], "only qualifier too wide -> nothing to do, says why")
check("84.1%" in bd["shown_to_make_money"]["header"], "the concentration caveat is in the header")
check("names" not in bd["beats_random_only"] and "names" not in bd["no_advantage"], "no names outside the first list")
bd = PC.board(rs_ + [row("F", "MOTION_20", "money", "plan", 99.0), row("G", "MOTION_20", "money", "plan", 95.0)], "choppy", mx)
check(not bd["nothing_to_do"] and [x["sym"] for x in bd["shown_to_make_money"]["names"]] == ["F", "G"] and bd["nothing_to_do_sentence"] is None, "qualifiers listed, strongest first")
bd = PC.board([row("A", "NEAR_HIGH", "beats")], "choppy", mx)
check(bd["nothing_to_do"] and bd["shown_to_make_money"]["why_empty"].startswith("no stock tonight fits"), "empty for want of a qualifier, says why")

# 13. market helpers
check(PC.runs_of(["r", "r", "c", None, "c", "c"]) == [["r", 2], ["c", 1], [None, 1], ["c", 2]], "runs")
er = PC.explosion_rank([1, 2, 3, 4, 4])                    # tonight 4: 3 sessions fewer, 0 more; 75% quantile of [1,2,3,4,4] = 4 -> hot
check(er["tonight"] == 4 and er["sessions_with_fewer"] == 3 and er["sessions_with_more"] == 0 and er["hot_tape"] is True, "explosion rank")
# 14. face strings: no number directly followed by a bare R (house rule: "per \u20b91 risked"); type cells say their state (audit 14 Nov)
import re as _re
check(not _re.search(r"\d\s?R\b", bd["shown_to_make_money"]["header"] + PC.PLAYBOOKS["QUIET"]["exit"]["words"]), "no bare R after a number in face strings")
check(PC.type_cell(R, "NEAR_HIGH", "rising")["scope"] == "rising markets only", "type cell scope names its state")
check(PC.char_label(0) == "none" and PC.char_label(2) == "one or two" and PC.char_label(3) == "three or more", "character words")
check("1.2 normal days" in PC.why_line("NEAR_HIGH", {"rs": 85.0, "below": 1.23}), "why line uses the values")

# 14. the table: one playbook per type and per overlay, each with entry, stop (with why), exit, evidence rows and a lineage field
check(set(PC.PLAYBOOKS) == set(PC.PLAYBOOK_IDS) and len(PC.PLAYBOOK_IDS) == 10, "ten playbooks")
check(all({"name", "what", "entry", "stop", "exit", "evidence_rows", "lineage"} <= set(v) and v["stop"].get("why") for v in PC.PLAYBOOKS.values()), "every field present")
check(all(v["entry"]["kind"] in ("NEXT_OPEN", "BUY_STOP_DAY_HIGH") for v in PC.PLAYBOOKS.values()), "only measured entries")
print(f"test_poly_core: {n_ok} checks passed")
