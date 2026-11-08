"""Tests for PE_REGIME_DYNAMICS: Markov transition table + PCA absorption ratio.

Run from the repository root, with PYTHONDONTWRITEBYTECODE=1:
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe -B -m pytest SatMaps/web/tools/test_regime_dynamics.py -q \
      -p no:cacheprovider --basetemp SatMaps/design/agent_briefs/_pyt_ds_mkpca

The two no-look-ahead tests are real-data integration tests:
  - transitions: five sessions are recomputed from the history truncated at that session and the rolling/as-of
    entries must not move;
  - PCA: five sessions (two before the 2015 wide store, three after) are recomputed from one 700-session window
    with every bar after t removed; the row must be identical and the mean pairwise correlation must equal
    market_state._correlation on the same panel.
"""
from __future__ import annotations

import gc
import collections
import itertools
import json
import statistics
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import bhav_store as BS  # noqa: E402
import breadth_regime as BR  # noqa: E402
import market_state as M  # noqa: E402
import regime as RG  # noqa: E402
import regime_dynamics as R  # noqa: E402

TRANS_SAMPLES = ("2011-08-18", "2014-05-16", "2018-10-26", "2020-03-23", "2025-02-28")
PCA_SAMPLES = ("2011-11-15", "2014-05-16", "2018-10-26", "2020-03-23", "2025-02-28")
PCA_KEYS = ("pc1_share", "pc2_share", "pc3_share", "n_names", "n_corr_names", "eig_sum",
            "mean_pairwise_20d", "top_pc2")


# ---------------------------------------------------------------- rule and arithmetic fixtures
def test_state_of_rejects_warmup_and_unknown():
    assert R.state_of({"router": "EXPANDING", "phase": "TREND"}) == "EXPANDING|TREND"
    assert R.state_of({"router": "CHOPPY", "phase": "FLUSH"}) == "CHOPPY|FLUSH"
    assert R.state_of({"router": "UNKNOWN_WARMUP", "phase": "UNKNOWN"}) is None
    assert R.state_of({"router": "UNKNOWN", "phase": "UNKNOWN"}) is None
    assert R.state_of({"router": "EXPANDING", "phase": "UNKNOWN"}) is None
    assert R.state_of({}) is None


def test_transition_rows_sum_to_one_on_fixture_and_output():
    states = ["A", "A", "B", None, "B", "A"]
    block = R.transition_counts(states)
    assert block["counts"] == {"A": {"A": 1, "B": 1}, "B": {"A": 1}}
    assert block["row_totals"] == {"A": 2, "B": 1}
    assert block["n_transitions"] == 3
    for row in block["probs"].values():
        assert abs(sum(row.values()) - 1.0) < 1e-9

    obj = R.read_transitions()
    assert obj, "design/data/regime_transitions.json is missing: rerun regime_dynamics.py"
    blocks = [obj["full"]] + list(obj["by_year"].values()) + list(obj["by_episode"].values())
    for block in blocks:
        for state, row in block["probs"].items():
            assert abs(sum(row.values()) - 1.0) < 1e-5, (state, row)
            assert block["row_totals"][state] == sum(block["counts"][state].values())
        assert block["n_transitions"] == sum(block["row_totals"].values()) or block["n_transitions"] == 0
    assert obj["full"]["n_transitions"] == 3594
    assert obj["full"]["probs"]["CHOPPY|FLUSH"]["CHOPPY|BOUNCE"] > 0


def test_run_length_arithmetic_hand_fixture():
    states = ["A", "A", "A", "B", "B", "A"]
    stats = R.run_stats(states)
    assert stats["A"]["n_runs"] == 1 and stats["A"]["lengths"] == {"3": 1}
    assert stats["A"]["median"] == 3.0 and stats["A"]["mean"] == 3.0
    assert stats["A"]["n_censored"] == 1          # the trailing open A run is not measured
    assert stats["B"]["n_runs"] == 1 and stats["B"]["lengths"] == {"2": 1}
    assert stats["B"]["median"] == 2.0 and stats["B"]["n_censored"] == 0

    hold = R.hold_series(states, horizons=(2,))
    assert hold["hold"]["A"][2][5] == pytest.approx(1 / 3)
    assert hold["n_starts"]["A"][2][5] == 3
    assert hold["hold"]["B"][2][5] == 0.0
    assert hold["n_starts"]["B"][2][5] == 1
    assert hold["hold"]["A"][2][2] == 1.0          # only start u=0 has two future sessions
    assert hold["n_starts"]["A"][2][2] == 1
    assert hold["hold"]["A"][2][1] is None         # no start has two future sessions at t=1

    obj = R.read_transitions()
    if obj:
        a = obj["asof"]["by_session"]
        for session in TRANS_SAMPLES:
            row = a[session]
            assert row["hold"].keys() == {"5", "10", "20"}
            for k in ("5", "10", "20"):
                assert row["hold"][k] is None or 0.0 <= row["hold"][k] <= 1.0


def test_no_look_ahead_transitions(tmp_path):
    full = R.build_transitions()
    stored = R.read_transitions()
    for key in ("full", "by_year", "by_episode", "runs_full", "rolling", "asof"):
        assert stored[key] == full[key], key
    sessions, _states = R.load_state_series()
    hist = R.H.load_history()
    for session in TRANS_SAMPLES:
        assert session in sessions
        cut = sessions.index(session)
        path = tmp_path / f"{session}.jsonl"
        with path.open("w", encoding="utf-8", newline="\n") as fh:
            for s in sessions[:cut + 1]:
                fh.write(json.dumps(hist[s]) + "\n")
        prefix = R.build_transitions(path)
        assert prefix["rolling"]["by_session"][session] == full["rolling"]["by_session"][session], session
        assert prefix["asof"]["by_session"][session] == full["asof"]["by_session"][session], session
        assert prefix["asof"]["by_session"][session] == stored["asof"]["by_session"][session], session
        assert prefix["rolling"]["by_session"][session] == stored["rolling"]["by_session"][session], session


def test_hold_requires_uninterrupted_observable_state():
    hold = R.hold_series(["A", "B", "A", None, "A", "A", "A"], horizons=(2,))
    assert hold["n_starts"]["A"][2][-1] == 2  # starts 0 and 4; unknown invalidates start 2
    assert hold["hold"]["A"][2][-1] == 0.5  # re-entry at 2 is not persistence
    states = ["EXPANDING|TREND", "EXPANDING|TREND", "CHOPPY|FLUSH"]
    rows = R.asof_series(states, ["1", "2", "3"], horizons=(2,))
    assert rows["3"]["by_state"]["EXPANDING|TREND"]["runs"]["lengths"] == {"2": 1}
    assert rows["3"]["by_state"]["CHOPPY|FLUSH"]["runs"]["n_censored"] == 1
    assert rows["3"]["run_censored"] == 1


def test_eigenvalues_sum_to_n():
    rng = np.random.default_rng(7)
    x = rng.normal(size=(160, 35))
    corr = np.corrcoef(x.T)
    names = np.array([f"S{i}" for i in range(35)], dtype=object)
    row = R.pca_from_corr(corr, names, "fixture")
    assert abs(row["eig_sum"] - 35.0) < 1e-6
    assert row["n_names"] == 35 and row["n_corr_names"] == 35
    assert row["pc1_share"] > row["pc2_share"] > row["pc3_share"] > 0
    assert len(row["top_pc2"]) == R.TOP_PC2

    rows = R.read_pca()
    assert rows, "design/data/pca_absorption_history.jsonl is missing: rerun regime_dynamics.py"
    assert min(rows) >= "2011-07-01"
    for session in ("2020-03-23", "2018-01-31", "2022-06-16", "2026-10-30"):
        row = rows.get(session)
        assert row and row["pc1_share"] is not None, session
        assert abs(row["eig_sum"] - row["n_names"]) < 1e-4
        assert row["pc1_share"] > row["pc2_share"] > row["pc3_share"] > 0


def test_no_look_ahead_pca():
    stored = R.read_pca()
    bhav = [str(d)[:10] for d, _p in BS.sessions()]
    etf = RG.etf_symbols()
    for session in PCA_SAMPLES:
        i = bhav.index(session)
        after = bhav[i + 60]
        frames = BR.window_frames(after, sessions=700)
        with_future = RG.panel(frames, upto=after, etf=etf, max_rows=None)
        t = with_future.dates.index(session)
        row_future = R.pca_row(with_future, t, session)
        corr = M._correlation(with_future, t, RG.liquid_row(with_future, t))
        assert corr is not None
        assert row_future["mean_pairwise_20d"] == round(corr[0], 6), session
        assert row_future["n_corr_names"] == corr[1], session
        del with_future

        truncated = {k: v.loc[:session] for k, v in frames.items()}
        no_future = RG.panel(truncated, upto=session, etf=etf, max_rows=None)
        row_past = R.pca_row(no_future, len(no_future.dates) - 1, session)
        assert {k: row_future[k] for k in PCA_KEYS} == {k: row_past[k] for k in PCA_KEYS}, session
        assert {k: row_past[k] for k in PCA_KEYS} == {k: stored[session][k] for k in PCA_KEYS}, session
        assert row_future["n_names"] >= 30
        del frames, truncated, no_future
        gc.collect()


def test_constant_return_name_does_not_discard_finite_universe():
    corr = np.eye(4)
    corr[3, :] = np.nan
    corr[:, 3] = np.nan
    row = R.pca_from_corr(corr, np.array(["A", "B", "C", "CONSTANT"]), "fixture")
    assert row["n_corr_names"] == 4 and row["n_names"] == 3
    assert row["eig_sum"] == 3.0
    assert row["pc1_share"] == pytest.approx(1 / 3, abs=1e-6)


def test_readers_round_trip(tmp_path):
    obj = {"schema": "regime_transitions.v1", "full": {"n_transitions": 0}, "generated_at": "t"}
    p = tmp_path / "transitions.json"
    R.write_transitions(obj, p)
    assert R.read_transitions(p) == obj

    rows = [{"session": "2024-01-03", "pc1_share": 0.3}, {"session": "2024-01-02", "pc1_share": 0.4}]
    q = tmp_path / "pca.jsonl"
    R.write_pca(rows, q)
    out = R.read_pca(q)
    assert list(out) == ["2024-01-02", "2024-01-03"]
    assert out["2024-01-02"]["pc1_share"] == 0.4


def test_independent_stored_counts_runs_and_holds():
    """Check persisted arithmetic by direct enumeration, independent of the builders."""
    sessions, states = R.load_state_series()
    obj = R.read_transitions()
    pairs = [(sessions[i], a, b) for i, (a, b) in enumerate(zip(states, states[1:]))
             if a is not None and b is not None]

    def check(block, selected):
        counts = collections.Counter((a, b) for _, a, b in selected)
        assert sum(counts.values()) == block["n_transitions"]
        actual = {(a, b): n for a, row in block["counts"].items() for b, n in row.items()}
        assert actual == counts

    check(obj["full"], pairs)
    for year, block in obj["by_year"].items():
        check(block, [p for p in pairs if p[0][:4] == year])
    for block in obj["by_episode"].values():
        check(block, [p for p in pairs if block["start"] <= p[0] <= block["end"]])
    groups = [(label, len(list(g))) for label, g in itertools.groupby(states)]
    for label, stats in obj["runs_full"].items():
        lengths = [n for k, n in groups[:-1] if k == label]
        assert stats["lengths"] == dict(collections.Counter(map(str, lengths)))
        assert stats["median"] == statistics.median(lengths)
    for session in TRANS_SAMPLES:
        t = sessions.index(session)
        row = obj["asof"]["by_session"][session]
        for label in R.STATES:
            for k in R.HORIZONS:
                spans = [states[i:i + k + 1] for i in range(t - k + 1)
                         if states[i] == label and None not in states[i:i + k + 1]]
                hits = sum(all(x == label for x in span) for span in spans)
                expected = round(hits / len(spans), 6) if spans else None
                assert row["by_state"][label]["hold"][str(k)] == expected
                assert row["by_state"][label]["n_starts"][str(k)] == len(spans)
    assert list(obj["rolling"]["by_session"]) == sessions
    assert list(obj["asof"]["by_session"]) == sessions
    for row in obj["rolling"]["by_session"].values():
        for probs in row["probs"].values():
            assert sum(probs.values()) == pytest.approx(1.0, abs=1e-5)


def test_pca_complete_calendar_and_all_trace_identities():
    rows = R.read_pca()
    sessions, states = R.load_state_series()
    first = next(d for d, s in zip(sessions, states) if s is not None)
    assert list(rows) == R.H.bhav_sessions(first, sessions[-1])
    for row in rows.values():
        if row["pc1_share"] is None:
            assert row.get("reason") and row["top_pc2"] == []
            continue
        assert row["eig_sum"] == pytest.approx(row["n_names"], abs=1e-4)
        assert 0 <= row["pc3_share"] <= row["pc2_share"] <= row["pc1_share"] <= 1
        assert sum(row[k] for k in ("pc1_share", "pc2_share", "pc3_share")) <= 1.000002
        loadings = [abs(x["loading"]) for x in row["top_pc2"]]
        assert len(loadings) == min(R.TOP_PC2, row["n_names"])
        assert loadings == sorted(loadings, reverse=True)
