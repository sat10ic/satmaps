# -*- coding: utf-8 -*-
"""Common helpers for the W4a feeds: dates, atomic writes, the fail-closed finish step.

Contract every feed follows (see finish_feed):
  * OK / PARTIAL need at least one real row. Zero rows is FAILED, never an empty file passed off as success.
  * FAILED / BLOCKED never touch the data file written by an earlier good run; they only write the meta
    (status + reason) so the registry and check_feeds.py can name the problem.
  * meta block: asof, fetched_at, source_urls, row_count, status (+ reason, since/until, extras).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Any, Iterable, Optional

from .nse_http import OUT_DIR, ROOT, FeedFetchError  # noqa: F401  (re-exported)

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
OK, PARTIAL, FAILED, BLOCKED = "OK", "PARTIAL", "FAILED", "BLOCKED"
GOOD = (OK, PARTIAL)

_MON = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}


def now_ist() -> dt.datetime:
    return dt.datetime.now(IST).replace(microsecond=0)


def today_ist() -> dt.date:
    return now_ist().date()


def parse_date(s: Any) -> Optional[dt.date]:
    """Tolerant date parser for the formats NSE / EP use. Returns None when unparseable (never guesses)."""
    if s is None:
        return None
    if isinstance(s, dt.datetime):
        return s.date()
    if isinstance(s, dt.date):
        return s
    t = str(s).strip()
    if not t or t in {"-", "--", "NA", "N/A", "null", "None"}:
        return None
    t = t.split("T")[0] if re.match(r"^\d{4}-\d{2}-\d{2}T", t) else t
    t = t.split(" ")[0]
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", t)
    if m:
        try:
            return dt.date(int(m[1]), int(m[2]), int(m[3]))
        except ValueError:
            return None
    m = re.match(r"^(\d{1,2})[-/ ]([A-Za-z]{3})[A-Za-z]*[-/ ](\d{2,4})$", t)
    if m and m[2].upper() in _MON:
        y = int(m[3])
        y += 2000 if y < 100 else 0
        try:
            return dt.date(y, _MON[m[2].upper()], int(m[1]))
        except ValueError:
            return None
    m = re.match(r"^(\d{1,2})[-/](\d{1,2})[-/](\d{4})$", t)
    if m:
        try:
            return dt.date(int(m[3]), int(m[2]), int(m[1]))
        except ValueError:
            return None
    return None


def iso(d: Optional[dt.date]) -> Optional[str]:
    return d.isoformat() if d else None


def nse_date(d: dt.date) -> str:
    """DD-MM-YYYY, the format the NSE api/* endpoints take."""
    return d.strftime("%d-%m-%Y")


def to_float(x: Any) -> Optional[float]:
    """'10,45,000' / '581.35' / '-' -> float or None (null is never zero)."""
    if x is None:
        return None
    t = str(x).replace(",", "").replace("₹", "").strip()
    if not t or t in {"-", "--", "NA", "N/A", "null"}:
        return None
    try:
        return float(t)
    except ValueError:
        return None


def to_int(x: Any) -> Optional[int]:
    f = to_float(x)
    return int(round(f)) if f is not None else None


def date_chunks(since: dt.date, until: dt.date, days: int):
    cur = since
    while cur <= until:
        end = min(until, cur + dt.timedelta(days=days - 1))
        yield cur, end
        cur = end + dt.timedelta(days=1)


# ----------------------------------------------------------------------------- point-in-time stamps (EGE W1 amendment)
# Every row of an EGE feed carries: period_end (date the data describes), published_at (exchange broadcast/submission time,
# IST ISO, null when the source gives none), first_seen_at (our fetch time, kept across reruns while the row is unchanged),
# source_url, content_hash (sha1 of the normalised row). rows_as_of() is the replay gate: a row exists at `ts` only when
# published_at (else first_seen_at) <= ts.
PIT_VOLATILE = frozenset({"content_hash", "first_seen_at", "source_url"})


def to_ist_iso(s: Any) -> Optional[str]:
    """'31-OCT-2026 11:13:25' / '29-Oct-2026 12:36' / '2026-10-29T12:36:00' -> '2026-10-29T12:36:00+05:30'.
    A date with no time of day becomes the END of that IST day (conservative: never earlier than the source says). None if unreadable."""
    if s is None:
        return None
    if isinstance(s, dt.datetime):
        t = s if s.tzinfo else s.replace(tzinfo=IST)
        return t.astimezone(IST).replace(microsecond=0).isoformat()
    d = parse_date(s)
    if d is None:
        return None
    m = re.search(r"(?:T|\s)(\d{1,2}):(\d{2})(?::(\d{2}))?", str(s))
    if m:
        hh, mm, ss = int(m[1]), int(m[2]), int(m[3] or 0)
        if hh > 23 or mm > 59 or ss > 59:
            return None
        return dt.datetime(d.year, d.month, d.day, hh, mm, ss, tzinfo=IST).isoformat()
    return dt.datetime(d.year, d.month, d.day, 23, 59, 59, tzinfo=IST).isoformat()


def content_hash(row: dict) -> str:
    import hashlib
    body = {k: v for k, v in row.items() if k not in PIT_VOLATILE}
    return hashlib.sha1(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str).encode("utf-8")).hexdigest()


def stamp_pit(rows: list, *, key, prev_rows: Iterable = (), now: Optional[str] = None, source_url: Optional[str] = None) -> list:
    """Add the point-in-time fields in place. first_seen_at is carried from `prev_rows` (same key AND same content_hash);
    a new or changed row gets `now`. Fields a feed already set (period_end, published_at, source_url) are kept."""
    now = now or now_ist().isoformat()
    prev = {key(r): r for r in prev_rows if r.get("content_hash") and r.get("first_seen_at")}
    for r in rows:
        r.setdefault("period_end", None)
        r.setdefault("published_at", None)
        if not r.get("source_url"):
            r["source_url"] = source_url
        h = content_hash(r)
        p = prev.get(key(r))
        r["content_hash"] = h
        r["first_seen_at"] = p["first_seen_at"] if p and p["content_hash"] == h else now
    return rows


def _as_aware(ts: Any) -> dt.datetime:
    if isinstance(ts, dt.datetime):
        return ts if ts.tzinfo else ts.replace(tzinfo=IST)
    if isinstance(ts, dt.date):
        return dt.datetime(ts.year, ts.month, ts.day, 23, 59, 59, tzinfo=IST)
    iso_ = to_ist_iso(ts)
    if iso_ is None:
        raise ValueError(f"unreadable timestamp {ts!r}")
    return dt.datetime.fromisoformat(iso_)


def rows_as_of(feed, ts: Any, *, out_dir: Optional[Path] = None) -> list:
    """Replay helper. `feed` is a feed name (design/data/feeds/<feed>.jsonl, or the registry's data_file) or a list of rows.
    Returns the rows public at `ts`: published_at <= ts, or first_seen_at <= ts when published_at is null. A row with neither
    stamp is excluded (it cannot be shown to be public). A date `ts` means the end of that IST day; naive datetimes are IST."""
    if isinstance(feed, str):
        base = Path(out_dir or OUT_DIR)
        path = base / f"{feed}.jsonl"
        if not path.exists():
            spec = ((read_json(base / "feed_registry.json") or {}).get("feeds") or {}).get(feed) or {}
            path = base / Path(spec.get("data_file", "")).name if spec.get("data_file") else path
        rows = read_jsonl(path)
    else:
        rows = list(feed)
    cut = _as_aware(ts)
    out = []
    for r in rows:
        stamp = r.get("published_at") or r.get("first_seen_at")
        if not stamp:
            continue
        try:
            if _as_aware(stamp) <= cut:
                out.append(r)
        except ValueError:
            continue
    return out


# ----------------------------------------------------------------------------- IO
def configure_stdio() -> None:
    """UTF-8 stdout/stderr that never raises on an unencodable character (RB_OPS 3: the Windows cp1252 'charmap' crash).
    Called at the top of every feed CLI, so the fix does not depend on PYTHONIOENCODING being set."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):  # not a TextIOWrapper (e.g. redirected to a non-text stream)
            pass


def write_text_atomic(path: Path, text: str, attempts: int = 10) -> None:
    """tmp + os.replace, retried 10 times 0.5 s apart on PermissionError (a Windows reader holding the target open). If the replace
    still fails, the content is copied over the target (same as web/tools/atomic_io.py). RB_OPS 5."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    for i in range(attempts):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if i + 1 < attempts:
                time.sleep(0.5)
    try:
        shutil.copyfile(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def write_json_atomic(path: Path, obj: Any) -> None:
    write_text_atomic(path, json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def write_jsonl_atomic(path: Path, rows: Iterable[dict]) -> int:
    n = 0
    lines = []
    for r in rows:
        lines.append(json.dumps(r, ensure_ascii=False, separators=(",", ":")))
        n += 1
    write_text_atomic(path, "".join(l + "\n" for l in lines))
    return n


def read_jsonl(path: Path) -> list[dict]:
    path = Path(path)
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def read_json(path: Path) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


# ----------------------------------------------------------------------------- finish
def finish_feed(name: str, *, out_dir: Path = OUT_DIR, data_file: Optional[str] = None,
                rows: Optional[list] = None, as_json: Optional[Any] = None, text_data: Optional[str] = None,
                asof: Optional[str] = None, source_urls: Optional[list] = None,
                status: str = OK, reason: str = "", since: Optional[str] = None,
                until: Optional[str] = None, dry_run: bool = False, extra: Optional[dict] = None,
                write_registry: bool = True) -> dict:
    """Write data + meta (or only the meta on failure) and update the registry. Returns the meta dict.

    rows     : list of dict, written as JSONL to data_file (also the row_count source).
    text_data: alternatively the exact text to write to data_file (e.g. a CSV); `rows` is then only counted.
    as_json  : alternatively a dict/list written as JSON to data_file (row_count taken from `rows`
               if given, else len(as_json['rows'])).
    """
    out_dir = Path(out_dir)
    data_file = data_file or f"{name}.jsonl"
    data_path = out_dir / data_file
    meta_path = out_dir / f"{name}.meta.json"
    row_count = len(rows) if rows is not None else (
        len(as_json.get("rows", [])) if isinstance(as_json, dict) else (len(as_json) if as_json else 0))

    if status in GOOD and row_count == 0:           # fail closed: never an empty success
        status, reason = FAILED, (reason + "; " if reason else "") + "fetch produced zero rows"
    if status in GOOD and not asof:
        status, reason = FAILED, (reason + "; " if reason else "") + "no asof date could be derived"

    prev_meta = read_json(meta_path) or {}
    meta = {
        "feed": name,
        "status": status,
        "reason": reason or None,
        "asof": asof if status in GOOD else None,
        "fetched_at": now_ist().isoformat(),
        "source_urls": list(source_urls or []),
        "row_count": row_count if status in GOOD else 0,
        "since": since,
        "until": until,
        "data_file": f"design/data/feeds/{data_file}",
    }
    if extra:
        meta.update(extra)

    if status in GOOD:
        meta["last_success"] = meta["fetched_at"]
    else:
        meta["last_success"] = prev_meta.get("last_success")
        meta["previous_asof"] = prev_meta.get("asof")
        meta["previous_data_retained"] = data_path.exists()

    if dry_run:
        meta["dry_run"] = True
        return meta
    out_dir.mkdir(parents=True, exist_ok=True)
    if status in GOOD:
        if text_data is not None:
            write_text_atomic(data_path, text_data)
        elif as_json is not None:
            write_json_atomic(data_path, as_json)
        else:
            write_jsonl_atomic(data_path, rows or [])
    write_json_atomic(meta_path, meta)
    if write_registry:
        try:
            from . import feed_registry
            feed_registry.update_from_meta(name, meta, out_dir=out_dir)
        except Exception as e:  # registry trouble must not hide the feed result
            meta["registry_error"] = f"{type(e).__name__}: {e}"
    return meta


def base_parser(desc: str, default_since_days: Optional[int] = None) -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=desc)
    ap.add_argument("--since", help="YYYY-MM-DD (inclusive)")
    ap.add_argument("--until", help="YYYY-MM-DD (inclusive); default today IST")
    ap.add_argument("--dry-run", action="store_true", help="fetch and parse, write nothing")
    ap.add_argument("--out-dir", default=str(OUT_DIR))
    return ap


def resolve_window(args, default_since: dt.date, default_until: Optional[dt.date] = None):
    until = parse_date(args.until) if getattr(args, "until", None) else (default_until or today_ist())
    since = parse_date(args.since) if getattr(args, "since", None) else default_since
    if since is None or until is None:
        raise SystemExit("bad --since/--until (use YYYY-MM-DD)")
    if since > until:
        raise SystemExit("--since is after --until")
    return since, until


def print_meta(meta: dict) -> None:
    print(f"[{meta['feed']}] status={meta['status']} rows={meta['row_count']} asof={meta.get('asof')}"
          + (f" reason={meta['reason']}" if meta.get("reason") else ""))
    for u in meta.get("source_urls", [])[:6]:
        print(f"   src {u}")
    if len(meta.get("source_urls", [])) > 6:
        print(f"   ... {len(meta['source_urls'])} source urls in meta")


def exit_code(meta: dict) -> int:
    return {OK: 0, PARTIAL: 2, FAILED: 1, BLOCKED: 3}.get(meta["status"], 1)
