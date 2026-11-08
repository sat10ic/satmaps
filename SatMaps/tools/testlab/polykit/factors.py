"""Factor series for the residual-alpha regression (doc section 8.3 item 2): Nifty 500 and 12-1 month momentum.

Momentum: score at session s = close(s-21) / close(s-252) - 1 (no information from s). Sort the liquid universe as of s; the
factor return realised on session t = s+1 is mean(return of top decile) - mean(return of bottom decile).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
INDEX_PATH = ROOT / "design" / "data" / "feeds" / "index_history.jsonl"
LOOKBACK = 252
SKIP = 21
MIN_NAMES = 50


def nifty500_returns(dates, path=None) -> np.ndarray:
    """Close-to-close return on each session in `dates` (NaN where the index close is missing either day)."""
    close = {}
    with open(path or INDEX_PATH, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("index") == "NIFTY 500" and r.get("close") is not None:
                close[str(r["date"])[:10]] = float(r["close"])
    px = np.array([close.get(d, np.nan) for d in dates], dtype=float)
    ret = np.full(len(dates), np.nan)
    ret[1:] = px[1:] / px[:-1] - 1.0
    return ret


def momentum_factor(c, liq, lookback: int = LOOKBACK, skip: int = SKIP) -> np.ndarray:
    """(T,) daily top-minus-bottom decile return of 12-1 month momentum, sorted on the prior session using the as-of universe."""
    c = np.asarray(c, dtype=float)
    T = c.shape[0]
    out = np.full(T, np.nan)
    for t in range(1, T):
        s = t - 1
        if s - lookback < 0:
            continue
        score = c[s - skip] / c[s - lookback] - 1.0
        el = np.asarray(liq[s], dtype=bool) & np.isfinite(score) & np.isfinite(c[t]) & np.isfinite(c[s]) & (c[s] > 0)
        if int(el.sum()) < MIN_NAMES:
            continue
        r = c[t] / c[s] - 1.0
        q90, q10 = np.quantile(score[el], [0.9, 0.1])
        top = el & (score >= q90)
        bot = el & (score <= q10)
        out[t] = float(r[top].mean() - r[bot].mean())
    return out
