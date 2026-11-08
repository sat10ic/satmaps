#!/usr/bin/env python3
"""S-68 surface-fixture checks: the labeled per-surface explain documents
(tools/s68_surface_docs.json, built by tools/s68_explain_surfaces.py through the
REAL S-65 validator + S-66 gate) and their contract properties.

Asserts:
  * every disclosure surface + drafting variant has a labeled document, and every
    ready/withheld document is reproducible (a rebuild from the same artifact is
    identical — determinism);
  * the stock document is byte-equal to the S-67 service's own ready scenario
    (reuse, not a fork);
  * no claim that fails the S-65 validator ever carries text into a document
    (withheld text never leaves the validator); the fabricated tokens are absent;
  * the Lab document keeps the frozen verdict and its withheld variant cannot
    promote it; the misstated number appears nowhere;
  * the annotation documents carry quoted provenance (source, quote, location,
    dated) and the review contract; the withheld annotation cites an unknown source
    and its label is never marked usable;
  * the screener-draft tree chips are catalogue-shaped data (field/op/value), with
    one chip outside the controlled catalogue on purpose;
  * the controlled catalogue in ui/js/screener_draft.js names real payload fields
    that exist with numeric values in the built artifact;
  * the OFF document equals the S-66 recorded default;
  * no banned-word claim survives validation in any document.

Usage: python tools/test_s68_explain_surfaces.py
Stdlib only (reads the repo; writes nothing).
Attribution-ID: attr-satmaps-s68-explain-drafting-20261005-sub01
"""
import json
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import s65_explain_validator as s65  # noqa: E402
import s66_privacy_spend_gate as s66  # noqa: E402
import s67_explain_service as s67s  # noqa: E402
import s68_explain_surfaces as s68  # noqa: E402

passed = 0
failed = 0
fails = []


def check(name, ok, detail=None):
    global passed, failed
    if ok:
        passed += 1
        print("PASS " + name)
    else:
        failed += 1
        fails.append(name + ("" if detail is None else " :: %s" % (detail,)))
        print("FAIL " + name + ("" if detail is None else " :: %s" % (detail,)))


def main():
    fixture = json.loads((TOOLS / "s68_surface_docs.json").read_text(encoding="utf-8"))
    docs = fixture["docs"]
    expect = fixture["expect"]

    # ---- inventory -----------------------------------------------------------
    need = ["explain.stock", "explain.theme", "explain.ipo", "explain.ep",
            "explain.record", "explain.lab", "explain.lab-withheld",
            "explain.ep-annotation", "explain.ep-annotation-withheld",
            "explain.screener-draft", "explain.screener-draft-withheld", "off"]
    check("all 12 labeled documents exist (6 surfaces + variants + off)",
          all(k in docs for k in need) and len(docs) == len(need), sorted(docs.keys()))
    check("every document is visibly labeled TEST/REPLAY",
          all("TEST/REPLAY" in (d.get("label") or "") for d in docs.values()))
    check("every document declares the explain-doc schema",
          all(d.get("schema_version") == "satmaps.explain-doc.v1" for d in docs.values()))
    check("the fixture file names its generator and artifact",
          "s68_explain_surfaces" in fixture["generated_by"] and fixture["artifact"].endswith(".html"))

    # ---- ready/withheld documents carry the validator's own layers -----------
    for key in ["explain.stock", "explain.theme", "explain.ipo", "explain.ep",
                "explain.record", "explain.lab", "explain.ep-annotation",
                "explain.screener-draft"]:
        d = docs[key]
        v = d.get("validation") or {}
        check("%s: status ready with recorded facts, source layer and missing layer" % key,
              v.get("status") == "ready" and d["ui_state"] == "ready"
              and len(v.get("recorded_facts") or []) >= 3
              and "source_says" in v and "missing_evidence" in v)
        check("%s: every rendered claim text comes from the validator's validated list" % key,
              all(c.get("status") == "validated" for c in (v.get("generated_validated") or []))
              and [c.get("text") for c in v.get("generated_validated")] == expect[key]["validated_texts"])
        banned = []
        for c in (v.get("generated_validated") or []):
            banned += s65.scan_banned(c.get("text") or "")
        check("%s: no validated claim trips the explain-only content scan" % key, not banned, banned)

    # ---- withheld text never leaves the validator ----------------------------
    labw = docs["explain.lab-withheld"]["validation"]
    check("lab-withheld: the misstated claim is withheld with the design message",
          labw["status"] == "ready"
          and labw["withheld_message"] == "1 claim withheld: stated number did not match the data"
          and labw["counts"] == {"claims": 4, "validated": 3, "withheld": 1}, labw["counts"])
    blob = json.dumps(docs["explain.lab-withheld"])
    check("lab-withheld: the withheld TEXT never leaves the validator (hash only; audit reason codes are metadata)",
          "passed with a median" not in blob
          and all("text" not in w for w in labw["generated_withheld"])
          and all(w.get("text_sha256") for w in labw["generated_withheld"]))
    check("lab-withheld: the frozen verdict fact survives (NOT SAFE stays)",
          any(f.get("label") == "Verdict (set by the gate)" and f.get("value") == "NOT SAFE"
              for f in labw["recorded_facts"]))

    draftw = docs["explain.screener-draft-withheld"]["validation"]
    blobw = json.dumps(docs["explain.screener-draft-withheld"])
    check("screener-draft-withheld: the fabricated claim text is withheld (hash only, never present)",
          draftw["counts"]["withheld"] == 1 and "The stop was" not in blobw
          and all("text" not in w for w in draftw["generated_withheld"])
          and all(w.get("text_sha256") for w in draftw["generated_withheld"]))

    # ---- annotation contract -------------------------------------------------
    ann = docs["explain.ep-annotation"]
    av = ann["validation"]
    quote = av["source_says"][0]
    check("annotation: quoted provenance present (source, quote, dated location)",
          quote.get("source") and len(quote.get("quote") or "") > 20
          and re.search(r"\d{4}-\d{2}-\d{2}", quote.get("location") or "") is not None)
    check("annotation: the proposal names its label, direction, source and review requirement",
          ann["annotation"]["label"] == "Earnings result"
          and ann["annotation"]["direction"] == "not stated"
          and ann["annotation"]["source_id"] == quote["id"]
          and ann["annotation"]["review_required"] is True
          and re.match(r"\d{4}-\d{2}-\d{2}", ann["annotation"].get("source_date") or "") is not None)
    check("annotation: the supporting claim cites the supplied quote (validator tick path)",
          av["status"] == "ready"
          and all(quote["id"] in c["cites"] for c in av["generated_validated"]))
    annw = docs["explain.ep-annotation-withheld"]["validation"]
    check("annotation-withheld: the unknown citation is withheld (no label is usable)",
          annw["status"] == "withheld"
          and annw["withheld_message"] == "1 claim withheld: cited evidence was not found"
          and not annw["generated_validated"])

    # ---- screener draft tree is catalogue-shaped data ------------------------
    tree = docs["explain.screener-draft"]["draft"]["tree"]
    ops = {"<=", ">=", "<", ">", "between"}
    check("screener-draft: the proposed tree is a list of field/op/value data chips",
          isinstance(tree, list) and len(tree) == 4
          and all(isinstance(c.get("field"), str) and c.get("op") in ops and isinstance(c.get("value"), (int, float))
                  for c in tree))
    bad = [c for c in tree if c["field"] == "momentum_quality"]
    check("screener-draft: one chip is outside the controlled catalogue on purpose (refusal demo)",
          len(bad) == 1)

    # ---- OFF document equals the gate's recorded default ---------------------
    off = s66.request_call(s66.default_record(), "explain")
    check("off: the document equals the S-66 recorded default refusal",
          docs["off"]["reason"] == off["reason"] == "off"
          and docs["off"]["detail"] == off["detail"]
          and docs["off"]["ui_state"] == "unavailable")

    # ---- determinism: rebuild from the same artifact is identical ------------
    artifact = ROOT / fixture["artifact"]
    if not artifact.exists():
        artifact = ROOT / "views" / "staging" / fixture["artifact"]
    if artifact.exists():
        rebuilt = s68.build_surfaces(str(artifact), fixture["symbol"])
        check("determinism: a rebuild from the same artifact produces identical documents",
              json.dumps(rebuilt["docs"], sort_keys=True) == json.dumps(docs, sort_keys=True))

        # ---- the catalogue names real payload fields -------------------------
        data = s67s.read_payload(str(artifact))
        cols = data["rows"]["cols"]
        rows = data["rows"]["data"]
        src = (ROOT / "ui/js/screener_draft.js").read_text(encoding="utf-8")
        fields_block = re.search(r"var FIELDS = \[(.*?)\];", src, re.S)
        fields = re.findall(r'key:\s*"([^"]+)"', fields_block.group(1)) if fields_block else []
        coverage = {}
        for f in fields:
            if f not in cols:
                coverage[f] = 0.0
                continue
            idx = cols.index(f)
            n = sum(1 for r in rows if isinstance(r[idx], (int, float)) and not isinstance(r[idx], bool))
            coverage[f] = n / max(1, len(rows))
        check("catalogue: every controlled-catalogue field exists in the built payload with numeric values (>= 50%% coverage)",
              len(fields) >= 6 and all(v >= 0.5 for v in coverage.values()),
              {k: round(v, 3) for k, v in coverage.items()})

        # ---- the stock document reuses the S-67 service end-to-end -----------
        s67_file = s67s.build_scenarios(str(artifact), fixture["symbol"])
        s67_ready = [s for s in s67_file["scenarios"] if s["id"] == "ready"][0]["doc"]
        a = dict(docs["explain.stock"])
        b = dict(s67_ready)
        check("reuse: the stock surface document is the S-67 service's own ready scenario",
              json.dumps(a["validation"], sort_keys=True) == json.dumps(b["validation"], sort_keys=True)
              and a["pack_hash"] == b["pack_hash"] and a["session"] == b["session"])
    else:
        check("artifact present for determinism + payload checks", False, str(artifact))

    print("")
    print("RECEIPT: %d passed, %d failed" % (passed, failed))
    for f in fails:
        print("  FAILED: " + f)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
