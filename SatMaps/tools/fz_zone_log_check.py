#!/usr/bin/env python
"""tools/fz_zone_log_check.py — the K6 zone-log check for Checkpoint FZ (P3-07).

Runs the BUILDER's own append_focus_zone_log() (build_theme_matrix.py) against a
temp copy of design/data/focus_zone_log.jsonl, twice with the same zone, and
proves:

  · the file carries no duplicate (date, sym) row;
  · the second append of the SAME zone adds ZERO rows (once per build per name);
  · the header (since · n · triggered · above+1R · stopped · avgR at 10 days)
    recomputes from the log alone.

Usage:
  python tools/fz_zone_log_check.py [--json] [--log <path>]

--json prints one JSON object on the last line (the probe parses it).
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LOG = REPO / "design" / "data" / "focus_zone_log.jsonl"
BUILDER = REPO / "build_theme_matrix.py"


def load_builder():
    spec = importlib.util.spec_from_file_location("fz_builder", BUILDER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)          # module-level code only (no build runs)
    return mod


def read_log(path: Path) -> list[dict]:
    out = []
    if not path.exists():
        return out
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except Exception:  # noqa: BLE001
                continue
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--log", default=str(LOG))
    args = ap.parse_args(argv)

    btm = load_builder()
    src = Path(args.log)
    rows = read_log(src)
    keys = [(str(r.get("date"))[:10], str(r.get("sym"))) for r in rows]
    duplicates = len(keys) - len(set(keys))

    tmpdir = Path(tempfile.mkdtemp(prefix="fz_log_"))
    tmp = tmpdir / "focus_zone_log.jsonl"
    if src.exists():
        shutil.copyfile(src, tmp)

    # the zone the builder would log tonight: the log's own last session, taken
    # straight from the file (never invented), plus a stable synthetic zone when
    # the file is still empty.
    last_day = max([str(r.get("date"))[:10] for r in rows], default=None)
    if last_day:
        zone = {"names": [{"sym": r["sym"], "cohort": r.get("cohort"), "status": r.get("status"),
                           "pivot": r.get("trigger"), "stop": r.get("stop"), "target": r.get("target")}
                          for r in rows if str(r.get("date"))[:10] == last_day]}
        day = dt.date.fromisoformat(last_day)
    else:
        zone = {"names": [{"sym": "FZTEST", "cohort": "RS leader", "status": "VCP",
                           "pivot": 100.0, "stop": 95.0, "target": 120.0}]}
        day = dt.date(2026, 9, 22)

    h1 = btm.append_focus_zone_log(zone, day, tmp)
    h2 = btm.append_focus_zone_log(zone, day, tmp)      # the SAME build again
    after = read_log(tmp)
    after_keys = [(str(r.get("date"))[:10], str(r.get("sym"))) for r in after]
    dup_after = len(after_keys) - len(set(after_keys))

    # the header recomputes from the log alone
    n = len(after)
    triggered = sum(1 for r in after if r.get("triggered"))
    stopped = sum(1 for r in after if r.get("stopped"))
    above = sum(1 for r in after if isinstance(r.get("r5"), (int, float)) and r["r5"] >= 1)
    r10 = [r["r10"] for r in after if isinstance(r.get("r10"), (int, float))]
    avg = round(sum(r10) / len(r10), 2) if r10 else None
    header_recomputed = (h2["n"] == n and h2["triggered"] == triggered and h2["stopped"] == stopped
                         and h2["above1r"] == above and h2["avgR"] == avg)

    out = {
        "rows": len(rows), "duplicates": duplicates, "session": last_day,
        "zone_size": len(zone["names"]),
        "double_append_added": h2.get("added", 0),
        "first_append_added": h1.get("added", 0),
        "duplicates_after": dup_after,
        "header": h2, "header_recomputed": header_recomputed,
        "temp_rows": n,
    }
    shutil.rmtree(tmpdir, ignore_errors=True)
    if args.json:
        print(json.dumps(out))
    else:
        print(f"rows {len(rows)} · duplicates {duplicates} · session {last_day}")
        print(f"append #1 added {h1.get('added')} · append #2 added {h2.get('added')} (must be 0)")
        print(f"header: since {h2['since']} n={h2['n']} triggered={h2['triggered']} above+1R={h2['above1r']} "
              f"stopped={h2['stopped']} avgR={h2['avgR']} recomputed={header_recomputed}")
    ok = duplicates == 0 and dup_after == 0 and h2.get("added", 1) == 0 and header_recomputed
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
