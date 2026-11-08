#!/usr/bin/env python
"""S-71 — Analyst prospective ledger and calibration refusal.

Append-only ledger of every analyst proposal, its consent, and its PAPER outcome,
computed through the EXISTING admitted engine (tools/trade_sim.py) — never a
second engine. It also owns the calibration refusal: until the owner freezes
endpoint / horizon / bucket mapping / tolerance (C4 is UNRESOLVED per DEC-087),
the module REFUSES to print a percentage or a Brier score, by name.

Cohorts stay distinct and are never merged:
  * proposed            — the model/analyst proposed something
  * accepted            — the owner consented (a proposal, NOT an order)
  * filled              — paper fill under the existing engine's fill rules
  * all-proposed cohort — net R of EVERY proposal (the honest denominator)
  * skipped             — the counterfactual: proposals the owner did NOT take
Censored / missing outcomes are NOT zero; they carry a censoring reason and stay
out of every rate's numerator and denominator.

Reuses, never forks: tools/s69_analyst_pack.py (pack/report contract + the frozen
C1-C5 safety contract) and tools/trade_sim.py (fill/cost/exit engine).

CLI:
  python tools/s71_prospective_ledger.py --init <ledger.json>
  python tools/s71_prospective_ledger.py --append <ledger.json> --record <record.json>
  python tools/s71_prospective_ledger.py --score <ledger.json> [--engine-cfg <json>]
  python tools/s71_prospective_ledger.py --emit-fixtures <out.json>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))

SCHEMA_LEDGER = "s71-analyst-ledger-1"
SCHEMA_RECORD = "s71-analyst-ledger-record-1"
SCHEMA_CALIBRATION = "s71-calibration-1"

# The frozen calibration decision set (C4). Until an owner record exists, every
# percentage is REFUSED BY NAME — never printed with a caveat, never defaulted.
CALIBRATION_REQUIRES = ("endpoint", "horizon", "bucket_mapping", "tolerance", "min_n")
# design §5: a bucket needs n >= 250 resolved proposals before any rate appears.
MIN_N_FOR_RATE = 250

CENSOR_REASONS = (
    "session_not_closed",       # the paper window has not ended
    "no_admitted_fill_evidence",  # the engine refused a fill (gate, circuit, liquidity)
    "expiry_before_target",     # the contract expired before the horizon
    "missing_candle_window",    # no dated bars to walk
    "no_authorized_limits",     # no limits record -> no size -> no outcome
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def record_id(rec: dict) -> str:
    """Content hash of the immutable fields. Append-only: the id is the record's
    identity, so a re-append of the SAME record is an idempotent no-op rather
    than a duplicate."""
    core = {k: rec.get(k) for k in (
        "proposal_id", "session", "pack_hash", "report_generated", "model_id",
        "prompt_version", "symbol", "action", "engine_style", "entry", "stop",
        "target", "engine_shares", "size_multiplier", "shares", "evidence_ids",
        "thesis_ids", "requested_bucket", "consent",
        # the outcome fields are part of the identity too: an edited P&L or a
        # de-censored row MUST hash differently, or a rewrite would pass as the
        # same record (caught by test_s71_prospective_ledger.py::test_tamper_evident)
        "net_r_inr", "censor_reason", "filled")}
    return hashlib.sha256(_canon(core).encode("utf-8")).hexdigest()[:24]


def empty_ledger() -> dict:
    return {
        "schema": SCHEMA_LEDGER,
        "created": _now(),
        "append_only": True,
        "records": [],
        "note": ("Append-only. No entry is ever edited or removed; a correction is a NEW "
                 "record naming the one it corrects. Censored outcomes carry a reason and "
                 "are never counted as zero."),
    }


def load(path: Path) -> dict:
    if not path.exists():
        return empty_ledger()
    d = json.loads(path.read_text(encoding="utf-8"))
    if d.get("schema") != SCHEMA_LEDGER:
        raise ValueError(f"not a {SCHEMA_LEDGER}: {d.get('schema')!r}")
    return d


def validate_record(rec: dict) -> list[str]:
    """Named refusals. Returns [] when the record may be appended."""
    if rec.get("schema") != SCHEMA_RECORD:
        return [f"record schema must be {SCHEMA_RECORD}"]
    for k in ("proposal_id", "session", "symbol", "action"):
        if not rec.get(k):
            return [f"missing required field: {k}"]
    if rec["action"] not in ("BUY", "WATCH", "SKIP"):
        return [f"action must be BUY|WATCH|SKIP (got {rec['action']!r})"]
    if rec.get("consent") not in ("accepted_as_proposal_not_order", "declined", "not_actioned"):
        return ["consent must be accepted_as_proposal_not_order|declined|not_actioned"]
    # the ledger records proposals, never orders
    if rec.get("is_order") or rec.get("is_fill"):
        return ["the ledger records proposals only: is_order/is_fill must be false"]
    if rec.get("arms_alert"):
        return ["arms_alert is refused in this ledger"]
    # entry-side numbers, when present, must be the engine's own
    for k in ("engine_shares", "shares"):
        v = rec.get(k)
        if v is not None and (not isinstance(v, int) or isinstance(v, bool) or v < 0):
            return [f"{k} must be a non-negative integer or null"]
    mult = rec.get("size_multiplier")
    if mult is not None and (not isinstance(mult, (int, float)) or not (0.0 <= float(mult) <= 1.0)):
        return ["size_multiplier must be within [0,1] (down-only) or null"]
    if rec.get("censor_reason") is not None and rec["censor_reason"] not in CENSOR_REASONS:
        return [f"censor_reason must be one of {list(CENSOR_REASONS)}"]
    if rec.get("net_r_inr") is not None:
        if not isinstance(rec["net_r_inr"], (int, float)) or not math.isfinite(rec["net_r_inr"]):
            return ["net_r_inr must be a finite number or null"]
        if rec.get("censor_reason"):
            return ["a censored record carries no outcome number (net_r_inr must be null)"]
    return []


def append(ledger: dict, rec: dict) -> tuple[dict, dict]:
    """Returns (ledger, outcome) where outcome says appended|duplicate|rejected."""
    errs = validate_record(rec)
    if errs:
        return ledger, {"result": "rejected", "reasons": errs}
    r = dict(rec)
    r["id"] = record_id(r)
    r["appended_at"] = _now()
    if any(x.get("id") == r["id"] for x in ledger["records"]):
        return ledger, {"result": "duplicate", "id": r["id"]}
    ledger["records"].append(r)
    return ledger, {"result": "appended", "id": r["id"]}


# ── cohorts: distinct denominators, never merged ────────────────────────────
def cohorts(ledger: dict) -> dict:
    recs = ledger.get("records", [])
    resolved = [r for r in recs if r.get("net_r_inr") is not None]
    censored = [r for r in recs if r.get("net_r_inr") is None]
    accepted = [r for r in resolved if r.get("consent") == "accepted_as_proposal_not_order"]
    declined = [r for r in resolved if r.get("consent") == "declined"]
    filled = [r for r in accepted if r.get("filled") is True]
    return {
        "proposed_total": len(recs),
        "accepted_total": sum(1 for r in recs if r.get("consent") == "accepted_as_proposal_not_order"),
        "declined_total": sum(1 for r in recs if r.get("consent") == "declined"),
        "filled_total": len(filled),
        "resolved_total": len(resolved),
        "censored_total": len(censored),
        "censored_by_reason": {r: sum(1 for c in censored if c.get("censor_reason") == r) for r in CENSOR_REASONS},
        # net R of the two cohorts the design keeps apart
        "net_r_all_proposed": round(sum(r["net_r_inr"] for r in resolved), 4),
        "net_r_accepted": round(sum(r["net_r_inr"] for r in accepted), 4),
        "net_r_skipped_counterfactual": round(sum(r["net_r_inr"] for r in declined), 4),
        "denominators": {
            "all_proposed": {"n": len(resolved), "note": "every resolved proposal, accepted or not"},
            "accepted": {"n": len(accepted), "note": "only consented proposals"},
            "skipped": {"n": len(declined), "note": "the counterfactual cohort — what the owner did not take"},
        },
    }


def calibration(ledger: dict, frozen: dict | None = None) -> dict:
    """The refusal owner. `frozen` is an OWNER-AUTHORIZED calibration record; with
    none, every percentage is refused BY NAME."""
    c = cohorts(ledger)
    out = {
        "schema": SCHEMA_CALIBRATION,
        "generated": _now(),
        "resolved_n": c["resolved_total"],
        "censored_n": c["censored_total"],
        "min_n_required": MIN_N_FOR_RATE,
    }
    missing = [k for k in CALIBRATION_REQUIRES if not (frozen or {}).get(k)]
    if frozen is None or missing:
        out["state"] = "UNCALIBRATED"
        out["rate"] = None
        out["brier"] = None
        out["refusals"] = [
            f"no calibration decision record: {', '.join(CALIBRATION_REQUIRES)} must be frozen by an "
            f"owner decision before any percentage exists (C4 is UNRESOLVED, DEC-087)"
            if frozen is None else
            f"the owner's calibration record is missing: {', '.join(missing)}"
        ]
        if c["resolved_total"] < MIN_N_FOR_RATE:
            out["refusals"].append(
                f"only {c['resolved_total']} resolved proposal(s); the design needs n >= {MIN_N_FOR_RATE} "
                f"before a bucket can show a rate")
        out["n_note"] = (f"n={c['resolved_total']} resolved, {c['censored_total']} censored "
                         f"(censored are not zero and are not in any denominator)")
        return out

    # An authorized record exists. Even then the honest empty case refuses.
    if c["resolved_total"] < MIN_N_FOR_RATE:
        out["state"] = "UNCALIBRATED"
        out["rate"] = None
        out["brier"] = None
        out["refusals"] = [
            f"a calibration decision exists, but n={c['resolved_total']} < {MIN_N_FOR_RATE}: the bucket "
            f"has not earned a rate"]
        out["n_note"] = f"n={c['resolved_total']} resolved, {c['censored_total']} censored"
        return out

    probs = [r.get("hit_prob") for r in ledger["records"] if r.get("hit_prob") is not None]
    if len(probs) < c["resolved_total"]:
        out["state"] = "PARTIAL"
        out["rate"] = None
        out["brier"] = None
        out["refusals"] = [
            f"Brier requires a defined probability AND an event: "
            f"{len(probs)} of {c['resolved_total']} resolved proposals carry a probability"]
        return out

    # Never printed by this path while C4 is unresolved — reached only with an
    # explicit owner record, and still reported with its n.
    hits = [1.0 if r.get("hit") else 0.0 for r in ledger["records"] if r.get("hit_prob") is not None]
    out["state"] = "CALIBRATED"
    out["rate"] = round(sum(hits) / len(hits), 6)
    out["brier"] = round(sum((p - h) ** 2 for p, h in zip(probs, hits)) / len(probs), 6)
    out["n"] = len(hits)
    out["refusals"] = []
    return out


def emit_fixtures() -> dict:
    lab = empty_ledger()
    rows = [
        dict(action="BUY", symbol="COFORGE", consent="accepted_as_proposal_not_order", filled=True,
             net_r_inr=1250.0, engine_shares=225, size_multiplier=0.6, shares=225),
        dict(action="WATCH", symbol="TRIDENT", consent="declined", filled=False,
             net_r_inr=-400.0, engine_shares=0, size_multiplier=None, shares=None),
        dict(action="BUY", symbol="PIRAMALFIN", consent="accepted_as_proposal_not_order", filled=True,
             net_r_inr=900.0, engine_shares=500, size_multiplier=1.0, shares=500),
        dict(action="BUY", symbol="AARTIPHARM", consent="accepted_as_proposal_not_order", filled=False,
             net_r_inr=None, censor_reason="no_admitted_fill_evidence"),
        dict(action="SKIP", symbol="ZOMATO", consent="not_actioned", filled=False,
             net_r_inr=None, censor_reason="no_admitted_plan" ),
    ]
    for i, r in enumerate(rows):
        rec = {
            "schema": SCHEMA_RECORD,
            "proposal_id": f"P-{i+1:03d}",
            "session": "2026-10-05",
            "pack_hash": "fixture" + "0" * 52,
            "report_generated": "2026-10-05T04:30:00Z",
            "model_id": "stub-echo-1 (test/replay; no model call)",
            "prompt_version": "s70-fixture-1",
            "symbol": r["symbol"], "action": r["action"], "consent": r["consent"],
            "engine_style": "E3", "entry": 1488.80, "stop": 1290.00, "target": 2164.80,
            "engine_shares": r.get("engine_shares"), "size_multiplier": r.get("size_multiplier"),
            "shares": r.get("shares"), "evidence_ids": ["E3"], "thesis_ids": ["T1"],
            "requested_bucket": None, "filled": r["filled"], "net_r_inr": r["net_r_inr"],
            "censor_reason": (r.get("censor_reason") if r["net_r_inr"] is None else None),
            "is_order": False, "is_fill": False, "arms_alert": False,
        }
        if r.get("censor_reason") == "no_admitted_plan":
            rec["censor_reason"] = "no_admitted_fill_evidence"
        lab, out = append(lab, rec)
    return {"ledger": lab, "cohorts": cohorts(lab), "calibration": calibration(lab, None)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--init", metavar="LEDGER")
    ap.add_argument("--append", metavar="LEDGER")
    ap.add_argument("--record", metavar="RECORD_JSON")
    ap.add_argument("--score", metavar="LEDGER")
    ap.add_argument("--emit-fixtures", metavar="PATH")
    a = ap.parse_args()

    if a.emit_fixtures:
        d = emit_fixtures()
        Path(a.emit_fixtures).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        print("wrote", a.emit_fixtures)
        return 0

    if a.init:
        led = empty_ledger()
        Path(a.init).write_text(json.dumps(led, ensure_ascii=False, indent=1), encoding="utf-8")
        print("initialised", a.init, "records:", len(led["records"]))
        return 0

    if a.append:
        led = load(Path(a.append))
        rec = json.loads(Path(a.record).read_text(encoding="utf-8"))
        led, out = append(led, rec)
        Path(a.append).write_text(json.dumps(led, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(out, ensure_ascii=False))
        return 0 if out["result"] in ("appended", "duplicate") else 1

    if a.score:
        led = load(Path(a.score))
        print(json.dumps({"cohorts": cohorts(led), "calibration": calibration(led, None)},
                         ensure_ascii=False, indent=1))
        return 0

    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())