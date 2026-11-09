# V2 HOLDINGS report (overhaul v2 grammar pass), 9 Nov 2026

Designer and executor: claude-opus-5-5 (cloud executor, Claude Code). Brief: `design/ux_overhaul/briefs/V2_HOLDINGS_2026-11.md` (written before code). Common brief: `design/agent_briefs/_CLOUD_V2_EXECUTOR_COMMON_2026-11-09.md`. Dev server 5205, headless Chromium CDP 9205; both started and stopped by me.

## Question
"What do I do with what I hold at the open: hold, trim or exit?"

## What the capture answers in three seconds (written from the picture before re-reading its text)
- **Real data, `v2_r2_1600.png`:** the hero reads "Nothing to sell at the open". A grey dashed key track shows how each holding will be drawn (stop on the left, first sale on the right). Three hollow dots show that no source of holdings is connected. On the right, four empty loss bars against their limits, an empty open-risk bar, 8 empty slots and empty entry squares say there is room and nothing is used. A ruler shows the exit rule: stop at −1R, buy at 0, stop moves to the buy price at +2.5R, then trail.
- **Synthetic fixture, `v2_fixture_r2_1600.png`:** "4 held: 1 to exit, 1 to trim". The exit tile is first, with its rust word and a rust dot sitting left of its black stop square. The take-profit tile's dot is far right, near the stop-to-buy mark. Two hold tiles have dots between the buy and the first marks. Blue Copy order buttons appear only on the exit and trim tiles. Filled loss bars and 4 of 8 slots read at a glance.

## What changed
- New folder `web/src/views/holdings/`:
  - `HoldingsV2.tsx` (face)
  - `holdingsV2.ts` (pure functions)
  - `holdings-v2.css`
  - `holdingsV2.test.ts` (9 tests)
- Layout:
  - **Band:** same two-tier headline and 120-cell StateRibbon as TONIGHT v2.
  - **Block 1 (hero), "Hold, trim or exit at the open?":** one track per holding on a shared R scale: hard stop, your stop, your buy, today, best so far, first sale / stop-to-buy. The verdict word sits on top. Tiles are sorted exit, trim, hold, and Copy order appears where the decision carries a quantity. When nothing is held, the face shows the hero sentence, the key track (no symbol, no numbers, `data-example="1"`), a three-source add strip with status from the file, and the after-the-open line.
  - **Block 2, "How much room is left?":** four loss-limit bars, an open-risk bar against the 12% cap, slot squares, and entry squares for today and the week.
  - **Block 3, "When do I leave in this mood?":** the exit leg ruler "in this state", with a one-click "all states" that adds the other leg.
  - **Drawers (closed):** "How to add holdings" and "Read all values".
- `#holdings` now renders HOLDINGS v2. `#tonight` behaviour is unchanged (still `TonightV2`).

## Shared-file edits (all small and additive)
1. `web/src/App.tsx`
   - +1 import: `import { HoldingsV2 } from "@/views/holdings/HoldingsV2";`
   - +1 route line after the desk line: `else if (tab === "holdings") screen = <HoldingsV2 key={tv} onNav={onNav} />;`
   - The old line `else if (tab === "tonight" || tab === "holdings") … initialStep={tab === "holdings" ? "holdings" : "weather"}` became `else if (tab === "tonight") … initialStep="weather"`. tsc required this: after the new branch, the `"holdings"` comparison no longer type-checks. `#tonight` renders exactly as before.
2. `web/src/theme/act.css`: +1 rule, `[data-act="1"] .h2-copy { background: var(--signal); border-color: var(--signal); color: var(--on-signal); }`. A tile's Copy order sits in `[data-act="1"]` only when `decision.qty_action > 0` and the file is current.
3. `HoldingsV2.tsx` imports `../tonight/tonight-v2.css` read-only, to reuse the `.t2-*` house style. That file is not edited. `TonightV2.tsx` and `TonightScreen.tsx` are not edited.
4. New `tools/ux_overhaul/verify_holdings.cjs`.

## Where the v1 holdings step lives now
- LAB › Retired views › "Retired TONIGHT v1 routine · moved 8 Nov 2026" (`RetiredTonightViews.tsx`, mounted in `LabScreen.tsx`).
- That mount renders `TonightRoutineV1` embedded, and its spine button "④ Holdings" opens `HoldingsBody` unchanged.
- LAB v2 (another executor) nests Retired inside the `details.lb2-retired` drawer.
- The verifier opens it and confirms that the holdings step renders: check "real: LAB › Retired TONIGHT v1 routine opens and reaches its holdings step", PASS.
- The "Read all values" drawer on HOLDINGS links to LAB.

## TONIGHT v2 block 4 link
"open HOLDINGS →" calls `onNav("holdings")` and lands on `main.h2`. Verifier check PASS.

**Consequence for TONIGHT:** the last check in `tools/ux_overhaul/verify_tonight.cjs` ("#holdings still opens the v1 routine on the holdings step", which waits for `.tn-panel` at `#holdings`) will now fail by design. I did not edit it (TONIGHT is owned locally). It should point at LAB › Retired instead.

## Kill list applied
All rows of brief §3 are gone from `#holdings`:
- spine and ROUTINE kicker
- black "④ HOLDINGS · Step 4 of 4" bar
- boxed engine state line
- boxed empty card
- HOLD/TRIM/EXIT call pills
- thin gap bar (replaced by the full track)
- stacked per-row sentences (moved to hover and drawer)
- NEXT button and step counter
- spine trades footer (moved to entry squares)
- F&O caption (moved to drawer)

The verifier confirms: 0 black bars, 0 `.tn-*` spine/pill elements, 0 tables.

## Datapoint ledger result
- **Count in = count out.**
- v1 at `#holdings` has 15 `TN.H.*` rows plus 11 chrome/spine ids (5 spine answers, kicker, step title/of, next, keys, trades count, honesty, engine line, masthead/overlay). That is 26 in, and all 26 are placed: on the face, in a tile hover, in a drawer, or in LAB › Retired / the TONIGHT v2 face.
- Dropped: 0.
- New on the face from the same payload (never shown before):
  - loss limits: day, week, month, from peak
  - open risk vs cap
  - slots
  - weekly entry cap
  - entries left next session (hover)
  - exited-watch / alerts / cooldowns / no-stop counts
  - exit leg ruler

## Visuals on face (before → after)
- v1 `v2_r0` (real data, nothing held): 0 visuals in the holdings panel. With holdings, v1 showed 1 thin gap bar per row.
- v2 real: 11 visuals. 1 ribbon, 1 key track, 1 source-dot strip, 4 loss bars, 1 open-risk bar, 1 slot strip, 1 entry strip (today and week), 1 exit ruler. A second ruler appears on "all states".
- v2 fixture: 13 visuals. 1 ribbon, 4 position tracks, 4 loss bars, 1 open-risk bar, slots, entries, 1 ruler.
- The count did not decrease.

## Word count per face
Counted with the TONIGHT v2 counter: svg text, `[data-chart-label]`, hovers and closed drawers are excluded.
- Real: 152 words.
- Fixture: 176 words.
- Budget: 180.

## Checker (`check_screen.cjs holdings`)
Cloud note: the checker requires the Windows playwright path. I ran it with a scratch-only preload shim (`NODE_OPTIONS=-r <scratchpad>/pwshim.cjs`) that maps that path to `/opt/node22/lib/node_modules/playwright`, plus `--cdp`. No tool file was changed for this.

Rounds:
- **r15 (before, v1):** copied to `v2_r0_*`.
- **r16:** a FLOW executor's missing `flow-v2.css` broke the shared bundle (2 console 500s). Discarded.
- **r17:** copied to `v2_r1_*`.
- **r18:** copied to `v2_r2_*`.

Final round r18 (`v2_r2`):
- PASS: windowless, rankBasis, explainers, glyphMeanings, minN, weakReasons (all 0), fitsOneViewport (1000), toggles 0, stamps 0, blueOutsideAct 0, console/page errors 0/0, duplicates 0.
- FAIL, shared chrome only (the same three seen on the accepted TONIGHT v2 / DESK):
  - jargonHits 1: "bounce" in the band's large-cap line, the same `PHASE_WORDS` text TONIGHT v2 prints.
  - min font 11 px: six masthead `span.sm-stage` labels.
  - overflow390 22: all inside `div.sm-root` (the masthead).
- The HOLDINGS body has no 390 overflow (verifier).

## verify_holdings.cjs
- Final run: **72 of 72 PASS**, output in `design/screens/overhaul/holdings/v2_interaction_checks.json`.
- Two passes:
  - **Real payloads:** coherence gates, band/ribbon/two-tier headline, the 3 blocks as questions, the list scope line, 4 limit bars, heat bar, slots = `max_positions`, entries = caps, exit "in this state" plus "all states" adding the other leg, 2 closed drawers, kill list, blue law, words, visuals, fit, the empty-state key with 0 invented tiles, 3 sources with status from the file, `summary.message` kept, F&O line kept, the LAB link, the LAB › Retired holdings step, the TONIGHT v2 block-4 link, and at 390: 40 cells, no overflow, legible chart labels.
  - **Synthetic fixture:** served by `page.route` interception of `/data/positions_copilot.json`, with symbols FIXTUREA–D defined inside the script only. Checks: one tile per position with stop and price, sort order exit/trim/hold, Copy order only on quantity tiles and inside `[data-act="1"]`, exit word rust, hero counts, overlay opens, every position listed in the drawer, 390 checks.

## Tests
- `npx tsc --noEmit`:
  - 0 errors in `views/holdings` and in my `App.tsx` edit.
  - Final run: 8 errors, all in other executors' in-progress files (`views/command/CoachLanes.tsx`, `CommandV2.tsx`, `views/today/edge/MotherChild.tsx`, `views/tonight/TonightV2.tsx:210`; the last most likely from someone's `lib/tonight*.ts` change, since TonightV2 itself is untouched by me).
  - My earlier runs after my edits were exit 0.
- `npx vitest run src/views/holdings src/theme`: 3 files, 36 tests passed.
- Full `npx vitest run`: 56 files, 738 passed, 2 failed.
  - `src/views/lab/lab_provenance.test.ts`: the known baseline.
  - `src/views/today/todayV2.test.ts > dayType thresholds`: TODAY's file, not touched by me (another executor is mid-edit in `views/today`).

## Captures (`design/screens/overhaul/holdings/`)
- `v2_r0_{1600,1600_full,1600_half,390}.png` + `v2_r0_check.json` (before; v1 at `#holdings`, real data)
- `v2_r1_*`, `v2_r2_*` (after, real data)
- `v2_fixture_r1_{1600,390}.png`, `v2_fixture_r2_{1600,390}.png`: the **synthetic fixture** state, named separately, not real holdings
- Existing r10–r14 untouched. Checker raw rounds r15–r18 are mine.

## ASK LOCAL (payload needs)
1. `positions_copilot.json positions[].exit_policy` is emitted only as `positions[].decision.exit_policy` (`copilot.py:945`), but v1 `HoldingsBody` (`TonightView.tsx:191-194`) reads the top-level field. So v1 prints "Exit plan not built yet" for every real holding. v2 reads both places. Ask: either emit it top-level too, or confirm the nested place is the contract.
2. `positions[].size` and `positions[].entry_state` are never emitted by `copilot.py`. v1 shows "Sizing not built yet" for every holding and never shows the bought-in-X / now-Y line. Ask: emit the sizing block and the entry mood per position.
3. No per-mood data for holdings outcomes or account limits. Those lists print "all states (no per-mood data yet)".
4. No "first sale" level in the EXPANDING leg of `poly_default` (partial null). The tracks honestly show only "stop to buy at +2.5R" there. No ask; noted for the owner.

## Rule questions (display only, nothing changed)
- `copilot._exit_policy` keys the exit leg on the **router** (large-cap) state, which is EXPANDING tonight. But `decision_strip.state.effective_state` (small/mid, where the tool trades) is CHOPPY. So tonight a small-cap holding would get the sunny leg (original stop until +2.5R) rather than the bumpy leg (sell 1/3 at +1R or +5%, stop to buy). Block 3 prints this in words: "large caps sunny, the mood the exit rule reads". The owner should decide which state the exit leg reads.

## Not done / unverified
- No real holdings exist in the snapshot. The populated face is proven only on the synthetic fixture.
- `Unverified:` behaviour with 8 positions (the slot maximum). The fixture has 4. At 2 tiles per row, 8 tiles should still fit 1000 px, but this was not captured.
- Track labels that would collide are dropped from the face (the tile hover and the drawer keep them). On narrow tracks "best so far" or "hard stop" can drop.
- Copy order copies "SELL <qty> <SYM> NSE at the open" (or BUY for an add-back). The quantity is `decision.qty_action`. No price is added, because the decision carries none for a market-open order.
- Owner sign-off: not done (orchestrator gate pending).
- Shared masthead 11 px labels and 390 overflow: not mine to fix.
