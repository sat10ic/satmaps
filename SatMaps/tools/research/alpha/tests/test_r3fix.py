"""R3-fix regression tests: one price scale per trade, anomaly routing, symbol keys."""
import numpy as np
import pandas as pd
import pytest

from tools.research.alpha import data as D
from tools.research.alpha.sim import EntryPlan, ExitPlan, Signal, StopPlan, simulate_trade
from tools.research.alpha.studies_chop import (
    MAX_ABS_R, _trade_path_hit, _variant_metrics, simulate_signals,
)
from conftest import make_md


def _row(sym, d, o, h, l, c, v=100000, prev=None):
    return dict(symbol=sym, date=d, open=o, high=h, low=l, close=c, volume=v, prev_close=prev, series="EQ")


def _split_frame():
    """Six bars; a genuine 1:5 split on 2020-01-03. Pre-event adjusted = raw * 0.2."""
    raw = [
        ("2020-01-01", 99.0, 101.0, 98.0, 100.0),
        ("2020-01-02", 101.0, 106.0, 100.0, 105.0),
        ("2020-01-03", 21.0, 22.0, 20.8, 21.6),
        ("2020-01-06", 21.4, 21.6, 20.2, 20.4),
        ("2020-01-07", 20.4, 20.6, 20.0, 20.2),
    ]
    rows = []
    prev = None
    for d, o, h, l, c in raw:
        pre = d < "2020-01-03"
        f = 0.2 if pre else 1.0
        rows.append(dict(symbol="X", date=d, series="EQ", open=o, high=h, low=l, close=c,
                         prev_close=prev, volume=100000, delivery_pct=40.0,
                         turnover_cr=100.0, adj_open=o * f, adj_high=h * f, adj_low=l * f,
                         adj_close=c * f, adj_volume=100000 / f))
        prev = c
    return pd.DataFrame(rows)


def _signal(sig="2020-01-01", entry_kind="next_open", trigger=None, stop=95.0, tier="ge50cr"):
    return Signal("X", sig, tier=tier, adr_pct=2.0,
                  entry=EntryPlan(kind=entry_kind, trigger=trigger),
                  stop=StopPlan(kind="fixed", level=stop, max_adr=None),
                  exit=ExitPlan(ema_trail=5))


def test_split_inside_window_equals_no_split():
    rows = [
        _row("X", "2020-01-01", 99, 101, 98, 100),
        _row("X", "2020-01-02", 101, 106, 100, 105),
        _row("X", "2020-01-03", 105, 110, 104, 108),
        _row("X", "2020-01-06", 107, 108, 101, 102),
        _row("X", "2020-01-07", 102, 103, 100, 101),
    ]
    no_split = simulate_trade(make_md(rows), _signal())
    split = simulate_trade(D.MarketData.from_frame(_split_frame()), _signal(sig="2020-01-01"))
    assert no_split["filled"] and split["filled"], (no_split, split)
    assert split["entryPrice"] == pytest.approx(no_split["entryPrice"], abs=1e-9)
    assert split["exitPrice"] == pytest.approx(no_split["exitPrice"], abs=1e-9)
    assert split["exitReason"] == no_split["exitReason"]
    assert split["rMultiple"] == pytest.approx(no_split["rMultiple"], abs=1e-6)


def test_path_hit_uses_one_scale_across_split():
    no_split = make_md([
        _row("X", "2020-01-01", 99, 101, 98, 100),
        _row("X", "2020-01-02", 101, 106, 100, 105),
        _row("X", "2020-01-03", 105, 110, 104, 108),
        _row("X", "2020-01-06", 107, 108, 101, 102),
    ])
    split = D.MarketData.from_frame(_split_frame())
    sig_n = _signal()
    sig_s = _signal(sig="2020-01-01")
    d1 = no_split.day["2020-01-02"]
    d2 = split.day["2020-01-02"]
    assert _trade_path_hit(no_split, sig_n, d1, 101.0, 95.0) == 1
    assert _trade_path_hit(split, sig_s, d2, 101.0, 95.0) == 1


def _pinned_rows(n=7):
    return [_row("PIN", f"2020-01-{i + 1:02d}", 1000.0, 1000.01, 999.99, 999.99, v=1000)
            for i in range(n)]


def test_identical_r_fingerprint_is_excluded_before_fill():
    md = make_md(_pinned_rows())
    sigs = []
    for i in range(5):
        s = Signal("PIN", f"2020-01-{i + 1:02d}", tier="lt10cr", adr_pct=0.00215,
                   entry=EntryPlan(kind="next_open", max_delay=1),
                   stop=StopPlan(kind="structure", lookback=3, max_adr=None, min_adr=0.5),
                   exit=ExitPlan(ema_trail=10))
        s._family, s._variant = "A1", "A1d"
        sigs.append(s)
    rows, keep = simulate_signals(md, sigs, ca={})
    assert all(not r["filled"] for r in rows)
    assert all(r["universeExcluded"] == "adr20_lt_0.5" for r in rows)
    assert not any(keep), "pinned instruments must not reach the statistics"
    assert _variant_metrics([r for r, k in zip(rows, keep) if k])["n"] == 0


def test_best5_symbols_are_not_null():
    md = make_md(_pinned_rows())
    sigs = []
    for i in range(5):
        s = Signal("PIN", f"2020-01-{i + 1:02d}", tier="lt10cr", adr_pct=0.00215,
                   entry=EntryPlan(kind="next_open", max_delay=1),
                   stop=StopPlan(kind="structure", lookback=3, max_adr=None, min_adr=0.5),
                   exit=ExitPlan(ema_trail=10))
        s._family, s._variant = "A1", "A1d"
        sigs.append(s)
    rows = [simulate_trade(md, s) for s in sigs]
    m = _variant_metrics(rows)
    assert m["best5"] and m["worst5"]
    assert all(r.get("symbol") == "PIN" for r in m["best5"] + m["worst5"])


@pytest.mark.parametrize("kind", ["next_open", "buy_stop", "limit", "close_signal"])
def test_flat_entry_bar_is_unfillable_without_large_move(kind):
    md = make_md([_row("X", "2020-01-01", 100, 101, 99, 100),
                  _row("X", "2020-01-02", 100, 100, 100, 100)])
    sig = _signal(sig="2020-01-02" if kind == "close_signal" else "2020-01-01",
                  entry_kind=kind, trigger=100)
    sig.entry.allow_signal_close = True
    assert not simulate_trade(md, sig)["filled"]


def test_exact_session_price_band_limit_blocks_entry(monkeypatch):
    from tools.research.alpha import sim
    md = make_md([_row("X", "2020-01-01", 100, 101, 99, 100),
                  _row("X", "2020-01-02", 101, 102, 100, 102)])
    monkeypatch.setattr(sim, "_price_band_limits", lambda: {
        ("X", "2020-01-02"): {"upper_limit": 102}})
    assert not simulate_trade(md, _signal())["filled"]


def test_flagged_action_inside_window_excludes_trade():
    from tools.research.alpha.studies_chop import _mark_anomaly, _is_clean
    md = make_md([_row("X", f"2020-01-{i:02d}", 100, 102, 99, 101) for i in range(1, 11)])
    row = {"filled": True, "entryPrice": 100, "initialStop": 95, "rMultiple": 1.0}
    _mark_anomaly(md, {"X": [5]}, row, "X", 0, 9)
    assert row["caExcluded"] and not _is_clean(row)


def test_unflagged_extreme_r_is_anomaly():
    from tools.research.alpha.studies_chop import _mark_anomaly, _is_clean
    md = make_md([_row("X", "2020-01-01", 100, 102, 99, 101)])
    row = {"filled": True, "entryPrice": 100, "initialStop": 95, "rMultiple": 61.0}
    assert _mark_anomaly(md, {}, row, "X", 0, 0)
    assert "|R|=" in row["anomalyReason"] and not _is_clean(row)


@pytest.mark.parametrize("reason", ["etf", "listing_mostly_locked"])
def test_untradeable_universe_excluded(monkeypatch, reason):
    from tools.research.alpha import studies_chop as sc
    md = make_md([_row("X", "2020-01-01", 100, 102, 99, 101),
                  _row("X", "2020-01-02", 101, 103, 100, 102)])
    monkeypatch.setattr(sc, "_study_etfs", lambda: {"X"} if reason == "etf" else set())
    sig = _signal()
    if reason == "listing_mostly_locked":
        sig._listing_locked_fraction = 0.51
    rows, keep = sc.simulate_signals(md, [sig], {})
    assert rows[0]["universeExcluded"] == reason and keep == [False]
