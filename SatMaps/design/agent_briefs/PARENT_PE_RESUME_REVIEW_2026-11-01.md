# Parent review ledger — PE build resumption

Attribution-ID: attr-satmaps-parent-pe-resume-20261101-001

Owner assigns the parent orchestration, independent review, screenshot inspection, and UX/UI/data-visualization direction. Luna executes bulk work; Terra handles mid-level engine work. This ledger records only checks actually performed. No node is accepted from executor self-report alone.

Parent model: `gpt-6.1-sol`, verified from this Codex session's `turn_context.model` field; host: Codex desktop. Executor models verified from explicit dispatch configuration: `gpt-6-luna`, `gpt-6.1-terra`.

## PE_REVIEW_FIXES accepted

Attribution-ID: attr-satmaps-parent-pe-engine-accept-20261101-001

Parent independently reran the five teacher/survival test files: **125 passed**. Parent independently reran decisions, snipes, IPO call-site and nightly-order tests: **164 passed**, with two existing missing/unverified holiday-calendar warnings. Total **289 passed** across the same nine-file scope as the executor. Reviewed source for as-of clipping, grade-only late-base context, manual-book refusal, unknown-date theme risk and normalized pending rows.

Second-route calculation: ₹150,000 × 2% / ((₹100 − ₹89.75) × 1.15), floored, gives **254 shares**; production `size_entry` agrees for `SUPPORTED` evidence. With RC=0 the production function returns **0 shares**, binding reason RC. Independent theme arithmetic: ₹30,000 × 10% − ₹1,500 known-date risk − ₹500 unknown-date risk = **₹1,000 headroom**; production function agrees.

Recounted actual teacher rows from rebuilt JSON: MANAS **2**, SAKATA_DALTON **113**, CHHIRAG **14**, UMANG **16**, total **145**, matching declared counts. This compares with handoff counts 2/108/12/16. Rebuilt `decisions.json` reports `run_status: OK`, session `2026-10-30`, **560 actual rows**, including **145 teacher rows**. Full nightly, broker state, current manual-book completeness and live execution were not verified. Historical sizing deliberately refuses without the required point-in-time book.

## Baseline and integration

- Paused nightly log ends with `BUILD_DEGRADED` for 2026-10-30: lanes and track record failed. Not a healthy integration gate.
- Parent ran the polykit suite: 96 passed in 25.92 seconds. This does not establish the simulator's historical validity.
- Existing working tree contains prior uncommitted work; no reset, stash, checkout, commit or push performed.

## Testkit findings — execution gate remains closed

1. **Required: S5 exit/open chronology.** `tools/testlab/polykit/survival.py:simulate` applies exit-day P&L and updates loss halving before that same session's open entries. Exit records do not distinguish open fills from later stop/close fills. Parent synthetic check: three positions entered on sessions 0/1/2, all losing exits on session 3, then another position entered on session 3. Observed mean size multiplier 0.875; an open entry cannot know those later exits, so all four entry multipliers must be 1.0. Reproduced through the production function.
2. **Required: consistent ruin arithmetic.** `ruin_proxy` adds a fixed starting-capital risk percentage while `simulate` sizes from current equity. Thirty identical -1R trades return a ruin share of 1.0 under fixed-start arithmetic (terminal 0.4); compounding 0.98 thirty times gives 0.5454843193824369, above the 0.5 ruin threshold. This is a model inconsistency, not an empirical performance finding.
3. **Scope limitation: S5 survival ON currently means loss-streak halving only.** The full survival layer also includes risk capital, ADV, theme caps and other inputs. The final report must not claim full-layer validation without those inputs and tests. Missing historical book inputs must remain unavailable.

## Screenshot review — baseline only, acceptance pending

Parent personally inspected `design/data/rb_vision/pe_r3/market_light.png` and `pe_r2/tonight_light.png`, `pe_r2/lab_light.png` at their supplied 1600×1000 viewport.

- MARKET: switchboard left-aligned at about half the content width; unused right half; charts displaced below fold. Required four equal content-width columns with consistent hero gutters.
- MARKET: duplicated state/phase hierarchy; retain one headline and preserve full vector in LAB/explanation.
- MARKET: experimental/attention-only status appears after the board; move a clear status line before it. Explain shared bar scale. Use plain setup names, put implementation labels on hover.
- MARKET: router tests too small and unaligned; improve readable wrapping and alignment.
- TONIGHT: missing-breadth warning conflicts with `sizes normal`. Replace unsupported reassurance with an unavailable state; no sizing-policy change.
- TONIGHT: old four-phase fallback conflicts with current state headline; do not present fallback history as current router evidence.
- LAB: legacy FAILED badges include unledgered rows. Observed only; review separately before changing existing lane semantics.

Fresh parent capture attempt via `tools/rb_vision.cjs` failed with `page.evaluate: Execution context was destroyed, most likely because of a navigation`. Recapture after executor edits settle. Chrome DevTools connection unavailable; repository's existing isolated Playwright screenshot helper is the fallback.

## Open acceptance checks

- Engine: independently rerun seven-finding regressions; verify as-of refusal and actual theme-book aggregation; rebuild teacher/decision fire counts.
- UI: fresh screenshots, hover/filter/card chain, no engine blue, navigation preserved; independent frontend checks after final edits.
- EP: backend and rendered ladder, independent raw-bar recomputation for three events, low-N treatment.
- No sprint run or forward-paper promotion accepted yet. VLM remains gated on owner login/billing.

## Final review checkpoint

Both requested executor models reported usage-limit errors. No fallback executor or paid product-model call was used. See `design/handoffs/PE_BUILD_RESUME_CHECKPOINT_2026-11-01.md` for the exact restart queue.

- Parent final combined Python check: **110 passed** (six EP and 104 polykit tests). Parent reran the original synthetic counterexamples against repaired production code: entry multiplier now **1.0**, ruin indicator **0**, matching independent compound terminal equity **0.5454843193824369**. Full S4/S5 acceptance remains blocked on the documented missing inputs/scope.
- Parent frontend check: typecheck passed; **31 files / 417 tests passed**; production build passed with existing configuration and bundle-size warnings. `git diff --check` passed for the inspected source scope; Git emitted line-ending warnings on pre-existing changed files.
- Parent corrected the EP target to signal-day ADR in rupees, grounded in the canonical `adr.py` prior-20-bar definition. Independently recomputed ADR, D1/D5 returns, MFE and target/stop ordering for three raw-bar examples; details in `PARENT_EP_THREE_EVENT_CHECK_2026-11-01.json`. Full study export and event-eligibility validation remain open.
- Rejected `pe_parent_refined` as acceptance evidence because MARKET was captured before its engine data loaded. The helper now waits for the engine panel. Parent personally inspected `pe_parent_ready` MARKET/TONIGHT and `pe_parent_card_chain/filtered_card.png` at 1600×1000.
- Observed click chain: MARKET shakeout cell → `#command?eng=SAKATA_SHAKEOUT_RECLAIM` → visible 33-stock filter pill → SKYGOLD card with WHY IT FIRED and two Sakata explanations. Twelve navigation entries remained; engine-blue scan and page-error lists were empty. Clearing/filter coverage/evidence hover/holdings checks are still not complete.
- Remaining visual defects: stray strip note still wraps over three lines; remaining TAG/arch wording; MARKET hover captured **zero** dimmed marks (brushing unaccepted). On the stock card, primary price chart/annotations are too faint to read comfortably, and the legacy `RECOVERY` text sits beside a CHOPPY/failed-rally context without a clear model label. Required direction: readable ink for the main trace and essential annotations, secondary context subdued; explicitly label distinct legacy model history. No screen or chart removal is authorized.

Attribution-ID: attr-satmaps-parent-ep-target-review-20261101-001

Attribution-ID: attr-satmaps-terra-pe-testkit-resume-20261101-001

The latter points to Terra's separate executor report; this ledger records the parent's independent final test check, not authorship of Terra's patches.
