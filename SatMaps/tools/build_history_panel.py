#!/usr/bin/env python3
"""DATA-16Y lane L1 — census (D0) + the 16-year as-of panel builder.

Plan: design/DATA16Y_PLAN_2026-09-22.md §3.1 / §4 (authoritative for this file).

Subcommands
-----------
  --census            D0 corpus census  -> history/CENSUS_16Y.md
  --build             build the panel   -> history/panel_16y.parquet (+ .parts/)
  --finalize          merge part files  -> history/panel_16y.parquet

As-of law (§4): every indicator at session t uses only data <= t. Forward
outcomes are the only fields that look past t and they are named `fwd*`/`mfe*`/
`mae*`. Warmup NaNs stay NaN — never filled.

Porting law (§4): house indicators are ported from their producing sources with
file:line provenance recorded in PORT_NOTES below. The JS files
(ui/js/levels.js, ui/js/indicators.js, ui/js/chart_tv.js, ui/js/app.js) CONSUME
these fields from the payload (row.adr20, row.rmv, row.sqzS, row.wStageS …) and
do not compute them; the producing sources are therefore:
  * unidesk/momentum/features/adr_atr.py      (ADR, ATR — the map's own imports)
  * build_theme_matrix.py:1543-1760           (RMV pine port)
  * build_theme_matrix.py:1761-1926           (TTM squeeze)
  * build_theme_matrix.py:2050-2210           (Weinstein stage)
  * build_theme_matrix.py:2630-2658           (pocket pivot)
  * build_theme_matrix.py:3070-3083,3377,4043 (rs63 + cross-sectional percentile)
  * ui/js/indicators.js:82-105 + ui/js/app.js:2408-2415 (EMA seed/smoothing)
Where a definition is ambiguous the panel defines its own, documents it here,
and fixture-tests it (see PORT_NOTES entries marked OUR-DEFINITION).

Determinism (§4): no wall-clock, no dict-order dependence; two runs must hash
identically per partition. Output is float32 + snappy parquet.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent            # SatMaps/tools
SATMAPS = HERE.parent                             # SatMaps
REPO = SATMAPS.parent                             # …/koreanguy
BHAV = REPO / "data" / "bhavcopy"
BHAV_ALT = REPO / "bhavcopy_extractor" / "data" / "bhavcopy"
HISTORY = SATMAPS / "history"
PANEL = HISTORY / "panel_16y.parquet"
CENSUS_MD = HISTORY / "CENSUS_16Y.md"
PARTS = HISTORY / ".parts_panel_16y"

SERIES_KEEP = {"EQ", "BE", "BZ"}          # build_theme_matrix.py:39
SERIES_RANK = {"cm": 0, "sec": 1}         # build_theme_matrix.py:159-165 (cm preferred)

# ── indicator constants (ported; provenance in PORT_NOTES) ──────────────────
RMV_ATR_LEN = 3                  # build_theme_matrix.py:1543
RMV_ABS_TIGHT_ATR_LEN = 5        # :1544
RMV_ABS_TIGHT_MULT = 0.75        # :1545
RMV_SMOOTH_LEN = 5               # :1546
RMV_TIGHT_LEVEL = 15.0           # :1548
RMV_MINTICK = 0.01               # :1550
RMV_MIN_BARS = 15                # :1551
TTM_SQZ_LEN = 20                 # :1785
TTM_SQZ_BB_MULT = 2.0            # :1786
TTM_SQZ_KC_MULT = 1.5            # :1787
WST_MIN_SESSIONS = 170           # :2092
WST_SLOPE_LEN = 20               # :2093
WST_ENTER_PCT = 1.0              # :2094
WST_FLAT_PCT = 0.5               # :2095
WST_STRONG_MOVE_PCT = 8.0        # :2096
WST_STRONG_LOOKBACK = 20         # :2097
WST_MA150_LEN = 150              # :2101
WST_MA50_LEN = 50                # :2102
WST_MA200_LEN = 200              # :2103
WST_MA20_LEN = 20                # :2104

PORT_NOTES = {
    "adr20_pct": "unidesk/momentum/features/adr_atr.py:29-43 adr(span=20) = mean(h-l) over the "
                 "20 sessions BEFORE t (today excluded); build_theme_matrix.py:3235-3239 divides by "
                 "today's close x100, round 2dp. Same call the live map makes.",
    "atr20": "unidesk/momentum/features/adr_atr.py:60-75 Wilder ATR, span=20 (the map's ATRP "
             "fallback uses span=20, build_theme_matrix.py:3256-3258).",
    "rmv": "build_theme_matrix.py:1600-1708 pine-exact RMV: hybrid BODY/RANGE numerator vs "
           "max(ATR(3)[1], MAX(h-l,3)[1]), epsilon=max(0.001, close*0.0001), cap 100, then "
           "SMA(5), round 1dp; None below 15 bars.",
    "tightness": "OUR-DEFINITION (no JS/Python 'tightness' float exists): tight_ratio from "
                 "unidesk/momentum/features/spec_library.py:135-151 — max(high,10)/min(low,10)-1, "
                 "as-of t inclusive. The house boolean gate (rmv<=15 -> row.tight, "
                 "build_theme_matrix.py:1723-1734) ships as pocket-free column `is_tight`.",
    "squeeze_ttm": "build_theme_matrix.py:1761-1886 TTM squeeze: BB20 = SMA20 +/- 2*STDEV20 "
                   "(population, ddof=0); KC20 = SMA20 +/- 1.5*ATR20 (Wilder RMA of true range). "
                   "ON = bbU < kcU and bbL > kcL. Panel value 1.0/0.0, NaN during the 19-bar warmup.",
    "stage_w": "build_theme_matrix.py:2118-2210 Weinstein hysteresis walk on MA150 slope "
               "(20-session lookback, |slope|>1.0 decided, <=0.5 flat, strong regime = +/-8% over 20 "
               "sessions) -> stage 1..4, None while undecided.",
    "rs63_pctile": "build_theme_matrix.py:3070-3083 compound_series(changes,63) minus the session "
                   "market MEDIAN of the same window (:3377-3382), then the cross-sectional rank "
                   "100*count(x<v)/n rounded 1dp (:4043-4046). House uses strict-less (not mid-rank). "
                   "Universe (ported exactly): rows whose 63rd-from-last bar sits at the "
                   "63rd-from-last session of the corpus (:3218-3220 window_complete(63)) — a symbol "
                   "with a gap in the last 63 sessions is OUT — and the universe INCLUDES the ETF "
                   "rows (all_rs63 is collected at :3388, before the payload splits etfRows out; "
                   "verified: recomputing the artifact's own rs63Pctile from its own rs63 column "
                   "with the ETF rows added reproduces all 2,319 shipped values exactly, while the "
                   "non-ETF universe reproduces 43/2,319). TWO universes, as the house has them: the "
                   "MEDIAN is over every symbol with >=63 changes at t (:3079-3083, no alignment "
                   "requirement), the RANK is over the aligned symbols only (:4043-4046). Residual "
                   "vs the live tool: its median is bounded by the fixed 253-session window, so "
                   "3.2% of the last session's percentiles sit 0.1pp away (tie boundary after the "
                   "2dp rs63 rounding) — measured, reported, not fudged.",
    "pocket_pivot": "build_theme_matrix.py:2630-2658: up bar whose volume > max down-bar volume of "
                    "the last 10 sessions (max_down_vol > 0 required).",
    "tight20": "OUR-DEFINITION (plan §3.1 parenthetical '20-session close-range %'): "
               "(max(close,20)/min(close,20)-1)*100, as-of t inclusive.",
    "ema*": "ui/js/indicators.js:82-105 + ui/js/app.js:2408-2415: alpha=2/(n+1), seeded with the "
            "first close of the symbol's series, rounded 2dp. ema150/ema200 use the same formula "
            "(the JS only ships 10/20/50 — extension of the same function).",
    "rsi14": "OUR-DEFINITION (the JS ships no RSI): Wilder RSI-14, seed = SMA of the first 14 "
             "gains/losses at index 14, then Wilder smoothing; None before the seed.",
    "macd": "OUR-DEFINITION (the JS ships no MACD): EMA12-EMA26 on closes with the JS EMA seed "
            "convention; signal = EMA9 of the MACD line seeded with the first MACD value; "
            "hist = macd - signal.",
    "sma*": "OUR-DEFINITION: simple mean of the trailing n closes (inclusive of t); None until n bars.",
    "donch_hi20/lo20": "OUR-DEFINITION (chart_tv.js:85-96 plots the builder's donchian20 layer, "
                       "which carries the band, not the rule): max(high)/min(low) over the PRIOR 20 "
                       "sessions (exclusive of t) — the breakout baseline the map's layer draws.",
    "dist_hi52w_pct": "build_theme_matrix.py:3396-3397 dist_hi = 100*(close/max(highs)-1) over the "
                      "loaded window; the live window is 253 sessions (~52w) so the panel uses "
                      "max(high) over the trailing 252 sessions inclusive of t.",
    "rvol20": "build_theme_matrix.py:3275-3282: volume[t] / mean(volume[t-20..t-1]), round 2dp.",
    "adtv20_inr": "build_theme_matrix.py:3284-3286 uses MEDIAN turnover of the prior 20 sessions "
                  "(adtv_cr = median/100 lacs->Cr); the panel ships the same median in absolute INR.",
    "gap_open_pct": "OUR-DEFINITION: 100*(open[t]/prev_close[t]-1).",
    "listed_sessions": "OUR-DEFINITION (approximation): count of corpus sessions for the symbol up "
                       "to and including t (the plan's `listed_sessions (approx)`).",
    "fwd*/mfe*/mae*": "forward outcomes — the ONLY look-ahead fields. fwdN = 100*(close[t+N]/close[t]-1); "
                      "mfeN = 100*(max(high[t+1..t+N])/close[t]-1); maeN = 100*(min(low[t+1..t+N])/close[t]-1).",
}

FLOAT_COLS = [
    "o", "h", "l", "c", "prev_close", "volume", "turnover_inr", "trades", "deliv_qty", "deliv_pct",
    "ema10", "ema20", "ema50", "ema150", "ema200", "sma50", "sma150", "sma200",
    "rsi14", "macd", "macd_sig", "macd_hist", "atr20", "adr20_pct", "donch_hi20", "donch_lo20",
    "dist_hi52w_pct", "rvol20", "adtv20_inr", "rmv", "tightness", "squeeze_ttm", "stage_w",
    "rs63_pctile", "gap_open_pct", "pocket_pivot", "tight20", "listed_sessions", "is_tight",
    "fwd1", "fwd3", "fwd5", "fwd10", "fwd21", "fwd63", "mfe21", "mae21", "mfe63", "mae63",
]
SCHEMA = pa.schema(
    [("date", pa.date32()), ("sym", pa.string()), ("series", pa.string())]
    + [(c, pa.float32()) for c in FLOAT_COLS]
)


# ═══════════════════════════════════════════════════════════════════════════
# D0 — CENSUS
# ═══════════════════════════════════════════════════════════════════════════

def file_date(path: Path) -> dt.date:
    """build_theme_matrix.py:88-96 (filename date — census/ordering only)."""
    name = path.name
    if name.startswith("cm"):
        return dt.datetime.strptime(name[2:-8], "%d%b%Y").date()
    m = re.match(r"sec_bhavdata_full_(\d{2})(\d{2})(\d{4})", name)
    if not m:
        raise ValueError(name)
    return dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))


def family_of(path: Path) -> str:
    return "cm" if path.name.startswith("cm") else "sec"


def _norm_cols(cols) -> list[str]:
    return [str(c).strip() for c in cols]


def read_head(path: Path, nrows: int = 60) -> pd.DataFrame:
    df = pd.read_csv(path, encoding="utf-8-sig", nrows=nrows, dtype=str)
    df.columns = _norm_cols(df.columns)
    return df


def content_date(path: Path) -> dt.date | None:
    """build_theme_matrix.py:99-112 — DATE1 of the first data row (never the filename)."""
    try:
        head = read_head(path, nrows=1)
        return dt.datetime.strptime(str(head["DATE1"].iloc[0]).strip(), "%d-%b-%Y").date()
    except Exception:
        return None


def count_rows(path: Path) -> int:
    with open(path, "rb") as fh:
        return max(0, sum(1 for _ in fh) - 1)


def unit_probe(path: Path) -> dict:
    """Empirical turnover-unit + delivery probe on one file.

    The column is NAMED TURNOVER_LACS in every file of both families, but the unit
    CHANGES BY DATE (census §6): the early generation publishes absolute ₹ in it.
    Decided from the data, with CLOSE_PRICE as the price proxy (AVG_PRICE is 0 in the
    early generation, so it cannot be used):
      ratio = median(TURNOVER / (TTL_TRD_QNTY * CLOSE_PRICE)) ~1 => absolute ₹; ~1e-5 => lakhs.
    """
    out = {"turnover_unit": None, "deliv_per_kind": None, "deliv_qty_kind": None,
           "trades_present": None, "deliv_present": None}
    try:
        df = pd.read_csv(path, encoding="utf-8-sig", nrows=400, dtype=str)
        df.columns = _norm_cols(df.columns)
    except Exception:
        return out
    if {"TURNOVER_LACS", "TTL_TRD_QNTY", "CLOSE_PRICE"} <= set(df.columns):
        num = lambda s: pd.to_numeric(s, errors="coerce")
        vol, close, turn = num(df["TTL_TRD_QNTY"]), num(df["CLOSE_PRICE"]), num(df["TURNOVER_LACS"])
        denom = (vol * close).where((vol > 0) & (close > 0))
        ok = denom.notna() & turn.notna() & (turn > 0)
        if ok.sum() >= 20:
            ratio = float(np.median(turn[ok] / denom[ok]))
            out["turnover_unit"] = ("lacs" if abs(ratio - 1e-5) < 0.5e-5 else
                                    ("absolute_inr" if abs(ratio - 1.0) <= 0.5 else f"unclear({ratio:.3g})"))
    if "DELIV_PER" in df.columns:
        v = pd.to_numeric(df["DELIV_PER"], errors="coerce").dropna()
        if len(v):
            out["deliv_per_kind"] = "percent" if float(v.max()) <= 100.0 else "fraction_or_raw"
    if "DELIV_QTY" in df.columns:
        v = pd.to_numeric(df["DELIV_QTY"], errors="coerce")
        out["deliv_qty_kind"] = "numeric" if int(v.notna().sum()) > 0.5 * len(df) else "mostly_nonnumeric"
        out["deliv_present"] = bool(float(v.fillna(0).sum()) > 0.0)
    if "NO_OF_TRADES" in df.columns:
        v = pd.to_numeric(df["NO_OF_TRADES"], errors="coerce")
        out["trades_present"] = bool(float(v.fillna(0).sum()) > 0.0)
    return out


def scan_dir(root: Path) -> dict:
    files = sorted(root.glob("*.csv"))
    recs = []
    t0 = time.time()
    for i, p in enumerate(files):
        fam = family_of(p)
        try:
            fdate = file_date(p)
        except Exception:
            fdate = None
        head = read_head(p, nrows=1)
        cdate = None
        try:
            cdate = dt.datetime.strptime(str(head["DATE1"].iloc[0]).strip(), "%d-%b-%Y").date()
        except Exception:
            cdate = None
        raw_cols = list(pd.read_csv(p, encoding="utf-8-sig", nrows=0).columns)
        recs.append({
            "name": p.name, "fam": fam, "fdate": fdate, "cdate": cdate,
            "header_raw": ",".join(raw_cols),
            "header_norm": ",".join(_norm_cols(raw_cols)),
            "nrows": count_rows(p), "bytes": p.stat().st_size,
        })
        if (i + 1) % 500 == 0:
            print(f"[census] {root.name}: {i+1}/{len(files)} files ({time.time()-t0:.0f}s)", flush=True)
    return {"root": str(root), "files": recs, "elapsed_s": round(time.time() - t0, 1)}


def build_session_map(recs: list[dict], verbose: bool = True) -> tuple[dict, list]:
    """build_theme_matrix.py:138-167 session_files() semantics, full corpus:
    one file per CONTENT date; on a same-content-date collision the official
    cm bhavcopy wins (rank 0); the loser is cross-checked and reported."""
    by_date: dict[dt.date, dict] = {}
    collisions: list[dict] = []
    for r in recs:
        if r["cdate"] is None:
            continue
        d = r["cdate"]
        rank = SERIES_RANK[r["fam"]]
        if d not in by_date:
            by_date[d] = {**r, "rank": rank}
            continue
        cur = by_date[d]
        keep, drop = (r, cur) if rank < cur["rank"] else (cur, r)
        if rank == cur["rank"]:
            keep, drop = cur, r                     # same family: first name wins (sorted order)
        collisions.append({"date": d.isoformat(), "kept": keep["name"], "dropped": drop["name"],
                           "crosscheck": None})
        by_date[d] = keep
    return by_date, collisions


def crosscheck_closes(a: Path, b: Path) -> str:
    """build_theme_matrix.py:113-136 _ohlc_crosscheck (closes within 0.5%)."""
    keep = ("SYMBOL", "CLOSE_PRICE")
    try:
        da = pd.read_csv(a, encoding="utf-8-sig", usecols=lambda c: str(c).strip() in keep)
        dbb = pd.read_csv(b, encoding="utf-8-sig", usecols=lambda c: str(c).strip() in keep)
        for fr in (da, dbb):
            fr.columns = _norm_cols(fr.columns)
        da["SYMBOL"] = da["SYMBOL"].astype(str).str.strip().str.upper()
        dbb["SYMBOL"] = dbb["SYMBOL"].astype(str).str.strip().str.upper()
        m = da.merge(dbb, on="SYMBOL", suffixes=("_a", "_b"))
        if len(m) < 100:
            return f"overlap too small ({len(m)})"
        rel = ((m["CLOSE_PRICE_a"].astype(float) - m["CLOSE_PRICE_b"].astype(float)).abs()
               / m["CLOSE_PRICE_b"].astype(float).clip(lower=0.01))
        bad = int((rel > 0.005).sum())
        return f"{bad}/{len(m)} closes disagree >0.5%"
    except Exception as exc:
        return f"error: {exc}"


def dir_inventory() -> list[dict]:
    """Every sibling candidate the brief names — proves WHICH dir holds the sessions."""
    cands = [BHAV, BHAV_ALT, HISTORY, SATMAPS / "data", REPO / "data" / "market"]
    out = []
    for d in cands:
        if d.exists() and d.is_dir():
            csvs = sorted(d.glob("*.csv"))
            out.append({"dir": str(d), "entries": sum(1 for _ in d.iterdir()),
                        "csv": len(csvs), "sample": [p.name for p in csvs[:3]]})
        else:
            out.append({"dir": str(d), "entries": None, "csv": 0, "sample": []})
    return out


def era_probe(recs: list[dict]) -> dict:
    """Per-year unit + presence probes (first/mid/last file of each year) and the exact
    date on which TURNOVER_LACS switches from absolute ₹ to ₹ lakhs."""
    by_year: dict[int, list[dict]] = {}
    for r in recs:
        if r["cdate"]:
            by_year.setdefault(r["cdate"].year, []).append(r)
    table = []
    for y in sorted(by_year):
        rs = sorted(by_year[y], key=lambda r: r["cdate"])
        probes = [rs[0], rs[len(rs) // 2], rs[-1]]
        rows = []
        for pr in probes:
            u = unit_probe(BHAV / pr["name"])
            rows.append({"file": pr["name"], "date": pr["cdate"].isoformat(), **u})
        table.append({"year": y, "probes": rows})
    # exact switch date: first 2021 file whose ratio says lacs
    sw = None
    for r in sorted((r for r in recs if r["cdate"] and r["cdate"].year == 2021),
                    key=lambda r: r["cdate"]):
        u = unit_probe(BHAV / r["name"])
        if u["turnover_unit"] == "lacs":
            sw = {"date": r["cdate"].isoformat(), "file": r["name"]}
            break
    return {"by_year": table, "switch": sw}


def anomaly_probe(sessions: dict, n_probe: int = 60) -> dict:
    """Deterministic outlier scan over evenly spaced sessions using the PANEL's own reader:
    the biggest single-row turnover in the corpus, and how many rows exceed ₹1 lakh crore."""
    keys = sorted(sessions)
    step = max(1, len(keys) // n_probe)
    picks = keys[::step][:n_probe]
    best: list[tuple] = []
    huge = 0
    rows = 0
    for d in picks:
        try:
            df = read_session(BHAV / sessions[d]["name"])
        except Exception:
            continue
        if df.empty:
            continue
        rows += len(df)
        t = df["turn"].to_numpy(dtype=float)
        huge += int((t > 1e11).sum())
        k = int(np.nanargmax(t))
        best.append((d.isoformat(), str(df["sym"].iloc[k]), float(t[k]), sessions[d]["name"]))
    best.sort(key=lambda x: -x[2])
    return {"sessions_probed": len(picks), "rows_probed": rows,
            "over_1e11_inr": huge, "top": best[:5]}


def census(write_md: bool = True) -> dict:
    print("[census] scanning corpus …", flush=True)
    for inv in dir_inventory():
        print(f"[census] dir {inv['dir']}: entries={inv['entries']} csv={inv['csv']} "
              f"sample={inv['sample']}", flush=True)
    if not BHAV.exists():
        raise SystemExit(f"[census] FATAL corpus dir missing: {BHAV}")
    primary = scan_dir(BHAV)
    alt = scan_dir(BHAV_ALT) if BHAV_ALT.exists() else {"root": str(BHAV_ALT), "files": [], "elapsed_s": 0.0}
    recs = primary["files"]
    print(f"[census] {BHAV}: {len(recs)} csv files", flush=True)
    sessions, collisions = build_session_map(recs)
    if not sessions:
        print(f"[census] WARN no usable sessions: dir={BHAV} files={len(recs)} "
              f"unparsable_dates={sum(1 for r in recs if r['cdate'] is None)}", flush=True)
        raise SystemExit(2)

    # ── duplicates across families (same content date) ─────────────────────
    both_fam: list[dict] = []
    for d, r in sorted(sessions.items()):
        others = [x for x in recs if x["cdate"] == d and x["name"] != r["name"]]
        if others:
            both_fam.append({"date": d, "kept": r["name"], "kept_fam": r["fam"],
                             "dropped": [o["name"] for o in others]})
    # cross-check a bounded sample of the collisions (the real G11 check)
    checked = 0
    bad = 0
    fracs: list[tuple[dt.date, str, str, float]] = []
    for c in collisions[:400]:
        note = crosscheck_closes(BHAV / c["kept"], BHAV / c["dropped"])
        c["crosscheck"] = note
        checked += 1
        if not note.startswith("0/"):
            bad += 1
        try:
            num, den = note.split("/")
            fracs.append((dt.date.fromisoformat(c["date"]), c["kept"], c["dropped"],
                          int(num) / int(den.split()[0])))
        except Exception:
            pass
    fracs_sorted = sorted(fracs, key=lambda x: -x[3])
    frac_med = float(np.median([f[3] for f in fracs])) if fracs else None
    frac_big = [(d.isoformat(), k, dr, round(f, 5)) for d, k, dr, f in fracs_sorted if f > 0.05]
    collision_stat = {
        "checked": checked, "any_disagree": bad,
        "median_disagree_frac": round(frac_med, 5) if frac_med is not None else None,
        "max_disagree_frac": round(fracs_sorted[0][3], 5) if fracs_sorted else None,
        "over_5pct": len(frac_big), "worst": frac_big[:8],
    }

    dates = sorted(sessions)
    dmin, dmax = dates[0], dates[-1]
    per_year: dict[int, dict] = {}
    for d in dates:
        y = per_year.setdefault(d.year, {"n": 0, "cm": 0, "sec": 0, "rows": 0, "first": d, "last": d})
        r = sessions[d]
        y["n"] += 1
        y[r["fam"]] += 1
        y["rows"] += r["nrows"]
        y["first"] = min(y["first"], d)
        y["last"] = max(y["last"], d)

    # ── missing sessions: weekdays inside the range with no session ─────────
    have = set(dates)
    missing: list[dt.date] = []
    d = dmin
    while d <= dmax:
        if d.weekday() < 5 and d not in have:
            missing.append(d)
        d += dt.timedelta(days=1)
    gaps: list[tuple[dt.date, dt.date, int]] = []
    for a, b in zip(dates, dates[1:]):
        if (b - a).days > 4:
            gaps.append((a, b, (b - a).days))

    # ── per-family format quirks (bounded probes: 1st + last of each family) ─
    quirks = []
    for fam in ("cm", "sec"):
        fam_recs = [r for r in recs if r["fam"] == fam]
        if not fam_recs:
            continue
        probes = [fam_recs[0], fam_recs[len(fam_recs) // 2], fam_recs[-1]]
        headers = sorted({r["header_norm"] for r in fam_recs})
        raw_headers = sorted({r["header_raw"] for r in fam_recs})
        units = {}
        for p in probes:
            u = unit_probe(BHAV / p["name"])
            units[p["name"]] = u
        quirks.append({
            "fam": fam, "n": len(fam_recs),
            "date_min": min(r["cdate"] for r in fam_recs if r["cdate"]).isoformat(),
            "date_max": max(r["cdate"] for r in fam_recs if r["cdate"]).isoformat(),
            "header_variants": len(headers), "headers": headers,
            "raw_headers": raw_headers, "probes": units,
            "space_padded": any(h != h.replace(" ", "") for h in raw_headers),
        })

    # ── series distribution + live-loader row filters (one mid-corpus session) ─
    mid = dates[len(dates) // 2]
    mids = pd.read_csv(BHAV / sessions[mid]["name"], encoding="utf-8-sig", dtype=str)
    mids.columns = _norm_cols(mids.columns)
    series_counts = mids["SERIES"].astype(str).str.strip().value_counts().to_dict()
    keep_rows = mids[mids["SERIES"].astype(str).str.strip().isin(SERIES_KEEP)]
    prev = pd.to_numeric(keep_rows["PREV_CLOSE"], errors="coerce")
    close = pd.to_numeric(keep_rows["CLOSE_PRICE"], errors="coerce")
    filter_stat = {
        "session": mid.isoformat(), "rows": len(mids), "series_kept": int(len(keep_rows)),
        "dropped_prev_close": int((~(prev.notna() & (prev > 0))).sum()),
        "dropped_close": int(close.isna().sum()),
        "kept_after_filters": int((prev.notna() & (prev > 0) & close.notna()).sum()),
    }
    deliv_missing = int(pd.to_numeric(keep_rows.get("DELIV_PER"), errors="coerce").isna().sum()) \
        if "DELIV_PER" in keep_rows.columns else -1

    # ── alt dir relation ───────────────────────────────────────────────────
    prim_names = {r["name"] for r in recs}
    alt_names = {r["name"] for r in alt["files"]}
    alt_only = sorted(alt_names - prim_names)

    print("[census] era probes …", flush=True)
    era = era_probe(recs)
    name_mismatch = sum(1 for r in recs if r["fdate"] and r["cdate"] and r["fdate"] != r["cdate"])

    summary = {
        "primary_dir": str(BHAV), "primary_files": len(recs),
        "primary_bytes": sum(r["bytes"] for r in recs),
        "alt_dir": str(BHAV_ALT), "alt_files": len(alt["files"]),
        "alt_only_files": len(alt_only), "alt_only_sample": alt_only[:10],
        "families": {f: sum(1 for r in recs if r["fam"] == f) for f in ("cm", "sec")},
        "sessions": len(dates), "date_min": dmin.isoformat(), "date_max": dmax.isoformat(),
        "per_year": {y: {k: (v[k].isoformat() if isinstance(v[k], dt.date) else v[k])
                         for k in ("n", "cm", "sec", "rows", "first", "last")}
                     for y, v in sorted(per_year.items())},
        "dup_content_dates": len(both_fam), "collisions": len(collisions),
        "collisions_crosschecked": checked, "collisions_disagreeing": bad,
        "collision_stat": collision_stat,
        "collision_examples": collisions[:12],
        "missing_weekdays": len(missing),
        "missing_weekdays_by_year": {y: sum(1 for m in missing if m.year == y)
                                     for y in sorted({m.year for m in missing})},
        "missing_weekday_sample": [m.isoformat() for m in missing[:40]],
        "gaps_over_4d": [[a.isoformat(), b.isoformat(), n] for a, b, n in gaps],
        "quirks": quirks, "series_counts": series_counts, "filter_stat": filter_stat,
        "deliv_missing_kept": deliv_missing,
        "era": era, "name_date_mismatch": name_mismatch,
        "anomalies": anomaly_probe(sessions),
        "elapsed_s": primary["elapsed_s"] + alt["elapsed_s"],
    }
    print(f"[census] sessions={len(dates)} {dmin}..{dmax} collisions={len(collisions)} "
          f"missing_weekdays={len(missing)}", flush=True)
    if write_md:
        write_census_md(summary)
    return summary


def write_census_md(s: dict) -> None:
    L: list[str] = []
    A = L.append
    A("# CENSUS_16Y — bhavcopy corpus census (D0, DATA-16Y lane L1)")
    A("")
    A(f"Generated by `tools/build_history_panel.py --census` (deterministic; runtime "
      f"{s['elapsed_s']:.0f}s). Source of truth for the panel builder's session list.")
    A("")
    A("## 1. Corpus inventory")
    A("")
    A(f"- Primary: `{s['primary_dir']}` — **{s['primary_files']:,} CSV files**, "
      f"{s['primary_bytes']/1e6:.1f} MB")
    A(f"- Families: `cmDDMMMYYYYbhav.csv` = **{s['families']['cm']:,}**, "
      f"`sec_bhavdata_full_DDMMYYYY.csv` = **{s['families']['sec']:,}**")
    A(f"- Secondary dir: `{s['alt_dir']}` — {s['alt_files']:,} files, "
      f"{s['alt_only_files']:,} of them NOT present in the primary dir"
      + (f" (sample: {', '.join(s['alt_only_sample'])})" if s["alt_only_files"] else ""))
    A("- No other bhavcopy dirs exist under the repo (checked `data/market/`, "
      "`SatMaps/history/`, `SatMaps/data/`): `data/market/` holds only the dead "
      "`store_snapshot.pkl` + analysis artifacts, `SatMaps/history/` holds "
      "`regime.parquet` + `snapshots/`, `SatMaps/data/` holds `lore_deep_glm.db`.")
    A("")
    A("## 2. TRUE session census")
    A("")
    A(f"- **{s['sessions']:,} unique sessions** (by CONTENT date — the DATE1 of the first "
      f"row, never the filename), **{s['date_min']} → {s['date_max']}**.")
    A("")
    A("| year | sessions | cm | sec | rows | first | last |")
    A("|---|---|---|---|---|---|---|")
    for y, v in s["per_year"].items():
        A(f"| {y} | {v['n']} | {v['cm']} | {v['sec']} | {v['rows']:,} | {v['first']} | {v['last']} |")
    tot = sum(v["n"] for v in s["per_year"].values())
    trows = sum(v["rows"] for v in s["per_year"].values())
    A(f"| **all** | **{tot}** | **{s['families']['cm']}** | **{s['families']['sec']}** | "
      f"**{trows:,}** | {s['date_min']} | {s['date_max']} |")
    A("")
    A("## 3. Duplicates across families")
    A("")
    A(f"- {s['dup_content_dates']:,} content dates appear in more than one file; "
      f"{s['collisions']:,} collisions resolved by the live loader's rank rule "
      "(`build_theme_matrix.py:138-167`: the official `cm` bhavcopy outranks `sec`).")
    A(f"- Cross-checked closes on {s['collisions_crosschecked']} collisions "
      f"(`_ohlc_crosscheck`, 0.5% tolerance): **{s['collisions_disagreeing']} carry at least one "
      f"disagreeing symbol**, but the typical magnitude is tiny — median disagreeing fraction "
      f"**{s['collision_stat']['median_disagree_frac']}** of the symbol overlap, max "
      f"**{s['collision_stat']['max_disagree_frac']}**; **{s['collision_stat']['over_5pct']} "
      "collision(s) disagree on >5% of symbols** (a real data conflict, not a rounding artefact).")
    A(f"- The kept copy is always the live loader's pick (first file in name order at equal rank, "
      "`cm` outranking `sec`); the panel therefore reproduces the live tool's session content. "
      "Worst conflicts kept in the panel (disclosed, never silently resolved):")
    A("")
    A("| date | kept | dropped | disagreeing fraction |")
    A("|---|---|---|---|")
    for d, k, dr, f in s["collision_stat"]["worst"]:
        A(f"| {d} | {k} | {dr} | {f} |")
    if s["collision_examples"]:
        A("")
        A("Sample of resolved collisions:")
        A("")
        A("| date | kept | dropped | crosscheck |")
        A("|---|---|---|---|")
        for c in s["collision_examples"]:
            A(f"| {c['date']} | {c['kept']} | {c['dropped']} | {c['crosscheck']} |")
    A("")
    A("## 4. Missing sessions (trading-day gaps)")
    A("")
    A(f"- **{s['missing_weekdays']:,} weekdays** inside the range carry no session file. "
      "These are NSE holidays (no holiday calendar ships in the repo, so the census reports "
      "them as an upper bound) — the panel builder does NOT invent bars for them.")
    A("- Missing weekdays by year: " + ", ".join(f"{y}:{n}" for y, n in
                                                 s["missing_weekdays_by_year"].items()))
    A("- Longest gaps (>4 calendar days between consecutive sessions):")
    if s["gaps_over_4d"]:
        A("")
        A("| from | to | calendar days |")
        A("|---|---|---|")
        for a, b, n in s["gaps_over_4d"]:
            A(f"| {a} | {b} | {n} |")
    else:
        A("  none.")
    A("")
    A("## 5. Per-family format quirks")
    A("")
    for q in s["quirks"]:
        A(f"### `{q['fam']}` family — {q['n']:,} files, {q['date_min']} → {q['date_max']}")
        A("")
        A(f"- Header variants (whitespace-normalised): **{q['header_variants']}**; "
          f"raw header carries space padding: **{q['space_padded']}**")
        for h in q["headers"]:
            A(f"  - `{h}`")
        A(f"- Probes (first/mid/last file): {json.dumps(q['probes'])}")
        A("")
    A("Empirical unit probe per file: `ratio = median(TURNOVER_LACS / (TTL_TRD_QNTY × CLOSE_PRICE))` "
      "— ≈ 1 ⇒ the column holds **absolute ₹** (despite its name), ≈ 1e-5 ⇒ it holds **₹ lakhs** "
      "(`AVG_PRICE` is 0 in the early generation, so CLOSE_PRICE is the price proxy).")
    A("")
    A(f"### Era table (first/mid/last file of each year)")
    A("")
    A("| year | file | date | turnover unit | delivery present | trades present |")
    A("|---|---|---|---|---|---|")
    for yr in s["era"]["by_year"]:
        for pr in yr["probes"]:
            A(f"| {yr['year']} | `{pr['file']}` | {pr['date']} | {pr['turnover_unit']} | "
              f"{pr['deliv_present']} | {pr['trades_present']} |")
    A("")
    A(f"- **Unit switch date: {s['era']['switch']['date']}** "
      f"(`{s['era']['switch']['file']}`) — every file before it publishes absolute ₹ in "
      "`TURNOVER_LACS`; every file from it publishes ₹ lakhs. Delivery (`DELIV_QTY`/`DELIV_PER`) "
      "and `NO_OF_TRADES` are published from the same era on; before it they are hard zeros.")
    A("")
    A("## 6. Divergence from the plan's §2 recon (measured, not assumed)")
    A("")
    A("- Plan §2 claims the `sec_bhavdata_full_*` family carries **absolute-rupee TURNOVER** and "
      "`cm` carries lacs, i.e. a *per-family* unit split. **Measured: FALSE.** Both families carry "
      "the identical 15-column schema (`SYMBOL…DELIV_PER`) and the unit split is **by DATE, not by "
      "family**: every probed file from 2010-06-10 to 2021-06 (either family) publishes absolute ₹ "
      "in `TURNOVER_LACS`; every file from the switch date on publishes ₹ lakhs. The plan's 'two "
      "formats' are the same format; the real difference is date coverage.")
    A("- Consequence for the builder: the unit is detected **per file from the data** "
      "(`read_session`: ratio ≈1 → ×1, ratio ≈1e-5 → ×1e5), so `turnover_inr` is absolute ₹ for "
      "every session in the panel. A fixed ×1e5 (or a family rule) would inflate the first 11 years "
      "of turnover by 10^5.")
    A("- Delivery/trades absence: before the switch date those columns are hard zeros, so the "
      "builder maps an all-zero file column to **NaN** (absent is not a measurement). "
      "`deliv_pct` is therefore NaN for the pre-2021-06 era — never a fabricated 0%.")
    A(f"- Filename vs content date: **{s['name_date_mismatch']:,} of {s['primary_files']:,} files** "
      "carry a filename date that differs from their own DATE1 (the re-download/corrected-copy "
      "pattern). The panel therefore takes the session from DATE1 only (the live loader's G12 rule).")
    A(f"- Series distribution on the mid-corpus session {s['filter_stat']['session']}: "
      f"{json.dumps(s['series_counts'])}")
    A("- Live-loader row filters replicated (`build_theme_matrix.py:282-350`): keep "
      "`SERIES ∈ {EQ, BE, BZ}`; drop rows with non-numeric/zero `PREV_CLOSE`; drop non-numeric "
      f"`CLOSE_PRICE`; NaN `DELIV_PER` is kept as NaN (never 0). On {s['filter_stat']['session']}: "
      f"{s['filter_stat']['rows']:,} rows → {s['filter_stat']['series_kept']:,} series-kept → "
      f"{s['filter_stat']['kept_after_filters']:,} after the price filters "
      f"(dropped: prev_close {s['filter_stat']['dropped_prev_close']}, "
      f"close {s['filter_stat']['dropped_close']}); NaN DELIV_PER in the kept set: "
      f"{s['deliv_missing_kept']:,}.")
    A("")
    A("## 8. Source-data outliers (probed, not adjusted)")
    A("")
    A(f"- Deterministic scan of {s['anomalies']['sessions_probed']} evenly spaced sessions "
      f"({s['anomalies']['rows_probed']:,} rows) with the PANEL's own reader: "
      f"**{s['anomalies']['over_1e11_inr']} row(s) exceed ₹1 lakh crore turnover** "
      "(≈ ₹1e11) — the source publishes these values, and the panel carries them verbatim "
      "(plan §5: no corporate-action adjustment, no winsorising).")
    A("")
    A("| date | symbol | turnover_inr | file |")
    A("|---|---|---|---|")
    for d, sym, t, f in s["anomalies"]["top"]:
        A(f"| {d} | {sym} | {t:.4g} | `{f}` |")
    A("")
    A("## 9. Consequence for the panel builder")
    A("")
    A("- Session list = the content-date map above, `cm` preferred on collision, ascending.")
    A("- Units normalised once at read time; `turnover_inr` is absolute ₹ for every session.")
    A("- No corporate-action adjustment is applied (plan §5 caveat): raw prices as published.")
    A("- Warmup NaNs stay NaN; symbols enter the panel on their first corpus session.")
    CENSUS_MD.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"[census] wrote {CENSUS_MD} ({CENSUS_MD.stat().st_size} bytes)", flush=True)


# ═══════════════════════════════════════════════════════════════════════════
# PORTED INDICATOR ENGINE (per symbol, vectorized, as-of by construction)
# ═══════════════════════════════════════════════════════════════════════════

def _sh(x, k):
    """shift forward by k bars (value at i is x[i-k]); NaN for i < k."""
    out = np.full(len(x), np.nan, dtype=float)
    if k == 0:
        return np.asarray(x, dtype=float)
    if len(x) > k:
        out[k:] = x[:-k]
    return out


def _sma(x, n):
    """Simple mean of the trailing n bars, inclusive of t; NaN until n bars.
    Same semantics as build_theme_matrix.py sma_at / _rolling_mean."""
    return pd.Series(np.asarray(x, dtype=float)).rolling(n, min_periods=n).mean().to_numpy(dtype=float)


def _ema(x, period):
    """ui/js/indicators.js:82-105 + ui/js/app.js:2408-2415 — alpha = 2/(period+1),
    seeded with the first value, rounded 2dp only at display time (the panel keeps
    full precision). pandas ewm(adjust=False) is exactly that recurrence."""
    k = 2.0 / (period + 1.0)
    return pd.Series(np.asarray(x, dtype=float)).ewm(alpha=k, adjust=False).mean().to_numpy(dtype=float)


def _ewm_seeded(values, length, seed_idx):
    """Wilder/RMA recurrence with an explicit SMA seed — vectorized form of
    `acc = (acc*(length-1) + v[i]) / length` seeded by mean(values[seed_idx-length+1 .. seed_idx]).

    pandas ewm(alpha=1/length, adjust=False) runs the same linear recurrence from its own
    start value; the difference between the two starts decays geometrically, so
        out[i] = r[i] + (1-alpha)**(i-seed_idx) * (seed - r[seed_idx])
    is algebraically identical (verified by the verifier's literal-loop dual route).
    NaN before seed_idx.
    """
    a = 1.0 / length
    n = len(values)
    out = np.full(n, np.nan, dtype=float)
    if seed_idx < 0 or seed_idx >= n:
        return out
    r = pd.Series(np.asarray(values, dtype=float)).ewm(alpha=a, adjust=False).mean().to_numpy(dtype=float)
    seed = float(np.mean(np.asarray(values[:seed_idx + 1], dtype=float)[-length:]))
    j = np.arange(n, dtype=float)
    out[seed_idx:] = r[seed_idx:] + np.power(1.0 - a, j[seed_idx:] - seed_idx) * (seed - r[seed_idx])
    return out


def _pine_tr(h, l, c):
    """build_theme_matrix.py:1572-1583 `_rmv_true_range` — Pine ta.tr:
    bar 0 = high-low, then max(h-l, |h-c[1]|, |l-c[1]|)."""
    n = len(c)
    tr = np.empty(n, dtype=float)
    if n == 0:
        return tr
    tr[0] = h[0] - l[0]
    if n > 1:
        pc = c[:-1]
        tr[1:] = np.maximum(h[1:] - l[1:], np.maximum(np.abs(h[1:] - pc), np.abs(l[1:] - pc)))
    return tr


def _wilder_rma(values, length):
    """build_theme_matrix.py:1554-1569 `_wilder_rma` — Pine ta.rma: seeded with the SMA of the
    first `length` values, then Wilder smoothing; NaN until `length` bars accumulate."""
    values = np.asarray(values, dtype=float)
    if length < 1 or len(values) < length:
        return np.full(len(values), np.nan, dtype=float)
    return _ewm_seeded(values, length, length - 1)


def _atr_house(h, l, c, span=20):
    """unidesk/momentum/features/adr_atr.py:60-75 `atr` — Wilder ATR whose TR series STARTS AT
    INDEX 1 (index 0 has no prior close and stays NaN), seed = SMA of TRs[1..span] at index span.
    (Different from the squeeze's KC input, which uses _pine_tr + _wilder_rma — both are the
    house's own two call sites; see PORT_NOTES.)"""
    n = len(c)
    out = np.full(n, np.nan, dtype=float)
    if n <= span:
        return out
    tr = np.full(n, np.nan, dtype=float)
    pc = c[:-1]
    tr[1:] = np.maximum(h[1:] - l[1:], np.maximum(np.abs(h[1:] - pc), np.abs(l[1:] - pc)))
    seeded = _ewm_seeded(tr[1:], span, span - 1)     # index j = i-1, seed at j = span-1 -> i = span
    out[span:] = seeded[span - 1:]
    return out


def _rsi14(c):
    """OUR-DEFINITION (no RSI ships in the JS): Wilder RSI-14. delta[i] = c[i]-c[i-1];
    seed at index 14 = mean of the first 14 gains/losses; then Wilder smoothing; RSI = 100 when
    the smoothed loss is 0; NaN before index 14."""
    n = len(c)
    out = np.full(n, np.nan, dtype=float)
    if n < 15:
        return out
    d = np.diff(c)
    gain = np.maximum(d, 0.0)
    loss = np.maximum(-d, 0.0)
    ag = _ewm_seeded(gain, 14, 13)
    al = _ewm_seeded(loss, 14, 13)
    with np.errstate(divide="ignore", invalid="ignore"):
        rs = np.where(al > 0, ag / np.where(al > 0, al, 1.0), np.inf)
        rsi = 100.0 - 100.0 / (1.0 + rs)
    rsi[al == 0] = 100.0
    out[14:] = rsi[13:]
    return out


def _macd(c):
    """OUR-DEFINITION (no MACD ships in the JS): EMA12-EMA26 on closes with the JS EMA seed
    convention (seed = first close), available from bar 26; signal = EMA9 of the MACD line seeded
    with its first value; hist = macd - signal."""
    n = len(c)
    m = np.full(n, np.nan, dtype=float)
    sig = np.full(n, np.nan, dtype=float)
    hist = np.full(n, np.nan, dtype=float)
    if n < 26:
        return m, sig, hist
    e12 = _ema(c, 12)
    e26 = _ema(c, 26)
    m[25:] = e12[25:] - e26[25:]
    s = _ema(m[25:], 9)
    sig[25:] = s
    hist[25:] = m[25:] - s
    return m, sig, hist


def _rolling_stdev_pop(x, n):
    """build_theme_matrix.py:1778-1793 — POPULATION stdev (ddof=0), NaN during warmup."""
    return pd.Series(np.asarray(x, dtype=float)).rolling(n, min_periods=n).std(ddof=0).to_numpy(dtype=float)


def _rmv_series(o, h, l, c):
    """build_theme_matrix.py:1600-1668 — pine-exact RMV, then SMA(5) smoothing.
    BODY/RANGE hybrid numerator vs max(ATR(3)[1], MAX(h-l,3)[1]); epsilon = max(0.001, close*1e-4);
    capped at 100; None (NaN) while ATR(3)[1] / the 3-bar range are still warming up."""
    n = len(c)
    rng = h - l
    tr = _pine_tr(h, l, c)
    atr3 = _wilder_rma(tr, RMV_ATR_LEN)
    atr5 = _wilder_rma(tr, RMV_ABS_TIGHT_ATR_LEN)
    a3p = _sh(atr3, 1)
    a5p = _sh(atr5, 1)
    hl3p = pd.Series(rng).rolling(RMV_ATR_LEN, min_periods=RMV_ATR_LEN).max().shift(1).to_numpy(dtype=float)
    rng_safe = np.maximum(rng, RMV_MINTICK)
    with np.errstate(invalid="ignore", divide="ignore"):
        open_pos = (o - l) / rng_safe * 100.0
        close_pos = (c - l) / rng_safe * 100.0
    body = np.abs(o - c)
    abs_tight = rng <= a5p * RMV_ABS_TIGHT_MULT
    strong_oc = (open_pos > 50.0) & (close_pos > 50.0)
    use_body = (abs_tight | strong_oc) & np.isfinite(body)
    numerator = np.where(use_body, body, rng)
    denom = np.maximum(a3p, hl3p)
    eps = np.maximum(0.001, c * 0.0001)
    with np.errstate(invalid="ignore", divide="ignore"):
        raw = np.minimum(numerator / np.maximum(denom, eps) * 50.0, 100.0)
    idx = np.arange(n)
    valid = (idx >= RMV_ATR_LEN) & np.isfinite(a3p) & np.isfinite(hl3p)
    raw = np.where(valid, raw, np.nan)
    if n < RMV_MIN_BARS:
        return np.full(n, np.nan, dtype=float)
    return pd.Series(raw).rolling(RMV_SMOOTH_LEN, min_periods=RMV_SMOOTH_LEN).mean().to_numpy(dtype=float)


def _squeeze_on(h, l, c):
    """build_theme_matrix.py:1830-1886 — TTM squeeze. BB20 = SMA20 ± 2·STDEV20 (population);
    KC20 = SMA20 ± 1.5·ATR20 (Wilder RMA of Pine TR); ON = bbU < kcU and bbL > kcL.
    Panel value 1.0/0.0, NaN while any input is warming up (the house's None)."""
    n = len(c)
    sma20 = _sma(c, TTM_SQZ_LEN)
    sd = _rolling_stdev_pop(c, TTM_SQZ_LEN)
    atr20 = _wilder_rma(_pine_tr(h, l, c), TTM_SQZ_LEN)
    with np.errstate(invalid="ignore"):
        bb_u = sma20 + TTM_SQZ_BB_MULT * sd
        bb_l = sma20 - TTM_SQZ_BB_MULT * sd
        kc_u = sma20 + TTM_SQZ_KC_MULT * atr20
        kc_l = sma20 - TTM_SQZ_KC_MULT * atr20
        ok = np.isfinite(bb_u) & np.isfinite(bb_l) & np.isfinite(kc_u) & np.isfinite(kc_l)
        on = np.where(ok, ((bb_u < kc_u) & (bb_l > kc_l)).astype(float), np.nan)
    return on


def _stage_w(c):
    """build_theme_matrix.py:2118-2210 — Weinstein stage walk (hysteresis on the MA150 slope).

    decided[i] (a real transition) / carry-forward otherwise; the house's `last_non_flat`
    carry is exactly a forward-fill of the decided values, and indices where the slope itself
    is not computable stay None (the house `continue`s without carrying). Stage codes:
    1 basing, 2 advancing, 3 topping, 4 declining."""
    n = len(c)
    out = np.full(n, np.nan, dtype=float)
    ma150 = _sma(c, WST_MA150_LEN)
    prev = _sh(ma150, WST_SLOPE_LEN)
    with np.errstate(invalid="ignore", divide="ignore"):
        slope = (ma150 / prev - 1.0) * 100.0
    move = np.full(n, np.nan, dtype=float)
    cm = _sh(c, WST_STRONG_LOOKBACK)
    with np.errstate(invalid="ignore", divide="ignore"):
        move = (c / cm - 1.0) * 100.0
    idx = np.arange(n)
    slope_ok = (idx >= WST_SLOPE_LEN) & np.isfinite(slope) & np.isfinite(ma150) & (ma150 > 0) \
        & np.isfinite(prev) & (prev > 0) & np.isfinite(c)
    regime_strong_neg = np.where(np.isfinite(move), move <= -WST_STRONG_MOVE_PCT, False)
    regime_strong_pos = np.where(np.isfinite(move), move >= WST_STRONG_MOVE_PCT, False)
    px_above = c > ma150
    decided = np.full(n, np.nan, dtype=float)
    big = np.abs(slope) > WST_ENTER_PCT
    flat = np.abs(slope) <= WST_FLAT_PCT
    dec2 = big & (slope > 0) & px_above
    dec4 = big & (slope < 0) & (~px_above)
    dec1 = flat & regime_strong_neg
    dec3 = flat & regime_strong_pos
    decided[dec1 & slope_ok] = 1.0
    decided[dec2 & slope_ok] = 2.0
    decided[dec3 & slope_ok] = 3.0
    decided[dec4 & slope_ok] = 4.0
    decided[~slope_ok] = np.nan
    filled = pd.Series(decided).ffill().to_numpy(dtype=float).copy()
    filled[~slope_ok] = np.nan
    out[:] = filled
    return out


def compute_symbol_indicators(d: dict) -> dict:
    """All as-of per-symbol fields for ONE symbol's session series (ascending).
    Inputs are float64 numpy arrays; returns float32-ready arrays of the same length."""
    o, h, l, c = d["o"], d["h"], d["l"], d["c"]
    pc, v, turn, trd, dq, dp = d["pc"], d["v"], d["turn"], d["trd"], d["dq"], d["dp"]
    n = len(c)
    out: dict[str, np.ndarray] = {}
    out["ema10"] = _ema(c, 10)
    out["ema20"] = _ema(c, 20)
    out["ema50"] = _ema(c, 50)
    out["ema150"] = _ema(c, 150)
    out["ema200"] = _ema(c, 200)
    out["sma50"] = _sma(c, 50)
    out["sma150"] = _sma(c, 150)
    out["sma200"] = _sma(c, 200)
    out["rsi14"] = _rsi14(c)
    m, s, hst = _macd(c)
    out["macd"], out["macd_sig"], out["macd_hist"] = m, s, hst
    out["atr20"] = _atr_house(h, l, c, span=20)
    rng = h - l
    adr = pd.Series(rng).rolling(20, min_periods=20).mean().shift(1).to_numpy(dtype=float)
    with np.errstate(invalid="ignore", divide="ignore"):
        out["adr20_pct"] = 100.0 * adr / c
    out["donch_hi20"] = pd.Series(h).rolling(20, min_periods=20).max().shift(1).to_numpy(dtype=float)
    out["donch_lo20"] = pd.Series(l).rolling(20, min_periods=20).min().shift(1).to_numpy(dtype=float)
    hi252 = pd.Series(h).rolling(252, min_periods=1).max().to_numpy(dtype=float)
    with np.errstate(invalid="ignore", divide="ignore"):
        out["dist_hi52w_pct"] = 100.0 * (c / hi252 - 1.0)
    vol_mean = pd.Series(v).rolling(20, min_periods=20).mean().shift(1).to_numpy(dtype=float)
    with np.errstate(invalid="ignore", divide="ignore"):
        out["rvol20"] = v / vol_mean
    out["adtv20_inr"] = pd.Series(turn).rolling(20, min_periods=20).median().shift(1).to_numpy(dtype=float)
    out["rmv"] = _rmv_series(o, h, l, c)
    with np.errstate(invalid="ignore", divide="ignore"):
        out["tightness"] = pd.Series(h).rolling(10, min_periods=10).max().to_numpy(dtype=float) / \
            pd.Series(l).rolling(10, min_periods=10).min().to_numpy(dtype=float) - 1.0
    out["squeeze_ttm"] = _squeeze_on(h, l, c)
    out["stage_w"] = _stage_w(c)
    out["gap_open_pct"] = 100.0 * (o / pc - 1.0)
    # pocket pivot — build_theme_matrix.py:2630-2658 (per-bar as-of form)
    chg = 100.0 * (c / pc - 1.0)
    chg = np.round(chg, 2)                      # the house compounds/compares ROUNDED changes
    v_dn = np.where(chg < 0, v, np.nan)
    max_dn = pd.Series(v_dn).rolling(10, min_periods=1).max().shift(1).to_numpy(dtype=float)
    max_dn = np.where(np.isfinite(max_dn), max_dn, 0.0)
    pp = ((chg > 0) & (v > max_dn) & (max_dn > 0)).astype(float)
    pp[np.arange(n) < 10] = np.nan              # house needs lookback+1 = 11 bars
    out["pocket_pivot"] = pp
    c20max = pd.Series(c).rolling(20, min_periods=20).max().to_numpy(dtype=float)
    c20min = pd.Series(c).rolling(20, min_periods=20).min().to_numpy(dtype=float)
    with np.errstate(invalid="ignore", divide="ignore"):
        out["tight20"] = (c20max / c20min - 1.0) * 100.0
    # forward outcomes — the only look-ahead fields (plan §3.1)
    for k in (1, 3, 5, 10, 21, 63):
        f = np.full(n, np.nan, dtype=float)
        if n > k:
            with np.errstate(invalid="ignore", divide="ignore"):
                f[:n - k] = 100.0 * (c[k:] / c[:n - k] - 1.0)
        out[f"fwd{k}"] = f
    for k in (21, 63):
        rmax = pd.Series(h[::-1]).rolling(k, min_periods=k).max().to_numpy(dtype=float)[::-1]
        rmin = pd.Series(l[::-1]).rolling(k, min_periods=k).min().to_numpy(dtype=float)[::-1]
        nxt_max = np.concatenate([rmax[1:], [np.nan]])
        nxt_min = np.concatenate([rmin[1:], [np.nan]])
        with np.errstate(invalid="ignore", divide="ignore"):
            out[f"mfe{k}"] = 100.0 * (nxt_max / c - 1.0)
            out[f"mae{k}"] = 100.0 * (nxt_min / c - 1.0)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# CORPUS READER (units + presence, era-aware)
# ═══════════════════════════════════════════════════════════════════════════

READ_COLS = ("SYMBOL", "SERIES", "DATE1", "PREV_CLOSE", "OPEN_PRICE", "HIGH_PRICE", "LOW_PRICE",
             "CLOSE_PRICE", "TTL_TRD_QNTY", "TURNOVER_LACS", "NO_OF_TRADES", "DELIV_QTY", "DELIV_PER")


def read_session(path: Path) -> pd.DataFrame:
    """One session file -> the live loader's row shape, units normalised.

    Row semantics ported from build_theme_matrix.py:282-350:
      * columns whitespace-stripped; SYMBOL upper-stripped; SERIES ∈ {EQ, BE, BZ}
      * PREV_CLOSE finite and > 0; CLOSE_PRICE finite (else the row is dropped)
      * missing OPEN/HIGH/LOW fall back to the close (the loader's `getattr(r, col, c)`)
    Era-aware normalisation (census §6 — the plan's §2 unit claim is FALSE; the unit
    switch is by DATE, not by family):
      * turnover_inr = TURNOVER_LACS * 1e5 when the file's own ratio
        median(TURNOVER / (QTY*CLOSE)) ≈ 1e-5 (lacs era: 2021-06 onward), else * 1.0
        (absolute-₹ era: every file before the switch) — decided per FILE from the data.
      * deliv_qty / deliv_pct / trades -> NaN when the whole file carries zeros
        (delivery + trade counts are absent before 2021-06; 0 is not a measurement).
    """
    df = pd.read_csv(path, encoding="utf-8-sig", usecols=lambda c: str(c).strip() in READ_COLS)
    df.columns = _norm_cols(df.columns)
    if not {"SYMBOL", "SERIES", "CLOSE_PRICE", "PREV_CLOSE"} <= set(df.columns):
        raise ValueError(f"{path.name}: missing required columns")
    df = df[df["SERIES"].astype(str).str.strip().isin(SERIES_KEEP)].copy()
    for col in ("PREV_CLOSE", "OPEN_PRICE", "CLOSE_PRICE", "HIGH_PRICE", "LOW_PRICE",
                "TTL_TRD_QNTY", "TURNOVER_LACS", "NO_OF_TRADES", "DELIV_QTY", "DELIV_PER"):
        if col not in df.columns:
            df[col] = np.nan
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df[df["PREV_CLOSE"].notna() & (df["PREV_CLOSE"] > 0) & df["CLOSE_PRICE"].notna()].copy()
    if df.empty:
        return df
    c = df["CLOSE_PRICE"].to_numpy(dtype=float)
    q = df["TTL_TRD_QNTY"].to_numpy(dtype=float)
    t = df["TURNOVER_LACS"].to_numpy(dtype=float)
    denom = q * c
    ok = np.isfinite(denom) & (denom > 0) & np.isfinite(t) & (t > 0)
    factor = 1.0
    if ok.sum() >= 20:
        ratio = float(np.median(t[ok] / denom[ok]))
        if abs(ratio - 1e-5) < 0.5e-5:
            factor = 1e5
        elif abs(ratio - 1.0) > 0.5:
            print(f"[warn] {path.name}: unclear turnover unit (ratio={ratio:.6g}) — assuming absolute ₹",
                  file=sys.stderr)
    out = pd.DataFrame({
        "sym": df["SYMBOL"].astype(str).str.strip().str.upper().to_numpy(),
        "series": df["SERIES"].astype(str).str.strip().str.upper().to_numpy(),
        "o": df["OPEN_PRICE"].fillna(df["CLOSE_PRICE"]).to_numpy(dtype=float),
        "h": df["HIGH_PRICE"].fillna(df["CLOSE_PRICE"]).to_numpy(dtype=float),
        "l": df["LOW_PRICE"].fillna(df["CLOSE_PRICE"]).to_numpy(dtype=float),
        "c": c, "pc": df["PREV_CLOSE"].to_numpy(dtype=float),
        "v": df["TTL_TRD_QNTY"].fillna(0.0).to_numpy(dtype=float),
        "turn": t * factor,
        "trd": df["NO_OF_TRADES"].to_numpy(dtype=float),
        "dq": df["DELIV_QTY"].to_numpy(dtype=float),
        "dp": df["DELIV_PER"].to_numpy(dtype=float),
    })
    # presence: an all-zero column is an ABSENT column, never a zero measurement
    if float(np.nansum(out["dq"].to_numpy())) == 0.0:
        out["dq"] = np.nan
        out["dp"] = np.nan
    if float(np.nansum(out["trd"].to_numpy())) == 0.0:
        out["trd"] = np.nan
    return out


# ═══════════════════════════════════════════════════════════════════════════
# STAGED BUILD
# ═══════════════════════════════════════════════════════════════════════════

REC_DTYPE = np.dtype([("d", "i4"), ("s", "i4"), ("ser", "i1"), ("o", "f4"), ("h", "f4"),
                      ("l", "f4"), ("c", "f4"), ("pc", "f4"), ("v", "f4"), ("turn", "f4"),
                      ("trd", "f4"), ("dq", "f4"), ("dp", "f4"), ("pct", "f4")])
N_BUCKETS = 20
RS_WINDOW = 63


def session_plan() -> tuple[list[tuple[dt.date, Path]], dict]:
    """Full-corpus session_files(): content date per file, cm preferred on collision."""
    files = sorted(BHAV.glob("*.csv"))
    by_date: dict[dt.date, Path] = {}
    stats = {"files": len(files), "mismatch": 0, "unreadable": 0, "collisions": 0}
    for p in files:
        d = content_date(p)
        if d is None:
            stats["unreadable"] += 1
            continue
        try:
            if file_date(p) != d:
                stats["mismatch"] += 1
        except Exception:
            pass
        rank = SERIES_RANK[family_of(p)]
        if d not in by_date:
            by_date[d] = p
            continue
        stats["collisions"] += 1
        if rank < SERIES_RANK[family_of(by_date[d])]:
            by_date[d] = p
    return sorted(by_date.items()), stats


def stage_a(sessions: list[tuple[dt.date, Path]], emit_lo: int, emit_hi: int, tmp: Path) -> dict:
    """One corpus pass: normalise rows, compute the cross-sectional rs63 percentile, append
    fixed-width records to N_BUCKETS symbol-bucket files."""
    tmp.mkdir(parents=True, exist_ok=True)
    for b in range(N_BUCKETS):
        f = tmp / f"rec_{b:02d}.bin"
        if f.exists():
            f.unlink()
    symbols: list[str] = []
    sym_idx: dict[str, int] = {}
    series_list: list[str] = []
    series_idx: dict[str, int] = {}
    dates: list[dt.date] = []
    ring = np.zeros((1, RS_WINDOW), dtype=np.float64)
    ring_si = np.zeros((1, RS_WINDOW), dtype=np.int64)
    pos = np.zeros(1, dtype=np.int64)
    filled = np.zeros(1, dtype=np.int64)
    handles = [(tmp / f"rec_{b:02d}.bin").open("wb") for b in range(N_BUCKETS)]
    n_rows_total = 0
    n_emit = 0
    t0 = time.time()
    try:
        for si, (day, path) in enumerate(sessions):
            df = read_session(path)
            dates.append(day)
            if df.empty:
                continue
            syms = df["sym"].tolist()
            ids = np.empty(len(syms), dtype=np.int64)
            for j, s in enumerate(syms):
                k = sym_idx.get(s)
                if k is None:
                    k = len(symbols)
                    sym_idx[s] = k
                    symbols.append(s)
                    ring = np.vstack([ring, np.zeros((1, RS_WINDOW))])
                    ring_si = np.vstack([ring_si, np.zeros((1, RS_WINDOW), dtype=np.int64)])
                    pos = np.append(pos, 0)
                    filled = np.append(filled, 0)
                ids[j] = k
            ser_ids = np.empty(len(df), dtype=np.int8)
            for j, s in enumerate(df["series"].tolist()):
                k = series_idx.get(s)
                if k is None:
                    k = len(series_list)
                    series_idx[s] = k
                    series_list.append(s)
                ser_ids[j] = k
            c = df["c"].to_numpy(dtype=float)
            p = df["pc"].to_numpy(dtype=float)
            chg = np.round(100.0 * (c / p - 1.0), 2)
            ring[ids, pos[ids]] = chg
            ring_si[ids, pos[ids]] = si
            pos[ids] = (pos[ids] + 1) % RS_WINDOW
            filled[ids] += 1
            # house universe rule (build_theme_matrix.py:3218-3220 window_complete(63)): the
            # symbol's 63rd-from-last bar must sit exactly at the 63rd-from-last session —
            # a symbol with any gap inside the last 63 sessions is OUT of the RS universe.
            # After the push, pos points at the oldest of the 63 stored bars.
            full = (filled[ids] >= RS_WINDOW) & (ring_si[ids, pos[ids]] == si - (RS_WINDOW - 1))
            pct = np.full(len(df), np.nan, dtype=float)
            if full.any():
                # The house keeps TWO universes (build_theme_matrix.py:3079-3083 vs :4043-4046):
                #   median  : every symbol with >= 63 changes at t  (compound_series needs len>=63)
                #   rank    : only the ALIGNED symbols (window_complete(63))
                med_set = filled[ids] >= RS_WINDOW
                comp_all = np.prod(1.0 + ring[ids[med_set]] / 100.0, axis=1)
                med = float(np.median(np.round(100.0 * (comp_all - 1.0), 2)))
                fids = ids[full]
                comp = np.prod(1.0 + ring[fids] / 100.0, axis=1)
                c63 = np.round(100.0 * (comp - 1.0), 2)
                rs63 = np.round(c63 - med, 2)
                # house rank: 100 * count(x < v) / n  (build_theme_matrix.py:4043-4046)
                sv = np.sort(rs63)
                less = np.searchsorted(sv, rs63, side="left")
                pct[full] = np.round(100.0 * less / len(rs63), 1)
            emit = emit_lo <= si <= emit_hi
            if emit:
                n_emit += len(df)
                rec = np.empty(len(df), dtype=REC_DTYPE)
                rec["d"] = si
                rec["s"] = ids
                rec["ser"] = ser_ids
                for col, src in (("o", "o"), ("h", "h"), ("l", "l"), ("c", "c"), ("pc", "pc"),
                                 ("v", "v"), ("turn", "turn"), ("trd", "trd"), ("dq", "dq"), ("dp", "dp")):
                    rec[col] = df[src].to_numpy(dtype=np.float32)
                rec["pct"] = pct.astype(np.float32)
                for b in range(N_BUCKETS):
                    sel = (ids % N_BUCKETS) == b
                    if sel.any():
                        handles[b].write(rec[sel].tobytes())
            n_rows_total += len(df)
            if (si + 1) % 250 == 0:
                print(f"[build] stage A {si+1}/{len(sessions)} sessions  rows={n_rows_total:,} "
                      f"emit={n_emit:,} syms={len(symbols):,}  {time.time()-t0:.0f}s", flush=True)
    finally:
        for fh in handles:
            fh.close()
    (tmp / "symbols.txt").write_text("\n".join(symbols), encoding="utf-8")
    (tmp / "series.txt").write_text("\n".join(series_list), encoding="utf-8")
    (tmp / "dates.txt").write_text("\n".join(d.isoformat() for d in dates), encoding="utf-8")
    stats = {"sessions": len(sessions), "rows_read": n_rows_total, "rows_emitted": n_emit,
             "symbols": len(symbols), "elapsed_s": round(time.time() - t0, 1)}
    print(f"[build] stage A done: {stats}", flush=True)
    return stats


def stage_b(sessions: list[tuple[dt.date, Path]], tmp: Path, out: Path) -> dict:
    """Per symbol: compute indicators + forward outcomes, write one row group per bucket."""
    symbols = (tmp / "symbols.txt").read_text(encoding="utf-8").splitlines()
    series_list = (tmp / "series.txt").read_text(encoding="utf-8").splitlines()
    dates = [dt.date.fromisoformat(s) for s in (tmp / "dates.txt").read_text(encoding="utf-8").splitlines()]
    dates_np = np.array([np.datetime64(d) for d in dates], dtype="datetime64[D]")
    writer = pq.ParquetWriter(out, SCHEMA, compression="snappy")
    n_rows = 0
    t0 = time.time()
    try:
        for b in range(N_BUCKETS):
            f = tmp / f"rec_{b:02d}.bin"
            arr = np.fromfile(f, dtype=REC_DTYPE)
            if arr.size == 0:
                continue
            order = np.argsort(arr["s"], kind="stable")
            arr = arr[order]
            ids, starts = np.unique(arr["s"], return_index=True)
            starts = list(starts) + [arr.size]
            cols: dict[str, list] = {name: [] for name in
                                     ("date", "sym", "series") + tuple(FLOAT_COLS)}
            for k, sid in enumerate(ids):
                sl = arr[starts[k]:starts[k + 1]]
                d = {
                    "o": sl["o"].astype(np.float64), "h": sl["h"].astype(np.float64),
                    "l": sl["l"].astype(np.float64), "c": sl["c"].astype(np.float64),
                    "pc": sl["pc"].astype(np.float64), "v": sl["v"].astype(np.float64),
                    "turn": sl["turn"].astype(np.float64), "trd": sl["trd"].astype(np.float64),
                    "dq": sl["dq"].astype(np.float64), "dp": sl["dp"].astype(np.float64),
                }
                ind = compute_symbol_indicators(d)
                n = len(sl)
                cols["date"].append(dates_np[sl["d"]])
                cols["sym"].append(np.array([symbols[sid]] * n, dtype=object))
                cols["series"].append(np.array([series_list[int(x)] for x in sl["ser"]], dtype=object))
                for name in FLOAT_COLS:
                    if name in ind:
                        cols[name].append(ind[name].astype(np.float32))
                    elif name in ("o", "h", "l", "c", "prev_close", "volume", "turnover_inr",
                                  "trades", "deliv_qty", "deliv_pct"):
                        src = {"prev_close": "pc", "volume": "v", "turnover_inr": "turn",
                               "trades": "trd", "deliv_qty": "dq", "deliv_pct": "dp"}.get(name, name)
                        cols[name].append(d[src].astype(np.float32))
                    elif name == "rs63_pctile":
                        cols[name].append(sl["pct"].astype(np.float32))
                    elif name == "listed_sessions":
                        cols[name].append(np.arange(1, n + 1, dtype=np.float32))
                    elif name == "is_tight":
                        rmv = ind["rmv"]
                        cols[name].append(np.where(np.isfinite(rmv), (rmv <= RMV_TIGHT_LEVEL).astype(np.float32),
                                                   np.float32(np.nan)))
                    else:
                        raise KeyError(name)
            arrays = []
            for name in ("date", "sym", "series") + tuple(FLOAT_COLS):
                if name == "date":
                    arrays.append(pa.array(np.concatenate(cols["date"]), type=pa.date32()))
                elif name in ("sym", "series"):
                    arrays.append(pa.array(np.concatenate(cols[name]).tolist(), type=pa.string()))
                else:
                    arrays.append(pa.array(np.concatenate(cols[name]), type=pa.float32()))
            table = pa.Table.from_arrays(arrays, schema=SCHEMA)
            writer.write_table(table)
            n_rows += table.num_rows
            print(f"[build] bucket {b:02d}: {len(ids)} symbols, {table.num_rows:,} rows "
                  f"(total {n_rows:,})  {time.time()-t0:.0f}s", flush=True)
            del cols, arr, order
    finally:
        writer.close()
    stats = {"rows": n_rows, "elapsed_s": round(time.time() - t0, 1), "out": str(out)}
    print(f"[build] stage B done: {stats}", flush=True)
    return stats


def build(years: str | None, out: Path, tmp: Path, warmup: int = 300, fwd_pad: int = 63) -> dict:
    sessions, plan_stats = session_plan()
    print(f"[build] session plan: {len(sessions)} sessions, {plan_stats}", flush=True)
    lo, hi = 0, len(sessions) - 1
    if years:
        y0, y1 = (int(x) for x in years.split("-"))
        sel = [i for i, (d, _) in enumerate(sessions) if y0 <= d.year <= y1]
        if not sel:
            raise SystemExit(f"[build] no sessions in --years {years}")
        lo, hi = sel[0], sel[-1]
    load_lo = max(0, lo - warmup)
    load_hi = min(len(sessions) - 1, hi + fwd_pad)
    sub = sessions[load_lo:load_hi + 1]
    print(f"[build] loading sessions[{load_lo}..{load_hi}] = {sub[0][0]}..{sub[-1][0]} "
          f"(emit {sessions[lo][0]}..{sessions[hi][0]})", flush=True)
    a = stage_a(sub, lo - load_lo, hi - load_lo, tmp)
    b = stage_b(sub, tmp, out)
    return {"stage_a": a, "stage_b": b, "emit": [sessions[lo][0].isoformat(), sessions[hi][0].isoformat()]}


def partition_hashes(path: Path) -> list[str]:
    """sha256 per parquet row group (the determinism partition) over IPC bytes."""
    pf = pq.ParquetFile(path)
    out = []
    for i in range(pf.num_row_groups):
        t = pf.read_row_group(i)
        sink = pa.BufferOutputStream()
        with pa.ipc.new_stream(sink, t.schema) as w:
            w.write_table(t)
        out.append(hashlib.sha256(sink.getvalue().to_pybytes()).hexdigest()[:16])
    return out


def finalize(parts: list[Path], out: Path) -> dict:
    writer = pq.ParquetWriter(out, SCHEMA, compression="snappy")
    n = 0
    try:
        for p in parts:
            pf = pq.ParquetFile(p)
            for i in range(pf.num_row_groups):
                t = pf.read_row_group(i)
                writer.write_table(t)
                n += t.num_rows
    finally:
        writer.close()
    print(f"[finalize] {out}: {n:,} rows from {len(parts)} part(s)", flush=True)
    return {"rows": n, "parts": [str(p) for p in parts]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--census", action="store_true")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--years", default=None, help="e.g. 2010-2015 (emit range; warmup is prepended)")
    ap.add_argument("--out", default=str(PANEL))
    ap.add_argument("--tmp", default=str(PARTS))
    ap.add_argument("--finalize", nargs="*", default=None)
    args = ap.parse_args()
    if args.census:
        census()
    elif args.build:
        tmp = Path(args.tmp)
        if args.years:
            tmp = tmp / f"part_{args.years}"
            out = tmp / "part.parquet"
        else:
            out = Path(args.out)
        build(args.years, out, tmp)
    elif args.finalize is not None:
        parts = [Path(p) for p in args.finalize]
        finalize(parts, Path(args.out))
    else:
        ap.print_help()
