# V04 slice 1 — deterministic offline build, lint/size gates, semantic fingerprint, first module extraction

Attribution-ID: attr-satmaps-v04-shell-infra-20260920-101
Build tool attribution: attr-satmaps-v04-build-20260920-100
Node: V04 (pick; executed under the owner's continuous-loop instruction — verified-complete
nodes are marked as the loop advances)

## What this slice delivers against the V04 acceptance

- **Clause 1 (external modules + semantic equivalence)**: `tools/semantic_fingerprint.cjs`
  captures a sha256 digest of every route's semantic structure (tag + data-attrs + text, per
  element, per route + whole-desk hash). Baseline frozen at `design/V04_SEMANTIC_BASELINE.json`
  from the pre-extraction build. First extraction shipped:
  `design/prototype/modules/desk_contracts.js` (VOCAB, HONEST_STATES, honestStateOf,
  dataStateOf, eligibilityOf — pure contracts, no DOM) loaded before `rts_game.js`, which now
  aliases them. `--check` against the baseline reports **SEMANTICALLY IDENTICAL**; the full
  harness stays green. Remaining module extractions continue against the same baseline.
- **Clause 2 (self-contained offline HTML + deterministic manifest)**: `tools/build_desk.cjs`
  inlines every css/js (incl. vendored runtimes) into `design/build/desk.html` (581 KB) and
  emits `design/build/manifest.json` (sorted assets, sha256, no timestamps). Determinism
  asserted in-tool (second build byte-identical). Smoke test: the build boots to ready with
  3 roster rows + 3 commands, **zero network requests**, zero page errors. Integrity is
  re-asserted by `v04.build_manifest_integrity` in the main harness.
- **Clause 3 (named lint + size limits, recorded exceptions)**: `tools/lint_desk.cjs` —
  per-file byte budgets (rts_game.js 140k, atlas 32k, app css 48k, tokens 14k, data 160k,
  contracts module 8k), syntax check, no-raw-hex in app css, offline URL rule (w3.org SVG
  namespace allowed — an identifier, never fetched), no console.log in app modules, and a
  recorded-exception mechanism (`design/lint_exceptions.json`, reason strings required).
  Current: pass with ONE recorded exception (rts_game.js size, pending the module split).
  Asserted by `v04.lint_and_size_limits_pass`.

## Verification

- `node tools/verify_rts_game.cjs` → exit 0; **checks: 153, failed: 0**
- `node tools/verify_rts_states.cjs` → 8/8, page errors 0
- `node tools/build_desk.cjs` → deterministic + smoke clean
- `node tools/lint_desk.cjs` → pass, 0 violations
- `node tools/semantic_fingerprint.cjs --check design/V04_SEMANTIC_BASELINE.json` → SEMANTICALLY IDENTICAL

## Limitations

- Module extraction is 1-of-N: the monolith still carries the renderers/wiring; each further
  extraction re-runs the fingerprint check (and the harness) before commit.
- The 3-second human-recognition study remains a disclosed limit (automated proxy shipped in
  V00F).

## Slice 2 follow-up (V04 continuation, attr -104)

Attribution-ID: attr-satmaps-v04-chrome-20260920-104
Extraction 4: the command-bar chrome (MODES, setMode, renderModeNote, renderScarcity,
renderBanner + fixtureBanner, renderChrome, renderLiveWatch) moved verbatim to
`design/prototype/modules/desk_chrome.js` as `DeskChrome.create(ctx)` with injected helpers
($, qsa, state, D, announce, renderAll, renderDensityNote, make, txt, fixtureBanner).
Bring-up caught one missed injection (fixtureBanner) via the boot probe. Fingerprint:
SEMANTICALLY IDENTICAL. Build rebuilt (manifest refreshed); determinism + smoke clean;
lint clean. Game now holds aliases only.

## Closure (2026-09-20)

Attribution-ID: attr-satmaps-v04-close-20260920-105
V04 marked DONE on verified acceptance: both harnesses green at close (153/0; states 8/8),
all three clauses evidenced per the table above. Pick advanced to V05. Board + results
artifacts committed separately.

## V07 ledger wired into the main harness (attr -122)

Attribution-ID: attr-satmaps-v07-harness-wiring-20260920-122
`tools/verify_rts_game.cjs` now carries two standing checks:
- `v07.experiment_ledger_valid` — runs `py tools/experiment_ledger.py validate` and asserts chain integrity, legal transitions, purged validation windows, and the production gate (zero APPROVED = nothing influences production).
- `v07.ledger_tamper_selftest_detects_forgery` — runs the ledger selftest and asserts the tamper detector fires (exit 0 + TAMPERING DETECTED), proving the detector is real.

Total: **checks: 156, failed: 0**. V07's remaining disclosed gap: purge-window fixtures with real outcome windows (needs V08-V11 graded history).
