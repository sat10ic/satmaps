#!/usr/bin/env python3
"""Tests for paper_portfolio_momentum_soft.py (18 Nov 2026). Run: python3 web/tools/test_paper_portfolio_momentum_soft.py
Always: registration md5, fingerprint, constants, hand-made lines (two pots, brake switching, the read), the history block against design/data/edge_hunt_h.json,
the real file (not started before MOMENTUM_15's first month-end), a started fixture grown in three steps (0 replay conflicts, byte-stable).
With BHAV=<joined 2010-2026 store> and EDGE_LONG_CACHE: the two rule functions on edge hunt F's 2011-2026 line reproduce edge hunt H's fall-brake and 70% rows."""
import json, os, subprocess, sys, tempfile, warnings
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "tools" / "research")); warnings.simplefilter("ignore")
import paper_portfolio_momentum_soft as S
n_ok = 0
def check(c, what):
    global n_ok
    assert c, what
    n_ok += 1

check(S.md5(S.REG) == S.REG_MD5, "registration md5"); check(S.fingerprint() == S.FINGERPRINT, f"fingerprint {S.fingerprint()} != {S.FINGERPRINT}")
check((S.EQ0, S.COST, S.BRAKE_ON, S.BRAKE_OFF, S.BRAKE_SHARE, S.CASH_SHARE) == (150000.0, 0.002, -0.20, -0.10, 0.5, 0.70) and list(S.SPECS) == ["MOMENTUM_15_BRAKE", "MOMENTUM_15_CASH70"], "frozen constants")
check((S.READ_FALL, S.READ_REGAIN, S.READ_MONTHS, S.READ_SHALLOWER) == (-20.0, 0.5, 36, 5.0) and "Never called proven or a recommendation" in S.READ_RULE, "read rule constants")
# hand-made line: Nov start, falls 25% in December, recovers to within 10% in February
days = ["2026-12-01", "2026-12-02", "2026-12-31", "2027-01-01", "2027-01-29", "2027-02-01", "2027-02-26", "2027-03-01", "2027-03-02"]
line = [149700.0, 160000.0, 120000.0, 108000.0, 126000.0, 138600.0, 150000.0, 165000.0, 181500.0]
check(S.month_starts(days) == [3, 5, 7], "month starts")
bt = S.brake_targets(days, line); check(bt == {3: 0.5, 5: 0.5, 7: 1.0}, f"brake: half after the 25% fall, full once within 10% of the high: {bt}")
same, sh = S.two_pots(days, line, 1.0, {i: 1.0 for i in S.month_starts(days)}); check(all(abs(a - b) < 1e-6 for a, b in zip(same, line)) and all(abs(x - 1) < 1e-12 for x in sh), "all in the rule = MOMENTUM_15 itself")
bk, bsh = S.two_pots(days, line, 1.0, bt)
# by hand: full until 2026-12-31 (120000); before 2027-01-01 half moves to cash: S 60000, C 60000 - 60000*0.002 = 59880
s = 60000 * 108000 / 120000; check(abs(bk[3] - (s + 59880)) < 1e-6, "brake by hand, first half-size session")
s *= 126000 / 108000; tot = s + 59880; want = 0.5 * tot; c = tot - want - abs(want - s) * 0.002; s = want * 138600 / 126000; check(abs(bk[5] - (s + c)) < 1e-6, "brake by hand, reset to half at the next month-end")
s *= 150000 / 138600; tot = s + c; moved = tot - s; s2 = tot * 165000 / 150000; c2 = 0 - moved * 0.002; check(abs(bk[7] - (s2 + c2)) < 1e-6 and abs(bsh[7] - s2 / (s2 + c2)) < 1e-12, "brake by hand, back to all of it")
ck, csh = S.two_pots(days, line, 0.70, {i: 0.70 for i in S.month_starts(days)})
check(abs(ck[0] - (105000 * 149700 / 150000 + 45000)) < 1e-6 and abs(ck[2] - (105000 * 120000 / 150000 + 45000)) < 1e-6, "70/30 by hand before the first reset")
tot = ck[2]; s = 105000 * 120000 / 150000; want = 0.7 * tot; c = tot - want - abs(want - s) * 0.002; check(abs(ck[3] - (want * 108000 / 120000 + c)) < 1e-6, "70/30 by hand, first reset")
check(S.worst_fall_pct([150000, 180000, 90000, 200000]) == -50.0 and S.worst_fall_pct([140000.0]) == round(100 * (140000 / 150000 - 1), 2), "worst fall counts from the Rs 1,50,000 start")
check(not S.fell_and_regained([150000, 160000, 130000, 140000]) and S.fell_and_regained([150000, 160000, 127000, 143499, 143500]) and not S.fell_and_regained([150000, 160000, 127000, 143499]), "fell 20% and regained half")
check(S.first_read(line[:3], bk[:3], ck[:3], 0) is None and S.first_read([150000, 160000, 130000], [1, 1, 1], [1, 1, 1], 36) is not None, "read timing")
fr = S.first_read(line, bk, ck, 3); check(fr is not None and fr["momentum_15_worst_fall_pct"] == -32.5 and fr["result"] == ("the brake did its job" if (fr["brake_worst_fall_pct"] - (-32.5) >= 5.0 and fr["brake_return_pct"] >= fr["cash70_return_pct"]) else "no better than a steady 70/30"), f"read arithmetic {fr}")
check(S.first_read([150000, 100000, 130000], [150000, 120000, 135000], [150000, 115000, 136000], 2)["result"] == "no better than a steady 70/30" and S.first_read([150000, 100000, 130000], [150000, 120000, 137000], [150000, 115000, 136000], 2)["result"] == "the brake did its job", "both read outcomes")
# history block = the study file
J = json.loads((ROOT / "design" / "data" / "edge_hunt_h.json").read_text(encoding="utf-8"))["main"]; tmp = Path(tempfile.mkdtemp(prefix="pps_test_")); script = str(HERE / "paper_portfolio_momentum_soft.py")
def run(src, name, old=None):
    r = subprocess.run([sys.executable, script, "--src", str(src), "--out", str(tmp / name)] + (["--old", str(old)] if old else []), capture_output=True, text=True); assert r.returncode == 0, r.stderr[-2000:]
    return json.loads((tmp / name).read_text(encoding="utf-8"))
real = run(S.SRC, "real.json"); hs = real["_meta"]["history"]
check((hs["momentum_15"]["yearly_return_pct"], hs["momentum_15"]["worst_fall_pct"]) == (J["primary"]["yearly_return_pct"], J["primary"]["worst_drawdown_pct"]), "history: the rule as it is = edge_hunt_h.json")
check((hs["brake"]["yearly_return_pct"], hs["brake"]["worst_fall_pct"]) == (J["softeners"]["FALL-BRAKE"]["yearly_return_pct"], J["softeners"]["FALL-BRAKE"]["worst_drawdown_pct"]), "history: fall brake = edge_hunt_h.json")
check((hs["cash70"]["yearly_return_pct"], hs["cash70"]["worst_fall_pct"]) == (J["control_cash_w"]["0.70"]["yearly_return_pct"], J["control_cash_w"]["0.70"]["worst_drawdown_pct"]), "history: 70% in the rule = edge_hunt_h.json")
check((hs["brake_nearby_settings_useful"], hs["brake_nearby_settings"]) == (J["fall_brake_nearby_useful"], len(J["fall_brake_nearby_settings"])), "history: nearby settings = edge_hunt_h.json")
# the real file follows MOMENTUM_15's state
mom = next(p for p in json.loads(S.SRC.read_text(encoding="utf-8"))["portfolios"] if p["id"] == "MOMENTUM_15")
if not mom["equity"]: check(all(p["status"].startswith("not started") and p["equity"] == [] and p["counters"]["end_equity_rs"] == 150000.0 for p in real["portfolios"]) and [p["counters"]["target_share_pct"] for p in real["portfolios"]] == [100.0, 70.0], "not started before MOMENTUM_15's first month-end")
else: check(all(len(p["equity"]) == len(mom["equity"]) for p in real["portfolios"]), "one point per MOMENTUM_15 session")
# a started fixture grown in three steps
fx = {"_meta": {"session": days[-1], "fingerprint": "fixture"}, "portfolios": [{"id": "MOMENTUM_15", "equity": [[d, v, 150000.0] for d, v in zip(days, line)]}]}
def cut(n, name):
    d = json.loads(json.dumps(fx)); d["portfolios"][0]["equity"] = d["portfolios"][0]["equity"][:n]; d["_meta"]["session"] = days[n - 1]; (tmp / name).write_text(json.dumps(d)); return tmp / name
a = run(cut(4, "s4.json"), "a.json"); b = run(cut(7, "s7.json"), "b.json", tmp / "a.json"); c = run(cut(9, "s9.json"), "c.json", tmp / "b.json"); fresh = run(tmp / "s9.json", "fresh.json")
for doc, nm in ((b, "second"), (c, "full")): check(all(v == 0 for v in doc["_meta"]["replay_conflicts"].values()), f"replay conflicts on the {nm} step: {doc['_meta']['replay_conflict_examples']}")
for k in range(2):
    pa, pb, pc, pf = (x["portfolios"][k] for x in (a, b, c, fresh)); check(pc["equity"] == pf["equity"] and pa["equity"] == pc["equity"][:4] and pb["equity"] == pc["equity"][:7], f"{pf['id']}: a past point changed or kept rows != a fresh run")
    check([r[1] for r in pf["equity"]] == [round(v, 2) for v in (bk if k == 0 else ck)] and [r[2] for r in pf["equity"]] == line, f"{pf['id']}: file line = rule functions")
check(fresh["portfolios"][0]["share_changes"] == [["2027-01-01", 0.5], ["2027-03-01", 1.0]] and fresh["portfolios"][0]["tonight"]["brake_on"] is False and b["portfolios"][0]["tonight"]["brake_on"] is True, "brake changes and state")
check(fresh["portfolios"][0]["first_read"] == fresh["portfolios"][1]["first_read"] and fresh["portfolios"][0]["status"] in ("the brake did its job", "no better than a steady 70/30"), "the read is written once, on both accounts")
f2 = run(tmp / "s9.json", "fresh2.json"); f2["_meta"].pop("built_utc"); fresh["_meta"].pop("built_utc"); check(f2 == fresh, "byte-stable apart from built_utc")
tamper = json.loads((tmp / "b.json").read_text()); tamper["portfolios"][0]["equity"][2][1] += 5.0; (tmp / "bt.json").write_text(json.dumps(tamper)); t = run(tmp / "s9.json", "t.json", tmp / "bt.json")
check(t["_meta"]["replay_conflicts"]["MOMENTUM_15_BRAKE"] == 1 and t["portfolios"][0]["equity"][2][1] == tamper["portfolios"][0]["equity"][2][1], "a differing past point is kept as first written and counted")

if os.environ.get("BHAV") and os.environ.get("EDGE_LONG_CACHE"):
    import numpy as np, edge_hunt_f as F
    dates, syms, AC, AO, C, TO, RG, fund = F.stitch(); D = F.build_inputs(dates, AC, AO, C, TO, RG, fund); s0 = D["reb"][0] + 1; pc_ = F.run_portfolio(D, F.SPECS["MOM12_1"], lock=True)["curve"]; dd = dates[s0:]; ln = [float(x) for x in pc_[s0:]]
    def stats(v):
        yrs = (np.datetime64(dd[-1]) - np.datetime64(dd[0])).astype(int) / 365.25; v = np.array(v); return round(100 * ((v[-1] / 150000) ** (1 / yrs) - 1), 1), round(100 * float((v / np.maximum.accumulate(v) - 1).min()), 1)
    ms = S.month_starts(dd); bkL, _ = S.two_pots(dd, ln, 1.0, S.brake_targets(dd, ln)); ckL, _ = S.two_pots(dd, ln, 0.70, {i: 0.70 for i in ms})
    check(stats(bkL) == (J["softeners"]["FALL-BRAKE"]["yearly_return_pct"], J["softeners"]["FALL-BRAKE"]["worst_drawdown_pct"]), f"brake on the 2011-2026 line {stats(bkL)} != edge hunt H")
    check(stats(ckL) == (J["control_cash_w"]["0.70"]["yearly_return_pct"], J["control_cash_w"]["0.70"]["worst_drawdown_pct"]), f"70/30 on the 2011-2026 line {stats(ckL)} != edge hunt H")
print(f"{n_ok} checks pass" + ("" if os.environ.get("BHAV") and os.environ.get("EDGE_LONG_CACHE") else " (BHAV + EDGE_LONG_CACHE not set: the 2011-2026 check skipped)"))
