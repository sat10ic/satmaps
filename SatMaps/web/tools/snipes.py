"""W3 snipes: LEADER_PULLBACK (LP) selection and trade plans (design/W3_SPEC_REGIME_SNIPE_ENGINE_2026-10-26.md sections 3-4).

Computed over the whole liquid, non-ETF universe of regime.py (not only the tagged setups). Hard rules (data and risk only):
  * RS63 percentile >= 70 and RS5 percentile <= 50, percentiles ranked inside the day's universe (ordinal, 0..100, ties by symbol order)
  * close > SMA50 and SMA50 > SMA50 ten sessions ago
  * >= 260 sessions of history; no |return| > 0.215 in the last 250 sessions unless adr.py reports a rescaled split (the series is then rescaled)
  * no ASM stage >= 2, no GSM (design/data/surveillance_asm_esm.json via tools/fetch_surveillance.surveillance_hazards, the same code
    build_setups uses), no T2T/BE/BZ/2%-band flag when a flags feed is supplied
  * not circuit-locked today: a non-F&O stock with high == low, or close == high within 0.3 points of a 5/10/20% move
  * stop = 5-session low and (close - stop) >= 0.5 x ADR20 (adr.adr20_pct); entry = today's close
Rank (soft, W3b): five demotion tiers, worst last, in this order: (1) supply wall or gave-it-back, (2) results 0-1 sessions ahead,
(3) today's footprint is DISTRIBUTION, (4) trigger not RECLAIMED, (5) theme ROLLING_OVER (FADE_PRONE only for breakout archetypes, none of which exist yet). Inside a tier: prior impulse ER
(plus a small PROVISIONAL boost for a quietly-bought theme), ER60 (both rounded to 0.01 so the next keys can break ties), RS63 percentile,
theme breadth (themes with >= 10 liquid members), symbol. Event status is computed here from the RAW feeds (event_guard.classify over
ep_earnings_merged.jsonl + the BOARD_MEETING rows of announcements.jsonl), never from in_play.json / event_guard.json (built after snipes).
Theme status is read from theme_tells.json (same session, or the previous session labelled "theme as of <date>", never a later one).
Tiers, boosts, event / theme / confluence / rs_quality fields and the theme exit plan are ranking, labels and display only: the
LEADER_PULLBACK qualification, the plan and the ACT gating are untouched. Impulse ER ends at the highest close of the last 15 sessions
and starts at the lowest close of the 40 sessions BEFORE that peak; the leg needs >= 10 complete bars. Tied extrema use the earliest bar.
Supply walls (< 1R) and a jump >= 8% in the last 40 sessions whose low is now lost demote, never exclude. A supply below +0.5R warns
that the day-3 hurdle is above it. Reclaim (DCR >= 0.55 and close > open) is a display trigger only; entry and ACT gates stay unchanged.
Status: ACT in STRIKE, STALK otherwise (FLUSH included: the list is shown, size 0). No regime ever empties the list (owner rule).
Fail-closed: a missing input gives status UNKNOWN with the reason, never a default. Excluded-but-qualifying names go to `blocked`.

footprint(symbol, bars) (W4b) adds a 20-session institutional-footprint strip to each candidate (footprint.stock_footprint over the raw bhavcopy
fields AVG_PRICE / NO_OF_TRADES / DELIV_QTY read through bhav_store.rows). It is display only: ranking never reads it."""
from __future__ import annotations

import dataclasses
import datetime as dt
import importlib.util
import json
import math
import os
import sys
import warnings
from typing import Optional

import numpy as np

H_ = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H_); SAT = os.path.dirname(WEB)
if H_ not in sys.path: sys.path.insert(0, H_)
import adr  # noqa: E402
from auction import AUCTION_NOTE  # noqa: E402  RB_AUCTION_FIX: the plain note shown wherever a close is an auction price
import event_guard as EG  # noqa: E402  pure status function (classify); stdlib only
import jlaw_edges as JL  # noqa: E402  support confluence (display only)
import regime as RGM  # noqa: E402
import registry as RG  # noqa: E402
import risk_profile as P  # noqa: E402  web/tools/risk_profile.py (EGE W0): SIZE_MULT, account numbers, participation cap and the size formula live there
import pe_survival as SURV  # noqa: E402  PE_SURVIVAL: RC_t, loss / conviction state, liquidity, turnover, stop rules and validators over the same profile

THEME_PATH = os.path.join(WEB, 'public', 'data', 'theme_tells.json')
RSQ_PATH = os.path.join(WEB, 'public', 'data', 'rs_quality.json')   # rs_quality.py imports this module, so only its JSON is read here
EP_FEED = os.path.join(SAT, 'design', 'data', 'feeds', 'ep_earnings_merged.jsonl')
ANN_FEED = os.path.join(SAT, 'design', 'data', 'feeds', 'announcements.jsonl')
SURV_PATH = os.path.join(SAT, 'design', 'data', 'surveillance_asm_esm.json')
FNO_PATH = os.path.join(SAT, 'fno_symbols.json')
SUMMARY_PATH = os.path.join(WEB, 'public', 'data', 'snipe_ledger_summary.json')

TAG = 'LEADER_PULLBACK'
FEATURE_ID = 'lp_post_flush'    # feature registry id (design/data/feature_registry.json); section 7: only a PROVEN feature may produce ACT
RULE = ('LEADER_PULLBACK: RS63 pct >= 70 and RS5 pct <= 50 in the liquid universe, close above a rising 50-day average, '
        'stop = 5-day low at least 0.5 ADR away, entry = close; time stop day 3 (< +0.5R), max hold day 5')
HIST_MIN = 260              # sessions of history (C[t-260] must exist)
JUMP = 0.215
JUMP_LOOK = 250
LP_RS63_MIN = 70.0
LP_RS5_MAX = 50.0
SMA_LAG = 10
STOP_LOOK = 5
ADR_FLOOR = 0.5
THEME_MIN_N = 10
ER_N, ER_ROUND = 60, 2
IMPULSE_PEAK_LOOK, IMPULSE_BASE_LOOK, IMPULSE_MIN_BARS = 15, 40, 10  # PROVISIONAL - untested
GAVE_BACK_LOOK, GAVE_BACK_JUMP = 40, 1.08  # PROVISIONAL - untested
RECLAIM_DCR = 0.55  # PROVISIONAL - untested
TIME_STOP_DAY, MAX_HOLD_DAY, TIME_STOP_R = 3, 5, 0.5
SWING_K, ROOM_LOOK, ROOM_BUFFER = 5, 250, 1.0025     # build_setups.swing_highs / first_supply constants
BANDS, BAND_TOL = (0.05, 0.10, 0.20), 0.003
SIZE_MULT = P.SIZE_MULT                                          # regime size multiplier: risk_profile.py holds the one copy
BLOCK_TOKENS = ('T2T', 'BE', 'BZ', 'CIRCUIT_2PCT', 'GSM')     # build_setups.hz_block vocabulary (ASM >= 2 handled separately)


DATA = os.path.join(WEB, 'public', 'data')
POS_COPILOT_PATH = os.path.join(DATA, 'positions_copilot.json')
RISK_CONFIG_PATH = os.path.join(SAT, 'config', 'risk.json')


def check_portfolio_capacity(pos_path=None, cfg_path=None):
    """Check the portfolio heat cap and max concurrent positions of the selected risk profile (config/risk.json; AGGRESSIVE = 5% / 6)."""
    pos_p = pos_path or POS_COPILOT_PATH
    cfg_p = cfg_path or RISK_CONFIG_PATH
    prof = P.load(cfg_p)                      # the selected risk profile (AGGRESSIVE = risk.json's top-level numbers); missing / unreadable file -> built-in defaults
    max_pos, max_heat = prof.max_positions, prof.heat_pct
    if os.path.exists(pos_p):
        try:
            with open(pos_p, encoding='utf-8') as pfh:
                pdoc = json.load(pfh)
            if isinstance(pdoc, list):
                n_open = len(pdoc)
                open_heat = sum(float(p.get('riskPct') or p.get('risk_pct') or 0.0) for p in pdoc if isinstance(p, dict))
            else:
                cap = pdoc.get('capacity') or pdoc.get('limits', {}).get('capacity', {})
                n_open = cap.get('open_positions') if 'open_positions' in cap else len(pdoc.get('positions', []))
                open_heat = cap.get('open_risk_pct')
            if n_open >= max_pos:
                return True, f'portfolio full: {n_open} open positions (max {max_pos})'
            if open_heat is not None and open_heat >= max_heat:
                return True, f'portfolio full: open risk {open_heat:.1f}% >= heat limit {max_heat:.1f}%'
        except Exception:
            pass
    return False, None


def check_loss_lock(for_session=None):
    try:
        import risk_limits
        if risk_limits.is_locked(for_session=for_session) or risk_limits.is_locked():
            return True, risk_limits.lock_reason(for_session=for_session) or 'risk limit lock'
    except Exception:
        pass
    return False, None
def open_sleeve_heat_rs(capital, pos_path=None):
    """Open risk (rupees) of positions already held inside the experiment sleeve, from positions_copilot.json when present: a position counts when it is
    flagged `sleeve` / `experiment` or carries an EXPERIMENTAL / HISTORICALLY_STUDIED `maturity`; its riskPct is a percent of capital. Missing / unreadable -> 0.0."""
    pos_p = pos_path or POS_COPILOT_PATH
    if not os.path.exists(pos_p): return 0.0
    try:
        with open(pos_p, encoding='utf-8') as pfh: pdoc = json.load(pfh)
        rows = pdoc if isinstance(pdoc, list) else (pdoc.get('positions') or [])
        return float(sum(float(p.get('riskPct') or p.get('risk_pct') or 0.0) for p in rows if isinstance(p, dict)
                         and (p.get('sleeve') or p.get('experiment') or p.get('maturity') in P.SLEEVE_TIERS)) * capital / 100.0)
    except Exception:
        return 0.0


def allocate_sleeve(ranked, ctx, cap_rs, open_rs=0.0):
    """Spend the experiment-sleeve heat in rank order. `ranked` = candidates best-first; `ctx` = {symbol: dict(risk, entry)} of those sized inside the sleeve.
    A candidate whose risk would overflow the sleeve is cut to what is left; none left -> 0 shares, binding 'sleeve', reason 'experiment sleeve full'.
    Mutates plan.size; returns the sleeve risk in use afterwards (open + allocated)."""
    used = float(open_rs)
    for c in ranked:
        k = ctx.get(c['s']); sz = ((c.get('plan') or {}).get('size')) if k else None
        if not sz or not sz.get('shares'): continue
        need = sz['shares'] * k['risk']
        if used + need <= cap_rs + 1e-9: used += need; continue
        sh = max(0, int((cap_rs - used) // k['risk']))
        sz.update(shares=sh, qty=sh, riskRupees=round(sh * k['risk']), notional=round(sh * k['entry']), binding='sleeve')
        if sh == 0: sz['sizeReason'] = 'experiment sleeve full'
        used += sh * k['risk']
    return used


FOOT_STRIP = 20                  # sessions shown per candidate
FOOT_LOAD = FOOT_STRIP + 60 + 25 # + z-score lookback + ADR window
_BHAV_MAP = None                 # date -> bhavcopy path (built once per process; a nightly run is a fresh process)
_DAY_CACHE: dict = {}            # date -> {sym: footprint.Bar}; insertion-ordered, capped
DAY_CACHE_MAX = 160


def _bhav_day(date):
    """{sym: Bar} for one session from the raw bhavcopy via bhav_store.rows (EQ preferred over BE), or None when the session has no file."""
    global _BHAV_MAP
    if date in _DAY_CACHE: return _DAY_CACHE[date]
    import bhav_store as BS
    import footprint as FP
    if _BHAV_MAP is None: _BHAV_MAP = dict(BS.sessions())
    path = _BHAV_MAP.get(date)
    day = None
    if path:
        day = {}
        for x in BS.rows(path):
            if x['ser'] not in ('EQ', 'BE') or (x['sym'] in day and x['ser'] != 'EQ'): continue
            day[x['sym']] = FP.Bar(o=x['o'], h=x['h'], l=x['l'], c=x['c'], prev=x['prev'], avg=x['avg'], qty=x['v'], turn=x['turn'], trades=x['trades'], dq=x['dq'], sym=x['sym'], d=date)
    _DAY_CACHE[date] = day
    while len(_DAY_CACHE) > DAY_CACHE_MAX: _DAY_CACHE.pop(next(iter(_DAY_CACHE)))
    return day


def footprint(symbol, bars):
    """Institutional footprint of one candidate: dict(session, latest (class), dvz, tz, svz, ls, dcr, strip=[{d, cls, dvz, tz, ls} x 20]), or None.
    `bars` = dict(dates, high, low, close, turn) as passed by scan(); only `dates` is used (the panel is split-adjusted, the footprint reads
    the RAW bhavcopy fields and relies on adr.py / footprint.ret_pct for corporate-action guards). None when the session window has no
    bhavcopy bars for the symbol (never a made-up strip). Display only: ranking and sizing never read this."""
    try:
        return _footprint(symbol, bars)
    except Exception as e:  # noqa: BLE001  display-only feature: a bad bhavcopy file must never take the snipe list down
        global FOOT_LAST_ERROR
        FOOT_LAST_ERROR = f'{type(e).__name__}: {e}'
        return None


FOOT_LAST_ERROR = None


FOOT_SOURCE = 'bhavcopy AVG_PRICE / NO_OF_TRADES / DELIV_QTY via bhav_store.rows; footprint.py provisional cut-offs'


def footprint_dict(prep, dates, strip_n=FOOT_STRIP, fp=None, extra=False, source=FOOT_SOURCE):
    """THE footprint block (one assembly: snipe candidates, footprint_build's per-stock files): dict(session, latest, reason, dvz, tz, ls, svz, dcr, strip, source).
    `prep` = footprint.Prep over the session-aligned bars, `dates` = the same sessions (oldest first), strip = the last `strip_n` of them.
    `fp(k)` may supply a cached footprint_at(prep, k); `extra=True` adds svz, dcr and ret to each strip entry."""
    import footprint as FP
    fp = fp or (lambda k: FP.footprint_at(prep, k))
    n = len(dates)
    strip = []
    for k in range(n - strip_n, n):
        f = fp(k)
        e = dict(d=dates[k], cls=f['class'], dvz=_round(f['dvz']), tz=_round(f['tz']), ls=_round(f['LS']))
        if f.get('auctionClose'): e.update(auctionClose=True, ls_auction=_round(f.get('ls_auction')))      # RB_AUCTION_FIX: ls is None on these days, never pooled with ls_auction
        if extra: e.update(svz=_round(f['svz']), dcr=_round(f['DCR']), ret=_round(f['ret']))
        strip.append(e)
    last = fp(n - 1)
    out = dict(session=dates[-1], latest=last['class'], reason=last['class_reason'], dvz=strip[-1]['dvz'], tz=strip[-1]['tz'], ls=strip[-1]['ls'],
               svz=_round(last['svz']), dcr=_round(last['DCR']), strip=strip, source=source)
    if last.get('auctionClose'): out.update(auctionClose=True, ls_auction=_round(last.get('ls_auction')), auctionNote=AUCTION_NOTE)
    return out


def _footprint(symbol, bars):
    import footprint as FP
    dates = [str(d)[:10] for d in (bars or {}).get('dates', [])]
    if len(dates) < FOOT_STRIP: return None
    win = dates[-FOOT_LOAD:]
    sym = str(symbol)
    seq = []
    for d in win:
        day = _bhav_day(d)
        seq.append(day.get(sym) if day else None)
    if sum(1 for b in seq if b is not None) < FOOT_STRIP: return None
    return footprint_dict(FP.Prep(seq), win)


# ---------------------------------------------------------------- loaders
def load_surveillance(path: Optional[str] = None):
    p = path or SURV_PATH
    if not os.path.exists(p): return None
    try:
        doc = json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) and isinstance(doc.get('lists'), dict) else None


def load_fno(path: Optional[str] = None):
    p = path or FNO_PATH
    if not os.path.exists(p): return None
    try:
        xs = json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return {str(s).strip().upper() for s in xs} if isinstance(xs, list) and xs else None


def load_ledger_summary(path: Optional[str] = None):
    p = path or SUMMARY_PATH
    if not os.path.exists(p): return None
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return None


_FS = None


def _fetch_surveillance():
    """tools/fetch_surveillance.py loaded by path, as build_setups does (no module name on sys.path is shadowed)."""
    global _FS
    if _FS is None:
        sp = importlib.util.spec_from_file_location('fetch_surveillance_w3', os.path.join(SAT, 'tools', 'fetch_surveillance.py'))
        mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(mod); _FS = mod
    return _FS


# ---------------------------------------------------------------- pure helpers
def rank_pct(x: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Ordinal percentile 0..100 of x inside `mask` (finite values only); ties keep array order. NaN outside the mask."""
    out = np.full(x.shape, np.nan)
    m = mask & np.isfinite(x)
    v = x[m]; k = v.size
    if k >= 2:
        order = np.argsort(v, kind='stable'); rk = np.empty(k); rk[order] = np.arange(k)
        out[m] = 100.0 * rk / (k - 1)
    return out


def efficiency(c, n: int):
    """Path efficiency: net move / sum of |daily changes| over the last n changes (n + 1 closes). None when a close is missing."""
    c = np.asarray(c, dtype='float64')
    if c.size < n + 1: return None
    w = c[-(n + 1):]
    if not np.all(np.isfinite(w)) or np.any(w <= 0): return None
    tot = float(np.abs(np.diff(w)).sum())
    return None if tot <= 0 else float((w[-1] - w[0]) / tot)


def prior_impulse_er(closes):
    """Signed ER of the prior low-to-peak leg, never the subsequent pullback."""
    c = np.asarray(closes, dtype='float64')
    if c.size < IMPULSE_MIN_BARS: return None
    peak_start = max(0, c.size - IMPULSE_PEAK_LOOK)
    if not np.all(np.isfinite(c[peak_start:])) or np.any(c[peak_start:] <= 0): return None
    peak = peak_start + int(np.argmax(c[peak_start:]))
    start = max(0, peak - IMPULSE_BASE_LOOK)
    before = c[start:peak]
    if not before.size or not np.all(np.isfinite(before)) or np.any(before <= 0): return None
    low = start + int(np.argmin(before))
    if peak - low + 1 < IMPULSE_MIN_BARS: return None
    return efficiency(c[low:peak + 1], peak - low)


def gave_it_back(closes, lows):
    """A jump in the last 40 panel sessions whose own low is above today's close."""
    c, l = np.asarray(closes, dtype='float64'), np.asarray(lows, dtype='float64')
    if not c.size or not np.isfinite(c[-1]): return False
    for j in range(max(1, c.size - GAVE_BACK_LOOK), c.size):
        if (np.isfinite(c[j]) and np.isfinite(c[j - 1]) and c[j - 1] > 0 and np.isfinite(l[j]) and
                c[j] / c[j - 1] >= GAVE_BACK_JUMP and c[-1] < l[j]): return True
    return False


def reclaim_trigger(open_, high, low, close):
    """Display only: a reclaimed close, or a buy-stop reference at today's high."""
    valid = all(x is not None and np.isfinite(x) for x in (open_, high, low, close))
    if valid and high > low and (close - low) / (high - low) >= RECLAIM_DCR and close > open_:
        return dict(status='RECLAIMED', price=_round(close), why="Closed above its open and in the upper 45% of today's range")
    if not valid:
        why = "Today's bar is incomplete; wait for price to move above today's high"
    elif high <= low:
        why = "Today's bar has no usable range; wait for price to move above today's high"
    elif close <= open_:
        why = "Did not close above its open; wait for price to move above today's high"
    else:
        why = "Closed too low in today's range; wait for price to move above today's high"
    return dict(status='WAIT_RECLAIM', price=_round(high), why=why)


def circuit_lock(h, l, c, prev_c):
    """Reason string when the bar looks locked at a circuit (high == low, or close == high within 0.3 points of a 5/10/20% move), else None."""
    if not (np.isfinite(h) and np.isfinite(l) and np.isfinite(c)): return None
    if abs(h - l) <= 1e-9: return 'high equals low (no trading range)'
    if np.isfinite(prev_c) and prev_c > 0 and abs(c - h) <= 1e-9:
        mv = abs(c / prev_c - 1.0)
        for b in BANDS:
            if abs(mv - b) <= BAND_TOL: return f'closed at the high, {mv * 100:.1f}% from the previous close (a {b * 100:.0f}% band)'
    return None


def hazard_status(sym, doc, flags):
    """(block reasons, unknown reasons, info) for one symbol. doc = the surveillance artifact (None -> unknown); flags = extra tokens
    (T2T / BE / BZ / CIRCUIT_2PCT / ASMn / GSM) from the today_slice row, or None when no flags feed was supplied."""
    if not isinstance(doc, dict) or not isinstance(doc.get('lists'), dict):
        return [], ['surveillance artifact missing or unreadable (design/data/surveillance_asm_esm.json)'], []
    lists = {str(k).upper(): v for k, v in (doc.get('lists') or {}).items()}
    missing = [k for k in ('ASM', 'GSM') if not isinstance(lists.get(k), list)]
    if missing: return [], ['surveillance lists missing or unreadable: ' + ', '.join(missing)], []
    doc = dict(doc, lists=lists,
               stages={str(k).upper(): v for k, v in (doc.get('stages') or {}).items()},
               stageNum={str(k).upper(): v for k, v in (doc.get('stageNum') or {}).items()})
    sym = str(sym).strip().upper()
    tokens, _why = _fetch_surveillance().surveillance_hazards(doc, sym)
    toks = list(dict.fromkeys(list(tokens) + [str(z) for z in (flags or [])]))
    block, unknown, info = [], [], []
    for tok in toks:
        if tok == 'GSM': block.append('on the GSM list')
        elif tok.startswith('ASM') and tok[3:].isdigit():
            n = int(tok[3:])
            (block if n >= 2 else info).append(f'ASM stage {n}' + ('' if n >= 2 else ' (flag only)'))
        elif tok in BLOCK_TOKENS: block.append({'T2T': 'trade-to-trade series', 'BE': 'BE series', 'BZ': 'BZ series', 'CIRCUIT_2PCT': '2% price band'}[tok])
    stage = (doc['stageNum'].get('ASM') or {}).get(sym)
    if sym in lists['ASM'] and (not isinstance(stage, int) or isinstance(stage, bool) or stage < 1):
        unknown.append('on the ASM list but the stage is not in the feed')
    return block, unknown, info


def first_supply(highs, entry):
    """Nearest swing high above entry (5-bar swings, last 250 bars, +0.25% buffer); same rule as build_setups (swing_highs + first_supply)."""
    h = np.nan_to_num(np.asarray(highs, dtype='float64'), nan=0.0); k = SWING_K
    lo = max(k, len(h) - ROOM_LOOK)
    peaks = [h[i] for i in range(lo, len(h) - k) if h[i] > h[i - k:i].max() and h[i] > h[i + 1:i + 1 + k].max()]
    return min((float(x) for x in peaks if x > entry * ROOM_BUFFER), default=None)


def session_after(date_str: str, k: int, calendar=None):
    """(date of the k-th session after date_str, note). Order of authority: (1) the bhav session calendar when it already holds that session
    (every historical replay); (2) weekday rule + web/tools/nse_holidays.json; (3) for a year the holiday file lacks, weekdays only, and the
    note says so. The note is None when the date is exact."""
    d0 = date_str[:10]
    if calendar and d0 in calendar:
        i = list(calendar).index(d0)
        if i + k < len(calendar): return calendar[i + k], None
    import stamps
    d = dt.date.fromisoformat(d0); n = 0; approx = set()
    while n < k:
        d += dt.timedelta(days=1)
        try:
            trading = stamps.is_trading_day(d)
        except RuntimeError:
            trading = d.weekday() < 5
        if d.weekday() < 5 and not stamps.calendar_exact(d): approx.add(str(d.year))   # a year without an official NSE list (missing or unverified)
        if trading: n += 1
    return d.isoformat(), (f"weekday rule only: no official NSE holiday list for {', '.join(sorted(approx))} in nse_holidays.json" if approx else None)


SIZED_STATUSES = ('READY', 'ARMED', 'ACT')    # M2: only these may carry shares (ACT is the snipe engine's armed status)


def status_for(state: str, act_ok: bool = True) -> str:
    """ACT only in STRIKE and only when the feature is PROVEN in the registry (`act_ok`, registry.can_act); otherwise STALK. Unknown state -> UNKNOWN."""
    return ('ACT' if (state == 'STRIKE' and act_ok) else 'STALK') if state in SIZE_MULT else 'UNKNOWN'


def size_multiplier(state: str, brake: Optional[float] = None) -> float:
    """Regime size multiplier (STRIKE 1.0, RECOVERY 0.5, NORMAL 0.5, FLUSH 0). The live-evidence brake (spec section 4) scales STRIKE only."""
    base = SIZE_MULT.get(state, 0.0)
    return base * float(brake) if state == 'STRIKE' and brake is not None else base


def brake_from_summary(summary):
    """(factor, info) from the ledger summary's `brake` block; (1.0, None) when there is no summary yet."""
    b = (summary or {}).get('brake') if isinstance(summary, dict) else None
    if isinstance(b, dict) and isinstance(b.get('strikeMultiplier'), (int, float)):
        return float(b['strikeMultiplier']), b
    return 1.0, None


# ---------------------------------------------------------------- W3b: ranking tiers, event status, theme handshake, edge fields (ranking / labels / display only)
THEME_BOOST = 0.05                 # PROVISIONAL - untested: added to the impulse ER of a SILENT_SURGE / PRE_ROTATION theme's stock
RESULTS_TIER_SESSIONS = 1          # PROVISIONAL - untested: results 0..1 sessions ahead demote (event_guard marks 0-1 HIGH, 2-3 MEDIUM)
PENALTY_THEMES = ('ROLLING_OVER',)                  # PROVISIONAL - untested: demote tier 5 for every setup
BREAKOUT_ARCHETYPES = ('TIGHT_PIVOT', 'HTF_POWER')  # PROVISIONAL - untested: FADE_PRONE ("buy dips, not breakouts") demotes only these; pullback / reclaim setups are not penalised


def theme_penalised(status, archetype=None) -> bool:
    """Tier-5 demotion: ROLLING_OVER for every setup; FADE_PRONE only for a breakout archetype (LP, UR_PULLBACK, dEP and the other pullbacks are exactly what a fade-prone theme favours)."""
    return status in PENALTY_THEMES or (status == 'FADE_PRONE' and archetype in BREAKOUT_ARCHETYPES)
BOOST_THEMES = ('SILENT_SURGE', 'PRE_ROTATION')     # PROVISIONAL - untested: small boost and the "bought quietly" chip
QUIET_CHIP = 'Theme being bought quietly'
FAST_RULE = 'take T1 at +1R, time stop day 3'
LET_RUN_RULE = 'trail the stop, do not cap at T1'


def rank_tiers(c: dict) -> tuple:
    """0/1 flags, worst tier last: (supply wall or gave it back, results 0-1 sessions ahead, footprint DISTRIBUTION, trigger not RECLAIMED, theme ROLLING_OVER; FADE_PRONE only for a breakout archetype).
    A missing field never demotes (an unknown event or theme is shown as unknown, not as a penalty)."""
    away = c.get('eventSessionsAway')
    results_soon = c.get('eventStatus') == 'RESULTS_AHEAD' and (away is None or 0 <= away <= RESULTS_TIER_SESSIONS)
    return (int(bool(c.get('supplyWall') or c.get('gaveItBack'))),
            int(results_soon),
            int((c.get('footprint') or {}).get('latest') == 'DISTRIBUTION'),
            int(bool(c.get('trigger')) and c['trigger'].get('status') != 'RECLAIMED'),
            int(theme_penalised(c.get('themeStatus'), c.get('archetype'))))


def rank_demotions(c: dict) -> list:
    """Plain-English reasons for each tier a candidate sits in (empty = no demotion); parallel to rank_tiers."""
    t = rank_tiers(c)
    out = []
    if t[0]:
        out.append('supply wall above' if c.get('supplyWall') else 'closed below a jump day it gave back')
    if t[1]:
        a = c.get('eventSessionsAway')
        out.append('results today' if a == 0 else f"results in {a} session{'s' if a != 1 else ''}" if a else 'results imminent')
    if t[2]:
        out.append("today's footprint is distribution")
    if t[3]:
        out.append('waiting to reclaim')
    if t[4]:
        out.append(f"theme {str(c.get('themeStatus')).lower().replace('_', ' ')}")
    return out


def rank_key(c: dict):
    """Demotion tiers (rank_tiers), then prior impulse ER (+ the small theme boost), ER60, RS63, theme breadth, symbol. Missing values sort last."""
    er, th, imp = c.get('er60'), c.get('themeBreadth'), c.get('impulseEr')
    boost = THEME_BOOST if c.get('themeStatus') in BOOST_THEMES else 0.0
    return (*rank_tiers(c), -(round(imp + boost, ER_ROUND) if imp is not None else -9.0), -(round(er, ER_ROUND) if er is not None else -9.0),
            -c['rs63'], -(th if th is not None else -1.0), c['s'])


_EVENT_CACHE: dict = {}


def load_event_feeds(ep_path: Optional[str] = None, ann_path: Optional[str] = None):
    """RAW results feeds for event status: dict(filings={sym: [event_guard filing rows]}, meetings={sym: [(intimated ts, meeting date, purpose)]}, ok, warnings, label).
    The BOARD_MEETING rows keep every intimation so a later session can pick the latest one it could have seen (a postponement moves the date).
    Cached per process by file mtime. ok is False when either feed is missing: the status is then unknown, never CLEAR."""
    ep, ann = ep_path or EP_FEED, ann_path or ANN_FEED
    key = (ep, ann, tuple(os.path.getmtime(p) if os.path.exists(p) else None for p in (ep, ann)))
    if key in _EVENT_CACHE: return _EVENT_CACHE[key]
    warns: list = []
    rows, _ = EG.load_filings([ep], warns)
    filings: dict = {}
    for f in rows: filings.setdefault(f['s'], []).append(f)
    meetings: dict = {}
    if os.path.exists(ann):
        with open(ann, encoding='utf-8', errors='replace') as fh:
            for line in fh:
                if '"BOARD_MEETING"' not in line: continue
                try:
                    x = json.loads(line)
                except ValueError:
                    continue
                if isinstance(x, dict) and x.get('kind') == 'BOARD_MEETING' and x.get('is_results') and x.get('meeting_date') and x.get('symbol'):
                    meetings.setdefault(x['symbol'], []).append((x.get('ts') or '', x['meeting_date'], x.get('purpose') or 'Financial Results'))
    else:
        warns.append(f'announcements feed missing: {ann}')
    out = dict(filings=filings, meetings=meetings, ok=bool(os.path.exists(ep) and os.path.exists(ann)), warnings=warns,
               label=os.path.relpath(ep, SAT).replace('\\', '/'))
    _EVENT_CACHE.clear(); _EVENT_CACHE[key] = out
    return out


def event_status(sym: str, session: str, feeds: Optional[dict], cal) -> dict:
    """eventStatus / eventChip / eventDate / eventSessionsAway from event_guard.classify over the raw feeds (no in_play.json, no event_guard.json).
    No lookahead: only intimations and filings dated on or before `session` are read (classify enforces it too). Unknown feeds -> all None + eventNote."""
    if not feeds or not feeds.get('ok'):
        return dict(eventStatus=None, eventChip=None, eventDate=None, eventSessionsAway=None, eventNote='results feeds missing: event status unknown')
    seen = [m for m in feeds['meetings'].get(sym, []) if m[0][:10] <= session]
    ahead = []
    if seen:
        ts, md, purpose = max(seen, key=lambda m: m[0])
        d = EG._parse_date(md)
        if d is not None: ahead = [dict(s=sym, date=d, purpose=purpose, intimated=ts[:10])]
    r = EG.classify(sym, session, ahead, feeds['filings'].get(sym, []), cal, feeds.get('label') or 'results feed')
    return dict(eventStatus=r['eventStatus'], eventChip=r['chip'], eventDate=r['eventDate'], eventSessionsAway=r['sessionsAway'], eventNote=None)


def _read_doc(path: str):
    if not os.path.exists(path): return None
    try:
        with open(path, encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def theme_index(doc) -> dict:
    """{bySym, byName} over the sub-industry lens of a theme_tells document (the lens the snipe `theme` field uses)."""
    by_sym, by_name = {}, {}
    for rec in ((doc or {}).get('themes') or {}).values():
        if not isinstance(rec, dict) or rec.get('lens') != 'sub': continue
        by_name[rec.get('name')] = rec
        for s in rec.get('memberSyms') or []: by_sym.setdefault(s, rec)
    return dict(bySym=by_sym, byName=by_name)


def theme_status_of(rec: dict) -> str:
    """One word per theme, first match: ROLLING_OVER (exit pressure), FADE_PRONE (follow-through tag), SILENT_SURGE, PRE_ROTATION, TRENDING, else NEUTRAL."""
    if (rec.get('exitPressure') or {}).get('state') == 'ROLLING_OVER': return 'ROLLING_OVER'
    if rec.get('tag') == 'FADE_PRONE': return 'FADE_PRONE'
    if (rec.get('silentSurge') or {}).get('flag'): return 'SILENT_SURGE'
    if rec.get('preRotation'): return 'PRE_ROTATION'
    if rec.get('tag') == 'TRENDING': return 'TRENDING'
    return 'NEUTRAL'


def _pct(x):
    return None if x is None else f'{round(x * 100):.0f}%'


def theme_handshake(sym: str, theme_name, session: str, doc, idx: Optional[dict] = None) -> dict:
    """The top-down read for one stock: themeStatus, themeAsOf, themeLabel ("theme as of <date>" when the file is for an earlier session),
    themeBoost, exitStyle FAST / LET_RUN / None and a plain exitWhy. A file for a LATER session is never used (no future data);
    a missing or unmatched theme gives themeStatus None and the reason."""
    none = dict(themeStatus=None, themeAsOf=None, themeLabel=None, themeBoost=0.0, themeExit=None, themeExitWhy=None, themeReason=None)
    if not isinstance(doc, dict) or not isinstance(doc.get('themes'), dict):
        return dict(none, themeReason='theme_tells.json missing or unreadable')
    ds = str(doc.get('session') or '')[:10]
    if not ds: return dict(none, themeReason='theme_tells.json has no session')
    if ds > session: return dict(none, themeReason=f'theme_tells.json is for {ds}, after {session}: not used (no future data)')
    idx = idx or theme_index(doc)
    rec = idx['bySym'].get(sym) or idx['byName'].get(theme_name)
    if rec is None: return dict(none, themeAsOf=ds, themeReason='no theme record (the theme has fewer than 5 liquid members)')
    st = theme_status_of(rec)
    label = None if ds == session else f'theme as of {ds}'
    name = rec.get('name') or theme_name or 'The theme'
    ft = rec.get('followThroughRate')
    style = why = None
    if st == 'ROLLING_OVER':
        ep = rec.get('exitPressure') or {}
        style = 'FAST'
        why = f"{name} is rolling over ({ep.get('on')} of {ep.get('of')} exit signs): take T1 at +1R and exit by day 3; do not wait for the full target"
    elif st == 'FADE_PRONE':
        style = 'FAST'
        why = f"{name}'s breakouts rarely hold ({_pct(ft)} still above the breakout close 5 sessions later): take T1 at +1R and exit by day 3"
    elif st == 'TRENDING' and rec.get('exitMode') == 'LET_RUN':
        style = 'LET_RUN'
        why = f"{name}'s breakouts hold ({_pct(ft)}) and breadth just thrust: trail the stop, do not cap at T1"
    if why and label: why = f'{why} ({label})'
    return dict(themeStatus=st, themeAsOf=ds, themeLabel=label, themeBoost=THEME_BOOST if st in BOOST_THEMES else 0.0,
                themeExit=style, themeExitWhy=why, themeReason=None)


def rs_quality_field(doc, sym: str, session: str):
    """(rsQuality | None, reason | None): dict(class=<FRESH_EARNED / SPENT / BORROWED / LAGGARD / None>, rsFp). Null plus a reason when the
    file is for another session (a different day's RS state is not this day's), missing, or does not hold the symbol."""
    if not isinstance(doc, dict): return None, 'rs_quality.json missing or unreadable'
    ds = str((doc.get('meta') or {}).get('session') or '')[:10]
    if ds != session: return None, f'rs_quality.json is for {ds or "an unknown session"}, not {session}'
    q = (doc.get('stocks') or {}).get(sym)
    if not isinstance(q, dict): return None, 'not in rs_quality.json (illiquid, or no bar on the session)'
    return {'class': q.get('state'), 'rsFp': q.get('rsFp')}, None


def confluence_field(market, sym: str, t: int) -> dict:
    """dict(count, present, text) from jlaw_edges.confluence (the same function the jlaw study uses); count None + the reason when it cannot be read.
    Display only: nothing gates on it."""
    try:
        r = JL.confluence(market, sym, t)
    except Exception as e:  # noqa: BLE001  a display field must never take the snipe list down
        return dict(count=None, present=[], text=f'support stack not computed: {type(e).__name__}')
    if not r.get('available'): return dict(count=None, present=[], text=r.get('reason') or 'support stack not computable')
    return dict(count=r['count'], present=list(r['present']), text=r['text'])


def _rescue_split(c, h, l, max_rounds: int = 3):
    """Rescale a series across a corporate-action break that adr.py recognises (reason ok_split_rescaled). Returns (c, h, l) adjusted, or None
    when a >21.5% jump in the last 250 sessions remains that adr.py cannot explain."""
    c, h, l = c.copy(), h.copy(), l.copy()
    for _ in range(max_rounds):
        with np.errstate(all='ignore'), warnings.catch_warnings():
            warnings.simplefilter('ignore')
            r = c[1:] / c[:-1] - 1.0
            worst = np.nanmax(np.abs(r[HIST_MIN - JUMP_LOOK - 1:])) if np.isfinite(r[HIST_MIN - JUMP_LOOK - 1:]).any() else np.nan
        if not worst > JUMP: return c, h, l
        det = adr.adr20_detail(h, l, c)
        if det.reason != adr.OK_RESCALED or det.snapped_ratio is None or det.break_back is None: return None
        valid = [i for i in range(len(c)) if np.isfinite(c[i]) and np.isfinite(h[i]) and np.isfinite(l[i]) and c[i] > 0 and l[i] > 0 and h[i] >= l[i]]
        pos = len(valid) - 1 - int(det.break_back)
        if pos < 0: return None
        brk = valid[pos]                          # first bar on the new price scale
        c[:brk] *= det.snapped_ratio; h[:brk] *= det.snapped_ratio; l[:brk] *= det.snapped_ratio
    with np.errstate(all='ignore'), warnings.catch_warnings():
        warnings.simplefilter('ignore')
        r = c[1:] / c[:-1] - 1.0
        worst = np.nanmax(np.abs(r[HIST_MIN - JUMP_LOOK - 1:])) if np.isfinite(r[HIST_MIN - JUMP_LOOK - 1:]).any() else np.nan
    return (c, h, l) if not worst > JUMP else None


def jsonable(o):
    """Plain python containers/scalars (numpy scalars and arrays converted) so json.dump never needs a default handler."""
    if isinstance(o, dict): return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [jsonable(v) for v in o]
    if isinstance(o, np.generic): return o.item()
    if isinstance(o, np.ndarray): return [jsonable(v) for v in o.tolist()]
    return o


def _fail(out: dict, reason: str) -> dict:
    out.update(status='UNKNOWN', sizeMultiplier=0.0, reason=reason, candidates=[], blocked=[])
    out['notes'] = list(out.get('notes') or []) + [reason]
    return out


def _round(x, nd=2):
    return None if x is None or not np.isfinite(x) else round(float(x), nd)


# ---------------------------------------------------------------- the scan
def scan(p: RGM.Panel, t: int, regime: Optional[dict], *, surveillance=None, fno=None, themes=None, series_flags=None,
         ledger_summary=None, capital: Optional[float] = None, risk_pct: Optional[float] = None, check_hazards: bool = True,
         display: Optional[bool] = None, events: Optional[dict] = None, theme_doc: Optional[dict] = None, rs_doc: Optional[dict] = None) -> dict:
    """LEADER_PULLBACK on row t of the panel. `regime` = compute_regime()/regime_series() dict (needs state, daysSinceFlush).
    check_hazards=False is for historical replays only (the ASM/GSM lists of the past are not available); the result then says so.
    `display` (default = check_hazards) switches the W3b display fields on: event status, theme handshake, confluence, rs_quality. Replays leave them off.
    `events` (load_event_feeds shape), `theme_doc` (theme_tells.json) and `rs_doc` (rs_quality.json) are injectable; None reads the file."""
    session = p.dates[t]; notes: list = []
    prof = P.load()                                      # EGE W0: the selected risk profile; callers may still pass their own capital / risk_pct
    capital = prof.capital if capital is None else capital
    risk_pct = prof.risk_pct if risk_pct is None else risk_pct
    show = check_hazards if display is None else bool(display)
    state = (regime or {}).get('state') or 'UNKNOWN'
    if state not in SIZE_MULT: state = 'UNKNOWN'
    dsf = (regime or {}).get('daysSinceFlush')
    brake, brake_info = brake_from_summary(ledger_summary)
    mult = size_multiplier(state, brake)
    ev = RG.evidence(FEATURE_ID)                         # W4c: the registry decides whether this setup may produce ACT (PROVEN only)
    act_ok = RG.can_act(FEATURE_ID, ledger_summary=ledger_summary)
    out = dict(session=session, tag=TAG, rule=RULE, status=status_for(state, act_ok), sizeMultiplier=mult, brake=brake_info, evidence=ev,
               regime=dict(state=state, daysSinceFlush=dsf, label=(regime or {}).get('label'), reason=(regime or {}).get('reason')),
               sizing=dict(profile=prof.name + (' (default, owner decision pending)' if prof.name == P.LEGACY else ''), capital=capital, riskPct=risk_pct,
                           maxOpenHeatPct=prof.heat_pct, maxConcurrent=prof.max_positions, adtvCapPct=prof.adtv_cap * 100),
               candidates=[], blocked=[], universe={}, notes=notes, hazardsChecked=bool(check_hazards), footprint='strip: bhav_store + footprint.py')
    if state == 'UNKNOWN': notes.append(f"regime unknown: {(regime or {}).get('reason') or 'no regime supplied'}")
    if brake_info is None: notes.append('live-evidence brake: no ledger summary yet, factor 1.0')
    if state == 'STRIKE' and not act_ok: notes.append(f"ACT withheld: {FEATURE_ID} is {ev['status']} in the feature registry (only PROVEN may produce ACT); candidates are STALK")
    if t < HIST_MIN: return _fail(out, f'only {t + 1} sessions up to {session}; LEADER_PULLBACK needs {HIST_MIN + 1}')

    a, tt = t - HIST_MIN, HIST_MIN
    C, Hh, L = p.close[a:t + 1].copy(), p.high[a:t + 1].copy(), p.low[a:t + 1].copy()
    liq = RGM.liquid_row(p, t)
    hist = liq & np.isfinite(C[0])
    with np.errstate(all='ignore'), warnings.catch_warnings():
        warnings.simplefilter('ignore')
        R1 = np.full(C.shape, np.nan); R1[1:] = C[1:] / C[:-1] - 1.0
        jmax = np.nanmax(np.abs(R1[tt - JUMP_LOOK:]), axis=0)
    jump = hist & (jmax > JUMP)
    rescued = np.zeros(C.shape[1], dtype=bool)
    for j in np.where(jump)[0]:
        res = _rescue_split(C[:, j], Hh[:, j], L[:, j])
        if res is not None:
            C[:, j], Hh[:, j], L[:, j] = res; rescued[j] = True; jump[j] = False
    if rescued.any(): notes.append(f'{int(rescued.sum())} split-adjusted via adr.py: {", ".join(sorted(str(s) for s in p.syms[rescued])[:8])}')
    ok = hist & ~jump
    with np.errstate(all='ignore'), warnings.catch_warnings():
        warnings.simplefilter('ignore')
        rs63 = C[tt] / C[tt - 63] - 1.0; rs5 = C[tt] / C[tt - 5] - 1.0
        p63, p5 = rank_pct(rs63, ok), rank_pct(rs5, ok)
        s50, s50p = RGM.sma_at(C, tt), RGM.sma_at(C, tt - SMA_LAG)
        lp = ok & (p63 >= LP_RS63_MIN) & (p5 <= LP_RS5_MAX) & (C[tt] > s50) & (s50 > s50p)
    out['universe'] = dict(liquid=int(liq.sum()), rankBase=int(ok.sum()), lpQualified=int(lp.sum()))

    tb: dict = {}
    if themes:
        grp: dict = {}
        okb = liq & np.isfinite(s50) & np.isfinite(C[tt])
        for j in np.where(okb)[0]:
            th = themes.get(str(p.syms[j]))
            if th:
                g = grp.setdefault(th, [0, 0]); g[0] += 1; g[1] += int(C[tt, j] > s50[j])
        tb = {th: (100.0 * ab / n_, n_) for th, (n_, ab) in grp.items() if n_ >= THEME_MIN_N}
    else:
        notes.append('theme map unavailable: theme-breadth tiebreak skipped')
    if check_hazards and series_flags is None: notes.append('T2T/BE series flags not supplied: only ASM/GSM checked')
    if not check_hazards: notes.append('hazards not checked (historical replay: past ASM/GSM lists are not available)')

    cands, blocked = [], []
    sleeve_ctx: dict = {}                              # symbol -> sizing context of every candidate sized inside the experiment sleeve
    try:
        today_bars = (_bhav_day(session) or {}) if lp.any() else {}
    except Exception:  # display-only trigger: a failed bhavcopy read cannot change entry eligibility
        today_bars = {}
    mkt = cal_ev = th_idx = None
    if show and lp.any():                                   # W3b display inputs, read once per scan; none of them can change eligibility
        try:
            events = events if events is not None else load_event_feeds()
            cal_ev = EG.TradingCalendar(SAT, [])
        except Exception as e:  # noqa: BLE001
            events = None; notes.append(f'event status unavailable: {type(e).__name__}: {e}')
        theme_doc = theme_doc if theme_doc is not None else _read_doc(THEME_PATH)
        th_idx = theme_index(theme_doc)
        rs_doc = rs_doc if rs_doc is not None else _read_doc(RSQ_PATH)
        try:
            mkt = JL.Market.from_panel(p)
        except Exception as e:  # noqa: BLE001
            notes.append(f'support confluence unavailable: {type(e).__name__}: {e}')
        if events is not None and not events.get('ok'): notes.append('results feeds missing: event status unknown')
        ds = str((theme_doc or {}).get('session') or '')[:10]
        if not ds: notes.append('theme_tells.json missing: theme handshake skipped')
        elif ds > session: notes.append(f'theme_tells.json is for {ds}, after {session}: theme handshake skipped (no future data)')
        elif ds < session: notes.append(f'theme as of {ds} (theme_tells.json is for an earlier session)')
    # PE_SURVIVAL rule 7: the theme cap reads the real open book plus this loop's earlier allocations (pe_survival.open_book / book_allocate)
    book = SURV.open_book(session, lambda s_: themes.get(s_) if themes else None, SURV.context(session, capital)['idx']) if prof.name != P.LEGACY else []
    for j in np.where(lp)[0]:
        sym = str(p.syms[j]); e = float(C[tt, j])
        wb, wu, warn, info = [], [], [], []
        if check_hazards:
            hb, hu, info = hazard_status(sym, surveillance, None if series_flags is None else series_flags.get(sym))
            wb += hb; wu += hu
        lock = circuit_lock(Hh[tt, j], L[tt, j], e, C[tt - 1, j])
        if lock:
            if fno is None: wu.append(f'looks circuit-locked ({lock}) and the F&O list is missing')
            elif sym.upper() not in fno: wb.append(f'circuit-locked, UNBUYABLE: {lock}')
        sl = slice(tt - 39, tt + 1)
        adr_pct = adr.adr20_pct(Hh[sl, j], L[sl, j], C[sl, j])
        adr_abs = adr_pct / 100.0 * e if adr_pct is not None else None
        if adr_abs is None or not np.isfinite(adr_abs) or adr_abs <= 0:
            adr_pct = adr_abs = None
            wu.append('ADR20 not computable (bad, missing or nonpositive range)')
        lows5 = L[tt - STOP_LOOK + 1:tt + 1, j]
        stop = float(np.min(lows5)) if np.isfinite(lows5).all() else None
        risk_qual = None
        if stop is None: wu.append('unknown: missing low in 5-session stop window')
        else:
            risk_qual = e - stop
            if not risk_qual > 0: wb.append('close is at or below the 5-session low (no stop distance)')
            elif adr_abs is not None:
                if risk_qual < ADR_FLOOR * adr_abs: wb.append(f'stop distance {risk_qual / adr_abs:.2f} ADR is under the {ADR_FLOOR} ADR floor')
        base = dict(s=sym, px=round(e, 2), rs63=_round(p63[j], 1), rs5=_round(p5[j], 1))
        if wb:
            blocked.append(dict(base, reasons=wb)); continue
        thn = themes.get(sym) if themes else None
        tbv = tb.get(thn) if thn else None
        c = dict(base, tag=TAG, theme=thn, themeBreadth=_round(tbv[0], 1) if tbv else None, themeN=tbv[1] if tbv else None,
                  er60=_round(efficiency(C[:, j], ER_N), 3), impulseEr=_round(prior_impulse_er(C[:, j]), 3),
                  adrPct=_round(adr_pct, 2), splitAdjusted=bool(rescued[j]), regime=state, hazardInfo=info or None, evidence=ev,
                  supplyWall=False, timeStopAboveSupply=False, gaveItBack=gave_it_back(C[:, j], L[:, j]),
                  trigger=reclaim_trigger(getattr(today_bars.get(sym), 'o', None), Hh[tt, j], L[tt, j], e))
        c['chips'] = ['GAVE IT BACK'] if c['gaveItBack'] else []
        c['hint'] = 'The current close is below the low of a jump day in the last 40 sessions' if c['gaveItBack'] else None
        if show:                                           # W3b: labels and ranking inputs only
            c.update(event_status(sym, session, events, cal_ev) if cal_ev is not None else
                     dict(eventStatus=None, eventChip=None, eventDate=None, eventSessionsAway=None, eventNote='event status unavailable'))
            c.update(theme_handshake(sym, thn, session, theme_doc, th_idx))
            if c['themeStatus'] in BOOST_THEMES: c['chips'].append(QUIET_CHIP)
            c['rsQuality'], c['rsQualityReason'] = rs_quality_field(rs_doc, sym, session)
            c['confluence'] = (confluence_field(mkt, sym, t) if (mkt is not None and not rescued[j]) else
                               dict(count=None, present=[], text='support stack not computed: series was split-adjusted' if rescued[j] else 'support stack not computed'))
        fp = footprint(sym, dict(dates=p.dates[a:t + 1], high=Hh[:, j], low=L[:, j], close=C[:, j], turn=p.turn[a:t + 1, j]))
        if fp is not None: c['footprint'] = fp
        if wu:
            c.update(status='UNKNOWN', rank=None, sizeMultiplier=0.0, reasons=wu, unknown=wu, warnings=[], plan=None)
            cands.append(c); continue
        if state == 'UNKNOWN':
            c.update(status='UNKNOWN', rank=None, sizeMultiplier=0.0, unknown=[f"regime unknown: {(regime or {}).get('reason') or 'none supplied'}"],
                     reasons=[f"regime unknown: {(regime or {}).get('reason') or 'none supplied'}"], warnings=[], plan=None)
            cands.append(c); continue
        h_val = float(Hh[tt, j]) if np.isfinite(Hh[tt, j]) else e
        entry_fillable = round(max(h_val * 1.001, h_val + 0.05), 2)
        shade_info = dict(moved=False)
        if prof.name != P.LEGACY:                                          # PE_SURVIVAL rule 5 (selected profiles only): a stop 0-0.5% above a round number moves below it
            stop, shade_info = SURV.shade_round_stop(stop, entry_fillable)
        risk = entry_fillable - stop
        room_p = first_supply(Hh[:, j], entry_fillable)
        room = dict(firstSupplyPrice=_round(room_p), firstSupplyR=_round((room_p - entry_fillable) / risk) if room_p else None, openSky=room_p is None)
        c['supplyWall'] = bool(room['firstSupplyR'] is not None and room['firstSupplyR'] < 1.0)
        c['timeStopAboveSupply'] = bool(room['firstSupplyR'] is not None and room['firstSupplyR'] < 0.5)
        if c['timeStopAboveSupply']:
            note = 'The day-3 +0.5R hurdle is above the first supply level'
            c['hint'] = '; '.join(x for x in (c['hint'], note) if x)
            warn.append(note)
        if c['supplyWall']:
            warn.append(f"first supply only {room['firstSupplyR']:.2f}R above entry (warning, not a gate)")
        cal = p.dates[t:]                                   # later sessions are known when this is a replay
        (ts_date, n1), (mh_date, n2) = session_after(session, TIME_STOP_DAY, cal), session_after(session, MAX_HOLD_DAY, cal)
        if n1 or n2: warn.append(f'exit dates approximate: {n1 or n2}')
        med_turn = float(np.nanmedian(p.turn[t - RGM.LIQ_WINDOW + 1:t + 1, j])) * 1e5
        # EGE W0: the one size formula (risk_profile.size). Evidence maturity from the registry status; legacy AGGRESSIVE ignores it (no sleeve, every call sized
        # as before), so its shares / binding are what the inline code produced. BALANCED / HIGH / ULTRA_HIGH size this call inside the experiment sleeve.
        # PE_SURVIVAL (web/tools/pe_survival.py): the profile size with RC_t, loss halving, liquidity, turnover gate, gap buffer, EQ / circuit validator,
        # pre-earnings trim and theme cap. Every rule that bounded the size is listed in plain words (bindingRules); 'binding' stays the one-line text the UI reads.
        sym_ = str(p.syms[j]); sctx = SURV.context(session, capital); idx_ = sctx['idx']
        dates_ = SURV.event_dates(sym_, session, idx_)
        nxt_ = min((d_ for d_ in dates_ if d_ >= session), default=None)
        sz = SURV.size_entry(dataclasses.replace(prof, capital=capital, risk_pct=risk_pct), symbol=sym_, cell_evidence=P.maturity(ev['status']),
                             regime=state, brake=brake if state == 'STRIKE' else 1.0, entry=entry_fillable, stop=stop, rc_t=sctx['rc_t'], rc0=sctx['rc']['rc0'],
                             loss_mult=sctx['loss']['mult'], conv_mult=sctx['conv']['applied_mult'], turnover_cr=med_turn / 1e7,
                             mcap_cr_val=SURV.mcap_cr(sym_, entry_fillable, session, idx_), adv_shares=med_turn / entry_fillable, mdvt_rs=med_turn,
                             series='EQ' if series_flags is not None else None, circuit_locked=bool(lock), band_pct=None, washout=False, cascade=None,
                             pre_trim=SURV.pre_earnings_trim(session, dates_),
                             theme_info=SURV.theme_check(sym_, (themes or {}).get(sym_) if themes else None, nxt_, book, sctx['rc_t']))
        shares, rules, bind = sz['shares'], list(sz['binding']), sz['bindingCap']
        mat = P.maturity(ev['status']); sleeve_f = prof.sleeve_factor(mat)       # EXPERIMENTAL / HISTORICALLY_STUDIED under a gated profile: risk x the sleeve multiplier
        # M2 (owner rule, 2026-11-01): the pilot sleeve still sizes, but only a READY / ARMED card. ACT is this engine's armed status; STALK sizes 0.
        status_now = status_for(state, act_ok)
        if shares and status_now not in SIZED_STATUSES:
            shares, bind, rules = 0, 'status', [f'status {status_now} is not READY/ARMED']
            sz = dict(sz, reason=f'status {status_now} is not READY/ARMED: sized 0')
        if sleeve_f != 1.0 and shares > 0: sleeve_ctx[c['s']] = dict(risk=risk, entry=entry_fillable)

        # Risk vetoes on size, not ranking (Item 3 & 4)
        veto_reason = None
        results_ahead = bool(c.get('eventStatus') == 'RESULTS_AHEAD' and (c.get('eventSessionsAway') is None or 0 <= c.get('eventSessionsAway') <= 1))
        is_dist = bool((c.get('footprint') or {}).get('latest') == 'DISTRIBUTION')
        port_full, port_reason = check_portfolio_capacity()
        locked, lock_reason = check_loss_lock(cal[1] if len(cal) > 1 else None)

        if lock or any('circuit-locked' in str(x) for x in wb):
            veto_reason = f'circuit-locked or UNBUYABLE: {lock}'
        elif results_ahead:
            veto_reason = 'results 0-1 sessions ahead (eventStatus RESULTS_AHEAD)'
        elif c['supplyWall']:
            veto_reason = f"firstSupplyR < 1.0 (supplyWall {room['firstSupplyR']:.2f}R)"
        elif is_dist:
            veto_reason = "today's footprint is DISTRIBUTION"
        elif port_full:
            veto_reason = "portfolio full"
        elif locked:
            veto_reason = "risk limit lock"

        sleeve_txt = f' x {sleeve_f:g} experiment sleeve ({mat})' if sleeve_f != 1.0 else ''
        if veto_reason:
            shares = 0
            bind = 'veto'
            size_dict = dict(shares=0, qty=0, riskRupees=0, notional=0, binding='veto', sizeVetoReason=veto_reason,
                             basis=f'{capital:,.0f} capital, {risk_pct:g}% risk x {mult:g} regime/brake multiplier{sleeve_txt}, veto: {veto_reason}')
        else:
            size_dict = dict(shares=shares, qty=shares, riskRupees=round(shares * risk), notional=round(shares * entry_fillable), binding=bind, sizeVetoReason=None,
                             basis=f'{capital:,.0f} capital, {risk_pct:g}% risk x {mult:g} regime/brake multiplier{sleeve_txt}, {prof.capacity["max_pct_of_mdvt"]:g}% of 20-day traded value')
            if shares == 0: size_dict['sizeReason'] = sz['reason']           # why a plan sizes 0 (regime, evidence, capacity, ...) - never a silent zero
        size_dict['label'] = ('FULL' if mat == 'SUPPORTED' else 'PILOT') if size_dict['shares'] > 0 else 'NONE'   # M2: every not-SUPPORTED size is PILOT
        if prof.name != P.LEGACY:    # PE_SURVIVAL keys exist only under a selected profile: AGGRESSIVE output keeps its exact previous schema
            size_dict.update(bindingRules=[veto_reason] if veto_reason else rules, profileRiskRs=sz.get('profileRiskRs'),
                             rcAdjustedRiskRs=sz.get('rcAdjustedRiskRs'), gapBuffer=sz.get('gapBuffer'), stopShade=shade_info, unknown=sz.get('unknown') or [])

        c['sizeVetoReason'] = veto_reason
        if prof.name != P.LEGACY:    # this candidate's final stop-risk counts against the theme for the candidates after it in this loop
            SURV.book_allocate(book, sym_, (themes or {}).get(sym_) if themes else None, nxt_, sz['riskRs'] if (shares > 0 and not veto_reason) else 0)

        plan = dict(entry=round(entry_fillable, 2), entryBasis="buy-stop above today's high, next session",
                    entryAlt="today's close (not fillable after 18:00)", entryNextOpen="next open: acceptable, untested",
                    stop=round(stop, 2), stopBasis='5-session low',
                    risk=round(risk, 2), riskPct=round(risk / entry_fillable * 100, 2), riskAdr=round(risk / adr_abs, 2),
                    timeStop=dict(day=TIME_STOP_DAY, date=ts_date, level=round(entry_fillable + TIME_STOP_R * risk, 2), rule='exit at the day-3 close if it is below +0.5R'),
                    maxHold=dict(day=MAX_HOLD_DAY, date=mh_date, rule='otherwise exit at the day-5 close'),
                    optionalExit=dict(rule='sell half at +1R, then trail the prior-day low (max 10 sessions)', oneR=round(entry_fillable + risk, 2), tested=False),
                    room=room, size=size_dict)
        reasons = [f"RS63 {p63[j]:.0f} pct (>= 70), RS5 {p5[j]:.0f} pct (<= 50)", 'close above a rising 50-day average',
                   f"stop {risk / adr_abs:.2f} ADR under entry (floor 0.5)"]
        reasons.append({'STRIKE': f'STRIKE: day {dsf} after the flush', 'FLUSH': 'FLUSH today: list only, no entries', 'RECOVERY': f'RECOVERY: day {dsf} after the flush',
                        'NORMAL': 'NORMAL: reduced size'}[state])
        if rescued[j]: reasons.append('series rescaled across a split/bonus recognised by adr.py')
        if state == 'STRIKE' and not act_ok: reasons.append(f"ACT withheld: {FEATURE_ID} is {ev['status']} in the feature registry (only PROVEN may produce ACT)")
        c.update(status=status_for(state, act_ok), rank=None, sizeMultiplier=mult * sleeve_f, reasons=reasons, warnings=warn, unknown=[], plan=plan,
                 medTurnoverCr=(round(med_turn / 1e7, 2) if math.isfinite(med_turn) else None))     # M1: the ledger's cost tier comes from this
        if show and c.get('themeExit'):                     # display only: the theme's exit style next to the unchanged plan (plan.timeStop / optionalExit stay as built)
            fast = c['themeExit'] == 'FAST'
            c['exitPlan'] = dict(mode=c['themeExit'], rule=FAST_RULE if fast else LET_RUN_RULE, exitWhy=c['themeExitWhy'], tested=False,
                                 t1=dict(at='+1R', level=plan['optionalExit']['oneR']) if fast else None,
                                 timeStopDay=TIME_STOP_DAY if fast else None, timeStopDate=ts_date if fast else None)
        cands.append(c)
    known = sorted((c for c in cands if c['status'] != 'UNKNOWN'), key=rank_key)
    for i, c in enumerate(known, 1):
        c['rank'] = i
        c['rankDemotions'] = rank_demotions(c)
    unk = sorted((c for c in cands if c['status'] == 'UNKNOWN'), key=lambda c: c['s'])
    if prof.experiment is not None:                      # EGE W0: every profile with an experiment sleeve reports it, even when nothing sized
        open_rs = open_sleeve_heat_rs(capital)
        used = allocate_sleeve(known, sleeve_ctx, capital * prof.sleeve_heat_pct / 100.0, open_rs) if sleeve_ctx else open_rs
        out['sizing']['experimentSleeve'] = dict(heatPct=prof.sleeve_heat_pct, riskMult=prof.experiment['risk_mult'], openRs=round(open_rs, 2),
                                                 allocatedRs=round(used - open_rs, 2), capRs=round(capital * prof.sleeve_heat_pct / 100.0, 2))
    out['candidates'] = known + unk
    out['blocked'] = sorted(blocked, key=lambda b: b['s'])
    out['universe'].update(listed=len(known), unknown=len(unk), blocked=len(blocked))
    out['unknownReasons'] = sorted({r for c in unk for r in c['unknown']})
    return out


def compute_snipes(frames, upto: Optional[str] = None, *, regime: Optional[dict] = None, etf=None, **kw) -> dict:
    """Frames -> LP snipes on the last session <= upto. Never raises on bad input: returns status UNKNOWN with the reason."""
    stub = dict(session=upto, tag=TAG, rule=RULE, candidates=[], blocked=[], notes=[], universe={}, hazardsChecked=True, footprint='strip: bhav_store + footprint.py')
    try:
        p = RGM.panel(frames, upto=upto, etf=etf)
    except RGM.RegimeInputError as e:
        return _fail(dict(stub, status='UNKNOWN', sizeMultiplier=0.0, regime=dict(state='UNKNOWN', reason=str(e))), str(e))
    if upto is not None and p.dates[-1] != upto:
        r = f'no bars for {upto} (latest {p.dates[-1]})'
        return _fail(dict(stub, session=p.dates[-1], status='UNKNOWN', sizeMultiplier=0.0, regime=dict(state='UNKNOWN', reason=r)), r)
    if regime is None: regime = RGM.compute_regime(frames, upto=upto, etf=etf)
    return scan(p, len(p.dates) - 1, regime, **kw)
