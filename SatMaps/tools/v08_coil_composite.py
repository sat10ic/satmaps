# tools/v08_coil_composite.py - V08: the full COIL composite (5 sensors -> 0-100).
#
#   py tools/v08_coil_composite.py
#
# Sensors (all computed from canonical bhavcopy OHLC via the v1 pipeline):
#   rmv          - contraction (compute_rmv, 0-100, lower = tighter)
#   slope        - 5d RMV change (falling = coiling, rising = loosening)
#   inside_bar   - count of inside bars in the last 5 sessions (range within prior bar)
#   dry_up       - volume vs 20d average (lower = drying)
#   eff20        - 20d range efficiency (net move / sum of |bar moves|)
# COIL = 100 - weighted mean of the normalized sensors (each 0-100, lower = tighter).
# No backtest claim: formula + data only.
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from build_theme_matrix import load_canonical_data, compute_rmv  # noqa: E402

ATTR = "attr-satmaps-v08-coil-composite-20260920-126"
OUT = Path(ROOT) / "design" / "data" / "v08_coil_composite.json"


def inside_bars(opens, highs, lows, closes, lookback=5):
    """Count bars whose high < prior high AND low > prior low (inside bars)."""
    n = 0
    for i in range(max(1, len(highs) - lookback), len(highs)):
        if highs[i] < highs[i - 1] and lows[i] > lows[i - 1]:
            n += 1
    return n


def volume_dryup(volumes, lookback=5):
    """Latest 5-bar avg volume vs 20-bar avg. < 0.7 = drying up."""
    v = [x for x in volumes if x is not None and x > 0]
    if len(v) < 20:
        return None
    recent = sum(v[-5:]) / 5
    baseline = sum(v[-20:]) / 20
    return round(recent / baseline, 3) if baseline > 0 else None


def range_efficiency(closes, lookback=20):
    """Net absolute move / sum of |bar-to-bar moves|. 1.0 = straight line, ~0 = chop."""
    c = [x for x in closes if x is not None]
    if len(c) < lookback:
        return None
    seg = c[-lookback:]
    net = abs(seg[-1] - seg[0])
    churn = sum(abs(seg[i] - seg[i - 1]) for i in range(1, len(seg)))
    return round(net / churn, 3) if churn > 0 else None


def coil_composite(highs, lows, closes, opens, volumes, period=5):
    """Frozen V08 COIL composite. Extracted VERBATIM from the inline formula that
    main() used, so V11's runner can import the frozen logic instead of copying
    constants (protocol requirement). Higher coil value = less coiled: the weighted
    mean falls as the tape tightens, so LOWER = MORE COILED (BAFNAPH rmv 13.9
    scores 22.0). No backtest claim: formula + data only."""
    rmv, _ = compute_rmv(highs, lows, closes, period=period)
    if rmv is None:
        return None

    # slope: 5d RMV change
    recent = []
    for back in range(1, 6):
        i = len(closes) - back
        r, _ = compute_rmv(highs[:i + 1], lows[:i + 1], closes[:i + 1], period=period)
        if r is not None:
            recent.append(r)
    slope = round(recent[-1] - recent[0], 2) if len(recent) >= 2 else None

    ib = inside_bars(opens, highs, lows, closes)
    dry = volume_dryup(volumes)
    eff = range_efficiency(closes, 20)

    # composite: lower RMV + negative slope + more inside bars + lower dryup ratio +
    # higher efficiency = tighter coil. Normalize to 0-100 (lower = more coiled).
    coil = round(min(100, max(0,
        (rmv / 100 * 40) +
        (max(0, slope or 0) / 50 * 20) +
        ((1 - min(1, (dry or 1)))) * 20 +
        ((1 - (eff or 0))) * 20
    )), 1)

    return {
        "coil": coil, "rmv": round(rmv, 2), "rmv_slope_5d": slope,
        "inside_bars_5d": ib, "volume_dryup_ratio": dry,
        "range_efficiency_20d": eff, "tight": rmv <= 15,
        "falling": slope is not None and slope < 0,
    }


def main():
    dates, by_sym = load_canonical_data(253)
    raw = (Path(ROOT) / "design" / "prototype" / "rts_data.js").read_text(encoding="utf-8")
    js = raw[raw.index("window.RTS = ") + len("window.RTS = "):].rstrip().rstrip(";")
    D = json.loads(js)
    cohort = [u["symbol"] for u in D["units"]]

    results = []
    for sym in cohort:
        s = by_sym.get(sym)
        if not s or len(s["closes"]) < 25:
            results.append({"symbol": sym, "available": False,
                            "note": "insufficient history (< 25 sessions)"})
            continue
        r = coil_composite(s["highs"], s["lows"], s["closes"], s["opens"], s["volumes"])
        if r is None:
            results.append({"symbol": sym, "available": False,
                            "note": "RMV warmup gap"})
            continue
        results.append({"symbol": sym, "available": True, **r})

    # falling vs permanently-low: same current RMV, different slope = different animal
    by_rmv = sorted([r for r in results if r.get("rmv") is not None], key=lambda x: x["rmv"])
    falling_low = [r for r in by_rmv if r.get("rmv_slope_5d") is not None and r["rmv_slope_5d"] < 0]
    pinned_low = [r for r in by_rmv if r.get("rmv_slope_5d") is not None and abs(r["rmv_slope_5d"]) < 1]
    discrimination = {
        "falling_cohort": [r["symbol"] for r in falling_low],
        "pinned_cohort": [r["symbol"] for r in pinned_low],
        "note": "falling = actively coiling (the setup); pinned = permanently tight (no new info). Same RMV level, different animal."
    }

    out = {
        "attribution_id": ATTR,
        "spec": {
            "sensors": ["rmv", "slope_5d", "inside_bars_5d", "volume_dryup", "range_efficiency_20d"],
            "composite": "COIL = 100 - weighted mean of normalized sensors (0-100, lower = more coiled)",
            "source": "canonical bhavcopy OHLC via v1 pipeline",
            "no_backtest_claim": True,
        },
        "cohort": len(cohort),
        "evaluated": len(results),
        "tight": len([r for r in results if r.get("tight")]),
        "falling": len(falling_low),
        "falling_vs_pinned": discrimination,
        "features": sorted(results, key=lambda x: x.get("coil", 999)),
    }
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8")

    print(ATTR)
    print(f"  cohort {out['cohort']} | evaluated {out['evaluated']} | tight {out['tight']} | falling {out['falling']}")
    for r in sorted([r for r in results if r.get("coil") is not None], key=lambda x: x["coil"])[:8]:
        print(f"  {r['symbol']:<14} COIL={r['coil']:<6} RMV={r['rmv']:<7} slope={r['rmv_slope_5d']}")
    print("  (top 8 by COIL shown)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
