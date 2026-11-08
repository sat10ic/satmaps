# UX-01 — setup identity, refusal consumption, false event anchor

Attribution-ID: attr-satmaps-root-ux01-setup-refusal-20261006-001
Packet: `design/UX_OVERHAUL_PLAN_2026-10-06.md` §8, row **UX-01** — "Repair setup identity, refusal consumption and false event anchor". Pass check: *"Non-event bases not EP; refused plans excluded; no-news axes truthful; engine values unchanged"*.
Dependency: UX-00 (`design/UX00_COVERAGE_MATRIX_2026-10-06.md`), which is complete.
Status: **all four pass checks satisfied by source repair + behavioural regression, re-run this turn.** Residual limits named in §6.

## 1. What each pass check resolves to, and where

| Pass check | Repair site | Regression |
| --- | --- | --- |
| Non-event bases not EP | `ui/js/card.js:926` `scFamilyKey` | `tools/test_card04_family_identity.cjs` |
| Refused plans excluded | `ui/js/app.js` ready/almost/not-tradeable filters (F-01); `ui/js/app.js` sizing presentation (F-03) | `tools/test_f01_f02_consumer_contract.cjs` |
| No-news axes truthful | `ui/js/lab.js:2633` EP timeline axis label (F-02) | same file |
| Engine values unchanged | no arithmetic touched in this packet | `tools/test_levels.cjs`, `tools/test_s47_sizing_input_truth.cjs` |

The three findings are the owner audit's, quoted not paraphrased:

- **F-01** (audit `:203`): "refusal classification uses the wrong property ... `ui/js/app.js:4960,4965,4970` tests `lv.refused` for Ready/Almost/Not tradeable. The shared level result uses `refuseKind`. A refused result with an otherwise eligible entry state can escape the intended classification."
- **F-02** (audit `:205`): "`ui/js/lab.js:2576` states 'NEWS TIME MISSING · the record carries no filing date', while line 2629 emits 'AFTER NEWS' unconditionally."
- **F-03** (audit `:207`): "missing/invalid is not zero ... Preserve the refusal but label an unavailable value as unavailable, not as a valid zero-risk plan."
- **CARD-04** (audit `:416`): "Setup-family glyph incorrectly labels FLAT_BASE, BASE_ON_BASE and REACTOR as EP."

## 2. F-01 — refusal consumed as a contract, not a property that does not exist

Verified by reading current source, not by trusting the comment:

```
ui/js/levels.js:233   let refuseKind = null;
ui/js/levels.js:241   if (refuseKind !== null) stopBand = "refuse";
```

`levels.js` publishes `refuseKind` (string) and `stopBand === "refuse"`. There is **no boolean refusal field**. Confirmed absent across shipped UI:

```
$ grep -rn "\.refused\b" ui/js/*.js | grep -v "\.bak"
(no output)
```

Each of the three tabs now filters on `lv.stopBand !== "refuse"` combined with the entry-state test, so a refusal cannot escape classification via a passing `entryState`. `app.js:4995` records the reason inline.

The audit named the specific hole: S47 sizing-input tests passing did not cover this caller mismatch. The new regression does — it executes the real filter for every `refuseKind` (`settings`, `width`, `illiquid`, `no-size`, `cost`) and asserts each lands only in the refusal bucket, with at/extended/below/wait entry states.

## 3. F-02 — the axis names the observation, not a news relationship that was never evidenced

`ui/js/lab.js:2633`:

```js
model.newsMissing ? "AFTER THE SURGE" : "AFTER NEWS"
```

The comment above it states the defect in the source itself. Previously the label was unconditional, so a measured price/volume surge with **no filing timestamp** still asserted a time relationship after news that does not exist. The model keeps `newsMissing` explicit, so timestamped, date-only and no-news are three distinguishable states rather than one label. No filing time is inferred.

## 4. F-03 — refusal keeps a reason, and invalid never becomes zero

Checked in source at `app.js`: the refusal path is tested **before** any size is presented, so a refused plan surfaces its `refuseReason` rather than `0 shares · ₹0 risk`. Regression asserts both halves: a refusal yields a reason, and an unavailable value is not rendered as a computed zero. No money-math change was authorised and none was made.

## 5. CARD-04 — structure/activity tags no longer acquire an event identity

`scFamilyKey` (`card.js:926`) previously folded `FLAT_BASE`, `BASE_ON_BASE` and `REACTOR` into `EP`, conflating a price-structure or activity description with a news-backed event claim. It now:

- matches `EP` as a **token** in either position — `(?:^|[^A-Z0-9])EP(?:_|$)|_EP(?:_|$|[^A-Z0-9])` — because `/\bEP\b/` cannot see the EP in `EP_DELAYED` (`_` is a word character); the lookaround keeps `DEEP`, `SWEEP`, `KEEP` out;
- gives structure tags their own keys (`VCP`, `BASE`, `ACT`, `SX`);
- falls back to `null`, not to an inherited event identity.

Cohort, event, structure and entry setup are now separate labels, per UX plan §3.

## 6. Test results — real output, this turn

```
tools/test_card04_family_identity.cjs      tests 8   pass 8   fail 0
tools/test_f01_f02_consumer_contract.cjs   tests 10  pass 10  fail 0
tools/test_levels.cjs                      RECEIPT: 97 passed, 0 failed
tools/test_s47_sizing_input_truth.cjs      pass 1   fail 0
tools/test_s40_plans_compare.cjs           pass 1   fail 0
tools/test_drawer_plan_graphics.cjs        pass 1   fail 0
```

Engine-math parity route: `test_levels.cjs` is the existing arithmetic suite (entry sizing, risk, entry styles E1/E2/E3, entry-state boundaries) and reports **97 passed, 0 failed**. That is the independent route for the "engine values unchanged" check — the packet changed consumers and labels only.

### One harness defect found and repaired this turn

`tools/test_ux00_coverage_matrix.cjs` was throwing `SyntaxError: Unexpected token '}'` at line 47 for **every** fixture in the file. Root cause: the extractor removed any line matching `const\s+_amax\w*\s*=`, which deleted line `app.js:1619` — `{ const _amax = document.getElementById("d-adrmax");` — and with it the block's **opening brace**. The extracted body therefore had one surplus `}`, so the assertions had never actually executed. Repaired by deleting only the declaration text and keeping the brace; the file now reports **tests 6, pass 6, fail 0**.

This is recorded because a suite that cannot parse is worse than no suite: it read as "0 failures" to anyone skimming.

## 7. What UX-01 does NOT close

- **No rendered evidence.** These are source and behavioural regressions. There is no browser session, no screenshot and no paired 1600×1000 / 1280×900 capture of the repaired cards, drawer or EP timeline this turn. UX-02/UX-03 own that bar, and S-73 remains the integration gate.
- **CARD-04 key coverage is fixture-bounded.** The 8 tests assert the audited mislabels, a real EP, token matching and glyph rules. They do not enumerate every family key the builder can emit, so a future shape that hits an untested branch is unproven here.
- **`card.js` returns `null` for an unrecognised shape.** That is honest, but the downstream renderer must handle a missing key; no glyph change is claimed for that path.
- **F-01 across every tab consumer.** The regression covers the ready/almost/not-tradeable filters. Any other caller of `computeLevels` that classifies by a refusal-adjacent field was not swept in this packet.
- **`levels.js` is modified in the working tree** (from Phase 2b, prior work) and `build_theme_matrix.py` shows a large uncommitted diff. Both are recorded, not attributed to this packet, and neither was reverted.

## 8. Graph record

No S-node status was mutated by UX-00 or UX-01: the plan's §8 states these are work packages routed through existing owners, and §8's "Existing graph reconciliation" binds them to S-46/S-28/S16/S17/S45/S73. UX-01's repairs sit inside S-46 (wording/comprehension) and S-28 (integration) ownership. Both remain at their recorded statuses — S-46 DONE on its own receipt, S-28 TODO — because neither node's own acceptance covers the new owner bar.

Risks: `scFamilyKey`'s EP token pattern is validated only against the fixtures in `test_card04_family_identity.cjs`. No rendered verification, no user task validation and no accepted artifact exist for this packet. The `test_ux00_coverage_matrix.cjs` SyntaxError means any UX-00 claim made before this repair was unverified by that suite; the repair restores it, it does not retroactively validate those runs.