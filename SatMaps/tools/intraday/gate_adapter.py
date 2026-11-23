"""Data entry for the intraday gate: the spec's IntradayFeedAdapter protocol and a CSV replay adapter.

Stdlib only. Every bar, VWAP, session and closing-auction decision comes from bars.py (no second VWAP).
The replay adapter reads the collector's storage: DATA_ROOT/<tf>/<SYMBOL>/<YYYY-MM>.csv, ts = bar START in
epoch seconds, OHLCV. A bar is identified here by its END time (start + 5 minutes), as in the spec.

Live broker adapter: NOT here. A Dhan adapter is Phase 2 work on the owner's machine (he logs in himself;
no token is read, handled or printed by this code). See tools/intraday/GATE_README.md.
"""
from __future__ import annotations

import bisect
import csv
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Protocol

from intraday import bars as B
from intraday import gate_config as G

BAR = timedelta(minutes=G.BAR_MINUTES)


@dataclass(frozen=True)
class Bar5m:
    symbol: str
    bar_end_ist: datetime          # e.g. 2026-11-24 09:35:00+05:30
    open: float
    high: float
    low: float
    close: float
    volume: float
    cum_volume: float
    vwap: Optional[float]          # session VWAP reset at 09:15 (bars.vwap_series); None until volume prints
    missing: bool = False          # True: carried forward by the missing-bar rule, no trade printed
    upper_circuit: Optional[float] = None
    lower_circuit: Optional[float] = None


class IntradayFeedAdapter(Protocol):
    def get_closed_bars(self, symbols: List[str], bar_end_ist: datetime) -> Dict[str, Bar5m]:
        """Return only fully closed 5m bars ending at bar_end_ist."""
        ...

    def get_benchmark_return(self, bar_end_ist: datetime) -> Optional[float]:
        """Intraday change from prev_close for Nifty 50 (or the equal-weight proxy); None when unknown."""
        ...

    def get_universe_vwap_breadth(self, bar_end_ist: datetime) -> Optional[float]:
        """Share [0, 1] of the breadth set trading above session VWAP; None when unknown."""
        ...


# ---- clock helpers ----------------------------------------------------------

def at(day: date, hhmm: str) -> datetime:
    """IST datetime of day at HH:MM."""
    return datetime.fromtimestamp(B.epoch(day, B.hm(hhmm)), B.IST)


def label(dt: datetime) -> str:
    return f"{dt.hour:02d}:{dt.minute:02d}"


def slot_ends(day: date, first: str = "09:20", last: str = G.SESSION_END) -> List[datetime]:
    """Every 5-minute bar END from first to last inclusive."""
    out, t, stop = [], at(day, first), at(day, last)
    while t <= stop:
        out.append(t)
        t += BAR
    return out


def is_closed(bar_end: datetime, now: datetime) -> bool:
    """A bar may be read only at bar_end + POLL_DELAY_SECONDS or later."""
    return now >= bar_end + timedelta(seconds=G.POLL_DELAY_SECONDS)


def to_bar5m(symbol: str, day_bars, bands: Optional[dict] = None) -> List[Bar5m]:
    """bars.Bar list for one session (already cut by bars.continuous) -> Bar5m list with cumulative volume and VWAP."""
    vw = B.vwap_series(day_bars)
    out, cum = [], 0.0
    for b, v in zip(day_bars, vw):
        cum += b.volume
        up, lo = (bands or {}).get(b.ts, (None, None))
        end = datetime.fromtimestamp(b.ts, B.IST) + BAR
        out.append(Bar5m(symbol, end, b.open, b.high, b.low, b.close, b.volume, cum, v, False, up, lo))
    return out


def read_bands(tf: str, symbol: str, day: date, root=B.DATA_ROOT) -> dict:
    """{ts: (upper, lower)} when the month CSV carries optional upper_circuit / lower_circuit columns, else {}.
    The collector does not write them today; a band file written later by the owner is picked up without code changes."""
    path = B.month_path(tf, symbol, day.year, day.month, root)
    if not path.exists():
        return {}
    out = {}
    with open(path, newline="", encoding="utf-8") as fh:
        rd = csv.DictReader(fh)
        if not rd.fieldnames or "upper_circuit" not in rd.fieldnames:
            return {}
        for r in rd:
            try:
                up = float(r["upper_circuit"]) if r.get("upper_circuit") else None
                lo = float(r["lower_circuit"]) if r.get("lower_circuit") else None
            except ValueError:
                up, lo = None, None
            out[int(r["ts"])] = (up, lo)
    return out


def daily_from_bars(symbol: str, bars) -> list:
    """Daily records from collected minute bars (continuous session only):
    {day, open, high, low, close, volume, turnover_rs, last_end}. close = last continuous bar's close, which is
    not the exchange close (last-30-minute VWAP before 2026-08-03; auction print for F&O names after)."""
    out = []
    for day, db in sorted(B.by_day(B.session_bars(bars)).items()):
        cb = B.continuous(symbol, db)
        if not cb:
            continue
        vol = sum(b.volume for b in cb)
        tv = sum((b.high + b.low + b.close) / 3.0 * b.volume for b in cb)
        out.append({"day": day, "open": cb[0].open, "high": max(b.high for b in cb), "low": min(b.low for b in cb),
                    "close": cb[-1].close, "volume": vol, "turnover_rs": tv})
    return out


# ---- CSV replay adapter ------------------------------------------------------

class CsvReplayAdapter:
    """Serves one session from the collector's CSVs, one closed bar at a time.

    No look-ahead: every read is keyed by the requested bar END and looks only at bars ending at or before it.
    `cutoff_end` hides every bar after it (used by the replay's look-ahead self-check). `preloaded` = {symbol: bars.load
    output} lets a multi-day replay read each month file once."""

    def __init__(self, day: date, symbols, prev_close: dict, breadth_symbols=(), bench_symbol: str = "NIFTY",
                 bench_prev_close: Optional[float] = None, root=B.DATA_ROOT, tf: str = "5m",
                 cutoff_end: Optional[datetime] = None, preloaded: Optional[dict] = None):
        self.day = day
        self.prev_close = dict(prev_close)
        self.breadth_symbols = list(breadth_symbols)
        self.bench_symbol = bench_symbol
        self.bench_prev_close = bench_prev_close
        self.cutoff_end = cutoff_end
        self.bench_basis = None
        self.requests: List[datetime] = []
        self._series: Dict[str, List[Bar5m]] = {}
        self._ends: Dict[str, List[datetime]] = {}
        want = set(symbols) | set(self.breadth_symbols) | ({bench_symbol} if bench_symbol else set())
        for sym in sorted(want):
            if preloaded is not None and sym in preloaded:
                raw = [b for b in preloaded[sym] if b.day == day]   # same bars.load output, read once by the caller
            else:
                raw = B.load(tf, sym, day, day, root)
            cb = B.continuous(sym, B.session_bars(raw))
            seq = to_bar5m(sym, cb, read_bands(tf, sym, day, root))
            if cutoff_end is not None:
                seq = [b for b in seq if b.bar_end_ist <= cutoff_end]
            self._series[sym] = seq
            self._ends[sym] = [b.bar_end_ist for b in seq]

    def _guard(self, bar_end: datetime) -> None:
        if self.cutoff_end is not None and bar_end > self.cutoff_end:
            raise LookupError(f"bar ending {bar_end} is after the replay cutoff {self.cutoff_end}")
        self.requests.append(bar_end)

    def _exact(self, sym: str, bar_end: datetime) -> Optional[Bar5m]:
        ends = self._ends.get(sym, [])
        i = bisect.bisect_left(ends, bar_end)
        return self._series[sym][i] if i < len(ends) and ends[i] == bar_end else None

    def _last_upto(self, sym: str, bar_end: datetime) -> Optional[Bar5m]:
        ends = self._ends.get(sym, [])
        i = bisect.bisect_right(ends, bar_end)
        return self._series[sym][i - 1] if i else None

    def get_closed_bars(self, symbols, bar_end_ist):
        self._guard(bar_end_ist)
        out = {}
        for s in symbols:
            b = self._exact(s, bar_end_ist)
            if b is not None:
                out[s] = b
        return out

    def get_benchmark_return(self, bar_end_ist):
        self._guard(bar_end_ist)
        if self.bench_symbol and self.bench_prev_close:
            b = self._last_upto(self.bench_symbol, bar_end_ist)
            if b is not None:
                self.bench_basis = self.bench_symbol
                return b.close / self.bench_prev_close - 1.0
        rets = []
        for s in self.breadth_symbols:
            b, pc = self._last_upto(s, bar_end_ist), self.prev_close.get(s)
            if b is not None and pc:
                rets.append(b.close / pc - 1.0)
        if not rets:
            self.bench_basis = None
            return None
        self.bench_basis = "equal_weight_breadth_set"
        return sum(rets) / len(rets)

    def get_universe_vwap_breadth(self, bar_end_ist):
        self._guard(bar_end_ist)
        if not self.breadth_symbols:
            return None
        n_above = n_seen = 0
        for s in self.breadth_symbols:
            b = self._last_upto(s, bar_end_ist)
            if b is None or b.vwap is None:
                continue
            n_seen += 1
            n_above += b.close > b.vwap
        if n_seen < G.BREADTH_MIN_COVERAGE * len(self.breadth_symbols):
            return None
        return n_above / n_seen
