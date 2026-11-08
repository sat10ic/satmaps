"""Shared plumbing for the W6 modules (positions.py, copilot.py, risk_limits.py, guardrails.py).

Light on purpose: stdlib only, no pandas / numpy / bhavcopy import, so risk_limits.is_locked() stays cheap enough to be called from snipes.

  * paths                      one place for design/data/positions/*, config/risk.json and the web outputs
  * JSON / JSONL IO            atomic writes, tolerant reads (a corrupt line is counted, never fatal)
  * NSE trading calendar       the bhavcopy session list when the caller has it (authoritative for the past), else nse_holidays.json
                               (a year missing from the holiday file falls back to weekdays and says so)
  * risk config                config/risk.json with built-in defaults (every number PROVISIONAL, owner-set)
  * money wording              Indian digit grouping for rupee amounts in plain-English reasons

Every threshold in W6 is PROVISIONAL and untested (design/EDGE_ENGINE_DESIGN_2026-10-26.md sections 14.6 and 10 own the tests).
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import sys
from typing import Optional

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import atomic_io  # noqa: E402  shared atomic writer (RB_OPS 5)
import risk_profile as _PROFILE  # noqa: E402  web/tools/risk_profile.py (EGE W0): the one source of the risk defaults and the selected risk profile
WEB = os.path.dirname(HERE)
SAT = os.path.dirname(WEB)
KG = os.path.dirname(SAT)
DATA_DIR = os.path.join(WEB, 'public', 'data')
FEEDS_DIR = os.path.join(SAT, 'design', 'data', 'feeds')
POS_DIR = os.path.join(SAT, 'design', 'data', 'positions')
POSITIONS_JSON = os.path.join(POS_DIR, 'positions.json')
TRADES_JSONL = os.path.join(POS_DIR, 'trades.jsonl')
COPILOT_STATE = os.path.join(POS_DIR, 'copilot_state.json')
RISK_STATE = os.path.join(POS_DIR, 'risk_state.json')
RISK_CONFIG = os.path.join(SAT, 'config', 'risk.json')
OUT_COPILOT = os.path.join(DATA_DIR, 'positions_copilot.json')
OUT_POS_ALERTS = os.path.join(DATA_DIR, 'position_alerts.json')
ALERTS_JSON = os.path.join(DATA_DIR, 'alerts.json')
HOLIDAYS = os.path.join(HERE, 'nse_holidays.json')
ENV_PATH = os.path.join(KG, '.env')

PROVISIONAL = 'PROVISIONAL - untested (design/EDGE_ENGINE_DESIGN_2026-10-26.md sections 14-15; tests T39-T44 own the numbers)'


# ---------------------------------------------------------------- JSON IO
def load_json(path: str, default=None):
    try:
        with open(path, encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def write_json(path: str, obj, indent: Optional[int] = 1) -> int:
    """Atomic write (tmp + os.replace, retried on PermissionError via atomic_io). Returns the byte size."""
    text = json.dumps(obj, ensure_ascii=False, indent=indent, default=str)
    return atomic_io.write_text_atomic(path, text)


READ_ERRORS: dict = {}


def read_jsonl(path: str):
    """Yield dicts; a corrupt line is skipped and counted in READ_ERRORS[path]."""
    if not os.path.exists(path):
        return
    with open(path, encoding='utf-8') as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                x = json.loads(line)
            except ValueError:
                READ_ERRORS[path] = READ_ERRORS.get(path, 0) + 1
                continue
            if isinstance(x, dict):
                yield x


def append_jsonl(path: str, rec: dict):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'a', encoding='utf-8', newline='\n') as fh:
        fh.write(json.dumps(rec, ensure_ascii=False, default=str) + '\n')


def now_iso() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec='seconds')


def num(x) -> Optional[float]:
    """float or None (None, '', '-', NaN, inf and unparseable all -> None). Commas in strings are tolerated ('1,234.50')."""
    if x is None:
        return None
    if isinstance(x, str):
        x = x.strip().replace(',', '')
        if x in ('', '-', 'NA', 'N/A', 'nan', 'None'):
            return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if (math.isnan(v) or math.isinf(v)) else v


def r2(x, nd: int = 2):
    v = num(x)
    return None if v is None else round(v, nd)


def isodate(x) -> Optional[str]:
    """'YYYY-MM-DD' from an ISO date / datetime string or a few common broker formats; None when it cannot be parsed."""
    if x is None:
        return None
    s = str(x).strip()
    if not s:
        return None
    for f in ('%Y-%m-%d', '%d-%m-%Y', '%d/%m/%Y', '%d-%b-%Y', '%Y/%m/%d'):
        try:
            return dt.datetime.strptime(s[:11] if f == '%d-%b-%Y' else s[:10], f).date().isoformat()
        except ValueError:
            pass
    try:
        return dt.datetime.fromisoformat(s.replace('Z', '+00:00')).date().isoformat()
    except ValueError:
        return None


# ---------------------------------------------------------------- calendar
_HOL_CACHE: dict = {}


def _holidays() -> dict:
    if 'h' not in _HOL_CACHE:
        _HOL_CACHE['h'] = load_json(HOLIDAYS, {}) or {}
    return _HOL_CACHE['h']


def is_trading_day(d: dt.date, known: Optional[set] = None):
    """(trading?, exact?). `known` = the set of bhavcopy session dates (ISO strings): a date inside its span is judged by it exactly.
    Otherwise weekday rule + nse_holidays.json; a year the holiday file lacks gives (weekday, False)."""
    iso = d.isoformat()
    if known:
        lo, hi = min(known), max(known)
        if lo <= iso <= hi:
            return iso in known, True
    if d.weekday() >= 5:
        return False, True
    hol = _holidays().get(str(d.year))
    if hol is None:
        return True, False
    return iso not in hol, True


def next_session(date: str, k: int = 1, known: Optional[set] = None):
    """(ISO date of the k-th trading session after `date`, exact?). exact is False when a year without a holiday list was crossed."""
    d = dt.date.fromisoformat(date[:10])
    n, exact = 0, True
    while n < k:
        d += dt.timedelta(days=1)
        t, ex = is_trading_day(d, known)
        exact = exact and ex
        if t:
            n += 1
    return d.isoformat(), exact


def first_session_on_or_after(date: str, known: Optional[set] = None):
    d = dt.date.fromisoformat(date[:10])
    exact = True
    while True:
        t, ex = is_trading_day(d, known)
        exact = exact and ex
        if t:
            return d.isoformat(), exact
        d += dt.timedelta(days=1)


def sessions_between(a: str, b: str, known: Optional[set] = None) -> int:
    """Trading sessions after date a up to and including date b (0 when equal; negative when b is older)."""
    da, db = dt.date.fromisoformat(a[:10]), dt.date.fromisoformat(b[:10])
    sign = 1
    if da > db:
        da, db, sign = db, da, -1
    n, d = 0, da
    while d < db:
        d += dt.timedelta(days=1)
        if is_trading_day(d, known)[0]:
            n += 1
    return sign * n


def week_start(date: str) -> str:
    d = dt.date.fromisoformat(date[:10])
    return (d - dt.timedelta(days=d.weekday())).isoformat()


def month_start(date: str) -> str:
    return date[:8] + '01'


def next_week_first_session(date: str, known: Optional[set] = None) -> str:
    d = dt.date.fromisoformat(week_start(date)) + dt.timedelta(days=7)
    return first_session_on_or_after(d.isoformat(), known)[0]


def next_month_first_session(date: str, known: Optional[set] = None) -> str:
    d = dt.date.fromisoformat(month_start(date))
    d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    return first_session_on_or_after(d.isoformat(), known)[0]


# ---------------------------------------------------------------- risk config
DEFAULT_RISK = json.loads(json.dumps(_PROFILE.DEFAULT_RISK))      # one source: web/tools/risk_profile.py (used when config/risk.json is missing)


def load_risk_config(path: Optional[str] = None) -> dict:
    """config/risk.json merged over the built-in defaults (one level deep for the nested blocks). `_source` says which."""
    p = path or RISK_CONFIG
    raw = load_json(p, None)
    cfg = json.loads(json.dumps(DEFAULT_RISK))
    if not isinstance(raw, dict):
        cfg['_source'] = 'defaults (config/risk.json missing or unreadable)'
        return cfg
    for k, v in raw.items():
        if k.startswith('_'):
            continue
        if isinstance(v, dict) and isinstance(cfg.get(k), dict):
            cfg[k].update({kk: vv for kk, vv in v.items() if not str(kk).startswith('_')})
        else:
            cfg[k] = v
    cfg["_source"] = (os.path.relpath(p, SAT) if os.path.isabs(p) else p).replace("\\", "/")
    pr = _PROFILE.load(p)                               # the selected profile: env SATMAPS_RISK_PROFILE, else risk.json risk_profile (unknown -> ValueError)
    cfg['risk_profile'] = pr.name
    if pr.name != _PROFILE.LEGACY:                      # BALANCED / HIGH / ULTRA_HIGH: the profile's numbers replace the legacy top-level ones
        cfg.update(risk_per_trade_pct=pr.risk_pct, heat_pct=pr.heat_pct, max_positions=pr.max_positions)
        cfg['limits'].update(daily_pct=pr.loss_locks['day_pct'], weekly_pct=pr.loss_locks['week_pct'], monthly_pct=pr.loss_locks['month_pct'],
                             account_from_peak_pct=pr.loss_locks['peak_pct'])
        cfg['guardrails'].update(max_trades_per_day=pr.entries_per_day, max_trades_per_week=pr.entries_per_week)
    return cfg


# ---------------------------------------------------------------- wording
def rs(x) -> str:
    """Rupee amount with Indian digit grouping: 150000 -> 'Rs 1,50,000', -4381.4 -> '-Rs 4,381'."""
    v = num(x)
    if v is None:
        return 'n/a'
    sign = '-' if v < 0 else ''
    n = int(round(abs(v)))
    s = str(n)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ','.join(parts) + ',' + tail
    return f'{sign}Rs {s}'


def nice(date: Optional[str]) -> str:
    """'2026-10-26' -> 'Mon 26-Oct'."""
    if not date:
        return 'n/a'
    d = dt.date.fromisoformat(str(date)[:10])
    return d.strftime('%a %d-%b').replace(' 0', ' ')


def pct(x, nd: int = 1, signed: bool = True) -> str:
    v = num(x)
    if v is None:
        return 'n/a'
    return f'{v:+.{nd}f}%' if signed else f'{v:.{nd}f}%'


def percentile(xs, q: float) -> Optional[float]:
    """Linear-interpolated q-th percentile (q in 0..100) of a list; None when empty."""
    v = sorted(x for x in xs if x is not None)
    if not v:
        return None
    if len(v) == 1:
        return float(v[0])
    pos = (len(v) - 1) * q / 100.0
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(v) - 1)
    return float(v[lo] + (v[hi] - v[lo]) * (pos - lo))


def median(xs) -> Optional[float]:
    return percentile(xs, 50)
