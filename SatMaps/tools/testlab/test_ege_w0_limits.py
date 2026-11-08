"""EGE W0: portfolio_sim limits follow the selected risk profile. Synthetic only."""
import json
from pathlib import Path
import math
from datetime import date, timedelta

import pytest

from test_testlab import signal  # noqa: F401  (same invented-path helper the other testlab tests use)


def many(n, day="2020-01-01"):
    return [signal(f"S{i:02d}", day=day, rank=i, final_r=1, adtv_rs=10_000_000_000) for i in range(n)]


def test_ultra_numbers_accepted_and_out_of_profile_numbers_rejected():
    from tools.testlab.portfolio_sim import Limits
    u = Limits.from_config(profile="ULTRA_HIGH")
    assert (u.risk_pct, u.heat_pct, u.max_positions, u.max_new_entries, u.liquidity_fraction, u.profile) == (2.0, 12.0, 8, 4, 0.02, "ULTRA_HIGH")
    Limits(risk_pct=2, heat_pct=12, max_positions=8, profile="ULTRA_HIGH")
    with pytest.raises(ValueError):
        Limits(risk_pct=2.5, heat_pct=12, max_positions=8, profile="ULTRA_HIGH")
    with pytest.raises(ValueError):
        Limits(risk_pct=2, heat_pct=12, max_positions=9, profile="ULTRA_HIGH")
    with pytest.raises(ValueError):
        Limits(heat_pct=7, profile="HIGH")
    with pytest.raises(ValueError):                      # AGGRESSIVE keeps the old hard ceilings
        Limits(risk_pct=2)
    with pytest.raises(ValueError):
        Limits(max_positions=8)
    with pytest.raises(ValueError):
        Limits.from_config(profile="NOPE")
    a = Limits.from_config()
    assert (a.risk_pct, a.heat_pct, a.max_positions, a.max_new_entries, a.liquidity_fraction, a.profile) == (1.0, 5.0, 6, 2, 0.10, "AGGRESSIVE")


def test_ultra_run_uses_its_risk_unit_and_position_cap():
    from tools.testlab.portfolio_sim import Limits, simulate
    r = simulate(many(12), limits=Limits.from_config(profile="ULTRA_HIGH"))
    assert r["inputs"]["risk_unit_rs"] == 3000.0                      # 150000 x 2%
    assert len(r["trades"]) == 4                                      # 4 entries / day
    assert [s["reason"] for s in r["skipped"]] == ["daily_entry_limit"] * 8
    assert all(t["risk_rs"] == 3000 for t in r["trades"])
    # risk/share = 10: ULTRA 3000/10 = 300 sh = 30,000 notional. SUPPORTED heat = 12% - 4% sleeve = 8% = 12000 -> 4 trades, then heat_limit.
    ru = simulate(many(12), limits=Limits.from_config(profile="ULTRA_HIGH", max_new_entries=12))
    assert len(ru["trades"]) == 4 and {s["reason"] for s in ru["skipped"]} == {"heat_limit"}
    # AGGRESSIVE (no sleeve, no evidence gating): 1500/10 = 150 sh each, heat cap 7500 -> 5 trades
    ra = simulate(many(12), limits=Limits.from_config(max_new_entries=12))
    assert len(ra["trades"]) == 5 and {s["reason"] for s in ra["skipped"]} == {"heat_limit"} and ra["inputs"]["risk_unit_rs"] == 1500.0


def msig(maturity, symbol="A", adtv=10_000_000_000, rank=1):
    from dataclasses import replace
    return replace(signal(symbol, rank=rank, adtv_rs=adtv), maturity=maturity)


def test_sleeve_multiplier_capacity_floor_and_evidence_follow_the_profile():
    from tools.testlab.portfolio_sim import Limits, simulate
    bal = Limits.from_config(profile="BALANCED", max_new_entries=10)
    r = simulate([msig("SUPPORTED", "S"), msig("EXPERIMENTAL", "E", rank=2), msig("HISTORICALLY_STUDIED", "H", rank=3)], limits=bal)
    risk = {t["symbol"]: t["risk_rs"] for t in r["trades"]}
    # risk/share 10 ; unit 750 : SUPPORTED 75 sh = 750 ; sleeve 750 x 0.25 = 187.5 -> 18 sh = 180
    assert risk == {"S": 750, "E": 180, "H": 180}
    # contradicted = 0 ; adtv 10 Cr is under BALANCED's 20 Cr floor
    r = simulate([msig("CONTRADICTED", "C"), msig("SUPPORTED", "T", adtv=100_000_000, rank=2)], limits=bal)
    assert r["trades"] == [] and [s["reason"] for s in r["skipped"]] == ["evidence_contradicted", "capacity_floor"]
    # legacy AGGRESSIVE has no sleeve: maturity is ignored, the old sizing stands
    r = simulate([msig("EXPERIMENTAL", "E"), msig("CONTRADICTED", "C", rank=2)], limits=Limits.from_config())
    assert {t["symbol"]: t["risk_rs"] for t in r["trades"]} == {"E": 1500, "C": 1500}
    with pytest.raises(ValueError):
        simulate([msig("PROVEN")], limits=bal)


def test_sleeve_heat_is_a_separate_capped_budget():
    from tools.testlab.portfolio_sim import Limits, simulate
    bal = Limits.from_config(profile="BALANCED", max_new_entries=10)
    r = simulate([msig("EXPERIMENTAL", f"E{i}", rank=i) for i in range(8)], limits=bal)
    # sleeve heat 0.5% = 750 ; 4 x 180 = 720 ; the 5th is cut to (750-720)/10 = 3 sh = 30 ; then the sleeve is full
    assert sorted(t["risk_rs"] for t in r["trades"]) == [30, 180, 180, 180, 180]
    assert sum(t["risk_rs"] for t in r["trades"]) <= 750 and {s["reason"] for s in r["skipped"]} == {"heat_limit"}
    # main-book signals keep their own budget next to a full sleeve: heat = 6... BALANCED 4% - 0.5% = 3.5% = 5250
    r = simulate([msig("EXPERIMENTAL", f"E{i}", rank=i) for i in range(8)] + [msig("SUPPORTED", "S", rank=-1)], limits=bal)
    assert any(t["symbol"] == "S" and t["risk_rs"] == 750 for t in r["trades"])


def test_ceilings_read_the_given_config_and_explicit_zero_entries_still_raises(tmp_path):
    from tools.testlab.portfolio_sim import Limits
    raw = json.loads(open(Path(__file__).resolve().parents[2] / "config/risk.json", encoding="utf-8").read())
    raw["profiles"]["HIGH"]["risk_per_trade_pct"] = 1.5
    cfg = tmp_path / "risk.json"
    cfg.write_text(json.dumps(raw), encoding="utf-8")
    lim = Limits.from_config(str(cfg), profile="HIGH")                  # ceilings of the passed file, not the repo's
    assert lim.risk_pct == 1.5 and lim.config_path == str(cfg)
    Limits(risk_pct=1.5, heat_pct=6, max_positions=6, profile="HIGH", config_path=str(cfg))
    with pytest.raises(ValueError):                                     # without the path the repo's HIGH (1.0%) is the ceiling
        Limits(risk_pct=1.5, heat_pct=6, max_positions=6, profile="HIGH")
    for prof in (None, "ULTRA_HIGH"):
        with pytest.raises(ValueError):
            Limits.from_config(max_new_entries=0, profile=prof)


def test_cli_prints_profile_limits(capsys):
    from tools.testlab import portfolio_sim as PS
    assert PS.main(["--profile", "ULTRA_HIGH"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["limits"]["risk_pct"] == 2.0 and out["limits"]["heat_pct"] == 12.0 and out["limits"]["max_positions"] == 8


# ---------------------------------------------------------------- EGE_W7: gap limit, loss locks, weekly cap, cluster caps, cash label
def _path(start, rows):
    """rows: (high_r, low_r, close_r) per session after `start`, dated consecutively. R units are multiples of the planned risk (entry 100, stop 90 = 10)."""
    from tools.testlab.portfolio_sim import RBar
    d = date.fromisoformat(start)
    return tuple(RBar((d + timedelta(days=i + 1)).isoformat(), h, l, c) for i, (h, l, c) in enumerate(rows))


def _flat(n):
    return [(0.2, -0.1, 0.1)] * n


def _sig(symbol, day, rank=1, *, stop=90.0, rows=None, event=None, theme=None, maturity="SUPPORTED"):
    from tools.testlab.portfolio_sim import Signal
    return Signal(day, symbol, 100.0, stop, "hold5", _path(day, rows or _flat(5)), 10_000_000_000, rank, maturity, theme, event, None)


def test_overnight_gap_limit_binds_on_a_results_night_under_ultra():
    from dataclasses import replace
    from tools.testlab.portfolio_sim import Limits, simulate
    # ULTRA: 300 sh x 100 = 30,000 each (20% of capital); scenario gap 20% -> 6,000 per position; cap 15% of 150,000 = 22,500.
    # Three fit (18,000); the fourth would make 24,000 and the gap limit skips it. Event-cluster cap raised so it is not the reason.
    lim = replace(Limits.from_config(profile="ULTRA_HIGH"), cluster_cap_event=10)
    sigs = [_sig(f"G{i}", "2020-01-01", rank=i, event="2020-01-02") for i in range(4)]
    r = simulate(sigs, limits=lim)
    assert [t["symbol"] for t in r["trades"]] == ["G0", "G1", "G2"]
    assert [(s["symbol"], s["reason"]) for s in r["skipped"]] == [("G3", "overnight_gap_limit")]
    open_gate = simulate(sigs, limits=replace(lim, overnight_gap_limit_pct=100.0))
    assert len(open_gate["trades"]) == 4                                 # with the gap limit off, the fourth trades: the gap limit was the reason


def test_loss_lock_fires_after_a_five_percent_plus_day_under_ultra_and_blocks_the_rest_of_that_day():
    from tools.testlab.portfolio_sim import Limits, simulate
    stop_hit = [(0.1, -1.0, -1.0)] + _flat(4)                            # the day after entry: low through the 90 stop, exit at the stop (-1R)
    sigs = [_sig(f"L{i}", "2020-01-01", rank=i, rows=stop_hit) for i in range(3)]
    sigs.append(_sig("LATE", "2020-01-02", rank=9, rows=_flat(5)))       # arrives on the loss day, after the stops
    r = simulate(sigs, limits=Limits.from_config(profile="ULTRA_HIGH"))
    assert len(r["trades"]) == 3 and all(t["exit"] == "stop" for t in r["trades"])
    assert [(s["symbol"], s["reason"]) for s in r["skipped"]] == [("LATE", "loss_lock_day")]
    assert r["loss_lock_hits"]["day"] == 1                               # 3 x -2% = -6% <= -4% day lock, counted once


def test_loss_lock_report_per_profile_has_the_lock_hits_and_the_skip_reasons():
    from tools.testlab import portfolio_sim as PS
    rep = PS.profile_loss_report([_sig("R0", "2020-01-01", rows=[(0.1, -1.0, -1.0)] + _flat(4))])
    assert set(rep) == {"BALANCED", "HIGH", "ULTRA_HIGH"}
    for name, row in rep.items():
        assert set(row["loss_lock_hits"]) == {"day", "week", "month", "peak"} and isinstance(row["skipped_by_reason"], dict), name
        assert row["profile"] == name


def test_entries_per_week_cap_is_enforced_and_resets_in_the_next_iso_week():
    from dataclasses import replace
    from tools.testlab.portfolio_sim import Limits, simulate
    base = replace(Limits(max_new_entries=10), entries_per_week=2)
    r = simulate([_sig(f"W{i}", "2020-01-01", rank=i) for i in range(3)], limits=base)
    assert len(r["trades"]) == 2 and [s["reason"] for s in r["skipped"]] == ["weekly_entry_limit"]
    r2 = simulate([_sig("W0", "2020-01-01", rank=0), _sig("W1", "2020-01-01", rank=1), _sig("W2", "2020-01-08", rank=2)], limits=base)
    assert [t["symbol"] for t in r2["trades"]] == ["W0", "W1", "W2"]


def test_cluster_caps_and_one_exposure_per_symbol_have_tests():
    from dataclasses import replace
    from tools.testlab.portfolio_sim import Limits, simulate
    base = Limits(max_new_entries=10, max_positions=6)
    r = simulate([_sig("T1", "2020-01-01", rank=1, theme="IT"), _sig("T2", "2020-01-01", rank=2, theme="IT")], limits=replace(base, cluster_cap_theme=1))
    assert [s["reason"] for s in r["skipped"]] == ["theme_cluster_cap"]
    r = simulate([_sig("E1", "2020-01-01", rank=1, event="2020-01-02"), _sig("E2", "2020-01-01", rank=2, event="2020-01-02")],
                 limits=replace(base, cluster_cap_event=1))
    assert [s["reason"] for s in r["skipped"]] == ["event_cluster_cap"]
    r = simulate([_sig("A", "2020-01-01", rank=1), _sig("A", "2020-01-03", rank=2)], limits=base)
    assert [s["reason"] for s in r["skipped"]] == ["already_open"]


def test_cash_is_the_binding_label_for_the_ultra_book_and_no_cash_limit_key_is_left():
    from tools.testlab.portfolio_sim import Limits, simulate
    # 1% stop: risk cap 3000 shares, heat cap 12,000 shares, cash ~1,499 shares -> cash binds
    r = simulate([_sig("C", "2020-01-01", stop=99.0)], limits=Limits.from_config(profile="ULTRA_HIGH"))
    assert r["trades"][0]["binding"] == "cash" and r["trades"][0]["shares"] < 1500
    assert all(s["reason"] != "cash_limit" for s in r["skipped"])
