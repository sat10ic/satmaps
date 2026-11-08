WAVE 2 UI: put the new engines on screen for a layman trader. The app is React 19 + Vite in SatMaps/web, and its dev server is already running at http://127.0.0.1:5197.

## Hard rules

- Edit ONLY files under web/src/.
- Another agent edits web/tools/*.py, and another creates jlaw_edges.py. Don't touch them.
- No git.
- Never stop the servers on port 5197, 8181 or 4173.
- Keep the brutalist newsprint identity: tokens in web/src/theme/tokens.css (paper #fffdf7, ink #121212, signal blue #1f3bff, up #007a50, down #c8102e).
- Keep the lieflat chart grammar already used in web/src/components/lieflat/. Reuse those components; don't add new chart libraries.
- **Layman-first.** Every panel opens with one plain sentence that answers "what should I do / what is happening". Jargon sits behind hover. Numbers are in words where possible ("2 sessions away", "3 floors meet here").
- **Only edge-relevant visuals.** Each panel must answer one of:
  - is something unusual?
  - who is buying?
  - act / hold / exit?
  - is the edge working?

  Anything else goes to LAB.
- **Subtract before add.** The COMMAND screen must still fit one screen with no scroll at 1600×1000. If space is short, collapse; don't stack.
- Untested items always carry the existing UNTESTED / EvidenceBadge styling. Nothing new may look like a buy signal.

## Data files (all in web/public/data/; read their real shapes first)

- `archetypes.json`: candidates with archetype, status, trigger, stop, R, firstSupplyR, exitPlan, dual ruler (reclaimMode / breakoutMode / verdict), invalidations, why, and plain-English defs.
- `theme_tells.json`: themes with tag FADE_PRONE / TRENDING, breadthThrust, preRotation, silentSurge, exitPressure, and members with role / stage / exitMode / exitWhy.
- `features.json`: per stock ddr20, wickNoise, pullbackVdu, pocketPivot, medianBurstDays, roundTripRate, and so on, plus defs.
- `event_guard.json` (another agent creates this tonight; until then use web/public/data/_bakeoff/dsclaude_event_guard.json, same shape): per candidate eventStatus, chip and severity.
- `setups.json` snipes: supplyWall, gaveItBack and trigger fields.

## Build

1. **COMMAND:** replace or merge the panel space with an **"Other setups to watch"** card that groups archetypes into dEP / U&R reclaim / IPO / snapback.
   - Lead with a plain sentence, e.g. "5 setups are ready to trigger, but the market is in a flush: watch only".
   - Show at most 6 rows, each with: name, one-line plain trigger ("buy above ₹795.7"), stop, and a mini PlanRuler.
   - Add the event chip when present (RESULTS_AHEAD in red: "Results tomorrow: don't enter").
   - Clicking a row opens the drawer.
2. **Event chips everywhere a candidate appears:** COMMAND snipe rows, the Other setups rows, and the drawer header. HIGH is red, MEDIUM amber, with a glyph so it doesn't rely on colour.
3. **Drawer (web/src/views/today/edge/EdgeDrawer.tsx):**
   - Show the **side-by-side ruler** for archetype candidates: reclaim entry R vs breakout entry R plus the verdict line.
   - Show archetype-specific gates and status for dEP / U&R / IPO / snapback, mirroring what you did for LEADER_PULLBACK. No breakout-rubric REJECTED banner on these.
   - Hide the "Trend template 8/8" breakout panel for non-breakout archetypes; move it into Layer 2.
   - Fix the READINGS block's font: it renders in a default sans, so make it use the theme fonts.
   - Add a Layer 2 "Stock character" block from features.json, in layman words: "Holds up on red market days: yes (+0.28% vs market)", "Usual burst lasts 7 days", "Breakouts that failed: 1 in 15", "Selling dried up on this pullback: yes".
4. **RADAR, the theme screen:** add a theme-tells strip that leads with a plain sentence, e.g. "2 themes are rolling over, 1 is warming up early".
   - Badges per theme: TRENDING / FADE-PRONE / EARLY ROTATION / SILENT SURGE / ROLLING OVER.
   - Expanding a theme shows members with their role (leader / challenger / laggard) and an exit-speed chip (FAST / TIGHTEN / LET RUN) with exitWhy on hover.
   - Use an existing lieflat rank strip or dot heat where a visual is needed; only one visual.
5. **Verify:**
   - `npx tsc --noEmit -p .` and `npm run check` pass.
   - No console errors.
   - Screenshots of COMMAND, the drawer (open one dEP candidate and one U&R candidate), and RADAR, in light and dark at 1600×1000. Save them to design/agent_briefs/shots_w2/.
   - Check COMMAND fits with no scroll, and report its scrollHeight.
   - Read your own screenshots and fix any text overlap or clipping before you finish.

## Final reply

At most 350 words:
- the files changed;
- tsc and check results;
- COMMAND scrollHeight;
- the screenshot paths;
- what the layman lead sentences say on 10-26 data;
- anything you couldn't fit;
- assumptions.
