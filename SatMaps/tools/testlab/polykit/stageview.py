"""Round 4: stage.py (Stage-2 detector) on bars sliced to <= t, via a causal history adapter.

stage.py reads a study-history object H with: ok(j), present(j), dates, n, adj() (with c, h, l lists), ema(n) (list), ext (dict), _cache.
StageView exposes exactly that for ONE stock, built from bars 0..t only. Its ema(n) is the causal EMA on those bars.
The nightly structure.json is NOT used: stage2_at is computed from bars, as the round-4 brief asks.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from . import ops

ROOT = Path(__file__).resolve().parents[3]
WEB_TOOLS = ROOT / "web" / "tools"


def _stage():
    if str(WEB_TOOLS) not in sys.path:
        sys.path.insert(0, str(WEB_TOOLS))
    import stage  # noqa: WPS433  (read-only detector)
    return stage


def _fin(x) -> bool:
    return x is not None and isinstance(x, (int, float, np.floating)) and math.isfinite(float(x))


class StageView:
    def __init__(self, dates, o, h, l, c):
        self.dates = list(dates)
        self.n = len(self.dates)
        self._c = np.asarray(c, dtype=float)
        self._h = np.asarray(h, dtype=float)
        self._l = np.asarray(l, dtype=float)
        self._o = np.asarray(o, dtype=float)
        self._cache = {}
        self.ext = {}
        self._adj = SimpleNamespace(c=[float(x) if np.isfinite(x) else None for x in self._c],
                                    h=[float(x) if np.isfinite(x) else None for x in self._h],
                                    l=[float(x) if np.isfinite(x) else None for x in self._l],
                                    o=[float(x) if np.isfinite(x) else None for x in self._o])

    def ok(self, j: int) -> bool:
        return 0 <= j < self.n and bool(np.isfinite(self._c[j]))

    def present(self, j: int) -> bool:
        return self.ok(j)

    def adj(self):
        return self._adj

    def ema(self, n: int):
        key = ("ema", n)
        if key not in self._cache:
            e = ops.ema(self._c.reshape(-1, 1), n)[:, 0]
            self._cache[key] = [float(x) if np.isfinite(x) else None for x in e]
        return self._cache[key]


def view_at(P: dict, j: int, t: int) -> StageView:
    sl = slice(0, t + 1)
    return StageView(P["dates"][sl], P["o"][sl, j], P["h"][sl, j], P["l"][sl, j], P["c"][sl, j])


def stage2_fired(P: dict, j: int, t: int) -> bool:
    """stage.stage2_at on bars <= t: fired = Stage-2 aligned, daily 50 > 200 EMA, close within the 52-week band, Stage-1 base before."""
    st = _stage()
    view = view_at(P, j, t)
    res = st.stage2_at(view, view.n - 1)
    return bool(res and res.get("fired"))
