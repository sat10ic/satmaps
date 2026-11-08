"""DATA_BY_MOOD 2026-11-08: one mood per market session, so every ledger and study can be conditioned by it.

Mood (binding brief DATA_BY_MOOD_LEDGERS_2026-11-08.md):
  phase FLUSH                -> stormy   (FLUSH wins over the router)
  router EXPANDING           -> sunny
  router CHOPPY              -> bumpy
  anything else (UNKNOWN / UNKNOWN_WARMUP / no router) -> null (no mood; counted as unassigned)

Source: design/data/market_state_history_asof.jsonl (one row per session) plus tonight's live
state from web/public/data/market_state.json. Tonight overrides the history row for its session.
The small/mid state is not in the history file yet, so `basis` is `router` for every row.

A trade's mood is the mood of its entry session (snipe ledger `session`). A study event's mood is
the mood of its signal session.

Output: web/public/data/mood_calendar.json  (session -> mood, router, phase, basis).
CLI: python mood_calendar.py [--session YYYY-MM-DD] [--market-state PATH] [--history PATH] [--out PATH]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from typing import Optional

H_ = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H_); SAT = os.path.dirname(WEB)
if H_ not in sys.path: sys.path.insert(0, H_)
from atomic_io import write_json_atomic  # noqa: E402

HISTORY_PATH = os.path.join(SAT, 'design', 'data', 'market_state_history_asof.jsonl')
MARKET_STATE_PATH = os.path.join(WEB, 'public', 'data', 'market_state.json')
CALENDAR_PATH = os.path.join(WEB, 'public', 'data', 'mood_calendar.json')
PERSIST_SMALL_MID = False                       # append the live small/mid history row only when asked (see --persist-small-mid)
SCHEMA = 'satmaps.mood_calendar.v1'
MOODS = ('sunny', 'bumpy', 'stormy')
MIN_N = 20                                   # below this a cell is emitted with insufficient: true
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def mood_of(router: Optional[str], phase: Optional[str]) -> Optional[str]:
    """The mood rule. FLUSH phase is stormy whatever the router says; otherwise the router decides."""
    if phase == 'FLUSH': return 'stormy'
    if router == 'EXPANDING': return 'sunny'
    if router == 'CHOPPY': return 'bumpy'
    return None


def _router_of(obj) -> Optional[str]:
    """market_state.json holds router as an object {state: ...}; history holds a plain string."""
    if isinstance(obj, dict): obj = obj.get('state')
    if isinstance(obj, dict): obj = obj.get('value')            # market_state.json: router.state = {value: ...}
    return obj if isinstance(obj, str) and obj else None


def _phase_of(obj) -> Optional[str]:
    if isinstance(obj, dict): obj = obj.get('value')
    return obj if isinstance(obj, str) and obj else None


def _entry(session: str, router, phase, basis: str) -> dict:
    return dict(mood=mood_of(router, phase), router=router, phase=phase, basis=basis)


def read_history(path: Optional[str] = None) -> dict:
    """session -> entry, from the history jsonl. Missing file -> {}; a corrupt line raises (never silently skipped)."""
    p = path or HISTORY_PATH
    out: dict = {}
    if not os.path.exists(p): return out
    with open(p, encoding='utf-8') as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if not line: continue
            try:
                row = json.loads(line)
            except ValueError as e:
                raise ValueError(f'{p}:{n}: corrupt history line ({e})') from e
            s = row.get('session')
            if not s: continue
            out[s] = _entry(s, _router_of(row.get('router')), _phase_of(row.get('phase')), 'router')
    return out


def tonight_entry(market_state: Optional[dict]) -> Optional[tuple]:
    """(session, entry) from the live market_state payload, or None when it carries no router/session."""
    if not isinstance(market_state, dict): return None
    s = market_state.get('session')
    if not isinstance(s, str) or not s: return None
    return s, _entry(s, _router_of(market_state.get('router')), _phase_of(market_state.get('phase')), 'router')


def build(history: dict, tonight: Optional[tuple], asof_now: Optional[str] = None) -> dict:
    sessions = dict(history)
    if tonight: sessions[tonight[0]] = tonight[1]              # live state beats the history row for its session
    ordered = {k: sessions[k] for k in sorted(sessions)}
    counts = {m: sum(1 for v in ordered.values() if v['mood'] == m) for m in MOODS}
    counts['unassigned'] = sum(1 for v in ordered.values() if v['mood'] is None)
    return dict(
        schema=SCHEMA,
        asof=(tonight[0] if tonight else (max(ordered) if ordered else None)),
        generated=asof_now or dt.datetime.now(IST).isoformat(timespec='seconds'),
        rule='phase FLUSH -> stormy; router EXPANDING -> sunny; router CHOPPY -> bumpy; otherwise null',
        basis_note='basis=router for every session: the small/mid state is not in the history file yet (decision_strip.state.small_mid_state carries it tonight only)',
        history_sessions=len(history),
        tonight_session=tonight[0] if tonight else None,
        counts=counts,
        sessions=ordered,
    )


def load(path: Optional[str] = None) -> dict:
    p = path or CALENDAR_PATH
    if not os.path.exists(p): return {}
    with open(p, encoding='utf-8') as fh: return json.load(fh)


def mood_for(calendar: Optional[dict], session: Optional[str]) -> Optional[str]:
    """Mood of one session from a loaded calendar, or None when the session is not in it."""
    if not calendar or not session: return None
    e = (calendar.get('sessions') or {}).get(session)
    return e.get('mood') if isinstance(e, dict) else None


def _state_mood(state: Optional[str]) -> Optional[str]:
    """Router-only mood (no FLUSH rule): EXPANDING -> sunny, CHOPPY -> bumpy. Used for effective (small/mid) and large-cap moods."""
    return {'EXPANDING': 'sunny', 'CHOPPY': 'bumpy'}.get(state or '')


def tonight_block(session: str, router: Optional[str], phase: Optional[str], row: Optional[dict]) -> dict:
    """DATA_BY_MOOD round 2: tonight's mood (history rule, unchanged), effective (small/mid) mood and large-cap mood.
    The effective mood is the mood every lane's tonight cell reads. `row` is the persisted small/mid history row, if any."""
    small = row.get('small_mid_state') if isinstance(row, dict) else None
    eff_state = row.get('effective_state') if isinstance(row, dict) else None
    eff_mood = _state_mood(eff_state)
    large = _state_mood(router)
    note = (f"small and mid caps {eff_mood or 'unknown'} ({(eff_state or 'n/a').lower()}); "
            f"large caps {large or 'unknown'} ({(router or 'n/a').lower()})")
    return dict(session=session, mood=mood_of(router, phase), basis='router', large_cap_mood=large, effective_mood=eff_mood,
                small_mid_state=small, effective_state=eff_state,
                small_mid_basis=('computed live from market_state.json and the index feed; NOT appended to the history (opt-in --persist-small-mid)' if row else 'not available'),
                note=note)


def run(session: Optional[str] = None, market_state_path: Optional[str] = None, history_path: Optional[str] = None,
        out_path: Optional[str] = None, write: bool = True, persist: Optional[bool] = None) -> dict:
    global PERSIST_SMALL_MID
    if persist is not None: PERSIST_SMALL_MID = persist
    ms = None
    mp = market_state_path or MARKET_STATE_PATH
    if os.path.exists(mp):
        with open(mp, encoding='utf-8') as fh: ms = json.load(fh)
    tonight = tonight_entry(ms)
    if tonight and session and tonight[0] != session:
        tonight = None                                          # market_state is for another session: do not stamp it
    row = None
    if tonight and write:
        import market_state_history as MSH                      # lazy: heavy module, only the live append needs it
        res = MSH.append_live_row(tonight[0], ms, path=(history_path or MSH.HISTORY_PATH), write=PERSIST_SMALL_MID)
        row = res.get('row') if res.get('status') in ('appended', 'exists', 'computed') else None
    doc = build(read_history(history_path), tonight)
    if tonight:
        tb = tonight_block(tonight[0], tonight[1]['router'], tonight[1]['phase'], row)
        doc['tonight'] = tb
        doc['sessions'][tonight[0]]['effective_mood'] = tb['effective_mood']
        doc['sessions'][tonight[0]]['large_cap_mood'] = tb['large_cap_mood']
    if write:
        o = out_path or CALENDAR_PATH
        os.makedirs(os.path.dirname(os.path.abspath(o)), exist_ok=True)
        write_json_atomic(o, doc, ensure_ascii=False, indent=1)
    return doc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--session'); ap.add_argument('--market-state'); ap.add_argument('--history'); ap.add_argument('--out')
    ap.add_argument('--persist-small-mid', action='store_true', help='append the live small/mid row to the history file (off by default: regime_dynamics stored outputs must match the history)')
    a = ap.parse_args(argv)
    doc = run(a.session, a.market_state, a.history, a.out, persist=a.persist_small_mid)
    print(json.dumps(dict(asof=doc['asof'], sessions=len(doc['sessions']), counts=doc['counts'], tonight=doc['tonight_session'])))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
