#!/usr/bin/env python
"""Prepare a screenshot for the host vision path (S-16, 2026-10-05).

FINDING: vision timeouts correlate with image SIZE/FORMAT, not with the host path.
A 146 KB PNG at 1600px timed out on 5 consecutive attempts; the SAME frame as a
43 KB JPEG at 700px returned a full read in ~2s. So every screenshot that needs a
visual judgement goes through here first.

Usage:
  python tools/prep_vision.py <in.png> [--width 1000] [--quality 70] [--out DIR]
  python tools/prep_vision.py --batch <listfile>     # one line per png
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:  # noqa: BLE001
    try:
        from PIL import Image  # noqa: F811
    except Exception as exc:  # noqa: BLE001
        print("PIL is required: python -m pip install pillow", file=sys.stderr)
        raise SystemExit(2)

# Measured safe envelope: <=1000px wide JPEG. Bigger reliably times out.
SAFE_WIDTH = 1000
SAFE_QUALITY = 68
MAX_BYTES = 220_000


def prep(src: Path, width: int = SAFE_WIDTH, quality: int = SAFE_QUALITY, outdir: Path | None = None) -> Path:
    im = Image.open(src).convert("RGB")
    if im.size[0] > width:
        h = int(round(im.size[1] * width / im.size[0]))
        im = im.resize((width, h), Image.LANCZOS)
    outdir = outdir or src.parent
    outdir.mkdir(parents=True, exist_ok=True)
    dst = outdir / (src.stem + "_v" + ".jpg")
    q = quality
    while True:
        im.save(dst, "JPEG", quality=q, optimize=True)
        if os.path.getsize(dst) <= MAX_BYTES or q <= 40:
            return dst
        q -= 8


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("png", nargs="*")
    ap.add_argument("--batch", metavar="FILE")
    ap.add_argument("--width", type=int, default=SAFE_WIDTH)
    ap.add_argument("--quality", type=int, default=SAFE_QUALITY)
    ap.add_argument("--out", metavar="DIR")
    a = ap.parse_args()

    targets = [Path(p) for p in a.png]
    if a.batch:
        targets += [Path(l.strip()) for l in Path(a.batch).read_text(encoding="utf-8").splitlines() if l.strip()]
    if not targets:
        ap.print_help()
        return 2

    outdir = Path(a.out) if a.out else None
    for t in targets:
        if not t.exists():
            print(f"missing: {t}", file=sys.stderr)
            continue
        d = prep(t, a.width, a.quality, outdir)
        print(f"{t.name} -> {d.name}  {os.path.getsize(d)//1024} KB  {Image.open(d).size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())