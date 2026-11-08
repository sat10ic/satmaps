#!/usr/bin/env python
"""S-70 tests — fixture shape + honesty invariants over the ANALYST SERVICE layer.

Run: C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s70_briefing.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))

import s70_analyst_service as S70  # noqa: E402

CHECKS: list[tuple[str, bool, str]] = []


def ck(name: str, ok: bool, detail: str = "") -> None:
    CHECKS.append((name, bool(ok), detail))


def _load_fixtures() -> dict:
    """The SHIPPED fixture set that the UI probes inject, read from disk.

    Tests the generator alone can pass while the artifact still carries the
    defect: tools/s70_fixtures.json is what tools/s70_v70_mech_probe.cjs and
    tools/s70_cold_review.cjs load, so it is the surface that must be correct.
    """
    return json.loads((HERE / "s70_fixtures.json").read_text(encoding="utf-8"))


def test_fixture_set_shape() -> None:
    fx = S70.build_fixtures()
    for key in ("off", "empty", "ready", "generating", "stale", "withheld",
                "budget", "unavailable", "cash", "budget_withheld", "zero_pack"):
        ck(f"fixture set has '{key}'", key in fx, sorted(fx.keys()))
    ck("fixture set is labelled", fx.get("label") == S70.FIXTURE_TAG, fx.get("label"))
    for key, d in fx.items():
        if not isinstance(d, dict):
            continue
        p, r = d.get("pack"), d.get("report")
        if p is not None:
            ck(f"{key}: pack schema", p.get("schema") == S70.PACK_SCHEMA, p.get("schema"))
            ck(f"{key}: pack labelled", p.get("fixture") == S70.FIXTURE_TAG, p.get("fixture"))
            dec = (p.get("safety") or {}).get("decisions") or {}
            for c in ("C1", "C2", "C3", "C4", "C5"):
                ck(f"{key}: pack carries {c}", bool(dec.get(c)), dec.get(c))
            ck(f"{key}: C4 unresolved", "UNRESOLVED" in dec.get("C4", ""), dec.get("C4"))
            ck(f"{key}: C5 unset", "UNSET" in dec.get("C5", ""), dec.get("C5"))
        if r is not None:
            ck(f"{key}: report schema", r.get("schema") == S70.REPORT_SCHEMA, r.get("schema"))
            ck(f"{key}: report labelled", r.get("fixture") == S70.FIXTURE_TAG, r.get("fixture"))


def test_ready_report_rules() -> None:
    fx = S70.build_fixtures()
    r = fx["ready"]["report"]
    ck("posture is one of five", r["posture"] in ("Press", "Normal", "Selective", "Defensive", "Cash"), r["posture"])
    ck("at most five proposals", len(r["proposals"]) <= 5, len(r["proposals"]))
    ck("proposals ordered", [p["symbol"] for p in r["proposals"]][:2] == ["COFORGE", "TRIDENT"])

    # S-69 §4: a withheld plan may never be BUY.
    for p in r["proposals"]:
        if p.get("withheld_plan"):
            ck(f"withheld {p['symbol']} is not BUY", p["action"] != "BUY", p["action"])
            ck(f"withheld {p['symbol']} names the engine reason", bool(p.get("engine_reason")), p.get("engine_reason"))
        ck(f"{p['symbol']} thesis <= 3", len(p.get("thesis") or []) <= 3, len(p.get("thesis") or []))
        if p.get("confidence") is not None:
            ck(f"{p['symbol']} confidence is the token, never a number",
               p["confidence"] == "UNCALIBRATED", p["confidence"])

    # size_multiplier down-only and shares <= engine shares.
    for p in r["proposals"]:
        if p.get("engine_shares") and p.get("shares") is not None:
            ck(f"{p['symbol']} shares <= engine", p["shares"] <= p["engine_shares"],
               (p["shares"], p["engine_shares"]))
        if p.get("size_multiplier") is not None:
            ck(f"{p['symbol']} multiplier in [0,1]", 0.0 <= p["size_multiplier"] <= 1.0,
               p["size_multiplier"])

    # conflict line present on the fixture that models a rank disagreement.
    ck("a conflict line exists", any(p.get("conflict") for p in r["proposals"]))

    # budget: the three segments reconcile.
    rb = r["risk_budget"]
    total = rb["cap_rs"]
    ck("budget used+proposed+remaining == cap",
       abs((rb["used_rs"] + rb["proposed_rs"] + rb["remaining_rs"]) - total) < 1e-6,
       (rb["used_rs"], rb["proposed_rs"], rb["remaining_rs"], total))
    ck("proposed over remaining is visible (meter shows both)", rb["proposed_rs"] > rb["remaining_rs"])

    # confidence: no rate anywhere while C4 unresolved.
    ck("confidence not calibrated", r["confidence"]["calibrated"] is False)
    ck("confidence n is present", isinstance(r["confidence"].get("n"), int))
    blob = json.dumps(r)
    ck("no percent-with-n confidence string in the report",
       not re.search(r'"confidence"\s*:\s*"?\d+(\.\d+)?%', blob), "confidence rate")


def test_other_states() -> None:
    fx = S70.build_fixtures()
    ck("budget state pauses", fx["budget"]["report"]["gate"]["state"] == "over_budget")
    ck("budget state has no proposals", fx["budget"]["report"]["proposals"] == [])
    ck("cash state is cash", fx["cash"]["report"]["posture"] == "Cash" and fx["cash"]["report"]["proposals"] == [])
    ck("withheld state names reasons", len(fx["withheld"]["report"]["withheld"]) >= 2)
    ck("stale state hash differs", fx["stale"]["report"]["pack_hash"] != fx["ready"]["report"]["pack_hash"])
    ck("empty state has pack but no report", fx["empty"]["pack"] is not None and fx["empty"]["report"] is None)
    ck("off state has neither", fx["off"]["pack"] is None and fx["off"]["report"] is None)
    ck("unavailable override carries why", fx["unavailable"]["override"]["why"].startswith("off"))
    bw = fx["budget_withheld"]["report"]["risk_budget"]
    ck("withheld budget names its reason", bw.get("withheld") is True and "authorized limits" in bw.get("reason", ""))

    zero = fx["zero_pack"]["pack"]
    ck("zero-candidate pack has empty candidates", zero["candidates"] == [])


def test_no_preview_dummy_in_service() -> None:
    """The service must never emit the preview's dummy values as data."""
    fx = S70.build_fixtures()
    r = fx["ready"]["report"]
    joined = json.dumps(r)
    ck("no DUMMY token in any report", "DUMMY" not in joined)
    ck("no 'Design fixture' marker in a report", "design fixture" not in joined.lower())
    for p in r["proposals"]:
        if p.get("entry") is not None:
            ck(f"{p['symbol']} entry is a number", isinstance(p["entry"], (int, float)), p["entry"])
            ck(f"{p['symbol']} entry is positive", p["entry"] > 0, p["entry"])


def test_real_s69_module_is_importable_and_untouched() -> None:
    import s69_analyst_pack as S69
    ck("S-69 safety contract callable", callable(S69.safety_contract))
    ck("S-69 report validator callable", callable(S69.validate_report))
    sc = S69.safety_contract()
    blob = json.dumps(sc.get("decisions", []))
    ck("S-69 C4 unresolved", "UNRESOLVED" in blob, "")
    ck("S-69 C5 unset", "UNSET" in blob, "")


def test_cash_report_is_internally_consistent():
    """A Cash day proposes nothing, so it must reserve no proposal budget.

    Audit 2026-10-06: the Cash card visibly showed proposed risk Rs59,685. The
    cause was cash_report() copying ready_report() and blanking only `proposals`,
    so the sheet faithfully rendered an impossible day. Fixed at the generator;
    this locks it so a copied budget cannot return.
    """
    fx = S70.build_fixtures()
    rep = fx["cash"]["report"]
    rb = rep["risk_budget"]
    ck("cash posture is Cash", rep.get("posture") == "Cash", rep.get("posture"))
    ck("cash has zero proposals", len(rep.get("proposals") or []) == 0,
       len(rep.get("proposals") or []))
    ck("a no-proposal day reserves no proposal budget",
       float(rb.get("proposed_rs") or 0) == 0.0, rb.get("proposed_rs"))
    seg = float(rb["used_rs"]) + float(rb["proposed_rs"]) + float(rb["remaining_rs"])
    ck("cash budget segments still sum to the cap",
       abs(seg - float(rb["cap_rs"])) < 0.01,
       "sum=%s cap=%s" % (seg, rb["cap_rs"]))
    # control: a day that DOES propose must still reserve budget
    rrb = fx["ready"]["report"]["risk_budget"]
    ck("ready still reserves proposal budget",
       float(rrb.get("proposed_rs") or 0) > 0, rrb.get("proposed_rs"))


def test_every_no_proposal_state_reserves_no_budget():
    """Any report with zero proposals must reserve zero proposal budget.

    The Cash fix (audit 2026-10-06) was applied to cash_report() only. A
    mechanical sweep of every emitted fixture state then found budget_report()
    carried the SAME copy defect: posture Cash, proposals [], and a risk_budget
    still reserving Rs59,685. This locks the invariant across ALL no-proposal
    states so a third copy cannot slip through.
    """
    fx = _load_fixtures()
    no_proposal_states = []
    for key, doc in fx.items():
        if not isinstance(doc, dict) or "report" not in doc:
            continue
        rep = doc["report"]
        if not isinstance(rep, dict):
            continue
        props = rep.get("proposals")
        if props is not None and len(props) == 0:
            no_proposal_states.append(key)
    ck("at least the cash and budget states have zero proposals",
       {"cash", "budget"}.issubset(set(no_proposal_states)),
       sorted(no_proposal_states))
    for key in sorted(no_proposal_states):
        rb = fx[key]["report"].get("risk_budget") or {}
        if rb.get("withheld"):
            continue  # an explicitly withheld budget is an honest 'unknown'
        proposed = float(rb.get("proposed_rs") or 0)
        cap, used = float(rb.get("cap_rs") or 0), float(rb.get("used_rs") or 0)
        rem = float(rb.get("remaining_rs") or 0)
        ck("%s: no-proposal day reserves no proposal budget" % key,
           proposed == 0.0, proposed)
        ck("%s: budget segments sum to the cap" % key,
           abs((used + proposed + rem) - cap) < 0.01,
           "cap=%s used=%s proposed=%s remaining=%s" % (cap, used, proposed, rem))
    # control: a day that DOES propose must still reserve budget
    ready_rb = fx["ready"]["report"].get("risk_budget") or {}
    ck("a proposing day still reserves budget (control)",
       float(ready_rb.get("proposed_rs") or 0) > 0, ready_rb.get("proposed_rs"))


def main() -> int:
    test_fixture_set_shape()
    test_ready_report_rules()
    test_other_states()
    test_no_preview_dummy_in_service()
    test_real_s69_module_is_importable_and_untouched()
    test_cash_report_is_internally_consistent()
    test_cash_fixture_is_internally_consistent()
    test_ready_fixture_still_reserves_budget()
    test_every_no_proposal_state_reserves_no_budget()
    passed = sum(1 for _, ok, _ in CHECKS if ok)
    for name, ok, detail in CHECKS:
        if not ok:
            print(f"FAIL {name} {detail}")
    print(f"RECEIPT: {passed} passed, {len(CHECKS) - passed} failed")
    return 0 if passed == len(CHECKS) else 1


def test_cash_fixture_is_internally_consistent():
    """A Cash posture proposes nothing, so it must reserve no proposal budget.

    Audit 2026-10-06: the Cash card visibly showed proposed risk Rs59,685. The
    cause was the FIXTURE, not the engine - it carried a risk_budget identical
    to the ready fixture while holding zero proposals. This reads the SHIPPED
    tools/s70_fixtures.json (what the UI probes actually inject), not just a
    freshly built one, because a generator fix that was never re-emitted would
    leave the artifact showing the audit's number.
    """
    fx = _load_fixtures()
    cash = fx["cash"]["report"]
    n = len(cash.get("proposals") or [])
    rb = cash.get("risk_budget") or {}
    ck("cash fixture posture is Cash", cash.get("posture") == "Cash", cash.get("posture"))
    ck("cash fixture has zero proposals", n == 0, n)
    ck("a no-proposal day reserves no proposal budget",
       float(rb.get("proposed_rs") or 0) == 0.0, rb.get("proposed_rs"))
    cap, used = float(rb.get("cap_rs") or 0), float(rb.get("used_rs") or 0)
    rem = float(rb.get("remaining_rs") or 0)
    ck("remaining equals cap - used when nothing is proposed",
       abs((cap - used) - rem) < 0.01,
       "cap=%s used=%s remaining=%s" % (cap, used, rem))
    # the audit's literal number must not be sitting in the shipped Cash fixture
    ck("cash fixture no longer carries the audit's Rs59,685",
       float(rb.get("proposed_rs") or 0) != 59685.0, rb.get("proposed_rs"))


def test_ready_fixture_still_reserves_budget():
    """Control: a day WITH proposals must still show a non-zero reservation."""
    fx = _load_fixtures()
    rb = fx["ready"]["report"].get("risk_budget") or {}
    ck("the ready fixture still reserves proposal budget",
       float(rb.get("proposed_rs") or 0) > 0, rb.get("proposed_rs"))


if __name__ == "__main__":
    raise SystemExit(main())
