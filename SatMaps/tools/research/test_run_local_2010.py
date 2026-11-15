"""Tests for tools/research/run_local_2010.py: argument and input checks only (the run itself needs the local 2010 store).
Run: python tools/research/test_run_local_2010.py"""
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_local_2010 as RL


def make_inputs(d):
    d = Path(d); (d / "bhav").mkdir(); (d / "intra").mkdir()
    for n in ("sec_bhavdata_full_04012010.csv", "sec_bhavdata_full_13112026.csv", "cm05JAN2010bhav.csv"): (d / "bhav" / n).write_text("SYMBOL\n")
    (d / "funds.csv").write_text("Symbol,Underlying\n" + "".join(f"FUND{i},X\n" for i in range(60)))
    (d / "bm.jsonl").write_text(json.dumps({"symbol": "AAA", "intimation_date": "2015-01-02", "meeting_date": "2015-01-12", "purpose": "results"}) + "\n")
    (d / "deals.jsonl").write_text("".join(json.dumps({"date": dt, "symbol": "AAA", "client": "C", "side": "BUY"}) + "\n" for dt in ("2012-03-01", "2026-02-01")))
    (d / "ins.jsonl").write_text("".join(json.dumps({"symbol": "AAA", "filed_date": dt, "acq_disp": "ACQ", "mode": "Market Purchase", "trade_to": dt}) + "\n" for dt in ("2011-05-05", "2026-05-05")))
    (d / "sh.jsonl").write_text("".join(json.dumps({"symbol": "AAA", "published_at": f"{y}-01-20T10:00:00+05:30", "quarter_end": f"{y - 1}-12-31", "d_fpi_pp": 0.1}) + "\n" for y in range(2012, 2022)))
    (d / "intra" / "AAA_2015-01-13.csv").write_text("time,open,high,low,close\n")
    return ["--store", str(d / "bhav"), "--fund-list", str(d / "funds.csv"), "--board-meetings", str(d / "bm.jsonl"), "--deals", str(d / "deals.jsonl"),
            "--insider", str(d / "ins.jsonl"), "--shareholding", str(d / "sh.jsonl"), "--intraday", str(d / "intra"), "--out", str(d / "out")]


def problems(argv): return RL.check_inputs(RL.parse(argv))


def drop(argv, flag):
    i = argv.index(flag); return argv[:i] + argv[i + 2:]


def test_all_good():
    with tempfile.TemporaryDirectory() as d:
        assert problems(make_inputs(d)) == []


def test_each_missing_input_is_named():
    with tempfile.TemporaryDirectory() as d:
        argv = make_inputs(d)
        for flag in ("--store", "--fund-list", "--board-meetings", "--deals", "--insider", "--shareholding", "--intraday", "--out"):
            p = problems(drop(argv, flag)); assert len(p) == 1 and p[0].startswith(flag + ":") and "not given" in p[0], (flag, p)
        p = problems(["--store", "/nonexistent/x"]); assert any(x.startswith("--store: /nonexistent/x does not exist") for x in p) and len(p) == 8


def test_main_stops_before_running():
    with tempfile.TemporaryDirectory() as d:
        argv = drop(make_inputs(d), "--intraday"); called = []
        RL.run_all = lambda a: called.append(a)
        try:
            RL.main(argv); raise AssertionError("no SystemExit")
        except SystemExit as e:
            assert "--intraday: not given" in str(e) and not called
        sub = Path(d) / "x"; sub.mkdir(); RL.main(make_inputs(sub)); assert len(called) == 1


def test_content_checks():
    with tempfile.TemporaryDirectory() as d:
        argv = make_inputs(d); d = Path(d)
        for n in ("sec_bhavdata_full_04012010.csv", "cm05JAN2010bhav.csv"): (d / "bhav" / n).unlink()
        assert any("not 2010" in x for x in problems(argv))
        (d / "bhav" / "cm05JAN2010bhav.csv").write_text("x")
        (d / "funds.csv").write_text("Name\nA\n"); assert any(x.startswith("--fund-list:") and "SYMBOL" in x for x in problems(argv))
        (d / "funds.csv").write_text("SYMBOL\nA\n"); assert any(x.startswith("--fund-list:") and "under 50" in x for x in problems(argv))
        (d / "funds.csv").write_text("SYMBOL\n" + "".join(f"F{i}\n" for i in range(60)))
        (d / "deals.jsonl").write_text(json.dumps({"date": "2026-02-01", "symbol": "A", "client": "C", "side": "BUY"}) + "\n")
        assert any(x.startswith("--deals:") and "before 2026" in x for x in problems(argv))
        (d / "deals.jsonl").write_text(json.dumps({"date": "2012-02-01", "symbol": "A"}) + "\n"); assert any(x.startswith("--deals:") and "lack" in x for x in problems(argv))
        (d / "deals.jsonl").write_text(json.dumps({"date": "2012-02-01", "symbol": "A", "client": "C", "side": "BUY"}) + "\n")
        (d / "sh.jsonl").write_text(json.dumps({"symbol": "AAA", "published_at": "2026-01-20", "quarter_end": "2025-12-31", "d_fpi_pp": 0.1}) + "\n")
        assert any(x.startswith("--shareholding:") and "quarters" in x for x in problems(argv))
        (d / "sh.jsonl").write_text("not json\n"); assert any(x.startswith("--shareholding:") and "unreadable" in x for x in problems(argv))
        (d / "intra" / "AAA_2015-01-13.csv").unlink(); assert any(x.startswith("--intraday:") for x in problems(argv))
        (d / "out").mkdir(); (d / "out" / "f").write_text("x"); assert any(x.startswith("--out:") and "not empty" in x for x in problems(argv))
        (d / "bm.jsonl").write_text(json.dumps({"company": "A"}) + "\n"); assert any(x.startswith("--board-meetings:") for x in problems(argv))


def test_out_cannot_be_repo_results():
    with tempfile.TemporaryDirectory() as d:
        argv = make_inputs(d); i = argv.index("--out"); argv[i + 1] = str(RL.ROOT / "design" / "data" / "__nonexistent_out__")
        assert problems(argv) == []                                   # a NEW folder under design/data is allowed (empty, not the results folder itself)
        argv[i + 1] = str(RL.ROOT / "web" / "public" / "data"); assert any(x.startswith("--out:") for x in problems(argv))


def test_missing_repo_input_is_named():
    with tempfile.TemporaryDirectory() as d:
        keep = RL.REPO_INPUTS
        try:
            RL.REPO_INPUTS = keep + ("design/__no_such_prereg__.md",)
            p = problems(make_inputs(d)); assert p == ["repository input design/__no_such_prereg__.md: missing (a newer study reads it)"], p
        finally:
            RL.REPO_INPUTS = keep


def test_run_list():
    assert RL.STEPS == ("asym_map", "asym_portfolio", "explosion_signs", "combo_factors", "followup_tests", "ride_the_wave", "rs_group_strength",
                        "tool_signals", "first_entry_check_s12")
    src = Path(RL.__file__).read_text(encoding="utf-8")
    assert "assert list(steps) == list(STEPS)" in src and "first_entry_check_s12.main(fe_args)" in src


def test_corrected_loader_everywhere():
    """every loader name returns the chain-fixed panel; fix_chain runs once on the raw panel (a gap session: the chain carries across it)"""
    import numpy as np
    sys.path.insert(0, str(RL.ROOT / "web" / "tools"))
    import stalk_core, panel_fixed, chain_fix_rerun
    saved = (stalk_core.load_panel, panel_fixed.load_panel, chain_fix_rerun.load_panel_chainfix, chain_fix_rerun._load_panel_fixed, getattr(stalk_core, "_RAW_LOAD_PANEL", None))
    calls = []
    def raw():
        calls.append(1); P = stalk_core.Panel()
        P.C = np.array([[10.0], [np.nan], [5.0]]); P.RET = np.array([[np.nan], [np.nan], [0.0]]); P.CA = np.array([[False], [False], [True]])
        P.O, P.Hh, P.L = P.C.copy(), P.C.copy(), P.C.copy(); P.AC = P.C.copy(); P.AO, P.AH, P.AL = P.C.copy(), P.C.copy(), P.C.copy()
        return P
    try:
        stalk_core._RAW_LOAD_PANEL = raw
        lp = RL.corrected_loader()
        for f in (stalk_core.load_panel, panel_fixed.load_panel, chain_fix_rerun.load_panel_chainfix, chain_fix_rerun._load_panel_fixed):
            P = f(); assert P.chain_fixed and P.AC[0, 0] == 5.0, P.AC          # the split on session 2 is carried back across the gap
        assert len(calls) == 4 and lp is stalk_core.load_panel
    finally:
        stalk_core.load_panel, panel_fixed.load_panel, chain_fix_rerun.load_panel_chainfix, chain_fix_rerun._load_panel_fixed, raw0 = saved
        if raw0 is None and hasattr(stalk_core, "_RAW_LOAD_PANEL"): del stalk_core._RAW_LOAD_PANEL


def test_study3_repro_from_this_run():
    with tempfile.TemporaryDirectory() as d:
        pools = {p: {"R": {"bs20": {"whole": {"pess": {"trades": n, "net_per_trade": x}}}}} for p, n, x in (("C3R", 201, 0.0123), ("OWNER_COMBO", 77, -0.045))}
        (Path(d) / "combo_factors.json").write_text(json.dumps({"pools": pools}))
        assert RL.study3_repro(d) == {"C3R": (201, 0.0123), "OWNER_COMBO": (77, -0.045)}


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for f in tests: f()
    print(f"test_run_local_2010: {len(tests)} tests passed")
