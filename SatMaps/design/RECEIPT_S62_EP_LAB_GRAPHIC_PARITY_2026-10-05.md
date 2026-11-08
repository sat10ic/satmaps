# Receipt — S-62 EP Lab graphic parity (2026-10-05)

Node: S-62 (G7 — EP Lab graphic parity). owner_gate: false. deps: S-60/S-55/S-56 (all DONE).
Spec refs: `design/DATA_NEEDED_GRAPHIC_2026-10-04.md` §3, preview artboard
`design/previews/newsprint_ep_lab.html` (guide §8 / screens 23a–23d; owner: "UI must look like the
previews"), runbook `design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md` §S-62 (DEC-086).
Design renders are not product acceptance. This node EXTENDS the existing EP Lab (S-55 board /
S-56 follow-through) — the builder, feed, register, rulebook and every S-55/S-56 read are
unchanged; nothing was re-derived or re-classified. The preview's fictional cases (Case A–F), its
illustrative curves and its fixture values are NEVER migrated into product data.
Attribution-ID: attr-satmaps-s62-ep-graphic-parity-20261005-sub01

## 1. Delivered

- `ui/js/lab.js` (sha256 `c3637752c11f4b997d4fa76d6d93c144a73d9b73a04ba4ffde14f817f558e70d`) — the EP Lab surfaces rebuilt around the preview structure:
  - **Timeline strips (preview 23a)**: every event card is a strip SVG drawing TWO separate marks
    from the record's OWN fields — the publication (news) mark from `catalyst.filingDay` and the
    price-response mark from `reaction.session` — with BEFORE / AFTER NEWS lanes, a hatched
    after-news area and `NOT YET · no measured response` for unmeasured records, a
    `SCHEMATIC · NOT PRICE HISTORY` stamp box, shape+word state stamps, per-strip
    `data-news-date` / `data-response-date` / `data-*-missing` / `data-schematic` attributes and an
    aria-label that states the schematic nature. A missing time is named (`NEWS TIME MISSING`,
    `NO FILING DATE · the surge is the observation`), never invented; no price curve or column is
    drawn (the register carries no per-event candle window).
  - **Computed ladder + board caption (preview 23a)**: 4 cells (event records / waiting for
    response / response measured / excluded with reasons) computed from the records on the board,
    plus a caption stating counts cover this board only and the marks are separate.
  - **Five-row cause checklist (preview 23b)**: Primary filing · Sales / profit quality ·
    One-offs / low base · Earlier price rise · Liquidity / circuit room — each row a
    Known / Unknown / Needed shape+word stamp recomputed from the record (dated filing → Known;
    source EPS/revenue YoY → Known; absent growth figures on an earnings record → Unknown;
    unadmitted inputs → Needed with a named unlock), a `k of 5 known` segment summary (a zero
    count reads `none of 5 known`, never a bare 0), and a plain-language state legend.
  - **Entry and episode outcomes separate (preview 23c)**: the board detail renders the two-row
    outcome block (Entry: `Not evaluated — no admitted fill evidence`; Episode: the frozen
    follow-through register's state) plus a post-break sequence with one block per RECORDED
    transition, hatched entry blocks, and `no fills or returns are calculated`.
  - **Research not run (preview 23d)**: `renderEpResearch` — a new EP research section rendering
    the S-60 shared data-needed graphic (`window.SATMapsNeeded.dataNeeded`) with title
    `Research not run`, ghost table, `PLACEHOLDER · NO VALUES`, footer `NOT EVALUATED`, driven by
    real flags (frozen transition rules present; frozen outcome protocol / corrected-engine
    outcomes / verified event rows missing with named unlocks), four readout slots that carry NO
    values, and a named fallback when the shared component is absent. No count, rate, percentage
    or register number appears in the panel.
- `ui/css/lab.css` (sha256 `87090fe843b3ea83066983fa2ef2124c873c7b93a333fc32e946985e17906675`) — S-62 EP parity styles (strip, stamps, checklist,
  outcome rows, sequence bars, research slots) on the existing newsprint tokens; the board is now
  2 columns like the preview; every text tier ≥ 9.5px.
- `tools/test_s62_ep_graphic_parity.cjs` (NEW; sha256 `f6a6a6e318151fc722516bbe6b39ee60de96f1409b83adccbcd01fb0ceedb405`) — model + DOM fixtures.
- `tools/s62_cold_review.cjs` (NEW; sha256 `8f030598228a28bf96094423ab3de471bdb3c95bded2927d7134e3180f2a2834`) — cold desktop review + paired captures.
- `tools/s62_protection_check.py` / `tools/s62_protection_compare.py` (NEW) — protection snapshots.
- `tools/_s62_probe_diamond.cjs` (NEW) — the mechanical mark-visibility probe used for the fix cycle.
- `tools/s62_detail_shots.cjs` (NEW) — supplementary true-viewport captures of the checklist and the
  outcome rows (1600/1280); it also re-reads the rendered states inline
  (`Known,Known,Needed,Needed,Needed`, `2 of 5 known`, `Not evaluated` / `Severe failure`).
- Staging artifacts (unique names, `--no-history --no-persist`):
  `views/staging/s62_ep_graphic_parity_20261005_hermes_sub01.html` (41,762,315 B, sha256
  `f5f4079c591ecc4bb65e6ab5426928e22155c9dd2ab2a62308e8091198ee5db8`; BUILD_EXIT=0) — the first build; superseded by the mark-visibility fix below.
  `views/staging/s62_ep_graphic_parity_20261005_hermes_sub02.html` (41,762,499 B, sha256
  `3e14b7a0f6a813b25f9042687391fef60f542ee9ac538577d6bb3377d29f1019`; BUILD_EXIT=0) — the delivered build (session 2026-10-01, 2,934 traded /
  2,553 industry-mapped). Build logs: `views/audit/s62/s62_build_console_20261005.txt`,
  `views/audit/s62/s62_build_console_sub02_20261005.txt`.
- Evidence dir `views/audit/s62/`: build + suite + cold-review consoles, protection JSONs,
  product screenshots (1600/1280 incl. keyboard focus) and paired reference captures of
  `design/previews/newsprint_ep_lab.html` at the same viewports.

## 2. Acceptance mapping

(a) **Timeline strips replace the text cards; publication and price-response marks separate** —
every card carries `svg.ep-strip` (one per record; `data-ep-strip-count` reconciles with the
cohort), with separate `.news`/`.newsmark` and `.lane`/`.resp` elements, per-record dates, and the
`SCHEMATIC · NOT PRICE HISTORY` stamp. The fixture suite asserts the marks for measured, candidate,
non-earnings and missing-filing records; the cold review asserts the stamp + both marks on every
strip of the real artifact and recomputes the marks for a labeled 9-record sample (9/9
reconcile).

(b) **Shape+word states** — `epStamp` renders an SVG shape plus the word for every state
(News candidate / Response measured / Known / Unknown / Needed / Not evaluated / the follow-through
states); shape and word are defined together so they cannot drift.

(c) **Schematic/not-price-history stamp where the marks are illustrative** — every strip carries the
stamp box; the detail adds a `Schematic · not price history` `lab-illus` stamp; no column, curve or
price value is drawn for any record.

(d) **Five-row cause checklist preserving Known/Unknown/Needed** — recomputed per record; fixture
states cover all three words (e.g. earnings with growth figures `Known,Known,Needed,Needed,Needed`;
earnings without them `Known,Unknown,...`; non-earnings `Needed,Needed,Needed,Needed,Unknown`),
each Needed row carries `needs: <unlock>`, and the cold review recomputes the checklist states for
the same 9-record sample (9/9).

(e) **Entry and episode outcomes separate** — board detail + follow-through sequence; every entry
outcome on the real register is `Not evaluated` (1,973/1,973) while episode states vary
(first response 11 / follow-through 115 / pullback 16 / constructive reset 255 / severe failure
1,575), and a severe failure keeps `Not evaluated` entry stamps.

(f) **'Research not run' has NO values** — the panel's four readout slots contain no digits, the
panel contains no `%` or `₹`, no register count (1,973 / 1,972 / 29 / 6,835) appears, the ghost is
stamped `PLACEHOLDER · NO VALUES`, and the footer reads `NOT EVALUATED`.

(g) **Never migrate preview events/curves into real data** — asserted by the fixture suite and the
cold review (no Case A–F, no fictional/example fixture tokens on the EP surfaces); the strips draw
only record values.

(h) **Count/filter parity** — cards == strips == table rows == the counts line under filters; the
ladder equals the recomputed register; the follow-through counts reconcile with the register.

(i) **Tests + cold review + screenshots + receipt + worklog** — §5 below.

## 3. Parity evidence (paired, same viewport)

- Product `s62_product_board_1600.png` vs reference `s62_reference_events_1600.png`: same
  composition — computed ladder above, two-column board of strip cards with state stamps and the
  schematic stamp box. Also paired at 1280.
- Product `s62_product_detail_1600.png` vs `s62_reference_detail_1600.png`: big strip, the
  five-row checklist with stamps, outcomes kept separate. Targeted checklist/outcomes captures:
  `s62_product_detail_checklist_1600.png`, `s62_product_detail_outcomes_1600.png` (+1280 variants).
- Product `s62_product_ft_1600.png` vs `s62_reference_follow_1600.png`: the post-break sequence.
- Product `s62_product_research_1600.png` vs `s62_reference_research_1600.png`: four readout slots
  with no values + the data-needed graphic. Also paired at 1280.

## 4. Fix cycle (issue → fix → after)

- **Issue (caught by the vision pass + confirmed mechanically)**: on the first build, the
  price-response label's paper background covered the response diamond on card strips —
  `tools/_s62_probe_diamond.cjs` on sub01 showed the diamond's centre hit a `text` element
  (`hitIsResp: false`), i.e. the mark was obscured.
- **Fix (source)**: the response label now sits ABOVE the lane (`laneY - 20`) so its background can
  never cover the mark; the checklist summary also renders `none of 5 known` for a zero count
  (never a bare 0). Fixture suite extended with the mechanical diamond check and the zero-count
  case.
- **After**: sub02 cold review shows `card strip: the response diamond renders and is not covered`
  and `detail chart: the response diamond renders and is not covered` PASS (both hit-tests resolve
  to the `.resp` path; probe console `s62_probe_diamond_sub02_console.txt`).

## 5. Build + conservation

```
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe build_theme_matrix.py \
  --file ../data/bhavcopy/sec_bhavdata_full_02102026.csv \
  --out views/staging/s62_ep_graphic_parity_20261005_hermes_sub02.html \
  --no-history --no-persist
```

Frozen input sha256 `a59ef1a6…` verified before the builds (session 2026-10-01). Canonical
`market_map_2026-10-01.html` byte-identical before/after (`61eee998…`). Protection compare verdict
**OK — must_not_change moved: NONE** (canonical artifacts, frozen input, build_theme_matrix.py, the
2026-10-04/05 orchestrator remediation sources incl. `screener.js`, the S-60 shared contract files
`needed.js` / `newsprint_needed.css`, identity/track-record data). The graph spec moved between the
snapshots — classified ORCHESTRATOR-MANAGED and recorded with its evidence: the parent orchestrator
claimed S-62 RUNNING and dispatched this child ("orchestrator-dispatched LANE-1 child
sa-0-e1d4c1f4 … Claim recorded to prevent picker double-dispatch", 2026-10-05 01:00); the child made
no graph edits. The only other files that moved are this node's own sources. History store untouched
(367 files / 5,230,432,950 B / same latest mtime). No `spec_loop --record`, no promotion, no
canonical writes.

## 6. Test commands and results

```
node tools/test_s62_ep_graphic_parity.cjs            -> PASS (model + DOM fixtures)
  [views/audit/s62/s62_new_suite_console_20261005.txt]
node tools/s62_cold_review.cjs <sub02 artifact>      -> 33/33 checks PASS; 16 shots (product 1600/1280 incl.
  keyboard focus + paired reference captures of the artboard at the same viewports)
  [s62_cold_review_console_20261005.txt + s62_cold_review_report.json]
node tools/_s62_probe_diamond.cjs <sub01 artifact>   -> pre-fix: diamond obscured (issue record; hit resolves to a text element)
node tools/_s62_probe_diamond.cjs <sub02 artifact>   -> after fix: card strip diamond hit resolves to the .resp path (visible)
node tools/s62_detail_shots.cjs <sub02 artifact>     -> checklist + outcome captures at 1600/1280, 0 errors
  (inline re-read: Known,Known,Needed,Needed,Needed · 2 of 5 known · Not evaluated / Severe failure)
regressions (consoles in views/audit/s62/): test_s55_ep_event_board.cjs PASS ·
  test_s56_ep_followthrough.cjs PASS · test_s55_ep_event_board.py ALL PASS ·
  test_s56_ep_followthrough.py ALL PASS · test_lab_ipo_cohort PASS · test_s49_ipo_context PASS ·
  test_s50_ipo_age_supply PASS · test_s52_ipo_management 51/51 · test_s53_ipo_casebook 43/43
python tools/s62_protection_check.py before|after + compare -> OK (canonical + protected untouched)
```

## 7. Limitations / open items

- Strip positions are schematic by design (the preview's own strips are schematic); every date,
  state and session count on a strip is a source value and the stamp says so. No per-event candle
  window exists in the register, so no price path is drawn — nothing is fabricated to fill it.
- The research panel's count text (`1 of 4 present`) is the S-60 shared component's data-availability
  count, not a study value; the four readout slots stay valueless until a frozen outcome protocol,
  corrected-engine outcomes and verified event rows exist.
- The board keeps the pre-existing S-55 source block and event-ID identity rows (recorded,
  pinned by the S-55 suite); this node's copy scan scopes to its own new surfaces.
- Fixture values are labeled fixtures only; nothing here becomes product data. No provider or model
  admission, no live/calibrated claim, no promotion. S-62 stays RUNNING in the graph; recording /
  verify / promotion is the orchestrator's step.
