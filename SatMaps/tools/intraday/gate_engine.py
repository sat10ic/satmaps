"""Intraday execution gate: closed 5-minute bars only, four signals, breadth veto, state machine, Day-1 abort,
MOMENTUM_15 rebalance checklist.

Spec as built: design/INTRADAY_GATE_SPEC_ADAPTED_2026-11-23.md. Thresholds: gate_config.py (chosen, not tested).

The engine sees one closed bar per symbol per step, in time order, and keeps only what it has been given, so an
evaluation at bar t cannot read bar t+1. It never places an order; it writes paper rows and a live JSON state.
Stdlib only.
"""
from __future__ import annotations

import statistics
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

_HERE = Path(__file__).resolve().parent
if str(_HERE.parent) not in sys.path:
    sys.path.insert(0, str(_HERE.parent))
from intraday import bars as B  # noqa: E402
from intraday import gate_config as G  # noqa: E402
from intraday import paper_ledger_intraday as L  # noqa: E402
from intraday.gate_adapter import BAR, Bar5m, at, label  # noqa: E402

STATES = ("WARMUP", "ACTIONABLE_ENTRY", "SUPPRESSED_VETO", "EXTENDED_SKIP", "WATCH_READY", "NO_ACTION", "CLOSE_ONLY")


# ---- pure signal functions ---------------------------------------------------------

def sig_structure(close, high, low, orh, vwap):
    bar_pos = (close - low) / max(high - low, G.BAR_RANGE_EPS)
    ok = orh is not None and vwap is not None and close > orh and close > vwap and bar_pos >= G.BAR_POS_MIN
    return int(ok), {"bar_pos": bar_pos, "orh_15": orh}


def sig_relvol(cum_volume, vwap, slot_median, missing):
    """Missing bar (no print in the slot) fails automatically."""
    rel_vol = cum_volume / slot_median if slot_median else None
    turnover_cr = cum_volume * vwap / 1e7 if vwap is not None else None
    ok = (not missing and rel_vol is not None and turnover_cr is not None
          and rel_vol >= G.REL_VOL_MIN and turnover_cr >= G.CUM_TURNOVER_MIN_CR)
    return int(ok), {"rel_vol": rel_vol, "cum_turnover_cr": turnover_cr}


def sig_rs_intraday(close, prev_close, bench_ret, day_high, adr20):
    stock_ret = close / prev_close - 1.0
    rs_diff = stock_ret - bench_ret if bench_ret is not None else None
    off_high = (day_high - close) / (prev_close * adr20)
    ok = rs_diff is not None and rs_diff >= G.RS_DIFF_MIN and off_high <= G.OFF_HIGH_ADR_MAX
    return int(ok), {"stock_ret": stock_ret, "rs_diff": rs_diff, "off_high_adr": off_high}


def sig_not_extended(close, prev_close, day_open, adr20, upper_circuit):
    """The circuit part is skipped (and flagged) when no band is known."""
    move = (close - prev_close) / (prev_close * adr20)
    gap = (day_open - prev_close) / (prev_close * adr20) if day_open is not None else None
    circuit_checked = upper_circuit is not None
    circuit_ok = (close < upper_circuit * G.CIRCUIT_UPPER_FRAC) if circuit_checked else True
    ok = gap is not None and move <= G.MOVE_ADR_MAX and gap <= G.GAP_ADR_MAX and circuit_ok
    return int(ok), {"move_adr": move, "gap_adr": gap, "circuit_checked": circuit_checked}


def compute_market_veto(live_vwap_breadth: Optional[float], breadth_5d_surge_flag: Optional[bool]) -> bool:
    """Spec section 6. Unknown breadth vetoes; an unknown surge flag takes the stricter 0.50 bar."""
    if live_vwap_breadth is None:
        return True
    if live_vwap_breadth < G.VETO_BREADTH_MIN:
        return True
    if (breadth_5d_surge_flag or breadth_5d_surge_flag is None) and live_vwap_breadth < G.VETO_BREADTH_SURGE_MIN:
        return True
    return False


def classify(sig: dict, veto: bool) -> str:
    score = sum(w * sig[k] for w, k in zip(G.WEIGHTS, ("structure", "relvol", "rs_intraday", "not_extended")))
    if score == 4:
        return "SUPPRESSED_VETO" if veto else "ACTIONABLE_ENTRY"
    if sig["structure"] and sig["relvol"] and not sig["not_extended"]:
        return "EXTENDED_SKIP"
    if score == 3 and sig["structure"] and sig["not_extended"]:
        return "WATCH_READY"
    return "NO_ACTION"


def abort_hit(bar: Bar5m, entry_bar_low: float, median_vol_today: float) -> bool:
    if bar.missing or bar.vwap is None:
        return False
    return (bar.close < min(entry_bar_low, bar.vwap * G.ABORT_VWAP_FRAC)
            and bar.volume >= G.ABORT_VOL_MULT * median_vol_today)


def rebalance_check(side: str, bar: Bar5m, upper, lower, depth: Optional[float]) -> dict:
    """MOMENTUM_15 checklist on one closed bar in the 09:35-10:30 window. depth: ask (buy) or bid (sell) depth from
    the live feed; None in replay (flagged). Returns status READY / DEFER_LOCKED / WAIT and the VWAP limit band."""
    flags = []
    if bar.missing or bar.vwap is None:
        return {"status": "WAIT", "flags": ["no print in this bar"]}
    if side == "buy":
        band = upper
        locked = band is not None and not (bar.close < band * G.CIRCUIT_UPPER_FRAC)
    else:
        band = lower
        locked = band is not None and not (bar.close > band * G.CIRCUIT_LOWER_FRAC)
    if band is None:
        flags.append("circuit check skipped: no band")
    if depth is None:
        flags.append("depth unknown (live feed only)")
    elif depth <= 0:
        locked = True
    lim = {"vwap": bar.vwap, "limit_low": bar.vwap * (1 - G.VWAP_LIMIT_BAND), "limit_high": bar.vwap * (1 + G.VWAP_LIMIT_BAND)}
    if locked:
        why = "next session" if side == "buy" else "carry unsold until unlocked"
        return {"status": "DEFER_LOCKED", "flags": flags + [f"locked: {why}"], **lim}
    return {"status": "READY", "flags": flags, **lim}


def _as_bar(b: Bar5m) -> B.Bar:
    return B.Bar(int((b.bar_end_ist - BAR).timestamp()), b.open, b.high, b.low, b.close, b.volume)


# ---- the engine ----------------------------------------------------------------------

class _Sym:
    def __init__(self, cand: dict):
        self.c = cand
        self.bars = []                 # Bar5m given so far today (carried bars included, flagged missing)
        self.day_open = None
        self.day_open_end = None
        self.day_high = None
        self.day_low = None
        self.orh = None
        self.orl = None
        self.fired = False
        self.pending = None            # trigger bar end awaiting the next bar's open
        self.entry = None              # {"fill_end", "entry_bar_low", "row"}
        self.abort_sent = False
        self.logged = set()            # audit cohorts already logged today
        self.state = "WARMUP"
        self.last = {}
        self.rebalance = None


class GateEngine:
    def __init__(self, shortlist: dict, adapter, trade_date: date, ledger: Optional[L.IntradayLedger] = None,
                 positions=(), depth=None):
        self.trade_date = trade_date
        self.td = str(trade_date)
        self.adapter = adapter
        self.ledger = ledger
        self.depth = depth or {}
        self.surge = (shortlist.get("market_context") or {}).get("breadth_5d_surge_flag")
        self.syms = {c["symbol"]: _Sym(c) for c in shortlist["candidates"]}
        self.gate_syms = [s for s, st in self.syms.items() if st.c["lane"] in G.GATE_LANES]
        self.rebal_syms = [s for s, st in self.syms.items() if st.c["lane"] == "MOMENTUM_15_REBALANCE"]
        # Positions from earlier days: the Day-1 abort is hard-disabled for them (holding_days >= 1).
        self.carried = [p for p in positions if p.get("trade_date") != self.td]
        self.events = []
        self.last_end = None
        self.breadth = None
        self.veto = None
        self.bench = None
        self.first_eval = at(trade_date, G.FIRST_EVAL_END)
        self.last_entry = at(trade_date, G.LAST_ENTRY_END)
        self.or_end = at(trade_date, "09:30")

    # -- helpers --
    def _carry(self, sym: str, bar_end: datetime) -> Bar5m:
        st = self.syms[sym]
        if st.bars:
            p = st.bars[-1]
            return Bar5m(sym, bar_end, p.close, p.close, p.close, p.close, 0.0, p.cum_volume, p.vwap, True,
                         p.upper_circuit, p.lower_circuit)
        pc = st.c["prev_close"]
        return Bar5m(sym, bar_end, pc, pc, pc, pc, 0.0, 0.0, None, True)

    def _event(self, kind: str, sym: str, bar_end: datetime, **kw):
        self.events.append({"kind": kind, "symbol": sym, "bar_end_ist": bar_end.isoformat(), **kw})

    def holding_days(self, position: dict) -> int:
        return 0 if position.get("trade_date") == self.td else 1

    # -- one closed bar --
    def step(self, bar_end: datetime) -> dict:
        if self.last_end is not None and bar_end <= self.last_end:
            raise ValueError(f"bars must arrive in time order: {bar_end} after {self.last_end}")
        if (bar_end - at(self.trade_date, "09:15")) % BAR:
            raise ValueError(f"{bar_end} is not a 5-minute bar end")
        self.last_end = bar_end
        got = self.adapter.get_closed_bars(list(self.syms), bar_end)
        for sym, st in self.syms.items():
            b = got.get(sym)
            if b is None or b.bar_end_ist != bar_end or b.volume <= 0:
                b = self._carry(sym, bar_end)   # missing-bar rule: carry the last close, volume 0, cum and VWAP kept
            st.bars.append(b)
            if not b.missing:
                if st.day_open is None:
                    st.day_open, st.day_open_end = b.open, bar_end
                st.day_high = b.high if st.day_high is None else max(st.day_high, b.high)
                st.day_low = b.low if st.day_low is None else min(st.day_low, b.low)
            if bar_end == self.or_end:
                rng = B.opening_range([_as_bar(x) for x in st.bars if not x.missing], G.OR_MINUTES)
                st.orh, st.orl = rng if rng else (None, None)
            if bar_end == at(self.trade_date, "09:20") and self.ledger is not None and sym in self.gate_syms \
                    and st.day_open is not None and st.day_open_end == bar_end:
                c = st.c
                self.ledger.add_row(L.make_row(L.ARM_C, self.td, sym, c["lane"], st.day_open, "09:15",
                                               c["adr20_pct"], relvol_basis=c.get("relvol_basis")))
        self._fill_pending(bar_end)
        self._abort_monitor(bar_end)
        active = self.first_eval <= bar_end <= self.last_entry
        if bar_end >= self.first_eval:
            self.bench = self.adapter.get_benchmark_return(bar_end)
            self.breadth = self.adapter.get_universe_vwap_breadth(bar_end)
            self.veto = compute_market_veto(self.breadth, self.surge)
        for sym in self.gate_syms:
            self._evaluate(sym, bar_end, active)
        for sym in self.rebal_syms:
            self._rebalance(sym, bar_end)
        return self.live_payload(bar_end)

    def _evaluate(self, sym: str, bar_end: datetime, active: bool):
        st = self.syms[sym]
        c, b = st.c, st.bars[-1]
        if bar_end < self.first_eval:
            st.state = "WARMUP"
            return
        pc, adr = c["prev_close"], c["adr20_pct"]
        slot = (c.get("slot_median_cum_vol") or {}).get(label(bar_end))
        s1, x1 = sig_structure(b.close, b.high, b.low, st.orh, b.vwap)
        s2, x2 = sig_relvol(b.cum_volume, b.vwap, slot, b.missing)
        s3, x3 = sig_rs_intraday(b.close, pc, self.bench, st.day_high if st.day_high is not None else b.high, adr)
        upper = b.upper_circuit if b.upper_circuit is not None else c.get("upper_circuit_price")
        s4, x4 = sig_not_extended(b.close, pc, st.day_open, adr, upper)
        sig = {"structure": s1, "relvol": s2, "rs_intraday": s3, "not_extended": s4}
        state = classify(sig, self.veto)
        st.last = {"price": b.close, "vwap": b.vwap, "missing": b.missing, "signals": sig,
                   "gate_score": sum(sig.values()), **x1, **x2, **x3, **x4}
        if not active:
            st.state = "CLOSE_ONLY"
            return
        st.state = state
        if state == "ACTIONABLE_ENTRY" and not st.fired:
            st.fired = True
            st.pending = bar_end
            self._event("ACTIONABLE_ENTRY", sym, bar_end, alert=True, **st.last)
        elif state in ("SUPPRESSED_VETO", "EXTENDED_SKIP") and state not in st.logged:
            st.logged.add(state)                       # once per symbol per day, no push alert
            self._event(state, sym, bar_end, alert=False, breadth=self.breadth)
            if self.ledger is not None:
                self.ledger.add_audit(state, self.td, sym, bar_end_ist=bar_end.isoformat(), breadth=self.breadth,
                                      signals=sig)

    def _fill_pending(self, bar_end: datetime):
        for sym, st in self.syms.items():
            if st.pending is None:
                continue
            b = st.bars[-1]
            if b.missing:
                continue                               # wait for the next bar that printed
            fill_at = label(b.bar_end_ist - BAR)
            st.entry = {"fill_end": bar_end, "entry_bar_low": b.low, "trigger_end": st.pending}
            self._event("PAPER_FILL", sym, bar_end, arm=L.ARM_A, price=b.open, fill_at=fill_at)
            if self.ledger is not None:
                c = st.c
                self.ledger.add_row(L.make_row(L.ARM_A, self.td, sym, c["lane"], b.open, fill_at, c["adr20_pct"],
                                               trigger_bar_end=label(st.pending), relvol_basis=c.get("relvol_basis"),
                                               signals_at_trigger=st.last.get("signals")))
                if st.day_open is not None:
                    self.ledger.add_row(L.make_row(L.ARM_B, self.td, sym, c["lane"], st.day_open,
                                                   label(st.day_open_end - BAR), c["adr20_pct"],
                                                   trigger_bar_end=label(st.pending), pair_of=L.row_id(L.ARM_A, self.td, sym)))
            st.pending = None

    def _abort_monitor(self, bar_end: datetime):
        for sym, st in self.syms.items():
            if st.entry is None or st.abort_sent or bar_end <= st.entry["fill_end"]:
                continue                               # starts on the first bar after the fill bar
            b = st.bars[-1]
            vols = [x.volume for x in st.bars if not x.missing]
            if not vols:
                continue
            if abort_hit(b, st.entry["entry_bar_low"], statistics.median(vols)):
                st.abort_sent = True
                self._event("DAY1_ABORT_WARNING", sym, bar_end, alert=True, price=b.close, vwap=b.vwap)
                rid = L.row_id(L.ARM_A, self.td, sym)
                if self.ledger is not None and self.ledger.get(rid):
                    self.ledger.update(rid, day1_abort_warning=True, day1_abort_at=label(bar_end))
        # Earlier days' positions: holding_days >= 1, the monitor is hard-disabled (no code path reaches them).

    def _rebalance(self, sym: str, bar_end: datetime):
        st = self.syms[sym]
        if st.rebalance and st.rebalance["status"] in ("READY", "DEFER_LOCKED"):
            return
        if bar_end < at(self.trade_date, G.REBAL_WINDOW_START_END):
            st.state = "WARMUP"                         # skip 09:15-09:30: no order into the widest spreads
            return
        if bar_end > at(self.trade_date, G.REBAL_WINDOW_LAST_END):
            st.state = "REBALANCE_WINDOW_CLOSED"
            return
        b, c = st.bars[-1], st.c
        upper = b.upper_circuit if b.upper_circuit is not None else c.get("upper_circuit_price")
        lower = b.lower_circuit if b.lower_circuit is not None else c.get("lower_circuit_price")
        res = rebalance_check(c.get("side", "buy"), b, upper, lower, self.depth.get(sym))
        st.rebalance = {"bar_end_ist": bar_end.isoformat(), **res}
        st.state = "REBALANCE_" + res["status"]
        if res["status"] != "WAIT":
            self._event("REBALANCE_" + res["status"], sym, bar_end, alert=False, side=c.get("side", "buy"), **res)

    # -- outputs --
    def live_payload(self, bar_end: datetime) -> dict:
        rows = []
        for sym, st in self.syms.items():
            x = st.last
            rows.append({"symbol": sym, "lane": st.c["lane"], "price": x.get("price"), "vwap": x.get("vwap"),
                         "orh_15": st.orh, "rel_vol": x.get("rel_vol"),
                         "rs_vs_bench_pct": None if x.get("rs_diff") is None else 100 * x["rs_diff"],
                         "move_adr": x.get("move_adr"), "signals": x.get("signals"), "gate_score": x.get("gate_score"),
                         "state": st.state, "triggered_at_ist": st.pending.isoformat() if st.pending else
                         (st.entry["trigger_end"].isoformat() if st.entry else None),
                         "day1_abort_warning": st.abort_sent, "missing_bar": x.get("missing"),
                         "circuit_checked": x.get("circuit_checked"), "relvol_basis": st.c.get("relvol_basis"),
                         "rebalance": st.rebalance})
        return {"as_of_ist": (bar_end + timedelta(seconds=G.POLL_DELAY_SECONDS)).isoformat(), "bar_end_ist": bar_end.isoformat(),
                "live_vwap_breadth": self.breadth, "breadth_5d_surge_flag": self.surge, "market_veto": self.veto,
                "benchmark_return": self.bench, "benchmark_basis": getattr(self.adapter, "bench_basis", None),
                "paper_only": True, "rows": rows}

    def day_summary(self) -> dict:
        """Day-1 high, low, close per symbol from the bars given (continuous session), and the low after each fill."""
        out = {}
        for sym, st in self.syms.items():
            real = [b for b in st.bars if not b.missing]
            if not real:
                continue
            m = L.day1_close_metrics(max(b.high for b in real), min(b.low for b in real), real[-1].close)
            if st.entry:
                after = [b.low for b in real if b.bar_end_ist >= st.entry["fill_end"]]
                m["low_after_fill"] = min(after) if after else None
            out[sym] = m
        return out

    def run_day(self, ends) -> list:
        return [self.step(e) for e in ends]


LIVE_PATH = B.REPO / "web" / "public" / "data" / "intraday_gate_live.json"


def write_live(payload: dict, path=LIVE_PATH) -> None:
    """Overwrite the live state atomically after each bar (spec section 9). Phase 2 live runner only; replay never calls it."""
    L.atomic_write_json(path, payload)
