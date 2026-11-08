"""R3c pre-registered axes and grid wiring. Importing this module never runs a study.

All computations use adjusted prices and trailing stock sessions. No second simulator.
Operational definitions and source gaps are frozen in r3c_prereg_2026-11-08.json.
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

from . import data as D
from .sim import EntryPlan, ExitPlan, StopPlan
from .r3d_axes import enrich_axes as enrich_r3d_axes

PREREG = os.path.join(D.SAT, "design", "data", "diagnostics", "r3c_prereg_2026-11-08.json")
NC = "NOT-COVERED"
GAPS = {
    "failed_pivot_cuts_in_base": "Panel has no pivot-attempt/stop-cut lineage within identified bases (UM-021/023).",
    "base_vs_prior_weekly_base": "Panel has no identified current/prior weekly-base boundaries or supply-repair labels.",
    "base_duration_ratio": "baseDuration65 is a rolling window, not paired current/prior weekly-base durations.",
    "warning_day": "Six scored MBI components are unidentified in the source (UM-079/080/156).",
}
IPO_AXES = ("time_compression_risk", "right_side_tight_sessions", "crowding_context")
STOCK_AXES = ("pct_closes_above_20ema_250d", "count_10pct_thrust_days_250d",
              "tightness_duration_bin", "pp_kind", "upward_wedge_penalty", "tandem_low_range")
MARKET_AXES = ("MBI_20_ratio", "MBI_50_ratio", "burst_4_5R_ratio", "landry_pct")
AXES = STOCK_AXES + tuple(GAPS) + MARKET_AXES + IPO_AXES


def load_variants():
    with open(PREREG, encoding="utf-8") as fh:
        spec = json.load(fh)
    if not 1 <= len(spec["variants"]) <= 12:
        raise ValueError("R3c requires 1..12 pre-registered grid rows")
    return spec["variants"]


def _ema(values, span):
    # Reuse the product's as-of EMA seed, not its SMA breadth as a fake EMA ratio.
    import market_state as MS
    return np.array(MS.ema_series(values, span), dtype=float)


def _wilder(values, period=14):
    """Wilder smoothing seeded by the first full consecutive finite window."""
    x = np.asarray(values, dtype=float)
    out = np.full(len(x), np.nan)
    seed, current = [], None
    for i, value in enumerate(x):
        if not np.isfinite(value):
            seed, current = [], None
            continue
        if current is None:
            seed.append(value)
            if len(seed) == period:
                current = float(np.mean(seed))
                out[i] = current
        else:
            current = (current * (period - 1) + value) / period
            out[i] = current
    return out


def directional(rec):
    h, l, c = (np.asarray(rec[k], float) for k in ("adj_high", "adj_low", "adj_close"))
    prev = np.r_[np.nan, c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - prev), abs(l - prev)))
    up, down = np.r_[np.nan, np.diff(h)], np.r_[np.nan, -np.diff(l)]
    plus = np.where((up > down) & (up > 0), up, 0.)
    minus = np.where((down > up) & (down > 0), down, 0.)
    plus[0] = minus[0] = np.nan
    atr = _wilder(tr)
    with np.errstate(divide="ignore", invalid="ignore"):
        pdi, mdi = 100 * _wilder(plus) / atr, 100 * _wilder(minus) / atr
        den = pdi + mdi
        dx = np.where(den == 0, 0., 100 * abs(pdi - mdi) / den)
    return _wilder(dx), pdi, mdi, tr


def stock_axes(rec):
    c, h, l = (pd.Series(rec[k], dtype=float) for k in ("adj_close", "adj_high", "adj_low"))
    e20, e10 = pd.Series(_ema(c, 20)), pd.Series(_ema(c, 10))
    sma50 = c.rolling(50).mean()
    out = pd.DataFrame(index=c.index)
    valid = c.notna() & e20.notna()
    above = pd.Series(np.where(valid, (c > e20).astype(float), np.nan))
    out["pct_closes_above_20ema_250d"] = 100 * above.rolling(250).mean()
    ret = c.pct_change(fill_method=None)
    thrust = pd.Series(np.where(ret.notna(), (ret >= .10 - 1e-12).astype(float), np.nan))
    out["count_10pct_thrust_days_250d"] = thrust.rolling(250).sum()
    tight = (h.rolling(5).max() - l.rolling(5).min()) / c < .05
    duration, run = [], 0
    for value in tight:
        run = run + 1 if value else 0
        duration.append(run)
    bins = ["0" if n == 0 else "1-4" if n < 5 else "5-9" if n < 10 else "10-19" if n < 20 else "20+" for n in duration]
    out["tightness_duration_bin"] = bins
    out.loc[c.index < 4, "tightness_duration_bin"] = NC
    # Context classification only: these research thresholds do not assert a pocket-pivot event.
    spread = pd.concat([e10, e20, sma50], axis=1)
    convergence = (spread.max(axis=1) - spread.min(axis=1)) / c <= .02
    pullback = (l <= e10) & (c >= e20) & (e10 > e20) & (e10 > e10.shift(5)) & (e20 > e20.shift(5))
    out["pp_kind"] = np.where(sma50.isna(), NC,
                               np.where(convergence, "FIRST", np.where(pullback, "CONTINUATION", "NEITHER")))
    # OLS slope over t-5..t-1: deliberately excludes the trigger bar.
    weights = np.arange(5, dtype=float) - 2
    out["upward_wedge_penalty"] = (c - e20).shift(1).rolling(5).apply(lambda x: float(x @ weights / 10), raw=True)
    _, _, _, tr = directional(rec)
    atr10 = pd.Series(_wilder(tr, 10))
    small = (h - l < atr10) & atr10.notna()
    out["tandem_low_range"] = (small & small.shift(1, fill_value=False) & tight).astype(object)
    out.loc[atr10.isna() | atr10.shift(1).isna(), "tandem_low_range"] = NC
    for key, reason in GAPS.items():
        out[key], out[key + "_reason"] = NC, reason
    for key in STOCK_AXES:
        if out[key].dtype != object:
            out[key] = out[key].astype(object).where(out[key].notna(), NC)
        out[key + "_reason"] = np.where(out[key] == NC, "Insufficient trailing adjusted-bar history.", "")
    return out


def market_axes(md, excluded=()):
    """Stream per-symbol counts into session vectors, never allocate a T x N matrix.

    Denominator: EQ/BE, non-ETF, trailing 20-bar median turnover >=5 Cr; no future members.
    market_state._breadth supplies SMA breadth, so compute the missing EMA ratios here.
    """
    n = len(md.dates)
    counts = {k: np.zeros(n) for k in ("a20", "b20", "a50", "b50", "up", "down", "burst_n", "landry", "landry_n")}
    excluded = set(excluded)
    for sym, rec in md.S.items():
        if sym in excluded:
            continue
        di = rec["i"].astype(int)
        c = np.asarray(rec["adj_close"], float)
        liquid = pd.Series(rec["turnover_cr"]).rolling(20, min_periods=20).median().to_numpy() >= 5
        liquid &= np.isin(rec["series"], ("EQ", "BE")) & np.isfinite(c) & (c > 0)
        for span in (20, 50):
            ema = _ema(c, span)
            valid = liquid & np.isfinite(ema)
            counts[f"a{span}"][di] += valid & (c > ema)
            counts[f"b{span}"][di] += valid & (c < ema)
        ret = np.r_[np.nan, c[1:] / c[:-1] - 1]
        counts["up"][di] += liquid & (ret >= .045 - 1e-12)
        counts["down"][di] += liquid & (ret <= -.045 + 1e-12)
        counts["burst_n"][di] += liquid & np.isfinite(ret)
        adx, plus, minus, _ = directional(rec)
        valid = liquid & np.isfinite(adx) & np.isfinite(plus) & np.isfinite(minus)
        counts["landry_n"][di] += valid
        counts["landry"][di] += valid & (adx >= 30) & (plus > minus)
    out = pd.DataFrame(index=md.dates)
    for name, num, den in (("MBI_20_ratio", "a20", "b20"), ("MBI_50_ratio", "a50", "b50"),
                            ("burst_4_5R_ratio", "up", "down"), ("landry_pct", "landry", "landry_n")):
        with np.errstate(divide="ignore", invalid="ignore"):
            values = 100 * counts[num] / counts[den]
        out[name] = pd.Series(values, index=out.index).astype(object).where(np.isfinite(values), NC)
        out[name + "_reason"] = np.where(np.isfinite(values), "", "No eligible denominator; zero is not imputed.")
    return out


def ipo_axes(rec, k, identity=None, session=None, listing_day=None):
    """65-session base proxy, bounded by the known listing day; context, never a gate."""
    start = max(0, k - 64)
    if listing_day is not None:
        start = max(start, int(np.searchsorted(rec["i"], listing_day)))
    lows, highs = rec["adj_low"][start:k + 1], rec["adj_high"][start:k + 1]
    bottom = start + int(np.argmin(lows))
    depth = 100 * (1 - float(np.min(lows)) / float(np.max(highs)))
    recovery = k - bottom
    tight, count = False, 0
    for j in range(k, bottom - 1, -1):
        if j - 4 < start:
            break
        tight = (max(rec["adj_high"][j - 4:j + 1]) - min(rec["adj_low"][j - 4:j + 1])) / rec["adj_close"][j] < .05
        if not tight:
            break
        count += 1
    out = dict(time_compression_risk=recovery / depth if depth > 0 else NC,
               right_side_tight_sessions=count, crowding_context=NC)
    out["time_compression_risk_reason"] = "Zero base depth." if depth <= 0 else ""
    out["right_side_tight_sessions_reason"] = ""
    out["crowding_context_reason"] = "ipo_identity lacks dated ofs_pct and subscription_total for this session."
    identity = identity or {}
    known = str(identity.get("as_of") or identity.get("asof") or identity.get("listing_day") or "")[:10]
    vals = [identity.get(key) for key in ("ofs_pct", "subscription_total")]
    if session and known and known <= session and all(isinstance(x, (int, float)) and np.isfinite(x) for x in vals):
        # Preserve raw evidence; source gives no numeric NORMAL/ELEVATED/EXTREME thresholds.
        out["crowding_context"] = json.dumps(dict(ofs_pct=float(vals[0]), subscription_total=float(vals[1])), sort_keys=True)
        out["crowding_context_reason"] = ""
    return out


def enrich_axes(p, md, market, identity=None, ipo_map=None):
    p = p.copy()
    identity, ipo_map = identity or {}, ipo_map or {}
    for key in AXES:
        p[key] = pd.Series(NC, index=p.index, dtype=object)
        p[key + "_reason"] = "No eligible adjusted-bar history."
    for sym, g in p.groupby("symbol", sort=False):
        rec = md.S.get(sym)
        if rec is None:
            continue
        axes = stock_axes(rec)
        positions = np.searchsorted(rec["i"], g["_day"].to_numpy(int))
        for idx, k in zip(g.index, positions):
            if k >= len(rec["i"]) or rec["i"][k] != p.at[idx, "_day"]:
                continue
            for key, value in axes.iloc[k].items():
                p.at[idx, key] = value
            listing = ipo_map.get(sym)
            if listing is not None:
                listing_idx = int(np.searchsorted(md.dates, listing.isoformat()))
                for key, value in ipo_axes(rec, k, identity.get(sym), str(p.at[idx, "session"]), listing_idx).items():
                    p.at[idx, key] = value
    for key in MARKET_AXES:
        p[key] = p.session.map(market[key]).fillna(NC)
        p[key + "_reason"] = p.session.map(market[key + "_reason"]).fillna("No session breadth coverage.")
    return enrich_r3d_axes(p, md, market)


def stamp_rows(rows, p, family):
    lookup = p.set_index(["symbol", "session"])
    for row in rows:
        try:
            source = lookup.loc[(row["symbol"], row["signalSession"])]
        except KeyError:
            source = {}
        for key in AXES:
            if family != "A5" and key in IPO_AXES:
                row[key], row[key + "_reason"] = "NOT-APPLICABLE", "A5 only."
            else:
                row[key] = source.get(key, NC)
                row[key + "_reason"] = source.get(key + "_reason", "No matching signal-session row.")


def signals(p, v, base_variants):
    from . import studies_chop as sc
    base = next(x for x in base_variants if x["id"] == v["base_id"])
    config = dict(base, **v)
    if not v.get("two_tranche_ipo"):
        return sc.signals_for_variant(p, config)
    # A5 age/AVWAP/locked cohort as in the accepted entry; replace breakout with a shakeout.
    out = []
    for _, group in p.groupby("symbol", sort=False):
        group = group.sort_values("session")
        for _, row in group.iterrows():
            low, close, prior = row.get("bar_low_raw"), row.get("close_raw"), row.get("prior_low10_raw")
            age = row.get("age_true")
            if not all(sc._finite(x) for x in (low, close, prior, age, row.get("listing_avwap_raw"))):
                continue
            if not (15 <= age <= 75 and low < prior < close and close > row["listing_avwap_raw"]):
                continue
            sig = sc._sig_from_row(row, EntryPlan(risk_fraction=.5, two_tranche_ipo=True, max_delay=1),
                                   StopPlan(kind="fixed", level=low * .945, max_adr=None),
                                   ExitPlan(rule="CHOP_HARVEST_1R_BE"))
            sig._listing_locked_fraction = row.get("listing_locked_fraction")
            out.append(sig)
    return out


def run_year(year):
    """Phase B entry point: one panel year, separate diagnostics, no forward/product writes."""
    from . import studies_chop as sc
    from .portfolio import PortfolioConfig, run_portfolio
    variants = load_variants()  # fail before data loading if not pre-registered
    md, events = sc.build_market_data()
    ca = sc.ca_index(md, events)
    ipo_map, ipo_meta = sc.build_ipo_map(md)
    cal, idx, flow = sc.load_calendar(), sc.load_index_history(), sc.load_flow()
    cal = sc.add_calendar_axes(cal, idx, sc.load_macro_inputs(cal, flow))
    dual, _, blocks, _ = sc.build_sponsorship(flow)
    p = sc.enrich_year(year, md, sc.load_panel(year), idx, D.load_sector_map(), ipo_map, dual, blocks, cal)
    identity_path = os.path.join(D.SAT, "design", "data", "ipo_identity.parquet")
    identity = {}
    if os.path.exists(identity_path):
        identity = {str(r["symbol"]): r for r in pd.read_parquet(identity_path).to_dict("records")}
    p = enrich_axes(p, md, market_axes(md, sc._study_etfs()), identity, ipo_map)
    # Shakeout support is known before the signal; never use future pivot confirmation.
    p["prior_low10_raw"] = np.nan
    for sym, g in p.groupby("symbol", sort=False):
        rec = md.S[sym]
        values = pd.Series(rec["adj_low"]).rolling(10).min().shift(1).to_numpy()
        k = np.searchsorted(rec["i"], g["_day"].to_numpy(int))
        scale = rec["close"][k] / rec["adj_close"][k]
        p.loc[g.index, "prior_low10_raw"] = values[k] * scale
    chop = set(cal.loc[cal.chop_any, "session"])
    base_variants = sc.load_variants()
    out = dict(year=year, prereg=PREREG, ipoMeta=ipo_meta, variants=[], verdict="UNPROVEN")
    for v in variants:
        sigs = [s for s in signals(p, v, base_variants) if s.session in chop and s.session.startswith(str(year))]
        for s in sigs:
            s._family, s._variant = v["family"], v["id"]
            # No risk floor/min_adr widening. Tiny risks remain exclusions/anomalies.
            s.stop.min_adr = None
        rows, keep = sc.simulate_signals(md, sigs, ca)
        for row in rows:
            if row.get("universeExcluded") in ("risk_lt_0.25_adr", "risk_pct_lt_0.1"):
                row["anomaly"], row["anomalyReason"] = True, row["universeExcluded"]
        sc.stamp_trade_states(rows, p, v)
        stamp_rows(rows, p, v["family"])
        clean = [r for r, ok in zip(rows, keep) if ok]
        portfolios = {}
        for risk, heat, slots in ((2., 12., 8), (1., 6., 6), (.5, 5., 10)):
            result = run_portfolio(md, [s for s, ok in zip(sigs, keep) if ok],
                                   PortfolioConfig(risk_pct=risk, heat_cap_pct=heat, max_positions=slots))
            portfolios[f"{risk}/{heat}/{slots}"] = dict(
                signalYear=sc._portfolio_slice(result["curve"], result["trades"], f"{year}-01-01", f"{year}-12-31"),
                metrics=result["metrics"], perYear=result["perYear"],
                byEpisode={ep: sc._portfolio_slice(result["curve"], result["trades"], start, end)
                           for ep, start, end in sc.EPISODES})
        states = sorted({str(r.get("router_state")) for r in clean})
        out["variants"].append(dict(**v, rows=rows, metrics=sc._variant_metrics(clean), portfolio=portfolios,
                                    byState={state: sc._variant_metrics([r for r in clean if str(r.get("router_state")) == state]) for state in states},
                                    byEpisode={ep: sc._variant_metrics([r for r in clean if r.get("episode") == ep]) for ep, _, _ in sc.EPISODES}))
    path = os.path.join(sc.DIAG, f"r3c_{year}_2026-11-08.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(sc._jsonable(out), fh, indent=1)
    return out
