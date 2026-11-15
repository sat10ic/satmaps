#!/usr/bin/env python3
"""Group strength core (16 Nov 2026): leave-one-out group strength, stock strength inside its group, and the registered cells of
design/RS_GROUP_STRENGTH_PREREG_2026-11-16.md. Pure numpy on the panel (adjusted prices). Imports the frozen cores unchanged; new
rules live here. Tests: web/tools/test_group_core.py.

Every figure on evening t uses data at or before the close of t. For stock j in group g only the OTHER liquid members of g count
(leave-one-out), so a stock cannot make its own group strong. See the registration, sections 2-5, for the words.
"""
import warnings
import numpy as np

MIN_MEMBERS = 5               # a group counts with 5+ liquid members with a finite r60 (4+ others for each member)
MIN_OTHERS = 4
SS_CUT, LEAD_CUT = 80, 90
TOP_Q, TOP2_Q, BOT2_Q, BOT_Q = 80, 60, 40, 20
THRUST_PTS, THRUST_LAG, NEAR_HI, HI_WIN = 25, 10, 0.90, 60
RISE_LO, RISE_HI, RISE_PTS, RS_LAG = 60, 90, 10, 20
LEVELS = ("industry", "sector", "sub_industry", "theme")
HEADLINE_CELLS = ("SS_GS", "SS_GN", "SN_GS", "SN_GN", "GROUP_STRONG", "GROUP_WEAK", "LEADER_IN_LEADER", "LAGGARD_IN_LEADER",
                  "LEADER_IN_LAGGARD", "GROUP_THRUST", "RISING_STRENGTH")
SECONDARY_CELLS = ("SS_GS", "GROUP_STRONG", "GROUP_WEAK", "LEADER_IN_LEADER", "LAGGARD_IN_LEADER", "GROUP_THRUST", "RISING_STRENGTH")
WORDS = {"SS_GS": "strong stock (rank 80+) in a strong group (group top fifth by 60-session return)",
         "SS_GN": "strong stock (rank 80+) in a group that is not in the top fifth",
         "SN_GS": "stock under rank 80 in a strong group", "SN_GN": "stock under rank 80 in a group not in the top fifth",
         "GROUP_STRONG": "any stock in a top-fifth group (control: group alone)", "GROUP_WEAK": "any stock in a bottom-fifth group",
         "LEADER_IN_LEADER": "rank 90+ and one of the two strongest in a top-fifth group",
         "LAGGARD_IN_LEADER": "bottom half of a top-fifth group (catch-up idea)",
         "LEADER_IN_LAGGARD": "rank 90+ in a group in the bottom two fifths",
         "GROUP_THRUST": "group breadth up 25+ points in 10 sessions, stock within 10% of its 60-session high",
         "RISING_STRENGTH": "rank 60-90, up 10+ points in 20 sessions, group in the top two fifths (early leadership)",
         "STOCK_STRONG": "rank 80+ (control: stock alone)", "ALL": "every liquid stock (reference)"}


def _q(): return np.errstate(all="ignore")


# ---------------------------------------------------------------- membership
def labels_from_taxonomy(syms, tax, themes):
    """level -> (int labels over syms, -1 = none; list of group names). tax / themes as build_cloud_daily.taxonomy() returns them.
    A stock in two or more themes gets the first theme in the file's order. Also returns the count of such stocks."""
    out = {}; idx = {s: j for j, s in enumerate(syms)}; N = len(syms)
    for lvl in ("sector", "industry", "sub_industry"):
        names = sorted({x[lvl] for x in tax.values() if x.get(lvl)}); nid = {g: i for i, g in enumerate(names)}
        lab = np.full(N, -1, int)
        for s, x in tax.items():
            j = idx.get(s)
            if j is not None and x.get(lvl): lab[j] = nid[x[lvl]]
        out[lvl] = (lab, names)
    names = [nm for _, (nm, _) in themes.items()]; lab = np.full(N, -1, int); multi = 0; seen = {}
    for i, (_, (nm, mem)) in enumerate(themes.items()):
        for s in mem:
            j = idx.get(s)
            if j is None: continue
            seen[j] = seen.get(j, 0) + 1
            if lab[j] < 0: lab[j] = i
    multi = sum(1 for v in seen.values() if v >= 2)
    out["theme"] = (lab, names)
    return out, multi


# ---------------------------------------------------------------- leave-one-out group sums
def _loo_mean(lab, x, use, G):
    """per stock: (mean of x over the OTHER members of its group with use & finite x, their count); per group: (full mean, count)"""
    ok = use & np.isfinite(x) & (lab >= 0); L = np.where(ok, lab, G)
    s = np.bincount(L, weights=np.where(ok, x, 0.0), minlength=G + 1)[:G]; c = np.bincount(L, minlength=G + 1)[:G].astype(float)
    labc = np.clip(lab, 0, G - 1); own = ok.astype(float)
    so = np.where(lab >= 0, s[labc] - np.where(ok, x, 0.0), np.nan); co = np.where(lab >= 0, c[labc] - own, 0.0)
    with _q():
        loo = np.where(co > 0, so / np.maximum(co, 1), np.nan); full = np.where(c > 0, s / np.maximum(c, 1), np.nan)
    return loo, co, full, c


def group_pct(lab, loo, full, cnt_full, cnt_own, G):
    """registered rank: pct = 100 x (1 + counting groups g' != g with v_g' < loo_j) / (counting groups). NaN when j's group does not count."""
    counts = (cnt_full >= MIN_MEMBERS) & np.isfinite(full); Gc = int(counts.sum())
    out = np.full(lab.size, np.nan)
    if Gc == 0: return out, counts
    v = np.sort(full[counts]); labc = np.clip(lab, 0, G - 1)
    mine = (lab >= 0) & counts[labc] & (cnt_own >= MIN_OTHERS) & np.isfinite(loo)
    below = np.searchsorted(v, loo, side="left")                       # counting groups with v < loo, own group's full value included
    own_below = np.where(full[labc] < loo, 1, 0)                        # remove own group's full value if it was counted
    with _q(): out = np.where(mine, 100.0 * (1 + below - own_below) / Gc, np.nan)
    return out, counts


def ret_k(AC, t, k):
    with _q(): return AC[t] / AC[t - k] - 1


def above50(AC, t):
    with _q(), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return (AC[t] > np.nanmean(AC[t - 49:t + 1], axis=0)).astype(float)


def features(AC, AH, t, U, U10, lab, G, rs):
    """group and in-group figures for every stock on evening t at one level. U = universe on t, U10 = universe on t - 10 (None: no thrust).
    rs = market rank on t. Returns dict of arrays over N."""
    r20, r60, r63 = ret_k(AC, t, 20), ret_k(AC, t, 60), ret_k(AC, t, 62)
    loo60, c60, full60, n60 = _loo_mean(lab, r60, U, G)
    pct60, counts = group_pct(lab, loo60, full60, n60, c60, G)
    loo20, c20, full20, n20 = _loo_mean(lab, r20, U & np.isfinite(r60), G)
    pct20, _ = group_pct(lab, loo20, full20, n20, c20, G)
    pct20 = np.where(np.isfinite(pct60), pct20, np.nan)
    b, cb, fullb, nb = _loo_mean(lab, above50(AC, t) * 100, U, G)
    breadth = np.where(np.isfinite(pct60), b, np.nan)
    thrust = np.full(lab.size, np.nan)
    if U10 is not None:
        b10, cb10, _, _ = _loo_mean(lab, above50(AC, t - THRUST_LAG) * 100, U10 & np.isfinite(ret_k(AC, t - THRUST_LAG, 60)), G)
        _, c6010, full6010, n6010 = _loo_mean(lab, ret_k(AC, t - THRUST_LAG, 60), U10, G)
        labc = np.clip(lab, 0, G - 1); cnt10 = (lab >= 0) & (n6010[labc] >= MIN_MEMBERS) & (cb10 >= MIN_OTHERS)
        thrust = np.where(np.isfinite(breadth) & cnt10, breadth - b10, np.nan)
    # in-group rank by the 63-session move (j included): members = U & finite r63
    mem = U & np.isfinite(r63) & (lab >= 0); hi_others = np.zeros(lab.size); lo_others = np.zeros(lab.size); nmem = np.zeros(lab.size)
    for g in np.unique(lab[mem]):
        js = np.where(mem & (lab == g))[0]; v = r63[js]; sv = np.sort(v)
        lo_others[js] = np.searchsorted(sv, v, side="left"); hi_others[js] = sv.size - np.searchsorted(sv, v, side="right"); nmem[js] = sv.size
    with _q():
        in_pct = np.where(mem, 100.0 * (1 + lo_others) / np.maximum(nmem, 1), np.nan)
        top2 = mem & (hi_others < 2)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            near_hi = AC[t] >= NEAR_HI * np.nanmax(AH[t - HI_WIN + 1:t + 1], axis=0)
    return {"pct60": pct60, "pct20": pct20, "r60_loo": loo60, "r20_loo": loo20, "breadth": breadth, "thrust": thrust, "others": c60,
            "in_pct": in_pct, "top2": top2, "near_hi": near_hi, "group_counts": counts, "full60": full60, "full20": full20, "n60": n60,
            "full_breadth": fullb}


def cells(f, rs, rs_chg, U, names=None):
    """registered cell membership on one evening from features() output f. rs_chg = rs[t] - rs[t-20] (NaN when not liquid then)."""
    p = f["pct60"]; has = np.isfinite(p)
    with _q():
        ss = U & np.isfinite(rs) & (rs >= SS_CUT); sn = U & np.isfinite(rs) & (rs < SS_CUT)
        gs = U & has & (p > TOP_Q); gn = U & has & ~(p > TOP_Q)
        out = {"SS_GS": ss & gs, "SS_GN": ss & gn, "SN_GS": sn & gs, "SN_GN": sn & gn, "GROUP_STRONG": gs, "GROUP_WEAK": U & has & (p <= BOT_Q),
               "LEADER_IN_LEADER": U & (rs >= LEAD_CUT) & f["top2"] & gs,
               "LAGGARD_IN_LEADER": gs & np.isfinite(f["in_pct"]) & (f["in_pct"] <= 50),
               "LEADER_IN_LAGGARD": U & (rs >= LEAD_CUT) & has & (p <= BOT2_Q),
               "GROUP_THRUST": U & np.isfinite(f["thrust"]) & (f["thrust"] >= THRUST_PTS) & f["near_hi"],
               "RISING_STRENGTH": U & (rs >= RISE_LO) & (rs < RISE_HI) & np.isfinite(rs_chg) & (rs_chg >= RISE_PTS) & has & (p > TOP2_Q)}
    return {k: v for k, v in out.items() if names is None or k in names}


def strength_decile(rs):
    with _q(): return np.where(np.isfinite(rs), np.minimum(9, np.floor(rs / 10)), -1).astype(int)


def rs_word(chg):
    if chg is None or not np.isfinite(chg): return None
    return "rising" if chg >= RISE_PTS else "fading" if chg <= -RISE_PTS else "flat"


def shuffle_within(lab, dec, U, rng):
    """placebo: permute the labels of universe rows among rows of the same strength decile (unlabelled rows take part as 'none')"""
    out = lab.copy()
    for d in np.unique(dec[U & (dec >= 0)]):
        js = np.where(U & (dec == d))[0]
        out[js] = lab[js][rng.permutation(js.size)]
    return out


# ---------------------------------------------------------------- statistics
def boot_ratio(obs, exp, n=2000, block=10, seed=11):
    """lift = sum(obs) / sum(exp) over a series of evenings in order; 90% range from the same block draws as asym_core.boot"""
    obs = np.asarray(obs, float); exp = np.asarray(exp, float); ok = np.isfinite(obs) & np.isfinite(exp); obs, exp = obs[ok], exp[ok]
    if obs.size < 2 * block or exp.sum() <= 0: return None
    rng = np.random.default_rng(seed); nb = int(np.ceil(obs.size / block))
    st = rng.integers(0, obs.size - block + 1, size=(n, nb))
    idx = (st[:, :, None] + np.arange(block)[None, None, :]).reshape(n, -1)[:, :obs.size]
    with _q(): rs = obs[idx].sum(axis=1) / exp[idx].sum(axis=1)
    lo, hi = np.nanpercentile(rs, [5, 95])
    return {"lift": round(float(obs.sum() / exp.sum()), 4), "lo": round(float(lo), 4), "hi": round(float(hi), 4), "evenings": int(obs.size),
            "observed": round(float(obs.sum()), 2), "expected": round(float(exp.sum()), 2)}
