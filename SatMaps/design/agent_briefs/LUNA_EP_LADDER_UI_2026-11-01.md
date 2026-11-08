# EP outcome horizon ladder — frontend implementation

Attribution-ID: attr-satmaps-luna-ep-ladder-ui-20261101-001

Executor: gpt-6-luna, Codex desktop subagent, `host_verified` by dispatch configuration.

## Deliverable

Replaced the EP hero's single 20-day dumbbell card with the reusable `OutcomeHorizonLadder` component. The current EP adapter reads the existing `study.ladder` contract and leaves the other EP cards, full legacy table, screen routes, and navigation untouched.

The ladder defaults to EP, next-session-open entry, CHOPPY router state, and gap shape. The cohort, fill, router state, shape, and displayed metric are selectable. Unknown-history and unknown-state cohorts remain separate strata. Coverage copy reports known and unknown candidate totals for the selected EP/dEP cohort. Five gap buckets share a symmetric vertical scale that includes zero; missing horizon values are not connected; D60 is labeled as a separate drift column. The accessible HTML table prints value and per-horizon n, using a dash for n=0. Marks/cells with n<30 use outlined/grey ink. Details disclose fill, dEP anchor, D1 convention, study use caveat, and high-touch limitations.

## Files changed

- `web/src/components/outcomes/OutcomeHorizonLadder.tsx` — reusable ladder, typed backend adapter contract, controls, SVG plot, accessible value table, evidence/entry disclosures.
- `web/src/components/outcomes/OutcomeHorizonLadder.test.tsx` — render contract for split unknown history, n display, sparse styling, D60 and no-promotion copy.
- `web/src/views/ep/EpScreen.tsx` — typed `study.ladder` and swapped only the old F12 card body for the reusable component.
- `web/src/views/ep/ep.css` — responsive component styles using existing ink, paper, muted, hairline and sunken tokens.

## Verification

- `npm run typecheck` — passed.
- `npx vitest run src/components/outcomes/OutcomeHorizonLadder.test.tsx` — 1 passed.
- `npm test` — 33 files, 421 tests passed.
- `npm run build` — passed; Vite reported the existing >500 kB bundle warning and the native config-loader compatibility warning.
- Browser screenshot acceptance is pending the parent reviewer. No screenshot captured by this executor.

## Limitations

- IPO adapter/reuse is not implemented; only the shared generic component and EP adapter exist.
- No strategy promotion, entry selection, sizing, or backend/schema changes were made.
- Exported router coverage is sparse; the UI reports the data and keeps unknown state separate, but cannot increase saved-history coverage.
- High-touch prices are not tick-exact because the source export has no historical tick increment.
- The displayed n<30 rule is an explicit UI presentation rule; it does not make sparse outcomes reliable.
- No fresh browser review or visual acceptance was performed by this executor; parent owns that gate.
