"""W2 refresh wiring: features -> W4c -> archetypes -> theme_tells -> event_guard -> presence before build_setups, then the top movers audit
after it, then decisions -> lanes -> snipe ledger; each non-fatal, with the step state written to freshness.json.

No refresh main, no network, no subprocess: run() and stamps.stamp_output are replaced with recorders.
"""
import ast
import datetime as dt
import io
import json
import os
import sys
import types
from pathlib import Path

import pytest

import atomic_io
import refresh_all as R
import stamps as S
import w6_common as W6

DAY = dt.date(2026, 10, 26)


STEP_FILES = ["archetypes.json", "theme_tells.json", "event_guard.json", "presence.json"]   # features.json has its own step (features_step)


def _registered(files):
    """Outputs stamps.py registers (OUTPUTS / FILES): only those are stamped; an unregistered output is left as its builder wrote it."""
    return [f for f in files if f in S.OUTPUTS or f in S.FILES]


def test_w2_wire_runs_the_steps_in_order_and_stamps_each_registered_output(monkeypatch):
    calls, stamped = [], []
    monkeypatch.setattr(R, "run", lambda label, args, cwd=None, env=None: calls.append((label, args)))
    monkeypatch.setattr(R.stamps, "stamp_output",
                        lambda data, f, E, run_id, **k: stamped.append(f) or {"as_of": E.isoformat()})
    monkeypatch.setattr(R, "log", lambda *a: None)
    R.reset_build()
    R.w2_wire(DAY, {"SATMAPS_ASOF": DAY.isoformat()}, "run-1")
    assert [c[0] for c in calls] == ["archetypes", "theme_tells", "event guard", "presence"]
    assert [Path(c[1][1]).name for c in calls] == ["archetypes.py", "theme_tells.py", "event_guard.py", "presence.py"]
    assert all(c[1][-2:] == ["--session", "2026-10-26"] for c in calls)
    assert stamped == _registered(STEP_FILES)


def test_features_has_its_own_step_before_the_w4c_block_and_presence_follows_theme_tells():
    assert R.FEATURES_STEP == ("features", "features.py", "features.json")
    assert "features" not in [w[0] for w in R.W2_WIRE_STEPS]
    labels = [w[0] for w in R.W2_WIRE_STEPS]
    assert labels.index("presence") > labels.index("theme_tells")
    assert R.W2_WIRE_STEPS[labels.index("presence")] == ("presence", "presence.py", "presence.json")
    assert "top movers audit" not in labels, "the audit runs after build_setups (post_setups_steps), not inside w2_wire"


def test_w2_wire_is_non_fatal_per_step_and_skips_the_failed_stamp(monkeypatch):
    calls, stamped, logs = [], [], []
    def run(label, args, cwd=None, env=None):
        calls.append(label)
        if label == "theme_tells":
            raise RuntimeError("theme_tells failed")
    monkeypatch.setattr(R, "run", run)
    monkeypatch.setattr(R.stamps, "stamp_output", lambda data, f, E, run_id, **k: stamped.append(f) or {"as_of": "x"})
    monkeypatch.setattr(R, "log", lambda msg: logs.append(msg))
    R.reset_build()
    R.w2_wire(DAY, {}, "run-1")
    assert calls == ["archetypes", "theme_tells", "event guard", "presence"]
    assert stamped == _registered([f for f in STEP_FILES if f != "theme_tells.json"])
    assert "theme_tells.json" not in stamped
    assert any("theme_tells not rebuilt" in m for m in logs)


def test_a_failed_presence_step_is_logged_and_does_not_raise(monkeypatch):
    calls, logs = [], []
    def run(label, args, cwd=None, env=None):
        calls.append(label)
        if label == "presence":
            raise RuntimeError("presence failed (exit 1)")
    monkeypatch.setattr(R, "run", run)
    monkeypatch.setattr(R.stamps, "stamp_output", lambda *a, **k: {"as_of": "x"})
    monkeypatch.setattr(R, "log", lambda msg: logs.append(msg))
    R.reset_build()
    R.w2_wire(DAY, {}, "run-1")
    assert calls[-1] == "presence"
    assert any("presence not rebuilt" in m and "previous file is kept" in m for m in logs)


def test_an_unregistered_output_is_left_as_written_not_reported_as_a_stamp_failure(monkeypatch):
    logs = []
    monkeypatch.setattr(R.stamps, "OUTPUTS", {k: v for k, v in R.stamps.OUTPUTS.items() if k != "presence.json"})
    monkeypatch.setattr(R.stamps, "FILES", {k: v for k, v in R.stamps.FILES.items() if k != "presence.json"})
    def boom(*a, **k):
        raise AssertionError("must not stamp an unregistered output")
    monkeypatch.setattr(R.stamps, "stamp_output", boom)
    monkeypatch.setattr(R, "log", lambda msg: logs.append(msg))
    R.stamp_step_output("presence", "presence.json", DAY, "run-1")
    assert any("not a registered stamped output" in m for m in logs)
    assert not any("stamp failed" in m for m in logs)


def test_w2_wire_a_stamp_failure_keeps_the_output(monkeypatch):
    logs = []
    monkeypatch.setattr(R, "run", lambda *a, **k: None)
    def bad_stamp(*a, **k):
        raise OSError("disk")
    monkeypatch.setattr(R.stamps, "stamp_output", bad_stamp)
    monkeypatch.setattr(R, "log", lambda msg: logs.append(msg))
    R.reset_build()
    R.w2_wire(DAY, {}, "run-1")
    assert len([m for m in logs if "stamp failed" in m]) == len(_registered(STEP_FILES))
    assert len(_registered(STEP_FILES)) >= 4


def _main_calls(main, label):
    return [n for n in ast.walk(main) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "run"
            and n.args and isinstance(n.args[0], ast.Constant) and n.args[0].value == label]


def _named_calls(fn, name):
    return [n for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == name]


def _main_tree():
    tree = ast.parse(Path(R.__file__).read_text(encoding="utf-8"))
    return next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")


def test_main_order_is_the_pe_dependency_order_and_decisions_follow_teachers():
    """Source order of main(): features -> W4c (footprint, rs_quality) -> structure -> market_state -> kalman -> archetypes/theme_tells/presence
    -> ledger phase A -> readings -> build_setups -> top movers -> positions (risk lock) -> teachers -> decisions -> lanes -> ledger phase B
    -> (commit) -> notify.
    Deviation from the first wiring draft: teachers sits AFTER build_setups, not before ledger phase A. teachers reads setups.json and
    setups.json only exists for E after build_setups (teachers.py does not check the session), so an earlier teachers run would use yesterday's
    setups. decisions must run after teachers (decisions reads teachers.json)."""
    main = _main_tree()
    w4c = next(n for n in ast.walk(main) if isinstance(n, ast.For) and isinstance(n.iter, ast.Name) and n.iter.id == "W4C_STEPS")
    pos = {
        "radar": _main_calls(main, "cluster radar")[0].lineno,
        "features": _named_calls(main, "features_step")[0].lineno,
        "w4c": w4c.lineno,
        "structure": _named_calls(main, "structure_step")[0].lineno,
        "market_state": _named_calls(main, "market_state_step")[0].lineno,
        "kalman": _named_calls(main, "kalman_step")[0].lineno,
        "w2": _named_calls(main, "w2_wire")[0].lineno,
        "archive": _named_calls(main, "archive_presence_step")[0].lineno,
        "resolve": _named_calls(main, "ledger_resolve_step")[0].lineno,
        "setups": _main_calls(main, "build_setups")[0].lineno,
        "top": _named_calls(main, "post_setups_steps")[0].lineno,
        "positions": _named_calls(main, "refresh_positions")[0].lineno,
        "teachers": _named_calls(main, "teachers_step")[0].lineno,
        "decisions": _named_calls(main, "decisions_step")[0].lineno,
        "lanes": _named_calls(main, "lanes_step")[0].lineno,
        "ledger": _named_calls(main, "snipe_ledger_step")[0].lineno,
        "notify": _named_calls(main, "send_alerts")[0].lineno,
    }
    order = ["radar", "features", "w4c", "structure", "market_state", "kalman", "w2", "archive", "resolve", "setups", "top", "positions",
             "teachers", "decisions", "lanes", "ledger", "notify"]
    for a, b in zip(order, order[1:]):
        assert pos[a] < pos[b], f"{a} must run before {b}"
    assert len(_named_calls(main, "send_alerts")) == 1
    assert not _main_calls(main, "cluster radar notify"), "notify must only be reached through send_alerts, after the commit"


def test_w2_wire_is_inside_the_try_that_owns_the_w4c_steps():
    main = _main_tree()
    w4c = next(n for n in ast.walk(main) if isinstance(n, ast.For) and isinstance(n.iter, ast.Name) and n.iter.id == "W4C_STEPS")
    hook = _named_calls(main, "w2_wire")[0]
    owners = [n for n in ast.walk(main) if isinstance(n, ast.Try) and w4c in list(ast.walk(n)) and hook in list(ast.walk(n))]
    assert owners, "w2_wire must sit in the same try block as the W4c steps"


def test_stamp_output_writes_the_stamp_all_meta_shape(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "source_dates", lambda d: {"prices": dict(label="Prices", as_of="2026-10-26", max_lag=0)})
    out = tmp_path / "features.json"
    out.write_text(json.dumps({"session": "2026-10-26", "stocks": {"AAA": {}}}), encoding="utf-8")
    meta = S.stamp_output(str(tmp_path), "features.json", DAY, "run-9")
    assert meta["builder"] == "web/tools/features.py" and meta["as_of"] == "2026-10-26"
    assert meta["run_id"] == "run-9" and meta["frozen"] is None
    assert meta["sources"] == [{"id": "prices", "as_of": "2026-10-26"}]
    assert meta["status"] == "OK" and meta["inputs_stale"] == []
    back = json.loads(out.read_text(encoding="utf-8"))
    assert back["_meta"] == meta and back["stocks"] == {"AAA": {}}
    assert S.stamp_output(str(tmp_path), "event_guard.json", DAY, "run-9") is None   # no output written by a failed step
    try:
        S.stamp_output(str(tmp_path), "not-a-output.json", DAY, "run-9")
    except KeyError:
        pass
    else:
        raise AssertionError("an unknown output name must be rejected")


def test_an_output_whose_inputs_failed_is_stamped_stale_not_fresh(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "source_dates", lambda d: {"prices": dict(label="Prices", as_of="2026-10-26", max_lag=0)})
    (tmp_path / "presence.json").write_text(json.dumps({"session": "2026-10-26"}), encoding="utf-8")
    meta = S.stamp_output(str(tmp_path), "presence.json", DAY, "run-7", inputs_stale=["features"])
    assert meta["status"] == "STALE" and meta["inputs_stale"] == ["features"]
    assert json.loads((tmp_path / "presence.json").read_text(encoding="utf-8"))["_meta"]["status"] == "STALE"


def test_a_failed_features_step_marks_presence_and_archetypes_stale(monkeypatch):
    stamped, logs = [], []
    def run(label, args, cwd=None, env=None):
        if label == "features":
            raise RuntimeError("features failed")
    monkeypatch.setattr(R, "run", run)
    monkeypatch.setattr(R, "log", lambda msg: logs.append(msg))
    monkeypatch.setattr(R.stamps, "stamp_output",
                        lambda data, f, E, run_id, inputs_stale=None, **k: stamped.append((f, list(inputs_stale or []))) or {"as_of": "x"})
    R.reset_build()
    R.features_step(DAY, {}, "run-1")
    R.w2_wire(DAY, {}, "run-1")
    got = dict(stamped)
    assert "features.json" not in got, "a failed step is not stamped"
    assert got["presence.json"] == ["features"] and got["archetypes.json"] == ["features"]
    assert got["theme_tells.json"] == [] and got["event_guard.json"] == []
    assert any("presence stamped" in m or "STALE" in m for m in logs)
    R.reset_build()


def test_build_state_is_degraded_only_by_failed_or_stale_steps():
    R.reset_build()
    R.note_step("earnings import", "BLOCKED", "exit 3")
    assert R.build_state()["status"] == "OK"
    R.note_step("footprint files", "FAILED", "PermissionError")
    state = R.build_state()
    assert state["status"] == "BUILD_DEGRADED" and [s["step"] for s in state["degraded"]] == ["footprint files"]
    R.reset_build()


def test_write_build_state_merges_into_freshness_and_keeps_the_sources(tmp_path):
    (tmp_path / "freshness.json").write_text(json.dumps({"status": "OK", "sources": {"dhanToken": {"status": "ok"}}}), encoding="utf-8")
    S.write_build_state(str(tmp_path), {"status": "BUILD_DEGRADED", "degraded": [{"step": "lanes", "status": "STALE"}]})
    back = json.loads((tmp_path / "freshness.json").read_text(encoding="utf-8"))
    assert back["build"]["status"] == "BUILD_DEGRADED" and back["sources"]["dhanToken"] == {"status": "ok"}


def test_lanes_step_is_stale_not_a_crash_when_run_is_missing(monkeypatch):
    monkeypatch.setitem(sys.modules, "lanes", types.SimpleNamespace())   # a lanes module without run()
    monkeypatch.setattr(R, "log", lambda msg: None)
    R.reset_build()
    R.lanes_step(DAY, {}, "run-1")
    assert R._BUILD["steps"] == [{"step": "lanes", "status": "STALE", "reason": "lanes.run is not defined yet"}]
    R.reset_build()


def _fake_regime(monkeypatch, seen_load):
    def load_frames(upto, sessions, refresh):
        seen_load.append((upto, sessions, refresh))
        return f"FRAMES<{upto}>"
    monkeypatch.setitem(sys.modules, "regime", types.SimpleNamespace(load_frames=load_frames))


def _fake_lanes(monkeypatch, run):
    cands_seen = []
    mod = types.SimpleNamespace(run=run, lane_candidates_from_decisions=lambda session: cands_seen.append(session) or [{"symbol": "AAA", "lane": "EP"}])
    monkeypatch.setitem(sys.modules, "lanes", mod)
    return cands_seen


def test_lanes_step_writes_the_next_session_from_the_decisions_of_the_closed_session(monkeypatch):
    """B1: tonight's frozen decisions are for the NEXT session (E is closed), built from decisions.json of E. Writing for E was REFUSED every night."""
    seen, loads = [], []
    _fake_regime(monkeypatch, loads)

    def run(session, frames=None, candidates=None, source_session=None):
        seen.append((session, frames, candidates, source_session))
        return {"status": "WRITTEN", "rows": 1}
    cands_seen = _fake_lanes(monkeypatch, run)
    monkeypatch.setattr(R, "log", lambda msg: None)
    R.reset_build()
    R.lanes_step(DAY, {}, "run-1")
    assert seen == [("2026-10-27", "FRAMES<2026-10-26>", [{"symbol": "AAA", "lane": "EP"}], "2026-10-26")]
    assert cands_seen == ["2026-10-26"] and loads == [("2026-10-26", 40, False)]
    assert R._BUILD["steps"][-1] == {"step": "lanes", "status": "OK", "reason": ""}
    R.reset_build()


def test_a_refused_lane_write_is_a_failed_step_never_ok(monkeypatch):
    """B1: lanes.run returns status REFUSED (exists, late, or closed session) instead of raising: the nightly must record FAILED with the reason."""
    _fake_regime(monkeypatch, [])
    _fake_lanes(monkeypatch, lambda session, frames=None, candidates=None, source_session=None: {"status": "REFUSED", "reason": "2026-10-27 is closed"})
    monkeypatch.setattr(R, "log", lambda msg: None)
    R.reset_build()
    R.lanes_step(DAY, {}, "run-1")
    assert R._BUILD["steps"][-1] == {"step": "lanes", "status": "FAILED", "reason": "2026-10-27 is closed"}
    R.reset_build()


def test_a_same_source_rerun_over_the_frozen_file_is_ok_with_the_note_and_is_not_degraded(monkeypatch):
    _fake_regime(monkeypatch, [])

    def run(session, frames=None, candidates=None, source_session=None):
        return {"status": "ALREADY_FROZEN", "generated_at": "2026-11-01T12:02:01+05:30", "rows": 57}
    _fake_lanes(monkeypatch, run)
    monkeypatch.setattr(R, "log", lambda msg: None)
    R.reset_build()
    R.lanes_step(DAY, {}, "run-1")
    assert R._BUILD["steps"][-1] == {"step": "lanes", "status": "OK", "reason": "already frozen at 2026-11-01T12:02:01+05:30"}
    assert R.failed_steps() == set()
    R.reset_build()


def test_a_different_source_frozen_file_is_failed_and_names_the_file(monkeypatch):
    _fake_regime(monkeypatch, [])
    path = "design/data/decisions/decisions_2026-11-02.json"
    _fake_lanes(monkeypatch, lambda session, frames=None, candidates=None, source_session=None: {
        "status": "REFUSED", "reason": f"{path} exists and was kept: it was frozen from source session 2026-10-29, not 2026-10-30"})
    monkeypatch.setattr(R, "log", lambda msg: None)
    R.reset_build()
    R.lanes_step(DAY, {}, "run-1")
    step = R._BUILD["steps"][-1]
    assert step["status"] == "FAILED" and path in step["reason"]
    R.reset_build()


def test_a_lanes_step_with_no_candidates_writes_no_empty_frozen_file(monkeypatch):
    """UX-P0: a wrong/stale decision record must not be frozen as an empty decision day."""
    _fake_regime(monkeypatch, [])
    calls = []
    mod = types.SimpleNamespace(run=lambda *a, **k: calls.append(a) or {"status": "WRITTEN"}, lane_candidates_from_decisions=lambda s: [])
    monkeypatch.setitem(sys.modules, "lanes", mod)
    monkeypatch.setattr(R, "log", lambda msg: None)
    R.reset_build()
    R.lanes_step(DAY, {}, "run-1")
    assert calls == []
    assert R._BUILD["steps"][-1]["step"] == "lanes" and R._BUILD["steps"][-1]["status"] == "FAILED"
    assert "no lane candidates" in R._BUILD["steps"][-1]["reason"]
    R.reset_build()


def test_a_lanes_step_that_raises_is_failed_and_keeps_the_previous_files(monkeypatch):
    _fake_regime(monkeypatch, [])

    def boom(session, frames=None, candidates=None, source_session=None):
        raise RuntimeError("lane gate broke")
    _fake_lanes(monkeypatch, boom)
    monkeypatch.setattr(R, "log", lambda msg: None)
    R.reset_build()
    R.lanes_step(DAY, {}, "run-1")
    assert R._BUILD["steps"][-1]["status"] == "FAILED"
    R.reset_build()


def test_a_lane_row_from_session_t_is_still_open_at_t_plus_1_because_x5_needs_ten_bars():
    """Coordinator check: with frames passed, the forward ledger resolves. A lane row written for session t (X5 exit, E2 entry) needs the 10
    bars after entry, so at t+1 it stays PENDING and resolves only once the window is complete. Pinned here so the limit is not forgotten."""
    import tempfile
    import lanes as LN
    import pandas as pd
    dates = ["2026-11-16", "2026-11-17", "2026-11-18"]
    frames = {k: pd.DataFrame({"AAA": [101.0, 101.0, 101.0]}, index=dates) for k in ("open", "high", "low", "close")}
    with tempfile.TemporaryDirectory() as td:
        ledger = os.path.join(td, "lanes_ledger.jsonl")
        LN.append_lane_ledger([dict(v=1, key=LN.format_ledger_key("2026-11-16", "AAA", "WASHOUT", "v1.0.0"), session="2026-11-16", symbol="AAA",
                                    lane="WASHOUT", version="v1.0.0", status="STALK", act_ok=False, size_mult=0.0, entry=100.0, stop=95.0,
                                    entry_mode="E2", exit_rule="X5", outcome=None)], ledger)
        res = LN.resolve_lane_ledger("2026-11-17", frames, ledger)
        assert res["resolved"] == 0 and res["pending"] == 1




def test_console_cp1252_does_not_crash_after_configure(monkeypatch):
    """RB_OPS 3: the charmap crash. A cp1252 stdout must not raise on U+FFFD once the entry point reconfigures it."""
    raw = io.BytesIO()
    stream = io.TextIOWrapper(raw, encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", stream)
    with pytest.raises(UnicodeEncodeError):
        stream.write("�")          # the old behaviour
    atomic_io.configure_utf8_stdio()
    print("bad char � ok")
    stream.flush()
    assert "bad char" in raw.getvalue().decode("utf-8")


def test_replace_with_retry_recovers_from_a_sharing_violation(tmp_path, monkeypatch):
    src, dst = tmp_path / "a.tmp", tmp_path / "b.json"
    src.write_text("x", encoding="utf-8")
    real, calls = os.replace, []
    def flaky(s, d):
        calls.append(1)
        if len(calls) < 3:
            raise PermissionError(13, "locked by another process")
        real(s, d)
    monkeypatch.setattr(atomic_io.os, "replace", flaky)
    monkeypatch.setattr(atomic_io, "WRITE_NOTES", [])
    monkeypatch.setattr(atomic_io, "FAILED_WRITES", [])
    assert atomic_io.replace_with_retry(str(src), str(dst), sleep=lambda s: None) == "replaced"
    assert len(calls) == 3 and dst.read_text(encoding="utf-8") == "x" and atomic_io.WRITE_NOTES == [] and atomic_io.FAILED_WRITES == []


def _isolate_write_lists(monkeypatch):
    monkeypatch.setattr(atomic_io, "WRITE_NOTES", [])
    monkeypatch.setattr(atomic_io, "FAILED_WRITES", [])
    R.reset_build()


def _always_locked(s, d):
    raise PermissionError(13, "locked by another process")


def test_a_copy_fallback_that_verifies_is_ok_with_a_write_note(tmp_path, monkeypatch):
    _isolate_write_lists(monkeypatch)
    src, dst = tmp_path / "a.tmp", tmp_path / "footprint.json"
    src.write_text("new", encoding="utf-8")
    dst.write_text("old", encoding="utf-8")
    monkeypatch.setattr(atomic_io.os, "replace", _always_locked)
    assert atomic_io.replace_with_retry(str(src), str(dst), attempts=10, sleep=lambda s: None) == "copied"
    assert dst.read_text(encoding="utf-8") == "new" and not src.exists()
    state = R.build_state()
    assert state["status"] == "OK" and state["degraded"] == []
    assert state["writeNotes"][0]["note"] == "written by copy: 1 files" and state["writeNotes"][0]["files"] == ["footprint.json"]
    R.reset_build()


def test_a_write_that_fails_is_degraded_and_names_the_file(tmp_path, monkeypatch):
    _isolate_write_lists(monkeypatch)
    src, dst = tmp_path / "a.tmp", tmp_path / "rs_quality.json"
    src.write_text("new", encoding="utf-8")
    dst.write_text("old", encoding="utf-8")
    monkeypatch.setattr(atomic_io.os, "replace", _always_locked)
    monkeypatch.setattr(atomic_io.shutil, "copyfile", _always_locked)
    with pytest.raises(PermissionError):
        atomic_io.replace_with_retry(str(src), str(dst), sleep=lambda s: None)
    assert dst.read_text(encoding="utf-8") == "old"
    state = R.build_state()
    assert state["status"] == "BUILD_DEGRADED" and [d["step"] for d in state["degraded"]] == ["atomic write rs_quality.json"]
    assert state["writeNotes"] == []
    R.reset_build()


def test_a_copy_that_does_not_verify_is_a_failed_write(tmp_path, monkeypatch):
    _isolate_write_lists(monkeypatch)
    src, dst = tmp_path / "a.tmp", tmp_path / "footprint.json"
    src.write_text("new content", encoding="utf-8")
    dst.write_text("old", encoding="utf-8")
    def truncated_copy(s, d):  # the copy "succeeds" but the re-read does not match the temp file
        with open(d, "w", encoding="utf-8") as fh:
            fh.write("new")
    monkeypatch.setattr(atomic_io.os, "replace", _always_locked)
    monkeypatch.setattr(atomic_io.shutil, "copyfile", truncated_copy)
    with pytest.raises(OSError, match="did not verify"):
        atomic_io.replace_with_retry(str(src), str(dst), sleep=lambda s: None)
    state = R.build_state()
    assert state["status"] == "BUILD_DEGRADED" and [d["step"] for d in state["degraded"]] == ["atomic write footprint.json"]
    R.reset_build()


def _positions_build(monkeypatch, tmp_path, holdings_text, copilot_doc=None, copilot_raises=False):
    """Run refresh_positions with a fake copilot against a temp holdings file (None = no file on disk)."""
    _isolate_write_lists(monkeypatch)
    holdings = tmp_path / "positions.json"
    if holdings_text is not None:
        holdings.write_text(holdings_text, encoding="utf-8")
    monkeypatch.setattr(W6, "POSITIONS_JSON", str(holdings))
    monkeypatch.setattr(R, "DATA", str(tmp_path))
    monkeypatch.setattr(R.stamps, "read_freshness", lambda d: {})
    monkeypatch.setattr(R, "apply_risk_lock", lambda E: None)
    monkeypatch.setattr(R, "log", lambda msg: None)
    def run(**kwargs):
        if copilot_raises:
            raise RuntimeError("adapter detail that must not be printed")
        return copilot_doc
    monkeypatch.setitem(sys.modules, "copilot", types.SimpleNamespace(run=run))
    R.refresh_positions(DAY)
    state = R.build_state()
    R.reset_build()
    return state


def test_no_positions_file_is_a_calm_state_not_degradation(tmp_path, monkeypatch):
    doc = {"status": "NO_POSITIONS", "sources": {"manual": {"status": "MISSING"}}, "positions": []}
    state = _positions_build(monkeypatch, tmp_path, None, copilot_doc=doc)
    assert state["status"] == "OK" and state["degraded"] == []
    step = [s for s in state["steps"] if s["step"] == "positions"][0]
    assert step["status"] == "OK" and "no holdings on file" in step["reason"]


def test_a_corrupt_positions_file_is_degraded(tmp_path, monkeypatch):
    doc = {"status": "NO_POSITIONS", "sources": {"manual": {"status": "ERROR"}}, "positions": []}
    state = _positions_build(monkeypatch, tmp_path, "{not json", copilot_doc=doc)
    assert state["status"] == "BUILD_DEGRADED" and [d["step"] for d in state["degraded"]] == ["positions"]


def test_a_copilot_failure_with_a_holdings_file_is_degraded(tmp_path, monkeypatch):
    state = _positions_build(monkeypatch, tmp_path, '{"positions": []}', copilot_raises=True)
    assert state["status"] == "BUILD_DEGRADED" and [d["step"] for d in state["degraded"]] == ["positions"]


def test_a_valid_holdings_file_with_no_positions_is_ok(tmp_path, monkeypatch):
    doc = {"status": "NO_POSITIONS", "sources": {"manual": {"status": "OK"}}, "positions": []}
    state = _positions_build(monkeypatch, tmp_path, '{"positions": []}', copilot_doc=doc)
    assert state["status"] == "OK" and state["degraded"] == []


def test_build_state_names_a_failed_write_as_degraded(monkeypatch):
    _isolate_write_lists(monkeypatch)
    atomic_io.FAILED_WRITES.append("rs_quality.json")
    state = R.build_state()
    assert state["status"] == "BUILD_DEGRADED" and any("rs_quality.json" in d["step"] for d in state["degraded"])
    R.reset_build()


def test_shared_w6_writer_retries_then_writes_and_leaves_no_temp_file(tmp_path, monkeypatch):
    target = tmp_path / "out.json"
    real, calls = os.replace, []
    def flaky(s, d):
        calls.append(1)
        if len(calls) == 1:
            raise PermissionError(13, "locked")
        real(s, d)
    monkeypatch.setattr(atomic_io.os, "replace", flaky)
    monkeypatch.setattr(atomic_io.time, "sleep", lambda s: None)
    n = W6.write_json(str(target), {"a": 1})
    assert n > 0 and json.loads(target.read_text(encoding="utf-8")) == {"a": 1}
    assert not [p for p in os.listdir(tmp_path) if p.endswith(".tmp")]


def test_stamps_calendar_is_official_for_2026_unverified_for_2027_and_never_blocks(monkeypatch):
    import warnings
    assert S.calendar_status(2026) == "official" and S.calendar_status(2027) == "unverified" and S.calendar_status(2025) == "missing"
    assert "2027" not in S._HOL, "no projected 2027 dates may ship"
    assert S.is_trading_day(dt.date(2026, 1, 15)) is False          # NSE holiday-master: Municipal election holiday
    assert S.is_trading_day(dt.date(2026, 10, 20)) is False
    assert S.is_trading_day(dt.date(2026, 10, 21)) is True
    for year_dates in (S._HOL["2026"],):
        for iso in year_dates:
            assert dt.date.fromisoformat(iso).weekday() < 5, f"{iso} is a weekend date in the holiday list"
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        assert S.is_trading_day(dt.date(2027, 1, 26)) is True       # Republic Day 2027 is NOT blocked on an unverified year
        assert not S.calendar_exact(dt.date(2027, 1, 26))
        assert S.is_trading_day(dt.date(2027, 1, 2)) is False        # Saturday
        assert any("calendar stale" in str(x.message) for x in w)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        is_trading = S.is_trading_day(dt.date(2029, 6, 13))  # Wednesday, year with no entry at all
        assert is_trading is True
        assert len(w) >= 1
        assert "calendar stale" in str(w[-1].message)


def test_refresh_all_surveillance_age_check(monkeypatch):
    import surveillance_gate as SG
    logs = []
    monkeypatch.setattr(R, "log", lambda msg: logs.append(msg))

    # Fresh surveillance: 1 day old
    monkeypatch.setattr(R.stamps, "_json", lambda path: {"asof": "2026-10-25"})
    assert R.check_surveillance_age(DAY) is True
    assert not any("surveillance data is STALE" in m for m in logs)

    # Stale surveillance: 20 days old
    monkeypatch.setattr(R.stamps, "_json", lambda path: {"asof": "2026-10-01"})
    assert R.check_surveillance_age(DAY) is False
    assert any("surveillance data is STALE" in m for m in logs)


def test_decisions_step_writes_degraded_on_failure(monkeypatch, tmp_path):
    logs = []
    monkeypatch.setattr(R, "log", lambda msg: logs.append(msg))
    monkeypatch.setattr(R, "DATA", str(tmp_path))
    dec_file = tmp_path / "decisions.json"
    dec_file.write_text(json.dumps({"rows": [], "run_status": "OK"}), encoding="utf-8")

    def boom(label, args, cwd=None, env=None):
        raise RuntimeError("decisions.py crash")
    monkeypatch.setattr(R, "run", boom)

    R.reset_build()
    R.decisions_step(DAY, {}, "run-test")
    assert any("writing BUILD_DEGRADED state" in m for m in logs)

    res = json.loads(dec_file.read_text(encoding="utf-8"))
    assert res["run_status"] == "BUILD_DEGRADED"
    assert "never \"no opportunities\"" in res["notes"][0]
    R.reset_build()


def test_degraded_decisions_keep_the_session_they_were_built_for(monkeypatch, tmp_path):
    monkeypatch.setattr(R, "DATA", str(tmp_path))
    monkeypatch.setattr(R, "log", lambda msg: None)
    (tmp_path / "decisions.json").write_text(json.dumps({"session": "2026-10-23", "rows": [{"s": "X"}], "run_status": "OK"}), encoding="utf-8")
    R._write_degraded_decisions(DAY, "run-x", "boom")
    res = json.loads((tmp_path / "decisions.json").read_text(encoding="utf-8"))
    assert res["session"] == "2026-10-23", "old rows must not be relabelled as today's session (RB_OPS 4)"
    assert res["expected_session"] == "2026-10-26" and res["rows"] == [{"s": "X"}] and res["run_status"] == "BUILD_DEGRADED"


# ---- wave 2d: alerts only after a successful, committed refresh ----

def _fake_main(monkeypatch, tmp_path, fail_label=None, real_pe=False):
    """Run the real main() with every step replaced by a recorder. Returns (events, logs).
    real_pe=True keeps the PE steps (market_state / kalman / teachers) real, so their run_optional wrappers and FAILED handling run;
    they call the same fake run(), which records their label and fails it when it equals fail_label."""
    events, logs = [], []
    monkeypatch.setattr(R, "log", lambda msg: logs.append(msg))
    monkeypatch.setattr(R, "SNAP", str(tmp_path / "no_snapshot_here"))
    monkeypatch.setattr(R, "refresh_dhan_token", lambda: events.append("token"))
    monkeypatch.setattr(R.stamps, "read_freshness", lambda d: {})
    monkeypatch.setattr(R, "cf_max", lambda kind="daily": DAY.isoformat())
    monkeypatch.setattr(R.subprocess, "run", lambda *a, **k: types.SimpleNamespace(returncode=0))
    monkeypatch.setattr(R, "w4a_feeds", lambda: events.append("w4a"))
    monkeypatch.setattr(R, "snapshot", lambda: events.append("snapshot"))
    monkeypatch.setattr(R, "restore", lambda: events.append("restore"))
    monkeypatch.setattr(R, "clear_dir", lambda d: None)
    monkeypatch.setattr(R, "refresh_positions", lambda E, allow_broker=True: events.append(f"positions broker={allow_broker}"))
    monkeypatch.setattr(R, "w2_wire", lambda E, env, run_id: events.append("w2_wire"))
    monkeypatch.setattr(R, "lanes_step", lambda E, env, run_id: events.append("lanes"))
    monkeypatch.setattr(R, "lane_ledger_step", lambda E, env, run_id: events.append("lane ledger"))
    if not real_pe:
        monkeypatch.setattr(R, "market_state_step", lambda E, env, run_id: events.append("market_state_step"))
        monkeypatch.setattr(R, "kalman_step", lambda E, env, run_id: events.append("kalman_step"))
        monkeypatch.setattr(R, "teachers_step", lambda E, env, run_id: events.append("teachers_step"))
    monkeypatch.setattr(R, "companion_step", lambda E, import_journal=True: events.append(f"companion journal={import_journal}"))
    monkeypatch.setattr(R, "archive_presence_step", lambda E: events.append("presence archive"))
    monkeypatch.setattr(R, "ledger_resolve_step", lambda E: events.append("ledger resolve"))
    monkeypatch.setattr(R, "PRESENCE_ARCHIVE_DIR", str(tmp_path / "presence_archive"))
    monkeypatch.setattr(R.stamps, "require_session", lambda *a, **k: None)
    monkeypatch.setattr(R.stamps, "stamp_all", lambda *a, **k: events.append("stamp_all"))
    monkeypatch.setattr(R.stamps, "write_freshness", lambda *a, **k: events.append("write_freshness"))
    monkeypatch.setattr(R.stamps, "write_failure", lambda *a, **k: events.append("write_failure"))
    monkeypatch.setattr(R.stamps, "write_build_state", lambda *a, **k: events.append("write_build_state"))
    monkeypatch.setattr(R, "stamp_step_output", lambda *a, **k: None)   # EGE_A: decisions_step stamps decisions.json; never touch the real file from a test
    def run(label, args, cwd=None, env=None):
        events.append(label)
        if label == fail_label:
            raise RuntimeError(f"{label} failed (exit 1)")
    monkeypatch.setattr(R, "run", run)
    monkeypatch.setattr(R.sys, "argv", ["refresh_all.py", "--asof", DAY.isoformat(), "--force"])
    return events, logs


def test_alerts_go_out_only_after_today_final_and_the_commit(monkeypatch, tmp_path):
    events, logs = _fake_main(monkeypatch, tmp_path)
    assert R.main() == 0
    notify = events.index("cluster radar notify")
    assert events.index("today final") < events.index("map / rts refresh") < events.index("stamp_all") < events.index("check_stamps") < notify
    assert events.index("w2_wire") < notify
    assert events.index("cluster radar") < events.index("snipe ledger") < notify
    assert "restore" not in events and not any("alerts held" in m for m in logs)


def test_market_data_only_skips_broker_and_notify_but_keeps_canonical_pipeline(monkeypatch, tmp_path):
    events, _ = _fake_main(monkeypatch, tmp_path)
    R.sys.argv.append('--market-data-only')
    assert R.main() == 0
    assert 'token' not in events and 'cluster radar notify' not in events
    assert 'positions broker=False' in events and 'companion journal=False' in events
    assert events.index('build_setups') < events.index('positions broker=False') < events.index('teachers_step')
    assert 'stamp_all' in events and 'today final' in events and 'map / rts refresh' in events
    assert {s['step'] for s in R.build_state()['steps'] if s['status'] == 'BLOCKED'} >= {'Dhan token check', 'cluster radar notify'}


def test_default_refresh_keeps_broker_and_journal_behavior(monkeypatch, tmp_path):
    events, _ = _fake_main(monkeypatch, tmp_path)
    assert R.main() == 0
    assert 'token' in events and 'cluster radar notify' in events
    assert 'positions broker=True' in events and 'companion journal=True' in events


def test_decisions_then_lanes_then_ledger_in_the_real_main(monkeypatch, tmp_path):
    events, logs = _fake_main(monkeypatch, tmp_path)
    assert R.main() == 0
    assert events.index("decisions") < events.index("lanes") < events.index("lane ledger") < events.index("snipe ledger") < events.index("today final")


def test_decision_strip_runs_after_the_lane_steps_and_lab_provenance(monkeypatch, tmp_path):
    events, logs = _fake_main(monkeypatch, tmp_path)
    assert R.main() == 0
    assert events.index("lane ledger") < events.index("lab provenance") < events.index("decision strip") < events.index("snipe ledger")
    assert events.index("decision strip") < events.index("today final")


def test_decision_strip_step_runs_its_builder_and_stamps_the_registered_output(monkeypatch):
    calls, stamped = [], []
    monkeypatch.setattr(R, "run", lambda label, args, cwd=None, env=None: calls.append((label, args)))
    monkeypatch.setattr(R.stamps, "stamp_output",
                        lambda data, f, E, run_id, **k: stamped.append(f) or {"as_of": E.isoformat()})
    monkeypatch.setattr(R, "log", lambda *a: None)
    R.reset_build()
    R.decision_strip_step(DAY, {}, "run-1")
    assert [c[0] for c in calls] == ["decision strip"]
    assert Path(calls[0][1][1]).name == "decision_strip.py"
    assert calls[0][1][2:] == ["--session", "2026-10-26"]
    assert stamped == ["decision_strip.json"]
    assert R._BUILD["steps"][-1] == {"step": "decision strip", "status": "OK", "reason": ""}
    R.reset_build()


def test_a_failed_decision_strip_is_non_fatal_and_keeps_the_run(monkeypatch, tmp_path):
    events, logs = _fake_main(monkeypatch, tmp_path, fail_label="decision strip")
    assert R.main() == 0
    assert "restore" not in events and "write_failure" not in events
    assert "today final" in events and "stamp_all" in events
    assert any("decision strip not rebuilt" in m for m in logs)
    assert [s for s in R.build_state()["steps"] if s["step"] == "decision strip"][0]["status"] == "FAILED"


def test_decision_strip_output_is_registered_for_stamping_and_not_in_the_hard_gate():
    assert S.OUTPUTS["decision_strip.json"] == ("web/tools/decision_strip.py", ["prices", "index"])
    assert "decision_strip.json" not in S.FILES
    assert {"lane ledger", "lab provenance", "index history feed", "fiidii cash feed", "participant OI feed"} <= set(
        R.OUTPUT_INPUTS["decision_strip.json"])


def test_a_failed_today_final_rolls_back_and_holds_the_alerts(monkeypatch, tmp_path):
    events, logs = _fake_main(monkeypatch, tmp_path, fail_label="today final")
    assert R.main() == 1
    assert "cluster radar notify" not in events          # nothing was sent for outputs that were rolled back
    assert "restore" in events and "write_failure" in events
    assert "stamp_all" not in events
    assert "alerts held: run rolled back" in logs
    assert events.index("restore") < events.index("write_failure")


def test_a_failure_before_the_w4c_block_also_holds_the_alerts(monkeypatch, tmp_path):
    events, logs = _fake_main(monkeypatch, tmp_path, fail_label="build_monitor")
    assert R.main() == 1
    assert "cluster radar notify" not in events and "w2_wire" not in events
    assert "alerts held: run rolled back" in logs


def test_a_notify_failure_after_the_commit_is_non_fatal(monkeypatch, tmp_path):
    events, logs = _fake_main(monkeypatch, tmp_path, fail_label="cluster radar notify")
    assert R.main() == 0                                  # the committed run stays committed
    assert "restore" not in events
    assert any("position / cluster notify failed" in m for m in logs)


# ---- presence / top movers wiring ----

def test_post_setups_steps_run_the_audit_with_two_sessions_for_the_session(monkeypatch):
    calls = []
    monkeypatch.setattr(R, "run", lambda label, args, cwd=None, env=None: calls.append((label, args)))
    monkeypatch.setattr(R, "log", lambda *a: None)
    R.post_setups_steps(DAY, {}, "run-1")
    assert [c[0] for c in calls] == ["top movers audit"]
    assert Path(calls[0][1][1]).name == "top_movers_audit.py"
    assert calls[0][1][2:] == ["--session", "2026-10-26", "--sessions", "2"]


def test_top_movers_audit_runs_after_w2_wire_and_build_setups_and_before_the_ledger(monkeypatch, tmp_path):
    events, logs = _fake_main(monkeypatch, tmp_path)
    assert R.main() == 0
    assert events.index("w2_wire") < events.index("build_setups") < events.index("top movers audit") < events.index("snipe ledger")
    assert events.index("top movers audit") < events.index("today final")


def test_a_failed_top_movers_audit_is_non_fatal_and_keeps_the_run(monkeypatch, tmp_path):
    events, logs = _fake_main(monkeypatch, tmp_path, fail_label="top movers audit")
    assert R.main() == 0
    assert "restore" not in events and "write_failure" not in events
    assert "today final" in events and "stamp_all" in events
    assert any("top movers audit not rebuilt" in m for m in logs)


# ---- RB_OPS: holiday calendar, surveillance age ----

def test_the_four_outputs_are_declared_with_sources_and_stay_out_of_the_hard_gate():
    # OUTPUTS are stamped per step; they must NOT join FILES, because check_stamps fails the whole refresh on a missing FILES entry
    # and these steps are deliberately non-fatal.
    for f, builder, srcs in (("features.json", "web/tools/features.py", ["prices"]),
                             ("archetypes.json", "web/tools/archetypes.py", ["prices", "events"]),
                             ("theme_tells.json", "web/tools/theme_tells.py", ["prices"]),
                             ("event_guard.json", "web/tools/event_guard.py", ["events", "earnings"]),
                             ("presence.json", "web/tools/presence.py", ["prices"])):
        assert S.OUTPUTS[f] == (builder, srcs)
        assert f not in S.FILES


def test_archive_presence_keeps_only_the_session_it_was_stamped_for(tmp_path, monkeypatch):
    data, arch = tmp_path / "data", tmp_path / "presence_archive"
    data.mkdir()
    monkeypatch.setattr(R, "DATA", str(data))
    monkeypatch.setattr(R, "PRESENCE_ARCHIVE_DIR", str(arch))
    monkeypatch.setattr(R, "log", lambda msg: None)
    R.reset_build()
    (data / "presence.json").write_text(json.dumps({"session": "2026-10-23", "rows": []}), encoding="utf-8")
    R.archive_presence_step(DAY)                       # presence is for another session: nothing archived
    assert not (arch / "presence_2026-10-26.json").exists() and R._BUILD["steps"][-1]["status"] == "FAILED"
    (data / "presence.json").write_text(json.dumps({"session": "2026-10-26", "rows": [{"s": "A"}], "_meta": {"status": "OK"}}), encoding="utf-8")
    R.archive_presence_step(DAY)
    back = json.loads((arch / "presence_2026-10-26.json").read_text(encoding="utf-8"))
    assert back["rows"] == [{"s": "A"}] and R._BUILD["steps"][-1]["status"] == "OK"
    (data / "presence.json").write_text(json.dumps({"session": "2026-10-26", "rows": [], "_meta": {"status": "STALE"}}), encoding="utf-8")
    R.reset_build()
    R.archive_presence_step(DAY)
    assert R._BUILD["steps"][-1]["status"] == "STALE"
    R.reset_build()


def test_feed_clis_exit_1_on_a_no_op_and_have_a_main_guard(tmp_path, monkeypatch):
    """RB_OPS 1: fno_symbols_feed, price_bands and corp_actions had no entry point, so the nightly exited 0 having done nothing.
    Now each CLI exits 1 (FAILED) when it cannot fetch, and has an __main__ guard. The client is faked: no network."""
    root = str(Path(R.__file__).resolve().parents[2])          # SatMaps/, so the tools.feeds package imports
    if root not in sys.path:
        sys.path.insert(0, root)
    from tools.feeds import fno_symbols_feed as F, price_bands as P, corp_actions as C
    from tools.feeds.nse_http import FeedFetchError

    class Offline:
        def get_bytes(self, url, *a, **k):
            raise FeedFetchError("offline test", url=url)

    for mod in (F, P, C):
        monkeypatch.setattr(mod, "default_client", lambda **kw: Offline())
        assert mod.main(["--dry-run", "--out-dir", str(tmp_path)]) == 1
        assert '__name__ == "__main__"' in Path(mod.__file__).read_text(encoding="utf-8")


def test_build_setups_reads_the_summary_written_by_phase_a_in_the_same_run(tmp_path, monkeypatch):
    """Coordinator order fix: the ledger is resolved and summarised for E BEFORE build_setups, so the brake it reads is tonight's."""
    import types
    import snipe_ledger as SL
    import snipes as SNP
    summary_path = tmp_path / "snipe_ledger_summary.json"
    monkeypatch.setattr(SL, "LEDGER_PATH", str(tmp_path / "ledger.jsonl"))
    monkeypatch.setattr(SL, "SUMMARY_PATH", str(summary_path))
    monkeypatch.setattr(SNP, "SUMMARY_PATH", str(summary_path))
    monkeypatch.setattr(R, "log", lambda msg: None)
    monkeypatch.setitem(sys.modules, "regime", types.SimpleNamespace(load_frames=lambda upto, sessions, refresh: None))
    summary_path.write_text(json.dumps({"asof": "2026-10-23", "brake": {"active": True}}), encoding="utf-8")   # last night's, stale
    R.reset_build()
    R.ledger_resolve_step(DAY)
    fresh = SNP.load_ledger_summary()
    assert fresh["asof"] == "2026-10-26", "build_setups must see the summary built for this session, not the previous night's"
    assert R._BUILD["steps"][-1]["status"] == "OK"
    R.reset_build()


# ---- PE nightly wiring: market_state / kalman / teachers / india_vix ----

def test_india_vix_is_a_nonfatal_w4a_feed():
    assert ("india_vix feed", "india_vix.py") in [(label, script) for label, script, _ in R.W4A_FEEDS]
    assert (Path(R.SAT) / "tools" / "feeds" / "india_vix.py").exists()
    assert "india_vix.jsonl" in (Path(R.SAT) / "tools" / "feeds" / "feed_registry.py").read_text(encoding="utf-8")


def test_the_market_state_feeds_run_in_w4a_before_market_state_and_stale_marks_it():
    feeds = {label: script for label, script, _ in R.W4A_FEEDS}
    assert feeds["index history feed"] == "index_history.py"
    assert feeds["fiidii cash feed"] == "fiidii_cash.py"
    for script in ("index_history.py", "fiidii_cash.py"):
        assert (Path(R.SAT) / "tools" / "feeds" / script).exists()
    assert {"index history feed", "fiidii cash feed"} <= set(R.OUTPUT_INPUTS["market_state.json"])
    main = _main_tree()
    assert _named_calls(main, "w4a_feeds")[0].lineno < _named_calls(main, "market_state_step")[0].lineno


def test_a_failed_index_or_fiidii_feed_marks_market_state_stale(monkeypatch):
    monkeypatch.setattr(R, "log", lambda *a: None)
    R.reset_build()
    R.note_step("index history feed", "FAILED", "exit 1")
    R.note_step("fiidii cash feed", "FAILED", "exit 1")
    assert R.stale_inputs("market_state.json") == ["index history feed", "fiidii cash feed"]
    R.reset_build()


def test_pe_steps_call_their_modules_with_the_session_and_stamp_their_output(monkeypatch):
    calls, stamped = [], []
    monkeypatch.setattr(R, "run", lambda label, args, cwd=None, env=None: calls.append((label, args)))
    monkeypatch.setattr(R.stamps, "stamp_output", lambda data, f, E, run_id, **k: stamped.append(f) or {"as_of": E.isoformat()})
    monkeypatch.setattr(R, "log", lambda *a: None)
    R.reset_build()
    R.market_state_step(DAY, {}, "run-1")
    R.kalman_step(DAY, {}, "run-1")
    R.teachers_step(DAY, {}, "run-1")
    assert [c[0] for c in calls] == ["market_state", "kalman", "teachers"]
    assert [Path(c[1][1]).as_posix().split("/")[-2:] for c in calls] == [
        ["tools", "market_state.py"], ["tools", "kalman.py"], ["teachers", "dispatcher.py"]]
    assert all(c[1][-2:] == ["--session", "2026-10-26"] for c in calls)
    assert stamped == ["market_state.json", "kalman.json", "teachers.json"]


def test_a_failed_kalman_step_is_a_named_failed_step_and_the_run_still_commits(monkeypatch, tmp_path):
    events, logs = _fake_main(monkeypatch, tmp_path, fail_label="kalman", real_pe=True)
    assert R.main() == 0
    assert "restore" not in events and "today final" in events and "stamp_all" in events
    assert any("kalman not rebuilt" in m and "previous file is kept" in m for m in logs)
    kalman_step_state = next(s for s in R.build_state()["steps"] if s["step"] == "kalman")
    assert kalman_step_state["status"] == "FAILED"
    assert "kalman" in [d["step"] for d in R.build_state()["degraded"]]


def test_a_failed_teachers_step_keeps_the_run_and_makes_decisions_stale(monkeypatch, tmp_path):
    events, logs = _fake_main(monkeypatch, tmp_path, fail_label="teachers", real_pe=True)
    assert R.main() == 0
    assert events.index("teachers") < events.index("decisions") < events.index("today final"), "a failed teachers step must not stop decisions"
    assert "teachers" in R.stale_inputs("decisions.json")
    assert R.build_state()["status"] == "BUILD_DEGRADED"


def test_kalman_failure_does_not_stale_teachers_because_teachers_does_not_read_kalman_json(monkeypatch):
    monkeypatch.setattr(R, "log", lambda *a: None)
    R.reset_build()
    R.note_step("kalman", "FAILED", "boom")
    assert R.stale_inputs("teachers.json") == []


def test_market_state_goes_stale_when_the_vix_feed_fails(monkeypatch):
    monkeypatch.setattr(R, "log", lambda *a: None)
    R.reset_build()
    R.note_step("india_vix feed", "FAILED", "exit 1")
    assert R.stale_inputs("market_state.json") == ["india_vix feed"]


def test_the_pe_outputs_are_registered_as_nonfatal_outputs_and_not_in_the_hard_gate():
    for f, builder in (("market_state.json", "web/tools/market_state.py"), ("kalman.json", "web/tools/kalman.py"),
                       ("teachers.json", "web/tools/teachers/dispatcher.py")):
        assert f in S.OUTPUTS and S.OUTPUTS[f][0] == builder
        assert f not in S.FILES


def test_freshness_lists_the_nonfatal_outputs_with_their_as_of(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "source_dates", lambda d: {"prices": dict(label="Prices", as_of="2026-10-26", max_lag=0)})
    (tmp_path / "teachers.json").write_text(json.dumps({"session": "2026-10-26"}), encoding="utf-8")
    out = S.write_freshness(str(tmp_path), DAY, "run-1")
    assert out["files"]["teachers.json"]["as_of"] == "2026-10-26"
    assert out["files"]["teachers.json"]["builder"] == "web/tools/teachers/dispatcher.py"
    assert "market_state.json" not in out["files"], "a file that was never written is not listed"
