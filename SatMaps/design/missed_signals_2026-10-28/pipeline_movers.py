import json, hashlib
from pathlib import Path
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
asof = pd.Timestamp('2026-10-27').date()
source = ROOT / 'chartforge' / 'data' / 'daily' / 'daily-2026.parquet'
# Prior-year parquet is included for symbols whose 2026 file begins with short coverage.
frames=[]
for year in (2025, 2026):
    p=ROOT/'chartforge'/'data'/'daily'/f'daily-{year}.parquet'
    frames.append(pq.read_table(p, columns=['symbol','series','date','open','high','low','close','prev_close','volume','turnover_lacs']).to_pandas())
df=pd.concat(frames, ignore_index=True)
df=df[(df.date<=asof) & df.series.isin(['EQ','BE','BZ'])].drop_duplicates(['symbol','date']).sort_values(['symbol','date']).reset_index(drop=True)
for col in ['volume','turnover_lacs']:
    df[col]=pd.to_numeric(df[col], errors='coerce')
df['turnover20_median_prior']=df.groupby('symbol').turnover_lacs.transform(lambda s:s.rolling(20,min_periods=20).median().shift(1))
df['volume20_mean_prior']=df.groupby('symbol').volume.transform(lambda s:s.rolling(20,min_periods=20).mean().shift(1))
df['volume20_median_prior']=df.groupby('symbol').volume.transform(lambda s:s.rolling(20,min_periods=20).median().shift(1))
df['volume50_mean_prior']=df.groupby('symbol').volume.transform(lambda s:s.rolling(50,min_periods=50).mean().shift(1))
etf_file=ROOT/'NSE_ETF_list.csv'
etf_symbols=set(pd.read_csv(etf_file,encoding='utf-8-sig')['Symbol'].astype(str).str.strip().str.upper())
day=df[(df.date==asof)&(~df.symbol.astype(str).str.strip().str.upper().isin(etf_symbols))].copy()
day['change_pct']=(day.close/day.prev_close-1)*100
day['volume_ratio_20d']=day.volume/day.volume20_mean_prior
day['volume_ratio_50d']=day.volume/day.volume50_mean_prior
day['turnover_cr']=day.turnover_lacs/100
day['turnover20_median_cr']=day.turnover20_median_prior/100
# Liquidity = trailing 20-session median >= Rs1Cr. Full surge cohort starts at +5%.
cohort=day[(day.change_pct>=5)&(day.turnover20_median_prior>=100)].copy().sort_values(['change_pct','turnover_lacs'],ascending=False)
archive=json.loads((ROOT/'SatMaps'/'design'/'data'/'candidate_archive'/'2026-10-26.json').read_text(encoding='utf-8'))
archive_buckets={s:[k for k in ('snipes','archetypes','in_play') if s in set(archive[k])] for s in archive['all']}
# Current official EP output records signal dates; 27-Oct event rows are kept separate from 26-Oct candidate archive.
ep=json.loads((ROOT/'SatMaps'/'web'/'public'/'data'/'ep.json').read_text(encoding='utf-8'))
ep_by_symbol={}
for e in ep.get('recent',[]):
    if e.get('d')=='2026-10-27': ep_by_symbol.setdefault(e.get('s'),[]).append(e)
ep26_path=OUT/'reconstruct_2026-10-26'/'ep.json'
ep26=json.loads(ep26_path.read_text(encoding='utf-8')) if ep26_path.exists() else {'recent':[]}
ep26_by_symbol={}
for e in ep26.get('recent',[]): ep26_by_symbol.setdefault(e.get('s'),[]).append(e)
records=[]
for _,r in cohort.iterrows():
    sym=r.symbol
    hist=df[(df.symbol==sym)&(df.date<=asof)].tail(21)
    records.append({
      'symbol':sym,'series':r.series,'change_pct':round(float(r.change_pct),2),
      'open':float(r.open),'high':float(r.high),'low':float(r.low),'close':float(r.close),
      'prev_close':float(r.prev_close),'volume':int(r.volume),
      'turnover_cr':round(float(r.turnover_cr),2),
      'volume20_mean_prior':round(float(r.volume20_mean_prior),2) if pd.notna(r.volume20_mean_prior) else None,
      'volume20_median_prior':round(float(r.volume20_median_prior),2) if pd.notna(r.volume20_median_prior) else None,
      'volume_ratio_50d':round(float(r.volume_ratio_50d),2) if pd.notna(r.volume_ratio_50d) else None,
      'volume_ratio_20d':round(float(r.volume_ratio_20d),2) if pd.notna(r.volume_ratio_20d) else None,
      'turnover20_median_cr':round(float(r.turnover20_median_cr),2),
      'candidate_26oct_buckets':archive_buckets.get(sym,[]),
      'in_26oct_candidate_archive':sym in archive_buckets,
      'ep_events_27oct':[{'type':e.get('type'),'shape':e.get('shape'),'gap_pct':e.get('gap'),'move_pct':e.get('move'),'rvol50':e.get('rvol'),'news_group':e.get('tag'),'news_quality':e.get('q'),'news_timing':e.get('timing'),'prior20_median_turnover_cr':e.get('turn')} for e in ep_by_symbol.get(sym,[])],
      'ep_candidates_asof_26oct':[{'event_date':e.get('d'),'type':e.get('type'),'shape':e.get('shape'),'move_pct':e.get('move'),'rvol50':e.get('rvol'),'state':e.get('state'),'age_sessions':e.get('age'),'actionable':e.get('actionable'),'delayed':e.get('delayed'),'news_group':e.get('tag'),'news_timing':e.get('timing'),'prior20_median_turnover_cr':e.get('turn')} for e in ep26_by_symbol.get(sym,[]) if e.get('actionable') or e.get('delayed') or e.get('d')=='2026-10-26'],
      'history_21bars':[{'date':str(x.date)[:10],'open':float(x.open),'high':float(x.high),'low':float(x.low),'close':float(x.close),'prev_close':float(x.prev_close) if pd.notna(x.prev_close) else None,'volume':int(x.volume),'turnover_lacs':float(x.turnover_lacs) if pd.notna(x.turnover_lacs) else None} for x in hist.itertuples()]
    })
# Verify top return computations independently against exchange bhavcopy's close/prev_close.
bhav=ROOT/'data'/'bhavcopy'/'sec_bhavdata_full_27102026.csv'
bh=pd.read_csv(bhav); bh.columns=[c.strip() for c in bh.columns]
bh['SERIES']=bh.SERIES.astype(str).str.strip(); bh['SYMBOL']=bh.SYMBOL.astype(str).str.strip(); bh=bh[bh.SERIES.isin(['EQ','BE','BZ'])].copy(); bh['exchange_change_pct']=(bh.CLOSE_PRICE/bh.PREV_CLOSE-1)*100
cross=[]
for rec in records[:30]:
    row=bh[bh.SYMBOL==rec['symbol']]
    if len(row): cross.append({'symbol':rec['symbol'],'chartforge_pct':rec['change_pct'],'exchange_pct':round(float(row.exchange_change_pct.iloc[0]),2),'match_0_01':abs(rec['change_pct']-float(row.exchange_change_pct.iloc[0]))<0.011})
summary={'as_of':'2026-10-27','source':'chartforge/data/daily/daily-2026.parquet + daily-2025.parquet','source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'etf_list':'NSE_ETF_list.csv','bhavcopy':str(bhav.relative_to(ROOT)),'bhavcopy_sha256':hashlib.sha256(bhav.read_bytes()).hexdigest(),'bhavcopy_rows':int(len(pd.read_csv(bhav))),'liquidity_rule':'trailing 20-session median turnover_lacs >= 100 (Rs1Cr), excluding current session','surge_rule':'daily close/prev_close >= +5%','cohort_count':len(records),'top30':records[:30],'full_cohort':records,'crosscheck_top30':cross,'crosscheck_all_match':len(cross)==30 and all(x['match_0_01'] for x in cross),'archive_26oct':{'counts':archive['counts'],'generated':archive['generated'],'semantics':'candidate membership archive; EP state reconstructed from build_ep as of 26-Oct in audit folder, same-day+future-dated news excluded'}}
(OUT/'pipeline_movers_2026-10-27.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'top30':[(x['symbol'],x['change_pct'],x['turnover_cr'],x['volume_ratio_20d'],x['candidate_26oct_buckets'],bool(x['ep_events_27oct'])) for x in records[:30]],'cohort_count':len(records),'crosscheck_all_match':summary['crosscheck_all_match'],'crosscheck':cross[:4]},ensure_ascii=False))


