"""Catalyst layer + Stocks-in-Play (SIP) evening list (W4c; EDGE_ENGINE_DESIGN sections 3.4 and 5).

  web/public/data/in_play.json   tomorrow's names with a reason to move, ranked by the in-play score, with a plain-language reason for each,
                                 plus an "events ahead" list (results board meetings in the next 1 to 3 sessions: a flag, NOT in play)

Catalysts read (as of the evening of the as-of session E; the next session is E+1; nothing filed after E+1's open is read):
  RESULTS_AFTER      results filed after the close of E, or on a non-trading day before E+1 (design/data/feeds/ep_earnings_merged.jsonl, timing After /
                     Holiday). Results filed DURING E (timing During / Pre) are in today's candle already: weight x DURING_FACTOR.
  INSTITUTION_BUY    net bulk / block BUY of E by MF / INSURANCE / FPI (deals.jsonl client_class; round-trip rows ignored)
  ORDER_WIN          NSE announcement categories: order won, capacity addition, production start (announcements.jsonl), filed after E's open
  PROMOTER_BUY       promoter open-market purchases (insider.jsonl, PIT filings of the last 2 sessions, >= Rs 25 lakh), INSIDER_BUY for other insiders at a
                     lower weight, PLEDGE_RELEASE for a promoter pledge release
  FNO_LONG_BUILDUP   futures OI up with the price up, OI change a spike against the stock's own history (fo_oi.jsonl)
  CLUSTER_ACCUM      member of a Cluster Radar EMERGING group (web/public/data/cluster_radar.json) that had its own ACCUMULATION (or HEAVY_DELIVERY_UP) day on E
  NEW_52W_HIGH       a new 52-week high on E on an ACCUMULATION (or HEAVY_DELIVERY_UP) day
Not built (no feed yet): index inclusion announcements, ASM / GSM exit and band widening, theme SILENT_SURGE proper (Cluster Radar EMERGING is the stand-in).

IN-PLAY SCORE = (sum of the catalyst weights) x footprint multiplier x liquidity ok x regime multiplier.
  Footprint class of E (footprint.py): ACCUMULATION / HEAVY_DELIVERY_UP / ABSORPTION x1.5, QUIET x1, CHURN x0.5, DISTRIBUTION x0 (a class that could not be computed is scored x1 and
  said so). Liquidity: only names whose 20d median turnover >= Rs 1 Cr are listed (factor 1; the rest are counted in meta.excluded). Regime: the state of E
  (web/public/data/setups.json snipes.regime, else regime.compute_regime): STRIKE x1, RECOVERY / NORMAL x0.75, FLUSH x0.5 (never 0: the list is never emptied).
  Circuit-locked names (snipes.circuit_lock, non-F&O) are marked UNBUYABLE and get a day-2 plan instead of an entry.
ALL weights and multipliers below are PROVISIONAL and untested; this list never produces ACT (registry: every catalyst is UNTESTED, display only).

Run (from SatMaps):  <python> web/tools/in_play.py [--upto YYYY-MM-DD] [--no-write]
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import math
import os
import re
import sys
import time
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import w4c_common as W  # noqa: E402
import footprint as FP_  # noqa: E402
from auction import AUCTION_NOTE  # noqa: E402  RB_AUCTION_FIX
import footprint_build as FB  # noqa: E402
import registry as RG  # noqa: E402
import snipes as SN  # noqa: E402
from w4c_common import r  # noqa: E402
if W.ROOT not in sys.path: sys.path.insert(0, W.ROOT)
from tools.feeds import feed_registry as FR, feedlib as FL  # noqa: E402

OUT = os.path.join(W.DATA_DIR, 'in_play.json')
RADAR_PATH = os.path.join(W.DATA_DIR, 'cluster_radar.json')
SETUPS_PATH = os.path.join(W.DATA_DIR, 'setups.json')
RS_PATH = os.path.join(W.DATA_DIR, 'rs_quality.json')
F_ANN = os.path.join(W.FEEDS_DIR, 'announcements.jsonl')
F_DEALS = os.path.join(W.FEEDS_DIR, 'deals.jsonl')
F_INSIDER = os.path.join(W.FEEDS_DIR, 'insider.jsonl')
F_FO = os.path.join(W.FEEDS_DIR, 'fo_oi.jsonl')
F_RESULTS = FB.EARNINGS

# ---------------------------------------------------------------- PROVISIONAL constants - untested
WEIGHTS = {                          # section 5 table; the keys not in the table are marked
    'RESULTS_AFTER': 3.0,            # table: Results (After, today) 3
    'INSTITUTION_BUY': 3.0,          # table: bulk/block buy by MF/insurer/FPI 3
    'ORDER_WIN': 2.0,                # table: order win / material announcement 2
    'PROMOTER_BUY': 2.0,             # table: promoter open-market buy / pledge release 2
    'PLEDGE_RELEASE': 2.0,           # table (same row as PROMOTER_BUY)
    'CLUSTER_ACCUM': 2.0,            # table: theme SILENT_SURGE member with own ACCUM day 2 (Cluster Radar EMERGING stands in)
    'NEW_52W_HIGH': 2.0,             # table: 52-week high on an ACCUM day 2
    'FNO_LONG_BUILDUP': 1.0,         # table: F&O OI spike with long build-up 1
    'INSIDER_BUY': 1.0,              # NOT in the table: non-promoter insider open-market buy, half a promoter buy
}
FEATURE = {                          # registry ids (every one UNTESTED)
    'RESULTS_AFTER': 'catalyst_results_after', 'INSTITUTION_BUY': 'catalyst_institution_buy', 'ORDER_WIN': 'catalyst_order_win',
    'PROMOTER_BUY': 'catalyst_insider_buy', 'PLEDGE_RELEASE': 'catalyst_insider_buy', 'INSIDER_BUY': 'catalyst_insider_buy',
    'FNO_LONG_BUILDUP': 'catalyst_fno_long_buildup', 'CLUSTER_ACCUM': 'catalyst_cluster_accum', 'NEW_52W_HIGH': 'catalyst_52wh_accum',
}
DURING_FACTOR = 0.5                  # NOT in the table: news that broke during E's session is already partly in E's candle
INSTITUTION_CLASSES = ('MF', 'INSURANCE', 'FPI')
INSIDER_LOOKBACK_SESSIONS = 2        # PIT filings of the last 2 sessions (the filing lag is up to 2 days)
INSIDER_MIN_LACS = 25.0              # materiality floor for open-market purchases, Rs lakh
FO_OI_Z, FO_OI_MIN_PRIOR = 1.5, 20   # OI change % z-score against the stock's own earlier sessions in the file
FP_MULT = {'ACCUMULATION': 1.5, 'HEAVY_DELIVERY_UP': 1.5, 'ABSORPTION': 1.5, 'QUIET': 1.0, 'CHURN': 0.5, 'DISTRIBUTION': 0.0}      # section 5
REGIME_MULT = {'STRIKE': 1.0, 'RECOVERY': 0.75, 'NORMAL': 0.75, 'FLUSH': 0.5}                               # NOT in the table (mirrors the LP size ladder, floored at 0.5)
EVENT_AHEAD_SESSIONS = 3
MATERIAL_CATEGORIES = {'Bagging/Receiving of orders/contracts': 'an order / contract win',
                       'Capacity addition': 'a capacity addition', 'Commencement of commercial production/operations': 'the start of commercial production'}
FP_TEXT = {'ACCUMULATION': 'big buyers added on the day (accumulation)', 'HEAVY_DELIVERY_UP': 'heavy delivery on an up day, close below the day VWAP (accumulation, late lift missing)',
           'ABSORPTION': 'heavy volume was absorbed without a drop (absorption)',
           'QUIET': 'nothing unusual in the day\'s tape', 'CHURN': 'busy trading with no side winning (churn)',
           'DISTRIBUTION': 'big sellers were active on the day (distribution)'}
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


# ---------------------------------------------------------------- calendar
class Cal:
    """E = as-of session, nxt = the next sessions (1..EVENT_AHEAD_SESSIONS). Cutoff strings are naive IST timestamps (feeds are naive IST)."""
    def __init__(self, E, dates):
        self.E, self.prev = E, (dates[-2] if len(dates) > 1 and dates[-1] == E else None)
        self.nxt, self.notes = {}, []
        for k in range(1, EVENT_AHEAD_SESSIONS + 1):
            d, note = SN.session_after(E, k, dates)
            self.nxt[k] = d
            if note: self.notes.append(note)
        self.open_E = f'{E}T09:15:00'; self.close_E = f'{E}T15:30:00'; self.cutoff = f'{self.nxt[1]}T09:15:00'

    def insider_dates(self):
        ds = [d for d in (self.prev, self.E) if d]
        return set(ds[-INSIDER_LOOKBACK_SESSIONS:])


def _fmt_day(d):
    try:
        return dt.date.fromisoformat(d[:10]).strftime('%d %b').lstrip('0')
    except (ValueError, TypeError):
        return str(d)


def _fmt_quarter(q, period_end):
    m = re.match(r'^Q([1-4])(\d{4})$', q or '')
    if m: return f'Q{m.group(1)} FY{m.group(2)[2:]}'
    return f'the quarter ended {_fmt_day(period_end)}' if period_end else 'the latest quarter'


def _cr(x):
    return f'Rs {x:,.1f} Cr' if x < 1000 else f'Rs {x:,.0f} Cr'


def _cat(kind, text, timing=None, when=None, factor=1.0, **detail):
    w = WEIGHTS[kind] * factor
    return dict(type=kind, weight=r(w, 2), baseWeight=WEIGHTS[kind], timing=timing, when=when, text=text, feature=FEATURE[kind],
                evidence=RG.status(FEATURE[kind]), **{k: v for k, v in detail.items() if v is not None})


# ---------------------------------------------------------------- catalysts: results, board meetings, announcements
def results_catalysts(rows, cal: Cal) -> dict:
    """{symbol: catalyst}. One per symbol: the highest weight, then the latest filing."""
    best = {}
    for x in rows:
        s, fd, tm = x.get('symbol'), x.get('filing_day'), x.get('timing')
        if not s or not fd or x.get('isUpcoming'): continue
        if fd == cal.E and tm == 'After':
            factor, when = 1.0, 'after the close'
        elif cal.E < fd < cal.nxt[1] and tm in ('After', 'Holiday'):
            factor, when = 1.0, 'on a non-trading day'
        elif fd == cal.E and tm in ('During', 'Pre'):
            factor, when = DURING_FACTOR, 'during the session' if tm == 'During' else 'before the open'
        else:
            continue
        filed = x.get('nse_filed_at') or (dt.datetime.fromtimestamp(x['event_ts'] / 1000.0, tz=IST).strftime('%Y-%m-%dT%H:%M:%S') if x.get('event_ts') else None)
        q = _fmt_quarter(x.get('quarter_label'), x.get('period_end'))
        bits = []
        if x.get('revenue_yoy') is not None: bits.append(f"revenue {x['revenue_yoy']:+g}% yoy")
        if x.get('eps_yoy') is not None: bits.append(f"EPS {x['eps_yoy']:+g}% yoy")
        qual = x.get('quality')
        text = (f"{q} results filed {when} on {_fmt_day(fd)}" + (f" ({filed[11:16]})" if filed else '') + '. '
                + ((', '.join(bits) + '; ') if bits else '') + (f"quality label {qual}." if qual else 'quality label not available (earningspulse export pending).'))
        c = _cat('RESULTS_AFTER', text, timing=tm, when=when, factor=factor, filedAt=filed, quarter=x.get('quarter_label'), quality=qual,
                 revenueYoy=x.get('revenue_yoy'), epsYoy=x.get('eps_yoy'))
        k = (c['weight'], fd, filed or '')
        if s not in best or k > best[s][0]: best[s] = (k, c)
    return {s: v[1] for s, v in best.items()}


def board_meetings(rows, cal: Cal) -> dict:
    """{symbol: dict(meetingDate, sessionsAhead, purpose, intimated)} for results board meetings within the next EVENT_AHEAD_SESSIONS sessions.
    The latest intimation per symbol wins (a postponed meeting moves out of the window), and nothing filed after E+1's open is read."""
    latest = {}
    for x in rows:
        if x.get('kind') != 'BOARD_MEETING' or not x.get('is_results') or not x.get('meeting_date'): continue
        ts = x.get('ts') or ''
        if ts >= cal.cutoff: continue
        s = x['symbol']
        if s not in latest or ts > latest[s]['ts']: latest[s] = x
    ahead = {v: k for k, v in cal.nxt.items()}
    out = {}
    for s, x in latest.items():
        k = ahead.get(x['meeting_date'])
        if k: out[s] = dict(meetingDate=x['meeting_date'], sessionsAhead=k, purpose=x.get('purpose') or 'Financial Results', intimated=(x.get('ts') or '')[:10])
    return out


def announcement_catalysts(rows, cal: Cal) -> dict:
    """{symbol: catalyst} for order wins / capacity additions / production starts filed from E's open to E+1's open."""
    best = {}
    for x in rows:
        if x.get('kind') != 'ANNOUNCEMENT' or x.get('category') not in MATERIAL_CATEGORIES: continue
        ts = x.get('ts') or ''
        if not (cal.open_E <= ts < cal.cutoff): continue
        after = ts >= cal.close_E
        factor, when = ((1.0, 'after the close') if ts[:10] == cal.E else (1.0, 'on a non-trading day')) if after else (DURING_FACTOR, 'during the session')
        what = MATERIAL_CATEGORIES[x['category']]
        text = f"Announced {what} {when} on {_fmt_day(ts)} ({ts[11:16]})" + ('' if after else "; today's move may already reflect it") + '.'
        when = when if after else 'during the session'
        c = _cat('ORDER_WIN', text, timing='After' if after else 'During', when=when, factor=factor, filedAt=ts, category=x['category'], attachment=x.get('attachment'))
        s = x['symbol']
        if s not in best or (c['weight'], ts) > (best[s]['weight'], best[s]['filedAt']): best[s] = c
    return best


# ---------------------------------------------------------------- catalysts: deals, insiders, F&O
def deal_catalysts(rows, cal: Cal, turn_lacs=None) -> dict:
    """{symbol: catalyst} where MF / INSURANCE / FPI bought more than they sold in E's bulk and block deals. `turn_lacs` {sym: E's traded value, Rs lakh}."""
    agg = collections.defaultdict(lambda: dict(buy=collections.defaultdict(float), sell=collections.defaultdict(float), clients=collections.defaultdict(float)))
    for x in rows:
        if x.get('date') != cal.E or x.get('client_class') not in INSTITUTION_CLASSES or x.get('round_trip'): continue
        v = x.get('value_cr')
        if v is None: continue
        a = agg[x['symbol']]
        if x.get('side') == 'BUY': a['buy'][x['client_class']] += v; a['clients'][x['client']] += v
        elif x.get('side') == 'SELL': a['sell'][x['client_class']] += v
    out = {}
    names = {'MF': 'mutual funds', 'INSURANCE': 'insurers', 'FPI': 'foreign investors'}
    for s, a in agg.items():
        buy, sell = sum(a['buy'].values()), sum(a['sell'].values())
        if buy - sell <= 0: continue
        who = ' and '.join(names[k] for k, v in sorted(a['buy'].items(), key=lambda kv: -kv[1]))
        top = [c for c, _ in sorted(a['clients'].items(), key=lambda kv: -kv[1])[:2]]
        share = None
        if turn_lacs and turn_lacs.get(s): share = (buy - sell) * 100.0 / turn_lacs[s]
        text = (f"{who.capitalize()} were net buyers of {_cr(buy - sell)} in the bulk / block deals on {_fmt_day(cal.E)} ({', '.join(top)})"
                + (f", {share * 100:.0f}% of the day's traded value." if share is not None else '.'))
        out[s] = _cat('INSTITUTION_BUY', text, timing='After', when='after the close', netCr=r(buy - sell, 2), buyCr=r(buy, 2), sellCr=r(sell, 2),
                      shareOfTurnover=r(share, 3), classes=sorted(a['buy']), clients=top)
    return out


def insider_catalysts(rows, cal: Cal) -> tuple:
    """({symbol: [catalysts]}, belowFloor). Promoter open-market purchases (PROMOTER_BUY), other insiders (INSIDER_BUY, lower weight) and promoter
    pledge releases, from PIT filings dated within the last INSIDER_LOOKBACK_SESSIONS sessions. Revised filings that repeat a row are dropped."""
    days = cal.insider_dates()
    seen, buy = set(), collections.defaultdict(lambda: dict(prom=0.0, other=0.0, who=set(), filed=set()))
    pledge = collections.defaultdict(lambda: dict(qty=0.0, filed=set()))
    for x in rows:
        if x.get('filed_date') not in days: continue
        key = (x.get('symbol'), x.get('person_name'), x.get('trade_from'), x.get('trade_to'), x.get('quantity'), x.get('value'), x.get('acq_disp'), x.get('mode'))
        if key in seen: continue
        seen.add(key)
        s = x['symbol']
        if x.get('acq_disp') == 'ACQ' and x.get('mode') == 'Market Purchase' and x.get('value'):
            b = buy[s]; b['prom' if x.get('is_promoter') else 'other'] += x['value']; b['filed'].add(x['filed_date'])
            if x.get('is_promoter'): b['who'].add(x.get('person_name') or 'promoter')
        elif x.get('is_promoter') and (x.get('acq_disp') == 'REVOKE' or
                (x.get('acq_disp') == 'PLEDGE' and re.search(r'releas|revok|revoc', x.get('mode') or '', re.I))):
            p = pledge[s]; p['qty'] += x.get('quantity') or 0; p['filed'].add(x['filed_date'])
    out, below = collections.defaultdict(list), 0
    for s, b in buy.items():
        for kind, v, label in (('PROMOTER_BUY', b['prom'], 'Promoters / promoter group'), ('INSIDER_BUY', b['other'], 'Directors / designated insiders')):
            if v <= 0: continue
            lacs = v / 1e5
            if lacs < INSIDER_MIN_LACS: below += 1; continue
            out[s].append(_cat(kind, f"{label} bought {_cr(v / 1e7)} of shares in the open market (disclosed {', '.join(_fmt_day(d) for d in sorted(b['filed']))}).",
                               valueLacs=r(lacs, 1), filed=sorted(b['filed'])))
    for s, p in pledge.items():
        out[s].append(_cat('PLEDGE_RELEASE', f"Promoters released a pledge on {p['qty']:,.0f} shares (disclosed {', '.join(_fmt_day(d) for d in sorted(p['filed']))}).",
                           quantity=p['qty'], filed=sorted(p['filed'])))
    return dict(out), below


def fno_catalysts(rows, cal: Cal, ret_by_sym: dict) -> dict:
    """{symbol: catalyst}: E's futures OI change is a spike (z >= FO_OI_Z against the stock's own earlier sessions in the file) while the stock rose."""
    by = collections.defaultdict(list)
    for x in rows:
        if x.get('oi_chg_pct') is not None: by[x['symbol']].append((x['date'], x['oi_chg_pct'], x))
    out = {}
    for s, xs in by.items():
        today = [t for t in xs if t[0] == cal.E]
        if not today: continue
        prior = [v for d, v, _ in xs if d < cal.E]
        ret = ret_by_sym.get(s)
        if len(prior) < FO_OI_MIN_PRIOR or ret is None or ret <= 0 or today[0][1] <= 0: continue
        m = sum(prior) / len(prior); sd = math.sqrt(sum((v - m) ** 2 for v in prior) / len(prior))
        if sd <= 1e-9: continue
        z = (today[0][1] - m) / sd
        if z < FO_OI_Z: continue
        x = today[0][2]
        out[s] = _cat('FNO_LONG_BUILDUP', f"Futures open interest rose {today[0][1]:.1f}% (z {z:.1f} against its own last {len(prior)} sessions) while the stock gained {ret:.1f}%: a long build-up.",
                      timing='After', when='after the close', oiChgPct=r(today[0][1], 1), oiZ=r(z, 1), retPct=r(ret, 2), basisPct=r(x.get('basis_pct'), 2))
    return out


# ---------------------------------------------------------------- catalysts: cluster radar, 52-week high
def cluster_catalysts(radar_doc, cal: Cal, accum_syms: set) -> tuple:
    """({symbol: catalyst}, note). Members of EMERGING groups (every lens) that were ACCUMULATION or HEAVY_DELIVERY_UP on E. note says why nothing was read, else None."""
    if not isinstance(radar_doc, dict): return {}, 'cluster_radar.json missing or unreadable'
    ses = (radar_doc.get('meta') or {}).get('session')
    if ses != cal.E: return {}, f'cluster_radar.json is for {ses}, not {cal.E}: cluster catalyst skipped'
    groups = collections.defaultdict(list)
    for lens, L in (radar_doc.get('lenses') or {}).items():
        for g in L.get('groups', []):
            if g.get('state') != 'EMERGING': continue
            for s in g.get('members') or []:
                if s in accum_syms: groups[s].append(dict(name=g.get('name'), lens=lens, rank=g.get('rank'), accBreadth=((g.get('metrics') or {}).get('accBreadth') or {}).get('pct')))
    out = {}
    for s, gs in groups.items():
        names = '; '.join(f"{g['name']} ({g['lens']})" for g in gs[:3])
        out[s] = _cat('CLUSTER_ACCUM', f"Member of a group that is just emerging in Cluster Radar ({names}) and had its own accumulation day on {_fmt_day(cal.E)}.",
                      timing='After', when='after the close', groups=gs[:3])
    return out, None


def high52_catalysts(ctx, accum_syms: set) -> dict:
    """{symbol: catalyst}: a new 52-week high on E (footprint_build.pivots over the corporate-action chain) on an ACCUMULATION or HEAVY_DELIVERY_UP day."""
    out = {}
    i = ctx.i
    for s in accum_syms:
        sd = ctx.S[s]
        A, _ = sd.chain()
        hi, _lo = FB.pivots(sd, A, i)
        if hi == i:
            if sd.fp(i)['class'] == 'HEAVY_DELIVERY_UP':
                what = "a heavy-delivery up day (big delivery, close in the top of the range but below the day's VWAP)"
            else:
                what = "an accumulation day (big buyers, close above the day's VWAP)"
            out[s] = _cat('NEW_52W_HIGH', f"Printed a new 52-week high on {_fmt_day(ctx.session)} on {what}.", timing='After', when='after the close')
    return out


# ---------------------------------------------------------------- scoring
def footprint_multiplier(cls):
    """(multiplier, assumed). A class that could not be computed is scored x1 and flagged assumed (never silently QUIET)."""
    if cls in FP_MULT: return FP_MULT[cls], False
    return 1.0, True


def score_row(catalysts: list, cls, regime_state):
    """(score, parts). score = sum(weights) x footprint multiplier x liquidity (1: only liquid names are listed) x regime multiplier."""
    w = sum(c['weight'] for c in catalysts)
    fm, assumed = footprint_multiplier(cls)
    rm = REGIME_MULT.get(regime_state)
    rm_assumed = rm is None
    rm = 1.0 if rm is None else rm
    return w * fm * rm, dict(catalystWeight=r(w, 2), footprintMult=fm, footprintAssumed=assumed, liquidity=1.0, regimeMult=rm, regimeAssumed=rm_assumed)


def verdict_for(cls, buyable):
    if buyable == 'NO': return 'UNBUYABLE'
    if cls == 'DISTRIBUTION': return 'AVOID'
    return 'IN PLAY'


def regime_for(session):
    """dict(state, daysSinceFlush, source) for the as-of session: from setups.json when it is for the session, else regime.compute_regime."""
    try:
        d = json.load(open(SETUPS_PATH, encoding='utf-8'))
        rg = (d.get('snipes') or {}).get('regime') or {}
        if d.get('session') == session and rg.get('state') in REGIME_MULT:
            return dict(state=rg['state'], daysSinceFlush=rg.get('daysSinceFlush'), source='setups.json snipes.regime')
    except (OSError, ValueError):
        pass
    try:
        import regime as RGM
        rg = RGM.compute_regime(RGM.load_frames(session, refresh=False), upto=session)
        return dict(state=rg.get('state'), daysSinceFlush=rg.get('daysSinceFlush'), source='regime.compute_regime')
    except Exception as e:  # noqa: BLE001
        return dict(state='UNKNOWN', daysSinceFlush=None, source=f'unavailable ({type(e).__name__})')


def _why_excluded(S, s, i):
    """One plain sentence on why a name with a catalyst is not listed."""
    sd = S.get(s)
    if sd is None: return 'not in the loaded equity universe (not EQ/BE in the bhavcopy, an ETF, or no bar in the loaded sessions)'
    if sd.bars[i] is None: return 'no bar on the as-of session'
    ok, fund, mt = sd.liq(i)
    if fund: return 'fund-like (median daily range under 0.4%)'
    if mt is None: return 'too few prints in the last 20 sessions to measure liquidity (a new listing or a thin stock)'
    return f'20d median turnover Rs {mt / 100.0:.2f} Cr is under the Rs 1 Cr floor'


def _load_json(path):
    try:
        return json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        return None


# ---------------------------------------------------------------- build
FEED_KEYS = {'results_nse': 'results', 'announcements': 'ann', 'deals': 'deals', 'insider': 'insider', 'fo_oi': 'fo'}


def _announcement_file_span(meta):
    """(oldest announcement date, oldest board-meeting date) actually present in the feed file.
    The file merges announcements (retained 90 days) with board-meeting intimations (retained 400 days), so its
    first row per kind is the oldest retained date. None when the file is absent/unreadable."""
    rel = meta.get('data_file')
    path = Path(W.ROOT) / rel if rel else None
    if path is None or not path.exists():
        return None, None
    oldest = {'ANNOUNCEMENT': None, 'BOARD_MEETING': None}
    try:
        with open(path, encoding='utf-8') as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                kind = r.get('kind')
                if kind not in oldest or oldest[kind] is not None:
                    continue
                d = FL.parse_date((r.get('date') if kind == 'ANNOUNCEMENT' else r.get('meeting_date')) or '')
                if d is not None:
                    oldest[kind] = d
                if all(oldest.values()):
                    break
    except OSError:
        return None, None
    return oldest['ANNOUNCEMENT'], oldest['BOARD_MEETING']


def feed_health(session, registry=None):
    """Status, calendar-day freshness and coverage through E, before retained rows can score.

    asof dates sparse filings, while until dates the fetch window. Prefer the latter for coverage.
    A supplied registry is a complete test input (optional since/until fields), with no disk fallback.
    """
    reg = FR.load(Path(W.FEEDS_DIR)) if registry is None else registry
    day = dt.date.fromisoformat(session)
    problems = {p['feed']: p for p in FR.evaluate(reg, day, list(FEED_KEYS))}
    sources, unavailable = {}, []
    for name in FEED_KEYS:
        entry = (reg.get('feeds') or {}).get(name) or {}
        meta = (_load_json(os.path.join(W.FEEDS_DIR, FR.FEED_SPECS[name]['meta_file'])) or {}) if registry is None else entry
        problem = problems.get(name)
        asof = FL.parse_date(entry.get('asof'))
        coverage = FL.parse_date(meta.get('until') or meta.get('announcements_asof') or entry.get('asof'))
        since = FL.parse_date(meta.get('since'))
        if name == 'announcements' and since and since > day:
            # `since` is the last fetch window, not the file's coverage. Keep a replay before that window alive when
            # BOTH retained parts (announcements and board-meeting intimations) reach back to it; feed_health must not
            # drop the results calendar merely because the fetch window has rolled forward.
            oldest_ann, oldest_bm = _announcement_file_span(meta)
            if oldest_ann and oldest_bm:
                retained_from = max(oldest_ann, oldest_bm)
                if retained_from < since:
                    since = retained_from
        if problem is None:
            if meta.get('status', entry.get('status')) not in FL.GOOD:
                problem = dict(feed=name, problem=meta.get('status') or 'UNKNOWN', detail='latest feed metadata did not produce data')
            elif entry.get('row_count') == 0:
                problem = dict(feed=name, problem='NO_COVERAGE', detail='feed has no rows')
            elif coverage is None or coverage < day or (since and since > day):
                problem = dict(feed=name, problem='NO_COVERAGE', detail=f'feed does not cover the as-of session {session}')
        sources[name] = dict(asof=entry.get('asof'), status=entry.get('status'), coverageThrough=FL.iso(coverage),
                             stale=asof is None or (day - asof).days > entry.get('max_lag_days', FR.FEED_SPECS[name]['max_lag_days']),
                             available=problem is None)
        if problem:
            unavailable.append(problem)
    return sources, unavailable


def build(ctx, feeds=None, radar_doc=None, rs_doc=None, regime=None, fno=None, feed_registry=None) -> dict:
    """The in_play document. `feeds` = dict(results, ann, deals, insider, fo) of row lists (loaded from the feed files when None)."""
    S, i, E = ctx.S, ctx.i, ctx.session
    cal = Cal(E, ctx.dates)
    sources, unavailable = feed_health(E, feed_registry)
    if feeds is None:
        paths = dict(results=F_RESULTS, ann=F_ANN, deals=F_DEALS, insider=F_INSIDER, fo=F_FO)
        feeds = {key: list(W.read_jsonl(paths[key])) if sources[name]['available'] else [] for name, key in FEED_KEYS.items()}
    else:
        feeds = {key: feeds.get(key, []) if sources[name]['available'] else [] for name, key in FEED_KEYS.items()}
    radar_doc = _load_json(RADAR_PATH) if radar_doc is None else radar_doc
    rs_doc = _load_json(RS_PATH) if rs_doc is None else rs_doc
    regime = regime or regime_for(E)
    fno = SN.load_fno() if fno is None else fno
    liquid = set(ctx.liquid)
    fps = {s: S[s].fp(i) for s in ctx.liquid}
    turn = {s: S[s].bars[i].turn for s in ctx.liquid if S[s].bars[i].turn}
    ret = {s: fps[s]['ret'] for s in fps}
    accum = {s for s, f in fps.items() if f['class'] in ('ACCUMULATION', 'HEAVY_DELIVERY_UP')}

    cats = collections.defaultdict(list)
    n_by_type, excluded = collections.Counter(), collections.Counter()
    notes = list(cal.notes)
    if unavailable: notes.append('unavailable feeds: ' + ', '.join(p['feed'] for p in unavailable))

    excl_names = collections.defaultdict(set)

    def skip(s, c):
        excluded[c['type']] += 1; excl_names[s].add(c['type'])

    def add(kind_map):
        for s, c in kind_map.items():
            if s not in S or s not in liquid: skip(s, c); continue
            cats[s].append(c); n_by_type[c['type']] += 1

    add(results_catalysts(feeds['results'], cal))
    add(announcement_catalysts(feeds['ann'], cal))
    add(deal_catalysts(feeds['deals'], cal, turn))
    ins, below = insider_catalysts(feeds['insider'], cal)
    for s, lst in ins.items():
        for c in lst:
            if s not in S or s not in liquid: skip(s, c); continue
            cats[s].append(c); n_by_type[c['type']] += 1
    add(fno_catalysts(feeds['fo'], cal, ret))
    cl, cl_note = cluster_catalysts(radar_doc, cal, accum)
    if cl_note: notes.append(cl_note)
    add(cl)
    add(high52_catalysts(ctx, accum))

    ahead_all = board_meetings(feeds['ann'], cal)
    ahead = {s: v for s, v in ahead_all.items() if s in liquid}
    rs = (rs_doc or {}).get('stocks') if isinstance(rs_doc, dict) and (rs_doc.get('meta') or {}).get('session') == E else None
    if rs is None and rs_doc is not None: notes.append('rs_quality.json is not for the as-of session: RS state not attached')

    rows = []
    for s, lst in cats.items():
        f, sd, b = fps[s], S[s], S[s].bars[i]
        cls = f['class']
        score, parts = score_row(lst, cls, regime['state'])
        lock = None
        if all(v is not None for v in (b.h, b.l, b.c)):
            lock = SN.circuit_lock(b.h, b.l, b.c, b.prev if b.prev is not None else float('nan'))
        if lock and fno is None: buyable = 'UNKNOWN'
        elif lock and s.upper() not in fno: buyable = 'NO'
        else: buyable = 'YES'
        reasons = [c['text'] for c in sorted(lst, key=lambda c: -c['weight'])]
        fm = parts['footprintMult']
        reasons.append((f"Footprint of the day: {FP_TEXT[cls]}; score x{fm:g}." if cls in FP_TEXT else
                        f"Footprint of the day could not be computed ({f['class_reason']}); scored as neutral (x1) until it can.") + (' Avoid: sellers were active.' if cls == 'DISTRIBUTION' else ''))
        if buyable == 'NO':
            day2 = (f"buy only if it opens inside the band and reclaims the day's VWAP {b.avg:.2f} on big tickets" if FP_._pos(b.avg)
                    else 'no day-2 level because the VWAP is missing')
            reasons.append(f"Locked at the circuit ({lock}): UNBUYABLE. Day-2 plan (idea H-EP4, untested): {day2}.")
        elif buyable == 'UNKNOWN':
            reasons.append(f'Looks circuit-locked ({lock}) and the F&O list is missing, so tradability is unknown.')
        row = dict(s=s, verdict=verdict_for(cls, buyable), score=r(score, 2), parts=parts, catalysts=lst, reasons=reasons, buyable=buyable, lock=lock,
                   footprint=dict(cls=cls, dvz=r(f['dvz']), tz=r(f['tz']), svz=r(f['svz']), ls=r(f['LS']), dcr=r(f['DCR']), reason=f['class_reason'],
                                  **(dict(auctionClose=True, ls_auction=r(f['ls_auction'])) if f['auctionClose'] else {})),
                   px=r(b.c), retPct=r(f['ret']), adrPct=r(sd.adr(i)), medTurnCr=r((sd.liq(i)[2] or 0) / 100.0, 2), fno=bool(fno and s.upper() in fno),
                   sub=(ctx.tax.get(s) or {}).get('sub'), vwap=r(b.avg))
        if f['auctionClose']: row['auctionClose'] = True; row['auctionNote'] = AUCTION_NOTE       # RB_AUCTION_FIX: ls is None on this row (see auction.py)
        if s in ahead: row['eventAhead'] = ahead[s]
        q = (rs or {}).get(s)
        if q: row['rs'] = dict(state=q.get('state'), rs63=q.get('rs63'), stretchPct=q.get('stretchPct'), rsFp=q.get('rsFp'))
        rows.append(row)
    order = {'IN PLAY': 0, 'UNBUYABLE': 1, 'AVOID': 2}
    rows.sort(key=lambda x: (order[x['verdict']], -x['score'], -len(x['catalysts']), x['s']))
    for k, x in enumerate(rows, 1): x['rank'] = k
    inplay = {x['s'] for x in rows}
    events = [dict(s=s, **v, inPlayToday=s in inplay, medTurnCr=r((S[s].liq(i)[2] or 0) / 100.0, 2), sub=(ctx.tax.get(s) or {}).get('sub'))
              for s, v in ahead.items()]
    events.sort(key=lambda e: (e['sessionsAhead'], -(e['medTurnCr'] or 0), e['s']))
    meta = dict(session=E, nextSession=cal.nxt[1], eventWindow=[cal.nxt[k] for k in sorted(cal.nxt)], generated=W.now_iso(), schema=1,
                status='PROVISIONAL - untested; every weight and multiplier is a constant in web/tools/in_play.py; never produces ACT',
                regime=dict(regime, multiplier=REGIME_MULT.get(regime['state'], 1.0)),
                weights=WEIGHTS, duringFactor=DURING_FACTOR, footprintMultipliers=FP_MULT, regimeMultipliers=REGIME_MULT,
                formula='score = sum(catalyst weights) x footprint multiplier x liquidity ok x regime multiplier',
                counts=dict(names=len(rows), byCatalyst=dict(n_by_type), eventsAhead=len(events), insiderBelowFloor=below,
                            verdicts=dict(collections.Counter(x['verdict'] for x in rows))),
                excluded=dict(byCatalyst=dict(excluded), rule='20d median turnover >= Rs 1 Cr (and a bar on the as-of session) to be listed',
                              names=[dict(s=s, types=sorted(t), why=_why_excluded(S, s, i)) for s, t in sorted(excl_names.items())]),
                sources=sources, notes=notes, readErrors=dict(W.READ_ERRORS),
                notBuilt='index inclusion, ASM/GSM exit and band widening (no feed); theme SILENT_SURGE (Cluster Radar EMERGING is the stand-in)',
                loadedSessions=ctx.N)
    return dict(meta=meta, rows=rows, eventsAhead=events, unavailable=unavailable)


def run(upto=None, write=True, out=OUT, ctx=None, **kw) -> dict:
    t0 = time.time()
    ctx = ctx or W.load_ctx(upto)
    doc = build(ctx, **kw)
    size = W.write_json(out, doc) if write else 0
    return dict(session=ctx.session, rows=len(doc['rows']), events=len(doc['eventsAhead']), bytes=size, seconds=round(time.time() - t0, 1),
                loadSeconds=ctx.load_seconds, counts=doc['meta']['counts'], doc=doc)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Stocks in play (W4c)')
    ap.add_argument('--upto'); ap.add_argument('--no-write', action='store_true'); ap.add_argument('--out', default=OUT)
    a = ap.parse_args(argv)
    try:
        res = run(a.upto, write=not a.no_write, out=a.out)
    except RuntimeError as e:
        print(f'in_play: {e}', file=sys.stderr); return 1
    print(f"session {res['session']}: {res['rows']} in-play names, {res['events']} events ahead, {res['bytes'] / 1e3:.0f} KB, {res['seconds']}s (load {res['loadSeconds']}s), "
          f"counts {json.dumps(res['counts'])}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
