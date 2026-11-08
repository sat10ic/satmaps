"""Special-session volume mask: the MUHURAT row must leave 20-session volume normals and the following z-scores
unchanged, while close-based (price) windows keep the day. Synthetic frames only."""
import importlib
import os
import sys

import numpy as np
import pandas as pd
import pytest

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(TOOLS))
sys.path.insert(0, TOOLS)

import special_sessions as SS  # noqa: E402
import footprint as FP  # noqa: E402

CAL = [{"date": "2026-11-07", "volume_excluded": False},
       {"date": "2026-11-08", "volume_excluded": True}]


def _base_volumes(n=40):
    return [100.0 + (i % 7) * 3.0 for i in range(n)]


def _with_muhurat(base, at=25, vol=99999.0):
    ser = base[:at] + [vol] + base[at:]
    sp = [False] * at + [True] + [False] * (len(base) - at)
    return ser, sp


def test_array_form_matches_single_date_form():
    assert SS.volume_excluded(["2026-11-07", "2026-11-08", None], entries=CAL) == [False, True, False]
    assert SS.volume_excluded("2026-11-08", entries=CAL) is True
    assert SS.volume_excluded("2026-11-07", entries=CAL) is False


def test_masked_zscore_after_muhurat_equals_base_series():
    base = _base_volumes()
    ser, sp = _with_muhurat(base)
    assert FP.masked_zscore(ser, sp, 25) is None  # the special bar has no volume z
    for i in range(26, 40):  # following sessions: window spans the special bar
        assert FP.masked_zscore(ser, sp, i + 1) == pytest.approx(FP.zscore(base, i), abs=1e-12)


def test_masked_zscore_without_special_bar_is_plain_zscore():
    base = _base_volumes()
    sp = [False] * len(base)
    for i in range(20, 40):
        assert FP.masked_zscore(base, sp, i) == pytest.approx(FP.zscore(base, i), abs=1e-12)


def test_panel_vol_roll_skips_special_and_price_keeps_day():
    sys.path.insert(0, ROOT)
    P = importlib.import_module("tools.research.alpha.panel")
    base = _base_volumes()
    ser, sp = _with_muhurat(base)
    s_base = pd.Series(base, dtype="float64")
    s_mu = pd.Series(ser, dtype="float64")
    none_sp = np.zeros(len(base), dtype=bool)
    sp_arr = np.asarray(sp, dtype=bool)

    v50_base = P._vol_roll(s_base, none_sp, 50, 40, "mean")
    v50_mu = P._vol_roll(s_mu, sp_arr, 50, 40, "mean")
    assert pd.isna(v50_mu.iloc[25])
    # every normal session after the special one: 50-session (and 20-session) normals identical to the base series
    for i in range(26, 40):
        assert v50_mu.iloc[i + 1] == pytest.approx(v50_base.iloc[i], rel=0, abs=1e-12) or (
            pd.isna(v50_mu.iloc[i + 1]) and pd.isna(v50_base.iloc[i]))
    v20_base = P._vol_roll(s_base, none_sp, 20, 15, "mean")
    v20_mu = P._vol_roll(s_mu, sp_arr, 20, 15, "mean")
    for i in range(26, 40):
        assert v20_mu.iloc[i + 1] == pytest.approx(v20_base.iloc[i], abs=1e-12)

    # turnover median with ffill: the special row carries the last normal value, so tiers do not break
    t_mu = P._vol_roll(s_mu, sp_arr, 20, 15, "median", ffill=True)
    t_base = P._vol_roll(s_base, none_sp, 20, 15, "median")
    assert t_mu.iloc[25] == pytest.approx(t_base.iloc[24], abs=1e-12)

    # price (close) windows keep the special day: the 20-bar close mean changes once the day is in the window
    c_mu = s_mu.rolling(20, min_periods=20).mean()
    c_base = s_base.rolling(20, min_periods=20).mean()
    assert c_mu.iloc[25] != pytest.approx(c_base.iloc[24], abs=1e-6)
    assert np.isfinite(c_mu.iloc[25])


def test_special_mask_helper_returns_bool_array():
    P = importlib.import_module("tools.research.alpha.panel")
    arr = P._special_mask(["2026-11-07", "2026-11-08"])
    assert arr.dtype == bool and arr.shape == (2,)
    assert arr[0] == False  # noqa: E712  (calendar says normal)
