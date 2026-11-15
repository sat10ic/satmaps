#!/usr/bin/env python3
"""Rebuild, in the cloud, the payloads that need only the daily price files (class B in design/PAYLOAD_FRESHNESS_2026-11-15.md).

Each one runs its UNEDITED nightly builder through cloud_build.py (derived ETF list, derived share counts, a private wide store
under $BHAV/_wide) and writes into --out-dir, never into web/public/data. Each output then gets the nightly's `_meta` stamp shape
(as_of, built_at, builder, run_id, sources, frozen, status, inputs_stale) where the nightly stamps that file, plus `_meta.cloud`
naming the stand-in inputs. A part that still reads a local-only feed carries that feed's own last date in `inputs_stale`.

Parity (8 Nov 2026 rebuilt against the checked-in 8 Nov payloads, leaf by leaf; see the freshness doc):
  member_history.json 100% · rs_quality.json 100% · kalman.json 100% · footprint/ 100% (1,523 files) ·
  features.json 99.98% (marketCapCr within 0.1 Cr, floatVelocity within 0.0002: share counts derived from rounded caps) ·
  cluster_radar.json 99.85% (lenses, micro and emergent clusters, history 100%; emergentTrackHistory seeded from the 8 Nov file) ·
  alerts.json 99.99% (only `updated`).
Split/bonus guard (audit, 15 Nov 2026): the share counts are a pre-split snapshot (18 Sep 2026, as in the monorepo), so features.json
withholds marketCapCr / floatVelocity (null, floatBasis UNAVAILABLE) for every name with a split/bonus after it up to the session
(withhold_split_caps; listed in _meta.inputs_stale). The 8 Nov parity above was measured before this guard.

Usage: BHAV=<folder> python web/tools/cloud_build_fresh.py --out-dir <scratch>/fresh_payloads [--session YYYY-MM-DD] [--only a,b]"""
import argparse, datetime as dt, json, os, subprocess, sys, time

H = os.path.dirname(os.path.abspath(__file__)); SAT = os.path.dirname(os.path.dirname(H))
sys.path.insert(0, H)
import cloud_build as CB  # noqa: E402

FEEDS = os.path.join(SAT, 'design', 'data', 'feeds')
# name -> (builder, args(session, out), output file or dir, nightly stamps it, stale feed parts)
JOBS = {
    'member_history': ('member_history.py', lambda s, o: ['--session', s, '--out', o], 'member_history.json', 'bhavcopy', []),
    'rs_quality': ('rs_quality.py', lambda s, o: ['--upto', s, '--out', o], 'rs_quality.json', None, []),
    'features': ('features.py', lambda s, o: ['--session', s, '--out', o], 'features.json', 'prices', []),
    'kalman': ('kalman.py', lambda s, o: ['--session', s, '--out', o], 'kalman.json', 'prices',
               [('results_backfill', 'filing_day', 'results re-init cells (results_reinit_cells) read design/data/feeds/results_backfill.jsonl')]),
    'footprint': ('footprint_build.py', lambda s, o: ['--upto', s, '--out-dir', o], 'footprint', None,
                  [('ep_earnings_merged', 'filing_day', 'the results-event AVWAP rail (avwap.event) reads design/data/feeds/ep_earnings_merged.jsonl')]),
}


def feed_last(name, key):
    mx = ''
    with open(os.path.join(FEEDS, name + '.jsonl'), encoding='utf-8') as fh:
        for line in fh:
            try: v = json.loads(line).get(key)
            except ValueError: continue
            if isinstance(v, str) and v[:10] > mx: mx = v[:10]
    return mx or None


def stamp(path, builder, session, src_id, stale):
    with open(path, encoding='utf-8') as fh: doc = json.load(fh)
    meta = {'as_of': session, 'built_at': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), 'builder': f'web/tools/{builder}',
            'run_id': f'cloud-{session}', 'sources': [{'id': src_id, 'as_of': session}], 'frozen': None, 'status': 'OK', 'inputs_stale': stale,
            'cloud': 'rebuilt in the cloud copy by web/tools/cloud_build_fresh.py from the NSE daily files; ETF list and share counts derived '
                     '(design/data/etf_symbols_derived.csv, shares_derived.json); industry map = 8 Nov today_slice.json'}
    if src_id is None: meta.pop('sources')
    doc['_meta'] = meta
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh: json.dump(doc, fh, ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, path)


def withhold_split_caps(path, session):
    """features.json: a name with a split/bonus after the share-count snapshot (cloud_build.corporate_actions) would print a cap off by the
    split ratio (e.g. PASHUPATI 13 Nov 2026: 561.7 Cr for 1,561.7). Its marketCapCr and floatVelocity become null and floatBasis UNAVAILABLE
    (the builder's own no-shares path), and _meta.inputs_stale names each one. Same keys and types as the nightly writes."""
    ca = CB.corporate_actions(session)
    with open(path, encoding='utf-8') as fh: doc = json.load(fh)
    hit = []
    for s, (d, ratio) in sorted(ca.items()):
        row = doc.get('stocks', {}).get(s)
        if row is None or row.get('marketCapCr') is None: continue
        row['marketCapCr'] = None; row['floatVelocity'] = None; row['floatBasis'] = 'UNAVAILABLE'; hit.append(f'{s} ({d}, open/prev close {ratio})')
    if hit:
        snap = json.load(open(CB.SHARES_DERIVED, encoding='utf-8'))['_meta']['source_snapshot']
        doc['_meta'].setdefault('inputs_stale', []).append({'id': 'shares_derived', 'as_of': snap, 'part': 'marketCapCr and floatVelocity withheld '
            f'(null, floatBasis UNAVAILABLE) for {len(hit)} names with a split/bonus after the share-count snapshot: ' + '; '.join(hit)})
        with open(path + '.tmp', 'w', encoding='utf-8') as fh: json.dump(doc, fh, ensure_ascii=False, separators=(',', ':'))
        os.replace(path + '.tmp', path)
    return hit


def run(session, out_dir, only=None):
    os.makedirs(out_dir, exist_ok=True); CB._refuse_public_writes(['--out-dir', out_dir]); done = {}
    for name, (builder, args, out, src_id, stale_spec) in JOBS.items():
        if only and name not in only: continue
        t = time.time(); dst = os.path.join(out_dir, out)
        r = subprocess.run([sys.executable, '-W', 'ignore', os.path.join(H, 'cloud_build.py'), builder, *args(session, dst)], capture_output=True, text=True)
        if r.returncode: raise SystemExit(f'{builder} failed:\n{r.stderr[-2000:]}')
        stale = [{'id': f, 'as_of': feed_last(f, k), 'part': why} for f, k, why in stale_spec]
        if out.endswith('.json'): stamp(dst, builder, session, src_id or 'bhavcopy', stale) if src_id else _note(dst, stale)
        else: _note(os.path.join(dst, '_index.json'), stale)
        if name == 'features':
            w = withhold_split_caps(dst, session)
            if w: print(f'features: market cap withheld for {len(w)} split/bonus names: {", ".join(x.split(" ")[0] for x in w)}', flush=True)
        done[name] = round(time.time() - t, 1); print(f'{name}: {done[name]} s -> {dst}', flush=True)
    if not only or 'cluster_radar' in only:
        t = time.time()
        r = subprocess.run([sys.executable, '-W', 'ignore', os.path.join(H, 'cloud_build_cluster_radar.py'), '--upto', session, '--out-dir', out_dir], capture_output=True, text=True)
        if r.returncode: raise SystemExit(f'cluster_radar failed:\n{r.stderr[-2000:]}')
        rs = _radar_stale(os.path.join(out_dir, 'cluster_radar.json'), session)
        _note(os.path.join(out_dir, 'cluster_radar.json'), rs); _note(os.path.join(out_dir, 'alerts.json'), rs)
        done['cluster_radar'] = round(time.time() - t, 1); print(f'cluster_radar + alerts: {done["cluster_radar"]} s -> {out_dir}', flush=True)
    return done


def _radar_stale(path, session):
    """cluster_radar / alerts (unstamped by the nightly): what this run did not get from a nightly. The emergent-track chain is seeded
    from the checked-in radar's snapshot on the session before this run's window (cluster_radar.Radar.run); sessions after that file's
    session up to `session` were tracked by this run, not by the nightly. The groups come from the 8 Nov today_slice.json."""
    seed_doc = json.load(open(os.path.join(CB.DATA, 'cluster_radar.json'), encoding='utf-8'))
    seed_sess = (seed_doc.get('meta') or {}).get('session'); seed_hist = sorted(seed_doc.get('emergentTrackHistory') or {})
    first = min(json.load(open(path, encoding='utf-8')).get('emergentTrackHistory') or {session: 0})
    snap = max([d for d in seed_hist if d < first], default=None)
    out = [{'id': 'cluster_radar(seed)', 'as_of': seed_sess, 'part': f'emergent-cluster track ids seeded from the checked-in {seed_sess} radar snapshot of '
            f'{snap or "none (fresh ids)"}; sessions after {seed_sess} up to {session} tracked by this cloud run, no nightly ran them'}]
    tax = json.load(open(os.path.join(CB.DATA, 'today_slice.json'), encoding='utf-8'))
    out.append({'id': 'today_slice(taxonomy)', 'as_of': tax.get('session') or (tax.get('_meta') or {}).get('as_of'),
                'part': 'sub-industry / industry / theme membership; a listing after it has no group'})
    return out


def _note(path, stale):
    """Unstamped outputs (rs_quality, footprint/_index): the nightly leaves them unstamped, so only a `_cloud` note is added."""
    with open(path, encoding='utf-8') as fh: doc = json.load(fh)
    doc['_cloud'] = {'built_at': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), 'by': 'web/tools/cloud_build_fresh.py', 'inputs_stale': stale}
    with open(path + '.tmp', 'w', encoding='utf-8') as fh: json.dump(doc, fh, ensure_ascii=False, separators=(',', ':'))
    os.replace(path + '.tmp', path)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--out-dir', required=True); ap.add_argument('--session'); ap.add_argument('--only')
    a = ap.parse_args()
    if not os.environ.get('BHAV'): raise SystemExit('set BHAV to the folder that holds the bhavcopy files')
    import bhav_store as BS
    s = a.session or BS.sessions()[-1][0]
    run(s, a.out_dir, set(a.only.split(',')) if a.only else None)
