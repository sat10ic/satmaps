import base64
import datetime as dt
import json
from pathlib import Path

import numpy as np
import pytest

from tools.testlab.polykit import teachers, wrapper_archive as W

SESSION = '2026-10-30'
NOW = dt.datetime(2026, 10, 30, 13, 0, tzinfo=dt.timezone.utc)
CUTOFF = '2026-10-30T19:00:00+05:30'


def sources(tmp_path, *, market='CHOPPY'):
    docs = {
        'setups': {'session': SESSION, 'stocks': {'X': {'plans': {'MA_RECLAIM': {'pivot': 100., 'stop': 90.}}}}},
        'archetypes': {'session': SESSION, 'candidates': [{'s': 'X', 'archetype': 'dEP', 'state': 'STALKING',
                                                         'status': 'WATCH', 'trigger': {'price': 110.}, 'stop': {'price': 95.}}]},
        'market_state': {'session': SESSION, 'router': {'state': {'value': market}},
                         'phase': {'value': 'FAILED_RALLY'}, 'days_since_flush': {'value': 4}},
    }
    paths = {}
    for name, doc in docs.items():
        doc['_meta'] = {'sources': [{'id': 'prices', 'as_of': SESSION}]}
        path = tmp_path / f'{name}.json'
        path.write_text(json.dumps(doc), encoding='utf-8')
        paths[name] = path
    return paths


def stock(session=SESSION):
    teachers._teacher_setups()  # makes the production teacher package importable
    from teachers.base import StockCtx
    dates = [(dt.date.fromisoformat(session) - dt.timedelta(days=i)).isoformat() for i in range(39, -1, -1)]
    a = np.full(40, 100.)
    return StockCtx('X', dates, a.copy(), a.copy() + 1, a.copy() - 1, a.copy(), np.full(40, 1000.))


def archived(tmp_path, monkeypatch):
    monkeypatch.setattr(W, '_now', lambda: NOW)
    paths = sources(tmp_path)
    info = W.capture(SESSION, paths=paths, directory=tmp_path / 'archive', known_by=CUTOFF)
    return paths, Path(info['path'])


def test_two_wrapper_detections_match_production(tmp_path, monkeypatch):
    _, path = archived(tmp_path, monkeypatch)
    s = stock()
    for setup_id, expected in [('SAKATA_MA_RECLAIM_TAG', (100., 90.)), ('UMANG_DEP_ARCH', (110., 95.))]:
        result = W.evaluate(path, setup_id, s, source_session=SESSION, known_by=CUTOFF)
        assert result['status'] == 'FIRED'
        assert (result['signal'].trigger, result['signal'].stop) == expected
        setup = teachers.get_setup(setup_id)
        snapshot = W.load(path, source_session=SESSION, known_by=CUTOFF)
        from dataclasses import replace
        from teachers.base import MarketCtx
        docs = snapshot['docs']
        direct = setup.detect(replace(s, tags=docs['setups']['stocks']['X']['plans'], arch=docs['archetypes']['candidates']),
                              MarketCtx(router='CHOPPY', phase='FAILED_RALLY', days_since_flush=4))
        assert (direct.trigger, direct.stop) == expected


def test_session_cutoff_and_future_bars_fail_closed(tmp_path, monkeypatch):
    _, path = archived(tmp_path, monkeypatch)
    with pytest.raises(W.ArchiveUnavailable, match='source_session mismatch'):
        W.load(path, source_session='2026-10-29', known_by=CUTOFF)
    with pytest.raises(W.ArchiveUnavailable, match='after known_by'):
        W.load(path, source_session=SESSION, known_by='2026-10-30T18:00:00+05:30')
    assert W.evaluate(path, 'UMANG_DEP_ARCH', stock('2026-11-02'), source_session=SESSION, known_by=CUTOFF)['status'] == 'UNAVAILABLE'
    with pytest.raises(W.ArchiveUnavailable, match='timezone'):
        W.load(path, source_session=SESSION, known_by='2026-10-30T19:00:00')


def test_future_stamped_source_and_wrong_session_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(W, '_now', lambda: dt.datetime(2026, 11, 2, 3, 0, tzinfo=dt.timezone.utc))
    cutoff = '2026-11-02T09:00:00+05:30'
    paths = sources(tmp_path)
    p = paths['setups']; d = json.loads(p.read_text()); d['_meta'] = {'sources': [{'id': 'events', 'as_of': '2026-11-01'}]}; p.write_text(json.dumps(d))
    with pytest.raises(W.ArchiveUnavailable, match='after source_session'):
        W.capture(SESSION, paths=paths, directory=tmp_path / 'archive', known_by=cutoff)
    info = W.capture(SESSION, paths=paths, directory=tmp_path / 'forward', known_by=cutoff, mode='forward_snapshot')
    assert info['contains_post_market_session_context'] is True
    with pytest.raises(W.ArchiveUnavailable, match='after known_by'):
        W.load(info['path'], source_session=SESSION, known_by=CUTOFF)
    assert W.load(info['path'], source_session=SESSION, known_by=cutoff)['mode'] == 'forward_snapshot'
    d['_meta']['sources'][0]['as_of'] = '2026-11-03'; p.write_text(json.dumps(d))
    with pytest.raises(W.ArchiveUnavailable, match='after capture'):
        W.capture(SESSION, paths=paths, directory=tmp_path / 'future', known_by=cutoff, mode='forward_snapshot')
    d['_meta']['sources'][0]['as_of'] = SESSION; d['session'] = '2026-10-29'; p.write_text(json.dumps(d))
    with pytest.raises(W.ArchiveUnavailable, match='source_session mismatch'):
        W.capture(SESSION, paths=paths, directory=tmp_path / 'archive', known_by=cutoff)


def test_missing_plan_levels_market_and_disabled_are_unavailable(tmp_path, monkeypatch):
    paths, path = archived(tmp_path, monkeypatch)
    s = stock()
    assert W.evaluate(path, 'SAKATA_THREE_BAR_RESET_TAG', s, source_session=SESSION, known_by=CUTOFF)['status'] == 'UNAVAILABLE'
    assert W.evaluate(path, 'UMANG_UNVERIFIED_SURGE', s, source_session=SESSION, known_by=CUTOFF)['status'] == 'UNAVAILABLE'
    assert 'plans[' in W.evaluate(path, 'MANAS_HTF', s, source_session=SESSION, known_by=CUTOFF)['reason']
    d = json.loads(paths['setups'].read_text()); del d['stocks']['X']['plans']['MA_RECLAIM']['stop']; paths['setups'].write_text(json.dumps(d))
    other = W.capture(SESSION, paths=paths, directory=tmp_path / 'other', known_by=CUTOFF)
    assert 'stop' in W.evaluate(other['path'], 'SAKATA_MA_RECLAIM_TAG', s, source_session=SESSION, known_by=CUTOFF)['reason']
    d = json.loads(paths['market_state'].read_text()); d['phase']['value'] = None; paths['market_state'].write_text(json.dumps(d))
    third = W.capture(SESSION, paths=paths, directory=tmp_path / 'third', known_by=CUTOFF)
    assert 'market router or phase' in W.evaluate(third['path'], 'UMANG_DEP_ARCH', s, source_session=SESSION, known_by=CUTOFF)['reason']


def test_integrity_idempotency_and_no_overwrite(tmp_path, monkeypatch):
    paths, path = archived(tmp_path, monkeypatch)
    before = path.read_bytes()
    assert W.capture(SESSION, paths=paths, directory=path.parent, known_by=CUTOFF)['status'] == 'EXISTS_IDENTICAL'
    assert path.read_bytes() == before
    d = json.loads(paths['setups'].read_text()); d['stocks']['X']['plans']['MA_RECLAIM']['pivot'] = 101; paths['setups'].write_text(json.dumps(d))
    monkeypatch.setattr(W, '_now', lambda: NOW + dt.timedelta(minutes=10))
    newer = W.capture(SESSION, paths=paths, directory=path.parent, known_by=CUTOFF)
    assert newer['path'] != str(path)
    assert path.read_bytes() == before
    assert W.load(path, source_session=SESSION, known_by='2026-10-30T18:35:00+05:30')
    with pytest.raises(W.ArchiveUnavailable, match='after known_by'):
        W.load(newer['path'], source_session=SESSION, known_by='2026-10-30T18:35:00+05:30')
    d = json.loads(before); d['sources']['setups']['content_base64'] = base64.b64encode(b'{}').decode(); d['manifest_sha256'] = W._manifest_hash(d); path.write_text(json.dumps(d))
    with pytest.raises(W.ArchiveUnavailable, match='source hash mismatch'):
        W.load(path, source_session=SESSION, known_by=CUTOFF)


def test_registry_has_21_archive_routes_and_two_unavailable():
    teachers._teacher_setups()
    from teachers.base import ArchWrap, TagWrap
    wrappers = {k: v for k, v in teachers._teacher_setups().items() if isinstance(v, (ArchWrap, TagWrap))}
    assert len(wrappers) == 23 and set(W.UNAVAILABLE) <= set(wrappers)
    assert len(set(wrappers) - set(W.UNAVAILABLE)) == 21


def test_every_supported_wrapper_missing_source_is_unavailable(tmp_path, monkeypatch):
    _, path = archived(tmp_path, monkeypatch)
    teachers._teacher_setups()
    from teachers.base import ArchWrap, TagWrap
    s = stock()
    s.sym = 'ABSENT'
    supported = [(k, v) for k, v in teachers._teacher_setups().items()
                 if isinstance(v, (ArchWrap, TagWrap)) and k not in W.UNAVAILABLE]
    assert len(supported) == 21
    for setup_id, _ in supported:
        result = W.evaluate(path, setup_id, s, source_session=SESSION, known_by=CUTOFF)
        assert result['status'] == 'UNAVAILABLE', (setup_id, result)


def test_missing_provenance_and_future_intraday_source_fail(tmp_path, monkeypatch):
    monkeypatch.setattr(W, '_now', lambda: NOW)
    paths = sources(tmp_path)
    p = paths['setups']
    d = json.loads(p.read_text())
    del d['_meta']['sources']
    p.write_text(json.dumps(d))
    with pytest.raises(W.ArchiveUnavailable, match='source provenance missing'):
        W.capture(SESSION, paths=paths, directory=tmp_path / 'missing', known_by=CUTOFF)
    d['_meta']['sources'] = [{'id': 'prices', 'as_of': '2026-10-30T14:00:00+00:00'}]
    p.write_text(json.dumps(d))
    with pytest.raises(W.ArchiveUnavailable, match='after capture'):
        W.capture(SESSION, paths=paths, directory=tmp_path / 'future', known_by=CUTOFF)


@pytest.mark.parametrize('failure', ['dump', 'fsync', 'link'])
def test_atomic_publication_failures_preserve_existing_and_no_partial_final(tmp_path, monkeypatch, failure):
    paths, original = archived(tmp_path, monkeypatch)
    before = original.read_bytes()
    def fail(*args, **kwargs):
        raise OSError('injected publication failure')
    monkeypatch.setattr(W.json if failure == 'dump' else W.os, failure, fail)
    with pytest.raises(OSError, match='injected publication failure'):
        W.capture(SESSION, paths=paths, directory=original.parent, known_by=CUTOFF)
    assert original.read_bytes() == before
    other = tmp_path / 'failed'
    with pytest.raises(OSError, match='injected publication failure'):
        W.capture(SESSION, paths=paths, directory=other, known_by=CUTOFF)
    assert not list(other.glob(f'{SESSION}-*.json'))
    assert not list(other.glob('*.tmp'))


def test_nightly_archive_step_reports_success_and_failures(monkeypatch):
    from web.tools import refresh_all as refresh
    from types import SimpleNamespace
    refresh.reset_build()
    seen = []
    def success(args, **kwargs):
        seen.append((args, kwargs))
        return SimpleNamespace(returncode=0, stdout=json.dumps({'status': 'CAPTURED', 'path': 'archive.json'}), stderr='')
    monkeypatch.setattr(refresh.subprocess, 'run', success)
    monkeypatch.setattr(refresh, 'log', lambda *args: None)
    refresh.wrapper_archive_step(dt.date.fromisoformat(SESSION), {})
    assert refresh._BUILD['steps'][-1]['status'] == 'OK'
    assert seen[0][1]['timeout'] == 120
    assert seen[0][0][-1] == 'forward_snapshot'
    assert seen[0][0][seen[0][0].index('--source-session') + 1] == SESSION
    def failure(*args, **kwargs):
        raise refresh.subprocess.TimeoutExpired('wrapper archive', 120)
    monkeypatch.setattr(refresh.subprocess, 'run', failure)
    refresh.wrapper_archive_step(dt.date.fromisoformat(SESSION), {})
    assert refresh._BUILD['steps'][-1]['status'] == 'FAILED'
    assert refresh.build_state()['status'] == 'BUILD_DEGRADED'
