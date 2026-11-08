"""Synthetic bar builders for the intraday tests. No network, no real data."""
from datetime import date

from intraday import bars as B


def mk(day: date, hhmm: str, o, h, l, c, v=100.0) -> B.Bar:
    return B.Bar(B.epoch(day, B.hm(hhmm)), o, h, l, c, v)


def flat_day(day: date, start="09:15", end="15:25", step=5, price=100.0, vol=100.0):
    """Bars from start to end inclusive, every bar O=H=L=C=price."""
    out = []
    m = B.hm(start)
    stop = B.hm(end)
    while m <= stop:
        out.append(B.Bar(B.epoch(day, m), price, price, price, price, vol))
        m += step
    return out
