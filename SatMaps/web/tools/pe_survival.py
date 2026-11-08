"""PE_SURVIVAL: the non-ergodic survival layer of the Polymorphic Engine (design/POLYMORPHIC_ENGINE_INTEGRATION_PLAN_2026-11-01.md section 0.3 and
node PE_SURVIVAL; source doc design/research/POLYMORPHIC_ENGINE_ARCHITECTURE_SOURCE_2026-11-01.md sections 4, 6 Phase 4, 7.5, 8.3).

It runs INSIDE the owner's selected risk profile (config/risk.json, ULTRA_HIGH = 2% risk / 12% heat / 8 positions, owner decision 2026-10-31).
The profile numbers are not changed here. This module only adds the survival rules on top of risk_profile.Profile.size():

  1  adjusted risk capital  RC_t = RC_0 + YTD realised P&L (RC_0 = 20% of capital by default). Zero RC means no new risk; otherwise profile risk is scaled by clamp(RC_t / RC_0, 0.5, 1.5).
  2  losses and conviction  risk halves after 3 straight losses, restores after 2 wins. Cold / Neutral / Hot and Type I/II/III are computed
                            and shown, but their multipliers stay 1.0 until 100 live journaled trades exist.
  3  liquidity cap          shares = min(risk-based, 5% x 20-day median daily volume / exit days (default 2)).
  4  cap-tier turnover gate small (<Rs 10,000 Cr mcap) >= Rs 5 Cr/day; mid (<Rs 1,00,000 Cr) >= Rs 15 Cr; large >= Rs 30 Cr.
                            Unknown mcap: the tier comes from the turnover itself (and the Rs 5 Cr floor applies).
  5  stop adjustments       gap buffer +15% of stop distance for small caps, +10% otherwise (used for qty only);
                            round-number shading: a stop 0 to 0.5% above a rupee round number is moved to 0.25 below it.
  6  order validators       hard no-averaging-down (an add below the initial entry is refused); EQ-series + circuit-band validator.
  7  caps and veto          pre-earnings trim 25% (2 sessions away) / 50% (0-1 sessions away); 10% correlated-theme cap of RC_t
                            (same theme and same results date); liquidation-cascade veto for washout-type entries (pledge rise, governance
                            shock, promoter SALE), else UNKNOWN with a reason.
  8  sizing output          every sizing output carries "binding": [...], the rules that bounded it, in plain words.

Every number here is an assumption carried from the source doc or the owner's brief, not a backtest result. Each one is named in the constants below.
Reads only (feeds, trade log). Writes nothing. Stdlib + risk_profile + guardrails.analyse_log.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import sys
from typing import Optional

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import risk_profile as RP  # noqa: E402
import guardrails as G  # noqa: E402

SAT = RP.SAT
TRADES_JSONL = os.path.join(SAT, 'design', 'data', 'positions', 'trades.jsonl')
ANN_JSONL = os.path.join(SAT, 'design', 'data', 'feeds', 'announcements.jsonl')
SHP_JSONL = os.path.join(SAT, 'design', 'data', 'feeds', 'shareholding.jsonl')
SAST_JSONL = os.path.join(SAT, 'design', 'data', 'feeds', 'sast.jsonl')

# ---- constants (all ASSUMPTIONS unless the source doc states them; owner-tunable in this file only)
RC0_PCT_DEFAULT = 20.0                 # source doc 4: RC_0 = max tolerated annual drawdown, "for example 20% of account equity"
LOSS_HALVE_STREAK = 3                  # brief 2 / W5.24: 3 straight losses halve the risk
LOSS_RESTORE_WINS = 2                  # brief 2: restore after 2 wins
CONVICTION_UNLOCK_TRADES = 100         # brief 2 / W5.17, W8.07: 100 live journaled trades before conviction multipliers may move size
COLD_DD_PCT = 3.0                      # source 4: Cold = drawdown > 3% from peak, or 3+ losses in the last 5
HOT_DD_PCT = 1.0                       # source 4: Hot = within 1% of peak and 3+ wins in the last 5
LIQ_SHARE_PCT = 5.0                    # brief 3 / source 7.5: 5% of daily volume
EXIT_DAYS_DEFAULT = 2                  # brief 3: estimated exit days
TURNOVER_GATE_CR = {'SMALL': 5.0, 'MID': 15.0, 'LARGE': 30.0}      # brief 4 / source 7.5
SMALL_MCAP_CR = 10000.0                # brief 4: small < Rs 10,000 Cr
LARGE_MCAP_CR = 100000.0               # source 7.5: midcap Rs 10,000-1,00,000 Cr
GAP_BUFFER = {'SMALL': 0.15, 'MID': 0.10, 'LARGE': 0.10}           # brief 5: +15% small caps, 10% otherwise
SHADE_WINDOW_PCT = 0.5                 # brief 5: stop within 0.5% above a round number
SHADE_OFFSET_RS = 0.25                 # brief 5: move to Rs 0.15-0.50 below the number (0.25 chosen, must stay inside that range)
THEME_CAP_PCT_RC = 10.0                # brief 7: 10% correlated-theme cap of RC_t
PRE_EARN_SESSIONS = 2                  # brief 7: results / board meeting within 2 sessions
PLEDGE_RISE_PP = 5.0                   # ASSUMPTION: promoter pledge up >= 5 percentage points quarter on quarter = pledge-rise flag
GOV_LOOKBACK_DAYS = 30                 # ASSUMPTION: governance-shock window
SAST_LOOKBACK_DAYS = 90                # ASSUMPTION: promoter SALE window
GOV_SHOCK_CATEGORIES = ('Corporate Insolvency Resolution Process', 'Action(s) taken or orders passed',
                        'Resignation of Director/KMP/SMP', 'Resignation')
WASHOUT_OWNERS = ('WASHOUT', 'STRETCH_SNAPBACK')                   # decisions.py lanes that are washout-type entries

PLAIN = {
    'risk': 'risk budget (profile risk x RC_t basis)', 'cash': 'account cash', 'adtv': 'profile participation cap (% of median traded value)',
    'heat': 'portfolio heat cap', 'sleeve': 'experiment-sleeve heat cap', 'regime': 'regime sizes 0', 'evidence': 'evidence maturity',
    'brake': 'live-evidence brake', 'capacity': 'minimum traded value (ADTV floor)', 'input': 'bad input', 'status': 'status not READY/ARMED',
}


def _fin(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _d(s: str) -> dt.date:
    return dt.date.fromisoformat(str(s)[:10])


# ---------------------------------------------------------------- readers (read-only)
def read_trades(path: Optional[str] = None) -> Optional[list]:
    """Trade rows from trades.jsonl, or None when the file does not exist (the caller then says RC_t = RC_0). Bad lines are skipped."""
    p = path or TRADES_JSONL
    if not os.path.exists(p):
        return None
    out = []
    with open(p, encoding='utf-8') as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and row.get('symbol') and row.get('side') and row.get('date'):
                out.append(row)
    return out


def closed_trades(trades: list) -> list:
    """Full exits with a known P&L, chronological: the 'journaled trades' that feed the streak and conviction rules."""
    log = G.analyse_log(trades)
    return [e for e in log['exits'] if e['full'] and e['pnl'] is not None]


_FEED_CACHE: dict = {}


def feed_index(ann_path: Optional[str] = None, shp_path: Optional[str] = None, sast_path: Optional[str] = None) -> dict:
    """Per-symbol indexes for the results, governance, pledge and SAST rules. Cached per process by file mtime. A missing file leaves its index
    empty and sets ok[name] False, so the caller can say UNKNOWN rather than clear."""
    paths = {'announcements': ann_path or ANN_JSONL, 'shareholding': shp_path or SHP_JSONL, 'sast': sast_path or SAST_JSONL}
    key = tuple((k, p, os.path.getmtime(p) if os.path.exists(p) else None) for k, p in paths.items())
    if key in _FEED_CACHE:
        return _FEED_CACHE[key]
    idx = dict(events={}, gov={}, shp={}, sast={}, ok={}, notes=[])
    if os.path.exists(paths['announcements']):
        idx['ok']['announcements'] = True
        with open(paths['announcements'], encoding='utf-8') as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                sym = str(r.get('symbol') or '').upper()
                known = str(r.get('published_at') or r.get('ts') or r.get('date') or '')[:10]
                if not sym or not known:
                    continue
                md = r.get('meeting_date')
                if (r.get('is_results') or r.get('category') == 'Board Meeting') and md:
                    idx['events'].setdefault(sym, []).append((str(md)[:10], known, r.get('purpose')))
                if r.get('category') in GOV_SHOCK_CATEGORIES:
                    idx['gov'].setdefault(sym, []).append((known, r.get('category'), r.get('subject')))
        if not any(r for r in idx['events'].values()):
            idx['notes'].append('announcements feed has no results or board-meeting dates')
    else:
        idx['notes'].append('announcements feed missing: results dates and governance shocks unknown')
    if os.path.exists(paths['shareholding']):
        idx['ok']['shareholding'] = True
        with open(paths['shareholding'], encoding='utf-8') as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                sym = str(r.get('symbol') or '').upper()
                if sym and r.get('published_at'):
                    idx['shp'].setdefault(sym, []).append(r)
        for rows in idx['shp'].values():
            rows.sort(key=lambda r: str(r.get('quarter_end') or ''))
    else:
        idx['notes'].append('shareholding feed missing: pledge trend and total shares (mcap) unknown')
    if os.path.exists(paths['sast']):
        idx['ok']['sast'] = True
        with open(paths['sast'], encoding='utf-8') as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                sym = str(r.get('symbol') or '').upper()
                if sym and r.get('published_at'):
                    idx['sast'].setdefault(sym, []).append(r)
    else:
        idx['notes'].append('sast feed missing: promoter sales unknown')
    _FEED_CACHE.clear()
    _FEED_CACHE[key] = idx
    return idx


_CTX: dict = {}


def context(asof: str, capital: float, trades_path: Optional[str] = None) -> dict:
    """Per-session survival state, cached per process: RC_t, loss state, conviction multipliers and the feed indexes. Only trades and filings
    dated on or before asof are used, so a replay of an old session cannot see later P&L (no lookahead)."""
    p = trades_path or TRADES_JSONL
    key = (str(asof), float(capital), p, os.path.getmtime(p) if os.path.exists(p) else None)
    if key in _CTX:
        return _CTX[key]
    rows = read_trades(p)
    done = [e for e in closed_trades(rows) if str(e['date']) <= str(asof)] if rows else []
    pnls = [float(e['pnl']) for e in done]
    rc = rc_state(rows, capital, str(asof))
    out = dict(asof=str(asof), rc=rc, rc_t=rc['rc_t'], loss=loss_state(pnls), conv=conviction_multipliers(pnls, capital),
               idx=feed_index(), n_closed=len(pnls))
    _CTX.clear()
    _CTX[key] = out
    return out


RC_SCALE_MIN, RC_SCALE_MAX = 0.5, 1.5    # RC scaler bounds: drawdown shrinks risk to half; house-money profits grow it to 1.5x


def rc_scale(rc_t: float, rc0: float) -> float:
    """Zero at exhausted RC, otherwise clamp(RC_t / RC_0, 0.5, 1.5). At the start the scale is 1.00.
    An unknown or non-positive RC_0 fails closed to the floor."""
    if not (_fin(rc_t) and _fin(rc0) and rc0 > 0):
        return RC_SCALE_MIN
    if rc_t <= 0:
        return 0.0
    return min(RC_SCALE_MAX, max(RC_SCALE_MIN, float(rc_t) / float(rc0)))


# ---------------------------------------------------------------- rule 1: adjusted risk capital
def rc_state(trades: Optional[list], capital: float, asof: str, rc0_pct: float = RC0_PCT_DEFAULT) -> dict:
    """RC_t = RC_0 + YTD realised P&L (gross of charges; open P&L excluded). trades None (no trade log) -> RC_t = RC_0, said so.
    Negative RC_t is floored at 0: no new risk while the year's losses exceed RC_0."""
    rc0 = float(capital) * float(rc0_pct) / 100.0
    if trades is None:
        return dict(rc0=round(rc0, 2), ytd_pnl=None, rc_t=round(rc0, 2), source='none',
                    note='no trade log (design/data/positions/trades.jsonl missing): RC_t = RC_0, YTD realised P&L not counted')
    year = str(asof)[:4]
    ytd = sum(float(e['pnl']) for e in closed_trades_any(trades) if str(e['date'])[:4] == year and str(e['date']) <= asof)
    raw = rc0 + ytd
    rc_t = max(0.0, raw)
    note = f'RC_t = RC_0 {rc0:,.0f} + YTD realised {ytd:+,.0f}'
    if raw < 0:
        note += ' - FLOORED at 0: YTD losses exceed RC_0, no new risk'
    return dict(rc0=round(rc0, 2), ytd_pnl=round(ytd, 2), rc_t=round(rc_t, 2), source='trades.jsonl', note=note)


def closed_trades_any(trades: list) -> list:
    """Exits with known P&L (partial and full), from the same replay the guardrails use."""
    return [e for e in G.analyse_log(trades)['exits'] if e['pnl'] is not None]


# ---------------------------------------------------------------- rule 2: losses and conviction
def loss_state(pnls: list) -> dict:
    """Risk halves after 3 straight losing closed trades and restores after 2 straight wins. A zero P&L trade changes neither streak."""
    halved, ls, ws = False, 0, 0
    for p in pnls:
        if p < 0:
            ls, ws = ls + 1, 0
            if ls >= LOSS_HALVE_STREAK:
                halved = True
        elif p > 0:
            ls, ws = 0, ws + 1
            if halved and ws >= LOSS_RESTORE_WINS:
                halved = False
    mult = 0.5 if halved else 1.0
    if halved:
        reason = f'risk HALVED: {LOSS_HALVE_STREAK}+ straight losses, not yet {LOSS_RESTORE_WINS} wins since'
    else:
        reason = f'risk normal ({ls} straight loss(es), {ws} straight win(s))'
    return dict(mult=mult, halved=halved, loss_streak=ls, win_streak=ws, closed_trades=len(pnls), reason=reason)


def conviction_state(pnls: list, capital: float) -> dict:
    """Cold / Neutral / Hot from the closed-trade equity proxy (capital + realised P&L; open P&L and charges not included) and the last 5 trades.
    Computed and shown. Its multiplier is locked at 1.0 (see conviction_multipliers)."""
    cum, peak = 0.0, float(capital)
    for p in pnls:
        cum += p
        peak = max(peak, capital + cum)
    cur = capital + cum
    dd = (peak - cur) / peak * 100.0 if peak > 0 else 0.0
    last5 = pnls[-5:]
    wins = sum(1 for p in last5 if p > 0)
    losses = sum(1 for p in last5 if p < 0)
    if dd > COLD_DD_PCT or losses >= 3:
        state = 'COLD'
    elif dd <= HOT_DD_PCT and wins >= 3:
        state = 'HOT'
    else:
        state = 'NEUTRAL'
    return dict(state=state, drawdown_pct=round(dd, 2), last5_wins=wins, last5_losses=losses)


def conviction_multipliers(pnls: list, capital: float, fusion_tier: Optional[str] = None) -> dict:
    """Performance state and Type I/II/III fusion are both LOCKED at 1.0 until CONVICTION_UNLOCK_TRADES journaled trades exist. The unlock table
    itself is not defined in the source doc, so even after 100 trades the applied multiplier stays 1.0 until the owner sets one."""
    n = len(pnls)
    locked = n < CONVICTION_UNLOCK_TRADES
    perf = conviction_state(pnls, capital)
    if locked:
        why = f'locked at 1.0: {n} of {CONVICTION_UNLOCK_TRADES} journaled trades'
    else:
        why = 'unlock threshold met, but no multiplier table is defined: applied 1.0 (owner to set the table)'
    fusion = fusion_tier if fusion_tier in ('I', 'II', 'III') else None
    return dict(performance=perf, fusion=dict(tier=fusion, applied_mult=1.0, locked=True,
                                              note='Type I/II/III fusion not supplied' if fusion is None else 'fusion multiplier locked'),
                applied_mult=1.0, locked=locked, journaled_trades=n, reason=why)


# ---------------------------------------------------------------- rule 3: liquidity cap
def liquidity_cap_shares(adv_shares, exit_days: float = EXIT_DAYS_DEFAULT, pct: float = LIQ_SHARE_PCT) -> Optional[int]:
    """floor(pct x 20-day median daily volume (shares) / exit days). None when the volume is unknown."""
    if not _fin(adv_shares) or adv_shares <= 0 or not _fin(exit_days) or exit_days <= 0:
        return None
    return int(math.floor(pct / 100.0 * float(adv_shares) / float(exit_days)))


# ---------------------------------------------------------------- rule 4: cap-tier turnover gate
def _tier_from_mcap(m: float) -> str:
    return 'SMALL' if m < SMALL_MCAP_CR else ('MID' if m < LARGE_MCAP_CR else 'LARGE')


def _tier_from_turnover(t: float) -> Optional[str]:
    if t >= TURNOVER_GATE_CR['LARGE']:
        return 'LARGE'
    if t >= TURNOVER_GATE_CR['MID']:
        return 'MID'
    if t >= TURNOVER_GATE_CR['SMALL']:
        return 'SMALL'
    return None


def turnover_gate(turnover_cr, mcap_cr=None) -> dict:
    """Gate on median daily turnover (Rs Cr). With mcap: tier by market cap, gate = that tier's floor, buffer by tier.
    Without mcap: tier comes from the turnover itself, the Rs 5 Cr floor applies, and the output says so."""
    if not _fin(turnover_cr):
        return dict(passes=False, tier=None, tier_source='unknown', gate_cr=None, turnover_cr=None, buffer=GAP_BUFFER['SMALL'],
                    reason='median daily turnover unknown: refused')
    t = float(turnover_cr)
    if _fin(mcap_cr) and mcap_cr > 0:
        tier, src = _tier_from_mcap(float(mcap_cr)), f'mcap Rs {float(mcap_cr):,.0f} Cr'
        gate = TURNOVER_GATE_CR[tier]
    else:
        tier, src = _tier_from_turnover(t), 'mcap unknown: tier taken from turnover'
        gate = TURNOVER_GATE_CR['SMALL']
    passes = t >= gate and tier is not None
    buf = GAP_BUFFER[tier] if tier else GAP_BUFFER['SMALL']
    reason = (f'{tier or "BELOW"} tier ({src}): needs Rs {gate:g} Cr/day, has Rs {t:.2f} Cr'
              + ('' if passes else ' - refused'))
    return dict(passes=passes, tier=tier, tier_source=src, gate_cr=gate, turnover_cr=round(t, 4), buffer=buf, reason=reason)


# ---------------------------------------------------------------- rule 5: stop adjustments
def round_step(price: float) -> int:
    """Round-number grid by price band (ASSUMPTION, the brief says x100 / x50 / x25 / x10 by band): >= 5000 x100; 1000-5000 x50; 250-1000 x25; < 250 x10."""
    if price >= 5000:
        return 100
    if price >= 1000:
        return 50
    if price >= 250:
        return 25
    return 10


def shade_round_stop(stop: float, price: float) -> tuple:
    """(stop, info). A stop 0 to 0.5% ABOVE a round number is moved to SHADE_OFFSET_RS below that number. Otherwise unchanged."""
    info = dict(moved=False, from_stop=stop, to_stop=stop, round=None, reason='no round number within 0.5% above the stop')
    if not (_fin(stop) and _fin(price)) or stop <= 0 or price <= 0:
        return stop, info
    step = round_step(price)
    n = math.floor(round(stop / step, 9)) * step
    if n <= 0:
        return stop, info
    if 0.0 <= stop - n <= SHADE_WINDOW_PCT / 100.0 * n + 1e-9:
        new = round(n - SHADE_OFFSET_RS, 2)
        if 0 < new < price and new < stop:
            info = dict(moved=True, from_stop=round(stop, 2), to_stop=new, round=n, step=step,
                        reason=f'stop {stop:.2f} sat {stop - n:.2f} above the round {n:g}: moved to {new:.2f}')
            return new, info
    return stop, info


def gap_adjusted_risk_per_share(stop_distance: float, buffer: float) -> float:
    return float(stop_distance) * (1.0 + float(buffer))


# ---------------------------------------------------------------- rule 6: order validators
def add_guard(initial_entry, add_price) -> tuple:
    """(allowed, reason). Hard no-averaging-down: an add strictly below the initial entry is refused."""
    if not (_fin(initial_entry) and _fin(add_price)):
        return False, 'add refused: initial entry or add price unknown'
    if add_price < initial_entry:
        return False, f'add refused: {add_price:.2f} is below the initial entry {initial_entry:.2f} (no averaging down)'
    return True, None


def market_guard(series=None, circuit_locked: bool = False, band_pct=None) -> dict:
    """EQ-series and circuit-band validator. Known non-EQ series, a circuit-locked bar, or a 2-5% band refuses. Unknown series is noted, not refused."""
    reasons = []
    if series and str(series).strip().upper() != 'EQ':
        reasons.append(f'series {str(series).strip().upper()} is not EQ')
    if circuit_locked:
        reasons.append('bar is circuit-locked')
    if _fin(band_pct) and band_pct <= 5:
        reasons.append(f'{band_pct:g}% circuit band (2-5% bands cannot take a fillable stop)')
    notes = [] if series else ['series not in the feed: EQ not verified']
    return dict(allowed=not reasons, reasons=reasons, notes=notes)


# ---------------------------------------------------------------- rule 7: caps and veto
def _weekday_gap(a: dt.date, b: dt.date) -> int:
    """Weekdays in (a, b]. Holidays are not modelled (no NSE holiday calendar is read here): the result can be one session high around holidays."""
    n, d = 0, a
    while d < b:
        d += dt.timedelta(days=1)
        if d.weekday() < 5:
            n += 1
    return n


def pre_earnings_trim(asof: str, event_dates: list) -> dict:
    """25% trim when a results date or board meeting is 2 sessions away, 50% when 0-1 sessions away. event_dates = known meeting dates (YYYY-MM-DD)."""
    a = _d(asof)
    best = None
    for ed in event_dates or []:
        try:
            b = _d(ed)
        except ValueError:
            continue
        if b < a:
            continue
        k = 0 if b == a else _weekday_gap(a, b)
        if k <= PRE_EARN_SESSIONS and (best is None or k < best[0]):
            best = (k, b.isoformat())
    if best is None:
        return dict(flag=False, trim_pct=0.0, sessions_away=None, date=None, reason=f'no results or board meeting within {PRE_EARN_SESSIONS} sessions')
    k, when = best
    trim = 50.0 if k <= 1 else 25.0
    return dict(flag=True, trim_pct=trim, sessions_away=k, date=when,
                reason=f'results / board meeting {when} is {k} session(s) away: trim {trim:g}%')


def theme_cap(theme, results_date, open_book: list, rc_t: float) -> dict:
    """10% cap of RC_t on stop-risk per correlated group: same theme AND same results date (if the results date is unknown, the group is the theme alone)."""
    cap = float(rc_t) * THEME_CAP_PCT_RC / 100.0
    if not theme:
        return dict(cap_rs=round(cap, 2), used_rs=None, headroom_rs=None, group=None, reason='theme unknown: theme cap not applied')
    rd = str(results_date)[:10] if results_date else None
    used = sum(float(b.get('risk_rs') or 0.0) for b in open_book
               if b.get('theme') == theme and (rd is None or not b.get('results_date') or str(b['results_date'])[:10] == rd))
    head = max(0.0, cap - used)
    group = f'{theme} / results {rd or "date unknown (grouped by theme)"}'
    return dict(cap_rs=round(cap, 2), used_rs=round(used, 2), headroom_rs=round(head, 2), group=group,
                reason=f'{group}: Rs {used:,.0f} of Rs {cap:,.0f} cap used, headroom Rs {head:,.0f}')


# ---- rule 7 book: the one open book the 10% theme cap reads. Shared by snipes.scan and build_setups.card_size (both size through size_entry).
_POS_CACHE: dict = {}


class OpenBook(list):
    """Open-book rows plus the note the sizing reason must show. A list, so theme_cap / book_allocate and `book == []` stay unchanged."""

    def __init__(self, rows=(), note=None):
        super().__init__(rows)
        self.note = note


def _open_positions() -> tuple:
    """(status, message, items) for the owner's manual open positions, cached per positions.json mtime."""
    import positions as POS  # local: the positions loader is a file reader; pe_survival stays importable without it
    path = POS.C.POSITIONS_JSON
    key = (path, os.path.getmtime(path) if os.path.exists(path) else None)
    if key not in _POS_CACHE:
        _POS_CACHE.clear()
        loaded = POS.load_manual()
        _POS_CACHE[key] = (loaded.status, loaded.message, loaded.items)
    return _POS_CACHE[key]


def _reconstructed_positions(session: str) -> Optional[list]:
    """Positions open at `session` rebuilt from design/data/positions/trades.jsonl: net BUY - SELL up to that date. None when the log is absent or
    empty. Entry date = first BUY on or before the session; avg price = weighted average of those BUYs. The log carries no planned stop, so each
    row counts full cost as stop-risk under the existing fails-closed rule."""
    try:
        import positions as POS
        trades, _warnings = POS.load_trades()
    except Exception:          # noqa: BLE001  a broken log must not take sizing down
        return None
    if not trades:
        return None
    bought, sold, cost, first = {}, {}, {}, {}
    for t in trades:
        day = str(t.date)[:10]
        if day > session:
            continue
        sym = str(t.symbol).upper()
        if str(t.side).upper() == 'BUY':
            bought[sym] = bought.get(sym, 0.0) + float(t.qty)
            cost[sym] = cost.get(sym, 0.0) + float(t.qty) * float(t.price)
            first.setdefault(sym, day)
        elif str(t.side).upper() == 'SELL':
            sold[sym] = sold.get(sym, 0.0) + float(t.qty)
    rows = []
    for sym, q in bought.items():
        net = q - sold.get(sym, 0.0)
        if net <= 0:
            continue
        rows.append(POS.Position(symbol=sym, qty=net, avg_price=cost[sym] / q, entry_date=first.get(sym), source='trades_replay'))
    return rows or None


def open_book(session: str, theme_of, idx: Optional[dict] = None, positions: Optional[list] = None) -> list:
    """Stop-risk rows for theme_cap, from the real open positions (`positions` injects a list for tests).

    A missing positions file is an EMPTY book, not a refusal: sizing proceeds and the note says so. An unreadable / invalid file still fails closed,
    and its reason names the file and the fix. A historical session (older than the latest bhav date) is replayed from manual positions entered on or
    before it, or from trades.jsonl when that can rebuild the open quantities; it no longer refuses. Notes ride on the returned OpenBook list.

    A position counts from its entry date: entry_date <= session, or no entry date (an as-of replay cannot see a later entry).
    Risk per position: qty x (avg_price - planned_stop) when the stop sits below cost; a stop at or above cost locks no loss (0);
    no planned_stop = the full cost is counted (fails closed; the row says so). theme_of(symbol) gives the theme; None = not grouped.
    Each row: symbol, theme, results_date (earliest known results date on or after session), risk_rs, kind='open'."""
    day = str(session)[:10]
    notes = []
    missing = False
    import stamps
    latest = stamps._bhav_max()
    if positions is None:
        status, message, items = _open_positions()
        if status == 'MISSING':
            actual = []
            missing = True
        elif status != 'OK':
            return [dict(kind='unavailable',
                         reason=f'positions file invalid: {message}; fix design/data/positions/positions.json '
                                f'(valid JSON with a "positions" list) or remove it to run with an empty book; sizing refused')]
        else:
            actual = items
    else:
        actual = positions
    if latest and day < str(latest)[:10]:
        rebuilt = _reconstructed_positions(day) if positions is None else None
        if rebuilt is not None:
            actual = rebuilt
            notes.append('historical replay: book rebuilt from trades.jsonl (net open quantity at the session; no planned stop)')
        else:
            notes.append('historical replay: positions closed since are not reconstructed')
    if missing and not actual:
        notes.insert(0, 'no positions file: open book empty (theme cap sees 0 open risk)')
    rows = []
    for p in actual:
        ed = getattr(p, 'entry_date', None)
        if ed and str(ed)[:10] > str(session)[:10]:
            continue
        sym = str(p.symbol).upper()
        qty, avg = float(p.qty), float(p.avg_price)
        stop = getattr(p, 'planned_stop', None)
        if stop is None:
            risk, note = qty * avg, 'no planned_stop: full cost counted as stop-risk'
        else:
            risk, note = max(0.0, qty * (avg - float(stop))), None
        dates = [d for d in (event_dates(sym, session, idx) if idx else []) if d >= str(session)[:10]]
        rows.append(dict(symbol=sym, theme=theme_of(sym), results_date=dates[0] if dates else None, risk_rs=round(risk, 2), kind='open', note=note))
    return OpenBook(rows, '; '.join(notes) or None)


def book_allocate(book: list, symbol: str, theme, results_date, risk_rs) -> None:
    """Records this build loop's sized entry as a pending row. One row per symbol: a re-size of the same symbol replaces it, never adds to it.
    risk_rs 0 (or no theme) removes the symbol's pending row."""
    symbol = str(symbol).upper()
    book[:] = [b for b in book if not (b.get('kind') == 'pending' and b.get('symbol') == symbol)]
    if theme and _fin(risk_rs) and float(risk_rs) > 0:
        book.append(dict(symbol=str(symbol).upper(), theme=theme, results_date=results_date, risk_rs=round(float(risk_rs), 2), kind='pending'))


def book_reset(book: list) -> None:
    """Drops the pending rows (start of a new sizing pass). Open-position rows stay."""
    book[:] = [b for b in book if b.get('kind') != 'pending']


def theme_check(symbol: str, theme, results_date, book: list, rc_t: float) -> dict:
    """theme_cap for one candidate against the book, leaving out the candidate's own pending row (a re-size does not count against itself).
    A note carried by the book (missing positions file, historical replay) rides on the result so size_entry can show it in the sizing reason."""
    unavailable = next((b for b in book if b.get('kind') == 'unavailable'), None)
    if unavailable:
        return dict(unavailable=True, reason=unavailable['reason'])
    others = [b for b in book if not (b.get('kind') == 'pending' and b.get('symbol') == str(symbol).upper())]
    info = theme_cap(theme, results_date, others, rc_t)
    note = getattr(book, 'note', None)
    if note:
        info['note'] = note
        info['reason'] = f"{info['reason']}; {note}"
    return info


def cascade_veto(washout: bool, symbol: str, asof: str, idx: dict) -> dict:
    """Liquidation-cascade veto for washout-type entries: pledge rise (promoter pledge up >= PLEDGE_RISE_PP over the last filed quarter),
    governance shock (GOV_SHOCK_CATEGORIES in the last GOV_LOOKBACK_DAYS), promoter SALE (SAST, last SAST_LOOKBACK_DAYS). Missing data -> unknown."""
    if not washout:
        return dict(applies=False, veto=False, flags=[], unknown=[], reason='not a washout-type entry: cascade veto not applicable')
    sym = str(symbol).upper()
    a = _d(asof)
    flags, unknown = [], []
    rows = [r for r in idx.get('shp', {}).get(sym, []) if str(r.get('published_at'))[:10] <= asof]
    if idx.get('ok', {}).get('shareholding') and len(rows) >= 2 and _fin(rows[-1].get('promoter_pledge_pct')) and _fin(rows[-2].get('promoter_pledge_pct')):
        rise = float(rows[-1]['promoter_pledge_pct']) - float(rows[-2]['promoter_pledge_pct'])
        if rise >= PLEDGE_RISE_PP:
            flags.append(f'promoter pledge up {rise:.1f} pp to {float(rows[-1]["promoter_pledge_pct"]):.1f}% last quarter')
    else:
        unknown.append('promoter pledge trend unknown (fewer than two filed quarters, or no shareholding feed)')
    if idx.get('ok', {}).get('announcements'):
        for known, cat, subj in idx.get('gov', {}).get(sym, []):
            if known <= asof and (a - _d(known)).days <= GOV_LOOKBACK_DAYS:
                flags.append(f'governance shock {known}: {cat}')
    else:
        unknown.append('governance shocks unknown (no announcements feed)')
    if idx.get('ok', {}).get('sast'):
        for r in idx.get('sast', {}).get(sym, []):
            d_ = str(r.get('filed_date') or r.get('published_at') or '')[:10]
            if r.get('is_promoter') and str(r.get('direction') or '').upper() == 'SALE' and d_ and d_ <= asof and (a - _d(d_)).days <= SAST_LOOKBACK_DAYS:
                flags.append(f'promoter SALE filed {d_}')
    else:
        unknown.append('promoter sales unknown (no SAST feed)')
    veto = bool(flags)
    reason = ('liquidation-cascade veto: ' + '; '.join(flags)) if veto else (
        'no cascade flags' + ('; unknown: ' + '; '.join(unknown) if unknown else ''))
    return dict(applies=True, veto=veto, flags=flags, unknown=unknown, reason=reason)


def mcap_cr(symbol: str, close, asof: str, idx: dict) -> Optional[float]:
    """Market cap in Rs Cr = latest filed total shares (on or before asof) x close. None when either is unknown."""
    rows = [r for r in idx.get('shp', {}).get(str(symbol).upper(), []) if str(r.get('published_at'))[:10] <= asof and _fin(r.get('total_shares'))]
    if not rows or not _fin(close) or close <= 0:
        return None
    return float(rows[-1]['total_shares']) * float(close) / 1e7


def event_dates(symbol: str, asof: str, idx: dict) -> list:
    """Results / board-meeting dates for the symbol known by asof (intimation published on or before asof)."""
    return sorted({md for md, known, _p in idx.get('events', {}).get(str(symbol).upper(), []) if known <= asof})


# ---------------------------------------------------------------- rule 8: the sizing output
def size_entry(prof: RP.Profile, *, symbol: str, cell_evidence: str, regime: str, brake: float, entry: float, stop: float,
               rc_t: float, rc0=None, loss_mult: float = 1.0, conv_mult: float = 1.0, turnover_cr=None, mcap_cr_val=None, adv_shares=None,
               series=None, circuit_locked: bool = False, band_pct=None, washout: bool = False, cascade: Optional[dict] = None,
               pre_trim: Optional[dict] = None, theme_info: Optional[dict] = None, is_add: bool = False, initial_entry=None,
               open_heat_rs=None, open_experiment_heat_rs=None, open_cash_rs=None, mdvt_rs=None, available_cash_rs=None,
               exit_days: float = EXIT_DAYS_DEFAULT) -> dict:
    """One entry's size. Returns shares, qty, riskRs, profileRiskRs, rcAdjustedRiskRs, stop (after shading), gapBuffer, stopShade,
    "binding" (list: the rules that bounded or refused it, in plain words) and bindingCap (one-line token: risk / cash / adtv / heat / sleeve /
    liquidity / theme / pre_earnings / turnover / cascade / EQ / add / RC / regime / evidence / capacity ...).

    Hard validators run under EVERY profile: no averaging down, EQ-series and circuit band, liquidation-cascade veto.
    The survival rules (RC_t, loss halving, liquidity, turnover gate, gap buffer, round-number shading, pre-earnings trim, theme cap) run only
    under a selected profile. Legacy AGGRESSIVE (the owner has not selected one) sizes exactly as risk_profile.size() does, as before."""
    if mdvt_rs is None and _fin(turnover_cr):
        mdvt_rs = float(turnover_cr) * 1e7           # the profile's ADTV cap reads the same median turnover
    capital = float(prof.capital)
    profile_risk_rs = capital * float(prof.risk_pct) / 100.0
    rc0_v = float(rc0) if _fin(rc0) and rc0 > 0 else capital * RC0_PCT_DEFAULT / 100.0
    scale = rc_scale(rc_t, rc0_v)
    rc_risk_rs = profile_risk_rs * scale * float(loss_mult) * float(conv_mult)
    gated = prof.name != RP.LEGACY
    out = dict(symbol=symbol, profile=prof.name, shares=0, qty=0, riskRs=0.0, gapLossRs=None, profileRiskRs=round(profile_risk_rs, 2),
               rcAdjustedRiskRs=round(rc_risk_rs, 2) if gated else None, rc_t=round(float(rc_t), 2), stop=stop, stopShade=None, gapBuffer=None,
               turnover=None, conviction=dict(applied_mult=round(float(conv_mult), 4)), binding=[], bindingCap=None, unknown=[], label='NONE', reason=None)
    out['rcScale'] = round(scale, 4) if gated else None

    def refuse(key: str, text: str):
        out['bindingCap'] = key
        out['binding'] = [text]
        out['reason'] = text
        return out

    if gated and _fin(rc_t) and rc_t <= 0:
        out['binding_rule'] = 'RC_EXHAUSTED'
        return refuse('RC', 'risk capital for the year is used up — no new risk until profits rebuild it')
    if gated and theme_info and theme_info.get('unavailable'):
        return refuse('theme', theme_info['reason'])

    if is_add:
        ok, why = add_guard(initial_entry, entry)
        if not ok:
            return refuse('add', why)
    mg = market_guard(series, circuit_locked, band_pct)
    out['unknown'] += mg['notes']
    if not mg['allowed']:
        return refuse('EQ', 'EQ-series / circuit validator: ' + '; '.join(mg['reasons']))
    if cascade and cascade.get('veto'):
        return refuse('cascade', 'liquidation-cascade veto: ' + '; '.join(cascade['flags']))
    if cascade:
        out['unknown'] += cascade.get('unknown') or []

    if not gated:
        # legacy AGGRESSIVE: the profile's own size, unchanged; survival rules are off until the owner selects a profile
        rps = float(entry) - float(stop) if _fin(stop) else float('nan')
        if not (_fin(rps) and rps > 0):
            return refuse('stop', 'stop is not below entry: no stop distance')
        sz = prof.size(cell_evidence, regime, brake, None, entry, None, risk_per_share=rps, open_heat_rs=open_heat_rs,
                       open_experiment_heat_rs=open_experiment_heat_rs, mdvt_rs=mdvt_rs, open_cash_rs=open_cash_rs,
                       available_cash_rs=available_cash_rs)
        out['unknown'].append(f'{prof.name}: survival rules (RC_t, loss halving, liquidity, turnover, gap buffer, shading, trim, theme) not applied')
        out['caps'] = dict(sz.get('caps') or {})
        if int(sz['shares']) <= 0:
            return refuse(sz.get('binding') or 'capacity', sz.get('reason') or 'profile size is 0')
        out.update(shares=int(sz['shares']), qty=int(sz['shares']), riskRs=round(float(sz['riskRs']), 2),
                   gapLossRs=None if sz.get('gapLossRs') is None else round(float(sz['gapLossRs']), 2),
                   bindingCap=sz.get('binding'), binding=[PLAIN.get(sz.get('binding') or '', str(sz.get('binding')))],
                   label='FULL' if cell_evidence == 'SUPPORTED' else 'PILOT', reason=sz.get('reason'))
        return out

    tg = turnover_gate(turnover_cr, mcap_cr_val)
    out['turnover'] = tg
    if not tg['passes']:
        return refuse('turnover', f"cap-tier turnover gate: {tg['reason']}")
    shade, sinfo = shade_round_stop(float(stop), float(entry))
    out['stopShade'] = sinfo
    out['stop'] = round(shade, 2)
    rps_raw = float(entry) - shade
    if not (_fin(rps_raw) and rps_raw > 0):
        return refuse('stop', 'stop is not below entry: no stop distance')
    rps = gap_adjusted_risk_per_share(rps_raw, tg['buffer'])
    out['gapBuffer'] = dict(pct=round(tg['buffer'] * 100, 1), tier=tg['tier'], source=tg['tier_source'])
    if sinfo['moved']:
        out['binding'].append(f"round-number stop shading: stop moved {sinfo['from_stop']:.2f} to {sinfo['to_stop']:.2f}")
    out['binding'].append(f"gap buffer +{tg['buffer'] * 100:.0f}% on stop distance ({tg['tier']} tier)")
    out['binding'].append(f'profile risk ₹{profile_risk_rs:,.0f} · RC scale {scale:.2f}×')
    if loss_mult < 1.0:
        out['binding'].append('loss rule: risk halved after 3 straight losses')
    eff_pct = float(prof.risk_pct) * scale * float(loss_mult) * float(conv_mult)
    sz = prof.size(cell_evidence, regime, brake, None, entry, None, risk_per_share=rps, risk_pct=eff_pct, open_heat_rs=open_heat_rs,
                   open_experiment_heat_rs=open_experiment_heat_rs, mdvt_rs=mdvt_rs, open_cash_rs=open_cash_rs,
                   available_cash_rs=available_cash_rs)
    out['caps'] = dict(sz.get('caps') or {})
    if int(sz['shares']) <= 0:
        return refuse(sz.get('binding') or 'capacity', sz.get('reason') or 'profile size is 0')
    shares = int(sz['shares'])
    bind_cap = sz.get('binding') or 'risk'
    if bind_cap in ('risk', 'cash', 'adtv', 'heat', 'sleeve'):
        out['binding'].append(f'profile cap: {PLAIN.get(bind_cap, bind_cap)}')
    liq = liquidity_cap_shares(adv_shares, exit_days)
    if liq is None:
        return refuse('liquidity', 'ADV unknown: liquidity cap (5% of volume / exit days) cannot be checked; sized 0')
    if liq < shares:
        shares, bind_cap = liq, 'liquidity'
        out['binding'].append(f'liquidity cap: 5% of 20-day volume over {exit_days:g} exit days = {liq} shares')
    if theme_info and theme_info.get('note'):
        out['binding'].append(theme_info['note'])
    if theme_info and theme_info.get('headroom_rs') is not None:
        th_sh = int(math.floor(theme_info['headroom_rs'] / rps))
        if th_sh < shares:
            shares, bind_cap = th_sh, 'theme'
            out['binding'].append(f"10% correlated-theme cap: {theme_info.get('group')} has Rs {theme_info['headroom_rs']:,.0f} headroom")
    elif theme_info is not None:
        out['unknown'].append(theme_info.get('reason') or 'theme cap not applied')
    if pre_trim and pre_trim.get('flag'):
        keep = int(math.floor(shares * (1.0 - pre_trim['trim_pct'] / 100.0)))
        if keep < shares:
            shares, bind_cap = keep, 'pre_earnings'
        out['binding'].append(f"pre-earnings trim {pre_trim['trim_pct']:g}%: {pre_trim.get('reason')}")
    if cascade and cascade.get('unknown'):
        out['unknown'] += cascade['unknown']
    shares = max(0, int(shares))
    if shares == 0:
        out['bindingCap'] = bind_cap
        out['binding'] = out['binding'] or ['no shares after survival caps']
        out['reason'] = '; '.join(out['binding'])
        return out
    if not out['binding']:
        out['binding'].append('risk budget only: no survival cap bound')
    risk_rs = shares * (float(entry) - shade)
    gap = None if prof.gap_scenario_pct is None else shares * float(entry) * float(prof.gap_scenario_pct) / 100.0
    out.update(shares=shares, qty=shares, riskRs=round(risk_rs, 2), gapLossRs=None if gap is None else round(gap, 2),
               bindingCap=bind_cap, label='FULL' if cell_evidence == 'SUPPORTED' else 'PILOT')
    out['reason'] = f'{prof.name}: {shares} shares; binding: ' + '; '.join(out['binding'])
    return out
