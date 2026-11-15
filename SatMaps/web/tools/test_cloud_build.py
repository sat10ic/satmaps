"""Tests for the cloud rebuilders (cloud_build.py, cloud_build_cluster_radar.py, cloud_build_fresh.py; 15 Nov 2026).

Fast checks always run. The parity checks rebuild the 8 Nov 2026 session from the daily files and compare it leaf by leaf with the
checked-in 8 Nov payload; they need BHAV (folder of sec_bhavdata_full_*.csv holding 08112026) and are skipped without it.
Runs under pytest, or without it: `BHAV=<folder> python web/tools/test_cloud_build.py`."""
import csv, json, os, subprocess, sys, tempfile

H = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(H, '..', 'public', 'data'); SAT = os.path.dirname(os.path.dirname(H))
sys.path.insert(0, H)
BHAV = os.environ.get('BHAV')
HAVE_BHAV = bool(BHAV) and os.path.exists(os.path.join(BHAV or '', 'sec_bhavdata_full_08112026.csv'))


class Skip(Exception): pass


def _skip_without_bhav():
    if HAVE_BHAV: return
    try:
        import pytest; pytest.skip('BHAV with the 8 Nov 2026 file not set')
    except ImportError:
        raise Skip('BHAV not set')


def _leaves(a, b, skip=('_meta', '_cloud', 'generated', 'updated')):
    """(equal leaves, all leaves), exact comparison."""
    n = ok = 0; st = [(a, b)]
    while st:
        x, y = st.pop()
        if isinstance(x, dict) and isinstance(y, dict):
            for k in set(x) | set(y):
                if k in skip: continue
                if k in x and k in y: st.append((x[k], y[k]))
                else: n += 1
        elif isinstance(x, list) and isinstance(y, list):
            st.extend(zip(x, y)); n += abs(len(x) - len(y))
        else:
            n += 1; ok += x == y
    return ok, n


def test_refuses_writes_into_public_data():
    import cloud_build as CB
    for argv in (['--out', os.path.join(DATA, 'features.json')], ['--out-dir', os.path.join(DATA, 'footprint')], ['--session', '2026-11-13']):
        try: CB._refuse_public_writes(argv)
        except SystemExit as e: assert 'refused' in str(e)
        else: raise AssertionError(f'not refused: {argv}')
    CB._refuse_public_writes(['--out', os.path.join(tempfile.gettempdir(), 'x.json')])   # a scratch path passes
    CB._refuse_public_writes(['--out-dir', os.path.join(DATA, '..', 'data_fresh')])         # the git-ignored sibling cloud_sync writes


def test_derived_etf_list_is_funds_only():
    import cloud_build as CB
    etf = CB.derived_etfs()
    tax = {r['s'] for r in json.load(open(os.path.join(DATA, 'today_slice.json'), encoding='utf-8'))['rows'] if r.get('s')}
    assert len(etf) == 350, len(etf)
    assert not (etf & tax), sorted(etf & tax)[:5]                     # never drops a classified stock
    assert {'NIFTYBEES', 'GOLDBEES', 'SETFNIF50', 'LIQUIDBETA'} <= etf
    assert not ({'AXISNIFTY', 'SDL26BEES'} & etf)                      # renamed / matured units the 8 Nov list did not hold


def test_shares_derived_matches_feature_caps():
    sh = json.load(open(os.path.join(SAT, 'design', 'data', 'shares_derived.json'), encoding='utf-8'))
    caps = {s: v['marketCapCr'] for s, v in json.load(open(os.path.join(DATA, 'features.json'), encoding='utf-8'))['stocks'].items() if v.get('marketCapCr')}
    assert set(sh['shares']) == set(caps) and sh['_meta']['n'] == len(caps)
    assert all(v > 0 for v in sh['shares'].values())


def test_patch_points_builders_at_derived_inputs():
    _skip_without_bhav()
    import cloud_build as CB, cluster_radar as CR, regime as RG, weights as W, bhav_store as BS
    CB.patch_store_and_shares(); base = CB.patch_etfs()
    assert CR.load_etfs() == base and CB.derived_etfs() <= base
    assert RG.etf_symbols() == {s.upper() for s in base}
    assert W.shares()['RELIANCE'] > 0 and BS.WIDE_DIR.startswith(BHAV)


def _parity(builder, args, payload, min_rate):
    _skip_without_bhav()
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, payload)
        r = subprocess.run([sys.executable, '-W', 'ignore', os.path.join(H, 'cloud_build.py'), builder, *args, '--out', out], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-1500:]
        a = json.load(open(os.path.join(DATA, payload), encoding='utf-8')); b = json.load(open(out, encoding='utf-8'))
    ok, n = _leaves(a, b)
    assert ok / n >= min_rate, f'{payload}: {ok}/{n} = {ok / n:.4%} < {min_rate:.2%}'


def test_parity_member_history_8nov():
    _parity('member_history.py', ['--session', '2026-11-08'], 'member_history.json', 1.0)


def test_parity_kalman_8nov():
    _parity('kalman.py', ['--session', '2026-11-08'], 'kalman.json', 1.0)


def test_parity_rs_quality_8nov():
    _parity('rs_quality.py', ['--upto', '2026-11-08'], 'rs_quality.json', 1.0)


def test_corporate_actions_flag_splits_after_share_snapshot():
    _skip_without_bhav()
    import cloud_build as CB
    ca = CB.corporate_actions('2026-11-13')
    assert ca['PASHUPATI'][0] == '2026-11-13' and abs(ca['PASHUPATI'][1] - 0.4) < 0.02, ca.get('PASHUPATI')
    assert {'CONCORDBIO', 'GNRL', 'KMEW', 'JSWDULUX'} <= set(ca), sorted(ca)
    assert 'PASHUPATI' not in CB.corporate_actions('2026-11-12') and 'RELIANCE' not in ca and len(ca) < 40, len(ca)


def test_withhold_split_caps_keeps_schema():
    _skip_without_bhav()
    import cloud_build_fresh as CF
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'features.json')
        doc = {'_meta': {'inputs_stale': []}, 'stocks': {'PASHUPATI': {'marketCapCr': 561.7, 'floatVelocity': 0.2, 'floatBasis': 'PROXY_35PCT'},
                                                         'RELIANCE': {'marketCapCr': 1.0, 'floatVelocity': 0.1, 'floatBasis': 'PROXY_35PCT'}}}
        json.dump(doc, open(p, 'w'))
        hit = CF.withhold_split_caps(p, '2026-11-13'); out = json.load(open(p))
    assert any(h.startswith('PASHUPATI ') for h in hit)
    assert out['stocks']['PASHUPATI'] == {'marketCapCr': None, 'floatVelocity': None, 'floatBasis': 'UNAVAILABLE'}
    assert out['stocks']['RELIANCE']['marketCapCr'] == 1.0 and out['_meta']['inputs_stale'][0]['id'] == 'shares_derived'


if __name__ == '__main__':
    fails = 0
    for name, fn in [(k, v) for k, v in dict(globals()).items() if k.startswith('test_')]:
        try: fn(); print('PASS', name)
        except Skip as e: print('SKIP', name, e)
        except Exception as e: fails += 1; print('FAIL', name, type(e).__name__, e)   # noqa: BLE001
    sys.exit(1 if fails else 0)
