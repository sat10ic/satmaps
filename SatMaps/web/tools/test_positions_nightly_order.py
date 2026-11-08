"""Position copilot in nightly order: refresh_dhan_token() first, then refresh_positions(E), with the real copilot and tmp data.

Regression: refresh_dhan_token used to insert SatMaps/tools at sys.path[0] and never remove it. SatMaps/tools holds a stale positions.py, so every
later `import positions` got that file, and copilot.run raised AttributeError (logged as 'Position copilot failed'). The existing positions tests
replace copilot with a fake, so they never reached that import. No network: dhan_token is a stub; every write goes to tmp_path.
"""
import datetime as dt
import importlib
import json
import os
import sys
import types

import pytest

import refresh_all as R
import stamps as S
import w6_common as W6

DAY = dt.date(2026, 10, 30)
HERE = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture
def nightly(tmp_path, monkeypatch):
    data = tmp_path / 'data'
    data.mkdir()
    (data / 'freshness.json').write_text('{}', encoding='utf-8')
    monkeypatch.setattr(sys, 'path', list(sys.path))            # refresh_dhan_token must not leave a path change behind
    monkeypatch.setattr(R, 'DATA', str(data))
    logs = []
    monkeypatch.setattr(R, 'log', logs.append)
    # every copilot output and state file under tmp_path, never design/data/positions or web/public/data
    monkeypatch.setattr(W6, 'POSITIONS_JSON', str(tmp_path / 'positions.json'))
    monkeypatch.setattr(W6, 'TRADES_JSONL', str(tmp_path / 'trades.jsonl'))
    monkeypatch.setattr(W6, 'COPILOT_STATE', str(tmp_path / 'copilot_state.json'))
    monkeypatch.setattr(W6, 'RISK_STATE', str(tmp_path / 'risk_state.json'))
    monkeypatch.setattr(W6, 'OUT_COPILOT', str(data / 'positions_copilot.json'))
    monkeypatch.setattr(W6, 'OUT_POS_ALERTS', str(data / 'position_alerts.json'))
    monkeypatch.setattr(W6, 'ALERTS_JSON', str(data / 'alerts.json'))
    monkeypatch.setitem(sys.modules, 'dhan_token', types.SimpleNamespace(ensure=lambda: {'status': 'EXPIRED'}))  # no network
    monkeypatch.delitem(sys.modules, 'positions', raising=False)
    R.reset_build()
    yield data, logs
    R.reset_build()


def test_refresh_dhan_token_leaves_web_tools_first_for_every_later_import(nightly, monkeypatch):
    # nightly order: the refresh process starts with web/tools at sys.path[0] (refresh_all inserts it at import)
    monkeypatch.setattr(sys, 'path', [HERE] + [p for p in sys.path if os.path.normcase(os.path.abspath(p or '.')) != os.path.normcase(HERE)])
    before = list(sys.path)
    R.refresh_dhan_token()
    assert sys.path == before                       # the call leaves sys.path exactly as it found it
    first_positions = next(p for p in sys.path if os.path.isfile(os.path.join(p, 'positions.py')))
    assert os.path.normcase(os.path.abspath(first_positions)) == os.path.normcase(HERE)
    mod = importlib.import_module('positions')
    assert os.path.normcase(os.path.abspath(mod.__file__)).startswith(os.path.normcase(HERE))
    assert hasattr(mod, 'load_positions_with_status')


def test_refresh_positions_in_nightly_order_runs_the_real_copilot_on_tmp_data(nightly):
    data, logs = nightly
    R.refresh_dhan_token()                  # the nightly runs this first
    R.refresh_positions(DAY)
    assert not [m for m in logs if 'Position copilot failed' in m], logs
    doc = json.loads((data / 'positions_copilot.json').read_text(encoding='utf-8'))
    assert doc['status'] == 'NO_POSITIONS' and doc['asof'] == DAY.isoformat()
    source = S.read_freshness(str(data))['sources']['positions']
    assert source['as_of'] == DAY.isoformat() and source['status'] == 'ok' and source['dhan'] == 'off'
    step = [s for s in R.build_state()['steps'] if s['step'] == 'positions'][0]
    assert step['status'] == 'OK' and 'no holdings on file' in step['reason']


def test_market_data_only_never_constructs_broker_even_if_prior_token_valid(nightly, monkeypatch):
    data, _ = nightly
    import copilot
    def forbidden(*args, **kwargs):
        raise AssertionError('broker adapter must not be constructed')
    monkeypatch.setattr(copilot.P, 'DhanAdapter', forbidden)
    monkeypatch.setattr(R.stamps, 'read_freshness', lambda *args: {'sources': {'dhanToken': {'token_status': 'VALID'}}})
    guarded = []
    monkeypatch.setattr(R, 'apply_risk_lock', lambda E: guarded.append(E))
    R.refresh_positions(DAY, allow_broker=False)
    doc = json.loads((data / 'positions_copilot.json').read_text(encoding='utf-8'))
    assert doc['sources']['dhan']['status'] == 'OFF'
    assert guarded == [DAY]
