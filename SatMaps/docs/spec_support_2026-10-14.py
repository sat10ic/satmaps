"""Static, read-only source inspection; writes only specification companions.

Does not import builders, contact providers, run refreshes or alter market data.
"""
import ast
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

SAT = Path(__file__).resolve().parents[1]
ROOT = SAT.parent
DOC = SAT / 'docs'
TAG = '2026-10-14'
ATTR = 'attr-satmaps-technical-spec-20261014-001'
FILES = [SAT / 'build_theme_matrix.py', SAT / 'live_server.py', SAT / 'run_live.py',
         SAT / 'run_nightly.ps1', SAT / 'vendor/usic_setups.py', SAT / 'web/vite.config.ts',
         SAT / 'web/package.json', ROOT / 'unidesk/momentum/features/activity.py',
         ROOT / 'unidesk/momentum/features/adr_atr.py', ROOT / 'unidesk/momentum/features/rs.py',
         ROOT / 'unidesk/momentum/regime_v2.py']
FILES += sorted((SAT / 'web/tools').glob('*.py'))
FILES += [SAT / 'web/tools/export_today_slice.cjs', SAT / 'web/tools/run_refresh.ps1']
FILES += sorted((SAT / 'web/src/views').rglob('*.tsx'))
FILES += sorted((SAT / 'web/src/lib').glob('*.ts'))
FILES += sorted((SAT / 'web/src/components/freshness').glob('*.tsx'))
FILES += sorted((SAT / 'web/src/components/readings').glob('*.tsx'))
FILES += [SAT / 'web/src/App.tsx', SAT / 'web/src/main.tsx']
SOURCES = {}
CATALOG = []
for path in sorted(set(FILES)):
    if not path.is_file():
        continue
    raw = path.read_bytes()
    text = raw.decode('utf-8-sig')
    rel = path.relative_to(ROOT).as_posix()
    SOURCES[rel] = text
    item = {'path': rel, 'sha256': hashlib.sha256(raw).hexdigest(),
            'bytes': len(raw), 'lines': len(text.splitlines()), 'functions': [], 'rules': []}
    if path.suffix == '.py':
        tree = ast.parse(text)
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                item['functions'].append({'name': node.name, 'line': node.lineno,
                                          'end': node.end_lineno, 'kind': type(node).__name__,
                                          'docstring': ast.get_docstring(node)})
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                names = [n.id for target in targets for n in ast.walk(target) if isinstance(n, ast.Name)]
                if any(n in {'R', 'RULES', 'TT', 'CUT', 'PH', 'T', 'PRIORITY', 'FILES', 'SCREENS', 'SERIES',
                             'CAPITAL', 'RISK_PCT', 'ADRMAX_FLOOR', 'STRAIGHTNESS_FLOOR'} for n in names):
                    item['rules'].append({'names': names, 'line': node.lineno,
                                          'source': ast.get_source_segment(text, node)})
    CATALOG.append(item)

data = {}
for path in sorted((SAT / 'web/public/data').glob('*.json')):
    raw = path.read_bytes()
    obj = json.loads(raw.decode('utf-8-sig'))
    if not isinstance(obj, dict):
        continue
    row = {'path': path.relative_to(ROOT).as_posix(), 'sha256': hashlib.sha256(raw).hexdigest(),
           'bytes': len(raw), 'session': obj.get('session', obj.get('asof', obj.get('as_of'))),
           'meta': obj.get('_meta'), 'topLevelKeys': sorted(obj)}
    for key in ('status', 'expected', 'rules', 'selectionPolicy', 'totals', 'counts', 'backtest', 'run_id'):
        if key in obj:
            row[key] = obj[key]
    if path.name == 'setups.json':
        stocks = obj.get('stocks', {})
        row['selectionStates'] = {state: sum((x.get('selection') or {}).get('status') == state for x in stocks.values())
                                  for state in ('READY', 'WATCH', 'REJECTED', 'UNKNOWN')}
        row['shortlist'] = obj.get('shortlist')
        row['overflowWatch'] = obj.get('watch')
        row['examples'] = {s: {'selection': (stocks.get(s) or {}).get('selection'),
                              'plan': (stocks.get(s) or {}).get('plan')} for s in ('PETRONET', 'SYRMA')}
    if path.name == 'today_slice.json':
        row['stockCount'] = len(obj.get('rows', []))
        row['groups'] = {k: len(v) for k, v in obj.get('groups', {}).items()}
        first = next(iter(obj.get('groups', {}).get('theme', [])), {})
        row['exampleThemeWindowKeys'] = {k: sorted(v) for k, v in first.get('win', {}).items()}
    if path.name == 'freshness.json':
        row['screens'] = obj.get('screens')
    if path.name == 'advisor_analysis.json':
        row['stockAnalyses'] = len(obj.get('stocks', {}))
        row['themeAnalyses'] = len(obj.get('themes', {}))
    data[path.name] = row

registry = {'documentDate': TAG, 'capturedAtUtc': datetime.now(timezone.utc).isoformat(),
            'attributionId': ATTR, 'scope': 'Static source and local publication inspection; no provider or refresh calls',
            'sources': CATALOG, 'publishedArtifacts': data}
out = DOC / f'TECHNICAL_SPEC_SOURCE_REGISTRY_{TAG}.json'
out.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

selection = {
    'SatMaps/web/tools/focus_rank.py': None,
    'SatMaps/vendor/usic_setups.py': None,
    'SatMaps/web/tools/tt_rules.py': ['trend_template', 'price_pass', 'market_pct'],
    'SatMaps/web/tools/build_edge.py': ['adr20', 'rvol20', 'dcr', 'adrmax', 'chop_bar', 'chopscore', 'ti_series',
                                       'ti_bands', 'vscore', 'stock_eval', 'theme_eval', 'hyst', 'phase_block'],
    'SatMaps/web/tools/weights.py': ['set_ratio', 'raw_weight', 'capped', 'ca_match', 'bad_days'],
    'SatMaps/web/tools/build_leaders.py': ['cp_series', 'swings', 'vcp', 'burst', 'newhigh_flags'],
    'SatMaps/web/tools/build_setups.py': ['detect', 'plan', 'focus_row', 'card'],
    'SatMaps/web/tools/build_ipo.py': ['evaluate', 'rs_block', 'trend_template'],
    'SatMaps/web/tools/build_ep.py': ['constructive', 'main'],
    'SatMaps/web/tools/readings.py': ['hurst', 'main'],
    'SatMaps/web/tools/tf_read.py': ['structure', 'read_one'],
    'SatMaps/web/tools/barfi_15m.py': ['load_bars', 'read'],
    'SatMaps/web/tools/advisor_analysis.py': ['build_request', 'validate_response', 'revalidate_request'],
    'SatMaps/build_theme_matrix.py': ['compute_breadth_and_regime', 'compute_rrg', 'compute_plan_fields', 'target_ladder',
                                     'compute_rmv', 'compute_rmv_raw_series', 'compute_ttm_squeeze', 'compute_stage_series',
                                     'compute_wide_base', 'compute_pocket_pivot', 'compute_burst_power', 'compute_rme',
                                     'weekly_stage_checks', 'fz_common_gates', 'fz_entry_state', 'fz_status', 'xp_replay'],
    'unidesk/momentum/features/activity.py': None,
    'unidesk/momentum/features/adr_atr.py': None,
    'unidesk/momentum/features/rs.py': None,
    'unidesk/momentum/regime_v2.py': None,
}
parts = ['# SatMaps algorithm reference and source catalog', '', f'Document date: {TAG}', '',
         f'Attribution-ID: {ATTR}', '',
         'Exact source excerpts below supplement the prose specification. They describe code, not validated trading efficacy. '
         'Original line numbers are included; functions may depend on module globals. Constants and hashes are in the registry. '
         'No builder was imported or executed to create this appendix.', '', '## Production source catalog', '',
         '| File | Lines | Top-level Python symbols |', '|---|---:|---|']
for item in CATALOG:
    target = '../../' + item['path']
    parts.append(f"| [{item['path']}]({target}) | {item['lines']} | " +
                 ', '.join(f"`{x['name']}`:{x['line']}" for x in item['functions']) + ' |')
for rel, names in selection.items():
    text = SOURCES.get(rel)
    if text is None:
        continue
    tree = ast.parse(text)
    lines = text.splitlines()
    parts += ['', '## ' + rel, '', f'[Source](../../{rel})', '']
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if names is not None and node.name not in names:
            continue
        parts += [f'### {node.name} — lines {node.lineno}–{node.end_lineno}', '', '```python']
        parts += [f'{i:5d}  {lines[i-1]}' for i in range(node.lineno, node.end_lineno + 1)]
        parts += ['```', '']
appendix = DOC / f'TECHNICAL_SPEC_ALGORITHM_REFERENCE_{TAG}.md'
appendix.write_text('\n'.join(parts) + '\n', encoding='utf-8')

spec = DOC / f'TECHNICAL_SPECIFICATION_{TAG}.md'
body = spec.read_text(encoding='utf-8')
broken = []
for target in re.findall(r'\]\(([^)]+)\)', body):
    if '://' in target or target.startswith('#'):
        continue
    base = re.sub(r':\d+$', '', target.split('#')[0])
    if not (spec.parent / base).resolve().exists():
        broken.append(target)
assert not broken, broken
assert all(x['session'] == '2026-10-09' for name, x in data.items()
           if name in {'today_slice.json', 'setups.json', 'edge.json', 'leaders.json', 'monitor.json', 'ipo.json', 'ep.json', 'readings.json'})
assert ATTR in body
print(json.dumps({'sourceFiles': len(CATALOG), 'algorithmAppendixLines': len(parts), 'brokenLinks': broken,
                  'inspectedSession': data['setups.json']['session'],
                  'selectionStates': data['setups.json']['selectionStates'],
                  'advisorStatus': data['advisor_analysis.json'].get('status'),
                  'themeWindowFields': data['today_slice.json'].get('exampleThemeWindowKeys')}, ensure_ascii=False))
