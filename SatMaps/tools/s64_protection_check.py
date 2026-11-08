#!/usr/bin/env python3
"""S-64 protection snapshot: hash the files this node must not change (canonical
artifacts, frozen input, the S-63 delivered sources this node REUSES but must not
fork, the 2026-10-04/05 orchestrator remediation sources this node does NOT touch,
the S-60 shared contract files, identity/track-record data) plus the remediation
fix-strings that must stay present in the files this node DOES touch, and a
metadata-only inventory of the history store and the staging artifacts.

Usage: python tools/s64_protection_check.py before|after
Writes: views/audit/s64/protection_<label>.json
Stdlib only. Never writes product data.
Attribution-ID: attr-satmaps-s64-watchlist-feed-health-20261005-sub01
"""
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# must NOT change across this node's build window (canonical artifacts, frozen input,
# the S-63 delivered model layer this node reuses, orchestrator 2026-10-04/05
# remediation files this node does not touch, the S-60 shared contract files,
# identity/track-record data)
MUST_NOT_CHANGE = [
    "market_map_2026-10-01.html",
    "market_map_2026-09-28.html",
    "../data/bhavcopy/sec_bhavdata_full_02102026.csv",
    "ui/js/card.js",
    "ui/js/levels.js",
    "ui/js/copy.js",
    "ui/js/live_facet.js",
    "ui/js/breadth_command.js",
    "ui/js/screener.js",
    "ui/js/app.js",
    "ui/js/today.js",
    "ui/js/needed.js",
    "ui/css/app.css",
    "ui/css/hero.css",
    "ui/css/newsprint_needed.css",
    "ui/css/live_facet.css",
    "ui/js/lab.js",
    "ui/css/lab.css",
    "ui/js/obs_facet.js",
    "ui/css/obs_facet.css",
    "design/data/ipo_identity.json",
    "design/data/ipo_identity.parquet",
    "design/data/ipo_identity_ingest_state.json",
    "design/data/focus_zone_log.jsonl",
    "design/data/track_record.json",
    "design/data/ep_earnings.jsonl",
]

# ORCHESTRATOR-MANAGED: the orchestrator claims/dispatches nodes by editing the
# graph spec directly (S-64 -> RUNNING + dispatch note). A move here is recorded
# with the node note as evidence, never treated as a child edit.
ORCHESTRATOR_MANAGED = [
    "design/build_graph_spec_v1.json",
]

# this node's own sources (listed so the compare can name them; changes here are
# the node's intended edits, not protection failures)
NODE_SOURCES = [
    "ui/html/shell.html",
    "ui/js/explore.js",
    "ui/js/feed_health.js",
    "ui/css/feed_health.css",
    "build_theme_matrix.py",
    "tools/live_shortlist/make_s64_fixtures.py",
    "tools/live_shortlist/fixtures/s64_fixture_docs.json",
    "tools/test_s64_feed_health.cjs",
    "tools/s64_cold_review.cjs",
    "tools/s64_protection_check.py",
    "tools/s64_protection_compare.py",
    "design/MODEL_WORK_LOG.jsonl",
]

# Remediation fix-strings (2026-10-04 FIXPASS + audit remediation wave 1) that must
# remain present in the files this node touches — the node builds ON these fixes and
# must never revert them. Checked in both snapshots.
REMEDIATION_GUARDS = {
    "ui/html/shell.html": [
        "The close must be at least 55% of the way from the day's low to its high",
        "Original records and rebuilt snapshots are shown separately",
        "Why these examples passed or failed the checks.",
        "Not known",
    ],
    "ui/js/app.js": [
        "Above 50 DMA",
        "gate-clrange-hint",
    ],
    "ui/js/today.js": [
        "TO TRIGGER",
    ],
    "ui/js/live_facet.js": [
        'tabindex", "-1"',
    ],
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    label = sys.argv[1] if len(sys.argv) > 1 else "before"
    out = {"label": label, "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "must_not_change": {}, "orchestrator_managed": {}, "node_sources": {},
           "remediation_guards": {}, "history": {}, "staging": {}}
    for group, files in (("must_not_change", MUST_NOT_CHANGE), ("orchestrator_managed", ORCHESTRATOR_MANAGED),
                         ("node_sources", NODE_SOURCES)):
        for rel in files:
            p = ROOT / rel
            out[group][rel] = sha(p) if p.exists() else "MISSING"
    for rel, needles in REMEDIATION_GUARDS.items():
        p = ROOT / rel
        if not p.exists():
            out["remediation_guards"][rel] = {"file": "MISSING"}
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        out["remediation_guards"][rel] = {n: (n in text) for n in needles}
    hd = ROOT / "history"
    if hd.is_dir():
        files = [f for f in hd.rglob("*") if f.is_file()]
        out["history"] = {
            "files": len(files),
            "bytes": sum(f.stat().st_size for f in files),
            "latest_mtime": max((f.stat().st_mtime for f in files), default=0),
        }
    st = ROOT / "views" / "staging"
    for f in sorted(list(st.glob("s63*.html")) + list(st.glob("s64*.html"))):
        out["staging"][f.name] = {"sha256": sha(f), "bytes": f.stat().st_size}
    dest = ROOT / "views" / "audit" / "s64" / f"protection_{label}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"wrote {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
