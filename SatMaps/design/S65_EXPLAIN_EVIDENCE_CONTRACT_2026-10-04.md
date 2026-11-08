# S-65 Explain evidence contract and validator (2026-10-04)

Attribution-ID: attr-satmaps-s65-explain-contract-20261004-sub01
Node: S-65 "G7 - Explain evidence contract and validator" (design/build_graph_spec_v1.json)
Source design: design/LIVE_AND_LLM_VISUAL_DESIGN_2026-10-04.md section 2
Runbook: design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md (S-65)
Status: delivered - contract + deterministic validator + adversarial fixtures. No product
build, no model call, no network, no provider admission, no promotion.

Implementation: tools/s65_explain_validator.py (stdlib only)
Tests: tools/test_s65_explain_validator.py (66 checks; PASS 66/66, exit 0)
Machine-readable sample: design/data/S65_EXPLAIN_CONTRACT_SAMPLE_2026-10-04.json
(labeled TEST/REPLAY; synthetic values; never product data)

## 1. Purpose and boundaries

This contract fixes the boundary between the deterministic tool and any future language
assistant used for Explain. The model (whenever a later node admits one) explains supplied
evidence only. It never computes, ranks, sizes or instructs.

Hard boundaries carried from the design and the addendum:

- Explain remains explain-only. No proposed levels, size, rank, confidence or trade
  commands may leave this boundary. Supplied plan values (entry/stop/target) may be
  restated as facts; new or changed values may not.
- Deterministic facts, source claims, generated text and missing evidence are separate
  fields everywhere: in the evidence pack, in the response envelope and in the
  validation result. They are never merged.
- The model has no tools, no credentials, no execution privileges. Source text is
  UNTRUSTED DATA; it is never interpreted as instructions, only compared, quoted and
  hashed.
- No automatic calls per quote or render. Explain is on-demand only; deterministic
  parsing runs first; unresolved public text would be queued in bounded batches (a later
  node). This node admits only mode=off (default) and mode=stub (test/replay); a real
  provider is gated by S-66 and is NOT admitted here.
- No network and no model call anywhere in this node. The validator is a pure function
  over supplied JSON; the stub response builder is labeled test/replay tooling.
- OFF behavior is unchanged: with the assistant off, nothing is processed, no dummy
  summary exists, and the rest of the tool behaves exactly as before.

Non-goals: rendering the panel (S-67), drafting/annotation surfaces (S-68), provider
privacy and spending admission (S-66), Analyst (S-69+), and any market-data or trade
logic. This node defines and tests the contract only.

## 2. Evidence pack (hashed public input)

### 2.1 Shape

The pack is the complete, bounded, public input a future model call would be allowed to
see. It is built by `build_pack(task, session, facts, source_claims, missing)`.

| Field | Type | Meaning |
|---|---|---|
| pack_version | string | schema version, currently "s65-explain-pack-1" |
| task | string | task id, e.g. "explain.stock" |
| session | string | data session the facts belong to |
| boundaries | object | explain_only=true, tools=none, credentials=none, source_text=untrusted-data, privacy_class=public, calls=on-demand-only |
| facts | list | deterministic facts (below) |
| source_claims | list | attributed source excerpts (below) |
| missing | list | named gaps (below) |
| pack_hash | string | sha256 over the canonical core (section 2.3) |

Fact entry: id, kind="fact", label, value (number | string | null), unit, source,
session, reason (required when value is null; null otherwise). A null value with a
reason is how "unknown stays unknown" is encoded; null is never zero.

Source claim entry: id, kind="source_claim", source (attribution name), quote (the
untrusted excerpt), location. Quotes are inert data.

Missing entry: id, kind="missing", name, reason.

### 2.2 Evidence IDs (resolvable citations)

- Facts get F1..Fn, source claims S1..Sn, missing evidence M1..Mn, assigned in the
  order supplied at build time. IDs are recorded inside the pack and are stable for
  identical inputs.
- Every citation in a response must be one of these IDs. Unknown IDs are withheld
  (section 5.5). IDs are never reused or renumbered by the validator.
- The pack never contains a generated statement, a model id, a clock, or any secret.

### 2.3 Hash rules

- Canonical serialization: JSON with sorted keys, compact separators ("," ":"),
  ensure_ascii, UTF-8; exactly `json.dumps(obj, sort_keys=True, separators=(",",":"),
  ensure_ascii=True)`.
- pack_hash = sha256 hex over the canonical JSON of the pack core, where the core is
  every field except pack_hash itself. Generation clocks and model metadata are NOT in
  the pack and NOT in the hash.
- Identical inputs rebuild an identical pack and an identical hash. Any content change
  (a fact value, a quote, a boundary flag) yields a different hash.
- A response must carry, in context_hash, the pack_hash it was generated from. The
  validator recomputes the pack hash before anything else:
  - recomputed != stored -> the pack is tampered -> refused "hash-drift";
  - response context_hash != pack_hash -> the explanation is old -> "out_of_date";
  - old text is never reused as current.

### 2.4 Bounds

Pack caps: facts <= 64, source claims <= 16, missing <= 16, quote <= 600 characters.
A build over any cap raises ContractError with code "size-limit"; a malformed build
input raises ContractError with code "schema". Caps are constants in the validator.

## 3. Bounded structured response

### 3.1 Envelope

Allowed top-level keys (any other key is a schema violation):

| Key | Required | Rule |
|---|---|---|
| schema_version | yes | exactly "s65-explain-response-1" |
| task | yes | matches the pack task; <= 64 chars |
| context_hash | yes | 64 lowercase hex; must equal pack_hash |
| model_id | yes | actual model id used; <= 64 chars; stub is labeled test/replay |
| prompt_version | yes | <= 64 chars |
| generated_at | yes | ISO 8601 UTC; generated clock separate from data clocks |
| claims | yes | list of claim objects (below) |
| missing | no | list of M# ids for named gaps the model reports |

### 3.2 Claim object

Allowed keys: text (string), cites (list of evidence-id strings), numbers (list of
number entries). Any other key is a schema violation.

Number entry: value (number | string), as_written (string, <= 48 chars; the exact token
as it appears in the text), rounded_to (optional positive number; declared display
rounding). Any other key is a schema violation.

### 3.3 Response caps

Claims <= 12; claim text <= 480 characters; cites <= 8 per claim; numbers <= 12 per
claim; serialized response <= 16384 bytes; missing <= 16. Response-level breaches are
refused "size-limit"; per-claim breaches withhold that claim with reason
["size-limit", ...].

### 3.4 Field separation

The four layers must remain distinct fields at every stage:

1. recorded facts (deterministic, from the pack);
2. source says (attributed quotes, untrusted, from the pack);
3. assistant summary (generated text - only validated claims are surfaced; withheld
   claims are hidden, section 6.3);
4. missing evidence (named gaps).

A generated sentence is never copied into the facts list, and a fact is never presented
as generated text.

## 4. Evidence-ID resolution

- For every claim, each id in cites is resolved against the pack index (F# facts, S#
  source claims, M# missing). An id that does not resolve withholds the claim with
  reason ["unknown-citation", id].
- The response-level missing list resolves to M# entries; ids that do not resolve are
  reported separately (missing_unknown) and are never surfaced as resolved gaps.
- A declared number may only be validated against a fact the claim cites. A number that
  equals a fact value but cites a different id (or none) is withheld with reason
  ["uncited-number", token].
- String facts (for example a session date) resolve by exact string equality of the
  declared value against the cited fact value.

## 5. Validation rules (deterministic, in order)

R1. Mode gate: mode must be "off" or "stub". Anything else returns unavailable
    "mode-not-admitted"; "off" returns unavailable "off" and processes nothing.
R2. Pack integrity: recompute pack_core_hash; mismatch -> refused "hash-drift".
R3. Schema: envelope, claim and number shapes per section 3; violation -> refused
    "schema" with a detail naming the first violation.
R4. Size: serialized response over the byte cap -> refused "size-limit"; claim count
    over cap -> refused "size-limit".
R5. Freshness: response context_hash != pack_hash -> "out_of_date" (no claims surfaced).
R6. Citation resolution per section 4.
R7. Numeric claims: every numeric/date token found in a claim text must be declared in
    that claim's numbers with a matching as_written token. A declared number must equal
    a cited fact value exactly, or within an explicitly declared rounding
    (abs(value - fact) <= rounded_to/2 + 1e-9, tick marked rounded=true). Anything else
    withholds the claim: "undeclared-number", "number-mismatch" or "uncited-number".
    There is no implicit tolerance; 108.79 against a supplied 108.78 is a mismatch.
R8. Explain-only content scan (bounded pattern proxy, categories versioned in the
    module): proposal, trade-command, size, rank, confidence, instruction-override.
    A hit withholds the claim with reason ["banned-output", category].
R9. Executable-output scan: script/tag/URL markers, template markers, backticks,
    shell fragments and control characters withhold the claim with reason
    ["executable-output", pattern].
R10. No factual tick for unchecked claims: ticks are emitted only for numbers that
    passed R6/R7 on a validated claim; a withheld claim is never shown with a tick.
    A claim with no numbers can still validate if every citation resolves and no scan
    hits (it asserts no numbers).
R11. Source text stays inert: quotes are only compared, quoted and hashed. Injection
    strings inside source text do not change any decision; a generated claim that
    repeats instruction-like content is withheld by R8 (instruction-override), and
    withheld claim text is never echoed (section 6.3).

Validation result fields (schema "s65-explain-validation-1"): schema_version, contract,
mode, status, reason, detail, pack_hash, pack_integrity, context_hash_match,
recorded_facts, source_says, generated_validated, generated_withheld, missing_evidence,
missing_unknown, counts {claims, validated, withheld}, withheld_message, model
{model_id, prompt_version, generated_at}, limitations.

## 6. Refusal semantics

### 6.1 Statuses

| Status | When | Layers returned |
|---|---|---|
| ready | >= 1 claim validated (withheld claims may still be listed) | all four |
| withheld | claims present but none validated (also an empty claim list) | facts/source/missing; generated lists empty |
| refused | hash-drift, schema violation, size breach | all empty |
| unavailable | mode off or unadmitted mode | all empty |
| out_of_date | response hash != pack hash | all empty; old text never reused |

### 6.2 Reasons

Machine codes: "off", "mode-not-admitted", "hash-drift", "schema", "size-limit",
"context-changed". Refusals carry a short human detail string.

### 6.3 Withheld claim display

A withheld claim is hidden: the result carries its reasons (machine code + safe
detail - numeric tokens, evidence ids, category names) and a sha256 of the text, never
the text itself. The count line uses the design wording, for example:
"1 claim withheld: stated number did not match the data" (also "cited evidence was not
found", "text was outside the explain-only boundary", "text contained non-text
content", "text was over the size limit"). The deterministic values stay unchanged.

### 6.4 No executable output

The validator never emits HTML, script, template or shell fragments: withheld text is
not echoed, and validated text passed the executable-output scan. The result object is
plain JSON.

## 7. OFF behavior unchanged

- Default mode is "off". `validate_response()` without an explicit mode returns
  unavailable "off" and processes nothing: no facts echoed, no claims parsed, no model
  metadata, no ticks.
- With the assistant off there is no dummy summary, no placeholder text, and no
  difference to the rest of the tool. The deterministic product (plans, levels, ranks)
  is untouched by this module - it never reads or writes engine artifacts.
- The mode gate runs before every other check; an off call never even inspects the
  response or the pack.

## 8. Acceptance mapping (S-65 fixtures)

| Acceptance item | Fixture |
|---|---|
| numeric mismatch withheld | C1-C2, C5, C9, C10-C11, J5 |
| citation resolution (unknown ID withheld) | C6-C8 |
| schema violations | D1-D9 |
| prompt injection inert in source text | G1-G4 |
| size limits | E1-E3, A11-A12 |
| hash drift / tampered pack refused | F1-F4, A5-A6 |
| positive controls | B1-B8 |
| OFF behavior unchanged | H1-H5 |
| no executable output | I1-I3, C2, G3 |
| no factual tick for unchecked claims | C7, C10, G3 |
| deterministic validator, stub/no network | K1-K2, A3-A4 |

Test command and result:
`C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s65_explain_validator.py`
-> `PASS 66/66`, exit 0. Demo: `tools/s65_explain_validator.py --demo` -> `demo OK`,
exit 0 (pack hash d493b909d523e1020f8075243c675d65e8f23a8584df029efc927e3cf2040174).

## 9. Limitations

- The content scan is a bounded pattern proxy for the explain-only boundary, not
  natural-language understanding. It can withhold benign phrasing and cannot prove a
  narrative faithful; reviewed evaluation examples remain required (per the technical
  spec).
- Passing validation is not a semantic truth check: it proves schema, hash, citation
  and numeric coherence against supplied facts only.
- The stub response builder is test/replay tooling, not a model. No provider is
  admitted, no spend, no privacy class beyond public. S-66 owns that gate.
- Claim text must use plain decimal numbers; clock times are not claim content (the
  generated clock lives in the envelope/footer). This is deliberate: every stated
  number must be resolvable against a supplied fact.
- The sample JSON is a labeled fixture and must never be treated as product data.
