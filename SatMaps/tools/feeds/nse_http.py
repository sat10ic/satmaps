# -*- coding: utf-8 -*-
"""Shared polite HTTP client for the NSE JSON API and nsearchives (W4a feeds).

Approach copied from tools/fetch_surveillance.py (browser User-Agent is mandatory, JSON accept),
plus what the api/* endpoints additionally need: a cookie warm-up against the home page.

Rules
  * at most 1 request per MIN_INTERVAL seconds (process-wide throttle)
  * retry with exponential backoff on transient failures (timeouts, resets, 429, 5xx, and
    401/403 which usually means the cookie went stale: the session is re-warmed first)
  * an optional on-disk cache keyed by URL+params so re-runs do not re-hit NSE
  * never returns an HTML bot-wall page as if it were data: get_json() raises FeedFetchError
No credentials are used or stored.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Optional

try:
    import requests
except ImportError:  # pragma: no cover - requests is present in the project interpreter
    requests = None  # type: ignore

FEEDS_DIR = Path(__file__).resolve().parent
ROOT = FEEDS_DIR.parent.parent                       # SatMaps/
OUT_DIR = ROOT / "design" / "data" / "feeds"
CACHE_DIR = OUT_DIR / "_cache"

BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/129.0 Safari/537.36"
)
MIN_INTERVAL = 1.0           # seconds between requests (<= 1 request/second)
WARM_URLS = ("https://www.nseindia.com/",)


class FeedFetchError(RuntimeError):
    """A fetch that must be recorded as FAILED (never as an empty success)."""

    def __init__(self, message: str, *, url: str = "", status: Optional[int] = None):
        super().__init__(message)
        self.url = url
        self.status = status


class NseClient:
    def __init__(self, *, cache_dir: Optional[Path] = CACHE_DIR, min_interval: float = MIN_INTERVAL,
                 timeout: int = 40, retries: int = 4, backoff: float = 2.0, session=None,
                 sleep=time.sleep, clock=time.monotonic, shared_throttle: Optional[Path] = None):
        if session is None:
            if requests is None:
                raise FeedFetchError("the 'requests' package is not installed")
            session = requests.Session()
        self.s = session
        self.s.headers.update({
            "User-Agent": BROWSER_UA,
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate",
            "Referer": "https://www.nseindia.com/",
            "Connection": "keep-alive",
        })
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.min_interval = min_interval
        self.timeout = timeout
        self.retries = retries
        self.backoff = backoff
        self._sleep = sleep
        self._clock = clock
        self._last = -1e9
        # cross-process throttle: several feed processes share one <=1 req/s budget via a timestamp file
        self.shared_path = Path(shared_throttle) if shared_throttle else None
        self._warm = False
        self.request_count = 0
        self.urls_used: list[str] = []

    # ------------------------------------------------------------------ throttle / warm-up
    def _throttle(self) -> None:
        if self.shared_path is not None:
            try:
                last = float(self.shared_path.read_text())
            except (OSError, ValueError):
                last = 0.0
            wait = self.min_interval - (time.time() - last)
            if wait > 0:
                self._sleep(wait)
            try:
                self.shared_path.parent.mkdir(parents=True, exist_ok=True)
                self.shared_path.write_text(repr(time.time()))
            except OSError:
                pass
            return
        wait = self.min_interval - (self._clock() - self._last)
        if wait > 0:
            self._sleep(wait)
        self._last = self._clock()

    def reset_session(self) -> None:
        """Drop the HTTP session (cookies, pooled connections) and warm up again on the next request. Used by long
        runs after a read timeout: a stuck connection does not recover, a fresh one does."""
        if requests is None:
            return
        try:
            self.s.close()
        except Exception:
            pass
        s = requests.Session()
        s.headers.update(self.s.headers)
        self.s, self._warm = s, False

    def warm_up(self, force: bool = False) -> None:
        if self._warm and not force:
            return
        for u in WARM_URLS:
            self._throttle()
            try:
                self.s.get(u, headers={"Accept": "text/html,application/xhtml+xml"}, timeout=self.timeout)
            except Exception:
                pass          # a failed warm-up surfaces as a failed data request
        self._warm = True

    # ------------------------------------------------------------------ cache
    def _cache_path(self, url: str, params: Optional[dict]) -> Optional[Path]:
        if not self.cache_dir:
            return None
        key = url + "?" + json.dumps(params or {}, sort_keys=True)
        return self.cache_dir / (hashlib.sha1(key.encode()).hexdigest()[:20] + ".bin")

    # ------------------------------------------------------------------ core GET
    def get_bytes(self, url: str, params: Optional[dict] = None, *, cache: bool = False,
                  cache_ttl: float = 6 * 3600, warm: bool = True, referer: Optional[str] = None) -> bytes:
        cp = self._cache_path(url, params) if cache else None
        if cp is not None and cp.exists() and (time.time() - cp.stat().st_mtime) < cache_ttl:
            return cp.read_bytes()
        if warm:
            self.warm_up()
        headers = {"Referer": referer} if referer else None
        last_err = "no attempt made"
        status: Optional[int] = None
        for attempt in range(self.retries + 1):
            self._throttle()
            self.request_count += 1
            try:
                r = self.s.get(url, params=params, headers=headers, timeout=self.timeout)
                status = r.status_code
                full = r.url
                if full not in self.urls_used:
                    self.urls_used.append(full)
                if status == 200:
                    body = r.content
                    if cp is not None:
                        cp.parent.mkdir(parents=True, exist_ok=True)
                        cp.write_bytes(body)
                    return body
                last_err = f"HTTP {status}"
                if status in (401, 403):
                    self.warm_up(force=True)       # cookie probably stale
                elif status == 404:
                    raise FeedFetchError(f"HTTP 404 (not published / wrong endpoint): {full}", url=full, status=404)
                elif status not in (429, 500, 502, 503, 504):
                    raise FeedFetchError(f"HTTP {status}: {full}", url=full, status=status)
            except FeedFetchError:
                raise
            except Exception as e:                  # timeout / reset / DNS
                last_err = f"{type(e).__name__}: {e}"
            if attempt < self.retries:
                self._sleep(self.backoff * (2 ** attempt))
        raise FeedFetchError(f"gave up after {self.retries + 1} attempts ({last_err}): {url}", url=url, status=status)

    def get_json(self, url: str, params: Optional[dict] = None, **kw) -> Any:
        body = self.get_bytes(url, params, **kw)
        text = body.decode("utf-8-sig", "replace").strip()
        if not text:
            raise FeedFetchError(f"empty body: {url}", url=url)
        if text[:1] not in "{[":
            raise FeedFetchError(f"non-JSON body (bot wall?) {text[:80]!r}: {url}", url=url)
        try:
            return json.loads(text)
        except ValueError as e:
            raise FeedFetchError(f"unparseable JSON ({e}): {url}", url=url)

    def post_bytes(self, url: str, data: dict) -> bytes:
        """Public archive form submission under the same serial throttle/retry budget."""
        last = None
        for attempt in range(self.retries + 1):
            self._throttle()
            self.request_count += 1
            try:
                response = self.s.post(url, data=data, timeout=self.timeout,
                                       headers={"Referer": url})
                if response.status_code == 200:
                    return response.content
                last = f"HTTP {response.status_code}"
                if response.status_code not in (429, 500, 502, 503, 504):
                    break
            except Exception as exc:
                last = f"{type(exc).__name__}: {exc}"
            if attempt < self.retries:
                self._sleep(self.backoff * 2 ** attempt)
        raise FeedFetchError(f"public archive POST failed: {last}", url=url)


def default_client(**kw) -> "NseClient":
    """The client every feed uses: on-disk cache + the cross-process 1 req/s throttle."""
    kw.setdefault("shared_throttle", CACHE_DIR / ".last_request")
    return NseClient(**kw)
