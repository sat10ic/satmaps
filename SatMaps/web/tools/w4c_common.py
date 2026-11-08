"""Shared plumbing for the W4c builders: footprint_build.py, rs_quality.py, in_play.py.

One loader, one universe, one market return: everything is IMPORTED from the Cluster Radar stack (cluster_radar.load_sessions /
build_universe / StockData / Radar.fill_mkt over footprint.py and adr.py), nothing is re-implemented. A builder calls `load_ctx()` and
gets the same liquid universe, the same footprint, the same ADR and the same market-median daily return the radar uses.

Liquid = 20d median turnover >= Rs 1 Cr over the 20 sessions BEFORE the as-of session, at least 15 prints, not fund-like, not in the NSE ETF
list, EQ / BE series (StockData.liq; the radar rule), and a bar on the as-of session. Every threshold in the W4c modules is PROVISIONAL.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
WEB = os.path.dirname(HERE); ROOT = os.path.dirname(WEB)
DATA_DIR = os.path.join(WEB, 'public', 'data')
FEEDS_DIR = os.path.join(ROOT, 'design', 'data', 'feeds')

import atomic_io  # noqa: E402  shared atomic writer (RB_OPS 5)
import cluster_radar as CR  # noqa: E402
import footprint as F  # noqa: E402

SESSIONS_LOADED = 300       # 250 for the 52-week windows + 45 for the ADR window + margin
MKT_FILL = 140              # sessions back from the as-of session for which the market median return is filled (63d + 120d capture needs < 140)


class Ctx:
    """Everything a W4c builder needs, loaded once."""
    def __init__(self, radar, liquid, warn, loaded_s):
        self.radar, self.S, self.dates, self.N = radar, radar.S, radar.u.dates, radar.N
        self.i = self.N - 1
        self.session = self.dates[self.i]
        self.mkt = radar.mkt_ret                      # daily market-median return in percent, filled for the last MKT_FILL sessions
        self.liquid, self.warn, self.load_seconds = liquid, warn, loaded_s
        self.tax = radar.u.tax


def load_ctx(upto=None, sessions=SESSIONS_LOADED) -> Ctx:
    """Newest `sessions` sessions up to `upto` -> Ctx. Raises RuntimeError when the newest loaded session is not `upto`."""
    t = time.time()
    sess, warn = CR.load_sessions(sessions, upto)
    if not sess: raise RuntimeError('no bhavcopy sessions loaded')
    if upto and sess[-1][0] != upto: raise RuntimeError(f'newest loaded session is {sess[-1][0]}, expected {upto}')
    uni = CR.build_universe(sess, CR.load_taxonomy(), CR.load_etfs(), warn)
    radar = CR.Radar(uni, [])
    N = radar.N
    radar.fill_mkt(N - MKT_FILL, N - 1)
    liquid = sorted(s for s, sd in radar.S.items() if sd.bars[N - 1] is not None and sd.liq(N - 1)[0])
    return Ctx(radar, liquid, warn, round(time.time() - t, 1))


# ---------------------------------------------------------------- small helpers
def r(x, nd=2):
    """Round for JSON; None / NaN / inf -> None."""
    if x is None: return None
    try:
        if math.isnan(x) or math.isinf(x): return None
    except TypeError:
        return None
    return round(float(x), nd)


def write_json(path: str, obj, indent=None) -> int:
    """Atomic write (tmp + os.replace, retried on PermissionError via atomic_io). Returns the byte size."""
    text = json.dumps(obj, ensure_ascii=False, separators=(',', ':') if indent is None else None, indent=indent)
    return atomic_io.write_text_atomic(path, text)


def read_jsonl(path: str):
    """Yield dicts; a corrupt line is skipped and counted in READ_ERRORS (never stops the build)."""
    if not os.path.exists(path): return
    with open(path, encoding='utf-8') as fh:
        for line in fh:
            line = line.strip()
            if not line: continue
            try:
                yield json.loads(line)
            except ValueError:
                READ_ERRORS[path] = READ_ERRORS.get(path, 0) + 1


READ_ERRORS: dict = {}


def feed_asof(name: str, feeds_dir: str = None) -> dict:
    """{asof, status} of a W4a feed from feed_registry.json ({} when the registry or the feed is missing)."""
    p = os.path.join(feeds_dir or FEEDS_DIR, 'feed_registry.json')
    try:
        e = (json.load(open(p, encoding='utf-8')).get('feeds') or {}).get(name) or {}
    except (OSError, ValueError):
        return {}
    return dict(asof=e.get('asof'), status=e.get('status'))


def now_iso() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec='seconds')


def median(xs):
    xs = sorted(xs); n = len(xs)
    return None if not n else (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0)
