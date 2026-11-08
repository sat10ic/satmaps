"""
Lab overlays for SatMaps rows 41, 42, 46, 48, 52 (+ PrimeTrading entry-type risk / 1% max-pain).

Each overlay is fn(trades: pd.DataFrame, **params) -> pd.DataFrame.
Input trades must be chronologically processable and carry at least:
    symbol, entry_date, exit_date, r_net, family, regime, style
(datetime-like entry_date/exit_date; r_net = per-1R outcome of the trade).

Every overlay returns the SAME rows (order preserved) with at least:
    size_mult   (float, 0 = trade skipped)
    r_weighted  (= r_net * size_mult)
plus overlay-specific state columns (documented per function).

No-look-ahead contract: a trade's outcome (r_net) becomes "known" to every
other overlay's running state only at its own exit_date. Decisions for a
trade are made using only information known strictly before that trade's
own entry_date (ties broken by requiring the other trade's exit_date to be
STRICTLY earlier than the entry_date being decided -- same-day exits are
treated as not-yet-known, which is the conservative / safe direction).

Source anchors (design/SATMAPS_MASTER_SPEC_2026-09-26.md §7.2):
    row 41 -- circuit breaker (WRI-08-010, pp.135-136)
    row 42 -- sizing matrix (WRI-16-008, pp.248-249)
    row 46 -- focus-list caps (TRH-09-008 / TRH-07-010)
    row 48 -- portfolio heat (TRH-06-002/012)
    row 52 -- risk-capital sizing base + backtest haircut (WRI-09-011/013)
PrimeTrading digest (design/knowledge/PRIMETRADING_DIGEST_2026-09-27.md §1):
    entry-type risk (0.25% weakness / 0.5% confirmation / up to 1% high conviction)
    1% account max-pain exit override (Assumption: no options/implied-move data on
    NSE, so "max-pain" here is implemented as a floor on realized per-trade account-%
    loss, not an intraday stop -- see risk_capital_maxpain()).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

REQUIRED_COLS = ["symbol", "entry_date", "exit_date", "r_net"]


def _prep(trades: pd.DataFrame, entry_col="entry_date", exit_col="exit_date") -> pd.DataFrame:
    """Sort by entry_date (stable), reset to a plain 0..n-1 range index."""
    missing = [c for c in REQUIRED_COLS if c not in trades.columns]
    if missing:
        raise ValueError(f"trades missing required columns: {missing}")
    df = trades.copy()
    df[entry_col] = pd.to_datetime(df[entry_col])
    df[exit_col] = pd.to_datetime(df[exit_col])
    df = df.sort_values(entry_col, kind="mergesort").reset_index(drop=True)
    return df


def _exit_order(df: pd.DataFrame, exit_col="exit_date") -> np.ndarray:
    """Row positions (into df, which is already 0..n-1) ordered by exit_date."""
    return df.sort_values(exit_col, kind="mergesort").index.to_numpy()


# --------------------------------------------------------------------------
# Row 41 -- circuit breaker
# --------------------------------------------------------------------------
def circuit_breaker(
    trades: pd.DataFrame,
    loss_streak_n: int = 3,
    cooldown_sessions: int = 5,
    daily_loss_stop_r: float | None = None,
    weekly_loss_stop_r: float | None = None,
    entry_col: str = "entry_date",
    exit_col: str = "exit_date",
    r_col: str = "r_net",
) -> pd.DataFrame:
    """
    3 consecutive losses -> lock new entries for `cooldown_sessions` sessions.
    Optional daily/weekly loss stop: if realized R on a calendar day/ISO-week
    drops at/below the (negative) threshold, lock new entries for the rest of
    that day/week too.

    "Sessions" = distinct trading days implied by the trades themselves (union
    of all entry_date/exit_date values seen so far) -- Assumption: no external
    market calendar is passed in.

    Added columns: size_mult, r_weighted, cb_locked (bool, decision-time state),
    cb_reason (str), consecutive_losses_before (int, state at decision time).
    """
    df = _prep(trades, entry_col, exit_col)
    n = len(df)
    exit_pos = _exit_order(df, exit_col)

    # session calendar built incrementally as dates are observed (no look-ahead:
    # we only ever look up "how many sessions have elapsed" using dates already
    # seen by the pointer sweep below).
    seen_dates: list[pd.Timestamp] = []

    consecutive_losses = 0
    daily_r: dict[pd.Timestamp, float] = {}
    weekly_r: dict[tuple, float] = {}
    lock_reason = None
    lock_release_session_count = None  # sessions-seen count at which lock lifts

    size_mult = np.ones(n, dtype=float)
    locked_col = np.zeros(n, dtype=bool)
    reason_col = np.empty(n, dtype=object)
    streak_col = np.zeros(n, dtype=int)

    ptr = 0

    def _note_seen(d):
        if not seen_dates or seen_dates[-1] != d:
            seen_dates.append(d)

    for i in range(n):
        entry_date_i = df.at[i, entry_col]
        # advance exit sweep: apply every exit strictly before this entry's date
        while ptr < n:
            j = exit_pos[ptr]
            ex_date = df.at[j, exit_col]
            if ex_date >= entry_date_i:
                break
            r = df.at[j, r_col]
            _note_seen(ex_date)
            if r < 0:
                consecutive_losses += 1
            else:
                consecutive_losses = 0
            daily_r[ex_date] = daily_r.get(ex_date, 0.0) + r
            wk = (ex_date.isocalendar().year, ex_date.isocalendar().week)
            weekly_r[wk] = weekly_r.get(wk, 0.0) + r

            # trigger locks based on info now known
            nonlocal_trigger = None
            if consecutive_losses >= loss_streak_n:
                nonlocal_trigger = f"loss_streak>={loss_streak_n}"
            if daily_loss_stop_r is not None and daily_r[ex_date] <= daily_loss_stop_r:
                nonlocal_trigger = "daily_loss_stop"
            if weekly_loss_stop_r is not None and weekly_r[wk] <= weekly_loss_stop_r:
                nonlocal_trigger = "weekly_loss_stop"
            if nonlocal_trigger is not None:
                lock_reason = nonlocal_trigger
                lock_release_session_count = len(seen_dates) + cooldown_sessions
            ptr += 1

        _note_seen(entry_date_i)
        sessions_elapsed = len(seen_dates)
        is_locked = (
            lock_release_session_count is not None
            and sessions_elapsed <= lock_release_session_count
        )

        streak_col[i] = consecutive_losses
        locked_col[i] = is_locked
        if is_locked:
            size_mult[i] = 0.0
            reason_col[i] = lock_reason
        else:
            reason_col[i] = ""

    out = df.copy()
    out["size_mult"] = size_mult
    out["r_weighted"] = out[r_col] * out["size_mult"]
    out["cb_locked"] = locked_col
    out["cb_reason"] = reason_col
    out["consecutive_losses_before"] = streak_col
    return out


# --------------------------------------------------------------------------
# Row 42 -- sizing matrix (WRI-16-008)
# --------------------------------------------------------------------------
def sizing_matrix(
    trades: pd.DataFrame,
    cold_dd_pct: float = 3.0,
    cold_lookback: int = 5,
    cold_loss_n: int = 3,
    hot_within_pct: float = 1.0,
    hot_lookback: int = 5,
    hot_win_n: int = 3,
    cold_mult: float = 0.5,
    hot_mult_cap: float = 2.0,
    risk_pct: float = 0.01,
    capital: float = 150_000.0,
    top_grade_col: str | None = None,
    top_grade_values: tuple | None = None,
    entry_col: str = "entry_date",
    exit_col: str = "exit_date",
    r_col: str = "r_net",
) -> pd.DataFrame:
    """
    cold = running-equity DD > cold_dd_pct% from peak, OR >= cold_loss_n losses
    in the last cold_lookback closed trades  -> size_mult = cold_mult; no
    top-grade trades allowed while cold (skipped, size_mult forced to 0) if
    `top_grade_col`/`top_grade_values` identify them.
    hot = within hot_within_pct% of peak AND >= hot_win_n wins in the last
    hot_lookback closed trades -> size_mult up to hot_mult_cap (uses
    hot_mult_cap directly, owner-set cap per row-42 test/keep rule).
    neutral = 1.0x.

    Equity proxy: capital + cumulative realized r_net * risk_pct * capital,
    updated only at each trade's own exit_date (Assumption: dollar equity
    curve approximated from R-multiples since trades carry no price/size $).

    Added columns: size_mult, r_weighted, sizing_state (cold/hot/neutral),
    dd_pct_before (float), last5_losses_before (int), last5_wins_before (int).
    """
    df = _prep(trades, entry_col, exit_col)
    n = len(df)
    exit_pos = _exit_order(df, exit_col)

    equity = capital
    peak = capital
    closed_outcomes: list[float] = []  # chronological (by exit) realized r_net

    size_mult = np.ones(n, dtype=float)
    state_col = np.empty(n, dtype=object)
    dd_col = np.zeros(n, dtype=float)
    last5_loss_col = np.zeros(n, dtype=int)
    last5_win_col = np.zeros(n, dtype=int)

    ptr = 0
    for i in range(n):
        entry_date_i = df.at[i, entry_col]
        while ptr < n:
            j = exit_pos[ptr]
            ex_date = df.at[j, exit_col]
            if ex_date >= entry_date_i:
                break
            r = df.at[j, r_col]
            equity += r * risk_pct * capital
            peak = max(peak, equity)
            closed_outcomes.append(r)
            ptr += 1

        dd_pct = 0.0 if peak <= 0 else (peak - equity) / peak * 100.0
        last5 = closed_outcomes[-cold_lookback:] if cold_lookback else []
        last5_losses = sum(1 for r in last5 if r < 0)
        last5h = closed_outcomes[-hot_lookback:] if hot_lookback else []
        last5_wins = sum(1 for r in last5h if r > 0)

        is_cold = dd_pct > cold_dd_pct or last5_losses >= cold_loss_n
        is_hot = (dd_pct <= hot_within_pct) and (last5_wins >= hot_win_n)

        if is_cold:
            state = "cold"
            mult = cold_mult
            if top_grade_col is not None and top_grade_values is not None:
                if df.at[i, top_grade_col] in top_grade_values:
                    mult = 0.0
        elif is_hot:
            state = "hot"
            mult = hot_mult_cap
        else:
            state = "neutral"
            mult = 1.0

        size_mult[i] = mult
        state_col[i] = state
        dd_col[i] = dd_pct
        last5_loss_col[i] = last5_losses
        last5_win_col[i] = last5_wins

    out = df.copy()
    out["size_mult"] = size_mult
    out["r_weighted"] = out[r_col] * out["size_mult"]
    out["sizing_state"] = state_col
    out["dd_pct_before"] = dd_col
    out["last5_losses_before"] = last5_loss_col
    out["last5_wins_before"] = last5_win_col
    return out


# --------------------------------------------------------------------------
# Row 46 -- focus-list caps
# --------------------------------------------------------------------------
def focus_caps(
    trades: pd.DataFrame,
    daily_cap: int = 5,
    weekly_cap: int = 15,
    priority_col: str | None = None,
    entry_col: str = "entry_date",
) -> pd.DataFrame:
    """
    Caps NEW entries per day / per ISO-week. No outcome look-ahead concern
    here (pure entry-count gate), but ordering still matters: entries are
    admitted in ascending entry_date order, and (if given) descending
    `priority_col` within a tied day/week, else original row order.

    Added columns: size_mult, r_weighted, focus_reason ('' / 'daily_cap' /
    'weekly_cap'), day_rank (1-based admit-order rank within the day),
    week_rank (1-based admit-order rank within the ISO week).
    """
    df = trades.copy()
    df[entry_col] = pd.to_datetime(df[entry_col])
    sort_cols = [entry_col]
    ascending = [True]
    if priority_col is not None:
        sort_cols.append(priority_col)
        ascending.append(False)
    df = df.sort_values(sort_cols, ascending=ascending, kind="mergesort").reset_index(drop=True)

    day_count: dict[pd.Timestamp, int] = {}
    week_count: dict[tuple, int] = {}
    n = len(df)
    size_mult = np.ones(n, dtype=float)
    reason_col = np.empty(n, dtype=object)
    day_rank_col = np.zeros(n, dtype=int)
    week_rank_col = np.zeros(n, dtype=int)

    for i in range(n):
        d = df.at[i, entry_col]
        wk = (d.isocalendar().year, d.isocalendar().week)
        day_count[d] = day_count.get(d, 0) + 1
        week_count[wk] = week_count.get(wk, 0) + 1
        day_rank_col[i] = day_count[d]
        week_rank_col[i] = week_count[wk]

        reason = ""
        mult = 1.0
        if day_count[d] > daily_cap:
            mult = 0.0
            reason = "daily_cap"
        elif week_count[wk] > weekly_cap:
            mult = 0.0
            reason = "weekly_cap"
        size_mult[i] = mult
        reason_col[i] = reason

    r_col = "r_net" if "r_net" in df.columns else None
    out = df.copy()
    out["size_mult"] = size_mult
    if r_col:
        out["r_weighted"] = out[r_col] * out["size_mult"]
    out["focus_reason"] = reason_col
    out["day_rank"] = day_rank_col
    out["week_rank"] = week_rank_col
    return out


# --------------------------------------------------------------------------
# Row 48 -- portfolio heat cap
# --------------------------------------------------------------------------
def portfolio_heat_cap(
    trades: pd.DataFrame,
    heat_cap_pct: float = 20.0,
    stop_pct: float = 1.0,
    size_mult_col: str | None = None,
    mode: str = "skip",
    entry_col: str = "entry_date",
    exit_col: str = "exit_date",
    r_col: str = "r_net",
) -> pd.DataFrame:
    """
    Portfolio heat = Sigma(size% x stop%) across currently-open positions.
    `stop_pct` is a flat assumed per-trade stop distance in % (Assumption:
    the generic trades frame carries no entry/stop prices, so a single
    stop_pct param stands in for TRH-06-002/012's per-trade stop%; pass a
    per-row stop% column name via `stop_pct` if available by giving a Series
    instead of a float).
    If `size_mult_col` is given (chain after sizing_matrix/circuit_breaker),
    the incoming size_mult scales this trade's heat contribution before the
    cap check; otherwise heat is computed at full (1.0x) size.
    mode='skip' -> trades that would breach the cap get size_mult 0.
    mode='scale' -> trades that would breach get scaled down to exactly fill
    remaining headroom (never negative, never above their incoming mult).

    Added columns: size_mult, r_weighted, heat_before_entry (portfolio heat %
    from already-open positions, computed BEFORE admitting this trade),
    heat_reason.
    """
    if mode not in ("skip", "scale"):
        raise ValueError("mode must be 'skip' or 'scale'")
    df = _prep(trades, entry_col, exit_col)
    n = len(df)

    incoming_mult = (
        df[size_mult_col].to_numpy(dtype=float) if size_mult_col else np.ones(n, dtype=float)
    )
    stop_series = (
        stop_pct.reindex(df.index).to_numpy(dtype=float)
        if isinstance(stop_pct, pd.Series)
        else np.full(n, float(stop_pct))
    )

    # open positions: list of (exit_date, heat_contribution)
    open_positions: list[tuple[pd.Timestamp, float]] = []

    size_mult = np.zeros(n, dtype=float)
    heat_before_col = np.zeros(n, dtype=float)
    reason_col = np.empty(n, dtype=object)

    for i in range(n):
        entry_date_i = df.at[i, entry_col]
        # release positions that have already exited as of this entry decision
        open_positions = [(ed, h) for (ed, h) in open_positions if ed >= entry_date_i]

        heat_now = sum(h for _, h in open_positions)
        heat_before_col[i] = heat_now

        want_mult = incoming_mult[i]
        want_heat = want_mult * stop_series[i]
        headroom = heat_cap_pct - heat_now

        if want_mult <= 0:
            mult = 0.0
            reason = "prior_overlay_skip"
        elif want_heat <= headroom + 1e-9:
            mult = want_mult
            reason = ""
        elif mode == "skip":
            mult = 0.0
            reason = "heat_cap"
        else:  # scale
            if headroom <= 0 or stop_series[i] <= 0:
                mult = 0.0
            else:
                mult = min(want_mult, headroom / stop_series[i])
            reason = "heat_cap_scaled"

        size_mult[i] = mult
        reason_col[i] = reason
        if mult > 0:
            open_positions.append((df.at[i, exit_col], mult * stop_series[i]))

    out = df.copy()
    out["size_mult"] = size_mult
    out["r_weighted"] = out[r_col] * out["size_mult"]
    out["heat_before_entry"] = heat_before_col
    out["heat_reason"] = reason_col
    return out


# --------------------------------------------------------------------------
# Row 52 + PrimeTrading -- risk-capital base, backtest haircut, 1% max-pain
# --------------------------------------------------------------------------
def risk_capital_maxpain(
    trades: pd.DataFrame,
    risk_pct: float = 0.01,
    capital: float = 150_000.0,
    risk_capital_frac: float = 1.0,
    max_pain_pct: float = 0.01,
    size_mult_col: str = "size_mult",
    r_col: str = "r_net",
) -> pd.DataFrame:
    """
    Row 52: sizing base = risk capital, not full equity
      -> risk_capital = capital * risk_capital_frac (owner-set max annual DD
         fraction; Assumption: risk_capital_frac defaults to 1.0, i.e. no
         reduction, until the owner sets §10 risk profile).
    PrimeTrading digest §1: 1% account max-pain exit override
      -> per-trade realized loss is floored so it can never exceed
         max_pain_pct of the risk_capital, expressed back in R terms:
         r_floor = -(max_pain_pct * risk_capital) / (risk_pct * capital * size_mult)
         (Unverified: PrimeTrading's rule is an intraday stop against options
         implied-move data, not available on NSE; this floor is an EOD,
         post-hoc approximation of the same "never lose more than 1% on one
         name" intent -- flagged as Assumption.)

    Added columns: size_mult (passthrough), r_weighted (post-floor),
    r_weighted_unfloored, max_pain_triggered (bool).
    """
    df = trades.copy()
    risk_capital = capital * risk_capital_frac
    size_mult = df[size_mult_col].to_numpy(dtype=float)
    r = df[r_col].to_numpy(dtype=float)

    r_weighted_unfloored = r * size_mult
    account_pct_move = r_weighted_unfloored * risk_pct * capital / risk_capital
    triggered = account_pct_move < -max_pain_pct

    r_weighted = r_weighted_unfloored.copy()
    with np.errstate(divide="ignore", invalid="ignore"):
        r_floor = np.where(
            size_mult > 0,
            -(max_pain_pct * risk_capital) / (risk_pct * capital * np.where(size_mult == 0, np.nan, size_mult)),
            -np.inf,
        )
    r_weighted = np.where(triggered, r_floor * size_mult, r_weighted)

    out = df.copy()
    out["size_mult"] = size_mult
    out["r_weighted_unfloored"] = r_weighted_unfloored
    out["r_weighted"] = r_weighted
    out["max_pain_triggered"] = triggered
    return out


def apply_backtest_haircut(
    trades: pd.DataFrame,
    haircut_winrate_pp: float = 12.5,
    haircut_payoff_pct: float = 25.0,
    r_col: str = "r_weighted",
    size_mult_col: str = "size_mult",
    seed: int = 42,
) -> pd.DataFrame:
    """
    Row 52: discount the backtest win rate 10-15 pp and payoff 20-30% before
    sizing off it. Defaults use the midpoints (12.5pp / 25%) of the master
    spec's ranges -- Assumption: pick a param at call time to sweep the band.

    Implementation: among taken trades (size_mult > 0), deterministically
    (seeded) flip just enough winners to losers to hit the haircut win rate,
    then shrink every remaining winner's r by haircut_payoff_pct.

    Added column: r_weighted_haircut, haircut_flipped (bool).
    """
    df = trades.copy()
    taken_mask = df[size_mult_col] > 0
    r = df[r_col].to_numpy(dtype=float)
    flipped = np.zeros(len(df), dtype=bool)
    r_hc = r.copy()

    taken_idx = np.where(taken_mask.to_numpy())[0]
    if len(taken_idx) > 0:
        win_idx = taken_idx[r[taken_idx] > 0]
        n_taken = len(taken_idx)
        win_rate = len(win_idx) / n_taken
        target_win_rate = max(0.0, win_rate - haircut_winrate_pp / 100.0)
        n_flip = max(0, int(round((win_rate - target_win_rate) * n_taken)))
        n_flip = min(n_flip, len(win_idx))
        if n_flip > 0:
            rng = np.random.default_rng(seed)
            flip_sel = rng.choice(win_idx, size=n_flip, replace=False)
            r_hc[flip_sel] = -np.abs(r[flip_sel])
            flipped[flip_sel] = True

        still_win = taken_idx[(r_hc[taken_idx] > 0)]
        r_hc[still_win] = r_hc[still_win] * (1.0 - haircut_payoff_pct / 100.0)

    out = df.copy()
    out["r_weighted_haircut"] = r_hc
    out["haircut_flipped"] = flipped
    return out


# --------------------------------------------------------------------------
# Shared metrics
# --------------------------------------------------------------------------
def equity_metrics(
    df: pd.DataFrame,
    risk_pct: float = 0.01,
    capital: float = 150_000.0,
    r_col: str = "r_weighted",
    exit_col: str = "exit_date",
    size_mult_col: str = "size_mult",
) -> dict:
    """
    total R, CAGR proxy, max drawdown %, monthly Sharpe, trades taken/skipped.
    PnL is realized at exit_date (state updates at exit, matching the overlay
    no-look-ahead contract). CAGR/DD are computed off an R-derived $ equity
    curve: capital + cumsum(r * risk_pct * capital) -- Assumption: this is a
    proxy, not a compounding position-sized equity curve.
    """
    d = df.copy()
    d[exit_col] = pd.to_datetime(d[exit_col])
    d = d.sort_values(exit_col, kind="mergesort")

    taken = int((d[size_mult_col] > 0).sum())
    skipped = int((d[size_mult_col] <= 0).sum())
    total_r = float(d[r_col].sum())

    pnl = d[r_col].to_numpy(dtype=float) * risk_pct * capital
    equity_curve = capital + np.cumsum(pnl)
    peak = np.maximum.accumulate(equity_curve) if len(equity_curve) else np.array([capital])
    with np.errstate(divide="ignore", invalid="ignore"):
        dd = np.where(peak > 0, (peak - equity_curve) / peak * 100.0, 0.0)
    max_dd_pct = float(np.max(dd)) if len(dd) else 0.0

    if len(d) >= 2:
        span_days = (d[exit_col].iloc[-1] - d[exit_col].iloc[0]).days
        final_equity = equity_curve[-1]
    else:
        span_days = 0
        final_equity = capital
    years = span_days / 365.25 if span_days > 0 else np.nan
    if years and years > 0 and final_equity > 0 and capital > 0:
        cagr_proxy = (final_equity / capital) ** (1.0 / years) - 1.0
    else:
        cagr_proxy = np.nan

    if len(d):
        monthly = pd.Series(pnl, index=d[exit_col].to_numpy()).resample("ME").sum()
        if len(monthly) > 1 and monthly.std(ddof=0) > 0:
            monthly_sharpe = float(monthly.mean() / monthly.std(ddof=0) * np.sqrt(12))
        else:
            monthly_sharpe = np.nan
    else:
        monthly_sharpe = np.nan

    return {
        "total_r": total_r,
        "cagr_proxy": float(cagr_proxy) if cagr_proxy == cagr_proxy else np.nan,
        "max_drawdown_pct": max_dd_pct,
        "monthly_sharpe": monthly_sharpe,
        "trades_taken": taken,
        "trades_skipped": skipped,
        "final_equity": float(equity_curve[-1]) if len(equity_curve) else capital,
    }
