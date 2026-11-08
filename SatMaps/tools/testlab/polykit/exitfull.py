"""Round 4: full exit outcomes for events and controls, with every trail and supply resolved as-of entry.

Panel cache (built once per panel): archetypes.Bars per stock (its EMA10 / EMA21 / SMA50 are causal), EMA5, and the Kalman filter
(kalman.kalman_series over the whole panel with results re-init). kalman_series is a causal FILTER: the value at t uses bars <= t only.
Per trade (entry = day-1 open):
  supply  = archetypes.first_supply(bars.h, t, entry): nearest prior swing high above entry, bars <= signal day t
  choice  = archetypes.ma_respect_selector(bars, t, kalman_level=L): the SELECT trail, fixed at entry, bars <= t
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

from . import exits, ops
from . import run as runmod

EPS = 1e-9

ROOT = Path(__file__).resolve().parents[3]
WEB_TOOLS = ROOT / "web" / "tools"
K_FWD = 20


def _mods():
    if str(WEB_TOOLS) not in sys.path:
        sys.path.insert(0, str(WEB_TOOLS))
    import archetypes  # noqa: WPS433
    import kalman  # noqa: WPS433
    return archetypes, kalman


def reinit_matrix(P: dict) -> np.ndarray:
    """(T, N) results re-init sessions for the Kalman filter (kalman.results_reinit: results_backfill published_at)."""
    _, K = _mods()
    return K.results_reinit(list(P["dates"]), [str(s) for s in P["syms"]])


class Panel:
    """Causal per-stock indicators for one panel (arrays are (T, N))."""

    def __init__(self, P: dict, reinit=None):
        A, K = _mods()
        self.P = P
        self.T, self.N = P["c"].shape
        self.ema5 = ops.ema(P["c"], 5)
        self.ema10 = np.full((self.T, self.N), np.nan)
        self.ema21 = np.full((self.T, self.N), np.nan)
        self.sma50 = np.full((self.T, self.N), np.nan)
        self._bars = {}
        for j in range(self.N):                      # indicators only: Bars objects are not cached for the whole panel
            b = A.Bars(str(P["syms"][j]), P["dates"], P["o"][:, j], P["h"][:, j], P["l"][:, j], P["c"][:, j], P["v"][:, j], avg={})
            self.ema10[:, j] = b.ema10
            self.ema21[:, j] = b.ema21
            self.sma50[:, j] = b.sma50
        avg = P.get("avg")
        rein = np.zeros((self.T, self.N), dtype=bool) if reinit is None else np.asarray(reinit, dtype=bool)
        kin = {"close": P["c"], "open": P["o"], "prev": P["prev"], "reinit": rein}
        if avg is not None:
            kin["avg"] = avg
        kser = K.kalman_series(kin)
        self.kal_trail = kser["trail"]
        self.kal_L = kser["L"]

    def bars_of(self, j: int):
        if j not in self._bars:
            A, _ = _mods()
            P = self.P
            self._bars[j] = A.Bars(str(P["syms"][j]), P["dates"], P["o"][:, j], P["h"][:, j], P["l"][:, j], P["c"][:, j],
                                   P["v"][:, j], avg={})
        return self._bars[j]


def entry_fill(O0, H0, stop_arr, trig_arr=None, ref_arr=None):
    """Fillability of the entry on the entry day (index 0 = signal day + 1). Returns (entry_price, filled) arrays; NaN entry = not filled.

    trig_arr False / None (signal-day close, no trigger): buy at the open; filled when the open is above the stop (E2).
    trig_arr True (explicit trigger = buy-stop level r): filled only if the entry-day HIGH reaches r; fill at max(open, r).
    A trigger that the day never reached is not filled, so no trade is booked at a price the market never offered.
    """
    O0, H0, stop = (np.asarray(x, dtype=float) for x in (O0, H0, stop_arr))
    if trig_arr is None:
        entry = O0.copy()
        filled = O0 > stop
    else:
        trig = np.asarray(trig_arr, dtype=bool)
        r = np.where(trig, np.asarray(ref_arr, dtype=float), np.nan)
        entry = np.where(trig, np.maximum(O0, r), O0)
        filled = np.where(trig, np.isfinite(r) & (H0 >= r - EPS), O0 > stop)
    entry = np.where(filled & np.isfinite(entry), entry, np.nan)
    return entry, filled & np.isfinite(entry)


def outcomes(version_id: str, pan: Panel, t_arr, j_arr, stop_arr, adr_arr, tier_arr, router_arr, cb_tab, cs_tab, K: int = K_FWD,
             trig_arr=None, ref_arr=None) -> dict:
    """Net R, exit kind and day for each (t, j) with entry at the day-1 open (round 5: trigger-aware, see entry_fill).
    router_arr: the router state on each signal day. netR is NaN where the entry was not fillable (refused, never booked)."""
    t_arr = np.asarray(t_arr, dtype=np.int64)
    j_arr = np.asarray(j_arr, dtype=np.int64)
    M = t_arr.size
    netR = np.full(M, np.nan)
    kind = np.zeros(M, dtype=np.int8)
    day = np.zeros(M, dtype=np.int16)
    censored = np.zeros(M, dtype=bool)
    if M == 0:
        return dict(netR=netR, kind=kind, day=day, supply=np.full(M, np.nan), choice=np.array([], dtype=object), filled=np.zeros(M, bool),
                    entry=np.full(M, np.nan), censored=censored, entry_missing=np.zeros(M, bool))
    P = pan.P
    rows = t_arr[:, None] + 1 + np.arange(K)[None, :]
    cols = np.broadcast_to(j_arr[:, None], rows.shape)
    O, H, L, C = P["o"][rows, cols], P["h"][rows, cols], P["l"][rows, cols], P["c"][rows, cols]
    entry, filled = entry_fill(O[:, 0], H[:, 0], stop_arr, trig_arr, ref_arr)
    triggered = np.zeros(M, bool) if trig_arr is None else np.asarray(trig_arr, dtype=bool)
    entry_missing = ~np.isfinite(O[:, 0]) | (triggered & ~np.isfinite(H[:, 0]))
    supply = np.full(M, np.nan)
    choice = np.array(["EMA21"] * M, dtype=object)
    trails_full = {"EMA5": pan.ema5[rows, cols], "EMA10": pan.ema10[rows, cols], "EMA21": pan.ema21[rows, cols],
                   "SMA50": pan.sma50[rows, cols], "KALMAN": pan.kal_trail[rows, cols]}
    A, _ = _mods()
    for e in range(M):
        if not filled[e]:
            continue                       # unfillable entries are never simulated (netR stays NaN)
        j = int(j_arr[e])
        t = int(t_arr[e])
        b = pan.bars_of(j)
        sup = A.first_supply(b.h, t, float(entry[e]))
        supply[e] = np.nan if sup is None else float(sup)
        choice[e] = A.ma_respect_selector(b, t, kalman_level=pan.kal_L[:, j])["choice"]
    for st in ("CHOPPY", "EXPANDING"):
        idx = np.flatnonzero((np.asarray(router_arr, dtype=object) == st) & filled)
        if idx.size == 0:
            continue
        leg = exits.leg_for(version_id, st)
        tier = np.asarray(tier_arr, dtype=np.int64)[idx]
        r = exits.simulate_leg(leg, entry[idx], entry[idx], np.asarray(stop_arr, float)[idx], np.asarray(adr_arr, float)[idx],
                               cb_tab[tier], cs_tab[tier], O[idx], H[idx], L[idx], C[idx],
                               {k: v[idx] for k, v in trails_full.items()}, K, supply=supply[idx], choice=choice[idx])
        netR[idx] = r["netR"]
        kind[idx] = r["exit_kind"]
        day[idx] = r["exit_day"]
        censored[idx] = r['censored']
    return dict(netR=netR, kind=kind, day=day, supply=supply, choice=choice, filled=filled, entry=entry, censored=censored,
                entry_missing=entry_missing)
