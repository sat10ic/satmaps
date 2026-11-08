# COMMAND screen: UX overhaul report (brief 3, rounds 1-5)

Executor GPT-6.1 Sol built rounds 1-3. Haiku 5.5 finished rounds 4-5 (this report). Attribution-ID attr-satmaps-ux-command-20261108-001.

Risks: the wheel is smaller than before (labels now sit outside the rim); the 390 checker step is flaky (see Residual); verify run used a bounded CDP browser, not the default checker browser.

## 1. Final checker table (round 5, final capture after last edit)

| CHECK | desktop 1600x1000 | 390 wide | RESULT |
|---|---|---|---|
| fitsOneViewport | pageHeight 1000px (<=1000) | n/a | PASS |
| jargonHits | 0 | 0 | PASS |
| toggles NEW/CLASSIC | 0 | 0 | PASS |
| stamps | 0 | 0 | PASS |
| min font / <12 / <13 | 12px / 0 / 12 (justified, section 4) | same run | PASS |
| blueOutsideAct | 0 (1 blue element, the active tab/masthead) | 0 | PASS |
| console / page errors | 0 / 0 | 0 / 0 | PASS |
| overflow390 | n/a | 0 | PASS |
| duplicate sentences | 0 | 0 | PASS |

Captures: design/screens/overhaul/command/r5_1600.png, r5_1600_full.png, r5_1600_half.png, r5_390.png, r5_check.json. Round 4 (before the label-offset change) kept as r4_*.

verify_command.cjs: 40 of 40 pass (hero text, status line, one compact StateCard, wheel label boxes disjoint at 1600/768/390, all table rows = payload, all four drawers open and close, keyboard registry verdict, stock drawer, building filter, cluster hover, no runtime errors, LAB Retired holds the CLASSIC views).

## 2. Fixed in this round

- PresenceWheel.tsx: edge labels moved outside the rim (x = cx +/- (rim+36)), evenly spaced by tip height, scale computed so the widest label fits the column. Before: SYMBIOTEC, TTKPRESTIG and others sat on the sector arcs. Centre captions ("19 selling inward", "13 moving / 16 buyers") moved out of the hub into the caption line at PresenceWheel.tsx:263, because they overlapped the spokes.
- OtherSetups.tsx + CommandScreen.tsx:158: the "Other setups forming (42)" drawer listed only ~3 fit rows. It now passes `all` and lists every forming name (42 names confirmed in DOM at 1600). The footer reads "all N listed (Setups has the full list)". The list scrolls inside its own box (command.css, appended rule `.os-rows.is-all`).
- check_screen.cjs: a 390 measurement that never ran was reported as PASS (default count 0). It now reports "not measured" and FAILs.

## 3. Drawer data (brief item B)

- Other setups forming: payload archetypes.json, 258 candidates, STALK 25 + TRIGGER_READY 17 = 42, matches the drawer count and the DOM list (42 symbols).
- Groups moving together: data unchanged (GroupsCard.tsx, same props); verify_command confirms the drawer opens and closes. Its rows were not re-counted against radar data this round.

## 4. Residual hits and justification

- 12 text nodes under 13 px (min 12 px): 6 masthead stage labels (ROUTINE, 1 WEATHER, ...), 5 table rank/"open" ruler labels in svg, 1 more caption. Captions are allowed at 12 px by spec section 2. Not suppressed.
- Jargon: 0 hits. Plain-English check: "Trend: expanding" and "bouncing" are the plain state words from plain.ts (verdictWord/moodWord), not jargon.
- Sector arc names: still hover-only (title tooltip, PresenceWheel.tsx sector path). The brief asked for names on hover; the cluster list carries the names in the body.
- 390 checker step: intermittent "loading indicator still visible / screenshot timeout" on the first run after each Vite hot reload. Re-runs pass. Not a layout fault; the 390 page is about 12,000 px tall, which is expected for a stacked mobile page.
- Checker RAM: the default run (no --cdp) hit the 440 MiB guard. Use `--cdp http://127.0.0.1:9223` against a bounded headless browser, as the README says.

## 5. Ledger (brief table; new place and file:line)

Line numbers are current as of round 5; "~" means the anchor was located by function, not by exact line.

| inventory id(s) | new place | file:line |
|---|---|---|
| CM.hon | shared HonestyLine under the mast | CommandScreen.tsx:152 |
| CM.engine, CM.band.ticks/breadth/brake | compact StateCard line (state, size, trend, 12 ticks, breadth) | TopBand.tsx:39 |
| CM.band.older | hover on the state card | TopBand.tsx:31-45 |
| CM.lp.title, CM.lp.evidence | section heading + verdict pill (lp_post_flush) | CommandScreen.tsx:84 |
| CM.lp.sub | "Watch only until proven." | CommandScreen.tsx:85 |
| CM.lp.right | drawer "Size & risk tonight" | CommandScreen.tsx:114 |
| CM.lp.const | drawer "How this list is made" | CommandScreen.tsx:115 |
| CM.lp.head | column header row (cm-th) | ~CommandScreen.tsx:66-113 (SnipeTable) |
| CM.lp.rk | rank + symbol | CommandScreen.tsx:93 |
| CM.lp.badge.buy | "Buy window" chip, the only blue (data-act) | CommandScreen.tsx:98 |
| CM.lp.badge.watch | "WATCH" chip | CommandScreen.tsx:97 |
| CM.lp.chips | SnipeChips compact + hover | CommandScreen.tsx:99; components/visual/SnipeChips.tsx |
| CM.lp.event | EventChip, "results just out" words | ~CommandScreen.tsx:100-101 |
| CM.lp.lq | "beats N in 100" + quality word | CommandScreen.tsx:103 |
| CM.lp.sf | support words (footprint words) | ~CommandScreen.tsx:101-102 |
| CM.lp.spark | RowSpark 20-day strip | CommandScreen.tsx:102; components/visual/RowSpark.tsx |
| CM.lp.ruler | "Plan: wrong below -> buy at -> one risk up" | CommandScreen.tsx:106 |
| CM.lp.warnroom | warnRoom in ruler hover | CommandScreen.tsx:87 |
| CM.lp.row.hover | row hover (plain reasons first, then raw fields) | CommandScreen.tsx:86-87 |
| CM.lp.empty | empty state text | ~CommandScreen.tsx:66-113 |
| CM.lp.more | "+46 more" | CommandScreen.tsx:110 |
| CM.lp.pill | engine filter pill | CommandScreen.tsx:78 (carried; not re-checked this round) |
| CM.pw.pick | NEW only; CLASSIC moved to LAB Retired | RetiredCommandViews.tsx:10 |
| CM.pw.filter | "+ building (weaker)" toggle | PresenceWheel.tsx ~137 |
| CM.pw.legend | word legend (buyers + price moving / big buyers present / building / selling (avoid)) | PresenceWheel.tsx:139 |
| CM.pw.spokes | spokes, rings, ignited dots | PresenceWheel.tsx ~150-190 |
| CM.pw.labels | top 8 labels, collision-free; sector names on hover | PresenceWheel.tsx:102-127, ~188 |
| CM.pw.counts | hub number + caption words | PresenceWheel.tsx ~180; caption PresenceWheel.tsx:263 |
| CM.pw.hover | ConceptCard hover, unchanged | PresenceWheel.tsx ~205-230 |
| CM.pw.ready | "READY TO BUY TONIGHT: 0" box | PresenceWheel.tsx:239 |
| CM.pw.clusters | Clusters list | PresenceWheel.tsx:242 |
| CM.pw.selling | Selling (avoid for now) list | PresenceWheel.tsx ~248-256 |
| CM.pw.status | session/coverage caption, CalmState | PresenceWheel.tsx:263 |
| CM.pw.context | hindcast line | PresenceWheel.tsx:46 |
| CM.os.heading | "Other setups forming: 42, watch only" | OtherSetups.tsx:24 |
| CM.os.evidence | UNTESTED verdict pill | OtherSetups.tsx ~33 |
| CM.os.rows | all forming rows in drawer | OtherSetups.tsx ~37-47 |
| CM.os.footer | "all N listed (Setups has the full list)" | OtherSetups.tsx ~53-54 |
| CM.gc.heading | "Groups: N starting to move, M losing steam" | GroupsCard.tsx:78 |
| CM.gc.pick | NEW only; CLASSIC to LAB Retired | GroupsCard.tsx:51 (retired prop); RetiredCommandViews.tsx:10 |
| CM.gc.rows, CM.gc.hover, CM.gc.empty | group rows, tips, empty state | GroupsCard.tsx ~80-111 |
| CM.gc.positions | Positions component (not on the COMMAND face) | GroupsCard.tsx:29 |
| CM.chips.trigger, CM.chips.flags | chips, compact first, rest in hover | web/src/components/visual/SnipeChips.tsx |
| CM.spark.path, CM.spark.events | RowSpark strip and glyphs | web/src/components/visual/RowSpark.tsx; CommandScreen.tsx:102 |
| CM.ruler.marks, CM.ruler.room | PlanRuler, same scale in table and Other setups | CommandScreen.tsx:106; OtherSetups.tsx:44; web/src/components/visual/PlanRulerMini.tsx |
| CM.stock drawer | unchanged | CommandScreen.tsx ~154-160 |

Step-0 rows (CM.pw.*, CM.os.*, CM.gc.*, CM.chips.*, CM.spark.*, CM.ruler.*) are present in design/ux_overhaul/DATAPOINT_INVENTORY_2026-11-08.md section 6.8 (lines 707-734).

## 6. Files touched

Executor (rounds 1-3): web/src/views/command/{CommandScreen.tsx, CommandVerdict.tsx, PresenceWheel.tsx, PresenceWheel.test.tsx, OtherSetups.tsx, GroupsCard.tsx, TopBand.tsx, RetiredCommandViews.tsx, command.css, command.face.test.tsx}; web/src/components/visual/SnipeChips.tsx; web/src/components/StateCard.tsx; web/src/lib/plain.ts; web/src/lib/plain.test.ts; web/src/views/lab/LabScreen.tsx (mounts RetiredCommandViews); tools/ux_overhaul/verify_command.cjs; tools/ux_overhaul/check_screen.cjs; design/ux_overhaul/DATAPOINT_INVENTORY_2026-11-08.md (section 6.8).

Haiku (rounds 4-5): web/src/views/command/PresenceWheel.tsx (label layout, centre captions); web/src/views/command/OtherSetups.tsx (all prop, footer); web/src/views/command/CommandScreen.tsx (passes all to OtherSetups); web/src/views/command/command.css (.os-rows.is-all rule); tools/ux_overhaul/check_screen.cjs (overflow not measured = FAIL).

## 7. Tests

- tsc --noEmit: exit 0 (design/agent_briefs/_ux_command_tsc.txt).
- vitest (src/views/command + src/lib/plain.test.ts, ux_verify.config.mts, 1 worker): 3 files, 131 tests pass (design/agent_briefs/_ux_command_vitest.txt). Run after the last source edit (round 5 tree).
- verify_command.cjs: 40/40 pass (after all edits).

## 8. Not done

- Sector arc names are not drawn on hover in the SVG (only the title tooltip).
- Wheel is smaller than the executor's version; the ConceptCard hover was not re-screenshotted.
- Groups drawer rows were not re-counted against radar data.
- Mobile drawer screenshots (drawer_*.png) are from round 3 and were not re-captured.
- CM.lp.pill and CM.gc.positions were not re-checked on screen this round.
- Full-page screenshot review at 390 beyond the first screen was not done.

