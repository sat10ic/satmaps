# Receipt — S-64 Watchlist, FEED and Health views (2026-10-05)

Node: S-64 (G7 — Watchlist FEED and Health views). owner_gate: false. deps: S-63 + S-34
(satisfied). Spec refs: `design/LIVE_AND_LLM_VISUAL_DESIGN_2026-10-04.md` §1.2; guide §8 /
`previews/newsprint_live_llm.html` (artboards 24b Watchlist, 24c live masthead FEED + Health);
runbook `design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md` §S-64 (DEC-086). Design
renders are not product acceptance. This node REUSES the existing observation store
(`window.LIVE_SHORTLIST`, contract `satmaps.live_shortlist.v1` — the S-30 adapter / S-31
deterministic states / S-32 analytics pipeline), the S-63 model layer
(`window.SatMapsObsFacet`) and the S-60 shared graphic (`window.SATMapsNeeded`). No new feed,
no network, no timers, no polling. The store remains DISABLED by default (no admitted
provider) — every live-looking capture in `views/audit/s64/` is a LABELED staging fixture.
Attribution-ID: attr-satmaps-s64-watchlist-feed-health-20261005-sub01

## 1. Delivered

- `ui/js/feed_health.js` (NEW; sha256 `f6ec21a2e684312fec43829d855b581076f070000e0f8f2e73976c69d22e3d59`) — three surfaces over the
  SAME existing store:
  - **Watchlist** (Explore › Watchlist): a bounded shortlist of **gauge rows**, one per
    monitored name — symbol/setup, the row gauge on the −3.5…+1.5 ATR scale from the frozen
    trigger (ticks at the frozen stop/trigger, last recorded price marker with the age, hollow
    ring on a first-seen-above stream, hatched when stale), state stamp, coverage mini-strip,
    age chip and **Pause/Resume per name** (a view-level pause: it stops the row's age and
    sinks it; the monitor's own polling list is untouched and the tooltip says so). **Sort by
    proximity or age** (rank: fresh → stale → gap → paused → other; then |distance| / age;
    then symbol). The **default cap is 20 and applies to auto names ONLY**: the delivered
    overflow model reads the store's own `monitored` block and its truncation report (the
    S-30 `select_monitored` rule — pins and recorded positions are NEVER truncated), and every
    overflow is stated with its reason and unlock — `4 auto names sit beyond the 20-name cap
    and are not monitored: … · needs: a higher monitored cap (config) or a pin` plus
    `22 rows shown — 2 beyond the 20-name default cap: pinned and recorded-position names are
    never dropped by it.` Missing data stays named — `No frozen plan` / `No sample yet` /
    `Inspect only` / `distance unit unavailable — no ATR20 or ADR20 on this row; nothing is
    estimated` — never blank, dash or 0. Off state renders the S-60 data-needed graphic with
    the named unlock and `NOT EVALUATED`.
  - **FEED cell** (masthead): provider chip + **monitor status only** (`17 of 22 fresh` /
    `monitor off`) — never a global freshness claim — and the cell **links to Health**
    (`SATMAPS_EXPLORE.go('health')`).
  - **Health** (Data health › Live inputs): **actual provider capabilities** (declared values;
    what is NOT provided carries its unlock — intraday candles, order-flow depth; an explicit
    source error lists its code + retry), **rate limits** (poll floor / backoff / cap /
    exchange-age budget — *use* is `not measured`, never invented), the **last good sample**
    with the **three clocks** (exchange / received +20 s / cached +46 s, age against the
    180 s budget), **sampling gaps** as expected-slot arithmetic (counts + longest gap with
    its clocks), and the **redacted alert outbox** — **dry-run / blocked / sent are DISTINCT**
    and **`sent` is claimed ONLY with an actual receipt** (a sent row without a receipt reads
    `Unconfirmed · no receipt recorded — not claimed as sent`); destinations render redacted
    (`••••••••`) and the raw destination is never rendered.
  - **Reduced motion by construction** (no animation, no timers; rendered sections carry
    `data-reduced-motion`); the copy rules hold (no global LIVE, no internal IDs/schema
    tokens, no P&L/fills/exit language beyond the explicit "a watch is not a position" note).
- `ui/css/feed_health.css` (NEW; sha256 `0b4f49332eecb1cd2110ec6efa195fc2b336e10163e40dec43440071aa83c6a4`) — the `wl-*` / `fh-*`
  families on the existing tokens.
- `ui/html/shell.html` (MOD; sha256 `3d0879b282ab66361d2e588193a43de376b127f95fd9b816ca56f8d1910cdc18`) — the FEED cell host in the masthead
  actions, the Watchlist host and the Data-health Live-inputs note; the 2026-10-04/05
  orchestrator remediation fixes are preserved (guards re-checked in both protection
  snapshots).
- `ui/js/explore.js` (MOD; sha256 `df78da06d26fd063ef3f9aa1f99c1a422725a1251f227d1ab6a2ce26762185bb`) — screen routing: `watchlist` renders
  `SatMapsFeedHealth.renderWatchlist`, `health` appends `renderHealth` under the existing
  Data health surface.
- `build_theme_matrix.py` (MOD; sha256 `9063262c4f90d68e5f25f2cf6f00ba702f1ad5be5c9716e36534565bf89e7d58`) — embeds `feed_health.js` and appends
  `feed_health.css` (optional-by-construction, same pattern as S-60…S-63).
- `tools/live_shortlist/make_s64_fixtures.py` (NEW; sha256 `aa1701a79328bb9ce569f7e69cf9f22f3ade56344ecfe580dad2579c90458e3a`) +
  `tools/live_shortlist/fixtures/s64_fixture_docs.json` (NEW; sha256 `264626f88b02619c0426333e9cb59fd696b9ee8c106c42edb11490219ddd4746`) —
  labeled fixture documents built through the REAL store code (`adapter.build_document` /
  `adapter.select_monitored` / `adapter.freeze_shortlist` / `states.evaluate`): 26 payload
  names, 1 pin + 1 recorded position + 24 auto (cap 20 → 4 truncated, named), mixed streams
  (fresh / first-above / break / invalidation / stale / gap / waiting / no-frozen / inspect /
  unit-less), a health doc with 6 outbox rows (dry-run / blocked / sent+receipt /
  sent-without-receipt / failed / timeout) and an error doc. Expectations are computed
  independently in Python (distances, ages, sort orders, overflow, outbox mapping).
- `tools/test_s64_feed_health.cjs` (NEW; sha256 `68aa054e47658448e1affdc360413ea83a0b9323c1a3b6c637b137611021203a`) — 71 model + DOM fixtures.
- `tools/s64_cold_review.cjs` (NEW; sha256 `5c2735eb017e856130160d3d0baea0655abfefc2b0da61f43b8a696490a616e6`) — cold desktop review with
  true-viewport 1600/1280 captures and paired reference captures of the 24b/24c artboards.
- `tools/s64_protection_check.py` / `tools/s64_protection_compare.py` (NEW) — protection
  snapshots + verdict.
- Staging builds (unique names, `--no-history --no-persist`):
  - `views/staging/s64_watchlist_feed_health_20261005_hermes_sub01.html` (sha256
    `c2fff31891b8507ba8366fe9fff1ad4f508eb26356a992ed662eaf18812ab8a8`; 41,908,015 B; BUILD_EXIT=0) — first build; its HTML assembly read
    `feed_health.js` after the F1 fix landed (string-verified: `v.state = "active";` is
    present in the embedded module), and the cold review first ran green against it;
  - `views/staging/s64_watchlist_feed_health_20261005_hermes_sub02.html` (sha256
    `de5a12cef5edd872cfa056ba376ca842283c0ff1e6b3cbad0b94eefc1ad05b63`; 41,908,015 B; BUILD_EXIT=0) — **the delivered build** (every S-64
    source frozen before it started; the cold review in section 6 ran against this
    artifact). Build consoles: `views/audit/s64/s64_build_console_20261005.txt`,
    `views/audit/s64/s64_build_console_sub02_20261005.txt`.

## 2. Acceptance mapping

| Acceptance | Where it is proven |
|---|---|
| REUSE the bounded shortlist Watchlist — gauge rows, proximity/age sort, pause per name | `tools/test_s64_feed_health.cjs` §1–4 (model + DOM, incl. a behavioral call-through proof that the view calls the S-63 `readStore/buildView/validObs/slotModel/clockModel/unitDistance`; source scan proves none of those functions is forked); cold review watchlist pass (rows, sort, pause/resume, keyboard) |
| Configurable default 20 rows with EXPLICIT overflow handling, never silently truncate held positions | fixture doc carries `pins:1 / positions:1 / auto:24 / cap:20`; suite §5 (overflow model + notes + protection); cold review asserts the notes verbatim and that pin/position rows render while the 4 truncated auto names do not |
| FEED cell links to Health and states monitor status only | suite §7 (model + DOM + click → `go('health')`); cold review no-store pass (click the cell → Health opens) and the active fixture pass (`17 of 22 fresh`, chip `DELAYED · fixture-replay (not admitted) · 15 min`) |
| Health shows actual provider capabilities, clocks, gaps, rate limits, last good sample, redacted outbox | suite §8–9 (model + DOM vs independent expectations); cold review health pass (all blocks + the outbox table, raw destinations never rendered) |
| dry-run / blocked / sent DISTINCT; `sent` requires an actual receipt | suite §9 outbox mapping matrix (9 rows) + health fixture (sent+receipt → `Sent · receipt RCPT-…`; sent without receipt → `Unconfirmed · no receipt recorded — not claimed as sent`); cold review outbox pass |
| No inferred P&L/fills or exit commands from a watch | suite copy scan (the only P&L/fills/exit mention is the explicit "a watch is not a position: no P&L, no fills, no exit language." footer); watchlist footers carry it on the artifact |
| No inferred values (unknown ≠ zero) | rate-limit use `not measured`; missing plan/sample/unit named with unlock; no `0 of` placeholders (suite copy checks); clocks `not recorded` variants; outbox `Unconfirmed` never `Sent` |
| Preview parity (24b/24c) | paired captures at the same viewports (section 3) |

## 3. Parity evidence (paired, same viewport)

Product (staging sub02, labeled fixtures) vs reference `previews/newsprint_live_llm.html`:

- Watchlist: `s64_product_watchlist_active_1600.png` / `_active_1280.png` / `_paused_1600.png` /
  `_keyboard_1600.png` / `_lower_1600.png` / `_off_1600.png` vs `s64_reference_24b_1600.png` /
  `s64_reference_24b_1280.png` / `s64_reference_wl_1600.png` — gauge rows with the same
  column anatomy (# · Symbol·setup · Distance gauge · State · Coverage · Age · Watch), the
  `N of M fresh` header with the cap stated, the same overflow/protection wording pattern,
  the same sort segment behaviour.
- FEED cell: `s64_product_feedcell_off_1600.png` / `_active_1600.png` vs
  `s64_reference_24c_1600.png` — chip + monitor status only; the cell opens Health.
- Health / outbox: `s64_product_health_off_1600.png` / `_active_1600.png` / `_outbox_1600.png`
  / `_error_1600.png` / `_active_1280.png` vs `s64_reference_24c_1600.png` /
  `s64_reference_ob_1600.png` — capability / rate-limit / clocks / gaps cards and the outbox
  with the same four columns (Event · State · Destination · Receipt), dry-run/blocked/
  unconfirmed/sent distinct, destination redacted, `sent` only with a receipt.

Report: `views/audit/s64/s64_cold_review_report.json`.

## 4. Fix cycle (issue → fix → after)

1. **F1 — real module bug, caught by the new suite's first run (62/71):** the Health view
   never set `state:'active'` (`buildHealthView` returned the initial `disabled` state even
   with a valid store), so the live-inputs cards could never render. Fixed in
   `ui/js/feed_health.js` (one line) → suite 71/71. The fix landed while the first staging
   build was still assembling its HTML, so sub01 already contains it (string-verified); the
   delivered sub02 is the clean re-build from the frozen sources that the cold review ran
   against.
2. **F2 — fixture clock format (test-only):** the three clocks render `HH:MM:SS`
   (`clockSecOf`), the fixture expected `HH:MM`; fixture corrected before delivery.
3. **F3 — feed-cell DOM fixture needed a fixed sandbox clock (test-only):** `mountFeedCell`
   paints on the real `Date.now`; the harness gained a `fixedNow` option so the fixture cell
   renders `17 of 22 fresh` instead of stale counts.
4. **F4 — expectation semantics aligned to the module's stamp-driven classes (fixture-only):**
   `No frozen plan` / `Inspect only` rows carry underlying state `waiting` (their designed
   words live in the stamps) and the unit-less row classes as `fresh` — the fixture now
   mirrors the module's documented rules exactly.

## 5. Build + conservation

```
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe build_theme_matrix.py \
  --file ../data/bhavcopy/sec_bhavdata_full_02102026.csv \
  --out views/staging/s64_watchlist_feed_health_20261005_hermes_sub02.html \
  --no-history --no-persist
```

Frozen input sha256 `a59ef1a612abd664c4d002b2819c8e4e6764ad6bb8923764b3070bed2d10e336` verified
before both builds (session 2026-10-01). Canonical `market_map_2026-10-01.html` byte-identical
`61eee99843986e9524f34eaf9bae91e32032e4d59371e552dab25e2bd9977dc3` (checked in the protection
snapshots). The 2026-10-04/05 orchestrator remediation sources this node does not touch, the
S-60 shared contract files (`needed.js` / `newsprint_needed.css`) and the S-63 layer
(`obs_facet.js` / `obs_facet.css` — reused, not forked) all unmoved across the window;
remediation fix-strings present in `shell.html` / `app.js` / `today.js` / `live_facet.js`.
Protection: `python tools/s64_protection_check.py before|after` + `python
tools/s64_protection_compare.py` -> **OK** (JSONs in `views/audit/s64/`).

## 6. Test commands and results

```
node tools/test_s64_feed_health.cjs                 -> 71/71 PASS (model + DOM fixtures)
node tools/s64_cold_review.cjs <sub02 artifact>     -> 34/34 checks PASS; 19 shots
python tools/s64_protection_check.py before|after   + python tools/s64_protection_compare.py -> OK
fixtures: python tools/live_shortlist/make_s64_fixtures.py market_map_2026-10-01.html <out>
```

Consoles/reports: `views/audit/s64/s64_new_suite_console_20261005.txt`,
`s64_cold_review_report.json`, `s64_cold_review_console_20261005.txt`,
`s64_fixtures_console_20261005.txt`, `protection_*.json`.

## 7. Limitations / open items

- The observation store is **DISABLED by default** (no admitted provider): the real artifact
  renders the complete off states; every live-looking capture is a labeled staging fixture
  (store injected + fixed clock) built through the real store code — nothing becomes product
  data, and no provider/model is admitted.
- Rate-limit **use** is not measured (the poller runs outside the page); the 20-name cap,
  60 s poll floor and 180 s exchange-age budget are configurable engineering defaults, not
  market-data guarantees.
- A watch is not a position: the surfaces carry no P&L, fills or exit language.
- S-64 stays RUNNING in the graph; recording/verify/promotion is the orchestrator's step.
