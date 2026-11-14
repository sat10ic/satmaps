"""Tests for web/tools/followup_core.py (14 Nov 2026). Synthetic panels only; no daily files needed.
Run: python web/tools/test_followup_core.py (or pytest, where installed)."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import asym_core as A
import combo_core as K
import explosion_core as X
import followup_core as F


def approx(a, b, tol=1e-9): return abs(float(a) - float(b)) <= tol


class Pan:
    def __init__(self, O, H, L, C):
        self.AO, self.AH, self.AL, self.AC = (np.asarray(x, float) for x in (O, H, L, C)); self.T, self.N = self.AC.shape; self._E10 = None


def rand_panel(T=80, N=12, seed=3):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(0.002, 0.03, (T, N)), axis=0))
    o = c * (1 + rng.normal(0, 0.01, (T, N))); h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.015, (T, N))))
    l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.015, (T, N))))
    return Pan(o, h, l, c)


def test_bounds_default_equals_asym_core():
    rng = np.random.default_rng(1)
    e = rng.uniform(50, 150, 500); s = e * (1 - rng.uniform(-0.02, 0.2, 500)); a = rng.uniform(0.5, 8, 500)
    for x, y in zip(F.apply_bounds_floor(e, s, a), A.apply_bounds(e, s, a)):
        assert np.array_equal(np.asarray(x), np.asarray(y))


def test_bounds_floors():
    # entry 100, raw stop 99 (1% risk), normal day 2%: F05 -> 1%, F10 -> 2%, P35 -> 3.5%
    st, w, tw, _ = F.apply_bounds_floor([100.0], [99.0], [2.0]); assert approx(st[0], 99.0) and not w[0]
    st, w, tw, _ = F.apply_bounds_floor([100.0], [99.0], [2.0], floor_adr=1.0); assert approx(st[0], 98.0) and w[0]
    st, w, tw, _ = F.apply_bounds_floor([100.0], [99.0], [2.0], floor_pct=3.5); assert approx(st[0], 96.5) and w[0]
    # ceiling judged on the raw stop: raw risk 6% > 2.5 x 2% -> too wide in every variant; 4% raw is fine even with the floor
    assert F.apply_bounds_floor([100.0], [94.0], [2.0], floor_pct=3.5)[2][0]
    st, w, tw, _ = F.apply_bounds_floor([100.0], [99.5], [1.0], floor_pct=3.5); assert approx(st[0], 96.5) and not tw[0]
    # floor never narrows a wider stop
    st, w, _, _ = F.apply_bounds_floor([100.0], [95.0], [3.0], floor_adr=1.0); assert st[0] == 95.0 and not w[0]


def test_trig_high_matches_bs20():
    P = rand_panel(); js = np.arange(P.N)
    assert np.array_equal(F.trig_high(P.AH, 40, js, 20), K.trig_bs20(P.AH, 40, js))
    assert np.allclose(F.trig_high(P.AH, 40, js, 10), P.AH[31:41].max(axis=0) * 1.001)


def test_standing_order_rolling_equals_combo_core():
    P = rand_panel(); js = np.arange(P.N)
    for t in (30, 45, 60, 75):
        adr = np.full(P.N, 3.0); trig = F.trig_high(P.AH, t, js, 10)
        a = F.standing_order_x(P.AO, P.AH, P.AL, P.AC, t, js, trig, adr, look=5)
        b = K.standing_order(P.AO, P.AH, P.AL, P.AC, t, js, trig, adr, look=5)
        for k in a:
            assert np.array_equal(np.asarray(a[k]), np.asarray(b[k]), equal_nan=True) if np.asarray(a[k]).dtype.kind == "f" else np.array_equal(np.asarray(a[k]), np.asarray(b[k]))


def test_standing_order_fixed_stop():
    # one stock; trigger 110; fixed stop 100; normal day 4% -> floor 2.2 (fine), ceiling 11 -> risk 10/110 = 9.1% fine
    T = 25; O = np.full((T, 1), 105.0); H = np.full((T, 1), 106.0); L = np.full((T, 1), 104.0); C = np.full((T, 1), 105.0)
    H[13, 0] = 111.0
    so = F.standing_order_x(O, H, L, C, 10, [0], np.array([110.0]), np.array([4.0]), fixed_stop=np.array([100.0]))
    assert so["filled"][0] and so["d"][0] == 13 and so["entry"][0] == 110.0 and so["stop"][0] == 100.0 and so["working_days"][0] == 3
    # fixed stop too wide (ceiling 2.5 x 2% = 5% < 9.1%): never working, expires
    so = F.standing_order_x(O, H, L, C, 10, [0], np.array([110.0]), np.array([2.0]), fixed_stop=np.array([100.0]))
    assert not so["filled"][0] and so["working_days"][0] == 0 and so["expired"][0]
    # gap open above the trigger: filled at the open
    O2 = O.copy(); O2[12, 0] = 112.0; H2 = H.copy(); H2[12, 0] = 113.0
    so = F.standing_order_x(O2, H2, L, C, 10, [0], np.array([110.0]), np.array([4.0]), fixed_stop=np.array([100.0]))
    assert so["d"][0] == 12 and so["entry"][0] == 112.0
    try:
        F.standing_order_x(O, H, L, C, 10, [0], np.array([110.0]), np.array([4.0])); raise AssertionError("no ValueError")
    except ValueError: pass


def test_contraction_low():
    P = rand_panel()
    assert np.allclose(F.contraction_low(P.AL, 50, np.arange(P.N)), P.AL[41:51].min(axis=0))


def test_capture_ext_equals_capture():
    P = rand_panel(T=90, N=10, seed=7); Po = X.OptPanel(P); js = np.arange(P.N); d = 30
    entry = P.AO[d] * 1.0; stop = entry * 0.95
    a = F.capture_ext(P, Po, d, js, entry, stop); b = X.capture(P, Po, d, js, entry, stop)
    for bd in ("pess", "opt"):
        assert np.allclose(a[bd]["net"], b[bd]["net"]["HALF3_TRAIL"], equal_nan=True)
        assert np.array_equal(a[bd]["hit3"], b[bd]["hit3"])
    ref = A.simulate(P, js, d, entry, stop, fill="open", exits=("HALF3_TRAIL",))
    assert np.array_equal(a["pess"]["stopped"], ref["stopped"]) and np.array_equal(a["pess"]["t_exit"], ref["t_exit"])
    # the optimistic patch is undone
    assert np.array_equal(Po.AO, P.AO) and np.array_equal(Po.AL, P.AL)


def test_risen_since_trade():
    dates = np.array(["2026-05-04", "2026-05-05", "2026-05-06", "2026-05-07", "2026-05-08"])
    AC = np.array([[100.0], [102.0], [104.0], [108.0], [110.0]])
    assert approx(F.risen_since_trade(AC, dates, 0, 3, "2026-05-05"), 108 / 102 - 1)
    assert approx(F.risen_since_trade(AC, dates, 0, 3, "2026-05-02"), 108 / 100 - 1)   # trade date before the first session
    assert approx(F.risen_since_trade(AC, dates, 0, 2, "2026-05-08"), 0.0)              # trade after filing: capped
    assert F.risen_since_trade(AC, dates, 0, 3, "") is None
    assert F.cohort(None) == "unknown" and F.cohort(0.0499) == "under5" and F.cohort(0.05) == "5plus"


def test_insider_index_and_pick_trigger():
    dates = np.array(["2026-05-04", "2026-05-05", "2026-05-06", "2026-05-07"])
    rows = [{"symbol": "AAA", "acq_disp": "ACQ", "mode": "Market Purchase", "security_type": "Equity Shares", "filed_date": "2026-05-05", "trade_to": "2026-05-04"},
            {"symbol": "AAA", "acq_disp": "ACQ", "mode": "Market Purchase", "security_type": "Equity Shares", "filed_date": "2026-05-06", "trade_to": "2026-05-04"},
            {"symbol": "AAA", "acq_disp": "ACQ", "mode": "Market Purchase", "security_type": "Equity Shares", "filed_date": "2026-05-06", "trade_to": "2026-05-05"},
            {"symbol": "AAA", "acq_disp": "ACQ", "mode": "Off Market", "security_type": "Equity Shares", "filed_date": "2026-05-07", "trade_to": "2026-05-06"},
            {"symbol": "BBB", "acq_disp": "ACQ", "mode": "Market Purchase", "security_type": "Equity Shares", "filed_date": "2026-05-07", "trade_to": "2026-05-06"}]
    ix = F.insider_index(rows, dates, {"AAA": 0})
    assert ix == {0: [(1, "2026-05-04", 0), (2, "2026-05-04", 1), (2, "2026-05-05", 2)]}
    assert F.pick_trigger(ix[0], 3) == (2, "2026-05-05", 2)
    assert F.pick_trigger(ix[0], 1) == (1, "2026-05-04", 0)
    assert F.pick_trigger(ix[0], 0) is None
    assert F.pick_trigger(ix[0], 200) is None


def test_fill_day_order():
    bars = [("09:15", 100, 101, 99, 100.5), ("09:20", 100.5, 103, 100, 102.5), ("09:25", 102.5, 102.6, 96, 97)]
    assert F.fill_day_order(bars, 102.0, 97.0) == "stopped_after_fill"     # filled, then the low under the stop: pessimistic is right
    assert F.fill_day_order(bars, 102.0, 95.0) == "survived_fill_day"
    late_low = [("09:15", 100, 100.5, 96, 100), ("09:20", 100, 103, 100, 102.5), ("09:25", 102.5, 102.6, 101, 102)]
    assert F.fill_day_order(late_low, 102.0, 97.0) == "survived_fill_day"   # low before the fill: optimistic is right
    assert F.fill_day_order(bars, 104.0, 97.0) == "no_fill"
    assert F.fill_day_order([("09:15", 100, 103, 96, 100)], 102.0, 97.0) == "same_bar"


def test_shareholding_index():
    dates = np.array(["2026-05-04", "2026-05-05", "2026-05-06", "2026-05-08"])
    rows = [{"symbol": "AAA", "published_at": "2026-05-05T10:00:00+05:30", "d_fpi_pp": 0.5},
            {"symbol": "AAA", "published_at": "2026-05-06T18:04:00+05:30", "d_fpi_pp": -0.1},      # after 15:30 -> next session
            {"symbol": "AAA", "published_at": "2026-05-07T09:00:00+05:30", "d_fpi_pp": 0.2},       # holiday -> next session
            {"symbol": "AAA", "published_at": "2026-05-09T09:00:00+05:30", "d_fpi_pp": 0.2},       # after the store
            {"symbol": "ZZZ", "published_at": "2026-05-05T10:00:00+05:30"}]
    ix = F.shareholding_index(rows, dates, {"AAA": 0})
    assert [k for k, _ in ix[0]] == [1, 3, 3] and list(ix) == [0]
    assert F.active_filing(ix[0], 0) is None and F.active_filing(ix[0], 2)[0] == 1 and F.active_filing(ix[0], 3)[1]["d_fpi_pp"] == 0.2


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for f in tests: f()
    print(f"test_followup_core: {len(tests)} tests passed")
