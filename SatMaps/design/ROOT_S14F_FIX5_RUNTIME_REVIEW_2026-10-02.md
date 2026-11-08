# Root Fix5 runtime review — bounded, not S14f closure

Attribution-ID: attr-satmaps-root-fix5-runtime-review-20261002-001

Certain: actual Flow cross-highlight works in the independently exercised Day routes; completed cold halftone passes the sampled internal callback budget at both widths. S14f remains open because the toggle probe can pass before completion, and vision found a tooltip readability problem.

## Immutable artifact and source boundary

Root independently confirms Fix5 SHA-256 `6AB6C9AD387B77DFAF35E8A9A290890CBB0787BDD74A5987F616ED0827DD83EC`; protected levels remain `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`. Source projection now includes `adr20` and `adtvCr`. Root independently reran bus 16 assertions and expanded ticker controller tests successfully. Model identifier remains unexposed to root after host inspection; no backend identity inferred from lane name.

## Fresh independent browser receipts

- Initial `root_fix5_clean1600_20261002` aborted with exact error `locator.waitFor: Timeout 30000ms exceeded`, waiting for `#satmaps-view-nav button[data-view="bubbles"]:visible` at harness navFlow line179/caller373. Only two screenshots emitted; no report JSON. Preserve this failure; later harness cannot retrospectively certify it.
- Same Luna corrected harness to real More → Flow clicks and partial-failure JSON/cleanup. Root then ran fresh isolated, clean (no profile-stage flag) `root_fix5_flow1600_20261002` and `root_fix5_flow1280_20261002`, each 31/32 checks; only native document-hidden remained unexercised in headless Chromium. Each has zero recorded console/page errors and remote requests. Browser sessions completed; root released lease to Luna.
- Real Flow pointer hits, DOM matching/context dim, leave clear and source row equality pass. At 1600 the actual selected particle is 20MICRONS; its one matching DOM carrier remains undimmed while 1,020 nonmatching carriers dim. This is a real pointer interaction, not direct handler or state injection.
- Completed cold halftone: 1600 has 425 tiles/16,910 dots, setup2.9ms, maximum charged callback9.1ms, completed latency183.1ms; 1280 has352 tiles/12,024 dots, setup2.7ms, max8.9ms, latency111.2ms. These are internal paint callback measurements including charged setup, not proof of every browser render/compositor frame or entire-tool performance.

## Required corrections before acceptance

1. Toggle sampling is too early. Both receipts report `complete:false` and `totalMs:null`, yet the probe passes E11. At1600 it sampled405 tiles/16,244 dots; cold final has425/16,910. Wait for the actual current generation to complete before collecting counts, budget and screenshot. At1280 counts already reached352/12,024 but commit was still incomplete; counts alone are not completion.
2. Root directly viewed `after_flow_bus_dim.png` at1600: essential tooltip text appears near-black on dark background and is unreadable. Measure actual text/background/ancestor opacity and reconcile Day/Night tooltip presentation; do not guess whether the bus or legacy styling caused it. Functional dim tests are not visual/contrast acceptance.
3. Root directly viewed the completed cold halftone screenshot. Fresh final captures at both widths and editions plus projection/data parity remain required after any product correction. Native hidden-tab lifecycle remains explicitly unverified; unit visibility tests cannot be relabeled native browser evidence.

Browser-testing skill influenced review: real routes/pointer actions and actual images were checked beyond the probe's green assertions. Risks: incomplete-generation false pass caught; tooltip contrast not numerically measured yet; full guide, original engine graph and delayed-data integration remain open. No node DONE or math change follows.

