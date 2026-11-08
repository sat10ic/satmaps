#!/usr/bin/env python3
"""S-60 protection snapshot: hash the files this node must not change (canonical
artifacts, frozen inputs, the orchestrator-remediated sources this node must not
clobber, the graph) plus a metadata-only inventory of the history store.

Usage: py -3.14 tools/s60_protection_check.py before|after
Writes: views/audit/s60/protection_<label>.json
Stdlib only. Never writes product data.
Attribution-ID: attr-satmaps-s60-data-needed-graphic-20261004-sub01
"""
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# must NOT change across this node's build window (canonical artifacts, frozen
# inputs, orchestrator 2026-10-04 remediation files, the graph spec)
MUST_NOT_CHANGE = [
    "market_map_2026-10-01.html",
    "market_map_2026-09-28.html",
    "../data/bhavcopy/sec_bhavdata_full_02102026.csv",
    "design/build_graph_spec_v1.json",
    "ui/html/shell.html",
    "ui/js/app.js",
    "ui/js/card.js",
    "ui/js/levels.js",
    "ui/js/copy.js",
    "ui/js/live_facet.js",
    "ui/js/breadth_command.js",
    "ui/css/app.css",
    "ui/css/hero.css",
    "ui/css/lab.css",
    "ui/css/live_facet.css",
    "design/data/ipo_identity.json",
    "design/data/ipo_identity.parquet",
    "design/data/ipo_identity_ingest_state.json",
    "design/data/focus_zone_log.jsonl",
    "design/data/track_record.json",
    "design/data/ep_earnings.jsonl",
]

# this node's own sources (listed so the compare can name them; changes here are
# the node's intended edits, not protection failures)
NODE_SOURCES = [
    "build_theme_matrix.py",
    "ui/js/needed.js",
    "ui/css/newsprint_needed.css",
    "ui/js/screener.js",
    "tools/test_s60_needed.cjs",
    "tools/s60_fixture_specs.json",
    "design/MODEL_WORK_LOG.jsonl",
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    label = sys.argv[1] if len(sys.argv) > 1 else "before"
    out = {"label": label, "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "must_not_change": {}, "node_sources": {}, "history": {}, "staging": {}}
    for group, files in (("must_not_change", MUST_NOT_CHANGE), ("node_sources", NODE_SOURCES)):
        for rel in files:
            p = ROOT / rel
            out[group][rel] = sha(p) if p.exists() else "MISSING"
    hd = ROOT / "history"
    if hd.is_dir():
        files = [f for f in hd.rglob("*") if f.is_file()]
        out["history"] = {
            "files": len(files),
            "bytes": sum(f.stat().st_size for f in files),
            "latest_mtime": max((f.stat().st_mtime for f in files), default=0),
        }
    st = ROOT / "views" / "staging"
    for f in sorted(st.glob("s60_*.html")):
        out["staging"][f.name] = {"sha256": sha(f), "bytes": f.stat().st_size}
    dest = ROOT / "views" / "audit" / "s60" / f"protection_{label}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"wrote {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
