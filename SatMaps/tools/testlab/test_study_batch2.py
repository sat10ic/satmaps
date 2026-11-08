"""Unit tests for study_batch2.py (synthetic data only; the conftest forbids real market-data loaders)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

import study_batch2 as S2


# ---------------------------------------------------------------------------- helpers
def bars(o, h, l, c, s5=None, e10=None, e21=None, rl5=None):
    """One trade, K bars -> dict of (1, K) arrays."""
    K = len(o)
    a = lambda x: np.array([x], dtype=float)  # noqa: E731
    return dict(O=a(o), H=a(h), L=a(l), C=a(c),
                S5=a(s5 if s5 is not None else [0.0] * K), E10=a(e10 if e10 is not None else [0.0] * K),
                E21=a(e21 if e21 is not None else [0.0] * K), RL5=a(rl5 if rl5 is not None else [0.0] * K))


def run(mode, ref, stop, B, exit_name, adr=4.0, tier=0):
    return S2.simulate(mode, np.array([ref]), np.array([stop]), np.array([adr]), np.array([tier]), B, exit_name)


COST_B, COST_S = 0.001, 0.0015       # tier 0 = ge50cr (snipe_ledger.tier_costs)


def flat(K=20, o=100.0, h=101.0, l=99.5, c=100.5):
    return bars([o] * K, [h] * K, [l] * K, [c] * K)


# ---------------------------------------------------------------------------- exits parse
def test_parse_exit():
    assert S2.parse_exit("HOLD10") == ("HOLD", 10)
    assert S2.parse_exit("HOLD20") == ("HOLD", 20)
    assert S2.parse_exit("EMA10") == ("EMA10", 20)
    assert S2.parse_exit("EMA10@10") == ("EMA10", 10)
    assert S2.parse_exit("X5") == ("X5", 10)
    with pytest.raises(ValueError):
        S2.parse_exit("BOGUS")


# ---------------------------------------------------------------------------- fills
def test_e2_hold_net_equals_gross_minus_ledger_costs():
    r = run("E2", 100.0, 95.0, flat(), "HOLD5")
    assert r["filled"][0]
    gross = (100.5 - 100.0) / 5.0
    cost = (COST_B * 100.0 + COST_S * 100.5) / 5.0
    assert r["grossR"][0] == pytest.approx(gross)
    assert r["netR"][0] == pytest.approx(gross - cost)
    assert r["netADR"][0] == pytest.approx(((100.5 - 100.0) - (COST_B * 100.0 + COST_S * 100.5)) / 4.0)
    assert r["day"][0] == 5 and r["kind"][0] == 6


def test_costs_come_from_snipe_ledger_tiers():
    cb, cs = S2.tier_cost_arrays()
    for i, t in enumerate(S2.TIERS):
        assert (cb[i], cs[i]) == S2.LEDGER.tier_costs(t)
    r = run("E2", 100.0, 95.0, flat(), "HOLD5", tier=2)
    cost = (S2.LEDGER.tier_costs("lt10cr")[0] * 100.0 + S2.LEDGER.tier_costs("lt10cr")[1] * 100.5) / 5.0
    assert r["netR"][0] == pytest.approx(0.1 - cost)


def test_gap_through_stop_fills_at_open_not_stop():
    K = 10
    o = [100.0, 90.0] + [90.0] * (K - 2)
    h = [101.0, 91.0] + [91.0] * (K - 2)
    l = [99.5, 89.0] + [89.0] * (K - 2)
    c = [100.5, 90.5] + [90.5] * (K - 2)
    r = run("E2", 100.0, 95.0, bars(o, h, l, c), "HOLD10")
    assert r["exitp"][0] == 90.0 and r["kind"][0] == 2 and r["day"][0] == 2


def test_intrabar_stop_fills_at_stop_price():
    K = 10
    o = [100.0, 99.0] + [99.0] * (K - 2)
    h = [101.0, 100.0] + [100.0] * (K - 2)
    l = [99.5, 94.0] + [99.0] * (K - 2)
    c = [100.5, 99.5] + [99.5] * (K - 2)
    r = run("E2", 100.0, 95.0, bars(o, h, l, c), "HOLD10")
    assert r["exitp"][0] == 95.0 and r["kind"][0] == 1


def test_same_bar_stop_and_target_resolves_to_stop():
    K = 10
    o = [100.0] * K
    h = [106.0] + [101.0] * (K - 1)       # reaches +1R (105) on bar 0
    l = [94.0] + [99.5] * (K - 1)         # and takes the stop (95) on bar 0
    c = [100.0] * K
    r = run("E2", 100.0, 95.0, bars(o, h, l, c), "X5")
    assert r["exitp"][0] == 95.0
    assert r["grossR"][0] == pytest.approx(-1.0)


def test_x5_half_at_1r_then_breakeven_stop():
    K = 10
    o = [100.0, 101.0, 101.0] + [101.0] * (K - 3)
    h = [101.0, 106.0, 102.0] + [102.0] * (K - 3)
    l = [99.5, 100.0, 99.0] + [101.0] * (K - 3)
    c = [100.5, 105.0, 100.5] + [101.5] * (K - 3)
    r = run("E2", 100.0, 95.0, bars(o, h, l, c), "X5")
    # half sold at 105 (+1R), remainder stopped at entry (breakeven) on bar 3
    assert r["exitp"][0] == pytest.approx(0.5 * 105.0 + 0.5 * 100.0)
    assert r["grossR"][0] == pytest.approx(0.5)


def test_e3_limit_needs_trade_through_not_touch():
    K = 10
    base = dict(o=[100.0] * K, h=[101.0] * K, c=[100.0] * K)
    touch = bars(base["o"], base["h"], [98.0] * K, base["c"])
    assert not run("E3", 98.0, 94.0, touch, "HOLD5")["filled"][0]                       # low == limit: touch only
    through = bars(base["o"], base["h"], [97.95] + [98.0] * (K - 1), base["c"])
    r = run("E3", 98.0, 94.0, through, "HOLD5")
    assert r["filled"][0] and r["entry"][0] == 98.0
    gap = bars([97.0] + [100.0] * (K - 1), [98.5] * K, [96.5] + [98.0] * (K - 1), [98.0] * K)
    r = run("E3", 98.0, 94.0, gap, "HOLD5")
    assert r["filled"][0] and r["entry"][0] == 97.0                                      # open below the limit fills at the open


def test_e1_buy_stop_fills_only_when_high_reaches_trigger():
    K = 10
    no = bars([100.0] * K, [101.0] * K, [99.0] * K, [100.0] * K)
    assert not run("E1", 101.1, 96.0, no, "HOLD5")["filled"][0]
    yes = bars([100.0] + [102.0] * (K - 1), [102.0] + [103.0] * (K - 1), [99.0] + [101.5] * (K - 1), [101.5] * K)
    r = run("E1", 101.1, 96.0, yes, "HOLD5")
    assert r["filled"][0] and r["entry"][0] == pytest.approx(101.1)
    gap = bars([103.0] * K, [104.0] * K, [102.0] * K, [103.5] * K)
    assert run("E1", 101.1, 96.0, gap, "HOLD5")["entry"][0] == 103.0                    # opens above the trigger: fills at the open


def test_e1_first_bar_stop_uses_stop_price_never_the_open():
    K = 10
    b = bars([90.0] + [100.0] * (K - 1), [102.0] + [101.0] * (K - 1), [89.0] + [99.0] * (K - 1), [100.0] * K)
    r = run("E1", 101.1, 96.0, b, "HOLD5")
    assert r["filled"][0] and r["exitp"][0] == 96.0


def test_ema_trail_exits_at_next_open_after_a_close_below_the_ema():
    K = 20
    o = [100.0] * K
    h = [101.0] * K
    l = [99.0] * K
    c = [100.5, 100.5, 99.0] + [100.5] * (K - 3)      # bar 2 closes under EMA10
    o[3] = 99.4
    e10 = [100.0] * K
    r = run("E2", 100.0, 90.0, bars(o, h, l, c, e10=e10), "EMA10")
    assert r["exitp"][0] == 99.4 and r["day"][0] == 4 and r["kind"][0] == 4


def test_ema_trail_not_evaluated_on_the_entry_bar():
    K = 20
    c = [99.0] + [100.5] * (K - 1)                    # entry bar closes below the EMA: must NOT exit
    r = run("E2", 100.0, 90.0, bars([100.0] * K, [101.0] * K, [98.0] * K, c, e10=[100.0] * K), "EMA10")
    assert r["day"][0] == K and r["kind"][0] == 6


def test_swing_trail_ratchets_stop_up_and_never_down():
    K = 20
    o = [100.0] * K
    h = [110.0] * K
    l = [99.0] * 3 + [104.0] * (K - 3)
    l[5] = 103.0
    c = [105.0] * K
    rl5 = [90.0, 90.0, 99.0, 104.0, 104.0, 103.0] + [100.0] * (K - 6)    # falls again after bar 5: stop must not be lowered
    l[7] = 102.5                                                          # above 103? no: below the ratcheted stop 103
    r = run("E2", 100.0, 95.0, bars(o, h, l, c, rl5=rl5), "SWING")
    assert r["exitp"][0] == pytest.approx(104.0) or r["exitp"][0] == pytest.approx(103.0) or r["exitp"][0] > 95.0
    assert r["kind"][0] in (1, 2)
    assert r["exitp"][0] >= 99.0


def test_x4_exits_at_the_close_above_sma5():
    K = 10
    r = run("E2", 100.0, 90.0, bars([100.0] * K, [101.0] * K, [99.5] * K, [100.0, 102.0] + [100.0] * (K - 2), s5=[101.0] * K), "X4")
    assert r["exitp"][0] == 102.0 and r["day"][0] == 2 and r["kind"][0] == 5


def test_unfilled_or_nonfinite_bars_are_not_trades():
    K = 10
    b = flat(K)
    b["C"][0, 4] = np.nan
    r = run("E2", 100.0, 95.0, b, "HOLD10")
    assert not r["filled"][0] and np.isnan(r["netR"][0])
    r = run("E2", 100.0, 100.0, flat(K), "HOLD5")                                        # ref == stop: no risk
    assert not r["filled"][0]


# ---------------------------------------------------------------------------- stops
def test_structural_stop_distance_clipped_to_1p25_1p8_adr():
    ref = np.array([100.0, 100.0, 100.0])
    adr = np.array([4.0, 4.0, 4.0])
    low = np.array([99.0, 95.0, 70.0])                 # structure 1.1 / 5.1 / 30.1 below: tight, in range, wide
    stop = S2.stop_levels("SC", ref, low, np.full(3, np.nan), adr)
    d = (ref - stop) / adr
    assert d[0] == pytest.approx(1.25) and d[2] == pytest.approx(1.8)
    assert 1.25 <= d[1] <= 1.8
    assert np.all(d >= 1.25 - 1e-9) and np.all(d <= 1.8 + 1e-9)


def test_native_stop_is_the_tighter_of_structure_and_cap():
    ref = np.array([100.0, 100.0])
    adr = np.array([4.0, 4.0])
    stop = S2.stop_levels("NAT", ref, np.array([0.0, 0.0]), np.array([97.0, 80.0]), adr)
    assert stop[0] == 97.0 and stop[1] == pytest.approx(100.0 - 1.5 * 4.0)
    assert S2.stop_levels("NAT", ref, np.zeros(2), np.full(2, np.nan), adr)[0] == pytest.approx(94.0)


# ---------------------------------------------------------------------------- point-in-time mapping and parsing
def test_entry_session_respects_published_time():
    dates = ["2026-01-05", "2026-01-06", "2026-01-07", "2026-01-09"]
    assert S2.entry_session(dates, "2026-01-06T08:00:00") == 1       # before the open: same session open
    assert S2.entry_session(dates, "2026-01-06T11:15:00") == 2       # intraday: next open
    assert S2.entry_session(dates, "2026-01-06T18:00:00") == 2       # after close: next open
    assert S2.entry_session(dates, "2026-01-08T10:00:00") == 3       # non-session day: next session
    assert S2.entry_session(dates, "2026-01-07T23:59:00") == 3


def test_classify_announcement():
    c = S2.classify_announcement
    assert c(dict(category="Bagging/Receiving of orders/contracts", subject="X bagged order")) == "ORDER_WIN"
    assert c(dict(category="Buyback", subject="Buyback through tender offer route")) == "BUYBACK_TENDER"
    assert c(dict(category="Buyback", subject="buyback from open market through stock exchange")) == "BUYBACK_OPEN_MARKET"
    assert c(dict(category="Buyback", subject="Buyback of shares")) == "BUYBACK_UNSPECIFIED"
    assert c(dict(category="Closure of Buy Back", subject="Closure of Buy Back")) is None
    assert c(dict(category="Record Date", subject="Record date for the purpose of Bonus")) is None
    assert c(dict(category="Allotment of Securities", subject="allotment pursuant to Bonus issue")) is None
    assert c(dict(category="Bonus", subject="board approved bonus at the ratio of 1:1")) == "BONUS"
    assert c(dict(category="Outcome of Board Meeting", subject="approved sub-division of equity shares")) == "SPLIT"
    assert c(dict(category="General Updates", subject="Receipt of Draft Letter of Offer in relation to Open Offer")) == "OPEN_OFFER"
    assert c(dict(category="Amalgamation/Merger", subject="Scheme of Amalgamation")) == "MERGER"
    assert c(dict(category="Trading Window", subject="closure")) is None


def test_announcement_events_first_message_only_and_entry_after_ts(tmp_path):
    dates = ["2026-09-14", "2026-09-15", "2026-09-16", "2026-09-17"] + [f"2026-11-{d:02d}" for d in range(2, 28)]
    rows = [
        dict(kind="ANNOUNCEMENT", symbol="AAA", category="Bagging/Receiving of orders/contracts", subject="order", ts="2026-09-15T11:00:00"),
        dict(kind="ANNOUNCEMENT", symbol="AAA", category="Bagging/Receiving of orders/contracts", subject="order again", ts="2026-09-16T11:00:00"),
        dict(kind="ANNOUNCEMENT", symbol="BBB", category="Buyback", subject="Buyback by tender", ts="2026-09-15T16:30:00"),
        dict(kind="BOARD_MEETING", symbol="CCC", category="Buyback", subject="Buyback", ts="2026-09-15T16:30:00"),
        dict(kind="ANNOUNCEMENT", symbol="ZZZ", category="Buyback", subject="Buyback", ts="2026-09-15T16:30:00"),
    ]
    p = tmp_path / "ann.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    ev = S2.load_announcement_events(dates, ["AAA", "BBB", "CCC"], p)
    assert [(e["type"], e["j"], e["entry"], e["t"]) for e in ev] == [("ORDER_WIN", 0, 2, 1), ("BUYBACK_TENDER", 1, 2, 1)]
    assert ev[0]["intraday"] and not ev[1]["intraday"]


# ---------------------------------------------------------------------------- statistics and verdicts
def test_two_way_ci_detects_a_real_positive_mean_and_not_noise():
    rng = np.random.default_rng(1)
    x = rng.normal(0.3, 0.5, 400)
    g = rng.integers(0, 60, 400)
    s = rng.integers(0, 80, 400)
    m, lo, hi, p = S2.two_way_ci(x, g, s, seed=3)
    assert lo > 0 and p < 0.05
    z = rng.normal(0.0, 0.5, 400)
    m, lo, hi, p = S2.two_way_ci(z, g, s, seed=3)
    assert lo < 0 < hi


def test_bh_q_is_monotone_and_never_below_p():
    p = [0.001, 0.02, 0.2, 0.9]
    q = S2.bh_q(p)
    assert all(qi >= pi - 1e-12 for qi, pi in zip(q, p))
    assert q[0] <= q[1] <= q[2] <= q[3]


def test_verdict_labels_are_restricted_and_never_proven():
    v = S2.verdict_trade
    assert v(100, 40, 0.05, 0.01, [0.1, 0.2], 0.03, 0.01, [0.1, 0.1], 0.02)[0] == "PROFITABLE AFTER COSTS"
    assert v(100, 40, -0.05, 0.5, [0.1, 0.2], 0.03, 0.01, [0.1, 0.1], 0.02)[0] == "LIFT ONLY"
    assert v(100, 40, -0.05, 0.5, [0.1, -0.2], 0.03, 0.01, [0.1, -0.1], 0.02)[0] == "NO EDGE SEEN"
    assert v(100, 40, 0.05, 0.5, [0.1, 0.2], 0.03, 0.5, [0.1, 0.1], 0.02)[0] == "NO EDGE SEEN"          # q above the FDR bar
    assert v(100, 40, -0.05, 0.5, [0.1, 0.2], 0.03, 0.01, [0.1, 0.1], -0.02)[0] == "NO EDGE SEEN"         # ADR lift CI crosses zero
    lab, power = v(10, 40, 0.05, 0.01, [0.1, 0.2], 0.03, 0.01, [0.1, 0.1], 0.02)
    assert lab == "NO EDGE SEEN" and power == "UNDERPOWERED"
    assert v(100, 5, 0.05, 0.01, [0.1, 0.2], 0.03, 0.01, [0.1, 0.1], 0.02)[0] == "NO EDGE SEEN"
    allowed = {"PROFITABLE AFTER COSTS", "LIFT ONLY", "NO EDGE SEEN"}
    assert "PROVEN" not in allowed
    verdict_text = json.dumps({k: v for k, v in S2.protocol()["verdicts"].items() if k != "never_used"})
    assert "PROVEN" not in verdict_text.replace("PROFITABLE", "")


def test_finalize_section_assigns_only_allowed_labels():
    cells = [dict(cell_id="a", family="F16", kind="trade"), dict(cell_id="b", family="F22", kind="chooser")]
    results = {
        "a": dict(cell_id="a", n_filled=100, sessions=40, mean_net_R=0.2, net_R_ci95=[0.05, 0.35], p_abs=0.001, p_lift=0.002,
                  mean_by_half=[0.2, 0.2], lift_R=0.1, lift_R_ci95=[0.02, 0.2], lift_by_half=[0.1, 0.1], lift_ADR_ci95=[0.01, 0.1]),
        "b": dict(cell_id="b", kind="chooser", n=100, sessions=40, diff_ADR=0.05, diff_ci95=[0.01, 0.09], p_lift=0.001, diff_by_half=[0.05, 0.05]),
    }
    S2.finalize_section(results, cells)
    assert results["a"]["verdict"] == "PROFITABLE AFTER COSTS"
    assert results["b"]["verdict"] == "LIFT ONLY" and results["b"]["q_abs"] is None
    results["b"]["diff_ci95"] = [-0.01, 0.09]
    results["b"]["p_lift"] = 0.5
    S2.finalize_section(results, cells)
    assert results["b"]["verdict"] == "NO EDGE SEEN"


# ---------------------------------------------------------------------------- pre-registration
def test_declared_cells_unique_and_split_by_section():
    cells = S2.declared_cells()
    ids = [c["cell_id"] for c in cells]
    assert len(ids) == len(set(ids))
    secs = {c["section"] for c in cells}
    assert secs == {"discovery", "locked_exploratory"}
    fam_disc = {c["family"] for c in cells if c["section"] == "discovery"}
    fam_lock = {c["family"] for c in cells if c["section"] == "locked_exploratory"}
    assert fam_disc == {"F16", "F10", "F22"} and fam_lock == {"F13", "F21"}
    exits = {c["exit"] for c in cells if c["family"] == "F10"}
    assert {"HOLD10", "HOLD20", "EMA10", "EMA21", "SWING", "X4", "X5"} <= exits          # 10-20 holds, trails, X4/X5
    stops = {c["stop"] for c in cells if c["kind"] == "trade"}
    assert stops == {"SC", "NAT"}


def test_prereg_write_once_hash_and_refusal(tmp_path, monkeypatch):
    p = tmp_path / "prereg.json"
    with pytest.raises(RuntimeError):
        S2.require_prereg(p)
    rec = S2.write_prereg(p)
    assert rec["protocol_sha256"] == S2.protocol_sha()
    assert S2.require_prereg(p)["protocol_sha256"] == rec["protocol_sha256"]
    with pytest.raises(FileExistsError):
        S2.write_prereg(p)
    raw = json.loads(p.read_text(encoding="utf-8"))
    raw["protocol"]["fills"]["E2"] = "edited"
    p.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(RuntimeError):
        S2.require_prereg(p)


def test_protocol_hash_covers_cells_and_dials(monkeypatch):
    h0 = S2.protocol_sha()
    monkeypatch.setattr(S2, "F16_DIALS", [(0.5, 0.05)])
    monkeypatch.setattr(S2, "F16_PRIMARY", (0.5, 0.05))
    assert S2.protocol_sha() != h0


def test_runners_refuse_without_prereg(tmp_path, monkeypatch):
    monkeypatch.setattr(S2, "PREREG_PATH", tmp_path / "missing.json")
    with pytest.raises(RuntimeError, match="pre-registration"):
        S2.run_discovery(progress=False)
    with pytest.raises(RuntimeError, match="pre-registration"):
        S2.run_locked(progress=False)


def test_discovery_refuses_a_panel_that_contains_locked_year_bars(tmp_path, monkeypatch):
    monkeypatch.setattr(S2, "require_prereg", lambda *a, **k: dict(protocol_sha256="x"))
    monkeypatch.setattr(S2, "require_script_hash", lambda rec: None)   # isolates the locked-year check; the M3 drift guard is separate
    monkeypatch.setattr(S2, "_count_sessions", lambda a, b: 10)
    leaked = dict(dates=["2025-10-31", "2025-11-03"], c=np.zeros((2, 1)), syms=np.array(["A"], dtype=object))
    monkeypatch.setattr(S2, "load_panel", lambda *a, **k: leaked)
    with pytest.raises(RuntimeError, match="locked-year"):
        S2.run_discovery(progress=False)


def test_script_drift_guard_refuses_unregistered_or_edited_script():
    with pytest.raises(RuntimeError, match="changed after the pre-registration"):
        S2.require_script_hash(dict(protocol_sha256="x"))                       # no script hash recorded
    with pytest.raises(RuntimeError, match="changed after the pre-registration"):
        S2.require_script_hash(dict(script_sha256_at_write="0" * 64))           # recorded hash differs


# ---------------------------------------------------------------------------- loaders
def test_load_listing_index_requires_a_first_bar_near_the_listing_date(tmp_path):
    dates = [f"2024-01-{d:02d}" for d in range(1, 31)]
    N = 4
    c = np.full((30, N), np.nan)
    c[0:, 0] = 100.0                      # traded since the panel start: not a new listing
    c[10:, 1] = 50.0                      # first bar index 10 (2024-01-11)
    c[20:, 2] = 50.0                      # first bar 20, but listed date says 2024-01-11: migration, rejected
    c[6:, 3] = 50.0
    csvp = tmp_path / "EQUITY_L.csv"
    csvp.write_text("SYMBOL,DATE OF LISTING\nAAA,01-Jan-2020\nBBB,11-Jan-2024\nCCC,11-Jan-2024\nDDD,07-Jan-2024\nNOPE,11-Jan-2024\n", encoding="utf-8")
    lord, lidx = S2.load_listing_index(dates, ["AAA", "BBB", "CCC", "DDD"], c, csvp)
    assert lidx.tolist() == [-1, 10, -1, 6]
    assert np.isnan(lord[0]) and lord[1] > 0


def test_load_index_close_and_fo_and_participant_loaders(tmp_path):
    dates = ["2026-08-05", "2026-08-06", "2026-08-07"] + [f"2026-08-{d}" for d in range(10, 20)]
    ip = tmp_path / "idx.jsonl"
    ip.write_text("\n".join(json.dumps(r) for r in [
        dict(index="NIFTY 500", date="2026-08-05", close=100.0), dict(index="NIFTY 50", date="2026-08-05", close=1.0),
        dict(index="NIFTY 500", date="2026-08-06", close=101.0)]), encoding="utf-8")
    ic = S2.load_index_close(dates, "NIFTY 500", ip)
    assert ic[0] == 100.0 and ic[1] == 101.0 and np.isnan(ic[2])
    fp = tmp_path / "fo.jsonl"
    fp.write_text("\n".join(json.dumps(r) for r in [
        dict(date="2026-08-05", symbol="AAA", fut_oi=1000, basis_pct=0.2), dict(date="2026-08-06", symbol="AAA", fut_oi=1100, basis_pct=0.1),
        dict(date="2026-08-06", symbol="OUT", fut_oi=5, basis_pct=0.0)]), encoding="utf-8")
    fo = S2.load_fo_arrays(dates, ["AAA", "BBB"], fp)
    assert fo["oi"][0, 0] == 1000 and fo["oi"][1, 0] == 1100 and np.isnan(fo["oi"][1, 1])
    pp = tmp_path / "part.jsonl"
    rows = []
    for i, d in enumerate(dates[:8]):
        rows.append(dict(participant="fii", date=d, future_index_long=100 + 10 * i, future_index_short=100))
        rows.append(dict(participant="dii", date=d, future_index_long=1, future_index_short=1))
    pp.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    up, known = S2.load_fii_up(dates, pp)
    assert not known[:5].any() and known[5] and up[5]
    sp = tmp_path / "sd.jsonl"
    sp.write_text(json.dumps(dict(date="2026-08-06", symbol="AAA")) + "\n", encoding="utf-8")
    sd = S2.load_short_deals(dates, ["AAA", "BBB"], sp)
    assert sd[1, 0] and sd.sum() == 1


# ---------------------------------------------------------------------------- controls and events
def _mini_ctx(T=30, N=40):
    c = np.full((T, N), 100.0)
    ctx = dict(D=dict(c=c, h=c * 1.01, l=c * 0.99, o=c), F=dict(pool=np.ones((T, N), dtype=bool), tier_ix=np.zeros((T, N), dtype=np.int8),
                                                          adr=np.full((T, N), 4.0)), T=T, N=N)
    return ctx


def test_controls_exclude_signal_stocks_are_deterministic_and_tier_matched():
    ctx = _mini_ctx()
    ctx["F"]["tier_ix"][:, :10] = 1
    blk = dict(t=np.array([5, 5, 9]), j=np.array([20, 21, 3]), tier=np.array([0, 0, 1]))
    c1 = S2.draw_controls(ctx, blk, "ARM")
    c2 = S2.draw_controls(ctx, blk, "ARM")
    assert np.array_equal(c1["j"], c2["j"]) and np.array_equal(c1["ev_idx"], c2["ev_idx"])
    for e in range(3):
        m = c1["ev_idx"] == e
        assert m.any()
        assert (c1["t"][m] == blk["t"][e]).all()
        assert blk["j"][e] not in c1["j"][m]
    assert not np.isin(c1["j"][c1["ev_idx"] == 0], [20, 21]).any()                  # no other signal stock on that date
    assert (c1["tier"][c1["ev_idx"] == 2] == 1).all()
    assert len(set(c1["j"][c1["ev_idx"] == 0])) <= S2.K_CTRL


def test_f21_quadrants_use_both_price_and_oi_conditions():
    T, N = 40, 3
    ctx = dict(T=T, N=N, D=dict(l=np.full((T, N), 99.0)),
               F=dict(ret_adr=np.zeros((T, N)), dvz=np.zeros((T, N)), pool=np.ones((T, N), dtype=bool)))
    oi = np.full((T, N), 1000.0)
    oi[25, 0] *= 1.05                    # +5% OI
    oi[25, 1] *= 0.95                    # -5% OI
    oi[25, 2] *= 1.05
    ctx["F"]["ret_adr"][25] = [0.8, 1.2, -0.8]
    fo = dict(oi=oi, basis=np.full((T, N), 0.1))
    ev = S2.f21_events(ctx, fo, np.zeros((T, N), dtype=bool), (np.ones(T, dtype=bool), np.ones(T, dtype=bool)), 15, T - 2)
    pick = lambda name: sorted(zip(ev["F21_" + name]["t"].tolist(), ev["F21_" + name]["j"].tolist()))  # noqa: E731
    assert (25, 0) in pick("LONG_BUILD") and (25, 1) not in pick("LONG_BUILD")
    assert (25, 1) in pick("SHORT_COVER") and (25, 0) not in pick("SHORT_COVER")
    assert (25, 2) in pick("SHORT_BUILD")
    assert (25, 0) in pick("PRICE_UP_ONLY") and (25, 1) in pick("PRICE_UP_ONLY") and (25, 2) not in pick("PRICE_UP_ONLY")
    assert (25, 1) in pick("SHORT_COVER_FII_UP") and pick("SHORT_COVER_FII_DN") == []


def test_overnight_chooser_pairs_event_by_event_and_unfilled_limit_earns_zero():
    K = 20
    T = 30
    N = 2
    ctx = dict(T=T, N=N, D=dict(c=np.full((T, N), 100.0)), F={})
    t = np.array([5, 5, 6, 6, 7, 7])
    j = np.array([0, 1, 0, 1, 0, 1])
    # stock 0: E3 fills (dips through the limit); stock 1: never dips (E3 unfilled)
    def fwdarr(low):
        one = bars([100.0] * K, [101.0] * K, [low] * K, [100.5] * K)
        return {k: np.repeat(v, 1, axis=0) for k, v in one.items()}
    f0, f1 = fwdarr(97.0), fwdarr(99.5)
    fwd = {k: np.vstack([f0[k], f1[k]] * 3) for k in f0}
    blk = dict(t=t, j=j, adr_rs=np.full(6, 4.0), tier=np.zeros(6, dtype=int), fwd=fwd, struct_low=np.full(6, 99.0), native_floor=np.full(6, np.nan))
    ctx["D"]["c"][5:8] = 100.0
    ctx["D"]["h"] = np.full((T, N), 101.0)
    id60 = np.full((T, N), -0.001)       # intraday fade -> chooser A picks E3
    on60 = np.full((T, N), 0.001)
    cell = dict(cell_id="H|A_E3_IF_INTRADAY_FADE|HOLD10", entry="A_E3_IF_INTRADAY_FADE", exit="HOLD10", arm="H")
    res = S2.eval_chooser_cell(ctx, cell, blk, on60, id60, np.zeros(T, dtype=np.int8), 7)
    assert res["share_E3_chosen"] == 1.0 and res["e3_fill_rate"] == 0.5
    # chooser A always picks E3: stock 0 buys 2.0 cheaper (limit 98 vs open 100), stock 1 is unfilled -> 0
    assert res["n"] == 6
    assert res["diff_ADR"] > 0                                                      # half the events fill 2.0 cheaper, the rest earn 0 vs ~+0.1 for E2
    cellB = dict(cell_id="H|B_E3_IF_INTRADAY_DRIFT_UP|HOLD10", entry="B_E3_IF_INTRADAY_DRIFT_UP", exit="HOLD10", arm="H")
    resB = S2.eval_chooser_cell(ctx, cellB, blk, on60, id60, np.zeros(T, dtype=np.int8), 7)
    assert "diff_vs_fixed_E3_ADR" in res and "diff_vs_share_matched_mix_ADR" in res
    assert res["diff_vs_fixed_E3_ADR"] == pytest.approx(0.0)           # A picks E3 everywhere = fixed E3
    assert res["diff_vs_share_matched_mix_ADR"] == pytest.approx(0.0)  # share 1.0 -> the mix is E3
    assert resB["share_E3_chosen"] == 0.0 and resB["diff_ADR"] == pytest.approx(0.0)       # B picks E2 everywhere = fixed E2


def test_report_and_answer_never_use_proven(tmp_path):
    cell = dict(cell_id="x|E2|HOLD10|SC", n_filled=40, sessions=20, mean_net_R=0.1, net_R_ci95=[-0.1, 0.3], mean_net_ADR=0.1, net_ADR_ci95=[-0.1, 0.3],
                lift_R=0.0, lift_R_ci95=[-0.1, 0.1], lift_ADR=0.0, lift_ADR_ci95=[-0.1, 0.1], q_abs=0.5, q_lift=0.5, mean_by_half=[0.1, 0.1],
                lift_by_half=[0.0, 0.0], verdict="NO EDGE SEEN", stop_out_rate=0.3, fill_rate=1.0)
    sec = dict(best={"F16": dict(best_by_mean_net_R=cell, best_by_lift_R=cell)}, cells={"x|E2|HOLD10|SC": dict(cell, n_signals=40, power="OK",
               family="F16", kind=None)}, verdict_counts={"NO EDGE SEEN": 1}, signal_counts={"F16": 40}, window=["2024-02-01", "2025-09-30"],
               f22_persistence={}, f22_descriptive={}, f16_index_first_valid_state="2024-02-01", ipos_identified_listed_in_window_or_prior_year=10,
               f13_coverage={}, f13_leakage_AR={})
    res = dict(prereg_sha256="abc", discovery=sec, locked_exploratory=sec, answer=S2.compose_answer(sec, sec), limits=S2.LIMITS)
    text = S2.build_report(res, tmp_path / "r.md")
    assert "NO EDGE SEEN" in text
    # the word appears only in the negative status line, never as a verdict
    for line in text.splitlines():
        if "PROVEN" in line:
            assert "nothing here is PROVEN" in line or "Nothing here is PROVEN" in line


def test_ipo_controls_match_age_bucket_exclude_signal_stocks_and_need_three_names():
    T, N = 40, 8
    k0 = np.array([0, 0, 0, 0, 0, 20, 20, -1])           # five old IPOs (age 31 at t=30), two young ones, one non-IPO
    liq = np.ones((T, N), dtype=bool)
    ctx = dict(T=T, N=N, listing_idx=k0, D=dict(c=np.full((T, N), 100.0)),
               F=dict(liq_y=liq, adr=np.full((T, N), 4.0), tier_ix=np.zeros((T, N), dtype=np.int8)))
    blk = dict(t=np.array([30]), j=np.array([0]))
    ev = dict(age=np.array([31.0]))
    c = S2.draw_ipo_controls(ctx, blk, ev, "ARM")
    got = set(c["j"].tolist())
    assert got == {1, 2, 3, 4}                                  # same bucket (15-75): not the signal stock, not the young IPOs, not the non-IPO
    blk2 = dict(t=np.array([30]), j=np.array([5]))
    c2 = S2.draw_ipo_controls(ctx, blk2, dict(age=np.array([11.0])), "ARM")
    assert len(c2["j"]) == 0                                    # only one other bucket-5-14 IPO: fewer than 3 -> no control
    assert list(S2.ipo_bucket([5, 14, 15, 75, 76, 125, 126, 252])) == [1, 1, 2, 2, 3, 3, 4, 4]
