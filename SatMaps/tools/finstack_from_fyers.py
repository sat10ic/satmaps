#!/usr/bin/env python3
"""Point FinStack at the SatMaps Fyers login, then pull the reference files.

SatMaps stores FYERS_CLIENT_ID and FYERS_TOKEN. FinStack expects FYERS_APP_ID
and FYERS_ACCESS_TOKEN, and if FYERS_CLIENT_ID is also set it prefixes the
token a second time. FyersModel prefixes client_id itself, so the second
prefix is rejected. This process maps the names and drops FYERS_CLIENT_ID
before FinStack imports.

The token is never printed and never written into the output files.

This Python has no venv module, so FinStack lives in data/finstack-py
(`pip install --target` that folder). The script adds that folder to
sys.path. Run:

  python tools/finstack_from_fyers.py pull
  python tools/finstack_from_fyers.py serve

`pull` writes market files and a per-symbol folder under data/finstack.
`serve` starts the local stdio MCP. Daily candles are not part of either path.
"""
from __future__ import annotations

import json
import os
import runpy
import sys
from pathlib import Path

ENV_PATH = Path("C:/Users/satta/Downloads/koreanguy/.env")
OUT = Path("C:/Users/satta/Downloads/koreanguy/data/finstack")
TARGET = Path("C:/Users/satta/Downloads/koreanguy/data/finstack-py")
WATCH = ["RELIANCE", "TCS", "HDFCBANK", "INFY", "SBIN", "ITC"]

if TARGET.exists():
    sys.path.insert(0, str(TARGET))


def load_env(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def map_fyers() -> None:
    load_env(ENV_PATH)
    app_id = os.environ.get("FYERS_CLIENT_ID", "")
    token = os.environ.get("FYERS_TOKEN", "")
    if app_id and not os.environ.get("FYERS_APP_ID"):
        os.environ["FYERS_APP_ID"] = app_id
    if token and not os.environ.get("FYERS_ACCESS_TOKEN"):
        os.environ["FYERS_ACCESS_TOKEN"] = token
    # FinStack does token = f"{FYERS_CLIENT_ID}:{FYERS_ACCESS_TOKEN}" and
    # FyersModel then stores "{FYERS_APP_ID}:{token}". One prefix is enough.
    os.environ.pop("FYERS_CLIENT_ID", None)


def scrub(text: str) -> str:
    token = os.environ.get("FYERS_ACCESS_TOKEN", "")
    app_id = os.environ.get("FYERS_APP_ID", "")
    if token:
        text = text.replace(token, "[redacted]")
    if app_id and token:
        text = text.replace(f"{app_id}:{token}", "[redacted]")
    return text


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, default=str, indent=2)
    path.write_text(scrub(raw), encoding="utf-8")


def call(label: str, fn, *args) -> object:
    try:
        result = fn(*args)
    except Exception as exc:
        result = {"error": True, "message": f"{type(exc).__name__}: {str(exc)[:240]}"}
    ok = isinstance(result, dict) and not result.get("error")
    print(f"{label}: {'ok' if ok else 'error'}")
    return result


def pull() -> int:
    map_fyers()
    from finstack.data.fundamentals import (
        get_balance_sheet,
        get_cash_flow,
        get_company_profile,
        get_dividend_history,
        get_income_statement,
        get_key_ratios,
    )
    from finstack.data.nse_advanced import (
        get_bulk_deals,
        get_circuit_breakers,
        get_corporate_actions,
        get_earnings_calendar,
        get_fii_dii_data,
        get_ipo_calendar,
        get_quarterly_results,
    )
    from finstack.data.promoter_watch import get_pledge_alert

    write_json(OUT / "fii_dii.json", call("fii_dii", get_fii_dii_data))
    write_json(OUT / "bulk_deals.json", call("bulk_deals", get_bulk_deals))
    write_json(OUT / "earnings_calendar.json", call("earnings_calendar", get_earnings_calendar, ""))
    write_json(OUT / "ipo_calendar.json", call("ipo_calendar", get_ipo_calendar))
    write_json(OUT / "circuits.json", call("circuits", get_circuit_breakers, "both"))

    per_symbol = [
        ("ratios", get_key_ratios),
        ("profile", get_company_profile),
        ("income", get_income_statement),
        ("balance", get_balance_sheet),
        ("cashflow", get_cash_flow),
        ("dividends", get_dividend_history),
        ("actions", get_corporate_actions),
        ("results", get_quarterly_results),
        ("pledge", get_pledge_alert),
    ]
    for symbol in WATCH:
        for name, fn in per_symbol:
            write_json(OUT / "symbols" / symbol / f"{name}.json", call(f"{symbol} {name}", fn, symbol))
    print(f"wrote {OUT}")
    return 0


def serve() -> None:
    map_fyers()
    runpy.run_module("finstack.server", run_name="__main__")


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "pull"
    if mode == "serve":
        serve()
        return 0
    if mode == "pull":
        return pull()
    print("usage: finstack_from_fyers.py pull|serve")
    return 2


if __name__ == "__main__":
    sys.exit(main())
