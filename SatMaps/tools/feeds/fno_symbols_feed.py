# -*- coding: utf-8 -*-
"""Nightly refresh of fno_symbols.json (EGE_W2, Fable §2.1 / §6 #9).

Refreshes fno_symbols.json from NSE F&O market-lots / underlying securities list
so that auction.py, snipes.py, archetypes.py, and surveillance_gate.py always
evaluate current F&O status rather than a static snapshot.

Endpoints:
  Market lots: https://nsearchives.nseindia.com/content/fo/fo_mktlots.csv
  Underlying API: https://www.nseindia.com/api/underlying-information
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Optional, Sequence, Union

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "tools.feeds"

from . import feedlib as fl
from .nse_http import OUT_DIR, ROOT, FeedFetchError, default_client

NAME = "fno_symbols"
DATA_FILE = f"{NAME}.jsonl"
META_FILE = f"{NAME}.meta.json"
MAX_LAG_DAYS = 4
URL = "https://nsearchives.nseindia.com/content/fo/fo_mktlots.csv"

# Indices to exclude from individual stock F&O lists
INDEX_SYMBOLS = frozenset({
    "NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "NIFTYNXT50", "NIFTYFPI",
    "NIFTY MID SELECT", "INDIA VIX"
})

SYM_RX = re.compile(r"^[A-Z0-9][A-Z0-9&\-\.]*$")


def parse_fno_symbols(payload: Union[str, bytes, dict, list], source_url: str = URL) -> list[str]:
    """Parse list of underlying F&O stock symbols."""
    symbols = set()

    if isinstance(payload, bytes):
        payload = payload.decode("utf-8", errors="replace")

    if isinstance(payload, str):
        text = payload.lstrip("\ufeff").strip()
        if text.startswith("[") or text.startswith("{"):
            try:
                payload = json.loads(text)
            except ValueError:
                pass

    if isinstance(payload, list):
        for item in payload:
            if isinstance(item, str):
                sym = item.strip().upper()
                if SYM_RX.match(sym) and sym not in INDEX_SYMBOLS:
                    symbols.add(sym)
            elif isinstance(item, dict):
                sym = str(item.get("symbol") or item.get("underlying") or "").strip().upper()
                if SYM_RX.match(sym) and sym not in INDEX_SYMBOLS:
                    symbols.add(sym)
    elif isinstance(payload, dict):
        data = payload.get("data") or payload.get("underlyingList") or []
        for item in data:
            sym = str(item.get("symbol") or item.get("underlying") or "").strip().upper()
            if SYM_RX.match(sym) and sym not in INDEX_SYMBOLS:
                symbols.add(sym)
    elif isinstance(payload, (str, io.StringIO)):
        reader = csv.reader(io.StringIO(payload) if isinstance(payload, str) else payload)
        lines = [r for r in reader if any(str(c).strip() for c in r)]
        if not lines:
            return []

        sym_col = None
        start_row = 0
        for idx, row in enumerate(lines[:5]):
            h_upper = [str(c).strip().upper() for c in row]
            col = next((i for i, h in enumerate(h_upper) if h == "SYMBOL"), None)   # exact: the real header is UNDERLYING,SYMBOL,...
            if col is None:
                col = next((i for i, h in enumerate(h_upper) if "SYMBOL" in h or "UNDERLYING" in h), None)
            if col is not None:
                sym_col = col
                start_row = idx + 1
                break

        for line in lines[start_row:]:
            if not line:
                continue
            if sym_col is not None and sym_col < len(line):
                sym = str(line[sym_col]).strip().upper()
            else:
                c0 = str(line[0]).strip()
                if c0.isdigit() and len(line) >= 2:
                    sym = str(line[1]).strip().upper()
                else:
                    sym = c0.upper()

            if not sym or sym.isdigit() or sym in ("SYMBOL", "UNDERLYING", "MARKET LOTS"):
                continue
            if SYM_RX.match(sym) and sym not in INDEX_SYMBOLS and not sym.startswith("INDEX"):
                symbols.add(sym)
    else:
        raise FeedFetchError(f"unsupported payload type: {type(payload)}", url=source_url)

    return sorted(symbols)


def update_fno_symbols_json(symbols: Sequence[str], target_path: Optional[Path] = None) -> Path:
    """Atomically write symbols list to fno_symbols.json."""
    if target_path is None:
        target_path = Path(ROOT) / "fno_symbols.json"
    else:
        target_path = Path(target_path)

    fl.write_json_atomic(target_path, sorted(symbols))
    return target_path


def run(
    as_of: Optional[dt.date] = None,
    client: Any = None,
    out_dir: Path = OUT_DIR,
    target_json: Optional[Path] = None,
    payload: Optional[Union[str, bytes, dict, list]] = None,
    dry_run: bool = False
) -> dict:
    """Fetch/parse F&O symbols, update fno_symbols.json and feed registry."""
    asof_date = as_of or fl.today_ist()
    c = client or default_client()
    url = URL
    err = None

    if payload is None:
        try:
            payload = c.get_bytes(url)
        except Exception as e:
            err = str(e)

    if err:
        return fl.finish_feed(
            NAME,
            out_dir=out_dir,
            data_file=DATA_FILE,
            rows=[],
            status=fl.FAILED,
            reason=f"failed fetching F&O symbols: {err}",
            asof=asof_date.isoformat(),
            source_urls=[url],
            dry_run=dry_run
        )

    try:
        symbols = parse_fno_symbols(payload, source_url=url)
    except Exception as e:
        return fl.finish_feed(
            NAME,
            out_dir=out_dir,
            data_file=DATA_FILE,
            rows=[],
            status=fl.FAILED,
            reason=f"parsing error: {e}",
            asof=asof_date.isoformat(),
            source_urls=[url],
            dry_run=dry_run
        )

    if not symbols:
        return fl.finish_feed(
            NAME,
            out_dir=out_dir,
            data_file=DATA_FILE,
            rows=[],
            status=fl.FAILED,
            reason="zero F&O symbols parsed",
            asof=asof_date.isoformat(),
            source_urls=[url],
            dry_run=dry_run
        )

    # Convert to JSONL rows for registry
    rows = [{"symbol": s, "as_of": asof_date.isoformat(), "source_url": url} for s in symbols]

    if not dry_run:
        try:
            update_fno_symbols_json(symbols, target_path=target_json)
            # audit m1: keep this refresh's membership so auction.fno_symbols() can take the union of dated snapshots
            fl.write_json_atomic(Path(out_dir) / f"fno_symbols_{asof_date.isoformat()}.json", sorted(symbols))
        except OSError as e:  # a write that did not happen must never be reported as OK (RB_OPS 1)
            return fl.finish_feed(NAME, out_dir=out_dir, data_file=DATA_FILE, rows=[], status=fl.FAILED,
                                  reason=f"fno_symbols.json not written: {e}", asof=asof_date.isoformat(),
                                  source_urls=[url], dry_run=dry_run)

    return fl.finish_feed(
        NAME,
        out_dir=out_dir,
        data_file=DATA_FILE,
        rows=rows,
        status=fl.OK,
        asof=asof_date.isoformat(),
        source_urls=[url],
        extra={"symbol_count": len(symbols)},
        dry_run=dry_run
    )


def main(argv=None) -> int:
    """CLI (RB_OPS 1): python tools/feeds/fno_symbols_feed.py [--dry-run] [--out-dir DIR]. Rewrites fno_symbols.json when OK.
    Exit 0 = OK, 1 = FAILED (fetch, parse, zero symbols or an unwritable target). A no-op can no longer exit 0."""
    fl.configure_stdio()
    ap = fl.base_parser("NSE F&O underlying symbols -> fno_symbols.json (repo root) and the feed registry.")
    a = ap.parse_args(argv)
    meta = run(out_dir=Path(a.out_dir), dry_run=a.dry_run)
    fl.print_meta(meta)
    return fl.exit_code(meta)


if __name__ == "__main__":
    sys.exit(main())
