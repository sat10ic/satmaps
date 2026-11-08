"""R3 chop-edge studies: universe-wide chop episodes 2011-2026 (analysis only).

Reads the R2 alpha engine panel and market data one year at a time, builds the pre-registered
A1/A2/A3/A4/A5/A7/A9 variants from design/data/alpha_cache/chop_variants_prereg_2026-11-04.json,
and writes design/research/CHOP_EDGE_STUDIES_2026-11-04.md plus JSON diagnostics.

No product code is changed.  The research simulator gains multi-tranche/stretch/limit entry
support in tools/research/alpha/sim.py, required to express the pre-registered A1/A2 rules.
"""
from __future__ import annotations

import argparse
import csv
import gc
import datetime as dt
import json
import math
import os
import sys
import time
import urllib.request
import warnings
from dataclasses import replace
from functools import lru_cache

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
SAT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
REPO = os.path.dirname(SAT)
if SAT not in sys.path:
    sys.path.insert(0, SAT)
WEB_TOOLS = os.path.join(SAT, "web", "tools")
if WEB_TOOLS not in sys.path:
    sys.path.insert(0, WEB_TOOLS)

from tools.research.alpha import data as D
from tools.research.alpha.panel import load_panel
from tools.research.alpha.portfolio import PortfolioConfig, run_portfolio
from tools.research.alpha.sim import (EntryPlan, ExitPlan, Signal, StopPlan, bar_scale,
                                      entry_fill, resolve_stop, simulate_trade)

ATTR = "attr-satmaps-ds-r3-chop-studies-20261104-001"
PREREG = os.path.join(SAT, "design", "data", "alpha_cache", "chop_variants_prereg_2026-11-04.json")
DIAG = os.path.join(SAT, "design", "data", "diagnostics")
CACHE = os.path.join(SAT, "design", "data", "alpha_cache")
REPORT = os.path.join(SAT, "design", "research", "CHOP_EDGE_STUDIES_2026-11-04.md")
FORWARD = os.path.join(SAT, "design", "data", "pe_forward_candidates.json")
MACRO_DIR = os.path.join(SAT, "design", "data", "macro_history")
REPRO = os.path.join(SAT, "design", "data", "diagnostics", "r3_bug_repro_2026-11-07.json")
R3FIX_VERIFY = os.path.join(SAT, "design", "data", "diagnostics", "r3_2022_before_after_2026-11-07.json")

EPISODES = [
    ("E1_2011", "2011-01-01", "2011-12-31"),
    ("E2_2015_16", "2015-01-01", "2016-12-31"),
    ("E3_2018_19", "2018-01-01", "2019-12-31"),
    ("E4_2022", "2022-01-01", "2022-12-31"),
    ("E5_2025_26", "2025-01-01", "2026-11-04"),
]
START, END = "2010-06-10", "2026-11-04"
LIQ_FLOOR = 5.0
MIN_CELL_N = 30
SHRINK_K = 30.0
FDR_Q = 0.10
SEED = 20261104
MAX_ABS_R = 60.0
PORTFOLIO_IDS = {"A1a", "A1g", "A1h", "A2a", "A3a", "A4a", "A5a", "A5c", "A7a", "A7c", "A9a"}

AXES_1WAY = [
    "router_state", "breadth_label", "pct_above_50d_tercile", "net_new_highs_sign",
    "vix_level_tercile", "vix_5d_sign", "fii_5d_sign", "fii_20d_sign",
    "fii_dii_combined_sign", "absorption_state", "fii_fut_long_decile", "fii_fut_10d_dir",
    "sector_rs_tercile", "sector_breadth_tercile", "liquidity_tier", "adr_tier",
    "fno_flag", "circuit_band", "results_10d", "index_red_gt_half",
    "sponsor_flag", "self_feedback_10", "deliv_z_bucket", "ticket_z_bucket",
    "close_gt_vwap", "entry_day_number", "base_count_bucket", "ma_touch_bucket",
    "hurst_tercile", "rho_tercile", "dvwap120_tercile", "dvwap120_band",
    "garch_vol_tercile", "garch_ratio_tercile",
]
AXES_2WAY_CANDIDATES = [
    "breadth_label", "vix_level_tercile", "sector_rs_tercile", "liquidity_tier",
    "adr_tier", "index_red_gt_half", "self_feedback_10", "hurst_tercile",
]


def _now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def _jsonable(x):
    if isinstance(x, (np.floating, np.integer)):
        return x.item()
    if isinstance(x, np.bool_):
        return bool(x)
    if isinstance(x, dict):
        return {k: _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


def _finite(x):
    return x is not None and isinstance(x, (int, float, np.floating)) and math.isfinite(float(x))


def _pct(x, dec=1, signed=False):
    if not _finite(x):
        return "n/a"
    v = float(x) * 100.0
    return f"{v:+.{dec}f}%" if signed else f"{v:.{dec}f}%"


def _num(x, dec=2, signed=False):
    if not _finite(x):
        return "n/a"
    return f"{float(x):+.{dec}f}" if signed else f"{float(x):.{dec}f}"


def _fdr(pvals):
    n = len(pvals)
    if n == 0:
        return []
    clean = [1.0 if p is None or not math.isfinite(float(p)) else float(p) for p in pvals]
    order = sorted(range(n), key=lambda i: clean[i])
    q = [1.0] * n
    prev = 1.0
    for rank, i in enumerate(order, 1):
        val = min(prev, clean[i] * n / rank)
        q[i] = val
        prev = val
    return q


def _ttest_mean(values):
    x = np.asarray([v for v in values if _finite(v)], dtype="float64")
    if len(x) < 3:
        return (float(np.mean(x)) if len(x) else float("nan"), float("nan"), float("nan"))
    m = float(np.mean(x))
    sd = float(np.std(x, ddof=1))
    if sd <= 0:
        return (m, 0.0, 1.0)
    se = sd / math.sqrt(len(x))
    t = m / se
    p = math.erfc(abs(t) / math.sqrt(2.0))
    return (m, se, p)


def _cluster_ci(values, dates, n_boot=300, seed=SEED):
    x = np.asarray(values, dtype="float64")
    ok = np.isfinite(x)
    x = x[ok]
    ds = np.asarray(dates, dtype=object)[ok]
    if len(x) == 0:
        return (float("nan"), float("nan"), float("nan"), 0)
    uniq, inv = np.unique(ds, return_inverse=True)
    rng = np.random.default_rng(seed)
    means = np.empty(n_boot)
    for b in range(n_boot):
        pick = rng.integers(0, len(uniq), len(uniq))
        mask = np.isin(inv, pick)
        means[b] = float(np.mean(x[mask])) if mask.any() else np.nan
    lo, hi = np.nanpercentile(means, [2.5, 97.5])
    return (float(np.mean(x)), float(lo), float(hi), int(len(uniq)))


def build_market_data():
    """Two-pass streaming builder: float32 arrays, no full 7M-row DataFrame, CA events returned separately.

    Pass 1 detects the same scale-break events as data._adjust_symbol (close ratio outside [0.55, 1.80],
    or a plausible exchange PREV_CLOSE deviation).  Pass 2 applies every future event ratio to the bars
    before it, so the adjusted chain is continuous without holding all years in memory at once.
    """
    years = D.available_years()
    dates_set = set()
    events = {}
    last_close = {}
    for y in years:
        path = D.daily_path(int(y))
        if not os.path.exists(path):
            continue
        d = pd.read_parquet(path, columns=["symbol", "series", "date", "close", "prev_close"])
        d = d[d["series"].isin(("EQ", "BE"))].copy()
        if d.empty:
            continue
        d["date"] = pd.to_datetime(d["date"]).dt.strftime("%Y-%m-%d")
        d["_rank"] = d["series"].map({"EQ": 0, "BE": 1}).fillna(2).astype(int)
        d = d.sort_values(["symbol", "date", "_rank"]).drop_duplicates(["symbol", "date"], keep="first")
        for sym, g in d.groupby("symbol", sort=False):
            sym = str(sym)
            c = pd.to_numeric(g["close"], errors="coerce").to_numpy(dtype="float64")
            pc = pd.to_numeric(g["prev_close"], errors="coerce").to_numpy(dtype="float64")
            ds = g["date"].to_numpy(dtype=object)
            dates_set.update(ds.tolist())
            c0 = last_close.get(sym)
            cc = np.r_[c0, c] if c0 is not None and np.isfinite(c0) else c
            pp = np.r_[c0, pc] if c0 is not None and np.isfinite(c0) else pc
            for t in range(1, len(cc)):
                cprev, ct, pct = cc[t - 1], cc[t], pp[t]
                if not (np.isfinite(cprev) and np.isfinite(ct) and np.isfinite(pct)) or cprev <= 0 or ct <= 0 or pct <= 0:
                    continue
                r_close = ct / cprev
                r_prev = pct / cprev
                r = None
                if r_close <= 0.55 or r_close >= 1.80:
                    r = r_close
                elif abs(r_prev - 1.0) >= 1e-4:
                    move = ct / pct
                    if 0.40 <= move <= 2.50 and 0.05 <= r_prev <= 20.0:
                        r = r_prev
                if r is None or abs(r - 1.0) < 1e-4:
                    continue
                event_date = ds[t - 1] if c0 is not None else ds[t]
                events.setdefault(sym, []).append((str(event_date), float(r)))
            if len(c):
                last_close[sym] = float(c[-1])
    dates = sorted(dates_set)
    day = {d: i for i, d in enumerate(dates)}
    S = {}
    for y in years:
        path = D.daily_path(int(y))
        if not os.path.exists(path):
            continue
        needed = ("symbol", "series", "date", "open", "high", "low", "close", "volume",
                  "prev_close", "delivery_pct", "delivery_qty", "trades")
        available = set(pq.read_schema(path).names)
        d = pd.read_parquet(path, columns=[c for c in needed if c in available])
        d = d[d["series"].isin(("EQ", "BE"))].copy()
        if d.empty:
            continue
        d["date"] = pd.to_datetime(d["date"]).dt.strftime("%Y-%m-%d")
        d["_rank"] = d["series"].map({"EQ": 0, "BE": 1}).fillna(2).astype(int)
        d = d.sort_values(["symbol", "date", "_rank"]).drop_duplicates(["symbol", "date"], keep="first")
        for sym, g in d.groupby("symbol", sort=False):
            sym = str(sym)
            ds = g["date"].to_numpy(dtype=object)
            i = np.array([day[x] for x in ds], dtype="int64")
            o = pd.to_numeric(g["open"], errors="coerce").to_numpy(dtype="float64")
            h = pd.to_numeric(g["high"], errors="coerce").to_numpy(dtype="float64")
            l = pd.to_numeric(g["low"], errors="coerce").to_numpy(dtype="float64")
            c = pd.to_numeric(g["close"], errors="coerce").to_numpy(dtype="float64")
            v = pd.to_numeric(g["volume"], errors="coerce").to_numpy(dtype="float64")
            pc = pd.to_numeric(g["prev_close"], errors="coerce").to_numpy(dtype="float64")
            dp = pd.to_numeric(g["delivery_pct"], errors="coerce").to_numpy(dtype="float64") if "delivery_pct" in g else np.full(len(g), np.nan)
            dq = pd.to_numeric(g["delivery_qty"], errors="coerce").to_numpy(dtype="float64") if "delivery_qty" in g else np.full(len(g), np.nan)
            tr = pd.to_numeric(g["trades"], errors="coerce").to_numpy(dtype="float64") if "trades" in g else np.full(len(g), np.nan)
            factors = np.ones(len(g), dtype="float64")
            ca_event = np.zeros(len(g), dtype=bool)
            for ed, r in events.get(sym, []):
                idx = int(np.searchsorted(ds, ed))
                factors[:idx] *= r
                eq = np.nonzero(ds == ed)[0]
                if len(eq):
                    ca_event[eq[0]] = True
            rec = {
                "i": i, "series": g["series"].to_numpy(dtype=object),
                "open": o.astype("float32"), "high": h.astype("float32"), "low": l.astype("float32"),
                "close": c.astype("float32"), "volume": v.astype("float32"), "prev_close": pc.astype("float32"),
                "turnover_cr": (v * c / 1e7).astype("float32"),
                "delivery_pct": dp.astype("float32"), "delivery_qty": dq.astype("float32"), "trades": tr.astype("float32"),
                "adj_open": (o * factors).astype("float32"), "adj_high": (h * factors).astype("float32"),
                "adj_low": (l * factors).astype("float32"), "adj_close": (c * factors).astype("float32"),
                "adj_volume": (v / factors).astype("float32"), "caEvent": ca_event,
            }
            if sym in S:
                for k in rec:
                    if k == "i":
                        S[sym][k] = np.concatenate([S[sym][k], rec[k]])
                    elif k == "series":
                        S[sym][k] = np.concatenate([S[sym][k], rec[k]])
                    else:
                        S[sym][k] = np.concatenate([S[sym][k], rec[k]])
            else:
                S[sym] = rec
        del d
        gc.collect()
    symbols = sorted(S)
    md = D.MarketData(dates=dates, day=day, symbols=symbols, S=S, _ema={})
    ca_events = []
    for sym, evs in events.items():
        for ed, _ in evs:
            ca_events.append((sym, ed))
    return md, ca_events


# ------------------------------------------------------------------------------------------ calendar
def load_calendar():
    router = {}
    for line in open(os.path.join(SAT, "design", "data", "market_state_history_asof.jsonl"), encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            router[r["session"]] = r
    breadth = {}
    for line in open(os.path.join(SAT, "design", "data", "breadth_regime_history.jsonl"), encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            breadth[r["session"]] = r
    rows = []
    for s in sorted(set(router) | set(breadth)):
        rr = router.get(s) or {}
        bb = breadth.get(s) or {}
        eq, sma50 = bb.get("eq_index"), bb.get("eq_sma50")
        chop_r = str(rr.get("router")) == "CHOPPY"
        chop_b = (bb.get("label") in ("CONTRACTING", "NEUTRAL") and _finite(eq) and _finite(sma50)
                  and float(eq) < float(sma50))
        rows.append({
            "session": s, "router_state": rr.get("router"), "phase": rr.get("phase"),
            "days_since_flush": rr.get("days_since_flush"),
            "breadth_label": bb.get("label"), "eq_index": eq, "eq_sma50": sma50,
            "pct_above_50d": bb.get("pct_above_50d"), "pct_above_200d": bb.get("pct_above_200d"),
            "net_new_52w_highs": bb.get("net_new_52w_highs"),
            "chop_R": bool(chop_r), "chop_B": bool(chop_b), "chop_any": bool(chop_r or chop_b),
        })
    df = pd.DataFrame(rows).sort_values("session").reset_index(drop=True)
    df["episode"] = None
    for name, a, b in EPISODES:
        m = (df["session"] >= a) & (df["session"] <= b)
        df.loc[m, "episode"] = name
    return df


def load_index_history():
    close = {}
    for line in open(os.path.join(SAT, "design", "data", "feeds", "index_history.jsonl"), encoding="utf-8"):
        if not line.strip():
            continue
        r = json.loads(line)
        name = str(r.get("index") or "")
        d = str(r.get("date") or "")[:10]
        c = r.get("close")
        if name and d and _finite(c):
            close.setdefault(name, {})[d] = float(c)
    return close


def index_returns(cal, idx, name="NIFTY 500"):
    s = idx.get(name) or {}
    px = np.array([s.get(d, np.nan) for d in cal["session"]], dtype="float64")
    r = np.full(len(px), np.nan)
    r[1:] = px[1:] / px[:-1] - 1.0
    return r


def _tercile(series, label_prefix):
    vals = pd.to_numeric(series, errors="coerce")
    out = pd.Series([None] * len(vals), index=vals.index, dtype=object)
    if vals.notna().sum() < 30:
        return out
    q1, q2 = vals.quantile([1 / 3, 2 / 3])
    out[vals <= q1] = f"{label_prefix}_L"
    out[(vals > q1) & (vals <= q2)] = f"{label_prefix}_M"
    out[vals > q2] = f"{label_prefix}_H"
    return out


# ------------------------------------------------------------------------------------------ IPO cohort
def _read_master(path, date_col):
    out = {}
    if not os.path.exists(path):
        return out
    for row in csv.DictReader(open(path, encoding="utf-8-sig")):
        row = {str(k).strip(): v for k, v in row.items()}
        sym = str(row.get("SYMBOL") or "").strip().upper()
        raw = str(row.get(date_col) or "").strip()
        for fmt in ("%d-%b-%Y", "%d-%b-%y"):
            try:
                out[sym] = dt.datetime.strptime(raw, fmt).date()
                break
            except ValueError:
                continue
    return out


def build_ipo_map(md):
    eq = _read_master(os.path.join(REPO, "EQUITY_L.csv"), "DATE OF LISTING")
    sme = _read_master(os.path.join(REPO, "SME_EQUITY_L.csv"), "DATE_OF_LISTING")
    ident_main, ident_sme = {}, set()
    p = os.path.join(SAT, "design", "data", "ipo_identity.parquet")
    if os.path.exists(p):
        ident = pd.read_parquet(p)
        for r in ident.itertuples(index=False):
            sym = str(r.symbol).upper()
            try:
                d = dt.date.fromisoformat(str(r.listing_day)[:10])
            except ValueError:
                continue
            if str(r.ipo_origin) == "sme":
                ident_sme.add(sym)
            else:
                ident_main[sym] = d
    first = {}
    for sym, rec in md.S.items():
        if len(rec["i"]):
            first[sym] = int(rec["i"][0])
    listing, cohort = {}, set()
    for sym, d in eq.items():
        if sym in sme or sym in ident_sme or sym not in first:
            continue
        if not (dt.date(2010, 6, 10) <= d <= dt.date(2026, 11, 4)):
            continue
        i0 = first[sym]
        bar = md.bar(sym, i0)
        if not bar:
            continue
        if abs((dt.date.fromisoformat(md.dates[i0]) - d).days) > 21:
            continue
        val = float(bar["volume"] * bar["close"]) if _finite(bar["volume"]) and _finite(bar["close"]) else 0.0
        rng = ((bar["high"] - bar["low"]) / bar["close"] * 100.0) if _finite(bar["close"]) and bar["close"] > 0 else 0.0
        if val < 1e7 or rng < 3.0:
            continue
        listing[sym] = d
        cohort.add(sym)
    for sym, d in ident_main.items():
        if sym in listing or sym not in first:
            continue
        if abs((dt.date.fromisoformat(md.dates[first[sym]]) - d).days) <= 21:
            listing[sym] = d
            cohort.add(sym)
    meta = {
        "master_mainboard_in_window": sum(1 for s, d in eq.items()
                                          if s not in sme and dt.date(2010, 6, 10) <= d <= dt.date(2026, 11, 4)),
        "master_with_bars": sum(1 for s, d in eq.items()
                                if s not in sme and dt.date(2010, 6, 10) <= d <= dt.date(2026, 11, 4) and s in first),
        "sme_master_in_window": sum(1 for s, d in sme.items() if dt.date(2010, 6, 10) <= d <= dt.date(2026, 11, 4)),
        "identity_mainboard": len(ident_main),
        "cohort_size": len(cohort),
        "expected_approx": 800,
        "filter": "first bar within 21 calendar days of master listing; first-session traded value >= Rs 10 Cr; first-day range >= 3%; SME excluded",
    }
    return listing, meta


# ------------------------------------------------------------------------------------------ flow / macro
def _read_jsonl(path):
    out = []
    if not os.path.exists(path):
        return out
    for line in open(path, encoding="utf-8"):
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def load_flow():
    return {
        "deals": _read_jsonl(os.path.join(SAT, "design", "data", "feeds", "deals.jsonl")),
        "shareholding": _read_jsonl(os.path.join(SAT, "design", "data", "feeds", "shareholding.jsonl")),
        "fiidii": _read_jsonl(os.path.join(SAT, "design", "data", "feeds", "fiidii_cash.jsonl")),
        "participant_oi": _read_jsonl(os.path.join(SAT, "design", "data", "feeds", "participant_oi.jsonl")),
    }


def build_block_events(flow):
    rows = []
    for r in flow.get("deals", []):
        kind = str(r.get("kind") or "").upper()
        if kind not in ("BULK", "BLOCK"):
            continue
        sym = str(r.get("symbol") or "").upper()
        d = str(r.get("date") or "")[:10]
        side = str(r.get("side") or "").upper()
        cls = str(r.get("client_class") or "").upper()
        px = r.get("price")
        val = r.get("value_cr")
        if not sym or not d or not _finite(px):
            continue
        rows.append({"date": d, "symbol": sym, "side": side, "client_class": cls,
                     "price": float(px), "value_cr": float(val) if _finite(val) else np.nan, "kind": kind})
    if not rows:
        return pd.DataFrame(columns=["date", "symbol", "side", "client_class", "price", "value_cr", "kind"])
    df = pd.DataFrame(rows)
    buy = df[(df["side"] == "BUY") & df["client_class"].str.contains("MF|INS|MUTUAL|INSUR", regex=True, na=False)]
    # The deals feed has no PROMOTER/PE class; CORPORATE and FPI are the seller-side proxies.
    sell = df[(df["side"] == "SELL") & df["client_class"].str.contains("PROMOT|PE|VC|VENTURE|FUND|CORPORATE|FPI", regex=True, na=False)]
    events = []
    for b in buy.itertuples(index=False):
        cand = sell[(sell["symbol"] == b.symbol) & (sell["date"] == b.date)]
        if cand.empty:
            continue
        events.append({"date": b.date, "symbol": b.symbol, "price": b.price, "value_cr": b.value_cr,
                       "buyer": b.client_class, "seller": str(cand.iloc[0]["client_class"])})
    out = pd.DataFrame(events)
    if not out.empty:
        out = out.drop_duplicates(["date", "symbol", "price"]).sort_values(["symbol", "date"]).reset_index(drop=True)
    return out


def build_sponsorship(flow):
    dual = {}
    dual_events = {}
    by = {}
    for r in flow.get("shareholding", []):
        s = str(r.get("symbol") or "").upper()
        q = str(r.get("quarter_end") or "")[:10]
        if s and q:
            by.setdefault(s, []).append(r)
    for s, rows in by.items():
        rows = sorted(rows, key=lambda x: str(x.get("quarter_end") or ""))
        if len(rows) < 2:
            continue
        last, prev = rows[-1], rows[-2]
        fpi0, fpi1 = prev.get("fpi_pct"), last.get("fpi_pct")
        mf0, mf1 = prev.get("mf_pct"), last.get("mf_pct")
        if all(_finite(x) for x in (fpi0, fpi1, mf0, mf1)) and float(fpi1) > float(fpi0) and float(mf1) > float(mf0):
            txt = f"{last.get('quarter_end')}: FPI {fpi0}->{fpi1}, MF {mf0}->{mf1}"
            dual[s] = txt
            filed = str(last.get("filed_date") or last.get("quarter_end") or "")[:10]
            dual_events.setdefault(s, []).append((filed, str(last.get("quarter_end") or "")[:10], txt))
    blocks = set()
    for r in flow.get("deals", []):
        cls = str(r.get("client_class") or "").upper()
        if str(r.get("side") or "").upper() == "BUY" and ("MF" in cls or "INS" in cls):
            s = str(r.get("symbol") or "").upper()
            if s:
                blocks.add(s)
    meta = {"shareholding_rows": len(flow.get("shareholding", [])), "shareholding_symbols": len(by),
            "dual_sponsor_symbols": len(dual), "block_buy_symbols": len(blocks)}
    return dual, dual_events, blocks, meta


def _try_fetch(url, path, timeout=12):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SatMaps-research/1.0 (polite; one request)"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
        if not data or len(data) < 20:
            raise ValueError(f"empty response ({len(data)} bytes)")
        with open(path, "wb") as fh:
            fh.write(data)
        return {"status": "OK", "url": url, "path": path, "bytes": len(data), "at": _now()}
    except Exception as e:
        return {"status": "FAILED", "url": url, "path": path, "error": f"{type(e).__name__}: {e}", "at": _now()}


def backfill_macro():
    os.makedirs(MACRO_DIR, exist_ok=True)
    manifest = {}
    manifest["us10y"] = _try_fetch("https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10&cosd=2010-01-01&coed=2026-11-04",
                                   os.path.join(MACRO_DIR, "DGS10.csv"))
    manifest["brent"] = _try_fetch("https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILBRENTEU&cosd=2010-01-01&coed=2026-11-04",
                                   os.path.join(MACRO_DIR, "DCOILBRENTEU.csv"))
    manifest["usdinr"] = _try_fetch("https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXINUS&cosd=2010-01-01&coed=2026-11-04",
                                    os.path.join(MACRO_DIR, "DEXINUS.csv"))
    manifest["india_vix_history"] = _try_fetch("https://www.nseindia.com/api/historical/vixhistory?from=01-01-2010&to=04-11-2026",
                                               os.path.join(MACRO_DIR, "india_vix_nse.json"))
    manifest["fiidii_history"] = _try_fetch("https://www.nseindia.com/api/fiidiiTradeReact",
                                            os.path.join(MACRO_DIR, "fiidii_nse.json"))
    manifest["participant_oi_archive"] = _try_fetch("https://www.nseindia.com/api/historical/participant-wise-open-interest?from=01-01-2010&to=04-11-2026",
                                                    os.path.join(MACRO_DIR, "participant_oi_nse.json"))
    manifest["note"] = ("Free public sources only. A FAILED row means the axis is NOT-COVERED for the missing years; no value was imputed.")
    with open(os.path.join(MACRO_DIR, "manifest_2026-11-04.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=1)
    return manifest


def load_macro_inputs(cal, flow):
    out = {"coverage": {}, "series": {}}
    vix = {}
    for r in _read_jsonl(os.path.join(SAT, "design", "data", "feeds", "india_vix.jsonl")):
        d = str(r.get("date") or "")[:10]
        c = r.get("close")
        if d and _finite(c):
            vix[d] = float(c)
    if vix:
        s = pd.Series(vix).sort_index()
        out["series"]["vix"] = s
        out["coverage"]["vix"] = [s.index.min(), s.index.max(), len(s)]
    else:
        out["coverage"]["vix"] = None
    fii = {}
    for r in flow.get("participant_oi", []):
        if str(r.get("participant") or "").upper() != "FII":
            continue
        d = str(r.get("date") or "")[:10]
        lo, sh = r.get("future_index_long"), r.get("future_index_short")
        if d and _finite(lo) and _finite(sh) and (float(lo) + float(sh)) > 0:
            fii[d] = float(lo) / (float(lo) + float(sh)) * 100.0
    if fii:
        s = pd.Series(fii).sort_index()
        out["series"]["fii_fut_long"] = s
        out["coverage"]["fii_fut_long"] = [s.index.min(), s.index.max(), len(s)]
    else:
        out["coverage"]["fii_fut_long"] = None
    cash = {}
    for r in flow.get("fiidii", []):
        d = str(r.get("date") or "")[:10]
        cat = str(r.get("category") or "").upper()
        net = r.get("net_cr")
        if d and _finite(net):
            cash.setdefault(cat, {})[d] = float(net)
    out["series"]["fiidii_cash"] = cash
    out["coverage"]["fiidii_cash"] = {k: [min(v), max(v), len(v)] for k, v in cash.items()} if cash else None
    for key, fn in (("us10y", "DGS10.csv"), ("brent", "DCOILBRENTEU.csv"), ("usdinr", "DEXINUS.csv")):
        p = os.path.join(MACRO_DIR, fn)
        if os.path.exists(p):
            try:
                df = pd.read_csv(p)
                s = pd.Series(pd.to_numeric(df.iloc[:, 1], errors="coerce").to_numpy(),
                              index=df.iloc[:, 0].astype(str)).dropna()
                if len(s):
                    out["series"][key] = s.sort_index()
                    out["coverage"][key] = [s.index.min(), s.index.max(), len(s)]
            except Exception:
                pass
    for key in ("us10y", "brent", "usdinr"):
        out["coverage"].setdefault(key, None)
    return out


def add_calendar_axes(cal, idx, macro):
    cal = cal.copy()
    vix = macro["series"].get("vix")
    if vix is not None:
        v = cal["session"].map(vix)
        cal["vix_level"] = v
        cal["vix_5d_change"] = v - v.shift(5)
        cal["vix_level_tercile"] = _tercile(cal["vix_level"], "vix")
        cal["vix_5d_sign"] = np.where(cal["vix_5d_change"] > 0, "vix_up",
                                      np.where(cal["vix_5d_change"] < 0, "vix_down", None))
    else:
        cal["vix_level_tercile"] = None
        cal["vix_5d_sign"] = None
    fii = macro["series"].get("fii_fut_long")
    if fii is not None and len(fii) >= 30:
        v = cal["session"].map(fii)
        cal["fii_fut_long_pct"] = v
        cal["fii_fut_10d_ma"] = v.rolling(10, min_periods=5).mean()
        cal["fii_fut_10d_dir"] = np.where(v > cal["fii_fut_10d_ma"], "long_ma_up",
                                          np.where(v < cal["fii_fut_10d_ma"], "long_ma_down", None))
        q10 = v.quantile(0.10)
        cal["fii_fut_long_decile"] = np.where(v <= q10, "fii_long_bottom_decile", "fii_long_above_bottom_decile")
    else:
        cal["fii_fut_long_pct"] = None
        cal["fii_fut_long_decile"] = None
        cal["fii_fut_10d_dir"] = None
    cash = macro["series"].get("fiidii_cash") or {}
    fii_cash = cash.get("FII") or cash.get("FPI") or {}
    dii_cash = cash.get("DII") or {}
    for name, src in (("fii_cash", fii_cash), ("dii_cash", dii_cash)):
        s = pd.Series(src).sort_index() if src else pd.Series(dtype="float64")
        cal[name + "_5d"] = cal["session"].map(s.rolling(5, min_periods=5).sum()) if len(s) >= 5 else None
        cal[name + "_20d"] = cal["session"].map(s.rolling(20, min_periods=20).sum()) if len(s) >= 20 else None
    cal["fii_5d_sign"] = np.where(pd.to_numeric(cal["fii_cash_5d"], errors="coerce") > 0, "fii_buy",
                                  np.where(pd.to_numeric(cal["fii_cash_5d"], errors="coerce") < 0, "fii_sell", None))
    cal["fii_20d_sign"] = np.where(pd.to_numeric(cal["fii_cash_20d"], errors="coerce") > 0, "fii_buy20",
                                   np.where(pd.to_numeric(cal["fii_cash_20d"], errors="coerce") < 0, "fii_sell20", None))
    both = pd.to_numeric(cal["fii_cash_20d"], errors="coerce") + pd.to_numeric(cal["dii_cash_20d"], errors="coerce")
    cal["fii_dii_combined_sign"] = np.where(both > 0, "fii_dii_net_buy", np.where(both < 0, "fii_dii_net_sell", None))
    cal["absorption_state"] = np.where(
        (pd.to_numeric(cal["fii_cash_20d"], errors="coerce") < 0)
        & (pd.to_numeric(cal["dii_cash_20d"], errors="coerce") > 0), "absorption", None)
    cal["pct_above_50d_tercile"] = _tercile(cal["pct_above_50d"], "breadth50")
    cal["net_new_highs_sign"] = np.where(pd.to_numeric(cal["net_new_52w_highs"], errors="coerce") > 0, "nh_gt_nl",
                                         np.where(pd.to_numeric(cal["net_new_52w_highs"], errors="coerce") < 0, "nl_gt_nh", None))
    r = index_returns(cal, idx, "NIFTY 500")
    cal["index_ret"] = r
    cal["index_red_gt_half"] = np.where(r < -0.005, "index_red_gt_half",
                                        np.where(np.isfinite(r), "index_not_red_gt_half", None))
    return cal


def add_rho_axis(cal, md):
    """Mean pairwise correlation of the top-60 liquid names over 60 sessions (market_state._correlation rule)."""
    symbols = list(md.S.keys())
    n = len(symbols)
    T = len(md.dates)
    C = np.full((T, n), np.nan, dtype="float32")
    TURN = np.full((T, n), np.nan, dtype="float32")
    for j, sym in enumerate(symbols):
        rec = md.S[sym]
        di = rec["i"].astype(int)
        C[di, j] = rec["adj_close"].astype("float32")
        TURN[di, j] = rec["turnover_cr"].astype("float32")
    vals = np.full(T, np.nan)
    for t in range(60, T):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", category=RuntimeWarning)
            med = np.nanmedian(TURN[t - 59:t + 1], axis=0)
        cand = np.nonzero(np.isfinite(med))[0]
        if cand.size < 30:
            continue
        order = cand[np.argsort(-med[cand], kind="stable")][:60]
        seg = C[t - 60:t + 1, order].astype("float64")
        with np.errstate(all="ignore"):
            lr = np.diff(np.log(seg), axis=0)
        lr = lr[:, np.all(np.isfinite(lr), axis=0)]
        if lr.shape[1] < 30:
            continue
        c = np.corrcoef(lr.T)
        iu = np.triu_indices(c.shape[0], 1)
        v = c[iu]
        v = v[np.isfinite(v)]
        if v.size:
            vals[t] = float(v.mean())
    cal = cal.copy()
    s = pd.Series(vals, index=md.dates)
    cal["rho"] = cal["session"].map(s)
    cal["rho_tercile"] = _tercile(cal["rho"], "rho")
    return cal


def add_market_state_axes(cal, idx):
    cal = cal.copy()
    try:
        import market_state as MS
    except Exception:
        MS = None
    s = idx.get("NIFTY 500") or {}
    px = np.array([s.get(d, np.nan) for d in cal["session"]], dtype="float64")
    logpx = np.where(px > 0, np.log(np.where(px > 0, px, 1.0)), np.nan)
    hvals = np.full(len(cal), np.nan)
    if MS is not None:
        for i in range(len(cal)):
            lo = i - 251
            if lo < 0:
                continue
            seg = logpx[lo:i + 1]
            seg = seg[np.isfinite(seg)]
            if len(seg) >= 200:
                try:
                    h = MS.hurst_h(seg)
                    if h is not None:
                        hvals[i] = float(h)
                except Exception:
                    pass
    cal["hurst"] = hvals
    cal["hurst_tercile"] = _tercile(cal["hurst"], "hurst")
    return cal


# ------------------------------------------------------------------------------------------ features
def _roll(x, n, fn, minp=None):
    return getattr(pd.Series(x, dtype="float64").rolling(n, min_periods=minp or n), fn)().to_numpy(dtype="float64")


def _shift_nan(x, k):
    x = np.asarray(x, dtype="float64")
    out = np.full(len(x), np.nan, dtype="float64")
    if k < len(x):
        out[k:] = x[:-k]
    return out


def _safe_div(a, b):
    with np.errstate(divide="ignore", invalid="ignore"):
        out = np.asarray(a, dtype="float64") / np.asarray(b, dtype="float64")
    out[~np.isfinite(out)] = np.nan
    return out


def _rsi2(c):
    d = np.diff(c, prepend=np.nan)
    gain = np.where(d > 0, d, 0.0)
    loss = np.where(d < 0, -d, 0.0)
    ag = _roll(gain, 2, "mean", 2)
    al = _roll(loss, 2, "mean", 2)
    out = 100.0 - 100.0 / (1.0 + _safe_div(ag, al))
    out[np.isfinite(al) & (al == 0) & np.isfinite(ag) & (ag > 0)] = 100.0
    return out


def _base_count(c):
    n = len(c)
    out = np.ones(n, dtype="float64")
    peak, dd, done = None, False, 0
    for i in range(n):
        x = c[i]
        if not np.isfinite(x) or x <= 0:
            out[i] = done + 1
            continue
        if peak is None:
            peak = x
        elif not dd:
            if x > peak:
                peak = x
            elif x <= 0.90 * peak:
                dd = True
        elif x >= peak:
            done += 1
            peak = x
            dd = False
        out[i] = done + 1
    return out


def _ma_touch_count(l, ema, c):
    n = len(c)
    idx = np.arange(n, dtype="float64")
    prior_max = _roll(c, 20, "max", 20)
    prior_max = np.r_[np.nan, prior_max[:-1]]
    reset = np.isfinite(prior_max) & np.isfinite(c) & (c > prior_max)
    touch = (np.isfinite(l) & np.isfinite(ema) & (l <= ema)).astype("float64")
    cum = np.cumsum(touch)
    last_reset = np.maximum.accumulate(np.where(reset, idx, -1.0))
    base = np.where(last_reset >= 0, cum[np.maximum(last_reset, 0).astype(int)] - touch[np.maximum(last_reset, 0).astype(int)], 0.0)
    return cum - base


def _zscore_series(x, minp=20):
    s = pd.Series(x, dtype="float64")
    m = s.rolling(50, min_periods=minp).mean()
    sd = s.rolling(50, min_periods=minp).std()
    return _safe_div((s - m).to_numpy(), sd.to_numpy())


FEATURE_COLS = [
    "adr20Pct", "adr10Pct", "adr50Pct", "adrContraction", "ret1mPct", "ret3mPct", "ret6mPct", "ret12mPct",
    "rs1mPct", "rs3mPct", "rs6mPct", "rs12mPct", "r2_50", "r2_100", "er20", "er50", "pctAboveEma10_50",
    "pctAboveEma21_50", "maxDd50Pct", "weeklyRange3Pct", "dailyRange5Pct", "dailyRange10Pct", "nr7", "inside5",
    "distHigh20Adr", "distHigh50Adr", "baseDepth65Pct", "baseDuration65", "trendTemplateCount", "volRatio50",
    "vdu5_50", "upDownVol50", "gapPct", "closePosRange", "deliveryZ50", "turnover20MedCr",
    "ma21_raw", "sma50_raw", "touch21_count3", "touch50_count3", "vdu_min4", "dcr", "rsi2", "stretch_adr",
    "dist21_adr", "dist50_adr", "rs_new_high_pre_price", "base_count", "ma_touch_no", "ticket_z", "hv1",
    "ddr20_05", "ddr20_10", "sector_rs_tercile", "sector_breadth_tercile",
    "close_vs_dvwap120_pct", "garch_vol", "garch_ratio",
]


def enrich_year(year, md, panel, idx, sector_map, ipo_map, dual, blocks_set, cal):
    p = panel.copy()
    p["_day"] = p["session"].map(md.day)
    p = p[p["_day"].notna()].copy()
    p["_day"] = p["_day"].astype(int)
    nrow = len(p)
    keys = (
        "ma21_raw", "sma50_raw", "sma200_raw", "sma50_slope_ok", "sma200_slope_ok", "above_sma200",
        "touch21_count3", "touch50_count3", "vdu_ratio", "vdu_min4", "dcr", "high20_prior_raw",
        "high40_prior_raw", "high60_prior_raw", "high10_prior_raw", "low3_raw", "low5_raw", "low10_raw",
        "bar_low_raw", "bar_high_raw", "close_raw", "rsi2", "stretch_adr", "dist21_adr", "dist50_adr",
        "gap_pct", "day_ret_pct", "vol_ratio50", "rs_line", "rs_new_high", "rs_new_high_pre_price",
        "base_count", "ma_touch_no", "listing_avwap_raw", "age_true", "listing_locked_fraction", "days_since_ep",
        "day1_low_raw", "day1_vwap_raw", "ep_flag_high_raw", "ep_flag_low_raw", "day1_pre_run_pct",
        "day1_locked", "ticket_z", "deliv_z", "close_gt_vwap", "hv1", "hvipo", "vol_step_up",
        "ddr20_05", "ddr20_10", "fwd5_adr", "fwd10_adr", "fwd1_ret", "index_ret",
        "dvwap120", "close_vs_dvwap120_pct", "garch_vol", "garch_ratio",
    )
    cols = {k: np.full(nrow, np.nan) for k in keys}
    idx_s = idx.get("NIFTY 500") or {}
    index_dates = np.array([idx_s.get(d, np.nan) for d in md.dates], dtype="float64")
    ret_idx = np.full(len(md.dates), np.nan)
    ret_idx[1:] = index_dates[1:] / index_dates[:-1] - 1.0
    down05 = ret_idx < -0.005
    down10 = ret_idx < -0.01
    for sym, g in p.groupby("symbol", sort=False):
        rec = md.S.get(sym)
        if rec is None:
            continue
        di = rec["i"].astype(int)
        n = len(di)
        c = rec["adj_close"].astype("float64")
        o = rec["adj_open"].astype("float64")
        h = rec["adj_high"].astype("float64")
        l = rec["adj_low"].astype("float64")
        v = rec["adj_volume"].astype("float64")
        raw_c = rec["close"].astype("float64")
        raw_h = rec["high"].astype("float64")
        raw_l = rec["low"].astype("float64")
        scale = _safe_div(raw_c, c)
        scale = np.where(np.isfinite(scale) & (scale > 0), scale, 1.0)
        ema21 = pd.Series(c, dtype="float64").ewm(span=21, adjust=False, min_periods=21).mean().to_numpy()
        sma50 = _roll(c, 50, "mean", 50)
        sma200 = _roll(c, 200, "mean", 200)
        vol50 = _roll(v, 50, "mean", 40)
        vdu = _safe_div(v, vol50)
        dcr = _safe_div(c - l, h - l)
        ret1 = np.full(n, np.nan)
        ret1[1:] = _safe_div(c[1:], c[:-1]) - 1.0
        # DVWAP120: 120-session delivery-quantity-weighted typical price (doc sec 9.3); no AVG_PRICE in store
        deliv = rec["delivery_qty"].astype("float64")
        typical_adj = (h + l + c) / 3.0
        dq = np.where(np.isfinite(deliv) & (deliv > 0), deliv, 0.0)
        dnum = np.where(np.isfinite(typical_adj) & np.isfinite(dq), typical_adj * dq, 0.0)
        dsum = pd.Series(dnum).rolling(120, min_periods=60).sum().to_numpy()
        qsum = pd.Series(dq).rolling(120, min_periods=60).sum().to_numpy()
        dvwap120 = _safe_div(dsum, qsum)
        close_vs_dvwap120 = _safe_div(c - dvwap120, dvwap120) * 100.0
        # GARCH-style conditional vol: RiskMetrics IGARCH(1,1) proxy, lambda 0.94 (no MLE fit)
        alpha_g = 0.06
        var_t = pd.Series(ret1, dtype="float64").pow(2).ewm(alpha=alpha_g, adjust=False, min_periods=20).mean().to_numpy()
        garch_vol = np.sqrt(np.maximum(var_t, 0.0)) * 100.0
        var_fast = pd.Series(ret1, dtype="float64").pow(2).ewm(alpha=0.20, adjust=False, min_periods=10).mean().to_numpy()
        var_slow = pd.Series(ret1, dtype="float64").pow(2).ewm(alpha=alpha_g, adjust=False, min_periods=50).mean().to_numpy()
        garch_ratio = _safe_div(np.sqrt(np.maximum(var_fast, 0.0)), np.sqrt(np.maximum(var_slow, 0.0)))
        ret10 = np.full(n, np.nan)
        ret10[10:] = _safe_div(c[10:], c[:-10]) - 1.0
        typical = (raw_h + raw_l + raw_c) / 3.0
        advwap = np.cumsum(np.where(np.isfinite(typical * v), typical * v, 0.0)) / np.maximum(1.0, np.cumsum(v))
        gd = g["_day"].to_numpy(dtype=int)
        pos = np.searchsorted(di, gd)
        ok = (pos < n) & (di[np.minimum(pos, n - 1)] == gd)
        gi = g.index.to_numpy()
        pos = pos[ok]
        gi = gi[ok]
        if len(pos) == 0:
            continue
        target = p.index.get_indexer(gi)

        def put(key, arr):
            cols[key][target] = arr[pos]
        put("ma21_raw", ema21 * scale)
        put("sma50_raw", sma50 * scale)
        put("sma200_raw", sma200 * scale)
        prev50 = np.roll(sma50, 5)
        prev50[:5] = np.nan
        put("sma50_slope_ok", np.where(np.isfinite(sma50) & np.isfinite(prev50) & (sma50 >= prev50 - 0.005 * c), 1.0, 0.0))
        prev200 = np.roll(sma200, 20)
        prev200[:20] = np.nan
        put("sma200_slope_ok", np.where(np.isfinite(sma200) & np.isfinite(prev200) & (sma200 >= prev200), 1.0, 0.0))
        put("above_sma200", np.where(c > sma200, 1.0, 0.0))
        touch21 = (l <= ema21).astype(float)
        touch50 = (l <= sma50).astype(float)
        put("touch21_count3", touch21 + np.r_[0.0, touch21[:-1]] + np.r_[0.0, 0.0, touch21[:-2]])
        put("touch50_count3", touch50 + np.r_[0.0, touch50[:-1]] + np.r_[0.0, 0.0, touch50[:-2]])
        put("vdu_ratio", vdu)
        vdu_m4 = np.fmin(np.fmin(vdu, _shift_nan(vdu, 1)),
                         np.fmin(_shift_nan(vdu, 2), _shift_nan(vdu, 3)))
        put("vdu_min4", vdu_m4)
        put("dcr", dcr)
        put("high20_prior_raw", np.roll(_roll(h, 20, "max", 20), 1) * scale)
        put("high40_prior_raw", np.roll(_roll(h, 40, "max", 40), 1) * scale)
        put("high60_prior_raw", np.roll(_roll(h, 60, "max", 60), 1) * scale)
        put("high10_prior_raw", np.roll(_roll(h, 10, "max", 10), 1) * scale)
        put("low3_raw", _roll(l, 3, "min", 3) * scale)
        put("low5_raw", _roll(l, 5, "min", 5) * scale)
        put("low10_raw", _roll(l, 10, "min", 10) * scale)
        put("bar_low_raw", l * scale)
        put("bar_high_raw", h * scale)
        put("close_raw", raw_c)
        put("rsi2", _rsi2(c))
        adr = _safe_div(_roll(h - l, 20, "mean", 15), c) * 100.0
        put("stretch_adr", _safe_div(ema21 - c, adr / 100.0 * c))
        put("dist21_adr", _safe_div(c - ema21, adr / 100.0 * c))
        put("dist50_adr", _safe_div(c - sma50, adr / 100.0 * c))
        gap = np.full(n, np.nan)
        gap[1:] = _safe_div(o[1:], c[:-1]) - 1.0
        put("gap_pct", gap * 100.0)
        put("day_ret_pct", ret1 * 100.0)
        put("vol_ratio50", vdu)
        ic = index_dates[di]
        rsline = _safe_div(c, ic)
        prior = pd.Series(rsline).rolling(252, min_periods=100).max().shift(1).to_numpy()
        rs_new = (rsline >= prior).astype(float)
        high40 = np.roll(_roll(h, 40, "max", 40), 1)
        put("rs_line", rsline)
        put("rs_new_high", rs_new)
        put("rs_new_high_pre_price", ((rs_new > 0) & np.isfinite(high40) & (c < high40 * 0.99)).astype(float))
        put("base_count", _base_count(c))
        put("ma_touch_no", _ma_touch_count(l, ema21, c))
        put("listing_avwap_raw", advwap)
        listing_d = ipo_map.get(sym)
        age = np.full(n, np.nan)
        locked_fraction = np.full(n, np.nan)
        if listing_d is not None:
            li = int(np.searchsorted(np.asarray(md.dates), listing_d.isoformat()))
            first = int(np.searchsorted(di, li))
            age[first:] = np.arange(n - first)
            locked_fraction[first:] = (np.cumsum(raw_h[first:] == raw_l[first:])
                                        / np.arange(1, n - first + 1))
        put("age_true", age)
        put("listing_locked_fraction", locked_fraction)
        ep = ((gap >= 0.08) | ((gap >= 0.04) & (ret1 >= 0.12))) & (vdu >= 2.0)
        ep = np.where(np.isfinite(ep), ep, False)
        last_ep = np.maximum.accumulate(np.where(ep, np.arange(n), -1))
        put("days_since_ep", np.where(last_ep >= 0, np.arange(n) - last_ep, np.nan))
        d1_low = np.where(last_ep >= 0, (l * scale)[np.maximum(last_ep, 0)], np.nan)
        d1_vwap = np.where(last_ep >= 0, typical[np.maximum(last_ep, 0)], np.nan)
        d1_pre = np.where(last_ep >= 0, ret10[np.maximum(last_ep, 0)], np.nan) * 100.0
        locked = np.zeros(n, dtype="float64")
        for e in np.unique(last_ep[last_ep >= 0]):
            if raw_h[e] == raw_l[e] or D.is_locked(md, sym, int(di[e]), None):
                locked[last_ep == e] = 1.0
        fh = np.full(n, np.nan)
        fl = np.full(n, np.nan)
        run_h = np.nan
        run_l = np.nan
        for i in range(n):
            if ep[i]:
                # the flag starts on the session AFTER day 1; day 1's own range is not the flag
                run_h = np.nan
                run_l = np.nan
            elif not np.isfinite(run_h):
                run_h = raw_h[i]
                run_l = raw_l[i] if np.isfinite(raw_l[i]) else run_h
            else:
                run_h = max(run_h, raw_h[i]) if np.isfinite(raw_h[i]) else run_h
                run_l = min(run_l, raw_l[i]) if np.isfinite(raw_l[i]) else run_l
            fh[i] = run_h
            fl[i] = run_l
        put("day1_low_raw", d1_low)
        put("day1_vwap_raw", d1_vwap)
        put("day1_pre_run_pct", d1_pre)
        put("day1_locked", locked)
        put("ep_flag_high_raw", fh)
        put("ep_flag_low_raw", fl)
        tr = rec["trades"].astype("float64")
        turn = rec["turnover_cr"].astype("float64") * 1e7
        tps = _safe_div(turn, tr)
        tps = np.where(np.isfinite(tps) & (tps > 0), np.log(tps), np.nan)
        put("ticket_z", _zscore_series(tps))
        cols["deliv_z"][target] = pd.to_numeric(g.get("deliveryZ50"), errors="coerce").to_numpy()
        put("close_gt_vwap", (raw_c > typical).astype(float))
        hv1 = _roll((vdu >= 1.5).astype(float), 10, "sum", 1)
        put("hv1", hv1)
        put("hvipo", np.where(np.isfinite(age) & (age <= 60), hv1, 0.0))
        put("vol_step_up", (vdu >= 1.5).astype(float))
        ret_full = np.full(len(md.dates), np.nan)
        ret_full[di[1:]] = _safe_div(c[1:], c[:-1]) - 1.0
        contrib05 = np.where(down05 & np.isfinite(ret_full), ret_full - ret_idx, 0.0)
        cnt05 = (down05 & np.isfinite(ret_full)).astype(float)
        contrib10 = np.where(down10 & np.isfinite(ret_full), ret_full - ret_idx, 0.0)
        cnt10 = (down10 & np.isfinite(ret_full)).astype(float)
        put("ddr20_05", _safe_div(_roll(contrib05, 20, "sum", 5), _roll(cnt05, 20, "sum", 5))[di])
        put("ddr20_10", _safe_div(_roll(contrib10, 20, "sum", 5), _roll(cnt10, 20, "sum", 5))[di])
        f5 = np.full(n, np.nan)
        f10 = np.full(n, np.nan)
        f5[:-5] = _safe_div(c[5:], c[:-5]) - 1.0
        f10[:-10] = _safe_div(c[10:], c[:-10]) - 1.0
        f1 = np.full(n, np.nan)
        f1[:-1] = _safe_div(c[1:], c[:-1]) - 1.0
        put("fwd5_adr", _safe_div(f5 * 100.0, adr))
        put("fwd10_adr", _safe_div(f10 * 100.0, adr))
        put("fwd1_ret", f1)
        put("index_ret", ret_idx[di])
        put("dvwap120", dvwap120)
        put("close_vs_dvwap120_pct", close_vs_dvwap120)
        put("garch_vol", garch_vol)
        put("garch_ratio", garch_ratio)
    for k, arr in cols.items():
        p[k] = arr
    p["sector"] = p["symbol"].map(sector_map).fillna("UNKNOWN")
    try:
        from snipe_ledger import penalty_band as _pb
        p["circuit_band"] = p["series"].map(lambda s: _pb(str(s)))
    except Exception:
        p["circuit_band"] = np.nan
    fno = set()
    for cand in (os.path.join(SAT, "design", "data", "feeds", "fno_symbols_2026-11-05.json"),
                 os.path.join(SAT, "design", "data", "feeds", "fno_symbols_2026-11-04.json")):
        if os.path.exists(cand):
            try:
                d = json.load(open(cand, encoding="utf-8"))
                vals = d if isinstance(d, list) else (d.get("symbols") or d.get("rows") or [])
                fno = {str(x).upper() for x in vals}
                if fno:
                    break
            except Exception:
                pass
    p["fno_flag"] = np.where(p["symbol"].str.upper().isin(fno), "fno", "cash_only")
    p["sponsor_flag"] = None
    has_dual = p["symbol"].str.upper().isin(set(dual))
    has_block = p["symbol"].str.upper().isin(set(blocks_set))
    m_dual = p["session"] >= "2025-12-31"
    m_block = p["session"] >= "2026-01-01"
    p.loc[m_dual & has_dual, "sponsor_flag"] = "sponsored"
    p.loc[m_dual & ~has_dual, "sponsor_flag"] = "unsponsored"
    p.loc[m_block & has_block, "sponsor_flag"] = "sponsored"
    p["ddr_rank_05"] = p.groupby("session")["ddr20_05"].rank(pct=True)
    p["ddr_rank_10"] = p.groupby("session")["ddr20_10"].rank(pct=True)
    p["adr_tier"] = p.groupby("session")["adr20Pct"].transform(lambda s: _tercile(s, "adr"))
    sec = p.groupby(["session", "sector"]).agg(sec_rs=("rs3mPct", "median"), sec_breadth=("tt5", "mean")).reset_index()
    sec["sector_rs_rank"] = sec.groupby("session")["sec_rs"].rank(pct=True)
    sec["sector_rs_tercile"] = np.where(sec["sector_rs_rank"] >= 2 / 3, "sector_rs_top",
                                        np.where(sec["sector_rs_rank"] <= 1 / 3, "sector_rs_bottom", "sector_rs_mid"))
    sec["sector_breadth_tercile"] = sec.groupby("session")["sec_breadth"].transform(lambda s: _tercile(s, "sector_breadth"))
    p = p.merge(sec[["session", "sector", "sector_rs_tercile", "sector_breadth_tercile"]],
                on=["session", "sector"], how="left")
    for col, prefix in (("close_vs_dvwap120_pct", "dvwap120"), ("garch_vol", "garch_vol"),
                        ("garch_ratio", "garch_ratio")):
        if col in p.columns:
            p[prefix + "_tercile"] = p.groupby("session")[col].transform(lambda s: _tercile(s, prefix))
    if "close_vs_dvwap120_pct" in p.columns:
        dv = pd.to_numeric(p["close_vs_dvwap120_pct"], errors="coerce")
        p["dvwap120_band"] = np.where((dv >= -5.0) & (dv <= 3.0), "near_dvwap_120",
                                      np.where(dv.notna(), "away_from_dvwap_120", None))
    p["results_10d"] = None
    if "resultsDay" in p.columns:
        res = pd.to_numeric(p["resultsDay"], errors="coerce").fillna(0).astype(int)
        p["_res_day"] = np.where(res > 0, p["_day"], np.nan)
        p["_res_day"] = p.groupby("symbol")["_res_day"].ffill()
        covered = p["resultsCoverage"].fillna(False) if "resultsCoverage" in p.columns else False
        p["results_10d"] = np.where(np.isfinite(p["_res_day"]) & (p["_day"] - p["_res_day"] <= 10),
                                    "within_10d_results",
                                    np.where(covered, "outside_10d_results", None))
    cmap = cal.set_index("session")
    for col in ("router_state", "phase", "breadth_label", "pct_above_50d_tercile", "net_new_highs_sign",
                "vix_level_tercile", "vix_5d_sign", "fii_5d_sign", "fii_20d_sign", "fii_dii_combined_sign",
                "absorption_state", "fii_fut_long_decile", "fii_fut_10d_dir", "index_red_gt_half",
                "hurst_tercile", "episode"):
        p[col] = p["session"].map(cmap[col]) if col in cmap.columns else None
    return p.reset_index(drop=True)


# ------------------------------------------------------------------------------------------ signal rules
def _series(p, col):
    return pd.to_numeric(p[col], errors="coerce") if col in p.columns else pd.Series(np.nan, index=p.index)


def _exit_plan(v):
    ex = v.get("exit")
    from tools.research.alpha.sim import R3C_EXIT_RULES
    if ex in R3C_EXIT_RULES:
        return ExitPlan(rule=ex, ema_trail=None)
    if ex == "rule_of_thirds":
        return ExitPlan(ema_trail=10, partials=((1 / 3, 1.15),), stretch_exit=(1 / 3, 2.0), breakeven_after_r=1.15)
    if ex == "single_1_2R":
        return ExitPlan(ema_trail=None, partial=(1.0, 1.2), max_hold=60)
    if ex == "ema10_trail":
        return ExitPlan(ema_trail=10)
    if ex == "x_luk":
        return ExitPlan(ema_trail=9, partials=((0.15, 4.0),), breakeven_after_r=4.0)
    if ex == "ema5":
        return ExitPlan(ema_trail=5)
    if ex == "stretch_target":
        return ExitPlan(ema_trail=None, stretch_exit=(1.0, 0.0), max_hold=20)
    if ex == "kalman":
        return ExitPlan(ema_trail=None, kalman_trail=True)
    if ex == "single_target":
        return ExitPlan(ema_trail=None, partial=(1.0, float(v.get("target_r", 2.07))), max_hold=80)
    if v.get("exit_ema"):
        return ExitPlan(ema_trail=int(v["exit_ema"]))
    return ExitPlan(ema_trail=21)


def _sig_from_row(row, entry, stop, exitp, score_col="rs3mPct"):
    score = row.get(score_col, 0.0) if hasattr(row, "get") else getattr(row, score_col, 0.0)
    return Signal(
        symbol=str(row["symbol"]), session=str(row["session"]), tier=str(row.get("tier") or "lt10cr"),
        adr_pct=float(row["adr20Pct"]) if _finite(row.get("adr20Pct")) else None,
        entry=entry, stop=stop, exit=exitp,
        score=float(score) if _finite(score) else 0.0,
        sector=str(row.get("sector") or "UNKNOWN"),
        adv_cr=float(row["turnover20MedCr"]) if _finite(row.get("turnover20MedCr")) else None,
        band_pct=float(row["circuit_band"]) if _finite(row.get("circuit_band")) else None,
        regime=str(row.get("router_state") or "UNKNOWN"),
    )


def signals_for_variant(p, v, dual_events=None):
    fam = v["family"]
    dual_events = dual_events or {}
    close = _series(p, "close_raw")
    out = []
    exitp = _exit_plan(v)
    if fam == "A1":
        ma_col = "ma21_raw" if int(v.get("ma", 21)) == 21 else "sma50_raw"
        touch_col = "touch21_count3" if int(v.get("ma", 21)) == 21 else "touch50_count3"
        mask = ((_series(p, "sma50_slope_ok") > 0) & (close > _series(p, "sma50_raw"))
                & (_series(p, touch_col) >= 2) & (close > _series(p, ma_col))
                & (_series(p, "vdu_min4") <= float(v.get("vdu", 0.85)))
                & (_series(p, "dcr") >= float(v.get("dcr", 0.58))))
        stop_col = "low3_raw"
        room = _safe_div(_series(p, "high20_prior_raw") - close, close - _series(p, stop_col))
        mask &= (room >= float(v.get("room", 1.2))) & (close > _series(p, stop_col))
        for _, r in p[mask.fillna(False)].iterrows():
            look = 1 if v.get("tight_stop") else 3
            out.append(_sig_from_row(r, EntryPlan(kind="next_open", max_delay=1),
                                     StopPlan(kind="structure", lookback=look, max_adr=None), exitp))
    elif fam == "A2":
        mask = ((close > _series(p, "sma50_raw")) & (close > _series(p, "sma200_raw"))
                & (_series(p, "sma50_slope_ok") > 0) & (_series(p, "sma200_slope_ok") > 0)
                & (_series(p, "stretch_adr") >= float(v.get("stretch", 1.5)))
                & (_series(p, "rsi2") < float(v.get("rsi2", 10.0))))
        for _, r in p[mask.fillna(False)].iterrows():
            lim = float(r["close_raw"]) * (1.0 - float(v.get("limit_adr", 0.5)) * float(r["adr20Pct"]) / 100.0)
            look = 1 if v.get("tight_stop") else 5
            out.append(_sig_from_row(r, EntryPlan(kind="limit", trigger=lim, max_delay=1),
                                     StopPlan(kind="structure", lookback=look, max_adr=None), exitp))
    elif fam == "A3":
        lo, hi = [int(x) for x in v.get("window", [3, 8])]
        dep = _series(p, "days_since_ep") + 1.0
        mask = ((dep >= lo) & (dep <= hi)
                & (_series(p, "turnover20MedCr") >= float(v.get("liq_cr", 20.0)))
                & (_series(p, "day1_locked") <= 0)
                & (_series(p, "day1_pre_run_pct") <= 15.0)
                & (close > _series(p, "day1_low_raw")) & (close > _series(p, "day1_vwap_raw")))
        flag_tight = _safe_div(_series(p, "ep_flag_high_raw") - _series(p, "ep_flag_low_raw"),
                               close * _series(p, "adr20Pct") / 100.0)
        mask &= (flag_tight <= 2.5) & (_series(p, "vol_ratio50") <= 1.2)
        for _, r in p[mask.fillna(False)].iterrows():
            trig = float(r["ep_flag_high_raw"]) * 1.0005
            stop = (StopPlan(kind="structure", lookback=1, max_adr=None) if v.get("tight_stop")
                    else StopPlan(kind="fixed", level=float(r["day1_low_raw"]) * 0.999))
            out.append(_sig_from_row(r, EntryPlan(kind="buy_stop", trigger=trig, max_delay=1), stop, exitp))
    elif fam == "A4":
        ddr_col = "ddr_rank_10" if float(v.get("ddr_threshold", 0.5)) >= 1.0 else "ddr_rank_05"
        mask = ((_series(p, ddr_col) >= 2 / 3) & (_series(p, "rs_new_high_pre_price") > 0)
                & (_series(p, "sma50_slope_ok") > 0) & (close > _series(p, "sma50_raw"))
                & (_series(p, "touch21_count3") >= 2) & (close > _series(p, "ma21_raw"))
                & (_series(p, "vdu_min4") <= 0.85) & (_series(p, "dcr") >= 0.58))
        stop_col = "low3_raw"
        room = _safe_div(_series(p, "high20_prior_raw") - close, close - _series(p, stop_col))
        mask &= (room >= 1.2) & (close > _series(p, stop_col))
        for _, r in p[mask.fillna(False)].iterrows():
            look = 1 if v.get("tight_stop") else 3
            out.append(_sig_from_row(r, EntryPlan(kind="next_open", max_delay=1),
                                     StopPlan(kind="structure", lookback=look, max_adr=None), exitp))
    elif fam == "A5":
        lo, hi = [int(x) for x in v.get("window", [15, 75])]
        age = _series(p, "age_true")
        mask = ((age >= lo) & (age <= hi) & ~((age >= 160) & (age <= 195))
                & (close > _series(p, "listing_avwap_raw"))
                & (close > _series(p, "high10_prior_raw")))
        for _, r in p[mask.fillna(False)].iterrows():
            if v.get("sponsorship"):
                evs = dual_events.get(str(r["symbol"]).upper(), [])
                if not any(str(fd) <= str(r["session"]) for fd, _, _ in evs):
                    continue
            stop = StopPlan(kind="structure", lookback=1 if v.get("tight_stop") else 5,
                            max_adr=None if v.get("tight_stop") else 2.0)
            sig = _sig_from_row(r, EntryPlan(kind="next_open", max_delay=1), stop, exitp)
            sig._listing_locked_fraction = r.get("listing_locked_fraction")
            out.append(sig)
    elif fam == "A7":
        n = int(v.get("high_n", 20))
        high_col = f"high{n}_prior_raw" if f"high{n}_prior_raw" in p.columns else "high20_prior_raw"
        high_incl = np.maximum(_series(p, high_col).to_numpy(), _series(p, "bar_high_raw").to_numpy())
        mask = (close > _series(p, "sma50_raw")) & np.isfinite(high_incl) & (close >= _series(p, high_col))
        sub = p[mask.fillna(False)]
        for ridx, r in sub.iterrows():
            trig = float(high_incl[p.index.get_loc(ridx)]) * 1.0005
            stop = (StopPlan(kind="structure", lookback=1, max_adr=None) if v.get("tight_stop")
                    else StopPlan(kind="pct", pct=float(v.get("stop_pct", 2.55))))
            out.append(_sig_from_row(r, EntryPlan(kind="buy_stop", trigger=trig, max_delay=1), stop, exitp))
    return out


# ------------------------------------------------------------------------------------------ twins / simulation
def draw_twins(pool, signals, v, seed=SEED):
    if not signals or pool.empty:
        return [None] * len(signals)
    by_sess = {s: g for s, g in pool.groupby("session")}
    cache = {}
    out = []
    for sig in signals:
        g = by_sess.get(sig.session)
        if g is None or g.empty:
            out.append(None)
            continue
        info = cache.get(sig.session)
        if info is None:
            syms = g["symbol"].to_numpy(dtype=object)
            info = {
                "g": g,
                "idx": {str(s): i for i, s in enumerate(syms)},
                "sym": syms,
                "tier": g["tier"].to_numpy(dtype=object),
                "adr": pd.to_numeric(g["adr20Pct"], errors="coerce").to_numpy(dtype="float64"),
                "turn": pd.to_numeric(g["turnover20MedCr"], errors="coerce").to_numpy(dtype="float64"),
            }
            cache[sig.session] = info
        i = info["idx"].get(str(sig.symbol))
        if i is None:
            out.append(None)
            continue
        adr = float(info["adr"][i]) if _finite(info["adr"][i]) else sig.adr_pct
        mask = (info["tier"] == info["tier"][i]) & (info["sym"] != sig.symbol)
        if adr and _finite(adr) and adr > 0:
            ratio = info["adr"] / adr
            band = mask & (ratio >= 0.5) & (ratio <= 2.0)
            if band.any():
                mask = band
            else:
                dist = np.abs(np.log(np.where(ratio > 0, ratio, np.nan)))
                if np.isfinite(dist).any():
                    j = int(np.nanargmin(dist))
                    mask = np.zeros(len(mask), dtype=bool)
                    mask[j] = True
        mask &= info["turn"] >= LIQ_FLOOR
        idxs = np.nonzero(mask)[0]
        if idxs.size == 0:
            out.append(None)
            continue
        rng = np.random.default_rng(abs(hash((sig.session, sig.symbol, seed))) % (2 ** 32))
        pick = info["g"].iloc[int(idxs[int(rng.integers(0, len(idxs)))])]
        entry = sig.entry
        if entry.kind == "buy_stop":
            if v.get("family") == "A3":
                trig = float(pick.get("ep_flag_high_raw", pick.get("high20_prior_raw", pick["close_raw"]))) * 1.0005
            elif v.get("family") == "A7":
                n = int(v.get("high_n", 20))
                col = f"high{n}_prior_raw"
                trig = float(pick.get(col, pick.get("high20_prior_raw", pick["close_raw"]))) * 1.0005
            else:
                trig = float(pick.get("high10_prior_raw", pick["close_raw"])) * 1.0005
            entry = EntryPlan(kind="buy_stop", trigger=trig, max_delay=1)
        elif entry.kind == "limit":
            lim = float(pick["close_raw"]) * (1.0 - float(v.get("limit_adr", 0.5)) * float(pick["adr20Pct"]) / 100.0)
            entry = EntryPlan(kind="limit", trigger=lim, max_delay=1)
        else:
            entry = EntryPlan(kind="next_open", max_delay=1)
        stop = sig.stop
        if stop.kind == "fixed":
            if v.get("family") == "A3":
                lvl = float(pick.get("day1_low_raw", pick["low5_raw"])) * 0.999
            elif v.get("family") == "A9":
                lvl = float(pick["close_raw"]) * (1.0 - float(pick["adr20Pct"]) / 100.0)
            else:
                lvl = float(pick["low5_raw"]) * 0.999
            stop = StopPlan(kind="fixed", level=lvl)
        elif stop.kind == "pct":
            stop = StopPlan(kind="pct", pct=stop.pct)
        else:
            stop = StopPlan(kind="structure", lookback=stop.lookback, max_adr=stop.max_adr)
        tw = _sig_from_row(pick, entry, stop, replace(sig.exit))
        tw.regime = sig.regime
        tw.stop.min_adr = sig.stop.min_adr
        out.append(tw)
    return out


def ca_index(md, ca_events):
    out = {}
    for sym, d in ca_events:
        di = md.day.get(d)
        if di is not None:
            out.setdefault(sym, []).append(di)
    for v in out.values():
        v.sort()
    return out


def ca_near(ca, symbol, entry_day, exit_day, gap=2):
    arr = ca.get(symbol) or []
    if not arr:
        return False
    for anchor in (entry_day, exit_day):
        if anchor is None:
            continue
        j = int(np.searchsorted(arr, anchor - gap))
        if j < len(arr) and arr[j] <= anchor + gap:
            return True
    return False


def ca_in_window(md, ca, symbol, entry_day, exit_day):
    """Flagged corporate-action dates strictly inside [entry, exit]."""
    arr = ca.get(symbol) or []
    if not arr or entry_day is None or exit_day is None or exit_day < entry_day:
        return []
    lo = int(np.searchsorted(arr, entry_day))
    hi = int(np.searchsorted(arr, exit_day, side="right"))
    return [md.dates[int(d)] for d in arr[lo:hi]]


def _anomaly_reason(row):
    """Route a trade out of the statistics when its R is not an economic quantity.

    The R floor is the brief's guard: |R| > 60 means the risk denominator is
    degenerate (micro-ADR stops, fixed tier costs) or the path is a data fault.
    """
    r = row.get("rMultiple")
    if not _finite(r):
        return "non-finite or missing R"
    entry, stop = row.get("entryPrice"), row.get("initialStop")
    risk = float(entry) - float(stop) if _finite(entry) and _finite(stop) else None
    risk_pct = (risk / float(entry) * 100.0) if risk is not None and _finite(entry) and float(entry) > 0 else None
    if abs(float(r)) > MAX_ABS_R:
        return (f"|R|={abs(float(r)):.2f} > {MAX_ABS_R:g}; risk/share {risk:.6g}"
                f" ({risk_pct:.4f}% of entry); exit {row.get('exitReason')} on {row.get('exitDate')}")
    return None


def _mark_anomaly(md, ca, row, symbol, entry_day, exit_day):
    reason = _anomaly_reason(row)
    win = ca_in_window(md, ca, symbol, entry_day, exit_day)
    if win:
        row["windowCA"] = win
        row["caExcluded"] = True
    if reason and win:
        reason += f"; CA in window: {','.join(win[:6])}"
    row["anomaly"] = bool(reason)
    row["anomalyReason"] = reason
    entry, stop = row.get("entryPrice"), row.get("initialStop")
    if _finite(entry) and _finite(stop) and float(entry) > 0:
        row["riskPct"] = (float(entry) - float(stop)) / float(entry) * 100.0
    return bool(reason)


def _is_clean(row):
    return (bool(row.get("filled")) and not row.get("caExcluded")
            and not row.get("anomaly") and not row.get("universeExcluded"))


@lru_cache(maxsize=1)
def _study_etfs():
    return frozenset(D.load_etf_symbols())


def _simulate_candidate(md, sig):
    """Apply tradeability checks before simulating the entry-basis price path."""
    reason = None
    if sig.symbol in _study_etfs():
        reason = "etf"
    elif not _finite(sig.adr_pct) or sig.adr_pct < 0.5:
        reason = "adr20_lt_0.5"
    elif (_finite(getattr(sig, "_listing_locked_fraction", None))
          and sig._listing_locked_fraction > 0.5):
        reason = "listing_mostly_locked"
    if reason is None:
        fill = entry_fill(md, sig)
        if fill is not None:
            stop = resolve_stop(md, sig, fill["price"], fill["scale"], fill["signalScale"])
            if stop is not None:
                risk = fill["price"] - stop
                if risk < 0.25 * sig.adr_pct / 100.0 * fill["price"]:
                    reason = "risk_lt_0.25_adr"
                elif risk / fill["price"] * 100.0 < 0.1:
                    reason = "risk_pct_lt_0.1"
    if reason:
        return {"filled": False, "symbol": sig.symbol, "signalSession": sig.session,
                "reason": reason, "universeExcluded": reason}
    return simulate_trade(md, sig)


ANOMALY_KEYS = ("symbol", "signalSession", "entryDate", "exitDate", "entryPrice", "initialStop", "exitPrice",
                "exitReason", "rMultiple", "riskPct", "tier", "variant", "anomalyReason", "windowCA")


def _anomaly_export(rows, cap=2000):
    out = [{k: r.get(k) for k in ANOMALY_KEYS} for r in rows[:cap]]
    return {"count": len(rows), "truncated": len(rows) > cap, "rows": out}


def load_r3fix():
    out = {}
    for key, path in (("repro", REPRO), ("beforeAfter2022", R3FIX_VERIFY)):
        try:
            out[key] = json.load(open(path, encoding="utf-8"))
        except Exception:
            out[key] = None
    return out


def _trade_path_hit(md, sig, entry_day, entry_price, stop, target_r=1.2, loss_r=1.0):
    risk = entry_price - stop
    if risk <= 0:
        return None
    target = entry_price + target_r * risk
    loser = entry_price - loss_r * risk
    rec = md.S.get(sig.symbol)
    if rec is None:
        return None
    di = rec["i"]
    k = int(np.searchsorted(di, entry_day))
    # one scale for the whole path, as of the entry day, matching entry_price and stop
    eb = md.bar(sig.symbol, int(entry_day)) if k < len(di) else None
    scale = (eb["close"] / eb["adj_close"]) if eb and eb["adj_close"] > 0 else 1.0
    for j in range(k, len(di)):
        b = md.bar(sig.symbol, int(di[j]))
        if not b:
            continue
        hi = b["adj_high"] * scale
        lo = b["adj_low"] * scale
        if hi >= target and lo <= loser:
            return 1 if b["close"] >= b["open"] else 0
        if hi >= target:
            return 1
        if lo <= loser:
            return 0
        if j - k >= 120:
            return None
    return None


TRADE_KEYS = ("symbol", "entryDate", "exitDate", "entryPrice", "initialStop", "initialShares", "sharesAtExit",
              "exitPrice", "exitReason", "daysHeld", "pctReturn", "netPnl", "rMultiple", "maeR", "mfeR")


def _compact(out):
    return {k: out.get(k) for k in TRADE_KEYS}


def simulate_signals(md, signals, ca, keep_path=False):
    rows, keep = [], []
    for sig in signals:
        out = _simulate_candidate(md, sig)
        if not out.get("filled"):
            rows.append({"filled": False, "reason": out.get("reason"), "symbol": sig.symbol,
                         "signalSession": sig.session, "universeExcluded": out.get("universeExcluded")})
            keep.append(False)
            continue
        entry_day = md.day.get(out.get("entryDate") or "")
        exit_day = md.day.get(out.get("exitDate") or "")
        excluded = ca_near(ca, sig.symbol, entry_day, exit_day, 2)
        row = _compact(out)
        row.update({"filled": True, "signalSession": sig.session, "family": getattr(sig, "_family", None),
                    "variant": getattr(sig, "_variant", None), "caExcluded": bool(excluded),
                    "entryDay": entry_day, "exitDay": exit_day, "tier": sig.tier,
                    "adrPct": sig.adr_pct, "sector": sig.sector,
                    "entryDayNumber": (entry_day - md.day.get(sig.session, entry_day)) if entry_day is not None else None})
        anomaly = _mark_anomaly(md, ca, row, sig.symbol, entry_day, exit_day)
        if keep_path:
            row["hit12Before1r"] = None if anomaly else _trade_path_hit(md, sig, entry_day, out["entryPrice"], out["initialStop"])
        rows.append(row)
        keep.append(_is_clean(row))
    return rows, keep


def stamp_trade_states(rows, p, v):
    cols = ["symbol", "session", "router_state", "phase", "breadth_label", "pct_above_50d_tercile",
            "net_new_highs_sign", "vix_level_tercile", "vix_5d_sign", "fii_5d_sign", "fii_20d_sign",
            "fii_dii_combined_sign", "absorption_state", "fii_fut_long_decile", "fii_fut_10d_dir",
            "sector_rs_tercile", "sector_breadth_tercile", "adr_tier", "fno_flag", "circuit_band",
            "results_10d", "index_red_gt_half", "hurst_tercile", "episode", "deliv_z", "ticket_z",
            "close_gt_vwap", "ddr_rank_05", "base_count", "ma_touch_no", "sponsor_flag", "tier",
            "dvwap120_tercile", "dvwap120_band", "garch_vol_tercile", "garch_ratio_tercile"] + FEATURE_COLS
    have = [c for c in dict.fromkeys(cols) if c in p.columns]
    small = p[have].copy()
    small["liquidity_tier"] = small["tier"] if "tier" in small.columns else None
    key = small.set_index(["symbol", "session"])
    for r in rows:
        if not r.get("filled") or r.get("caExcluded") or r.get("anomaly"):
            continue
        try:
            q = key.loc[(str(r["symbol"]), str(r["signalSession"]))]
        except KeyError:
            continue
        if isinstance(q, pd.DataFrame):
            q = q.iloc[0]
        for c in have:
            r[c] = q.get(c)
        dv = r.get("deliv_z")
        r["deliv_z_bucket"] = "deliv_z_ge2" if _finite(dv) and float(dv) >= 2 else ("deliv_z_lt2" if _finite(dv) else None)
        tz = r.get("ticket_z")
        r["ticket_z_bucket"] = "ticket_z_ge1_5" if _finite(tz) and float(tz) >= 1.5 else ("ticket_z_lt1_5" if _finite(tz) else None)
        r["close_gt_vwap"] = "close_gt_avg" if _finite(q.get("close_gt_vwap")) and float(q.get("close_gt_vwap")) > 0 else "close_below_avg"
        bc = r.get("base_count")
        r["base_count_bucket"] = ("base_1_2" if _finite(bc) and float(bc) <= 2 else
                                  "base_3" if _finite(bc) and float(bc) == 3 else
                                  "base_4plus" if _finite(bc) else None)
        mt = r.get("ma_touch_no")
        r["ma_touch_bucket"] = ("first_ma_touch" if _finite(mt) and float(mt) <= 1 else
                                "later_ma_touch" if _finite(mt) else None)
        r["entry_day_number"] = ("day1_entry" if r.get("entryDayNumber") == 0 else
                                 "day2_entry" if r.get("entryDayNumber") == 1 else "later_entry")
        r["ddr_tercile"] = ("ddr_top" if _finite(r.get("ddr_rank_05")) and float(r.get("ddr_rank_05")) >= 2 / 3 else
                            "ddr_bottom" if _finite(r.get("ddr_rank_05")) and float(r.get("ddr_rank_05")) <= 1 / 3 else "ddr_mid")
        r["block_net_20d_sign"] = r.get("sponsor_flag")
        r["dual_sponsor_qoq"] = r.get("sponsor_flag")


def _variant_metrics(rows):
    rs = np.array([float(r["rMultiple"]) for r in rows if _finite(r.get("rMultiple"))], dtype="float64")
    if len(rs) == 0:
        return {"n": 0}
    wins, losses = rs[rs > 0], rs[rs < 0]
    days = np.array([float(r.get("daysHeld") or 0) for r in rows if _finite(r.get("rMultiple"))])
    mfe = np.array([float(r["mfeR"]) for r in rows if _finite(r.get("mfeR"))])
    mae = np.array([float(r["maeR"]) for r in rows if _finite(r.get("maeR"))])
    reasons = {}
    for r in rows:
        if _finite(r.get("rMultiple")):
            reasons[str(r.get("exitReason"))] = reasons.get(str(r.get("exitReason")), 0) + 1
    return {
        "n": int(len(rs)), "meanR": float(np.mean(rs)), "medianR": float(np.median(rs)),
        "sdR": float(np.std(rs, ddof=1)) if len(rs) > 1 else None,
        "maxR": float(np.max(rs)), "minR": float(np.min(rs)),
        "p99R": float(np.percentile(rs, 99)), "p01R": float(np.percentile(rs, 1)),
        "winRate": float(len(wins) / len(rs)),
        "payoff": float(np.mean(wins) / abs(np.mean(losses))) if len(wins) and len(losses) else None,
        "expectancyR": float(np.mean(rs)),
        "mfeR": float(np.mean(mfe)) if len(mfe) else None, "maeR": float(np.mean(mae)) if len(mae) else None,
        "holdingDays": float(np.mean(days)) if len(days) else None, "exitReasons": reasons,
        "top5Share": float(np.sort(rs)[-max(1, int(math.ceil(len(rs) * 0.05))):].sum() / rs.sum()) if rs.sum() != 0 else None,
        "riskPct": float(np.mean([(r.get("entryPrice", 0) - r.get("initialStop", 0)) / r.get("entryPrice", 1) * 100.0
                                  for r in rows if _finite(r.get("entryPrice")) and _finite(r.get("initialStop"))])),
        "equityPctAt03": float(np.mean(rs) * 0.3), "equityPctAt05": float(np.mean(rs) * 0.5),
        "best5": [{"symbol": r.get("symbol"), "date": r.get("entryDate"), "R": r.get("rMultiple"),
                   "exit": r.get("exitReason")} for r in sorted(rows, key=lambda r: float(r.get("rMultiple") or -1e9), reverse=True)[:5]
                 if _finite(r.get("rMultiple"))],
        "worst5": [{"symbol": r.get("symbol"), "date": r.get("entryDate"), "R": r.get("rMultiple"),
                    "exit": r.get("exitReason")} for r in sorted(rows, key=lambda r: float(r.get("rMultiple") or 1e9))[:5]
                  if _finite(r.get("rMultiple"))],
    }


def _paired_lift(fam_rows, twin_rows):
    pairs = []
    for a, b in zip(fam_rows, twin_rows):
        if (_is_clean(a) and _is_clean(b)
                and _finite(a.get("rMultiple")) and _finite(b.get("rMultiple"))):
            pairs.append((float(a["rMultiple"]), float(b["rMultiple"]), a.get("entryDate")))
    if not pairs:
        return {"n": 0}
    d = np.array([x[0] - x[1] for x in pairs])
    m, lo, hi, neff = _cluster_ci(d, [x[2] for x in pairs])
    _, _, p = _ttest_mean(d)
    return {"n": len(pairs), "meanLiftR": m, "ci95": [lo, hi], "p": p, "n_eff": neff,
            "familyMeanR": float(np.mean([x[0] for x in pairs])),
            "twinMeanR": float(np.mean([x[1] for x in pairs]))}


def load_variants():
    return json.load(open(PREREG, encoding="utf-8"))["variants"]


# ------------------------------------------------------------------------------------------ reconciliation / flow spread
def adr_reconciliation(md, cal):
    """One reconciliation of the panel ADR against web/tools/adr.py and a raw mean(H/L-1)."""
    try:
        from adr import adr20_pct
    except Exception:
        adr20_pct = None
    date = "2024-06-14"
    symbols = ["RELIANCE", "INFY", "TCS", "HDFCBANK", "SBIN"]
    p = load_panel(2024)
    rows = p[p["session"] == date]
    out = []
    for sym in symbols:
        rec = md.S.get(sym)
        if rec is None:
            continue
        k = md.pos(sym, md.day.get(date, -1))
        if k < 0:
            continue
        r = rows[rows["symbol"] == sym]
        panel_adr = float(r.iloc[0]["adr20Pct"]) if len(r) and _finite(r.iloc[0]["adr20Pct"]) else None
        lo = max(0, k - 20)
        h = rec["high"][lo:k]
        l = rec["low"][lo:k]
        c = rec["close"][lo:k + 1]
        canonical = None
        if adr20_pct is not None:
            try:
                canonical = adr20_pct(rec["high"][:k + 1].tolist(), rec["low"][:k + 1].tolist(),
                                      rec["close"][:k + 1].tolist(), rec["open"][:k + 1].tolist())
            except Exception:
                canonical = None
        hl = float(np.nanmean(h / np.where(l > 0, l, np.nan) - 1.0) * 100.0) if len(h) else None
        out.append({"symbol": sym, "session": date, "panelAdr20Pct": panel_adr,
                    "adrPyPct": canonical, "rawMeanHlPct": hl,
                    "panelVsAdrPy": (panel_adr / canonical) if _finite(panel_adr) and _finite(canonical) and canonical else None,
                    "panelVsRawHl": (panel_adr / hl) if _finite(panel_adr) and _finite(hl) and hl else None})
    return {"definition": "panel adr20Pct = mean(H-L over prior 20 bars) / today's close * 100; the canonical web/tools/adr.py is the same definition with a split guard; raw mean(H/L-1) is a different estimator and is not used for stops or bands",
            "rows": out}


def flow_spread(cal, idx):
    """Nifty 50 minus Smallcap 250 forward 10/20-day spread by FII index-futures long state."""
    out = {}
    if "fii_fut_long_decile" not in cal.columns:
        return out
    n50 = idx.get("NIFTY 50") or {}
    sc = idx.get("NIFTY SMALLCAP 250") or {}
    rows = []
    sessions = list(cal["session"])
    for i, s in enumerate(sessions):
        if i + 20 >= len(sessions):
            continue
        st = cal.iloc[i].get("fii_fut_long_decile")
        if st is None:
            continue
        s10, s20 = sessions[i + 10], sessions[i + 20]
        if not all(x in n50 for x in (s, s10, s20)) or not all(x in sc for x in (s, s10, s20)):
            continue
        r10 = (n50[s10] / n50[s] - 1.0) * 100.0 - (sc[s10] / sc[s] - 1.0) * 100.0
        r20 = (n50[s20] / n50[s] - 1.0) * 100.0 - (sc[s20] / sc[s] - 1.0) * 100.0
        rows.append({"state": st, "dir": cal.iloc[i].get("fii_fut_10d_dir"), "spread10": r10, "spread20": r20})
    if not rows:
        return out
    df = pd.DataFrame(rows)
    for key in ("state", "dir"):
        for val, g in df.groupby(key):
            out[f"{key}={val}"] = {"n": int(len(g)), "meanSpread10": float(g["spread10"].mean()),
                                    "meanSpread20": float(g["spread20"].mean())}
    return out


# ------------------------------------------------------------------------------------------ main run
# fable: per-year checkpoints. Attempt 3 of the full rerun (8 Nov) died in the LAST of 16 years after 4.9 h
# (RSS guard), with every year's rows held only in memory. Each finished year now lands on disk; a rerun with
# R3_RESUME=1 (default) reloads finished years instead of recomputing them. R3_RESUME=0 forces a clean pass.
CKPT_DIR = os.path.join(DIAG, "r3_year_ckpt")


def _ckpt_path(year):
    return os.path.join(CKPT_DIR, f"{year}.pkl")


def _ckpt_save(year, payload):
    import pickle
    os.makedirs(CKPT_DIR, exist_ok=True)
    tmp = _ckpt_path(year) + ".tmp"
    try:
        with open(tmp, "wb") as fh:
            pickle.dump(payload, fh, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(tmp, _ckpt_path(year))
        return True
    except Exception as e:  # noqa: BLE001 - a checkpoint failure must never abort the study
        print(f"  checkpoint {year} not written: {type(e).__name__}: {e}", flush=True)
        try:
            os.remove(tmp)
        except OSError:
            pass
        return False


def _ckpt_load(year, variant_ids):
    import pickle
    p = _ckpt_path(year)
    if os.environ.get("R3_RESUME", "1") == "0" or not os.path.exists(p):
        return None
    try:
        with open(p, "rb") as fh:
            payload = pickle.load(fh)
    except Exception as e:  # noqa: BLE001
        print(f"  checkpoint {year} unreadable ({type(e).__name__}); recomputing", flush=True)
        return None
    if payload.get("variantIds") != list(variant_ids):
        print(f"  checkpoint {year} has a different variant set; recomputing", flush=True)
        return None
    return payload


def run(quick_years=None, write_report_flag=True):
    t0 = time.time()
    os.makedirs(DIAG, exist_ok=True)
    flow = load_flow()
    cal = load_calendar()
    idx = load_index_history()
    macro = load_macro_inputs(cal, flow)
    cal = add_calendar_axes(cal, idx, macro)
    cal = add_market_state_axes(cal, idx)
    blocks = build_block_events(flow)
    dual, dual_events, block_syms, sponsor_counts = build_sponsorship(flow)
    sector_map = D.load_sector_map()
    md, ca_events = build_market_data()
    ca = ca_index(md, ca_events)
    ipo_map, ipo_meta = build_ipo_map(md)
    print(f"market data built: {len(md.symbols):,} symbols x {len(md.dates):,} sessions, {time.time()-t0:.0f}s", flush=True)
    cal = add_rho_axis(cal, md)
    print(f"rho axis done, {time.time()-t0:.0f}s", flush=True)
    cal_ep = {}
    for r in cal.itertuples(index=False):
        cal_ep[(r.session, "chop_R")] = r.chop_R
        cal_ep[(r.session, "chop_B")] = r.chop_B
        cal_ep[(r.session, "chop_any")] = r.chop_any
    variants = load_variants()
    years = sorted({int(d[:4]) for d in md.dates})
    if quick_years:
        years = quick_years
    all_rows = {v["id"]: [] for v in variants}
    clean_rows = {v["id"]: [] for v in variants}
    all_signals = {v["id"]: [] for v in variants}
    twin_rows = {v["id"]: [] for v in variants}
    anomalies = {v["id"]: [] for v in variants}
    abl_rows = []
    for year in years:
        if year < 2011:
            continue
        t_y = time.time()
        ck = _ckpt_load(year, [v["id"] for v in variants])
        if ck is not None:
            for v in variants:
                vid = v["id"]
                all_rows[vid].extend(ck["all_rows"][vid])
                twin_rows[vid].extend(ck["twin_rows"][vid])
                anomalies[vid].extend(ck["anomalies"][vid])
                all_signals[vid].extend(ck["all_signals"][vid])
                clean_rows[vid].extend(ck["clean_rows"][vid])
            if ck.get("abl") is not None:
                abl_rows.append(ck["abl"])
            print(f"features {year}: resumed from checkpoint ({ck.get('featureRows', 0):,} rows), {time.time()-t_y:.0f}s", flush=True)
            continue
        y_all = {v["id"]: [] for v in variants}
        y_twin = {v["id"]: [] for v in variants}
        y_anom = {v["id"]: [] for v in variants}
        y_sigs = {v["id"]: [] for v in variants}
        y_clean = {v["id"]: [] for v in variants}
        y_abl = None
        p = load_panel(year)
        p = p[p["session"] >= START]
        enrich = enrich_year(year, md, p, idx, sector_map, ipo_map, dual, block_syms, cal)
        # A9 signals for this year (deals feed coverage is 2026 only)
        year_blocks = blocks[blocks["date"].str[:4] == str(year)] if not blocks.empty else blocks
        for v in variants:
            sigs = signals_for_variant(enrich, v, dual_events)
            if v["family"] == "A9" and not year_blocks.empty:
                sigs.extend(_a9_signals(md, enrich, v, year_blocks))
            # the study is chop-only: simulate no signal outside the union chop calendar
            sigs = [s for s in sigs if cal_ep.get((s.session, "chop_any"), False)]
            for s in sigs:
                s._family = v["family"]
                s._variant = v["id"]
                if s.stop.min_adr is None:
                    s.stop.min_adr = 1.0 if v.get("tight_stop") else 0.5
            if sigs:
                rows, keep = simulate_signals(md, sigs, ca, keep_path=True)
                anomalies[v["id"]].extend([r for r in rows if r.get("anomaly")])
                twins = draw_twins(enrich, sigs, v, seed=SEED + abs(hash(v["id"])) % 10000)
                trows = []
                for tw in twins:
                    if tw is None:
                        trows.append({"filled": False})
                        continue
                    raw = _simulate_candidate(md, tw)
                    if raw.get("filled"):
                        out = _compact(raw)
                        out["filled"] = True
                        ed = md.day.get(out.get("entryDate") or "")
                        xd = md.day.get(out.get("exitDate") or "")
                        out["caExcluded"] = ca_near(ca, tw.symbol, ed, xd, 2)
                        out["signalSession"] = tw.session
                        _mark_anomaly(md, ca, out, tw.symbol, ed, xd)
                    else:
                        out = {"filled": False}
                    trows.append(out)
                stamp_trade_states(rows, enrich, v)
                stamp_trade_states(trows, enrich, v)
                all_rows[v["id"]].extend(rows)
                twin_rows[v["id"]].extend(trows)
                y_all[v["id"]].extend(rows)
                y_twin[v["id"]].extend(trows)
                y_anom[v["id"]].extend([r for r in rows if r.get("anomaly")])
                if v["id"] in PORTFOLIO_IDS:
                    ks = [s for s, k in zip(sigs, keep) if k]
                    kr = [r for r, k in zip(rows, keep) if k and r.get("filled")]
                    all_signals[v["id"]].extend(ks)
                    clean_rows[v["id"]].extend(kr)
                    y_sigs[v["id"]].extend(ks)
                    y_clean[v["id"]].extend(kr)
                print(f"  {year} {v['id']}: {len(sigs)} signals, {sum(1 for r in rows if r.get('filled'))} filled, {time.time()-t_y:.0f}s", flush=True)
        # ablation sample: chop rows only, capped per year; select the narrow frame before copying
        if len(enrich):
            chop_sessions = set(cal.loc[cal["chop_any"], "session"])
            keep_cols = [c for c in FEATURE_COLS if c in enrich.columns] + ["fwd5_adr", "fwd10_adr", "episode", "session", "symbol"]
            keep_cols = list(dict.fromkeys(keep_cols))
            ab = enrich.loc[enrich["session"].isin(chop_sessions), keep_cols]
            if len(ab) > 30000:
                ab = ab.sample(30000, random_state=SEED + year)
            y_abl = ab.copy()
            abl_rows.append(y_abl)
        print(f"features {year}: {len(enrich):,} rows, {time.time()-t_y:.0f}s", flush=True)
        _ckpt_save(year, {"variantIds": [v["id"] for v in variants], "featureRows": int(len(enrich)),
                          "all_rows": y_all, "twin_rows": y_twin, "anomalies": y_anom,
                          "all_signals": y_sigs, "clean_rows": y_clean, "abl": y_abl})
        del y_all, y_twin, y_anom, y_sigs, y_clean, y_abl
        del p, enrich
        gc.collect()
    # metrics
    metrics = {}
    for v in variants:
        rows = all_rows[v["id"]]
        clean = [r for r in rows if _is_clean(r)]
        twin_clean = [r for r in twin_rows[v["id"]] if _is_clean(r)]
        m = _variant_metrics(clean)
        m["excludedCA"] = sum(1 for r in rows if r.get("caExcluded"))
        m["unfilled"] = sum(1 for r in rows if not r.get("filled"))
        m["anomalies"] = sum(1 for r in rows if r.get("anomaly"))
        m["universeExclusions"] = {reason: sum(r.get("universeExcluded") == reason for r in rows)
                                   for reason in ("etf", "adr20_lt_0.5", "listing_mostly_locked",
                                                  "risk_lt_0.25_adr", "risk_pct_lt_0.1")}
        m["absRgt60"] = sum(abs(r["rMultiple"]) > MAX_ABS_R for r in clean)
        m["lockedEntries"] = sum(md.bar(r["symbol"], r["entryDay"])["high"] ==
                                  md.bar(r["symbol"], r["entryDay"])["low"] for r in clean)
        assert m["absRgt60"] == 0 and m["lockedEntries"] == 0
        m["windowCA"] = sum(1 for r in rows if r.get("filled") and r.get("windowCA"))
        m["riskPctLt01"] = sum(1 for r in clean if _finite(r.get("riskPct")) and float(r["riskPct"]) < 0.10)
        assert m["riskPctLt01"] == 0
        m["twin"] = _variant_metrics(twin_clean)
        m["lift"] = _paired_lift(rows, twin_rows[v["id"]])
        for def_name, chop_col in (("chop_R", "chop_R"), ("chop_B", "chop_B"), ("chop_any", "chop_any")):
            sub = [r for r in clean if r.get("episode") and cal_ep.get((r.get("signalSession"), chop_col), False)]
            m[def_name] = _variant_metrics(sub)
        m["episodes"] = {ep: _variant_metrics([r for r in clean if r.get("episode") == ep]) for ep, _, _ in EPISODES}
        metrics[v["id"]] = m
    wf = walk_forward(metrics, all_rows, twin_rows, variants)
    port = run_portfolios(md, all_signals, clean_rows, variants, cal_ep, cal)
    cells = state_cells(all_rows, variants)
    alpha = residual_alpha(all_rows, variants, cal, idx, md)
    abl = ablation(metrics, all_rows, variants, abl_rows, cal, md)
    out = {
        "attributionId": ATTR, "generatedAt": _now(),
        "panelMeta": json.load(open(os.path.join(CACHE, "panel", "panel_meta.json"), encoding="utf-8")),
        "ipoMeta": ipo_meta, "sponsorMeta": sponsor_counts,
        "chopCounts": {"sessions": int(len(cal)), "chop_R": int(cal["chop_R"].sum()),
                       "chop_B": int(cal["chop_B"].sum()), "chop_any": int(cal["chop_any"].sum()),
                       "byEpisode": {ep: int(((cal["episode"] == ep) & cal["chop_any"]).sum()) for ep, _, _ in EPISODES}},
        "episodes": [{"id": a, "start": b, "end": c,
                      "chopSessions": int(((cal["episode"] == a) & cal["chop_any"]).sum())} for a, b, c in EPISODES],
        "variants": [{"id": v["id"], "family": v["family"], "teacher": v["teacher"], "label": v["label"],
                      "entry": v.get("entry"), "exit": v.get("exit"), "tight_stop": v.get("tight_stop"),
                      "metrics": metrics[v["id"]]} for v in variants],
        "walkForward": wf, "portfolio": port, "stateCells": cells, "residualAlpha": alpha,
        "ablation": abl, "macroCoverage": macro.get("coverage"),
        "adrReconciliation": adr_reconciliation(md, cal), "flowSpread": flow_spread(cal, idx),
        "anomalies": {vid: _anomaly_export(rows) for vid, rows in anomalies.items()},
        "r3fix": load_r3fix(),
        "ramWaitMinutes": float(os.environ.get("R3_RAM_WAIT_MINUTES", "0") or 0),
        "blockEvents": int(len(blocks)),
        "runtimeSeconds": round(time.time() - t0, 1),
    }
    with open(os.path.join(DIAG, "chop_edge_studies_2026-11-04.json"), "w", encoding="utf-8") as fh:
        json.dump(_jsonable(out), fh, indent=1)
    append_forward(out)
    if write_report_flag:
        write_report(out)
    print(json.dumps({"runtime": out["runtimeSeconds"], "variants": len(variants)}, indent=1))
    return out


def _a9_signals(md, enrich, v, blocks):
    sigs = []
    for ev in blocks.itertuples(index=False):
        sym = str(ev.symbol)
        rec = md.S.get(sym)
        if rec is None:
            continue
        ev_day = md.day.get(str(ev.date))
        if ev_day is None:
            continue
        di = rec["i"]
        k0 = int(np.searchsorted(di, ev_day))
        if k0 >= len(di):
            continue
        deal_scale = bar_scale(md, sym, ev_day)
        below = 0
        for j in range(k0 + 1, min(len(di), k0 + 40)):
            b = md.bar(sym, int(di[j]))
            if not b:
                continue
            cand_scale = b["close"] / b["adj_close"] if b["adj_close"] > 0 else 1.0
            eq_price = float(ev.price) * (cand_scale / deal_scale) if deal_scale > 0 else float(ev.price)
            c = float(b["close"])
            if c < eq_price:
                below += 1
            elif below >= int(v.get("pullback_sessions", 2)) and c > eq_price:
                row = enrich[(enrich["symbol"] == sym) & (enrich["session"] == md.dates[int(di[j])])]
                if not row.empty:
                    r = row.iloc[0]
                    stop = StopPlan(kind="fixed", level=eq_price * (1.0 - float(v.get("stop_adr", 1.0)) * float(r["adr20Pct"]) / 100.0))
                    s = _sig_from_row(r, EntryPlan(kind="next_open", max_delay=1), stop, _exit_plan(v))
                    s._family = v["family"]; s._variant = v["id"]
                    sigs.append(s)
                break
    return sigs


# ------------------------------------------------------------------------------------------ analysis stubs
def walk_forward(metrics, all_rows, twin_rows, variants):
    fam = {}
    for v in variants:
        fam.setdefault(v["family"], []).append(v["id"])
    out = {}
    for family, ids in fam.items():
        per_episode, oos_rows, oos_twin, in_rows = [], [], [], []
        for ei, (ep, _, _) in enumerate(EPISODES):
            if ei == 0:
                continue
            fit_eps = [e for e, _, _ in EPISODES[:ei]]
            best, best_score = None, -np.inf
            for vid in ids:
                rows = [r for r in all_rows[vid] if _is_clean(r) and r.get("episode") in fit_eps]
                if len(rows) < 10:
                    continue
                score = float(np.mean([r["rMultiple"] for r in rows if _finite(r.get("rMultiple"))]))
                if score > best_score:
                    best, best_score = vid, score
            if best is None:
                per_episode.append({"episode": ep, "chosen": None, "reason": "INSUFFICIENT-N in fit window"})
                continue
            ev = [r for r in all_rows[best] if _is_clean(r) and r.get("episode") == ep]
            et = [r for r in twin_rows[best] if _is_clean(r) and r.get("episode") == ep]
            m = _variant_metrics(ev)
            m["lift"] = _paired_lift(ev, et)
            m["chosen"] = best
            m["fitMeanR"] = best_score
            m["fitEpisodes"] = fit_eps
            per_episode.append({"episode": ep, **m})
            oos_rows.extend(ev)
            oos_twin.extend(et)
            in_rows.extend([r for r in all_rows[best] if _is_clean(r) and r.get("episode") in fit_eps])
        oos = _variant_metrics(oos_rows)
        oos["lift"] = _paired_lift(oos_rows, oos_twin)
        ins = _variant_metrics(in_rows)
        out[family] = {"perEpisode": per_episode, "outOfEpisode": oos, "inSample": ins}
    return out


def _curve_slice(curve, start, end):
    return [c for c in curve if start <= c["session"] <= end]


def _portfolio_slice(curve, trades, start, end):
    sub = _curve_slice(curve, start, end)
    if not sub:
        return {"cagr": None, "maxDrawdown": None, "trades": 0, "timeInCash": None}
    eq = np.array([c["equity"] for c in sub], dtype="float64")
    peak = np.maximum.accumulate(eq)
    dd = float(np.max(1.0 - eq / np.where(peak > 0, peak, np.nan))) if np.any(peak > 0) else None
    n = len(eq) - 1
    cagr = float((eq[-1] / eq[0]) ** (252.0 / n) - 1.0) if n > 0 and eq[0] > 0 and eq[-1] > 0 else None
    cash = float(np.mean([1.0 - (c.get("exposurePct") or 0.0) / 100.0 for c in sub]))
    tr = [t for t in trades if start <= str(t.get("exitDate") or "") <= end]
    return {"cagr": cagr, "maxDrawdown": dd, "trades": len(tr), "timeInCash": cash,
            "netPnl": float(sum(t.get("netPnl") or 0.0 for t in tr))}


def run_portfolios(md, all_signals, all_rows, variants, cal_ep, cal):
    out = {}
    cfg_a = PortfolioConfig(capital=150000, risk_pct=1.0, max_positions=8, heat_cap_pct=8.0)
    cfg_b = PortfolioConfig(capital=150000, risk_pct=2.0, max_positions=8, heat_cap_pct=12.0)
    regimes = {r.session: r.router_state for r in cal.itertuples(index=False)}
    for v in variants:
        vid = v["id"]
        if vid == "A1i":
            out[vid] = {"note": "Kalman exit is a per-trade study only; the portfolio engine has no Kalman trail"}
            continue
        if vid not in PORTFOLIO_IDS:
            out[vid] = {"note": "portfolio not run for this variant; the family's primary and tight/X-LUK representatives are in the portfolio table"}
            continue
        sigs = all_signals.get(vid, [])
        rows = all_rows.get(vid, [])
        clean = [s for s, r in zip(sigs, rows) if _is_clean(r)]
        entry = {}
        for def_name in ("chop_R", "chop_B", "chop_any"):
            sd = [s for s in clean if cal_ep.get((s.session, def_name), False)]
            if not sd:
                entry[def_name] = {"signals": 0}
                continue
            p = run_portfolio(md, sd, cfg_a, regimes)
            m = p["metrics"]
            ep = {}
            for name, a, b in EPISODES:
                ep[name] = _portfolio_slice(p["curve"], p["trades"], a, b)
            entry[def_name] = {"signals": len(sd), "cagr": m.get("cagr"), "maxDrawdown": m.get("maxDrawdown"),
                               "mar": m.get("mar"), "payoff": m.get("payoffRatio"), "expectancyR": m.get("expectancyR"),
                               "trades": m.get("trades"), "top5Share": m.get("top5Share"),
                               "top5SharePositive": m.get("top5SharePositive"),
                               "longestLosingStreak": m.get("longestLosingStreak"),
                               "timeInCash": 1.0 - (m.get("avgExposurePct") or 0.0) / 100.0,
                               "perEpisode": ep}
        # owner ULTRA_HIGH comparison on the primary union
        sd = [s for s in clean if cal_ep.get((s.session, "chop_any"), False)]
        p = run_portfolio(md, sd, cfg_b, regimes) if sd else {"metrics": {}, "curve": [], "trades": []}
        m = p.get("metrics", {})
        entry["ULTRA_HIGH"] = {"riskPct": 2.0, "heatPct": 12.0, "signals": len(sd),
                               "cagr": m.get("cagr"), "maxDrawdown": m.get("maxDrawdown"), "mar": m.get("mar"),
                               "payoff": m.get("payoffRatio"), "expectancyR": m.get("expectancyR"),
                               "trades": m.get("trades"), "top5Share": m.get("top5Share"),
                               "top5SharePositive": m.get("top5SharePositive"),
                               "longestLosingStreak": m.get("longestLosingStreak"),
                               "timeInCash": 1.0 - (m.get("avgExposurePct") or 0.0) / 100.0,
                               "perEpisode": {name: _portfolio_slice(p.get("curve", []), p.get("trades", []), a, b)
                                              for name, a, b in EPISODES}}
        out[vid] = entry
    return out


def _cell_stats(rows, key_fn, family_mean, label):
    groups = {}
    for r in rows:
        k = key_fn(r)
        if k is None or (isinstance(k, tuple) and any(x is None for x in k)) or k == "":
            continue
        groups.setdefault(k, []).append(r)
    out = []
    for k, rs in groups.items():
        n = len(rs)
        if n < MIN_CELL_N:
            continue
        vals = np.array([float(r["rMultiple"]) for r in rs if _finite(r.get("rMultiple"))])
        if len(vals) < MIN_CELL_N:
            continue
        mean, se, p = _ttest_mean(vals)
        neff = len({r.get("entryDate") for r in rs})
        lo, hi = (mean - 1.96 * se, mean + 1.96 * se) if _finite(se) else (None, None)
        shrunk = (len(vals) * mean + SHRINK_K * family_mean) / (len(vals) + SHRINK_K)
        out.append({"cell": label(k) if callable(label) else str(k), "n": int(len(vals)), "n_eff": neff,
                    "rawMeanR": float(mean), "shrunkMeanR": float(shrunk),
                    "liftR": float(shrunk - family_mean), "rawLiftR": float(mean - family_mean),
                    "ci95": [lo, hi], "p": p})
    return out


def state_cells(all_rows, variants):
    fam = {}
    for v in variants:
        fam.setdefault(v["family"], []).append(v["id"])
    # self-feedback is stamped within each variant before pooling
    for vid, rows in all_rows.items():
        ordered = sorted([r for r in rows if _is_clean(r) and _finite(r.get("rMultiple"))],
                         key=lambda r: str(r.get("entryDate") or ""))
        prior = []
        for r in ordered:
            if len(prior) >= 10:
                m = float(np.mean(prior[-10:]))
                r["self_feedback_10"] = "self_hot" if m > 0 else "self_cold"
            else:
                r["self_feedback_10"] = None
            prior.append(float(r["rMultiple"]))
    out = {}
    for family, ids in fam.items():
        rows = []
        for vid in ids:
            rows.extend([r for r in all_rows[vid] if _is_clean(r) and _finite(r.get("rMultiple"))])
        if len(rows) < MIN_CELL_N:
            out[family] = {"n": len(rows), "verdict": "INSUFFICIENT-N"}
            continue
        family_mean = float(np.mean([r["rMultiple"] for r in rows]))
        one = []
        for axis in AXES_1WAY:
            one.extend(_cell_stats(rows, lambda r, a=axis: r.get(a), family_mean, axis))
        two = []
        for i, a in enumerate(AXES_2WAY_CANDIDATES):
            for b in AXES_2WAY_CANDIDATES[i + 1:]:
                two.extend(_cell_stats(rows, lambda r, aa=a, bb=b: (r.get(aa), r.get(bb)), family_mean,
                                       lambda k: f"{a}={k[0]}|{b}={k[1]}"))
        allcells = one + two
        q = _fdr([c["p"] for c in allcells])
        for c, qq in zip(allcells, q):
            c["q"] = qq
        two_sorted = sorted(two, key=lambda c: abs(c["liftR"]), reverse=True)[:5]
        sign_changes = [c for c in allcells if (family_mean >= 0) != (c["liftR"] >= 0)]
        out[family] = {"n": len(rows), "pooledMeanR": family_mean, "oneWay": one,
                       "top2Way": two_sorted, "signChangingCells": sign_changes[:10],
                       "verdict": "PROMISING-IN-STATE" if any(c["q"] <= FDR_Q and c["liftR"] > 0 and c["n"] >= MIN_CELL_N for c in allcells)
                                  else "UNPROVEN"}
    return out


def residual_alpha(all_rows, variants, cal, idx, md):
    try:
        from tools.testlab.polykit.factors import momentum_factor
    except Exception:
        momentum_factor = None
    symbols = list(md.S.keys())
    T, N = len(md.dates), len(symbols)
    C = np.full((T, N), np.nan, dtype="float32")
    LIQ = np.zeros((T, N), dtype=bool)
    for j, sym in enumerate(symbols):
        rec = md.S[sym]
        di = rec["i"].astype(int)
        C[di, j] = rec["adj_close"].astype("float32")
        LIQ[di, j] = rec["turnover_cr"].astype("float32") >= LIQ_FLOOR
    if momentum_factor is not None:
        try:
            mom = momentum_factor(C, LIQ)
        except Exception:
            mom = np.full(T, np.nan)
    else:
        mom = np.full(T, np.nan)
    mkt = pd.Series(index=cal["session"], data=index_returns(cal, idx, "NIFTY 500"), dtype="float64")
    mom_s = pd.Series(mom, index=md.dates)
    fam = {}
    for v in variants:
        fam.setdefault(v["family"], []).append(v["id"])
    out = {}
    for family, ids in fam.items():
        rows = []
        for vid in ids:
            rows.extend([r for r in all_rows[vid] if _is_clean(r)
                         and _finite(r.get("rMultiple")) and _finite(r.get("pctReturn"))])
        if len(rows) < MIN_CELL_N:
            out[family] = {"n": len(rows), "alphaPct": None, "verdict": "INSUFFICIENT-N"}
            continue
        ys, xs_m, xs_mom = [], [], []
        for r in rows:
            ed, xd = str(r.get("entryDate") or ""), str(r.get("exitDate") or "")
            if ed not in mkt.index or xd not in mkt.index:
                continue
            mi = mkt.index.get_loc(ed)
            xi = mkt.index.get_loc(xd)
            if xi <= mi:
                continue
            mr = float(np.nanprod(1.0 + mkt.iloc[mi + 1:xi + 1].to_numpy(dtype=float)) - 1.0)
            mm = float(np.nansum(mom_s.iloc[mi + 1:xi + 1].to_numpy(dtype=float)))
            ys.append(float(r["pctReturn"]))
            xs_m.append(mr * 100.0)
            xs_mom.append(mm * 100.0)
        if len(ys) < MIN_CELL_N:
            out[family] = {"n": len(ys), "alphaPct": None, "verdict": "INSUFFICIENT-N"}
            continue
        X = np.column_stack([np.ones(len(ys)), xs_m, xs_mom])
        y = np.array(ys)
        beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        resid = y - X @ beta
        dof = max(1, len(y) - X.shape[1])
        s2 = float(resid @ resid / dof)
        try:
            cov = s2 * np.linalg.inv(X.T @ X)
            se = math.sqrt(max(cov[0, 0], 0.0))
            t = float(beta[0] / se) if se > 0 else None
            p = math.erfc(abs(t) / math.sqrt(2.0)) if t is not None else None
        except np.linalg.LinAlgError:
            se, t, p = None, None, None
        out[family] = {"n": len(y), "alphaPct": float(beta[0]), "alphaSE": se, "alphaT": t, "alphaP": p,
                       "betaMarket": float(beta[1]), "betaMomentum": float(beta[2]),
                       "verdict": "PROMISING-IN-STATE" if p is not None and p <= FDR_Q and beta[0] > 0 else "UNPROVEN"}
    return out


def ablation(metrics, all_rows, variants, abl_rows, cal, md):
    out = {"ic": {}, "model": {}, "note": "chop sessions only; forward returns in ADR units; labels are +1.2R-before-1R for A1/A2 candidates"}
    if not abl_rows:
        return out
    ab = pd.concat(abl_rows, ignore_index=True)
    ab = ab[ab["episode"].notna()]
    out["rows"] = int(len(ab))
    # rank IC per episode
    from scipy.stats import spearmanr
    ic_rows = []
    numeric_cols = []
    for c in FEATURE_COLS:
        if c not in ab.columns:
            continue
        vals = pd.to_numeric(ab[c], errors="coerce")
        if vals.notna().sum() >= 500 and vals.nunique(dropna=True) > 5:
            numeric_cols.append(c)
    for c in numeric_cols:
        for target in ("fwd5_adr", "fwd10_adr"):
            per_ep = {}
            for ep, _, _ in EPISODES:
                sub = ab[ab["episode"] == ep]
                x = pd.to_numeric(sub[c], errors="coerce")
                y = pd.to_numeric(sub[target], errors="coerce")
                ok = x.notna() & y.notna()
                if ok.sum() < 200:
                    continue
                try:
                    rho, p = spearmanr(x[ok], y[ok], nan_policy="omit")
                except Exception:
                    continue
                if _finite(rho):
                    per_ep[ep] = {"ic": float(rho), "p": float(p) if _finite(p) else None, "n": int(ok.sum())}
            if not per_ep:
                continue
            oos_eps = [e for e in ("E2_2015_16", "E3_2018_19", "E4_2022", "E5_2025_26") if e in per_ep]
            mean_ic = float(np.mean([per_ep[e]["ic"] for e in oos_eps])) if oos_eps else None
            signs = [np.sign(per_ep[e]["ic"]) for e in oos_eps]
            ic_rows.append({"feature": c, "target": target, "outOfEpisodeIC": mean_ic,
                            "perEpisode": per_ep, "nEpisodes": len(oos_eps),
                            "signStable": bool(len(set(signs)) == 1) if signs else None})
    q = _fdr([row["perEpisode"].get("E5_2025_26", {}).get("p") for row in ic_rows])
    for row, qq in zip(ic_rows, q):
        row["qE5"] = qq
    out["ic"] = sorted(ic_rows, key=lambda r: abs(r["outOfEpisodeIC"] or 0), reverse=True)
    # supervised model for A1/A2 candidates
    cand = []
    for v in variants:
        if v["family"] not in ("A1", "A2"):
            continue
        for r in all_rows[v["id"]]:
            if _is_clean(r) and r.get("hit12Before1r") is not None and r.get("episode"):
                cand.append(r)
    if len(cand) < 100:
        out["model"] = {"n": len(cand), "verdict": "INSUFFICIENT-N"}
        return out
    if len(cand) > 120000:
        rng = np.random.default_rng(SEED)
        cand = [cand[i] for i in rng.choice(len(cand), 120000, replace=False)]
    cdf = pd.DataFrame(cand)
    cdf["y"] = pd.to_numeric(cdf["hit12Before1r"], errors="coerce")
    cdf = cdf[cdf["y"].isin([0, 1])].copy()
    Xcols = [c for c in numeric_cols if c in cdf.columns]
    for c in Xcols:
        cdf[c] = pd.to_numeric(cdf[c], errors="coerce")
    # tier code
    if "tier" in cdf.columns:
        cdf["tier_code"] = pd.factorize(cdf["tier"])[0].astype(float)
        Xcols.append("tier_code")
    med = cdf[Xcols].median(numeric_only=True)
    cdf[Xcols] = cdf[Xcols].fillna(med).fillna(0.0)
    pillars = [c for c in ("dist21_adr", "dist50_adr", "vdu_min4", "dcr", "tier_code") if c in Xcols]
    one = [c for c in ("vdu_min4",) if c in Xcols]
    try:
        from sklearn.metrics import roc_auc_score, log_loss
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
        from sklearn.linear_model import LogisticRegression
        from sklearn.ensemble import HistGradientBoostingClassifier
    except Exception:
        out["model"] = {"n": len(cdf), "verdict": "SKLEARN-UNAVAILABLE"}
        return out
    def run_model(cols, kind="logit"):
        aucs, losses, n_test = [], [], []
        for ei, (ep, _, _) in enumerate(EPISODES):
            if ei == 0:
                continue
            train = cdf[cdf["episode"].isin([e for e, _, _ in EPISODES[:ei]])]
            test = cdf[cdf["episode"] == ep]
            # purge the last 5 training sessions before the test episode
            if len(train) and len(test):
                t0 = str(test["session"].min())
                train = train[train["session"] < t0]
                if len(train):
                    cutoff = sorted(train["session"].unique())[-5:]
                    train = train[~train["session"].isin(cutoff)]
            if len(train) < 50 or len(test) < 20 or train["y"].nunique() < 2 or test["y"].nunique() < 2:
                continue
            Xtr, ytr = train[cols].to_numpy(float), train["y"].to_numpy(int)
            Xte, yte = test[cols].to_numpy(float), test["y"].to_numpy(int)
            if kind == "gbm":
                clf = HistGradientBoostingClassifier(max_iter=120, max_depth=2, learning_rate=0.05, random_state=SEED)
            else:
                clf = make_pipeline(StandardScaler(), LogisticRegression(C=0.1, class_weight="balanced", max_iter=1000))
            clf.fit(Xtr, ytr)
            prob = clf.predict_proba(Xte)[:, 1]
            aucs.append(float(roc_auc_score(yte, prob)))
            losses.append(float(log_loss(yte, prob)))
            n_test.append(len(yte))
        if not aucs:
            return {"auc": None, "logLoss": None, "n": 0}
        w = np.array(n_test, dtype=float)
        return {"auc": float(np.average(aucs, weights=w)), "logLoss": float(np.average(losses, weights=w)),
                "n": int(w.sum()), "perFoldAUC": aucs}
    out["model"] = {
        "n": int(len(cdf)), "targetRate": float(cdf["y"].mean()),
        "oneFeature": run_model(one), "fourPillar": run_model(pillars),
        "fullLogit": run_model(Xcols), "fullGBM": run_model(Xcols, "gbm"),
        "pillars": pillars, "features": Xcols,
        "verdict": "see out-of-episode AUC; no feature is promoted without forward paper",
    }
    # standardised full-logit coefficients (in-sample, descriptive)
    try:
        sc = StandardScaler()
        Xs = sc.fit_transform(cdf[Xcols].to_numpy(float))
        lr = LogisticRegression(C=0.1, class_weight="balanced", max_iter=1000).fit(Xs, cdf["y"].to_numpy(int))
        coef = sorted(zip(Xcols, lr.coef_[0]), key=lambda x: x[1], reverse=True)
        out["model"]["logitTopPositive"] = [{"feature": a, "coef": float(b)} for a, b in coef[:10]]
        out["model"]["logitTopNegative"] = [{"feature": a, "coef": float(b)} for a, b in coef[-10:]]
    except Exception:
        pass
    return out


def append_forward(out):
    triples = []
    for v in out.get("variants", []):
        m = v.get("metrics") or {}
        lift = m.get("lift") or {}
        if m.get("n", 0) >= MIN_CELL_N and _finite(lift.get("meanLiftR")) and float(lift["meanLiftR"]) > 0:
            ci = lift.get("ci95") or [None, None]
            if _finite(ci[0]) and float(ci[0]) > 0:
                triples.append({
                    "engine": "chop", "setup_id": v["id"], "state": "CHOP", "phase": None, "horizon": "episode",
                    "mechanics_baseline": v.get("label"),
                    "evidence": {"summary": f"matched-twin lift {lift['meanLiftR']:+.3f}R [{ci[0]:+.3f}, {ci[1]:+.3f}], n={m['n']}, N_eff={lift.get('n_eff')}",
                                 "n": m["n"], "n_eff": lift.get("n_eff"), "mean_lift_R": lift["meanLiftR"],
                                 "ci95_R": ci, "p_value": lift.get("p"), "q_value": None,
                                 "verdict": "PROMISING-IN-STATE", "source": "CHOP_EDGE_STUDIES_2026-11-04.md"},
                    "created": _now()})
    # state cells with FDR support
    for family, block in (out.get("stateCells") or {}).items():
        for c in block.get("oneWay", []) if isinstance(block, dict) else []:
            if c.get("q") is not None and float(c["q"]) <= FDR_Q and _finite(c.get("liftR")) and float(c["liftR"]) > 0:
                triples.append({
                    "engine": "chop", "setup_id": f"{family}:{c['cell']}", "state": c["cell"], "phase": family,
                    "horizon": "episode", "mechanics_baseline": f"family {family} pooled",
                    "evidence": {"summary": f"shrunk cell lift {c['liftR']:+.3f}R, n={c['n']}, N_eff={c['n_eff']}, q={c['q']:.3f}",
                                 "n": c["n"], "n_eff": c["n_eff"], "mean_lift_R": c["liftR"],
                                 "ci95_R": c.get("ci95"), "p_value": c.get("p"), "q_value": c.get("q"),
                                 "verdict": "PROMISING-IN-STATE", "source": "CHOP_EDGE_STUDIES_2026-11-04.md"},
                    "created": _now()})
    if not triples:
        return 0
    try:
        doc = json.load(open(FORWARD, encoding="utf-8"))
    except Exception:
        doc = {"schema": "satmaps-pe-forward-candidates-1", "candidates": []}
    # chop candidates are produced only by this study; drop the rejected 2022-only run's rows
    prior_chop = [c for c in doc.get("candidates", []) if c.get("engine") == "chop"]
    if prior_chop:
        doc["candidates"] = [c for c in doc.get("candidates", []) if c.get("engine") != "chop"]
    existing = {(c.get("engine"), c.get("setup_id"), c.get("state"), c.get("horizon"), c.get("phase"))
                for c in doc.get("candidates", [])}
    added = 0
    for t in triples:
        key = (t["engine"], t["setup_id"], t["state"], t["horizon"], t["phase"])
        if key in existing:
            continue
        doc.setdefault("candidates", []).append(t)
        existing.add(key)
        added += 1
    tmp = FORWARD + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1)
    os.replace(tmp, FORWARD)
    return added


def write_report(out):
    from tools.research.alpha.chop_report import write_report as _wr
    _wr(out, REPORT, ATTR)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--quick-years", default=None, help="comma-separated years for a plumbing run")
    ap.add_argument("--no-report", action="store_true")
    ap.add_argument("--backfill-macro", action="store_true")
    ap.add_argument("--report-only", action="store_true")
    ap.add_argument("--r3c", action="store_true", help="R3c only; requires exactly one --year; writes separate diagnostics")
    ap.add_argument("--year", type=int, help="single signal year for Phase B R3c")
    a = ap.parse_args(argv)
    if a.r3c:
        if a.year is None or a.quick_years or a.backfill_macro or a.report_only:
            ap.error("--r3c requires --year YYYY and cannot combine with R3 run/report/backfill switches")
        from tools.research.alpha.r3c import run_year
        run_year(a.year)
        return 0
    if a.year is not None:
        ap.error("--year requires --r3c")
    if a.backfill_macro:
        print(json.dumps(backfill_macro(), indent=1))
        return 0
    if a.report_only:
        d = json.load(open(os.path.join(DIAG, "chop_edge_studies_2026-11-04.json"), encoding="utf-8"))
        write_report(d)
        print(REPORT)
        return 0
    years = [int(x) for x in a.quick_years.split(",")] if a.quick_years else None
    run(quick_years=years, write_report_flag=not a.no_report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
