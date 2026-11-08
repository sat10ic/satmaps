# Parent review of Terra's Impeccable audit

Attribution-ID: attr-satmaps-parent-impeccable-audit-20261103-001

## Scope and method

The user requested Impeccable's GitHub method with Terra. The primary delegated the implementation audit to gpt-6.1-terra and retained screenshot inspection and independent verification. This is an audit, not authorization to fix or redesign the product.

Official source: https://github.com/pbakaus/impeccable/tree/9fadc41729c38fd47d7ae622b501558653f9d2e9/.agents/skills/impeccable . Skill version 4.8.0; engine 0.1.18. The isolated engine's SHA-256 matched the pinned manifest: `8f61e96b0c97001546a824d79b44f46b423b560f3eb1a0cc44a8695a1b395d9f`. Context ran once from the project root. It found no PRODUCT.md or DESIGN.md and explicitly allowed incumbent-context inspection. No global installation, hooks, product edits, or dependency changes were made.

Source and playbook snapshots are under `design/agent_briefs/_impeccable_9fadc417/`. The audit covers accessibility, performance, theming, responsive design and implementation integrity. The native brutalist newsprint brief is authoritative; generic aesthetic detector warnings do not override it.

## Evidence

- Static source detector: `IMPECCABLE_STATIC_2026-11-03.json` (six warnings, evaluated by Terra).
- Rendered detector: `IMPECCABLE_RENDERED_1600_2026-11-03.json` and `IMPECCABLE_RENDERED_390_2026-11-03.json`. Exit 2 means completed with primary findings. Raw counts are 208 and 181, respectively; repeated selectors, advisory findings and false positives are not independent defects.
- Fresh isolated Chromium captures and DOM evidence: `design/data/rb_vision/impeccable_parent_20261103/`. No authenticated profile was used. The stopped local preview was restarted on unused port 5198; no existing service was stopped.
- Parent personally inspected MARKET at 390px, populated EP at 390px, settled stock card, and dark MARKET/EP/IPO screenshots. The helpers capture four main routes at 1600px and 390px plus light/dark checks. This is not a full twelve-route certification.

## Independent confirmations and rejected hypothesis

1. **Mobile navigation and hero failure confirmed visually.** At 390px the masthead labels overlap, and MARKET's fixed desktop hero clips its right-hand content. Document scroll width remains 390px because overflow is hidden; matching document and viewport width is not evidence that content fits. The newly harmonized engine panel itself stacks separately. This broader responsive finding does not revoke the earlier bounded native-style acceptance; it closes a gap in the old width-only check.
2. **IPO contrast confirmed by runtime styles and independent calculation.** `.iv-vol.is-dry` uses `rgb(0,122,80)` at 12px on a zone row of `rgb(236,231,218)`: ratio **4.361757160782193:1**, below 4.5:1. In dark mode the measured pair changes to `rgb(46,229,157)` on `rgb(28,28,28)`; do not carry the light-mode failure over to that pair.
3. **Faint stock chart rejected as a stable contrast finding.** The early capture caught its staggered entrance fade. After 5.5 seconds the primary inspected `stock_card_settled.png`; candles and essential price levels are legible. The audit must not recommend changing their stable opacity from the early screenshot.
4. **Existing links remain functional in the sampled desktop flow.** MARKET setup brush dims 40 of 59 groups; focus-away clears to zero; refocus restores 40. Setup selection opens filtered COMMAND and its stock card. Page-error arrays and engine-blue scans are empty in that sample. This does not certify keyboard access to every chart or group table.

## Limits

No UI repairs were applied. Real-device touch, all assistive technologies, a 200% text-zoom pass, every legacy route, data correctness, production performance budgets and full build/nightly validation are outside this audit's evidence. The rendered detector is heuristic; the report contains only findings checked in context. Small targets are not automatically WCAG failures: size, spacing and applicable exceptions must be considered.

Final scored findings and ordered repair recommendations are recorded in `TERRA_IMPECCABLE_AUDIT_2026-11-03.md`.

Parent accepted the report as a scoped audit: **11/20**, four P1 and three P2 findings. The first three P1s have direct screenshot or computed-style verification. The group-member keyboard finding is source-confirmed; two parent attempts to reach that drawer through the constellation timed out because neighbouring bubble shapes intercepted the click. No successful runtime reproduction of the member controls is claimed, and the intercepted clicks are not promoted to a new finding without further investigation.
