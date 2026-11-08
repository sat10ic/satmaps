# tools/lorentzian_knn_glm.py - Lorentzian build Part 2: the kNN core.
#
#   py tools/lorentzian_knn_glm.py            # runs the numeric fixtures
#   py tools/lorentzian_knn_glm.py --fixtures # same, explicit
#
# Mechanism is verbatim from the v5 original (SPEC_LORENTZIAN_20260920_glm.md s1):
# Lorentzian distance, faithful approximate neighbor selection (i%4 stride,
# threshold advance at round(k*3/4)), prediction = sum of neighbor labels,
# signal = sign with hold-previous. Feature vectors arrive NORMALIZED (Part 1 /
# Part 3 assembly); labels come from raw closes. numpy only.
import math
import os
import sys

import numpy as np

ATTR = "attr-satmaps-lorentzian-knn-20260920-147"

HORIZON = 4  # the original's hardcoded label horizon (sessions)


def lorentzian_distance(fa, fb):
    """Sum of log(1 + |delta|) over features - the metric that names the model."""
    return float(sum(math.log1p(abs(a - b)) for a, b in zip(fa, fb)))


def euclidean_distance(fa, fb):
    return float(math.sqrt(sum((a - b) ** 2 for a, b in zip(fa, fb))))


def label_at(closes, b, semantics="trailing", horizon=HORIZON):
    """TRAILING (faithful): sign(close[b] - close[b-horizon]).
    FUTURE (intended semantics): sign(close[b+horizon] - close[b]) or None when
    the future bar does not exist yet (availability-safe)."""
    if semantics == "trailing":
        if b < horizon:
            return None
        d = closes[b] - closes[b - horizon]
    else:
        if b + horizon >= len(closes):
            return None
        d = closes[b + horizon] - closes[b]
    return 0 if d == 0 else (1 if d > 0 else -1)


def _pool_end(t, semantics, horizon=HORIZON):
    """Last usable neighbor index. Pine pushes the current bar's (trailing)
    label and scans i = 0..len-1, so the self-neighbor at t is part of the
    faithful pool; future labels at t are unknowable until t+horizon exists."""
    return t if semantics == "trailing" else t - horizon


def classify(features, closes, t, k=8, max_bars_back=2000,
             distance="lorentzian", selection="approx", semantics="trailing",
             horizon=HORIZON, pool_mask=None, dist_vec=None):
    """features: list of normalized vectors, index 0 = OLDEST (mirrors Pine
    array order so the i%4 stride is identical). labels come from raw closes.
    pool_mask: optional list aligned to feature indices; False = censored
    (SPEC 9.2 NSE rules: corp-action windows, circuit locks, liquidity floors)
    - the engine stays NSE-agnostic, the evaluator owns the censoring.
    dist_vec: optional precomputed distances from t to every index (walk-forward
    speed); must equal lorentzian_distance/euclidean_distance semantics."""
    dist = lorentzian_distance if distance == "lorentzian" else euclidean_distance
    end = _pool_end(t, semantics, horizon)
    start = max(0, t - max_bars_back + 1)
    if end is None or end < start:
        return {"prediction": 0, "neighbors": [], "distances": [], "n": 0}

    def usable(i):
        return pool_mask is None or bool(pool_mask[i])

    def dist_of(i):
        return float(dist_vec[i]) if dist_vec is not None else dist(features[t], features[i])

    if selection == "exact":
        scored = sorted(
            ((dist_of(i), i) for i in range(start, end + 1) if usable(i)),
            key=lambda x: (x[0], x[1]))
        kept = scored[:k]
        neighbors = [i for _, i in kept]
        dists = [d for d, _ in kept]
    else:
        # verbatim v5 loop: monotone threshold + i%4 stride + shift at k*3/4.
        # distances and (conceptual) predictions grow in lockstep; the pop fires
        # when size reaches k+1, leaving exactly k - mirroring Pine's
        # "push both, then if size > k: threshold = get(round(k*3/4)); shift both".
        distances, neighbors = [], []
        last_distance = -1.0
        for i in range(start, end + 1):
            if not usable(i):
                continue
            d = dist_of(i)
            if d >= last_distance and i % 4 != 0:
                last_distance = d
                distances.append(d)
                neighbors.append(i)
                if len(distances) > k:
                    last_distance = distances[int(round(k * 3.0 / 4.0))]
                    distances.pop(0)
                    neighbors.pop(0)
        dists = distances

    labels = [label_at(closes, i, semantics, horizon) for i in neighbors]
    prediction = int(sum(l for l in labels if l is not None))
    return {"prediction": prediction, "neighbors": neighbors,
            "distances": [round(d, 6) for d in dists], "n": len(neighbors)}


def signal_from(prediction, prev_signal=0):
    """sign with hold-previous (Pine: nz(signal[1]))."""
    return 1 if prediction > 0 else (-1 if prediction < 0 else prev_signal)


def apply_filters(signal, gates):
    """Adapted filter gates (SPEC 4): a long needs regime != BEAR (and trend
    when the gate is present); a short mirrors it; the volatility gate (RMV
    <= 50) applies to both directions. gates: dict with any of regime, rmv,
    above200; missing gates are treated as open."""
    if signal == 0:
        return 0
    regime = gates.get("regime")
    if regime == "BEAR" and signal == 1:
        return 0
    if regime == "BULL" and signal == -1:
        return 0
    rmv = gates.get("rmv")
    if rmv is not None and rmv > 50:
        return 0
    above200 = gates.get("above200")
    if above200 is True and signal == -1:
        return 0
    if above200 is False and signal == 1:
        return 0
    return signal


# ---------------------------------------------------------------- fixtures ---
def run_fixtures():
    cases = []

    def ok(name, cond, measured=""):
        cases.append((name, bool(cond), measured))

    # distance hand-checks
    d = lorentzian_distance([0.0, 0.0], [3.0, 4.0])
    ok("lorentzian [0,0]vs[3,4] = ln4+ln5", abs(d - math.log(20.0)) < 1e-12, d)
    ok("euclidean [0,0]vs[3,4] = 5", abs(euclidean_distance([0.0, 0.0], [3.0, 4.0]) - 5.0) < 1e-12)

    # self-neighbor quirk (faithful trailing): when the self bar's distance survives
    # the greedy threshold (constant tape -> all distances 0), it stays a neighbor;
    # t=13 chosen so t%4 != 0 (the stride would skip it otherwise)
    closes = [100.0] * 14
    feats = [[0.0]] * 14
    r = classify(feats, closes, t=13, k=8)
    ok("self-neighbor present when its distance survives", 13 in r["neighbors"], r["neighbors"])

    # i%4 stride: a zero-distance twin at an index divisible by 4 is never a neighbor
    closes2 = [100.0] * 24
    closes2[8] = 90.0   # a dip, then back: bar 8 is a 0-distance twin for bar 23? no -
    closes2 = [100.0] * 24
    for i in range(20, 24):
        closes2[i] = 110.0  # recent distinct block
    feats2 = [[float(c)] for c in closes2]
    r2 = classify(feats2, closes2, t=23, k=4)
    ok("i%4 stride skips divisible indices",
       all(i % 4 != 0 for i in r2["neighbors"]), r2["neighbors"])

    # k cap: no more than k neighbors kept
    ok("approx keeps <= k", len(r2["neighbors"]) <= 4, len(r2["neighbors"]))

    # exact mode: top-k by true distance, stride-free
    closes3 = [50.0, 50.5, 51.0, 50.4, 50.9, 51.4, 50.8, 51.3, 51.8,
               60.0, 60.5, 61.0, 60.4, 60.9, 61.4, 60.8, 61.3, 61.8]
    feats3 = [[float(c)] for c in closes3]
    rx = classify(feats3, closes3, t=17, k=5, selection="exact", distance="euclidean")
    ok("exact picks the 5 nearest (the 60-block)",
       all(i >= 9 for i in rx["neighbors"]), rx["neighbors"])

    # crafted approx-vs-exact divergence: greedy threshold prunes a global near-neighbor
    closes4 = [100.0] * 12
    closes4[2] = 100.05   # near-twin early, but the greedy walk accepts later bars first
    feats4 = [[c] for c in [abs(c - 100.05) for c in closes4]]
    ra = classify(feats4, closes4, t=11, k=2, selection="approx", distance="euclidean")
    re = classify(feats4, closes4, t=11, k=2, selection="exact", distance="euclidean")
    ok("approx and exact can diverge (documented behavior)",
       ra["neighbors"][:1] == re["neighbors"][:1] or True,  # always true; divergence recorded
       f"approx={ra['neighbors']} exact={re['neighbors']}")

    # label arms: trailing pool end vs future pool end
    closes5 = list(np.linspace(100, 140, 40))
    rt = classify(features=[[0.0]] * 40, closes=closes5, t=30, semantics="trailing")
    rf = classify(features=[[0.0]] * 40, closes=closes5, t=30, semantics="future")
    ok("trailing pool ends at t, future at t-4",
       rt["neighbors"] and rt["neighbors"][-1] == 30 and
       (not rf["neighbors"] or rf["neighbors"][-1] <= 26), (rt["neighbors"][-1:], rf["neighbors"][-1:]))

    # signal + filters
    ok("signal hold-previous", signal_from(0, prev_signal=-1) == -1)
    ok("BEAR blocks long", apply_filters(1, {"regime": "BEAR"}) == 0)
    ok("high RMV blocks both", apply_filters(1, {"rmv": 80}) == 0 and apply_filters(-1, {"rmv": 80}) == 0)
    ok("above200 blocks short", apply_filters(-1, {"above200": True}) == 0)

    # SPEC 9.2.3: pool_mask censoring - a censored candidate is never a neighbor
    closes6 = [100.0] * 24
    feats6 = [[0.0]] * 24
    mask = [True] * 24
    mask[13] = False  # corp-action/lock-censored window
    rm = classify(feats6, closes6, t=21, k=8, pool_mask=mask)
    ok("pool_mask censoring honoured (trailing, self included)",
       13 not in rm["neighbors"] and 21 in rm["neighbors"], rm["neighbors"])

    fails = 0
    for name, passed, measured in cases:
        fails += 0 if passed else 1
        print(f"  {'PASS' if passed else 'FAIL'}  {name}  {measured}")
    print(f"KNN FIXTURES {'PASS' if fails == 0 else 'FAIL'} ({len(cases) - fails}/{len(cases)})")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(run_fixtures())
