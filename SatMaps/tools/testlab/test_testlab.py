"""Phase D infrastructure tests. All prices, dates and outcomes are invented."""
from datetime import date, timedelta
import json
from pathlib import Path

import pytest


def signal(symbol="A", day="2020-01-01", rank=1, final_r=1, adtv_rs=10_000_000):
    from tools.testlab.portfolio_sim import Signal, RBar
    start = date.fromisoformat(day)
    path = tuple(RBar((start + timedelta(days=i)).isoformat(),
                      max(.3, final_r), min(.1, final_r), final_r)
                 for i in range(1, 6))
    return Signal(day, symbol, 100, 90, "hold5", path, adtv_rs, rank)


def test_drawdown_hand_calculation():
    from tools.testlab.portfolio_sim import performance
    stats = performance([150_000, 153_000, 151_500, 148_500, 150_000],
                        [3000, -1500, -3000, 1500], 1500)
    assert stats["max_drawdown_rs"] == 4500
    assert stats["max_drawdown_pct"] == pytest.approx(100 * (1 - 148500 / 153000))
    assert stats["max_drawdown_r"] == 3
    assert stats["longest_losing_streak"] == 2
    assert stats["worst_20_trade_window"] is None


def test_daily_cap_and_deterministic_ties():
    from tools.testlab.portfolio_sim import simulate
    candidates = [signal("C", rank=2), signal("B"), signal("A")]
    result = simulate(candidates)
    assert [p["symbol"] for p in result["trades"]] == ["A", "B"]
    assert result == simulate(reversed(candidates))
    assert result["skipped"][0]["reason"] == "daily_entry_limit"


def test_heat_cap_and_six_position_cap():
    from tools.testlab.portfolio_sim import simulate, Limits
    candidates = [signal(str(i)) for i in range(9)]
    heat = simulate(candidates, limits=Limits(max_new_entries=20))
    assert max(p["heat_rs"] for p in heat["equity_curve"]) <= 7500
    assert len(heat["trades"]) == 5
    assert {s["reason"] for s in heat["skipped"]} == {"heat_limit"}
    positions = simulate(candidates, limits=Limits(risk_pct=.5, max_new_entries=20))
    assert max(p["open_positions"] for p in positions["equity_curve"]) == 6
    assert len(positions["trades"]) == 6
    assert {s["reason"] for s in positions["skipped"]} == {"position_limit"}


def test_costs_match_production_resolver_and_liquidity_brake():
    from tools.testlab.portfolio_sim import simulate
    import snipe_ledger
    s = signal(adtv_rs=20_000)
    result = simulate([s], size_brake=lambda candidate, closed: .5)
    trade = result["trades"][0]
    assert trade["shares"] == 20  # 10% ADTV = Rs 2,000
    # M1: the book costs each name by its liquidity tier; Rs 20,000 ADTV is the lt10cr tier, so the production resolver is called with that tier too
    tier = snipe_ledger.liquidity_tier_cr(20_000 / 1e7)
    outcome = snipe_ledger.resolve_trade(100, 90, [110]*5, [101]*5, [110]*5, "hold5", liquidity_tier=tier)
    assert trade["net_r"] == outcome["netR"]
    assert trade["pnl_rs"] == pytest.approx(20 * 10 * outcome["netR"])
    assert result["equity_curve"][-1]["equity_rs"] == pytest.approx(150000 + 20 * 10 * outcome["netR"])
    assert simulate([signal()], size_brake=lambda candidate, closed: 0)["skipped"][0]["reason"] == "size_brake"


def test_no_future_stop_or_profit_affects_admission():
    from tools.testlab.portfolio_sim import simulate
    losing = signal("A", final_r=-1)
    winning = signal("B")
    result = simulate([winning, losing])
    assert result["equity_curve"][1]["open_positions"] == 2
    assert result["trades"][0]["symbol"] == "A"
    assert result["trades"][0]["exit"] == "stop"


def test_brake_sees_only_entry_information_and_closed_history():
    from tools.testlab.portfolio_sim import simulate
    def brake(context, history):
        assert not hasattr(context, "r_path")
        assert not history
        return .5
    trade = simulate([signal()], size_brake=brake)["trades"][0]
    assert trade["shares"] == 75
    assert trade["risk_rs"] == 750


def test_cash_cap_and_unresolved_positions():
    from dataclasses import replace
    from tools.testlab.portfolio_sim import simulate
    s = signal()
    expensive = replace(s, entry=1000, stop=999)
    result = simulate([expensive])
    assert result["trades"][0]["shares"] < 150  # cash also reserves ledger round-trip costs
    pending = simulate([replace(s, r_path=s.r_path[:2])])
    assert not pending["trades"]
    assert len(pending["open_positions"]) == 1


def test_invalid_inputs_and_duplicate_signals_fail_closed():
    from dataclasses import replace
    from tools.testlab.portfolio_sim import simulate, Limits
    with pytest.raises(ValueError):
        Limits(heat_pct=6)
    with pytest.raises(ValueError):
        simulate([signal(), signal()])
    with pytest.raises(ValueError):
        simulate([replace(signal(), adtv_rs=float('nan'))])
    with pytest.raises(ValueError):
        simulate([signal()], size_brake=lambda context, history: 1.1)


def test_worst_twenty_and_exposure():
    from tools.testlab.portfolio_sim import performance, simulate
    assert performance([150000], [-10]*20 + [100], 1500)["worst_20_trade_window"]["pnl_rs"] == -200
    result = simulate([signal()])
    assert 0 < result["exposure"]["time_in_market_pct"] <= 100
    assert 0 < result["exposure"]["average_gross_pct"] <= 100


def test_shrink_small_noisy_cell():
    from tools.testlab.grid import shrink_means
    # Means 0,1,4; sampling variances .01,.01,9. MOM tau^2=1.33.
    shrunk = shrink_means([0, 1, 4], [.01, .01, 9], parent_mean=.5)
    assert .5 < shrunk[2] < 4
    assert abs(shrunk[2] - .5) < abs(shrunk[1] - .5) * 3


def test_bh_known_example():
    from tools.testlab.grid import bh_qvalues
    # Sorted p*m/r = .005,.025,.0666667,.05,.2; reverse cumulative min.
    assert bh_qvalues([.01, .04, .03, .002, .20]) == pytest.approx([.025, .05, .05, .01, .20])


def test_bootstrap_clusters_identical_signal_dates():
    from tools.testlab.grid import bootstrap_ci
    # Replication within each equally sized date cluster leaves its mean distribution unchanged.
    rs, dates = [0]*4 + [1]*4 + [2]*4, ["a"]*4 + ["b"]*4 + ["c"]*4
    assert bootstrap_ci(rs, dates, boots=200) == bootstrap_ci(rs*2, dates*2, boots=200)


def test_interaction_keys_and_month_end_holdout():
    from tools.testlab.grid import cell_keys, holdout_start
    axes = {"archetype": archetype, "regime": regime_axis, "footprint": footprint_axis}
    keys = cell_keys(synthetic_rows()[0], axes)
    assert len([c for c in keys if len(c) == 2]) == 3
    assert len([c for c in keys if len(c) == 3]) == 1
    assert holdout_start("2020-12-31") == "2020-09-01"
    assert holdout_start("2020-06-30") == "2020-03-01"


def test_walk_forward_purges_unresolved_and_holdout():
    from tools.testlab.grid import walk_forward_splits
    rows = [{"date": f"2020-{m:02d}-01", "resolved_date": f"2020-{m:02d}-02"} for m in range(1, 13)]
    rows[2]["resolved_date"] = "2020-05-01"
    splits = walk_forward_splits(rows, window_end="2020-12-31", min_train_dates=3, test_dates=2)
    assert splits
    previous = set()
    for split in splits:
        assert previous <= set(split["train"])
        previous = set(split["train"])
        assert max(rows[i]["resolved_date"] for i in split["train"]) < split["test_start"]
        assert all(rows[i]["date"] < "2020-09-01" for i in split["train"] + split["test"])
        assert all(rows[i]["resolved_date"] < split["test_end"] for i in split["test"])


def grid_setup(tmp_path):
    from tools.testlab.grid import GridConfig, PassBars, registration_record
    from tools.testlab.prereg import write_registration
    axes = {"archetype": archetype, "regime": regime_axis, "footprint": footprint_axis}
    cells = ((('archetype', 'LP'), ('regime', 'STRIKE')),
             (('archetype', 'LP'), ('regime', 'STRIKE'), ('footprint', 'ACCUMULATION')))
    config = GridConfig("2020-01-01", "2020-12-31", cells,
                        bars=PassBars(cvar_floor_r=-2), min_train_dates=10, test_dates=10, boots=200)
    record = registration_record(axes, config)
    path = write_registration(record, "synthetic", directory=tmp_path)
    return axes, config, path


def archetype(row):
    return row["archetype"]


def regime_axis(row):
    return row["regime"]


def footprint_axis(row):
    return row["footprint"]


def synthetic_rows():
    return [{"trade_id": f"synthetic-{i}",
             "date": (date(2020, 1, 1) + timedelta(days=i)).isoformat(),
             "resolved_date": (date(2020, 1, 1) + timedelta(days=i)).isoformat(),
             "net_r": .8 + (i % 3) * .1, "baseline_r": .2,
             "archetype": "LP", "regime": "STRIKE", "footprint": "ACCUMULATION"}
            for i in range(366)]


def test_prereg_missing_and_code_mismatch_refuse(tmp_path):
    from tools.testlab.prereg import build_record, require_registration, write_registration
    code = tmp_path / "synthetic.py"
    code.write_text("fixture = 1\n", encoding="utf-8")
    kwargs = dict(cells=[[["a", "x"], ["b", "y"]]], pass_bars={"n": 100},
                  code_paths=[code], data_window={"start": "2020-01-01", "end": "2020-12-31"})
    record = build_record(**kwargs)
    path = write_registration(record, "fixture", directory=tmp_path / "prereg")
    assert require_registration(path, record)
    code.write_text("fixture = 2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="(?i)chang|mismatch"):
        require_registration(path, build_record(**kwargs))
    with pytest.raises(ValueError):
        require_registration(tmp_path / "missing.json", record)
    damaged = json.loads(path.read_text(encoding="utf-8"))
    damaged["pass_bars"] = {"n": 1}
    path.write_text(json.dumps(damaged), encoding="utf-8")
    with pytest.raises(ValueError):
        require_registration(path, record)


def test_grid_holdout_is_sealed_until_final_and_promotions(tmp_path):
    from tools.testlab.grid import run_grid
    from tools.testlab.promote import propose_updates, write_proposal
    axes, config, path = grid_setup(tmp_path)
    rows = synthetic_rows()
    dev = run_grid(rows, axes, config, prereg_path=path)
    assert not dev["final"]
    assert all(r["status"] != "PROVEN" for r in dev["rows"])
    class Sealed(dict):
        def __getitem__(self, key):
            if key != "date":
                raise AssertionError("holdout touched")
            return super().__getitem__(key)
    sealed = [r if r["date"] < "2020-09-01" else Sealed(r) for r in rows]
    assert run_grid(sealed, axes, config, prereg_path=path) == dev
    final = run_grid(rows, axes, config, prereg_path=path, final=True)
    assert all(r["status"] == "PROVEN" for r in final["rows"])
    proposal = propose_updates(final, preregistration_id="synthetic")
    assert len(proposal["updates"]) == 2
    out = write_proposal(proposal, tmp_path / "feature_registry.PROPOSAL.json")
    assert out.exists()
    with pytest.raises(ValueError):
        write_proposal(proposal, tmp_path / "feature_registry.json")
    with pytest.raises(ValueError):
        propose_updates(dev, preregistration_id="synthetic")


def test_grid_rejects_changed_cells_and_missing_registration(tmp_path):
    from dataclasses import replace
    from tools.testlab.grid import run_grid
    axes, config, path = grid_setup(tmp_path)
    with pytest.raises(ValueError):
        run_grid(synthetic_rows(), axes, replace(config, cells=config.cells[:1]), prereg_path=path)
    with pytest.raises(ValueError):
        run_grid(synthetic_rows(), axes, config, prereg_path=tmp_path / "absent.json")


def test_negative_holdout_and_missing_baseline_block_proven(tmp_path):
    from tools.testlab.grid import run_grid
    axes, config, path = grid_setup(tmp_path)
    rows = synthetic_rows()
    for row in rows:
        if row["date"] >= "2020-09-01":
            row["net_r"] = -1
    final = run_grid(rows, axes, config, prereg_path=path, final=True)
    assert all(r["status"] != "PROVEN" for r in final["rows"])
    rows = synthetic_rows()
    for row in rows:
        row.pop("baseline_r")
    final = run_grid(rows, axes, config, prereg_path=path, final=True)
    assert all(r["status"] != "PROVEN" for r in final["rows"])


def test_duplicate_trade_ids_refused(tmp_path):
    from tools.testlab.grid import run_grid
    axes, config, path = grid_setup(tmp_path)
    rows = synthetic_rows()
    with pytest.raises(ValueError, match="duplicate"):
        run_grid(rows + [dict(rows[0])], axes, config, prereg_path=path)


AXIS_LEVEL = "STRIKE"


def constant_regime(row):
    return AXIS_LEVEL


def test_axis_runtime_constant_changes_invalidate_prereg(tmp_path, monkeypatch):
    import sys
    from tools.testlab.grid import run_grid, registration_record
    from tools.testlab.prereg import write_registration
    axes, config, _ = grid_setup(tmp_path)
    axes["regime"] = constant_regime
    path = write_registration(registration_record(axes, config), "axis-constant", directory=tmp_path)
    monkeypatch.setattr(sys.modules[__name__], "AXIS_LEVEL", "FLUSH")
    with pytest.raises(ValueError, match="mismatch"):
        run_grid(synthetic_rows(), axes, config, prereg_path=path)


def test_minimum_n_and_missing_tail_bar_block_proven(tmp_path):
    from dataclasses import replace
    from tools.testlab.grid import run_grid, registration_record, PassBars
    from tools.testlab.prereg import write_registration
    axes, config, path = grid_setup(tmp_path)
    thin = run_grid(synthetic_rows()[:60], axes, config, prereg_path=path)
    assert all(row["thin"] and row["status"] == "PROMISING" for row in thin["rows"])
    config = replace(config, bars=PassBars())
    path = write_registration(registration_record(axes, config), "no-tail-bar", directory=tmp_path)
    result = run_grid(synthetic_rows(), axes, config, prereg_path=path, final=True)
    assert all(row["status"] != "PROVEN" for row in result["rows"])
