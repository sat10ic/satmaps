"""W4c tests: feature registry gating (only PROVEN may produce ACT), per-stock footprint files + exact AVWAP, RS quality, catalyst layer / stocks in play,
edge stats, refresh wiring. Small synthetic fixtures only (no price history, no feed files are loaded)."""
import ast
import json
import os
import shutil
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import cluster_radar as CR
import edge_stats as ES
import footprint as F
import footprint_build as FB
import in_play as IP
import registry as RG
import rs_quality as RQ
import snipe_ledger as SL
import snipes as SN
from footprint import Bar
from test_w3_snipes import leader_panel, scan as lp_scan

H = os.path.dirname(os.path.abspath(__file__))
SAT = os.path.abspath(os.path.join(H, '..', '..'))


# ------------------------------------------------------------------ fixtures
def walk_bars(n, seed=1, drift=0.0, vol=0.01, scale=200, tail=None):
    """n quiet random-walk bars, liquid (turnover ~200 lakh). `tail(bars)` may edit the list in place."""
    rng = np.random.default_rng(seed); px = 100.0; bars = []
    for k in range(n):
        o = px; c = px * (1 + rng.normal(drift, vol)); h = max(o, c) * 1.005; l = min(o, c) * 0.995
        qty = int((1000 + rng.integers(0, 200)) * scale); dq = int(qty * (0.4 + 0.2 * rng.random())); avg = (h + l + c) / 3
        bars.append(Bar(o=o, h=h, l=l, c=c, prev=px, avg=avg, qty=qty, turn=qty * avg / 1e5, trades=int(1000 + rng.integers(0, 100)), dq=dq)); px = c
    if tail: tail(bars)
    return bars


def synth_ctx(bars_by_sym, n=None, end='2026-10-23'):
    n = n or len(next(iter(bars_by_sym.values())))
    dates = pd.bdate_range(end=end, periods=n).strftime('%Y-%m-%d').tolist()
    S = {s: CR.StockData(s, b) for s, b in bars_by_sym.items()}
    i = n - 1
    mkt = [None] + [float(np.mean([S[s].ret[j] for s in S if S[s].ret[j] is not None] or [0.0])) for j in range(1, n)]
    liquid = sorted(s for s in S if S[s].bars[i] is not None and S[s].liq(i)[0])
    return SimpleNamespace(S=S, dates=dates, N=n, i=i, session=dates[i], mkt=mkt, liquid=liquid, tax={}, load_seconds=0.0)


def reg_file(tmp_path, status):
    src = tmp_path / 'evidence.txt'
    src.write_text('n=500 trades verified in source file', encoding='utf-8')
    p = tmp_path / 'feature_registry.json'
    feat = dict(id=SN.FEATURE_ID, name='LP', status=status, role='gate+rank', evidence='e',
                n=500, ciLow=0.05, last12mMeanR=0.1, source=str(src), meanR=0.2)
    p.write_text(json.dumps(dict(schema='x', features=[feat])), encoding='utf-8')
    return str(p)


# ------------------------------------------------------------------ registry
def test_only_proven_may_act(tmp_path):
    for st in ('PROVEN', 'PROMISING', 'UNPROVEN', 'UNTESTED', 'REJECTED'):
        p = reg_file(tmp_path, st)
        assert RG.status(SN.FEATURE_ID, p) == st and RG.can_act(SN.FEATURE_ID, p) is (st == 'PROVEN')
    p = reg_file(tmp_path, 'PROVEN')
    assert RG.status('not_in_the_file', p) == 'UNREGISTERED' and RG.can_act('not_in_the_file', p) is False
    assert RG.status(SN.FEATURE_ID, str(tmp_path / 'missing.json')) == 'UNREGISTERED' and RG.can_act(SN.FEATURE_ID, str(tmp_path / 'missing.json')) is False
    bad = tmp_path / 'bad.json'; bad.write_text('{not json', encoding='utf-8')
    assert RG.can_act(SN.FEATURE_ID, str(bad)) is False and RG.LAST_ERROR


def test_live_registry_has_lp_proven_and_nothing_new_proven():
    assert RG.status('lp_post_flush') == 'UNPROVEN'
    for f in RG.W4C_FEATURES:
        assert RG.status(f['id']) in RG.STATUSES, f['id']                 # every W4c analytic is registered in the live file
        assert f['status'] == 'UNTESTED' and f['role'] == 'display'       # ... as UNTESTED, display only
    for fid in set(IP.FEATURE.values()):
        assert fid in {f['id'] for f in RG.W4C_FEATURES}                   # every catalyst feature id exists in the registry set


def test_w4c_registry_entries_unique_and_sources_exist():
    ids = [f['id'] for f in RG.W4C_FEATURES]
    assert len(ids) == len(set(ids)) >= 16
    for f in RG.W4C_FEATURES:
        assert os.path.exists(os.path.join(SAT, f['source'])), f['source']


def test_register_adds_missing_and_never_edits_existing(tmp_path):
    p = reg_file(tmp_path, 'PROVEN')
    added = RG.register(RG.W4C_FEATURES, p)
    assert set(added) == {f['id'] for f in RG.W4C_FEATURES}
    assert RG.status(SN.FEATURE_ID, p) == 'PROVEN'                          # existing entry untouched
    assert RG.register(RG.W4C_FEATURES, p) == []                            # idempotent
    clash = dict(RG.W4C_FEATURES[0], status='PROVEN')
    assert RG.register([clash], p) == [] and RG.status(clash['id'], p) == 'UNTESTED'


def test_snipes_attach_evidence_and_withhold_act_unless_proven(tmp_path, monkeypatch):
    p, _ = leader_panel()
    monkeypatch.setattr(RG, 'PATH', reg_file(tmp_path, 'PROVEN'))
    out = lp_scan(p)
    assert out['status'] == 'ACT' and out['candidates'] and all(c['status'] == 'ACT' for c in out['candidates'])
    assert all(c['evidence']['status'] == 'PROVEN' and c['evidence']['feature'] == 'lp_post_flush' for c in out['candidates']) and out['evidence']['status'] == 'PROVEN'
    for st in ('PROMISING', 'UNPROVEN', 'UNTESTED', 'REJECTED'):
        monkeypatch.setattr(RG, 'PATH', reg_file(tmp_path, st))
        out = lp_scan(p)
        assert out['regime']['state'] == 'STRIKE' and out['candidates']
        assert out['status'] == 'STALK' and all(c['status'] == 'STALK' for c in out['candidates']), st      # the rule: only PROVEN produces ACT
        assert all(c['evidence']['status'] == st for c in out['candidates'])
        assert any('ACT withheld' in n for n in out['notes']) and all(any('ACT withheld' in x for x in c['reasons']) for c in out['candidates'])
        recs, _ = SL.make_records(out)
        assert len(recs) == len(out['candidates']) and all(r['status'] == 'STALK' for r in recs)             # still recorded in the ledger
    monkeypatch.setattr(RG, 'PATH', str(tmp_path / 'gone.json'))                                              # no registry: fail closed
    out = lp_scan(p)
    assert out['status'] == 'STALK' and all(c['status'] == 'STALK' and c['evidence']['status'] == 'UNREGISTERED' for c in out['candidates'])


def test_status_for_default_keeps_the_old_contract():
    assert [SN.status_for(s) for s in ('STRIKE', 'RECOVERY', 'NORMAL', 'FLUSH', 'UNKNOWN')] == ['ACT', 'STALK', 'STALK', 'STALK', 'UNKNOWN']
    assert SN.status_for('STRIKE', False) == 'STALK' and SN.status_for('UNKNOWN', True) == 'UNKNOWN'


# ------------------------------------------------------------------ footprint file: shared assembly, AVWAP, schema
def test_footprint_dict_is_the_one_assembly():
    bars = walk_bars(120, seed=3)
    prep = F.Prep(bars); dates = [f'd{k:03d}' for k in range(120)]
    a = SN.footprint_dict(prep, dates, 20)
    assert len(a['strip']) == 20 and set(a['strip'][0]) == {'d', 'cls', 'dvz', 'tz', 'ls'} and a['strip'][-1]['d'] == 'd119' and a['session'] == 'd119'
    assert a['latest'] == a['strip'][-1]['cls'] and set(a) == {'session', 'latest', 'reason', 'dvz', 'tz', 'ls', 'svz', 'dcr', 'strip', 'source'}
    b = SN.footprint_dict(prep, dates, 60, extra=True)
    assert len(b['strip']) == 60 and set(b['strip'][0]) == {'d', 'cls', 'dvz', 'tz', 'ls', 'svz', 'dcr', 'ret'} and b['strip'][-20:][0]['d'] == a['strip'][0]['d']
    assert [x['cls'] for x in b['strip'][-20:]] == [x['cls'] for x in a['strip']]


def _sd(bars):
    return CR.StockData('X', bars)


def _manual_avwap(bars, anchor, upto):
    num = sum(b.avg * b.qty for b in bars[anchor:upto + 1]); den = sum(b.qty for b in bars[anchor:upto + 1])
    return num / den


def test_avwap_rail_is_exact_sum_avg_qty_over_qty():
    bars = walk_bars(80, seed=5); sd = _sd(bars); A, _ = sd.chain(); i = len(bars) - 1
    rail, why = FB.avwap_rail(sd, A, 30, i, 70)
    assert why is None and rail['n'] == i - 30 + 1
    assert rail['px'] == pytest.approx(_manual_avwap(bars, 30, i), rel=1e-12)
    pts = dict(rail['pts'])
    assert sorted(pts) == list(range(70, i + 1)) and pts[75] == pytest.approx(_manual_avwap(bars, 30, 75), rel=1e-12)


def test_avwap_rail_restates_quantities_across_a_split_exactly():
    bars = []
    for k in range(20):                                   # 10 sessions at 100, then a 2:1 split: price 50, double the shares, PREV_CLOSE adjusted
        pre = k < 10; px = 100.0 if pre else 50.0; q = 1000 if pre else 2000
        bars.append(Bar(o=px, h=px * 1.01, l=px * 0.99, c=px, prev=px, avg=px, qty=q, turn=q * px / 1e5, trades=500, dq=q // 2))
    sd = _sd(bars); A, _ = sd.chain()
    rail, why = FB.avwap_rail(sd, A, 0, 19, 0)
    assert why is None and rail['px'] == pytest.approx(50.0, rel=1e-9)                 # sum(value)=2e6... / (2000 x 10 restated + 40000) on today's scale
    assert dict(rail['pts'])[9] == pytest.approx(50.0, rel=1e-9)                       # pre-split sessions alone, restated to today's scale: 100 / 2


def test_avwap_rail_fails_closed():
    bars = walk_bars(60, seed=2)
    bars[40].avg = None
    sd = _sd(bars); A, _ = sd.chain()
    assert FB.avwap_rail(sd, A, 30, 59, 50) == (None, 'missing_avg_price_or_quantity')
    bars = walk_bars(60, seed=2)
    bars[45] = Bar(o=50, h=51, l=49, c=50, prev=bars[44].c, avg=50, qty=1000, turn=1.0, trades=100, dq=500)       # unadjusted split: close / PREV_CLOSE ~ 0.5
    sd = _sd(bars); A, _ = sd.chain()
    assert FB.avwap_rail(sd, A, 30, 59, 50)[1] == 'price_break_or_missing_prev_close'
    assert FB.avwap_rail(sd, A, 46, 59, 50)[0] is not None                              # an anchor after the break is fine
    assert FB.avwap_rail(sd, A, None, 59, 50) == (None, 'no_anchor') and FB.avwap_rail(sd, A, 70, 59, 50) == (None, 'no_anchor')


def test_pivots_and_event_anchor():
    def tail(bars):
        bars[120].h = bars[120].c * 1.5; bars[200].l = bars[200].c * 0.6
    bars = walk_bars(260, seed=7, tail=tail); sd = _sd(bars); A, _ = sd.chain()
    assert FB.pivots(sd, A, 259) == (120, 200)
    assert FB.pivots(_sd(bars[:150]), _sd(bars[:150]).chain()[0], 149) == (None, None)       # < 200 valid bars
    dates = ['2026-10-19', '2026-10-20', '2026-10-21', '2026-10-22', '2026-10-23']
    assert FB.event_anchor(dates, '2026-10-21', 'After') == 3 and FB.event_anchor(dates, '2026-10-21', 'During') == 2
    assert FB.event_anchor(dates, '2026-10-24', 'Holiday') is None                           # next session not loaded yet
    assert FB.event_anchor(dates + ['2026-10-26'], '2026-10-24', 'Holiday') == 5
    assert FB.event_anchor(dates, '2026-10-21', None) is None and FB.event_anchor(dates, '2026-10-01', 'After') is None
    assert FB.event_anchor(dates, '2026-10-22', 'Pre') == 3


def test_build_stock_schema_and_optional_blocks():
    up = walk_bars(300, seed=11, drift=0.002)

    def fall(bars):                                          # last 3 sessions: -2% each, a clear fall of more than 1 ADR
        for k in (-3, -2, -1):
            b = bars[k]; prev = bars[k - 1].c
            b.prev, b.o, b.c = prev, prev, prev * 0.98; b.h, b.l = prev * 1.002, b.c * 0.995; b.avg = (b.h + b.l + b.c) / 3
    down = walk_bars(300, seed=12, tail=fall)
    short = walk_bars(120, seed=13)
    ctx = synth_ctx({'UP': up, 'DOWN': down}, 300)
    ctx.mkt = [0.0] * 300
    d_up = FB.build_stock('UP', ctx.S['UP'], ctx, {})
    for k in ('session', 'latest', 'dvz', 'tz', 'svz', 'ls', 'dcr', 'strip', 'source'): assert k in d_up                      # the footprint.tsx contract
    assert len(d_up['strip']) == 60 and d_up['strip'][-1]['d'] == ctx.session and d_up['strip'][0]['d'] < d_up['strip'][-1]['d']
    assert set(d_up['strip'][-1]) == {'d', 'cls', 'dvz', 'tz', 'ls', 'svz', 'dcr', 'ret'}
    assert 'forensics' not in d_up                                                                                            # a rising stock: block omitted, not null
    assert set(d_up['avwap']) == {'high52', 'baseLow'} and all(set(r) == {'date', 'px', 'series'} and r['series'] for r in d_up['avwap'].values())
    d_dn = FB.build_stock('DOWN', ctx.S['DOWN'], ctx, {})
    fx = d_dn['forensics']
    assert isinstance(fx['label'], str) and fx['label'] in ('BETA_FLUSH', 'RETAIL_SHAKEOUT', 'DISTRIBUTION', 'MIXED') and fx['stockRet'] < -5
    assert fx['damageAdr'] >= 0 and None not in fx.values()
    ev = {'UP': dict(filing_day=ctx.dates[-30], timing='During', quarter_label='Q22027')}
    d_ev = FB.build_stock('UP', ctx.S['UP'], ctx, ev)
    assert d_ev['avwap']['event']['date'] == ctx.dates[-30] and d_ev['avwap']['event']['px'] == pytest.approx(_manual_avwap(up, 270, 299), abs=0.006)
    ctx2 = synth_ctx({'SHORT': short}, 120); ctx2.mkt = [0.0] * 120
    d_sh = FB.build_stock('SHORT', ctx2.S['SHORT'], ctx2, {})
    assert 'avwap' not in d_sh and len(d_sh['strip']) == 60                                                                   # no pivot with < 200 bars: omitted, not null-filled
    why = {}
    FB.build_stock('SHORT', ctx2.S['SHORT'], ctx2, {}, why)
    assert why == {('high52', 'no_anchor'): 1, ('baseLow', 'no_anchor'): 1}


def test_footprint_run_writes_files_index_and_removes_stale(tmp_path):
    ctx = synth_ctx({'AAA': walk_bars(300, 21), 'B&B': walk_bars(300, 22), 'CON': walk_bars(300, 23)}, 300); ctx.mkt = [0.0] * 300
    out = tmp_path / 'fp'; out.mkdir(); (out / 'GONE.json').write_text('{}')
    res = FB.run(write=True, out_dir=str(out), ctx=ctx, results={})
    assert res['files'] == 2 and res['skippedNames'] == ['CON'] and res['staleRemoved'] == 1                                  # reserved Windows name skipped, stale file removed
    assert sorted(os.listdir(out)) == ['AAA.json', 'B&B.json', '_index.json']
    idx = json.loads((out / '_index.json').read_text()); assert idx['session'] == ctx.session and set(idx['stocks']) == {'AAA', 'B&B'} and idx['n'] == 2
    assert json.loads((out / 'AAA.json').read_text())['session'] == ctx.session


# ------------------------------------------------------------------ RS quality
def test_rs_fp_share_and_its_fail_closed_cases():
    n, i = 70, 69
    mkt = [0.0] * n; rets = [0.5] * n; classes = ['QUIET'] * n
    for j in range(i - 62, i + 1):
        if (j - (i - 62)) % 3 == 0: rets[j] = 2.0; classes[j] = 'ACCUMULATION'
    f = RQ.rs_fp(rets, mkt, classes, i, 1.0)
    assert f['days'] == 63 and f['earnedDays'] == 21 and f['rsFp'] == pytest.approx(42.0 / 63.0)
    assert f['total'] == pytest.approx(63.0) and f['earned'] == pytest.approx(42.0)
    assert RQ.rs_fp([0.001] * n, mkt, classes, i, 1.0)['rsFp'] is None                                        # 63d excess under 1 ADR: the ratio means nothing
    cl2 = list(classes); cl2[i - 62:i - 40] = [None] * 22
    assert RQ.rs_fp(rets, mkt, cl2, i, 1.0)['rsFp'] is None                                                    # coverage 41/63 < 80%
    assert RQ.rs_fp(rets, mkt, classes, i, None)['rsFp'] is None


def test_rs_cons_blocks_and_capture():
    n, i = 80, 79
    mkt = [0.0] * n; rets = [0.0] * n
    for b in range(13):                                                      # 9 of the 13 five-session blocks beat the market
        for j in range(i - 5 * b - 4, i - 5 * b + 1): rets[j] = 0.2 if b not in (1, 4, 7, 10) else -0.2
    assert RQ.rs_cons(rets, mkt, i) == (9, 13)
    r2 = list(rets); r2[i - 7] = None; r2[i - 33] = None
    assert RQ.rs_cons(r2, mkt, i) == (8, 11)
    r3 = list(r2); r3[i - 12] = None
    assert RQ.rs_cons(r3, mkt, i) is None                                    # fewer than 11 complete blocks
    m = [1.0 if k % 2 == 0 else -1.0 for k in range(130)]
    s = [2.0 * x if x > 0 else 0.5 * x for x in m]
    assert RQ.capture(s, m, 129) == (pytest.approx(2.0), pytest.approx(0.5))
    assert RQ.capture(s[:30], m[:30], 29) == (None, None)


def test_classify_truth_table_and_precedence():
    c = RQ.classify
    assert c(80, 0.6, 85, 1.0, True, 2.0)[0] == 'SPENT'
    assert c(80, 0.1, 85, 1.5, True, 2.0)[0] == 'SPENT'                      # SPENT before BORROWED
    assert c(80, 0.6, 85, 1.0, False, 2.0) == (None, 'no rule fits')         # stretched but no distribution: not SPENT; stretched: not FRESH
    assert c(75, 0.1, 50, 1.5, False, 0.5)[0] == 'BORROWED'
    assert c(75, 0.7, 50, 1.0, False, 1.5)[0] == 'FRESH_EARNED'
    assert c(75, 0.7, 50, 1.0, False, 0.5)[0] is None                         # no pullback
    assert c(20, None, None, None, None, None)[0] == 'LAGGARD'
    assert c(75, None, 50, 1.0, False, 1.5) == (None, 'missing: rs_fp')       # a high-RS stock with a missing input is not guessed
    assert c(None, 0.7, 50, 1.0, False, 1.5) == (None, 'missing: rs63')
    assert c(55, 0.7, 50, 1.0, False, 1.5)[0] is None                         # mid RS


def test_stretch_percentile_and_pullback():
    def tail(bars):
        px = bars[-21].c
        for k in range(-20, 0):
            b = bars[k]; prev = px; px *= 1.03
            b.prev, b.o, b.c = prev, prev, px; b.h, b.l = px * 1.002, prev * 0.998
    bars = walk_bars(300, seed=4, vol=0.003, tail=tail); sd = _sd(bars)
    pct, st, n = RQ.stretch_percentile(sd, 299)
    assert n >= 200 and pct >= 90.0 and st > 2
    assert RQ.pullback_adr(sd, 299) == pytest.approx(0.0)                     # at its 10-session high
    assert RQ.stretch_percentile(_sd(bars[:150]), 149)[0] is None


def test_rs_quality_build_on_synthetic_ctx():
    syms = {f'S{k}': walk_bars(300, seed=30 + k, drift=0.0004 * (k - 4)) for k in range(9)}
    ctx = synth_ctx(syms, 300)
    doc = RQ.build(ctx)
    assert len(doc['stocks']) == 9 and doc['meta']['session'] == ctx.session and 'PROVISIONAL' in doc['meta']['status']
    for s, row in doc['stocks'].items():
        assert row['state'] in (None, *RQ.STATES) and (row['rs63'] is None or 0 <= row['rs63'] <= 100)
        assert row['rsCons'] is None or 0 <= row['rsCons'] <= 1
    best = max(doc['stocks'].values(), key=lambda r: r['rs63'] or -1); worst = min(doc['stocks'].values(), key=lambda r: r['rs63'] if r['rs63'] is not None else 1e9)
    assert best['rs63'] == 100.0 and worst['rs63'] == 0.0
    json.dumps(doc)


# ------------------------------------------------------------------ catalyst layer / stocks in play
def _bar(k, scale=200):
    qty = (1000 + (k % 5) * 20) * scale; dq = (500 + (k % 7) * 10) * scale
    return Bar(o=100.0, h=101.0, l=99.0, c=100.0 + (k % 2) * 0.1, prev=100.0, avg=100.0, qty=qty, turn=qty * 100.0 / 1e5, trades=1000 + (k % 3) * 10, dq=dq)


def _stock(last=None, scale=200, n=100):
    bars = [_bar(k, scale) for k in range(n)]
    if last:
        b = Bar(**{**dict(o=100, h=101, l=99, c=100, prev=100, avg=100, qty=1000 * scale, turn=1000 * scale * 100.0 / 1e5, trades=1000, dq=500 * scale), **last})
        bars.append(b)
    return bars


ACC = dict(o=100.0, h=103.0, l=99.5, c=102.5, avg=101.5, qty=2500 * 200, turn=2500 * 200 * 101.5 / 1e5, dq=1500 * 200)
DIS = dict(o=100.0, h=101.0, l=98.5, c=98.8, avg=99.8, qty=2500 * 200, turn=2500 * 200 * 99.8 / 1e5, dq=1500 * 200)
LOCK = dict(o=105.0, h=105.0, l=105.0, c=105.0, prev=100.0, avg=105.0)


def play_ctx():
    syms = {'SYMA': _stock(ACC), 'SYMB': _stock(dict(c=100.0)), 'SYMC': _stock(DIS), 'SYMD': _stock(LOCK), 'SYME': _stock(dict(c=100.0)),
            'SYMF': _stock(dict(c=100.0), scale=1)}
    ctx = synth_ctx(syms, 101); ctx.tax = {'SYMA': dict(sub='Sugar')}
    return ctx


def play_feeds(E='2026-10-23'):
    prev = '2026-10-22'
    results = [dict(symbol='SYMA', filing_day=E, timing='After', quarter_label='Q22027', revenue_yoy=12, eps_yoy=20, quality='Strong', nse_filed_at=f'{E}T16:40:00'),
               dict(symbol='SYMD', filing_day=E, timing='During', quarter_label='Q22027', period_end='2026-09-30', nse_filed_at=f'{E}T12:00:00'),
               dict(symbol='SYMB', filing_day=prev, timing='After'),                                     # yesterday's: not for tomorrow
               dict(symbol='SYMC', filing_day='2026-10-26', timing='During'),                            # filed after the next open: never read
               dict(symbol='SYMF', filing_day=E, timing='After'),                                        # illiquid: counted and named, not listed
               dict(symbol='SYME', filing_day=E, timing='After', isUpcoming=True)]                       # a projection, not a filing
    ann = [dict(kind='ANNOUNCEMENT', symbol='SYMC', category='Bagging/Receiving of orders/contracts', ts=f'{E}T16:05:00', attachment='u'),
           dict(kind='ANNOUNCEMENT', symbol='SYMA', category='Bagging/Receiving of orders/contracts', ts=f'{E}T08:00:00'),     # pre-open: already in today's candle
           dict(kind='BOARD_MEETING', symbol='SYMB', ts='2026-10-10T10:00:00', is_results=True, meeting_date='2026-10-27', purpose='Financial Results'),
           dict(kind='BOARD_MEETING', symbol='SYME', ts='2026-10-10T10:00:00', is_results=True, meeting_date='2026-10-28', purpose='Financial Results'),
           dict(kind='BOARD_MEETING', symbol='SYMC', ts='2026-10-10T10:00:00', is_results=True, meeting_date='2026-10-27', purpose='Financial Results'),
           dict(kind='BOARD_MEETING', symbol='SYMC', ts='2026-10-20T10:00:00', is_results=True, meeting_date='2026-11-12', purpose='Financial Results'),   # postponed out of the window
           dict(kind='BOARD_MEETING', symbol='SYMA', ts='2026-10-10T10:00:00', is_results=True, meeting_date='2026-10-29')]       # 4 sessions ahead: outside
    deals = [dict(date=E, symbol='SYMB', client='ABC MUTUAL FUND', client_class='MF', side='BUY', value_cr=50.0, round_trip=False),
             dict(date=E, symbol='SYMB', client='XYZ FPI', client_class='FPI', side='SELL', value_cr=10.0, round_trip=False),
             dict(date=E, symbol='SYMB', client='SOME BROKER', client_class='BROKER_PROP', side='BUY', value_cr=99.0, round_trip=False),
             dict(date=E, symbol='SYMA', client='RT FPI', client_class='FPI', side='BUY', value_cr=70.0, round_trip=True),
             dict(date=prev, symbol='SYMA', client='OLD MF', client_class='MF', side='BUY', value_cr=70.0, round_trip=False)]
    pit = dict(symbol='SYMC', person_name='P1', trade_from=prev, trade_to=prev, quantity=100000.0, value=12000000.0, acq_disp='ACQ', mode='Market Purchase', is_promoter=True, filed_date=E)
    insider = [pit, dict(pit), dict(pit, symbol='SYME', person_name='P2', value=100000.0, quantity=1000.0),
               dict(symbol='SYMB', person_name='D1', trade_from=prev, trade_to=prev, quantity=10.0, value=90000000.0, acq_disp='ACQ', mode='Market Purchase', is_promoter=False, filed_date=E)]
    fo = [dict(date=d, symbol='SYMA', oi_chg_pct=(0.4 if k % 2 else -0.4), basis_pct=0.3) for k, d in enumerate(pd.bdate_range(end='2026-10-22', periods=25).strftime('%Y-%m-%d'))]
    fo.append(dict(date=E, symbol='SYMA', oi_chg_pct=8.0, basis_pct=0.4))
    return dict(results=results, ann=ann, deals=deals, insider=insider, fo=fo)


def play_radar(E='2026-10-23'):
    return dict(meta=dict(session=E), lenses=dict(sub=dict(groups=[dict(name='Sugar', state='EMERGING', rank=3, members=['SYMA', 'SYMB'], metrics=dict(accBreadth=dict(pct=40))),
                                                                       dict(name='Other', state='ACTIVE', members=['SYMB'])])))


def play_registry(E='2026-10-23'):
    return dict(feeds={name: dict(status='OK', asof=E, row_count=10, max_lag_days=4) for name in IP.FEED_KEYS})


def test_catalyst_layer_scores_and_ranks_the_evening_list():
    ctx = play_ctx()
    assert 'SYMF' not in ctx.liquid and {'SYMA', 'SYMB', 'SYMC', 'SYMD', 'SYME'} <= set(ctx.liquid)
    doc = IP.build(ctx, feeds=play_feeds(), radar_doc=play_radar(), rs_doc={}, regime=dict(state='STRIKE', daysSinceFlush=1, source='test'), fno=set(), feed_registry=play_registry())
    rows = {x['s']: x for x in doc['rows']}
    assert set(rows) == {'SYMA', 'SYMB', 'SYMC', 'SYMD'} and doc['meta']['nextSession'] == '2026-10-26'
    a = rows['SYMA']
    assert {c['type'] for c in a['catalysts']} == {'RESULTS_AFTER', 'FNO_LONG_BUILDUP', 'CLUSTER_ACCUM'}
    assert a['footprint']['cls'] == 'ACCUMULATION' and a['parts']['catalystWeight'] == 6.0 and a['parts']['footprintMult'] == 1.5 and a['parts']['regimeMult'] == 1.0
    assert a['score'] == 9.0 and a['verdict'] == 'IN PLAY' and a['rank'] == 1                                  # (3 + 1 + 2) x 1.5 x 1 x 1
    assert all(c['evidence'] == 'UNTESTED' for c in a['catalysts']) and a['sub'] == 'Sugar'
    b = rows['SYMB']
    assert {c['type'] for c in b['catalysts']} == {'INSTITUTION_BUY', 'INSIDER_BUY'} and next(c for c in b['catalysts'] if c['type'] == 'INSTITUTION_BUY')['netCr'] == 40.0
    assert b['score'] == pytest.approx((3.0 + 1.0) * 1.0) and b['eventAhead']['sessionsAhead'] == 2 and b['eventAhead']['meetingDate'] == '2026-10-27'
    c = rows['SYMC']
    assert {x['type'] for x in c['catalysts']} == {'ORDER_WIN', 'PROMOTER_BUY'} and c['footprint']['cls'] == 'DISTRIBUTION' and c['score'] == 0.0 and c['verdict'] == 'AVOID'
    d = rows['SYMD']
    assert d['buyable'] == 'NO' and d['verdict'] == 'UNBUYABLE' and 'UNBUYABLE' in ' '.join(d['reasons']) and '105.00' in ' '.join(d['reasons'])
    assert d['parts']['footprintAssumed'] is True and d['catalysts'][0]['weight'] == 1.5 and d['score'] == 1.5          # During filing x0.5; unknown class scored neutral and flagged
    assert [x['s'] for x in doc['rows']] == ['SYMA', 'SYMB', 'SYMD', 'SYMC']                                           # IN PLAY by score, then UNBUYABLE, then AVOID
    ev = {e['s']: e for e in doc['eventsAhead']}
    assert set(ev) == {'SYMB', 'SYME'} and 'SYMC' not in ev and 'SYMA' not in ev and ev['SYME']['inPlayToday'] is False and ev['SYMB']['inPlayToday'] is True and ev['SYME']['sessionsAhead'] == 3 and 'SYME' not in rows
    assert 'SYMF' in {n['s'] for n in doc['meta']['excluded']['names']} and doc['meta']['excluded']['byCatalyst'] == {'RESULTS_AFTER': 1}
    assert doc['meta']['counts']['insiderBelowFloor'] == 1                                                              # P2's Rs 1 lakh purchase is under the Rs 25 lakh floor
    assert all(x['verdict'] in ('IN PLAY', 'UNBUYABLE', 'AVOID') for x in doc['rows']) and 'ACT' not in json.dumps(doc['rows']).replace('ACCUMULATION', '')
    json.dumps(doc)


def test_in_play_regime_multiplier_and_stale_inputs():
    ctx = play_ctx()
    kw = dict(feeds=play_feeds(), radar_doc=play_radar(), rs_doc={}, fno=set(), feed_registry=play_registry())
    flush = IP.build(ctx, regime=dict(state='FLUSH', daysSinceFlush=0, source='t'), **kw)
    assert {x['s']: x['score'] for x in flush['rows']}['SYMA'] == 4.5 and flush['meta']['regime']['multiplier'] == 0.5      # halved, never zero
    unk = IP.build(ctx, regime=dict(state='UNKNOWN', daysSinceFlush=None, source='t'), **kw)
    assert {x['s']: x for x in unk['rows']}['SYMA']['parts']['regimeAssumed'] is True
    stale = IP.build(ctx, regime=dict(state='STRIKE', daysSinceFlush=1, source='t'), **dict(kw, radar_doc=play_radar('2026-10-22')))
    assert 'CLUSTER_ACCUM' not in {c['type'] for x in stale['rows'] for c in x['catalysts']} and any('cluster_radar.json is for 2026-10-22' in n for n in stale['meta']['notes'])


def test_catalyst_collectors_timing_rules():
    cal = IP.Cal('2026-10-23', pd.bdate_range(end='2026-10-23', periods=5).strftime('%Y-%m-%d').tolist())
    assert cal.nxt == {1: '2026-10-26', 2: '2026-10-27', 3: '2026-10-28'} and cal.prev == '2026-10-22' and cal.cutoff == '2026-10-26T09:15:00'
    res = IP.results_catalysts([dict(symbol='H', filing_day='2026-10-24', timing='Holiday'), dict(symbol='P', filing_day='2026-10-23', timing='Pre'),
                                dict(symbol='N', filing_day='2026-10-26', timing='Holiday'), dict(symbol='O', filing_day='2026-10-22', timing='After')], cal)
    assert set(res) == {'H', 'P'} and res['H']['weight'] == 3.0 and res['P']['weight'] == 1.5 and res['H']['when'] == 'on a non-trading day'
    ann = IP.announcement_catalysts([dict(kind='ANNOUNCEMENT', symbol='A', category='Capacity addition', ts='2026-10-24T11:00:00'),
                                     dict(kind='ANNOUNCEMENT', symbol='B', category='Capacity addition', ts='2026-10-23T11:00:00'),
                                     dict(kind='ANNOUNCEMENT', symbol='C', category='Capacity addition', ts='2026-10-26T10:00:00'),
                                     dict(kind='ANNOUNCEMENT', symbol='D', category='Press Release', ts='2026-10-23T17:00:00')], cal)
    assert set(ann) == {'A', 'B'} and ann['A']['weight'] == 2.0 and ann['B']['weight'] == 1.0
    ins, below = IP.insider_catalysts([dict(symbol='Z', person_name='x', acq_disp='PLEDGE', mode='Pledge Release', is_promoter=True, quantity=5.0, filed_date='2026-10-23'),
                                       dict(symbol='Y', person_name='y', acq_disp='ACQ', mode='Market Purchase', is_promoter=True, value=3e6, filed_date='2026-10-20')], cal)
    assert [c['type'] for c in ins['Z']] == ['PLEDGE_RELEASE'] and 'Y' not in ins                                      # Y filed 3 sessions ago


def test_in_play_score_formula_and_footprint_multipliers():
    cs = [dict(weight=3.0), dict(weight=2.0)]
    for cls, m in (('ACCUMULATION', 1.5), ('ABSORPTION', 1.5), ('QUIET', 1.0), ('CHURN', 0.5), ('DISTRIBUTION', 0.0)):
        assert IP.score_row(cs, cls, 'STRIKE')[0] == pytest.approx(5.0 * m)
    s, parts = IP.score_row(cs, None, 'NORMAL')
    assert s == pytest.approx(5.0 * 1.0 * 0.75) and parts['footprintAssumed'] is True
    assert IP.WEIGHTS['RESULTS_AFTER'] == 3 and IP.WEIGHTS['INSTITUTION_BUY'] == 3 and IP.WEIGHTS['FNO_LONG_BUILDUP'] == 1 and IP.WEIGHTS['NEW_52W_HIGH'] == 2


# ------------------------------------------------------------------ edge stats
def test_edge_stat_primitives_on_a_known_sequence():
    rs = [1, -1, -1, 2, -3, -1, 0.5]; ds = [f'd{k}' for k in range(7)]
    assert ES.max_drawdown(rs, ds) == dict(r=4.0, trades=5, **{'from': 'd0', 'to': 'd5'})                      # peak 1 R after trade 0, trough -3 R after trade 5
    assert ES.longest_losing_streak(rs, ds) == dict(n=2, **{'from': 'd1', 'to': 'd2'})
    assert ES.longest_losing_streak([0, 0, 1, 0], ds[:4])['n'] == 2                                            # a flat trade is not a win
    assert ES.worst_window(rs, ds, 3) == dict(sumR=-3.5, meanR=-1.167, **{'from': 'd4', 'to': 'd6'})
    assert ES.worst_window(rs, ds, 20) is None
    assert ES.max_drawdown([1, 2, 3], ds[:3])['r'] == 0.0 and ES.max_drawdown([-2, 1], ds[:2]) == dict(r=2.0, trades=1, **{'from': 'd0', 'to': 'd0'})
    assert ES.equity_curve([1, 1, -3, 2], ['a', 'a', 'b', 'c']) == [['a', 2.0], ['b', -1.0], ['c', 1.0]]


def _rec(session, state, net, fresh=True, rank=1, sym='S', done=True):
    return dict(session=session, symbol=sym, state=state, rank=rank, fresh=fresh,
                outcome=dict(netR=net, exit='day5', date=session) if done else None)


def test_edge_stats_cells_by_state_and_year(tmp_path):
    recs = [_rec('2025-11-03', 'STRIKE', 1.0, sym='A'), _rec('2025-11-04', 'STRIKE', -1.0, sym='B'), _rec('2026-01-05', 'STRIKE', -1.0, sym='C'),
            _rec('2026-01-06', 'STRIKE', 2.0, sym='D'), _rec('2026-01-06', 'NORMAL', -0.5, sym='E'), _rec('2026-01-07', 'STRIKE', 5.0, sym='F', fresh=False),
            _rec('2026-01-08', 'STRIKE', 9.0, sym='G', done=False)]
    p = str(tmp_path / 'ledger.jsonl'); SL._write(p, recs)
    doc = ES.build(SL.read(p))
    assert doc['records'] == 7 and doc['counted'] == 5 and doc['years'] == ['2025', '2026']                  # repeats and pending trades are not counted
    s = doc['byState']['STRIKE']
    assert s['n'] == 4 and s['winPct'] == 50.0 and s['avgWinR'] == 1.5 and s['avgLossR'] == -1.0 and s['expectancyR'] == 0.25 and s['nFlag'] == 'tiny'
    assert s['maxDrawdownR']['r'] == 2.0 and s['longestLosingStreak']['n'] == 2 and s['worst20'] is None
    assert doc['byYear']['2025']['n'] == 2 and doc['byYear']['2026']['n'] == 3 and doc['byStateYear']['STRIKE']['2026']['expectancyR'] == 0.5
    assert doc['byStateYear']['NORMAL']['2025']['n'] == 0 and doc['byState']['FLUSH']['n'] == 0
    assert doc['curves']['STRIKE'] == [['2025-11-03', 1.0], ['2025-11-04', 0.0], ['2026-01-05', -1.0], ['2026-01-06', 1.0]]
    assert doc['headline']['STRIKE']['maxDrawdownR'] == 2.0 and doc['headline']['STRIKE_2026']['n'] == 2
    assert ES.build(SL.read(p), upto='2025-12-01')['counted'] == 2
    out = str(tmp_path / 'edge_stats.json'); ES.run(p, out); assert json.load(open(out, encoding='utf-8'))['counted'] == 5


def test_n_flag_bar():
    assert [ES.n_flag(n) for n in (0, 29, 30, 99, 100)] == ['tiny', 'tiny', 'thin', 'thin', 'ok']


# ------------------------------------------------------------------ wiring
def test_refresh_all_runs_the_w4c_steps_non_fatally_after_the_radar():
    src = open(os.path.join(H, 'refresh_all.py'), encoding='utf-8').read()
    tree = ast.parse(src)
    steps = next(n for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == 'W4C_STEPS')
    scripts = [e.elts[1].value for e in steps.value.elts]
    assert scripts == ['edge_stats.py', 'footprint_build.py', 'rs_quality.py', 'in_play.py'] and all(os.path.exists(os.path.join(H, s)) for s in scripts)
    assert src.index("'cluster_radar.py'") < src.index('for label, script in W4C_STEPS') and src.count('# W4c') >= 2
    block = src[src.index('for label, script in W4C_STEPS'):]
    assert block.index('try:') < block.index("'--upto'") < block.index('except Exception')                            # the step runs inside a try, so a failure is logged, not fatal
