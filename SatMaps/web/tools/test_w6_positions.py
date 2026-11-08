"""W6 positions source: manual file validation, Zerodha CSV import, Dhan adapter (no network: fake opener), the merge rule, the trades log.

Run: python -m pytest web/tools/test_w6_positions.py -q   (from SatMaps)"""
import io
import json
import os
import sys
import urllib.error

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import positions as P
import w6_common as C

TOKEN = 'SECRET-TOKEN-do-not-leak-0123456789'
CLIENT = '1000000042'


def write(path, text):
    path.write_text(text, encoding='utf-8')
    return str(path)


def env_file(tmp_path, cid=CLIENT, tok=TOKEN):
    return write(tmp_path / 'x.env', f'# demo\nDHAN_CLIENT_ID={cid}\nDHAN_ACCESS_TOKEN={tok}\n')


class FakeResp:
    def __init__(self, body):
        self._b = body.encode('utf-8') if isinstance(body, str) else body

    def read(self):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def opener_for(routes, seen=None):
    """routes: {path-suffix: json-able | Exception}. Records the request headers in `seen`."""
    def op(req, timeout=None):
        if seen is not None:
            seen.append(dict(req.header_items()))
        for suf, val in routes.items():
            if req.full_url.endswith(suf):
                if isinstance(val, Exception):
                    raise val
                return FakeResp(json.dumps(val))
        raise AssertionError('unexpected url ' + req.full_url)
    return op


# ---------------------------------------------------------------- (a) manual
def test_manual_loader_validates_rows_and_warns_about_missing_fields(tmp_path):
    p = write(tmp_path / 'positions.json', json.dumps({'_comment': ['x'], 'positions': [
        {'symbol': 'apollo', 'qty': 50, 'avg_price': 400, 'entry_date': '2026-09-25', 'planned_stop': 370, 'setup': 'leader_pullback'},
        {'symbol': 'NOSTOP', 'qty': 10, 'avg_price': 100},
        {'symbol': 'BADQTY', 'qty': 0, 'avg_price': 100},
        {'symbol': 'BADPX', 'qty': 5, 'avg_price': 'abc'},
        {'symbol': 'APOLLO', 'qty': 1, 'avg_price': 1},
        {'qty': 1, 'avg_price': 1},
        {'symbol': 'BADDATE', 'qty': 5, 'avg_price': 10, 'entry_date': 'yesterday', 'planned_stop': 9},
    ]}))
    r = P.load_manual(p)
    assert r.status == 'OK'
    syms = [x.symbol for x in r.items]
    assert syms == ['APOLLO', 'NOSTOP', 'BADDATE']                       # upper-cased, bad rows and the duplicate dropped
    ap = r.items[0]
    assert ap.setup == 'LEADER_PULLBACK' and ap.planned_stop == 370 and ap.entry_date == '2026-09-25' and not ap.warnings
    ns = r.items[1]
    assert any('no entry_date' in w for w in ns.warnings) and any('no planned_stop' in w for w in ns.warnings)
    assert r.items[2].entry_date is None
    txt = ' | '.join(r.warnings)
    for needle in ('BADQTY', 'BADPX', 'listed twice', 'no symbol', 'BADDATE'):
        assert needle in txt


def test_manual_loader_fails_closed_on_missing_or_broken_file(tmp_path):
    assert P.load_manual(str(tmp_path / 'nope.json')).status == 'MISSING'
    bad = write(tmp_path / 'bad.json', '{not json')
    r = P.load_manual(bad)
    assert r.status == 'ERROR' and r.items == []
    assert P.load_manual(write(tmp_path / 'w.json', '{"x": 1}')).status == 'ERROR'


def test_example_file_is_valid_and_has_clear_comments():
    ex = os.path.join(C.POS_DIR, 'positions.example.json')
    doc = json.load(open(ex, encoding='utf-8'))
    assert isinstance(doc['_comment'], list) and len(doc['_comment']) >= 8
    r = P.load_manual(ex)
    assert r.status == 'OK' and len(r.items) == 2
    assert os.path.basename(ex) != os.path.basename(C.POSITIONS_JSON)       # the example is never the live file


# ---------------------------------------------------------------- (b) Zerodha
KITE = ('Instrument,Qty.,Avg. cost,LTP,Invested,Cur. val,P&L,Net chg.,Day chg.\n'
        'APOLLO,50,400.00,374.75,"20,000.00","18,737.50","-1,262.50",-6.31%,-3.59%\n'
        'RELIANCE,10,"1,250.5",1300,12505,13000,495,3.96%,0.5%\n'
        'XYZ-BE,5,100,95,500,475,-25,-5%,0%\n'
        'BADROW,abc,10,10,0,0,0,0,0\n'
        'M&M,3,"2,950.00",3000,8850,9000,150,1.7%,0.1%\n')


def test_zerodha_parse_maps_instrument_qty_avgcost_and_strips_series_suffix():
    pos, warns = P.parse_zerodha_csv(KITE)
    by = {p.symbol: p for p in pos}
    assert set(by) == {'APOLLO', 'RELIANCE', 'XYZ', 'M&M'}               # -BE stripped, hyphen-free names and M&M kept, bad row skipped
    assert by['RELIANCE'].avg_price == 1250.5 and by['M&M'].qty == 3 and by['M&M'].avg_price == 2950.0
    assert all(p.entry_date is None and p.planned_stop is None and p.source == 'zerodha_csv' for p in pos)
    assert any('BADROW' in w for w in warns)


def test_zerodha_parse_rejects_a_file_that_is_not_a_holdings_export():
    pos, warns = P.parse_zerodha_csv('a,b,c\n1,2,3\n')
    assert pos == [] and warns
    pos, warns = P.parse_zerodha_csv('Instrument,Qty.\nAPOLLO,5\n')
    assert pos == [] and 'Avg. cost' in warns[0]


def test_zerodha_console_header_variant_is_understood():
    txt = 'Symbol,ISIN,Quantity Available,Average Price\nTCS,INE467B01029,4,2156\n'
    pos, _w = P.parse_zerodha_csv(txt)
    assert [(p.symbol, p.qty, p.avg_price) for p in pos] == [('TCS', 4.0, 2156.0)]


def test_import_keeps_owner_fields_updates_qty_and_never_drops_silently(tmp_path):
    out = write(tmp_path / 'positions.json', json.dumps({'positions': [
        {'symbol': 'APOLLO', 'qty': 60, 'avg_price': 399, 'entry_date': '2026-09-25', 'planned_stop': 370, 'setup': 'LEADER_PULLBACK', 'source': 'manual'},
        {'symbol': 'OLDONE', 'qty': 10, 'avg_price': 50, 'entry_date': '2026-08-01', 'planned_stop': 45}]}))
    csvp = write(tmp_path / 'h.csv', KITE)
    res = P.import_zerodha(csvp, out=out)
    assert res['ok'] and res['written'] and res['updated'] == ['APOLLO'] and sorted(res['added']) == ['M&M', 'RELIANCE', 'XYZ']
    assert res['kept_not_in_csv'] == ['OLDONE'] and any('OLDONE' in w for w in res['warnings'])
    rows = {r['symbol']: r for r in json.load(open(out, encoding='utf-8'))['positions']}
    ap = rows['APOLLO']
    assert ap['qty'] == 50 and ap['avg_price'] == 400 and ap['entry_date'] == '2026-09-25' and ap['planned_stop'] == 370 and ap['setup'] == 'LEADER_PULLBACK'
    assert ap['source'] == 'manual+zerodha_csv'
    assert rows['RELIANCE']['entry_date'] is None and rows['RELIANCE']['planned_stop'] is None
    assert any('RELIANCE: entry_date unknown' in w for w in res['warnings']) and any('RELIANCE: planned_stop unknown' in w for w in res['warnings'])
    res2 = P.import_zerodha(csvp, out=out, prune=True)
    assert 'OLDONE' not in {r['symbol'] for r in json.load(open(out, encoding='utf-8'))['positions']} and res2['kept_not_in_csv'] == []


def test_import_dry_run_and_empty_import_write_nothing(tmp_path):
    out = str(tmp_path / 'positions.json')
    res = P.import_zerodha(write(tmp_path / 'h.csv', KITE), out=out, dry_run=True)
    assert res['ok'] and not res['written'] and not os.path.exists(out)
    res = P.import_zerodha(write(tmp_path / 'bad.csv', 'x,y\n1,2\n'), out=out)
    assert not res['ok'] and not os.path.exists(out)


# ---------------------------------------------------------------- (c) Dhan
def test_dhan_not_configured_fails_closed_without_any_network_call(tmp_path):
    called = []
    ad = P.DhanAdapter(env_path=write(tmp_path / 'e.env', 'DHAN_CLIENT_ID=\nDHAN_ACCESS_TOKEN=\n'), opener=lambda *a, **k: called.append(1), environ={})
    assert not ad.configured()
    for res in (ad.holdings(), ad.positions(), ad.tradebook('2026-10-01', '2026-10-23')):
        assert res.status == 'NOT_CONFIGURED' and res.items == [] and res.unverified
        assert '.env' in res.message
    assert called == []
    assert ad.probe('2026-10-01', '2026-10-23')['status'] == 'NOT_CONFIGURED'
    half = P.DhanAdapter(env_path=write(tmp_path / 'h.env', f'DHAN_CLIENT_ID={CLIENT}\nDHAN_ACCESS_TOKEN=\n'), opener=lambda *a, **k: called.append(1), environ={})
    assert not half.configured() and half.holdings().status == 'NOT_CONFIGURED'
    assert called == []


def test_dhan_missing_env_file_is_not_configured(tmp_path):
    ad = P.DhanAdapter(env_path=str(tmp_path / 'absent.env'), environ={})
    assert ad.holdings().status == 'NOT_CONFIGURED'


def test_dhan_environment_variables_win_over_the_env_file(tmp_path):
    ad = P.DhanAdapter(env_path=write(tmp_path / 'e.env', 'DHAN_CLIENT_ID=\nDHAN_ACCESS_TOKEN=\n'), environ={'DHAN_CLIENT_ID': CLIENT, 'DHAN_ACCESS_TOKEN': TOKEN})
    assert ad.configured()


def test_dhan_holdings_positions_tradebook_mapping_and_headers(tmp_path):
    seen = []
    routes = {
        '/holdings': [{'tradingSymbol': 'APOLLO', 'totalQty': 50, 'avgCostPrice': 400.0}, {'tradingSymbol': 'ZERO', 'totalQty': 0, 'avgCostPrice': 5}],
        '/positions': [{'tradingSymbol': 'TCS', 'netQty': 4, 'productType': 'CNC', 'buyAvg': 2156.0},
                       {'tradingSymbol': 'INTRA', 'netQty': 10, 'productType': 'INTRADAY', 'buyAvg': 10},
                       {'tradingSymbol': 'FLAT', 'netQty': 0, 'productType': 'CNC', 'buyAvg': 10}],
        '/trades/2026-10-01/2026-10-23/0': [{'tradingSymbol': 'APOLLO', 'transactionType': 'BUY', 'tradedQuantity': 50, 'tradedPrice': 400.0,
                                             'exchangeTime': '2026-09-25 10:15:00', 'exchangeTradeId': 'T1'},
                                            {'tradingSymbol': 'APOLLO', 'transactionType': 'JUNK', 'tradedQuantity': 1, 'tradedPrice': 1, 'exchangeTime': '2026-09-25 10:15:00'}],
        '/trades/2026-10-01/2026-10-23/1': [],
    }
    ad = P.DhanAdapter(env_path=env_file(tmp_path), opener=opener_for(routes, seen), environ={})
    h, p, t = ad.holdings(), ad.positions(), ad.tradebook('2026-10-01', '2026-10-23')
    assert [(x['symbol'], x['qty'], x['avg_price']) for x in h.items] == [('APOLLO', 50.0, 400.0)]
    assert [(x['symbol'], x['qty'], x['avg_price']) for x in p.items] == [('TCS', 4.0, 2156.0)]
    assert any('intraday' in w for w in p.warnings)
    assert [(x.symbol, x.side, x.qty, x.price, x.date, x.id) for x in t.items] == [('APOLLO', 'BUY', 50.0, 400.0, '2026-09-25', 'dhan:T1')]
    assert h.unverified and p.unverified and t.unverified
    hdr = {k.lower(): v for k, v in seen[0].items()}
    assert hdr['access-token'] == TOKEN and hdr['client-id'] == CLIENT           # the same header convention as chartforge/tools/dhan_history.py


def test_dhan_errors_are_classified_and_never_leak_the_token(tmp_path):
    for code, status in ((401, 'AUTH_FAILED'), (403, 'AUTH_FAILED'), (429, 'RATE_LIMITED'), (500, 'ERROR')):
        err = urllib.error.HTTPError('https://api.dhan.co/v2/holdings', code, 'x', {}, io.BytesIO(TOKEN.encode()))
        ad = P.DhanAdapter(env_path=env_file(tmp_path), opener=opener_for({'/holdings': err}), environ={})
        res = ad.holdings()
        assert res.status == status and res.items == []
        assert TOKEN not in json.dumps(res.brief()) and CLIENT not in json.dumps(res.brief())
    ad = P.DhanAdapter(env_path=env_file(tmp_path), opener=opener_for({'/holdings': urllib.error.URLError('boom ' + TOKEN)}), environ={})
    res = ad.holdings()
    assert res.status == 'UNREACHABLE' and TOKEN not in json.dumps(res.brief())
    ad = P.DhanAdapter(env_path=env_file(tmp_path), opener=lambda req, timeout=None: FakeResp('<html>'), environ={})
    assert ad.holdings().status == 'ERROR'


def test_dhan_probe_prints_field_names_never_values(tmp_path):
    routes = {'/holdings': [{'tradingSymbol': 'APOLLO', 'totalQty': 50, 'avgCostPrice': 400.0}], '/positions': [], '/trades/2026-10-01/2026-10-23/0': []}
    ad = P.DhanAdapter(env_path=env_file(tmp_path), opener=opener_for(routes), environ={})
    out = ad.probe('2026-10-01', '2026-10-23')
    assert out['holdings']['fields'] == ['avgCostPrice', 'totalQty', 'tradingSymbol'] and out['holdings']['n'] == 1
    assert 'APOLLO' not in json.dumps(out) and '400' not in json.dumps(out)


# ---------------------------------------------------------------- the one interface + merge rule
def manual_result(*rows):
    items = []
    for r in rows:
        p, _w = P.position_from_row(r, 'manual')
        items.append(P.finish_warnings(p))
    return P.AdapterResult('manual', 'OK', 'x', items)


def test_load_positions_manual_only_when_dhan_off_or_not_configured(tmp_path):
    f = write(tmp_path / 'positions.json', json.dumps({'positions': [{'symbol': 'APOLLO', 'qty': 50, 'avg_price': 400, 'entry_date': '2026-09-25', 'planned_stop': 370}]}))
    off = P.load_positions_with_status(f, dhan='off')
    assert [p.symbol for p in off[0]] == ['APOLLO'] and off[1]['dhan']['status'] == 'OFF'
    ad = P.DhanAdapter(env_path=write(tmp_path / 'e.env', 'DHAN_CLIENT_ID=\nDHAN_ACCESS_TOKEN=\n'), environ={})
    pos, st = P.load_positions_with_status(f, dhan='auto', dhan_adapter=ad)
    assert [p.symbol for p in pos] == ['APOLLO'] and st['dhan']['status'] == 'NOT_CONFIGURED' and st['manual']['status'] == 'OK'
    assert [p.symbol for p in P.load_positions(f, dhan='off')] == ['APOLLO']


def test_zero_positions_is_an_empty_list_not_an_error(tmp_path):
    pos, st = P.load_positions_with_status(str(tmp_path / 'none.json'), dhan='off')
    assert pos == [] and st['manual']['status'] == 'MISSING' and st['n_positions'] == 0


def test_merge_dhan_is_truth_for_qty_manual_for_dates_and_stops(tmp_path):
    manual = manual_result(dict(symbol='APOLLO', qty=60, avg_price=399, entry_date='2026-09-25', planned_stop=370, setup='LEADER_PULLBACK'),
                           dict(symbol='ZERODHA1', qty=10, avg_price=50, entry_date='2026-10-01', planned_stop=45))
    hold = P.AdapterResult('dhan', 'OK', 'x', [dict(symbol='APOLLO', qty=50, avg_price=400.0, kind='holding'), dict(symbol='NEWONE', qty=7, avg_price=70.0, kind='holding')])
    pos = P.AdapterResult('dhan', 'OK', 'x', [dict(symbol='NEWONE', qty=3, avg_price=80.0, kind='position')])
    out, warns = P.merge_sources(manual, hold, pos)
    by = {p.symbol: p for p in out}
    ap = by['APOLLO']
    assert (ap.qty, ap.avg_price, ap.entry_date, ap.planned_stop, ap.setup, ap.source) == (50, 400.0, '2026-09-25', 370, 'LEADER_PULLBACK', 'manual+dhan')
    assert any('APOLLO' in w and 'Dhan says' in w for w in warns)
    nw = by['NEWONE']
    assert nw.qty == 10 and abs(nw.avg_price - (7 * 70 + 3 * 80) / 10) < 1e-6 and nw.source == 'dhan' and nw.entry_date is None
    assert any('no entry_date' in w for w in nw.warnings)
    z = by['ZERODHA1']
    assert any('not in Dhan' in w for w in z.warnings)                    # kept, with a warning, never dropped silently


def test_merge_ignores_a_failed_dhan_answer():
    manual = manual_result(dict(symbol='APOLLO', qty=50, avg_price=400))
    bad = P.AdapterResult('dhan', 'AUTH_FAILED', 'x')
    out, _w = P.merge_sources(manual, bad, bad)
    assert [p.symbol for p in out] == ['APOLLO']


# ---------------------------------------------------------------- trades log
def test_trades_log_roundtrip_dedupe_and_bad_lines(tmp_path):
    f = str(tmp_path / 'trades.jsonl')
    P.append_trade('2026-10-23', 'apollo', 'sell', 25, 372.5, realised_pnl=-687.5, tag='Trim', path=f)
    P.append_trade('2026-09-25', 'APOLLO', 'BUY', 50, 400.0, path=f)
    with open(f, 'a', encoding='utf-8') as fh:
        fh.write('not json\n{"date":"2026-10-01","symbol":"X","side":"HOLD","qty":1,"price":1}\n')
    ts, warns = P.load_trades(f)
    assert [(t.date, t.symbol, t.side, t.tag) for t in ts] == [('2026-09-25', 'APOLLO', 'BUY', None), ('2026-10-23', 'APOLLO', 'SELL', 'trim')]
    assert warns and '2' in warns[0]
    with pytest.raises(ValueError):
        P.append_trade('2026-10-23', 'X', 'BUY', 0, 10, path=f)


def test_sync_dhan_trades_appends_only_new_rows(tmp_path):
    f = str(tmp_path / 'trades.jsonl')
    routes = {'/trades/2026-10-01/2026-10-23/0': [{'tradingSymbol': 'APOLLO', 'transactionType': 'BUY', 'tradedQuantity': 50, 'tradedPrice': 400.0,
                                                   'exchangeTime': '2026-09-25 10:15:00', 'exchangeTradeId': 'T1'}],
              '/trades/2026-10-01/2026-10-23/1': []}
    ad = P.DhanAdapter(env_path=env_file(tmp_path), opener=opener_for(routes), environ={})
    r1 = P.sync_dhan_trades(ad, '2026-10-01', '2026-10-23', f)
    r2 = P.sync_dhan_trades(ad, '2026-10-01', '2026-10-23', f)
    assert r1['added'] == 1 and r2['added'] == 0 and len(P.load_trades(f)[0]) == 1
    nc = P.DhanAdapter(env_path=str(tmp_path / 'absent.env'), environ={})
    assert P.sync_dhan_trades(nc, '2026-10-01', '2026-10-23', f)['status'] == 'NOT_CONFIGURED'


# ---------------------------------------------------------------- shared helpers
def test_rupee_wording_uses_indian_grouping():
    assert C.rs(150000) == 'Rs 1,50,000' and C.rs(-4381.4) == '-Rs 4,381' and C.rs(999) == 'Rs 999' and C.rs(1234567) == 'Rs 12,34,567' and C.rs(None) == 'n/a'


def test_calendar_skips_holidays_and_weekends_and_trusts_known_sessions():
    assert C.next_session('2026-10-19', 1)[0] == '2026-10-21'              # 20 Oct 2026 is an NSE holiday (nse_holidays.json)
    assert C.next_session('2026-10-23', 1)[0] == '2026-10-26'
    assert C.first_session_on_or_after('2026-10-24')[0] == '2026-10-26'
    assert C.sessions_between('2026-10-23', '2026-10-28') == 3
    known = {'2026-10-21', '2026-10-22', '2026-10-23', '2026-10-26'}
    assert C.next_session('2026-10-21', 2, known)[0] == '2026-10-23'
    assert C.next_session('2026-12-31', 1) == ('2027-01-01', False)                                   # a year without a holiday list is flagged inexact


def test_percentile_and_week_month_helpers():
    assert C.percentile([1, 2, 3, 4], 50) == 2.5 and C.percentile([5], 10) == 5 and C.percentile([], 50) is None
    assert C.week_start('2026-10-23') == '2026-10-19' and C.month_start('2026-10-23') == '2026-10-01'
    assert C.next_week_first_session('2026-10-23') == '2026-10-26' and C.next_month_first_session('2026-10-23') == '2026-11-02'


def test_cli_list_add_trade_and_dhan_status_never_print_secrets(tmp_path, capsys):
    pos = write(tmp_path / 'positions.json', json.dumps({'positions': [{'symbol': 'APOLLO', 'qty': 50, 'avg_price': 400, 'entry_date': '2026-09-25', 'planned_stop': 370}]}))
    tr = str(tmp_path / 'trades.jsonl')
    assert P.main(['--list', '--positions', pos, '--dhan', 'off']) == 0
    out = json.loads(capsys.readouterr().out)
    assert out['positions'][0]['symbol'] == 'APOLLO' and out['status']['dhan']['status'] == 'OFF'
    assert P.main(['--add-trade', '2026-10-23', 'apollo', 'SELL', '25', '372.5', '--pnl', '-687.5', '--tag', 'trim', '--trades', tr]) == 0
    capsys.readouterr()
    assert P.load_trades(tr)[0][0].realised_pnl == -687.5
    assert P.main(['--dhan-status', '--env-file', env_file(tmp_path)]) == 0
    printed = capsys.readouterr().out
    assert '"configured": true' in printed and TOKEN not in printed and CLIENT not in printed
