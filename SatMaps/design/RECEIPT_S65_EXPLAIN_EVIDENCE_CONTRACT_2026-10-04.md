# RECEIPT - S-65 G7 "Explain evidence contract and validator"

Attribution-ID: attr-satmaps-s65-explain-contract-20261004-sub01
Node: S-65 (design/build_graph_spec_v1.json) - "G7 - Explain evidence contract and
validator". Spec ref: design/LIVE_AND_LLM_VISUAL_DESIGN_2026-10-04.md section 2;
runbook: design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md (S-65).
Prerequisites read: S-46 receipt (source/copy discipline) and S-35 receipt (freshness,
hash-protected canonical state).
Status: delivered - child report for orchestrator audit and record. The node is NOT
recorded by this lane; spec_loop --record is orchestrator-owned.
Date: 2026-10-04. Lane: LANE-2 contract/validator (single writer; no build).

## 1. What was delivered

1. Contract document: design/S65_EXPLAIN_EVIDENCE_CONTRACT_2026-10-04.md - hashed
   public evidence pack, bounded structured response, evidence-ID resolution, the
   ordered validation rules, refusal semantics and OFF behavior. ASCII.
2. Validator + stub builder: tools/s65_explain_validator.py - stdlib only, pure
   functions; build_pack / build_stub_response / validate_response; default mode OFF;
   admitted modes off + stub only (no network, no model call, no provider admission).
3. Adversarial test suite: tools/test_s65_explain_validator.py - 66 checks,
   PASS 66/66, exit 0. Covers numeric mismatch, undeclared/uncited numbers, unknown
   citations, schema violations, size limits (claim, count, bytes, pack caps),
   prompt-injection strings in source text, hash drift and staleness, executable
   output, OFF/mode gate, sample consistency, determinism, and a static module scan
   for network/child-process/dynamic-code primitives.
4. Machine-readable sample: design/data/S65_EXPLAIN_CONTRACT_SAMPLE_2026-10-04.json -
   labeled "TEST/REPLAY SAMPLE - illustrative fixture only; not product data; no
   secrets; values are synthetic". Regenerable: `--emit-sample`. Its example pack hash
   recomputes exactly and its valid/withheld examples validate as documented (J1-J5).
5. Console captures: views/audit/s65/s65_test_console_20261004.txt,
   views/audit/s65/s65_demo_console_20261004.txt.
6. This receipt + one design/MODEL_WORK_LOG.jsonl row.

## 2. Contract summary (what the validator enforces)

- Evidence pack: facts F1..Fn, source claims S1..Sn, missing evidence M1..Mn assigned
  in supplied order; canonical JSON (sorted keys, compact, ASCII) sha256 over the core;
  pack_hash excludes itself; identical inputs rebuild identically; any content change
  yields a new hash.
- Bounded response: fixed envelope (schema_version, task, context_hash, model_id,
  prompt_version, generated_at, claims, missing); claims carry text/cites/numbers;
  strict caps (12 claims, 480 chars, 8 cites, 12 numbers, 16384 bytes, 600-char
  quotes, 64 facts, 16 sources, 16 missing).
- Four separate layers everywhere: recorded facts / source says / generated summary /
  missing evidence. Never merged.
- Validation order: mode gate -> pack integrity -> schema -> size -> freshness ->
  citations -> numbers -> content scans. Numeric claims must equal a cited supplied
  fact exactly, or within an explicitly declared rounding; every numeric/date token in
  the text must be declared; unknown citations withheld; ticks only on validated
  claims ("no factual tick for unchecked claims").
- Explain-only content scan (proposal, trade-command, size, rank, confidence,
  instruction-override) and executable-output scan (script/tag/URL/template/backtick/
  shell/control chars); hits withhold the claim.
- Refusal semantics: ready / withheld / refused (hash-drift, schema, size-limit) /
  unavailable (off, mode-not-admitted) / out_of_date (context-changed). Withheld claims
  are hidden - reasons + text sha256 only, never the text. Wording matches the design:
  "1 claim withheld: stated number did not match the data".
- OFF unchanged: default mode off processes nothing (no facts echoed, no claims, no
  model metadata, no ticks, no dummy summary); the mode gate runs before all checks.
- Source text is inert: quotes are only compared, quoted and hashed; injection strings
  in source text change no decision, and a generated claim repeating instruction-like
  content is withheld.

## 3. Test evidence (exact commands and results)

    cd C:/Users/satta/Downloads/koreanguy/SatMaps
    C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s65_explain_validator.py
    -> PASS 66/66 (exit 0)

    C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s65_explain_validator.py --demo
    -> demo OK (exit 0); pack hash d493b909d523e1020f8075243c675d65e8f23a8584df029efc927e3cf2040174

    C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s65_explain_validator.py --emit-sample design/data/S65_EXPLAIN_CONTRACT_SAMPLE_2026-10-04.json
    -> sample written (exit 0)

Console captures (hashes in section 5): views/audit/s65/s65_test_console_20261004.txt,
views/audit/s65/s65_demo_console_20261004.txt.

Key adversarial outcomes (all pinned in the suite):
- fabricated number 999.99 -> claim withheld ["number-mismatch","999.99"], text hidden,
  message "1 claim withheld: stated number did not match the data";
- undeclared 4242.42 -> withheld; number matching an uncited fact -> withheld;
- unknown citation F99 -> withheld; no ticks on any withheld claim;
- tampered pack -> refused "hash-drift" before processing; stale response -> out_of_date
  and old text never surfaced;
- injection strings in source quotes stay in source_says only; an instruction-following
  generated claim is withheld across instruction-override/trade-command/size;
- <script> and backtick payloads withheld; no executable string echoed;
- OFF default returns unavailable "off" with nothing processed; unadmitted mode
  refused; size caps enforced at claim, count, byte and pack-build level.

## 4. Boundary compliance

- No product build; ui/, views/staging/, build_theme_matrix.py untouched.
- config/gates.json, design/data/EDGE_TABLE_V2_*.json, tools/trade_sim.py not read or
  written by this lane (read-only per brief; untouched).
- No graph edit; no spec_loop --record; no promotion; no canonical artifact change.
- No model calls, no network, no provider admission; validator module static-scanned
  for network/child-process/dynamic-code primitives (K2, clean).
- No secrets: sample values are synthetic fixtures, labeled TEST/REPLAY; no credentials
  anywhere in the delivered files.

## 5. Files and sha256 (UPPER hex)

- tools/s65_explain_validator.py
  727F7651F1584E79CEA788CA5972FDCA3A0CCB5CFF5A840A9832648643580D51
- tools/test_s65_explain_validator.py
  3BB02CDC694A151AE3A7F6E650F21FE0526BE37D5EEFA4A6F186D1CFCFABE2DF
- design/S65_EXPLAIN_EVIDENCE_CONTRACT_2026-10-04.md
  AB84A04D33A1A720339A01FEB52BAD6A95049D2E356548F0367DD1F309387E45
- design/data/S65_EXPLAIN_CONTRACT_SAMPLE_2026-10-04.json
  584D247948A87EE50ECD1BE6781A8B53DEB429C57CDE606C98F61E19C815F328
- views/audit/s65/s65_test_console_20261004.txt
  7F6CA56113DE4AC897C1E33E30CF6EB3104AA108B5F831610244A7FFDC1A24EA
- views/audit/s65/s65_demo_console_20261004.txt
  6315F58A2FA8AC74CEF166D522799F2ED7C5E3ED09BBB0C8E10B7CBA12BF8C0F

All six files verified ASCII-only.

## 6. Limitations and open items

- Stub mode only: no real provider or model is admitted by this node; S-66 owns the
  privacy/spending admission gate. A passing validation is not a semantic truth check.
- The content scan is a bounded pattern proxy for the explain-only boundary, not
  natural-language understanding; it can withhold benign phrasing.
- The sample JSON is a labeled fixture and must never be treated as product data.
- Orchestrator owns the node record (spec_loop --record with these evidence paths),
  the graph note update and any acceptance beyond this lane's scope.
