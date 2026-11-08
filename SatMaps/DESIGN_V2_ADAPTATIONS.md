# Design — Unidesk v2 → SatMaps Adaptations (owned memory, risk, transitions)

Status: PROPOSED spec. Waves U1–U6 below are build-ready; nothing implemented yet.
Provenance: comparison survey 2026-09-17 of `unidesk/` + `unidesk_terminal/` (v2 =
`design_v2/00_MASTER_BUILD_SPEC_V2.md` rebuild + the manual-V2 EOD-first rework)
against SatMaps post-W15 state. Each adaptation cites the Unidesk source concept it
ports — the *idea*, never the runtime code (SatMaps consumes data, owns nothing of
Unidesk's server layer).

Attribution-ID: attr-satmaps-v2-adaptations-spec-20260917-001

---

## 0. Why

The comparison verdict (2026-09-17): SatMaps is the *lens* — honest, self-contained,
fast — but it has **no memory of you**: no outcome scorecard of its own calls, no
risk aggregation, no transition awareness. Unidesk v2 has all three as server-backed
subsystems. All three are computable into a static file at build time. This spec
ports them as build-time features without breaking the offline charter
(2026-09-16 amendment): zero runtime servers/APIs in the generated HTML.

## 1. Principles (binding)

1. **Embed, never call.** Every adaptation computes at build time into the payload
   or renders client-side from `localStorage`.
2. **One builder.** All computation lives in `build_theme_matrix.py` (or helpers it
   imports from `ui/js/` for client-side math). No second script for payload work.
3. **Owned claims need owned evidence.** Any "our picks did X" statement cites the
   snapshot store's own outcome join with `n=` — same discipline as
   `CALIBRATION.md` §3. An n below the disclosure floor shows "insufficient
   history", never a rate.
4. **AI output is shadow-labelled, never gating.** Any LLM-derived strip carries
   the model name/date and changes no ranking (mirrors Unidesk's SHADOW-generation
   policy and the owner's stand-in rule).
5. **Owner-visible defaults are sign-off items.** New panels default ON only where
   they answer an existing question; anything that changes the pro cockpit's
   information density ships as an owner decision (§5).

## 2. The adaptations

### U1 — Outcome scorecard: "how have our picks actually done" (highest value)

- **Unidesk concept:** outcome/R-multiple loop — `run_history_outcomes_export.py`,
  `run_round_trips.py`, `History.tsx` PriorCallsScorecard; invariant scale: 45,784
  outcome calls, 35.7% win rate.
- **SatMaps design:** the builder already persists every setup with base levels in
  `history/snapshots/`. At each build, join *past sessions'* shortlist/EP rows to
  subsequent sessions' prices and grade each published candidate under the D10-
  verified honest definition (entry at trigger `base_hi`; stopped if any of the
  next 5 sessions breaches `base_lo`; win if close +3d > trigger; else flat).
  Aggregate three strips: last 20 calls, per setup-family, per regime — each with
  `n` and the same disclosure floor as `compute_empirical_base_rates()`. Render in
  S4 Watch ("Tonight's shortlist is 61% winners over its last 18 signals (n=18)")
  and in the pro drawer under the plan ("this tool's DELAYED-EP calls: +0.4% median
  3d, 9/16 stopped, n=25").
- **Done-test:** DOM shows the strip on S4 + drawer; re-derive one family's numbers
  by a second route (pandas, not duckdb) and match; `n` floor honoured; zero
  fabricated rows when a future session is missing (unresolvable calls are counted
  and disclosed, never dropped silently).

### U2 — Risk-desk mini: heat, exposure, slots

- **Unidesk concept:** `server/risk_api.py` (governor/heat/stops/sizing) +
  `RiskDeskPanel`/`StopArchitect`.
- **SatMaps design:** pure client-side math in S4 Watch: sum risk across the
  checked watchlist ("if you take all 8: ₹11.2k at risk = 7.5% of ₹1.5L; top-8 cap
  has 0 slots left"), per-name already exists via `computeLevels()` (D7). Heat uses
  `STATE.capital/riskPct` (the single C1 pair). Exceeding the §7.2 top-8 cap or a
  configurable heat ceiling (default 6% = 3 names at 2%) turns the line amber —
  descriptive guardrail, not a gate.
- **Done-test:** check 3 names in S4 → heat line matches a hand-computed sum;
  cap/ceiling states render; math invariant to sort order; localStorage round trip
  keeps checks across reload.

### U3 — Regime transition consequence

- **Unidesk concept:** `RegimeTransitionBanner`/`RegimeWhyLine` widgets on
  `regime_state.py` hysteresis transitions.
- **SatMaps design:** the regime strip already shows `flipSession` +
  `sessionsSinceFlip` (true values since the history store). Add one builder-
  generated sentence when `sessionsSinceFlip <= 5`: "Regime flipped to BEAR
  3 sessions ago (2026-09-14). In the 127-session store, the 5 sessions after a
  BULL→BEAR flip had median breadth slope −9pp — treat new breakouts as
  lower-quality until breadth stabilises." Rates come from the store's own flip
  events (computed at build), with `n` disclosed; `n < 5` → "no comparable flips
  in store — untested".
- **Done-test:** DOM shows the banner on the current BEAR flip (n computed); the
  sentence's numbers match a hand-run query on `history/` + `regime.parquet`;
  hides after the window; no sentence at all when n is below floor.

### U4 — Vision-read shadow strip (owner-gated activation)

- **Unidesk concept:** `run_vision_reads_nightly.py` + `chart_render_tv.py`
  (TradingView-Lightweight-Charts PNG → VLM) publishing SHADOW generations.
- **SatMaps design:** IF a vision-reads JSON is present in the consumed data area
  at build time, Stock Story (S3) gains a collapsible "AI chart read (shadow —
  never gates)" block: model name, read date, 2–3 sentence summary, verbatim
  caveats. Absent file → block absent. The strip never touches ranking, the
  shortlist, or the quality gates. **Activation requires the owner to switch the
  nightly vision chain on for SatMaps-consumed symbols; default is off.**
- **Done-test:** with a fixture JSON, S3 renders the block with model/date labels
  and it is absent without one; grep proves the payload's `vision` field is not
  referenced by any ranking/sort/filter code.

### U5 — Watchlist transitions

- **Unidesk concept:** `watchTransitions.ts` (added/removed/upgraded/deteriorated).
- **SatMaps design:** the builder diffs `history/` shortlist/EP membership between
  the last two sessions and stamps payload rows `trans: NEW|GONE|UP|DOWN`
  (state-token based). S4 rows and radar cards show a small transition chip;
  the Watch header gains "3 added, 1 deteriorated since yesterday".
- **Done-test:** seed two sessions in a fixture store with known membership
  changes → diff produces the exact chips; live build matches a hand-diff; GONE
  names appear once in a "left the shortlist" footnote, then expire.

### U6 — Payload schema check (V2's contracts discipline, miniature)

- **Unidesk concept:** `src/v2/contracts/schemas.json` + fixture-first gates.
- **SatMaps design:** one builder-side `assert_payload_schema()` after payload
  assembly: required keys, types, and the invariants that bit us (base fields
  null-vs-zero, `setups` list-of-strings, `etf` rows carry no setups — the F4
  rule as a contract, window fields present). Violation fails the build loudly
  (exit ≠ 0) instead of shipping a subtly broken file.
- **Done-test:** deliberately corrupt one field in a dry-run → build fails with
  the offending key named; normal build passes; schema file lives at
  `ui/payload_schema.json` (versioned with the template).

## 3. Waves

| Wave | Contents | Done-test summary |
|---|---|---|
| **U6** | Payload schema check | Corrupt-field dry-run fails loudly; clean build passes |
| **U1** | Outcome scorecard (builder join + S4/drawer strips) | Second-route math match; n-floor honoured |
| **U2** | Risk heat/exposure/slots in S4 | Hand-computed sums match; cap/ceiling states |
| **U3** | Regime flip consequence sentence | Store-derived numbers match; n-floor hides it |
| **U5** | Shortlist transitions | Fixture two-session diff exact; live matches |
| **U4** | Vision shadow strip (owner-gated) | Fixture renders; absent stays absent; no ranking reference |

Order rationale: U6 first (guards everything), U1 is the keystone (owned evidence),
U2/U3/U5 are small, U4 last (external dependency + owner decision).

## 4. Explicitly NOT adapted (and the reverse traffic)

- **REF control plane / receipts** — fail-closed governance is overweight for a
  one-builder project; the per-wave ledger + checkbox protocol already catches
  real defects (it caught the stray-line bug this session).
- **WebSocket stream engine** (`/ws/v2/stream`) — runtime server; charter.
- **Multi-generation analysis stack** — no runtime to host it.
- **Reverse traffic (for the V2 build, not this spec):** when UI-016+ builds the
  market/plan workspaces, adopt SatMaps' funnel IA, disclosure language, beginner
  mode, and window-labelling pattern — otherwise v2 recompiles V1's density
  problem with nicer fonts.

## 5. Constraints, risks, open decisions

- **Constraints:** offline charter (§1.1); one builder (§1.2); inputs owned
  elsewhere — outcome grades derive from `history/` + `data/bhavcopy/`, vision
  JSON is a *consumed* artifact.
- **Risks:** U1's grading population must exactly match what the shortlist
  *published* (grade the payload's shortlists of past sessions, not a retro-
  active detector re-run — survivorship-by-repair otherwise; the snapshot store
  is the as-published record). U3 flip-consequence n will be tiny (few flips in
  127 sessions) — the floor must actually hide it most of the time. U4's LLM
  text is unverified opinion — layout must make "shadow" unmissable.
- **Open decisions for the owner:**
  1. Heat ceiling default: 6% (3 names × 2%)? — §1.4's only new number.
  2. U4 activation: switch the nightly vision chain for shortlist symbols on?
  3. Do outcome strips appear in beginner mode (S4) or pro only? Recommendation:
     both — S4's strip is the beginner's single most important honesty feature.

attr-satmaps-u6-schema-20260917-001 — implemented 2026-09-17/18 (see ledger).
attr-satmaps-u1-outcomes-20260917-001 — implemented 2026-09-17/18 (see ledger).
attr-satmaps-u2u3u5-20260917-001 — implemented 2026-09-17/18 (see ledger).
attr-satmaps-u4-vision-20260918-001 — U4 implemented 2026-09-18. ALL WAVES U1-U6 COMPLETE (U4 consumes the existing SHADOW generation; live freshness needs the owner's nightly-chain activation decision).

attr-satmaps-regression-ws-20260918-001 — closeout: legacy regression tools patched for beginner-default; live-WebSocket auto-connect guarded to http(s) (offline charter).
