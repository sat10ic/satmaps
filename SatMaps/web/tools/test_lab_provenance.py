"""A1/A2 (FINAL_REAUDIT_2026-11-01): LAB lane maturity must equal decisions.json, the maturity basis must carry the WASHOUT reason, and the
LAB build must run in the nightly as a non-fatal step after decisions and lanes. Synthetic inputs are written under tmp_path only."""
import importlib.util
import inspect
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SAT = os.path.dirname(os.path.dirname(HERE))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import decisions as D  # noqa: E402
import lanes as LN  # noqa: E402
import refresh_all as R  # noqa: E402

WASHOUT_REASON = "W5a: lift did not replicate on 2023-25 (PRE +0.024R, CI crosses 0); live paper ledger -0.58R over last 40"


def _builder():
    spec = importlib.util.spec_from_file_location("build_lab_provenance", os.path.join(SAT, "tools", "build_lab_provenance.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # module level only loads inputs; the JSON write sits under __main__
    return mod


B = _builder()


def _snipe(lp_n=None, lp_mean=None):
    sl = {"byState": {"STRIKE": {"last40": {"n": 40, "meanR": -0.58, "medianR": -0.5}}}, "byLane": {}}
    if lp_n is not None:
        sl["byLane"]["LEADER_PULLBACK"] = {"all": {"n": lp_n, "meanR": lp_mean}}
    return sl


def _lab(sl):
    return {r["id"]: r for r in B.lab_lanes(sl)}


def test_lab_lane_maturity_equals_decisions_json_for_every_lane():
    sl = json.load(open(os.path.join(SAT, "web", "public", "data", "snipe_ledger_summary.json"), encoding="utf-8"))
    dec = json.load(open(os.path.join(SAT, "web", "public", "data", "decisions.json"), encoding="utf-8"))
    lab = {lid: r["maturity"] for lid, r in _lab(sl).items()}
    assert {r["lane"] for r in dec["rows"]} <= set(lab), "decisions has a lane LAB does not show"
    for lane, mat in lab.items():
        rows = [r for r in dec["rows"] if r["lane"] == lane]
        assert rows, f"{lane}: no decisions rows to compare against"
        if len({r["maturity"] for r in rows}) == 1:
            compare = rows
        else:
            # EARNINGS_REACTION carries EP (EXPERIMENTAL) and dEP (HISTORICALLY_STUDIED) rows. LAB shows the lane's first ARCH_MAP archetype (EP),
            # the same representative feature the LAB builder uses; the other archetypes are not compared.
            rep = next(a for a, (l, _f, _h) in D.ARCH_MAP.items() if l == lane)
            compare = [r for r in rows if r.get("variant") == rep]
        assert compare, f"{lane}: representative rows missing"
        assert {r["maturity"] for r in compare} == {mat}, f"{lane}: LAB {mat} vs decisions {sorted({r['maturity'] for r in compare})}"


def test_leader_pullback_decay_reaches_lab_only_through_the_ledger_file(tmp_path):
    p = tmp_path / "snipe_ledger_summary.json"
    p.write_text(json.dumps(_snipe(lp_n=D.DECAY_MIN_N + 5, lp_mean=-0.07)), encoding="utf-8")
    sl = json.loads(p.read_text(encoding="utf-8"))
    row = _lab(sl)["LEADER_PULLBACK"]
    assert row["maturity"] == "CONTRADICTED" and "decay" in row["maturityBasis"]
    assert D.lane_maturity("LEADER_PULLBACK", "lp_post_flush", None, sl)[0] == row["maturity"]   # same call decisions makes
    assert _lab(_snipe())["LEADER_PULLBACK"]["maturity"] == "HISTORICALLY_STUDIED"               # no ledger rows: the old, wrong LAB answer


def test_washout_basis_carries_the_reason_in_config_decisions_and_lab():
    assert LN.SURVIVING_LANES["WASHOUT"].maturity_basis == WASHOUT_REASON
    for lid, cfg in LN.SURVIVING_LANES.items():
        assert cfg.maturity_basis, f"{lid} has no maturity basis"
    mat, basis = D.lane_maturity("WASHOUT", "snapback", None, None)
    assert mat == "CONTRADICTED" and WASHOUT_REASON in basis
    assert WASHOUT_REASON in _lab(_snipe())["WASHOUT"]["maturityBasis"]


def test_failed_rung_records_whether_the_failure_came_from_history_or_live():
    """UX-P0: LAB prints 'FAILED · history study' vs 'FAILED · live' from this structured source, never from prose parsing."""
    live = _lab(_snipe(lp_n=D.DECAY_MIN_N + 5, lp_mean=-0.07))["LEADER_PULLBACK"]
    assert live["maturity"] == "CONTRADICTED" and live["maturitySource"] == "live"
    history = _lab(_snipe())["WASHOUT"]
    assert history["maturity"] == "CONTRADICTED" and history["maturitySource"] == "history"
    assert _lab(_snipe())["EARNINGS_REACTION"]["maturitySource"] is None


def test_lab_step_is_wired_after_lanes_and_is_non_fatal(monkeypatch):
    src = inspect.getsource(R.main)
    i_lanes, i_lab, i_snipe = (src.index(s) for s in ("lanes_step(E, env, run_id)", "lab_provenance_step(env)", "snipe_ledger_step(E, env, run_id)"))
    assert i_lanes < i_lab < i_snipe
    calls = []
    monkeypatch.setattr(R, "run", lambda label, args, cwd=None, env=None: calls.append((label, args)))
    R.reset_build()
    R.lab_provenance_step({})
    assert calls and calls[0][1][-1].endswith(os.path.join("tools", "build_lab_provenance.py"))
    assert R._BUILD["steps"][-1]["status"] == "OK"

    def boom(*a, **k):
        raise RuntimeError("builder crashed")
    monkeypatch.setattr(R, "run", boom)
    R.reset_build()
    R.lab_provenance_step({})                      # must not raise
    assert R._BUILD["steps"][-1]["status"] == "FAILED" and "builder crashed" in R._BUILD["steps"][-1]["reason"]
