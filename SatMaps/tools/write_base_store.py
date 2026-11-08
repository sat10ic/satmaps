"""G45: Own base-history store — one consistent base definition from bhavcopy.

Writes history/bases/<session>.parquet with one row per detected base:
  symbol, base_start, base_end, pivot, base_low, depth_pct, depth_adr,
  weeks, status (open/broken/failed), above50_at_start, above200_at_start

Base definition (single rule, replacing the current mix of 10d-high / 5d-low):
  A base is a consolidation of >= 10 sessions where:
  - Price is above the 50-session EMA when the base starts (trend context)
  - The range (highest high to lowest low) is <= 35% of the base high
  - The pivot is the highest HIGH in the consolidation window
  - Breakout = a close above the pivot AFTER the window ends
  - Failure = a close below the base low
  - Status is evaluated as of the CURRENT session (no lookahead)

  v2 (G48) fixes two v1 defects:
  - Column shift: v1 read b[1..5] as high/low/close/vol/turn but the SELECT
    order is open/high/low/close/vol/turn, so v1 pivots came from OPENS and
    base_lows from HIGHS. All v1 store numbers derived from it are invalid.
  - Window-always-includes-today made status 'broken' (close > pivot)
    unreachable. v2 emits up to two rows per symbol: the current base
    (open/failed, window ends today) and the most recent still-running
    breakout (broken, window ends before the breakout, breakout_session set).

Run: .venv-orderflow/Scripts/python.exe SatMaps/tools/write_base_store.py [--session YYYY-MM-DD]
"""
import argparse
import math
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BHAV = REPO / "data" / "bhavcopy"
OUT_ROOT = REPO / "SatMaps" / "history" / "bases"

import duckdb
import numpy as np
import pandas as pd


def load_all_prices(session_filter=None):
    con = duckdb.connect()
    glob = BHAV.as_posix().replace("'", "''") + "/*.csv"
    where = ""
    if session_filter:
        where = f" AND STRPTIME(TRIM(DATE1), '%d-%b-%Y') <= DATE '{session_filter}'"
    # SELECT DISTINCT: identical (symbol, session) rows appear when the same
    # daily file landed twice in the corpus (observed: ACE 2026-09-11 x2)
    con.execute(f"""
        CREATE OR REPLACE TABLE px AS
        SELECT DISTINCT
            UPPER(TRIM(SYMBOL)) AS symbol,
            STRPTIME(TRIM(DATE1), '%d-%b-%Y') AS dt,
            CAST(OPEN_PRICE AS DOUBLE) AS open,
            CAST(HIGH_PRICE AS DOUBLE) AS high,
            CAST(LOW_PRICE AS DOUBLE) AS low,
            CAST(CLOSE_PRICE AS DOUBLE) AS close,
            CAST(PREV_CLOSE AS DOUBLE) AS prev_close,
            CAST(TTL_TRD_QNTY AS DOUBLE) AS vol,
            CAST(TURNOVER_LACS AS DOUBLE) AS turn
        FROM read_csv_auto('{glob}', all_varchar=true, union_by_name=true)
        WHERE STRPTIME(TRIM(DATE1), '%d-%b-%Y') IS NOT NULL
          AND UPPER(TRIM(SERIES)) IN ('EQ', 'BE', 'BZ'){where}
    """)
    return con


def _valid_window(bars, closes, start_idx, end_idx, min_ctx=50):
    """G48 v2: shared consolidation-window test over bars[start_idx:end_idx].
    Returns base dict or None. Same rule as v1: >=10 sessions, <=35% depth,
    >=2 weeks, within 5% of the listing EMA at base start.
    G61: min_ctx is the minimum sessions of history required before the trend
    check applies — 50 for established listings, dynamically lower for young
    ones (see detect_bases). The EMA itself is unchanged: full seeded EMA."""
    window = bars[start_idx:end_idx]
    if len(window) < 10:
        return None
    # column positions follow the SELECT: dt(0) open(1) high(2) low(3)
    # close(4) vol(5) turn(6) — the v1 arrays were shifted by one
    wh = [w[2] for w in window]
    wl = [w[3] for w in window]
    hi = max(wh)
    lo = min(wl)
    if lo <= 0 or hi <= 0 or hi <= lo:
        return None
    depth_pct = round((hi - lo) / hi * 100.0, 2)
    if depth_pct > 35.0:
        return None
    weeks = round(len(window) / 5.0, 1)
    if weeks < 2.0:
        return None
    sub = closes[:start_idx + 1]
    if len(sub) < min_ctx:
        return None
    e50 = sub[0]
    kf = 2.0 / 51.0
    for c in sub:
        e50 = c * kf + e50 * (1.0 - kf)
    if sub[-1] < e50 * 0.95:
        return None
    return {"hi": hi, "lo": lo, "depth_pct": depth_pct, "weeks": weeks}


def detect_bases(con, session_day, lookback=253):
    """Detect bases for every symbol as of session_day. Returns list of dicts.

    G48 v2 semantics (fixes the v1 bug where the window always included today's
    bar, making pivot >= today's high >= today's close, so status 'broken'
    — close > pivot — could never fire and no breakout was ever recorded):
      - current base: consolidation window ending at today; status open/failed
        (close can never exceed this window's own high, by construction)
      - prior broken base: most recent consolidation window ending BEFORE
        today whose first post-window close is above its pivot, with no
        later close below its base low (still running) and a breakout within
        the last 60 sessions. Carries breakout_session. This is what the
        lifecycle stages (breaking/running/played) derive from, and what
        lets a name form a new base while an older breakout still runs.
    """
    # get the last N session dates up to session_day
    sessions = con.execute(
        "SELECT DISTINCT dt FROM px WHERE dt <= ? ORDER BY dt", [session_day]
    ).fetchall()
    all_dates = [r[0] for r in sessions]
    if len(all_dates) < 30:
        return []

    bases = []
    for sym_row in con.execute("SELECT DISTINCT symbol FROM px ORDER BY symbol").fetchall():
        sym = sym_row[0]
        bars = con.execute(
            "SELECT dt, open, high, low, close, vol, turn FROM px "
            "WHERE symbol = ? AND dt <= ? ORDER BY dt",
            [sym, session_day]
        ).fetchall()
        if len(bars) < 30:
            continue

        dates = [b[0] for b in bars]
        opens = [b[1] for b in bars]
        highs = [b[2] for b in bars]
        lows = [b[3] for b in bars]
        closes = [b[4] for b in bars]
        vols = [b[5] for b in bars]
        turns = [b[6] for b in bars]
        n = len(closes)

        # 50-session EMA (trend context for base start)
        ema50 = closes[0]
        k50 = 2.0 / 51.0
        for c in closes:
            ema50 = c * k50 + ema50 * (1.0 - k50)

        # G61: dynamic context gate for young listings. Established names keep
        # the 50-session minimum; a symbol with fewer sessions may form a base
        # once it has max(10, 40% of its life) sessions of context. The EMA
        # definition itself never changes — only the data gate scales.
        young = n < 50
        min_ctx = 50 if n >= 50 else max(10, (n * 40) // 100)

        # --- current base: longest valid window ending at today (as v1) ---
        best_base = None
        for start_off in range(10, min(120, n - 5), 5):
            start_idx = n - start_off
            if start_idx < min_ctx:
                break
            v = _valid_window(bars, closes, start_idx, n, min_ctx=min_ctx)
            if v:
                best_base = {
                    "base_start": dates[start_idx].isoformat() if hasattr(dates[start_idx], "isoformat") else str(dates[start_idx]),
                    "base_end": dates[-1].isoformat() if hasattr(dates[-1], "isoformat") else str(dates[-1]),
                    "pivot": round(v["hi"], 2),
                    "base_low": round(v["lo"], 2),
                    "depth_pct": v["depth_pct"],
                    "weeks": v["weeks"],
                    "sessions": n - start_idx,
                    "breakout_session": None,
                }
                break  # take the longest valid base

        # --- prior broken base (running breakout), most recent first ---
        broken = None
        # window must end at least 1 session before today; breakout within 60 sessions
        min_end = max(30, n - 1 - 60)
        for end_idx in range(n - 1, min_end - 1, -1):
            found = False
            for start_off in range(10, min(120, end_idx - 5), 5):
                start_idx = end_idx - start_off
                if start_idx < min_ctx:
                    break
                v = _valid_window(bars, closes, start_idx, end_idx, min_ctx=min_ctx)
                if not v:
                    continue
                # first post-window close above the pivot
                k = None
                for j in range(end_idx, n):
                    if closes[j] > v["hi"]:
                        k = j
                        break
                if k is None:
                    continue  # window never broke out — try a longer one
                # still running: no close below the base low since breakout
                if any(c < v["lo"] for c in closes[k:]):
                    continue
                broken = {
                    "base_start": dates[start_idx].isoformat() if hasattr(dates[start_idx], "isoformat") else str(dates[start_idx]),
                    "base_end": dates[end_idx - 1].isoformat() if hasattr(dates[end_idx - 1], "isoformat") else str(dates[end_idx - 1]),
                    "pivot": round(v["hi"], 2),
                    "base_low": round(v["lo"], 2),
                    "depth_pct": v["depth_pct"],
                    "weeks": v["weeks"],
                    "sessions": end_idx - start_idx,
                    "breakout_session": dates[k].isoformat() if hasattr(dates[k], "isoformat") else str(dates[k]),
                }
                found = True
                break
            if found:
                break

        # ADR20 (for depth_adr) and last close, used by _row below
        last20_highs = highs[-21:-1] if len(highs) >= 21 else highs[-len(highs):]
        last20_lows = lows[-21:-1] if len(lows) >= 21 else lows[-len(lows):]
        trs = [max(h - l, abs(h - pc), abs(l - pc)) for h, l, pc in zip(
            last20_highs[-20:], last20_lows[-20:],
            closes[-21:-1] if len(closes) >= 21 else closes[:-1])]
        adr20 = (sum(trs) / len(trs)) if trs else 0
        last_close = closes[-1]

        # above DMA flags at base start
        last20_closes = closes[-20:]
        sma20 = sum(last20_closes) / len(last20_closes) if last20_closes else 0
        sma50 = sum(closes[-50:]) / min(50, len(closes)) if len(closes) >= 50 else 0
        above50 = last_close > sma50 if sma50 > 0 else None
        above200 = last_close > (sum(closes[-200:]) / min(200, len(closes))) if len(closes) >= 200 else None

        def _row(b, status):
            base_high_val = b["pivot"]
            d_adr = round((base_high_val - b["base_low"]) / adr20, 2) if adr20 > 0 else None
            return {
                "symbol": sym,
                "base_start": b["base_start"],
                "base_end": b["base_end"],
                "pivot": b["pivot"],
                "base_low": b["base_low"],
                "depth_pct": b["depth_pct"],
                "depth_adr": d_adr,
                "weeks": b["weeks"],
                "status": status,
                "breakout_session": b.get("breakout_session"),
                "young": young,
                "above50_at_start": above50,
                "above200_at_start": above200,
            }

        # current base: pivot = this window's own high, so close > pivot is
        # impossible here — the honest statuses are open (inside) / failed (below)
        if best_base:
            bases.append(_row(best_base, "failed" if last_close < best_base["base_low"] else "open"))
        # prior running breakout, if any — order matters: current-base row last
        # (the builder's single-value dict collapse keeps the current base)
        if broken:
            bases.append(_row(broken, "broken"))

    return bases


def main():
    import argparse
    ap = argparse.ArgumentParser(description="G45: write base-history store")
    ap.add_argument("--session", default=None, help="Session date (YYYY-MM-DD). Default: latest.")
    args = ap.parse_args()

    con = load_all_prices()
    all_sessions = [r[0] for r in con.execute("SELECT DISTINCT dt FROM px ORDER BY dt").fetchall()]
    if not all_sessions:
        print("[base-store] no data")
        return 1

    session_day = args.session or all_sessions[-1]
    if isinstance(session_day, str):
        session_day = datetime.strptime(session_day, "%Y-%m-%d").date()

    print(f"[base-store] detecting bases as of {session_day}")
    bases = detect_bases(con, session_day)

    OUT_ROOT = REPO / "SatMaps" / "history" / "bases"
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    out_path = OUT_ROOT / f"{session_day}.parquet"
    df = pd.DataFrame(bases)
    df.to_parquet(out_path, index=False)

    status_counts = df["status"].value_counts().to_dict() if len(df) else {}
    print(f"[base-store] wrote {len(df)} bases -> {out_path}")
    print(f"[base-store] status: {status_counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
