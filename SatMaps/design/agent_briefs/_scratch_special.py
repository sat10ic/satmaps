import json, glob, os, datetime as dt
import pyarrow.parquet as pq
import pyarrow.compute as pc
D = r"C:\Users\satta\Downloads\koreanguy\chartforge\data\daily"
hol_raw = json.load(open(r"C:\Users\satta\Downloads\koreanguy\SatMaps\web\tools\nse_holidays.json", encoding="utf-8"))
print("holiday file type", type(hol_raw).__name__, (list(hol_raw.keys())[:5] if isinstance(hol_raw, dict) else hol_raw[:3]))
hol = set()
def walk(x):
    if isinstance(x, str) and len(x) == 10 and x[4] == "-":
        hol.add(x)
    elif isinstance(x, dict):
        for k, v in x.items():
            if isinstance(k, str) and len(k) == 10 and k[4] == "-":
                hol.add(k)
            walk(v)
    elif isinstance(x, list):
        for v in x:
            walk(v)
walk(hol_raw)
print("holiday dates", len(hol))
dates = set()
for f in sorted(glob.glob(os.path.join(D, "daily-*.parquet"))):
    if f.endswith(".bak-20261005"):
        continue
    t = pq.read_table(f, columns=["date"])
    for d in set(t.column("date").unique().to_pylist()):
        dates.add(d.isoformat())
print("store dates", len(dates), "last", max(dates))
odd = []
for s in sorted(dates):
    d = dt.date.fromisoformat(s)
    if d.weekday() >= 5 or s in hol:
        odd.append((s, d.strftime("%a"), s in hol))
print("store dates on weekend or holiday-list dates:", len(odd))
for o in odd:
    print(o)
