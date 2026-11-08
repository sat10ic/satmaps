# UX overhaul brief 3 — COMMAND (the "unusual" step: who had big buyers today)

Same environment and rules as brief 1 (`design/ux_overhaul/briefs/UX_TONIGHT_2026-11-08.md` header): dev server `http://127.0.0.1:5197/` untouched, no git, no secrets, RAM-bounded commands, work yourself, report what was not done. Reuse the shared pieces that already landed: `web/src/lib/plain.ts` (verdictWord, moodWord → "Trend:", sizeWord, stateSentence, microTellWord), `HoverTerm.tsx`, `StateCard.tsx` (compact density), the rewritten `HonestyLine`. Extend `plain.ts` (with tests) for every new term you meet; never fork it.

## Read first
1. Spec `design/ux_overhaul/UI_OVERHAUL_SPEC_2026-11-08.md` §1–§4.
2. `design/ux_overhaul/AUTHOR_P2_FUNNEL_LAYMAN_2026-11-08.md` §4 (row cell vocabulary) and §6.
3. Inventory `design/ux_overhaul/DATAPOINT_INVENTORY_2026-11-08.md` section 6 (lines 633–700). **Step 0 of this brief**: the inventory left `PresenceWheel.tsx`, `OtherSetups.tsx`, `GroupsCard.tsx`, `SnipeChips.tsx`, `RowSpark.tsx` and `PlanRuler` un-inventoried. Read them and append their datapoints to section 6 of the inventory file (same table format, ids CM.pw.*, CM.os.*, CM.gc.*, CM.chips.*, CM.spark.*, CM.ruler.*) before you change anything. Your ledger must cover those rows too.
4. Before capture `design/screens/snapshot_2026-11-08/06_command.png`; accepted TONIGHT and MARKET captures (`design/screens/overhaul/tonight/r14_1600.png`, `market/r4_1600.png`) as the house style now.

## Target (one viewport, 1600×1000)
```
nav · HonestyLine (shared)
compact StateCard line: "Market is bouncing after the washout: day 9 · Half size tonight · Trend: expanding"   (same component as other screens)
HERO 24 px: "29 names had unusual buying. None is ready to buy."            status line: "Unusual buying as an entry: Not working now · watch only"
┌ UNUSUAL BUYING (hero visual) ─────────────────────────────────┬ CLUSTERS ──────────────────────────────┐
│ the radial PresenceWheel kept as the picture, with:            │ "Industries with two or more unusual    │
│  • legend in words: ■ buyers + price moving (ignited)          │  names" list, unchanged data, plain     │
│    ■ big buyers present  ▨ building  □ selling (avoid)         │  words; hover to gather kept            │
│  • label collisions solved: label the top 8 by exception count,│                                         │
│    others on hover; sector arcs get their names on hover       │ READY TO BUY TONIGHT: 0 + the sentence  │
│  • "Show: + building (weaker)" toggle kept (it is a filter)    │ (plain words, already fine)             │
├ STRONG STOCKS THAT DIPPED · 49 · watch only until proven ──────┴─────────────────────────────────────────┤
│ Stock · What to do · How strong · Support (20 days) · Plan (wrong below → buy at → one risk up)          │
│ rows unchanged in data; words per §B; verdict pill "Not working now" (lp_post_flush) with hover evidence  │
│ "+46 more" row kept                                                                                      │
├ ▸ Other setups forming (42) ▸ Groups moving together ▸ Size & risk tonight ▸ How this list is made (constants) │
└──────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

## Build
### A. Hero + status
- Hero from `unusualAnswer` (already plain). Status line = presence maturity via `verdictWord(rows[0].mt)` exactly as TONIGHT R2 did ("Unusual buying as an entry: **Not working now** · watch only"); hindcast sentence under it, plain.
- Top band (`TopBand.tsx`): render through the compact `StateCard` (stateSentence + sizeWord + "Trend: …"); the 12-tick "sessions since flush" strip stays inside it; "older label" in hover.

### B. Tables and rows (data unchanged)
- SnipeTable header words: "Stock · What to do · How strong · Support · 20 days · Plan". Column hovers keep today's explanations verbatim.
- `beats 86 in 100` stays (it is plain). Quality word stays; the hover keeps "RS63/RS5".
- Footprint words (FP_WORD) stay; "✕ Distributing (N% vol)" → "big holders selling (N% of volume)".
- `BUY WINDOW` chip → "Buy window" (keeps `data-act`, the only blue); its hover sentence stays. "Watch" chip stays.
- Event chip "⚠ …" → "results in N days" words where the guard gives a window; hover keeps the guard text.
- Ruler: label "wrong below → buy at → one risk up"; hover keeps stop %, ADR count, +1R, first-supply room. "+1R" renders as "one risk up" in body.
- `lp_post_flush` EvidenceBadge → verdict pill via `verdictWord` with the registry evidence sentence in hover (plain sentence first, raw string after).
- Row hover: keep every field; prefix with the plain reasons.
- Constants row ("All 49 watch only · Exit check: day-3 close if it has not gained half its risk, else day 5 · sizes ×0.5 · Tested on 2021–26 sell-offs") → drawer "How this list is made", same sentences, "sizes ×0.5" → "half size tonight".
- Size/risk line ("sizes ×0.5: not a strike day · risk 2%") → drawer "Size & risk tonight": "Half size tonight (not a strike day) · 2% of the account per trade · 12% open risk limit", hover keeps capital, multiplier, heat.
- OtherSetups and GroupsCard: keep every element, re-voice headings ("OTHER SETUPS · 42 FORMING · WATCH ONLY" → "Other setups forming: 42, watch only"; "GROUPS: 4 MOVING, 1 LOSING STEAM" → "Groups: 4 starting to move, 1 losing steam"); NEW/CLASSIC toggles inside them → pick NEW, the other to LAB › Retired (note in report); "NOT YET PROVEN" stamps → verdict words in the heading.
- PresenceWheel: keep the chart; implement label collision avoidance (greedy radial offset or top-N labelling) and a word legend; tier words via `plain.ts` (IGNITED → "buyers + price moving", PRESENT → "big buyers present", BUILDING → "building", SELLING → "selling (avoid)").

### C. Typography, colour, mobile — as brief 1 §D. Blue only on `data-act` (Buy window rows); masthead/active tab whitelisted.

## Ledger (fill in the report; "missing" is a failure)
| inventory id(s) | new place |
|---|---|
| CM.hon | shared HonestyLine |
| CM.engine / CM.band.* | compact StateCard line (ticks inside; older label hover) |
| CM.lp.title / sub / evidence | section heading + verdict pill + hover |
| CM.lp.right / CM.lp.const | drawers "Size & risk tonight" / "How this list is made" |
| CM.lp.head / rk / badge.* / chips / event / lq / sf / spark / ruler / warnroom / row.hover / empty / more / pill | table rows (words per §B, data unchanged) |
| CM.pw.* (your step-0 rows) | hero visual + legend + hovers |
| CM.os.* / CM.gc.* (step-0 rows) | drawers, re-voiced |
| CM.stock drawer | unchanged |

## Loop and report
`node tools/ux_overhaul/check_screen.cjs command --round N` each round (targets as brief 1); write `tools/ux_overhaul/verify_command.cjs` on the pattern of `verify_tonight.cjs` (hero text, status line, wheel label count/overlap check: no two label boxes intersect, table row count = payload count, drawers toggle, mobile widths); `npx tsc --noEmit` → `design/agent_briefs/_ux_command_tsc.txt`; vitest for `src/views/command` and `src/lib/plain.test.ts` → `_ux_command_vitest.txt`. Report `design/ux_overhaul/briefs/_UX_COMMAND_report.md` (ledger per row with file:line, files touched, residual hits, not done); work-log id `attr-satmaps-ux-command-20261108-001`.


VISUAL STANDARD (8 Nov 18:50, binding): design/ux_overhaul/VISUAL_STANDARD_2026-11-08.md: text budget per face (textDensity <= 180 words), a visual per panel chosen by chart form, minimum visualsOnFace, the per-screen additions table, clutter removals; a round that lowers visuals on the face is rejected.
