"""S-25 protection snapshot: hash every file this node must not move, plus a
metadata-only inventory of the history store.

Usage: C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s25_protection_check.py before|after
Writes: views/audit/s25/protection_<label>.json
Stdlib only. Never writes product data.
Attribution-ID: attr-satmaps-s25-track-refresh-20261004-sub01
"""
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Files this node must NOT move. The isolated refresh writes ONLY under
# views/audit/s25/ and views/staging/ (new files); no canonical or product file
# is edited. The track-record files are ALSO protected by the S-53/S-55 lanes'
# protection checks - which is exactly why this node refreshes into an isolated
# audit directory and proves byte-parity instead of rewriting them.
FILES = [
    "build_theme_matrix.py",
    "ui/js/app.js",
    "ui/js/today.js",
    "ui/css/hero.css",
    "ui/html/shell.html",
    "../data/bhavcopy/sec_bhavdata_full_02102026.csv",
    "design/data/track_record.json",
    "design/data/track_record_full.json",
    "design/data/track_record_gz.json",
    "design/data/call_scores.jsonl",
    "market_map_2026-10-01.html",
    "views/staging/s40_plans_compare_20261004_hermes_sub01.html",
    "views/staging/s53_ipo_casebook_20261004_hermes_sub01.html",
    "history/snapshots/2026-10-01.parquet",
    # engine lane (S-23, concurrent) - listed so a move is attributed, never silent
    "config/gates.json",
    "tools/build_edge_table_v2.py",
    "tools/trade_sim.py",
    "tools/build_track_record.py",
    "tools/score_calls.py",
    "tools/test_track_record.py",
    # loop-owned files (other writers append; attribution only)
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
    out_dir = ROOT / "views" / "audit" / "s25"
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
