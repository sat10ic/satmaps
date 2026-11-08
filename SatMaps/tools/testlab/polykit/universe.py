"""Liquid universe as of each session. Coordinator rule (2026-11-01): built from trailing turnover only, never from the whole panel.

Row t uses rows <= t only:
  m20_t, m60_t   trailing 20- and 60-session median daily turnover (Rs lakh; Rs 5 Cr = 500 lakh) must both clear the floor
  close_t        finite and >= Rs 20 (price floor)
  CA guard       no |PREV_CLOSE_s / CLOSE_{s-1} - 1| > 5% jump in the trailing 130 sessions (unadjusted corporate action)
  ETF            static exclusion list (membership is not time-varying in the feed)
The older study helpers (study_candidates.prefilter_columns, etf_flags, build_context universe masks) are NOT reused:
they compute the universe from the whole panel.
"""
from __future__ import annotations

import numpy as np

from .ops import roll_max, roll_med, shift

MIN_MED_LAKH = 500.0   # Rs 5 Cr median daily turnover, bhav TURNOVER_LACS unit
MIN_CLOSE = 20.0
SHORT = 20
LONG = 60
CA_JUMP = 0.05
CA_GUARD = 130


def liquid_universe(turn, close, prev, etf=None):
    """(ok, m20): ok is a (T, N) bool liquid-universe mask, m20 the trailing 20-session median turnover (lakh).

    turn, close, prev: (T, N) float64, NaN where a stock has no bar that session. etf: optional (N,) bool, True = ETF."""
    turn = np.asarray(turn, dtype=float)
    close = np.asarray(close, dtype=float)
    prev = np.asarray(prev, dtype=float)
    m20 = roll_med(turn, SHORT, 15)
    m60 = roll_med(turn, LONG, 40)
    pc = shift(close, 1)
    both = np.isfinite(prev) & np.isfinite(pc) & (pc > 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        jump = np.where(both, np.abs(prev / np.where(pc > 0, pc, np.nan) - 1.0) > CA_JUMP, False)
    ca = roll_max(jump.astype(float), CA_GUARD, 1) > 0.5
    ok = (np.isfinite(close) & (m20 >= MIN_MED_LAKH) & (m60 >= MIN_MED_LAKH) & (close >= MIN_CLOSE) & ~ca)
    if etf is not None:
        ok &= ~np.asarray(etf, dtype=bool)[None, :]
    return ok, m20
