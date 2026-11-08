"""Event-time anchors and joint conditioning masks (round 2). Every mask is (T, N) bool on the SIGNAL session t and uses rows <= t.

Anchors (design.Spec.anchor):
  POST_FLUSH_DAY_N        days_since_flush == anchor_n (market_state, as-of per session, from states_cache)
  POST_FLUSH_RECLAIM      market_state reclaim_stage == anchor_n (1..3: the 4-step post-flush 20-EMA reclaim)
  GROUP_FIRST_ROTATION_DAY the stock's industry is in market_state first_rotation_5d on t. Industry = today_slice 'ind'
                           (CURRENT classification applied to history; stated assumption, same as market_state)
  RESULTS_DAY0            signal day = (results day 0) - 1. Day 0 = filing_day when timing is During or Pre (intraday / before open),
                           else the next session (After, Holiday). Source: results_backfill.jsonl
  IPO_LISTING_DAY         signal day = first traded bar of a stock listed inside the panel + anchor_n. Stocks already trading at
                           the panel start are not anchored (listing date unknown).

Joint dimensions:
  liquidity   tier of trailing 20-session median turnover (in run.prepare)
  footprint   footprint.footprint_at class on day t, computed LAZILY for candidate events from bars <= t (run.signal_events)
  catalyst    RESULTS_5D: a results filing whose filing_day falls in the 5 sessions t-4..t (as-of)
  stage       NOT BUILT: stage.stage2_at needs the study history object (H.ok, H.adj, H._cache). Refused in design.py.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
WEB_TOOLS = ROOT / "web" / "tools"
RESULTS_PATH = ROOT / "design" / "data" / "feeds" / "results_backfill.jsonl"
TODAY_SLICE = WEB_TOOLS.parent / "public" / "data" / "today_slice.json"
FOOTPRINT_LOOKBACK = 90          # bars of history handed to footprint.Prep (z windows need 60 prior + the signal bar)


def _footprint():
    if str(WEB_TOOLS) not in sys.path:
        sys.path.insert(0, str(WEB_TOOLS))
    import footprint  # noqa: WPS433
    return footprint


def results_filings(dates, syms, path=None) -> dict:
    """{symbol: [(filing_index, day0_index), ...]} for filings whose filing_day is inside `dates` (rows after the last date are ignored)."""
    ix = {d: i for i, d in enumerate(dates)}
    sx = {str(s): j for j, s in enumerate(syms)}
    lo, hi = dates[0], dates[-1]
    out: dict = {}
    with open(path or RESULTS_PATH, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            fd = str(r.get("filing_day") or "")[:10]
            sym = str(r.get("symbol") or "").upper()
            if not fd or fd < lo or fd > hi or sym not in sx or fd not in ix:
                continue
            fi = ix[fd]
            timing = r.get("timing")
            if timing in ("During", "Pre"):
                d0 = fi
            else:                      # After / Holiday: the reaction is the next session
                d0 = fi + 1
            out.setdefault(sx[sym], []).append((fi, d0))
    return out


def results_5d_mask(T: int, N: int, filings: dict) -> np.ndarray:
    m = np.zeros((T, N), dtype=bool)
    for j, rows in filings.items():
        for fi, _ in rows:
            m[fi:min(T, fi + 5), j] = True          # filing day t_f is visible on sessions t_f .. t_f+4 (as-of: the filing is known)
    return m


def results_day0_mask(T: int, N: int, filings: dict) -> np.ndarray:
    """Signal day = day0 - 1 for every filing."""
    m = np.zeros((T, N), dtype=bool)
    for j, rows in filings.items():
        for _, d0 in rows:
            t = d0 - 1
            if 0 <= t < T:
                m[t, j] = True
    return m


def listing_index(P) -> np.ndarray:
    """First traded session index per stock, or -1 when the stock already trades on the panel's first session."""
    c = np.asarray(P["c"], dtype=float)
    fin = np.isfinite(c)
    first = np.where(fin.any(axis=0), fin.argmax(axis=0), -1)
    first = np.where(first == 0, -1, first)
    return first


def anchor_mask(anchor: str, n: int, ctx: dict) -> np.ndarray:
    P = ctx["P"]
    T, N = P["c"].shape
    if anchor == "SIGNAL_DAY":
        return np.ones((T, N), dtype=bool)
    if anchor == "POST_FLUSH_DAY_N":
        dsf = ctx["dsf"]
        row = (dsf == n)
        return np.repeat(row[:, None], N, axis=1)
    if anchor == "POST_FLUSH_RECLAIM":
        rs = ctx["reclaim_stage"]
        row = (rs == n)
        return np.repeat(row[:, None], N, axis=1)
    if anchor == "GROUP_FIRST_ROTATION_DAY":
        ind = ctx.get("industry_of")          # (N,) object array, None where unknown
        if ind is None:
            raise ValueError("GROUP_FIRST_ROTATION_DAY needs ctx['industry_of'] (today_slice 'ind' map)")
        rot = ctx["first_rotation"]           # list per session of industry names
        m = np.zeros((T, N), dtype=bool)
        for t in range(T):
            names = rot[t] or []
            if names:
                m[t] = np.array([(x is not None and x in names) for x in ind], dtype=bool)
        return m
    if anchor == "RESULTS_DAY0":
        return ctx["results_day0"]
    if anchor == "IPO_LISTING_DAY":
        first = ctx["listing"]
        m = np.zeros((T, N), dtype=bool)
        for j in range(N):
            t = first[j] + n
            if first[j] >= 0 and 0 <= t < T:
                m[t, j] = True
        return m
    raise ValueError(f"unknown anchor {anchor!r}")


def footprint_class(P, j: int, t: int, arb: bool = False):
    """footprint.footprint_at class for stock j on session t, from bars t-LOOKBACK..t only."""
    fp = _footprint()
    lo = max(0, t - FOOTPRINT_LOOKBACK)
    bars = []
    for k in range(lo, t + 1):
        o, h, l, c = P["o"][k, j], P["h"][k, j], P["l"][k, j], P["c"][k, j]
        if not (np.isfinite(c) and np.isfinite(h) and np.isfinite(l)):
            bars.append(None)
            continue
        bars.append(fp.Bar(o=float(o), h=float(h), l=float(l), c=float(c), prev=float(P["prev"][k, j]) if np.isfinite(P["prev"][k, j]) else None,
                           avg=float(P["avg"][k, j]) if np.isfinite(P["avg"][k, j]) else None,
                           qty=float(P["v"][k, j]) if np.isfinite(P["v"][k, j]) else None,
                           turn=float(P["turn"][k, j]) if np.isfinite(P["turn"][k, j]) else None, trades=None,
                           dq=float(P["dq"][k, j]) if np.isfinite(P["dq"][k, j]) else None,
                           sym=None, d=None, auction=False))
    prep = fp.Prep(bars)
    out = fp.footprint_at(prep, len(bars) - 1, arb=arb)
    return out.get("class")


def load_industry(syms, industry_map=None) -> np.ndarray:
    ind = dict(industry_map or {})
    if industry_map is None and TODAY_SLICE.exists():
        d = json.loads(TODAY_SLICE.read_text(encoding="utf-8"))
        for r in d.get("rows", []):
            if r.get("s") and r.get("ind"):
                ind[str(r["s"]).upper()] = r["ind"]
    return np.array([ind.get(str(s).upper()) for s in syms], dtype=object)
