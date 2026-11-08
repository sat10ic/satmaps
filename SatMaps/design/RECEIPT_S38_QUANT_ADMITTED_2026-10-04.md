# S-38 admitted-path completion receipt - Quant preset over the admitted FYERS source (DEC-085)

**Attribution-ID:** attr-satmaps-s38-quant-admitted-20261004-sub01
**Node:** S-38 ("G6 - versioned desktop Screener presets and result-to-shortlist handoff")
**Date:** 2026-10-04 (lane ran ~21:00-22:15 IST) - **Interpreter:** C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe
**Lane:** LANE-1 BUILD (build_theme_matrix.py owned by this lane; unique staging output name)
**Posture:** delivered to the orchestrator for audit/record. **NO promotion, no spec_loop --record, no graph
edit** (S-38 stays BLOCKED in design/build_graph_spec_v1.json until the orchestrator records).
**Gate:** SATMAPS_S39_ADMITTED=1 read FILE-FIRST from ../.env (DEC-085). Nothing in this lane flips a gate.
**Supersedes nothing:** the S-39 admission receipt (design/RECEIPT_S39_FYERS_ADMISSION_2026-10-04.md) and the
S-38 mechanics review (design/S38_SOURCE_REVIEW_2026-10-04.md) remain the prior evidence; this receipt adds
the result-interaction acceptance over the admitted source.

## 1. What this completes

S-38's remaining acceptance (blocked on S-39 admission, now flipped by DEC-085): wire the product's Quant
preset to the admitted FYERS path - a dated universe built from the provider's public symbol master with
REAL expiries, 15-minute candles via the FYERS REST history path, and the result interactions the node
acceptance names: ONE result population feeding compact cards / sortable table / detail; detail using the
ACTUAL dated candles and separating rule match vs shape description vs tested performance (performance NOT
EVALUATED); matched/evaluated/unknown/failed counts with missing-data states and no fake zeros; a row that
opens the existing stock detail; explicit-only shortlist add/remove/dedupe; honest freshness labeling.

## 2. Dated universe - master-built, real expiries (membership logic REAL)

- Master: https://public.fyers.in/sym_details/NSE_FO.csv, HTTP 200, 81,280 rows, 653 futures rows,
  sha256 3acac8779547e7c8a1bd6b1785dce3712fbeb2a18294831b3aa6a635fe6ceafa, col7 update marker 2026-10-01
  (fetched 2026-10-04 21:23 IST).
- Underlyings observed: 219 with futures rows; 6 excluded as index products (NIFTY, BANKNIFTY, FINNIFTY,
  MIDCPNIFTY, NIFTYNXT50, NIFTYFPI) - exclusion set recorded in the payload; 213 stock-futures underlyings.
- Derivation (S-39 convention reused verbatim: parse_symbol_master + universe_from_master): per underlying,
  the nearest master-listed futures expiry >= as_of. For as_of = session 2026-10-01: all 213 members carry
  REAL expiry 2026-10-27 (the master's last-TUESDAY reality; the code's last-Thursday convention remains
  recorded as stale for current months, not smoothed).
- Membership is a CURRENT master snapshot: no historical vintage; 2025/2024 vintages remain inadmissible
  (S-39 measured). Recorded as a payload gap, not hidden.

## 3. Scan session - Sunday honesty

- Scan ran Sunday 2026-10-04 ~21:23 IST. The most recent trading session is **2026-10-01**:
  2026-10-02 returned provider `no_data` (exchange holiday) for a symbol with candles on 2026-10-01,
  2026-09-30 and 2026-09-29; the repo's frozen bhavcopy `sec_bhavdata_full_02102026.csv` (sha
  A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336) carries 01-Oct-2026 data and is
  byte-identical to sec_bhavdata_full_01102026.csv. Session choice is recorded in the payload
  (sessionSelection) and in the scan console.
- Fetch: 213/213 members returned 15-minute candles (26 bars each; first bar 09:15-09:30 IST on every row;
  last bar start 15:30 IST), total 5,538 candles, 0 provider errors. Throttle 0.32 s/call (well under the
  documented 200 req/min); JSONL resume cache in tmp/ (no new calls on re-assembly).

## 4. Rule evaluation - EXACT source tree

- Evaluator reused from tools/s39_fyers_admission.py: SOURCE_RULE tree with the 1.5 multiplier and the
  SIGNED denominator preserved exactly; =1/=2 are the day-ordinal first two candles; zero denominator is
  `error` (undefined), missing fields are `unavailable`, never collapsed to false.
- Outcomes (session 2026-10-01, whole 213-member universe): matched 6 / not matched 207 / unavailable 0 /
  error 0; evaluated 213 of 213. Matches: NSE:ADANIGREEN26OCTFUT, NSE:BHARTIARTL26OCTFUT,
  NSE:ICICIGI26OCTFUT, NSE:MAXHEALTH26OCTFUT, NSE:PETRONET26OCTFUT, NSE:POLYCAB26OCTFUT.
- These are RULE MATCHES ONLY. No tested performance is measured or claimed anywhere (admission parity is
  not efficacy; the S-39 bounded parity result stands as admission evidence only).

## 5. Result interactions (acceptance mapping)

- ONE population: the payload's rows array feeds the compact cards, the sortable table and the detail panel.
  Cards = 213, table rows = 213, counts line = recomputed partition (cold review asserts equality).
- Counts + states: line "matched 6 . not matched 207 . unavailable 0 . error 0 . evaluated 213 of 213"
  (separators are the middle dot U+00B7 in-product); a legend maps the acceptance vocabulary:
  "unavailable (unknown): missing or incomplete data, no verdict. error (failed): the rule could not be
  computed (e.g. a zero denominator)". Missing-data states render as state chips with a reason in the
  detail (fixture-verified: no_candles_for_session, zero_denominator); no fake zeros - the 0/0 for
  unavailable/error is a REAL measured partition, and fixture rows with non-zero counts render those.
- Detail: "Actual dated candles - session 2026-10-01" table (both day-ordinal bars with real IST bounds and
  full O/H/L/C/V, e.g. 09:15-09:30 O 1282 H 1283.6 L 1264.1 C 1282.1 V 145800; 09:30-09:45 O 1282.1
  H 1300.9 L 1282.1 C 1300 V 256200), a collapsible all-session candles table (26 bars), then three
  separated sections: "Rule match" (leg-by-leg from the exact tree with computed values), "Shape
  description (plain description, not a score)", "Tested performance: NOT EVALUATED - no return, win rate,
  ranking or edge is measured or claimed".
- Row -> existing stock detail: the drawer and shortlist are equity-keyed, so a futures row hands off
  through its UNDERLYING equity, labeled in the button ("Open stock detail - underlying ADANIGREEN"); the
  cold review confirms the drawer opens with the underlying symbol and that opening it does not touch the
  shortlist.
- Shortlist: explicit-only via the shared contract window.SATMAPS_WATCH (STATE.watchlist +
  satmaps_watchlist localStorage; no second store). Watch buttons carry data-source/data-session and a
  title naming the underlying and session; duplicate identity never double-adds (contract refusal +
  fixture-verified); add/remove verified on the real artifact.
- Typed sort: numeric O1/H1/L1/C1/C2 columns, stable, nulls last both directions; cold review asserts the
  full 213-row order equals an independently computed stable sort for asc and desc.

## 6. Freshness + provenance

- Payload freshness: class "unverified" - "Provider feed timing class not established (no in-session
  observation yet). No SLA is implied by this scan." Rendered as a "Freshness: unverified" chip and in the
  preset facts; the Monday in-session observation remains the S-39 open item; never an SLA.
- Versioned preset provenance rendered: version 1.0; source URL + checked date; universe (master-built
  dated universe, 213 members, expiry 2026-10-27, as of 2026-10-01); timeframe (15-minute candles);
  required fields (O1, H1, L1, C1, C2); data-through 2026-10-01; plus the readable rule summary and the
  "Admitted . DEC-085" badge.
- Disabled-state wording kept for the no-payload path (all six S-39 source needles still present; the
  disabled state is re-verified in the cold review via an explicit null payload).

## 7. Source changes (this lane)

- tools/s38_quant_admitted_scan.py (new): gate check (file-first), master fetch/parse/universe via the S-39
  conventions, throttled cached candle fetch, exact-tree evaluation, payload assembly with partition assert,
  SecretGuard scan. Refuses to run when the gate is not "1".
- ui/js/screener.js (modified): payload resolution (opts.result own-property > embedded
  <script id="screener-quant-result"> > window var), admitted preset view, provenance/freshness facts,
  result legend, state cells, cards as detail openers, detail panel (actual candles / rule legs / shape /
  tested performance), underlying handoff for drawer + shortlist, source/session attrs. Disabled path and
  PRESETS object unchanged (old suites 26/26 + 12 checks still green).
- ui/css/app.css (modified): admitted-path styles (.sc-freshness, .sc-legend, .sc-state, .sc-detail*,
  .sc-admitted) appended after the existing S-38 block.
- build_theme_matrix.py (modified): new optional --screener-result flag; validates (status "admitted" +
  count partition) and embeds the payload HTML-safe (</ escaped). Absent flag -> byte-identical bundle
  behavior to before (no payload, honest disabled state).
- ui/js/screener_eval.js: UNCHANGED (conservation check: byte-identical between hermes02 and this artifact).

## 8. Tests (commands + results)

- `python tools/test_s38_quant_admitted.py` -> **40/40 PASS, exit 0** (views/audit/s38/s38_quant_test_console_20261004.txt):
  universe fixture (index exclusion, nearest-expiry, roll, empty), rule-tree edges (1.5 inclusive/exclusive,
  signed denominator negative, ratio == 2 boundary, strict ANY edges, day-ordinal with shuffled input + a
  tempting last bar, zero denominator error, missing field unavailable, incomplete candle, session
  mismatch, partition counts, gate-off never true), and a full REPLAY of the real payload: O1..C2 recomputed
  from the embedded candles for all 213 rows, plain-arithmetic leg recomputation, outcome/state/counts
  equality, bar-grid invariants, no tested-performance vocabulary, freshness not an SLA, and no credential
  value in the payload.
- `<codex-node> tools/s38_quant_admitted_test.cjs` -> **58 checks PASS, exit 0**
  (views/audit/s38/s38_quant_dom_test_console_20261004.txt): embedded-payload path, provenance, counts,
  one-population, states, detail (actual candle values, sections, NOT EVALUATED), drawer + shortlist
  handoff, dedupe fixture, sort, disabled fallback, wiring greps.
- Existing suites re-run green on the modified source: tools/screener_surface_test.cjs **26/26 PASS**,
  tools/screener_eval_test.cjs **12 checks PASS**, tools/screener_results_test.cjs **all PASS**.
- tools/test_s39_admission.py -> **133/133 PASS** (its static disabled-state checks on the modified
  screener.js still pass).
- Cold review `<codex-node> tools/s38_quant_cold_review.cjs <artifact>` ->
  **0 failures / 0 console errors / 0 page errors / 0 remote requests, exit 0**
  (views/audit/s38/s38_quant_cold_review_console_20261004.txt + s38_quant_cold_review_report.json).
  Cases: A-cold-admitted (1600x1000; counts/states/freshness/legend/provenance; 213 rows = 213 cards;
  C2 sort asc/desc equals payload-derived order; detail with actual candles + sections + NOT EVALUATED;
  detail->drawer on underlying; watch add/remove on the underlying; row->drawer on underlying; shortlist
  untouched by opens), B-laptop-1280 (0 px overflow, 213 rows, freshness), C-fixture-states (labeled
  runtime fixture: matched/not matched/unavailable/error chips, counts "matched 1 . not matched 1 .
  unavailable 1 . error 1 . evaluated 2 of 4", unavailable reason + NOT EVALUATED in detail), C-disabled
  (explicit null payload -> disclaimer, 0 tables/rows).
- Screenshots (true viewport + panel, viewed): views/audit/s38/s38quant_caseA_screener_1600.png,
  s38quant_caseA_results_1600.png, s38quant_caseA_detail_1600.png, s38quant_caseA_drawer_1600.png,
  s38quant_detail_viewport_1600.png, s38quant_detail_panel_1600.png, s38quant_detail_viewport_1280.png,
  s38quant_caseB_screener_1280.png, s38quant_caseB_results_1280.png, s38quant_caseC_fixture_states_1600.png.
  Vision read: composition clean at both widths; the fixture-states vision read HALLUCINATED detail text
  for the fixture rows - the DOM assertions in the probe are authoritative for those strings (recorded,
  vision unreliable there).

## 9. Staging build + conservation + canonical protection

- Build: `build_theme_matrix.py --file ../data/bhavcopy/sec_bhavdata_full_02102026.csv
  --out views/staging/s38_quant_admitted_20261004_hermes_sub01.html --no-history --no-persist
  --screener-result design/data/S38_QUANT_SCAN_2026-10-01.json` -> exit 0, 42,199,496 B (41,210 KB),
  sha256 77c79efdd75a3bd173f3c9f48822cf1eed0124e32699ed3fc81765d608d889ec. Frozen input sha verified before
  the build. Console: views/audit/s38/s38_quant_build_console_20261004.txt.
- Embedded payload: exactly ONE real <script id="screener-quant-result" type="application/json"> tag;
  compact JSON parses in-page (probe) and offline (tests); no "</" escape needed (none present).
- Conservation (tools/s38_quant_conservation_check.py, console in views/audit/s38/
  s38_quant_conservation_console_20261004.txt): screener_eval.js byte-identical; screener.js old 198 lines
  -> new 456 lines (+282/-24; header comment rewrite + admitted-path wiring only); payload tag 0 in
  hermes02 / 1 in the new artifact; all six disabled-state needles present. Byte delta +7,109,847 B is
  dominated by post-hermes02 work from OTHER lanes embedded by the same builder (epBoard/epFollowThrough/
  buildIpoCasebookModel models are absent in hermes02 and present here; source drift in shared files), plus
  this lane's payload (~0.56 MB compact) and screener surface (~0.02 MB).
- Canonical protection (preflight_hashes_quant_before/after/after2.txt): market_map_2026-10-01.html,
  track_record.json, track_record_gz.json, focus_zone_log.jsonl, run_live.py and the frozen bhavcopy are
  byte-identical across the build window. The ONLY canonical-set change is ui/js/levels.js
  (34058b62... -> 3ee3ac37...), which is the ORCHESTRATOR remediation edit at 21:53:11 IST, not this
  build (mtime-documented; recorded below).

## 10. External orchestrator edits (recorded, not reverted; no rebuild)

The orchestrator remediation landed at 21:53:05-21:53:19 IST in ui/html/shell.html, ui/js/app.js,
ui/js/levels.js, ui/js/copy.js. This lane does not touch those files. Because the builder reads
ui/html/shell.html and ui/js/app.js at MODULE import (21:47:55, before the edits) and levels.js/copy.js
late during rendering (~21:58), the final artifact embeds a MIXED state:
- ui/html/shell.html: PRE-remediation copy (marker "gate-clrange-hint" absent; present in the current file).
- ui/js/app.js: PRE-remediation copy (the 21:53 clHint sync is absent; present in the current file).
- ui/js/levels.js and ui/js/copy.js: POST-remediation copies (extracted blocks byte-identical to current).
Per the orchestrator instruction ("do not rebuild just for this"), no rebuild was performed; the
divergence is recorded here and in the work-log row. None of it touches the screener surface; the cold
review shows 0 console/page errors on the artifact as built.

## 11. Secrets

SecretGuard (union of .env + inherited env values) scans: scan payload CLEAN; final artifact scan - the
only hit is FYERS_REDIRECT_URI, which is the PUBLIC OAuth redirect URL hard-coded in ui/js/app.js
(https://trade.fyers.in/api-login/redirect-uri/index.html, present in hermes02 too - pre-existing app
code, not a credential). No token/secret/client-id value appears in any output. ../.env read read-only;
values never printed or logged.

## 12. Limitations / carried-open

1. Freshness class remains UNVERIFIED until the Monday 2026-10-05 in-session observation (S-39 open item);
   the product renders exactly that, never an SLA.
2. Universe = current master snapshot only; historical vintages (2025/2024) not admissible; weekly
   contracts and holiday expiry shifts not modelled; the last-Thursday convention stays recorded-stale.
3. This scan is ONE session (2026-10-01) of rule matches - not efficacy, not a parity claim, no tested
   performance; 6 matches is not a signal count.
4. Index futures are excluded by an explicit observed set (recorded in the payload).
5. The artifact embeds a mixed shell/app.js state vs the orchestrator's 21:53 remediation (section 10).
6. S-38 remains BLOCKED in the graph; recording/promotion is the orchestrator's step. The node note should
   be updated by the orchestrator on record.
7. The payload quotes provider grid observations as-is (26 bars/session incl. the 15:30-15:45 bar;
   selection is order-based so it cannot affect =1/=2).

## 13. Files + hashes (sha256)

- tools/s38_quant_admitted_scan.py 23572 B d57641df1bbcba3a1b19f99aa2d333a371ee8e76f6739a3415f3890004be1279
- tools/test_s38_quant_admitted.py 16639 B 847c42c3e5cb0dd04f4ab04df49a244c46adcf1158b1229d9842d60ec6669f5b
- tools/s38_quant_admitted_test.cjs 16505 B 4154ca6b927e95384135b6f68186e6136ab715529ca4e12674435d3c85b84c84
- tools/s38_quant_cold_review.cjs 20659 B 8b3c1ff6eea34c460e6c1fa23682a5494d1fabfa7f12fb7810af0269b14d8728
- tools/s38_quant_conservation_check.py 3575 B f19d540724da55bfdaff0aa266d91284eb2a74d8bb6a64a765b51de47c8880ef
- ui/js/screener.js 22897 B 9031e84deb54b02f886d60543778077f1fbc838f2234f743dd299d82032f6c03
- ui/js/screener_eval.js 5199 B 059374e22ec3f9001c2c973cf1fa7f0cf26153b9daa6eb2e0f33a7a891832873 (unchanged)
- ui/css/app.css 254069 B 384ea55ba57ed9a035d19a8be3f3c683c5a10d5db74d37338d09caa6905437fb
- build_theme_matrix.py 593307 B e4a3b71e38dec2a95dc9c59bd0b859f3f6880ba277d9ed0e2adce3ba1328ca3a
- design/data/S38_QUANT_SCAN_2026-10-01.json 990107 B 911c79fcd2876b8022db0ea75cb62b10e1bc0085ab777bc1aac7b0d18dc289c6
- views/staging/s38_quant_admitted_20261004_hermes_sub01.html 42199496 B 77c79efdd75a3bd173f3c9f48822cf1eed0124e32699ed3fc81765d608d889ec
- Evidence consoles: views/audit/s38/s38_quant_scan_console_20261004.txt,
  s38_quant_build_console_20261004.txt, s38_quant_test_console_20261004.txt,
  s38_quant_dom_test_console_20261004.txt, s38_quant_cold_review_console_20261004.txt,
  s38_quant_cold_review_report.json, s38_quant_conservation_console_20261004.txt,
  preflight_hashes_quant_before/after/after2.txt, screenshots listed in section 8.
