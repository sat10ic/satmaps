#!/usr/bin/env python3
"""S-67 explain service + contract-integration tests (stdlib only).

Proves the S-67 pipeline end-to-end WITHOUT any UI:
  * the service runs the REAL S-65 validator + S-66 gate (no fork, no copy);
  * a FABRICATED number is withheld by the S-65 validator end-to-end and never
    appears in any validated text or in the document the UI consumes;
  * every scenario document is deterministic and consistent with an independent
    re-validation; refusals carry the gate's own reason + detail;
  * the JS module's plain-word reason map covers every reason a document can carry;
  * no network / subprocess / dynamic code anywhere in the S-67 sources;
  * the delivered fixtures file regenerates identically.

Usage: python tools/test_s67_explain_service.py [artifact.html]
Default artifact: the S-67 staging build, else the S-64 staging sub02.
Attribution-ID: attr-satmaps-s67-inline-explain-20261005-sub01
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import s65_explain_validator as s65  # noqa: E402
import s66_privacy_spend_gate as s66  # noqa: E402
import s67_explain_service as svc  # noqa: E402

PASSED = 0
FAILED = 0
FAILS = []


def check(name, ok, detail=""):
    global PASSED, FAILED
    if ok:
        PASSED += 1
        print("PASS " + name)
    else:
        FAILED += 1
        FAILS.append(name + (" :: " + str(detail) if detail else ""))
        print("FAIL " + name + (" :: " + str(detail) if detail else ""))


def main():
    artifact = None
    if len(sys.argv) > 1:
        artifact = Path(sys.argv[1])
    else:
        cands = sorted((ROOT / "views" / "staging").glob("s67_inline_explain_*.html"))
        if not cands:
            cands = [ROOT / "views" / "staging" / "s64_watchlist_feed_health_20261005_hermes_sub02.html"]
        artifact = cands[-1]  # newest staging build by name (sub02 > sub01)
    check("staging artifact found", artifact is not None and artifact.exists(), str(artifact))

    docs1 = svc.build_scenarios(artifact, "AARTIPHARM")
    docs2 = svc.build_scenarios(artifact, "AARTIPHARM")
    check("service is deterministic (two builds byte-identical)",
          json.dumps(docs1, sort_keys=True) == json.dumps(docs2, sort_keys=True))

    scen = {s["id"]: s for s in docs1["scenarios"]}
    need = ["ready", "ready-quote", "ready-withheld", "withheld", "out-of-date",
            "off", "quota", "timeout", "offline", "over-budget",
            "over-budget-projected", "spend-cap-unset", "cancelled", "hash-drift"]
    check("every required state has a fixture doc", all(k in scen for k in need),
          sorted(set(need) - set(scen)))

    # ---- real row / real values -------------------------------------------------
    data = svc.read_payload(artifact)
    row = svc.row_for(data, "AARTIPHARM")
    check("fixture uses a real plan row from the artifact (px/entry/stop/target/atr present)",
          all(row.get(k) is not None for k in ("px", "planPivot", "planStop", "planTarget", "atrp20")))
    check("fixture session is the artifact's own session", docs1["session"] == data.get("session"),
          docs1["session"])

    # ---- end-to-end fabricated number ------------------------------------------
    rw = scen["ready-withheld"]
    val = rw["doc"]["validation"]
    check("fabricated-number fixture: counts reconcile (claims = validated + withheld)",
          val["counts"]["claims"] == val["counts"]["validated"] + val["counts"]["withheld"] == 4,
          val["counts"])
    check("fabricated-number fixture: the fabricated claim is WITHHELD by the S-65 validator",
          val["counts"]["withheld"] == 1 and val["status"] == "ready", val["counts"])
    fab_text = svc.fabricated_claim(row)["text"]
    fab_sha = hashlib.sha256(fab_text.encode("utf-8")).hexdigest()
    check("fabricated-number fixture: withheld entry carries the text hash, never the text",
          val["generated_withheld"][0]["text_sha256"] == fab_sha
          and "text" not in val["generated_withheld"][0],
          val["generated_withheld"][0].get("status"))
    check("fabricated-number fixture: withheld reason is number-mismatch on the fabricated token",
          ["number-mismatch", "700.00"] in val["generated_withheld"][0]["reasons"],
          val["generated_withheld"][0]["reasons"])
    blob = json.dumps(val)
    check("fabricated claim TEXT never leaves the validator (only its sha256 + safe reasons)",
          fab_text not in blob and "The stop was" not in blob
          and all("700.00" not in (c.get("text") or "") for c in val["generated_validated"]),
          blob.count(fab_sha))
    check("fabricated-number fixture: withheld_message is the design wording",
          val["withheld_message"] == "1 claim withheld: stated number did not match the data",
          val["withheld_message"])

    wh = scen["withheld"]
    vwh = wh["doc"]["validation"]
    check("withheld fixture: nothing validates (status withheld, generated lists empty)",
          vwh["status"] == "withheld" and vwh["generated_validated"] == [], vwh["status"])
    check("withheld fixture: the four recorded layers survive (facts/source/missing still shown)",
          len(vwh["recorded_facts"]) == 8 and vwh["source_says"] == []
          and len(vwh["missing_evidence"]) == 2)

    # ---- independent re-validation ---------------------------------------------
    ready = scen["ready"]["doc"]["validation"]
    pack = svc.build_pack(row, data.get("session"), with_source=False)
    check("pack hash recomputes through the validator's own function",
          s65.pack_core_hash(pack) == pack["pack_hash"] == ready["pack_hash"])
    fresh = s65.validate_response(pack, svc.build_ready_response(pack, row, False), "stub")
    check("independent re-validation matches the delivered doc (status/counts/hash)",
          fresh["status"] == ready["status"] and fresh["counts"] == ready["counts"]
          and fresh["pack_hash"] == ready["pack_hash"])
    check("ready fixture: ticks exist and every tick token appears in its claim text",
          all(t["as_written"] in c["text"] for c in ready["generated_validated"] for t in c["ticks"])
          and sum(len(c["ticks"]) for c in ready["generated_validated"]) == 5,
          sum(len(c["ticks"]) for c in ready["generated_validated"]))
    check("ready fixture: no withheld entries (clean positive control)",
          ready["generated_withheld"] == [] and ready["withheld_message"] is None)

    rq = scen["ready-quote"]["doc"]["validation"]
    check("ready-quote fixture: one attributed source claim resolves (S1) and validates",
          len(rq["source_says"]) == 1 and rq["source_says"][0]["id"] == "S1"
          and rq["status"] == "ready")

    # ---- stale / drift / refusals ----------------------------------------------
    old = scen["out-of-date"]["doc"]
    check("out-of-date fixture: response hash differs from the pack hash",
          old["response_context_hash"] != old["pack_hash"]
          and old["validation"]["context_hash_match"] is False)
    check("out-of-date fixture: no generated text survives (old text never reused)",
          old["validation"]["generated_validated"] == []
          and old["validation"]["recorded_facts"] == [])

    drift = scen["hash-drift"]["doc"]
    check("hash-drift fixture: tampered pack refused before any other check",
          drift["validation"]["status"] == "refused"
          and drift["validation"]["reason"] == "hash-drift"
          and drift["validation"]["pack_integrity"] is False)

    off = scen["off"]["doc"]
    gate_off = s66.request_call(s66.default_record(), "explain")
    check("off fixture: the gate's own recorded-default refusal (reason + detail equal)",
          off["gate"]["reason"] == gate_off["reason"] == "off"
          and off["gate"]["detail"] == gate_off["detail"]
          and off["detail"] == gate_off["detail"])
    check("off fixture: the S-65 validator processes nothing (no facts, no model, no ticks)",
          off["validation"]["status"] == "unavailable"
          and off["validation"]["recorded_facts"] == []
          and off["validation"]["model"] is None
          and off["validation"]["generated_validated"] == [])
    check("off fixture: provider never admitted (decision says so)",
          off["gate"]["provider_admitted"] is False and off["gate"]["admitted"] is False)

    check("quota fixture: stub class still rate-limited (refused quota-exceeded)",
          scen["quota"]["doc"]["reason"] == "quota-exceeded"
          and scen["quota"]["doc"]["gate"]["admitted"] is False)
    to = scen["timeout"]["doc"]
    check("timeout fixture: a completed call over the budget discards its output",
          to["call_result"]["status"] == "timeout" and to["call_result"]["output_discarded"] is True
          and to["call_result"]["tokens_recorded"] == 1240)
    check("offline fixture: remote class refused while offline; deterministic path untouched",
          scen["offline"]["doc"]["reason"] == "offline"
          and scen["offline"]["doc"]["gate"]["admitted"] is False)
    ob = scen["over-budget"]["doc"]
    check("over-budget fixture: spend at/above the cap; spend vs cap carried for the UI",
          ob["reason"] == "over-budget" and ob["spend"]["spent"] >= ob["spend"]["cap"] == 1.0
          and ob["spend"]["tokens_used"] == 18420)
    obp = scen["over-budget-projected"]["doc"]
    check("projected over-budget: refused up front (projected spend would exceed the cap)",
          obp["reason"] == "over-budget" and "projected" in obp["detail"])
    nc = scen["spend-cap-unset"]["doc"]
    check("spend-cap-unset fixture: unknown cap refuses paid calls (named, never guessed)",
          nc["reason"] == "spend-cap-unset" and nc["gate"]["admitted"] is False)
    cx = scen["cancelled"]["doc"]
    check("cancelled fixture: hard stop refuses every class",
          cx["reason"] == "cancelled" and cx["gate"]["admitted"] is False)

    # ---- every doc is a labeled, well-formed explain document ------------------
    ok_schema = True
    ok_label = True
    for sid, s in scen.items():
        d = s["doc"]
        if d.get("schema_version") != svc.DOC_SCHEMA:
            ok_schema = False
        if not (isinstance(d.get("label"), str) and "TEST/REPLAY" in d["label"]):
            ok_label = False
    check("every doc carries schema satmaps.explain-doc.v1", ok_schema)
    check("every doc is visibly labeled TEST/REPLAY (no unlabeled simulation)", ok_label)

    # ---- the JS plain-word map covers every reason a doc can carry --------------
    js = (ROOT / "ui" / "js" / "explain.js").read_text(encoding="utf-8")
    m = re.search(r"var REASON_WORDS = \{(.*?)\n  \};", js, re.S)
    check("explain.js exposes a REASON_WORDS map", bool(m))
    block = m.group(1) if m else ""
    reasons = {s["doc"].get("reason") for s in scen.values() if s["doc"].get("reason")}
    missing_words = [r for r in sorted(reasons) if ('"%s":' % r) not in block]
    check("every refusal reason has a plain-word mapping in explain.js (no raw code shown)",
          not missing_words, missing_words)
    m2 = re.search(r'var OFF = \{ reason: "off", detail: "([^"]+)" \};', js)
    gate_off_detail = s66.request_call(s66.default_record(), "explain")["detail"]
    check("explain.js OFF default mirrors the gate's recorded-default refusal (detail equal)",
          bool(m2) and m2.group(1) == gate_off_detail,
          (m2.group(1) if m2 else None, gate_off_detail))

    # ---- no network / subprocess / dynamic code in the S-67 sources -------------
    svc_src = (TOOLS / "s67_explain_service.py").read_text(encoding="utf-8")
    for pat, label in ((r"\bimport\s+(socket|requests|urllib|http|subprocess)\b", "service imports"),
                       (r"\beval\s*\(", "eval"), (r"\bexec\s*\(", "exec"),
                       (r"\b__import__\b", "__import__")):
        check("service source clean: no %s" % label, not re.search(pat, svc_src))
    for pat, label in ((r"\bfetch\s*\(", "fetch"), (r"\bXMLHttpRequest\b", "XMLHttpRequest"),
                       (r"\bWebSocket\b", "WebSocket"), (r"\bsetTimeout\b", "setTimeout"),
                       (r"\bsetInterval\b", "setInterval"), (r"\beval\s*\(", "eval"),
                       (r"\bnew Function\b", "Function ctor")):
        check("explain.js clean: no %s" % label, not re.search(pat, js))
    check("explain.js defines no validator logic of its own (no re-implemented checks)",
          not re.search(r"function\s+(validate_response|validate_claim|pack_core_hash|scan_banned|scan_executable)\s*\(", js))

    # ---- delivered fixtures file regenerates identically ------------------------
    fixture_path = TOOLS / "s67_explain_docs.json"
    if fixture_path.exists():
        on_disk = json.loads(fixture_path.read_text(encoding="utf-8"))
        same = json.dumps(on_disk, sort_keys=True) == json.dumps(docs1, sort_keys=True)
        check("delivered fixtures file regenerates identically (deterministic)", same)
    else:
        check("delivered fixtures file exists", False, str(fixture_path))

    print()
    print("RECEIPT: %d passed, %d failed" % (PASSED, FAILED))
    if FAILS:
        for f in FAILS:
            print("  FAILED: " + f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    raise SystemExit(main())
