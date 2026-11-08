#!/usr/bin/env python3
"""S-66 model privacy and spending admission gate (stdlib only; no model call).

Contract document: design/S66_PRIVACY_SPEND_GATE_2026-10-04.md.
This module is the deterministic admission layer that sits ON TOP of the S-65
Explain validator (tools/s65_explain_validator.py) and is shared by the Explain
and Analyst roles:

  * default_record()           - the recorded safety defaults (mode OFF, no paid
                                 calls, remote public-only, local not admitted,
                                 no shorts, no numerical confidence, no signal
                                 suppression, spend cap UNSET);
  * request_call()             - the admission decision for one call attempt:
                                 local/remote/off choice, actual model and prompt
                                 version (unadmitted is explicit), named refusals
                                 for a missing cap/model/prompt/budget;
  * BudgetGovernor             - cancellation, rate, token and timeout budgets
                                 plus the spend cap, shared between Explain and
                                 Analyst (quota/cancel/offline/over-budget refuse);
  * complete_call()            - finishes an admitted call under the budgets;
                                 cancelled / timeout / over-token discard output;
  * serialize_for_model()      - privacy serialization/redaction by input class:
                                 non-public classes are redacted unless separately
                                 authorized; credentials-class fields are NEVER
                                 serialized; secret-like content refuses the payload;
  * explain_mode_from_record() - maps an admission record to the mode the S-65
                                 validator may use ("off" or "stub" only today);
  * choices_document()         - the five-choices record (recorded defaults and
                                 unresolved markers; NOT account values).

Hard rules encoded here:
  * no network, no model calls, no child processes, no dynamic code; stdlib only;
  * the default record admits nothing and processes nothing;
  * unknown/missing spend cap, model or prompt REFUSES paid calls;
  * no provider is admitted anywhere in this module; the stub path is a labeled
    test/replay adapter and every decision says so.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path

# ---------------------------------------------------------------------------
# Versions, modes, input classes and reason codes
# ---------------------------------------------------------------------------

SCHEMA_VERSION_RECORD = "s66-admission-record-1"
SCHEMA_VERSION_DECISION = "s66-gate-decision-1"
SCHEMA_VERSION_SERIALIZATION = "s66-privacy-serialization-1"
SCHEMA_VERSION_CHOICES = "s66-choices-1"
CONTRACT_DOC = "design/S66_PRIVACY_SPEND_GATE_2026-10-04.md"
CHOICES_DOC = "design/data/S66_CHOICES_RECORD_2026-10-04.json"
ATTRIBUTION_ID = "attr-satmaps-s66-privacy-spend-20261004-sub01"

MODE_OFF = "off"
MODE_STUB = "stub"
MODE_LOCAL = "local"
MODE_REMOTE = "remote"
ADMITTED_MODES = (MODE_OFF, MODE_STUB, MODE_LOCAL, MODE_REMOTE)
# The S-65 validator admits only these; local/remote never leak into it silently.
S65_ADMITTED_MODES = (MODE_OFF, MODE_STUB)

ROLES = ("explain", "analyst")

CLASS_PUBLIC = "public"
CLASS_CAPITAL = "capital_risk_aggregates"
CLASS_POSITIONS = "positions_tradebook"
CLASS_CREDENTIALS = "credentials"
INPUT_CLASSES = (CLASS_PUBLIC, CLASS_CAPITAL, CLASS_POSITIONS, CLASS_CREDENTIALS)
# Classes that can be authorized for serialization; credentials never can.
AUTHORIZABLE_CLASSES = (CLASS_CAPITAL, CLASS_POSITIONS)

# Recorded design default (LLM_ANALYST_DESIGN_2026-10-04.md section 6: latency
# budget default 10 s; configurable; not a guarantee). Not an account value.
DEFAULT_TIMEOUT_SECONDS = 10

REASON_CODES = (
    "off",
    "schema",
    "role-not-admitted",
    "provider-admission-refused",
    "no-paid-calls",
    "local-not-admitted",
    "spend-cap-unset",
    "model-unadmitted",
    "prompt-unadmitted",
    "budget-unset",
    "over-budget",
    "quota-exceeded",
    "cancelled",
    "offline",
    "timeout",
    "over-token",
    "credentials-refused",
    "class-not-authorized",
    "secret-pattern",
    "calibration-unresolved",
)

RECORD_ALLOWED_KEYS = (
    "schema_version", "label", "mode", "model_id", "prompt_version",
    "provider_admitted", "paid_calls_authorized", "local_admitted",
    "privacy", "budgets", "flags", "calibration",
)
PRIVACY_ALLOWED_KEYS = ("allowed_input_classes", "authorizations")
BUDGET_KEYS = ("spend_cap", "timeout_seconds", "max_tokens_per_call",
               "max_calls_per_minute")
FLAG_KEYS = ("short_proposals", "numerical_confidence", "signal_suppression")
CALIBRATION_KEYS = ("status", "endpoint", "horizon", "bucket_mapping", "tolerance")
CALIBRATION_FIELDS = ("endpoint", "horizon", "bucket_mapping", "tolerance")

GATE_LIMITATIONS = (
    "Deterministic admission logic only; no provider is admitted and no call is made.",
    "The stub path is labeled test/replay tooling; its outputs are never product data.",
    "Budgets and the spend cap are recorded safety defaults, not account values.",
    "This gate records decisions; it cannot enforce a provider's own billing.",
)
SERIALIZATION_LIMITATIONS = (
    "Class-based redaction plus a bounded secret-pattern scan; not NLP or full DLP.",
    "Redacted values are dropped, never echoed; the report carries keys and reasons only.",
    "Credentials-class fields are never serialized by this gate.",
)

# Bounded secret-pattern proxies (defense in depth, not full DLP).
SECRET_PATTERNS = (
    ("api-key-prefix", r"\bsk-[A-Za-z0-9]{8,}"),
    ("aws-key", r"\bAKIA[0-9A-Z]{12,}"),
    ("bearer", r"\bBearer\s+[A-Za-z0-9._-]{8,}"),
    ("private-key", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("password-assign", r"(?i)\bpassword\s*[:=]\s*\S+"),
    ("token-assign", r"(?i)\b(?:api[_-]?key|token|secret)\s*[:=]\s*\S+"),
    ("basic-auth-url", r"(?i)\b[a-z][a-z0-9+.-]*://[^/\s:]+:[^/\s@]+@"),
)
_SECRET_COMPILED = tuple((name, re.compile(p)) for name, p in SECRET_PATTERNS)


# ---------------------------------------------------------------------------
# Canonical serialization and hashing
# ---------------------------------------------------------------------------

def canonical_json(obj) -> str:
    """Canonical JSON used for hashing and determinism checks (ASCII)."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _dcopy(x):
    return json.loads(json.dumps(x))


# ---------------------------------------------------------------------------
# The recorded safety defaults (NOT account values)
# ---------------------------------------------------------------------------

def default_budgets():
    return {
        "spend_cap": None,             # UNSET; an unknown cap refuses paid calls
        "timeout_seconds": DEFAULT_TIMEOUT_SECONDS,  # recorded design default
        "max_tokens_per_call": None,   # UNSET
        "max_calls_per_minute": None,  # UNSET (rate)
    }


def default_record():
    """The recorded safety defaults: mode OFF, no paid calls, remote public-only,
    local not admitted, no shorts, no numerical confidence, no suppression."""
    return {
        "schema_version": SCHEMA_VERSION_RECORD,
        "label": ("RECORDED SAFETY DEFAULTS - not account values; no provider "
                  "admitted; no paid calls; no secrets."),
        "mode": MODE_OFF,
        "model_id": None,          # unadmitted (explicit)
        "prompt_version": None,    # unadmitted (explicit)
        "provider_admitted": False,
        "paid_calls_authorized": False,
        "local_admitted": False,
        "privacy": {
            "allowed_input_classes": [CLASS_PUBLIC],
            "authorizations": {
                CLASS_CAPITAL: False,
                CLASS_POSITIONS: False,
                CLASS_CREDENTIALS: False,
            },
        },
        "budgets": default_budgets(),
        "flags": {
            "short_proposals": False,
            "numerical_confidence": False,
            "signal_suppression": False,
        },
        "calibration": {
            "status": "UNRESOLVED",
            "endpoint": None,
            "horizon": None,
            "bucket_mapping": None,
            "tolerance": None,
        },
    }


def derived_allowed_classes(record) -> list:
    """Allowed input classes derived from the authorizations (public + granted)."""
    auth = record["privacy"]["authorizations"]
    classes = [CLASS_PUBLIC]
    for c in AUTHORIZABLE_CLASSES:
        if auth.get(c):
            classes.append(c)
    return classes


def privacy_class(record) -> str:
    """The effective privacy class of a record: off / public-only / extended."""
    if not isinstance(record, dict) or record.get("mode") == MODE_OFF:
        return "off"
    return "extended" if len(derived_allowed_classes(record)) > 1 else "public-only"


def _budget_value_ok(v, allow_zero=False, integer=False) -> bool:
    if v is None:
        return True
    if isinstance(v, bool):
        return False
    if integer:
        return isinstance(v, int) and v > 0
    if not isinstance(v, (int, float)):
        return False
    return v >= 0 if allow_zero else v > 0


def record_schema_error(record):
    """Return None when the admission record is valid, else (code, detail)."""
    if not isinstance(record, dict):
        return ("schema", "record is not an object")
    for k in record:
        if k not in RECORD_ALLOWED_KEYS:
            return ("schema", "unknown record key %s" % k)
    for k in RECORD_ALLOWED_KEYS:
        if k not in record:
            return ("schema", "missing record key %s" % k)
    if record["schema_version"] != SCHEMA_VERSION_RECORD:
        return ("schema", "schema_version mismatch")
    if not isinstance(record["label"], str) or not record["label"]:
        return ("schema", "label must be a non-empty string")
    if record["mode"] not in ADMITTED_MODES:
        return ("schema", "mode must be one of %s" % (ADMITTED_MODES,))
    for k in ("model_id", "prompt_version"):
        v = record[k]
        if v is not None and (not isinstance(v, str) or not v or len(v) > 64):
            return ("schema", "%s must be null or a non-empty string <= 64 chars" % k)
    if record["provider_admitted"] is not False:
        return ("provider-admission-refused",
                "this gate never admits a provider; provider_admitted must be false")
    for k in ("paid_calls_authorized", "local_admitted"):
        if not isinstance(record[k], bool):
            return ("schema", "%s must be boolean" % k)
    p = record["privacy"]
    if not isinstance(p, dict):
        return ("schema", "privacy is not an object")
    for k in p:
        if k not in PRIVACY_ALLOWED_KEYS:
            return ("schema", "unknown privacy key %s" % k)
    for k in PRIVACY_ALLOWED_KEYS:
        if k not in p:
            return ("schema", "missing privacy key %s" % k)
    auth = p["authorizations"]
    if not isinstance(auth, dict):
        return ("schema", "authorizations is not an object")
    for k in auth:
        if k not in (CLASS_CAPITAL, CLASS_POSITIONS, CLASS_CREDENTIALS):
            return ("schema", "unknown authorization key %s" % k)
    for k in (CLASS_CAPITAL, CLASS_POSITIONS, CLASS_CREDENTIALS):
        if k not in auth:
            return ("schema", "missing authorization %s" % k)
        if not isinstance(auth[k], bool):
            return ("schema", "authorization %s must be boolean" % k)
    aic = p["allowed_input_classes"]
    if not isinstance(aic, list) or not all(isinstance(x, str) for x in aic):
        return ("schema", "allowed_input_classes is not a string list")
    if CLASS_CREDENTIALS in aic:
        return ("schema", "credentials can never be an allowed input class")
    expected = derived_allowed_classes(record)
    if aic != expected:
        return ("schema",
                "allowed_input_classes must equal %s (derived from authorizations)"
                % (expected,))
    b = record["budgets"]
    if not isinstance(b, dict):
        return ("schema", "budgets is not an object")
    for k in b:
        if k not in BUDGET_KEYS:
            return ("schema", "unknown budget key %s" % k)
    for k in BUDGET_KEYS:
        if k not in b:
            return ("schema", "missing budget key %s" % k)
    if not _budget_value_ok(b["spend_cap"], allow_zero=True):
        return ("schema", "spend_cap must be null or a number >= 0")
    if not _budget_value_ok(b["timeout_seconds"]):
        return ("schema", "timeout_seconds must be null or a number > 0")
    if not _budget_value_ok(b["max_tokens_per_call"], integer=True):
        return ("schema", "max_tokens_per_call must be null or an integer > 0")
    if not _budget_value_ok(b["max_calls_per_minute"], integer=True):
        return ("schema", "max_calls_per_minute must be null or an integer > 0")
    f = record["flags"]
    if not isinstance(f, dict):
        return ("schema", "flags is not an object")
    for k in f:
        if k not in FLAG_KEYS:
            return ("schema", "unknown flag %s" % k)
    for k in FLAG_KEYS:
        if k not in f:
            return ("schema", "missing flag %s" % k)
        if not isinstance(f[k], bool):
            return ("schema", "flag %s must be boolean" % k)
    c = record["calibration"]
    if not isinstance(c, dict):
        return ("schema", "calibration is not an object")
    for k in c:
        if k not in CALIBRATION_KEYS:
            return ("schema", "unknown calibration key %s" % k)
    for k in CALIBRATION_KEYS:
        if k not in c:
            return ("schema", "missing calibration key %s" % k)
    if c["status"] not in ("UNRESOLVED", "FROZEN"):
        return ("schema", "calibration status must be UNRESOLVED or FROZEN")
    if c["status"] == "FROZEN":
        for k in CALIBRATION_FIELDS:
            v = c[k]
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                return ("calibration-unresolved",
                        "FROZEN calibration requires a number for %s" % k)
    else:
        for k in CALIBRATION_FIELDS:
            if c[k] is not None:
                return ("calibration-unresolved",
                        "UNRESOLVED calibration must keep %s null (named refusal)" % k)
    return None


# ---------------------------------------------------------------------------
# Defaults helpers consulted by later nodes (no model execution here)
# ---------------------------------------------------------------------------

def model_identity(record):
    """Actual model and prompt version; unadmitted is explicit, never guessed."""
    mid = record.get("model_id") if isinstance(record, dict) else None
    pv = record.get("prompt_version") if isinstance(record, dict) else None
    mode = record.get("mode") if isinstance(record, dict) else None
    return {
        "model_id": mid if mid else "unadmitted",
        "prompt_version": pv if pv else "unadmitted",
        "admitted": bool(mid and pv and mode in (MODE_STUB, MODE_LOCAL, MODE_REMOTE)),
    }


def short_proposals_allowed(record) -> bool:
    """Recorded default: no short proposals (separate explicit authorization)."""
    if not isinstance(record, dict):
        return False
    return bool((record.get("flags") or {}).get("short_proposals", False))


def signal_suppression_allowed(record) -> bool:
    """Recorded default: no signal suppression."""
    if not isinstance(record, dict):
        return False
    return bool((record.get("flags") or {}).get("signal_suppression", False))


def numerical_confidence_allowed(record) -> bool:
    """Recorded default: no numerical confidence.

    Record-level permission only; earning a confidence number is a separate
    gate (forward ledger + frozen calibration, S-71) and is NOT provided here.
    """
    if not isinstance(record, dict):
        return False
    flags = record.get("flags") or {}
    cal = record.get("calibration") or {}
    return bool(flags.get("numerical_confidence")) and cal.get("status") == "FROZEN"


# ---------------------------------------------------------------------------
# Shared budget governor (Explain + Analyst)
# ---------------------------------------------------------------------------

class BudgetGovernor:
    """Cancellation, rate, token, timeout and spend state shared by both roles.

    All calls for Explain and Analyst go through ONE governor so a quota,
    cancellation or over-budget state refuses calls for both roles alike.
    """

    WINDOW_SECONDS = 60.0

    def __init__(self, budgets=None, clock=None):
        base = default_budgets()
        if budgets:
            for k, v in budgets.items():
                if k not in BUDGET_KEYS:
                    raise ValueError("unknown budget key %s" % k)
                base[k] = v
        self.budgets = base
        self.clock = clock if clock is not None else time.monotonic
        self.reset()

    def reset(self):
        self.spent = 0.0
        self.tokens_used = 0
        self.calls_made = 0
        self._call_times = []
        self.cancelled = False
        self.offline = False

    def cancel(self):
        self.cancelled = True

    def resume(self):
        self.cancelled = False

    def set_offline(self, flag=True):
        self.offline = bool(flag)

    def _prune(self, now):
        self._call_times = [t for t in self._call_times
                            if (now - t) < self.WINDOW_SECONDS]

    def check(self, mode, projected_spend=None):
        """Shared runtime checks. Returns (ok, reason, detail)."""
        if self.cancelled:
            return (False, "cancelled", "call cancelled by the user")
        if mode == MODE_REMOTE and self.offline:
            return (False, "offline",
                    "provider offline; the deterministic tool is unchanged")
        rate = self.budgets["max_calls_per_minute"]
        if rate is not None:
            now = self.clock()
            self._prune(now)
            if len(self._call_times) >= rate:
                return (False, "quota-exceeded",
                        "rate budget reached (%d calls per minute)" % rate)
        cap = self.budgets["spend_cap"]
        if mode == MODE_REMOTE and cap is not None:
            if self.spent >= cap:
                return (False, "over-budget", "spend at or above the cap")
            if projected_spend is not None and (self.spent + float(projected_spend)) > cap:
                return (False, "over-budget", "projected spend would exceed the cap")
        return (True, None, None)

    def note_call(self):
        self.calls_made += 1
        self._call_times.append(self.clock())

    def state(self):
        return {
            "cancelled": self.cancelled,
            "offline": self.offline,
            "calls_made": self.calls_made,
            "spent": self.spent,
            "tokens_used": self.tokens_used,
            "spend_cap": self.budgets["spend_cap"],
            "timeout_seconds": self.budgets["timeout_seconds"],
            "max_tokens_per_call": self.budgets["max_tokens_per_call"],
            "max_calls_per_minute": self.budgets["max_calls_per_minute"],
        }


def complete_call(governor, call, output=None, elapsed_seconds=None,
                  tokens=None, spend=None):
    """Finish a previously admitted call under the shared budgets.

    Cancellation and budget overruns discard the output (None): a cancelled,
    timed-out or over-token call never surfaces a result. Spend and tokens are
    still recorded when supplied - the budget truth must not depend on outcome.
    """
    result = {
        "status": "ok",
        "output": output,
        "detail": None,
        "spend_recorded": None,
        "tokens_recorded": None,
    }
    if spend is not None:
        governor.spent += float(spend)
        result["spend_recorded"] = float(spend)
    if tokens is not None:
        governor.tokens_used += int(tokens)
        result["tokens_recorded"] = int(tokens)
    if governor.cancelled:
        result["status"] = "cancelled"
        result["output"] = None
        result["detail"] = "cancelled; result discarded"
        return result
    timeout = governor.budgets["timeout_seconds"]
    if elapsed_seconds is not None and timeout is not None and elapsed_seconds > timeout:
        result["status"] = "timeout"
        result["output"] = None
        result["detail"] = "elapsed over the timeout budget"
        return result
    tmax = governor.budgets["max_tokens_per_call"]
    if tokens is not None and tmax is not None and tokens > tmax:
        result["status"] = "over-token"
        result["output"] = None
        result["detail"] = "tokens over the per-call budget"
        return result
    return result


# ---------------------------------------------------------------------------
# Admission decision
# ---------------------------------------------------------------------------

def _base_decision(role, mode):
    return {
        "schema_version": SCHEMA_VERSION_DECISION,
        "contract": CONTRACT_DOC,
        "role": role,
        "mode": mode,
        "call_class": "none",
        "status": "refused",
        "admitted": False,
        "reason": None,
        "detail": None,
        "model": None,
        "provider_admitted": False,
        "disclosure": None,
        "limits": None,
        "limitations": list(GATE_LIMITATIONS),
    }


def request_call(record, role, governor=None, projected_spend=None):
    """The admission decision for one call attempt (no call is made here).

    Refusal ladder: off -> cancelled (hard stop) -> no-paid-calls ->
    spend-cap-unset -> model-unadmitted -> prompt-unadmitted -> budget-unset ->
    runtime states (offline / quota-exceeded / over-budget).
    """
    mode = record.get("mode") if isinstance(record, dict) else None
    decision = _base_decision(role, mode)
    err = record_schema_error(record)
    if err:
        decision["reason"] = err[0]
        decision["detail"] = err[1]
        return decision
    decision["model"] = model_identity(record)
    decision["limits"] = dict(record["budgets"])
    if role not in ROLES:
        decision["reason"] = "role-not-admitted"
        decision["detail"] = "role must be one of %s" % (ROLES,)
        return decision
    if mode == MODE_OFF:
        decision["reason"] = "off"
        decision["detail"] = "assistant off (default); nothing runs"
        return decision
    if governor is not None and governor.cancelled:
        decision["reason"] = "cancelled"
        decision["detail"] = "call cancelled by the user"
        return decision

    if mode == MODE_STUB:
        if governor is not None:
            ok, reason, detail = governor.check(mode, None)
            if not ok:
                decision["reason"] = reason
                decision["detail"] = detail
                return decision
        decision.update({
            "call_class": "test-replay",
            "status": "admitted",
            "admitted": True,
            "disclosure": ("TEST/REPLAY adapter only - no provider admitted, no "
                           "network, no spend; outputs are labeled fixtures, never "
                           "product data."),
        })
        if governor is not None:
            governor.note_call()
        return decision

    if mode == MODE_LOCAL:
        if not record["local_admitted"]:
            decision["reason"] = "local-not-admitted"
            decision["detail"] = ("local model is not automatically admitted; an "
                                  "explicit local admission is required")
            return decision
        if not record["model_id"]:
            decision["reason"] = "model-unadmitted"
            decision["detail"] = "no model id recorded; unadmitted is explicit"
            return decision
        if not record["prompt_version"]:
            decision["reason"] = "prompt-unadmitted"
            decision["detail"] = "no prompt version recorded; unadmitted is explicit"
            return decision
        missing = [k for k in ("timeout_seconds", "max_tokens_per_call")
                   if record["budgets"][k] is None]
        if missing:
            decision["reason"] = "budget-unset"
            decision["detail"] = "unset budget: %s" % ", ".join(missing)
            return decision
        if governor is not None:
            ok, reason, detail = governor.check(mode, None)
            if not ok:
                decision["reason"] = reason
                decision["detail"] = detail
                return decision
        decision.update({
            "call_class": "local",
            "status": "admitted",
            "admitted": True,
            "disclosure": ("Local model class - no network provider admitted by "
                           "this gate; budgets are shared with Explain and Analyst."),
        })
        if governor is not None:
            governor.note_call()
        return decision

    # mode == MODE_REMOTE (paid class)
    if not record["paid_calls_authorized"]:
        decision["reason"] = "no-paid-calls"
        decision["detail"] = ("paid calls are not authorized (recorded default: "
                              "no paid calls)")
        return decision
    cap = record["budgets"]["spend_cap"]
    if cap is None:
        decision["reason"] = "spend-cap-unset"
        decision["detail"] = "unknown spend cap refuses paid calls"
        return decision
    if cap <= 0:
        decision["reason"] = "over-budget"
        decision["detail"] = "spend cap is zero"
        return decision
    if not record["model_id"]:
        decision["reason"] = "model-unadmitted"
        decision["detail"] = "no model id recorded; unadmitted is explicit"
        return decision
    if not record["prompt_version"]:
        decision["reason"] = "prompt-unadmitted"
        decision["detail"] = "no prompt version recorded; unadmitted is explicit"
        return decision
    missing = [k for k in ("timeout_seconds", "max_tokens_per_call",
                           "max_calls_per_minute")
               if record["budgets"][k] is None]
    if missing:
        decision["reason"] = "budget-unset"
        decision["detail"] = "unset budget: %s" % ", ".join(missing)
        return decision
    if governor is not None:
        ok, reason, detail = governor.check(mode, projected_spend)
        if not ok:
            decision["reason"] = reason
            decision["detail"] = detail
            return decision
    decision.update({
        "call_class": "paid",
        "status": "admitted",
        "admitted": True,
        "disclosure": ("Paid remote class - provider admission is a separate owner "
                       "decision; this gate does not admit a provider."),
    })
    if governor is not None:
        governor.note_call()
    return decision


def explain_mode_from_record(record):
    """The mode the S-65 Explain validator may run under this record.

    The S-65 validator admits only "off" and "stub"; local/remote never leak
    into it silently - anything that is not an explicitly recorded stub maps
    to "off". An invalid record also maps to "off".
    """
    if record_schema_error(record) is not None:
        return MODE_OFF
    return MODE_STUB if record["mode"] == MODE_STUB else MODE_OFF


# ---------------------------------------------------------------------------
# Privacy serialization / redaction
# ---------------------------------------------------------------------------

def _walk_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for x in value.values():
            yield from _walk_strings(x)
    elif isinstance(value, (list, tuple)):
        for x in value:
            yield from _walk_strings(x)


def secret_scan(value):
    """Bounded secret-pattern names matched anywhere inside a field value."""
    hits = []
    for s in _walk_strings(value):
        for name, pat in _SECRET_COMPILED:
            if pat.search(s) and name not in hits:
                hits.append(name)
    return hits


def serialize_for_model(record, payload, role="explain"):
    """Serialize a classified payload for a future model call, with redaction.

    payload: list of entries {key, class, value}. Rules:
      * public fields pass when the mode is not off;
      * non-public classes are redacted unless separately authorized;
      * credentials-class fields are NEVER serialized;
      * secret-like content in a serializable field refuses the whole payload
        (nothing is emitted) and is reported by key + pattern only - values are
        never echoed.
    """
    mode = record.get("mode") if isinstance(record, dict) else None
    result = {
        "schema_version": SCHEMA_VERSION_SERIALIZATION,
        "contract": CONTRACT_DOC,
        "role": role,
        "mode": mode,
        "status": "refused",
        "reason": None,
        "detail": None,
        "serialized": {},
        "canonical": None,
        "sha256": None,
        "redacted": [],
        "secret_hits": [],
        "counts": {"fields_in": 0, "fields_out": 0, "redacted": 0},
        "limitations": list(SERIALIZATION_LIMITATIONS),
    }
    err = record_schema_error(record)
    if err:
        result["reason"] = err[0]
        result["detail"] = err[1]
        return result
    if role not in ROLES:
        result["reason"] = "role-not-admitted"
        result["detail"] = "role must be one of %s" % (ROLES,)
        return result
    if record["mode"] == MODE_OFF:
        result["reason"] = "off"
        result["detail"] = "assistant off (default); nothing is serialized"
        return result
    if not isinstance(payload, (list, tuple)):
        result["reason"] = "schema"
        result["detail"] = "payload must be a list of field entries"
        return result
    for i, e in enumerate(payload):
        if not isinstance(e, dict) or set(e.keys()) != {"key", "class", "value"}:
            result["reason"] = "schema"
            result["detail"] = "entry %d must have exactly key/class/value" % i
            return result
        if not isinstance(e["key"], str) or not e["key"] or len(e["key"]) > 64:
            result["reason"] = "schema"
            result["detail"] = "entry %d key must be a non-empty string <= 64 chars" % i
            return result
        if e["class"] not in INPUT_CLASSES:
            result["reason"] = "schema"
            result["detail"] = "entry %d class must be one of %s" % (i, INPUT_CLASSES)
            return result
    result["counts"]["fields_in"] = len(payload)

    auth = record["privacy"]["authorizations"]
    out = {}
    redacted = []
    secret_hits = []
    for e in payload:
        cls = e["class"]
        key = e["key"]
        if cls == CLASS_CREDENTIALS:
            redacted.append({"key": key, "class": cls,
                             "reason": "credentials-refused"})
            continue
        if cls != CLASS_PUBLIC and not auth[cls]:
            redacted.append({"key": key, "class": cls,
                             "reason": "class-not-authorized"})
            continue
        hits = secret_scan(e["value"])
        if hits:
            secret_hits.append({"key": key, "patterns": hits})
            continue
        out[key] = e["value"]
    result["redacted"] = redacted
    result["secret_hits"] = secret_hits
    result["counts"]["redacted"] = len(redacted)
    if secret_hits:
        result["reason"] = "secret-pattern"
        result["detail"] = ("secret-like content found in a serializable field; "
                            "nothing was serialized")
        return result
    try:
        canonical = canonical_json(out)
    except TypeError:
        result["reason"] = "schema"
        result["detail"] = "payload is not JSON-serializable"
        return result
    result["status"] = "ready"
    result["serialized"] = out
    result["canonical"] = canonical
    result["sha256"] = sha256_hex(canonical)
    result["counts"]["fields_out"] = len(out)
    return result


# ---------------------------------------------------------------------------
# The five-choices record (recorded defaults + unresolved markers)
# ---------------------------------------------------------------------------

def choices_document():
    """The five-choices record. Recorded defaults, NOT account values."""
    return {
        "artifact": "S-66 choices record - model privacy and spending admission gate",
        "label": ("RECORDED SAFETY DEFAULTS - not account values; not a provider "
                  "admission; no secrets; no model calls."),
        "schema_version": SCHEMA_VERSION_CHOICES,
        "node": "S-66",
        "attribution_id": ATTRIBUTION_ID,
        "date": "2026-10-04",
        "authority": ("design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md "
                      "(Decision boundaries and unresolved choices)"),
        "generated_by": ("tools/s66_privacy_spend_gate.py --emit-choices "
                         "(deterministic; no model call)"),
        "note": ("This update chooses safety defaults, not missing account values. "
                 "Unresolved numerical limits stay named and refuse execution."),
        "choices": [
            {
                "id": "C1",
                "choice": "model / privacy class",
                "status": "recorded_default",
                "recorded_default": "OFF",
                "detail": ("Default OFF. No paid calls. Remote default public-only: "
                           "no capital/risk aggregates, positions/tradebook or "
                           "credentials without separate explicit authorization. "
                           "Local is not automatically admitted."),
                "unresolved": False,
                "unresolved_subitems": ["model identity (unadmitted)",
                                        "provider admission (not granted)"],
                "requires_owner_decision_to_change": True,
            },
            {
                "id": "C2",
                "choice": "down-only quantity policy",
                "status": "recorded_default",
                "recorded_default": "proposed ceiling only (down-only)",
                "detail": ("A proposed quantity is a separate down-only field "
                           "(multiplier in [0, 1] against the engine's shares): a "
                           "proposed ceiling only, never a silent engine sizing "
                           "change."),
                "unresolved": False,
                "requires_owner_decision_to_change": True,
            },
            {
                "id": "C3",
                "choice": "sell scope",
                "status": "recorded_default",
                "recorded_default": "long-only position review; no short proposals",
                "detail": ("Long-only position review by default. Short/sell ideas "
                           "require separate explicit authorization (default: no "
                           "shorts)."),
                "unresolved": False,
                "requires_owner_decision_to_change": True,
            },
            {
                "id": "C4",
                "choice": ("calibration endpoint / horizon / bucket mapping / "
                           "tolerance"),
                "status": "UNRESOLVED",
                "recorded_default": None,
                "unresolved": True,
                "unresolved_fields": {
                    "endpoint": {"value": None, "status": "UNRESOLVED",
                                 "refusal": ("calibration endpoint not decided; "
                                             "no fabricated default")},
                    "horizon": {"value": None, "status": "UNRESOLVED",
                                "refusal": ("calibration horizon not decided; "
                                            "no fabricated default")},
                    "bucket_mapping": {"value": None, "status": "UNRESOLVED",
                                       "refusal": ("confidence bucket mapping not "
                                                   "decided; no fabricated default")},
                    "tolerance": {"value": None, "status": "UNRESOLVED",
                                  "refusal": ("calibration tolerance not decided; "
                                              "no fabricated default")},
                },
                "detail": ("Named refusals only - no fabricated defaults. Until "
                           "frozen, no numerical confidence is shown or claimed."),
                "requires_owner_decision_to_change": True,
            },
            {
                "id": "C5",
                "choice": "spend cap",
                "status": "UNSET",
                "recorded_default": "UNSET",
                "unresolved": True,
                "detail": ("No explicit spend cap is authorized. An unknown cap "
                           "refuses paid calls."),
                "requires_owner_decision_to_change": True,
            },
        ],
        "safety_defaults": {
            "mode": "off",
            "paid_calls": False,
            "remote_input_classes": ["public"],
            "local_admitted": False,
            "short_proposals": False,
            "numerical_confidence": False,
            "signal_suppression": False,
            "credentials_serialization": "never",
            "budgets": {
                "spend_cap": None,
                "timeout_seconds": DEFAULT_TIMEOUT_SECONDS,
                "max_tokens_per_call": None,
                "max_calls_per_minute": None,
            },
        },
        "unresolved": [
            "spend cap value",
            "calibration endpoint",
            "calibration horizon",
            "calibration bucket mapping",
            "calibration tolerance",
            "model identity (unadmitted)",
            "provider admission (not granted)",
        ],
        "refusal_semantics": {
            "unknown_spend_cap": "refuses paid calls",
            "unknown_model_or_prompt": "refuses paid calls",
            "remote_default": ("public-only; non-public classes redacted unless "
                               "separately authorized"),
            "credentials": "never serialized by this gate",
            "calibration_unresolved": "no numerical confidence shown or claimed",
            "shorts": ("require separate explicit authorization (default: none)"),
        },
        "not_account_values": ("These are recorded safety defaults from the "
                               "addendum, not owner account, capital, risk or "
                               "budget values."),
        "timeout_default_note": ("timeout_seconds 10 is the recorded design default "
                                 "from LLM_ANALYST_DESIGN_2026-10-04.md section 6 "
                                 "(configurable; not a guarantee)."),
    }


# ---------------------------------------------------------------------------
# CLI: demo and choices record emission (test/replay fixtures, labeled)
# ---------------------------------------------------------------------------

def _emit_choices(path: Path) -> int:
    doc = choices_document()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=True) + "\n",
                    encoding="utf-8")
    print("choices record written: %s" % path)
    print("choices: %d (C1..C5); unresolved markers: %d"
          % (len(doc["choices"]), len(doc["unresolved"])))
    return 0


def _demo() -> int:
    print("S-66 privacy/spend gate demo (no model call, no network, "
          "no provider admission)")
    rec = default_record()
    d_off = request_call(rec, "explain")
    print("default record: mode=%s; explain request -> refused '%s'"
          % (rec["mode"], d_off["reason"]))
    rec_r = _dcopy(rec)
    rec_r["mode"] = MODE_REMOTE
    d_rem = request_call(rec_r, "analyst")
    print("remote defaults: analyst request -> refused '%s'" % d_rem["reason"])
    rec_s = _dcopy(rec)
    rec_s["mode"] = MODE_STUB
    d_stub = request_call(rec_s, "explain")
    print("stub path: explain request -> %s as %s; provider_admitted=%s"
          % (d_stub["status"], d_stub["call_class"], d_stub["provider_admitted"]))
    payload = [
        {"key": "session", "class": CLASS_PUBLIC, "value": "2026-10-01"},
        {"key": "close", "class": CLASS_PUBLIC, "value": 108.78},
        {"key": "open_heat", "class": CLASS_CAPITAL, "value": 4},
        {"key": "position_qty", "class": CLASS_POSITIONS, "value": 20},
        {"key": "api_token", "class": CLASS_CREDENTIALS,
         "value": "fixture-credential-never-serialized"},
    ]
    ser = serialize_for_model(rec_s, payload, role="explain")
    print("serialize (public-only): %d of %d fields serialized; redacted=%d"
          % (ser["counts"]["fields_out"], ser["counts"]["fields_in"],
             ser["counts"]["redacted"]))
    ok = (d_off["reason"] == "off"
          and d_rem["reason"] == "no-paid-calls"
          and d_stub["admitted"] and not d_stub["provider_admitted"]
          and ser["status"] == "ready"
          and ser["counts"]["fields_out"] == 2
          and ser["counts"]["redacted"] == 3)
    print("demo %s" % ("OK" if ok else "MISMATCH"))
    return 0 if ok else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="S-66 model privacy and spending admission gate "
                    "(stdlib; no model call)")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--demo", action="store_true",
                       help="run the labeled fixture demo")
    group.add_argument("--emit-choices", metavar="PATH",
                       help="write the five-choices record JSON")
    args = parser.parse_args(argv)
    if args.emit_choices:
        return _emit_choices(Path(args.emit_choices))
    return _demo()


if __name__ == "__main__":
    sys.exit(main())
