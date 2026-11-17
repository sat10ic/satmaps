#!/usr/bin/env python3
"""Forward paper PORTFOLIO for the leaders-on-a-dip account of edge hunt C (17 Nov 2026). PAPER ONLY: no real order is ever placed.

Registration: design/PAPER_PORTFOLIO_DIP_PREREG_2026-11-17.md (written before any forward row; this script refuses to run if its md5
changes). One Rs 1,50,000 account run forward from the first signal evening after the 16 Nov 2026 close by edge hunt C's account engine,
imported from tools/research/edge_hunt_c.py (run_account_c, signs, dip_orders, dip_stop_of, QuickExit); per-evening inputs from
tools/research/edge_hunt_a.py prepare. Nothing is re-implemented. The document has the shape of paper_portfolio_leaders.json.

Finality: an equity point is final once its session printed, an evening's orders once its next session printed, a trade once closed. The
account is replayed from the start on every run; final rows already in the kept file are kept as first written and any replayed final row
that differs is counted in _meta.replay_conflicts. Byte-stable apart from _meta.built_utc.

Usage, from SatMaps/:
  BHAV=<folder> python3 web/tools/paper_portfolio_dip.py                         (writes web/public/data + design/data)
  BHAV=<folder> python3 web/tools/paper_portfolio_dip.py --out FILE [--old FILE]   (same rules, FILE only)
  BHAV=<folder> python3 web/tools/paper_portfolio_dip.py --dry-run 2026-06-01 FILE [--old FILE]   (check only: start moved back; FILE outside the repo)
Test: python3 web/tools/test_paper_portfolio_dip.py
"""
# ============================================================================================================== FROZEN 17 Nov 2026
REG_REL = "design/PAPER_PORTFOLIO_DIP_PREREG_2026-11-17.md"
REG_MD5 = "c665166bc6c8c2e338b367aa9fb66f34"
START_AFTER = "2026-11-16"      # signal evenings strictly after the 16 Nov 2026 close count
PID = "LEADER_DIP_ACCOUNT"
CELL = ("LEAD", "RSI2", "BOUNCE")
WORDS = ("seasoned stocks (20+ evenings on the liquid list) with strength rank 80+ over 63 sessions and the close above the 50-session average, "
         "after a sharp dip (2-session RSI 10 or less), deepest dip first; up to 2 new a day and 8 open; risk 1% of equity a trade, 25% position cap, "
         "12% total open risk cap; buy at the next open; exit price if wrong 3 usual daily moves under the entry; sold at the open after the first "
         "close above the previous session's high; 10-session limit; cost 0.20% a side")
KILL_WEEKS, KILL_CLOSED, KILL_DD_PCT = 26, 100, -20.0
FWD_CLOSED, FWD_WIN_PCT = 200, 60.0
STUDY = {"win_rate_pct_account_first_start": 68.0, "win_rate_pct_per_trade": 64.9, "net_pct_per_trade": 0.78, "worst_drawdown_pct_ten_starts": -10.6,
         "median_return_pct_ten_starts": 17.1, "unseen_net_pct_per_trade": -0.77, "unseen_win_rate_pct": 53.9}     # design/data/edge_hunt_c.json
READ_RULE = ("Kill check at the first run with 26+ weeks run (calendar days from the first signal evening to the latest session / 7) AND 100+ closed "
             "trades: 'stopped' if max drawdown (equity line from Rs 1,50,000) is beyond -20%, or the whole 90% range of net % per closed trade is "
             "below zero (asym_core.boot over closed trades' net % of the buy value in exit order: exit session, signal evening, symbol; blocks of 10, "
             "2,000 draws, seed 11; upper end < 0); otherwise 'kill check passed: keep running'. Forward read on the first 200 closed trades in exit "
             "order: 'holds forward (exploratory)' only if the win rate is 60% or more AND the 90% range of net % per closed trade is above zero; "
             "otherwise 'does not hold forward'. Each written once, kept as written. This file never calls the account proven or an edge.")
SKIP_WORDS = {"held": "skipped: already held", "no_data": "skipped: no print on the entry session", "locked": "skipped: locked bar (high = low) on the entry session",
              "too_wide": "skipped: stop too wide", "too_expensive": "skipped: position cap (one share is over 25% of the account)",
              "risk_under_one_share": "skipped: 1% risk buys less than one share", "heat": "skipped: risk cap (12% total open risk reached)", "cash": "skipped: no cash"}
# ==================================================================================================================================
import hashlib, inspect, json, sys, tempfile, warnings
from datetime import date, datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]
sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "tools" / "research"))
warnings.simplefilter("ignore", RuntimeWarning)
import stalk_core
from stalk_core import score_day, rank_pct
import asym_core as A
import explosion_core as X
import panel_fixed as PF
import liquid_age as LA
import edge_hunt_c as C
E = C.E
PUB, DATA = ROOT / "web" / "public" / "data", ROOT / "design" / "data"
OUT, KEEP = PUB / "paper_portfolio_dip.json", DATA / "paper_portfolio_dip.json"
REG = ROOT / REG_REL
EQ0 = E.EQ0


def md5(p): return hashlib.md5(Path(p).read_bytes()).hexdigest()


def check_registration():
    h = md5(REG)
    if h != REG_MD5: raise SystemExit(f"registration {REG_REL} changed (md5 {h} != {REG_MD5}); refusing to run")
    return h


# ---------------------------------------------------------------- rule functions
def run_dip(P, days, t_start, u_last, book=None):
    """edge hunt C's primary account from evening t_start (signs, order, stop, exit, sizing all imported)"""
    S = {t: C.signs(P, t, d) for t, d in days.items()}; orders = C.dip_orders(days, S, CELL)
    res = C.run_account_c(P, days, C.DIP_CFG, t_start, lambda t, d: orders.get(t), u_last,
                          lambda j, u, entry, stop, d, i: C.QuickExit(P, j, u, entry, stop, CELL[2]), C.dip_stop_of, E.COST_SIDE, book=book)
    return res, S, orders


def evening_inputs(P, AGE, t, S):
    """the evening arrays signs() needs, by edge_hunt_a.prepare's own definitions, without the next session"""
    js = np.where(A.universe(P, t, S))[0]
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore", RuntimeWarning)
        to20 = np.nanmedian(P.TO[t - 19:t + 1, js], axis=0)
    return {"js": js, "adr": S["adr"][js], "rs63": S["rs"][js], "age": AGE[t, js], "to20": to20, "state": S["state"]}


def tonight_plan(P, AGE, t, cash, pos):
    """the names the rule would buy at the next open after evening t, sized on the account as it stands. Entry estimated at the close of
    t; exit price from that estimate; no-print / locked unknown until the open."""
    S = score_day(P, t)
    if S is None: return {"orders": [], "none_because": "the evening cannot be scored (score_day returned None)"}
    d = evening_inputs(P, AGE, t, S); sg = C.signs(P, t, d); o = C.dip_orders({t: d}, {t: sg}, CELL)[t]; cfg = C.DIP_CFG
    head = {"signal_evening": str(P.dates[t]), "market_state": d["state"], "breadth_above_50d_pct": round(float(S["breadth"]), 1), "pool": int(o.size),
            "leaders_in_uptrend": int(sg["LEAD"].sum())}
    eq = cash + sum(p.value() for p in pos); held = {p.j for p in pos}; open_n = len(pos); room = E.HEAT * eq - sum(p.open_risk() for p in pos)
    out = []; new = 0; cash_left = cash; why_end = None
    for i in o:
        if new >= cfg["max_new"] or open_n >= cfg["max_open"]:
            why_end = f"{cfg['max_open']} open" if open_n >= cfg["max_open"] else f"{cfg['max_new']} new already"; break
        j = int(d["js"][i])
        if j in held: continue
        c_adj, adr = P.AC[t, j], d["adr"][i]
        if not np.isfinite(c_adj) or not np.isfinite(adr): continue
        e_raw = float(P.C[t, j]); r_raw = float(e_raw * C.STOP_MOVES * adr / 100)
        want = int(np.floor(cfg["risk"] * eq / r_raw)); c25 = int(np.floor(E.CAP * eq / e_raw)); hh = int(np.floor(max(0.0, room) / r_raw))
        cc = int(np.floor(cash_left / (e_raw * (1 + E.COST_SIDE)))); n = min(want, c25, hh, cc)
        if c25 == 0 or n <= 0: continue
        out.append({"sym": str(P.syms[j]), "rank": round(float(d["rs63"][i]), 1), "rsi2": round(float(sg["rsi"][i]), 1), "shares": n,
                    "buy_at": "next open (about Rs %.2f, the close)" % e_raw, "estimated_entry": round(e_raw, 2), "exit_price": round(e_raw - r_raw, 2),
                    "risk_rs": round(n * r_raw, 2), "value_rs": round(n * e_raw, 2)})
        cash_left -= n * e_raw * (1 + E.COST_SIDE); room -= n * r_raw; new += 1; open_n += 1
    res = dict(head, orders=out, account_equity_rs=round(eq, 2), cash_rs=round(cash, 2), open_positions=len(pos))
    if not out: res["none_because"] = ("no leader has dipped enough tonight" if o.size == 0 else why_end if why_end and new == 0 else
                                       "every dipped leader is held or does not fit the caps or cash")
    res["note"] = "plan only: the real entry is the next open; the exit price is recomputed from that open (and the name is skipped if it does not print or is locked)"
    return res


def max_dd_pct(eq_line, eq0=EQ0):
    cv = np.array([eq0] + [e for _, e, _ in eq_line], float); pk = np.maximum.accumulate(cv)
    return round(float(100 * ((cv - pk) / pk).min()), 2)


def exit_order(closed): return sorted(closed, key=lambda r: (r["exit_date"], r["signal_date"], r["sym"]))


def kill_check(weeks, closed, dd):
    if weeks < KILL_WEEKS or len(closed) < KILL_CLOSED: return None
    b = A.boot([r["result_pct"] for r in exit_order(closed)]); by_dd = dd < KILL_DD_PCT; by_r = bool(b is not None and b["hi"] < 0)
    return {"weeks_run": weeks, "closed_trades": len(closed), "max_drawdown_pct": dd, "net_pct_per_trade": b, "drawdown_beyond_20": by_dd,
            "net_pct_range_wholly_below_zero": by_r, "result": "stopped" if (by_dd or by_r) else "kill check passed: keep running"}


def forward_read(closed):
    if len(closed) < FWD_CLOSED: return None
    first = exit_order(closed)[:FWD_CLOSED]; v = [r["result_pct"] for r in first]; b = A.boot(v); win = round(100 * float(np.mean(np.array(v) > 0)), 1)
    ok = win >= FWD_WIN_PCT and b is not None and b["lo"] > 0
    return {"trades": FWD_CLOSED, "win_rate_pct": win, "net_pct_per_trade": b, "last_exit": first[-1]["exit_date"],
            "result": "holds forward (exploratory)" if ok else "does not hold forward"}


RULE_FUNCS = (run_dip, evening_inputs, tonight_plan, max_dd_pct, exit_order, kill_check, forward_read)


def fingerprint():
    parts = (REG_REL, REG_MD5, START_AFTER, PID, CELL, WORDS, KILL_WEEKS, KILL_CLOSED, KILL_DD_PCT, FWD_CLOSED, FWD_WIN_PCT, STUDY, READ_RULE, SKIP_WORDS,
             E.EQ0, E.CAP, E.HEAT, E.COST_SIDE, E.SEASONED_AT, E.STATUS, E.STOPS, C.STOP_MOVES, C.DIP_CFG, A.FLOOR_ADR, A.CEIL_ADR, X.MIN_PRICE, LA.SEASONED_AT, LA.T_LO,
             md5(H / "asym_core.py"),
             *(inspect.getsource(f) for f in (C.run_account_c, C.PosC, C._trade, C.signs, C.rsi2, C.dip_orders, C.dip_stop_of, C.QuickExit, E.prepare, E._trade, E.basket_curve,
                                              E.ma20_all, A.stop_raw, A.apply_bounds, A.universe, A.fund_like, A.fund_symbol_mask, A.fund_screen, A.boot, X.universe_mask,
                                              score_day, rank_pct, stalk_core.load_panel, PF.fix_chain, PF.load_panel, LA.liquid_list, LA.liquid_age)),
             *(inspect.getsource(f) for f in RULE_FUNCS))
    return hashlib.sha256(repr(parts).encode()).hexdigest()[:16]


FINGERPRINT = "db9d26b3a70219f5"


# ---------------------------------------------------------------- display (not rules)
SHOW_NEXT = 3
def r2(x): return None if x is None or not np.isfinite(x) else round(float(x), 2)
def weeks_between(a, b): return (date.fromisoformat(b) - date.fromisoformat(a)).days // 7


def portfolio(P, AGE, days, dates, t0, u_last, old):
    syms = P.syms; conflicts = []; started = t0 is not None and t0 <= u_last and bool(days)
    book = {}
    if started: res, S, orders = run_dip(P, days, t0, u_last, book)
    else: res, S, orders = {"trades": [], "curve": [], "pos": [], "cash": EQ0}, {}, {}
    hold = E.basket_curve(P, days, t0, u_last) if (started and t0 in days and res["curve"]) else []
    eq_line = [[dates[t0 + 1 + k], r2(v), r2(hold[k]) if len(hold) else None] for k, v in enumerate(res["curve"])]
    ord_rows = []
    for t in sorted(days) if started else []:
        d = days[t]; ev = book.get(t, {"rows": [], "not_reached": 0, "why": None}); stp, _ = C.dip_stop_of(d); cand = []
        for i, w in ev["rows"]:
            f = float(d["f"][i]); x = {"sym": str(syms[int(d["js"][i])]), "rank": r2(d["rs63"][i]), "rsi2": r2(S[t]["rsi"][i]), "planned_entry": r2(d["entry"][i] * f), "stop": r2(stp[i] * f)}
            if isinstance(w, str): x["outcome"] = SKIP_WORDS[w]
            else: x.update(shares=int(w), risk_rs=r2(w * (d["entry"][i] - stp[i]) * f), outcome="bought")
            cand.append(x)
        walked = len(ev["rows"]); rest = orders[t][walked:] if ev["not_reached"] else []
        ord_rows.append({"signal_date": dates[t], "fill_session": dates[t + 1], "market_state": d["state"], "gated": False, "candidates": cand,
                         "not_reached_count": int(ev["not_reached"]), "not_reached_next": [f"{syms[int(d['js'][i])]} RSI {S[t]['rsi'][i]:.0f}" for i in rest[:SHOW_NEXT]],
                         "not_reached_why": ev["why"] if ev["not_reached"] else None})
    closed = []
    for x in res["trades"]:
        if x["open"]: continue
        t, i = x["t"], x["i"]; risk = x["shares"] * (x["entry_raw"] - x["stop_raw"])
        closed.append({"sym": str(syms[x["sym_j"]]), "signal_date": dates[t], "rank": r2(days[t]["rs63"][i]), "rsi2": r2(S[t]["rsi"][i]), "fill_date": dates[x["entry_session"]],
                       "entry": r2(x["entry_raw"]), "stop": r2(x["stop_raw"]), "shares": int(x["shares"]), "risk_rs": r2(risk), "buy_value_rs": r2(x["buy_value"]),
                       "status": "closed", "exit_date": dates[x["exit_session"]], "exit_price": r2(x["exit_raw"]), "exit_reason": x["reason"],
                       "sessions": int(x["exit_session"] - x["entry_session"] + 1), "result_rs": r2(x["pnl"]), "result_pct": r2(x["pct_net"]), "net_r": round(x["pnl"] / risk, 4), "cost_rs": r2(x["cost"])})
    open_rows = []
    for p in res["pos"]:
        pnl = p.got + p.value() - p.spent; risk = p.shares * p.r_raw
        open_rows.append({"sym": str(syms[p.j]), "signal_date": dates[p.t], "rank": r2(days[p.t]["rs63"][p.i]), "rsi2": r2(S[p.t]["rsi"][p.i]), "fill_date": dates[p.e], "entry": r2(p.entry_raw),
                          "stop": r2(p.entry_raw - p.r_raw), "shares": int(p.shares), "risk_rs": r2(risk), "buy_value_rs": r2(p.shares * p.entry_raw), "status": "open",
                          "shares_left": int(p.left), "stop_now": r2(p.ht.cur * p.f), "last_close": r2(p.ht.lastc * p.f), "marked_at": dates[u_last], "sell_at_next_open": bool(p.ht.pend),
                          "value_now_rs": r2(p.value()), "result_rs_now": r2(pnl), "result_pct_now": r2(pnl / p.spent * 100), "net_r_now": round(pnl / risk, 4), "cost_rs_so_far": r2(p.cost)})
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
        ord_rows = keep(ord_rows, old.get("orders", []), lambda r: r["signal_date"], "orders")
        closed = keep(closed, [r for r in old.get("trades", []) if r["status"] == "closed"], lambda r: (r["sym"], r["signal_date"]), "closed trade")
        eq_line.sort(key=lambda r: r[0]); ord_rows.sort(key=lambda r: r["signal_date"])
    closed = exit_order(closed); open_rows.sort(key=lambda r: (r["signal_date"], r["sym"]))
    weeks = weeks_between(dates[t0], dates[u_last]) if started else 0
    end_eq = eq_line[-1][1] if eq_line else EQ0; dd = max_dd_pct(eq_line) if eq_line else 0.0
    counters = {"weeks_run": weeks, "signal_evenings": len(ord_rows), "closed_trades": len(closed), "open_positions": len(open_rows), "end_equity_rs": r2(end_eq),
                "return_pct": r2(100 * (end_eq / EQ0 - 1)),
                "hold_every_seasoned_stock_pct": r2(100 * (eq_line[-1][2] / EQ0 - 1)) if eq_line and eq_line[-1][2] is not None else None, "max_drawdown_pct": dd,
                "win_rate_pct": r2(100 * float(np.mean([r["result_pct"] > 0 for r in closed]))) if closed else None,
                "net_pct_per_closed_trade": round(float(np.mean([r["result_pct"] for r in closed])), 3) if closed else None,
                "net_r_per_closed_trade": round(float(np.mean([r["net_r"] for r in closed])), 4) if closed else None, "study": STUDY,
                "cost_paid_rs": r2(sum(r["cost_rs"] for r in closed) + sum(r["cost_rs_so_far"] for r in open_rows)), "cash_rs": r2(res["cash"])}
    first_read = (old or {}).get("first_read") or (kill_check(weeks, closed, dd) if started else None)
    if first_read is not None and "read_on" not in first_read: first_read = dict(first_read, read_on=dates[u_last])
    fwd = (old or {}).get("forward_read") or (forward_read(closed) if started else None)
    if fwd is not None and "read_on" not in fwd: fwd = dict(fwd, read_on=dates[u_last])
    label = ("not started" if not started else fwd["result"] if fwd else first_read["result"] if first_read else f"running: kill check at {KILL_WEEKS} weeks and {KILL_CLOSED} closed")
    if started:
        tonight = tonight_plan(P, AGE, u_last, res["cash"], res["pos"])
        tonight["holding"] = [{"sym": r["sym"], "shares": r["shares_left"], "exit_if_below": r["stop_now"], "sell_at_next_open": r["sell_at_next_open"]} for r in open_rows]
    else:
        tonight = {"orders": [], "none_because": f"the portfolio starts with the first signal evening after {START_AFTER} (not in the store yet)"}
    return {"id": PID, "rule": WORDS, "status": label, "first_signal_evening": dates[t0] if started else None,
            "first_entry_session": dates[t0 + 1] if started and t0 + 1 <= u_last else None, "counters": counters, "first_read": first_read, "forward_read": fwd,
            "tonight": tonight, "open_positions": open_rows, "trades": closed + open_rows, "orders": ord_rows, "equity": eq_line,
            "equity_columns": ["session", "account_rs", "hold_every_seasoned_stock_rs"]}, conflicts


def run(start, side, out_paths, old_path):
    check_registration()
    if fingerprint() != FINGERPRINT:
        raise SystemExit(f"frozen rules or the code they rely on changed (fingerprint {fingerprint()} != {FINGERPRINT}): start a new ledger file instead")
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore", RuntimeWarning)
        P = PF.load_panel(); AGE = LA.liquid_age(LA.liquid_list(P))
        dates = [str(d) for d in P.dates]; T = P.T; u_last = T - 1
        t0 = int(np.searchsorted(np.array(dates), start, side=side)); t0 = t0 if t0 <= u_last else None
        with tempfile.TemporaryDirectory() as tmp:
            E.SCRATCH = Path(tmp); P._key = "ledger"
            days = E.prepare(P, AGE, t0, T - 2) if t0 is not None and t0 <= T - 2 else {}
        old = None
        if old_path is not None and Path(old_path).exists():
            old = {p["id"]: p for p in json.loads(Path(old_path).read_text(encoding="utf-8"))["portfolios"]}.get(PID)
        if t0 is not None and not days:      # the first signal evening is the latest session: nothing final yet, tonight's plan only
            pf, conf = portfolio(P, AGE, {}, dates, None, u_last, old)
            pf["first_signal_evening"] = dates[t0]; pf["status"] = f"running: kill check at {KILL_WEEKS} weeks and {KILL_CLOSED} closed"
            pf["tonight"] = dict(tonight_plan(P, AGE, u_last, EQ0, []), holding=[])
        else: pf, conf = portfolio(P, AGE, days, dates, t0, u_last, old)
        preview = tonight_plan(P, AGE, u_last, EQ0, []) if t0 is None else None
    meta = {"built_by": "web/tools/paper_portfolio_dip.py", "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "paper_only": True,
            "session": dates[-1], "store": f"{dates[0]}..{dates[-1]} ({T} sessions)", "registration": REG_REL, "registration_md5": REG_MD5,
            "fingerprint": fingerprint(), "start_after": start if side == "right" else None, "start_from": start if side == "left" else None,
            "status": "EXPLORATORY candidate from edge hunt C (passed its registered rule in the window, lost on the unseen stretch). Paper portfolio only; never called proven by this file",
            "read_rule": READ_RULE,
            "engine": "tools/research/edge_hunt_c.py run_account_c / signs / dip_orders / dip_stop_of / QuickExit + tools/research/edge_hunt_a.py prepare / basket_curve, imported",
            "loader": "web/tools/panel_fixed.load_panel; liquid age web/tools/liquid_age.py",
            "prices": "rupees at the entry session's share count (adjusted price x close / adjusted close on the entry session)",
            "net_r": "result in rupees after costs / (shares x (entry - exit price if wrong)) = per Rs 1 risked",
            "finality": "equity points, evenings' orders and closed trades are kept as first written; open positions, counters and tonight are rewritten each run",
            "replay_conflicts": {PID: len(conf)}, "replay_conflict_examples": {PID: conf[:5]} if conf else {},
            "starts_empty_when": f"no session after {START_AFTER} is in the store yet: correct, not a fault"}
    if preview is not None:
        meta["preview_not_counted"] = {"note": f"what the rule would buy at the next open after {dates[-1]} on a fresh Rs 1,50,000 account; NOT counted (the portfolio starts after {START_AFTER})", PID: preview}
    out = {"_meta": meta, "portfolios": [pf]}
    txt = json.dumps(out, indent=1, ensure_ascii=False) + "\n"
    for p in out_paths: Path(p).write_text(txt, encoding="utf-8")
    print(f"paper portfolio dip {dates[-1]}: {pf['status']}, closed {pf['counters']['closed_trades']}, open {pf['counters']['open_positions']}, "
          f"return {pf['counters']['return_pct']}%, tonight {[o['sym'] for o in pf['tonight'].get('orders', [])]}")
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
