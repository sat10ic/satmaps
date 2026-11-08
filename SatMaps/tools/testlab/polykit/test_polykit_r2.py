"""Round-2 synthetic tests: anchors, joints, the measured PREV_CLOSE check, and the teacher runner. No market data is read."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

from tools.testlab.polykit import design as D
from tools.testlab.polykit import hygiene, joints, run, teachers, trials, verdict
from tools.testlab.polykit.design import Spec

WEB = Path(__file__).resolve().parents[3] / "web" / "tools"


def _ctx_for_anchor(T=30, N=4):
    P = dict(c=np.full((T, N), 100.0), dates=[f"d{i:03d}" for i in range(T)])
    dsf = np.array([np.nan] * 5 + list(range(1, T - 4)), dtype=float)
    return dict(P=P, dsf=dsf, reclaim_stage=np.array([0.0] * T), listing=np.array([-1, 3, -1, 10]))


def test_post_flush_day_n_anchor_uses_dsf():
    ctx = _ctx_for_anchor()
    m = joints.anchor_mask("POST_FLUSH_DAY_N", 4, ctx)
    days = np.flatnonzero(m[:, 0])
    assert list(days) == [8]                       # dsf == 4 happens once
    assert m.shape == (30, 4)


def test_ipo_listing_anchor_offset_and_unlisted_excluded():
    ctx = _ctx_for_anchor()
    m = joints.anchor_mask("IPO_LISTING_DAY", 2, ctx)
    assert m[5, 1] and not m[3, 1]                 # listed on 3 -> signal day 5
    assert not m[:, 0].any() and not m[:, 2].any()  # -1 = traded at panel start or never: not anchored


def test_post_flush_reclaim_anchor():
    ctx = _ctx_for_anchor()
    ctx["reclaim_stage"][12] = 2.0
    m = joints.anchor_mask("POST_FLUSH_RECLAIM", 2, ctx)
    assert m[12].all() and m.sum() == 4


def test_results_masks_day0_intraday_and_after_close():
    dates = [f"2024-01-{d:02d}" for d in range(1, 11)]
    syms = np.array(["AAA", "BBB"], dtype=object)
    filings = {0: [(3, 3)], 1: [(3, 4)]}           # AAA: intraday filing on index 3 -> day0 3; BBB: after close -> day0 4
    d0 = joints.results_day0_mask(10, 2, filings)
    assert d0[2, 0] and d0[3, 1] and not d0[3, 0]  # signal day = day0 - 1
    v5 = joints.results_5d_mask(10, 2, filings)
    assert v5[3:8, 0].all() and not v5[8, 0] and not v5[2, 0]
    assert len(syms) == 2 and len(dates) == 10


def test_results_filings_parses_timing_and_next_session(tmp_path):
    import json
    f = tmp_path / "res.jsonl"
    rows = [dict(symbol="AAA", filing_day="2024-01-03", timing="During"),
            dict(symbol="BBB", filing_day="2024-01-03", timing="After"),
            dict(symbol="ZZZ", filing_day="2024-01-03", timing="After"),          # not in panel: ignored
            dict(symbol="AAA", filing_day="2030-01-01", timing="During")]          # outside dates: ignored
    f.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    dates = [f"2024-01-0{d}" for d in range(1, 8)]
    got = joints.results_filings(dates, np.array(["AAA", "BBB"], dtype=object), path=f)
    assert got[0] == [(2, 2)]                       # intraday: day0 = filing day
    assert got[1] == [(2, 3)]                       # after close: day0 = next session


def test_footprint_joint_class_is_from_the_real_kernel():
    T = 120
    rng = np.random.default_rng(4)
    c = 100 + np.cumsum(rng.normal(0, 1, T))
    P = dict(o=c.copy(), h=c + 1.0, l=c - 1.0, c=c, prev=np.r_[np.nan, c[:-1]], avg=c.copy(), v=np.full(T, 1e6),
             turn=np.full(T, 1e4), dq=np.full(T, 4e5))
    P = {k: v.reshape(T, 1) for k, v in P.items()}
    cls = joints.footprint_class(P, 0, T - 1)
    assert cls is None or cls in D.FOOTPRINT_CLASSES


def test_prev_close_check_counts_measured_mismatches():
    T, N = 40, 3
    rng = np.random.default_rng(8)
    c = 100 + rng.normal(0, 0.1, size=(T, N)).cumsum(axis=0)
    prev = np.vstack([np.full((1, N), np.nan), c[:-1]])          # clean: PREV_CLOSE equals the prior close
    P = dict(c=c, prev=prev.copy())
    chk = hygiene.prev_close_check(P)
    assert chk["mismatches_over_tol"] == 0 and chk["mismatch_rate"] == 0.0
    P["prev"][10, 1] = c[9, 1] * 1.2                              # one 20% jump: an ex-date-like mismatch
    P["prev"][11, 2] = c[10, 2] * 1.0005                          # within tolerance: not a mismatch
    chk2 = hygiene.prev_close_check(P)
    assert chk2["mismatches_over_tol"] == 1 and chk2["jumps_over_5pct"] == 1
    assert chk2["mismatch_rate"] == pytest.approx(1 / chk2["pairs_checked"])


def test_unadjusted_report_has_no_asserted_reading():
    P = dict(c=np.ones((5, 2)), prev=np.ones((5, 2)))
    rep = hygiene.unadjusted_jump_report(P)
    assert "prev_close_check" in rep and "UNVERIFIED" in rep["claim"]


def test_teacher_runner_only_calls_detect_in_intended_states(tmp_path, monkeypatch):
    sys.path.insert(0, str(WEB))
    from teachers.base import Setup

    calls = []

    class FakeSetup(Setup):
        teacher = "TEST"
        setup_id = "FAKE_CHOPPY_ONLY"
        intended_states = ("CHOPPY",)
        intended_phases = None
        mechanism = "test"
        exit_policy = "test"
        horizon = 3
        disabled_reason = None

        def detect(self, s, m):
            calls.append(m.router)
            c = float(s.c[-1])
            if len(s.c) % 7 != 0:
                return None

            class Sig:
                trigger = c
                stop = c * 0.97
            return Sig()

    monkeypatch.setattr(teachers, "_teacher_setups", lambda: {"FAKE_CHOPPY_ONLY": FakeSetup()})
    T, N = 80, 3
    rng = np.random.default_rng(3)
    close = 100 + np.cumsum(rng.normal(0, 0.5, size=(T, N)), axis=0)
    P = dict(dates=[f"d{i:03d}" for i in range(T)], syms=np.array(["A", "B", "C"], dtype=object),
             o=close.copy(), h=close + 0.5, l=close - 0.5, c=close, prev=np.vstack([np.full((1, N), np.nan), close[:-1]]),
             v=np.full((T, N), 1e5), turn=np.full((T, N), 5000.0), dq=np.full((T, N), 5e4), avg=close.copy())
    router = np.array(["CHOPPY"] * 40 + ["EXPANDING"] * 40, dtype=object)
    ctx = dict(P=P, dates=P["dates"], router=router, phase=np.array(["ROTATION"] * T, dtype=object),
               dsf=np.full(T, np.nan), liq=np.ones((T, N), bool), in_window=np.ones(T, bool),
               cellcode=np.zeros(T, np.int32), tier=np.zeros((T, N), np.int8),
               ema21=np.full((T, N), np.nan), m20=np.full((T, N), 5000.0))
    ctx["ema21"] = np.where(np.isfinite(close), close, np.nan)
    res = teachers.run_teacher_setup("FAKE_CHOPPY_ONLY", ctx, cols=[0, 1, 2], register=True,
                                     trials_path=tmp_path / "t.jsonl", pipeline_check=True)
    assert calls and set(calls) == {"CHOPPY"}      # never called in EXPANDING
    assert res["extra"]["teacher_diag"]["detect_errors"] == 0
    assert res["extra"]["exit_policy_simulated"] is False
    assert trials.read_trials(tmp_path / "t.jsonl")[0]["pipeline_check"] is True


def test_teacher_detect_errors_are_counted_not_hidden(monkeypatch):
    sys.path.insert(0, str(WEB))
    from teachers.base import Setup

    class Boom(Setup):
        teacher = "TEST"
        setup_id = "BOOM"
        intended_states = ("CHOPPY", "EXPANDING")
        intended_phases = None
        mechanism = ""
        exit_policy = ""
        horizon = 2
        disabled_reason = None

        def detect(self, s, m):
            raise RuntimeError("boom")

    setup = Boom()
    T, N = 30, 1
    P = dict(dates=[f"d{i}" for i in range(T)], syms=np.array(["A"], dtype=object), o=np.ones((T, N)), h=np.ones((T, N)) * 1.1,
             l=np.ones((T, N)) * 0.9, c=np.ones((T, N)), prev=np.ones((T, N)), v=np.ones((T, N)))
    ctx = dict(P=P, router=np.array(["CHOPPY"] * T, dtype=object), phase=np.array(["ROTATION"] * T, dtype=object),
               dsf=np.full(T, np.nan), liq=np.ones((T, N), bool), in_window=np.ones(T, bool))
    ok, ref, stop, adr, diag = teachers.teacher_signals(setup, ctx, [0])
    assert not ok.any() and diag["detect_errors"] == T - 20 and "boom" in diag["error_sample"]


def test_exit_version_refusal_and_support_listing():
    from tools.testlab.polykit import sprints
    from tools.testlab.polykit import exits
    assert not any(exits.version_support("legacy_be1r").values())
    with pytest.raises(KeyError):
        exits.version_support("nope")
    assert verdict.FORWARD_LABELS[0] == "FORWARD-PENDING (n<30)"
