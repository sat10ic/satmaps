"""Offline regression coverage for feed hygiene, story parity, and W6 nightly hooks.

Attribution-ID: attr-satmaps-feed-alert-hygiene-20261026
All writable inputs are temporary; no refresh main, real adapters, or owner .env are used.
"""
import ast
import csv
import datetime as dt
import io
import itertools
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.feeds import earnings_restore, fo_oi, insider, results_nse
import copilot as CP
import footprint_build as FB
import in_play as IP
import notify as NT
import refresh_all as R
import risk_limits as RL
import stamps as S
from test_w4c import play_ctx, play_feeds, play_radar, play_registry

DAY = '2026-10-23'


@pytest.mark.parametrize('feed,kind', [
    ('results_nse', 'RESULTS_AFTER'), ('announcements', 'ORDER_WIN'), ('deals', 'INSTITUTION_BUY'),
    ('insider', 'PROMOTER_BUY'), ('fo_oi', 'FNO_LONG_BUILDUP'),
])
@pytest.mark.parametrize('bad', ['failed', 'stale', 'missing_asof', 'uncovered'])
def test_in_play_unavailable_feeds_do_not_score(feed, kind, bad):
    reg = play_registry()
    entry = reg['feeds'][feed]
    if bad == 'failed': entry['status'] = 'FAILED'
    elif bad == 'stale': entry['asof'] = '2026-10-01'
    elif bad == 'missing_asof': entry.pop('asof')
    else: entry['until'] = '2026-10-22'
    doc = IP.build(play_ctx(), feeds=play_feeds(), radar_doc=play_radar(), rs_doc={}, fno=set(),
                   regime=dict(state='STRIKE'), feed_registry=reg)
    assert kind not in {c['type'] for row in doc['rows'] for c in row['catalysts']}
    assert [p['feed'] for p in doc['unavailable']] == [feed]
    assert doc['meta']['sources'][feed]['available'] is False
    if feed == 'announcements': assert doc['eventsAhead'] == []


def test_in_play_missing_registry_and_sparse_coverage(tmp_path, monkeypatch):
    monkeypatch.setattr(IP.W, 'FEEDS_DIR', str(tmp_path))
    sources, missing = IP.feed_health(DAY)
    assert len(missing) == 5 and not any(s['available'] for s in sources.values())
    reg = play_registry()
    reg['feeds']['insider'].update(status='PARTIAL', asof='2026-10-22', until=DAY)
    sources, missing = IP.feed_health(DAY, reg)
    assert not missing and sources['insider']['available']


def test_announcements_feed_health_uses_the_retained_span_not_only_the_fetch_window(tmp_path):
    """The presence 26-Oct ONESOURCE regression: `since` is the last fetch window, while the file retains both
    announcements and board-meeting intimations. A replay inside that retained span must keep the feed available."""
    path = tmp_path / 'announcements.jsonl'
    path.write_text('\n'.join(json.dumps(r) for r in (
        dict(kind='ANNOUNCEMENT', date='2026-10-20'),
        dict(kind='BOARD_MEETING', meeting_date='2026-10-19'),
    )) + '\n', encoding='utf-8')
    reg = play_registry()
    reg['feeds']['announcements'].update(since='2026-10-27', data_file=str(path))
    sources, missing = IP.feed_health(DAY, reg)
    assert sources['announcements']['available'] is True and not [p for p in missing if p['feed'] == 'announcements']

    path.write_text('\n'.join(json.dumps(r) for r in (
        dict(kind='ANNOUNCEMENT', date='2026-10-25'),
        dict(kind='BOARD_MEETING', meeting_date='2026-10-24'),
    )) + '\n', encoding='utf-8')
    sources, missing = IP.feed_health(DAY, reg)
    assert sources['announcements']['available'] is False
    assert [p['feed'] for p in missing] == ['announcements']


@pytest.mark.parametrize('raw', ['Revoke', 'Revocation of pledge', 'Release', 'Released pledge', 'REVOKE'])
def test_pledge_release_normalises_and_scores_separately(raw):
    assert insider.acq_disp_of(raw) == 'REVOKE'
    base = dict(symbol='AAA', person_name='Promoter', is_promoter=True, quantity=50,
                filed_date=DAY, mode='Pledge', acq_disp=insider.acq_disp_of(raw))
    rows = [base, dict(base, symbol='NEW', acq_disp='PLEDGE'), dict(base, symbol='OTHER', is_promoter=False)]
    cats, _ = IP.insider_catalysts(rows, IP.Cal(DAY, ['2026-10-22', DAY]))
    assert set(cats) == {'AAA'} and cats['AAA'][0]['type'] == 'PLEDGE_RELEASE'
    assert insider.acq_disp_of('Pledge') == 'PLEDGE'


def oi_csv(day, near, far):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=['TradDt', 'FinInstrmTp', 'TckrSymb', 'XpryDt', 'ClsPric', 'OpnIntrst', 'NewBrdLotQty'])
    writer.writeheader()
    for expiry, oi in [('2026-10-29', near), ('2026-11-26', far)]:
        writer.writerow(dict(TradDt=day, FinInstrmTp='STF', TckrSymb='AAA', XpryDt=expiry, ClsPric=100, OpnIntrst=oi, NewBrdLotQty=10))
    return buf.getvalue()


def test_oi_unknown_expiry_invalidates_both_adjacent_comparisons():
    days = ['2026-10-19', '2026-10-20', '2026-10-21', '2026-10-22']
    by_day = {d: fo_oi.parse_fo_csv(oi_csv(d, near, far))
              for d, near, far in zip(days, [100, '', 110, 120], [20, 20, 30, 30])}
    missing = by_day[days[1]][0]
    assert missing['fut_oi'] is None and missing['fut_oi_contracts'] is None
    assert missing['oi_by_expiry']['2026-10-29'] is None
    rows = fo_oi.add_oi_change(by_day)
    assert all(r['oi_chg'] is None and r['oi_chg_pct'] is None for r in rows[:3])
    assert rows[3]['oi_chg'] == 10 and rows[3]['oi_chg_pct'] == pytest.approx(7.143)


def test_oi_old_partial_sum_cache_is_invalid_and_zero_is_known():
    old = dict(symbol='AAA', fut_oi=20, fut_oi_contracts=2, oi_by_expiry={'near': None, 'far': 20})
    rows = fo_oi.add_oi_change({'2026-10-22': [old], DAY: [dict(symbol='AAA', fut_oi=40)]})
    assert rows[0]['fut_oi'] is None and rows[1]['oi_chg'] is None
    assert fo_oi.parse_fo_csv(oi_csv(DAY, 0, 0))[0]['fut_oi'] == 0


@pytest.mark.parametrize('calendar', ['missing', 'unreadable', 'uncovered'])
def test_unknown_timing_without_calendar_has_no_session_anchor(tmp_path, calendar):
    path = tmp_path / 'holidays.json'
    if calendar == 'unreadable': path.write_text('{bad', encoding='utf-8')
    if calendar == 'uncovered': path.write_text('{"2025": []}', encoding='utf-8')
    hol = results_nse.load_holidays(path)
    for stamp in [DAY + 'T17:00:00', '2026-10-24T12:00:00']:
        timing = results_nse.timing_of(stamp, hol)
        assert timing == 'Unknown'
        assert FB.event_anchor([DAY, '2026-10-26'], stamp[:10], timing) is None


@pytest.mark.parametrize('stamp', [DAY, '2026-10-24', DAY + 'T25:00:00'])
def test_unknown_timing_without_filing_time_has_no_session_anchor(stamp):
    hol = {'2026': set()}
    assert results_nse.timing_of(stamp, hol) == 'Unknown'
    assert FB.event_anchor([DAY, '2026-10-26'], stamp[:10], 'Unknown') is None
    assert IP.results_catalysts([dict(symbol='AAA', filing_day=DAY, timing='Unknown')], IP.Cal(DAY, [DAY])) == {}


def test_earnings_js_string_preserves_embedded_quotes_backslashes_and_unicode():
    row = dict(symbol='AAA', filing_day=DAY, eps_yoy=12, company_name='A "quoted" company \\ desk Ω',
               dropTime=dict(session='After', note='said "results"'), isUpcoming=False)
    payload = json.dumps(row, separators=(',', ':'))
    page = 'self.__next_f.push([1,' + json.dumps('data:' + payload) + ']);'
    assert earnings_restore.extract_records(page) == [row]
    assert earnings_restore.extract_records(payload) == [row]


def story(group, lens='sub', members=None, state='EMERGING', session=DAY, score=1, name=None):
    return dict(group=group, lens=lens, members=members, state=state, session=session, score=score, name=name or group, nullPassed=True)


def bridge_events():
    return [story('A', 'super', ['a', 'b', 'c']), story('B', 'emergent', ['b', 'c', 'd'], score=9),
            story('C', 'sub', ['c', 'd', 'e'])]


def test_story_merge_is_transitive_independent_of_input_order():
    for events in itertools.permutations(bridge_events()):
        merged = NT.merge_stories(events, NT.DEFAULT_POLICY['lens_priority'])
        assert len(merged) == 1 and merged[0]['group'] == 'A'
        assert [e['group'] for e in merged[0]['also']] == ['C', 'B']
        assert merged[0]['storyScore'] == 9 and len(merged[0]['storyKeys']) == 3
    extra = [story('other-state', members=['a', 'b', 'c'], state='EXIT_WATCH'),
             story('other-day', members=['a', 'b', 'c'], session='2026-10-22')]
    assert len(NT.merge_stories(bridge_events() + extra, NT.DEFAULT_POLICY['lens_priority'])) == 3


def test_typescript_story_mirror_matches_python(tmp_path):
    node = shutil.which('node')
    ts = ROOT / 'web/node_modules/typescript/lib/typescript.js'
    if not node or not ts.exists(): pytest.skip('local Node and TypeScript are required for the mirror runtime check')
    events = bridge_events() + [story('Z', members=['x'], name='z'), story('Upper', members=['x'], name='A'),
                                story('Unicode', members=['u'], name='Ω'), story('Astral', members=['u'], name='𝒜')]
    script = """
const fs = require('fs'), ts = require(process.argv[1]);
const code = ts.transpileModule(fs.readFileSync(process.argv[2], 'utf8'), {compilerOptions: {module: ts.ModuleKind.CommonJS}}).outputText;
const mod = {exports: {}}; new Function('module', 'exports', code)(mod, mod.exports);
const events = JSON.parse(fs.readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(mod.exports.mergeStories(events)));
"""
    proc = subprocess.run([node, '-e', script, str(ts), str(ROOT / 'web/src/lib/stories.ts')],
                          input=json.dumps(events), capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    expected = [{k: v for k, v in row.items() if k not in ('storyKeys', 'storyGroups', 'storyEvents')}
                for row in NT.merge_stories(events, NT.DEFAULT_POLICY['lens_priority'])]
    assert json.loads(proc.stdout) == expected


def notify_config(tmp_path, events=(), positions=(), digest=False, **policy):
    alerts, pos = tmp_path / 'alerts.json', tmp_path / 'position_alerts.json'
    alerts.write_text(json.dumps(dict(latestSession=DAY, events=list(events))), encoding='utf-8')
    pos.write_text(json.dumps(dict(latestSession=DAY, events=list(positions))), encoding='utf-8')
    cfg = dict(alerts_file=str(alerts), position_alerts_file=str(pos), sent_file=str(tmp_path / 'sent.json'),
               log_file=str(tmp_path / 'alerts.log'), channels=dict(toast=dict(enabled=True), telegram=dict(enabled=False)),
               policy=policy, digest=dict(enabled=digest, channels=['log'], max_lines=1))
    path = tmp_path / 'notify.json'
    path.write_text(json.dumps(cfg), encoding='utf-8')
    return str(path)


def position(symbol, state, session=DAY):
    return dict(type='POSITION', lens='position', session=session, group='pos:' + symbol, name=symbol,
                symbol=symbol, state=state, action='sell shares', reason='Reason from copilot', reasons=['Reason from copilot'])


def test_position_alerts_precede_five_cluster_stories_and_dedupe(tmp_path, monkeypatch):
    positions = [position('AAA', 'EXIT'), position('BBB', 'TRIM'), position('CCC', 'HARD_STOP'), position('AAA', 'EXIT')]
    positions += [position('IGNORE', 'TAKE_PROFIT'), position('OLD', 'EXIT', '2026-10-22')]
    cfg = notify_config(tmp_path, [story(str(k), score=k) for k in range(6)], positions)
    sent = []
    monkeypatch.setattr(NT, 'send_toast', lambda title, *a: sent.append(title) or (True, 'fake'))
    monkeypatch.setattr(NT, 'load_env', lambda *a: pytest.fail('telegram is off; no .env may be read'))
    rep = NT.run(config_path=cfg, out=lambda *a: None)
    assert sent[:3] == ['Hard stop CCC', 'Exit AAA', 'Trim half BBB']
    assert len(sent) == 8 and len(rep['notified']) == 5 and len(rep['positions']) == 3
    state = json.loads((tmp_path / 'sent.json').read_text())
    assert NT.event_key(story('0', score=0)) not in state['sent']  # capped event remains unsent
    NT.run(config_path=cfg, out=lambda *a: None)
    assert len(sent) == 9 and sent[-1] == '0 is moving together'


def test_position_only_actions_dedupe_per_symbol_action_session(tmp_path, monkeypatch):
    cfg = notify_config(tmp_path, positions=[position('AAA', 'EXIT'), position('AAA', 'TRIM')])
    (tmp_path / 'alerts.json').unlink()
    sent = []
    monkeypatch.setattr(NT, 'send_toast', lambda title, *a: sent.append(title) or (True, 'fake'))
    NT.run(config_path=cfg, out=lambda *a: None)
    NT.run(config_path=cfg, out=lambda *a: None)
    assert sent == ['Exit AAA', 'Trim half AAA']
    pos = position('AAA', 'EXIT', '2026-10-26')
    (tmp_path / 'position_alerts.json').write_text(json.dumps(dict(latestSession='2026-10-26', events=[pos])))
    NT.run(config_path=cfg, out=lambda *a: None)
    assert sent == ['Exit AAA', 'Trim half AAA', 'Exit AAA']


def test_failed_position_delivery_and_truncated_digest_leave_unsent_events(tmp_path, monkeypatch):
    cfg = notify_config(tmp_path, [story('low', score=1), story('high', score=2)], [position('AAA', 'EXIT')], digest=True, max_per_session=0)
    real_log = NT.send_log
    def fail_position(title, *a):
        if '[POSITION]' in title: raise OSError('fake disk failure')
        return real_log(title, *a)
    monkeypatch.setattr(NT, 'send_log', fail_position)
    monkeypatch.setattr(NT, 'send_toast', lambda *a: (True, 'fake'))
    NT.run(config_path=cfg, out=lambda *a: None)
    sent = json.loads((tmp_path / 'sent.json').read_text())['sent']
    assert sent == [NT.event_key(story('high', score=2))]
    monkeypatch.setattr(NT, 'send_log', real_log)
    NT.run(config_path=cfg, out=lambda *a: None)
    assert len(json.loads((tmp_path / 'sent.json').read_text())['sent']) == 3


def test_position_dry_run_writes_nothing(tmp_path, monkeypatch):
    cfg = notify_config(tmp_path, positions=[position('AAA', 'HARD_STOP')])
    monkeypatch.setattr(NT, 'send_toast', lambda *a: pytest.fail('dry run must not send'))
    rep = NT.run(dry_run=True, config_path=cfg, out=lambda *a: None)
    assert len(rep['positions']) == 1
    assert not (tmp_path / 'sent.json').exists() and not (tmp_path / 'alerts.log').exists()


@pytest.mark.parametrize('token,mode', [('VALID', 'auto'), ('EXPIRED', 'off'), ('ERROR', 'off'), ('RENEWED', 'off'), (None, 'off')])
def test_nightly_copilot_token_mode_and_positions_stamp(tmp_path, monkeypatch, token, mode):
    monkeypatch.setattr(R, 'DATA', str(tmp_path))
    (tmp_path / 'freshness.json').write_text(json.dumps(dict(sources=dict(dhanToken=dict(token_status=token)))))
    calls = []
    def fake_run(**kw):
        calls.append(kw)
        return dict(asof=DAY, status='NO_POSITIONS')
    monkeypatch.setattr(CP, 'run', fake_run)
    monkeypatch.setattr(R, 'apply_risk_lock', lambda day: calls.append('guard'))
    R.refresh_positions(dt.date.fromisoformat(DAY))
    assert calls[0]['dhan'] == mode and calls[0]['asof'] == DAY and calls[-1] == 'guard'
    source = S.read_freshness(str(tmp_path))['sources']['positions']
    assert source['label'] == 'Positions' and source['as_of'] == DAY and source['status'] == 'ok'
    assert bool(source['reason']) == (mode == 'off')
    monkeypatch.setattr(S, 'CF', str(tmp_path / 'cf'))
    monkeypatch.setattr(S, 'FEEDS', str(tmp_path / 'feeds'))
    monkeypatch.setattr(S, '_parquet_max', lambda *a: DAY)
    monkeypatch.setattr(S, '_bhav_max', lambda: DAY)
    refreshed = S.write_freshness(str(tmp_path), dt.date.fromisoformat(DAY), 'fake')
    assert refreshed['sources']['positions'] == source


def test_nightly_copilot_exception_is_nonfatal_and_guard_still_runs(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(R, 'DATA', str(tmp_path))
    monkeypatch.setattr(R, 'log', print)
    calls = []
    def fail(**kw): raise RuntimeError('secret-not-for-logs')
    monkeypatch.setattr(CP, 'run', fail)
    monkeypatch.setattr(R, 'apply_risk_lock', lambda day: calls.append(day))
    R.refresh_positions(dt.date.fromisoformat(DAY))
    source = S.read_freshness(str(tmp_path))['sources']['positions']
    assert source['status'] == 'unknown' and source['as_of'] is None and len(calls) == 1
    assert 'secret-not-for-logs' not in capsys.readouterr().out


@pytest.mark.parametrize('reset,manual,locked', [('2026-10-25T09:15:00+05:30', False, False),
                                               ('2026-10-26T09:15:00+05:30', False, True),
                                               ('2026-10-27T09:15:00+05:30', False, True), (None, True, True)])
def test_nightly_snipes_guard_uses_next_session_lock(tmp_path, monkeypatch, reset, manual, locked):
    monkeypatch.setattr(R, 'DATA', str(tmp_path))
    risk = tmp_path / 'risk.json'
    monkeypatch.setattr(RL.C, 'RISK_STATE', str(risk))
    risk.write_text(json.dumps(dict(state='LOCKED', asof=DAY, reset_at=reset,
                                   locks=[dict(reset_at=reset, manual_reset=manual, message='loss limit')])))
    setups = tmp_path / 'setups.json'
    setups.write_text(json.dumps(dict(session=DAY, snipes=dict(status='ACT', candidates=[dict(s='AAA', status='ACT'), dict(s='BBB', status='UNKNOWN')]))))
    lock = R.apply_risk_lock(dt.date.fromisoformat(DAY))
    doc = json.loads(setups.read_text())
    assert lock['locked'] is locked and doc['riskLock'] == lock
    assert doc['snipes']['status'] == ('STALK' if locked else 'ACT')
    assert doc['snipes']['candidates'][0]['status'] == ('STALK' if locked else 'ACT')
    assert doc['snipes']['candidates'][1]['status'] == 'UNKNOWN'
    if locked:
        assert 'risk limit lock' in doc['snipes']['candidates'][0]['notes']
        assert lock['reason'] == 'loss limit' and lock['until'] == reset
    assert not list(tmp_path.glob('.setups-risk-*.tmp'))


def test_nightly_w6_hook_is_after_snipes_before_ledger_and_notify_is_independent():
    tree = ast.parse(Path(R.__file__).read_text(encoding='utf-8'))
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    hook = next(n for n in ast.walk(main) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'refresh_positions')
    def command(label):
        return next(n for n in ast.walk(main) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'run'
                    and n.args and isinstance(n.args[0], ast.Constant) and n.args[0].value == label)
    # wave 2d: notify moved out of main() into send_alerts(), called only after the run is committed
    alerts = next(n for n in ast.walk(main) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'send_alerts')
    helper = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'send_alerts')
    assert any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'run' and n.args
               and isinstance(n.args[0], ast.Constant) and n.args[0].value == 'cluster radar notify' for n in ast.walk(helper))
    ledger = next(n for n in ast.walk(main) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'snipe_ledger_step')
    assert command('cluster radar').lineno < hook.lineno < ledger.lineno < command('today final').lineno < alerts.lineno
    radar_try = next(n for n in ast.walk(main) if isinstance(n, ast.Try) and command('cluster radar') in list(ast.walk(ast.Module(body=n.body, type_ignores=[]))))
    assert alerts not in list(ast.walk(radar_try))
