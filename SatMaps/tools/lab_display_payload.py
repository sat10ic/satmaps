"""Build a source-bound, non-promotable Lab view payload from saved artifacts."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def _table_rows(text: str, start: str, stop: str | None = None) -> list[list[str]]:
    lines = text.splitlines()
    first = next((i for i, line in enumerate(lines) if line.startswith(start)), -1)
    if first < 0:
        return []
    end = next((i for i in range(first + 1, len(lines))
                if stop and lines[i].startswith(stop)), len(lines))
    out = []
    for line in lines[first + 1:end]:
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells and all(set(cell) <= {"-", ":", " "} for cell in cells):
            continue
        out.append(cells)
    return out


def _parse_self_check(path: Path, project_root: Path | None = None) -> dict:
    text = _read_text(path)
    header = _table_rows(text, "| family | regime | style | pol |", "**Self-check verdict:")
    cells = []
    for row in header:
        if len(row) < 11 or row[-1] not in ("YES", "NO"):
            continue
        cells.append({
            "family": row[0], "regime": row[1], "style": row[2], "policy": row[3],
            "n": int(row[4].replace(",", "")),
            "meanR": float(row[6].replace("+", "")),
            "ci": row[8],
            "harnessMatches": row[-1] == "YES",
        })
    pooled = re.search(r"n validation trades scored:\s*([\d,]+)", text)
    cell_count = re.search(r"Cells \(family x regime x style x policy\):\s*([\d,]+)", text)
    return {
        "source": path.relative_to(project_root).as_posix() if project_root else path.name,
        "sha256": _sha256(path),
        "status": "provisional-self-check", "cells": cells,
        "pooledTrades": int(pooled.group(1).replace(",", "")) if pooled else None,
        "reportedCellCount": int(cell_count.group(1).replace(",", "")) if cell_count else None,
    }


def _parse_v4(path: Path, project_root: Path | None = None) -> dict:
    text = _read_text(path)
    rows = _table_rows(text, "### KEEP", "### Top 25 REJECT")
    keeps = []
    seen = set()
    duplicates = []
    malformed_keep_rows = 0
    for row in rows:
        if not row or row[-1].strip("*") != "KEEP":
            continue
        if len(row) != 9:
            malformed_keep_rows += 1
            continue
        match = re.fullmatch(r"\[\s*([+\-]?[\d.]+)\s*,\s*([+\-]?[\d.]+)\s*\]", row[6])
        if not match:
            malformed_keep_rows += 1
            continue
        try:
            entry = {
                "family": row[0], "regime": row[1], "style": row[2], "policy": row[3],
                "n": int(row[4].replace(",", "")), "meanR": float(row[5].replace("+", "")),
                "ciLo": float(match.group(1)), "ciHi": float(match.group(2)),
                "hitRate": row[7],
            }
        except ValueError:
            malformed_keep_rows += 1
            continue
        key = (entry["family"], entry["regime"], entry["style"], entry["policy"])
        if key in seen:
            duplicates.append("/".join(key))
        seen.add(key)
        keeps.append(entry)
    headline = {}
    for key, pattern in {
        "validationTrades": r"Total Validation Trades:\*\*\s*([\d,]+)",
        "totalCells": r"trades across\s*([\d,]+) distinct family",
        "keep": r"\*\*KEEP \(Statistically Confirmed Edge\):\*\*\s*\*\*([\d,]+)",
        "reject": r"\*\*REJECT \(Measured, No Edge\):\*\*\s*\*\*([\d,]+)",
        "insufficient": r"\*\*INSUFFICIENT \(Under 250 validation episodes\):\*\*\s*\*\*([\d,]+)",
    }.items():
        found = re.search(pattern, text)
        headline[key] = int(found.group(1).replace(",", "")) if found else None
    title = re.search(r"^# Edge Table (V\d+)", text, re.M)
    filename = re.search(r"V(\d+)", path.name)
    group_count = len({(row["family"], row["regime"], row["style"]) for row in keeps})
    return {
        "source": path.relative_to(project_root).as_posix() if project_root else path.name,
        "sha256": _sha256(path),
        "filenameVersion": "V" + filename.group(1) if filename else None,
        "internalTitle": title.group(1) if title else None,
        "auditStatus": "provisional-unverified-source-basis",
        "reported": headline, "keepCells": keeps, "parsedKeepRows": len(keeps),
        "familyRegimeStyleGroups": group_count,
        "duplicateKeys": duplicates,
        "malformedKeepRows": malformed_keep_rows,
        "sectionConsistent": (
            not duplicates and malformed_keep_rows == 0 and
            headline.get("keep") == len(keeps) and
            all(row["n"] >= 250 and row["ciLo"] > 0 for row in keeps) and
            all(headline.get(k) is not None for k in ("keep", "reject", "insufficient", "totalCells")) and
            sum(headline[k] for k in ("keep", "reject", "insufficient")) == headline["totalCells"]
        ),
        "sectionBoundary": "KEEP through before Top 25 REJECT",
    }


def build_lab_display_payload(project_root: Path) -> dict:
    root = Path(project_root)
    lab = root / "design" / "lab"
    queue_path = lab / "queue.json"
    ledger_path = lab / "ledger.jsonl"
    queue = json.loads(_read_text(queue_path)) if queue_path.exists() else []
    ledger = []
    if ledger_path.exists():
        for line in _read_text(ledger_path).splitlines():
            if line.strip():
                ledger.append(json.loads(line))

    ledger_by_row = {int(row["row"]): row for row in ledger if isinstance(row, dict) and row.get("row") is not None}
    queue_rows = []
    for row in queue:
        if not isinstance(row, dict):
            continue
        evidence = ledger_by_row.get(int(row["row"]))
        label = (
            "PROVISIONAL KEEP" if evidence and evidence.get("verdict") == "KEEP" and evidence.get("engine_audit") == "PENDING"
            else "INSUFFICIENT" if evidence and evidence.get("verdict") == "INSUFFICIENT"
            else "BLOCKED" if row.get("blocked_by")
            else "Definition needed / Not tested" if row.get("status") == "definition_needed"
            else str(row.get("status") or "STATUS UNAVAILABLE").upper()
        )
        queue_rows.append({k: row.get(k) for k in
                           ("row", "idea", "hypothesis", "test", "depends", "annex", "type", "status", "blocked_by")} |
                          {"evidenceLabel": label})
    type_counts = {}
    for row in queue_rows:
        type_counts[row.get("type") or "type unavailable"] = type_counts.get(row.get("type") or "type unavailable", 0) + 1
    ledger_audit = {}
    for row in ledger:
        key = str(row.get("engine_audit") or "UNRECORDED").upper()
        ledger_audit[key] = ledger_audit.get(key, 0) + 1
    v4_path = root / "design" / "REPORT_EDGE_TABLE_V4_2026-09-26.md"
    row29_path = lab / "results" / "row_29.md"
    row29_text = _read_text(row29_path) if row29_path.exists() else ""
    tested = re.search(r"Buckets tested:\s*([\d,]+)", row29_text)
    pooled = re.search(r"n validation trades scored:\s*([\d,]+)", row29_text)
    tested_buckets = int(tested.group(1).replace(",", "")) if tested else None
    return {
        "buildStatus": "research display only; no ranking or trading use",
        "queue": {
            "source": queue_path.relative_to(root).as_posix() if queue_path.exists() else None,
            "sha256": _sha256(queue_path) if queue_path.exists() else None,
            "rows": queue_rows,
            "typeCounts": type_counts,
            "blockedCount": sum(1 for row in queue_rows if row.get("blocked_by")),
        },
        "ledger": {
            "source": ledger_path.relative_to(root).as_posix() if ledger_path.exists() else None,
            "sha256": _sha256(ledger_path) if ledger_path.exists() else None,
            "entries": ledger,
            "auditStates": ledger_audit,
        },
        "selfCheck": _parse_self_check(lab / "results" / "row_01.md", root)
            if (lab / "results" / "row_01.md").exists() else None,
        "setupAgeStudy": {
            "source": row29_path.relative_to(root).as_posix() if row29_path.exists() else None,
            "sha256": _sha256(row29_path) if row29_path.exists() else None,
            "pooledTrades": int(pooled.group(1).replace(",", "")) if pooled else None,
            "testedBuckets": tested_buckets,
            "status": ("insufficient-no-tested-buckets" if tested_buckets == 0
                       else "no-result-file" if not row29_path.exists()
                       else "result-status-unparsed"),
        },
        "edgeV4": _parse_v4(v4_path, root) if v4_path.exists() else None,
        "unrunStudies": [row for row in queue_rows if row.get("row") in (83, 84)],
    }
