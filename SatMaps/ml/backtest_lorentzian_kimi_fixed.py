"""Corrected walk-forward backtest of the Lorentzian analog engine.

Attribution-ID: attr-satmaps-lorentzian-fixed-20260920-053
Supersedes: backtest_lorentzian_kimi.py (archived) — two defects diagnosed by
the GLM lane, confirmed by direct code read:

  DEFECT 1 (look-ahead, fold-order): archived corpus folded every session
    strictly prior BY DATE, but each neighbor label is a 10-session FORWARD
    return. A neighbor 3 sessions before the query had a label reaching 7
    sessions PAST the query. FIX: admit a neighbor only when its label is
    fully past the query:  index(neighbor) + FORWARD_DAYS < index(query).

  DEFECT 2 (raw-scale features): raw dist_hi (0-50), rs63 (+-40), adr (1-8),
    rmv (0.5-2) — in sum log(1+|d|) the largest-scale feature dominates.
    FIX: rolling min-max normalisation per feature over a strictly-prior
    trailing window, applied to BOTH corpus and query vectors.

Data: deep bhavcopy store data/lore_deep_glm.db (GLM streaming ingest):
  6.32M rows, 4,081 symbols, 01-Apr-2011 -> 31-Oct-2025 (14.6y, many regimes).
  Store ends 2025-10-31 (~10m before daily_prices) — HISTORICAL grading corpus.

HONESTY: walk-forward SELF-ANALOGY only; base rate = fraction of test sessions
up; T2 evidence only, never a gate; constants UNCALIBRATED.
"""
from __future__ import annotations
import os, sqlite3, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "archive_kimi_20260920"))
from lorentzian_analog_kimi import LabeledExample, classify

DB = r"C:\Users\satta\Downloads\koreanguy\SatMaps\data\lore_deep_glm.db"
FORWARD_DAYS = 10
MIN_HISTORY = 60
K = 8
CHRONO_STEP = 4
TEST_START = "2018-01-01"
CORPUS_WINDOW = 750
NORM_WINDOW = 252

_MONTHS = {"JAN":1,"FEB":2,"MAR":3,"APR":4,"MAY":5,"JUN":6,
           "JUL":7,"AUG":8,"SEP":9,"OCT":10,"NOV":11,"DEC":12}

def parse_date(s):
    d, mon, y = s.split("-")
    return f"{int(y):04d}-{_MONTHS[mon.upper()]:02d}-{int(d):02d}"

def _atr_pct(highs, lows, closes, n, i):
    if i + 1 < n + 1:
        return None
    trs = []
    for j in range(i - n + 1, i + 1):
        pc = closes[j - 1]
        trs.append(max(highs[j]-lows[j], abs(highs[j]-pc), abs(lows[j]-pc)))
    c = closes[i]
    return (sum(trs)/n)/c*100.0 if c else None

def build_raw_features(o, h, l, c, v, i):
    """Raw (rmv, reactor, rs63, adr, dist_hi). Scales differ -> normalise later."""
    if i + 1 < MIN_HISTORY:
        return None
    adr = _atr_pct(h, l, c, 20, i)
    atr5 = _atr_pct(h, l, c, 5, i)
    atr20 = _atr_pct(h, l, c, 20, i)
    if not adr or not atr20 or not atr5:
        return None
    rmv = atr5 / atr20
    v20 = [x for x in v[i-20:i] if x]
    if not v20 or not v[i]:
        return None
    reactor = v[i] / (sum(v20)/len(v20))
    rs63 = (c[i]/c[i-63]-1.0)*100.0 if i >= 63 else 0.0
    hi252 = max(h[max(0, i-252):i+1])
    dist_hi = (c[i]/hi252-1.0)*100.0 if hi252 else 0.0
    return (rmv, reactor, rs63, adr, dist_hi)

class RollingMinMax:
    """Per-feature min-max over a trailing window of RAW vectors (strictly
    prior corpus). Degenerate (zero-range) feature maps to 0.0."""
    def __init__(self, window=NORM_WINDOW):
        self.window = window
        self.mins = None
        self.maxs = None
    def fit(self, raw_vectors):
        if not raw_vectors:
            self.mins = self.maxs = None
            return
        w = raw_vectors[-self.window:]
        n = len(w[0])
        self.mins = [min(r[j] for r in w) for j in range(n)]
        self.maxs = [max(r[j] for r in w) for j in range(n)]
    def transform(self, vec):
        if self.mins is None:
            return None
        out = []
        for j, x in enumerate(vec):
            rng = self.maxs[j] - self.mins[j]
            out.append(0.0 if rng <= 0 else (x - self.mins[j]) / rng)
        return tuple(out)

def main():
    target = os.environ.get("BT_SYMBOL", "RELIANCE")
    con = sqlite3.connect(DB)
    rows = con.execute(
        "SELECT date,o,h,l,c,v FROM prices WHERE symbol=? ORDER BY date",
        (target,)).fetchall()
    con.close()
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
    O=[seen[s][0] for s in sess]; H=[seen[s][1] for s in sess]
    L=[seen[s][2] for s in sess]; C=[seen[s][3] for s in sess]
    V=[seen[s][4] for s in sess]
    print(f"{target}: {len(sess)} sessions  {sess[0]}..{sess[-1]}", flush=True)
    if len(sess) < MIN_HISTORY + FORWARD_DAYS + 30:
        print("insufficient history"); return

    # label: entry at NEXT open (exec-lag honest): close[i+FD]/open[i+1]-1
    labeled = []
    raw_by_idx = {}
    fwd_by_idx = {}
    for i in range(len(sess)):
        if i + FORWARD_DAYS >= len(sess) or i + 1 >= len(sess):
            break
        raw = build_raw_features(O, H, L, C, V, i)
        if raw is None or H[i] == L[i]:
            continue
        entry = O[i+1]
        if not entry:
            continue
        fwd = C[i+FORWARD_DAYS]/entry - 1.0
        raw_by_idx[i] = raw
        fwd_by_idx[i] = fwd
        labeled.append((i, sess[i], raw, fwd))

    test = [x for x in labeled if x[1] >= TEST_START]
    if not test:
        print("no test examples"); return
    base_up = sum(1 for x in test if x[3] > 0)/len(test)
    base_avg = sum(x[3] for x in test)/len(test)
    print(f"test queries: {len(test)}  base up {base_up*100:.1f}%  "
          f"avg fwd {base_avg*100:+.2f}%", flush=True)

    labeled_idx = [x[0] for x in labeled]
    results = {"up": [], "down": [], "neutral": []}
    for qi, (i, sdt, raw_q, fwd_q) in enumerate(test):
        # FIX 1: neighbor at j admissible only if j+FORWARD_DAYS < i
        corpus_raw = [j for j in labeled_idx
                      if j < i and j + FORWARD_DAYS < i]
        corpus_raw = corpus_raw[-CORPUS_WINDOW:]
        if len(corpus_raw) < 20:
            continue
        norm = RollingMinMax()
        norm.fit([raw_by_idx[j] for j in corpus_raw])
        qv = norm.transform(raw_q)
        if qv is None:
            continue
        corpus = []
        for j in corpus_raw:
            nv = norm.transform(raw_by_idx[j])
            if nv is None:
                continue
            corpus.append(LabeledExample(symbol=target, session=sess[j],
                          feature_vector=nv, forward_return=fwd_by_idx[j]))
        res = classify(qv, corpus, k=K, chrono_step=CHRONO_STEP)
        key = ("up" if res.prediction == 1 else
               ("down" if res.prediction == -1 else "neutral"))
        results[key].append((sdt, fwd_q))
        if (qi+1) % 200 == 0:
            print(f"  ...{qi+1}/{len(test)}", flush=True)

    print(f"\n=== {target} FIXED (10d fwd, from {TEST_START}, "
          f"maturity-guarded + normalised) ===")
    print(f"  base: up {base_up*100:.1f}%  avg {base_avg*100:+.2f}%")
    for kk in ("up", "down", "neutral"):
        rows = results[kk]
        if not rows:
            print(f"  vote={kk:8s}: n=0"); continue
        up = sum(1 for _, f in rows if f > 0)/len(rows)
        avg = sum(f for _, f in rows)/len(rows)
        print(f"  vote={kk:8s}: n={len(rows):4d}  hit {up*100:5.1f}%  "
              f"avg {avg*100:+6.2f}%  (lift {up-base_up:+.1%})")

if __name__ == "__main__":
    main()
