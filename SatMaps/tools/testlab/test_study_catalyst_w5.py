"""Unit tests for the Phase 2 Catalyst Study v2 (EGE_W5 rework, attr-satmaps-w5-rework-20261101-001).

Every test calls the production function in study_catalyst_w5 (no re-implemented copies of the logic).

  1. Point-in-time reaction mapping (eff_session on published_at)
  2. DPC 6 reaction classes (classify_reaction) incl. the gap-vs-ADR rule
  3. APOLLO decline label and size (apollo_label / apollo_size)
  4. Pre-registration hash verification (tampered protocol raises RuntimeError)
  5. Script-drift guard (require_script_hash refuses unless allowed)
  6. F&O auction mask (auction_mask)
  7. Stop is a floor on distance (structural_stop never caps)
  8. Matched control stop uses the event's ADR distance (matched_control_stop)
  9. EMA21 trail starts on day 3 with no day-2 choke (simulate_trades)
 10. Swing-low trail starts on day 3 with no day-2 choke (simulate_trades)
 11. Trail exits refuse to run without forward lows and EMA values
 12. BH q-values cover every p-value and are never below p
 13. Empty APOLLO sample gives UNDERPOWERED
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

import study_catalyst_w5 as W5


def test_pit_earnings_mapping():
    """Point-in-time reaction mapping: During/Pre on the same session, After (after 15:30) and Holiday on the next session."""
    dates = ["2026-05-04", "2026-05-05", "2026-05-06", "2026-05-07", "2026-05-08"]
    assert W5.eff_session(dates, "2026-05-05T14:30:00") == 1
    assert W5.eff_session(dates, "2026-05-05T08:45:00") == 1
    assert W5.eff_session(dates, "2026-05-05T18:00:00") == 2
    assert W5.eff_session(dates, "2026-05-09T12:00:00") == 5


def test_reaction_classification():
    """DPC 6 / section 5.2: gap EP needs gap >= 2.5 and >= 1 ADR; burst needs gap < 2.5 and move >= 2 ADR."""
    gap_pct = np.array([4.2, 1.2, 1.0, 2.6])
    adr_pct = np.array([2.0, 2.0, 2.0, 3.0])
    o_gt_h10 = np.array([True, False, False, True])
    run10 = np.array([8.0, 9.0, 5.0, 8.0])
    c_gt_o = np.array([True, True, True, True])
    dcr = np.array([0.75, 0.82, 0.60, 0.80])
    v = np.array([3.5, 4.1, 2.0, 3.5])
    vmed = np.array([1.0, 1.0, 1.0, 1.0])
    move_adr = np.array([2.1, 2.4, 1.3, 2.2])
    gap_ok, burst_ok = W5.classify_reaction(gap_pct, adr_pct, o_gt_h10, run10, c_gt_o, dcr, v, vmed, move_adr)
    assert gap_ok.tolist() == [True, False, False, False]      # candidate 4: gap 2.6 < 1.0 * ADR 3.0, so not a gap EP
    assert burst_ok.tolist() == [False, True, False, False]    # candidate 4: gap 2.6 >= 2.5, so not a burst


def test_apollo_label_and_size():
    """APOLLO decline labels from the registered footprint rule, and the held share per label."""
    assert W5.apollo_label(-0.4, 0.0, 0.5, 0.2, 0.2) == "BETA_FLUSH"
    assert W5.apollo_label(-1.8, 0.0, -0.4, 0.1, -0.1) == "RETAIL_SHAKEOUT"
    assert W5.apollo_label(-2.1, 0.5, 1.2, 1.8, -0.6) == "DISTRIBUTION"
    assert W5.apollo_label(-1.5, 0.0, 0.5, 0.7, 0.2) == "MIXED"
    assert W5.apollo_size("BETA_FLUSH") == 0.5
    assert W5.apollo_size("RETAIL_SHAKEOUT") == 0.5
    assert W5.apollo_size("DISTRIBUTION") == 0.0
    assert W5.apollo_size("MIXED") == 0.0


def test_prereg_hash_verification(tmp_path: Path):
    """A tampered protocol block in the prereg file is detected and raises RuntimeError."""
    proto = W5.protocol()
    h = W5.protocol_sha(proto)
    prereg_file = tmp_path / "prereg.json"
    rec = dict(protocol_sha256=h, written_at="2026-11-01T04:00:00+05:30", protocol=proto)
    prereg_file.write_text(json.dumps(rec), encoding="utf-8")
    loaded = W5.require_prereg(prereg_file)
    assert loaded["protocol_sha256"] == h

    bad_rec = dict(rec)
    bad_proto = dict(proto)
    bad_proto["status"] = "TAMPERED"
    bad_rec["protocol"] = bad_proto
    prereg_file.write_text(json.dumps(bad_rec), encoding="utf-8")
    with pytest.raises(RuntimeError, match="hash differs"):
        W5.require_prereg(prereg_file)


def test_script_drift_refuses_unless_allowed():
    """A script that changed after registration is refused; --allow-code-drift lets it through and reports drift."""
    rec_bad = {"script_sha256_at_write": "0" * 64}
    with pytest.raises(RuntimeError, match="script hash differs"):
        W5.require_script_hash(rec_bad, allow_drift=False)
    assert W5.require_script_hash(rec_bad, allow_drift=True) is True
    rec_ok = {"script_sha256_at_write": W5.script_sha()}
    assert W5.require_script_hash(rec_ok, allow_drift=False) is False


def test_auction_mask():
    """F&O symbols on or after 2026-08-03 are masked; non-F&O symbols never are."""
    dates = ["2026-08-01", "2026-08-02", "2026-08-03", "2026-08-04"]
    syms = ["RELIANCE", "SMALLCAP_NON_FNO"]
    mask = W5.auction_mask(dates, syms, {"RELIANCE"}, "2026-08-03")
    assert mask[:, 0].tolist() == [False, False, True, True]
    assert mask[:, 1].tolist() == [False, False, False, False]


def test_structural_stop_is_floor():
    """The stop distance is at least mult * ADR. The structural low can widen the stop but never narrow it."""
    s = W5.structural_stop(100.0, 2.0, 95.0, np.nan, 1.25, False)
    assert float(s) == pytest.approx(min(97.5, 95.0 * 0.9985))
    assert 100.0 - float(s) >= 1.25 * 2.0

    s_close = W5.structural_stop(100.0, 2.0, 99.0, np.nan, 1.25, False)
    assert float(s_close) == pytest.approx(97.5)
    assert 100.0 - float(s_close) == pytest.approx(1.25 * 2.0)

    s_dep = W5.structural_stop(100.0, 2.0, 99.0, 96.0, 1.5, True)
    assert float(s_dep) == pytest.approx(96.0)


def test_matched_control_stop_same_adr_distance():
    """Control stop sits at the event's stop distance in ADR units on the control's own entry and ADR."""
    w_event = (100.0 - 97.0) / 2.0          # event: 1.5 ADR distance
    ctrl = W5.matched_control_stop(50.0, 1.0, w_event)
    assert float(ctrl) == pytest.approx(48.5)
    assert (50.0 - float(ctrl)) / 1.0 == pytest.approx(w_event)


def _trail_arrays(low_days, high_days, open_days, close_days):
    M, K = 1, 20
    O = np.full((M, K), 100.0)
    H = np.full((M, K), 100.5)
    L = np.full((M, K), 99.5)
    C = np.full((M, K), 100.0)
    S5 = np.full((M, K), 100.0)
    for k, val in enumerate(open_days):
        O[0, k] = val
    for k, val in enumerate(high_days):
        H[0, k] = val
    for k, val in enumerate(low_days):
        L[0, k] = val
    for k, val in enumerate(close_days):
        C[0, k] = val
    return O, H, L, C, S5


def test_ema21_trail_starts_day3_no_choke():
    """EMA21 trail: day 2 is not stopped by an EMA that sits above the day-2 low; day 3 stops at the EMA."""
    O, H, L, C, S5 = _trail_arrays(
        low_days=[99.5, 98.0, 98.5],     # day 2 low 98 would stop a trail that starts on day 2 (EMA 101)
        high_days=[101.0, 102.0, 100.5],
        open_days=[100.0, 100.5, 100.0],
        close_days=[100.5, 101.0, 99.8],
    )
    lx = np.full((1, 21), 99.0)
    ex = np.full((1, 21), 99.0)
    ex[0, 0] = 98.0
    ex[0, 1] = 101.0                     # would stop day 2 if the trail were active on day 2
    ex[0, 2] = 99.0
    sim = W5.simulate_trades("E2", np.array([100.0]), np.array([97.0]), np.array([2.0]), np.array([0]),
                             O, H, L, C, S5, "EMA21_TRAIL", lx=lx, ex=ex)
    assert int(sim["exit_day"][0]) == 3
    assert float(sim["exit_px"][0]) == pytest.approx(99.0)


def test_swing_low_trail_starts_day3_no_choke():
    """Swing-low trail: day 2 is not stopped by the 2-bar low; day 3 uses the lowest of the last 3 completed bars."""
    O, H, L, C, S5 = _trail_arrays(
        low_days=[99.5, 98.0, 97.9],     # day 2 low 98 would stop a 2-bar trail at 99 if it started on day 2
        high_days=[101.0, 102.0, 100.5],
        open_days=[100.0, 100.5, 100.0],
        close_days=[100.5, 101.0, 98.5],
    )
    lx = np.full((1, 21), 99.0)
    lx[0, 0] = 99.0                      # signal bar low
    lx[0, 1] = 99.5                      # day 1 low
    lx[0, 2] = 98.0                      # day 2 low
    lx[0, 3] = 97.9                      # day 3 low
    ex = np.full((1, 21), 99.0)
    sim = W5.simulate_trades("E2", np.array([100.0]), np.array([97.0]), np.array([2.0]), np.array([0]),
                             O, H, L, C, S5, "SWING_LOW_TRAIL", lx=lx, ex=ex)
    assert int(sim["exit_day"][0]) == 3
    assert float(sim["exit_px"][0]) == pytest.approx(98.0)


def test_trail_exits_need_forward_arrays():
    O, H, L, C, S5 = _trail_arrays([99.5] * 3, [101.0] * 3, [100.0] * 3, [100.0] * 3)
    with pytest.raises(ValueError, match="needs lx and ex"):
        W5.simulate_trades("E2", np.array([100.0]), np.array([97.0]), np.array([2.0]), np.array([0]),
                           O, H, L, C, S5, "EMA21_TRAIL")


def test_bh_covers_every_p_and_never_below_p():
    p = [0.01, 0.04, 0.03, 0.5, 1.0]
    q = W5.bh_fdr(p, 0.10)
    assert len(q) == len(p)
    for (qq, _), pp in zip(q, p):
        assert qq >= pp - 1e-12


def test_empty_apollo_sample_is_underpowered():
    v = W5.verdict_for(n=0, n_sess=0, mean_net=float("nan"), ci_net=(float("nan"), float("nan")), q_net=1.0,
                       h1_net=float("nan"), h2_net=float("nan"), mean_lift=float("nan"),
                       ci_lift=(float("nan"), float("nan")), q_lift=1.0, h1_lift=float("nan"), h2_lift=float("nan"),
                       mean_adr_lift=float("nan"))
    assert v == "UNDERPOWERED"
