"""Tests for the R0 breadth regime and the router-history extension paths.

Run from SatMaps/:
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe -m pytest web/tools/test_breadth_regime.py -q \
      -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_r0

The no-look-ahead test is a real-data integration test: five sessions (two before the 2015 wide store, three after)
are recomputed from one 700-session window with every bar after t removed and compared field by field.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import breadth_regime as B  # noqa: E402
import market_state_history as H  # noqa: E402
import regime as RG  # noqa: E402

SAMPLES = {
    "csv_2011": "2011-08-18",       # bhav CSVs only (wide memmap starts 2015)
    "csv_2014": "2014-05-16",       # 2014 rally, still CSVs
    "memmap_2018": "2018-10-26",    # small-cap crash
    "memmap_2020": "2020-03-23",    # COVID low
    "memmap_2025": "2025-02-28",    # small/mid-cap correction
}
METRIC_KEYS = ("universe", "pct_above_50d", "pct_above_200d", "mean_return_pct", "median_return_pct",
               "new_52w_highs", "new_52w_lows", "net_new_52w_highs", "hilo_universe")


# ---------------------------------------------------------------- readers and label rule
def test_reader_round_trip_and_breadth_map(tmp_path):
    rows = [
        {"session": "2024-01-02", "label": "UNKNOWN_WARMUP"},
        {"session": "2024-01-03", "label": "EXPANDING"},
        {"session": "2024-01-04", "label": "UNKNOWN_DATA"},
    ]
    path = tmp_path / "breadth.jsonl"
    B.write_history(rows, path)
    loaded = B.load_history(path)
    assert list(loaded) == ["2024-01-02", "2024-01-03", "2024-01-04"]
    assert B.breadth_map(path) == {"2024-01-02": "UNKNOWN", "2024-01-03": "EXPANDING", "2024-01-04": "UNKNOWN"}
    assert path.read_text(encoding="utf-8").count("\n") == 3


def test_label_rule_is_the_documented_three_state_rule():
    assert B.label_at(110.0, 105.0, 100.0, 60.0) == "EXPANDING"
    assert B.label_at(90.0, 95.0, 100.0, 40.0) == "CONTRACTING"
    assert B.label_at(110.0, 105.0, 100.0, 40.0) == "NEUTRAL"      # price up, breadth not
    assert B.label_at(90.0, 95.0, 100.0, 60.0) == "NEUTRAL"        # price down, breadth not
    assert B.label_at(110.0, 95.0, 100.0, 60.0) == "NEUTRAL"       # no 50>200 confirmation
    assert B.label_at(110.0, 105.0, None, 60.0) == "UNKNOWN_WARMUP"
    assert B.label_at(110.0, 105.0, 100.0, None) == "UNKNOWN_DATA"


def test_append_does_not_change_earlier_breadth_rows():
    start = dt.date(2020, 1, 1)
    sessions, d = [], start
    while len(sessions) < 400:
        if d.weekday() < 5:
            sessions.append(d.isoformat())
        d += dt.timedelta(days=1)
    rows = [{"session": s, "_mean": 0.001 * ((i % 5) - 2), "_median": 0.0005 * ((i % 5) - 2),
             "pct_above_50d": 45.0 + (i % 20)} for i, s in enumerate(sessions)]
    short = B.finalize([dict(r) for r in rows[:300]], "t")
    long = B.finalize([dict(r) for r in rows], "t")
    assert [(r["eq_index"], r["median_eq_index"], r["label"]) for r in long[:300]] == \
           [(r["eq_index"], r["median_eq_index"], r["label"]) for r in short]


def test_history_file_covers_2010_and_marks_the_2022_data_gap():
    rows = B.load_history()
    assert rows, "design/data/breadth_regime_history.jsonl is missing: rerun breadth_regime.py"
    assert min(rows) == B.START
    assert len(rows) >= 4000
    assert rows["2022-05-04"]["label"] == "UNKNOWN_DATA"
    assert B.breadth_map()["2022-05-04"] == "UNKNOWN"
    assert rows["2014-12-31"]["label"] in B.LABELS


# ---------------------------------------------------------------- no look-ahead (5 real sessions)
@pytest.mark.parametrize("label", sorted(SAMPLES))
def test_no_look_ahead_breadth_metrics(label):
    import bhav_store as BS
    session = SAMPLES[label]
    sessions = [d for d, _p in BS.sessions()]
    i = sessions.index(session)
    after = sessions[i + 60]
    frames = B.window_frames(after, sessions=B.WINDOW)
    etf = RG.etf_symbols()
    with_future = B.session_metrics(RG.panel(frames, upto=after, etf=etf, max_rows=None), [session])[0]
    truncated = {k: v.loc[:session] for k, v in frames.items()}
    no_future = B.session_metrics(RG.panel(truncated, upto=session, etf=etf, max_rows=None), [session])[0]
    assert {k: with_future[k] for k in METRIC_KEYS} == {k: no_future[k] for k in METRIC_KEYS}, (label, session)
    assert with_future["universe"] > 0
    if label in ("memmap_2018", "memmap_2020", "memmap_2025"):
        assert with_future["pct_above_200d"] is not None


# ---------------------------------------------------------------- router extension
def test_router_extend_preserves_existing_rows(tmp_path, monkeypatch):
    path = tmp_path / "hist.jsonl"
    existing = [
        {"session": "2024-01-02", "router": "EXPANDING", "phase": "TREND"},
        {"session": "2024-01-03", "router": "CHOPPY", "phase": "ROTATION"},
    ]
    H.write_history(existing, path)
    calendar = ["2023-12-20", "2023-12-21", "2023-12-26", "2023-12-27", "2023-12-28", "2023-12-29",
                "2024-01-01", "2024-01-02", "2024-01-03"]
    earlier = [{"session": "2023-12-28", "router": "CHOPPY", "phase": "BOUNCE"},
               {"session": "2023-12-29", "router": "CHOPPY", "phase": "BOUNCE"}]
    seen = {}

    def fake_compute(start, end, chunk, **kw):
        seen.update(start=start, end=end)
        return {"rows": earlier, "sessions": len(earlier), "first": earlier[0]["session"],
                "last": earlier[-1]["session"], "router_counts": {}, "phase_counts": {}}

    monkeypatch.setattr(H, "all_bhav_sessions", lambda: calendar)
    monkeypatch.setattr(H, "compute_history", fake_compute)
    out = H.extend_history("2023-12-01", None, path=path)
    assert seen == {"start": "2023-12-01", "end": "2024-01-01"}   # stops before the current first row
    loaded = H.load_history(path)
    assert list(loaded) == ["2023-12-28", "2023-12-29", "2024-01-02", "2024-01-03"]
    assert loaded["2024-01-02"] == existing[0] and loaded["2024-01-03"] == existing[1]
    assert out["rows_added"] == 2 and out["rows_existing"] == 2


def test_router_window_uses_csvs_before_the_wide_store():
    bd = H.all_bhav_sessions()
    inp = H._inputs_with_window("2014-06-02", bd, sessions=H.CHUNK + RG.LOAD_SESSIONS)
    ix = [str(d)[:10] for d in inp.frames["close"].index]
    assert ix[-1] == "2014-06-02"
    assert len(ix) > RG.LOAD_SESSIONS
    assert inp.index.get("2014-06-02") is not None
