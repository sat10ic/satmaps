"""Polite order-like PDF text cache, 2 MB download cap and 60-minute resume budget."""
from __future__ import annotations

import argparse
import collections
import hashlib
import io
import time
from pathlib import Path
from urllib.parse import urlparse

from tools.feeds import feedlib as fl
from tools.feeds.announcements_archive import order_like
from tools.feeds.nse_http import FeedFetchError, default_client
from .common import ROOT, jsonl, limit_memory

CAP = 2_000_000
CACHE = ROOT / "design/data/reg30/pdf_text"


def cache_path(url, cache_dir=CACHE):
    return Path(cache_dir) / (hashlib.sha256(url.encode()).hexdigest() + ".json")


class CappedResponse:
    def __init__(self, response):
        self.response = response

    def __getattr__(self, key):
        return getattr(self.response, key)

    @property
    def content(self):
        chunks, size = [], 0
        try:
            for chunk in self.response.iter_content(65536):
                size += len(chunk)
                if size > CAP:
                    raise FeedFetchError("PDF exceeds 2 MB cap", url=self.response.url)
                chunks.append(chunk)
            return b"".join(chunks)
        finally:
            self.response.close()


class CappedSession:
    def __init__(self, session):
        self.session, self.headers = session, session.headers

    def get(self, url, **kw):
        # Keep warm-ups ordinary; attachment bodies are streamed through the cap.
        if url.rstrip("/") == "https://www.nseindia.com":
            return self.session.get(url, **kw)
        response = self.session.get(url, stream=True, **kw)
        if response.status_code != 200:
            response.close()
        return CappedResponse(response)

    def close(self):
        self.session.close()


def extract_pdf(body):
    if len(body) > CAP:
        raise ValueError("PDF exceeds 2 MB cap")
    if not body.lstrip().startswith(b"%PDF"):
        raise ValueError("attachment is not a PDF")
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(body))
    parts, length = [], 0
    for page in reader.pages:
        text = page.extract_text() or ""
        length += len(text.encode("utf-8"))
        if length > CAP:
            raise ValueError("extracted text exceeds 2 MB cap")
        parts.append(text)
    return "\n".join(parts)


def run(*, input_path=fl.OUT_DIR / "announcements.jsonl", cache_dir=CACHE, client=None,
        budget_seconds=3600, clock=time.monotonic):
    if client is None:
        client = default_client(min_interval=2.0)
        client.s = CappedSession(client.s)
    cache_dir = Path(cache_dir)
    cursor_path = cache_dir.parent / "pdf_text.cursor.json"
    cursor = fl.read_json(cursor_path) or {}
    started, processed, errors, seen = clock(), 0, [], set()
    for row in jsonl(input_path):
        if row.get("kind") != "ANNOUNCEMENT" or not "2025-12-01" <= str(row.get("date")) <= "2026-11-07" or not order_like(row):
            continue
        url = row.get("attachment")
        if not url or url in seen:
            continue
        seen.add(url)
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname not in ("nsearchives.nseindia.com", "archives.nseindia.com", "www.nseindia.com"):
            errors.append({"url": url, "error": "attachment outside allowed exchange hosts"})
            continue
        path = cache_path(url, cache_dir)
        previous = fl.read_json(path)
        if previous and previous.get("status") in ("ok", "no_text", "oversize"):
            continue
        remaining = min(budget_seconds, 3600) - (clock() - started)
        if remaining <= 0 or (hasattr(client, "retries") and remaining < 480):
            break
        try:
            body = client.get_bytes(url, cache=False)
            text = extract_pdf(body)
            result = {"url": url, "status": "ok" if text.strip() else "no_text", "text": text,
                      "pdf_sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body)}
        except Exception as exc:
            error = str(exc)
            result = {"url": url, "status": "oversize" if "2 MB cap" in error else "failed",
                      "text": "", "error": type(exc).__name__ + ": " + error[:400]}
            errors.append({"url": url, "error": result["error"]})
        result["fetched_at"] = fl.now_ist().isoformat()
        fl.write_json_atomic(path, result)
        processed += 1
        cursor.update(last_url=url, processed_this_run=processed, errors=errors[-20:], updated_at=fl.now_ist().isoformat())
        fl.write_json_atomic(cursor_path, cursor)
        print(f"pdf {processed}: {result['status']} {row['symbol']}", flush=True)
        # Network-wide failures should be resumed later, not repeated for every filing.
        if result["status"] == "failed" and any(x in result.get("error", "") for x in ("HTTP 403", "HTTP 429", "Timeout", "timed out")):
            break
    cursor.update(processed_this_run=processed, errors=errors[-20:], updated_at=fl.now_ist().isoformat(),
                  **summarize_cache(input_path, cache_dir))
    fl.write_json_atomic(cursor_path, cursor)
    return cursor


def summarize_cache(input_path, cache_dir=CACHE):
    """Audit the cache without retrying unavailable or invalid attachment URLs."""
    eligible, missing, invalid_filings, urls = 0, 0, 0, set()
    for row in jsonl(input_path):
        if row.get("kind") == "ANNOUNCEMENT" and "2025-12-01" <= str(row.get("date")) <= "2026-11-07" and order_like(row):
            eligible += 1
            if row.get("attachment"):
                urls.add(row["attachment"])
                parsed = urlparse(row["attachment"])
                if parsed.scheme != "https" or parsed.hostname not in ("nsearchives.nseindia.com", "archives.nseindia.com", "www.nseindia.com"):
                    invalid_filings += 1
            else:
                missing += 1
    statuses, pending, invalid = collections.Counter(), [], []
    for url in sorted(urls):
        parsed = urlparse(url)
        valid = parsed.scheme == "https" and parsed.hostname in ("nsearchives.nseindia.com", "archives.nseindia.com", "www.nseindia.com")
        if not valid:
            invalid.append(url)
        cached = fl.read_json(cache_path(url, cache_dir)) or {} if valid else {}
        status = cached.get("status", "not_attempted") if valid else "invalid_url"
        statuses[status] += 1
        if status not in ("ok", "no_text", "oversize"):
            pending.append(url)
    return dict(eligible_order_like_filings=eligible, unique_attachment_urls=len(urls),
                valid_attachment_urls=len(urls) - len(invalid), invalid_attachment_urls=invalid,
                invalid_attachment_filings=invalid_filings,
                missing_attachment_filings=missing, cache_status_counts=dict(statuses), pending_urls=pending,
                available_attachments_complete=not pending,
                text_complete=not pending and not missing and not statuses["no_text"] and not statuses["oversize"])


def main():
    limit_memory()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--budget-seconds", type=float, default=3600)
    args = ap.parse_args()
    print(run(budget_seconds=args.budget_seconds))


if __name__ == "__main__":
    main()
