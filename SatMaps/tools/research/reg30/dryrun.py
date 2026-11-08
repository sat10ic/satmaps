"""Streaming price-panel coverage and regex-only filing diagnostics; no returns."""
from __future__ import annotations

import argparse
import bisect
import collections
import datetime as dt
import gc
import json
import math
import sqlite3
import statistics
from pathlib import Path
from types import SimpleNamespace

from tools.feeds import feedlib as fl
from tools.feeds.announcements_archive import event_id, order_like
from tools.feeds.nifty500_membership import membership_at
from .common import ROOT, jsonl, limit_memory
from .extract import extract
from .pdf_text import cache_path

DATA = ROOT / "design/data/reg30"
START, END = "2025-12-01", "2026-11-07"
OUTPUT = ROOT / "design/data/diagnostics/reg30_dryrun_regex_2026-11-08.json"


def price_store(path=DATA / "price_scratch.sqlite"):
    """Read only required columns in 8k-row batches; no changes to the shared panel."""
    from tools.research.alpha import data as D
    import pyarrow.parquet as pq
    db = sqlite3.connect(path)
    db.execute("PRAGMA cache_size=-8192")
    db.execute("PRAGMA temp_store=FILE")
    db.execute("CREATE TABLE IF NOT EXISTS bars (symbol TEXT, date TEXT, series TEXT, open REAL, high REAL, low REAL, close REAL, prev_close REAL, volume REAL, turnover_cr REAL, PRIMARY KEY(symbol,date)) WITHOUT ROWID")
    db.execute("CREATE TABLE IF NOT EXISTS sources (path TEXT PRIMARY KEY, signature TEXT)")
    columns = ["symbol", "date", "series", "open", "high", "low", "close", "prev_close", "volume"]
    for year in (2025, 2026):
        source = Path(D.daily_path(year))
        if not source.exists():
            continue
        signature = f"{source.stat().st_size}:{source.stat().st_mtime_ns}"
        if db.execute("SELECT signature FROM sources WHERE path=?", (str(source),)).fetchone() == (signature,):
            continue
        db.execute("DROP TABLE IF EXISTS proxy")  # a changed panel invalidates prepared coverage
        db.execute("DELETE FROM bars WHERE date>=? AND date<?", (f"{year}-01-01", f"{year+1}-01-01"))
        parquet = pq.ParquetFile(source)
        for batch in parquet.iter_batches(batch_size=8192, columns=columns, use_threads=False):
            rows = []
            for r in batch.to_pylist():
                if r["series"] not in D.SERIES:
                    continue
                date = str(r["date"])[:10]
                if not "2025-01-01" <= date <= END:
                    continue
                turnover = float(r["volume"] or 0) * float(r["close"] or 0) / 1e7
                rows.append(tuple([r["symbol"], date, r["series"]] + [r[c] for c in columns[3:]] + [turnover]))
            db.executemany("INSERT INTO bars VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(symbol,date) DO UPDATE SET series=excluded.series,open=excluded.open,high=excluded.high,low=excluded.low,close=excluded.close,prev_close=excluded.prev_close,volume=excluded.volume,turnover_cr=excluded.turnover_cr WHERE excluded.series='EQ' AND bars.series!='EQ'", rows)
            db.commit()
        db.execute("INSERT OR REPLACE INTO sources VALUES (?,?)", (str(source), signature))
        db.commit()
        print(f"price panel {year}: bounded batches imported", flush=True)
    db.execute("CREATE INDEX IF NOT EXISTS bars_by_date ON bars(date,symbol)")
    db.commit()
    gc.collect()
    return db


def compute_proxy(db, *, output=fl.OUT_DIR / "nifty500_covered_proxy_rank.jsonl"):
    """126 *market-session* window strictly before as_of; all 126 observations required.

    Match alpha/data.py: prefer EQ over BE per symbol/session and volume*close/1e7.
    Insufficient history is null rather than low coverage. Ties break by symbol.
    """
    days = [r[0] for r in db.execute("SELECT DISTINCT date FROM bars ORDER BY date")]
    history = {}
    db.execute("CREATE TABLE IF NOT EXISTS proxy (symbol TEXT,date TEXT,rank INTEGER,median REAL,n INTEGER,PRIMARY KEY(symbol,date)) WITHOUT ROWID")
    db.execute("DELETE FROM proxy")
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    asof_days = list(days)
    if days and days[-1] < END and (dt.date.fromisoformat(END) - dt.date.fromisoformat(days[-1])).days <= 7:
        asof_days.append(END)  # weekend filings still have a fully computable prior-session window
    with output.open("w", encoding="utf-8") as f:
        for i, day in enumerate(asof_days):
            if day >= START:
                eligible = []
                counts = {}
                for symbol, window in history.items():
                    while window and window[0][0] < i - 126:
                        window.popleft()
                    counts[symbol] = len(window)
                    if len(window) == 126:
                        eligible.append((statistics.median(v for _, v in window), symbol))
                eligible.sort(key=lambda x: (-x[0], x[1]))
                ranked = {symbol: (rank, median) for rank, (median, symbol) in enumerate(eligible, 1)}
                records = []
                for symbol in sorted(history):
                    rank, median = ranked.get(symbol, (None, None))
                    records.append((symbol, day, rank, median, counts[symbol]))
                    f.write(json.dumps({"symbol": symbol, "as_of": day, "covered_proxy_rank": rank,
                                        "median_turnover_cr_126": median, "sessions": counts[symbol],
                                        "in_proxy_top500": rank <= 500 if rank is not None else None}, separators=(",", ":")) + "\n")
                db.executemany("INSERT INTO proxy VALUES (?,?,?,?,?)", records)
                db.commit()
            for symbol, turnover in db.execute("SELECT symbol,turnover_cr FROM bars WHERE date=?", (day,)):
                if turnover is not None and math.isfinite(turnover) and turnover > 0:
                    window = history.setdefault(symbol, collections.deque())
                    while window and window[0][0] <= i - 126:
                        window.popleft()
                    window.append((i, turnover))
    return days


def day_zero(ts, sessions):
    if not ts or "T" not in ts:
        return None
    stamp = dt.datetime.fromisoformat(ts)
    if stamp.tzinfo is not None:
        stamp = stamp.astimezone(dt.timezone(dt.timedelta(hours=5, minutes=30)))
    date = stamp.date().isoformat()
    i = bisect.bisect_left(sessions, date)
    if i < len(sessions) and sessions[i] == date and stamp.time().replace(tzinfo=None) >= dt.time(15, 30):
        i += 1
    return i if i < len(sessions) else None


def first_fillable(md, symbol, zero, bands, *, lock_fn=None):
    from tools.research.alpha.sim import entry_locked
    lock_fn = lock_fn or entry_locked
    if zero is None:
        return {"status": "unknown_broadcast_or_session", "date": None}
    had_eq, locked, known_bands, missing, invalid = False, 0, 0, 0, 0
    for day in range(zero + 1, min(zero + 6, len(md.dates))):
        pos = md.pos(symbol, day)
        if pos < 0:
            missing += 1
            continue
        if md.S[symbol]["series"][pos] != "EQ":
            continue
        had_eq = True
        bar = md.bar(symbol, day)
        if not all(math.isfinite(bar[k]) and bar[k] > 0 for k in ("open", "high", "low", "close", "volume")) or bar["high"] < bar["low"]:
            invalid += 1
            continue
        band = bands.get((symbol, md.dates[day]))
        known_bands += band is not None
        sig = SimpleNamespace(symbol=symbol, band_pct=band / 100 if band is not None else None)
        is_locked = lock_fn(md, sig, day)
        previous = bar.get("prev_close")
        if not is_locked and band is not None and previous is not None and math.isfinite(previous) and previous > 0:
            limits = (previous * (1 - band / 100), previous * (1 + band / 100))
            is_locked = any(math.isclose(bar["close"], limit, rel_tol=1e-6, abs_tol=.005) for limit in limits)
        if is_locked:
            locked += 1
            continue
        return {"status": "fillable", "date": md.dates[day], "delay_sessions": day - zero,
                "eq_in_window": True, "locked_sessions": locked, "known_band_sessions": known_bands,
                "confidence": "Certain" if band is not None else "Unverified"}
    return {"status": "right_censored" if zero + 5 >= len(md.dates) else "no_fill_in_5_sessions",
            "date": None, "eq_in_window": had_eq, "locked_sessions": locked,
            "known_band_sessions": known_bands, "missing_bars": missing, "invalid_bars": invalid}


def run(output=OUTPUT, *, reuse_proxy=False):
    DATA.mkdir(parents=True, exist_ok=True)
    db = price_store()
    if reuse_proxy:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='proxy'").fetchone():
            raise ValueError("price panel changed or proxy absent; rerun without --reuse-proxy")
        sessions = [r[0] for r in db.execute("SELECT DISTINCT date FROM bars ORDER BY date")]
        expected = [day for day in sessions if day >= START]
        if sessions and sessions[-1] < END and (dt.date.fromisoformat(END) - dt.date.fromisoformat(sessions[-1])).days <= 7:
            expected.append(END)
        actual = [r[0] for r in db.execute("SELECT DISTINCT date FROM proxy ORDER BY date")]
        if actual != expected:
            raise ValueError("prepared proxy is incomplete; rerun without --reuse-proxy")
    else:
        sessions = compute_proxy(db)
    from tools.research.alpha import data as D
    import numpy as np
    import pandas as pd
    membership = list(jsonl(fl.OUT_DIR / "nifty500_membership.jsonl"))
    member_meta = fl.read_json(fl.OUT_DIR / "nifty500_membership.meta.json") or {}
    bands = {(r["symbol"], r["trade_date"]): r["band"] for r in jsonl(fl.OUT_DIR / "price_bands.jsonl")
             if r.get("trade_date") and r.get("as_of") and r["as_of"][:10] <= r["trade_date"] and r.get("band") is not None}
    counts = collections.Counter()
    events = collections.defaultdict(list)
    for row in jsonl(fl.OUT_DIR / "announcements.jsonl"):
        if row.get("kind") != "ANNOUNCEMENT" or not START <= str(row.get("date")) <= END:
            continue
        counts["filings"] += 1
        if order_like(row):
            counts["order_like"] += 1
            events[row["symbol"]].append(row)
    details, extracted_rows = [], []
    for symbol, filings in sorted(events.items()):
        records = db.execute("SELECT * FROM bars WHERE symbol=? ORDER BY date", (symbol,)).fetchall()
        if records:
            frame = pd.DataFrame(records, columns=["symbol", "date", "series", "open", "high", "low", "close", "prev_close", "volume", "turnover_cr"])
            md = D.MarketData.from_frame(D.adjust_frame(frame))
            md.dates, md.day = sessions, {d: i for i, d in enumerate(sessions)}
            md.S[symbol]["i"] = np.array([md.day[r[1]] for r in records], dtype="int64")
        else:
            md = D.MarketData(sessions, {d: i for i, d in enumerate(sessions)}, [], {}, {})
        for filing in filings:
            url = filing.get("attachment")
            cached = fl.read_json(cache_path(url)) if url else None
            counts["pdf_text_available"] += bool(cached and cached.get("status") == "ok")
            text = "\n".join([filing.get("category") or "", filing.get("subject") or "",
                               cached.get("text", "") if cached and cached.get("status") == "ok" else ""])
            stamp = filing.get("ts")
            aware = stamp + "+05:30" if stamp and "T" in stamp and dt.datetime.fromisoformat(stamp).tzinfo is None else stamp
            result = extract(text, backend="regex", broadcast_ts=aware if aware and "T" in aware else None)
            eid = event_id(filing)
            extracted_rows.append({"event_id": eid, "attachment_url": url,
                                   "pdf_sha256": cached.get("pdf_sha256") if cached else None,
                                   "text_source": "pdf_and_metadata" if cached and cached.get("status") == "ok" else "metadata_only",
                                   **result})
            counts["value_parsed"] += result["order_value_cr"] is not None
            zero = day_zero(stamp, sessions)
            asof = sessions[bisect.bisect_left(sessions, filing["date"])] if sessions and filing["date"] <= sessions[-1] else END
            proxy = db.execute("SELECT rank FROM proxy WHERE symbol=? AND date=?", (symbol, asof)).fetchone()
            rank = proxy[0] if proxy else None
            counts["proxy_unknown"] += rank is None
            counts["ex_nifty500_proxy"] += rank is not None and rank > 500
            counts["in_nifty500_proxy"] += rank is not None and rank <= 500
            candidate = any(r["symbol"] == symbol for r in membership_at(membership, filing["date"]))
            counts["pit_candidate_in"] += candidate
            counts["ex_nifty500_pit_unverified_candidate"] += not candidate
            # Historical absence cannot be established from an incomplete chain.
            pit = (not candidate) if member_meta.get("historical_chain_complete") else None
            counts["pit_unknown"] += pit is None
            counts["ex_nifty500_pit"] += pit is True
            fill = first_fillable(md, symbol, zero, bands)
            counts["eq_series"] += fill.get("eq_in_window", False)
            counts["fillable"] += fill["status"] == "fillable"
            counts["fillable_with_verified_band"] += fill["status"] == "fillable" and fill.get("confidence") == "Certain"
            counts["fillable_without_historical_band"] += fill["status"] == "fillable" and fill.get("confidence") == "Unverified"
            counts["locked_sessions"] += fill.get("locked_sessions", 0)
            counts["known_band_sessions"] += fill.get("known_band_sessions", 0)
            details.append({"event_id": eid, "symbol": symbol, "broadcast_ts": aware,
                            "day_zero": sessions[zero] if zero is not None else None,
                            "covered_proxy_rank": rank, "ex_nifty500_proxy": rank > 500 if rank is not None else None,
                            "pit_candidate_in": candidate, "ex_nifty500_pit": pit, "fill": fill})
    for key in ("filings", "order_like", "value_parsed", "pdf_text_available", "proxy_unknown", "ex_nifty500_proxy",
                "in_nifty500_proxy", "pit_candidate_in", "pit_unknown", "ex_nifty500_pit", "eq_series", "fillable",
                "locked_sessions", "known_band_sessions", "ex_nifty500_pit_unverified_candidate",
                "fillable_with_verified_band", "fillable_without_historical_band"):
        counts.setdefault(key, 0)
    fl.write_jsonl_atomic(DATA / "dryrun_extracted_regex.jsonl", extracted_rows)
    fl.write_jsonl_atomic(DATA / "dryrun_event_diagnostics.jsonl", details)
    # Independent route checks totals against event-level output.
    assert counts["order_like"] == len(details) == sum(len(v) for v in events.values())
    assert counts["value_parsed"] == sum(r["order_value_cr"] is not None for r in extracted_rows)
    assert counts["fillable"] == sum(r["fill"]["date"] is not None for r in details)
    result = {"generated_at": fl.now_ist().isoformat(), "slice": [START, END], "backend": "regex",
              "counts": dict(counts), "ex_nifty500_pit_count": counts["ex_nifty500_pit"] if member_meta.get("historical_chain_complete") else None,
              "fill_status": dict(collections.Counter(r["fill"]["status"] for r in details)),
              "first_fillable_delay_sessions": dict(collections.Counter(str(r["fill"]["delay_sessions"]) for r in details if r["fill"]["date"])),
              "definitions": {"filings": "Corporate ANNOUNCEMENT rows within the slice; separate BOARD_MEETING intimation rows are excluded",
                              "proxy": "126 complete market sessions strictly before as_of; alpha/data volume*close/1e7, EQ preferred over BE; rank >500",
                              "pit": "Tri-state; incomplete historical release chain means unknown, including absence",
                              "eq_series": "At least one EQ bar in t0+1..t0+5",
                              "fillable": "EQ positive OHLC/volume and alpha/sim.entry_locked false in t0+1..t0+5; derive limits from dated band and previous close when available; no returns or position-size assumptions"},
              "limitations": ["Historical Nifty 500 candidates are Unverified; confirmed ex-PIT count is null.",
                              "Absent historical price bands are counted; single-price locks still use the house rule.",
                              "PDF no_text needs OCR outside this brief; absent PDF text uses filing metadata only.",
                              "No turnover sizing floor supplied by this brief; positive turnover only, no trade simulation."],
              "session_range": [sessions[0], sessions[-1]] if sessions else [],
              "event_details": "design/data/reg30/dryrun_event_diagnostics.jsonl"}
    if not member_meta.get("historical_chain_complete"):
        result["counts"]["ex_nifty500_pit"] = None
    fl.write_json_atomic(Path(output), result)
    db.close()
    print(json.dumps(result, indent=2), flush=True)
    return result


def main():
    limit_memory()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, default=OUTPUT)
    ap.add_argument("--prepare-prices", action="store_true", help="only build bounded local price scratch store and coverage proxy")
    ap.add_argument("--reuse-proxy", action="store_true", help="reuse this invocation sequence's completed price preparation")
    args = ap.parse_args()
    if args.prepare_prices:
        DATA.mkdir(parents=True, exist_ok=True)
        db = price_store()
        compute_proxy(db)
        db.close()
    else:
        run(args.output, reuse_proxy=args.reuse_proxy)


if __name__ == "__main__":
    main()
