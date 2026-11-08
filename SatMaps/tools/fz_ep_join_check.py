#!/usr/bin/env python
"""tools/fz_ep_join_check.py — the K1.1 join check for Checkpoint FZ (P3-07).

Runs the BUILDER's own build_ep_event() (build_theme_matrix.py) against the feed
(design/data/ep_earnings.jsonl) and the candles the ARTIFACT itself carries, and
prints one JSON object per sampled symbol. tools/fz_probe.cjs re-derives the same
join in Node and compares the two — so the join the builder ships and the join
the UI re-derives are proven to be the same arithmetic, on tonight's data.

Usage:
  python tools/fz_ep_join_check.py [artifact.html] [--samples 40] [--json]

The artifact is only READ. Nothing is written.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import gzip
import importlib.util
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BUILDER = REPO / "build_theme_matrix.py"
FEED = REPO / "design" / "data" / "ep_earnings.jsonl"


def load_builder():
    spec = importlib.util.spec_from_file_location("fz_builder", BUILDER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)          # module-level code only (no build runs)
    return mod


def extract_payload(artifact: Path) -> dict:
    s = artifact.read_text(encoding="utf-8", errors="replace")
    marker = "const DATA = window.DATA = "
    i = s.find(marker)
    if i < 0:
        raise SystemExit("payload marker not found")
    dec = json.JSONDecoder()
    obj, _end = dec.raw_decode(s[i + len(marker):])
    return obj


def decode_candles(payload: dict) -> dict[str, list]:
    raw = gzip.decompress(base64.b64decode(payload["candleBuffer"]))
    import array
    arr = array.array("i")
    arr.frombytes(raw[: len(raw) - (len(raw) % 4)])
    idx = payload.get("candleIndex") or {}
    dates = payload.get("sessionDates") or []
    out = {}
    for sym, (start, count) in idx.items():
        off = max(0, len(dates) - count)
        bars = []
        for i in range(count):
            b = (start + i) * 5
            bars.append({"o": arr[b] / 100.0, "h": arr[b + 1] / 100.0, "l": arr[b + 2] / 100.0,
                         "c": arr[b + 3] / 100.0, "v": arr[b + 4], "d": dates[off + i] if off + i < len(dates) else ""})
        out[sym] = bars
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("artifact", nargs="?", default=str(REPO / "market_map_2026-09-22.html"))
    ap.add_argument("--samples", type=int, default=40)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    btm = load_builder()
    payload = extract_payload(Path(args.artifact))
    candles = decode_candles(payload)
    feed = btm.load_ep_feed(FEED)

    results = []
    for sym in sorted(candles.keys()):
        rows = feed.get(sym)
        if not rows:
            continue
        bars = candles[sym]
        dates = [dt.date.fromisoformat(b["d"]) for b in bars]
        highs = [b["h"] for b in bars]
        lows = [b["l"] for b in bars]
        closes = [b["c"] for b in bars]
        vols = [b["v"] for b in bars]
        ev = btm.build_ep_event(rows, dates, len(bars) - 1, highs, lows, closes, vols)
        if ev is None:
            continue
        results.append({"sym": sym, "epEvent": ev})
        if len(results) >= args.samples:
            break

    out = {"samples": len(results), "rows": results}
    if args.json:
        print(json.dumps(out))
    else:
        print(f"{len(results)} sampled symbols carry a feed match inside the 40-bar window")
        for r in results[:10]:
            e = r["epEvent"]
            print(f"  {r['sym']:12s} {e['filingSession']} {str(e['quality']):9s} epsYoy={e['epsYoy']} "
                  f"gap={e['gapPct']} age={e['sessionsSince']} edLow={e['edLow']} held={e['edLowHeld']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
