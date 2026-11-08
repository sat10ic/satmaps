"""The funnel (addendum v2 Prompt 3): grading, matched random twins, universe-B replication, candidates, whole-setup judgement, dial effects,
and the clustered statistic for the sealed final window. Thresholds come from consts, not restated.
"""
from __future__ import annotations

import hashlib

import numpy as np

from .consts import (ANN, BOOT, MIN_SIGNALS_A, MIN_TRADES, SEED, SHARPE_B_MIN, SHARPE_MIN, TWIN_P, TWIN_SETS)
from .simulate import TRADE_KEYS, sharpe, sim_chunk, slip_arrays


class GradeDict(dict):
    """Cumulative stage flags dictionary with support for s6 and stage-named keys."""
    def __getitem__(self, key):
        if key in ("s6", "stage6"):
            return bool(self.get("s5") and self.get("eras"))
        if key == "stage1": return self["s1"]
        if key == "stage2": return self["s2"]
        if key == "stage3": return self["s3"]
        if key == "stage4": return self["s4"]
        if key == "stage5": return self["s5"]
        return super().__getitem__(key)

    def get(self, key, default=None):
        if key in ("s6", "stage6"):
            return bool(super().get("s5") and super().get("eras"))
        if key == "stage1": return super().get("s1", default)
        if key == "stage2": return super().get("s2", default)
        if key == "stage3": return super().get("s3", default)
        if key == "stage4": return super().get("s4", default)
        if key == "stage5": return super().get("s5", default)
        return super().get(key, default)


def grade(row):
    """Cumulative stage flags for one result row. Stage 4 needs `twin_p` (None = not run -> stage 4 and later False). `cand` = passes 1-4,
    profitable in both discovery eras on universe A, and Sharpe >= 0.3 on B."""
    n = row.get("A_all_n") or 0
    s1 = n >= MIN_TRADES
    s2 = bool(s1 and (row.get("A_all_mean") or 0) > 0 and (row.get("A_all_total") or 0) > 0)
    sh = row.get("A_all_sharpe")
    s3 = bool(s2 and sh is not None and sh >= SHARPE_MIN)
    tp = row.get("twin_p")
    s4 = bool(s3 and tp is not None and tp < TWIN_P)
    shb = row.get("B_all_sharpe")
    s5 = bool(s4 and shb is not None and shb >= SHARPE_B_MIN)
    eras = bool((row.get("A_e1_total") or 0) > 0 and (row.get("A_e2_total") or 0) > 0)
    return GradeDict(s1=bool(s1), s2=s2, s3=s3, s4=s4, s5=s5, eras=eras, cand=bool(s4 and s5 and eras))


def evaluate_6stages(row):
    """6-stage Phase B funnel evaluator (Blocker B1):
    Stage 1: >= 30 trades (Universe A)
    Stage 2: net R > 0 after tier_costs (Universe A)
    Stage 3: annualized Sharpe >= 0.5 (Universe A)
    Stage 4: beats matched random-entry & random-bar twins at p < 0.05
    Stage 5: holds net R > 0 on Universe Half B (and Sharpe >= 0.3)
    Stage 6: holds across both discovery eras (Universe A Era 1 & Era 2 total > 0)
    """
    g = grade(row)
    return dict(
        stage1=g["s1"], stage2=g["s2"], stage3=g["s3"], stage4=g["s4"], stage5=g["s5"], stage6=g["s6"],
        passed_all=g["cand"], s1=g["s1"], s2=g["s2"], s3=g["s3"], s4=g["s4"], s5=g["s5"], s6=g["s6"],
        eras=g["eras"], cand=g["cand"]
    )


def keep_by_signals(rows):
    """Versions with at least MIN_SIGNALS_A signals in universe-A discovery."""
    return [r for r in rows if (r.get("n_signals_A") or 0) >= MIN_SIGNALS_A]


def funnel_counts(rows, sets=None):
    """Counts surviving each stage over all rows and, if given, over named id sets {name: ids}."""
    def count(rs):
        g = [grade(r) for r in rs]
        return dict(total=len(rs), **{k: int(sum(x[k] for x in g)) for k in ("s1", "s2", "s3", "s4", "s5", "cand")})
    out = dict(all=count(rows))
    for name, ids in (sets or {}).items():
        ids = set(ids)
        out[name] = count([r for r in rows if r["id"] in ids])
    return out


def stage_shares(rows, dial):
    """Share of versions passing each stage, by value of a dial (key d_<dial>)."""
    out = {}
    for r in rows:
        g = out.setdefault(str(r.get(f"d_{dial}")), dict(versions=0, **{k: 0 for k in ("s1", "s2", "s3", "s4", "s5", "cand")}))
        g["versions"] += 1
        for k, x in grade(r).items():
            if k in g:
                g[k] += int(x)
    for g in out.values():
        for k in ("s1", "s2", "s3", "s4", "s5", "cand"):
            g[f"{k}_share"] = g[k] / g["versions"] if g["versions"] else None
    return out


def paired_effect(rows, dial, a, b, ignore=(), metric="A_all_mean"):
    """Matched pairs identical in every other dial (except `ignore`) that differ only in `dial` = a vs b, both graded (stage 1)."""
    skip = {f"d_{dial}"} | {f"d_{x}" for x in ignore}
    groups = {}
    for r in rows:
        if not grade(r)["s1"] or r.get(metric) is None:
            continue
        key = tuple(sorted((k, str(v)) for k, v in r.items() if k.startswith("d_") and k not in skip))
        groups.setdefault(key, {})[str(r.get(f"d_{dial}"))] = r[metric]
    diffs = [g[str(b)] - g[str(a)] for g in groups.values() if str(a) in g and str(b) in g]
    return dict(pairs=len(diffs), mean_diff=float(np.mean(diffs)) if diffs else None,
                share_b_better=float(np.mean([d > 0 for d in diffs])) if diffs else None)


def win_profit_corr(rows):
    xs = [(r["win"], r["A_all_mean"]) for r in rows if grade(r)["s1"] and r.get("win") is not None]
    if len(xs) < 3:
        return dict(n=len(xs), corr=None)
    a = np.array(xs)
    if a[:, 0].std() == 0 or a[:, 1].std() == 0:
        return dict(n=len(xs), corr=None)
    return dict(n=len(xs), corr=float(np.corrcoef(a[:, 0], a[:, 1])[0, 1]))


def hash_ids(ids):
    return hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest()


# ---------------------------------------------------------------------------------------------- whole-setup judgement
def judge_setup(pnls, split_rel):
    """Equal-weight average of the daily P&L of all the setup's versions (arrays over the discovery sessions). Works if it made money in
    each era (hence per year), Sharpe >= SHARPE_MIN, and positive overall."""
    if not pnls:
        return dict(versions=0, works=False)
    avg = np.mean(np.vstack(pnls), axis=0)
    e1, e2 = float(avg[:split_rel].sum()), float(avg[split_rel:].sum())
    sh = sharpe(avg)
    return dict(versions=len(pnls), total=float(avg.sum()), e1_total=e1, e2_total=e2, sharpe=sh,
                works=bool(e1 > 0 and e2 > 0 and sh is not None and sh >= SHARPE_MIN))


# ---------------------------------------------------------------------------------------------- matched random twins
def build_random_bars_twin(TR, s, entry_idx, hold_bars=5, seed=None):
    """Guard entry_idx bounds when entry_idx >= n - 5 so twin generation never raises IndexError (Major M2)."""
    n = TR.T if hasattr(TR, "T") else len(TR.O)
    if entry_idx >= n - 5 or entry_idx + hold_bars >= n or entry_idx < 0:
        return None
    return dict(s=s, entry_idx=entry_idx, hold_bars=hold_bars)


def twin_test(TR, chart, ab, trades, v, n_sets=TWIN_SETS, seed=SEED, chunk=20000, maps=None):
    """Stage-4 test. Each universe-A trade gets, per twin set, a twin on a random liquid universe-A stock of the same tier on the SAME entry
    bar (the fill bar), with the same stop and target distances in ATR (setup-chart ATR), the same holding bars and the same cost type.
    Returns dict(p, real_total, twin_mean, twin_sd, excess_total, excess_per_trade, n). p = (1 + #sets with total >= real) / (1 + sets); small p = real
    beats the twins. `chart` is the SETUP chart and `maps` the chart maps: for a weekly setup with a daily trigger the stop / target distances are in WEEKLY
    ATR, so the twin stock's weekly ATR (last complete weekly bar before the entry) converts them to price (M1). Disclosed simplifications: a twin always
    enters at the next open (a real limit trade fills at its limit) and has no partial."""
    sel = ab[trades["s"].astype(np.int64)]
    n = int(sel.sum())
    if n == 0:
        return dict(p=None, n=0)
    g = {k: trades[k][sel] for k in trades}
    real_total = float((g["w"] * g["net"]).sum())
    rng = np.random.default_rng(seed)
    N = TR.N
    cols = np.arange(N)
    f = g["f_bar"].astype(np.int64)
    n_bars = TR.T if hasattr(TR, "T") else len(TR.O)
    in_bounds = (f < n_bars - 5) & (f + g["hold"] < n_bars) & (f >= 0)
    f_safe = np.clip(f, 0, n_bars - 1)
    pool_ok = TR.liquid[f_safe] & np.isfinite(TR.O[f_safe]) & ab[None, :] & (TR.tier[f_safe] == g["tier"][:, None].astype(np.int8)) & (cols[None, :] != g["s"][:, None]) & in_bounds[:, None]
    cnt = pool_ok.sum(1)
    good = (cnt > 0) & in_bounds
    if not good.any():
        return dict(p=None, n=n)
    real_total = float((g["w"][good] * g["net"][good]).sum())            # real and twin totals cover the SAME trades (rows with no twin pool are dropped from both)
    n_used = int(good.sum())
    draws = np.zeros((n, n_sets), dtype=np.int64)
    for i in np.flatnonzero(good):
        cc = np.flatnonzero(pool_ok[i])
        draws[i] = cc[rng.integers(cc.size, size=n_sets)]
    slip = slip_arrays()
    totals = np.zeros(n_sets)
    base_v = dict(v, entry="next_open", stop_ref="atrx", stop_buf=0.0, target="atrx", exit_choch="hold", partial="off", trail="off", confirm="none", min_stop_pct="0")
    for h in np.unique(g["hold"][good]):
        rows_i = np.flatnonzero(good & (g["hold"] == h))
        vi = dict(base_v, time_exit=str(int(h)))
        I = np.repeat(rows_i, n_sets)
        J = np.tile(np.arange(n_sets), rows_i.size)
        s_tw = draws[rows_i].reshape(-1)
        e_tr = f[I] - 1
        if (v.get("trigger") == "lower" or v.get("tf") == "W" or v.get("timeframe") == "W") and maps is not None and getattr(TR, "tf", None) != "W":        # distances are in setup-chart (weekly) ATR
            wk = maps["w_complete"][f[I] - 1]
            atr_tw = np.where(wk >= 0, chart.atr[np.clip(wk, 0, None), s_tw], np.nan).astype(np.float64)
        else:
            atr_tw = TR.atr[f[I] - 1, s_tw].astype(np.float64)
        sig = dict(s=s_tw, e_tr=e_tr, w=g["w"][I], atr=atr_tw, stop_atr=g["r_atr"][I], tgt_atr=g["tgt_atr"][I], mkt_in=g["mkt_in"][I].astype(bool))
        for c0 in range(0, I.size, chunk):
            part = {k: a[c0:c0 + chunk] for k, a in sig.items()}
            tr, _ = sim_chunk(TR, None, part, vi, slip, fw=1)         # twins enter at the next open: a 1-bar fill window keeps the gather inside the data (M2)
            if tr["s"].size:
                np.add.at(totals, J[c0:c0 + chunk][tr["ix"]], tr["w"] * tr["net"])
    return dict(p=float((1 + (totals >= real_total).sum()) / (1 + n_sets)), real_total=real_total, twin_mean=float(totals.mean()), twin_sd=float(totals.std()),
                excess_total=real_total - float(totals.mean()), excess_per_trade=(real_total - float(totals.mean())) / n_used, n=n_used, n_sets=n_sets)


# ---------------------------------------------------------------------------------------------- clustered statistic (sealed window)
def _cluster_means(x, g, B, rng):
    u, inv = np.unique(g, return_inverse=True)
    s = np.bincount(inv, weights=x, minlength=u.size)
    c = np.bincount(inv, minlength=u.size).astype(float)
    w = rng.multinomial(u.size, np.full(u.size, 1.0 / u.size), size=B).astype(float)
    den = w @ c
    return np.where(den > 0, (w @ s) / np.where(den > 0, den, 1.0), np.nan)


def cluster_bootstrap_ci(x, date_id, stock_id, B=BOOT, seed=SEED + 1):
    """Pooled mean net R with date-clustered and stock-clustered bootstrap intervals; the WIDER interval and the larger p are reported."""
    x = np.asarray(x, dtype=float)
    out = dict(n=int(x.size), mean=float(x.mean()) if x.size else None)
    if x.size < 2:
        return dict(out, lo=None, hi=None, p=None, basis="n<2")
    res = {}
    for name, ids in (("date", date_id), ("stock", stock_id)):
        rng = np.random.default_rng(seed + (0 if name == "date" else 1))
        bm = _cluster_means(x, np.asarray(ids), B, rng)
        bm = bm[np.isfinite(bm)]
        lo, hi = np.percentile(bm, [2.5, 97.5])
        p = 2.0 * min((bm <= 0).mean(), (bm >= 0).mean())
        res[name] = (float(lo), float(hi), float(min(max(p, 1.0 / (bm.size + 1)), 1.0)))
    return dict(out, lo=min(res["date"][0], res["stock"][0]), hi=max(res["date"][1], res["stock"][1]), p=max(res["date"][2], res["stock"][2]),
                date=res["date"], stock=res["stock"], basis="wider of date- and stock-clustered")
