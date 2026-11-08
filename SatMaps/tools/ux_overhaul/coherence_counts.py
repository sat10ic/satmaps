"""Display-only before/after accounting. Reads public JSON; never invokes producers."""
from pathlib import Path
import json
import hashlib
import math

root=Path(__file__).resolve().parents[2]
def read(n): return json.loads((root/'web/public/data'/f'{n}.json').read_text(encoding='utf-8'))
s,t,p=read('setups'),read('today_slice'),read('presence')
cohort=s.get('flowCohort',[])
finite=lambda v:isinstance(v,(int,float)) and math.isfinite(v)
old_tight=lambda r:r.get('tightState') in ('ULTRA','TIGHT')
new_tight=lambda r:finite(r.get('rmvTrue')) and r['rmvTrue']<=15
before={'tight':[r['s'] for r in cohort if old_tight(r)],'coiled':[r['s'] for r in cohort if r.get('tightState') in ('ULTRA','TIGHT','NEAR')],'tightest_zone':[r['s'] for r in cohort if r.get('primeCoil') is True]}
after={'tight':[r['s'] for r in cohort if new_tight(r)],'coiled':[r['s'] for r in cohort if finite(r.get('rmvTrue')) and r['rmvTrue']<=25],'tightest_zone':[r['s'] for r in cohort if new_tight(r) and (r.get('rsPct') or 0)>=85]}
pop=[r for r in t['rows'] if finite(r.get('rmv')) and finite(r.get('rs63Pctile')) and (r.get('adtvCr') or 0)>=3]
for target,rs,rmv in [(before,80,25),(after,75,15)]:
 target['ladder_strong']=[r['s'] for r in pop if r['rs63Pctile']>=rs]
 target['ladder_tight']=[r['s'] for r in pop if r['rs63Pctile']>=rs and r['rmv']<=rmv]
for d in [before,after]:
 for names in d.values(): names.sort()
rows=[r for r in p['rows'] if r.get('tier') in ('PRESENT','IGNITED')]
top=sorted(rows,key=lambda r:(-r.get('exceptionCount',0),-r.get('score',0),r['s']))[:10]
out={'session':s['session'],'cohort_n':len(cohort),'ladder_population':len(pop),'before':{k:{'count':len(v),'names':v} for k,v in before.items()},'after':{k:{'count':len(v),'names':v} for k,v in after.items()},'command_top10':[r['s'] for r in top],'changed_names':{k:{'removed':sorted(set(before[k])-set(after[k])),'added':sorted(set(after[k])-set(before[k]))} for k in before},'cohort_sha256':hashlib.sha256(json.dumps(cohort,sort_keys=True).encode()).hexdigest()}
dest=root/'design/ux_overhaul/briefs/_coherence_counts.json'
dest.write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps({side:{k:v['count'] for k,v in out[side].items()} for side in ['before','after']}))
