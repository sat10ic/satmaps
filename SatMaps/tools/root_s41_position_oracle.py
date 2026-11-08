"""Read-only S41 numerical oracle; independent EMA/TR/ATR/week/state formulas.

Attribution-ID: attr-satmaps-root-s41-cold-review-20261003-001
The canonical CSV reader is reused, not the production indicator functions.
"""
import datetime as dt
import json
import math
import sys
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build_theme_matrix as B

artifact = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "views/staging/s41_theme_cohort_20261003_luna01.html"
html = artifact.read_text(encoding="utf-8")
prefix = "window.DATA = "
payload, _ = json.JSONDecoder().raw_decode(html[html.index(prefix) + len(prefix):])
asof = dt.date.fromisoformat(payload["themePositionMap"]["session"])
_, series = B.load_canonical_data(253)


def volatility(bars):
    if len(bars) < 15:
        return None
    tr = [max(b[2]-b[3], abs(b[2]-a[4]), abs(b[3]-a[4])) for a, b in zip(bars, bars[1:])]
    result = math.fsum(tr[:14]) / 14
    for value in tr[14:]:
        result += (value - result) / 14
    return result


def coordinates(s):
    bars = []
    for i, day in enumerate(s.get("dates", [])):
        if day > asof:
            continue
        o,h,l,c = (s[key][i] for key in ("opens","highs","lows","closes"))
        if c is None or h is None or l is None:
            continue
        o = c if o is None or o <= 0 else o
        bars.append([day,o,h,l,c])
    valid = bool(bars) and len({b[0] for b in bars}) == len(bars)
    valid = valid and all(all(math.isfinite(x) and x > 0 for x in b[1:]) and b[2] >= max(b[1], b[3], b[4]) and b[3] <= min(b[1], b[2], b[4]) for b in bars)
    if not valid:
        return None, None
    ema = bars[0][4]
    for b in bars[1:]:
        ema += (b[4]-ema)/11
    atr = volatility(bars)
    daily = (bars[-1][4]-ema)/atr if len(bars)>=21 and atr is not None and atr>0 else None
    weeks = {}
    for b in bars:
        monday = b[0]-dt.timedelta(days=b[0].weekday())
        if monday+dt.timedelta(days=6) >= asof:
            continue
        if monday not in weeks:
            weeks[monday]=[monday,b[1],b[2],b[3],b[4]]
        else:
            w=weeks[monday]; w[2]=max(w[2],b[2]); w[3]=min(w[3],b[3]); w[4]=b[4]
    weekly_bars=list(weeks.values())
    continuous=all(b[0]-a[0]==dt.timedelta(days=7) for a,b in zip(weekly_bars,weekly_bars[1:]))
    weekly=None
    if len(weekly_bars)>=15 and continuous:
        watr=volatility(weekly_bars)
        if watr is not None and watr>0:
            mean=math.fsum(b[4] for b in weekly_bars[-10:])/10
            weekly=(weekly_bars[-1][4]-mean)/watr
    return daily,weekly


errors=[]
checked={"daily":0,"weekly":0,"unavailable":0,"states":0}
for symbol, p in payload["themePositionMap"]["bySymbol"].items():
    d,w=coordinates(series.get(symbol,{}))
    for key,expected in (("daily",d),("weekly",w)):
        actual=p[key].get("distanceAtrExact",p[key]["distanceAtr"])
        if expected is None:
            checked["unavailable"]+=1
            if actual is not None: errors.append((symbol,key,actual,expected))
        else:
            checked[key]+=1
            if actual is None or not math.isclose(actual,expected,rel_tol=1e-10,abs_tol=1e-10): errors.append((symbol,key,actual,expected))
    state="unavailable"
    if d is not None and w is not None:
        daily="below" if d < -0.5 else "near" if d <= 1 else "above"
        state="below_weekly_average" if w < 0 else daily+"_daily_"+("within_weekly" if w<=4 else "above_weekly")
    checked["states"]+=1
    if state!=p["state"]: errors.append((symbol,"state",p["state"],state))
benchmarks={}
for window in (1,5,21,63):
    values=[]
    for s in series.values():
        changes=[round(100*(c/p-1),2) for c,p in zip(s["closes"],s["prevs"])]
        if len(changes)>=window:
            values.append(round(100*(math.prod(1+x/100 for x in changes[-window:])-1),2))
    expected=statistics.median(values) if values else None
    published=payload["returnBenchmarks"]["windows"][str(window)]
    benchmarks[window]={"median":expected,"coverage":len(values)}
    if published["coveredSymbols"]!=len(values) or published["medianPct"]!=expected:
        errors.append(("benchmark",window,published,benchmarks[window]))
print(json.dumps({"artifact":str(artifact),"session":asof.isoformat(),"checked":checked,"benchmarks":benchmarks,"errors":len(errors),"examples":errors[:8]},indent=2))
raise SystemExit(bool(errors))
