# S-39 FYERS provider admission — coverage, rights, universe, fixtures, disabled state

**Attribution-ID:** `attr-satmaps-s39-fyers-admission-20261004-sub01`
**Node:** S-39 (`design/build_graph_spec_v1.json`, status RUNNING, lane `data/admission`)
**Date:** 2026-10-04 · **Interpreter:** `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe` (Python 3.14, `fyers_apiv3` 3.1.12 — the interpreter with the FYERS SDK; bare `python`/`python3` on PATH are the Hermes runtime and **lack** it)
**Verdict:** **ADMISSION NOT PASSED — BLOCKED (external, owner action). Candle coverage was NOT measured.**
*(blocked-state record — SUPERSEDED by the §10 addendum, 2026-10-04 completion lane: coverage is MEASURED, a bounded bar-boundary parity ran on real candles, the public symbol master is reachable. Full admission is still NOT passed; the product gate remains unset.)*
**Parity:** **WITHHELD** (explicitly, not merely untested).
*(SUPERSEDED by §10.2: bounded bar-boundary parity ran on real candles as admission evidence; PRODUCT parity claims remain withheld.)*

**Supersession map (2026-10-04 completion lane):** §2 coverage UNMEASURED → §10.5/§10.2 (measured); §3 delay caveat → §10.3 (one observation, still OPEN); §4 universe → §10.4 (master-validated sample); §9 remaining list → §10.7. §§1, 5–8 remain accurate as the blocked-state record.

---

## 1. Auth result — the blocker, stated exactly

Two documented routes were attempted, in order. Both were run against the real API; neither
secret value was printed, logged, written or committed at any point.

| # | Route | Result |
|---|---|---|
| 1 | `GET /profile` with the static `FYERS_TOKEN` | HTTP 200, `s=error`, **code `-8`**, message *"Your token has expired. Please generate a token"* |
| 2 | `POST /api/v3/validate-refresh-token` (app_id + secret + `FYERS_REFRESH_TOKEN`, sha256 `appIdHash`) | HTTP 400, `s=error`, **code `-502`**, message *"Please provide your valid pin"* |

Credential facts (names and lengths only — values never leave memory):
`FYERS_CLIENT_ID` 14 · `FYERS_APP_ID` 14 · `FYERS_SECRET_ID` 10 · `FYERS_SECRET_KEY` 10 ·
`FYERS_TOKEN` 653 · `FYERS_REFRESH_TOKEN` 655 · **`FYERS_USER_ID` length 0 · `FYERS_PIN` length 0**.

The refresh route reached the provider and failed on its own documented precondition: a PIN.
`FYERS_PIN` is present as a key but **empty**, so the request cannot be completed from the
`.env` as it stands. The code stops there deliberately — no PIN is guessed, prompted for, or
typed, and no TOTP flow was attempted. Refresh routes C and D (cross-pairings of app id and
secret) were tried and returned the identical `-502`, so this is not a wrong-credential-pairing
artefact.

**This is an owner action, not a code defect.** FYERS tokens expire at the next 06:00 IST and a
new one requires a human browser login. The prerequisite is one of:

1. run the documented interactive flow — `scripts/refresh_token.py` (workspace root) generates
   the auth-code URL, exchanges the code, and prints the new token for the owner to place in
   `../.env` as `FYERS_TOKEN`; or
2. place a valid `FYERS_PIN` in `../.env` so the non-interactive `validate-refresh-token` route
   can complete unattended thereafter.

Until then **no authenticated FYERS call beyond `/profile` and `validate-refresh-token` was
possible**, and every coverage number below is therefore honest-unknown.

## 2. Coverage — measured: NOTHING (this is the load-bearing gap)

| Quantity | Value |
|---|---|
| Probe matrix entries (pre-registered before the run) | 9 |
| Symbols the matrix would use | 5 liquid stock futures x 2026-10-01, + 2026-09-01, + 2025-06-03, + 2024-06-03 |
| Authenticated `/history` calls issued | **0** |
| 15-minute candles measured | **0** |
| 1-minute candles measured (cross-check) | **0** |
| First-bar boundary (is it 09:15–09:30 IST?) | **UNMEASURED** |
| Provider delay class (live vs delayed) | **UNMEASURED** |
| Historical-intraday retention limit | **UNMEASURED** |

The probe harness is built and correct — `run_coverage_probe()` issues the pre-registered
matrix at resolutions `15` and `1` and records symbol, status, candle count, first/last bar
bounds and sessions seen. It refuses cleanly rather than fabricating: with no authenticated
client it returns `refusal: "no authenticated FYERS client: coverage NOT measured"` and writes
zero candle counts. **Re-running one command after a valid token restores the measurement.**

Not measured means not admitted. Per S-39's done_condition, candle coverage and rights must be
*independently* admitted; coverage is currently **not admitted**.

## 3. Rights — conditionally favourable, with two open caveats

Provider: the **owner's own FYERS account**, personal-use analysis tool. Documented platform
terms, read from `myapi.fyers.in/docsv3` on 2026-10-04:

- *Individual apps are "created for your own personal usage … can be used only by the creator of
  the app and no other client can login and make use of this particular app."* → personal-use
  analysis on the owner's own account is the sanctioned use.
- Historical data sits behind the **Market Data** permission template. The app's granted
  template was **not verifiable this session** (`get_profile` failed), so it is **OPEN**.
- Rate limits (Standard plan): **10 req/s, 200 req/min, 1,00,000 req/day**. A full dated-universe
  sweep is budgetable: 9 probe calls is nothing; a 25-symbol x 60-session sweep is ~1,500 calls.

Own-account data use is therefore acceptable. **No redistribution** of candles, no shared or
resold feed, no third-party distribution. **Delay caveat:** whether this account receives live
or delayed ticks is **not established** — no `/quotes` or `/market-status` call was possible
without a token. Freshness class remains **UNKNOWN** and must be stated wherever data is
eventually shown.

## 4. Dated futures universe — method built, feasibility PARTIAL, gaps explicit

Method: `NSE:<UNDERLYING><YY><MON>FUT` (e.g. `NSE:RELIANCE26OCTFUT`), with monthly expiries
computed as the **last Thursday** of each month (verified in-test for 2026-10 -> 2026-10-29).

Feasibility: **the method is implementable; the membership set is not admissible today.**

- **Unvalidated symbol strings.** FYERS publishes **no reachable public symbol master** — probed
  directly: `myapi.fyers.in/symbol-master` -> **HTTP 404**. The repo's own review recorded the
  same gap (`design/archive/REVIEW_WAVES_W1-W14_2026-09-17.md` §7.2). Every string must be
  validated against a live `/quotes` or `/history` response before it can be treated as real.
- **No expiry master.** No FO series list and no FYERS master are available to this lane.
- **Nearest-contract approximation.** `universe_for_date()` returns the nearest not-yet-expired
  monthly contract per underlying. This is a **candidate** set with `"admitted": false` — it is
  not exchange membership.
- **Not modelled:** weekly contracts, holiday/short-session expiries, roll semantics.

Bounded sample: for 2026-10-01, five underlyings (`RELIANCE`, `HDFCBANK`, `ICICIBANK`, `INFY`,
`TCS`) produce five candidate symbols on expiry 2026-10-29. **Zero of those five have been
confirmed to exist at the provider.** A repo-side F&O list exists (`fno_symbols.json`, 210 bare
equity names) but it carries **no expiry dimension**, so it cannot date a universe.

## 5. Source-rule fixtures — 84/84 PASS, engine unchanged where the source is surprising

`tools/test_s39_admission.py` — **84/84 PASS, exit 0.** Fixtures are LABELED test data; they never
reach a product artifact and are never Quant results.

The rule tree is pinned exactly as observed, with the two surprises preserved verbatim:

- outer **ALL**: `C1 <= O1 * 1.5` and signed `(O1 - L1) / (C1 - O1) >= 2`;
- inner **ANY**: `C2 > H1` or `C2 < L1`;
- `=1` / `=2` are the **first and second candles of the day** (day-ordinal), never bars-ago.

Edge cases covered, each asserted rather than assumed:

| Case | Assertion |
|---|---|
| 1.5 multiplier | `C1 == O1*1.5` passes (inclusive); `O1*1.5 + 0.01` fails; tested **in isolation** |
| **Signed denominator** | a down-close (`C1 < O1`, negative divisor) **FAILS** — an `abs()` would have passed it; a deeper low does not rescue it |
| ratio boundary | exactly `2` passes (inclusive); a *larger* `C1-O1` divisor (105.1) fails |
| inner ANY | `C2>H1` and `C2<L1` both match; `C2==H1`, `C2==L1` and interior `C2` do **not** (strict) |
| no rescue | an inner-ANY pass cannot rescue a failed outer leg |
| **day-ordinal, not bars-ago** | with the LAST bar of the day deliberately shaped to match, the engine still selects 09:15 and 09:30 bars; shuffled input does not change selection |
| session grid | 25 x 15-minute bars from 09:15 IST, last bar closing 15:30 IST |
| disabled | gate off -> `unavailable`, never `true` and never a definite `false` |
| missing | each of O1/H1/L1/C1/C2 absent -> `unavailable` (never collapsed to false) |
| zero denominator | `C1 == O1` -> **error** (undefined), not `inf`, not a pass; an inner pass cannot mask it |
| incomplete candle | a second bar not yet closed at data-through -> `incomplete_candle`, refused |
| session | candles from another date refused; pre-open print clamps into the first bar |
| universe | outside the dated universe, or membership unknown -> `not_in_dated_futures_universe`, and **not** counted as a definite non-match |
| counts | `matched + notMatched + unavailable + error == total`, asserted; `evaluated` = matched + notMatched |
| truth precedence | ALL: false > error > unavailable > true; ANY: true > error > unavailable > false |

**Two findings recorded, not smoothed:**

1. **Leg 1 is never the deciding leg.** With the signed denominator and positive prices, leg 2
   forces `C1-O1 <= (O1-L1)/2 < O1/2`, hence `C1 < 1.5*O1` — so `C1 <= O1*1.5` is implied and
   can never reject a row that leg 2 accepted. Proven in-test (A6), not asserted from reading.
   The 1.5 multiplier is still preserved exactly as the source states it; the observation is a
   redundancy, not a licence to "fix" the rule.
2. **Post-close prints land outside the session grid.** A 15:45 IST print falls in a slot after
   the 25-bar session. It can never become the `=1` or `=2` day-ordinal bar (selection is
   order-based), so it is recorded as a provider-side data-quality check rather than silently
   clamped.

## 6. Disabled state — verified, Quant stays off

Cold load of the **existing** S-38 staging artifact (no product build, no `ui/` edit, no
`build_theme_matrix.py` run):
`tools/s39_disabled_state_probe.cjs` on `views/staging/s38_screener_review_20261004_hermes02.html`
-> **0 failures, 0 console errors, 0 page errors, 0 remote requests** (evidence:
`views/audit/s39/`).

| Check | Result |
|---|---|
| preset `status` | `unavailable` |
| `dataThrough` | `null` |
| status line | "Intraday candle data needed. No dated futures universe or complete 15-minute candle source is admitted." |
| disclaimer | "No results are shown because this scan was not run. This is not a zero-match result." |
| result rows / cards / buttons / Watch buttons / counts line | **0 / 0 / 0 / 0 / none** |
| source-rule text | retains "× 1.5" and "using the signed denominator" |
| 1280x800 | 0 rows, 0 px horizontal overflow |
| re-mount with no payload | stays disabled, disclaimer intact |

Static source proof (`verify_disabled_state()` on `ui/js/screener.js`): all six checks pass.
Engine-side proof: `evaluate_gate()` returns **False** unless `SATMAPS_S39_ADMITTED=1`, and no code
path in this lane sets it.

**Parity claims are WITHHELD** — recorded in the probe report and in the coverage JSON, not left
as an omission. Nothing here says Quant is implemented, parity-passed, or matched.

## 7. Secrets

Read-only `../.env` via the same pattern as `live_server.py::load_env` (`setdefault`, quote
strip, no write). Enforced by `SecretGuard`, which scans every emitted artifact for credential
values and raises on a hit; the coverage JSON is written only after it passes. Outputs carry
key **names**, presence flags and lengths only. No token file was created or modified; the
refresh response (had it succeeded) would have stayed in process memory.

## 8. Contradictions recorded

1. **"FYERS authorized as candidate provider" vs no usable credential.** The owner override
   authorizes the provider; the account's token is expired and the unattended refresh route is
   missing its PIN. Authorization is recorded; capability is not.
2. **Coverage receipt exists, coverage is zero.** This receipt documents *why* coverage is
   unknown. It is not a substitute for a measurement.
3. **Symbol format documented, symbols unvalidated.** The `NSE:...FUT` convention is stated in
   the FYERS docs for other segments and is the accepted community convention, but no
   provider-side master was reachable (404) and no live quote confirmed any string.

## 9. What remains for full admission

Owner action first:

1. refresh the token via `scripts/refresh_token.py` (or set a valid `FYERS_PIN` in `../.env`).

Then, in order, with nothing assumed:

2. re-run `tools/s39_fyers_admission.py --probe` — measures 15-min and 1-min candle coverage for
   the nine pre-registered symbol/date pairs, bar boundaries, candle counts and API limits;
3. confirm futures symbol strings against a live `/quotes` response (or another master source),
   then admit a dated universe with real expiry logic;
4. re-run the disabled-state probe and, only then, the bounded bar-boundary parity check on real
   candles;
5. an owner-recorded admission decision (gate `SATMAPS_S39_ADMITTED`) before Quant may leave the
   disabled state; S-38's result-interaction acceptance then unblocks.

---

## 10. ADDENDUM — 2026-10-04 completion lane: measured coverage, bounded parity, rights, symbol master

**Lane:** `attr-satmaps-s39-completion-20261004-sub01` (single writer; orchestrator audits).
**Gate:** `SATMAPS_S39_ADMITTED` remains UNSET — nothing in this lane flips it; Quant stays disabled.

**Artifacts (this addendum's evidence):**

- `design/data/S39_FYERS_COVERAGE_2026-10-04.json` — regenerated sections `parity`, `rights`,
  `coverage.unmeasured_questions`, `universe`; new `credential_resolution`, `profile_recheck`,
  `quotes_freshness`, `symbol_master`, `coverage.symbol_validation`, `coverage.retention_probe`.
- `tools/s39_fyers_admission.py` — extended (`--completion` mode; file-first credential
  resolution; parity/retention probes; symbol-master parse; `--scan`).
- `tools/test_s39_admission.py` — extended: **133/133 PASS, exit 0**.
- `views/audit/s39/s39_completion_console_20261004.txt`, `views/audit/s39/s39_test_console_20261004.txt`.

### 10.1 Credential resolution — a stale inherited shell token shadowed the fresh .env token (recorded)

`.env` was updated 20:36:53 IST and the orchestrator's probe ran at 20:38 IST. By 20:45 IST every
call from this lane failed (`-8` expired / `-15` / `-16`) although the file token was fresh. Root
cause, measured: the **shell environment carried an older `FYERS_TOKEN` (653 chars)** which
`setdefault` semantics kept in place of the fresh file value. Source test against `/profile`:
**env_file → HTTP 200, `s=ok`; inherited_env → HTTP 401, code `-8`**. The lane now resolves
credentials **file-first** (`resolved_fyers_env`), verifies the sources, and `SecretGuard` scans the
**union** of file + inherited values. No value printed/logged/written; `fyersApi.log` /
`fyersRequests.log` re-scanned clean; no token file created.

### 10.2 Bounded bar-boundary parity on REAL candles

Pre-registered matrix (written before the run): the five OCT contracts on 2026-10-01, the same
still-listed contract on 2026-09-01, and the three expired-contract pairs. 15-min candles via FYERS
`/history`; `=1`/`=2` selected as the **day-ordinal** first two bars; the exact source tree
(1.5 multiplier, SIGNED denominator) evaluated with `gate_on=True` **inside the probe only** — no
product path sets the gate; outcomes are admission evidence, not results.

| symbol | session | bars | O1 | H1 | L1 | C1 | C2 | outcome |
|---|---|---|---|---|---|---|---|---|
| NSE:RELIANCE26OCTFUT | 2026-10-01 | 26 | 1185.5 | 1188.9 | 1184.2 | 1188.7 | 1188.0 | false |
| NSE:HDFCBANK26OCTFUT | 2026-10-01 | 26 | 710.5 | 721.8 | 710.0 | 718.05 | 718.3 | false |
| NSE:ICICIBANK26OCTFUT | 2026-10-01 | 26 | 1320.0 | 1333.9 | 1320.0 | 1333.0 | 1330.9 | false |
| NSE:INFY26OCTFUT | 2026-10-01 | 26 | 1010.05 | 1025.3 | 1010.05 | 1015.5 | 1014.9 | false |
| NSE:TCS26OCTFUT | 2026-10-01 | 26 | 2051.3 | 2085.0 | 2051.3 | 2072.0 | 2068.0 | false |
| NSE:RELIANCE26OCTFUT | 2026-09-01 | 26 | 1295.0 | 1306.0 | 1289.1 | 1305.7 | 1307.7 | false |

- **First-bar boundary: 09:15–09:30 IST in all 6 measurable sessions; `boundary_mismatch = 0`.**
  Second bar 09:30–09:45 IST; inter-bar gap 900 s.
- **Bar grid:** the probed recent sessions return **26 bars** (last bar 15:30–15:45 IST — one beyond
  the 25-bar 09:15–15:30 session); order-based `=1`/`=2` selection cannot be affected by it;
  recorded as a provider grid observation. The 2026-06-01 retention probe returned **25 bars** —
  the extra bar is not universal.
- **Outcomes: 0 true / 6 false / 0 error.** All six fail outer leg 2
  ((O1−L1)/(C1−O1) = 0.00–0.55 < 2); five of six also fail the inner ANY. Six sessions is a
  bounded check — **NOT efficacy, NOT a product parity claim**.
- Expired-contract pairs (`26SEP`, `25JUN`, `24JUN`): provider `-300 "Invalid symbol provided"` —
  recorded in the parity details; see 10.4.

### 10.3 Rights observations (re-check)

- **`/profile`**: `s=ok` (env-file token). Data field names: `PAN, ddpi_enabled, display_name,
  email_id, fy_id, image, mobile_number, mtf_enabled, name, pin_change_date, pwd_change_date,
  pwd_to_expire, totp`. Values deliberately not emitted. **No permission/template field is exposed
  by `/profile`** → the Market Data permission remains not verifiable via this route (OPEN).
- **`/quotes`** (NSE:RELIANCE26OCTFUT, Sunday 2026-10-04 20:56 IST, non-trading day): `s=ok`;
  observed `lp=1174.5`, `prev_close_price=1175.8`, `ch=-17.3`, `chp=-1.45`, `volume=9,858,500`;
  fields present include `ask, bid, atp, imbalance, mkt_imbalance, indicative_price,
  reference_price, spread, tt`; `tt=1791072000` (renders as 2026-10-04T05:30:00+05:30 — recorded
  verbatim, semantics not assumed). **A closed-market last-close response was observed; NO delay
  SLA is inferred from a non-trading day; the live-vs-delayed class remains OPEN** pending an
  in-session observation.

### 10.4 Public symbol master + dated-universe sample

- **Reachable** (bounded attempt): `https://public.fyers.in/sym_details/NSE_FO.csv` → HTTP 200,
  14,954,548 bytes, **81,280 rows**, 653 futures rows, sha256 `3acac8779547e7c8…` (full hash in the
  JSON), col7 update marker `2026-10-01`. (The 404 in §4 was for a different, undocumented URL —
  `myapi.fyers.in/symbol-master`; the public master exists.)
- **All five OCT contracts present with REAL expiry `2026-10-27`** (epoch renders 15:40 IST) →
  the dated-universe **sample for as_of 2026-10-01 is master-validated** (5/5 members, real
  expiries). `universe.admitted` stays **false** (sample scope only; no historical vintages; owner
  decision pending).
- **Convention mismatch recorded:** the code's `monthly_expiry_dates` computes **last Thursday =
  2026-10-29**; the master's real expiry is **2026-10-27 (last Tuesday)**. The convention is stale
  for current months (it was correct for the 2024/2025 dates); kept as the documented historical
  convention, cross-checked, and NOT silently changed.
- **Expired contracts are absent from the master and rejected by /history (-300):** `26SEP`,
  `25JUN`, `24JUN`. Therefore 2024/2025 membership/candles cannot be validated via this route. The
  orchestrator note "RELIANCE 25JUNFUT/24JUNFUT validated, multi-year reach" is **corrected here**:
  those strings were attempted and rejected (0 candles) — measured candles came only from the five
  OCT symbols on 2026-10-01 (2055 total: 26×5 fifteen-min + 385×5 one-min).
- **Retention probes** (still-listed contract): 2026-08-03 ok (26 bars), 2026-06-01 ok (25 bars) →
  reach bracketed **≥ 2026-06-01** for one contract; the full retention policy remains OPEN. (The
  first plan attempt included 2026-08-01 — a Saturday; `no_data`; identified as non-trading-day
  noise and replaced with weekday probes; recorded, not smoothed.)

### 10.5 Coverage unmeasured questions — now structured

| question | status |
|---|---|
| 15-minute coverage on 2026-10-01 | **measured** (2055 candles; 5 symbols × 26 15-min + 385 1-min) |
| 2026-09-01 and further back (2025, 2024) | **measured-partial** (2026-09-01 measurable; 2025/2024 not retrievable, -300) |
| first bar 09:15–09:30 IST | **measured** (6/6 sessions) |
| provider delay class | **OPEN** (one non-trading-day observation only) |
| historical-intraday retention | **measured-partial** (expired not addressable; reach ≥ 2026-06-01) |

### 10.6 Contradictions recorded (not smoothed)

1. "25JUNFUT/24JUNFUT validated / multi-year reach" vs `-300` on all three expired symbols (10.4).
2. Last-Thursday convention vs master last-Tuesday reality (10.4).
3. Stale inherited token vs fresh .env token (10.1).
4. Parity executed as bounded admission evidence; product parity claims remain WITHHELD (gate unset).
5. 2026-08-01 retention probe = weekend noise; corrected to weekday probes.

### 10.7 What remains before the owner admission flip

1. **Delay/freshness class (OPEN):** one in-session `/quotes` observation during a trading session.
2. (Optional) deeper retention boundary for a still-listed contract; no 2025/2024 reach is possible
   via expired symbols.
3. Re-run the disabled-state DOM probe only if `ui/` changes (none in this lane; existing evidence
   in `views/audit/s39/` stands).
4. **Owner-recorded decision**: flip `SATMAPS_S39_ADMITTED` (not performed here). S-38's
   result-interaction acceptance then unblocks.