# tools/weekly_picks.py - deterministic weekly candidate list (week of 2026-09-21) over the frozen
# 2026-09-18 tape. READ-ONLY over all stores; writes design/PICKS_WEEK_20260921_20260920.md only.
#
# Attribution-ID: attr-satmaps-weekly-picks-20260920-181
#
# Doctrine: display-only, "ideas to research, not recommendations". The GENERAL bucket is the
# tool's OWN rank (v1 payload `confidence` + its confFactors) - nothing re-ranked by this script.
# All selection thresholds are CONFIG-class and declared in the output header. Extension numbers
# are the WELENT-lesson advisory state (V30: label now, display-only; never a filter).
#
# Usage: "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/weekly_picks.py
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent))

from build_theme_matrix import load_canonical_data  # noqa: E402
from v10_range_eval import adrmax_thrust  # noqa: E402

ATTR = 'attr-satmaps-weekly-picks-20260920-181'
ASOF = '2026-09-18'
WEEK = '2026-09-21'
KG = ROOT.parent
OUT = ROOT / 'design' / 'PICKS_WEEK_20260921_20260920.md'

# CONFIG-class thresholds (declared in the output; not validated ranks)
STRETCH_ELEVATED_ADR = 1.0
STRETCH_EXTENDED_ADR = 2.0
STRETCH_ELEVATED_OFFLOW = 20.0
STRETCH_EXTENDED_OFFLOW = 40.0
GENERAL_N = 12
EP_DAYS = 30          # filings within the last 30 calendar days of the tape
IPO_RECENT_SESSIONS = 90

REASON = 'display-only - ideas to research, not recommendations'


def load_payload():
    html = (ROOT / 'market_map_2026-09-18.html').read_text(encoding='utf-8', errors='replace')
    m = re.search(r'window\.DATA\s*=\s*(\{.*?\})\s*;', html, re.S)
    d = json.loads(m.group(1))
    cols = d['rows']['cols']
    return [{c: row[i] for i, c in enumerate(cols)} for row in d['rows']['data']]


def ema(vals, n):
    k = 2.0 / (n + 1)
    out, prev = [], None
    for v in vals:
        if v is None:
            out.append(prev)
            continue
        prev = v if prev is None else v * k + prev * (1 - k)
        out.append(prev)
    return out


def stretch_for(sym, store):
    """(adrs_from_ema21, off_40d_low_pct, state, adr20, ema21_dist_pct) or None."""
    s = store.get(sym)
    if not s or len(s['dates']) < 45:
        return None
    n = len(s['dates'])
    closes = s['closes']
    px = closes[-1]
    if px is None:
        return None
    e21 = ema(closes, 21)[-1]
    if not e21:
        return None
    adr = sum((s['highs'][j] - s['lows'][j]) / s['closes'][j - 1] * 100.0
              for j in range(n - 20, n)) / 20.0
    low40 = min(x for x in s['lows'][n - 40:n] if x is not None)
    d21 = (px / e21 - 1.0) * 100.0
    off = (px / low40 - 1.0) * 100.0
    adrs = d21 / adr if adr else None
    if adrs is None:
        state = 'NA'
    elif adrs >= STRETCH_EXTENDED_ADR or off >= STRETCH_EXTENDED_OFFLOW:
        state = 'EXTENDED'
    elif adrs >= STRETCH_ELEVATED_ADR or off >= STRETCH_ELEVATED_OFFLOW:
        state = 'ELEVATED'
    else:
        state = 'NEAR'
    return {'adrs': round(adrs, 2) if adrs is not None else None, 'off_low': round(off, 1),
            'state': state, 'adr20': round(adr, 2), 'd21': round(d21, 1)}


def adrmax_for(sym, store):
    s = store.get(sym)
    if not s:
        return None
    thr = adrmax_thrust(s)
    if not thr.get('available'):
        return None
    if thr.get('units') == 'pct':
        return round(thr['adrmax'], 2)
    px = s['closes'][-1]
    return round(thr['adrmax'] / px * 100.0, 2) if px else None


def main():
    rows = load_payload()
    all_dates, store = load_canonical_data(253)
    print('payload rows %d | store %d | tape ends %s' % (len(rows), len(store), all_dates[-1]))

    def g(r, k, d=None):
        v = r.get(k)
        return d if v in (None, '', []) else v

    # ---- bucket 1: GENERAL = the tool's own top by confidence (no re-ranking) ----
    general = sorted(rows, key=lambda r: (-(r.get('confidence') or 0), r['s']))[:GENERAL_N]

    # ---- bucket 2: IPO ----
    ipo_rows = [r for r in rows if r.get('ipo') is True]
    geom = json.load(open(KG / 'unidesk_terminal' / 'src' / 'data' / 'ipo_geometry.json', encoding='utf-8'))
    geom_entries = geom.get('entries', {})
    nl = json.load(open(KG / 'unidesk_terminal' / 'src' / 'data' / 'new_listings.json', encoding='utf-8'))
    nl_map = {str(e['symbol']): e for e in nl['entries']}
    ipo = []
    for r in sorted(ipo_rows, key=lambda r: (-(r.get('confidence') or 0), r['s'])):
        sym = r['s']
        e = nl_map.get(sym) or {}
        sess = e.get('sessions_since_listing')
        if sess is None and r.get('listed'):
            ds = [str(x) for x in (store.get(sym) or {}).get('dates', [])]
            if str(r['listed']) in ds:
                sess = (len(ds) - 1) - ds.index(str(r['listed']))
        gname = geom_entries.get(sym) or {}
        bg = gname.get('baseGeometry') or {}
        ipo.append({
            'sym': sym, 'conf': r.get('confidence'), 'rs63pct': r.get('rs63Pctile'),
            'listed': r.get('listed'), 'sessions_since': sess,
            'baseType': gname.get('baseType'), 'depthPct': bg.get('depthPct'),
            'epCross': bool(r.get('epCatalyst')), 'stretch': stretch_for(sym, store),
            'adtv': r.get('adtvCr'),
        })
    # off-payload recent listings (in_scan, not in the 365-day ipo flag)
    off_listings = [e for e in nl['entries'] if str(e['symbol']) not in {r['s'] for r in rows}]

    # ---- bucket 3: EP = payload epCatalyst (universe-wide) + E1-feed enrichment ----
    ep_rows = [r for r in rows if r.get('epCatalyst')]
    feed = {}
    for line in open(ROOT / 'design' / 'data' / 'ep_earnings.jsonl', encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        fr = json.loads(line)
        sym = fr.get('symbol')
        if sym and (sym not in feed or str(fr.get('filing_day') or '') > str(feed[sym].get('filing_day') or '')):
            feed[sym] = fr
    def _age(r):
        cat = r.get('epCatalyst')
        a = cat.get('age') if isinstance(cat, dict) else None
        return a if isinstance(a, (int, float)) else 99

    ep = []
    for r in sorted(ep_rows, key=lambda r: (_age(r), -(r.get('confidence') or 0), r['s'])):
        sym = r['s']
        cat = r.get('epCatalyst') if isinstance(r.get('epCatalyst'), dict) else {}
        f = feed.get(sym)
        ep.append({
            'sym': sym, 'type': cat.get('type'), 'period': cat.get('period'), 'age': cat.get('age'),
            'subject': cat.get('subject'), 'conf': r.get('confidence'), 'rs63pct': r.get('rs63Pctile'),
            'setups': r.get('setups'), 'stretch': stretch_for(sym, store), 'adtv': r.get('adtvCr'),
            'feed': ({'filing_day': f.get('filing_day'), 'timing': f.get('timing'), 'ed_low': f.get('ed_low'),
                      'ed_low_broken': f.get('ed_low_broken'), 'quality': f.get('quality')} if f else None),
        })

    # ---- assemble markdown ----
    L = []
    L.append('# WEEKLY CANDIDATE LIST - week of %s (tape %s)' % (WEEK, ASOF))
    L.append('')
    L.append('Attribution-ID: %s · generated by tools/weekly_picks.py · %s.' % (ATTR, REASON))
    L.append('')
    L.append('CONFIG-class selections (declared, not validated ranks): GENERAL = the tool\'s own top by the v1 '
             'payload `confidence` (no re-ranking); stretch state = ELEVATED at >= %.1f ADR from EMA21 or >= %.0f%% off the '
             '40D low, EXTENDED at >= %.1f ADR or >= %.0f%% (V30 advisory label - display-only, never a filter); '
             'ADR20 = mean (H-L)/prev_close over 20 sessions; ADRMAX%% = TV-parity sensor (top decile of bullish-day ranges).'
             % (STRETCH_ELEVATED_ADR, STRETCH_ELEVATED_OFFLOW, STRETCH_EXTENDED_ADR, STRETCH_EXTENDED_OFFLOW))
    L.append('')
    L.append('## GENERAL - top %d by the tool\'s confidence' % GENERAL_N)
    L.append('')
    L.append('| # | symbol | px | conf | RS63pct | rVol | ADTV Cr | setups | to base pivot % | ADRMAX% | stretch | flags |')
    L.append('|---|---|---|---|---|---|---|---|---|---|---|---|')
    for i, r in enumerate(general, 1):
        sym = r['s']
        st = stretch_for(sym, store)
        px = r.get('px')
        bh = r.get('baseHi')
        toPivot = ('%.1f' % ((px / bh - 1) * 100)) if (px and bh) else '-'
        am = adrmax_for(sym, store)
        stx = ('%s (%.1f ADR / +%.0f%%)' % (st['state'], st['adrs'], st['off_low'])) if st else 'n/a'
        flags = []
        if r.get('epCatalyst'):
            flags.append('EP:' + str((r['epCatalyst'] or {}).get('type')))
        if r.get('ipo'):
            flags.append('IPO')
        if (r.get('adtvCr') or 0) < 1:
            flags.append('thin')
        L.append('| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
            i, sym, px, r.get('confidence'), r.get('rs63Pctile'), r.get('rvol20'), r.get('adtvCr'),
            ', '.join(r.get('setups') or []) or '-', toPivot, am if am is not None else '-', stx, ', '.join(flags) or '-'))
    L.append('')
    L.append('## IPO - the payload\'s 365-day IPO set (%d names), tool confidence order' % len(ipo))
    L.append('')
    L.append('| # | symbol | listed | sess. since | conf | RS63pct | base geometry | EP cross | stretch | ADTV Cr |')
    L.append('|---|---|---|---|---|---|---|---|---|---|')
    for i, e in enumerate(ipo[:15], 1):
        stx = ('%s (%.1f ADR / +%.0f%%)' % (e['stretch']['state'], e['stretch']['adrs'], e['stretch']['off_low'])) if e['stretch'] else 'n/a'
        geomtxt = '-'
        if e['baseType']:
            geomtxt = '%s%s' % (e['baseType'], (' %.1f%%' % e['depthPct']) if e['depthPct'] is not None else '')
        L.append('| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
            i, e['sym'], e['listed'], e['sessions_since'] if e['sessions_since'] is not None else '-',
            e['conf'], e['rs63pct'], geomtxt, 'YES' if e['epCross'] else '-', stx,
            '%s%s' % (e['adtv'], ' thin' if (e['adtv'] or 0) < 1 else '')))
    if len(ipo) > 15:
        L.append('')
        L.append('*(%d more IPO-set names in the payload; not shown.)*' % (len(ipo) - 15))
    if off_listings:
        L.append('')
        L.append('Recent listings outside the payload 365-day set (unidesk new_listings.json): %s.'
                 % ', '.join('%s (%s)' % (e['symbol'], e['listing_date']) for e in off_listings[:10]))
    L.append('')
    L.append('## EP - payload epCatalyst set (%d names), freshest first' % len(ep))
    L.append('')
    L.append('| # | symbol | type | period | age (d) | conf | RS63pct | setups | E1 feed (cohort) | stretch | ADTV Cr |')
    L.append('|---|---|---|---|---|---|---|---|---|---|---|')
    for i, e in enumerate(ep[:20], 1):
        stx = ('%s (%.1f ADR / +%.0f%%)' % (e['stretch']['state'], e['stretch']['adrs'], e['stretch']['off_low'])) if e['stretch'] else 'n/a'
        f = e['feed']
        ftxt = '-'
        if f:
            ftxt = '%s %s · ED %s' % (f['filing_day'], f['timing'], 'BROKE' if f['ed_low_broken'] else ('HELD' if f['ed_low_broken'] is False else '?'))
        L.append('| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
            i, e['sym'], e['type'], e['period'], e['age'], e['conf'], e['rs63pct'],
            ', '.join(e['setups'] or []) or '-', ftxt, stx, e['adtv']))
    L.append('')
    L.append('EP read-out guard: ED-low held/broke is a headline read-out, never a buy signal; the desk EP entry '
             '(first pullback to the anchored AVWAP, stop at the earnings-day low) is the tier rule. E1 feed coverage '
             'is the frozen 32-name cohort only - other names carry payload fields only (named, not hidden).')
    L.append('')
    L.append('Extension advisory (V30): EXTENDED/ELEVATED names are labelled so a top rank is not read as an entry-now '
             'signal; wait for the pullback / size down. No name was filtered out by this script.')
    L.append('')
    out = '\n'.join(L) + '\n'
    OUT.write_bytes(out.encode('utf-8'))
    print('wrote %s (%d B)' % (OUT, len(out.encode('utf-8'))))
    print('general top5:', [r['s'] for r in general[:5]])
    print('ipo:', len(ipo), '| off-payload listings:', len(off_listings), '| ep:', len(ep))


if __name__ == '__main__':
    main()
