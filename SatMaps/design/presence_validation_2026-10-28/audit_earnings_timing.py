"""Read-only check of BOARD_MEETING schedule dates against explicit subject text and cached raw NSE rows."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FEED = ROOT / "design/data/feeds/announcements.jsonl"
CACHE = ROOT / "design/data/feeds/_cache"
MONTH = {m.lower(): i for i, m in enumerate(("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"), 1)}
PATTERNS = (
    re.compile(r"\b(?:held|scheduled|to be held|will be held)\b[^.]{0,100}?\bon\s+(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+),?\s+(20\d{2})", re.I),
    re.compile(r"\b(?:held|scheduled|to be held|will be held)\b[^.]{0,100}?\bon\s+([A-Za-z]+)\s+(\d{1,2}),?\s+(20\d{2})", re.I),
)


def explicit_meeting_dates(subject: str) -> set[str]:
    out: set[str] = set()
    for pattern in PATTERNS:
        for m in pattern.finditer(subject or ""):
            try:
                if pattern is PATTERNS[0]:
                    day, mon, year = int(m[1]), MONTH[m[2].lower()], int(m[3])
                else:
                    mon, day, year = MONTH[m[1].lower()], int(m[2]), int(m[3])
                out.add(date(year, mon, day).isoformat())
            except (KeyError, ValueError):
                pass
    return out


def main() -> None:
    rows = [json.loads(s) for s in FEED.read_text(encoding="utf-8").splitlines() if s.strip()]
    board = [r for r in rows if r.get("kind") == "BOARD_MEETING"]
    checked = []
    for r in board:
        ds = explicit_meeting_dates(r.get("subject") or "")
        if len(ds) == 1:
            parsed = next(iter(ds))
            checked.append((r, parsed, parsed != r.get("meeting_date")))
    mismatches = [x for x in checked if x[2]]
    print(json.dumps({"board_rows": len(board), "explicit_subject_dates_unique": len(checked),
                      "explicit_subject_date_mismatches": len(mismatches),
                      "mismatch_rate_of_unique_explicit_dates": len(mismatches) / len(checked) if checked else None}, indent=2))
    for r, parsed, _ in mismatches:
        if r.get("symbol") in {"SWARAJENG", "DSKULKARNI"} or r.get("meeting_date") == "2026-01-01":
            print("MISMATCH", json.dumps({k: r.get(k) for k in ("symbol", "date", "ts", "meeting_date", "purpose", "subject", "attachment")}, ensure_ascii=False), "subject_date=", parsed)
    targets = {"SWARAJENG", "DSKULKARNI"}
    raw_hits = []
    if CACHE.exists():
        for p in CACHE.glob("*.bin"):
            try:
                payload = json.loads(p.read_bytes().decode("utf-8-sig"))
            except (ValueError, UnicodeDecodeError):
                continue
            if isinstance(payload, list):
                raw_hits.extend({"cache": p.name, **{k: x.get(k) for k in ("bm_symbol", "bm_date", "bm_timestamp", "bm_purpose", "bm_desc", "attachment")}}
                                for x in payload if isinstance(x, dict) and x.get("bm_symbol") in targets)
    print("CACHED_RAW", json.dumps(raw_hits, ensure_ascii=False))


if __name__ == "__main__":
    main()
