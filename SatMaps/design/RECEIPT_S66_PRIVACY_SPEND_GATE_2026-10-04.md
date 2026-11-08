# RECEIPT - S-66 G7 "Model privacy and spending admission gate"

Attribution-ID: attr-satmaps-s66-privacy-spend-20261004-sub01
Node: S-66 (design/build_graph_spec_v1.json) - "G7 - Model privacy and spending
admission gate". Spec refs: design/LIVE_AND_LLM_VISUAL_DESIGN_2026-10-04.md
section 2.5; design/LLM_ANALYST_DESIGN_2026-10-04.md section 10. Runbook:
design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md (S-66 + "Decision
boundaries and unresolved choices").
Prerequisites read: S-65 contract + receipt (the gate sits on top of the S-65
validator; budget controls are shared between Explain and Analyst), S-65 module.
Status: delivered - child report for orchestrator audit and record. The node is
NOT recorded by this lane; spec_loop --record is orchestrator-owned.
Date: 2026-10-04. Lane: LANE-2 contract/logic (single writer; no build).

## 1. What was delivered

1. Contract document: design/S66_PRIVACY_SPEND_GATE_2026-10-04.md - the five
   choices record, admission record schema, the refusal ladder, budgets and the
   shared governor, privacy classes + redaction rules, OFF behavior and the
   disabled-adapter disclosure, S-65 integration, acceptance mapping. ASCII.
2. Gate module: tools/s66_privacy_spend_gate.py - stdlib only, pure functions;
   default_record / request_call / complete_call / BudgetGovernor /
   serialize_for_model / explain_mode_from_record / choices_document; default
   mode OFF; admitted paths are off + a labeled test/replay stub only (no
   network, no model call, no provider admission).
3. Adversarial test suite: tools/test_s66_privacy_spend_gate.py - 103 checks,
   PASS 103/103, exit 0. Covers the recorded defaults, the full refusal ladder
   (missing cap/model/prompt/budget), quota/cancel/offline/over-budget/timeout/
   token-overrun, privacy serialization/redaction (positions, capital,
   credentials, secret patterns, no value echo), the five-choices record,
   S-65 integration, negative controls, and a static module scan.
4. Machine-readable choices record: design/data/S66_CHOICES_RECORD_2026-10-04.json
   - the five choices with the addendum safety defaults and unresolved markers
   (C1 OFF; C2 down-only proposed ceiling; C3 long-only, no shorts; C4
   calibration UNRESOLVED with named refusals; C5 spend cap UNSET). Labeled
   RECORDED SAFETY DEFAULTS - explicitly not account values. Regenerable:
   `--emit-choices`; the disk file matches a fresh regeneration (E11).
5. Console captures: views/audit/s66/s66_test_console_20261004.txt,
   views/audit/s66/s66_demo_console_20261004.txt.
6. This receipt + one design/MODEL_WORK_LOG.jsonl row.

## 2. Contract summary (what the gate enforces)

- Recorded safety defaults: mode OFF, no paid calls, remote public-only (no
  capital/risk aggregates, positions/tradebook or credentials without separate
  explicit authorization), local NOT automatically admitted, no short proposals,
  no numerical confidence, no signal suppression; spend cap UNSET; token/rate
  budgets UNSET; timeout recorded design default 10 s (configurable; not a
  guarantee). Model identity unadmitted is explicit ("unadmitted", never a
  guessed id).
- Refusal ladder: schema -> role -> off -> cancelled (hard stop) ->
  no-paid-calls -> spend-cap-unset (zero cap -> over-budget) -> model-unadmitted
  -> prompt-unadmitted -> budget-unset (naming the field) -> runtime states
  (offline / quota-exceeded / over-budget). Unknown/missing cap or model REFUSES
  paid calls.
- Shared governor (Explain + Analyst): cancellation, 60 s rate window, per-call
  token budget, timeout, spend accrual/projection. Cancelled, timed-out and
  over-token completions discard the output (spend/tokens still recorded
  honestly). Quota/cancel are shared across roles; offline refuses the network
  class only and never blocks the deterministic stub path.
- Privacy serialization: class-based redaction (non-public classes dropped
  unless separately authorized), credentials-class fields NEVER serialized (even
  with the flag set), bounded secret-pattern scan (including nested strings)
  refuses the whole payload, and redacted values are never echoed - the report
  carries keys/classes/reasons only.
- Provider admission: `provider_admitted` must be false in any record; a record
  claiming admission is refused ("provider-admission-refused"). Every decision
  carries provider_admitted=false and a disclosure; the stub path is labeled
  test/replay ("no provider admitted"), the paid path states that provider
  admission is a separate owner decision.
- S-65 integration: `explain_mode_from_record` maps to "off"/"stub" only -
  local/remote never leak into the S-65 validator; default record -> the
  validator processes nothing (off), stub record -> it validates the stub
  response (ready). One governor instance serves both roles.
- Five-choices record: C1-C5 with defaults + unresolved markers; C4 refuses
  fabricated defaults (a FROZEN claim with null fields and an UNRESOLVED claim
  with a value are both refused).

## 3. Test evidence (exact commands and results)

    cd C:/Users/satta/Downloads/koreanguy/SatMaps
    C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s66_privacy_spend_gate.py
    -> PASS 103/103 (exit 0)

    C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s66_privacy_spend_gate.py --demo
    -> demo OK (exit 0)

    C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s66_privacy_spend_gate.py --emit-choices design/data/S66_CHOICES_RECORD_2026-10-04.json
    -> choices record written (exit 0); disk matches a fresh regeneration (E11)

Console captures (hashes in section 5):
views/audit/s66/s66_test_console_20261004.txt,
views/audit/s66/s66_demo_console_20261004.txt.

Red-state proof (a gate never seen failing is not yet a gate): scratch copies
with injected defects were run - (a) module default mode off -> stub produced
7 FAILs including A2/B1/D9/F5, exit 1; (b) choices C5 status UNSET -> SET
produced FAIL E11 (disk vs regeneration), exit 1; restored copies PASS 103/103.
No defect injection touched the repository files.

Key adversarial outcomes (all pinned in the suite):
- default record: explain refused "off"; remote refused "no-paid-calls"; local
  refused "local-not-admitted"; stub admitted as test-replay with the
  no-provider disclosure (A1-A14, B1-B6);
- missing cap -> "spend-cap-unset"; missing model -> "model-unadmitted"; missing
  prompt -> "prompt-unadmitted"; unset token/rate budgets -> "budget-unset"
  naming the field; zero cap -> "over-budget" (B9-B12, C5);
- quota: 4th call in-window refused; window rolls after 60 s (fake clock);
  shared pool refuses analyst after explain exhausts it (C1-C2, C16);
- cancel: mid-flight completion returns "cancelled" with output None and the
  spend still recorded; resume restores admission; shared across roles (C7-C10,
  C17);
- offline refuses remote but not the stub path; timeout and over-token discard
  output (C11-C14);
- over-budget: spend at cap refuses the next paid call; projected spend over the
  cap refused, within the cap admitted (C3-C4);
- serialization: positions/capital redacted without authorization (and
  serialized when explicitly authorized); credentials refused even with the flag
  set; a fake key in a public field refuses the whole payload with the value
  never echoed; nested bearer string caught; counts reconcile 5 in / 2 out /
  3 redacted; OFF serializes nothing (D1-D17);
- five-choices record: C4 all-null with named refusals; C5 UNSET; unresolved
  markers listed; deterministic; disk match (E1-E11);
- S-65 integration: default gate -> validator unavailable "off"; stub gate ->
  validator ready; mapped modes always within the validator's admitted set
  (F1-F7);
- negative controls: truthy-string authorizations/budgets/flags refused;
  inconsistent allowed-class lists refused; credentials can never be an allowed
  class; frozen-calibration claims refused; static module scan clean (G1-G12).

## 4. Boundary compliance

- No product build; ui/, views/staging/, build_theme_matrix.py untouched.
- config/gates.json, design/data/EDGE_TABLE_V2_*.json, tools/trade_sim.py not
  read or written (read-only per brief; sha256 verified unchanged, section 6).
- No graph edit; no spec_loop --record; no promotion; no canonical artifact
  change; no node status change.
- No model calls, no network, no provider admission, no purchase; module
  static-scanned for network/child-process/dynamic-code primitives (G9, clean).
- No secrets: test fixtures are obviously fake labeled strings; the choices
  record carries no account values; no credentials anywhere in the delivered
  files.
- All delivered files ASCII-only.

## 5. Files and sha256 (UPPER hex)

- tools/s66_privacy_spend_gate.py
  6AE2E37C7068680F6107DC28435D252EB9DA0AFDCCDE2E9EC044E3B65609DA6C
- tools/test_s66_privacy_spend_gate.py
  80804A708B0FC17A71DCA5ADE1B8B1A8A99A446C023590541756AFC98C4F8136
- design/S66_PRIVACY_SPEND_GATE_2026-10-04.md
  C2A4D408B1AD03798F537A30EBF6D71441CD64F44754D034F54D8A9D2B80B0CA
- design/data/S66_CHOICES_RECORD_2026-10-04.json
  A4A42E42CE9146B0C602DFC6567B894939788D8D8C41B7B17A6BF841C927DCA4
- views/audit/s66/s66_test_console_20261004.txt
  8712E526EE3BBF9B748AC99F78D0EDA550CF877990F10643CB2B51F0F8E1FA1F
- views/audit/s66/s66_demo_console_20261004.txt
  5645E7A7733209769AC68F1DA75F1EE51168938C1D62A4CB1E6311DEEF2DEACF

## 6. Limitations and open items

- Disabled-adapter disclosure: this node admits the OFF path and a labeled
  test/replay stub only. No real provider or model is admitted; no network call
  exists. A passing gate decision for the stub/paid FIXTURES is not a provider
  admission, and no spend occurred anywhere.
- The recorded defaults are not account values: spend cap, model identity and
  the calibration limits remain UNSET/UNRESOLVED until an explicit owner
  decision. Calibration earning is S-71's forward-ledger gate, not provided here.
- The secret scan and class redaction are bounded proxies, not full DLP.
- Budgets are enforced by this gate's own accounting; it cannot enforce a
  provider's billing.
- Read-only inputs verified unchanged: config/gates.json, tools/trade_sim.py,
  design/data/EDGE_TABLE_V2_*.json (sha256 pre/post identical).
- Orchestrator owns the node record (spec_loop --record with these evidence
  paths), the graph note update and the owner-gate adjudication (the five-choices
  record prepared here awaits the orchestrator's DEC entry).
