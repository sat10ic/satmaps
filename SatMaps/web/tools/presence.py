"""Presence engine: rank the liquid universe by the day's smart-money signature (spec design/PRESENCE_ENGINE_SPEC_2026-10-28.md s2, s3, s9.1).

  web/public/data/presence.json   {session, status, regime, rows[], counts, hindcast: null, _meta}

THE SCORE (all constants PROVISIONAL, untested, registered UNTESTED as presence_score / presence_exception_count):
  exceptions   how many of 10 existing metrics sit at an "unusual" level today (dvz, tz, LS, DCR, volumeZ, pocket pivot, return vs ADR, RS21,
               NR7 / inside day, 3-day coil). The primary term (s9.1): the metrics already existed, nothing stacked them.
  score        0.5 x effectiveExceptionCount/10 (dvz / volumeZ / retAdr capped at 2, the family cap of attention.ts) + 0.25 x mean(clip(dvz,0,4)/4, clip(tz,0,4)/4) + 0.10 x clip(LS,0,2)/2 + 0.15 x g(DCR)
               + 0.05 x persist/5 + catalyst boosts (results board meeting in the next 1-3 sessions +0.15, a filing today +0.10: boost, never veto).
               The displayed score is min(1.0, raw) (the UI assumes [0, 1]); parts.rawScore keeps the unclamped value and breaks ties.
  catalysts    A results board meeting counts when its intimation was public before the next session's open (in_play.board_meetings: filings with a
               timestamp at or after that open are not read), meeting within the next 1-3 sessions; the row carries meetingDate and intimated.
               Stack chips (never score): pocket pivot, volume z, >= 2 sub-industry peers, in_play INSTITUTION_BUY / PROMOTER_BUY / INSIDER_BUY /
               FNO_LONG_BUILDUP / CLUSTER_ACCUM / NEW_52W_HIGH, RS21 >= 80. Boosts come from RESULTS_AFTER / ORDER_WIN filings only.
  tiers        PRESENT = top 2% of the eligible universe by score (min 20, max 40 names); IGNITED = a PRESENT name already up >= 2 ADR today;
               BUILDING = persist >= 3 and top 10% (or inside a results window, see BUILDING_WINDOW_SESSIONS); everything else is NOISE (counted, not written).
  hard rejects BE/BZ series, >= 3 circuit-locked sessions in 60, median 20d turnover < Rs 1 Cr (thin names under Rs 5 Cr carry a capacityNote), wickNoise >= 0.78 or not computable (WICK_NOISE_MISSING), no usable return (a corporate-action
               scale break), and a DISTRIBUTION class today. A DISTRIBUTION name that would otherwise stand out is still WRITTEN as a negative-evidence
               row (tier NOISE, chips [DISTRIBUTION], no entry, no stop).
  auction      RB_AUCTION_FIX: an F&O stock on or after 2026-08-03 closes through an auction, so its LS is None (the 'ls' exception cannot fire, the LS score
               term adds 0, 'price lifted into the close' is never said). The row carries auctionClose true + auctionNote (the UI hover) and parts.ls_auction
               (the separate (CLOSE-AVG_PRICE)/ADR). It is never mixed with pre-switch LS. HEAVY_DELIVERY_UP and the other classes that do not need LS are unchanged.
  lane         PRESENCE. Evidence UNTESTED on every row. This module never gives an action signal, never changes snipes, the registry gate or any size veto.

INPUTS (reused, not copied): w4c_common.load_ctx (bars, ADR, footprint via cluster_radar.StockData over footprint.py), features.stock_features +
rs_quality.build (or a features.json document when it is for the session), in_play.build / in_play.json (catalysts filed today + the results
board-meeting calendar, in_play.board_meetings), regime.compute_regime, top_movers_audit constants (circuit and wick-noise gates).
Everything is as-of the session: a past session is replayed from one loaded ctx (build(session=..., ctx=...)); nothing after the session is read.

Run (from SatMaps):  <python> web/tools/presence.py [--session YYYY-MM-DD] [--out PATH] [--no-write]
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
from auction import AUCTION_NOTE   # noqa: E402  RB_AUCTION_FIX: "close is an auction price since 3 Aug 2026; late-session read unavailable"
WEB = os.path.dirname(HERE)
DATA_DIR = os.path.join(WEB, 'public', 'data')
OUT = os.path.join(DATA_DIR, 'presence.json')
FEATURES_PATH = os.path.join(DATA_DIR, 'features.json')
IN_PLAY_PATH = os.path.join(DATA_DIR, 'in_play.json')
BUILDER = 'web/tools/presence.py'
SCHEMA = 1
LOAD_SESSIONS = 330        # features need 250 (round-trip / burst) + 20 + 45 (ADR) + EMA warm-up; same as features.LOAD_SESSIONS

# ---------------------------------------------------------------- PROVISIONAL constants - untested
EXC_DVZ = 2.0              # PROVISIONAL - untested: delivery z at or above
EXC_TZ = 1.5               # PROVISIONAL - untested: ticket (trades) z at or above
EXC_LS = 0.5               # PROVISIONAL - untested: late-session lift (ADR units) at or above
EXC_DCR = 0.85             # PROVISIONAL - untested: close position in the day's range at or above
EXC_VOLZ = 2.0             # PROVISIONAL - untested: volume z at or above
EXC_RET_ADR = 1.5          # PROVISIONAL - untested: return of at least this many ADR
EXC_RS21 = 90.0            # PROVISIONAL - untested: 21-session RS percentile at or above
EXC_COIL = 1.1             # PROVISIONAL - untested: 3-day span in ADR units at or below
W_EXC, W_Z, W_LS, W_DCR, W_PERSIST = 0.50, 0.25, 0.10, 0.15, 0.05      # PROVISIONAL - untested: score weights
EXC_N = 10                 # the number of exception flags the first term divides by
Z_CAP = 4.0                # PROVISIONAL - untested: z-scores clip to [0, 4] / 4
LS_CAP = 2.0               # PROVISIONAL - untested: late lift clips to [0, 2] / 2
DCR_LO, DCR_HI = 0.4, 0.9  # PROVISIONAL - untested: g(DCR) maps [0.4, 0.9] onto [0, 1]
PERSIST_N, PERSIST_DVZ, PERSIST_DCR = 5, 1.0, 0.55     # PROVISIONAL - untested: last 5 sessions with dvz >= 1 and DCR >= 0.55
BOOST_RESULTS = 0.15       # PROVISIONAL - untested: results board meeting in the next 1-3 sessions
BOOST_FILED = 0.10         # PROVISIONAL - untested: a catalyst filed today (in_play)
FILED_TYPES = ('RESULTS_AFTER', 'ORDER_WIN')           # PROVISIONAL - untested: in_play catalysts that are FILINGS (the rest feed the stack)
WINDOW_SESSIONS = 3        # results board meeting in the next 1..3 sessions (in_play.EVENT_AHEAD_SESSIONS)
MIN_MDVT_CR = 1.0          # PROVISIONAL - untested: visibility floor, Rs Cr median 20d turnover. Spec s9.2b: ONE floor of Rs 1 Cr (= the liquid universe floor), capacity is a LABEL.
                           # The brief said Rs 5 Cr (spec s2.2), but HILINFRA (an acceptance fixture) has a 20d median of Rs 1.32 Cr, so Rs 5 Cr makes the fixture impossible.
THIN_CR = 5.0              # PROVISIONAL - untested: below this median turnover a row carries a capacityNote (thin), it is not rejected
PRESENT_PCT, PRESENT_MIN, PRESENT_MAX = 0.02, 20, 40   # PROVISIONAL - untested: top 2% of the eligible universe, between 20 and 40 names
BUILDING_PCT, BUILDING_PERSIST = 0.10, 3               # PROVISIONAL - untested: persist >= 3 and top 10%
BUILDING_WINDOW_SESSIONS = 3   # PROVISIONAL - untested (DEVIATION from the brief, see _tier): a results window <= this also qualifies for BUILDING inside the top 10%
IGNITED_RET_ADR = 2.0      # PROVISIONAL - untested: ret >= 2 x ADR on a PRESENT name = IGNITED
NEG_MIN_EXC, NEG_MAX_ROWS = 2, 10     # PROVISIONAL - untested: DISTRIBUTION names written as negative evidence: at least this many exception flags, at most this many rows
ENTRY_TICK = 0.05          # buy-stop = today's high + this (spec s3.3, brief)
WIDE_STOP_ADR = 2.5        # stop distance above this many ADR is noted "wide"
STACK_VOLZ, STACK_RS21, STACK_PEERS, STACK_PEER_DVZ = 2.0, 80.0, 2, 1.0   # PROVISIONAL - untested
STACK_CONFIRMED = 2        # >= 2 stack items = "confirmed"; 0 = direction unknown
LIQ_TIERS = ((50.0, 'ge50cr'), (20.0, 'ge20cr'), (THIN_CR, 'ge5cr'), (MIN_MDVT_CR, 'ge1cr'))
CLASS_ACC = ('ACCUMULATION', 'HEAVY_DELIVERY_UP')      # Job A adds HEAVY_DELIVERY_UP to footprint.py: it reads like ACCUMULATION here
STATUS = ('UNTESTED - PROVISIONAL constants in web/tools/presence.py; a candidate generator with a tilt, not a buy list; '
          'never an action signal; the forward ledger and hindcast decide whether any cell is real')
EXC_LABELS = ('dvz', 'tz', 'ls', 'dcr', 'volumeZ', 'pocketPivot', 'retAdr', 'rs21', 'compression', 'coil')
FLAG_FAMILY = ('dvz', 'volumeZ', 'retAdr')   # correlated volume/delivery/return family (attention.ts / DPC 7)
MAX_PER_FAMILY = 4                           # correlated-family cap for top-N PRESENT ranking


def effective_flags(exceptions: list) -> int:
    """Effective exception count capping correlated volume/delivery/return flags at 2 (attention.ts effectiveFlags)."""
    u = set(exceptions or [])
    fam = sum(1 for k in FLAG_FAMILY if k in u)
    return len(u) - fam + min(2, fam)


def compute_tells(strip, today, feat, micro=None) -> tuple[list[str], list[str]]:
    """(sequence tags, micro-tell chips) (RB_PRESENCE_V2). Sequence tags are computed here from the strip. The micro-tells are NOT re-implemented here:
    `micro` is structure.py's own result for this stock today (structure_micro), so T1b / T3 have exactly one implementation."""
    seq_tags = []
    f, t = feat or {}, today or {}

    # 1. QUIET_COIL
    coil = _num(f.get('coil3Adr'))
    ret = _num(t.get('ret'))
    adr = _num(f.get('adrPct'))
    is_tight = (coil is not None and coil <= EXC_COIL) or f.get('nr7') is True or f.get('insideDay') is True
    is_quiet = (ret is None or (adr is not None and adr > 0 and abs(ret) < 1.5 * adr))
    if is_tight and is_quiet:
        seq_tags.append('QUIET_COIL')

    # 2. POST_WASH_ABSORB
    past = strip[:-1] if len(strip) > 1 else []
    wash = False
    for p in past[-3:]:
        p_ret = _num(p.get('ret'))
        p_dcr = _num(p.get('dcr'))
        p_cls = p.get('cls')
        if p_cls == 'DISTRIBUTION' or (p_ret is not None and p_ret < -1.5) or (p_dcr is not None and p_dcr <= 0.35):
            wash = True
            break
    t_cls = t.get('cls')
    dvz = _num(t.get('dvz'))
    dcr = _num(t.get('dcr'))
    absorbed = (t_cls in CLASS_ACC or t_cls == 'ABSORPTION') or (dvz is not None and dvz >= 1.0 and dcr is not None and dcr >= 0.55)
    if wash and absorbed:
        seq_tags.append('POST_WASH_ABSORB')

    # 3. DISTRIB_STREAK
    d_count = 0
    for p in strip[-5:]:
        p_cls = p.get('cls')
        p_dvz = _num(p.get('dvz'))
        p_dcr = _num(p.get('dcr'))
        if p_cls in ('DISTRIBUTION', 'CHURN') or (p_dvz is not None and p_dvz >= 1.0 and p_dcr is not None and p_dcr <= 0.40):
            d_count += 1
    if d_count >= 2:
        seq_tags.append('DISTRIB_STREAK')

    return seq_tags, micro_tell_chips(micro)


MICRO_CHIPS = (('t1b', 'T1B_NAV_FIX_POST_RMS_SWEEP'), ('t3_kyle', 'T3_KYLE_INVERSE'))   # structure.py detector key -> chip name


def structure_micro(STR, H, t) -> dict:
    """structure.py's micro-tells for one stock at session index t: {'t1b': bool|None, 't3_kyle': bool|None}. None = not evaluable (auction-close row,
    no LAST_PRICE, missing inputs). Calls structure.t1b_nav_fix_post_rms_sweep_at / t3_kyle_inverse_at; nothing is copied here."""
    out = {}
    for key, fn in (('t1b', STR.t1b_nav_fix_post_rms_sweep_at), ('t3_kyle', STR.t3_kyle_inverse_at)):
        try:
            res = fn(H, t)
        except Exception:   # noqa: BLE001  one bad series never stops the build; the tell is then not evaluated
            res = None
        out[key] = None if res is None else bool(res.get('fired'))
    return out


def micro_tell_chips(micro) -> list:
    """Chip names of the micro-tells that structure.py fired today (None / missing = nothing shown)."""
    m = micro or {}
    return [name for key, name in MICRO_CHIPS if m.get(key) is True]



# ---------------------------------------------------------------- small helpers
def r(x, nd=3):
    if x is None: return None
    try:
        if math.isnan(x) or math.isinf(x): return None
    except TypeError:
        return None
    return round(float(x), nd)


def _num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) and not math.isnan(x) else None


def _clip(x, lo, hi):
    return max(lo, min(hi, x))


def z_part(z):
    """clip(z, 0, 4) / 4; a missing z contributes 0 (never an invented value)."""
    z = _num(z)
    return 0.0 if z is None else _clip(z, 0.0, Z_CAP) / Z_CAP


def g_dcr(dcr):
    """Close position mapped [0.4, 0.9] -> [0, 1], clipped."""
    dcr = _num(dcr)
    return 0.0 if dcr is None else _clip((dcr - DCR_LO) / (DCR_HI - DCR_LO), 0.0, 1.0)


def _fmt_day(d):
    try:
        return dt.date.fromisoformat(d[:10]).strftime('%d-%b')
    except (ValueError, TypeError):
        return str(d)


def liq_tier(mdvt_cr):
    for floor, name in LIQ_TIERS:
        if mdvt_cr is not None and mdvt_cr >= floor: return name
    return 'lt1cr'


# ---------------------------------------------------------------- pure scoring
def exception_flags(today, feat) -> list:
    """The exception labels true today. `today` = the strip row (dvz, tz, ls, dcr, ret); `feat` = the features.json entry. A missing input never fires a flag."""
    f, t = feat or {}, today or {}
    out = []
    def has(v, op, th):
        v = _num(v)
        return v is not None and (v >= th if op == 'ge' else v <= th)
    if has(t.get('dvz'), 'ge', EXC_DVZ): out.append('dvz')
    if has(t.get('tz'), 'ge', EXC_TZ): out.append('tz')
    if has(t.get('ls'), 'ge', EXC_LS): out.append('ls')
    if has(t.get('dcr'), 'ge', EXC_DCR): out.append('dcr')
    if has(f.get('volumeZ'), 'ge', EXC_VOLZ): out.append('volumeZ')
    if f.get('pocketPivot') is True: out.append('pocketPivot')
    ret, adr = _num(t.get('ret')), _num(f.get('adrPct'))
    if ret is not None and adr is not None and adr > 0 and ret >= EXC_RET_ADR * adr: out.append('retAdr')
    if has(f.get('rs21'), 'ge', EXC_RS21): out.append('rs21')
    if f.get('nr7') is True or f.get('insideDay') is True: out.append('compression')
    if has(f.get('coil3Adr'), 'le', EXC_COIL): out.append('coil')
    return out


def persist_count(strip) -> int:
    """Sessions among the last PERSIST_N (today included) with dvz >= 1 and DCR >= 0.55."""
    n = 0
    for x in (strip or [])[-PERSIST_N:]:
        dvz, dcr = _num(x.get('dvz')), _num(x.get('dcr'))
        if dvz is not None and dcr is not None and dvz >= PERSIST_DVZ and dcr >= PERSIST_DCR: n += 1
    return n


def catalyst_window(event, cats):
    """(key, text, boost). event = in_play eventsAhead entry or None; cats = list of in_play catalyst dicts for the name.
    Results board meeting in the next 1-3 sessions -> results_in_<k> (+0.15); a filing today (RESULTS_AFTER / ORDER_WIN) -> filed_today (+0.10);
    both add. A boost, never a veto. Key precedence: results_in_k, then filed_today, then none."""
    keys, bits, boost = [], [], 0.0
    k = _num((event or {}).get('sessionsAhead'))
    if event and k is not None and 1 <= k <= WINDOW_SESSIONS:
        keys.append(f'results_in_{int(k)}')
        bits.append(f"results in {int(k)} session{'s' if k != 1 else ''} (meeting {_fmt_day(event.get('meetingDate'))}, intimated {_fmt_day(event.get('intimated'))})")
        boost += BOOST_RESULTS
    filed = [c for c in (cats or []) if c.get('type') in FILED_TYPES]
    if filed:
        keys.append('filed_today')
        names = {'RESULTS_AFTER': 'results filed', 'ORDER_WIN': 'order / capacity announcement filed'}
        bits.append(' and '.join(sorted({names[c['type']] for c in filed})) + ' ' + ('after the close' if any(c.get('when') == 'after the close' for c in filed) else 'today'))
        boost += BOOST_FILED
    return (keys[0] if keys else 'none'), ('; '.join(bits) or None), boost


def stack_items(feat, cats, peers_n) -> list:
    """Independent confirmations present today (spec s2.2 `stack`): pocket pivot, volume z >= 2, >= 2 sub-industry peers with dvz >= 1, bulk / block buy,
    insider / promoter buy, F&O OI build-up with price up, RS21 >= 80, plus the in_play CLUSTER_ACCUM / NEW_52W_HIGH catalysts. These never move the score (the boost is
    RESULTS_AFTER / ORDER_WIN only); they count in stackCount and show as chips."""
    f, out = feat or {}, []
    if f.get('pocketPivot') is True: out.append('pocketPivot')
    vz = _num(f.get('volumeZ'))
    if vz is not None and vz >= STACK_VOLZ: out.append(f'volumeZ {vz:.1f}')
    if peers_n is not None and peers_n >= STACK_PEERS: out.append(f'{peers_n} peers with delivery up')
    types = {c.get('type') for c in (cats or [])}
    if 'INSTITUTION_BUY' in types: out.append('a fund or insurer bought in a bulk/block deal')
    if types & {'PROMOTER_BUY', 'INSIDER_BUY', 'PLEDGE_RELEASE'}: out.append('promoter or insider bought shares')
    if 'FNO_LONG_BUILDUP' in types: out.append('F&O OI build-up')
    if 'CLUSTER_ACCUM' in types: out.append('its sector group is also being accumulated')
    if 'NEW_52W_HIGH' in types: out.append('new 52-week high on a buying day')
    rs = _num(f.get('rs21'))
    if rs is not None and rs >= STACK_RS21: out.append(f'RS21 {rs:.0f}')
    return out


def hard_reject(gates, today_class, ret) -> list:
    """Reasons a name is not eligible. DISTRIBUTION is returned like any other reason; the caller decides it is the one written as a negative row."""
    why = []
    if gates.get('seriesOk') is False: why.append('BE_BZ')
    if (gates.get('circuits60') or 0) >= _circuit_max(): why.append('CIRCUIT_LOCKED')
    m = _num(gates.get('mdvtCr'))
    if m is None or m < MIN_MDVT_CR: why.append('LIQUIDITY')
    wn = _num(gates.get('wickNoise'))
    if wn is None: why.append('WICK_NOISE_MISSING')          # not computable (< 16 valid bars): rejected, as top_movers_audit.check_anti_operator_gates does
    elif wn >= _wick_ceiling(): why.append('WICK_NOISE')
    if _num(ret) is None: why.append('NO_RETURN_OR_SCALE_BREAK')
    if today_class == 'DISTRIBUTION': why.append('DISTRIBUTION')
    return why


def _circuit_max():
    import top_movers_audit as TMA
    return TMA.CIRCUIT_MAX_60D


def _wick_ceiling():
    import top_movers_audit as TMA
    return TMA.WICK_NOISE_CEILING


def score_stock(sym, st, event=None, cats=None, peers_n=None) -> dict:
    """The scored record for one stock (no tier yet). `st` = dict(strip, feat, px, gates, sub)."""
    strip, feat = st.get('strip') or [], st.get('feat') or {}
    today = strip[-1] if strip else {}
    exc = exception_flags(today, feat)
    persist = persist_count(strip)
    key, ctext, boost = catalyst_window(event, cats)
    dvz, tz, ls, dcr = (_num(today.get(k)) for k in ('dvz', 'tz', 'ls', 'dcr'))
    eff_exc = effective_flags(exc)      # the correlated-family cap (dvz / volumeZ / retAdr count at most 2) is applied IN the score (DPC 7 / spec s10 (e))
    base = (W_EXC * eff_exc / EXC_N + W_Z * (z_part(dvz) + z_part(tz)) / 2.0 + W_LS * _clip(max(ls, 0.0) if ls is not None else 0.0, 0.0, LS_CAP) / LS_CAP
            + W_DCR * g_dcr(dcr) + W_PERSIST * persist / PERSIST_N)
    raw = base + boost
    rs63 = _num(feat.get('rs63'))
    is_weak_rs = rs63 is not None and rs63 < 50.0
    cls = today.get('cls')
    is_absorb = (cls in CLASS_ACC or cls == 'ABSORPTION') or (dvz is not None and dvz >= 1.0 and dcr is not None and dcr >= 0.55)
    reclaim_hypo = bool(is_weak_rs and is_absorb)
    return dict(s=sym, exceptions=exc, exceptionCount=len(exc), effectiveExceptionCount=eff_exc, flagFamilyCapped=bool(len(exc) > eff_exc),
                persist=persist, score=min(1.0, raw), rawScore=raw, scoreBase=base, boost=boost,
                catalystKey=key, catalystText=ctext, stack=stack_items(feat, cats, peers_n), cls=cls, auctionClose=bool(today.get('auctionClose')),
                sub=st.get('sub'), reclaim_hypothesis=reclaim_hypo)


def _tier_sets(eligible, max_per_family=MAX_PER_FAMILY):
    """(present, building_pool_scores): eligible = list of scored records. PRESENT = top max(min, min(max, ceil(2%))) by score (ties by symbol).
    Enforces correlated-family cap so one noisy industry/family cannot flood top-N presence rows."""
    raw_order = sorted(eligible, key=lambda x: (-x['score'], -x['rawScore'], -x.get('effectiveExceptionCount', 0), x['s']))
    n = len(raw_order)
    n_present = int(_clip(math.ceil(PRESENT_PCT * n), PRESENT_MIN, PRESENT_MAX))
    n_present = min(n_present, n)
    n_top10 = min(n, math.ceil(BUILDING_PCT * n))

    present_selected, deferred = [], []
    fam_counts = collections.Counter()
    for rec in raw_order:
        fam = rec.get('sub')
        if len(present_selected) < n_present:
            if not fam or fam_counts[fam] < max_per_family:
                present_selected.append(rec)
                if fam: fam_counts[fam] += 1
            else:
                deferred.append(rec)
        else:
            deferred.append(rec)
    order = present_selected + deferred
    return order, n_present, n_top10


def _tier(rec, rank, n_present, n_top10, ret, adr):
    """PRESENT / IGNITED / BUILDING / NOISE. BUILDING also admits a results window (<= 3 sessions) inside the top 10%: a deviation from the brief
    (persist >= 3 and top 10%), made because spec s4.5-1 requires ONESOURCE (results in 1 session, 1 flag, no multi-day build) in PRESENT or BUILDING."""
    if rank <= n_present:
        ign = ret is not None and adr and ret >= IGNITED_RET_ADR * adr
        return 'IGNITED' if ign else 'PRESENT'
    if rank <= n_top10 and (rec['persist'] >= BUILDING_PERSIST or rec['catalystKey'].startswith('results_in_')):
        return 'BUILDING'
    return 'NOISE'


# ---------------------------------------------------------------- plain language
_DELIV = ((3.0, 'far above its normal'), (2.0, 'well above its normal'), (1.0, 'above its normal'))


def _word(z, table):
    for th, w in table:
        if z >= th: return w
    return None


def plain_sentence(session, rec, today, feat, tier, event_text=None) -> str:
    """One layman sentence from the chips. Delivery z is a z-score, not a multiple, so it is worded (far / well above normal), never "3.4x"."""
    try:
        day = dt.date.fromisoformat(session).strftime('%A')
    except ValueError:
        day = 'that session'
    dvz, tz, ls, dcr, ret = (_num(today.get(k)) for k in ('dvz', 'tz', 'ls', 'dcr', 'ret'))
    adr = _num((feat or {}).get('adrPct'))
    bits = []
    if dvz is not None and dvz >= 1.0: bits.append(f"delivery {_word(dvz, _DELIV)}")
    if tz is not None and tz >= 1.0: bits.append('order sizes larger than usual')
    if ls is not None and ls >= 0.5: bits.append('price lifted into the close')
    if dcr is not None and dcr >= 0.85: bits.append('closed near the high')
    elif dcr is not None and dcr >= 0.7: bits.append("closed in the upper part of the day's range")
    if ret is not None and adr and ret >= EXC_RET_ADR * adr: bits.append(f'up {ret:.1f}% on the day')
    if rec['persist'] >= 3: bits.append(f"{rec['persist']} of the last {PERSIST_N} days had above-normal delivery")
    if tier == 'NOISE' and rec.get('veto') == 'DISTRIBUTION':
        return (f"Unusual activity on {day}, but the footprint reads as selling (distribution): not a buy"
                + (f"; {event_text}" if event_text else '') + '.')
    if rec.get('reclaim_hypothesis'):
        lead = f'Reclaim try: weak stock bought on {day}'
    else:
        lead = f'Big buyers were here on {day}' if (dvz is not None and dvz >= 1.0) else f'Unusual activity on {day}'
    s = lead + (': ' + ', '.join(bits) if bits else '') + '.'
    if event_text: s += ' ' + event_text[0].upper() + event_text[1:] + '.'
    return s


def _event_plain(key, event, session=None):
    """'results due tomorrow' only when the meeting is the next calendar day; otherwise 'results due <Weekday>' from the meeting date."""
    if not key.startswith('results_in_') or not event: return None
    try:
        md = dt.date.fromisoformat(event['meetingDate'][:10])
        if session and md - dt.date.fromisoformat(session) == dt.timedelta(days=1): return 'results due tomorrow'
        return f"results due {md.strftime('%A')}"
    except (ValueError, TypeError, KeyError):
        return f"results due in {event.get('sessionsAhead')} sessions"



def _chips(rec, today, feat):
    c = []
    f, t = feat or {}, today or {}
    if rec['cls'] in CLASS_ACC: c.append('ACCUMULATION' if rec['cls'] == 'ACCUMULATION' else rec['cls'])
    elif rec['cls'] in ('ABSORPTION', 'DISTRIBUTION', 'CHURN'): c.append(rec['cls'])
    fx = lambda v, nd=2: 'n/a' if v is None else f'{v:.{nd}f}'
    lab = dict(dvz=f"delivery z {fx(t.get('dvz'))}", tz=f"tickets z {fx(t.get('tz'))}", ls=f"late lift {fx(t.get('ls'))}", dcr=f"closed {round((t.get('dcr') or 0) * 100)}% of range",
               volumeZ=f"volume z {fx(f.get('volumeZ'))}", pocketPivot='pocket pivot', retAdr=f"up {fx(t.get('ret'))}%", rs21=f"RS21 {fx(f.get('rs21'), 0)}",
               compression='NR7 / inside day', coil=f"3-day coil {fx(f.get('coil3Adr'))} ADR")
    for k in rec['exceptions']: c.append(lab[k])
    c.extend(x for x in rec['stack'] if not x.startswith(('pocketPivot', 'volumeZ', 'RS21')))      # those three already show as exception chips
    return c


# ---------------------------------------------------------------- build
def _peers(stocks) -> dict:
    """{sym: number of OTHER sub-industry peers with dvz >= 1 today} from the strips' last row. Uses the static taxonomy group, never a file that could
    be dated after the session."""
    by = collections.defaultdict(list)
    for s, st in stocks.items():
        sub = st.get('sub')
        if sub: by[sub].append(s)
    hot = {s for s, st in stocks.items() if st.get('strip') and (_num(st['strip'][-1].get('dvz')) or -9) >= STACK_PEER_DVZ}
    out = {}
    for sub, mem in by.items():
        n_hot = sum(1 for m in mem if m in hot)
        for m in mem: out[m] = n_hot - (1 if m in hot else 0)
    return out


def _circuit_count(sd, i):
    n = 0
    for k in range(max(0, i - 59), i + 1):
        b = sd.bars[k]
        if b is not None and b.h is not None and b.l is not None and b.h > 0 and b.h == b.l: n += 1
    return n


def _ctx_at(ctx, session):
    """ctx itself when `session` is its newest session, else a shallow copy re-pointed at that earlier session (i, session, liquid at that session).
    `dates` and `N` are truncated to the session (dates[:i+1]) so in_play.Cal sees dates[-1] == E exactly as in a native build.
    Reads at or before i only: this is how a past session is replayed from one loaded ctx."""
    if session is None or session == ctx.session: return ctx
    if session not in ctx.dates: raise RuntimeError(f'session {session} is not in the loaded sessions ({ctx.dates[0]} .. {ctx.dates[-1]})')
    import copy
    c = copy.copy(ctx)
    c.i = ctx.dates.index(session); c.session = session
    c.dates = list(ctx.dates[:c.i + 1]); c.N = c.i + 1      # as a native build sees them: in_play.Cal reads dates[-1] / dates[-2], rs_quality reads N
    c.liquid = sorted(s for s, sd in ctx.S.items() if sd.bars[c.i] is not None and sd.liq(c.i)[0])
    return c


def features_for(ctx):
    """features.stock_features for every liquid stock at ctx.i with the rs_quality percentiles: the body of features.build, on THIS ctx (no second load).
    ddr20Excess / ivol20 need the market series and are not used by the score, so mkt is None here (those two read None; every other field is as features.json)."""
    import features as FT
    import rs_quality
    rsq = rs_quality.build(ctx)['stocks']
    out = {}
    for s in ctx.liquid:
        sd = ctx.S[s]
        q = rsq.get(s) or {}
        out[s] = FT.stock_features(FT.hist_from_stock(sd), ctx.i, None, (q.get('rs5'), q.get('rs21'), q.get('rs63')), None, None, prep=sd.prep)
    return out


def _strip_row(dates, k, f):
    rd = lambda x: None if x is None or (isinstance(x, float) and not math.isfinite(x)) else round(x, 2)
    row = dict(d=dates[k], cls=f['class'], dvz=rd(f['dvz']), tz=rd(f['tz']), ls=rd(f['LS']), svz=rd(f['svz']), dcr=rd(f['DCR']), ret=rd(f['ret']))
    if f.get('auctionClose'): row.update(auctionClose=True, ls_auction=rd(f.get('ls_auction')))      # RB_AUCTION_FIX: ls is None on an auction-close day; ls_auction is its own key
    return row


def _dvwap_chip(bars, i) -> dict:
    """PRESENCE_DVWAP120 chip fields for one stock at session i (footprint.dvwap120_at). Context only; a failure keeps the row, with the reason."""
    import footprint as FP
    try:
        return FP.dvwap120_at(bars, i)
    except Exception as e:  # noqa: BLE001 - one bad stock must not drop the presence list
        return dict(dvwap120=None, close_vs_dvwap120_pct=None, deliv_accum_ratio_10_50=None, atr10_atr50_ratio=None, deliv_z_20d=None,
                    ticket_z_20d=None, graded_absorption_score=None, dvwap_chip_state=None, not_covered=[f'dvwap120 failed: {e}'])


def collect_inputs(ctx, features=None) -> dict:
    """Per-stock inputs at ctx.i for every liquid stock: last PERSIST_N footprint rows (same rounding as the footprint strips), features, today's
    high / low / close, and the gate inputs (median 20d turnover in Rs Cr, series ok, circuit-locked sessions in 60, wick noise)."""
    import structure as STR      # the one implementation of the micro-tells (T1b, T3 KYLE_INVERSE)
    i, dates = ctx.i, ctx.dates
    feats = features if features is not None else features_for(ctx)
    sinp = STR.Inputs(ctx, rs={}, with_rs=False)      # LAST_PRICE (T1b) and the feed rows public at the session, exactly as the structure step sees them
    stocks = {}
    for s in ctx.liquid:
        sd = ctx.S[s]; b = sd.bars[i]
        strip = [_strip_row(dates, k, sd.fp(k)) for k in range(max(0, i - PERSIST_N + 1), i + 1) if sd.bars[k] is not None]
        f = feats.get(s) or {}
        stocks[s] = dict(strip=strip, feat=f, px=dict(h=b.h, l=b.l, c=b.c),
                         gates=dict(mdvtCr=(sd.liq(i)[2] or 0) / 100.0, seriesOk=b.dq is not None, circuits60=_circuit_count(sd, i), wickNoise=f.get('wickNoise')),
                         sub=(ctx.tax.get(s) or {}).get('sub'), micro=structure_micro(STR, sinp.hist(s), i),
                         dvwap=_dvwap_chip(sd.bars, i))
    return dict(session=ctx.session, stocks=stocks)


def _regime(session, given=None):
    if given is not None: return given
    try:
        import regime as RGM
        rg = RGM.compute_regime(RGM.load_frames(session, refresh=False), upto=session)
        return dict(state=rg.get('state'), daysSinceFlush=rg.get('daysSinceFlush'), source='regime.compute_regime')
    except Exception as e:   # noqa: BLE001  never stop the build; say so
        return dict(state='UNKNOWN', daysSinceFlush=None, source=f'unavailable ({type(e).__name__})')


def _in_play_for(ctx, doc=None):
    """The in_play document for ctx's session: the supplied one, the on-disk in_play.json when it is for the session, else in_play.build(ctx)."""
    if doc is not None: return doc, 'injected'
    try:
        d = json.load(open(IN_PLAY_PATH, encoding='utf-8'))
        if (d.get('meta') or {}).get('session') == ctx.session: return d, 'web/public/data/in_play.json'
    except (OSError, ValueError):
        pass
    import in_play as IP
    return IP.build(ctx), 'in_play.build(ctx) as-of'


def evaluate(inputs, in_play, regime, session=None) -> dict:
    """Pure: inputs (collect_inputs shape) + in_play document + regime dict -> the presence document (without _meta). No file or ctx access."""
    session = session or inputs['session']
    stocks = inputs['stocks']
    cats = collections.defaultdict(list)
    for row in (in_play or {}).get('rows') or []:
        cats[row['s']].extend(row.get('catalysts') or [])
    events = {e['s']: e for e in (in_play or {}).get('eventsAhead') or []}
    peers = _peers(stocks)
    state = (regime or {}).get('state') or 'UNKNOWN'

    eligible, negatives, rejected, nobar = [], [], collections.Counter(), 0
    scored = {}
    for s, st in stocks.items():
        strip = st.get('strip') or []
        if not strip or strip[-1].get('d') != session:
            nobar += 1; continue
        today = strip[-1]
        rec = score_stock(s, st, events.get(s), cats.get(s), peers.get(s))
        why = hard_reject(st.get('gates') or {}, today.get('cls'), today.get('ret'))
        rec['reject'] = why
        scored[s] = rec
        if not why: eligible.append(rec)
        elif why == ['DISTRIBUTION']: negatives.append(rec)
        else:
            for w in why: rejected[w] += 1
    order, n_present, n_top10 = _tier_sets(eligible)

    rows, counts = [], collections.Counter()
    for rank, rec in enumerate(order, 1):
        st = stocks[rec['s']]; today = st['strip'][-1]; feat = st['feat']
        tier = _tier(rec, rank, n_present, n_top10, _num(today.get('ret')), _num(feat.get('adrPct')))
        counts[tier] += 1
        if tier == 'NOISE': continue
        rows.append(_row(session, rec, rank, tier, st, state, events.get(rec['s']), peers.get(rec['s'])))
    present_floor = order[n_present - 1]['score'] if order and n_present else None
    neg = [x for x in sorted(negatives, key=lambda x: (-x['score'], -x['rawScore'], x['s'])) if x['exceptionCount'] >= NEG_MIN_EXC][:NEG_MAX_ROWS]
    for rec in neg:
        rec['veto'] = 'DISTRIBUTION'
        rows.append(_row(session, rec, None, 'NOISE', stocks[rec['s']], state, events.get(rec['s']), peers.get(rec['s'])))
    tier_order = {'IGNITED': 0, 'PRESENT': 0, 'BUILDING': 1, 'NOISE': 2}
    rows.sort(key=lambda x: (tier_order[x['tier']], -x['score'], x['s']))
    rank_of = {x['s']: k for k, x in enumerate(order, 1)}
    tier_of = {x['s']: x['tier'] for x in rows}
    window = []
    for rec in order:
        if rec['catalystKey'].startswith('results_in_'):
            ev = events[rec['s']]; st = stocks[rec['s']]
            window.append(dict(s=rec['s'], sessionsAhead=ev.get('sessionsAhead'), meetingDate=ev.get('meetingDate'), intimated=ev.get('intimated'), score=r(rec['score']),
                               rank=rank_of[rec['s']], exceptionCount=rec['exceptionCount'], tier=tier_of.get(rec['s'], 'NOISE'),
                               mdvtCr=r((st.get('gates') or {}).get('mdvtCr'), 1), catalystWindow=rec['catalystText']))
    window.sort(key=lambda x: (x['sessionsAhead'], x['rank']))
    n_ign = counts.get('IGNITED', 0)
    cnt = dict(PRESENT=counts.get('PRESENT', 0) + n_ign, IGNITED=n_ign, BUILDING=counts.get('BUILDING', 0), NOISE=counts.get('NOISE', 0),
               negativeRows=len(neg), windowNames=len(window), eligible=len(eligible), universe=len(stocks), noBarToday=nobar,
               rejected=dict(rejected), distributionToday=len(negatives))
    return dict(schema=SCHEMA, session=session, status=STATUS,
                regime=dict(state=state, daysSinceFlush=(regime or {}).get('daysSinceFlush'), source=(regime or {}).get('source')),
                rows=rows, windowRows=window, counts=cnt, hindcast=None,
                params=dict(presentRule=f'top {PRESENT_PCT:.0%} of eligible by score, between {PRESENT_MIN} and {PRESENT_MAX} names (this run: {n_present}, score floor {r(present_floor)})',
                            buildingRule=f'top {BUILDING_PCT:.0%} ({n_top10} names) and (persist >= {BUILDING_PERSIST} or a results window of <= {BUILDING_WINDOW_SESSIONS} sessions)',
                            countsNote='counts.PRESENT is the whole PRESENT set (IGNITED names included); counts.IGNITED is the subset that already moved >= 2 ADR; '
                                       'counts.NOISE is counted, not written, except negativeRows (DISTRIBUTION names with >= 2 exception flags, tier NOISE, no entry)',
                            exceptionLabels=list(EXC_LABELS)))


def _row(session, rec, rank, tier, st, state, event, peers_n) -> dict:
    strip, feat = st['strip'], st['feat']; today = strip[-1]; px = st.get('px') or {}
    liq = liq_tier((st.get('gates') or {}).get('mdvtCr'))
    event_text = _event_plain(rec['catalystKey'], event, session)

    # 6 explicit dimensions (V, A, G, C, F, P)
    dvz, tz, ls, dcr = (_num(today.get(k)) for k in ('dvz', 'tz', 'ls', 'dcr'))
    volz = _num(feat.get('volumeZ')) or 0.0
    dim_v = round(_clip(max(z_part(dvz), z_part(tz), z_part(volz)), 0.0, 1.0), 2)
    dcr_val = g_dcr(dcr) if dcr is not None else 0.0
    cls_bonus = 0.2 if rec['cls'] in CLASS_ACC or rec['cls'] == 'ABSORPTION' else 0.0
    ls_val = _clip(ls / LS_CAP, 0.0, 0.2) if (ls is not None and ls > 0 and not today.get('auctionClose')) else 0.0
    dim_a = round(_clip(0.6 * dcr_val + cls_bonus + ls_val, 0.0, 1.0), 2)
    dim_g = round(_clip((peers_n or 0) / 3.0, 0.0, 1.0), 2)
    c_val = 0.0
    if feat.get('nr7') or feat.get('insideDay'): c_val += 0.5
    coil = _num(feat.get('coil3Adr'))
    if coil is not None and coil <= EXC_COIL: c_val += 0.5 * (1.0 - max(0.0, coil - 0.5) / 0.6)
    dim_c = round(_clip(c_val, 0.0, 1.0), 2)
    f_val = 0.0
    if rec['catalystKey'].startswith('results_in_'): f_val = max(f_val, 0.85)
    elif rec['catalystKey'] == 'filed_today': f_val = max(f_val, 0.65)
    elif rec.get('boost', 0.0) > 0: f_val = max(f_val, 0.5)
    dim_f = round(_clip(f_val, 0.0, 1.0), 2)
    dim_p = round(_clip(rec['persist'] / float(PERSIST_N), 0.0, 1.0), 2)
    dimensions = dict(V=dim_v, A=dim_a, G=dim_g, C=dim_c, F=dim_f, P=dim_p)

    # Multi-day sequence tags and micro-tells
    seq_tags, micro_tells = compute_tells(strip, today, feat, st.get('micro'))
    chips = _chips(rec, today, feat)
    for t_tag in seq_tags:
        if t_tag not in chips: chips.append(t_tag)
    for m_tell in micro_tells:
        if m_tell not in chips: chips.append(m_tell)

    # DPC 5 copy and flag
    reclaim_hypo = bool(rec.get('reclaim_hypothesis'))
    if reclaim_hypo:
        reclaim_chip = "Reclaim try: weak stock bought"
        if reclaim_chip not in chips: chips.append(reclaim_chip)

    row = dict(s=rec['s'], tier=tier, presentSet=tier in ('PRESENT', 'IGNITED'), score=r(rec['score']), rank=rank,
               dimensions=dimensions, dim_scores=dimensions,
               sequenceTags=seq_tags, microTells=micro_tells,
               reclaim_hypothesis=reclaim_hypo,
               parts=dict(dvz=today.get('dvz'), tz=today.get('tz'), ls=today.get('ls'), dcr=today.get('dcr'), persist=rec['persist'], rawScore=r(rec['rawScore']),
                          catalystWindow=rec['catalystText'], stack=rec['stack']),
               exceptions=rec['exceptions'], exceptionCount=rec['exceptionCount'],
               effectiveExceptionCount=rec.get('effectiveExceptionCount', len(rec['exceptions'])),
               flagFamilyCapped=rec.get('flagFamilyCapped', False),
               chips=chips,
               footprintClass=rec['cls'], retPct=today.get('ret'), adrPct=feat.get('adrPct'), stackCount=len(rec['stack']),
               direction=('unknown' if not rec['stack'] else 'confirmed' if len(rec['stack']) >= STACK_CONFIRMED else 'partial'),
               catalystKey=rec['catalystKey'], meetingDate=(event or {}).get('meetingDate') if rec['catalystKey'].startswith('results_in_') else None,
               intimated=(event or {}).get('intimated') if rec['catalystKey'].startswith('results_in_') else None, liqTier=liq, mdvtCr=r((st.get('gates') or {}).get('mdvtCr'), 1),
               lane='PRESENCE', evidence='UNTESTED', cell=f"{state}|{tier}|{rec['catalystKey']}|{liq}")
    mv = (st.get('gates') or {}).get('mdvtCr')
    if mv is not None and mv < THIN_CR: row['capacityNote'] = f'thin: median daily turnover Rs {mv:.1f} Cr; capacity limits how much can be done'
    if rec.get('veto') == 'DISTRIBUTION':
        row['chips'] = ['DISTRIBUTION'] + [c for c in row['chips'] if c != 'DISTRIBUTION']
        row['veto'] = 'DISTRIBUTION'; row['entry'] = None; row['stop'] = None
    else:
        h, l = _num(px.get('h')), _num(px.get('l'))
        if h is not None and l is not None and h > 0:
            lvl = round(h + ENTRY_TICK, 2)
            row['entry'] = dict(basis="next-session buy-stop above today's high", level=lvl, alt='next open')
            stop = dict(basis="today's low", level=round(l, 2))
            adr = _num(feat.get('adrPct'))
            if adr and lvl > 0 and (lvl - l) / lvl * 100.0 > WIDE_STOP_ADR * adr: stop['note'] = 'wide'
            row['stop'] = stop
        else:
            row['entry'] = None; row['stop'] = None
    # PRESENCE_DVWAP120 (context chip, never a trigger): the fields are None + not_covered when the bars cannot support them
    dv = st.get('dvwap') or dict(dvwap120=None, close_vs_dvwap120_pct=None, deliv_accum_ratio_10_50=None, atr10_atr50_ratio=None,
                                 deliv_z_20d=None, ticket_z_20d=None, graded_absorption_score=None, dvwap_chip_state=None, not_covered=['not computed'])
    for k_ in ('dvwap120', 'close_vs_dvwap120_pct', 'deliv_accum_ratio_10_50', 'atr10_atr50_ratio', 'deliv_z_20d', 'ticket_z_20d',
               'graded_absorption_score', 'dvwap_chip_state'):
        row[k_] = dv.get(k_)
    row['dvwap_not_covered'] = list(dv.get('not_covered') or [])
    row['plain'] = plain_sentence(session, rec, today, feat, tier, event_text)
    if today.get('auctionClose'):             # RB_AUCTION_FIX: the late-lift read (LS) is unavailable on this row; the note is the UI hover text
        row['auctionClose'] = True
        row['auctionNote'] = AUCTION_NOTE
        row['parts']['ls_auction'] = today.get('ls_auction')
    return row


def build(session=None, ctx=None, inputs=None, features=None, in_play=None, regime=None) -> dict:
    """The presence document for `session` (newest loaded when None). Everything injectable:
       inputs   collect_inputs() shape -> no ctx is loaded at all (tests, synthetic panels)
       ctx      a w4c_common.Ctx; an earlier `session` than ctx.session is replayed as-of from it
       features a features.json document for the session (read instead of recomputed); in_play an in_play document; regime a regime dict."""
    import w4c_common as W
    t0 = time.time()
    notes, ip_src = [], 'injected'
    if inputs is None:
        ctx = ctx or W.load_ctx(session, sessions=LOAD_SESSIONS)
        cx = _ctx_at(ctx, session)
        fdoc = features
        if fdoc is None:
            try:
                d = json.load(open(FEATURES_PATH, encoding='utf-8'))
                if str(d.get('session') or '')[:10] == cx.session: fdoc = d
            except (OSError, ValueError):
                pass
        fsrc = 'features document' if fdoc is not None else 'features.stock_features recomputed on the ctx'
        inputs = collect_inputs(cx, (fdoc or {}).get('stocks') if fdoc is not None else None)
        notes.append(f'features: {fsrc}')
        in_play, ip_src = _in_play_for(cx, in_play)
        session = cx.session
    session = session or inputs['session']
    regime = _regime(session, regime)
    doc = evaluate(inputs, in_play, regime, session)
    ipm = ((in_play or {}).get('meta') or {})
    if ipm.get('session') not in (None, session): notes.append(f"in_play document is for {ipm.get('session')}, not {session}")
    for n in ipm.get('notes') or []: notes.append(f'in_play: {n}')
    if (in_play or {}).get('unavailable'): notes.append('in_play feeds unavailable: ' + ', '.join(p['feed'] for p in in_play['unavailable']))
    if doc['regime']['state'] == 'UNKNOWN': notes.append(f"regime unknown ({doc['regime'].get('source')})")
    doc['notes'] = notes
    doc['_meta'] = dict(as_of=session, built_at=_now(), builder=BUILDER, run_id=None, frozen=None,
                        sources=[dict(id='prices', as_of=session), dict(id='features', as_of=session), dict(id='in_play', as_of=ipm.get('session') or session, via=ip_src),
                                 dict(id='regime', as_of=session)],
                        seconds=round(time.time() - t0, 1))
    return doc


def _now():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).strftime('%Y-%m-%dT%H:%M:%S+05:30')


# ---------------------------------------------------------------- weight-fit hook (DPC 7 / D4: PRESENCE_WEIGHT_FIT)
ARCHIVE_DIR = os.path.join(os.path.dirname(WEB), 'design', 'data', 'candidate_archive')
MIN_FIT_SESSIONS = 20      # the weights are fitted only after this many live scored sessions (spec s10, DPC 7)


def live_scored_sessions(archive_dir=None) -> list:
    """Sessions on file whose candidate archive carries a non-empty `presence` list.
    Assumption: this count is the 'live scored sessions' the fit waits for (the archive holds the live presence rows; their outcomes come from the next
    session's bhavcopy). tell me if the forward ledger defines a scored session differently."""
    d_ = archive_dir or ARCHIVE_DIR
    out = []
    if not os.path.isdir(d_): return out
    for fn in sorted(os.listdir(d_)):
        if not fn.endswith('.json'): continue
        try:
            with open(os.path.join(d_, fn), encoding='utf-8') as fh: doc = json.load(fh)
        except (OSError, ValueError):
            continue
        if isinstance(doc, dict) and isinstance(doc.get('presence'), list) and doc['presence']:
            out.append(str(doc.get('session') or fn[:-5]))
    return out


def fit_weights(archive_dir=None) -> dict:
    """Fit the Presence score weights from the live hindcast. REFUSES until MIN_FIT_SESSIONS live scored sessions exist (raises RuntimeError with
    'needs ≥ 20 live scored sessions'). Beyond that gate the fit itself is not written yet: it raises NotImplementedError rather than return the constants."""
    sessions = live_scored_sessions(archive_dir)
    if len(sessions) < MIN_FIT_SESSIONS:
        raise RuntimeError(f'presence weight fit refused: needs ≥ {MIN_FIT_SESSIONS} live scored sessions, {len(sessions)} on file '
                           f'(PRESENCE_WEIGHT_FIT is calendar-gated; the constants W_EXC/W_Z/W_LS/W_DCR/W_PERSIST stay in force)')
    raise NotImplementedError(f'presence weight fit: {len(sessions)} live scored sessions on file, but the fit itself is not written yet')


def carry_hindcast(doc, path):
    """Keep the hindcast block (written into the file by top_movers_audit after presence runs) when the file at `path` is for the same session and holds a
    non-null hindcast: copied unchanged into `doc`. Otherwise doc['hindcast'] stays None. A standalone presence rerun must not wipe it."""
    try:
        old = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        return doc
    if isinstance(old, dict) and old.get('session') == doc.get('session') and old.get('hindcast') is not None:
        doc['hindcast'] = old['hindcast']
    return doc


def run(session=None, out=OUT, write=True, **kw) -> dict:
    import w4c_common as W
    doc = carry_hindcast(build(session, **kw), out)
    size = W.write_json(out, doc) if write else 0
    return dict(session=doc['session'], rows=len(doc['rows']), counts=doc['counts'], bytes=size, seconds=doc['_meta']['seconds'], doc=doc)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Presence engine (UNTESTED)')
    ap.add_argument('--session', help='YYYY-MM-DD (default: newest)'); ap.add_argument('--out', default=OUT); ap.add_argument('--no-write', action='store_true')
    a = ap.parse_args(argv)
    try:
        res = run(a.session, out=a.out, write=not a.no_write)
    except RuntimeError as e:
        print(f'presence: {e}', file=sys.stderr); return 1
    print(f"session {res['session']}: {res['rows']} rows, {res['bytes'] / 1e3:.0f} KB, {res['seconds']}s, counts {json.dumps(res['counts'])}")
    for x in res['doc']['rows'][:10]:
        print(f"  {x['s']:12s} {x['tier']:9s} {x['score']:.3f}  {x['plain']}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
