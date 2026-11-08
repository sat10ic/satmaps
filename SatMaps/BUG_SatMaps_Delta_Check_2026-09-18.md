# BUG SatMaps delta check — 2026-09-18 evening

Compared live tree on sat10ic against BUG E2E audit (~03:15 IST).

## What landed since the audit

### Process / board
- `design/build_graph.json` + `design/build_graph.py` + `design/BUILD_GRAPH.md` + `MODEL_WORK_LOG.jsonl` (80 ledger lines)
- Verify battery: `tools/verify_g10.cjs`, `verify_g111213.py`, `verify_g14_rederive.py`, `verify_g21.cjs`, `verify_g2345.cjs`, `verify_g24/25/26.cjs`

### Craft / data / UX gates marked DONE in JSON (G1–G26 + G40)
Trading-craft gates G1–G10, data honesty G11–G15, new metrics G16–G20, radar/a11y G21–G22, RRG/chip UX G24–G26, ADTV defect G40.
G23 PARTIAL (emoji → aria-hidden remainder).

**Note:** `BUILD_GRAPH.md` board table is **stale** — still shows G1–G26 as TODO while JSON says DONE.

### Artifacts
- Fresh session HTML: `market_map_2026-09-17.html` (~4.2 MB)
- History parquet for 2026-09-17
- Hot UI: `shell.html`, `app.js`, `app.css`, new `ui/js/levels.js`
- `build_theme_matrix.py` updated

### New file of interest
- `ui/js/levels.js` exists but is **not referenced** from `shell.html` or `app.js` (orphan / not wired yet?)

## Prior P0 recheck (live sources)

| P0 | Status | Evidence |
|---|---|---|
| Trade Management panel never wired | **STILL OPEN** | "Trade Management" still in `shell.html`; **zero** wiring hits in `app.js` |
| `#modestatus` missing | **STILL OPEN** | `modestatus` **absent** from `shell.html`; `app.js` still writes it |

## Still TODO on the board (JSON)
G27 empty-radar verify, G28 session replay scrubber, G29 analog finder, G30 scenario cursor, G31 session-clock, G32 PNG export, G33 backtest, G34 earnings E4, G35–G39 docs/a11y/claims, plus PARKED P1–P8.

## Recommended next
1. Fix the two lingering P0s (or strip Trade Management if abandoned)
2. Sync `BUILD_GRAPH.md` table to JSON DONE statuses
3. Wire or delete `levels.js`
4. Then G27+ / motion-a11y from the earlier BUG audit P1 list


## P0 close (BUG, 2026-09-18 evening, surgical amid GLM build)
- **P0-2:** added `<span id="modestatus" class="muted window-label" aria-live="polite"></span>` after viewmodes.
- **P0-1:** stripped dead `#tp-management` / `#tp-management-grid` from shell (0 app.js refs; G9 guidance exists elsewhere). Kept `#tp-size-hud`.
- Re-read before write; aborted if mtime churned. No app.js / build_theme_matrix edits.

## Declutter ship (2026-09-18) — header View popover + cards quiet-mode
- Header: two-row map-first (`header-row-primary` + `header-row-map`). Secondary controls (inset, theme sort, chip color, density, Focus Mode, Flow Replay, Show badges) live in `#view-popover` behind **View**.
- Cards quiet-mode: `body.quiet-cards` hides cardhead row2 HUD; chip caps `4×3=12` heroes + `+N more`; density default **md**.
- Badges **off by default** (`STATE.showBadges` / `satmaps_show_badges`); toggle **Show badges** in View popover; CSS `body:not(.show-badges) .chip .badge`.
- G41 chip ink: `.chip b, .chip span { color: inherit }` (contrast from `inkFor` on `.chip`).
- Sticky industry/sector titles for theme rail.
- IDs preserved (`sort-theme`, `color-mode`, density/focus/replay/inset) so existing listeners keep working.

## G23 / G41-G43 / P1-P2 ship (2026-09-18)
- **G41** source `.chip b` / `.chip span` -> `color: inherit`.
- **G23** badge emojis wrapped `aria-hidden`.
- **G42** pandas `load_market_intel`; `intel.meta`; `#surv-banner`; LTASM/STASM-only note.
- **G43** struck uncalibrated opaque composite (figure withdrawn) Theme Score claim.
- **P1/P2** DONE (View popover + badges-off).

## G28 session scrubber (2026-09-18)
- Replaces Flow Replay period-cycling with history/ session scrubber (prev/next/play/live + range).
- Builder bakes DATA.replay (last 20 sessions: dates, regimes, per-symbol c1).
- Scrub updates regime badge + chip day-change via r.c override; Live restores.

## G29 + G31 (2026-09-18)
- G29 analogs strip in Stock Story from history/ snapshots.
- G31 IST session-clock banners.

