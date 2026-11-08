"""Daily bar reader, corporate-action adjustment and market data for the alpha research engine.

Chartforge is the primary daily store: one parquet per year, 2010-06 onward, including
delisted names.  Its prices are raw (PREV_CLOSE is the exchange's adjusted previous
close), so this module builds a backward-adjusted OHLC chain from PREV_CLOSE continuity.
Bhavcopy (web/tools/bhav_store.py) is used only to audit the raw bars.
"""
from __future__ import annotations

import json
import math
import os
import sys
from dataclasses import dataclass

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SAT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
REPO = os.path.dirname(SAT)
WEB_TOOLS = os.path.join(SAT, "web", "tools")
if WEB_TOOLS not in sys.path:
    sys.path.insert(0, WEB_TOOLS)

CHART = os.environ.get("ALPHA_CHARTFORGE_DAILY", os.path.join(REPO, "chartforge", "data", "daily"))
CACHE = os.path.join(SAT, "design", "data", "alpha_cache")
SERIES = ("EQ", "BE")
SERIES_RANK = {"EQ": 0, "BE": 1}
CA_MIN_MOVE = 1e-4
CA_MOVE_BAND = (0.40, 2.50)
CA_RATIO_BAND = (0.05, 20.0)
EPS = 1e-12


def daily_path(year: int) -> str:
    return os.path.join(CHART, f"daily-{year}.parquet")


def available_years() -> list[int]:
    out = []
    for name in os.listdir(CHART):
        if name.startswith("daily-") and name.endswith(".parquet"):
            try:
                out.append(int(name[6:-8]))
            except ValueError:
                pass
    return sorted(out)


def read_years(years) -> pd.DataFrame:
    frames = []
    for y in years:
        p = daily_path(int(y))
        if not os.path.exists(p):
            continue
        d = pd.read_parquet(p)
        d = d[d["series"].isin(SERIES)].copy()
        if d.empty:
            continue
        d["date"] = pd.to_datetime(d["date"]).dt.strftime("%Y-%m-%d")
        d["_rank"] = d["series"].map(SERIES_RANK).fillna(2).astype(int)
        d = d.sort_values(["symbol", "date", "_rank"]).drop_duplicates(["symbol", "date"], keep="first")
        frames.append(d.drop(columns=["_rank"]))
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True)
    for col in ("open", "high", "low", "close", "prev_close", "volume", "delivery_pct", "delivery_qty", "trades"):
        if col in df:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df["turnover_cr"] = df["volume"] * df["close"] / 1e7
    return df.sort_values(["symbol", "date"]).reset_index(drop=True)


def read_range(start: str, end: str) -> pd.DataFrame:
    y0, y1 = int(start[:4]), int(end[:4])
    df = read_years(range(y0, y1 + 1))
    if df.empty:
        return df
    return df[(df["date"] >= start) & (df["date"] <= end)].reset_index(drop=True)


def _adjust_symbol(g: pd.DataFrame) -> pd.DataFrame:
    g = g.reset_index(drop=True)
    n = len(g)
    fields = ("open", "high", "low", "close", "volume")
    adj = {k: g[k].to_numpy(dtype="float64").copy() for k in fields}
    prev = g["prev_close"].to_numpy(dtype="float64") if "prev_close" in g else np.full(n, np.nan)
    close = g["close"].to_numpy(dtype="float64")
    ca = np.zeros(n, dtype=bool)
    ca_ratio = np.full(n, np.nan)
    for t in range(1, n):
        c0, ct, pc = close[t - 1], close[t], prev[t]
        if not (np.isfinite(c0) and np.isfinite(ct) and np.isfinite(pc)) or c0 <= 0 or ct <= 0 or pc <= 0:
            continue
        r_close = ct / c0
        r_prev = pc / c0
        r = None
        if r_close <= 0.55 or r_close >= 1.80:
            r = r_close
        elif abs(r_prev - 1.0) >= CA_MIN_MOVE:
            move = ct / pc
            if CA_MOVE_BAND[0] <= move <= CA_MOVE_BAND[1] and CA_RATIO_BAND[0] <= r_prev <= CA_RATIO_BAND[1]:
                r = r_prev
        if r is None or abs(r - 1.0) < CA_MIN_MOVE:
            continue
        adj["open"][:t] *= r
        adj["high"][:t] *= r
        adj["low"][:t] *= r
        adj["close"][:t] *= r
        adj["volume"][:t] /= r
        ca[t] = True
        ca_ratio[t] = r
    out = pd.DataFrame({"adj_open": adj["open"], "adj_high": adj["high"], "adj_low": adj["low"],
                        "adj_close": adj["close"], "adj_volume": adj["volume"], "caEvent": ca, "caRatio": ca_ratio})
    return pd.concat([g, out], axis=1)


def adjust_frame(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    parts = [_adjust_symbol(g) for _, g in df.groupby("symbol", sort=False)]
    return pd.concat(parts, ignore_index=True).sort_values(["symbol", "date"]).reset_index(drop=True)


def load_frame(start: str | None = None, end: str | None = None, years=None) -> pd.DataFrame:
    if years is None:
        years = available_years()
    df = read_years(years)
    if start:
        df = df[df["date"] >= start]
    if end:
        df = df[df["date"] <= end]
    return adjust_frame(df.reset_index(drop=True))


def load_index_series() -> pd.Series:
    frames = []
    for name in os.listdir(CHART):
        if not (name.startswith("index-") and name.endswith(".parquet")):
            continue
        d = pd.read_parquet(os.path.join(CHART, name))
        if "symbol" not in d or "date" not in d or "close" not in d:
            continue
        d = d[d["symbol"].isin(["NIFTY500", "CNX500", "SPCNX500"])]
        if not d.empty:
            d["date"] = pd.to_datetime(d["date"]).dt.strftime("%Y-%m-%d")
            d["_rank"] = d["symbol"].map({"NIFTY500": 0, "CNX500": 1, "SPCNX500": 2})
            frames.append(d[["date", "close", "_rank"]])
    if not frames:
        return pd.Series(dtype="float64")
    d = pd.concat(frames, ignore_index=True).sort_values(["date", "_rank"]).drop_duplicates("date", keep="first")
    s = pd.Series(pd.to_numeric(d["close"], errors="coerce").to_numpy(), index=d["date"].to_numpy(), name="nifty500")
    return s[s > 0].sort_index()


def load_results_days() -> tuple[dict, set[int]]:
    p = os.path.join(SAT, "design", "data", "feeds", "results_backfill.jsonl")
    by: dict[str, set[str]] = {}
    years: set[int] = set()
    if not os.path.exists(p):
        return by, years
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            d, s = r.get("filing_day"), r.get("symbol")
            if not d or not s:
                continue
            d = str(d)[:10]
            by.setdefault(str(s), set()).add(d)
            try:
                years.add(int(d[:4]))
            except ValueError:
                pass
    return by, years


def load_sector_map() -> dict[str, str]:
    p = os.path.join(SAT, "web", "public", "data", "today_slice.json")
    if not os.path.exists(p):
        return {}
    try:
        with open(p, encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return {}
    out = {}
    for r in d.get("rows") or []:
        s, sec = r.get("s"), r.get("sector")
        if s and sec:
            out[str(s)] = str(sec)
    return out


def load_etf_symbols() -> set[str]:
    try:
        import cluster_radar as CR
        return set(CR.load_etfs())
    except Exception:
        return set()


def load_regimes(path: str | None = None) -> dict[str, str]:
    p = path or os.path.join(SAT, "design", "data", "market_state_history_asof.jsonl")
    out: dict[str, str] = {}
    if not os.path.exists(p):
        return out
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            d = str(r.get("asof") or r.get("session") or r.get("date") or "")[:10]
            st = r.get("router_state") or r.get("router") or r.get("state") or r.get("regime")
            if isinstance(st, dict):
                st = st.get("state") or st.get("label")
            if d and st:
                out[d] = str(st)
    return out


@dataclass
class MarketData:
    dates: list[str]
    day: dict[str, int]
    symbols: list[str]
    S: dict[str, dict[str, np.ndarray]]
    _ema: dict

    @classmethod
    def from_frame(cls, df: pd.DataFrame, dtype: str = "float64") -> "MarketData":
        dates = sorted(df["date"].unique().tolist())
        day = {d: i for i, d in enumerate(dates)}
        symbols = sorted(df["symbol"].unique().tolist())
        S = {}
        fields = ("open", "high", "low", "close", "volume", "prev_close", "turnover_cr",
                  "adj_open", "adj_high", "adj_low", "adj_close", "adj_volume",
                  "delivery_pct", "delivery_qty", "trades")
        for sym, g in df.groupby("symbol", sort=False):
            g = g.sort_values("date")
            idx = g["date"].map(day).to_numpy(dtype="int64")
            rec = {"i": idx, "series": g["series"].to_numpy(dtype=object)}
            for f in fields:
                rec[f] = g[f].to_numpy(dtype=dtype) if f in g else np.full(len(g), np.nan, dtype=dtype)
            S[str(sym)] = rec
        return cls(dates=dates, day=day, symbols=symbols, S=S, _ema={})

    def has(self, sym: str) -> bool:
        return sym in self.S

    def pos(self, sym: str, day_idx: int) -> int:
        rec = self.S.get(sym)
        if rec is None:
            return -1
        arr = rec["i"]
        k = int(np.searchsorted(arr, day_idx))
        return k if k < len(arr) and arr[k] == day_idx else -1

    def bar(self, sym: str, day_idx: int) -> dict | None:
        k = self.pos(sym, day_idx)
        if k < 0:
            return None
        rec = self.S[sym]
        out = {f: float(rec[f][k]) for f in ("open", "high", "low", "close", "volume",
                                              "adj_open", "adj_high", "adj_low", "adj_close", "adj_volume",
                                              "prev_close", "turnover_cr", "delivery_pct")}
        out["sma20"] = float(self.sma(sym, 20)[k])
        out["ema5"] = float(self.ema(sym, 5)[k])
        return out

    def sma(self, sym: str, span: int) -> np.ndarray:
        """Trailing adjusted prices only; share the bounded per-symbol MA cache."""
        key = (sym, "sma", span)
        if key not in self._ema:
            self._ema[key] = pd.Series(self.S[sym]["adj_close"], dtype="float64").rolling(span).mean().to_numpy()
        return self._ema[key]

    def ema(self, sym: str, span: int) -> np.ndarray:
        key = (sym, span)
        if key in self._ema:
            return self._ema[key]
        c = self.S[sym]["adj_close"]
        s = pd.Series(c, dtype="float64")
        e = s.ewm(span=span, adjust=False, min_periods=1).mean().to_numpy(dtype="float64")
        # preserve the old contract: a non-positive / missing bar never seeds the EMA
        bad = ~np.isfinite(c) | (c <= 0)
        if bad.any():
            e = e.copy()
            e[bad] = np.nan
            e = pd.Series(e).ffill().to_numpy(dtype="float64")
        self._ema[key] = e
        return e

    def ema_at(self, sym: str, day_idx: int, span: int) -> float | None:
        k = self.pos(sym, day_idx)
        if k < 0:
            return None
        v = self.ema(sym, span)[k]
        return float(v) if np.isfinite(v) else None

    def high_n(self, sym: str, day_idx: int, n: int) -> float | None:
        k = self.pos(sym, day_idx)
        if k < 0:
            return None
        lo = max(0, k - n + 1)
        x = self.S[sym]["adj_high"][lo:k + 1]
        x = x[np.isfinite(x) & (x > 0)]
        return float(x.max()) if len(x) else None

    def low_n(self, sym: str, day_idx: int, n: int) -> float | None:
        k = self.pos(sym, day_idx)
        if k < 0:
            return None
        lo = max(0, k - n + 1)
        x = self.S[sym]["adj_low"][lo:k + 1]
        x = x[np.isfinite(x) & (x > 0)]
        return float(x.min()) if len(x) else None

    def adr_pct(self, sym: str, day_idx: int, n: int = 20, min_bars: int | None = None) -> float | None:
        k = self.pos(sym, day_idx)
        if k < 0:
            return None
        c = self.S[sym]["adj_close"][k]
        if not (np.isfinite(c) and c > 0):
            return None
        lo = max(0, k - n)
        h = self.S[sym]["adj_high"][lo:k]
        l = self.S[sym]["adj_low"][lo:k]
        ok = np.isfinite(h) & np.isfinite(l) & (h >= l) & (l > 0)
        need = min_bars if min_bars is not None else max(1, int(math.ceil(n * 0.75)))
        if ok.sum() < need:
            return None
        return float(np.mean(h[ok] - l[ok]) / c * 100.0)

    def adv_cr(self, sym: str, day_idx: int, n: int = 20) -> float | None:
        k = self.pos(sym, day_idx)
        if k < 0:
            return None
        lo = max(0, k - n + 1)
        x = self.S[sym]["turnover_cr"][lo:k + 1]
        x = x[np.isfinite(x) & (x > 0)]
        return float(np.median(x)) if len(x) else None

    def next_bar(self, sym: str, day_idx: int, max_delay: int = 10) -> int | None:
        rec = self.S.get(sym)
        if rec is None:
            return None
        arr = rec["i"]
        k = int(np.searchsorted(arr, day_idx + 1))
        if k >= len(arr):
            return None
        if arr[k] - day_idx > max_delay:
            return None
        return int(arr[k])


def penalty_band(series: str) -> float:
    return 0.045 if str(series).upper() in ("BE", "BZ", "ST", "SM") else 0.095


def is_locked(md: MarketData, sym: str, day_idx: int, band: float | None = None) -> str | None:
    b = md.bar(sym, day_idx)
    if not b:
        return None
    o, h, l, c = b["adj_open"], b["adj_high"], b["adj_low"], b["adj_close"]
    k = md.pos(sym, day_idx)
    pc = float(md.S[sym]["adj_close"][k - 1]) if k > 0 else np.nan
    if not (np.isfinite(o) and np.isfinite(h) and np.isfinite(l) and np.isfinite(c) and np.isfinite(pc) and pc > 0):
        return None
    if not (h == l == o):
        return None
    if band is None:
        band = penalty_band(str(md.S[sym]["series"][md.pos(sym, day_idx)]))
    move = c / pc - 1.0
    if abs(move) >= band * 0.9:
        return "upper" if move > 0 else "lower"
    return None
