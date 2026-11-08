import numpy as np
import pytest

from tools.research.alpha.portfolio import PortfolioConfig, run_portfolio
from tools.research.alpha.sim import EntryPlan, ExitPlan, Signal, StopPlan
from conftest import make_md


def _rows(spec):
    out = []
    for sym, bars in spec.items():
        for d, o, h, l, c in bars:
            out.append(dict(symbol=sym, date=d, open=o, high=h, low=l, close=c, volume=1000000,
                            prev_close=None, series="EQ"))
    return out


def _dates(n=8):
    return [f"2020-01-{i:02d}" for i in range(1, n + 1)]


def _signal(sym, session, entry=100.0, stop=95.0, score=1.0):
    return Signal(sym, session, tier="ge50cr", adr_pct=2.0, entry=EntryPlan(kind="next_open"),
                  stop=StopPlan(kind="fixed", level=stop), exit=ExitPlan(ema_trail=None, max_hold=1), score=score)


def test_deterministic_tie_break():
    ds = _dates(6)
    spec = {"B": [(d, 100, 101, 99, 100) for d in ds], "A": [(d, 100, 101, 99, 100) for d in ds]}
    md = make_md(_rows(spec))
    cfgs = PortfolioConfig(capital=100000, risk_pct=1, max_positions=1, heat_cap_pct=50)
    a = _signal("B", ds[0], score=1.0)
    b = _signal("A", ds[0], score=1.0)
    r1 = run_portfolio(md, [a, b], cfgs)
    r2 = run_portfolio(md, [b, a], cfgs)
    assert r1["trades"] and r2["trades"]
    assert r1["trades"][0]["symbol"] == "A"
    assert r2["trades"][0]["symbol"] == "A"


def test_heat_cap_enforced():
    ds = _dates(6)
    spec = {s: [(d, 100, 101, 99, 100) for d in ds] for s in ("A", "B", "C")}
    md = make_md(_rows(spec))
    cfg = PortfolioConfig(capital=100000, risk_pct=1.0, max_positions=10, heat_cap_pct=1.0)
    sigs = [_signal(s, ds[0]) for s in ("A", "B", "C")]
    out = run_portfolio(md, sigs, cfg)
    assert len(out["trades"]) == 1
    assert out["curve"][1]["openPositions"] <= 1


def test_pyramid_arithmetic():
    ds = _dates(6)
    bars = [
        (ds[0], 100, 101, 99, 100),
        (ds[1], 100, 100.5, 99, 100),
        (ds[2], 105, 106, 100, 105),
        (ds[3], 110, 111, 106, 110),
        (ds[4], 106, 107, 104, 106),
        (ds[5], 106, 106, 105, 105),
    ]
    md = make_md(_rows({"A": bars}))
    cfg = PortfolioConfig(capital=100000, risk_pct=1.0, max_positions=1, heat_cap_pct=8.0,
                          pyramiding=((1.0, 1.0), (2.0, 1.0)))
    sig = Signal("A", ds[0], tier="ge50cr", adr_pct=2.0, entry=EntryPlan(kind="next_open"),
                 stop=StopPlan(kind="fixed", level=95.0), exit=ExitPlan(ema_trail=None), score=1.0)
    out = run_portfolio(md, [sig], cfg)
    t = out["trades"][0]
    assert t["initialShares"] == 200
    assert len(t["pyramids"]) == 2
    assert t["pyramids"][0]["shares"] == 200 and t["pyramids"][1]["shares"] == 200
    assert t["exitReason"] == "stop"
    assert t["exitPrice"] == pytest.approx(105.0)
    gross = 200 * (105 - 100) + 200 * (105 - 105) + 200 * (105 - 110)
    cost = 0.001 * (100 * 200 + 105 * 200 + 110 * 200) + 0.0015 * 105 * 600
    assert t["netPnl"] == pytest.approx(gross - cost, abs=1.0)
    assert t["rMultiple"] == pytest.approx((gross - cost) / 1000, abs=1e-3)
