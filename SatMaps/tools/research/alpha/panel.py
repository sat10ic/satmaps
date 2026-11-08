"""As-of feature panel, one row per (symbol, session), built only from bars <= session."""
from __future__ import annotations

import json
import math
import os
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from . import data as D
from snipe_ledger import liquidity_tier_cr

PANEL_COLUMNS = [
    "session", "symbol", "series", "year", "price", "turnover20MedCr", "tier", "adr20Pct", "adr10Pct", "adr50Pct",
    "adrContraction", "ret1mPct", "ret3mPct", "ret6mPct", "ret12mPct", "rs1mPct", "rs3mPct", "rs6mPct", "rs12mPct",
    "rsLine", "rsLineNewHigh52w", "r2_50", "r2_100", "er20", "er50", "pctAboveEma10_50", "pctAboveEma21_50",
    "maxDd50Pct", "weeklyRange3Pct", "dailyRange5Pct", "dailyRange10Pct", "nr7", "inside5", "distHigh20Adr",
    "distHigh50Adr", "high20", "high50", "low5", "low10", "baseDepth65Pct", "baseDuration65", "tt1", "tt2", "tt3",
    "tt4", "tt5", "tt6", "tt7", "tt8", "trendTemplateCount", "volRatio50", "vdu5_50", "upDownVol50", "gapPct",
    "dayVolMultiple", "closePosRange", "resultsDay", "resultsCoverage", "listingDate", "ageSessions", "listingOpen",
    "listingHigh", "listingLow", "listingClose", "baseDepthSinceListingPct", "sessionsSinceListingHigh", "deliveryPct",
    "deliveryZ50",
]

_MONTHS = {21: "1m", 63: "3m", 126: "6m", 252: "12m"}


def _roll(s: pd.Series, n: int, minp: int, how: str = "mean") -> pd.Series:
    r = s.rolling(n, min_periods=minp)
    return getattr(r, how)()


def _special_mask(dates) -> np.ndarray:
    """Shared volume mask from the special-session calendar (web/tools/special_sessions.py, the only reader)."""
    import sys
    tools = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "web", "tools"))
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import special_sessions as SS
    return np.asarray(SS.volume_excluded(list(dates)), dtype=bool)


def _vol_roll(s: pd.Series, special: np.ndarray, n: int, minp: int, how: str = "mean", ffill: bool = False) -> pd.Series:
    """Rolling stat over the NON-special rows only, i.e. as if the special-session rows were absent.
    Special rows get NaN; ffill=True gives them the last normal-session value instead (used for turnover20MedCr so tiers hold)."""
    keep = ~special
    r = getattr(s[keep].rolling(n, min_periods=minp), how)()
    out = pd.Series(np.nan, index=s.index, dtype="float64")
    out.loc[keep] = r.to_numpy()
    return out.ffill() if ffill else out


def _r2(c: pd.Series, n: int) -> pd.Series:
    y = np.log(c.where(c > 0))
    pos = np.arange(len(c), dtype="float64")
    sy = y.rolling(n, min_periods=n).sum()
    syy = (y * y).rolling(n, min_periods=n).sum()
    sxy_g = (y * pos).rolling(n, min_periods=n).sum()
    start = pos - n + 1
    sxy = sxy_g - start * sy
    sx = n * (n - 1) / 2.0
    sxx = n * (n - 1) * (2 * n - 1) / 6.0
    cov = sxy - sx * sy / n
    varx = sxx - sx * sx / n
    vary = syy - sy * sy / n
    out = (cov * cov) / (varx * vary.replace(0, np.nan))
    return out.clip(lower=0.0, upper=1.0)


def _symbol_features(g: pd.DataFrame) -> pd.DataFrame:
    g = g.sort_values("date").reset_index(drop=True)
    n = len(g)
    c = pd.Series(g["adj_close"].to_numpy(dtype="float64"))
    h = pd.Series(g["adj_high"].to_numpy(dtype="float64"))
    l = pd.Series(g["adj_low"].to_numpy(dtype="float64"))
    o = pd.Series(g["adj_open"].to_numpy(dtype="float64"))
    v = pd.Series(g["adj_volume"].to_numpy(dtype="float64"))
    raw_c = pd.Series(g["close"].to_numpy(dtype="float64"))
    price_scale = raw_c / c.replace(0, np.nan)
    turn = pd.Series(g["turnover_cr"].to_numpy(dtype="float64"))
    dp = pd.Series(g["delivery_pct"].to_numpy(dtype="float64"))

    tr = h - l
    adr20 = _roll(tr.shift(1), 20, 15) / c * 100.0
    adr10 = _roll(tr.shift(1), 10, 7) / c * 100.0
    adr50 = _roll(tr.shift(1), 50, 35) / c * 100.0

    rets = {}
    for k, tag in _MONTHS.items():
        rets[f"ret{tag}Pct"] = (c / c.shift(k) - 1.0) * 100.0

    r2_50 = _r2(c, 50)
    r2_100 = _r2(c, 100)
    path20 = c.diff().abs().rolling(20, min_periods=20).sum()
    path50 = c.diff().abs().rolling(50, min_periods=50).sum()
    er20 = (c - c.shift(20)).abs() / path20.replace(0, np.nan)
    er50 = (c - c.shift(50)).abs() / path50.replace(0, np.nan)

    ema10 = c.ewm(span=10, adjust=False, min_periods=10).mean()
    ema21 = c.ewm(span=21, adjust=False, min_periods=21).mean()
    above10 = (c > ema10).astype("float64").where(ema10.notna())
    above21 = (c > ema21).astype("float64").where(ema21.notna())
    pct_above10 = _roll(above10, 50, 40) * 100.0
    pct_above21 = _roll(above21, 50, 40) * 100.0

    runmax = c.rolling(50, min_periods=40).max()
    maxdd = (-(c / runmax - 1.0).rolling(50, min_periods=40).min()) * 100.0

    wk = g["_week"] if "_week" in g else pd.to_datetime(g["date"]).dt.to_period("W")
    weekly = c.groupby(wk).last()
    wvals = weekly.to_numpy(dtype="float64")
    wr = np.full(len(wvals), np.nan)
    if len(wvals) >= 4:
        windows = np.lib.stride_tricks.sliding_window_view(wvals, 3)[:-1]
        den = wvals[2:-1]
        wr[3:] = (windows.max(axis=1) - windows.min(axis=1)) / np.where(den > 0, den, np.nan) * 100.0
    weekly_range = wk.map(pd.Series(wr, index=weekly.index))

    rng = h - l
    nr7 = rng < rng.shift(1).rolling(6, min_periods=6).min()
    inside = (h < h.shift(1)) & (l > l.shift(1))
    inside5 = inside.astype("float64").rolling(5, min_periods=1).sum()

    high20 = h.rolling(20, min_periods=20).max()
    high50 = h.rolling(50, min_periods=50).max()
    low5 = l.rolling(5, min_periods=5).min()
    low10 = l.rolling(10, min_periods=10).min()
    adr_rupee = adr20 / 100.0 * c
    dist20 = (high20 - c) / adr_rupee.replace(0, np.nan)
    dist50 = (high50 - c) / adr_rupee.replace(0, np.nan)

    arr = h.to_numpy(dtype="float64")
    base_dur = pd.Series(np.nan, index=h.index, dtype="float64")
    if n >= 65:
        filled = np.where(np.isfinite(arr), arr, -np.inf)
        windows = np.lib.stride_tricks.sliding_window_view(filled, 65)
        pos = windows.argmax(axis=1)
        base_dur.iloc[64:] = (64 - pos).astype("float64")
    high65 = h.rolling(65, min_periods=40).max()
    base_depth65 = (high65 - c) / high65 * 100.0
    base_dur = base_dur.where(high65.notna())

    sma50 = c.rolling(50, min_periods=50).mean()
    sma150 = c.rolling(150, min_periods=150).mean()
    sma200 = c.rolling(200, min_periods=200).mean()
    low252 = l.rolling(252, min_periods=200).min()
    high252 = h.rolling(252, min_periods=200).max()
    tt1 = (c > sma150) & (c > sma200)
    tt2 = sma150 > sma200
    tt3 = sma200 > sma200.shift(21)
    tt4 = (sma50 > sma150) & (sma50 > sma200)
    tt5 = c > sma50
    tt6 = c >= low252 * 1.30
    tt7 = c >= high252 * 0.75

    # Special-session rows (Muhurat etc.) are skipped by every volume/delivery/turnover window (see _vol_roll);
    # price-based windows below keep the row.
    special = _special_mask(g["date"].tolist())
    v50 = _vol_roll(v, special, 50, 40, "mean")
    vol_ratio = v / v50
    vdu5 = _vol_roll(v, special, 5, 5, "mean") / v50
    up = c > c.shift(1)
    upv = _vol_roll(v * up, special, 50, 40, "sum")
    dnv = _vol_roll(v * (~up), special, 50, 40, "sum")
    updown = upv / dnv.replace(0, np.nan)

    gap = (o / c.shift(1) - 1.0) * 100.0
    close_pos = (c - l) / (h - l).replace(0, np.nan)

    dpv = dp.where(dp > 0)
    dm = _vol_roll(dpv, special, 50, 20, "mean")
    ds = _vol_roll(dpv, special, 50, 20, "std")
    dz = (dpv - dm) / ds.replace(0, np.nan)

    cummax = np.maximum.accumulate(np.where(np.isfinite(arr), arr, -np.inf))
    lst_depth = (cummax - c.to_numpy()) / np.where(np.isfinite(cummax), cummax, np.nan) * 100.0
    peak_ix = pd.Series(np.where(arr == cummax, np.arange(n), np.nan)).ffill()
    lst_dur = np.arange(n) - peak_ix.to_numpy()

    listing = {
        "listingDate": g["date"].iloc[0],
        "ageSessions": np.arange(n, dtype="float64"),
        "listingOpen": float(g["open"].iloc[0]) if np.isfinite(g["open"].iloc[0]) else np.nan,
        "listingHigh": float(g["high"].iloc[0]) if np.isfinite(g["high"].iloc[0]) else np.nan,
        "listingLow": float(g["low"].iloc[0]) if np.isfinite(g["low"].iloc[0]) else np.nan,
        "listingClose": float(g["close"].iloc[0]) if np.isfinite(g["close"].iloc[0]) else np.nan,
    }

    def col(x):
        return pd.Series(x, index=g.index)

    out = pd.DataFrame({
        "session": g["date"], "symbol": g["symbol"], "series": g["series"],
        "year": g["date"].str[:4].astype(int),
        "price": raw_c, "turnover20MedCr": _vol_roll(turn, special, 20, 15, "median", ffill=True),
        "tier": ["UNKNOWN"] * n, "adr20Pct": adr20, "adr10Pct": adr10, "adr50Pct": adr50,
        "adrContraction": adr10 / adr50.replace(0, np.nan), **rets,
        "r2_50": r2_50, "r2_100": r2_100, "er20": er20, "er50": er50,
        "pctAboveEma10_50": pct_above10, "pctAboveEma21_50": pct_above21, "maxDd50Pct": maxdd,
        "weeklyRange3Pct": weekly_range, "dailyRange5Pct": (c.rolling(5, min_periods=5).max() - c.rolling(5, min_periods=5).min()) / c * 100.0,
        "dailyRange10Pct": (c.rolling(10, min_periods=10).max() - c.rolling(10, min_periods=10).min()) / c * 100.0,
        "nr7": nr7.fillna(False).astype(bool), "inside5": inside5,
        "distHigh20Adr": dist20, "distHigh50Adr": dist50,
        "high20": high20 * price_scale, "high50": high50 * price_scale,
        "low5": low5 * price_scale, "low10": low10 * price_scale,
        "baseDepth65Pct": base_depth65, "baseDuration65": base_dur,
        "tt1": tt1.fillna(False).astype(bool), "tt2": tt2.fillna(False).astype(bool), "tt3": tt3.fillna(False).astype(bool),
        "tt4": tt4.fillna(False).astype(bool), "tt5": tt5.fillna(False).astype(bool), "tt6": tt6.fillna(False).astype(bool),
        "tt7": tt7.fillna(False).astype(bool),
        "volRatio50": vol_ratio, "vdu5_50": vdu5, "upDownVol50": updown, "gapPct": gap,
        "closePosRange": close_pos, "deliveryPct": dp.where(dp > 0), "deliveryZ50": dz,
        "listingDate": listing["listingDate"], "ageSessions": listing["ageSessions"],
        "listingOpen": listing["listingOpen"], "listingHigh": listing["listingHigh"],
        "listingLow": listing["listingLow"], "listingClose": listing["listingClose"],
        "baseDepthSinceListingPct": lst_depth, "sessionsSinceListingHigh": lst_dur,
        "adjClose": c, "_priceScale": price_scale,
    })
    out["tier"] = [liquidity_tier_cr(x) if np.isfinite(x) else "lt10cr" for x in out["turnover20MedCr"]]
    for col in out.columns:
        if pd.api.types.is_float_dtype(out[col]):
            out[col] = out[col].astype("float32")
    return out


def _add_cross_section(feat: pd.DataFrame) -> pd.DataFrame:
    liq = feat["turnover20MedCr"] >= 1.0
    for k, tag in _MONTHS.items():
        src, dst = f"ret{tag}Pct", f"rs{tag}Pct"
        pct = pd.Series(np.nan, index=feat.index, dtype="float64")
        mask = liq & feat[src].notna()
        if mask.any():
            pct.loc[mask] = feat.loc[mask].groupby("session")[src].rank(pct=True, method="average") * 100.0
        feat[dst] = pct
    return feat


def _add_rs_line(feat: pd.DataFrame) -> pd.DataFrame:
    idx = D.load_index_series()
    if idx.empty:
        feat["rsLine"] = np.nan
        feat["rsLineNewHigh52w"] = False
        return feat
    feat["rsLine"] = (feat["adjClose"] * feat["_priceScale"]) / feat["session"].map(idx)
    feat = feat.sort_values(["symbol", "session"])
    prior = feat.groupby("symbol", sort=False)["rsLine"].transform(
        lambda s: s.rolling(252, min_periods=100).max().shift(1))
    feat["rsLineNewHigh52w"] = (feat["rsLine"] >= prior).fillna(False).astype(bool)
    return feat


def _add_results(feat: pd.DataFrame) -> pd.DataFrame:
    by, years = D.load_results_days()
    pairs = [(s, d) for s, ds in by.items() for d in ds]
    if pairs:
        r = pd.DataFrame(pairs, columns=["symbol", "session"]).drop_duplicates()
        r["_hit"] = True
        feat = feat.merge(r, on=["symbol", "session"], how="left")
        feat["resultsDay"] = feat["_hit"].fillna(False).astype(bool)
        feat = feat.drop(columns=["_hit"])
    else:
        feat["resultsDay"] = False
    feat["resultsCoverage"] = feat["year"].isin(years)
    return feat


def _finalize(feat: pd.DataFrame) -> pd.DataFrame:
    tt_cols = [f"tt{i}" for i in range(1, 8)] + ["tt8"]
    feat["trendTemplateCount"] = feat[tt_cols].sum(axis=1)
    for col in feat.columns:
        if pd.api.types.is_float_dtype(feat[col]):
            feat[col] = feat[col].replace([np.inf, -np.inf], np.nan)
    keep = [c for c in PANEL_COLUMNS if c in feat.columns]
    out = feat[keep].copy()
    for col in out.columns:
        if pd.api.types.is_float_dtype(out[col]):
            out[col] = out[col].astype("float32")
    return out.sort_values(["session", "symbol"]).reset_index(drop=True)


def _features_chunk(chunk: pd.DataFrame) -> pd.DataFrame:
    return pd.concat([_symbol_features(g) for _, g in chunk.groupby("symbol", sort=False)], ignore_index=True)


def build_panel(start_year: int = 2010, end_year: int = 2026, out_dir: str | None = None,
                symbols: list[str] | None = None, end_date: str | None = None, write: bool = True,
                progress: bool = True, frame: pd.DataFrame | None = None, workers: int | None = None) -> pd.DataFrame:
    t0 = time.time()
    out_dir = out_dir or os.path.join(D.CACHE, "panel")
    years = list(range(start_year, end_year + 1))
    df = frame.copy() if frame is not None else D.read_years(years)
    if end_date:
        df = df[df["date"] <= end_date]
    if symbols is not None:
        df = df[df["symbol"].isin(set(symbols))]
    if df.empty:
        return pd.DataFrame(columns=PANEL_COLUMNS)
    if "adj_close" not in df.columns:
        df = D.adjust_frame(df.reset_index(drop=True))
    else:
        df = df.sort_values(["symbol", "date"]).reset_index(drop=True)
    ca_count = int(df["caEvent"].sum()) if "caEvent" in df.columns else None
    df["_week"] = pd.to_datetime(df["date"]).dt.to_period("W")
    keep = ["symbol", "series", "date", "_week", "open", "high", "low", "close", "turnover_cr", "delivery_pct",
            "adj_open", "adj_high", "adj_low", "adj_close", "adj_volume"]
    df = df[[c for c in keep if c in df.columns]]

    nsym = df["symbol"].nunique()
    if workers is None:
        workers = 1 if nsym < 200 else min(4, max(1, (os.cpu_count() or 2) - 1))
    parts = None
    if workers > 1:
        import multiprocessing as mp
        from concurrent.futures import ProcessPoolExecutor
        syms = df["symbol"].unique().tolist()
        nchunks = min(len(syms), workers * 2)
        chunks = [df[df["symbol"].isin(set(c))] for c in np.array_split(np.array(syms), nchunks)]
        try:
            with ProcessPoolExecutor(max_workers=workers, mp_context=mp.get_context("spawn")) as ex:
                parts = list(ex.map(_features_chunk, chunks))
        except Exception as e:
            print(f"panel: parallel workers failed ({type(e).__name__}: {e}); falling back to one process", flush=True)
            parts = None
        del chunks
    if parts is None:
        parts = []
        for i, (sym, g) in enumerate(df.groupby("symbol", sort=False), 1):
            parts.append(_symbol_features(g))
            if progress and i % 500 == 0:
                print(f"panel: {i} symbols, {time.time() - t0:.0f}s", flush=True)
    feat = pd.concat(parts, ignore_index=True)
    del parts
    del df
    feat["tt8"] = False
    feat = _add_cross_section(feat)
    feat = _add_rs_line(feat)
    feat = _add_results(feat)
    feat["tt8"] = (feat["rs6mPct"] >= 70.0).fillna(False)
    feat = _finalize(feat)
    if write:
        os.makedirs(out_dir, exist_ok=True)
        for y, gy in feat.groupby("year"):
            gy.to_parquet(os.path.join(out_dir, f"panel-{int(y)}.parquet"), index=False)
        meta = panel_meta(feat, ca_count)
        meta["seconds"] = round(time.time() - t0, 1)
        meta["builtAt"] = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        with open(os.path.join(out_dir, "panel_meta.json"), "w", encoding="utf-8") as fh:
            json.dump(meta, fh, indent=1)
        if progress:
            print(f"panel: wrote {len(feat)} rows in {time.time() - t0:.0f}s", flush=True)
    return feat


def panel_meta(feat: pd.DataFrame, ca_count: int | None = None) -> dict:
    per_year = {}
    for y, g in feat.groupby("year"):
        per_year[str(int(y))] = {"rows": int(len(g)), "symbols": int(g["symbol"].nunique()), "sessions": int(g["session"].nunique())}
    return {
        "rows": int(len(feat)), "symbols": int(feat["symbol"].nunique()), "sessions": int(feat["session"].nunique()),
        "years": [int(x) for x in sorted(feat["year"].unique())], "perYear": per_year,
        "start": str(feat["session"].min()) if len(feat) else None, "end": str(feat["session"].max()) if len(feat) else None,
        "source": "chartforge daily parquet, EQ+BE, exact duplicates dropped, backward-adjusted from PREV_CLOSE continuity",
        "columns": list(feat.columns),
        "corporateActions": ca_count,
        "turnover": "derived as volume x close / 1e7 (chartforge turnover_lacs is rupees before 2021 and lakhs after)",
    }


def load_panel(year: int | None = None, out_dir: str | None = None) -> pd.DataFrame:
    out_dir = out_dir or os.path.join(D.CACHE, "panel")
    if year is not None:
        return pd.read_parquet(os.path.join(out_dir, f"panel-{int(year)}.parquet"))
    parts = []
    for name in sorted(os.listdir(out_dir)):
        if name.startswith("panel-") and name.endswith(".parquet"):
            parts.append(pd.read_parquet(os.path.join(out_dir, name)))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=PANEL_COLUMNS)
