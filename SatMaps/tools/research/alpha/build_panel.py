"""CLI: build the as-of panel into design/data/alpha_cache/panel/ (one parquet per year)."""
from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SAT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
if SAT not in sys.path:
    sys.path.insert(0, SAT)

from tools.research.alpha.panel import build_panel


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--start", type=int, default=2010)
    ap.add_argument("--end", type=int, default=2026)
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)
    p = build_panel(a.start, a.end, write=not a.no_write, workers=a.workers)
    print(f"panel rows={len(p)} symbols={p['symbol'].nunique()} sessions={p['session'].nunique()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
