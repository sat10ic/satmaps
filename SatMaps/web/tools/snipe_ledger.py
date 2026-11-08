"""W3 live self-measurement: the snipe ledger (design/W3_SPEC_REGIME_SNIPE_ENGINE_2026-10-26.md section 6).

  design/data/snipe_ledger.jsonl            one record per candidate per session per lane, idempotent by (session, symbol, lane); records carry `lane`,
                                            `profile` and, when the candidate has one, `cell` (EGE W0). Old rows without `lane` are LEADER_PULLBACK (reader-side default, file untouched)
  web/public/data/snipe_ledger_summary.json rolling net R by regime state (last 20 / last 40 / all), date-bootstrap CI, size brake; byLane / byCell blocks of the same shape

Outcome rule (primary, from the spec): stop = the plan's 5-session low, checked on every bar after entry (stop first when a bar both
touches the stop and moves up; filled AT the stop, except a missing low uses min(stop, close)); day-3 close below entry + 0.5R -> exit at
that close ("time3"); otherwise the day-5 close. The same bars also give `hold5NetR` (stop or day-5 close, no time stop), the rule the
verified check script used, so a replay can be compared with the evidence without a second pass.
Cost: 0.10% of entry + 0.15% of exit, divided by the risk per share (R units).
A bar that closes at <= 0.55x or >= 1.8x the previous close (split / bonus / consolidation, adr.py's band) voids the trade: raw bars cannot score it.

`fresh`: reference trades skip a symbol that entered less than 5 sessions earlier. Every candidate is recorded, but only fresh ones count
in the summary (append sessions in chronological order and pass the session calendar, as the CLI and backfill do).
Brake: STRIKE size x0.5 while the last 40 resolved STRIKE trades average below 0 net R (needs >= 20 trades, otherwise 1.0).

CLI (refresh_all):  python snipe_ledger.py --session YYYY-MM-DD [--setups PATH] [--no-patch]
                    python snipe_ledger.py --backfill SINCE UPTO      (replays the engine from price history: heavy, run on request only)"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from typing import Optional

import numpy as np

H_ = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H_); SAT = os.path.dirname(WEB)
if H_ not in sys.path: sys.path.insert(0, H_)
from atomic_io import write_json_atomic  # noqa: E402

LEDGER_PATH = os.path.join(SAT, 'design', 'data', 'snipe_ledger.jsonl')
SUMMARY_PATH = os.path.join(WEB, 'public', 'data', 'snipe_ledger_summary.json')
SETUPS_PATH = os.path.join(WEB, 'public', 'data', 'setups.json')
VERSION = 1
COST_BUY, COST_SELL = 0.001, 0.0015
TIME_STOP_DAY, MAX_HOLD, TIME_STOP_R = 3, 5, 0.5
SPLIT_LO, SPLIT_HI = 0.55, 1.80
COOLDOWN = 5                    # sessions between fresh entries in the same symbol
VOID_AFTER = 8                  # sessions after entry with no usable bars -> void
WINDOWS = (('last20', 20), ('last40', 40), ('all', None))
STATES = ('STRIKE', 'RECOVERY', 'NORMAL', 'FLUSH')
BRAKE_WINDOW, BRAKE_MIN_N, BRAKE_MULT = 40, 20, 0.5
BOOT, CURVE_POINTS = 2000, 60
DEFAULT_LANE = 'LEADER_PULLBACK'    # every record written before EGE W0 is a snipe (no `lane` field)


def lane_of(rec: dict) -> str:
    """The lane of a ledger record; rows written before the `lane` field existed are LEADER_PULLBACK. Never mutates or rewrites the file."""
    return rec.get('lane') or DEFAULT_LANE


# ---------------------------------------------------------------- file io
def read(path: Optional[str | list] = None) -> list:
    if isinstance(path, list): return path
    p = path or LEDGER_PATH
    if not os.path.exists(p): return []
    out = []
    with open(p, encoding='utf-8') as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if not line: continue
            try:
                out.append(json.loads(line))
            except ValueError as e:
                raise ValueError(f'{p}:{n}: corrupt ledger line ({e})') from e
    return out


def _write(path: str, records: list):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='\n') as fh:
        for r in records: fh.write(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n')
    os.replace(tmp, path)


# ---------------------------------------------------------------- append
class _Fresh:
    """Per-symbol position (calendar index) of the last FRESH entry, seeded from the ledger."""

    def __init__(self, records: list, pos: Optional[dict]):
        self.pos, self.last = pos, {}                       # keyed (lane, symbol): the cooldown is per lane
        if pos:
            for r in sorted(records, key=lambda r: r['session']):
                if r.get('fresh', True) and r['session'] in pos: self.last[(lane_of(r), r['symbol'])] = pos[r['session']]

    def check(self, session: str, sym: str, lane: str = DEFAULT_LANE) -> bool:
        if not self.pos or session not in self.pos: return True
        i = self.pos[session]; last = self.last.get((lane, sym))
        if last is None or i - last >= COOLDOWN:
            self.last[(lane, sym)] = i; return True
        return False


def make_records(snipes: dict, fresh: Optional[_Fresh] = None) -> tuple:
    """(records, skipped) from a snipes payload. Candidates without a plan (status UNKNOWN) are not trades and are skipped."""
    session = snipes.get('session'); state = (snipes.get('regime') or {}).get('state'); dsf = (snipes.get('regime') or {}).get('daysSinceFlush')
    profile = str((snipes.get('sizing') or {}).get('profile') or '').split(' (')[0] or None      # 'AGGRESSIVE (default, ...)' -> 'AGGRESSIVE'
    recs, skipped = [], 0
    for c in snipes.get('candidates') or []:
        pl = c.get('plan')
        if not pl or c.get('status') not in ('ACT', 'STALK'): skipped += 1; continue
        lane = c.get('lane') or c.get('tag') or snipes.get('lane') or DEFAULT_LANE
        recs.append(dict(v=VERSION, session=session, symbol=c['s'], tag=c.get('tag', 'LEADER_PULLBACK'), lane=lane, profile=profile, state=state, daysSinceFlush=dsf, status=c['status'],
                         liquidityTier=liquidity_tier_cr(c.get('medTurnoverCr')),
                         rank=c.get('rank'), sizeMultiplier=c.get('sizeMultiplier'), entry=pl['entry'], stop=pl['stop'], risk=pl['risk'],
                         adrPct=c.get('adrPct'), rs63=c.get('rs63'), rs5=c.get('rs5'), er60=c.get('er60'),
                         timeStopDate=(pl.get('timeStop') or {}).get('date'), maxHoldDate=(pl.get('maxHold') or {}).get('date'),
                         fresh=fresh.check(session, c['s'], lane) if fresh else True, outcome=None))
        if c.get('cell'): recs[-1]['cell'] = c['cell']
    return recs, skipped


def _key(r: dict) -> tuple:
    return (r['session'], r['symbol'], lane_of(r))


def append_session(snipes: dict, path: Optional[str] = None, calendar: Optional[list] = None) -> dict:
    """Append one session's candidates. Idempotent: a (session, symbol, lane) already in the ledger is left untouched."""
    p = path or LEDGER_PATH
    existing = read(p); have = {_key(r) for r in existing}
    pos = {d: i for i, d in enumerate(calendar)} if calendar else None
    recs, skipped = make_records(snipes, _Fresh(existing, pos))
    new = [r for r in recs if _key(r) not in have]
    if new: _write(p, existing + new)
    return dict(session=snipes.get('session'), added=len(new), existing=len(recs) - len(new), skippedNoPlan=skipped)


# ---------------------------------------------------------------- resolve
def tier_costs(liquidity_tier: Optional[str] = None) -> tuple[float, float]:
    """Return (cost_buy, cost_sell) based on liquidity tier:
    None / 'ge50cr' / 'flat': (0.0010, 0.0015)
    '10to50cr': (0.0020, 0.0025)
    'lt10cr': (0.0035, 0.0040)
    """
    if liquidity_tier in ('10to50cr',):
        return (0.0010 + 0.0010, 0.0015 + 0.0010)
    elif liquidity_tier in ('lt10cr',):
        return (0.0010 + 0.0025, 0.0015 + 0.0025)
    return (COST_BUY, COST_SELL)


def liquidity_tier_cr(turnover_cr) -> str:
    """Cost tier of a name from its median daily traded value in Rs crore (M1). Unknown or non-finite turnover -> 'lt10cr': the costliest tier, so an
    unknown name is never costed as if it were liquid. Stamped on every ledger row at append and read by resolve_trade through tier_costs."""
    try:
        x = float(turnover_cr)
    except (TypeError, ValueError):
        return 'lt10cr'
    if not math.isfinite(x):
        return 'lt10cr'
    return 'ge50cr' if x >= 50.0 else ('10to50cr' if x >= 10.0 else 'lt10cr')


def _stop_fill(level: float, k: int, l, c, op) -> float:
    """Price of a stop hit on day k (B2). A gap through the level fills at that day's open (min(level, open)); otherwise at the level, or
    min(level, close) when the low is missing. `op` is the open of each bar after entry, aligned with the high / low / close arrays."""
    if op is not None and len(op) >= k and np.isfinite(op[k - 1]):
        return min(float(level), float(op[k - 1]))
    return level if np.isfinite(l) else min(level, c)


def _exit(kind: str, day: int, price: float, entry: float, risk: float, liquidity_tier: Optional[str] = None) -> dict:
    cb, cs = tier_costs(liquidity_tier)
    gross = (price - entry) / risk
    cost = (cb * entry + cs * price) / risk
    return dict(exit=kind, day=day, price=round(float(price), 4), grossR=round(gross, 4), costR=round(cost, 4), netR=round(gross - cost, 4))


def _tranche_exit(tranches: list[dict], entry: float, risk: float, liquidity_tier: Optional[str] = None) -> dict:
    """Combine multiple tranche exits into one trade outcome with liquidity-tiered costs.
    Each tranche dict: dict(tranche=int, exit=str, day=int, price=float, weight=float).
    Charges each exited tranche its own sell cost: (cs * price * weight) / risk.
    """
    cb, cs = tier_costs(liquidity_tier)
    entry_cost = (cb * entry) / risk
    total_gross = 0.0
    total_sell_cost = 0.0
    weighted_price = 0.0
    final_day = 0
    kinds = []

    for t in tranches:
        w = float(t['weight'])
        p = float(t['price'])
        d = int(t['day'])
        total_gross += w * ((p - entry) / risk)
        total_sell_cost += (cs * p * w) / risk
        weighted_price += w * p
        if d > final_day:
            final_day = d
        kinds.append(t['exit'])

    total_cost = entry_cost + total_sell_cost
    net_r = total_gross - total_cost
    exit_label = '+'.join(kinds) if len(kinds) > 1 else (kinds[0] if kinds else 'tranches')
    return dict(
        exit=exit_label,
        day=final_day,
        price=round(float(weighted_price), 4),
        grossR=round(float(total_gross), 4),
        costR=round(float(total_cost), 4),
        netR=round(float(net_r), 4),
        tranches=tranches
    )


def resolve_trade(
    entry: float,
    stop: float,
    hi,
    lo,
    cl,
    rule: str = 'time3',
    fill_mode: str = 'close',
    op=None,
    liquidity_tier: Optional[str] = None,
    sma5=None,
    adr_rs: Optional[float] = None,
    theme_mode: Optional[str] = None,
    **kwargs
):
    """Score one trade from the bars AFTER the entry day (index 0 = day 1; may be shorter than 5).
    fill_mode 'close' / 'E4' (default): entered at `entry` on day 0.
    fill_mode 'buy_stop' / 'E1': filled only if next session's high >= entry, entered at max(entry, next_open); else dict(void='not filled').
    fill_mode 'next_open' / 'E2': entered at next session's open.
    fill_mode 'limit' / 'E3': filled only if next session trades through (next_open < entry or next_low <= entry - 0.05) and not locked (h != l); entered at min(entry, next_open); else dict(void='not filled').
    rule:
      'time3' / 'X1': stop, else day-3 close < entry + 0.5R, else day-5 close.
      'hold5' / 'X2': stop, else day-5 close.
      'thirds' / 'X3': Rule of thirds (1/3 at +1R, 1/3 at +2R, 1/3 trailing prior-day low or day-5 close; stop to BE after T1).
      'connors' / 'X4': stop, else exit when c > sma5 (or c > entry with DCR >= 0.70), else day-5 close.
      'half_1r_trail' / 'X5': 50% at +1R, remaining 50% trails prior-day low up to max 10 sessions.
      'triple_barrier' / 'X6': upper barrier (1.8R or 1.8 adr_rs), lower barrier (stop), vertical barrier (day-5 close).
      'theme_driven' / 'X7': FAST (+1R cap, time-3) when theme_mode == 'FAST', else 'half_1r_trail' when theme_mode == 'LET_RUN'.
    Returns None while undecided, dict(void=reason) when it cannot be scored, else dict(exit, day, price, grossR, costR, netR).
    """
    # ---------------- Fill Mode / Entry handling (§3.1)
    if fill_mode in ('buy_stop', 'E1'):
        if len(hi) < 1: return None
        h1 = float(hi[0])
        if not np.isfinite(h1): return dict(void='no day-1 high', day=1)
        if h1 < entry:
            return dict(void='not filled', day=1)
        o1 = float(op[0]) if (op is not None and len(op) > 0 and np.isfinite(op[0])) else entry
        entry = max(entry, o1)
        risk = entry - stop
        if risk <= 0:
            return dict(void='no risk distance', day=1)

    elif fill_mode in ('next_open', 'E2'):
        if op is None or len(op) < 1: return None
        o1 = float(op[0])
        if not np.isfinite(o1): return dict(void='no day-1 open', day=1)
        orig_risk = entry - stop
        if orig_risk <= 0: return dict(void='no risk distance', day=1)
        if o1 <= stop:
            return _exit('stop', 1, o1, o1, orig_risk, liquidity_tier=liquidity_tier)
        entry = o1
        risk = max(o1 - stop, orig_risk)
        if risk <= 0:
            return dict(void='no risk distance', day=1)

    elif fill_mode in ('limit', 'E3'):
        if len(lo) < 1: return None
        l1 = float(lo[0])
        if not np.isfinite(l1): return dict(void='no day-1 low', day=1)
        h1 = float(hi[0]) if (hi is not None and len(hi) > 0 and np.isfinite(hi[0])) else l1
        # Locked lower-circuit (high == low): never fills buy limit
        if h1 == l1:
            return dict(void='not filled', day=1)
        o1 = float(op[0]) if (op is not None and len(op) > 0 and np.isfinite(op[0])) else entry
        # Trade-through fill parity (Fable §1.1): low <= entry - 1 tick (0.05) or next_open < entry
        trade_through = (o1 < entry) or (l1 <= entry - 0.05 + 1e-9)
        if not trade_through:
            return dict(void='not filled', day=1)
        orig_risk = entry - stop
        if orig_risk <= 0: return dict(void='no risk distance', day=1)
        if o1 <= stop:
            # RB_LANES 2.5: the open gaps through the stop. The limit fills at the open and the stop is hit there, booked like E2 (fill and exit at the open,
            # planned risk as the R unit), not voided.
            return _exit('stop', 1, o1, o1, orig_risk, liquidity_tier=liquidity_tier)
        entry = min(entry, o1)
        risk = orig_risk                 # m3: the R unit is the planned risk (as in the studies), not the risk from the fill price
        if risk <= 0:
            return dict(void='no risk distance', day=1)

    else:  # 'close', 'E4' or default
        risk = entry - stop
        if not risk > 0: return dict(void='no risk distance')

    prev = entry
    is_extended_trail = rule in ('half_1r_trail', 'X5') or (rule in ('theme_driven', 'X7') and theme_mode != 'FAST')
    max_bars = min(len(cl), 10) if is_extended_trail else MAX_HOLD

    # State tracking for multi-tranche rules
    active_stop = stop
    t1_hit_day = None
    t2_hit_day = None
    t3_hit_day = None
    tranches: list[dict] = []
    t1_target = entry + 1.0 * risk
    t2_target = entry + 2.0 * risk

    for k in range(1, max_bars + 1):
        if k > len(cl): return None
        if k > len(hi) or k > len(lo): return dict(void=f'no day-{k} bar', day=k)
        h, l, c = float(hi[k - 1]), float(lo[k - 1]), float(cl[k - 1])
        lo_x = min(x for x in (l, c) if np.isfinite(x)) if (np.isfinite(l) or np.isfinite(c)) else None
        hi_x = max(x for x in (h, c) if np.isfinite(x)) if (np.isfinite(h) or np.isfinite(c)) else None

        if (lo_x is not None and lo_x / prev <= SPLIT_LO) or (hi_x is not None and hi_x / prev >= SPLIT_HI):
            return dict(void='price break (split/bonus/consolidation) inside the holding window', day=k)

        # ---------------- Rule X1: 'time3'
        if rule in ('time3', 'X1'):
            if lo_x is not None and lo_x <= stop:
                price = _stop_fill(stop, k, l, c, op)
                return _exit('stop', k, price, entry, risk, liquidity_tier=liquidity_tier)
            if not np.isfinite(c): return dict(void=f'no day-{k} close', day=k)
            if not np.isfinite(l): return dict(void=f'no day-{k} low', day=k)
            if not np.isfinite(h): return dict(void=f'no day-{k} high', day=k)
            if k == TIME_STOP_DAY and c < entry + TIME_STOP_R * risk:
                return _exit('time3', k, c, entry, risk, liquidity_tier=liquidity_tier)
            if k == MAX_HOLD:
                return _exit('day5', k, c, entry, risk, liquidity_tier=liquidity_tier)

        # ---------------- Rule X2: 'hold5'
        elif rule in ('hold5', 'X2'):
            if lo_x is not None and lo_x <= stop:
                price = _stop_fill(stop, k, l, c, op)
                return _exit('stop', k, price, entry, risk, liquidity_tier=liquidity_tier)
            if not np.isfinite(c): return dict(void=f'no day-{k} close', day=k)
            if not np.isfinite(l): return dict(void=f'no day-{k} low', day=k)
            if not np.isfinite(h): return dict(void=f'no day-{k} high', day=k)
            if k == MAX_HOLD:
                return _exit('day5', k, c, entry, risk, liquidity_tier=liquidity_tier)

        # ---------------- Rule X4: 'connors'
        elif rule in ('connors', 'X4'):
            if lo_x is not None and lo_x <= stop:
                price = _stop_fill(stop, k, l, c, op)
                return _exit('stop', k, price, entry, risk, liquidity_tier=liquidity_tier)
            if not np.isfinite(c): return dict(void=f'no day-{k} close', day=k)
            if not np.isfinite(l): return dict(void=f'no day-{k} low', day=k)
            if not np.isfinite(h): return dict(void=f'no day-{k} high', day=k)
            has_sma5 = sma5 is not None and len(sma5) >= k and np.isfinite(sma5[k - 1])
            if has_sma5:
                if c > float(sma5[k - 1]):
                    return _exit('connors', k, c, entry, risk, liquidity_tier=liquidity_tier)
            else:
                dcr = (c - l) / (h - l) if (h > l) else 0.5
                if c > entry and dcr >= 0.70:
                    return _exit('connors', k, c, entry, risk, liquidity_tier=liquidity_tier)
            if k == MAX_HOLD:
                return _exit('day5', k, c, entry, risk, liquidity_tier=liquidity_tier)

        # ---------------- Rule X6: 'triple_barrier'
        elif rule in ('triple_barrier', 'X6'):
            if lo_x is not None and lo_x <= stop:
                price = _stop_fill(stop, k, l, c, op)
                return _exit('stop', k, price, entry, risk, liquidity_tier=liquidity_tier)
            if not np.isfinite(c): return dict(void=f'no day-{k} close', day=k)
            if not np.isfinite(l): return dict(void=f'no day-{k} low', day=k)
            if not np.isfinite(h): return dict(void=f'no day-{k} high', day=k)
            ub_dist = (1.8 * float(adr_rs)) if (adr_rs is not None and np.isfinite(adr_rs) and adr_rs > 0) else (1.8 * risk)
            upper_barrier = entry + ub_dist
            if hi_x is not None and hi_x >= upper_barrier:
                return _exit('upper_barrier', k, upper_barrier, entry, risk, liquidity_tier=liquidity_tier)
            if k == MAX_HOLD:
                return _exit('vertical_barrier', k, c, entry, risk, liquidity_tier=liquidity_tier)

        # ---------------- Rule X7 with FAST mode
        elif rule in ('theme_driven', 'X7') and theme_mode == 'FAST':
            if lo_x is not None and lo_x <= stop:
                price = _stop_fill(stop, k, l, c, op)
                return _exit('stop', k, price, entry, risk, liquidity_tier=liquidity_tier)
            if not np.isfinite(c): return dict(void=f'no day-{k} close', day=k)
            if not np.isfinite(l): return dict(void=f'no day-{k} low', day=k)
            if not np.isfinite(h): return dict(void=f'no day-{k} high', day=k)
            target_1r = entry + risk
            if hi_x is not None and hi_x >= target_1r:
                return _exit('cap_1r', k, target_1r, entry, risk, liquidity_tier=liquidity_tier)
            if k == TIME_STOP_DAY and c < entry + TIME_STOP_R * risk:
                return _exit('time3', k, c, entry, risk, liquidity_tier=liquidity_tier)
            if k == MAX_HOLD:
                return _exit('day5', k, c, entry, risk, liquidity_tier=liquidity_tier)

        # ---------------- Rule X3: 'thirds'
        elif rule in ('thirds', 'X3'):
            if t1_hit_day is not None and k > t1_hit_day:
                active_stop = max(active_stop, entry)

            if lo_x is not None and lo_x <= active_stop:
                price = _stop_fill(active_stop, k, l, c, op)
                if len(tranches) == 0:
                    return _exit('stop', k, price, entry, risk, liquidity_tier=liquidity_tier)
                if t1_hit_day is None:
                    tranches.append(dict(tranche=1, exit='stop', day=k, price=price, weight=1.0/3.0))
                if t2_hit_day is None:
                    tranches.append(dict(tranche=2, exit='stop', day=k, price=price, weight=1.0/3.0))
                if t3_hit_day is None:
                    tranches.append(dict(tranche=3, exit='stop', day=k, price=price, weight=1.0/3.0))
                return _tranche_exit(tranches, entry, risk, liquidity_tier=liquidity_tier)

            if not np.isfinite(c): return dict(void=f'no day-{k} close', day=k)
            if not np.isfinite(l): return dict(void=f'no day-{k} low', day=k)
            if not np.isfinite(h): return dict(void=f'no day-{k} high', day=k)

            if t1_hit_day is None and hi_x is not None and hi_x >= t1_target:
                t1_hit_day = k
                tranches.append(dict(tranche=1, exit='1r', day=k, price=t1_target, weight=1.0/3.0))

            if t2_hit_day is None and hi_x is not None and hi_x >= t2_target:
                t2_hit_day = k
                tranches.append(dict(tranche=2, exit='2r', day=k, price=t2_target, weight=1.0/3.0))

            if t3_hit_day is None and k >= 2 and t1_hit_day is not None and k > t1_hit_day:
                prior_low = float(lo[k - 2])
                if np.isfinite(prior_low) and lo_x is not None and lo_x <= prior_low:
                    t3_hit_day = k
                    price = prior_low if np.isfinite(l) else min(prior_low, c)
                    tranches.append(dict(tranche=3, exit='trail', day=k, price=price, weight=1.0/3.0))

            if len(tranches) == 3:
                return _tranche_exit(tranches, entry, risk, liquidity_tier=liquidity_tier)

            if k == MAX_HOLD:
                if len(tranches) == 0:
                    return _exit('day5', k, c, entry, risk, liquidity_tier=liquidity_tier)
                if t1_hit_day is None:
                    tranches.append(dict(tranche=1, exit='day5', day=k, price=c, weight=1.0/3.0))
                if t2_hit_day is None:
                    tranches.append(dict(tranche=2, exit='day5', day=k, price=c, weight=1.0/3.0))
                if t3_hit_day is None:
                    tranches.append(dict(tranche=3, exit='day5', day=k, price=c, weight=1.0/3.0))
                return _tranche_exit(tranches, entry, risk, liquidity_tier=liquidity_tier)

        # ---------------- Rule X5: 'half_1r_trail' / X7 'LET_RUN'
        elif rule in ('half_1r_trail', 'X5') or (rule in ('theme_driven', 'X7')):
            if t1_hit_day is not None and k > t1_hit_day:
                active_stop = max(active_stop, entry)
                if k >= 2:
                    prior_low = float(lo[k - 2])
                    if np.isfinite(prior_low) and prior_low > active_stop:
                        active_stop = prior_low

            if lo_x is not None and lo_x <= active_stop:
                price = _stop_fill(active_stop, k, l, c, op)
                if t1_hit_day is None:
                    return _exit('stop', k, price, entry, risk, liquidity_tier=liquidity_tier)
                else:
                    t2_hit_day = k
                    tranches.append(dict(tranche=2, exit='trail' if active_stop > entry else 'stop', day=k, price=price, weight=0.5))
                    return _tranche_exit(tranches, entry, risk, liquidity_tier=liquidity_tier)

            if not np.isfinite(c): return dict(void=f'no day-{k} close', day=k)
            if not np.isfinite(l): return dict(void=f'no day-{k} low', day=k)
            if not np.isfinite(h): return dict(void=f'no day-{k} high', day=k)

            if t1_hit_day is None and hi_x is not None and hi_x >= t1_target:
                t1_hit_day = k
                tranches.append(dict(tranche=1, exit='1r', day=k, price=t1_target, weight=0.5))

            if k == max_bars:
                if t1_hit_day is None:
                    return _exit(f'day{k}', k, c, entry, risk, liquidity_tier=liquidity_tier)
                else:
                    t2_hit_day = k
                    tranches.append(dict(tranche=2, exit=f'day{k}', day=k, price=c, weight=0.5))
                    return _tranche_exit(tranches, entry, risk, liquidity_tier=liquidity_tier)

        else:
            # Fallback
            if lo_x is not None and lo_x <= stop:
                price = _stop_fill(stop, k, l, c, op)
                return _exit('stop', k, price, entry, risk, liquidity_tier=liquidity_tier)
            if k == MAX_HOLD:
                return _exit('day5', k, c, entry, risk, liquidity_tier=liquidity_tier)

        if np.isfinite(c): prev = c
    return None


def score_record(rec: dict, dates: list, hi, lo, cl, op=None) -> Optional[dict]:
    """Outcome dict for a record given the symbol's bars AFTER its entry day (dates aligned, oldest first), or None while pending."""
    liq_tier = rec.get('liquidityTier') or rec.get('liquidity_tier')
    prim = resolve_trade(rec['entry'], rec['stop'], hi, lo, cl, 'time3', op=op, liquidity_tier=liq_tier)
    if prim is None: return None
    if 'void' in prim:
        return dict(void=True, reason=prim['void'], date=dates[prim['day'] - 1] if prim.get('day') else None)
    alt = resolve_trade(rec['entry'], rec['stop'], hi, lo, cl, 'hold5', op=op, liquidity_tier=liq_tier)
    o = dict(rule='time3_0.5R', exit=prim['exit'], day=prim['day'], date=dates[prim['day'] - 1], price=prim['price'],
             grossR=prim['grossR'], costR=prim['costR'], netR=prim['netR'],
             hold5NetR=alt['netR'] if alt and 'netR' in alt else None, hold5Exit=alt.get('exit') if alt and 'netR' in alt else None,
             hold5Date=dates[alt['day'] - 1] if alt and 'netR' in alt else None)
    bs = resolve_trade(rec['entry'], rec['stop'], hi, lo, cl, 'time3', fill_mode='buy_stop', op=op, liquidity_tier=liq_tier)
    if bs is not None:
        if 'void' in bs:
            o['buyStop'] = dict(void=True, reason=bs['void'], day=bs.get('day'))
        else:
            o['buyStop'] = dict(rule='time3_0.5R', exit=bs['exit'], day=bs['day'], date=dates[bs['day'] - 1] if bs.get('day') else None,
                                price=bs['price'], grossR=bs['grossR'], costR=bs['costR'], netR=bs['netR'])
    return o


def resolve_pending(frames, path: Optional[str] = None, upto: Optional[str] = None) -> dict:
    """Resolve every record whose bars now exist (and fill `hold5NetR` on already-resolved ones). Rewrites the file only when something changed."""
    p = path or LEDGER_PATH
    recs = read(p)
    if not recs: return dict(resolved=0, voided=0, pending=0)
    ix = [str(d)[:10] for d in frames['close'].index]
    if upto: ix = [d for d in ix if d <= upto]
    n = len(ix); pos = {d: i for i, d in enumerate(ix)}; col = {str(s): j for j, s in enumerate(frames['close'].columns)}
    A = {k: frames[k].to_numpy(dtype='float64')[:n] for k in ('close', 'high', 'low', 'open') if k in frames}
    resolved = voided = changed = 0
    for r in recs:
        o = r.get('outcome')
        if isinstance(o, dict) and (o.get('void') or o.get('hold5NetR') is not None or o.get('hold5Exit') is not None): continue
        i = pos.get(r['session']); j = col.get(r['symbol'])
        if i is None: continue
        if j is None:
            if n - 1 - i >= VOID_AFTER and o is None: r['outcome'] = dict(void=True, reason='symbol not in the price data'); voided += 1; changed += 1
            continue
        sl = slice(i + 1, i + 1 + MAX_HOLD)
        op_bars = A['open'][sl, j] if 'open' in A else None
        new = score_record(r, ix[sl], A['high'][sl, j], A['low'][sl, j], A['close'][sl, j], op=op_bars)
        if new is None:
            if n - 1 - i >= MAX_HOLD + VOID_AFTER and o is None: r['outcome'] = dict(void=True, reason='no usable bars after entry'); voided += 1; changed += 1
            continue
        if o is None or new.get('void') or new != o:
            if o is None and not new.get('void'): resolved += 1
            if new.get('void'): voided += 1
            r['outcome'] = new; changed += 1
    if changed: _write(p, recs)
    return dict(resolved=resolved, voided=voided, pending=sum(1 for r in recs if r.get('outcome') is None))


# ---------------------------------------------------------------- summary
def _boot_ci(rs: list, dates: list, boots: int = BOOT, seed: int = 0):
    ud = sorted(set(dates)); nd = len(ud)
    if len(rs) < 5 or nd < 3: return None
    ix = {d: i for i, d in enumerate(ud)}; sums = np.zeros(nd); cnt = np.zeros(nd)
    for x, d in zip(rs, dates): sums[ix[d]] += x; cnt[ix[d]] += 1
    pick = np.random.default_rng(seed).integers(0, nd, size=(boots, nd))
    m = sums[pick].sum(axis=1) / cnt[pick].sum(axis=1)
    lo, hi = np.percentile(m, [2.5, 97.5])
    return [round(float(lo), 3), round(float(hi), 3)]


def _stats(rows: list) -> dict:
    rs = [r['outcome']['netR'] for r in rows if isinstance(r.get('outcome'), dict) and r['outcome'].get('netR') is not None]
    sessions = len({r['session'] for r in rows if isinstance(r.get('outcome'), dict) and r['outcome'].get('netR') is not None})
    if not rs: return dict(n=0, sessions=0, meanR=None, medianR=None, winPct=None, ci95=None, **{'from': None, 'to': None})
    return dict(n=len(rs), sessions=sessions, meanR=round(float(np.mean(rs)), 3), medianR=round(float(np.median(rs)), 3), winPct=round(100.0 * float(np.mean([x > 0 for x in rs])), 1),
                ci95=_boot_ci(rs, [r['session'] for r in rows if isinstance(r.get('outcome'), dict) and r['outcome'].get('netR') is not None]), **{'from': rows[0]['session'], 'to': rows[-1]['session']})


def _order(rows):
    return sorted(rows, key=lambda r: (r['session'], r.get('rank') or 10 ** 6, r['symbol']))


def records_asof(recs: list, asof: Optional[str]) -> list:
    """Point-in-time view, without mutating records. Undated/future outcomes are pending.
    The optional hold-five comparison has its own exit date and cannot leak past the cutoff either."""
    if asof is None: return recs
    out = []
    for rec in recs:
        if rec['session'] > asof: continue
        r = dict(rec); o = r.get('outcome')
        if isinstance(o, dict):
            if not o.get('date') or o['date'] > asof:
                r['outcome'] = None
            else:
                o = dict(o); r['outcome'] = o
                alt_date = o.get('hold5Date') or (o['date'] if o.get('hold5Exit') == o.get('exit') else
                                                 rec.get('maxHoldDate') if o.get('hold5Exit') == 'day5' else None)
                if not alt_date or alt_date > asof:
                    o['hold5NetR'] = o['hold5Exit'] = o['hold5Date'] = None
        out.append(r)
    return out


def _group_block(rows: list, pending: int) -> dict:
    """The byState block shape for one lane / cell: windows (last20 / last40 / all) + pending + exits + hold5All. `rows` are resolved fresh records."""
    rows = _order(rows)
    blk = {name: _stats(rows if k is None else rows[-k:]) for name, k in WINDOWS}
    blk['pending'] = pending
    blk['exits'] = {e: sum(1 for r in rows if r['outcome']['exit'] == e) for e in ('stop', 'time3', 'day5')}
    blk['hold5All'] = (lambda xs: dict(n=len(xs), meanR=round(float(np.mean(xs)), 3) if xs else None))([r['outcome']['hold5NetR'] for r in rows if r['outcome'].get('hold5NetR') is not None])
    return blk


def _mood_block(done_rows: list, pend_rows: list, calendar: Optional[dict], mood: str) -> dict:
    """byMood block (DATA_BY_MOOD 2026-11-08): the byState shape for the trades whose ENTRY session carries `mood`.
    mood = 'ALL' takes every counted trade; 'UNASSIGNED' takes trades whose session has no mood. Cells below MIN_N are insufficient."""
    import mood_calendar as MC
    def in_cell(r):
        if mood == 'ALL': return True
        m = MC.mood_for(calendar, r['session'])
        return (m is None) if mood == 'UNASSIGNED' else (m == mood)
    rows = _order([r for r in done_rows if in_cell(r)])
    blk = {}
    for name, k in WINDOWS:
        st = _stats(rows if k is None else rows[-k:])
        st['insufficient'] = st['n'] < MC.MIN_N
        blk[name] = st
    blk['pending'] = sum(1 for r in pend_rows if in_cell(r))
    blk['exits'] = {e: sum(1 for r in rows if r['outcome']['exit'] == e) for e in ('stop', 'time3', 'day5')}
    return blk


def summarize(path: Optional[str] = None, out_path: Optional[str] = None, asof: Optional[str] = None, write: bool = True,
              calendar: Optional[dict] = None) -> dict:
    import mood_calendar as MC
    cal = MC.load() if calendar is None else calendar
    all_recs = records_asof(read(path), asof)
    # byState / curve / brake / buyStop and the top-level counts are LEADER_PULLBACK rows only: another lane must not move the LP brake or the UI's byState.
    # byLane / byCell below see every lane.
    recs = [r for r in all_recs if lane_of(r) == DEFAULT_LANE]
    done = [r for r in recs if r.get('fresh', True) and isinstance(r.get('outcome'), dict) and r['outcome'].get('netR') is not None]
    pend = [r for r in recs if r.get('fresh', True) and r.get('outcome') is None]
    done_all = [r for r in all_recs if r.get('fresh', True) and isinstance(r.get('outcome'), dict) and r['outcome'].get('netR') is not None]
    pend_all = [r for r in all_recs if r.get('fresh', True) and r.get('outcome') is None]
    by_state = {}
    for s in STATES + ('ALL',):
        rows = _order([r for r in done if s == 'ALL' or r.get('state') == s])
        blk = {name: _stats(rows if k is None else rows[-k:]) for name, k in WINDOWS}
        blk['pending'] = sum(1 for r in pend if s == 'ALL' or r.get('state') == s)
        blk['exits'] = {e: sum(1 for r in rows if r['outcome']['exit'] == e) for e in ('stop', 'time3', 'day5')}
        blk['hold5All'] = (lambda xs: dict(n=len(xs), meanR=round(float(np.mean(xs)), 3) if xs else None))([r['outcome']['hold5NetR'] for r in rows if r['outcome'].get('hold5NetR') is not None])
        by_state[s] = blk
    by_lane = {ln: _group_block([r for r in done_all if lane_of(r) == ln], sum(1 for r in pend_all if lane_of(r) == ln))
               for ln in sorted({lane_of(r) for r in all_recs if r.get('fresh', True)})}
    by_cell = {cl: _group_block([r for r in done_all if r.get('cell') == cl], sum(1 for r in pend_all if r.get('cell') == cl))
               for cl in sorted({r['cell'] for r in all_recs if r.get('fresh', True) and r.get('cell')})}
    curve = {}
    for s in STATES + ('ALL',):
        rows = _order([r for r in done if s == 'ALL' or r.get('state') == s]); pts = []
        for i in range(len(rows)):
            w = [r['outcome']['netR'] for r in rows[max(0, i - 19):i + 1]]
            pts.append([rows[i]['session'], round(float(np.mean(w)), 3), len(w)])
        curve[s] = pts[-CURVE_POINTS:]
    BRAKE_MIN_SESSIONS = 15
    s40 = by_state['STRIKE']['last40']
    strike40 = _order([r for r in done if r.get('state') == 'STRIKE'])[-BRAKE_WINDOW:]
    mean40 = float(np.mean([r['outcome']['netR'] for r in strike40])) if strike40 else None
    sessions40 = len({r['session'] for r in strike40})
    if s40['n'] >= BRAKE_MIN_N and sessions40 >= BRAKE_MIN_SESSIONS and mean40 < 0:
        brake = dict(strikeMultiplier=BRAKE_MULT, active=True,
                     reason=f"last {s40['n']} resolved STRIKE trades across {sessions40} sessions average {s40['meanR']:+.3f}R net")
    else:
        if s40['n'] >= BRAKE_MIN_N and sessions40 < BRAKE_MIN_SESSIONS:
            reason = f"only {sessions40} distinct sessions in STRIKE window (need {BRAKE_MIN_SESSIONS})"
        elif s40['n'] < BRAKE_MIN_N:
            reason = f"only {s40['n']} resolved STRIKE trades (need {BRAKE_MIN_N})"
        else:
            reason = f"last {s40['n']} STRIKE trades average {s40['meanR']:+.3f}R net"
        brake = dict(strikeMultiplier=1.0, active=False, reason=reason)
    brake.update(window=BRAKE_WINDOW, minTrades=BRAKE_MIN_N, minSessions=BRAKE_MIN_SESSIONS, n=s40['n'], sessions=sessions40, meanR=s40['meanR'])

    # Buy-stop scoring summary block (Item 2)
    bs_recs = [r for r in recs if r.get('fresh', True) and isinstance(r.get('outcome'), dict) and isinstance(r['outcome'].get('buyStop'), dict)]
    bs_done = [r for r in bs_recs if r['outcome']['buyStop'].get('netR') is not None]
    bs_not_filled = sum(1 for r in bs_recs if r['outcome']['buyStop'].get('void') and r['outcome']['buyStop'].get('reason') == 'not filled')
    bs_by_state = {}
    for s in STATES + ('ALL',):
        rows = _order([r for r in bs_done if s == 'ALL' or r.get('state') == s])
        blk = {}
        for name, k in WINDOWS:
            subset = rows if k is None else rows[-k:]
            rs = [r['outcome']['buyStop']['netR'] for r in subset]
            ses = len({r['session'] for r in subset})
            blk[name] = dict(n=len(rs), sessions=ses, meanR=round(float(np.mean(rs)), 3) if rs else None,
                             medianR=round(float(np.median(rs)), 3) if rs else None,
                             winPct=round(100.0 * float(np.mean([x > 0 for x in rs])), 1) if rs else None,
                             ci95=_boot_ci(rs, [r['session'] for r in subset]),
                             **{'from': subset[0]['session'] if subset else None, 'to': subset[-1]['session'] if subset else None})
        blk['notFilled'] = sum(1 for r in bs_recs if (s == 'ALL' or r.get('state') == s) and r['outcome']['buyStop'].get('reason') == 'not filled')
        bs_by_state[s] = blk
    buy_stop_block = dict(counted=len(bs_done), notFilled=bs_not_filled, byState=bs_by_state,
                          definition="Buy-stop fill mode: filled only if next session's high >= entry, entered at max(entry, next_open); else void='not filled'")

    sessions = sorted({r['session'] for r in recs})
    lanes_total = dict(records=len(all_recs), counted=len(done_all), pending=len(pend_all))
    by_mood = {m: _mood_block(done, pend, cal, m) for m in MC.MOODS + ('ALL', 'UNASSIGNED')}
    out = dict(asof=asof or (sessions[-1] if sessions else None), records=len(recs), counted=len(done), pending=len(pend),
               voided=sum(1 for r in recs if isinstance(r.get('outcome'), dict) and r['outcome'].get('void')),
               repeats=sum(1 for r in recs if not r.get('fresh', True)), firstSession=sessions[0] if sessions else None,
               byState=by_state, byMood=by_mood, byLane=by_lane, byCell=by_cell, lanesTotal=lanes_total, buyStop=buy_stop_block, curve=curve, brake=brake,
               definition=('Net R per trade after 0.10% buy + 0.15% sell; stop = 5-session low, day-3 close < +0.5R exits, else day-5 close; '
                           'only fresh entries (no entry in the same symbol in the previous 4 sessions) count; CI = date bootstrap, 2000 draws, seed 0'))
    if write:
        o = out_path or SUMMARY_PATH
        os.makedirs(os.path.dirname(os.path.abspath(o)), exist_ok=True)
        write_json_atomic(o, out, ensure_ascii=False, indent=1)
    return out


# ---------------------------------------------------------------- backfill (NOT run in phase 1)
def backfill(since: str, upto: str, frames=None, path: Optional[str] = None, etf=None, capital: Optional[float] = None, risk_pct: Optional[float] = None,
             resolve: bool = True) -> dict:
    """Replay regime + LP selection for every session in [since, upto] with the production code and append to the ledger (idempotent).
    Historic ASM/GSM/T2T lists are unavailable, so hazards are NOT checked (records say so via the snipes payload); the F&O list is today's."""
    import regime as RGM
    import snipes as SN
    import risk_profile as RP
    prof = RP.load()                                      # EGE W0: the selected risk profile (no hardcoded 150000 / 1.0 copy)
    capital = prof.capital if capital is None else capital
    risk_pct = prof.risk_pct if risk_pct is None else risk_pct
    if frames is None: frames = RGM.load_frames(upto, sessions=1000, refresh=False)
    p = RGM.panel(frames, upto=upto, etf=etf, max_rows=None)
    rows = {r['date']: r for r in RGM.series_from_panel(p)}
    pos = {d: i for i, d in enumerate(p.dates)}
    pth = path or LEDGER_PATH
    existing = read(pth); have = {_key(r) for r in existing}
    tracker = _Fresh(existing, pos); fno = SN.load_fno(); new = []; sessions = 0
    for t, d in enumerate(p.dates):
        if d < since or d > upto: continue
        res = SN.scan(p, t, rows[d], fno=fno, capital=capital, risk_pct=risk_pct, check_hazards=False)
        recs, _ = make_records(res, tracker)
        new += [r for r in recs if _key(r) not in have]; sessions += 1
    if new: _write(pth, existing + new)
    out = dict(sessions=sessions, added=len(new))
    if resolve: out.update(resolve_pending(frames, pth, upto=None))
    return out


# ---------------------------------------------------------------- CLI
def _patch_setups(setups_path: str, summary: dict) -> bool:
    """Put the fresh summary into setups.json (before stamping, so the file's _meta is written by stamp_all afterwards)."""
    if not os.path.exists(setups_path): return False
    d = json.load(open(setups_path, encoding='utf-8'))
    if d.get('session') != summary.get('asof'): return False
    d['ledgerSummary'] = summary
    write_json_atomic(setups_path, d, ensure_ascii=False, separators=(',', ':'))
    return True


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='W3 snipe ledger: append, resolve, summarise')
    ap.add_argument('--session'); ap.add_argument('--setups', default=SETUPS_PATH); ap.add_argument('--no-patch', action='store_true')
    ap.add_argument('--ledger', default=LEDGER_PATH); ap.add_argument('--summary', default=SUMMARY_PATH)
    ap.add_argument('--backfill', nargs=2, metavar=('SINCE', 'UPTO'))
    a = ap.parse_args(argv)
    import regime as RGM
    if a.backfill:
        res = backfill(a.backfill[0], a.backfill[1], path=a.ledger)
        summ = summarize(a.ledger, a.summary, asof=a.backfill[1])     # W3 fix: the backfill used to leave the summary file stale
        res.update(summary=dict(asof=summ['asof'], records=summ['records'], counted=summ['counted'], pending=summ['pending'], written=a.summary))
        print(json.dumps(res)); return 0
    if not a.session: ap.error('--session is required (or --backfill SINCE UPTO)')
    d = json.load(open(a.setups, encoding='utf-8'))
    if d.get('session') != a.session:
        print(f"setups.json is for {d.get('session')}, expected {a.session}", file=sys.stderr); return 1
    sn = d.get('snipes')
    if not isinstance(sn, dict):
        print('setups.json has no snipes block', file=sys.stderr); return 1
    frames = RGM.load_frames(a.session, sessions=40, refresh=False)          # read-only: the monitor step already brought the store current
    cal = [str(x)[:10] for x in frames['close'].index]
    added = append_session(sn, a.ledger, cal if a.session in cal else None)
    res = resolve_pending(frames, a.ledger)
    summ = summarize(a.ledger, a.summary, asof=a.session)
    patched = False if a.no_patch else _patch_setups(a.setups, summ)
    print(json.dumps(dict(session=a.session, append=added, resolve=res, brake=summ['brake'], strike40=summ['byState']['STRIKE']['last40'], patchedSetups=patched)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
