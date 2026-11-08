"""B1 (audit 2026-11-04): the nightly survives Windows file locks.

restore() copies the snapshot back file by file through atomic_io.replace_with_retry and removes the snapshot only when every
file was restored; the stale-snapshot guard archives a snapshot that is byte-identical to public/data and still refuses a
snapshot that differs. No real public/data or .data_snapshot is touched: DATA / SNAP / SNAP_ARCHIVE point at tmp dirs.
"""
import os

import pytest

import refresh_all as R


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _dirs(tmp_path, monkeypatch):
    data = tmp_path / 'public_data'
    snap = tmp_path / '.data_snapshot'
    archive = tmp_path / '.data_snapshot_archive'
    monkeypatch.setattr(R, 'DATA', str(data))
    monkeypatch.setattr(R, 'SNAP', str(snap))
    monkeypatch.setattr(R, 'SNAP_ARCHIVE', str(archive))
    monkeypatch.setattr(R, 'log', lambda msg: None)
    return data, snap, archive


def test_restore_collects_a_failed_file_keeps_the_snapshot_and_names_it_in_the_build_state(tmp_path, monkeypatch):
    data, snap, _ = _dirs(tmp_path, monkeypatch)
    _write(snap / 'advisor_analysis.json', 'snapshot-advisor')
    _write(snap / 'same.json', 'unchanged')
    _write(snap / 'restored.json', 'snapshot-restored')
    _write(data / 'advisor_analysis.json', 'live-advisor')
    _write(data / 'same.json', 'unchanged')
    _write(data / 'restored.json', 'live-restored')
    real_replace = R.atomic_io.replace_with_retry

    def replace(src, dst):
        if dst.endswith('advisor_analysis.json'):
            raise OSError('[WinError 1224] The requested operation cannot be performed on a file with a user-mapped section open')
        return real_replace(src, dst)

    monkeypatch.setattr(R.atomic_io, 'replace_with_retry', replace)
    R.reset_build()
    with pytest.raises(RuntimeError, match='rollback incomplete'):
        R.restore()

    assert (snap / 'advisor_analysis.json').exists() and (snap / 'same.json').exists() and (snap / 'restored.json').exists()
    assert (data / 'advisor_analysis.json').read_text(encoding='utf-8') == 'live-advisor'
    assert (data / 'restored.json').read_text(encoding='utf-8') == 'snapshot-restored'
    assert R.build_state()['rollback_incomplete'] == ['advisor_analysis.json']


def test_restore_removes_the_snapshot_only_when_every_file_was_restored(tmp_path, monkeypatch):
    data, snap, _ = _dirs(tmp_path, monkeypatch)
    _write(snap / 'a.json', 'snapshot-a')
    _write(snap / 'nested' / 'b.json', 'snapshot-b')
    _write(data / 'a.json', 'live-a')
    _write(data / 'nested' / 'b.json', 'snapshot-b')
    _write(data / 'extra.json', 'written-during-the-failed-run')
    R.reset_build()
    R.restore()

    assert not snap.exists()
    assert (data / 'a.json').read_text(encoding='utf-8') == 'snapshot-a'
    assert not (data / 'extra.json').exists()
    assert R.build_state()['rollback_incomplete'] == []


def test_a_stale_snapshot_identical_to_live_data_is_archived_and_the_run_continues(tmp_path, monkeypatch):
    data, snap, archive = _dirs(tmp_path, monkeypatch)
    logs = []
    monkeypatch.setattr(R, 'log', logs.append)
    _write(data / 'a.json', 'same')
    _write(data / 'nested' / 'b.json', 'same-b')
    _write(snap / 'a.json', 'same')
    _write(snap / 'nested' / 'b.json', 'same-b')
    R.snapshot()

    archived = list(archive.glob('*'))
    assert len(archived) == 1 and (archived[0] / 'a.json').read_text(encoding='utf-8') == 'same'
    assert (snap / 'a.json').read_text(encoding='utf-8') == 'same'
    assert any('byte-identical' in m and 'archived' in m for m in logs)


def test_a_stale_snapshot_that_differs_is_refused_and_every_differing_file_is_named(tmp_path, monkeypatch):
    data, snap, archive = _dirs(tmp_path, monkeypatch)
    logs = []
    monkeypatch.setattr(R, 'log', logs.append)
    _write(data / 'advisor_analysis.json', 'live')
    _write(data / 'a.json', 'live-a')
    _write(snap / 'advisor_analysis.json', 'snapshot')
    _write(snap / 'a.json', 'live-a')
    _write(snap / 'gone.json', 'only-in-snapshot')

    with pytest.raises(RuntimeError) as raised:
        R.snapshot()

    message = str(raised.value)
    assert 'advisor_analysis.json' in message and 'gone.json' in message and 'a.json' not in message
    assert (snap / 'advisor_analysis.json').read_text(encoding='utf-8') == 'snapshot'
    assert not archive.exists()
    assert any('advisor_analysis.json' in m and 'gone.json' in m for m in logs)


def test_a_stale_snapshot_that_differs_only_in_run_status_is_archived_and_the_run_proceeds(tmp_path, monkeypatch):
    data, snap, archive = _dirs(tmp_path, monkeypatch)
    logs = []
    monkeypatch.setattr(R, 'log', logs.append)
    _write(data / 'a.json', 'same')
    _write(data / 'freshness.json', '{"status": "FAILED"}')
    _write(snap / 'a.json', 'same')
    _write(snap / 'freshness.json', '{"status": "OK"}')
    R.snapshot()

    archived = list(archive.glob('*'))
    assert len(archived) == 1 and (archived[0] / 'freshness.json').read_text(encoding='utf-8') == '{"status": "OK"}'
    assert (snap / 'freshness.json').read_text(encoding='utf-8') == '{"status": "FAILED"}'
    assert any('freshness.json' in m and 'ignored' in m and 'archived' in m for m in logs)


def test_a_stale_snapshot_that_differs_in_a_data_file_is_still_refused(tmp_path, monkeypatch):
    data, snap, archive = _dirs(tmp_path, monkeypatch)
    _write(data / 'freshness.json', '{"status": "FAILED"}')
    _write(data / 'setups.json', 'live-setups')
    _write(snap / 'freshness.json', '{"status": "FAILED"}')
    _write(snap / 'setups.json', 'snapshot-setups')

    with pytest.raises(RuntimeError, match='setups.json'):
        R.snapshot()

    assert (snap / 'setups.json').read_text(encoding='utf-8') == 'snapshot-setups'
    assert not archive.exists()


def test_a_locked_snapshot_is_copied_verified_and_removed_without_a_move(tmp_path, monkeypatch):
    data, snap, archive = _dirs(tmp_path, monkeypatch)
    logs = []
    monkeypatch.setattr(R, 'log', logs.append)
    _write(data / 'a.json', 'same')
    _write(snap / 'a.json', 'same')
    real_rename = R.os.rename

    def locked_rename(src, dst):
        if os.path.abspath(str(src)) == os.path.abspath(str(snap)) and os.path.basename(str(dst)).startswith('20'):
            raise PermissionError('[WinError 32] The process cannot access the file because it is being used by another process')
        return real_rename(src, dst)

    monkeypatch.setattr(R.os, 'rename', locked_rename)
    R.snapshot()

    archived = list(archive.glob('*'))
    assert len(archived) == 1 and (archived[0] / 'a.json').read_text(encoding='utf-8') == 'same'
    assert (snap / 'a.json').read_text(encoding='utf-8') == 'same'
    assert any('copying it into the archive instead' in m for m in logs)


def test_a_snapshot_that_still_cannot_be_removed_stays_complete_and_names_the_locked_path(tmp_path, monkeypatch):
    data, snap, archive = _dirs(tmp_path, monkeypatch)
    _write(data / 'a.json', 'same')
    _write(snap / 'a.json', 'same')

    real_rename = R.os.rename

    def locked_rename(src, dst):
        if os.path.abspath(str(src)).startswith(os.path.abspath(str(snap))):
            raise PermissionError('[WinError 32] The process cannot access the file because it is being used by another process')
        return real_rename(src, dst)

    monkeypatch.setattr(R.os, 'rename', locked_rename)
    with pytest.raises(RuntimeError) as raised:
        R.snapshot()

    message = str(raised.value)
    assert 'a.json' in message and 'dev server' in message and 'snapshot kept' in message
    assert (snap / 'a.json').read_text(encoding='utf-8') == 'same'
    assert not archive.exists()
