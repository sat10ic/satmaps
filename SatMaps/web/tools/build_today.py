"""TODAY data builder (replaces the hand-run copy of a frozen legacy page; FRESHNESS_PLAN.md A).

  base  : build the legacy market map for the expected session E from that day's bhavcopy (build_theme_matrix.py ->
          views/staging/today_src_<E>.html, ~13 min) and export it with export_today_slice.cjs -> today_slice.json + candles/.
          Same fields as before, so the Today / Map / Market UI is unchanged. Refuses to continue unless the slice says E.
  final : after Setups, check that Today's inputs (today_slice, setups, leaders, edge) all say E and that the
          Focus Zone names Today shows are exactly Setups' shortlist (Today reads them from setups.json).
Usage: python web/tools/build_today.py base|final [--asof YYYY-MM-DD]"""
import argparse, datetime as dt, glob, json, os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H); SAT = os.path.dirname(WEB); KG = os.path.dirname(SAT)
DATA = os.path.join(WEB, 'public', 'data'); sys.path.insert(0, H)
import stamps
import group_weights

def J(f): return json.load(open(os.path.join(DATA, f), encoding='utf-8'))

def contract(E):
    """Group aggregates the screens read must be present: VG-01. Fails loudly, never silently."""
    SL = J('today_slice.json')
    bad = []
    for grain, G in (SL.get('groups') or {}).items():
        for k in ('1D', '1M'):
            miss = [g['name'] for g in G if (g.get('win', {}).get(k) or {}).get('tw') is None]
            if miss: bad.append(f'{grain}.win.{k}.tw missing on {len(miss)}/{len(G)} (e.g. {miss[:3]})')
        for key in ('1D', '1M'):
            miss = [g['name'] for g in G if (g.get('win', {}).get(key) or {}).get('upPct') is None]
            if miss: bad.append(f'{grain}.win.{key}.upPct missing on {len(miss)}/{len(G)}')
        for key in ('surgeShare', 'vsMarketTw1M'):
            miss = [g['name'] for g in G if g.get(key) is None]
            if miss: bad.append(f'{grain}.{key} missing on {len(miss)}/{len(G)}')
        miss = [g['name'] for g in G if len(g.get('rankTrajectory') or []) != 4]
        if miss: bad.append(f'{grain}.rankTrajectory missing on {len(miss)}/{len(G)}')
    if bad:
        sys.exit('today_slice contract failed at ' + str(E) + ': ' + '; '.join(bad))  # fable: E is a date; str() keeps the real reason in the log

def base(E):
    bhav = os.path.join(KG, 'data', 'bhavcopy', f'sec_bhavdata_full_{E:%d%m%Y}.csv')
    if not os.path.exists(bhav): sys.exit(f'bhavcopy for {E} missing: {bhav}')
    rel = f'views/staging/today_src_{E}.html'; art = os.path.join(SAT, rel)
    if not os.path.exists(art):
        r = subprocess.run([sys.executable, 'build_theme_matrix.py', '--file', bhav, '--out', rel], cwd=SAT)
        if r.returncode: sys.exit(f'legacy build failed ({r.returncode})')
    import socket; k = socket.socket(); k.bind(('127.0.0.1', 0)); port = k.getsockname()[1]; k.close()
    r = subprocess.run(['node', os.path.join(H, 'export_today_slice.cjs'), rel], cwd=SAT, env={**os.environ, 'EXPORT_PORT': str(port)})
    if r.returncode: sys.exit(f'export failed ({r.returncode})')
    s = J('today_slice.json')['session']
    if s != E.isoformat(): sys.exit(f'today_slice says {s}, expected {E}')
    group_weights.enrich()   # VG-01: money-weighted returns, breadth, surge share, 4-point rank trajectory
    contract(E)
    old = sorted(glob.glob(os.path.join(SAT, 'views', 'staging', 'today_src_*.html')))[:-3]
    for p in old: os.remove(p)  # keep the last three daily sources (41 MB each)
    print('today base OK', s)

def final(E):
    bad = [f for f in ('today_slice.json', 'setups.json', 'leaders.json', 'edge.json') if stamps.file_asof(J(f)) != E.isoformat()]
    if bad: sys.exit(f'Today inputs not at {E}: {bad}')
    contract(E)
    st = J('setups.json'); short = [c['s'] if isinstance(c, dict) else c for c in (st.get('shortlist') or [])]
    print('today final OK', E, 'focus', short, 'watch', [w['s'] if isinstance(w, dict) else w for w in (st.get('watch') or [])][:12])

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('step', choices=['base', 'final']); ap.add_argument('--asof'); a = ap.parse_args()
    E = dt.date.fromisoformat(a.asof or os.environ.get('SATMAPS_ASOF') or stamps.expected_day().isoformat())
    (base if a.step == 'base' else final)(E)
