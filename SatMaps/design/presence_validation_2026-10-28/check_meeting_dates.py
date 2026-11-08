import json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
root=Path(__file__).resolve().parents[2]
rows=[json.loads(x) for x in (root/'design/data/feeds/announcements.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
months='January February March April May June July August September October November December'.split()
pat=re.compile(r'\b(?:will be held|to be held|scheduled|meeting to be held)\b[^.]{0,80}?\bon\s+(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+),?\s+(20\d{2})', re.I)
def date_subj(s):
 out=set()
 for m in pat.finditer(s or ''):
  try: out.add(f"{int(m[3]):04}-{months.index(m[2].title())+1:02}-{int(m[1]):02}")
  except: pass
 return out
board=[r for r in rows if r.get('kind')=='BOARD_MEETING']
valid=[]
for r in board:
 ds=date_subj(r.get('subject',''))
 if len(ds)==1: valid.append((r,next(iter(ds))))
print('rows',len(board),'strict-explicit',len(valid),'mismatch',sum(d!=r.get('meeting_date') for r,d in valid))
late=[r for r in board if r.get('date') and r.get('meeting_date') and r['meeting_date'] < r['date']]
print('meeting_date_before_intimation_date',len(late))
for r in late[:12]:
 print('LATE',json.dumps({k:r.get(k) for k in ('symbol','date','ts','meeting_date','purpose','subject','attachment')},ensure_ascii=False))
for r,d in valid:
 if d!=r.get('meeting_date'):
  print(json.dumps({k:r.get(k) for k in ('symbol','date','ts','meeting_date','purpose','subject','attachment')},ensure_ascii=False), 'subject_schedule=',d)
# Raw cache search only for exact suspect rows, no network.
targets={'SWARAJENG'}
for p in (root/'design/data/feeds/_cache').glob('*.bin'):
 try: data=json.loads(p.read_bytes().decode('utf-8-sig'))
 except Exception: continue
 if isinstance(data,list):
  for x in data:
   if isinstance(x,dict) and x.get('bm_symbol') in targets and ('15th January, 2026' in (x.get('bm_purpose','')+' '+x.get('bm_desc','')) or x.get('bm_date') in ('01-Jan-2026','15-Jan-2026')):
    print('RAW',json.dumps({k:x.get(k) for k in ('bm_symbol','bm_date','bm_timestamp','bm_purpose','bm_desc','attachment')},ensure_ascii=False))
