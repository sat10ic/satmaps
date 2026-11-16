"""Tests for build_group_history.py (16 Nov 2026).

Fast checks on the file (shape, size, words, quadrant rule, week order) always run. Store checks need BHAV (folder of sec_bhavdata_full_*.csv
up to 13 Nov 2026) and are skipped without it:
  latest week's 20-session returns, ranks, 60-session returns, above-50 shares and members equal cloud_groups.json for every group;
  10 groups recomputed by plain Python loops (returns, above-50 share, turnover, relative strength) on the latest and a 12-weeks-old week;
  no look-ahead: the store cut at 3 earlier week-ends (STALK_UNTIL, fund label held fixed) gives the same figures for that week;
  byte-stable rebuild.
Runs under pytest, or without it: `BHAV=<folder> python3 web/tools/test_build_group_history.py`."""
import json, math, os, random, re, sys

H = os.path.dirname(os.path.abspath(__file__)); SAT = os.path.dirname(os.path.dirname(H))
PUB = os.path.join(SAT, 'web', 'public', 'data')
sys.path.insert(0, H); sys.path.insert(0, os.path.join(SAT, 'tools', 'research'))
BHAV = os.environ.get('BHAV')
HAVE_BHAV = bool(BHAV) and os.path.exists(os.path.join(BHAV or '', 'sec_bhavdata_full_13112026.csv'))
FILE = os.path.join(PUB, 'group_history.json')
BANNED = re.compile(r"\b(edge|proven|make[s]? money|made money|beats? (a )?random|verdict|significan\w*|alpha|winning|lift|buy now|sell now)\b", re.I)
TIER_CODES = re.compile(r"\b(EDGE|LEAD|NONE|NOTHING|MAKES MONEY|BEATS RANDOM ONLY)\b")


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
    if 'doc' not in _C:
        import build_group_history as GH
        P = GH.CD.load_panel_chainfix(); doc = GH.build(P)
        _C.update(GH=GH, P=P, doc=doc)
    return _C


# ---------------------------------------------------------------- fast checks
def test_file_shape_size_words():
    assert os.path.getsize(FILE) < 1.5e6, os.path.getsize(FILE)
    d = _doc(); m = d['_meta']
    for k in ('session', 'window', 'definitions', 'sources', 'what_this_is_not', 'weeks'): assert m.get(k), k
    assert len(m['weeks']) == 26 and m['weeks'] == sorted(m['weeks']) and m['weeks'][-1] == m['session']
    txt = json.dumps(d, ensure_ascii=False)
    assert not BANNED.search(txt), BANNED.search(txt).group(0)
    assert not TIER_CODES.search(json.dumps({k: v for k, v in d.items() if k != 'stocks'})), 'tier code in the file'
    for lvl, L in d['levels'].items():
        assert L['membership']['as_of'] and L['rows']
        q = {}
        for g, r in L['rows'].items():
            w = r['weekly']
            for k, v in w.items(): assert len(v) == 26, (lvl, g, k)
            for rs, mo, qd in zip(w['rel_strength'], w['momentum'], w['quadrant']):
                want = None if rs is None or mo is None else ('leading' if rs > 0 and mo > 0 else 'fading' if rs > 0 else 'improving' if mo > 0 else 'lagging')
                assert qd == want, (lvl, g, rs, mo, qd)
            if w['quadrant'][-1]: q[w['quadrant'][-1]] = q.get(w['quadrant'][-1], 0) + 1
            if r['latest']:
                for s in r['latest']['members']: assert s in d['stocks'], (g, s)
                assert len(r['latest']['members']) >= 4
        assert q == L['quadrants_latest'], lvl
        rk = [r['weekly']['rank20'][-1] for r in L['rows'].values() if r['weekly']['rank20'][-1] is not None]
        assert sorted(rk) == list(range(1, len(rk) + 1)), lvl
    print(f"   {os.path.getsize(FILE)} bytes; levels {[(k, v['groups']) for k, v in d['levels'].items()]}")


# ---------------------------------------------------------------- store checks
def test_latest_equals_cloud_groups():
    _skip_without_bhav()
    d = _doc()
    with open(os.path.join(PUB, 'cloud_groups.json'), encoding='utf-8') as f: cg = json.load(f)
    if cg['_meta']['session'] != d['_meta']['session']: raise Skip('cloud_groups.json is for another session')
    n = 0
    for lvl, L in cg['levels'].items():
        rows = d['levels'][lvl]['rows']
        assert {r['name'] for r in L['rows']} == {g for g, r in rows.items() if r['latest']}, lvl
        for r in L['rows']:
            w = rows[r['name']]['weekly']; n += 1
            assert (w['ret20_pct'][-1], w['rank20'][-1], w['ret60_pct'][-1], w['above50_pct'][-1], w['members'][-1]) == \
                   (r['ret_20d_pct'], r['rank'], r['ret_60d_pct'], r['above_50d_pct'], r['members_liquid']), (lvl, r['name'])
            assert rows[r['name']]['latest']['members'] == r['liquid_symbols'], (lvl, r['name'])
    print(f'   {n} groups: latest 20-session return, rank, 60-session return, above-50 share and members equal cloud_groups.json')


def _plain(P, U, js, t, k):
    vals = []
    for j in js:
        if not U[j]: continue
        a, b = P.AC[t, j], P.AC[t - k, j]
        if math.isfinite(a) and math.isfinite(b): vals.append((a / b - 1) * 100)
    return (sum(vals) / len(vals)) if len(vals) >= 4 else None


def test_plain_loop_10_groups():
    _skip_without_bhav()
    F = _full(); GH, P, doc = F['GH'], F['P'], F['doc']
    import asym_core as A
    from stalk_core import score_day
    tax, themes, _ = GH.CD.taxonomy(); GM = GH.CD.group_members(P, tax, themes)
    weeks = doc['_meta']['weeks']; dates = [str(x) for x in P.dates]
    rnd = random.Random(16); picks = []
    for lvl in GH.LEVELS:
        names = sorted(g for g, r in doc['levels'][lvl]['rows'].items() if r['latest'])
        picks += [(lvl, g) for g in rnd.sample(names, 3 if lvl in ('industry', 'sub_industry') else 2)]
    for wi in (-1, -13):
        t = dates.index(weeks[wi]); S = score_day(P, t); U = A.universe(P, t, S)
        mk = []
        for j in range(P.N):
            if U[j] and math.isfinite(P.AC[t, j]) and math.isfinite(P.AC[t - 60, j]): mk.append((P.AC[t, j] / P.AC[t - 60, j] - 1) * 100)
        m60 = sum(mk) / len(mk)
        for lvl, g in picks:
            w = doc['levels'][lvl]['rows'][g]['weekly']; js = [int(j) for j in GM[lvl][g]]
            r20, r60 = _plain(P, U, js, t, 20), _plain(P, U, js, t, 60)
            if w['ret20_pct'][wi] is None: assert r20 is None; continue
            assert abs(r20 - w['ret20_pct'][wi]) <= 0.0051 and abs(r60 - w['ret60_pct'][wi]) <= 0.0051, (lvl, g, wi, r20, w['ret20_pct'][wi])
            assert abs((r60 - m60) - w['rel_strength'][wi]) <= 0.011, (lvl, g, wi)
            liq = [j for j in js if U[j]]; ab = 0
            for j in liq:
                xs = [P.AC[u, j] for u in range(t - 49, t + 1) if math.isfinite(P.AC[u, j])]
                if xs and math.isfinite(P.AC[t, j]) and P.AC[t, j] > (sum(xs) / len(xs)) * (1 + 1e-9): ab += 1
            assert abs(100 * ab / len(liq) - w['above50_pct'][wi]) <= 0.051, (lvl, g, wi)
            if wi == -1:
                to = sum(P.TO[t, j] for j in liq if math.isfinite(P.TO[t, j])) / 100
                assert abs(to - doc['levels'][lvl]['rows'][g]['latest']['turnover_today_cr']) <= 0.006, (lvl, g)
    print(f'   10 groups ({", ".join(g for _, g in picks)}) recomputed by plain loops on {weeks[-1]} and {weeks[-13]}: returns, relative strength, above-50 share, turnover agree')


def test_no_look_ahead_cut_store():
    _skip_without_bhav()
    F = _full(); GH, doc = F['GH'], F['doc']
    import asym_core as A
    full_mask = dict(zip(F['P'].syms, A.fund_symbol_mask(F['P'])))
    weeks = doc['_meta']['weeks']; cuts = [weeks[-2], weeks[-9], weeks[-20]]
    old = os.environ.get('STALK_UNTIL')
    try:
        for cut in cuts:
            os.environ['STALK_UNTIL'] = cut
            Pc = GH.CD.load_panel_chainfix(); import numpy as np
            dc = GH.build(Pc, fund_mask=np.array([bool(full_mask.get(s, False)) for s in Pc.syms]))
            assert dc['_meta']['weeks'][-1] == cut
            i_full = weeks.index(cut); n = 0
            for lvl in GH.LEVELS:
                for g, r in dc['levels'][lvl]['rows'].items():
                    wf = doc['levels'][lvl]['rows'].get(g)
                    a = {k: v[-1] for k, v in r['weekly'].items()}
                    b = {k: v[i_full] for k, v in wf['weekly'].items()} if wf else None
                    if b is None: continue          # a group with 4+ liquid members only in weeks before the full file's 26
                    assert a == b, (cut, lvl, g, a, b); n += 1
            print(f'   store cut at {cut}: {n} groups, that week\'s figures equal the full store\'s')
    finally:
        if old is None: os.environ.pop('STALK_UNTIL', None)
        else: os.environ['STALK_UNTIL'] = old


def test_byte_stable():
    _skip_without_bhav()
    F = _full(); GH = F['GH']
    with open(FILE, encoding='utf-8') as fh: disk = fh.read()
    assert GH.dumps(F['doc']) == disk, 'rebuild differs from the file on disk'
    print('   rebuild equals the file on disk byte for byte')


if __name__ == '__main__':
    fails = 0
    for name, fn in [(k, v) for k, v in dict(globals()).items() if k.startswith('test_')]:
        try: fn(); print('PASS', name)
        except Skip as e: print('SKIP', name, e)
        except Exception as e:
            fails += 1; import traceback; traceback.print_exc(); print('FAIL', name, repr(e)[:400])
    sys.exit(1 if fails else 0)
