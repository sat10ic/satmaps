"""Chronological long-only portfolio simulator with heat, sector, ADV and regime caps."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import data as D
from .sim import Position, Signal, entry_fill, resolve_stop, size_for_risk
from snipe_ledger import tier_costs


@dataclass
class PortfolioConfig:
    capital: float = 150000.0
    risk_pct: float = 1.0
    max_positions: int = 8
    heat_cap_pct: float = 8.0
    max_sector_pct: float = 100.0
    adv_cap_pct: float = 5.0
    pyramiding: tuple = ()
    regime_scaling: dict = field(default_factory=dict)


def _max_positions(cfg: PortfolioConfig, regime: str | None) -> int:
    if regime and regime in cfg.regime_scaling:
        v = cfg.regime_scaling[regime]
        if isinstance(v, dict):
            return int(v.get("max_positions", cfg.max_positions))
        if isinstance(v, (tuple, list)) and len(v) > 1:
            return int(v[1])
    return int(cfg.max_positions)


def _risk_mult(cfg: PortfolioConfig, regime: str | None) -> float:
    if regime and regime in cfg.regime_scaling:
        v = cfg.regime_scaling[regime]
        if isinstance(v, dict):
            return float(v.get("risk_mult", 1.0))
        if isinstance(v, (tuple, list)) and len(v) > 0:
            return float(v[0])
    return 1.0


def _sector_value(positions, equity: float, sector: str) -> float:
    return sum(p.shares * p.last_price for p in positions if (p.sig.sector or p.symbol) == sector)


def _open_heat(positions) -> float:
    return sum(max(0.0, p.shares * (p.last_price - p.current_stop)) for p in positions)


def _cash(positions, capital: float, realized: float) -> float:
    return capital + realized + sum(p.cash_in - p.entry_cash for p in positions)


def run_portfolio(md: D.MarketData, signals: list[Signal], cfg: PortfolioConfig | None = None,
                  regimes: dict[str, str] | None = None) -> dict:
    cfg = cfg or PortfolioConfig()
    regimes = regimes or {}
    by_session: dict[str, list[Signal]] = {}
    for s in signals:
        if s.session in md.day:
            by_session.setdefault(s.session, []).append(s)
    for v in by_session.values():
        v.sort(key=lambda x: (-float(x.score), x.symbol, x.session))
    sessions = sorted(by_session)
    pending: dict[int, list[Signal]] = {}
    for s in sessions:
        t = md.day[s]
        if t + 1 < len(md.dates):
            pending.setdefault(t + 1, []).extend(by_session[s])
    for v in pending.values():
        v.sort(key=lambda x: (-float(x.score), x.symbol, x.session))

    cash = float(cfg.capital)
    realized = 0.0
    positions: list[Position] = []
    trades: list[dict] = []
    curve: list[dict] = []

    def available_cash() -> float:
        return _cash(positions, cfg.capital, realized)

    for t, session in enumerate(md.dates):
        equity_open = cash + sum(p.shares * p.last_price for p in positions)
        for sig in pending.get(t, []):
            regime = sig.regime if hasattr(sig, "regime") else regimes.get(sig.session)
            if len(positions) >= _max_positions(cfg, regime):
                continue
            sig.entry.max_delay = 1
            fill = entry_fill(md, sig)
            if fill is None or fill["day"] != t:
                continue
            if not (np.isfinite(fill["price"]) and fill["price"] > 0):
                continue
            stop = resolve_stop(md, sig, fill["price"], fill.get("scale", 1.0), fill.get("signalScale"))
            if stop is None:
                continue
            ac = available_cash()
            if ac <= 0:
                continue
            mult = _risk_mult(cfg, regime) * sig.entry.risk_fraction
            shares = size_for_risk(equity_open, cfg.risk_pct, fill["price"], stop, ac,
                                   sig.adv_cr, cfg.adv_cap_pct, mult)
            cb, _ = tier_costs(sig.tier)
            shares = min(shares, int(math.floor(ac / (fill["price"] * (1.0 + cb))))) if ac > 0 else 0
            if shares <= 0:
                continue
            heat = _open_heat(positions) + shares * (fill["price"] - stop)
            cap_heat = equity_open * cfg.heat_cap_pct / 100.0
            if heat > cap_heat:
                room = cap_heat - _open_heat(positions)
                shares = int(math.floor(room / max(1e-9, fill["price"] - stop))) if room > 0 else 0
                if shares <= 0:
                    continue
            sector = sig.sector or sig.symbol
            sec_cap = equity_open * cfg.max_sector_pct / 100.0
            if _sector_value(positions, equity_open, sector) + shares * fill["price"] > sec_cap:
                continue
            pos = Position(md, sig, fill, stop)
            pos.open(shares)
            pos._pyramid_plan = tuple(cfg.pyramiding or ())
            positions.append(pos)

        def can_add(p: Position, qty: int, price: float, day: int) -> int:
            eq = cash + sum(x.shares * x.last_price for x in positions)
            ac = available_cash()
            cb, _ = tier_costs(p.sig.tier)
            if price * qty * (1.0 + cb) > ac:
                qty = int(math.floor(ac / (price * (1.0 + cb))))
            heat = _open_heat(positions) + qty * max(0.0, price - p.current_stop)
            room = eq * cfg.heat_cap_pct / 100.0 - _open_heat(positions)
            if heat > eq * cfg.heat_cap_pct / 100.0:
                qty = int(math.floor(room / max(1e-9, price - p.current_stop))) if room > 0 else 0
            sector = p.sig.sector or p.symbol
            sec_cap = eq * cfg.max_sector_pct / 100.0
            sec_now = _sector_value(positions, eq, sector)
            if sec_now + qty * price > sec_cap:
                qty = int(math.floor(max(0.0, sec_cap - sec_now) / price))
            return max(0, qty)

        for p in list(positions):
            p.advance(t, can_add=can_add)
            if p.done:
                res = p.result()
                res["entryRegime"] = getattr(p.sig, "regime", None) or regimes.get(p.sig.session)
                trades.append(res)
                realized += p.net_pnl
                positions.remove(p)

        cash = available_cash()
        invested = sum(p.shares * p.last_price for p in positions)
        equity = cash + invested
        heat = _open_heat(positions)
        curve.append({
            "session": session, "equity": float(equity), "cash": float(cash), "invested": float(invested),
            "openPositions": len(positions), "heatPct": float(100.0 * heat / equity) if equity > 0 else None,
            "exposurePct": float(100.0 * invested / equity) if equity > 0 else None,
        })

    for p in list(positions):
        b = md.bar(p.symbol, p.last_day)
        if b and np.isfinite(b["adj_close"]):
            p._sell(p.shares, float(b["adj_close"] * p.scale), p.last_day, "eod")
        elif p.shares > 0:
            p._sell(p.shares, p.last_price, p.last_day, "eod")
        if p.done:
            res = p.result()
            res["entryRegime"] = getattr(p.sig, "regime", None) or regimes.get(p.sig.session)
            trades.append(res)
            realized += p.net_pnl
    cash = available_cash()
    equity = cash
    if curve:
        curve[-1]["equity"] = float(equity)
        curve[-1]["cash"] = float(cash)
        curve[-1]["invested"] = 0.0
        curve[-1]["openPositions"] = 0
        curve[-1]["heatPct"] = 0.0
        curve[-1]["exposurePct"] = 0.0
    return {"curve": curve, "trades": trades, "metrics": metrics(curve, trades, cfg),
            "perYear": per_year(curve, trades), "perRegime": per_regime(trades),
            "config": cfg.__dict__.copy(), "finalEquity": float(equity)}


def _max_dd(curve: list[dict]) -> float:
    eq = np.array([c["equity"] for c in curve], dtype="float64")
    if not len(eq):
        return 0.0
    peak = np.maximum.accumulate(eq)
    return float(np.max(1.0 - eq / np.where(peak > 0, peak, np.nan))) if np.any(peak > 0) else 0.0


def _cagr(curve: list[dict]) -> float | None:
    if len(curve) < 2 or curve[0]["equity"] <= 0 or curve[-1]["equity"] <= 0:
        return None
    n = len(curve) - 1
    return float((curve[-1]["equity"] / curve[0]["equity"]) ** (252.0 / n) - 1.0)


def _top_share(trades: list[dict], positive_only: bool = False) -> float | None:
    vals = [float(t["netPnl"]) for t in trades if t.get("netPnl") is not None]
    if not vals:
        return None
    vals.sort(reverse=True)
    k = max(1, int(math.ceil(len(vals) * 0.05)))
    top = sum(vals[:k])
    if positive_only:
        denom = sum(v for v in vals if v > 0)
    else:
        denom = sum(vals)
    return float(top / denom) if denom > 0 else None


def _streak(trades: list[dict]) -> int:
    ordered = sorted(trades, key=lambda t: (str(t.get("exitDate") or ""), t.get("symbol") or ""))
    best = cur = 0
    for t in ordered:
        r = t.get("rMultiple")
        if r is not None and r < 0:
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    return best


def _trade_stats(trades: list[dict]) -> dict:
    rs = [float(t["rMultiple"]) for t in trades if t.get("rMultiple") is not None]
    wins = [r for r in rs if r > 0]
    losses = [r for r in rs if r < 0]
    pnl = [float(t["netPnl"]) for t in trades if t.get("netPnl") is not None]
    return {
        "trades": len(rs), "winRate": (len(wins) / len(rs)) if rs else None,
        "payoffRatio": (np.mean(wins) / abs(np.mean(losses))) if wins and losses else None,
        "expectancyR": float(np.mean(rs)) if rs else None,
        "medianR": float(np.median(rs)) if rs else None,
        "top5Share": _top_share(trades), "top5SharePositive": _top_share(trades, True),
        "longestLosingStreak": _streak(trades),
        "netPnl": float(sum(pnl)) if pnl else 0.0,
        "grossProfit": float(sum(v for v in pnl if v > 0)) if pnl else 0.0,
    }


def metrics(curve: list[dict], trades: list[dict], cfg: PortfolioConfig | None = None) -> dict:
    eq = np.array([c["equity"] for c in curve], dtype="float64")
    rets = eq[1:] / eq[:-1] - 1.0 if len(eq) > 1 else np.array([])
    rets = rets[np.isfinite(rets)]
    m = _trade_stats(trades)
    m.update({
        "startEquity": float(eq[0]) if len(eq) else None, "endEquity": float(eq[-1]) if len(eq) else None,
        "cagr": _cagr(curve), "maxDrawdown": _max_dd(curve),
        "mar": (_cagr(curve) / _max_dd(curve)) if _cagr(curve) is not None and _max_dd(curve) > 0 else None,
        "sharpe": float(np.mean(rets) / np.std(rets, ddof=1) * math.sqrt(252)) if len(rets) > 2 and np.std(rets, ddof=1) > 0 else None,
        "sortino": float(np.mean(rets) / np.std(rets[rets < 0], ddof=1) * math.sqrt(252)) if len(rets[rets < 0]) > 2 and np.std(rets[rets < 0], ddof=1) > 0 else None,
        "avgExposurePct": float(np.mean([c["exposurePct"] for c in curve if c.get("exposurePct") is not None])) if curve else None,
        "sessions": len(curve), "finalEquity": float(eq[-1]) if len(eq) else None,
    })
    return m


def per_year(curve: list[dict], trades: list[dict]) -> dict:
    out = {}
    for y in sorted({str(c["session"])[:4] for c in curve}):
        c = [x for x in curve if str(x["session"])[:4] == y]
        t = [x for x in trades if str(x.get("exitDate") or "")[:4] == y]
        m = metrics(c, t)
        out[y] = {"cagr": m["cagr"], "maxDrawdown": m["maxDrawdown"], "trades": m["trades"],
                  "winRate": m["winRate"], "expectancyR": m["expectancyR"], "top5Share": m["top5Share"],
                  "top5SharePositive": m["top5SharePositive"], "endEquity": m["endEquity"],
                  "netPnl": m["netPnl"], "grossProfit": m["grossProfit"],
                  "startEquity": float(c[0]["equity"]) if c else None}
    return out


def per_regime(trades: list[dict]) -> dict:
    out = {}
    for reg in sorted({str(t.get("entryRegime") or "UNKNOWN") for t in trades}):
        sub = [t for t in trades if str(t.get("entryRegime") or "UNKNOWN") == reg]
        out[reg] = _trade_stats(sub)
    return out
