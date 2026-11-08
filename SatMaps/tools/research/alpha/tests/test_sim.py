import numpy as np
import pytest

from tools.research.alpha.sim import EntryPlan, ExitPlan, Signal, StopPlan, simulate_trade
from conftest import make_md


def _row(sym, d, o, h, l, c, v=100000, prev=None, series="EQ"):
    return dict(symbol=sym, date=d, open=o, high=h, low=l, close=c, volume=v, prev_close=prev, series=series)


def test_gap_through_stop_fills_at_open():
    rows = [
        _row("X", "2020-01-01", 99, 101, 99, 100),
        _row("X", "2020-01-02", 101, 102, 100.5, 101.5),
        _row("X", "2020-01-03", 90, 92, 88, 89),
    ]
    md = make_md(rows)
    sig = Signal("X", "2020-01-01", tier="ge50cr", adr_pct=2.0,
                 entry=EntryPlan(kind="buy_stop", trigger=100.5),
                 stop=StopPlan(kind="fixed", level=95.0),
                 exit=ExitPlan(ema_trail=None))
    out = simulate_trade(md, sig)
    assert out["filled"]
    assert out["entryPrice"] == pytest.approx(101.0)
    assert out["exitReason"] == "stop"
    assert out["exitDate"] == "2020-01-03"
    assert out["rMultiple"] == pytest.approx((90 - 101) / 6 - (0.001 * 101 + 0.0015 * 90) / 6, abs=1e-4)


def test_partial_plus_percent_trail():
    rows = [
        _row("X", "2020-01-01", 99, 101, 99, 100),
        _row("X", "2020-01-02", 100, 101, 99, 100),
        _row("X", "2020-01-03", 101, 116, 106, 112),
        _row("X", "2020-01-04", 118, 120, 105, 118),
    ]
    md = make_md(rows)
    sig = Signal("X", "2020-01-01", tier="ge50cr", adr_pct=2.0,
                 entry=EntryPlan(kind="next_open"),
                 stop=StopPlan(kind="fixed", level=95.0),
                 exit=ExitPlan(ema_trail=None, partial=(1 / 3, 3.0), trail_from_high_pct=10.0))
    out = simulate_trade(md, sig)
    assert out["filled"]
    assert out["entryPrice"] == pytest.approx(100.0)
    assert out["exitReason"] == "trail_pct"
    q1, q2 = 333, 667
    pnl = (115 * q1 - 0.0015 * 115 * q1) + (108 * q2 - 0.0015 * 108 * q2) - (100 * 1000 + 0.001 * 100 * 1000)
    assert out["netPnl"] == pytest.approx(pnl, abs=1.0)
    assert out["rMultiple"] == pytest.approx(pnl / 5000, abs=1e-3)


def test_upper_circuit_locked_entry_refused():
    rows = [
        _row("X", "2020-01-01", 99, 101, 99, 100),
        _row("X", "2020-01-02", 110, 110, 110, 110, prev=100),
    ]
    md = make_md(rows)
    sig = Signal("X", "2020-01-01", tier="ge50cr", adr_pct=2.0,
                 entry=EntryPlan(kind="buy_stop", trigger=105.0),
                 stop=StopPlan(kind="fixed", level=95.0),
                 exit=ExitPlan(ema_trail=None))
    out = simulate_trade(md, sig)
    assert not out["filled"]
    assert out["reason"] == "entry not filled"


def test_ema_trail_exit_at_close():
    rows = [_row("X", "2020-01-01", 99, 101, 99, 100)]
    for k in range(1, 26):
        px = 100 + k
        rows.append(_row("X", f"2020-02-{k:02d}", px, px + 1, px - 1, px))
    rows.append(_row("X", "2020-02-26", 120, 121, 109, 110))
    md = make_md(rows)
    sig = Signal("X", "2020-01-01", tier="ge50cr", adr_pct=2.0,
                 entry=EntryPlan(kind="next_open"),
                 stop=StopPlan(kind="fixed", level=90.0),
                 exit=ExitPlan(ema_trail=21))
    out = simulate_trade(md, sig)
    assert out["filled"]
    assert out["exitReason"] == "ema21"
    assert out["exitDate"] == "2020-02-26"
    assert out["exitPrice"] == pytest.approx(110.0)


def test_signal_basis_rebases_after_future_split():
    import pandas as pd
    from tools.research.alpha import data as D
    rows = []
    for d, o, h, l, c, prev in (("2020-01-01", 99, 100, 98, 100, 100), ("2020-01-02", 101, 102, 100, 101, 100)):
        rows.append(dict(symbol="X", date=d, series="EQ", open=o, high=h, low=l, close=c, prev_close=prev,
                         volume=100000, delivery_pct=40.0, turnover_cr=100.0,
                         adj_open=o * 0.5, adj_high=h * 0.5, adj_low=l * 0.5, adj_close=c * 0.5, adj_volume=200000))
    md = D.MarketData.from_frame(pd.DataFrame(rows))
    sig = Signal("X", "2020-01-01", tier="ge50cr", adr_pct=2.0,
                 entry=EntryPlan(kind="buy_stop", trigger=100.5),
                 stop=StopPlan(kind="fixed", level=95.0, max_adr=None),
                 exit=ExitPlan(ema_trail=None))
    out = simulate_trade(md, sig)
    assert out["filled"]
    assert out["entryPrice"] == pytest.approx(101.0)


def test_breakeven_after_2r():
    rows = [
        _row("X", "2020-01-01", 99, 101, 99, 100),
        _row("X", "2020-01-02", 100, 105, 99, 104),
        _row("X", "2020-01-03", 104, 111, 104, 108),
        _row("X", "2020-01-04", 106, 106, 99, 100),
    ]
    md = make_md(rows)
    sig = Signal("X", "2020-01-01", tier="ge50cr", adr_pct=2.0,
                 entry=EntryPlan(kind="next_open"),
                 stop=StopPlan(kind="fixed", level=95.0),
                 exit=ExitPlan(ema_trail=None, breakeven_after_r=2.0))
    out = simulate_trade(md, sig)
    assert out["filled"]
    assert out["exitReason"] == "stop"
    assert out["exitPrice"] == pytest.approx(100.0)
    assert out["rMultiple"] == pytest.approx(-(0.001 * 100 + 0.0015 * 100) / 5, abs=1e-4)
