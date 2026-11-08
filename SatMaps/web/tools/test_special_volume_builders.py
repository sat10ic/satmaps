"""Second pass: one synthetic test per builder family. A MUHURAT row (special session, huge volume) must leave that family's
volume normals and the following z-scores unchanged; close-based values keep the day. Synthetic frames only."""
import importlib
import os
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)

import special_sessions as SS  # noqa: E402

CAL = [{"date": "2026-11-08", "volume_excluded": True}]
MU_AT = 25
N_BASE = 40


def _dates(n):
    base = pd.Timestamp("2026-09-01")
    out = []
    d = base
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.strftime("%Y-%m-%d"))
        d += pd.Timedelta(days=1)
    return out


def _series():
    """Base normal series (40 sessions) plus the same series with a special row inserted at MU_AT."""
    base_dates = _dates(N_BASE)
    base_v = [100.0 + (i % 7) * 3.0 for i in range(N_BASE)]
    base_c = [50.0 + 0.3 * i + (i % 5) * 0.2 for i in range(N_BASE)]
    mu_dates = base_dates[:MU_AT] + ["2026-11-08"] + base_dates[MU_AT:]
    mu_v = base_v[:MU_AT] + [99999.0] + base_v[MU_AT:]
    mu_c = base_c[:MU_AT] + [base_c[MU_AT] + 0.1] + base_c[MU_AT:]
    return base_dates, base_v, base_c, mu_dates, mu_v, mu_c


def _flags(dates):
    return SS.special_flags(dates)  # real calendar: 2026-11-08 is the MUHURAT row


# ---- family 1: teachers (vtail / vslice / vindex / vol_ratio on StockCtx-like objects) ----
def test_teachers_family_volume_normals_unchanged():
    TB = importlib.import_module("teachers.base")
    bd, bv, _, md, mv, _ = _series()
    s_base = SimpleNamespace(v=bv, dates=bd, n=len(bv))
    s_mu = SimpleNamespace(v=mv, dates=md, n=len(mv))
    assert TB._special_of(s_mu)[MU_AT] and not TB._special_of(s_mu)[MU_AT + 1]
    for i in range(MU_AT + 2, N_BASE):  # following sessions
        j = i + 1  # index in the special-augmented series
        assert TB.vtail(s_mu, j, 5) == pytest.approx(TB.vtail(s_base, i, 5), abs=1e-12)
        assert TB.vtail(s_mu, j, 20) == pytest.approx(TB.vtail(s_base, i, 20), abs=1e-12)
        assert TB.vol_ratio(s_mu.v[: j + 1], 20, special=TB._special_of(s_mu)[: j + 1]) == pytest.approx(
            TB.vol_ratio(s_base.v[: i + 1], 20), abs=1e-12)
    # a range that contains the special bar: the special value is simply not in the mean
    assert TB.vslice(s_mu, MU_AT - 3, MU_AT + 3) == pytest.approx(
        float(np.mean([bv[k] for k in range(MU_AT - 3, MU_AT + 2)])), abs=1e-12)
    # a special today has no volume ratio
    assert TB.vol_ratio(mv[: MU_AT + 1], 20, special=TB._special_of(s_mu)[: MU_AT + 1]) is None


# ---- family 2: build_ep (vavg / turn20 via SS.roll_stat, the builder's exact call form) ----
def test_build_ep_family_prior_mean_unchanged():
    bd, bv, bc, md, mv, _ = _series()
    v_base = pd.Series(bv)
    v_mu = np.asarray(mv, float)
    flags = SS.special_flags(md)
    # the builder used .rolling(n, min_periods=m).mean().shift(1) over normal sessions; minp scaled down for 40 bars
    vavg_mu = SS.roll_stat(v_mu, flags, 20, 10, "mean", shift=1)
    vavg_base = v_base.rolling(20, min_periods=10).mean().shift(1).to_numpy()
    for i in range(MU_AT + 2, N_BASE):
        assert vavg_mu[i + 1] == pytest.approx(vavg_base[i], abs=1e-12)
    assert np.isnan(vavg_mu[MU_AT])  # the special row has no volume normal


# ---- family 3: build_ipo (classify _vdu window via tail_list, rvol window, _recent_dry_up) ----
def test_build_ipo_family_dry_up_and_rvol_unchanged():
    ipo = importlib.import_module("build_ipo")
    n = 60
    dates = _dates(n)
    rng = np.random.default_rng(7)
    c = 100 + np.cumsum(rng.normal(0, 0.4, n))
    h = c + 1.0
    l = c - 1.0
    o = c - 0.1
    v = np.where(np.arange(n) >= n - 5, 300.0, 1000.0) + rng.normal(0, 20, n)
    k = n - 1
    # insert a MUHURAT bar early, where it sits inside the 50-bar median window of the dry-up test
    at = 8
    dates_mu = dates[:at] + ["2026-11-08"] + dates[at:]
    ins = lambda a, x: np.insert(a, at, x)  # noqa: E731
    o2, h2, l2, c2 = ins(o, c[at]), ins(h, h[at]), ins(l, l[at]), ins(c, c[at])
    v2 = ins(v, 99999.0)
    sp_mu = SS.special_flags(dates_mu)
    got = ipo._recent_dry_up(list(o2), list(h2), list(l2), list(c2), list(v2), k + 1, sp=list(sp_mu))
    exp = ipo._recent_dry_up(list(o), list(h), list(l), list(c), list(v), k)
    assert got["fired"] == exp["fired"]
    assert got["sessionsAgo"] == exp["sessionsAgo"]
    assert got["baselineBars"] == exp["baselineBars"]
    # tail_list is the rvol window the builder uses (50 prior non-special volumes)
    va_mu = SS.tail_list(list(v2), sp_mu, k + 1, 50)
    assert 99999.0 not in va_mu and len(va_mu) == 50


# ---- family 4: build_leaders (burst vx = v[i] / mean of the 20 prior-to-3-day volumes) ----
def test_build_leaders_family_vx_window_unchanged():
    bd, bv, _, md, mv, _ = _series()
    flags = SS.special_flags(md)
    i_mu = MU_AT + 1 + 10  # a later bar in the augmented series
    i_base = i_mu - 1
    # the builder's expression, with the special bar removed from the window
    vx_mu = mv[i_mu] / max(1, np.mean(SS.tail_list(mv, flags, i_mu - 3, 20)))
    vx_base = bv[i_base] / max(1, np.mean(bv[i_base - 23:i_base - 3]))
    assert vx_mu == pytest.approx(vx_base, abs=1e-12)


# ---- family 5: market_state (turnover 20-session median, ffill on a special day) ----
def test_market_state_family_turnover_median_unchanged():
    bd, bv, _, md, mv, _ = _series()
    t_base = pd.Series(bv).rolling(20, min_periods=20).median().iloc[-1]
    flags = SS.special_flags(md)
    t_mu = pd.Series(SS.roll_stat(mv, flags, 20, 20, "median")).ffill().iloc[-1]
    assert t_mu == pytest.approx(t_base, abs=1e-12)  # same as the base at the last session (no special today)


# ---- family 6: cluster_radar (group z-scores with the special sessions removed from the prior window) ----
def test_cluster_radar_family_group_z_unchanged():
    CR = importlib.import_module("cluster_radar")
    bd, bv, _, md, mv, _ = _series()
    u = SimpleNamespace(dates=md)
    lo = CR._nonspecial_lo(u, len(mv) - 1, CR.Z_LOOKBACK_G)
    sp_w = u._sp[lo:]
    z_mu = CR._zhist_masked(list(mv[lo:]), sp_w)
    lo_b = max(0, len(bv) - 1 - CR.Z_LOOKBACK_G)
    z_base = CR.zhist(bv[lo_b:-1], bv[-1])
    assert z_mu == pytest.approx(z_base, abs=1e-12)
    # today special: no z
    u2 = SimpleNamespace(dates=md[:MU_AT + 1])
    lo2 = CR._nonspecial_lo(u2, MU_AT, CR.Z_LOOKBACK_G)
    assert CR._zhist_masked(list(mv[lo2:MU_AT + 1]), u2._sp[lo2:MU_AT + 1]) is None


# ---- family 7: structure (SHist.volz on the masked volume z) ----
def test_structure_family_volz_unchanged():
    ST = importlib.import_module("structure")
    bd, bv, _, md, mv, _ = _series()
    lnv_mu = [float(np.log(x)) for x in mv]
    lnv_base = [float(np.log(x)) for x in bv]
    # the real SHist methods bound to stubs: _special (cached calendar flags) and volz (masked z)
    stub_mu = SimpleNamespace(_cache={}, dates=md, present=lambda j: True, lnv=lambda: lnv_mu)
    stub_mu._special = lambda: ST.SHist._special(stub_mu)
    stub_base = SimpleNamespace(_cache={}, dates=bd, present=lambda j: True, lnv=lambda: lnv_base)
    stub_base._special = lambda: ST.SHist._special(stub_base)
    assert bool(ST.SHist._special(stub_mu)[MU_AT]) is True
    for i in range(MU_AT + 2, N_BASE):
        assert ST.SHist.volz(stub_mu, i + 1) == pytest.approx(ST.SHist.volz(stub_base, i), abs=1e-12)


# ---- family 8: build_monitor (liquidity window over the dates panel, special rows skipped, then ffill) ----
def test_build_monitor_family_liquidity_window_unchanged():
    bd, bv, _, md, mv, _ = _series()
    TL_base = pd.DataFrame({"A": np.asarray(bv, float) / 100.0}, index=bd)
    TL_mu = pd.DataFrame({"A": np.asarray(mv, float) / 100.0}, index=md)
    KM = ~np.asarray(SS.special_flags(md), dtype=bool)
    liq_mu = TL_mu[KM].rolling(20, min_periods=15).mean().shift(1).reindex(TL_mu.index).ffill()
    liq_base = TL_base.rolling(20, min_periods=15).mean().shift(1)
    for i in range(MU_AT + 2, N_BASE):
        assert liq_mu.iloc[i + 1, 0] == pytest.approx(liq_base.iloc[i, 0], abs=1e-12)
