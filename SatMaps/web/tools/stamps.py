"""Shared freshness helpers: NSE trading calendar, per-file _meta stamps, freshness.json (FRESHNESS_PLAN.md B/C)."""
import datetime as dt, glob, json, os, re, sys

H = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H); SAT = os.path.dirname(WEB); KG = os.path.dirname(SAT)
BHAV = os.path.join(KG, 'data', 'bhavcopy'); CF = os.path.join(KG, 'chartforge')
if H not in sys.path: sys.path.insert(0, H)
import atomic_io  # noqa: E402  shared atomic writer (RB_OPS 5)
_HOL = json.load(open(os.path.join(H, 'nse_holidays.json'), encoding='utf-8'))

def calendar_status(year):
    """'official' = an NSE list is in nse_holidays.json; 'unverified' = named in unverified_years (no dates are used); 'missing' = no list."""
    y = str(year)
    if isinstance(_HOL.get(y), list): return 'official'
    if y in (_HOL.get('unverified_years') or []): return 'unverified'
    return 'missing'

def calendar_exact(d):
    """True only when the year has an official NSE list. Answers for other years use the weekday rule and must be flagged inexact."""
    return calendar_status(d.year) == 'official'

def is_trading_day(d):
    """Weekend = closed. A year with an official list = closed on its listed holidays. A year that is missing or unverified is never
    blocked: weekdays are trading days and a UserWarning says the calendar is stale (RB_OPS 4)."""
    if d.weekday() >= 5: return False
    y = str(d.year)
    if calendar_status(y) != 'official':
        import warnings
        warnings.warn(f'NSE holiday list for {y} is {calendar_status(y)} in web/tools/nse_holidays.json: calendar stale, weekday rule only (no holiday blocked)', UserWarning)
        return True
    return d.isoformat() not in _HOL[y]

def prev_trading_day(d):
    d -= dt.timedelta(days=1)
    while not is_trading_day(d): d -= dt.timedelta(days=1)
    return d

def expected_day(now=None):
    """Last NSE session whose bhavcopy should exist: today after 18:00 IST, else the previous session."""
    now = now or dt.datetime.now(); d = now.date()
    return d if (is_trading_day(d) and now.hour >= 18) else prev_trading_day(d)

def sessions_between(a, b):
    """Trading sessions from date a up to date b (0 when equal, positive when a is older)."""
    a, b = dt.date.fromisoformat(a[:10]), dt.date.fromisoformat(b[:10]); sign = 1
    if a > b: a, b, sign = b, a, -1
    n, d = 0, a
    while d < b:
        d += dt.timedelta(days=1)
        if is_trading_day(d): n += 1
    return sign * n

def floor_session(s):
    d = dt.date.fromisoformat(s[:10])
    while not is_trading_day(d): d -= dt.timedelta(days=1)
    return d.isoformat()

# ---- sources -------------------------------------------------------------------------------------------------
def _parquet_max(kind):
    import pyarrow.parquet as pq
    fs = sorted(glob.glob(os.path.join(CF, 'data', 'daily', f'{kind}-20[0-9][0-9].parquet')))
    return str(pq.read_table(fs[-1], columns=['date']).column('date').to_pandas().max())[:10] if fs else None

def _bhav_max():
    best = None
    for p in glob.glob(os.path.join(BHAV, 'sec_bhavdata_full_*.csv')):
        m = re.search(r'(\d{2})(\d{2})(\d{4})\.csv$', p)
        if m:
            v = f'{m.group(3)}-{m.group(2)}-{m.group(1)}'
            if best is None or v > best: best = v
    return best

def _json(p):
    try: return json.load(open(p, encoding='utf-8'))
    except Exception: return None

FEEDS = os.path.join(SAT, 'design', 'data', 'feeds')  # W4a: tools/feeds outputs

def _feed_asof(name):  # W4a
    """asof of a W4a feed from design/data/feeds/feed_registry.json. After a FAILED run the registry keeps the retained data's date, so a
    broken feed shows as stale instead of disappearing."""
    e = ((_json(os.path.join(FEEDS, 'feed_registry.json')) or {}).get('feeds') or {}).get(name) or {}
    return e.get('asof')

def source_dates(data_dir):
    ev = _json(os.path.join(CF, 'data', 'extra-ep', 'events.json')) or {}
    pulse = os.path.join(CF, 'data', 'extra-ep', 'earnings_pulse_cycle.json'); pd_ = None
    if os.path.exists(pulse):
        xs = re.findall(r'20\d\d-\d\d-\d\d', open(pulse, encoding='utf-8').read()); pd_ = max(xs) if xs else None
    ipo = _json(os.path.join(data_dir, 'ipo.json')) or {}
    rts = _json(os.path.join(data_dir, 'rts_events.json')) or {}
    upd = ev.get('updatedAt')
    if upd:  # UTC stamp -> IST date
        upd = (dt.datetime.fromisoformat(upd.replace('Z', '+00:00')) + dt.timedelta(hours=5, minutes=30)).date().isoformat()
    # W4a: results & news, deals, the IPO list and the earnings dates now come from the tools/feeds artifacts; the old sources are the fallback.
    res_meta = _json(os.path.join(FEEDS, 'results_nse.meta.json')) or {}
    promo = _json(os.path.join(FEEDS, 'ipo_identity_promoted.json')) or {}
    ipo_asof = promo.get('asof') if promo.get('promoted') else None
    positions = ((read_freshness(data_dir) or {}).get('sources') or {}).get('positions')
    if positions is None:
        doc = _json(os.path.join(data_dir, 'positions_copilot.json')) or {}
        positions = dict(label='Positions', as_of=doc.get('asof') if doc.get('status') != 'ERROR' else None, max_lag=0)
    # Dates and timing of results come from NSE announcements (merged file); the QUALITY label still needs the manual earningspulse export,
    # so it is tracked separately (quality_as_of) and only ever produces a warning, never a stale-data error.
    # label, as_of, allowed lag in sessions
    return {
        'bhavcopy': dict(label='NSE bhavcopy', as_of=_bhav_max(), max_lag=0),
        'prices': dict(label='Prices (chartforge)', as_of=_parquet_max('daily'), max_lag=0),
        'index': dict(label='Index closes', as_of=_parquet_max('index'), max_lag=0),
        'events': dict(label='Results & news', as_of=_feed_asof('announcements') or upd, max_lag=0),  # W4a
        'earnings': dict(label='Earnings pulse', as_of=_feed_asof('results_nse') or pd_, max_lag=5,
                         quality_as_of=res_meta.get('quality_asof') or pd_),  # W4a
        'ipoList': dict(label='NSE IPO list', as_of=ipo_asof or ipo.get('nseListAsOf'), max_lag=5),  # W4a
        'deals': dict(label='Bulk/block deals', as_of=_feed_asof('deals') or ((rts.get('changesSince') or {}).get('deals_last_session')), max_lag=1),  # W4a
        'positions': dict(positions),  # W6
        'participantOI': dict(label='Participant OI', as_of=_feed_asof('participant_oi'), max_lag=1),
        'fiiCash': dict(label='FII/DII cash', as_of=_feed_asof('fiidii_cash'), max_lag=1),
    }

# ---- files ---------------------------------------------------------------------------------------------------
FILES = {  # file: (builder, sources, frozen-reason or None)
    'flow_panel.json': ('web/tools/flow_panel_payload.py', ['prices', 'index', 'deals', 'participantOI', 'fiiCash'], None),
    'today_slice.json': ('web/tools/build_today.py', ['bhavcopy'], None),
    'edge.json': ('web/tools/build_edge.py', ['prices', 'index'], None),
    'leaders.json': ('web/tools/build_leaders.py', ['bhavcopy', 'index'], None),
    'monitor.json': ('web/tools/build_monitor.py', ['bhavcopy', 'index'], None),
    'readings.json': ('web/tools/readings.py', ['bhavcopy'], None),
    'ipo.json': ('web/tools/build_ipo.py', ['prices', 'index', 'ipoList'], None),
    'ipo_casebook.json': ('web/tools/build_ipo.py', [], 'static reference cases'),
    'ep.json': ('web/tools/build_ep.py', ['prices', 'events', 'earnings'], None),
    'setups.json': ('web/tools/build_setups.py', ['prices', 'events'], None),
    'rts_ohlc.json': ('web/tools/build_rts.py', ['prices'], None),
    'rts_pack.json': ('design/build/desk.html (v00a prototype)', [], 'frozen prototype pack (Flow / Record / Compare tabs only)'),
    'rts_events.json': ('tools/build_rts_events.py', ['deals'], 'frozen prototype event board (Record tab only)'),
    'rts_histories.json': ('tools/build_rts_histories.py', [], 'frozen prototype histories (kept for reference; Flow reads setups.json)'),
    'rts_metrics.json': ('tools/build_rts_metrics.py', [], 'frozen prototype metrics (kept for reference; Flow reads setups.json)'),
}
# W2-wire: outputs whose steps are NON-FATAL, so they are stamped as each step finishes instead of being enforced by check_stamps
# (a step that fails keeps the previous file and its old _meta, which is the freshness signal). They are not on any screen yet.
OUTPUTS = {
    'features.json': ('web/tools/features.py', ['prices']),
    'archetypes.json': ('web/tools/archetypes.py', ['prices', 'events']),
    'theme_tells.json': ('web/tools/theme_tells.py', ['prices']),
    'event_guard.json': ('web/tools/event_guard.py', ['events', 'earnings']),
    'presence.json': ('web/tools/presence.py', ['prices']),
    'structure.json': ('web/tools/structure.py', ['prices']),   # EGE_W3: stamped by refresh_all.structure_step right after the W2-wire steps
    'decisions.json': ('web/tools/decisions.py', ['prices']),   # EGE_A: stamped by refresh_all.decisions_step after the snipe ledger
    'lane_ledgers.json': ('web/tools/lane_ledger.py', ['prices']),   # RB_LANES: stamped by refresh_all.lane_ledger_step after lanes
    'member_history.json': ('web/tools/member_history.py', ['bhavcopy']),   # stamped by refresh_all.member_history_step after the features step
    'market_state.json': ('web/tools/market_state.py', ['prices', 'index']),   # PE_STATE: refresh_all.market_state_step
    'kalman.json': ('web/tools/kalman.py', ['prices']),                        # PE_KALMAN: refresh_all.kalman_step
    'teachers.json': ('web/tools/teachers/dispatcher.py', ['prices']),         # PE_TEACHERS: refresh_all.teachers_step
    'decision_strip.json': ('web/tools/decision_strip.py', ['prices', 'index']),   # TONIGHT read: refresh_all.decision_strip_step
}
SERIES = {'candles': 'today_slice.json', 'edge_series': 'edge.json', 'leaders_series': 'leaders.json', 'ep_series': 'ep.json',
          'ipo_series': 'ipo.json', 'monitor_days': 'monitor.json'}
SCREENS = {'today': ['today_slice.json', 'setups.json', 'leaders.json', 'edge.json', 'readings.json'], 'market': ['monitor.json', 'today_slice.json'],
           'map': ['today_slice.json', 'edge.json', 'readings.json'], 'ipo': ['ipo.json', 'today_slice.json'], 'ep': ['ep.json', 'edge.json'],
           'setups': ['setups.json', 'today_slice.json', 'leaders.json', 'readings.json'], 'flow': ['setups.json', 'today_slice.json'],
           'record': ['rts_events.json'], 'compare': ['rts_pack.json']}

def file_asof(d):
    if not isinstance(d, dict): return None
    for k in ('session', 'asof', 'as_of'):
        v = d.get(k)
        if isinstance(v, str) and re.match(r'20\d\d-\d\d-\d\d', v): return v[:10]
    return (d.get('_meta') or {}).get('as_of')

def require_session(data_dir, builder, E):
    f = {'build_edge': 'edge.json', 'build_leaders': 'leaders.json', 'build_monitor': 'monitor.json', 'readings': 'readings.json', 'build_ipo': 'ipo.json',
         'build_ep': 'ep.json', 'build_setups': 'setups.json'}[builder]
    a = file_asof(_json(os.path.join(data_dir, f)))
    if a != E.isoformat(): raise RuntimeError(f'{builder} wrote {f} for {a}, expected {E}')

def _stamp_one(data_dir, f, run_id, now, src, spec=None, inputs_stale=None):
    """Write the _meta stamp of one output in place (atomic). Returns the meta dict, or None when the file is missing / not a JSON object.
    inputs_stale: the upstream steps that failed this run. Such an output is stamped status STALE, never fresh (RB_OPS 8)."""
    builder, srcs, frozen = spec if spec is not None else FILES[f]
    p = os.path.join(data_dir, f); d = _json(p)
    if not isinstance(d, dict): return None
    if frozen and d.get('_meta', {}).get('as_of'):
        meta = dict(d['_meta'], run_id=run_id, checked_at=now)
    else:
        meta = dict(as_of=file_asof(d), built_at=now if not frozen else None, builder=builder, run_id=run_id,
                    sources=[dict(id=s, as_of=src[s]['as_of']) for s in srcs], frozen=frozen)
    stale = list(inputs_stale or [])
    meta['status'] = 'STALE' if stale else 'OK'
    meta['inputs_stale'] = stale
    d['_meta'] = meta
    atomic_io.write_text_atomic(p, json.dumps(d, ensure_ascii=False, separators=(',', ':')))
    return meta


def stamp_output(data_dir, fname, E=None, run_id=None, inputs_stale=None):  # W2-wire
    """Stamp ONE non-fatal builder output as soon as its step finishes, with the same _meta shape stamp_all writes at the end of
    the run. A step that fails leaves the previous file unstamped (its old _meta keeps the old run id), which is the freshness signal."""
    if fname not in FILES and fname not in OUTPUTS: raise KeyError(f'{fname} is not a stamped output')
    spec = FILES.get(fname)
    if spec is None:
        builder, srcs = OUTPUTS[fname]; spec = (builder, srcs, None)
    now = dt.datetime.now().isoformat(timespec='seconds') + '+05:30'
    return _stamp_one(data_dir, fname, run_id, now, source_dates(data_dir), spec=spec, inputs_stale=inputs_stale)


def stamp_all(data_dir, E, run_id):
    now = dt.datetime.now().isoformat(timespec='seconds') + '+05:30'; src = source_dates(data_dir)
    for f in FILES:
        _stamp_one(data_dir, f, run_id, now, src)
    for sd, parent in SERIES.items():
        if os.path.isdir(os.path.join(data_dir, sd)):
            pm = (_json(os.path.join(data_dir, parent)) or {}).get('_meta', {})
            atomic_io.write_json_atomic(os.path.join(data_dir, sd, '_meta.json'),
                                        dict(as_of=pm.get('as_of'), built_at=pm.get('built_at'), builder=pm.get('builder'), run_id=run_id, parent=parent))

def write_freshness(data_dir, E, run_id, status='OK', error=None, build=None):
    """freshness.json for the run. `build` is the step-state block the UI honesty line reads (RB_OPS 2/6):
    {status: OK|BUILD_DEGRADED, degraded: [{step, status, reason}], steps: [...], surveillance: {...}, ...}."""
    src = source_dates(data_dir); Es = E.isoformat()
    for k, s in src.items():
        if s['as_of']:
            lag = max(0, sessions_between(floor_session(s['as_of']), Es)); s['lag'] = lag
            s['status'] = 'ok' if lag <= s['max_lag'] else 'stale'
        else: s['lag'] = None; s['status'] = 'unknown'
        qa = s.get('quality_as_of')  # W4a: quality labels (manual earningspulse export) lag is a warning, not a stale-data error
        if qa:
            s['quality_lag'] = max(0, sessions_between(floor_session(qa), Es))
            if s['quality_lag'] > s['max_lag']:
                s['warning'] = 'quality labels: manual export needed'; s['label'] = f"{s['label']} (quality labels: manual export needed)"
    # W6-token: wall-clock validity is independent of trading-session freshness.
    token = ((read_freshness(data_dir) or {}).get('sources') or {}).get('dhanToken')
    if token:
        src['dhanToken'] = token
    files = {}
    # OUTPUTS (non-fatal, stamped per step) are listed too, so the UI honesty line sees their as_of and lag (they are not in the hard gate).
    listed = [(f, b, s, None) for f, (b, s) in OUTPUTS.items()] + [(f, b, s, fr) for f, (b, s, fr) in FILES.items()]
    for f, builder, srcs, frozen in listed:
        d = _json(os.path.join(data_dir, f))
        if d is None: continue
        a = file_asof(d); m = d.get('_meta') or {}
        files[f] = dict(as_of=a, built_at=m.get('built_at'), builder=builder, frozen=frozen,
                        lag=(max(0, sessions_between(a, Es)) if a else None))
    screens = {}
    for sc, fs in SCREENS.items():
        xs = [files[f] for f in fs if f in files]
        frozen_xs = [x for x in xs if x['frozen']]
        # A refreshed sidecar (rts_ohlc) must not hide a frozen pack the tab still draws.
        if frozen_xs:
            a = min((x['as_of'] for x in frozen_xs if x['as_of']), default=None)
            frozen = True
        else:
            live = [x for x in xs if not x['frozen']] or xs
            a = min((x['as_of'] for x in live if x['as_of']), default=None)
            frozen = False
        screens[sc] = dict(as_of=a, files=fs, frozen=frozen, lag=(max(0, sessions_between(a, Es)) if a else None))
    cal = []; d = E
    while len(cal) < 15: cal.append(d.isoformat()); d = prev_trading_day(d)
    out = dict(expected=Es, run_id=run_id, status=status, error=error, generated_at=dt.datetime.now().isoformat(timespec='seconds') + '+05:30',
               sessions=cal[::-1], sources=src, files=files, screens=screens, build=build or {'status': 'OK', 'degraded': [], 'steps': [], 'writeNotes': []})
    _write_freshness_file(data_dir, out)
    return out

def _write_freshness_file(data_dir, out):
    atomic_io.write_text_atomic(os.path.join(data_dir, 'freshness.json'), json.dumps(out, ensure_ascii=False, indent=1))

def write_build_state(data_dir, build):
    """Merge the run's step-state block into freshness.json (called again after the post-commit steps, so their failures show too)."""
    out = read_freshness(data_dir) or {}
    out['build'] = build
    _write_freshness_file(data_dir, out)
    return build

def read_freshness(data_dir):
    return _json(os.path.join(data_dir, 'freshness.json'))

def write_dhan_token(data_dir, result):  # W6-token
    """Only an allowlisted status and parsed expiry cross into the public freshness file."""
    token_status = result.get('status')
    if token_status not in ('VALID', 'RENEWED', 'LOGGED_IN', 'EXPIRED', 'NOT_CONFIGURED', 'ERROR'):
        token_status = 'ERROR'
    expiry = None
    try:
        value = dt.datetime.fromisoformat(result.get('valid_until') or '')
        expiry = value.isoformat()
    except (ValueError, TypeError):
        pass
    good = token_status in ('VALID', 'RENEWED', 'LOGGED_IN')
    messages = {
        'EXPIRED': "Token expired. Double-click 'Dhan Login.cmd' (PIN + 6-digit authenticator code)",
        'NOT_CONFIGURED': 'Dhan token is not configured. Double-click Dhan Login.cmd after setting DHAN_CLIENT_ID.',
        'ERROR': 'Dhan token check failed. Double-click Dhan Token Status.cmd.',
    }
    source = dict(label='Dhan token', status='ok' if good else 'stale' if token_status == 'EXPIRED' else 'unknown',
                  token_status=token_status, valid_until=expiry, message=messages.get(token_status, 'Token valid.'),
                  checked_at=dt.datetime.now().isoformat(timespec='seconds') + '+05:30',
                  as_of=dt.date.today().isoformat() if good else None, max_lag=0, lag=0 if good else None)
    out = read_freshness(data_dir) or {}
    out.setdefault('sources', {})['dhanToken'] = source
    _write_freshness_file(data_dir, out)
    return source


def write_positions(data_dir, result, dhan='off', reason=None):  # W6
    """Stamp the completed assessment, including a safe reason when Dhan was disabled."""
    asof = result.get('asof') if result.get('status') not in ('ERROR', None) else None
    source = dict(label='Positions', as_of=asof, max_lag=0, lag=0 if asof else None,
                  status='ok' if asof else 'unknown', dhan=dhan, reason=reason,
                  message=reason or ('Position assessment complete.' if asof else 'Position copilot failed; assessment unavailable.'),
                  checked_at=dt.datetime.now().isoformat(timespec='seconds') + '+05:30')
    out = read_freshness(data_dir) or {}
    out.setdefault('sources', {})['positions'] = source
    _write_freshness_file(data_dir, out)
    return source

def write_failure(data_dir, E, run_id, err, build=None):
    old = read_freshness(data_dir) or {}
    try:
        out = write_freshness(data_dir, E, run_id, status='FAILED', error=err, build=build)
        out['lastGood'] = old.get('run_id') if old.get('status') == 'OK' else old.get('lastGood')
        _write_freshness_file(data_dir, out)
    except Exception as e:  # noqa: BLE001
        print('could not write freshness failure:', e)
