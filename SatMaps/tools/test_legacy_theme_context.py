import pandas as pd

import build_theme_matrix as builder


def test_legacy_rank_delta_tokens_and_aggregates_remain_compatible(tmp_path, monkeypatch):
    history = tmp_path / "themes"
    history.mkdir()
    files = [history / f"2026-01-{day:02d}.parquet" for day in range(1, 12)]
    for path in files:
        path.touch()

    past5 = pd.DataFrame([
        {"industry": "A", "rank_rs63": 12, "rank_rs20": 1},
        {"industry": "B", "rank_rs63": 1, "rank_rs20": 1},
        {"industry": "C", "rank_rs63": 3, "rank_rs20": 3},
        {"industry": "D", "rank_rs63": 4, "rank_rs20": 4},
    ])
    past10 = pd.DataFrame([
        {"industry": "A", "rank_rs63": 8, "rank_rs20": 3},
        {"industry": "B", "rank_rs63": 4, "rank_rs20": 1},
        {"industry": "C", "rank_rs63": 3, "rank_rs20": 3},
        {"industry": "D", "rank_rs63": 4, "rank_rs20": 4},
    ])

    def read_parquet(path):
        if path == files[-6]:
            return past5.copy()
        if path == files[-11]:
            return past10.copy()
        raise AssertionError(f"unexpected legacy snapshot read: {path}")

    monkeypatch.setattr(builder.pd, "read_parquet", read_parquet)
    subs = [
        {"name": "A", "ind": "Industry", "sector": "Sector", "rankRs63": 1,
         "rankRs20": 1, "rankDelta5d": None, "stateToken": "\u2014"},
        {"name": "B", "ind": "Industry", "sector": "Sector", "rankRs63": 2,
         "rankRs20": 4, "rankDelta5d": None, "stateToken": "\u2014"},
        {"name": "C", "ind": "Other", "sector": "Sector", "rankRs63": 3,
         "rankRs20": 3, "rankDelta5d": None, "stateToken": "\u2014"},
        {"name": "D", "ind": "Other", "sector": "Sector", "rankRs63": 4,
         "rankRs20": 2, "rankDelta5d": None, "stateToken": "\u2014"},
    ]
    industries = [
        {"name": "Industry", "rankDelta5d": None, "stateToken": "\u2014"},
        {"name": "Other", "rankDelta5d": None, "stateToken": "\u2014"},
    ]
    sectors = [{"name": "Sector", "rankDelta5d": None, "stateToken": "\u2014"}]

    builder.apply_legacy_theme_rank_context(subs, industries, sectors, history)

    assert (subs[0]["rankDelta5d"], subs[0]["stateToken"]) == (11, "PERSIST")
    assert (subs[1]["rankDelta5d"], subs[1]["stateToken"]) == (-1, "DETER")
    # Existing aggregation priority is DETER over PERSIST; rank-change median is unchanged.
    assert (industries[0]["rankDelta5d"], industries[0]["stateToken"]) == (5, "DETER")
    # ACCEL retains first priority when several sub-industry tokens coexist.
    assert sectors[0]["stateToken"] == "ACCEL"


def test_history_decoration_adds_separate_fields_without_overwriting_legacy_inputs():
    from tools.theme_rank_history import build_subindustry_rank_history

    theme = {"name": "A", "rankRs63": 1, "rankDelta5d": 11, "stateToken": "PERSIST"}
    before = (theme["rankDelta5d"], theme["stateToken"])
    history = build_subindustry_rank_history(
        ["2026-09-29", "2026-09-30"],
        {"2026-09-29": [{"industry": "A", "grain": "sub_industry", "rank_rs63": 1}]},
        [{"name": "A", "rankRs63": 1}],
        session_date="2026-09-30",
        current_source_complete=False,
    )["A"]
    theme.update(history)
    theme["rankHistoryDelta5ObservedSessions"] = None
    theme["rankHistoryStateToken"] = None
    assert (theme["rankDelta5d"], theme["stateToken"]) == before
    assert theme["rankHistoryStateToken"] is None
    assert theme["rankHistory"][-1]["coverageStatus"] == "incomplete"
