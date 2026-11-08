"""regime.py no-look-ahead: the liquidity / ETF filter is as-of each session (trailing window only).

Synthetic frames only (no bhav store, no web/public/data). Truncating the frames at session T must leave every regime label
dated <= T unchanged. Before the fix the per-symbol median daily range was taken over the whole panel, so a symbol whose range
rose later changed the early universe and therefore the labels.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import regime as RG  # noqa: E402


def _frames(n_sessions=400, n_stable=200, n_late=60, seed=5):
    rng = np.random.RandomState(seed)
    dates = [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2024-01-01", periods=n_sessions)]
    n_all = n_stable + n_late
    syms = [f"A{j:03d}" for j in range(n_all)]
    rets = rng.normal(0.0004, 0.015, size=(n_sessions, n_all))
    rets[300:306, :] -= 0.03                    # a common selloff, so FLUSH days occur
    close = 100.0 * np.exp(np.cumsum(rets, axis=0))
    rng_frac = np.full((n_sessions, n_all), 0.012)
    # LATE symbols: a wide daily range (2%) for sessions 0-149, a tight one (0.1%) from session 150 on.
    # Over all 400 sessions the median range is 0.1% (not eligible); over the first 290 it is 2% (eligible).
    late = slice(n_stable, n_all)
    rng_frac[:150, late] = 0.02
    rng_frac[150:, late] = 0.001
    high = close * (1 + rng_frac / 2)
    low = close * (1 - rng_frac / 2)
    turn = np.full(close.shape, 5000.0)
    idx = pd.Index(dates, name="date")
    cols = pd.Index(syms, name="symbol")
    return {"close": pd.DataFrame(close, index=idx, columns=cols),
            "high": pd.DataFrame(high, index=idx, columns=cols),
            "low": pd.DataFrame(low, index=idx, columns=cols),
            "turnover_lacs": pd.DataFrame(turn, index=idx, columns=cols)}, dates


def test_regime_labels_are_identical_after_truncation():
    fr, dates = _frames()
    cut = dates[290]
    full = RG.regime_series(fr, etf=set())
    trunc_frames = {k: v.loc[v.index <= cut] for k, v in fr.items()}
    trunc = RG.regime_series(trunc_frames, etf=set())
    by_date = {r["date"]: r for r in full}
    checked = 0
    for r in trunc:
        f = by_date[r["date"]]
        assert (r["state"], r["daysSinceFlush"], r["flush"], r["universe"]) == (f["state"], f["daysSinceFlush"], f["flush"], f["universe"]), r["date"]
        checked += 1
    assert checked > 250
