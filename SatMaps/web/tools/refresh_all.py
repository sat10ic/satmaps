"""One pipeline for every web/ data file (plan: web/audit_20261010/freshness/FRESHNESS_PLAN.md, approved 2026-10-11).

Order (each step refuses to run on stale input; a non-fatal step that fails is recorded in freshness.json build.steps):
  1 fetch bhavcopy for every missing trading day up to E   (tools/fetch_bhavcopy.py, retries)
    and the NSE surveillance lists (tools/fetch_surveillance.py; a failed fetch is recorded, it does not roll the screens back)
    and the W4a data feeds (tools/feeds: fno_symbols, price bands, corp actions, announcements, results, deals, insider, F&O OI,
     IPO identity + promote; non-fatal; a feed that exits non-zero is recorded FAILED, a feed without a CLI cannot exit 0)
  2 chartforge price + index store                         (chartforge/tools/build_bhavcopy_db.py; skipped when already at E)
  3 today base: fresh legacy build for E + export          (web/tools/build_today.py base)
  4 edge -> leaders -> monitor -> ipo -> ep (fatal, each checked against E), then:
    cluster radar (W4b) -> features -> member history (non-fatal) -> W4c (edge stats, footprint files, rs quality, in-play list)
    -> structure (EGE_W3) -> market_state (PE_STATE) -> kalman (PE_KALMAN)                 [non-fatal, stamped as each finishes]
    -> archetypes -> theme_tells -> event guard -> presence                              [non-fatal, stamped as each finishes]
    -> ledger phase A -> readings -> build_setups (fatal) -> top movers audit (non-fatal) -> risk-lock guard / copilot
    -> teachers (PE_TEACHERS, non-fatal; after build_setups, it reads setups.json)
    -> wrapper research archive (non-fatal; preserves versioned inputs after teachers)
    -> decisions (EGE_A, non-fatal; BUILD_DEGRADED when it fails) -> lanes (defensive: STALE when lanes.run is missing)
    -> lane ledgers (RB_LANES forward paper: design/data/lane_ledgers/*.jsonl + lane_ledgers.json; non-fatal)
    -> LAB provenance (A1: lane maturities read through decisions.lane_maturity; non-fatal, FAILED when it fails)
    -> decision strip (TONIGHT read: decision_strip.json; non-fatal, stamped)
    -> snipe ledger (AFTER decisions, so the ledger summary it writes is the one decisions reads on the next run)
  5 today final + map/rts refresh                          (build_today.py final, build_rts.py)
  6 stamps + freshness.json (with the build.steps block) + check_stamps.py, then the run is committed (snapshot dropped)
  6b notify (alerts) - ONLY after step 6 succeeded; a rolled-back run logs "alerts held: run rolled back" and sends nothing
  7 track-record rebuild (tools/build_track_record.py --out and --pack; logged, does not roll the screens back)
On any failure web/public/data is rolled back to the snapshot taken at the start, and the failure is written to
freshness.json (status FAILED) so the UI shows it.

Usage: python web/tools/refresh_all.py [--asof YYYY-MM-DD] [--wait-until 21:00] [--force]
E = last NSE trading day <= today (today counts only after 18:00 IST). Exit 0 = done or already fresh, 2 = holiday/skip,
1 = failed (snapshot restored), 3 = bhavcopy for E not published yet (after waiting)."""
import argparse, datetime as dt, filecmp, json, os, shutil, subprocess, sys, tempfile, time, uuid, glob

H = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H); SAT = os.path.dirname(WEB); KG = os.path.dirname(SAT)
DATA = os.path.join(WEB, 'public', 'data'); SNAP = os.path.join(WEB, '.data_snapshot'); SNAP_ARCHIVE = os.path.join(WEB, '.data_snapshot_archive')
# Run-status files that a failed run legitimately rewrites into public/data AFTER restore(): stamps.write_failure (via write_freshness) and
# write_build_state only touch freshness.json, and write_dhan_token / write_positions also merge their status into the same file. A completed
# rollback can therefore differ by freshness.json alone, so the stale-snapshot guard ignores these files; every other file must stay byte-identical.
SNAPSHOT_STATUS_FILES = frozenset({'freshness.json'})
BHAV = os.path.join(KG, 'data', 'bhavcopy'); CF = os.path.join(KG, 'chartforge')
PY = sys.executable; LOGD = os.path.join(WEB, 'audit_20261010', 'freshness'); LOG = os.path.join(LOGD, 'runs.log')
sys.path.insert(0, H)
import atomic_io  # noqa: E402  (shared atomic writer + UTF-8 stdio, RB_OPS 3 and 5)
import stamps  # noqa: E402

CHILD_ENV = {'PYTHONIOENCODING': 'utf-8', 'PYTHONUTF8': '1'}   # RB_OPS 3: children print UTF-8 too, not only this process

def _child_env(extra=None):
    return {**os.environ, **CHILD_ENV, **(extra or {})}

# ---- step state (RB_OPS 2 / 6): every non-fatal step records OK | PARTIAL | BLOCKED | FAILED | STALE here; freshness.json build.steps carries it
_BUILD = {'steps': [], 'surveillance': None}

def reset_build():
    _BUILD['steps'] = []; _BUILD['surveillance'] = None; _BUILD['rollback_incomplete'] = []
    atomic_io.WRITE_NOTES.clear(); atomic_io.FAILED_WRITES.clear()

def note_step(label, status, reason=''):
    _BUILD['steps'].append({'step': label, 'status': status, 'reason': str(reason)[:300]})

def failed_steps():
    return {s['step'] for s in _BUILD['steps'] if s['status'] in ('FAILED', 'STALE')}

def build_state():
    """The block freshness.json carries for the UI honesty line. BUILD_DEGRADED only when a non-fatal step FAILED or went STALE (BLOCKED is expected for the
    manual earningspulse import and does not degrade the build), or a write did not update its target (atomic_io.FAILED_WRITES, named by file).
    A copy-then-delete that re-read and verified the target is not degradation: it is listed in writeNotes."""
    degraded = [s for s in _BUILD['steps'] if s['status'] in ('FAILED', 'STALE')]
    for name in sorted(set(atomic_io.FAILED_WRITES)):
        degraded.append({'step': f'atomic write {name}', 'status': 'FAILED', 'reason': 'target not updated: the replace and the verified copy both failed'})
    copied = sorted(set(atomic_io.WRITE_NOTES))
    write_notes = [] if not copied else [dict(note=f'written by copy: {len(copied)} files', files=copied,
                                              verify='each target re-read; size and SHA-256 match the temp file')]
    return {'status': 'BUILD_DEGRADED' if degraded else 'OK', 'degraded': degraded, 'steps': list(_BUILD['steps']),
            'rollback_incomplete': sorted(set(_BUILD.get('rollback_incomplete') or [])),
            'surveillance': _BUILD['surveillance'], 'writeNotes': write_notes, 'atomic_fallbacks': copied,
            'updated_at': dt.datetime.now().isoformat(timespec='seconds') + '+05:30'}

def log(msg):
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} IST  {msg}"; print(line, flush=True)
    os.makedirs(LOGD, exist_ok=True); open(LOG, 'a', encoding='utf-8').write(line + '\n')

def run(label, args, cwd=SAT, env=None):
    t = time.time(); log(f'start {label}: {" ".join(args)}')
    p = subprocess.run(args, cwd=cwd, env=_child_env(env), capture_output=True, text=True, encoding='utf-8', errors='replace')
    tail = (p.stdout + p.stderr).strip().splitlines()[-30:]
    for l in tail: log(f'   | {l}')
    log(f'end {label}: exit {p.returncode} in {time.time() - t:.0f}s')
    if p.returncode != 0: raise RuntimeError(f'{label} failed (exit {p.returncode})')

# W4a: data feeds (tools/feeds/*). Every step is NON-FATAL: a failed or blocked feed is logged and the screens still rebuild (the
# freshness strip then shows the feed as stale). They write design/data/feeds/* only, never web/public/data, so no rollback is needed.
# Order matters: results_nse reads the announcements file; ipo_identity writes a candidate that promote_ipo_identity validates against the live
# file (same header and columns, no symbol lost, newest listing not older), backs up the old one and copies over. earnings_restore.py imports
# any earningspulse browser snapshot the owner dropped in design/data/feeds/_snapshots/ (steps in tools/feeds/README.md); with none it exits 3
# (BLOCKED, expected) and results_nse still derives results dates/timing from NSE. Quality labels are the only part that needs the export.
# Exit codes (feedlib.exit_code): 0 OK, 2 PARTIAL, 3 BLOCKED, 1 FAILED. Only 1 (or a crash) is recorded as FAILED.
W4A_FEEDS = [  # W4a
    ('fno_symbols refresh', 'fno_symbols_feed.py', 120),        # the only F&O symbol refresh: the duplicate run in the old main() is gone (RB_OPS 2)
    ('price_bands feed', 'price_bands.py', 180),
    ('corp_actions feed', 'corp_actions.py', 180),
    ('announcements + board meetings', 'announcements.py', 900),
    ('earningspulse snapshot import (manual export; exit 3 = none dropped)', 'earnings_restore.py', 120),
    ('results from NSE announcements', 'results_nse.py', 300),
    ('bulk/block deals', 'deals.py', 600),
    ('insider (PIT)', 'insider.py', 1800),
    ('F&O OI + basis', 'fo_oi.py', 900),
    ('IPO identity candidate', 'ipo_identity.py', 300),
    ('IPO identity promote', 'promote_ipo_identity.py', 120),
    ('india_vix feed', 'india_vix.py', 300),   # PE_STATE input (market_state.py); 60-day chunks, merges with earlier rows
    ('index history feed', 'index_history.py', 300),   # PE_STATE input (market_state.py); 4 indices, incremental window, merges with earlier rows
    ('fiidii cash feed', 'fiidii_cash.py', 120),       # PE_STATE input (market_state.py); latest-session endpoint, accumulates run by run
    ('participant OI feed', 'participant_oi.py', 300), # decision strip input (FII index-futures positioning); incremental window, merges with earlier rows
]
W4A_STATUS = {0: 'OK', 2: 'PARTIAL', 3: 'BLOCKED', 1: 'FAILED'}

def w4a_feeds():  # W4a
    for label, script, tmo in W4A_FEEDS:
        t = time.time(); log(f'start W4a feed {label}: tools/feeds/{script}')
        try:
            p = subprocess.run([PY, os.path.join(SAT, 'tools', 'feeds', script)], cwd=SAT, env=_child_env(), capture_output=True, text=True,
                               encoding='utf-8', errors='replace', timeout=tmo)
            for l in (p.stdout + p.stderr).strip().splitlines()[-6:]: log(f'   | {l}')
            status = W4A_STATUS.get(p.returncode, 'FAILED')
            note_step(label, status, f'exit {p.returncode}' if status in ('FAILED', 'BLOCKED') else '')
            log(f'end W4a feed {label}: exit {p.returncode} in {time.time() - t:.0f}s' + ('' if p.returncode in (0, 2, 3) else ' (feed not updated; screens still rebuild)'))
        except Exception as e:  # noqa: BLE001
            note_step(label, 'FAILED', f'{type(e).__name__}: {e}')
            log(f'W4a feed {label} failed ({type(e).__name__}: {e}); screens still rebuild')
    try:
        p = subprocess.run([PY, os.path.join(SAT, 'tools', 'feeds', 'check_feeds.py')], cwd=SAT, env=_child_env(), capture_output=True, text=True,
                           encoding='utf-8', errors='replace', timeout=60)
        for l in (p.stdout + p.stderr).strip().splitlines()[-12:]: log(f'   | {l}')
        log(f'W4a feed freshness gate exit {p.returncode} (informational; 1 = a feed is stale, failed or needs the manual earningspulse export)')
    except Exception as e:  # noqa: BLE001
        log(f'W4a feed freshness gate not run ({e})')

W4C_STEPS = [  # W4c: (label, script in web/tools); order matters: in_play reads rs_quality.json and cluster_radar.json
    ('edge stats', 'edge_stats.py'),
    ('footprint files', 'footprint_build.py'),
    ('rs quality', 'rs_quality.py'),
    ('stocks in play', 'in_play.py'),
]

FEATURES_STEP = ('features', 'features.py', 'features.json')   # runs before W4c: features reads only prices and float_cohort

W2_WIRE_STEPS = [  # W2-wire: (label, script, output file) after the W4c steps and before notify; order matters (event_guard reads archetypes.json)
    ('archetypes', 'archetypes.py', 'archetypes.json'),
    ('theme_tells', 'theme_tells.py', 'theme_tells.json'),
    ('event guard', 'event_guard.py', 'event_guard.json'),
    # presence reads features.json, in_play.json, the footprint files and cluster_radar.json, so it follows features / theme_tells and the W4c steps
    ('presence', 'presence.py', 'presence.json'),
]

# Upstream step labels whose FAILURE makes a downstream stamp STALE (RB_OPS 8): the output is still written, but its _meta says inputs_stale.
OUTPUT_INPUTS = {
    'flow_panel.json': ['market_state', 'index history feed', 'fiidii cash feed', 'participant OI feed', 'bulk/block deals'],
    'archetypes.json': ['features', 'rs quality'],
    'theme_tells.json': ['stocks in play', 'cluster radar'],
    'event_guard.json': ['stocks in play', 'archetypes'],
    'structure.json': ['rs quality'],
    'presence.json': ['features', 'footprint files', 'rs quality', 'stocks in play', 'cluster radar'],
    'market_state.json': ['index history feed', 'fiidii cash feed', 'india_vix feed', 'results from NSE announcements'],   # PE_STATE reads all four inputs
    'teachers.json': ['market_state', 'structure', 'features', 'archetypes'],    # PE_TEACHERS reads these files; setups.json is current by build_setups
    'decisions.json': ['presence', 'archetypes', 'theme_tells', 'structure', 'stocks in play', 'build_setups', 'teachers'],   # decisions reads teachers.json (optional source)
    'decision_strip.json': ['lane ledger', 'lab provenance', 'presence', 'market_state', 'decisions', 'index history feed',
                            'fiidii cash feed', 'participant OI feed'],   # TONIGHT strip reads these outputs / feeds as of E
}

# Steps that run AFTER build_setups (see top_movers_step): the T-1 candidate archive reads setups.json for the same session.
POST_SETUPS_STEPS = [
    ('top movers audit', 'top_movers_audit.py', 'top_movers_audit.json', ['--sessions', '2']),
]


def run_optional(label, args, env=None, out_file=None, E=None, run_id=None):
    """A non-fatal builder step: run it, record its state, and stamp its output when it is a registered output. Returns True when it ran."""
    try:
        run(label, args, env=env)
    except Exception as e:  # noqa: BLE001
        note_step(label, 'FAILED', e)
        log(f'{label} not rebuilt ({e}); the previous file is kept')
        return False
    note_step(label, 'OK')
    if out_file: stamp_step_output(label, out_file, E, run_id)
    return True


def features_step(E, env, run_id):  # W2-wire, first: no input from W4c, so it runs before the footprint / in-play steps
    label, script, out_file = FEATURES_STEP
    run_optional(label, [PY, os.path.join(H, script), '--session', E.isoformat()], env=env, out_file=out_file, E=E, run_id=run_id)


def member_history_step(E, env, run_id):
    """web/tools/member_history.py --session E: the 20-session per-member d1 / r5 history for the group constellation, from the bhav store.
    Non-fatal: a failure is recorded as a named FAILED step and the previous member_history.json is kept. Stamped as a registered output."""
    run_optional('member history', [PY, os.path.join(H, 'member_history.py'), '--session', E.isoformat()], env=env,
                 out_file='member_history.json', E=E, run_id=run_id)


def w2_wire(E, env, run_id):  # W2-wire
    """archetypes -> theme_tells -> event_guard -> presence, each non-fatal and stamped as soon as it finishes. They load their own panels
    (~60 s each), so the nightly pays about three panel loads here. event_guard and theme_tells read in_play.json, so main() calls this only
    AFTER the W4c steps have rebuilt it. A failed step keeps its previous file, and the steps that read its output are stamped STALE."""
    for label, script, out_file in W2_WIRE_STEPS:
        run_optional(label, [PY, os.path.join(H, script), '--session', E.isoformat()], env=env, out_file=out_file, E=E, run_id=run_id)


def stale_inputs(out_file):
    """The upstream steps that FAILED or went STALE in this run, for one output (empty when all of its inputs are fresh)."""
    failed = failed_steps()
    return [s for s in OUTPUT_INPUTS.get(out_file, []) if s in failed]


def stamp_step_output(label, out_file, E, run_id):  # W2-wire
    """Stamp one non-fatal step's output. An output that stamps.py does not register (OUTPUTS / FILES) is left exactly as the
    builder wrote it (presence.json carries its own _meta): logged, not an error. An output whose inputs failed this run is
    stamped STALE with inputs_stale, never fresh (RB_OPS 8)."""
    if out_file not in stamps.OUTPUTS and out_file not in stamps.FILES:
        log(f'{label}: {out_file} is not a registered stamped output; left as written by the builder')
        return
    stale = stale_inputs(out_file)
    try:
        meta = stamps.stamp_output(DATA, out_file, E, run_id, inputs_stale=stale)
        if stale:
            log(f'{label} stamped {out_file} STALE: inputs failed this run ({", ".join(stale)})')
        else:
            log(f'{label} stamped {out_file} as_of {meta.get("as_of") if meta else "missing"}')
    except Exception as e:  # noqa: BLE001
        log(f'{label} stamp failed ({e}); the output is kept unstamped')


def funnel_graded_step(E, env, run_id):  # DATA_POLY_LAYER 2026-11-08
    """web/tools/funnel_graded.py --session E: graded funnel SHADOW (rank + subscores, never a call), per-row L0-L7 backdrop words, the market
    backdrop in market_state.json, and design/data/funnel_ab/<E>.json. Runs after build_setups, presence and market_state. Non-fatal: a failure is
    recorded as a named FAILED step in freshness.json build.steps and the previous payloads are kept."""
    run_optional('funnel graded shadow', [PY, os.path.join(H, 'funnel_graded.py'), '--session', E.isoformat()], env=env, out_file=None, E=E, run_id=run_id)


def post_setups_steps(E, env, run_id):  # W2-wire
    """top movers audit (--sessions 2): archives today's snipes / archetypes / in_play symbols AND the presence rows (rank, tier),
    scores yesterday's presence list against today's movers, and writes the result into presence.json -> hindcast. Non-fatal.
    It must run after presence (the rows it archives) and after build_setups (archive_current_disk_if_matching reads setups.json
    only when its session matches, so running before build_setups would archive today without snipes)."""
    for label, script, out_file, extra in POST_SETUPS_STEPS:
        run_optional(label, [PY, os.path.join(H, script), '--session', E.isoformat(), *extra], env=env, out_file=out_file, E=E, run_id=run_id)


def surveillance_fetch():
    """tools/fetch_surveillance.py: a failure is recorded (the lists keep their previous file) and never stops the screens."""
    surv = subprocess.run([PY, os.path.join(SAT, 'tools', 'fetch_surveillance.py')], cwd=SAT, env=_child_env())
    log(f'surveillance fetch exit {surv.returncode}' + ('' if surv.returncode == 0 else ' (lists not updated; screens still rebuild)'))
    note_step('surveillance fetch', 'OK' if surv.returncode == 0 else 'FAILED', '' if surv.returncode == 0 else f'exit {surv.returncode}')
    _BUILD['surveillance'] = dict(_BUILD['surveillance'] or {}, fetch='OK' if surv.returncode == 0 else 'FAILED')


def check_surveillance_age(E):
    """Check age of surveillance.json (< 5 days, Fable §2.1, EGE_W2). The result is kept in freshness.json build.surveillance (RB_OPS 6)."""
    try:
        import surveillance_gate as SG
        surv_path = os.path.join(SAT, 'design', 'data', 'surveillance_asm_esm.json')
        surv_doc = stamps._json(surv_path)
        check = SG.check_surveillance_staleness(surv_doc, as_of=E, max_age_days=5)
        _BUILD['surveillance'] = dict(_BUILD['surveillance'] or {}, age='STALE' if check['stale'] else 'OK', reason=check.get('reason'), checked_for=E.isoformat())
        if check['stale']:
            log(f"WARNING: surveillance data is STALE: {check['reason']}")
            note_step('surveillance age', 'STALE', check['reason'])
            return False
        note_step('surveillance age', 'OK')
        return True
    except Exception as e:  # noqa: BLE001
        log(f'surveillance age check failed ({e})')
        _BUILD['surveillance'] = dict(_BUILD['surveillance'] or {}, age='UNKNOWN', reason=str(e), checked_for=E.isoformat())
        note_step('surveillance age', 'FAILED', e)
        return False


PRESENCE_ARCHIVE_DIR = os.path.join(SAT, 'design', 'data', 'presence_archive')

def archive_presence_step(E):
    """Keep each session's presence rows: copy presence.json (stamped for E, not STALE) to design/data/presence_archive/presence_<E>.json.
    It runs right after presence and BEFORE the top movers audit, whose hindcast reads the prior session's archive (the 2026-10-29 gap
    left the 30-Oct hindcast at NO_ARCHIVE). Non-fatal and recorded in build.steps."""
    doc = stamps._json(os.path.join(DATA, 'presence.json'))
    if not isinstance(doc, dict):
        note_step('presence archive', 'FAILED', 'presence.json unreadable'); log('presence archive skipped: presence.json unreadable'); return
    if stamps.file_asof(doc) != E.isoformat():
        note_step('presence archive', 'FAILED', f'presence.json is for {stamps.file_asof(doc)}, not {E}')
        log(f'presence archive skipped: presence.json is not for {E}'); return
    if (doc.get('_meta') or {}).get('status') == 'STALE':
        note_step('presence archive', 'STALE', 'presence inputs failed this run; not archived as clean')
        log('presence archive skipped: presence is STALE this run'); return
    try:
        atomic_io.write_text_atomic(os.path.join(PRESENCE_ARCHIVE_DIR, f'presence_{E.isoformat()}.json'), json.dumps(doc, ensure_ascii=False, separators=(',', ':')))
        note_step('presence archive', 'OK')
        log(f'presence archived for {E} -> design/data/presence_archive')
    except Exception as e:  # noqa: BLE001
        note_step('presence archive', 'FAILED', e); log(f'presence archive failed ({e})')

def structure_step(E, env, run_id):  # EGE_W3
    """Structure + microstructure detectors and the flow scores (web/tools/structure.py -> public/data/structure.json): per stock, the detectors that fired at E with
    their key levels in the stock's own units, all UNTESTED. It runs after the W4c steps (rs_quality.json is current) and before the decision record, which reads it
    for evidence refs. Non-fatal and stamped like the W2-wire outputs: a failed run keeps the previous file and its old _meta (the freshness signal)."""
    run_optional('structure', [PY, os.path.join(H, 'structure.py'), '--session', E.isoformat()], env=env, out_file='structure.json', E=E, run_id=run_id)


def market_state_step(E, env, run_id):  # PE_STATE
    """web/tools/market_state.py --session E -> public/data/market_state.json (+ design/data/market_state history). regime.py is a library
    that market_state imports (no step of its own). Non-fatal. On a fail-closed session the module itself writes an UNKNOWN payload and exits 1,
    so the step is recorded FAILED and that payload is left unstamped (the freshness signal)."""
    run_optional('market_state', [PY, os.path.join(H, 'market_state.py'), '--session', E.isoformat()], env=env,
                 out_file='market_state.json', E=E, run_id=run_id)


def kalman_step(E, env, run_id):  # PE_KALMAN
    """web/tools/kalman.py --session E -> public/data/kalman.json (liquid universe, bars from the bhav store). Non-fatal and stamped.
    archetypes imports the Kalman module in-process, so it does not read this file; kalman.json is an independent output."""
    run_optional('kalman', [PY, os.path.join(H, 'kalman.py'), '--session', E.isoformat()], env=env, out_file='kalman.json', E=E, run_id=run_id)


def flow_panel_step(E, env, run_id):
    """FLOW-P1 observed flow context; optional and bounded, after market_state."""
    run_optional('flow_panel', [PY, os.path.join(SAT, 'tools', 'research', 'flow', 'bounded.py'),
                 '--exec', PY, os.path.join(H, 'flow_panel_payload.py'), '--session', E.isoformat()],
                 env=env, out_file='flow_panel.json', E=E, run_id=run_id)


def teachers_step(E, env, run_id):  # PE_TEACHERS
    """web/tools/teachers/dispatcher.py --session E -> public/data/teachers.json. It reads setups.json, so it must run AFTER build_setups and the
    risk-lock guard (refresh_positions), never before them: a teachers run before build_setups would read yesterday's setups. Non-fatal and stamped.
    decisions reads teachers.json as an optional source, so decisions_step runs after this step."""
    run_optional('teachers', [PY, os.path.join(H, 'teachers', 'dispatcher.py'), '--session', E.isoformat()], env=env,
                 out_file='teachers.json', E=E, run_id=run_id)


def wrapper_archive_step(E, env):
    """Capture immutable research inputs; actual capture time governs later knowledge cutoffs."""
    label = 'wrapper research archive'
    timeout = 120
    deadline = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=timeout)).isoformat()
    args = [PY, os.path.join(SAT, 'tools', 'testlab', 'polykit', 'wrapper_archive_cli.py'),
            '--source-session', E.isoformat(), '--known-by', deadline,
            '--setups', os.path.join(DATA, 'setups.json'), '--archetypes', os.path.join(DATA, 'archetypes.json'),
            '--market-state', os.path.join(DATA, 'market_state.json'),
            '--directory', os.path.join(SAT, 'design', 'data', 'polykit', 'wrapper_archive'),
            '--mode', 'forward_snapshot']
    try:
        p = subprocess.run(args, cwd=SAT, env=_child_env(env), capture_output=True, text=True,
                           encoding='utf-8', errors='replace', timeout=timeout)
        result = json.loads(p.stdout)
        if p.returncode != 0 or result.get('status') not in ('CAPTURED', 'EXISTS_IDENTICAL'):
            raise RuntimeError(f"exit {p.returncode}: {result.get('reason') or result.get('status')}")
        note_step(label, 'OK', f"{result['status']}: {result['path']}")
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, AttributeError, RuntimeError) as exc:
        note_step(label, 'FAILED', exc)
        log(f'{label} failed: {exc}')


def _write_degraded_decisions(E, run_id, err):
    """Mark decisions.json BUILD_DEGRADED after a failed decisions build. The session it holds stays the session it was built for, so the
    old rows are not relabelled as today's (RB_OPS 4); expected_session names the session that was asked for."""
    try:
        dec_path = os.path.join(DATA, 'decisions.json')
        doc = stamps._json(dec_path) or {}
        built_for = doc.get('session')
        doc.update({
            'expected_session': E.isoformat(),
            'run_status': 'BUILD_DEGRADED',
            'notes': [f'BUILD_DEGRADED: decisions build failed ({err}); show "decision record degraded/stale", never "no opportunities".'],
            '_meta': {'as_of': built_for, 'run_id': run_id, 'status': 'BUILD_DEGRADED', 'expected': E.isoformat()}
        })
        atomic_io.write_text_atomic(dec_path, json.dumps(doc, ensure_ascii=False, indent=2))
    except Exception as ex:  # noqa: BLE001
        log(f'failed to write degraded decisions.json: {ex}')

def decisions_step(E, env, run_id):  # EGE_A
    """The decision record (web/tools/decisions.py): design/data/decisions/<session>.jsonl + public/data/decisions.json. Non-fatal and stamped like the
    W2-wire outputs. It merges presence.json, setups.json (build_setups, then the risk-lock guard in refresh_positions), archetypes, in_play, structure and
    theme_tells. A source that is missing or behind makes the file say run_status STALE|BUILD_DEGRADED (never 'no opportunities')."""
    if not run_optional('decisions', [PY, os.path.join(H, 'decisions.py'), '--session', E.isoformat()], env=env, out_file='decisions.json', E=E, run_id=run_id):
        log('decisions not rebuilt; writing BUILD_DEGRADED state')
        _write_degraded_decisions(E, run_id, _BUILD['steps'][-1]['reason'] if _BUILD['steps'] else 'decisions failed')

def lanes_step(E, env, run_id):  # RB_LANES: the frozen lane decisions for E, after the decision record and before the ledger
    """Call web/tools/lanes.py run(session). lanes.py is being finished by another change: when it has no run() yet, the step is recorded STALE
    and the nightly carries on (never a crash)."""
    try:
        import lanes
    except Exception as e:  # noqa: BLE001
        note_step('lanes', 'STALE', f'lanes.py not importable ({type(e).__name__}: {e})')
        log(f'lanes not run: lanes.py not importable ({e}); recorded STALE')
        return
    fn = getattr(lanes, 'run', None)
    if not callable(fn):
        note_step('lanes', 'STALE', 'lanes.run is not defined yet')
        log('lanes not run: lanes.run is not defined yet; recorded STALE')
        return
    # B1: the frozen decisions are for the NEXT session (written before its 09:15 cut-off, tonight), built from the lane rows of decisions.json for E
    # (the session that just closed). Writing for E itself is refused: E has already closed. A REFUSED result is a FAILED step, never OK.
    try:
        import regime as RGM
        import w6_common as W6
        nxt, _exact = W6.next_session(E.isoformat())
        # lanes.run resolves the forward paper ledger ONLY when it is given frames (RB_LANES): the same as-of frames the snipe ledger reads.
        frames = RGM.load_frames(E.isoformat(), sessions=40, refresh=False)
        cands = lanes.lane_candidates_from_decisions(E.isoformat())
        if not cands:
            note_step('lanes', 'FAILED', f'no lane candidates in the decision record for {E}; no frozen file written')
            log(f'lanes not written for {nxt}: decisions.json carries no lane candidates for {E}; a frozen file is never invented empty')
            return
        res = fn(nxt, frames=frames, candidates=cands, source_session=E.isoformat())
    except Exception as e:  # noqa: BLE001
        note_step('lanes', 'FAILED', e)
        log(f'lanes not updated ({e}); the previous lane files are kept')
        return
    status = res.get('status') if isinstance(res, dict) else None
    if status == 'ALREADY_FROZEN':   # a re-run of the same night: the file was written earlier from E and is kept unchanged (write once), not a failure
        frozen_at = res.get('generated_at')
        note_step('lanes', 'OK', f'already frozen at {frozen_at}')
        log(f'lanes already frozen for {nxt} from the decisions of {E} (generated {frozen_at}); kept, not overwritten')
        return
    if status != 'WRITTEN':
        why = (res.get('reason') if isinstance(res, dict) else None) or f'lanes.run returned {status!r}'
        note_step('lanes', 'FAILED', why)
        log(f'lanes not written for {nxt} ({why})')
        return
    note_step('lanes', 'OK')
    log(f'lanes written for {nxt} from the decisions of {E} ({res.get("rows")} rows)')

def freeze_lanes_before_rollback(E, env):
    """UX-P0: a later step's failure must never cost the frozen decisions. If the decision record for E is on disk and the next
    session's frozen file is absent, write it now, before rollback restores web/public/data. Writes design/data/decisions only."""
    try:
        import lanes
        fn = getattr(lanes, 'run', None)
        if not callable(fn):
            return False
        dec_path = os.path.join(DATA, 'decisions.json')
        try:
            with open(dec_path, encoding='utf-8') as fh:
                dec = json.load(fh)
        except (OSError, ValueError):
            dec = {}
        if not isinstance(dec, dict) or dec.get('session') != E.isoformat():
            log(f'lanes freeze not retried: decisions.json is for {dec.get("session") if isinstance(dec, dict) else None}, not {E}')
            return False
        import w6_common as W6
        nxt, _exact = W6.next_session(E.isoformat())
        frozen = os.path.join(lanes.DECISIONS_DIR, f'decisions_{nxt}.json')
        if os.path.exists(frozen):
            try:
                with open(frozen, encoding='utf-8') as fh:
                    already = json.load(fh)
            except (OSError, ValueError):
                already = None
            if isinstance(already, dict) and already.get('source_session') == E.isoformat():
                log(f'lanes freeze already committed for {nxt} from {E}; kept through the rollback')
                return True
            log(f'lanes freeze file for {nxt} exists but is not from {E}; it is kept unchanged and not re-used')
            return False
        cands = lanes.lane_candidates_from_decisions(E.isoformat())
        if not cands:
            log(f'lanes freeze not retried: no lane candidates for {E}')
            return False
        res = fn(nxt, frames=None, candidates=cands, source_session=E.isoformat())
        status = res.get('status') if isinstance(res, dict) else None
        if status in ('WRITTEN', 'ALREADY_FROZEN'):
            note_step('lanes', 'OK', f'committed before rollback ({status})')
            log(f'lanes frozen for {nxt} before the rollback ({status}); design/data/decisions is outside web/public/data')
            return True
        note_step('lanes', 'FAILED', (res or {}).get('reason') if isinstance(res, dict) else status)
        log(f'lanes freeze before rollback refused ({status}): {(res or {}).get("reason") if isinstance(res, dict) else ""}')
    except Exception as e:  # noqa: BLE001  the original failure is the one reported; this is best-effort
        note_step('lanes', 'FAILED', f'pre-rollback freeze failed: {type(e).__name__}: {e}')
        log(f'lanes freeze before rollback failed ({type(e).__name__}: {e}); design/data/decisions was not touched')
    return False


def lane_ledger_step(E, env, run_id):  # RB_LANES: per-lane forward paper, after the frozen decisions are written, before LAB
    """lane_ledger.run(E): append every qualifying frozen decisions row to design/data/lane_ledgers/<LANE>.jsonl, resolve the open
    entries from bars up to E with snipe_ledger.resolve_trade, and write web/public/data/lane_ledgers.json atomically. Non-fatal:
    a failure is a named FAILED step and the previous lane ledgers and summary are kept."""
    try:
        import lane_ledger as LL
        import regime as RGM
        frames = RGM.load_frames(E.isoformat(), sessions=60, refresh=False)
        res = LL.run(E.isoformat(), frames=frames)
        note_step('lane ledger', 'OK', f"{res.get('entries_added', 0)} added, {res.get('resolved', 0)} resolved, "
                                      f"{res.get('unresolvable', 0)} unresolvable, {res.get('open', 0)} open")
        log(f"lane ledger: {res.get('entries_added', 0)} entries added, {res.get('resolved', 0)} resolved, "
            f"{res.get('unresolvable', 0)} unresolvable, {res.get('open', 0)} open")
        stamp_step_output('lane ledger', 'lane_ledgers.json', E, run_id)
    except Exception as e:  # noqa: BLE001
        note_step('lane ledger', 'FAILED', e)
        log(f'lane ledger not updated ({e}); the previous lane ledgers and summary are kept')

def lab_provenance_step(env):  # A1: after decisions and lanes, so LAB's lane maturities come from the same decisions.lane_maturity call; non-fatal
    """tools/build_lab_provenance.py writes web/public/data/lab_provenance.json. A failure is recorded as FAILED and the nightly carries on."""
    run_optional('lab provenance', [PY, os.path.join(SAT, 'tools', 'build_lab_provenance.py')], env=env)

def mood_calendar_step(E, env):  # DATA_BY_MOOD 2026-11-08: after market_state (it reads market_state.json); non-fatal
    """web/tools/mood_calendar.py --session E writes public/data/mood_calendar.json (one mood per session, from the router history plus tonight)."""
    run_optional('mood calendar', [PY, os.path.join(H, 'mood_calendar.py'), '--session', E.isoformat()], env=env)

def evidence_cells_step(E, env):  # DATA_BY_MOOD 2026-11-08: after lane ledger and LAB; before the decision strip reads it; non-fatal
    """study_by_mood.py adds byMood to the SELECTION_VS_RANDOM census; evidence_cells.py regenerates design/data/evidence_cells.json from it and
    the lane ledger. A failure keeps the previous files; the decision strip then reads what exists."""
    run_optional('study by mood', [PY, os.path.join(H, 'study_by_mood.py')], env=env)
    run_optional('evidence cells', [PY, os.path.join(H, 'evidence_cells.py')], env=env)

def edge_book_step(env):
    """Edge book then conviction list (10 Nov 2026). build_edge_book.py routes the 16-year after-cost edge table by tonight's regime
    (reads setups.json); build_conviction.py scores tonight's names (reads edge_book.json, setups.json, features.json and the track record)
    and appends tonight's list to design/data/conviction_ledger.jsonl. Both run after build_setups and features; non-fatal: a failed run
    keeps the previous files, and the DESK prints a plain line when a file is missing."""
    run_optional('edge book', [PY, os.path.join(H, 'build_edge_book.py')], env=env)
    run_optional('conviction list', [PY, os.path.join(H, 'build_conviction.py')], env=env)
    run_optional('stalk list', [PY, os.path.join(H, 'build_stalk.py')], env=env)  # strong names still under their trigger + themes with quiet buying (reads features, setups, leaders, member_history)
    run_optional('conviction score', [PY, os.path.join(H, 'score_conviction_ledger.py')], env=env)  # grades earlier nights once their horizons close

def decision_strip_step(E, env, run_id):
    """web/tools/decision_strip.py --session E writes public/data/decision_strip.json (the TONIGHT read). It runs after the
    lane pieces and LAB provenance, and is non-fatal and stamped like its neighbours: a failed run keeps the previous file."""
    run_optional('decision strip', [PY, os.path.join(H, 'decision_strip.py'), '--session', E.isoformat()], env=env,
                 out_file='decision_strip.json', E=E, run_id=run_id)

def ledger_resolve_step(E):  # W3 phase A: BEFORE build_setups, so the brake and the sizing read tonight's summary (not last night's)
    """Resolve the prior-session ledger outcomes and write snipe_ledger_summary.json for E. This is the summary build_setups (snipes.load_ledger_summary)
    and decisions read. Appending tonight's snipes stays in snipe_ledger_step, which needs setups.json for E and runs after decisions. Non-fatal."""
    try:
        import regime as RGM
        import snipe_ledger as SL
        frames = RGM.load_frames(E.isoformat(), sessions=40, refresh=False)
        res = SL.resolve_pending(frames, SL.LEDGER_PATH)
        summ = SL.summarize(SL.LEDGER_PATH, SL.SUMMARY_PATH, asof=E.isoformat())
        note_step('snipe ledger resolve', 'OK')
        log(f'snipe ledger resolved {res} and summary written for {E} (brake {((summ or {}).get("brake") or {}).get("active")})')
    except Exception as e:  # noqa: BLE001
        note_step('snipe ledger resolve', 'FAILED', e)
        log(f'snipe ledger resolve not run ({e}); build_setups falls back to the previous summary')

def snipe_ledger_step(E, env, run_id):  # W3 phase B: after decisions (RB_OPS 2); appends tonight's snipes and re-summarises; non-fatal
    try:
        run('snipe ledger', [PY, os.path.join(H, 'snipe_ledger.py'), '--session', E.isoformat()], env=env)
        note_step('snipe ledger', 'OK')
    except Exception as e:  # noqa: BLE001
        note_step('snipe ledger', 'FAILED', e)
        log(f'snipe ledger not updated ({e}); setups.json keeps the previous summary')

def bhav_exists(d):
    return os.path.exists(os.path.join(BHAV, f'sec_bhavdata_full_{d:%d%m%Y}.csv'))

def cf_max(kind='daily'):
    import pyarrow.parquet as pq
    p = os.path.join(CF, 'data', 'daily', f'{kind}-{dt.date.today().year}.parquet')
    if not os.path.exists(p): return None
    return str(pq.read_table(p, columns=['date']).column('date').to_pandas().max())[:10]

def clear_dir(d):
    if os.path.isdir(d):
        for f in os.listdir(d): os.remove(os.path.join(d, f))

def _relative_files(root):
    return sorted(os.path.relpath(os.path.join(r, f), root) for r, _, files in os.walk(root) for f in files)

def _snapshot_differences(snap, data, ignore=SNAPSHOT_STATUS_FILES):
    """Relative paths of the files in `snap` whose live counterpart in `data` is missing or not byte-identical.
    Run-status files in `ignore` are skipped: a failed run rewrites them after the rollback, so they cannot prove a stale rollback."""
    diffs = []
    for root, _, files in os.walk(snap):
        for f in files:
            rel = os.path.relpath(os.path.join(root, f), snap)
            if rel in ignore: continue
            live = os.path.join(data, rel)
            if not os.path.isfile(live) or not filecmp.cmp(os.path.join(root, f), live, shallow=False): diffs.append(rel)
    return sorted(diffs)

def _snapshot_locked_paths():
    """Relative paths inside SNAP that cannot be renamed (an open handle, e.g. a dev server watching web/)."""
    locked = []
    for rel in _relative_files(SNAP):
        p, q = os.path.join(SNAP, rel), os.path.join(SNAP, rel + '.locktest')
        try:
            os.rename(p, q); os.rename(q, p)
        except OSError:
            locked.append(rel)
            try:
                if os.path.exists(q) and not os.path.exists(p): os.rename(q, p)
            except OSError:
                pass
    return locked

def _archive_snapshot(archive):
    """Move SNAP to `archive`. A process holding a file open (Vite watches the whole web/ tree, dot-folders included) makes the
    directory rename fail, so fall back to copying every file, verifying each copy, and only then removing SNAP. If SNAP still
    cannot be removed, delete the copy and refuse with the locked paths: SNAP is left complete, never half-moved."""
    parent = os.path.dirname(archive); made_parent = not os.path.isdir(parent)
    os.makedirs(parent, exist_ok=True)

    def drop_archive():
        shutil.rmtree(archive, ignore_errors=True)
        if made_parent:
            try: os.rmdir(parent)
            except OSError: pass

    try:
        os.rename(SNAP, archive); return
    except OSError as e:
        log(f'could not move the snapshot ({type(e).__name__}: {e}); copying it into the archive instead')
    try:
        shutil.copytree(SNAP, archive)
    except OSError as e:
        drop_archive()
        raise RuntimeError(f'could not copy the snapshot to {archive} ({type(e).__name__}: {e}); snapshot kept at {SNAP}') from e
    missing = [rel for rel in _relative_files(SNAP)
               if not os.path.isfile(os.path.join(archive, rel)) or not filecmp.cmp(os.path.join(SNAP, rel), os.path.join(archive, rel), shallow=False)]
    if missing:
        drop_archive()
        raise RuntimeError(f'snapshot archive is incomplete ({len(missing)} file(s) missing or different, e.g. {missing[0]}); snapshot kept at {SNAP}')
    staging = f'{SNAP}.remove-{dt.datetime.now():%Y%m%d-%H%M%S}'
    try:
        os.rename(SNAP, staging)
    except OSError as e:
        drop_archive()
        locked = _snapshot_locked_paths()
        shown = ', '.join(locked[:20]) + (f' ... (+{len(locked) - 20} more)' if len(locked) > 20 else '')
        raise RuntimeError(f'the archived snapshot could not be removed ({type(e).__name__}: {e}); locked path(s): {shown or "(unknown)"}; '
                           f'likely a dev server (e.g. Vite on port 5198) or another process with web/ open; snapshot kept at {SNAP}') from e
    shutil.rmtree(staging, ignore_errors=True)
    if os.path.exists(staging): log(f'archived snapshot removal incomplete; leftover staging dir: {staging}')

def snapshot():
    if os.path.exists(SNAP):
        diffs = _snapshot_differences(SNAP, DATA)
        if diffs:
            shown = ', '.join(diffs[:20]) + (f' ... (+{len(diffs) - 20} more)' if len(diffs) > 20 else '')
            log(f'previous snapshot differs from public/data in {len(diffs)} file(s): {shown}')
            raise RuntimeError(f'previous snapshot exists and differs from public/data ({shown}); preserve or archive it before retry: {SNAP}')
        ignored = sorted(set(_relative_files(SNAP)) & SNAPSHOT_STATUS_FILES)
        ignored_note = f' apart from the ignored run-status file(s): {", ".join(ignored)}' if ignored else ''
        archive = os.path.join(SNAP_ARCHIVE, dt.datetime.now().strftime('%Y%m%d-%H%M%S'))
        n = 1
        while os.path.exists(archive):
            archive = os.path.join(SNAP_ARCHIVE, f"{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}-{n}"); n += 1
        _archive_snapshot(archive)
        log(f'previous snapshot is byte-identical to public/data{ignored_note} (a completed rollback); archived to {archive}')
    shutil.copytree(DATA, SNAP); log(f'snapshot of public/data taken ({sum(len(f) for _, _, f in os.walk(SNAP))} files)')

def restore():
    # Copy the snapshot back file by file, each through a temp file + atomic_io.replace_with_retry. Every failure is collected
    # instead of stopping at the first: the snapshot is removed only when every file was restored. On any failure it is kept,
    # every failed path is logged, and build_state() carries rollback_incomplete for the UI honesty line.
    if not os.path.isdir(SNAP): raise RuntimeError(f'rollback snapshot missing: {SNAP}')
    _BUILD['rollback_incomplete'] = []
    keep = set()
    for root, _, files in os.walk(SNAP):
        for f in files: keep.add(os.path.relpath(os.path.join(root, f), SNAP))
    failed = []
    for rel in sorted(keep):
        src, dst = os.path.join(SNAP, rel), os.path.join(DATA, rel)
        try:
            if os.path.isfile(dst) and filecmp.cmp(src, dst, shallow=False): continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            fd, tmp = tempfile.mkstemp(prefix='.rollback-', suffix='.tmp', dir=os.path.dirname(dst))
            os.close(fd)
            try:
                shutil.copyfile(src, tmp)
                atomic_io.replace_with_retry(tmp, dst)
            finally:
                if os.path.exists(tmp): os.remove(tmp)
            if not filecmp.cmp(src, dst, shallow=False): raise RuntimeError('rollback verification failed')
        except Exception as e:  # noqa: BLE001
            failed.append(rel)
            log(f'ROLLBACK INCOMPLETE: {rel}: {type(e).__name__}: {e}')
    for root, _, files in os.walk(DATA):
        for f in files:
            rel = os.path.relpath(os.path.join(root, f), DATA)
            if rel in keep: continue
            try:
                os.remove(os.path.join(root, f))
            except OSError as e:
                failed.append(rel)
                log(f'ROLLBACK INCOMPLETE: {rel}: could not remove a file absent from the snapshot ({type(e).__name__}: {e})')
    if failed:
        _BUILD['rollback_incomplete'] = sorted(set(failed))
        raise RuntimeError(f'rollback incomplete: {len(_BUILD["rollback_incomplete"])} file(s) not restored: {", ".join(_BUILD["rollback_incomplete"])}; snapshot kept at {SNAP}')
    shutil.rmtree(SNAP, ignore_errors=True)
    log('ROLLED BACK public/data to the snapshot; snapshot removed' if not os.path.exists(SNAP) else 'ROLLED BACK public/data to the snapshot; snapshot could not be removed')

def refresh_dhan_token():  # W6-token: no prompts, secrets or exception values in logs; never blocks the refresh.
    # Root cause of the copilot AttributeError: this used to insert SatMaps/tools at sys.path[0] and never removed it. That directory holds a stale
    # positions.py, which then shadowed web/tools/positions.py for every later import (copilot.run -> P.load_positions_with_status). The directory is
    # searched last and only for this import, and it is removed again, so web/tools always wins.
    tools = os.path.join(SAT, 'tools')
    added = tools not in sys.path
    if added: sys.path.append(tools)
    try:
        import dhan_token
        result = dhan_token.ensure()
        stamps.write_dhan_token(DATA, result)
    except Exception:  # noqa: BLE001
        try:
            stamps.write_dhan_token(DATA, {'status': 'ERROR'})
        except Exception:  # noqa: BLE001
            pass
        log('Dhan token check failed; refresh continues.')
    finally:
        if added and tools in sys.path: sys.path.remove(tools)


def apply_risk_lock(E):  # W6: snipes.scan has no lock parameter; guard its persisted output before the ledger reads it.
    import risk_limits
    import snipes
    session = E.isoformat()
    for_session, _note = snipes.session_after(session, 1)
    locked = risk_limits.is_locked(for_session=for_session)
    state = risk_limits.lock_status()
    lock = dict(locked=locked, reason=risk_limits.lock_reason(for_session=for_session) if locked else None,
                until=state.get('reset_at') if locked else None)
    path = os.path.join(DATA, 'setups.json')
    with open(path, encoding='utf-8') as fh:
        doc = json.load(fh)
    doc['riskLock'] = lock
    def guard(value):
        if isinstance(value, dict):
            if locked:
                if value.get('status') == 'ACT':
                    value['status'] = 'STALK'
                if 'plan' in value and isinstance(value['plan'], dict):
                    pl = value['plan']
                    if 'size' in pl and isinstance(pl['size'], dict):
                        pl['size']['shares'] = 0
                        pl['size']['qty'] = 0
                        pl['size']['riskRupees'] = 0
                        pl['size']['notional'] = 0
                        pl['size']['binding'] = 'veto'
                        pl['size']['sizeVetoReason'] = 'risk limit lock'
                if 'sizeVetoReason' in value or 's' in value:
                    value['sizeVetoReason'] = 'risk limit lock'
                notes = value.setdefault('notes', [])
                if 'risk limit lock' not in notes: notes.append('risk limit lock')
            for child in value.values(): guard(child)
        elif isinstance(value, list):
            for child in value: guard(child)
    guard(doc)
    # Replace in the same directory so the UI and ledger cannot see a partial guard write.
    import tempfile
    fd, temp = tempfile.mkstemp(prefix='.setups-risk-', suffix='.tmp', dir=DATA)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as fh:
            json.dump(doc, fh, ensure_ascii=False, separators=(',', ':'))
        atomic_io.replace_with_retry(temp, path)
    finally:
        if os.path.exists(temp): os.unlink(temp)
    return lock


HOLDINGS_CALM = 'no holdings on file (calm: not degraded)'

def positions_verdict(holdings_present, manual_status=None, n=0, copilot_failed=False):
    """(step status, reason) for the positions step. No holdings file is a calm state, never degradation. A holdings file that is present
    must parse and build: an unreadable file, a file without a positions list, or a copilot failure while the file exists is FAILED."""
    if not holdings_present:
        return 'OK', HOLDINGS_CALM
    if copilot_failed:
        return 'FAILED', 'positions.json present; position copilot failed (details withheld: may contain credentials)'
    if manual_status == 'ERROR':
        return 'FAILED', 'positions.json present but does not parse or has no positions list'
    if manual_status == 'OK':
        return 'OK', f'positions.json read: {n} open position(s)' if n else 'positions.json read: no open positions on file'
    return 'FAILED', f'positions.json present but its load status is {manual_status!r}'

def refresh_positions(E, allow_broker=True):  # W6: copilot and governor are non-fatal.
    import w6_common as C
    holdings_present = os.path.exists(C.POSITIONS_JSON)  # the same default path copilot.run reads
    if allow_broker:
        source = ((stamps.read_freshness(DATA) or {}).get('sources') or {}).get('dhanToken') or {}
        status = source.get('token_status')
        dhan = 'auto' if status == 'VALID' else 'off'
        reason = None if dhan == 'auto' else f'Dhan disabled: token status {status if status in ("EXPIRED", "NOT_CONFIGURED", "ERROR", "RENEWED", "LOGGED_IN") else "UNKNOWN"}.'
    else:
        dhan, reason = 'off', 'Dhan disabled: market-data-only run; manual positions only.'
    try:
        import copilot
        doc = copilot.run(asof=E.isoformat(), dhan=dhan, data_dir=DATA,
                          out_path=os.path.join(DATA, 'positions_copilot.json'), alerts_path=os.path.join(DATA, 'position_alerts.json'))
        stamps.write_positions(DATA, doc, dhan=dhan, reason=reason)
        manual = ((doc.get('sources') or {}).get('manual') or {}).get('status')
        step, why = positions_verdict(holdings_present, manual_status=manual, n=len(doc.get('positions') or []))
        note_step('positions', step, why)
    except Exception as e:  # noqa: BLE001  adapter exceptions can contain credentials; never stringify them, the type name is enough.
        log(f'Position copilot failed ({type(e).__name__}); refresh continues.')
        step, why = positions_verdict(holdings_present, copilot_failed=True)
        note_step('positions', step, why)
        try:
            stamps.write_positions(DATA, {'status': 'ERROR'}, dhan=dhan, reason=reason)
        except Exception:  # noqa: BLE001
            pass
    try:
        return apply_risk_lock(E)
    except Exception:  # noqa: BLE001
        log('Position risk guard unavailable; refresh continues.')
        note_step('risk-lock guard', 'FAILED', 'setups.json risk-lock guard unavailable')
        return None

ALERTS_HELD = 'alerts held: run rolled back'

def send_alerts(E, env):
    """W6 position / cluster notify. Called only from the committed path of main(); non-fatal (a notify failure never un-commits the run).
    notify reads archetypes / theme_tells / in_play, so it still follows the W4c and W2-wire steps."""
    try:
        run('cluster radar notify', [PY, os.path.join(H, 'notify.py'), '--session', E.isoformat()], env=env)
        note_step('cluster radar notify', 'OK')
    except Exception as e:  # noqa: BLE001
        note_step('cluster radar notify', 'FAILED', e)
        log(f'position / cluster notify failed ({e}); outputs are kept')

def companion_step(E, import_journal=True):  # PE_COMPANION: after the commit (non-fatal)
    """Journal import -> companion bundle. Each is a named step: a failure is recorded FAILED and never stops the nightly."""
    import companion as CP  # web/tools, the nightly's sys.path[0]
    if import_journal:
        try:
            j = CP.import_journal(E.isoformat())
            note_step('companion journal import', 'OK', f'{j.get("status")}: {j.get("applied")} applied, {j.get("rejected")} rejected')
        except Exception as e:  # noqa: BLE001
            note_step('companion journal import', 'FAILED', e)
            log(f'companion journal import failed ({e}); positions.json and trades.jsonl are kept as they were')
    else:
        note_step('companion journal import', 'BLOCKED', 'market-data-only: journal import skipped')
    try:
        b = CP.write_bundle(E.isoformat())
        note_step('companion bundle', 'OK', f'{b.get("bytes")} bytes, {b.get("plans")} plans')
    except Exception as e:  # noqa: BLE001
        note_step('companion bundle', 'FAILED', e)
        log(f'companion bundle not written ({e}); the previous companion_latest.json is kept')

def main():
    atomic_io.configure_utf8_stdio()   # RB_OPS 3: never crash on a non-cp1252 character, whatever the console encoding
    ap = argparse.ArgumentParser(); ap.add_argument('--asof'); ap.add_argument('--wait-until', default=None); ap.add_argument('--force', action='store_true')
    ap.add_argument('--no-snapshot', action='store_true')
    ap.add_argument('--market-data-only', action='store_true', help='skip broker access, notifications and companion journal import')
    a = ap.parse_args()
    reset_build()
    now = dt.datetime.now()
    E = dt.date.fromisoformat(a.asof) if a.asof else stamps.expected_day(now)
    if not a.asof and stamps.is_trading_day(now.date()) is False and now.hour >= 18 and E < now.date():
        log(f'{now.date()} is not a trading day; expected day stays {E}')
    run_id = f'{E:%Y%m%d}-{now:%H%M%S}-{uuid.uuid4().hex[:6]}'
    log(f'=== refresh run {run_id}: expected trading day {E}')
    if a.market_data_only:
        note_step('Dhan token check', 'BLOCKED', 'market-data-only: broker access skipped')
        log('market-data-only: broker access, notifications and journal import disabled')
    else:
        refresh_dhan_token()  # W6-token: also runs when the market data is already fresh.
    fr = stamps.read_freshness(DATA)
    if fr and fr.get('expected') == E.isoformat() and fr.get('status') == 'OK' and not a.force:
        log('already fresh for this trading day; nothing to do'); return 0

    # 1 bhavcopy for every trading day after the store's last day up to E (waits/retries until --wait-until)
    have = cf_max() or '2000-01-01'; d = dt.date.fromisoformat(have) + dt.timedelta(days=1); missing = []
    while d <= E:
        if stamps.is_trading_day(d) and not bhav_exists(d): missing.append(d)
        d += dt.timedelta(days=1)
    deadline = None
    if a.wait_until:
        hh, mm = map(int, a.wait_until.split(':')); deadline = now.replace(hour=hh, minute=mm, second=0)
    while missing:
        for d in list(missing):
            subprocess.run([PY, os.path.join(SAT, 'tools', 'fetch_bhavcopy.py'), '--date', d.isoformat()], cwd=SAT, env=_child_env())
            if bhav_exists(d): log(f'bhavcopy {d} fetched'); missing.remove(d)
        if not missing: break
        if not deadline or dt.datetime.now() >= deadline:
            log(f'bhavcopy not published yet for {", ".join(map(str, missing))}; stopping without changes')
            stamps.write_failure(DATA, E, run_id, f'bhavcopy not published for {missing[0]}', build=build_state()); return 3
        log('waiting 15 min for NSE to publish'); time.sleep(900)

    # Strict dependency order (RB_OPS 2). The F&O symbol list is refreshed once, by the W4a feed list below (no duplicate run).
    # 1. Surveillance lists (ASM/ESM/GSM) + age check (< 5 days, Fable §2.1)
    surveillance_fetch()
    check_surveillance_age(E)

    w4a_feeds()  # W4a: data feeds (incl. fno_symbols, price bands, corp actions), non-fatal, before the builders

    if not a.no_snapshot:
        try:
            snapshot()
        except Exception as snapshot_error:  # noqa: BLE001
            log(f'SNAPSHOT FAILED: {snapshot_error}')
            try:
                stamps.write_failure(DATA, E, run_id, f'snapshot failed: {snapshot_error}', build=build_state())
            except Exception as stamp_error:  # noqa: BLE001
                log(f'failure status could not be written: {stamp_error}')
            return 1
    env = {'SATMAPS_ASOF': E.isoformat(), 'SATMAPS_RUN_ID': run_id}
    try:
        # 2 chartforge store (the full rebuild is ~15 min; skip when it already holds E)
        if cf_max('daily') != E.isoformat() or cf_max('index') is None or cf_max('index') < E.isoformat():
            run('chartforge price+index store', [PY, 'tools/build_bhavcopy_db.py', '--quiet'], cwd=CF)
        for k in ('daily', 'index'):
            if (cf_max(k) or '') < E.isoformat(): raise RuntimeError(f'chartforge {k} store ends {cf_max(k)}, expected {E}')
        # 3..5
        clear_dir(os.path.join(DATA, 'candles'))
        run('today base (legacy build + export)', [PY, os.path.join(H, 'build_today.py'), 'base', '--asof', E.isoformat()], env=env)
        for b in ('build_edge', 'build_leaders', 'build_monitor', 'build_ipo', 'build_ep'):
            sd = {'build_edge': 'edge_series', 'build_leaders': 'leaders_series', 'build_ipo': 'ipo_series', 'build_ep': 'ep_series'}.get(b)
            if sd: clear_dir(os.path.join(DATA, sd))  # no leftover files from symbols that left the universe
            run(b, [PY, os.path.join(H, b + '.py')], env=env)
            stamps.require_session(DATA, b, E)

        # W4b: cluster radar before W4c and setups, because in_play.json and snipes read it.
        try:
            run('cluster radar', [PY, os.path.join(H, 'cluster_radar.py'), '--upto', E.isoformat()], env=env)
            note_step('cluster radar', 'OK')
        except Exception as e:  # noqa: BLE001
            note_step('cluster radar', 'FAILED', e)
            log(f'cluster radar not updated ({e}); cluster_radar.json / alerts.json keep the previous run')

        # features (no W4c input) -> W4c: edge stats, footprint files, RS quality, and in-play list before theme_tells and snipes.
        features_step(E, env, run_id)
        member_history_step(E, env, run_id)  # bhav store + today rows only: after the bhav steps, before presence / decisions; non-fatal
        for label, script in W4C_STEPS:  # W4c
            try:
                run(label, [PY, os.path.join(H, script), '--upto', E.isoformat()], env=env)
                note_step(label, 'OK')
            except Exception as e:  # noqa: BLE001
                note_step(label, 'FAILED', e)
                log(f'{label} not updated ({e}); the previous file is kept')

        # PE block: structure (after W4c: needs rs_quality) -> market_state -> kalman -> archetypes/theme_tells/event_guard/presence
        structure_step(E, env, run_id)     # EGE_W3 / PE_FOOTPRINT: detectors + flow scores; non-fatal; reads features + W4c, not presence
        market_state_step(E, env, run_id)  # PE_STATE: regime router, breadth, VIX, calendar; non-fatal
        mood_calendar_step(E, env)         # DATA_BY_MOOD: one mood per session (after market_state); non-fatal
        flow_panel_step(E, env, run_id)    # FLOW-P1: observed context only; non-fatal
        kalman_step(E, env, run_id)        # PE_KALMAN: liquid-universe level/velocity; non-fatal; before archetypes
        w2_wire(E, env, run_id)            # archetypes -> theme_tells -> event_guard -> presence: after in_play (W4c)
        archive_presence_step(E)         # keep E's presence rows BEFORE the top movers audit hindcasts from the prior session's archive

        # ledger phase A + readings + build_setups (snipes reads fresh radar, rs_quality, theme_tells and event_guard)
        ledger_resolve_step(E)           # W3 phase A: resolve + summary for E BEFORE build_setups sizes the cards and the brake
        run('readings', [PY, os.path.join(H, 'readings.py'), '--upto', E.isoformat()], env=env)
        stamps.require_session(DATA, 'readings', E)
        run('build_setups', [PY, os.path.join(H, 'build_setups.py')], env=env)
        stamps.require_session(DATA, 'build_setups', E)
        post_setups_steps(E, env, run_id)   # top movers audit (needs presence.json and setups.json for E; non-fatal)
        funnel_graded_step(E, env, run_id)  # DATA_POLY_LAYER: graded shadow + backdrop; after build_setups, presence, market_state; non-fatal

        refresh_positions(E, allow_broker=not a.market_data_only)  # manual positions and risk guard remain active

        teachers_step(E, env, run_id)    # PE_TEACHERS: after build_setups + the risk-lock guard (it reads setups.json); before decisions
        wrapper_archive_step(E, env)    # research-only, after current artifacts; never a frozen decision
        decisions_step(E, env, run_id)   # EGE_A: after teachers, presence, build_setups, the risk-lock guard; non-fatal
        lanes_step(E, env, run_id)       # RB_LANES: after decisions; STALE (not a crash) while lanes.run does not exist
        lane_ledger_step(E, env, run_id) # RB_LANES forward paper: after lanes, before LAB; non-fatal (FAILED is recorded)
        lab_provenance_step(env)         # A1: after decisions and lanes; non-fatal (FAILED is recorded, the nightly continues)
        evidence_cells_step(E, env)      # DATA_BY_MOOD: byMood census + generated evidence cells; before the decision strip reads them
        decision_strip_step(E, env, run_id)  # TONIGHT read: after lanes, lane ledger and LAB provenance; non-fatal, stamped
        edge_book_step(env)  # DESK edge book + conviction list: after build_setups, features and the track record; non-fatal
        snipe_ledger_step(E, env, run_id)  # W3: AFTER decisions (RB_OPS 2); non-fatal; refreshes setups.json ledgerSummary for the next run

        # W6 notify no longer runs here (wave 2d): alerts go out only after `today final` succeeded and the run is committed, see send_alerts() below.
        # F2 (W2): the group aggregates (win[k].tw / lead / upPct, relTw, rankTrajectory) are written by group_weights.enrich(),
        # which build_today.py `base` (step 3, above) already calls right after the export; the `final` step below only re-checks the contract.
        # No separate group_weights step here: running it twice is idempotent but wasteful (it reads 250+ candle files).
        run('today final', [PY, os.path.join(H, 'build_today.py'), 'final', '--asof', E.isoformat()], env=env)
        run('map / rts refresh', [PY, os.path.join(H, 'build_rts.py'), '--asof', E.isoformat()], env=env)
        # 6
        stamps.stamp_all(DATA, E, run_id); stamps.write_freshness(DATA, E, run_id, build=build_state())
        run('check_stamps', [PY, os.path.join(H, 'check_stamps.py')])
    except Exception as e:  # noqa: BLE001
        log(f'FAILED: {e}')
        failure = str(e)
        freeze_lanes_before_rollback(E, env)   # UX-P0: the frozen decisions are committed outside web/public/data before any rollback
        if not a.no_snapshot:
            try:
                restore()
            except Exception as rollback_error:  # noqa: BLE001
                failure += f'; rollback failed: {rollback_error}; snapshot retained at {SNAP}'
                note_step('rollback', 'FAILED', rollback_error)
                log(f'ROLLBACK FAILED: {rollback_error}; snapshot retained at {SNAP}')
        log(ALERTS_HELD)
        try:
            stamps.write_failure(DATA, E, run_id, failure, build=build_state())
        except Exception as stamp_error:  # noqa: BLE001
            log(f'failure status could not be written: {stamp_error}')
        return 1
    if os.path.exists(SNAP): shutil.rmtree(SNAP, ignore_errors=True)   # the run is committed here: nothing can roll it back any more
    if a.market_data_only:
        note_step('cluster radar notify', 'BLOCKED', 'market-data-only: outbound notifications skipped')
    else:
        send_alerts(E, env)   # only after commit
    tr = os.path.join(SAT, 'tools', 'build_track_record.py')
    out_v1 = os.path.join(SAT, 'design', 'data', 'track_record.json')
    out_gz = os.path.join(SAT, 'design', 'data', 'track_record_gz.json')
    try:
        run('track record', [PY, tr, '--out', out_v1])
        run('track record pack', [PY, tr, '--pack', out_gz])
        note_step('track record', 'OK')
    except Exception as e:  # noqa: BLE001
        note_step('track record', 'FAILED', e)
        log(f'track record not rebuilt ({e}); price screens were already stamped and are kept')
    # W2/F3: advisor_analysis.py --prepare builds the session-bound request + a pending advisor_analysis.json (no model call, no credits).
    # The legacy advisor_pi.py (12 Pi batches, writes advisor.json notes) is no longer part of the refresh; the dev server still exposes it on demand.
    # Non-fatal: exit 2 = request stale vs the stamped sources. Either way the stamped screens are kept.
    try:
        run('advisor analysis request', [PY, os.path.join(H, 'advisor_analysis.py'), '--prepare']); note_step('advisor analysis request', 'OK')
    except Exception as e:  # noqa: BLE001
        note_step('advisor analysis request', 'FAILED', e)
        log(f'advisor analysis request not written ({e}); screens are kept')
    companion_step(E, import_journal=not a.market_data_only)
    stamps.write_build_state(DATA, build_state())   # the post-commit steps' failures reach freshness.json too
    state = build_state()
    log(f'=== done {run_id}: every screen at {E}; build {state["status"]}' + (f' (degraded: {", ".join(s["step"] for s in state["degraded"])})' if state['degraded'] else '')
        + (f' ({state["writeNotes"][0]["note"]}, not degraded)' if state['writeNotes'] else ''))
    return 0

if __name__ == '__main__':
    sys.exit(main())
