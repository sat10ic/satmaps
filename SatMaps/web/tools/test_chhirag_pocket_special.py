"""Third pass: chhirag pocket_volume. A MUHURAT bar with a huge down-day volume must not block the pocket-volume screen; the
result must equal the same series without that bar. Synthetic data only."""
import os
import sys

import pandas as pd

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)

import special_sessions as SS  # noqa: E402
from teachers.chhirag import pocket_volume  # noqa: E402


def test_pocket_volume_special_down_day_is_skipped():
    base_dates = [str(d.date()) for d in pd.bdate_range("2026-09-01", periods=12)]
    mu_dates = base_dates[:5] + ["2026-11-08"] + base_dates[5:]
    c_base = [100.0 + i for i in range(12)]
    c_base[8] = c_base[7] - 2.0  # a normal down day with volume 1000
    v_base = [100.0] * 12
    v_base[8] = 1000.0
    v_base[-1] = 1500.0  # today: above the largest down-day volume
    assert pocket_volume(c_base, v_base) is True

    # MUHURAT row inserted at index 5: a down bar (close below the prior close) with a huge volume
    c_mu = c_base[:5] + [c_base[4] - 1.0] + c_base[5:]
    v_mu = v_base[:5] + [5000.0] + v_base[5:]
    flags = SS.special_flags(mu_dates)
    assert bool(flags[5]) and not bool(flags[6])

    # control: without the mask the special down day dominates the window and the screen fails
    assert pocket_volume(c_mu, v_mu) is False
    # with the mask the result equals the series without the special bar
    assert pocket_volume(c_mu, v_mu, special=flags) is True
