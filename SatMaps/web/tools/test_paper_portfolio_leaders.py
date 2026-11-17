#!/usr/bin/env python3
"""Tests for paper_portfolio_leaders.py (16 Nov 2026). Run as a script: python3 web/tools/test_paper_portfolio_leaders.py
Always: registration md5, fingerprint, frozen portfolios and read constants, the kill check / drawdown / gate comparison on hand-made rows.
With BHAV set (the NSE daily files), also (every output file goes to SCRATCH, never the repo):
  1. engine: on the full store, the order-record loop equals edge_hunt_a.run_account (trades, equity, counters) for the three portfolios
     from 2026-06-01, and tonight's pool (evening_pool) equals prepare + leader_orders on past evenings, with the stop from the real open
     equal to prepare's;
  2. dry run from 2026-06-01 vs the audited window (edge_hunt_a.prepare / run_account on the store cut 2026-11-13, signals to 2026-09-15):
     same entries, shares and closed results over the overlap, equity equal through the first session after the window's last signal;
  3. dry run from 2026-09-16 = the audited "unseen" block of design/data/edge_hunt_a.json (35 trades, +1.88%);
  4. grow the store: dry runs from 2026-09-16 on stores cut 2026-10-15, then 2026-11-06 (kept file = the first), then full (kept = the
     second): 0 replay conflicts; no finished row or past equity point changes; the kept rows equal a fresh full-store run;
  5. gate, no look-ahead: on the store cut 2026-10-15 the gate portfolio's evenings (state, gated, orders) and equity equal the full store's;
  6. the real run written twice with --out is byte-identical apart from built_utc, and equal to the published copy.
SCRATCH = folder for those files (default: a new temp folder)."""
import json, os, subprocess, sys, tempfile, warnings
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "tools" / "research"))
import paper_portfolio_leaders as L
warnings.simplefilter("ignore")

n_ok = 0
def check(cond, what):
    global n_ok
    assert cond, what
    n_ok += 1


# ---------------------------------------------------------------- frozen block
check(L.md5(L.REG) == L.REG_MD5 == "d4cdd03843887af36525b2b676fff24f", "registration md5")
check(L.fingerprint() == L.FINGERPRINT, f"fingerprint {L.fingerprint()} != {L.FINGERPRINT}")
check(L.START_AFTER == "2026-11-16" and list(L.PORTFOLIOS) == ["LEADER_ACCOUNT", "LEADER_ACCOUNT_GATE", "LEADER_ACCOUNT_ATR2"], "start and portfolios")
check(L.cfg_of("LEADER_ACCOUNT") == dict(L.EH.BASE, seasoned=True) and L.EH.BASE == {"thr": 95, "rank": "rs63", "max_open": 8, "max_new": 2, "risk": 0.01, "stop": "LOW3", "exit": "HALF3", "gate": None}, "baseline = edge hunt A BASE")
check(L.cfg_of("LEADER_ACCOUNT_GATE")["gate"] == "not_falling" and L.cfg_of("LEADER_ACCOUNT_ATR2")["stop"] == "ATR2", "variants")
check((L.EH.EQ0, L.EH.CAP, L.EH.HEAT, L.EH.COST_SIDE, L.EH.HORIZON, L.EH.SEASONED_AT) == (150000.0, 0.25, 0.12, 0.002, 40, 20), "engine constants")
check([L.PORTFOLIOS[k]["first_read_closed"] for k in L.PORTFOLIOS] == [40, 40, 30] and L.READ_WEEKS == 26 and L.KILL_DD_PCT == -35.0 and L.GATE_COMPARE_AFTER_FALLING == 10, "read constants")
check((L.STUDY_5R_PER_100, L.RANDOM_5R_PER_100) == (5.48, 2.2), "reference rates")
EHJ = json.loads((ROOT / "design" / "data" / "edge_hunt_a.json").read_text(encoding="utf-8"))
check(EHJ["big_winners"]["real"]["per_100_trades"] == 5.48 and EHJ["controls"]["RANDOM_ALL"]["pooled_large_winner_rate_per_100_median_start"] == 2.2, "reference rates traced to edge_hunt_a.json")
check("proven" not in json.dumps(L.PORTFOLIOS).lower() and "never calls a portfolio proven" in L.READ_RULE, "no 'proven' label")

# ---------------------------------------------------------------- read rules on hand-made rows
def rows(rs, start="2026-11-18"):
    return [{"sym": f"S{k}", "signal_date": start, "exit_date": f"2027-{1 + k // 28:02d}-{1 + k % 28:02d}", "net_r": r} for k, r in enumerate(rs)]
check(L.kill_check("LEADER_ACCOUNT", 25, rows([0.1] * 60), -10) is None, "no read before 26 weeks")
check(L.kill_check("LEADER_ACCOUNT", 30, rows([0.1] * 39), -10) is None, "no read before 40 closed")
check(L.kill_check("LEADER_ACCOUNT_ATR2", 26, rows([0.1] * 30), -10) is not None, "ATR2 reads at 30 closed")
k = L.kill_check("LEADER_ACCOUNT", 26, rows([1.5, -1.0] * 20), -20.0)
check(k["result"] == "kill check passed: keep running" and not k["drawdown_beyond_35"], "pass when range not wholly below zero")
k = L.kill_check("LEADER_ACCOUNT", 26, rows([1.5, -1.0] * 20), -35.01)
check(k["result"] == "stopped" and k["drawdown_beyond_35"], "stopped on drawdown beyond -35%")
check(L.kill_check("LEADER_ACCOUNT", 26, rows([1.5, -1.0] * 20), -35.0)["result"] != "stopped", "exactly -35% is not beyond")
k = L.kill_check("LEADER_ACCOUNT", 26, rows([-1.0, -0.8, -1.1, -0.2] * 10), -20.0)
check(k["result"] == "stopped" and k["net_r_range_wholly_below_zero"] and k["net_r_per_trade"]["hi"] < 0, "stopped on net R range below zero")
check(L.max_dd_pct([["d1", 140000.0, None], ["d2", 160000.0, None], ["d3", 120000.0, None]]) == -25.0, "drawdown from the high")
check(L.max_dd_pct([["d1", 135000.0, None]]) == -10.0, "drawdown counts the Rs 1,50,000 start")

BHAV = os.environ.get("BHAV")
if not BHAV:
    print(f"test_paper_portfolio_leaders: {n_ok} checks PASS (BHAV not set: data checks skipped)"); sys.exit(0)

SCR = Path(os.environ.get("SCRATCH") or tempfile.mkdtemp(prefix="ppl_test_")); SCR.mkdir(parents=True, exist_ok=True)
check(not str(SCR.resolve()).startswith(str(ROOT.parent.resolve())), "scratch outside the repo")
SCRIPT = HERE / "paper_portfolio_leaders.py"


def ledger(args, until=None):
    env = dict(os.environ); env.pop("STALK_UNTIL", None)
    if until: env["STALK_UNTIL"] = until
    r = subprocess.run([sys.executable, str(SCRIPT)] + args, cwd=str(ROOT), env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-3000:]
    return r.stdout


def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))


def pf(doc, pid): return next(x for x in doc["portfolios"] if x["id"] == pid)


# ---------------------------------------------------------------- 1. engine and tonight's pool, in process (full store)
import panel_fixed as PF, liquid_age as LA, edge_hunt_a as EH
os.environ.pop("STALK_UNTIL", None)
with np.errstate(all="ignore"):
    P = PF.load_panel(); AGE = LA.liquid_age(LA.liquid_list(P))
    dates = [str(d) for d in P.dates]; T = P.T
    t06 = int(np.searchsorted(np.array(dates), "2026-06-01", side="left"))
    EH.SCRATCH = Path(tempfile.mkdtemp(prefix="ppl_eh_")); P._key = "test_full"
    days = EH.prepare(P, AGE, t06, T - 2)
    for pid in L.PORTFOLIOS:
        cfg = L.cfg_of(pid); o = EH.leader_orders(days, cfg)
        res = L.account_log(P, days, cfg, t06, o, T - 1)
        check(L.engine_equal(P, days, cfg, t06, o, T - 1, res), f"{pid}: order-record loop == edge_hunt_a.run_account (trades, equity, counters)")
        check(sum(len(ev["rows"]) for ev in res["book"].values()) >= res["counts"]["entries"], f"{pid}: every entry has an order row")
    o = EH.leader_orders(days, L.cfg_of("LEADER_ACCOUNT")); n_ev = 0
    import stalk_core, asym_core as A
    for t in sorted(days)[::7]:
        S = stalk_core.score_day(P, t); js, rs, adr, state, _ = L.evening_pool(P, AGE, t, S); d = days[t]
        check(list(js) == [int(d["js"][i]) for i in o[t]] and state == d["state"], f"tonight's pool == prepare + leader_orders on {dates[t]}")
        if o[t].size:
            i = o[t]; ent = d["entry"][i]; st, _, _, _ = A.apply_bounds(ent, A.stop_raw(P, "LOW3", t, js, ent, adr), adr)
            ok = np.isfinite(d["stop"]["LOW3"][i])
            check(np.allclose(st[ok], d["stop"]["LOW3"][i][ok], rtol=0, atol=1e-9), f"tonight's stop formula == prepare's with the real open, {dates[t]}")
        n_ev += 1
    check(n_ev >= 15, "pool compared on 15+ evenings")
    del P, days

# ---------------------------------------------------------------- 2. dry run from 2026-06-01 vs the audited window
ledger(["--dry-run", "2026-06-01", str(SCR / "dry0601.json")])
D6 = load(SCR / "dry0601.json")
check(all(v == 0 for v in D6["_meta"]["replay_conflicts"].values()), "dry run 06-01: no conflicts")
os.environ["STALK_UNTIL"] = "2026-11-13"
with np.errstate(all="ignore"):
    Pw = PF.load_panel(); AGEw = LA.liquid_age(LA.liquid_list(Pw)); Pw._key = "test_window"
    dw = [str(d) for d in Pw.dates]; daysw = EH.prepare(Pw, AGEw)
os.environ.pop("STALK_UNTIL")
tw0 = min(t for t in daysw if dw[t] >= "2026-06-01"); last_sig = dw[max(daysw)]
check(last_sig == "2026-09-15", f"audited window's last signal {last_sig}")
for pid in L.PORTFOLIOS:
    cfg = L.cfg_of(pid); o = EH.leader_orders(daysw, cfg)
    ref = EH.run_account(Pw, daysw, cfg, tw0, lambda t, d: o.get(t), Pw.T - 1)
    mine = pf(D6, pid)
    a = sorted((Pw.syms[x["sym_j"]], dw[x["entry_session"]], x["shares"]) for x in ref["trades"])
    b = sorted((x["sym"], x["fill_date"], x["shares"]) for x in mine["trades"] if x["signal_date"] <= last_sig)
    check(a == b, f"{pid}: entries and shares over the overlap ({len(a)} vs {len(b)})")
    ca = sorted((Pw.syms[x["sym_j"]], dw[x["entry_session"]], round(x["pnl"], 2), round(x["r_net"], 4)) for x in ref["trades"] if not x["open"])
    cb = sorted((x["sym"], x["fill_date"], x["result_rs"], x["net_r"]) for x in mine["trades"] if x["status"] == "closed" and x["signal_date"] <= last_sig and x["exit_date"] <= "2026-11-13")
    check(ca == cb, f"{pid}: closed results over the overlap ({len(ca)} vs {len(cb)})")
    eqw = {dw[tw0 + 1 + k]: v for k, v in enumerate(ref["curve"])}
    upto = dw[max(daysw) + 1]
    pts = [(d_, v) for d_, v, _ in mine["equity"] if d_ <= upto]
    check(len(pts) > 60 and all(abs(eqw[d_] - v) <= 0.01 for d_, v in pts), f"{pid}: equity equal through {upto} ({len(pts)} sessions)")
    print(f"  {pid}: overlap {len(a)} entries, {len(ca)} closed, equity {len(pts)} sessions equal")
del Pw, daysw

# ---------------------------------------------------------------- 3. dry run from 2026-09-16 = the audited unseen block
ledger(["--dry-run", "2026-09-16", str(SCR / "dry0916.json")])
D9 = load(SCR / "dry0916.json"); U = EHJ["unseen"]; b0 = pf(D9, "LEADER_ACCOUNT")
mine = sorted((x["sym"], x["fill_date"], x.get("net_r", x.get("net_r_now")), x.get("result_rs", x.get("result_rs_now")), x["status"] == "open") for x in b0["trades"])
aud = sorted((x["sym"], x["entry"], x["r_net"], x["pnl"], x["open"]) for x in U["trades_list"])
check(mine == aud, "unseen block: same 35 trades, R and rupees")
check(b0["counters"]["return_pct"] == U["account"]["return_pct"] and b0["counters"]["max_drawdown_pct"] == U["account"]["max_drawdown_pct"]
      and b0["counters"]["hold_every_seasoned_stock_pct"] == U["hold_every_stock_pct"] and b0["counters"]["closed_trades"] == U["closed"], "unseen block: return, drawdown, holding, closed")

# ---------------------------------------------------------------- 4. grow the store; 5. gate no look-ahead
ledger(["--dry-run", "2026-09-16", str(SCR / "g1.json")], until="2026-10-15")
ledger(["--dry-run", "2026-09-16", str(SCR / "g2.json"), "--old", str(SCR / "g1.json")], until="2026-11-06")
ledger(["--dry-run", "2026-09-16", str(SCR / "g3.json"), "--old", str(SCR / "g2.json")])
G = [load(SCR / f"g{k}.json") for k in (1, 2, 3)]
for k in (1, 2):
    check(all(v == 0 for v in G[k]["_meta"]["replay_conflicts"].values()), f"grow step {k + 1}: 0 replay conflicts {G[k]['_meta']['replay_conflicts']}")
for pid in L.PORTFOLIOS:
    for a, b, tag in ((G[0], G[1], "cut 10-15 -> 11-06"), (G[1], G[2], "11-06 -> full"), (G[0], D9, "cut 10-15 -> fresh full"), (G[2], D9, "kept full -> fresh full")):
        pa, pb = pf(a, pid), pf(b, pid)
        eb = {r[0]: r for r in pb["equity"]}; ob = {r["signal_date"]: r for r in pb["orders"]}
        tb = {(r["sym"], r["signal_date"]): r for r in pb["trades"] if r["status"] == "closed"}
        check(all(eb.get(r[0]) == r for r in pa["equity"]), f"{pid} {tag}: past equity points unchanged")
        check(all(ob.get(r["signal_date"]) == r for r in pa["orders"]), f"{pid} {tag}: final evenings' orders unchanged")
        check(all(tb.get((r["sym"], r["signal_date"])) == r for r in pa["trades"] if r["status"] == "closed"), f"{pid} {tag}: closed trades unchanged")
    check(len(pf(G[0], pid)["equity"]) < len(pf(G[1], pid)["equity"]) < len(pf(G[2], pid)["equity"]), f"{pid}: the store grew")
gc, gf = pf(G[0], "LEADER_ACCOUNT_GATE"), pf(D9, "LEADER_ACCOUNT_GATE")
fo = {r["signal_date"]: r for r in gf["orders"]}
check(all((fo[r["signal_date"]]["market_state"], fo[r["signal_date"]]["gated"]) == (r["market_state"], r["gated"]) for r in gc["orders"]), "gate: same state and gated flag on the cut store")
check(sum(r["gated"] for r in gc["orders"]) > 0 and all(r["gated"] == (r["market_state"] == "falling") for r in gc["orders"]), "gate: gated exactly on falling evenings")
print(f"  gate on the cut store: {sum(r['gated'] for r in gc['orders'])} of {len(gc['orders'])} evenings gated, all equal to the full store")

# ---------------------------------------------------------------- 6. real run: byte-stable, equal to the published copy
ledger(["--out", str(SCR / "real1.json")]); ledger(["--out", str(SCR / "real2.json")])
def strip(p):
    d = load(p); d["_meta"].pop("built_utc"); return json.dumps(d, sort_keys=True)
check(strip(SCR / "real1.json") == strip(SCR / "real2.json"), "real run byte-stable apart from built_utc")
check(strip(SCR / "real1.json") == strip(L.OUT) and L.md5(L.OUT) == L.md5(L.KEEP), "equal to the published copy; design copy identical")
print(f"test_paper_portfolio_leaders: {n_ok} checks PASS (scratch {SCR})")
