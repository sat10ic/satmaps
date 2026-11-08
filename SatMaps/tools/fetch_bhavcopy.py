"""Fetch the NSE bhavcopy for a session date (idempotent, honest about 404s).

NSE rejects the default urllib user-agent, so a browser UA is sent. A 404 means
"not published yet" (the normal state before ~18:00 IST on a trading day) and is
NOT an error. Existing files are never overwritten; every attempt is appended to
design/data/fetch_log.jsonl with the file's sha256.

Usage:
    python tools/fetch_bhavcopy.py                 # today's IST date
    python tools/fetch_bhavcopy.py --date 2026-09-25
    python tools/fetch_bhavcopy.py --date 2026-09-25 --url http://127.0.0.1:PORT/  # local test
"""
import argparse
import datetime as dt
import hashlib
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BHAV = os.path.abspath(os.path.join(REPO, "..", "data", "bhavcopy"))
LOG = os.path.join(REPO, "design", "data", "fetch_log.jsonl")

ARCHIVE = "https://archives.nseindia.com/products/content/"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def target_name(day: dt.date) -> str:
    return f"sec_bhavdata_full_{day.strftime('%d%m%Y')}.csv"


def sha256_of(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def is_bhav_csv(data: bytes) -> bool:
    """True if data is UTF-8 text whose header row has a SYMBOL column (house CSV format)."""
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return False
    header = text.lstrip().split("\n", 1)[0]
    return "SYMBOL" in [col.strip() for col in header.split(",")]


def xlsx_to_csv_bytes(data: bytes) -> bytes:
    """Convert an NSE .xlsx bhavcopy to the house CSV format: ', ' separators, '\\n' line ends."""
    import pandas as pd  # lazy: CSV-only runs do not need pandas

    df = pd.read_excel(io.BytesIO(data), dtype=str)
    lines = [", ".join(str(col).strip() for col in df.columns)]
    for row in df.itertuples(index=False):
        lines.append(", ".join("" if pd.isna(v) else str(v).strip() for v in row))
    return ("\n".join(lines) + "\n").encode("utf-8")


def normalize_bhav(data: bytes) -> Tuple[Optional[bytes], str]:
    """Return (csv_bytes, note) for usable content, or (None, reason) for bad content.

    xlsx (starts with b"PK") is converted; CSV with a SYMBOL header passes through unchanged;
    anything else (e.g. an HTML error page) is rejected.
    """
    if data[:2] == b"PK":
        try:
            csv_data = xlsx_to_csv_bytes(data)
        except Exception as exc:  # noqa: BLE001 — a corrupt xlsx is bad content, not a crash
            return None, f"xlsx unreadable: {type(exc).__name__}: {exc}"
        if not is_bhav_csv(csv_data):
            return None, "xlsx converted but has no SYMBOL header"
        return csv_data, "converted xlsx -> csv"
    if is_bhav_csv(data):
        return data, ""
    return None, "neither bhavcopy csv nor xlsx"


def append_log(rec: dict) -> None:
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def fetch(day: dt.date, base_url: str = ARCHIVE, retries: int = 3, timeout: int = 60) -> dict:
    name = target_name(day)
    dest = os.path.join(BHAV, name)
    if os.path.exists(dest):
        rec = {"ts": dt.datetime.now().isoformat(timespec="seconds"), "date": day.isoformat(),
               "status": "already_present", "file": name, "bytes": os.path.getsize(dest),
               "sha256": sha256_of(dest)}
        append_log(rec)
        return rec

    url = f"{base_url}{name}"
    last = None
    for attempt in range(1, retries + 1):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read()
            content, note = normalize_bhav(data)
            if content is None:  # e.g. HTML error page: never write it under the .csv name
                rec = {"ts": dt.datetime.now().isoformat(timespec="seconds"), "date": day.isoformat(),
                       "status": "bad_content", "file": name, "bytes": len(data), "url": url,
                       "detail": note}
                append_log(rec)
                return rec
            os.makedirs(BHAV, exist_ok=True)
            # atomic write: never leave a partial file a build could pick up
            tmp = dest + ".part"
            with open(tmp, "wb") as fh:
                fh.write(content)
            os.replace(tmp, dest)
            rec = {"ts": dt.datetime.now().isoformat(timespec="seconds"), "date": day.isoformat(),
                   "status": "downloaded", "file": name, "bytes": len(content),
                   "sha256": sha256_of(dest), "url": url}
            if note:
                rec["note"] = note
            append_log(rec)
            return rec
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                rec = {"ts": dt.datetime.now().isoformat(timespec="seconds"), "date": day.isoformat(),
                       "status": "not_published", "http": 404, "url": url,
                       "note": "NSE has not published this session yet (normal before ~18:00 IST)"}
                append_log(rec)
                return rec
            last = f"HTTP {exc.code}"
        except Exception as exc:  # noqa: BLE001 — network flakiness must not kill the run
            last = f"{type(exc).__name__}: {exc}"
        if attempt < retries:
            time.sleep(2 ** attempt)
    rec = {"ts": dt.datetime.now().isoformat(timespec="seconds"), "date": day.isoformat(),
           "status": "error", "detail": last, "url": url}
    append_log(rec)
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=None, help="YYYY-MM-DD (default: today, IST)")
    ap.add_argument("--url", default=ARCHIVE, help="base URL (tests point this at a local server)")
    args = ap.parse_args()

    day = dt.date.fromisoformat(args.date) if args.date else dt.datetime.now().date()
    rec = fetch(day, base_url=args.url)
    print(json.dumps(rec, ensure_ascii=False))
    return 0 if rec["status"] in ("downloaded", "already_present", "not_published") else 1


if __name__ == "__main__":
    sys.exit(main())
