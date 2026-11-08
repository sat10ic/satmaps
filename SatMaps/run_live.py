#!/usr/bin/env python3
"""SatMaps Live Terminal Launcher.

Starts the live streaming daemon (SatMaps/live_server.py) in a background
subprocess, waits for it to become ready, and opens the accepted market map
release in the default web browser.
"""
import os
import hashlib
import json
import sys
import time
import subprocess
import webbrowser
import urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
_DATA_MARKER = "const DATA = window.DATA = "
# The last independently accepted root release remains the explicit fallback
# until the owner publishes a stable market_map.html release.
_LEGACY_RELEASE_NAME = "market_map_2026-09-28.html"
_LEGACY_RELEASE_SESSION = date(2026, 9, 28)
_LEGACY_RELEASE_SHA256 = "7c8bf6fed573c63a528287f4a73e5d4e71de9acd09766b7efccfa2003789972d"


def _embedded_session(path: Path) -> date | None:
    """Return the validated root DATA.session, not a nested/commented string."""
    try:
        content = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    start = content.find(_DATA_MARKER)
    if start < 0:
        return None
    encoded = content[start + len(_DATA_MARKER):]
    try:
        data, end = json.JSONDecoder().raw_decode(encoded)
    except (json.JSONDecodeError, ValueError):
        return None
    # DATA is emitted as a JavaScript assignment terminated by a semicolon.
    # Reject trailing corruption instead of treating a valid prefix as a release.
    if not encoded[end:].lstrip().startswith(";"):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("session"), str):
        return None
    try:
        parsed = date.fromisoformat(data["session"])
        return parsed if parsed.isoformat() == data["session"] else None
    except ValueError:
        return None


def select_market_map(directory: Path = HERE) -> Path | None:
    """Choose the stable owner release or the exact pinned legacy release.

    Other dated files are not acceptance receipts; previews and staging artifacts
    can never take over merely by having a newer session or filename.
    """
    stable = directory / "market_map.html"
    if stable.is_file():
        stable_day = _embedded_session(stable)
        if stable_day is not None:
            return stable

    legacy = directory / _LEGACY_RELEASE_NAME
    if not legacy.is_file() or _embedded_session(legacy) != _LEGACY_RELEASE_SESSION:
        return None
    digest = hashlib.sha256(legacy.read_bytes()).hexdigest()
    return legacy if digest == _LEGACY_RELEASE_SHA256 else None


def is_server_running() -> bool:
    try:
        resp = urllib.request.urlopen("http://127.0.0.1:8765/api/status", timeout=1)
        return resp.status == 200
    except Exception:
        return False


def main():
    # A launcher must never create an unreviewed release as a startup side effect.
    target_html = select_market_map(HERE)
    if target_html is None:
        print("[X] No accepted market map release is available. Build, review, and publish a release first.")
        return 2

    print("=" * 60)
    print("  SatMaps Live Streaming Terminal Launcher")
    print("=" * 60)

    # 1. Check if server already running
    if is_server_running():
        print("[✓] SatMaps Live Server is already running on port 8765.")
    else:
        print("[*] Starting SatMaps Live Streaming Server (SatMaps/live_server.py)...")
        server_py = HERE / "live_server.py"
        proc = subprocess.Popen(
            [sys.executable, str(server_py)],
            cwd=str(REPO),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )
        # Wait up to 10s for server to report ready
        started = False
        for _ in range(20):
            time.sleep(0.5)
            if is_server_running():
                started = True
                break
        if started:
            print("[✓] SatMaps Live Server online at http://127.0.0.1:8765")
            print("    WebSocket: ws://127.0.0.1:8765/ws/live")
        else:
            print("[!] Warning: Server did not respond within 10s. Opening offline EOD map...")

    # 2. Open only the accepted release selected before server startup.
    print(f"[*] Opening terminal: {target_html.name}")
    webbrowser.open(target_html.as_uri())

    print("\nTerminal active. Keep this window open to maintain live streaming.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down launcher.")


if __name__ == "__main__":
    raise SystemExit(main())
