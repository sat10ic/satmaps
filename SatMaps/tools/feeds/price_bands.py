# -*- coding: utf-8 -*-
"""Daily NSE price-band feed (EGE_W2, Fable §2.1 / §6 #9).

Replaces the crude H == L heuristic with explicit daily NSE price bands
(2% / 5% / 10% / 20% / No Band) so circuit locks can be detected precisely
and unsellable lower-circuit locks are identified before trading.

Endpoints:
  latest: https://nsearchives.nseindia.com/content/equities/sec_list.csv
  or JSON: https://www.nseindia.com/api/equity-master
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import re
import sys
from pathlib import Path
from typing import Any, Optional, Union

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "tools.feeds"

from . import feedlib as fl
from .nse_http import OUT_DIR, FeedFetchError, default_client

NAME = "price_bands"
DATA_FILE = f"{NAME}.jsonl"
META_FILE = f"{NAME}.meta.json"
MAX_LAG_DAYS = 4
URL = "https://nsearchives.nseindia.com/content/equities/sec_list.csv"

SYM_RX = re.compile(r"^[A-Z0-9][A-Z0-9&\-\.]*$")
VALID_BANDS = {2.0, 5.0, 10.0, 20.0}


def normalize_band(val: Any) -> tuple[Optional[float], str]:
    """Convert raw band value to (float_pct | None, canonical_str).
    E.g. '5' -> (5.0, '5%'), '20' -> (20.0, '20%'), 'No Band' or '0' -> (None, 'No Band').
    """
    if val is None:
        return None, "No Band"
    s = str(val).strip().replace("%", "")
    if not s or s.upper() in ("NO BAND", "NONE", "NULL", "0", "NA", "N/A", "-"):
        return None, "No Band"
    try:
        num = float(s)
        if num in VALID_BANDS or (0.5 <= num <= 40.0):
            return num, f"{num:g}%"
        if num == 0.0:
            return None, "No Band"
    except ValueError:
        pass
    return None, "No Band"


def parse_price_bands(payload: Union[str, bytes, dict, list], as_of: Optional[dt.date] = None, source_url: str = URL) -> tuple[list[dict], int]:
    """Parse NSE price bands from CSV or JSON. Returns (rows, dropped_count)."""
    rows = []
    dropped = 0
    asof_date = as_of or fl.today_ist()
    asof_str = asof_date.isoformat()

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
            if not isinstance(item, dict):
                dropped += 1
                continue
            sym = str(item.get("symbol") or item.get("SYMBOL") or "").strip().upper()
            if not SYM_RX.match(sym):
                dropped += 1
                continue
            raw_band = item.get("band") or item.get("applicableBand") or item.get("priceBand")
            band_pct, band_str = normalize_band(raw_band)
            series = str(item.get("series") or item.get("SERIES") or "EQ").strip().upper()
            lower = _to_float(item.get("lowerPriceBand") or item.get("lower_limit") or item.get("LOWER_LIMIT"))
            upper = _to_float(item.get("upperPriceBand") or item.get("upper_limit") or item.get("UPPER_LIMIT"))
            rows.append({
                "symbol": sym,
                "series": series,
                "band": band_pct,
                "band_str": band_str,
                "lower_limit": lower,
                "upper_limit": upper,
                "as_of": asof_str,
                "trade_date": asof_str,
                "source_url": source_url,
            })
    elif isinstance(payload, (str, io.StringIO)):
        reader = csv.reader(io.StringIO(payload) if isinstance(payload, str) else payload)
        lines = [r for r in reader if any(str(c).strip() for c in r)]
        if not lines:
            return [], 0
        header = [str(c).strip().upper() for c in lines[0]]
        sym_col = next((i for i, h in enumerate(header) if "SYMBOL" in h), None)
        band_col = next((i for i, h in enumerate(header) if "BAND" in h), None)
        series_col = next((i for i, h in enumerate(header) if "SERIES" in h), None)
        lower_col = next((i for i, h in enumerate(header) if "LOWER" in h), None)
        upper_col = next((i for i, h in enumerate(header) if "UPPER" in h), None)

        if sym_col is None:
            raise FeedFetchError(f"price bands CSV has no Symbol column: {header[:6]}", url=source_url)

        for line in lines[1:]:
            if len(line) <= sym_col:
                dropped += 1
                continue
            sym = str(line[sym_col]).strip().upper()
            if not SYM_RX.match(sym):
                dropped += 1
                continue
            raw_band = line[band_col] if (band_col is not None and band_col < len(line)) else None
            band_pct, band_str = normalize_band(raw_band)
            series = str(line[series_col]).strip().upper() if (series_col is not None and series_col < len(line)) else "EQ"
            lower = _to_float(line[lower_col]) if (lower_col is not None and lower_col < len(line)) else None
            upper = _to_float(line[upper_col]) if (upper_col is not None and upper_col < len(line)) else None
            rows.append({
                "symbol": sym,
                "series": series,
                "band": band_pct,
                "band_str": band_str,
                "lower_limit": lower,
                "upper_limit": upper,
                "as_of": asof_str,
                "trade_date": asof_str,
                "source_url": source_url,
            })
    else:
        raise FeedFetchError(f"unsupported payload type: {type(payload)}", url=source_url)

    return rows, dropped


def check_circuit_lock(
    sym: str,
    high: float,
    low: float,
    close: float,
    prev_close: float,
    band_pct: Optional[float] = None
) -> dict:
    """Evaluate whether price is locked at upper or lower circuit band limit."""
    if high <= 0 or low <= 0 or prev_close <= 0:
        return {"locked": False, "direction": None, "band": band_pct}

    # If explicit band is provided
    if band_pct is not None and band_pct > 0:
        up_limit = prev_close * (1.0 + band_pct / 100.0)
        dn_limit = prev_close * (1.0 - band_pct / 100.0)
        # Upper lock: high and close at upper band
        if high >= up_limit * 0.998 and close >= up_limit * 0.998:
            return {"locked": True, "direction": "UPPER", "band": band_pct, "limit": round(up_limit, 2)}
        # Lower lock: low and close at lower band (unsellable)
        if low <= dn_limit * 1.002 and close <= dn_limit * 1.002:
            return {"locked": True, "direction": "LOWER", "band": band_pct, "limit": round(dn_limit, 2), "unsellable": True}

    # Fallback to high == low check
    if high == low and close == high:
        direction = "UPPER" if close > prev_close else ("LOWER" if close < prev_close else "FLAT")
        return {"locked": True, "direction": direction, "band": band_pct, "unsellable": direction == "LOWER"}

    return {"locked": False, "direction": None, "band": band_pct}


def _to_float(v: Any) -> Optional[float]:
    if v is None:
        return None
    try:
        s = str(v).replace(",", "").strip()
        return float(s) if s else None
    except ValueError:
        return None


def run(
    as_of: Optional[dt.date] = None,
    client: Any = None,
    out_dir: Path = OUT_DIR,
    payload: Optional[Union[str, bytes, dict, list]] = None,
    dry_run: bool = False
) -> dict:
    """Fetch/parse price bands and update feed registry."""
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
            reason=f"failed fetching price bands: {err}",
            asof=asof_date.isoformat(),
            source_urls=[url],
            dry_run=dry_run
        )

    try:
        rows, dropped = parse_price_bands(payload, as_of=asof_date, source_url=url)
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

    if not rows:
        return fl.finish_feed(
            NAME,
            out_dir=out_dir,
            data_file=DATA_FILE,
            rows=[],
            status=fl.FAILED,
            reason="zero price band rows parsed",
            asof=asof_date.isoformat(),
            source_urls=[url],
            dry_run=dry_run
        )

    fl.stamp_pit(rows, key=lambda r: (r["symbol"], r["series"], r["trade_date"]),
                 prev_rows=fl.read_jsonl(Path(out_dir) / DATA_FILE))                # audit m2: published_at / first_seen_at
    return fl.finish_feed(
        NAME,
        out_dir=out_dir,
        data_file=DATA_FILE,
        rows=rows,
        status=fl.OK,
        asof=asof_date.isoformat(),
        source_urls=[url],
        extra={"dropped_rows": dropped, "valid_symbols": len(rows)},
        dry_run=dry_run
    )


def main(argv=None) -> int:
    """CLI (RB_OPS 1): python tools/feeds/<this file> [--dry-run] [--out-dir DIR]. Exit 0 = OK, 2 = PARTIAL, 1 = FAILED, 3 = BLOCKED.
    A run with no rows is FAILED (finish_feed fails closed), so the nightly can no longer report a silent no-op as success."""
    fl.configure_stdio()
    ap = fl.base_parser(__doc__.strip().splitlines()[0] if __doc__ else NAME)
    a = ap.parse_args(argv)
    meta = run(out_dir=Path(a.out_dir), dry_run=a.dry_run)
    fl.print_meta(meta)
    return fl.exit_code(meta)


if __name__ == "__main__":
    sys.exit(main())
