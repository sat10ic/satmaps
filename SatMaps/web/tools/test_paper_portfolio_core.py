#!/usr/bin/env python3
"""Tests for paper_portfolio_core.py (18 Nov 2026). Run: BHAV=<folder> python3 web/tools/test_paper_portfolio_core.py
Always: registration md5, fingerprint, frozen constants, the kill check on hand-made rows. With BHAV (outputs to a temp folder only):
  1. each account's rule function on edge hunt D's window = edge hunt D / D2's first-start rows;
  2. tonight's pool and planned stop on past evenings = that evening's real candidates, same order, and the stop the real open gives when the open equals the close;
  3. grow the store (cuts 2026-10-15, 2026-11-06, full; start 2026-09-16): 0 replay conflicts, no final row changes, kept rows = a fresh full run;
  4. the real run twice is byte-identical apart from built_utc."""
import json, os, subprocess, sys, tempfile, warnings
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "tools" / "research")); warnings.simplefilter("ignore")
import paper_portfolio_core as K
D, D2, E = K.D, K.D2, K.E
n_ok = 0
def check(c, what):
    global n_ok
    assert c, what
    n_ok += 1

check(K.md5(K.REG) == K.REG_MD5, "registration md5"); check(K.fingerprint() == K.FINGERPRINT, f"fingerprint {K.fingerprint()} != {K.FINGERPRINT}")
check(K.START_AFTER == "2026-11-17" and list(K.SPECS) == ["LEADER_CORE20", "LEADER_WIDE", "DIP_CORE20_WIDE", "GAP_CORE20"], "start and accounts")
check([(v["entry"], v["exit"], v["floor"], v["stop"], v["first_read_closed"]) for v in K.SPECS.values()] ==
      [("LEADER", "CORE_E20", "std", "LOW3", 40), ("LEADER", "SWING", "wide", "LOW3", 40), ("DIP", "CORE_E20", "wide", "LOW3", 40), ("GAP", "CORE_E20", "std", "DAYLOW", 30)], "specs")
check((E.EQ0, E.CAP, E.HEAT, E.COST_SIDE, D.DIP_CUT, D.CFG) == (150000.0, 0.25, 0.12, 0.002, 1.637, {"max_new": 2, "max_open": 8, "risk": 0.01}), "engine constants")
check("never calls an account proven" in K.READ_RULE and all("proven" not in v["words"] for v in K.SPECS.values()), "no 'proven' label")
rows = lambda v: [{"sym": f"S{k}", "signal_date": "2026-11-18", "exit_date": f"2027-{1 + k // 28:02d}-{1 + k % 28:02d}", "net_r": x} for k, x in enumerate(v)]
check(K.kill_check("LEADER_CORE20", 25, rows([0.1] * 60), -10) is None and K.kill_check("LEADER_CORE20", 30, rows([0.1] * 39), -10) is None and K.kill_check("GAP_CORE20", 26, rows([0.1] * 30), -10) is not None, "kill check timing")
check(K.kill_check("LEADER_WIDE", 26, rows([1.5, -1.0] * 20), -35.01)["result"] == "stopped" and K.kill_check("LEADER_WIDE", 26, rows([1.5, -1.0] * 20), -35.0)["result"] != "stopped", "drawdown limit")
check(K.kill_check("LEADER_WIDE", 26, rows([-1.0, -0.8, -1.1, -0.2] * 10), -5)["result"] == "stopped", "net R range below zero stops")

if os.environ.get("BHAV"):
    from stalk_core import score_day
    P, AGE = D.load(D.WINDOW_UNTIL); days = E.prepare(P, AGE); t0 = E.ten_starts(days)[0]; u_last = P.T - 1; lines = D.slow_lines(P)
    JD = json.loads((ROOT / "design" / "data" / "edge_hunt_d.json").read_text())["grid"]; JD2 = json.loads((ROOT / "design" / "data" / "edge_hunt_d2.json").read_text())["accounts"]
    got = {}
    for pid in K.SPECS:
        res, orders, dd = K.run_one(P, days, pid, t0, u_last, lines); sm = E.summarise(res, P.dates); got[pid] = (sm["return_pct"], sm["trades"])
    check(got["LEADER_CORE20"] == (JD["LEADER|CORE_E20"]["first_start"]["return_pct"], JD["LEADER|CORE_E20"]["first_start"]["trades"]), f"LEADER_CORE20 != edge hunt D {got['LEADER_CORE20']}")
    check(got["GAP_CORE20"] == (JD["GAP_OPEN|CORE_E20"]["first_start"]["return_pct"], JD["GAP_OPEN|CORE_E20"]["first_start"]["trades"]), f"GAP_CORE20 != edge hunt D {got['GAP_CORE20']}")
    check(got["LEADER_WIDE"][1] == JD2["LEADER|SWING"]["wide_floor"]["trades"] and got["DIP_CORE20_WIDE"][1] == JD2["DIP_OPEN|CORE_E20"]["wide_floor"]["trades"], f"wide-floor accounts != edge hunt D2 {got}")
    # 2. tonight's pool and plan on past evenings
    for t in sorted(days)[::41]:
        d0 = K.evening_inputs(P, AGE, t, score_day(P, t)); o0 = D.build_orders(P, {t: d0})
        for pid, sp in K.SPECS.items():
            orders, dd = K.account_inputs(P, {t: days[t]}, pid)
            check([int(d0["js"][i]) for i in o0[sp["entry"]][t]] == [int(days[t]["js"][i]) for i in orders[t]], f"{pid}: tonight's pool differs on {P.dates[t]}")
            # where the next open equals tonight's close the planned stop is the real stop
            js = d0["js"]; st, tw = K.plan_stop(P, pid, t, js, P.AC[t, js], d0["adr"]); same = np.isfinite(P.AO[t + 1, js]) & (np.abs(P.AO[t + 1, js] / P.AC[t, js] - 1) < 1e-12)
            check(np.allclose(st[same], dd[t]["stop"][same], equal_nan=True), f"{pid}: planned stop != real stop when the open equals the close ({int(same.sum())} names)")
    plan = K.tonight_plan(P, AGE, "LEADER_WIDE", sorted(days)[120], K.EQ0, [])
    for o in plan["orders"]:
        gap = 1 - o["exit_price"] / o["estimated_entry"]; check(gap >= 0.035 - 1e-4 and o["risk_rs"] <= 0.01 * K.EQ0 + 1e-6 and o["value_rs"] <= 0.25 * K.EQ0, f"wide floor plan {o}")
    del P
    # 3. grow the store
    tmp = Path(tempfile.mkdtemp(prefix="ppc_test_")); script = str(HERE / "paper_portfolio_core.py")
    def dry(until, name, old=None):
        env = dict(os.environ); env.pop("STALK_UNTIL", None)
        if until: env["STALK_UNTIL"] = until
        dst = tmp / name; r = subprocess.run([sys.executable, script, "--dry-run", "2026-09-16", str(dst)] + (["--old", str(old)] if old else []), env=env, capture_output=True, text=True); assert r.returncode == 0, r.stderr[-2000:]
        return json.loads(dst.read_text(encoding="utf-8"))
    a = dry("2026-10-15", "a.json"); b = dry("2026-11-06", "b.json", tmp / "a.json"); c = dry(None, "c.json", tmp / "b.json"); fresh = dry(None, "fresh.json")
    for doc, nm in ((b, "second"), (c, "full")): check(all(v == 0 for v in doc["_meta"]["replay_conflicts"].values()), f"replay conflicts on the {nm} store: {doc['_meta'].get('replay_conflict_examples')}")
    for k in range(4):
        pa, pb, pc, pf = (x["portfolios"][k] for x in (a, b, c, fresh)); cl = lambda p: [r for r in p["trades"] if r["status"] == "closed"]
        check(pc["equity"] == pf["equity"] and pc["orders"] == pf["orders"] and cl(pc) == cl(pf), f"{pf['id']}: kept rows != a fresh full-store run")
        check(pa["equity"] == pc["equity"][:len(pa["equity"])] and pb["equity"] == pc["equity"][:len(pb["equity"])] and len(pa["equity"]) > 10, f"{pf['id']}: a past equity point changed")
        ca = {(r["sym"], r["signal_date"]): r for r in cl(pa)}; cc = {(r["sym"], r["signal_date"]): r for r in cl(pc)}; check(all(cc.get(kk) == v for kk, v in ca.items()), f"{pf['id']}: a closed trade changed")
        check(pf["counters"]["closed_trades"] + pf["counters"]["open_positions"] == len(pf["trades"]), f"{pf['id']}: counters")
        for r in cl(pf): check(abs(r["net_r"] * r["risk_rs"] - r["result_rs"]) < 0.02 * abs(r["result_rs"]) + 1.0, f"{pf['id']}: closed row arithmetic {r['sym']}")
    # 4. the real run, twice
    def real(name):
        env = dict(os.environ); env.pop("STALK_UNTIL", None); dst = tmp / name
        r = subprocess.run([sys.executable, script, "--out", str(dst), "--old", str(tmp / "none.json")], env=env, capture_output=True, text=True); assert r.returncode == 0, r.stderr[-2000:]
        d = json.loads(dst.read_text(encoding="utf-8")); d["_meta"].pop("built_utc"); return d
    r1, r2_ = real("real1.json"), real("real2.json"); check(r1 == r2_ and r1["_meta"]["start_after"] == "2026-11-17" and len(r1["portfolios"]) == 4, "the real run is byte-stable")
print(f"{n_ok} checks pass" + ("" if os.environ.get("BHAV") else " (BHAV not set: data checks skipped)"))
