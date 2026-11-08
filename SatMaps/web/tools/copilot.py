"""W6.1 Position Copilot: dynamic exits that separate NOISE from DAMAGE (design/EDGE_ENGINE_DESIGN_2026-10-26.md sections 14.2-14.5).

For each open position, every night, from the bhavcopy (AVG_PRICE / NO_OF_TRADES / DELIV_QTY) and the repo's own engines:

  damage attribution   the stock's fall over the drawdown days against the market median and its theme, beta-adjusted -> idiosyncratic damage in ADR
                       (footprint.decline_forensics, THE one implementation)
  decline footprint    BETA_FLUSH / RETAIL_SHAKEOUT / DISTRIBUTION / MIXED from the down days' ticket size, delivery value and late strength
                       (footprint.stock_footprint through cluster_radar.StockData.fp; web/public/data/footprint/<SYM>.json is used for the strip and
                       AVWAP rails when it is for the same session, otherwise everything is computed here)
  structure            thesis level (the planned stop, else the 5 sessions before entry), the CATASTROPHIC stop, SMA50, exact AVWAP from entry and base low
  event clock          days to the next results board meeting (NSE intimations in the announcements feed) and THIS stock's own results-day move history
  character            the stock's shakeout habit (undercut EMA21 / base by >= 1 ADR, reclaimed within 3 sessions) and the MAE of its past winning swings
  theme / regime       Cluster Radar state of its groups, regime.py state (FLUSH / STRIKE / RECOVERY / NORMAL)
  trade state          R now, MAE, MFE, give-back from the peak, days held

DECISION STATES (section 14.3; every hold-through carries a hard catastrophic stop and a 3-session expiry; a DISTRIBUTION read nags the exit the same day):
  EXIT                       close below the catastrophic level, or a DISTRIBUTION decline with idiosyncratic damage >= 1.5 ADR, or the theme in EXIT_WATCH while
                             the stock is below SMA50, or the reclaim time box ran out, or the trading stop broke without the flush exemption.
  TRIM_HALF_RECLAIM_WATCH    trading stop breached BUT the decline is BETA_FLUSH / RETAIL_SHAKEOUT, the regime is FLUSH (at the breach or now) and the theme
                             is not EXIT_WATCH. Sell half; add back on a close above the prior-day high with late strength > 0 (and back above the stop);
                             no reclaim in 3 sessions -> EXIT.
  HOLD_WATCH                 no breach, but the decline footprint is worsening or results are <= 3 sessions away (the pre-results block is shown).
  HOLD                       thesis intact, no adverse footprint.   TAKE_PROFIT: +1R tranche, own-stretch tranche, give-back of half the peak open profit.
  RE_ENTER                   a trimmed or stopped-out name reclaims with an institutional footprint (late strength > 0, ticket z >= 0).

EVERY threshold is a PROVISIONAL constant below. No backtest was run; section 14.6 (T39-T44) owns the tuning. Nothing here is an edge claim.
Fail-closed: a position with no bar, no ADR or an unmeasurable decline gets no invented number; an unclassified decline can never earn the flush
exemption, so a broken stop is then honoured (EXIT).

Run (from SatMaps):  <python> web/tools/copilot.py [--asof YYYY-MM-DD] [--positions PATH] [--dhan auto|off] [--out PATH] [--no-write]
"""
from __future__ import annotations

import argparse
import datetime as dt
import math
import os
import sys
from collections import defaultdict
from typing import Optional

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import w6_common as C  # noqa: E402
import footprint as F  # noqa: E402
import positions as P  # noqa: E402
import risk_limits as RL  # noqa: E402
import guardrails as G  # noqa: E402
import registry as RG  # noqa: E402
import archetypes as AR  # noqa: E402  (PE_EXITS: the router state and the default exit version)

# ---------------------------------------------------------------- PROVISIONAL constants - untested (section 14.6 owns the tuning)
DD_LOOKBACK = 10             # PROVISIONAL - untested: sessions searched for the recent peak close that starts the "drawdown days"
DD_MIN_ADR = 1.0             # PROVISIONAL - untested: a position is "in a decline" when its close is >= 1 ADR under that peak
CAT_ADR = 1.0                # PROVISIONAL - untested: catastrophic level leg 1: thesis level minus 1 ADR
CAT_R = 2.0                  # PROVISIONAL - untested: leg 2: entry minus 2R. The TIGHTER (higher) of the two is used
EXIT_IDIO_ADR = 1.5          # PROVISIONAL - untested: DISTRIBUTION decline with idiosyncratic damage >= 1.5 ADR -> EXIT
TIME_BOX_SESSIONS = 3        # PROVISIONAL - untested: reclaim time box AND hold-through expiry
EVENT_WATCH_SESSIONS = 3     # PROVISIONAL - untested: results within this many sessions -> HOLD_WATCH and an EVENT_AHEAD alert
EVENT_BLOCK_SESSIONS = 10    # PROVISIONAL - untested: the pre-results block is shown when results are within this many sessions
GAP_LAST_N = 8               # PROVISIONAL - untested: results-day moves kept (most recent)
GAP_OK_N = 6                 # PROVISIONAL - untested: fewer than this = THIN: the rupee-loss line also respects the floor below
GAP_FLOOR_ADR = 2.0          # PROVISIONAL - untested: thin history: the p10 move used is never milder than -2 ADR
TP1_R = 1.0                  # PROVISIONAL - untested: tranche 1 at +1R (the first-supply leg is NOT wired: it needs snipes.first_supply)
TP1_FRACTION = 1 / 3         # PROVISIONAL - untested: share of the current quantity sold at each take-profit tranche
TP_STRETCH_PCTL = 90         # PROVISIONAL - untested: tranche 2 when the stretch above EMA21 reaches the stock's own 90th percentile
TP_STRETCH_MIN_OBS = 120     # PROVISIONAL - untested: fewest sessions of own stretch history before the percentile is trusted
TP_GIVEBACK = 0.5            # PROVISIONAL - untested: give back >= 50% of the peak open profit (once the trade has been +1R) -> sell the rest
TP_MIN_MFE_R = 1.0           # PROVISIONAL - untested: the give-back rule only applies once the trade has been at least +1R
SHAKE_DEPTH_ADR = 1.0        # PROVISIONAL - untested: an undercut of EMA21 / the prior-20-session low counts at >= 1 ADR
SHAKE_RECLAIM_SESSIONS = 3   # PROVISIONAL - untested: a shakeout reclaims its broken level within this many sessions
SHAKE_MIN_EPISODES = 3       # PROVISIONAL - untested: fewer undercuts than this = THIN, no habit is claimed
SHAKE_PRONE_RATE = 0.6       # PROVISIONAL - untested: reclaimed in >= 60% of undercuts -> SHAKEOUT_PRONE
SHAKE_FAIL_RATE = 0.35       # PROVISIONAL - untested: <= 35% -> FAILS_AFTER_UNDERCUT
SWING_HORIZON = 10           # PROVISIONAL - untested: winning swing: +SWING_WIN_ADR within 10 sessions of a close above SMA50 ...
SWING_WIN_ADR = 2.0          # PROVISIONAL - untested: a winning swing reaches +2 ADR ...
SWING_LOSS_ADR = 3.0         # PROVISIONAL - untested: ... without first falling 3 ADR under the entry close
SWING_MIN_WINS = 8           # PROVISIONAL - untested: fewer winners than this = thin sample, flagged
STOP_WIDTH_PCTL = 80         # PROVISIONAL - untested: stock-specific stop width = this percentile of winners' MAE
REENTER_WINDOW = 10          # PROVISIONAL - untested: sessions after a stop-out during which a reclaim can still be a RE-ENTER
# RB_LANES gate: a setup's add-back / RE_ENTER may fire only when its registry id is PROVEN with machine checks (else the copilot holds)
SETUP_GATE_FEATURE = {'LEADER_PULLBACK': 'lp_reclaim_add_back'}
LP_TIME_STOP_DAY, LP_TIME_STOP_R, LP_MAX_HOLD_DAY = 3, 0.5, 5       # PROVISIONAL - untested: mirror of snipes.py (LEADER_PULLBACK trade plan)
STATUS = C.PROVISIONAL
OUTCOME_CATEGORIES = {'Outcome of Board Meeting', 'Integrated Filing- Financial', 'Financial Results'}
SRC_PRIORITY = {'announcement_ts': 0, 'earnings_feed': 1, 'board_meeting': 2}
RESCHEDULE_DAYS = 45         # PROVISIONAL - untested: board-meeting rows this close together are one quarter's meeting (rescheduled): the latest intimation wins


def nice(date: Optional[str]) -> str:
    if not date:
        return 'n/a'
    d = dt.date.fromisoformat(date[:10])
    return d.strftime('%a %d-%b').replace(' 0', ' ')


def _px(x) -> str:
    return 'n/a' if x is None else f'{x:,.2f}'


# ================================================================= price structure
def entry_index(dates: list, entry_date: Optional[str]):
    """(index of the first session on or after entry_date, entered_before_window). (None, False) when the date is unknown or after the last session."""
    if not entry_date:
        return None, False
    if entry_date < dates[0]:
        return 0, True
    for k, d in enumerate(dates):
        if d >= entry_date:
            return k, False
    return None, False


def prior_idx(bars: list, j: int) -> Optional[int]:
    k = j - 1
    while k >= 0 and bars[k] is None:
        k -= 1
    return k if k >= 0 else None


def sma50_adj(sd, i: int):
    """(sma on the chain-adjusted scale, close_adjusted) or (None, None) with fewer than 45 valid closes in the last 50."""
    A, _e = sd.chain()
    w = [A[k] for k in range(max(0, i - 49), i + 1) if sd.bars[k] is not None and A[k] is not None]
    if len(w) < 45 or A[i] is None:
        return None, None
    return sum(w) / len(w), A[i]


def derive_thesis(sd, e: Optional[int], i: int):
    """Thesis level when the owner gave no stop: the lowest low of the 5 sessions before entry (the LEADER_PULLBACK stop rule); with no entry
    date, the lowest low of the last 10 sessions. (level, source) or (None, reason)."""
    lo, hi = (max(0, e - 5), e) if (e is not None and e >= 1) else (max(0, i - 9), i + 1)
    ls = [sd.bars[k].l for k in range(lo, hi) if sd.bars[k] is not None and sd.bars[k].l is not None]
    if not ls:
        return None, 'no_lows'
    return min(ls), ('derived_5d_low_before_entry' if (e is not None and e >= 1) else 'derived_10d_low')


def trade_state(pos, sd, dates: list, i: int, e: Optional[int], R: Optional[float]) -> dict:
    bars = sd.bars
    close = bars[i].c
    avg, qty = pos.avg_price, pos.qty
    out = dict(close=close, ret_pct=round((close / avg - 1) * 100, 2), pnl_rs=round((close - avg) * qty, 2), value_rs=round(close * qty, 2),
               cost_rs=round(avg * qty, 2), r_now=None, mae_r=None, mfe_r=None, mae_pct=None, mfe_pct=None, give_back_frac=None,
               days_held=None, entry_idx=e, entry_before_window=False, scale_break_since_entry=False, risk_rs=None)
    if R:
        out['r_now'] = round((close - avg) / R, 2)
        out['risk_rs'] = round(R * qty, 2)
    if e is None:
        out['note'] = 'no entry date on file: days held, MAE and MFE are not measured'
        return out
    lows = [bars[j].l for j in range(e, i + 1) if bars[j] is not None and bars[j].l is not None]
    highs = [bars[j].h for j in range(e, i + 1) if bars[j] is not None and bars[j].h is not None]
    out['days_held'] = i - e
    out['scale_break_since_entry'] = any(bars[j] is not None and sd.ret[j] is None for j in range(e + 1, i + 1))
    if lows and highs:
        mae_px, mfe_px = min(lows), max(highs)
        out.update(mae_px=mae_px, mfe_px=mfe_px, mae_pct=round((mae_px / avg - 1) * 100, 2), mfe_pct=round((mfe_px / avg - 1) * 100, 2))
        if R:
            out['mae_r'], out['mfe_r'] = round((mae_px - avg) / R, 2), round((mfe_px - avg) / R, 2)
        if mfe_px > avg:
            out['give_back_frac'] = round((mfe_px - close) / (mfe_px - avg), 2)
    return out


def build_levels(pos, sd, i: int, e: Optional[int], adr_pct: float):
    """Thesis level, trading stop, R and the catastrophic level (the TIGHTER = higher of: thesis - 1 ADR, entry - 2R)."""
    close = sd.bars[i].c
    adr_px = close * adr_pct / 100.0
    stop, stop_src = pos.planned_stop, 'planned'
    thesis, thesis_src = pos.planned_stop, 'planned_stop'
    if thesis is None:
        thesis, thesis_src = derive_thesis(sd, e, i)
        stop, stop_src = thesis, thesis_src
    L = dict(adr_pct=round(adr_pct, 2), adr_px=round(adr_px, 2), planned_stop=pos.planned_stop, trading_stop=stop, stop_source=stop_src,
             thesis_level=thesis, thesis_source=thesis_src, R_per_share=None, catastrophic=None)
    if thesis is None:
        return L, None, None
    R = pos.avg_price - stop if (stop is not None and stop < pos.avg_price) else None
    L['R_per_share'] = round(R, 2) if R else None
    adr_leg = thesis - CAT_ADR * adr_px
    r_leg = pos.avg_price - CAT_R * R if R else None
    cat, rule = (adr_leg, 'thesis level minus 1 ADR')
    if r_leg is not None and r_leg > adr_leg:
        cat, rule = r_leg, '2R below your entry'
    L['catastrophic'] = dict(level=round(cat, 2), rule=rule, adr_leg=round(adr_leg, 2), r_leg=round(r_leg, 2) if r_leg is not None else None,
                             from_close_pct=round((cat / close - 1) * 100, 2), from_entry_pct=round((cat / pos.avg_price - 1) * 100, 2),
                             r_at_level=round((cat - pos.avg_price) / R, 2) if R else None,
                             loss_rs_from_here=round((close - cat) * pos.qty, 2), loss_rs_from_entry=round((pos.avg_price - cat) * pos.qty, 2))
    return L, stop, cat


def structure_block(L: dict, sd, i: int, e: Optional[int], FB, fpdoc: Optional[dict]) -> dict:
    """SMA50 and the exact AVWAPs. `fpdoc` = web/public/data/footprint/<SYM>.json when it is for this session (its rails are reused)."""
    close = sd.bars[i].c
    sm, ai = sma50_adj(sd, i)
    out = dict(sma50=None, close_vs_sma50_pct=None, below_sma50=None, avwap_entry=None, avwap_baselow=None, avwap_source=None)
    if sm and ai:
        px = sm * close / ai
        out.update(sma50=round(px, 2), close_vs_sma50_pct=round((close / px - 1) * 100, 2), below_sma50=ai < sm)
    A, _e = sd.chain()
    try:
        if e is not None:
            rail, why = FB.avwap_rail(sd, A, e, i, i)
            if rail:
                out['avwap_entry'] = dict(px=round(rail['px'], 2), close_vs_pct=round((close / rail['px'] - 1) * 100, 2), bars=rail['n'])
            else:
                out['avwap_entry'] = dict(px=None, reason=why)
        rails = (fpdoc or {}).get('avwap') or {}
        if 'baseLow' in rails:
            r = rails['baseLow']
            out['avwap_baselow'] = dict(px=r['px'], anchor=r['date'], close_vs_pct=round((close / r['px'] - 1) * 100, 2))
            out['avwap_source'] = 'file'
        else:
            _hi, lo_ = FB.pivots(sd, A, i)
            rail, why = FB.avwap_rail(sd, A, lo_, i, i)
            if rail:
                out['avwap_baselow'] = dict(px=round(rail['px'], 2), anchor=None, close_vs_pct=round((close / rail['px'] - 1) * 100, 2))
                out['avwap_source'] = 'computed'
    except Exception as ex:   # noqa: BLE001  display-only block: never takes the decision down
        out['avwap_error'] = f'{type(ex).__name__}'
    return out


# ================================================================= footprint and decline
def footprint_block(sym: str, sd, dates: list, i: int, fp_dir: str, asof: str):
    """(block, fpdoc). The last 5 sessions' class strip from the per-stock file when it is for `asof`, else computed from the same kernel."""
    doc = C.load_json(os.path.join(fp_dir, sym + '.json'), None)
    ok = isinstance(doc, dict) and doc.get('session') == asof and isinstance(doc.get('strip'), list) and doc['strip']
    if ok:
        strip, src = doc['strip'][-5:], 'file'
        latest = doc.get('latest')
    else:
        strip, src = [], 'computed'
        for k in range(max(0, i - 4), i + 1):
            if sd.bars[k] is None:
                continue
            f = sd.fp(k)
            row = dict(d=dates[k], cls=f['class'], dvz=C.r2(f['dvz']), svz=C.r2(f['svz']), tz=C.r2(f['tz']), ls=C.r2(f['LS']), dcr=C.r2(f['DCR']), ret=C.r2(f['ret']))
            if f['auctionClose']: row.update(auctionClose=True, ls_auction=C.r2(f['ls_auction']))      # RB_AUCTION_FIX: ls is None on an auction-close day
            strip.append(row)
        latest = sd.fp(i)['class']
    return dict(source=src, session=asof, latest=latest, strip=strip), (doc if ok else None)


def decline_block(sd, dates: list, i: int, e: Optional[int], mkt: list, ctx_S: dict, theme_members: list, sym: str) -> dict:
    """Damage attribution over the drawdown days: from the highest close of the last DD_LOOKBACK sessions (not before entry) to now."""
    bars = sd.bars
    lo = max(i - DD_LOOKBACK + 1, e if e is not None else 0, 0)
    cands = [(bars[j].c, j) for j in range(lo, i + 1) if bars[j] is not None and bars[j].c]
    out = dict(in_decline=False, peak_date=None, peak_close=None, n=0, drawdown_pct=None, reason=None, theme_ret=None, vs_theme_pts=None)
    if not cands:
        out['reason'] = 'no_bars'; return out
    peak_c, peak_j = max(cands, key=lambda x: (x[0], x[1]))
    close = bars[i].c
    adr = sd.adr(i)
    dd = (peak_c / close - 1) * 100
    out.update(peak_date=dates[peak_j], peak_close=peak_c, n=i - peak_j, drawdown_pct=round(-dd, 2) if dd > 0 else 0.0)
    if i == peak_j or not adr or dd < DD_MIN_ADR * adr:
        out['reason'] = 'not in a decline (within 1 ADR of the recent peak close)' if adr else 'no_adr'
        return out
    out['in_decline'] = True
    fx = F.decline_forensics(bars, i, i - peak_j, mkt)
    out.update({k: (round(v, 2) if isinstance(v, float) else v) for k, v in fx.items() if k != 'n'})
    out['n'] = i - peak_j
    out['dist_days'] = int(round((fx.get('dist_share') or 0) * (fx.get('down_days') or 0)))
    rets = [ctx_S[m].retn(i, i - peak_j) for m in theme_members if m != sym and m in ctx_S]
    rets = [x for x in rets if x is not None]
    if len(rets) >= 5:
        out['theme_ret'] = round(C.median(rets), 2)
        out['theme_n'] = len(rets)
        if fx.get('stock_ret') is not None:
            out['vs_theme_pts'] = round(fx['stock_ret'] - out['theme_ret'], 2)
    return out


# ================================================================= breach episode + reclaim
def reclaim_at(sd, j: int, floor: float):
    """Reclaim trigger at the close of session j (EOD form of section 14.3): close above the prior-day HIGH, late strength > 0 and the close back at or above
    the trading stop. (The day-VWAP leg collapses to late strength > 0 at the close, so the prior-day-high leg is the real test.) Returns (bool, detail)."""
    b = sd.bars[j]
    k = prior_idx(sd.bars, j)
    if b is None or k is None or b.c is None:
        return False, None
    pb = sd.bars[k]
    f = sd.fp(j)
    ls, tz = f['LS'], f['tz']
    auc = bool(f['auctionClose'])
    late = f['ls_auction'] if auc else ls          # RB_AUCTION_FIX: on an auction close LS is None; the same close-above-day-VWAP leg reads the separate ls_auction
    ok = bool(pb.h is not None and b.c > pb.h and late is not None and late > 0 and floor is not None and b.c >= floor)
    det = dict(close=b.c, prior_high=pb.h, ls=C.r2(ls), tz=C.r2(tz), floor=floor)
    if auc: det.update(auctionClose=True, ls_auction=C.r2(late))
    return ok, det


def breach_episode(sd, dates: list, e: Optional[int], i: int, stop: Optional[float], known: set) -> dict:
    """State machine over the sessions after entry: the trading stop is TOUCHED (low <= stop) -> an episode starts; a reclaim ends it; a later touch
    starts a new one. Stateless: it is re-derived from the bars every night. Entry day itself is not tested (the fill may have come after the low)."""
    out = dict(active=False, start_idx=None, start_date=None, sessions_in=None, expired=False, expiry_session=None, reclaimed_on=None,
               reclaim_detail=None, breach_kind=None, touches=0)
    if stop is None:
        return out
    start, reclaimed_on, rdet = None, None, None
    lo = (e + 1) if e is not None else i
    for j in range(lo, i + 1):
        b = sd.bars[j]
        if b is None:
            continue
        touched = b.l is not None and b.l <= stop
        if start is None:
            if touched:
                start = j
            continue
        ok, det = reclaim_at(sd, j, stop)
        if ok:
            reclaimed_on, rdet, start = j, det, None
    out['reclaimed_on'] = dates[reclaimed_on] if reclaimed_on is not None else None
    out['reclaim_detail'] = rdet
    if start is None:
        return out
    b = sd.bars[start]
    out.update(active=True, start_idx=start, start_date=dates[start], sessions_in=i - start, start_low=b.l, start_close=b.c,
               breach_kind='closed_below_stop' if (b.c is not None and b.c <= stop) else 'intraday_touch_closed_above',
               expired=(i - start) >= TIME_BOX_SESSIONS,
               expiry_session=(dates[start + TIME_BOX_SESSIONS] if start + TIME_BOX_SESSIONS <= i else C.next_session(dates[start], TIME_BOX_SESSIONS, known)[0]))
    out['closed_below_now'] = sd.bars[i].c <= stop
    return out


# ================================================================= event clock
def load_event_data(symbols: set, feeds_dir: str, known_until: str) -> dict:
    meet, outc, ep = defaultdict(list), defaultdict(list), defaultdict(list)
    for x in C.read_jsonl(os.path.join(feeds_dir, 'announcements.jsonl')):
        s = x.get('symbol')
        if s not in symbols:
            continue
        if x.get('kind') == 'BOARD_MEETING':
            if x.get('is_results') and x.get('meeting_date') and (x.get('date') or '') <= known_until:
                meet[s].append(x)
        elif x.get('kind') == 'ANNOUNCEMENT':
            if 'RESULTS' in (x.get('tags') or []) and x.get('category') in OUTCOME_CATEGORIES and (x.get('date') or '') <= known_until:
                outc[s].append(x)
    for x in C.read_jsonl(os.path.join(feeds_dir, 'ep_earnings_merged.jsonl')):
        if x.get('symbol') in symbols and x.get('filing_day') and x['filing_day'] <= known_until and not x.get('isUpcoming'):
            ep[x['symbol']].append(x)
    meta = C.load_json(os.path.join(feeds_dir, 'announcements.meta.json'), {}) or {}
    return dict(meet=meet, outc=outc, ep=ep, feed=dict(asof=meta.get('asof'), status=meta.get('status'), board_meeting_window=meta.get('board_meeting_window')))


def timing_from_ts(ts: str, day: str, known: set) -> str:
    """Pre / During / After / Holiday from an NSE filing timestamp (IST wall clock). Non-trading day -> Holiday."""
    if not C.is_trading_day(dt.date.fromisoformat(day), known)[0]:
        return 'Holiday'
    hhmm = (ts or '')[11:16]
    if not hhmm:
        return 'After'
    return 'Pre' if hhmm < '09:15' else ('During' if hhmm <= '15:30' else 'After')


def meeting_clusters(rows: list) -> list:
    """One meeting per quarter: board-meeting rows within RESCHEDULE_DAYS of each other are the same meeting (rescheduled); the latest intimation wins."""
    by = sorted({(r['meeting_date'], r.get('date') or '') for r in rows})
    out, cur = [], []
    for md, intim in by:
        if cur and (dt.date.fromisoformat(md) - dt.date.fromisoformat(cur[-1][0])).days > RESCHEDULE_DAYS:
            out.append(cur); cur = []
        cur.append((md, intim))
    if cur:
        out.append(cur)
    return [dict(meeting_date=max(c, key=lambda x: x[1])[0], intimated=max(x[1] for x in c)) for c in out]


def reaction(sd, dates: list, k: int) -> Optional[dict]:
    b = sd.bars[k] if 0 <= k < len(sd.bars) else None
    if b is None:
        return None
    day = F.ret_pct(b)
    gap = None
    if F._pos(b.o) and F._pos(b.prev):
        r = b.o / b.prev
        if 0.55 < r < 1.80:
            gap = (r - 1) * 100
    if day is None:
        return None
    return dict(date=dates[k], gap_pct=C.r2(gap), day_pct=C.r2(day))


def results_history(sym: str, ev: dict, sd, dates: list, i: int, FB, known: set) -> list:
    """The stock's past results-day reactions (first session that traded on the news), newest last, de-duplicated. Source priority: filing timestamp,
    earnings feed, board-meeting date (timing then UNKNOWN: the larger of the meeting day and the next session is taken)."""
    found = []   # (anchor_idx, src, timing, filing)
    for x in ev['outc'].get(sym, []):
        tm = timing_from_ts(x.get('ts') or '', x['date'], known)
        a = FB.event_anchor(dates, x['date'], tm)
        if a is not None and a <= i:
            found.append((a, 'announcement_ts', tm, x['date']))
    for x in ev['ep'].get(sym, []):
        a = FB.event_anchor(dates, x['filing_day'], x.get('timing'))
        if a is not None and a <= i:
            found.append((a, 'earnings_feed', x.get('timing'), x['filing_day']))
    for m in meeting_clusters(ev['meet'].get(sym, [])):
        md = m['meeting_date']
        if md >= dates[-1]:
            continue
        if md < dates[0]:
            continue
        if not C.is_trading_day(dt.date.fromisoformat(md), known)[0]:
            a = FB.event_anchor(dates, md, 'Holiday')
            tm = 'Holiday'
        else:
            k0 = FB.event_anchor(dates, md, 'During')
            if k0 is None:
                continue
            k1 = k0 + 1 if k0 + 1 <= i else None
            r0, r1 = reaction(sd, dates, k0), (reaction(sd, dates, k1) if k1 is not None else None)
            a, tm = k0, 'UNKNOWN'
            if r1 is not None and (r0 is None or abs(r1['day_pct']) > abs(r0['day_pct'])):
                a = k1
        if a is not None and a <= i:
            found.append((a, 'board_meeting', tm, md))
    found.sort()
    kept = []
    for f in found:
        if kept and f[0] - kept[-1][0] <= 3:
            if SRC_PRIORITY[f[1]] < SRC_PRIORITY[kept[-1][1]]:
                kept[-1] = f
            continue
        kept.append(f)
    out = []
    for a, src, tm, filing in kept:
        r = reaction(sd, dates, a)
        if r:
            out.append(dict(r, src=src, timing=tm, filing=filing))
    return out[-GAP_LAST_N:]


def gap_stats(hist: list) -> dict:
    days = [h['day_pct'] for h in hist if h.get('day_pct') is not None]
    gaps = [h['gap_pct'] for h in hist if h.get('gap_pct') is not None]
    n = len(days)
    s = dict(n=n, thin=n < GAP_OK_N, day=None, gap=None)
    if n:
        s['day'] = dict(median=C.r2(C.median(days)), p10=C.r2(C.percentile(days, 10)), p90=C.r2(C.percentile(days, 90)), worst=C.r2(min(days)), best=C.r2(max(days)),
                        share_down=round(sum(1 for x in days if x < 0) / n, 2))
    if gaps:
        s['gap'] = dict(median=C.r2(C.median(gaps)), p10=C.r2(C.percentile(gaps, 10)), worst=C.r2(min(gaps)))
    return s


def event_clock(sym: str, ev: dict, asof: str, known_until: str, known: set) -> dict:
    """The next results date from NSE board-meeting intimations known on `known_until`; status and the honest limits (timing of the release is unknown)."""
    feed = ev['feed']
    out = dict(status='NONE_KNOWN', results_date=None, intimated_on=None, reaction_session=None, latest_reaction_session=None, sessions_to=None,
               calendar_days_to=None, timing_known=False, source='NSE board-meeting intimation (announcements feed)', feed_asof=feed.get('asof'), feed_status=feed.get('status'),
               note=None)
    stale = feed.get('asof') is None or feed['asof'] < known_until[:10] and C.sessions_between(feed['asof'], known_until, known) > 2
    # outcome already filed after the as-of session (live view only: known_until > asof)
    for x in sorted(ev['outc'].get(sym, []), key=lambda r: r.get('ts') or ''):
        tm = timing_from_ts(x.get('ts') or '', x['date'], known)
        rs = C.next_session(x['date'], 1, known)[0] if tm in ('After', 'Holiday') else C.first_session_on_or_after(x['date'], known)[0]
        if rs > asof:
            out.update(status='RESULTS_OUT_REACTION_PENDING', results_date=x['date'], filed_at=x.get('ts'), filing_timing=tm, reaction_session=rs,
                       latest_reaction_session=rs, sessions_to=C.sessions_between(asof, rs, known),
                       calendar_days_to=(dt.date.fromisoformat(rs) - dt.date.fromisoformat(asof)).days, timing_known=True,
                       note=f"Results were filed {nice(x['date'])} ({tm}). The first session that trades on them is {nice(rs)}; it is not in the bhavcopy yet.")
            return out
    up = [m for m in meeting_clusters(ev['meet'].get(sym, [])) if m['meeting_date'] >= asof]
    if not up:
        out['status'] = 'FEED_STALE' if stale else 'NONE_KNOWN'
        out['note'] = ('The announcements feed is stale (as of %s): a results date may exist that this tool has not seen.' % feed.get('asof') if stale else
                       'No results board meeting is announced yet. Results usually come with 5-10 days notice.')
        return out
    m = min(up, key=lambda r: r['meeting_date'])
    md = m['meeting_date']
    if md == asof:
        react = C.next_session(asof, 1, known)[0]
        latest = react
        note = f'Results board meeting is today ({nice(md)}); the reaction is most likely the next session.'
    elif C.is_trading_day(dt.date.fromisoformat(md), known)[0]:
        react, latest = md, C.next_session(md, 1, known)[0]
        note = f'Results board meeting on {nice(md)}: the reaction comes that session if released in market hours, else {nice(latest)}.'
    else:
        react = C.first_session_on_or_after(md, known)[0]
        latest = react
        note = f'Results board meeting on {nice(md)}, a market holiday: the first reaction is {nice(react)}.'
    out.update(status='UPCOMING', results_date=md, intimated_on=m['intimated'], reaction_session=react, latest_reaction_session=latest,
               sessions_to=C.sessions_between(asof, react, known), calendar_days_to=(dt.date.fromisoformat(md) - dt.date.fromisoformat(asof)).days, note=note)
    if stale:
        out['note'] += f" (feed as of {feed.get('asof')}: a rescheduled date would not be seen.)"
    return out


def pre_results_block(pos, close: float, adr_pct: float, hist: list, ev_clock: dict, planned_stop: Optional[float], capital: float) -> dict:
    """Section 14.4: this stock's own results-day moves and the rupee loss at the 10th-percentile move for FULL / HALF / ZERO size."""
    st = gap_stats(hist)
    own_p10 = st['day']['p10'] if st['day'] else None
    floor = -GAP_FLOOR_ADR * adr_pct
    if own_p10 is None:
        move, kind, basis = floor, 'floor_no_history', f'no results history for this stock: the floor of {GAP_FLOOR_ADR:g} ADR ({floor:.1f}%) is used'
    elif st['thin'] and floor < own_p10:
        move, kind, basis = floor, 'floor_thin', f"only {st['n']} past results: the {GAP_FLOOR_ADR:g}-ADR floor ({floor:.1f}%) is harsher than this stock's own 10th percentile ({own_p10:.1f}%), so the floor is used"
    else:
        move, kind, basis = own_p10, 'own_p10', f"this stock's own 10th-percentile results-day move over its last {st['n']} results"
    q = pos.qty
    after = close * (1 + move / 100.0)
    opts = {}
    for name, hold_frac in (('full', 1.0), ('half', 0.5), ('zero', 0.0)):
        hq, sq = q * hold_frac, q * (1 - hold_frac)
        loss = hq * (after - close)
        total = sq * (close - pos.avg_price) + hq * (after - pos.avg_price)
        opts[name] = dict(hold_qty=round(hq, 2), sell_qty_now=round(sq, 2), loss_vs_today_rs=round(loss, 2) + 0.0, pnl_total_rs=round(total, 2),
                          pnl_total_pct_of_capital=round(100 * total / capital, 2) if capital else None)
    note = ('A stop does not cap a results gap. ' + (f"Your stop {planned_stop:,.2f} is {100 * (close - planned_stop) / close:.1f}% under the close, but the 10th-percentile move "
            f"({move:.1f}%) lands at about {after:,.2f}" + (', below the stop.' if after < planned_stop else ', above the stop.') if planned_stop else ''))
    return dict(history=hist, stats=st, move_pct_used=round(move, 2), move_kind=kind, basis=basis, price_after=round(after, 2), options=opts, stop_note=note,
                owner_decision='The owner chooses: hold full, hold half, or be flat before results. The tool never pretends a stop caps a gap.')


# ================================================================= character
def _adr_series(sd, lo: int, hi: int) -> dict:
    return {j: sd.adr(j) for j in range(lo, hi + 1) if sd.bars[j] is not None}


def shakeout_habit(sd, dates: list, i: int) -> dict:
    """How often the stock broke from above - its low went >= SHAKE_DEPTH_ADR under EMA21 (prior close above it) or under the prior-20-session low - and
    closed back above that level within 3 sessions (the section 14.2 rule; the 5-session count is shown beside it). Adjusted scale (chain A); only data up to
    i is read; an undercut younger than 5 sessions is still pending and not counted."""
    A, ema = sd.chain()
    bars = sd.bars
    lo = max(25, i - 260)
    adr = _adr_series(sd, lo - 1, i)
    horizon = SHAKE_RECLAIM_SESSIONS + 2

    def ladj(j):
        b = bars[j]
        return b.l * A[j] / b.c if (b is not None and b.l is not None and b.c) else None

    eps, j = [], lo
    while j <= i - horizon:
        b = bars[j]
        a = adr.get(j - 1)
        low = ladj(j)
        if b is None or not a or low is None or A[j - 1] is None or ema[j - 1] is None:
            j += 1
            continue
        px = A[j - 1] * a / 100.0
        base_lows = [x for x in (ladj(k) for k in range(j - 20, j)) if x is not None]
        if len(base_lows) < 15:
            j += 1
            continue
        base = min(base_lows)
        d_ema = (ema[j - 1] - low) / px if A[j - 1] >= ema[j - 1] else -1.0     # a break FROM ABOVE: a stock already under its EMA21 is in a downtrend, not shaking out
        d_base = (base - low) / px
        depth, level, ref = (d_ema, ema[j - 1], 'EMA21') if d_ema >= d_base else (d_base, base, 'base')
        if depth >= SHAKE_DEPTH_ADR:
            back = None
            for k in range(j, j + horizon + 1):
                if bars[k] is not None and A[k] >= level:
                    back = k - j
                    break
            eps.append(dict(date=dates[j], ref=ref, depth_adr=round(depth, 2), reclaimed=back is not None and back <= SHAKE_RECLAIM_SESSIONS, sessions_to_reclaim=back))
            j += horizon + 1
        else:
            j += 1
    k = len(eps)
    rec3 = sum(1 for e in eps if e['reclaimed'])
    rec5 = sum(1 for e in eps if e['sessions_to_reclaim'] is not None)
    rate = rec3 / k if k else None
    label = 'THIN' if k < SHAKE_MIN_EPISODES else ('SHAKEOUT_PRONE' if rate >= SHAKE_PRONE_RATE else ('FAILS_AFTER_UNDERCUT' if rate <= SHAKE_FAIL_RATE else 'MIXED'))
    return dict(label=label, episodes=k, reclaimed=rec3, reclaimed_within_5=rec5, reclaim_rate=round(rate, 2) if rate is not None else None, last=eps[-3:],
                rule=(f'break from above: the low goes >= {SHAKE_DEPTH_ADR:g} ADR under EMA21 (prior close above it) or under the prior-20-session low, and the close is back above '
                      f'that level within {SHAKE_RECLAIM_SESSIONS} sessions (5-session count shown too)'))


def winner_mae(sd, i: int) -> dict:
    """MAE of this stock's past winning swings: entry at a close above SMA50; a win = +SWING_WIN_ADR within SWING_HORIZON sessions before a -SWING_LOSS_ADR
    fall. MAE is measured in ADR from the entry close. Non-overlapping swings. Generic price proxy, not the owner's trades; PROVISIONAL."""
    A, _e = sd.chain()
    bars = sd.bars
    lo = max(60, i - 290)
    adr = _adr_series(sd, lo, i)
    maes, wins, cands, j = [], 0, 0, lo

    def hadj(k):
        b = bars[k]
        return b.h * A[k] / b.c if (b is not None and b.h is not None and b.c) else None

    def ladj(k):
        b = bars[k]
        return b.l * A[k] / b.c if (b is not None and b.l is not None and b.c) else None
    while j + SWING_HORIZON <= i:
        b = bars[j]
        a = adr.get(j)
        w = [A[k] for k in range(j - 49, j + 1) if bars[k] is not None and A[k] is not None]
        if b is None or not a or len(w) < 45 or A[j] is None or A[j] <= sum(w) / len(w):
            j += 1; continue
        cands += 1
        px = A[j] * a / 100.0
        tgt, floor_ = A[j] + SWING_WIN_ADR * px, A[j] - SWING_LOSS_ADR * px
        low_so_far, res = A[j], None
        for k in range(j + 1, j + SWING_HORIZON + 1):
            lk, hk = ladj(k), hadj(k)
            if lk is None or hk is None:
                continue
            low_so_far = min(low_so_far, lk)
            if low_so_far <= floor_:
                res = 'loss'; break
            if hk >= tgt:
                res = 'win'; break
        if res == 'win':
            wins += 1
            maes.append((A[j] - low_so_far) / px)
            j = k + 1
        else:
            j += 5
    n = len(maes)
    out = dict(swings_tested=cands, wins=wins, n=n, thin=n < SWING_MIN_WINS, median_adr=None, p80_adr=None, max_adr=None, stop_width_adr=None,
               rule=f'entry = close above SMA50; win = +{SWING_WIN_ADR:g} ADR within {SWING_HORIZON} sessions before -{SWING_LOSS_ADR:g} ADR; MAE in ADR from the entry close')
    if n:
        out.update(median_adr=C.r2(C.median(maes)), p80_adr=C.r2(C.percentile(maes, STOP_WIDTH_PCTL)), max_adr=C.r2(max(maes)),
                   stop_width_adr=C.r2(C.percentile(maes, STOP_WIDTH_PCTL)), _maes=maes)
    return out


def stretch_stats(sd, i: int) -> dict:
    """Stretch above EMA21 in ADR (chain-adjusted) now and the stock's own TP_STRETCH_PCTL percentile over the last 250 sessions."""
    A, ema = sd.chain()
    vals = []
    for j in range(max(0, i - 250), i + 1):
        a = sd.adr(j) if sd.bars[j] is not None else None
        if a and A[j] is not None and ema[j] is not None:
            vals.append((j, (A[j] - ema[j]) / (A[j] * a / 100.0)))
    out = dict(now=None, p_own=None, pctl=TP_STRETCH_PCTL, n=len(vals))
    if vals and vals[-1][0] == i:
        out['now'] = round(vals[-1][1], 2)
    if len(vals) >= TP_STRETCH_MIN_OBS:
        out['p_own'] = round(C.percentile([v for _j, v in vals[:-1]], TP_STRETCH_PCTL), 2)
    return out


# ================================================================= theme + regime
def theme_block(sym: str, radar: Optional[dict], asof: str) -> dict:
    """Cluster Radar state of every group the stock belongs to. EXIT_WATCH in any lens sets theme_exit_watch. A radar built AFTER asof is ignored (look-ahead)."""
    out = dict(available=False, groups=[], theme_exit_watch=False, attribution_group=None, members=[], note=None, radar_session=None)
    if not isinstance(radar, dict):
        out['note'] = 'cluster_radar.json missing'; return out
    sess = (radar.get('meta') or {}).get('session')
    out['radar_session'] = sess
    if sess and sess > asof:
        out['note'] = f'cluster_radar.json is for {sess}, after {asof}: not used (look-ahead)'; return out
    out['available'] = True
    if sess and sess < asof:
        out['note'] = f'cluster_radar.json is for {sess}, older than {asof}: group states may be stale'
    pick = {}
    for lens, L in (radar.get('lenses') or {}).items():
        for g in L.get('groups') or []:
            if sym in (g.get('members') or []) or any(x.get('s') == sym for x in (g.get('leaders') or [])):
                out['groups'].append(dict(lens=lens, name=g.get('name'), state=g.get('state'), rank=g.get('rank'), score=g.get('score'), n=g.get('n')))
                pick[lens] = g
                if g.get('state') == 'EXIT_WATCH':
                    out['theme_exit_watch'] = True
    for c in radar.get('emergentClusters') or []:
        if sym in (c.get('members') or []):
            out['groups'].append(dict(lens='emergent', name=c.get('name'), state=c.get('state'), rank=c.get('rank'), score=c.get('score'), n=c.get('n')))
            if c.get('state') == 'EXIT_WATCH':
                out['theme_exit_watch'] = True
    for lens in ('sub', 'industry', 'super'):
        if lens in pick:
            out['attribution_group'] = pick[lens].get('name')
            out['members'] = pick[lens].get('members') or []
            break
    return out


# ================================================================= the decision
def _half(q: float) -> float:
    return float(max(1, math.floor(q / 2))) if q >= 2 else 0.0


def _sh(n: float) -> str:
    return f"{n:g} share" + ('' if abs(n - 1) < 1e-9 else 's')


def tp_plan(r_now, mfe_r, give_back, stretch_now, stretch_p, qty: float, sold: float) -> dict:
    """Take-profit tranches (section 14.3), idempotent against the trade log: `sold` = shares already sold since entry, so a tranche that was taken is not
    asked for again. Tranche 1 at +1R, tranche 2 at the stock's own stretch percentile, the rest when the give-back rule trips."""
    orig = qty + sold
    frac = sold / orig if orig else 0.0
    done1, done2 = frac >= TP1_FRACTION * 0.9, frac >= 2 * TP1_FRACTION * 0.9
    t1 = bool(r_now is not None and r_now >= TP1_R and not done1)
    t2 = bool(stretch_now is not None and stretch_p is not None and stretch_now >= stretch_p and r_now is not None and r_now > 0 and not done2)
    gb = bool(mfe_r is not None and mfe_r >= TP_MIN_MFE_R and give_back is not None and give_back >= TP_GIVEBACK and r_now is not None and r_now > 0)
    sell = 0.0
    if gb:
        sell = qty
    elif t1 or t2:
        target = (2 if t2 else 1) * TP1_FRACTION
        sell = min(qty, max(1.0, math.floor(orig * target + 1e-9) - sold)) if orig >= 2 else qty
    return dict(tranche1=t1, tranche2=t2, give_back=gb, sell_qty=float(sell), orig_qty=orig, sold_frac=round(frac, 2))


# ---------------------------------------------------------------- PE_EXITS plain words (vocabulary for the test kit; decide() is unchanged)
# Keys match the rule names in archetypes.simulate_exit. Plain English, no jargon left unexplained.
EXIT_WORDS = {
    'HARD_STOP': 'A stop breach is always an exit: sell at the stop, or at the open if the stock gaps through it.',
    'PARTIAL_R1_OR_SUPPLY': 'Sell one third at +1R, or at the first supply if that comes first.',
    'PARTIAL_R1_OR_5PCT': 'Sell one third at +1R or +5% from entry, whichever comes first.',
    'PARTIAL_R2': 'Sell the partial at +2R: one third in the doc version, one half in the teacher version.',
    'BE_AFTER_PARTIAL': 'After the partial, move the stop up to your entry price from the next session.',
    'BE_AT_2_5R': 'Keep the original stop until the trade is +2.5R, then move it up to your entry price.',
    'TRIM_ADR_STRETCH': 'Sell one third when the close is two daily ranges (ADR) above the 21-day average.',
    'TRIM_EXT5': 'Sell 15% when the close is 20% above the 5-day average.',
    'TRIM_BASE_EXT': 'Sell 20% when the close is 20% above your entry (base extension).',
    'TRAIL_EMA10': 'Trail the rest under the 10-day average, judged on closes.',
    'TRAIL_EMA21': 'Trail the rest under the 21-day average, judged on closes.',
    'TRAIL_SMA50': 'Trail the rest under the 50-day average, judged on closes.',
    'TRAIL_KALMAN': 'Trail the rest under the stock\'s smoothed trend line, less its uncertainty band.',
    'TRAIL_SELECT': 'Trail the average this stock has held most often over the last 250 sessions.',
    'CLOSE_ONE': 'The trail exits on a single close under it.',
    'CLOSE_R55': 'The trail exits after two closes in a row under it.',
    'CLOSE_R81': 'The trail exits after two closes under it, where the second close also breaks the prior day low.',
    'LATE_CHASE': 'More than 1.5% above the pivot: a late entry.',
    'CHASE': 'More than 3% above the pivot: chasing the stock.',
    'REWARD_FLOOR_FAIL': 'Room to the first supply is below the reward floor, so the trade does not pay enough for its risk.',
}


def exit_words(key: str) -> str:
    """Plain-English line for one exit rule key. Raises KeyError on an unknown key, so a typo cannot ship a blank line."""
    return EXIT_WORDS[key]


_LEGACY_HOVER = {
    'CHOPPY': 'legacy rule would say: sell one third at +1R or first supply, stop to entry, one third at a 2 ADR stretch, rest on 10-day closes.',
    'EXPANDING': 'legacy rule would say: sell one third at +2R, rest on 21-day closes; the stop does not move until then.',
}


def _exit_policy(f: dict, state: str) -> dict:
    """Display block for a holding. primary = the polymorphic action (the default for new plans, router state from market_state.json);
    hover = the legacy action. Information only: the decision state, action and stop rules above are unchanged, and an exit decision is never softened."""
    router = f.get('router_state') or 'CHOPPY'
    r = f.get('r_now')
    rs = f'{r:+.2f}R' if r is not None else 'R unknown'
    if state in ('EXIT', 'EXIT_BEFORE'):
        primary = 'Exit rule has fired: sell as the decision says. The polymorphic policy does not override a stop.'
    elif r is None:
        primary = 'Set the stop first: the breakeven levels need a stop to measure R from.'
    elif router == 'CHOPPY':
        if r >= 1.0 and (f.get('tp') or {}).get('tranche1'):
            primary = f'Sell one third now (+1R reached, {rs}), move the stop to your entry price, and trail the rest on the R81 close rule under the average this stock has held most.'
        elif r >= 1.0:
            primary = f'First third already taken ({rs}). Stop at your entry price; trail the rest on the R81 close rule under the average this stock has held most.'
        else:
            primary = f'Hold the stop. At +1R (or +5%, whichever first) sell one third and move the stop to entry. Now {rs}.'
    else:
        if r >= AR.PE_EXPAND_BE_R:
            primary = f'Stop at your entry price ({rs}, past +{AR.PE_EXPAND_BE_R:g}R). Trail the rest on the R81 close rule under the average this stock has held most.'
        else:
            primary = f'Keep the original stop until +{AR.PE_EXPAND_BE_R:g}R. Now {rs}.'
    return dict(version=AR.NEW_PLAN_VERSION, router_state=router, primary=primary, hover=_LEGACY_HOVER.get(router, _LEGACY_HOVER['CHOPPY']))


def decide(f: dict) -> dict:
    """Section 14.3 as code. `f` is a flat dict of facts (built in analyze()); pure, so it is unit-testable without any market data.
    Returns dict(state, headline, reasons[], noise_vs_damage, action, qty_action, hold_through, exit_nag, add_back, evidence)."""
    sym, close, q = f['symbol'], f['close'], f['qty']
    label, idio = f.get('label'), f.get('idio_adr')
    ep = f.get('episode') or {}
    cat, stop = f.get('cat'), f.get('stop')
    dist_read = label == 'DISTRIBUTION' or bool(f.get('dist_latest'))
    big_dist = label == 'DISTRIBUTION' and idio is not None and -idio >= EXIT_IDIO_ADR
    below_cat = cat is not None and close < cat
    ev_soon = f.get('event_sessions_to') is not None and f['event_sessions_to'] <= EVENT_WATCH_SESSIONS

    # ---- noise vs damage (the copilot's one-line call)
    if below_cat or big_dist or (f.get('theme_exit_watch') and f.get('below_sma50')):
        nvd = 'DAMAGE'
    elif not f.get('in_decline'):
        nvd = 'NO_DECLINE'
    elif label in ('BETA_FLUSH', 'RETAIL_SHAKEOUT'):
        nvd = 'NOISE'
    else:
        nvd = 'UNCLEAR'

    # ---- EXIT rules (always honoured). Each: (rule, headline fragment, plain text)
    ex = []
    if below_cat:
        ex.append(('CATASTROPHIC_STOP', f"closed at {_px(close)}, below the catastrophic stop {_px(cat)}",
                   f"{sym} closed at {_px(close)}, below its catastrophic stop {_px(cat)} ({f.get('cat_rule')}). The catastrophic stop is not negotiable. Sell."))
    if big_dist:
        k = f.get('dist_days') or 0
        ex.append(('DISTRIBUTION', f"institutional selling, {-idio:.1f} ADR of damage beyond the market",
                   f"The fall is distribution, not noise: {k} of {f.get('down_days')} down days closed like distribution days (heavy turnover or large tickets with a weak close), "
                   f"late strength today is {C.r2(f.get('ls'))}, and the stock lost {-idio:.1f} ADR more than the market explains (the exit line is {EXIT_IDIO_ADR:g} ADR)."))
    if f.get('theme_exit_watch') and f.get('below_sma50'):
        ex.append(('THEME_EXIT_WATCH', "its theme is on EXIT_WATCH and it is under its 50-day average",
                   f"Its theme ({f.get('theme_exit_names')}) is on EXIT_WATCH and {sym} is below its 50-day average ({_px(f.get('sma50'))})."))
    if ep.get('active') and ep.get('expired'):
        ex.append(('TIME_BOX', f"no reclaim in {TIME_BOX_SESSIONS} sessions after the stop broke",
                   f"The stop broke on {nice(ep['start_date'])} and there has been no reclaim in {TIME_BOX_SESSIONS} sessions (a close above the prior-day high with late strength > 0 "
                   f"and back over {_px(stop)}). The time box is over: sell the rest."))
    if ep.get('active') and not ep.get('expired'):
        soft_fail = []
        if label not in ('BETA_FLUSH', 'RETAIL_SHAKEOUT'):
            if label:
                soft_fail.append(f'the decline is not a flush or a retail shakeout (it reads {label})')
            elif not f.get('in_decline'):
                soft_fail.append('there is no flush-type decline to excuse it (the stock is within 1 ADR of its recent peak close)')
            else:
                soft_fail.append(f"the decline could not be classified ({f.get('decline_reason') or 'missing data'}), so it cannot earn the exemption")
        if not f.get('regime_ok'):
            soft_fail.append(f"the market is not in a FLUSH (now {f.get('regime_state') or 'UNKNOWN'}; {f.get('regime_at_breach') or 'UNKNOWN'} when the stop broke)")
        if f.get('theme_exit_watch'):
            soft_fail.append('its theme is on EXIT_WATCH')
        # M5: the flush exemption is UNTESTED (registry id flush_stop_exemption). Until it is PROVEN it is text only: a broken stop is an EXIT.
        if not RG.can_act('flush_stop_exemption'):
            soft_fail.append("the flush stop exemption is UNTESTED in the feature registry (flush_stop_exemption), so it cannot be applied")
        if soft_fail:
            how = (f"low {_px(ep.get('start_low'))}" if ep.get('breach_kind') != 'closed_below_stop' else f"closed {_px(ep.get('start_close'))}") + f" on {nice(ep.get('start_date'))}"
            ex.append(('STOP_BREACH', f"the trading stop {_px(stop)} broke and the flush exemption does not apply",
                       f"The trading stop {_px(stop)} broke ({how}) and the flush exemption does not apply: " + '; '.join(soft_fail) + '. The stop is honoured.'))

    # Day-3 < +0.5R time-stop (Fable §1.5 / §6 item 8) wired into decide()
    if (f.get('setup') == 'LEADER_PULLBACK' or f.get('lp_note') is not None) and f.get('days_held') is not None:
        r_now = f.get('r_now')
        if f['days_held'] >= LP_TIME_STOP_DAY and r_now is not None and r_now < LP_TIME_STOP_R:
            ex.append(('TIME_STOP', f"day {f['days_held']} time-stop ({r_now:+.2f}R < +{LP_TIME_STOP_R:g}R hurdle)",
                       f"LEADER_PULLBACK time stop: day {f['days_held']} and only {r_now:+.2f}R (needs +{LP_TIME_STOP_R:g}R by day {LP_TIME_STOP_DAY}). The tested plan says exit."))
        elif f['days_held'] > LP_MAX_HOLD_DAY:
            ex.append(('MAX_HOLD', f"held {f['days_held']} sessions (max hold is {LP_MAX_HOLD_DAY} sessions)",
                       f"LEADER_PULLBACK max hold is day {LP_MAX_HOLD_DAY}; this is day {f['days_held']}. The tested exit has passed: sell."))

    is_lower_locked = bool(f.get('locked_lower') or (f.get('high') is not None and f.get('low') is not None and f['high'] == f['low'] and (f.get('close', 0) < f.get('prev_close', f.get('close', 0)) or (f.get('stock_ret') is not None and f['stock_ret'] < 0))))

    # 2-way pre-results rule (Fable §1.5 / §6 item 8: RESULTS_AHEAD <= 2 sessions).
    # SAFETY (round-2 audit, APOLLO): a STOP_BREACH is never removed here. The noise hold-through branch below is NOT PROVEN
    # (registry gate id pre_results_two_way): it is advisory text only, with no state, action or size change.
    ev_ahead_2 = f.get('event_sessions_to') is not None and f['event_sessions_to'] <= 2
    has_stop_breach = any(x[0] == 'STOP_BREACH' for x in ex)
    has_decline_into_results = ev_ahead_2 and (f.get('in_decline') or has_stop_breach)
    pre_results_decision = None
    apollo_note = None
    if has_decline_into_results and not below_cat and not is_lower_locked:
        if dist_read or label == 'DISTRIBUTION':
            # Distribution footprint into results: EXIT_BEFORE the print. Additive: any STOP_BREACH stays in ex.
            ex.append(('PRE_RESULTS_EXIT', f"results in {f['event_sessions_to']} session(s) with distribution footprint",
                       f"Results are in {f['event_sessions_to']} session(s) and decline is distribution: EXIT_BEFORE the print."))
            pre_results_decision = ('EXIT_BEFORE', 'SELL_ALL')
        elif label in ('BETA_FLUSH', 'RETAIL_SHAKEOUT'):
            # APOLLO noise hold-through: NOT PROVEN. Text only.
            apollo_note = (f"NOT PROVEN, advisory only (no action or size change): results in {f['event_sessions_to']} session(s) and the decline reads "
                           f"{label}. A hold-through through the print has no valid evidence yet, so any stop break is still an exit.")

    trim_qty = _half(q)
    trimmed = f.get('trimmed_qty_since_breach') or 0
    state, action, add_back = None, 'NONE', None
    notes = []
    if apollo_note:
        notes.append(apollo_note)
    if is_lower_locked:
        state, action = 'UNSELLABLE', 'LOCKED_MARKET'
    elif ex:
        if pre_results_decision is not None and pre_results_decision[0] == 'EXIT_BEFORE':
            state, action = 'EXIT_BEFORE', 'SELL_ALL'
        else:
            state, action = 'EXIT', 'SELL_ALL'
    elif ep.get('active'):
        state, action = 'TRIM_HALF_RECLAIM_WATCH', ('HOLD_TRIMMED' if trimmed > 0 else 'SELL_HALF')
    elif ep.get('reclaimed_on') == f.get('asof'):
        if trimmed > 0:
            if f.get('cooldown_active'):
                state, action = 'HOLD', 'NONE'
                notes.append("The stop broke earlier and reclaimed today, but re-entry is blocked: cooldown is still active.")
            elif f.get('can_act') is False:
                state, action = 'HOLD', 'NONE'
                notes.append("The stop broke earlier and reclaimed today, but ADD_BACK / RE_ENTER is gated: registry status does not permit ACT.")
            else:
                state, action = 'RE_ENTER', 'ADD_BACK'
                add_back = dict(qty=trimmed, text=f"The reclaim fired today: add back the {_sh(trimmed)} you trimmed.")
        else:
            state, action = 'HOLD', 'NONE'
            notes.append("The stop broke earlier and reclaimed today (a close above the prior-day high with late strength > 0); no trim is on record, so there is nothing to add back.")
    if state is None:
        tp = f.get('tp') or {}
        if tp.get('give_back') or tp.get('tranche1') or tp.get('tranche2'):
            state, action = 'TAKE_PROFIT', ('SELL_ALL' if tp.get('give_back') else 'SELL_TRANCHE')
    if state is None:
        worsening = (label in ('MIXED', 'DISTRIBUTION')) or bool(f.get('dist_latest'))
        state = 'HOLD_WATCH' if (worsening or ev_soon) else 'HOLD'

    # ---- reasons, in the order the owner reads them: the rule that fired, then the evidence
    reasons = [dict(rule=r, text=t) for r, _h, t in ex]
    if is_lower_locked:
        reasons.insert(0, dict(rule='LOCKED_MARKET', text=f"{sym} is locked at lower circuit ({_px(close)}, high == low). Market is locked: sell order cannot execute today."))
    if state == 'TRIM_HALF_RECLAIM_WATCH':
        kind = (f"the intraday low {_px(ep.get('start_low'))} went through it and the close held at {_px(ep.get('start_close'))}" if ep.get('breach_kind') == 'intraday_touch_closed_above'
                else f"it closed at {_px(ep.get('start_close'))}")
        reasons.append(dict(rule='STOP_BREACH_SOFT', text=f"Your trading stop {_px(stop)} broke on {nice(ep['start_date'])} ({kind}), but the evidence says noise, not damage, so it is not a full exit: "
                                                         f"the decline reads {label}, the market is in {f.get('regime_at_breach') or f.get('regime_state')}, and the theme is not on EXIT_WATCH."))
        if trimmed > 0:
            reasons.append(dict(rule='TRIM_HALF', text=f"Trim done: {_sh(trimmed)} sold since the break. The remaining {_sh(q)} stay on a short leash."))
        elif trim_qty:
            reasons.append(dict(rule='TRIM_HALF', text=f"Sell half now: {_sh(trim_qty)} of your {q:g}. Keep the rest on a short leash. (Log the sale in trades.jsonl so this is not asked again tomorrow.)"))
        else:
            reasons.append(dict(rule='TRIM_HALF', text=f"Only {_sh(q)} held, so it cannot be halved: hold it against the catastrophic stop."))
        sold_txt = ('the ' + _sh(trimmed) + ' you sold') if trimmed > 0 else 'the half you sold'
        reasons.append(dict(rule='RECLAIM_ADD_BACK', text=f"Add back {sold_txt} on a close above {_px(f.get('prior_high'))} "
                                                         f"(today's high) with late strength > 0 and a close back over {_px(stop)}."))
        reasons.append(dict(rule='TIME_BOX', text=f"Time box: no reclaim by the close of {nice(ep['expiry_session'])} ({TIME_BOX_SESSIONS} sessions after the break) means sell the rest."))
    if state == 'TAKE_PROFIT':
        reasons.append(dict(rule='TAKE_PROFIT', text=_tp_text(f)))
    if ev_soon and state != 'EXIT':
        reasons.append(dict(rule='EVENT_AHEAD', text=f"{f.get('event_note') or 'Results are close.'} That is {f['event_sessions_to']} session(s) away. A stop does not cap a results gap, so position size is "
                                                    f"the risk control: see the pre-results block for the full / half / zero-size choice."))
    reasons += [dict(rule=r, text=t) for r, t in _supporting(f)]
    reasons += [dict(rule='NOTE', text=t) for t in notes]
    if dist_read and not ex:
        reasons.append(dict(rule='DISTRIBUTION_NAG', text='A distribution read: heavy selling by institution-sized tickets. The exit is nagged TODAY; do not wait for the stop.'))

    # ---- hold-through block: every state that keeps shares carries the catastrophic stop and an expiry
    hold = None
    if state != 'EXIT' and cat is not None:
        remain = q - trim_qty if action == 'SELL_HALF' else (q - (f.get('tp') or {}).get('sell_qty', 0) if action == 'SELL_TRANCHE' else q)
        start = ep.get('start_date') or f['asof']
        if ep.get('active'):
            exp = ep.get('expiry_session')
        elif state in ('HOLD_WATCH', 'TAKE_PROFIT'):
            exp = C.next_session(f['asof'], TIME_BOX_SESSIONS, f.get('known'))[0]
        else:
            exp = None
        hold = dict(catastrophic_stop=round(cat, 2), rule=f.get('cat_rule'), shares_held=remain, max_loss_from_here_rs=round((close - cat) * remain, 2),
                    max_loss_from_entry_rs=round((f['avg'] - cat) * remain, 2), expiry_session=exp,
                    expiry_rule=(f"{TIME_BOX_SESSIONS} sessions after the stop broke ({nice(start)}): no reclaim by then means sell" if ep.get('active') else
                                 (f"{TIME_BOX_SESSIONS}-session limit on this hold-through: re-decide by {nice(exp)}" if exp else 'nothing adverse to hold through; the catastrophic stop still stands')),
                    note='The catastrophic stop is a close-below rule. A gap through it (results, news) can cost more: see the pre-results block.')
    if not (ex or dist_read):
        exit_nag = dict(today=False, text=None)
    else:
        exit_nag = dict(today=True, text=ex[0][2] if ex else 'A distribution read: heavy selling by institution-sized tickets. Exit it today; do not wait for the stop.')
    qty_action = {'SELL_ALL': q, 'SELL_HALF': trim_qty, 'SELL_TRANCHE': (f.get('tp') or {}).get('sell_qty'), 'ADD_BACK': (add_back or {}).get('qty')}.get(action)
    return dict(state=state, headline=_headline(f, state, action, ex), reasons=reasons, noise_vs_damage=nvd, action=action, qty_action=qty_action,
                hold_through=hold, exit_nag=exit_nag, add_back=add_back, evidence=STATUS, exit_policy=_exit_policy(f, state))


def _tp_text(f) -> str:
    tp = f['tp']
    if tp.get('give_back'):
        return (f"The trade was +{f['mfe_r']:.1f}R at its best and has given back {100 * f['give_back_frac']:.0f}% of that open profit (limit {100 * TP_GIVEBACK:.0f}%). "
                f"Sell the rest ({_sh(tp['sell_qty'])}) and keep the gain.")
    parts = []
    if tp.get('tranche1'):
        parts.append(f"the trade is +{f['r_now']:.1f}R (tranche 1 is at +{TP1_R:g}R)")
    if tp.get('tranche2'):
        parts.append(f"it is stretched {f['stretch_now']:.1f} ADR above its 21-day average, past this stock's own {TP_STRETCH_PCTL}th percentile ({f['stretch_p']:.1f} ADR)")
    txt = ' and '.join(parts)
    return txt[:1].upper() + txt[1:] + f". Sell {_sh(tp['sell_qty'])} and let the rest run with a trailing stop."


def _supporting(f: dict) -> list:
    """The evidence lines, in plain English, in the order the owner reads them: where the trade is, why it fell, who sold, what the stock usually does."""
    sym, close, avg = f['symbol'], f['close'], f['avg']
    out = []
    r = f.get('r_now')
    out.append(('TRADE', f"{sym} is {_px(close)}, {abs(100 * (close / avg - 1)):.1f}% {'below' if close < avg else 'above'} your {_px(avg)} cost"
                         + (f" ({r:+.2f}R)" if r is not None else '') + f"; worst point since entry {C.pct(f.get('mae_pct'))}, best {C.pct(f.get('mfe_pct'))}"
                         + (f"; day {f['days_held']} of the trade." if f.get('days_held') is not None else '.')))
    if f.get('in_decline'):
        mk, sr = f.get('market_ret'), f.get('stock_ret')
        beta = f.get('beta') or 1.0
        if f.get('idio_adr') is not None and mk is not None and sr is not None:
            out.append(('DAMAGE_ATTRIBUTION', f"It fell {abs(sr):.1f}% in {f['dd_n']} sessions from {nice(f['peak_date'])}. The market median fell {abs(mk):.1f}% over the same days and this stock moves "
                                              f"{beta:.2f}x the market{'' if f.get('beta_source') == 'estimated' else ' (beta assumed 1: too little history)'}, so about {abs(beta * mk):.1f} points of the "
                                              f"fall are the market. The stock's own damage is {-f['idio_adr']:.1f} ADR (an ADR is its normal daily range)."))
        elif sr is not None:
            out.append(('DAMAGE_ATTRIBUTION', f"It fell {abs(sr):.1f}% in {f['dd_n']} sessions but the damage could not be attributed ({f.get('decline_reason')})."))
        if f.get('theme_ret') is not None and f.get('vs_theme_pts') is not None:
            out.append(('THEME', f"Its theme ({f.get('theme_name')}, {f.get('theme_n')} stocks) moved {C.pct(f['theme_ret'])} over the same days, so the stock is {abs(f['vs_theme_pts']):.1f} points "
                                 f"{'worse' if f['vs_theme_pts'] < 0 else 'better'} than its group."))
        if f.get('label'):
            tz, dvz, nd = f.get('mean_tz'), f.get('mean_dvz'), f.get('down_days')
            k = f.get('dist_days') or 0
            who = {'BETA_FLUSH': 'The fall is the market (beta flush).', 'RETAIL_SHAKEOUT': 'Retail-sized selling with low delivery (a shakeout).',
                   'DISTRIBUTION': f'Institution-sized selling: {k} of {nd} down days closed like distribution days.',
                   'MIXED': 'The selling is mixed: neither clearly retail nor clearly institutional.'}[f['label']]
            out.append(('DECLINE_FOOTPRINT', f"{who} On the {nd} down days ticket size averaged z {C.r2(tz)} ({'small, retail-sized' if tz is not None and tz <= 0 else 'large'} tickets) and "
                                            f"delivery value z {C.r2(dvz)} ({'no' if dvz is not None and dvz < 1 else 'a'} delivery surge); {'late strength unavailable (the close is an auction price)' if f.get('auctionClose') else 'late strength today ' + str(C.r2(f.get('ls')))}"
                                            f"{' (first late support)' if f.get('ls') is not None and f['ls'] > 0 else ''}."))
    out.append(('REGIME_THEME', f"Market regime: {f.get('regime_state') or 'UNKNOWN'}"
                               + (f", day {f['regime_days']} after the flush" if f.get('regime_days') else '') + f". Theme state: {f.get('theme_states_text') or 'not in a ranked group'}."))
    if f.get('char_label') and f['char_label'] != 'THIN':
        out.append(('CHARACTER', f"{sym}'s own habit: {f['char_text']}"))
    elif f.get('char_label'):
        out.append(('CHARACTER', f"Too little history to read {sym}'s shakeout habit ({f.get('char_episodes', 0)} undercuts)."))
    if f.get('mae_pctile') is not None:
        out.append(('MAE_VS_WINNERS', f"The trade's worst point so far ({f['mae_now_adr']:.1f} ADR under entry) is at the {f['mae_pctile']:.0f}th percentile of the pullbacks in this stock's past winning swings"
                                      f" (median {f['win_med']:.1f} ADR, {STOP_WIDTH_PCTL}th percentile {f['win_p80']:.1f} ADR)" + (' - thin sample.' if f.get('win_thin') else '.')))
    if f.get('stop_width_note'):
        out.append(('STOP_WIDTH', f['stop_width_note']))
    if f.get('lp_note'):
        out.append(('SETUP_TIME_STOP', f['lp_note']))
    return out


def _headline(f, state, action, ex) -> str:
    sym = f['symbol']
    if state == 'UNSELLABLE':
        return f"UNSELLABLE {sym}: locked at lower circuit (high == low); market cannot execute exits today."
    if state == 'HOLD_THROUGH':
        return f"HOLD THROUGH {sym}: decline reads {f.get('label')} (noise, not damage) into results ({f.get('event_sessions_to')} session(s)). Cut size to half."
    if state == 'EXIT_BEFORE':
        return f"EXIT BEFORE {sym}: results in {f.get('event_sessions_to')} session(s) with {f.get('label') or 'distribution'} footprint. Exit before the print."
    if state == 'EXIT':
        return f"EXIT {sym}: {ex[0][1]}."
    if state == 'TRIM_HALF_RECLAIM_WATCH':
        what = 'HOLD the trimmed remainder of' if action == 'HOLD_TRIMMED' else 'TRIM HALF'
        return (f"{what} {sym} and watch for a reclaim: the stop broke but the fall reads {f.get('label')} in a {f.get('regime_at_breach') or f.get('regime_state')} market, not damage. "
                f"Hard stop {_px(f.get('cat'))}; no reclaim by {nice((f.get('episode') or {}).get('expiry_session'))} means sell.")
    if state == 'RE_ENTER':
        return f"RE-ENTER {sym}: the reclaim fired with late strength above zero. Add back what you trimmed."
    if state == 'TAKE_PROFIT':
        tp = f['tp']
        why = 'give-back rule' if tp.get('give_back') else ('tranche 1 and 2' if (tp.get('tranche1') and tp.get('tranche2')) else ('tranche 2, stretched' if tp.get('tranche2') else 'tranche 1'))
        return f"TAKE PROFIT {sym}: sell {_sh(tp['sell_qty'])} ({why}, {f.get('r_now'):+.1f}R)."
    if state == 'HOLD_WATCH':
        bits = []
        if f.get('event_sessions_to') is not None and f['event_sessions_to'] <= EVENT_WATCH_SESSIONS:
            bits.append(f"results in {f['event_sessions_to']} session(s)")
        if f.get('label') in ('MIXED', 'DISTRIBUTION') or f.get('dist_latest'):
            bits.append('the selling footprint is worsening')
        return f"HOLD {sym} but WATCH: " + ' and '.join(bits) + f". Hard stop {_px(f.get('cat'))}."
    return f"HOLD {sym}: thesis intact, no adverse footprint. Hard stop {_px(f.get('cat'))}."


# ================================================================= one position
class Env:
    """Everything shared by the positions of one run."""
    def __init__(self, **kw):
        self.__dict__.update(kw)


def analyze(pos, env: Env) -> dict:
    sym = pos.symbol
    base = dict(pos.to_dict(), warnings=list(pos.warnings))
    sd = env.ctx.S.get(sym)
    i = env.i
    nodata = lambda why: dict(base, status='NO_DATA', reason=why,   # noqa: E731
                              decision=dict(state=None, headline=f'{sym}: {why} Cannot assess; check it by hand.', reasons=[dict(rule='NO_DATA', text=why)],
                                            exit_nag=dict(today=False, text=None), hold_through=None, evidence=STATUS))
    if sd is None or sd.bars[i] is None or not F._pos(sd.bars[i].c):
        return nodata(f'no bhavcopy bar for {env.asof} (symbol not found or not traded)')
    adr_pct = sd.adr(i)
    if not adr_pct:
        return nodata('ADR could not be measured (too little clean history)')
    bars, dates = sd.bars, env.dates
    close = bars[i].c
    e, before = entry_index(dates, pos.entry_date)
    if pos.entry_date and e is None:
        base['warnings'].append(f'{sym}: entry_date {pos.entry_date} is after the as-of session {env.asof}; treated as not entered yet')
    L, stop, cat = build_levels(pos, sd, i, e, adr_pct)
    R = L['R_per_share']
    ts = trade_state(pos, sd, dates, i, e, R)
    ts['entry_before_window'] = before
    fpb, fpdoc = footprint_block(sym, sd, dates, i, env.fp_dir, env.asof)
    th = theme_block(sym, env.radar, env.asof)
    dec = decline_block(sd, dates, i, e, env.ctx.mkt, env.ctx.S, th['members'], sym)
    struct = structure_block(L, sd, i, e, env.FB, fpdoc)
    ep = breach_episode(sd, dates, e if e is not None else None, i, stop, env.known)
    f_i = sd.fp(i)
    st_ = stretch_stats(sd, i)
    shake = shakeout_habit(sd, dates, i)
    win = winner_mae(sd, i)

    # regime at the breach
    reg_now = env.regime.get('state')
    reg_breach = env.regime_by_date.get(ep['start_date']) if ep.get('start_date') else None
    regime_ok = reg_now == 'FLUSH' or reg_breach == 'FLUSH'
    # events
    clock = event_clock(sym, env.events, env.asof, env.known_until, env.known)
    hist = results_history(sym, env.events, sd, dates, i, env.FB, env.known)
    pre = pre_results_block(pos, close, adr_pct, hist, clock, pos.planned_stop, env.cfg['capital']) \
        if (clock['sessions_to'] is not None and clock['sessions_to'] <= EVENT_BLOCK_SESSIONS) else None
    # trades since the breach (for add-back / tranche bookkeeping)
    tr = env.trades_by_sym.get(sym, [])
    trimmed = sum(t.qty for t in tr if t.side == 'SELL' and ep.get('start_date') and t.date >= ep['start_date'])
    sold_since_entry = sum(t.qty for t in tr if t.side == 'SELL' and (pos.entry_date is None or t.date >= pos.entry_date))
    # take profit
    mfe_r, r_now, gb = ts.get('mfe_r'), ts.get('r_now'), ts.get('give_back_frac')
    tp = tp_plan(r_now, mfe_r, gb, st_['now'], st_['p_own'], pos.qty, sold_since_entry)
    # character facts
    mae_now_adr = None
    if ts.get('mae_px') is not None and e is not None:
        a0 = sd.adr(e) or adr_pct
        mae_now_adr = max(0.0, (pos.avg_price - ts['mae_px']) / (pos.avg_price * a0 / 100.0))
    mae_pctile = None
    if mae_now_adr is not None and win.get('_maes'):
        ms = win['_maes']
        mae_pctile = 100.0 * sum(1 for x in ms if x <= mae_now_adr) / len(ms)
    stop_note = None
    if stop is not None and win.get('stop_width_adr') is not None and e is not None:
        a0 = sd.adr(e) or adr_pct
        planned_adr = (pos.avg_price - stop) / (pos.avg_price * a0 / 100.0)
        share = 100.0 * sum(1 for x in win['_maes'] if x > planned_adr) / len(win['_maes'])
        stop_note = (f"Your stop is {planned_adr:.1f} ADR under cost; {share:.0f}% of this stock's past winning swings dipped further than that before working "
                     f"(a stock-specific stop at the {STOP_WIDTH_PCTL}th percentile would be {win['stop_width_adr']:.1f} ADR)" + (' - thin sample.' if win['thin'] else '.'))
    win_public = {k: v for k, v in win.items() if k != '_maes'}
    char_text = None
    if shake['label'] != 'THIN':
        char_text = (f"it broke 1+ ADR under its 21-day average or base {shake['episodes']} times in the last year and closed back above that level within {SHAKE_RECLAIM_SESSIONS} sessions "
                     f"{shake['reclaimed']} of those times ({100 * shake['reclaim_rate']:.0f}%; within 5 sessions: {shake['reclaimed_within_5']}): {shake['label'].replace('_', ' ').lower()}.")
    lp_note = None
    if pos.setup == 'LEADER_PULLBACK' and ts.get('days_held') is not None:
        if ts['days_held'] > LP_MAX_HOLD_DAY:
            lp_note = f"LEADER_PULLBACK max hold is day {LP_MAX_HOLD_DAY}; this is day {ts['days_held']}. The tested exit has passed: exit, or re-qualify the trade on purpose."
        elif ts['days_held'] >= LP_TIME_STOP_DAY and r_now is not None and r_now < LP_TIME_STOP_R:
            lp_note = f"LEADER_PULLBACK time stop: day {ts['days_held']} and only {r_now:+.2f}R (needs +{LP_TIME_STOP_R:g}R by day {LP_TIME_STOP_DAY}). The tested plan says exit."
    theme_states = '; '.join(f"{g['name']} [{g['lens']}] {g['state']}" for g in th['groups'][:4]) if th['groups'] else None
    theme_exit_names = ', '.join(g['name'] for g in th['groups'] if g['state'] == 'EXIT_WATCH') or None
    locked_lower = bool(bars[i].h is not None and bars[i].l is not None and bars[i].h == bars[i].l and ((bars[i].prev and bars[i].c < bars[i].prev) or (dec.get('stock_ret') or 0) < 0))
    cooldown_active = sym in (getattr(env, 'cooldown_syms', None) or set())
    can_act = bool((getattr(env, 'setup_can_act', None) or {}).get(pos.setup, False))
    facts = dict(symbol=sym, asof=env.asof, known=env.known, close=close, cooldown_active=cooldown_active, can_act=can_act, avg=pos.avg_price, qty=pos.qty, high=bars[i].h, low=bars[i].l, prev_close=bars[i].prev, locked_lower=locked_lower, setup=pos.setup, stop=stop, cat=cat,
                 cat_rule=(L['catastrophic'] or {}).get('rule'), label=dec.get('label'), idio_adr=dec.get('idio_adr'), in_decline=dec['in_decline'],
                 stock_ret=dec.get('stock_ret'), market_ret=dec.get('market_ret'), beta=dec.get('beta'), beta_source=dec.get('beta_source'), dd_n=dec.get('n'),
                 peak_date=dec.get('peak_date'), mean_tz=dec.get('mean_tz'), mean_dvz=dec.get('mean_dvz'), ls=dec.get('ls'), down_days=dec.get('down_days'), dist_days=dec.get('dist_days'),
                 decline_reason=dec.get('reason'), theme_ret=dec.get('theme_ret'), theme_n=dec.get('theme_n'), vs_theme_pts=dec.get('vs_theme_pts'), theme_name=th['attribution_group'],
                 theme_exit_watch=th['theme_exit_watch'], theme_exit_names=theme_exit_names, theme_states_text=theme_states,
                 below_sma50=struct.get('below_sma50'), sma50=struct.get('sma50'), dist_latest=(f_i['class'] == 'DISTRIBUTION' and (f_i['ret'] or 0) < 0),
                 regime_state=reg_now, router_state=AR.router_state(env.asof)[0], regime_at_breach=reg_breach, regime_ok=regime_ok, regime_days=env.regime.get('daysSinceFlush'),
                 episode=ep, event_sessions_to=clock['sessions_to'], reaction_session=clock['reaction_session'], event_note=clock.get('note'), r_now=r_now, mfe_r=mfe_r, give_back_frac=gb,
                 mae_pct=ts.get('mae_pct'), mfe_pct=ts.get('mfe_pct'), days_held=ts.get('days_held'), tp=tp, stretch_now=st_['now'], stretch_p=st_['p_own'],
                 trimmed_qty_since_breach=trimmed, char_label=shake['label'], char_text=char_text, char_episodes=shake['episodes'], mae_now_adr=mae_now_adr, mae_pctile=mae_pctile,
                 win_med=win.get('median_adr'), win_p80=win.get('p80_adr'), win_thin=win['thin'], stop_width_note=stop_note, lp_note=lp_note)
    if stop is None or cat is None:
        return dict(base, status='NO_STOP_LEVEL', reason='no stop or thesis level could be derived',
                    decision=dict(state=None, headline=f'{sym}: no stop level on file or derivable. Add planned_stop to positions.json.', reasons=[], exit_nag=dict(today=False, text=None),
                                  hold_through=None, evidence=STATUS))
    decision = decide(facts)
    plain_stop = None
    if pos.planned_stop is None:
        decision['reasons'].append(dict(rule='NO_PLANNED_STOP', text=f"No planned stop on file: the {L['thesis_source'].replace('_', ' ')} {_px(stop)} is used as a stand-in. Add your real stop to positions.json."))
    return dict(base, status='OK', asof=env.asof, trade=ts, levels=dict(L, **{k: v for k, v in struct.items()}), damage=dec, footprint=dict(fpb, decline_label=dec.get('label')),
                theme=dict((k, v) for k, v in th.items() if k != 'members'), regime=dict(now=reg_now, at_breach=reg_breach, days_since_flush=env.regime.get('daysSinceFlush')),
                episode=ep, event=dict(clock, pre_results=pre), character=dict(shakeout=shake, winners=win_public, stretch=st_, current_mae_adr=C.r2(mae_now_adr), current_mae_percentile=C.r2(mae_pctile, 0)),
                take_profit=dict(tp, sold_since_entry=sold_since_entry), decision=decision)


# ================================================================= exited names (RE-ENTER watch)
def exited_watch(env: Env, held: set) -> list:
    """Names stopped out in the last REENTER_WINDOW sessions with no open position: has a SHAKEOUT_WATCH reclaim fired?"""
    out, seen = [], set()
    log = G.analyse_log(env.trades)
    for x in reversed(log['exits']):
        sym = x['symbol']
        if sym in held or sym in seen or not x['stop_out'] or not x['full']:
            continue
        seen.add(sym)
        sd = env.ctx.S.get(sym)
        if sd is None:
            continue
        ei = next((k for k in range(len(env.dates) - 1, -1, -1) if env.dates[k] <= x['date']), None)
        if ei is None or env.i - ei > REENTER_WINDOW or sd.bars[env.i] is None:
            continue
        lo = max(ei - DD_LOOKBACK + 1, 0)
        cands = [(sd.bars[j].c, j) for j in range(lo, ei + 1) if sd.bars[j] is not None and sd.bars[j].c]
        label = None
        if cands:
            pk, pj = max(cands, key=lambda c: (c[0], c[1]))
            if pj < ei:
                label = F.decline_forensics(sd.bars, ei, ei - pj, env.ctx.mkt).get('label')
        fired = None
        for j in range(ei + 1, env.i + 1):
            ok, det = reclaim_at(sd, j, 0.0)
            f = sd.fp(j)
            if ok and f['tz'] is not None and f['tz'] >= 0:
                fired = (j, det)
        watch = label in ('BETA_FLUSH', 'RETAIL_SHAKEOUT')
        today = fired is not None and fired[0] == env.i and watch
        out.append(dict(symbol=sym, stopped_out_on=x['date'], exit_price=x['price'], sessions_since=env.i - ei, decline_at_exit=label,
                        shakeout_watch=watch, reenter_signal=today, reclaim_fired_on=env.dates[fired[0]] if fired else None,
                        state='RE_ENTER' if today else ('SHAKEOUT_WATCH' if watch else 'NO_REENTRY'),
                        text=(f"{sym}: the reclaim fired today with late strength above zero and ticket size at or above normal - a RE-ENTER signal (it lifts the re-entry cooldown only when the registry permits re-entry)." if today else
                              f"{sym}: stopped out {nice(x['date'])}; the fall read {label or 'unclassified'}. " + ('Watching for a close above the prior-day high with late strength > 0 and ticket z >= 0.' if watch else
                                                                                                                     'It was not a flush or shakeout, so no re-entry is watched.'))))
    return out


# ================================================================= alerts (same story shape as alerts.json)
ALERT_STATE = {'EXIT': 'EXIT', 'TRIM_HALF_RECLAIM_WATCH': 'TRIM', 'TAKE_PROFIT': 'TAKE_PROFIT', 'RE_ENTER': 'RE_ENTER'}


def make_alerts(asof: str, positions: list, exited: list, prev_state: dict) -> list:
    """One event per actionable position, in the cluster alerts.json shape (session, lens, group, name, state, prevState, reason, leaders, n, score, rank,
    nullPassed, members) plus type POSITION and the evidence fields. notify.py can send them once its policy lists the 'position' lens and these states."""
    ev = []

    def base(sym, state, headline, reasons, dec, extra):
        prev = (prev_state.get(sym) or {})
        ps = prev.get('prevState') if prev.get('session') == asof else prev.get('state')
        e = dict(session=asof, lens='position', type='POSITION', group=f'pos:{sym}', name=sym, state=state, prevState=ps, reason=headline, leaders=[], n=1, score=None, rank=None,
                 nullPassed=None, members=[sym], symbol=sym, action=(dec or {}).get('action'), reasons=[r['text'] for r in reasons], evidence=STATUS)
        e.update(extra)
        return e
    for p in positions:
        d = p.get('decision') or {}
        sym = p['symbol']
        if d.get('state') is None:
            continue
        st = ALERT_STATE.get(d['state'])
        if st is None and (d.get('exit_nag') or {}).get('today'):
            st = 'EXIT'
        if st:
            hold = d.get('hold_through') or {}
            ev.append(base(sym, st, d['headline'], d['reasons'], d, dict(price=p['trade']['close'], qty=p['qty'], qtyAction=d.get('qty_action'), catastrophicStop=hold.get('catastrophic_stop'),
                                                                     expirySession=hold.get('expiry_session'))))
        clock = (p.get('event') or {})
        if clock.get('sessions_to') is not None and clock['sessions_to'] <= EVENT_WATCH_SESSIONS and clock.get('status') in ('UPCOMING', 'RESULTS_OUT_REACTION_PENDING'):
            pre = clock.get('pre_results') or {}
            opts = (pre.get('options') or {})
            line = (f"{sym}: results {nice(clock['results_date'])} (first reaction {nice(clock['reaction_session'])}, {clock['sessions_to']} session(s)). "
                    + (f"At a {pre.get('move_pct_used'):+.1f}% results move ({'its own 10th percentile' if pre.get('move_kind') == 'own_p10' else 'the 2-ADR planning floor, since few past results exist'}): "
                       f"full size {C.rs(opts['full']['loss_vs_today_rs'])}, half {C.rs(opts['half']['loss_vs_today_rs'])}, flat Rs 0."
                       if opts else '') + ' A stop does not cap a gap.')
            ev.append(base(sym, 'EVENT_AHEAD', line, [dict(text=line)], d, dict(resultsDate=clock['results_date'], reactionSession=clock['reaction_session'], sessionsTo=clock['sessions_to'])))
    for x in exited:
        if x['reenter_signal']:
            ev.append(base(x['symbol'], 'RE_ENTER', x['text'], [dict(text=x['text'])], dict(action='RE_ENTER'), dict(stoppedOutOn=x['stopped_out_on'])))
    return ev


def alert_message(e: dict):
    """(title, lines) in plain words for one POSITION event, for notify.py to send as is: the headline first, then the strongest two reasons."""
    title = {'EXIT': 'Exit', 'TRIM': 'Trim half', 'HARD_STOP': 'Hard stop', 'TAKE_PROFIT': 'Take profit', 'RE_ENTER': 'Re-enter', 'EVENT_AHEAD': 'Results ahead'}.get(e.get('state'), e.get('state', '')) + f" {e.get('symbol')}"
    lines = [e.get('reason') or '']
    rs = [r for r in (e.get('reasons') or []) if r and r != e.get('reason')]
    lines += rs[:2]
    return title, lines


def merge_events(path: str, events: list, session: str, drop_lens: str = 'position') -> dict:
    """Idempotent write of `events` into an alerts-shaped file: this session's earlier POSITION rows are replaced, every other event is kept."""
    doc = C.load_json(path, None) or {}
    old = [e for e in (doc.get('events') or []) if not (e.get('lens') == drop_lens and e.get('session') == session)]
    keys = {(e['session'], e['group'], e['state']) for e in old}
    for e in events:
        k = (e['session'], e['group'], e['state'])
        if k not in keys:
            old.append(e); keys.add(k)
    old.sort(key=lambda e: (e['session'], e['lens'], e['group'], e['state']))
    out = dict(updated=C.now_iso(), latestSession=max(session, doc.get('latestSession') or session), events=old)
    C.write_json(path, out, indent=1)
    return out


# ================================================================= run
def _latest_session() -> Optional[str]:
    import bhav_store as BS
    ss = BS.sessions()
    return ss[-1][0] if ss else None


def run(asof: Optional[str] = None, known_until: Optional[str] = None, positions_path: Optional[str] = None, trades_path: Optional[str] = None, dhan: str = 'auto',
        dhan_adapter=None, ctx=None, out_path: Optional[str] = None, alerts_path: Optional[str] = None, state_path: Optional[str] = None,
        risk_state_path: Optional[str] = None, risk_config: Optional[str] = None, merge_into_alerts: bool = False, write: bool = True,
        feeds_dir: Optional[str] = None, data_dir: Optional[str] = None, regime_frames=None) -> dict:
    out_path = out_path or C.OUT_COPILOT
    alerts_path = alerts_path or C.OUT_POS_ALERTS
    state_path = state_path or C.COPILOT_STATE
    risk_state_path = risk_state_path or C.RISK_STATE
    feeds_dir = feeds_dir or C.FEEDS_DIR
    data_dir = data_dir or C.DATA_DIR
    cfg = C.load_risk_config(risk_config)
    gate = setup_gate()
    positions, pstatus = P.load_positions_with_status(positions_path, dhan, dhan_adapter)
    trades, twarn = P.load_trades(trades_path)
    doc = dict(schema=1, generated=C.now_iso(), asof=asof, status=STATUS, sources=pstatus, tradesWarnings=twarn, positions=[], exitedWatch=[], alerts=[])
    try:
        need = bool(positions or trades)
        if ctx is None and need:
            import w4c_common as W
            ctx = W.load_ctx(asof)
        if ctx is not None:
            asof = asof or ctx.session
        else:
            asof = asof or _latest_session()
    except RuntimeError as e:
        doc.update(status='ERROR', error=str(e), message='Could not load the bhavcopy sessions for the as-of date; nothing was assessed.')
        if write:
            C.write_json(out_path, doc)
        return doc
    if not asof:
        doc.update(status='ERROR', error='no bhavcopy sessions found')
        if write:
            C.write_json(out_path, doc)
        return doc
    live = known_until is None and not doc['asof']          # asof not given: the feed's own knowledge date is the live view
    doc['asof'] = asof
    meta = C.load_json(os.path.join(feeds_dir, 'announcements.meta.json'), {}) or {}
    if known_until == 'feed' or live:
        known_until = max(asof, min(meta.get('asof') or asof, dt.date.today().isoformat()))
    known_until = known_until or asof
    doc['knownUntil'] = known_until

    # regime
    import regime as RGM
    regime, reg_by_date = dict(state='UNKNOWN', reason='not computed'), {}
    try:
        frames = regime_frames if regime_frames is not None else RGM.load_frames(asof, refresh=False)
        regime = RGM.compute_regime(frames, asof)
        if positions and ctx is not None:
            since = ctx.dates[max(0, len(ctx.dates) - 80)]
            reg_by_date = {r['date']: r['state'] for r in RGM.regime_series(frames, since=since, upto=asof)}
    except Exception as e:   # noqa: BLE001  the regime is context: its absence must not stop the run (decisions then see UNKNOWN)
        regime = dict(state='UNKNOWN', reason=f'{type(e).__name__}: {e}')
    doc['market'] = dict(regime=dict(regime))
    doc['market']['regime'].pop('rule', None)

    radar = C.load_json(os.path.join(data_dir, 'cluster_radar.json'), None)
    prev_state = (C.load_json(state_path, {}) or {})
    nag_state = prev_state.get('nag')
    cons = []
    if positions:
        import footprint_build as FB
        syms = {p.symbol for p in positions} | {t.symbol for t in trades}
        by_sym = defaultdict(list)
        for t in trades:
            by_sym[t.symbol].append(t)
        if ctx.session != asof:
            doc.update(status='ERROR', error=f'newest loaded session {ctx.session} != as-of {asof}')
            if write:
                C.write_json(out_path, doc)
            return doc
        env = Env(ctx=ctx, i=ctx.i, dates=ctx.dates, asof=asof, known=set(ctx.dates), known_until=known_until, regime=regime, regime_by_date=reg_by_date, radar=radar,
                  events=load_event_data(syms, feeds_dir, known_until), fp_dir=os.path.join(data_dir, 'footprint'), FB=FB, cfg=cfg, trades_by_sym=by_sym, trades=trades,
                  cooldown_syms=G.cooldown_symbols(trades, asof, cfg, set(ctx.dates)), setup_can_act=gate)
        for p in positions:
            doc['positions'].append(analyze(p, env))
        doc['exitedWatch'] = exited_watch(env, {p.symbol for p in positions})
    elif trades and ctx is not None:
        import footprint_build as FB
        by_sym = defaultdict(list)
        env = Env(ctx=ctx, i=ctx.i, dates=ctx.dates, asof=asof, known=set(ctx.dates), regime=regime, trades=trades, FB=FB)
        doc['exitedWatch'] = exited_watch(env, set())
    known = set(ctx.dates) if ctx is not None else None

    # limits + guardrails
    lim = RL.run(asof, positions=positions, trades=trades, ctx=ctx, cfg=cfg, state_path=risk_state_path, write=write, dhan='off')
    decisions = {p['symbol']: dict(p['decision'], reentry_signal=False) for p in doc['positions'] if p.get('decision')}
    for x in doc['exitedWatch']:
        # RB_LANES gate: a reclaim lifts the re-entry cooldown only when the registry permits the re-entry (fail closed)
        decisions[x['symbol']] = dict(state=x['state'], reentry_signal=bool(x['reenter_signal'] and gate.get('LEADER_PULLBACK', False)), headline=x['text'])
    held = [p for p in positions]
    gdoc, new_nag = G.evaluate(held, trades, decisions, asof, cfg, nag_state, known, lim)
    doc['limits'] = lim
    doc['guardrails'] = gdoc
    doc['alerts'] = make_alerts(asof, doc['positions'], doc['exitedWatch'], prev_state.get('symbols') or {})
    by = defaultdict(int)
    for p in doc['positions']:
        by[(p.get('decision') or {}).get('state') or p.get('status')] += 1
    n = len(doc['positions'])
    doc['summary'] = dict(n=n, byState=dict(by), exitToday=[a['symbol'] for a in gdoc['exit_nags']], alerts=len(doc['alerts']),
                          openValueRs=round(sum(p['trade']['value_rs'] for p in doc['positions'] if p.get('trade')), 2),
                          openPnlRs=round(sum(p['trade']['pnl_rs'] for p in doc['positions'] if p.get('trade')), 2),
                          limitsState=lim.get('state'), locked=lim.get('state') == 'LOCKED',
                          message=('No open positions on file. Add them to design/data/positions/positions.json (see positions.example.json), import a Zerodha holdings CSV '
                                   '(python web/tools/positions.py --import-zerodha <csv>), or put Dhan credentials in .env.') if n == 0 else None)
    if n == 0:
        doc['status'] = 'NO_POSITIONS'
    state_doc = None
    if write:
        if prev_state.get('asof') and prev_state['asof'] > asof:
            doc['stateNote'] = f"replay of {asof}: copilot_state.json for {prev_state['asof']} was left untouched"
        else:
            sy = dict(prev_state.get('symbols') or {})
            for p in doc['positions']:
                st = (p.get('decision') or {}).get('state')
                if st is None:
                    continue
                old = sy.get(p['symbol']) or {}
                sy[p['symbol']] = dict(state=st, session=asof, prevState=old.get('prevState') if old.get('session') == asof else old.get('state'))
            state_doc = dict(updated=C.now_iso(), asof=asof, symbols=sy, nag=new_nag)
        C.write_json(out_path, doc)
        merge_events(alerts_path, doc['alerts'], asof)
        if merge_into_alerts:
            merge_events(C.ALERTS_JSON, doc['alerts'], asof)
        if state_doc is not None:
            C.write_json(state_path, state_doc)
    return doc


def setup_gate() -> dict:
    """{setup: bool} from the registry: True only when the setup's gate id is PROVEN with machine checks (RB_LANES 2.9). Read per run."""
    return {setup: bool(RG.can_act(fid)) for setup, fid in SETUP_GATE_FEATURE.items()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='W6.1 Position Copilot')
    ap.add_argument('--asof', help='YYYY-MM-DD session (default: the newest bhavcopy session)')
    ap.add_argument('--known-until', help="YYYY-MM-DD, or 'feed': how late a news item may be dated and still be known (default: the as-of date when --asof is given)")
    ap.add_argument('--positions', help='positions.json path (default design/data/positions/positions.json)')
    ap.add_argument('--trades', help='trades.jsonl path')
    ap.add_argument('--dhan', choices=('auto', 'off'), default='auto')
    ap.add_argument('--env-file', help='.env path for the Dhan credentials (default koreanguy/.env)')
    ap.add_argument('--out', help='positions_copilot.json path')
    ap.add_argument('--alerts-out', help='position_alerts.json path')
    ap.add_argument('--state', help='copilot_state.json path')
    ap.add_argument('--risk-state', help='risk_state.json path')
    ap.add_argument('--risk-config', help='config/risk.json path')
    ap.add_argument('--merge-into-alerts', action='store_true', help='also merge the POSITION events into web/public/data/alerts.json')
    ap.add_argument('--no-write', action='store_true')
    ap.add_argument('--print', dest='show', metavar='SYMBOL', help='print one position document')
    a = ap.parse_args(argv)
    adapter = P.DhanAdapter(env_path=a.env_file) if a.env_file else None
    doc = run(a.asof, a.known_until, a.positions, a.trades, a.dhan, adapter, out_path=a.out, alerts_path=a.alerts_out, state_path=a.state, risk_state_path=a.risk_state,
              risk_config=a.risk_config, merge_into_alerts=a.merge_into_alerts, write=not a.no_write)
    import json
    if a.show:
        for p in doc['positions']:
            if p['symbol'] == a.show.upper():
                print(json.dumps(p, indent=1, default=str)); return 0
        print(f'{a.show} not in positions', file=sys.stderr); return 1
    print(json.dumps(dict(status=doc.get('status'), asof=doc.get('asof'), sources={k: (v.get('status') if isinstance(v, dict) else v) for k, v in (doc.get('sources') or {}).items() if k in ('manual', 'dhan')},
                          summary=doc.get('summary'), limits=(doc.get('limits') or {}).get('state')), indent=1, default=str))
    return 0 if doc.get('status') != 'ERROR' else 1


if __name__ == '__main__':
    sys.exit(main())
