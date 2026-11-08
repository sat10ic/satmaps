"""W6.2 loss-limit governor (design/EDGE_ENGINE_DESIGN_2026-10-26.md section 15, pillar "Risk").

The owner's risk lines (config/risk.json, owner-set, PROVISIONAL): daily -2%, weekly -4%, monthly -8%, account -15% from its peak.
When one is hit the state is LOCKED: no new entries, snipes must show STALK instead of ACT, and the message says why and when it resets.

HOW THE NUMBERS ARE BUILT (from trades.jsonl + open P&L, nothing else):
  equity[d] = capital + realised P&L up to d + open P&L at the close of d.     Replayed session by session from the trade log.
  * A BUY adds to an average-cost lot; a SELL realises (sell price - average cost) x qty, or the trade's own realised_pnl when the log gives it.
  * A position the log has no BUY for (typed by hand, imported from Zerodha, bought before the log began) gets a SYNTHETIC opening lot at its
    avg_price on its entry_date, so open P&L is never lost. The result says so.
  * Open P&L is marked at the bhavcopy close of each session (carried forward over a missing print). Charges and taxes are NOT modelled
    (P&L is gross of brokerage); a limit therefore trips slightly later than the true account would. Unverified: the owner's real charges.
  * The period P&L is equity[asof] minus equity at the close of the session before the period began (day / ISO week / calendar month).
    The percentage is of THAT starting equity. Account drawdown is equity[asof] against the highest equity seen in the replay window
    (or config account_peak_override); a short log therefore under-states the true peak.

LOCK RESET (provisional, written so it reads plainly):
  daily    unlocks at the next session's open (09:15 IST)     weekly   unlocks at the first session of the next week
  monthly  unlocks at the first session of the next month     account  does NOT auto-reset: the owner sets account_peak_override in
                                                              config/risk.json (a conscious reset) or equity recovers above the line

WIRING (later): `from risk_limits import is_locked` then `if is_locked(for_session=plan_session): status = 'STALK'`.
is_locked() reads design/data/positions/risk_state.json (written by run()), never recomputes, and costs one small file read.
A missing or unreadable state file means "no information", which is NOT a lock (there is nothing to measure); lock_status() says so.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import sys
from typing import Optional

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import w6_common as C  # noqa: E402

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
OPEN_HHMM = (9, 15)
SYNTH_NOTE = 'opening lot synthesised from positions (no BUY in the trade log)'


def _open_dt(session: str) -> dt.datetime:
    d = dt.date.fromisoformat(session[:10])
    return dt.datetime(d.year, d.month, d.day, OPEN_HHMM[0], OPEN_HHMM[1], tzinfo=IST)


def _trade_fields(t) -> dict:
    if isinstance(t, dict):
        return t
    return t.to_dict() if hasattr(t, 'to_dict') else dict(t.__dict__)


def _pos_fields(p) -> dict:
    return p if isinstance(p, dict) else (p.to_dict() if hasattr(p, 'to_dict') else dict(p.__dict__))


# ---------------------------------------------------------------- the equity replay
def replay(trades, positions, marks: dict, sessions: list, capital: float) -> dict:
    """Session-by-session equity. marks[sym][date] = close; sessions = ascending session dates (the last one is the as-of session).
    Returns dict(equity={date: x}, realised={date: cum}, day_realised={date: x}, notes=[...], synthetic=[sym...], opened={date: [sym...]})."""
    notes, synthetic = [], []
    tr = sorted((_trade_fields(t) for t in trades), key=lambda t: t['date'])
    held = {}                                    # sym -> [qty, avg]
    net = {}
    for t in tr:
        net[t['symbol']] = net.get(t['symbol'], 0.0) + (t['qty'] if t['side'] == 'BUY' else -t['qty'])
    synth = []                                   # (date, sym, qty, avg)
    for p in (_pos_fields(x) for x in positions):
        cur = max(net.get(p['symbol'], 0.0), 0.0)
        miss = p['qty'] - cur
        if miss > 1e-9:
            synth.append((p.get('entry_date') or sessions[0], p['symbol'], miss, p['avg_price']))
            synthetic.append(p['symbol'])
            notes.append(f"{p['symbol']}: {SYNTH_NOTE} ({miss:g} @ {p['avg_price']:g})" + ('' if p.get('entry_date') else ', no entry_date: dated at the start of the window'))
    events = {}
    for d, s, q, a in synth:
        events.setdefault(d, []).append(dict(date=d, symbol=s, side='BUY', qty=q, price=a, realised_pnl=None, _synth=True))
    for t in tr:
        events.setdefault(t['date'], []).append(t)
    first_ev = min(events) if events else None
    start = sessions[0]
    if first_ev and first_ev < start:
        notes.append(f'trades before {start} are outside the loaded sessions; they are applied on {start}')
    sess_set = set(sessions)
    # route each event date to the first session on or after it
    routed = {}
    for d, evs in events.items():
        tgt = d if d in sess_set else next((s for s in sessions if s >= d), None)
        if d < start:
            tgt = start
        if tgt is None:
            notes.append(f'{len(evs)} trade(s) dated {d} fall after the as-of session {sessions[-1]} and are ignored')
            continue
        routed.setdefault(tgt, []).extend(evs)
    equity, real_cum, day_real, opened = {}, {}, {}, {}
    realised, last_close = 0.0, {}
    for d in sessions:
        dr = 0.0
        for t in routed.get(d, []):
            sym, q, px = t['symbol'], float(t['qty']), float(t['price'])
            h = held.setdefault(sym, [0.0, 0.0])
            if t['side'] == 'BUY':
                if h[0] <= 1e-12:
                    opened.setdefault(d, []).append(sym)
                h[1] = (h[0] * h[1] + q * px) / (h[0] + q)
                h[0] += q
            else:
                sq = min(q, h[0])
                if t.get('realised_pnl') is not None:
                    pnl = float(t['realised_pnl'])
                elif sq > 1e-12:
                    pnl = (px - h[1]) * sq
                else:
                    pnl = 0.0
                    notes.append(f"{sym}: SELL on {t['date']} with no known buy and no realised_pnl - counted as 0")
                if q > h[0] + 1e-9 and sq > 0:
                    notes.append(f"{sym}: SELL of {q:g} on {t['date']} is more than the {h[0]:g} held - the excess is ignored")
                h[0] -= sq
                dr += pnl
        realised += dr
        unreal = 0.0
        for sym, (q, a) in held.items():
            if q <= 1e-12:
                continue
            c = (marks.get(sym) or {}).get(d)
            if c is not None:
                last_close[sym] = c
            c = last_close.get(sym)
            if c is None:
                if (sym, 'nomark') not in last_close:
                    notes.append(f'{sym}: no close price found - open P&L counted as 0')
                    last_close[(sym, 'nomark')] = True
                c = a
            unreal += q * (c - a)
        equity[d] = capital + realised + unreal
        real_cum[d] = realised
        day_real[d] = dr
    return dict(equity=equity, realised=real_cum, day_realised=day_real, notes=notes, synthetic=synthetic, opened=opened, held=held)


# ---------------------------------------------------------------- periods and limits
def _equity_before(equity: dict, sessions: list, first_session_of_period: str, capital: float) -> float:
    """Equity at the close of the last session strictly before the period began (capital when the window starts inside the period)."""
    prev = [s for s in sessions if s < first_session_of_period]
    return equity[prev[-1]] if prev else capital


def compute(trades, positions, marks: dict, sessions: list, asof: str, cfg: Optional[dict] = None) -> dict:
    """The governor's whole answer for the as-of session. Pure: no file is read or written."""
    cfg = cfg or C.load_risk_config()
    capital = float(cfg['capital'])
    lim = cfg['limits']
    sessions = [s for s in sessions if s <= asof]
    out = dict(asof=asof, capital=capital, status=C.PROVISIONAL, config=cfg.get('_source'), profile=cfg.get('risk_profile'),
               limits={k: lim[k] for k in ('daily_pct', 'weekly_pct', 'monthly_pct', 'account_from_peak_pct')})
    if not sessions or sessions[-1] != asof:
        out.update(state='UNKNOWN', reason=f'no price session for {asof}; the governor cannot mark open positions', locks=[], pnl={})
        return out
    rp = replay(trades, positions, marks, sessions, capital)
    eq = rp['equity']
    known = set(sessions)
    now_eq = eq[asof]
    wk0 = C.first_session_on_or_after(C.week_start(asof), known)[0]
    mo0 = C.first_session_on_or_after(C.month_start(asof), known)[0]
    bases = {'day': _equity_before(eq, sessions, asof, capital), 'week': _equity_before(eq, sessions, wk0, capital),
             'month': _equity_before(eq, sessions, mo0, capital)}
    pnl = {}
    for k, base in bases.items():
        d = now_eq - base
        pnl[k] = dict(pnl_rs=round(d, 2), pct=round(100.0 * d / base, 2) if base else None, start_equity=round(base, 2))
    peak = cfg.get('account_peak_override')
    peak_src = 'config account_peak_override' if peak else 'highest equity in the replay window'
    peak = float(peak) if peak else max([capital] + list(eq.values()))
    dd = 100.0 * (now_eq - peak) / peak if peak else None
    pnl['account'] = dict(equity=round(now_eq, 2), peak=round(peak, 2), peak_source=peak_src, drawdown_pct=round(dd, 2) if dd is not None else None,
                          pnl_rs=round(now_eq - capital, 2))
    wf = float(cfg.get('warn_fraction', 0.75))
    checks = [('daily', 'day', lim['daily_pct']), ('weekly', 'week', lim['weekly_pct']), ('monthly', 'month', lim['monthly_pct']),
              ('account', 'account', lim['account_from_peak_pct'])]
    locks, warns = [], []
    for name, key, limit in checks:
        v = pnl[key]['drawdown_pct'] if key == 'account' else pnl[key]['pct']
        pnl[key]['limit_pct'] = limit
        if v is None:
            continue
        pnl[key]['hit'] = v <= limit
        pnl[key]['used_fraction'] = round(v / limit, 2) if limit else None
        if v <= limit:
            locks.append(_lock(name, key, v, limit, pnl[key], asof, known, cfg))
        elif v <= wf * limit:
            warns.append(f"{name} loss is {abs(v):.1f}% against a {abs(limit):.1f}% limit ({100 * v / limit:.0f}% used)")
    # capacity (sizing governors from section 15; these block new entries but are not loss locks)
    n_open = sum(1 for (q, _a) in rp['held'].values() if q > 1e-9)
    heat = 0.0
    for p in (_pos_fields(x) for x in positions):
        c = (marks.get(p['symbol']) or {}).get(asof)
        stop = p.get('planned_stop')
        if c is not None and stop:
            heat += max(0.0, c - stop) * p['qty']
    heat_pct = 100.0 * heat / capital if capital else None
    cap = dict(open_positions=n_open, max_positions=cfg['max_positions'], slots_free=max(0, cfg['max_positions'] - n_open),
               open_risk_rs=round(heat, 2), open_risk_pct=round(heat_pct, 2) if heat_pct is not None else None, heat_limit_pct=cfg['heat_pct'],
               heat_ok=heat_pct is not None and heat_pct <= cfg['heat_pct'], risk_per_trade_pct=cfg['risk_per_trade_pct'],
               risk_per_trade_rs=round(capital * cfg['risk_per_trade_pct'] / 100.0, 2))
    state = 'LOCKED' if locks else ('WARN' if warns else 'OK')
    reset = None
    if locks:
        timed = [l['reset_at'] for l in locks if l.get('reset_at')]
        reset = max(timed) if timed and not any(l.get('manual_reset') for l in locks) else None
    out.update(state=state, pnl=pnl, locks=locks, warnings=warns, capacity=cap, reset_at=reset,
               manual_reset=any(l.get('manual_reset') for l in locks), snipe_status='STALK' if locks else 'ACT-ALLOWED',
               reason=' '.join(l['message'] for l in locks) if locks else (('Close to a limit: ' + '; '.join(warns) + '.') if warns else 'All loss limits are clear.'),
               notes=rp['notes'], synthetic_lots=rp['synthetic'])
    return out


def _lock(name: str, key: str, v: float, limit: float, p: dict, asof: str, known: set, cfg: dict) -> dict:
    cap = cfg['capital']
    if name == 'daily':
        nxt = C.next_session(asof, 1, known)[0]
        reset, manual, when = _open_dt(nxt).isoformat(), False, f'the open of {_nice(nxt)}'
        msg = (f"Daily loss limit hit: {C.rs(p['pnl_rs'])} today ({v:+.1f}% of {C.rs(p['start_equity'])}) against your {limit:+.1f}% limit. "
               f"No new entries today; snipes show STALK. Resets at {when}.")
    elif name == 'weekly':
        nxt = C.next_week_first_session(asof, known)
        reset, manual, when = _open_dt(nxt).isoformat(), False, f'the open of {_nice(nxt)}'
        msg = (f"Weekly loss limit hit: {C.rs(p['pnl_rs'])} this week ({v:+.1f}%) against your {limit:+.1f}% limit. "
               f"No new entries until next week; snipes show STALK. Resets at {when}.")
    elif name == 'monthly':
        nxt = C.next_month_first_session(asof, known)
        reset, manual, when = _open_dt(nxt).isoformat(), False, f'the open of {_nice(nxt)}'
        msg = (f"Monthly loss limit hit: {C.rs(p['pnl_rs'])} this month ({v:+.1f}%) against your {limit:+.1f}% limit. "
               f"No new entries until next month; snipes show STALK. Resets at {when}.")
    else:
        reset, manual = None, True
        msg = (f"Account limit hit: equity {C.rs(p['equity'])} is {abs(v):.1f}% below its peak {C.rs(p['peak'])} (limit {limit:+.1f}%). "
               f"No new entries; snipes show STALK. This does not reset by itself: review the account, then set account_peak_override in config/risk.json "
               f"(or equity must recover above the line).")
    return dict(limit=name, value_pct=round(v, 2), limit_pct=limit, message=msg, reset_at=reset, manual_reset=manual)


def _nice(session: str) -> str:
    d = dt.date.fromisoformat(session)
    return d.strftime('%a %d-%b').replace(' 0', ' ')


# ---------------------------------------------------------------- persisted state + the wiring hook
def lock_status(state_path: Optional[str] = None) -> dict:
    """The persisted governor state, as is: dict(state, locks, reset_at, asof, found). found=False when no state file exists."""
    st = C.load_json(state_path or C.RISK_STATE, None)
    if not isinstance(st, dict) or 'state' not in st:
        return dict(found=False, state='UNKNOWN', locks=[], reason='no risk state yet (risk_limits.py has not run); nothing is locked on no information')
    return dict(found=True, **{k: st.get(k) for k in ('state', 'locks', 'reset_at', 'asof', 'reason', 'manual_reset', 'computed_at')})


def is_locked(for_session: Optional[str] = None, at: Optional[dt.datetime] = None, state_path: Optional[str] = None) -> bool:
    """True when a loss limit is still in force. for_session='YYYY-MM-DD' asks "is it locked at the open of that session?" (the right question for a
    nightly plan: a daily lock has expired by tomorrow's open; weekly / monthly / account locks may not have). Otherwise `at` (default now, IST).
    A lock with no automatic reset (the account limit) stays True until the state file changes."""
    st = lock_status(state_path)
    if not st['found'] or st['state'] != 'LOCKED':
        return False
    when = _open_dt(for_session) if for_session else (at or dt.datetime.now(IST))
    if when.tzinfo is None:
        when = when.replace(tzinfo=IST)
    for l in st.get('locks') or []:
        if l.get('manual_reset') or not l.get('reset_at'):
            return True
        if when <= dt.datetime.fromisoformat(l['reset_at']):
            return True
    return False


def lock_reason(for_session: Optional[str] = None, at: Optional[dt.datetime] = None, state_path: Optional[str] = None) -> Optional[str]:
    """The plain-English reason while locked, else None."""
    if not is_locked(for_session, at, state_path):
        return None
    st = lock_status(state_path)
    return ' '.join(l['message'] for l in st.get('locks') or [])


# ---------------------------------------------------------------- run (files in, state out)
def run(asof: Optional[str] = None, positions=None, trades=None, ctx=None, cfg: Optional[dict] = None, state_path: Optional[str] = None,
        write: bool = True, positions_path: Optional[str] = None, trades_path: Optional[str] = None, dhan: str = 'off') -> dict:
    """Compute from the files and persist the state. `ctx` = a w4c_common.Ctx (bars for the marks); loaded here when not given and needed."""
    import positions as P
    cfg = cfg or C.load_risk_config()
    if positions is None:
        positions = P.load_positions(positions_path, dhan=dhan)
    if trades is None:
        trades, _w = P.load_trades(trades_path)
    syms = {t.symbol for t in trades} | {p.symbol for p in positions}
    if ctx is None and syms:
        import w4c_common as W
        ctx = W.load_ctx(asof)
    marks = {}
    if ctx is not None:
        asof = asof or ctx.session
        sessions = [d for d in ctx.dates if d <= asof]
        for s in syms:
            sd = ctx.S.get(s)
            if sd is None:
                continue
            marks[s] = {ctx.dates[k]: b.c for k, b in enumerate(sd.bars) if b is not None and b.c}
    else:                                   # nothing to mark: no trades and no positions
        if asof is None:
            import bhav_store as BS
            ss = BS.sessions()
            asof = ss[-1][0] if ss else None
        if asof is None:
            raise RuntimeError('no bhavcopy sessions found')
        sessions = [asof]
    doc = compute(trades, positions, marks, sessions, asof, cfg)
    doc['computed_at'] = C.now_iso()
    missing = sorted(s for s in syms if s not in marks)
    if missing:
        doc.setdefault('notes', []).append('no bhavcopy bars for: ' + ', '.join(missing) + ' (open P&L for them counted as 0)')
    doc['persisted'] = False
    if write:
        prev = C.load_json(state_path or C.RISK_STATE, None)
        if isinstance(prev, dict) and prev.get('asof') and prev['asof'] > asof:
            doc.setdefault('notes', []).append(f"replay of {asof}: the saved state for {prev['asof']} was left untouched")
        else:
            doc['persisted'] = True
            C.write_json(state_path or C.RISK_STATE, doc)
    return doc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='W6.2 loss-limit governor')
    ap.add_argument('--asof'); ap.add_argument('--positions'); ap.add_argument('--trades'); ap.add_argument('--config')
    ap.add_argument('--state-out', help='where to write risk_state.json (default design/data/positions/risk_state.json)')
    ap.add_argument('--dhan', choices=('auto', 'off'), default='off')
    ap.add_argument('--no-write', action='store_true')
    ap.add_argument('--is-locked', action='store_true', help='print the persisted lock state and exit')
    a = ap.parse_args(argv)
    import json
    if a.is_locked:
        print(json.dumps(dict(locked=is_locked(state_path=a.state_out), **lock_status(a.state_out)), indent=1))
        return 0
    cfg = C.load_risk_config(a.config) if a.config else None
    doc = run(a.asof, positions_path=a.positions, trades_path=a.trades, cfg=cfg, state_path=a.state_out, write=not a.no_write, dhan=a.dhan)
    print(json.dumps({k: doc.get(k) for k in ('asof', 'state', 'reason', 'snipe_status', 'reset_at', 'pnl', 'capacity', 'notes')}, indent=1, default=str))
    return 0


if __name__ == '__main__':
    sys.exit(main())
