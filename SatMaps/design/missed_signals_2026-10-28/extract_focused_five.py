import json, hashlib
from pathlib import Path
import pandas as pd
import pyarrow.parquet as pq
HERE=Path(__file__).resolve().parent
SAT=HERE.parents[1]
REPO=SAT.parent
SYMBOLS=['ACUTAAS','BBL','ONESOURCE','ATHERENERG','LTTS']
# Exchange bhavcopies provide the exact OHLCV/turnover rows used in the report.
def bhav(day):
 p=REPO/'data'/'bhavcopy'/f"sec_bhavdata_full_{pd.Timestamp(day).strftime('%d%m%Y')}.csv"
 d=pd.read_csv(p); d.columns=[c.strip() for c in d.columns]
 d['SYMBOL']=d.SYMBOL.astype(str).str.strip().str.upper(); d['SERIES']=d.SERIES.astype(str).str.strip()
 return p,d
p26,b26=bhav('2026-10-26'); p27,b27=bhav('2026-10-27')
# Canonical 20-session baselines from daily price store, strictly prior to each target date.
frames=[]
for y in (2025,2026):
 p=REPO/'chartforge'/'data'/'daily'/f'daily-{y}.parquet'
 frames.append(pq.read_table(p,columns=['symbol','series','date','open','high','low','close','prev_close','volume','turnover_lacs']).to_pandas())
daily=pd.concat(frames,ignore_index=True)
daily=daily[daily.series.isin(['EQ','BE','BZ'])].drop_duplicates(['symbol','date']).sort_values(['symbol','date'])
archive=json.loads((SAT/'design/data/candidate_archive/2026-10-26.json').read_text(encoding='utf-8'))
archive_sets={s:[k for k in ('snipes','archetypes','in_play') if s in set(archive[k])] for s in archive['all']}
features=json.loads((HERE/'reconstructed_26_features.json').read_text(encoding='utf-8'))['stocks']
ep26=json.loads((HERE/'reconstruct_2026-10-26/ep.json').read_text(encoding='utf-8'))
ar27=json.loads((SAT/'web/public/data/archetypes.json').read_text(encoding='utf-8'))
def load_jsonl(path):
 return [json.loads(line) for line in open(path,encoding='utf-8') if line.strip()]
dep26={x['s']:x for x in load_jsonl(HERE/'five_ep_diagnostics_26.jsonl')}
dep27={x['s']:x for x in load_jsonl(HERE/'five_ep_diagnostics_27.jsonl')}
ann=[]
for line in open(SAT/'design/data/feeds/announcements.jsonl',encoding='utf-8'):
 try: ann.append(json.loads(line))
 except: pass
merged=[]
for line in open(SAT/'design/data/feeds/ep_earnings_merged.jsonl',encoding='utf-8'):
 try: merged.append(json.loads(line))
 except: pass

def row_for(df,sym):
 r=df[(df.SYMBOL==sym)&df.SERIES.isin(['EQ','BE','BZ'])]
 if len(r)==0:return None
 return r.iloc[0]
def ret(r):
 return round((float(r.CLOSE_PRICE)/float(r.PREV_CLOSE)-1)*100,4) if r is not None and float(r.PREV_CLOSE)>0 else None
def raw(r):
 if r is None:return None
 return {k:(int(r[k]) if k in ('TTL_TRD_QNTY','NO_OF_TRADES','DELIV_QTY') and pd.notna(r[k]) else float(r[k]) if k in ('PREV_CLOSE','OPEN_PRICE','HIGH_PRICE','LOW_PRICE','CLOSE_PRICE','TURNOVER_LACS','DELIV_PER') and pd.notna(r[k]) else str(r[k]) if k in ('SERIES','DATE1') else None) for k in ['SERIES','DATE1','PREV_CLOSE','OPEN_PRICE','HIGH_PRICE','LOW_PRICE','CLOSE_PRICE','TTL_TRD_QNTY','TURNOVER_LACS','NO_OF_TRADES','DELIV_QTY','DELIV_PER']}

def prior_stats(sym,day):
 rows=daily[(daily.symbol==sym)&(daily.date<pd.Timestamp(day).date())].tail(20)
 return {'bars':len(rows),'volume20_mean':round(float(rows.volume.mean()),2) if len(rows)==20 else None,'turnover20_median_lacs':round(float(rows.turnover_lacs.median()),2) if len(rows)==20 else None,'turnover20_median_cr':round(float(rows.turnover_lacs.median()/100),2) if len(rows)==20 else None,'prior20_bars':[{'date':str(r.date),'open':float(r.open),'high':float(r.high),'low':float(r.low),'close':float(r.close),'volume':int(r.volume),'turnover_lacs':round(float(r.turnover_lacs),2)} for r in rows.itertuples()]}

cases=[]
for s in SYMBOLS:
 r26=row_for(b26,s); r27=row_for(b27,s)
 g=daily[daily.symbol==s]
 hist26=prior_stats(s,'2026-10-26'); hist27=prior_stats(s,'2026-10-27')
 c26={'open':r26.OPEN_PRICE,'high':r26.HIGH_PRICE,'low':r26.LOW_PRICE,'close':r26.CLOSE_PRICE,'volume':r26.TTL_TRD_QNTY} if r26 is not None else {}
 # 26 reconstructed EP records: event date <=26; retain current age/state/actionable/delayed for exact date.
 eprows=[{k:e.get(k) for k in ('s','d','type','shape','move','gap','rvol','tag','q','timing','turn','state','age','actionable','delayed')} for e in ep26.get('recent',[]) if e.get('s')==s]
 arows=[{k:x.get(k) for k in ('archetype','s','status','state','dayCount','anchors')} for x in ar27.get('candidates',[]) if x.get('s')==s]
 boards=[{'notice_date':x.get('date'),'notice_timestamp_ist':x.get('ts'),'meeting_date':x.get('meeting_date'),'purpose':x.get('purpose'),'subject':x.get('subject')} for x in ann if str(x.get('symbol','')).upper()==s and x.get('category')=='Board Meeting' and x.get('is_results') and str(x.get('meeting_date',''))>='2026-10-01']
 result_rows=[x for x in merged if x.get('symbol')==s and str(x.get('filing_day',''))<='2026-10-27' and not x.get('isUpcoming')]
 result_rows.sort(key=lambda x:(str(x.get('filing_day','')),str(x.get('nse_filed_at',''))))
 latest=result_rows[-1] if result_rows else None
 # filing information states when results became available; a prior-day close cutoff is explicit.
 filing={k:latest.get(k) for k in ('filing_day','nse_filed_at','timing','nse_category','quarter_label','source','quality')} if latest else None
 filed_at=filing.get('nse_filed_at') if filing else None
 available_by26=bool(filing and (filing['filing_day']<'2026-10-26' or (filing['filing_day']=='2026-10-26' and (filing['nse_filed_at'] or '')<='2026-10-26T15:30:00')))
 f=features.get(s)
 cases.append({'symbol':s,'resolved_user_alias':'ATHERENG→ATHERENERG' if s=='ATHERENERG' else None,'series_26':r26.SERIES if r26 is not None else None,'series_27':r27.SERIES if r27 is not None else None,'daily_change_pct_26':ret(r26),'daily_change_pct_27':ret(r27),'exchange_bhavcopy_26':raw(r26),'exchange_bhavcopy_27':raw(r27),'turnover_cr_27':round(float(r27.TURNOVER_LACS)/100,2) if r27 is not None else None,'volume_ratio20_26':round(float(r26.TTL_TRD_QNTY)/hist26['volume20_mean'],2) if r26 is not None and hist26['volume20_mean'] else None,'volume_ratio20_27':round(float(r27.TTL_TRD_QNTY)/hist27['volume20_mean'],2) if r27 is not None and hist27['volume20_mean'] else None,'prior20_asof26':hist26,'prior20_asof27':hist27,'archive_26_candidate_buckets':archive_sets.get(s,[]),'archive_26_member':s in archive_sets,'ep_reconstruction_asof26':eprows,'reconstructed_features_asof26':f,'current_code_archetype_asof27_only':arows,'canonical_dep_diagnostic_asof26':dep26.get(s),'canonical_dep_diagnostic_asof27':dep27.get(s),'latest_results_filing':filing,'latest_results_available_by_26_close':available_by26,'prior_results_board_meeting_notices':boards})
# Alias check is a source membership fact, not a guessed mapping.
alias_check={'ATHERENG_present_in_27_exchange_bhavcopy':row_for(b27,'ATHERENG') is not None,'ATHERENERG_present_in_27_exchange_bhavcopy':row_for(b27,'ATHERENERG') is not None}
inputs=[p26,p27,SAT/'design/data/candidate_archive/2026-10-26.json',HERE/'reconstructed_26_features.json',HERE/'reconstruct_2026-10-26/ep.json',HERE/'five_ep_diagnostics_26.jsonl',HERE/'five_ep_diagnostics_27.jsonl',SAT/'web/public/data/archetypes.json',SAT/'design/data/feeds/announcements.jsonl',SAT/'design/data/feeds/ep_earnings_merged.jsonl']
out={'asof_comparison':'2026-10-26→2026-10-27','series_scope':'EQ/BE/BZ mainboard only; each case exact symbol is validated against exchange bhavcopy','volume_ratio_27':'27-Oct volume / mean volume in the 20 immediately prior daily bars; turnover baseline is median prior20 turnover_lacs / 100','news_cutoff':'27-Oct result timestamp compared with 26-Oct 15:30 IST close; filing before that close is known by prior close','archetype_caveat':'Only current 27-Oct archetypes.json is available here; it is not an archived or reconstructed 26-Oct archetype snapshot.','archive_caveat':'26-Oct candidate archive preserves bucket membership, not exclusions or actionable state.','alias_check':alias_check,'archive_counts':archive['counts'],'input_sha256':{str(x.relative_to(REPO)):hashlib.sha256(x.read_bytes()).hexdigest() for x in inputs},'cases':cases}
(HERE/'focused_five_cases.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'alias_check':alias_check,'cases':[{k:c[k] for k in ('symbol','daily_change_pct_26','daily_change_pct_27','archive_26_candidate_buckets','volume_ratio20_27','latest_results_filing','latest_results_available_by_26_close','current_code_archetype_asof27_only')} for c in cases]},ensure_ascii=False))

