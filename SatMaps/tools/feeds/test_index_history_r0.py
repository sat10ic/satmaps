"""R0 regression: the index-history feed is merge-only (row count never shrinks) and keeps 2010 coverage."""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.feeds import feedlib, index_history  # noqa: E402


def _payload(pairs):
    return {"data": [{"EOD_INDEX_NAME": "NIFTY 50", "EOD_OPEN_INDEX_VAL": c - 1, "EOD_HIGH_INDEX_VAL": c + 1,
                      "EOD_LOW_INDEX_VAL": c - 1, "EOD_CLOSE_INDEX_VAL": c,
                      "EOD_TIMESTAMP": d.strftime("%d-%b-%Y").upper()} for d, c in pairs]}


class _Client:
    request_count = 0

    def __init__(self, payload):
        self.payload = payload

    def get_json(self, url, params=None, **kw):
        self.request_count += 1
        return self.payload


def _seed(start: dt.date, n: int) -> list:
    return [{"index": "NIFTY 50", "date": (start + dt.timedelta(days=i)).isoformat(),
             "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0} for i in range(n)]


def test_row_count_never_shrinks_and_old_rows_survive(tmp_path):
    seed = _seed(dt.date(2026, 1, 1), 100)
    feedlib.write_jsonl_atomic(tmp_path / "index_history.jsonl", seed)
    fresh = [(dt.date(2026, 4, 9), 10.0), (dt.date(2026, 4, 10), 20.0)]
    meta = index_history.run(dt.date(2026, 4, 9), dt.date(2026, 4, 10), client=_Client(_payload(fresh)),
                             out_dir=tmp_path, indices=("NIFTY 50",))
    rows = feedlib.read_jsonl(tmp_path / "index_history.jsonl")
    before = len(rows)
    assert before >= len(seed) and meta["row_count"] == before
    keys = {(r["index"], r["date"]) for r in rows}
    assert {(r["index"], r["date"]) for r in seed} <= keys

    # A failed fetch must not replace the data file with an empty one.
    failed = index_history.run(dt.date(2026, 4, 11), dt.date(2026, 4, 12), client=_Client({"data": []}),
                               out_dir=tmp_path, indices=("NIFTY 50",))
    assert failed["status"] == "FAILED"
    assert len(feedlib.read_jsonl(tmp_path / "index_history.jsonl")) == before


def test_real_index_history_reaches_2010():
    rows = feedlib.read_jsonl(ROOT / "design" / "data" / "feeds" / "index_history.jsonl")
    n500 = [r for r in rows if r.get("index") == "NIFTY 500" and r.get("date")]
    assert n500, "index_history.jsonl is missing"
    assert min(r["date"] for r in n500) <= "2010-06-01"
    assert len(n500) > 4000
    assert all(r.get("close") for r in n500 if r["date"] >= "2010-06-01")
