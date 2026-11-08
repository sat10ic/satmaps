"""Trade simulator: fillable entries, structure/ADR/percent stops, EMA/percent/partial exits and tier costs."""
from __future__ import annotations

import math
import json
import os
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np

from . import data as D
from snipe_ledger import tier_costs

EPS = 1e-9


@lru_cache(maxsize=1)
def _price_band_limits():
    """Exact-session exchange limits only; never apply today's bands to history."""
    path = os.path.join(D.SAT, "design", "data", "feeds", "price_bands.jsonl")
    limits = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                row = json.loads(line)
                day = row.get("trade_date")
                known = row.get("as_of")
                if day and known and str(known)[:10] <= str(day)[:10]:
                    limits[(row.get("symbol"), str(day)[:10])] = row
    return limits


def entry_locked(md, sig, day):
    b = md.bar(sig.symbol, day)
    if not b:
        return False
    if b["high"] == b["low"] or D.is_locked(md, sig.symbol, day, sig.band_pct):
        return True
    limits = _price_band_limits().get((sig.symbol, md.dates[day]), {})
    for key in ("lower_limit", "upper_limit"):
        limit = limits.get(key)
        if limit is not None and np.isfinite(float(limit)):
            if math.isclose(b["close"], float(limit), rel_tol=1e-6, abs_tol=0.005):
                return True
    return False


@dataclass
class EntryPlan:
    kind: str = "next_open"
    trigger: float | None = None
    allow_signal_close: bool = False
    max_delay: int = 10
    risk_fraction: float = 1.0
    two_tranche_ipo: bool = False


@dataclass
class StopPlan:
    kind: str = "structure"
    lookback: int = 5
    k: float = 2.0
    pct: float = 5.0
    level: float | None = None
    max_adr: float | None = 2.0
    min_adr: float | None = None
    buffer_mult: float = 1.0


@dataclass
class ExitPlan:
    rule: str | None = None
    ema_trail: int | None = 21
    trail_from_high_pct: float | None = None
    partial: tuple[float, float] | None = None
    partials: tuple[tuple[float, float], ...] = ()
    stretch_exit: tuple[float, float] | None = None
    kalman_trail: bool = False
    max_hold: int | None = None
    breakeven_after_r: float | None = None
    raise_stop_on_pyramid: bool = True


R3C_EXIT_RULES = (
    "CHOP_HARVEST_1R_BE", "PRYZBY_LUK_R55", "PRYZBY_LUK_R81",
    "MANAS_DUAL_TRAIL_20_10_5", "SAKATA_CHHIRAG_DERISK_4R",
)
SAKATA_LADDER_RULES = tuple(f"SAKATA_LADDER_{m}R" for m in (1, 2, 3))


@dataclass
class Signal:
    symbol: str
    session: str
    tier: str = "lt10cr"
    adr_pct: float | None = None
    entry: EntryPlan = field(default_factory=EntryPlan)
    stop: StopPlan = field(default_factory=StopPlan)
    exit: ExitPlan = field(default_factory=ExitPlan)
    band_pct: float | None = None
    score: float = 0.0
    sector: str | None = None
    adv_cr: float | None = None
    regime: str | None = None


def bar_scale(md: D.MarketData, sym: str, day: int | None) -> float:
    """Raw/adjusted price ratio on one bar; the one scale that prices a trade."""
    if day is None:
        return 1.0
    b = md.bar(sym, int(day))
    if not b or not (np.isfinite(b["close"]) and np.isfinite(b["adj_close"])) or b["adj_close"] <= 0:
        return 1.0
    return float(b["close"] / b["adj_close"])


def signal_scale(md: D.MarketData, sig: Signal) -> float:
    return bar_scale(md, sig.symbol, md.day.get(sig.session))


def resolve_stop(md: D.MarketData, sig: Signal, fill: float, scale: float = 1.0,
                 signal_scale_value: float | None = None) -> float | None:
    p = sig.stop
    sig_scale = float(signal_scale_value) if signal_scale_value is not None else signal_scale(md, sig)
    rel = (float(scale) / sig_scale) if sig_scale > 0 else 1.0
    if p.kind == "fixed":
        stop = p.level * rel if p.level is not None else None
    elif p.kind == "adr":
        if sig.adr_pct is None or sig.adr_pct <= 0:
            return None
        stop = fill * (1.0 - p.k * sig.adr_pct / 100.0)
    elif p.kind == "pct":
        stop = fill * (1.0 - p.pct / 100.0)
    else:
        signal_day = md.day.get(sig.session)
        if signal_day is None:
            return None
        stop = md.low_n(sig.symbol, signal_day, max(1, int(p.lookback)))
        if stop is not None:
            stop = float(stop) * scale
    if stop is None or not np.isfinite(stop) or stop <= 0:
        return None
    if p.min_adr is not None and sig.adr_pct is not None and sig.adr_pct > 0:
        floor = fill * (1.0 - p.min_adr * sig.adr_pct / 100.0)
        stop = min(float(stop), float(floor))
    if p.kind == "structure" and p.max_adr is not None and sig.adr_pct is not None and sig.adr_pct > 0:
        cap = fill * (1.0 - p.max_adr * sig.adr_pct / 100.0)
        stop = max(float(stop), float(cap))
    if not np.isfinite(p.buffer_mult) or p.buffer_mult <= 0:
        return None
    stop = fill - (fill - stop) * p.buffer_mult
    if stop <= 0:
        return None
    if stop >= fill - EPS:
        return None
    return float(stop)


def entry_fill(md: D.MarketData, sig: Signal) -> dict | None:
    signal_day = md.day.get(sig.session)
    if signal_day is None or md.pos(sig.symbol, signal_day) < 0:
        return None
    sig_scale = signal_scale(md, sig)
    if sig.entry.kind == "close_signal":
        if not sig.entry.allow_signal_close:
            return None
        b = md.bar(sig.symbol, signal_day)
        if not b or not np.isfinite(b["close"]) or b["close"] <= 0:
            return None
        if entry_locked(md, sig, signal_day):
            return None
        return {"day": signal_day, "price": float(b["close"]), "date": md.dates[signal_day],
                "scale": sig_scale, "signalScale": sig_scale}
    day = md.next_bar(sig.symbol, signal_day, max_delay=sig.entry.max_delay)
    if day is None:
        return None
    b = md.bar(sig.symbol, day)
    if not b:
        return None
    lock = D.is_locked(md, sig.symbol, day, sig.band_pct)
    if entry_locked(md, sig, day):
        return None
    # the entry bar can be after a corporate action: price every fill on its own bar scale
    fill_scale = bar_scale(md, sig.symbol, day)
    rel = (fill_scale / sig_scale) if sig_scale > 0 else 1.0
    o, h = b["adj_open"] * fill_scale, b["adj_high"] * fill_scale
    l = b["adj_low"] * fill_scale
    if not (np.isfinite(o) and np.isfinite(h) and np.isfinite(l)) or o <= 0:
        return None
    if sig.entry.kind == "buy_stop":
        trig = sig.entry.trigger
        trig = float(trig) * rel if trig is not None and np.isfinite(trig) else None
        if trig is None or h < trig:
            return None
        price = max(float(o), float(trig))
    elif sig.entry.kind == "limit":
        trig = sig.entry.trigger
        trig = float(trig) * rel if trig is not None and np.isfinite(trig) else None
        if trig is None or l > trig:
            return None
        if lock == "lower":
            return None
        price = min(float(o), float(trig))
    elif sig.entry.kind == "next_open":
        price = float(o)
    else:
        return None
    if price <= 0:
        return None
    return {"day": int(day), "price": float(price), "date": md.dates[int(day)],
            "scale": fill_scale, "signalScale": sig_scale}


class Position:
    def __init__(self, md: D.MarketData, sig: Signal, fill: dict, stop: float):
        self.md = md
        self.sig = sig
        self.symbol = sig.symbol
        self.entry_day = int(fill["day"])
        self.entry_date = fill["date"]
        self.entry_price = float(fill["price"])
        self.scale = float(fill.get("scale", 1.0))
        self.initial_stop = float(stop)
        self.current_stop = float(stop)
        self.risk_per_share = self.entry_price - self.initial_stop
        self.initial_shares = 0
        self.shares = 0
        self.entry_cash = 0.0
        self.cash_in = 0.0
        self.entry_cost = 0.0
        self.tranches: list[dict] = []
        self.pyramids: list[dict] = []
        self.high_since = self.entry_price
        self.low_since = self.entry_price
        self.adds = 0
        self.partial_done = False
        self.partials_done: set[int | str] = set()
        self.stretch_done = False
        self._kalman = None
        self.deferred_reason: str | None = None
        self.last_price = self.entry_price
        self.last_day = self.entry_day
        self.exit_reason: str | None = None
        self.final_day: int | None = None
        self.last_tranche_prices: list[float] = []
        self.below_ma = 0
        self.active_ma = None
        self.respected_ma = None
        self.pending_trim: tuple[int, str] | None = None
        self.gap_through_loss = 0.0

    @property
    def done(self) -> bool:
        return self.shares <= 0

    @property
    def invested(self) -> float:
        return self.entry_cash

    @property
    def net_pnl(self) -> float:
        return self.cash_in - self.entry_cash

    @property
    def r_multiple(self) -> float | None:
        denom = (self.entry_price - self.initial_stop) * self.initial_shares / self.sig.entry.risk_fraction
        return self.net_pnl / denom if denom > 0 else None

    @property
    def pct_return(self) -> float | None:
        return self.net_pnl / self.entry_cash * 100.0 if self.entry_cash > 0 else None

    def open(self, shares: int) -> None:
        self.initial_shares = int(shares)
        self.shares = int(shares)
        self._buy(shares, self.entry_price, self.entry_day, "entry")

    def _buy(self, shares: int, price: float, day: int, reason: str) -> None:
        cb, _ = tier_costs(self.sig.tier)
        cost = cb * price * shares
        self.entry_cash += price * shares + cost
        self.entry_cost += cost
        self.last_price = price
        self.last_day = day
        if reason != "entry":
            self.tranches.append({"kind": reason, "day": day, "price": float(price), "shares": int(shares), "side": "buy"})

    def _sell(self, shares: int, price: float, day: int, reason: str) -> float:
        shares = int(min(shares, self.shares))
        if shares <= 0:
            return 0.0
        _, cs = tier_costs(self.sig.tier)
        proceeds = price * shares - cs * price * shares
        if reason.startswith("stop"):
            self.gap_through_loss += shares * max(0.0, self.current_stop - price)
        self.cash_in += proceeds
        self.shares -= shares
        self.last_price = price
        self.last_day = day
        self.tranches.append({"kind": reason, "day": day, "price": float(price), "shares": int(shares), "side": "sell"})
        self.last_tranche_prices.append(float(price))
        if self.shares <= 0:
            self.final_day = day
            self.exit_reason = reason
        return proceeds

    def add_units(self, units: float, price: float, day: int, reason: str = "pyramid") -> int:
        qty = int(round(self.initial_shares * float(units)))
        if qty <= 0 or not np.isfinite(price) or price <= 0:
            return 0
        self._buy(qty, price, day, reason)
        self.shares += qty
        self.adds += 1
        self.pyramids.append({"day": day, "price": float(price), "shares": qty, "units": float(units), "adds": self.adds})
        p = self.sig.exit
        if p.raise_stop_on_pyramid:
            if self.adds >= 1:
                self.current_stop = max(self.current_stop, self.entry_price)
            if self.adds >= 2:
                self.current_stop = max(self.current_stop, self.entry_price + self.risk_per_share)
        return qty

    def _target_price(self, n_r: float) -> float:
        return self.entry_price + n_r * self.risk_per_share

    def _try_exit_at_open(self, day: int, reason: str) -> bool:
        b = self.md.bar(self.symbol, day)
        px = b["adj_open"] * self.scale if b else np.nan
        if not b or not np.isfinite(px) or px <= 0:
            return False
        if D.is_locked(self.md, self.symbol, day, self.sig.band_pct) == "lower":
            return False
        self._sell(self.shares, float(px), day, reason + "_open")
        return True

    def _ma(self, day: int, name: str) -> float | None:
        k = self.md.pos(self.symbol, day)
        if k < 0:
            return None
        span = int(name[3:])
        arr = self.md.sma(self.symbol, span) if name.startswith("sma") else self.md.ema(self.symbol, span)
        value = float(arr[k] * self.scale)
        return value if np.isfinite(value) else None

    def _respected_ma(self) -> str:
        """R11 operationalisation: best hold fraction on exact MA touches, frozen at signal.

        Last 250 stock sessions; ties favour EMA21, then EMA10, then SMA50.
        No touch evidence defaults to EMA21; this convention is pre-registered.
        """
        end = self.md.pos(self.symbol, self.md.day[self.sig.session]) + 1
        start = max(0, end - 250)
        rec = self.md.S[self.symbol]
        c, low = rec["adj_close"][start:end], rec["adj_low"][start:end]
        best, best_score = "ema21", -1.0
        for name in ("ema21", "ema10", "sma50"):
            arr = (self.md.sma(self.symbol, 50) if name == "sma50"
                   else self.md.ema(self.symbol, int(name[3:])))[start:end]
            touches = np.isfinite(arr) & (low <= arr)
            score = float(np.mean(c[touches] >= arr[touches])) if touches.any() else -1.0
            if score > best_score:
                best, best_score = name, score
        return best

    def _rule_trim(self, fraction: float, price: float, day: int, key: str) -> None:
        if key in self.partials_done:
            return
        self._sell(int(round(self.initial_shares * fraction)), price, day, key)
        self.partials_done.add(key)

    def _ipo_add(self, day: int, o: float, h: float, can_add=None) -> None:
        if not self.sig.entry.two_tranche_ipo or self.adds or day <= self.entry_day:
            return
        k = self.md.pos(self.symbol, day)
        if k < 10 or entry_locked(self.md, self.sig, day):
            return
        pivot = float(np.max(self.md.S[self.symbol]["adj_high"][k - 10:k])) * self.scale * 1.0005
        price = max(o, pivot)
        if h < pivot or price < self.entry_price or price <= self.current_stop:
            return
        # Starter consumed half the planned R budget; add consumes at most the other half.
        qty = int(self.initial_shares * self.risk_per_share / (price - self.current_stop))
        if can_add is not None:
            qty = min(qty, can_add(self, qty, price, day))
        if qty > 0:
            self._buy(qty, price, day, "ipo_pivot_halfR")
            self.shares += qty
            self.adds += 1
            self.pyramids.append(dict(day=day, price=price, shares=qty, risk_fraction=0.5))

    def _advance_rule(self, day: int, b: dict, o: float, h: float, l: float, c: float, lock, can_add=None) -> list[dict]:
        """R3c rules share Position's fills, accounting, locked-day handling and fixed scale.

        Stops precede trims. Full exit signals (including stop breaches) fill next open.
        Close-derived stop ratchets become live on the following bar.
        """
        rule = self.sig.exit.rule
        if rule not in R3C_EXIT_RULES + SAKATA_LADDER_RULES:
            raise ValueError(f"Unknown ExitPlan rule: {rule}")
        before = len(self.tranches)
        if self.pending_trim and lock != "lower":
            qty, why = self.pending_trim
            self._sell(qty, o, day, why)
            self.pending_trim = None
        # The stop in force before this bar wins every ambiguous stop/trim bar.
        if l <= self.current_stop:
            self.deferred_reason = "stop"
            return self.tranches[before:]
        self._ipo_add(day, o, h, can_add)
        if rule == "CHOP_HARVEST_1R_BE":
            if h >= self._target_price(1):
                self.current_stop = max(self.current_stop, self.entry_price)
            if lock != "lower" and h >= self._target_price(1):
                self._rule_trim(1 / 3, self._target_price(1), day, "harvest_1R")
            ema21 = self._ma(day, "ema21")
            if ema21 is not None and self.sig.adr_pct is not None:
                target = ema21 * (1 + 2 * self.sig.adr_pct / 100)
                if lock != "lower" and target > self.entry_price and h >= target:
                    self._rule_trim(1 / 3, target, day, "harvest_2adr")
            ma, required = "ema10", 1
        elif rule.startswith("PRYZBY_LUK"):
            be = 2.5 if self.sig.regime == "EXPANDING" else 1.5
            if self.sig.regime in ("CHOPPY", "EXPANDING", "FLUSH") and h >= self._target_price(be):
                self.current_stop = max(self.current_stop, self.entry_price)
            target = self._target_price(3.5)
            ema5 = self._ma(day, "ema5")
            candidates = [target] if h >= target else []
            # The EMA5 extension is a CLOSE condition, not a high-only condition.
            if ema5 is not None and c >= 1.20 * ema5:
                candidates.append(1.20 * ema5)
            if candidates and lock != "lower":
                self._rule_trim(0.15, min(candidates), day, "luk_15pct")
            if self.respected_ma is None:
                self.respected_ma = self._respected_ma()
            ma, required = self.respected_ma, 2
        elif rule == "MANAS_DUAL_TRAIL_20_10_5":
            k = self.md.pos(self.symbol, day)
            rec = self.md.S[self.symbol]
            # A 25% move over any trailing 1..4 close intervals, including pre-entry bars.
            prior = rec["adj_close"][max(0, k - 4):k] * self.scale
            vertical = bool(len(prior) and np.any(c >= 1.25 * prior))
            ema5 = self._ma(day, "ema5")
            climax = vertical or (ema5 is not None and c >= 1.22 * ema5)
            if climax and "manas_climax" not in self.partials_done:
                # Close-observed climax sells at the next open, not retrospectively.
                self.pending_trim = (int(round(self.initial_shares * 0.60)), "manas_climax")
                self.partials_done.add("manas_climax")
            ma = ("ema5" if "manas_climax" in self.partials_done else
                  "ema10" if self.high_since >= self.entry_price * 1.30 else "sma20")
            required = 2
            sma = self._ma(day, "sma20")
            if k > 0:
                prev_sma = self._ma(int(rec["i"][k - 1]), "sma20")
                if sma is not None and prev_sma is not None and sma > prev_sma:
                    self.current_stop = max(self.current_stop, sma)
            if k >= 2:
                lows = rec["adj_low"][k - 2:k + 1] * self.scale
                if lows[1] < lows[0] and lows[1] < lows[2]:
                    self.current_stop = max(self.current_stop, float(lows[1]) * 0.998)
        else:
            # SK-108/109 ladder operationalisation shares exact-trigger accounting
            # and EMA21 two-close runner with the existing Chhirag +4R arm.
            ladder = rule in SAKATA_LADDER_RULES
            m = int(rule[-2]) if ladder else 4
            k = self.md.pos(self.symbol, day) - self.md.pos(self.symbol, self.entry_day)
            dcr = (c - l) / (h - l) if h > l else None
            if not ladder and k == 0 and self.sig.regime in ("CHOPPY", "FLUSH") and c < self.entry_price and dcr is not None and dcr <= 0.25:
                self.pending_trim = (int(round(self.initial_shares * 0.50)), "day1_squat")
            if lock != "lower" and h >= self._target_price(m):
                self._rule_trim(1 / (m + 1) if ladder else .25, self._target_price(m), day, f"derisk_{m}R")
            ma, required = "ema21", 2
        if ma != self.active_ma:
            self.below_ma = 0
            self.active_ma = ma
        value = self._ma(day, ma)
        self.below_ma = self.below_ma + 1 if value is not None and c < value else 0
        confirm = True
        if rule == "PRYZBY_LUK_R81":
            k = self.md.pos(self.symbol, day)
            confirm = k > 0 and c < self.md.S[self.symbol]["adj_low"][k - 1] * self.scale
        if self.below_ma >= required and confirm:
            self.deferred_reason = ma
        return self.tranches[before:]

    def advance(self, day: int, can_add=None) -> list[dict]:
        if self.done:
            return []
        b = self.md.bar(self.symbol, day)
        if not b:
            if day - self.last_day >= 5 and self.shares > 0:
                self._sell(self.shares, self.last_price, day, "stale")
            return []
        o, h, l, c = (b["adj_open"] * self.scale, b["adj_high"] * self.scale,
                      b["adj_low"] * self.scale, b["adj_close"] * self.scale)
        if not (np.isfinite(o) and np.isfinite(h) and np.isfinite(l) and np.isfinite(c)):
            return []
        self.high_since = max(self.high_since, float(h))
        self.low_since = min(self.low_since, float(l))
        self.last_price = float(c)
        self.last_day = day
        lock = D.is_locked(self.md, self.symbol, day, self.sig.band_pct)
        p = self.sig.exit

        if self.deferred_reason:
            if self._try_exit_at_open(day, self.deferred_reason):
                return [self.tranches[-1]]
            if lock == "lower":
                return []

        if p.rule is not None:
            return self._advance_rule(day, b, float(o), float(h), float(l), float(c), lock, can_add)

        if p.breakeven_after_r is not None and self.high_since >= self._target_price(p.breakeven_after_r):
            self.current_stop = max(self.current_stop, self.entry_price)

        trail_level = None
        if p.trail_from_high_pct is not None:
            trail_level = self.high_since * (1.0 - p.trail_from_high_pct / 100.0)
        stop_level = self.current_stop if trail_level is None else max(self.current_stop, trail_level)
        if l <= stop_level:
            if lock == "lower":
                self.deferred_reason = "trail_pct" if trail_level is not None and trail_level >= self.current_stop else "stop"
                return []
            price = min(float(stop_level), float(o)) if np.isfinite(o) else float(stop_level)
            reason = "trail_pct" if trail_level is not None and trail_level >= self.current_stop else "stop"
            self._sell(self.shares, price, day, reason)
            return [self.tranches[-1]]

        for trig_r, units in getattr(self, "_pyramid_plan", ()) or ():
            if self.adds >= len(getattr(self, "_pyramid_plan", ()) or ()):
                break
            trig = self._target_price(trig_r)
            if h >= trig:
                price = max(float(o), float(trig))
                allowed = units
                if can_add is not None:
                    allowed = can_add(self, int(round(self.initial_shares * units)), price, day)
                if allowed and allowed > 0:
                    self.add_units(allowed / max(1, self.initial_shares), price, day)

        if p.partial is not None and not self.partial_done:
            frac, n_r = p.partial
            target = self._target_price(n_r)
            if h >= target:
                qty = int(round(self.initial_shares * frac))
                qty = min(qty, self.shares)
                if qty > 0:
                    self._sell(qty, max(float(target), float(o)), day, f"partial_{n_r:g}R")
                self.partial_done = True
                if self.done:
                    return [self.tranches[-1]]

        for i, (frac, n_r) in enumerate(p.partials or ()):
            if i in self.partials_done:
                continue
            target = self._target_price(n_r)
            if h >= target:
                qty = int(round(self.initial_shares * frac))
                qty = min(qty, self.shares)
                if qty > 0:
                    self._sell(qty, max(float(target), float(o)), day, f"partial_{n_r:g}R")
                self.partials_done.add(i)
                if self.done:
                    return [self.tranches[-1]]

        if p.stretch_exit is not None and not self.stretch_done:
            frac, n_adr = p.stretch_exit
            ema = self.md.ema_at(self.symbol, day, 21)
            adr = self.sig.adr_pct
            if ema is not None and adr is not None and adr > 0:
                target = float(ema * self.scale) * (1.0 + float(n_adr) * float(adr) / 100.0)
                if target > self.entry_price and h >= target:
                    qty = int(round(self.initial_shares * frac))
                    qty = min(qty, self.shares)
                    if qty > 0:
                        self._sell(qty, max(float(target), float(o)), day, f"stretch_{n_adr:g}adr")
                    self.stretch_done = True
                    if self.done:
                        return [self.tranches[-1]]

        p = self.sig.exit
        if p.kalman_trail:
            if self._kalman is None:
                # fable: cache the trail per SYMBOL on MarketData, not per trade. The filter is causal (kalman.py:
                # "filtered, no look-ahead"), so the full-history result equals the per-trade computation; per-trade
                # recomputation made the 16-year rerun take hours per year (py-spy 8 Nov: _core inside advance).
                _key = (self.symbol, "kalman_trail")
                cached = self.md._ema.get(_key)
                if cached is None:
                    try:
                        import kalman as KF
                        rec = self.md.S[self.symbol]
                        cc = rec["adj_close"].astype("float64")
                        oo = rec["adj_open"].astype("float64")
                        prev = np.r_[np.nan, cc[:-1]]
                        with np.errstate(divide="ignore", invalid="ignore"):
                            avg = (rec["turnover_cr"].astype("float64") * 1e7) / rec["adj_volume"].astype("float64")
                        res = KF.kalman_series(dict(close=cc, open=oo, prev=prev, avg=avg))
                        tr = res.get("trail") if isinstance(res, dict) else None
                        cached = {"trail": np.asarray(tr, dtype="float64")} if tr is not None else {}
                    except Exception:
                        cached = {}
                    self.md._ema[_key] = cached
                self._kalman = cached
            tr = self._kalman.get("trail")
            if tr is not None:
                kk = int(np.searchsorted(self.md.S[self.symbol]["i"], day))
                if 0 <= kk < len(tr):
                    tv = np.asarray(tr[kk]).reshape(-1)
                    if tv.size and np.isfinite(tv[0]):
                        trail = float(tv[0] * self.scale)
                        if c < trail:
                            if lock == "lower":
                                self.deferred_reason = "kalman"
                                return []
                            self._sell(self.shares, float(c), day, "kalman")
                            return [self.tranches[-1]]
        if p.ema_trail is not None:
            ema = self.md.ema_at(self.symbol, day, p.ema_trail)
            if ema is not None:
                ema = ema * self.scale
            if ema is not None and c < ema:
                if lock == "lower":
                    self.deferred_reason = f"ema{p.ema_trail}"
                    return []
                self._sell(self.shares, float(c), day, f"ema{p.ema_trail}")
                return [self.tranches[-1]]

        if p.max_hold is not None and day - self.entry_day >= p.max_hold:
            if lock == "lower":
                self.deferred_reason = "max_hold"
                return []
            self._sell(self.shares, float(c), day, "max_hold")
            return [self.tranches[-1]]
        return []

    def result(self) -> dict:
        return {
            "symbol": self.symbol, "signalSession": self.sig.session, "entryDate": self.entry_date,
            "entryPrice": round(self.entry_price, 4), "initialStop": round(self.initial_stop, 4),
            "initialShares": int(self.initial_shares), "sharesAtExit": int(self.shares),
            "exitDate": self.md.dates[self.final_day] if self.final_day is not None else None,
            "exitPrice": round(float(self.last_tranche_prices[-1]), 4) if self.last_tranche_prices else None,
            "exitReason": self.exit_reason, "daysHeld": int((self.final_day - self.entry_day) if self.final_day is not None else 0),
            "tier": self.sig.tier, "sector": self.sig.sector, "score": self.sig.score,
            "netPnl": round(float(self.net_pnl), 2), "pctReturn": round(float(self.pct_return), 4) if self.pct_return is not None else None,
            "rMultiple": round(float(self.r_multiple), 4) if self.r_multiple is not None else None,
            "maeR": round(float((self.low_since - self.entry_price) / self.risk_per_share), 4) if self.risk_per_share > 0 else None,
            "mfeR": round(float((self.high_since - self.entry_price) / self.risk_per_share), 4) if self.risk_per_share > 0 else None,
            "pyramids": self.pyramids, "tranches": self.tranches,
            "gap_through_loss_share": self.gap_through_loss / max(0.0, -self.net_pnl) if self.net_pnl < 0 else None,
            "gap_through_loss_share_reason": "" if self.net_pnl < 0 else "No realised net loss denominator.",
        }


def size_for_risk(equity: float, risk_pct: float, entry: float, stop: float, cash: float,
                  adv_cr: float | None, adv_cap_pct: float, risk_mult: float = 1.0) -> int:
    risk_per_share = entry - stop
    if risk_per_share <= 0 or equity <= 0 or entry <= 0:
        return 0
    risk_budget = equity * risk_pct / 100.0 * risk_mult
    shares = int(math.floor(risk_budget / risk_per_share))
    if adv_cr is not None and adv_cr > 0:
        shares = min(shares, int(math.floor(adv_cr * 1e7 * adv_cap_pct / 100.0 / entry)))
    if cash > 0:
        shares = min(shares, int(math.floor(cash / entry)))
    return max(0, shares)


def simulate_trade(md: D.MarketData, sig: Signal, pyramid=()) -> dict:
    fill = entry_fill(md, sig)
    if fill is None:
        return {"filled": False, "reason": "entry not filled", "symbol": sig.symbol, "signalSession": sig.session}
    stop = resolve_stop(md, sig, fill["price"], fill.get("scale", 1.0), fill.get("signalScale"))
    if stop is None:
        return {"filled": False, "reason": "no valid stop", "symbol": sig.symbol, "signalSession": sig.session}
    pos = Position(md, sig, fill, stop)
    pos.open(int(1000 * sig.entry.risk_fraction))
    pos._pyramid_plan = tuple(pyramid)
    for day in range(pos.entry_day, len(md.dates)):
        if pos.done:
            break
        pos.advance(day)
    if not pos.done:
        b = md.bar(pos.symbol, pos.last_day)
        if b and np.isfinite(b["adj_close"]):
            pos._sell(pos.shares, float(b["adj_close"] * pos.scale), pos.last_day, "eod")
    out = pos.result()
    out["filled"] = True
    return out
