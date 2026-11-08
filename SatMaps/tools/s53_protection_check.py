"""S-53 protection snapshot: hash the files this node must not change, plus a
metadata-only inventory of the history store (count/bytes/latest mtime).

Usage: py -3.14 tools/s53_protection_check.py before|freeze|after
Writes: views/audit/s53/protection_<label>.json
Stdlib only. Never writes product data.
Attribution-ID: attr-satmaps-s53-ipo-casebook-20261004-sub01
"""
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Files that must NOT move during the S-53 window (plus the files this node
# edits, which the compare tool allows to move in the edit window only).
FILES = [
    "build_theme_matrix.py",
    "ui/js/lab.js",
    "ui/css/lab.css",
    "ui/js/setup_explanations.js",
    "ui/js/app.js",
    "ui/js/theme_analytics.js",
    "ui/js/levels.js",
    "ui/html/shell.html",
    "ui/css/app.css",
    "../data/bhavcopy/sec_bhavdata_full_02102026.csv",
    "design/data/ipo_identity.json",
    "design/data/ipo_identity.parquet",
    "design/data/ipo_identity_ingest_state.json",
    "design/data/ipo_in_year_2026-09-23.csv",
    "design/data/ipo_manual_units.json",
    "design/data/ipo_manual_coverage_manifest.json",
    "design/data/focus_zone_log.jsonl",
    "design/data/track_record.json",
    "design/data/track_record_full.json",
    "design/data/track_record_gz.json",
    "design/build_graph_spec_v1.json",
    "design/MODEL_WORK_LOG.jsonl",
    "design/data/ipo_casebook.json",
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
    out_dir = ROOT / "views" / "audit" / "s53"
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
    out = out_dir / f"protection_{label}.json"
    out.write_text(json.dumps(snapshot, indent=1), encoding="utf-8")
    for rel, rec in snapshot["files"].items():
        print(f"{rec['sha256'][:16]}  {rec['bytes']:>12}  {rel}")
    print(f"history: {snapshot['history']}")
    if missing:
        print("MISSING:", missing)
    print("wrote", out.relative_to(ROOT).as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
