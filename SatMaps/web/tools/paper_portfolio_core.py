#!/usr/bin/env python3
"""Four more forward paper accounts (18 Nov 2026): core-hold exit, wider stop floor, dip and gap entries. PAPER ONLY: no real order.

Registration: design/PAPER_PORTFOLIO_CORE_PREREG_2026-11-18.md (written before any forward row; md5-guarded). Rs 1,50,000 each, run forward
from the first signal evening after the 17 Nov 2026 close by edge hunt D's engine, imported from tools/research/edge_hunt_d.py
(run_account_d, build_orders, make_days, core_class, slow_lines) and edge_hunt_d2.py (wide_floor_days), on web/tools/panel_ca.load_panel.
The document has the shape of paper_portfolio_leaders.json.

  LEADER_CORE20     leaders, standard stop floor, half sold at 3x risk then the core held to two closes under the 20-session average
  LEADER_WIDE       leaders, wide stop floor (1.0 usual move or 3.5%), swing exit
  DIP_CORE20_WIDE   leaders 1.637+ usual moves under their 20-session high, wide floor, core exit
  GAP_CORE20        gapped up 5%+ and held, stop at the signal day's low, core exit

Finality: equity points, evenings' orders and closed trades are kept as first written; the account is replayed from the start each run and
any replayed final row that differs is counted in _meta.replay_conflicts. Byte-stable apart from _meta.built_utc.
Usage, from SatMaps/:
  BHAV=<folder> python3 web/tools/paper_portfolio_core.py                          (writes web/public/data + design/data)
  BHAV=<folder> python3 web/tools/paper_portfolio_core.py --out FILE [--old FILE]
  BHAV=<folder> python3 web/tools/paper_portfolio_core.py --dry-run 2026-06-01 FILE [--old FILE]   (check only; FILE outside the repo)
Test: python3 web/tools/test_paper_portfolio_core.py
"""
# ============================================================================================================== FROZEN 18 Nov 2026
REG_REL = "design/PAPER_PORTFOLIO_CORE_PREREG_2026-11-18.md"
REG_MD5 = "d7b962447cde8be7da052bc6aaf0edfc"
START_AFTER = "2026-11-17"
SPECS = {
    "LEADER_CORE20": {"entry": "LEADER", "exit": "CORE_E20", "floor": "std", "stop": "LOW3", "first_read_closed": 40,
                      "words": "seasoned stocks with strength rank 95+, strongest first; buy at the next open; exit price if wrong under the 3-session low (at least half, at most 2.5 usual daily moves); "
                               "half sold at 3x the risk; the other half held, with no time limit, until two closes in a row under its 20-session average"},
    "LEADER_WIDE": {"entry": "LEADER", "exit": "SWING", "floor": "wide", "stop": "LOW3", "first_read_closed": 40,
                    "words": "seasoned stocks with strength rank 95+, strongest first; buy at the next open; exit price if wrong under the 3-session low but never closer than 1 usual daily move or 3.5%; "
                             "half sold at 3x the risk, the rest trailed under the 5-session low; 40-session limit"},
    "DIP_CORE20_WIDE": {"entry": "DIP", "exit": "CORE_E20", "floor": "wide", "stop": "LOW3", "first_read_closed": 40,
                        "words": "strength rank 95+ and at least 1.637 usual daily moves under its 20-session high, strongest first; buy at the next open; exit price if wrong never closer than 1 usual daily move or 3.5%; "
                                 "half sold at 3x the risk; the other half held until two closes in a row under its 20-session average"},
    "GAP_CORE20": {"entry": "GAP", "exit": "CORE_E20", "floor": "std", "stop": "DAYLOW", "first_read_closed": 30,
                   "words": "opened 5%+ above the previous close and closed at or above its open, by strength rank; buy at the next open; exit price if wrong at that day's low (at least half, at most 2.5 usual daily moves); "
                            "half sold at 3x the risk; the other half held until two closes in a row under its 20-session average"},
}
COMMON = "seasoned stocks trading Rs 5 crore+ a day; up to 2 new a day and 8 open; risk 1% of equity a trade, 25% position cap, 12% total open risk cap; cost 0.20% a side"
READ_WEEKS, KILL_DD_PCT, PAIR_CLOSED = 26, -35.0, 40
READ_RULE = ("Kill check at the first run with 26+ weeks run AND 40+ closed trades (GAP_CORE20: 30): 'stopped' if max drawdown (equity line from Rs 1,50,000) is beyond -35%, or the whole 90% range "
             "of net R per closed trade is below zero (asym_core.boot, closed trades in exit order, blocks of 10, 2,000 draws, seed 11); otherwise 'kill check passed: keep running'. Written once. "
             "LEADER_CORE20 and LEADER_WIDE are shown beside LEADER_ACCOUNT (older loader) once each has 40 closed trades, no verdict. The decisive read is the local 2010 re-run or about 30 months "
             "forward. This file never calls an account proven or an edge.")
# ==================================================================================================================================
import hashlib, inspect, json, sys, tempfile, warnings
from datetime import date, datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]
sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "tools" / "research"))
warnings.simplefilter("ignore")
import stalk_core
from stalk_core import score_day, rank_pct
import asym_core as A
import panel_fixed as PF
import panel_ca as PC
import liquid_age as LA
import edge_hunt_d as D
import edge_hunt_d2 as D2
E, C = D.E, D.C
PUB, DATA = ROOT / "web" / "public" / "data", ROOT / "design" / "data"
OUT, KEEP = PUB / "paper_portfolio_core.json", DATA / "paper_portfolio_core.json"
REG = ROOT / REG_REL; EQ0 = E.EQ0


def md5(p): return hashlib.md5(Path(p).read_bytes()).hexdigest()


def check_registration():
    h = md5(REG)
    if h != REG_MD5: raise SystemExit(f"registration {REG_REL} changed (md5 {h} != {REG_MD5}); refusing to run")
    return h


# ---------------------------------------------------------------- rule functions
def account_inputs(P, days, pid):
    """(orders, evening arrays) of one account on prepared days"""
    sp = SPECS[pid]; orders = D.build_orders(P, days)[sp["entry"]]
    dd = D2.wide_floor_days(P, days, sp["stop"]) if sp["floor"] == "wide" else D.make_days(P, days, sp["stop"], "OPEN")
    return orders, dd


def make_exit(P, pid, lines=None):
    wk, W10, E20 = lines if lines is not None else D.slow_lines(P); Core = D.core_class(A, wk, W10, E20)
    if SPECS[pid]["exit"] == "SWING": return lambda j, u, entry, stop: A.HalfTrail(P, j, u, entry, stop)
    return lambda j, u, entry, stop: Core(P, j, u, entry, stop, "E20")


def run_one(P, days, pid, t_start, u_last, lines=None):
    orders, dd = account_inputs(P, days, pid)
    return D.run_account_d(P, dd, D.CFG, t_start, lambda t, d: orders.get(t), u_last, make_exit(P, pid, lines)), orders, dd


def evening_inputs(P, AGE, t, S):
    """the evening arrays the entries need, by edge_hunt_a.prepare's own definitions, without the next session"""
    js = np.where(A.universe(P, t, S))[0]; adr = S["adr"][js]
    with np.errstate(all="ignore"):
        to20 = np.nanmedian(P.TO[t - 19:t + 1, js], axis=0); hi20 = np.nanmax(P.AH[t - 19:t + 1, js], axis=0)
        return {"js": js, "adr": adr, "rs63": S["rs"][js], "age": AGE[t, js], "to20": to20, "state": S["state"], "dist20h": (hi20 / P.AC[t, js] - 1) * 100 / adr}


def plan_stop(P, pid, t, js, entry, adr):
    """the stop from an entry estimate, by the account's stop kind and floor (make_days / wide_floor_days arithmetic). Returns (stop, too wide)"""
    sp = SPECS[pid]
    with np.errstate(all="ignore"):
        raw = A.stop_raw(P, sp["stop"], t, js, entry, adr)
        if sp["floor"] == "wide":
            risk = (entry - raw) / entry * 100; floor = np.maximum(adr, 3.5); ceil = np.maximum(2.5 * adr, floor)
            return np.where(np.isfinite(risk) & (risk < floor), entry * (1 - floor / 100), raw), np.isfinite(risk) & (risk > ceil)
        st, _, tw, _ = A.apply_bounds(entry, raw, adr)
        return st, tw


def tonight_plan(P, AGE, pid, t, cash, pos):
    S = score_day(P, t)
    if S is None: return {"orders": [], "none_because": "the evening cannot be scored (score_day returned None)"}
    d = evening_inputs(P, AGE, t, S); o = D.build_orders(P, {t: d})[SPECS[pid]["entry"]][t]; cfg = D.CFG
    head = {"signal_evening": str(P.dates[t]), "market_state": d["state"], "breadth_above_50d_pct": round(float(S["breadth"]), 1), "pool": int(len(o))}
    entry = P.AC[t, d["js"]]; st, tw = plan_stop(P, pid, t, d["js"], entry, d["adr"]); f = P.C[t, d["js"]] / P.AC[t, d["js"]]
    eq = cash + sum(p.value() for p in pos); held = {p.j for p in pos}; open_n = len(pos); room = E.HEAT * eq - sum(p.open_risk() for p in pos)
    out = []; new = 0; cash_left = cash; why_end = None
    for i in o:
        if new >= cfg["max_new"] or open_n >= cfg["max_open"]:
            why_end = f"{cfg['max_open']} open" if open_n >= cfg["max_open"] else f"{cfg['max_new']} new already"; break
        j = int(d["js"][i])
        if j in held or not np.isfinite(entry[i]) or not np.isfinite(d["adr"][i]) or tw[i] or not (entry[i] - st[i] > 0): continue
        e_raw, r_raw = float(entry[i] * f[i]), float((entry[i] - st[i]) * f[i])
        want = int(np.floor(cfg["risk"] * eq / r_raw)); c25 = int(np.floor(E.CAP * eq / e_raw)); hh = int(np.floor(max(0.0, room) / r_raw)); cc = int(np.floor(cash_left / (e_raw * (1 + E.COST_SIDE)))); n = min(want, c25, hh, cc)
        if c25 == 0 or n <= 0: continue
        out.append({"sym": str(P.syms[j]), "rank": round(float(d["rs63"][i]), 1), "shares": n, "buy_at": "next open (about Rs %.2f, the close)" % e_raw, "estimated_entry": round(e_raw, 2),
                    "exit_price": round(e_raw - r_raw, 2), "risk_rs": round(n * r_raw, 2), "value_rs": round(n * e_raw, 2)})
        cash_left -= n * e_raw * (1 + E.COST_SIDE); room -= n * r_raw; new += 1; open_n += 1
    res = dict(head, orders=out, account_equity_rs=round(eq, 2), cash_rs=round(cash, 2), open_positions=len(pos))
    if not out: res["none_because"] = ("no stock qualifies tonight" if len(o) == 0 else why_end if why_end and new == 0 else "every qualifying name is held, has its stop too wide, or does not fit the caps or cash")
    res["note"] = "plan only: the real entry is the next open; the exit price is recomputed from that open (and the name is skipped if it does not print or is locked)"
    return res


def max_dd_pct(eq_line, eq0=EQ0):
    cv = np.array([eq0] + [e for _, e, _ in eq_line], float); pk = np.maximum.accumulate(cv)
    return round(float(100 * ((cv - pk) / pk).min()), 2)


def exit_order(closed): return sorted(closed, key=lambda r: (r["exit_date"], r["signal_date"], r["sym"]))


def kill_check(pid, weeks, closed, dd):
    if weeks < READ_WEEKS or len(closed) < SPECS[pid]["first_read_closed"]: return None
    b = A.boot([r["net_r"] for r in exit_order(closed)]); by_dd = dd < KILL_DD_PCT; by_r = bool(b is not None and b["hi"] < 0)
    return {"weeks_run": weeks, "closed_trades": len(closed), "max_drawdown_pct": dd, "net_r_per_trade": b, "drawdown_beyond_35": by_dd, "net_r_range_wholly_below_zero": by_r,
            "result": "stopped" if (by_dd or by_r) else "kill check passed: keep running"}


RULE_FUNCS = (account_inputs, make_exit, run_one, evening_inputs, plan_stop, tonight_plan, max_dd_pct, exit_order, kill_check)


def fingerprint():
    parts = (REG_REL, REG_MD5, START_AFTER, SPECS, COMMON, READ_WEEKS, KILL_DD_PCT, PAIR_CLOSED, READ_RULE, E.EQ0, E.CAP, E.HEAT, E.COST_SIDE, E.SEASONED_AT, E.BASE, D.CFG, D.DIP_CUT,
             A.FLOOR_ADR, A.CEIL_ADR, A.HORIZON, LA.SEASONED_AT, LA.T_LO, PC.RATIOS, PC.TOL, PC.FNO_REAL_MAX, PC.FNO_REAL_TURNOVER, md5(H / "asym_core.py"),
             *(inspect.getsource(f) for f in (D.run_account_d, D.build_orders, D.make_days, D.core_class, D.slow_lines, D.signs_d, D2.wide_floor_days, C.PosC, E.prepare, E._trade, E.basket_curve,
                                              E.leader_orders, E.pool_mask, E.rank_order_idx, E.ma20_all, A.HalfTrail, A.stop_raw, A.apply_bounds, A.universe, A.fund_like, A.fund_symbol_mask,
                                              A.fund_screen, A.boot, score_day, rank_pct, stalk_core.load_panel, PF.fix_chain, PC.infer_ratio, PC.rechain, PC.apply_ratios, PC.load_panel,
                                              PC.fno_symbols, LA.liquid_list, LA.liquid_age)),
             *(inspect.getsource(f) for f in RULE_FUNCS))
    return hashlib.sha256(repr(parts).encode()).hexdigest()[:16]


FINGERPRINT = "31bb4013e224b7a6"


# ---------------------------------------------------------------- display (not rules)
def r2(x): return None if x is None or not np.isfinite(x) else round(float(x), 2)
def weeks_between(a, b): return (date.fromisoformat(b) - date.fromisoformat(a)).days // 7


def portfolio(P, AGE, days, dates, pid, t0, u_last, old, lines):
    syms = P.syms; conflicts = []; started = t0 is not None and t0 <= u_last and bool(days)
    if started: res, orders, dd = run_one(P, days, pid, t0, u_last, lines)
    else: res, orders, dd = {"trades": [], "curve": [], "pos": [], "cash": EQ0}, {}, {}
    hold = E.basket_curve(P, days, t0, u_last) if (started and t0 in days and res["curve"]) else []
    eq_line = [[dates[t0 + 1 + k], r2(v), r2(hold[k]) if len(hold) else None] for k, v in enumerate(res["curve"])]
    bought = {}
    for x in res["trades"]: bought.setdefault(x["t"], []).append(x)
    ord_rows = [{"signal_date": dates[t], "fill_session": dates[t + 1], "market_state": days[t]["state"], "gated": False, "pool": int(len(orders[t])),
                 "candidates": [{"sym": str(syms[x["sym_j"]]), "rank": r2(days[t]["rs63"][x["i"]]), "planned_entry": r2(x["buy_value"] / x["shares"]), "shares": int(x["shares"]), "outcome": "bought"} for x in sorted(bought.get(t, []), key=lambda x: list(orders[t]).index(x["i"]))],
                 "not_reached_count": 0, "not_reached_next": [], "not_reached_why": None} for t in (sorted(days) if started else [])]
    def base_row(x, p=None):
        t, i = x["t"], x["i"]; f = float(dd[t]["f"][i]); entry = float(dd[t]["entry"][i]) * f; stop = float(dd[t]["stop"][i]) * f; risk = x["shares"] * (entry - stop)
        return {"sym": str(syms[x["sym_j"]]), "signal_date": dates[t], "rank": r2(days[t]["rs63"][i]), "fill_date": dates[x["entry_session"]], "entry": r2(entry), "stop": r2(stop), "shares": int(x["shares"]),
                "risk_rs": r2(risk), "buy_value_rs": r2(x["buy_value"])}, risk
    closed = []
    for x in res["trades"]:
        if x["open"]: continue
        row, risk = base_row(x)
        row.update(status="closed", exit_date=dates[x["exit_session"]], exit_price=r2(x["sold_value"] / x["shares"]), exit_reason=x["reason"], sessions=int(x["exit_session"] - x["entry_session"] + 1),
                   result_rs=r2(x["pnl"]), result_pct=r2(x["pct_net"]), net_r=round(x["pnl"] / risk, 4), cost_rs=r2(x["cost"]))
        closed.append(row)
    open_rows = []; pos_by = {(p.j, p.e): p for p in res["pos"]}
    for x in res["trades"]:
        if not x["open"]: continue
        p = pos_by[(x["sym_j"], x["entry_session"])]; row, risk = base_row(x)
        row.update(status="open", shares_left=int(p.left), half_sold=bool(p.ht.half), core=bool(getattr(p.ht, "core", False)), sell_at_next_open=bool(getattr(p.ht, "pend", False)), stop_now=r2(p.ht.cur * p.f),
                   last_close=r2(p.ht.lastc * p.f), marked_at=dates[u_last], value_now_rs=r2(p.value()), result_rs_now=r2(x["pnl"]), result_pct_now=r2(x["pct_net"]), net_r_now=round(x["pnl"] / risk, 4), cost_rs_so_far=r2(x["cost"]))
        open_rows.append(row)
    if old:
        def keep(new_rows, old_rows, key, what):
            om = {key(r): r for r in old_rows}; out = []
            for r in new_rows:
                k = key(r)
                if k in om:
                    if om[k] != r: conflicts.append([what, k])
                    out.append(om[k])
                else: out.append(r)
            seen = {key(r) for r in new_rows}
            for k, r in om.items():
                if k not in seen: conflicts.append([what + " (kept, not replayed)", k]); out.append(r)
            return out
        eq_line = keep(eq_line, old.get("equity", []), lambda r: r[0], "equity point")
        ord_rows = keep(ord_rows[:-1] if False else ord_rows, old.get("orders", []), lambda r: r["signal_date"], "orders")
        closed = keep(closed, [r for r in old.get("trades", []) if r["status"] == "closed"], lambda r: (r["sym"], r["signal_date"]), "closed trade")
        eq_line.sort(key=lambda r: r[0]); ord_rows.sort(key=lambda r: r["signal_date"])
    closed = exit_order(closed); open_rows.sort(key=lambda r: (r["signal_date"], r["sym"]))
    weeks = weeks_between(dates[t0], dates[u_last]) if started else 0; end_eq = eq_line[-1][1] if eq_line else EQ0; dd_pct = max_dd_pct(eq_line) if eq_line else 0.0
    big = sum(r["net_r"] >= 5 for r in closed)
    counters = {"weeks_run": weeks, "signal_evenings": len(ord_rows), "closed_trades": len(closed), "open_positions": len(open_rows), "end_equity_rs": r2(end_eq), "return_pct": r2(100 * (end_eq / EQ0 - 1)),
                "hold_every_seasoned_stock_pct": r2(100 * (eq_line[-1][2] / EQ0 - 1)) if eq_line and eq_line[-1][2] is not None else None, "max_drawdown_pct": dd_pct,
                "win_rate_pct": r2(100 * float(np.mean([r["result_rs"] > 0 for r in closed]))) if closed else None, "plus5r_trades": int(big), "plus5r_per_100_closed": r2(100 * big / len(closed)) if closed else None,
                "net_r_per_closed_trade": round(float(np.mean([r["net_r"] for r in closed])), 4) if closed else None,
                "cost_paid_rs": r2(sum(r["cost_rs"] for r in closed) + sum(r["cost_rs_so_far"] for r in open_rows)), "cash_rs": r2(res["cash"])}
    first_read = (old or {}).get("first_read") or (kill_check(pid, weeks, closed, dd_pct) if started else None)
    if first_read is not None and "read_on" not in first_read: first_read = dict(first_read, read_on=dates[u_last])
    need = SPECS[pid]["first_read_closed"]
    label = "not started" if not started else first_read["result"] if first_read else f"running: first read at {READ_WEEKS} weeks and {need} closed"
    if started:
        tonight = tonight_plan(P, AGE, pid, u_last, res["cash"], res["pos"])
        tonight["holding"] = [{"sym": r["sym"], "shares": r["shares_left"], "exit_if_below": r["stop_now"], "sell_at_next_open": r["sell_at_next_open"], "core": r["core"]} for r in open_rows]
    else: tonight = {"orders": [], "none_because": "this account starts at the next evening's close"}
    return {"id": pid, "rule": SPECS[pid]["words"] + "; " + COMMON, "status": label, "first_signal_evening": dates[t0] if started else None,
            "first_entry_session": dates[t0 + 1] if started and t0 + 1 <= u_last else None, "counters": counters, "first_read": first_read, "tonight": tonight, "open_positions": open_rows,
            "trades": closed + open_rows, "orders": ord_rows, "equity": eq_line, "equity_columns": ["session", "account_rs", "hold_every_seasoned_stock_rs"]}, conflicts


def run(start, side, out_paths, old_path):
    check_registration()
    if fingerprint() != FINGERPRINT:
        raise SystemExit(f"frozen rules or the code they rely on changed (fingerprint {fingerprint()} != {FINGERPRINT}): start a new ledger file instead")
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore")
        P = PC.load_panel(); AGE = LA.liquid_age(LA.liquid_list(P)); dates = [str(d) for d in P.dates]; T = P.T; u_last = T - 1
        t0 = int(np.searchsorted(np.array(dates), start, side=side)); t0 = t0 if t0 <= u_last else None
        with tempfile.TemporaryDirectory() as tmp:
            E.SCRATCH = Path(tmp); P._key = "ledger"
            days = E.prepare(P, AGE, t0, T - 2) if t0 is not None and t0 <= T - 2 else {}
        olds = {}
        if old_path is not None and Path(old_path).exists(): olds = {p["id"]: p for p in json.loads(Path(old_path).read_text(encoding="utf-8"))["portfolios"]}
        lines = D.slow_lines(P); pfs = []; conf = {}
        for pid in SPECS:
            if t0 is not None and not days:      # the first signal evening is the latest session: tonight's plan only
                pf, c = portfolio(P, AGE, {}, dates, pid, None, u_last, olds.get(pid), lines)
                pf["first_signal_evening"] = dates[t0]; pf["status"] = f"running: first read at {READ_WEEKS} weeks and {SPECS[pid]['first_read_closed']} closed"; pf["tonight"] = dict(tonight_plan(P, AGE, pid, u_last, EQ0, []), holding=[])
            else: pf, c = portfolio(P, AGE, days, dates, pid, t0, u_last, olds.get(pid), lines)
            pfs.append(pf); conf[pid] = c
        preview = {pid: tonight_plan(P, AGE, pid, u_last, EQ0, []) for pid in SPECS} if t0 is None else None
        ca_recent = [x for x in P.ca_days if x["date"] >= start][:20]
    meta = {"built_by": "web/tools/paper_portfolio_core.py", "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "paper_only": True, "session": dates[-1],
            "store": f"{dates[0]}..{dates[-1]} ({T} sessions)", "registration": REG_REL, "registration_md5": REG_MD5, "fingerprint": fingerprint(), "start_after": start if side == "right" else None,
            "start_from": start if side == "left" else None,
            "status": "EXPLORATORY candidates from edge hunt D and D2 (a used window; flat or down in the two unseen months). Paper accounts only; never called proven by this file",
            "read_rule": READ_RULE, "engine": "tools/research/edge_hunt_d.py run_account_d / build_orders / make_days / core_class + edge_hunt_d2.wide_floor_days, imported",
            "loader": "web/tools/panel_ca.load_panel (bonus and split days resolved); liquid age web/tools/liquid_age.py", "corporate_action_days_since_start": ca_recent,
            "net_r": "result in rupees after costs / (shares x (entry - exit price if wrong)) = per Rs 1 risked",
            "finality": "equity points, evenings' orders and closed trades are kept as first written; open positions, counters and tonight are rewritten each run",
            "replay_conflicts": {k: len(v) for k, v in conf.items()}, "replay_conflict_examples": {k: v[:5] for k, v in conf.items() if v},
            "starts_empty_when": f"no session after {START_AFTER} is in the store yet: correct, not a fault"}
    if preview is not None: meta["preview_not_counted"] = {"note": f"what each rule would buy at the next open after {dates[-1]} on a fresh Rs 1,50,000 account; NOT counted (the accounts start after {START_AFTER})", **preview}
    out = {"_meta": meta, "portfolios": pfs}; txt = json.dumps(out, indent=1, ensure_ascii=False) + "\n"
    for p in out_paths: Path(p).write_text(txt, encoding="utf-8")
    print(f"paper core accounts {dates[-1]}: " + "; ".join(f"{p['id']} {p['status']}, closed {p['counters']['closed_trades']}, open {p['counters']['open_positions']}, return {p['counters']['return_pct']}%, "
                                                           f"tonight {[o['sym'] for o in p['tonight'].get('orders', [])]}" for p in pfs))
    return out


def main(argv):
    old = Path(argv[argv.index("--old") + 1]) if "--old" in argv else None
    if "--dry-run" in argv:
        i = argv.index("--dry-run"); start, dst = argv[i + 1], Path(argv[i + 2]).resolve()
        if str(dst).startswith(str(ROOT.parent.resolve())): raise SystemExit(f"dry run writes outside the repo only: {dst}")
        return run(start, "left", [dst], old)
    if "--out" in argv: return run(START_AFTER, "right", [Path(argv[argv.index("--out") + 1])], old if old is not None else KEEP)
    return run(START_AFTER, "right", [OUT, KEEP], KEEP)


if __name__ == "__main__":
    main(sys.argv[1:])
