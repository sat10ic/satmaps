#!/usr/bin/env python3
"""Independent audit of the asymmetry map, round 2 (13 Nov 2026). Recomputes the audited numbers of design/data/asym_map.json and
design/data/asym_portfolio.json with its own plain per-trade loops and its own portfolio engine. It does NOT import asym_core.py,
asym_map.py or asym_portfolio.py. Uses only the audited loader (stalk_core.load_panel) and score_day (liquidity, normal day, strength,
below-high, 3-day span, market state).

Definitions (from the audit briefs; details the briefs left open are listed in the printed "details" lines):
  signal sessions t = 126 .. T-42 (days score_day cannot score are skipped); entry = adjusted open of t+1 (e); risk r = entry - stop.
  universe = score_day(t)["liq"] minus fund-like ranges (median of (high - low) / close over rows max(0, t-249) .. t under 0.004,
  rows <= t only) minus the fund-symbol list as written in the JSON _meta.universe.fund_symbol_lists (symbol contains a pattern,
  or is on the rule list or the hand list). Not fillable = NaN open or close on e, NaN normal day, or high == low on e.
  ADR1 stop = entry x (1 - adr/100). LOW3 stop = lowest low of t-2..t; risk under 0.5 normal days -> widened to 0.5 normal days;
  risk over 2.5 normal days (raw stop) -> dropped.
  Walk bars u = e .. e+H-1 (H = 40, or 80 for the horizon check), skipping bars with no close. Per bar: open <= stop -> out at the
  open; open >= target -> reached; low <= stop -> out at the stop (stop first); else high >= target -> reached.
  HALF3_TRAIL: half at +3R (the open if at or above it, else the level); stop exits the rest; after a close >= +2R, from the next bar
  the stop = max(stop, lowest low of the 5 store sessions before the bar); mark the rest at the last close in the walk.
  Net = gross - 0.004 x entry / r. Excess = mean over the row's days of (row's mean net R that day - every valid universe trade's).
  Types (evening t): YOUNG <= 120 sessions since the first print; BOUNCE 30%+ under the 120-session high and strength < 50;
  IN_MOTION 20%+ in 20 sessions or strength 90+ and at/above the prior 20-session high; NEAR_HIGH strength 70+, 0 < below <= 3;
  PULLBACK strength 70+, below > 3; QUIET the rest.
Portfolio (own engine, rules in run_portfolio's docstring). Usage: BHAV=<folder> python3 tools/research/asym_audit.py
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools"))
from stalk_core import load_panel, score_day
import warnings
warnings.simplefilter("ignore", RuntimeWarning)

T_FIRST, H, COST = 126, 40, 0.004
TOL_RATE, TOL_R, TOL_RS = 0.05, 0.005, 500.0      # rates in percentage points, R means in R, rupees after reconciliation; counts exact
TYPES = ["YOUNG", "BOUNCE", "IN_MOTION", "NEAR_HIGH", "PULLBACK", "QUIET"]
results = []


def report(name, claimed, mine, kind):
    if kind == "count": ok = int(claimed) == int(mine); tol = "exact"
    elif kind == "rate": ok = abs(claimed - mine) <= TOL_RATE + 1e-9; tol = f"+-{TOL_RATE} pp"
    elif kind == "r": ok = abs(claimed - mine) <= TOL_R + 1e-9; tol = f"+-{TOL_R} R"
    elif kind == "rs": ok = abs(claimed - mine) <= TOL_RS; tol = f"+-Rs {TOL_RS:.0f}"
    else: ok = bool(mine); tol = kind
    results.append(ok)
    if kind == "count": fm = lambda v: f"{int(v):,}"
    elif kind in ("rate", "r"): fm = lambda v: f"{v:.4f}"
    elif kind == "rs": fm = lambda v: f"{v:,.0f}"
    else: fm = str
    print(f"  {'PASS' if ok else 'FAIL'}  {name:64} claimed {fm(claimed):>12}  mine {fm(mine):>12}  ({tol})")


# ---------------------------------------------------------------- per-trade loops (own code)
def walk(O, Hh, L, C, e, last, stop, tgt):
    """first passage to tgt before stop. Returns (hit, hit_literal, stopped, t_exit); hit_literal does not count a target reached at
    the open of a bar whose low then reaches the stop."""
    hit = False
    for u in range(e, last + 1):
        c = C[u]
        if c != c: continue
        before = hit; o = O[u]
        if o == o:
            if o <= stop: return hit, hit, True, u - e
            if o >= tgt: hit = True
        if L[u] <= stop: return hit, before, True, u - e
        if Hh[u] >= tgt: hit = True
    return hit, hit, False, None


def half3_trail(O, Hh, L, C, e, last, entry, stop):
    r = entry - stop; tgt = entry + 3 * r; cur = stop; trail = False; half = False; got = 0.0; lastc = entry
    def out(px):
        x = (px - entry) / r
        return 0.5 * got + 0.5 * x if half else x
    for u in range(e, last + 1):
        c = C[u]
        if c != c: continue
        if trail:
            lows = [x for x in L[max(0, u - 5):u] if x == x]
            if lows: cur = max(cur, min(lows))
        o = O[u]
        if o == o:
            if o <= cur: return out(o)
            if not half and o >= tgt: half = True; got = (o - entry) / r
        if L[u] <= cur: return out(cur)
        if not half and Hh[u] >= tgt: half = True; got = 3.0
        if c >= entry + 2 * r: trail = True
        lastc = c
    return out(lastc)


def my_boot(xs, n=2000, block=10, seed=777):
    xs = np.asarray(xs, float); m = xs.size; rng = np.random.default_rng(seed); means = np.empty(n)
    nb = -(-m // block)
    for i in range(n):
        idx = []
        for s in rng.integers(0, m - block + 1, nb): idx.extend(range(s, s + block))
        means[i] = xs[idx[:m]].mean()
    return float(xs.mean()), float(np.percentile(means, 5)), float(np.percentile(means, 95))


def type_of(t, j, first, hi120, r20, rs, below):
    if t - first[j] <= 120: return 0
    if hi120[j] <= -30 and rs[j] < 50: return 1
    if r20[j] >= 20 or (rs[j] >= 90 and below[j] <= 0): return 2
    if rs[j] >= 70 and 0 < below[j] <= 3: return 3
    if rs[j] >= 70 and below[j] > 3: return 4
    return 5


# ---------------------------------------------------------------- portfolio (own engine)
class Pos:
    __slots__ = ("j", "e", "entry", "stop", "cur", "r", "tgt", "F", "shares", "rem", "half", "trail", "lastc", "pnl", "rrisk")


def run_portfolio(P, day, lane, start_t=None, exclude=(), random_seed=None, risk=0.01, start_eq=150000.0, log=None):
    """Rules (audit brief): start Rs 1,50,000; each evening the lane's names ranked by 63-session strength then 20-session median
    turnover (random order for the control); next morning enter down the list at the open: at most 2 new a day, at most 8 open,
    no name already held, skip locked / no print / too-wide names (a skip uses no slot); shares = floor(min(risk x equity / rupee
    risk, 25% x equity / price, heat room / rupee risk, cash / (price x 1.002))), equity and cash at the previous close, heat =
    sum over open positions of remaining shares x max(0, entry - current stop), cap 12% of equity; raw prices for share counts;
    0.20% per side on traded value; LOW3 stop with floor and ceiling; HALF3_TRAIL with floor(shares / 2) sold at +3R; 40th bar
    sold at its close; sale cash usable the next morning; signals T_FIRST .. T-42; marked to the last session.
    Details settled by this engine (not in the brief): slots and 'already held' count positions open at the previous close; heat
    uses each position's stop as it stood at the previous close; position value in rupees = shares x adjusted price / F(entry),
    F = adjusted / raw at the entry session (split-safe)."""
    AO, AH, AL, AC, C = P.AO, P.AH, P.AL, P.AC, P.C
    Oc, Hc, Lc, Cc = P._cols
    T = P.T; T_LAST = T - 42
    cash = start_eq; eq_prev = start_eq; open_ = []; curve = []; trades = 0; by_sym = {}; rnets = []
    rng = np.random.default_rng(random_seed) if random_seed is not None else None
    first_day = (start_t if start_t is not None else T_FIRST) + 1
    for d in range(first_day, T):
        t = d - 1
        # ---- entries at the open of d for the signal of t
        if t <= T_LAST and t in day:
            D = day[t]
            if random_seed is not None:
                order = D["js"][rng.permutation(D["js"].size)]
            else:
                m = D[lane]
                cand = D["js"][m]; order = cand[np.lexsort((-D["to20"][m], -D["rs"][m]))]
            held = {p.j for p in open_}; n_open = len(open_); new = 0
            heat = sum(p.rem * max(0.0, p.entry - p.cur) / p.F for p in open_)
            for j in order:
                if new >= 2 or n_open + new >= 8: break
                j = int(j)
                if j in held or P.syms[j] in exclude: continue
                en = AO[d, j]; adr = D["adr"][j]
                if not (en == en and AC[d, j] == AC[d, j] and adr == adr) or AH[d, j] == AL[d, j]: continue
                s0 = D["low3"][j]
                if s0 != s0: continue
                rk = (en - s0) / en * 100
                if rk > 2.5 * adr: continue
                st = en * (1 - 0.5 * adr / 100) if rk < 0.5 * adr else s0
                F = AC[d, j] / C[d, j]; price = en / F; rrisk = (en - st) / F
                if not rrisk > 0: continue
                sh = int(np.floor(min(risk * eq_prev / rrisk, 0.25 * eq_prev / price, max(0.0, 0.12 * eq_prev - heat) / rrisk, cash / (price * 1.002))))
                if sh < 1: continue
                cash -= sh * price * 1.002; heat += sh * rrisk
                p = Pos(); p.j, p.e, p.entry, p.stop, p.cur, p.r, p.F = j, d, en, st, st, en - st, F
                p.tgt = en + 3 * p.r; p.shares = p.rem = sh; p.half = p.trail = False; p.lastc = en; p.pnl = -sh * price * 0.002; p.rrisk = rrisk
                open_.append(p); new += 1; trades += 1; held.add(j)
        # ---- the day's bar for every open position
        still = []
        for p in open_:
            O, Hh, L, Cl = Oc[p.j], Hc[p.j], Lc[p.j], Cc[p.j]; c = Cl[d]; done = False
            def sell(n, px_adj):
                nonlocal cash
                v = n * px_adj / p.F; cash += v * 0.998; p.pnl += n * (px_adj - p.entry) / p.F - v * 0.002; p.rem -= n
            if c == c:
                if p.trail:
                    lows = [x for x in L[max(0, d - 5):d] if x == x]
                    if lows: p.cur = max(p.cur, min(lows))
                o = O[d]
                if o == o and o <= p.cur: sell(p.rem, o); done = True
                elif o == o and not p.half and o >= p.tgt: sell(p.shares // 2, o); p.half = True
                if not done and L[d] <= p.cur: sell(p.rem, p.cur); done = True
                if not done and not p.half and Hh[d] >= p.tgt: sell(p.shares // 2, p.tgt); p.half = True
                if not done:
                    if c >= p.entry + 2 * p.r: p.trail = True
                    p.lastc = c
            lim = False
            if not done and d - p.e >= H - 1: sell(p.rem, p.lastc); done = True; lim = True
            if done or p.rem == 0:
                rnets.append((lim, p.pnl / (p.shares * p.rrisk)))
                by_sym[P.syms[p.j]] = by_sym.get(P.syms[p.j], 0.0) + p.pnl
                if log is not None: log.append((P.syms[p.j], str(P.dates[p.e]), p.pnl))
            else: still.append(p)
        open_ = still
        eq = cash + sum(p.rem * p.lastc / p.F for p in open_)
        curve.append(eq); eq_prev = eq
    a = np.array(curve); dd = float((a / np.maximum.accumulate(a) - 1).min() * 100)
    return {"end": float(a[-1]), "dd": dd, "trades": trades, "open_end": len(open_), "by_sym": by_sym, "rnets": rnets}


def buy_hold(P, js, t0, start_eq=150000.0):
    """equal rupee weights in every universe name of evening t0, bought at the open of t0+1 (no cost), held to the store's end,
    each name marked at its last close; drawdown on daily closing value"""
    e = t0 + 1; js = [int(j) for j in js if np.isfinite(P.AO[e, j])]; w_ = start_eq / len(js)
    last = np.array([P.AO[e, j] for j in js]); curve = []
    for u in range(e, P.T):
        c = P.AC[u, js]; last = np.where(np.isfinite(c), c, last); curve.append(float(np.sum(w_ * last / P.AO[e, js])))
    a = np.array(curve); return 100 * (a[-1] / start_eq - 1), float((a / np.maximum.accumulate(a) - 1).min() * 100), len(js)


def main():
    J = json.loads((ROOT / "design" / "data" / "asym_map.json").read_text(encoding="utf-8")); M = J["_meta"]; ROWS = {r["id"]: r for r in J["rows"]}
    PF = json.loads((ROOT / "design" / "data" / "asym_portfolio.json").read_text(encoding="utf-8"))
    FL = M["universe"]["fund_symbol_lists"]
    P = load_panel(); T, N = P.T, P.N; T_LAST = T - 42
    AO, AH, AL, AC = P.AO, P.AH, P.AL, P.AC
    P._cols = Oc, Hc, Lc, Cc = tuple(X.T.tolist() for X in (AO, AH, AL, AC))
    import hashlib
    FUNDS = sorted(FL["rule_list"]); FSET = set(FUNDS)
    fundsym = np.array([s_ in FSET for s_ in P.syms])                     # exact tickers, read from the JSON (no substring rule)
    first = np.array([int(np.argmax(np.isfinite(P.C[:, j]))) if np.isfinite(P.C[:, j]).any() else T for j in range(N)])
    rng_all = (AH - AL) / AC
    ix = {s_: i for i, s_ in enumerate(P.syms)}; w = slice(T - 250, T)
    med = np.nanmedian(rng_all[w], axis=0) * 100; mto = np.nanmedian(P.TO[w], axis=0) / 100; upx = np.nanmedian(P.C[w], axis=0)

    # ================================================================ 1. fund screen, both directions (own correlation code)
    print("[1] fund screen: the exact-ticker list in _meta.universe.fund_symbol_lists.rule_list")
    report("excluded fund tickers", M["universe"]["excluded_symbols_total"], len(FUNDS), "count")
    report("md5 of the sorted tickers matches the JSON's", "", hashlib.md5("\n".join(FUNDS).encode()).hexdigest() == M["universe"]["excluded_symbols_md5"], "md5")
    report("tickers on the list that are in the store", len(FUNDS), int(fundsym.sum()), "count")
    RET = P.RET; fj = [ix[s_] for s_ in FUNDS if s_ in ix]
    def pc(a, b, lag=0):
        if lag: a, b = a[lag:], b[:-lag]
        m = np.isfinite(a) & np.isfinite(b)
        return (float(np.corrcoef(a[m], b[m])[0, 1]), int(m.sum())) if m.sum() >= 120 else (np.nan, int(m.sum()))
    def best_fund_corr(j, lag=0):
        out = (np.nan, "-")
        for k in fj:
            if k == j: continue
            c, _ = pc(RET[:, j], RET[:, k], lag)
            if c == c and not (c <= out[0]): out = (c, P.syms[k])
        return out
    # basket test: a sector / index fund tracks the average of the stocks it holds far more closely than any single stock does.
    # Basket = equal-weight daily return of the 15 non-fund liquid stocks most correlated with the symbol (itself excluded).
    # ever liquid in the store: score_day's liquid-mask formula (20-session median turnover >= Rs 5 Cr, 15+ prints in 20, prints at t and
    # t-62), evaluated for every t = 62 .. T-1 (re-implemented here so the basket pool is fixed before any outcome is read)
    liqany = np.zeros(N, bool)
    for t in range(62, T):
        liqany |= (np.nanmedian(P.TO[t - 19:t + 1], axis=0) >= 500) & (np.isfinite(P.C[t - 19:t + 1]).sum(axis=0) >= 15) & np.isfinite(AC[t]) & np.isfinite(AC[t - 62])
    cand = np.where(np.isfinite(RET).sum(axis=0) >= 120)[0]; Zr = RET[:, cand]
    mu = np.nanmean(Zr, 0); sd = np.nanstd(Zr, 0); Zs = np.where(np.isfinite(Zr), (Zr - mu) / sd, 0.0); cnt = np.isfinite(Zr).astype(float)
    Cm = (Zs.T @ Zs) / np.maximum(cnt.T @ cnt, 1); stock_col = np.array([(not fundsym[j]) and liqany[j] for j in cand]); cpos = {int(j): a for a, j in enumerate(cand)}
    def basket_corr(j):
        a = cpos.get(int(j))
        if a is None or cnt[:, a].sum() < 120: return np.nan
        cs = Cm[a].copy(); cs[a] = -9; cs[~stock_col] = -9; top = np.argsort(-cs)[:15]
        bk = np.nanmean(Zr[:, top], axis=1); m = np.isfinite(Zr[:, a]) & np.isfinite(bk)
        return float(np.corrcoef(Zr[m, a], bk[m])[0, 1])
    MARK = ("ETF", "BEES", "LIQ", "GOLD", "SILV", "GILT", "NIF", "SENSEX", "BETA", "ADD", "CASE", "MOM", "SML", "SMALL", "MID", "NEXT50", "TOP", "BANK", "PSU")
    no_ev = []; ev_counts = {"same-day corr >= 0.85 with another listed fund": 0, "basket corr >= 0.90": 0, "range under 0.5% (cash / gilt / bond fund)": 0, "fund ticker only": 0}
    print("    symbol       range%  turnover Cr  unit px  best corr with another listed fund   basket corr  evidence")
    for s_ in FUNDS:
        j = ix[s_]; c, cp = best_fund_corr(j); bc = basket_corr(j)
        if c == c and c >= 0.85: ev = "same-day corr >= 0.85 with another listed fund"
        elif bc == bc and bc >= 0.90: ev = "basket corr >= 0.90"
        elif med[j] == med[j] and med[j] < 0.5: ev = "range under 0.5% (cash / gilt / bond fund)"
        elif any(k in s_ for k in MARK) or s_ in ("MON100", "MONQ50"): ev = "fund ticker only"   # MON100 / MONQ50: Nasdaq funds, overseas hours
        else: ev = "NONE"; no_ev.append(s_)
        if ev != "NONE": ev_counts[ev] += 1
        if not (c == c and c >= 0.93):
            print(f"    {s_:12} {med[j]:6.2f}  {mto[j]:10.1f}  {upx[j]:8.2f}  {c:6.3f} {cp:24}  {bc:6.3f}  {ev}")
    print(f"    (the other {sum(1 for s_ in FUNDS if (lambda c: c == c and c >= 0.93)(best_fund_corr(ix[s_])[0]))} track another listed fund at 0.93+ and are not printed)")
    print(f"    evidence counts: {ev_counts}")
    report("listed symbols with no fund evidence (ticker, tracking, basket or range)", 0, len(no_ev), "count")
    for s_ in sorted(set(M["universe"].get("clause_d_caught") or []) if isinstance(M["universe"].get("clause_d_caught"), list) and M["universe"]["clause_d_caught"] and isinstance(M["universe"]["clause_d_caught"][0], str) else [x["sym"] if isinstance(x, dict) else x for x in (M["universe"].get("clause_d_caught") or [])]) + ["DEFENCE", "MODEFENCE", "GROWWDEFNC", "GROWWPOWER"]:
        if s_ not in ix: print(f"      {s_}: not in the store"); continue
        j = ix[s_]; c, cp = best_fund_corr(j)
        print(f"      clause (d) / round-4 name {s_:11} on list {s_ in FSET}  basket {basket_corr(j):6.3f}  best fund {c:6.3f} ({cp})  range {med[j]:.2f}%  turnover Rs {mto[j]:.1f} Cr  unit px {upx[j]:.2f}  sessions {int(np.isfinite(RET[:, j]).sum())}  ever liquid {bool(liqany[j])}")
    print("    by-name seed additions vs operating companies (basket corr; companies for scale: INFY, DLF, CDSL, NTPC, GODREJPROP):")
    for s_ in ("ICICIB22", "SILVERAXIS", "MOMMIDCAP", "MOREALTY", "MOCAPITAL", "ENERGY", "MONQ50", "INFY", "DLF", "CDSL", "NTPC", "GODREJPROP"):
        j = ix[s_]; c, cp = best_fund_corr(j); c1, cp1 = best_fund_corr(j, 1)
        print(f"      {s_:11} basket {basket_corr(j):6.3f}  best fund {c:6.3f} ({cp})  lagged {c1:6.3f} ({cp1})  range {med[j]:.2f}%  turnover Rs {mto[j]:.1f} Cr  unit px {upx[j]:.2f}  shared sessions with RET {int(np.isfinite(RET[:, j]).sum())}")
    # leftovers: liquid on some day since t = 126, not excluded, behaving like a fund
    leftovers = []
    for j in np.where(liqany & ~fundsym)[0]:
        if not np.isfinite(RET[:, j]).sum() >= 120: continue
        c, cp = best_fund_corr(j); c1, _ = best_fund_corr(j, 1); bc = basket_corr(j)
        # basket line 0.88: operating companies reach at most about 0.86 here (NFL 0.860, RVNL 0.856, IRFC 0.852, RAILTEL 0.851);
        # sector funds sit at 0.90-0.95 (MOREALTY 0.952, MOCAPITAL 0.950, ENERGY 0.903, ICICIB22 0.901). Groww AMC tickers are read by name.
        if (c >= 0.93 or c1 >= 0.80 or (bc >= 0.90 and mto[j] < 100 and med[j] < 3.0)) or (P.syms[j].startswith("GROWW") and P.syms[j] != "GROWW") or P.syms[j] == "ELMDIV":   # GROWW itself is the listed company
            leftovers.append(int(j)); print(f"    LEFTOVER? {P.syms[j]:12} best fund {c:6.3f} ({cp})  lagged {c1:6.3f}  basket {bc:6.3f}  range {med[j]:.2f}%  turnover Rs {mto[j]:.1f} Cr  unit px {upx[j]:.2f}")
    # basket-correlation reconciliation: every non-excluded symbol with 120+ sessions at 0.88+ under my method or the builder's figure
    bfig = {}
    for k_ in ("margin_top40_remaining", "basket_margin_top30_remaining_liquid", "near_line_085_to_093"):
        for x in M["universe"].get(k_) or []:
            if x.get("basket_corr") is not None: bfig[x["sym"]] = x["basket_corr"]
    near = []
    for j in range(N):
        if fundsym[j] or np.isfinite(RET[:, j]).sum() < 120: continue
        bc = basket_corr(j) if int(j) in cpos else np.nan
        if (bc == bc and bc >= 0.88) or bfig.get(P.syms[j], 0) >= 0.88: near.append((P.syms[j], bc, bfig.get(P.syms[j]), mto[j], bool(liqany[j])))
    print("    non-excluded symbols with basket corr 0.88+ under either method (mine / builder's / turnover Rs Cr / ever liquid):")
    for x in sorted(near, key=lambda x: -(x[1] if x[1] == x[1] else 0)): print(f"      {x[0]:12} mine {x[1]:6.3f}  builder {x[2] if x[2] is not None else '-':>6}  turnover {x[3]:7.1f}  ever liquid {x[4]}")
    for s_ in ("INFY", "RCF", "NFL", "RVNL", "IRFC", "RAILTEL"):
        print(f"      for scale {s_:9} mine {basket_corr(ix[s_]):.3f}  builder {bfig.get(s_, '-')}")
    for s_ in ("ELMDIV",):
        j = ix[s_]
        print(f"    {s_}: prints on {int(np.isfinite(P.C[:, j]).sum())} sessions, range {med[j]:.2f}%, turnover Rs {mto[j]:.2f} Cr, unit px {upx[j]:.2f}")

    # ================================================================ trade loops
    tr = {k: [] for k in ("t", "j", "a_hit", "l_ok", "l_hit", "l_st3", "l_net", "l_gross", "l_cost", "ty", "state", "ret5", "rs", "coil", "l_entry", "l_stop")}
    fund_days = 0; fsym_days = 0; fsym_days_after_range = 0; win_days = []; day = {}; state_of = {}
    print("\naudit: walking every universe stock-day ...", flush=True)
    for t in range(T_FIRST, T):
        S = score_day(P, t)
        if S is None: continue
        w0 = max(0, t - 249)
        fund = np.isfinite(mf := np.nanmedian(rng_all[w0:t + 1], axis=0)) & (mf < 0.004)
        uni = S["liq"] & ~fund & ~fundsym; js = np.where(uni)[0]
        adr, rs, below, coil = S["adr"], S["rs"], S["below"], S["coil"]
        hi120 = (AC[t] / np.nanmax(AH[t - 119:t + 1], axis=0) - 1) * 100; r20 = (AC[t] / AC[t - 20] - 1) * 100; ret5 = (AC[t] / AC[t - 5] - 1) * 100
        ty_all = np.array([type_of(t, j, first, hi120, r20, rs, below) for j in js], int)
        to20 = np.nanmedian(P.TO[t - 19:t + 1], axis=0)
        low3 = np.nanmin(AL[t - 2:t + 1], axis=0)
        if t <= T_LAST:
            day[t] = {"js": js, "rs": rs[js], "to20": to20[js], "adr": adr, "low3": low3,
                      "MOTION_20": (ty_all == 2) & np.isfinite(ret5[js]) & (ret5[js] >= 20), "LEADER_95": rs[js] >= 95, "NEARHIGH_95": (ty_all == 3) & (rs[js] >= 95)}
        if t == T - 1: tonight = dict(S=S, js=js, ty=dict(zip(js.tolist(), ty_all.tolist())), ret5=ret5, low3=low3, uni=uni)
        if t > T_LAST: continue
        win_days.append(t); state_of[t] = S["state"]
        fund_days += int((S["liq"] & fund).sum()); fsym_days += int((S["liq"] & fundsym).sum()); fsym_days_after_range += int((S["liq"] & ~fund & fundsym).sum())
        e = t + 1; last = min(e + H - 1, T - 1); st_code = ["rising", "choppy", "falling"].index(S["state"])
        for i, j in enumerate(js):
            j = int(j); en = AO[e, j]; a = adr[j]
            if not (np.isfinite(en) and np.isfinite(AC[e, j]) and np.isfinite(a)) or AH[e, j] == AL[e, j]: continue
            O, Hh, L, C = Oc[j], Hc[j], Lc[j], Cc[j]
            sa = en * (1 - a / 100)
            h_, _, _, _ = walk(O, Hh, L, C, e, last, sa, en + 3 * (en - sa))
            l_ok = False; l_hit = False; st3 = False; net = gross = cost = s = np.nan
            if np.isfinite(low3[j]):
                s0 = low3[j]; risk = (en - s0) / en * 100
                if risk <= 2.5 * a:
                    s = en * (1 - 0.5 * a / 100) if risk < 0.5 * a else s0
                    if en - s > 0:
                        l_ok = True; r = en - s
                        l_hit, _, stp, tx = walk(O, Hh, L, C, e, last, s, en + 3 * r)
                        st3 = stp and tx <= 2
                        gross = half3_trail(O, Hh, L, C, e, last, en, s); cost = COST * en / r; net = gross - cost
            for k, v in (("t", t), ("j", j), ("a_hit", h_), ("l_ok", l_ok), ("l_hit", l_hit), ("l_st3", st3), ("l_net", net), ("l_gross", gross), ("l_cost", cost),
                         ("ty", ty_all[i]), ("state", st_code), ("ret5", ret5[j]), ("rs", rs[j]), ("coil", coil[j]), ("l_entry", en), ("l_stop", s)): tr[k].append(v)
    X = {k: np.array(v) for k, v in tr.items()}
    L3 = X["l_ok"]; tt = X["t"]
    cut_t = win_days[int(len(win_days) * 0.6)]
    base_day = {t: float(X["l_net"][L3 & (tt == t)].mean()) for t in win_days if (L3 & (tt == t)).any()}

    def row(sel):
        s = sel & L3; days = sorted(set(tt[s].tolist()))
        dm = {d: float(X["l_net"][s & (tt == d)].mean()) for d in days}
        return {"s": s, "n": int(s.sum()), "p3": 100 * float(X["l_hit"][s].mean()), "st3": 100 * float(X["l_st3"][s].mean()), "net_tw": float(X["l_net"][s].mean()),
                "net_dw": float(np.mean(list(dm.values()))), "excess": float(np.mean([dm[d] - base_day[d] for d in days])), "days": len(days),
                "ex_series": [dm[d] - base_day[d] for d in days], "net_series": [dm[d] for d in days], "dm": dm}

    print(f"\nwindow {P.dates[T_FIRST]} .. {P.dates[T_LAST]}: {len(win_days)} signal days scored")
    print("\n[universe]")
    U = M["universe"]
    report("fund-like (range) stock-days removed in the window", U["fund_like_excluded_stock_days_in_window"], fund_days, "count")
    print(f"        fund-symbol stock-days among liquid names: {fsym_days:,} (all), {fsym_days_after_range:,} (after the range rule); sum of the JSON list's per-symbol days "
          f"{sum(x['liquid_stock_days_in_window'] for x in U['fund_symbol_excluded']):,}")
    report("fund-symbol stock-days removed beyond the range rule", U["fund_symbol_excluded_stock_days_in_window"], fsym_days_after_range, "count")
    md = {P.syms[j] for j in leftovers}
    lo_days = {P.syms[j]: int((X["j"] == j).sum()) for j in leftovers}
    print(f"        leftover stock-days in BASE ADR1 (my universe): {lo_days}; total {sum(lo_days.values()):,} = {100 * sum(lo_days.values()) / len(X['t']):.4f}% of BASE")
    md_days = int(np.isin(X["j"], list(leftovers)).sum())
    md_edge = int((np.isin(X["j"], list(leftovers)) & (X["ty"] == 2) & (X["ret5"] >= 20) & L3).sum())
    print(f"        data-evident funds still in the universe {sorted(md)}: {md_days:,} stock-days in BASE ADR1, {md_edge} in the EDGE row, "
          f"{int((np.isin(X['j'], list(leftovers)) & (X['rs'] >= 95) & L3).sum())} in strength 95+ (LEADER_95's row)")
    report("signal days", M["window"]["signal_days"], len(win_days), "count")

    print("\n[BASE] ADR1 and LOW3, after the fund screen")
    b = J["base"]["NEXT_OPEN|ADR1"]; bb = J["_meta"]["before_fund_symbol_fix"]["base"]
    report("BASE ADR1 n", b["n"], len(X["t"]), "count")
    report("BASE ADR1 P(+3R) %", b["p_hit_pct"]["3R"], 100 * float(X["a_hit"].mean()), "rate")
    b = J["base"]["NEXT_OPEN|LOW3"]
    report("BASE LOW3 n", b["n"], int(L3.sum()), "count")
    report("BASE LOW3 P(+3R) %", b["p_hit_pct"]["3R"], 100 * float(X["l_hit"][L3].mean()), "rate")
    report("BASE LOW3 stopped within 3 sessions %", b["stopped_within_3_pct"], 100 * float(X["l_st3"][L3].mean()), "rate")
    report("BASE LOW3 net HALF3_TRAIL (trade-weighted) R", b["net_mean_r"]["HALF3_TRAIL"], float(X["l_net"][L3].mean()), "r")
    report("BASE LOW3 net HALF3_TRAIL (day-weighted) R", b["day_weighted_net_mean_r"]["HALF3_TRAIL"], float(np.mean([base_day[t] for t in win_days])), "r")
    print(f"        moved by the fund screen: LOW3 n {bb['NEXT_OPEN|LOW3']['n']:,} -> {b['n']:,}, net HALF3 {bb['NEXT_OPEN|LOW3']['net_mean_r']['HALF3_TRAIL']} -> {b['net_mean_r']['HALF3_TRAIL']}, "
          f"P(+3R) {bb['NEXT_OPEN|LOW3']['p_hit_pct']['3R']} -> {b['p_hit_pct']['3R']}")

    print("\n[cells] NEAR_HIGH rising and all 18 type x state counts (LOW3)")
    jr = ROWS["B|NEAR_HIGH|rising|LOW3"]; r3 = row((X["ty"] == 3) & (X["state"] == 0))
    report("NEAR_HIGH rising P(+3R) %", jr["p_hit_pct"]["3R"], r3["p3"], "rate")
    report("NEAR_HIGH rising net HALF3_TRAIL per trade R", jr["net_mean_r"]["HALF3_TRAIL"], r3["net_tw"], "r")
    report("NEAR_HIGH rising excess R", jr["excess"]["HALF3_TRAIL"]["mean"], r3["excess"], "r")
    bad_cells = 0
    for a, tn in enumerate(TYPES):
        for s_, sn in enumerate(["rising", "choppy", "falling"]):
            if ROWS[f"B|{tn}|{sn}|LOW3"]["n"] != row((X["ty"] == a) & (X["state"] == s_))["n"]: bad_cells += 1
    report("type x state cells whose n differs", 0, bad_cells, "count")

    print("\n[tightness and strength 95+] (LOW3)")
    fin = np.isfinite(X["coil"])
    for rid, sel in (("D|ALL|coil3|0..0.8|LOW3", fin & (X["coil"] < 0.8)), ("D|ALL|coil3|1.8..99|LOW3", fin & (X["coil"] >= 1.8))):
        jr = ROWS[rid]; rr = row(sel)
        report(f"{rid} n", jr["n"], rr["n"], "count"); report(f"{rid} P(+3R) %", jr["p_hit_pct"]["3R"], rr["p3"], "rate")
        report(f"{rid} stopped within 3 %", jr["stopped_within_3_pct"], rr["st3"], "rate")
    jr = ROWS["D|ALL|rs63|95..101|LOW3"]; r6 = row(np.isfinite(X["rs"]) & (X["rs"] >= 95))
    report("strength 95+ n", jr["n"], r6["n"], "count"); report("strength 95+ excess R", jr["excess"]["HALF3_TRAIL"]["mean"], r6["excess"], "r")

    print("\n[2] EDGE row: IN_MOTION with a 5-session move of 20%+, LOW3, HALF3_TRAIL")
    rid = "D|IN_MOTION|ret5_pct|20..999|LOW3"; jr = ROWS[rid]; RB = J["robustness"][rid]
    sel_e = (X["ty"] == 2) & np.isfinite(X["ret5"]) & (X["ret5"] >= 20); re_ = row(sel_e)
    report("n", jr["n"], re_["n"], "count"); report("days", jr["days"], re_["days"], "count")
    report("own day-weighted net R", jr["day_net_mean_r_primary_exit"]["mean"], re_["net_dw"], "r")
    report("day-weighted excess over BASE R", jr["excess"]["HALF3_TRAIL"]["mean"], re_["excess"], "r")
    report("per-trade net R", jr["net_mean_r"]["HALF3_TRAIL"], re_["net_tw"], "r")
    late = [re_["dm"][d] for d in sorted(re_["dm"]) if d >= cut_t]
    report("late 40% own net R", jr["net_late"]["mean"], float(np.mean(late)), "r"); report("late 40% days", jr["net_late"]["days"], len(late), "count")
    eps = set(); rid_ = -1; prev = None; run = {}
    for t in win_days:
        if state_of[t] != prev: rid_ += 1; prev = state_of[t]
        run[t] = rid_
    report("market-state episodes in the row", jr["episodes"], len({run[d] for d in re_["dm"]}), "count")
    s = re_["s"]; g = X["l_gross"][s]; js_ = X["j"][s]; per = {}
    for j, x in zip(js_, g): per[j] = per.get(j, 0.0) + x
    top5 = sorted(per, key=per.get, reverse=True)[:5]; share = sum(per[j] for j in top5) / g.sum()
    keep = ~np.isin(js_, top5)
    print(f"        top 5 stocks by gross R: {[P.syms[j] for j in top5]}; JSON {RB['concentration']['top_5_stocks']}")
    report("top-5 stocks' share of the row's total gross R", RB["concentration"]["top_5_stocks_share_of_total"], round(share, 3), "r")
    report("per-trade net R without the top 5 stocks", RB["concentration"]["net_mean_r_per_trade_without_top_5_stocks"], float(X["l_net"][s][keep].mean()), "r")
    m_, lo, hi = my_boot(re_["net_series"])
    cl = jr["day_net_mean_r_primary_exit"]
    print(f"        own-net range, my block bootstrap (10-session blocks, 2,000 draws, seed 777): {m_:+.4f} ({lo:+.4f} to {hi:+.4f}); claimed ({cl['lo']:+.4f} to {cl['hi']:+.4f})")
    report("own-net 90% range clears zero in my bootstrap", "lo > 0", lo > 0, "same sign")
    lo2 = min(my_boot(re_["net_series"], seed=sd)[1] for sd in (1, 2, 3, 4, 5))
    print(f"        lowest lower end over five more seeds: {lo2:+.4f}")

    print("\n[3] horizon 80 vs 40 on the same trades (signals t <= T-82)")
    H8 = RB["horizon"]; s80 = s & (tt <= T - 82); res = {40: [], 80: []}
    for i in np.where(s80)[0]:
        j = X["j"][i]; e = tt[i] + 1; en, st = X["l_entry"][i], X["l_stop"][i]; r = en - st; O, Hh, L, C = Oc[j], Hc[j], Lc[j], Cc[j]
        for hz in (40, 80):
            last = min(e + hz - 1, T - 1)
            hit10 = walk(O, Hh, L, C, e, last, st, en + 10 * r)[0]
            res[hz].append((hit10, half3_trail(O, Hh, L, C, e, last, en, st) - COST * en / r))
    report("trades", H8["80"]["trades"], len(res[80]), "count"); report("signal days", H8["80"]["signal_days"], len(set(tt[s80].tolist())), "count")
    for hz in (80, 40):
        report(f"H{hz} P(+10R before -1R) %", H8[str(hz)]["p_hit_pct"]["10R"], 100 * np.mean([a for a, _ in res[hz]]), "rate")
        report(f"H{hz} net HALF3_TRAIL per trade R", H8[str(hz)]["net_mean_r_per_trade"]["HALF3_TRAIL"], float(np.mean([b_ for _, b_ in res[hz]])), "r")

    print("\n[stats] BH q, tiers v2, recomputed from the JSON's own fields")
    fam = [r for r in J["rows"] if r["primary_family"] and r.get("tested")]
    ps = np.array([r["excess"]["HALF3_TRAIL"]["p"] for r in fam]); m_ = ps.size
    order = sorted(range(m_), key=lambda i: ps[i]); q = [0.0] * m_; runm = 1.0
    for rank in range(m_, 0, -1):
        i = order[rank - 1]; runm = min(runm, ps[i] * m_ / rank); q[i] = min(runm, 1.0)
    report("family size", M["rows_tested_in_bh_family"], m_, "count")
    report("max |q mine - q JSON|", 0.0, max(abs(q[i] - fam[i]["q"]) for i in range(m_)), "r")
    tiers = {"EDGE": [], "LEAD": []}
    for r in fam:
        ex = r["excess"]["HALF3_TRAIL"]; nl = r.get("net_late") or {}
        lead = ex["lo"] > 0 and r["q"] <= 0.10
        edge = lead and r["day_net_mean_r_primary_exit"]["lo"] > 0 and (nl.get("days") or 0) >= 20 and nl.get("mean") is not None and nl["mean"] >= 0 and r["episodes"] >= 8
        if edge: tiers["EDGE"].append(r["id"])
        elif lead: tiers["LEAD"].append(r["id"])
    report("EDGE rows", M["tiers"]["EDGE"], len(tiers["EDGE"]), "count"); report("LEAD rows", M["tiers"]["LEAD"], len(tiers["LEAD"]), "count")
    report("NONE rows", M["tiers"]["NONE"], len(J["rows"]) - len(tiers["EDGE"]) - len(tiers["LEAD"]), "count")
    report("same EDGE set", "", set(tiers["EDGE"]) == set(M["edge_rows"]), "set equality")
    report("same LEAD set", "", set(tiers["LEAD"]) == set(M["lead_rows"]), "set equality")

    print("\n[4] portfolio, own engine")
    lanes = PF["lanes"]; outs = {}
    for lane in ("MOTION_20", "LEADER_95", "NEARHIGH_95"):
        lg = []; o = run_portfolio(P, day, lane, log=lg); outs[lane] = o; c_ = lanes[lane]["by_risk"]["1.0%"]
        mf = [(sy, dt, round(pn)) for sy, dt, pn in lg if ix[sy] in set(leftovers)]
        report(f"{lane}: portfolio trades in leftover fund-like names {mf[:4]}", 0, len(mf), "count")
        lim = [x for f_, x in o["rnets"] if f_]
        print(f"        {lane}: closed by the 40-session limit {100 * len(lim) / max(1, len(o['rnets'])):.1f}% of trades, mean net R {np.mean(lim) if lim else float('nan'):+.3f} "
              f"(claimed {c_.get('closed_by_40_session_limit_pct')}%, {c_.get('closed_by_40_session_limit_mean_r_net')})")
        report(f"{lane} trades", c_["trades"], o["trades"], "count")
        report(f"{lane} ending equity Rs", c_["end_equity"], o["end"], "rs")
        print(f"        {lane} max drawdown on closing equity: claimed {c_['max_drawdown_pct']}%, mine {o['dd']:.2f}% (not a pass/fail item)")
    print("    control: 200 random-order runs over the whole universe, seeds 1001..1200")
    ctrl = [run_portfolio(P, day, None, random_seed=1000 + k) for k in range(1, 201)]
    ends = np.array([c["end"] for c in ctrl]); C1 = PF["control"]["1.0%"]
    q5, q50, q95 = np.percentile(ends, [5, 50, 95]); grew = 100 * float((ends > 150000).mean())
    print(f"        mine: median {q50:,.0f}, 5th {q5:,.0f}, 95th {q95:,.0f}, grew {grew:.1f}%; claimed median {C1['end_equity_pct']['50']:,.0f}, "
          f"5th {C1['end_equity_pct']['5']:,.0f}, 95th {C1['end_equity_pct']['95']:,.0f}, grew {C1['share_of_runs_that_grew_pct']}%")
    report("control median within Rs 5,000", "", abs(q50 - C1["end_equity_pct"]["50"]) <= 5000, "+-Rs 5,000")
    report("control share that grew within 5 points", "", abs(grew - C1["share_of_runs_that_grew_pct"]) <= 5, "+-5 pp")
    for lane in ("MOTION_20", "LEADER_95", "NEARHIGH_95"):
        pct = 100 * float((ends < outs[lane]["end"]).mean())
        print(f"        {lane}: beats {pct:.1f}% of my control runs (claimed {lanes[lane]['by_risk']['1.0%']['vs_control']['end_equity_percentile']}%)")
    bh0 = buy_hold(P, day[win_days[0]]["js"], win_days[0])
    print(f"    buy-and-hold (own engine, equal weight, no cost): {bh0[2]} names, {bh0[0]:+.2f}%, drawdown {bh0[1]:.2f}%; claimed {PF['benchmark']['names']} names, "
          f"{PF['benchmark']['total_return_pct']}%, {PF['benchmark']['max_drawdown_pct']}%")
    report("buy-and-hold return within 0.5 points (own engine, no cost)", "", abs(PF["benchmark"]["total_return_pct"] - bh0[0]) <= 0.5, "+-0.5 pp")
    print("    ten starts (every 15th signal day from day 0 to day 135, Rs 1,50,000 each, run to the store's end), beside buy-and-hold from the same day")
    starts = [win_days[k * 15] for k in range(10)]; bh = {t0: buy_hold(P, day[t0]["js"], t0) for t0 in starts}
    tops = {lane: sorted(outs[lane]["by_sym"], key=outs[lane]["by_sym"].get, reverse=True) for lane in outs}
    for lane in ("MOTION_20", "LEADER_95", "NEARHIGH_95"):
        theirs = {x["start_signal"]: x for x in lanes[lane]["start_dates"]["runs"]}; rr_ = []; worst = 0.0
        for t0 in starts:
            o = run_portfolio(P, day, lane, start_t=t0); ret = 100 * (o["end"] / 150000 - 1); th = theirs[str(P.dates[t0])]
            rr_.append(ret); worst = max(worst, abs(ret - th["return_pct"]))
            print(f"        {lane} start {P.dates[t0]}: mine {ret:+.2f}% dd {o['dd']:.2f}% trades {o['trades']} | claimed {th['return_pct']:+.2f}% dd {th['max_drawdown_pct']} trades {th['trades']} "
                  f"| buy-and-hold mine {bh[t0][0]:+.2f}% claimed {th['buy_and_hold_same_start_pct']:+.2f}%")
        print(f"        {lane}: ten starts min / median / max {min(rr_):+.1f}% / {np.median(rr_):+.1f}% / {max(rr_):+.1f}%")
        report(f"{lane} ten starts within 0.35 points (about Rs 500) of the claimed returns", "", worst <= 0.35, "+-0.35 pp")
    print("    remove the lane's most profitable stocks in the 1% run (never eligible; the slot passes to the next name)")
    for lane in ("MOTION_20", "LEADER_95", "NEARHIGH_95"):
        bs = outs[lane]["by_sym"]
        for k in (3, 5, 10):
            wt = lanes[lane].get(f"without_top{k}_stocks")
            top = tops[lane][:k]; o = run_portfolio(P, day, lane, exclude=set(top)); ret = 100 * (o["end"] / 150000 - 1)
            print(f"        {lane} without top {k} {top} (made Rs {sum(bs[s_] for s_ in top):,.0f}): end Rs {o['end']:,.0f} ({ret:+.1f}%), drawdown {o['dd']:.1f}%, {o['trades']} trades")
            if wt:
                report(f"{lane} top {k} names equal the claimed", "", top == wt["removed"], "list equality")
                report(f"{lane} without top {k}: ending equity (claimed {wt['return_pct']:+.2f}%)", wt["end_equity"], o["end"], "rs")
    t3 = set(tops["LEADER_95"][:3]); below = []
    for t0 in starts:
        o = run_portfolio(P, day, "LEADER_95", start_t=t0, exclude=t3); ret = 100 * (o["end"] / 150000 - 1)
        below.append(ret < bh[t0][0]); print(f"        LEADER_95 without top 3, start {P.dates[t0]}: {ret:+.1f}% vs buy-and-hold {bh[t0][0]:+.1f}%")
    print(f"        LEADER_95 without its top 3: {sum(below)} of 10 starts end below buy-and-hold from the same day")

    print("\n[5] forward ledger paper_ledger_asym.json")
    LG = json.loads((ROOT / "design" / "data" / "paper_ledger_asym.json").read_text(encoding="utf-8"))
    report("both copies identical", "", (ROOT / "web" / "public" / "data" / "paper_ledger_asym.json").read_bytes() == (ROOT / "design" / "data" / "paper_ledger_asym.json").read_bytes(), "bytes")
    report("rows with a signal date before 2026-11-13", 0, sum(r["signal_date"] < "2026-11-13" for r in LG["rows"]), "count")
    di = {str(d): i for i, d in enumerate(P.dates)}; bad = []; pick_bad = []
    by = {}
    for r in LG["rows"]: by.setdefault((r["lane"], r["signal_date"]), []).append(r)
    for (lane, sd), rs_ in by.items():
        t = di[sd]
        if t != T - 1: bad.append((lane, sd, "date not tonight; not recomputed")); continue
        S = tonight["S"]; js = tonight["js"]
        if lane == "LEADER_95": m = S["rs"][js] >= 95
        elif lane == "MOTION_20": m = np.array([tonight["ty"][j] == 2 for j in js]) & (tonight["ret5"][js] >= 20)
        else: m = np.array([tonight["ty"][j] == 3 for j in js]) & (S["rs"][js] >= 95)
        cand = js[m]; to20 = np.nanmedian(P.TO[t - 19:t + 1], axis=0)
        order = cand[np.lexsort((-to20[cand], -S["rs"][cand]))]; mine = [P.syms[j] for j in order]
        theirs = [r["sym"] for r in sorted(rs_, key=lambda r: r["rank"])]
        if mine != theirs: bad.append((lane, sd, "membership/order", len(mine), len(theirs), sorted(set(mine) ^ set(theirs))[:8]))
        pk = [r for r in rs_ if r.get("picked")]
        if len(pk) > 2: pick_bad.append((lane, sd, len(pk)))
    report("lane membership and rank order mismatches (recomputed)", 0, len(bad), "count")
    for x in bad[:5]: print("        ", x)
    report("lane-days with more than 2 picked", 0, len(pick_bad), "count")
    print(f"        picked so far: {sum(1 for r in LG['rows'] if r.get('picked'))} (all {len(LG['rows'])} rows are '{LG['rows'][0]['status']}' until the entry session prints)")
    for f in ("SatMaps/design/data/paper_ledger.json", "SatMaps/web/public/data/paper_ledger.json", "SatMaps/web/tools/engine_rules.py"):
        rc = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", f], cwd=ROOT).returncode
        report(f"{f.split('SatMaps/')[1]} identical to the committed version", "", rc == 0, "git diff")

    print("\n[6] board asym_board.json")
    bd = json.loads((ROOT / "web" / "public" / "data" / "asym_board.json").read_text(encoding="utf-8"))
    E = {c["sym"] for c in bd["edge"]}; Ld = {c["sym"] for c in bd["lead"]} if isinstance(bd["lead"], list) else set()
    print(f"        lead is {'a list' if isinstance(bd['lead'], list) else 'a summary with no names'}: {bd['lead'] if isinstance(bd['lead'], dict) else len(bd['lead'])}")
    report("lead carries no names", "", not isinstance(bd["lead"], list) or len(bd["lead"]) == 0, "shape")
    report("names in both edge and lead", 0, len(E & Ld), "count")
    allb = [c["sym"] for c in bd["edge"] + (bd["lead"] if isinstance(bd["lead"], list) else []) + bd["geometry"]]
    print("        geometry names (each checked against the list and the leftover rule; basket corr, turnover):")
    for c in bd["geometry"]:
        j = ix[c["sym"]]; print(f"          {c['sym']:12} on fund list {bool(fundsym[j])}  basket {basket_corr(j) if int(j) in cpos else float('nan'):.3f}  turnover Rs {mto[j]:.1f} Cr  unit px {upx[j]:.2f}")
    report("fund symbols (JSON lists) on any board list", 0, sum(fundsym[ix[s_]] for s_ in allb), "count")
    onb = sorted({s_ for s_ in allb if ix[s_] in set(leftovers)})
    report(f"leftover fund-like names on any board list {onb}", 0, len(onb), "count")
    S = tonight["S"]; js = tonight["js"]; edge_mine = []
    for j in js:
        j = int(j)
        if tonight["ty"][j] == 2 and tonight["ret5"][j] >= 20:
            px = AC[T - 1, j]; rk = (px - tonight["low3"][j]) / px * 100
            if np.isfinite(rk) and rk <= 2.5 * S["adr"][j]: edge_mine.append(P.syms[j])
    report("edge list equals my EDGE members tonight (stop inside bounds at tonight's close)", "", set(edge_mine) == E, "set equality")
    print(f"        EDGE members tonight before the bounds: {[P.syms[int(j)] for j in js if tonight['ty'][int(j)] == 2 and tonight['ret5'][int(j)] >= 20]}; inside bounds: {edge_mine}; board: {sorted(E)}")
    print(f"        lead: {len(bd['lead']) if isinstance(bd['lead'], list) else bd['lead'].get('names_in_lead_rows_tonight')} names in LEAD rows tonight")

    print(f"\nAUDIT: {sum(results)} of {len(results)} checks PASS" + ("" if all(results) else "  -- FAILURES ABOVE"))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
