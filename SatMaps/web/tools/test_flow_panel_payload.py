import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flow_panel_payload import build_payload, block_strip, MF_REASON
from tools.research.flow.flow_panel import parameters


def test_missing_payload_never_fabricates_numbers():
    p = build_payload([], '2026-11-06')
    assert p['governance_banner'] == 'Context, not a trigger'
    assert p['mf_category_cash']['reason'] == MF_REASON
    assert p['holistic_read'] is None
    assert all(p[k]['status'] == 'NOT-COVERED' for k in ('positioning', 'cash', 'cap_spread', 'blocks'))


def test_public_payload_rejects_future_and_research_fields():
    rows = [{'date': '2026-11-06', 'cap_spread_20d_pp': 7.7, 'research_nifty50_fwd_5d_pct': 20},
            {'date': '2026-11-09', 'fii_idx_fut_long_pct': 99}]
    p = build_payload(rows, '2026-11-06')
    assert p['positioning']['status'] == 'NOT-COVERED'
    assert p['cap_spread']['sentence'] == 'Large caps led small caps by 7.7 points over 20 days'
    assert 'research_' not in str(p)
    assert p['cash']['series']['fii']['net_cr'] is None


def test_block_tiers_are_turnover_not_market_cap():
    deals = [{'date': '2026-11-06', 'kind': 'BLOCK', 'client_class': 'MF',
              'symbol': 'A', 'side': 'BUY', 'value_cr': 10},
             {'date': '2026-11-06', 'kind': 'BLOCK', 'client_class': 'INSURANCE',
              'symbol': 'B', 'side': 'SELL', 'value_cr': 3}]
    p = block_strip(deals, ['2026-11-06'], {'A': 9, 'B': 50}, parameters())
    assert p['net_by_turnover_tier_cr'] == {'lt10cr': 10, '10-50cr': 0, 'ge50cr': -3}


def test_no_classified_blocks_is_not_zero():
    p = block_strip([{'date': '2026-11-06', 'kind': 'BULK'}], ['2026-11-06'], {}, parameters())
    assert p.get('net_by_turnover_tier_cr') is None
    assert p['status'] == 'NOT-COVERED' and p['reason'].startswith('NOT-COVERED:')


def test_daily_cash_window_has_twenty_session_rows_and_no_future():
    rows = [{'date': f'2026-10-{i:02}', 'fii_net_cr': i, 'dii_net_cr': -i,
             'fii_pct_turnover': i / 100, 'dii_pct_turnover': -i / 100,
             'fii_flow_z60': None, 'dii_flow_z60': None} for i in range(1, 23)]
    p = build_payload(rows, '2026-10-21')
    assert len(p['cash']['daily_series']['fii']) == 20
    assert p['cash']['daily_series']['fii'][0]['date'] == '2026-10-02'
    assert p['cash']['daily_series']['dii'][-1]['net_cr'] == -21
    assert p['cash']['daily_series']['fii'][0]['z'] is None
    assert p['cash']['sessions_present'] == {'fii': 20, 'dii': 20}


def test_sparse_cash_and_three_cap_tiers_are_explicit():
    p = build_payload([{'date': '2026-11-06', 'fii_net_cr': 3,
                        'fii_idx_fut_long_pct': 24.6}], '2026-11-06')
    assert p['cash']['status'] == 'NOT-COVERED'
    assert p['cash']['sessions_present'] == {'fii': 1, 'dii': 0}
    assert len(p['cap_spread']['tiers']) == 3
    assert '24.6% of foreign index-futures contracts are long' in p['holistic_read']


def test_nightly_flow_follows_state_and_failure_is_nonfatal(monkeypatch):
    import ast
    import datetime as dt
    import refresh_all as refresh
    source = Path(refresh.__file__).read_text(encoding='utf-8')
    tree = ast.parse(source)
    main = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'main')
    calls = {n.func.id: n.lineno for n in ast.walk(main) if isinstance(n, ast.Call)
             and isinstance(n.func, ast.Name) and n.func.id in ('market_state_step', 'flow_panel_step', 'kalman_step')}
    assert calls['market_state_step'] < calls['flow_panel_step'] < calls['kalman_step']
    monkeypatch.setattr(refresh, 'log', lambda *a: None)
    def fail(*a, **kw):
        raise RuntimeError('fixture payload failure')
    monkeypatch.setattr(refresh, 'run', fail)
    refresh.reset_build()
    refresh.flow_panel_step(dt.date(2026, 11, 6), {}, 'test-flow')
    assert 'flow_panel' in refresh.failed_steps()
    refresh.reset_build()
