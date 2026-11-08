#!/usr/bin/env python3
"""S-67 explain service: labeled explain documents for the inline Explain UI.

This tool is BUILD/TEST TOOLING (never product data). It runs the REAL S-65
evidence contract + validator (tools/s65_explain_validator.py) and the REAL S-66
privacy/spend gate (tools/s66_privacy_spend_gate.py) over a staging artifact's
payload row and emits one "explain document" (schema satmaps.explain-doc.v1) per
UI state, so the inline Explain disclosure (ui/js/explain.js, window.SATMapsAssistant)
renders exactly what the contract decided:

    ready            - stub response validated end-to-end (all four layers)
    ready-quote      - same + one labeled sample source claim (S1 quote path)
    ready-withheld   - 1 validated claim + 1 FABRICATED number -> the fabricated
                       claim is withheld by the validator and never leaves it
    withheld         - only the fabricated claim -> status withheld, no text
    out-of-date      - response context_hash != pack hash -> old text never reused
    off              - S-66 recorded-default refusal (the product default)
    quota            - shared governor rate budget reached -> refused
    timeout          - a completed call over the timeout budget -> output discarded
    offline          - remote class refused while the governor is offline
    over-budget      - spend at/above the cap -> paused (spend vs cap shown)
    spend-cap-unset  - unknown cap refuses paid calls
    cancelled        - governor cancelled -> hard stop
    hash-drift       - tampered pack refused before anything else

Every document is labeled TEST/REPLAY (no provider is admitted, no model call,
no network anywhere in this tool). The module defines no validation logic of its
own: withholding, ticks, counts and refusal reasons all come from s65/s66.

Usage:
  python tools/s67_explain_service.py --artifact views/staging/<build>.html \
      --symbol AARTIPHARM --out tools/s67_explain_docs.json

Stdlib only. Never writes product data.
Attribution-ID: attr-satmaps-s67-inline-explain-20261005-sub01
"""
import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import s65_explain_validator as s65  # noqa: E402  (real validator, reused)
import s66_privacy_spend_gate as s66  # noqa: E402  (real gate, reused)

LABEL = ("TEST/REPLAY fixture \u2014 synthetic, not product data; no provider "
         "admitted, no network, no model call")
FIXTURE_GENERATED_AT = "2026-10-05T04:30:00Z"
DOC_SCHEMA = "satmaps.explain-doc.v1"


# ---------------------------------------------------------------------------
# payload reader (same contract as the S-63/S-64 reviews: one-line DATA literal)
# ---------------------------------------------------------------------------

def read_payload(artifact_path):
    text = Path(artifact_path).read_text(encoding="utf-8")
    marker = text.find("const DATA = window.DATA = ")
    start = text.find("{", marker if marker >= 0 else text.find("window.DATA = "))
    depth = 0
    instr = False
    esc = False
    end = -1
    for i in range(start, len(text)):
        ch = text[i]
        if instr:
            if esc:
                esc = False
            elif ch == chr(92):
                esc = True
            elif ch == '"':
                instr = False
        elif ch == '"':
            instr = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    if end < 0:
        raise ValueError("payload literal not found in %s" % artifact_path)
    return json.loads(text[start:end])


def row_for(data, symbol):
    cols = data["rows"]["cols"]
    for rec in data["rows"]["data"]:
        if rec[cols.index("s")] == symbol:
            return dict(zip(cols, rec))
    raise ValueError("symbol %s not found in payload" % symbol)


# ---------------------------------------------------------------------------
# evidence pack (built through the REAL S-65 build_pack)
# ---------------------------------------------------------------------------

def build_facts(row, session):
    return [
        {"label": "Symbol", "value": row["s"], "unit": None, "source": "engine",
         "session": session},
        {"label": "Session", "value": session, "unit": "date", "source": "bhavcopy",
         "session": session},
        {"label": "Recorded close", "value": row["px"], "unit": "INR",
         "source": "bhavcopy", "session": session},
        {"label": "Plan entry (E3 limit)", "value": row["planPivot"], "unit": "INR",
         "source": "plan", "session": session},
        {"label": "Plan stop", "value": row["planStop"], "unit": "INR",
         "source": "plan", "session": session},
        {"label": "Plan target", "value": row["planTarget"], "unit": "INR",
         "source": "plan", "session": session},
        {"label": "ATR20 (% of close)", "value": row["atrp20"], "unit": "percent of close",
         "source": "engine", "session": session},
        {"label": "ADR20 (% of close)", "value": row["adr20"], "unit": "percent of close",
         "source": "engine", "session": session},
    ]


MISSING = [
    {"name": "primary filing text",
     "reason": "the filing is referenced but its text was not supplied"},
    {"name": "intraday candles",
     "reason": "no admitted intraday source; only daily bars are recorded"},
]

SAMPLE_SOURCE = [{
    "source": "Sample filing (test/replay)",
    "quote": ("The Board approved a bonus issue; the record date will be announced "
              "separately."),
    "location": "sample filing p.2 \u00b7 test/replay fixture",
}]


def build_pack(row, session, with_source=False):
    return s65.build_pack(
        task="explain.stock",
        session=session,
        facts=build_facts(row, session),
        source_claims=(SAMPLE_SOURCE if with_source else []),
        missing=MISSING,
    )


# ---------------------------------------------------------------------------
# stub responses (labeled test/replay; the VALIDATOR decides what survives)
# ---------------------------------------------------------------------------

def _aw2(v):
    return "%.2f" % float(v)


def build_ready_response(pack, row, include_source, generated_at=FIXTURE_GENERATED_AT):
    """Deterministic test/replay response restating supplied facts exactly.

    Values are the pack's own fact values; as_written tokens are the exact
    decimal tokens the text states. The fabricated claim (scenario variants)
    is added by the caller."""
    px = row["px"]
    entry = row["planPivot"]
    stop = row["planStop"]
    target = row["planTarget"]
    atrp = row["atrp20"]
    claims = [
        {
            "text": ("The recorded close was %s, above the frozen plan entry of %s."
                     % (_aw2(px), _aw2(entry))),
            "cites": ["F3", "F4"],
            "numbers": [{"value": px, "as_written": _aw2(px)},
                        {"value": entry, "as_written": _aw2(entry)}],
        },
        {
            "text": ("The frozen stop was %s and the frozen target was %s."
                     % (_aw2(stop), _aw2(target))),
            "cites": ["F5", "F6"],
            "numbers": [{"value": stop, "as_written": _aw2(stop)},
                        {"value": target, "as_written": _aw2(target)}],
        },
        {
            "text": "Volatility (ATR20) was %s percent of close." % _aw2(atrp),
            "cites": ["F7"],
            "numbers": [{"value": atrp, "as_written": _aw2(atrp)}],
        },
    ]
    if include_source:
        claims.append({
            "text": "A filing excerpt is present in the evidence pack.",
            "cites": ["S1"],
            "numbers": [],
        })
    return {
        "schema_version": s65.SCHEMA_VERSION_RESPONSE,
        "task": pack["task"],
        "context_hash": pack["pack_hash"],
        "model_id": s65.STUB_MODEL_ID,
        "prompt_version": s65.STUB_PROMPT_VERSION,
        "generated_at": generated_at,
        "claims": claims,
        "missing": [m["id"] for m in pack["missing"]],
    }


def fabricated_claim(row):
    """A number that equals NO supplied fact; the validator must withhold it."""
    return {
        "text": "The stop was 700.00.",
        "cites": [],
        "numbers": [{"value": 700.0, "as_written": "700.00"}],
    }


def unknown_citation_claim():
    return {"text": "The catalyst is recorded.", "cites": ["F99"], "numbers": []}


# ---------------------------------------------------------------------------
# S-66 gate fixture records (recorded defaults + explicit fixture authorizations;
# no provider is admitted anywhere - these exercise the refusal ladder only)
# ---------------------------------------------------------------------------

def stub_record():
    rec = copy.deepcopy(s66.default_record())
    rec["mode"] = "stub"
    return rec


def authorized_remote_record(spend_cap):
    rec = copy.deepcopy(s66.default_record())
    rec["mode"] = "remote"
    rec["paid_calls_authorized"] = True
    rec["model_id"] = "fixture-model-unadmitted (test/replay record only)"
    rec["prompt_version"] = "s67-fixture-prompt-1"
    rec["budgets"]["spend_cap"] = spend_cap
    rec["budgets"]["max_tokens_per_call"] = 20000
    rec["budgets"]["max_calls_per_minute"] = 10
    return rec


# ---------------------------------------------------------------------------
# document assembly
# ---------------------------------------------------------------------------

def make_doc(symbol, session, mode, ui_state, reason, detail, pack_hash,
             response_context_hash=None, validation=None, gate=None, spend=None,
             call_result=None):
    doc = {
        "schema_version": DOC_SCHEMA,
        "label": LABEL,
        "task": "explain.stock",
        "symbol": symbol,
        "session": session,
        "mode": mode,
        "ui_state": ui_state,
        "reason": reason,
        "detail": detail,
        "pack_hash": pack_hash,
        "response_context_hash": response_context_hash,
        "model": (validation or {}).get("model") if validation else None,
        "spend": spend,
        "gate": gate,
        "call_result": call_result,
        "validation": validation,
    }
    return doc


def _expect_from_validation(val):
    return {
        "state": val.get("status"),
        "withheld_message": val.get("withheld_message"),
        "counts": val.get("counts"),
        "validated_texts": [c.get("text") for c in val.get("generated_validated", [])],
        "validated_ticks": [t.get("as_written") for c in val.get("generated_validated", [])
                            for t in c.get("ticks", [])],
        "model_id": (val.get("model") or {}).get("model_id"),
        "pack_hash": val.get("pack_hash"),
    }


def build_scenarios(artifact, symbol):
    data = read_payload(artifact)
    session = data.get("session")
    row = row_for(data, symbol)
    for key in ("px", "planPivot", "planStop", "planTarget", "atrp20", "adr20"):
        if row.get(key) is None:
            raise ValueError("row %s has no %s; pick a plan row" % (symbol, key))

    scenarios = []

    # ---- ready (real facts, no source claims) --------------------------------
    pack = build_pack(row, session, with_source=False)
    resp = build_ready_response(pack, row, include_source=False)
    val = s65.validate_response(pack, resp, "stub")
    assert val["status"] == "ready", val
    scenarios.append({
        "id": "ready",
        "label": LABEL,
        "doc": make_doc(symbol, session, "stub", "ready", None, None,
                        pack["pack_hash"], None, val),
        "expect": _expect_from_validation(val),
    })

    # ---- ready-quote (same + labeled sample source claim) --------------------
    pack_q = build_pack(row, session, with_source=True)
    resp_q = build_ready_response(pack_q, row, include_source=True)
    val_q = s65.validate_response(pack_q, resp_q, "stub")
    assert val_q["status"] == "ready", val_q
    scenarios.append({
        "id": "ready-quote",
        "label": LABEL,
        "doc": make_doc(symbol, session, "stub", "ready", None, None,
                        pack_q["pack_hash"], None, val_q),
        "expect": _expect_from_validation(val_q),
    })

    # ---- ready-with-withheld (fabricated number withheld end-to-end) ---------
    resp_w = build_ready_response(pack, row, include_source=False)
    resp_w["claims"].append(fabricated_claim(row))
    val_w = s65.validate_response(pack, resp_w, "stub")
    assert val_w["status"] == "ready", val_w
    assert val_w["counts"] == {"claims": 4, "validated": 3, "withheld": 1}, val_w["counts"]
    assert val_w["withheld_message"] == "1 claim withheld: stated number did not match the data", val_w["withheld_message"]
    assert all("700.00" not in (c.get("text") or "") for c in val_w["generated_validated"])
    scenarios.append({
        "id": "ready-withheld",
        "label": LABEL,
        "doc": make_doc(symbol, session, "stub", "ready", None, None,
                        pack["pack_hash"], None, val_w),
        "expect": dict(_expect_from_validation(val_w),
                       forbidden_tokens=["700.00", "The stop was"]),
    })

    # ---- withheld (only the fabricated claim; no generated text survives) ----
    resp_only = build_ready_response(pack, row, include_source=False)
    resp_only["claims"] = [fabricated_claim(row)]
    val_only = s65.validate_response(pack, resp_only, "stub")
    assert val_only["status"] == "withheld", val_only
    assert val_only["counts"] == {"claims": 1, "validated": 0, "withheld": 1}, val_only["counts"]
    scenarios.append({
        "id": "withheld",
        "label": LABEL,
        "doc": make_doc(symbol, session, "stub", "withheld", None, None,
                        pack["pack_hash"], None, val_only),
        "expect": dict(_expect_from_validation(val_only),
                       forbidden_tokens=["700.00", "The stop was"]),
    })

    # ---- out-of-date (context hash changed; old text never reused) -----------
    stale = copy.deepcopy(resp)
    stale["context_hash"] = hashlib.sha256(b"a different context").hexdigest()
    val_old = s65.validate_response(pack, stale, "stub")
    assert val_old["status"] == "out_of_date", val_old
    scenarios.append({
        "id": "out-of-date",
        "label": LABEL,
        "doc": make_doc(symbol, session, "stub", "out_of_date", "context-changed", None,
                        pack["pack_hash"], stale["context_hash"], val_old),
        "expect": dict(_expect_from_validation(val_old),
                       forbidden_tokens=[c["text"] for c in resp["claims"]]),
    })

    # ---- hash-drift (tampered pack refused before anything else) -------------
    tampered = copy.deepcopy(pack)
    tampered["facts"][2]["value"] = 999.0
    val_drift = s65.validate_response(tampered, resp, "stub")
    assert val_drift["status"] == "refused" and val_drift["reason"] == "hash-drift", val_drift
    scenarios.append({
        "id": "hash-drift",
        "label": LABEL,
        "doc": make_doc(symbol, session, "stub", "unavailable", "hash-drift", None,
                        pack["pack_hash"], None, val_drift),
        "expect": dict(_expect_from_validation(val_drift), state="unavailable"),
    })

    # ---- off (the S-66 recorded default; the product path) -------------------
    off_decision = s66.request_call(s66.default_record(), "explain")
    assert off_decision["reason"] == "off", off_decision
    val_off = s65.validate_response(None, None, mode="off")
    scenarios.append({
        "id": "off",
        "label": LABEL,
        "doc": make_doc(symbol, session, "off", "unavailable", "off",
                        off_decision["detail"], None, None, val_off, off_decision),
        "expect": {"state": "unavailable", "reason": "off",
                   "detail": off_decision["detail"]},
    })

    # ---- quota (shared rate budget reached; stub class still rate-limited) ---
    rec_stub = stub_record()
    gov = s66.BudgetGovernor(budgets={"max_calls_per_minute": 2})
    for _ in range(2):
        d = s66.request_call(rec_stub, "explain", gov)
        assert d["admitted"], d
    quota = s66.request_call(rec_stub, "explain", gov)
    assert quota["reason"] == "quota-exceeded", quota
    scenarios.append({
        "id": "quota",
        "label": LABEL,
        "doc": make_doc(symbol, session, "stub", "unavailable", "quota-exceeded",
                        quota["detail"], None, None, None, quota),
        "expect": {"state": "unavailable", "reason": "quota-exceeded",
                   "detail": quota["detail"]},
    })

    # ---- timeout (a completed call over the timeout budget; output discarded)
    rec_to = stub_record()
    gov_to = s66.BudgetGovernor()
    to_call = s66.request_call(rec_to, "explain", gov_to)
    assert to_call["admitted"], to_call
    done = s66.complete_call(gov_to, to_call, output={"claims": "discarded"},
                             elapsed_seconds=20, tokens=1240)
    assert done["status"] == "timeout" and done["output"] is None, done
    scenarios.append({
        "id": "timeout",
        "label": LABEL,
        "doc": make_doc(symbol, session, "stub", "unavailable", "timeout",
                        done["detail"], None, None, None, to_call,
                        call_result={"status": done["status"], "detail": done["detail"],
                                     "output_discarded": True,
                                     "tokens_recorded": done["tokens_recorded"]}),
        "expect": {"state": "unavailable", "reason": "timeout",
                   "detail": done["detail"]},
    })

    # ---- offline (remote class refused while the governor is offline) --------
    rec_off = authorized_remote_record(spend_cap=1.0)
    assert s66.record_schema_error(rec_off) is None, s66.record_schema_error(rec_off)
    gov_off = s66.BudgetGovernor()
    gov_off.set_offline(True)
    offline = s66.request_call(rec_off, "explain", gov_off)
    assert offline["reason"] == "offline", offline
    scenarios.append({
        "id": "offline",
        "label": LABEL,
        "doc": make_doc(symbol, session, "remote", "unavailable", "offline",
                        offline["detail"], None, None, None, offline),
        "expect": {"state": "unavailable", "reason": "offline",
                   "detail": offline["detail"]},
    })

    # ---- over-budget (spend at/above the cap -> paused; spend vs cap shown) --
    rec_ob = authorized_remote_record(spend_cap=1.0)
    gov_ob = s66.BudgetGovernor(budgets={"spend_cap": 1.0, "max_tokens_per_call": 20000,
                                         "max_calls_per_minute": 10})
    gov_ob.spent = 1.0
    gov_ob.tokens_used = 18420
    over = s66.request_call(rec_ob, "explain", gov_ob)
    assert over["reason"] == "over-budget", over
    scenarios.append({
        "id": "over-budget",
        "label": LABEL,
        "doc": make_doc(symbol, session, "remote", "over_budget", "over-budget",
                        over["detail"], None, None, None, over,
                        spend={"spent": gov_ob.spent, "cap": gov_ob.budgets["spend_cap"],
                               "tokens_used": gov_ob.tokens_used}),
        "expect": {"state": "over_budget", "reason": "over-budget",
                   "spend": {"spent": 1.0, "cap": 1.0, "tokens_used": 18420}},
    })

    # ---- projected over-budget (would exceed the cap up front) ---------------
    gov_pj = s66.BudgetGovernor(budgets={"spend_cap": 1.0, "max_tokens_per_call": 20000,
                                         "max_calls_per_minute": 10})
    gov_pj.spent = 0.9
    proj = s66.request_call(rec_ob, "explain", gov_pj, projected_spend=0.2)
    assert proj["reason"] == "over-budget", proj
    scenarios.append({
        "id": "over-budget-projected",
        "label": LABEL,
        "doc": make_doc(symbol, session, "remote", "over_budget", "over-budget",
                        proj["detail"], None, None, None, proj,
                        spend={"spent": gov_pj.spent, "cap": gov_pj.budgets["spend_cap"],
                               "tokens_used": gov_pj.tokens_used}),
        "expect": {"state": "over_budget", "reason": "over-budget"},
    })

    # ---- spend-cap-unset (unknown cap refuses paid calls) --------------------
    rec_nc = authorized_remote_record(spend_cap=None)
    assert s66.record_schema_error(rec_nc) is None, s66.record_schema_error(rec_nc)
    nocap = s66.request_call(rec_nc, "explain", s66.BudgetGovernor())
    assert nocap["reason"] == "spend-cap-unset", nocap
    scenarios.append({
        "id": "spend-cap-unset",
        "label": LABEL,
        "doc": make_doc(symbol, session, "remote", "unavailable", "spend-cap-unset",
                        nocap["detail"], None, None, None, nocap),
        "expect": {"state": "unavailable", "reason": "spend-cap-unset",
                   "detail": nocap["detail"]},
    })

    # ---- cancelled (hard stop; every class) ----------------------------------
    gov_cx = s66.BudgetGovernor()
    gov_cx.cancel()
    canc = s66.request_call(stub_record(), "explain", gov_cx)
    assert canc["reason"] == "cancelled", canc
    scenarios.append({
        "id": "cancelled",
        "label": LABEL,
        "doc": make_doc(symbol, session, "stub", "unavailable", "cancelled",
                        canc["detail"], None, None, None, canc),
        "expect": {"state": "unavailable", "reason": "cancelled",
                   "detail": canc["detail"]},
    })

    # ---- unknown-citation variant (validator-level; not a UI fixture) --------
    resp_uc = build_ready_response(pack, row, include_source=False)
    resp_uc["claims"] = [unknown_citation_claim()]
    val_uc = s65.validate_response(pack, resp_uc, "stub")
    assert val_uc["status"] == "withheld", val_uc
    assert val_uc["withheld_message"] == "1 claim withheld: cited evidence was not found", val_uc["withheld_message"]

    doc_file = {
        "schema_version": "satmaps.s67-explain-docs.v1",
        "label": LABEL,
        "generated_by": "tools/s67_explain_service.py (runs the real S-65 validator + S-66 gate)",
        "artifact": str(Path(artifact).name),
        "symbol": symbol,
        "session": session,
        "default_off": {"reason": off_decision["reason"], "detail": off_decision["detail"]},
        "generating": {
            "progress": "Step 2 of 4 \u00b7 est. cost 0.01 \u00b7 1,240 tokens in (test/replay fixture)",
        },
        "forbidden_scan": ["s65-", "s66-", "satmaps.", "DEC-", "quota-exceeded",
                           "hash-drift", "number-mismatch", "context-changed",
                           "spend-cap-unset", "no-paid-calls"],
        "scenarios": scenarios,
    }
    return doc_file


def main(argv=None):
    parser = argparse.ArgumentParser(description="S-67 explain service (test/replay tooling)")
    parser.add_argument("--artifact", required=True)
    parser.add_argument("--symbol", default="AARTIPHARM")
    parser.add_argument("--out", default=str(ROOT / "tools" / "s67_explain_docs.json"))
    args = parser.parse_args(argv)
    doc_file = build_scenarios(args.artifact, args.symbol)
    out = Path(args.out)
    out.write_text(json.dumps(doc_file, indent=1), encoding="utf-8")
    print("wrote %s (%d scenarios)" % (out, len(doc_file["scenarios"])))
    for sc in doc_file["scenarios"]:
        print("  %-22s state=%s reason=%s" % (sc["id"], sc["doc"]["ui_state"], sc["doc"]["reason"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
