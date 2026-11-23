"""Intraday gate: no look-ahead, closed bars, missing bars, signal edges, veto, states, duplicates, Day-1 abort,
atomic writes, Arm C, costs, settlement, the read, the shortlist and the replay. Synthetic bars only; no network."""
import json
import os
from datetime import date, datetime, timedelta

import pytest

from intraday import bars as B
from intraday import gate_config as G
from intraday import gate_engine as E
from intraday import paper_ledger_intraday as L
from intraday import replay as R
from intraday import shortlist_export as X
from intraday.gate_adapter import Bar5m, CsvReplayAdapter, at, is_closed, slot_ends, to_bar5m
from intraday.synth import mk

D1 = date(2026, 7, 29)
D2 = date(2026, 7, 30)


# ---- synthetic day and a fake feed -----------------------------------------------------

def breakout_day(day, sym="AAA", vol=5000.0, crash_at=None, prev=1000.0):
    """OR 09:15-09:25 in 1000-1004; 09:30 bar breaks out to 1012 on volume; then drifts.
    crash_at = 'HH:MM' bar start where price falls through VWAP on heavy volume."""
    bars = [mk(day, "09:15", prev, 1002, 999, 1001, vol), mk(day, "09:20", 1001, 1004, 1000, 1003, vol),
            mk(day, "09:25", 1003, 1004, 1001, 1002, vol), mk(day, "09:30", 1004, 1014, 1004, 1012, vol)]
    m = B.hm("09:35")
    while m <= B.hm("15:25"):
        hh = f"{m // 60:02d}:{m % 60:02d}"
        if hh == crash_at:
            bars.append(mk(day, hh, 1010, 1010, 980, 981, vol * 10))
        else:
            bars.append(mk(day, hh, 1012, 1015, 1010, 1013, vol))
        m += 5
    return bars


class FakeFeed:
    """Serves exact closed bars only and records every requested bar end."""

    def __init__(self, series, bench=0.0, breadth=0.6):
        self.series = {s: {b.bar_end_ist: b for b in seq} for s, seq in series.items()}
        self.bench, self.breadth = bench, breadth
        self.requests = []
        self.bench_basis = "fake"

    def get_closed_bars(self, symbols, bar_end_ist):
        self.requests.append(bar_end_ist)
        return {s: self.series[s][bar_end_ist] for s in symbols if bar_end_ist in self.series.get(s, {})}

    def get_benchmark_return(self, bar_end_ist):
        self.requests.append(bar_end_ist)
        return self.bench(bar_end_ist) if callable(self.bench) else self.bench

    def get_universe_vwap_breadth(self, bar_end_ist):
        self.requests.append(bar_end_ist)
        return self.breadth(bar_end_ist) if callable(self.breadth) else self.breadth


def cand(sym="AAA", lane="LEADER_SEASONED", prev=1000.0, adr=0.02, slot=2500.0, **kw):
    c = {"symbol": sym, "lane": lane, "side": "buy", "seasoned_days": 50, "prev_close": prev, "adr20_pct": adr,
         "upper_circuit_price": None, "lower_circuit_price": None,
         "slot_median_cum_vol": {e: slot * (i + 1) for i, e in enumerate(
             f"{m // 60:02d}:{m % 60:02d}" for m in range(B.hm("09:20"), B.hm("15:31"), 5))},
         "relvol_basis": "own_20_sessions"}
    c.update(kw)
    return c


def shortlist(*cands, surge=False):
    return {"trade_date": str(D1), "market_context": {"breadth_5d_surge_flag": surge}, "candidates": list(cands)}


def engine_for(day, series, cands, ledger=None, positions=(), **feed):
    eng = E.GateEngine(shortlist(*cands), FakeFeed(series, **feed), day, ledger=ledger, positions=positions)
    return eng


# ---- clock, closed bars, no look-ahead ---------------------------------------------------

def test_bar_is_closed_only_five_seconds_after_its_end():
    end = at(D1, "09:35")
    assert not is_closed(end, end + timedelta(seconds=4))
    assert is_closed(end, end + timedelta(seconds=5))


def test_engine_never_requests_a_bar_after_the_step(no_fno):
    feed = FakeFeed({"AAA": to_bar5m("AAA", breakout_day(D1))})
    eng = E.GateEngine(shortlist(cand()), feed, D1)
    for e in slot_ends(D1):
        n = len(feed.requests)
        eng.step(e)
        assert all(r == e for r in feed.requests[n:])


def test_evaluation_at_t_is_unchanged_when_later_bars_are_poisoned():
    clean = to_bar5m("AAA", breakout_day(D1))
    t = at(D1, "09:35")
    poisoned = [b if b.bar_end_ist <= t else Bar5m("AAA", b.bar_end_ist, 1, 9e9, 0.5, 1, 9e9, 9e12, 1.0) for b in clean]
    outs = []
    for seq in (clean, poisoned):
        eng = engine_for(D1, {"AAA": seq}, [cand()])
        payload = [eng.step(e) for e in slot_ends(D1) if e <= t][-1]
        outs.append((payload["rows"], [x for x in eng.events if x["kind"] == "ACTIONABLE_ENTRY"]))
    assert outs[0] == outs[1]
    assert outs[0][1] and outs[0][1][0]["bar_end_ist"] == t.isoformat()


def test_steps_must_be_in_time_order_and_on_five_minute_ends():
    eng = engine_for(D1, {"AAA": to_bar5m("AAA", breakout_day(D1))}, [cand()])
    eng.step(at(D1, "09:20"))
    with pytest.raises(ValueError):
        eng.step(at(D1, "09:20"))
    with pytest.raises(ValueError):
        eng.step(at(D1, "09:27"))


def test_bar_with_wrong_end_is_treated_as_missing():
    seq = to_bar5m("AAA", breakout_day(D1))
    wrong = {s: b for s, b in [("AAA", seq[1])]}          # 09:25 bar offered for the 09:20 slot

    class Liar(FakeFeed):
        def get_closed_bars(self, symbols, bar_end_ist):
            return wrong
    eng = E.GateEngine(shortlist(cand()), Liar({"AAA": seq}), D1)
    eng.step(at(D1, "09:20"))
    assert eng.syms["AAA"].bars[-1].missing


def test_csv_adapter_serves_exact_bars_and_honours_cutoff(tmp_path, no_fno):
    B.write_csv(B.month_path("5m", "AAA", 2026, 7, tmp_path), breakout_day(D1))
    cut = at(D1, "09:35")
    ad = CsvReplayAdapter(D1, ["AAA"], {"AAA": 1000.0}, ["AAA"], bench_symbol=None, root=tmp_path, cutoff_end=cut)
    got = ad.get_closed_bars(["AAA"], cut)
    assert got["AAA"].bar_end_ist == cut and got["AAA"].close == 1012
    assert ad.get_closed_bars(["AAA"], at(D1, "09:32")) == {}
    with pytest.raises(LookupError):
        ad.get_closed_bars(["AAA"], at(D1, "09:40"))


def test_csv_adapter_vwap_is_bars_vwap_and_resets_each_session(tmp_path, no_fno):
    day1, day2 = breakout_day(D1), breakout_day(D2, prev=500.0)
    B.write_csv(B.month_path("5m", "AAA", 2026, 7, tmp_path), day1 + day2)
    a2 = CsvReplayAdapter(D2, ["AAA"], {"AAA": 1013.0}, [], bench_symbol=None, root=tmp_path)
    first = a2.get_closed_bars(["AAA"], at(D2, "09:20"))["AAA"]
    assert first.vwap == pytest.approx(B.vwap_series([day2[0]])[0])
    a1 = CsvReplayAdapter(D1, ["AAA"], {"AAA": 1000.0}, [], bench_symbol=None, root=tmp_path)
    b = a1.get_closed_bars(["AAA"], at(D1, "09:35"))["AAA"]
    assert b.vwap == pytest.approx(B.vwap_series(day1)[3]) and b.cum_volume == 4 * 5000


def test_csv_adapter_benchmark_falls_back_to_equal_weight(tmp_path, no_fno):
    B.write_csv(B.month_path("5m", "AAA", 2026, 7, tmp_path), breakout_day(D1))
    ad = CsvReplayAdapter(D1, ["AAA"], {"AAA": 1000.0}, ["AAA"], bench_symbol="NIFTY", bench_prev_close=None, root=tmp_path)
    assert ad.get_benchmark_return(at(D1, "09:35")) == pytest.approx(0.012)
    assert ad.bench_basis == "equal_weight_breadth_set"


# ---- missing bars ------------------------------------------------------------------------

def test_missing_bar_carries_close_keeps_cum_and_vwap_and_fails_relvol():
    seq = [b for b in to_bar5m("AAA", breakout_day(D1)) if b.bar_end_ist != at(D1, "09:40")]
    eng = engine_for(D1, {"AAA": seq}, [cand()])
    for e in slot_ends(D1, last="09:40"):
        eng.step(e)
    st = eng.syms["AAA"]
    prev, cur = st.bars[-2], st.bars[-1]
    assert cur.missing and cur.volume == 0
    assert cur.close == prev.close and cur.cum_volume == prev.cum_volume and cur.vwap == prev.vwap
    assert st.last["signals"]["relvol"] == 0


def test_zero_volume_bar_is_handled_as_missing():
    seq = to_bar5m("AAA", breakout_day(D1))
    seq = [Bar5m(b.symbol, b.bar_end_ist, b.open, b.high, b.low, b.close, 0.0, b.cum_volume, b.vwap)
           if b.bar_end_ist == at(D1, "09:40") else b for b in seq]
    eng = engine_for(D1, {"AAA": seq}, [cand()])
    for e in slot_ends(D1, last="09:40"):
        eng.step(e)
    assert eng.syms["AAA"].bars[-1].missing and eng.syms["AAA"].last["signals"]["relvol"] == 0
    assert E.sig_relvol(50000, 1000, 1000, missing=True)[0] == 0


# ---- each signal's edges ------------------------------------------------------------------

def test_structure_edges():
    assert E.sig_structure(106, 110, 100, 105, 104)[0] == 1          # bar_pos exactly 0.60
    assert E.sig_structure(105.99, 110, 100, 105, 104)[0] == 0      # bar_pos under 0.60
    assert E.sig_structure(106, 110, 100, 106, 104)[0] == 0         # close not above ORH_15
    assert E.sig_structure(106, 110, 100, 105, 106)[0] == 0         # close not above VWAP
    assert E.sig_structure(106, 110, 100, None, 104)[0] == 0        # no opening range
    assert E.sig_structure(100, 100, 100, 99, 99)[1]["bar_pos"] == 0.0   # flat bar: 0 / 1e-6


def test_relvol_edges():
    assert E.sig_relvol(18000, 1000, 10000, False)[0] == 1          # rel_vol 1.80, turnover 1.8 cr
    assert E.sig_relvol(17999, 1000, 10000, False)[0] == 0
    assert E.sig_relvol(10000, 1000, 5000, False)[0] == 1           # turnover exactly Rs 1 crore
    assert E.sig_relvol(9999, 1000, 5000, False)[0] == 0
    assert E.sig_relvol(18000, 1000, None, False)[0] == 0           # no volume curve
    assert E.sig_relvol(18000, None, 10000, False)[0] == 0          # no VWAP yet


def test_rs_intraday_edges():
    # prev 1000, ADR 2% -> one usual move = 20 rupees
    assert E.sig_rs_intraday(1020, 1000, 0.01, 1027, 0.02)[0] == 1  # rs_diff 0.010, off_high 0.35
    assert E.sig_rs_intraday(1020, 1000, 0.0101, 1020, 0.02)[0] == 0
    assert E.sig_rs_intraday(1020, 1000, 0.0, 1027.2, 0.02)[0] == 0  # off_high 0.36
    assert E.sig_rs_intraday(1020, 1000, None, 1020, 0.02)[0] == 0   # benchmark unknown


def test_not_extended_edges():
    assert E.sig_not_extended(1025, 1000, 1016, 0.02, None)[0] == 1          # move 1.25, gap 0.80
    assert E.sig_not_extended(1025.2, 1000, 1000, 0.02, None)[0] == 0        # move 1.26
    assert E.sig_not_extended(1000, 1000, 1016.2, 0.02, None)[0] == 0        # gap 0.81
    ok, x = E.sig_not_extended(1000, 1000, 1000, 0.02, None)
    assert ok == 1 and x["circuit_checked"] is False                          # no band: skipped and flagged
    assert E.sig_not_extended(1000, 1000, 1000, 0.02, 1000 / 0.995)[0] == 0   # at 0.995 x upper band
    assert E.sig_not_extended(1000, 1000, 1000, 0.02, 1006)[0] == 1
    assert E.sig_not_extended(1000, 1000, None, 0.02, None)[0] == 0          # no day open known


# ---- veto and states ------------------------------------------------------------------------

def test_market_veto():
    assert E.compute_market_veto(0.35, False) is False
    assert E.compute_market_veto(0.3499, False) is True
    assert E.compute_market_veto(0.49, True) is True
    assert E.compute_market_veto(0.50, True) is False
    assert E.compute_market_veto(None, False) is True                 # breadth unknown
    assert E.compute_market_veto(0.45, None) is True                  # surge flag unknown: stricter bar


def test_classify_states():
    s = lambda a, b, c, d: {"structure": a, "relvol": b, "rs_intraday": c, "not_extended": d}
    assert E.classify(s(1, 1, 1, 1), False) == "ACTIONABLE_ENTRY"
    assert E.classify(s(1, 1, 1, 1), True) == "SUPPRESSED_VETO"
    assert E.classify(s(1, 1, 1, 0), False) == "EXTENDED_SKIP"
    assert E.classify(s(1, 1, 0, 0), True) == "EXTENDED_SKIP"
    assert E.classify(s(1, 0, 1, 1), False) == "WATCH_READY"
    assert E.classify(s(0, 1, 1, 1), False) == "NO_ACTION"


def test_state_machine_over_a_day_fires_once_and_fills_next_open(tmp_path):
    led = L.IntradayLedger(tmp_path / "l.json")
    eng = engine_for(D1, {"AAA": to_bar5m("AAA", breakout_day(D1))}, [cand()], ledger=led)
    states = {}
    for e in slot_ends(D1):
        p = eng.step(e)
        states[e.strftime("%H:%M")] = p["rows"][0]["state"]
    assert states["09:30"] == "WARMUP"                    # opening range bars never fire
    assert states["09:35"] == "ACTIONABLE_ENTRY"
    assert states["14:50"] == "CLOSE_ONLY"
    fires = [x for x in eng.events if x["kind"] == "ACTIONABLE_ENTRY"]
    assert len(fires) == 1                                # conditions hold all day; one alert
    a = led.get(L.row_id(L.ARM_A, str(D1), "AAA"))
    assert a["entry_price"] == 1012 and a["entry_at"] == "09:35" and a["trigger_bar_end"] == "09:35"
    b = led.get(L.row_id(L.ARM_B, str(D1), "AAA"))
    assert b["entry_price"] == 1000 and b["entry_at"] == "09:15"


def test_no_new_entry_after_1445():
    day = breakout_day(D1)
    # stays inside the opening range until 14:45, then breaks out
    flat = [mk(D1, f"{m // 60:02d}:{m % 60:02d}", 1002, 1003, 1001, 1002, 5000) for m in range(B.hm("09:30"), B.hm("14:45"), 5)]
    late = [mk(D1, f"{m // 60:02d}:{m % 60:02d}", 1004, 1014, 1004, 1012, 50000) for m in range(B.hm("14:45"), B.hm("15:30"), 5)]
    eng = engine_for(D1, {"AAA": to_bar5m("AAA", day[:3] + flat + late)}, [cand()])
    for e in slot_ends(D1):
        eng.step(e)
    assert not [x for x in eng.events if x["kind"] == "ACTIONABLE_ENTRY"]


def test_veto_logs_suppressed_once_then_fires_when_breadth_returns(tmp_path):
    led = L.IntradayLedger(tmp_path / "l.json")
    breadth = lambda e: 0.2 if e < at(D1, "10:00") else 0.6
    eng = engine_for(D1, {"AAA": to_bar5m("AAA", breakout_day(D1))}, [cand()], ledger=led, breadth=breadth)
    for e in slot_ends(D1):
        eng.step(e)
    kinds = [x["kind"] for x in eng.events]
    assert kinds.count("SUPPRESSED_VETO") == 1 and kinds.count("ACTIONABLE_ENTRY") == 1
    assert [a["cohort"] for a in led.data["audit"]] == ["SUPPRESSED_VETO"]
    assert next(x for x in eng.events if x["kind"] == "ACTIONABLE_ENTRY")["bar_end_ist"] == at(D1, "10:00").isoformat()


def test_duplicate_rows_are_refused(tmp_path):
    led = L.IntradayLedger(tmp_path / "l.json")
    row = L.make_row(L.ARM_A, str(D1), "AAA", "LEADER_SEASONED", 100.0, "09:35", 0.02)
    led.add_row(row)
    with pytest.raises(L.DuplicateRow):
        led.add_row(dict(row))
    assert led.add_audit("EXTENDED_SKIP", str(D1), "AAA") is True
    assert led.add_audit("EXTENDED_SKIP", str(D1), "AAA") is False


# ---- Day-1 abort ------------------------------------------------------------------------------

def test_day1_abort_fires_once_on_entry_day(tmp_path):
    led = L.IntradayLedger(tmp_path / "l.json")
    eng = engine_for(D1, {"AAA": to_bar5m("AAA", breakout_day(D1, crash_at="11:00"))}, [cand()], ledger=led)
    for e in slot_ends(D1):
        eng.step(e)
    aborts = [x for x in eng.events if x["kind"] == "DAY1_ABORT_WARNING"]
    assert len(aborts) == 1 and aborts[0]["bar_end_ist"] == at(D1, "11:05").isoformat()
    assert led.get(L.row_id(L.ARM_A, str(D1), "AAA"))["day1_abort_warning"] is True


def test_day1_abort_is_off_on_day_two():
    pos = [L.make_row(L.ARM_A, str(D1), "AAA", "LEADER_SEASONED", 1012.0, "09:35", 0.02)]
    # day 2: no breakout (stays under the opening range high), heavy crash bar
    day2 = breakout_day(D2, crash_at="11:00")
    day2 = day2[:3] + [mk(D2, "09:30", 1002, 1003, 1001, 1002, 5000)] + day2[4:]
    eng = engine_for(D2, {"AAA": to_bar5m("AAA", day2)}, [cand(slot_median_cum_vol=None)], positions=pos)   # no new trigger today
    for e in slot_ends(D2):
        eng.step(e)
    assert eng.holding_days(pos[0]) == 1
    assert not [x for x in eng.events if x["kind"] == "DAY1_ABORT_WARNING"]


def test_abort_rule_needs_all_conditions():
    b = Bar5m("AAA", at(D1, "11:05"), 1010, 1010, 980, 981, 50000, 1e6, 1000.0)
    assert E.abort_hit(b, entry_bar_low=1004, median_vol_today=5000)
    assert not E.abort_hit(b, entry_bar_low=1004, median_vol_today=40000)          # volume under 1.5x the median
    calm = Bar5m("AAA", at(D1, "11:05"), 1010, 1010, 995, 995, 50000, 1e6, 1000.0)
    assert not E.abort_hit(calm, entry_bar_low=1004, median_vol_today=5000)        # 995 is above VWAP x 0.992


# ---- MOMENTUM_15 checklist ------------------------------------------------------------------------

def test_rebalance_checklist():
    b = Bar5m("MMM", at(D1, "09:35"), 100, 101, 99, 100, 1000, 5000, 100.0)
    r = E.rebalance_check("buy", b, None, None, None)
    assert r["status"] == "READY" and "circuit check skipped: no band" in r["flags"]
    assert r["limit_low"] == pytest.approx(99.75) and r["limit_high"] == pytest.approx(100.25)
    assert E.rebalance_check("buy", b, 100.4, None, 10)["status"] == "DEFER_LOCKED"   # 100 >= 100.4 x 0.995
    assert E.rebalance_check("buy", b, 101, None, 10)["status"] == "READY"
    assert E.rebalance_check("buy", b, 101, None, 0)["status"] == "DEFER_LOCKED"      # no ask depth
    assert E.rebalance_check("sell", b, None, 99.6, 10)["status"] == "DEFER_LOCKED"   # 100 <= 99.6 x 1.005


def test_rebalance_lane_bypasses_gate_and_waits_for_0935():
    seq = to_bar5m("MMM", breakout_day(D1, sym="MMM"))
    eng = engine_for(D1, {"MMM": seq}, [cand("MMM", lane="MOMENTUM_15_REBALANCE")])
    for e in slot_ends(D1):
        eng.step(e)
    kinds = [x["kind"] for x in eng.events]
    assert "ACTIONABLE_ENTRY" not in kinds
    ready = [x for x in eng.events if x["kind"] == "REBALANCE_READY"]
    assert len(ready) == 1 and ready[0]["bar_end_ist"] == at(D1, "09:35").isoformat()


# ---- Arm C, costs, settlement, writes -------------------------------------------------------------------

def test_arm_c_every_gate_candidate_at_the_0915_open(tmp_path):
    led = L.IntradayLedger(tmp_path / "l.json")
    late = [b for b in breakout_day(D1, sym="CCC") if b.minute >= B.hm("09:20")]     # no 09:15 print
    series = {"AAA": to_bar5m("AAA", breakout_day(D1)), "BBB": to_bar5m("BBB", breakout_day(D1, prev=1000.0)),
              "CCC": to_bar5m("CCC", late), "MMM": to_bar5m("MMM", breakout_day(D1))}
    eng = engine_for(D1, series, [cand("AAA"), cand("BBB", lane="CATALYST_PROMOTER"), cand("CCC"),
                                  cand("MMM", lane="MOMENTUM_15_REBALANCE")], ledger=led)
    for e in slot_ends(D1):
        eng.step(e)
    c_rows = {r["symbol"]: r for r in led.rows if r["arm"] == L.ARM_C}
    assert set(c_rows) == {"AAA", "BBB"}
    assert all(r["entry_price"] == 1000 and r["entry_at"] == "09:15" for r in c_rows.values())
    assert c_rows["BBB"]["lane"] == "CATALYST_PROMOTER"


def test_itemised_and_flat_cost_arithmetic():
    it = L.cost_itemised(100.0, 110.0, 100)
    buy_v, sell_v = 100.15 * 100, 109.835 * 100
    charges = 0.001 * (buy_v + sell_v) + 0.0002 * buy_v + 0.00005 * sell_v + 16
    assert it["charges_rs"] == pytest.approx(charges) and charges == pytest.approx(39.550675)
    assert it["net_rs"] == pytest.approx(sell_v - buy_v - charges) and it["net_rs"] == pytest.approx(928.949325)
    assert it["post_tax_rs"] == pytest.approx(928.949325 * (1 - 0.208))
    fl = L.cost_flat(100.0, 110.0, 100)
    assert fl["charges_rs"] == pytest.approx(52.5) and fl["net_rs"] == pytest.approx(947.5)
    loss = L.cost_flat(100.0, 90.0, 100)
    assert loss["post_tax_rs"] == loss["net_rs"]                 # no tax on a loss
    assert L.shares_for(621.85) == 16 and L.shares_for(12000) == 1


def _row(entry=1000.0, adr=0.02):
    return L.make_row(L.ARM_A, "2026-07-29", "AAA", "LEADER_SEASONED", entry, "09:35", adr)


def _days(n, close=1010.0, low=990.0, open_=1000.0):
    return [{"day": date(2026, 8, 1) + timedelta(days=i), "open": open_, "high": close + 5, "low": low, "close": close}
            for i in range(n)]


def test_settle_hold_stop_gap_time_and_waiting():
    r = _row()                                                 # stop = 1000 - 2.5 x 0.02 x 1000 = 950
    assert r["stop"] == pytest.approx(950.0)
    assert L.settle_hold(r, 949.0, 1000.0, [], 20)["reason"] == "STOP"
    assert L.settle_hold(r, 960.0, 1000.0, _days(5), 20) is None
    gap = _days(19)
    gap[3] = {**gap[3], "open": 940.0, "low": 930.0}
    out = L.settle_hold(r, 960.0, 1000.0, gap, 20)
    assert out["reason"] == "STOP_GAP" and out["exit_price"] == 940.0
    t = L.settle_hold(r, 960.0, 1000.0, _days(19, close=1100.0), 20)
    assert t["reason"] == "TIME" and t["exit_price"] == 1100.0
    assert t["gross_r"] == pytest.approx(10 * 100 / (10 * 50.0))


def test_finished_rows_are_never_altered_and_writes_are_atomic(tmp_path, monkeypatch):
    path = tmp_path / "ledger.json"
    led = L.IntradayLedger(path)
    led.add_row(_row())
    led.settle(_row()["id"], 949.0, L.day1_close_metrics(1010, 940, 945), [])   # stopped on day 1: both holds known
    assert led.get(_row()["id"])["status"] == L.FINISHED
    led.save()
    with pytest.raises(L.FinishedRowError):
        led.update(_row()["id"], lane="X")
    led.get(_row()["id"])["lane"] = "tampered"
    with pytest.raises(L.FinishedRowError):
        led.save()
    reloaded = L.IntradayLedger(path)
    assert reloaded.get(_row()["id"])["lane"] == "LEADER_SEASONED"
    before = path.read_text()

    def boom(*a, **k):
        raise OSError("disk gone")
    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(OSError):
        L.atomic_write_json(path, {"x": 1})
    assert path.read_text() == before                             # the old file is intact
    monkeypatch.undo()
    L.atomic_write_json(path, {"x": 1})
    assert json.loads(path.read_text()) == {"x": 1} and not (tmp_path / "ledger.json.tmp").exists()


def test_block_bootstrap_and_read_trigger():
    assert L.block_bootstrap([0.5] * 30) == (0.5, 0.5, 0.5)
    m, lo, hi = L.block_bootstrap([float(i % 7) - 3 for i in range(80)])
    assert lo <= m <= hi
    assert L.block_bootstrap([float(i % 7) - 3 for i in range(80)]) == (m, lo, hi)   # seeded
    rows = []
    for i in range(30):
        d = str(date(2026, 1, 1) + timedelta(days=i))
        for arm, v in ((L.ARM_A, 0.5), (L.ARM_B, 0.1), (L.ARM_C, 0.0)):
            r = L.make_row(arm, d, "S%d" % i, "LEADER_SEASONED", 100.0, "09:35", 0.02)
            r["holds"] = {str(h): {"net_r_itemised": v, "exit_day": d} for h in G.HOLD_SESSIONS}
            rows.append(r)
    out = L.read(rows, 20)
    assert out["pairs"] == 30 and out["ready"] is False and out["passed"] is None     # under 100 trades / 60 days
    assert out["a_minus_b"][0] == pytest.approx(0.4) and out["b_minus_c"][0] == pytest.approx(0.1)
    assert out["a_minus_c"][0] == pytest.approx(0.5)


def test_overlapping_trades_in_one_symbol_count_once():
    rows = []
    for d, exit_day in (("2026-01-01", "2026-01-28"), ("2026-01-10", "2026-02-05"), ("2026-02-02", "2026-03-01")):
        r = L.make_row(L.ARM_A, d, "AAA", "LEADER_SEASONED", 100.0, "09:35", 0.02)
        r["holds"] = {"20": {"exit_day": exit_day, "net_r_itemised": 0.1}}
        rows.append(r)
    assert [r["trade_date"] for r in L.counted_a_rows(rows)] == ["2026-01-01", "2026-02-02"]
    assert L.ml_unlocked(rows, True) is False


# ---- shortlist --------------------------------------------------------------------------------------------

def _payloads(tmp_path, month_end=False, b5=4.0):
    def poly_row(sym, rs, turn, close=100.0):
        return {"sym": sym, "close": close, "turnover_20d_median_cr": turn, "state": {"rs63": rs, "normal_day_pct": 3.0}}
    poly = {"_meta": {"session": "2026-11-20"}, "rows": [poly_row("LEAD1", 99, 50), poly_row("LEAD2", 96, 10),
                                                         poly_row("PROMO", 60, 20), poly_row("WEAK", 40, 900),
                                                         poly_row("MOM", 97, 30)]}
    inplay = {"meta": {"session": "2026-11-08"}, "rows": [
        {"s": "PROMO", "catalysts": [{"type": "PROMOTER_BUY", "filed": ["2026-11-06"]}]},
        {"s": "INSID", "catalysts": [{"type": "INSIDER_BUY", "filed": ["2026-11-06"]}]}]}
    mom = {"_meta": {"session": "2026-11-20"}, "portfolios": [{"tonight": {"month_end_tonight_likely": month_end,
                                                                         "rows": [{"sym": "MOM", "action": "buy"}]}}]}
    cal = [str(date(2026, 11, 1) + timedelta(days=i)) for i in range(20)]
    mkt = {"_meta": {"session": "2026-11-20"}, "today": {"date": "2026-11-20", "breadth_change_5_sessions_pts": b5,
                                                         "breadth_50d_pct": 48.0}, "history": {"date": cal}}
    for name, obj in (("poly_read.json", poly), ("in_play.json", inplay), ("paper_portfolio_momentum.json", mom),
                      ("cloud_market.json", mkt)):
        (tmp_path / name).write_text(json.dumps(obj))
    return tmp_path


def test_shortlist_admission_lanes_and_nulls(tmp_path):
    d = _payloads(tmp_path)
    ages = {"session": "2026-11-20", "ages": {"LEAD1": 21, "LEAD2": 20, "PROMO": 300, "MOM": 400}}
    sl = X.build(d, date(2026, 11, 23), ages, bars_root=None)
    got = {c["symbol"]: c for c in sl["candidates"]}
    assert set(got) == {"LEAD1", "PROMO", "MOM"}
    assert got["PROMO"]["lane"] == "CATALYST_PROMOTER" and got["LEAD1"]["lane"] == "LEADER_SEASONED"
    assert got["MOM"]["lane"] == "LEADER_SEASONED"                     # not a rebalance evening
    assert got["LEAD1"]["adr20_pct"] == pytest.approx(0.03) and got["LEAD1"]["upper_circuit_price"] is None
    assert got["LEAD1"]["slot_median_cum_vol"] is None and got["LEAD1"]["relvol_basis"].startswith("none")
    why = {r["symbol"]: r["reason"] for r in sl["not_admitted"]}
    assert why["LEAD2"] == "seasoned_days 20 <= 20" and "INSID" not in why and "WEAK" not in why
    assert sl["market_context"]["breadth_5d_surge_flag"] is True
    assert [b["symbol"] for b in sl["breadth_set"]][:2] == ["WEAK", "LEAD1"]
    no_age = X.build(d, date(2026, 11, 23), None, bars_root=None)
    assert no_age["candidates"] == [] and all("unknown" in r["reason"] for r in no_age["not_admitted"])


def test_shortlist_rebalance_lane_and_freeze_rule(tmp_path):
    d = _payloads(tmp_path, month_end=True, b5=-5.0)
    sl = X.build(d, date(2026, 12, 1), {"session": "2026-11-20", "ages": {"MOM": 400}}, bars_root=None)
    assert sl["candidates"][0]["lane"] == "MOMENTUM_15_REBALANCE" and sl["market_context"]["breadth_5d_surge_flag"] is False
    out = tmp_path / "sl.json"
    X.write(sl, out, now=datetime(2026, 11, 30, 21, 0, tzinfo=B.IST))
    assert json.loads(out.read_text())["frozen_md5"] == sl["frozen_md5"]
    with pytest.raises(RuntimeError):
        X.write(sl, out, now=datetime(2026, 12, 1, 9, 15, tzinfo=B.IST))


def test_slot_medians_need_twenty_sessions(no_fno):
    days = [date(2026, 6, 1) + timedelta(days=i) for i in range(40) if (date(2026, 6, 1) + timedelta(days=i)).weekday() < 5]
    bars = [mk(d, t, 10, 10, 10, 10, 100 * (k + 1)) for k, d in enumerate(days) for t in ("09:15", "09:20")]
    assert X.slot_medians("AAA", bars, days[19]) is None
    med = X.slot_medians("AAA", bars, days[25])
    assert med["09:20"] == pytest.approx(sorted(100 * (k + 1) for k in range(5, 25))[9:11][0] * 0.5
                                         + sorted(100 * (k + 1) for k in range(5, 25))[10] * 0.5)
    assert med["09:25"] == pytest.approx(2 * med["09:20"])


# ---- replay end to end --------------------------------------------------------------------------------------

def test_replay_runs_end_to_end_and_passes_its_lookahead_check(tmp_path, no_fno):
    days = [date(2026, 6, 1) + timedelta(days=i) for i in range(60)]
    days = [d for d in days if d.weekday() < 5]
    for sym in ("AAA", "BBB", "NIFTY"):
        allb = []
        for k, d in enumerate(days):
            if sym == "NIFTY":
                allb += [mk(d, f"{m // 60:02d}:{m % 60:02d}", 100, 100, 100, 100, 1) for m in range(B.hm("09:15"), B.hm("15:30"), 5)]
                continue
            f, vol = 1.013 ** k, 20000.0 if k % 3 == 0 else 5000.0      # each day opens at the last close; every third day trades 4x
            allb += [B.Bar(b.ts, b.open * f, b.high * f, b.low * f, b.close * f, vol)
                     for b in breakout_day(d, sym=sym, prev=1000.0)]
        by_month = {}
        for b in allb:
            by_month.setdefault((b.day.year, b.day.month), []).append(b)
        for (y, m), bs in by_month.items():
            B.write_csv(B.month_path("5m", sym, y, m, tmp_path), bs)
    out = tmp_path / "run"
    rc = R.main(["--since", str(days[25]), "--until", str(days[-1]), "--symbols", "AAA,BBB", "--bars-root", str(tmp_path),
                 "--out-dir", str(out), "--lookahead-check"])
    assert rc == 0
    rep = json.loads((out / "precheck_report.json").read_text())
    assert rep["kind"].startswith("PHASE 1 PRE-CHECK")
    assert rep["lookahead_check"]["checked"] > 0 and rep["lookahead_check"]["failures"] == []
    assert rep["rows_by_arm"][L.ARM_C] == 2 * rep["sessions"]
    assert R.main(["--since", str(days[25]), "--until", str(days[-1]), "--symbols", "AAA", "--bars-root", str(tmp_path),
                   "--out-dir", str(out)]) == 2                    # refuses to overwrite a pre-check run
