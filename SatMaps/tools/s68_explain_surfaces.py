#!/usr/bin/env python3
"""S-68 explain surfaces: labeled per-surface explain documents for the multi-surface
inline Explain disclosure (window.SATMapsAssistant, ui/js/explain.js) and the two
S-68 drafting surfaces (the Screener draft tree and the EP catalyst annotation).

This tool is BUILD/TEST TOOLING (never product data). It runs the REAL S-65
evidence contract + validator (tools/s65_explain_validator.py) and the REAL S-66
privacy/spend gate (tools/s66_privacy_spend_gate.py) — imported, never forked —
over the staging artifact's payload and emits one labeled document per surface
task, so every disclosure surface renders exactly what the contract decided:

    explain.stock            (reuses the S-67 service scenarios end-to-end)
    explain.theme            theme drawer evidence (real theme-table values)
    explain.ipo              IPO detail evidence (real cohort row)
    explain.ep               EP event evidence (real event record)
    explain.record           Record day evidence (real track-record aggregates)
    explain.lab              Lab result evidence (frozen counts + gate verdict)
    explain.lab-withheld     a misstated number is withheld; the verdict stays
    explain.ep-annotation    candidate catalyst label + quoted provenance
    explain.ep-annotation-withheld  unknown citation -> no label is used
    explain.screener-draft   proposed chips (1 outside the catalogue) for review
    explain.screener-draft-withheld  a fabricated number -> draft withheld
    off                      the S-66 recorded-default refusal (product default)

Every document is labeled TEST/REPLAY (no provider is admitted, no model call, no
network anywhere in this tool). The module defines no validation logic of its own:
withholding, ticks, counts and refusal reasons all come from s65/s66; the tree
chips are validated by the draft module's own controlled catalogue at render time.

Usage:
  python tools/s68_explain_surfaces.py --artifact views/staging/<build>.html \
      --out tools/s68_surface_docs.json

Stdlib only. Never writes product data.
Attribution-ID: attr-satmaps-s68-explain-drafting-20261005-sub01
"""
import argparse
import copy
import json
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import s65_explain_validator as s65  # noqa: E402  (real validator, reused)
import s66_privacy_spend_gate as s66  # noqa: E402  (real gate, reused)
import s67_explain_service as s67s  # noqa: E402  (S-67 service helpers, reused)

LABEL = ("TEST/REPLAY fixture \u2014 synthetic, not product data; no provider "
         "admitted, no network, no model call")
FIXTURE_GENERATED_AT = "2026-10-05T04:30:00Z"
DOC_SCHEMA = "satmaps.explain-doc.v1"

FORBIDDEN_SCAN = ["s65-", "s66-", "satmaps.", "DEC-", "quota-exceeded",
                  "hash-drift", "number-mismatch", "context-changed",
                  "spend-cap-unset", "no-paid-calls"]


def make_doc(task, symbol, session, mode, ui_state, reason, detail, pack_hash,
             response_context_hash=None, validation=None, gate=None, spend=None,
             annotation=None, draft=None):
    return {
        "schema_version": DOC_SCHEMA,
        "label": LABEL,
        "task": task,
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
        "annotation": annotation,
        "draft": draft,
        "validation": validation,
    }


def expect_from(val):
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


def surface_doc(task, session, facts, claims=None, source_claims=(), missing=(),
                annotation=None, draft=None, extra_expect=None, extra_forbidden=None):
    """Build one labeled surface document through the real S-65 validator."""
    pack = s65.build_pack(task=task, session=session, facts=facts,
                          source_claims=source_claims, missing=missing)
    if claims is None:
        resp = s65.build_stub_response(pack, generated_at=FIXTURE_GENERATED_AT)
    else:
        resp = {
            "schema_version": s65.SCHEMA_VERSION_RESPONSE,
            "task": pack["task"],
            "context_hash": pack["pack_hash"],
            "model_id": s65.STUB_MODEL_ID,
            "prompt_version": s65.STUB_PROMPT_VERSION,
            "generated_at": FIXTURE_GENERATED_AT,
            "claims": claims,
            "missing": [m["id"] for m in pack["missing"]],
        }
    val = s65.validate_response(pack, resp, "stub")
    ui_state = val["status"] if val["status"] in ("ready", "withheld") else "unavailable"
    doc = make_doc(task, None, session, "stub", ui_state, None, None,
                   pack["pack_hash"], None, val, annotation=annotation, draft=draft)
    exp = dict(expect_from(val))
    if extra_expect:
        exp.update(extra_expect)
    if extra_forbidden:
        exp["forbidden_tokens"] = extra_forbidden
    return doc, exp


def build_surfaces(artifact, symbol):
    data = s67s.read_payload(artifact)
    session = data.get("session")
    docs = {}
    expect = {}

    # ---- stock: reuse the S-67 service scenarios end-to-end (ready + off) -----
    s67_file = s67s.build_scenarios(artifact, symbol)
    s67_scen = {s["id"]: s for s in s67_file["scenarios"]}
    docs["explain.stock"] = s67_scen["ready"]["doc"]
    docs["explain.stock"]["task"] = "explain.stock"
    expect["explain.stock"] = s67_scen["ready"]["expect"]

    # ---- theme: a real theme-table row with >= 5 members ----------------------
    themes = [t for t in data.get("themes", []) if (t.get("count") or 0) >= 5]
    themes.sort(key=lambda t: -(t.get("score") or 0))
    if not themes:
        raise ValueError("no theme row with >= 5 members in the payload")
    th = themes[0]
    theme_facts = [
        {"label": "Theme", "value": th["name"], "source": "theme table", "session": session},
        {"label": "Members", "value": int(th["count"]), "unit": "names",
         "source": "theme table", "session": session},
        {"label": "Median relative return (1 session)", "value": th["medianRel1d"],
         "unit": "percentage points", "source": "theme table", "session": session},
        {"label": "Recorded breadth", "value": th["breadth"], "unit": "percent",
         "source": "theme table", "session": session},
        {"label": "Recorded turnover", "value": th["turnoverCr"], "unit": "crore rupees",
         "source": "theme table", "session": session},
        {"label": "All-theme relative volume", "value": th["themeRvol"], "unit": "ratio",
         "source": "theme table", "session": session},
    ]
    theme_missing = [{"name": "intraday observation",
                      "reason": "no admitted intraday source; theme maths stay end-of-day"}]
    doc, exp = surface_doc("explain.theme", session, theme_facts, missing=theme_missing,
                           extra_expect={"theme": th["name"]})
    docs["explain.theme"] = doc
    expect["explain.theme"] = exp

    # ---- ipo: a real cohort row ----------------------------------------------
    cohort = (data.get("ipoRadar") or {}).get("cohort") or []
    ipo_row = None
    for c in cohort:
        hist = (c.get("positionMap") or {}).get("history") or []
        if c.get("symbol") and len(hist) >= 2 and hist[-1].get("c"):
            ipo_row = c
            break
    if ipo_row is None:
        raise ValueError("no usable IPO cohort row in the payload")
    ipo_hist = (ipo_row.get("positionMap") or {}).get("history") or []
    ipo_facts = [
        {"label": "Stock", "value": ipo_row["symbol"], "source": "IPO cohort", "session": session},
        {"label": "Listed", "value": ipo_row.get("listed") or None, "unit": "date",
         "source": "IPO cohort", "session": session,
         "reason": None if ipo_row.get("listed") else "the cohort row carries no listing date"},
        {"label": "Stage (source)", "value": ipo_row.get("stage") or None,
         "source": "IPO cohort", "session": session,
         "reason": None if ipo_row.get("stage") else "the cohort row carries no stage"},
        {"label": "Identity state", "value": ipo_row.get("identityState") or None,
         "source": "IPO identity", "session": session,
         "reason": None if ipo_row.get("identityState") else "no identity state is recorded"},
        {"label": "Saved sessions", "value": len(ipo_hist), "unit": "sessions",
         "source": "IPO position map", "session": session},
        {"label": "Last saved close", "value": ipo_hist[-1]["c"], "unit": "INR",
         "source": "IPO position map", "session": session},
    ]
    ipo_missing = [{"name": "certified listing calendar",
                    "reason": "observed sessions only; calendar completeness not certified"}]
    doc, exp = surface_doc("explain.ipo", session, ipo_facts, missing=ipo_missing,
                           extra_expect={"symbol": ipo_row["symbol"]})
    docs["explain.ipo"] = doc
    expect["explain.ipo"] = exp

    # ---- ep: the candidate event (news candidate; response not measured) ------
    events = (data.get("epBoard") or {}).get("events") or []
    cand = [e for e in events if e.get("state") == "candidate"]
    if not cand:
        raise ValueError("no candidate EP event in the payload")
    ev = cand[0]
    ep_facts = [
        {"label": "Event", "value": ev["eventId"], "source": "EP board", "session": session},
        {"label": "Stock", "value": ev.get("symbol"), "source": "EP board", "session": session},
        {"label": "State", "value": "News candidate \u2014 response not measured yet",
         "source": "EP board", "session": session},
        {"label": "Catalyst date (source)",
         "value": (ev.get("catalyst") or {}).get("filingDay") or None, "unit": "date",
         "source": "EP source record", "session": session,
         "reason": None if (ev.get("catalyst") or {}).get("filingDay") else "the record carries no filing date"},
        {"label": "Timing (source)",
         "value": (ev.get("catalyst") or {}).get("timing") or None,
         "source": "EP source record", "session": session,
         "reason": None if (ev.get("catalyst") or {}).get("timing") else "the record carries no timing label"},
    ]
    ep_missing = [{"name": "admitted reaction session",
                   "reason": "no admitted session on or after the filing day"}]
    doc, exp = surface_doc("explain.ep", session, ep_facts, missing=ep_missing,
                           extra_expect={"eventId": ev["eventId"]})
    docs["explain.ep"] = doc
    expect["explain.ep"] = exp

    # ---- record: real track-record aggregates ---------------------------------
    tr = data.get("trackRecord") or {}
    days = tr.get("days") or []
    overall = ((tr.get("aggregates") or {}).get("overall") or {})
    h1 = (overall.get("horizons") or {}).get("1") or {}
    record_facts = [
        {"label": "Recorded days", "value": len(days), "unit": "days",
         "source": "track record", "session": session},
        {"label": "Latest session", "value": tr.get("session_end") or None, "unit": "date",
         "source": "track record", "session": session,
         "reason": None if tr.get("session_end") else "the record carries no session end"},
        {"label": "Entries (all tiers)", "value": overall.get("entries"), "unit": "entries",
         "source": "track record", "session": session},
        {"label": "First-session measured rows", "value": h1.get("n"), "unit": "rows",
         "source": "track record", "session": session},
        {"label": "First-session positive share", "value": h1.get("pct_pos"), "unit": "percent",
         "source": "track record", "session": session},
    ]
    record_missing = [{"name": "filled session calendar",
                       "reason": "observed sessions only; a suspended session is not filled"}]
    doc, exp = surface_doc("explain.record", session, record_facts, missing=record_missing,
                           extra_expect={"days": len(days)})
    docs["explain.record"] = doc
    expect["explain.record"] = exp

    # ---- lab: frozen self-check counts + the gate verdict ---------------------
    lab = data.get("lab") or {}
    sc = lab.get("selfCheck") or {}
    cells = sc.get("cells") or []
    if not cells:
        raise ValueError("no self-check cell in the payload")
    c0 = cells[0]
    ci = str(c0.get("ci") or "")
    import re as _re
    m = _re.match(r"\[\s*([+\-\d.]+)\s*,\s*([+\-\d.]+)\s*\]", ci)
    if not m:
        raise ValueError("cell %s carries no parseable interval" % c0)
    ci_lo, ci_hi = float(m.group(1)), float(m.group(2))
    lab_facts = [
        {"label": "Result (frozen)", "value": "provisional self-check",
         "source": "Lab ledger", "session": session},
        {"label": "Verdict (set by the gate)", "value": "NOT SAFE",
         "source": "gate", "session": session},
        {"label": "Reported cells", "value": int(sc.get("reportedCellCount") or len(cells)),
         "unit": "cells", "source": "Lab ledger", "session": session},
        {"label": "Cell", "value": "%s \u00B7 %s \u00B7 %s \u00B7 %s" % (
            c0.get("family"), c0.get("regime"), c0.get("style"), c0.get("policy")),
         "source": "Lab ledger", "session": session},
        {"label": "Eligible entries (n)", "value": c0.get("n"), "unit": "entries",
         "source": "Lab ledger", "session": session},
        {"label": "Median response (R)", "value": c0.get("meanR"), "unit": "R",
         "source": "Lab ledger", "session": session},
        {"label": "Interval low (R)", "value": ci_lo, "unit": "R",
         "source": "Lab ledger", "session": session},
        {"label": "Interval high (R)", "value": ci_hi, "unit": "R",
         "source": "Lab ledger", "session": session},
        {"label": "Pooled trades (separate scope)", "value": sc.get("pooledTrades"),
         "unit": "trades", "source": "Lab ledger", "session": session},
        {"label": "Source file", "value": sc.get("source") or None,
         "source": "Lab ledger", "session": session,
         "reason": None if sc.get("source") else "the result names no source file"},
    ]
    lab_missing = [{"name": "era split",
                    "reason": "the self-check is not split into era-specific estimates"}]
    aw = lambda v: ("%d" % v) if float(v).is_integer() else ("%g" % v)
    lab_claims = [
        {"text": "Across %s entries the median response was %sR." % (aw(c0["n"]), aw(c0["meanR"])),
         "cites": ["F5", "F6"],
         "numbers": [{"value": c0["n"], "as_written": aw(c0["n"])},
                     {"value": c0["meanR"], "as_written": aw(c0["meanR"])}]},
        {"text": "The interval runs from %s to %s, so it includes zero." % (aw(ci_lo), aw(ci_hi)),
         "cites": ["F7", "F8"],
         "numbers": [{"value": ci_lo, "as_written": aw(ci_lo)},
                     {"value": ci_hi, "as_written": aw(ci_hi)}]},
        {"text": "The verdict above was set by the gate and is not changed by this summary.",
         "cites": ["F2"], "numbers": []},
    ]
    doc, exp = surface_doc("explain.lab", session, lab_facts, claims=lab_claims,
                           missing=lab_missing)
    assert doc["validation"]["status"] == "ready", doc["validation"]
    assert not doc["validation"]["withheld_message"], doc["validation"]
    docs["explain.lab"] = doc
    expect["explain.lab"] = exp

    # lab withheld variant: a misstated number is withheld; the verdict stays
    lab_claims_w = lab_claims + [
        {"text": "The result passed with a median of %sR." % aw(0.9),
         "cites": ["F6"],
         "numbers": [{"value": 0.9, "as_written": aw(0.9)}]},
    ]
    doc_w, exp_w = surface_doc("explain.lab-withheld", session, lab_facts, claims=lab_claims_w,
                               missing=lab_missing)
    assert doc_w["ui_state"] == "ready", doc_w["validation"]
    assert doc_w["validation"]["withheld_message"] == \
        "1 claim withheld: stated number did not match the data", doc_w["validation"]
    assert all("0.9" not in (c.get("text") or "") for c in doc_w["validation"]["generated_validated"])
    exp_w = dict(exp_w, forbidden_tokens=["passed with", "median of 0.9"])
    docs["explain.lab-withheld"] = doc_w
    expect["explain.lab-withheld"] = exp_w

    # ---- annotation: the candidate label with its quoted provenance -----------
    cat = ev.get("catalyst") or {}
    ann_facts = [
        {"label": "Event", "value": ev["eventId"], "source": "EP board", "session": session},
        {"label": "Stock", "value": ev.get("symbol"), "source": "EP board", "session": session},
        {"label": "State", "value": "News candidate \u2014 response not measured yet",
         "source": "EP board", "session": session},
        {"label": "Quoted source dated", "value": cat.get("filingDay") or None, "unit": "date",
         "source": "EP source record", "session": session,
         "reason": None if cat.get("filingDay") else "the quoted source carries no date"},
    ]
    ann_quote = {
        "source": "Company filing (labeled test/replay fixture)",
        "quote": ("Net profit for the quarter was above the consensus estimate on higher "
                  "volumes."),
        "location": "filing p.1 \u00B6 2 line 3 \u00B7 published %s \u00B7 labeled fixture"
                    % (cat.get("filingDay") or "undated"),
    }
    ann_missing = [{"name": "filing text admission",
                    "reason": "the quoted text is a labeled fixture; no filing text admitted"}]
    ann_claims = [
        {"text": "The quoted source supports the proposed label: Earnings result.",
         "cites": ["S1"], "numbers": []},
        {"text": "The label is a proposal for your review, not a measured fact.",
         "cites": ["S1"], "numbers": []},
    ]
    ann_doc, ann_exp = surface_doc(
        "explain.ep-annotation", session, ann_facts, claims=ann_claims,
        source_claims=[ann_quote], missing=ann_missing,
        annotation={"label": "Earnings result", "direction": "not stated",
                    "source_id": "S1", "source_date": cat.get("filingDay"),
                    "review_required": True},
        extra_expect={"eventId": ev["eventId"], "label": "Earnings result"})
    assert ann_doc["validation"]["status"] == "ready", ann_doc["validation"]
    docs["explain.ep-annotation"] = ann_doc
    expect["explain.ep-annotation"] = ann_exp

    # annotation withheld variant: unknown citation -> no label is used
    ann_claims_w = [{"text": "The quoted source supports the proposed label: Earnings result.",
                     "cites": ["S9"], "numbers": []}]
    ann_doc_w, ann_exp_w = surface_doc(
        "explain.ep-annotation-withheld", session, ann_facts, claims=ann_claims_w,
        source_claims=[ann_quote], missing=ann_missing,
        annotation={"label": "Earnings result", "direction": "not stated",
                    "source_id": "S9", "source_date": cat.get("filingDay"),
                    "review_required": True})
    assert ann_doc_w["validation"]["status"] == "withheld", ann_doc_w["validation"]
    assert ann_doc_w["validation"]["withheld_message"] == \
        "1 claim withheld: cited evidence was not found", ann_doc_w["validation"]
    docs["explain.ep-annotation-withheld"] = ann_doc_w
    expect["explain.ep-annotation-withheld"] = ann_exp_w

    # ---- screener draft: proposed chips for review (one outside the catalogue) --
    draft_facts = [
        {"label": "Proposed conditions", "value": 4, "unit": "conditions",
         "source": "test/replay draft", "session": session},
        {"label": "Catalogue fields", "value": 8, "unit": "fields",
         "source": "controlled catalogue", "session": session},
        {"label": "Catalogue operators", "value": 5, "unit": "operators",
         "source": "controlled catalogue", "session": session},
    ]
    draft_missing = [{"name": "admitted futures scan",
                      "reason": "no dated futures universe or 15-minute candle source is admitted"}]
    draft_doc, draft_exp = surface_doc(
        "explain.screener-draft", session, draft_facts, missing=draft_missing,
        draft={"tree": [
            {"field": "rs63Pctile", "op": ">=", "value": 80},
            {"field": "rvol20", "op": ">=", "value": 1.2},
            {"field": "atrp20", "op": "<=", "value": 4.0},
            {"field": "momentum_quality", "op": ">", "value": 0.7},
        ], "note": "one chip is outside the controlled catalogue on purpose"})
    assert draft_doc["ui_state"] == "ready", draft_doc["validation"]
    docs["explain.screener-draft"] = draft_doc
    expect["explain.screener-draft"] = draft_exp

    draft_claims_w = [
        {"text": "Proposed conditions: 4.", "cites": ["F1"],
         "numbers": [{"value": 4, "as_written": "4"}]},
        s67s.fabricated_claim(None),
    ]
    draft_doc_w, draft_exp_w = surface_doc(
        "explain.screener-draft-withheld", session, draft_facts, claims=draft_claims_w,
        missing=draft_missing,
        draft={"tree": [{"field": "rs63Pctile", "op": ">=", "value": 80}]})
    assert draft_doc_w["ui_state"] == "ready" and draft_doc_w["validation"]["counts"]["withheld"] == 1, draft_doc_w["validation"]
    draft_exp_w = dict(draft_exp_w, forbidden_tokens=["700.00", "The stop was"])
    docs["explain.screener-draft-withheld"] = draft_doc_w
    expect["explain.screener-draft-withheld"] = draft_exp_w

    # ---- off: the S-66 recorded-default refusal (product default) -------------
    off_decision = s66.request_call(s66.default_record(), "explain")
    assert off_decision["reason"] == "off", off_decision
    val_off = s65.validate_response(None, None, mode="off")
    docs["off"] = make_doc("explain.stock", symbol, session, "off", "unavailable", "off",
                           off_decision["detail"], None, None, val_off, off_decision)
    expect["off"] = {"state": "unavailable", "reason": "off", "detail": off_decision["detail"]}

    out = {
        "schema_version": "satmaps.s68-surface-docs.v1",
        "label": LABEL,
        "generated_by": ("tools/s68_explain_surfaces.py (runs the real S-65 validator "
                         "+ S-66 gate; S-67 service helpers reused)"),
        "artifact": str(Path(artifact).name),
        "session": session,
        "symbol": symbol,
        "theme": th["name"],
        "ipo_symbol": ipo_row["symbol"],
        "ep_event_id": ev["eventId"],
        "default_off": {"reason": off_decision["reason"], "detail": off_decision["detail"]},
        "forbidden_scan": FORBIDDEN_SCAN,
        "docs": docs,
        "expect": expect,
    }
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description="S-68 explain surfaces (test/replay tooling)")
    parser.add_argument("--artifact", required=True)
    parser.add_argument("--symbol", default="AARTIPHARM")
    parser.add_argument("--out", default=str(ROOT / "tools" / "s68_surface_docs.json"))
    args = parser.parse_args(argv)
    doc_file = build_surfaces(args.artifact, args.symbol)
    out = Path(args.out)
    out.write_text(json.dumps(doc_file, indent=1), encoding="utf-8")
    print("wrote %s (%d docs)" % (out, len(doc_file["docs"])))
    for key in sorted(doc_file["docs"]):
        d = doc_file["docs"][key]
        print("  %-34s state=%-12s reason=%s" % (key, d["ui_state"], d["reason"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
