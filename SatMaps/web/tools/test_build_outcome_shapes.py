"""Tests for build_outcome_shapes.py (16 Nov 2026).

Fast checks on the file (shape, size, words, quantile order, fan order, too-few rule, null playbooks, reproduction flags) always run.
Store checks need BHAV (folder of sec_bhavdata_full_*.csv up to 13 Nov 2026) and are skipped without it; they run on the store cut at
13 Nov 2026 (STALK_UNTIL), the store the audited studies used:
  reproduction: on the studies' own loader (stalk_core.load_panel) MOTION_20 all states = +0.1614 per Rs 1 over 716 trades, seasoned
  +0.1228 over 577, the average stock and all 18 type x state cells equal design/data/asym_map.json by key, study 2's S5 list equals
  explosion_signs.json; the corrected-loader values are recorded beside them;
  half3_path's value on bar k equals asym_core.simulate run with horizon k + 1 (sessions 0..20, 6 evenings);
  the liquid ages used equal liquid_age.liquid_list / liquid_age on the same panel;
  the routing equals build_poly_read.compute's on one window evening;
  byte-stable rebuild;
  store pinned: with no cut set and later daily files in BHAV the build still reads to 13 Nov and gives the same playbooks.
Runs under pytest, or without it: `BHAV=<folder> python3 web/tools/test_build_outcome_shapes.py`."""
import json, os, re, sys

H = os.path.dirname(os.path.abspath(__file__)); SAT = os.path.dirname(os.path.dirname(H))
PUB = os.path.join(SAT, 'web', 'public', 'data')
sys.path.insert(0, H); sys.path.insert(0, os.path.join(SAT, 'tools', 'research'))
BHAV = os.environ.get('BHAV')
HAVE_BHAV = bool(BHAV) and os.path.exists(os.path.join(BHAV or '', 'sec_bhavdata_full_13112026.csv'))
FILE = os.path.join(PUB, 'outcome_shapes.json')
BANNED = re.compile(r"\b(edge|proven|make[s]? money|made money|beats? (a )?random|verdict|significan\w*|alpha|winning|lift|buy now|sell now)\b", re.I)
TIER_CODES = re.compile(r"\b(EDGE|LEAD|NOTHING|MAKES MONEY|BEATS RANDOM ONLY)\b")
STATES = ('rising', 'choppy', 'falling', 'all')


class Skip(Exception): pass


def _skip_without_bhav():
    if HAVE_BHAV: return
    try:
        import pytest; pytest.skip('BHAV with the 13 Nov 2026 file not set')
    except ImportError:
        raise Skip('BHAV not set')


def _doc():
    with open(FILE, encoding='utf-8') as f: return json.load(f)


_C = {}


def _full():
    """the build on the 13 Nov store (both loaders) and its corrected-loader trades"""
    if 'doc' not in _C:
        os.environ['STALK_UNTIL'] = '2026-11-13'
        import build_outcome_shapes as OS
        doc, R = OS.build(log=lambda *a: None)
        _C.update(OS=OS, doc=doc, R=R)
    return _C


# ---------------------------------------------------------------- fast checks
def test_file_shape_size_words():
    assert os.path.getsize(FILE) < 1.5e6, os.path.getsize(FILE)
    d = _doc(); m = d['_meta']
    for k in ('session', 'window', 'definitions', 'sources', 'what_this_is_not', 'reproduction', 'quantile_levels', 'fan_sessions'): assert m.get(k), k
    assert m['window']['first_signal'] == '2025-06-17' and m['window']['last_signal'] == '2026-09-15', m['window']
    assert m['quantile_levels'] == list(range(1, 100, 2)) and m['fan_sessions'] == list(range(21))
    assert m['price_loader'] == 'panel_fixed'
    txt = json.dumps(d, ensure_ascii=False)
    assert not BANNED.search(txt), BANNED.search(txt).group(0)
    assert not TIER_CODES.search(txt), TIER_CODES.search(txt).group(0)
    assert list(d['playbooks']) == ['MOTION_20', 'DAY_TWO', 'RESULTS_OUT', 'JUST_EXPLODED', 'YOUNG', 'BOUNCE', 'IN_MOTION', 'NEAR_HIGH', 'PULLBACK', 'QUIET']
    print(f"   {os.path.getsize(FILE)} bytes")


def test_cells():
    d = _doc(); ncell = 0; thin = []
    for pb, P in d['playbooks'].items():
        if pb in ('RESULTS_OUT', 'JUST_EXPLODED'):
            assert P['states'] is None and P['null_reason'], pb; continue
        assert set(P['states']) == set(STATES), pb
        for part in ('all_stocks', 'seasoned'):
            assert sum(P['states'][s][part]['trades'] for s in STATES[:3]) == P['states']['all'][part]['trades'], (pb, part)
        for s in STATES:
            c = P['states'][s]
            assert c['seasoned']['trades'] <= c['all_stocks']['trades']
            for part in ('all_stocks', 'seasoned'):
                x = c[part]; ncell += 1
                if x['trades'] < 60:
                    assert x['too_few'] and x['dot_pile'] is None and x['path_fan'] is None, (pb, s, part); thin.append(f'{pb}/{s}/{part} ({x["trades"]})'); continue
                assert not x['too_few']
                q = x['dot_pile']['quantiles_per_100']; assert len(q) == 50 and q == sorted(q), (pb, s, part)
                dp = x['dot_pile']; assert q[0] <= dp['median_per_100'] <= q[-1] and 0 <= dp['lost_pct'] <= 100
                f = x['path_fan']
                for k in ('p10', 'p25', 'p50', 'p75', 'p90', 'open_pct'): assert len(f[k]) == 21, (pb, s, k)
                for i in range(21): assert f['p10'][i] <= f['p25'][i] <= f['p50'][i] <= f['p75'][i] <= f['p90'][i], (pb, s, part, i)
                assert all(a >= b for a, b in zip(f['open_pct'], f['open_pct'][1:])), (pb, s, part)
                assert f['stop_level_per_100'] == -100
    print(f'   {ncell} cells; too few to draw: {", ".join(thin) or "none"}')


def test_reproduction_flags():
    R0 = _doc()['_meta']['reproduction']; rep = R0['cells']
    if R0.get('audited_loader_run') is False:          # evening build (--no-audit-loader): no stale audited-loader figure may be shown
        assert all(v['audited_loader'] is None and 'audited_loader_equals_audited' not in v for v in rep.values()), 'audited_loader filled without the run'
        print('   evening build: audited-loader pass not run; its columns are null'); return
    for k in ('MOTION_20', 'MOTION_20_seasoned', 'average_stock', 'S5_whole') + tuple(k for k in rep if k.startswith('B|')):
        assert rep[k]['audited_loader_equals_audited'] is True, (k, rep[k])
    m, s = rep['MOTION_20'], rep['MOTION_20_seasoned']
    assert (m['audited_loader']['trades'], m['audited_loader']['net_r_per_trade']) == (716, 0.1614)
    assert (s['audited_loader']['trades'], s['audited_loader']['net_r_per_trade']) == (577, 0.1228)
    assert sum(1 for k in rep if k.startswith('B|')) == 18
    pb = _doc()['playbooks']['MOTION_20']['states']['all']
    assert (pb['all_stocks']['trades'], pb['seasoned']['trades']) == (m['corrected_loader']['trades'], s['corrected_loader']['trades'])
    assert abs(pb['all_stocks']['dot_pile']['mean_per_100'] - 100 * m['corrected_loader']['net_r_per_trade']) < 0.006
    assert abs(pb['seasoned']['dot_pile']['mean_per_100'] - 100 * s['corrected_loader']['net_r_per_trade']) < 0.006
    big = {k: v.get('corrected_minus_audited_loader_r') for k, v in rep.items() if abs(v.get('corrected_minus_audited_loader_r') or 0) > 0.0005}
    print(f'   audited loader equals the audited files on {len(rep)} figures; corrected loader moves the mean by more than 0.0005R on: {big or "none"}')


# ---------------------------------------------------------------- store checks
def test_rebuild_reproduces_and_is_byte_stable():
    _skip_without_bhav()
    F = _full(); doc = F['doc']
    rep = doc['_meta']['reproduction']['cells']
    assert all(v['audited_loader_equals_audited'] for v in rep.values()), [k for k, v in rep.items() if not v['audited_loader_equals_audited']]
    with open(FILE, encoding='utf-8') as fh: disk = fh.read()
    if _doc()['_meta']['store']['last'] != '2026-11-13': raise Skip('file built on another store')
    assert F['OS'].dumps(doc) == disk, 'rebuild differs from the file on disk'
    print(f'   rebuilt on the 13 Nov store: {len(rep)} audited figures reproduced on the audited loader; equal to the file byte for byte')


def test_half3_path_vs_simulate():
    _skip_without_bhav()
    F = _full(); OS = F['OS']
    import numpy as np
    import panel_fixed as PF, asym_core as A
    from stalk_core import score_day
    P = PF.load_panel(); t0, t1 = OS.window_t(P); n = 0
    for t in np.linspace(t0, t1, 6).astype(int):
        S = score_day(P, int(t)); js = np.where(A.universe(P, int(t), S))[0]; e = int(t) + 1; adr = S['adr'][js]; px = P.AO[e, js]
        st, _, tw, _ = A.apply_bounds(px, A.stop_raw(P, 'LOW3', int(t), js, px, adr), adr)
        ok = np.isfinite(px) & np.isfinite(P.AC[e, js]) & np.isfinite(adr) & (P.AH[e, js] != P.AL[e, js]) & ~tw & np.isfinite(st) & (px - st > 0)
        js, px, st = js[ok], px[ok], st[ok]
        marks, kx = OS.half3_path(P, js, e, px, st)
        for k in range(21):
            g = A.simulate(P, js, e, px, st, fill='open', horizon=k + 1, exits=('HALF3_TRAIL',))['gross']['HALF3_TRAIL']
            assert np.allclose(marks[:, k], g, rtol=0, atol=1e-12, equal_nan=True), (t, k)
        n += js.size
    print(f'   half3_path bar k = simulate(horizon k+1) for k 0..20 on {n} trades over 6 evenings')


def test_store_pinned():
    """the shapes never read past PIN_STORE: STALK_UNTIL is capped there (an earlier cut is kept), and a build with no cut set on a store
    that runs past it gives the same playbooks as the 13 Nov build (added 16 Nov after the audit: unpinned, the 16 Nov store moved one value)"""
    import build_outcome_shapes as OS
    keep = os.environ.pop('STALK_UNTIL', None)
    try:
        assert OS.pinned(lambda: os.environ['STALK_UNTIL']) == OS.PIN_STORE == '2026-11-13'
        os.environ['STALK_UNTIL'] = '2026-06-01'; assert OS.pinned(lambda: os.environ['STALK_UNTIL']) == '2026-06-01'
        os.environ['STALK_UNTIL'] = '2026-12-31'; assert OS.pinned(lambda: os.environ['STALK_UNTIL']) == OS.PIN_STORE
        os.environ.pop('STALK_UNTIL')
        assert 'STALK_UNTIL' not in os.environ
        _skip_without_bhav()
        later = [f for f in os.listdir(BHAV) if f.startswith('sec_bhavdata_full_') and f[22:26] + f[20:22] + f[18:20] > '20261113']
        if not later: raise Skip('no daily file after 13 Nov in BHAV')
        doc, _ = OS.build(log=lambda *a: None, old_loader=False)
    finally:
        if keep is None: os.environ.pop('STALK_UNTIL', None)
        else: os.environ['STALK_UNTIL'] = keep
    assert doc['_meta']['store']['last'] == '2026-11-13'
    assert OS.dumps(doc['playbooks']) == OS.dumps(_full()['doc']['playbooks']), 'shapes moved with a later store'
    assert doc['_meta']['reproduction']['audited_loader_run'] is False and all(v['audited_loader'] is None for v in doc['_meta']['reproduction']['cells'].values())
    print(f'   no cut set, {len(later)} later daily file(s) in BHAV: store read to 2026-11-13, playbooks identical; --no-audit-loader leaves the audited columns null')


def test_liquid_age_and_routing():
    _skip_without_bhav()
    F = _full(); OS, R = F['OS'], F['R']
    import numpy as np
    import panel_fixed as PF, liquid_age as LA, build_poly_read as BP, poly_core as PC
    P = PF.load_panel(); AGE = LA.liquid_age(LA.liquid_list(P))
    assert np.array_equal(R['age'], AGE[R['t'], R['j']]), 'liquid ages differ from liquid_age.liquid_list'
    t = OS.window_t(P)[1]; out = BP.compute(P, t, BP.load_inputs())
    want = {r['sym']: r['playbook']['id'] for r in out['rows']}
    sel = (R['t'] == t) & (R['kind'] == 0); got = {P.syms[j]: PC.PLAYBOOK_IDS[k] for j, k in zip(R['j'][sel], R['pb'][sel])}
    diff = [s for s in got if want.get(s) != got[s]]
    assert not diff, diff[:10]
    print(f'   liquid ages equal liquid_age on {R["age"].size} trades; routing on {P.dates[t]} equals build_poly_read.compute for {len(got)} traded stocks')


if __name__ == '__main__':
    fails = 0
    for name, fn in [(k, v) for k, v in dict(globals()).items() if k.startswith('test_')]:
        try: fn(); print('PASS', name)
        except Skip as e: print('SKIP', name, e)
        except Exception as e:
            fails += 1; import traceback; traceback.print_exc(); print('FAIL', name, repr(e)[:400])
    sys.exit(1 if fails else 0)
