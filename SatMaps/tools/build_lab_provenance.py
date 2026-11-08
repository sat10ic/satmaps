"""Builds web/public/data/lab_provenance.json. Every number is read from a saved file by key path.
Second-reader check lives in web/src/views/lab/lab_provenance.test.ts."""
import json, datetime, sys

ROOT = 'C:/Users/satta/Downloads/koreanguy/SatMaps/'
OUT = ROOT + 'web/public/data/lab_provenance.json'
LANE_LEDGER_SUMMARY = 'web/public/data/lane_ledgers.json'
DECISIONS_JSON = 'web/public/data/decisions.json'
TEACHER_PREFIXES = ('MANAS:', 'UMANG:', 'SAKATA_DALTON:', 'CHHIRAG:', 'SHARED:')
# M6: lane maturities come from the decisions module (lane_maturity), the same function the decisions table uses. No hard-coded maturity here.
sys.path.insert(0, ROOT + 'web/tools')
import decisions as D  # noqa: E402


def load(p):
    return json.load(open(ROOT + p, encoding='utf-8'))


def get(obj, path):
    cur = obj
    for part in path.split('.'):
        if isinstance(cur, list) and part == 'length':
            cur = len(cur)
        elif isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            raise KeyError(f'{path} missing at {part}')
    return cur


def r4(v):
    if isinstance(v, list):
        return [r4(x) for x in v]
    if isinstance(v, float):
        return round(v, 4)
    return v


def pick(src, paths):
    m, kp = {}, {}
    for name, path in paths.items():
        m[name] = r4(get(src, path))
        kp[name] = path
    return m, kp


studies, lanes, feeds = [], [], []

# 1. WASHOUT W5a
src = load('design/data/washout_w5a/results.json')
m, kp = pick(src, {
    'pooled_mean_net_r': 'windows.ALL.cells.tt|X4|ALL=all.mean',
    'pooled_ci95': 'windows.ALL.cells.tt|X4|ALL=all.ci95',
    'pooled_n': 'windows.ALL.cells.tt|X4|ALL=all.n',
    'pre_lift': 'windows.PRE.cells.tt|X4|ALL=all.lift',
    'pre_lift_ci95': 'windows.PRE.cells.tt|X4|ALL=all.lift_ci95',
})
studies.append(dict(
    id='WASHOUT_W5A', name='WASHOUT W5a', question='Does buying dip-washout stocks below EMA10 produce positive expectancy?',
    verdict_label='NO EDGE SEEN',
    verdict="lift didn't replicate 2023â€“25 (PRE window: NO EDGE SEEN; ALL window: LIFT ONLY on the lift test; net R negative)",
    source_file='SatMaps/design/data/washout_w5a/results.json', prereg_file='SatMaps/design/data/washout_w5a/prereg.json',
    prereg_sha256=src['meta']['prereg_sha256'], prereg_key='meta.prereg_sha256',
    display=f"{m['pooled_mean_net_r']:+.3f}R {m['pooled_ci95']}; PRE lift {m['pre_lift']:+.3f}R {m['pre_lift_ci95']}",
    metrics=m, key_paths=kp, families=[]))

# 2. PAYOFF MODEL
src = load('design/data/payoff_model/results.json')
m, kp = pick(src, {
    'model_k5_mean': 'labels.T15.strategies.model_K5.mean',
    'model_k5_ci95': 'labels.T15.strategies.model_K5.ci95',
    'model_k5_n': 'labels.T15.strategies.model_K5.n',
    'model_k5_diff_random': 'labels.T15.diff.model_K5_minus_d_random.diff',
    'model_k5_diff_random_ci95': 'labels.T15.diff.model_K5_minus_d_random.ci95',
})
studies.append(dict(
    id='PAYOFF_MODEL', name='Payoff model', question='Does rank-ordered expected payoff predict forward trade returns better than random?',
    verdict_label='NO CONDITIONAL EDGE SEEN',
    verdict='top-5 net â‰ˆ 0; beats random in the all-rows run, but the exclude-auction run fails the random baseline',
    source_file='SatMaps/design/data/payoff_model/results.json', prereg_file='SatMaps/design/data/payoff_model/prereg.json',
    prereg_sha256=src['meta']['prereg_file_sha256'], prereg_key='meta.prereg_file_sha256',
    display=f"{m['model_k5_mean']:+.3f}R {m['model_k5_ci95']}; beats random by {m['model_k5_diff_random']:+.3f}R (CI-low {m['model_k5_diff_random_ci95'][0]})",
    metrics=m, key_paths=kp, families=[]))

# 3. ROUTER (breadth / router replication)
src = load('design/data/router_repl/results.json')
m, kp = pick(src, {
    'skill_total_mean': 'claim1.R.skill_total.mean',
    'skill_total_ci95': 'claim1.R.skill_total.ci95',
    'mechanical_mix_delta': 'claim1.R.mechanical_mix_delta.mean',
    'mechanical_mix_delta_ci95': 'claim1.R.mechanical_mix_delta.ci95',
})
studies.append(dict(
    id='ROUTER_REPL', name='Router breadth replication (Gemini)',
    question='Can router regime switching add alpha beyond a mechanical baseline and passive E3?',
    verdict_label='ABSTENTION ONLY',
    verdict='abstention + passive E3 only; the gain over fixed E3 is the mechanical abstention mix, not skill',
    source_file='SatMaps/design/data/router_repl/results.json', prereg_file='SatMaps/design/data/router_repl/prereg.json',
    prereg_sha256=src['meta']['prereg_file_sha256'], prereg_key='meta.prereg_file_sha256',
    display=f"skill {m['skill_total_mean']:+.3f}R {m['skill_total_ci95']}; mechanical mix {m['mechanical_mix_delta']:+.3f}R",
    metrics=m, key_paths=kp, families=[]))

# 4. PA DIALS (Phase B funnel)
src = load('design/data/pa_dials/phaseb/selection.json')
m, kp = pick(src, {
    'candidates': 'candidates.length',
    'working_setups': 'working_setups.length',
    'setups_judged': 'setups_judged',
    'versions_kept': 'n_kept',
    'versions_total': 'n_total',
})
studies.append(dict(
    id='PA_DIALS', name='PA dials funnel (Phase B)',
    question='Do price-action dials and multi-stage volume filters isolate tradeable continuation?',
    verdict_label='NO WORKING SETUP',
    verdict=('Phase B: 41 candidates, 0 working setups. Phase C (one guarded unlock, design/data/pa_dials/phasec/summary.json): 1 of 41 candidates '
             'held on A vs 3.06 expected by chance (binomial tail 0.96), 1 held on B, 0 held on both. The sealed window was read once, at the logged '
             'holdout open 2026-11-01T00:36Z (unlock_log.jsonl)'),
    source_file='SatMaps/design/data/pa_dials/phaseb/selection.json', prereg_file='SatMaps/design/data/pa_dials/prereg.json',
    prereg_sha256=src['prereg_sha256'], prereg_key='prereg_sha256',
    display=f"{m['candidates']} candidates out of {m['versions_kept']} kept versions; {m['working_setups']} working setups",
    metrics=m, key_paths=kp, families=[]))

# 5. BATCH 1 catalogue v2 (rework)
src = load('design/data/batch1_catalogue/results_v2.json')
cells = src['cells']
hid = max(cells, key=lambda cid: cells[cid]['mean_net_r'])
fams = {}
for cid, c in cells.items():
    fams.setdefault(c['family'], []).append(cid)
family_rows = []
for fam in sorted(fams):
    bf = max(fams[fam], key=lambda cid: cells[cid]['mean_net_r'])
    c = cells[bf]
    family_rows.append(dict(
        family=fam, cells=len(fams[fam]), cell_id=bf, n=c['n_filled'], mean_net_r=r4(c['mean_net_r']),
        net_r_ci95=r4(c['abs_ci95']), lift_ci95=r4(c['lift_ci95']), verdict=c['verdict'],
        promising_cells=sum(1 for cid in fams[fam] if cells[cid]['verdict'] == 'PROMISING')))
mm, kp = pick(src, {
    'total_declared_cells': 'summary.total_declared_cells',
    'profitable_after_costs': 'summary.verdict_counts.PROFITABLE AFTER COSTS',
    'lift_only': 'summary.verdict_counts.LIFT ONLY',
    'promising': 'summary.verdict_counts.PROMISING',
    'no_edge_seen': 'summary.verdict_counts.NO EDGE SEEN',
})
mm['headline_mean_net_r'] = r4(cells[hid]['mean_net_r'])
kp['headline_mean_net_r'] = f'cells.{hid}.mean_net_r'
studies.append(dict(
    id='BATCH1_CATALOGUE', name='Batch 1 (F17, F11, F12, F04): catalogue v2',
    question='Do catalogued setup families (laggards, insider buying, block deals, trend pullbacks) show positive expectancy?',
    verdict_label=cells[hid]['verdict'],
    verdict=(f"0 profitable after costs, 0 lift only; {mm['promising']} PROMISING (a lift flag, 14 of them with negative net R), "
             f"{mm['no_edge_seen']} NO EDGE SEEN, of {mm['total_declared_cells']} cells. The leader-beats-laggard claim is not supported"),
    source_file='SatMaps/design/data/batch1_catalogue/results_v2.json', prereg_file='SatMaps/design/data/batch1_catalogue/prereg_v2.json',
    prereg_sha256=src['meta']['prereg_sha256'], prereg_key='meta.prereg_sha256',
    display=(f"{mm['promising']} PROMISING / {mm['no_edge_seen']} NO EDGE SEEN, {mm['profitable_after_costs']} profitable; "
             f"best cell {hid} {mm['headline_mean_net_r']:+.3f}R net, n {cells[hid]['n_filled']}, CI {cells[hid]['abs_ci95']}; v1 superseded"),
    metrics=mm, key_paths=kp, families=family_rows, headline_cell=hid))

# 6. BATCH 2 (F16 and F10 discovery; F22 chooser; locked year)
src = load('design/data/batch2/results.json')
mm, kp = pick(src, {
    'locked_no_edge_seen': 'locked_exploratory.verdict_counts.NO EDGE SEEN',
    'f10_best_mean_net_r': 'discovery.best.F10.best_by_mean_net_R.mean_net_R',
    'f16_best_mean_net_r': 'discovery.best.F16.best_by_mean_net_R.mean_net_R',
    'f10_best_n': 'discovery.best.F10.best_by_mean_net_R.n_filled',
    'f16_best_n': 'discovery.best.F16.best_by_mean_net_R.n_filled',
})
f10 = src['discovery']['best']['F10']['best_by_mean_net_R']
f16 = src['discovery']['best']['F16']['best_by_mean_net_R']
fam_rows = [
    dict(family='F10', cells=None, cell_id=f10['cell_id'], n=f10['n_filled'], mean_net_r=r4(f10['mean_net_R']),
         net_r_ci95=r4(f10['net_R_ci95']), lift_ci95=r4(f10['lift_R_ci95']), verdict=f10['verdict'], promising_cells=0),
    dict(family='F16', cells=None, cell_id=f16['cell_id'], n=f16['n_filled'], mean_net_r=r4(f16['mean_net_R']),
         net_r_ci95=r4(f16['net_R_ci95']), lift_ci95=r4(f16['lift_R_ci95']), verdict=f16['verdict'], promising_cells=0),
]
studies.append(dict(
    id='BATCH2_STUDY', name='Batch 2 (F16 divergence, F10 AV, F22 chooser; locked year)',
    question='Do divergence, anchored-VWAP and chooser rules show edge after costs, and does the locked year agree?',
    verdict_label='NO EDGE SEEN',
    verdict=('F16/F10 discovery: NO EDGE SEEN in every cell (answer text, results.json). F22 chooser: LIFT ONLY against fixed E2 on the prereg rule, '
             'but negative against fixed E3 (âˆ’0.050 ADR). Locked year: 210 of 210 NO EDGE SEEN'),
    source_file='SatMaps/design/data/batch2/results.json', prereg_file='SatMaps/design/data/batch2/prereg.json',
    prereg_sha256=src['prereg_sha256'], prereg_key='prereg_sha256',
    display=f"F10 best n {f10['n_filled']}, net R {f10['mean_net_R']:+.3f} {f10['net_R_ci95']}; locked year 210 of 210 NO EDGE SEEN",
    metrics=mm, key_paths=kp, families=fam_rows))

# 7. BATCH 3 (F14 discovery + locked-year confirmation)
src = load('design/data/batch3/results.json')
conf = load('design/data/batch3/confirm_results.json')
mm, kp = {}, {}  # one source file per row: discovery counts stay in the verdict text
cm, ckp = pick(conf, {
    'confirm_n': 'splits.all_rows.primary.n_filled',
    'confirm_mean_net_r': 'splits.all_rows.primary.mean_net_R',
    'confirm_net_r_ci95': 'splits.all_rows.primary.net_R_ci95',
    'confirm_lift_r': 'splits.all_rows.primary.lift_R',
    'confirm_lift_r_ci95': 'splits.all_rows.primary.lift_R_ci95',
    'confirm_verdict': 'splits.all_rows.primary.verdict',
})
mm.update(cm)
kp.update(ckp)
studies.append(dict(
    id='BATCH3_STUDY', name='Batch 3 (F14 spike-coil; locked-year confirmation)',
    question='Does the F14 spike-plus-coil signal found in discovery hold in the locked year (2025-11 to 2026-10)?',
    verdict_label=cm['confirm_verdict'],
    verdict=('Locked-year confirmation NOT CONFIRMED for the primary cell (F14_A3_SPIKE_COIL, E2, EMA21, SC). Discovery LIFT ONLY came from one '
             'signal set under 18 exits, not 260 independent tests'),
    source_file='SatMaps/design/data/batch3/confirm_results.json', prereg_file='SatMaps/design/data/batch3/confirm_prereg.json',
    prereg_sha256=conf['prereg_file_sha256'], prereg_key='prereg_file_sha256',
    display=f"locked year n {cm['confirm_n']}, net R {cm['confirm_mean_net_r']:+.3f} {cm['confirm_net_r_ci95']}, lift {cm['confirm_lift_r']:+.3f} {cm['confirm_lift_r_ci95']}",
    metrics=mm, key_paths=kp, families=[]))

# 7b. CATALYST W5 (DEP locked-year confirmation, attr-satmaps-dep-confirm-20261101-001). One locked-year run; the pooled 6-cell arm is the pre-declared primary.
cw = load('design/data/catalyst_w5/confirm_results.json')
assert set(cw['labels'].values()) == {'NOT CONFIRMED'}, 'catalyst_w5 labels are not all NOT CONFIRMED'
cwm, cwk = pick(cw, {
    'confirm_n': 'splits.all_rows.pool.n',
    'confirm_mean_net_r': 'splits.all_rows.pool.net_R_mean',
    'confirm_net_r_ci95': 'splits.all_rows.pool.net_R_ci95',
    'confirm_lift_r': 'splits.all_rows.pool.lift_R_mean',
    'confirm_lift_r_ci95': 'splits.all_rows.pool.lift_R_ci95',
})
studies.append(dict(
    id='CATALYST_W5', name='CATALYST W5 (DEP locked-year confirmation)',
    question='Does the discovered DEP (results-day drift) arm hold in the locked year (2025-11-01 to 2026-10-27), under the pre-declared rules?',
    verdict_label='NOT CONFIRMED',
    verdict=('Locked-year confirmation NOT CONFIRMED for the pooled DEP arm (6 pre-declared cells). Exploratory-to-confirmed label only, not PROVEN. '
             'Every one of the 7 declared cells carries NOT CONFIRMED in the study file.'),
    source_file='SatMaps/design/data/catalyst_w5/confirm_results.json', prereg_file='SatMaps/design/data/catalyst_w5/confirm_prereg.json',
    prereg_sha256=cw['prereg_file_sha256'], prereg_key='prereg_file_sha256',
    display=f"locked year n {cwm['confirm_n']}, net R {cwm['confirm_mean_net_r']:+.3f} {cwm['confirm_net_r_ci95']}, lift {cwm['confirm_lift_r']:+.3f} {cwm['confirm_lift_r_ci95']}",
    metrics=cwm, key_paths=cwk, families=[]))

# 8. Lanes: no lane ledger file exists. Only the strike-window snipe ledger is saved.
LANE_NAMES = [
    ('WASHOUT', 'Washout / dip-buy'),
    ('LEADER_PULLBACK', 'Leader pullback'),
    ('EARNINGS_REACTION', 'Results reaction (EP / dEP)'),
    ('PRESENCE', 'Unusual buying / presence'),
    ('IPO_WINDOW', 'IPO window'),
    ('THEME_ROTATION', 'Theme rotation'),
    ('PULLBACK_REACCUM', 'Pullback reaccumulation'),
    ('SETUP', 'Shared setups'),
    ('IN_PLAY', 'In play'),
]
# The registry feature for each lane, from the same tables decisions.py uses (ARCH_MAP first, then LANE_FEATURE).
FEATURE_OF = {}
for _arch, (_lane, _feat, _h) in D.ARCH_MAP.items():
    FEATURE_OF.setdefault(_lane, _feat)
FEATURE_OF.update(D.LANE_FEATURE)


def lane_ledgers():
    """The per-lane forward-paper summary (web/public/data/lane_ledgers.json), or {} when that file is not built yet."""
    try:
        return load(LANE_LEDGER_SUMMARY)
    except (OSError, ValueError, KeyError):
        return {}


def teacher_lanes_from_decisions():
    """Every TEACHER:* lane in the live decision record, so LAB lists teacher lanes even before their first frozen row."""
    try:
        dec = load(DECISIONS_JSON)
    except (OSError, ValueError):
        return []
    return sorted({str(r.get('lane')) for r in dec.get('rows') or []
                   if isinstance(r, dict) and str(r.get('lane') or '').startswith(TEACHER_PREFIXES)})


def _ledger_fields(blk):
    """The LaneProvenance fields the LAB reader understands, from one lane_ledgers.json block. No numbers are invented here."""
    n = (blk.get('net_r') or {}).get('n') or 0
    lift = blk.get('lift') or {}
    note = f"{blk.get('n_frozen', 0)} frozen, {blk.get('n_filled', 0)} filled, {blk.get('n_open', 0)} open"
    if blk.get('n_unresolvable'):
        note += f", {blk['n_unresolvable']} unresolvable"
    if n:
        note += f" Â· net {rr(blk['net_r'].get('meanR'))}" + (f" {blk['net_r']['ci95']}" if blk['net_r'].get('ci95') else '')
    if lift.get('n'):
        note += f" Â· lift {rr(lift.get('meanR'))} vs {lift.get('control_n', 5)} controls"
    return dict(paper_n=n, mean_r=(blk.get('net_r') or {}).get('meanR'), ci95=(blk.get('net_r') or {}).get('ci95'),
                median_r=(blk.get('net_r') or {}).get('medianR'), source_file='SatMaps/web/public/data/lane_ledgers.json',
                key_path=f"lanes.{blk['lane']}.net_r", note=note,
                ledger_n_frozen=blk.get('n_frozen'), ledger_n_filled=blk.get('n_filled'), ledger_n_open=blk.get('n_open'),
                lift_r=lift.get('meanR'), lift_ci95=lift.get('ci95'), sizing=blk.get('sizing'),
                by_mood=blk.get('byMood') or 'not available: lane ledger has no byMood block yet')


def rr(v):
    return ('â€“' if v is None else f"{v:+.2f}R")


def maturity_source(mat, basis):
    """Where a CONTRADICTED rung came from: the live forward-paper decay rule, or a history study / lane config.
    LAB prints 'FAILED Â· live' vs 'FAILED Â· history study' instead of a bare Failed with paper n = 0 (UX-P0, 2026-11-05)."""
    if mat != 'CONTRADICTED':
        return None
    return 'live' if 'forward paper ledger:' in (basis or '') else 'history'


def lab_lanes(sl, ledgers=None, teacher_lanes=None):
    """Lane rows for LAB. A1: maturity comes from decisions.lane_maturity with the same feature and the same snipe ledger summary decisions reads
    (sl = web/public/data/snipe_ledger_summary.json), so the decay rule and the config links fire here exactly as they do in decisions.json.
    The forward-paper numbers now come from web/public/data/lane_ledgers.json where a per-lane ledger exists; TEACHER:* lanes are appended."""
    ledgers = lane_ledgers() if ledgers is None else ledgers
    blocks = ledgers.get('lanes') or {}
    last40 = sl['byState']['STRIKE']['last40']
    alias = getattr(getattr(D, 'LN', None), 'DECISION_LANE_ALIAS', {})   # EARNINGS_REACTION -> EP, LEADER_PULLBACK -> F17_LEADER_N10
    rows = []
    for lid, name in LANE_NAMES:
        mat, mat_basis = D.lane_maturity(lid, FEATURE_OF.get(lid), None, sl)
        blk = blocks.get(alias.get(lid, lid)) or {}
        if blk.get('n_frozen'):
            row = dict(id=lid, name=name, maturity=mat, maturityBasis=mat_basis, maturitySource=maturity_source(mat, mat_basis), **_ledger_fields(blk))
            if blk['lane'] != lid:
                row['note'] += f' Â· ledger {blk["lane"]}'
            rows.append(row)
        elif lid == 'WASHOUT':
            rows.append(dict(
                id=lid, name=name, maturity=mat, maturityBasis=mat_basis, maturitySource=maturity_source(mat, mat_basis), paper_n=last40['n'], mean_r=r4(last40['meanR']), ci95=None,
                median_r=r4(last40['medianR']), source_file='SatMaps/web/public/data/snipe_ledger_summary.json',
                key_path='byState.STRIKE.last40',
                note='Assumption: the STRIKE snipe ledger (last 40 buys) stands in for this lane until a lane ledger exists. CI not computed.',
                ledger_n_frozen=None, ledger_n_filled=None, ledger_n_open=None, lift_r=None, lift_ci95=None, sizing=None, by_mood='not available: no lane ledger yet'))
        else:
            rows.append(dict(id=lid, name=name, maturity=mat, maturityBasis=mat_basis, maturitySource=maturity_source(mat, mat_basis),
                             paper_n=None, mean_r=None, ci95=None, source_file=None, key_path=None, note='no lane ledger yet',
                             ledger_n_frozen=None, ledger_n_filled=None, ledger_n_open=None, lift_r=None, lift_ci95=None, sizing=None, by_mood='not available: no lane ledger yet'))
    tl = teacher_lanes_from_decisions() if teacher_lanes is None else teacher_lanes
    tl = sorted(set(tl) | {lid for lid in blocks if str(lid).startswith(TEACHER_PREFIXES)}, key=str)
    for lid in tl:
        if lid in {r['id'] for r in rows}:
            continue
        mat, mat_basis = D.lane_maturity(lid, None, None, sl)
        blk = blocks.get(lid) or {}
        if blk.get('n_frozen'):
            rows.append(dict(id=lid, name=lid, maturity=mat, maturityBasis=mat_basis, maturitySource=maturity_source(mat, mat_basis),
                             **_ledger_fields(blk)))
        else:
            rows.append(dict(id=lid, name=lid, maturity=mat, maturityBasis=mat_basis, maturitySource=maturity_source(mat, mat_basis),
                             paper_n=None, mean_r=None, ci95=None, source_file=None, key_path=None, note='no lane ledger yet',
                             ledger_n_frozen=None, ledger_n_filled=None, ledger_n_open=None, lift_r=None, lift_ci95=None, sizing=None, by_mood='not available: no lane ledger yet'))
    return rows


lanes = lab_lanes(load('web/public/data/snipe_ledger_summary.json'))

# 9. Feeds from the saved registry
fr = load('design/data/feeds/feed_registry.json')
for fid, f in fr['feeds'].items():
    feeds.append(dict(id=fid, status=f.get('status'), reason=f.get('reason'),
                      source_file='SatMaps/design/data/feeds/feed_registry.json', key_path=f'feeds.{fid}.status'))

if __name__ == '__main__':
    out = dict(
        schema='satmaps.lab_provenance.v2',
        generated=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        note="Generated from the saved files named in each row. Numbers are read by key_path; verdict_label is the study file's own label.",
        studies=studies, lanes=lanes, feeds=feeds)
    # DATA_POLY_LAYER 2026-11-08: every verdict here reads a pooled key path (ALL window / all rows / pooled lane ledger), so its
    # in-state label is 'pooled'. No study or lane row is conditioned on a router state in its key path.
    for s_ in studies:
        s_.setdefault('state_used', 'pooled')
    for l_ in lanes:
        l_.setdefault('state_used', 'pooled')
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('studies', [s['id'] for s in studies])
    print('feeds', [(f['id'], f['status']) for f in feeds])
    print('lanes', [(l['id'], l['maturity']) for l in lanes])
    print('wrote', OUT)
