# tools/v08_phase0_coil_composite.py - D4 Phase 0: full COIL composite vs RMV alone.
#
#   py tools/v08_phase0_coil_composite.py
#
# Tests whether the 5-sensor COIL composite has more standalone signal than RMV alone
# (the D4 gate: kill any composite with ~zero signal before combining). Reports both.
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

ATTR = "attr-satmaps-v08-phase0-coil-composite-20260920-128"
OUT = Path(ROOT) / "design" / "data" / "v08_phase0_coil_composite.json"


def pearson(x, y):
    if len(x) < 3: return None
    x, y = np.array(x, dtype=float), np.array(y, dtype=float)
    sx, sy = x.std(), y.std()
    if sx == 0 or sy == 0: return None
    return round(float(np.corrcoef(x, y)[0, 1]), 4)


def inside_bars(highs, lows, lookback=5):
    n = 0
    for i in range(max(1, len(highs) - lookback), len(highs)):
        if highs[i] < highs[i-1] and lows[i] > lows[i-1]: n += 1
    return n


def volume_dryup(volumes, lookback=5):
    v = [x for x in volumes if x is not None and x > 0]
    if len(v) < 20: return None
    recent = sum(v[-5:]) / 5
    baseline = sum(v[-20:]) / 20
    return round(recent / baseline, 3) if baseline > 0 else None


def range_efficiency(closes, lookback=20):
    c = [x for x in closes if x is not None]
    if len(c) < lookback: return None
    seg = c[-lookback:]
    net = abs(seg[-1] - seg[0])
    churn = sum(abs(seg[i] - seg[i-1]) for i in range(1, len(seg)))
    return round(net / churn, 3) if churn > 0 else None


def rmv_slope(highs, lows, closes, back=5, period=5):
    recent = []
    for b in range(1, back + 1):
        i = len(closes) - b
        r, _ = compute_rmv(highs[:i+1], lows[:i+1], closes[:i+1], period=period)
        if r is not None: recent.append(r)
    if len(recent) < 2: return None
    return recent[-1] - recent[0]


def main():
    dates, by_sym = load_canonical_data(253)
    raw = (Path(ROOT) / "design" / "prototype" / "rts_data.js").read_text(encoding="utf-8")
    js = raw[raw.index("window.RTS = ") + len("window.RTS = "):].rstrip().rstrip(";")
    D = json.loads(js)
    cohort = [u["symbol"] for u in D["units"]]

    rmv_only, coil_full, fwd3, fwd5 = [], [], [], []

    for sym in cohort:
        s = by_sym.get(sym)
        if not s or len(s["closes"]) < 30: continue
        closes, highs, lows, opens = s["closes"], s["highs"], s["lows"], s["opens"]
        volumes = s.get("volumes", [None] * len(closes))
        n = len(closes)

        for i in range(20, n - 5):
            rmv, _ = compute_rmv(highs[:i+1], lows[:i+1], closes[:i+1], period=5)
            if rmv is None: continue

            if i + 3 >= n or i + 5 >= n: continue
            r3 = (closes[i+3] - closes[i]) / closes[i] * 100
            r5 = (closes[i+5] - closes[i]) / closes[i] * 100

            # full 5-sensor COIL (same weights as the desk)
            slope = rmv_slope(highs[:i+1], lows[:i+1], closes[:i+1])
            ib = inside_bars(highs[:i+1], lows[:i+1], 5)
            dry = volume_dryup(volumes[:i+1]) if len(volumes[:i+1]) >= 20 else None
            eff = range_efficiency(closes[:i+1], 20)

            coil = (rmv / 100 * 40) + (max(0, slope or 0) / 50 * 20) + \
                   ((1 - min(1, (dry or 1)))) * 20 + ((1 - (eff or 0))) * 20
            coil = min(100, max(0, coil))

            rmv_only.append(rmv)
            coil_full.append(coil)
            fwd3.append(r3)
            fwd5.append(r5)

    r_rmv_3 = pearson(rmv_only, fwd3) if fwd3 else None
    r_coil_3 = pearson(coil_full, fwd3) if fwd3 else None
    r_rmv_5 = pearson(rmv_only, fwd5) if fwd5 else None
    r_coil_5 = pearson(coil_full, fwd5) if fwd5 else None

    out = {
        "attribution_id": ATTR,
        "measure": "D4 Phase 0: RMV alone vs full 5-sensor COIL composite correlation to forward returns",
        "n_observations": len(fwd3),
        "n_symbols": len(cohort),
        "rmv_alone": {"pearson_r_3d": r_rmv_3, "pearson_r_5d": r_rmv_5},
        "coil_composite": {"pearson_r_3d": r_coil_3, "pearson_r_5d": r_coil_5},
        "verdict": "COIL adds signal over RMV" if (r_coil_3 and r_rmv_3 and abs(r_coil_3) > abs(r_rmv_3))
                   else "COIL does not add signal over RMV alone",
        "note": "Negative correlation = tighter bases produce higher forward returns (the hypothesis). "
                "Near-zero = no standalone signal -> kill the composite before combining.",
    }
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print(ATTR)
    print(f"  n={out['n_observations']} | symbols={out['n_symbols']}")
    print(f"  RMV alone:  r_3d={r_rmv_3}  r_5d={r_rmv_5}")
    print(f"  COIL full:  r_3d={r_coil_3}  r_5d={r_coil_5}")
    print(f"  verdict: {out['verdict']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
