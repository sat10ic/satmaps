WAVE 3 UI: structural declutter from design/LIVE_AUDIT_BACKLOG_2026-10-26.md, Part II Moves 1, 2, 3 and 5, plus P1-C/P1-D. Read Parts I §4 and II first.

## Setup and rules

- App: SatMaps/web (React + Vite). Dev server: http://127.0.0.1:5197. Never stop the servers on 5197, 8181 or 4173.
- Edit ONLY web/src files, EXCEPT these four, which another agent owns:
  - views/command/RegimeClock.tsx (or wherever the regime card captions live)
  - views/ipo/*
  - any dark-mode .ebadge CSS
  - views/radar/*
- No git.
- Keep the brutalist tokens and the lieflat chart grammar.
- Layman copy.
- Lose zero information: anything removed from Layer 1 moves to a header, a hover or Layer 2.

## Items

1. **Move 1: SnipeTable from 11 columns to 6.**
   - **Header** (shown once, not per row): mode / time-stop / evidence constants.
   - **Columns:**
     1. # + stock + theme
     2. Action: trigger chip + event chip
     3. Leader quality: "RS 95 · Fresh-earned". Read web/public/data/rs_quality.json; use the snipe's `rsQuality` field once it exists.
     4. Support & footprint: "3 floors · Quiet dip" or "✕ Distributing (209% vol)". Use jlaw_edges.json confluence plus the footprint class.
     5. One R-ruler: stop → entry → +1R.
     6. Room R.
   - **All candidates must be reachable.** Today FILATEX, KOPRAN and SMSPHARMA are hidden by useFitRows. Use compact rows plus a "+N more" expander, or scroll within the card. The page itself must not scroll.
   - **OtherSetups:** drop the per-row ARMED·UNTESTED badge and say it once in the header. Trigger prices must never truncate. INDHOTEL ₹792.45 / ₹795.7, CYIENT ₹1,277.05 and SANSERA ₹4,154.9 must show in full.
2. **Move 2: drawer above the fold.** Order: Lp/ArchPanel with a compact "structural edge strip" (support floors · RS quality · theme state) → hero chart. The old READINGS bars and the 7 KPI tiles move into Layer 2 `<details>`.
3. **Move 3: hero chart.**
   - Colour the volume bars by footprint class (blue = accumulation/absorption, black = distribution, grey = quiet) instead of the separate mini-tracks, and keep a ▲ on reactor days.
   - RS line goes underneath.
   - The legend goes into a "? Legend" hover.
   - Right-rail labels (STOP / ENTRY / AVWAP / +1R / FIRST SUPPLY) keep at least 14px vertical spacing.
   - Widen the right margin so "CONSTRUCTIVE 14/20 · WEAK 3/20" never clips.
   - Fix "₹123 printed twice" (LEMONTREE).
4. **P1-D gauge.** F11TickGauge still draws only the left quarter (0..50) on COMMAND, TODAY and MARKET. Fix the full 180° arc. Verify with a zoom screenshot; don't trust code reading.
5. **P1-D EP screen.** The G4DotWaffle clips row 3. All 84 dots must show. The F12 dumbbell beads overlap (GAP −0.1% vs NO GAP −3.5%). The "Worth watching" table clips AARTIPHARM in a short scroll box above blank space.
6. **Move 5: SETUPS.** The 12 WATCH NEXT cards each repeat a 4-line paragraph. Replace it with 3 pass/fail chips, e.g. `[✓ RS 92 Fresh] [✗ Wicks 0.70 noisy] [✓ Pullback vol 0.58x]`. The prose stays in the drawer.
7. **Forensics tile.** In the Layer-2 tile "Is it fresh or spent?", the "spent zone" label is drawn across the price line. Move it.

## Verify

- `npx tsc --noEmit -p .` and `npm run check` in SatMaps/web.
- No console errors.
- Light and dark screenshots at 1600x1000 of COMMAND, both drawers (SKYGOLD and LEMONTREE), EP, SETUPS, plus a gauge zoom. Save them to design/agent_briefs/shots_w3/. Read them yourself and fix any overlap or clipping.
- COMMAND must not scroll.

## Final reply

At most 300 words: files, check results, screenshot paths, and what is visible per item.
