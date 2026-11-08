"""Independent streaming reconciliation of REG30 prerequisite artifacts."""
from __future__ import annotations

import collections
import json
import sqlite3
import statistics

from tools.feeds import feedlib as fl
from tools.feeds.announcements_archive import order_like
from .common import ROOT, jsonl, limit_memory
from .extract import FIELDS, validate
from .pdf_text import cache_path


def verify_archive():
    meta = fl.read_json(fl.OUT_DIR / "announcements_archive.meta.json")
    physical, seen, months = 0, set(), collections.Counter()
    for row in jsonl(fl.OUT_DIR / "announcements_archive.jsonl"):
        physical += 1
        assert row["event_id"] not in seen
        seen.add(row["event_id"])
        assert row["order_like"] == order_like(row)
        assert row["archive_window"][0] <= row["date"] <= row["archive_window"][1]
        months[":".join(row["archive_window"])] += 1
    assert physical == meta["row_count"]
    assert sum(m["appended"] for m in meta["months"].values()) == physical
    assert set(months) == set(meta["months"])
    assert all(months[k] == v["appended"] for k, v in meta["months"].items())
    del seen
    return {"archive_rows": physical, "archive_months": len(months),
            "archive_rows_before_deduplication": sum(m["rows"] for m in meta["months"].values())}


def run():
    archive = verify_archive()
    data = ROOT / "design/data/reg30"
    diagnostics = fl.read_json(ROOT / "design/data/diagnostics/reg30_dryrun_regex_2026-11-08.json")
    details = list(jsonl(data / "dryrun_event_diagnostics.jsonl"))
    extracted = list(jsonl(data / "dryrun_extracted_regex.jsonl"))
    assert len(details) == len(extracted) == diagnostics["counts"]["order_like"]
    for row in extracted:
        validate({k: row[k] for k in FIELDS})
        assert row["model_id"] == "regex-arm1-v1"
        if row.get("text_source") == "pdf_and_metadata":
            cached = fl.read_json(cache_path(row["attachment_url"]))
            assert cached["pdf_sha256"] == row["pdf_sha256"] and cached["status"] == "ok"
    assert sum(row["order_value_cr"] is not None for row in extracted) == diagnostics["counts"]["value_parsed"]
    assert sum(row.get("text_source") == "pdf_and_metadata" for row in extracted) == diagnostics["counts"]["pdf_text_available"]
    assert sum(row["fill"]["status"] == "fillable" for row in details) == diagnostics["counts"]["fillable"]
    assert sum(row["covered_proxy_rank"] is not None and row["covered_proxy_rank"] > 500 for row in details) == diagnostics["counts"]["ex_nifty500_proxy"]
    # Recompute an entire cross-section directly from SQLite, with a different
    # window-selection route from the rolling-deque production algorithm.
    db = sqlite3.connect(data / "price_scratch.sqlite")
    asof = db.execute("SELECT max(date) FROM proxy").fetchone()[0]
    days = [r[0] for r in db.execute("SELECT DISTINCT date FROM bars WHERE date<? ORDER BY date DESC LIMIT 126", (asof,))]
    by_symbol = collections.defaultdict(list)
    for symbol, turnover in db.execute("SELECT symbol,turnover_cr FROM bars WHERE date>=? AND date<? AND turnover_cr>0", (min(days), asof)):
        by_symbol[symbol].append(turnover)
    independent = sorted(((statistics.median(values), symbol) for symbol, values in by_symbol.items() if len(values) == 126),
                         key=lambda pair: (-pair[0], pair[1]))
    for rank, (median, symbol) in enumerate(independent, 1):
        stored = db.execute("SELECT rank,median FROM proxy WHERE symbol=? AND date=?", (symbol, asof)).fetchone()
        assert stored == (rank, median), (symbol, stored, rank, median)
    db.close()
    cache_counts = collections.Counter()
    cache_dir = data / "pdf_text"
    for path in cache_dir.glob("*.json"):
        row = fl.read_json(path)
        cache_counts[row["status"]] += 1
    result = {**archive,
              "dryrun_events": len(details), "proxy_independent_check_asof": asof,
              "proxy_cross_section_symbols_checked": len(independent), "pdf_cache_status": dict(cache_counts),
              "checks": "archive physical IDs and monthly counts; schema and dry-run reconciliation; independent 126-session rank recomputation"}
    fl.write_json_atomic(data / "verification.json", result)
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    limit_memory()
    run()
