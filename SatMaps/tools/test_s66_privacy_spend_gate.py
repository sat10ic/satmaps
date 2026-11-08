#!/usr/bin/env python3
"""S-66 privacy/spend admission gate adversarial tests.

Stdlib only. Prints `PASS n/n` or `FAIL ...` and exits 0/1.

Fixtures are LABELED test/replay data - never product data, never real account
values, never real credentials. The suite covers:
  * the recorded safety defaults (OFF, no paid calls, remote public-only, local
    not admitted, no shorts, no numerical confidence, no suppression, cap UNSET);
  * the refusal ladder: off -> no-paid-calls -> spend-cap-unset -> model/prompt
    unadmitted -> budget-unset -> runtime states (offline/quota/over-budget);
  * the shared BudgetGovernor: quota / cancel / offline / over-budget / timeout /
    token overrun, shared between the Explain and Analyst roles;
  * privacy serialization/redaction by input class (positions, capital,
    credentials, secret patterns) and the no-echo rule for redacted values;
  * the five-choices record (defaults + unresolved markers; determinism; disk match);
  * S-65 integration (the gate sits on top of the s65 validator; off/stub only);
  * negative controls (wrong types, inconsistent records, provider admission
    refused, calibration claims refused);
  * static module scan (no network / child-process / dynamic-code primitives).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import s65_explain_validator as S65  # noqa: E402
import s66_privacy_spend_gate as S  # noqa: E402

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))


REPO = Path(__file__).resolve().parent.parent
CHOICES_PATH = REPO / "design" / "data" / "S66_CHOICES_RECORD_2026-10-04.json"


def dcopy(x):
    return json.loads(json.dumps(x))


# ---------------------------------------------------------------------------
# Labeled fixtures (test/replay only; never product data, never real secrets)
# ---------------------------------------------------------------------------

# Obvious fake strings for the secret-scan negative controls; not credentials.
FAKE_API_KEY = "sk-TESTFAKE0123456789"
FAKE_BEARER = "Bearer FAKETOKEN123456"
FAKE_CREDENTIAL_VALUE = "FIXTURE-CREDENTIAL-VALUE"


def stub_fixture():
    rec = dcopy(S.default_record())
    rec["mode"] = "stub"
    return rec


def remote_fixture():
    rec = dcopy(S.default_record())
    rec["mode"] = "remote"
    rec["model_id"] = "fixture-model-1 (test only)"
    rec["prompt_version"] = "fixture-prompt-1"
    rec["paid_calls_authorized"] = True
    rec["budgets"]["spend_cap"] = 1.0
    rec["budgets"]["max_tokens_per_call"] = 1000
    rec["budgets"]["max_calls_per_minute"] = 10
    return rec


def local_fixture():
    rec = dcopy(S.default_record())
    rec["mode"] = "local"
    rec["local_admitted"] = True
    rec["model_id"] = "fixture-local-model-1 (test only)"
    rec["prompt_version"] = "fixture-prompt-1"
    rec["budgets"]["max_tokens_per_call"] = 1000
    return rec


# ---------------------------------------------------------------------------
# A. Recorded safety defaults
# ---------------------------------------------------------------------------

rec = S.default_record()

check("A1 default record is schema-valid",
      S.record_schema_error(rec) is None, json.dumps(S.record_schema_error(rec)))

check("A2 default mode is OFF (recorded default)",
      rec["mode"] == "off" and S.MODE_OFF == "off")

check("A3 default label says recorded defaults, not account values",
      "RECORDED SAFETY DEFAULTS" in rec["label"]
      and "not account values" in rec["label"])

check("A4 model and prompt are unadmitted (explicit, never guessed)",
      rec["model_id"] is None and rec["prompt_version"] is None
      and S.model_identity(rec) == {"model_id": "unadmitted",
                                    "prompt_version": "unadmitted",
                                    "admitted": False})

check("A5 spend cap is UNSET (None)",
      rec["budgets"]["spend_cap"] is None)

check("A6 timeout is the recorded design default 10 s",
      rec["budgets"]["timeout_seconds"] == 10
      and S.DEFAULT_TIMEOUT_SECONDS == 10)

check("A7 token and rate budgets are UNSET (None)",
      rec["budgets"]["max_tokens_per_call"] is None
      and rec["budgets"]["max_calls_per_minute"] is None)

check("A8 allowed input classes default to public only",
      rec["privacy"]["allowed_input_classes"] == ["public"]
      and S.derived_allowed_classes(rec) == ["public"])

check("A9 all class authorizations default to False",
      all(v is False for v in rec["privacy"]["authorizations"].values()))

check("A10 no shorts / no numerical confidence / no suppression by default",
      rec["flags"] == {"short_proposals": False, "numerical_confidence": False,
                       "signal_suppression": False})

check("A11 no provider admitted; no paid calls; local not admitted",
      rec["provider_admitted"] is False
      and rec["paid_calls_authorized"] is False
      and rec["local_admitted"] is False)

check("A12 privacy class of the default record is off",
      S.privacy_class(rec) == "off")

check("A13 default record rebuilds deterministically",
      S.canonical_json(S.default_record()) == S.canonical_json(S.default_record()))

check("A14 helper defaults: no shorts, no suppression, no numerical confidence",
      not S.short_proposals_allowed(rec)
      and not S.signal_suppression_allowed(rec)
      and not S.numerical_confidence_allowed(rec))

# ---------------------------------------------------------------------------
# B. Refusal ladder (defaults refuse; explicit fixtures admit)
# ---------------------------------------------------------------------------

d_off = S.request_call(rec, "explain")
check("B1 OFF default: request refused 'off', nothing runs",
      d_off["status"] == "refused" and d_off["reason"] == "off"
      and d_off["admitted"] is False and d_off["call_class"] == "none"
      and d_off["provider_admitted"] is False)
check("B2 OFF detail names the default", "default" in (d_off["detail"] or ""))

rec_remote_def = dcopy(rec)
rec_remote_def["mode"] = "remote"
d_rem_def = S.request_call(rec_remote_def, "analyst")
check("B3 remote defaults refuse paid calls (no-paid-calls)",
      d_rem_def["reason"] == "no-paid-calls" and d_rem_def["admitted"] is False)

rec_local_def = dcopy(rec)
rec_local_def["mode"] = "local"
d_loc_def = S.request_call(rec_local_def, "explain")
check("B4 local is not automatically admitted",
      d_loc_def["reason"] == "local-not-admitted")

d_stub = S.request_call(stub_fixture(), "explain")
check("B5 stub path admits as test/replay with a no-provider disclosure",
      d_stub["status"] == "admitted" and d_stub["call_class"] == "test-replay"
      and d_stub["provider_admitted"] is False
      and "no provider admitted" in d_stub["disclosure"])

check("B6 unknown role refused (role-not-admitted)",
      S.request_call(stub_fixture(), "other")["reason"] == "role-not-admitted")

bad_mode = dcopy(rec)
bad_mode["mode"] = "gpt"
check("B7 unknown mode refused as schema",
      S.request_call(bad_mode, "explain")["reason"] == "schema")

pa = dcopy(rec)
pa["provider_admitted"] = True
check("B8 a record claiming provider admission is refused",
      S.record_schema_error(pa)[0] == "provider-admission-refused"
      and S.request_call(pa, "explain")["reason"] == "provider-admission-refused")

r = remote_fixture()
r["budgets"]["spend_cap"] = None
check("B9 unknown spend cap refuses paid calls (spend-cap-unset)",
      S.request_call(r, "analyst")["reason"] == "spend-cap-unset")

r = remote_fixture()
r["model_id"] = None
check("B10 missing model refuses paid calls (model-unadmitted)",
      S.request_call(r, "analyst")["reason"] == "model-unadmitted")

r = remote_fixture()
r["prompt_version"] = None
check("B11 missing prompt version refuses paid calls (prompt-unadmitted)",
      S.request_call(r, "analyst")["reason"] == "prompt-unadmitted")

r = remote_fixture()
r["budgets"]["max_tokens_per_call"] = None
d_bu = S.request_call(r, "analyst")
check("B12 unset token budget refuses paid calls (budget-unset)",
      d_bu["reason"] == "budget-unset"
      and "max_tokens_per_call" in (d_bu["detail"] or ""))

d_paid = S.request_call(remote_fixture(), "analyst")
check("B13 fully-set fixture is admitted as paid, still without provider admission",
      d_paid["status"] == "admitted" and d_paid["call_class"] == "paid"
      and d_paid["provider_admitted"] is False
      and "does not admit a provider" in d_paid["disclosure"])

d_local = S.request_call(local_fixture(), "explain")
check("B14 explicitly admitted local fixture runs as local class",
      d_local["status"] == "admitted" and d_local["call_class"] == "local"
      and d_local["provider_admitted"] is False)

r = local_fixture()
r["budgets"]["max_tokens_per_call"] = None
check("B15 local with an unset token budget refuses (named budget)",
      S.request_call(r, "explain")["reason"] == "budget-unset")

check("B16 decisions are deterministic for identical inputs",
      S.canonical_json(S.request_call(remote_fixture(), "analyst"))
      == S.canonical_json(S.request_call(remote_fixture(), "analyst")))

all_decisions = [d_off, d_rem_def, d_loc_def, d_stub, d_paid, d_local,
                 S.request_call(stub_fixture(), "analyst")]
check("B17 no decision ever reports a provider admitted",
      all(d["provider_admitted"] is False for d in all_decisions))

# ---------------------------------------------------------------------------
# C. Shared budget governor: quota / cancel / offline / over-budget
# ---------------------------------------------------------------------------

gov1 = S.BudgetGovernor({"max_calls_per_minute": 3})
admits = [S.request_call(stub_fixture(), "explain", governor=gov1)["admitted"]
          for _ in range(3)]
d_quota = S.request_call(stub_fixture(), "explain", governor=gov1)
check("C1 rate budget: third call admitted, fourth refused quota-exceeded",
      admits == [True, True, True] and d_quota["reason"] == "quota-exceeded"
      and gov1.state()["calls_made"] == 3)

fake = {"t": 1000.0}
gov2 = S.BudgetGovernor({"max_calls_per_minute": 2}, clock=lambda: fake["t"])
S.request_call(stub_fixture(), "explain", governor=gov2)
S.request_call(stub_fixture(), "explain", governor=gov2)
q_before = S.request_call(stub_fixture(), "explain", governor=gov2)["reason"]
fake["t"] += 61.0
q_after = S.request_call(stub_fixture(), "explain", governor=gov2)["admitted"]
check("C2 rate window rolls after 60 s (fake clock)",
      q_before == "quota-exceeded" and q_after is True)

gov3 = S.BudgetGovernor({"spend_cap": 1.0})
d3 = S.request_call(remote_fixture(), "analyst", governor=gov3)
c3 = S.complete_call(gov3, d3, output={"ok": True}, spend=1.0)
d3b = S.request_call(remote_fixture(), "analyst", governor=gov3)
check("C3 spend at the cap refuses the next paid call (over-budget)",
      d3["admitted"] and c3["status"] == "ok"
      and d3b["reason"] == "over-budget")

gov4 = S.BudgetGovernor({"spend_cap": 1.0})
d4a = S.request_call(remote_fixture(), "analyst", governor=gov4, projected_spend=0.6)
S.complete_call(gov4, d4a, spend=0.5)
d4b = S.request_call(remote_fixture(), "analyst", governor=gov4, projected_spend=0.6)
d4c = S.request_call(remote_fixture(), "analyst", governor=gov4, projected_spend=0.4)
check("C4 projected spend over the cap refused; within the cap admitted",
      d4a["admitted"] and d4b["reason"] == "over-budget" and d4c["admitted"])

r = remote_fixture()
r["budgets"]["spend_cap"] = 0
check("C5 zero spend cap refuses (over-budget, not unset)",
      S.request_call(r, "analyst")["reason"] == "over-budget")

gov6 = S.BudgetGovernor()
r = remote_fixture()
r["budgets"]["spend_cap"] = None
check("C6 unset cap with a governor still refuses (spend-cap-unset)",
      S.request_call(r, "analyst", governor=gov6)["reason"] == "spend-cap-unset")

gov7 = S.BudgetGovernor()
gov7.cancel()
check("C7 cancelled state refuses any call",
      S.request_call(stub_fixture(), "explain", governor=gov7)["reason"]
      == "cancelled")

gov8 = S.BudgetGovernor()
d8 = S.request_call(stub_fixture(), "explain", governor=gov8)
gov8.cancel()
c8 = S.complete_call(gov8, d8, output={"text": "should never surface"}, spend=0.25)
check("C8 cancellation mid-flight discards the output",
      c8["status"] == "cancelled" and c8["output"] is None
      and "should never surface" not in S.canonical_json(c8))
check("C9 cancelled call still records its spend honestly",
      gov8.spent == 0.25 and c8["spend_recorded"] == 0.25)

gov8.resume()
check("C10 resume restores admission",
      S.request_call(stub_fixture(), "explain", governor=gov8)["admitted"])

gov10 = S.BudgetGovernor()
gov10.set_offline(True)
check("C11 offline refuses the remote (paid) class",
      S.request_call(remote_fixture(), "analyst", governor=gov10)["reason"]
      == "offline")
check("C12 offline does not block the deterministic stub path",
      S.request_call(stub_fixture(), "explain", governor=gov10)["admitted"])

gov12 = S.BudgetGovernor()
d12 = S.request_call(stub_fixture(), "explain", governor=gov12)
c12 = S.complete_call(gov12, d12, output={"x": 1}, elapsed_seconds=12)
check("C13 elapsed over the timeout budget discards the output",
      c12["status"] == "timeout" and c12["output"] is None)

gov13 = S.BudgetGovernor({"max_tokens_per_call": 1000})
d13 = S.request_call(stub_fixture(), "explain", governor=gov13)
c13 = S.complete_call(gov13, d13, output={"x": 1}, tokens=1500)
check("C14 tokens over the per-call budget discard the output",
      c13["status"] == "over-token" and c13["output"] is None)

gov14 = S.BudgetGovernor()
d14a = S.request_call(stub_fixture(), "explain", governor=gov14)
d14b = S.request_call(stub_fixture(), "analyst", governor=gov14)
S.complete_call(gov14, d14b, tokens=100)
st14 = gov14.state()
check("C15 governor state reports calls, tokens and budgets",
      st14["calls_made"] == 2 and st14["tokens_used"] == 100
      and st14["spend_cap"] is None and st14["timeout_seconds"] == 10
      and st14["cancelled"] is False and st14["offline"] is False)

gov15 = S.BudgetGovernor({"max_calls_per_minute": 2})
e1 = S.request_call(stub_fixture(), "explain", governor=gov15)
e2 = S.request_call(stub_fixture(), "analyst", governor=gov15)
e3 = S.request_call(stub_fixture(), "explain", governor=gov15)
e4 = S.request_call(stub_fixture(), "analyst", governor=gov15)
check("C16 quota is shared: exhausted by explain, analyst refused too",
      e1["admitted"] and e2["admitted"]
      and e3["reason"] == "quota-exceeded" and e4["reason"] == "quota-exceeded")

gov16 = S.BudgetGovernor()
gov16.cancel()
check("C17 cancellation is shared across both roles",
      S.request_call(stub_fixture(), "explain", governor=gov16)["reason"]
      == "cancelled"
      and S.request_call(stub_fixture(), "analyst", governor=gov16)["reason"]
      == "cancelled")

# ---------------------------------------------------------------------------
# D. Privacy serialization / redaction
# ---------------------------------------------------------------------------

PAYLOAD5 = [
    {"key": "session", "class": "public", "value": "2026-10-01"},
    {"key": "close", "class": "public", "value": 108.78},
    {"key": "open_heat", "class": "capital_risk_aggregates",
     "value": "FIXTURE-CAPITAL-VALUE"},
    {"key": "position_qty", "class": "positions_tradebook",
     "value": "FIXTURE-POSITION-VALUE"},
    {"key": "api_token", "class": "credentials",
     "value": FAKE_CREDENTIAL_VALUE},
]

ser = S.serialize_for_model(stub_fixture(), PAYLOAD5, role="explain")
check("D1 public fields serialize with canonical hash (deterministic)",
      ser["status"] == "ready" and ser["counts"]["fields_out"] == 2
      and json.loads(ser["canonical"]) == ser["serialized"]
      and ser["sha256"] == S.sha256_hex(ser["canonical"])
      and S.canonical_json(S.serialize_for_model(stub_fixture(), PAYLOAD5))
      == S.canonical_json(ser))

check("D2 positions/tradebook redacted without authorization",
      {"key": "position_qty", "class": "positions_tradebook",
       "reason": "class-not-authorized"} in ser["redacted"]
      and "position_qty" not in ser["serialized"])

check("D3 capital/risk aggregates redacted without authorization",
      {"key": "open_heat", "class": "capital_risk_aggregates",
       "reason": "class-not-authorized"} in ser["redacted"]
      and "open_heat" not in ser["serialized"])

check("D4 credentials-class fields are refused (never serialized)",
      {"key": "api_token", "class": "credentials",
       "reason": "credentials-refused"} in ser["redacted"]
      and "api_token" not in ser["serialized"])

rec_authcred = stub_fixture()
rec_authcred["privacy"]["authorizations"]["credentials"] = True
ser_authcred = S.serialize_for_model(rec_authcred, PAYLOAD5)
check("D4b credentials never serialize even with the flag set",
      ser_authcred["counts"]["fields_out"] == 2
      and "api_token" not in ser_authcred["serialized"]
      and {"key": "api_token", "class": "credentials",
           "reason": "credentials-refused"} in ser_authcred["redacted"])

rec_ext = stub_fixture()
rec_ext["privacy"]["authorizations"]["capital_risk_aggregates"] = True
rec_ext["privacy"]["allowed_input_classes"] = ["public",
                                               "capital_risk_aggregates"]
ser_ext = S.serialize_for_model(rec_ext, PAYLOAD5)
check("D5 an explicitly authorized class serializes (mechanism works)",
      ser_ext["status"] == "ready"
      and ser_ext["serialized"].get("open_heat") == "FIXTURE-CAPITAL-VALUE"
      and "position_qty" not in ser_ext["serialized"])

ser_secret = S.serialize_for_model(stub_fixture(), [
    {"key": "session", "class": "public", "value": "2026-10-01"},
    {"key": "note", "class": "public", "value": FAKE_API_KEY},
])
check("D6 secret-like content refuses the whole payload (nothing serialized)",
      ser_secret["status"] == "refused"
      and ser_secret["reason"] == "secret-pattern"
      and ser_secret["serialized"] == {}
      and ser_secret["counts"]["fields_out"] == 0)

check("D7 the secret value is never echoed anywhere in the result",
      FAKE_API_KEY not in json.dumps(ser_secret)
      and ser_secret["secret_hits"] == [{"key": "note",
                                         "patterns": ["api-key-prefix"]}])

check("D8 redaction report carries no values (keys and reasons only)",
      all(set(e.keys()) == {"key", "class", "reason"} for e in ser["redacted"])
      and "FIXTURE-POSITION-VALUE" not in json.dumps(ser)
      and "FIXTURE-CAPITAL-VALUE" not in json.dumps(ser)
      and FAKE_CREDENTIAL_VALUE not in json.dumps(ser))

ser_off = S.serialize_for_model(S.default_record(), PAYLOAD5)
check("D9 OFF mode serializes nothing",
      ser_off["status"] == "refused" and ser_off["reason"] == "off"
      and ser_off["serialized"] == {})

ser_empty = S.serialize_for_model(stub_fixture(), [])
check("D10 empty payload is ready with zero fields",
      ser_empty["status"] == "ready" and ser_empty["counts"]
      == {"fields_in": 0, "fields_out": 0, "redacted": 0})

check("D11 unknown input class refused as schema",
      S.serialize_for_model(stub_fixture(), [
          {"key": "x", "class": "capital", "value": 1}])["reason"] == "schema")

check("D12 malformed entry refused as schema",
      S.serialize_for_model(stub_fixture(), [
          {"key": "x", "value": 1}])["reason"] == "schema")

p_a = [{"key": "close", "class": "public", "value": 108.78}]
p_b = [{"key": "close", "class": "public", "value": 108.79}]
check("D13 hash changes when a serialized value changes, stable otherwise",
      S.serialize_for_model(stub_fixture(), p_a)["sha256"]
      != S.serialize_for_model(stub_fixture(), p_b)["sha256"]
      and S.serialize_for_model(stub_fixture(), p_a)["sha256"]
      == S.serialize_for_model(stub_fixture(), p_a)["sha256"])

check("D14 counts reconcile (5 in, 2 out, 3 redacted)",
      ser["counts"] == {"fields_in": 5, "fields_out": 2, "redacted": 3})

ser_nested = S.serialize_for_model(stub_fixture(), [
    {"key": "note", "class": "public", "value": {"text": FAKE_BEARER}}])
check("D15 nested secret content is caught by the recursive scan",
      ser_nested["reason"] == "secret-pattern"
      and FAKE_BEARER not in json.dumps(ser_nested))

check("D16 invalid record refused before any serialization",
      S.serialize_for_model(bad_mode, PAYLOAD5)["reason"] == "schema")

check("D17 unknown role refused for serialization",
      S.serialize_for_model(stub_fixture(), PAYLOAD5, role="x")["reason"]
      == "role-not-admitted")

# ---------------------------------------------------------------------------
# E. Five-choices record (defaults + unresolved markers)
# ---------------------------------------------------------------------------

doc = S.choices_document()
by_id = {c["id"]: c for c in doc["choices"]}

check("E1 five choices C1..C5 recorded",
      [c["id"] for c in doc["choices"]] == ["C1", "C2", "C3", "C4", "C5"])

check("E2 C1 model/privacy class recorded as OFF; identity left unadmitted",
      by_id["C1"]["recorded_default"] == "OFF"
      and by_id["C1"]["status"] == "recorded_default"
      and "model identity (unadmitted)" in by_id["C1"]["unresolved_subitems"]
      and "provider admission (not granted)" in by_id["C1"]["unresolved_subitems"])

check("E3 C4 calibration is UNRESOLVED with named refusals and null values",
      by_id["C4"]["status"] == "UNRESOLVED"
      and set(by_id["C4"]["unresolved_fields"].keys())
      == {"endpoint", "horizon", "bucket_mapping", "tolerance"}
      and all(f["value"] is None and f["status"] == "UNRESOLVED"
              and f["refusal"] for f in by_id["C4"]["unresolved_fields"].values()))

check("E4 C5 spend cap is UNSET and refuses paid calls",
      by_id["C5"]["status"] == "UNSET"
      and by_id["C5"]["recorded_default"] == "UNSET"
      and "refuses paid calls" in by_id["C5"]["detail"])

check("E5 label marks recorded defaults, not account values",
      "RECORDED SAFETY DEFAULTS" in doc["label"]
      and "not account values" in doc["label"])

check("E6 unresolved markers name every open item",
      {"spend cap value", "calibration endpoint", "calibration horizon",
       "calibration bucket mapping", "calibration tolerance",
       "model identity (unadmitted)", "provider admission (not granted)"}
      <= set(doc["unresolved"]))

sd = doc["safety_defaults"]
check("E7 safety defaults block matches the record defaults",
      sd["mode"] == "off" and sd["paid_calls"] is False
      and sd["remote_input_classes"] == ["public"]
      and sd["local_admitted"] is False and sd["short_proposals"] is False
      and sd["numerical_confidence"] is False
      and sd["signal_suppression"] is False
      and sd["credentials_serialization"] == "never"
      and sd["budgets"] == {"spend_cap": None, "timeout_seconds": 10,
                            "max_tokens_per_call": None,
                            "max_calls_per_minute": None})

check("E8 C2/C3 carry the recorded policy wording",
      "never a silent engine sizing change" in by_id["C2"]["detail"]
      and "long-only" in by_id["C3"]["recorded_default"]
      and "no short proposals" in by_id["C3"]["recorded_default"])

check("E9 choices document rebuilds deterministically",
      S.canonical_json(S.choices_document())
      == S.canonical_json(S.choices_document()))

if CHOICES_PATH.exists():
    raw = CHOICES_PATH.read_bytes()
    disk = json.loads(raw.decode("utf-8"))
    check("E10 choices record on disk is valid JSON and ASCII-only",
          all(b < 128 for b in raw)
          and disk.get("schema_version") == S.SCHEMA_VERSION_CHOICES)
    check("E11 choices record on disk matches a fresh regeneration",
          S.canonical_json(disk) == S.canonical_json(S.choices_document()))
else:
    check("E10 choices record on disk is valid JSON and ASCII-only", False,
          "missing %s" % CHOICES_PATH)
    check("E11 choices record on disk matches a fresh regeneration", False,
          "missing %s" % CHOICES_PATH)

# ---------------------------------------------------------------------------
# F. S-65 integration (the gate sits on top of the s65 validator)
# ---------------------------------------------------------------------------

check("F1 default record maps Explain to off",
      S.explain_mode_from_record(S.default_record()) == "off")
check("F2 stub record maps Explain to stub",
      S.explain_mode_from_record(stub_fixture()) == "stub")
check("F3 remote and local never leak into the S-65 validator",
      S.explain_mode_from_record(remote_fixture()) == "off"
      and S.explain_mode_from_record(local_fixture()) == "off")
check("F4 invalid record maps Explain to off",
      S.explain_mode_from_record(bad_mode) == "off")

s65_pack = S65.build_pack(task="explain.stock", session="2026-10-01",
                          facts=[{"label": "close", "value": 108.78,
                                  "unit": "INR", "source": "bhavcopy"}])
s65_resp = S65.build_stub_response(s65_pack)

res_off = S65.validate_response(s65_pack, s65_resp,
                                mode=S.explain_mode_from_record(S.default_record()))
check("F5 under the default gate the s65 validator processes nothing (off)",
      res_off["status"] == "unavailable" and res_off["reason"] == "off"
      and res_off["generated_validated"] == [])

res_stub = S65.validate_response(s65_pack, s65_resp,
                                 mode=S.explain_mode_from_record(stub_fixture()))
check("F6 under a stub admission the s65 validator validates the stub response",
      res_stub["status"] == "ready" and res_stub["counts"]["withheld"] == 0)

modes = [S.explain_mode_from_record(x) for x in
         (S.default_record(), stub_fixture(), remote_fixture(), local_fixture())]
check("F7 every mapped Explain mode is one the S-65 validator admits",
      all(m in S.S65_ADMITTED_MODES for m in modes))

# ---------------------------------------------------------------------------
# G. Negative controls and static scan
# ---------------------------------------------------------------------------

g = dcopy(S.default_record())
g["paid_calls_authorized"] = "yes"
check("G1 truthy-string authorization refused (schema)",
      S.record_schema_error(g)[0] == "schema")

g = dcopy(S.default_record())
g["budgets"]["max_calls_per_minute"] = "yes"
check("G2a truthy-string rate budget refused (schema)",
      S.record_schema_error(g)[0] == "schema")
g = dcopy(S.default_record())
g["budgets"]["spend_cap"] = "yes"
check("G2b truthy-string spend cap refused (schema)",
      S.record_schema_error(g)[0] == "schema")

g = dcopy(S.default_record())
g["privacy"]["allowed_input_classes"] = ["public", "capital_risk_aggregates"]
check("G3 allowed classes inconsistent with authorizations refused (schema)",
      S.record_schema_error(g)[0] == "schema")

g = dcopy(S.default_record())
g["privacy"]["allowed_input_classes"] = ["public", "credentials"]
check("G4 credentials can never be an allowed input class",
      S.record_schema_error(g)[0] == "schema")

g = dcopy(S.default_record())
g["calibration"] = {"status": "FROZEN", "endpoint": None, "horizon": None,
                    "bucket_mapping": None, "tolerance": None}
check("G5a a FROZEN calibration claim with null fields is refused",
      S.record_schema_error(g)[0] == "calibration-unresolved")

g = dcopy(S.default_record())
g["calibration"]["endpoint"] = 1.0
check("G5b an UNRESOLVED calibration with a value is refused",
      S.record_schema_error(g)[0] == "calibration-unresolved")

g = dcopy(S.default_record())
g["flags"]["short_proposals"] = "yes"
check("G6 truthy-string flag refused (schema)",
      S.record_schema_error(g)[0] == "schema")

g = dcopy(S.default_record())
g["flags"]["numerical_confidence"] = True
check("G7a numerical confidence stays refused while calibration is unresolved",
      S.numerical_confidence_allowed(g) is False)
g["calibration"] = {"status": "FROZEN", "endpoint": 1.0, "horizon": 2.0,
                    "bucket_mapping": 3.0, "tolerance": 4.0}
check("G7b record-level confidence permission requires a frozen calibration",
      S.numerical_confidence_allowed(g) is True
      and S.numerical_confidence_allowed(S.default_record()) is False)

g = dcopy(S.default_record())
g["flags"]["short_proposals"] = True
check("G8a short proposals require the explicit flag (default: none)",
      S.short_proposals_allowed(g) is True
      and S.short_proposals_allowed(S.default_record()) is False)
g["flags"]["signal_suppression"] = True
check("G8b signal suppression requires the explicit flag (default: none)",
      S.signal_suppression_allowed(g) is True
      and S.signal_suppression_allowed(S.default_record()) is False)

mod_src = (Path(__file__).resolve().parent / "s66_privacy_spend_gate.py"
           ).read_text(encoding="utf-8")
forbidden = [
    ("network import",
     r"\bimport\s+(?:socket|urllib|requests|http|subprocess|ctypes|multiprocessing)\b"),
    ("network from-import",
     r"\bfrom\s+(?:socket|urllib|requests|http|subprocess|ctypes|multiprocessing)\b"),
    ("dynamic code", r"\b(?:eval|exec)\s*\("),
    ("os shell", r"\bos\.(?:system|popen)\b"),
    ("subprocess use", r"\bsubprocess\."),
    ("timer/sleep", r"\b(?:threading|Timer|time\.sleep)\b"),
]
hits = [(name, m.group(0)) for name, pat in forbidden
        for m in re.finditer(pat, mod_src, re.IGNORECASE)]
check("G9 gate module contains no network / child-process / dynamic-code primitives",
      not hits, json.dumps(hits)[:200])

g = dcopy(S.default_record())
g["extra"] = 1
check("G10 unknown record key refused (schema)",
      S.record_schema_error(g)[0] == "schema")

g = dcopy(S.default_record())
g["budgets"]["spend_cap"] = -1
check("G11a negative spend cap refused (schema)",
      S.record_schema_error(g)[0] == "schema")
g = dcopy(S.default_record())
g["budgets"]["timeout_seconds"] = 0
check("G11b zero timeout budget refused (schema)",
      S.record_schema_error(g)[0] == "schema")

check("G12a stub disclosure distinguishes test/replay from a provider",
      "no provider admitted" in d_stub["disclosure"])
check("G12b paid disclosure states provider admission is a separate decision",
      "separate owner decision" in d_paid["disclosure"])
check("G12c local disclosure present and provider-free",
      d_local["disclosure"] is not None
      and "no network provider admitted" in d_local["disclosure"])

# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

passed = sum(1 for _, ok, _ in RESULTS if ok)
failed = [(n, d) for n, ok, d in RESULTS if not ok]
for n, ok, d in RESULTS:
    if not ok:
        print("FAIL %s" % n + (" :: %s" % d if d else ""))
print("\n%s %d/%d" % ("PASS" if not failed else "FAIL", passed, len(RESULTS)))
sys.exit(0 if not failed else 1)
