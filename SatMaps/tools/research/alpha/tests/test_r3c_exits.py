"""R3c uses synthetic bars only: never load the research panel."""
import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from conftest import make_md
from tools.research.alpha import data as D
from tools.research.alpha.sim import EntryPlan, ExitPlan, Position, Signal, StopPlan, R3C_EXIT_RULES


def market(prices, split=False):
    rows = []
    for i, (o, h, l, c) in enumerate(prices):
        rows.append(dict(symbol="X", date=str(dt.date(2020, 1, 1) + dt.timedelta(days=i)),
                         open=o, high=h, low=l, close=c, volume=100000, series="EQ"))
    md = make_md(rows)
    if split:
        # A 1:5 split after entry: adjusted chain stays identical up to a constant.
        rec = md.S["X"]
        for key in ("open", "high", "low", "close"):
            rec[key] = rec[key].copy()
            rec[key][3:] /= 5
            rec["adj_" + key] = rec["adj_" + key] / 5
    return md


def position(md, rule, regime="CHOPPY", stop=90):
    sig = Signal("X", md.dates[0], regime=regime, adr_pct=2, tier="ge50cr",
                 entry=EntryPlan(), stop=StopPlan(kind="fixed", level=stop), exit=ExitPlan(rule=rule))
    scale = md.bar("X", 1)["close"] / md.bar("X", 1)["adj_close"]
    pos = Position(md, sig, dict(day=1, date=md.dates[1], price=100, scale=scale), stop)
    pos.open(1000)
    return pos


@pytest.mark.parametrize("rule", R3C_EXIT_RULES)
def test_stop_first_then_next_open_for_every_rule(rule):
    md = market([(100, 101, 99, 100), (100, 150, 89, 140), (82, 85, 80, 83)])
    p = position(md, rule)
    p.advance(1)
    assert p.shares == 1000 and not p.tranches
    assert p.deferred_reason == "stop"
    p.advance(2)
    assert p.done and p.last_price == 82
    assert p.exit_reason == "stop_open"
    assert p.cash_in == pytest.approx(82000 * (1 - .0015))


def test_chop_trims_exact_levels_even_on_gap():
    md = market([(100, 101, 99, 100), (100, 101, 99, 100), (125, 140, 120, 135)])
    p = position(md, R3C_EXIT_RULES[0])
    p.advance(1)
    p.advance(2)
    assert p.tranches[0]["price"] == 110  # +1R, never the gap open
    assert p.tranches[0]["shares"] == 333
    assert p.tranches[1]["price"] == pytest.approx(md.ema_at("X", 2, 21) * 1.04)
    assert p.current_stop == 100


@pytest.mark.parametrize("rule", R3C_EXIT_RULES[1:3])
@pytest.mark.parametrize("regime,threshold", [("CHOPPY", 115), ("EXPANDING", 125)])
def test_luk_breakeven_and_35r_trim(rule, regime, threshold):
    md = market([(100, 101, 99, 100), (100, 101, 99, 100), (105, threshold-.1, 101, 105),
                 (105, threshold, 101, 105), (140, 145, 130, 135)])
    p = position(md, rule, regime)
    p.advance(2)
    assert p.current_stop == 90
    p.advance(3)
    assert p.current_stop == 100
    p.advance(4)
    assert p.tranches[0]["price"] == 135 and p.tranches[0]["shares"] == 150


@pytest.mark.parametrize("rule", R3C_EXIT_RULES[1:3])
def test_luk_extension_books_below_any_r_floor(rule, monkeypatch):
    md = market([(100, 101, 99, 100), (100, 110, 99, 108), (108, 111, 107, 110)])
    p = position(md, rule)
    old = p._ma
    monkeypatch.setattr(p, "_ma", lambda day, name: 90 if name == "ema5" else old(day, name))
    p.advance(2)
    assert p.tranches[0]["price"] == 108  # 1.20*90 = 0.8R, never floor at 3R


@pytest.mark.parametrize("rule", R3C_EXIT_RULES)
def test_ma_signal_fills_next_open(rule, monkeypatch):
    md = market([(100, 101, 99, 100), (100, 101, 99, 100), (99, 100, 98, 99),
                 (99, 100, 97, 97.5), (96, 98, 95, 97)])
    p = position(md, rule, stop=80)
    p.respected_ma = "ema21"
    monkeypatch.setattr(p, "_ma", lambda day, name: 100 if name != "ema5" else 99)
    p.advance(2)
    if rule == R3C_EXIT_RULES[0]:
        assert p.deferred_reason == "ema10"
        p.advance(3)
        assert p.last_price == 99 and p.done
    else:
        assert p.deferred_reason is None
        p.advance(3)
        assert p.deferred_reason is not None
        p.advance(4)
        assert p.last_price == 96 and p.done


def test_r81_requires_second_close_below_prior_low(monkeypatch):
    md = market([(100, 101, 99, 100), (100, 101, 99, 100), (99, 100, 95, 98),
                 (98, 99, 94, 97), (96, 97, 90, 93)])
    p = position(md, R3C_EXIT_RULES[2], stop=80)
    p.respected_ma = "ema21"
    monkeypatch.setattr(p, "_ma", lambda day, name: 100)
    p.advance(2); p.advance(3)
    assert p.deferred_reason is None
    p.advance(4)
    assert p.deferred_reason == "ema21"


def test_manas_climax_then_ema5_and_confirmed_swing(monkeypatch):
    md = market([(100, 101, 99, 100), (100, 101, 99, 100), (120, 127, 115, 126),
                 (125, 127, 120, 124), (123, 125, 119, 122)])
    p = position(md, R3C_EXIT_RULES[3], stop=80)
    monkeypatch.setattr(p, "_ma", lambda day, name: 100 if name == "sma20" else 125)
    p.advance(2)
    assert p.pending_trim == (600, "manas_climax") and p.shares == 1000
    assert p.active_ma == "ema5"
    p.advance(3)
    assert p.tranches[0]["price"] == 125 and p.shares == 400


def test_manas_swing_ratchet_live_following_confirmation(monkeypatch):
    md = market([(100, 101, 99, 100), (100, 110, 98, 105), (105, 110, 95, 106),
                 (106, 111, 99, 108), (108, 110, 94, 100)])
    p = position(md, R3C_EXIT_RULES[3], stop=80)
    monkeypatch.setattr(p, "_ma", lambda day, name: 90)
    p.advance(3)
    assert p.current_stop == pytest.approx(95 * .998)
    p.advance(4)
    assert p.deferred_reason == "stop"


def test_sakata_squat_and_4r_keep_original_stop():
    md = market([(100, 101, 99, 100), (100, 105, 95, 96), (98, 104, 96, 103),
                 (142, 145, 130, 140)])
    p = position(md, R3C_EXIT_RULES[4])
    p.advance(1)
    assert p.shares == 1000
    p.advance(2)
    assert p.tranches[0]["shares"] == 500 and p.tranches[0]["price"] == 98
    p.advance(3)
    assert p.tranches[1]["shares"] == 250 and p.tranches[1]["price"] == 140
    assert p.current_stop == 90


@pytest.mark.parametrize("rule", R3C_EXIT_RULES)
def test_split_keeps_all_exit_prices_and_costs_on_one_scale(rule):
    bars = [(100, 101, 99, 100), (100, 101, 99, 100), (110, 145, 105, 140),
            (130, 135, 120, 125), (115, 120, 100, 110), (85, 90, 80, 86)]
    results = []
    for split in (False, True):
        md = market(bars, split=split)
        p = position(md, rule)
        for i in range(1, len(bars)):
            p.advance(i)
        results.append(p)
    assert results[0].cash_in == pytest.approx(results[1].cash_in)
    assert results[0].current_stop == pytest.approx(results[1].current_stop)


def test_sma20_ema5_asof_prefix():
    md = market([(100+i, 102+i, 99+i, 101+i) for i in range(35)])
    prefix = market([(100+i, 102+i, 99+i, 101+i) for i in range(25)])
    for key in ("sma20", "ema5"):
        assert md.bar("X", 24)[key] == prefix.bar("X", 24)[key]
    assert md.bar("X", 24)["sma20"] == pytest.approx(np.mean(np.arange(106, 126)))


def test_r3c_stock_axes_are_asof_and_missing_is_explicit():
    from tools.research.alpha.r3c import stock_axes
    md = market([(100+i*.01, 101+i*.01, 99+i*.01, 100+i*.01) for i in range(300)])
    full = stock_axes(md.S["X"])
    prefix = stock_axes({k: v[:280] for k, v in md.S["X"].items()})
    pd.testing.assert_frame_equal(full.iloc[:280], prefix)
    assert full.iloc[279].pct_closes_above_20ema_250d == 100
    assert full.iloc[279].count_10pct_thrust_days_250d == 0
    assert full.iloc[279].failed_pivot_cuts_in_base == "NOT-COVERED"
    assert full.iloc[279].tightness_duration_bin == "20+"


def test_prereg_grid_and_cli_are_isolated(monkeypatch):
    from tools.research.alpha import studies_chop as sc, r3c
    variants = r3c.load_variants()
    assert len(variants) <= 12
    assert {v.get("exit") for v in variants} >= set(R3C_EXIT_RULES)
    assert all(v["hypothesis"] for v in variants)
    calls = []
    monkeypatch.setattr(r3c, "run_year", lambda y: calls.append(y))
    monkeypatch.setattr(sc, "run", lambda **kwargs: pytest.fail("R3 must not run"))
    assert sc.main(["--r3c", "--year", "2022"]) == 0
    assert calls == [2022]
    with pytest.raises(SystemExit):
        sc.main(["--r3c"])
