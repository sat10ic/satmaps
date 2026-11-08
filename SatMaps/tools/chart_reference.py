#!/usr/bin/env python3
"""Chart reference values for pixel-gate validation (Track A of the 2026-09-22 plan).

READ-ONLY. Loads the canonical store with enough warmup, computes the exact series
the workspace chart draws for its default window (CW_STATE.zoomBars = 40, panOffset 0,
i.e. the newest 40 sessions), and writes JSON for the browser pixel gate.

Usage:
    python tools/chart_reference.py SYMBOL [out.json]

The math reuses the BUILDER's own functions where they exist (DRY):
  * b.compute_rmv_series(opens, highs, lows, closes) -> smoothed RMV (row.rmvS)
  * b.extract_tight_zones(smoothed, highs, lows, dates) -> zones (row.rmvZones)
Independent implementations are used only where the builder has none:
  * ema_series / sma_series / donchian (the JS chart computes these client-side)
  * rme100 / rme250 (G65 spec: percentile rank of extension vs the PRIOR L e-values,
    self excluded -> both +/-100 edges reachable)

What this file deliberately does NOT cover yet (do not guess them):
  * AVWAP — the JS uses window.SatMapsIndicators.calculateAVWAP(candles, anchorIdx);
    replicate only after reading ui/js/indicators.js + the anchor selection in
    ui/js/chart_tv.js around the calculateAVWAP call site.
  * Base box geometry — validated browser-side against CW_STATE.row.baseHi/baseLo
    (the row's own documented levels; their store-correctness is the builder's fixtures' job).
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import build_theme_matrix as b  # noqa: E402  (main-guarded; same import pattern as tools/test_rmv_fidelity.py)

WINDOW = 40    # CW_STATE.zoomBars default at panOffset 0
WARMUP = 310   # >= 300 so the 250-lookback RME and the 150-SMA both have full warmup


def ema_series(vals: list[float], n: int) -> list[float]:
    if not vals:
        return []
    k = 2.0 / (n + 1.0)
    out: list[float] = []
    e = vals[0]
    for v in vals:
        e = v * k + e * (1.0 - k)
        out.append(e)
    return out


def sma_series(vals: list[float], n: int) -> list[float | None]:
    out: list[float | None] = []
    s = 0.0
    for i, v in enumerate(vals):
        s += v
        if i >= n:
            s -= vals[i - n]
        out.append(s / float(min(i + 1, n)) if i + 1 >= n else None)
    return out


def donchian(highs: list[float], lows: list[float], n: int = 20):
    hi: list[float | None] = [None] * len(highs)
    lo: list[float | None] = [None] * len(lows)
    for i in range(len(highs)):
        if i >= n - 1:
            hi[i] = max(highs[i - n + 1 : i + 1])
            lo[i] = min(lows[i - n + 1 : i + 1])
    return hi, lo


def rme(closes: list[float], ma_len: int, lookback: int) -> list[int | None]:
    """G65 spec: extension e_t = close/MA - 1; rank vs the PRIOR `lookback` e-values
    (self excluded); pct = count(e_i <= e_t)/lookback; rme = round(2*pct*100 - 100)."""
    ma = sma_series(closes, ma_len)
    ext: list[float | None] = [
        (closes[i] / ma[i] - 1.0) if ma[i] else None for i in range(len(closes))
    ]
    out: list[int | None] = [None] * len(closes)
    for t in range(len(closes)):
        if ext[t] is None or t < lookback or any(ext[t - k] is None for k in range(1, lookback + 1)):
            continue
        window = [ext[t - k] for k in range(1, lookback + 1)]
        cnt = sum(1 for x in window if x <= ext[t])
        out[t] = round(2.0 * (cnt / float(lookback)) * 100.0 - 100.0)
    return out


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: python tools/chart_reference.py SYMBOL [out.json]")
        return 2
    sym = sys.argv[1].strip().upper()
    out_path = (
        Path(sys.argv[2])
        if len(sys.argv) > 2
        else ROOT / "design/archive/market_map_check_20260921" / f"ref_{sym}.json"
    )

    dates, data = b.load_canonical_data(WARMUP)
    d = data.get(sym)
    if not d:
        print(f"REF FAIL: symbol {sym} not in canonical store")
        return 1
    closes = [float(x) for x in d["closes"]]
    highs = [float(x) for x in d["highs"]]
    lows = [float(x) for x in d["lows"]]
    opens = [float(x) for x in (d.get("opens") or closes)]
    sym_dates = list(d["dates"])
    n = len(closes)
    if n < WINDOW + 1:
        print(f"REF FAIL: only {n} bars loaded")
        return 1

    e10 = ema_series(closes, 10)
    e20 = ema_series(closes, 20)
    s50 = sma_series(closes, 50)
    s150 = sma_series(closes, 150)
    dhi, dlo = donchian(highs, lows, 20)
    rme100 = rme(closes, 20, 100)
    rme250 = rme(closes, 50, 250)

    # RMV + zones via the BUILDER's own functions (DRY; row.rmvS / row.rmvZones contract)
    rmv = None
    zones = None
    try:
        rmv = list(b.compute_rmv_series(opens, highs, lows, closes))
        zones = b.extract_tight_zones(rmv, highs, lows, sym_dates)
    except Exception as exc:  # pragma: no cover - report, never fake
        print(f"[note] rmv/zones unavailable: {exc}", file=sys.stderr)

    def tail(arr, k: int = WINDOW):
        if arr is None:
            return None
        return [
            None if x is None else round(float(x), 4)
            for x in list(arr)[-k:]
        ]

    off = n - WINDOW
    win_dates = [str(x) for x in sym_dates[-WINDOW:]]

    zones_json = None
    zones_win = None
    if zones is not None:
        try:
            zones_json = json.loads(json.dumps(
                [dict(z) if not isinstance(z, dict) else z for z in zones], default=str
            ))
        except Exception:
            zones_json = [str(z) for z in zones]
        # window-relative indices via dates when available
        zones_win = []
        for z in zones:
            if not isinstance(z, dict):
                continue
            zs = str(z.get("start") or z.get("startDate") or "")
            ze = str(z.get("end") or z.get("endDate") or "")
            try:
                a = win_dates.index(zs[:10]); bb = win_dates.index(ze[:10])
                zones_win.append([a, bb])
            except ValueError:
                continue

    payload = {
        "symbol": sym,
        "generated": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "window": WINDOW,
        "bars_loaded": n,
        "bars": [
            {
                "date": str(sym_dates[i]),
                "o": round(opens[i], 4),
                "h": round(highs[i], 4),
                "l": round(lows[i], 4),
                "c": round(closes[i], 4),
            }
            for i in range(n - WINDOW, n)
        ],
        "ema10": tail(e10),
        "ema20": tail(e20),
        "sma50": tail(s50),
        "sma150": tail(s150),
        "donchHi": tail(dhi),
        "donchLo": tail(dlo),
        "rme100": tail(rme100),
        "rme250": tail(rme250),
        "rmv": tail(rmv),
        "rmvZones": zones_json,
        "rmvZones_window": zones_win,
        "last_bar_index_in_series": n - 1,
        "notes": [
            "Series are tail(WINDOW) of the full loaded arrays; index 39 = newest bar.",
            "rmv/rme entries are None during warmup per the G65/G62 contracts.",
            "EMA seeded with the first loaded close (standard k=2/(n+1)); the JS chart "
            "seeds from the candle buffer - expect sub-0.1% drift on early bars, tight on the tail.",
        ],
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    print(
        f"REF OK: {out_path} bars={len(payload['bars'])} "
        f"rmv={'yes' if rmv else 'none'} zones={(len(zones) if zones else 0)} "
        f"rme250_last={payload['rme250'][-1]} rme100_last={payload['rme100'][-1]}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
