# Codex adversarial review — polymorphic engine

Reviewed 2026-11-01. Scope: requested Python modules, output artifacts, rule ledgers and UI consumers. Review only. Certainty labels below refer to the described code path, not live trading performance.

## Findings

| Severity | Status | Location | Defect and concrete scenario | Suggested fix |
|---|---|---|---|---|
| HIGH | VERIFIED | `web/tools/pe_survival.py:198`, `:219`, `:502` | Exhausted risk capital still sizes new positions: on ₹150,000 capital, RC₀=₹30,000 and RCₜ=₹0, the scale floor is 0.5 and the same entry that normally sizes 254 shares still sizes 127; the `rc_state` docstring says no new risk when losses exhaust RC₀. | Return zero shares when RCₜ ≤ 0 before applying any positive scale floor. |
| HIGH | VERIFIED | `web/tools/snipes.py:841`, `web/tools/build_setups.py:752`, `web/tools/pe_survival.py:422` | Both sizing call sites pass an empty open book to the correlated-theme cap: with RCₜ ₹30,000, an existing ₹2,500 risk position in the theme is reported as ₹0 used and the next candidate gets ₹3,000 headroom instead of ₹500. | Build the theme book from actual open positions and pending allocations, and use the same aggregation in both callers. |
| HIGH | VERIFIED | `web/tools/teachers/dispatcher.py:426` | Historical runs read the current market state, structure, setups, archetypes and features without checking their sessions against the requested session; a 2026-10-29 replay against 2026-10-30 artifacts can route and fire on tomorrow's tags, prices and features. | Load session-specific snapshots or reject/mark unavailable any artifact not known as of the requested session. |
| HIGH | VERIFIED | `web/tools/teachers/dispatcher.py:161`, `:285` | Universal gates discard signals before grading: a setup after a 20% four-day gain or with a stop >4 ADR disappears rather than receiving a lower grade, although the owner requires grade rather than blanket-block except explicit manual never rules. CK-039 explicitly calls its liquidity numbers non-universal. | Record these as grade components and reserve hard vetoes for documented explicit never rules. |
| MED | VERIFIED | `web/tools/teachers/base.py:162`, `:178`; `web/tools/teachers/umang.py:167` | Wrapped builder setups are labelled `MANUAL` and `provisional: false` even though their trigger/stop and eligibility come from provisional builder algorithms; e.g. AARTIPHARM dEP is a WATCH/STALKING builder candidate, yet its teacher row claims manual parameters. | Propagate actual builder parameters and provisional status; distinguish a manual citation from a manual-calibrated detector. |
| MED | VERIFIED | `web/tools/teachers/sakata_dalton.py:164` | The shakeout cites SK-089 candle families, but only checks a green close after a low break; a green candle with no SK-089 rejection pattern is still reported as evidence for that rule. | Grade or explicitly mark SK-089 unverified unless the candle-family condition is evaluated. |
| MED | VERIFIED | `web/tools/teachers/dispatcher.py:191`, `:454` | Missing `features.json` or an absent stock entry makes `adtv_cr=None`; the liquidity gate records a missing note but also adds its rules to passed evidence, so unavailable liquidity is represented as passed. | Keep missing gates separate from passed gates and do not cite them as passed evidence. |

## Second-route number checks

| Check | Independent calculation and observed output | Result |
|---|---|---|
| SAKATA_SHAKEOUT_RECLAIM, ASIANPAINT | Prior 12-bar support ₹2,233.50; prior-three low ₹2,217.10; close/open ₹2,320/₹2,297; last-three high/low ₹2,348/₹2,217.10. Artifact trigger/stop ₹2,348/₹2,217.10. | MATCH |
| Same, BAJAJFINSV | Support ₹1,635; undercut ₹1,624.80; close/open ₹1,667.60/₹1,665; trigger/stop ₹1,680/₹1,624.80. | MATCH |
| Same, BAJFINANCE | Support ₹906.20; undercut ₹899.15; close/open ₹939.10/₹934; trigger/stop ₹952.45/₹899.15. | MATCH |
| UMANG_DEP_ARCH, AARTIPHARM / ATHERENERG / COFORGE | Independent lookup of their source archetype rows yields trigger/stop ₹938.05/₹863.70, ₹1,575/₹1,498.38 and ₹2,008.85/₹1,900.94 respectively, matching teacher rows. This verifies wrapping, not the hidden-EP manual condition. | MATCH, limited |
| Router and phase, 2026-10-30 | Index close ₹21,895.90; mean of the last 200 index closes aligned to bhav sessions ₹22,783.135 (artifact ₹22,783.13). Close below SMA, cycle OFF, bridge false → CHOPPY. Four sessions since flush and below EMA20 → FAILED_RALLY. Cycle, bridge, flush age and EMA relationship were read from output/code, not independently reconstructed. | MATCH, partial independent check |
| ULTRA_HIGH sizing, illustrative entry ₹100, initial stop ₹90, ₹30 Cr turnover, ₹1,000 Cr market cap, 1 million ADV | ₹150,000 × 2%=₹3,000; shaded stop ₹89.75; risk/share after 15% gap buffer=(100−89.75)×1.15=₹11.7875; floor(3,000/11.7875)=254 shares. Output 254, actual stop risk ₹2,603.50. RCₜ=0 outputs 127, see finding. | MATCH for positive RC; mismatch at zero RC |
| Kalman, AYMSYNTEX 2026-10-30 | Re-init VWAP ₹263.55, close ₹247.50, output posterior sd 0.02765: recover K≈1−0.02765²/0.01=0.92354775; exp(log(263.55)+K×log(247.50/263.55))=₹248.6918 vs ₹248.69. K uses the published rounded posterior sd, so this is a consistency check rather than an independent replay of adaptive noise. | MATCH, limited |

## Rule fidelity: five checks

| Setup / rule | Manual vs code |
|---|---|
| Sakata shakeout, SK-088 / SK-089 | Important support, quick negation and reclaim are required; the 12-bar support and three-bar window are explicitly provisional. SK-089 describes specific rejection candles but the detector does not test them (finding above). |
| Umang hidden EP, UM-051 | Small initial reaction, improvement, then major base breakout; wrapper accepts an existing dEP candidate including WATCH/STALKING and does not independently check these features. Its `precedence` describes the rule but does not establish that it occurred. |
| Chhirag Power Play, CK-113 | Exceptional impulse and controlled brief pullback; code's 20% impulse, 25% retracement and 0.7× volume are explicitly identified as its own in precedence. |
| No-chase gate, MA-062 | Manual includes a 20% four-day example among late-entry warnings; code makes it a universal rejection (finding above). |
| Stop-width gate, MA-179 | Manual asks whether normal noise is smaller than stop distance, gives no numerical noise threshold; code rejects widths >4 ADR and marks the multiple provisional, but the direction does not implement the cited too-tight-stop test. |

## Undercut-rally tag and UI

The builder's `UNDERCUT_RALLY` plan is a broad input; the strict teacher wrapper additionally requires a prior 12-session swing low with three bars on either side, an undercut within the prior three sessions, today's green upper-half reclaim, and at least average volume. These numeric choices are explicitly provisional. The current `teachers.json` has **1** strict fire, MENONBE; the raw current `setups.json` has **219** stocks with an UNDERCUT_RALLY plan, not the reported 216. These are different populations and the builder artifact may have changed since the report. Teacher chips and teacher decision rows use `teachers.json` fired rows, hence one strict teacher fire, subject to the UI's two-chip-per-stock display limit; ordinary setup UI can independently show the broader builder tag. I did not independently recalculate all strict predicates for MENONBE.

## Failure modes, scope and tests

- Historical input mismatch is not rejected (finding above); missing teacher artifacts are read as empty, while missing liquidity is recorded but incorrectly treated as passed. Market-state holidays without an exact session fail closed to UNKNOWN. The PE steps use atomic replacement; actual Windows sharing violations were not induced.
- Teacher decisions are constructed `attention_only=True`; I did not prove every downstream sizing and ACT path exhaustively. The review did not establish a short-order path. The zero-RC and theme-cap findings concern non-teacher sizing paths.
- Refresh order inspected: structure → market state → Kalman → archetypes and related context → setups → teachers → decisions. The independent router phase reconstruction and full real-symbol Kalman filter replay remain incomplete; no claim of exhaustive look-ahead coverage.
- Python pytest: **435 passed in 144.70 seconds**, 13 scoped test files, using the requested no-cache flag and base temp. No UI test suite or live Windows file-lock test was run.

Attribution-ID: attr-satmaps-pe-review-fixes-20261101-001

Follow-up status: partial implementation; the correlated-theme book and full validation remain outstanding. See the matching work-log entry.
