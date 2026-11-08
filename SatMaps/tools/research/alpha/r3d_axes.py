"""R3D research measurements. No panel loading, entry gates, or product writes.

Boundary and threshold choices are SatMaps operationalisations, not teacher quotes.
See phaseD in r3c_prereg_2026-11-08.json. All missing measurements carry reasons.
"""
from __future__ import annotations

from types import SimpleNamespace
import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import data as D  # installs the existing web/tools import path
from jlaw_edges import weekly_bars, _pivot_highs, _pivot_lows

NC = "NOT-COVERED"
BASE_AXES = ("base_vs_prior_weekly_base", "base_duration_ratio", "prior_base_drop_volume_ratio")
GARCH_AXES = ("garch_qml_vol", "garch_qml_dryup", "garch_stop_buffer_mult")
WARNING_INPUTS = ("MBI_20_ratio", "MBI_50_ratio", "burst_4_5R_ratio",
                  "net_new_20d_highs_lows", "pct_above_ema10", "up_down_volume_ratio")
AXES = BASE_AXES + ("failed_pivot_cuts_in_base", "warning_day_satmaps6", "warning_cleared", "IPO_EP") + GARCH_AXES


def missing(keys, reason):
    return {k + suffix: reason if suffix else NC for k in keys for suffix in ("", "_reason")}


def detect_weekly_base(bars):
    """UM-007 'Up base vs down base'; UM-008/009 supply and repair context.

    SatMaps boundaries: strict 1-neighbour confirmed weekly pivots; >=3 weeks
    AFTER pivot, >=8% peak-to-low depth. First weekly close above pivot completes
    the base. Current anchor is the latest confirmed pivot. Compare box midpoints. Partial
    current week is permitted; a pivot always needs a later observed week.
    """
    out = missing(BASE_AXES, "No qualifying current and previously completed weekly base.")
    if len(bars) < 5:
        return out
    h, l, c = (np.array([b[key] for b in bars], float) for key in ("high", "low", "close"))
    if not (np.isfinite(h).all() and np.isfinite(l).all() and np.isfinite(c).all()):
        return missing(BASE_AXES, "Missing weekly OHLC evidence.")
    pivots = _pivot_highs(h, 0, len(h) - 1, k=1)
    troughs = _pivot_lows(l, 0, len(l) - 1, k=1)
    completed, current = [], None
    for peak in pivots:
        breaks = np.flatnonzero(c[peak + 1:] > h[peak])
        end = peak + 1 + int(breaks[0]) if len(breaks) else len(bars)
        weeks = end - peak - 1
        if weeks < 3:
            continue
        low = float(np.min(l[peak + 1:end]))
        depth = 1 - low / h[peak]
        if depth < .08 - 1e-12:
            continue
        base = dict(peak=peak, end=end, weeks=weeks, low=low, high=h[peak], depth=depth)
        if end < len(bars):
            completed.append(base)
        elif peak == pivots[-1]:
            current = base
    previous = [base for base in completed if current is not None and base["end"] <= current["peak"]]
    prior = previous[-1] if previous else None
    if current is None or prior is None:
        return out
    peak = current["peak"]
    # Drop ends at first confirmed trough, or running low if still unconfirmed.
    lows = [i for i in troughs if peak < i < current["end"]]
    bottom = lows[0] if lows else peak + 1 + int(np.argmin(l[peak + 1:]))
    volume = np.array([b.get("volume", np.nan) for b in bars], float)
    previous = volume[prior["peak"] + 1:prior["end"]]
    drop = volume[peak + 1:bottom + 1]
    ratio = float(np.mean(drop) / np.mean(previous)) if (
        np.isfinite(previous).all() and np.isfinite(drop).all() and np.mean(previous) > 0) else None
    up = current["high"] + current["low"] >= prior["high"] + prior["low"]
    label = "UP_BASE" if up else ("DOWN_BASE_HIGH_SUPPLY" if ratio is not None and ratio >= 1.5
                                  and current["depth"] >= .20 - 1e-12 else "DOWN_BASE_REPAIRING")
    if not up and ratio is None:
        label = NC
    out.update(base_vs_prior_weekly_base=label,
               base_vs_prior_weekly_base_reason="Missing drop/prior-base volume for supply split." if label == NC else "",
               base_duration_ratio=current["weeks"] / prior["weeks"], base_duration_ratio_reason="",
               prior_base_drop_volume_ratio=ratio if ratio is not None else NC,
               prior_base_drop_volume_ratio_reason="Missing or zero prior-base volume." if ratio is None else "",
               current_base_peak_week=peak, current_base_pivot=float(current["high"]),
               current_base_start=bars[peak]["friday"])
    return out


def failed_pivot_cuts(close, pivot, start, t):
    """UM-021 'Stock nature uses history as a prior'; UM-023 'Linearity economics'.

    Count sessions, not deduplicated attempts. Only j+3 < t windows qualify.
    Pivot is the fixed weekly anchor, never a high including the breakout itself.
    """
    return sum(close[j] > pivot and np.any(np.asarray(close[j + 1:j + 4]) < pivot)
               for j in range(start, max(start, t - 3)))


def weekly_axis_at(rec, dates, k):
    """Adapt one symbol to the existing weekly_bars API; no dense market matrix."""
    local_dates = np.asarray(dates)[np.asarray(rec["i"], int)[:k + 1]]
    m = SimpleNamespace(dates=local_dates,
                        high=np.asarray(rec["adj_high"])[:k + 1, None],
                        low=np.asarray(rec["adj_low"])[:k + 1, None],
                        close=np.asarray(rec["adj_close"])[:k + 1, None])
    bars, _ = weekly_bars(m, 0, k, look=k + 1)
    # weekly_bars deliberately has no volume output; aggregate to its same ISO week.
    volumes = {}
    for day, v in zip(local_dates, rec.get("adj_volume", np.full(k + 1, np.nan))[:k + 1]):
        stamp = pd.Timestamp(str(day))
        friday = (stamp + pd.Timedelta(days=4 - stamp.weekday())).strftime("%Y-%m-%d")
        volumes.setdefault(friday, []).append(v)
    for b in bars:
        values = np.asarray(volumes[b["friday"]], float)
        b["volume"] = float(values.sum()) if np.isfinite(values).all() else np.nan
    out = detect_weekly_base(bars)
    if "current_base_pivot" not in out:
        out.update(missing(("failed_pivot_cuts_in_base",), "No paired weekly base boundaries."))
    else:
        # Start after the pivot week, matching the weekly duration convention.
        start = int(np.searchsorted(local_dates, out["current_base_start"], side="right"))
        out["failed_pivot_cuts_in_base"] = failed_pivot_cuts(rec["adj_close"], out["current_base_pivot"], start, k)
        out["failed_pivot_cuts_in_base_reason"] = ""
    return {key: value for key, value in out.items() if key in AXES or key.endswith("_reason")}


def garch_qml(close, min_returns=50):
    """Expanding variance-targeted Gaussian QML, refit every 20 stock sessions.

    At t fit r[1:t], including mean and variance; forecast uses r[t-1] only.
    Grid is vectorised across candidates, never across symbols. Missing returns
    make the affected expanding history NOT-COVERED, rather than imputing prices.
    """
    close = np.asarray(close, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        returns = np.r_[np.nan, np.diff(np.log(close))]
    n = len(close)
    sigma = np.full(n, np.nan)
    grid = np.array([(a, b) for a in (.05, .08, .12, .16) for b in (.80, .85, .88, .91) if a + b < .985])
    a, b = grid.T
    fitted = None
    for t in range(min_returns + 1, n):
        history = returns[1:t]
        if not np.isfinite(history).all():
            continue
        if fitted is None or (t - min_returns - 1) % 20 == 0:
            mu, variance = float(history.mean()), float(history.var())
            if variance <= 0:
                fitted = None
                continue
            omega = (1 - a - b) * variance
            h = np.full(len(grid), variance)
            loss = np.zeros(len(grid))
            for residual in history - mu:
                loss += np.log(h) + residual**2 / h
                h = omega + a * residual**2 + b * h
            best = int(np.argmin(loss))
            fitted = (mu, omega[best], a[best], b[best])
            forecast = h[best]
        else:
            mu, omega_best, alpha, beta = fitted
            forecast = omega_best + alpha * (returns[t - 1] - mu)**2 + beta * forecast
        sigma[t] = np.sqrt(forecast) * 100
    vol = pd.Series(sigma)
    dryup = vol / vol.rolling(50).mean()
    rank = np.full(n, np.nan)
    for t in range(n):
        history = sigma[:t + 1]
        history = history[np.isfinite(history)]
        if np.isfinite(sigma[t]):
            rank[t] = np.mean(history <= sigma[t])
    out = pd.DataFrame(dict(garch_qml_vol=vol, garch_qml_dryup=dryup,
                            garch_stop_buffer_mult=1.10 + .10 * rank))
    for key in GARCH_AXES:
        out[key + "_reason"] = np.where(out[key].notna(), "", "Insufficient finite expanding returns or 50 forecast observations.")
        out[key] = out[key].astype(object).where(out[key].notna(), NC)
    return out


def warning_axes(frame, proxy_high=None, proxy_close=None):
    """UM-079/080/156: SatMaps-6 proxy, NOT Umang's unidentified six columns.

    Red = R20<50, R50<60, burst<100, net new 20d highs-lows<0,
    percent above EMA10<40, up/down volume<0.8. Require all six observations.
    Three red => warning. UM-080 specifies a subsequent CLOSE above the saved
    warning-day high, or burst>400. Unknown warning history stays explicit.
    """
    values = frame.reindex(columns=WARNING_INPUTS).apply(pd.to_numeric, errors="coerce")
    out = pd.DataFrame(index=frame.index)
    flags, clears, reasons, clear_reasons = [], [], [], []
    active_high, active = None, False
    for i, row in enumerate(values.to_numpy(float)):
        valid = np.isfinite(row).all()
        warning = bool(np.sum(row < np.array([50, 60, 100, 0, 40, .8])) >= 3) if valid else NC
        high = float(proxy_high[i]) if proxy_high is not None else np.nan
        close = float(proxy_close[i]) if proxy_close is not None else np.nan
        cleared = False
        reason = ""
        if active is None:
            if np.isfinite(row[2]) and row[2] > 400:
                cleared, active = True, False
            else:
                cleared, reason = NC, "Earlier SatMaps-6 warning state or warning high is unknown."
        elif active:
            if (np.isfinite(row[2]) and row[2] > 400) or (active_high is not None and np.isfinite(close) and close > active_high):
                cleared, active, active_high = True, False, None
            elif active_high is None or not np.isfinite(close) or not np.isfinite(row[2]):
                cleared, reason = NC, "Missing Nifty 500 warning high, current close or burst evidence for clearing."
        if warning is True:
            active, active_high = True, high if np.isfinite(high) else None
        elif warning == NC:
            active, active_high = None, None
            if cleared is False:
                cleared, reason = NC, "SatMaps-6 warning state is unknown; no false clearance imputation."
        flags.append(warning)
        clears.append(cleared)
        reasons.append("" if valid else "SatMaps-6 requires all six eligible-universe observations.")
        clear_reasons.append(reason)
    out["warning_day_satmaps6"] = pd.Series(flags, index=out.index, dtype=object)
    out["warning_day_satmaps6_reason"] = reasons
    out["warning_cleared"] = pd.Series(clears, index=out.index, dtype=object)
    out["warning_cleared_reason"] = clear_reasons
    return out


def nifty500_proxy(dates):
    """Read dated NIFTY 500 highs and closes, streaming the existing index feed.

    A close-only row does not provide a warning-day high. No high imputation.
    """
    values = {}
    path = Path(D.SAT) / "design/data/feeds/index_history.jsonl"
    if path.exists():
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                row = json.loads(line)
                if row.get("index") != "NIFTY 500":
                    continue
                day = str(row.get("date", ""))[:10]
                known = str(row.get("as_of") or row.get("asof") or day)[:10]
                high, close = (pd.to_numeric(row.get(k), errors="coerce") for k in ("high", "close"))
                if day and known <= day:
                    values[day] = (float(high), float(close))
    return tuple(np.array([values.get(day, (np.nan, np.nan))[i] for day in dates]) for i in (0, 1))


def warning_market_inputs(md, market, excluded=()):
    """Same EQ/BE, non-ETF, trailing median turnover >=5 Cr universe as R3c."""
    from .r3c import _ema
    n = len(md.dates)
    counts = {key: np.zeros(n) for key in ("newhigh", "newlow", "above", "valid", "upvol", "downvol", "ret_n", "hl_n")}
    for sym, rec in md.S.items():
        if sym in excluded:
            continue
        c = np.asarray(rec["adj_close"], float)
        di = np.asarray(rec["i"], int)
        eligible = (pd.Series(rec["turnover_cr"]).rolling(20).median().to_numpy() >= 5)
        eligible &= np.isin(rec["series"], ("EQ", "BE")) & np.isfinite(c) & (c > 0)
        ema = _ema(c, 10)
        valid = eligible & np.isfinite(ema)
        counts["valid"][di] += valid
        counts["above"][di] += valid & (c > ema)
        prior_hi = pd.Series(rec["adj_high"]).rolling(20).max().shift(1).to_numpy()
        prior_lo = pd.Series(rec["adj_low"]).rolling(20).min().shift(1).to_numpy()
        valid = eligible & np.isfinite(prior_hi) & np.isfinite(prior_lo)
        counts["hl_n"][di] += valid
        counts["newhigh"][di] += valid & (c > prior_hi)
        counts["newlow"][di] += valid & (c < prior_lo)
        ret = np.r_[np.nan, np.diff(c)]
        volume = np.asarray(rec["adj_volume"], float)
        valid = eligible & np.isfinite(ret) & np.isfinite(volume)
        counts["ret_n"][di] += valid
        counts["upvol"][di] += np.where(valid & (ret > 0), volume, 0)
        counts["downvol"][di] += np.where(valid & (ret < 0), volume, 0)
    out = market.reindex(md.dates).copy()
    out["net_new_20d_highs_lows"] = np.where(counts["hl_n"] > 0, counts["newhigh"] - counts["newlow"], np.nan)
    with np.errstate(divide="ignore", invalid="ignore"):
        out["pct_above_ema10"] = 100 * counts["above"] / counts["valid"]
        out["up_down_volume_ratio"] = counts["upvol"] / counts["downvol"]
    out.replace([np.inf, -np.inf], np.nan, inplace=True)
    return out


def ipo_ep(row):
    """CK-269 'IPO_EP is a formal cross-engine subtype'; CK-270 research cohorts.

    Shared panel rows without family are evaluated in A5 context, never gated.
    ep_family permits a separate same-session A3 signal to supply EP evidence.
    """
    if row.get("family", "A5") != "A5":
        return dict(IPO_EP=False, IPO_EP_reason="Outside A5 family.")
    age, locked, days = (pd.to_numeric(row.get(k), errors="coerce") for k in ("age_true", "listing_locked_fraction", "days_since_ep"))
    if not (np.isfinite(age) and np.isfinite(locked)):
        return missing(("IPO_EP",), "Missing true listing age or listing locked fraction.")
    if age < 0 or age > 250 or not 0 <= locked < .5:
        return dict(IPO_EP=False, IPO_EP_reason="Outside listing window or locked-fraction cohort.")
    ep_family = str(row.get("ep_family", ""))
    if ep_family.startswith("A3") or (np.isfinite(days) and 0 <= days <= min(5, age)):
        return dict(IPO_EP=True, IPO_EP_reason="A5 listing window with as-of EP evidence (CK-269/270).")
    if not np.isfinite(days):
        return missing(("IPO_EP",), "No dated EP evidence or observed days_since_ep.")
    return dict(IPO_EP=False, IPO_EP_reason="No EP within five stock sessions and the listing window.")


def enrich_axes(p, md, market):
    """R3c import+call integration; compute each stock forecast once per symbol."""
    from .studies_chop import _study_etfs
    for key in AXES:
        p[key] = pd.Series(NC, index=p.index, dtype=object)
        p[key + "_reason"] = "No eligible adjusted-bar history."
    inputs = warning_market_inputs(md, market, set(_study_etfs()))
    # Callers may provide a dated proxy in the market frame. Never fabricate an index.
    if "nifty500_high" in inputs:
        high = pd.to_numeric(inputs["nifty500_high"], errors="coerce").to_numpy()
        close = pd.to_numeric(inputs.get("nifty500_close", pd.Series(np.nan, index=inputs.index)), errors="coerce").to_numpy()
    else:
        high, close = nifty500_proxy(md.dates)
    warnings = warning_axes(inputs, high, close)
    ep_keys = set()
    if "family" in p:
        ep_keys = set(zip(p.loc[p.family.astype(str).str.startswith("A3"), "symbol"],
                          p.loc[p.family.astype(str).str.startswith("A3"), "session"]))
    for key in warnings:
        p[key] = p.session.map(warnings[key])
        if key.endswith("_reason"):
            p[key] = p[key].fillna("No session warning coverage.")
        else:
            # Freeze the mixed boolean/NOT-COVERED dtype independently of future
            # rows; pandas otherwise infers string when every current flag is NC.
            p[key] = p[key].fillna(NC).astype(object)
    for sym, group in p.groupby("symbol", sort=False):
        rec = md.S.get(sym)
        if rec is None:
            continue
        forecasts = garch_qml(rec["adj_close"])
        for idx in group.index:
            day = p.at[idx, "_day"]
            k = int(np.searchsorted(rec["i"], day))
            if k >= len(rec["i"]) or rec["i"][k] != day:
                continue
            values = dict(forecasts.iloc[k])
            values.update(weekly_axis_at(rec, md.dates, k))
            context = p.loc[idx].to_dict()
            if (sym, p.at[idx, "session"]) in ep_keys:
                context["ep_family"] = "A3"
            values.update(ipo_ep(context))
            for key, value in values.items():
                p.at[idx, key] = value
    return p


def phase_d_signals(p, variant, base_variants, fixed_buffer=False):
    """Build registered Phase D arms using accepted entries and the one simulator.

    Return (signals, uncovered) so a missing stop multiplier cannot silently gate
    or impute a candidate. Phase B callers must export uncovered alongside trades.
    No year/panel loading here. fixed_buffer=True is the matched 1.15 comparator.
    """
    from dataclasses import replace
    from . import studies_chop as sc
    from .sim import ExitPlan, SAKATA_LADDER_RULES
    with open(Path(D.SAT) / "design/data/diagnostics/r3c_prereg_2026-11-08.json", encoding="utf-8") as handle:
        phase = json.load(handle)["phaseD"]
    specs = phase["variants"] + [phase["phaseB"]]
    spec = next((v for v in specs if v["id"] == variant), None)
    if spec is None:
        raise ValueError(f"Unregistered Phase D variant: {variant}")
    base = next(v for v in base_variants if v["id"] == spec["base_id"])
    candidates = sc.signals_for_variant(p, base)
    lookup = p.set_index(["symbol", "session"])
    signals, uncovered = [], []
    for sig in candidates:
        # Existing builders share plan objects: isolate every candidate's plans.
        sig.stop, sig.exit = replace(sig.stop), replace(sig.exit)
        sig._family, sig._variant = spec["family"], variant
        if variant in SAKATA_LADDER_RULES:
            sig.exit = ExitPlan(rule=variant, ema_trail=None)
        else:
            row = lookup.loc[(sig.symbol, sig.session)]
            mult = 1.15 if fixed_buffer else pd.to_numeric(row.get("garch_stop_buffer_mult"), errors="coerce")
            if not np.isfinite(mult):
                uncovered.append(dict(symbol=sig.symbol, signalSession=sig.session,
                                      variant=variant, garch_stop_buffer_mult=NC,
                                      garch_stop_buffer_mult_reason="No as-of fitted forecast; no stop imputation."))
                continue
            sig.stop.buffer_mult = float(mult)
        signals.append(sig)
    return signals, uncovered


def stamp_phase_d_rows(rows, p, family):
    """Export R3D axes alongside the existing R3c stamp, without changing its grid."""
    from .r3c import stamp_rows
    stamp_rows(rows, p, family)
    lookup = p.set_index(["symbol", "session"])
    for row in rows:
        key = row["symbol"], row["signalSession"]
        source = lookup.loc[key] if key in lookup.index else {}
        for axis in AXES:
            row[axis] = source.get(axis, NC)
            row[axis + "_reason"] = source.get(axis + "_reason", "No matching signal-session axis.")
        if family != "A5":
            row["IPO_EP"], row["IPO_EP_reason"] = False, "Outside A5 family."
