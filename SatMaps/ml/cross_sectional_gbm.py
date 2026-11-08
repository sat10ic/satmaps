"""Cross-sectional ranking test — the institutional question.

Attribution-ID: attr-satmaps-gbm-crosssec-20260920-056
Per-name direction (retrain_gbm_nse.py) asked "will THIS name be up in 4d".
Institutions ask: "rank ALL names today; does the ranking predict the realized
ranking?" Edge, if any, lives in decile spread + IC, not per-name hit rate.

Frozen before results: top-N by turnover universe; same GBM + 8 structural
features; per-test-year expanding-window train; score=P(up); per-session
Spearman IC (score vs 4d excess return) + top-vs-bottom decile spread of
excess returns. Bootstrap 95% CI (seed 42) on mean IC. Reference: published
cross-sectional ML IC ~ +0.02..+0.05 (Gu-Kelly-Xiu family).
"""
from __future__ import annotations
import os, sqlite3, sys
from collections import defaultdict
import numpy as np
from scipy.stats import spearmanr
from sklearn.ensemble import GradientBoostingClassifier

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from retrain_gbm_nse import DB, parse_date, features, censored, GBM_PARAMS

HORIZON = 4
N_UNIVERSE = int(os.environ.get("XS_N", "150"))
TEST_FROM = "2018-01-01"
BOOT_SEED, BOOT_N = 42, 1000


def load_all(cur, symbols):
    data = {}
    for sym in symbols:
        rows = cur.execute(
            "SELECT date,o,h,l,c,v FROM prices WHERE symbol=? ORDER BY date",
            (sym,)).fetchall()
        seen = {}
        for dt, o, h, l, c, v in rows:
            try:
                iso = parse_date(dt)
            except Exception:
                continue
            if None in (o, h, l, c):
                continue
            seen[iso] = (o, h, l, c, v or 0.0)
        if len(seen) >= 400:
            data[sym] = seen
    return data


def main():
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute("""SELECT symbol, SUM(v*c) t FROM prices GROUP BY symbol
                   ORDER BY t DESC LIMIT ?""", (N_UNIVERSE,))
    universe = [r[0] for r in cur.fetchall()]
    print(f"universe: {len(universe)} symbols", flush=True)
    data = load_all(cur, universe)
    con.close()
    print(f"loaded: {len(data)} symbols", flush=True)

    sym_feats, sym_fwd, by_date = {}, {}, defaultdict(list)
    for sym, seen in data.items():
        sess = sorted(seen.keys())
        O = [seen[s][0] for s in sess]; H = [seen[s][1] for s in sess]
        L = [seen[s][2] for s in sess]; C = [seen[s][3] for s in sess]
        V = [seen[s][4] for s in sess]
        for i in range(len(sess)):
            if i + HORIZON >= len(sess):
                break
            if censored(O, H, L, C, V, i):
                continue
            fv = features(O, H, L, C, V, i)
            if fv is None or None in fv:
                continue
            sym_feats[(sym, sess[i])] = fv
            sym_fwd[(sym, sess[i])] = C[i + HORIZON] / C[i] - 1.0
            by_date[sess[i]].append(sym)
    dates = sorted(d for d, v in by_date.items() if len(v) >= 20)
    print(f"examples: {len(sym_feats)}  xs-dates: {len(dates)}", flush=True)

    years = sorted({int(d[:4]) for d in dates if d >= TEST_FROM})
    ic_series, spread_series = [], []
    for yr in years:
        tr = [d for d in dates if d < f"{yr}-01-01"]
        te = [d for d in dates if d.startswith(str(yr))]
        if not tr or not te:
            continue
        Xtr, ytr = [], []
        for d in tr:
            for sym in by_date[d]:
                Xtr.append(sym_feats[(sym, d)])
                ytr.append(1 if sym_fwd[(sym, d)] > 0 else 0)
        if len(Xtr) < 2000:
            continue
        m = GradientBoostingClassifier(**GBM_PARAMS)
        m.fit(np.array(Xtr), np.array(ytr))
        yr_ics, yr_sp = [], []
        for d in te:
            syms = by_date[d]
            X = np.array([sym_feats[(sym, d)] for sym in syms])
            proba = m.predict_proba(X)[:, 1]
            raw = np.array([sym_fwd[(sym, d)] for sym in syms])
            excess = raw - raw.mean()
            ic, _ = spearmanr(proba, excess)
            if np.isfinite(ic):
                yr_ics.append(ic)
                order = np.argsort(proba)
                k = max(2, len(syms) // 10)
                yr_sp.append(float(excess[order[-k:]].mean()
                                   - excess[order[:k]].mean()))
        if yr_ics:
            print(f"{yr}: days={len(yr_ics):4d}  meanIC={np.mean(yr_ics):+.4f}"
                  f"  spread={np.mean(yr_sp)*100:+.2f}%/4d", flush=True)
            ic_series.extend(yr_ics)
            spread_series.extend(yr_sp)

    if ic_series:
        rng = np.random.default_rng(BOOT_SEED)
        a = np.asarray(ic_series)
        means = [float(np.mean(a[rng.integers(0, len(a), len(a))]))
                 for _ in range(BOOT_N)]
        ci = [round(float(np.percentile(means, 2.5)), 4),
              round(float(np.percentile(means, 97.5)), 4)]
        mic = float(np.mean(ic_series))
        verdict = ("EDGE (IC>0)" if ci[0] > 0 else
                   ("ANTI-EDGE" if ci[1] < 0 else "NO EDGE"))
        print(f"\nPOOLED days={len(ic_series)}  meanIC={mic:+.4f}  CI={ci}  "
              f"spread={np.mean(spread_series)*100:+.2f}%/4d  -> {verdict}")
        print("(reference: published cross-sectional ML IC ~ +0.02..+0.05)")


if __name__ == "__main__":
    main()
