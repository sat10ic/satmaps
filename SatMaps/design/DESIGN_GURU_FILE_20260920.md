# DESIGN — GURU FILE: the cited-tips layer (SatMaps)

Attribution-ID: `attr-satmaps-guru-file-20260920-172` (design) · slice ID `attr-satmaps-v28-data-20260920-185`
Date: 2026-09-20 · **Status: LANDED — data + module + wiring** (slices `attr-satmaps-v28-data-20260920-185` and `attr-satmaps-v28-wiring-20260920-186`). Build order steps 1–3 and the step-4 wiring are done and tested, and the step-5 desk-level gates are green (a11y rows, no-color-only, no-scores, payload). The **GURU FILE tab is live** next to QUADRANT / JOURNAL and the **dossier strip is mounted on the NAME screen** — only tips whose `applies_to` matches the name's current state (coil / EP / IPO / deal), unknown/no state → the honest empty line, contradictions keep both sides. **Dep override: `V22` is NOT closed** — the owner started this node early, so the design's own prerequisites are recorded as named absences instead of being silently skipped (§Prerequisites status below). Original directive: build at a later stage of the build graph; the early start changes no guard.

Owner words (2026-09-20): *"the concepts, and the files i just attached... can be in a separate 'Guru Tips' section in the UI...so that it doesn't overlap with the default engine...but still can act as a added/nuanced layer of stock discovery"*

## What it is

A separate, read-only surface — **GURU FILE** — carrying the trading-brain vault's concepts plus the ingested transcripts (Umang/stocksgeeks et al.) as *cited tips*. It never overlaps the default engine: it is a **reading layer, never a signal layer**.

## Why separate (not merged into the engine)

- Overlap risk is real: e.g. *tightness* — Manas (coil = good), Umang (*too much* tightness = warning), Traderlion's RMV indicator (quantifies it). Merging into the engine would corrupt the frozen detector grammar (the BAFNAPH COIL-vs-RMV class of confusion).
- Doctrine already in force: only `VALIDATED_PRODUCTION_RULE` may rank or filter (Chhirag/TraderLion addendum); everything else is display-only.

## Shape

- **GURU FILE tab** (next to QUADRANT / JOURNAL): the full tip catalog, grouped by source.
- **Dossier strip** (NAME screen): only tips whose `applies_to` matches the name's current state (coil / EP / IPO / deal). When two sources disagree on the same situation, **both show side by side** — "sources disagree — both kept". Nuance = qualifiers + contradictions, never scores.
- Each tip: source + tier, horizon tag, **verbatim** numbers, ⚠ flags, `applies_to`, raw source path.

## Source tiers (vault SCHEMA / SOURCE_LEDGER)

| Tier | Sources |
|---|---|
| SPINE | Course Notes (16 ch + Q&A + Tightness Study) |
| SECONDARY | Overhaul v2 Book (where it differs) |
| SUPPORTING | Groww Sessions 1–10 |
| PRACTICE | CHARTGYM |
| OUTSIDE | Traderlion (Tanmay, Chris Flanders, Clement Ang, J Law, …), Umang Stocksgeeks, Chhirag Kedia, Tradetm, arxiv |

Note: Umang material is **intraday** — the desk defaults to swing; intraday tips render as **contrast only**.

## Data path (deterministic, frozen)

`tools/build_guru_tips.py` → `design/data/guru_tips.json` (+ sha) + a frozen prototype script (same pattern as `rts_metrics.js`). Every tip cites its raw vault path. **No runtime dependency on the vault.**

## Guards (non-negotiable)

- Display-only: cannot influence eligibility, ranking, confidence, sizing or labels; **no scores**.
- No color-only cues; no AI-generated conviction prose; every tip text-backed + accessible row + a *display-only, never a trigger* statement.
- Verbatim numbers; ASR garbles flagged ⚠, never fixed; contradictions preserved (vault `contradiction-log.md`).
- Provenance separation per `SPEC_INTRADAY_LIVE_20260920.md`: Manas core ≠ outside context; never relabel.
- Payload: slim artifact; universe-wide lists stay in `design/data/` and are **not** inlined into `desk.html`.

## Prerequisites before V28 starts

1. **Umang transcripts ingested** transcribe-first into the vault (raw → `.translit.txt` → source pages → concept enrich). The three attached files: 1 fidelity-checked report already in `raw/Traderlion/reports/`; 2 raw transcripts pending.
   **Status 2026-09-20 (checked on disk):** only the report exists. No pending transcript file exists under `trading-brain/raw/` (no `*uman*`, `*translit*`, `*.pending*` besides the two on-disk Umang files; nothing in the vault tree modified in the last 3 days). The 2 raw transcripts are therefore recorded as the named absence **NA-UMANG-RAW-2** in `design/data/guru_tips.json` — the report is extracted (6 intraday tips, contrast only), the missing two are never fabricated.
2. **Concept-selection pass**: which vault concepts graduate to tips (concepts digest running 2026-09-20).
   **Status 2026-09-20:** recorded — `design/CONCEPTS_DIGEST_20260920.md` (attr …-173, all 71 pages) + `design/REVIEW_CONCEPTS_COVERAGE_20260920.md` (attr …-174, §E names the reading-layer set → this layer). The extractor takes all 71 pages and lets the deterministic number-bearing rule pick; no page is dropped silently (9 pages that yield nothing are listed in **NA-PAGES-WITHOUT-TIPS**).
3. Client allowlist curation (deals) — separate item, not blocking.
   **Status 2026-09-20:** not done → **NA-CLIENT-ALLOWLIST**; the `deal` tips that exist are keyword-matched vault sentences, not curated deal-flow facts.

## Build order (when V28 is picked)

1. tip schema + deterministic extractor from vault pages (test asserts counts + verbatim fidelity),
2. `guru_tips.json` + frozen js artifact + sha,
3. GURU FILE tab (read-only, zero engine coupling),
4. dossier strip + contradiction pairing,
5. gates: a11y rows, no-color-only, no-scores guard test, payload-budget check.

---

## Slice landed 2026-09-20 — data + module (attr-satmaps-v28-data-20260920-185)

Steps 1–2 and the **module part** of step 3 are done. The tab wiring (step 3 proper), the dossier
mount (step 4 wiring) and the desk-level gates (step 5) are the follow-up slice. Files:

| File | What |
|---|---|
| `tools/build_guru_tips.py` | deterministic extractor + `--check` (byte-identical re-render, verbatim audit, budget). Reads the vault, writes the three artifacts, never writes into `trading-brain/`. |
| `design/data/guru_tips.json` | full catalog + audit (spans, page shas, raw cells/labels, counts, named absences). 176,535 B, sha256 `b162090ac6ae6748…`. Universe-wide — never inlined into `desk.html`. |
| `design/data/guru_tips.sha256` | sha256 of `guru_tips.json` (sha256sum format). |
| `design/prototype/rts_guru.js` | frozen slim prototype artifact `window.RTS_GURU` (same pattern as `rts_metrics.js`). 85,931 B, budget 96 KiB declared in the artifact. |
| `design/prototype/modules/desk_guru.js` | `window.DeskGuru` — `create()` + `renderGuru/renderCatalog/renderContradictions/renderNamedAbsences/renderDossierStrip/renderUnavailable`; self-contained (no ctx requirement, no styles, no vault access). |
| `tools/test_guru_file.cjs` | 54 assertions: page boots file://, scripts **injected** with `addScriptTag` (page never edited), module mounts into a synthetic container, a11y rows, no-color-only, no-scores guard, verbatim fidelity vs the vault, tier/horizon/applies_to, payload counts/budget, dossier strip, honest-degrade path. |

**Extraction (frozen rule, in the artifact as `selection_rule`)**: 71 concept pages → number-bearing
verbatim sentence slices (max 2/page, most numeric tokens first, then earlier offset); 18 Traderlion
reports → the number-bearing rows of their `## 4. Key numbers, rules & thresholds` table (max 3/report,
6 for the intraday Umang report); every entry of `wiki/contradiction-log.md`.

**Counts (declared = recomputed = DOM)**: 173 tips + 6 contradiction entries = 179 rows.
By tier SPINE 76 / SECONDARY 4 / SUPPORTING 2 / OUTSIDE 91 (PRACTICE 0 → NA-PRACTICE-TIER);
by source Course Notes 67, TradeTM 34, Traderlion 51, Umang Stocksgeeks (intraday) 6, Manas Arora
(vault) 9, Overhaul v2 Book 4, Groww Sessions 2; by horizon SWING 167 / INTRADAY 6;
by provenance MANAS_CORE 82 / OUTSIDE_CONTEXT 91; applies_to coil 74 / EP 36 / IPO 3 / deal 5.

**Guards held**: display-only (nothing in the store is a trigger); reading layer never signal layer;
no scores (candidate sentences carrying score/rank/confidence/conviction words are rejected, no
score-like key exists, the rendered screen is scanned); no AI prose (every text is a verbatim slice,
re-verified against the vault by the test); verbatim numbers (every numeric token present in the raw
bytes); ASR garbles flagged ⚠ never fixed; contradictions side by side; provenance separation
(Manas core ≠ outside context, never relabelled); every tip cites its `raw_path` (all resolve);
no runtime vault access; payload slim (audit stays in `design/data/`, JS ≤ declared budget).

**Named absences** (rendered in the UI, recorded in the artifact): `NA-UMANG-RAW-2` (the 2 raw
Umang transcripts are not ingested — only the fidelity-checked report exists), `NA-CLIENT-ALLOWLIST`,
`NA-PRACTICE-TIER`, `NA-PAGES-WITHOUT-TIPS` (9 pages).

**Evidence**: `python tools/build_guru_tips.py` twice → identical shas; `--check` → OK (byte-identical
re-render, every text a verbatim normalized slice, every number verbatim in the raw file, every
raw_path resolves, no score words, within budget); `node tools/test_guru_file.cjs < /dev/null` →
**54 PASSED, 0 FAILED** (RED-first inside the run: before injection `DeskGuru`/`RTS_GURU` are
undefined and no guru route exists).

## WIRING — LANDED 2026-09-20 (tab + dossier mount; slice `attr-satmaps-v28-wiring-20260920-186`)

The edit list below was executed. What actually landed, including the two deviations found live
(both documented; no guard changed, no frozen artifact touched):

- **Files**: `design/prototype/rts_game.html` (script tags in file order; `#nav-guru` tab between
  Quadrant and Events; `#screen-guru` + `#guru-body` as the route's focus region; `#guru-dossier`
  host + a one-line provenance note on the NAME screen), `design/prototype/rts_game.js` (`DeskGuru`
  created in `boot()`; `guruStatesOf()` = the frozen-store state reader; dispatch in `renderAll()` /
  `renderActiveRoute()`; the strip mount in `renderDossier()`; `'guru'` after `'quadrant'` in
  `ROUTES`; letter key **G** and number key **5**), `design/prototype/rts_app.css` (`gg-*` block,
  existing tokens only, 2px frames, 8px mono, radius 0), `tools/test_guru_file.cjs`,
  `tools/test_events_board.cjs` (one stale assertion — see below), the module header comment in
  `design/prototype/modules/desk_guru.js` (comment only — see deviation 2).
- **Deviation 1 — the ctx `txt` contract** (found live; the mount crashed): this module's `txt` is the
  `(tag, cls, text)` ELEMENT factory, while `rts_game.js`'s own `txt()` is a `createTextNode` helper.
  The wiring passes `txt: make` — the module's own documented fallback. No module code changed.
- **Deviation 2 — the single-file build** (found live in the `build_desk.cjs --twice` smoke): the
  module header spelled out literal closing script tags, and `build_desk.cjs` inlines every script
  verbatim, so the inline script terminated early (`Invalid or unexpected token`, `window.DeskGuru`
  undefined in `desk.html`, 3 phantom file-not-found script fetches). Fixed by rewording that
  comment only; no code changed; the build smoke is back to 0 page errors.
- **The state list** (`guruStatesOf`, page side, nothing inferred at render time): `coil` = the desk's
  declared COIL composite in the quadrant's tight band (COIL ≥ 55) — a **FIXTURE proxy**
  (`composite_state: "fixture"`, uncalibrated, V08–V11 pending; the NAME screen states that
  provenance in words next to the strip); `EP` / `IPO` / `deal` = the E1 event store
  (`cohort[sym].ep`, `cohort[sym].listing.is_ipo`, `cohort[sym].deals.length`). Unknown name / unknown
  state / missing store → `[]` → the strip states its reason.
- **Dossier-strip status**: mounted and live. In the frozen cohort 25 names carry EP, 3 IPO, 8 deal
  and 4 the coil band (BAFNAPH renders 82 state-matched rows); ALMONDZ / SETUINFRA / IL&FSENGG /
  VALIANTLAB carry no state and get the honest empty line. **Named absence inside the strip**: every
  contradiction entry in the frozen store has `applies_to: []`, so no contradiction can match a state
  — the strip's contradiction block is empty by data (the contradictions themselves stay visible, both
  sides, on the GURU FILE tab). No tip is ever pulled into the strip without a state match, and
  nothing here is a trigger.
- **Stale assertions flipped (RED-first, documented in both headers)**: `tools/test_guru_file.cjs`
  asserted the UNWIRED page by design; re-run unchanged after the wiring it read **51 PASSED /
  3 FAILED** — exactly those three page-level assertions, never a module or payload check — and they
  now assert the WIRED contract (**74 PASSED / 0 FAILED**). `tools/test_events_board.cjs` pinned
  "key 5 = events, key 6 = dispatch", a ROUTES snapshot that edit item 2e itself invalidates; it now
  reads the mapping from ROUTES (**52 PASSED / 0 FAILED**). No other assertion in either suite changed.
- **Gates (all foreground, plain)**: `test_guru_file` 74/0 · v26 370/0 · v19 47/0 · v18 55/0 ·
  events 52/0 · metric_cards 44/0 · v20 141/0 · v25 60/0 · p0 68/0 · gameplay 13/13 · v17 28/0 ·
  lint 0 · `build_desk.cjs --twice` byte-identical (desk.html **1,486,219 B**, sha
  `ace899abdfb2f0b7…`, smoke 0 page errors, 0 network) · capture `{"errs":[],"ready":true}` ·
  `verify_rts_game` FAIL-set unchanged: `map.no_label_collisions` + the known hover HARNESS ERROR at
  `verify_rts_game.cjs:536`. `load.payload_size` reads **464 KB** against the owner-amended 600 KB
  ceiling (`attr-satmaps-budget-amend-20260920-188`); before the amendment the same metric was
  456 KB red at the old 400 KB ceiling, and the frozen guru store is inlined into `desk.html`
  (85,931 B + the 17,6xx B module), not into that measured file set. The catalog was not trimmed.

### The edit list as executed (kept as the record)

1. **`design/prototype/rts_game.html`** — after line 340 `<script src="rts_metrics.js"></script>` add
   `<script src="rts_guru.js"></script>`; after line 348 `<script src="modules/desk_events.js"></script>`
   add `<script src="modules/desk_guru.js"></script>`. In the screens block add the nav button
   `<button id="nav-guru" data-screen="guru" class="navbtn" type="button">GURU FILE</button>` between
   `#nav-quadrant` and `#nav-journal` (§Shape: "next to QUADRANT / JOURNAL") and the section
   `<section id="screen-guru" class="screen" hidden><div id="guru-body"></div></section>`.
2. **`design/prototype/rts_game.js`** — (a) `var DeskGuru = null;` beside `var DeskEvents = null;`
   (~line 34); (b) in `boot()` after the `DeskEvents.create({…})` call (~line 3197):
   `DeskGuru = window.DeskGuru ? window.DeskGuru.create({ make: make, txt: txt, state: state, $: $,
   qs: qs, qsa: qsa, announce: announce }) : null;`; (c) in the route dispatch (~lines 2768/2796) add
   `else if (state.screen === 'guru' && DeskGuru) DeskGuru.renderGuru(document.getElementById('guru-body'));`;
   (d) in `renderDossier()` mount the strip: `if (DeskGuru) DeskGuru.renderDossierStrip(document.getElementById('guru-dossier'), dossierStates);`
   where `dossierStates` is the name's current state list from the frozen detectors (vocabulary
   `['coil','EP','IPO','deal']`; empty → the strip states its reason, nothing invented);
   (e) add `'guru'` to `ROUTES`/nav order after `'quadrant'` so the number keys stay in nav order.
3. **`design/prototype/rts_app.css`** — add `gg-*` rules using existing tokens only (4px frames,
   8px mono data text, radius 0, no new colors, no color-only cues).
4. **`tools/build_desk.cjs`** — no change (it inlines every `<script src>` in file order); re-run it
   after wiring; expect `design/build/desk.html` to grow by ≈ `rts_guru.js` (85,931 B today).
5. **`tools/test_guru_file.cjs`** — after wiring, add the route assertions (nav button present,
   key opens the screen, dossier strip mounts in the page) and keep the injection block as the
   RED-first proof.
