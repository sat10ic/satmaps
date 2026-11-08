"""PE_TESTKIT round 5, sprint S5: loss-streak halving sensitivity, not the full survival layer.

Profile: ULTRA_HIGH from web/tools/risk_profile.DEFAULT_PROFILES (2% risk per trade, 12% open-heat cap, 8 positions, 4 entries a day,
12 a week). Both arms consider the SAME candidate trades (BASELINE filled events of all setups, one trade per stock-day, earlier setup id
wins a tie); capacity can make the accepted trades differ. OFF = flat risk; ON = pe_survival.loss_state halving rule (3 straight losing closed trades
halve the risk; 2 straight wins restore it).

Reported (no CAGR, no return multiple): max drawdown of the equity curve, longest losing streak of closed trades, the number of
halving hits (3-loss transitions, counted in both arms on the closed-trade sequence), and a risk-of-ruin proxy: the share of 2,000
bootstrap resamples of the taken trades' R sequence whose equity falls to 50% of start at flat 2% risk with the arm's sizing rule.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
WEB_TOOLS = ROOT / "web" / "tools"
RISK_PCT = 2.0
HEAT_PCT = 12.0
MAX_POS = 8
PER_DAY = 4
PER_WEEK = 12
RUIN_FLOOR = 0.5
BOOT = 2000
SEED = 20261101
HALVE_STREAK = 3
RESTORE_WINS = 2


def profile_ultra() -> dict:
    """ULTRA_HIGH values from risk_profile (read-only import); the module constants above must agree with it."""
    if str(WEB_TOOLS) not in sys.path:
        sys.path.insert(0, str(WEB_TOOLS))
    import risk_profile  # noqa: WPS433
    p = risk_profile.DEFAULT_PROFILES["ULTRA_HIGH"]
    return dict(risk_per_trade_pct=p["risk_per_trade_pct"], heat_pct=p["heat_pct"], max_positions=p["max_positions"],
                entries_per_day=p["entries_per_day"], entries_per_week=p["entries_per_week"])


def halve_step(state: tuple, pnl: float) -> tuple:
    """Incremental mirror of pe_survival.loss_state: state = (halved, loss_streak, win_streak). A zero P&L trade changes nothing."""
    halved, ls, ws = state
    if pnl < 0:
        ls, ws = ls + 1, 0
        if ls >= HALVE_STREAK:
            halved = True
    elif pnl > 0:
        ls, ws = 0, ws + 1
        if halved and ws >= RESTORE_WINS:
            halved = False
    return (halved, ls, ws)


def simulate(trades: list, survival: bool, week_of: np.ndarray, profile: dict | None = None) -> dict:
    """trades: dicts with entry (session index, fill day), exit (session index of the exit), netR, order (tie-break), stock.
    week_of: session index -> ISO week key (int). Entries reserve capacity before all same-day exits;
    unresolved fill times are conservatively treated as open entries and later exits. Same-day exits close after entries.
    Same-day exits have unknown order and use the supplied order tie-break. The result is a halving sensitivity,
    not validation of RC, liquidity, theme or other survival rules."""
    pr = profile or profile_ultra()
    risk_pct = pr["risk_per_trade_pct"]
    heat = pr["heat_pct"]
    maxp = pr["max_positions"]
    per_day = pr["entries_per_day"]
    per_week = pr["entries_per_week"]
    by_entry: dict = {}
    for tr in trades:
        if int(tr["exit"]) < int(tr["entry"]):
            raise ValueError("exit precedes entry")
        by_entry.setdefault(int(tr["entry"]), []).append(tr)
    for k in by_entry:
        by_entry[k].sort(key=lambda x: (x["order"], x["stock"]))
    by_exit: dict = {}
    for tr in trades:
        by_exit.setdefault(int(tr["exit"]), []).append(tr)
    days = sorted(set(by_entry) | set(by_exit))
    eq, peak, mdd = 100.0, 100.0, 0.0
    open_pos: list = []
    closed: list = []
    st = (False, 0, 0)
    hits = 0
    taken = 0
    skipped = {"max_positions": 0, "heat": 0, "per_day": 0, "per_week": 0}
    week_count: dict = {}
    mult_sum, mult_n = 0.0, 0
    for d in days:
        n_today = 0
        for tr in by_entry.get(d, []):
            wk = int(week_of[d])
            if eq <= 0:
                skipped["heat"] += 1
                continue
            if len(open_pos) >= maxp:
                skipped["max_positions"] += 1
                continue
            open_risk = sum(p["risk_amt"] for p in open_pos)
            mult = 0.5 if (survival and st[0]) else 1.0
            risk_amt = eq * risk_pct / 100.0 * mult
            if (open_risk + risk_amt) / eq * 100.0 > heat + 1e-9:
                skipped["heat"] += 1
                continue
            if n_today >= per_day:
                skipped["per_day"] += 1
                continue
            if week_count.get(wk, 0) >= per_week:
                skipped["per_week"] += 1
                continue
            pos = dict(exit=int(tr["exit"]), netR=float(tr["netR"]), risk_amt=risk_amt, order=tr["order"], stock=tr["stock"])
            open_pos.append(pos)
            n_today += 1
            week_count[wk] = week_count.get(wk, 0) + 1
            taken += 1
            mult_sum += mult
            mult_n += 1
        for pos in sorted([p for p in open_pos if p["exit"] == d], key=lambda p: p["order"]):
            pnl = pos["netR"] * pos["risk_amt"]
            eq += pnl
            closed.append(pnl)
            prev = st[0]
            st = halve_step(st, pnl)
            if st[0] and not prev:
                hits += 1
            open_pos.remove(pos)
            peak = max(peak, eq)
            mdd = max(mdd, (peak - eq) / peak * 100.0)
    # remaining open positions (exit beyond the last day) are closed at their recorded R
    for pos in sorted(open_pos, key=lambda p: p["order"]):
        pnl = pos["netR"] * pos["risk_amt"]
        eq += pnl
        closed.append(pnl)
        prev = st[0]
        st = halve_step(st, pnl)
        if st[0] and not prev:
            hits += 1
        peak = max(peak, eq)
        mdd = max(mdd, (peak - eq) / peak * 100.0)
    return dict(survival=bool(survival), trades_taken=taken, closed=len(closed), max_drawdown_pct=round(mdd, 2),
                longest_losing_streak=_longest_losing(closed), halving_hits_3_loss=hits, mean_size_multiplier=round(mult_sum / mult_n, 3) if mult_n else None,
                skipped=skipped)


def _longest_losing(pnls: list) -> int:
    best = cur = 0
    for p in pnls:
        if p < 0:
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    return best


def ruin_proxy(netR: np.ndarray, survival: bool, seed: int = SEED, n: int = BOOT) -> float:
    """Share of bootstrap resamples whose equity falls to RUIN_FLOOR of start, at flat RISK_PCT (sized by the arm's rule)."""
    x = np.asarray(netR, dtype=float)
    if x.size == 0:
        return float("nan")
    rng = np.random.default_rng(seed)
    hits = 0
    for _ in range(n):
        seq = x[rng.integers(0, x.size, size=x.size)]
        eq, peak = 1.0, 1.0
        st = (False, 0, 0)
        ruined = False
        for r in seq:
            mult = 0.5 if (survival and st[0]) else 1.0
            pnl = eq * r * RISK_PCT / 100.0 * mult
            eq += pnl
            st = halve_step(st, pnl)
            peak = max(peak, eq)
            if eq <= RUIN_FLOOR:
                ruined = True
                break
        hits += ruined
    return hits / n
