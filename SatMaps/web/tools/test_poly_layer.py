"""DATA_POLY_LAYER 2026-11-08: graded funnel shadow, DVWAP120 chip, backdrop words, registry entries, avg_price ingest helpers."""
import importlib.util
import json
import os
import shutil
import tempfile

import footprint as F
import funnel_graded as G


class Bar:
    def __init__(self, c, h=None, l=None, avg=None, dq=None, trades=None):
        self.o = c
        self.c = c
        self.h = h if h is not None else c * 1.01
        self.l = l if l is not None else c * 0.99
        self.avg = avg
        self.dq = dq
        self.trades = trades
        self.prev = None
        self.qty = None
        self.turn = None
        self.sym = None
        self.d = None
        self.auction = False


def _series(n, price=100.0, dq=1000.0, trades=50.0, avg=None):
    out = []
    for k in range(n):
        p = price + 0.05 * k
        out.append(Bar(p, avg=avg, dq=dq, trades=trades))
    return out


# ---------------------------------------------------------------- kernels
def test_trapezoid_and_ramps_edges():
    assert G.ramp_up(65, 65, 95) == 0.0 and G.ramp_up(95, 65, 95) == 1.0
    assert G.ramp_down(1.0, 1.0, 3.5) == 1.0 and G.ramp_down(3.5, 1.0, 3.5) == 0.0
    assert 0.0 < G.trapezoid(0.3, 0.2, 0.45, 1.10, 1.85) < 1.0
    assert G.trapezoid(0.1, 0.2, 0.45, 1.10, 1.85) == 0.0
    assert G.trapezoid(0.8, 0.2, 0.45, 1.10, 1.85) == 1.0
    assert G.trapezoid(2.0, 0.2, 0.45, 1.10, 1.85) == 0.0
    assert G.vdu_kernel(0.9) == 1.0 and G.vdu_kernel(0.2) == 0.0
    assert G.band_kernel(2.0, 0.5, 4.0) == 1.0 and G.band_kernel(5.0, 0.5, 4.0) == 0.0


# ---------------------------------------------------------------- DVWAP120 chip (footprint.dvwap120_at)
def test_dvwap120_is_delivery_weighted_and_falls_back_to_typical_price():
    bars = _series(130, price=100.0, dq=1000.0, trades=50.0, avg=None)
    r = F.dvwap120_at(bars, 129)
    assert r["dvwap120"] is not None
    # delivery equal every day: dvwap is the mean of typical prices over the window
    tp = [(b.h + b.l + b.c) / 3.0 for b in bars[-120:]]
    assert abs(r["dvwap120"] - sum(tp) / len(tp)) < 0.05
    assert r["close_vs_dvwap120_pct"] is not None
    # constant delivery and trades have no variance: the z-scores and the absorption score are not covered, and say so
    assert r["graded_absorption_score"] is None and "absorption_inputs" in r["not_covered"]


def test_dvwap120_uses_avg_price_when_present():
    bars = _series(130, price=100.0, dq=1000.0, trades=50.0, avg=250.0)
    r = F.dvwap120_at(bars, 129)
    assert abs(r["dvwap120"] - 250.0) < 1e-6


def test_dvwap120_fails_closed_with_too_few_observations():
    bars = [None] * 120 + _series(5)
    r = F.dvwap120_at(bars, 124)
    assert r["dvwap120"] is None and r["close_vs_dvwap120_pct"] is None
    assert "dvwap120_observations" in r["not_covered"]
    assert r["dvwap_chip_state"] is None


def test_dvwap120_chip_state_extended_and_labels_are_the_five():
    bars = _series(130, price=100.0, dq=1000.0, trades=50.0)
    bars[-1] = Bar(160.0, dq=1000.0, trades=50.0)     # close far above the cost
    r = F.dvwap120_at(bars, 129)
    assert r["dvwap_chip_state"] == "EXTENDED_ABOVE_DVWAP"
    assert set(F.DVWAP_CHIP_STATES) == {"STEALTH_ACCUM_AT_DVWAP", "BELOW_COST_ABSORBING", "CONSTRUCTIVE_ABOVE_DVWAP",
                                        "EXTENDED_ABOVE_DVWAP", "BELOW_INST_COST_WEAK"}


def test_bar_vwap_fallback_is_typical_price_only_when_avg_missing():
    assert F._bar_vwap(Bar(100.0, avg=None)) == (101.0 + 99.0 + 100.0) / 3.0
    assert F._bar_vwap(Bar(100.0, avg=0.0)) == (101.0 + 99.0 + 100.0) / 3.0
    assert F._bar_vwap(Bar(100.0, avg=99.5)) == 99.5


# ---------------------------------------------------------------- graded funnel
def _row(**kw):
    base = dict(s="AAA", px=100.0, adtv=20.0, adr=4.0, rs=90.0, vduRatio=0.9, vcpContractions=[12.0, 8.0, 6.0],
                plan=dict(pastAdr=0.5, rr=3.0, stopPct=5.0), bucket="ready")
    base.update(kw)
    return base


def test_grade_row_subscores_in_unit_interval_and_named_gaps():
    g = G.grade_row(_row(), {"score": 0.6})
    for k in ("base", "nature", "readiness", "presence"):
        assert 0.0 <= g[k] <= 1.0
    assert 0.0 <= g["score_0_100"] <= 100.0
    for name in ("area_of_interest", "pivot_cuts_in_base", "base_duration_ratio", "depth_duration", "time_compression"):
        assert name in g["not_covered"]
    assert g["presence_state"] == "present"


def test_absent_from_presence_scores_zero_not_a_default():
    g = G.grade_row(_row(), None)
    assert g["presence"] == 0.0 and g["presence_state"] == "absent_from_presence_list"


def test_missing_rs_is_neutral_and_named():
    g = G.grade_row(_row(rs=None), {"score": 0.6})
    assert "rs" in g["not_covered"]
    assert g["nature"] == 1.0          # only the VDU kernel is covered; it scores 1 at 0.9


def test_fillability_booleans_and_unknowns():
    band = dict(series="EQ", band=None)
    b = G.fillability(_row(), band, None, 150000.0, 1.0)
    assert b["series_eq"] is True and b["circuit_lock_clear"] is True and b["turnover_floor"] is True
    assert b["adv_cap_5pct"] is True
    thin = G.fillability(_row(adtv=2.0), band, None, 150000.0, 1.0)
    assert thin["turnover_floor"] is False and not G.fillable(thin)
    be = G.fillability(_row(), dict(series="BE", band=2.0), 100.0, 150000.0, 1.0)
    assert be["series_eq"] is False and not G.fillable(be)
    lock = G.fillability(_row(px=102.0), dict(series="EQ", band=2.0), 100.0, 150000.0, 1.0)
    assert lock["circuit_lock_clear"] is False
    unknown = G.fillability(_row(), None, None, 150000.0, 1.0)
    assert unknown["series_eq"] is None and "circuit_band_row_missing" in unknown["not_covered"] and G.fillable(unknown)


def test_run_shadow_keeps_legacy_list_and_ranks_by_score():
    stocks = {
        "A": _row(s="A", bucket="ready", rs=99.0),
        "B": _row(s="B", bucket="ready", rs=70.0, plan=dict(pastAdr=3.0, rr=2.1, stopPct=5.0)),
        "C": _row(s="C", bucket="almost", rs=98.0),
        "D": _row(s="D", bucket="skip", rs=99.0),
    }
    setups = dict(session="2026-11-06", stocks=stocks, readyAll=["B"])
    res = G.run_shadow(setups, {"A": {"score": 0.9}, "C": {"score": 0.9}}, {}, {}, 150000.0, 1.0)
    ab = res["ab"]
    assert ab["boolean_survivors"] == ["B"]
    assert "D" not in ab["per_row"]                     # outside the cohort
    assert ab["graded_top15"][0] == "A"
    assert set(ab["rescued_by_graded"]) == set(ab["graded_top15"]) - {"B"}
    assert set(ab["graded_top15"]) == {"A", "B", "C"} and ab["dropped_by_graded"] == []   # only 3 fillable names: all in the top 15
    assert set(ab["rescued_by_graded"]) == {"A", "C"}
    ranks = [res["graded"][s]["graded_rank"] for s in ("A", "B", "C")]
    assert sorted(ranks) == [1, 2, 3]
    assert res["graded"]["A"]["rescued_by_graded"] is True and res["graded"]["A"]["legacy_pass"] is False
    assert res["graded"]["B"]["rescued_by_graded"] is False and res["graded"]["B"]["legacy_pass"] is True
    assert "graded_rank" in res["graded"]["A"] and "score_0_100" in res["graded"]["A"]


def test_run_shadow_does_not_rank_unfillable_names():
    stocks = {"X": _row(s="X", bucket="ready", adtv=1.0)}
    res = G.run_shadow(dict(session="s", stocks=stocks, readyAll=["X"]), {}, {}, {}, 150000.0, 1.0)
    assert res["graded"]["X"]["graded_rank"] is None and res["ab"]["graded_top15"] == []


# ---------------------------------------------------------------- backdrop words
def test_backdrop_sentence_omits_nulls_and_has_the_order():
    market = dict(L0=dict(id="L0", word=None, not_covered="no macro"), L1=dict(id="L1", word="calm"),
                  L2=dict(id="L2", word="domestic funds buying"), L3=dict(id="L3", word="choppy-recovering"),
                  L4=dict(id="L4", word="Capital goods leading"), L5=dict(id="L5", word=None))
    row = G.row_backdrop("ZZZ", market, "CHEAT", "setup", {"ZZZ": "bottom carving"}, {}, "2026-11-06", {"CHEAT": "cheat entry"})
    assert row["backdrop_sentence"] == ("Nerves: calm · Domestic funds buying · Market: choppy-recovering · Capital goods leading · "
                                        "Pattern: cheat entry · IPO class: bottom carving")
    assert "unknown" not in row["backdrop_sentence"].lower()
    assert row["L0"] is None and row["L5"] is None
    assert "L0" in row["not_covered"]


def test_l0_is_null_without_a_fresh_observation(tmp_path, monkeypatch):
    p = tmp_path / "DGS10.csv"
    p.write_text("DATE,DGS10\n2026-10-01,4.00\n", encoding="utf-8")
    monkeypatch.setattr(G, "MACRO_US10Y", str(p))
    r = G._l0("2026-11-06")
    assert r["word"] is None and "stale" in r["not_covered"]


def test_l0_words_move_with_the_mean(tmp_path, monkeypatch):
    lines = ["DATE,DGS10"] + [f"2026-10-{d:02d},4.50" for d in range(1, 21)] + ["2026-10-21,4.90"]
    p = tmp_path / "DGS10.csv"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    monkeypatch.setattr(G, "MACRO_US10Y", str(p))
    assert G._l0("2026-10-21")["word"] == "yields rising"


# ---------------------------------------------------------------- registry
def test_sync_registry_adds_untested_entries_with_sources_and_fit_hook_null(tmp_path):
    import registry as REG
    src = os.path.join(REG.SAT, "design", "data", "feature_registry.json")
    dst = tmp_path / "feature_registry.json"
    shutil.copy(src, dst)
    # the live file may already hold these ids (synced by the nightly work); strip them from the copy so the test exercises the add path
    ours = {k for k, *_ in G.REGISTRY_FEATURES} | {k for k, *_ in G.PRESENCE_REG_FEATURES}
    doc = json.load(open(dst, encoding="utf-8"))
    doc["features"] = [f for f in doc["features"] if f.get("id") not in ours]
    json.dump(doc, open(dst, "w", encoding="utf-8"))
    added = G.sync_registry(str(dst))
    assert len(added) == len(G.REGISTRY_FEATURES) + len(G.PRESENCE_REG_FEATURES)
    doc = json.load(open(dst, encoding="utf-8"))
    byid = {f["id"]: f for f in doc["features"]}
    for fid in added:
        e = byid[fid]
        assert e["status"] == "UNTESTED" and e["fit_hook"] is None and e["source"]
    again = G.sync_registry(str(dst))
    assert again == []                                # never edits or duplicates


# ---------------------------------------------------------------- avg_price ingest helpers (chartforge builder)
def _load_builder():
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "..", "..", "..", "chartforge", "tools", "build_bhavcopy_db.py")
    spec = importlib.util.spec_from_file_location("build_bhavcopy_db_test", os.path.normpath(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_avg_price_ingest_keeps_only_positive_values_and_detects_source():
    B = _load_builder()
    assert B._pos_or_none(0.0) is None and B._pos_or_none(None) is None and B._pos_or_none(12.5) == 12.5
    d = tempfile.mkdtemp()
    try:
        with_avg = os.path.join(d, "with.csv")
        without = os.path.join(d, "without.csv")
        hdr = ("SYMBOL, SERIES, DATE1, PREV_CLOSE, OPEN_PRICE, HIGH_PRICE, LOW_PRICE, CLOSE_PRICE, AVG_PRICE, TTL_TRD_QNTY, "
               "TURNOVER_LACS, NO_OF_TRADES, DELIV_QTY, DELIV_PER\n")
        with open(with_avg, "w", encoding="utf-8", newline="") as fh:
            fh.write(hdr + "AAA, EQ, 01-Jan-2026, 9, 9, 11, 9, 10, 9.9, 100, 10, 5, 60, 60\n")
        with open(without, "w", encoding="utf-8", newline="") as fh:
            fh.write(hdr + "AAA, EQ, 01-Jan-2015, 9, 9, 11, 9, 10, 0, 100, 10, 5, 60, 60\n")
        assert B.source_has_avg_price([with_avg]) is True
        assert B.source_has_avg_price([without]) is False
        rows = B.parse_file(__import__("pathlib").Path(with_avg))
        assert rows and rows[0]["avg_price"] == 9.9
    finally:
        shutil.rmtree(d, ignore_errors=True)
