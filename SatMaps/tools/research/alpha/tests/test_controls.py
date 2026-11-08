import pandas as pd

from tools.research.alpha.controls import draw_controls
from tools.research.alpha.sim import EntryPlan, ExitPlan, Signal, StopPlan


def _panel():
    rows = []
    for i, sym in enumerate(["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"]):
        rows.append(dict(session="2020-01-02", symbol=sym, tier="ge50cr", adr20Pct=2.0 + 0.1 * i,
                         high20=100.0 + i, low5=95.0 + i, turnover20MedCr=100.0, sector="T"))
    return pd.DataFrame(rows)


def _candidate():
    return Signal("AAA", "2020-01-02", tier="ge50cr", adr_pct=2.0,
                  entry=EntryPlan(kind="buy_stop", trigger=101.0),
                  stop=StopPlan(kind="structure", lookback=5, max_adr=2.0),
                  exit=ExitPlan(ema_trail=21, partial=(1 / 3, 3.0)))


def test_controls_deterministic_and_matched():
    p = _panel()
    a = draw_controls(p, [_candidate()], seed=11, k=1)
    b = draw_controls(p, [_candidate()], seed=11, k=1)
    assert [x.symbol for x in a] == [x.symbol for x in b]
    assert a and a[0].symbol != "AAA"
    row = p[p.symbol == a[0].symbol].iloc[0]
    assert row["tier"] == "ge50cr"
    assert 1.0 <= row["adr20Pct"] / 2.0 <= 4.0
