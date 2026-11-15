#!/usr/bin/env python3
"""Cloud runner for the nightly builders that need only the daily price files (15 Nov 2026, PAYLOAD_FRESHNESS_2026-11-15.md).

Runs an UNEDITED builder from web/tools with two inputs pointed at what this copy has:
  1. bhavcopy: BHAV=<folder of sec_bhavdata_full_*.csv> (bhav_store reads it; nothing else is downloaded)
  2. the ETF list: the monorepo's NSE_ETF_list.csv is not in this snapshot. design/data/etf_symbols_derived.csv stands in for it:
     the 336 EQ/BE symbols of the 8 Nov 2026 bhavcopy that the 8 Nov today_slice.json leaves out (every one a fund unit), plus 14
     SBI / ABSL / Beta units that stopped trading before 8 Nov under those names (GSEC10ABSL, LIQUIDBETA, SBIBPB, SBIETF*, SBINEQWETF,
     SBINMID150, SETF*). With these 350 the 8 Nov rs_quality.json and cluster_radar.json rebuild exactly (universe 2,690 symbols, as locally).
     fable: a symbol first traded after 8 Nov is not in that list; one whose name reads as a fund unit (ETF/BEES/GOLD/SILVER/LIQUID)
     is added at run time, anything else is treated as a stock (a new listing).
  3. shares outstanding: weights.shares() reads a Tradetm CSV and the chartforge parquet, neither here. design/data/shares_derived.json
     (8 Nov features.json marketCapCr / 8 Nov close, 1,421 names) stands in; a name without a count keeps cap UNAVAILABLE, as locally.
  4. the wide price store: a private one under $BHAV/_wide (built in-process from every file in BHAV), so tools/.bhav_wide (other runs) is untouched.
The industry map stays today_slice.json as each builder already reads it (classification of 8 Nov; a listing after it has no group).
Every run must pass --out / --out-dir into the scratch folder: this runner refuses to write into web/public/data.

Usage: BHAV=<folder> python web/tools/cloud_build.py <builder.py> [builder args ...]
Builders this is for (parity against the 8 Nov payloads in PAYLOAD_FRESHNESS_2026-11-15.md): member_history.py, rs_quality.py,
features.py, kalman.py, footprint_build.py, cluster_radar (through cloud_build_cluster_radar.py)."""
import csv, os, re, runpy, sys

H = os.path.dirname(os.path.abspath(__file__)); SAT = os.path.dirname(os.path.dirname(H))
DATA = os.path.realpath(os.path.join(H, '..', 'public', 'data'))
ETF_DERIVED = os.path.join(SAT, 'design', 'data', 'etf_symbols_derived.csv')
SHARES_DERIVED = os.path.join(SAT, 'design', 'data', 'shares_derived.json')
FUND_NAME = re.compile(r'(ETF|BEES|GOLD|SILVER|LIQUID|GILT|GSEC)', re.I)
if H not in sys.path: sys.path.insert(0, H)


def derived_etfs(path=ETF_DERIVED):
    with open(path, encoding='utf-8', newline='') as fh:
        return {r['Symbol'].strip().upper() for r in csv.DictReader(fh) if r.get('Symbol')}


def patch_etfs():
    """Point cluster_radar.load_etfs and regime.ETF_CSV at the derived list (plus fund-named symbols first seen after 8 Nov)."""
    import bhav_store as BS, cluster_radar as CR, regime as RG
    base = derived_etfs()
    ss = BS.sessions()
    if ss:
        newest = ss[-1][1]
        with open(newest, encoding='utf-8', errors='ignore', newline='') as fh:
            r = csv.reader(fh); next(r, None)
            base |= {row[0].strip().upper() for row in r if len(row) > 1 and row[1].strip() in ('EQ', 'BE') and FUND_NAME.search(row[0]) and row[0].strip().upper() not in base and _first_seen_after(row[0].strip())}
    CR.load_etfs = lambda path=None, _s=frozenset(base): set(_s)
    tmp = os.path.join(os.environ['BHAV'], '_wide', '.etf_symbols_runtime.csv'); os.makedirs(os.path.dirname(tmp), exist_ok=True)
    if base != derived_etfs():
        with open(tmp, 'w', encoding='utf-8', newline='') as fh:
            w = csv.writer(fh); w.writerow(['Symbol']); [w.writerow([s]) for s in sorted(base)]
        RG.ETF_CSV = tmp
    else:
        RG.ETF_CSV = ETF_DERIVED
    return base


_TAX = None
def _first_seen_after(sym):
    """True when the symbol is not in the 8 Nov taxonomy (today_slice rows): a new symbol since the classification."""
    global _TAX
    if _TAX is None:
        import json
        _TAX = {r['s'] for r in json.load(open(os.path.join(DATA, 'today_slice.json'), encoding='utf-8'))['rows'] if r.get('s')}
    return sym not in _TAX


def patch_store_and_shares():
    import json, bhav_store as BS, weights as W
    root = os.path.join(os.environ['BHAV'], '_wide'); os.makedirs(root, exist_ok=True)
    BS.WIDE_DIR = os.path.join(root, 'mm'); BS._H = root          # memmaps + the tuple-cache path both live beside the bhav files
    os.environ['BHAV_WIDE_BUILD'] = '1'                           # first build in this process (a child process would not see the patch)
    first = BS.sessions()[0][0]
    import regime as RG
    RG.SINCE_DEFAULT = first
    meta = BS._read_meta()
    if not meta or meta['key'][0] != first: BS.load_wide(first, BS.sessions()[-1][0])   # build once; later runs append only
    sh = json.load(open(SHARES_DERIVED, encoding='utf-8'))['shares']
    W._SH = dict(sh); W.shares = lambda: W._SH


def corporate_actions(upto, since=None):
    """{symbol: (session, open/prev-close ratio)} for a split/bonus after the share-count snapshot (shares_derived.json
    _meta.source_snapshot, 2026-09-18) up to `upto`, found in the daily files the way weights.bad_days explains a jump: close move beyond
    weights.BAND and the open/prev-close ratio matching a split/bonus ratio (weights.ca_match). A share count taken before such a day is wrong after it
    (the monorepo snapshot is not split-adjusted either). fable: a reverse split (ratio > 1) is not in weights.CANDS, so it is not caught."""
    import datetime as dt, json, bhav_store as BS, weights as W
    since = since or json.load(open(SHARES_DERIVED, encoding='utf-8'))['_meta']['source_snapshot']
    start = (dt.date.fromisoformat(since) - dt.timedelta(days=14)).isoformat()   # a few sessions before, for the prior close
    last, out = {}, {}
    for d, p in BS.sessions(upto=upto, since=start):
        for r in BS.rows(p):
            if r['ser'] not in ('EQ', 'BE'): continue
            a, o, c = last.get(r['sym']), r.get('o'), r.get('c')
            if d > since and a and o and c:
                m = c / a - 1
                if abs(m) > W.BAND and W.ca_match(o / a): out[r['sym']] = (d, round(o / a, 4))   # the open carries the ratio (a crash only in the close, e.g. POLICYBZR 24 Sep, is not one)
            if c: last[r['sym']] = c
    return out


def _refuse_public_writes(argv):
    for i, a in enumerate(argv):
        if a in ('--out', '--out-dir') and i + 1 < len(argv):
            rp = os.path.realpath(argv[i + 1])
            if rp == DATA or rp.startswith(DATA + os.sep): raise SystemExit(f'refused: {a} points into web/public/data ({argv[i + 1]}); write to the scratch folder')
            return
    raise SystemExit('refused: pass --out (or --out-dir) into the scratch folder; the default would overwrite web/public/data')


def main():
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    if not os.environ.get('BHAV'): raise SystemExit('set BHAV to the folder that holds the bhavcopy files')
    builder = os.path.join(H, sys.argv[1]); args = sys.argv[2:]
    _refuse_public_writes(args)
    patch_store_and_shares(); n = len(patch_etfs())
    print(f'cloud_build: {sys.argv[1]} with {n} fund symbols excluded (derived list)', file=sys.stderr)
    sys.argv = [builder] + args
    runpy.run_path(builder, run_name='__main__')


if __name__ == '__main__':
    main()
