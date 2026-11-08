# RECEIPT - S-69 G7 "Analyst pack report and safety contract"

Attribution-ID: attr-satmaps-s69-analyst-pack-20261005-sub01
Node: S-69 (design/build_graph_spec_v1.json) - "G7 - Analyst pack report and safety
contract". Spec refs: design/LLM_ANALYST_DESIGN_2026-10-04.md sections 0-4,10;
consolidated spec section 6.5. Runbook:
design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md (S-69 + decision
boundaries). Ratified inputs consumed: design/data/S66_CHOICES_RECORD_2026-10-04.json
and DEC-087 (2026-10-04).
Prerequisites read: S-66 gate + choices record + receipt (privacy/spend reuse), S-65
validator conventions, S-47 sizing-refusal semantics (carried as the sizing port's
no-fallback rule).
Status: delivered - contract + module + adversarial tests + sample pack + consoles.
The node is NOT recorded by this lane; spec_loop --record is orchestrator-owned.
Date: 2026-10-05. Lane: LANE-2 contract/logic (non-build; no UI build, no model call,
no network, no provider admission, no paid call, no promotion).

## 1. What was delivered

1. Contract document: design/S69_ANALYST_PACK_SAFETY_CONTRACT_2026-10-05.md - the
   Analyst-vs-Explain separation, the hashed/dated pack format over existing
   regime/themes/indicator fields (<= 25 engine candidates + source candles,
   missing/shadow explicit), the five frozen decisions, the report schema and the
   full validator rule set with named refusals, privacy redaction by S-66 reuse, the
   no-model/no-network boundary, acceptance mapping, limitations. ASCII.
2. Module: tools/s69_analyst_pack.py - stdlib only, pure functions: build_pack /
   pack_hash / validate_pack / validate_report / safety_contract / model_call_refusal /
   serialize_pack_for_model, plus the read-only engine ports (gate steps 1-5 with the
   UI's own DEFAULT_GATES_CONFIG; computeLevels sizing core + M3 1% ADTV cap; the
   getThemeSortMetric default branch; the Moves-strip ranking key). Imports the S-66
   gate for privacy/refusal - nothing is forked.
3. Adversarial test suite: tools/test_s69_analyst_pack.py - 132 checks, PASS 132/132,
   exit 0 (sections A-J: frozen decisions vs the S-66 record; determinism + pinned
   hashes + rebuild match; pack structure negatives; sample content; report validator
   adversarial set; no-model/no-network scans; privacy redaction reuse; independent
   numeric recomputation; limits schema; build-with-limits).
4. Sample pack built from EXISTING data only: design/data/S69_SAMPLE_PACK_2026-10-05.json
   - built by tools/s69_build_sample.py from market_map_2026-10-01.html (read-only;
   sha 61EEE998...77DC3) + its own candle buffer (sha B3414168...01D6); session
   2026-10-01; 25 candidates (engine Moves rule, top 25 of 1064); 20 withheld with
   named reasons (T2T/BE, turnover floor, dump-wick close, no-plan) and 5 clean;
   120-bar charts per candidate; pack hash f2067e1c...9df38d; 673,071 bytes.
5. Console captures: views/audit/s69/s69_test_console_20261005.txt,
   s69_sample_console_20261005.txt, s69_demo_console_20261005.txt,
   s69_redstate_console_20261005.txt.
6. Red-state proof (a gate never seen failing is not yet a gate): scratch copies in
   tmp/s69_redstate/ with ONE injected defect each - (A) withheld-plan-cannot-buy
   removed -> FAIL 130/132 (E21, J5), exit 1; (B) candidate-cap check removed ->
   FAIL 131/132 (C12), exit 1; (C) generated_date excluded from the hash core ->
   FAIL 126/132 (B2/B5/B7/B9/C2/J5), exit 1. Restored copies PASS 132/132. No defect
   injection touched the repository files.
7. This receipt + one design/MODEL_WORK_LOG.jsonl row.

## 2. Contract summary (what the module enforces)

- Pack: schema satmaps.analyst-pack-1; blocks boundaries / safety_decisions / source /
  regime / themes / candidates / lab_status / risk_state / missing / evidence_index;
  pack_hash = sha256 over the canonical core (S-66 canonical form); the date stamp is
  part of the identity; tamper -> "hash-drift"; stale report -> "out_of_date".
- Candidates: the engine's own rule (setups + hist >= 15, Moves key desc), cap 25; the
  engine plan carried verbatim (status planned/withheld/no-plan; levels never
  recomputed); sizing null unless an authorized limits record is supplied (named
  missing, no fallback account values).
- Indicator stack: 20 payload slots + 5 not-built slots per candidate; status
  present/unknown/missing with reason (and unlock when missing); shadow slots carry
  their research-only source (18f gallery); unknown is never zero; null sub-fields are
  named in missing_parts.
- Five decisions frozen: C1 OFF (no paid calls; remote public-only), C2 down-only
  proposed ceiling, C3 long-only no shorts, C4 calibration UNRESOLVED with named
  refusal (confidence renders UNCALIBRATED), C5 spend cap UNSET with named refusal;
  cross-checked against the S-66 record on disk; changing any requires an owner
  decision.
- Report validator: <= 5 proposals; posture set (Cash valid; Cash + BUY conflicts);
  levels must equal the engine's exactly; size multiplier in [0, 1] and shares ==
  floor(engine shares * multiplier); risk == shares * (entry - stop); per-trade /
  daily-budget / heat / max-trades caps with an authorized limits record; withheld
  plan cannot BUY (WATCH must carry the engine reason); no shorts; no numeric
  confidence; no suppression/execution vocabulary; cites resolve; correlation > 2
  same-theme BUYs = named warning; withheld numbers are never echoed.
- Model boundary: model_call_refusal() always routes through the S-66 gate (default
  record -> refused "off"); serialize_pack_for_model() reuses S-66 redaction (public
  pack passes; risk/positions classes redacted unless authorized; credentials never;
  secret scan refuses the whole payload; values never echoed).

## 3. Test evidence (exact commands and results)

    C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s69_analyst_pack.py
    -> PASS 132/132 (exit 0)

    C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s69_build_sample.py
    -> pack written (exit 0): 25 candidates, 20 withheld, hash f2067e1c...9df38d

    C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s69_build_sample.py --check
    -> disk check MATCH (hash + canonical) (exit 0)

    C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s69_analyst_pack.py --demo
    -> demo OK (exit 0); model call refused "off"; serialize(off) refused; stub
       redacts risk_state + position_detail; modified-level and withheld-plan cases
       withheld.

Key adversarial outcomes (all pinned in the suite):
- frozen decisions: C1-C5 exact vs the S-66 record; C4 all-null with named refusals;
  C5 UNSET; off-behavior flags false (A1-A14);
- determinism: two builds byte-identical; pinned fixture hash stable; changed fact /
  changed date -> new hash; tamper -> hash-drift; committed sample == fresh rebuild
  from the artifact (B1-B10);
- pack structure: cap breach refused; shadow without source refused; missing without
  unlock refused; unknown without reason refused; unknown never zero (C7-C16);
- sample (existing data): rank-1 key recomputed by hand (99.7 x 4.0 = 398.8); five
  clean candidates exactly; withheld reasons named per case; 120-bar window
  2026-04-07..2026-10-01 matching the builder's own rmvS0 window start; no sizing
  numbers anywhere (D1-D17);
- report: modified entry/stop/target and entry-style mismatch withheld; oversize
  (multiplier > 1, shares > engine) + per-trade cap; size-mismatch; risk-mismatch;
  missing-risk without limits; heat/budget/max-trades caps; correlation warning;
  invalid citations (proposal + market read); out_of_date; hash-drift; withheld plan
  cannot BUY (WATCH needs the engine reason); SELL/SHORT refused; numeric confidence
  refused; Cash valid / Cash+BUY conflict; suppression vocabulary refused; position
  mutation refused; trigger level must be an engine level; unknown candidate; > 5
  proposals; withheld numbers never echoed (E1-E39);
- independent recomputation: engine sizing hand-math (375 sh / Rs 3000; liquidity cap
  binds at 100 sh for 0.10 Cr ADTV); gate cases (T2T, 2% band, collars, turnover, ADR,
  close range, volume conditioning; CIRCUIT_LADDER informational); theme metric hand
  math (7.7) + JS null-breadth parity; Moves key cap (H1-H11);
- no model / no network: static scans clean (both modules); module has no file I/O;
  request_call appears once (the refusal helper); default -> refused "off"; a record
  claiming provider admission refused (F1-F5);
- privacy reuse: S-66 identity checks; OFF serializes nothing; stub redacts capital +
  positions classes; explicit capital authorization serializes only that class; fake
  bearer token refuses the payload with no echo (G1-G7).

## 4. Boundary compliance

- No product build; no build_theme_matrix.py run; no staging artifact; canonical
  untouched; no graph edit; no spec_loop --record; no promotion; no node status change.
- ui/ files were READ-ONLY for this node (reads recorded): ui/js/app.js (gate engine
  evaluateStockGates + DEFAULT_GATES_CONFIG + planFor + candle-store decode +
  getThemeSortMetric), ui/js/levels.js (computeLevels sizing core), ui/js/lab.js (18f
  shadow gallery labels), ui/js/breadth_command.js (McClellan derivation note),
  ui/js/today.js (grep only). No ui/ file was written by this lane. Note: the tree
  carries concurrent orchestrator remediation edits in ui/ (mtimes after this session
  started); they are not this lane's work and were not touched. Anchor greps against
  the CURRENT ui/ files confirm every ported function/label still exists.
- Read-only inputs verified unchanged: market_map_2026-10-01.html sha256
  61EEE998...77DC3 (same before and after; only read); config/gates.json sha256
  ecae99a6ff5bd81dd3cd673fac70a15039e79c9a17c365cd31e5d2ad591297c7 read for context
  only (the gate port uses the UI's own DEFAULT_GATES_CONFIG thresholds, not this
  file) and not written.
- No model calls, no network, no provider admission, no paid calls; module static
  scanned for network/child-process/dynamic-code primitives (F1-F3, clean).
- No secrets: fixtures are obviously fake labeled strings; no credentials anywhere in
  the delivered files; the pack is public-only.
- All delivered files ASCII-only (verified).
- tmp/s69_redstate/ is scratch proof tooling, not a deliverable; it can be deleted.

## 5. Files and sha256 (UPPER hex)

- tools/s69_analyst_pack.py
  1ACC2CB4E96BC5F088E983B8DFE48ADFB67E06EE49EFA5771E2BC9B3546E2C95
- tools/s69_build_sample.py
  E5AA9010F977EA7AFB8B7A3FFF37467540069C29D6C52190D80F9B3FC9D58778
- tools/test_s69_analyst_pack.py
  9B4ED039EA115AB09F3046AA933143212DD9BBFE40A8738C7C82946D17DD0655
- design/S69_ANALYST_PACK_SAFETY_CONTRACT_2026-10-05.md
  19D6DC8E8FE17C30B6C63D998A4FABAD67E7FD8B5AB3475DEC2FE26484FB1113
- design/data/S69_SAMPLE_PACK_2026-10-05.json
  C3266036882BF72AB1859DB5BA86FA08A2FC1DEE0C679A6EAA45C4126FBEC4B6
- views/audit/s69/s69_test_console_20261005.txt
  D86D7E2E480B96A7ABE80E4DD64B900BA61CDE7EBB7F076E473BF1F1E8851676
- views/audit/s69/s69_sample_console_20261005.txt
  DFD2E3A61939D24559A05A8C406F816DAB18EFB25819B7C4F57B40DEBC308D10
- views/audit/s69/s69_demo_console_20261005.txt
  8241D1E417F9A0E5BAD6D8488AE34CF380085F57F43F063DFDC021D6D201C60F
- views/audit/s69/s69_redstate_console_20261005.txt
  2F6885EA21B7AF4491DF248A66F6907047C4E3701DB48FFBBCF735EF7D4F0EDB

(The sample pack's internal hash is f2067e1c8d21624b8b6304684a1400af0fc2632f2e4693f50e5e5c9c8d9df38d;
the pinned fixture hash in the suite is f30113ab...40c2. This receipt's own file hash is
not self-referential and is listed by the orchestrator if needed.)

## 6. Limitations and open items

- The gate/sizing/theme ports are read-only re-expressions of the UI engine for
  pack-time use; a later product-side change must be reflected here consciously
  (anchor greps recorded above).
- Free-text numbers in the report are not scanned in v1 (structured fields are the
  numeric surface).
- Correlation is a warning, not a hard refusal, in v1.
- Calibration earning remains S-71's; this node only freezes the C4 refusal and the
  UNCALIBRATED token. C4/C5 stay UNRESOLVED/UNSET until an explicit owner decision.
- The sample pack is a contract sample over the 2026-10-01 session - not product
  acceptance, not a signal, not a model input (no model is admitted).
- Orchestrator owns the node record (spec_loop --record with these evidence paths)
  and any graph note update.
