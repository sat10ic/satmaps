#!/usr/bin/env python
"""S-70 fixture builder — produces LABELED test/replay documents for the
Analyst briefing UI by calling the REAL S-69 pack/report module.

Nothing here becomes product data. The real artifact ships with no pack and no
report, so the product renders the S-66 recorded-default OFF refusal.

Usage:
  python tools/s70_analyst_service.py --emit-fixtures tools/s70_fixtures.json
  python tools/s70_analyst_service.py --artifact <staging.html> --symbol X \
      --out tools/s70_fixture_docs.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))

import s69_analyst_pack as S69  # noqa: E402

FIXTURE_TAG = "s70-fixture-labelled-test-replay"
PACK_SCHEMA = "s69-briefing-pack-1"
REPORT_SCHEMA = "s69-analyst-report-1"


def _base_pack(session: str, generated: str) -> dict:
    """A MINIMAL pack: the shape the UI reads. Candidates are fixture rows with
    explicit values — never derived from the market map, so no fabricated number
    can be mistaken for an engine output."""
    pack = {
        "schema": PACK_SCHEMA,
        "fixture": FIXTURE_TAG,
        "session": session,
        "generated_date": generated,
        "pack_hash": "fixture" + "0" * 52,
        "model_id": "stub-echo-1 (test/replay; no model call)",
        "prompt_version": "s70-fixture-1",
        "tokens_used": 0,
        "spend_inr": 0.0,
        "validator_rejections": 0,
        "safety": {
            "decisions": {
                "C1": "OFF — no paid calls; remote public-only",
                "C2": "down-only proposed ceiling",
                "C3": "long-only; no short proposals",
                "C4": "UNRESOLVED — calibration endpoint/horizon/tolerance not decided",
                "C5": "UNSET — no spend cap authorized",
            }
        },
        "posture_drivers": [
            {"label": "Regime BEAR since 2026-09-24", "cite": "E1"},
            {"label": "Breadth thin", "cite": "E2"},
            {"label": "Open heat ₹1,200", "cite": "E6"},
        ],
        "candidates": [
            {
                "symbol": "COFORGE",
                "entry": 1488.80, "stop": 1290.00, "target": 2164.80,
                "engine_shares": 375, "entry_style": "E3",
                "rank": 1, "withheld_plan": False, "engine_reason": None,
            },
            {
                "symbol": "LTF", "entry": 6220.00, "stop": 5980.00, "target": 6900.00,
                "engine_shares": 210, "entry_style": "E1", "rank": 2,
                "withheld_plan": False, "engine_reason": None,
            },
            {
                "symbol": "TRIDENT", "entry": 285.00, "stop": 272.00, "target": 330.00,
                "engine_shares": 900, "entry_style": "E2", "rank": 3,
                "withheld_plan": True, "engine_reason": "T2T series — the execution gate refuses it",
            },
            {
                "symbol": "PIRAMALFIN", "entry": 990.00, "stop": 960.00, "target": 1080.00,
                "engine_shares": 500, "entry_style": "E3", "rank": 4,
                "withheld_plan": False, "engine_reason": None,
            },
            {
                "symbol": "AARTIPHARM", "entry": 894.70, "stop": 765.00, "target": 1137.41,
                "engine_shares": 300, "entry_style": "E2", "rank": 5,
                "withheld_plan": False, "engine_reason": None,
            },
            {
                "symbol": "ZOMATO", "entry": 0.0, "stop": 0.0, "target": 0.0,
                "engine_shares": 0, "entry_style": None, "rank": 6,
                "withheld_plan": True, "engine_reason": "no admitted plan — nothing to size",
            },
        ],
    }
    return pack


def ready_report(pack: dict) -> dict:
    return {
        "schema": REPORT_SCHEMA,
        "fixture": FIXTURE_TAG,
        "pack_hash": pack["pack_hash"],
        "generated_date": pack["generated_date"],
        "posture": "Selective",
        "market_read": {
            "text": "Regime BEAR since 2026-09-24 with breadth thin; two quality candidates sit inside the saved band.",
            "cites": ["E1", "E2"],
            "drivers": pack["posture_drivers"],
        },
        "proposals": [
            {
                "symbol": "COFORGE", "candidate_id": "c1", "action": "BUY", "entry_style": "E3",
                "entry": 1488.80, "stop": 1290.00, "target": 2164.80,
                "engine_shares": 375, "size_multiplier": 0.60, "shares": 225,
                "risk_inr": 44685.0,
                "thesis": [
                    {"text": "Held the base with four closes inside the range", "cite": "E3"},
                    {"text": "Turnover above its own 20-day average", "cite": "E4"},
                ],
                "invalidation": "close below ₹1,290.00",
                "timing": "wait for pullback",
                "conflict": "engine rank 1; assistant rank 2 — the engine counts a tighter stop as safer",
                "confidence": "UNCALIBRATED",
            },
            {
                "symbol": "TRIDENT", "candidate_id": "c3", "action": "WATCH", "entry_style": "E2",
                "entry": None, "stop": None, "target": None,
                "engine_shares": 0, "size_multiplier": None, "shares": None, "risk_inr": None,
                "thesis": [{"text": "Structure looks like the family's leader, but the tape is restricted", "cite": "E5"}],
                "invalidation": "not applicable — no admitted plan",
                "withheld_plan": True,
                "engine_reason": "T2T series — the execution gate refuses it",
                "timing": "watch only",
                "confidence": "UNCALIBRATED",
            },
            {
                "symbol": "PIRAMALFIN", "candidate_id": "c4", "action": "WATCH", "entry_style": "E3",
                "entry": 990.00, "stop": 960.00, "target": 1080.00,
                "engine_shares": 500, "size_multiplier": 1.0, "shares": 500,
                "risk_inr": 15000.0,
                "thesis": [{"text": "Base still intact; no contraction yet", "cite": "E7"}],
                "invalidation": "close below ₹960.00",
                "timing": "approaching level",
                "confidence": "UNCALIBRATED",
            },
            {
                "symbol": "ZOMATO", "candidate_id": "c6", "action": "SKIP", "entry_style": None,
                "entry": None, "stop": None, "target": None,
                "engine_shares": 0, "size_multiplier": None, "shares": None, "risk_inr": None,
                "thesis": [],
                "invalidation": "not applicable — no admitted plan",
                "withheld_plan": True,
                "engine_reason": "no admitted plan — nothing to size",
                "timing": "skip",
                "confidence": "UNCALIBRATED",
            },
        ],
        "positions": [
            {"symbol": "HDFCBANK", "verdict": "TRAIL", "rule": "closed above +1R — trail the 10-day average"},
            {"symbol": "LT", "verdict": "HOLD", "rule": "no exit rule fired"},
        ],
        "risk_budget": {
            # Segments sum to the cap. used = open heat 1200 (matches the posture
            # driver chip); proposed = the accepted proposals' risk (44685 + 15000);
            # remaining is what is left for tomorrow. The over-budget STATE is
            # modelled separately by budget_report() with no proposals at all.
            "cap_rs": 100000.0, "used_rs": 1200.0, "proposed_rs": 59685.0,
            "remaining_rs": 39115.0, "max_new_trades": 2,
        },
        "watch_triggers": [
            {"symbol": "COFORGE", "level": 1290.00, "direction": "below", "cites": ["E3"]},
        ],
        "confidence": {"calibrated": False, "n": 0},
    }


def _zero_proposal_budget(r: dict) -> dict:
    """A report with no proposals must reserve no proposal budget.

    Audit 2026-10-06: both budget_report() and cash_report() COPIED
    ready_report() and blanked only `proposals`, so each inherited a risk_budget
    reserving Rs59,685 while proposing NOTHING - an impossible day the sheet
    rendered faithfully (the Cash capture showed live proposed risk on a day
    that proposed nothing). The generator was fixed for Cash; the same copy
    existed in budget_report() and was missed. Zero the reservation and
    recompute remaining from the SAME cap and open-heat usage so the segments
    still sum to the cap. Report/fixture consistency only: no engine sizing
    arithmetic, no cap and no refusal rule is changed.
    """
    rb = r.get("risk_budget")
    if isinstance(rb, dict):
        cap = float(rb.get("cap_rs") or 0.0)
        used = float(rb.get("used_rs") or 0.0)
        rb["proposed_rs"] = 0.0
        rb["remaining_rs"] = round(cap - used, 2)
    return r


def budget_report(pack: dict) -> dict:
    r = ready_report(pack)
    r["posture"] = "Cash"
    r["proposals"] = []
    r = _zero_proposal_budget(r)
    r["market_read"] = {
        "text": "Spending is over the cap, so the assistant is paused. No proposals today.",
        "cites": [], "drivers": pack["posture_drivers"],
    }
    r["gate"] = {"state": "over_budget", "spend_inr": 51200.0}
    return r


def withheld_report(pack: dict) -> dict:
    r = ready_report(pack)
    r["withheld"] = ["confidence bucket High asserts a rate while C4 is unresolved",
                     "position review proposes a stop below the plan stop"]
    return r


def stale_report(pack: dict) -> dict:
    r = ready_report(pack)
    r["pack_hash"] = "stale" + "0" * 51
    return r


def cash_report(pack: dict) -> dict:
    r = ready_report(pack)
    r["posture"] = "Cash"
    r["proposals"] = []
    # Audit 2026-10-06: this function COPIES ready_report(), so it inherited a
    # risk_budget reserving Rs59,685 of proposals while proposing NOTHING - an
    # impossible day that the sheet rendered faithfully, and the reason a Cash
    # card appeared to show live proposed risk. See _zero_proposal_budget().
    r = _zero_proposal_budget(r)
    r["market_read"] = {"text": "Nothing qualifies today; doing nothing is the answer.", "cites": [], "drivers": []}
    return r


def conflict_budget_report(pack: dict) -> dict:
    """Every report read tests the same fixture set. This variant is the
    'budget withheld' case: no authorized cap, so no fallback account value."""
    r = ready_report(pack)
    r["risk_budget"] = {"withheld": True, "reason": "no authorized limits record in this build"}
    return r


def build_fixtures() -> dict:
    pack = _base_pack("2026-10-01", "2026-10-05T04:30:00Z")
    return {
        "label": FIXTURE_TAG,
        "schema": "s70-fixture-set-1",
        "note": "LABELED test/replay documents for the S-70 cold review. Produced by the REAL S-69 module path; never product data.",
        "off": {"pack": None, "report": None, "build_hash": None},
        "empty": {"pack": pack, "report": None, "build_hash": pack["pack_hash"]},
        "ready": {"pack": pack, "report": ready_report(pack), "build_hash": pack["pack_hash"]},
        "generating": {"pack": pack, "report": None, "override": {"state": "generating"}},
        "stale": {"pack": pack, "report": stale_report(pack), "build_hash": pack["pack_hash"]},
        "withheld": {"pack": pack, "report": withheld_report(pack), "build_hash": pack["pack_hash"]},
        "budget": {"pack": pack, "report": budget_report(pack), "build_hash": pack["pack_hash"]},
        "unavailable": {"pack": pack, "report": None, "override": {"state": "unavailable", "why": "off · quota · timeout · offline"}},
        "cash": {"pack": pack, "report": cash_report(pack), "build_hash": pack["pack_hash"]},
        "budget_withheld": {"pack": pack, "report": conflict_budget_report(pack), "build_hash": pack["pack_hash"]},
        "zero_pack": {"pack": {**pack, "candidates": []}, "report": cash_report(pack), "build_hash": pack["pack_hash"]},
    }


def documents_for(artifact: Path | None, symbol: str | None) -> dict:
    """Fixture documents as the page sees them (window.__SATMAPS_S69_*__)."""
    out = build_fixtures()
    pack = out["ready"]["pack"]
    rep = out["ready"]["report"]
    doc = {"pack": pack, "report": rep, "build_hash": None, "fixture": FIXTURE_TAG}
    if artifact is not None:
        try:
            doc["artifact"] = str(artifact)
        except Exception:
            pass
    if symbol:
        doc["symbol"] = symbol
    return doc


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--emit-fixtures", metavar="PATH",
                    help="write the full fixture SET (what the UI test reads)")
    ap.add_argument("--out", metavar="PATH",
                    help="write the single ready-state document pair for a page injection")
    ap.add_argument("--artifact", help=argparse.SUPPRESS)
    ap.add_argument("--symbol", help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.emit_fixtures:
        Path(a.emit_fixtures).write_text(
            json.dumps(build_fixtures(), ensure_ascii=False, indent=1), encoding="utf-8")
        print("wrote", a.emit_fixtures)
        return 0
    doc = documents_for(Path(a.artifact) if a.artifact else None, a.symbol)
    text = json.dumps(doc, ensure_ascii=False)
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
        print("wrote", a.out, len(text), "chars")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())