"""Intraday bars: CSV store, NSE session calendar, VWAP, opening range, hour windows.

Stdlib only. All clock times are IST. A bar's ts is its START in epoch seconds.
Layout written by collect.py: DATA_ROOT/<tf>/<SYMBOL>/<YYYY-MM>.csv, tf in 1m, 5m, 15m, 75m.

Session facts (design/research/catalogue_intraday_microstructure.md section 0, Likely):
- Cash continuous session 09:15-15:30.
- From 2026-08-03 F&O names trade continuously only to 15:15; the closing auction runs 15:15-15:35.
  Bars starting at or after 15:15 on those names are dropped by continuous().
  Whether Dhan candles include the auction print is Unverified.
"""
from __future__ import annotations

import csv
import importlib.util
import os
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATA_ROOT = REPO / "design" / "data" / "intraday"
IST = timezone(timedelta(hours=5, minutes=30))
CSV_FIELDS = ("ts", "open", "high", "low", "close", "volume")

# The one auction-close rule in the repo (build node RB_AUCTION_FIX). Loaded by path, not by name.
_spec = importlib.util.spec_from_file_location("satmaps_auction", REPO / "web" / "tools" / "auction.py")
auction = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(auction)


def hm(text: str) -> int:
    """'09:15' -> minutes since midnight IST."""
    h, m = text.split(":")
    return int(h) * 60 + int(m)


OPEN_M = hm("09:15")
CLOSE_M = hm("15:30")
FIRST5_END_M = hm("09:20")
LAST15_START_M = hm("15:15")
FINAL_HOUR_M = hm("14:30")
MIS_EXIT_M = hm("15:10")
CAS_CONT_END_M = hm("15:15")


class Bar:
    __slots__ = ("ts", "open", "high", "low", "close", "volume", "day", "minute")

    def __init__(self, ts, open, high, low, close, volume):
        when = datetime.fromtimestamp(int(ts), IST)
        self.ts = int(ts)
        self.open = float(open)
        self.high = float(high)
        self.low = float(low)
        self.close = float(close)
        self.volume = float(volume or 0)
        self.day = when.date()
        self.minute = when.hour * 60 + when.minute

    def __repr__(self):
        return f"Bar({self.day} {self.minute // 60:02d}:{self.minute % 60:02d} o={self.open} h={self.high} l={self.low} c={self.close} v={self.volume})"


def epoch(day: date, minute: int) -> int:
    """Epoch seconds of IST day + minute-of-day."""
    return int(datetime.combine(day, time(minute // 60, minute % 60), tzinfo=IST).timestamp())


# ---- storage -------------------------------------------------------------

def months(since: date, until: date):
    """(year, month) pairs from since's month through until's month."""
    y, m = since.year, since.month
    out = []
    while (y, m) <= (until.year, until.month):
        out.append((y, m))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def month_path(tf: str, symbol: str, year: int, month: int, root=DATA_ROOT) -> Path:
    return Path(root) / tf / symbol.upper() / f"{year:04d}-{month:02d}.csv"


def write_csv(path: Path, bars) -> None:
    """Atomic write: temp file, then os.replace, so an interrupted run never leaves a half file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(CSV_FIELDS)
        for b in bars:
            writer.writerow([b.ts, b.open, b.high, b.low, b.close, b.volume])
    os.replace(tmp, path)


def read_csv(path: Path):
    with open(path, newline="", encoding="utf-8") as fh:
        return [Bar(r["ts"], r["open"], r["high"], r["low"], r["close"], r["volume"]) for r in csv.DictReader(fh)]


def load(tf: str, symbol: str, since: date, until: date, root=DATA_ROOT):
    """All bars for symbol in [since, until] from the monthly files, sorted by ts, duplicates dropped."""
    seen = {}
    for y, m in months(since, until):
        path = month_path(tf, symbol, y, m, root)
        if path.exists():
            for b in read_csv(path):
                if since <= b.day <= until:
                    seen[b.ts] = b
    return [seen[k] for k in sorted(seen)]


# ---- session calendar ----------------------------------------------------

def auction_close(symbol: str, day: date) -> bool:
    return bool(auction.auction_close(symbol, day))


def continuous_end(symbol: str, day: date) -> int:
    return CAS_CONT_END_M if auction_close(symbol, day) else CLOSE_M


def session_bars(bars):
    return [b for b in bars if OPEN_M <= b.minute < CLOSE_M]


def by_day(bars):
    days = {}
    for b in bars:
        days.setdefault(b.day, []).append(b)
    for d in days:
        days[d].sort(key=lambda b: b.ts)
    return days


def continuous(symbol: str, day_bars):
    """Session bars that trade continuously: F&O names stop at 15:15 from 2026-08-03 (closing auction after)."""
    if not day_bars:
        return []
    end = continuous_end(symbol, day_bars[0].day)
    return [b for b in day_bars if OPEN_M <= b.minute < end]


def window(bars, start_m: int, end_m: int):
    return [b for b in bars if start_m <= b.minute < end_m]


def first_hour(bars):
    return window(bars, OPEN_M, OPEN_M + 60)


def last_hour(bars):
    """Raw 14:30-15:30. For F&O names after 2026-08-03 the 15:15+ part is the auction: use continuous() first."""
    return window(bars, FINAL_HOUR_M, CLOSE_M)


def final_hour_mis(bars):
    """14:30-15:10: the window a Dhan MIS position can actually use (auto square-off 15:10)."""
    return window(bars, FINAL_HOUR_M, MIS_EXIT_M)


def opening_range(day_bars, minutes: int):
    """(high, low) of bars starting in [09:15, 09:15 + minutes), or None when there are none."""
    sel = window(day_bars, OPEN_M, OPEN_M + minutes)
    if not sel:
        return None
    return max(b.high for b in sel), min(b.low for b in sel)


# ---- VWAP and resampling -------------------------------------------------

def vwap_series(day_bars, anchor_index: int = 0):
    """Cumulative VWAP from anchor_index using typical price (H+L+C)/3. None before the anchor or while volume is 0.
    Approximation: Dhan bars carry no per-trade data, so this is not the exchange VWAP (catalogue T4)."""
    out = [None] * len(day_bars)
    cum_pv = 0.0
    cum_v = 0.0
    for i in range(max(0, anchor_index), len(day_bars)):
        b = day_bars[i]
        cum_pv += (b.high + b.low + b.close) / 3.0 * b.volume
        cum_v += b.volume
        out[i] = cum_pv / cum_v if cum_v > 0 else None
    return out


def resample(bars, minutes: int):
    """Re-bucket session bars into `minutes`-wide bars anchored at 09:15 (75m gives 09:15, 10:30, 11:45, 13:00, 14:15)."""
    groups = {}
    for b in session_bars(bars):
        key = (b.day, (b.minute - OPEN_M) // minutes)
        groups.setdefault(key, []).append(b)
    out = []
    for (day, k) in sorted(groups):
        grp = sorted(groups[(day, k)], key=lambda b: b.ts)
        out.append(Bar(epoch(day, OPEN_M + k * minutes), grp[0].open, max(b.high for b in grp),
                       min(b.low for b in grp), grp[-1].close, sum(b.volume for b in grp)))
    return out
