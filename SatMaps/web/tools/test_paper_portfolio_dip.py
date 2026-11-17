#!/usr/bin/env python3
"""Tests for paper_portfolio_dip.py (17 Nov 2026). Run as a script: python3 web/tools/test_paper_portfolio_dip.py
Always: registration md5, fingerprint, frozen constants, the kill check and forward read on hand-made rows.
With BHAV set (every output file goes to a temp folder, never the repo):
  1. the ledger's run_dip from the first evening of edge hunt C's window on the store cut 2026-11-13 = edge hunt C's account_primary
     first start (trades, win rate, return);
  2. tonight's pool on past evenings (no next session used) = that evening's real candidates in the same order;
  3. grow the store: dry runs from 2026-09-16 on stores cut 2026-10-15, then 2026-11-06 (kept = the first), then full (kept = the second):
     0 replay conflicts; no final row or past equity point changes; kept rows equal a fresh full-store run;
  4. the real run written twice with --out is byte-identical apart from built_utc."""
import json, os, subprocess, sys, tempfile, warnings
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "tools" / "research"))
import paper_portfolio_dip as D
warnings.simplefilter("ignore")
C, E = D.C, D.E
n_ok = 0


def check(cond, what):
    global n_ok
    assert cond, what
    n_ok += 1


check(D.md5(D.REG) == D.REG_MD5, "registration md5")
check(D.fingerprint() == D.FINGERPRINT, f"fingerprint {D.fingerprint()} != {D.FINGERPRINT}")
check(D.START_AFTER == "2026-11-16" and D.CELL == ("LEAD", "RSI2", "BOUNCE") == C.PRIMARY and C.DIP_CFG == {"max_new": 2, "max_open": 8, "risk": 0.01}, "start, cell, sizing")
check((E.EQ0, E.CAP, E.HEAT, E.COST_SIDE, C.STOP_MOVES) == (150000.0, 0.25, 0.12, 0.002, 3.0), "engine constants")
check((D.KILL_WEEKS, D.KILL_CLOSED, D.KILL_DD_PCT, D.FWD_CLOSED, D.FWD_WIN_PCT) == (26, 100, -20.0, 200, 60.0), "read constants")
J = json.loads((ROOT / "design" / "data" / "edge_hunt_c.json").read_text(encoding="utf-8")); p1 = J["part1"]; cell = p1["cells"]["LEAD|RSI2|BOUNCE"]; acc = p1["account_primary"]
check(D.STUDY == {"win_rate_pct_account_first_start": acc["first_start"]["win_rate_pct"], "win_rate_pct_per_trade": cell["win_rate_pct"], "net_pct_per_trade": round(cell["mean_net_pct"], 2),
                  "worst_drawdown_pct_ten_starts": round(acc["worst_drawdown_pct"], 1), "median_return_pct_ten_starts": round(acc["median_pct"], 1),
                  "unseen_net_pct_per_trade": round(p1["unseen"]["mean_net_pct"], 2), "unseen_win_rate_pct": p1["unseen"]["win_rate_pct"]}, "study numbers traced to edge_hunt_c.json")
check("never calls the account proven" in D.READ_RULE and "proven" not in D.WORDS.lower(), "no 'proven' label")


def rows(v):
    return [{"sym": f"S{k}", "signal_date": "2026-11-18", "exit_date": f"2027-{1 + k // 28:02d}-{1 + k % 28:02d}", "result_pct": x} for k, x in enumerate(v)]
check(D.kill_check(25, rows([1.0] * 150), -5) is None and D.kill_check(30, rows([1.0] * 99), -5) is None, "no kill check before 26 weeks and 100 closed")
check(D.kill_check(26, rows([3.0, -2.0] * 50), -19.9)["result"] == "kill check passed: keep running", "passes inside the limits")
check(D.kill_check(26, rows([3.0, -2.0] * 50), -20.01)["result"] == "stopped" and D.kill_check(26, rows([3.0, -2.0] * 50), -20.0)["result"] != "stopped", "drawdown beyond -20% stops; exactly -20% does not")
k = D.kill_check(26, rows([-2.0, -1.0, -3.0, -0.5] * 25), -5); check(k["result"] == "stopped" and k["net_pct_range_wholly_below_zero"], "range wholly below zero stops")
check(D.forward_read(rows([1.0] * 199)) is None, "no forward read before 200 closed")
f = D.forward_read(rows(([3.0] * 7 + [-4.0] * 3) * 20)); check(f["result"] == "holds forward (exploratory)" and f["win_rate_pct"] == 70.0 and f["net_pct_per_trade"]["lo"] > 0, "forward read holds")
f = D.forward_read(rows(([3.0] * 5 + [-1.0] * 5) * 20)); check(f["result"] == "does not hold forward" and f["win_rate_pct"] == 50.0, "win rate under 60% does not hold")
f = D.forward_read(rows(([1.0] * 7 + [-3.0] * 3) * 20)); check(f["result"] == "does not hold forward" and f["win_rate_pct"] == 70.0, "a losing 70% win rate does not hold")
f = D.forward_read(rows([-5.0] * 200 + [9.0] * 300)); check(f["trades"] == 200 and f["win_rate_pct"] == 0.0, "only the first 200 in exit order are read")
check(D.max_dd_pct([["d1", 140000.0, None], ["d2", 160000.0, None], ["d3", 120000.0, None]]) == -25.0, "drawdown from the high")

BHAV = os.environ.get("BHAV")
if BHAV:
    # 1. the study's account through the ledger's rule function
    P, AGE = E.load("panel_fixed", "2026-11-13"); days = E.prepare(P, AGE); t0 = E.ten_starts(days)[0]
    res, S, orders = D.run_dip(P, days, t0, P.T - 1); sm = E.summarise(res, P.dates); fs = acc["first_start"]
    check((sm["trades"], sm["win_rate_pct"], sm["return_pct"], sm["max_drawdown_pct"]) == (fs["trades"], fs["win_rate_pct"], fs["return_pct"], fs["max_drawdown_pct"]) and sm["trades"] == 431,
          f"ledger rule != edge hunt C account: {sm['trades']} {sm['win_rate_pct']} {sm['return_pct']}")
    # 2. tonight's pool on past evenings = the real candidates, same order
    from stalk_core import score_day
    for t in sorted(days)[::37]:
        d0 = D.evening_inputs(P, AGE, t, score_day(P, t)); o0 = C.dip_orders({t: d0}, {t: C.signs(P, t, d0)}, D.CELL)[t]
        check([int(d0["js"][i]) for i in o0] == [int(days[t]["js"][i]) for i in orders[t]], f"tonight's pool differs on {P.dates[t]}")
    plan = D.tonight_plan(P, AGE, sorted(days)[100], D.EQ0, [])
    t = sorted(days)[100]; want = [str(P.syms[int(days[t]["js"][i])]) for i in orders[t]]
    check([o["sym"] for o in plan["orders"]] == [s for s in want if s in {o["sym"] for o in plan["orders"]}][:2] and len(plan["orders"]) <= 2, "plan walks the pool in order, 2 new at most")
    for o in plan["orders"]:
        check(abs(o["risk_rs"] - o["shares"] * (o["estimated_entry"] - o["exit_price"])) < 0.02 * o["shares"] + 0.02 and o["risk_rs"] <= 0.01 * D.EQ0 + 1e-6 and o["value_rs"] <= 0.25 * D.EQ0, f"plan sizing {o}")
    del P
    # 3. grow the store
    tmp = Path(tempfile.mkdtemp(prefix="ppd_test_")); script = str(HERE / "paper_portfolio_dip.py")
    def dry(until, name, old=None):
        env = dict(os.environ)
        if until: env["STALK_UNTIL"] = until
        else: env.pop("STALK_UNTIL", None)
        dst = tmp / name; cmd = [sys.executable, script, "--dry-run", "2026-09-16", str(dst)] + (["--old", str(old)] if old else [])
        r = subprocess.run(cmd, env=env, capture_output=True, text=True); assert r.returncode == 0, r.stderr[-2000:]
        return json.loads(dst.read_text(encoding="utf-8"))
    a = dry("2026-10-15", "a.json"); b = dry("2026-11-06", "b.json", tmp / "a.json"); c = dry(None, "c.json", tmp / "b.json"); fresh = dry(None, "fresh.json")
    for doc, nm in ((b, "second"), (c, "full")): check(doc["_meta"]["replay_conflicts"] == {D.PID: 0}, f"replay conflicts on the {nm} store: {doc['_meta'].get('replay_conflict_examples')}")
    pa, pb, pc, pf = (x["portfolios"][0] for x in (a, b, c, fresh))
    check(pc["equity"] == pf["equity"] and pc["orders"] == pf["orders"] and [r for r in pc["trades"] if r["status"] == "closed"] == [r for r in pf["trades"] if r["status"] == "closed"], "kept rows != a fresh full-store run")
    check(pa["equity"] == pc["equity"][:len(pa["equity"])] and pb["equity"] == pc["equity"][:len(pb["equity"])] and len(pa["equity"]) > 10, "a past equity point changed as the store grew")
    ca = {(r["sym"], r["signal_date"]): r for r in pa["trades"] if r["status"] == "closed"}; cc = {(r["sym"], r["signal_date"]): r for r in pc["trades"] if r["status"] == "closed"}
    check(len(ca) > 20 and all(cc.get(k) == v for k, v in ca.items()), "a closed trade changed as the store grew")
    check(pa["orders"] == pc["orders"][:len(pa["orders"])], "an evening's orders changed as the store grew")
    check(pf["counters"]["closed_trades"] + pf["counters"]["open_positions"] == len(pf["trades"]) and pf["counters"]["win_rate_pct"] is not None, "counters")
    for r in pf["trades"]:
        if r["status"] == "closed": check(abs(r["net_r"] * r["risk_rs"] - r["result_rs"]) < 0.02 * abs(r["result_rs"]) + 1.0 and r["sessions"] <= 11, f"closed row arithmetic {r['sym']} {r['signal_date']}")
    # 4. the real run, twice
    def real(name):
        env = dict(os.environ); env.pop("STALK_UNTIL", None); dst = tmp / name
        r = subprocess.run([sys.executable, script, "--out", str(dst), "--old", str(tmp / "none.json")], env=env, capture_output=True, text=True); assert r.returncode == 0, r.stderr[-2000:]
        d = json.loads(dst.read_text(encoding="utf-8")); d["_meta"].pop("built_utc"); return d
    r1, r2 = real("real1.json"), real("real2.json"); check(r1 == r2, "the real run is not byte-stable")
    check(r1["_meta"]["start_after"] == "2026-11-16" and r1["portfolios"][0]["id"] == D.PID, "real run header")
print(f"{n_ok} checks pass" + ("" if BHAV else " (BHAV not set: data checks skipped)"))
