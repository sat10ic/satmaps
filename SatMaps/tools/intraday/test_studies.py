"""Studies: cost stack, fills, stop-first, each signal, controls, verdict labels, pre-registration. Synthetic bars only."""
import json
import random
from datetime import date

import pytest

from intraday import bars as B
from intraday import studies as S
from intraday.synth import flat_day, mk

D = date(2026, 7, 31)
PREV = date(2026, 7, 30)


def P(**kw):
    """Parameter dict with zero slippage so fills are exact, unless a test overrides it."""
    base = {"notional": 100000.0, "slip_bps": 0.0, "brokerage_pct": 0.0003, "brokerage_cap": 20.0,
            "target_r": 2.0, "or_minutes": 5, "topn": 10, "or_min_bps": 20.0, "gap_bps": 100.0,
            "anchor_index": 0, "min_time_m": B.hm("10:00"), "vol_ratio": 1.0}
    base.update(kw)
    return base


# ---- costs ---------------------------------------------------------------

def test_cost_stack_matches_catalogue_two_routes():
    # Route 1, by hand (catalogue 1.3, Rs 1 lakh each way): STT 25 + stamp 3 + txn 6.14 + SEBI 0.20 + brokerage 40
    # + GST 18% on (40 + 6.14 + 0.20) = 8.34  ->  82.68, which is 8.27 bps of the buy notional.
    by_hand = 25 + 3 + 6.14 + 0.20 + 40 + 0.18 * (40 + 6.14 + 0.20)
    assert S.intraday_cost(100, 100, 1000, 0.0003, 20.0) == pytest.approx(by_hand, abs=0.01)
    assert by_hand == pytest.approx(82.68, abs=0.01)
    assert S.intraday_cost(100, 100, 1000, 0.0003, 20.0) / 1e5 * 1e4 == pytest.approx(8.27, abs=0.02)
    # Route 2: statutory only (no brokerage): 35.48 = 3.548 bps
    assert S.intraday_cost(100, 100, 1000, 0.0, 0.0) == pytest.approx(35.48, abs=0.01)


def test_brokerage_caps_at_20_per_order():
    small = S.intraday_cost(100, 100, 10, 0.0003, 20.0)   # Rs 1000 each way: 0.03% = 0.30 per side, under the cap
    big = S.intraday_cost(100, 100, 1000, 0.0003, 20.0)   # Rs 1 lakh each way: 0.03% = 30 per side, capped to 20
    # Uncapped branch: (0.30 + 0.30) brokerage plus 18% GST = 0.708 on top of the statutory stack.
    assert small - S.intraday_cost(100, 100, 10, 0.0, 0.0) == pytest.approx(0.708, abs=0.001)
    # Capped brokerage: Rs 20 + Rs 20 plus 18% GST = 47.20 on top of the 35.48 statutory stack.
    assert big - S.intraday_cost(100, 100, 1000, 0.0, 0.0) == pytest.approx(47.2, abs=0.01)


# ---- fills and walk ------------------------------------------------------

def _entry_bar(price=100.0):
    return mk(D, "10:00", price, price, price, price)


def test_stop_first_when_stop_and_target_hit_on_same_bar():
    day = [_entry_bar(), mk(D, "10:05", 100, 103, 98, 100)]     # high 103 >= target 102, low 98 <= stop 99
    xi, px, reason = S.walk_long(day, 0, stop=99.0, target=102.0, slip_bps=0)
    assert reason == "STOP" and px == pytest.approx(99.0) and xi == 1


def test_target_fill_at_target_when_open_is_below_it():
    day = [_entry_bar(), mk(D, "10:05", 100, 103, 99.5, 102)]
    xi, px, reason = S.walk_long(day, 0, stop=99.0, target=102.0, slip_bps=0)
    assert reason == "TARGET" and px == pytest.approx(102.0)


def test_gap_through_stop_fills_at_open():
    day = [_entry_bar(), mk(D, "10:05", 97, 97.5, 96.5, 97)]
    _, px, reason = S.walk_long(day, 0, stop=99.0, target=105.0, slip_bps=0)
    assert reason == "STOP" and px == pytest.approx(97.0)


def test_time_exit_at_first_bar_from_1510():
    day = B.session_bars(flat_day(D, "09:15", "15:25", step=5, price=100.0))
    entry_i = next(i for i, b in enumerate(day) if b.minute == B.hm("10:00"))
    xi, px, reason = S.walk_long(day, entry_i, stop=90.0, target=110.0, slip_bps=0)
    assert reason == "TIME" and day[xi].minute == B.hm("15:10") and px == pytest.approx(100.0)


def test_entry_is_next_bar_open_plus_slippage():
    day = [mk(D, "10:00", 100, 100, 100, 100), mk(D, "10:05", 100.5, 101, 100, 100.5, 100), mk(D, "10:10", 100, 100, 99, 99, 100)]
    t = S.make_trade("x", "v", "AAA", day, 1, stop=99.0, p=P(slip_bps=5.0))
    assert t is not None and t.entry_px == pytest.approx(100.5 * 1.0005, abs=1e-4) and t.entry_ts == day[1].ts


def test_half_range_slippage_applies_only_to_first5_entries_and_last15_exits():
    first = mk(D, "09:15", 100, 102, 100, 101)                  # range 2, open 100
    late = mk(D, "15:20", 100, 101, 99, 100)                    # range 2, open 100
    mid = mk(D, "11:00", 100, 101, 99, 100)
    assert S.slip_frac(first, "entry", 5.0) == pytest.approx(0.0005 + 0.5 * 2 / 100)
    assert S.slip_frac(mid, "entry", 5.0) == pytest.approx(0.0005)
    assert S.slip_frac(late, "exit", 5.0) == pytest.approx(0.0005 + 0.5 * 2 / 100)
    assert S.slip_frac(mid, "exit", 5.0) == pytest.approx(0.0005)


def test_vwap_loss_exits_at_next_open():
    day = [mk(D, "09:50", 100, 100, 100, 100), _entry_bar(101.0), mk(D, "10:05", 101, 101, 98.9, 99.0),
           mk(D, "10:10", 98.5, 98.6, 98.4, 98.5)]
    vw = [100.0] * len(day)
    xi, px, reason = S.walk_long(day, 1, stop=95.0, target=115.0, slip_bps=0, vwap=vw)
    assert reason == "VWAP_LOSS" and xi == 3 and px == pytest.approx(98.5)


def test_no_trade_when_entry_at_or_after_mis_exit_or_stop_above_entry():
    late = [mk(D, "15:10", 100, 100, 100, 100)]
    assert S.make_trade("x", "v", "AAA", late, 0, stop=99.0, p=P()) is None
    day = [_entry_bar(100.0), mk(D, "10:05", 100, 100, 100, 100)]
    assert S.make_trade("x", "v", "AAA", day, 0, stop=100.5, p=P()) is None


# ---- ORB -----------------------------------------------------------------

def _orb_day():
    return [mk(D, "09:15", 100, 101, 99, 100),
            mk(D, "09:20", 100.5, 100.8, 100.2, 100.6),
            mk(D, "09:25", 100.6, 102.5, 100.5, 102),
            mk(D, "09:30", 102.0, 102.5, 101.8, 102.5, 100.0)] + flat_day(D, "09:35", "15:25", step=5, price=102.5, vol=100.0)


def test_orb_breakout_entry_stop_and_time_exit():
    uni = {"AAA": {D: _orb_day()}}
    rv = {D: {"AAA": 3.0}}
    trades = S.study_orb(uni, rv, "v", P())
    assert len(trades) == 1
    t = trades[0]
    assert t.entry_px == pytest.approx(102.0)            # next bar (09:30) open after the 09:25 close above 101
    assert t.risk_ps == pytest.approx(3.0)                # stop = opening-range low 99
    assert t.reason == "TIME" and t.exit_px == pytest.approx(102.5)
    assert t.qty == 980 and t.gross == pytest.approx(980 * 0.5)
    assert t.net < t.gross and t.net_r < t.gross_r


def test_orb_skips_narrow_opening_range():
    narrow = [mk(D, "09:15", 100, 100.05, 100, 100.02), mk(D, "09:25", 100, 100.5, 100, 100.4)] + \
             flat_day(D, "09:30", "15:25", step=5, price=100.4)
    assert S.study_orb({"AAA": {D: narrow}}, {D: {"AAA": 3.0}}, "v", P()) == []


def test_orb_takes_only_top_n_by_rvol():
    uni = {"AAA": {D: _orb_day()}, "BBB": {D: _orb_day()}}
    trades = S.study_orb(uni, {D: {"AAA": 5.0, "BBB": 1.0}}, "v", P(topn=1))
    assert [t.symbol for t in trades] == ["AAA"]


# ---- gap -----------------------------------------------------------------

def _gap_up_day(open_px):
    return [mk(D, "09:15", open_px, open_px + 0.5, open_px - 0.2, open_px + 0.2),
            mk(D, "09:20", open_px + 0.2, open_px + 0.4, open_px + 0.1, open_px + 0.3),
            mk(D, "09:25", open_px + 0.4, open_px + 1.5, open_px + 0.3, open_px + 1.0)] + \
           flat_day(D, "09:30", "15:25", step=5, price=open_px + 1.0)


def test_gap_go_fires_on_high_rvol_gap_up_and_enters_after_first5_high_break():
    prev = flat_day(PREV, "09:15", "15:25", step=5, price=100.0)
    uni = {"AAA": {PREV: prev, D: _gap_up_day(102.0)}}
    rv = {D: {"AAA": 5.0, "BBB": 1.0}}
    trades = S.study_gap(uni, rv, "gap_go", "v", P(topn=1))
    assert len(trades) == 1
    t = trades[0]
    assert t.study == "gap_go"
    assert t.entry_px == pytest.approx(103.0)            # 09:25 closed at 103 > first-5m high 102.5, entry at 09:30 open
    assert t.risk_ps == pytest.approx(103.0 - 101.8)     # stop = first-5m low 101.8


def test_gap_go_needs_top_rvol():
    prev = flat_day(PREV, "09:15", "15:25", step=5, price=100.0)
    uni = {"AAA": {PREV: prev, D: _gap_up_day(102.0)}, "BBB": {PREV: prev, D: flat_day(D, "09:15", "15:25", step=5, price=100.0)}}
    assert S.study_gap(uni, {D: {"AAA": 1.0, "BBB": 5.0}}, "gap_go", "v", P(topn=1)) == []


def test_gap_fade_is_long_only_mirror_on_gap_down_with_low_rvol():
    prev = flat_day(PREV, "09:15", "15:25", step=5, price=100.0)
    day = [mk(D, "09:15", 97.5, 98.0, 97.0, 97.6), mk(D, "09:20", 97.6, 97.9, 97.2, 97.7),
           mk(D, "09:25", 97.7, 100.8, 97.6, 100.5)] + flat_day(D, "09:30", "15:25", step=5, price=101.0)
    uni = {"AAA": {PREV: prev, D: day}, "BBB": {PREV: prev, D: flat_day(D, "09:15", "15:25", step=5, price=100.0)}}
    rv = {D: {"AAA": 0.5, "BBB": 2.0}}                   # median 1.25: AAA is low RVOL
    trades = S.study_gap(uni, rv, "gap_fade", "v", P())
    aaa = [t for t in trades if t.symbol == "AAA"]
    assert len(aaa) == 1 and aaa[0].study == "gap_fade"
    assert aaa[0].entry_px == pytest.approx(101.0)          # 09:25 closed at 100.5 > prior close; entry at 09:30 open 101.0
    assert aaa[0].risk_ps == pytest.approx(101.0 - 97.0)    # stop = lowest low since the open, 97.0
    assert all(t.qty > 0 for t in trades)


# ---- reclaim -------------------------------------------------------------

def _reclaim_day():
    bars = [mk(D, f"{h:02d}:{m:02d}", 100, 100, 100, 100, 100) for h, m in
            [(9, 15), (9, 20), (9, 25), (9, 30), (9, 35), (9, 40), (9, 45), (9, 50), (9, 55)]]
    bars += [mk(D, "10:00", 99, 99, 99, 99, 100),        # loses VWAP (~99.9)
             mk(D, "10:05", 99, 99, 98.5, 98.8, 100),    # pullback low 98.5
             mk(D, "10:10", 99, 101.5, 99, 101, 200),    # closes back above VWAP on 2x volume
             mk(D, "10:15", 101, 101, 101, 101, 100)]    # entry bar
    bars += flat_day(D, "10:20", "15:25", step=5, price=101.0, vol=100.0)
    return bars


def test_reclaim_after_loss_on_volume_enters_next_open_with_pullback_stop():
    t = S.study_reclaim({"AAA": {D: _reclaim_day()}}, "v", P())
    assert len(t) == 1
    assert t[0].entry_px == pytest.approx(101.0)
    assert t[0].risk_ps == pytest.approx(101.0 - 98.5)
    assert t[0].reason == "TIME"


def test_reclaim_without_a_prior_loss_does_nothing():
    bars = flat_day(D, "09:15", "09:55", step=5, price=100.0, vol=100.0) + \
           [mk(D, "10:00", 100, 101, 100, 101, 300)] + flat_day(D, "10:05", "15:25", step=5, price=101.0)
    assert S.study_reclaim({"AAA": {D: bars}}, "v", P()) == []


# ---- final hour ----------------------------------------------------------

def _final_hour_day():
    bars = flat_day(D, "09:15", "14:25", step=5, price=100.0, vol=100.0)
    bars += [mk(D, "14:30", 100.5, 101.0, 100.4, 100.8, 300), mk(D, "14:35", 100.8, 101.2, 100.7, 101.0, 300),
             mk(D, "14:40", 101.0, 101.3, 101.0, 101.2, 300), mk(D, "14:45", 101.2, 101.5, 101.0, 101.3, 300),
             mk(D, "14:50", 101.3, 101.3, 101.3, 101.3, 100)]
    bars += flat_day(D, "14:55", "15:25", step=5, price=101.3, vol=100.0)
    return bars


def test_final_hour_accumulation_fires_and_stops_at_window_low():
    t = S.study_final_hour({"AAA": {D: _final_hour_day()}}, "v", P())
    assert len(t) == 1 and t[0].study == "final_hour"
    assert t[0].entry_px == pytest.approx(101.3)
    assert t[0].risk_ps == pytest.approx(101.3 - 100.4)


def test_final_hour_needs_volume_pace():
    assert S.study_final_hour({"AAA": {D: _final_hour_day()}}, "v", P(vol_ratio=5.0)) == []


# ---- controls and statistics ---------------------------------------------

def test_control_draws_are_deterministic_for_a_seed():
    uni = {"AAA": {D: _orb_day()}}
    trades = S.study_orb(uni, {D: {"AAA": 3.0}}, "v", P())
    a = S.control_means(trades, uni, random.Random(7), P(n_draws=5))
    b = S.control_means(trades, uni, random.Random(7), P(n_draws=5))
    assert a == b and a[0] is not None


def _trade(net_r):
    return S.Trade(study="x", variant="v", symbol="A", day="2026-09-01", entry_ts=0, entry_px=100.0, exit_ts=0,
                   exit_px=100.0, reason="TIME", target_r=2.0, risk_ps=1.0, qty=1, gross=net_r, cost=0.0, net=net_r,
                   gross_r=net_r, net_r=net_r, bars_held=1)


def _stats(nets, controls, min_trades=100):
    trades = [_trade(x) for x in nets]
    return S.stats_block(trades, controls, 0.05, random.Random(1),
                         {"bootstrap": 400, "min_trades": min_trades}, years=1.0)


def test_verdict_profitable_after_costs():
    nets = [1.0 + 0.3 * ((i % 7) - 3) / 3 for i in range(200)]
    assert _stats(nets, [0.0] * 200)["verdict"] == "PROFITABLE AFTER COSTS"


def test_verdict_lift_only_when_it_beats_control_but_loses_money():
    nets = [-0.5 + 0.2 * ((i % 5) - 2) / 2 for i in range(200)]
    assert _stats(nets, [-1.0] * 200)["verdict"] == "LIFT ONLY"


def test_verdict_no_edge_for_zero_mean_noise_and_for_underpowered():
    nets = [1.0 if i % 2 else -1.0 for i in range(200)]
    assert _stats(nets, [0.0] * 200)["verdict"] == "NO EDGE SEEN"
    small = _stats([1.0] * 10, [0.0] * 10, min_trades=100)
    assert small["verdict"] == "NO EDGE SEEN" and "underpowered" in small["reason"]


def test_regime_labels_split_at_the_two_catalogue_dates():
    assert S.regime_of(date(2026, 8, 2)) == "pre_2026-08-03"
    assert S.regime_of(date(2026, 8, 3)) == "cas_2026-08-03_to_2026-09-06"
    assert S.regime_of(date(2026, 9, 7)) == "post_2026-09-07"


def test_grid_expansion_counts_variants():
    variants = S.expand_grid({"orb": {"or_minutes": [5, 15]}, "reclaim": {}})
    assert len([v for v in variants if v[0] == "orb"]) == 2
    assert len([v for v in variants if v[0] == "reclaim"]) == 1


# ---- pre-registration ----------------------------------------------------

def test_spec_must_be_registered_and_name_known_studies(tmp_path):
    no_date = tmp_path / "a.json"
    no_date.write_text(json.dumps({"name": "a", "grid": {"orb": {}}}))
    with pytest.raises(SystemExit):
        S.load_spec(no_date)
    bad_study = tmp_path / "b.json"
    bad_study.write_text(json.dumps({"name": "b", "registered": "2026-11-01", "grid": {"short_orb": {}}}))
    with pytest.raises(SystemExit):
        S.load_spec(bad_study)
    m15 = tmp_path / "c.json"
    m15.write_text(json.dumps({"name": "c", "registered": "2026-11-01", "tf": "15m", "grid": {"orb": {}}}))
    with pytest.raises(SystemExit):
        S.load_spec(m15)


def test_template_refuses_to_run_until_hypothesis_is_written(tmp_path):
    path = tmp_path / "t.json"
    path.write_text(json.dumps(S.expand_template("t")))
    with pytest.raises(SystemExit):
        S.load_spec(path)
    filled = S.expand_template("t")
    filled["hypothesis"] = "Long ORB breakouts on the top-10 RVOL names beat matched random entries after costs."
    path.write_text(json.dumps(filled))
    spec = S.load_spec(path)
    assert spec["registered"] and set(spec["grid"]) == set(S.STUDIES)


def test_end_to_end_prereg_run_writes_results_and_trials_line(tmp_path, no_fno):
    # Eight flat sessions for AAA; the last one breaks out of its opening range.
    bars = []
    days = [date(2026, 7, 20 + k) for k in range(8)]
    for k, day in enumerate(days):
        px = 100.0 if k < 7 else 102.0
        day_bars = [mk(day, "09:15", 100, 101, 99, 100, 100)]
        if k == 7:
            day_bars.append(mk(day, "09:25", 100.6, 102.5, 100.5, 102, 100))
        day_bars += flat_day(day, "09:30" if k == 7 else "09:20", "15:25", step=5, price=px, vol=100.0)
        bars += day_bars
    B.write_csv(B.month_path("5m", "AAA", 2026, 7, tmp_path), bars)
    spec = {"name": "e2e_orb", "registered": "2026-11-01", "hypothesis": "test-only spec", "tf": "5m", "since": "2026-07-01", "until": "2026-07-31",
            "alpha": 0.05, "min_trades": 1, "bootstrap": 50, "n_draws": 2, "seed": 3,
            "grid": {"orb": {"or_minutes": [5], "topn": [1], "target_r": [2.0], "or_min_bps": [20.0]}}}
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(spec))
    res = S.run(spec_path, data_root=tmp_path)
    assert res["n_variants"] == 1 and len(res["spec_sha256"]) == 64
    vid = next(iter(res["results"]))
    assert res["results"][vid]["verdict"] in S.VERDICTS
    assert res["results"][vid]["n"] == 1
    assert (tmp_path / "results" / f"e2e_orb_{res['spec_sha256'][:8]}.json").exists()
    lines = (tmp_path / "trials.jsonl").read_text().strip().splitlines()
    assert len(lines) == 1 and json.loads(lines[0])["spec_sha256"] == res["spec_sha256"]
