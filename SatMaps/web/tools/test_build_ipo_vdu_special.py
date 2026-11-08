"""Third pass: footprint.vdu_chhirag_at through build_ipo._VduBars (the IPO classify path). A MUHURAT bar inside the last-10
supply window (a huge poor-close bar) must not block the Chhirag VDU; the volume fields must equal the series without it.
Price fields (ATR, close-in-range) keep the day, so they are not compared. Synthetic data only."""
import os
import sys

import pandas as pd

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)

import build_ipo as BI  # noqa: E402
import footprint as FP  # noqa: E402

N = 70
AT = 62  # inside the last-10 supply window of the final bar
SPECIAL = "2026-11-08"


def _bars():
    o, h, l, c, v = [], [], [], [], []
    for i in range(N):
        cc = 100.0 + 0.05 * i
        o.append(cc - 0.05)
        h.append(cc + 0.5 if i < 65 else cc + 0.15)
        l.append(cc - 0.5 if i < 65 else cc - 0.15)
        c.append(cc + 0.4 if i < 65 else cc + 0.1)  # tight, close near the high
        v.append(1000.0 if i < 65 else 500.0)  # tight sessions are dry
    dates = [str(d.date()) for d in pd.bdate_range("2026-06-01", periods=N)]
    return o, h, l, c, v, dates


def _with_special(o, h, l, c, v, dates):
    """Insert a MUHURAT row at AT: same price band as the bar it displaces, huge volume, poor close (bottom of the range)."""
    hh, ll = h[AT], l[AT]
    o2 = o[:AT] + [o[AT]] + o[AT:]
    h2 = h[:AT] + [hh] + h[AT:]
    l2 = l[:AT] + [ll] + l[AT:]
    c2 = c[:AT] + [ll + 0.1 * (hh - ll)] + c[AT:]
    v2 = v[:AT] + [20000.0] + v[AT:]
    d2 = dates[:AT] + [SPECIAL] + dates[AT:]
    return o2, h2, l2, c2, v2, d2


def test_vdu_chhirag_special_bar_in_supply_window_is_skipped():
    o, h, l, c, v, dates = _bars()
    base = FP.vdu_chhirag_at(BI._VduBars(o, h, l, c, v, dates=dates), N - 1)
    assert base is not None and base["fired"] is True

    o2, h2, l2, c2, v2, d2 = _with_special(o, h, l, c, v, dates)
    t2 = N  # index of the last bar in the augmented series
    # control: without dates the special bar is an ordinary supply bar and blocks the VDU
    unmasked = FP.vdu_chhirag_at(BI._VduBars(o2, h2, l2, c2, v2), t2)
    assert unmasked is not None and unmasked["supplyBars10"] >= 1 and unmasked["fired"] is False
    # masked: volume fields equal the base series (price fields keep the day and are not compared here)
    masked = FP.vdu_chhirag_at(BI._VduBars(o2, h2, l2, c2, v2, dates=d2), t2)
    assert masked is not None
    assert masked["supplyBars10"] == base["supplyBars10"] == 0
    assert masked["dryVsMedian50"] == base["dryVsMedian50"]
    assert masked["fired"] == base["fired"] is True
