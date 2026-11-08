# -*- coding: utf-8 -*-
"""Equal-weight breadth regime: the second R0 regime lens (small/mid-cap reality).

Why this module exists
----------------------
The router (`market_state.py`) reads the NIFTY 500 index, which is cap-weighted and dominated by large caps. The
stock universe is broader: small and mid caps can contract while the index holds, and vice versa. This module
measures the same bhav-store universe the W3 regime uses (liquid, non-ETF, as-of), so the two lenses can be
compared per session without either one borrowing the other's definition.

One row per bhav session in design/data/breadth_regime_history.jsonl:
  {session, universe, pct_above_50d, pct_above_200d, eq_index, median_return_pct,
   new_52w_highs, new_52w_lows, net_new_52w_highs, hilo_universe,
   eq_sma50, eq_sma200, label, method_version, computed_at}

Definitions (all as-of: every value at session t uses bars dated on or before t)
  * Universe: regime.liquid_row (20-session median turnover >= Rs 10 Cr, close >= Rs 20, non-ETF with a trailing
    250-session median daily range >= 0.4%). Same members as the W3 breadth context. The bhav store keeps delisted
    names, so this is survivorship-complete by construction; the ETF list is current (same caveat as the router).
  * pct_above_50d / pct_above_200d: % of the liquid universe closing above its own 50/200-session simple average
    (45/180 minimum observations, the same rule as market_state._breadth). A session with fewer than 100 measurable
    members (PROVISIONAL floor) has null breadth/return/high-low inputs and label UNKNOWN_DATA; the bhav file for
    2022-05-04 holds only 10 symbols, so that one session is a documented data gap, not a regime reading.
  * Equal-weight index (eq_index): the daily cross-sectional MEAN return of the liquid universe (each stock has equal
    weight), each return clipped to +/-20% (the regime.CLIP rule), chained from 100.0 on the first bhav session. A
    return needs today and yesterday only; the chain is a forward prefix, so a future bar can never change a past level.
    `median_eq_index` is the same chain built from the MEDIAN return. The brief's parenthetical says "median daily
    return chained"; that is stored for audit, but a median-chained level is not equal-weight and drifts down
    25-60% per year even in booms (the cross-sectional mean exceeds the median every year), so the label uses the
    true equal-weight mean chain. `mean_return_pct` and `median_return_pct` expose both daily inputs.
  * new_52w_highs / new_52w_lows: liquid members whose close is above the highest / below the lowest close of the
    prior 250 sessions (200 minimum observations). hilo_universe is the count with a measurable 52-week range.
  * label (PROVISIONAL, untested): EXPANDING when eq_index > its 50-session mean, that mean > its 200-session mean
    and pct_above_50d >= 50; CONTRACTING when eq_index < its 50-session mean, that mean < its 200-session mean and
    pct_above_50d < 50; NEUTRAL otherwise. UNKNOWN_WARMUP when the 200-session mean of eq_index does not exist yet.
    This is a presentation lens, not a trading gate. It is labelled PROVISIONAL in every row's method_version.

Chunking: the builder walks 400-session chunks; each loads the last 700 bhav sessions ending at the chunk's last
session, so the first returned row has >= 300 prior rows (50/200/250-session windows all seeded). Pre-2015 windows
are parsed from the bhav CSVs because the wide memmap starts 2015-01-01; the same builder serves the router history.
"""
from __future__ import annotations

import bisect
import datetime as dt
import gc
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import atomic_io  # noqa: E402
import regime as RG  # noqa: E402

ROOT = HERE.parents[1]
HISTORY_PATH = ROOT / "design" / "data" / "breadth_regime_history.jsonl"
START = "2010-06-10"          # first session in the bhav store
CHUNK = 400
WINDOW = 700                  # same lookback the router loads (regime.LOAD_SESSIONS)
SMA_FAST, SMA_SLOW = 50, 200
SMA_MIN_OBS = {SMA_FAST: 45, SMA_SLOW: 180}
HILO_LOOKBACK, HILO_MIN_OBS = 250, 200
MIN_UNIVERSE = 100            # PROVISIONAL: fewer measurable members -> the session's breadth inputs are null
EXPANDING_MIN_BREADTH = 50.0  # PROVISIONAL
CONTRACTING_MAX_BREADTH = 50.0  # PROVISIONAL
LABELS = ("EXPANDING", "NEUTRAL", "CONTRACTING")
METHOD_VERSION = "breadth_regime.eqw-asof.v1 (PROVISIONAL thresholds)"
LABEL_RULE = ("PROVISIONAL: EXPANDING = eq_index > its 50d mean, 50d mean > 200d mean, pct_above_50d >= 50; "
              "CONTRACTING = eq_index < its 50d mean, 50d mean < 200d mean, pct_above_50d < 50; NEUTRAL otherwise")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def _r(x, nd=4):
    return None if x is None or not np.isfinite(x) else round(float(x), nd)


# ---------------------------------------------------------------- input frames (wide memmap or bhav CSVs)
def _csv_frames(since: str, upto: str) -> dict:
    """Wide frames built directly from the bhav CSVs for [since, upto] (the pre-2015 window path).

    One row per session and symbol, EQ preferred over BE on the same day (the bhav_store._session_rows rule).
    Fields match bhav_store.load_wide: open/high/low/close/volume/turnover_lacs.
    """
    import bhav_store as BS
    rank = {"EQ": 0, "BE": 1}
    rec = []
    for d, path in BS.sessions(since=since, upto=upto):
        best = {}
        for x in BS.rows(path):
            if x["ser"] not in rank or x["c"] is None:
                continue
            b = best.get(x["sym"])
            if b is None or rank[x["ser"]] < rank[b["ser"]]:
                best[x["sym"]] = x
        rec.extend((d, s, x["o"], x["h"], x["l"], x["c"], x["v"], x["turn"]) for s, x in best.items())
    if not rec:
        raise RG.RegimeInputError(f"no bhav rows in [{since}, {upto}]")
    df = pd.DataFrame(rec, columns=["date", "symbol", "open", "high", "low", "close", "volume", "turnover_lacs"])
    out = {}
    for k in ("open", "high", "low", "close", "volume", "turnover_lacs"):
        out[k] = df.pivot(index="date", columns="symbol", values=k).astype("float64").sort_index(axis=0).sort_index(axis=1)
    del df, rec
    gc.collect()
    return out


def window_frames(upto: str, sessions: int = WINDOW) -> dict:
    """The last `sessions` bhav sessions ending at `upto`, from the wide memmap when it covers them, else from CSVs.

    Also used by market_state_history for pre-2015 router chunks: the wide store starts 2015-01-01 while the bhav
    CSVs start 2010-06-10, so a router row before 2015 would otherwise be all warm-up for the wrong reason.
    """
    import bhav_store as BS
    dates = [d for d, _ in BS.sessions(upto=upto)]
    pos = bisect.bisect_right(dates, upto) - 1
    if pos < 0:
        raise RG.RegimeInputError(f"no bhav session on or before {upto}")
    lo = max(0, pos - sessions + 1)
    since = dates[lo]
    meta = BS._read_meta()
    if meta and meta.get("dates"):
        wide = meta["dates"]
        i = bisect.bisect_right(wide, upto) - 1
        if i >= 0 and str(wide[i])[:10] == upto and str(wide[max(0, i - sessions + 1)])[:10] <= since:
            return RG.tail_frames(meta, upto, sessions)
    return _csv_frames(since, upto)


# ---------------------------------------------------------------- per-session metrics
def session_metrics(p: RG.Panel, wanted: list) -> list:
    """Trailing metrics for each date in `wanted`. Every array slice ends at the row for that date."""
    C = p.close
    n, m = C.shape
    frame = pd.DataFrame(C)
    with np.errstate(all="ignore"):
        sma_fast = frame.rolling(SMA_FAST, min_periods=SMA_MIN_OBS[SMA_FAST]).mean().to_numpy()
        sma_slow = frame.rolling(SMA_SLOW, min_periods=SMA_MIN_OBS[SMA_SLOW]).mean().to_numpy()
        prev_max = frame.shift(1).rolling(HILO_LOOKBACK, min_periods=HILO_MIN_OBS).max().to_numpy()
        prev_min = frame.shift(1).rolling(HILO_LOOKBACK, min_periods=HILO_MIN_OBS).min().to_numpy()
        ret = np.full((n, m), np.nan)
        if n > 1:
            ret[1:] = np.clip(C[1:] / C[:-1] - 1.0, -RG.CLIP, RG.CLIP)
    pos = {d: i for i, d in enumerate(p.dates)}
    out = []
    for d in wanted:
        t = pos.get(d)
        if t is None:
            raise RG.RegimeInputError(f"session {d} is not in the loaded panel (last {p.dates[-1]})")
        liq = RG.liquid_row(p, t)
        close = C[t]

        def _above(sma):
            ok = liq & np.isfinite(sma[t]) & np.isfinite(close)
            return float(100.0 * (close[ok] > sma[t][ok]).mean()) if int(ok.sum()) >= MIN_UNIVERSE else None

        rv = ret[t][liq]
        rv = rv[np.isfinite(rv)]
        hi_ok = liq & np.isfinite(prev_max[t]) & np.isfinite(close)
        lo_ok = liq & np.isfinite(prev_min[t]) & np.isfinite(close)
        hilo_measurable = int(hi_ok.sum()) >= MIN_UNIVERSE
        highs = int((hi_ok & (close > prev_max[t])).sum()) if hilo_measurable else None
        lows = int((lo_ok & (close < prev_min[t])).sum()) if hilo_measurable else None
        mean_ret = float(np.mean(rv)) if rv.size >= MIN_UNIVERSE else None
        med_ret = float(np.median(rv)) if rv.size >= MIN_UNIVERSE else None
        out.append({
            "session": d,
            "universe": int(liq.sum()),
            "pct_above_50d": _r(_above(sma_fast), 1),
            "pct_above_200d": _r(_above(sma_slow), 1),
            "mean_return_pct": _r(mean_ret * 100.0 if mean_ret is not None else None, 4),
            "median_return_pct": _r(med_ret * 100.0 if med_ret is not None else None, 4),
            "new_52w_highs": highs,
            "new_52w_lows": lows,
            "net_new_52w_highs": (highs - lows) if hilo_measurable else None,
            "hilo_universe": int(hi_ok.sum()),
            "_mean": mean_ret,
            "_median": med_ret,
        })
    return out


def label_at(eq_level, eq_sma50, eq_sma200, pct_above_50d) -> str:
    """The 3-state PROVISIONAL label.

    UNKNOWN_WARMUP while the 200-session mean of eq_index does not exist; UNKNOWN_DATA when the trend inputs exist
    but this session's breadth input is unmeasurable (e.g. the 2022-05-04 bhav file that holds only 10 symbols).
    """
    if None in (eq_level, eq_sma50, eq_sma200):
        return "UNKNOWN_WARMUP"
    if pct_above_50d is None:
        return "UNKNOWN_DATA"
    if eq_level > eq_sma50 and eq_sma50 > eq_sma200 and pct_above_50d >= EXPANDING_MIN_BREADTH:
        return "EXPANDING"
    if eq_level < eq_sma50 and eq_sma50 < eq_sma200 and pct_above_50d < CONTRACTING_MAX_BREADTH:
        return "CONTRACTING"
    return "NEUTRAL"


def _chain(rows: list, key: str) -> list:
    """Prefix chain (base 100 on the first session) of a daily return field.

    A session whose return cannot be measured (fewer than MIN_UNIVERSE members, e.g. the truncated 2022-05-04
    bhav file) carries the previous level forward, i.e. contributes a 0% return. That keeps one absent file from
    poisoning 200 sessions of the index's own 50/200-session means; the session is still labelled UNKNOWN_DATA.
    """
    levels, level = [], 100.0
    for i, r in enumerate(rows):
        v = r.get(key)
        if i == 0:
            levels.append(level)
        elif v is None:
            levels.append(level)
        else:
            level *= 1.0 + float(v)
            levels.append(level)
    return levels


def finalize(rows: list, computed_at: str) -> list:
    """Chain the equal-weight (mean) and median returns, add the 50/200-session means and the label. Forward-only."""
    rows.sort(key=lambda r: r["session"])
    levels = _chain(rows, "_mean")
    med_levels = _chain(rows, "_median")
    series = pd.Series(levels, index=[r["session"] for r in rows], dtype="float64")
    with np.errstate(all="ignore"):
        sma50 = series.rolling(SMA_FAST, min_periods=SMA_FAST).mean()
        sma200 = series.rolling(SMA_SLOW, min_periods=SMA_SLOW).mean()
    for i, r in enumerate(rows):
        lvl = None if not np.isfinite(levels[i]) else float(levels[i])
        mlvl = None if not np.isfinite(med_levels[i]) else float(med_levels[i])
        s50 = None if not np.isfinite(sma50.iloc[i]) else float(sma50.iloc[i])
        s200 = None if not np.isfinite(sma200.iloc[i]) else float(sma200.iloc[i])
        r["eq_index"] = _r(lvl, 4)
        r["median_eq_index"] = _r(mlvl, 4)
        r["eq_sma50"] = _r(s50, 4)
        r["eq_sma200"] = _r(s200, 4)
        r["label"] = label_at(r["eq_index"], r["eq_sma50"], r["eq_sma200"], r["pct_above_50d"])
        r["method_version"] = METHOD_VERSION
        r["computed_at"] = computed_at
        r.pop("_mean", None)
        r.pop("_median", None)
    return rows


def compute_history(start: str = START, end: str | None = None, chunk: int = CHUNK, *,
                    computed_at: str | None = None) -> dict:
    """Rows for every bhav session in [start, end]. One causally-safe 700-session window per chunk."""
    import bhav_store as BS
    if chunk < 1:
        raise ValueError("chunk must be positive")
    sessions = [d for d, _ in (BS.sessions(since=start, upto=end) if end else BS.sessions(since=start))]
    if not sessions:
        raise RG.RegimeInputError(f"no bhav sessions in [{start}, {end or 'latest'}]")
    stamp = computed_at or dt.datetime.now(IST).isoformat(timespec="seconds")
    etf = RG.etf_symbols()
    rows = []
    for a in range(0, len(sessions), chunk):
        part = sessions[a:a + chunk]
        frames = window_frames(part[-1], sessions=WINDOW)
        p = RG.panel(frames, upto=part[-1], etf=etf, max_rows=None)
        rows.extend(session_metrics(p, part))
        del frames, p
        gc.collect()
    rows = finalize(rows, stamp)
    return {"rows": rows, "sessions": len(rows), "first": rows[0]["session"], "last": rows[-1]["session"],
            "start": start, "end": end or sessions[-1], "chunk": chunk, "window": WINDOW,
            "label_counts": _counts(rows, "label"), "computed_at": stamp,
            "method_version": METHOD_VERSION, "label_rule": LABEL_RULE}


def _counts(rows: list, key: str) -> dict:
    out = {}
    for r in rows:
        out[str(r.get(key))] = out.get(str(r.get(key)), 0) + 1
    return dict(sorted(out.items()))


# ---------------------------------------------------------------- IO and readers
def write_history(rows: list, path: Path | str = HISTORY_PATH) -> str:
    """Atomic JSONL write, sorted by session. The breadth file is a derived research artifact."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    ordered = sorted(rows, key=lambda r: r["session"])
    with tmp.open("w", encoding="utf-8", newline="\n") as fh:
        for row in ordered:
            fh.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    atomic_io.replace_with_retry(str(tmp), str(p))
    return str(p)


def load_history(path: Path | str = HISTORY_PATH) -> dict:
    """{session: row} from the breadth JSONL (empty when the file does not exist)."""
    p = Path(path)
    if not p.exists():
        return {}
    out = {}
    with p.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                row = json.loads(line)
                out[str(row["session"])[:10]] = row
    return out


def breadth_map(path: Path | str = HISTORY_PATH) -> dict:
    """{session: EXPANDING|NEUTRAL|CONTRACTING}, with warm-up rows resolved to UNKNOWN (analysis-safe view)."""
    out = {}
    for session, row in load_history(path).items():
        label = row.get("label")
        out[session] = label if label in LABELS else "UNKNOWN"
    return out


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Build the equal-weight breadth regime history (JSONL).")
    ap.add_argument("--start", default=START)
    ap.add_argument("--end", default=None)
    ap.add_argument("--chunk", type=int, default=CHUNK)
    ap.add_argument("--out", default=str(HISTORY_PATH))
    a = ap.parse_args(argv)
    result = compute_history(a.start, a.end, a.chunk)
    path = write_history(result["rows"], a.out)
    summary = {k: v for k, v in result.items() if k != "rows"}
    summary["out"] = path
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
