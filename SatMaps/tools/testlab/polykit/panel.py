"""Bar panel from the bhav_store loader (float64 prices; turnover in Rs lakh). Only sessions <= upto are read.

Series preference per stock per session: EQ, then BE, then BZ (a stock with no usable row on a session is NaN that session).
Universe selection is NOT done here: universe.liquid_universe is the only universe rule (as-of, trailing turnover).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
WEB_TOOLS = ROOT / "web" / "tools"
SER_RANK = {"EQ": 0, "BE": 1, "BZ": 2}
FIELDS = ("o", "h", "l", "c", "prev", "turn", "v", "avg", "dq")


def _bs():
    if str(WEB_TOOLS) not in sys.path:
        sys.path.insert(0, str(WEB_TOOLS))
    import bhav_store  # noqa: WPS433
    return bhav_store


def load_panel(upto: str, since: str) -> dict:
    BS = _bs()
    ss = BS.sessions(upto=upto, since=since)
    dates = [d for d, _ in ss]
    per = []
    symset = set()
    for _, p in ss:
        best = {}
        for r in BS.rows(p):
            k = SER_RANK.get(r.get("ser"))
            if k is None or r.get("c") is None or r.get("h") is None or r.get("l") is None:
                continue
            b = best.get(r["sym"])
            if b is None or k < SER_RANK[b["ser"]]:
                best[r["sym"]] = r
        per.append(best)
        symset.update(best.keys())
    syms = sorted(symset)
    sx = {s: j for j, s in enumerate(syms)}
    T, N = len(dates), len(syms)
    P = {k: np.full((T, N), np.nan) for k in FIELDS}
    ser = np.zeros((T, N), dtype=np.int8)
    for t, best in enumerate(per):
        for s, r in best.items():
            j = sx[s]
            P["o"][t, j] = r["o"] if r.get("o") is not None else np.nan
            P["h"][t, j] = r["h"]
            P["l"][t, j] = r["l"]
            P["c"][t, j] = r["c"]
            P["prev"][t, j] = r["prev"] if r.get("prev") is not None else np.nan
            P["turn"][t, j] = r["turn"] if r.get("turn") is not None else np.nan
            P["v"][t, j] = r["v"] if r.get("v") is not None else np.nan
            P["avg"][t, j] = r["avg"] if r.get("avg") is not None else np.nan
            P["dq"][t, j] = r["dq"] if r.get("dq") is not None else np.nan
            ser[t, j] = 1 if r["ser"] == "EQ" else 2
    P.update(dates=dates, syms=syms, ser=ser)
    return P


def trailing_bars(P, j: int) -> int:
    """Number of finite close rows for stock j (diagnostic)."""
    return int(np.isfinite(P["c"][:, j]).sum())
