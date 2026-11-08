WAVE 3 MECHANICAL UI CLEANUPS (small, exact edits). The app is in C:\Users\satta\Downloads\koreanguy\SatMaps\web.

## Rules

- Edit ONLY:
  - the regime card component on COMMAND: find it with grep for "TICK GAUGE" and "legacy verdict" under web/src;
  - files under web/src/views/ipo/ and web/src/views/radar/;
  - the CSS rule for `.ebadge--weak` (grep for it).
- Another agent is editing every other web/src file at the same time. Do NOT touch any other file.
- No git.
- Keep existing design tokens; use CSS variables from web/src/theme/tokens.css, never new hex colours.

## Edits

1. **Captions.** Remove the visible developer captions from the COMMAND regime card:
   - "TICK GAUGE · REGIME ENGINE"
   - "TICK GAUGE · MARKET MONITOR"
   - "DUMBBELL QUEUE · REGIME ENGINE"

   Move the line "legacy verdict: STAND ASIDE · 0/4 breadth checks" into a `title=` hover on the regime label. Do not delete any data.
2. **Dark-mode badge.** In dark mode, `.ebadge--weak` ("PROVEN · WEAK") renders as a solid bright-white pill that overpowers the row. Make it an outline: transparent background, a border in the muted token, and text in the muted token. Light mode must stay as it is.
3. **IPO screen.** The centre column's right-side text (e.g. "IPO 6% · 1 mo ...") truncates with an ellipsis. Let it wrap to two lines, or widen that column. The full text must show.
4. **RADAR screen.** At 1600x1000 the top ThemeTells card pushes the bottom row (TREEMAP / GROUP DETAIL) below the fold, and clips "Hotels" at the bottom of the LIFECYCLE BOARD. Fix it by:
   - making the ThemeTells card collapsible, collapsed to its lead sentence plus the top 3 themes by default;
   - letting LIFECYCLE BOARD scroll inside its own card.

## Verify

1. Run `npx tsc --noEmit -p .` in SatMaps/web. It must pass.
2. Take screenshots at http://127.0.0.1:5197 (COMMAND dark, IPO light, RADAR light) with the repo's existing playwright scripts (look in web/ or tools/ for *.cjs screenshot helpers). Save them to C:\Users\satta\Downloads\koreanguy\SatMaps\design\agent_briefs\shots_w3h\.
3. Look at your screenshots and confirm each fix.

## Reply

At most 120 words: the files changed, the tsc result, the screenshot paths, and one line per edit saying fixed or not.
