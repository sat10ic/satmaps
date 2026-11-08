"""Bars: VWAP, opening range, hour windows, session calendar, resampling, CSV round trip. Synthetic bars only."""
from datetime import date

import pytest

from intraday import bars as B
from intraday.synth import flat_day, mk

D = date(2026, 7, 31)          # before the 2026-08-03 closing-auction switch
D_CAS = date(2026, 8, 3)       # first CAS session


def test_vwap_is_typical_price_weighted_by_volume():
    day = [mk(D, "09:15", 10, 10, 8, 9, 100), mk(D, "09:20", 10, 12, 10, 11, 300)]
    vw = B.vwap_series(day)
    assert vw[0] == pytest.approx(9.0)                 # tp = (10+8+9)/3 = 9
    assert vw[1] == pytest.approx((9 * 100 + 11 * 300) / 400)   # 10.5


def test_vwap_none_while_volume_is_zero_and_respects_anchor():
    day = [mk(D, "09:15", 10, 10, 10, 10, 0), mk(D, "09:20", 10, 10, 10, 10, 50), mk(D, "09:25", 12, 12, 12, 12, 50)]
    assert B.vwap_series(day)[0] is None
    assert B.vwap_series(day)[1] == pytest.approx(10.0)
    anchored = B.vwap_series(day, anchor_index=2)
    assert anchored[0] is None and anchored[1] is None and anchored[2] == pytest.approx(12.0)


def test_vwap_restarts_each_session():
    d2 = date(2026, 8, 4)
    day1 = [mk(D, "09:15", 100, 100, 100, 100, 100)]
    day2 = [mk(d2, "09:15", 50, 50, 50, 50, 100)]
    assert B.vwap_series(day1)[0] == pytest.approx(100.0)
    assert B.vwap_series(day2)[0] == pytest.approx(50.0)     # no carry-over from day 1


def test_opening_range_5_15_30_use_their_own_windows():
    day = []
    for m in range(B.hm("09:15"), B.hm("09:45")):
        high = 100 + m % 60                  # 09:15 -> 15, rising to 09:44 -> 44
        day.append(B.Bar(B.epoch(D, m), 100, high, 99, 100, 10))
    hi5, lo5 = B.opening_range(day, 5)
    hi15, _ = B.opening_range(day, 15)
    hi30, _ = B.opening_range(day, 30)
    assert hi5 == 100 + 19                   # bars 09:15..09:19 only
    assert hi15 == 100 + 29
    assert hi30 == 100 + 44
    assert lo5 == 99
    assert B.opening_range([], 5) is None


def test_hour_windows_and_mis_exit_boundary():
    day = [mk(D, t, 100, 100, 100, 100) for t in ("14:29", "14:30", "15:09", "15:10", "15:29")]
    assert [b.minute for b in B.final_hour_mis(day)] == [B.hm("14:30"), B.hm("15:09")]
    assert [b.minute for b in B.last_hour(day)] == [B.hm("14:30"), B.hm("15:09"), B.hm("15:10"), B.hm("15:29")]
    first = [mk(D, t, 100, 100, 100, 100) for t in ("09:14", "09:15", "10:14", "10:15")]
    assert [b.minute for b in B.first_hour(B.session_bars(first))] == [B.hm("09:15"), B.hm("10:14")]


def test_session_bars_drop_pre_open_and_post_close():
    day = [mk(D, t, 1, 1, 1, 1) for t in ("09:00", "09:15", "15:29", "15:30")]
    assert [b.minute for b in B.session_bars(day)] == [B.hm("09:15"), B.hm("15:29")]


def test_continuous_stops_at_1515_for_fno_names_after_switch(monkeypatch):
    monkeypatch.setattr(B.auction, "_FNO", frozenset({"RELIANCE"}))
    cas_day = flat_day(D_CAS, "09:15", "15:25", step=5)  # bars up to 15:25
    cont = B.continuous("RELIANCE", cas_day)
    assert cont[-1].minute == B.hm("15:10")               # 15:15 bar is auction time, dropped
    assert all(b.minute < B.CAS_CONT_END_M for b in cont)


def test_continuous_keeps_1520_for_fno_name_before_switch_and_for_cash_names(monkeypatch):
    monkeypatch.setattr(B.auction, "_FNO", frozenset({"RELIANCE"}))
    pre = flat_day(D, "15:15", "15:25", step=5)
    assert B.continuous("RELIANCE", pre)[-1].minute == B.hm("15:25")
    cash = flat_day(D_CAS, "15:15", "15:25", step=5)
    assert B.continuous("CASHSTOCK", cash)[-1].minute == B.hm("15:25")


def test_resample_75_from_5m_anchored_at_0915():
    five = flat_day(D, "09:15", "15:25", step=5, vol=1.0)   # 75 five-minute bars
    out = B.resample(five, 75)
    assert [b.minute for b in out] == [B.hm("09:15"), B.hm("10:30"), B.hm("11:45"), B.hm("13:00"), B.hm("14:15")]
    assert all(b.volume == 15 for b in out)
    assert out[-1].close == five[-1].close


def test_resample_high_low_open_close_from_members():
    day = [mk(D, "09:15", 10, 12, 9, 11, 1), mk(D, "09:20", 11, 15, 10, 14, 1), mk(D, "09:25", 14, 14, 8, 9, 1)]
    out = B.resample(day, 15)
    assert len(out) == 1
    assert (out[0].open, out[0].high, out[0].low, out[0].close, out[0].volume) == (10, 15, 8, 9, 3)


def test_csv_round_trip_and_load_dedupes_and_sorts(tmp_path):
    bars_a = [mk(D, "09:20", 1, 2, 0.5, 1.5, 10), mk(D, "09:15", 1, 1, 1, 1, 5)]
    path = B.month_path("5m", "reliance", 2026, 7, tmp_path)
    B.write_csv(path, bars_a)
    B.write_csv(B.month_path("5m", "RELIANCE", 2026, 7, tmp_path), bars_a + [bars_a[0]])  # same file, duplicate row
    loaded = B.load("5m", "RELIANCE", date(2026, 7, 1), date(2026, 7, 31), tmp_path)
    assert [b.minute for b in loaded] == [B.hm("09:15"), B.hm("09:20")]
    assert loaded[1].close == 1.5 and not path.with_name(path.name + ".tmp").exists()


def test_load_respects_date_window(tmp_path):
    B.write_csv(B.month_path("5m", "X", 2026, 7, tmp_path), [mk(D, "09:15", 1, 1, 1, 1), mk(date(2026, 7, 2), "09:15", 1, 1, 1, 1)])
    got = B.load("5m", "X", D, D, tmp_path)
    assert [b.day for b in got] == [D]


def test_months_span_year_boundary():
    assert B.months(date(2026, 11, 30), date(2027, 1, 2)) == [(2026, 11), (2026, 12), (2027, 1)]
