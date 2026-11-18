#!/usr/bin/env python3
"""Download NSE's public daily price files for past years into a folder OUTSIDE git (18 Nov 2026; owner: "Can't you start doing all the
work that needs machine here? I cannot access it"; bhavcopy download from the cloud approved 12 Nov 2026).

Two layouts, both read by web/tools/bhav_store.py: from October 2019 the full file (sec_bhavdata_full_DDMMYYYY.csv, with delivery); before
that the older zipped file (cmDDMMMYYYYbhav.csv, no delivery), unzipped here. One request per weekday, paced; a day NSE does not serve
(holiday) is remembered in _missing.txt so a re-run does not ask again. Weekend special sessions are not fetched.
Usage: python3 web/tools/fetch_bhav_history.py --out DIR [--from 2010-01-01] [--to 2024-12-10] [--pace 0.5]"""
import argparse, datetime as dt, io, os, subprocess, sys, time, zipfile

FULL = "https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{:%d%m%Y}.csv"
OLD = "https://nsearchives.nseindia.com/content/historical/EQUITIES/{:%Y}/{}/cm{:%d}{}{:%Y}bhav.csv.zip"
FULL_FROM = dt.date(2019, 10, 1)
HDR = ["-A", "Mozilla/5.0 (X11; Linux x86_64)", "-H", "Referer: https://www.nseindia.com/"]      # the header cloud_sync.py sends


def get(url, dst):
    r = subprocess.run(["curl", "-sS", "-m", "40", "-o", dst, "-w", "%{http_code}", *HDR, url], capture_output=True, text=True)
    return r.stdout.strip()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--from", dest="lo", default="2010-01-01"); ap.add_argument("--to", dest="hi", default="2024-12-10"); ap.add_argument("--pace", type=float, default=0.5)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); miss_f = os.path.join(a.out, "_missing.txt")
    missing = set(open(miss_f).read().split()) if os.path.exists(miss_f) else set()
    d = dt.date.fromisoformat(a.lo); hi = dt.date.fromisoformat(a.hi); got = skipped = bad = 0
    while d <= hi:
        if d.weekday() < 5 and d.isoformat() not in missing:
            mon = d.strftime("%b").upper(); full = os.path.join(a.out, f"sec_bhavdata_full_{d:%d%m%Y}.csv"); old = os.path.join(a.out, f"cm{d:%d}{mon}{d:%Y}bhav.csv")
            if (os.path.exists(full) and os.path.getsize(full) > 30000) or (os.path.exists(old) and os.path.getsize(old) > 30000): skipped += 1
            else:
                ok = False
                if d >= FULL_FROM:
                    code = get(FULL.format(d), full); ok = code == "200" and os.path.exists(full) and os.path.getsize(full) > 30000
                    if not ok and os.path.exists(full): os.remove(full)
                if not ok:
                    tmp = old + ".zip"; code = get(OLD.format(d, mon, d, mon, d), tmp)
                    try:
                        if code == "200":
                            z = zipfile.ZipFile(tmp); data = z.read(z.namelist()[0])
                            if len(data) > 30000: open(old, "wb").write(data); ok = True
                    except (zipfile.BadZipFile, OSError): code = 'err'
                    if os.path.exists(tmp): os.remove(tmp)
                    if not ok and code in ("404", "200"): missing.add(d.isoformat()); open(miss_f, "a").write(d.isoformat() + "\n")
                    elif not ok: bad += 1
                got += ok; time.sleep(a.pace)
                if (got + bad) % 100 == 0: print(d, "got", got, "skipped", skipped, "holidays", len(missing), "errors", bad, flush=True)
        d += dt.timedelta(days=1)
    print("done: got", got, "already there", skipped, "not served (holidays)", len(missing), "errors", bad)


if __name__ == "__main__":
    main()
