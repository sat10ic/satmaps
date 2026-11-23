"""Unit cases for indian_tax_ledger.py, as listed in design/EDGE_HUNT_F3_PREREG_2026-11-23.md ("Checks by a second route").
Run from SatMaps/: python3 -m pytest -q tools/research/test_indian_tax_ledger.py"""
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from indian_tax_ledger import IndianEquityTaxLedger, fy_end_year  # noqa: E402

ST, LT = 0.208, 0.13


def trade(L, sym, buy, sell, qty, cost, proceeds):
    L.record_buy(sym, buy, qty, cost); L.record_sell(sym, sell, qty, proceeds)


def test_short_term_gain():
    L = IndianEquityTaxLedger(); trade(L, "A", date(2017, 5, 2), date(2017, 9, 1), 10, 100.0, 150.0)
    r = L.settle_fy(2018); assert r["tax_st"] == pytest.approx(500 * ST); assert r["tax_lt"] == 0


def test_365_days_is_short_366_is_long():
    L = IndianEquityTaxLedger(); trade(L, "A", date(2017, 4, 3), date(2018, 4, 3), 1, 0.0, 1000.0)   # 365 days
    assert L.fy_stcg == 1000 and L.fy_ltcg == 0
    trade(L, "B", date(2017, 4, 3), date(2018, 4, 4), 1, 0.0, 1000.0)                                    # 366 days
    assert L.fy_ltcg == 1000


def test_long_term_gain_under_exemption():
    L = IndianEquityTaxLedger(); trade(L, "A", date(2016, 5, 2), date(2017, 9, 1), 100, 1000.0, 2200.0)   # Rs 1,20,000
    assert L.settle_fy(2018)["tax_total"] == 0


def test_long_term_gain_over_exemption():
    L = IndianEquityTaxLedger(); trade(L, "A", date(2016, 5, 2), date(2017, 9, 1), 100, 1000.0, 3000.0)   # Rs 2,00,000
    assert L.settle_fy(2018)["tax_lt"] == pytest.approx(75_000 * LT)


def test_short_term_loss_offsets_long_term_gain():
    L = IndianEquityTaxLedger()
    trade(L, "A", date(2015, 5, 2), date(2017, 9, 1), 100, 1000.0, 3000.0)    # LTCG 2,00,000
    trade(L, "B", date(2017, 6, 2), date(2017, 9, 1), 100, 1000.0, 500.0)     # STCL 50,000
    r = L.settle_fy(2018); assert r["tax_st"] == 0; assert r["tax_lt"] == pytest.approx(25_000 * LT); assert r["cf_stcl_after"] == 0


def test_long_term_loss_does_not_offset_short_term_gain():
    L = IndianEquityTaxLedger()
    trade(L, "A", date(2017, 5, 2), date(2017, 9, 1), 100, 1000.0, 1500.0)    # STCG 50,000
    trade(L, "B", date(2015, 6, 2), date(2017, 9, 1), 100, 1000.0, 700.0)     # LTCL 30,000
    r = L.settle_fy(2018); assert r["tax_st"] == pytest.approx(50_000 * ST); assert r["cf_ltcl_after"] == pytest.approx(30_000)
    # and the long-term loss carried forward does not offset next year's short-term gain either
    trade(L, "C", date(2018, 5, 2), date(2018, 9, 1), 100, 1000.0, 1200.0)    # STCG 20,000
    r = L.settle_fy(2019); assert r["tax_st"] == pytest.approx(20_000 * ST); assert r["cf_ltcl_after"] == pytest.approx(30_000)


def test_carry_forward_used():
    L = IndianEquityTaxLedger()
    trade(L, "A", date(2018, 5, 2), date(2018, 9, 1), 100, 1000.0, 600.0)     # STCL 40,000 in FY2018-19
    assert L.settle_fy(2019)["tax_total"] == 0 and L.cf_stcl[0] == (2019, 40_000)
    trade(L, "B", date(2019, 5, 2), date(2019, 9, 1), 100, 1000.0, 1300.0)    # STCG 30,000 in FY2019-20
    r = L.settle_fy(2020); assert r["tax_total"] == 0; assert r["cf_stcl_after"] == pytest.approx(10_000)
    trade(L, "C", date(2017, 5, 2), date(2020, 9, 1), 100, 1000.0, 3400.0)    # LTCG 2,40,000 in FY2020-21: 10,000 b/f STCL used first
    r = L.settle_fy(2021); assert r["tax_lt"] == pytest.approx((230_000 - 125_000) * LT); assert r["cf_stcl_after"] == 0


def test_carry_forward_expires_after_8_years():
    L = IndianEquityTaxLedger()
    trade(L, "A", date(2010, 5, 2), date(2010, 9, 1), 100, 1000.0, 600.0)     # STCL 40,000, FY ending 2011
    L.settle_fy(2011)
    for y in range(2012, 2019): L.settle_fy(y)                                # 2012..2018: nothing to set off
    trade(L, "B", date(2018, 5, 2), date(2018, 9, 1), 100, 1000.0, 1100.0)    # STCG 10,000 in FY ending 2019 = 8th year after: still usable
    r = L.settle_fy(2019); assert r["tax_total"] == 0; assert r["cf_stcl_after"] == pytest.approx(30_000)
    trade(L, "C", date(2019, 5, 2), date(2019, 9, 1), 100, 1000.0, 1100.0)    # FY ending 2020 = 9th year: expired
    r = L.settle_fy(2020); assert r["tax_st"] == pytest.approx(10_000 * ST); assert r["cf_stcl_after"] == 0


def test_fifo_lots_and_fractional_quantities():
    L = IndianEquityTaxLedger()
    L.record_buy("A", date(2016, 1, 4), 0.3, 100.0); L.record_buy("A", date(2017, 3, 1), 0.7, 200.0)
    L.record_sell("A", date(2017, 6, 1), 0.5, 300.0)            # 0.3 long-term at +200, 0.2 short-term at +100
    assert L.fy_ltcg == pytest.approx(60.0) and L.fy_stcg == pytest.approx(20.0); assert L.held("A") == pytest.approx(0.5)


def test_overselling_raises():
    L = IndianEquityTaxLedger(); L.record_buy("A", date(2017, 5, 2), 5, 100.0)
    with pytest.raises(ValueError): L.record_sell("A", date(2017, 6, 2), 6, 100.0)


def test_settle_twice_raises():
    L = IndianEquityTaxLedger(); L.settle_fy(2018)
    with pytest.raises(ValueError): L.settle_fy(2018)


def test_fy_end_year():
    assert fy_end_year(date(2018, 3, 31)) == 2018 and fy_end_year(date(2018, 4, 1)) == 2019
