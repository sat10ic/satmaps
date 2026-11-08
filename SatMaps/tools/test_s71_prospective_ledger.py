#!/usr/bin/env python
"""S-71 tests — append-only ledger, cohort separation, censoring, calibration refusal.

Run: C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s71_prospective_ledger.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import s71_prospective_ledger as L  # noqa: E402

CHECKS: list[tuple[str, bool, str]] = []


def ck(name: str, ok: bool, detail: str = "") -> None:
    CHECKS.append((name, bool(ok), detail))


def rec(**over):
    r = {
        "schema": L.SCHEMA_RECORD,
        "proposal_id": "P-001", "session": "2026-10-05",
        "pack_hash": "abc123", "report_generated": "2026-10-05T04:30:00Z",
        "model_id": "stub-echo-1 (test/replay; no model call)", "prompt_version": "p1",
        "symbol": "COFORGE", "action": "BUY", "consent": "accepted_as_proposal_not_order",
        "engine_style": "E3", "entry": 1488.80, "stop": 1290.00, "target": 2164.80,
        "engine_shares": 375, "size_multiplier": 1.0, "shares": 375,
        "evidence_ids": ["E3"], "thesis_ids": ["T1"], "requested_bucket": None,
        "filled": True, "net_r_inr": 1200.0, "censor_reason": None,
        "is_order": False, "is_fill": False, "arms_alert": False,
    }
    r.update(over)
    return r


# ── append + idempotence + immutability ─────────────────────────────────────
def test_append_and_idempotence() -> None:
    lab = L.empty_ledger()
    lab, o1 = L.append(lab, rec())
    ck("first append succeeds", o1["result"] == "appended", o1)
    ck("record id is a content hash", len(o1.get("id", "")) == 24, o1.get("id"))
    lab, o2 = L.append(lab, rec())
    ck("identical record is a duplicate, not a second row", o2["result"] == "duplicate", o2)
    ck("ledger still has exactly one row", len(lab["records"]) == 1, len(lab["records"]))
    lab, o3 = L.append(lab, rec(symbol="OTHER"))
    ck("a different record appends", o3["result"] == "appended", o3)
    ck("ledger now has two rows", len(lab["records"]) == 2)
    ck("ledger declares append-only", lab.get("append_only") is True)


def test_tamper_evident() -> None:
    lab, _ = L.append(L.empty_ledger(), rec())
    first = lab["records"][0]
    ck("id is derived from immutable fields, not a counter",
       first["id"] == L.record_id({k: v for k, v in first.items() if k not in ("id", "appended_at")}),
       first["id"])
    # editing an outcome changes the id -> a rewrite cannot masquerade as the same row
    tampered = dict(first)
    tampered["net_r_inr"] = 999999.0
    ck("editing the outcome changes the content hash",
       L.record_id({k: v for k, v in tampered.items() if k not in ("id", "appended_at")}) != first["id"])


# ── refusals: named, never silent ───────────────────────────────────────────
def test_refusals() -> None:
    cases = [
        ("wrong schema", rec(schema="nope"), "record schema"),
        ("missing symbol", rec(symbol=""), "missing required field: symbol"),
        ("bad action", rec(action="HOLD"), "action must be"),
        ("bad consent", rec(consent="bought"), "consent must be"),
        ("claims to be an order", rec(is_order=True), "proposals only"),
        ("claims to be a fill", rec(is_fill=True), "proposals only"),
        ("arms an alert", rec(arms_alert=True), "arms_alert is refused"),
        ("negative shares", rec(engine_shares=-1), "non-negative integer"),
        ("multiplier above 1", rec(size_multiplier=1.4), "down-only"),
        ("invented censor reason", rec(net_r_inr=None, censor_reason="because"), "censor_reason must be"),
        ("censored but carries an outcome", rec(censor_reason="expiry_before_target"), "censored record carries no outcome"),
        ("non-finite outcome", rec(net_r_inr=float("inf")), "finite number"),
    ]
    for name, r, expect in cases:
        lab, out = L.append(L.empty_ledger(), r)
        ck(f"refuses: {name}", out["result"] == "rejected", out)
        ck(f"refusal names the reason ({name})",
           any(expect in x for x in out.get("reasons", [])), out.get("reasons"))
        ck(f"nothing written on refusal ({name})", len(lab["records"]) == 0)


def test_ledger_never_holds_orders() -> None:
    lab, _ = L.append(L.empty_ledger(), rec())
    for r in lab["records"]:
        ck("no stored record claims is_order", r.get("is_order") is False)
        ck("no stored record claims arms_alert", r.get("arms_alert") is False)


# ── cohorts stay distinct ───────────────────────────────────────────────────
def test_cohorts() -> None:
    fx = L.emit_fixtures()
    c = fx["cohorts"]
    ck("proposed counts every row", c["proposed_total"] == len(fx["ledger"]["records"]), c["proposed_total"])
    ck("accepted is a subset of proposed", c["accepted_total"] <= c["proposed_total"])
    ck("filled is a subset of accepted", c["filled_total"] <= c["accepted_total"])
    ck("resolved + censored == proposed", c["resolved_total"] + c["censored_total"] == c["proposed_total"],
       (c["resolved_total"], c["censored_total"], c["proposed_total"]))
    # the three net-R figures are separate cohorts, never collapsed
    ck("net R: all-proposed is its own number", c["net_r_all_proposed"] == 1750.0, c["net_r_all_proposed"])
    ck("net R: accepted is its own number", c["net_r_accepted"] == 2150.0, c["net_r_accepted"])
    ck("net R: skipped counterfactual is its own number", c["net_r_skipped_counterfactual"] == -400.0,
       c["net_r_skipped_counterfactual"])
    ck("accepted net R differs from all-proposed (cohorts not merged)",
       c["net_r_accepted"] != c["net_r_all_proposed"])
    ck("every denominator states its n", all("n" in v for v in c["denominators"].values()), c["denominators"])
    ck("censored rows are counted by reason",
       sum(c["censored_by_reason"].values()) == c["censored_total"], c["censored_by_reason"])


def test_censored_is_not_zero() -> None:
    fx = L.emit_fixtures()
    c = fx["cohorts"]
    ck("a censored proposal does not enter the resolved denominator", c["resolved_total"] == 3, c["resolved_total"])
    ck("censored are reported separately, not as zero P&L", c["censored_total"] == 2, c["censored_total"])
    ck("censored carry a named reason",
       all(r.get("censor_reason") for r in fx["ledger"]["records"] if r.get("net_r_inr") is None))
    ck("no censored row has a net_r_inr of 0",
       not any(r.get("net_r_inr") == 0 for r in fx["ledger"]["records"] if r.get("censor_reason")))


# ── calibration refuses by name ─────────────────────────────────────────────
def test_calibration_refuses() -> None:
    fx = L.emit_fixtures()
    cal = fx["calibration"]
    ck("state is UNCALIBRATED", cal["state"] == "UNCALIBRATED", cal["state"])
    ck("no rate is printed", cal["rate"] is None, cal["rate"])
    ck("no Brier score is printed", cal["brier"] is None, cal["brier"])
    ck("the refusal names the missing owner decision",
       any("owner decision" in x for x in cal["refusals"]), cal["refusals"])
    ck("the refusal names C4 / DEC-087", any("C4" in x for x in cal["refusals"]), cal["refusals"])
    ck("the refusal names the frozen fields",
       all(k in " ".join(cal["refusals"]) for k in ("endpoint", "horizon", "tolerance")), cal["refusals"])
    ck("the n shortfall is stated", any("250" in x for x in cal["refusals"]), cal["refusals"])
    ck("n is printed with censoring stated", "censored" in cal["n_note"], cal["n_note"])


def test_calibration_still_refuses_with_an_owner_record_but_thin_n() -> None:
    fx = L.emit_fixtures()
    frozen = {"endpoint": "pivot", "horizon": "5 sessions", "bucket_mapping": "Low/Med/High",
              "tolerance": 0.05, "min_n": 250}
    cal = L.calibration(fx["ledger"], frozen)
    ck("a frozen record alone does not print a rate (n too thin)",
       cal["rate"] is None and cal["state"] == "UNCALIBRATED", cal)
    ck("the refusal now cites n, not the missing decision",
       any("has not earned a rate" in x for x in cal["refusals"]), cal["refusals"])


def test_calibration_incomplete_owner_record_is_refused() -> None:
    fx = L.emit_fixtures()
    partial = {"endpoint": "pivot"}
    cal = L.calibration(fx["ledger"], partial)
    ck("an incomplete owner record is refused by name", cal["rate"] is None, cal)
    ck("it names the missing fields",
       all(k in " ".join(cal["refusals"]) for k in ("horizon", "tolerance")), cal["refusals"])


def test_brier_requires_probability_and_event() -> None:
    lab = L.empty_ledger()
    # 250 resolved proposals with events but NO probabilities -> Brier must refuse
    for i in range(250):
        lab, _ = L.append(lab, rec(proposal_id=f"P-{i:04d}", net_r_inr=1.0, filled=True, hit=True))
    frozen = {"endpoint": "pivot", "horizon": "5 sessions", "bucket_mapping": "L/M/H",
              "tolerance": 0.05, "min_n": 250}
    cal = L.calibration(lab, frozen)
    ck("Brier refuses without a defined probability", cal["brier"] is None, cal)
    ck("state is PARTIAL, not CALIBRATED", cal["state"] == "PARTIAL", cal["state"])
    ck("the refusal names probability AND event",
       any("probability" in x and "event" in x for x in cal["refusals"]), cal["refusals"])


def test_empty_ledger_is_honest() -> None:
    c = L.cohorts(L.empty_ledger())
    ck("empty ledger reports zero proposed", c["proposed_total"] == 0)
    ck("empty ledger does not invent a net R", c["net_r_all_proposed"] == 0.0)
    cal = L.calibration(L.empty_ledger(), None)
    ck("empty ledger is UNCALIBRATED", cal["state"] == "UNCALIBRATED")
    ck("empty ledger prints no rate", cal["rate"] is None)


def main() -> int:
    test_append_and_idempotence()
    test_tamper_evident()
    test_refusals()
    test_ledger_never_holds_orders()
    test_cohorts()
    test_censored_is_not_zero()
    test_calibration_refuses()
    test_calibration_still_refuses_with_an_owner_record_but_thin_n()
    test_calibration_incomplete_owner_record_is_refused()
    test_brier_requires_probability_and_event()
    test_empty_ledger_is_honest()
    passed = sum(1 for _, ok, _ in CHECKS if ok)
    for name, ok, detail in CHECKS:
        if not ok:
            print(f"FAIL {name} {detail}")
    print(f"RECEIPT: {passed} passed, {len(CHECKS) - passed} failed")
    return 0 if passed == len(CHECKS) else 1


if __name__ == "__main__":
    raise SystemExit(main())