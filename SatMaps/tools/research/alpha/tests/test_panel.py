import numpy as np
import pandas as pd
import pytest

from tools.research.alpha.panel import build_panel


def _frame():
    rng = np.random.default_rng(7)
    dates = pd.bdate_range("2019-01-01", "2020-12-31").strftime("%Y-%m-%d").tolist()
    rows = []
    for si, sym in enumerate(["AAA", "BBB", "CCC", "DDD", "EEE", "ZZZ"]):
        n = len(dates) if sym != "ZZZ" else 380
        px = 100.0 + si * 10
        for i, d in enumerate(dates[:n]):
            drift = 0.0003 + 0.0002 * np.sin(i / 17.0 + si)
            ret = drift + rng.normal(0, 0.012)
            c = max(1.0, px * (1.0 + ret))
            o = px * (1.0 + rng.normal(0, 0.004))
            h = max(o, c) * (1.0 + abs(rng.normal(0, 0.004)))
            l = min(o, c) * (1.0 - abs(rng.normal(0, 0.004)))
            v = float(rng.integers(10000, 500000))
            rows.append(dict(symbol=sym, series="EQ", date=d, open=o, high=h, low=l, close=c,
                             prev_close=px, volume=v, delivery_pct=float(rng.uniform(20, 70)),
                             turnover_cr=v * c / 1e7))
            px = c
    df = pd.DataFrame(rows)
    split = (df["symbol"] == "BBB") & (df["date"] >= "2020-06-01")
    for col in ("open", "high", "low", "close"):
        df.loc[split, col] *= 0.5
    df.loc[split, "volume"] *= 2.0
    df["prev_close"] = df.groupby("symbol")["close"].shift(1)
    df["turnover_cr"] = df["volume"] * df["close"] / 1e7
    return df


def test_no_lookahead_five_symbol_sessions_including_delisted():
    df = _frame()
    full = build_panel(2019, 2020, frame=df, write=False, progress=False)
    assert len(full) > 0
    delisted = "ZZZ"
    last = full[full["symbol"] == delisted]["session"].max()
    targets = [(delisted, last), ("BBB", "2020-05-15")]
    pool = full[(full["session"] >= "2020-01-01") & (~full["symbol"].isin(["ZZZ", "BBB"]))]
    g = pool.groupby("symbol", sort=True)
    for i, (sym, part) in enumerate(g):
        if i >= 3:
            break
        row = part.iloc[len(part) // 2]
        targets.append((sym, row["session"]))
    assert len(targets) == 5
    for sym, session in targets:
        trunc = build_panel(2019, 2020, frame=df, end_date=session, write=False, progress=False)
        a = full[(full["symbol"] == sym) & (full["session"] == session)].iloc[0]
        b = trunc[(trunc["symbol"] == sym) & (trunc["session"] == session)].iloc[0]
        for col in full.columns:
            av, bv = a[col], b[col]
            if isinstance(av, (float, np.floating)) and isinstance(bv, (float, np.floating)):
                assert np.isclose(float(av), float(bv), rtol=1e-6, atol=0.0, equal_nan=True), \
                    f"{sym} {session} {col}: {av!r} != {bv!r}"
            else:
                assert av == bv, f"{sym} {session} {col}: {av!r} != {bv!r}"
