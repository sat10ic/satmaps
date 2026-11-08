# tools/v08_coil_eval.py - V08 clause 1: COIL formula specification + numeric fixtures.
#
#   py tools/v08_coil_eval.py
#
# Computes RMV (the primary tightness sensor) per cohort symbol from real bhavcopy OHLC via
# the v1 pipeline's compute_rmv function, plus the 5-day RMV slope (falling = coiling,
# permanently-low = perpetually tight). Emits design/data/v08_coil_evaluation.json with
# numeric fixtures per symbol and aggregates. No backtest claims - this is formula + data.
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

ATTR = "attr-satmaps-v08-coil-eval-20260920-124"
OUT = Path(ROOT) / "design" / "data" / "v08_coil_evaluation.json"


def evaluate_symbol(sym, s):
    """One RMV evidence record. Pure over `s`; shared by the eval CLI and the desk builder."""
    if not s or len(s["closes"]) < 15:
        return {"symbol": sym, "available": False,
                "note": "insufficient history (< 15 sessions)"}
    rmv, warmup = compute_rmv(s["highs"], s["lows"], s["closes"], period=5)
    if rmv is None:
        return {"symbol": sym, "available": False,
                "note": "warmup gap (< 15 sessions)"}
    # 5-day RMV slope: falling = coiling, rising = loosening
    recent_rmv = []
    for back in range(1, 6):
        i = len(s["closes"]) - back
        r, _ = compute_rmv(s["highs"][:i + 1], s["lows"][:i + 1], s["closes"][:i + 1], period=5)
        if r is not None:
            recent_rmv.append(r)
    slope = round(recent_rmv[-1] - recent_rmv[0], 2) if len(recent_rmv) >= 2 else None
    return {
        "symbol": sym,
        "rmv": round(rmv, 2),
        "rmv_slope_5d": slope,
        "tight": rmv <= 15,
        "ultra_tight": rmv <= 10,
        "falling": slope is not None and slope < 0,
        "available": True,
    }


def main():
    dates, by_sym = load_canonical_data(253)

    raw = (Path(ROOT) / "design" / "prototype" / "rts_data.js").read_text(encoding="utf-8")
    js = raw[raw.index("window.RTS = ") + len("window.RTS = "):].rstrip().rstrip(";")
    D = json.loads(js)
    cohort = [u["symbol"] for u in D["units"]]

    features = [evaluate_symbol(sym, by_sym.get(sym)) for sym in cohort]

    tight = [f for f in features if f.get("tight")]
    ultra = [f for f in features if f.get("ultra_tight")]
    falling = [f for f in features if f.get("falling")]
    out = {
        "attribution_id": ATTR,
        "spec": {
            "formula": "RMV = smoothed(bar_range / peak_atr3_last3) * 50, capped 100; slope = 5d change",
            "tight_threshold": "<= 15 (VCP Stage II)",
            "ultra_tight_threshold": "<= 10 (Stage I)",
            "warmup_sessions": 15,
            "source": "canonical bhavcopy OHLC via load_canonical_data + compute_rmv (v1 pipeline, by import)",
        },
        "cohort": len(cohort),
        "available": sum(1 for f in features if f.get("available")),
        "tight_count": len(tight),
        "ultra_tight_count": len(ultra),
        "falling_count": len(falling),
        "features": features,
    }
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8")

    print(ATTR)
    print(f"  cohort {out['cohort']} | available {out['available']} | tight {out['tight_count']} | ultra {out['ultra_tight_count']} | falling {out['falling_count']}")
    for f in features:
        if f.get("available"):
            print(f"  {f['symbol']:<14} RMV={f['rmv']:<7} slope={f['rmv_slope_5d']}  {'TIGHT' if f['tight'] else ''}{' ULTRA' if f['ultra_tight'] else ''}{' FALLING' if f['falling'] else ''}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
