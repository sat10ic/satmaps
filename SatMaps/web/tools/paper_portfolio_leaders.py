#!/usr/bin/env python3
"""Forward paper PORTFOLIOS for the leader account of edge hunt A (16 Nov 2026). PAPER ONLY: no real order is ever placed.

Registration: design/PAPER_PORTFOLIOS_PREREG_2026-11-16.md (part A; written before any forward row; this script refuses to run if its md5
changes). Three Rs 1,50,000 accounts run forward from the first signal evening after the 16 Nov 2026 close by the account engine audited in
edge hunt A, imported from tools/research/edge_hunt_a.py (prepare, leader_orders, run_account, basket_curve, Pos, _trade) with
asym_core.HalfTrail as the exit. Nothing is re-implemented: account_log() below is run_account's loop with a record of every order and its
skip reason added, and every run asserts that its trades, equity line and skip counters equal edge_hunt_a.run_account's on the same inputs
(the run stops if not).

  LEADER_ACCOUNT        the frozen baseline (seasoned, rank 95+ over 63 sessions, 2 new / 8 open, 1% risk, LOW3 stop, HALF3_TRAIL, 0.20% a side)
  LEADER_ACCOUNT_GATE   the same, no new buys on a "falling" evening (score_day breadth: 40% or fewer liquid stocks above their 50-session average)
  LEADER_ACCOUNT_ATR2   the same as the first, stop 2 usual daily moves under the entry

Finality: an equity point is final once its session printed, an evening's orders once its next session printed, a trade once closed. The
account is replayed from the start on every run; final rows already in the kept file are kept exactly as written and any replayed final row
that differs is counted in _meta.replay_conflicts. Byte-stable apart from _meta.built_utc.

Usage, from SatMaps/:
  BHAV=<folder> python3 web/tools/paper_portfolio_leaders.py                       (writes web/public/data + design/data)
  BHAV=<folder> python3 web/tools/paper_portfolio_leaders.py --out FILE [--old FILE] (same rules, FILE only)
  BHAV=<folder> python3 web/tools/paper_portfolio_leaders.py --dry-run 2026-06-01 FILE [--old FILE]   (check only: start moved back; FILE outside the repo)
Test: python3 web/tools/test_paper_portfolio_leaders.py
"""
# ============================================================================================================== FROZEN 16 Nov 2026
REG_REL = "design/PAPER_PORTFOLIOS_PREREG_2026-11-16.md"
REG_MD5 = "d4cdd03843887af36525b2b676fff24f"
START_AFTER = "2026-11-16"      # signal evenings strictly after the 16 Nov 2026 close count
PORTFOLIOS = {
    "LEADER_ACCOUNT": {"change": {}, "first_read_closed": 40,
                       "words": "seasoned stocks (20+ evenings on the liquid list), strength rank 95+ over 63 sessions, strongest first; up to 2 new a day and 8 open; "
                                "risk 1% of equity a trade, 25% position cap, 12% total open risk cap; buy at the next open; stop under the 3-session low "
                                "(at least half, at most 2.5 usual daily moves); half sold at 3x the risk, the rest trailed under the 5-session low once a close "
                                "is 2x the risk up; 40-session limit; cost 0.20% a side"},
    "LEADER_ACCOUNT_GATE": {"change": {"gate": "not_falling"}, "first_read_closed": 40,
                            "words": "LEADER_ACCOUNT, but no new buys on an evening when 40% or fewer liquid stocks are above their 50-session average (market falling)"},
    "LEADER_ACCOUNT_ATR2": {"change": {"stop": "ATR2"}, "first_read_closed": 30,
                            "words": "LEADER_ACCOUNT, with the stop 2 usual daily moves under the entry (same floor and ceiling)"},
}
READ_WEEKS = 26
KILL_DD_PCT = -35.0
GATE_COMPARE_AFTER_FALLING = 10
STUDY_5R_PER_100, RANDOM_5R_PER_100 = 5.48, 2.2     # design/data/edge_hunt_a.json big_winners.real.per_100_trades; controls.RANDOM_ALL pooled rate
READ_RULE = ("First read = kill check only, at the first run with 26+ weeks run (calendar days from the first signal evening to the latest session / 7) "
             "AND 40+ closed trades (LEADER_ACCOUNT_ATR2: 30). 'stopped' if max drawdown (equity line from Rs 1,50,000) is beyond -35%, or the whole "
             "90% range of net R per closed trade is below zero (asym_core.boot over closed trades' net R in exit order: exit session, signal "
             "evening, symbol; blocks of 10, 2,000 draws, seed 11; upper end < 0); otherwise 'kill check passed: keep running'. Written once, kept as "
             "written; a stopped portfolio keeps recording under its label. Always reported: +5R trades per 100 closed beside the study's 5.48 and "
             "random picks' 2.2. GATE vs base compared (no verdict) only after 10+ counted falling evenings. The decisive read is the local 2010 re-run "
             "or about 30 months forward, not this file. This file never calls a portfolio proven, supported or an edge.")
SKIP_WORDS = {"held": "skipped: already held", "no_data": "skipped: no print on the entry session", "locked": "skipped: locked bar (high = low) on the entry session",
              "too_wide": "skipped: stop too wide (over 2.5 usual daily moves)", "too_expensive": "skipped: position cap (one share is over 25% of the account)",
              "risk_under_one_share": "skipped: 1% risk buys less than one share", "heat": "skipped: risk cap (12% total open risk reached)",
              "cash": "skipped: no cash", "gated": "skipped: market falling (no new buys)"}
CUT_WORDS = {"cap25": "bought, cut by the position cap (25%)", "heat": "bought, cut by the risk cap (12% open risk)", "cash": "bought, cut by cash"}
# ==================================================================================================================================
import hashlib, inspect, json, os, sys, tempfile, warnings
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
import edge_hunt_a as EH
PUB, DATA = ROOT / "web" / "public" / "data", ROOT / "design" / "data"
OUT, KEEP = PUB / "paper_portfolio_leaders.json", DATA / "paper_portfolio_leaders.json"
REG = ROOT / REG_REL


def md5(p): return hashlib.md5(Path(p).read_bytes()).hexdigest()


def check_registration():
    h = md5(REG)
    if h != REG_MD5: raise SystemExit(f"registration {REG_REL} changed (md5 {h} != {REG_MD5}); refusing to run")
    return h


def cfg_of(pid): return dict(EH.BASE, seasoned=True, **PORTFOLIOS[pid]["change"])


# ---------------------------------------------------------------- the engine with a record of every order (rule function)
def account_log(P, days, cfg, t_start, orders, u_last, eq0=EH.EQ0):
    """edge_hunt_a.run_account's loop (same arithmetic, same order), plus: per evening the considered candidates with outcome, the names
    not reached and why, gated evenings; per position its sales. Returns the run_account result + 'book', 'pos', 'cash', 'closed_pos'."""
    sk, gate = cfg["stop"], cfg.get("gate")
    max_new, max_open = cfg["max_new"], cfg["max_open"]
    cash = eq0; pos = []; trades = []; curve = []; book = {}; closed_pos = []
    cnt = {"entries": 0, "skip_held": 0, "skip_locked": 0, "skip_too_wide": 0, "skip_no_data": 0, "skip_too_expensive": 0, "skip_heat": 0, "skip_cash": 0,
           "skip_risk_under_one_share": 0, "cap25_binds": 0, "heat_binds": 0, "cash_binds": 0, "full_sessions": 0, "entry_sessions": 0, "gated_days": 0}
    for u in range(t_start + 1, u_last + 1):
        t = u - 1
        d = days.get(t) if t >= t_start else None
        if d is not None:
            cnt["entry_sessions"] += 1
            risk = cfg["risk"]; ev = {"gated": False, "rows": [], "not_reached": [], "not_reached_why": None}
            if gate == "not_falling" and d["state"] == "falling": idx = None; cnt["gated_days"] += 1; ev["gated"] = True
            elif gate == "rising_only" and d["state"] != "rising": idx = None; cnt["gated_days"] += 1; ev["gated"] = True
            else:
                idx = orders.get(t)
                if gate == "half_falling" and d["state"] == "falling": risk = cfg["risk"] / 2
            if idx is not None and len(idx):
                eq = cash + sum(p.value() for p in pos); new = 0; held = {p.j for p in pos}
                stv, stp = d["status"][sk], d["stop"][sk]
                for n_i, i in enumerate(idx):
                    if new >= max_new or len(pos) >= max_open:
                        ev["not_reached"] = [int(x) for x in idx[n_i:]]
                        ev["not_reached_why"] = f"{max_open} open" if len(pos) >= max_open else f"{max_new} new already that day"; break
                    j = int(d["js"][i]); row = {"i": int(i)}; ev["rows"].append(row)
                    if j in held: cnt["skip_held"] += 1; row["why"] = "held"; continue
                    if stv[i] != 0: cnt[f"skip_{EH.STATUS[stv[i]]}"] += 1; row["why"] = EH.STATUS[stv[i]]; continue
                    entry, stop, f = float(d["entry"][i]), float(stp[i]), float(d["f"][i])
                    e_raw, r_raw = entry * f, (entry - stop) * f
                    want = int(np.floor(risk * eq / r_raw)); c25 = int(np.floor(EH.CAP * eq / e_raw))
                    room = EH.HEAT * eq - sum(p.open_risk() for p in pos); hh = int(np.floor(max(0.0, room) / r_raw)); cc = int(np.floor(cash / (e_raw * (1 + EH.COST_SIDE))))
                    n = min(want, c25, hh, cc)
                    row.update(entry_raw=e_raw, stop_raw=stop * f, want=want)
                    if c25 == 0: cnt["skip_too_expensive"] += 1; row["why"] = "too_expensive"; continue
                    if n <= 0:
                        k_ = "risk_under_one_share" if want == 0 else "heat" if hh == 0 else "cash"; cnt[f"skip_{k_}"] += 1; row["why"] = k_; continue
                    if n < want:
                        if c25 == n: cnt["cap25_binds"] += 1; row["cut"] = "cap25"
                        elif hh == n: cnt["heat_binds"] += 1; row["cut"] = "heat"
                        else: cnt["cash_binds"] += 1; row["cut"] = "cash"
                    ht = A.HalfTrail(P, j, u, entry, stop)
                    p = EH.Pos(ht, j, u, entry, stop, f, n, t, int(i)); p.sales = []; cash -= p.spent; pos.append(p); held.add(j); new += 1; cnt["entries"] += 1
                    row["shares"] = n; row["risk_rs"] = n * r_raw
            book[t] = ev
        keep = []
        for p in pos:
            evs = p.ht.step(u)
            for k_, (frac, px) in enumerate(evs):
                k = p.left if (p.ht.done and k_ == len(evs) - 1) else p.shares // 2
                if k <= 0: continue
                pr = k * px * p.f * (1 - EH.COST_SIDE); cash += pr; p.got += pr; p.left -= k; p.cost += k * px * p.f * EH.COST_SIDE; p.sold_value += k * px * p.f
                p.sales.append((u, k, px * p.f))
            if p.ht.done or p.left == 0:
                if p.left > 0:
                    pr = p.left * p.ht.lastc * p.f * (1 - EH.COST_SIDE); cash += pr; p.got += pr; p.cost += p.left * p.ht.lastc * p.f * EH.COST_SIDE; p.sold_value += p.left * p.ht.lastc * p.f
                    p.sales.append((u, p.left, p.ht.lastc * p.f)); p.left = 0
                trades.append(EH._trade(p, u, p.got - p.spent, False)); closed_pos.append((p, u))
            else: keep.append(p)
        pos = keep
        if d is not None and len(pos) >= max_open: cnt["full_sessions"] += 1
        curve.append(cash + sum(p.value() for p in pos))
    open_tr = [EH._trade(p, None, p.got + p.value() - p.spent, True) for p in pos]
    return {"trades": trades + open_tr, "curve": curve, "counts": cnt, "end_equity": curve[-1] if curve else eq0, "u_first": t_start + 1, "u_last": u_last,
            "book": book, "pos": pos, "cash": cash, "closed_pos": closed_pos}


def engine_equal(P, days, cfg, t_start, orders, u_last, mine):
    """True when edge_hunt_a.run_account gives exactly the same trades, equity line and counters on the same inputs"""
    ref = EH.run_account(P, days, cfg, t_start, lambda t, d: orders.get(t), u_last)
    return ref["trades"] == mine["trades"] and ref["curve"] == mine["curve"] and ref["counts"] == mine["counts"]


# ---------------------------------------------------------------- tonight (rule function): the plan for the latest evening
def evening_pool(P, AGE, t, S, rank_key="rs63"):
    """the seasoned rank-95+ pool on evening t in walking order, by edge_hunt_a.prepare's own definitions (universe, ranks, turnover,
    liquid age) without the next session. Returns (js, rs, adr, state)."""
    uni = A.universe(P, t, S); js = np.where(uni)[0]
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore", RuntimeWarning)
        to20 = np.nanmedian(P.TO[t - 19:t + 1, js], axis=0)
    d = {"js": js, "rs63": S["rs"][js], "to20": to20, "age": AGE[t, js]}
    m = EH.pool_mask(d, dict(EH.BASE, seasoned=True), "leader"); o = EH.rank_order_idx(d, "rs63"); o = o[m[o]]
    return js[o], S["rs"][js][o], S["adr"][js][o], S["state"], float(S["breadth"])


def tonight_plan(P, AGE, cfg, t, cash, pos):
    """the names the rule would buy at the next open after evening t, sized on the account as it stands (cash, open positions marked at
    the close of t). Entry estimated at the close of t; stop from that estimate (prepare's formulas); status no-print / locked unknown."""
    S = score_day(P, t)
    if S is None: return {"orders": [], "none_because": "the evening cannot be scored (score_day returned None)"}
    js, rs, adr, state, breadth = evening_pool(P, AGE, t, S)
    head = {"signal_evening": str(P.dates[t]), "market_state": state, "breadth_above_50d_pct": round(breadth, 1), "pool": int(js.size)}
    if cfg.get("gate") == "not_falling" and state == "falling":
        return dict(head, orders=[], none_because=f"market falling ({breadth:.1f}% of liquid stocks above their 50-session average, 40% or fewer): no new buys")
    o = P.AC[t, js]; f = P.C[t, js] / P.AC[t, js]
    if cfg["stop"] == "LOW3": raw = A.stop_raw(P, "LOW3", t, js, o, adr)
    else: raw = o * (1 - 2 * adr / 100)
    st, _, tw, _ = A.apply_bounds(o, raw, adr)
    eq = cash + sum(p.value() for p in pos); held = {p.j for p in pos}; open_n = len(pos); room0 = EH.HEAT * eq - sum(p.open_risk() for p in pos)
    out = []; new = 0; cash_left = cash; room = room0; why_end = None
    for n_i in range(js.size):
        if new >= cfg["max_new"] or open_n >= cfg["max_open"]:
            why_end = f"{cfg['max_open']} open" if open_n >= cfg["max_open"] else f"{cfg['max_new']} new already"; break
        j = int(js[n_i]); sym = str(P.syms[j])
        if j in held: continue
        if not np.isfinite(o[n_i]) or not np.isfinite(adr[n_i]) or tw[n_i] or not (o[n_i] - st[n_i] > 0): continue
        e_raw, r_raw = float(o[n_i] * f[n_i]), float((o[n_i] - st[n_i]) * f[n_i])
        want = int(np.floor(cfg["risk"] * eq / r_raw)); c25 = int(np.floor(EH.CAP * eq / e_raw)); hh = int(np.floor(max(0.0, room) / r_raw))
        cc = int(np.floor(cash_left / (e_raw * (1 + EH.COST_SIDE)))); n = min(want, c25, hh, cc)
        if c25 == 0 or n <= 0: continue
        out.append({"sym": sym, "rank": round(float(rs[n_i]), 1), "shares": n, "buy_at": "next open (about Rs %.2f, the close)" % e_raw,
                    "estimated_entry": round(e_raw, 2), "exit_price": round(float(st[n_i] * f[n_i]), 2), "risk_rs": round(n * r_raw, 2), "value_rs": round(n * e_raw, 2)})
        cash_left -= n * e_raw * (1 + EH.COST_SIDE); room -= n * r_raw; new += 1; open_n += 1
    res = dict(head, orders=out, account_equity_rs=round(eq, 2), cash_rs=round(cash, 2), open_positions=len(pos))
    if not out: res["none_because"] = ("no seasoned stock is ranked 95+ tonight" if js.size == 0 else f"{why_end}" if why_end and new == 0 else
                                       "every ranked name is held, has its stop too wide, or does not fit the caps or cash")
    res["note"] = "plan only: the real entry is the next open; the stop is recomputed from that open (and the name is skipped if it does not print or is locked)"
    return res


# ---------------------------------------------------------------- reads (rule functions)
def max_dd_pct(eq_line, eq0=EH.EQ0):
    cv = np.array([eq0] + [e for _, e, _ in eq_line], float); pk = np.maximum.accumulate(cv)
    return round(float(100 * ((cv - pk) / pk).min()), 2)


def kill_check(pid, weeks, closed, dd):
    """None until the first read is due; then the registered kill check"""
    need = PORTFOLIOS[pid]["first_read_closed"]
    if weeks < READ_WEEKS or len(closed) < need: return None
    order = sorted(closed, key=lambda r: (r["exit_date"], r["signal_date"], r["sym"]))
    b = A.boot([r["net_r"] for r in order])
    by_dd = dd < KILL_DD_PCT; by_r = bool(b is not None and b["hi"] < 0)
    return {"weeks_run": weeks, "closed_trades": len(closed), "max_drawdown_pct": dd, "net_r_per_trade": b, "drawdown_beyond_35": by_dd,
            "net_r_range_wholly_below_zero": by_r, "result": "stopped" if (by_dd or by_r) else "kill check passed: keep running"}


def side_by_side(pf):
    cl = [r for r in pf["trades"] if r["status"] == "closed"]
    return {"return_pct": pf["counters"]["return_pct"], "max_drawdown_pct": pf["counters"]["max_drawdown_pct"], "closed_trades": len(cl),
            "mean_net_r_per_closed_trade": round(float(np.mean([r["net_r"] for r in cl])), 4) if cl else None}


RULE_FUNCS = (cfg_of, account_log, engine_equal, evening_pool, tonight_plan, max_dd_pct, kill_check, side_by_side)


def fingerprint():
    parts = (REG_REL, REG_MD5, START_AFTER, PORTFOLIOS, READ_WEEKS, KILL_DD_PCT, GATE_COMPARE_AFTER_FALLING, STUDY_5R_PER_100, RANDOM_5R_PER_100, READ_RULE,
             SKIP_WORDS, CUT_WORDS, EH.EQ0, EH.CAP, EH.HEAT, EH.COST_SIDE, EH.HORIZON, EH.SEASONED_AT, EH.BASE, EH.STATUS, EH.STOPS,
             A.FLOOR_ADR, A.CEIL_ADR, A.HORIZON, X.MIN_PRICE, LA.SEASONED_AT, LA.T_LO, md5(H / "asym_core.py"),
             *(inspect.getsource(f) for f in (EH.prepare, EH.run_account, EH.Pos, EH._trade, EH.pool_mask, EH.leader_orders, EH.rank_order_idx, EH.basket_curve,
                                              A.HalfTrail, A.stop_raw, A.apply_bounds, A.universe, A.fund_like, A.fund_symbol_mask, A.fund_screen, A.ever_liquid, A.boot,
                                              X.universe_mask, score_day, rank_pct, stalk_core.load_panel, PF.fix_chain, PF.load_panel, LA.liquid_list, LA.liquid_age)),
             *(inspect.getsource(f) for f in RULE_FUNCS))
    return hashlib.sha256(repr(parts).encode()).hexdigest()[:16]


FINGERPRINT = "cda6a94ced6bf1ea"


# ---------------------------------------------------------------- display (not rules)
SHOW_NEXT = 3       # names listed by name after the walk stopped (the rest are counted); a gated evening lists its first 3 ranked names
def r2(x): return None if x is None or not np.isfinite(x) else round(float(x), 2)


def weeks_between(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days // 7


def portfolio(P, AGE, days, dates, pid, t0, u_last, old):
    """one portfolio document (replayed), with final rows taken from `old` (the kept file's portfolio) where present"""
    cfg = cfg_of(pid); syms = P.syms; conflicts = []
    started = t0 is not None and t0 <= u_last
    orders = EH.leader_orders(days, cfg) if days else {}
    t_first = t0
    if started:
        res = account_log(P, days, cfg, t_first, orders, u_last)
        if not engine_equal(P, days, cfg, t_first, orders, u_last, res):
            raise SystemExit(f"{pid}: the logged loop differs from edge_hunt_a.run_account on the same inputs; refusing to write")
    else:
        res = {"trades": [], "curve": [], "book": {}, "pos": [], "cash": EH.EQ0, "closed_pos": [], "counts": {}}
    # equity line + holding every seasoned stock from the same start
    hold = EH.basket_curve(P, days, t_first, u_last) if (started and t_first in days and res["curve"]) else []
    eq_line = [[dates[t_first + 1 + k], r2(v), r2(hold[k]) if len(hold) else None] for k, v in enumerate(res["curve"])]
    # orders
    ord_rows = []
    for t in sorted(res["book"]):
        ev = res["book"][t]; d = days[t]; cand = []
        gl = orders.get(t, [])
        listed = ev["rows"] if not ev["gated"] else [{"i": int(i), "why": "gated"} for i in gl[:SHOW_NEXT]]
        for row in listed:
            i = row["i"]; j = int(d["js"][i]); f = float(d["f"][i]); stp = d["stop"][cfg["stop"]][i]
            x = {"sym": str(syms[j]), "rank": r2(d["rs63"][i]), "planned_entry": r2(d["entry"][i] * f), "stop": r2(stp * f)}
            if "shares" in row:
                x.update(shares=row["shares"], risk_rs=r2(row["risk_rs"]), outcome=CUT_WORDS[row["cut"]] if "cut" in row else "bought")
            else:
                if "want" in row: x["shares_wanted"] = row["want"]
                x["outcome"] = SKIP_WORDS[row["why"]]
            cand.append(x)
        nr = ev["not_reached"] if not ev["gated"] else list(gl[SHOW_NEXT:])
        ord_rows.append({"signal_date": dates[t], "fill_session": dates[t + 1], "market_state": d["state"], "gated": ev["gated"], "candidates": cand,
                         "not_reached_count": len(nr), "not_reached_next": [f"{syms[int(d['js'][i])]} {d['rs63'][i]:.1f}" for i in nr[:SHOW_NEXT]],
                         "not_reached_why": (ev["not_reached_why"] if not ev["gated"] else "market falling (no new buys)") if nr else None})
    # trades
    def trade_row(p, u, is_open):
        r_raw = p.shares * p.r_raw
        x = {"sym": str(syms[p.j]), "signal_date": dates[p.t], "rank": r2(days[p.t]["rs63"][p.i]), "fill_date": dates[p.e], "entry": r2(p.entry_raw),
             "stop": r2(p.entry_raw - p.r_raw), "shares": int(p.shares), "risk_rs": r2(r_raw), "buy_value_rs": r2(p.shares * p.entry_raw),
             "sales": [[dates[su], int(k), r2(px)] for su, k, px in p.sales]}
        if not is_open:
            pnl = p.got - p.spent
            x.update(status="closed", exit_date=dates[u], exit_price=r2(p.sales[-1][2]), exit_reason=p.ht.reason, sessions=int(u - p.e + 1),
                     result_rs=r2(pnl), result_pct=r2(pnl / p.spent * 100), net_r=round(pnl / r_raw, 4), cost_rs=r2(p.cost))
        else:
            pnl = p.got + p.value() - p.spent
            x.update(status="open", shares_left=int(p.left), half_sold=bool(p.ht.half), stop_now=r2(p.ht.cur * p.f), last_close=r2(p.ht.lastc * p.f),
                     marked_at=dates[u_last], value_now_rs=r2(p.value()), result_rs_now=r2(pnl), result_pct_now=r2(pnl / p.spent * 100),
                     net_r_now=round(pnl / r_raw, 4), cost_rs_so_far=r2(p.cost))
        return x
    closed = [trade_row(p, u, False) for p, u in res["closed_pos"]]
    open_rows = [trade_row(p, None, True) for p in res["pos"]]
    # keep final rows as first written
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
    closed.sort(key=lambda r: (r["exit_date"], r["signal_date"], r["sym"])); open_rows.sort(key=lambda r: (r["signal_date"], r["sym"]))
    trades = closed + open_rows
    # counters
    weeks = weeks_between(dates[t_first], dates[u_last]) if started else 0
    end_eq = eq_line[-1][1] if eq_line else EH.EQ0
    dd = max_dd_pct(eq_line) if eq_line else 0.0
    big = sum(r["net_r"] >= 5 for r in closed)
    falling = sum(days[t]["state"] == "falling" for t in days if started and t >= t_first)
    counters = {"weeks_run": weeks, "signal_evenings": len(ord_rows), "falling_evenings": falling, "gated_evenings": sum(o["gated"] for o in ord_rows),
                "closed_trades": len(closed), "open_positions": len(open_rows), "end_equity_rs": r2(end_eq), "return_pct": r2(100 * (end_eq / EH.EQ0 - 1)),
                "hold_every_seasoned_stock_pct": r2(100 * (eq_line[-1][2] / EH.EQ0 - 1)) if eq_line and eq_line[-1][2] is not None else None,
                "max_drawdown_pct": dd, "plus5r_trades": int(big), "plus5r_per_100_closed": r2(100 * big / len(closed)) if closed else None,
                "study_plus5r_per_100": STUDY_5R_PER_100, "random_picks_plus5r_per_100": RANDOM_5R_PER_100,
                "net_r_per_closed_trade": round(float(np.mean([r["net_r"] for r in closed])), 4) if closed else None,
                "cost_paid_rs": r2(sum(r["cost_rs"] for r in closed) + sum(r["cost_rs_so_far"] for r in open_rows)),
                "cash_rs": r2(res["cash"])}
    first_read = (old or {}).get("first_read") or (kill_check(pid, weeks, closed, dd) if started else None)
    if first_read is not None and "read_on" not in first_read: first_read = dict(first_read, read_on=dates[u_last])
    need = PORTFOLIOS[pid]["first_read_closed"]
    label = ("not started" if not started else first_read["result"] if first_read else f"running: first read at {READ_WEEKS} weeks and {need} closed")
    # tonight
    if started:
        tonight = tonight_plan(P, AGE, cfg, u_last, res["cash"], res["pos"])
        tonight["holding"] = [{"sym": r["sym"], "shares": r["shares_left"], "exit_if_below": r["stop_now"]} for r in open_rows]
    else:
        tonight = {"orders": [], "none_because": f"the portfolio starts with the first signal evening after {START_AFTER} (not in the store yet)"}
    return {"id": pid, "rule": PORTFOLIOS[pid]["words"], "status": label, "first_signal_evening": dates[t_first] if started else None,
            "first_entry_session": dates[t_first + 1] if started and t_first + 1 <= u_last else None, "counters": counters, "first_read": first_read,
            "tonight": tonight, "open_positions": open_rows, "trades": trades, "orders": ord_rows, "equity": eq_line,
            "equity_columns": ["session", "account_rs", "hold_every_seasoned_stock_rs"]}, conflicts


def run(start, side, out_paths, old_path):
    check_registration()
    if fingerprint() != FINGERPRINT:
        raise SystemExit(f"frozen rules or the code they rely on changed (fingerprint {fingerprint()} != {FINGERPRINT}): start a new ledger file instead")
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore", RuntimeWarning)
        P = PF.load_panel(); AGE = LA.liquid_age(LA.liquid_list(P))
        dates = [str(d) for d in P.dates]; T = P.T; u_last = T - 1
        t0 = int(np.searchsorted(np.array(dates), start, side=side))
        t0 = t0 if t0 <= u_last else None
        with tempfile.TemporaryDirectory() as tmp:
            EH.SCRATCH = Path(tmp); P._key = "ledger"
            days = EH.prepare(P, AGE, t0, T - 2) if t0 is not None and t0 <= T - 2 else {}
        old = {}
        if old_path is not None and Path(old_path).exists():
            old = {p["id"]: p for p in json.loads(Path(old_path).read_text(encoding="utf-8"))["portfolios"]}
        pfs, conf = [], {}
        for pid in PORTFOLIOS:
            pf, c = portfolio(P, AGE, days, dates, pid, t0, u_last, old.get(pid)); pfs.append(pf); conf[pid] = c
        preview = None
        if t0 is None:
            preview = {pid: tonight_plan(P, AGE, cfg_of(pid), u_last, EH.EQ0, []) for pid in PORTFOLIOS}
    by = {p["id"]: p for p in pfs}
    fall = by["LEADER_ACCOUNT"]["counters"]["falling_evenings"]
    gate_cmp = ({"falling_evenings": fall, "LEADER_ACCOUNT": side_by_side(by["LEADER_ACCOUNT"]), "LEADER_ACCOUNT_GATE": side_by_side(by["LEADER_ACCOUNT_GATE"]),
                 "note": "side by side, no verdict"} if fall >= GATE_COMPARE_AFTER_FALLING else
                {"falling_evenings": fall, "note": f"compared only after {GATE_COMPARE_AFTER_FALLING} counted falling evenings"})
    meta = {"built_by": "web/tools/paper_portfolio_leaders.py", "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "paper_only": True,
            "session": dates[-1], "store": f"{dates[0]}..{dates[-1]} ({T} sessions)", "registration": REG_REL, "registration_md5": REG_MD5,
            "fingerprint": fingerprint(), "start_after": start if side == "right" else None, "start_from": start if side == "left" else None,
            "status": "EXPLORATORY candidates from edge hunt A (registered rule not passed: C3). Paper portfolios only; never called proven by this file",
            "read_rule": READ_RULE, "gate_vs_base": gate_cmp,
            "engine": "tools/research/edge_hunt_a.py prepare / leader_orders / run_account / basket_curve / Pos / _trade + asym_core.HalfTrail, imported; "
                      "the order record loop equals run_account (trades, equity line, counters) on every run",
            "loader": "web/tools/panel_fixed.load_panel; liquid age web/tools/liquid_age.py",
            "prices": "rupees at the entry session's share count (adjusted price x close / adjusted close on the entry session)",
            "net_r": "result in rupees after costs / (shares x (entry - stop)) = per Rs 1 risked",
            "finality": "equity points, evenings' orders and closed trades are kept as first written; open positions, counters and tonight are rewritten each run",
            "replay_conflicts": {k: len(v) for k, v in conf.items()}, "replay_conflict_examples": {k: v[:5] for k, v in conf.items() if v},
            "starts_empty_when": f"no session after {START_AFTER} is in the store yet: correct, not a fault"}
    if preview is not None:
        meta["preview_not_counted"] = {"note": f"what each rule would buy at the next open after {dates[-1]} on a fresh Rs 1,50,000 account; NOT counted (the portfolios start after {START_AFTER})",
                                       **preview}
    out = {"_meta": meta, "portfolios": pfs}
    txt = json.dumps(out, indent=1, ensure_ascii=False) + "\n"
    for p in out_paths: Path(p).write_text(txt, encoding="utf-8")
    print(f"paper portfolios {dates[-1]}: " + "; ".join(f"{p['id']} {p['status']}, closed {p['counters']['closed_trades']}, open {p['counters']['open_positions']}, "
                                                         f"return {p['counters']['return_pct']}%, tonight {[o['sym'] for o in p['tonight'].get('orders', [])]}" for p in pfs))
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
