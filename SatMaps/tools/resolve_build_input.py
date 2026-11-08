#!/usr/bin/env python
"""Resolve the CURRENT build input for a staging build (DEC-090, 2026-10-05).

The S-28-era frozen pin (`sec_bhavdata_full_02102026.csv`, sha a59ef1a6) went stale
when the nightly advanced the session to 2026-10-05. Building a stale pin against
newer shared derived state empties the price join -> an 8-stock, 17 MB artifact
whose missing payload looks like a size problem but is not.

This resolves in priority order and PRINTS what it chose, so a build console always
records the input it actually used:

  1. `--from-canonical` (default): the session embedded in the newest
     `market_map_*.html` on disk -> the matching bhavcopy file. This is the
     session the tool is actually shipping.
  2. `--newest`: simply the newest `data/bhavcopy/sec_bhavdata_full_*.csv` by mtime.
  3. an explicit `--file` path (use when deliberately reproducing a past session).

Then it prints a DEGENERATE-BUILD tripwire line derived from the newest healthy
build console, so the caller sees the expected `stocks :` baseline before building.

CLI:
  python tools/resolve_build_input.py                      # -> prints the path
  python tools/resolve_build_input.py --json               # machine-readable
  python tools/resolve_build_input.py --file <path>        # verify a pinned path
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BHAV = REPO.parent / "data" / "bhavcopy"
CANON_RE = re.compile(r"^market_map_(\d{4}-\d{2}-\d{2})\.html$")
# a healthy build from this repo reports thousands of traded stocks
MIN_HEALTHY_TRADED = 2000
HEALTHY_MIN_BYTES = 25_000_000


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def newest_canonical() -> tuple[str, Path] | None:
    best = None
    for p in REPO.glob("market_map_*.html"):
        m = CANON_RE.match(p.name)
        if not m:
            continue
        day = m.group(1)
        if best is None or day > best[0]:
            best = (day, p)
    return best


def embedded_session(p: Path) -> str | None:
    """Read the session the shipped artifact actually carries (payload, not filename)."""
    try:
        with p.open("r", encoding="utf-8", errors="replace") as f:
            head = f.read(8_000_000)
    except OSError:
        return None
    m = re.search(r'"session"\s*:\s*"(\d{4}-\d{2}-\d{2})"', head)
    return m.group(1) if m else None


def bhav_for(day: str) -> Path | None:
    """bhavcopy file whose CONTENT is that session (the date in the filename is the
    dd-mm-yyyy download date, which is not always the session)."""
    want = set()
    y, mth, d = day.split("-")
    want.add(f"sec_bhavdata_full_{d}{mth}{y}.csv")
    want.add(f"cm_{d}{mth.upper()}{y[2:]}bhav.csv")
    for name in want:
        p = BHAV / name
        if p.exists():
            return p
    return None


def newest_bhav() -> Path | None:
    files = [p for p in BHAV.glob("sec_bhavdata_full_*.csv")] + [p for p in BHAV.glob("cm_*bhav.csv")]
    return max(files, key=lambda p: p.stat().st_mtime) if files else None


def health_baseline() -> dict:
    """The most recent build console that reported a healthy traded count."""
    out = {"traded": None, "source": None, "bytes": None}
    logs = sorted((REPO / "views" / "audit").glob("s*/s*_build_console*.txt"))
    for p in reversed(logs):
        t = p.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"stocks\s*:\s*(\d+)\s+traded", t)
        if not m:
            continue
        n = int(m.group(1))
        if n >= MIN_HEALTHY_TRADED:
            out.update(traded=n, source=str(p.relative_to(REPO)))
            break
    return out


def resolve(mode: str, explicit: str | None) -> dict:
    if explicit:
        p = Path(explicit)
        if not p.exists():
            p = REPO.parent / "data" / "bhavcopy" / Path(explicit).name
        if not p.exists():
            print(f"[input] ERROR: pinned file not found: {explicit}", file=sys.stderr)
            return {"ok": False, "path": None, "mode": "explicit"}
        return {"ok": True, "path": p, "mode": "explicit-pinned",
                "note": "pinned path: only valid while no nightly has fired since it was taken"}

    canon = newest_canonical()
    if mode in ("from-canonical", "auto") and canon:
        day, cpath = canon
        session = embedded_session(cpath) or day
        b = bhav_for(session)
        if b:
            return {"ok": True, "path": b, "mode": "from-canonical",
                    "canonical": cpath.name, "canonical_session": session}

    b = newest_bhav()
    if b:
        return {"ok": True, "path": b, "mode": "newest-mtime"}
    return {"ok": False, "path": None, "mode": mode}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", help="verify a pinned path instead of resolving")
    ap.add_argument("--from-canonical", action="store_true")
    ap.add_argument("--newest", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    mode = "newest" if a.newest else "from-canonical"
    r = resolve(mode, a.file)

    hb = health_baseline()
    if not r["ok"]:
        print(json.dumps({"ok": False, "error": "no bhavcopy input could be resolved"}))
        return 2

    p: Path = r["path"]
    info = {
        "ok": True,
        "mode": r["mode"],
        "path": str(p),
        "name": p.name,
        "sha256": _sha(p),
        "bytes": p.stat().st_size,
        "mtime": p.stat().st_mtime,
        "healthy_baseline": hb,
        "tripwire": {
            "min_traded": MIN_HEALTHY_TRADED,
            "min_artifact_bytes": HEALTHY_MIN_BYTES,
            "if_below": "DEGENERATE BUILD - the price join emptied; do not accept this artifact",
        },
    }
    if r.get("canonical"):
        info["canonical"] = r["canonical"]
        info["canonical_session"] = r["canonical_session"]

    if a.json:
        print(json.dumps(info, indent=1))
    else:
        print(f"[input] mode      : {info['mode']}")
        if info.get("canonical"):
            print(f"[input] canonical : {info['canonical']} (session {info['canonical_session']})")
        print(f"[input] file      : {info['name']}")
        print(f"[input] sha256    : {info['sha256'][:32]}")
        print(f"[input] bytes     : {info['bytes']:,}")
        if hb.get("traded"):
            print(f"[input] baseline  : {hb['traded']} traded (from {hb['source']})")
        print(f"[input] tripwire  : a build reporting < {MIN_HEALTHY_TRADED} traded, or an artifact "
              f"< {HEALTHY_MIN_BYTES:,} bytes, is DEGENERATE - reject it")
        print(f"\nBUILD WITH: --file {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())