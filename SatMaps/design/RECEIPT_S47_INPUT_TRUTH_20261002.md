# S47 source/test checkpoint — sizing input truth

Attribution-ID: attr-satmaps-luna-s47-input-truth-20261002-001

Status: stable executor source/test packet; awaiting root review. This does not mark S47 DONE, grant product-build clearance, or claim cold desktop acceptance.

## Change

- The actual Radar settings handlers and Display & Risk save handler now preserve valid inputs and retain invalid input truth. Blank, zero, negative, nonfinite, and out-of-domain values produce a visible “Position sizing withheld” status and persist as entered instead of becoming plausible account/risk defaults.
- Startup distinguishes absent storage from invalid stored input. The existing first-run values remain the explicit initial configuration; malformed or out-of-domain saved values load as unavailable and withhold size.
- `computeLevels` no longer supplies risk-percent or exposure defaults when callers omit settings. It returns a named settings refusal and zero shares for missing or invalid capital, risk, or exposure. Existing valid-input arithmetic is unchanged.
- Position-size readouts carry actual capital, risk percent, exposure cap, entry basis/price, and plan stop. Drawer, workspace, setup card and copied plan text use the shared label.
- No account defaults, entry/stop levels, ranking, provider behavior, release state, or canonical artifact were changed.

## Before and after evidence

Before: root audit A11 (`design/ROOT_MIXED_LLM_ACCEPTANCE_AUDIT_2026-10-02.md`) executed the real handlers and reproduced capital `0 → 150000`, risk `0 → 2`, and exposure `0 → 25`. It also identified startup `getStoredNum` coercion and the shared `computeLevels` fallbacks. The initial S47 regression harness failed on these cases before the repair.

After: `tools/test_s47_sizing_input_truth.cjs` executes the current source helpers, settings event handlers, Display & Risk handler, and shared `computeLevels`. Result: **10 passed, 0 failed**. It covers fresh explicit initial configuration, invalid persisted input, valid persisted input, actual-handler zero/blank/negative/nonfinite/out-of-range cases, named UI refusal, zero shares for invalid shared settings, valid-input arithmetic, and settings/basis labels.

`tools/test_levels.cjs`: **96 passed, 0 failed** after updating its return-shape contract for the two validated setting fields. `node --check ui/js/app.js`, `ui/js/levels.js`, and `ui/js/card.js`: all exit 0.

Valid-input worked example, independently recomputed: capital ₹150,000 at 2% gives a ₹3,000 risk budget (`150000 × 2 / 100`; alternate route `150000 / 50`). At entry ₹100 and stop ₹95, risk permits 600 shares; the 25% exposure cap is ₹37,500 and permits 375 shares, so the existing limiting result remains 375 shares and ₹1,875 risk (`375 × ₹5`). The regression harness checks the same returned values.

## Limits and next gate

The UI evidence is source-harness evidence for the real event handlers and visible status node, not a browser screenshot or cold desktop run. No product build was run: it remains gated on frozen source/input/protected-state hashes and root preflight clearance. Root owns the graph and work log; this receipt is the matching attribution target. Root must independently review the stable packet and complete desktop acceptance before recording S47.
