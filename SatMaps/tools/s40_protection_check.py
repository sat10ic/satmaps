"""S-40 protection snapshot: hash the files this node must NOT change, plus a
metadata-only inventory of the history store (count/bytes/latest mtime).

Usage: py -3.14 tools/s40_protection_check.py before|freeze|after
Writes: views/audit/s40/protection_<label>.json
Stdlib only. Never writes product data.
Attribution-ID: attr-satmaps-s40-plans-compare-20261004-sub01
"""
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Files in scope for the S-40 window: the two sources this node edits (allowed
# to move in the EDIT window only) plus every protected input this node must
# leave byte-identical (canonical artifact, accepted baseline, engine-lane
# files, frozen build input, graph/loop files, work log).
FILES = [
    "ui/js/today.js",                     # edited by S-40 (edit window only)
    "ui/css/hero.css",                    # edited by S-40 (edit window only)
    "build_theme_matrix.py",
    "ui/js/app.js",
    "ui/js/levels.js",
    "ui/js/card.js",
    "ui/js/explore.js",
    "ui/html/shell.html",
    "ui/css/app.css",
    "ui/css/lab.css",
    "ui/css/live_facet.css",
    "market_map_2026-10-01.html",
    "views/staging/s53_ipo_casebook_20261004_hermes_sub01.html",
    "../data/bhavcopy/sec_bhavdata_full_02102026.csv",
    "config/gates.json",
    "tools/build_edge_table_v2.py",
    "tools/trade_sim.py",
    "design/data/EDGE_TABLE_V2_CELLS.json",
    "design/data/EDGE_TABLE_V2_CELLS_NET_R_2026-10-04.json",
    "design/data/EDGE_TABLE_V2_COST_LADDER_2026-10-04.json",
    "design/data/EDGE_TABLE_V2_ERA_MULTIPLICITY_2026-10-04.json",
    "design/data/EDGE_TABLE_V2_NET_R_DIFF_2026-10-04.json",
    "design/data/ipo_casebook.json",
    "design/data/ipo_manual_units.json",
    "design/data/focus_zone_log.jsonl",
    "design/build_graph_spec_v1.json",
    "design/MODEL_WORK_LOG.jsonl",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def history_inventory(store: Path) -> dict:
    count = 0
    total = 0
    latest = None
    for path in store.rglob("*"):
        if not path.is_file():
            continue
        count += 1
        stat = path.stat()
        total += stat.st_size
        stamp = dt.datetime.fromtimestamp(stat.st_mtime, tz=dt.timezone.utc)
        if latest is None or stamp > latest:
            latest = stamp
    return {
        "files": count,
        "bytes": total,
        "latestMtimeUtc": latest.isoformat() if latest else None,
    }


def main() -> int:
    label = sys.argv[1] if len(sys.argv) > 1 else "before"
    out_dir = ROOT / "views" / "audit" / "s40"
    out_dir.mkdir(parents=True, exist_ok=True)
    snapshot = {
        "label": label,
        "capturedAtUtc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "files": {},
        "history": history_inventory(ROOT / "history"),
    }
    missing = []
    for rel in FILES:
        path = (ROOT / rel).resolve()
        if path.is_file():
            snapshot["files"][rel] = {"sha256": sha256(path), "bytes": path.stat().st_size}
        else:
            missing.append(rel)
    snapshot["missing"] = missing
    out = out_dir / ("protection_%s.json" % label)
    out.write_text(json.dumps(snapshot, indent=1), encoding="utf-8")
    for rel, rec in snapshot["files"].items():
        print("%s  %12d  %s" % (rec["sha256"][:16], rec["bytes"], rel))
    print("history: %s" % snapshot["history"])
    if missing:
        print("MISSING:", missing)
    print("wrote", out.relative_to(ROOT).as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
