"""Offline long-only book simulator; accepts supplied paths, never loads market data.

RBar contains high/low/close in gross entry-risk units, on sessions AFTER entry.
Only snipe_ledger resolves exits and computes costs. Risk/heat use fixed starting
capital; equity R uses capital * risk_pct / 100. Entries are at the close, after
existing positions resolve. Missing interim marks carry the previous close.
Void corporate-action paths fail the run rather than silently deleting a loss.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import json
import math
from pathlib import Path
import sys
from typing import Optional

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools"))
import snipe_ledger as ledger
import risk_profile   # EGE W0: web/tools/risk_profile.py


@dataclass(frozen=True)
class RBar:
    date: str
    high_r: float
    low_r: float
    close_r: float
    open_r: Optional[float] = None   # B2: the session's open in R units from entry; needed to price a day-2+ gap through the stop at the open


@dataclass(frozen=True)
class Signal:
    date: str
    symbol: str
    entry: float
    stop: float
    exit_rule: str
    r_path: tuple[RBar, ...]
    adtv_rs: float
    rank: float = math.inf
    maturity: str = "SUPPORTED"   # evidence maturity of the call's cell (risk_profile.TIERS); only a profile with a sleeve acts on it
    theme: Optional[str] = None   # industry / cluster theme name for correlated-cluster caps
    event_date: Optional[str] = None  # upcoming results date for event cluster & overnight gap caps
    lane: Optional[str] = None    # strategy lane id (e.g. F17_LEADER_N10, WASHOUT)
    entry_mode: str = "E4"        # fill rule passed to snipe_ledger.resolve_trade; E4 = entered at the close (the book's model)


@dataclass(frozen=True)
class EntryContext:
    """Entry-time fields exposed to the brake; deliberately excludes future bars."""
    date: str
    symbol: str
    entry: float
    stop: float
    exit_rule: str
    adtv_rs: float
    rank: float


@dataclass(frozen=True)
class Limits:
    """Book limits. `profile` selects the ceilings: AGGRESSIVE keeps the original hard ones (150000 / 1% / 5% / 6 positions); BALANCED, HIGH and
    ULTRA_HIGH take theirs from the risk.json profile (ULTRA_HIGH: 2% / 12% / 8). A number above its profile's ceiling still raises."""
    capital: float = 150000
    risk_pct: float = 1.0
    heat_pct: float = 5.0
    max_positions: int = 6
    max_new_entries: int = 2
    liquidity_fraction: float = .10
    profile: str = risk_profile.LEGACY
    config_path: Optional[str] = None      # the risk.json the profile ceilings are read from (None = config/risk.json)
    sleeve_risk_mult: Optional[float] = None   # None = no evidence gating (legacy AGGRESSIVE); else EXPERIMENTAL / HISTORICALLY_STUDIED risk x this, CONTRADICTED = 0
    sleeve_heat_pct: float = 0.0           # experiment-sleeve heat, carved out of heat_pct
    min_mdvt_cr: float = 0.0               # capacity floor (Rs crore of daily traded value); signals below it are skipped
    cluster_cap_theme: int = 2             # EGE_W7: max positions in same theme (correlated-cluster cap); from the profile's cluster_caps
    cluster_cap_event: int = 2             # EGE_W7: max positions with same results date; from the profile's cluster_caps
    one_exposure_per_symbol: bool = True   # EGE_W7: max one exposure per symbol across all lanes
    overnight_gap_limit_pct: float = 15.0  # EGE_W7: cap on the aggregate overnight event-gap scenario loss, as % of capital (PROVISIONAL)
    gap_scenario_pct: Optional[float] = None  # EGE_W7: profile gap-down scenario per open event position (%); None = overnight_gap_limit_pct
    entries_per_week: Optional[int] = None    # EGE_W7: profile cap on new entries per ISO week; None = no weekly cap
    loss_locks: Optional[dict] = None         # EGE_W7: {day_pct, week_pct, month_pct, peak_pct} (negative); None = no loss locks
    kelly_cap: Optional[float] = None      # Reconciliation §6: kelly_cap remains None (no Kelly from noisy CI-low)

    def __post_init__(self):
        if self.kelly_cap is not None:
            raise ValueError("kelly_cap must remain None (Reconciliation §6: no Kelly from noisy CI-low)")
        if not math.isfinite(self.overnight_gap_limit_pct) or self.overnight_gap_limit_pct <= 0:
            raise ValueError("overnight_gap_limit_pct must be positive")
        if self.gap_scenario_pct is not None and not (math.isfinite(self.gap_scenario_pct) and 0 < self.gap_scenario_pct <= 100):
            raise ValueError("gap_scenario_pct must be in (0, 100]")
        if self.entries_per_week is not None and (not isinstance(self.entries_per_week, int) or self.entries_per_week < 1):
            raise ValueError("entries_per_week must be a positive integer or None")
        for k, v in (self.loss_locks or {}).items():
            if k not in ("day_pct", "week_pct", "month_pct", "peak_pct") or not math.isfinite(v) or v >= 0:
                raise ValueError(f"loss lock {k} must be one of day/week/month/peak_pct and negative")
        c = _ceilings(self.profile, self.config_path)
        for name, ceiling in (("capital", c["capital"]), ("risk_pct", c["risk_pct"]),
                              ("heat_pct", c["heat_pct"]), ("liquidity_fraction", .10)):
            x = getattr(self, name)
            if not math.isfinite(x) or not 0 < x <= ceiling:
                raise ValueError(f"{name} must be positive and <= {ceiling} for profile {self.profile}")
        if not isinstance(self.max_positions, int) or not 1 <= self.max_positions <= c["max_positions"]:
            raise ValueError(f"max_positions must be 1..{c['max_positions']} for profile {self.profile}")
        if not isinstance(self.max_new_entries, int) or self.max_new_entries < 1:
            raise ValueError("max_new_entries must be a positive integer")
        if self.sleeve_risk_mult is not None and not (0 < self.sleeve_risk_mult <= 1 and 0 <= self.sleeve_heat_pct < self.heat_pct):
            raise ValueError("sleeve risk_mult must be in (0,1] and sleeve heat in [0, heat_pct)")
        if not math.isfinite(self.min_mdvt_cr) or self.min_mdvt_cr < 0:
            raise ValueError("min_mdvt_cr must be >= 0")
        if self.cluster_cap_theme < 1 or self.cluster_cap_event < 1:
            raise ValueError("cluster caps must be >= 1")

    @classmethod
    def from_config(cls, path=None, *, max_new_entries=None, profile=None):
        """The owner's risk config for `profile` (a name, or None = config/risk.json `risk_profile`); daily research default stays 2 for AGGRESSIVE; the other profiles use their entries_per_day.
        Unknown profile -> ValueError. AGGRESSIVE reads the same top-level numbers as before."""
        cfg = Path(path) if path else ROOT / "config/risk.json"
        prof = risk_profile.load(cfg, profile)
        legacy = prof.name == risk_profile.LEGACY
        if max_new_entries is None:
            max_new_entries = 2 if legacy else prof.entries_per_day       # an explicit 0 is NOT defaulted: Limits raises on it
        caps = _cluster_caps(cfg, prof.name)
        return cls(capital=prof.capital, risk_pct=prof.risk_pct, heat_pct=prof.heat_pct, max_positions=prof.max_positions,
                   max_new_entries=max_new_entries, liquidity_fraction=.10 if legacy else prof.adtv_cap, profile=prof.name, config_path=str(cfg),
                   sleeve_risk_mult=None if legacy else prof.experiment["risk_mult"], sleeve_heat_pct=0.0 if legacy else prof.experiment["heat_pct"],
                   min_mdvt_cr=float(prof.capacity.get("min_mdvt_cr", 0.0) or 0.0),
                   cluster_cap_theme=caps["theme"], cluster_cap_event=caps["event"], gap_scenario_pct=prof.gap_scenario_pct,
                   entries_per_week=prof.entries_per_week, loss_locks=dict(prof.loss_locks) or None)


def _cluster_caps(path, name) -> dict:
    """The profile's correlated-cluster caps from risk.json (`profiles.<name>.cluster_caps` = {theme, event}); default 2 each (legacy AGGRESSIVE has none)."""
    raw = risk_profile._read(str(path)) or {}
    blk = (raw.get("profiles") or {}).get(name) if isinstance(raw.get("profiles"), dict) else None
    cc = (blk or {}).get("cluster_caps") or {}
    return dict(theme=int(cc.get("theme", 2)), event=int(cc.get("event", 2)))


def _iso_week(d: str) -> str:
    y, w, _ = date.fromisoformat(d).isocalendar()
    return f"{y}-W{w:02d}"


def _ceilings(name, path=None):
    if name == risk_profile.LEGACY:
        return dict(capital=150000, risk_pct=1, heat_pct=5, max_positions=6)
    p = risk_profile.load(path, name)
    return dict(capital=max(150000, p.capital), risk_pct=p.risk_pct, heat_pct=p.heat_pct, max_positions=p.max_positions)


def performance(equity_rs, trade_pnls_rs, risk_unit_rs):
    """Drawdowns from marked equity; streak/windows from chronological closed trades."""
    values, pnls = list(equity_rs), list(trade_pnls_rs)
    if risk_unit_rs <= 0 or not values or any(not math.isfinite(v) for v in values + pnls):
        raise ValueError("finite equity/P&L and a positive R unit required")
    peak = values[0]
    dd_rs = dd_pct = 0.0
    for value in values:
        peak = max(peak, value)
        dd_rs = max(dd_rs, peak - value)
        dd_pct = max(dd_pct, 100 * (peak - value) / peak if peak > 0 else 0)
    streak = longest = 0
    for pnl in pnls:
        streak = streak + 1 if pnl < 0 else 0
        longest = max(longest, streak)
    worst = None
    if len(pnls) >= 20:
        start = min(range(len(pnls) - 19), key=lambda i: sum(pnls[i:i+20]))
        pnl = sum(pnls[start:start+20])
        worst = dict(start_trade=start, end_trade=start+19, pnl_rs=pnl, pnl_r=pnl/risk_unit_rs)
    return dict(max_drawdown_rs=dd_rs, max_drawdown_pct=dd_pct,
                max_drawdown_r=dd_rs/risk_unit_rs, longest_losing_streak=longest,
                worst_20_trade_window=worst)


def _validate(signal):
    date.fromisoformat(signal.date)
    if signal.maturity not in risk_profile.TIERS:
        raise ValueError(f"maturity must be one of {risk_profile.TIERS}")
    if not signal.symbol or signal.exit_rule not in ("time3", "hold5"):
        raise ValueError("symbol and a ledger exit rule (time3/hold5) required")
    if not all(math.isfinite(x) for x in (signal.entry, signal.stop, signal.adtv_rs)):
        raise ValueError("entry, stop and ADTV must be finite")
    if not 0 < signal.stop < signal.entry or signal.adtv_rs <= 0 or math.isnan(signal.rank):
        raise ValueError("positive long risk distance, ADTV and valid rank required")
    previous = signal.date
    if not signal.r_path:
        raise ValueError("an R outcome path is required")
    for bar in signal.r_path:
        date.fromisoformat(bar.date)
        if bar.date <= previous or not all(math.isfinite(x) for x in (bar.high_r, bar.low_r, bar.close_r)):
            raise ValueError("path dates must ascend after entry; R values must be finite")
        if not bar.low_r <= bar.close_r <= bar.high_r:
            raise ValueError("path must have low <= close <= high")
        if signal.entry + (signal.entry - signal.stop) * bar.low_r <= 0:
            raise ValueError("path prices must be positive")
        previous = bar.date


def simulate(signals, *, limits=None, size_brake=None, calendar=None):
    """Return marked equity, closed/open trades, caps, exposure and skipped reasons.

    size_brake(entry_context, closed_trades_tuple) returns a multiplier in [0,1].
    EntryContext has no future path; history contains only resolved trades.
    Calendar is an optional complete session list;
    otherwise the union of supplied signal/path dates defines exposure's horizon.
    No future outcome is consulted to admit or size a candidate. An unresolved
    path remains open, with its last supplied mark; it is never forced to win/exit.
    """
    limits = limits or Limits()
    candidates = sorted(signals, key=lambda s: (s.date, s.rank, s.symbol))
    for s in candidates:
        _validate(s)
    if len({(s.date, s.symbol) for s in candidates}) != len(candidates):
        raise ValueError("duplicate (date, symbol) signals")
    required = {s.date for s in candidates} | {b.date for s in candidates for b in s.r_path}
    dates = sorted(required if calendar is None else set(calendar))
    if not required <= set(dates):
        raise ValueError("calendar must include every supplied signal/path session")
    for d in dates:
        date.fromisoformat(d)
    unit = limits.capital * limits.risk_pct / 100
    heat_limit = limits.capital * limits.heat_pct / 100
    cash = limits.capital
    opened, trades, skipped = [], [], []
    curve = [dict(date=None, equity_rs=cash, equity_r=0.0, heat_rs=0.0, open_positions=0, gross_rs=0.0)]
    by_day = {}
    for s in candidates:
        by_day.setdefault(s.date, []).append(s)
    # EGE_W7 loss locks: day / week / month loss vs the period's opening equity (sticky for that period); peak lock = drawdown from the peak (live)
    lock_pct = dict(limits.loss_locks or {})
    lock_hits = {"day": set(), "week": set(), "month": set(), "peak": set()}
    locked_periods = {"day": set(), "week": set(), "month": set()}
    period_open_equity = {}
    entries_by_week: dict = {}

    def point(d):
        equity = cash + sum(p["principal"] + p["reserve"] + p["mark_pnl"] for p in opened)
        return dict(date=d, equity_rs=equity, equity_r=(equity-limits.capital)/unit,
                    heat_rs=sum(p["risk_rs"] for p in opened), open_positions=len(opened),
                    gross_rs=sum(p["shares"] * p["mark_price"] for p in opened))

    for d in dates:
        # Mark/resolve only this session's observed prefix, never the full path.
        for p in list(opened):
            s, risk = p["signal"], p["signal"].entry - p["signal"].stop
            bar = next((b for b in s.r_path if b.date == d), None)
            if bar is None:
                continue
            p["bars"].append(bar)
            prices = lambda field: [s.entry + risk * getattr(b, field) for b in p["bars"]]
            # B2 / M1: the open of every bar (None when the path carries no opens: a stop then fills at the stop, as before) and the cost tier of the name
            known = [b.open_r is not None for b in p["bars"]]
            if any(known) and not all(known):   # a mixed path would price some gap-throughs at the open and others at the stop: refuse it
                raise ValueError(f"{s.symbol} {d}: open_r is set on some bars of the path and missing on others")
            opens = [s.entry + risk * b.open_r for b in p["bars"]] if all(known) else None
            tier = ledger.liquidity_tier_cr(s.adtv_rs / 1e7)
            outcome = ledger.resolve_trade(s.entry, s.stop, prices("high_r"), prices("low_r"),
                                           prices("close_r"), s.exit_rule, fill_mode=s.entry_mode, op=opens, liquidity_tier=tier)
            if outcome and "void" in outcome:
                raise ValueError(f"{s.symbol} {d}: unscorable trade: {outcome['void']}")
            p["mark_price"] = s.entry + risk * bar.close_r
            mark = outcome or ledger._exit("mark", len(p["bars"]), p["mark_price"], s.entry, risk, liquidity_tier=tier)
            p["mark_pnl"] = mark["netR"] * p["risk_rs"]
            if outcome:
                cash += p["principal"] + p["reserve"] + p["mark_pnl"]
                trades.append(dict(symbol=s.symbol, entry_date=s.date, exit_date=d, entry=s.entry, stop=s.stop,
                                   shares=p["shares"], risk_rs=p["risk_rs"], rank=s.rank,
                                   net_r=outcome["netR"], cost_r=outcome["costR"],
                                   pnl_rs=p["mark_pnl"], exit=outcome["exit"],
                                   binding=p.get("binding", "risk")))
                opened.remove(p)
        # EGE_W7 loss locks, evaluated on the equity after this session's exits and marks, before any new entry
        equity_now = cash + sum(p["principal"] + p["reserve"] + p["mark_pnl"] for p in opened)
        prev_equity = curve[-1]["equity_rs"]
        period_keys = {"day": d, "week": _iso_week(d), "month": d[:7]}
        block_lock = None
        for k, key in period_keys.items():
            period_open_equity.setdefault((k, key), prev_equity)
            pct = lock_pct.get(f"{k}_pct")
            if pct is None:
                continue
            if 100 * (equity_now - period_open_equity[(k, key)]) / limits.capital <= pct:
                locked_periods[k].add(key)
                lock_hits[k].add(key)
            if key in locked_periods[k]:
                block_lock = block_lock or f"loss_lock_{k}"
        peak_equity = max(point_["equity_rs"] for point_ in curve)
        if lock_pct.get("peak_pct") is not None and peak_equity > 0 and 100 * (equity_now - peak_equity) / peak_equity <= lock_pct["peak_pct"]:
            lock_hits["peak"].add(d)
            block_lock = block_lock or "loss_lock_peak"
        new = 0
        for s in by_day.get(d, []):
            reason = None
            gated = limits.sleeve_risk_mult is not None            # profile with evidence gating + sleeve (everything except legacy AGGRESSIVE)
            in_sleeve = gated and s.maturity in risk_profile.SLEEVE_TIERS
            if gated:
                heat = sum(p["risk_rs"] for p in opened if p["sleeve"] == in_sleeve)
                heat_cap = limits.capital * (limits.sleeve_heat_pct if in_sleeve else limits.heat_pct - limits.sleeve_heat_pct) / 100
            else:
                heat, heat_cap = sum(p["risk_rs"] for p in opened), heat_limit
            if gated and s.maturity == "CONTRADICTED":
                reason = "evidence_contradicted"
            elif limits.min_mdvt_cr and s.adtv_rs < limits.min_mdvt_cr * 1e7:
                reason = "capacity_floor"
            elif block_lock:
                reason = block_lock
            elif new >= limits.max_new_entries:
                reason = "daily_entry_limit"
            elif limits.entries_per_week is not None and entries_by_week.get(period_keys["week"], 0) >= limits.entries_per_week:
                reason = "weekly_entry_limit"
            elif limits.one_exposure_per_symbol and any(p["signal"].symbol == s.symbol for p in opened):
                reason = "already_open"
            elif s.theme and sum(1 for p in opened if getattr(p["signal"], "theme", None) == s.theme) >= limits.cluster_cap_theme:
                reason = "theme_cluster_cap"
            elif s.event_date and sum(1 for p in opened if getattr(p["signal"], "event_date", None) == s.event_date) >= limits.cluster_cap_event:
                reason = "event_cluster_cap"
            elif len(opened) >= limits.max_positions:
                reason = "position_limit"
            elif heat >= heat_cap - 1e-9:
                reason = "heat_limit"
            if reason:
                skipped.append(dict(date=d, symbol=s.symbol, reason=reason))
                continue
            context = EntryContext(s.date, s.symbol, s.entry, s.stop, s.exit_rule, s.adtv_rs, s.rank)
            mult = float(size_brake(context, tuple(dict(t) for t in trades))) if size_brake else 1.0
            if not math.isfinite(mult) or not 0 <= mult <= 1:
                raise ValueError("size brake must return a finite multiplier in [0,1]")
            risk = s.entry - s.stop
            cost_share = ledger._exit("mark", 0, s.entry, s.entry, risk)["costR"] * risk
            # Fable §1.2 / §1.4 cash-binding fix: account cash used across open positions
            cash_shares = math.floor(cash / (s.entry + cost_share))
            caps = {"risk": math.floor(unit*mult*(limits.sleeve_risk_mult if in_sleeve else 1.0)/risk + 1e-10),
                    "heat_limit": math.floor((heat_cap-heat)/risk + 1e-10),
                    "liquidity_limit": math.floor(limits.liquidity_fraction*s.adtv_rs/s.entry),
                    "cash": cash_shares}
            binding = min(caps, key=caps.get)
            shares = max(0, caps[binding])

            # EGE_W7 overnight event-gap limit: the gap-down scenario loss of every open position on the same results night, plus this one,
            # must stay within overnight_gap_limit_pct of capital. The scenario is the profile's gap_scenario_pct (default: the limit itself).
            if s.event_date and shares > 0:
                scenario = limits.gap_scenario_pct if limits.gap_scenario_pct is not None else limits.overnight_gap_limit_pct
                same_night = sum(p["shares"] * p["signal"].entry for p in opened if p["signal"].event_date == s.event_date)
                gap_loss_rs = (same_night + shares * s.entry) * scenario / 100.0
                if gap_loss_rs > limits.capital * limits.overnight_gap_limit_pct / 100.0 + 1e-9:
                    skipped.append(dict(date=d, symbol=s.symbol, reason="overnight_gap_limit"))
                    continue

            if not shares:
                skipped.append(dict(date=d, symbol=s.symbol,
                                    reason="size_brake" if mult == 0 else binding))
                continue
            principal, reserve = shares*s.entry, shares*cost_share
            cash -= principal + reserve
            opened.append(dict(signal=s, shares=shares, principal=principal, reserve=reserve,
                               risk_rs=shares*risk, bars=[], mark_price=s.entry, mark_pnl=-reserve,
                               sleeve=in_sleeve, binding=binding))
            new += 1
            entries_by_week[period_keys["week"]] = entries_by_week.get(period_keys["week"], 0) + 1
        curve.append(point(d))
    samples = curve[1:]
    count = len(samples)
    exposure = dict(time_in_market_pct=100*sum(p["open_positions"] > 0 for p in samples)/count if count else 0,
                    average_gross_pct=sum(100*p["gross_rs"]/p["equity_rs"] for p in samples if p["equity_rs"] > 0)/count if count else 0,
                    max_gross_rs=max((p["gross_rs"] for p in samples), default=0),
                    session_count=count)
    return dict(equity_curve=curve, **performance([p["equity_rs"] for p in curve],
                [t["pnl_rs"] for t in trades], unit), exposure=exposure, trades=trades, skipped=skipped,
                open_positions=[dict(symbol=p["signal"].symbol, shares=p["shares"], risk_rs=p["risk_rs"],
                                     mark_price=p["mark_price"], mark_pnl_rs=p["mark_pnl"]) for p in opened],
                inputs=dict(capital_rs=limits.capital, risk_pct=limits.risk_pct, heat_pct=limits.heat_pct,
                            risk_unit_rs=unit, sizing_basis="fixed_starting_capital", stop_basis="signal.stop"),
                loss_lock_hits={k: len(v) for k, v in lock_hits.items()})


def _rbar_from_row(b):
    """[date, high_r, low_r, close_r] or [date, high_r, low_r, close_r, open_r]. The open is what prices a day-2+ gap through the stop (B2)."""
    return RBar(b[0], b[1], b[2], b[3], b[4] if len(b) > 4 else None)


def _signals_from_json(path):
    """[{date, symbol, entry, stop, exit_rule, adtv_rs, rank?, r_path: [[date, high_r, low_r, close_r, open_r], ...]}, ...] -> [Signal].
    open_r is optional per row but must be on every bar of a path (simulate refuses a mixed path)."""
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    return [Signal(r["date"], r["symbol"], r["entry"], r["stop"], r["exit_rule"],
                   tuple(_rbar_from_row(b) for b in r["r_path"]), r["adtv_rs"], r.get("rank", math.inf)) for r in rows]


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Show the book limits of a risk profile; with --signals also run the simulation.")
    ap.add_argument("--profile", help="AGGRESSIVE | BALANCED | HIGH | ULTRA_HIGH (default: config/risk.json risk_profile)")
    ap.add_argument("--config", help="risk.json path")
    ap.add_argument("--signals", help="JSON list of signals (see _signals_from_json)")
    ap.add_argument("--max-new-entries", type=int, default=None)
    a = ap.parse_args(argv)
    limits = Limits.from_config(a.config, max_new_entries=a.max_new_entries, profile=a.profile)
    out = dict(limits=limits.__dict__)
    if a.signals:
        r = simulate(_signals_from_json(a.signals), limits=limits)
        out.update(trades=len(r["trades"]), skipped=len(r["skipped"]), max_drawdown_pct=r["max_drawdown_pct"],
                   final_equity_rs=r["equity_curve"][-1]["equity_rs"], inputs=r["inputs"])
    print(json.dumps(out, indent=1))
    return 0



def profile_loss_report(signals, *, config_path=None, size_brake=None) -> dict:
    """EGE_W7: Drawdown and loss-lock report per risk profile (BALANCED / HIGH / ULTRA_HIGH) + experiment sleeve."""
    profiles = ["BALANCED", "HIGH", "ULTRA_HIGH"]
    report = {}
    for p_name in profiles:
        lim = Limits.from_config(config_path, profile=p_name)
        res = simulate(signals, limits=lim, size_brake=size_brake)
        curve = res["equity_curve"]
        final_eq = curve[-1]["equity_rs"]
        bindings = {}
        for t in res["trades"]:
            b = t.get("binding", "risk")
            bindings[b] = bindings.get(b, 0) + 1
        sleeve_trades = [t for t in res["trades"] if getattr(next((s for s in signals if s.symbol == t["symbol"]), None), "maturity", "") in risk_profile.SLEEVE_TIERS]
        skipped_by_reason: dict = {}
        for x in res["skipped"]:
            skipped_by_reason[x["reason"]] = skipped_by_reason.get(x["reason"], 0) + 1
        report[p_name] = {
            "profile": p_name,
            "capital_rs": lim.capital,
            "risk_pct": lim.risk_pct,
            "heat_pct": lim.heat_pct,
            "max_positions": lim.max_positions,
            "final_equity_rs": round(final_eq, 2),
            "max_drawdown_rs": round(res["max_drawdown_rs"], 2),
            "max_drawdown_pct": round(res["max_drawdown_pct"], 2),
            "max_drawdown_r": round(res["max_drawdown_r"], 2),
            "total_trades": len(res["trades"]),
            "sleeve_trades": len(sleeve_trades),
            "skipped_count": len(res["skipped"]),
            "bindings": bindings,
            "loss_lock_hits": res["loss_lock_hits"],
            "skipped_by_reason": skipped_by_reason,
        }
    return report


if __name__ == "__main__":
    raise SystemExit(main())
