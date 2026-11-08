from pathlib import Path
import json,hashlib,datetime
root=Path(__file__).resolve().parents[2]
data=root/'web/public/data'; out=root/'design/daily_reasoning_2026-10-28'; out.mkdir(parents=True,exist_ok=True)
features=json.load(open(data/'features.json',encoding='utf-8')); play=json.load(open(data/'in_play.json',encoding='utf-8'))
assert features['session']=='2026-10-27' and play['meta']['session']=='2026-10-27'
fpdir=data/'footprint'; flags=[]; rows=[]
for s,x in features['stocks'].items():
 fpath=fpdir/(s+'.json'); fp=json.load(open(fpath,encoding='utf-8')) if fpath.exists() else {}
 if fp.get('session')!=features['session']: fp={}
 metrics={'dvz':fp.get('dvz'),'tz':fp.get('tz'),'ls':fp.get('ls'),'dcr':fp.get('dcr'),'volumeZ':x.get('volumeZ'),'pocketPivot':x.get('pocketPivot'),'returnAdr':x.get('returnAdr'),'rs21':x.get('rs21'),'nr7_or_inside':bool(x.get('nr7') or x.get('insideDay')),'coil3Adr':x.get('coil3Adr')}
 checks={'dvz_ge_2':metrics['dvz'] is not None and metrics['dvz']>=2,'tz_ge_1_5':metrics['tz'] is not None and metrics['tz']>=1.5,'ls_ge_0_5':metrics['ls'] is not None and metrics['ls']>=.5,'dcr_ge_0_85':metrics['dcr'] is not None and metrics['dcr']>=.85,'volumeZ_ge_2':metrics['volumeZ'] is not None and metrics['volumeZ']>=2,'pocketPivot':metrics['pocketPivot'] is True,'returnAdr_ge_1_5':metrics['returnAdr'] is not None and metrics['returnAdr']>=1.5,'rs21_ge_90':metrics['rs21'] is not None and metrics['rs21']>=90,'nr7_or_inside':metrics['nr7_or_inside'],'coil3Adr_le_1_1':metrics['coil3Adr'] is not None and metrics['coil3Adr']<=1.1}
 core=['dvz_ge_2','tz_ge_1_5','volumeZ_ge_2','pocketPivot']
 rows.append({'symbol':s,'flags':sum(checks.values()),'core4Flags':[k for k in core if checks[k]],'core4Count':sum(checks[k] for k in core),'flagChecks':checks,'metrics':metrics,'rs63':x.get('rs63'),'medTurnCr':x.get('medTurnCr'),'adrPct':x.get('adrPct'),'featureSession':features['session'],'footprintSession':fp.get('session') or None,'footprintClass':fp.get('latest') or None})
# Competition ranks allow ties: dense rank by descending count.
counts=sorted({r['flags'] for r in rows},reverse=True)
for r in rows:r['rankTier']=1+counts.index(r['flags'])
rows.sort(key=lambda r:(-r['flags'],r['symbol']))
events=play['eventsAhead']; bysym={}
for e in events:bysym.setdefault(e['s'],[]).append(e)
# Exact board-intimation timestamp comes from cached NSE announcements; no fetch.
intims={}; watch=set(bysym)
with open(root/'design/data/feeds/announcements.jsonl',encoding='utf-8') as fh:
 for line in fh:
  if 'BOARD_MEETING' not in line: continue
  try:a=json.loads(line)
  except:continue
  if a.get('symbol') in watch and a.get('meeting_date') and a.get('ts') and a.get('purpose') and 'result' in a.get('purpose','').lower():
   intims.setdefault((a['symbol'],a['meeting_date']),[]).append({'intimatedDate':a.get('date'),'intimatedAt':a['ts'],'purpose':a.get('purpose'),'subject':a.get('subject'),'attachment':a.get('attachment')})
for s,es in bysym.items():
 for e in es:
  vals=intims.get((s,e['meetingDate']),[]); e['intimationEvidence']=max(vals,key=lambda v:v.get('intimatedAt','')) if vals else None
emap={r['symbol']:r for r in rows}
inter=[]
for e in events:
 r=emap.get(e['s'])
 if r: inter.append({**r,'event':e})
inter.sort(key=lambda r:(-r['flags'],r['event']['sessionsAhead'],r['symbol']))
tomorrow_all=[r for r in inter if r['event']['sessionsAhead']==1]
tomorrow=[r for r in tomorrow_all if r['flags']>0]
targets='EMKAY ONESOURCE APLAPOLLO TATACONSUM MAHABANK SONACOMS TVSHLTD FORCEMOT ACMESOLAR GOKULAGRO ZOTA DRREDDY GICRE HINDUNILVR UNITDSPR'.split()
focus=[]
for s in targets:
 r=emap.get(s)
 if r:
  focus.append({**r,'medTurnCr':(bysym.get(s,[{}])[0].get('medTurnCr') if bysym.get(s) else r.get('medTurnCr')),'events':bysym.get(s,[])})
# write outputs
manifest={}
for path in [data/'features.json',data/'in_play.json',fpdir/'_index.json',root/'design/data/feeds/announcements.jsonl']:
 b=path.read_bytes(); manifest[str(path.relative_to(root))]={'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'mtime':datetime.datetime.fromtimestamp(path.stat().st_mtime).isoformat()}
result={'asOf':'2026-10-27','plannedSession':'2026-10-28','universeCount':len(rows),'featuresUniverseDeclaredN':features['universe']['n'],'specHistoricalReplayN':1533,'allUniverseRowsRanked':rows,'eventsAheadCount':len(events),'eventsTomorrowCount':sum(1 for e in events if e.get('sessionsAhead')==1),'footprintsMatchedCurrentSession':sum(1 for r in rows if r['footprintSession']==features['session']),'eventPresenceIntersectionCount':len(inter),'eventsAheadPresenceIntersection':inter,'resultsTomorrowEventsAll':tomorrow_all,'resultsTomorrowExceptionFlagIntersection':tomorrow,'requestedFocus':focus,'sources':manifest,'method':'10 binary flags per PRESENCE_ENGINE_SPEC_2026-10-28.md §9.1; rank tiers by flag count, ties retained; only exact feature session and footprint session used; no top-N truncation. Event window is source in_play.eventsAhead (28-30 Oct).'}
(out/'PRESENCE_PRIORITY.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
lines=['# Presence and catalyst priority audit','',f"As of 2026-10-27; planned session 2026-10-28. Feature universe: {len(rows)}. Events-ahead rows: {len(events)}; full 3-session event join: {len(inter)}; tomorrow events: {len(tomorrow_all)}; tomorrow with ≥1 exception flag: {len(tomorrow)} (no top-N truncation). Current universe 1,536 vs §9.1 historical replay 1,533; retained current artifact as-is.",'', 'Flags per PRESENCE_ENGINE_SPEC §9.1, ten checks; ties use same rank tier. Metrics are feature JSON plus same-session footprint JSON. Events include exact meeting date and cached announcement intimation timestamp when matched.', '', 'Source check: `web/tools/features.py:532` (`stock_features`) defines the exported feature fields; generated `features.json` carries session, declared universe, and per-stock metrics. `web/tools/in_play.py:165` (`board_meetings`) creates the calendar event map and `:409` (`build`) adds `eventsAhead` after the canonical liquid-universe join. This audit joins all 1,536 actual feature rows to same-session footprint and all 241 `eventsAhead` rows; no top-N cap.', '', '## User-requested names','', '| Symbol | Flags / 10 | Core4 count / keys | RS63 | Median turnover (Cr) | Meeting date / sessions ahead | Intimation known at | Official attachment | Flags met |', '|---|---:|---|---:|---:|---|---|---|---|']
for r in focus:
 ev=r['events'][0] if r['events'] else {}; known=ev.get('intimationEvidence') or {}; met=', '.join(k for k,v in r['flagChecks'].items() if v) or '—'
 lines.append(f"| {r['symbol']} | {r['flags']} | {r['core4Count']} / {', '.join(r['core4Flags']) or '—'} | {r['rs63']} | {r['medTurnCr']} | {ev.get('meetingDate','—')} / {ev.get('sessionsAhead','—')} | {known.get('intimatedAt','date-only: '+str(ev.get('intimated','—')))} | {known.get('attachment','—')} | {met} |")
lines += ['', 'Exception flags are an audit of unusual features, not a verified buying-presence or entry signal. The Core4 column is descriptive only (dvz, tz, volumeZ, pocketPivot); no added threshold/ranker. TVSHLTD RS63 is 15.5, weaker than HINDUNILVR (30.1) and UNITDSPR (35.1); its case rests on footprint/event attention, not RS leadership.', '', '## Results tomorrow + exception flags (full intersection)', '', '| Symbol | Flags | Rank tier | Meeting | Sessions ahead | Med turnover Cr | Intimation timestamp |', '|---|---:|---:|---|---:|---:|---|']
for r in tomorrow:
 e=r['event']; known=e.get('intimationEvidence') or {}; lines.append(f"| {r['symbol']} | {r['flags']} | {r['rankTier']} | {e['meetingDate']} | {e['sessionsAhead']} | {e['medTurnCr']} | {known.get('intimatedAt','date-only: '+str(e.get('intimated','—')))} |")
lines += ['', '## Limits', '', '- Current `features.json` declares 1,536 (actual stock rows 1,536); §9.1 historical comparison says 1,533. This audit does not force-match or omit the three-name difference. The 1,536 rows sort by dense flag-count tier, with ties retained.', '- Feature universe rule is the published source rule: 20-day median turnover ≥ ₹1 Cr, not ETF/fund-like, bar on session; it is not full exchange universe.', '- `features.json` does not store median turnover; event rows provide it only for symbols in `in_play.eventsAhead`. Requested-focus names without matching event row show missing medTurnCr rather than inferred liquidity.', '- Intimation exact timestamps are matched only to cached `BOARD_MEETING` announcements with matching symbol and meeting date and results purpose; unmatched cases retain date-only in_play.intimated.', '- No refresh, network/API calls, or production writes. All values provisional / untested per source artifacts.']
(out/'PRESENCE_PRIORITY.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
