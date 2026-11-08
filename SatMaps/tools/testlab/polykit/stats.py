"""Shared statistics for polykit: clustered bootstrap CIs, N_eff from win/loss autocorrelation, BH-FDR, Newey-West OLS."""
from __future__ import annotations

import numpy as np

BOOT = 2000
SEED = 20261101


def cluster_boot(x, g, B: int = BOOT, seed: int = SEED):
    """Mean of x with a one-way cluster bootstrap over groups g.
    Returns (mean, lo95, hi95, p_two_sided) or None when x is empty. lo/hi/p are None with fewer than 3 clusters."""
    x = np.asarray(x, dtype=float)
    g = np.asarray(g)
    if x.size == 0:
        return None
    mean = float(x.mean())
    u, gi = np.unique(g, return_inverse=True)
    nd = len(u)
    if nd < 3:
        return (mean, None, None, None)
    S = np.bincount(gi, weights=x, minlength=nd)
    C = np.bincount(gi, minlength=nd).astype(float)
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, nd, size=(B, nd))
    m = S[pick].sum(axis=1) / C[pick].sum(axis=1)
    lo, hi = np.percentile(m, [2.5, 97.5])
    le = float((m <= 0).mean())
    ge = float((m >= 0).mean())
    p = min(1.0, 2.0 * min(le, ge))
    return (mean, float(lo), float(hi), float(p))


def two_way(x, g_date, g_stock, B: int = BOOT, seed: int = SEED):
    """Date-clustered and stock-clustered bootstraps; the WIDER interval and the LARGER p are reported."""
    x = np.asarray(x, dtype=float)
    a = cluster_boot(x, g_date, B, seed)
    b = cluster_boot(x, g_stock, B, seed + 7)
    if a is None:
        return None
    if a[1] is None or b is None or b[1] is None:
        return (a[0], None, None, None)
    return (a[0], min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def n_eff(outcomes) -> float:
    """Effective sample size of an outcome sequence in time order (wins 1, losses 0 or a signed value).

    N_eff = N / (1 + 2 * sum_{k=1..L} (1 - k/(L+1)) * rho_k), Bartlett weights, L = floor(N^(1/3)), rho_k the sample
    autocorrelation of the mean-centred sequence. Clipped to [1, N]. A constant sequence has no autocorrelation
    estimate and returns 1.0 (conservative: no evidence of independent outcomes).
    Hand check: [1, 1, -1, -1] gives rho_1 = 0.25, L = 1, N_eff = 4 / 1.25 = 3.2."""
    x = np.asarray(outcomes, dtype=float)
    N = x.size
    if N < 3:
        return float(N)
    x = x - x.mean()
    den = float((x * x).sum())
    if den <= 0.0:
        return 1.0
    L = max(1, int(np.floor(N ** (1.0 / 3.0))))
    s = 0.0
    for k in range(1, min(L, N - 1) + 1):
        rho = float((x[:-k] * x[k:]).sum() / den)
        s += (1.0 - k / (L + 1.0)) * rho
    val = N / (1.0 + 2.0 * s)
    return float(min(N, max(1.0, val)))


def bh_q(p) -> list:
    """Benjamini-Hochberg q-values, same length and order as p. Empty in, empty out."""
    p = np.asarray(p, dtype=float)
    m = p.size
    if m == 0:
        return []
    order = np.argsort(p, kind="stable")
    ranked = p[order] * m / np.arange(1, m + 1)
    q = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty(m)
    out[order] = np.minimum(q, 1.0)
    return out.tolist()


def ols_nw(y, X, lags: int = 5) -> dict:
    """OLS with Newey-West (Bartlett kernel) standard errors. y and X must be finite; X includes the constant column."""
    y = np.asarray(y, dtype=float)
    X = np.asarray(X, dtype=float)
    n = X.shape[0]
    XtX_inv = np.linalg.pinv(X.T @ X)
    b = XtX_inv @ X.T @ y
    e = y - X @ b
    Xe = X * e[:, None]
    S = Xe.T @ Xe
    for lag in range(1, lags + 1):
        if lag >= n:
            break
        w = 1.0 - lag / (lags + 1.0)
        G = Xe[lag:].T @ Xe[:-lag]
        S += w * (G + G.T)
    V = XtX_inv @ S @ XtX_inv
    se = np.sqrt(np.clip(np.diag(V), 0.0, None))
    with np.errstate(divide="ignore", invalid="ignore"):
        t = b / se
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1.0 - float(e @ e) / ss_tot if ss_tot > 0 else float("nan")
    return dict(coef=b.tolist(), se=se.tolist(), t=t.tolist(), r2=r2, n=int(n))
