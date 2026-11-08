"""footprint.py contract tests: daily classes, fail-closed on missing fields, no look-ahead, ADR is adr.adr20_pct,
group breadth flags, decline_forensics labels.  Synthetic bars only (deterministic).

Run: python -m pytest web/tools/test_footprint.py -q   (from SatMaps)"""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import footprint as F
from adr import adr20_pct
from footprint import Bar


def base_bar(k, prev=100.0):
    """A quiet day: range 2, delivery / ticket vary a little so z-scores are defined."""
    qty = 1000 + (k % 5) * 20
    dq = 500 + (k % 7) * 10
    trades = 1000 + (k % 3) * 10
    return Bar(o=100.0, h=101.0, l=99.0, c=100.0 + (k % 2) * 0.1, prev=prev, avg=100.0, qty=qty,
               turn=qty * 100.0 / 1e5, trades=trades, dq=dq)


def history(n=80):
    return [base_bar(k) for k in range(n)]


def with_last(**kw):
    bars = history()
    b = Bar(o=100, h=101, l=99, c=100, prev=100, avg=100, qty=1000, turn=1.0, trades=1000, dq=500)
    for k, v in kw.items():
        setattr(b, k, v)
    bars.append(b)
    return bars


def test_accumulation():
    bars = with_last(o=100.0, h=103.0, l=99.5, c=102.5, avg=101.5, qty=2500, turn=2500 * 101.5 / 1e5, trades=1000, dq=1500)
    f = F.stock_footprint(bars, len(bars) - 1)
    assert f["class"] == "ACCUMULATION", f
    assert f["ret"] == (102.5 / 100 - 1) * 100 and f["dvz"] >= 1 and f["LS"] >= 0 and f["DCR"] >= 0.55


def hilinfra_bar(avg=113.34, dq=538, trades=1153, qty=1108):
    """HILINFRA 2026-10-26 shape on the synthetic history (prev 100): the real bar was o 55.00 h 64.98 l 54.80 c 61.53 prev 54.52 (scaled x100/54.52),
    gap-up open then a close above the open. dq / trades / qty / avg are tuned so the footprint reads ret +12.86, DCR 0.66, dvz 3.7, svz 3.4, tz 2.0,
    LS -0.24 (measured from the real bhavcopy bars via bhav_store + footprint.stock_footprint on 2026-10-28). avg below 113.0 turns LS positive."""
    return with_last(o=100.88, h=119.18, l=100.51, c=112.86, prev=100.0, avg=avg, qty=qty, turn=qty * avg / 1e5, trades=trades, dq=dq)


def test_heavy_delivery_up_real_hilinfra_shape():
    bars = hilinfra_bar()
    f = F.stock_footprint(bars, len(bars) - 1)
    assert abs(f["ret"] - 12.86) < 0.02 and abs(f["DCR"] - 0.66) < 0.01 and abs(f["dvz"] - 3.7) < 0.1, f
    assert abs(f["tz"] - 2.0) < 0.1 and abs(f["svz"] - 3.42) < 0.1 and abs(f["LS"] - (-0.24)) < 0.03, f      # LS < 0: the old `ls >= 0` cliff made this QUIET
    assert f["class"] == "HEAVY_DELIVERY_UP" and f["class_reason"] is None, f
    assert "HEAVY_DELIVERY_UP" in F.CLASSES


def test_heavy_delivery_up_precedence_accumulation_wins_when_ls_is_positive():
    bars = hilinfra_bar(avg=112.0)                                    # same bar, close above the VWAP -> LS > 0
    f = F.stock_footprint(bars, len(bars) - 1)
    assert f["LS"] > 0 and f["class"] == "ACCUMULATION", f


def _hdu_f(**kw):
    d = dict(ret=1.0, DCR=0.55, LS=-0.1, dvz=2.0, tz=0.0, svz=0.0, ret_adr=0.5, upper_wick=0.1)
    d.update(kw)
    return d


def _hdu_b(**kw):
    d = dict(o=100.0, h=101.0, l=99.0, c=100.5, prev=100.0, avg=100.4, qty=1000, turn=1.0, trades=1000, dq=500)
    d.update(kw)
    return Bar(**d)


def test_heavy_delivery_up_boundaries_are_inclusive():
    assert F._classify(_hdu_f(), _hdu_b()) == ("HEAVY_DELIVERY_UP", None)               # dvz == 2.0, DCR == 0.55, ret_adr == 0.5 all inclusive
    assert F._classify(_hdu_f(), _hdu_b(c=100.0))[0] == "HEAVY_DELIVERY_UP"              # close == open allowed
    assert F._classify(_hdu_f(dvz=1.999), _hdu_b())[0] != "HEAVY_DELIVERY_UP"
    assert F._classify(_hdu_f(DCR=0.549), _hdu_b())[0] != "HEAVY_DELIVERY_UP"
    assert F._classify(_hdu_f(ret_adr=0.499), _hdu_b())[0] != "HEAVY_DELIVERY_UP"
    assert F._classify(_hdu_f(ret=0.0), _hdu_b())[0] != "HEAVY_DELIVERY_UP"
    assert F._classify(_hdu_f(), _hdu_b(o=101.0))[0] != "HEAVY_DELIVERY_UP"             # close < open
    # tie at ret_adr == 0.5 exactly with a gap-down open: HEAVY_DELIVERY_UP is evaluated before ABSORPTION and wins (measure-zero overlap)
    assert F._classify(_hdu_f(dvz=2.0, DCR=0.7), _hdu_b(o=99.5))[0] == "HEAVY_DELIVERY_UP"


def test_absorbed_gap_down_day_stays_absorption_not_heavy_delivery_up():
    bars = with_last(o=99.0, h=100.3, l=98.9, c=100.2, prev=100.0, avg=100.3, qty=2500, turn=2500 * 100.3 / 1e5, trades=1000, dq=1500)
    f = F.stock_footprint(bars, len(bars) - 1)
    assert f["ret"] > 0 and 0 <= f["ret_adr"] < F.HDU_RET_ADR and f["dvz"] >= F.HDU_DVZ and f["DCR"] >= F.HDU_DCR, f   # would be HDU without the ret_adr gate
    assert f["class"] == "ABSORPTION", f


def test_gap_up_and_fade_red_candle_is_not_heavy_delivery_up():
    bars = with_last(o=105.0, h=105.2, l=101.0, c=103.5, prev=100.0, avg=103.8, qty=4000, turn=4000 * 103.8 / 1e5, trades=1000, dq=3000)
    f = F.stock_footprint(bars, len(bars) - 1)
    assert f["ret"] > 3 and f["ret_adr"] >= F.HDU_RET_ADR and f["dvz"] >= F.HDU_DVZ and f["DCR"] >= F.HDU_DCR, f     # every other HDU gate passes
    assert bars[-1].c < bars[-1].o and f["class"] != "HEAVY_DELIVERY_UP", f


def test_heavy_delivery_up_gates_and_distribution_unchanged():
    n = len(hilinfra_bar()) - 1
    def cls(bars): return F.stock_footprint(bars, len(bars) - 1)["class"]
    # a down day on heavy delivery is DISTRIBUTION (ret > 0 required for HEAVY_DELIVERY_UP)
    down = with_last(o=100.0, h=100.5, l=97.0, c=98.0, avg=99.0, qty=4000, turn=4000 * 99.0 / 1e5, trades=1000, dq=3000)
    assert cls(down) == "DISTRIBUTION"
    # an up day that closes at the bottom of a wide range stays DISTRIBUTION (DCR < 0.55 keeps it out of HEAVY_DELIVERY_UP)
    up_low = with_last(o=99.5, h=104.0, l=99.2, c=100.3, prev=100.0, avg=100.5, qty=4000, turn=4000 * 100.5 / 1e5, trades=1000, dq=3000)
    f = F.stock_footprint(up_low, n)
    assert f["ret"] > 0 and f["DCR"] < F.HDU_DCR and f["class"] == "DISTRIBUTION", f
    # delivery between 1 and 2 sigma with LS < 0 is still QUIET (dvz >= 2 required)
    mid = with_last(o=100.0, h=103.0, l=99.5, c=102.5, avg=102.9, qty=1300, turn=1300 * 102.9 / 1e5, trades=1000, dq=550)
    fm = F.stock_footprint(mid, n)
    assert 1.0 <= fm["dvz"] < F.HDU_DVZ and fm["LS"] < 0 and fm["class"] == "QUIET", fm
    # missing delivery stays fail-closed (None), never HEAVY_DELIVERY_UP and never QUIET
    nodq = hilinfra_bar(); nodq[-1].dq = None
    assert F.stock_footprint(nodq, n)["class"] is None


def test_heavy_delivery_up_consumers_not_vetoed_and_get_accumulation_multiplier():
    import in_play as IP
    import rs_quality as RQ
    import snipes as SN
    hdu = "HEAVY_DELIVERY_UP"
    # in_play: x1.5 like ACCUMULATION, verdict not AVOID, reason text exists (else it would read "could not be computed")
    cs = [dict(weight=3.0), dict(weight=2.0)]
    assert IP.score_row(cs, hdu, "STRIKE")[0] == IP.score_row(cs, "ACCUMULATION", "STRIKE")[0] == 5.0 * 1.5
    assert IP.score_row(cs, hdu, "STRIKE")[1]["footprintAssumed"] is False
    assert IP.verdict_for(hdu, "YES") == "IN PLAY" and IP.verdict_for("DISTRIBUTION", "YES") == "AVOID"
    assert hdu in IP.FP_TEXT
    # snipes: only DISTRIBUTION is a tier / veto, so HEAVY_DELIVERY_UP ranks exactly like no footprint
    base = dict(s="X", rs63=80.0, er60=0.5, themeBreadth=60.0, impulseEr=0.4)
    assert SN.rank_key(base) == SN.rank_key(dict(base, footprint=dict(latest=hdu, strip=[])))
    assert SN.rank_tiers(dict(base, footprint=dict(latest=hdu)))[2] == 0 and SN.rank_tiers(dict(base, footprint=dict(latest="DISTRIBUTION")))[2] == 1
    # rs_quality: HEAVY_DELIVERY_UP days count as earned (it precedes ABSORPTION in the classifier)
    n, i = 70, 69
    mkt = [0.0] * n; rets = [0.5] * n; classes = ["QUIET"] * n
    for j in range(i - 62, i + 1):
        if (j - (i - 62)) % 3 == 0: rets[j] = 2.0; classes[j] = hdu
    assert RQ.rs_fp(rets, mkt, classes, i, 1.0)["earnedDays"] == 21


def test_breadth_flags_count_heavy_delivery_up_as_accumulating():
    import cluster_radar as CR
    assert CR.F is F                                                    # cluster_radar's `F.breadth_flags` is this function
    bars = hilinfra_bar()
    real = F.stock_footprint(bars, len(bars) - 1)                       # a real footprint_at dict, class HEAVY_DELIVERY_UP, LS < 0
    assert real["class"] == "HEAVY_DELIVERY_UP" and real["LS"] < 0
    assert CR.F.breadth_flags(real) == (True, False)
    # LS < 0 fails the loose breadth flag on its own, so it is the class that makes the difference
    fp = dict(dvz=3.7, tz=2.0, ret=12.9, LS=-0.24, DCR=0.66)
    assert F.breadth_flags(fp) == (False, False)                        # no class -> unchanged behaviour
    assert F.breadth_flags(dict(fp, **{"class": "HEAVY_DELIVERY_UP"})) == (True, False)
    assert F.breadth_flags(dict(fp, **{"class": "QUIET"})) == (False, False)


def test_absorption_needs_gap_down_open_small_move_high_close():
    bars = with_last(o=99.2, h=100.0, l=99.0, c=99.95, prev=100.0, avg=99.6, qty=2500, turn=2500 * 99.6 / 1e5, trades=1000, dq=1500)
    f = F.stock_footprint(bars, len(bars) - 1)
    assert f["class"] == "ABSORPTION", f
    # same bar but opening ABOVE the prior close is not absorption
    bars2 = with_last(o=100.3, h=100.4, l=99.0, c=99.95, prev=100.0, avg=99.6, qty=2500, turn=2500 * 99.6 / 1e5, trades=1000, dq=1500)
    assert F.stock_footprint(bars2, len(bars2) - 1)["class"] != "ABSORPTION"


def test_distribution_close_at_low_on_heavy_delivery():
    bars = with_last(o=100.0, h=101.0, l=98.5, c=98.8, avg=99.8, qty=2500, turn=2500 * 99.8 / 1e5, trades=1000, dq=1500)
    f = F.stock_footprint(bars, len(bars) - 1)
    assert f["class"] == "DISTRIBUTION" and f["DCR"] <= 0.35 and f["LS"] < 0, f


def test_distribution_via_upper_wick_with_negative_late_strength():
    # long upper wick (>=50% of range), close mid-range (DCR 0.4 > 0.35), close below VWAP
    bars = with_last(o=100.0, h=104.0, l=99.5, c=101.3, avg=102.0, qty=2500, turn=2500 * 102.0 / 1e5, trades=1000, dq=1500)
    f = F.stock_footprint(bars, len(bars) - 1)
    assert f["DCR"] > 0.35 and f["upper_wick"] >= 0.5 and f["LS"] < 0
    assert f["class"] == "DISTRIBUTION", f


def test_churn_speculative_volume_without_delivery():
    q = 6000
    bars = with_last(o=100.0, h=101.0, l=99.0, c=100.0, avg=100.0, qty=q, turn=q * 100.0 / 1e5, trades=6000, dq=500)
    f = F.stock_footprint(bars, len(bars) - 1)
    assert f["svz"] >= 1.5 and f["dvz"] < 0.5
    assert f["class"] == "CHURN", f


def test_quiet():
    bars = with_last()
    f = F.stock_footprint(bars, len(bars) - 1)
    assert f["class"] == "QUIET", f


def test_fail_closed_missing_delivery_is_none_not_quiet():
    bars = with_last(dq=None)
    f = F.stock_footprint(bars, len(bars) - 1)
    assert f["dvz"] is None and f["svz"] is None
    assert f["class"] is None and "dvz" in f["class_reason"]


def test_fail_closed_zero_range_and_missing_bar_and_short_history():
    bars = with_last(h=100.0, l=100.0, o=100.0, c=100.0)
    f = F.stock_footprint(bars, len(bars) - 1)
    assert f["DCR"] is None and f["class"] is None and f["class_reason"] == "zero_range"
    bars = history(); bars.append(None)
    f = F.stock_footprint(bars, len(bars) - 1)
    assert f["class"] is None and f["class_reason"] == "no_bar"
    short = [base_bar(k) for k in range(8)]
    f = F.stock_footprint(short, 7)
    assert f["dvz"] is None and f["class"] is None            # < Z_MIN_PRIOR prior sessions: never a guessed z


def test_scale_break_return_is_none():
    bars = with_last(prev=300.0)                              # close/prev = 0.33: corporate-action scale break, not a -67% move
    assert F.stock_footprint(bars, len(bars) - 1)["ret"] is None


def test_no_lookahead():
    bars = with_last(o=100.0, h=103.0, l=99.5, c=102.5, avg=101.5, qty=2500, turn=2500 * 101.5 / 1e5, trades=1000, dq=1500)
    i = len(bars) - 1
    want = F.stock_footprint(bars, i)
    wild = bars + [Bar(o=1, h=500, l=1, c=500, prev=1, avg=250, qty=10 ** 9, turn=10 ** 7, trades=5, dq=10 ** 9)] * 5
    assert F.stock_footprint(wild, i) == want


def test_adr_is_the_canonical_adr20():
    bars = with_last()
    i = len(bars) - 1
    f = F.stock_footprint(bars, i)
    hs = [b.h for b in bars]; ls = [b.l for b in bars]; cs = [b.c for b in bars]; os_ = [b.o for b in bars]
    assert math.isclose(f["adr"], adr20_pct(hs, ls, cs, os_))


def test_prep_kernel_matches_stock_footprint():
    bars = with_last(o=100.0, h=103.0, l=99.5, c=102.5, avg=101.5, qty=2500, turn=2500 * 101.5 / 1e5, trades=1000, dq=1500)
    i = len(bars) - 1
    assert F.footprint_at(F.Prep(bars), i) == F.stock_footprint(bars, i)


def test_breadth_flags_match_brief():
    acc = dict(dvz=1.2, tz=0.0, ret=0.5, LS=0.1, DCR=0.3)
    assert F.breadth_flags(acc) == (True, False)              # no DCR condition on the accumulation flag
    dist1 = dict(dvz=0.2, tz=1.6, ret=-0.2, LS=0.4, DCR=0.2)
    assert F.breadth_flags(dist1) == (False, True)            # ticket z alone + DCR <= 0.35
    dist2 = dict(dvz=1.6, tz=None, ret=-0.2, LS=-0.1, DCR=0.6)
    assert F.breadth_flags(dist2) == (False, True)            # LS<0 and ret<=0 path
    assert F.breadth_flags(dict(dvz=None, tz=None, ret=1.0, LS=1.0, DCR=0.9)) == (False, False)   # fail-closed
    assert F.breadth_flags(dict(dvz=2.0, tz=2.0, ret=-1.0, LS=None, DCR=None)) == (False, False)


# ---------------------------------------------------------------- decline_forensics
MKT = [((k * 7919) % 13 - 6) / 10.0 for k in range(90)]     # deterministic market series, percent, sd ~ 0.4


def stock_from(market, beta, tail, n_hist=80, dq_hist=None):
    """History: stock = beta * market (+ tiny noise). tail = list of (ret%, dict of bar overrides) for the last sessions."""
    bars, c = [], 100.0
    for k in range(n_hist):
        r = beta * market[k] + ((k % 3) - 1) * 0.02
        prev, c = c, c * (1 + r / 100.0)
        b = base_bar(k, prev)
        b.c, b.prev = c, prev
        b.o, b.h, b.l = prev, max(prev, c) + 0.5, min(prev, c) - 0.5
        bars.append(b)
    for r, kw in tail:
        prev, c = c, c * (1 + r / 100.0)
        b = Bar(o=prev, h=max(prev, c) + 0.3, l=min(prev, c) - 0.3, c=c, prev=prev, avg=(prev + c) / 2, qty=1000, turn=1.0, trades=1000, dq=500)
        for k_, v in kw.items():
            setattr(b, k_, v)
        bars.append(b)
    return bars


def market_with_tail(tail_rets, n_hist=80):
    return MKT[:n_hist] + list(tail_rets)


def test_forensics_beta_flush():
    mk_tail = [-1.5] * 5
    bars = stock_from(MKT, 1.0, [(-1.5, {}) for _ in range(5)])
    d = F.decline_forensics(bars, len(bars) - 1, 5, market_with_tail(mk_tail))
    assert d["stock_ret"] < -6 and d["market_ret"] < -6
    assert d["beta_source"] == "estimated" and 0.8 < d["beta"] < 1.2
    assert d["label"] == "BETA_FLUSH", d


def distress_tail(dq, trades, qty=1000, low_close=True):
    out = []
    for _ in range(5):
        kw = dict(dq=dq, trades=trades, qty=qty, turn=qty * 95.0 / 1e5)
        out.append((-2.0, kw))
    return out


def test_forensics_distribution_on_heavy_delivery_selling():
    tail = []
    for _ in range(5):                                        # down days closing at the low, big delivery
        tail.append((-2.0, dict(dq=3000, qty=4000, turn=4000 * 98 / 1e5, trades=1000)))
    bars = stock_from(MKT, 1.0, tail)
    for b in bars[-5:]:
        b.l = b.c - 0.05; b.avg = b.c + 0.6                    # close at the low, below VWAP
    d = F.decline_forensics(bars, len(bars) - 1, 5, market_with_tail([0.0] * 5))
    assert d["idio_adr"] < -1 and d["dist_share"] >= 1 / 3 and d["ls"] < 0
    assert d["label"] == "DISTRIBUTION", d


def test_forensics_retail_shakeout_small_tickets_low_delivery():
    tail = []
    for _ in range(5):                                        # many small trades, almost no delivery, close mid-range
        tail.append((-2.0, dict(dq=470, qty=1000, turn=1000 * 98 / 1e5, trades=1500)))
    bars = stock_from(MKT, 1.0, tail)
    for b in bars[-5:]:
        b.avg = b.c - 0.2                                      # closes above VWAP
    d = F.decline_forensics(bars, len(bars) - 1, 5, market_with_tail([0.0] * 5))
    assert d["idio_adr"] < -1 and d["mean_tz"] <= 0 and d["mean_dvz"] < 0.5 and d["dist_share"] < 1 / 3
    assert d["label"] == "RETAIL_SHAKEOUT", d


def test_forensics_mixed():
    tail = []
    for _ in range(5):                                        # idiosyncratic fall, ticket size up, delivery mildly up, no distribution day
        tail.append((-2.0, dict(dq=590, qty=1000, turn=1000 * 98 / 1e5, trades=940)))
    bars = stock_from(MKT, 1.0, tail)
    for b in bars[-5:]:
        b.avg = b.c - 0.2
    d = F.decline_forensics(bars, len(bars) - 1, 5, market_with_tail([0.0] * 5))
    assert d["idio_adr"] < -1 and d["label"] == "MIXED", d


def test_forensics_given_beta_and_fail_closed():
    bars = stock_from(MKT, 1.0, [(-1.5, {}) for _ in range(5)])
    d = F.decline_forensics(bars, len(bars) - 1, 5, market_with_tail([-1.5] * 5), beta=2.0)
    assert d["beta_source"] == "given" and d["beta"] == 2.0
    mk = market_with_tail([-1.5] * 5)
    mk[-2] = None                                              # a missing market return inside the window
    d = F.decline_forensics(bars, len(bars) - 1, 5, mk)
    assert d["label"] is None and d["reason"] == "missing_return_or_market_return"
    d = F.decline_forensics(bars, 3, 5, market_with_tail([0] * 5))
    assert d["label"] is None and d["reason"] == "window_out_of_range"


# ---------------------------------------------------------------- bhav_store.rows: W4a participation fields (additive)
import csv as _csv

FULL_HDR = ["SYMBOL", " SERIES", " DATE1", " PREV_CLOSE", " OPEN_PRICE", " HIGH_PRICE", " LOW_PRICE", " LAST_PRICE", " CLOSE_PRICE",
            " AVG_PRICE", " TTL_TRD_QNTY", " TURNOVER_LACS", " NO_OF_TRADES", " DELIV_QTY", " DELIV_PER"]


def _write(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = _csv.writer(fh); w.writerow(header); w.writerows(rows)


def test_bhav_rows_yield_avg_trades_dq_last_and_keep_the_old_keys(tmp_path):
    import bhav_store as BS
    p = tmp_path / "f.csv"
    _write(p, FULL_HDR, [["AAA", " EQ", "23-Oct-2026", "100", "101", "105", "99", "103.5", "104", "102.5", "1000", "10.25", "50", "400", "40"],
                         ["BBB", " BE", "23-Oct-2026", "10", "10", "11", "9", "10", "10", "10", "100", "0.1", "5", "-", "-"],
                         ["CCC", " EQ", "23-Oct-2026", "10", "10", "11", "9", "10", "10", "x?", "100", "0.1", "5", "7", "7"]])
    rows = {r["sym"]: r for r in BS.rows(str(p))}
    a = rows["AAA"]
    assert (a["avg"], a["trades"], a["dq"], a["last"]) == (102.5, 50.0, 400.0, 103.5)
    assert {"sym", "ser", "prev", "o", "h", "l", "c", "v", "turn", "dp"} <= set(a) and a["c"] == 104.0 and a["turn"] == 10.25 and a["v"] == 1000.0
    assert rows["BBB"]["dq"] is None and rows["BBB"]["avg"] == 10.0          # '-' is None, never 0
    assert "CCC" in rows and rows["CCC"]["avg"] is None and rows["CCC"]["dq"] == 7.0   # an unparseable new field does not drop the row


def test_bhav_rows_udiff_and_missing_columns_give_none(tmp_path):
    import bhav_store as BS
    p = tmp_path / "u.csv"
    _write(p, ["TckrSymb", "SctySrs", "TradDt", "PrvsClsgPric", "OpnPric", "HghPric", "LwPric", "ClsPric", "TtlTradgVol", "TtlTrfVal"],
           [["AAA", "EQ", "2026-10-23", "100", "101", "105", "99", "104", "1000", "1025000"]])
    r = next(BS.rows(str(p)))
    assert r["c"] == 104.0 and r["turn"] == 10.25 and r["avg"] is None and r["dq"] is None and r["trades"] is None and r["last"] is None


# ---------------------------------------------------------------- snipes.footprint hook (W4b)
def _hook_world(n=110, dq_none=False, skip=()):
    dates = ["2026-%02d-%02d" % (1 + k // 28, 1 + k % 28) for k in range(n)]
    seq = [base_bar(k) for k in range(n)]
    seq[-1] = Bar(o=100.0, h=103.0, l=99.5, c=102.5, prev=100.0, avg=101.5, qty=2500, turn=2500 * 101.5 / 1e5, trades=1000, dq=1500)
    days = {}
    for k, d in enumerate(dates):
        if k in skip:
            days[d] = None; continue
        b = seq[k]
        if dq_none:
            b = Bar(o=b.o, h=b.h, l=b.l, c=b.c, prev=b.prev, avg=b.avg, qty=b.qty, turn=b.turn, trades=b.trades, dq=None)
        days[d] = {"AAA": b}
    return dates, seq, days


def test_snipes_footprint_hook_returns_a_20_session_strip_matching_stock_footprint(monkeypatch):
    import snipes as SN
    dates, seq, days = _hook_world()
    monkeypatch.setattr(SN, "_bhav_day", lambda d: days.get(d))
    r = SN.footprint("AAA", dict(dates=dates, high=None, low=None, close=None, turn=None))
    assert r["session"] == dates[-1] and len(r["strip"]) == SN.FOOT_STRIP == 20
    assert [x["d"] for x in r["strip"]] == dates[-20:]
    want = F.stock_footprint(seq, len(seq) - 1)
    assert want["class"] == "ACCUMULATION" and r["latest"] == "ACCUMULATION" and r["strip"][-1]["cls"] == "ACCUMULATION"
    assert r["strip"][-1]["dvz"] == round(want["dvz"], 2) and r["strip"][-1]["tz"] == round(want["tz"], 2) and r["strip"][-1]["ls"] == round(want["LS"], 2)
    assert r["strip"][-5]["cls"] == F.stock_footprint(seq, len(seq) - 5)["class"]
    assert set(r["strip"][0]) == {"d", "cls", "dvz", "tz", "ls"}


def test_snipes_footprint_hook_fails_closed(monkeypatch):
    import snipes as SN
    dates, seq, days = _hook_world()
    monkeypatch.setattr(SN, "_bhav_day", lambda d: days.get(d))
    assert SN.footprint("ZZZ", dict(dates=dates)) is None                    # symbol absent from the bhavcopy
    assert SN.footprint("AAA", {}) is None and SN.footprint("AAA", dict(dates=dates[:10])) is None
    dates2, _, days2 = _hook_world(skip=set(range(0, 100)))
    monkeypatch.setattr(SN, "_bhav_day", lambda d: days2.get(d))
    assert SN.footprint("AAA", dict(dates=dates2)) is None                   # fewer than 20 real bars in the window
    dates3, _, days3 = _hook_world(dq_none=True)
    monkeypatch.setattr(SN, "_bhav_day", lambda d: days3.get(d))
    r = SN.footprint("AAA", dict(dates=dates3))
    assert r["latest"] is None and "dvz" in r["reason"] and all(x["cls"] is None for x in r["strip"])   # no delivery: unclassified, not QUIET


def test_footprint_enters_the_ranking_only_as_the_distribution_tier():
    import snipes as SN
    base = dict(s="X", rs63=80.0, er60=0.5, themeBreadth=60.0, impulseEr=0.4)
    for cls in ("QUIET", "ACCUMULATION", "ABSORPTION", None):          # W3b: only DISTRIBUTION demotes; every other class (and none) ranks as before
        assert SN.rank_key(base) == SN.rank_key(dict(base, footprint=dict(latest=cls, strip=[])))
    assert SN.rank_key(dict(base, footprint=dict(latest="DISTRIBUTION", strip=[])))[2] == 1 > SN.rank_key(base)[2]


def test_snipes_footprint_hook_is_non_fatal(monkeypatch):
    import snipes as SN
    dates, _, _ = _hook_world()

    def boom(d):
        raise OSError("unreadable bhavcopy")
    monkeypatch.setattr(SN, "_bhav_day", boom)
    assert SN.footprint("AAA", dict(dates=dates)) is None and "OSError" in SN.FOOT_LAST_ERROR
