"""W6.3 execution guardrails: one hard rule per verified leak of the owner's own record (420-trade broker audit; design section 15, pillar "Execution").

  leak                                          rule here                                                                  provisional number
  late exits (86 of them, about -Rs 4,381;      same-day EXIT nag list, escalated to LATE when the name is still held       nag again after 1 session
    one unmanaged -91% position)                 the next session; a position with no stop is flagged
  over-trading (~7 a week, 64 same-day          daily and weekly cap on NEW entries; same-day round trips are counted        3 a day, 8 a week
    round trips)
  revenge re-entries (27)                       cooldown after a stop-out: no new BUY in that name for N sessions unless      3 sessions
                                                the copilot's RE_ENTER signal fires for it
  micro-sizing                                  warning when a ticket (qty x avg price) is under the floor                    Rs 10,000

Every number comes from config/risk.json ("guardrails" block) and is PROVISIONAL. Output is plain words ("nags") plus the structured facts behind them.

DECISIONS INPUT (from copilot.py), per symbol: {"state": "EXIT"|..., "headline": str, "exit_nag": {"today": bool, "text": str} | None, "reentry_signal": bool}.
Without decisions the trade cap, cooldown and size checks still work; the EXIT nag list is then empty and says why.

Trade definition: a "trade" is a NEW ENTRY, a BUY that opens a position from flat (adding to a position is not a new trade). The log is the only source.
"""
from __future__ import annotations

import datetime as dt
import os
import sys
from typing import Optional

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import w6_common as C  # noqa: E402

STOP_TAGS = ('stop', 'stopped', 'stop_out', 'stopout', 'sl', 'stoploss', 'stop_loss')


def _tf(t) -> dict:
    if isinstance(t, dict):
        return t
    return t.to_dict() if hasattr(t, 'to_dict') else dict(t.__dict__)


# ---------------------------------------------------------------- trade-log analysis
def analyse_log(trades) -> dict:
    """Walk the log once. Returns entries [(date, symbol)], exits [dict(date, symbol, qty, price, pnl, pnl_known, full, stop_out)],
    round_trips [(date, symbol)] (BUY and SELL of one name on one day) and entry_dates {symbol: last entry date}."""
    held, entries, exits, last_entry = {}, [], [], {}
    for t in sorted((_tf(x) for x in trades), key=lambda x: x['date']):
        sym, q, px = t['symbol'], float(t['qty']), float(t['price'])
        h = held.setdefault(sym, [0.0, 0.0])
        if t['side'] == 'BUY':
            if h[0] <= 1e-12:
                entries.append((t['date'], sym)); last_entry[sym] = t['date']
            h[1] = (h[0] * h[1] + q * px) / (h[0] + q)
            h[0] += q
        else:
            sq = min(q, h[0])
            known = t.get('realised_pnl') is not None or sq > 1e-12
            pnl = float(t['realised_pnl']) if t.get('realised_pnl') is not None else ((px - h[1]) * sq if sq > 1e-12 else None)
            h[0] -= sq
            full = h[0] <= 1e-9
            tag = (t.get('tag') or '').lower()
            stop_out = bool(tag in STOP_TAGS or (full and pnl is not None and pnl < 0))
            exits.append(dict(date=t['date'], symbol=sym, qty=q, price=px, pnl=pnl, pnl_known=known, full=full, stop_out=stop_out, tag=tag or None))
    rt = sorted({(d, s) for d, s in entries for e in exits if e['date'] == d and e['symbol'] == s})
    return dict(entries=entries, exits=exits, round_trips=rt, last_entry=last_entry)


# ---------------------------------------------------------------- the three rule families
def trade_caps(log: dict, asof: str, cfg: dict, known: Optional[set] = None) -> dict:
    g = cfg['guardrails']
    day_cap, wk_cap = int(g['max_trades_per_day']), int(g['max_trades_per_week'])
    wk0 = C.week_start(asof)
    today = sum(1 for d, _s in log['entries'] if d == asof)
    week = sum(1 for d, _s in log['entries'] if wk0 <= d <= asof)
    nxt = C.next_session(asof, 1, known)[0]
    same_week = C.week_start(nxt) == wk0
    week_left_next = max(0, wk_cap - week) if same_week else wk_cap
    left_next = min(day_cap, week_left_next)
    rt_today = sum(1 for d, _s in log['round_trips'] if d == asof)
    rt_30d = sum(1 for d, _s in log['round_trips'] if d >= (dt.date.fromisoformat(asof) - dt.timedelta(days=30)).isoformat())
    msg = None
    if today >= day_cap:
        msg = f'You have made {today} new entries today (cap {day_cap}). No more today.'
    elif week >= wk_cap:
        msg = f'You have made {week} new entries this week (cap {wk_cap}). No more until {C.nice(C.next_week_first_session(asof, known))}.'
    elif left_next == 0:
        msg = f'No new entries left for {C.nice(nxt)}: {week} this week against a cap of {wk_cap}.'
    return dict(today=dict(count=today, cap=day_cap, hit=today >= day_cap), week=dict(count=week, cap=wk_cap, hit=week >= wk_cap, week_start=wk0),
                entries_left_next_session=left_next, next_session=nxt, entries_blocked=left_next == 0 or today >= day_cap,
                same_day_round_trips_today=rt_today, same_day_round_trips_30d=rt_30d, message=msg)


def cooldowns(log: dict, asof: str, cfg: dict, reentry_signals: set, known: Optional[set] = None) -> dict:
    """Active cooldowns after stop-outs, and the revenge re-entries the log already shows (a BUY inside a cooldown, no signal then)."""
    n = int(cfg['guardrails']['reentry_cooldown_sessions'])
    nxt = C.next_session(asof, 1, known)[0]
    active, seen = [], {}
    for e in log['exits']:
        if e['stop_out'] and e['full']:
            seen[e['symbol']] = e                         # latest stop-out per name
    for sym, e in seen.items():
        until = C.next_session(e['date'], n, known)[0]
        sig = sym in reentry_signals
        # Fable §1.5 / RB_LANES: strict cooldown option closes cooldown bypass
        strict = bool((cfg.get('guardrails') or {}).get('strict_cooldown', False))
        live = nxt <= until and (not sig or strict)
        if nxt <= until or sig:
            msg = (f"{sym} was stopped out on {C.nice(e['date'])}. No new buy in it until after {C.nice(until)} "
                   + ('(re-entry cooldown strictly enforced; reclaim cannot bypass).' if (sig and strict) else
                      ('- but a RE-ENTER signal has fired, so the cooldown is lifted.' if sig else '(a re-entry needs a RE-ENTER signal).')))
            active.append(dict(symbol=sym, stopped_out_on=e['date'], blocked_through=until, active=live, released_by_reenter_signal=sig and not strict,
                               message=msg))
    revenge = []
    for d, sym in log['entries']:
        for e in log['exits']:
            if e['symbol'] == sym and e['stop_out'] and e['full'] and e['date'] < d <= C.next_session(e['date'], n, known)[0]:
                revenge.append(dict(symbol=sym, stopped_out_on=e['date'], bought_again_on=d))
    return dict(cooldown_sessions=n, active=active, past_revenge_reentries=revenge)


def cooldown_symbols(trades, asof: str, cfg: dict, known: Optional[set] = None) -> set:
    """Symbols whose re-entry cooldown is in force on `asof` with NO reclaim signal lifting it (RB_LANES 2.9). The copilot's ADD_BACK / RE_ENTER
    gate reads this, so a reclaim cannot bypass the cooldown; the signal-lift above stays as the guardrails' own display."""
    log = analyse_log(trades)
    return {c['symbol'] for c in cooldowns(log, asof, cfg, set(), known)['active'] if c['active']}


def size_floor(positions, cfg: dict) -> list:
    floor = float(cfg['guardrails']['min_ticket_rs'])
    out = []
    for p in (_tf(x) for x in positions):
        ticket = p['qty'] * p['avg_price']
        if ticket < floor:
            out.append(dict(symbol=p['symbol'], ticket_rs=round(ticket, 2), floor_rs=floor,
                            message=(f"{p['symbol']}: the ticket is {C.rs(ticket)}, under your {C.rs(floor)} floor. A position this small cannot pay for the "
                                     f"attention or the costs it takes; size it to plan or skip it.")))
    return out


def check_size(symbol: str, qty: float, price: float, cfg: Optional[dict] = None) -> Optional[str]:
    """Pre-trade check for later wiring: the warning text when qty x price is under the floor, else None."""
    cfg = cfg or C.load_risk_config()
    floor = float(cfg['guardrails']['min_ticket_rs'])
    t = qty * price
    return None if t >= floor else f"{symbol}: a {C.rs(t)} ticket is under your {C.rs(floor)} floor."


def exit_nags(positions, decisions: Optional[dict], asof: str, cfg: dict, nag_state: Optional[dict], known: Optional[set] = None):
    """(nags, new_nag_state). A name with an EXIT (or distribution) decision is nagged TODAY; if it was already nagged on an earlier session and is
    still held it is LATE (the owner's 86-late-exits leak). The state remembers the first nag session per name; names no longer nagged are dropped."""
    esc = int(cfg['guardrails'].get('late_exit_escalate_after_sessions', 1))
    old = dict((nag_state or {}).get('first_nag') or {})
    new, out = {}, []
    if decisions is None:
        return [], dict(first_nag={})
    held = {_tf(p)['symbol'] for p in positions}
    for sym in sorted(decisions):
        d = decisions[sym] or {}
        if sym not in held:
            continue
        en = d.get('exit_nag') or {}
        if d.get('state') == 'EXIT' or en.get('today'):
            first = old.get(sym) or asof
            new[sym] = first
            late = C.sessions_between(first, asof, known) if first < asof else 0
            why = en.get('text') or d.get('headline') or 'its exit rule fired'
            if late >= esc:
                out.append(dict(symbol=sym, severity='LATE', first_flagged=first, sessions_overdue=late,
                                text=f"LATE EXIT {sym}: flagged on {C.nice(first)}, {late} session(s) ago, and still held. {why} This is the late-exit pattern. Sell now."))
            else:
                out.append(dict(symbol=sym, severity='TODAY', first_flagged=first, sessions_overdue=0, text=f"EXIT {sym} today. {why}"))
    return out, dict(first_nag=new)


def no_stop_nags(positions) -> list:
    return [dict(symbol=_tf(p)['symbol'], text=f"{_tf(p)['symbol']} has no planned stop on file. An unmanaged position is how the -91% loss happened: add its stop to positions.json.")
            for p in positions if not _tf(p).get('planned_stop')]


# ---------------------------------------------------------------- everything
def evaluate(positions, trades, decisions: Optional[dict], asof: str, cfg: Optional[dict] = None, nag_state: Optional[dict] = None,
             known: Optional[set] = None, lock: Optional[dict] = None) -> tuple:
    """(guardrails doc, new nag_state). `lock` = risk_limits.compute(...) output, so a lock shows up in the same nag list."""
    cfg = cfg or C.load_risk_config()
    log = analyse_log(trades)
    signals = {s for s, d in (decisions or {}).items() if (d or {}).get('reentry_signal')}
    caps = trade_caps(log, asof, cfg, known)
    cd = cooldowns(log, asof, cfg, signals, known)
    sf = size_floor(positions, cfg)
    en, new_state = exit_nags(positions, decisions, asof, cfg, nag_state, known)
    ns = no_stop_nags(positions)
    nags = [x['text'] for x in en]
    if lock and lock.get('state') == 'LOCKED':
        nags.append('LOCKED: ' + lock.get('reason', 'a loss limit is in force') + '')
    if caps['message']:
        nags.append(caps['message'])
    nags += [c['message'] for c in cd['active'] if c['active']]
    nags += [s['message'] for s in sf]
    nags += [x['text'] for x in ns]
    doc = dict(asof=asof, status=C.PROVISIONAL, config=cfg.get('_source'), trade_caps=caps, cooldown=cd, size_floor=sf, exit_nags=en, no_stop=ns,
               nags=nags, exit_nag_note=None if decisions is not None else 'no copilot decisions were supplied, so the EXIT nag list is empty')
    return doc, new_state


def entry_check(symbol: str, qty: float, price: float, asof: str, trades, cfg: Optional[dict] = None, lock: Optional[dict] = None,
                reentry_signals: Optional[set] = None, known: Optional[set] = None) -> dict:
    """Pre-trade gate for later wiring into snipes: dict(ok, reasons[]). Checks the loss lock, the trade cap, the cooldown and the size floor."""
    cfg = cfg or C.load_risk_config()
    log = analyse_log(trades)
    reasons = []
    if lock and lock.get('state') == 'LOCKED':
        reasons.append(lock.get('reason', 'a loss limit is in force'))
    caps = trade_caps(log, asof, cfg, known)
    if caps['entries_blocked']:
        reasons.append(caps['message'] or 'the trade cap is reached')
    for c in cooldowns(log, asof, cfg, reentry_signals or set(), known)['active']:
        if c['symbol'] == symbol and c['active']:
            reasons.append(c['message'])
    w = check_size(symbol, qty, price, cfg)
    if w:
        reasons.append(w)
    return dict(ok=not reasons, reasons=reasons)
