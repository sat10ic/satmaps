"""Retrain-and-grade: gradient-boosted classifier on 14y NSE, frozen protocol.

Attribution-ID: attr-satmaps-gbm-retrain-20260920-054

The owner asked: "if Bucket-1 (predictive ML) were RETRAINED on our own 16y
NSE data, would it be better?" This is the honest experiment to answer it.

Design (frozen before any graded run, mirrors GLM PROTOCOL_LORENTZIAN -150):
  - Model: sklearn GradientBoostingClassifier (same class as XGBoost; xgboost
    pkg not installed). A boosted-tree ensemble on tabular features is exactly
    the "retrained Bucket-1" test.
  - Features (structural, computable from OHLCV, all PIT at session t):
      rmv (atr5/atr20), reactor (rvol20), rs63 (63d return %), adr (20d ATR%),
      dist_hi (% from 252d high), mom5, mom21, range_pos (close in day range).
    These are OUR structural state, not generic RSI/MACD.
  - Label: y = 1 if close[t+4] > close[t] else 0  (4-session forward, per
    protocol source basis). Exec-lag variant reported separately.
  - Censoring (SPEC 9.2): exclude from train AND score if |1d move|>20%
    (corp action) OR high==low (circuit lock) OR ADTV20 < 1 Cr.
  - Walk-forward: for each test year, train on ALL censored, labeled examples
    strictly before that year (expanding window). No future data in any fold.
  - Verdict: hit-rate of predicted-up on the test year minus the year's base
    up-rate, with bootstrap 95% CI (seed 42, 1000 resamples). APPROVED if CI
    floor > 0, REJECTED if ceiling < 0, else INSUFFICIENT. Min 100 events.

HONESTY: this is a falsification experiment, not a product. No threshold is
tuned after seeing results. The prior (from the Lorentzian thread) is that
directional prediction on priced-in structure carries no edge; the vol target
is the higher-prior alternative and is run as a separate arm.
"""
from __future__ import annotations
import os, sqlite3, sys
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

DB = r"C:\Users\satta\Downloads\koreanguy\SatMaps\data\lore_deep_glm.db"
HORIZON = 4
MIN_HIST = 60
ADTV_FLOOR_CR = 1.0
BOOT_SEED = 42
BOOT_N = 1000
MIN_EVENTS = 100
# frozen model hyperparams (not tuned on results)
GBM_PARAMS = dict(n_estimators=200, max_depth=3, learning_rate=0.05,
                  subsample=0.8, random_state=42)

_MONTHS = {"JAN":1,"FEB":2,"MAR":3,"APR":4,"MAY":5,"JUN":6,
           "JUL":7,"AUG":8,"SEP":9,"OCT":10,"NOV":11,"DEC":12}
def parse_date(s):
    d, mon, y = s.split("-")
    return f"{int(y):04d}-{_MONTHS[mon.upper()]:02d}-{int(d):02d}"

def atr_pct(h, l, c, n, i):
    if i + 1 < n + 1: return None
    trs = [max(h[j]-l[j], abs(h[j]-c[j-1]), abs(l[j]-c[j-1]))
           for j in range(i-n+1, i+1)]
    return (sum(trs)/n)/c[i]*100.0 if c[i] else None

def features(o, h, l, c, v, i):
    """Structural vector at i; None if insufficient history. All PIT."""
    if i + 1 < MIN_HIST: return None
    a5, a20 = atr_pct(h,l,c,5,i), atr_pct(h,l,c,20,i)
    if not a5 or not a20: return None
    rmv = a5/a20
    v20 = [x for x in v[i-20:i] if x]
    if not v20 or not v[i]: return None
    reactor = v[i]/(sum(v20)/len(v20))
    rs63 = (c[i]/c[i-63]-1.0)*100.0 if i >= 63 else 0.0
    adr = a20
    hi252 = max(h[max(0,i-252):i+1])
    dist_hi = (c[i]/hi252-1.0)*100.0 if hi252 else 0.0
    mom5 = (c[i]/c[i-5]-1.0)*100.0 if i >= 5 else 0.0
    mom21 = (c[i]/c[i-21]-1.0)*100.0 if i >= 21 else 0.0
    rng = h[i]-l[i]
    range_pos = ((c[i]-l[i])/rng) if rng > 0 else 0.5
    return [rmv, reactor, rs63, adr, dist_hi, mom5, mom21, range_pos]

def censored(o,h,l,c,v,i):
    """SPEC 9.2 censoring. True = exclude."""
    if i < 1: return True
    if h[i] == l[i]: return True                      # circuit lock
    if c[i-1] and abs(c[i]/c[i-1]-1.0) > 0.20: return True  # corp action
    if i >= 20:
        adtv = sum(v[j] for j in range(i-20, i))/20.0
        # turnover proxy needs price; approximate with volume*close in Cr
        t20 = sum(v[j]*c[j] for j in range(i-20, i))/20.0
        if t20/1e7 < ADTV_FLOOR_CR: return True        # < 1 Cr turnover
    return False

def load_symbol(cur, sym):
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
    sess = sorted(seen.keys())
    return (sess, [seen[s][0] for s in sess], [seen[s][1] for s in sess],
            [seen[s][2] for s in sess], [seen[s][3] for s in sess],
            [seen[s][4] for s in sess])

def build_examples(sess, O, H, L, C, V):
    out = []
    for i in range(len(sess)):
        if i + HORIZON >= len(sess):
            break
        if censored(O, H, L, C, V, i):
            continue
        fv = features(O, H, L, C, V, i)
        if fv is None or None in fv:
            continue
        y = 1 if C[i + HORIZON] > C[i] else 0
        out.append((i, sess[i], fv, y))
    return out

def bootstrap_ci(hits, base, seed=BOOT_SEED, n=BOOT_N):
    if len(hits) < MIN_EVENTS:
        return None
    rng = np.random.default_rng(seed)
    a = np.asarray(hits, dtype=float)
    means = [float(np.mean(a[rng.integers(0, len(a), len(a))])) - base
             for _ in range(n)]
    return [round(float(np.percentile(means, 2.5)), 4),
            round(float(np.percentile(means, 97.5)), 4)]

def grade(hits, base):
    ci = bootstrap_ci(hits, base)
    if ci is None:
        return "INSUFFICIENT(n)", None
    if ci[0] > 0:
        return "APPROVED", ci
    if ci[1] < 0:
        return "REJECTED", ci
    return "INSUFFICIENT", ci

def main():
    symbols = os.environ.get(
        "BT_SYMBOLS",
        "RELIANCE,TCS,INFY,HDFCBANK,SBIN,DIXON,COFORGE,NETWEB,SUZLON,TATAMOTORS"
    ).split(",")
    con = sqlite3.connect(DB)
    cur = con.cursor()
    all_events = []
    for sym in symbols:
        r = load_symbol(cur, sym)
        if not r[0]:
            print(f"{sym}: no rows")
            continue
        sess, O, H, L, C, V = r
        ex = build_examples(sess, O, H, L, C, V)
        if len(ex) < 200:
            print(f"{sym}: only {len(ex)} examples, skip")
            continue
        for i, iso, fv, y in ex:
            all_events.append((int(iso[:4]), fv, y))
        print(f"{sym}: {len(ex)} examples {ex[0][1]}..{ex[-1][1]}", flush=True)
    con.close()
    if not all_events:
        print("no events")
        return
    years = sorted({e[0] for e in all_events})
    print(f"pooled events: {len(all_events)}  years {years[0]}..{years[-1]}")
    print(f"{'year':>5} {'n_test':>7} {'n_train':>8} {'base':>6} "
          f"{'predUp_n':>9} {'hit':>6} {'lift':>7}  verdict")
    pooled_hits = []
    pb_n = 0
    pb_up = 0
    for yr in years:
        train = [(fv, y) for (yy, fv, y) in all_events if yy < yr]
        test = [(fv, y) for (yy, fv, y) in all_events if yy == yr]
        if len(train) < 500 or len(test) < MIN_EVENTS:
            continue
        Xtr = np.array([t[0] for t in train])
        ytr = np.array([t[1] for t in train])
        Xte = np.array([t[0] for t in test])
        yte = np.array([t[1] for t in test])
        base = float(np.mean(yte))
        m = GradientBoostingClassifier(**GBM_PARAMS)
        m.fit(Xtr, ytr)
        pred = m.predict(Xte)
        upmask = pred == 1
        n_up = int(upmask.sum())
        if n_up == 0:
            print(f"{yr:>5} {len(test):>7} {len(train):>8} {base:6.3f} "
                  f"{0:>9} {'--':>6} {'--':>7}  no-up-pred")
            continue
        hits = [1.0 if yte[k] == 1 else 0.0
                for k in range(len(yte)) if upmask[k]]
        hit = float(np.mean(hits))
        v, ci = grade(hits, base)
        cis = f"[{ci[0]:+.3f},{ci[1]:+.3f}]" if ci else ""
        print(f"{yr:>5} {len(test):>7} {len(train):>8} {base:6.3f} "
              f"{n_up:>9} {hit:6.3f} {hit-base:+7.3f}  {v} {cis}")
        pooled_hits.extend(hits)
        pb_n += len(yte)
        pb_up += int(yte.sum())
    if pooled_hits:
        pbase = pb_up / pb_n
        phit = float(np.mean(pooled_hits))
        v, ci = grade(pooled_hits, pbase)
        cis = f"[{ci[0]:+.3f},{ci[1]:+.3f}]" if ci else ""
        print(f"POOLED  base {pbase:.3f}  predUp hit {phit:.3f}  "
              f"lift {phit-pbase:+.3f}  -> {v} {cis}")

if __name__ == "__main__":
    main()
