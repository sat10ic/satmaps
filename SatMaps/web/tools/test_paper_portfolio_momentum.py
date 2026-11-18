#!/usr/bin/env python3
"""Tests for paper_portfolio_momentum.py (18 Nov 2026). Run: BHAV=<folder> python3 web/tools/test_paper_portfolio_momentum.py
Always: registration md5, fingerprint, frozen constants, the history block against design/data/edge_hunt_f.json, the kill check, finality helper.
With BHAV (outputs to a temp folder only):
  1. tonight's preview = an independent ranking written here (strongest 15 liquid stocks), sized a fifteenth each in whole shares;
  2. a dry run started early in 2026 = an independent month-by-month replay written here (same end value, same holdings), and its benchmark column = run_all_liquid;
  3. grow the store (cuts 2026-06-15, 2026-09-10, full): 0 replay conflicts, no past equity point or finished trade changes, kept rows = a fresh run;
  4. the real run twice is byte-identical apart from built_utc, not started, 15 would-buy rows."""
import json, os, subprocess, sys, tempfile, warnings
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "tools" / "research")); warnings.simplefilter("ignore")
import paper_portfolio_momentum as M
F = M.F
n_ok = 0
def check(c, what):
    global n_ok
    assert c, what
    n_ok += 1

check(M.md5(M.REG) == M.REG_MD5, "registration md5"); check(M.fingerprint() == M.FINGERPRINT, f"fingerprint {M.fingerprint()} != {M.FINGERPRINT}")
check((M.START_AFTER, M.PID, M.SPEC, M.COST, M.EQ0) == ("2026-11-17", "MOMENTUM_15", {"look": 252, "k": 15, "buf": 30, "trend": False}, 0.002, 150000.0), "frozen constants")
check(M.SPEC == F.SPECS["MOM12_1"], "the account's rule is edge hunt F's primary")
check((M.KILL_REBALANCES, M.KILL_DD_PCT, M.KILL_BEHIND_POINTS) == (12, -60.0, -25.0), "kill limits")
check("proven" not in M.WORDS and "Never called proven or a recommendation" in M.READ_RULE, "no 'proven' label")
# the history block is the study file's own lock-rule figures
J = json.loads((ROOT / "design" / "data" / "edge_hunt_f.json").read_text(encoding="utf-8")); L = J["lock_rule"]["MOM12_1"]; Hh = M.HISTORY
check((Hh["yearly_return_pct"], Hh["worst_fall_pct"], Hh["years_ahead"], Hh["by_year_pct"]) == (L["yearly_return_pct"], L["worst_drawdown_pct"], L["years_beating_all"], L["by_year_pct"]), "history = edge_hunt_f.json lock rule")
check((Hh["every_liquid_stock_yearly_pct"], Hh["every_liquid_stock_worst_fall_pct"], Hh["every_liquid_stock_by_year_pct"]) == (J["ALL"]["yearly_return_pct"], J["ALL"]["worst_drawdown_pct"], J["ALL"]["by_year_pct"]), "history benchmark = edge_hunt_f.json ALL")
check(Hh["losing_years"] == sum(v < 0 for v in L["by_year_pct"].values()) == 7 and Hh["years"] == len(L["by_year_pct"]) == 16, "losing years counted from the yearly figures")
check(Hh["years_ahead"] == sum(L["by_year_pct"][y] > J["ALL"]["by_year_pct"][y] for y in L["by_year_pct"] if y != "2026") and Hh["years_compared"] == J["MOM12_1"]["full_years"] == 15, "years ahead counted from the yearly figures (2026, a part year, left out as in the study)")
# kill check
check(M.kill_check(11, -70.0, 0.0, -70.0) is None and M.kill_check(12, 5.0, 4.0, -20.0)["result"] == "kill check passed: keep running", "kill check timing")
check(M.kill_check(12, 5.0, 4.0, -60.01)["result"] == "stopped" and M.kill_check(12, 5.0, 4.0, -60.0)["result"] != "stopped", "fall limit")
check(M.kill_check(12, -10.0, 15.01, -20.0)["result"] == "stopped" and M.kill_check(12, -10.0, 15.0, -20.0)["result"] != "stopped", "behind-the-benchmark limit")
check(M.max_dd_pct([["a", 150000.0, 0], ["b", 180000.0, 0], ["c", 90000.0, 0], ["d", 200000.0, 0]]) == -50.0, "worst fall arithmetic")
check(M.month_end_tonight_likely("2026-11-30") and not M.month_end_tonight_likely("2026-11-27") and M.month_end_tonight_likely("2026-10-30") and not M.month_end_tonight_likely("2026-11-17"), "month-end hint")
cf = []; kept = M.keep_first([["d1", 1.0], ["d2", 2.5]], [["d1", 1.0], ["d2", 2.0], ["d0", 0.5]], lambda r: r[0], "equity point", cf)
check(kept == [["d1", 1.0], ["d2", 2.0], ["d0", 0.5]] and len(cf) == 2, "finality keeps the first-written row and counts both kinds of conflict")

if os.environ.get("BHAV"):
    P = M.PC.load_panel(); dates = [str(d) for d in P.dates]; T = len(dates); syms = [str(s) for s in P.syms]; fund = M.A.fund_symbol_mask(P)
    def liquid_scores(r):
        """independent: liquid stocks and their 12-month strength on evening r"""
        out = {}
        for j in range(P.N):
            ac = P.AC[r - 251:r + 1, j]
            if fund[j] or not np.isfinite(P.AC[r, j]) or np.isfinite(ac).sum() < 240 or not (P.C[r, j] >= 20.0): continue
            if not (np.nanmedian(P.TO[r - 19:r + 1, j]) >= 500.0) or np.nanmedian(P.rng[r - 249:r + 1, j]) < 0.4: continue
            s = P.AC[r - 21, j] / P.AC[r - 252, j] - 1
            if np.isfinite(s): out[j] = float(s)
        return out
    # 1. tonight's preview
    tmp = Path(tempfile.mkdtemp(prefix="ppm_test_")); script = str(HERE / "paper_portfolio_momentum.py")
    def run(args, dst, until=None):
        env = dict(os.environ); env.pop("STALK_UNTIL", None)
        if until: env["STALK_UNTIL"] = until
        r = subprocess.run([sys.executable, script] + [str(x) for x in args], env=env, capture_output=True, text=True); assert r.returncode == 0, r.stderr[-2000:]
        return json.loads(Path(dst).read_text(encoding="utf-8"))
    def real_(name):
        d = run(["--out", tmp / name, "--old", tmp / "none.json"], tmp / name); d["_meta"].pop("built_utc"); return d
    r1 = real_("real1.json"); pf = r1["portfolios"][0]; sc = liquid_scores(T - 1); top = sorted(sc, key=lambda j: -sc[j])
    rows = pf["tonight"]["rows"]; check(pf["status"].startswith("not started") and pf["equity"] == [] and pf["trades"] == [] and pf["counters"]["end_equity_rs"] == 150000.0, "not started before the first month-end")
    check(pf["tonight"]["liquid_stocks_ranked"] == len(sc), f"liquid stocks {pf['tonight']['liquid_stocks_ranked']} != independent {len(sc)}")
    check(len(rows) == 15 and all(r["action"] == "buy" for r in rows), "15 would-buy rows")
    cash = 150000.0; want = []
    for j in top:
        if len(want) == 15: break
        n = int(np.floor(min(10000.0, cash / 1.002) / P.C[T - 1, j]))
        if n <= 0: continue
        want.append((syms[j], top.index(j) + 1, n)); cash -= n * P.C[T - 1, j] * 1.002
    check([(r["sym"], r["rank"], r["shares"]) for r in rows] == want, f"preview != independent ranking: {[(r['sym'], r['rank'], r['shares']) for r in rows][:4]} vs {want[:4]}")
    for r in rows: check(abs(r["strength_pct"] - 100 * sc[syms.index(r["sym"])]) < 0.006 and abs(r["value_rs"] - r["shares"] * r["estimated_entry"]) < 0.01 and r["value_rs"] <= 10000.0, f"row arithmetic {r['sym']}")
    check(pf["tonight"]["orders"] and all(o["exit_price"] is None and o["risk_rs"] is None for o in pf["tonight"]["orders"]), "no exit price: the rule has no stop-loss")
    # 2. a started account against an independent replay
    START = "2026-01-01"; fresh = run(["--dry-run", START, tmp / "fresh.json"], tmp / "fresh.json"); pf = fresh["portfolios"][0]
    ends = [t for t in range(253, T - 1) if dates[t][:7] != dates[t + 1][:7] and dates[t] >= START]; check(len(ends) >= 9 and pf["counters"]["rebalances_done"] == len(ends) and pf["first_signal_evening"] == dates[ends[0]], f"month-ends {len(ends)}")
    cash = 150000.0; hold = {}; last = np.full(P.N, np.nan); curve = {}; n_closed = 0
    for u in range(ends[0], T):
        if (u - 1) in ends:
            r = u - 1; sc = {j: s for j, s in liquid_scores(r).items() if np.isfinite(P.AO[u, j])}; order = sorted(sc, key=lambda j: -sc[j]); rk = {j: i for i, j in enumerate(order)}
            pxo = np.where(np.isfinite(P.AO[u]), P.AO[u], last); eq = cash + sum(n * pxo[j] for j, n in hold.items())
            for j in list(hold):
                locked_down = P.rng[u, j] == 0 and P.AO[u, j] < last[j]
                if rk.get(j, 10 ** 9) >= 30 and np.isfinite(pxo[j]) and not locked_down: cash += hold.pop(j) * pxo[j] * 0.998; n_closed += 1
            for j in order:
                if len(hold) >= 15: break
                if j in hold or P.rng[u, j] == 0: continue
                raw = P.AO[u, j] * P.C[u, j] / P.AC[u, j]; n = int(np.floor(min(eq / 15, cash / 1.002) / raw))
                if n <= 0: continue
                cash -= n * raw * 1.002; hold[j] = n * raw / P.AO[u, j]
        last = np.where(np.isfinite(P.AC[u]), P.AC[u], last); curve[dates[u]] = cash + sum(n * last[j] for j, n in hold.items())
    eq_doc = {r[0]: r[1] for r in pf["equity"]}; check(list(eq_doc) == dates[ends[0] + 1:], "one equity point per session from the first buys")
    check(all(abs(eq_doc[d] - curve[d]) < 0.011 for d in eq_doc), f"account line != independent replay (end {pf['equity'][-1][1]} vs {curve[dates[-1]]:.2f})")
    check(sorted(r["sym"] for r in pf["open_positions"]) == sorted(syms[j] for j in hold) and pf["counters"]["closed_trades"] == n_closed and len(hold) <= 15, "holdings and finished trades = independent replay")
    check(abs(pf["counters"]["cash_rs"] + sum(r["value_now_rs"] for r in pf["open_positions"]) - pf["counters"]["end_equity_rs"]) < 0.2, "cash + holdings = account value")
    D, _ = M.inputs(P, START, "left"); bench = F.run_all_liquid(D, M.COST); check(all(abs(r[2] - bench[dates.index(r[0])]) < 0.006 for r in pf["equity"]), "benchmark column = every liquid stock, monthly")
    acts = {r["sym"]: r["action"] for r in pf["tonight"]["rows"]}; check(all(acts[r["sym"]] in ("hold", "sell") for r in pf["open_positions"]) and sum(a != "sell" for a in acts.values()) <= 15, "preview rows: holdings held or sold, never more than 15 kept")
    check(sorted(pf["tonight"]["would_sell"]) == sorted(s for s, a in acts.items() if a == "sell"), "would-sell list = sell rows")
    for r in pf["tonight"]["rows"]:
        if r["action"] == "sell": check(r["rank"] is None or r["rank"] > 30, f"sell only outside the top 30: {r}")
        if r["action"] == "hold": check(r["rank"] is not None and r["rank"] <= 30, f"hold only inside the top 30: {r}")
    del P
    # 3. grow the store
    a = run(["--dry-run", START, tmp / "a.json"], tmp / "a.json", "2026-06-15"); b = run(["--dry-run", START, tmp / "b.json", "--old", tmp / "a.json"], tmp / "b.json", "2026-09-10"); c = run(["--dry-run", START, tmp / "c.json", "--old", tmp / "b.json"], tmp / "c.json")
    for doc, nm in ((b, "second"), (c, "full")): check(doc["_meta"]["replay_conflicts"] == {"MOMENTUM_15": 0}, f"replay conflicts on the {nm} store: {doc['_meta'].get('replay_conflict_examples')}")
    pa, pb, pc = (x["portfolios"][0] for x in (a, b, c)); cl = lambda p: [r for r in p["trades"] if r["status"] == "closed"]
    check(pc["equity"] == pf["equity"] and cl(pc) == cl(pf), "kept rows != a fresh full-store run")
    check(pa["equity"] == pc["equity"][:len(pa["equity"])] and pb["equity"] == pc["equity"][:len(pb["equity"])] and len(pa["equity"]) > 60, "a past equity point changed")
    ca = {(r["sym"], r["fill_date"]): r for r in cl(pb)}; cc = {(r["sym"], r["fill_date"]): r for r in cl(pc)}; check(len(ca) > 0 and all(cc.get(k) == v for k, v in ca.items()), "a finished trade changed")
    # 4. the real run, twice
    r2_ = real_("real2.json"); check(r1 == r2_ and r1["_meta"]["start_after"] == "2026-11-17" and len(r1["portfolios"]) == 1, "the real run is byte-stable")
print(f"{n_ok} checks pass" + ("" if os.environ.get("BHAV") else " (BHAV not set: data checks skipped)"))
