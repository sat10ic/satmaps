"""Seeded matched random controls: same session, same liquidity tier, same ADR band."""
from __future__ import annotations

import math
import zlib
from dataclasses import replace

import numpy as np
import pandas as pd

from . import data as D
from .sim import EntryPlan, ExitPlan, Signal, StopPlan


def _rng(session: str, symbol: str, seed: int) -> np.random.Generator:
    x = zlib.crc32(f"{session}|{symbol}|{seed}|control".encode()) ^ (int(seed) * 2654435761)
    return np.random.default_rng(x & 0xFFFFFFFF)


def draw_controls(panel: pd.DataFrame, candidates: list[Signal], seed: int = 0, k: int = 1,
                  adr_band: tuple[float, float] = (0.5, 2.0), trigger_buffer: float = 0.0005,
                  exclude: set[str] | None = None) -> list[Signal]:
    if not candidates or panel.empty:
        return []
    exclude = exclude or set()
    need = {c.session for c in candidates}
    sub = panel[panel["session"].isin(need)]
    by_sess = {s: g for s, g in sub.groupby("session")}
    out: list[Signal] = []
    for c in candidates:
        g = by_sess.get(c.session)
        if g is None or g.empty:
            continue
        row = g[g["symbol"] == c.symbol]
        if row.empty:
            continue
        row = row.iloc[0]
        tier = row.get("tier", c.tier)
        adr = row.get("adr20Pct")
        if adr is None or not np.isfinite(adr) or adr <= 0:
            adr = c.adr_pct
        pool = g[(g["tier"] == tier) & (g["symbol"] != c.symbol) & (~g["symbol"].isin(exclude))]
        if adr is not None and np.isfinite(adr) and adr > 0 and len(pool):
            ratio = pool["adr20Pct"] / float(adr)
            band = pool[(ratio >= adr_band[0]) & (ratio <= adr_band[1])]
            if len(band) >= k:
                pool = band
            else:
                dist = (np.log(ratio.where(ratio > 0))).abs()
                pool = pool.assign(_dist=dist).sort_values(["_dist", "symbol"]).head(max(k, 1))
        pool = pool[pool["high20"].notna() & pool["low5"].notna()]
        if pool.empty:
            continue
        pool = pool.sort_values("symbol")
        order = _rng(c.session, c.symbol, seed).permutation(len(pool))
        for j in order[:k]:
            r = pool.iloc[int(j)]
            trig = float(r["high20"]) * (1.0 + trigger_buffer)
            out.append(Signal(
                symbol=str(r["symbol"]), session=c.session, tier=str(r.get("tier", tier)),
                adr_pct=float(r["adr20Pct"]) if pd.notna(r["adr20Pct"]) else None,
                entry=EntryPlan(kind="buy_stop", trigger=trig), stop=StopPlan(kind="structure", lookback=5, max_adr=2.0),
                exit=replace(c.exit), band_pct=c.band_pct, score=0.0,
                sector=r.get("sector") if isinstance(r.get("sector"), str) else c.sector,
                adv_cr=float(r["turnover20MedCr"]) if pd.notna(r["turnover20MedCr"]) else None,
            ))
    return out
