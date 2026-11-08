"""Engine-core audit fixes (FINAL_AUDIT_ENGINE_AI_2026-11-01, areas B, C, E): one block of tests per item.

B1 lanes: the frozen decisions are for the next session, built from decisions.json of the closed one; decisions' setup names map onto the lanes.
B2 gap-through stops on day 2+ fill at the open (snipe_ledger.resolve_trade / score_record; the book's path is in tools/testlab/test_portfolio_sim_fills.py).
B3 regime_flush_strike is UNPROVEN with its caveat, and can_act refuses it.
M1 the liquidity tier is stamped on ledger rows and drives the costs.
M2 only a READY / ARMED card or snipe is sized; every sized one is labelled PILOT when it is not SUPPORTED.
M5 the copilot flush exemption is UNTESTED: a broken stop is an EXIT unless its gate is open.
M6 lane maturities are EXPERIMENTAL with a source cell, and decisions reads them from one place.
m3 the E3 R unit is the planned risk.
m5 an unknown ADTV is never reported as 0.00 Cr, and the two lanes that lacked ADTV now carry it.
"""
import datetime as dt
import json
import math
import os
import sys

import pandas as pd
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import archetypes as AR  # noqa: E402
import copilot as CP  # noqa: E402
import decisions as D  # noqa: E402
import lanes as LN  # noqa: E402
import registry as RG  # noqa: E402
import risk_profile as RP  # noqa: E402
import snipe_ledger as SL  # noqa: E402
import snipes as SN  # noqa: E402
from test_archetypes import CTX, snap_drop, snap_raw  # noqa: E402
from test_w6_copilot import active_ep, facts  # noqa: E402
from test_w3_snipes import leader_panel, scan  # noqa: E402

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


# ---------------------------------------------------------------- B1: lanes
def _decisions_doc(session, rows):
    return dict(schema="x", session=session, rows=rows)


def _drow(subject, lane, mdvt=None, state="ARMED", cell=None):
    return dict(subject_kind="security", subject=subject, lane=lane, lifecycle_state=state, plan=dict(entry=100.0, stop=95.0),
                capacity=dict(mdvt_cr=mdvt), cell=cell, strategy_version="whatever@x")


def test_decision_lane_names_map_onto_the_registered_lanes_and_carry_the_tier(tmp_path):
    path = tmp_path / "decisions.json"
    rows = [_drow("AAA", "EARNINGS_REACTION", mdvt=12.0, cell="ep"), _drow("BBB", "LEADER_PULLBACK", mdvt=60.0),
            _drow("CCC", "WASHOUT", mdvt=None, state="TRIGGERED"), _drow("DDD", "IN_PLAY", mdvt=20.0)]
    path.write_text(json.dumps(_decisions_doc("2026-10-30", rows)), encoding="utf-8")
    got = {c["symbol"]: c for c in LN.lane_candidates_from_decisions("2026-10-30", path=str(path))}
    assert set(got) == {"AAA", "BBB", "CCC"}                              # IN_PLAY is not a lane
    assert got["AAA"]["lane"] == "EP" and got["BBB"]["lane"] == "F17_LEADER_N10"
    assert got["AAA"]["status"] == "ACT" and got["CCC"]["status"] == "STALK"          # only ARMED rows are ACT candidates
    assert got["AAA"]["version"] == LN.SURVIVING_LANES["EP"].version                   # the lane's version, not decisions' strategy_version
    assert got["AAA"]["liquidity_tier"] == "10to50cr" and got["BBB"]["liquidity_tier"] == "ge50cr"
    assert got["CCC"]["liquidity_tier"] == "lt10cr"                                  # unknown turnover is the costliest tier
    assert LN.lane_candidates_from_decisions("2026-10-29", path=str(path)) == []     # another session's file is not used


def test_the_next_session_write_with_those_candidates_is_written_not_refused(tmp_path):
    cands = [dict(symbol="AAA", lane="EP", entry=100.0, stop=95.0, status="STALK", liquidity_tier="lt10cr")]
    res = LN.run("2026-11-02", frames=None, candidates=cands, now=dt.datetime(2026, 11, 1, 9, 33, tzinfo=IST), out_dir=str(tmp_path / "d"),
                 ledger_path=str(tmp_path / "ledger.jsonl"))
    assert res["status"] == "WRITTEN" and res["rows"] == 1
    row = json.load(open(res["decisions"], encoding="utf-8"))["rows"][0]
    assert row["liquidity_tier"] == "lt10cr" and row["status"] == "STALK" and row["size_mult"] == 0.0


def test_writing_for_a_session_that_already_closed_is_refused_so_the_nightly_must_use_the_next_one(tmp_path):
    cands = [dict(symbol="AAA", lane="EP", entry=100.0, stop=95.0)]
    res = LN.run("2026-10-30", frames=None, candidates=cands, now=dt.datetime(2026, 11, 1, 9, 33, tzinfo=IST), out_dir=str(tmp_path / "d"),
                 ledger_path=str(tmp_path / "ledger.jsonl"))
    assert res["status"] == "REFUSED" and "09:15" in res["reason"]


# ---------------------------------------------------------------- B2: gap-through stops fill at the open (day 2+)
DATES5 = ["2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06"]


def test_a_day_two_gap_through_the_stop_fills_at_the_open_not_the_stop():
    hi, lo, cl = [101.0, 91.0, 91.0, 91.0, 91.0], [99.5, 89.0, 89.0, 89.0, 89.0], [100.5, 90.0, 90.0, 90.0, 90.0]
    op = [101.0, 90.0, 90.0, 90.0, 90.0]                                    # the open gaps through the 95 stop on day 2
    res = SL.resolve_trade(100.0, 95.0, hi, lo, cl, rule="hold5", fill_mode="close", op=op)
    assert res["exit"] == "stop" and res["day"] == 2 and res["price"] == 90.0
    assert res["grossR"] == pytest.approx(-2.0, abs=1e-4)                  # (90 - 100) / 5, not (95 - 100) / 5 = -1.0
    legacy = SL.resolve_trade(100.0, 95.0, hi, lo, cl, rule="hold5", fill_mode="close", op=None)
    assert legacy["price"] == 95.0                                          # no opens supplied: the stop level, as before


def test_the_ledger_score_record_prices_the_day_two_gap_at_the_open():
    rec = dict(entry=100.0, stop=95.0)
    hi, lo, cl = [101.0, 91.0, 91.0, 91.0, 91.0], [99.5, 89.0, 89.0, 89.0, 89.0], [100.5, 90.0, 90.0, 90.0, 90.0]
    o = SL.score_record(rec, DATES5, hi, lo, cl, op=[101.0, 90.0, 90.0, 90.0, 90.0])
    assert o["exit"] == "stop" and o["day"] == 2 and o["price"] == 90.0 and o["grossR"] == pytest.approx(-2.0, abs=1e-4)
    assert o["netR"] == pytest.approx(-2.0 - (0.001 * 100 + 0.0015 * 90) / 5, abs=1e-4)


# ---------------------------------------------------------------- M1: the liquidity tier
def test_liquidity_tier_buckets_and_the_unknown_case():
    assert SL.liquidity_tier_cr(60.0) == "ge50cr" and SL.liquidity_tier_cr(50.0) == "ge50cr"
    assert SL.liquidity_tier_cr(20.0) == "10to50cr" and SL.liquidity_tier_cr(9.99) == "lt10cr"
    assert SL.liquidity_tier_cr(None) == "lt10cr" and SL.liquidity_tier_cr(float("nan")) == "lt10cr"


def test_snipe_ledger_rows_carry_the_tier_and_it_changes_the_cost():
    cand = lambda sym, cr: dict(s=sym, status="ACT", rank=1, plan=dict(entry=100.0, stop=95.0, risk=5.0, timeStop=dict(date="2026-11-06"),
                                                                       maxHold=dict(date="2026-11-06")), medTurnoverCr=cr)
    recs, _ = SL.make_records(dict(session="2026-11-02", regime=dict(state="STRIKE"), candidates=[cand("BIG", 60.0), cand("SML", None)]))
    tiers = {r["symbol"]: r["liquidityTier"] for r in recs}
    assert tiers == {"BIG": "ge50cr", "SML": "lt10cr"}
    rec_small = dict(entry=100.0, stop=95.0, liquidityTier="lt10cr")
    hi, lo, cl = [101.0] * 5, [99.0] * 5, [101.0] * 5
    flat = SL.score_record(dict(entry=100.0, stop=95.0), DATES5, hi, lo, cl)["netR"]
    small = SL.score_record(rec_small, DATES5, hi, lo, cl)["netR"]
    # lt10cr costs 0.35% buy / 0.40% sell against 0.10% / 0.15% flat: the extra cost is 0.0025 x 100 / 5 (entry) + 0.0025 x 101 / 5 (exit) R
    assert flat - small == pytest.approx(0.0025 * 100 / 5 + 0.0025 * 101 / 5, abs=0.002)


def test_scan_candidates_carry_the_turnover_that_the_tier_is_read_from():
    p, _ = leader_panel()
    out = scan(p, capital=150000, risk_pct=1.0)
    cands = [c for c in out["candidates"] if c.get("plan") and c.get("status") in ("ACT", "STALK")]
    assert cands and all("medTurnoverCr" in c for c in cands)
    rec, _ = SL.make_records(out)
    assert len(rec) == len(cands)
    for r, c in zip(rec, cands):
        assert r["liquidityTier"] == SL.liquidity_tier_cr(c["medTurnoverCr"])


def test_lane_ledger_rows_are_costed_by_their_tier(tmp_path):
    dates = [str(d.date()) for d in pd.bdate_range("2026-11-02", periods=13)]
    px = dict(open=[101.0] + [100.0] * 12, high=[102.0] * 13, low=[99.0] * 13, close=[101.0] * 13)
    frames = {k: pd.DataFrame({"AAA": v}, index=dates) for k, v in px.items()}
    ledger = str(tmp_path / "lanes_ledger.jsonl")
    LN.append_lane_ledger([dict(v=1, key=LN.format_ledger_key("2026-11-02", "AAA", "WASHOUT", "v"), session="2026-11-02", symbol="AAA", lane="WASHOUT",
                                version="v", status="STALK", act_ok=False, size_mult=0.0, entry=100.0, stop=95.0, entry_mode="E2", exit_rule="hold5",
                                liquidity_tier="lt10cr", outcome=None)], ledger)
    LN.resolve_lane_ledger("2026-11-19", frames, ledger)
    got = LN._read_jsonl(ledger)[0]["outcome"]["netR"]
    expected = SL.resolve_trade(100.0, 95.0, px["high"][:5], px["low"][:5], px["close"][:5], rule="hold5", fill_mode="E2", op=px["open"][:5],
                                liquidity_tier="lt10cr")["netR"]
    assert got == expected


# ---------------------------------------------------------------- M2: READY / ARMED gate and the PILOT label
def test_a_stalk_snipe_is_sized_zero_and_a_sized_one_is_labelled_pilot(monkeypatch):
    p, _ = leader_panel()
    out = scan(p, capital=150000, risk_pct=1.0)
    c = out["candidates"][0]
    assert c["status"] == "STALK"                                           # the feature is not PROVEN in this test
    sz = c["plan"]["size"]
    assert sz["shares"] == 0 and sz["label"] == "NONE" and "not READY/ARMED" in sz["sizeReason"]
    monkeypatch.setattr(SN.RG, "can_act", lambda fid, *a, **k: True)     # a PROVEN gate would make it ACT in STRIKE
    out2 = scan(p, capital=150000, risk_pct=1.0)
    c2 = out2["candidates"][0]
    if c2["status"] == "ACT":
        assert c2["plan"]["size"]["shares"] > 0 and c2["plan"]["size"]["label"] == "PILOT"       # maturity EXPERIMENTAL here, so not FULL
    assert SN.SIZED_STATUSES == ("READY", "ARMED", "ACT")


def test_a_watch_card_sizes_zero_and_a_ready_card_is_pilot():
    import ast
    src = open(os.path.join(HERE, "build_setups.py"), encoding="utf-8").read()
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "card_size")
    import pe_survival as SURV_  # PE_SURVIVAL globals that card_size reads from build_setups
    ns = dict(ACCT=RP.load(name="AGGRESSIVE"), SURV=SURV_, SLR={}, SESSION="2026-11-02")
    exec(compile(ast.Module([fn], []), "build_setups.py", "exec"), ns)
    card_size = ns["card_size"]
    base = dict(plan=dict(entry=100.0, stop=95.0), adtv=50.0)
    ready, watch = card_size(dict(base, light="READY"), "STRIKE"), card_size(dict(base, light="WATCH"), "STRIKE")
    assert ready["shares"] > 0 and ready["label"] == "PILOT"
    assert watch["shares"] == 0 and watch["binding"] == "status" and "READY" in watch["reason"]


# ---------------------------------------------------------------- M5: the flush exemption is UNTESTED, so a broken stop is an EXIT
def test_the_flush_stop_exemption_is_registered_untested_and_cannot_act():
    assert RG.status("flush_stop_exemption") == "UNTESTED" and RG.can_act("flush_stop_exemption") is False


def test_a_broken_stop_in_a_flush_is_an_exit_while_the_exemption_is_untested():
    d = CP.decide(facts(episode=active_ep(), in_decline=True, label="BETA_FLUSH", idio_adr=-0.3, regime_state="FLUSH", regime_at_breach="FLUSH",
                        regime_ok=True, close=96.0))
    assert d["state"] == "EXIT" and d["action"] == "SELL_ALL"
    stop = [r for r in d["reasons"] if r["rule"] == "STOP_BREACH"]
    assert stop and "UNTESTED" in stop[0]["text"] and "flush_stop_exemption" in stop[0]["text"]


# ---------------------------------------------------------------- M6: one maturity source
def test_every_registered_lane_is_experimental_with_a_source_cell_at_v110():
    for lane_id, cfg in LN.SURVIVING_LANES.items():
        assert cfg.maturity == ("CONTRADICTED" if lane_id == "WASHOUT" else "EXPERIMENTAL"), lane_id  # WASHOUT demoted 2026-11-01 (W5a + live ledger)
        assert cfg.source_cell and "results" in cfg.source_cell, lane_id
        assert cfg.version == "v1.1.0", lane_id


def test_decisions_reads_the_studied_lanes_maturity_from_the_lane_config():
    m, basis = D.lane_maturity("WASHOUT", "snapback", None, None)
    assert m == "CONTRADICTED" and "lanes.WASHOUT" in basis and "source cell" in basis
    m2, basis2 = D.lane_maturity("EARNINGS_REACTION", "ep", None, None)
    assert m2 == "EXPERIMENTAL" and "lanes.EP" in basis2


# ---------------------------------------------------------------- B3: regime_flush_strike
def test_regime_flush_strike_is_unproven_with_its_caveat_and_cannot_act():
    e = RG.entry("regime_flush_strike")
    assert e["status"] == "UNPROVEN" and "caveat" in e and "never passed can_act" in e["caveat"]
    assert RG.can_act("regime_flush_strike") is False


# ---------------------------------------------------------------- m3: the E3 R unit is the planned risk
def test_e3_fill_below_the_entry_uses_the_planned_risk_as_the_r_unit():
    r = SL.resolve_trade(100.0, 95.0, [101.0] * 5, [99.0] * 5, [101.0] * 5, rule="hold5", fill_mode="E3", op=[99.5] + [101.0] * 4)
    assert r["exit"] == "day5" and r["grossR"] == pytest.approx((101.0 - 99.5) / 5.0, abs=1e-4)     # 0.3R on the planned 5.0


# ---------------------------------------------------------------- m5: unknown ADTV is not 0.00 Cr; the two lanes carry ADTV
def test_an_unknown_adtv_never_reads_as_zero_crore():
    prof = RP.load(name="HIGH")
    floor = float(prof.capacity.get("min_mdvt_cr", 0.0))
    assert floor > 0
    unknown = prof.size("EXPERIMENTAL", "STRIKE", 1.0, None, 100.0, None, risk_per_share=5.0)
    assert unknown["shares"] == 0 and "ADTV unknown" in unknown["reason"] and "0.00 Cr" not in unknown["reason"]
    thin = prof.size("EXPERIMENTAL", "STRIKE", 1.0, None, 100.0, 0.5, risk_per_share=5.0)
    assert thin["shares"] == 0 and "0.50 Cr" in thin["reason"]                                       # a known thin name still says what it is


def test_the_reaccum_and_washout_archetype_anchors_carry_the_turnover():
    b = snap_drop(snap_raw()).make()
    c = AR.snap_candidate(b, 269, CTX, {b.dates[269]: "NORMAL"})
    assert c["anchors"]["medTurnoverCr"] is not None and c["anchors"]["medTurnoverCr"] > 0
