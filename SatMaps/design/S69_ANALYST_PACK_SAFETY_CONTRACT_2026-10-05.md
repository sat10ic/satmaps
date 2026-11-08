# S-69 Analyst pack report and safety contract (2026-10-05)

Attribution-ID: attr-satmaps-s69-analyst-pack-20261005-sub01
Node: S-69 "G7 - Analyst pack report and safety contract" (design/build_graph_spec_v1.json)
Spec refs: design/LLM_ANALYST_DESIGN_2026-10-04.md sections 0-4 and 10; consolidated
spec section 6.5; design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md (S-69 +
"Decision boundaries and unresolved choices").
Ratified inputs consumed: design/data/S66_CHOICES_RECORD_2026-10-04.json and DEC-087
(design/AUTONOMOUS_DECISIONS_2026-09-29.md, 2026-10-04) - the five decisions were
adjudicated as owner on 2026-10-04; this node freezes them, it does not re-decide them.
Status: delivered - contract + deterministic module + adversarial tests + sample pack.
Lane: LANE-2 contract/logic (non-build; no model call, no network, no provider admission).

Implementation: tools/s69_analyst_pack.py (stdlib only)
Sample builder: tools/s69_build_sample.py (reads the existing artifact read-only)
Tests: tools/test_s69_analyst_pack.py (132 checks; PASS 132/132, exit 0)
Sample pack: design/data/S69_SAMPLE_PACK_2026-10-05.json (existing data only)
Consoles: views/audit/s69/ (test, sample, demo, red-state)

## 0. Purpose and boundaries

This contract separates the Analyst role from Explain and fixes the interface between
the deterministic tool and any future language analyst, BEFORE any model or provider is
admitted. Explain (S-65 contract, S-67 UI) stays explain-only and untouched; the
Analyst is a second role with its own pack, its own report schema, its own validator and
its own safety contract.

Hard boundaries carried from the design and the addendum:

- A proposal is not an order. The tool never places orders, never arms alerts
  automatically and never executes anything; the pack and the report are data.
- Engine levels are immutable. Entry, stop, target and the entry style are carried
  verbatim from the engine's own fields and may only be restated, never recomputed,
  widened, moved or invented. A proposed quantity is a SEPARATE down-only field
  (multiplier in [0, 1] against the engine's shares), not an engine mutation.
- No model call, no network, no provider admission, no paid call in this node. The
  model-call helper always routes through the S-66 gate, whose recorded default is OFF.
- No account values. Authorized capital/risk/budget/heat/trade limits are an owner
  input; when absent every sizing/risk number refuses by name (no fallback, no default).
- Missing stays missing: a null is a named gap with a reason (and an unlock when the
  field is not built); unknown is never zero and never smoothed.
- This node performs no build and edits nothing under ui/; the only product files it
  reads are the existing artifact and its payload (read-only, hash-recorded).

Non-goals: the Briefing UI (S-70), the forward ledger and calibration (S-71), the live
second opinion (S-72), any provider admission (owner decision), any trade or sizing
execution.

## 1. The five decisions, frozen (C1-C5)

`tools/s69_analyst_pack.py::safety_contract()` returns the frozen record. It consumes -
and must stay consistent with - the ratified S-66 choices record; test A10-A14
cross-checks the disk record.

| id | decision | status | frozen value | named refusal |
|----|----------|--------|--------------|---------------|
| C1 | model / privacy class | recorded_default | OFF | no paid calls; remote public-only until separately authorized; local not automatically admitted |
| C2 | down-only quantity policy | recorded_default | proposed ceiling only (down-only) | size increases, adds and averaging down are refused |
| C3 | sell scope | recorded_default | long-only position review; no short proposals | short/sell proposals refused |
| C4 | calibration endpoint/horizon/bucket/tolerance | UNRESOLVED | none (all four fields null) | calibration unresolved: no numerical confidence shown or claimed; confidence renders as UNCALIBRATED |
| C5 | spend cap | UNSET | none | spend cap unset: unknown cap refuses paid calls |

Until decided: OFF / no paid calls / no shorts / no numerical confidence / no
suppression; existing-policy position review only. Changing any of these requires an
explicit owner decision. The recorded decisions are NOT account values, and C4/C5 must
never be replaced by fabricated defaults (a frozen C4 with values, or an UNRESOLVED C4
with a number, is refused by the S-66 record schema and must never appear here either).

Off behavior (frozen flags): mode=off, paid_calls=false, remote input classes
[public], local_admitted=false, short_proposals=false, numerical_confidence=false,
signal_suppression=false, credentials_serialization=never.

## 2. The Analyst pack (hashed, dated, existing fields only)

Schema tag: `satmaps.analyst-pack-1`. Built by
`build_pack(payload, candles, session, generated_date, artifact, buffer_sha, limits)`.

### 2.1 Blocks

| Block | Content | Source (existing) |
|-------|---------|-------------------|
| boundaries | role=analyst, proposals_only=true, orders=false, tools=none, credentials=none, source_text=untrusted-data, privacy_class=public, model=off, paid_calls=false, shorts=false, numerical_confidence=false, signal_suppression=false, caps 25/5, explain_role_separate=true | S-66 recorded defaults |
| safety_decisions | the five decisions (id/choice/status/frozen/refusal) | S-66 record + DEC-087 |
| source | artifact name, candle buffer sha256, payload session, row count, candidate pool size, cap | the read-only artifact |
| regime | BULL/CHOP/BEAR + substate + since (flipSession/sessionsSinceFlip), medianReturn, adv/dec, netBreadth, breadthAbove20/50/200dma, breadthSlope5d, netNhnlRatio, returnDispersion, volumeRatio, medRvol, medAtrp, surgeCount, volState, flipConsequence; MBI six columns (r10/r20/r50/r200/nhnl/r45) + colours + day colour + score + carried/warning; breadth tail (last 5 sessions x advances, declines, netBreadth, ratio5, ratio10, above20/50/200dma, up25in20, down25in20, xp); xp block | payload `regime`, `mbiDays`, `breadth` |
| themes | top 10 and bottom 5 by the engine's own theme sort metric (port of `getThemeSortMetric` default branch, desc, name tie-break), each with burst/state, rank change (rankDelta5d) and the metric inputs | payload `themes` |
| candidates | at most 25 engine candidates (section 2.2) | payload `rows` |
| lab_status | buildStatus string; engine audit NOT SAFE (quote + source + DEC-079 retention); shadow features (burst, rmv, ext10Adr, qScore - "research only, not validated", source ui/js/lab.js 18f); not-built features (21-DMA state, Ants Bullish, CumSUV, TI65, reliability); exit admission = missing (named) | payload `lab` + design records |
| risk_state | open/closed position counts from the journal; open heat = missing (named); limits = missing (named); position detail = redacted-by-default (positions_tradebook class) | payload `journal` + S-66 class rule |
| missing | the named pack-level gaps (section 2.4) | registry in the module |
| evidence_index | resolvable citation ids: RG (regime), T1..T15 (themes), LB (lab), RS (risk state), C1..C25 (candidates), M1..Mn (missing) | built by the pack |

### 2.2 Engine candidates (at most 25)

Selection is the engine's OWN rule, ported read-only: rows carrying at least one setup
tag with history >= 15 sessions, ordered by the engine's Moves-strip key
`rs63Pctile * min(rvol20, 4.0)` descending (symbol tie-break), capped at 25. Each
candidate carries: id (C#), rank, symbol, sector/industry/sub-industry, close, day
change, setups, identifiers (ipo/ipo_origin/ep_event/ep_catalyst/is_new), listed
sessions, history bars, setup age, the last 10 session returns, the ranking inputs, the
engine plan, the indicator stack and the chart block.

Engine plan (carried verbatim from the engine's built fields; never recomputed here):
status (planned / withheld / no-plan), family, pattern, entry_style, entry (+ basis:
trigger / retest / e2-max), pivot, stop, target, entry_price_e2, style_note,
target_source, overhead_r, rr_shortfall, target_flag, target_reason, plan_note,
gate_inputs (isT2T, series, circuit, circuitBand, hazards, adtvCr, adr20, clRange,
rvol20), withheld + withheld_reason + withheld_tier, and sizing.

Withheld semantics (faithful port of `evaluateStockGates` steps 1-5 with the UI's own
DEFAULT_GATES_CONFIG; config/gates.json is the separate retained-v1 admission record and
is NOT read): T2T/BE series; inferred 2% band or CIRCUIT_2PCT hazard; reported collar
(COLLAR_2PCT / UC_RISK / LC_RISK); turnover floor below 3.0 Cr; ADR floor per tier
(1.2 / 2.5); close-range dump wick below 55%; setup-aware volume conditioning. A null
ADTV is "unclassified", not a refusal. A row with no published pivot/stop is no-plan.
An informational hazard (e.g. CIRCUIT_LADDER) alone is NOT a refusal.

Sizing: engine shares are derived ONLY when an authorized limits record is supplied;
otherwise shares/risk are null with a named missing ("authorized capital/risk limits
required - no fallback account values"). The derivation is a documented port of the
`computeLevels` sizing core plus the M3 liquidity cap (1% of ADTV, standard profile):
shares = min(max(0, min(sharesRisk, sharesExposure)), sharesLiquidity). This is a
separate field; it never mutates an engine value.

### 2.3 Indicator stack per candidate (missing/shadow explicit)

Every slot carries: name, fields, value, as_of (session), status
(present | unknown | missing), reason (required when unknown/missing), unlock (required
when missing), admission (engine | display | shadow | not_built), admission_source, and
missing_parts for multi-field values (null sub-fields are named).

| slot | payload field(s) | admission | note |
|------|------------------|-----------|------|
| rs63 / rs63_pctile | rs63, rs63Pctile | engine | Moves ranking inputs |
| c7 / c21 / c63 / c126 | c7, c21, c63, c126 | display | row contract |
| stage | stage, stagePrior | display | G48 lifecycle (forming/played) |
| weinstein_stage | wStage, wStageTxt, wStageSinceSess, wStageSinceDate | display | G65 stage + duration; warmup absence named |
| adr20 | adr20 | engine | computeLevels ADR unit |
| atr_pct | atrp20, atrp14 | display | |
| extension_bands | ext10Adr, ext10Pct, ext10Note | shadow | 18f: research only, not validated |
| rmv | rmv, rmvZones, rmvS0 | shadow | 18f |
| coil_squeeze | sqzOn, sqzRel, sqzMom | display | G63; coil admission queued (Lab row 36) |
| burst | burst | shadow | 18f |
| rvol20 | rvol20 | engine | gate input |
| delivery | deliveryConf | display | |
| liquidity | adtvCr | engine | turnover floor + M3 cap input |
| setup_age | setupAge | engine | EP young tolerance |
| listed_sessions | listedSessions | engine | IPO tolerance |
| cl_range | clRange | engine | close-range gate input |
| ti65 | - | not_built | Lab row 38 queued; formula defined in Mericourt review |
| reliability | - | not_built | Lab rows 63-69 queued |
| dma21_structure | - | not_built | 18f: source value unavailable |
| buyable_zone | - | not_built | placement row 75 queued |
| volume_dryup | - | not_built | Lab row 34 queued |

Status rules: value null (or all-null multi-field) with the field present in the payload
-> unknown + reason; a field the payload does not carry -> missing + reason + unlock;
a slot whose source is research-only -> admission shadow with its source. `unknown is
never zero`: no slot may substitute 0 for an absent value.

### 2.4 Named pack-level gaps (missing block)

Each entry carries name + reason + unlock:

- mcclellan_oscillator - not a payload field; the UI derives it at render time from the
  breadth advances/declines series (ui/js/breadth_command.js). Unlock: a builder field
  or a contract-approved pack-side derivation.
- nifty_cycle_day - placement row 82 queued.
- authorized_limits - owner-authorized limits record not supplied (no fallback).
- exit_admission - no admitted-exit list in the payload; P1-P8 remain Lab research.
- positions_detail - non-public class; redacted by default (S-66 class rule).
- ti65, reliability, dma21_structure, buyable_zone, volume_dryup - the not-built slots.

### 2.5 Source candles

Each candidate's chart block carries the last up-to-120 daily bars (existing OHLCV) as
[open, high, low, close, volume, session] with the declared bar_columns, plus the source
reference: candle_index [startBar, count] into the artifact's own candle buffer, the
buffer sha256, the window size and the covered session range. The sample session window
is 2026-04-07..2026-10-01, which matches the builder's own rmvS0 window start.

### 2.6 Caps and hash rules

Caps: candidates <= 25; chart bars <= 120; proposals <= 5; thesis bullets <= 3 per
proposal; citations <= 8 per claim.

Hash: canonical JSON is the S-66 gate's own canonical form (sorted keys, compact
separators, ensure_ascii). `pack_hash` = sha256 over the canonical JSON of the pack core
(every field except pack_hash itself). The generated_date stamp is part of the identity:
the same inputs with a different date hash differently; the same inputs with the same
date rebuild byte-identical. A stored hash that does not recompute is refused
"hash-drift". A report whose context hash does not match the pack is "out_of_date" and
its text is never reused.

## 3. The Analyst report (bounded, structured)

Schema tag: `s69-analyst-report-1`. Allowed keys: schema, pack_hash, generated_date,
posture, market_read, proposals, positions, risk_budget, watch_triggers, confidence.

- posture: Press | Normal | Selective | Defensive | Cash. Cash with no proposals is a
  valid day's answer; Cash WITH a BUY proposal is a posture conflict (refused).
- market_read: text + cites (regime/breadth evidence ids).
- proposals (<= 5): symbol, candidate_id, action (BUY | WATCH | SKIP), entry_style,
  entry/stop/target, size_multiplier, shares, risk_inr, thesis (<= 3 bullets, each with
  cites), invalidation, conflict, confidence.
- positions: existing-policy review only - verdict HOLD | TRAIL | TRIM | EXIT + the
  rule that fired; a stop/size/add field is refused (no widening, no adds).
- risk_budget: max new trades, total new risk, heat after proposals - only with an
  authorized limits record; otherwise withheld with the named reason.
- watch_triggers: level + direction (above | below) + cites; the level must equal an
  engine level (pivot, stop or target).
- confidence: the token UNCALIBRATED or absent. Any number is refused (C4).

## 4. Validation rules (deterministic, in order)

Report-level refusals (nothing validated): pack hash mismatch -> "hash-drift";
report context hash mismatch -> "out_of_date"; schema tag/keys -> "schema"; > 5
proposals -> "size-limit"; numeric confidence -> "calibration-unresolved"; forbidden
execution/suppression vocabulary -> "execution-not-authorized"; Cash + BUY ->
"posture-conflict"; invalid limits record -> "schema".

Per-proposal withholding (reasons only; withheld numbers are never echoed):
unknown-candidate; candidate-symbol-mismatch; bad-action; shorts-not-authorized
(SELL/SHORT, C3); withheld-plan-cannot-buy; no-engine-plan; entry-style-mismatch;
missing-level:* / modified-level:* (entry, stop, target must equal the engine's own
values exactly); oversize (multiplier outside [0, 1] or shares > engine shares);
size-mismatch (shares != floor(engine shares * multiplier)); risk-mismatch (risk !=
shares * (entry - stop)); per-trade-risk-exceeded; missing-risk (any size/risk number
without an authorized limits record); missing-engine-size:*; calibration-unresolved
(proposal confidence number); unknown-citation:*; thesis-limit / thesis-schema:*;
withheld-reason-missing (a withheld plan proposed as WATCH must carry the engine's
reason in invalidation or conflict); schema:unknown-key:*.

Risk budget (with limits): ok, or withheld with budget-exceeded (total new risk over
the day's budget), heat-exceeded (open heat + new risk over the cap), max-trades-exceeded,
missing-risk (without limits). Correlation: more than two BUYs in one theme produce a
named "correlation-warning" (a warning, not a refusal, in v1). Positions and watch
triggers are reported as ok/withheld with the same style of named reasons.

Statuses: "valid" (>= 1 proposal validated, or no proposals at all); "withheld"
(proposals present but none validated); "refused" (report-level).

### 4.1 Authorized limits record (s69-authorized-limits-1)

Required fields: schema, label (must state AUTHORIZED), capital (> 0), risk_pct
(0.1-10), max_exposure_pct (5-100), max_new_trades (integer >= 1), daily_new_risk_pct
(> 0), heat_cap_pct (> 0), open_heat_inr (>= 0), source, date. Missing or unknown keys,
booleans masquerading as numbers and out-of-range values are refused. There is no
fallback account value anywhere: absent limits mean absent numbers, named.

## 5. Privacy redaction (S-66 reuse, never forked)

`serialize_pack_for_model(record, pack)` routes the pack through the S-66 gate's own
`serialize_for_model`: the pack block is public class; the risk-state aggregate is
capital_risk_aggregates; position detail is positions_tradebook. Rules inherited:
non-public classes are redacted unless separately authorized; credentials are never
serialized; secret-like content in a serializable field refuses the whole payload with
keys/patterns only (values are never echoed); OFF serializes nothing. The model-call
helper `model_call_refusal()` returns the S-66 gate's own decision - with the recorded
default record that is a refusal with reason "off".

## 6. Acceptance mapping

| Node acceptance | Where |
|-----------------|-------|
| Separate Analyst from Explain | boundaries.explain_role_separate; separate module/contract; Explain untouched |
| Hashed, dated pack of existing regime/themes/indicator fields | section 2; build_pack; tests B1-B10 |
| <= 25 engine candidates + source candles | 2.2/2.5; tests C3/C4/C12; sample 25/25 |
| Missing/shadow fields explicit | 2.3/2.4; tests C5-C9, C13-C16, D11/D12 |
| Freeze five decisions per ratified S-66 record | section 1; tests A1-A14 |
| OFF / no paid calls / no shorts / no numerical confidence | 1; tests F4, E24-E27, A7 |
| Report <= 5 proposals, cites/conflicts, Cash valid | section 3; tests E17/E18/E28/E38 |
| Engine levels immutable; proposed quantity separate down-only | 2.2/4; tests E5-E10, J1 |
| Authorized limits required; no fallback account values | 4.1; tests E11, I1-I7 |
| No widened stops/adds/orders or automatic arming | 4 (position mutation, forbidden scan); tests E30-E32 |
| Withheld plan cannot BUY | 4; tests E21-E23, J5 |
| Stub module first | this module is the stub: deterministic, no model, no network |

Done condition: independent numeric recomputation (tests E1/E2, H1-H11, D1/D16);
adversarial modified-level/oversize/missing-risk/heat/correlation/invalid-citation/hash
tests (E5-E20); the explicit decision receipt carries unresolved choices, not fabricated
defaults (section 1 + receipt); rank/plan payload unchanged (no build; artifact read
read-only and hash-pinned; engine fields carried verbatim).

## 7. Limitations

- The gate port, the sizing port and the theme metric port are read-only re-expressions
  of the UI engine for pack-time use; they are not the product's runtime engine, and a
  later product-side change must be reflected here consciously.
- Free text in the report (market read, thesis text, conflict lines) is not a numeric
  surface; structured fields are validated, free-text number scanning is not in v1.
- Correlation is a warning in v1, not a hard refusal.
- The secret scan and class redaction are bounded proxies, not full DLP.
- Calibration earning (n >= 250 per bucket, tolerance, forward ledger) is S-71's; this
  node only freezes the refusal and the UNCALIBRATED token.
- The sample pack is a build of the 2026-10-01 session artifact; it is a contract
  sample, not product acceptance and not a signal to trade.
