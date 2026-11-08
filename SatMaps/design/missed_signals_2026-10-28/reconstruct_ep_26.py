import json, shutil, sys
from pathlib import Path
base=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(base/'web'/'tools'))
import build_ep
base=Path(__file__).resolve().parents[2]
out=Path(__file__).resolve().parent/'reconstruct_2026-10-26'
out.mkdir(parents=True,exist_ok=True)
for name in ('today_slice.json','edge.json'):
    shutil.copy2(base/'web'/'public'/'data'/name,out/name)
build_ep.OUT=str(out)
build_ep.SER=str(out/'ep_series')
cut='2026-10-26'
original_load=build_ep.load
build_ep.load=lambda: original_load().loc[lambda d:d.date.astype(str)<=cut].copy()
original_news=build_ep.news_days
def filtered_news():
    n=original_news()
    return {s:{d:v for d,v in days.items() if str(d)[:10]<=cut} for s,days in n.items()}
build_ep.news_days=filtered_news
build_ep.main()
print(f'RECONSTRUCTION_OUT={out}')

