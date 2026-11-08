import os
import sys

SAT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
if SAT not in sys.path:
    sys.path.insert(0, SAT)

import numpy as np
import pandas as pd

from tools.research.alpha import data as D


def make_md(rows):
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
    for raw, adj in (("open", "adj_open"), ("high", "adj_high"), ("low", "adj_low"), ("close", "adj_close"), ("volume", "adj_volume")):
        df[adj] = df[raw].astype(float)
    df["turnover_cr"] = df["volume"].astype(float) * df["close"].astype(float) / 1e7
    if "delivery_pct" not in df:
        df["delivery_pct"] = np.nan
    if "delivery_qty" not in df:
        df["delivery_qty"] = np.nan
    if "trades" not in df:
        df["trades"] = np.nan
    if "series" not in df:
        df["series"] = "EQ"
    if "prev_close" not in df:
        df["prev_close"] = df.groupby("symbol")["close"].shift(1)
    return D.MarketData.from_frame(df)
