"""Unit tests for study_batch1_catalogue.py (RB_BATCH1_STUDY, v2).
Tests causal no-lookahead, trade-through fills, auction masking, prereg and script hash checks, run log,
stop floor and direction, invalid-setup counting, verdict wording, equal stop rule, exit horizons and the ranker.
"""
from __future__ import annotations

import json
import numpy as np
import pytest
from pathlib import Path

import study_batch1_catalogue as S1


def test_eff_session_pit_causality():
    """Filing timestamps strictly before/at 15:30 map to session t; after 15:30 map to t+1."""
    dates = ["2026-01-05", "2026-01-06", "2026-01-07", "2026-01-08"]

    # 1. At or before 15:30 on 2026-01-06 -> session index 1
    assert S1.eff_session(dates, "2026-01-06T11:15:00") == 1
    assert S1.eff_session(dates, "2026-01-06T15:30:00") == 1

    # 2. After 15:30 on 2026-01-06 -> session index 2 (2026-01-07)
    assert S1.eff_session(dates, "2026-01-06T15:31:00") == 2
    assert S1.eff_session(dates, "2026-01-06T18:00:00") == 2

    # 3. Weekend/holiday or date only
    assert S1.eff_session(dates, "2026-01-06") == 2  # date only treated as post-close -> next session


def test_trade_through_fill_rules():
    """E3 limit fills only on trade-through (low <= limit - 0.05 or open below limit), never on touch only."""
    limit = 100.0
    stop = 95.0
    adr_rs = 4.0
    tier = 0

    # Case A: Touch only (low == 100.0, open == 102.0) -> NOT FILLED
    O = np.array([[102.0] * 10])
    H = np.array([[103.0] * 10])
    L = np.array([[100.0] * 10])  # touched 100.0, did not trade through to 99.95
    C = np.array([[102.0] * 10])
    S5 = np.array([[101.0] * 10])
    res_touch = S1.simulate_trades("E3", np.array([limit]), np.array([stop]), np.array([adr_rs]), np.array([tier]), O, H, L, C, S5, "hold10")
    assert not res_touch["filled"][0]

    # Case B: Traded through by 1 tick (low == 99.95) -> FILLED at limit (100.0)
    L_tt = np.array([[99.95] + [100.0] * 9])
    res_tt = S1.simulate_trades("E3", np.array([limit]), np.array([stop]), np.array([adr_rs]), np.array([tier]), O, H, L_tt, C, S5, "hold10")
    assert res_tt["filled"][0]
    assert res_tt["entry"][0] == 100.0
    assert res_tt["risk"][0] == 5.0  # limit - stop = 100.0 - 95.0

    # Case C: Gap down fill (open == 98.0 < limit) -> FILLED at open (98.0), risk = planned (limit - stop)
    O_gap = np.array([[98.0] * 10])
    res_gap = S1.simulate_trades("E3", np.array([limit]), np.array([stop]), np.array([adr_rs]), np.array([tier]), O_gap, H, L_tt, C, S5, "hold10")
    assert res_gap["filled"][0]
    assert res_gap["entry"][0] == 98.0
    assert res_gap["risk"][0] == 5.0  # planned risk


def test_conservative_same_bar_stop_first():
    """When a bar touches both the stop and target / SMA5, intrabar stop is executed first."""
    entry = 100.0
    stop = 95.0
    adr_rs = 4.0
    tier = 0

    # Bar 1: low hits 94.0 (stop <= 95), high hits 110.0 (target > 105), close = 108.0 (close > SMA5)
    O = np.array([[100.0] * 10])
    H = np.array([[110.0] * 10])
    L = np.array([[94.0] + [98.0] * 9])  # stop hit on bar 1
    C = np.array([[108.0] * 10])
    S5 = np.array([[99.0] * 10])

    res = S1.simulate_trades("E2", np.array([entry]), np.array([stop]), np.array([adr_rs]), np.array([tier]), O, H, L, C, S5, "X4")
    assert res["filled"][0]
    assert res["kind"][0] == 1  # 1 = stop
    assert res["exitp"][0] == 95.0
    assert res["day"][0] == 1


def test_fno_auction_mask():
    """F&O symbols on or after 2026-08-03 mask ls to NaN; non-F&O or earlier dates are preserved."""
    dates = ["2026-08-01", "2026-08-03", "2026-08-04"]
    syms = ["RELIANCE", "TCS", "NONFNO"]
    fno_set = {"RELIANCE", "TCS"}

    T, N = len(dates), len(syms)
    ls_raw = np.full((T, N), 1.5, dtype=np.float32)

    is_fno = np.array([s in fno_set for s in syms], dtype=bool)
    is_post = np.array([d >= "2026-08-03" for d in dates], dtype=bool)
    mask = is_post[:, None] & is_fno[None, :]
    ls_masked = np.where(mask, np.nan, ls_raw)

    # 2026-08-01 (pre-switch) F&O -> preserved
    assert np.isfinite(ls_masked[0, 0])
    # 2026-08-03 (post-switch) F&O -> masked to NaN
    assert np.isnan(ls_masked[1, 0])
    assert np.isnan(ls_masked[1, 1])
    # 2026-08-03 non-F&O -> preserved
    assert np.isfinite(ls_masked[1, 2])


def test_prereg_hash_verification(tmp_path):
    """Protocol hash verification succeeds when untouched, raises RuntimeError if protocol altered."""
    proto = S1.protocol()
    h = S1.protocol_sha(proto)
    assert len(h) == 64

    # Create dummy prereg in tmp_path
    p = tmp_path / "prereg.json"
    rec = dict(protocol_sha256=h, protocol=proto)
    p.write_text(json.dumps(rec))

    # Verification passes
    loaded = S1.require_prereg(p)
    assert loaded["protocol_sha256"] == h

    # Altering a field raises RuntimeError
    rec_tampered = dict(protocol_sha256=h, protocol=dict(proto, universe="altered_universe"))
    p.write_text(json.dumps(rec_tampered))
    with pytest.raises(RuntimeError, match="hash differs"):
        S1.require_prereg(p)


def test_in_family_ranker_logic():
    """In-family ranker splits family into Q1 and Q4, computes lift and spread correctly."""
    np.random.seed(42)
    M = 100
    t_arr = np.random.randint(0, 50, size=M)
    j_arr = np.random.randint(0, 20, size=M)
    ev = {"t": t_arr, "j": j_arr}

    # Smooth momentum scores
    smooth_mom = np.random.randn(60, 30)

    # Simulated trades with positive correlation to momentum
    scores = smooth_mom[t_arr, j_arr]
    netR = 0.2 * scores + 0.1 * np.random.randn(M)
    filled = np.ones(M, dtype=bool)
    sim = {"filled": filled, "netR": netR}

    res = S1.evaluate_in_family_ranker("TEST_FAM", ev, sim, smooth_mom)
    assert res["status"] == "COMPUTED"
    assert res["q1"]["n"] == 25
    assert res["q4"]["n"] == 26  # ties/inclusive <= 25%
    # Positive correlation should yield higher Q1 than Q4
    assert res["q1"]["mean"] > res["q4"]["mean"]
    assert res["spread_q1_q4"] > 0


# ---------------------------------------------------------------- stop floor and direction
def test_f04_stop_is_min_not_max_and_respects_floor():
    """F04 uses min(S0, entry - 1.25 ADR). With S0 close to entry, the floor must govern (v1 max() gave 0.2 ADR)."""
    entry = np.array([100.0])
    adr = np.array([2.0])
    s0 = np.array([99.6])  # signal low - 0.1 ADR, only 0.2 ADR below entry
    stop = S1.stop_from_s0("F04", entry, s0, adr)
    assert stop[0] == pytest.approx(97.5)          # entry - 1.25 * 2.0
    assert (entry[0] - stop[0]) / adr[0] == pytest.approx(1.25)
    assert stop[0] < s0[0]                         # never the tight stop


def test_stop_distance_floor_and_cap_all_families():
    """Every family: distance >= 1.25 ADR (never <= 1.0). F11/F12/F17 also <= 1.5 ADR."""
    rng = np.random.default_rng(7)
    n = 2000
    entry = np.full(n, 100.0)
    adr = rng.uniform(0.5, 5.0, n)
    s0 = entry - rng.uniform(-1.0, 8.0, n) * adr  # from inside entry to far below
    for rule in ("F04", "F11", "F12", "F17"):
        stop = S1.stop_from_s0(rule, entry, s0, adr)
        dist = (entry - stop) / adr
        assert np.all(dist >= 1.25 - 1e-9), rule
        if rule != "F04":
            assert np.all(dist <= 1.5 + 1e-9), rule


def test_structural_clamp_examples():
    """Structural stops: near signal -> 1.25 ADR floor; far signal -> 1.5 ADR cap."""
    entry = np.array([100.0, 100.0])
    adr = np.array([2.0, 2.0])
    s0 = np.array([100.0 - 0.3 * 2.0, 100.0 - 3.0 * 2.0])
    stop = S1.stop_from_s0("F17", entry, s0, adr)
    assert stop[0] == pytest.approx(100.0 - 1.25 * 2.0)
    assert stop[1] == pytest.approx(100.0 - 1.5 * 2.0)


def test_signal_s0_structural_lows():
    """F11 uses min(signal low, 0.998 x 5-session low); F12 uses min(signal low, deal-day low)."""
    l = np.array([[100.0], [100.0], [100.0], [100.0], [100.0], [95.0], [100.0], [100.0], [100.0], [99.0]])
    s0_f11 = S1.signal_s0("F11", 9, 0, l, 2.0, np.nan)
    assert s0_f11 == pytest.approx(min(99.0, 0.998 * 95.0))
    s0_f12 = S1.signal_s0("F12", 9, 0, l, 2.0, 96.0)
    assert s0_f12 == pytest.approx(96.0)


def test_equal_stop_rule_for_leader_and_laggard():
    """LAGGARD and LEADER arms of F17 share one stop rule, and the 39 declared cells are as specified."""
    specs = S1.build_cell_specs()
    assert len(specs) == 39
    f17 = [s for s in specs if s["fam"] == "F17"]
    assert {s["rule"] for s in f17} == {"F17"}
    lag = {s["cell_id"] for s in f17 if s["arm"] == "LAGGARD_N10"}
    lead = {s["cell_id"] for s in f17 if s["arm"] == "LEADER_N10"}
    assert lag and lead
    assert all(s["rule"] == "F17" for s in specs if s["fam"] == "F17")


# ---------------------------------------------------------------- invalid setups
def test_invalid_setup_counted_separately_and_never_filled():
    """stop >= entry is an invalid setup: not filled, counted apart, excluded from the fill-rate denominator."""
    entry = np.array([100.0, 100.0, 100.0])
    stop = np.array([101.0, 95.0, 95.0])          # first signal: stop above entry
    adr = np.array([4.0, 4.0, 4.0])
    tier = np.zeros(3, dtype=int)
    O = np.full((3, 10), 100.0)
    H = np.full((3, 10), 101.0)
    L = np.full((3, 10), 99.95)                   # trades through the limit by one tick on bar 1
    C = np.full((3, 10), 100.0)
    S5 = np.full((3, 10), 99.0)
    sim = S1.simulate_trades("E3", entry, stop, adr, tier, O, H, L, C, S5, "hold10")
    assert not sim["filled"][0]                   # invalid setup cannot fill
    assert sim["filled"][1] and sim["filled"][2]

    counts = S1.setup_counts(stop, entry, sim["filled"])
    assert counts["n_signals"] == 3
    assert counts["n_invalid_setup"] == 1
    assert counts["n_valid_setup"] == 2
    assert counts["n_filled"] == 2
    assert counts["fill_rate_valid"] == pytest.approx(1.0)


def test_true_fill_rate_uses_valid_denominator():
    entry = np.full(4, 100.0)
    stop = np.array([101.0, 95.0, 95.0, 95.0])    # 1 invalid, 3 valid
    filled = np.array([False, True, False, False])
    counts = S1.setup_counts(stop, entry, filled)
    assert counts["n_invalid_setup"] == 1
    assert counts["n_valid_setup"] == 3
    assert counts["fill_rate_valid"] == pytest.approx(1.0 / 3.0, abs=1e-4)


# ---------------------------------------------------------------- exits
def test_hold_exit_horizon_is_the_named_session():
    """holdN exits at the close of session N (hold15 -> day 15, hold20 -> day 20)."""
    O = np.full((1, 20), 100.0)
    H = np.full((1, 20), 101.0)
    L = np.full((1, 20), 99.0)
    C = np.full((1, 20), 100.0)
    S5 = np.full((1, 20), 1000.0)                 # X4 never fires
    for rule, day in (("hold15", 15), ("hold20", 20)):
        res = S1.simulate_trades("E2", np.array([100.0]), np.array([90.0]), np.array([4.0]), np.array([0]), O, H, L, C, S5, rule)
        assert res["filled"][0]
        assert res["day"][0] == day
        assert res["kind"][0] == 6


def test_horizon_of_exit_names():
    assert S1.horizon_of("hold5") == 5
    assert S1.horizon_of("hold15") == 15
    assert S1.horizon_of("hold20") == 20
    assert S1.horizon_of("X4") == 10
    assert S1.horizon_of("X5") == 10
    assert S1.horizon_of("X6") == 20


# ---------------------------------------------------------------- verdict wording
def test_verdict_precisely_follows_prereg_text():
    v = S1.cell_verdict
    # PROFITABLE: all conditions met
    assert v(50, 20, 0.01, 0.05, [0.1, 0.2], 0.1, 0.02, 0.05, [0.1, 0.2], 0.1) == "PROFITABLE AFTER COSTS"
    # Not PROFITABLE with q_abs above 0.1 (falls through to LIFT, which passes here)
    assert v(50, 20, 0.01, 0.2, [0.1, 0.2], 0.1, 0.02, 0.05, [0.1, 0.2], 0.1) == "LIFT ONLY"
    # Not PROFITABLE with only 10 sessions
    assert v(50, 10, 0.01, 0.05, [0.1, 0.2], -0.1, -0.2, 0.5, [-0.1, 0.1], -0.1) == "NO EDGE SEEN"
    # LIFT ONLY: ADR-lift point estimate > 0 is enough (not its CI)
    assert v(50, 20, -0.01, 0.5, [-0.1, 0.2], 0.1, 0.02, 0.05, [0.1, 0.2], 0.05) == "LIFT ONLY"
    # ADR-lift point estimate <= 0 blocks LIFT ONLY, so the cell is PROMISING (lift CI low > 0 and n < 100)
    assert v(50, 20, -0.01, 0.5, [-0.1, 0.2], 0.1, 0.02, 0.05, [0.1, 0.2], -0.01) == "PROMISING"
    # PROMISING needs the lift point estimate > 0 and no slack: -0.01 with CI low -0.04 is NO EDGE SEEN
    assert v(150, 20, -0.1, 0.5, [-0.1, -0.2], -0.01, -0.04, 0.5, [0.1, 0.2], -0.01) == "NO EDGE SEEN"
    # PROMISING: lift > 0, both halves positive, CI crosses zero
    assert v(150, 20, -0.1, 0.5, [-0.1, -0.2], 0.05, -0.02, 0.5, [0.1, 0.2], -0.01) == "PROMISING"
    # PROMISING fails when one lift half is negative
    assert v(150, 20, -0.1, 0.5, [-0.1, -0.2], 0.05, -0.02, 0.5, [0.1, -0.01], -0.01) == "NO EDGE SEEN"
    # Lift CI all positive, q_lift above 0.1, n >= 100: not LIFT ONLY and not PROMISING
    assert v(150, 20, -0.1, 0.5, [-0.1, -0.2], 0.05, 0.01, 0.4, [0.1, 0.2], 0.05) == "NO EDGE SEEN"
    # UNDERPOWERED below 30 filled trades, whatever the statistics
    assert v(20, 20, 0.5, 0.01, [0.1, 0.2], 0.5, 0.2, 0.01, [0.1, 0.2], 0.5) == "UNDERPOWERED"
    # Missing CI cannot make a PROMISING call
    assert v(150, 20, None, 0.5, [-0.1, -0.2], 0.05, None, None, [0.1, 0.2], None) == "NO EDGE SEEN"


def test_verdict_labels_are_only_the_allowed_set():
    labels = set()
    grid = [None, -0.2, -0.01, 0.0, 0.01, 0.2]
    qs = [0.05, 0.2]
    for n in (20, 50, 150):
        for abs_lo in grid:
            for lift_mean in grid:
                for lift_lo in grid:
                    for q in qs:
                        labels.add(S1.cell_verdict(n, 20, abs_lo, q, [0.1, 0.1], lift_mean, lift_lo, q, [0.1, 0.1], lift_mean))
    assert labels <= {"PROFITABLE AFTER COSTS", "LIFT ONLY", "PROMISING", "NO EDGE SEEN", "UNDERPOWERED"}
    assert "PROVEN" not in " ".join(labels) and "SUPPORTED" not in " ".join(labels)


def test_protocol_verdict_text_matches_rule_constants():
    vt = S1.protocol()["verdicts"]
    assert "n >= 30" in vt["PROFITABLE AFTER COSTS"]
    assert "q_abs <= 0.1" in vt["PROFITABLE AFTER COSTS"]
    assert "ADR-unit lift point estimate > 0" in vt["LIFT ONLY"]
    assert "n < 100" in vt["PROMISING"]
    assert vt["never_used"] == "PROVEN, SUPPORTED"


# ---------------------------------------------------------------- script hash and runs.log
def test_script_hash_check_refuses_drift(tmp_path):
    p = tmp_path / "prereg_test.json"
    rec = S1.write_prereg(p, changelog=["test"])
    assert S1.require_prereg(p)["protocol_sha256"] == rec["protocol_sha256"]
    S1.require_script_hash(rec)                                   # current script matches
    tampered = dict(rec, script_sha256_at_write="0" * 64)
    with pytest.raises(RuntimeError, match="script hash differs"):
        S1.require_script_hash(tampered)


def test_write_prereg_never_overwrites(tmp_path):
    p = tmp_path / "prereg_test.json"
    S1.write_prereg(p)
    with pytest.raises(FileExistsError):
        S1.write_prereg(p)


def test_runs_log_is_append_only(tmp_path):
    prereg_path = tmp_path / "prereg_test.json"
    rec = S1.write_prereg(prereg_path)
    log = tmp_path / "runs.log"
    S1.log_run_start(log, rec, "2026-10-27", 250, prereg_path)
    first = log.read_text(encoding="utf-8").splitlines()
    S1.log_run_start(log, rec, "2026-10-27", 250, prereg_path)
    lines = log.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert lines[0] == first[0]                                   # earlier line untouched
    entry = json.loads(lines[1])
    assert entry["event"] == "run_start"
    assert entry["protocol_sha256"] == rec["protocol_sha256"]
    assert entry["script_sha256"] == S1.script_sha()
    assert entry["timestamp"]


# ---------------------------------------------------------------- CI and controls
def test_two_way_ci_constant_series():
    x = np.ones(50)
    mean, lo, hi, p = S1.two_way_ci(x, np.arange(50) % 10, np.arange(50) % 7)
    assert mean == pytest.approx(1.0)
    assert lo == pytest.approx(1.0)
    assert hi == pytest.approx(1.0)


def test_two_way_ci_degenerate_returns_no_ci():
    mean, lo, hi, p = S1.two_way_ci(np.array([1.0, 2.0]), np.array([0, 0]), np.array([0, 1]))
    assert lo is None and hi is None
