# HANDOFF — SatMaps Signal Brutalism wave 1, glyph slice

**Written:** 2026-09-28 · **Author model:** `deepseek-flash` (provider `deepseek-official`,
host DSH Desktop Web, session `session-abe39994-6169-4e25-8472-3b581625e08c`)
**Identity basis:** `host_verified` — read from
`~/.dsh/storages/session_projcache/sessions/session-<id>.json`
(`"model": "deepseek-flash"`, `"provider": "deepseek-official"`).
**Attribution-ID:** `attr-satmaps-signal-wave1-20260927-002`
**Companion record:** `design/REPORT_SIGNAL_WAVE1_NEWSPRINT_2026-09-27.md` §14–§17.
**Work log:** `design/MODEL_WORK_LOG.jsonl` (same id; report carries the matching
`Attribution-ID:` line at report line 473).

> **STATUS: PAUSED by the owner mid-slice.** The glyph slice (§0–§5) is **built and
> DOM-verified**. The discovery-strip slice (§7.2) is **written, in source, and NOT yet
> verified in an artifact** — see §11, which is the part a resuming tool must read first.
>
> Read this file **and** `design/SATMAPS_V1_CONSOLIDATED_SPEC_2026-09-28.md` §6.1–§6.4
> before touching anything. The spec is the canonical entry point; this file is the
> "what actually happened and what is still open" layer.

---

## 0. The one-paragraph version

The §6.3 identifier glyph system on the stock chip is **complete and DOM-verified**. Two of
its four glyphs (`E`, `IPO`) already existed; this wave added the filled `EP`, the `■`
"any other setup" marker, and the `EP·E` composed pair, enforced the spec's
`EP > IPO > E > ■` / max-two rule in a single place, and inverted glyph colour on chip hover
per the authority stylesheet. In doing so it **introduced and fixed a defect that broke the
entire Map render**. Three corrections to this author's own earlier analysis are recorded in
§5 — read them before re-deriving anything. The preview artifact is rebuilt and clean.
The owner has since asked for **card/plan graphics** (why the plan is raw text) and that work
has **not been started**; §7 scopes it, and every input it needs is already in the payload.

---

## 1. Current verified state

| item | value |
|---|---|
| Artifact | `market_map_preview_signal.html` |
| Bytes | 29,624,567 |
| mtime | 2026-09-28 04:18:37 |
| SHA256 | `E06E36F2E7C294C3164BB654FDECF61C5DD10E53C906C080A7E4075F025180D1` |
| Build session | 2026-09-25 (`sec_bhavdata_full_25092026.csv`) |
| Build mode | `--no-history` |
| Glyph probe | `tools/sb_verify_glyphs.cjs` → identical counts on two separate builds |

This is the **preview** artifact, **not** the canonical `market_map_<session>.html`. The
canonical release has not been rebuilt and is **not** approved.

### 1.1 Glyph counts, from the DOM of the current artifact

```
chips                     1305
chip-glyph-ep                9   (rendered as: "EP·E" x7, "EP" x2)
chip-glyph-ipo              86
chip-glyph-e                 4
chip-glyph-setup           598   (the ■ marker)
thin dots (·)              572
max-two violations           0
priority violations          0
glyphs without a tooltip     0
console errors               0
```

`EP` fill measured `rgb(31, 59, 255)` on `rgb(255, 253, 247)`, padding `0px 2px` — matching
§6.3's "ink on blue fill, 2px padding, the only filled glyph". Hover inverts a blue glyph to
`rgb(255, 253, 247)` on an `rgb(18, 18, 18)` chip, per `newsprint.css:254`.

### 1.2 Files touched by this wave

| file | change |
|---|---|
| `ui/js/app.js` | glyph computation in `chip()`; `isEpRow`; ranked `glyphOrder` with `slice(0,2)`; `stage`/`planFamily` carried onto lane B and lane C discovery rows (§11) |
| `ui/js/today.js` | §11 discovery-strip slice: `clockGlyph()`, the `DISCOVERED`/`OBSERVED` marker, `stage (planFamily)` plan badges, `high unknown`, `timing unknown` |
| `ui/css/hero.css` | `.chip-glyph-ep` fill; `.chip-glyphs` gap; hover inversion for glyphs and the thin dot; `.disc-clocks`/`.disc-clock`/`.disc-clock.na`/`.disc-marker` (§11) |
| `design/REPORT_SIGNAL_WAVE1_NEWSPRINT_2026-09-27.md` | §14 glyph completion, §15 model status, §16 artboard gaps, §17 card-graphics scope |
| `TASKS.md` | new `[~]` rows for the glyph slice and the paused strip slice |
| `design/MODEL_WORK_LOG.jsonl` | record `attr-satmaps-signal-wave1-20260927-002` |

### 1.3 Tools added (all read-only on product source)

| tool | purpose | cost |
|---|---|---|
| `tools/sb_payload_extract.py` | locate the inlined `DATA` via `json.raw_decode`; dump the real 164-column schema with fill rates | ~1 min |
| `tools/sb_glyph_facts.py` | EP-family size, EP∩results overlap, `adtvCr` percentiles, hazard types | ~1 min |
| `tools/sb_glyph_expected.py` | **mirror the chip predicate in Python** and count what the DOM should contain | ~1 min |
| `tools/sb_ep_age_reconcile.py` | reconcile the payload's two earnings-age fields | ~1 min |
| `tools/sb_field_inventory.py` | payload schema probe (refuses to guess an anchor) | ~1 min |
| `tools/sb_verify_glyphs.cjs` | cold-load the artifact; DOM counts + console errors + hover | ~1 min |
| `tools/sb_chip_census.cjs` | count chips per container (establishes the render ratio) | ~1 min |
| `tools/sb_verify_strip.cjs` | acceptance probe for the §11 strip slice — glyph, marker, plan vocabulary, 11px floor, console errors. **New, never yet run; read §11.5 before trusting its navigation.** | ~1 min |
| `tools/sb_append_worklog.py` | idempotent work-log append | instant |

Cache note: the payload extract is ~30 MB and lives in **`.sb_cache/payload_extract.json`**,
deliberately outside `design/`. Regenerate with `sb_payload_extract.py`.

---

## 2. The build / verify loop — read this before editing

```powershell
# canonical build (~12 min; ONE writer at a time)
$env:PYTHONIOENCODING='utf-8'
& 'C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe' -u build_theme_matrix.py `
  --file ..\data\bhavcopy\sec_bhavdata_full_25092026.csv `
  --out market_map_preview_signal.html --no-history
```

Pass `workdir` explicitly. **PowerShell's `cd` does not change the .NET process CWD**, so a
tool that resolves a relative path via .NET (e.g. `[System.IO.File]::ReadAllText('x.html')`)
reads from the *session* root, not the directory you `cd`'d to. This produced a false
"0 matches" result once. Use absolute paths.

Exit code is **1 on success** if warnings were emitted (Python writes warnings to stderr and
PowerShell surfaces them as `NativeCommandError`). Judge the build by
`written : market_map_preview_signal.html` in the output, not by the exit code.

### 2.1 Verification ladder — cheapest check that can actually fail

1. `node --check ui/js/app.js` — **parses only.** It does *not* execute render paths. See §4.
2. `tools/sb_glyph_expected.py` — runs the predicate against the real payload in Python.
   Catches logic errors before paying for a build.
3. The build.
4. `tools/sb_verify_glyphs.cjs <artifact>` — cold-loads and reads the DOM **and the console**.
   This is the only step that catches runtime throws.
5. `desk_audit.cjs` for the full 10-screen pass (not re-run since the glyph change — see §8).

A CSS-only change can skip the build entirely via `tools/sb_shot_today.cjs` /
`tools/sb_verify_css.cjs` (~40 s), which splice `app.css` + `hero.css` into the built
artifact. **CSS only — never JS.** There is no fast JS path; see §4.3.

### 2.2 Timing trap — the reason a "done" edit can appear absent

`build_theme_matrix.py:8843` reads `ui/js/app.js` into `APP_JS` **at build start**. If you
edit `app.js` after the build begins, the build will not contain your change, and
`sb_shot_today.cjs` (CSS-sync) will never deliver it either. This cost two full builds in
this wave. **Always verify a marker inside the built artifact, never intent.** After a build,
grep the artifact for a string unique to your edit.

---

## 3. Concurrency — a second writer is active in this tree

During this wave another model (`host_tool: Codex desktop`, id
`attr-satmaps-discovery-gates-review-20260928-001`) was editing the same tree. It:

- wrote `design/DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md`;
- added spec §6.1–§6.4;
- **removed this author's earlier `identBadges`/`chip-id` code** and implemented the `E`/`IPO`
  half of §6.3 instead;
- landed a large visual reference pack under `design/previews/` (124 files);
- modified `ui/js/today.js`.

It did **not** remove the work in this handoff (verified: `glyphOrder` ×9 in source and
artifact). But `app.js` grew 497,823 → 503,931 bytes at 04:11:06 and the artifact was rebuilt
at 04:18:37 with a different hash, so **verify before you build on top of anything**.

Rules: read a file before editing it (`edit` rejects a write if the file changed since it was
read); re-read after any concurrent activity; never assume your last verified hash still holds.

---

## 4. Three corrections to this author's own earlier analysis

These were all stated wrongly first and are recorded so the next tool does not re-derive them
from the wrong premise.

### 4.1 `EP·E` reachability — this author said "impossible", it is live

Claim made: *"every `epEvent.sessionsSince` is ≥ 29, so no row can satisfy EP·E."*
**Wrong.** The 29..42 figure came from a `Counter` over an epEvent **dict's keys** — a
field-presence count proving all 14 keys exist on 1,944 rows — and was read as a distribution
over one field's **values**.

Re-derived with `tools/sb_ep_age_reconcile.py`: `epEvent.sessionsSince` equals the age derived
from `filingSession` against `DATA.sessionDates` with **delta 0 across all 1,944 rows**; the
feed's newest filing is `2026-09-21` (4 sessions before the `2026-09-25` session, i.e.
**fresh**); 11 rows clear the ≤10-session test; **7 `EP·E` chips render**. A false explanatory
comment written into `app.js` on the strength of the bad reading has been replaced.

### 4.2 `rme250` — not a persistence measure

`rme250` is a rank of **normalised extension** to a moving average (`build_theme_matrix.py`
~:4250-4259), **not** consecutive bars above a 200-EMA. Do not describe it as persistence.

### 4.3 Glyph totals are NOT payload totals

The Map renders **one card per industry — 187 cards, 1,305 chips — out of 2,576 payload rows
(50.7%)**, and there is **no collapse control** (clicking all 50 available expand buttons left
the chip count unchanged at 1,305). So DOM glyph counts are necessarily lower than the
payload-wide Python mirror (EP 19, IPO 202, E 11, ■ 1,090 in `sb_glyph_expected.py`).
Unrendered rows cannot carry a glyph. **This is not a defect**; it is the correct denominator.
Do not "fix" the difference by changing thresholds.

### 4.4 A withdrawn tool — do not rebuild it

`tools/sb_sync_js.cjs` (a fast JS-verification path) was written, briefly used, and
**withdrawn as unsound**:
`app.js` is not standalone — it depends on builder placeholders
(`build_theme_matrix.py:9394-9395` substitute `__PAYLOAD_JSON__` and
`<!-- __INLINE_SCRIPTS__ -->` into the *shell*), and the inlined "block" is a multi-file
bundle: the anchor-bounded region held ~279,687 chars while `ui/js/app.js` alone was
~499,417 chars at that moment (503,931 bytes today), so replacing the region with one file
removes its neighbours.
Patching just `app.js` produced `__PAYLOAD_JSON__ is not defined`, then
`ReferenceError: STATE is not defined`, and silently deleted neighbouring scripts.
Rationale retained in `tools/SB_SYNC_JS_WITHDRAWN.md`. **The build is the only JS path.**

---

## 5. A defect this wave introduced, and the lesson

The first `EP`/`■` revision indexed `picked[1][1]` unconditionally:

```js
// BROKEN — threw for every chip whose only glyph was ■
glyphsHtml = `<span class="chip-glyphs">${picked[0][1]}${paired ? "&middot;" : ""}${picked[1][1]}</span>`;
```

`glyphOrder.slice(0,2)` returns a **one-element** array when only `■` applies, so `picked[1]`
is `undefined` and reading `[1]` on it throws
`TypeError: Cannot read properties of undefined (reading '1')` inside `chip()`. Because
`chip()` is called for every chip, **the entire Map render failed** — not one chip, the whole
screen.

**`node --check` passed the whole time.** It parses; it does not execute. The fault was only
visible by cold-loading a built artifact and reading the console. Fixed by joining the picked
glyphs instead of indexing, and `sb_verify_glyphs.cjs` now treats **any** console error as a
hard failure so this class cannot pass silently again.

**Rule for the next tool: for any change inside a render path, `node --check` is not
evidence. The evidence is a cold-loaded artifact with a clean console.**

---

## 6. Where the discovery strip stands

`Moves worth inspection` is built (`ui/js/today.js:351` `renderDiscovery()`, invoked at :672
between `renderT2` and `renderP`) and was DOM-verified earlier at 7/7: row 1 =
`SUGAR BURST 13/28 · 8 THRUST · 13/28 LIQUID`, row 2 KABRAEXTRU, row 3 ESDS, row 4 TBZ,
row 5 BODALCHEM; strip sits before "Plans tonight"; no expectancy/win-rate wording; 187 cards,
1,305 chips, 0 console errors.

The new artboard `design/previews/screens/01b_Moves_strip_closeup.png` (landed **after** the
discovery brief) is the authority for this panel. Its left column is **annotated legend**; its
six right-hand bullets are the field contract. Measured deviations:

| # | artboard requires | built strip does | status |
|---|---|---|---|
| 1 | a **multi-clock glyph** — c7/c21/c63/c126 as 4 bar ticks (spec `:158` names it) | **now draws it** (`clockGlyph` in `today.js`; the four exact values moved into its tooltip) | **written, unverified** |
| 2 | lane A `DISCOVERED`, lanes B/C `OBSERVED` | **now prints `.disc-marker`** per lane | **written, unverified** |
| 3 | plan state = the row's own `stage`/`planFamily`, e.g. `forming (BASE_ON_BASE)` (spec `:59`: "the TODAY row showing only the strongest two reasons and a timing state") | **now prints that vocabulary**, with `unknown` kept distinct from a refusal | **written, unverified** |
| 4 | missing `distHi` prints literal `unknown` | **now `high unknown`** | **written, unverified** |

Details of the four implementations are in **§11**.

Two artboard items are **deliberately not adopted** — do not "fix" these without an owner ruling:

- **The `new`/`moved` arrow.** The artboard's own text says it must read `unknown` "because
  this single-session payload has no prior-session strip to diff against (honest gap, not
  fabricated)". A move marker with no previous ranking is exactly the fabrication the brief
  forbids.
- **The 9px marker size** (`newsprint.css:316`). The add-on bars sub-11px twice —
  `:281` "No shrinking labels below 11px to make things fit; hide or truncate with a tooltip
  instead" and `:205` "the 50 tiny-label hits: minimum 11px". This strip regressed `tiny`
  0 → 20 at 10px, measured. Drop the **boxed** badge treatment to match the artboard's
  plain-text look; **keep the 11px floor.**

---

## 7. Next steps, in recommended order

### 7.1 HIGH — card / plan graphics (the owner's live ask)

Owner, verbatim: *"why can't the cards be visualized better with graphics rather than raw
text? the entry/exit etc is also so bland?"* and *"there could be even more metrics from the
different TV indicators … stuff like we discussed before ADRMAX etc?"*

This is a **rendering gap, not a data gap.** Measured coverage in the current payload:

| field | rows filled | what it can draw |
|---|---|---|
| `planPivot` / `planStop` / `planTarget` | 1,033 / 1,033 / 1,020 | entry / stop / target as ticks on one price ruler |
| `planFamily` | 1,041 | the real family label (`BASE_ON_BASE`, `MA_PULLBACK`, …) |
| `atrp14` / `atrp20` | 2,550 / 2,550 | ATR-extension gauge and distance bands |
| `adr20` | 2,535 | ADR% context |
| `ema10S` / `ema20S` / `ema50S` | 2,576 each (series) | 21-DMA structure bands |
| `rmv` | 2,550 | the existing volatility rating, **currently unused in the UI** |
| `rmvZones` | 2,287 | VCP tightness zones as dated spans |
| `clRange` / `rangeUtil` | 2,576 / 2,546 | the close-location bar — *the* reason entry was withheld |
| `baseHi` / `baseLo` / `stage` | 2,309 / 2,309 / 2,287 | base box and stage shading |
| `grpBurst` / `grpBurstN` / `grpBurstOf` | 44 / 2,552 / 2,552 | burst-share bar + member dot strip |

Suggested build order (each is independently shippable, and #1 alone answers most of the
complaint):

1. **Price ruler** — stop / entry / target / close as four ticks on one bar, risk and reward
   legs drawn to scale. `planStop` and `planTarget` already bracket `planPivot`; **no new maths.**
2. **Close-location bar** — `clRange` as a 0–100 % band with a marker at the close. This is the
   withheld-entry reason, today buried in a sentence.
3. **ATR-extension gauge** — `(close − MA)/ATR` from `atrp14` + `ema20S`; this is the
   ADRMAX-family reading that currently reaches the user as no visual at all, despite the build
   already computing `[adrmax] THRUST_ADRMAX_V1: 2908 rows scored`.
4. **Multi-clock glyph** (§6 item 1) and the **burst-share bar + member dot strip**.

Constraints: this is the **plan card inside the Map/Cards surface**, so §3.1 Cards/Flow parity
rules and the "do not change plan maths" boundary both apply. Do **not** change stops, sizing,
targets or refusal semantics to make a chart look better.

### 7.2 HIGH — close the §6 discovery-strip gaps

Small, contained, and each is separately verifiable. Items 1–4 in the §6 table. Prefer the
multi-clock glyph first, since it is also item 4 of §7.1.

### 7.3 Later — indicators folder

`indicators/README.md` is already a two-register catalogue of 34 Pine scripts, and several
corresponding columns are **already computed** (`rmv`, `atrp*`, `adr20`, `qRatio`/`dRatio`,
`z`, `eff20`/`rturn20`/`tradesRel20`, `closeVsVwap`, plus the ADRMAX line above). Prefer
**rendering** these over ingesting new ones.

Genuinely new features need engine work and belong in the **Lab**, not the UI — e.g.
`clean_volume_suv.txt` (SUV/VASUV/CumSUV needs a volume z-score the payload lacks),
`chop.txt` (no choppiness column), `persistency.txt` streaks, and
`21dma_structure_cycle_counter` (per-stock run-length z-score). **Do not smuggle these into
the UI**; they are Lab rows with their own validation (`design/MERICOURT_SCRIPTS_REVIEW_2026-09-27.md`
rows 54–74, `design/knowledge/PRIMETRADING_GAP_ANALYSIS_2026-09-27.md` rows 75–82).

### 7.4 Blocked — needs the owner, do not start

| item | blocked on |
|---|---|
| Spec §4 **D3** corporate-family grouping | a verified, **dated ownership source**. Must not group by ticker spelling. |
| Spec §5 **G2** engine repair | owner decisions **D1** (closing-price fills) and **D2** (corporate-actions download). |
| Canonical `market_map_<session>.html` release | owner Checkpoint A; this wave only ever built the preview. |
| Nightly scheduling | `run_nightly.ps1` has never been run and is not scheduled. |
| IPO identity refresh | has **no non-interactive path**. |

---

## 8. What is NOT verified (do not inherit as fact)

- **`desk_audit.cjs` has not been re-run since the glyph change.** The earlier 10/10 pass and
  `TODAY tiny 0 overlaps 19` were measured on the *pre-glyph* build. Re-run before claiming
  the current artifact is audit-clean.
- **`visual_audit.cjs` has never been run** on the preview; the paint/explore/mode-parity/
  journal probes hard-code the canonical file.
- **Filled-`EP` hover** is confirmed from the stylesheet and the computed style of the marker,
  but was not exercised by hovering an actual `EP` chip. Blue-glyph hover *was* exercised.
- **`E_market` overlaps rose 1 → 6** on the discovery build and is **uninvestigated** (Map is a
  protected surface).
- **Breadth is not stale** (measured: `breadth.dates` and `mbiDays` both last 2026-09-25, 0
  behind). Stale feeds are: intel/surveillance 2026-09-23 (2 behind), track record 2026-09-22
  (3), earnings `epEvent` 2026-09-21 (4). Cause: the nightly runner was never run.
- **`■` density.** 1,109 of 2,576 payload rows carry a non-EP setup, so the marker is broad by
  construction. It is implemented exactly as §6.3 specifies. Narrowing it is an **owner
  decision**, not something to silently tighten.
- **Mapping proposal not applied.** 30 unmapped symbols were analysed; 6 are a one-whitespace
  join bug (`'Telecom -  Equipment & Accessories'` double-space vs the workbook's single
  space), 2 have labels with no hierarchy entry, 22 have no local source. Fixing it is a
  **data-source change** needing the owner's OK and its own before/after build.
- **Burst has no forward-return test.** The engine basis remains flagged **NOT SAFE**;
  `burstValidated` is and stays `false` (44 rows carry `grpBurst=BURST`, display only).

---

## 9. Owner constraints in force

- **"Laptop only. Do not spend further work on a phone pass."** No mobile claims.
- **Visual treatment only** unless the owner authorises otherwise. No trade calculation,
  ranking, gate, level, risk, readiness, payload or data-source change without explicit
  approval. (The burst engine work was a separately authorised scope lift.)
- **Build to `market_map_preview_signal.html`**, never the canonical
  `market_map_<session>.html`.
- **Three states stay distinct:** "not discovered", "plan withheld", "edge unvalidated".
  `burstValidated: false` is a flag, **not** grounds to suppress an observation.
- **Preserve** Cards and Flow data, renderer, structure, sorting/filtering, and
  click/drill behaviour. Preserve useful Breadth instruments.
- **Never rename DOM ids that audits/tests use** (`#today`, `data-el` T0–T4/P*/M*/R1,
  `#btn-mode-*`, drawer ids). A new panel without `data-el` is safe
  (`desk_audit.cjs` enforces only a *required* set — there is no `--manifest` allowlist flag).
- **Don't shrink labels below 11px** (add-on `:281`, `:205`).
- **Owner work split:** this author owns the wave report + work log; the Codex writer owns the
  discovery/validation review. Respect that boundary.

---

## 10. Two-minute restart checklist

1. `git status` / read this file / read spec §6.1–§6.4.
2. Check for concurrent writers: `Get-CimInstance Win32_Process -Filter "Name='python.exe'"`
   and look for `build_theme_matrix`. **One writer per build.**
3. Hash the artifact and compare with §1 — if it differs, re-run
   `tools/sb_verify_glyphs.cjs` before assuming anything in this file still holds.
4. If you are changing **CSS only**: `tools/sb_shot_today.cjs` (~40 s), skip the build.
   If **JS**: run the full build, then `sb_verify_glyphs.cjs`, then `desk_audit.cjs`.
5. Pick the next slice from §7.1 or §7.2. Do not start §7.4.
6. Append a work-log record (`tools/sb_append_worklog.py` is a working template) with a real
   model signature and a matching `Attribution-ID:` line in the file you name as
   `completion_report`.

---

## 11. IN FLIGHT — the discovery-strip slice (paused mid-work)

**Read this before doing anything else.** The owner paused the session while this slice was
half-verified. The code is finished and in source; the *proof* is not.

### 11.1 What is written, and where

| # | change | file : line | anchor |
|---|---|---|---|
| 1 | `clockGlyph(x)` — the multi-clock momentum glyph | `ui/js/today.js:378` | inside `renderDiscovery`, just after the strip header |
| 2 | `.disc-marker` lane state, `DISCOVERED` vs `OBSERVED` | `ui/js/today.js:466` / `:472` | in the row builder, before the plan badge |
| 3 | plan badge now prints `stage (planFamily)` and keeps `unknown` distinct | `ui/js/today.js:482` | replaces the old `no plan`/`plan withheld`/`plan available` block |
| 4 | facts line: c-window text run replaced by the glyph; `—` → `unknown`; timing printed as unknown | `ui/js/today.js:542-552` | the `else` branch of the `disc-facts` builder |
| 5 | `stage` / `planFamily` carried onto lane B rows | `ui/js/app.js:274` | lane B entry literal, next to `wStageTxt` |
| 6 | `planFamily` carried onto lane C rows | `ui/js/app.js:352` | lane C entry literal, next to `stage:` |
| 7 | `.disc-clocks` / `.disc-clock.na` / `.disc-marker` styles | `ui/css/hero.css:1573` / `:1594` / `:1609` | after `#today .disc-more` |

All seven are confirmed present in **source** (grep counts recorded). None are confirmed in
an **artifact**.

### 11.2 The design decisions baked in — do not "improve" these without cause

- **Bar height is a WITHIN-ROW comparison.** Each bar is that window's `|return|` over the
  *same row's* largest window. Two rows are therefore never compared on absolute scale —
  that would smuggle in a cross-row strength grade the spec does not authorise.
- **A window the payload lacks renders hatched, never zero-height.** Spec D1c: "Missing data
  are unknown, never counted as passing." `0%` is a real return and must not look like
  absence. `c126` is genuinely absent for young listings, so the hatch appears often — that
  is the honest reading, not a bug.
- **An all-zero row floors to 3px, not a full bar.** Without the guard, `abs(v)/peak` is
  `NaN` when `peak === 0` and height would contradict the bar's own up/down class.
- **Timing is printed as `unknown`.** Spec `:72` is explicit: *"Until an ADR-distance/timing
  rule is frozen and replayed, display timing as `unknown` or a raw distance; do not
  manufacture `timely` or `strong, wait` buckets."* The raw `high x%` distance is shown; no
  bucket is invented. If you find yourself adding a `timely` badge, you are violating this.
- **`unknown` ≠ `no ticket`.** "The payload carries no stage/plan family" and "there is no
  plan" are different facts and are kept as separate strings and tooltips.
- **The marker is plain text, not a box, and stays 11px.** The artboard's `.sm-move-marker`
  is unboxed; boxing it would make it compete with the reason badges. The 9px size is
  **not** adopted — the add-on bars sub-11px twice (§6 above) and this strip already
  regressed `tiny` 0 → 20 at 10px once.

### 11.3 The build state at pause — expect a mismatch

A build (**PID 21148**, started `04:23:31`) was running when the owner paused. Source mtimes
against that start time:

| file | mtime | in that build? |
|---|---|---|
| `ui/js/app.js` | 04:22:40 | **yes** (items 5, 6) |
| `ui/css/hero.css` | 04:23:21 | **no** — rewritten to `display: flex` after the build read it |
| `ui/js/today.js` | 04:24:02 | **no** — the 0-peak height guard landed after the build read it |

**The artifact on disk is therefore a mixed state.** Do not treat it as this slice's output.
The build was deliberately **not** killed, because it had already passed its data stages and
killing it mid-write risks a truncated 29 MB artifact.

### 11.4 Exact resume procedure

1. Wait for / confirm the build finished: look for `written : market_map_preview_signal.html`
   in its output, and confirm the artifact mtime is newer than `04:24:02`.
2. **Rebuild once** with the canonical command (§2). `build_theme_matrix.py:8843` reads
   `app.js`, `today.js` and both stylesheets **at build start**, so a build that begins after
   `04:24:02` carries all seven changes.
3. Run the new acceptance probe:
   `node tools/sb_verify_strip.cjs market_map_preview_signal.html --out views/audit/_map_probe/strip.png`
   (set `NODE_PATH` to the playwright dir as in §2's examples). It checks: the glyph exists
   and each bar's height tracks its window; `.na` bars are hatched and never 0px; the
   DISCOVERED/OBSERVED split; the stage/plan-family vocabulary; `high unknown` not a dash;
   `timing unknown` present and no manufactured bucket; nothing under 11px in the strip; and
   **zero console errors** (a console error is a hard failure — see §5).
4. Read the screenshot. Numeric assertions cannot tell you the strip looks right.
5. Re-run `desk_audit.cjs` — it is stale for every build since §1 (report §8).
6. Only then mark the slice done, update `TASKS.md`, and append a NEW work-log record (do not
   edit the existing one; the ledger is append-only).

### 11.5 Probe caveat — verify the probe itself first

`tools/sb_verify_strip.cjs` is **new and has never been run.** Its navigation step clicks
`#nav-today` → `[data-screen="today"]` → `[data-view="today"]` → a visible control whose text
is exactly `TODAY`, and if the screen still has not switched it calls `window.renderToday`
directly, reporting which path it took in `report.nav`. If `stripPresent` comes back false,
**check `report.nav` before concluding the strip is missing** — the likely cause is that none
of those selectors matched, not that the feature is absent. `go()` inside `explore.js` is
**not** exposed on `window`, which is why the probe clicks controls instead of calling it.

### 11.6 Not done in this slice

- The artboard's "strongest two reasons" trim (spec `:59`). The row still shows every
  applicable reason badge. **Not started** — it needs a defined ranking of reasons, which does
  not exist yet, so picking two would be an invented rule.
- The artboard's `new` / `moved up` / `moved down` marker. Still deliberately `unknown` (spec
  `:72` asks for it "from the previous published session"; a single-session payload has no
  previous session to diff). **Not started, and must stay `unknown` until a
  snapshot-to-snapshot comparison exists.**
- The 20-day spark with the frozen-pivot line, and the burst-share bar + member dot strip
  (spec `:158`). **Not started.**
- `desk_audit.cjs` re-run. Stale.
- The card / plan graphics of §7.1. **Not started** — still the owner's biggest open ask.

---

## 12. VERIFY — discovery-strip slice (2026-09-28, SatCodes / Grok Bot)

**Attribution-ID:** `attr-satmaps-signal-wave1-strip-verify-20260928-001`

| check | result |
|---|---|
| Build writer clear | yes (no `build_theme_matrix` at start) |
| Fresh rebuild | `written` path `market_map_preview_signal.html`; mtime **2026-09-28 04:41:21 IST**; 29,633,283 bytes; SHA256 `202EF3F533A01EAFE86101D6EFB566C261965079A3E0DA5B476DFD8F6535041A` |
| Artifact markers (§11.1) | `disc-clocks`, `clockGlyph`, `disc-marker`, `high unknown`, `timing unknown`, `DISCOVERED`, `OBSERVED` all present |
| `sb_verify_strip.cjs` | **PASS** exit 0 — stripPresent true; clocks 3/12; markers 1/4; plan badges `forming (BASE_ON_BASE)`; timingUnknown 3; manufacturedTiming 0; tinyText []; naBarsWithZeroHeight 0; consoleErrors []; nav `#nav-today` switched |
| Screenshot | `views/audit/_map_probe/strip.png` (clocks visible on KABRAEXTRU/TBZ; DISCOVERED on SUGAR; timing unknown printed) |
| `desk_audit.cjs` | supports `argv[3]` HTML filename under SatMaps root (can point at preview). **Not re-run in this verify slice** — deferred to after §7.1 card-graphics rebuild so one audit covers both. |

§7.1 status at this note: price ruler was already implemented in source/drawer and cold-load verified on this same artifact (20MICRONS: risk/reward segments, close tick, 0 console errors; shot `views/audit/_map_probe/price_ruler.png`). Close-location + ATR gauges and Plans-tonight ruler host were then added in source; a second preview rebuild is in flight and will supersede the hash above.

---

## 13. §7.1 card/plan graphics a–c (2026-09-28, SatCodes / Grok Bot)

**Attribution-ID:** `attr-satmaps-signal-wave1-card-graphics-20260928-001`

| slice | status |
|---|---|
| a) Price ruler (stop/entry/target/close, risk/reward to scale) | **Done** — already in drawer; also wired onto Plans tonight cards via `paintPriceRuler(lv, host)`. Cold-load: rulers present, 0 console errors. |
| b) Close-location bar (`clRange`) | **Done** — `#d-clrange` in drawer PLAN; unknown when missing. |
| c) ATR-extension gauge (`atrp14` + `ema20S` + `px`) | **Done** — display identity `(px-ema20)/(atrp14/100*px)`; ±4 ATR track clamp for the needle only; printed value unclamped; unknown when inputs missing. |
| d) Burst-share bar + member dots | **Not started** (multi-clock already in strip). |

Artifact after call-site fix: `market_map_preview_signal.html` mtime **2026-09-28 04:58:42 IST**, SHA256 `FA2F750D8253D9FF2313EF0D83C186284B64C146633CC3DE527DD40BC9980386`, 29,641,513 bytes. Shot: `views/audit/_map_probe/drawer_gauges.png`.

---

## 14. Final artifact + desk_audit (2026-09-28 end of this session)

**Final preview:** `market_map_preview_signal.html`
- mtime **2026-09-28 05:05:15 IST**
- bytes **29,644,442**
- SHA256 `7B98085A39F4A385EA776A07A4DC122703B8EA1DBBE039003A835E6141D54181`

| item | result |
|---|---|
| sb_verify_strip | PASS (same invariants as §12; 0 console errors) |
| Burst-share viz (§7.1d) | PASS — 1 share bar, 28 dots / 13 on, label `13/28 · 46%` (Sugar); count-only (no per-member list in theme payload) |
| Drawer gauges a–c | PASS — ruler + clRange + ATR; 3 Plans-tonight rulers; 0 console errors |
| desk_audit on preview | Ran to `views/audit/_map_probe/desk_preview/report.json` (argv[3]=preview). See report for per-screen tiny/overlap counts — TODAY tiny elevated vs pre-glyph baseline; not treated as strip regression (strip tinyText []). |

**Not started / blocked:** §7.4 items; artboard new/moved arrows; 9px markers; canonical release; strongest-two-reasons trim.

**Known visual defect after §7.1a plan-card rulers:** `desk_audit` TODAY overlaps include risk/reward in-bar labels colliding on the narrow Plans tonight column (e.g. `−₹1750 · 1R × +₹5091 · 2.9R`). Drawer ruler is fine. **FIXED in §15** (CSS-only below-label on `.p-ruler-host`). Not a maths/data defect.


---

## 15. Follow-up — plan-ruler below labels + filled-EP hover (2026-09-28, SatCodes / Grok Bot)

**Attribution-IDs:**
- `attr-satmaps-signal-wave1-plan-ruler-below-20260928-001`
- `attr-satmaps-signal-wave1-ep-hover-dom-20260928-001`

### 15.1 HIGH — Plans tonight ruler overlap (CSS-only)

**Defect (§14):** `desk_audit` TODAY overlaps included in-bar risk/reward labels colliding on the narrow Plans tonight column (e.g. `−₹1750 · 1R × +₹5091 · 2.9R`). Drawer ruler was fine.

**Fix:** CSS-only on `.p-ruler-host` in `ui/css/hero.css` (no JS / no `paintPriceRuler` maths change):
- `overflow: visible` on track + segments
- relocate `.sig-ruler-seg-label` below the bar (`position:absolute; top: calc(100% + 6px)`)
- stack reward under risk (`top: calc(100% + 28px)`) so the two long strings never share a row
- same stacking for any JS `.sig-ruler-below-label` (`is-reward` at `top: 48px`)
- extra `.sig-ruler` bottom margin for the stacked labels

Delivered via the documented CSS-splice path (`tools/sb_shot_today.cjs` / `tools/sb_followup_ruler_ep.cjs`): source `hero.css` + splice into `market_map_preview_signal.html`. **No full rebuild.**

**Verify:**
| check | result |
|---|---|
| 3 `.p-ruler-host` rulers | present; 6 seg-labels all `belowTrack`; `stillInBar` 0 |
| plan-label geometric overlaps | **0** (was the §14 pair) |
| desk_audit TODAY planish overlaps | **0** (`−₹1750`/`+₹5091` gone from TODAY overlaps) |
| console errors | 0 |
| shot | `views/audit/_map_probe/plans_ruler_below.png` |

### 15.2 MEDIUM — filled-EP hover DOM exercise

Hovered an actual `.chip-glyph-ep` chip (CMLL) with Playwright's real pointer (`page.hover`, not synthetic MouseEvent).

| state | chip bg | EP bg | EP color |
|---|---|---|---|
| rest | `rgb(255, 253, 247)` | `rgb(31, 59, 255)` | `rgb(255, 253, 247)` |
| hover | `rgb(18, 18, 18)` | `rgb(255, 253, 247)` | `rgb(18, 18, 18)` |

Matches newsprint / `hero.css` invert: paper fill + ink text on ink chip. Shot: `views/audit/_map_probe/ep_hover.png`. Probe: `tools/sb_followup_ruler_ep.cjs`.

### 15.3 Artifact after this follow-up

`market_map_preview_signal.html`
- mtime **2026-09-28 05:27:01 IST**
- bytes **29,641,783**
- SHA256 `271ED8248B1BBCCB7DC32967F1DCC8BCA65EB739C1636AF2BD6A0B98D6D7EC1D`
- CSS spliced from current `app.css`+`hero.css` (JS payload unchanged from §14 build)

`desk_audit` re-run → `views/audit/_map_probe/desk_preview_followup/report.json` (TODAY overlaps no longer include plan-ruler risk×reward).

### 15.4 Handoff status — DONE vs owner-gated

| item | status |
|---|---|
| §6.3 glyphs + strip verify + §7.1 a–d | **DONE** (prior slices) |
| Plans tonight ruler below-label (this §) | **DONE** (CSS) |
| Filled-EP hover DOM (this §) | **DONE** |
| `desk_audit` on current preview | **DONE** (followup dir) |
| Artboard new/moved arrows | **OWNER-GATED** — stay unknown until snapshot-to-snapshot exists |
| Strongest-two-reasons trim | **OWNER-GATED** — no ranking defined; do not invent |
| 9px markers (vs 11px floor) | **OWNER-GATED** — deliberately not adopted |
| §7.4 D3 / G2 / canonical release / nightly / IPO interactive | **OWNER-GATED / BLOCKED** — do not start |
| Mapping whitespace join / `■` density / burst forward-return | **OWNER-GATED** |
| `E_market` overlaps 1→6 | **open, Map protected** — do not touch without owner OK |
| `visual_audit.cjs` on preview | **not run** (probes hard-code canonical) |
| Dark mode / theme drawer / mobile | **out of wave** per prior owner constraint |

## 16. §6.2 Slices A+B+C — chip persist / thick cols / drawer clocks (2026-09-28, SatCodes / Grok Bot)

**Attribution-IDs:**
- `attr-satmaps-signal-wave1-chip-persist-20260928-001`
- `attr-satmaps-signal-wave1-thick-cols-20260928-001`
- `attr-satmaps-signal-wave1-drawer-clocks-20260928-001`
- `attr-satmaps-signal-wave1-slice-abc-build-20260928-001`

### 16.1 Slice A — 5-session persistence strip (PASS)

Owner §6.2 verbatim: remove single `--ret-mag` underbar (already gone); replace with 5 equal cells, 2px gaps, oldest→today from **`getStockCandles` last 6 closes** (not `r.seq`); tooltip 5 dates + %; skeleton then candle-ready repaint.

| check | result |
|---|---|
| `#cards-map-slot .chip` | 1305 |
| `.chip-days` | 1305 (allFive cells) |
| `data-persist=ready` | 1304 (1 skeleton / no candles) |
| tooltips with dates + % | 1304 |
| flat / miss / coloured cells | 750 / 17 / 5758 |
| console errors | 0 |
| shot | `views/audit/_map_probe/chip_persist_strip.png` |

Helpers: `chipPersistCells` / `paintChipDaysEl` / `fillVisibleChipDays` hooked from `initCandleStore`. Glyphs E/IPO/EP/■ untouched.

### 16.2 Slice B — thick day-columns (PASS)

| surface | change |
|---|---|
| Plans tonight mini | CSS for `.p-chart-col-*` + shaded `.p-chart-*-band` / 2px edges (JS already emitted cols) |
| Masthead >50DMA | `pulseSparkSvg` polyline → thick cols; width 100; gap-aware ≥60% slot |
| Radar row spark | dashed trigger/stop → 12% shaded bands + 2px edge; in-range stop band added |
| Full drawer candle | unchanged (thin/candle allowed) |

Verify: plan cols 60, bands 6, edges 6, legacyDashed 0; pulseCols 20, pulsePoly 0.

### 16.3 Slice C — drawer multi-clock (PASS) — inventory pick

| candidate | status before this slice |
|---|---|
| Health feed freshness timeline | **missing** (track/intel text only) |
| MBI bullet charts + 20-day heat | blocks still plain; **t3 ribbon already present** |
| Stock drawer multi-clock | **missing** ← implemented |

`paintDrawerMultiClock` reads `c7/c21/c63/c126`; host `#d-multi-clock`; same within-row peak encoding as discovery glyph. Verified 4 bars + labs; title carries all four windows.

### 16.4 Artifact

`market_map_preview_signal.html`
- mtime **2026-09-28 07:36:06 IST**
- bytes **29,656,809**
- SHA256 `BCF1E74F38FB9C9F89581D2B3F69D2FF3CEA1F6D83E1D65760153A60DD8DCE61`
- build: Python 3.14 `build_theme_matrix.py --no-history` + pulse-width surgical splice

### 16.5 Still open / owner-gated (unchanged from §15.4)

Artboard new/moved arrows; strongest-two-reasons; 9px markers; §7.4 D3/G2/canonical/nightly; GSAP/d3 product library; MBI bullets; feed freshness timeline; participation waffle; theme bump chart; `E_market` overlaps.

## 17. §6.2 Slices D/E/F (+ G gap) - bullets / freshness / waffles (2026-09-28, SatCodes / Grok Bot)

**Attribution-IDs:**
- `attr-satmaps-signal-wave1-mbi-bullets-20260928-001`
- `attr-satmaps-signal-wave1-feed-freshness-20260928-001`
- `attr-satmaps-signal-wave1-participation-waffle-20260928-001`
- `attr-satmaps-signal-wave1-theme-bump-gap-20260928-001`
- `attr-satmaps-signal-wave1-slice-defg-build-20260928-001`

### 17.1 Slice D - MBI bullets + T3 heat (PASS)

| check | result |
|---|---|
| `.mbi-bullet` | 6 |
| `.mbi-bullet-fill` / marks | 6 / 6 |
| hover titles with rule | 6 |
| values (session 2026-09-25) | 80, 54, 60.6, 87.3, 63 NH, 302 |
| `.today-t3-heat` cells | 20 (existing ribbon, stepped; not duplicated) |
| console errors | 0 |
| shots | `views/audit/_map_probe/mbi_bullets.png`, `mbi_t3_heat.png` |

Plain colour squares replaced. Threshold bands = `MBI_THRESHOLDS` from `tools/mbi.py`.

### 17.2 Slice E - feed freshness timeline (PASS)

| feed | as-of | vs build 2026-09-25 |
|---|---|---|
| Market / breadth session | 2026-09-25 | aligned |
| Surveillance | 2026-09-23 | 2 behind |
| Track record | 2026-09-22 | 3 behind |
| IPO identity | 2026-09-21 | 4 behind |

Stale segments hatched. Shot `feed_freshness_timeline.png`.

### 17.3 Slice F - participation waffles (PASS)

| series | pct | filled/100 |
|---|---|---|
| above20dma | 35% | 35 |
| above50dma | 37.7% | 38 |
| above200dma | 46.6% | 47 |

Shot `participation_waffles.png`. 11px floor OK.

### 17.4 Slice G - theme bump chart (SKIPPED — data gap)

Payload inventory:
- `themeRanks`: single overall rank per theme name
- per theme: `rankRs20`, `rankRs63`, `rankDelta5d` only
- **missing:** rank series across windows **1D / 5D / 1M / 3M**

Per owner rule: do not invent ranks. Gap documented; implement when builder emits multi-window ranks.

### 17.5 Artifact

`market_map_preview_signal.html`
- mtime **2026-09-28 07:47:30 IST**
- bytes **29,677,876**
- SHA256 `BDD578F1800A6EF80E2B20E829AA3FC16262349A424AEDCD82F8DEF0FB6F2C55`
- build: Python 3.14 `build_theme_matrix.py --no-history --out market_map_preview_signal.html`
- pulse-width already in `app.js` (no post-build splice)

### 17.6 Still open / owner-gated

Artboard new/moved arrows; strongest-two-reasons; 9px markers; §7.4 D3/G2/canonical/nightly; GSAP/d3 product library; **theme bump chart (needs rank series)**; remaining §6.2 theme-drawer small-multiples (**closed in §18**); E_market overlaps.

## 18. §6.2 Theme drawer small multiples (2026-09-28, SatCodes / Grok Bot)

**Attribution-ID:** `attr-satmaps-signal-wave1-theme-drawer-20260928-001`

### 18.1 Built (PASS)

Owner-approved §5.17 clickable theme analytics drawer + §6.2 small multiples table. Visual only on existing theme/member/RRG fields.

| check | result |
|---|---|
| open path | card `.cardhead .row1` click / Enter; chip click still opens stock drawer |
| wipe / stagger | `.sig-wipe` + `.td-sec` stagger; reduced-motion snaps |
| RS strip 1D–63D | 4 cells from `medianRel1d/5d/20d/63d` |
| member-return dots | dispersion strip; click → stock + `‹ Theme` back |
| participation waffle | theme-scoped from member `above20/50/200`; LOW_SAMPLE → n/a |
| setup-family stack | Breakout / Pullback / EP / IPO / Other from setups/planFamily/ipo |
| leaders/laggards slope | top 5 / bottom 3 by `rs63Pctile`; c63% → window % |
| parent RRG tail | drawn when `DATA.rrg.sectors` matches `theme.sector` |
| seasonality heat-ring | **omitted** — Lab row 83 not present as shadow; footer + TIMING note |
| verify | `tools/sb_verify_theme_drawer.cjs` exit 0 |
| probe theme | Pharmaceuticals (n=128) · Healthcare › Pharmaceuticals |
| fonts | minFont 11 |
| console | [] |
| shots | `views/audit/_map_probe/theme_drawer.png`, `theme_drawer_full.png` |

### 18.2 Artifact

`market_map_preview_signal.html`
- mtime **2026-09-28 08:04:56 IST**
- bytes **29,713,042**
- SHA256 `725914E0284E085B4EBF83095A4A15C476188AA566CC8F04287405C4D251ED13`
- build: Python 3.14 `build_theme_matrix.py --no-history --out market_map_preview_signal.html`

### 18.3 Remaining §6.2 required visuals (inventory after this slice)

| item | status |
|---|---|
| Theme drawer small multiples (this slice) | **PASS** |
| Theme ranking bump chart (1D/5D/1M/3M) | **SKIPPED** — no multi-window rank series (Slice G) |
| Seasonality month heat-ring (row 83) | **OMITTED** — not in payload as shadow |
| Record outcome beeswarm | **still missing** — next unblocked candidate (`DATA.outcomes` / trackRecord exist; no beeswarm painter yet) |
| Setups mini-candles polish | **partial** — R2b mini-candles already mount; polish vs artboard 08b not done |
| RRG multiples toggle | **still missing** |
| Artboard new/moved arrows; 9px markers; §7.4; GSAP CDN | **owner-gated / hard-disallowed** |

### 18.4 Still open / owner-gated

Artboard new/moved arrows; strongest-two-reasons; 9px markers; §7.4 D3/G2/canonical/nightly; GSAP/d3 product library; theme bump chart (needs rank series); Record beeswarm; Setups mini-candles polish; RRG multiples; `E_market` overlaps.

## 19. §6.2 Record beeswarm + Setups mini polish + RRG multiples (2026-09-28, SatCodes / Grok Bot)

**Attribution-ID:** `attr-satmaps-signal-wave1-bee-setups-rrg-20260928-001`

### 19.1 Built (PASS)

| check | result |
|---|---|
| Record beeswarm | SVG dots by published fwd return % of p0 (closed horizon, prefer h5); labelled **not** a stop-distance R-multiple |
| Calendar rail | `#tr-cal-rail` — 131 day cells, size∝n, colour by median closed h5; click selects day |
| Family multiples | 4 panels EP / IPO / PULLBACK / SQUEEZE |
| Day click FLIP | first/last invert/play on `.tr-bee-dot` (no GSAP CDN); reduced-motion snaps |
| Open-only newest day | falls back to published closed days with honesty note |
| Stale note | record ends 2026-09-22 vs build 2026-09-25 — rendered honestly |
| Equity curve | **not drawn** (no edge claim) |
| Setups mini-candles | cand-row `cr-spark` + trigger/stop bands; 435/437 with levels |
| Family glyph | `.sc-fam-glyph` EP/IPO/PB/SQ on rows (437) + expanded card |
| Row hover expand | spark 40→72px re-paint (`cr-spark-exp`); expanded card R2b intact |
| RRG multiples | `#cb-rrg-multiples` → 12/12 panels; caption 11px; was already in shell (§18.3 corrected) |
| fonts | minFont 11 |
| console | [] |
| verify | `tools/sb_verify_bee_setups_rrg.cjs` exit 0 |
| shots | `record_beeswarm.png`, `record_beeswarm_fams.png`, `setups_mini_candles.png`, `rrg_multiples.png` |

### 19.2 Artifact

`market_map_preview_signal.html`
- mtime **2026-09-28 08:35:08 IST**
- bytes **29,737,731**
- SHA256 `1D7200C713A2415AA1A2E41B4B2C3C31F4B35F81D25254F87AA1E73B70AD77D0`
- build: Python 3.14 `build_theme_matrix.py --no-history --out market_map_preview_signal.html`

### 19.3 Remaining §6.2 required visuals (inventory after this slice)

| item | status |
|---|---|
| Theme drawer small multiples | PASS (§18) |
| MBI bullets / waffles / freshness / drawer clocks / chip persist / thick cols | PASS (earlier) |
| Theme ranking bump chart | SKIPPED — no multi-window rank series |
| Seasonality month heat-ring | OMITTED — not in payload as shadow |
| Record outcome beeswarm | **PASS** (this slice) |
| Setups mini-candles polish | **PASS** (this slice) |
| RRG multiples toggle | **PASS** (verified; already present) |
| Artboard new/moved arrows; 9px markers; §7.4; GSAP CDN | owner-gated / hard-disallowed |

### 19.4 Still open / owner-gated

Artboard new/moved arrows; strongest-two-reasons; 9px markers; §7.4 D3/G2/canonical/nightly; GSAP/d3 product library; theme bump chart (needs rank series); `E_market` overlaps; track-record refresh (stale vs build session — disclosed, not silently backfilled).

## 20. G5 inventory / pass-check prep (2026-09-28, SatCodes / Grok Bot)

**Attribution-ID:** `attr-satmaps-g5-inventory-20260928-001`  
**Full write-up:** [`design/G5_INVENTORY_2026-09-28.md`](G5_INVENTORY_2026-09-28.md)  
**Shots/report:** `views/audit/_map_probe/g5_inventory/`

### 20.1 Result

Cold-load `tools/sb_g5_inventory.cjs` against current preview (SHA256 `1D7200C713A2415AA1A2E41B4B2C3C31F4B35F81D25254F87AA1E73B70AD77D0`, unchanged from §19):

| DONE | MISSING | SKIPPED | Survival Flow/Map/Breadth/RRG | Recording | Console |
|---:|---:|---:|---|---|---|
| 17 | 0 | 1 (theme bump) | all DONE | `g5_motions_approx10s.webm` CAPTURED | [] |

### 20.2 Tables (§6.2)

- **Existing advanced visuals:** Flow, Map, Breadth, RRG, Theme cards, Stock drawer, Masthead — all **DONE** with named shots.
- **Required new visuals:** MBI bullets, waffles, regime ribbon, Moves strip, theme drawer, drawer clocks, setups mini-candles, record beeswarm, feed freshness, chip persist — **DONE**. Theme ranking bump **SKIPPED** (data gap). Seasonality still **OMITTED**.
- **(b) Survival:** side-by-side vs `signal_wave0_baseline` copies in `g5_inventory/baseline_*.png` — no dropped violin beeswarm / treemap / breadth instruments / RRG tails.
- **(c) Recording:** Playwright webm of key motions; motions list in inventory doc.

### 20.3 Not started (per owner / hard-disallow)

§7.4; GSAP CDN; new/moved arrows; invent theme ranks/seasonality; Night Edition contrast §6.2(d).

### 20.4 Checkpoint A

**Ready to request from owner: YES** (inventory prep complete for feasible items).  
Formal Checkpoint A still needs owner quotation; Night contrast not run; bump/seasonality data gaps remain disclosed.


---

## 21. Chip overflow + collapsible tonight rail (2026-09-28)

**Attribution-ID:** `attr-satmaps-chip-rail-20260928-001`  
**Status:** DONE on preview · Checkpoint A still **not** claimed · canonical not rebuilt.

### Owner ask
1. Fix tags overlapping / out of border on tonight screen (dashed green z-coil chips + Plans ruler ₹/R labels).
2. Make the right session column (`#today-rail`) collapsible so more theme cards show.

### What changed

| file | selectors / symbols | change |
|---|---|---|
| `ui/css/hero.css` | `.chip.z-ext/.z-coil/.z-os` | `outline`+`outline-offset` → inset `border` (solid/dashed) + `box-sizing:border-box`; chip `overflow:hidden`; `.chips` gap/padding 10px |
| `ui/css/hero.css` | `.p-ruler-host` | `overflow-x:clip`; label max-width + ellipsis; track `overflow:hidden` |
| `ui/css/hero.css` | `.today-hero-layout.rail-collapsed`, `.today-rail-toggle` | collapse to 32px strip; 5-col chips when collapsed; sticky toggle |
| `ui/css/app.css` | `.chip.z-*`, `.themeribbon`, `.themepill` | base inset borders; ribbon `overflow-x:auto`; pills `flex:0 0 auto` + truncate |
| `ui/js/app.js` | `paintPriceRuler` → `clampRulerLabels` | after paint, shift absolute labels that would spill past the ruler wrap |
| `ui/js/explore.js` | `ensureTodayRailToggle` / `applyTodayRailCollapsed` | inject toggle; persist `localStorage["satmaps.todayRailCollapsed"]`; default expanded; keep `#today` DOM |
| `tools/sb_verify_chip_rail.cjs` | (new) | cold-load acceptance probe |

### Artifact
| item | value |
|---|---|
| File | `market_map_preview_signal.html` |
| SHA256 | `3217CE103EFDF14DB2C83F6AB78A1BD465748014A5400B9F15C1C7C09AF1A5FA` |
| Bytes | 29,745,045 |
| mtime | 2026-09-28 10:22:58 IST |
| Build | `--no-history` · session `2026-09-25` · `sec_bhavdata_full_25092026.csv` |

### Cold-load evidence (`tools/sb_verify_chip_rail.cjs`)
- console errors: **0**
- z-chips: 583 · outline style **none** · all inside card · neighbor gap **10px**
- ruler hosts: 3 · left spill past host/card **0** (`overflow-x:clip` + clamp)
- rail: expanded 440px / cards 1000px / 2 cols → collapsed **32px** / cards **1408px** / **3 cols**; LS=`1`; re-expand restores `#today` (15 children, plans present)
- min sampled font: **12px** (11px floor held)

### Shots
`views/audit/_map_probe/chip_overflow_fix/`
- `chips_zcoil_no_outline_spill.png`
- `plans_ruler_labels_inside.png`
- `rail_expanded.png`
- `rail_collapsed_more_cards.png`
- `report.json`

### Residual risk
- Very long R labels may still be **ellipsis-truncated** or horizontally clipped by `overflow-x:clip` on the host; they no longer paint past the plan-card chrome. Right-side layout boxes can still measure wider than the host while clipped.
- Collapse is wired on the signal tonight layout path (explore `mountHeader`); other themes sharing hero.css pick up the same selectors when `data-theme="signal"`.
- **Checkpoint A not requested / not claimed.** Do not rebuild canonical HTML.

### Not touched
Trade maths, ranking, gates, payload, data sources, §7.4, GSAP CDN, Night contrast, arrows/ranks/seasonality.


---

## 22. STATUS — owner unlock + bhav scan + canonical IN PROGRESS (2026-09-29)

**Written:** 2026-09-29 01:27 IST  
**Model:** SatCodes (Grok Bot)  
**Host:** sat10ic  
**Attribution-ID (docs status):** `attr-satmaps-status-satcodes-20260929-001`  
**Attribution-ID (canonical+bhav work):** `attr-satmaps-canonical-bhav-20260929-001` (**CLOSED** 2026-09-29 01:31 IST)  
**Spec mirror:** `design/SATMAPS_V1_CONSOLIDATED_SPEC_2026-09-28.md` §13  

### 22.1 Owner go

Owner unlocked: (1) overwrite canonical `market_map_<session>.html` with Signal preview look; (2) today's bhavcopy scan. Checkpoint A conditional go → canonical path unlocked. Full formal Checkpoint A receipt pack still **partial**.

### 22.2 Bhavcopy outcome

| Date | Result |
|---|---|
| 2026-09-26 (Sat) | `not_published` 404 |
| 2026-09-28 (Mon) | **downloaded** `sec_bhavdata_full_28092026.csv` · 399768 B · sha256 `e8c487d91661ed1618dd9f2b448dff05fc90343f1a107969bf03538598e21739` |
| 2026-09-29 (Tue, calendar today) | `not_published` 404 at ~00:57 IST (overnight; expect ~18:00 IST) |

**Session used for canonical:** `2026-09-28` (newest available).

Commands:

```text
C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe tools\fetch_bhavcopy.py --date 2026-09-28
C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe tools\fetch_bhavcopy.py --date 2026-09-29
```

### 22.3 Canonical rebuild

```text
python -u build_theme_matrix.py
  --file C:\Users\satta\Downloads\koreanguy\data\bhavcopy\sec_bhavdata_full_28092026.csv
  --out  C:\Users\satta\Downloads\koreanguy\SatMaps\market_map_2026-09-28.html
  --no-history
```

(Python 3.14; absolute paths; same pipeline family as preview SHA `3217CE…`.)

| Attempt | Result |
|---|---|
| A — PS Tee-Object → `logs/canonical_build_20260928.log` | Process exited **without** writing `market_map_2026-09-28.html` (stderr warning / pipeline hazard). |
| B — cmd redirect → `logs/canonical_build_20260928_b.log` | **DONE** exit 0 · SHA `7C8BF6FED573C63A528287F4A73E5D4E71DE9ACD09766B7EFCCFA2003789972D` · 29,797,110 B · 2026-09-29 01:29:50 IST |

**Pending on finish:** SHA256 + bytes + mtime; cold-load verify; append worklog `attr-satmaps-canonical-bhav-20260929-001`; mark TASKS `[x]`.

### 22.4 Still DONE on preview (unchanged SHA)

`market_map_preview_signal.html` SHA256 `3217CE103EFDF14DB2C83F6AB78A1BD465748014A5400B9F15C1C7C09AF1A5FA` · 29,745,045 B · 2026-09-28 10:22:58 IST · session 2026-09-25. Chip-rail / §6.2 / G5 inventory prep as in §§16–21. **Do not** claim those as closed on the new canonical until cold-load of `market_map_2026-09-28.html`.

### 22.5 PENDING (same list as spec §13.4)

Canonical cold-load; 2026-09-29 bhav when published; Night contrast; theme bump / seasonality skips; §7.4 / GSAP / arrows / 9px; full Checkpoint A receipt; track-record freshness.



### 22.6 CLOSE — canonical `market_map_2026-09-28.html` landed

**Written:** 2026-09-29 01:31 IST · SatCodes (Grok Bot) @ sat10ic · Attribution-ID `attr-satmaps-canonical-bhav-20260929-001`

| Field | Value |
|---|---|
| Path | `C:\Users\satta\Downloads\koreanguy\SatMaps\market_map_2026-09-28.html` |
| SHA256 | `7C8BF6FED573C63A528287F4A73E5D4E71DE9ACD09766B7EFCCFA2003789972D` |
| Bytes | 29,797,110 |
| mtime | 2026-09-29 01:29:50 IST |
| Session | 2026-09-28 |
| Verify | glyphs.cjs exit 0 (1306 chips, 0 console); chip_rail.cjs ALL PASS |
| Attempt A | failed (no write) |
| Attempt B | success exit 0 · log `logs/canonical_build_20260928_b.log` |

Bhav 2026-09-29 still not_published at overnight window; re-scan after ~18:00 IST. Track-record stale vs build session disclosed in build log.

