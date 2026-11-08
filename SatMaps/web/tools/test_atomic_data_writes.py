"""Tests for the atomic public/data writes (DS_ATOMIC_WRITES_SWEEP_2026-11-04).

The Windows failure: a dev server or a browser tab holds a file in web/public/data open, and a builder that writes the
target directly gets OSError [Errno 22] / a sharing violation. Every public/data write now goes through atomic_io.
"""
import json
import os
import re
from pathlib import Path

import pytest

import atomic_io


def _no_sleep(monkeypatch):
    monkeypatch.setattr(atomic_io.time, "sleep", lambda _seconds: None)


@pytest.mark.parametrize("error", [OSError(22, "Invalid argument"), PermissionError(13, "locked by another process")])
def test_write_json_atomic_retries_a_locked_target(tmp_path, monkeypatch, error):
    target = tmp_path / "monitor_days" / "2026-10-19.json"
    real_replace, calls = os.replace, []

    def flaky(src, dst):
        calls.append(1)
        if len(calls) <= 3:
            raise error
        real_replace(src, dst)

    monkeypatch.setattr(atomic_io, "WRITE_NOTES", [])
    monkeypatch.setattr(atomic_io, "FAILED_WRITES", [])
    monkeypatch.setattr(atomic_io.os, "replace", flaky)
    _no_sleep(monkeypatch)

    size = atomic_io.write_json_atomic(str(target), {"date": "2026-10-19", "up4": [["AAA", 4.0, "IT"]]},
                                       ensure_ascii=False, separators=(",", ":"))

    assert size == len(target.read_bytes()) == len('{"date":"2026-10-19","up4":[["AAA",4.0,"IT"]]}')
    assert json.loads(target.read_text(encoding="utf-8"))["date"] == "2026-10-19"
    assert len(calls) == 4
    assert not list(target.parent.glob("*.tmp"))
    assert atomic_io.WRITE_NOTES == [] and atomic_io.FAILED_WRITES == []


def test_write_json_atomic_always_locked_raises_with_the_path_and_leaves_no_tmp(tmp_path, monkeypatch):
    target = tmp_path / "monitor_days" / "2026-10-19.json"

    def locked(_src, _dst):
        raise PermissionError(13, "locked by another process")

    monkeypatch.setattr(atomic_io, "FAILED_WRITES", [])
    monkeypatch.setattr(atomic_io.os, "replace", locked)
    monkeypatch.setattr(atomic_io.shutil, "copyfile", locked)
    _no_sleep(monkeypatch)

    with pytest.raises(PermissionError) as excinfo:
        atomic_io.write_json_atomic(str(target), {"a": 1})

    assert str(target) in str(excinfo.value)
    assert not list(target.parent.glob("*.tmp"))
    assert atomic_io.FAILED_WRITES == ["2026-10-19.json"]


def test_build_monitor_day_file_is_byte_identical_to_the_old_direct_write(tmp_path):
    """The day file keeps the exact json.dump bytes: ensure_ascii=False, compact separators, no trailing newline."""
    day = dict(date="2026-10-19", up4=[["AAA", 4.0, "IT"], ["BBBB", -4.2, "Pharma"]], dn4=[],
               nh=[["CCC", 3.1, "Banks"]], nl=[], q25up=[], q25dn=[], m25up=[], m25dn=[], adv=1200, dec=800, n=2000)
    old, new = tmp_path / "old.json", tmp_path / "new.json"

    with open(old, "w", encoding="utf-8") as fh:
        json.dump(day, fh, ensure_ascii=False, separators=(",", ":"))
    atomic_io.write_json_atomic(str(new), day, ensure_ascii=False, separators=(",", ":"))

    assert old.read_bytes() == new.read_bytes()
    assert new.read_bytes()[-1:] != b"\n"


def test_write_json_atomic_matches_json_dump_indented_bytes(tmp_path):
    """An indented file keeps json.dump's bytes, including the platform newline translation."""
    doc = {"session": "2026-11-03", "notes": {"AAA": "one sentence"}}
    old, new = tmp_path / "old.json", tmp_path / "new.json"

    with open(old, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    size = atomic_io.write_json_atomic(str(new), doc, ensure_ascii=False, indent=1)

    assert old.read_bytes() == new.read_bytes()
    assert size == len(new.read_bytes())


PUBLIC_DATA_WRITERS = (
    "advisor_analysis.py", "advisor_gemini.py", "advisor_pi.py", "archetypes.py", "barfi_15m.py", "build_edge.py",
    "build_ep.py", "build_ipo.py", "build_leaders.py", "build_monitor.py", "build_rts.py", "build_setups.py",
    "chart_review.py", "cluster_radar.py", "decisions.py", "edge_stats.py", "event_guard.py", "jlaw_edges.py",
    "market_state.py", "member_history.py", "readings.py", "refresh_all.py", "snipe_ledger.py", "stamps.py",
    "tf_read.py", "theme_tells.py",
)

ALLOWED_DIRECT_WRITES = {
    "archetypes.py": ("open(tmp, 'w'",),                                  # design/data/archetype_state.json
    "build_leaders.py": ("open(CACHE, 'wb')",),                           # web/tools/.leaders_cache.pkl
    "build_setups.py": ("open(LOG, 'w'",),                                # web/data/focus_log.jsonl
    "decisions.py": ("open(tmp, 'w'",),                                   # tmp, then replace_with_retry
    "market_state.py": ("open(tmp, \"w\"", "json.dump(payload, fh"),     # tmp, then replace_with_retry
    "refresh_all.py": ("open(LOG, 'a'", "os.fdopen(fd, 'w'", "json.dump(doc, fh",  # log + tmp
                       "shutil.copytree", "shutil.copyfile(src, tmp)"),             # snapshot copy / restore tmp
    "snipe_ledger.py": ("open(tmp, 'w'",),                                # design/data/snipe_ledger.jsonl
}

DIRECT_WRITE = re.compile(r"json\.dump\(|open\([^\n]*['\"](?:w|wb|a)['\"]|\.write_text\(|\.write_bytes\(|shutil\.copy")


def test_no_direct_public_data_writes_remain():
    here = Path(__file__).resolve().parent
    offenders = []
    for name in PUBLIC_DATA_WRITERS:
        allowed = ALLOWED_DIRECT_WRITES.get(name, ())
        for lineno, line in enumerate((here / name).read_text(encoding="utf-8").splitlines(), 1):
            if DIRECT_WRITE.search(line) and not any(a in line for a in allowed):
                offenders.append(f"{name}:{lineno}: {line.strip()}")
    assert offenders == [], "direct writes to public/data remain:\n" + "\n".join(offenders)
