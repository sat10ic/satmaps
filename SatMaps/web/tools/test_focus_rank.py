import json, os
from datetime import date, timedelta
from focus_rank import (focus_order, simple_volume_history, path_linearity,
                        tight_close_run, quality_decision, selection_decision,
                        high_volume_history)

def test_legacy_generated_payload_without_selection_fails_closed():
    rows = [dict(s="OLD", light="READY", status="Trigger tomorrow", rr=99,
                 cushion=1, stopAdr=1, adrmax=10)]
    assert focus_order(rows, 5) == []

def test_forming_wide_stop_does_not_lead():
    rows = rank_row(
        dict(s="THERMAX", light="WATCH", status="Forming", score=36.7, cushion=1.2, stopAdr=1.59, rr=5.17),
        dict(s="PETRONET", light="READY", status="Trigger tomorrow", score=57.0, cushion=0.85, stopAdr=1.27, rr=4.32),
        dict(s="MMFL", light="READY", status="Trigger tomorrow", score=80, cushion=0.3, stopAdr=0.65, rr=5.85),
    )
    assert focus_order(rows, 5) == ["PETRONET"]

def test_cap_and_ready_order():
    rows = rank_row(
        dict(s="SYRMA", light="READY", status="Trigger tomorrow", score=93.6, cushion=0.76, stopAdr=0.93, rr=4.31),
        dict(s="PETRONET", light="READY", status="Trigger tomorrow", score=57.0, cushion=0.85, stopAdr=1.27, rr=4.32),
        dict(s="MOTISONS", light="READY", status="Trigger tomorrow", score=70, cushion=0.61, stopAdr=0.98, rr=4.08),
    )
    assert focus_order(rows, 2) == ["SYRMA", "MOTISONS"]

def test_dull_range_does_not_lead_on_reward():
    rows = rank_row(
        dict(s="PETRONET", light="READY", status="Trigger tomorrow", score=57, cushion=0.85, stopAdr=1.27, rr=4.32, adrmax=4.41, themeSeg=0, straighter=0.8, volChar=0),
        dict(s="SYRMA", light="READY", status="Trigger tomorrow", score=93, cushion=0.76, stopAdr=0.93, rr=4.31, adrmax=8.17, themeSeg=2, straighter=9.5, volChar=1),
    )
    assert focus_order(rows, 5) == ["SYRMA"]


def test_simple_volume_uses_close_vs_previous_close_not_candle_color():
    rows = [bar(i, close=100 + i, open_=110, volume=10) for i in range(50)]
    rows[-4] = bar(46, close=149, volume=10)
    rows[-3] = bar(47, close=147, open_=150, volume=10)
    rows[-2] = bar(48, close=149, volume=10)
    rows[-1] = bar(49, close=150, open_=170, volume=21)
    result = simple_volume_history(rows)[-1]
    assert result["up"] is True
    assert result["bullPP"] is True
    assert result["dry"] is False


def test_simple_volume_average_includes_current_bar_and_dry_boundary():
    rows = [bar(i, volume=100) for i in range(49)]
    rows.append(bar(49, volume=25))
    result = simple_volume_history(rows)[-1]
    assert result["avg50"] == 98.5
    assert result["dry"] is False

    rows[-1] = bar(49, volume=19.6)
    assert simple_volume_history(rows)[-1]["dry"] is True


def test_simple_volume_prior_ten_excludes_current_and_needs_opposite_color():
    rows = [bar(i, close=100 if i % 2 == 0 else 99, volume=10) for i in range(50)]
    rows[-2] = bar(48, close=99, volume=10)
    rows[-1] = bar(49, close=100, volume=11)
    assert simple_volume_history(rows)[-1]["bullPP"] is True

    rows = [bar(i, close=100 + i, volume=10) for i in range(50)]
    rows[-1] = bar(49, close=200, volume=100)
    assert simple_volume_history(rows)[-1]["bullPP"] is False


def test_simple_volume_no_opposite_bars_and_short_history_are_unknown_false():
    rows = [bar(i, close=100 + i, volume=10) for i in range(12)]
    snapshot = simple_volume_history(rows)[-1]
    assert snapshot["bullPP"] is False
    assert snapshot["bearPP"] is False
    assert snapshot["avg50"] is None
    assert simple_volume_history(rows[:9])[-1]["bullPP"] is False


def test_simple_volume_blue_streak_counts_raw_bull_pp_even_when_dry():
    rows = [bar(i, close=100 + i, volume=100) for i in range(47)]
    rows[-2] = bar(45, close=146, volume=100)
    rows[-1] = bar(46, close=145, open_=150, volume=0)
    rows.extend([bar(47, close=150, volume=100),
                 bar(48, close=151, volume=100), bar(49, close=152, volume=1)])
    snapshots = simple_volume_history(rows)
    assert snapshots[-1]["dry"] is True
    assert snapshots[-1]["bullPP"] is True
    assert snapshots[-1]["blueStreak"] is True


def test_simple_volume_rejects_malformed_rows():
    try:
        simple_volume_history([{"d": "2026-01-01", "o": 1, "c": 2}])
    except ValueError:
        pass
    else:
        raise AssertionError("volume history with missing volume must be rejected")


def test_path_linearity_uses_up_to_60_changes_and_requires_positive_net_move():
    up = path_linearity([100 + i for i in range(61)])
    assert up["window"] == 60 and up["ratio"] == 1.0 and up["positive"] is True
    assert path_linearity([100 + i for i in range(19)])["status"] == "UNKNOWN"
    assert path_linearity([100 - i for i in range(21)])["positive"] is False


def test_tight_close_run_uses_leaders_tolerance_and_three_close_minimum():
    assert tight_close_run([100, 101, 100.5], 1.0)["run"] == 3
    assert tight_close_run([100, 102, 99], 1.0)["run"] == 1


def test_quality_gate_requires_every_metric_and_rr_cannot_rescue_failure():
    row = quality_row()
    row["rr"] = 100
    row["volumeEvents"] = []   # a real quality failure (no participation), not the retired path floor
    assert quality_decision(row)["eligible"] is False
    assert selection_decision(row)["status"] == "REJECTED"


def test_quality_unknown_and_ready_are_session_bound():
    row = quality_row()
    row["sourceCurrent"] = False
    assert selection_decision(row)["status"] == "UNKNOWN"
    row = quality_row()
    assert selection_decision(row)["status"] == "READY"


def test_quality_treats_negative_path_as_a_choppy_label_and_nonfinite_metrics_as_unknown():
    row = quality_row()
    row["efficiency"] = path_linearity([200 - i for i in range(21)])
    d = quality_decision(row)
    assert d["status"] == "QUALIFIED" and d["metrics"]["pathEfficiency"] == "choppy"
    for field, value in (("adrmax", float("nan")), ("cushion", float("inf")), ("stopAdr", float("nan")), ("rr", float("inf"))):
        bad = quality_row(); bad[field] = value
        assert selection_decision(bad)["eligible"] is False


def test_quality_rejects_nonfinite_supplied_path_and_tightness():
    import json
    row = quality_row(); row["efficiency"] = dict(status="KNOWN", ratio=float("nan"), window=20, positive=True)
    decision = quality_decision(row)
    assert decision["status"] == "QUALIFIED" and decision["metrics"]["pathEfficiency"] == "unknown"   # a label, not a gate
    json.dumps(decision, allow_nan=False)
    row = quality_row(); row["tightness"] = dict(status="KNOWN", run=3, tolerance=float("inf"))
    decision = quality_decision(row)
    assert decision["status"] == "UNKNOWN"
    json.dumps(decision, allow_nan=False)


def test_quality_needs_recent_participation_and_never_fills_cap():
    bad = quality_row(); bad["volumeEvents"] = []
    assert quality_decision(bad)["eligible"] is False
    assert focus_order([dict(s="A", selection=selection_decision(bad), rr=100)], 5) == []


def test_high_volume_priority_and_full_window_coverage():
    rows = [bar(i, open_=9, close=10, volume=10) for i in range(250)]
    rows.extend([bar(250, open_=9, close=10, volume=11), bar(251, open_=9, close=10, volume=11)])
    events = high_volume_history(rows)
    assert events[250]["label"] == "HVQ63"  # 252-session window is not full yet.
    assert events[251]["label"] == "HVY252"  # annual window outranks quarterly.
    assert high_volume_history(rows, history_complete=True)[251]["label"] == "HVE"


def test_high_volume_upday_uses_candle_close_vs_open_and_positive_volume():
    rows = [bar(i, open_=10, close=9, volume=1) for i in range(252)]
    rows[-1] = bar(251, open_=11, close=10, volume=2)
    assert high_volume_history(rows)[-1]["label"] is None


def quality_row():
    return dict(sourceCurrent=True, adrmax=7.0, efficiency=path_linearity([100 + i for i in range(21)]),
                closes=[100, 101, 100.5, 100.6], adr=1.0, volumeEvents=[{"d": "2026-10-10", "type": "bullPP"}],
                session="2026-10-10", volumeCoverage=True,
                status="Trigger tomorrow", light="READY", rr=2.0,
                cushion=0.8, stopAdr=1.0, s="A")


def rank_row(*rows):
    for row in rows:
        good = row.get("status") in ("Breakout today", "Trigger tomorrow", "Tightening", "Forming") and row.get("light") == "READY" and row.get("cushion", 0) >= .5 and row.get("stopAdr", 99) <= 1.5 and row.get("rr") is not None and row.get("adrmax", 6) >= 6
        row["selection"] = dict(status="READY" if good else "WATCH", eligible=good,
                                quality={"metrics": {"efficiency": {"ratio": 1}, "volumeEvents": [1], "tightness": {"run": 3}}})
    return list(rows)


def bar(day, *, open_=100, close=None, volume=10):
    close = close if close is not None else open_
    return {"d": (date(2026, 1, 1) + timedelta(days=day)).isoformat(), "o": open_,
            "h": max(open_, close) + 1, "l": min(open_, close) - 1,
            "c": close, "v": volume}


def test_the_adr_level_is_a_label_and_only_the_expansion_ratio_rejects():
    # absolute ADRMAX floor retired: a quiet 3% ADRMAX name passes when today's ADR is 2% (1.5x expansion)
    row = quality_row(); row['adrmax'] = 3.0; row['adr20'] = 2.0
    decision = quality_decision(row)
    assert decision['status'] == 'QUALIFIED', decision
    assert decision['metrics']['adrProfile'] == 'normal-range'
    assert decision['metrics']['adrExpansion'] == 1.5
    # the relative floor still fails a name already running at its usual heat
    row = quality_row(); row['adrmax'] = 2.0; row['adr20'] = 3.0
    decision = quality_decision(row)
    assert decision['status'] == 'REJECTED'
    assert 'expansion' in decision['reasons'][0] or 'ADRMAX 2%' in decision['reasons'][0]
    # no ADR20 at all stays fail-closed (UNKNOWN), never a silent pass
    row = quality_row(); row.pop('adr', None)
    assert quality_decision(row)['status'] == 'UNKNOWN'


def test_no_adr20_falls_back_to_the_legacy_adr_field():
    row = quality_row(); row['adrmax'] = 7.0; row['adr'] = 3.5
    assert quality_decision(row)['metrics']['adrExpansion'] == 2.0


def test_focus_order_ranks_by_alpha_rank_then_room():
    rows = rank_row(
        dict(s='BIGADR', light='READY', status='Trigger tomorrow', score=90, cushion=1, stopAdr=1.0, rr=4, adrmax=12),
        dict(s='ALPHATOP', light='READY', status='Trigger tomorrow', score=20, cushion=1, stopAdr=1.0, rr=2, adrmax=7),
        dict(s='ROOMY', light='READY', status='Trigger tomorrow', score=50, cushion=1, stopAdr=1.0, rr=3, adrmax=9),
    )
    by = {r['s']: r for r in rows}
    by['ALPHATOP']['softMargin'] = dict(pillars=dict(alphaRankScore=88.0))
    by['ALPHATOP']['room'] = dict(firstSupplyR=0.4, openSky=False)
    by['ROOMY']['softMargin'] = dict(pillars=dict(alphaRankScore=88.0))
    by['ROOMY']['room'] = dict(firstSupplyR=3.1, openSky=False)
    by['BIGADR']['softMargin'] = dict(pillars=dict(alphaRankScore=41.0))
    by['BIGADR']['room'] = dict(firstSupplyR=9.0, openSky=False)
    assert focus_order(rows, 3) == ['ROOMY', 'ALPHATOP', 'BIGADR']


def test_focus_order_open_sky_beats_a_measured_room_and_missing_alpha_sorts_last():
    rows = rank_row(
        dict(s='SKY', light='READY', status='Trigger tomorrow', score=10, cushion=1, stopAdr=1.0, rr=2, adrmax=7),
        dict(s='WALL', light='READY', status='Trigger tomorrow', score=99, cushion=1, stopAdr=1.0, rr=5, adrmax=7),
    )
    by = {r['s']: r for r in rows}
    by['SKY']['softMargin'] = dict(pillars=dict(alphaRankScore=60.0))
    by['SKY']['room'] = dict(firstSupplyR=None, openSky=True)
    by['WALL']['room'] = dict(firstSupplyR=1.1, openSky=False)
    assert focus_order(rows, 2) == ['SKY', 'WALL']   # WALL has no alphaRankScore -> 0


def test_path_efficiency_is_a_label_and_never_rejects_wave2d():
    """Wave 2d: the 0.314 path floor no longer hard-rejects (PETRONET failed it on all 192 sessions of 2026)."""
    from focus_rank import path_label, STRAIGHTNESS_FLOOR
    smooth = quality_row()
    assert quality_decision(smooth)["metrics"]["pathEfficiency"] == "smooth"
    for ratio, window, positive, label in ((0.05, 40, True, "choppy"), (-0.4, 40, False, "choppy"),
                                           (0.314, 40, True, "smooth"), (0.313, 40, True, "choppy"),
                                           (0.9, 10, True, "unknown"), (None, 40, True, "unknown")):
        row = quality_row()
        row["efficiency"] = dict(status="KNOWN", ratio=ratio, window=window, positive=positive)
        d = quality_decision(row)
        assert d["metrics"]["pathEfficiency"] == label == path_label(row["efficiency"])
        assert d["status"] == "QUALIFIED" and d["eligible"] is True, (ratio, d["reasons"])
        assert not any("not positive" in r or "path efficiency is unknown" in r for r in d["reasons"])
        assert selection_decision(row)["status"] == "READY"
    unknown = quality_row(); unknown["efficiency"] = dict(status="UNKNOWN", window=5, ratio=None, positive=None)
    assert quality_decision(unknown)["metrics"]["pathEfficiency"] == "unknown"
    assert path_label(None) == "unknown" and STRAIGHTNESS_FLOOR == 0.314


def test_path_label_reads_the_stored_metrics_where_window_is_a_float():
    """selection.quality.metrics.efficiency is json_safe_metric output (window 60.0), which shared_selection feeds back to path_label."""
    row = quality_row()
    row["efficiency"] = path_linearity([100 + i * (1 if i % 2 else -0.9) for i in range(61)])
    stored = quality_decision(row)["metrics"]["efficiency"]
    assert isinstance(stored["window"], float)
    from focus_rank import path_label
    assert path_label(stored) == quality_decision(row)["metrics"]["pathEfficiency"] != "unknown"
    assert path_label(dict(stored, window=60.5)) == "unknown" and path_label(dict(stored, window=True)) == "unknown"
