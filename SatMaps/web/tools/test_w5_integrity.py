"""Wave 5 Integrity Tests: Evidence gate, Fillable entry, Risk vetoes on size, Loss-lock clock, One regime & breadth, Pipeline order & clustered N.
SatMaps/design/agent_briefs/wave5_integrity_task.md
"""
import ast
import json
import os
from pathlib import Path

import numpy as np
import pytest

import regime as RGM
import registry as RG
import risk_limits as RL
import snipe_ledger as SL
import snipes as SN
from test_w3_snipes import leader_panel, scan as lp_scan

H = os.path.dirname(os.path.abspath(__file__))
SAT = os.path.abspath(os.path.join(H, '..', '..'))


# ==============================================================================
# Item 1: Evidence gate
# ==============================================================================
def test_evidence_gate_machine_fields_and_unproven_lp(tmp_path):
    # Verify live feature_registry has lp_post_flush demoted to UNPROVEN
    assert RG.status('lp_post_flush') == 'UNPROVEN'
    assert RG.can_act('lp_post_flush') is False

    # Create dummy source
    src = tmp_path / 'test_evidence.txt'
    src.write_text('n=350 trades verified bootstrap ci', encoding='utf-8')

    # Valid entry
    good_entry = {
        'id': 'test_gate',
        'status': 'PROVEN',
        'n': 350,
        'ciLow': 0.05,
        'last12mMeanR': 0.12,
        'source': str(src),
    }
    assert RG.can_promote(good_entry) is True

    # Bad n < 300
    bad_n = dict(good_entry, n=250)
    assert RG.can_promote(bad_n) is False

    # Bad ciLow <= 0
    bad_ci = dict(good_entry, ciLow=-0.01)
    assert RG.can_promote(bad_ci) is False

    # Bad last12mMeanR < 0
    bad_last12 = dict(good_entry, last12mMeanR=-0.05)
    assert RG.can_promote(bad_last12) is False

    # Missing source file
    bad_src = dict(good_entry, source=str(tmp_path / 'nonexistent.txt'))
    assert RG.can_promote(bad_src) is False

    # Source file missing the number 350
    src_no_num = tmp_path / 'no_num.txt'
    src_no_num.write_text('no numbers here', encoding='utf-8')
    bad_num = dict(good_entry, source=str(src_no_num))
    assert RG.can_promote(bad_num) is False


def test_zero_act_in_live_market_produces_clean_stalk():
    p, _ = leader_panel()
    out = lp_scan(p)
    # Since lp_post_flush is UNPROVEN, status must be STALK with explicit note
    assert out['status'] == 'STALK'
    assert all(c['status'] == 'STALK' for c in out['candidates'])
    assert any('ACT withheld' in note for note in out['notes'])
    assert all(any('ACT withheld' in r for r in c['reasons']) for c in out['candidates'])


# ==============================================================================
# Item 2: Fillable entry
# ==============================================================================
def test_fillable_entry_and_recomputed_risk():
    p, _ = leader_panel()
    out = lp_scan(p)
    cand = out['candidates'][0]
    pl = cand['plan']

    assert pl['entryBasis'] == "buy-stop above today's high, next session"
    assert pl['entryAlt'] == "today's close (not fillable after 18:00)"
    assert 'entryNextOpen' in pl and pl['entryNextOpen'].startswith('next open')

    j = list(p.syms).index(cand['s'])
    t = len(p.dates) - 1
    h_val = float(p.high[t, j])
    expected_entry = round(max(h_val * 1.001, h_val + 0.05), 2)
    assert pl['entry'] == expected_entry

    expected_risk = round(expected_entry - pl['stop'], 2)
    assert pl['risk'] == pytest.approx(expected_risk, abs=0.011)
    assert pl['timeStop']['level'] == pytest.approx(expected_entry + 0.5 * pl['risk'], abs=0.011)
    assert pl['optionalExit']['oneR'] == pytest.approx(expected_entry + pl['risk'], abs=0.011)


def test_snipe_ledger_buy_stop_mode():
    # Case 1: Next session high does not reach entry -> voided as not filled
    hi_not_filled = np.array([99.5, 106.0])
    lo_not_filled = np.array([97.0, 98.0])
    cl_not_filled = np.array([98.5, 105.0])
    op_not_filled = np.array([98.0, 98.5])
    res_bs_void = SL.resolve_trade(100.0, 95.0, hi_not_filled, lo_not_filled, cl_not_filled, 'time3', op=op_not_filled, fill_mode='buy_stop')
    assert res_bs_void['void'] == 'not filled'

    # Case 2: Next session reaches entry with open < entry and hits stop -> resolved exit
    hi_filled = np.array([101.0, 106.0])
    lo_filled = np.array([94.0, 98.0])
    cl_filled = np.array([99.5, 105.0])
    op_filled = np.array([99.0, 99.0])
    res_bs_filled = SL.resolve_trade(100.0, 95.0, hi_filled, lo_filled, cl_filled, 'time3', op=op_filled, fill_mode='buy_stop')
    assert res_bs_filled is not None and res_bs_filled.get('exit') == 'stop'

    # Case 3: Next session gaps up above entry (open 102.0) -> filled at open (102.0)
    hi_gap = np.array([104.0])
    lo_gap = np.array([94.0])
    cl_gap = np.array([95.0])
    op_gap = np.array([102.0])
    res_bs_gap = SL.resolve_trade(100.0, 95.0, hi_gap, lo_gap, cl_gap, 'time3', op=op_gap, fill_mode='buy_stop')
    assert res_bs_gap is not None and res_bs_gap.get('exit') == 'stop'


# ==============================================================================
# Item 3: Risk vetoes on size, not ranking
# ==============================================================================
def test_risk_vetoes_zero_size_on_supply_wall(monkeypatch):
    p, _ = leader_panel()
    # Mock first_supply to return a price where firstSupplyR < 1.0
    monkeypatch.setattr(SN, 'first_supply', lambda hh, entry: entry + 0.5)
    out = lp_scan(p)
    cand = out['candidates'][0]
    assert cand['supplyWall'] is True
    assert cand['plan']['size']['shares'] == 0
    assert cand['plan']['size']['qty'] == 0
    assert cand['plan']['size']['binding'] == 'veto'
    assert 'firstSupplyR < 1.0' in cand['plan']['size']['sizeVetoReason']
    assert cand['sizeVetoReason'] == cand['plan']['size']['sizeVetoReason']


def test_risk_vetoes_zero_size_on_distribution_footprint(monkeypatch):
    p, _ = leader_panel()
    monkeypatch.setattr(SN, 'footprint', lambda s, b: {'latest': 'DISTRIBUTION'})
    out = lp_scan(p)
    cand = out['candidates'][0]
    assert cand['plan']['size']['shares'] == 0
    assert cand['plan']['size']['qty'] == 0
    assert cand['plan']['size']['binding'] == 'veto'
    assert cand['plan']['size']['sizeVetoReason'] == "today's footprint is DISTRIBUTION"


def test_risk_vetoes_zero_size_on_results_ahead(monkeypatch):
    p, _ = leader_panel()
    monkeypatch.setattr(SN, 'event_status', lambda sym, session, events, cal: {
        'eventStatus': 'RESULTS_AHEAD', 'eventSessionsAway': 1, 'eventDate': '2026-10-27',
        'eventChip': 'RESULTS 1d', 'eventNote': 'earnings tomorrow'
    })
    out = lp_scan(p)
    cand = out['candidates'][0]
    assert cand['plan']['size']['shares'] == 0
    assert cand['plan']['size']['qty'] == 0
    assert cand['plan']['size']['binding'] == 'veto'
    assert 'results 0-1 sessions ahead' in cand['plan']['size']['sizeVetoReason']


def test_risk_vetoes_portfolio_full(tmp_path, monkeypatch):
    p, _ = leader_panel()
    cfg_file = tmp_path / 'risk.json'
    cfg_file.write_text(json.dumps({'max_positions': 6, 'heat_pct': 5.0}), encoding='utf-8')

    pos_file = tmp_path / 'positions_copilot.json'
    pos_file.write_text(json.dumps([{'sym': f'P{k}', 'riskPct': 1.0} for k in range(6)]), encoding='utf-8')

    monkeypatch.setattr(SN, 'RISK_CONFIG_PATH', str(cfg_file))
    monkeypatch.setattr(SN, 'POS_COPILOT_PATH', str(pos_file))

    out = lp_scan(p)
    cand = out['candidates'][0]
    assert cand['plan']['size']['shares'] == 0
    assert cand['plan']['size']['qty'] == 0
    assert cand['plan']['size']['binding'] == 'veto'
    assert cand['plan']['size']['sizeVetoReason'].startswith('portfolio full')


# ==============================================================================
# Item 4: Loss-lock clock
# ==============================================================================
def test_loss_lock_clock_and_active_at_plan_time(tmp_path, monkeypatch):
    # Simulated losing day producing daily loss lock resetting at 09:15 on 2026-10-27
    state_file = tmp_path / 'risk_state.json'
    state_file.write_text(json.dumps({
        'found': True,
        'state': 'LOCKED',
        'asof': '2026-10-26',
        'reset_at': '2026-10-27T09:15:00+05:30',
        'locks': [{
            'limit': 'daily',
            'value_pct': -2.1,
            'limit_pct': -2.0,
            'message': 'Daily loss limit hit: -2.1% today against -2.0% limit.',
            'reset_at': '2026-10-27T09:15:00+05:30',
            'manual_reset': False
        }]
    }), encoding='utf-8')

    # When checking for session '2026-10-27', plan is built before/at open (09:15)
    # The fix changes when < reset_at to when <= reset_at so daily lock is active
    locked = RL.is_locked(for_session='2026-10-27', state_path=str(state_file))
    assert locked is True

    # Now verify in snipes that this loss lock zeroes shares
    monkeypatch.setattr(SN, 'check_loss_lock', lambda dt_str=None: (True, 'daily limit breach (-2.1%)'))
    p, _ = leader_panel()
    out = lp_scan(p)
    cand = out['candidates'][0]
    assert cand['plan']['size']['shares'] == 0
    assert cand['plan']['size']['qty'] == 0
    assert cand['plan']['size']['binding'] == 'veto'
    assert cand['plan']['size']['sizeVetoReason'] == 'risk limit lock'


# ==============================================================================
# Item 5: One regime, one breadth number
# ==============================================================================
def test_one_regime_one_breadth_canonical_definition():
    fr = leader_panel()[1]
    res = RGM.compute_regime(fr, etf=set())

    # Check regime.py emissions
    assert 'breadthPct' in res
    assert 'breadthDef' in res
    assert res['breadthDef'] == RGM.BREADTH_DEF
    assert 'breadthPct' in res['context']
    assert 'breadthDef' in res['context']

    # Check build_monitor AST wiring
    tree = ast.parse(Path(os.path.join(H, 'build_monitor.py')).read_text(encoding='utf-8'))
    main_func = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    cur_nodes = [n for n in ast.walk(main_func) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'cur' for t in n.targets)]
    assert cur_nodes, "cur assignment in build_monitor.py:main must exist"
    cur_dict = cur_nodes[0].value
    assert isinstance(cur_dict, ast.Call)
    keys = {k.arg for k in cur_dict.keywords}
    assert 'verdict' in keys and 'legacyVerdict' in keys and 'breadthPct' in keys and 'breadthDef' in keys


# ==============================================================================
# Item 6: Pipeline order and clustered N
# ==============================================================================
def test_pipeline_order_in_refresh_all():
    tree = ast.parse(Path(os.path.join(H, 'refresh_all.py')).read_text(encoding='utf-8'))
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')

    def main_calls(m, label):
        return [n for n in ast.walk(m) if isinstance(n, ast.Call) and any(isinstance(a, ast.Constant) and a.value == label for a in n.args)]

    radar = main_calls(main, 'cluster radar')
    w4c = [n for n in ast.walk(main) if isinstance(n, ast.For) and isinstance(n.iter, ast.Name) and n.iter.id == 'W4C_STEPS']
    hooks = [n for n in ast.walk(main) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'w2_wire']
    ledger = [n for n in ast.walk(main) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'snipe_ledger_step']
    notify = [n for n in ast.walk(main) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'send_alerts']

    assert radar and w4c and hooks and ledger and notify
    # Radar, W4C, and w2_wire run before snipe ledger and send_alerts
    assert radar[0].lineno < w4c[0].lineno < hooks[0].lineno < ledger[0].lineno < notify[0].lineno


def test_clustered_n_brake_requires_15_distinct_sessions():
    base_rec = {'state': 'STRIKE', 'fresh': True, 'rank': 1, 'symbol': 'TEST'}
    recs_clustered = [dict(base_rec, session='2026-10-01', outcome={'netR': -1.0, 'exit': 'stop'}) for _ in range(20)] + \
                     [dict(base_rec, session='2026-10-02', outcome={'netR': -1.0, 'exit': 'stop'}) for _ in range(20)]
    s_clustered = SL.summarize(recs_clustered, write=False)   # never the real summary file
    assert s_clustered['brake']['active'] is False
    assert s_clustered['brake']['sessions'] == 2
    assert 'distinct sessions' in s_clustered['brake']['reason']

    recs_spread = [dict(base_rec, session=f'2026-09-{i:02d}', outcome={'netR': -1.0, 'exit': 'stop'}) for i in range(1, 21)] + \
                  [dict(base_rec, session=f'2026-10-{i:02d}', outcome={'netR': -1.0, 'exit': 'stop'}) for i in range(1, 21)]
    s_spread = SL.summarize(recs_spread, write=False)
    assert s_spread['brake']['active'] is True
    assert s_spread['brake']['sessions'] == 40
