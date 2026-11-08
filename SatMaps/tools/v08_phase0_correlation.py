# tools/v08_phase0_correlation.py - D4 Phase 0: COIL standalone correlation to forward returns.
#
#   py tools/v08_phase0_correlation.py
#
# For each cohort symbol, computes the COIL composite at every available decision session
# and the forward +3d and +5d returns from the canonical bhavcopy series. Reports Pearson r
# and Spearman rank correlation. This is the FEATURE_MATRIX D4 Phase 0 gate: kill or keep.
# No backtest claim - this is the correlation measurement.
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

ATTR = "attr-satmaps-v08-phase0-correlation-20260920-127"
OUT = Path(ROOT) / "design" / "data" / "v08_phase0_correlation.json"


def pearson(x, y):
    if len(x) < 3:
        return None
    x, y = np.array(x, dtype=float), np.array(y, dtype=float)
    sx, sy = x.std(), y.std()
    if sx == 0 or sy == 0:
        return None
    return round(float(np.corrcoef(x, y)[0, 1]), 4)


def spearman(x, y):
    if len(x) < 3:
        return None
    rx = pd.Series(x).rank().to_numpy()
    ry = pd.Series(y).rank().to_numpy()
    return pearson(rx, ry)


def main():
    dates, by_sym = load_canonical_data(253)
    raw = (Path(ROOT) / "design" / "prototype" / "rts_data.js").read_text(encoding="utf-8")
    js = raw[raw.index("window.RTS = ") + len("window.RTS = "):].rstrip().rstrip(";")
    D = json.loads(js)
    cohort = [u["symbol"] for u in D["units"]]

    coil_scores, fwd_3d, fwd_5d = [], [], []
    symbols_used = 0

    for sym in cohort:
        s = by_sym.get(sym)
        if not s or len(s["closes"]) < 30:
            continue
        closes = s["closes"]
        highs = s["highs"]
        lows = s["lows"]
        n = len(closes)

        # compute RMV series once (compute_rmv returns the last value, so we use truncated
        # arrays to get the series at each decision point — the v1 function is deterministic
        # over the prefix)
        for i in range(20, n - 5):
            rmv, _ = compute_rmv(highs[:i + 1], lows[:i + 1], closes[:i + 1], period=5)
            if rmv is None:
                continue

            # forward returns
            if i + 3 >= n or i + 5 >= n:
                continue
            r3 = (closes[i + 3] - closes[i]) / closes[i] * 100
            r5 = (closes[i + 5] - closes[i]) / closes[i] * 100
            coil_scores.append(rmv)
            fwd_3d.append(r3)
            fwd_5d.append(r5)
            symbols_used += 0  # counted once below

        symbols_used += 1

    pr3 = pearson(coil_scores, fwd_3d)
    pr5 = pearson(coil_scores, fwd_5d)
    sr3 = spearman(coil_scores, fwd_3d)
    sr5 = spearman(coil_scores, fwd_5d)

    out = {
        "attribution_id": ATTR,
        "measure": "D4 Phase 0: COIL (RMV) standalone correlation to forward returns",
        "note": "RMV is the primary tightness sensor; lower RMV = tighter coil. "
                "Negative correlation = tighter bases produce higher forward returns (the hypothesis). "
                "Correlation near zero = no signal -> kill the composite before combining.",
        "n_observations": len(coil_scores),
        "n_symbols": len(cohort),
        "pearson_r_3d": pr3, "pearson_r_5d": pr5,
        "spearman_rho_3d": sr3, "spearman_rho_5d": sr5,
        "verdict": "KEEP" if (pr3 is not None and abs(pr3) > 0.02) else "INSUFFICIENT_SIGNAL",
    }
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print(ATTR)
    print(f"  n={out['n_observations']} observations across {len(cohort)} symbols")
    print(f"  COIL (RMV) vs forward +3d: Pearson r = {pr3}, Spearman rho = {sr3}")
    print(f"  COIL (RMV) vs forward +5d: Pearson r = {pr5}, Spearman rho = {sr5}")
    print(f"  verdict: {out['verdict']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
