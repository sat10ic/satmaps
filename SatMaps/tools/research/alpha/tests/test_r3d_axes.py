"""R3D acceptance tests: small synthetic fixtures, no panel or feed access."""
import numpy as np
import pandas as pd
import pytest

from test_r3c_exits import market, position
from conftest import make_md
from tools.research.alpha import r3d_axes as axes


def weekly_fixture(kind="UP_BASE"):
    # Prior pivot at week 1; three-week 10% base; breakout week 5.
    highs = [98, 100, 96, 95, 97, 110, 112, 108, 106, 107, 108]
    lows = [95, 96, 90, 91, 92, 101, 105, 101, 99, 100, 101]
    close = [97, 98, 94, 93, 95, 109, 110, 105, 103, 104, 105]
    volume = np.ones(11) * 100
    if kind != "UP_BASE":
        highs[6:] = [99, 95, 94, 95, 96]
        lows[6:] = [92, 80, 78, 79, 80]
        close[6:] = [96, 90, 89, 90, 91]
        if kind == "DOWN_BASE_HIGH_SUPPLY":
            volume[7:9] = 300
    bars = [dict(friday=str(d.date()), high=h, low=l, close=c, sessions=5, volume=v)
            for d, h, l, c, v in zip(pd.date_range("2020-01-03", periods=11, freq="W-FRI"), highs, lows, close, volume)]
    return bars


@pytest.mark.parametrize("kind", ["UP_BASE", "DOWN_BASE_REPAIRING", "DOWN_BASE_HIGH_SUPPLY"])
def test_weekly_bases(kind):
    result = axes.detect_weekly_base(weekly_fixture(kind))
    assert result["base_vs_prior_weekly_base"] == kind
    assert result["base_duration_ratio"] == pytest.approx((4 if kind == "UP_BASE" else 5) / 3)
    assert result["prior_base_drop_volume_ratio"] == pytest.approx(7/3 if kind.endswith("HIGH_SUPPLY") else 1)


def test_base_missing_reason_and_depth_duration():
    result = axes.detect_weekly_base(weekly_fixture()[:4])
    assert result["base_vs_prior_weekly_base"] == axes.NC
    assert result["base_vs_prior_weekly_base_reason"]


def test_pivot_cuts_only_completed_windows_before_t():
    close = np.array([99, 101, 99, 99, 99, 102, 99, 99, 99])
    assert axes.failed_pivot_cuts(close, 100, 0, 4) == 0
    assert axes.failed_pivot_cuts(close, 100, 0, 5) == 1
    assert axes.failed_pivot_cuts(close, 100, 0, 8) == 1
    assert axes.failed_pivot_cuts(close, 100, 0, 9) == 2


def test_warning_three_of_six_and_clear():
    frame = pd.DataFrame(dict(MBI_20_ratio=[49, 51, 49, 51], MBI_50_ratio=[59]*4,
                              burst_4_5R_ratio=[99, 101, 401, 101],
                              net_new_20d_highs_lows=[1]*4, pct_above_ema10=[50]*4,
                              up_down_volume_ratio=[1]*4))
    out = axes.warning_axes(frame, [100, 99, 98, 102], [99, 98, 97, 101])
    assert list(out.warning_day_satmaps6) == [True, False, False, False]
    assert list(out.warning_cleared) == [False, False, True, False]
    out = axes.warning_axes(frame.iloc[:2], [100, 101], [99, 101])
    assert out.warning_cleared.iloc[1] is True
    frame.loc[0, "MBI_20_ratio"] = np.nan
    assert axes.warning_axes(frame, [100]*4).warning_day_satmaps6.iloc[0] == axes.NC


@pytest.mark.parametrize("m,fraction", [(1, .5), (2, 1/3), (3, .25)])
def test_ladder_exact_gap_trigger_and_original_stop(m, fraction):
    md = market([(100, 101, 99, 100), (100, 101, 99, 100), (145, 150, 140, 148)])
    pos = position(md, f"SAKATA_LADDER_{m}R")
    pos.advance(1)
    pos.advance(2)
    assert pos.tranches[0]["price"] == 100 + m * 10
    assert pos.tranches[0]["shares"] == round(1000 * fraction)
    assert pos.current_stop == 90


def test_garch_future_changes_and_current_bar_do_not_change_t():
    close = 100 * np.exp(np.cumsum(np.random.default_rng(7).normal(0, .02, 180)))
    out = axes.garch_qml(close)
    altered = close.copy()
    altered[100:] *= np.linspace(2, 10, 80)
    changed = axes.garch_qml(altered)
    pd.testing.assert_frame_equal(out.iloc[:101], changed.iloc[:101])
    pd.testing.assert_frame_equal(out.iloc[:101], axes.garch_qml(close[:101]))
    assert np.isfinite(out.garch_qml_vol.iloc[100])
    assert 1.10 <= out.garch_stop_buffer_mult.iloc[100] <= 1.20


@pytest.mark.parametrize("family,age,locked,ep,expected", [
    ("A5", 250, .49, 5, True), ("A5", 251, .49, 5, False),
    ("A5", 100, .5, 0, False), ("A1", 100, .1, 0, False),
    ("A5", 100, .1, 6, False), ("A5", 100, .1, np.nan, axes.NC)])
def test_ipo_ep(family, age, locked, ep, expected):
    row = dict(family=family, age_true=age, listing_locked_fraction=locked, days_since_ep=ep)
    assert axes.ipo_ep(row)["IPO_EP"] == expected


def test_phase_d_preregistered():
    import json
    from tools.research.alpha.r3c import PREREG
    with open(PREREG, encoding="utf-8") as handle:
        phase = json.load(handle)["phaseD"]
    assert [v["id"] for v in phase["variants"]] == [f"SAKATA_LADDER_{m}R" for m in (1, 2, 3)]
    assert phase["phaseB"]["id"] == "STOP_BUFFER_GARCH"


def synthetic_fixture():
    """135 single-symbol sessions, including a known weekly pair; no disk data."""
    rows = []
    for i, day in enumerate(pd.bdate_range(end="2019-12-27", periods=80)):
        c = 70 + .2*i + .5*np.sin(i)
        rows.append(dict(symbol="X", date=str(day.date()), open=c, high=c+1, low=c-1,
                         close=c, volume=10000000, series="EQ"))
    for b in weekly_fixture():
        for day in pd.bdate_range(end=b["friday"], periods=5):
            rows.append(dict(symbol="X", date=str(day.date()), open=b["close"], high=b["high"],
                             low=b["low"], close=b["close"], volume=10000000, series="EQ"))
    md = make_md(rows)
    p = pd.DataFrame(dict(symbol="X", session=md.dates, _day=np.arange(len(md.dates)),
                          family="A5", age_true=np.arange(len(md.dates)),
                          listing_locked_fraction=.1, days_since_ep=2))
    from tools.research.alpha.r3c import market_axes
    breadth = market_axes(md)
    breadth["nifty500_high"] = np.arange(len(md.dates)) + 1000.
    breadth["nifty500_close"] = breadth["nifty500_high"] - 1
    return p, md, breadth


def test_enrichment_and_all_axes_prefix_stability(monkeypatch):
    from tools.research.alpha import r3c, studies_chop as sc
    monkeypatch.setattr(sc, "_study_etfs", lambda: ())
    p, md, breadth = synthetic_fixture()
    out = r3c.enrich_axes(p, md, breadth)
    for key in axes.AXES:
        assert key in out and key + "_reason" in out
        assert out.loc[out[key] == axes.NC, key + "_reason"].astype(bool).all()
    assert out.base_vs_prior_weekly_base.iloc[-1] == "UP_BASE"
    assert out.garch_qml_dryup.iloc[-1] != axes.NC
    end = 126
    # Mutate all future stock OHLCV and future proxy inputs, compare all earlier axes.
    altered = make_md([dict(symbol="X", date=d, open=200, high=220, low=180, close=210,
                            volume=10000000, series="EQ") for d in md.dates])
    for key in md.S["X"]:
        altered.S["X"][key] = altered.S["X"][key].copy()
        altered.S["X"][key][:end] = md.S["X"][key][:end]
    changed_breadth = breadth.copy()
    for key in r3c.MARKET_AXES + ("nifty500_high", "nifty500_close"):
        changed_breadth.loc[changed_breadth.index[end:], key] = 900
    changed = r3c.enrich_axes(p, altered, changed_breadth)
    keys = [k for axis in axes.AXES for k in (axis, axis + "_reason")]
    pd.testing.assert_frame_equal(out[keys].iloc[:end], changed[keys].iloc[:end])


@pytest.mark.parametrize("window", [50, 70])
def test_garch_variance_target_recursion_independent(window):
    close = 100 * np.exp(np.cumsum(np.random.default_rng(17).normal(0, .025, 75)))
    ret = np.diff(np.log(close))[:window]
    mu, variance = ret.mean(), ret.var()
    fits = []
    for a in (.05, .08, .12, .16):
        for b in (.80, .85, .88, .91):
            if a + b >= .985:
                continue
            h, score = variance, 0.
            for r in ret:
                score += np.log(h) + (r-mu)**2 / h
                h = (1-a-b)*variance + a*(r-mu)**2 + b*h
            fits.append((score, h, a, b))
    _, forecast, a, b = min(fits)
    result = axes.garch_qml(close)
    assert result.garch_qml_vol.iloc[window + 1] == pytest.approx(100*np.sqrt(forecast))
    next_return = np.log(close[window + 1]/close[window])
    next_variance = (1-a-b)*variance + a*(next_return-mu)**2 + b*forecast
    assert result.garch_qml_vol.iloc[window + 2] == pytest.approx(100*np.sqrt(next_variance))


def test_missing_proxy_does_not_fake_warning_clear():
    frame = pd.DataFrame({key: [0, 0] for key in axes.WARNING_INPUTS})
    out = axes.warning_axes(frame)
    assert out.warning_cleared.iloc[1] == axes.NC
    assert out.warning_cleared_reason.iloc[1]


def test_warning_requires_close_above_warning_high():
    frame = pd.DataFrame(dict(MBI_20_ratio=[49, 51, 51], MBI_50_ratio=[59]*3,
                              burst_4_5R_ratio=[99, 101, 101], net_new_20d_highs_lows=[1]*3,
                              pct_above_ema10=[50]*3, up_down_volume_ratio=[1]*3))
    result = axes.warning_axes(frame, [100, 110, 111], [99, 99, 101])
    assert list(result.warning_cleared) == [False, False, True]


def test_index_proxy_uses_only_dated_high_and_close(tmp_path, monkeypatch):
    import json
    monkeypatch.setattr(axes.D, "SAT", str(tmp_path))
    path = tmp_path / "design/data/feeds/index_history.jsonl"
    path.parent.mkdir(parents=True)
    rows = [dict(index="NIFTY 500", date="2020-01-01", as_of="2020-01-01", high=100, close=99),
            dict(index="NIFTY 500", date="2020-01-02", as_of="2020-01-03", high=102, close=101),
            dict(index="NIFTY 500", date="2020-01-03", close=103)]
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    high, close = axes.nifty500_proxy([r["date"] for r in rows])
    np.testing.assert_allclose(high, [100, np.nan, np.nan], equal_nan=True)
    np.testing.assert_allclose(close, [99, np.nan, 103], equal_nan=True)


def test_ipo_ep_a3_evidence_and_prelisting_event():
    row = dict(family="A5", ep_family="A3a", age_true=100, listing_locked_fraction=.1)
    assert axes.ipo_ep(row)["IPO_EP"] is True
    row.update(ep_family="", age_true=1, days_since_ep=2)
    assert axes.ipo_ep(row)["IPO_EP"] is False


def test_down_base_missing_volume_is_not_repair_imputation():
    bars = weekly_fixture("DOWN_BASE_REPAIRING")
    bars[7]["volume"] = np.nan
    result = axes.detect_weekly_base(bars)
    assert result["base_vs_prior_weekly_base"] == axes.NC
    assert result["base_vs_prior_weekly_base_reason"]
    assert result["prior_base_drop_volume_ratio_reason"]


def test_phase_d_signal_wiring_and_axis_export(monkeypatch):
    from tools.research.alpha import studies_chop as sc
    from tools.research.alpha.sim import Signal, StopPlan
    p = pd.DataFrame([dict(symbol="X", session="2020-01-01", garch_stop_buffer_mult=1.18,
                           IPO_EP=True, IPO_EP_reason="EP evidence")])
    monkeypatch.setattr(sc, "signals_for_variant", lambda *args: [Signal("X", "2020-01-01", stop=StopPlan(kind="fixed", level=90))])
    base = [dict(id="A1a", family="A1")]
    for m in (1, 2, 3):
        signals, uncovered = axes.phase_d_signals(p, f"SAKATA_LADDER_{m}R", base)
        assert signals[0].exit.rule == f"SAKATA_LADDER_{m}R" and not uncovered
    for fixed, expected in ((False, 1.18), (True, 1.15)):
        signals, uncovered = axes.phase_d_signals(p, "STOP_BUFFER_GARCH", base, fixed_buffer=fixed)
        assert signals[0].stop.buffer_mult == expected and not uncovered
    p.garch_stop_buffer_mult = axes.NC
    signals, uncovered = axes.phase_d_signals(p, "STOP_BUFFER_GARCH", base)
    assert not signals and uncovered[0]["garch_stop_buffer_mult_reason"]
    rows = [dict(symbol="X", signalSession="2020-01-01")]
    axes.stamp_phase_d_rows(rows, p, "A1")
    assert rows[0]["IPO_EP"] is False
    assert rows[0]["garch_stop_buffer_mult"] == axes.NC


def test_stop_buffer_applied_after_adr_bounds_and_gap_loss_share():
    from tools.research.alpha.sim import resolve_stop
    md = market([(100, 101, 99, 100), (100, 101, 99, 100), (80, 85, 75, 82), (70, 75, 65, 72)])
    pos = position(md, "SAKATA_LADDER_1R")
    pos.sig.stop.buffer_mult = 1.15
    assert resolve_stop(md, pos.sig, 100) == pytest.approx(88.5)
    pos.sig.stop.kind, pos.sig.stop.lookback = "structure", 1
    md.S["X"]["adj_low"] = md.S["X"]["adj_low"].copy()
    md.S["X"]["adj_low"][0] = 80
    # ADR2 at max_adr2 caps the unbuffered risk to 4, then widen by 1.15.
    assert resolve_stop(md, pos.sig, 100) == pytest.approx(95.4)
    pos.advance(2)
    pos.advance(3)
    result = pos.result()
    # 1000 shares, live stop 90, next-open fill 70 => gap loss 20,000.
    assert pos.gap_through_loss == 20000
    assert result["gap_through_loss_share"] == pytest.approx(20000 / -pos.net_pnl)


@pytest.mark.parametrize("m", [1, 2, 3])
def test_ladder_stop_first_and_two_close_runner(m, monkeypatch):
    md = market([(100, 101, 99, 100), (100, 101, 99, 100), (99, 100, 98, 99),
                 (98, 99, 97, 98), (97, 98, 96, 97)])
    pos = position(md, f"SAKATA_LADDER_{m}R")
    monkeypatch.setattr(pos, "_ma", lambda *args: 100)
    pos.advance(2)
    assert pos.deferred_reason is None
    pos.advance(3)
    assert pos.deferred_reason == "ema21"
    pos.advance(4)
    assert pos.done and pos.last_price == 97
    both = market([(100, 101, 99, 100), (100, 150, 89, 140), (82, 85, 80, 83)])
    pos = position(both, f"SAKATA_LADDER_{m}R")
    pos.advance(1)
    assert not pos.tranches and pos.shares == 1000
