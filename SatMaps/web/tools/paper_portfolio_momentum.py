#!/usr/bin/env python3
"""Forward paper account MOMENTUM_15: the strongest 15 liquid stocks, changed once a month, no stop-loss (18 Nov 2026). PAPER ONLY.

Registration: design/PAPER_PORTFOLIO_MOMENTUM_PREREG_2026-11-18.md (written before any forward row; md5-guarded). Edge hunt F's primary rule
with the lock rule, run forward by tools/research/edge_hunt_f.py's own build_inputs / run_portfolio / run_all_liquid (imported) on
web/tools/panel_ca.load_panel. First rebalance: the first month-end after the 17 Nov 2026 close. The document has the shape of the other
paper accounts; between rebalances `tonight` is a preview of what a month-end tonight would change, not an order.
Usage, from SatMaps/:
  BHAV=<folder> python3 web/tools/paper_portfolio_momentum.py                          (writes web/public/data + design/data)
  BHAV=<folder> python3 web/tools/paper_portfolio_momentum.py --out FILE [--old FILE]
  BHAV=<folder> python3 web/tools/paper_portfolio_momentum.py --dry-run 2026-03-01 FILE [--old FILE]   (check only; FILE outside the repo)
Test: python3 web/tools/test_paper_portfolio_momentum.py
"""
# ============================================================================================================== FROZEN 18 Nov 2026
REG_REL = "design/PAPER_PORTFOLIO_MOMENTUM_PREREG_2026-11-18.md"
REG_MD5 = "16fd3d327eed0034475abc033c67fa0f"
START_AFTER = "2026-11-17"
PID = "MOMENTUM_15"
SPEC = {"look": 252, "k": 15, "buf": 30, "trend": False}
COST = 0.002
WORDS = ("once a month, rank liquid stocks (Rs 5 crore+ a day, Rs 20+, a year of prices) by their rise from 252 sessions ago to 21 sessions ago; hold the top 15; sell one only when it leaves the top 30 at a month-end; "
         "each new buy is a fifteenth of the account, at the next open; no stop-loss; no trade on a locked bar; cost 0.20% a side")
KILL_REBALANCES, KILL_DD_PCT, KILL_BEHIND_POINTS = 12, -60.0, -25.0
HISTORY = {"source": "design/data/edge_hunt_f.json, lock rule; Feb 2011 to 17 Nov 2026 (2011 and 2026 are part years)", "yearly_return_pct": 28.9, "every_liquid_stock_yearly_pct": 10.9, "worst_fall_pct": -54.9,
           "every_liquid_stock_worst_fall_pct": -54.2, "losing_years": 7, "years": 16, "years_ahead": 10, "years_compared": 15,
           "by_year_pct": {"2011": -13.0, "2012": 60.1, "2013": -21.5, "2014": 71.0, "2015": 15.0, "2016": -21.5, "2017": 150.4, "2018": -10.2, "2019": -9.8, "2020": 83.0, "2021": 135.3, "2022": -17.2, "2023": 58.7, "2024": 68.5,
                           "2025": -9.8, "2026": 85.9},
           "every_liquid_stock_by_year_pct": {"2011": -30.0, "2012": 34.0, "2013": -10.7, "2014": 47.3, "2015": 4.0, "2016": 0.4, "2017": 49.3, "2018": -21.3, "2019": -5.8, "2020": 27.8, "2021": 49.5, "2022": 1.1, "2023": 46.8,
                                              "2024": 24.4, "2025": -4.7, "2026": 6.7}}
READ_RULE = ("Kill check at the first run with 12 or more monthly rebalances done: 'stopped' if the account is more than 60% under its high, or behind the benchmark (every liquid stock, equal "
             "weight, monthly) by more than 25 points over those months; otherwise 'kill check passed: keep running'. Written once. A note, no verdict, after each 12 rebalances. "
             "The history is the evidence; this account checks that the rule can be followed. Never called proven or a recommendation.")
# ==================================================================================================================================
import hashlib, inspect, json, sys, warnings
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]
sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "tools" / "research"))
warnings.simplefilter("ignore")
import stalk_core
import asym_core as A
import panel_fixed as PF
import panel_ca as PC
import edge_hunt_f as F
PUB, DATA = ROOT / "web" / "public" / "data", ROOT / "design" / "data"
OUT, KEEP = PUB / "paper_portfolio_momentum.json", DATA / "paper_portfolio_momentum.json"
REG = ROOT / REG_REL; EQ0 = F.EQ0


def md5(p): return hashlib.md5(Path(p).read_bytes()).hexdigest()


def check_registration():
    h = md5(REG)
    if h != REG_MD5: raise SystemExit(f"registration {REG_REL} changed (md5 {h} != {REG_MD5}); refusing to run")
    return h


# ---------------------------------------------------------------- rule functions
def inputs(P, start, side):
    """edge hunt F's inputs on the panel: rebalance days = month-ends after `start` (side 'right') or from it ('left'), plus the latest evening for the preview"""
    dates = [str(d) for d in P.dates]; T = len(dates); ends = [r for r in F.month_ends(dates) if (dates[r] > start if side == "right" else dates[r] >= start)]
    D = F.build_inputs(dates, P.AC, P.AO, P.C, P.TO, P.rng, A.fund_symbol_mask(P), reb=ends, extra_days=[T - 1]); return D, dates


def ranked(D, r):
    """liquid stocks on evening r, strongest first"""
    sc = D["score"][SPEC["look"]][r]; ok = D["liq"][r] & np.isfinite(sc); order = np.argsort(-np.where(ok, sc, -np.inf))[:int(ok.sum())]
    return [int(j) for j in order], sc


def preview(P, D, r, held, equity, cash):
    """what a month-end on evening r would do: sell holdings outside the top 30, fill free places from the top, each a fifteenth of the account, sized at the close of r.
    held: {stock index: value now}. Returns (buys, sell indexes, rank of every liquid stock)"""
    order, sc = ranked(D, r); rank = {j: i for i, j in enumerate(order)}; sells = [j for j in held if rank.get(j, 10 ** 9) >= SPEC["buf"]]; free = SPEC["k"] - (len(held) - len(sells)); buys = []
    budget = equity / SPEC["k"]; cash_left = cash + sum(held[j] * (1 - COST) for j in sells)
    for j in order:
        if len(buys) >= free: break
        if j in held: continue
        px = float(P.C[r, j]); n = int(np.floor(min(budget, cash_left / (1 + COST)) / px)) if np.isfinite(px) and px > 0 else 0
        if n <= 0: continue
        buys.append({"j": j, "shares": n, "px": px}); cash_left -= n * px * (1 + COST)
    return buys, sells, rank


def max_dd_pct(eq_line, eq0=EQ0):
    cv = np.array([eq0] + [e for _, e, _ in eq_line], float); pk = np.maximum.accumulate(cv); return round(float(100 * ((cv - pk) / pk).min()), 2)


def kill_check(rebalances, ret_pct, bench_pct, dd):
    if rebalances < KILL_REBALANCES: return None
    by_dd = bool(dd < KILL_DD_PCT); behind = bool((ret_pct - bench_pct) < KILL_BEHIND_POINTS)
    return {"rebalances": rebalances, "return_pct": ret_pct, "benchmark_pct": bench_pct, "max_drawdown_pct": dd, "more_than_60_under_high": by_dd, "more_than_25_points_behind": behind,
            "result": "stopped" if (by_dd or behind) else "kill check passed: keep running"}


RULE_FUNCS = (inputs, ranked, preview, max_dd_pct, kill_check)


def fingerprint():
    parts = (REG_REL, REG_MD5, START_AFTER, PID, SPEC, COST, WORDS, KILL_REBALANCES, KILL_DD_PCT, KILL_BEHIND_POINTS, HISTORY, READ_RULE, F.EQ0, PC.RATIOS, PC.TOL, PC.FNO_REAL_MAX, PC.FNO_REAL_TURNOVER, md5(H / "asym_core.py"),
             *(inspect.getsource(f) for f in (F.build_inputs, F.month_ends, F.run_portfolio, F.run_all_liquid, F.Book, stalk_core.load_panel, PF.fix_chain, PC.infer_ratio, PC.rechain, PC.apply_ratios, PC.load_panel, PC.fno_symbols)),
             *(inspect.getsource(f) for f in RULE_FUNCS))
    return hashlib.sha256(repr(parts).encode()).hexdigest()[:16]


FINGERPRINT = "1ac0e5e8b903bd3d"


# ---------------------------------------------------------------- display (not rules)
def r2(x): return None if x is None or not np.isfinite(x) else round(float(x), 2)


def month_end_tonight_likely(d):
    """display only: the next weekday is in another month (an exchange holiday can still make tonight the month's last session without this being true)"""
    n = date.fromisoformat(d) + timedelta(days=1)
    while n.weekday() >= 5: n += timedelta(days=1)
    return n.month != date.fromisoformat(d).month


def keep_first(new_rows, old_rows, key, what, conflicts):
    """finality: a row already written is kept as first written; a replayed row that differs, or is missing from the replay, is counted"""
    om = {key(r): r for r in old_rows}; seen = set(); out = []
    for r in new_rows:
        k = key(r); seen.add(k)
        if k in om:
            if om[k] != r: conflicts.append([what, list(k) if isinstance(k, tuple) else k])
            out.append(om[k])
        else: out.append(r)
    for k, r in om.items():
        if k not in seen: conflicts.append([what + " (kept, not replayed)", list(k) if isinstance(k, tuple) else k]); out.append(r)
    return out


def run(start, side, out_paths, old_path):
    check_registration()
    if fingerprint() != FINGERPRINT: raise SystemExit(f"frozen rules or the code they rely on changed (fingerprint {fingerprint()} != {FINGERPRINT}): start a new ledger file instead")
    P = PC.load_panel(); D, dates = inputs(P, start, side); T = len(dates); syms = [str(s) for s in P.syms]; reb = D["reb"]; started = bool(reb); conflicts = []; old = None
    if old_path is not None and Path(old_path).exists(): old = {p["id"]: p for p in json.loads(Path(old_path).read_text(encoding="utf-8"))["portfolios"]}.get(PID)
    def last_ac(j): ii = np.nonzero(np.isfinite(P.AC[:, j]))[0]; return float(P.AC[ii[-1], j]) if len(ii) else np.nan
    if started:
        res = F.run_portfolio(D, SPEC, cost=COST, lock=True); bench = F.run_all_liquid(D, COST); B = res["book"]; s0 = reb[0] + 1
        eq_line = [[dates[u], r2(res["curve"][u]), r2(bench[u])] for u in range(s0, T)]
        closed = [{"sym": syms[j], "signal_date": dates[bd - 1], "fill_date": dates[bd], "status": "closed", "exit_date": dates[sd], "sessions": int(sd - bd + 1), "result_rs": r2(pnl)} for j, bd, sd, pnl in B.closed]
        held_val = {int(j): float(n * last_ac(j)) for j, n in B.pos.items()}
        open_rows = [{"sym": syms[j], "signal_date": dates[B.buy_day[j] - 1], "fill_date": dates[B.buy_day[j]], "status": "open", "buy_value_rs": r2(B.buy_val[j]), "value_now_rs": r2(held_val[j]),
                      "result_rs_now": r2(held_val[j] - B.buy_val[j]), "result_pct_now": r2(100 * (held_val[j] / B.buy_val[j] - 1)), "marked_at": dates[-1]} for j in B.pos]
        equity, cash, cost_paid, rebalances = float(res["curve"][-1]), float(B.cash), float(B.cost_paid), len(reb)
    else:
        eq_line, closed, open_rows, held_val, equity, cash, cost_paid, rebalances = [], [], [], {}, EQ0, EQ0, 0.0, 0
    if old:
        eq_line = keep_first(eq_line[:-1], [r for r in old.get("equity", []) if r[0] < dates[-1]], lambda r: r[0], "equity point", conflicts) + eq_line[-1:]; eq_line.sort(key=lambda r: r[0])
        closed = keep_first(closed, [r for r in old.get("trades", []) if r["status"] == "closed"], lambda r: (r["sym"], r["fill_date"]), "closed trade", conflicts)
    closed.sort(key=lambda r: (r["exit_date"], r["sym"])); open_rows.sort(key=lambda r: (-r["value_now_rs"], r["sym"]))
    buys, sells, rank = preview(P, D, T - 1, held_val, equity, cash); order, sc = ranked(D, T - 1); sc_of = lambda j: r2(100 * float(sc[j])) if np.isfinite(sc[j]) else None
    rows = [{"sym": syms[b["j"]], "rank": rank[b["j"]] + 1, "strength_pct": sc_of(b["j"]), "action": "buy", "shares": b["shares"], "estimated_entry": r2(b["px"]), "value_rs": r2(b["shares"] * b["px"])} for b in buys]
    rows += [{"sym": syms[j], "rank": rank[j] + 1 if j in rank else None, "strength_pct": sc_of(j), "action": "sell" if j in sells else "hold", "shares": None, "estimated_entry": None, "value_rs": r2(v)} for j, v in held_val.items()]
    rows.sort(key=lambda r: (r["rank"] is None, r["rank"] or 0, r["sym"]))
    ret = r2(100 * (equity / EQ0 - 1)); bench_ret = r2(100 * (eq_line[-1][2] / EQ0 - 1)) if eq_line else None; dd = max_dd_pct(eq_line) if eq_line else 0.0
    first_read = (old or {}).get("first_read") or (kill_check(rebalances, ret, bench_ret, dd) if started else None)
    if first_read is not None and "read_on" not in first_read: first_read = dict(first_read, read_on=dates[-1])
    notes = list((old or {}).get("yearly_notes", []))
    if started and rebalances >= 12 and rebalances // 12 > len(notes):
        notes.append({"rebalances": rebalances, "on": dates[-1], "return_pct": ret, "benchmark_pct": bench_ret, "max_drawdown_pct": dd, "closed_trades": len(closed)})
    label = first_read["result"] if first_read else (f"running: first check after {KILL_REBALANCES} monthly changes" if started else f"not started: first monthly change at the first month-end after {START_AFTER}")
    tonight = {"heading": "If the month ended tonight", "signal_evening": dates[-1], "month_end_tonight_likely": month_end_tonight_likely(dates[-1]), "rows": rows,
               "orders": [{"sym": r["sym"], "rank": r["rank"], "shares": r["shares"], "estimated_entry": r["estimated_entry"], "exit_price": None, "risk_rs": None, "value_rs": r["value_rs"]} for r in rows if r["action"] == "buy"],
               "would_sell": [syms[j] for j in sells], "holding": [{"sym": r["sym"], "shares": None, "exit_if_below": None, "sell_at_next_open": False} for r in open_rows],
               "account_equity_rs": r2(equity), "cash_rs": r2(cash), "liquid_stocks_ranked": len(order), "keep_inside_rank": SPEC["buf"], "places": SPEC["k"],
               "note": "a preview, not an order: the account changes only at a month's last session, on that evening's ranking, at the next open"}
    if not buys and not sells: tonight["none_because"] = "nothing would change: every holding is still in the top 30 and there is no free place"
    counters = {"weeks_run": ((date.fromisoformat(dates[-1]) - date.fromisoformat(dates[reb[0]])).days // 7) if started else 0, "rebalances_done": rebalances, "closed_trades": len(closed), "open_positions": len(open_rows), "end_equity_rs": r2(equity),
                "return_pct": ret, "hold_every_seasoned_stock_pct": bench_ret, "max_drawdown_pct": dd, "cost_paid_rs": r2(cost_paid), "cash_rs": r2(cash)}
    pf = {"id": PID, "rule": WORDS, "status": label, "first_signal_evening": dates[reb[0]] if started else None, "first_entry_session": dates[reb[0] + 1] if started else None, "counters": counters, "history": HISTORY, "first_read": first_read,
          "yearly_notes": notes, "tonight": tonight, "open_positions": open_rows, "trades": closed + open_rows, "orders": [], "equity": eq_line, "equity_columns": ["session", "account_rs", "every_liquid_stock_rs"]}
    meta = {"built_by": "web/tools/paper_portfolio_momentum.py", "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "paper_only": True, "session": dates[-1], "store": f"{dates[0]}..{dates[-1]} ({T} sessions)",
            "registration": REG_REL, "registration_md5": REG_MD5, "fingerprint": fingerprint(), "start_after": start if side == "right" else None, "start_from": start if side == "left" else None,
            "status": "Edge hunt F's primary rule (passed its registered conditions on 2011-2026; one history; fell 54.9% once). Paper account only; never called proven or a recommendation",
            "read_rule": READ_RULE, "engine": "tools/research/edge_hunt_f.py build_inputs / run_portfolio (lock rule) / run_all_liquid, imported", "loader": "web/tools/panel_ca.load_panel",
            "finality": "equity points before the latest session and finished trades are kept as first written; holdings, counters and tonight are rewritten each run", "replay_conflicts": {PID: len(conflicts)},
            "replay_conflict_examples": {PID: conflicts[:5]} if conflicts else {}}
    out = {"_meta": meta, "portfolios": [pf]}; txt = json.dumps(out, indent=1, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n"
    for p in out_paths: Path(p).write_text(txt, encoding="utf-8")
    print(f"paper momentum account {dates[-1]}: {label}; monthly changes {rebalances}, holding {len(open_rows)}, return {ret}%, benchmark {bench_ret}%, a month-end tonight would buy {len(buys)} sell {len(sells)}; replay conflicts {len(conflicts)}")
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
