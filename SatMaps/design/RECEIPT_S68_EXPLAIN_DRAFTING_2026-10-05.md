# Receipt — S-68 Explain drafting and annotation surfaces (2026-10-05)

Node: S-68 (G7 — Explain drafting and annotation surfaces). owner_gate: false.
deps: S-67 + S-38 + S-55 (satisfied). Spec refs:
`design/LIVE_AND_LLM_VISUAL_DESIGN_2026-10-04.md` §2.2; guide §8 / screens 25b–25d;
runbook `design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md` §S-68.

This node REUSES the S-67 explain module (`ui/js/explain.js`) and its service
tooling (`tools/s67_explain_service.py`), the S-65 evidence contract + validator
(`tools/s65_explain_validator.py`), the S-66 privacy/spend gate
(`tools/s66_privacy_spend_gate.py`), the S-38 deterministic evaluator
(`ui/js/screener_eval.js`) and the S-60 data-needed component (`ui/js/needed.js`)
— none is forked. The 2026-10-04/05 orchestrator remediation sources were re-read
fresh and preserved (remediation guards re-checked in both protection snapshots;
the remediation files this node does not touch stayed byte-identical). Design
renders are not product acceptance. No provider or model is admitted anywhere;
every explain document in `tools/s68_surface_docs.json` is a LABELED test/replay
fixture and nothing becomes product data.

Attribution-ID: attr-satmaps-s68-explain-drafting-20261005-sub01

## 1. Delivered

- `ui/js/explain.js` (MOD — S-67 module extended, never forked; version
  `s68-1.0`; sha256 828477744cff0dfb053d6cf3835115c5de8f06952efa675be1c51fdf5a8d2e00) —
  the ONE inline assistant module now serves EVERY disclosure surface through ONE
  service instance: the stock drawer (S-67 behaviour kept), the theme drawer, IPO
  detail, EP event detail, the Record screen and the Lab result panel. Each surface
  carries its own entry point + host but the same four-row rendering, the same
  refusal states and the same resolve pipeline (`requestDoc` — the one helper with
  the S-66 recorded-default OFF fallback); each request names its task
  (`explain.stock/.theme/.ipo/.ep/.record/.lab`). New API: `renderFor / mount /
  openFor / closeFor / toggleFor / stateFor / requestDoc / renderAnnotation /
  annotationState / reasonWords`; the S-67 API surface is unchanged (its 83-check
  suite passes end-to-end on the extended module — §3). The module also owns the
  EP candidate-catalyst annotation block (screen 25c): quoted provenance (source
  chip + quote + location, text only), the proposed label + direction, the
  UNREVIEWED stamp and the Accept / Reject / Unknown review recorded in-session
  only; nothing is used anywhere before review, and a withheld proposal never
  shows its label.
- `ui/js/screener_draft.js` (NEW; `window.SATMapsScreenerDraft`; sha256
  72bfc54d27b557668007eb3d6e9cc4d19d9d4bbbc593c3c8ae4c1b3b6e388703) — the
  Screener draft (screen 25b): a "Draft a rule" entry through the SAME assistant
  service (the OFF path says so; the manual builder works with the assistant off)
  and an EDITABLE controlled-catalogue field·operator·value tree. Every chip is
  checked by the module's own deterministic catalogue validator (green check / red
  cross with a plain reason); unsupported field / operator / value are refused
  with named reasons. `Accept` is disabled until every chip passes; Accept compiles
  the tree and runs `window.SATMAPS_SCREENER_EVAL.evaluate(tree, rows)` — the S-38
  deterministic evaluator over the market map universe. There is exactly ONE
  `evaluate()` call site (accept()), and no evaluation happens before Accept: the
  model proposes chips (rendered hatched + `Unreviewed`, non-actionable), never a
  scan. Missing data renders the S-60 Data-needed graphic from the panel's own
  flags ("Scan not run"). Catalogue fields are REAL payload columns with units and
  recorded ranges (rs63Pctile, rvol20, atrp20, adr20, c, c63, adtvCr, distHi) —
  asserted ≥ 50% numeric coverage in the built artifact.
- `ui/html/shell.html` (MOD; sha256 5129a3705d3ee8d8b8fa558f99f17966aebe096aeee6b30cef158ab0e824f435) —
  theme drawer `Explain` entry (`#td-explain-open` → `#td-explain-panel`) and
  Record `Explain this day` entry (`#tr-explain-open` → `#tr-explain-panel`); the
  stock drawer entry is untouched. Remediation fix-strings preserved.
- `ui/js/app.js` (MOD; sha256 e624a29ee14a35a48cf9ec315e8bd1cbade16b75892a4f63b99831fbd2a9ded9) —
  `openThemeDrawer` resets the theme disclosure to idle for the opened theme;
  `renderTrackRecord` resets the Record disclosure for the selected day (both
  optional-by-construction; the S-67 stock reset is unchanged).
- `ui/js/lab.js` (MOD; sha256 7cff90de5f86b731cb273cd2c01309a62fea52934c9a29fd87b6a4d99f3532df) —
  the IPO detail's `Summarise evidence`, the EP event's `Summarise evidence` and
  the Lab result's `Explain this result` slots mount through the SAME module
  (`labExplainSlot`); the EP detail renders the candidate catalyst annotation and
  the cause checklist now reads the RECORDED review
  (`epCauseChecklistModel(row, epReviewState(row))`) — only an Accept with a dated
  primary source can promote the filing row to Known, and nothing changes before
  review. The 25c review rule is visible in the checklist caption.
- `ui/js/explore.js` (MOD; sha256 68d6d8e99d024c432a2c0b905c026f2f663f91d8e1108af5a38758374ddcc323) —
  the Ctrl-K palette offers `Explain <symbol>` for the matched symbol (drawer +
  inline panel; no free-form chat), and the Screener screen mounts the draft
  surface after the preset card.
- `ui/css/explain.css` (MOD; sha256 ec26428c966bf5b05c39cc83dc44ee0493d603e52d73e88916bca63e90955e6b) —
  the S-68 styles: multi-surface hosts, the `exp-ann*` annotation family
  (UNREVIEWED stamp, review buttons, hatched refusal) and the `sd-*` draft family
  (chips, catalogue, results, Accepted stamp). Every text tier ≥ 9.5px.
- `build_theme_matrix.py` (MOD; sha256 049a60c13e1d75c5e0d57d7ea5fb2fc3081eb8417a0658e4ba5b2aba330b8c1a) —
  embeds `screener_draft.js` after `screener.js` (optional by construction).
- `tools/s68_explain_surfaces.py` (NEW; sha256 05bccfd0a03517ae77efe8c269e3a166e814b16095a4ff39cba4e48790dc5089) +
  `tools/s68_surface_docs.json` (NEW; sha256 743d726363c1a7c9444a943747ab124111b44b70f2cc75918a1f184565188dc7) —
  the labeled per-surface documents, built by running the REAL S-65 validator +
  S-66 gate over the staging artifact's payload (S-67 service helpers imported,
  never copied): 6 surfaces + lab-withheld + annotation + annotation-withheld +
  draft + draft-withheld + off (12 documents).
- `tools/test_s68_explain_ui.cjs` (NEW; sha256 719026778ff59998f4e2816c703538497c9db55c77f8d0abb9db526036200c73) — the stub-DOM suite (99 checks).
- `tools/test_s68_explain_surfaces.py` (NEW; sha256 5725da49ac4c9a8e78e75792fe0c2be6ad7131aed7a499ea60e93680190315dd) — the fixture/contract suite (42 checks).
- `tools/s68_cold_review.cjs` (NEW; sha256 c3e8dae5a9f865871990862267de9ed206ad35b34b3a1a31265b425a0ea39985) — the cold desktop review (35 checks, 25 shots).
- `tools/s68_protection_check.py` / `tools/s68_protection_compare.py` (NEW) — protection snapshots + verdict.
- `tools/s68_layout_probe.cjs` (NEW; the one-off DOM probe that refuted the vision read on the draft screenshot — §5).
- `tools/test_s67_explain_ui.cjs` (MOD — ONE recorded line; sha256 15701e133ee53ad27227d1752dbcdd7910102667014415fcbefa9b71fc76ed63) —
  the S-67 version pin now accepts the S-68 extension (`s67-1.0` or `s68-1.0`);
  the rest of the suite is untouched and passes end-to-end on the extended module.
- Staging builds (unique names, `--no-history --no-persist`):
  - `views/staging/s68_explain_drafting_20261005_hermes_sub01.html` (sha256
    847e812e95f207b6eb5370dd355119b5887f43360d5067c06856cc5ee55c74b8; 42,013,040 B;
    BUILD_EXIT=0) — first build; the cold review found ONE real-browser-only defect
    (the draft's soft repaint walked a stub-only `.parent` property, so a typed
    value did not refresh the Accept button — §5 F1);
  - `views/staging/s68_explain_drafting_20261005_hermes_sub02.html` (sha256
    55a7238fb53d61c18b6550cbe017920d6e30d373222d9b12d07f43ec7f29ec7e; 42,013,168 B;
    BUILD_EXIT=0) — **the delivered build** (the `.parentNode` fix rides it; verified
    in-artifact). All suites + the cold review in §3/§4 ran against this artifact.
    Build consoles: `views/audit/s68/s68_build_console_sub01_20261005.txt`,
    `s68_build_console_sub02_20261005.txt`.

## 2. Acceptance mapping

| Acceptance | Where it is proven |
|---|---|
| Stock/Theme/IPO/EP/Record/Lab disclosures + Ctrl-K wired to the SAME service (no forks) | `tools/test_s68_explain_ui.cjs` §2–3 (one service answers all six surfaces; each request names its task; per-surface documents render through the same pipeline) + cold review pass 1 (every entry point opens the OFF refusal through the module) + pass 2 (each surface renders its own document) + the Ctrl-K keyboard path |
| Screener draft = editable controlled-catalogue tree; explicit Accept then deterministic evaluator, never a model scan | suite §7–8 (unsupported field/operator/value refusals with reasons; edit re-validation; Accept gating; Accept → evaluate() equal to a direct call; ONE evaluate() call site; no evaluation before accept) + cold review (proposal → edit → Accept with real payload counts equal to a direct call) |
| EP catalyst suggestion: quoted provenance, UNREVIEWED Accept/Reject/Unknown, no use before review | suite §6 (quote + location + label + stamp; review transitions; withheld never shows the label) + cold review (checklist unchanged before review and on Reject; Accept records the dated review; a synthetic Needed row is promoted to Known only by a dated Accept) |
| Lab explanation cannot promote NOT SAFE or invent outcomes | suite §4 (misstated number withheld; count line only; verdict fact stays) + fixture suite (withheld text never leaves the validator; verdict fact conservation) + cold review pass 2 |
| Copy standard | suite §0/§5 (no handles/schema tokens/raw reason codes in visible text; ≥ 9.5px CSS floor) + cold review readability (min 11px) + overflow checks |
| Preview parity (25b–25d) | paired captures at the same viewports (§4); the product screens read as the artboards (DOM probe + vision) |

## 3. Test commands and results

```
python tools/s68_explain_surfaces.py --artifact views/staging/s68_explain_drafting_20261005_hermes_sub02.html --out tools/s68_surface_docs.json
python tools/test_s68_explain_surfaces.py     -> 42 passed, 0 failed (exit 0)
node   tools/test_s68_explain_ui.cjs          -> 99 passed, 0 failed (exit 0)
node   tools/test_s67_explain_ui.cjs          -> 83 passed, 0 failed (S-67 suite on the extended module)
node   tools/s68_cold_review.cjs <sub02> <fixtures> -> 35/35 checks PASS; 25 shots; 0 console errors; 0 page errors; 0 remote requests
python tools/s68_protection_check.py before|after + compare -> OK (must_not_change moved: NONE; canonical byte-identical 61eee998…; remediation guards present; orchestrator-managed graph spec unmoved in this window)
```

Consoles/reports: `views/audit/s68/` — `s68_ui_test_console_20261005.txt`,
`s68_fixtures_test_console_20261005.txt`, `s68_s67suite_console_20261005.txt`,
`s68_cold_review_console_20261005.txt`, `s68_cold_review_report.json`,
`s68_fixtures_console_20261005.txt`, `s68_layout_probe_console_20261005.txt`,
`protection_*.json`, `s68_protection_*_console.txt`.

## 4. Parity evidence (paired, same viewport)

Product (sub02, labeled fixtures) vs reference `previews/newsprint_live_llm.html`
(#ab-25b / #ab-25c / #ab-25d):

- **25b — Screener draft:** `s68_product_draft_proposed_1600.png` /
  `_1280.png` / `s68_product_draft_accepted_fixture_1600.png` /
  `s68_product_draft_accepted_1600.png` vs `s68_reference_25b_1600.png` /
  `_1280.png` — the same composition: "Draft a rule" input + button; the editable
  rule tree of chips with green checks and one red-crossed chip + its reason;
  the `Unreviewed` stamp; the disabled/enabled Accept with its caption; the
  controlled-catalogue card (allowed fields + operators); the Data-needed block
  with the requirement bar and "Scan not run". Deliberate differences
  (documented): the catalogue uses the REAL payload field names with units
  (rs63Pctile, rvol20, atrp20 …) instead of the artboard's illustrative dummy
  names; chips are inline-editable (selects + value inputs) where the artboard
  shows static chips with Edit/Remove.
- **25c — EP catalyst annotation:** `s68_product_ep_annotation_1600.png` /
  `_rejected_1600.png` / `_accepted_1600.png` / `_1280.png` vs
  `s68_reference_25c_1600.png` / `_1280.png` — the same block: dark header bar
  "Candidate catalyst annotation · proposed by the assistant" + the `UNREVIEWED`
  stamp; the quoted filing excerpt with its source chip and dated location; the
  `label: …` / `direction: not stated` chips; the Accept / Reject / Unknown
  buttons with the "Nothing is used anywhere until you review it" caption; the
  cause checklist beside it with Known/Unknown/Needed. Deliberate differences:
  the event data and the quote are real payload/fixture values (the artboard's
  Case A is a dummy); no schematic timeline strip inside the annotation block
  (the EP strip already lives above the detail from S-62).
- **25d — Lab explain:** `s68_product_lab_ready_1600.png` / `_1280.png` /
  `s68_product_lab_result_1280.png` vs `s68_reference_25d_1600.png` / `_1280.png`
  — the same panel: four ordered rows; `Verdict (set by the gate) NOT SAFE` as a
  recorded fact; the hatched generated block with the `GENERATED TEXT` stamp and
  cited fact chips; the missing-evidence chips; the footer with session / hash /
  actual model / generated clock. Deliberate differences: the frozen numbers are
  the real self-check payload (no era split exists in this payload — it is named
  as missing evidence, exactly as the design requires); no `Public data only`
  badge in stub mode (S-67 precedent: a remote-mode claim with no remote call).

OFF-state captures: `s68_product_{record,lab,ipo,ep}_off_1600.png` +
`s68_product_ctrlk_off_1600.png` — the same refusal block ("Explanation
unavailable · the tool is unchanged", the reason line, the four reason chips with
Off active, Try again) rendered by every surface.

## 5. Fix cycle (issue → fix → after)

1. **F1 — real-browser-only defect, caught by the cold review:** the draft's
   live chip repaint walked `node.parent`, a property only the stub DOM sets;
   in a real browser a typed value left the Accept button stale. Fixed in
   `ui/js/screener_draft.js` (`parentNode || parent`); the stub now also sets
   `parentNode` so this class of bug is covered by the suite. Re-verified on
   sub02: the cold review's edit → Accept flow passes with real counts.
2. **F2 — cold-review harness:** the 1280 pass left the stock drawer overlaying
   the page before navigating to the Screener (click intercepted). The review now
   closes the drawer first. Test-only; no product change.
3. **F3 — cold-review harness:** the IPO detail lives in its own tab; the review
   now activates the detail tab after selecting a row (and the screener tab
   before selecting). Test-only; no product change.
4. **F4 — cold-review guard list:** `window.SatMapsNeeded` typo corrected to the
   module's real name `window.SATMapsNeeded`. Test-only; no product change.
5. **F5 — vision vs mechanical evidence:** the vision pass on
   `s68_product_draft_proposed_1600.png` claimed an "UNREVIEWED" overlap and
   clipped operator chips. A DOM probe (`tools/s68_layout_probe.cjs` →
   `s68_layout_probe_console_20261005.txt`) refuted both: the two header elements'
   bounding rects are disjoint (343+8px gap), zero of 13 chips are clipped
   (scrollHeight == clientHeight), and the catalogue sat below the fold in the
   viewport shot (a capture boundary, not a CSS defect). The mechanical evidence
   is recorded; no product change.

## 6. Build + conservation

```
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe build_theme_matrix.py \
  --file ../data/bhavcopy/sec_bhavdata_full_02102026.csv \
  --out views/staging/s68_explain_drafting_20261005_hermes_sub02.html \
  --no-history --no-persist
```

Frozen input sha256 `a59ef1a612abd664c4d002b2819c8e4e6764ad6bb8923764b3070bed2d10e336`
verified before both builds (session 2026-10-01). Canonical
`market_map_2026-10-01.html` byte-identical
`61eee99843986e9524f34eaf9bae91e32032e4d59371e552dab25e2bd9977dc3` (checked in the
protection snapshots; the compare asserts the expected value). Protection verdict
`views/audit/s68/protection_verdict.json`: **OK** — `must_not_change_moved: []`
(32 protected files incl. `ui/js/screener.js`, `ui/js/screener_eval.js`,
`ui/js/needed.js`, the S-65/S-66/S-67 service tools and the identity/track-record
data), `remediation_guards_missing: []` (the remediation fix-strings present in
every touched file), `orchestrator_managed_moved: []` (the graph spec did not move
during this window), history store untouched. The fixtures regenerated from the
staging artifact are byte-identical to the canonical-payload dev copy (same
session; determinism asserted by the fixture suite).

## 7. Limitations / open items

- No provider or model is admitted: the real artifact renders the S-66
  recorded-default OFF refusal on every surface and every explain document is a
  LABELED test/replay fixture built through the real validator/gate — nothing
  becomes product data. No paid calls, no purchase, no credentials.
- The fixture documents are task-keyed: the cold review's row selection renders
  the labeled fixture for that task regardless of which theme/IPO row is selected
  (documented; the product OFF path is the real product behaviour).
- The screener draft evaluates over the market map universe (this build's rows)
  and the panel says exactly what it evaluated; the admitted futures-candle scan
  remains unavailable (the S-38 preset is unchanged and still honest).
- The annotation review record is session-only (in-memory) and is not written to
  the event record — stated in the UI.
- The out-of-date and other refusal states follow the S-65/S-66 contracts
  unchanged (S-67 receipt §7 applies).
- S-68 stays RUNNING in the graph; recording/verify/promotion is the
  orchestrator's step (no graph edit, no `spec_loop --record` from this lane).
