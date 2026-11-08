# Receipt — S-67 Inline Explain UI (2026-10-05)

Node: S-67 (G7 — Inline Explain UI). owner_gate: false. deps: S-60 + S-65 (satisfied).
Spec refs: `design/LIVE_AND_LLM_VISUAL_DESIGN_2026-10-04.md` §2.1–2.4; guide §8 /
screens 25a–25d; runbook `design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md` §S-67.
This node REUSES the S-65 evidence contract + validator (`tools/s65_explain_validator.py`,
`design/S65_EXPLAIN_EVIDENCE_CONTRACT_2026-10-04.md`) and the S-66 privacy/spend gate
semantics (`tools/s66_privacy_spend_gate.py`, `design/S66_PRIVACY_SPEND_GATE_2026-10-04.md`)
— neither is forked; the S-60 data-needed chip family carries the missing row. Design
renders are not product acceptance. No provider or model is admitted anywhere; every
explain document in `views/audit/s67/` is a LABELED test/replay fixture and nothing
becomes product data.
Attribution-ID: attr-satmaps-s67-inline-explain-20261005-sub01

## 1. Delivered

- `ui/js/explain.js` (NEW; sha256 12cd1b46295515c193d93f730b929d19296b0ef4079dbefed8af28019adccc48) — `window.SATMapsAssistant`, the
  on-demand INLINE disclosure inside the stock drawer's WHY section (NOT a chat sidebar;
  no free-form input; no auto-calls per quote or render; idle = the entry point only):
  - **four ORDERED rows** — `Recorded facts · exactly what was supplied` (exact values,
    units, source + session per fact; a null fact shows its named reason, never 0/dash),
    `Source says` (attributed quotes with source chip + location; untrusted text is
    rendered as text only), `Assistant summary` (GENERATED text on a hatched paper-tint
    block with a dotted ink-muted left rule and a `GENERATED TEXT` stamp — never blue,
    never boxed like a fact, never actionable; numbers are mono with a ✓ only when the
    validator ticked them against a supplied fact), `Missing evidence` (named gaps as
    S-60 `sm-needed-unlock` chips with their reason in the tooltip);
  - **evidence resolution** — plain-word chips (`fact 3`, `source 1`, `gap 1`); the full
    internal handle (F#/S#/M#) and its resolution live in the tooltip and the
    `View evidence` details; hover cross-highlights the resolved fact row / quote block,
    click scrolls to it; `View evidence` expands the whole pack (facts, quotes, gaps,
    pack hash, response hash, model + prompt, generated ISO, and the "everything that
    was supplied — no positions, no tradebook, no credentials" line);
  - **generated clocks separate** — the footer carries `Based on session <session> ·
    hash <…> · Model <actual id> · Generated HH:MM UTC` (+ the ISO timestamp in the
    tooltip/details); the generated clock is labeled UTC and never mixed with the data
    clocks;
  - **states** — idle / generating (skeleton of the four rows + labeled progress +
    Cancel; a cancelled or superseded in-flight result is DISCARDED, never shown) /
    ready / out of date (dimmed + `OUT OF DATE` stamp + hash change; the earlier text
    is never shown again) / withheld (only the validator's count line, e.g.
    `1 claim withheld: stated number did not match the data`; the withheld claim is
    never echoed) / unavailable with named plain-word reasons (off / quota / timeout /
    offline / spend-cap-unset / cancelled / hash-drift …; the gate's own detail string
    is shown; `Try again` offered; "the tool is unchanged" + "Plan, rank and
    observation above are untouched.") / over budget (paused; spend vs cap + tokens;
    disabled action; "Raise the cap in Health. No call is made while paused.");
  - **data path** — the module renders explain documents (schema
    `satmaps.explain-doc.v1`) produced by the REAL S-65 validator + S-66 gate; it
    validates nothing itself, so the validator is reused end-to-end and never forked.
    With NO service the click resolves to the S-66 recorded-default refusal
    (`off`; detail `assistant off (default); nothing runs` — the module's OFF constants
    are asserted equal to the gate's own decision) and there is NO dummy summary;
    simulated responses render only in visibly LABELED test/replay mode;
  - no network, no timers, no innerHTML, no dynamic code; reduced motion by
    construction (nothing animates); every text tier ≥ 9.5px.
- `ui/css/explain.css` (NEW; sha256 dd88f262a94fa489346b83ab1ef75a784b2cee87342705e6e881c082f2b1856f) — the `exp-*` family on the
  product's Newsprint/Signal tokens (hatch, stamps, chips, spend bar; `exp-tag` label
  chip wraps/caps so the panel never overflows).
- `ui/html/shell.html` (MOD; sha256 5b6349c60717294bab59ab3869e6f1ecb20bc2cbb3ec19b35c2d9e00bb2ae2b0) — the `Explain` button in the WHY
  title bar (`#d-explain-open`, `aria-expanded`/`aria-controls`), the
  optional-assistant note, and the panel host (`#d-explain-panel`, hidden). The
  2026-10-04/05 orchestrator remediation fixes are preserved (guards re-checked in both
  protection snapshots).
- `ui/js/app.js` (MOD; sha256 eb8d292977d6f5bb3f726b1485c4b50e2a641a57b1747e9be956ca779e071230) — `openDrawer` resets the disclosure to
  idle for the opened symbol via `window.SATMapsAssistant.render(r, lvD)`
  (optional-by-construction try/catch; remediation fixes preserved).
- `build_theme_matrix.py` (MOD; sha256 b76659deef26145d9165dafe147bee7a2f18d3ab2728c5febdd6e163853f7782) — embeds `explain.js` and
  appends `explain.css` (optional by construction, same pattern as S-60…S-64).
- `tools/s67_explain_service.py` (NEW; sha256 c05170d76c7240dff2cf7ebc9790f5df6eff71c4caaa04e7c220a4d6b24ddbfb) + `tools/s67_explain_docs.json`
  (NEW; sha256 02894118fef14b14e2a5ae55ee9274fe4f40d7436a93a530d83d9892f039c868) — the labeled explain documents, built by running the
  real S-65 validator + S-66 gate over a real plan row (AARTIPHARM) of the staging
  artifact's payload: ready / ready-quote / ready-withheld (fabricated number) /
  withheld / out-of-date / hash-drift / off / quota / timeout / offline / over-budget /
  over-budget-projected / spend-cap-unset / cancelled. The fabricated claim's text
  (`The stop was 700.00.`) is withheld by the validator (reason
  `[number-mismatch, 700.00]`, `text_sha256` only) and never appears in any validated
  layer; `expect.forbidden_tokens` records it for the DOM scans.
- `tools/test_s67_explain_service.py` (NEW; sha256 6ad6d9cbfed024cebc95d75d9df7592309ae21e6b608a5595047af79c3aa08f2) — 49 checks.
- `tools/test_s67_explain_ui.cjs` (NEW; sha256 f0684cecc2fbdfabe14b881846ab06e77f91d2aaf5c6e02f350601a6f55c72f4) — 83 model + DOM checks.
- `tools/s67_cold_review.cjs` (NEW; sha256 56917e901b58f8e6f98e98801baa7ee164261e3bf6e5bb629ca93d23755a9bbb) — cold desktop review of
  the delivered artifact: the no-service OFF pass (real clock, keyboard Enter), the
  labeled fixture passes (all states incl. generating + cancel + stale discard), and
  paired reference captures of the 25a artboard at the same viewports.
- `tools/s67_protection_check.py` / `tools/s67_protection_compare.py` (NEW) —
  protection snapshots + verdict.
- Staging builds (unique names, `--no-history --no-persist`):
  - `views/staging/s67_inline_explain_20261005_hermes_sub01.html` (sha256
    `990d201d5bb8d26f951d40f995e4bb497727c8ce893d35b9fd5d62cf84ee7e30`; 41,954,642 B;
    BUILD_EXIT=0) — first build; the cold review found ONE real layout defect (the long
    TEST/REPLAY label chip overflowed the panel horizontally);
  - `views/staging/s67_inline_explain_20261005_hermes_sub02.html` (sha256 9fe5cceee785fd6a305d7b84176c730f1371b5d4ecca4c5e883772f51e02b4dc;
    41,955,109 B; BUILD_EXIT=0) — **the delivered build** (the label chip fix:
    short visible chip + full label in the tooltip; all sources frozen before it
    started; the cold review in section 5 ran against this artifact). Build consoles:
    `views/audit/s67/s67_build_console_sub01_20261005.txt`,
    `s67_build_console_sub02_20261005.txt`.

## 2. Acceptance mapping

| Acceptance | Where it is proven |
|---|---|
| INLINE on-demand disclosure, NOT a chat sidebar | `tools/test_s67_explain_ui.cjs` §0–1 (entry point in the WHY header, idle = button only, toggle collapse, no free-form input anywhere in the module); cold review pass 1 (keyboard Enter opens it, clicking again collapses) |
| four ordered rows facts/source/generated/missing | suite §2 (row order asserted) + cold review `ready` pass (DOM row order + 8 facts) |
| generated hatched non-action styling | suite §2 (`.exp-gen` hatched + dotted left rule + `GENERATED TEXT` span stamp; no button/anchor in the block except evidence chips); cold review computed-style check (`repeating-linear-gradient`, `border-left: dotted`) |
| evidence hover/click resolves source | suite §3–4 (hover cross-highlight + click scroll for a fact row AND the S1 quote); cold review hover/click pass |
| actual model/hash/data + generated clocks separate | suite §2 (footer session/hash/model + `Generated 04:30 UTC`; clock separate from data dates); cold review footer check |
| idle / generating-cancel / ready / out-of-date / withheld / off-quota-timeout-offline / over-budget | suite §1, §2, §5–10 (each state's designed words; cancel discards the in-flight result; stale text never current; withheld text never echoed; quota/timeout/offline chips; over-budget spend vs cap + disabled action); cold review fixture passes for every state |
| simulated responses ONLY in labeled test/replay mode; product OFF has no dummy summary | suite §1 (no service → off refusal, zero claims/nodes); §2 (label chip + `data-exp-label`); cold review pass 1 on the real artifact (no dummy summary; the gate's detail shown) |
| REUSE the S-65 validator end-to-end (fabricated numbers withheld) | `tools/test_s67_explain_service.py` (fabricated claim withheld with the exact design message; withheld text never leaves the validator; docs deterministic; JS reason map covers every doc reason); suite §5 (fabricated token absent from the DOM, count line present) |
| S-66 gate semantics (OFF default, no paid calls, refusal states) | service (off/quota/timeout/offline/over-budget/spend-cap-unset/cancelled decisions come from the real gate; provider_admitted false everywhere); suite §8–9; cold review unavailable/over-budget passes |
| S-60 contract for missing-data states | missing row chips reuse the `sm-needed-unlock` family (suite asserts the class + "needs:" wording + reason tooltips) |
| copy standard | suite §12 (copy scan over every scenario: no internal handles/schema tokens/raw reason codes/forbidden tokens in visible text; handles allowed in tooltips/details; no standalone zero) + readability floor check in the cold review |
| preview parity (25a–25d) | paired captures at the same viewports (section 4) |

## 3. Test commands and results

```
python tools/s67_explain_service.py --artifact <sub02> --symbol AARTIPHARM --out tools/s67_explain_docs.json
python tools/test_s67_explain_service.py                      -> 49 passed, 0 failed
node   tools/test_s67_explain_ui.cjs                          -> 83/83 PASS
node   tools/s67_cold_review.cjs <sub02 artifact> <fixtures>  -> 30/30 checks PASS; 16 shots
python tools/s67_protection_check.py before|after + compare   -> OK (must_not_change moved: NONE; canonical byte-identical 61eee998…; remediation guards present; history store untouched; the graph-spec move is the orchestrator's own dispatch note, recorded as orchestrator-managed)
```

Consoles/reports: `views/audit/s67/s67_service_test_console_20261005.txt`,
`s67_ui_test_console_20261005.txt`, `s67_cold_review_console_20261005.txt`,
`s67_cold_review_report.json`, `s67_fixtures_console_20261005.txt`,
`protection_*.json`.

## 4. Parity evidence (paired, same viewport)

Product (sub02, labeled fixtures) vs reference `previews/newsprint_live_llm.html`
(#ab-25a; the drawer variant and the states grid):

- `s67_product_ready_1600.png` / `_ready_lower_1600.png` / `_ready_1280.png` vs
  `s67_reference_25a_1600.png` / `_25a_1280.png` / `_25a_drawer_1600.png` — the same
  composition: dark flag `Explain · Ready` + label chip; four rows in the same order
  with the same header treatments (ink bar / bordered / newsprint+dotted /
  dashed); facts table with per-row handles; the hatched generated block with the
  dotted left rule, the stamp and inline chips; the missing-evidence chips; the footer
  with session/hash/model/generated + View evidence / Refresh.
- `s67_product_off_1600.png` vs the 25a states grid — the OFF refusal block
  ("Explanation unavailable · the tool is unchanged", the reason line, the four reason
  chips with Off active, Try again + "Plan, rank and observation above are untouched.").
- `s67_product_unavailable_quota_1600.png` / `_over_budget_1600.png` /
  `_generating_1600.png` / `_out_of_date_1600.png` / `_withheld_1600.png` /
  `_withheld_line_1600.png` / `_ready_quote_1600.png` vs
  `s67_reference_25a_states_1600.png` — the generating skeleton + progress + Cancel, the
  out-of-date stamp + hash change, the withheld count line, the over-budget paused
  block with the spend bar.
- Deliberate differences (documented): chips show plain-word handles (copy standard;
  the internal handle lives in the tooltip/details); no `Public data only` badge in
  stub mode (a remote-mode claim; no remote call exists — the TEST/REPLAY label is
  shown instead); out-of-date shows no old text (S-65 §6.1 — the strongest form of
  "stale response not current").

## 5. Fix cycle (issue → fix → after)

1. **F1 — real layout defect, caught by the cold review's overflow check:** the
   full-length TEST/REPLAY label chip (669 px, nowrap) overflowed the 526 px panel at
   1600 AND 1280. Fixed in `ui/js/explain.js` (`shortLabel`: first clause of the label
   + full label in the tooltip) and `ui/css/explain.css` (`.exp-tag` wraps,
   `max-width: 100%`). Re-verified on sub02: panel overflow check PASS.
2. **F2 — test-only:** the first copy-scan/ban lists treated the plain word
   "cancelled" as a raw reason code; corrected to ban only machine-shaped codes
   (containing `-`) — the gate's human detail strings legitimately contain plain
   words.
3. **F3 — cold-review harness (test-only):** the pass-1 keyboard step initially ran
   before the drawer was opened; the review now opens the drawer, asserts the drawer
   is open AND the module rendered the symbol before driving the button, and
   re-focuses once if the drawer's own focus move races the test.

## 6. Build + conservation

```
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe build_theme_matrix.py \
  --file ../data/bhavcopy/sec_bhavdata_full_02102026.csv \
  --out views/staging/s67_inline_explain_20261005_hermes_sub02.html \
  --no-history --no-persist
```

Frozen input sha256 `a59ef1a612abd664c4d002b2819c8e4e6764ad6bb8923764b3070bed2d10e336`
verified before both builds (session 2026-10-01). Canonical
`market_map_2026-10-01.html` byte-identical
`61eee99843986e9524f34eaf9bae91e32032e4d59371e552dab25e2bd9977dc3` (checked in the
protection snapshots). The 2026-10-04/05 orchestrator remediation sources this node
does not touch, the S-60 shared contract files (`needed.js` / `newsprint_needed.css`),
the S-63 layer (`obs_facet.js` / `obs_facet.css`) and the S-64 module
(`feed_health.js` / `feed_health.css` — reused, not forked) all unmoved across the
window; remediation fix-strings present in `shell.html` / `app.js` / `today.js` /
`live_facet.js` / `levels.js` / `copy.js`. Protection:
`python tools/s67_protection_check.py before|after` + `python
tools/s67_protection_compare.py` -> OK (must_not_change moved: NONE; canonical byte-identical 61eee998…; remediation guards present; history store untouched; the graph-spec move is the orchestrator's own dispatch note, recorded as orchestrator-managed) (JSONs in `views/audit/s67/`).

## 7. Limitations / open items

- No provider or model is admitted: the real artifact renders the S-66 recorded-default
  OFF refusal and every explain document in `views/audit/s67/` is a LABELED test/replay
  fixture built through the real validator/gate — nothing becomes product data. No
  paid calls, no purchase, no credentials.
- The out-of-date state follows the S-65 contract (out_of_date returns all layers
  empty): dimmed block + stamp + hash change + Refresh, and the earlier text is not
  shown again. If the owner prefers the design's dimmed-old-text rendering, the
  contract would need an explicit history-display allowance (reversal path: add it to
  the S-65 contract first, then render it as clearly historical).
- The content scan behind the validator is a bounded pattern proxy, not NLP; passing
  validation proves schema/hash/citation/numeric coherence against supplied facts only.
- The generating state's cost/token progress text appears only when a (test/replay)
  service provides it; the product OFF path has nothing to cost and says so.
- S-67 stays RUNNING in the graph; recording/verify/promotion is the orchestrator's step.
