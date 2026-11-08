"""Engine sanity check on real discovery data: 20,000 random market entries with a 1-ATR stop and a 2R target must lose a little after costs.
(The deliberate look-ahead cheat is NOT kept in the package: it is run from a throwaway script, reported, and deleted.)"""
from __future__ import annotations

import numpy as np

from .consts import DISC_END, DISC_START, SEED
from .setups import FILL_WINDOW, exit_cap
from .simulate import simulate

RANDOM_V = dict(tf="D", trigger="same", entry="next_open", stop_ref="atr1.0", stop_buf=0.0, stop_mode="hard", target="R2", exit_choch="hold",
                time_exit="none", partial="off", trail="off", k=3)


def random_signals(R, n=20000, seed=SEED, peek=None):
    """n random (stock, day) decisions at the close of bar e among liquid discovery stock-days with a finite ATR, early enough to be fully
    scored. `peek(B, s, e)` (for the cheat only) may return a boolean mask of rows to keep."""
    B = R.charts["D"]
    lo, hi = B.window_idx(DISC_START, DISC_END)
    last = B.nvalid - 1 - 1 - FILL_WINDOW["D"] - exit_cap(RANDOM_V)
    ok = B.liquid & np.isfinite(B.atr) & (B.atr > 0)
    ok[:lo] = False
    ok[min(hi, last) + 1:] = False
    e, s = np.nonzero(ok)
    rng = np.random.default_rng(seed)
    pick = rng.choice(e.size, size=min(n, e.size), replace=False)
    e, s = e[pick], s[pick]
    if peek is not None:
        m = peek(B, s, e)
        e, s = e[m], s[m]
    return B, dict(s=s.astype(np.int64), e=e.astype(np.int64), e_tr=e.astype(np.int64), t=e.astype(np.int64), w=np.ones(e.size),
                   atr=B.atr[e, s].astype(np.float64), bot=np.full(e.size, np.nan), wick=np.full(e.size, np.nan), swing=np.full(e.size, np.nan),
                   mid=np.full(e.size, np.nan), lim=np.full(e.size, np.nan), top=np.full(e.size, np.nan), tgt=np.full((e.size, 6), np.nan))


def run_random_entries(R, n=20000, seed=SEED, peek=None, min_stop_pct=0.0):
    """Random-entry engine check with the cost breakdown asked for in review: mean AND median cost in R, cost R by stop-width decile (stop as % of
    price), gross and net R by liquidity tier. min_stop_pct (fraction of price) voids rows whose stop is narrower (diagnostic for the dial)."""
    B, sig = random_signals(R, n, seed, peek)
    tr, voids = simulate(B, R.ctx, sig, dict(RANDOM_V))
    stop_pct = tr["r_atr"] * tr["atr"] / tr["entry"] if tr["net"].size else np.zeros(0)
    if min_stop_pct > 0 and tr["net"].size:
        keep = stop_pct >= min_stop_pct
        tr = {k: v[keep] for k, v in tr.items()}
        stop_pct = stop_pct[keep]
    net, cost = tr["net"], tr["gross"] - tr["net"]
    out = dict(n_requested=n, n_signals=int(sig["s"].size), n_trades=int(net.size), voids=voids)
    if net.size:
        se = float(net.std(ddof=1) / np.sqrt(net.size))
        out.update(mean_net_r=float(net.mean()), median_net_r=float(np.median(net)), se=se, ci95=[float(net.mean() - 1.96 * se), float(net.mean() + 1.96 * se)],
                   mean_gross_r=float(tr["gross"].mean()), median_gross_r=float(np.median(tr["gross"])), win=float((net > 0).mean()),
                   exit_stop=float((tr["reason"] == 0).mean()), exit_target=float((tr["reason"] == 1).mean()), exit_time=float((tr["reason"] >= 3).mean()),
                   mean_cost_r=float(cost.mean()), median_cost_r=float(np.median(cost)), median_stop_pct=float(np.median(stop_pct)),
                   share_stop_below_1_5pct=float((stop_pct < 0.015).mean()), share_stop_below_2_5pct=float((stop_pct < 0.025).mean()))
        edges = np.quantile(stop_pct, np.linspace(0, 1, 11))
        dec = np.clip(np.searchsorted(edges, stop_pct, side="right") - 1, 0, 9)
        out["by_stop_decile"] = [dict(decile=d + 1, stop_pct_lo=float(edges[d]), stop_pct_hi=float(edges[d + 1]), n=int((dec == d).sum()),
                                      mean_cost_r=float(cost[dec == d].mean()), median_cost_r=float(np.median(cost[dec == d])), mean_gross_r=float(tr["gross"][dec == d].mean()),
                                      mean_net_r=float(net[dec == d].mean())) for d in range(10) if (dec == d).any()]
        out["by_tier"] = {name: dict(n=int((tr["tier"] == t).sum()), mean_gross_r=float(tr["gross"][tr["tier"] == t].mean()), mean_net_r=float(net[tr["tier"] == t].mean()),
                                     median_net_r=float(np.median(net[tr["tier"] == t])), mean_cost_r=float(cost[tr["tier"] == t].mean()),
                                     median_cost_r=float(np.median(cost[tr["tier"] == t])))
                          for t, name in enumerate(("ge50cr", "10to50cr", "lt10cr")) if (tr["tier"] == t).any()}
    return out
