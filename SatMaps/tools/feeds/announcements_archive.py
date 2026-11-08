"""Monthly, restartable metadata-only announcement archive. No retention pruning."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import time
from pathlib import Path

from . import feedlib as fl
from .announcements import ANN_URL, parse_announcements
from .nse_http import FeedFetchError, default_client
from tools.research.reg30.common import append_jsonl, jsonl, limit_memory

ORDER_RX = re.compile(r"\b(?:orders?|contracts?|letter of award|loa|work order|bagged|awarded)\b", re.I)


def order_like(row):
    return bool(ORDER_RX.search(" ".join(str(row.get(k) or "") for k in ("subject", "category"))))


def event_id(row):
    key = [row.get(k) for k in ("symbol", "ts", "seq_id", "subject", "attachment")]
    return hashlib.sha256(json.dumps(key, ensure_ascii=False).encode()).hexdigest()


def month_windows(since, until):
    """Latest month first, inclusive boundaries."""
    end = until
    while end >= since:
        start = max(since, end.replace(day=1))
        yield start, end
        end = start - dt.timedelta(days=1)


def run(*, client=None, out_dir=fl.OUT_DIR, since=dt.date(2019, 4, 1),
        until=dt.date(2025, 11, 30), budget_seconds=5400, clock=time.monotonic):
    client = client or default_client()
    out_dir = Path(out_dir)
    path = out_dir / "announcements_archive.jsonl"
    cursor_path = out_dir / "announcements_archive.cursor.json"
    cursor = fl.read_json(cursor_path) or {"months": {}}
    # Recover a crash between durable append and cursor commit without duplicates.
    known = {r["event_id"] for r in jsonl(path)}
    started = clock()
    errors, fetched = [], {}
    for start, end in month_windows(since, until):
        key = f"{start.isoformat()}:{end.isoformat()}"
        if cursor["months"].get(key, {}).get("status") == "complete":
            continue
        remaining = min(budget_seconds, 5400) - (clock() - started)
        # Reserve the polite client's full timeout/retry/warm-up envelope.
        if remaining <= 0 or (hasattr(client, "retries") and remaining < 480):
            break
        params = {"index": "equities", "from_date": fl.nse_date(start), "to_date": fl.nse_date(end)}
        try:
            data = client.get_json(ANN_URL, params, cache=True, cache_ttl=365 * 86400)
            if not isinstance(data, list):
                raise FeedFetchError("archive response is not a list", url=ANN_URL)
            parsed = parse_announcements(data)
            if len(parsed) != len(data):
                raise FeedFetchError(f"{len(data) - len(parsed)} malformed archive rows", url=ANN_URL)
            if any(not (start.isoformat() <= r["date"] <= end.isoformat()) for r in parsed):
                raise FeedFetchError("archive endpoint ignored requested month", url=ANN_URL)
            # Empty months are retained as empty, not claimed as verified complete history.
            rows = []
            for r in parsed:
                r.update(event_id=event_id(r), order_like=order_like(r), source_url=ANN_URL,
                         archive_window=[start.isoformat(), end.isoformat()])
                if r["event_id"] not in known:
                    known.add(r["event_id"])
                    rows.append(r)
            append_jsonl(path, rows)
            item = {"status": "complete" if parsed else "empty_unverified", "rows": len(parsed),
                    "appended": len(rows)}
            cursor["months"][key] = item
            fetched[key] = len(parsed)
            print(f"archive {key}: {len(parsed)} rows ({len(rows)} appended)", flush=True)
        except (FeedFetchError, OSError, ValueError) as exc:
            errors.append(f"{key}: {exc}")
            cursor["months"][key] = {"status": "failed", "error": str(exc)}
        cursor["last_window"] = key
        cursor["updated_at"] = fl.now_ist().isoformat()
        fl.write_json_atomic(cursor_path, cursor)
        if errors:
            break  # don't hammer a failing endpoint through another 79 monthly windows
    pending = [f"{a}:{b}" for a, b in month_windows(since, until)
               if cursor["months"].get(f"{a}:{b}", {}).get("status") != "complete"]
    cursor.update(pending_windows=pending, next_window=pending[0] if pending else None,
                  errors=errors, fetched_this_run=fetched,
                  updated_at=fl.now_ist().isoformat())
    fl.write_json_atomic(cursor_path, cursor)
    # Metadata only: avoid loading the multi-year archive in memory or rewriting it.
    meta = {"feed": "announcements_archive", "status": fl.PARTIAL if pending else fl.OK,
            "row_count": len(known), "asof": until.isoformat(), "fetched_at": fl.now_ist().isoformat(),
            "source_urls": [ANN_URL], "months": cursor["months"], "pending_windows": pending,
            "errors": errors, "fetched_this_run": fetched}
    fl.write_json_atomic(out_dir / "announcements_archive.meta.json", meta)
    return meta


def main():
    limit_memory()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", type=Path, default=fl.OUT_DIR)
    ap.add_argument("--budget-seconds", type=float, default=5400)
    args = ap.parse_args()
    result = run(out_dir=args.out_dir, budget_seconds=args.budget_seconds)
    print(json.dumps({k: result[k] for k in ("status", "row_count", "errors", "fetched_this_run")}))


if __name__ == "__main__":
    main()
