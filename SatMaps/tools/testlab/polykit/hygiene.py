"""Data hygiene checks (design/…/polykit smoke prints these in every report).

1. Delisted symbols in the panel: names with bars in the window that have no bar in the last `gap` sessions of the window.
2. Corporate-action signature: sessions where PREV_CLOSE differs from the prior close by more than 5 percent (an unadjusted
   ex-date). If PREV_CLOSE equals the prior close on those sessions, the store prices are unadjusted there.
3. Known bonus case: UNVERIFIED unless a dated bonus event inside the window is in the repo feeds. back_adjust() is unit-tested
   on a synthetic 1:1 bonus; it is not verified against a real NSE event here.
"""
from __future__ import annotations

import numpy as np

RATIO_BINS = [(0.0, 0.3), (0.3, 0.45), (0.45, 0.55), (0.55, 0.7), (0.7, 0.95), (0.95, 1.05), (1.05, 99.0)]


def delisted_report(P: dict, gap: int = 10) -> dict:
    c = np.asarray(P["c"], dtype=float)
    T, N = c.shape
    fin = np.isfinite(c)
    has = fin.any(axis=0)
    last = np.where(has, T - 1 - np.argmax(fin[::-1], axis=0), -1)
    gone = has & (last < T - 1 - gap)
    names = [str(P["syms"][j]) for j in np.flatnonzero(gone)]
    return dict(names_with_bars_in_window=int(has.sum()), delisted_or_suspended_before_window_end=int(gone.sum()),
                sample=names[:12],
                note=("bars present in bhav_store for these names; a name with no store rows is absent from the panel and uncounted")
                )


def prev_close_check(P: dict, tol: float = 0.001) -> dict:
    """Measured, not asserted. For every stock-session with a finite PREV_CLOSE and a finite close on the previous panel row
    (the previous session the stock traded), count rows where PREV_CLOSE differs from that close by more than `tol`.
    Also reports the mismatches split by size, so ex-date-like jumps (over 5 percent) are visible separately."""
    c = np.asarray(P["c"], dtype=float)
    prev = np.asarray(P["prev"], dtype=float)
    pc = np.vstack([np.full((1, c.shape[1]), np.nan), c[:-1]])
    ok = np.isfinite(prev) & np.isfinite(pc) & (pc > 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        rel = np.where(ok, prev / np.where(pc > 0, pc, np.nan) - 1.0, np.nan)
    mism = ok & (np.abs(rel) > tol)
    big = ok & (np.abs(rel) > 0.05)
    small = mism & ~big
    pairs = int(ok.sum())
    n_m = int(mism.sum())
    bins = {}
    for lo, hi in RATIO_BINS:
        bins[f"[{lo},{hi})"] = int((big & (rel + 1.0 >= lo) & (rel + 1.0 < hi)).sum())
    return dict(pairs_checked=pairs, mismatches_over_tol=n_m, mismatch_rate=(n_m / pairs) if pairs else None, tol=tol,
                small_mismatches=int(small.sum()), jumps_over_5pct=int(big.sum()),
                jump_ratio_histogram=bins,
                note="pairs are consecutive panel rows per stock (a stock's previous traded session); a row with no previous "
                     "close is not counted. The rate is measured on this panel only.")


def unadjusted_jump_report(P: dict) -> dict:
    chk = prev_close_check(P)
    return dict(prev_close_check=chk,
                claim="UNVERIFIED reading: the store is treated as unadjusted only where the jump ratios match a bonus or split signature; "
                      "the measured histogram above is the evidence")


def back_adjust(prices, ex_idx: int, factor: float) -> np.ndarray:
    """Multiplies every price before an ex-date (index ex_idx) by `factor` (a 1:1 bonus has factor 0.5)."""
    p = np.asarray(prices, dtype=float).copy()
    p[:ex_idx] = p[:ex_idx] * factor
    return p


def known_bonus_case(window_events=None) -> dict:
    if window_events:
        return dict(status="CHECKED", events=window_events)
    return dict(status="UNVERIFIED",
                reason="no dated bonus event inside 2023-11-01..2025-10-31 in design/data/feeds; the one bonus row in the repo "
                       "(AXITA, 2025-12-30) lies in the locked year and was not used; back_adjust is verified on synthetic data only")
