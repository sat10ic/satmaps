#!/usr/bin/env python3
"""S-69 sample Analyst pack builder - EXISTING data only, no fabrication.

Reads the LATEST existing product artifact (market_map_2026-10-01.html), extracts
the inlined DATA payload, decodes the existing candle buffer (gzip + base64 of the
Int32Array store the product itself uses) and builds one Analyst pack through
tools/s69_analyst_pack.py. Writes design/data/S69_SAMPLE_PACK_2026-10-05.json.

No network, no model call, no build, no UI edit. The artifact is read-only.
`--check` rebuilds in memory and compares the hash with the file on disk.

Usage:
  python tools/s69_build_sample.py
  python tools/s69_build_sample.py --check
"""
from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import s69_analyst_pack as S69  # noqa: E402

DEFAULT_ARTIFACT = REPO / "market_map_2026-10-01.html"
DEFAULT_OUT = REPO / "design" / "data" / "S69_SAMPLE_PACK_2026-10-05.json"
GENERATED_DATE = "2026-10-05"


def find_payload(html: str):
    """Extract the inlined DATA object (same anchor the product and probes use)."""
    m = re.search(r"const\s+DATA\s*=\s*window\.DATA\s*=\s*", html)
    if not m:
        m = re.search(r"\bDATA\s*=\s*(?=\s*\{)", html)
        if not m:
            raise SystemExit("FAIL: no DATA anchor in the artifact")
    brace = html.index("{", m.end())
    obj, _end = json.JSONDecoder().raw_decode(html, brace)
    return obj


def decode_candles(payload, symbols):
    """Decode the existing candle buffer for `symbols` only (read-only).

    Buffer format (ui/js/app.js initCandleStore): base64(gzip(Int32Array)),
    5 ints per bar = o,h,l,c,v (prices x100); candleIndex[sym] = [startBar, count];
    dates = the tail of sessionDates aligned to `count`.
    """
    buf_b64 = payload.get("candleBuffer")
    index = payload.get("candleIndex") or {}
    session_dates = payload.get("sessionDates") or []
    if not buf_b64:
        raise SystemExit("FAIL: artifact carries no candleBuffer")
    raw = gzip.decompress(base64.b64decode(buf_b64))
    buffer_sha = hashlib.sha256(raw).hexdigest().upper()
    import array
    i32 = array.array("i")
    i32.frombytes(raw)
    if sys.byteorder != "little":
        i32.byteswap()
    out = {}
    for sym in symbols:
        info = index.get(sym)
        if not info:
            continue
        start_bar, count = int(info[0]), int(info[1])
        count = min(count, S69.MAX_BARS)
        date_offset = max(0, len(session_dates) - int(info[1]))
        bars = []
        for i in range(count):
            base = (start_bar + (int(info[1]) - count) + i) * 5
            o = i32[base] / 100.0
            h = i32[base + 1] / 100.0
            lo = i32[base + 2] / 100.0
            c = i32[base + 3] / 100.0
            v = i32[base + 4]
            d = session_dates[date_offset + (int(info[1]) - count) + i] \
                if date_offset + (int(info[1]) - count) + i < len(session_dates) else None
            bars.append([o, h, lo, c, v, d])
        out[sym] = {"bars": bars, "index": [start_bar, int(info[1])]}
    return out, buffer_sha


def build_from_artifact(artifact_path, generated_date=GENERATED_DATE, limits=None):
    """Build the pack from the existing artifact. Deterministic for fixed inputs."""
    path = Path(artifact_path)
    html = path.read_text(encoding="utf-8", errors="replace")
    artifact_sha = hashlib.sha256(path.read_bytes()).hexdigest().upper()
    payload = find_payload(html)
    session = payload.get("session")
    rows = payload.get("rows") or []
    if isinstance(rows, dict):
        cols = rows.get("cols") or []
        rows = [dict(zip(cols, r)) for r in rows.get("data") or []]
    selected = S69.select_candidates(rows)[:S69.MAX_CANDIDATES]
    symbols = [r.get("s") for r in selected]
    candles, buffer_sha = decode_candles(payload, symbols)
    pack = S69.build_pack(payload, candles, session, generated_date,
                          artifact=path.name, buffer_sha=buffer_sha, limits=limits)
    return pack, {"artifact_sha256": artifact_sha, "buffer_sha256": buffer_sha,
                  "session": session, "candidates": len(selected)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build the S-69 sample pack (existing data only)")
    ap.add_argument("--artifact", default=str(DEFAULT_ARTIFACT))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--date", default=GENERATED_DATE)
    ap.add_argument("--check", action="store_true",
                    help="rebuild and compare the hash with the file on disk")
    args = ap.parse_args(argv)

    pack, meta = build_from_artifact(args.artifact, args.date)
    validation = S69.validate_pack(pack)
    withheld = sum(1 for c in pack["candidates"] if c["engine_plan"]["withheld"])
    unknown_slots = sum(1 for c in pack["candidates"] for s in c["indicator_stack"]
                        if s["status"] == "unknown")
    missing_slots = sum(1 for c in pack["candidates"] for s in c["indicator_stack"]
                        if s["status"] == "missing")
    print("artifact     : %s" % Path(args.artifact).name)
    print("artifact sha : %s" % meta["artifact_sha256"])
    print("candle sha   : %s" % meta["buffer_sha256"])
    print("session      : %s  generated: %s" % (meta["session"], args.date))
    print("candidates   : %d (cap %d)" % (meta["candidates"], S69.MAX_CANDIDATES))
    print("withheld     : %d of %d (gate/no-plan)" % (withheld, meta["candidates"]))
    print("slots        : unknown=%d missing=%d per candidate-set" % (unknown_slots, missing_slots))
    print("pack hash    : %s" % pack["pack_hash"])
    print("pack valid   : %s" % validation["status"])
    if validation["status"] != "valid":
        for c in validation["checks"]:
            if not c["ok"]:
                print("  FAILED %s :: %s" % (c["name"], c["detail"]))
        return 1
    if args.check:
        disk = Path(args.out)
        if not disk.is_file():
            print("CHECK FAIL: %s missing" % disk)
            return 1
        doc = json.loads(disk.read_text(encoding="utf-8"))
        same = doc.get("pack_hash") == pack["pack_hash"] \
            and S69.canonical_json(doc) == S69.canonical_json(pack)
        print("disk check   : %s" % ("MATCH (hash + canonical)" if same else "MISMATCH"))
        return 0 if same else 1
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(pack, indent=1, ensure_ascii=True) + "\n", encoding="utf-8")
    print("written      : %s (%d bytes)" % (out, out.stat().st_size))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
