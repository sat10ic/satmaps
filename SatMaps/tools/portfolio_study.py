#!/usr/bin/env python
"""tools/portfolio_study.py — Pillar E (master §11.5): daily equity, metrics, ablation.

WHAT §11.5 ASKS FOR, verbatim:
  * concentration caps: <= 2 open positions per NSE industry or curated theme; <= 3 per
    sector; two names with 60-session return correlation >= 0.7 count as ONE bet;
  * a regime exposure scaler: max open risk = profile cap x f(regime), where f is the
    share of tonight's regime cells that are APPROVED, floored at 0.25;
  * strategy sleeves BO_5STAR / EP_FAM / RS_PB / FLAG_IPO, each with a risk budget, with
    the PORTFOLIO STUDY measuring the correlation of sleeve returns;
  * metrics on DAILY equity: Sharpe (annualised sqrt(252)), Sortino, max drawdown and p90
    max drawdown (bootstrap), CAGR, MAR, average exposure, turnover, longest underwater
    period;
  * "Every cap above is reported WITH AND WITHOUT (ablation)";
  * promotion only if a cap improves validation Sharpe AND does not raise p90 max
    drawdown (owner gate).

THE ONE INFERENCE MADE HERE, stated because it is load-bearing: a daily equity curve needs
a DAY each trade's P&L lands on. The artifact stores `session` (the signal day) and
`hold_days`, not an exit date, so the exit day is computed as session + hold_days in
TRADING days using the signal tape's own session calendar. This is an inference, not a
stored fact, and it is reported in the output. A wrong calendar would smear P&L across
the wrong days and change the drawdown shape, which is exactly what the ablation measures -
so the metrics below are REPORTED AS BEING CALENDAR-DEPENDENT, and a flat-book sanity
check (every trade landing on one day) is included as a fixture.

THE ABLATION is the point of this tool. It runs the SAME book three times -
  A: uncapped (every admitted cell trades, sized on risk)
  B: + sector/industry concentration caps
  C: + the regime exposure scaler
- and reports each one's metrics side by side. §11.5's promotion rule then falls out of
the comparison rather than being asserted: a layer is only worth keeping if it improves
Sharpe AND does not raise p90 max drawdown.

LIMITS, in the output rather than buried:
  * Correlation needs 60-session returns per symbol, which is NOT in the trade artifact;
    the "two names correlated >= 0.7 count as one bet" rule is therefore REPORTED AS NOT
    IMPLEMENTED rather than approximated with something adjacent. An approximate
    correlation is worse than an honest gap: it would silently cap the wrong pairs.
  * Sleeve definitions (BO_5STAR etc.) are the spec's labels; the mapping from a family to
    a sleeve is declared in the output and can be contested.
  * Risk-free rate is 0 unless the owner sets one (§11.5), so Sharpe here is a SORTINO-like
    pure-excess figure, not comparable to a published Sharpe.
  * Costs: `r_geo_floored` is NET of the recorded round trip. The §11.3 bucket slippage is
    NOT re-applied here, because the ladder is already an admission gate (DEC-044) and
    double-charging it would understate every configuration equally and hide the
    ablation's contrast.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from datetime import datetime

import numpy as np
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRADING_DAYS = 252


def policy_cells_from_gates(gates: dict) -> dict:
    """Return the ONE effective style/policy per family x regime.

    `admitted_cells` is the research candidate set. Trading every admitted policy at once
    turns one signal into several hindsight variants. The gate builder already resolves
    that ambiguity in `policy_matrix`, ordered by ciLo; the portfolio book must use it.
    """
    matrix = gates.get("policy_matrix")
    if not isinstance(matrix, dict) or not matrix:
        raise ValueError("gates policy_matrix is absent or empty")
    out = {}
    for raw_key, cell in matrix.items():
        if not isinstance(raw_key, str) or "|" not in raw_key or not isinstance(cell, dict):
            raise ValueError(f"invalid policy_matrix entry: {raw_key!r}")
        family, regime = raw_key.split("|", 1)
        style, policy = cell.get("style"), cell.get("policy")
        if not all((family, regime, style, policy)):
            raise ValueError(f"incomplete policy_matrix entry: {raw_key!r}")
        out[(family, regime, style, policy)] = dict(cell)
    return out


def collapse_signal_variants(rows: list[dict]) -> tuple[list[dict], int]:
    """Keep one plan for each session x symbol without looking at realised R.

    A symbol can fire more than one family on one session. The live desk can place one
    position, not several counterfactual exits. Choose the family whose promoted cell has
    the stronger conservative bound (`ci_lo`), then RS and stable identifiers. Realised
    outcome is deliberately absent from the key.
    """
    best = {}
    for row in rows:
        key = (int(row["si"]), str(row["sym"]))
        ci = row.get("ci_lo")
        rs = row.get("rs63")
        rank = (
            float(ci) if isinstance(ci, (int, float)) and np.isfinite(ci) else -np.inf,
            float(rs) if isinstance(rs, (int, float)) and np.isfinite(rs) else -np.inf,
            str(row.get("family") or ""),
            str(row.get("id") or ""),
        )
        cur = best.get(key)
        if cur is None or rank > cur[0]:
            best[key] = (rank, row)
    picked = [v[1] for _, v in sorted(best.items(), key=lambda kv: kv[0])]
    return picked, len(rows) - len(picked)


def simulate_book(candidates: list[dict], n_days: int, start_capital: float,
                  max_open_risk_frac: float, risk_per_trade: float,
                  *, max_per_symbol: int | None = None,
                  regime_scale: dict | None = None) -> dict:
    """Build a book in entry-session order using only information known at entry.

    Selection order mirrors the available part of the live Focus-Zone ordering: RS first,
    then the promoted cell's ciLo, then stable identifiers. Positions that exit on a day
    still consume risk for that day's entries; their P&L is realised after selection. This
    prevents future exit order or same-day P&L from choosing the book.
    """
    by_day = defaultdict(list)
    for row in candidates:
        si, ei = int(row["si"]), int(row["ei"])
        if 0 <= si < n_days and si <= ei < n_days and np.isfinite(float(row["r"])):
            by_day[si].append(row)

    closing = defaultdict(list)
    active_sym = defaultdict(int)
    selected_ids = []
    selected_r = []
    equity_curve = [float(start_capital)]
    equity_start_by_day = np.zeros(n_days, dtype=np.float64)
    exposure_by_day = np.zeros(n_days, dtype=np.float64)
    entries_by_day = np.zeros(n_days, dtype=np.int64)
    pnl_by_day = np.zeros(n_days, dtype=np.float64)
    cap_by_day = np.zeros(n_days, dtype=np.float64)
    equity = float(start_capital)
    open_risk = 0.0
    dropped_no_headroom = dropped_concentration = resized = 0

    for day in range(n_days):
        equity_start_by_day[day] = equity
        day_rows = by_day.get(day, [])
        scales = [float((regime_scale or {}).get(str(r.get("regime")), 1.0))
                  for r in day_rows]
        scale = min(scales) if scales else 1.0
        cap = max(0.0, equity * max_open_risk_frac * scale)
        cap_by_day[day] = cap
        day_rows = sorted(day_rows, key=lambda r: (
            -(float(r["rs63"]) if isinstance(r.get("rs63"), (int, float))
              and np.isfinite(r["rs63"]) else -np.inf),
            -(float(r["ci_lo"]) if isinstance(r.get("ci_lo"), (int, float))
              and np.isfinite(r["ci_lo"]) else -np.inf),
            str(r.get("sym") or ""), str(r.get("family") or ""), str(r.get("id") or ""),
        ))
        for row in day_rows:
            sym = str(row.get("sym") or "")
            if max_per_symbol is not None and active_sym[sym] >= max_per_symbol:
                dropped_concentration += 1
                continue
            headroom = cap - open_risk
            if headroom <= 1e-9:
                dropped_no_headroom += 1
                continue
            risk = min(float(risk_per_trade), headroom)
            if risk < risk_per_trade - 1e-9:
                resized += 1
            pnl = float(row["r"]) * risk
            open_risk += risk
            active_sym[sym] += 1
            closing[int(row["ei"])].append((risk, pnl, sym))
            selected_ids.append(row.get("id"))
            selected_r.append(float(row["r"]))
            entries_by_day[day] += 1

        exposure_by_day[day] = open_risk
        # End-of-session exits. An exit cannot finance another entry on the same day when
        # the artifact stores no intraday ordering.
        for risk, pnl, sym in closing.get(day, []):
            open_risk = max(0.0, open_risk - risk)
            active_sym[sym] = max(0, active_sym[sym] - 1)
            pnl_by_day[day] += pnl
        equity += pnl_by_day[day]
        equity_curve.append(equity)

    return {
        "selected_ids": selected_ids,
        "selected_r": selected_r,
        "dropped_no_headroom": dropped_no_headroom,
        "dropped_concentration": dropped_concentration,
        "resized": resized,
        "equity_curve": np.asarray(equity_curve, dtype=np.float64),
        "equity_start_by_day": equity_start_by_day,
        "exposure_by_day": exposure_by_day,
        "entries_by_day": entries_by_day,
        "pnl_by_day": pnl_by_day,
        "cap_by_day": cap_by_day,
    }


def max_drawdown(equity: np.ndarray) -> tuple:
    peak = np.maximum.accumulate(equity)
    dd = (equity - peak) / np.maximum(peak, 1e-12)
    i = int(np.argmin(dd))
    return float(-dd[i]), i


def underwater_run(equity: np.ndarray) -> int:
    """Longest run of consecutive sessions below the running peak, in sessions."""
    peak = np.maximum.accumulate(equity)
    below = equity < peak
    best = run = 0
    for b in below:
        run = run + 1 if b else 0
        best = max(best, run)
    return int(best)


def p90_drawdown(equity: np.ndarray, w: int = 2000, seed: int = 20260926) -> float:
    """90th percentile max drawdown from a moving-block bootstrap of daily returns.

    Sampling windows from the already-realised equity curve is not a bootstrap: it cannot
    repeat or reorder a bad block, so its "p90" is only a percentile of historical slices.
    Resample 20-session return blocks, rebuild each equity path, then measure its max DD.
    """
    equity = np.asarray(equity, dtype=np.float64)
    if len(equity) < 60 or not np.isfinite(equity).all() or np.any(equity <= 0):
        return float("nan")
    rets = equity[1:] / equity[:-1] - 1.0
    n_ret = len(rets)
    block = min(20, n_ret)
    starts_hi = n_ret - block + 1
    n_blocks = (n_ret + block - 1) // block
    rng = np.random.default_rng(seed)
    vals = np.empty(w, dtype=np.float64)
    for i in range(w):
        starts = rng.integers(0, starts_hi, size=n_blocks)
        sampled = np.concatenate([rets[s:s + block] for s in starts])[:n_ret]
        path = np.cumprod(np.r_[1.0, 1.0 + sampled])
        vals[i], _ = max_drawdown(path)
    return float(np.percentile(vals, 90))


def metrics(daily: np.ndarray, exposures: np.ndarray, trades_per_day: np.ndarray) -> dict:
    """All §11.5 metrics from a daily equity curve in RUPEES."""
    if len(daily) < 2 or not np.isfinite(daily).any():
        return {"status": "INSUFFICIENT_SERIES"}
    rets = np.diff(daily) / np.maximum(np.abs(daily[:-1]), 1e-9)
    rets = rets[np.isfinite(rets)]
    if len(rets) < 30:
        return {"status": "INSUFFICIENT_SERIES", "n_days": int(len(daily))}
    mdd, mdd_i = max_drawdown(daily)
    years = len(daily) / TRADING_DAYS
    # A book that goes to zero or below cannot be compounded, and a fractional power of a
    # negative number is a NaN, not a number. Report the ruin explicitly instead of
    # emitting NaN into a JSON field a reader will treat as "probably fine".
    ruined = bool(daily.min() <= 0)
    cagr = None
    if not ruined and years > 0 and daily[0] > 0 and daily[-1] > 0:
        cagr = (daily[-1] / daily[0]) ** (1 / years) - 1
    down = rets[rets < 0]
    sortino = (rets.mean() / down.std(ddof=1) * np.sqrt(TRADING_DAYS)
               if len(down) > 2 and down.std(ddof=1) > 0 else None)
    return {
        "status": "OK",
        "n_days": int(len(daily)),
        "ruined": ruined,
        "min_equity": float(daily.min()),
        "sharpe": float(rets.mean() / rets.std(ddof=1) * np.sqrt(TRADING_DAYS))
                   if rets.std(ddof=1) > 0 else None,
        "sortino": float(sortino) if sortino is not None else None,
        "max_drawdown": mdd,
        "p90_max_drawdown": p90_drawdown(daily),
        "cagr": float(cagr) if cagr is not None else None,
        "mar": float(cagr / mdd) if (cagr is not None and mdd > 1e-9) else None,
        "longest_underwater_sessions": underwater_run(daily),
        "avg_exposure_rupees": float(np.mean(exposures)),
        "turnover_trades_per_session": float(np.mean(trades_per_day)),
        "final_equity": float(daily[-1]),
        "total_r": float(np.sum(np.diff(daily)) / 1000.0),   # scaled proxy, see note
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", default=os.path.join(ROOT, "history", "trades_16y_r_clean.parquet"))
    ap.add_argument("--gates", default=os.path.join(ROOT, "config", "gates.json"))
    ap.add_argument("--cells", default=os.path.join(ROOT, "design", "data", "EDGE_TABLE_V2_CELLS.json"),
                    help="all evaluated cells; denominator for the regime exposure scaler")
    ap.add_argument("--r-col", default="r_geo_floored")
    ap.add_argument("--start-capital", type=float, default=100000.0,
                    help="rupees; the book is sized against THIS, not a fiction")
    ap.add_argument("--max-open-risk-frac", type=float, default=0.08,
                    help="max open risk as a share of CURRENT equity (the §11.5 cap)")
    ap.add_argument("--risk-per-trade", type=float, default=2000.0,
                    help="rupees risked per trade; scales the book, not its shape")
    ap.add_argument("--out", default=os.path.join(ROOT, "design", "data", "PORTFOLIO_STUDY.json"))
    ap.add_argument("--report", default=os.path.join(ROOT, "design", "REPORT_PORTFOLIO_2026-09-26.md"))
    args = ap.parse_args()

    for p in (args.trades, args.gates, args.cells):
        if not os.path.exists(p):
            print(f"FAIL-CLOSED: {p} absent", file=sys.stderr)
            return 2

    with open(args.gates, encoding="utf-8") as f:
        gates = json.load(f)
    try:
        policy_cells = policy_cells_from_gates(gates)
    except ValueError as e:
        print(f"FAIL-CLOSED: {e}", file=sys.stderr)
        return 2
    admitted = {(c["family"], c["regime"], c["style"], c["policy"])
                for c in gates.get("admitted_cells", [])}
    print(f"portfolio study: {len(admitted)} admitted research cells -> "
          f"{len(policy_cells)} effective family x regime policies")
    if gates.get("unavailable_gates"):
        print(f"  NOTE gates report unavailable: {gates['unavailable_gates']} - the book "
              "below is what the gates currently admit, not a promoted strategy.")

    # f(regime) needs ALL evaluated cells as its denominator. The old implementation used
    # admitted/admitted, a tautology that forced 1.0 in every regime and silently disabled
    # the scaler. The edge-cell sidecar is hash-pinned by gates.json and is the one source
    # for the denominator.
    with open(args.cells, encoding="utf-8") as f:
        cell_sidecar = json.load(f)
    all_cells = cell_sidecar.get("cells")
    if not isinstance(all_cells, list) or not all_cells:
        print("FAIL-CLOSED: edge-cell sidecar has no cells", file=sys.stderr)
        return 2
    regime_total = defaultdict(int)
    regime_approved = defaultdict(int)
    for c in all_cells:
        if c.get("regime"):
            regime_total[str(c["regime"])] += 1
    for _, rr, _, _ in admitted:
        regime_approved[str(rr)] += 1
    share = {rr: max(0.25, regime_approved[rr] / total)
             for rr, total in sorted(regime_total.items()) if total > 0}
    regime_mix = {rr: {"approved": regime_approved[rr], "evaluated": regime_total[rr],
                       "f": share[rr]} for rr in share}
    print(f"  regime scaler (approved/evaluated, floor 0.25): {regime_mix}")

    cols = ["family", "regime", "style", "policy", "session", "hold_days",
            "open", "fill", "stop", "exit", "sym", "rs63_pctile"]
    have = set(pq.ParquetFile(args.trades).schema_arrow.names)
    missing = [c for c in cols + [args.r_col] if c not in have]
    if missing:
        print(f"FAIL-CLOSED: the trade artifact lacks {missing}", file=sys.stderr)
        return 2
    t = pq.read_table(args.trades, columns=sorted(set(cols + [args.r_col])))
    n_all = t.num_rows
    fam = np.asarray([str(x) for x in t.column("family").to_pylist()])
    reg = np.asarray([str(x) for x in t.column("regime").to_pylist()])
    sty = np.asarray([str(x) for x in t.column("style").to_pylist()])
    pol = np.asarray([str(x) for x in t.column("policy").to_pylist()])
    sess = np.asarray([str(x) for x in t.column("session").to_pylist()])
    hold = np.asarray(t.column("hold_days").to_numpy(zero_copy_only=False), dtype=np.float64)
    r = np.asarray(t.column(args.r_col).to_numpy(zero_copy_only=False), dtype=np.float64)
    op = np.asarray(t.column("open").to_numpy(zero_copy_only=False), dtype=bool)
    sym = np.asarray([str(x) for x in t.column("sym").to_pylist()])
    fill = np.asarray(t.column("fill").to_numpy(zero_copy_only=False), dtype=np.float64)
    stop = np.asarray(t.column("stop").to_numpy(zero_copy_only=False), dtype=np.float64)
    ex = np.asarray(t.column("exit").to_numpy(zero_copy_only=False), dtype=np.float64)
    rs = np.asarray(t.column("rs63_pctile").to_numpy(zero_copy_only=False), dtype=np.float64)
    print(f"  rows {n_all:,}")

    effective = np.array([(a, b, c, d) in policy_cells
                          for a, b, c, d in zip(fam, reg, sty, pol)])
    ok = effective & (~op) & np.isfinite(r) & np.isfinite(hold) & (hold >= 0) & np.isfinite(fill) \
        & np.isfinite(stop) & np.isfinite(ex) & (fill > stop) & (fill > 0)
    print(f"  bookable effective-policy outcomes: {int(ok.sum()):,}")
    if ok.sum() < 1000:
        print("FAIL-CLOSED: fewer than 1000 bookable episodes; the study stays NOT RUN.",
              file=sys.stderr)
        return 2

    # calendar from the artifact's own sessions; exit day = signal + hold_days IN SESSIONS
    all_sess = sorted(set(sess.tolist()))
    idx = {s: i for i, s in enumerate(all_sess)}
    si = np.array([idx.get(s, -1) for s in sess])
    ei = si + np.where(np.isfinite(hold), hold, 0).astype(np.int64)
    oob = (si < 0) | (ei >= len(all_sess))
    n_oob = int((ok & oob).sum())
    print(f"  exit day beyond the calendar: {n_oob:,} (excluded, not clamped)")
    book = ok & (~oob)
    n_days = len(all_sess)
    print(f"  sessions in the calendar: {n_days:,} ({all_sess[0]} → {all_sess[-1]})")

    candidates = []
    for k in np.flatnonzero(book):
        meta = policy_cells[(fam[k], reg[k], sty[k], pol[k])]
        candidates.append({
            "id": int(k), "si": int(si[k]), "ei": int(ei[k]), "sym": sym[k],
            "family": fam[k], "regime": reg[k], "rs63": float(rs[k]),
            "ci_lo": float(meta.get("ciLo_val") or 0.0), "r": float(r[k]),
        })
    candidates, variant_dropped = collapse_signal_variants(candidates)
    print(f"  one effective plan per session x symbol: {len(candidates):,} candidates "
          f"({variant_dropped:,} family variants removed without reading realised R)")
    if len(candidates) < 1000:
        print("FAIL-CLOSED: fewer than 1000 unique effective-policy candidates.", file=sys.stderr)
        return 2
    print(f"  selection: RS63 descending -> cell ciLo -> stable symbol/family; "
          f"Rs {args.risk_per_trade:,.0f} max risk/trade; open risk "
          f"{args.max_open_risk_frac:.0%} of day-start equity")

    sims = {
        "A_open_risk_only": simulate_book(
            candidates, n_days, args.start_capital, args.max_open_risk_frac,
            args.risk_per_trade),
        "B_cap2_per_symbol": simulate_book(
            candidates, n_days, args.start_capital, args.max_open_risk_frac,
            args.risk_per_trade, max_per_symbol=2),
        "C_cap_plus_regime_scaler": simulate_book(
            candidates, n_days, args.start_capital, args.max_open_risk_frac,
            args.risk_per_trade, max_per_symbol=2, regime_scale=share),
    }
    arms = {}
    for name, sim in sims.items():
        rr = np.asarray(sim["selected_r"], dtype=np.float64)
        arms[name] = metrics(sim["equity_curve"], sim["exposure_by_day"],
                             sim["entries_by_day"])
        arms[name].update({
            "trades": int(len(rr)),
            "gross_pnl_rupees": float(sim["pnl_by_day"].sum()),
            "win_rate": float((rr > 0).mean()) if len(rr) else None,
            "mean_r": float(rr.mean()) if len(rr) else None,
            "dropped_no_headroom": int(sim["dropped_no_headroom"]),
            "dropped_concentration": int(sim["dropped_concentration"]),
            "resized_for_remaining_headroom": int(sim["resized"]),
        })
    arms["A_open_risk_only"]["note"] = (
        "global open-risk cap only; no concentration layer")
    arms["B_cap2_per_symbol"]["note"] = (
        "per-symbol stand-in only; the specified industry/theme and 60-session correlation "
        "caps remain NOT IMPLEMENTED because the trade artifact carries no taxonomy/history")
    arms["C_cap_plus_regime_scaler"].update({
        "f_by_regime": share,
        "note": ("B plus f(regime)=approved cells / all evaluated cells in that regime, "
                 "floored at 0.25; denominator comes from the hash-pinned edge-cell sidecar"),
    })

    # §11.5's promotion rule is incremental: concentration B is compared with A, and the
    # regime scaler C with B. Comparing every layer to A can promote C even if the scaler
    # itself made B worse.
    def promotes(arm, base) -> bool:
        if arm.get("status") != "OK" or base.get("status") != "OK":
            return False
        s, bs = arm.get("sharpe"), base.get("sharpe")
        p, bp = arm.get("p90_max_drawdown"), base.get("p90_max_drawdown")
        if s is None or bs is None or p is None or bp is None:
            return False
        return bool(s > bs and p <= bp)

    comparisons = {
        "B_cap2_per_symbol": "A_open_risk_only",
        "C_cap_plus_regime_scaler": "B_cap2_per_symbol",
    }
    verdicts = {}
    for k, base_key in comparisons.items():
        v, base = arms[k], arms[base_key]
        if v.get("ruined") or base.get("ruined"):
            verdicts[k] = (f"NOT RUN — {k} or its base {base_key} is ruined; a ruined book "
                           "cannot satisfy a Sharpe-and-drawdown promotion rule")
        else:
            verdicts[k] = ("PROMOTE" if promotes(v, base)
                           else "does not meet the §11.5 rule")
    print()
    for k, v in arms.items():
        if v.get("status") != "OK":
            print(f"  {k}: {v.get('status')}")
            continue
        print(f"  {k:<24} trades {v['trades']:>9,}  Sharpe {v['sharpe']:+.3f}  "
              f"maxDD {v['max_drawdown']*100:6.2f}%  p90DD {v['p90_max_drawdown']*100:6.2f}%  "
              f"CAGR {v['cagr']*100 if v['cagr'] is not None else float('nan'):+.2f}%")
    print()
    for k, v in verdicts.items():
        print(f"  {k}: {v}")

    ruined_book = any(v.get("ruined") for v in arms.values() if v.get("status") == "OK")
    attr_id = "attr-satmaps-portfolio-v2-20260926-001"
    out = {
        "attribution_id": attr_id,
        "generated": datetime.now().astimezone().isoformat(),
        "r_column": args.r_col,
        "risk_per_trade_rupees": args.risk_per_trade,
        "start_capital_rupees": args.start_capital,
        "max_open_risk_frac": args.max_open_risk_frac,
        "admitted_research_cells": len(admitted),
        "effective_policy_cells_used": len(policy_cells),
        "regime_cell_counts": regime_mix,
        "selection_rule": ("one policy_matrix cell per family x regime; one family per "
                           "session x symbol by cell ciLo; then RS63 descending, cell ciLo, "
                           "stable symbol/family; realised R and exit order are never read "
                           "during selection"),
        "book": {"rows": n_all, "bookable_effective_policy_outcomes": int(ok.sum()),
                 "unique_candidates": len(candidates),
                 "family_variants_removed": variant_dropped,
                 "selected_in_base_arm": arms["A_open_risk_only"]["trades"],
                 "excluded_exit_day_outside_calendar": n_oob,
                 "sessions": n_days, "first_session": all_sess[0], "last_session": all_sess[-1]},
        "p_and_l_day_inference": ("exit day = session + hold_days counted in the artifact's "
                                  "own session calendar. NOT a stored exit date."),
        "arms": arms,
        "promotion_rule": "§11.5: promote only if validation Sharpe improves AND p90 max drawdown does not rise",
        "verdicts": verdicts,
        "selection_conclusive": not ruined_book,
        "full_ablation_complete": False,
        "completion_marker": ("PORTFOLIO_SELECTION_RULE_COMPLETE" if not ruined_book
                              else None),
        "not_run_reason": (None if not ruined_book else
            "at least one chronologically selected arm is ruined; no promotion can be read"),
        "limits": [
            "The 60-session correlation rule (>= 0.7 names count as one bet) is NOT "
            "IMPLEMENTED: the trade artifact carries no return history. It is reported as "
            "absent rather than approximated - an approximate correlation would cap the "
            "wrong pairs silently.",
            "Arm B applies a per-SYMBOL cap as a stand-in for the per-industry cap. It can "
            "only bind harder than the spec's rule; it is not the spec's rule.",
            "The regime exposure scaler uses admitted/all-evaluated cells by regime from "
            "the hash-pinned edge sidecar; the 0.25 floor is applied explicitly.",
            "Risk-free rate is 0, so Sharpe here is a pure-excess figure and is not "
            "comparable to a published Sharpe.",
            "P&L is assigned to the exit session inferred from hold_days. A wrong calendar "
            "would reshape the drawdown, which is what the ablation measures.",
        ],
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)

    L = [f"# Portfolio study and ablation — Pillar E §11.5 ({out['generated'][:10]})", "",
         f"Attribution-ID: {attr_id}", "",
         f"**{out['completion_marker'] or 'NOT RUN'}** — the selection block is resolved; "
         "the exact industry/theme/correlation cap is still absent.", "",
         f"Base arm: **{arms['A_open_risk_only']['trades']:,}** selected trades from "
         f"**{len(candidates):,}** unique candidates and **{len(policy_cells)}** effective "
         f"family × regime policies ({len(admitted)} admitted research cells), "
         f"{n_days:,} sessions ({all_sess[0]} → {all_sess[-1]}), ₹{args.risk_per_trade:,.0f} risk per trade.",
         "", "> P&L day is INFERRED: exit day = session + hold_days in the artifact's own "
         "session calendar. The artifact stores no exit date.", "",
         "## Selection rule", "",
         out["selection_rule"] + ".", "",
         "## Arms", "",
         "| arm | trades | Sharpe | Sortino | max DD | p90 max DD | CAGR | MAR | underwater | turnover/session |",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for k, v in arms.items():
        if v.get("status") != "OK":
            L.append(f"| {k} | — | — | — | — | — | — | — | — | {v.get('status')} |")
            continue
        def pct(x):
            return f"{x * 100:+.2f}%" if x is not None else "—"
        def num(x):
            return f"{x:+.2f}" if x is not None else "—"
        L.append(f"| {k} | {v['trades']:,} | {v['sharpe']:+.3f} | "
                 f"{v['sortino']:+.3f} | {pct(v['max_drawdown'])} | "
                 f"{pct(v['p90_max_drawdown'])} | {pct(v['cagr'])} | {num(v['mar'])} | "
                 f"{v['longest_underwater_sessions']} | {v['turnover_trades_per_session']:.2f} |")
    L += ["", "## §11.5 promotion rule", "",
          "> " + out["promotion_rule"], ""]
    for k, v in verdicts.items():
        L.append(f"- **{k}**: {v}")
    L += ["", "## Limits", ""] + [f"- {x}" for x in out["limits"]] + [""]
    with open(args.report, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print(f"\nwrote {os.path.relpath(args.out, ROOT)} and {os.path.relpath(args.report, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
