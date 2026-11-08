# Receipt — S-60 shared "Data needed" graphic (2026-10-04)

Node: S-60 (G7 — Shared Data needed graphic). owner_gate: false. deps: none. Priority 300.
Spec refs: `design/DATA_NEEDED_GRAPHIC_2026-10-04.md` (owner-approved; source of the component
contract + preview CSS) and the implementation runbook
`design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md` §S-60 (DEC-086). Design renders
are not product acceptance.
Attribution-ID: attr-satmaps-s60-data-needed-graphic-20261004-sub01

## 1. Delivered

- `ui/js/needed.js` (NEW; sha256 `c5bfcd7b…`) — the ONE reusable component
  `window.SATMapsNeeded`:
  `dataNeeded({title, inputs:[{name,state:'present|missing|na',why,unlock}], ghost:'riskbar|candles|timeline|table', footer, note?, compact?})`
  plus `ghostSvg`, `summarize`, `reconcile`, `resolveState` and flag-driven spec builders
  `screenerSpec` / `planSpec` / `staleSourceSpec`. No dependencies; optional by construction.
- `ui/css/newsprint_needed.css` (NEW; sha256 `6ec1a24e…`) — CSS family `sm-needed*`, ported
  from the approved preview `design/previews/newsprint_needed.css` (same selectors/values,
  shared newsprint tokens; Night edition inherits via the existing token override). Every
  text tier ≥ 11px (the product's hint floor is 9.5px).
- `build_theme_matrix.py` (sha256 `5ee21bf1…`) — appends `newsprint_needed.css` to APP_CSS
  after live_facet.css and inlines `needed.js` in the scripts bundle (after `viz.js`, before
  every consumer). Both optional-by-construction (missing file ⇒ consumers keep prior prose).
- `ui/js/screener.js` (sha256 `aaae04ad…`) — the Quant preset's disabled state renders the
  graphic from the preset's OWN flags (`status` / `dataThrough` / `source` / `sourceChecked`).
  Additive to the pinned S-38/S-39 honesty prose; absent module ⇒ unchanged card.
- `tools/s60_fixture_specs.json` (11 cases; sha256 `dd1b2ed4…`) — single source of truth for
  the fixtures used by both the node harness and the browser shots.
- `tools/test_s60_needed.cjs` (sha256 `0ed35283…`) — stub-DOM fixture harness.
- `tools/s60_fixture_shots.cjs` (sha256 `381a75ee…`) — true-viewport browser fixture shots.
- `tools/s60_cold_review.cjs` (sha256 `7ac39f86…`) — cold desktop review of the artifact.
- `tools/s60_protection_check.py` / `tools/s60_protection_compare.py` (sha256 `34dc3cfe…` /
  `f3c456fb…`) — canonical/protected-file protection snapshots + compare.
- Staging artifact (unique name, `--no-history --no-persist`):
  `views/staging/s60_data_needed_20261004_hermes_sub01.html` — 41,648,954 bytes (40,672 KB),
  sha256 `1a2bb3fe…`, BUILD_EXIT=0. Build log:
  `views/audit/s60/s60_build_console_20261004.txt`.
- Evidence dir `views/audit/s60/`: consoles, reports, protection JSONs, 14 fixture shots,
  5 product shots, fixture page `s60_needed_fixtures_20261004.html` (labeled design fixture).

## 2. Acceptance mapping

(a) **Requirement bar** — one segment per required input (present = ink fill, missing =
hatch, not applicable = muted outline) + count on the right. Denominator = applicable
inputs (NA excluded): `1 of 4 present`; zero present reads `none of N present`; all-NA reads
`not applicable in this panel`; empty requirement list renders "No requirement list is
available for this panel." and no bar — the digit 0 is never printed (`0 of 0` asserted
absent). Count text is derived from the same flags the segments carry and is re-parsed by
the tests.

(b) **Named missing input + why + unlock** — one row per input with the missing ones
carrying `needs: …` chips (present inputs read `present`; NA read `not applicable`); all
`why` lines ≤ 10 words (asserted).

(c) **Ghost chart** — `riskbar | candles | timeline | table` silhouettes with NO axis
values (ghost text asserted digit-free), stamped `PLACEHOLDER · NO VALUES`; footer stamp
`NOT EVALUATED`, Screener variant `Scan not run` (plus note "Not run is not a zero-match
result.").

(d) **Never zero, never "no base"** — no standalone `0`, no `0 of` / `0 matches` / `0%`, no
dash placeholder, no `no base identified`; the design's required copy rule "Unknown does not
mean no base." is present for the setup-history variant. No internal IDs / schema tokens in
visible text (scan: DEC-xxx, entry_cols, baseHi/baseLo/adr20, null/undefined/NaN).

(e) **Fixtures** — 11 cases: plan-unavailable (1/3 missing), setup-history-unknown (compact,
all missing), quant-scan-not-run (from the REAL `PRESETS[0]` object), stale-source
(freshness bar: dated observation + session present, freshness match missing), event-data-
missing (all missing), mixed-with-na (1 present / 2 missing / 1 na ⇒ `1 of 3 present`),
empty inputs, all-NA (null + `not-applicable`), present-only (null + `ready`),
**data-present gate failure** (`resolveState` = `gate-failed-with-measurements`; the graphic
returns null; the measured close-location statement 28% of range vs 55% requirement is the
labeled fixture statement — missing evidence vs a failed gate with measurements are
distinct), and admitted-screener (spec null; admitted mount renders results, no graphic).
Denominator/count reconciliation asserted per case AND across all rendered cases
(`present+missing+na == total`; segment/row/chip counts reconcile with the flags).

(f) **Cold desktop keyboard/readability review** — 29/29 checks on the artifact at
1600×1000 + 1280×800: graphic adds no focusable element; Tab (no trap) reaches the panel's
own disclosure "View the source rule"; Enter opens it; focus ring visible; readability:
min computed font 11px, contrast 5.69:1 (`why` tier) / 18.42:1 (count tier); 0 console
errors, 0 page errors, 0 remote requests. True-viewport screenshots (not element clips) in
`views/audit/s60/`.

(g) **Receipt + worklog row** — this receipt + one `design/MODEL_WORK_LOG.jsonl` row
(appended by `tools/_s60_worklog_append.py`).

## 3. The product surface wired in this node

Screener (Quant preset) disabled state — the one product surface that carries a genuine
missing-data state today: `DATA NEEDED · Quant scan`, `1 of 4 present` (source rule present;
dated futures universe / 15-minute candles / session observation missing, each with its
unlock), ghost table, `PLACEHOLDER · NO VALUES`, footer `SCAN NOT RUN`. A LABELED runtime
fixture with an admitted dated result proves the graphic is ABSENT when data is present
(results table renders instead; fixture note says "labeled fixture — never product data").

Deliberate copy decision (fixture-asserted): when no applicable input is present the count
reads `none of N present` — the count states the requirement arithmetic without ever
printing a zero. Preview parity: DOM + CSS ported from the approved preview; eyes-on review
of the fixture and product screenshots confirms the same composition (hatched panel, dashed
border, segmented bar, chips, ghost stamp, footer).

## 4. Build + conservation

Build command (full Python 3.14, background, log captured):

```
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe build_theme_matrix.py \
  --file ../data/bhavcopy/sec_bhavdata_full_02102026.csv \
  --out views/staging/s60_data_needed_20261004_hermes_sub01.html \
  --no-history --no-persist
```

Frozen input `../data/bhavcopy/sec_bhavdata_full_02102026.csv` sha256
`a59ef1a6…` verified before the build (session 2026-10-01). Canonical
`market_map_2026-10-01.html` byte-identical before/after (sha256 `61eee998…`); protection
compare verdict OK — every must-not-change file unmoved (canonical artifacts, graph spec,
orchestrator 2026-10-04 remediation sources shell.html/app.js/levels.js/copy.js/live_facet.js/
breadth_command.js/card.js, frozen inputs); history store untouched (367 files /
5,230,432,950 B / same latest mtime). The staging artifact embeds the current (remediated)
sources by construction. No graph edit, no `spec_loop --record`, no promotion, no canonical
writes.

## 5. Test commands and results

```
node tools/test_s60_needed.cjs        -> RECEIPT: 208 passed, 0 failed (exit 0)
  [views/audit/s60/s60_fixtures_console_20261004.txt]
node tools/s60_fixture_shots.cjs      -> 62/62 checks PASS; 14 shots (1600×1000; +1280 pass)
  [views/audit/s60/s60_fixture_shots_console_20261004.txt + s60_fixture_shots_report.json]
node tools/s60_cold_review.cjs <staging artifact> -> 29/29 checks PASS; 5 shots
  [views/audit/s60/s60_cold_review_console_20261004.txt + s60_cold_review_report.json]
regression: screener_surface 26/26 · screener_results all PASS · screener_eval 12 checks ·
  s38 admitted DOM 59 checks · levels 97/97 · s47 sizing-input 17/17  (consoles in views/audit/s60/)
python tools/s60_protection_check.py before|after + compare -> OK (canonical + protected untouched)
```

Pre-existing red recorded, NOT caused by this node and not repaired here:
`tools/live_shortlist/test_live_facet.cjs` crashes on a stale stub (its Node stub lacks
`setAttribute`, called by `ui/js/live_facet.js:170`); the suite loads only live_facet.js,
which this node did not touch. Stale tooling, not a product regression.

## 6. Limitations / open items

- The Quant panel keeps its pinned S-38/S-39 honesty sentences ALONGSIDE the graphic
  (additive in this node). Replacing that prose would break five pinned suites owned by
  recorded nodes; the replacement pass belongs to S-61 or to an orchestrator re-baseline.
- `planSpec` / `staleSourceSpec` and the `riskbar`/`candles`/`timeline` ghosts ship as the
  shared contract; the surfaces that will consume them are S-61 (IPO plan/detail), S-62 (EP
  event data), S-63 (source stale), S-67/S-70. Only the Screener surface is wired here.
- The "N names not evaluated" title form (preview) is supported (title is caller-provided);
  the Quant disabled state has no such count to publish.
- Fixture values are labeled fixtures only; nothing here becomes product data. No provider
  or model admission, no live/calibrated claim.
