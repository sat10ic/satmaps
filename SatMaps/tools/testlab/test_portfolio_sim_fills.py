"""B2 / M1 on the book: a day-2 gap through the stop is booked at the open, and each name is costed by its liquidity tier. Synthetic prices only."""
import pytest

from tools.testlab.portfolio_sim import RBar, Signal, simulate


def _path(bars):
    """bars: (date, open_r, high_r, low_r, close_r); open_r None omits the opens (the legacy shape)."""
    return tuple(RBar(d, h, l, c, o) for d, o, h, l, c in bars)


def _signal(path, adtv_rs=1e10):
    return Signal(date="2026-11-02", symbol="AAA", entry=100.0, stop=95.0, exit_rule="hold5", r_path=path, adtv_rs=adtv_rs)


# day 1 holds; day 2 opens at 90 (-2.0R from entry 100 with risk 5), trades down through the 95 stop and closes at 90
GAP = [("2026-11-03", 0.0, 0.2, -0.1, 0.0), ("2026-11-04", -2.0, -1.8, -2.2, -2.0), ("2026-11-05", -2.0, -1.8, -2.2, -2.0),
       ("2026-11-06", -2.0, -1.8, -2.2, -2.0), ("2026-11-09", -2.0, -1.8, -2.2, -2.0)]


def test_a_day_two_gap_through_the_stop_is_booked_at_the_open_in_the_book():
    trades = simulate([_signal(_path(GAP))])["trades"]
    assert len(trades) == 1 and trades[0]["exit"] == "stop"
    # gross -2.0R at the 90 open plus the ge50cr costs (0.10% buy, 0.15% sell): -2.0 - (0.001 * 100 + 0.0015 * 90) / 5 = -2.047R
    assert trades[0]["net_r"] == pytest.approx(-2.047, abs=1e-3)


def test_without_opens_the_stop_still_fills_at_the_stop_level_as_the_legacy_path_did():
    legacy = tuple((d, None, h, l, c) for d, _o, h, l, c in GAP)
    trades = simulate([_signal(_path(legacy))])["trades"]
    assert trades[0]["net_r"] == pytest.approx(-1.0485, abs=1e-3)   # -1.0R at the 95 stop + costs (0.10% / 0.15% on 100 / 95): the caller must supply opens to get the gap


def test_a_thin_name_is_costed_at_the_lt10cr_tier_in_the_book():
    path = _path(GAP)
    big = simulate([_signal(path, adtv_rs=1e10)])["trades"][0]["net_r"]
    thin = simulate([_signal(path, adtv_rs=2e7)])["trades"][0]["net_r"]     # Rs 2 Cr: the lt10cr tier
    assert big - thin == pytest.approx((0.0025 * 100 + 0.0025 * 90) / 5, abs=2e-3)   # the extra buy / sell cost in R


# ---- B2 remainder: the JSON entry point (main) must carry open_r, or a day-2 gap through the stop is booked at the stop.
def test_json_rows_with_an_open_price_book_the_day_two_gap_at_the_open(tmp_path):
    import json
    from tools.testlab.portfolio_sim import _signals_from_json
    rows = [dict(date="2026-11-02", symbol="AAA", entry=100.0, stop=95.0, exit_rule="hold5", adtv_rs=1e10,
                 r_path=[[d, h, l, c, o] for d, o, h, l, c in GAP])]
    f = tmp_path / "signals.json"
    f.write_text(json.dumps(rows), encoding="utf-8")
    trades = simulate(_signals_from_json(f))["trades"]
    assert trades[0]["net_r"] == pytest.approx(-2.047, abs=1e-3)   # same as the in-memory path, not the -1.0485 stop fill


def test_json_rows_without_an_open_price_keep_the_legacy_stop_fill(tmp_path):
    import json
    from tools.testlab.portfolio_sim import _signals_from_json
    rows = [dict(date="2026-11-02", symbol="AAA", entry=100.0, stop=95.0, exit_rule="hold5", adtv_rs=1e10,
                 r_path=[[d, h, l, c] for d, _o, h, l, c in GAP])]
    f = tmp_path / "signals.json"
    f.write_text(json.dumps(rows), encoding="utf-8")
    assert simulate(_signals_from_json(f))["trades"][0]["net_r"] == pytest.approx(-1.0485, abs=1e-3)


def test_a_path_with_the_open_on_only_some_bars_is_refused():
    mixed = (RBar("2026-11-03", 0.2, -0.1, 0.0, 0.0), RBar("2026-11-04", -1.8, -2.2, -2.0, None))
    with pytest.raises(ValueError, match="open_r is set on some bars"):
        simulate([Signal(date="2026-11-02", symbol="AAA", entry=100.0, stop=95.0, exit_rule="hold5", r_path=mixed, adtv_rs=1e10)])
