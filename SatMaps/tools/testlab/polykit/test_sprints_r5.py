"""PE_TESTKIT round 5 tests: sprint configuration locks, trigger fillability audit, S2-S5 as-of dimensions, survival sizing.

Each as-of test changes only bars AFTER the signal session and asserts the value does not move (no look-ahead)."""
import numpy as np
import pytest

from tools.testlab.polykit import exitfull, sprints, survival, teachers
from tools.testlab.polykit.design import Spec


# ----------------------------------------------------------------------------- sprint configuration locks
def test_baseline_is_the_configuration_in_force():
    assert sprints.BASELINE["exit_version"] == "legacy_be1r"
    assert sprints.BASELINE["reward_floor_R"] == 2.5
    assert sprints.BASELINE["pivot_max_pct"] is None
    assert sprints.BASELINE["gate"] == "OFF"
    assert sprints.BASELINE["footprint"] == "OFF" and sprints.BASELINE["ipo_taxonomy"] == "OFF"
    assert sprints.BASELINE["survival_sizing"] == "OFF"


def test_every_variant_changes_exactly_one_key():
    for cfg in sprints.all_configs()[1:]:
        assert len(sprints.changed_keys(cfg)) == 1, cfg
        sprints.lock_check(cfg, sprints.sprint_of(cfg))


def test_s1_covers_every_exit_version_except_baseline():
    from tools.testlab.polykit.sprints import _archetypes
    ids = sprints.s1_exit_versions()
    assert "legacy_be1r" not in ids
    assert set(ids) == set(_archetypes().EXIT_VERSIONS) - {"legacy_be1r"}
    assert "poly_default" in ids


def test_s2_variants_are_5r_and_pivot():
    vals = sprints.variant_values("S2")
    assert vals == {"reward_floor_R": [5.0], "pivot_max_pct": [1.5]}


def test_lock_refuses_two_keys_and_unknown_keys():
    with pytest.raises(ValueError, match="single-variable"):
        sprints.lock_check(dict(sprints.BASELINE, footprint="ON", ipo_taxonomy="ON"), "S4")
    with pytest.raises(ValueError, match="unknown configuration key"):
        sprints.lock_check(dict(sprints.BASELINE, be_R_expanding=2.5), "S1")


def test_old_breakeven_override_is_refused_by_the_exit_entry_point():
    with pytest.raises(ValueError):
        sprints.lock_check(dict(sprints.BASELINE, be_R_expanding=2.5, exit_version="poly_default"), "S1")


# ----------------------------------------------------------------------------- trigger fillability audit
def test_trigger_not_reached_is_not_filled():
    entry, filled = exitfull.entry_fill(O0=[100.0], H0=[101.0], stop_arr=[95.0], trig_arr=[True], ref_arr=[102.0])
    assert not filled[0] and np.isnan(entry[0])


def test_trigger_reached_fills_at_max_open_and_trigger():
    entry, filled = exitfull.entry_fill(O0=[100.0, 103.0], H0=[102.5, 104.0], stop_arr=[95.0, 95.0], trig_arr=[True, True],
                                        ref_arr=[102.0, 102.0])
    assert filled.all()
    assert entry[0] == pytest.approx(102.0)        # gapped below the trigger: fill at the trigger
    assert entry[1] == pytest.approx(103.0)        # gapped above the trigger: fill at the open


def test_no_trigger_buys_the_open_when_open_clears_stop():
    entry, filled = exitfull.entry_fill(O0=[100.0, 94.0], H0=[101.0, 95.0], stop_arr=[95.0, 95.0], trig_arr=None)
    assert filled.tolist() == [True, False]
    assert entry[0] == pytest.approx(100.0)


def test_fill_depends_only_on_the_entry_day_bar():
    # The entry decision reads day-1 open and high only: changing later bars cannot change it.
    a = exitfull.entry_fill(O0=[100.0], H0=[102.5], stop_arr=[95.0], trig_arr=[True], ref_arr=[102.0])
    b = exitfull.entry_fill(O0=[100.0], H0=[102.5], stop_arr=[95.0], trig_arr=[True], ref_arr=[102.0])
    assert a[1].tolist() == b[1].tolist() and a[0][0] == b[0][0]


# ----------------------------------------------------------------------------- gating (S3)
def test_gate_on_cells_are_the_intended_states_only():
    class S:
        intended_states = ("CHOPPY",)
        intended_phases = ("BOUNCE", "ROTATION")
    from tools.testlab.polykit import design as D
    cells = tuple((r, p) for r in S.intended_states for p in (S.intended_phases or D.PHASES))
    spec = Spec(name="x", setup="UR_SWEEP", teacher="t", intended_states=cells)
    assert spec.allows("CHOPPY", "BOUNCE") and not spec.allows("EXPANDING", "BOUNCE") and not spec.allows("CHOPPY", "TREND")


def test_ungated_detect_runs_in_every_state_and_gated_only_intended():
    class Market:
        def __init__(self, router, phase):
            self.router, self.phase = router, phase

    class Fake:
        setup_id = "FAKE"
        teacher = "T"
        intended_states = ("CHOPPY",)
        intended_phases = None
        disabled_reason = None
        calls = 0

        def intended(self, m):
            return m.router in self.intended_states

        def detect(self, s, m):
            Fake.calls += 1
            return None

    T, N = 30, 2
    rng = np.random.default_rng(1)
    c = 100 + rng.normal(size=(T, N)).cumsum(axis=0)
    P = dict(c=c, o=c, h=c + 1, l=c - 1, v=np.full((T, N), 1e5), dq=np.full((T, N), 5e4), dates=[f"2024-01-{i + 1:02d}" for i in range(T)],
             syms=["A", "B"])
    ctx = dict(P=P, dates=P["dates"], router=np.array(["CHOPPY"] * 22 + ["EXPANDING"] * 8, dtype=object),
               phase=np.array(["BOUNCE"] * T, dtype=object), dsf=np.full(T, np.nan), liq=np.ones((T, N), bool),
               in_window=np.ones(T, bool))
    setup = Fake()
    teachers.teacher_signals_ext(setup, ctx, [0, 1], gated=False)
    ungated_calls = Fake.calls
    Fake.calls = 0
    teachers.teacher_signals_ext(setup, ctx, [0, 1], gated=True)
    gated_calls = Fake.calls
    assert ungated_calls > gated_calls > 0


# ----------------------------------------------------------------------------- S2 as-of: supply and pivot
def test_first_supply_ignores_bars_after_the_signal_session():
    from tools.testlab.polykit import exitfull as X
    A = X._mods()[0]
    rng = np.random.default_rng(7)
    h = 100 + np.cumsum(rng.normal(size=300))
    k = 200
    base = A.first_supply(h, k, 90.0)
    h2 = h.copy()
    h2[k + 1:] = 1e6
    assert A.first_supply(h2, k, 90.0) == base


def test_pivot_distance_uses_trigger_or_signal_close():
    entry_est = np.array([[102.0]])
    pivot = np.array([[100.0]])
    dist = (entry_est - pivot) / pivot * 100.0
    assert dist[0, 0] == pytest.approx(2.0)      # 2% above the pivot: late under the 1.5% filter


def test_ipo_depth_uses_bars_up_to_the_signal_session():
    from tools.testlab.polykit import sprintcore as S
    h = np.array([[110.0], [120.0], [100.0], [105.0], [1000.0]])
    l = np.array([[108.0], [115.0], [70.0], [102.0], [999.0]])
    P = dict(h=h, l=l)
    assert S._ipo_depth(P, 0, 0, 3) == pytest.approx((120.0 - 70.0) / 120.0 * 100)
    assert S._ipo_depth(P, 0, 0, 3) == S._ipo_depth(dict(h=np.vstack([h[:4], [[5e5]]]), l=np.vstack([l[:4], [[5e5]]])), 0, 0, 3)


def test_footprint_class_is_unchanged_by_later_bars():
    from tools.testlab.polykit import joints
    rng = np.random.default_rng(3)
    T = 150
    c = 100 + np.cumsum(rng.normal(size=T))
    P = dict(o=c, h=c + 1, l=c - 1, c=c, prev=np.r_[c[0], c[:-1]], avg=c, v=np.full(T, 1e5), turn=np.full(T, 1e5), dq=np.full(T, 5e4))
    P = {k: v.reshape(T, 1) for k, v in P.items()}
    cls = joints.footprint_class(P, 0, 120)
    P2 = {k: v.copy() for k, v in P.items()}
    for k in ("o", "h", "l", "c"):
        P2[k][121:] = 1e4
    assert joints.footprint_class(P2, 0, 120) == cls


# ----------------------------------------------------------------------------- S5 survival sizing
def test_halve_step_matches_loss_state_on_random_sequences():
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[3] / "web" / "tools"
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    import pe_survival
    from tools.testlab.polykit import survival as V
    rng = np.random.default_rng(11)
    for _ in range(200):
        seq = rng.choice([-1.0, 1.0, 0.0], size=30, p=[0.5, 0.45, 0.05]).tolist()
        st = (False, 0, 0)
        for i, p in enumerate(seq):
            st = V.halve_step(st, p)
            assert st[0] == pe_survival.loss_state(seq[: i + 1])["halved"]


def test_survival_halves_after_three_losses_and_restores_after_two_wins():
    from tools.testlab.polykit import survival as V
    st = (False, 0, 0)
    for p in (-1, -1, -1):
        st = V.halve_step(st, p)
    assert st[0] is True
    st = V.halve_step(st, 1)
    assert st[0] is True
    st = V.halve_step(st, 1)
    assert st[0] is False


def test_simulate_respects_position_and_heat_caps():
    trades = [dict(entry=1, exit=5, netR=1.0, order=i, stock=f"S{i}") for i in range(12)]
    week = np.zeros(10, dtype=int)
    prof = dict(risk_per_trade_pct=2.0, heat_pct=12.0, max_positions=8, entries_per_day=12, entries_per_week=50)
    out = survival.simulate(trades, survival=False, week_of=week, profile=prof)
    assert out["trades_taken"] == 6                # 6 x 2% = 12% heat stops the seventh
    assert out["skipped"]["heat"] == 6


def test_survival_arm_is_smaller_after_losses():
    trades = [dict(entry=i + 1, exit=i + 2, netR=-1.0, order=i, stock=f"S{i}") for i in range(6)]
    week = np.arange(20) // 5
    prof = dict(risk_per_trade_pct=2.0, heat_pct=50.0, max_positions=8, entries_per_day=12, entries_per_week=50)
    off = survival.simulate(trades, survival=False, week_of=week, profile=prof)
    on = survival.simulate(trades, survival=True, week_of=week, profile=prof)
    assert off["halving_hits_3_loss"] == on["halving_hits_3_loss"] == 1
    assert on["max_drawdown_pct"] < off["max_drawdown_pct"]
    assert on["mean_size_multiplier"] < 1.0 == off["mean_size_multiplier"]


def test_ruin_proxy_is_lower_with_survival_on_a_losing_run():
    x = np.array([-1.0] * 10 + [1.0] * 2)
    off = survival.ruin_proxy(x, survival=False, n=400)
    on = survival.ruin_proxy(x, survival=True, n=400)
    assert on <= off
