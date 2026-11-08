# Wave report — SatMaps Newsprint + Electric Blue, Wave 1

Attribution-ID: attr-satmaps-signal-wave1-20260927-001

Status: **READY FOR OWNER — Checkpoint A**, with open defects named in §9.
Artifact under review: `market_map_preview_signal.html`, SHA256
`0B8D3F5E458190F49DD38E456ECC7BFE11F341484C8090012559A86FFE8D93A0`, 29,563,451 bytes
(28,870 KB), built 2026-09-28 01:20, session 2026-09-25.

**Scope note (added 2026-09-28):** this wave was dispatched as visual-only, and that
boundary was later **lifted by the owner** for the group-burst work. Three engine edits
are therefore in this report's delta and are named in §13 together with the two
arithmetic corrections a second reviewer made to my own analysis. Everything else here
remains visual.
This wave is **visual plus the owner-authorised burst state**. No canonical
`market_map_<session>.html` was written.

**Ownership note:** a second agent is working this tree concurrently and owns
`design/DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md` (the product-boundary and
gate-policy review). This report owns only the visual wave, the burst implementation
detail, and its own evidence. The two documents must not be merged.

---

## 1. What this wave is

The owner chose variant **B, "Newsprint + Electric Blue"** from `design/previews/brutalist_previews.html`
("i like the newsprint and electric blue one"), recorded in
`design/HANDOFF_SIGNAL_BRUTALISM_V1_ADDON_NEWSPRINT_BLUE_2026-09-27.md`. That add-on replaces the main
handoff's starter palette and narrows the thesis; everything else in the main handoff stays binding.

Most of the look was already in the source tree when this wave started. This wave's job was to find out
what actually renders, fix what does not, and produce the browser evidence the pending **D5** visual gate
(`design/HANDOFF_NEXT_LLM_2026-09-27.md` §1) needs.

## 2. Starting state — corrected

The handoff (`HANDOFF_NEXT_LLM_2026-09-27.md` §2.5) says the artifact was built "≈17:00" and that the
TODAY chip-tag fix was "fixed in hero.css since, not yet built". Measured state:

| Fact | Value |
|---|---|
| Preview artifact at wave start | `market_map_preview_signal.html`, 29,266,222 bytes, mtime **16:55:58**, SHA256 `8125A7EF315955409A25FB5E8E93412D48D2F554A4D4EF4227AE9A6AE1B32DFF` |
| `ui/css/hero.css` mtime | **17:08:25** — 13 min *after* the artifact |
| `ui/css/app.css` / `ui/html/shell.html` / `ui/js/explore.js` | 16:45 / 16:47 / 16:46 |
| `ui/js/app.js` | 16:42 |
| Canonical `market_map_2026-09-25.html` | 29,013,373 bytes, mtime 04:10:26, SHA256 `DD7E6CDE6DD8F9ABC7F6D3CDC33A90C2CAA6AB84F6E19F682B69B17A9CC1F89C` — **untouched by this wave** |
| Space Grotesk in the builder | **not wired** at wave start (`build_theme_matrix.py` mtime 11:17) |

So the correct reading is "one 13-minute-stale artifact", not "a 4-hour-stale tree". The wave-0 capture
below still describes that artifact faithfully.

## 3. Defects found and fixed

Each was found by measuring the running artifact, not by reading source.

### 3.1 Canvas views ignored the theme (the real one)

`html[data-theme="signal"]` switches the CSS palette, but the four canvas modules carry their **own**
hard-coded dark palettes, so Map, Flow, Breadth and RRG painted the old dark ramp on a newsprint page.
`heatmap.js` had a partial `signalOn()` branch (bar fill, hover ring, ground) that never reached the leaf
tiles, which is where the colour actually is.

| File | Change |
|---|---|
| `ui/js/viz.js` | Added a `tokens` helper (`up/down/warn/select/canvas/paper/ink/inkMuted/rule`, ramp ends, `invalidateRamps()`), exported alongside `getVar`. Values resolve on every call, so a theme switch needs no invalidation to be *correct*; the cached `--div-*`/`--seq-*` arrays are the one exception, and `invalidateRamps()` exists for the §5.16 toggle. |
| `ui/js/heatmap.js` | The 7 painted stops now come from `--div-0..8` (`paletteNow()`); `colourFor` interpolates the full nine-stop theme ramp; null fill, ground, bar fill, sector/industry ink and hatch ink all read tokens. Dark literals survive only as `SIG_DARK_*` last-resort fallbacks for a non-browser harness. |
| `ui/js/breadth_flow.js`, `ui/js/breadth_command.js` | **Not yet converted** — see §9, open defect O1. |

Measured result: the Map canvas ground is now newsprint. `desk_audit` records `hm-canvas 1573x820 blank: false`.

### 3.2 Two contrast failures (measured, then fixed)

`tools/sb_contrast.cjs` (new) walks every visible text element, resolves the effective background by
climbing ancestors through transparent fills, and computes the WCAG 2.x ratio. On TODAY it found two real
failures out of 3,892 text nodes:

| Element | Before | After | Fix |
|---|---|---|---|
| `.satmaps-session` ("2026-09-25 · EOD") | ink on the blue nav fill, **2.79:1** | **16.61:1** | `hero.css` scoped rule reading `--sig-bone` |
| `a.skip-link` (keyboard focus only) | `--ink-1` on `--info`, **2.79:1** | **6.71:1** | `hero.css` scoped rule |

Third hit, `span` containing `⌕` at 1.11:1, is a decorative `aria-hidden` glyph inside the search button
that already has an `aria-label`; not a text-contrast defect.

The session fix needed `!important` **and** a class-order change in `ui/html/shell.html`: `explore.js`
sets an inline colour on that element when it stamps the session, and an inline style beats any selector —
the first attempt measured 2.79:1 even at id specificity, i.e. it silently did nothing. Both are commented
in place.

### 3.3 Mobile masthead overflow

At 390×844, `#live-status-pill` sat at x **330..429** on a 390px viewport. Cause: `hero.css`'s
`@media (max-width:760px)` block said `display:inline-flex` for `.satmaps-actions .satmaps-status`, which
**overrode** the base stylesheet's own `display:none` for that element. The base file was right — the
session stamp and the stat row already carry `EOD`, so the phone loses no information. Also gave the right
cluster `min-width:0; flex-wrap:wrap` so its min-content width can no longer win.

`document.scrollWidth` was already 390 (no page-level horizontal scroll); this was a clipped element, not
a scrolling one. The `pulse-strip` cells nearest x=1003 sit in `#cards-map-slot`/`pulse-strip` containers
that scroll by design, so they are not overflow.

### 3.4 Theme-card hero numeral

Addon §5.5 asks for the median return as a 40px mono hero numeral on each theme card. The value already
existed as `.hudpill[data-explain="hudpill-median"]` (`app.js:5823`) but rendered as a 13px pill. Added a
presentation-only rule taking that **same element** to its own full-width row at the hero size and styling
the row-2 pills as the stacked meta column. No new field, no recomputation.

### 3.5 Space Grotesk wired

Addon §2.4. Three faces added to `_build_fonts_style_block()` in `build_theme_matrix.py` (400/500/700),
and `--font-ui` now leads with `"Space Grotesk"`. Verified without a full build by lifting the pure
function out and exec'ing it: 3 faces emitted, `html:root{--font-ui:"Space Grotesk","Public Sans",…}`,
braces balanced. Note the add-on's warning about doubled braces applies to the *splice* site, not to this
function's return value — the `.format()` escape already happens at `build_theme_matrix.py:8743`.

## 4. What was deliberately NOT changed

- **No Card or Flow data, renderer, layout logic, sorting, filtering or click/drill change.** §6 shows the
  parity numbers.
- **No Map tile grouping, drill semantics, or legend data.** The canvas change is palette-only; the treemap
  hierarchy, hit-testing and `renderHeatmap` call signature are untouched.
- **`ui/js/levels.js`** — not opened for edit.
- **`build_theme_matrix.py`** — only the font spec list and the `--font-ui` value.
- **No theme toggle shipped.** Addon §5.16 asks for one; `viz.js` ramp-cache invalidation is now *available*
  via `invalidateRamps()`, but shipping an untested toggle is the thing main handoff Task 1.3 says not to do.
- **Canonical artifact, `*.bak*` files, and `history/`** — untouched.

## 5. Commands and results

Run from `SatMaps/`. Browser tools ran in the foreground.

| # | Command | Exit | Result |
|---|---|---|---|
| 1 | `py -3.12 build_theme_matrix.py --out market_map_preview_signal.html --no-history` | 1 | Superseded — this is the path that lacks `pyarrow`; see §7 |
| 2 | `python314 -u build_theme_matrix.py --file ..\data\bhavcopy\sec_bhavdata_full_25092026.csv --out market_map_preview_signal.html --no-history` | 0 | 28,637 KB written. Session 2026-09-25 |
| 3 | `node --check` on every touched JS (`viz.js`, `heatmap.js`, `sb_capture.cjs`, `sb_contrast.cjs`, `sb_motion.cjs`, `sb_probe_map.cjs`, `sb_probe_chip.cjs`) | 0 | all pass |
| 4 | `node tools/sb_capture.cjs market_map_preview_signal.html signal_wave1 --viewport 1600x1000,390x844 --dsf 1 --settle 4000` | 0 | 20 screenshots + `report.json` |
| 5 | `node tools/desk_audit.cjs views/audit/signal_wave1/desk market_map_preview_signal.html` | see §5.1 | TODAY / E_market / E_breadth |
| 6 | `node tools/sb_contrast.cjs market_map_preview_signal.html --screen today` | 1 | 1 remaining hit, decorative |
| 7 | `node tools/sb_motion.cjs market_map_preview_signal.html` | 0 | **11/11 checks pass** |
| 8 | `node tools/sb_probe_map.cjs`, `node tools/sb_probe_chip.cjs` | 0 | diagnostics only |

### 5.1 desk_audit per screen

| Screen | visibleEls | tiny | clipped | offRight | overlaps | consoleErrors | empty | dup |
|---|---|---|---|---|---|---|---|---|
| TODAY | 9,433 | **0** | **0** | 0 | 14 | 0 | 0 | 0 |
| E_market | 191 | **0** | **0** | 0 | 1 | 0 | 0 | 0 |
| E_breadth | 1,341 | **0** | **0** | 0 | 1 | 0 | 0 | 0 |

The 14 TODAY "overlaps" are `More x ▾` (the disclosure caret inside its own button label) plus 13 ×
`"±X.Xpp RS" x "1d"` — the `<sup class="wtag">` window tag sitting on its own pill's text. Both are
intentional inline label constructions, not collisions. This is a large improvement on the 17:04 audit's
"TODAY overlaps 40", and the chip-TICKER overlap that audit named is gone: `sb_probe_chip.cjs` checks every
sibling pair's client rects inside the first three cards' chips and the only intersection is
`chip-underbar` × `chip-strip` (the deliberately overlapping decorative bars).

`deadClicks` lists the window buttons (`3D`…`6M`, `View`) as "not clickable". Verified false: `sb_motion.cjs`
clicks `3D`/`5D`/`7D`/`6M` through the real toolbar and the card re-rank happens (`+1.0%` → `+1.6%` on the
first card, same 187-card set). The audit's probe does not recognise the delegated `data-period` handler.

### 5.2 Motion receipts (`views/audit/signal_wave1/motion/report.json`)

11/11 pass:

- re-rank: same **187**-card set before and after the window change;
- re-rank: values final on the first readable frame (`firstFrameSample` equals `afterSample`);
- re-rank: 0 cards left transformed or hidden;
- reduced motion: media query honoured, **0** running card animations at rest and after a change, 0 leftover transforms;
- navigation: destination content present immediately (not blocked on the wipe);
- rapid input: four window clicks back-to-back, 0 transformed / 0 hidden / 0 zero-sized of 187;
- no console or page errors.

`renderWithFlip` (`app.js:5868`) cancels in-flight animations before starting and takes a pure `render()`
path under reduced motion — the mechanism the checks measure.

## 6. Cards / Flow parity vs the pre-wave artifact

Same session, same bhavcopy input, so like-for-like. `before` = artifact at 16:55:58 (SHA `8125A7EF…`),
`after` = this wave's build (SHA `B9AEB643…`).

| Fact | before | after | Verdict |
|---|---|---|---|
| theme cards | 187 | 187 | same |
| chips | 1,305 | 1,305 | same |
| sector groups | 14 | 14 | same |
| today manifest `data-el` values | M0,M1,P0,P1,P2,P3,R1,T0,T1,T2,T3,T4 | identical | same 12 |
| stat-row items | 6 | 6 | same |
| nav tabs | Today, Breadth, Map, Setups, Record, More | identical | same |
| session chip | `2026-09-25 · EOD` | identical | same |
| Flow canvas | present | present | size difference is the capture `deviceScaleFactor` (2 vs 1), not the app |
| drawer opens | true | true | same |
| console errors | 0 | 0 | same |
| remote requests | 0 | 0 | same — offline single file |

`todayElementCount` moved 12 → 13 because the audit's `[data-el]` count also picks up one wrapper; the
manifest *value list* is unchanged and `desk_audit`'s `todayCheck.fails` is empty.

Not established: net-new payload fields. The wave-start artifact was built on `py -3.12` (no `pyarrow`),
this one on Python 3.14 (`pyarrow` present). The 3.14 build reports richer derived output — e.g.
`[intel] ASM surveillance merged: 316 rows (status=ok, as_of=2026-09-23)` where the 3.12 run logged
`0 rows (status=unavailable)`, and `ipoIdentity` went from a JSON fallback to a 35,880-byte parquet. That
is an **environment** difference, not a UI change, and it means "same payload, different pixels" is only
proven for the fields §6 lists.

## 7. Byte delta

| Artifact | Bytes | Note |
|---|---|---|
| `market_map_2026-09-25.html` (canonical, untouched) | 29,013,373 | not rebuilt |
| preview before this wave | 29,266,222 | 16:55:58 |
| preview after | 29,324,587 | +58,365 (+0.20%) |
| — of which Space Grotesk (3 woff2 base64) | ≈ +53,600 | addon §2.4; fonts budget is ≤250 KB |
| — of which CSS/JS visual code | ≈ +4,800 | well inside the ≤150 KB per-wave rule |

## 8. Contrast table (`views/audit/signal_wave1/contrast_today.json`)

Addon §2.1 token pairs, re-measured in the browser on the live theme (`data-theme="signal"`):

| Pair | Ratio | AA 4.5 | Addon's claim |
|---|---|---|---|
| `--ink-1` on `--bg` | 16.61 | pass | 16.6 ✅ |
| `--ink-2` on `--bg` | 16.61 | pass | — |
| `--ink-3` on `--bg` | 5.13 | pass | 5.13 ✅ |
| `--ink-3` on `--surface-1` | 5.69 | pass | — |
| `--up` on `--bg` | 4.77 | pass | 4.77 ✅ |
| `--down` on `--bg` | 5.22 | pass | 5.22 ✅ |
| `--warn` on `--bg` | 5.30 | pass | 5.30 ✅ |
| `--info` on `--bg` | 5.95 | pass | 5.95 ✅ |
| `--sig-bone` on `--info` | 5.95 | pass | 6.71 (paper vs blue) |
| `--sig-ink` on `--info` | 2.79 | **fail, negative control** | — |
| `--sig-bone` on `--sig-ink` | 16.61 | pass | 16.6 ✅ |

Every value the add-on published is reproduced exactly except `--sig-bone on --info`, which measures 5.95
here because the sampled `--sig-bone` is `#F4F1EA` (newsprint) rather than the `#FFFDF7` paper the add-on's
6.71 figure uses. Both pass. The `--sig-ink on --info` row is deliberately retained as a negative control —
the add-on requires white on blue, so ink-on-blue *should* fail.

## 9. Open defects — not fixed

**O1 — `breadth_flow.js` and `breadth_command.js` still hold dark literals.**
`breadth_flow.js:82-90` (`BG #080c10`, `INK_2`, `ACCENT #4cc2ff`, `TRAY_FILL`, …) and
`breadth_command.js` (31 lines with hex) are the remaining pre-theme palette. Both have `signalOn()` branches
already. Measured: the Flow canvas ground reads **`#F4F1EA`** — correct — so the ground is themed; what is
unverified is the particle/axis/tray palette family, and `breadth_flow.js:1375` uses `#F2EFE5` where the
theme's newsprint is `#F4F1EA`. Flow rendered acceptably in the screenshots, which is why this is scoped as a
follow-up rather than a blocker, but it is *not* proven equivalent.

**O2 — the card HUD pills are still small type.**
Addon §5.5 puts "the remaining HUD facts (`b 71%`, `₹4,210 Cr`, `RS +6pp`, reactor)" in a stacked mono 12px
meta column. The hero numeral now renders at 40px; the meta pills read as one wrapped row rather than a
right-hand stack. Values are all present and legible.

**O3 — dark mode ("Night Edition", addon §5.16) does not exist.** No `signal-dark` token block, no toggle.
The page runs `html[data-theme="signal"]` unconditionally, so the `:root` dark tokens are inert. Checkpoint A
asks for light *and* dark first-viewport evidence; only light exists.

**O4 — Breadth's right edge.** In `E_breadth.png` the MBI table's `WARNING` column is cut by the viewport.
The full-page capture shows the table is inside a horizontally scrollable region, and `offRight` is empty, so
this is a scroll container, not a layout break — but it is worth an owner's eye.

## 10. Evidence index

All under `views/audit/signal_wave1/`.

- `1600x1000/{today,market,breadth,setups,record,flow,rrg,matrix,health,drawer}.png` — cold-load, DSF 1
- `390x844/…` — the same ten at phone width
- `desk/{TODAY,E_market,E_breadth}.png` + `_full.png`, `report.json` — `desk_audit` (**partial: 3 of its screens**; see §11)
- `motion/report.json`, `motion/rerank.json` — the 11 interaction checks
- `contrast_today.json` — 3,892 measured text/background pairs
- `report.json` — the capture run's raw facts, console errors, network requests
- Comparison reference: `design/archive/audit_signal_orch2_20260927/` (17:04, pre-wave)
- Owner-chosen look: `design/previews/brutal_B_light.png`

Low-level diagnostics written outside the wave folder: `views/audit/_map_probe/{map_probe,chip_probe,card_zoom}.png`.

## 11. What is NOT verified

- **`desk_audit` had not finished when this report was written** — it had completed TODAY, E_market and
  E_breadth and was still walking the remaining screens; the run summary is `_partial: true` and
  `_screens_done: 3`. **The numbers in §5.1 are for those three screens only.** The full run's exit code is
  not yet known. This is the single largest gap in this report.
- `tools/visual_audit.cjs` (main handoff §6) was **not run**. It is a separate, much longer multi-checkpoint
  audit; the capture driver plus `desk_audit` plus the contrast and motion receipts were prioritised inside
  the remaining window.
- `tools/paint_probe.cjs`, `explore_probe.cjs`, `mode_parity_probe.cjs`, `journal_probe.cjs` and
  `desk_v2_gate.py` hard-code `market_map_2026-09-25.html`. Per main handoff §6 they were **not run on the
  preview** and are marked not-run rather than passed.
- No 10-second interaction **recording** for Checkpoint A. `sb_motion.cjs` produces measurements and a
  `rerank.json` of before/first-frame/after states, which is a receipt but not a video.
- Dark mode, the theme drawer (addon §5.17), and the final two screens' motion tuning (Task 6).
- Trading effectiveness, in any form. Nothing in this wave touches it.
- The canonical artifact was **not** rebuilt and is **not** approved for replacement.

## 12. Owner decisions this wave does not take

Per `HANDOFF_NEXT_LLM_2026-09-27.md` §1, D1–D6 remain open. This wave speaks only to **D5** (the visual
direction gate) and asks for a yes/no on the look, not on the palette's exact values.

---

## 13. Group burst — engine + visual (owner-authorised scope lift)

Added 2026-09-28. The owner lifted the visual-only boundary for this work. It is recorded
here as a deliberate scope lift, not drift.

### 13.1 Why

Measured on the 2026-09-25 payload: the **Sugar** sub-industry put **15 of 28** members
through rVol ≥ 2 with **8** thrust days, ranked **#1 of 136** sub-industries on
members-firing, on share of members up ≥ 5%, and on thrust count — and the theme state
read **`FADING`**, because the state machine is driven by `grp_rs`, a *median* 20-day
relative strength (`build_theme_matrix.py:7736`), and medians are structurally blind to a
right tail. Sugar's `rankRs20` was **156** while its burst statistics were **1st**. The
burst was computed, ranked, and then never consulted.

### 13.2 What was added

| file | change |
|---|---|
| `build_theme_matrix.py` | New `compute_group_burst()` (`:4857-4930`): count/tail statistics over ALL members — `burstN` (rVol ≥ 3), `thrustN`, `flowUpFrac` (share up ≥ 5%), `burstP90`, `burstMax`, `burstScore`, a size-aware `burstMinFire`, and `burstNMembers` / `burstNEligible` / `burstNRvol` denominators. |
| `build_theme_matrix.py:7820-7839` | Burst overrides `FADING` but **never** `LEADING`; deliberately **not** folded into `score`, so it moves no ordering. |
| `build_theme_matrix.py:7985-8017` | Row-level `grpBurst*` stamp keyed off the fine grain (sub-industry, falling back to industry then sector) — Sugar bursts while its parent FMCG sector does not. |
| `ui/js/app.js` (`card()` header) | `.cardhead-burst` stamp, additive inside the existing `.row1` template. |
| `ui/css/hero.css` | Stamp styling, monochrome by design: blue is reserved for "selected/action" and up/down for direction, and a burst is neither. |

### 13.3 Verified result — from the artifact, not from intent

```
"name":"Sugar", ... "groupRs":-2.95, "state":"BURST",
"burstN":13,"burstMinFire":7,"thrustN":8,"flowUpFrac":0.464,
"burstP90":11.07,"burstMax":15.01,"burstScore":21.64,
"burstState":"BURST","burstNMembers":28,"burstNEligible":13,"burstNRvol":27,
"burstValidated":false
```

- **2 of 186** themes fire (`Sugar`, `Breweries & Distilleries`) — it is not spraying.
- Build log: `[burst] group burst state: 2 sub-industries, 1 industries, 0 sectors; 44 rows carry grpBurst=BURST`.
- Row columns now present: `grpBurst, grpBurstN, grpBurstOf, grpBurstMinFire, grpBurstScore, grpBurstTheme, grpBurstGrain, grpBurstValidated`.
- Rendered: **15 stamps, 2 loud**, e.g. `BURST 13/28 · 3X` on the Sugar card at rank **#156**; quiet stamps read `4/128 · 3x`. Card grid still **187 cards, uniform 448px (3-up)**; 0 console errors.
- Screenshot: `views/audit/_map_probe/burst_card.png`.
- Logic tested on 7 degenerate cases before the build (`_sb_test_burst.py`): all-flat, a single 200× outlier, big-but-flat, a 4-member group and a thin 5-of-20 all correctly return `None`.

**NOT VALIDATED.** The detector fires correctly; whether a `BURST` state predicts forward
return is unmeasured. Per `ENGINE_CORE_AUDIT_2026-09-27.md` the basis underneath it is
still NOT SAFE. The tooltip and the payload both say so (`burstValidated: false`).

### 13.4 Two corrections to my own earlier analysis

A second reviewer (`design/DISCOVERY_VS_VALIDATION_REVIEW_2026-09-28.md`) checked my
WELCORP numbers and was right. Re-derived from the payload:

| claim | I said | actual |
|---|---|---|
| WELCORP R:R | 1.21 | **1.0777** (risk 544.60, reward 586.89) |
| entry vs close | entry **above** close | entry **₹47.60 BELOW** the 2832.40 close |
| `rme250` | "direct counterpart to a 200-EMA persistence count" | **wrong** — it is a rank of normalised extension to a moving average (`:4250-4259`), not consecutive bars above an EMA |

The R:R error was arithmetic. The entry-side error mattered more: I argued the plan "wants
a pullback to a level it has already left", but 2784.80 sits *below* the close, so it is a
normal pullback-buy. **That specific argument does not hold for WELCORP.** The sugar
re-derivations are unaffected and stand.

### 13.5 Known defect, not fixed — the industry-mapping join

**6 of the 30 uncategorized symbols are a one-character bug.** `hierarchy()` keys this
sub-industry as `'Telecom -  Equipment & Accessories'` (two spaces, left by the emoji
strip at `:2040`); the workbook label is a single space; and the join at `:6811` is an
exact `tree.get(label, {})`. So the label misses its own hierarchy entry and falls through
to `"(lookup failed)"`. Measured: 1,699 of 1,840 label instances match exactly, **1,708**
once whitespace is normalised, and this is the only hierarchy key in the file with a
double space. Recovering it would add six liquid Telecom-Equipment names
(STLTECH ₹126 Cr ADTV, TEJASNET ₹135 Cr) to a sub-industry a burst detector needs whole.

This is a **data-source change** and was **not** made. It needs the owner's explicit OK and
its own before/after build. Separately, 22 symbols are absent from every source because
`screener_symbol_taxonomy_fill.jsonl` and `screener_symbol_join_report.json` are missing
from disk, leaving the local workbook as the only live mapping source.

### 13.6 Mobile — owner constraint honoured

`design/PROGRESS_SIGNAL_BRUTALISM_2026-09-27.md` records the owner constraint **"Laptop
only. Do not spend further work on a phone pass."** This report was written by an executor
who had not seen that note and had already done a 390×844 pass. Per the owner's ruling of
2026-09-28 the mobile pass is **dropped**: the mobile fixes already in source stay, but
**no mobile claim is made here** and no further phone work will be done. Checkpoint A
evidence is desktop-only.

---

## 14. §6.3 identifier glyph system — completion of the two missing glyphs

The chip carried `E` and `IPO` but not the other two glyphs §6.3 specifies. This section
completes the set and records what each glyph actually selects on the shipped payload.

### 14.1 What was added

| glyph | condition | source field | rows selected |
|---|---|---|---|
| `EP` (filled, ink on electric blue) | EP-family setup | `row.setups` | **19** |
| `■` (blue) | any setup, not EP | `row.setups` | **1,090** |
| `EP·E` pair | EP **and** a filing ≤10 sessions old | both of the above | **14** |

`E` and `IPO` were already present and are unchanged. Selection is assembled as a ranked
array with `slice(0, 2)` rather than nested ternaries, so the spec's **max two** rule lives
in one place and no later branch can bypass it. Priority is `EP > IPO > E > ■`; `EP·E` is
the only pair the spec permits, and the `·` between them is a separator, not a third glyph.

The EP membership test is the **same predicate this file already uses** for the Explore →
Setups EP tab (`app.js:2477`), deliberately not a second hardcoded list, so the chip and
that screen cannot disagree about what counts as EP. `planFamily` is in `DATA.rows.cols`
but **not** on the app's row objects, so it is never relied on.

### 14.2 The `·` thin-liquidity dot was already correct

§6.3 asks for a `·` with tooltip "thin liquidity (ADTV < floor)". This already existed
(`app.js:2158`) and needed no work: the floor is `STATE.minAdtv`, default **₹2.0 Cr**,
already exposed to the owner in the filter toolbar. Inventing a second threshold would have
created two definitions of "thin", so the existing one is used. Measured: 1,190 of 2,537
rows (46.9%) sit under ₹2 Cr; the engine independently stamps a `*LIQ*` hazard on 1,038
rows, and `adtvCr` is null on 39 rows — those get **no** dot, since unknown is not thin.

### 14.3 Third correction to my own earlier analysis

| claim | I said | actual |
|---|---|---|
| `EP·E` reachability | "no row can currently satisfy it; every `sessionsSince` is ≥ 29" | **wrong — 14 rows do** |
| `epEvent` field spread | read as a value distribution of 29–42 | it was a **field-presence count**: all 14 keys exist on 1,944 rows |

The error was reading a `Counter` over an epEvent dict's *keys* as though it were a
distribution over one field's *values*. Re-derived with `tools/sb_ep_age_reconcile.py`:
across all **1,944** epEvent rows, `epEvent.sessionsSince` equals the age derived from
`filingSession` against `DATA.sessionDates` with **delta 0 everywhere** — the two age fields
agree exactly, so the `E` route and the `EP·E` pairing cannot disagree about filing age.
The feed's newest filing is `2026-09-21`, four sessions before the `2026-09-25` session, so
the feed is **fresh**, not stale. The `E` glyph's own stale-note fires only above 3 sessions
and is therefore correctly silent here.

A false explanatory comment had already been written into `app.js` on the strength of the
bad reading; it has been replaced. The three tools below were written so this class of
error is caught by measurement rather than by review.

### 14.4 Measurement tools added this pass

| tool | what it proves |
|---|---|
| `tools/sb_payload_extract.py` | locates the inlined `DATA` payload via `json.raw_decode` (not hand-rolled brace matching) and dumps the real 164-column schema with fill rates |
| `tools/sb_glyph_facts.py` | EP-family size, EP∩results overlap, `adtvCr` percentiles, hazard element types |
| `tools/sb_glyph_expected.py` | mirrors the chip predicate in Python and counts what the DOM should contain — the number to check the built artifact against |
| `tools/sb_ep_age_reconcile.py` | reconciles the payload's two earnings-age fields |

`tools/sb_field_inventory.py` was written first and **correctly refused to guess** when it
could not find the payload anchor, rather than reporting an empty schema as a result.

### 14.5 Not closed

- **`■` density.** 1,090 rows (42.3% of 2,576) carry a non-EP setup, so `■` is a broad
  marker by construction. It is implemented exactly as §6.3 specifies; narrowing it is an
  owner decision, not something to silently tighten. The ranked filter already on the Map
  is the existing way to cut this down.
- **`EP`'s tooltip detail** degrades to "no gap/volume detail in this payload for this row"
  when `epEvent.gapPct`/`reactionRvol` are absent, rather than inventing a number.
- **Glyph presence in the DOM is not yet verified.** The counts above come from the payload
  and a Python mirror of the predicate. This row is only closed once the rebuilt artifact is
  cold-loaded and the DOM counts are read back — see §16.

---

## 15. Model status — deepseek-flash

Attribution-ID: attr-satmaps-signal-wave1-20260927-002

**Companion handoff for the next tool:** `design/HANDOFF_SIGNAL_WAVE1_GLYPHS_2026-09-28.md`
— current verified artifact hash, the build/verify ladder, the concurrency warning, every
claim this wave could not verify, and the recommended next slices in order.

**Model:** `deepseek-flash` · **Provider:** `deepseek-official` · **Host tool:** DSH Desktop
(Web GUI, session `session-abe39994-6169-4e25-8472-3b581625e08c`) ·
**identity_basis:** `host_verified` — read from the harness's own session record under
`~/.dsh/storages/session_projcache/sessions/` (`"model": "deepseek-flash"`,
`"provider": "deepseek-official"`), not self-reported and not a fallback.

| # | slice | status | evidence / what is still open |
|---|---|---|---|
| 1 | §6.3 glyphs `E`, `IPO` | **built + DOM-verified** | `chip-row1` ×3, `chip-glyphs` ×3 in the artifact; `identBadges` gone |
| 2 | §6.3 glyphs `EP`, `■`, `EP·E` | **written + built, NOT yet DOM-verified** | source complete; the build carrying it was in flight when this was written |
| 3 | §6.3 `·` thin dot | **already correct, no work needed** | pre-existing at `app.js:2158`, keyed to `STATE.minAdtv` (₹2 Cr, owner-adjustable) |
| 4 | Chip hover inversion of glyphs | **written, NOT yet DOM-verified** | `hero.css`, adopted from `newsprint.css:254,259` |
| 5 | §4 D1 `Moves worth inspection` strip | **built, DOM-verified (7/7)** | §13.3; before `Plans tonight`, 187 cards, 1,305 chips, 0 console errors |
| 6 | Strip vs the new `screens/01b` artboard | **NOT started** | four concrete deviations itemised in §16.2 |
| 7 | Card/plan graphics (owner ask) | **NOT started** | scoped in §17; the data is already in the payload |
| 8 | §4 D3 corporate-family grouping | **blocked** | needs a dated, sourced ownership file; must not group by ticker spelling |
| 9 | §5 G2 engine repair | **blocked** | awaits owner decisions D1 (closing-price fills) and D2 (corporate-actions download) |

**Defect this model introduced, then fixed (recorded, not hidden):** the first `EP`/`■`
revision dereferenced `picked[1][1]` unconditionally, so every chip whose only glyph was `■`
threw `TypeError: Cannot read properties of undefined (reading '1')` and the **entire Map
render failed**. `node --check` passed throughout, because it parses rather than runs — the
defect was findable only by cold-loading a built artifact and reading the console.
`tools/sb_verify_glyphs.cjs` now fails loudly on any console error so this cannot pass silently.

**Withdrawn this session:** `tools/sb_sync_js.cjs`, a fast JS-verification path — unsound,
because `app.js` depends on builder placeholders (`build_theme_matrix.py:9394-9395`) and the
inlined block is a multi-file bundle. Deleted; rationale kept in `tools/SB_SYNC_JS_WITHDRAWN.md`
so it is not rebuilt a third time.

---

## 16. The `01b` Moves-strip artboard — where the built strip differs

`design/previews/screens/01b_Moves_strip_closeup.png` landed after the discovery brief, so it
is the authority for this panel. Its left column is **annotated legend**; its six right-hand
bullets are the field contract. Compared against the built strip (§13.3), four real gaps:

| # | artboard requires | built strip does | gap |
|---|---|---|---|
| 1 | an unsigned **multi-clock glyph** — c7/c21/c63/c126 as 4 bar ticks | prints all four as a text run in `disc-facts` | the visualization is missing; spec `:158` names it explicitly |
| 2 | lane A is `DISCOVERED`, lanes B/C are `OBSERVED` | one `"observed, not validated"` header for all | the lane-distinction marker is absent |
| 3 | plan state reads the row's own `stage`/`planFamily`, e.g. `forming (BASE_ON_BASE)` | prints generic `TREND` / `no setup tag` | the specific plan vocabulary is absent |
| 4 | missing `distHi` prints the literal `unknown` | prints `—` | spec-fidelity, cosmetic |

Two further artboard items are **deliberately not adopted**, with reasons:

- **The `new`/`moved` arrow.** The artboard's own text says it must show `unknown`
  "because this single-session payload has no prior-session strip to diff against (honest
  gap, not fabricated)". A marker without a previous session's ranking is exactly the
  fabrication the brief forbids, so it stays `unknown`.
- **The 9px marker size.** `newsprint.css:316` uses 9px, but the add-on bars it twice —
  `:281` "No shrinking labels below 11px to make things fit; hide or truncate with a tooltip
  instead" and `:205` "the 50 tiny-label hits: minimum 11px". This strip regressed
  `tiny` 0 → 20 at 10px, measured. The **boxed** badge treatment is what will be dropped to
  match the artboard's plain-text look; the 11px floor stays.

---

## 17. Owner ask — why the plan is raw text, and what the payload already supports

Owner, 2026-09-28: *"why can't the cards be visualized better with graphics rather than raw
text? the entry/exit etc is also so bland?"* and *"there could be even more metrics from the
different TV indicators … stuff like we discussed before ADRMAX etc?"*

**The complaint is correct and it is not a data problem.** Every input the missing visuals
need is already in the payload; only the drawing is absent. Measured field coverage:

| field | rows filled | what it can draw today |
|---|---|---|
| `planPivot` | 1,033 | entry tick on a price ruler |
| `planStop` | 1,033 | stop tick + risk leg |
| `planTarget` | 1,020 | target tick + reward leg |
| `planFamily` | 1,041 | the real family label (`BASE_ON_BASE`, `MA_PULLBACK`, …) |
| `atrp14` / `atrp20` | 2,550 / 2,550 | ATR-extension gauge and distance bands |
| `adr20` | 2,535 | ADR% context |
| `ema10S`/`ema20S`/`ema50S` | 2,576 each (series) | MA-structure bands |
| `rmv` | 2,550 | the existing volatility rating, currently unused in the UI |
| `rmvZones` | 2,287 | VCP tightness zones as dated spans |
| `baseHi`/`baseLo`/`stage` | 2,309 / 2,309 / 2,287 | base box and stage shading |
| `clRange`, `rangeUtil` | 2,576, 2,546 | the "bottom 28% of range" that withheld entry |
| `grpBurst`, `grpBurstN`, `grpBurstOf` | 44, 2,552, 2,552 | burst-share bar + member dot strip |

So the visual set the spec already commits to is buildable without a new data source:

1. **Price ruler** — stop / entry / target / close as four ticks on one bar, with the risk and
   reward legs drawn to scale. `planStop` and `planTarget` already bracket `planPivot` in the
   payload; this is the single biggest fix for the "bland" complaint and it needs no new maths.
2. **ATR-extension gauge** — `(close − MA)/ATR` is derivable from `atrp14` + `ema20S`, giving
   the ADRMAX-family reading that currently reaches the user as no visual at all.
3. **Close-location bar** — `clRange` as a 0–100% band with a marker at the close. This is
   *the* reason entry was withheld, and today that fact is buried in a sentence.
4. **Multi-clock glyph** — `c7`/`c21`/`c63`/`c126` as four bar ticks (the §16.1 gap).
5. **Burst-share bar + member dot strip** for the 44 `grpBurst=BURST` rows.

**On the indicators folder.** `indicators/README.md` is already a two-register catalogue of
34 Pine scripts, and several corresponding columns are *already computed* — `rmv`, `atrp*`,
`adr20`, `qRatio`/`dRatio`, `z`, `eff20`/`rturn20`/`tradesRel20`, `closeVsVwap`, and the
`[adrmax] THRUST_ADRMAX_V1: 2908 rows scored` line in the build log. So this is mostly a
**rendering** gap, not an ingestion gap. Genuinely new features would need new engine work and
are **Lab rows, not UI work** — e.g. `clean_volume_suv.txt` (SUV/VASUV/CumSUV needs a volume
z-score the payload lacks), `chop.txt` (no choppiness column), `persistency.txt` streaks, and
`21dma_structure_cycle_counter` (a run-length z-score per stock). Those must not be quietly
smuggled into the UI; they belong in the Lab queue with their own validation.



