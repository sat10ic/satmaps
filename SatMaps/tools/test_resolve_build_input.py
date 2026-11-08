#!/usr/bin/env python
"""Tests for tools/resolve_build_input.py (DEC-090).

The bug this guards: a staging build pinned to a superseded bhavcopy silently
produced an 8-stock / 17 MB artifact. The resolver must (a) pick the session the
shipped canonical actually carries, (b) refuse a pinned path silently, (c) print
a degenerate-build tripwire, (d) never report a healthy baseline it cannot back.

Run: C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_resolve_build_input.py
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))

import resolve_build_input as R  # noqa: E402

CHECKS: list[tuple[str, bool, str]] = []


def ck(name: str, ok: bool, detail: str = "") -> None:
    CHECKS.append((name, bool(ok), detail))


def test_constants_are_the_incident_thresholds() -> None:
    # measured from the incident: the degenerate build reported 8 traded / 17,344,373 bytes
    ck("min healthy traded is above the degenerate 8", R.MIN_HEALTHY_TRADED > 8, R.MIN_HEALTHY_TRADED)
    ck("min healthy bytes is above the degenerate 17.3 MB", R.HEALTHY_MIN_BYTES > 17_344_373, R.HEALTHY_MIN_BYTES)
    ck("min healthy traded matches the measured healthy builds",
       R.MIN_HEALTHY_TRADED <= 2934, R.MIN_HEALTHY_TRADED)


def test_canonical_session_is_read_from_the_payload_not_the_filename() -> None:
    canon = R.newest_canonical()
    ck("a canonical artifact exists", canon is not None)
    if not canon:
        return
    day, path = canon
    sess = R.embedded_session(path)
    ck("canonical payload carries a session", bool(sess), sess)
    ck("payload session is the newer one, not a stale pin",
       sess == max(day, sess or day), (day, sess))
    # the resolved input must be the bhavcopy for THAT session, not for the filename date
    r = R.resolve("from-canonical", None)
    ck("from-canonical resolves", r["ok"])
    if r["ok"]:
        ck("resolved from the canonical's session", r["mode"] == "from-canonical", r["mode"])
        ck("resolver names the canonical it followed", r.get("canonical_session") == sess,
           (r.get("canonical_session"), sess))
        ck("resolved file exists and is non-trivial", r["path"].stat().st_size > 100_000,
           r["path"].stat().st_size)
        # the incident pin must NOT be what a from-canonical resolve returns today
        ck("resolver does not return the superseded S-28 pin",
           r["path"].name != "sec_bhavdata_full_02102026.csv", r["path"].name)


def test_explicit_pin_is_honoured_but_flagged() -> None:
    p = R.BHAV / "sec_bhavdata_full_02102026.csv"
    if not p.exists():
        return
    r = R.resolve("auto", str(p))
    ck("an explicit pin is honoured", r["ok"] and r["path"].name == p.name, r.get("mode"))
    ck("an explicit pin is labelled as a pin", "pinned" in r["mode"], r["mode"])
    ck("the pin warns about nightly freshness", "nightly" in r.get("note", ""), r.get("note"))


def test_missing_pin_fails_closed() -> None:
    r = R.resolve("auto", "definitely_not_a_real_file_12345.csv")
    ck("a missing pin fails closed (never a silent default)", r["ok"] is False, r)


def test_health_baseline_is_backed_by_a_real_console() -> None:
    hb = R.health_baseline()
    if hb.get("traded") is None:
        return
    ck("baseline traded is above the degenerate count", hb["traded"] >= R.MIN_HEALTHY_TRADED, hb["traded"])
    src = REPO / hb["source"]
    ck("baseline names a console that exists", src.exists(), hb["source"])
    t = src.read_text(encoding="utf-8", errors="replace")
    ck("baseline console really reports that count", f"{hb['traded']} traded" in t, hb["source"])


def test_cli_prints_the_tripwire_and_a_buildable_command() -> None:
    r = subprocess.run([sys.executable, str(HERE / "resolve_build_input.py")],
                       capture_output=True, text=True, cwd=str(REPO))
    ck("CLI exits 0", r.returncode == 0, r.stderr[-200:])
    out = r.stdout
    ck("CLI prints the resolved file", "file      :" in out, out[:200])
    ck("CLI prints the sha", "sha256" in out)
    ck("CLI prints the degenerate-build tripwire", "DEGENERATE" in out)
    ck("CLI emits a --file command", "BUILD WITH: --file" in out)
    j = subprocess.run([sys.executable, str(HERE / "resolve_build_input.py"), "--json"],
                       capture_output=True, text=True, cwd=str(REPO))
    ck("CLI --json parses", j.returncode == 0)
    try:
        d = json.loads(j.stdout)
        ck("json carries path+sha+baseline+tripwire",
           all(k in d for k in ("path", "sha256", "healthy_baseline", "tripwire")), sorted(d))
        ck("json tripwire names both thresholds",
           d["tripwire"]["min_traded"] == R.MIN_HEALTHY_TRADED
           and d["tripwire"]["min_artifact_bytes"] == R.HEALTHY_MIN_BYTES, d["tripwire"])
    except Exception as exc:  # noqa: BLE001
        ck("json parses", False, str(exc))


def main() -> int:
    test_constants_are_the_incident_thresholds()
    test_canonical_session_is_read_from_the_payload_not_the_filename()
    test_explicit_pin_is_honoured_but_flagged()
    test_missing_pin_fails_closed()
    test_health_baseline_is_backed_by_a_real_console()
    test_cli_prints_the_tripwire_and_a_buildable_command()
    passed = sum(1 for _, ok, _ in CHECKS if ok)
    for name, ok, detail in CHECKS:
        if not ok:
            print(f"FAIL {name} {detail}")
    print(f"RECEIPT: {passed} passed, {len(CHECKS) - passed} failed")
    return 0 if passed == len(CHECKS) else 1


if __name__ == "__main__":
    raise SystemExit(main())