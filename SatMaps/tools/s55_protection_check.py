"""S-55 protection snapshot: hash the files this node must not change, plus a
metadata-only inventory of the history store (count/bytes/latest mtime).

Usage: py -3.14 tools/s55_protection_check.py before|after
Writes: views/audit/s55/protection_<label>.json
Stdlib only. Never writes product data.
Attribution-ID: attr-satmaps-s55-ep-event-board-20261004-sub01
"""
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    # S-55 source files (expected to change; listed so the compare can name them)
    "build_theme_matrix.py",
    "ui/js/lab.js",
    "ui/css/lab.css",
    "design/MODEL_WORK_LOG.jsonl",
    # frozen inputs / canonical artifacts that must NOT change
    "../data/bhavcopy/sec_bhavdata_full_02102026.csv",
    "indicators/90_reference/EP.json",
    "indicators/90_reference/EP.txt",
    "design/data/ep_reference_extract.json",
    "design/data/ep_earnings.jsonl",
    "design/data/ep_earnings.meta.json",
    "design/data/ipo_identity.json",
    "design/data/ipo_identity.parquet",
    "design/data/ipo_identity_ingest_state.json",
    "design/data/ipo_in_year_2026-09-23.csv",
    "design/data/focus_zone_log.jsonl",
    "design/data/track_record.json",
    "design/data/track_record_full.json",
    "design/data/track_record_gz.json",
    "design/build_graph_spec_v1.json",
    "design/SPEC_LOOP_CONTRACT_2026-09-29.md",
    "ui/js/app.js",
    "ui/js/card.js",
    "ui/js/explore.js",
    "ui/html/shell.html",
    "ui/payload_schema.json",
    "views/audit/s50/candidate_payload.json",
    "views/audit/s51/candidate_payload.json",
    "views/audit/s51/embed_verify.json",
    "views/audit/s51/payload_diff_report.json",
    "views/audit/s50/payload_diff_report.json",
    "design/RECEIPT_S54_EP_REFERENCE_2026-10-04.md",
    "design/RECEIPT_S50_IPO_AGE_SUPPLY_2026-10-04.md",
    "design/RECEIPT_S51_IPO_ENTRY_TIMEFRAMES_2026-10-04.md",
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
    out_dir = ROOT / "views" / "audit" / "s55"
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
    out_path = out_dir / f"protection_{label}.json"
    out_path.write_text(json.dumps(snapshot, indent=1), encoding="utf-8")
    print(f"protection {label}: {len(snapshot['files'])} file(s) hashed, "
          f"{len(missing)} missing, history {snapshot['history']['files']} file(s) -> {out_path.name}")
    if missing:
        print("missing:", missing)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
