from pathlib import Path
import csv, re, json, hashlib, collections, datetime
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
BHAV=ROOT.parent/'data'/'bhavcopy'
months={6:'Jun',7:'Jul',8:'Aug',9:'Sep',10:'Oct'}
files=sorted(BHAV.glob('sec_bhavdata_full_*2026.csv'))
chosen=[]
for p in files:
 m=re.search(r'_(\d{2})(\d{2})2026\.csv$',p.name)
 if m and 6<=int(m.group(2))<=10: chosen.append(p)
agg={m:{'sourceFiles':0,'rows':0,'dates':set(),'symbols':set(),'series':collections.Counter(),'missing':collections.Counter(),'missingBySeries':collections.Counter(),'symbolsBySeries':collections.defaultdict(set),'badRows':0,'dupeKeys':0,'keys':set(),'dateRows':collections.Counter()} for m in months}
manifest=[]; schema={}
for p in chosen:
 sha=hashlib.sha256(); sha.update(p.read_bytes())
 month=int(re.search(r'_(\d{2})(\d{2})2026\.csv$',p.name).group(2)); a=agg[month]; a['sourceFiles']+=1
 with p.open(encoding='utf-8',errors='ignore',newline='') as f:
  r=csv.DictReader(f); r.fieldnames=[x.strip() for x in (r.fieldnames or [])]; header=r.fieldnames; schema.setdefault(tuple(header),0); schema[tuple(header)]+=1
  req=['SYMBOL','SERIES','DATE1','PREV_CLOSE','OPEN_PRICE','HIGH_PRICE','LOW_PRICE','CLOSE_PRICE','TTL_TRD_QNTY','TURNOVER_LACS','NO_OF_TRADES','DELIV_QTY','DELIV_PER']
  for name in req:
   if name not in header: a['missing']['column:'+name]+=1
  for row in r:
   a['rows']+=1
   s=(row.get('SYMBOL') or '').strip(); ser=(row.get('SERIES') or '').strip(); d=(row.get('DATE1') or '').strip()
   if not (s and d): a['badRows']+=1; continue
   try: dt=datetime.datetime.strptime(d,'%d-%b-%Y').date().isoformat()
   except: dt=d
   a['dates'].add(dt); a['symbols'].add(s); a['series'][ser]+=1; a['symbolsBySeries'][ser].add(s); a['dateRows'][dt]+=1
   key=(dt,s,ser)
   if key in a['keys']: a['dupeKeys']+=1
   a['keys'].add(key)
   for c in ['PREV_CLOSE','OPEN_PRICE','HIGH_PRICE','LOW_PRICE','CLOSE_PRICE','TTL_TRD_QNTY','TURNOVER_LACS','NO_OF_TRADES','DELIV_QTY','DELIV_PER']:
    if row.get(c) is None or row.get(c).strip() in ('','-'): a['missing'][c]+=1; a['missingBySeries'][ser+':'+c]+=1
 manifest.append({'path':str(p.relative_to(ROOT.parent)),'sizeBytes':p.stat().st_size,'sha256':sha.hexdigest(),'mtime':datetime.datetime.fromtimestamp(p.stat().st_mtime).isoformat()})
# Parquet schema was inspected separately; hash and stat only here to avoid loading frames.
PARQ=ROOT.parent/'chartforge'/'data'/'daily'/'daily-2026.parquet'
parq={'path':str(PARQ.relative_to(ROOT.parent)),'sizeBytes':PARQ.stat().st_size,'schemaFields':['symbol','series','date','time','open','high','low','close','prev_close','volume','turnover_lacs','trades','delivery_qty','delivery_pct'],'note':'schema previously inspected via ParquetFile; this inventory script performs no frame load','sha256':hashlib.sha256(PARQ.read_bytes()).hexdigest(),'mtime':datetime.datetime.fromtimestamp(PARQ.stat().st_mtime).isoformat()}
# read cached feeds for dated publication and meeting coverage; no network.
feeds={}
for nm in ['announcements.jsonl','ep_earnings_merged.jsonl']:
 p=ROOT/'design'/'data'/'feeds'/nm; counts=collections.Counter(); examples=[]; missing_ts=0; meeting=[]; schema_keys=collections.Counter(); nrows=0; json_errors=0; result_counts=collections.Counter(); actual_ts=0; upcoming_ts=0; meeting_missing_date=0; meeting_missing_ts=0; action_rows=[]
 with p.open(encoding='utf-8') as f:
  for line in f:
   try:r=json.loads(line)
   except:json_errors+=1; continue
   nrows+=1
   kind=r.get('kind') or r.get('event_type') or r.get('type') or r.get('source') or '<missing>'
   date=(r.get('date') or r.get('filedDate') or r.get('filingDate') or r.get('event_date') or r.get('filing_day') or '')[:10]
   mon=date[:7] if date else '<missing-date>'; counts[(mon,str(kind))]+=1
   if r.get('ts') is None and r.get('event_ts') is None and r.get('filedAt') is None and r.get('publishedAt') is None: missing_ts+=1
   if str(kind).upper()=='BOARD_MEETING' or r.get('meeting_date'):
    meeting_missing_date += not bool(r.get('meeting_date'))
    meeting_missing_ts += not bool(r.get('ts') or r.get('event_ts'))
    meeting.append({'symbol':r.get('symbol'),'date':r.get('date'),'ts':r.get('ts'),'meeting_date':r.get('meeting_date'),'purpose':r.get('purpose'),'attachment':r.get('attachment')})
   if nm=='ep_earnings_merged.jsonl':
    upcoming=bool(r.get('isUpcoming')); result_counts[(mon,str(kind),str(upcoming))]+=1
    if r.get('event_ts') and not upcoming: actual_ts+=1
    if r.get('event_ts') and upcoming: upcoming_ts+=1
   cat=' '.join(str(r.get(k) or '') for k in ('category','subject','purpose')).lower()
   if nm=='announcements.jsonl' and any(w in cat for w in ('bonus','stock split','share split','face value','consolidation','rights issue')) and date[:7] in {f'2026-{i:02d}' for i in range(6,11)} and len(action_rows)<1000:
    action_rows.append({k:r.get(k) for k in ('symbol','date','ts','category','subject','purpose','attachment') if k in r})
   target_result=(nm=='ep_earnings_merged.jsonl' and date.startswith('2026-')) or ('result' in str(kind).lower() or r.get('is_results') or 'RESULT' in str(r.get('category','')).upper())
   if target_result and len(examples)<12:
    examples.append({k:r.get(k) for k in ['kind','source','symbol','date','filing_day','ts','event_ts','meeting_date','filedAt','publishedAt','category','purpose','attachment','quarter','period','isUpcoming','timing'] if k in r})
   schema_keys.update(r.keys())
 feeds[nm]={'sizeBytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'mtime':datetime.datetime.fromtimestamp(p.stat().st_mtime).isoformat(),'monthlyKindCounts':{f'{mo}|{kind}':n for (mo,kind),n in counts.items()},'totalRows':nrows,'jsonDecodeErrors':json_errors,'rowsWithoutRecognizedTimestamp':missing_ts,'boardMeetingRows':meeting,'boardMeetingRowsMissingMeetingDate':meeting_missing_date,'boardMeetingRowsMissingTimestamp':meeting_missing_ts,'resultCountsByMonthSourceUpcoming':{f'{mo}|{source}|upcoming={up}':n for (mo,source,up),n in result_counts.items()},'actualRowsWithEventTimestamp':actual_ts,'upcomingRowsWithEventTimestamp':upcoming_ts,'corporateActionCandidateRows':action_rows,'resultExamples':examples,'commonKeys':schema_keys.most_common(30)}
CA_PATH=ROOT/'design'/'data'/'S20_CA_FETCH_NSE_2026-10-04.json'
CA_REPORT=ROOT/'design'/'data'/'S20_CORP_ACTION_QUARANTINE_2026-10-04.json'
ca=json.load(open(CA_PATH,encoding='utf-8')); ca_report=json.load(open(CA_REPORT,encoding='utf-8'))
ca_dates=sorted(x.get('exDate','') for x in ca if x.get('exDate'))
ca_info={'path':str(CA_PATH.relative_to(ROOT)),'sha256':hashlib.sha256(CA_PATH.read_bytes()).hexdigest(),'bytes':CA_PATH.stat().st_size,'rows':len(ca),'exDateMin':ca_dates[0] if ca_dates else None,'exDateMax':ca_dates[-1] if ca_dates else None,'seriesCounts':dict(collections.Counter(x.get('series') for x in ca)),'rows':ca}
ca_old={'auditPath':str(CA_REPORT.relative_to(ROOT)),'sha256':hashlib.sha256(CA_REPORT.read_bytes()).hexdigest(),'generated':ca_report.get('generated'),'masterVerdict':ca_report.get('spot_verification',{}).get('verdict'),'fetchPanelOverlapEvents':ca_report.get('spot_verification',{}).get('fetch_panel_overlap_events'),'knownEpisodesDetected':ca_report.get('spot_verification',{}).get('known_episodes_detected_in_scan'),'knownEpisodesExplained':ca_report.get('spot_verification',{}).get('known_episodes_explained_by_fetch'),'adjustmentApplied':ca_report.get('adjustment_applied'),'quarantineApplied':ca_report.get('quarantine_applied'),'proxyEventsTotal':ca_report.get('quarantine',{}).get('events_total'),'proxyEventsLe45Pct':ca_report.get('quarantine',{}).get('events_le_45pct')}
result={'builtAtLocal':datetime.datetime.now().astimezone().isoformat(),'periods':months,'scope':'2026-06 through 2026-10 inclusive','canonicalBhavStore':{'path':str(BHAV.relative_to(ROOT.parent)),'selectedFilePattern':'sec_bhavdata_full_DDMMYYYY.csv (canonical loader prefers sec_ files on duplicate session dates)','files':len(manifest),'monthProfiles':{str(m):{'month':months[m],'files':x['sourceFiles'],'rows':x['rows'],'sessions':len(x['dates']),'firstSession':min(x['dates']) if x['dates'] else None,'lastSession':max(x['dates']) if x['dates'] else None,'uniqueSymbols':len(x['symbols']),'seriesRows':dict(x['series']),'missingFields':dict(x['missing']),'uniqueSymbolsBySeries':{k:len(v) for k,v in x['symbolsBySeries'].items()},'missingBySeries':dict(x['missingBySeries']),'badRows':x['badRows'],'duplicateSymbolSeriesKeys':x['dupeKeys'],'minRowsPerSession':min(x['dateRows'].values()) if x['dateRows'] else None,'maxRowsPerSession':max(x['dateRows'].values()) if x['dateRows'] else None} for m,x in agg.items()},'sourceFiles':manifest},'chartforgeParquet':parq,'feeds':feeds,'corporateActionAssessment':{'dedicatedPointInTimeActionsFeedFound':False,'priceAdjustmentColumnsFound':False,'statement':'No historical split/bonus adjustment source has yet been located. Treat OHLC/prev_close returns across corporate actions as unsafe pending a point-in-time actions table and price-scale validation.'}}
(OUT/'DATA_AUDIT.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
