# Paused desktop accessibility fixes

Attribution-ID: attr-satmaps-terra-ui-p1-accessibility-20261104-001

Model: gpt-6.1-terra; host: Codex desktop subagent; identity basis: host_verified by parent dispatch. Status: **IN_PROGRESS, unaccepted**. The owner prioritized desktop and then the latest bhavcopy refresh; UI verification was paused for that higher-priority work. Parent owns visual acceptance, graph status and ledger.

## Changes made

- `web/src/views/ipo/ipo.css`: dry-volume text uses the existing `--text` token, with the downward marker and numerical value retained.
- `web/src/views/today/edge/EdgeDrawer.tsx`: group-member sort headers and stock symbols use native buttons; current pointer row opening and sort direction behavior are retained.
- `web/src/views/today/edge/edge.css`: scoped native-button and visible-focus styling for the group table.
- `web/src/views/today/TodayScreen.tsx`: on drawer close, focus returns to the outside opener if it remains connected; group-to-stock replacement and Escape-to-close behavior remain as before.

## Executor checks

`npm.cmd run typecheck` passed. `npm.cmd test -- src/theme/contrast.test.ts` passed **23 tests**. These are existing token tests; they do not by themselves certify the changed IPO selector's four runtime foreground/background pairs.

The executor used the live desktop preview and opened TODAY → Top themes → Computers - Software & Consulting. Enter on “Sort by ChopScore” changed the sort from TI to descending ChopScore; Space toggled it to ascending. Enter on “Open NINSYS” opened the stock drawer; Escape closed it and returned keyboard focus to “Open Computers - Software & Consulting.” The pre-change mouse baseline also confirmed the same header sorts and reorders rows.

## Outstanding

Dedicated automated keyboard regression coverage, computed runtime contrast for normal and zone rows in light and dark, full desktop 1280/1600 checks, post-change screenshots and independent parent acceptance remain open. No physical-device or assistive-technology testing is claimed. No product work was resumed during the canonical market-data refresh. Do not mark either UI fix DONE on this executor checkpoint alone.
