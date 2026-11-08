# Receipt — S-63 observation facet and TODAY stamps (2026-10-05)

Node: S-63 (G7 — Observation facet and TODAY stamps). owner_gate: false. deps: S-60/S-32 (all DONE).
Spec refs: `design/LIVE_AND_LLM_VISUAL_DESIGN_2026-10-04.md` §1; guide §8 / screens 24a–24c; runbook
`design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md` §S-63 (DEC-086). Design renders are not
product acceptance. This node REUSES the existing observation store — the S-30 adapter / S-31
deterministic states / S-32 analytics pipeline (`window.LIVE_SHORTLIST`, contract
`satmaps.live_shortlist.v1`). No new feed, no network, no timers, no polling.
Attribution-ID: attr-satmaps-s63-observation-facet-20261005-sub01

## 1. Delivered

- `ui/js/obs_facet.js` (NEW; sha256 `bebe1470aba1faa9a3fbc3f6e27a48dec9fb0b647a52332c7bf9380e43364538`) —
  the observation facet + the TODAY stamp reader:
  - **store reader** with the S-32 acceptance rules (available, validated identity, allowed series
    EQ/BE/BZ, store-session match, timezone-carrying exchange timestamp, not future-dated, positive
    price, duplicate polls never advance);
  - **display mirror of the S-31 state machine** (ABOVE_ON_FIRST_OBSERVATION / OBSERVED_ABOVE /
    OBSERVED_HOLD / OBSERVED_FAILED / OBSERVED_RECLAIM / INVALIDATION_BREACHED / STALE_GAP) used for
    the path and ribbon, plus the **stricter display pairing rule** (a missing poll slot breaks
    crossing pairing — "no break can be witnessed over it", per the preview);
  - **proximity gauge** (frozen stop→trigger track, ₹ + ATR/ADR tick labels, last recorded price
    marker with age, target named off-scale when beyond the track, stale = desaturated + hatched);
  - **observed path** (sample dots, hatched gap blocks with `gap · n`, first-seen-above hollow ring +
    "first seen above, not a witnessed crossing", witnessed-crossing solid stamp with the exchange
    time, time axis in the exchange's own wall clock);
  - **expected-slot coverage** (one cell per poll slot — filled / hatched / dotted; `N of M valid`
    over the sampled window + `K not yet sampled` + longest gap with its slot times);
  - **state ribbon** (Below level · Above on first sample · Observed break · Below invalidation;
    current filled blue, past outlined, never-visited hatched, dashed "State unavailable: …");
  - **three clocks** (exchange · received · cached with their offsets + age against the configurable
    180 s budget; generated time kept separate; budget named as configurable, not a guarantee);
  - **event strip** (store event ids short-rendered `EVT-XXXXX` with hover reason/samples; a
    recomputed event names its missing id — never a dash), **alerts outbox** (dry-run shown with a
    redacted destination and no sent claim), **source details** (provider / transport / declared
    delay / admission / poll interval / age budget / intraday-candles capability + unlock),
    **actions** (Observed path · Source details · Pause monitoring disabled with its reason);
  - **twelve designed states** + the honest `waiting` state; **reduced motion by construction**
    (no animation, no timers; the rendered section carries `data-reduced-motion`);
  - **stampFor** — the TODAY reader: replaces the EOD stamp ONLY with a valid dated observation
    (`WATCH · −0.4 ATR · 2m`; hatched `is-stale` variant over budget); ATR (`atrp20`) and ADR
    (`adr20`) units are never swapped, a unit-less row names the missing unit, and the EOD figure
    with its own date stays in the tooltip.
- `ui/css/obs_facet.css` (NEW; sha256 `2a668cb3e5963cc1a6315fc80091afdef3d4bbbf48287204d9dd0f893a1ac83b`) —
  the `obsf*` family on the existing Newsprint/Signal tokens + `#today .p-watch-stamp`; every text
  tier ≥ 11px (measured; floor 9.5px); no animation; reduced-motion media block.
- `ui/html/shell.html` (sha256 `8e0ed17d743cdb5997b5aa2926f0159dfe3e7ea99e451b3b5758d5a1b56a7d67`) —
  the facet host `#d-obs-facet` directly under the unchanged PLAN section (between `#drawer-plan`
  and `#drawer-alerts`) + the `obsf-hatch` pattern defs. **Orchestrator remediation fixes preserved**
  (A01 gate hint, A02 record note, A05 case copy, A06 `Not known` placeholder — grep-verified in the
  source AND in the built artifact).
- `ui/js/app.js` (sha256 `c5bd0c437dcdaacf65fb7b8882d5cabd19527607ff7d3b052d26608ad4859b14`) — guarded
  `openDrawer` mount (`window.SatMapsObsFacet.render(r, lvD)`, optional by construction). Remediation
  fixes preserved ("Above 50 DMA", `gate-clrange-hint` sync).
- `ui/js/today.js` (sha256 `c653c9c461b243b7ee62b55731cae9d08cff0dedbfa17529399074ad47c58eb1`) — the ONE
  plan-row stamp: the watch stamp when a valid dated observation exists; the dated EOD stamp
  otherwise (its tooltip carries the close + session date).
- `build_theme_matrix.py` (sha256 `0655e69550068e4eb14890d073c56e485740883df63b8e8032b2c08543af4849`) —
  embeds `obs_facet.js` + appends `obs_facet.css` (same optional-by-construction pattern as the
  S-60/S-61/S-62 additions).
- `tools/live_shortlist/make_s63_fixtures.py` (NEW) + `tools/live_shortlist/fixtures/s63_fixture_docs.json`
  (NEW; sha256 `282416bfb3543ba0a6b68a36d89eeeeecaa225441ce586f1b957ebf4a253a262`) — labeled fixture
  documents built through the REAL store code (`adapter.build_document` / `states.evaluate` /
  `analytics.breakout_lifecycle`) for the probed non-withheld focus-zone plan (OMAXE: trigger
  ₹109.69 / invalidation ₹105.35 / atrp20 6.57 / px ₹108.78, session 2026-10-01).
- `tools/test_s63_observation_facet.cjs` (NEW; sha256 `e411e78e7942a4fc99eae145968d084f32376596399520e8fc0edc001b3cf7a3`) — 95 model + DOM checks.
- `tools/s63_cold_review.cjs` (NEW; sha256 `041fe7bdc4c456edabc9bd5727da03d212e8713cb6c929f48f4fa1fb524a8bd6`) — cold desktop review + paired captures.
- `tools/s63_protection_check.py` / `tools/s63_protection_compare.py` (NEW) — protection snapshots.
- Staging builds (unique names, `--no-history --no-persist`):
  - `views/staging/s63_observation_facet_20261005_hermes_sub01.html` (41,840,323 B, sha256
    `4612c207da165c2a7382229a85c17a7e8c2d281a61d8994f1402563f9235ef30`; BUILD_EXIT=0) — first build,
    superseded by the fix cycle below.
  - `views/staging/s63_observation_facet_20261005_hermes_sub02.html` (41,841,227 B, sha256
    `20ff0afb547441007ea3963a7e0e85edd87de5f161a2c415b3b9e8b90d35fc54`; BUILD_EXIT=0) — host
    attributes + edge-aware gauge labels; cold review 24/25 (one copy finding).
  - `views/staging/s63_observation_facet_20261005_hermes_sub03.html` (41,841,738 B, sha256
    `2f07f60b923d6d5613a777bcf64a1f61f604313a1299384e50cad7fb2796f1f8`; BUILD_EXIT=0) — **the
    delivered build** (session 2026-10-01; 2,934 traded / 2,553 industry-mapped). Build consoles:
    `views/audit/s63/s63_build_console_20261005.txt`, `…_sub02_…`, `…_sub03_…`.
- Evidence dir `views/audit/s63/`: build + suite + review consoles, protection JSONs, the review
  report, 33 true-viewport screenshots (product states at 1600/1280 incl. keyboard focus; paired
  reference captures of the 24a–24c artboards at the same viewports).

## 2. Acceptance mapping

(a) **Reuse the observation store/events, not a new feed** — the facet renders `window.LIVE_SHORTLIST`
(`satmaps.live_shortlist.v1`) only; no network/timers (asserted by source scan + the review's
zero-remote-request check). The fixture documents are built by the real `tools/live_shortlist`
code; the display mirror's event kinds are asserted EQUAL to `states.evaluate()` on the same
streams (gap: `OBSERVED_ABOVE,OBSERVED_FAILED`; first-above: `ABOVE_ON_FIRST_OBSERVATION,OBSERVED_HOLD`;
break: `OBSERVED_ABOVE,OBSERVED_HOLD`; invalidation: `INVALIDATION_BREACHED`).

(b) **Drawer facet under the unchanged PLAN** — `#d-obs-facet` is `#drawer-plan`'s next sibling
(review-asserted); the drawer's PLAN values are untouched (plan-conservation checks: the store
document is never mutated; the facet renders the plan's own ₹ levels).

(c) **Proximity gauge / sampled path with explicit gaps / first-seen-above vs witnessed crossing /
expected-slot coverage / state ribbon / three clocks** — all render (per-state DOM fixtures +
review checks); a gap blocks crossing pairing with the named note ("Pairing across a gap is broken,
so no break can be witnessed over it.").

(d) **TODAY stamp replacement ONLY with a valid dated observation; dated EOD fallback** — no store:
the row keeps `+0.8% TO TRIGGER` (recomputed from the payload) with "dated 2026-10-01" in the
tooltip; fresh fixture: exactly one stamp, `WATCH · −0.4 ATR · 2m`, EOD figure + date kept in the
tooltip; stale fixture: same text, hatched `is-stale`; future-dated/wrong-session/absent
observations all fall back (unit fixtures).

(e) **Per-panel freshness, source/capability/delay class, no global LIVE** — the facet carries its
own chip (`DELAYED · <provider> · 15 min` / `REPLAY · recorded file` / `OFF · monitor disabled` /
error) + its own clocks; capability/admission/delay classes in the source-details table; the
review scans facet + stamps + masthead for `\bLIVE\b` (zero hits).

(f) **ATR vs ADR units and nulls preserved** — `atrp20` is used as ATR, `adr20` as ADR (an ADR-only
row is labelled ADR, never ATR); unit-less rows name the missing unit; missing values are named
("not recorded"), never 0/dash/blank.

(g) **Age/latency budgets configurable, not guarantees** — 60 s poll floor and 180 s exchange-age
budget are labelled "engineering default, configurable" / "measured behaviour, not a market-data
guarantee" in the facet's own copy.

(h) **Twelve design states + reduced motion** — all twelve render from labeled fixture documents
(review `fixtureStates`); the rendered section stamps `data-reduced-motion` and the module contains
no timers/animation calls (source-scan check).

(i) **Tests + cold review + paired captures + receipt + worklog** — §5/§6 below.

## 3. Parity evidence (paired, same viewport)

- Product `s63_product_facet_fresh_1600.png` + `…_fresh_lower_1600.png` vs reference
  `s63_reference_24a_1600.png` + `…_24a_cov_1600.png` / `…_24a_rib_1600.png` / `…_24a_ev_1600.png`:
  same composition — chip bar, proximity gauge with ₹+ATR ticks, observed path with bands and gap
  hatching, coverage strip with `N of M valid` + longest gap, ribbon with current/past/never,
  three-clock ruler, event strip, action row. Also paired at 1280.
- Product `s63_product_today_watch_stamp_1600.png` (+ `_stale_`) vs reference
  `s63_reference_24b_1600.png`: the ONE TODAY stamp in its three designed variants.
- Product `s63_product_drawer_disabled_1600.png` (+1280) vs reference `s63_reference_24a_1600.png`
  state 01 (disabled): the calm OFF state with the S-60 data-needed graphic.
- All twelve state captures at 1600 (`s63_product_facet_<state>_1600.png`) + 1280 for fresh/break/
  disabled; `s63_reference_24c_1600/1280.png` captured for the FEED/Health artboard context (S-64's
  surface, not built here).

## 4. Fix cycle (issue → fix → after)

- **sub01 → issues (found by the cold review + mechanical probes)**: (1) the facet's
  `data-obs-state` was stamped on the inner section only, so host-level probes read null; (2) the
  gauge tick labels hung 23 px over the section edge at 1600 (measured `scrollWidth 577` vs
  `clientWidth 554`; the stop label sat at the track's left edge).
- **sub02 (fixes)**: host + section both carry `data-obs-state`/`data-obs-symbol`; edge-aware label
  alignment (the preview's own clamp) — re-measured `scrollWidth 554 = clientWidth 554`, zero
  offenders (`s63_probe_facet_overflow_sub02.txt`); the review also waits out the drawer morph
  before the 1280 fit check. Cold review on sub02: 24/25 — the one failure: the gap-pairing note
  was computed (`v.notes`) but never rendered.
- **sub03 (final)**: renders the named gap note (`obsf-note`); the event strip names a missing id
  ("no recorded id") instead of a dash and the strip label adapts when no events exist. Cold review
  on sub03: **26/26 PASS**.

## 5. Build + conservation

```
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe build_theme_matrix.py \
  --file ../data/bhavcopy/sec_bhavdata_full_02102026.csv \
  --out views/staging/s63_observation_facet_20261005_hermes_sub03.html \
  --no-history --no-persist
```

Frozen input sha256 `a59ef1a612abd664c4d002b2819c8e4e6764ad6bb8923764b3070bed2d10e336` verified
before the builds (session 2026-10-01). Canonical `market_map_2026-10-01.html` byte-identical
before/after (`61eee99843986e9524f34eaf9bae91e32032e4d59371e552dab25e2bd9977dc3`). Protection
compare verdict **OK — must_not_change moved: NONE** (canonical artifacts, frozen input, the
2026-10-04/05 orchestrator remediation sources this node does not touch, the S-60 shared contract
files `needed.js` / `newsprint_needed.css`, identity/track-record data). Remediation guards
present in both snapshots (shell.html A01/A02/A05/A06 strings; app.js "Above 50 DMA" +
`gate-clrange-hint`; today.js "TO TRIGGER" fallback; live_facet.js summary tabindex) and
grep-verified in the built artifact. The graph spec did not move in this window (no graph edits);
history store metadata unchanged. No `spec_loop --record`, no promotion, no canonical writes.

## 6. Test commands and results

```
node tools/test_s63_observation_facet.cjs            -> 95/95 PASS (model + DOM fixtures)
  [views/audit/s63/s63_new_suite_console_20261005.txt]
node tools/s63_cold_review.cjs <sub03 artifact>      -> 26/26 checks PASS; 33 shots (product states
  1600/1280 incl. keyboard focus; paired reference captures of 24a–24c at the same viewports)
  [s63_cold_review_console_20261005.txt + s63_cold_review_report.json]
python tools/s63_protection_check.py before|after + python tools/s63_protection_compare.py -> OK
  [protection_before.json / protection_after.json / protection_compare.json]
fixtures: python tools/live_shortlist/make_s63_fixtures.py market_map_2026-10-01.html <out>
  -> 11 labeled scenarios through the real adapter/states/analytics code
  [views/audit/s63/s63_fixtures_console_20261005.txt]
mechanical probes (views/audit/s63/): s63_probe_facet_dom_sub01.txt (gauge ticks ₹105.35 stop
  · −0.6 ATR / ₹109.69 trigger · 0 ATR, marker ₹106.83 2 min 10 s old, chip, clocks, actions),
  s63_probe_facet_overflow_sub02.txt (no overflow after the fix),
  s63_probe_today_rows_canonical.txt (OMAXE is the non-withheld focus plan; UNIPARTS/MRPL withheld)
```

## 7. Limitations / open items

- The observation store is DISABLED by default (no admitted provider): the real artifact renders the
  calm disabled state; every live-looking capture is a LABELED staging fixture (store document
  injected + a fixed clock) built through the real store code — nothing becomes product data.
- The display classification mirrors the S-31 rules for the sampled path; the witnessed-crossing
  pairing is deliberately STRICTER than the chain rule (a missing poll slot breaks pairing, per the
  design preview). The store's own events remain the record whenever the document carries them.
- "Not yet sampled" cells render only while the store declares the session open (bounded, capped);
  a closed session keeps the sampled window only — no cells are invented for an unknown window.
- Pause monitoring is present but disabled with its reason (pausing is a monitor-side action; the
  monitor is off until a licensed source is admitted) — the drawer cannot pause a Python process.
- S-64 (Watchlist FEED + Health) is NOT built here: the 24c artboard is captured as reference only;
  no global FEED cell or LIVE label was added.
- Fixture values are labeled fixtures only; no provider/model admission, no live/calibrated claim,
  no promotion. S-63 stays RUNNING in the graph; recording/verify/promotion is the orchestrator's step.
