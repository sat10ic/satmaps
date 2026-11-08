from tools.theme_rank_history import build_subindustry_rank_history, rank_universe_hash


def _rows(ranks, grain="sub_industry"):
    names = list(ranks)
    return [
        {"industry": name, "grain": grain, "rank_rs63": rank,
         "rank_universe_size": len(names), "rank_universe_hash": rank_universe_hash(names),
         "rank_source_complete": True, "rank_method": "medianRel63d_desc_v1"}
        for name, rank in ranks.items()
    ]


def _current(ranks):
    return [{"name": name, "rankRs63": rank} for name, rank in ranks.items()]


def test_consecutive_complete_sequence_uses_each_snapshot_universe():
    days = ["2026-09-28", "2026-09-29", "2026-09-30"]
    universe = {"A": 1, "B": 2, "C": 3, "D": 4}
    result = build_subindustry_rank_history(
        days,
        {day: _rows(universe) for day in days[:-1]},
        _current(universe),
        expected_names_by_date={day: list(universe) for day in days},
        session_date=days[-1],
        current_source_complete=True,
    )["A"]
    assert [point["rank"] for point in result["rankHistory"]] == [1, 1, 1]
    assert [point["rankUniverseSize"] for point in result["rankHistory"]] == [4, 4, 4]
    assert result["rankPersist"] == 3


def test_exact_membership_crosscheck_rejects_near_empty_snapshot_without_losing_rank():
    days = ["2026-09-29", "2026-09-30"]
    expected = [f"T{i}" for i in range(1, 187)]
    current = {name: i for i, name in enumerate(expected, 1)}
    historical = {name: i for i, name in enumerate(expected[:5], 1)}
    result = build_subindustry_rank_history(
        days,
        {days[0]: _rows(historical)},
        _current(current),
        expected_names_by_date={days[0]: expected, days[1]: expected},
        session_date=days[1],
        current_source_complete=True,
    )["T1"]
    old = result["rankHistory"][0]
    assert old["rank"] == 1
    assert old["coverageStatus"] == "incomplete"
    assert old["plotRank"] is None
    assert old["observedNameCount"] == 5 and old["expectedNameCount"] == 186
    assert old["quartile"] is None and old["rankUniverseSize"] is None
    assert result["rankPersist"] is None


def test_missing_snapshot_and_bad_rank_are_explicit_gaps():
    days = ["2026-09-28", "2026-09-29", "2026-09-30"]
    expected = ["A", "B", "C"]
    result = build_subindustry_rank_history(
        days,
        {days[0]: _rows({"A": 1, "B": 2, "C": 3}), days[1]: None},
        _current({"A": 1, "B": float("nan"), "C": 3}),
        expected_names_by_date={days[0]: expected, days[1]: expected, days[2]: expected},
        session_date=days[2],
        current_source_complete=True,
    )
    assert result["A"]["rankHistory"][1]["source"] == "missing"
    assert result["A"]["rankHistory"][1]["rank"] is None
    assert result["B"]["rankHistory"][-1]["rank"] is None
    assert result["B"]["rankHistory"][-1]["coverageStatus"] == "incomplete"
    assert result["A"]["rankPersist"] is None


def test_universe_change_is_date_local_and_future_is_excluded():
    days = ["2026-09-29", "2026-09-30", "2026-10-01"]
    old = {"A": 1, "B": 2}
    new = {"A": 1, "B": 2, "C": 3, "D": 4}
    result = build_subindustry_rank_history(
        days,
        {days[0]: _rows(old), days[1]: _rows(new), days[2]: _rows({"A": 99})},
        _current(new),
        expected_names_by_date={days[0]: list(old), days[1]: list(new), days[2]: ["A"]},
        session_date=days[1],
        current_source_complete=True,
    )["A"]
    points = result["rankHistory"]
    assert [point["date"] for point in points] == days[:2]
    assert [point["rankUniverseSize"] for point in points] == [2, 4]
    assert all(point["coverageStatus"] == "complete" for point in points)


def test_wrong_grain_duplicate_or_noncontiguous_ranks_withhold_quartile():
    days = ["2026-09-29", "2026-09-30"]
    duplicate_rows = _rows({"A": 1, "B": 2}) + [{"industry": "A", "grain": "sub_industry", "rank_rs63": 3}]
    result = build_subindustry_rank_history(
        days,
        {days[0]: duplicate_rows},
        _current({"A": 1, "B": 2}),
        expected_names_by_date={days[0]: ["A", "B"], days[1]: ["A", "B"]},
        session_date=days[1],
        current_source_complete=True,
    )
    old_a = result["A"]["rankHistory"][0]
    assert old_a["rank"] is None and old_a["duplicate"] is True
    assert old_a["coverageStatus"] == "incomplete"
    assert result["A"]["rankHistory"][-1]["quartile"] == 0

    wrong_grain = build_subindustry_rank_history(
        days,
        {days[0]: _rows({"A": 1, "B": 2}, grain="industry")},
        _current({"A": 1, "B": 2}),
        expected_names_by_date={days[0]: ["A", "B"], days[1]: ["A", "B"]},
        session_date=days[1],
        current_source_complete=True,
    )
    assert wrong_grain["A"]["rankHistory"][0]["coverageStatus"] == "incomplete"
    assert wrong_grain["A"]["rankHistory"][0]["rank"] is None


def test_legacy_snapshot_keeps_raw_rank_but_withholds_denominator():
    days = ["2026-09-29", "2026-09-30"]
    legacy = [{"industry": f"T{i}", "grain": "sub_industry", "rank_rs63": i} for i in range(1, 6)]
    expected = [f"T{i}" for i in range(1, 187)]
    current = {name: i for i, name in enumerate(expected, 1)}
    result = build_subindustry_rank_history(
        days,
        {days[0]: legacy},
        _current(current),
        session_date=days[1],
        current_source_complete=True,
    )["T1"]
    assert result["rankHistory"][0]["coverageStatus"] == "legacy-unverified"
    assert result["rankHistory"][0]["rank"] == 1
    assert result["rankHistory"][0]["quartile"] is None
    assert result["rankPersist"] is None


def test_truncated_manifest_snapshot_is_incomplete_but_raw_rank_survives():
    days = ["2026-09-29", "2026-09-30"]
    full = _rows({"A": 1, "B": 2, "C": 3, "D": 4})
    truncated = full[:2]
    result = build_subindustry_rank_history(
        days,
        {days[0]: truncated},
        _current({"A": 1, "B": 2, "C": 3, "D": 4}),
        session_date=days[1],
        current_source_complete=True,
    )["A"]
    old = result["rankHistory"][0]
    assert old["rank"] == 1
    assert old["coverageStatus"] == "incomplete"
    assert old["expectedNameCount"] == 4 and old["observedNameCount"] == 2
    assert old["quartile"] is None


def test_new_manifest_without_source_partition_proof_is_not_complete():
    days = ["2026-09-29", "2026-09-30"]
    unproven = _rows({"A": 1, "B": 2})
    for row in unproven:
        row["rank_source_complete"] = False
    result = build_subindustry_rank_history(
        days,
        {days[0]: unproven},
        _current({"A": 1, "B": 2}),
        session_date=days[1],
        current_source_complete=True,
    )["A"]
    assert result["rankHistory"][0]["coverageStatus"] == "incomplete"
    assert result["rankHistory"][0]["quartile"] is None


def test_valid_historical_manifest_is_its_own_expected_universe():
    days = ["2026-09-29", "2026-09-30"]
    prior = _rows({"A": 1, "B": 2})
    result = build_subindustry_rank_history(
        days,
        {days[0]: prior},
        _current({"A": 1, "B": 2}),
        session_date=days[1],
        current_source_complete=True,
    )["A"]
    old = result["rankHistory"][0]
    assert old["coverageStatus"] == "complete"
    assert old["expectedNameCount"] == old["rankUniverseSize"] == 2
    assert old["quartile"] == 0


def test_current_partition_failure_cannot_certify_quartile():
    days = ["2026-09-30"]
    result = build_subindustry_rank_history(
        days,
        {},
        _current({"A": 1, "B": 2}),
        session_date=days[0],
        current_source_complete=False,
    )["A"]["rankHistory"][-1]
    assert result["coverageStatus"] == "incomplete"
    assert result["rank"] == 1
    assert result["plotRank"] is None
    assert result["quartile"] is None


def test_known_incomplete_source_keeps_raw_value_but_plots_gap():
    days = ["2026-09-29", "2026-09-30"]
    result = build_subindustry_rank_history(
        days,
        {days[0]: _rows({"A": 1, "B": 2})},
        _current({"A": 1, "B": 2}),
        session_date=days[1],
        current_source_complete=True,
        known_incomplete_dates={days[0]},
    )["A"]["rankHistory"][0]
    assert result["coverageStatus"] == "known-incomplete-source"
    assert result["rank"] == 1 and result["plotRank"] is None
    assert result["quartile"] is None
