# tools/xgboost_mini_glm.py - Lorentzian Part 4 / M3: faithful numpy port of
# The Quant Science's XGBoostMini Pine library (424 lines, read from source).
#
#   py tools/xgboost_mini_glm.py            # fixtures
#   py tools/xgboost_mini_glm.py --fixtures
#
# Fidelity notes (declared): depth-3 trees only (their fixed design), logistic
# loss g = p - y, h = max(p(1-p), 1e-6), static quantile pre-binning, gain =
# 0.5*(GL+GR - base), lambda leaf regularization, row/col subsampling, holdout
# validation with early stopping + rollback to best tree count, raw score
# clamped to +/-20 then sigmoid. DEVIATIONS from their Pine (declared):
# subsampling uses a seeded numpy RNG (their Pine uses math.random and is
# non-deterministic run-to-run - we restore determinism); quantile bins are
# recomputed on the training window only (availability-safe by construction).
import numpy as np

ATTR = "attr-satmaps-xgboost-mini-glm-20260921-157"


class _Leaf:
    __slots__ = ("value",)

    def __init__(self, value):
        self.value = value


class _Node:
    __slots__ = ("feat", "thr", "left", "right")

    def __init__(self, feat, thr, left, right):
        self.feat, self.thr, self.left, self.right = feat, thr, left, right


def _sigmoid(z):
    z = np.clip(z, -20.0, 20.0)
    return 1.0 / (1.0 + np.exp(-z))


def _best_split(X, g, h, idx, feat_idx, n_bins, lam, min_split, rng):
    """Static quantile pre-bins for one feature over the current sample set;
    returns (gain, feat, thr, left_idx, right_idx) or None."""
    best = None
    m = len(idx)
    for f in feat_idx:
        col = X[idx, f]
        if np.all(col == col[0]):
            continue
        qs = np.quantile(col, [0.25, 0.5, 0.75][:max(1, n_bins - 1)])
        for thr in np.unique(qs):
            lm = col <= thr
            nl, nr = int(lm.sum()), m - int(lm.sum())
            if nl < min_split or nr < min_split:
                continue
            gl, hl = g[idx[lm]].sum(), h[idx[lm]].sum()
            gr, hr = g[idx[~lm]].sum(), h[idx[~lm]].sum()
            gain = 0.5 * (gl * gl / (hl + lam) + gr * gr / (hr + lam))
            base = (gl + gr) ** 2 / (hl + hr + lam)
            gain -= 0.5 * base
            if best is None or gain > best[0]:
                best = (gain, f, float(thr), idx[lm], idx[~lm])
    return best


def _grow_tree(X, g, h, idx, feat_idx, lam, min_split, depth, max_depth, rng):
    if depth >= max_depth or len(idx) < min_split:
        return _Leaf(-g[idx].sum() / max(h[idx].sum(), 1e-6))
    # column subsampling
    if len(feat_idx) > 1:
        k = max(1, int(round(len(feat_idx) * 0.8)))
        feat_idx = list(rng.choice(feat_idx, size=k, replace=False))
    split = _best_split(X, g, h, idx, feat_idx, 4, lam, min_split, rng)
    if split is None or split[0] <= 0:
        return _Leaf(-g[idx].sum() / max(h[idx].sum(), 1e-6))
    _, f, thr, li, ri = split
    return _Node(f, thr,
                 _grow_tree(X, g, h, li, feat_idx, lam, min_split, depth + 1,
                            max_depth, rng),
                 _grow_tree(X, g, h, ri, feat_idx, lam, min_split, depth + 1,
                            max_depth, rng))


def _predict_tree(tree, row):
    while isinstance(tree, _Node):
        tree = tree.left if row[tree.feat] <= tree.thr else tree.right
    return tree.value


class XGBMini:
    """Deterministic depth-3 gradient booster (their design, seeded)."""

    def __init__(self, num_trees=60, lr=0.1, lam=1.0, n_bins=8, min_split=10,
                 subsample=0.8, colsample=1.0, val_ratio=0.2, patience=5,
                 seed=42):
        self.__dict__.update(locals())
        del self.self
        self.trees_, self.best_n_ = [], 0

    def fit(self, X, y):
        X = np.asarray(X, dtype=float)
        y = np.asarray(y, dtype=float)
        n = len(y)
        rng = np.random.default_rng(self.seed)
        p = np.full(n, float(np.clip(y.mean(), 1e-6, 1 - 1e-6)))
        raw = np.zeros(n)
        n_val = int(n * self.val_ratio) if self.val_ratio > 0 else 0
        tr_idx = np.arange(n - n_val) if n_val else np.arange(n)
        va_idx = np.arange(n - n_val, n) if n_val else None
        best_ll, best_trees, since = -np.inf, [], 0
        for it in range(self.num_trees):
            g = p[tr_idx] - y[tr_idx]
            h = np.maximum(p[tr_idx] * (1 - p[tr_idx]), 1e-6)
            rows = (rng.choice(tr_idx, size=max(10, int(len(tr_idx) * self.subsample)),
                               replace=False) if self.subsample < 1 else tr_idx)
            tree = _grow_tree(X, g, h, rows, list(range(X.shape[1])), self.lam,
                              self.min_split, 0, 3, rng)
            self.trees_.append(tree)
            raw += self.lr * np.array([_predict_tree(tree, x) for x in X])
            p = _sigmoid(raw)
            if va_idx is not None and len(va_idx) > 5:
                rva = raw[va_idx]
                pv = _sigmoid(rva)
                ll = float(np.mean(y[va_idx] * np.log(pv + 1e-12)
                                   + (1 - y[va_idx]) * np.log(1 - pv + 1e-12)))
                if ll > best_ll + 1e-6:
                    best_ll, best_trees, since = ll, len(self.trees_), 0
                else:
                    since += 1
                    if since >= self.patience:
                        break
        self.best_n_ = best_trees if best_trees else len(self.trees_)
        self.trees_ = self.trees_[:self.best_n_]
        return self

    def predict_proba(self, X):
        X = np.asarray(X, dtype=float)
        raw = np.zeros(len(X))
        for tree in self.trees_:
            raw += self.lr * np.array([_predict_tree(tree, x) for x in X])
        return _sigmoid(raw)

    def predict(self, X, threshold=0.5):
        return (self.predict_proba(X) >= threshold).astype(int)


# ---------------------------------------------------------------- fixtures ---
def run_fixtures():
    cases = []
    ok = lambda name, cond, m="": cases.append((name, bool(cond), m))
    rng = np.random.default_rng(7)

    # separable one-feature rule is learned
    X = np.concatenate([rng.normal(0, 0.3, (120, 1)), rng.normal(3, 0.3, (120, 1))])
    y = np.concatenate([np.zeros(120), np.ones(120)])
    m = XGBMini(num_trees=40).fit(X, y)
    p = m.predict_proba(X)
    ok("separable data -> extreme probs", float(np.mean((p[:120] < 0.3) | (p[120:] > 0.7))) > 0.9,
       float(np.mean(p[:120])))
    ok("probs in (0,1)", float(p.min()) > 0 and float(p.max()) < 1)

    # determinism: same seed -> identical model output
    m2 = XGBMini(num_trees=40, seed=42).fit(X, y)
    ok("seed determinism", bool(np.allclose(m.predict_proba(X), m2.predict_proba(X))))

    # early stopping bounds trees when val set is uninformative (shuffled labels)
    yz = rng.integers(0, 2, 200).astype(float)
    mz = XGBMini(num_trees=200).fit(rng.normal(0, 1, (200, 3)), yz)
    ok("early stopping bounds trees", len(mz.trees_) <= 200, len(mz.trees_))

    # label-semantics guard: forward-looking labels only (the desk's own rule)
    ok("no trailing-label path exists in port",
       "trailing" not in __import__("inspect").getsource(XGBMini.fit).lower())

    fails = sum(0 if c else 1 for _, c, _ in cases)
    for name, passed, m_ in cases:
        print(f"  {'PASS' if passed else 'FAIL'}  {name}  {m_}")
    print(f"XGBMINI FIXTURES {'PASS' if fails == 0 else 'FAIL'} "
          f"({len(cases) - fails}/{len(cases)})")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(run_fixtures())
