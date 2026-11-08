#!/usr/bin/env python3
"""T4 probe — track-record freshness check (build_theme_matrix.check_track_record_freshness).

In-process: imports build_theme_matrix and calls the freshness function DIRECTLY. No build is
run (build_theme_matrix.py is never executed as a script; only imported).

Checks:
  (a) REAL files + their own record endpoint                 -> NO warning
  (b) REAL files + the following calendar day                -> both records warn, exact commands
  (c) SYNTHETIC stale pair (2026-09-18 / 2026-09-17)         -> warning text, no exception
  (d) session_end ABSENT -> the generated_at date is the fallback source (named in the line)
  (e) record NEWER than the build day -> no warning
  (f) absent / broken / undatable / no-session-day inputs -> never raises, never fails the build
  (g) the printed commands match tools/build_track_record.py's real CLI (flags + paths)
  (h) the call is wired into build_payload_full, after both embeds and before assert_payload_schema

Usage:  python tools/check_track_freshness.py     (exit 0 = all PASS, exit 1 = a FAIL)
"""
from __future__ import annotations

import contextlib
import io
import json
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import build_theme_matrix as b  # noqa: E402

FAILURES: list[str] = []
CHECKS = 0

SESSION = "2026-09-21"          # fixed synthetic-fixture build day; real-file dates are read below
V1_CMD = b.TRACK_RECORD_REFRESH_CMD
GZ_CMD = b.TRACK_RECORD_GZ_REFRESH_CMD


def check(name: str, ok: bool, detail: str = "") -> None:
    global CHECKS
    CHECKS += 1
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  — {detail}" if detail else ""))
    if not ok:
        FAILURES.append(f"{name}: {detail}")


def run(session_day, v1_doc=None, gz_doc=None) -> tuple[list[str], str, Exception | None]:
    """Call the freshness check with stderr captured. Returns (returned lines, stderr text, exc)."""
    err = io.StringIO()
    exc: Exception | None = None
    try:
        with contextlib.redirect_stderr(err):
            lines = b.check_track_record_freshness(session_day, v1_doc=v1_doc, gz_doc=gz_doc)
    except Exception as _exc:  # noqa: BLE001 — the probe must record, not crash, on a raise
        lines, exc = [], _exc
    return lines, err.getvalue(), exc


def stderr_warn_lines(text: str) -> list[str]:
    return [ln for ln in text.splitlines() if ln.startswith("[warn]")]


print("== real files ==")
v1_doc = b.load_track_record()
wrapper = b.load_track_record_gz_wrapper()
blob = b.load_track_record_gz()
real_v1_day = (v1_doc or {}).get("session_end")
try:
    real_build_day = date.fromisoformat(real_v1_day)
except (TypeError, ValueError):
    real_build_day = None
real_gz_day = str((wrapper or {}).get("generated_at") or "")[:10]
try:
    _gz_dt = date.fromisoformat(real_gz_day) if real_gz_day else real_build_day
except (TypeError, ValueError):
    _gz_dt = real_build_day
real_next_day = (max(real_build_day, _gz_dt) + timedelta(days=1)).isoformat() if real_build_day else None
check("(real) design/data/track_record.json present with a usable session_end",
      isinstance(v1_doc, dict) and real_build_day is not None, f"session_end={real_v1_day!r}")
check("(real) packed wrapper parsed; carries generated_at, no session_end of its own",
      isinstance(wrapper, dict) and isinstance(wrapper.get("generated_at"), str)
      and "session_end" not in wrapper,
      f"generated_at={wrapper.get('generated_at')!r} keys={sorted(wrapper or {})[:6]}…")
check("(real) load_track_record_gz() still returns the blob STRING (embed contract unchanged)",
      isinstance(blob, str) and blob == (wrapper or {}).get("blob"), f"blob chars={len(blob or '')}")

lines, err, exc = run(real_v1_day)
check("(a) REAL files + real session day -> no warning, no exception",
      exc is None and lines == [] and stderr_warn_lines(err) == [],
      f"lines={lines} stderr={stderr_warn_lines(err)} exc={exc!r}")

lines, err, exc = run(real_next_day)
v1_line = next((ln for ln in lines if "trackRecord stale" in ln), "")
gz_line = next((ln for ln in lines if "trackRecordGz stale" in ln), "")
check("(b) REAL files + next session day -> BOTH records warn (v1 + packed), no exception",
      exc is None and len(lines) == 2 and v1_line and gz_line, f"lines={lines} exc={exc!r}")
check("(b) v1 line is the one-line stale form with its exact refresh command",
      v1_line == (f"[warn] trackRecord stale: record session_end {real_v1_day} < build session "
                  f"{real_next_day} - refresh: {V1_CMD} (future: build_theme_matrix --refresh-track-record)"),
      v1_line)
check("(b) packed line dates the record from the WRAPPER generated_at and prints its own command",
      gz_line.startswith(f"[warn] trackRecordGz stale: record generated_at {real_gz_day} < build session {real_next_day} ")
      and GZ_CMD in gz_line,
      gz_line)
check("(b) the warnings reached STDERR (printed, not only returned)",
      stderr_warn_lines(err) == lines, f"stderr={stderr_warn_lines(err)}")

print("== synthetic stale pair ==")
synthetic_v1 = {"schema": 1, "session_end": "2026-09-18", "generated_at": "2026-09-18T17:43:26Z"}
synthetic_gz = {"schema": 3, "encoding": "gzip+base64", "generated_at": "2026-09-17T21:33:56Z"}
lines, err, exc = run(SESSION, v1_doc=synthetic_v1, gz_doc=synthetic_gz)
check("(c) synthetic stale pair -> two warnings, exact commands, no exception",
      exc is None and len(lines) == 2
      and lines[0] == (f"[warn] trackRecord stale: record session_end 2026-09-18 < build session "
                       f"{SESSION} - refresh: {V1_CMD} (future: build_theme_matrix --refresh-track-record)")
      and lines[1] == (f"[warn] trackRecordGz stale: record generated_at 2026-09-17 < build session "
                       f"{SESSION} - refresh: {GZ_CMD} (future: build_theme_matrix --refresh-track-record)"),
      f"lines={lines} exc={exc!r}")
check("(c) each warning is ONE line (a stale record must not flood the build log)",
      all("\n" not in ln for ln in lines) and len(stderr_warn_lines(err)) == 2,
      f"stderr lines={len(stderr_warn_lines(err))}")
for ln in lines:
    print(f"       {ln}")

print("== date-source fallback / boundary ==")
lines, err, exc = run(SESSION, v1_doc={"generated_at": "2026-09-18T17:43:26Z"}, gz_doc={"session_end": SESSION})
check("(d) session_end absent -> generated_at date is used and NAMED in the line",
      exc is None and len(lines) == 1 and lines[0].startswith(
          "[warn] trackRecord stale: record generated_at 2026-09-18 ")
      and V1_CMD in lines[0],
      f"lines={lines} exc={exc!r}")
lines, err, exc = run(SESSION, v1_doc={"session_end": "2026-09-22"}, gz_doc={"generated_at": "2026-09-21T00:00:00Z"})
check("(e) record day >= build session day -> no warning (strictly older only)",
      exc is None and lines == [], f"lines={lines} exc={exc!r}")

print("== never fails the build ==")
lines, err, exc = run(None, v1_doc={"session_end": "2000-01-01"}, gz_doc={"session_end": "2000-01-01"})
check("(f) session_day None -> no warning, no exception", exc is None and lines == [], f"exc={exc!r} lines={lines}")
lines, err, exc = run("not-a-date", v1_doc={"session_end": "2000-01-01"}, gz_doc={"session_end": "2000-01-01"})
check("(f) unparsable session_day -> no warning, no exception", exc is None and lines == [], f"exc={exc!r} lines={lines}")
lines, err, exc = run(SESSION, v1_doc=["not", "a", "dict"], gz_doc=42)
check("(f) non-dict (broken) documents -> 'undatable' warning only, no exception",
      exc is None and len(lines) == 2 and all("undatable" in ln for ln in lines),
      f"exc={exc!r} lines={lines}")
lines, err, exc = run(SESSION, v1_doc={"session_end": "garbage", "generated_at": 17},
                      gz_doc={"session_end": SESSION})
check("(f) undatable record -> one honest 'undatable' warning (with the command), no exception",
      exc is None and len(lines) == 1 and lines[0].startswith("[warn] trackRecord undatable:")
      and V1_CMD in lines[0], f"lines={lines} exc={exc!r}")
lines, err, exc = run(SESSION, v1_doc=None, gz_doc=None)
check("(f) absent records on disk are not a warning path here (keys are simply not embedded)",
      exc is None and lines == [], f"exc={exc!r} lines={lines}")

print("== CLI + wiring proof (source-level, no build) ==")
tool_src = (ROOT / "tools" / "build_track_record.py").read_text(encoding="utf-8")
check("(g) the v1 command's flags/path exist in tools/build_track_record.py's real CLI",
      '"--out"' in tool_src and 'design" / "data" / "track_record.json"' in tool_src, V1_CMD)
check("(g) the packed command's flags/path exist in tools/build_track_record.py's real CLI",
      '"--pack"' in tool_src and '"--pack-only"' in tool_src
      and 'design" / "data" / "track_record_gz.json"' in tool_src, GZ_CMD)
build_src = (ROOT / "build_theme_matrix.py").read_text(encoding="utf-8")
fn_start = build_src.index("def build_payload_full(")
fn_body = build_src[fn_start:build_src.index("\ndef ", fn_start)]
i_call = fn_body.index("check_track_record_freshness(session_day, v1_doc=_track_record)")
i_v1 = fn_body.index('payload["trackRecord"] = _track_record')
i_gz = fn_body.index('payload["trackRecordGz"] = _track_record_gz')
i_assert = fn_body.index("assert_payload_schema(payload)")
check("(h) freshness call sits in build_payload_full AFTER both embeds resolve",
      i_v1 < i_call and i_gz < i_call, f"v1@{i_v1} gz@{i_gz} call@{i_call}")
check("(h) freshness call runs BEFORE assert_payload_schema (payload is untouched by it)",
      i_call < i_assert, f"call@{i_call} assert@{i_assert}")
check("(h) the call passes the already-loaded v1 doc and the build's own session_day",
      "check_track_record_freshness(session_day, v1_doc=_track_record)" in fn_body, "call literal present")

print()
if FAILURES:
    print(f"RECEIPT: {CHECKS - len(FAILURES)} passed, {len(FAILURES)} failed")
    for f in FAILURES:
        print(f"  - FAILED: {f}")
    sys.exit(1)
print(f"RECEIPT: {CHECKS} passed, 0 failed")
