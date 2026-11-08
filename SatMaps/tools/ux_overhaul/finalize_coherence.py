"""Fail-closed evidence gate, then append the one requested attribution record exactly once."""
from pathlib import Path
from datetime import datetime
import json
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'design/ux_overhaul/briefs'
ID='attr-satmaps-ux-coherence-20261108-001'
rounds={'tonight':19,'market':10,'command':15,'flow':12,'ipo':19}
for route,n in rounds.items():
    c=json.loads((ROOT/f'design/screens/overhaul/{route}/r{n}_check.json').read_text(encoding='utf-8'))
    assert c['summary']['fitsOneViewport'] is True,(route,'viewport')
    for key in ['windowless','rankBasis','explainers','glyphMeanings','minN','weakReasons','jargonHits','toggles','stamps','below12','blueOutsideAct','consoleErrors','pageErrors','overflow390','duplicates']:
        assert c['summary'][key]==0,(route,key,c['summary'][key])
    assert c['summary']['minFont']>=12
    assert not any('FATAL' in x for x in c.get('notes',[]))
for route in ['tonight','command']:
    checks=json.loads((ROOT/f'design/screens/overhaul/{route}/interaction_checks.json').read_text(encoding='utf-8'))
    assert checks and all(c.get('pass') is True for c in checks),route
market=json.loads((ROOT/'design/agent_briefs/_ux_market_runtime.json').read_text(encoding='utf-8'))
assert market['pass'] is True
flow=json.loads((ROOT/'design/screens/overhaul/flow/verify_flow.json').read_text(encoding='utf-8'))
assert flow['pass'] is True
ipo=json.loads((ROOT/'design/screens/overhaul/ipo/verify_ipo.json').read_text(encoding='utf-8'))
assert ipo['passed']==ipo['total'] and ipo['total']>0
v=(OUT/'_coherence_vitest.txt').read_text(encoding='utf-8-sig')
assert re.search(r'Test Files\s+38 passed',v) and re.search(r'Tests\s+544 passed',v)
assert (OUT/'_coherence_vitest_exit.txt').read_text(encoding='utf-8-sig').strip()=='0'
assert 'error TS' not in (OUT/'_coherence_tsc.txt').read_text(encoding='utf-8-sig')
assert 'PASS:' in (OUT/'_coherence_checker_tests.txt').read_text(encoding='utf-8-sig')
assert 'PASS:' in (OUT/'_coherence_counts_verified.txt').read_text(encoding='utf-8-sig')
subprocess.run([sys.executable,str(ROOT/'tools/ux_overhaul/write_coherence_report.py')],check=True,cwd=ROOT)
report=OUT/'_UX_COHERENCE_report.md'
assert f'Attribution-ID: {ID}' in report.read_text(encoding='utf-8')
ledger=ROOT/'design/MODEL_WORK_LOG.jsonl'
with ledger.open(encoding='utf-8-sig') as f:
    assert not any(ID in line for line in f),'The requested record already exists; refusing a second append.'
task=f'\n- [x] 2026-11-08 UX coherence executor round: shared breadth/tightness/strength/phase/size/call contracts; five screens checked at 1600/390, 38 files / 544 tests, TypeScript, five interaction verifiers, and dual-route counts pass. Owner re-sign remains pending; producers and trading calculations untouched. Evidence: design/ux_overhaul/briefs/_UX_COHERENCE_report.md. Attribution-ID: {ID}.\n'
files=json.loads((OUT/'_coherence_manifest.json').read_text(encoding='utf-8'))
for name in files: assert (ROOT/name).is_file(),name
with (ROOT/'TASKS.md').open('a',encoding='utf-8',newline='\n') as f: f.write(task)
record={'id':ID,'completed_at':datetime.now().astimezone().isoformat(timespec='seconds'),'wave':'UX_COHERENCE_2026-11-08','deliverable':'Unified the shared display definitions and four coherence screens, replaced COMMAND wheel face with ranked sign bars, polished IPO labels/why chips, added checker/verifier rules, and delivered measured captures and the full report.','role':'executor','model':'exact-model-unavailable','host_tool':'Codex','identity_basis':'unknown','scope':'Display layer, UI verification, report and attribution only; worked alone.','files':files,'completion_report':'design/ux_overhaul/briefs/_UX_COHERENCE_report.md','status':'completed','verification_status':'verified','notes_limitations':'Exact active model variant not exposed after checking host/system and MODEL environment fields. Owner re-sign and timed novice study not performed. No payload producers, backtest, sizing/risk math, live order routing, deployment or git writes. Missing per-row graded kernels retain the explicitly labelled older-rule fallback; broader master-ledger MISSING features were not promoted.'}
with ledger.open('a',encoding='utf-8',newline='\n') as f: f.write(json.dumps(record,ensure_ascii=False,separators=(',',':'))+'\n')
with ledger.open(encoding='utf-8-sig') as f: matches=[json.loads(line) for line in f if ID in line]
assert len(matches)==1 and matches[0]['completion_report']=='design/ux_overhaul/briefs/_UX_COHERENCE_report.md'
assert f'Attribution-ID: {matches[0]["id"]}' in report.read_text(encoding='utf-8')
print('PASS: every evidence gate, exactly one MODEL_WORK_LOG line, real report path and matching attribution round trip.')
