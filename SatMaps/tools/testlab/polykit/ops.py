"""Causal rolling helpers. Every output at row t depends on rows <= t only (pandas rolling / ewm, trailing windows)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def _df(a) -> pd.DataFrame:
    return pd.DataFrame(np.asarray(a, dtype=float))


def shift(a, k: int = 1) -> np.ndarray:
    """Value k rows earlier; the first k rows are NaN."""
    a = np.asarray(a, dtype=float)
    out = np.full(a.shape, np.nan)
    if k > 0:
        out[k:] = a[:-k]
    elif k == 0:
        out[:] = a
    else:
        raise ValueError("forward shifts are forbidden in polykit (look-ahead)")
    return out


def roll_min(a, w: int, minp: int | None = None) -> np.ndarray:
    return _df(a).rolling(w, min_periods=minp or w).min().to_numpy()


def roll_max(a, w: int, minp: int | None = None) -> np.ndarray:
    return _df(a).rolling(w, min_periods=minp or w).max().to_numpy()


def roll_mean(a, w: int, minp: int | None = None) -> np.ndarray:
    return _df(a).rolling(w, min_periods=minp or w).mean().to_numpy()


def roll_med(a, w: int, minp: int | None = None) -> np.ndarray:
    return _df(a).rolling(w, min_periods=minp or w).median().to_numpy()


def ema(a, span: int) -> np.ndarray:
    return _df(a).ewm(span=span, adjust=False, min_periods=span).mean().to_numpy()
