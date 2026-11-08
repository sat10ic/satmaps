"""Per-member 20-session history for the group constellation (request 2026-11-01).

Why: today_slice.json rows[].seq holds only 10 sessions per member. That copy is written by export_today_slice.cjs from the legacy
artifact in headless Chromium, so it cannot be widened here. This module computes the 20 sessions from the bhav store
(web/tools/bhav_store.py, EQ preferred over BE), as-of each session. No look-ahead: a value for session t uses closes up to t only.

Per member, for each of the last HIST_N market sessions up to the session (oldest first):
  d1  daily return %, close(t) / close(previous market session) - 1
  r5  5-session return %, close(t) / close(LB5 market sessions earlier) - 1
  Both rounded to 2 dp. null = no close on that day, no base close, or a bad-price day on either end (weights.bad_days).
  The calendar is the market calendar of the store, so a stock with a missing session gets null, never a return across the gap.
  The share of members up on a session is the count of d1 > 0 over members with a d1 value.

Output: web/public/data/member_history.json
  {"session", "dates" (HIST_N ISO dates, oldest first), "n" (members), "members": {SYM: {"d1": [...], "r5": [...]}}, "note"}

The pure functions take plain dicts and lists, so tests run on tmp_path data only.
Run: python web/tools/member_history.py --session 2026-10-30
"""
import json
import math
import os
import sys
from datetime import date, timedelta

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import weights as W  # noqa: E402  (bad_days)
from atomic_io import write_text_atomic  # noqa: E402

HIST_N = 20                 # sessions in the member history
LB5 = 5                     # the 5-session return the constellation reads
LOOKBACK_DAYS = 120         # calendar days read from the store: ~80 sessions, enough for HIST_N + LB5 + 1
DATA = os.path.join(H, '..', 'public', 'data')
TODAY = os.path.join(DATA, 'today_slice.json')
OUT = os.path.join(DATA, 'member_history.json')
NOTE = ('d1 = % return vs the previous market session; r5 = % return vs 5 market sessions earlier; null = no close, no base close, '
        'or a bad-price day on either end. Source: bhav store (EQ over BE), tools/member_history.py. '
        'today_slice rows[].seq is the legacy 10-session copy and is not read here.')


def _ok(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x > 0


def window(cal, session, n=HIST_N):
    """(days, win): market sessions on or before `session` (sorted ISO dates) and the last n of them, oldest first."""
    days = [d for d in cal if d <= session]
    return days, days[-n:]


def _ret(days, closes, bad, i, lag):
    if i - lag < 0:
        return None
    d, b = days[i], days[i - lag]
    c, p = closes.get(d), closes.get(b)
    if not (_ok(c) and _ok(p)) or d in bad or b in bad:
        return None
    return round((c / p - 1) * 100, 2)


def member_series(closes, days, win, bad=frozenset(), lb=LB5):
    """(d1, r5) for one stock, aligned to `win`. closes: {date: close}; days: sessions <= the session; bad: bad-price dates."""
    first = len(days) - len(win)
    d1, r5 = [], []
    for k in range(len(win)):
        i = first + k
        d1.append(_ret(days, closes, bad, i, 1))
        r5.append(_ret(days, closes, bad, i, lb))
    return d1, r5


def bad_dates(closes_by_date, opens_by_date):
    """ISO dates flagged by weights.bad_days on one stock's own close series (consecutive rows only, as the heat strip does)."""
    ds = sorted(closes_by_date)
    if len(ds) < 2:
        return set()
    return {d for d, _ in W.bad_days(ds, [closes_by_date[d] for d in ds], [opens_by_date.get(d) for d in ds])}


def compute(session, closes_by_sym, opens_by_sym, cal, n=HIST_N, lb=LB5):
    """Member-history payload for one session. Members with no value in the window are left out."""
    days, win = window(cal, session, n)
    members = {}
    for sym in sorted(closes_by_sym):
        cl = {d: v for d, v in closes_by_sym[sym].items() if d <= session}
        op = opens_by_sym.get(sym, {})
        bad = bad_dates(cl, op)
        d1, r5 = member_series(cl, days, win, bad, lb)
        if any(v is not None for v in d1 + r5):
            members[sym] = {"d1": d1, "r5": r5}
    return {"session": session, "dates": win, "n": len(members), "members": members, "note": NOTE}


def load_inputs(session, syms):
    """(closes, opens, cal) for the symbols, read from the bhav store up to the session. Opens are used only for bad-price detection."""
    import bhav_store as BS
    since = (date.fromisoformat(session) - timedelta(days=LOOKBACK_DAYS)).isoformat()
    wd = BS.load_wide(since, session, ('EQ', 'BE'))
    close, opn = wd["close"], wd["open"]
    cal = [str(d)[:10] for d in close.index]
    want = set(syms)

    def table(frame):
        out = {}
        for s in frame.columns:
            if s in want:
                col = frame[s].dropna()
                if len(col):
                    out[s] = {str(d)[:10]: float(v) for d, v in col.items()}
        return out

    return table(close), table(opn), cal


def run(session, syms):
    closes, opens, cal = load_inputs(session, syms)
    return compute(session, closes, opens, cal)


def write(payload, path=OUT):
    """Compact JSON, atomic replace. Returns the byte size written."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    return write_text_atomic(path, json.dumps(payload, separators=(",", ":"), ensure_ascii=False))


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--session", required=True, help="YYYY-MM-DD, the session to build the history as of")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--today", default=TODAY, help="today_slice.json, read for the symbol list only")
    a = ap.parse_args(argv)
    with open(a.today, encoding="utf-8") as f:
        syms = [r["s"] for r in json.load(f)["rows"]]
    p = run(a.session, syms)
    size = write(p, a.out)
    print(f"member history: {len(p['dates'])} sessions {p['dates'][0] if p['dates'] else '-'}..{p['dates'][-1] if p['dates'] else '-'} "
          f"| members {p['n']} | {size} bytes -> {a.out}")
    return p


if __name__ == "__main__":
    main()
