"""Tests for the canonical as-of router history (web/tools/market_state_history.py).

Run from SatMaps/:
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe -m pytest web/tools/test_market_state_history.py -q \
      -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_router

The real-data no-look-ahead test recomputes five sampled sessions twice (70 bars removed / 60 bars appended). It is
deliberately an integration test: the point is to catch a non-causal reader on the actual bhav store and index feed.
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

import market_state as M  # noqa: E402
import market_state_history as H  # noqa: E402

SAMPLES = {
    "flush": "2024-01-17",          # dsf 0, index 200-SMA still short
    "reclaim": "2024-01-29",        # post-flush 4-step reclaim completed: bridge on, EXPANDING / BOUNCE
    "trend": "2024-09-06",          # EXPANDING / TREND
    "failed_rally": "2024-10-08",   # CHOPPY / FAILED_RALLY
    "rotation": "2025-05-13",       # CHOPPY / ROTATION
}


def _computed_row(**overrides) -> dict:
    row = {
        "known": True, "close": 100.0, "sma200": 100.0, "ema21": 100.0, "ema20": 100.0, "ema10": 100.0,
        "cycle_r81": "ON", "dsf": 5, "state": "CHOPPY", "state_r55": "CHOPPY", "phase": "ROTATION",
        "breadth": {"pct_above_50d": 50.0}, "vix": {"close": 15.0},
    }
    row.update(overrides)
    return row


def _bdays(start: str, n: int) -> list:
    d0 = dt.date.fromisoformat(start)
    out, d = [], d0
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def _key(row: dict) -> tuple:
    return (row["router"], row["phase"], row["days_since_flush"], row["variant_R55"])


# ---------------------------------------------------------------- warm-up labels
def test_warmup_label_names_the_short_index_input():
    days = _bdays("2024-01-01", 5)
    row = _computed_row(sma200=None, state="UNKNOWN", phase="UNKNOWN", dsf=5)
    warm, gaps = H._warmup_and_gaps(days[-1], row, days, days)
    assert gaps == []
    assert any("200-session SMA" in x and "5 of 200" in x for x in warm)
    assert H._row_from_computed(days[-1], row, days, days, "t")["router"] == "UNKNOWN_WARMUP"


def test_bridge_can_keep_router_known_during_index_warmup_but_warmup_is_disclosed():
    days = _bdays("2024-01-01", 5)
    row = _computed_row(sma200=None, state="EXPANDING", phase="BOUNCE")
    out = H._row_from_computed(days[-1], row, days, days, "t")
    assert out["router"] == "EXPANDING"
    assert any("200-session SMA" in x for x in out["warmup_inputs"])


def test_missing_current_index_row_is_a_gap_not_warmup():
    idx = _bdays("2024-01-01", 5)
    bhav = idx + ["2024-01-08"]
    row = _computed_row(close=None, state="UNKNOWN", phase="UNKNOWN")
    out = H._row_from_computed("2024-01-08", row, idx, bhav, "t")
    assert out["router"] == "UNKNOWN"
    assert out["warmup_inputs"] == []
    assert any("feed ends 2024-01-05" in x for x in out["input_gaps"])


def test_short_w3_history_is_named():
    days = _bdays("2024-01-01", 5)
    row = _computed_row(known=False, state="UNKNOWN", phase="UNKNOWN")
    warm, _gaps = H._warmup_and_gaps(days[-1], row, days, days)
    assert any("W3 flush rule" in x for x in warm)


# ---------------------------------------------------------------- persisted priority and file round trip
def _nightly_payload(session: str) -> dict:
    return {
        "schema": "market_state.v1", "session": session, "built_at": "2026-11-04T17:07:04+05:30",
        "router": {"state": {"value": "CHOPPY"}, "index_close": {"value": 21895.9},
                   "variants": {"R55": {"value": "CHOPPY"}}},
        "phase": {"value": "FAILED_RALLY"}, "days_since_flush": {"value": 4},
        "breadth": {"pct_above_50d": {"value": 22.8}}, "vix": {"close": {"value": 15.3}},
    }


def test_persisted_nightly_row_wins(tmp_path, monkeypatch):
    monkeypatch.setattr(H, "PERSISTED_DIR", tmp_path)
    (tmp_path / "2026-10-30.json").write_text(json.dumps(_nightly_payload("2026-10-30")), encoding="utf-8")
    out = H._persisted_row("2026-10-30", [], [])
    assert out["provenance"] == "persisted"
    assert (out["router"], out["phase"], out["days_since_flush"], out["variant_R55"]) == ("CHOPPY", "FAILED_RALLY", 4, "CHOPPY")
    assert out["inputs_asof"] == {"index_last": 21895.9, "breadth_last": 22.8, "vix_last": 15.3}
    assert H._persisted_row("2026-10-31", [], []) is None


def test_history_round_trip_and_router_map(tmp_path):
    rows = [
        {"session": "2024-01-02", "router": "UNKNOWN_WARMUP", "phase": "BOUNCE"},
        {"session": "2024-01-03", "router": "EXPANDING", "phase": "TREND"},
    ]
    path = tmp_path / "hist.jsonl"
    H.write_history(rows, path)
    loaded = H.load_history(path)
    assert list(loaded) == ["2024-01-02", "2024-01-03"]
    assert H.router_map(path) == {"2024-01-02": "UNKNOWN", "2024-01-03": "EXPANDING"}
    assert path.read_text(encoding="utf-8").count("\n") == 2


def test_history_rows_match_persisted_nightly_files():
    hist = H.load_history()
    assert hist, "design/data/market_state_history_asof.jsonl is missing: rerun market_state_history.py"
    checked = 0
    for path in sorted(H.PERSISTED_DIR.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        session = str(payload.get("session") or path.stem)[:10]
        if session not in hist:
            continue
        row = hist[session]
        persisted = (
            ((payload.get("router") or {}).get("state") or {}).get("value"),
            ((payload.get("phase") or {}).get("value")),
            ((payload.get("days_since_flush") or {}).get("value")),
        )
        assert (row["router"], row["phase"], row["days_since_flush"]) == persisted, session
        checked += 1
    assert checked >= 1


# ---------------------------------------------------------------- real-data no-look-ahead
def test_samples_cover_a_flush_and_a_reclaim():
    rows = H.load_history()
    assert rows[SAMPLES["flush"]]["days_since_flush"] == 0
    assert rows[SAMPLES["reclaim"]]["router"] == "EXPANDING"
    assert rows[SAMPLES["reclaim"]]["phase"] == "BOUNCE"


def _truncate_inputs(inp, session: str):
    """The same input object with every observation after `session` removed (bars, index, VIX, FII, filings)."""
    return M.Inputs(
        frames={k: v.loc[:session] for k, v in inp.frames.items()},
        etf=inp.etf,
        index={d: v for d, v in inp.index.items() if d <= session},
        vix={d: v for d, v in inp.vix.items() if d <= session},
        fii={d: v for d, v in inp.fii.items() if d <= session},
        results=[(d, s) for d, s in inp.results if d <= session],
        industry=inp.industry, holidays=inp.holidays, sources=inp.sources,
    )


@pytest.mark.parametrize("label", sorted(SAMPLES))
def test_no_look_ahead_remove_and_append_real_data(label):
    """The row for t is identical with bars after t removed (pass ends at t) and appended (pass ends at t+60).

    One `Inputs` snapshot is loaded at t+60 and then truncated, so a concurrent nightly writing the bhav memmaps cannot
    make the two routes read different data. The row extraction is the same helper the history builder uses.
    """
    session = SAMPLES[label]
    sessions = H.all_bhav_sessions()
    i = sessions.index(session)
    after = sessions[i + 60]
    inp = M.load_inputs(after)
    index_dates = sorted(inp.index)
    bhav_dates = H.all_bhav_sessions()
    with_future = H._row_from_computed(
        session, {r["date"]: r for r in M.compute_series(inp, upto=after)}[session],
        index_dates, bhav_dates, "t")
    no_future = H._row_from_computed(
        session, {r["date"]: r for r in M.compute_series(_truncate_inputs(inp, session), upto=session)}[session],
        index_dates, bhav_dates, "t")
    assert _key(with_future) == _key(no_future), (label, session, _key(no_future), _key(with_future))
    if label == "flush":
        assert no_future["days_since_flush"] == 0
    if label == "reclaim":
        assert (no_future["router"], no_future["phase"]) == ("EXPANDING", "BOUNCE")
