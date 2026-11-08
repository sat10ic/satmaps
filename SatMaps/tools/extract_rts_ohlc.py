"""Dump real daily OHLC for the frozen RTS cohort into design/prototype/rts_ohlc.js.

Reads NSE sec_bhavdata_full CSVs (Aug–Sep 2026) for the 32 symbols in rts_data.js.
Never invents bars: a missing session is omitted.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

SATMAPS = Path(__file__).resolve().parents[1]
BHAV = SATMAPS.parent / "data" / "bhavcopy"
OUT = SATMAPS / "design" / "prototype" / "rts_ohlc.js"
DATA_JS = SATMAPS / "design" / "prototype" / "rts_data.js"


def symbols() -> list[str]:
    text = DATA_JS.read_text(encoding="utf-8")
    raw = text[text.find("{") :]
    if raw.rstrip().endswith(";"):
        raw = raw.rstrip()[:-1]
    d = json.loads(raw)
    return sorted({u["symbol"] for u in d["units"]})


def load() -> pd.DataFrame:
    files = sorted(BHAV.glob("sec_bhavdata_full_*082026.csv")) + sorted(
        BHAV.glob("sec_bhavdata_full_*092026.csv")
    )
    if not files:
        raise SystemExit("no sec_bhavdata_full Aug/Sep 2026 files")
    frames = []
    for f in files:
        df = pd.read_csv(f, skipinitialspace=True)
        df.columns = [c.strip() for c in df.columns]
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    df["SYMBOL"] = df["SYMBOL"].astype(str).str.strip().str.upper()
    df["SERIES"] = df["SERIES"].astype(str).str.strip().str.upper()
    df = df[df["SERIES"].isin(["EQ", "BE", "BZ"])]
    df["DATE1"] = pd.to_datetime(df["DATE1"].astype(str).str.strip(), format="%d-%b-%Y")
    for col in ("OPEN_PRICE", "HIGH_PRICE", "LOW_PRICE", "CLOSE_PRICE", "TTL_TRD_QNTY"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def main() -> None:
    syms = symbols()
    df = load()
    df = df[df["SYMBOL"].isin(syms) & (df["DATE1"] <= pd.Timestamp("2026-09-18"))]
    df = df.sort_values(["SYMBOL", "DATE1"])
    out: dict = {}
    for sym, g in df.groupby("SYMBOL"):
        bars = []
        for _, r in g.iterrows():
            o, h, l, c, v = (
                r["OPEN_PRICE"],
                r["HIGH_PRICE"],
                r["LOW_PRICE"],
                r["CLOSE_PRICE"],
                r["TTL_TRD_QNTY"],
            )
            if pd.isna(o) or pd.isna(h) or pd.isna(l) or pd.isna(c):
                continue
            bars.append(
                {
                    "t": r["DATE1"].strftime("%Y-%m-%d"),
                    "o": round(float(o), 2),
                    "h": round(float(h), 2),
                    "l": round(float(l), 2),
                    "c": round(float(c), 2),
                    "v": None if pd.isna(v) else int(v),
                }
            )
        if bars:
            out[sym] = bars
    missing = [s for s in syms if s not in out]
    payload = {
        "attribution_id": "attr-satmaps-rts-ohlc-20260920-140",
        "asof": "2026-09-18",
        "source": "data/bhavcopy/sec_bhavdata_full_*082026.csv + *092026.csv",
        "symbols": len(out),
        "missing": missing,
        "bars": out,
    }
    OUT.write_text(
        "window.RTS_OHLC = " + json.dumps(payload, separators=(",", ":")) + ";\n",
        encoding="utf-8",
    )
    lens = [len(v) for v in out.values()]
    print("wrote", OUT, "symbols", len(out), "missing", missing, "bars min/max", min(lens) if lens else 0, max(lens) if lens else 0)


if __name__ == "__main__":
    main()
