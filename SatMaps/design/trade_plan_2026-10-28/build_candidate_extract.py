"""Read-only as-of-2026-10-27 candidate extraction for the next NSE session."""
import csv, hashlib, json
from pathlib import Path
import pandas as pd
import pyarrow.parquet as pq

HERE=Path(__file__).resolve().parent
SAT=HERE.parents[1]
REPO=SAT.parent
ASOF='2026-10-27'; NEXT='2026-10-28'; ASOF_DATE=pd.Timestamp(ASOF).date()
PUB=SAT/'web/public/data'

def loadj(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

def clean(v):
 if pd.isna(v):return None
 if hasattr(v,'item'):return v.item()
 return v

# Freeze current artifact/source set before derivations.
files={
 'archetypes':PUB/'archetypes.json','features':PUB/'features.json','in_play':PUB/'in_play.json',
 'setups':PUB/'setups.json','rs_quality':PUB/'rs_quality.json','today_slice':PUB/'today_slice.json',
 'event_guard':PUB/'event_guard.json','freshness':PUB/'freshness.json',
 'bhavcopy27':REPO/'data/bhavcopy/sec_bhavdata_full_27102026.csv',
 'prices2025':REPO/'chartforge/data/daily/daily-2025.parquet','prices2026':REPO/'chartforge/data/daily/daily-2026.parquet',
 'surveillance':SAT/'design/data/surveillance_asm_esm.json',
 'announcements':SAT/'design/data/feeds/announcements.jsonl','merged_results':SAT/'design/data/feeds/ep_earnings_merged.jsonl',
 'circuits_stale':REPO/'data/finstack/circuits.json','etf_list':REPO/'NSE_ETF_list.csv',
}
A={k:loadj(v) for k,v in files.items() if v.suffix=='.json'}
# The daily parquet is local and date-filtered; this script never fetches data or writes production outputs.
cols=['symbol','series','date','open','high','low','close','prev_close','volume','turnover_lacs','trades','delivery_qty','delivery_pct']
D=pd.concat([pq.read_table(files[k],columns=cols).to_pandas() for k in ('prices2025','prices2026')],ignore_index=True)
D=D[(D.date<=ASOF_DATE)&D.series.isin(['EQ','BE','BZ'])].drop_duplicates(['symbol','date']).sort_values(['symbol','date']).reset_index(drop=True)
D['symbol']=D.symbol.astype(str).str.strip().str.upper()
D['series']=D.series.astype(str).str.strip().str.upper()
etfs=set(pd.read_csv(files['etf_list'],encoding='utf-8-sig')['Symbol'].astype(str).str.strip().str.upper())
# Exchange session file is authoritative for actual 27-Oct bar/series/traded volume/turnover.
B=pd.read_csv(files['bhavcopy27']); B.columns=[x.strip() for x in B.columns]
B['SYMBOL']=B.SYMBOL.astype(str).str.strip().str.upper(); B['SERIES']=B.SERIES.astype(str).str.strip().str.upper()
B=B[B.SERIES.isin(['EQ','BE','BZ'])].copy()
arch=A['archetypes']; feat=A['features']; ip=A['in_play']; setups=A['setups']; rq=A['rs_quality']; today=A['today_slice']; surv=A['surveillance']; fresh=A['freshness']
# Exact event records from the saved 27-Oct feeds, no API calls.
ann=[]
for line in open(files['announcements'],encoding='utf-8'):
 try: ann.append(json.loads(line))
 except Exception: pass
merged=[]
for line in open(files['merged_results'],encoding='utf-8'):
 try: merged.append(json.loads(line))
 except Exception: pass

# Candidate union: native trigger-ready dEP/U&R rows, specified next-session names,
# high-ranked after-close result names, and all five already-run continuation cases.
selected={}
def add(s,tag):
 s=str(s or '').strip().upper()
 if not s:return
 selected.setdefault(s,set()).add(tag)
for c in arch.get('candidates',[]):
 if c.get('status')=='TRIGGER_READY' and c.get('archetype') in ('dEP','UR_PULLBACK'):add(c.get('s'),'engine_trigger_ready_'+c.get('archetype'))
for s in ('GICRE','NATCOPHARM','BHARTIHEXA','SPECTRUM','HINDPETRO','CHOICEIN'):add(s,'explicit_early_accumulation_watch')
for s in ('DRREDDY','GANDHAR','LTTS','ATHERENERG'):add(s,'parent_focus')
for s in ('ACUTAAS','BBL','ONESOURCE','ATHERENERG','LTTS'):add(s,'27oct_continuation_case')
for s in ('EMKAY','PVRINOX','UNITDSPR','HINDUNILVR','TVSMOTOR'):add(s,'28oct_earnings_early_watch')
# Top five names already in official in_play order with results filed after 27-Oct close.
post=[]
for x in ip.get('rows',[]):
 s=x.get('s'); e=[z for z in merged if z.get('symbol')==s and z.get('filing_day')==ASOF and not z.get('isUpcoming') and ((z.get('timing')=='After') or (z.get('nse_filed_at') or '')>=ASOF+'T15:30')]
 if e:post.append((x,e))
for x,e in post[:5]:add(x.get('s'),'after_close_results_top_inplay')
# Up to five upcoming 28-Oct results candidates with observable compression/participation evidence.
events28=[x for x in ip.get('eventsAhead',[]) if x.get('meetingDate')==NEXT]
fp_cache={}
def footprint(s):
 if s not in fp_cache:
  p=PUB/'footprint'/f'{s}.json';fp_cache[s]=loadj(p) if p.exists() else None
 return fp_cache[s]
def has_early(s):
 f=feat.get('stocks',{}).get(s,{})
 fp=footprint(s) or {}
 return bool(f.get('pocketPivot') is True or f.get('nr7') is True or f.get('insideDay') is True or (f.get('sas10') or 0)>=1 or fp.get('latest')=='ACCUMULATION')
for ev in sorted([x for x in events28 if has_early(x.get('s',''))],key=lambda x:(-(x.get('medTurnCr') or 0),x.get('s','')))[:5]:add(ev.get('s'),'28oct_results_with_compression_or_accumulation')
# Include fresh-after-close result names surfaced by official in_play score, preserving the source order.

# Canonical date checks from artifacts and raw bar.
bar_date=sorted(B.DATE1.astype(str).unique())[-1] if 'DATE1' in B else None
core_asofs={
 'archetypes':arch.get('_meta',{}).get('as_of'),'features':feat.get('_meta',{}).get('as_of'),
 'in_play':ip.get('meta',{}).get('session'),'setups':setups.get('session'),
 'rs_quality':rq.get('meta',{}).get('session'),'today_slice':today.get('session') or today.get('_meta',{}).get('as_of'),
 'surveillance':surv.get('asof'),'bhavcopy27_date_rows':sorted(B.DATE1.astype(str).unique())[-1] if 'DATE1' in B else None,
 'next_session_from_in_play':ip.get('meta',{}).get('nextSession')}
# Maps.
arch_by={}
for x in arch.get('candidates',[]):arch_by.setdefault(x.get('s'),[]).append(x)
today_by={x.get('s'):x for x in today.get('rows',[])}
bar_by={x['SYMBOL']:x for _,x in B.iterrows()}
board_by={}
for x in ann:
 if x.get('category')=='Board Meeting' and x.get('symbol'):
  board_by.setdefault(str(x['symbol']).upper(),[]).append(x)

def latest_result(s):
 rows=[x for x in merged if x.get('symbol')==s and str(x.get('filing_day') or '')<=ASOF and not x.get('isUpcoming')]
 rows.sort(key=lambda x:(str(x.get('filing_day') or ''),str(x.get('nse_filed_at') or ''),str(x.get('event_ts') or '')))
 return rows[-1] if rows else None

def select_board(s, meeting=None):
 rows=board_by.get(s,[])
 if meeting:
  rows=[x for x in rows if x.get('meeting_date')==meeting]
 else:
  rows=[x for x in rows if str(x.get('date') or '')<=ASOF]
 rows.sort(key=lambda x:(str(x.get('date') or ''),str(x.get('ts') or '')))
 return rows[-1] if rows else None

def nearest_high(g,px):
 above=g[g.high>px]
 if above.empty:return None
 ix=above.high.idxmin();r=above.loc[ix]
 return {'price':round(float(r.high),2),'date':str(r.date)}
def max_high(g):
 ix=g.high.idxmax();r=g.loc[ix];return {'price':round(float(r.high),2),'date':str(r.date)} if len(g) else None
def min_low(g):
 ix=g.low.idxmin();r=g.loc[ix];return {'price':round(float(r.low),2),'date':str(r.date)} if len(g) else None

def candidate_payload(s):
 g=D[D.symbol==s].sort_values('date').tail(64).copy()
 b=bar_by.get(s); fe=feat.get('stocks',{}).get(s); st=setups.get('stocks',{}).get(s); rquality=rq.get('stocks',{}).get(s); t=today_by.get(s)
 fp=footprint(s); arts=arch_by.get(s,[])
 hist=g[g.date<ASOF_DATE]; current=g[g.date==ASOF_DATE]
 if b is None:
  return {'symbol':s,'sourceGroups':sorted(selected[s]),'missing':['no EQ/BE/BZ row in 27-Oct bhavcopy']}
 px=float(b.CLOSE_PRICE); high=float(b.HIGH_PRICE); low=float(b.LOW_PRICE); op=float(b.OPEN_PRICE)
 h20=hist.tail(20);h63=hist.tail(63)
 prev20vol=float(h20.volume.mean()) if len(h20)==20 else None
 med20=float(h20.turnover_lacs.median()/100) if len(h20)==20 else None
 adr20=float((h20.high-h20.low).mean()) if len(h20)==20 else None
 ema10=float(g.close.ewm(span=10,adjust=False).mean().iloc[-1]) if len(g)>=10 else None
 ema21=float(g.close.ewm(span=21,adjust=False).mean().iloc[-1]) if len(g)>=21 else None
 dcr=(px-low)/(high-low) if high>low else None
 # prefer the active engine's explicit trigger/stop; otherwise preserve setups plan fields only.
 actives=sorted(arts,key=lambda x:(x.get('status')!='TRIGGER_READY',x.get('status') not in ('STALK','WATCH'),x.get('dayCount',999)))
 main=actives[0] if actives else None
 setup_plan=(st or {}).get('plan') or {}
 trigger=(main or {}).get('trigger') or {}
 stop=(main or {}).get('stop') or {}
 trigger_px=trigger.get('price')
 stop_px=stop.get('price')
 plan_source='archetypes' if trigger_px is not None else None
 if trigger_px is None and setup_plan.get('pivot') is not None:
  trigger_px=setup_plan.get('pivot');stop_px=setup_plan.get('stop');plan_source='setups'
 entry=trigger_px if trigger_px is not None else None
 if trigger_px is None:trigger_pos='no engine trigger'
 elif abs(px-float(trigger_px))<0.005:trigger_pos='at trigger at 27-Oct close; do not treat as a fresh next-session entry'
 elif px>float(trigger_px):trigger_pos='above trigger at 27-Oct close; already passed, not a fresh next-session entry'
 else:trigger_pos='below trigger at 27-Oct close; future level remains untriggered'
 gap_adr=(float(trigger_px)-px)/adr20 if trigger_px is not None and adr20 else None
 feature_adr_points=(px*float(fe.get('adrPct'))/100) if trigger_px is not None and fe and fe.get('adrPct') else None
 gap_adr_feature=(float(trigger_px)-px)/feature_adr_points if feature_adr_points else None
 risk=(float(trigger_px)-float(stop_px)) if trigger_px is not None and stop_px is not None else None
 riskpct=100*risk/float(trigger_px) if risk is not None and trigger_px else None
 officialR=(main or {}).get('R')
 nearest20=nearest_high(h20,px) if len(h20) else None; nearest63=nearest_high(h63,px) if len(h63) else None
 higher20_trigger=nearest_high(h20,float(trigger_px)) if len(h20) and trigger_px is not None else None
 higher63_trigger=nearest_high(h63,float(trigger_px)) if len(h63) and trigger_px is not None else None
 nearest_trigger=min([z for z in (higher20_trigger,higher63_trigger) if z],key=lambda z:z['price']) if higher20_trigger or higher63_trigger else None
 supplyR=(nearest_trigger['price']-float(trigger_px))/risk if nearest_trigger and trigger_px is not None and risk and risk>0 else None
 supplyR_pct=((nearest_trigger['price']/float(trigger_px)-1)/(risk/float(trigger_px))) if nearest_trigger and trigger_px is not None and risk and risk>0 else None
 target_engine=setup_plan.get('target') if plan_source=='setups' else None
 # Events and known trading restrictions.
 events=[x for x in events28 if x.get('s')==s]
 result=latest_result(s)
 future=select_board(s,NEXT)
 board=future or select_board(s)
 surv_match={k:{'stage':surv.get('stages',{}).get(k,{}).get(s),'stageNum':surv.get('stageNum',{}).get(k,{}).get(s),'code':surv.get('survCode',{}).get(k,{}).get(s)} for k,ls in surv.get('lists',{}).items() if s in set(ls)}
 if not surv_match:surv_match={}
 cir=loadj(files['circuits_stale'])
 stale_circuit={}
 for key in ('upper_circuits','lower_circuits'):
  match=[x for x in cir.get(key,[]) if x.get('symbol')==s]
  if match:stale_circuit[key]=match
 listed=bool((t or {}).get('ipo')) if t is not None else bool(st.get('ipo',False))
 ipo_id=((t or {}).get('id') or {})
 ipo_check={'todaySliceIpoFlag':(t or {}).get('ipo'),'todaySliceIdentityFlag':ipo_id.get('ipo'),'ipoOrigin':ipo_id.get('ipoOrigin'),'ipoIdentity':ipo_id.get('ipoIdentity'),'listedDate':(t or {}).get('listed'),'setupsIpoFlag':(st or {}).get('ipo'),'flagsDisagree':bool(t is not None and st is not None and bool((t or {}).get('ipo'))!=bool((st or {}).get('ipo')))}
 missing=[]
 if fe is None:missing.append('features row')
 if rquality is None:missing.append('rs_quality row')
 if fp is None:missing.append('per-symbol footprint file')
 if len(h20)<20:missing.append('full prior20 bars')
 if len(h63)<63:missing.append('full prior63 bars')
 if pd.to_datetime(surv.get('asof'),errors='coerce').date()!=ASOF_DATE:missing.append('surveillance not as-of session')
 if not result:missing.append('result/event filing timestamp')
 # Verify current chartforge close/volume against NSE bhavcopy; keep mismatch explicit.
 cg=current.iloc[-1] if len(current) else None
 ch_close=round(float(cg.close),4) if cg is not None else None
 bh_close=round(px,4)
 chart_match=ch_close==bh_close if ch_close is not None else False
 return {
  'symbol':s,'sourceGroups':sorted(selected[s]),'series':str(b.SERIES),'listedIPOFlag':listed,'ipoIdentityCheck':ipo_check,
  'asof':'2026-10-27','currentBar':{'date':ASOF,'open':op,'high':high,'low':low,'close':px,'volume':int(b.TTL_TRD_QNTY),'turnover_lacs':float(b.TURNOVER_LACS),'trades':int(b.NO_OF_TRADES) if pd.notna(b.NO_OF_TRADES) else None},
  'prior20':{'count':len(h20),'meanVolume':prev20vol,'medianTurnoverCr':med20,'adrPoints':adr20,'highestHigh':max_high(h20),'lowestLow':min_low(h20),'nearestHigherHigh':nearest20},
  'prior63':{'count':len(h63),'highestHigh':max_high(h63),'lowestLow':min_low(h63),'nearestHigherHigh':nearest63},
  'volumeRatio20':float(b.TTL_TRD_QNTY)/prev20vol if prev20vol else None,
  'dcr27':dcr,'indicators':{'adrPct_feature':fe.get('adrPct') if fe else None,'pocketPivot':fe.get('pocketPivot') if fe else None,'pocketPivot20':fe.get('pocketPivot20') if fe else None,'nr7':fe.get('nr7') if fe else None,'insideDay':fe.get('insideDay') if fe else None,'sas10':fe.get('sas10') if fe else None,'rs63':(rquality or {}).get('rs63'),'rs21':(rquality or {}).get('rs21'),'rs5':(rquality or {}).get('rs5'),'rsState':(rquality or {}).get('state'),'rsWhy':(rquality or {}).get('why'),'support20Low':min_low(h20),'support63Low':min_low(h63),'ema10':ema10,'ema21':ema21},
  'footprint':{'asof':fp.get('session'),'class':fp.get('latest'),'dvz':fp.get('dvz'),'ls':fp.get('ls'),'svz':fp.get('svz'),'dcr':fp.get('dcr')} if fp else None,
  'archetypeRows':[{'archetype':x.get('archetype'),'status':x.get('status'),'state':x.get('state'),'dayCount':x.get('dayCount'),'trigger':x.get('trigger'),'stop':x.get('stop'),'R':x.get('R'),'riskPct':x.get('riskPct'),'firstSupplyR':x.get('firstSupplyR'),'invalidations':x.get('invalidations'),'anchors':x.get('anchors')} for x in arts],
  'currentStatusAsOf27':main.get('status') if main else None,'triggerPositionAsOf27':trigger_pos,'enginePlanSource':plan_source,
  'engineTrigger':trigger_px,'engineStop':stop_px,'enginePlanTargetIfSetups':target_engine,'engineFirstSupplyR':(main or {}).get('firstSupplyR'),
  'derivedChecks':{'triggerMinusStopPoints':risk,'riskPctFromTrigger':riskpct,'officialR':officialR,'riskMatchesOfficialR':abs(risk-float(officialR))<0.02 if risk is not None and officialR is not None else None,'signedTriggerDistanceAdr':gap_adr,'adrPointsFromFeature':feature_adr_points,'triggerDistanceAdrFromFeatureADR':gap_adr_feature,'triggerDistanceAdrMethodsAgree':abs(gap_adr-gap_adr_feature)<0.15 if gap_adr is not None and gap_adr_feature is not None else None,'nearestPriorHigherHighAboveClose':min([z for z in (nearest20,nearest63) if z],key=lambda z:z['price']) if nearest20 or nearest63 else None,'nearestPriorHigherHighAboveEngineTrigger':nearest_trigger,'nearestHigherHighRFromEngineTrigger':supplyR,'nearestHigherHighRPercentRoute':supplyR_pct,'nearestHigherHighRMethodsAgree':abs(supplyR-supplyR_pct)<0.001 if supplyR is not None and supplyR_pct is not None else None},
  'setupSummary':{'bucket':(st or {}).get('bucket'),'owner':(st or {}).get('owner'),'tags':(st or {}).get('tags'),'plan':setup_plan,'status':(st or {}).get('status')},
  'inPlay':next((x for x in ip.get('rows',[]) if x.get('s')==s),None),'upcomingEvents':events,'latestResultsFiling':result,'scheduledBoardMeeting':board,
  'surveillance27':surv_match or None,'staleCircuitFileMembership':{'source_timestamp':cir.get('timestamp'),'rows':stale_circuit or None},
  'sourceCrosscheck':{'chartforgeClose':ch_close,'bhavcopyClose':bh_close,'closeMatches':chart_match,'setupsPx':(st or {}).get('px'),'setupsPxMatchesBhavcopy':abs(float(st['px'])-px)<0.011 if st and st.get('px') is not None else None},
  'missingFields':missing
 }, g

records=[]; bars=[]; missing_symbol_rows=[]
for s in sorted(selected):
 rec,g=candidate_payload(s);records.append(rec)
 for r in g.itertuples():
  bars.append({'symbol':s,'date':str(r.date),'series':r.series,'open':r.open,'high':r.high,'low':r.low,'close':r.close,'prev_close':r.prev_close,'volume':r.volume,'turnover_lacs':r.turnover_lacs,'trades':r.trades,'delivery_qty':r.delivery_qty,'delivery_pct':r.delivery_pct,'is_asof_session':str(r.date)==ASOF})

hashes={k:{'path':str(p.relative_to(REPO)) if REPO in p.parents else str(p.relative_to(SAT)),'sha256':sha(p),'bytes':p.stat().st_size,'mtime':pd.Timestamp(p.stat().st_mtime,unit='s',tz='UTC').tz_convert('Asia/Kolkata').isoformat()} for k,p in files.items() if p.exists()}
# Footprint files are separate per-symbol inputs.
fp_hashes={r['symbol']:{'path':f'web/public/data/footprint/{r["symbol"]}.json','sha256':sha(PUB/'footprint'/f'{r["symbol"]}.json')} for r in records if (PUB/'footprint'/f'{r["symbol"]}.json').exists()}
manifest={'session_asof':ASOF,'planned_next_session':NEXT,'core_asofs':core_asofs,'freshnessSources':{k:{'as_of':v.get('as_of'),'status':v.get('status'),'warning':v.get('warning')} for k,v in fresh.get('sources',{}).items()},'surveillanceFetchedAt':surv.get('fetched_at'),'surveillanceAsOf':surv.get('asof'),'circuitSnapshotTimestamp':loadj(files['circuits_stale']).get('timestamp'),'inputs':hashes,'candidateFootprints':fp_hashes,'candidateCount':len(records),'selectionRules':['all 27-Oct TRIGGER_READY dEP and UR_PULLBACK engine rows','explicit parent additions: GICRE, NATCOPHARM, BHARTIHEXA, SPECTRUM, HINDPETRO, CHOICEIN','parent focus and five continuation cases','five explicit 28-Oct results early-event watches','top five official in_play rows with 27-Oct after-close results','up to five 28-Oct board-meeting candidates with visible pocket-pivot/NR7/inside/SAS10/accumulation evidence'],'selectionDoesNotRankCandidates':'Union of provenance groups only; no new weighted score or trade recommendation.'}
coverage={'candidateCount':len(records),'exactBhavcopyRows':sum(r['sourceCrosscheck']['closeMatches'] is True for r in records),'featuresRows':sum('features row' not in r['missingFields'] for r in records),'rsQualityRows':sum('rs_quality row' not in r['missingFields'] for r in records),'footprintRows':sum(r['footprint'] is not None for r in records),'engineTriggerAndStopRows':sum(r['engineTrigger'] is not None and r['engineStop'] is not None for r in records),'officialRChecksPass':sum(r['derivedChecks']['riskMatchesOfficialR'] is True for r in records),'officialRChecksMismatch':sum(r['derivedChecks']['riskMatchesOfficialR'] is False for r in records),'gapAdrDoubleChecksPass':sum(r['derivedChecks']['triggerDistanceAdrMethodsAgree'] is True for r in records),'gapAdrDoubleChecksMismatch':sum(r['derivedChecks']['triggerDistanceAdrMethodsAgree'] is False for r in records),'nearestSupplyRDoubleChecksPass':sum(r['derivedChecks']['nearestHigherHighRMethodsAgree'] is True for r in records),'nearestHighAboveTriggerAvailable':sum(r['derivedChecks']['nearestPriorHigherHighAboveEngineTrigger'] is not None for r in records),'afterCloseResultsRows':sum(bool(r['latestResultsFiling'] and r['latestResultsFiling'].get('filing_day')==ASOF and ((r['latestResultsFiling'].get('timing')=='After') or (r['latestResultsFiling'].get('nse_filed_at') or '')>=ASOF+'T15:30')) for r in records),'surveillanceAsOf':surv.get('asof'),'circuitLimitStatus':'Unavailable for 27-Oct; local circuits.json timestamp is 2026-10-05 and is recorded only as stale context.'}
out={'title':'Next NSE session candidate extraction','asOf':ASOF,'plannedSession':NEXT,'coverage':coverage,'sourceManifest':manifest,'candidates':records,'supportingBarCount':len(bars),'safetyNotes':['Read-only extraction; no refresh, APIs, notifications, or order/trade actions.','A trigger at/below the 27-Oct close is marked as already met/passed, not a fresh next-session entry.','No target, probability, or new signal is inferred. A blank means source missing/not computable.','Circuits file is dated 2026-10-05 and is not treated as current 27-Oct status; current ASM/ESM/GSM list is dated 27-Oct.']}
(HERE/'candidate_extraction.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,default=lambda x:clean(x)),encoding='utf-8')
with open(HERE/'candidate_extraction.csv','w',encoding='utf-8-sig',newline='') as f:
 fields=['symbol','sourceGroups','series','currentBar.date','currentBar.close','currentBar.high','currentBar.low','currentBar.volume','currentBar.turnover_lacs','volumeRatio20','dcr27','indicators.ema10','indicators.ema21','indicators.pocketPivot','indicators.nr7','indicators.insideDay','indicators.sas10','footprint.class','footprint.dvz','footprint.ls','currentStatusAsOf27','triggerPositionAsOf27','engineTrigger','engineStop','engineFirstSupplyR','derivedChecks.signedTriggerDistanceAdr','derivedChecks.nearestPriorHigherHighAboveClose','derivedChecks.nearestPriorHigherHighAboveEngineTrigger','derivedChecks.nearestHigherHighRFromEngineTrigger','derivedChecks.triggerDistanceAdrFromFeatureADR','derivedChecks.triggerDistanceAdrMethodsAgree','derivedChecks.nearestHigherHighRPercentRoute','derivedChecks.nearestHigherHighRMethodsAgree','latestResultsFiling.filing_day','latestResultsFiling.nse_filed_at','scheduledBoardMeeting.meeting_date','surveillance27','missingFields']
 w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader()
 for r in records:
  row={k:r.get(k) for k in fields}; row['sourceGroups']=';'.join(r['sourceGroups']); row['surveillance27']=json.dumps(r['surveillance27'],ensure_ascii=False);row['missingFields']=';'.join(r['missingFields']);
  for prefix in ('currentBar','indicators','footprint','derivedChecks','latestResultsFiling','scheduledBoardMeeting'):
   for field in list(row):
    if field.startswith(prefix+'.'):row[field]=r.get(prefix,{}).get(field.split('.',1)[1]) if r.get(prefix) else None
  w.writerow(row)
with open(HERE/'supporting_bars.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(bars[0]) if bars else ['symbol','date']);w.writeheader();w.writerows(bars)
print(json.dumps({'candidate_count':len(records),'groups':{k:sum(k in r['sourceGroups'] for r in records) for k in sorted({g for r in records for g in r['sourceGroups']})},'trigger_ready':[(r['symbol'],r['currentStatusAsOf27'],r['triggerPositionAsOf27'],r['engineTrigger'],r['engineStop']) for r in records if r['currentStatusAsOf27']=='TRIGGER_READY'],'missing_row_count':sum(bool(r['missingFields']) for r in records),'wrong_close_count':sum(r['sourceCrosscheck']['closeMatches'] is False for r in records),'supporting_bars':len(bars)},ensure_ascii=False))
