#!/usr/bin/env python3
"""Pixel-sample the S-63 shots (dominant colour) + confirm they are not dark."""
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    print("PIL unavailable")
    sys.exit(0)

for name in sys.argv[1:]:
    p = Path(name)
    im = Image.open(p).convert("RGB").resize((80, 50))
    px = list(im.getdata())
    avg = tuple(sum(c[i] for c in px) // len(px) for i in range(3))
    dark = sum(1 for c in px if sum(c) < 200)
    print(p.name, "avg RGB", avg, "| dark px", dark, "/", len(px))
