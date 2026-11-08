# tools/ep_avwap_mini_backtest.py - EP anchored-AVWAP pullback mini-backtest (evidence tool).
#
# Attribution-ID: attr-satmaps-ep-tuning-20260920-165
# Purpose: re-runnable evidence for the EP settings tier (design/SETTINGS_TIERS_20260920.md §C).
# Rule under test (display-only candidate; EXP-EP-PULLBACK-AVWAP-V1):
#   anchor = EP reacting session (filing_day when timing is Before/During; next session when After)
#   entry  = first AVWAP retest within +10 sessions, fill at AVWAP
#   stop   = EP-day low; fill <= stop  -> entry VOID (structural stop already broken)
#   exit   = last close in the frozen store (hold-to-now; no trailing rule applied)
# AVWAP formula mirrors SatMaps/ui/js/indicators.js:21 (cumulative sum of (H+L+C)/3 * V / sum V).
# Never a trigger; the ledger entry EXP-EP-PULLBACK-AVWAP-V1 is INSUFFICIENT (n=12 anecdote).
#
# Usage: py tools/ep_avwap_mini_backtest.py
# Writes: design/data/ep_avwap_backtest_20260920.json

import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT.parent))

ATTR = 'attr-satmaps-ep-tuning-20260920-165'
EP_JSONL = ROOT / 'design' / 'data' / 'ep_earnings.jsonl'
OUT_JSON = ROOT / 'design' / 'data' / 'ep_avwap_backtest_20260920.json'

POPS = ['MOREPENLAB', 'KABRAEXTRU', 'MENONBE', 'DOLPHIN', 'STLNETWORK', 'SHANTIGEAR']
WEAK = ['SUMEETINDS', 'WEL', 'PGIL', 'ONIXSOLAR', 'ALOKINDS', 'TERASOFT']
ALL = POPS + WEAK

ep = {}
for line in open(EP_JSONL, encoding='utf-8'):
    r = json.loads(line)
    if r.get('symbol') in ALL:
        ep.setdefault(r['symbol'], []).append(r)

from build_theme_matrix import load_canonical_data  # noqa: E402

all_dates, series = load_canonical_data(253)


def avwap_series(h, l, c, v, a):
    out = [None] * len(c)
    cv = 0.0
    ct = 0.0
    for i in range(a, len(c)):
        if None in (h[i], l[i], c[i], v[i]):
            continue
        tp = (h[i] + l[i] + c[i]) / 3.0
        cv += float(v[i])
        ct += tp * float(v[i])
        out[i] = round(ct / cv, 2) if cv > 0 else round(tp, 2)
    return out


rows_out = []
print('name         | side | filing            | anchor(kind,date)  | day0 chg% | +5s%  | +10s% | ED-held | retest | fill->stop | R (hold to last close)')
for n in ALL:
    side = 'POP' if n in POPS else 'WEAK'
    s = series.get(n)
    if not s:
        print(f'{n:12s} not in store')
        continue
    dates = [str(d) for d in s['dates']]
    o, h, l, c, v = s['opens'], s['highs'], s['lows'], s['closes'], s['volumes']
    row = (ep.get(n) or [{}])[0]
    filing = row.get('filing_day')
    timing = row.get('timing')
    akind, adate, aidx = '40D', None, None
    if filing and filing in dates:
        fidx = dates.index(filing)
        aidx = fidx if timing in ('Before', 'During') else min(fidx + 1, len(dates) - 1)
        akind, adate = f'EP/{timing}', dates[aidx]
    if aidx is None:
        tail = list(range(max(0, len(c) - 40), len(c)))
        aidx = min(tail, key=lambda i: (l[i] if l[i] is not None else 1e18))
        adate = dates[aidx]
        akind = '40D (coverage: EP day outside store bars)'
    av = avwap_series(h, l, c, v, aidx)
    chg0 = round((c[aidx] / c[aidx - 1] - 1) * 100, 1) if aidx > 0 and c[aidx - 1] else None
    chg5 = round((c[min(aidx + 5, len(c) - 1)] / c[aidx] - 1) * 100, 1)
    chg10 = round((c[min(aidx + 10, len(c) - 1)] / c[aidx] - 1) * 100, 1)
    edheld = (row.get('ed_low_broken') is False) if 'ed_low_broken' in row else None
    ent = None
    for i in range(aidx + 1, min(aidx + 11, len(c))):
        if av[i] is not None and l[i] is not None and l[i] <= av[i]:
            ent = i
            break
    stop = l[aidx]
    rec = dict(sym=n, side=side, filing=filing, timing=timing, anchor_kind=akind, anchor_date=adate,
               chg0=chg0, chg5=chg5, chg10=chg10, ed_held=edheld,
               entry=None, fill=None, stop=stop, R=None, stopped=None, void=False)
    if ent is None:
        print(f'{n:12s} | {side:4s} | {str(filing):10s} {str(timing):6s} | {akind:9s} {str(adate)} | {chg0:>7}% | {chg5:>5}% | {chg10:>5}% | {str(edheld):7s} | NO retest +10s')
        rows_out.append(rec)
        continue
    fill = av[ent]
    risk = fill - stop
    if risk <= 0:
        rec.update(entry=dates[ent], fill=fill, void=True)
        print(f'{n:12s} | {side:4s} | {str(filing):10s} {str(timing):6s} | {akind:9s} {str(adate)} | {chg0:>7}% | {chg5:>5}% | {chg10:>5}% | {str(edheld):7s} | {dates[ent]} | {fill}->{stop} | VOID (fill <= EP-day low)')
        rows_out.append(rec)
        continue
    stopped = next((dates[i] for i in range(ent + 1, len(c)) if l[i] is not None and l[i] < stop), None)
    R = -1.0 if stopped else (c[-1] - fill) / risk
    rec.update(entry=dates[ent], fill=fill, R=round(R, 2), stopped=stopped)
    rows_out.append(rec)
    print(f'{n:12s} | {side:4s} | {str(filing):10s} {str(timing):6s} | {akind:9s} {str(adate)} | {chg0:>7}% | {chg5:>5}% | {chg10:>5}% | {str(edheld):7s} | {dates[ent]} | {fill}->{stop} | '
          f'{round(R, 2)}R' + (f' STOPPED {stopped}' if stopped else ''))

pops_R = [r['R'] for r in rows_out if r['side'] == 'POP' and r.get('R') is not None]
weak_R = [r['R'] for r in rows_out if r['side'] == 'WEAK' and r.get('R') is not None]
summary = dict(
    rule='anchor=EP reacting session (Before/During->filing day, After->next session); entry=first AVWAP retest <=10s fill@AVWAP; stop=EP-day low; fill<=stop => VOID; exit=last close (no trail)',
    pops_entries=len([r for r in rows_out if r['side'] == 'POP' and r.get('entry') and not r.get('void')]),
    pops_R=pops_R, pops_median_R=(round(statistics.median(pops_R), 2) if pops_R else None),
    weak_entries=len([r for r in rows_out if r['side'] == 'WEAK' and r.get('entry') and not r.get('void')]),
    weak_R=weak_R, weak_median_R=(round(statistics.median(weak_R), 2) if weak_R else None),
    ed_held_pops=sum(1 for r in rows_out if r['side'] == 'POP' and r.get('ed_held') is True),
    ed_broken_weak=sum(1 for r in rows_out if r['side'] == 'WEAK' and r.get('ed_held') is False),
    caveat='n=12 anecdote; hold-to-last-close is not an exit rule; display-only, never a trigger; ledger EXP-EP-PULLBACK-AVWAP-V1 = INSUFFICIENT',
)
print()
print('POP  entries:', summary['pops_entries'], '| R:', pops_R, '| median', summary['pops_median_R'])
print('WEAK entries:', summary['weak_entries'], '| R:', weak_R, '| median', summary['weak_median_R'])
json.dump(dict(attribution_id=ATTR, summary=summary, results=rows_out),
          open(OUT_JSON, 'w', encoding='utf-8'), indent=1, default=str)
print('saved:', OUT_JSON)
