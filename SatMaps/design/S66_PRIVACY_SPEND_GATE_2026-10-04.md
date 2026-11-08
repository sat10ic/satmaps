# S-66 Model privacy and spending admission gate (2026-10-04)

Attribution-ID: attr-satmaps-s66-privacy-spend-20261004-sub01
Node: S-66 "G7 - Model privacy and spending admission gate" (design/build_graph_spec_v1.json)
Source design: design/LIVE_AND_LLM_VISUAL_DESIGN_2026-10-04.md section 2.5;
design/LLM_ANALYST_DESIGN_2026-10-04.md section 10
Runbook: design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md (S-66 and
"Decision boundaries and unresolved choices")
Prerequisite: S-65 contract + validator (design/S65_EXPLAIN_EVIDENCE_CONTRACT_2026-10-04.md,
tools/s65_explain_validator.py)
Status: delivered - gate contract + deterministic module + adversarial fixtures.
No product build, no model call, no network, no provider admission, no purchase,
no credentials, no promotion.

Implementation: tools/s66_privacy_spend_gate.py (stdlib only)
Tests: tools/test_s66_privacy_spend_gate.py (103 checks; PASS 103/103, exit 0)
Machine-readable choices record: design/data/S66_CHOICES_RECORD_2026-10-04.json
(labeled RECORDED SAFETY DEFAULTS; not account values)

## 1. Purpose and boundaries

This gate is the single admission point for any future model use by the two
assistant roles - Explain (S-65 validator) and Analyst (S-69+). It records the
owner choices, enforces the budgets, refuses what is not explicitly authorized,
and redacts non-public input classes before anything could reach a model.

Hard boundaries carried from the design and the addendum:

- Default OFF; no paid calls. An unknown spend cap, model or prompt REFUSES paid
  calls (named reason, never a guess).
- Remote default public-only: no capital/risk aggregates, positions/tradebook or
  credentials without separate explicit authorization. Local is NOT automatically
  admitted.
- No short proposals, no numerical confidence, no signal suppression by default.
- Adapter/stub/off path may be implemented and accepted WITHOUT admitting a real
  provider; every decision discloses the distinction (section 7). No provider is
  admitted by this node.
- Budgets and refusal semantics are SHARED between Explain and Analyst through one
  governor; a quota/cancel/offline/over-budget state refuses both roles alike.
- No network, no model call, no child process, no dynamic code; stdlib only.
- Unresolved numerical limits stay named and refuse execution; no fabricated
  defaults (calibration, section 2; spend cap, section 5).

Non-goals: rendering the Explain/Analyst surfaces (S-67/S-70), the Analyst report
itself (S-69), calibration earning (S-71), live-data providers (S-63/S-64), and
any market-data or trade logic. This node defines and tests the gate only.

## 2. The five choices (recorded defaults + unresolved markers)

Recorded in design/data/S66_CHOICES_RECORD_2026-10-04.json, generated
deterministically by `tools/s66_privacy_spend_gate.py --emit-choices`. The record
is labeled: these are RECORDED SAFETY DEFAULTS from the addendum, NOT owner
account, capital, risk or budget values.

| # | Choice | Recorded default | Status |
|---|---|---|---|
| C1 | model / privacy class | OFF; no paid calls; remote public-only; local not automatically admitted | recorded_default (model identity + provider admission left unadmitted) |
| C2 | down-only quantity policy | proposed ceiling only (down-only) - never a silent engine sizing change | recorded_default |
| C3 | sell scope | long-only position review; no short proposals (shorts need separate explicit authorization) | recorded_default |
| C4 | calibration endpoint / horizon / bucket mapping / tolerance | none - UNRESOLVED, named refusals only | UNRESOLVED |
| C5 | spend cap | UNSET - an unknown cap refuses paid calls | UNSET |

Unresolved markers (top-level list in the record): spend cap value; calibration
endpoint; calibration horizon; calibration bucket mapping; calibration tolerance;
model identity (unadmitted); provider admission (not granted). Until a marker is
resolved by an owner decision, the dependent behavior refuses - no fabricated
defaults are ever substituted.

The default record encodes the same choices in code (`default_record()`); the
record schema refuses a FROZEN calibration claim whose fields are still null and
an UNRESOLVED calibration carrying a value.

## 3. Admission record (the recorded choice)

`default_record()` returns the recorded defaults; every field is schema-checked by
`record_schema_error()` before any decision is made:

- schema_version "s66-admission-record-1", label (recorded-defaults wording);
- mode: "off" | "stub" | "local" | "remote" (default "off");
- model_id / prompt_version: null means unadmitted - and unadmitted is explicit
  ("unadmitted" in every decision's model block, never a guessed id);
- provider_admitted: must be false; any record claiming true is refused
  ("provider-admission-refused" - this gate never admits a provider);
- paid_calls_authorized (default false), local_admitted (default false);
- privacy.allowed_input_classes (default ["public"]; must equal the list derived
  from the authorizations; credentials can never appear) and
  privacy.authorizations for capital_risk_aggregates / positions_tradebook /
  credentials (all default false);
- budgets: spend_cap (null = UNSET), timeout_seconds (recorded design default 10,
  configurable; not a guarantee), max_tokens_per_call (null = UNSET),
  max_calls_per_minute (null = UNSET);
- flags: short_proposals / numerical_confidence / signal_suppression (all false);
- calibration: status UNRESOLVED with null endpoint/horizon/bucket_mapping/
  tolerance (named refusals).

`privacy_class(record)` derives off / public-only / extended. Helper functions
`short_proposals_allowed`, `numerical_confidence_allowed` (requires a FROZEN
calibration and remains record-level permission only - earning a number is S-71)
and `signal_suppression_allowed` expose the defaults to later nodes.

## 4. Gate decision semantics (refusal ladder)

`request_call(record, role, governor=None, projected_spend=None)` returns a
decision object (schema "s66-gate-decision-1"): role, mode, call_class
(none / test-replay / local / paid), status, admitted, reason, detail, model
identity, provider_admitted (always false), disclosure, limits, limitations.
No call is made here.

Order of checks (first refusal wins):

1. Record schema (including the provider-admission refusal).
2. Role must be "explain" or "analyst" ("role-not-admitted").
3. Mode "off" -> refused "off"; nothing runs.
4. Cancelled governor -> refused "cancelled" (hard stop, every class).
5. Stub path -> admitted as "test-replay" (rate budget still applies).
6. Local: explicit local admission -> model -> prompt -> timeout+token budgets ->
   governor -> admitted as "local".
7. Remote (paid): paid_calls_authorized -> spend cap set (null ->
   "spend-cap-unset"; zero -> "over-budget") -> model ("model-unadmitted") ->
   prompt ("prompt-unadmitted") -> timeout+token+rate budgets ("budget-unset"
   naming the field) -> governor (cancel / offline / quota / over-budget) ->
   admitted as "paid".

Reason codes: off, schema, role-not-admitted, provider-admission-refused,
no-paid-calls, local-not-admitted, spend-cap-unset, model-unadmitted,
prompt-unadmitted, budget-unset, over-budget, quota-exceeded, cancelled,
offline, timeout, over-token, credentials-refused, class-not-authorized,
secret-pattern, calibration-unresolved.

## 5. Budgets and the shared governor (Explain + Analyst)

`BudgetGovernor` holds one shared state for both roles:

- cancellation: `cancel()` refuses every subsequent call for both roles;
  `resume()` restores admission. A call cancelled mid-flight is completed as
  "cancelled" and its output is discarded (spend/tokens still recorded - the
  budget truth must not depend on the outcome).
- rate: `max_calls_per_minute` over a 60 s rolling window; exceeding it refuses
  "quota-exceeded" for both roles (one shared pool).
- token: `max_tokens_per_call`; a completion over it is "over-token" and the
  output is discarded.
- timeout: `timeout_seconds`; a completion over it is "timeout" and the output
  is discarded.
- spend: `spend_cap` accrues via `complete_call(..., spend=...)`; at or above the
  cap the next paid call is refused "over-budget"; a projected spend that would
  exceed the cap is refused up front. Spend checks apply to the paid (remote)
  class only - the stub path is free, test/replay tooling.

The governor is injectable with a clock so window behavior is deterministic in
tests. Runtime states (offline) refuse the network (remote) class but never block
the deterministic stub path - "timeout/quota/error never blocks deterministic
dispatch" (design principle carried from S-72).

## 6. Privacy classes, serialization and redaction

`serialize_for_model(record, payload, role)` is the only path that could ever
produce model-visible input. Payload entries are {key, class, value} with class
one of public / capital_risk_aggregates / positions_tradebook / credentials.

- public fields pass when the mode is not off;
- non-public classes are dropped and reported as
  {"key", "class", "reason": "class-not-authorized"} unless separately authorized
  in the record (an explicit fixture with capital authorized does serialize);
- credentials-class fields are NEVER serialized, even if the authorization flag
  is set: {"reason": "credentials-refused"} (a separate explicit authorization
  outside this record would be required - and is not granted here);
- a bounded secret-pattern scan (api-key prefixes, AWS keys, bearer tokens,
  private-key blocks, password/token assignments, basic-auth URLs) runs over
  serializable values, including nested strings; any hit refuses the WHOLE
  payload (nothing is emitted, "secret-pattern") and is reported by key +
  pattern only;
- redacted values are never echoed: the report carries keys, classes and reasons
  only; the result never contains the dropped value;
- output: serialized map + canonical JSON + sha256 (deterministic for identical
  input); counts reconcile fields_in = fields_out + redacted;
- OFF mode serializes nothing ("off").

## 7. OFF behavior and the disabled-adapter disclosure

- Default mode OFF processes nothing: no facts, no claims, no serialization, no
  model metadata, no dummy summary; the mode gate runs first.
- The admitted paths in this node are: the OFF path and a labeled test/replay
  stub adapter. Neither admits a real provider; no network call exists anywhere
  in the module. Every decision carries provider_admitted=false and a disclosure
  string, and the stub/paid/local disclosures state the distinction explicitly
  ("no provider admitted"; "provider admission is a separate owner decision;
  this gate does not admit a provider").
- A disabled-adapter receipt is therefore complete for this node: the tested
  disabled path + stub disclosure is the acceptance artifact; no real admission
  decision is made or claimed.

## 8. S-65 integration (the gate sits on top of the validator)

- `explain_mode_from_record(record)` maps the record to the mode the S-65
  validator may run under: "stub" only when the record explicitly records stub;
  everything else (including local/remote and invalid records) maps to "off".
  Local/remote never leak into the S-65 validator silently; a later node wires a
  real adapter.
- The S-65 validator keeps its own admitted modes ("off", "stub"); the gate's
  mapped mode is always within them (tested).
- Shared controls: one BudgetGovernor instance governs both Explain and Analyst
  call attempts; quota and cancellation tests exercise both roles against the
  same instance.

## 9. Acceptance mapping (S-66 fixtures) and evidence

| Acceptance item | Fixtures |
|---|---|
| recorded defaults (OFF, no paid calls, remote public-only, local not admitted, no shorts, no numerical confidence, no suppression) | A1-A14, E1-E8 |
| missing cap / model refuses paid calls | B9-B12 |
| provider admission refused; no provider anywhere | B8, B13-B14, B17, G12 |
| cancellation / rate / token / timeout budgets | C1-C2, C7-C10, C13-C14 |
| quota / cancel / offline / over-budget | C1-C6, C7-C12 |
| shared budget controls Explain + Analyst | C16-C17, F1-F7 |
| privacy serialization/redaction (positions, capital, credentials) | D1-D5, D14 |
| secret patterns refused; no value echo | D6-D8, D15 |
| OFF behavior unchanged; nothing serialized | B1-B2, D9, F5 |
| five-choices record + unresolved markers | E1-E11 |
| negative controls (wrong types, inconsistent records, frozen claims) | G1-G11 |
| no network / child-process / dynamic code | G9 (static module scan) |

Test command and result:
`C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s66_privacy_spend_gate.py`
-> `PASS 103/103`, exit 0.
Demo: `tools/s66_privacy_spend_gate.py --demo` -> `demo OK`, exit 0.
Red-state proof (suite can fail): injected defects in scratch copies produced
7 FAILs / 1 FAIL with exit 1 respectively (module default mode changed; choices
C5 status changed); restored copies pass. Console captures:
views/audit/s66/s66_test_console_20261004.txt,
views/audit/s66/s66_demo_console_20261004.txt.

## 10. Limitations

- Deterministic admission logic only. No provider is admitted and no call is
  made anywhere in this node; a future owner decision (privacy class + spend
  cap) is required before any real provider use.
- The stub path is labeled test/replay tooling, not a model; its outputs are
  fixtures and never product data.
- The secret scan and class redaction are bounded proxies, not full DLP; values
  are dropped, never inspected for semantic content.
- Budgets are recorded safety defaults; the gate cannot enforce a provider's own
  billing. `numerical_confidence_allowed` is record-level permission only -
  earning a confidence number is S-71's forward-ledger gate and is not provided.
- The choices record is a recorded-defaults document, not account values; all
  owner values (spend cap, model identity, calibration limits) remain
  UNSET/UNRESOLVED until an explicit owner decision.
