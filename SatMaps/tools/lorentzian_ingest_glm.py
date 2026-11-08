# tools/lorentzian_ingest_glm.py - Protocol V2: streaming ingest of the 16y
# bhavcopy corpus into data/lore_deep_glm.db.
#
#   py tools/lorentzian_ingest_glm.py
#
# Streaming pattern (per-file parse, batched inserts, <1 GB RSS). EQ series only.
# Two known formats: cm*bhav.csv (DATE1, OPEN_PRICE, ...) and
# sec_bhavdata_full_*.csv (same columns). sec files are ingested FIRST so cm
# files only fill gaps (INSERT OR IGNORE, primary key symbol+date).
import csv
import os
import sqlite3
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CORPUS = Path(ROOT).parent / "data" / "bhavcopy"
DBP = Path(ROOT) / "data" / "lore_deep_glm.db"

ATTR = "attr-satmaps-lorentzian-ingest-20260920-154"


def fnum(x):
    try:
        v = float(str(x).replace(",", "").strip())
        return v if v == v else None  # drop NaN
    except (TypeError, ValueError):
        return None


def ingest_file(cur, path, order_rank):
    """Returns inserted-row count. Handles both header styles by column NAME."""
    inserted = 0
    batch = []
    with open(path, encoding="utf-8", errors="replace") as f:
        rdr = csv.DictReader(f)
        cols = {c.strip().upper(): c for c in (rdr.fieldnames or [])}
        need = ["SYMBOL", "SERIES", "OPEN_PRICE", "HIGH_PRICE", "LOW_PRICE",
                "CLOSE_PRICE", "TTL_TRD_QNTY"]
        if not all(k in cols for k in need):
            return 0
        date_key = "DATE1" if "DATE1" in cols else ("TIMESTAMP" if "TIMESTAMP" in cols else None)
        if date_key is None:
            return 0
        for row in rdr:
            g = lambda k: (row.get(cols[k]) or "").strip()
            if g("SERIES") != "EQ":
                continue
            sym = g("SYMBOL")
            dt = g(date_key)
            o, h, l, c = (fnum(g("OPEN_PRICE")), fnum(g("HIGH_PRICE")),
                          fnum(g("LOW_PRICE")), fnum(g("CLOSE_PRICE")))
            v = fnum(g("TTL_TRD_QNTY"))
            dv = fnum(g("DELIV_QTY"))
            if not sym or not dt or None in (o, h, l, c):
                continue
            batch.append((sym, dt, o, h, l, c, v, dv, order_rank))
    cur.executemany(
        "INSERT OR IGNORE INTO prices(symbol,date,o,h,l,c,v,deliv,src) "
        "VALUES (?,?,?,?,?,?,?,?,?)", batch)
    inserted = cur.execute("SELECT changes()").fetchone()[0]
    return inserted


def main():
    Path(DBP).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DBP)
    cur = con.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS prices(
        symbol TEXT NOT NULL, date TEXT NOT NULL,
        o REAL, h REAL, l REAL, c REAL, v REAL, deliv REAL,
        src INTEGER NOT NULL, PRIMARY KEY(symbol, date))""")
    con.commit()

    files = sorted(CORPUS.glob("*.csv"))
    # order: sec_bhavdata first (rank 0), cm files after (rank 1) - sec wins ties
    files.sort(key=lambda p: (0 if p.name.startswith("sec_bhavdata") else 1, p.name))
    print(ATTR, f"files: {len(files)}", flush=True)
    total = 0
    for i, path in enumerate(files):
        rank = 0 if path.name.startswith("sec_bhavdata") else 1
        try:
            total += ingest_file(cur, path, rank)
        except Exception as e:
            print(f"  [warn] {path.name}: {str(e)[:80]}", flush=True)
        con.commit()
        if (i + 1) % 250 == 0:
            n_sym = cur.execute("SELECT COUNT(DISTINCT symbol) FROM prices").fetchone()[0]
            print(f"  [{i+1}/{len(files)}] rows={total:,} symbols={n_sym}", flush=True)
    n_sym = cur.execute("SELECT COUNT(DISTINCT symbol) FROM prices").fetchone()[0]
    span = cur.execute("SELECT MIN(date), MAX(date), COUNT(*) FROM prices").fetchone()
    print(f"  DONE rows={total:,} symbols={n_sym} span={span}", flush=True)
    con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
