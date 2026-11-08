"""Run versions: signals -> simulation -> one position per stock -> daily P&L statistics. Also the smoke-run driver.

`run_version` computes outcomes, so the real-data drivers call `engine.require_prereg()` first; synthetic tests call run_version directly.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from . import engine as EN
from . import setups as SU
from .consts import DISC_END, DISC_START, ERA_SPLIT, SEED
from .simulate import one_position, simulate, stats_block, window_days
from .variants import ALL_KEYS, version_id


class Run:
    """A stock sample with its charts, contexts and universe split."""

    def __init__(self, Dd, cols, regime_d, chop_d, nvalid_date=DISC_END, tfs=("D", "W"), keep_dd=True, window=None):
        self.Dd = Dd if keep_dd else None
        self.cols = cols
        self.charts, self.maps = EN.build_charts(Dd, cols, regime_d, chop_d, nvalid_date, tfs)
        self.ctx = SU.Ctx(self.charts, self.maps)
        self.ab = EN.universe_ab(Dd["syms"][cols])
        self.syms = Dd["syms"][cols]
        self.dates = Dd["dates"]
        self.window = tuple(window) if window else (DISC_START, DISC_END)
        self.lo_d, self.hi_d = window_days(self.dates, self.window[0], min(nvalid_date, self.window[1]))
        # discovery: two eras split at ERA_SPLIT; any other window (rehearsal / final): one era (split after the window, era 2 empty)
        self.split_d = next(i for i, d in enumerate(self.dates) if d >= ERA_SPLIT) if not window else self.hi_d + 1


def run_version(R, v, keep_trades=False):
    """One version -> a flat result row (plus the trades if asked). Statistics are for the discovery window only."""
    B = R.charts[v["tf"]]
    lo, hi = B.window_idx(*R.window)
    cen = {}
    sig = SU.generate(R.ctx, v, lo, hi, census=cen)
    TR = R.charts["D"] if v["trigger"] == "lower" else B
    tr, voids = simulate(TR, R.ctx, sig, v)
    n_sig = int(sig["s"].size)
    n_sig_a = int(R.ab[sig["s"]].sum()) if n_sig else 0
    tr = one_position(tr)
    st = stats_block(tr, TR, R.ab, R.dates, R.lo_d, R.hi_d, R.split_d)
    row = dict(id=version_id(v), n_signals=n_sig, n_signals_A=n_sig_a, n_trades_raw=int(sig["s"].size), voids=voids, census=cen)
    for U in ("A", "B", "AB"):
        for era in ("all", "e1", "e2"):
            for key in ("n", "mean", "total", "sharpe"):
                row[f"{U}_{era}_{key}"] = st[U][era][key]
    row.update({f"d_{k}": v.get(k) for k in ALL_KEYS})
    if tr["s"].size:
        row["win"] = float((tr["net"] > 0).mean())
        row["exit_stop"] = float((tr["reason"] == 0).mean())
        row["exit_target"] = float((tr["reason"] == 1).mean())
    else:
        row["win"] = row["exit_stop"] = row["exit_target"] = None
    out = (row, dict(trades=tr, pnl_A=st["A"]["pnl"], pnl_B=st["B"]["pnl"], sig=sig, TR=TR)) if keep_trades else (row, None)
    return out


def load_run(n_stocks=None, seed=SEED, progress=True, tfs=("D", "W")):
    """Real-data Run for the discovery window. n_stocks=None -> every stock liquid on at least one discovery date."""
    t0 = time.time()
    raw = EN.load_daily(DISC_END, open_holdout=False, progress=progress)
    Dd = EN.derive_daily(raw)
    del raw
    in_disc = np.array([DISC_START <= d <= DISC_END for d in Dd["dates"]])
    liquid_any = Dd["liquid"][in_disc].any(axis=0)
    pool = [i for i in range(len(Dd["syms"])) if liquid_any[i]]
    if n_stocks is not None:
        import hashlib
        pool.sort(key=lambda i: hashlib.sha256(f"{seed}|smoke|{Dd['syms'][i]}".encode()).hexdigest())
        pool = sorted(pool[:n_stocks])
    cols = np.array(pool, dtype=np.int64)
    regime_d, chop_d = EN.load_regime_states(Dd["dates"], DISC_END)
    R = Run(Dd, cols, regime_d, chop_d, tfs=tfs)
    R.timing = dict(load_derive_secs=round(time.time() - t0, 1))
    return R
