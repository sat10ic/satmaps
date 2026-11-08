"""Write a read-only SHA-256 inventory for one S-35 staging build."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build_theme_matrix as builder


def _files_under(root: Path) -> list[Path]:
    return sorted((p for p in root.rglob("*") if p.is_file()), key=lambda p: str(p).casefold()) if root.exists() else []


def _record(path: Path, base: Path) -> dict:
    data = path.read_bytes()
    try:
        display = path.relative_to(base).as_posix()
    except ValueError:
        display = str(path)
    stat = path.stat()
    return {"path": display, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "mtime_ns": stat.st_mtime_ns}


def build_manifest(session_file: Path) -> dict:
    here = builder.HERE
    repo = builder.REPO
    sessions = builder.session_files(253)
    selected = [p.resolve() for _, p in sessions]
    if session_file.resolve() not in selected:
        raise ValueError(f"explicit build file is not among the builder's 253 selected sessions: {session_file}")

    external = Path("C:/Users/satta/Downloads/Tradetm/screener_data")
    workbook = Path("C:/Users/satta/Downloads/Screener - Industry mapping.xlsx")
    explicit = [
        here / "build_theme_matrix.py", here / "fno_symbols.json",
        repo / "NSE_ETF_list.csv", repo / "EQUITY_L.csv", repo / "SME_EQUITY_L.csv",
        workbook, external / "screener_industries.json", external / "screener_all_stocks.json",
        builder.GATEA / "screener_symbol_join_report.json", builder.GATEA / "symbol_taxonomy_fill.jsonl",
        repo / "data" / "market" / "analysis" / "generations",
        repo / "data" / "reference" / "chartsmaze_evidence",
        repo / "data" / "reference" / "earnings_events" / "earnings_events.parquet",
        repo / "manas_os" / "data" / "niftymidsml400_constituents.csv",
        repo / "manas_os" / "regime_v2.py", repo / "manas_os" / "regime" / "snapshot.py",
        repo / "unidesk" / "momentum", repo / "unidesk" / "research" / "usic_setups.py",
        here / "tools" / "lab_display_payload.py", here / "tools" / "theme_rank_history.py",
        here / "tools" / "theme_window_ranks.py", here / "tools" / "v10_range_eval.py",
        here / "tools" / "test_build_no_persist.py", here / "tools" / "test_freshness_readouts.cjs",
        here / "tools" / "s35_build_manifest.py",
    ]
    paths = set(selected)
    for root in (here / "design" / "data", here / "history", here / "ui"):
        paths.update(p.resolve() for p in _files_under(root))
    for item in explicit:
        if item.is_dir():
            paths.update(p.resolve() for p in _files_under(item))
        elif item.is_file():
            paths.add(item.resolve())

    mutable = [
        here / "design" / "data" / "ipo_identity_ingest_state.json",
        here / "design" / "data" / "ipo_identity.parquet",
        here / "design" / "data" / "ipo_identity.json",
        here / "design" / "data" / "focus_zone_log.jsonl",
        here / "history" / "snapshots" / f"{session_file.stem.removeprefix('sec_bhavdata_full_')}.parquet",
        here / "history" / "themes" / f"{session_file.stem.removeprefix('sec_bhavdata_full_')}.parquet",
        here / "history" / "regime.parquet",
    ]
    # The source filename uses DDMMYYYY; actual immutable output names use ISO session dates.
    from datetime import datetime
    raw_date = session_file.stem.removeprefix("sec_bhavdata_full_")
    try:
        iso = datetime.strptime(raw_date, "%d%m%Y").date().isoformat()
        mutable[4] = here / "history" / "snapshots" / f"{iso}.parquet"
        mutable[5] = here / "history" / "themes" / f"{iso}.parquet"
    except ValueError:
        pass
    protected = []
    for path in mutable:
        protected.append({"path": str(path), "exists": path.exists(),
                          "sha256": hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None,
                          "bytes": path.stat().st_size if path.is_file() else None})
    return {
        "purpose": "S-35 staging build input and mutable-state preflight; not artifact acceptance",
        "explicit_file": _record(session_file.resolve(), repo),
        "selected_session_count": len(selected),
        "selected_sessions": [_record(p, repo) for p in selected],
        "other_inputs": [_record(p, repo) for p in sorted(paths - set(selected), key=lambda p: str(p).casefold())],
        "protected_state_before": protected,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    manifest = build_manifest(args.file)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"manifest: {args.out} · {manifest['selected_session_count']} selected sessions · "
          f"{len(manifest['other_inputs'])} other inputs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
