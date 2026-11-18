#!/usr/bin/env python3
"""Rewrite NSE's older daily file (cmDDMMMYYYYbhav.csv: SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE,TOTTRDQTY,TOTTRDVAL,TIMESTAMP[,TOTALTRADES,ISIN])
in the layout web/tools/bhav_store.py reads (sec_bhavdata_full_DDMMYYYY.csv). Delivery fields are '-' (the old file has none); the day's
average price is traded value / traded quantity; turnover is in Rs lakh. Usage: python3 web/tools/convert_old_bhav.py SRC_DIR DST_DIR"""
import csv, glob, os, sys
from datetime import datetime
HDR = "SYMBOL, SERIES, DATE1, PREV_CLOSE, OPEN_PRICE, HIGH_PRICE, LOW_PRICE, LAST_PRICE, CLOSE_PRICE, AVG_PRICE, TTL_TRD_QNTY, TURNOVER_LACS, NO_OF_TRADES, DELIV_QTY, DELIV_PER"


def main(src, dst):
    os.makedirs(dst, exist_ok=True); n = 0
    for p in sorted(glob.glob(os.path.join(src, "cm*bhav.csv"))):
        with open(p, encoding="utf-8", errors="ignore") as fh:
            r = csv.reader(fh); h = [x.strip() for x in next(r)]; ix = {k: h.index(k) for k in h if k}; rows = [x for x in r if len(x) > ix["TIMESTAMP"] and x[ix["SYMBOL"]].strip()]
        if not rows: continue
        d = datetime.strptime(rows[0][ix["TIMESTAMP"]].strip().title(), "%d-%b-%Y"); out = os.path.join(dst, f"sec_bhavdata_full_{d:%d%m%Y}.csv")
        with open(out, "w", encoding="utf-8", newline="") as fo:
            fo.write(HDR + "\n")
            for x in rows:
                g = lambda k: x[ix[k]].strip()
                try: qty = float(g("TOTTRDQTY")); val = float(g("TOTTRDVAL"))
                except ValueError: continue
                avg = f"{val / qty:.2f}" if qty > 0 else "-"; tr = g("TOTALTRADES") if "TOTALTRADES" in ix and len(x) > ix["TOTALTRADES"] and g("TOTALTRADES") else "-"
                fo.write(", ".join([g("SYMBOL"), g("SERIES"), d.strftime("%d-%b-%Y"), g("PREVCLOSE"), g("OPEN"), g("HIGH"), g("LOW"), g("LAST"), g("CLOSE"), avg, g("TOTTRDQTY"), f"{val / 1e5:.2f}", tr, "-", "-"]) + "\n")
        n += 1
    print("converted", n, "files ->", dst)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
