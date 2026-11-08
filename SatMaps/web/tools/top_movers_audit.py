"""Daily Top Movers Scanner, Catalyst Attribution & T-1 Hindcast Engine (W4 Job C; Spec Part 4).

Inspects every day's real market winners, strips out operator and illiquid junk via Raju & Krishnan (2022)
microstructure filters, attaches public and tape catalysts over [T-2, T], and performs an automated T-1 hindcast
to audit whether SatMaps caught them on T-1 or why they were missed.

Outputs:
  web/public/data/top_movers_audit.json
  design/data/candidate_archive/<session>.json   (snipes / archetypes / in_play symbol lists + the day's `presence` rows with rank and tier)
  web/public/data/presence.json -> hindcast      (only that key; this module is the single writer of hindcast numbers)

Run:
  <python> web/tools/top_movers_audit.py [--session YYYY-MM-DD] [--sessions N] [--out PATH] [--no-write]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys
import time
from typing import Optional
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
WEB = os.path.dirname(HERE)
ROOT = os.path.dirname(WEB)

import w4c_common as W
from w4c_common import r
import features as FT
import regime as RGM

OUT_PATH = os.path.join(WEB, 'public', 'data', 'top_movers_audit.json')
ARCHIVE_DIR = os.path.join(ROOT, 'design', 'data', 'candidate_archive')
PRESENCE_PATH = os.path.join(WEB, 'public', 'data', 'presence.json')
PRESENCE_ARCHIVE_DIR = os.path.join(ROOT, 'design', 'data', 'presence_archive')   # presence_<session>.json: fallback when presence.json is missing / another session
FEEDS_DIR = os.path.join(ROOT, 'design', 'data', 'feeds')

SCHEMA = 1

# ---------------------------------------------------------------- PROVISIONAL constants - untested
MIN_MED_TURNOVER_LACS = 1000.0   # PROVISIONAL - untested: 20d median turnover floor (₹10 Cr = 1,000 Lacs)
MIN_MED_TRADES = 2000            # PROVISIONAL - untested: 20d median trade count floor
CIRCUIT_MAX_60D = 3              # PROVISIONAL - untested: >= 3 circuit-locked sessions in last 60d excluded
WICK_NOISE_CEILING = 0.78        # PROVISIONAL - untested: wick noise < 0.78 required
MIN_RET_PCT = 4.0                # PROVISIONAL - untested: minimum day return % to qualify
MIN_RET_ADR = 1.75               # PROVISIONAL - untested: minimum return in ADR units to qualify
THEME_PEER_MIN = 3               # PROVISIONAL - untested: peers needed for THEME_WAVE
THEME_RET_ADR_MIN = 1.5          # PROVISIONAL - untested: peer gain in ADR units for THEME_WAVE
UNANNOUNCED_DVZ_MIN = 2.0        # PROVISIONAL - untested: pure tape accumulation delivery z-score
UNANNOUNCED_TZ_MIN = 1.2         # PROVISIONAL - untested: pure tape accumulation trades z-score
INSIDER_MIN_LACS = 25.0          # PROVISIONAL - untested: promoter open-market purchase floor (Rs 25L)
FO_OI_Z_MIN = 1.5                # PROVISIONAL - untested: F&O OI change % z-score floor
NEAR_MISS_TOLERANCE = 0.10       # PROVISIONAL - untested: single gate miss within 10%
HIST_MIN = 260                   # PROVISIONAL - untested: minimum history bars for LP evaluation
SMA_LAG = 10                     # PROVISIONAL - untested: lag to judge rising SMA50

MATERIAL_CATEGORIES = {
    'Bagging/Receiving of orders/contracts',
    'Capacity addition',
    'Commencement of commercial production/operations',
    'Awarding of order(s)/contract(s)',
    'Product launch',
    'Agreements',
    'Memorandum of Understanding/Agreements',
    'Acquisition',
}

INSTITUTION_CLASSES = ('MF', 'INSURANCE', 'FPI')

# Presence lane (design/PRESENCE_ENGINE_SPEC_2026-10-28.md section 4.1 and 9.2e). Tiers that count as "shown" for PRESENCE_HIT.
PRESENCE_SHOWN_TIERS = ('PRESENT', 'IGNITED', 'BUILDING')
PRESENCE_SET_TIERS = ('PRESENT', 'IGNITED')   # the headline list: counts.PRESENT in presence.json already includes IGNITED
PRESENCE_FLAT_ADR = 1.0          # PROVISIONAL - untested: |return| below this many ADR = PRESENCE_MISS (stayed flat)
PRESENCE_FALL_ADR = -1.0         # PROVISIONAL - untested: return at or below this many ADR = PRESENCE_FALSE (fell)
MARKET_OPEN_HHMM = '09:15'       # NSE continuous session open (IST)
MARKET_CLOSE_HHMM = '15:30'      # NSE continuous session close (IST)

# OVERNIGHT_NEWS_SHOCK is split (spec 9.2e): the old name stays in the summary as the sum of the two filing buckets.
LEGACY_BUCKET_ALIASES = {'OVERNIGHT_NEWS_SHOCK': ('OVERNIGHT_FILING', 'INTRADAY_FILING')}

HINDCAST_BUCKETS = (
    'PRESENCE_HIT',
    'CAUGHT_ON_T_MINUS_1',
    'OVERNIGHT_FILING',
    'INTRADAY_FILING',
    'MISSED_SILENT_ACCUM_COIL',
    'MISSED_DEEP_RUBBER_BAND',
    'MISSED_NEAR_THRESHOLD',
    'OTHER_UNCLASSIFIED',
)


def rank_pct(x: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Ordinal percentile 0..100 of x inside mask (finite values only); ties keep array order."""
    out = np.full(x.shape, np.nan)
    m = mask & np.isfinite(x)
    v = x[m]
    k = v.size
    if k >= 2:
        order = np.argsort(v, kind='stable')
        rk = np.empty(k)
        rk[order] = np.arange(k)
        out[m] = 100.0 * rk / (k - 1)
    return out


# ---------------------------------------------------------------- candidate archive
def presence_archive_row(row: dict) -> Optional[dict]:
    """One presence.json row -> the archived record. Rank, tier and score are kept (spec 9.2e: membership alone is not enough)."""
    if not isinstance(row, dict) or not row.get('s'):
        return None
    out = {
        's': row['s'],
        'tier': row.get('tier'),
        'score': row.get('score'),
        'rank': row.get('rank'),
        'exceptionCount': row.get('exceptionCount'),
        'catalystWindow': (row.get('parts') or {}).get('catalystWindow'),
        'catalystKey': row.get('catalystKey'),
    }
    if row.get('veto'):
        out['veto'] = row['veto']   # exclusion reason (e.g. DISTRIBUTION) for NOISE rows
    return out


def _presence_doc_rows(doc: dict) -> tuple[list, list]:
    rows = [x for x in (presence_archive_row(r_) for r_ in doc.get('rows') or []) if x]
    window = [
        {'s': w['s'], 'sessionsAhead': w.get('sessionsAhead')}
        for w in (doc.get('windowRows') or []) if isinstance(w, dict) and w.get('s')
    ]
    return rows, window


def load_presence_for_archive(
    session: str,
    presence_path: str = PRESENCE_PATH,
    presence_archive_dir: str = PRESENCE_ARCHIVE_DIR,
) -> tuple[Optional[list], Optional[list], Optional[str]]:
    """(presence rows, windowRows, note) for `session`.

    Source order: presence_path when it is for `session`; else <presence_archive_dir>/presence_<session>.json when that file is for
    `session`; else (None, None, reason). A fallback hit returns note None (the rows are real)."""
    reason = None
    try:
        with open(presence_path, encoding='utf-8') as fh:
            doc = json.load(fh)
        if isinstance(doc, dict) and doc.get('session') == session:
            return (*_presence_doc_rows(doc), None)
        reason = f"presence.json is for session {doc.get('session') if isinstance(doc, dict) else None}, not {session}"
    except (OSError, ValueError):
        reason = 'presence.json missing or unreadable'
    fb = os.path.join(presence_archive_dir, f'presence_{session}.json')
    try:
        with open(fb, encoding='utf-8') as fh:
            fdoc = json.load(fh)
        if isinstance(fdoc, dict) and fdoc.get('session') == session:
            return (*_presence_doc_rows(fdoc), None)
        return None, None, f"{reason}; fallback {os.path.basename(fb)} is for session {fdoc.get('session') if isinstance(fdoc, dict) else None}"
    except (OSError, ValueError):
        return None, None, f'{reason}; no fallback {os.path.basename(fb)}'


def archive_candidate_symbols(
    session: str,
    snipes_syms: list[str],
    archetypes_syms: list[str],
    in_play_syms: list[str],
    archive_dir: str = ARCHIVE_DIR,
    presence: Optional[list] = None,
    presence_window: Optional[list] = None,
    presence_note: Optional[str] = None,
) -> str:
    """Save candidate symbols for `session` into candidate_archive/<session>.json.

    `all` stays the union of snipes / archetypes / in_play symbols only: presence rows are archived under `presence`
    (list of records with tier, score, rank, exceptionCount, catalystWindow) so the hindcast can tell a presence hit from a
    plain list membership. presence=None writes `presence: null` plus a `presenceNote` - unless an earlier write for the
    same session already holds presence rows, which are kept rather than erased."""
    os.makedirs(archive_dir, exist_ok=True)
    path = os.path.join(archive_dir, f'{session}.json')
    s_set = sorted(set(snipes_syms))
    a_set = sorted(set(archetypes_syms))
    ip_set = sorted(set(in_play_syms))
    all_set = sorted(set(s_set) | set(a_set) | set(ip_set))
    if presence is None:
        prior = load_candidate_archive(session, archive_dir)
        if prior and isinstance(prior.get('presence'), list):
            presence = prior['presence']
            presence_window = prior.get('presenceWindow')
            presence_note = 'kept from an earlier archive write for this session (presence.json did not match on this run)'
    doc = {
        'session': session,
        'generated': W.now_iso(),
        'counts': {
            'snipes': len(s_set),
            'archetypes': len(a_set),
            'in_play': len(ip_set),
            'all': len(all_set),
            'presence': len(presence) if presence is not None else None,
        },
        'snipes': s_set,
        'archetypes': a_set,
        'in_play': ip_set,
        'all': all_set,
        'presence': presence,
        'presenceWindow': presence_window,
    }
    if presence is None or presence_note:
        doc['presenceNote'] = presence_note or 'presence not provided'
    W.write_json(path, doc, indent=2)
    return path


def load_candidate_archive(session: str, archive_dir: str = ARCHIVE_DIR) -> Optional[dict]:
    """Load candidate archive for `session` if present, else None."""
    path = os.path.join(archive_dir, f'{session}.json')
    if os.path.exists(path):
        try:
            with open(path, encoding='utf-8') as fh:
                return json.load(fh)
        except (OSError, ValueError):
            return None
    return None


def archive_current_disk_if_matching(session: str, archive_dir: str = ARCHIVE_DIR, presence_path: str = PRESENCE_PATH,
                                     presence_archive_dir: str = PRESENCE_ARCHIVE_DIR) -> Optional[dict]:
    """Extract candidate symbols from current setups.json, archetypes.json, in_play.json on disk if their session matches,
    plus the presence rows (rank, tier) from presence.json when it is for the same session."""
    setups_p = os.path.join(W.DATA_DIR, 'setups.json')
    archetypes_p = os.path.join(W.DATA_DIR, 'archetypes.json')
    in_play_p = os.path.join(W.DATA_DIR, 'in_play.json')

    snp_syms, arc_syms, ip_syms = [], [], []

    try:
        if os.path.exists(setups_p):
            with open(setups_p, encoding='utf-8') as fh:
                s_doc = json.load(fh)
                if s_doc.get('session') == session:
                    snp_cands = s_doc.get('snipes', {}).get('candidates', [])
                    snp_syms = [c['s'] for c in snp_cands if isinstance(c, dict) and c.get('s')]
    except (OSError, ValueError):
        pass

    try:
        if os.path.exists(archetypes_p):
            with open(archetypes_p, encoding='utf-8') as fh:
                a_doc = json.load(fh)
                if a_doc.get('session') == session:
                    arc_cands = a_doc.get('candidates', [])
                    arc_syms = [c['s'] for c in arc_cands if isinstance(c, dict) and c.get('s')]
    except (OSError, ValueError):
        pass

    try:
        if os.path.exists(in_play_p):
            with open(in_play_p, encoding='utf-8') as fh:
                ip_doc = json.load(fh)
                if (ip_doc.get('meta') or {}).get('session') == session:
                    ip_rows = ip_doc.get('rows', [])
                    ip_syms = [r['s'] for r in ip_rows if isinstance(r, dict) and r.get('s')]
    except (OSError, ValueError):
        pass

    pres_rows, pres_window, pres_note = load_presence_for_archive(session, presence_path, presence_archive_dir)

    if snp_syms or arc_syms or ip_syms or pres_rows:
        archive_candidate_symbols(session, snp_syms, arc_syms, ip_syms, archive_dir,
                                  presence=pres_rows, presence_window=pres_window, presence_note=pres_note)
        return load_candidate_archive(session, archive_dir)
    return None


# ---------------------------------------------------------------- feed loading
def load_feeds(feeds_dir: str = FEEDS_DIR) -> dict:
    """Load and index all relevant feeds for catalyst join and overnight news shock detection."""
    p_ep = os.path.join(feeds_dir, 'ep_earnings_merged.jsonl')
    p_ann = os.path.join(feeds_dir, 'announcements.jsonl')
    p_deals = os.path.join(feeds_dir, 'deals.jsonl')
    p_insider = os.path.join(feeds_dir, 'insider.jsonl')
    p_fo = os.path.join(feeds_dir, 'fo_oi.jsonl')

    earnings = {}
    for row in W.read_jsonl(p_ep):
        s = row.get('symbol')
        if s and not row.get('isUpcoming') and row.get('filing_day'):
            earnings.setdefault(s, []).append(row)

    announcements = {}
    for row in W.read_jsonl(p_ann):
        s = row.get('symbol')
        if s and row.get('kind') == 'ANNOUNCEMENT':
            announcements.setdefault(s, []).append(row)

    deals = {}
    for row in W.read_jsonl(p_deals):
        s = row.get('symbol')
        if s and row.get('client_class') in INSTITUTION_CLASSES and row.get('side') == 'BUY' and not row.get('round_trip'):
            deals.setdefault(s, []).append(row)

    insider = {}
    for row in W.read_jsonl(p_insider):
        s = row.get('symbol')
        if s and row.get('acq_disp') == 'ACQ' and row.get('mode') == 'Market Purchase':
            val = row.get('value') or 0.0
            if (val / 1e5) >= INSIDER_MIN_LACS:
                insider.setdefault(s, []).append(row)

    fo_oi = {}
    for row in W.read_jsonl(p_fo):
        s = row.get('symbol')
        if s and row.get('date'):
            fo_oi.setdefault(s, []).append(row)

    for s, rows in fo_oi.items():
        rows.sort(key=lambda x: x['date'])

    return dict(
        earnings=earnings,
        announcements=announcements,
        deals=deals,
        insider=insider,
        fo_oi=fo_oi,
    )


# ---------------------------------------------------------------- anti-operator qualification
def check_anti_operator_gates(
    sd,
    i: int,
    ctx,
) -> tuple[bool, dict]:
    """Evaluate Raju & Krishnan (2022) anti-operator gates on session i.

    1. 20d median turnover >= ₹10 Cr (1,000 Lacs) over prior 20 sessions.
    2. 20d median trades >= 2,000 trades/day over prior 20 sessions.
    3. Exclude BE/BZ series or where dq is missing/trade-to-trade.
    4. Exclude names with >= 3 circuit-locked sessions (h == l and h > 0) in last 60 sessions.
    5. wickNoise < 0.78 as of session i.
    6. ret >= 4.0% and ret_adr >= 1.75.
    """
    stats: dict = {
        'symbol': sd.sym,
        'has_bar': False,
        'dq_ok': False,
        'circuit_count_60d': None,
        'med_turnover_lacs': None,
        'med_trades': None,
        'wick_noise': None,
        'ret_pct': None,
        'adr_pct': None,
        'ret_adr': None,
        'pass_gates': False,
        'reject_reason': None,
    }

    if i < 0 or i >= len(sd.bars) or sd.bars[i] is None:
        stats['reject_reason'] = 'no_bar_today'
        return False, stats
    stats['has_bar'] = True

    b = sd.bars[i]
    if b.dq is None:
        stats['reject_reason'] = 'missing_dq_or_trade_to_trade_series'
        return False, stats
    stats['dq_ok'] = True

    # 60d circuit lock check
    lo60 = max(0, i - 59)
    circ_count = 0
    for k in range(lo60, i + 1):
        bk = sd.bars[k]
        if bk is not None and bk.h is not None and bk.l is not None and bk.h > 0 and bk.h == bk.l:
            circ_count += 1
    stats['circuit_count_60d'] = circ_count
    if circ_count >= CIRCUIT_MAX_60D:
        stats['reject_reason'] = f'circuit_locked_{circ_count}_times_in_60d'
        return False, stats

    # 20d median turnover & trades (prior 20 sessions, today excluded)
    lo20 = max(0, i - 20)
    tvs = [x for x in sd.tv[lo20:i] if x is not None]
    trds = [x for x in sd.trd[lo20:i] if x is not None]
    if len(tvs) < 15 or len(trds) < 15:
        stats['reject_reason'] = 'insufficient_liquidity_history'
        return False, stats

    med_tv = W.median(tvs)
    med_tr = W.median(trds)
    stats['med_turnover_lacs'] = r(med_tv, 2)
    stats['med_trades'] = int(round(med_tr)) if med_tr is not None else None

    if med_tv is None or med_tv < MIN_MED_TURNOVER_LACS:
        stats['reject_reason'] = f'median_turnover_{med_tv:.1f}_below_1000L'
        return False, stats
    if med_tr is None or med_tr < MIN_MED_TRADES:
        stats['reject_reason'] = f'median_trades_{med_tr:.0f}_below_2000'
        return False, stats

    # Wick noise
    H = FT.hist_from_stock(sd)
    wn = FT.wick_noise(H, i)
    stats['wick_noise'] = r(wn, 4)
    if wn is None or wn >= WICK_NOISE_CEILING:
        stats['reject_reason'] = f'wick_noise_{wn}_exceeds_0.78'
        return False, stats

    # Return and ret_adr
    r_pct = sd.ret[i]
    adr_val = sd.adr(i)
    stats['ret_pct'] = r(r_pct, 2)
    stats['adr_pct'] = r(adr_val, 2)
    if r_pct is None or r_pct < MIN_RET_PCT:
        stats['reject_reason'] = f'return_{r_pct}%_below_4%'
        return False, stats
    if adr_val is None or adr_val <= 0:
        stats['reject_reason'] = 'missing_adr'
        return False, stats

    radr = r_pct / adr_val
    stats['ret_adr'] = r(radr, 2)
    if radr < MIN_RET_ADR:
        stats['reject_reason'] = f'ret_adr_{radr:.2f}_below_1.75'
        return False, stats

    stats['pass_gates'] = True
    return True, stats


# ---------------------------------------------------------------- catalyst join
def get_wave_themes(session_idx: int, ctx) -> dict[str, list[str]]:
    """Themes where >= 3 liquid peers gained >= +1.5 ADR on session_idx."""
    sub_members: dict[str, list[str]] = {}
    for s in ctx.liquid:
        sub = (ctx.tax.get(s) or {}).get('sub')
        if sub:
            sub_members.setdefault(sub, []).append(s)

    wave_themes: dict[str, list[str]] = {}
    for sub, members in sub_members.items():
        gaining = []
        for s in members:
            sd = ctx.S.get(s)
            if not sd or session_idx >= len(sd.ret):
                continue
            r_val = sd.ret[session_idx]
            adr_val = sd.adr(session_idx)
            if r_val is not None and adr_val is not None and adr_val > 0:
                if (r_val / adr_val) >= THEME_RET_ADR_MIN:
                    gaining.append(s)
        if len(gaining) >= THEME_PEER_MIN:
            wave_themes[sub] = gaining
    return wave_themes


def join_catalysts(
    sym: str,
    i: int,
    ctx,
    feeds: dict,
    wave_themes: dict[str, list[str]],
) -> list[dict]:
    """Join in_play feeds over [T-2, T] plus THEME_WAVE and UNANNOUNCED_INST_ACCUMULATION."""
    catalysts = []
    t_start = max(0, i - 2)
    window_dates = set(ctx.dates[t_start : i + 1])
    cur_date = ctx.dates[i]
    prev_date = ctx.dates[i - 1] if i > 0 else cur_date

    sd = ctx.S.get(sym)

    # 1. EARNINGS_SURPRISE
    filings = feeds.get('earnings', {}).get(sym, [])
    for f in filings:
        fd = f.get('filing_day', '')
        if fd in window_dates or (prev_date <= fd <= cur_date):
            qual = f.get('quality')
            rev = f.get('revenue_yoy')
            eps = f.get('eps_yoy')
            q_lbl = f.get('quarter_label') or ''
            text = f"Filed {q_lbl} financial results on {fd}"
            if rev is not None:
                text += f", revenue {rev:+g}% YoY"
            if eps is not None:
                text += f", EPS {eps:+g}% YoY"
            if qual:
                text += f" (quality: {qual})"
            catalysts.append({
                'type': 'EARNINGS_SURPRISE',
                'text': text + '.',
                'filing_day': fd,
                'timing': f.get('timing'),
                'quarter': q_lbl,
                'revenue_yoy': rev,
                'eps_yoy': eps,
                'quality': qual,
            })
            break  # keep highest-impact filing

    # 2. ORDER_OR_CAPEX
    anns = feeds.get('announcements', {}).get(sym, [])
    for a in anns:
        dt_str = a.get('date', '')
        cat = a.get('category', '')
        if dt_str in window_dates and cat in MATERIAL_CATEGORIES:
            catalysts.append({
                'type': 'ORDER_OR_CAPEX',
                'text': f"Announced {cat} on {dt_str} ({a.get('ts', '')[11:16]}).",
                'category': cat,
                'date': dt_str,
                'ts': a.get('ts'),
                'subject': a.get('subject'),
            })
            break

    # 3. INSTITUTIONAL_DEAL
    dls = feeds.get('deals', {}).get(sym, [])
    for d in dls:
        d_date = d.get('date', '')
        if d_date in window_dates:
            cl = d.get('client_class')
            v_cr = d.get('value_cr')
            catalysts.append({
                'type': 'INSTITUTIONAL_DEAL',
                'text': f"{cl} bulk/block buy of Rs {v_cr:,.1f} Cr on {d_date} ({d.get('client')}).",
                'client': d.get('client'),
                'client_class': cl,
                'value_cr': v_cr,
                'date': d_date,
            })
            break

    # 4. INSIDER_PROMOTER_BUY
    ins = feeds.get('insider', {}).get(sym, [])
    for row in ins:
        f_date = row.get('filed_date', '')
        if f_date in window_dates:
            val_lacs = (row.get('value') or 0.0) / 1e5
            is_prom = bool(row.get('is_promoter'))
            who = 'Promoter' if is_prom else 'Insider'
            catalysts.append({
                'type': 'INSIDER_PROMOTER_BUY',
                'text': f"{who} open-market purchase of Rs {val_lacs:,.1f} Lakhs disclosed on {f_date} ({row.get('person_name')}).",
                'person_name': row.get('person_name'),
                'is_promoter': is_prom,
                'value_lacs': r(val_lacs, 1),
                'date': f_date,
            })
            break

    # 5. FNO_LONG_SQUEEZE
    fo_rows = feeds.get('fo_oi', {}).get(sym, [])
    if fo_rows and sd:
        for idx_r, row in enumerate(fo_rows):
            r_date = row.get('date', '')
            if r_date in window_dates:
                oi_chg = row.get('oi_chg_pct')
                if oi_chg is not None and oi_chg > 0:
                    prior = [x['oi_chg_pct'] for x in fo_rows[:idx_r] if x.get('oi_chg_pct') is not None]
                    if len(prior) >= 10:
                        m_oi = sum(prior) / len(prior)
                        sd_oi = math.sqrt(sum((v - m_oi) ** 2 for v in prior) / len(prior))
                        if sd_oi > 1e-9:
                            z_oi = (oi_chg - m_oi) / sd_oi
                            if z_oi >= FO_OI_Z_MIN:
                                catalysts.append({
                                    'type': 'FNO_LONG_SQUEEZE',
                                    'text': f"Futures OI surged {oi_chg:.1f}% (z-score {z_oi:.1f}) with price up on {r_date}.",
                                    'oi_chg_pct': r(oi_chg, 1),
                                    'oi_z': r(z_oi, 2),
                                    'date': r_date,
                                })
                                break

    # 6. THEME_WAVE
    sub = (ctx.tax.get(sym) or {}).get('sub')
    if sub and sub in wave_themes:
        peers = wave_themes[sub]
        catalysts.append({
            'type': 'THEME_WAVE',
            'text': f"Theme wave in {sub}: {len(peers)} liquid peers gained >= +1.5 ADR today ({', '.join(peers[:4])}).",
            'theme': sub,
            'peer_count': len(peers),
            'peers': peers,
        })

    # 7. UNANNOUNCED_INST_ACCUMULATION
    # Only if no public filing matched
    has_public_filing = any(c['type'] in ('EARNINGS_SURPRISE', 'ORDER_OR_CAPEX', 'INSTITUTIONAL_DEAL', 'INSIDER_PROMOTER_BUY') for c in catalysts)
    if not has_public_filing and sd:
        fp = sd.fp(i)
        dvz = fp.get('dvz')
        tz = fp.get('tz')
        if dvz is not None and tz is not None and dvz >= UNANNOUNCED_DVZ_MIN and tz >= UNANNOUNCED_TZ_MIN:
            catalysts.append({
                'type': 'UNANNOUNCED_INST_ACCUMULATION',
                'text': f"Pure institutional tape accumulation on {cur_date} with delivery z-score +{dvz:.1f} and trades z-score +{tz:.1f} (no public filings).",
                'dvz': r(dvz, 2),
                'tz': r(tz, 2),
                'date': cur_date,
            })

    return catalysts


# ---------------------------------------------------------------- T-1 hindcast engine
def _clock(ts: str, day: str) -> Optional[str]:
    """HH:MM of ISO timestamp `ts` when it falls on `day`, else None (a timestamp from another day says nothing about `day`)."""
    if ts and len(ts) >= 16 and ts[:10] == day:
        return ts[11:16]
    return None


def filing_phase(prev_date: str, cur_date: str, fd: str, ts: str = '', timing: str = '') -> Optional[str]:
    """Where a filing dated `fd` sits relative to the T-1 close and the T session (spec 9.2e).

    OVERNIGHT_FILING: after the T-1 close (15:30) and before the T open (09:15), including weekend / holiday dates in between.
    INTRADAY_FILING: on T at or after 09:15 (timestamp from the feed row; without one, timing Pre = overnight, During / After = intraday).
    None: before the T-1 close, or after T."""
    if not fd or fd < prev_date or fd > cur_date:
        return None
    hhmm = _clock(ts or '', fd)
    if fd == prev_date:
        after_close = (hhmm > MARKET_CLOSE_HHMM) if hhmm else (timing == 'After')
        return 'OVERNIGHT_FILING' if after_close else None
    if fd < cur_date:
        return 'OVERNIGHT_FILING'
    # fd == cur_date
    if hhmm:
        return 'OVERNIGHT_FILING' if hhmm < MARKET_OPEN_HHMM else 'INTRADAY_FILING'
    return 'OVERNIGHT_FILING' if timing == 'Pre' else 'INTRADAY_FILING'


def detect_filing(sym: str, prev_date: str, cur_date: str, feeds: dict) -> Optional[dict]:
    """First results / material-announcement filing for `sym` that landed after the T-1 close and no later than T.
    Returns {bucket: OVERNIGHT_FILING | INTRADAY_FILING, reason} or None."""
    for f in feeds.get('earnings', {}).get(sym, []):
        fd = f.get('filing_day', '')
        ts = f.get('nse_filed_at') or ''
        phase = filing_phase(prev_date, cur_date, fd, ts, f.get('timing', ''))
        if phase:
            q_lbl = f.get('quarter_label') or 'financial'
            hhmm = _clock(ts, fd)
            at = f" ({hhmm})" if hhmm else ' (time not in feed)'
            if phase == 'OVERNIGHT_FILING':
                reason = f"{q_lbl} results filed after T-1 close on {fd}{at}; routed to DELAYED_EP stalk list for T+2..T+5."
            else:
                reason = f"{q_lbl} results filed during the {cur_date} session on {fd}{at}; not knowable from the T-1 close, routed to DELAYED_EP stalk list."
            return {'bucket': phase, 'reason': reason}
    for a in feeds.get('announcements', {}).get(sym, []):
        cat = a.get('category', '')
        if cat not in MATERIAL_CATEGORIES:
            continue
        dt_str = a.get('date', '')
        ts_str = a.get('ts') or ''
        phase = filing_phase(prev_date, cur_date, dt_str, ts_str)
        if phase:
            hhmm = _clock(ts_str, dt_str)
            at = f" ({hhmm})" if hhmm else ''
            if phase == 'OVERNIGHT_FILING':
                reason = f"Material order/capex announced after T-1 close ({cat}) on {dt_str}{at}; routed to DELAYED_EP stalk list."
            else:
                reason = f"Material order/capex announced during the {cur_date} session ({cat}) on {dt_str}{at}; not knowable from the T-1 close, routed to DELAYED_EP stalk list."
            return {'bucket': phase, 'reason': reason}
    return None


def hindcast_top_mover(
    sym: str,
    i: int,
    ctx,
    feeds: dict,
    t1_candidates: Optional[set[str]],
    p_prev,
    lp_cache_prev: dict,
    t1_presence: Optional[dict] = None,
) -> dict:
    """Classify top mover into one of the diagnostic hindcast buckets at T-1 close.

    t1_presence: {symbol: archived presence row} from the T-1 candidate archive (None = no presence archive for T-1)."""
    i1 = i - 1
    if i1 < 0:
        return {
            'bucket': 'OTHER_UNCLASSIFIED',
            'reason': 'No T-1 session available in loaded history.',
            'miss_gate': None,
            'miss_distance': None,
        }

    cur_date = ctx.dates[i]
    prev_date = ctx.dates[i1]
    sd = ctx.S.get(sym)
    H = FT.hist_from_stock(sd) if sd else None

    filing = detect_filing(sym, prev_date, cur_date, feeds)

    # 1. PRESENCE_HIT - evaluated BEFORE CAUGHT_ON_T_MINUS_1; a name in both stays PRESENCE_HIT and is flagged alsoCaughtBy.
    prow = (t1_presence or {}).get(sym)
    if prow and prow.get('tier') in PRESENCE_SHOWN_TIERS:
        also = []
        if t1_candidates is not None and sym in t1_candidates:
            also.append('CAUGHT_ON_T_MINUS_1')
        if filing:
            also.append(filing['bucket'])
        return {
            'bucket': 'PRESENCE_HIT',
            'reason': f"On {prev_date} presence tier {prow.get('tier')} rank {prow.get('rank')} (score {prow.get('score')}, {prow.get('exceptionCount')} exceptions)"
                      + (f"; {prow.get('catalystWindow')}" if prow.get('catalystWindow') else '') + '.',
            'miss_gate': None,
            'miss_distance': None,
            'alsoCaughtBy': also,
            'presence': {k: prow.get(k) for k in ('tier', 'score', 'rank', 'exceptionCount', 'catalystWindow')},
        }

    # 2. CAUGHT_ON_T_MINUS_1
    if t1_candidates is not None and sym in t1_candidates:
        return {
            'bucket': 'CAUGHT_ON_T_MINUS_1',
            'reason': f"Present on {prev_date} in candidate lists (snipes/archetypes/in_play).",
            'miss_gate': None,
            'miss_distance': None,
        }

    # 3. OVERNIGHT_FILING / INTRADAY_FILING (OVERNIGHT_NEWS_SHOCK = the sum of both, kept as a summary alias)
    if filing:
        return {
            'bucket': filing['bucket'],
            'reason': filing['reason'],
            'miss_gate': None,
            'miss_distance': None,
        }

    # T-1 feature extraction
    coil, nr4, nr7, ins = (None, None, None, None)
    pp = False
    if H:
        coil, nr4, nr7, ins = FT.compression(H, i1)
        pp = FT.pocket_pivot_at(H, i1)

    # Consec down days at T-1
    cdown = 0
    if sd:
        for k in range(i1, max(-1, i1 - 10), -1):
            if k > 0 and sd.bars[k] and sd.bars[k - 1] and sd.bars[k].c < sd.bars[k - 1].c:
                cdown += 1
            else:
                break

    # Relative strength & averages at T-1
    col = lp_cache_prev.get('sym_to_col', {}).get(sym)
    p63 = lp_cache_prev.get('p63_arr')[col] if col is not None else None
    p5 = lp_cache_prev.get('p5_arr')[col] if col is not None else None
    s50 = lp_cache_prev.get('s50_arr')[col] if col is not None else None
    s50p = lp_cache_prev.get('s50p_arr')[col] if col is not None else None
    c_prev = lp_cache_prev.get('C_prev')[col] if col is not None else (sd.bars[i1].c if (sd and sd.bars[i1]) else None)

    # 3. MISSED_SILENT_ACCUM_COIL
    # coil <= 1.1 or insideDay or nr7, plus positive delivery/pocket pivot, but RS63 < 70
    is_coiled = (coil is not None and coil <= 1.1) or bool(ins) or bool(nr7) or bool(nr4)
    has_accum = bool(pp) or (sd and sd.fp(i1).get('dvz', -1) >= 0)
    is_low_rs = (p63 is not None and p63 < 70.0)

    if is_coiled and has_accum and is_low_rs:
        return {
            'bucket': 'MISSED_SILENT_ACCUM_COIL',
            'reason': f"On T-1, stock had tight coil (coil={coil:.2f} ADR, inside={ins}, nr7={nr7}) and positive delivery/pocket pivot, but was excluded from snipes because RS63 {p63:.1f} < 70.",
            'miss_gate': 'rs63_min',
            'miss_distance': r(70.0 - p63, 2),
        }

    # 4. MISSED_DEEP_RUBBER_BAND
    # >= 3 down days or deep pullback to SMA50/SMA200 support
    is_deep_washout = (cdown >= 3)
    if is_deep_washout:
        return {
            'bucket': 'MISSED_DEEP_RUBBER_BAND',
            'reason': f"On T-1, stock had {cdown} consecutive down days into support; mean-reversion rubber band bounce today (captured by Model A).",
            'miss_gate': None,
            'miss_distance': None,
        }

    # 5. MISSED_NEAR_THRESHOLD
    # Missed a single LP/U&R gate by < 10%
    if col is not None and p_prev is not None and s50 is not None and s50p is not None and c_prev is not None:
        t_p = len(p_prev.dates) - 1
        stop5 = min(p_prev.low[t_p - 4 : t_p + 1, col])
        adr_val = sd.adr(i1) if sd else None
        adr_abs = (adr_val * c_prev / 100.0) if (adr_val and c_prev) else 1.0
        stop_dist_adr = (c_prev - stop5) / adr_abs if adr_abs > 0 else 0.0

        gates = {
            'rs63': (p63 >= 70.0, 70.0 - p63, 70.0, f"RS63 {p63:.1f} vs 70.0 floor"),
            'rs5': (p5 <= 50.0, p5 - 50.0, 50.0, f"RS5 {p5:.1f} vs 50.0 ceiling"),
            'close_gt_sma50': (c_prev > s50, (s50 - c_prev) / s50, 1.0, f"Close {c_prev:.1f} vs SMA50 {s50:.1f}"),
            'rising_sma50': (s50 > s50p, (s50p - s50) / s50p, 1.0, f"SMA50 declining ({s50:.1f} <= {s50p:.1f})"),
            'stop_dist_adr': (stop_dist_adr >= 0.5, 0.5 - stop_dist_adr, 0.5, f"Stop distance {stop_dist_adr:.2f} ADR vs 0.5 floor"),
        }

        failed_gates = [g for g, v in gates.items() if not v[0]]
        if len(failed_gates) == 1:
            g_name = failed_gates[0]
            _, raw_miss, norm, desc = gates[g_name]
            rel_miss = raw_miss / norm
            if rel_miss < NEAR_MISS_TOLERANCE:
                return {
                    'bucket': 'MISSED_NEAR_THRESHOLD',
                    'reason': f"Missed single LP gate '{g_name}' by {rel_miss * 100:.1f}% ({desc}).",
                    'miss_gate': g_name,
                    'miss_distance': r(raw_miss, 2),
                }

    # 6. OTHER_UNCLASSIFIED
    # Give honest reasons based on T-1 technical breakdown
    reasons = []
    if p63 is not None and p63 < 70.0:
        reasons.append(f'RS63 was {p63:.1f} (< 70)')
    if p5 is not None and p5 > 50.0:
        reasons.append(f'RS5 was {p5:.1f} (not in pullback)')
    if s50 is not None and c_prev is not None and c_prev <= s50:
        reasons.append(f'Close {c_prev:.1f} was below SMA50 {s50:.1f}')
    if s50 is not None and s50p is not None and s50 <= s50p:
        reasons.append('SMA50 was declining')
    if coil is not None and coil > 1.5:
        reasons.append(f'No compression (coil {coil:.1f} ADR)')

    reason_str = f"Chart state on T-1: {', '.join(reasons)}." if reasons else "No clear T-1 setup or edge patterns detected."
    return {
        'bucket': 'OTHER_UNCLASSIFIED',
        'reason': reason_str,
        'miss_gate': None,
        'miss_distance': None,
    }


# ---------------------------------------------------------------- audit engine
def precompute_lp_cache_for_session(session: str) -> dict:
    """Precompute LP gate arrays for `session` so hindcast runs in sub-millisecond per stock."""
    try:
        fr = RGM.load_frames(session, refresh=False)
        p = RGM.panel(fr, upto=session)
        t_p = len(p.dates) - 1
        if t_p < HIST_MIN:
            return {}
        a = t_p - HIST_MIN
        C = p.close[a : t_p + 1].copy()
        liq = RGM.liquid_row(p, t_p)
        hist = liq & (C[0] > 0)
        rs63_arr = C[HIST_MIN] / C[HIST_MIN - 63] - 1.0
        rs5_arr = C[HIST_MIN] / C[HIST_MIN - 5] - 1.0
        p63_arr = rank_pct(rs63_arr, hist)
        p5_arr = rank_pct(rs5_arr, hist)
        s50_arr = RGM.sma_at(C, HIST_MIN)
        s50p_arr = RGM.sma_at(C, HIST_MIN - SMA_LAG)
        sym_to_col = {s: j for j, s in enumerate(p.syms)}

        snp_cands = set()
        lp_mask = hist & (p63_arr >= 70.0) & (p5_arr <= 50.0) & (C[HIST_MIN] > s50_arr) & (s50_arr > s50p_arr)
        for j in range(len(p.syms)):
            if lp_mask[j]:
                snp_cands.add(p.syms[j])

        return {
            'panel': p,
            'p63_arr': p63_arr,
            'p5_arr': p5_arr,
            's50_arr': s50_arr,
            's50p_arr': s50p_arr,
            'C_prev': C[HIST_MIN],
            'sym_to_col': sym_to_col,
            'snp_cands': snp_cands,
        }
    except Exception:
        return {}


# ---------------------------------------------------------------- presence scoring (spec 4.1)
PRESENCE_OUTCOMES = ('PRESENCE_HIT', 'PRESENCE_MISS', 'PRESENCE_FALSE', 'PRESENCE_OTHER')


def presence_outcome(ret_adr: Optional[float]) -> str:
    """Outcome of one presence row on session T from its return in ADR units.
    HIT: moved up >= MIN_RET_ADR. FALSE: fell <= -1 ADR. MISS: |ret| < 1 ADR. OTHER: the rest (+1 to +1.75 ADR). noData: no usable bar."""
    if ret_adr is None:
        return 'noData'
    if ret_adr >= MIN_RET_ADR:
        return 'PRESENCE_HIT'
    if ret_adr <= PRESENCE_FALL_ADR:
        return 'PRESENCE_FALSE'
    if abs(ret_adr) < PRESENCE_FLAT_ADR:
        return 'PRESENCE_MISS'
    return 'PRESENCE_OTHER'


def _empty_outcome_counts() -> dict:
    return {**{k: 0 for k in PRESENCE_OUTCOMES}, 'noData': 0}


def score_presence_list(rows: list, i: int, ctx) -> dict:
    """Inverse table: how yesterday's archived presence rows did on session index i.

    Headline counts cover PRESENT + IGNITED (the presentSet); byTier also covers BUILDING. Returns are raw (no anti-operator
    gate), so counts.PRESENCE_HIT here is 'the row moved >= 1.75 ADR', not the gated mover bucket."""
    by_tier = {t: {'n': 0, **_empty_outcome_counts()} for t in PRESENCE_SHOWN_TIERS}
    detail = []
    for row in rows or []:
        tier = row.get('tier')
        if tier not in by_tier or not row.get('s'):
            continue
        sd = ctx.S.get(row['s'])
        radr = None
        ret = None
        if sd is not None:
            try:
                bar = sd.bars[i]
                ret = sd.ret[i] if bar is not None else None
                adr = sd.adr(i) if ret is not None else None
                if ret is not None and adr is not None and adr > 0:
                    radr = ret / adr
            except (IndexError, TypeError):
                radr = None
        out = presence_outcome(radr)
        by_tier[tier]['n'] += 1
        by_tier[tier][out] += 1
        if tier in PRESENCE_SET_TIERS:
            detail.append({'s': row['s'], 'tier': tier, 'rank': row.get('rank'),
                           'ret': r(ret, 2) if ret is not None else None,
                           'retAdr': r(radr, 2) if radr is not None else None, 'outcome': out})
    counts = _empty_outcome_counts()
    n_set = 0
    for t in PRESENCE_SET_TIERS:
        n_set += by_tier[t]['n']
        for k in counts:
            counts[k] += by_tier[t][k]
    scored = n_set - counts['noData']
    detail.sort(key=lambda d: (d['rank'] is None, d['rank'] if d['rank'] is not None else 0, d['s']))
    return {
        'presentSetRows': n_set,
        'scored': scored,
        'counts': counts,
        'hitRate': r(counts['PRESENCE_HIT'] / scored, 3) if scored else None,
        'falseRate': r(counts['PRESENCE_FALSE'] / scored, 3) if scored else None,
        'byTier': by_tier,
        'rows': detail,
    }


def summarize_presence(session_results: list) -> dict:
    """meta.summary.presence: totals over the audited sessions that had a presence archive for T-1."""
    scored = [x['presenceScore'] for x in session_results if (x.get('presenceScore') or {}).get('status') == 'SCORED']
    skipped = [x['date'] for x in session_results if (x.get('presenceScore') or {}).get('status') != 'SCORED']
    counts = _empty_outcome_counts()
    rows_shown = set_rows = scored_rows = movers = caught = 0
    for ps in scored:
        rows_shown += ps['rowsShown']
        set_rows += ps['presentSetRows']
        scored_rows += ps['scored']
        movers += ps['movers']
        caught += ps['moversCaught']
        for k in counts:
            counts[k] += ps['counts'][k]
    return {
        'sessionsScored': len(scored),
        'sessionsWithoutPresenceArchive': skipped,
        'rowsShown': rows_shown,
        'moversCaught': caught,
        'movers': movers,
        'precision': r(caught / rows_shown, 4) if rows_shown else None,
        'recall': r(caught / movers, 4) if movers else None,
        'presentSetRows': set_rows,
        'counts': counts,
        'hitRate': r(counts['PRESENCE_HIT'] / scored_rows, 3) if scored_rows else None,
        'falseRate': r(counts['PRESENCE_FALSE'] / scored_rows, 3) if scored_rows else None,
        'definitions': {
            'precision': 'movers caught (gated movers whose bucket is PRESENCE_HIT) / presence rows shown (PRESENT + IGNITED + BUILDING in the T-1 archive)',
            'recall': 'movers caught / qualifying movers that session',
            'counts': 'yesterday PRESENT + IGNITED rows by raw return in ADR: HIT >= +1.75, FALSE <= -1, MISS |ret| < 1, OTHER between',
        },
    }


def write_presence_hindcast(presence_path: str, session_results: list) -> str:
    """Read-modify-write of presence.json -> hindcast ONLY. Returns 'written ...' or 'skipped: reason'.
    The block describes how the list archived for the session before presence.json's session did on presence.json's session."""
    try:
        with open(presence_path, encoding='utf-8') as fh:
            doc = json.load(fh)
    except (OSError, ValueError):
        return 'skipped: presence.json missing or unreadable'
    if not isinstance(doc, dict):
        return 'skipped: presence.json is not an object'
    t_sess = doc.get('session')
    res = next((x for x in session_results if x.get('date') == t_sess), None)
    if res is None or not res.get('presenceScore'):
        return f'skipped: presence.json session {t_sess} is not among the audited sessions'
    ps = res['presenceScore']
    block = {
        'status': ps['status'],
        'asOf': t_sess,
        'listSession': ps.get('listSession'),
        'generated': W.now_iso(),
        'source': 'web/tools/top_movers_audit.py',
    }
    if ps['status'] == 'SCORED':
        for k in ('presentSetRows', 'scored', 'counts', 'hitRate', 'falseRate', 'rowsShown', 'movers', 'moversCaught', 'precision', 'recall', 'byTier', 'rows'):
            block[k] = ps[k]
    else:
        block['note'] = ps.get('note')
    doc['hindcast'] = block
    W.write_json(presence_path, doc)
    return f"written (asOf {t_sess}, status {ps['status']})"


def audit_session(
    session_idx: int,
    ctx,
    feeds: dict,
    archive_dir: str = ARCHIVE_DIR,
    lp_cache_by_date: Optional[dict] = None,
) -> dict:
    """Audit all top movers on session_idx."""
    cur_date = ctx.dates[session_idx]
    prev_date = ctx.dates[session_idx - 1] if session_idx > 0 else None

    # Wave themes on today
    wave_themes = get_wave_themes(session_idx, ctx)

    # Qualifying top movers
    qualifying_movers = []
    for s, sd in ctx.S.items():
        ok, stats = check_anti_operator_gates(sd, session_idx, ctx)
        if ok:
            qualifying_movers.append((s, sd, stats))

    # Rank descending by ret_adr
    qualifying_movers.sort(key=lambda item: -item[2]['ret_adr'])

    # T-1 candidate archive / cache
    t1_candidates = None
    t1_presence = None
    presence_rows = None
    presence_score = {'status': 'NO_PRIOR_SESSION', 'listSession': prev_date, 'note': 'no T-1 session in loaded history'}
    if prev_date:
        arc = load_candidate_archive(prev_date, archive_dir)
        if arc and arc.get('all'):
            t1_candidates = set(arc['all'])
        elif lp_cache_by_date and prev_date in lp_cache_by_date:
            # Use recomputed snipes candidates from cache
            t1_candidates = lp_cache_by_date[prev_date].get('snp_cands', set())
        if arc is None:
            presence_score = {'status': 'NO_ARCHIVE', 'listSession': prev_date, 'note': f'no candidate archive for {prev_date}'}
        elif not isinstance(arc.get('presence'), list):
            presence_score = {'status': 'NO_PRESENCE_KEY', 'listSession': prev_date,
                              'note': arc.get('presenceNote') or f'archive for {prev_date} has no presence rows'}
        else:
            presence_rows = arc['presence']
            t1_presence = {x['s']: x for x in presence_rows if isinstance(x, dict) and x.get('s') and x.get('tier') in PRESENCE_SHOWN_TIERS}

    lp_cache_prev = (lp_cache_by_date or {}).get(prev_date, {}) if prev_date else {}

    movers_out = []
    for s, sd, stats in qualifying_movers:
        catalysts = join_catalysts(s, session_idx, ctx, feeds, wave_themes)
        hindcast = hindcast_top_mover(
            s,
            session_idx,
            ctx,
            feeds,
            t1_candidates,
            lp_cache_prev.get('panel'),
            lp_cache_prev,
            t1_presence=t1_presence,
        )

        b_bar = sd.bars[session_idx]
        turn_today = r(b_bar.turn, 1) if b_bar and b_bar.turn is not None else None
        sub_name = (ctx.tax.get(s) or {}).get('sub')

        movers_out.append({
            'symbol': s,
            'ret': stats['ret_pct'],
            'adr': stats['adr_pct'],
            'ret_adr': stats['ret_adr'],
            'turnover_lacs': turn_today,
            'med_turnover_cr': r(stats['med_turnover_lacs'] / 100.0, 2) if stats['med_turnover_lacs'] else None,
            'med_trades': stats['med_trades'],
            'wick_noise': stats['wick_noise'],
            'circuit_count_60d': stats['circuit_count_60d'],
            'sub': sub_name,
            'catalysts': catalysts,
            'hindcast': hindcast,
        })

    if presence_rows is not None:
        caught = sum(1 for m in movers_out if m['hindcast']['bucket'] == 'PRESENCE_HIT')
        shown = len(t1_presence)
        presence_score = {
            'status': 'SCORED',
            'listSession': prev_date,
            'rowsShown': shown,
            'movers': len(movers_out),
            'moversCaught': caught,
            'precision': r(caught / shown, 4) if shown else None,
            'recall': r(caught / len(movers_out), 4) if movers_out else None,
            **score_presence_list(presence_rows, session_idx, ctx),
        }

    return {
        'date': cur_date,
        'movers_count': len(movers_out),
        'presenceScore': presence_score,
        'movers': movers_out,
    }


def run_audit(
    upto: Optional[str] = None,
    num_sessions: int = 11,
    out_path: str = OUT_PATH,
    archive_dir: str = ARCHIVE_DIR,
    write: bool = True,
    presence_path: str = PRESENCE_PATH,
    presence_archive_dir: str = PRESENCE_ARCHIVE_DIR,
) -> dict:
    """Run top movers audit across `num_sessions` sessions ending at `upto`.
    write=False writes nothing: no audit json, no candidate archive, no presence.json hindcast."""
    t0 = time.time()
    ctx = W.load_ctx(upto=upto, sessions=max(150, num_sessions + 50))
    latest_session = ctx.session

    # Step 1: Candidate Archive for today's session
    if write:
        archive_current_disk_if_matching(latest_session, archive_dir, presence_path, presence_archive_dir)

    # Step 2: Load feeds
    feeds = load_feeds(FEEDS_DIR)

    # Step 3: Identify session range to audit
    start_idx = max(1, ctx.N - num_sessions)
    session_indices = list(range(start_idx, ctx.N))
    audited_dates = [ctx.dates[k] for k in session_indices]

    # Step 4: Precompute LP cache for all needed T-1 dates
    needed_t1_dates = {ctx.dates[k - 1] for k in session_indices if k > 0}
    lp_cache_by_date = {}
    for d in needed_t1_dates:
        lp_cache_by_date[d] = precompute_lp_cache_for_session(d)

    # Step 5: Audit sessions
    session_results = []
    bucket_counts: dict[str, int] = {b: 0 for b in HINDCAST_BUCKETS}
    miss_reason_counts: dict[str, int] = {}
    catalyst_type_counts: dict[str, int] = {}
    movers_by_session: dict[str, int] = {}
    total_movers = 0

    for k in reversed(session_indices):
        res = audit_session(k, ctx, feeds, archive_dir, lp_cache_by_date)
        session_results.append(res)
        d_str = res['date']
        cnt = res['movers_count']
        movers_by_session[d_str] = cnt
        total_movers += cnt

        for m in res['movers']:
            # Track catalysts
            for cat in m['catalysts']:
                c_type = cat['type']
                catalyst_type_counts[c_type] = catalyst_type_counts.get(c_type, 0) + 1

            # Track hindcast bucket
            b_name = m['hindcast']['bucket']
            bucket_counts[b_name] = bucket_counts.get(b_name, 0) + 1

            # Track miss reasons if not caught
            if b_name not in ('CAUGHT_ON_T_MINUS_1', 'PRESENCE_HIT'):
                if b_name == 'OVERNIGHT_FILING':
                    miss_reason_counts['Overnight Filing (after T-1 close, before the open; unpredictable from T-1 chart)'] = (
                        miss_reason_counts.get('Overnight Filing (after T-1 close, before the open; unpredictable from T-1 chart)', 0) + 1
                    )
                elif b_name == 'INTRADAY_FILING':
                    miss_reason_counts['Intraday Filing (filed during the session; unpredictable from T-1 chart)'] = (
                        miss_reason_counts.get('Intraday Filing (filed during the session; unpredictable from T-1 chart)', 0) + 1
                    )
                elif b_name == 'MISSED_DEEP_RUBBER_BAND':
                    miss_reason_counts['Deep Pullback / Consecutive Down Days into Support'] = (
                        miss_reason_counts.get('Deep Pullback / Consecutive Down Days into Support', 0) + 1
                    )
                elif b_name == 'MISSED_SILENT_ACCUM_COIL':
                    miss_reason_counts['Silent Accumulation Coil with sub-70 RS63'] = (
                        miss_reason_counts.get('Silent Accumulation Coil with sub-70 RS63', 0) + 1
                    )
                elif b_name == 'MISSED_NEAR_THRESHOLD':
                    gate_lbl = f"Missed gate '{m['hindcast'].get('miss_gate')}' by < 10%"
                    miss_reason_counts[gate_lbl] = miss_reason_counts.get(gate_lbl, 0) + 1
                else:
                    miss_reason_counts['Sub-70 RS63 or Trend Chop (OTHER_UNCLASSIFIED)'] = (
                        miss_reason_counts.get('Sub-70 RS63 or Trend Chop (OTHER_UNCLASSIFIED)', 0) + 1
                    )

    # Backward-compatible alias: OVERNIGHT_NEWS_SHOCK = OVERNIGHT_FILING + INTRADAY_FILING (not a separate bucket: do not add it to the others)
    for legacy, parts in LEGACY_BUCKET_ALIASES.items():
        bucket_counts[legacy] = sum(bucket_counts.get(b, 0) for b in parts)

    # Sort top miss reasons
    top_misses = [
        {'reason': r_text, 'count': c_val}
        for r_text, c_val in sorted(miss_reason_counts.items(), key=lambda kv: -kv[1])[:3]
    ]

    doc = {
        'meta': {
            'session': latest_session,
            'generated': W.now_iso(),
            'schema': SCHEMA,
            'status': 'UNTESTED - every filter and threshold is a PROVISIONAL constant in web/tools/top_movers_audit.py',
            'sessions_audited': len(session_results),
            'date_range': [audited_dates[0], audited_dates[-1]],
            'anti_operator_gates': {
                'min_med_turnover_lacs': MIN_MED_TURNOVER_LACS,
                'min_med_trades': MIN_MED_TRADES,
                'circuit_max_60d': CIRCUIT_MAX_60D,
                'wick_noise_ceiling': WICK_NOISE_CEILING,
                'min_ret_pct': MIN_RET_PCT,
                'min_ret_adr': MIN_RET_ADR,
            },
            'summary': {
                'total_movers': total_movers,
                'movers_by_session': movers_by_session,
                'by_bucket': bucket_counts,
                'by_catalyst': catalyst_type_counts,
                'top_3_miss_reasons': top_misses,
                'bucket_aliases': {k: list(v) for k, v in LEGACY_BUCKET_ALIASES.items()},
                'presence': summarize_presence(session_results),
            },
        },
        'sessions': session_results,
    }

    size = 0
    presence_hindcast = 'skipped: write=False'
    if write:
        size = W.write_json(out_path, doc, indent=2)
        presence_hindcast = write_presence_hindcast(presence_path, session_results)

    return {
        'doc': doc,
        'size': size,
        'seconds': round(time.time() - t0, 2),
        'total_movers': total_movers,
        'movers_by_session': movers_by_session,
        'by_bucket': bucket_counts,
        'top_3_miss_reasons': top_misses,
        'presence_hindcast': presence_hindcast,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Daily Top Movers Scanner, Catalyst Attribution & T-1 Hindcast')
    ap.add_argument('--session', help='YYYY-MM-DD as-of session (default: latest)')
    ap.add_argument('--sessions', type=int, default=11, help='Number of historical sessions to audit (default: 11)')
    ap.add_argument('--out', default=OUT_PATH, help='Output path for top_movers_audit.json')
    ap.add_argument('--archive-dir', default=ARCHIVE_DIR, help='Directory for candidate archive')
    ap.add_argument('--presence', '--presence-path', dest='presence', default=PRESENCE_PATH,
                    help='presence.json to archive from and write the hindcast block into')
    ap.add_argument('--presence-archive-dir', default=PRESENCE_ARCHIVE_DIR, help='fallback dir holding presence_<session>.json')
    ap.add_argument('--no-write', action='store_true', help='Do not write JSON outputs')
    a = ap.parse_args(argv)

    res = run_audit(
        upto=a.session,
        num_sessions=a.sessions,
        out_path=a.out,
        archive_dir=a.archive_dir,
        write=not a.no_write,
        presence_path=a.presence,
        presence_archive_dir=a.presence_archive_dir,
    )

    doc = res['doc']
    meta = doc['meta']
    summ = meta['summary']

    print(f"Top Movers Audit completed in {res['seconds']}s (audited {meta['sessions_audited']} sessions: {meta['date_range'][0]} to {meta['date_range'][1]}):")
    print(f"Total qualifying top movers: {res['total_movers']}")
    print("Movers per session:")
    for d, cnt in reversed(list(summ['movers_by_session'].items())):
        print(f"  {d}: {cnt} movers")
    print("Hindcast Bucket Distribution:")
    for b, cnt in summ['by_bucket'].items():
        alias = "  [alias: " + " + ".join(LEGACY_BUCKET_ALIASES[b]) + ", not additional]" if b in LEGACY_BUCKET_ALIASES else ""
        print(f"  {b:26s} {cnt:3d} ({cnt * 100.0 / res['total_movers'] if res['total_movers'] else 0:4.1f}%){alias}")
    ps = summ['presence']
    print(f"Presence hindcast: {ps['sessionsScored']} session(s) scored, without archive: {ps['sessionsWithoutPresenceArchive']}")
    if ps['sessionsScored']:
        print(f"  rows shown {ps['rowsShown']}, movers caught {ps['moversCaught']} of {ps['movers']} (precision {ps['precision']}, recall {ps['recall']})")
        print(f"  yesterday PRESENT+IGNITED rows ({ps['presentSetRows']}): {ps['counts']}")
    print("Top 3 Miss Reasons:")
    for i, tm in enumerate(summ['top_3_miss_reasons'], 1):
        print(f"  {i}. {tm['reason']} (count: {tm['count']})")
    if not a.no_write:
        print(f"Output saved to {a.out} ({res['size'] / 1e3:.1f} KB); presence.json hindcast: {res['presence_hindcast']}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
