# SatMaps visual redesign spec (2026-11-01)

**The goal.** He should be able to see each answer in 3 seconds: the trend, the edge cases, and whether an industry group is moving together.
**Who builds it.** Haiku builders. This file is the contract. Do not edit code until the owner approves this spec.
**Done when.** Every chart below has its listed done-test passing on a fresh `*_light.png` capture, and its classic view is still one toggle away.

**Sources read.** w15 captures + metrics; `web/src/views/**`, `web/src/components/{lieflat,visual,regime}`; `web/public/data/{setups,today_slice,cluster_radar,monitor,ep,ipo}.json` (session 2026-10-30); dataviz `references/` (choosing-a-form, marks-and-anatomy, interaction, anti-patterns; no `SKILL.md` exists at the bundled path); `web/package.json`.

**Markers.** `Likely:` = judged from code only (the :4173 preview refused navigation); every other verdict is from a capture or a certain code read.

---

## 0. Data defects found while specifying (fix before or with the redesign)

1. **The FLOW "prime coil zone" rule never fires.** These are certain, from the data and the code.
   - `setups.json → flowCohort[].rmv` is not RMV. It is the 20-day average daily range in % (`web/tools/build_setups.py:633`: `swing = Σ(h−l)/c /20`).
   - Its range is 1.3 to 10.6, while the zone rule is `rmv ≤ 25` (`FlowScreen.tsx:57`). So all 299 names pass the tightness half of the rule, and "lit" reduces to RS ≥ 85 alone. That is why the count is 113 = the count of RS ≥ 85.
   - The true RMV is `today_slice.json → rows[].rmv`. It runs 0 to 64, and tight means ≤ 15 (`tools/build_rts_metrics.py`: `RMV_TIGHT=15`, `RMV_ULTRA=10`).
   - On the true RMV, only 27 of the 113 "lit" names are RMV ≤ 25, and only 4 of the 299 are RMV ≤ 15.
   - **Fix:** rename the field to `adr20Pct`, and compute the coil from `rows[].rmv`.
2. **SETUPS "which setup types work" prints −1.0R for every type that has triggers.**
   - The median of a stop-heavy sample is the stop itself (`setupTypeEdge[].medianR15d`).
   - The bars cannot differ from each other. Only the win-rate column (3% to 26%) separates the types.
3. **The heat strip needs the share of members up per session, per group, for the last 20 sessions.**
   - It does not exist: `cluster_radar.history` carries only score, rank and state, and `today_slice` groups carry only `seq20` (the median return).
   - **Build `today_slice.groups.{industry,theme}[].up20: [date, upPct, n][]`.** See §3.2. Fallback until it exists: shade by the sign and size of `seq20`.
4. **SETUPS "after the trigger" draws 14 of the 129 resolved trades** (`since.rows` against `since.stats.n`). To draw all of them, build `setups.json → since.all: {s, t, trig, now, stopped}[]`.

## 1. Priority table: the charts that FAIL the 3-second test, ranked by how much they matter for daily decisions

| # | Chart | Why it fails today (anti-pattern) | Redesign in one line |
|---|---|---|---|
| 1 | FL1 FLOW coil scatter | Saturated band: 113 dots in the top 14% of the plot; labels collide; the zone rule never fires (§0.1); no group view | **Coil ladder:** one row per industry, members as ticks on a true-RMV tightness track, a co-movement bar, sorted by group rank |
| 2 | RD2 RADAR seismograph | Dot area on grey at low contrast; "together" is a frame, not a visual | **Heat strip (§3.2):** group × 20 sessions, cell = % of members up, ink underline marks runs where the group moved together |
| 3 | TD3 TODAY top themes | Tick-row length encodes group size, so 3/6 and 18/53 cannot be compared; 20px barcode unreadable | Share-up bar on one 0–100 scale, plus the heat strip row |
| 4 | MP2 MAP treemap | Colour is a money-weighted average, so one stock can paint a sector; truncated labels ("IT - S…") | Keep the treemap; add a breadth underline per tile, a one-stock hatch and a label-fit rule |
| 5 | IP1 IPO jitter strip | The 5 near-buy names are rings, not labels; "IPO price" text overprints the dots | Emphasis strip: grey field, the 5 near-buy names in ink with labels |
| 6 | SU3 setup edge bars | Six identical −1.0R bars (§0.2) | Win-rate dot plot with n, low samples hatched |
| 7 | TD2 TODAY emerging cards | Six near-identical mini gauges, one value each | Card with a 10-session heat strip and "k of n up" |
| 8 | RD3 RADAR lifecycle board | A number in every cell; only 6 sampled columns | Heat strip shaded by rank, numbers only in the hover card and at the row end |
| 9 | MP4 MAP "which sectors lead" | 1D, 1M and 3M told apart only by dot fill and size | Three small-multiple diverging bars sharing one row order |
| 10 | MK11 MARKET sector breadth | Area encoding of a % reads poorly | Heat strip (§3.2), cell = % above the 50-day average |
| 11 | SU4 after-trigger lines | Only 14 of 129 trades; one +11.7R trade sets the scale | Outcome strip of all 129, plus a median path with a 10–90 band |
| 12 | TD4 TODAY regime rail | Five mini-visuals that duplicate MARKET | Stat tile, phase stepper and one meter |
| 13 | SU7 setup × theme matrix | `Likely:` the columns are theme ranks, so the names are visible only on hover | Transposed: named theme rows × setup-type columns |
| 14 | MK5–10 MARKET LAB panels | Dual axis on the 4% panel; blue used for non-ready series | One axis each; ink and grey only |
| 15 | FL2 FLOW "closest to a coil" list | Its bar is the ADR, not the coil; it mixes strengths | Folded into the ladder's ranked side list (§3.1) |

**Count.** 73 visuals: 22 FAIL (4 of them `Likely:`: RD5, SU7, SU8, SU9) and 51 PASS.

---

## 2. Per-chart blocks

**Block format.** Now · Q · 3s verdict · Edge · Group · Redesign · Data (missing fields marked **[BUILD]**) · 7b Motion (M1–M6, §3.6) · Done-test. PASS blocks are compressed; "Keep" means no change beyond the motion layer and listed fixes.

### FLOW

#### FL1 · The coil scatter becomes the Coil ladder (FAIL). This is the lead redesign.

1. **Now.** A 299-dot scatter: x = "daily swing" (actually ADR%, 8% to 2%), y = RS 0–100, with a dashed "prime coil zone" box. 113 dots are packed into the top band, with 12 candidate labels.
2. **Q.** Which strong stocks are coiling tight right now, and is their whole industry coiling with them (a group setup) or is it a lone name?
3. **3s: FAIL.**
   - Saturated band: 113 of 299 dots sit in y 85–100, which is 14% of the plot height.
   - "A number on every data point" in spirit: the labels collide (`PCJEWELLER`/`BLUSPRING` overprint, `LOTUSDEV` over `MOBIKWIK`).
   - A cluster of dots has no action attached. The x field is wrong (§0.1), so "tight" carries no meaning.
   - No group encoding at all. The industry filter is a dropdown, not a visual.
4. **Edge.** No. The tightest names (true RMV ≤ 10: `MANOMAY` 5.0, `HERITGFOOD` 8.2, `KARURVYSYA` 8.7 among liquid names) are not singled out. The labels go to the top `alphaRank`, not to the tightest names.
5. **Group.** No.
6. **Redesign: the Coil ladder.**
   - **Population.**
     - Start from `today_slice.rows` (2,617 names), not the 299-name cohort.
     - Liquidity floor: a toolbar toggle, `₹3 Cr` (the plan gate, the default) or `₹5 Cr` (`setups.rules.liqCr`).
     - Strong = `rs63Pctile ≥ 80`, with a toolbar step of 70 / 80 / 85.
     - Coil state from the true RMV: **ULTRA ≤ 10, TIGHT ≤ 15, NEAR 15–25, LOOSE > 25**.
     - Today at ₹3 Cr and RS ≥ 80: 80 strong names have RMV ≤ 25, 12 of them are ≤ 15, and 11 industries have 3 or more such names.
   - **Rows.**
     - One row per industry (a segmented toggle switches to sub-industry) that has **≥ N strong members with RMV ≤ 25**. N defaults to 3; the toggle offers 2.
     - All other qualifying names fold into a final **"On their own"** row. Today that is 27 names; it is the edge-case lane.
   - **Row anatomy, left to right.**
     - **Name column, 180px.** The group name, then muted `k strong · N stocks`.
     - **Tightness track, 420px.**
       - x = RMV on a reversed scale, 50 → 0, so tight is on the right. One axis is shared by every row.
       - Background washes: `--sunken` for 0–15 (TIGHT) and a darker `--grey-2` for 0–10 (ULTRA). The axis caption reads "← loose · tight →".
       - **Members are vertical ticks**, 2px wide and 14px tall, with a 2px surface gap.
       - Colour job (colour last): ink for TIGHT or ULTRA, `--grey-4` for NEAR or LOOSE, and **`--signal` blue only for a Ready name** (tier `STRICT_READY`).
       - Ticks closer than 3px are nudged deterministically, at most 3px, so 12 TIGHT ticks never become one block.
     - **Co-movement block, 220px.**
       - **"Coiling" bar** = TIGHT-or-ULTRA members ÷ strong members, on a 0–100 track, with `k/n` printed at the tip.
       - **"Up today" bar** = `win.1D.upPct` of the whole group.
       - **10-session heat strip** (§3.2, compact variant).
       - Glyph `◆` when both bars are ≥ 50%. That means "the group is coiling together"; it replaces the old "lit".
   - **Sort.** By group strength, `rankTrajectory[-1]` (1 = strongest). Alternative sorts: by "coiling share" or by "most up today". Re-sorting animates (M5).
   - **Direct labels, ≤ 10 per screen, in this order.**
     1. Every Ready name, at most 3.
     2. The 4 lowest-RMV strong names.
     3. The 3 highest-RS names with RMV ≤ 15.
     - Duplicates are removed and the list is capped at 10.
     - **One extra label per row:** the row's tightest member.
     - Labels sit above the tick, with a 1px leader when nudged. A label that cannot fit within 24px of its tick moves to the hover card.
   - **Right rail: a ranked bar list (§3.1), "Tightest strong names".** The top 12 by RMV ascending. The bar = RMV on the same reversed scale, the end text gives RS and the group, Ready rows are blue. This replaces FL2.
   - **Hover card (§3.5)**, from a tick or a list row:
     - name, group, RS, RMV with its state word ("tight, 2nd-tightest in Textiles");
     - days in the tight state (from the `structure.json` fired-detector shape word, e.g. "3 weeks tight");
     - the distance to the pivot (`flowCohort.distToPivotPct`, where present);
     - the 20-session close sparkline (`candles/<SYM>.json`, fetched lazily);
     - the plain sentence "Tight base in a group that is also coiling" or "Tight, but alone in its group".
   - **Classic toggle** (§3.4) keeps the 299-dot scatter. Two required fixes:
     - x is relabelled "average daily range (%)", because the classic must not lie.
     - The dashed zone becomes RS ≥ 85 with true RMV ≤ 25, joined from `today_slice`. Its count then reads 27, not 113.

```
COIL LADDER · 11 industries with 3+ strong, tight names   [industry|sub-ind] [₹3Cr|₹5Cr] [RS 80▾]   NEW|classic
                         ← loose        RMV        tight →   COILING   UP TODAY   LAST 10
Pharma & Biotech  10·131 |   ·  ·| · ·     |▓▓▓▌ ▌ ▌     |  ███░ 7/50  ██░ 35%  ▒░▒▒█▒░▒█▒
Industrial Prod.  19·215 |  ·  · ·|  · ·   |▓▌▌▓▌▌ ▌ ▌   |  ██░░ 25/60 █░░ 20%  ░░▒░▒░░▒▒░
Textiles & App.   14·145 | ·   · ·|   ·    |▓▌ ▌ ▌▌MANOMAY| ██░░ 8/31  █░░ 26%  ░▒░▒▒░▒░▒░  ◆?
 ...
On their own      27     | names alone in their group: ticks, labels on hover
                         50        25    15  10  0          (bars 0–100 % · strip shades % of members up)
```

7. **Data.**
   - `today_slice.json → rows[].{s, ind, sub, rs63Pctile, rmv, adtvCr, plan.gate}`;
   - `groups.industry[].{name, count, rankTrajectory, win.1D.upPct, members}`;
   - `groups.industry[].up20` **[BUILD]**, with `seq20` as the fallback;
   - `setups.json → flowCohort[].{s, tier, distToPivotPct}`;
   - `structure.json → stocks[].fired`;
   - `candles/<SYM>.json`.
   - Rename `flowCohort.rmv` → `adr20Pct` **[BUILD]**.

7b. **Motion.**
- M1 on ticks.
- M2: hover a row name and the row's ticks thicken to 3px. A thin convex hull (a 1px ink rectangle spanning the min to max RMV of the TIGHT members) draws in 160 ms, and the matching right-rail rows light up.
- M3: a 3× fisheye on the 0–15 band of the hovered row spreads crowded ticks, and the labels re-float.
- M4 hover card.
- M5: FLIP re-sort, a classic ↔ ladder morph (the dots fly to their ticks over 400 ms), and a 10-session scrub that replays the strip and the bars.

8. **Done.**
   - The screenshot shows ≤ 12 group rows plus "On their own".
   - No overlapping labels, and ≤ 10 direct labels plus one per row.
   - The tightness axis reads RMV with the tight side on the right.
   - Every row shows the two bars with `k/n` and a heat strip.
   - Blue appears only on Ready ticks.
   - The classic toggle shows the scatter with x labelled "average daily range" and a zone count of 27.

#### FL2 · "Closest to a coil, any strength" list (FAIL)

1. **Now.** The top 16 names: RS, a bar for ADR% and the tier word.
2. **Q.** Which single names are tightest?
3. **3s: FAIL.** The bar encodes ADR, not tightness. "Any strength" mixes RS 0 (`BANSALWIRE`) with RS 99.
4. **Edge.** Partial.
5. **Group.** No.
6. **Redesign.** Becomes the ladder's right rail (see FL1). Classic keeps the old list.
7. **Data.** As FL1.
7b. **Motion.** M1, M2 (a row lights its tick on the ladder), M5 FLIP.
8. **Done.** The rail bars share the ladder's RMV axis, and no RS < 80 name appears.

### RADAR

#### RD2 · Seismograph becomes a heat strip (FAIL)

1. **Now.** F10 dot heat: 15 groups × 30 sessions, dot area = unusual score. The `MOVING TOGETHER` chip appears on 2 rows.
2. **Q.** Which groups are moving together now, and since when?
3. **3s: FAIL.**
   - Area encoding of a score on low-contrast grey.
   - "Together" is a chip plus a frame, not something he can see in the data.
   - Rows are sorted by today's rank, so a run that is just starting does not stand out.
4. **Edge.** The biggest spike has a dashed ring (IT, 13 Oct) but no label on the cell.
5. **Group.** Weak.
6. **Redesign.** The heat strip (§3.2):
   - rows = the top 15 groups in the current lens;
   - cells = % of members up for the last 20 sessions;
   - the unusual score as an overlay dot, drawn only when the score is ≥ 2 (a 4px ink dot in the cell, the biggest one ringed and labelled with its date);
   - ink underline on together runs;
   - sort by "together in the last 5 sessions" (mean up-share), with "rank" as the alternative.
   - Classic keeps F10.
```
                 1 Oct ............................ 30 Oct  today  run
Power Gen.       ░░▒▒░░▒▓▓▒░░▒▒░▒▓█▓█   62%   ▁▁▁ 3d
2/3 Wheelers     ░▒▒░▒▒░░▒▓▓▓█▓▒▒▓██▓   71%   ▁▁▁▁ 4d   • 13 Oct spike
```
7. **Data.**
   - `cluster_radar.json → history.{dates, groups[id].score}`, `lenses.<lens>.groups[].{members, state, metrics.pctUp, metrics.coordination}`;
   - `up20` **[BUILD]**. This lens needs it keyed by `cluster_radar` ids; otherwise compute it from `today_slice.rows` members.
7b. **Motion.**
- M2: hover a row and the same group lights up on the lifecycle board, the treemap and the tells (linked brushing).
- M4: hovering a cell gives date, k/n up, median return and the top 2 movers.
- M5: a scrub slider "replay 20 sessions" fills the cells left to right at 60 ms per column.
8. **Done.** Cells are colour blocks with no dots except the spikes, the together underlines are visible, and the sort label is shown.

#### RD3 · Lifecycle board (FAIL)

1. **Now.** G21 rank strip: groups grouped by state × 6 sampled sessions, with the rank printed in every cell.
2. **Q.** Is the group rising or losing steam?
3. **3s: FAIL.** "A number on every data point" (6 × 15 numbers). Sampling every 5th session hides the turn.
4. **Edge.** Arrow deltas only.
5. **Group.** n/a (this chart is about one group's rank).
6. **Redesign.**
   - Keep the state sections.
   - Each row becomes a 20-cell rank heat strip: shade = rank quintile, ink = top 10%.
   - No numbers in the cells. Only the end text, `#1 ▲22`.
   - Classic keeps G21.
7. **Data.** `history.groups[id].rank`.
7b. **Motion.** M2 linked brushing with RD2, M4, M5 scrub synced with RD2.
8. **Done.** No digits inside the cells. Every row ends in `#rank ▲/▼n`.

#### RD1 · Theme tells (PASS)
- **Now / Q.** Badges, a 4-dot exit-sign row and plain advice. Q: act, hold or exit on a theme?
- **3s: PASS.** Word plus glyph plus colour.
- **Edge.** The badges are the edge flags.
- **Group.** The badges are group-level.
- **Redesign.** Keep. Add a 10-cell heat strip after the name.
- **Data.** `theme_tells.json`, `up20` **[BUILD]**.
- **7b.** M2, M4.
- **Done.** Every tell row has a strip.

#### RD4 · RRG (`Likely:` PASS)
- **Now.** 8 groups with 5-point tails in 4 quadrants (`cluster_radar.rrg`). Q: who is leading or improving?
- **3s.** Likely PASS at 8 tails.
- **Edge.** Label only the tail heads in Leading or Improving, at most 6. The rest are grey-4, labelled on hover.
- **Group.** Group-level by design.
- **Redesign.** Emphasis only; the form is owner-protected.
- **Data.** `rrg[].{name, ratio, momentum, tail}`.
- **7b.** M1 (hover a tail: it inks and the others dim to 30%), M5 (the tail draws its 5 steps over 400 ms on demand).
- **Done.** ≤ 6 labels and no overlapping labels.

#### RD5 · Unusual-activity treemap (`Likely:` FAIL)
- **Now.** Area = traded value, ink lightness = unusual score, 40 sub-industries. Q: where is unusual money today?
- **3s.** Likely FAIL: names are truncated by `w/6.8`, and the lightness ramp has no legend.
- **Edge.** The title names the top one only.
- **Group.** No.
- **Redesign.**
  - Label fit (§3.3 rule L): name only if the tile is ≥ 90×36px; otherwise hover.
  - The top 5 by score get an ink frame and their value.
  - Add a 5-step ramp legend.
  - Breadth underline as in MP2.
- **Data.** `lenses.sub.groups[].{score, members}`, `today_slice.rows[].adtvCr`.
- **7b.** M1, M2, M4.
- **Done.** No truncated label with "…" and a legend is present.

#### RD6 · Group detail (big-buyer ticks and excess bars) (PASS)
- **Now.** Tick inline k/n big buyers, k/n big sellers, and 1d–20d excess bars. Q: who is behind the move?
- **3s: PASS** (hatched means behind, solid means ahead).
- **Edge.** The leaders are listed.
- **Group.** The k/n is the co-movement number.
- **Redesign.** Keep. Add a 20-cell strip.
- **Data.** `metrics.{accBreadth, distBreadth, excess}`.
- **7b.** M4, M5 (the bars grow from 0 over 240 ms on selection change).
- **Done.** The strip sits under the title.

### TODAY

#### TD3 · Top 6 themes rows (FAIL)

1. **Now.** Rank, name, return, tick-row "18/53", a 20-session barcode lollipop and a state stamp.
2. **Q.** Which themes moved, and was the move broad (together) or narrow?
3. **3s: FAIL.**
   - The tick-row length equals the member count, so 46/128 looks huge and 3/6 looks tiny, although 3/6 is the broader move (50% against 36%). Length is encoding n, not breadth.
   - The barcode is 20px tall and unreadable.
4. **Edge.** Missing the "one-stock move" flag. It exists in the MAP data as `pi.one`.
5. **Group.** This is the core question, and it is not answered.
6. **Redesign.**
   - The breadth column becomes a **share bar on a fixed 0–100 track** (8px, ink fill), with `k/n` at the tip. Groups under 5 members are hatched and labelled "few".
   - The barcode is replaced by a **20-cell heat strip** (§3.2).
   - Add a "one stock" chip when one member made ≥ 60% of the gain.
   - Sort stays by strength.
   - Classic keeps the tick rows and barcode.
```
#1 Computers - Software   53  +1.64%  ███████░░░░░░  34% 18/53  ░▒▒░▒▒▓▒░▒▒▓▓▒░▒▓▓▒▓  STEADY
#2 Shipping                6  +0.75%  ██████░░░░░░░  50%  3/6   ▒░░▒▒░░▒▒▒░▒▓▒░▒▒▓▒▓  STEADY  one stock
```
7. **Data.** `today_slice.groups.theme[].{win[p].up, win[p].n, seq20tw, state, count}`, `up20` **[BUILD]**, MAP `edge.json` phase `one` (verify the key against `PhaseInfo.one`).
7b. **Motion.** M2 (hover a row and its members light up in the Emerging cards and the rail), M4 (hover card with the top 3 members and their 1D moves), M5 FLIP on the period switch 1D → 1M.
8. **Done.** The bars share one scale, so 3/6 is visibly longer than 18/53. Strips are present. No barcode lollipops.

#### TD2 · Emerging cards (FAIL)
1. **Now.** 6 cards: theme name, a reactor half-dial for the busiest stock, its name, and "climbed n places".
2. **Q.** Which themes just started moving?
3. **3s: FAIL.** Six near-identical dials, each a gauge for one value ("a one-bar chart"). The dial shows one stock, not the theme.
4. **Edge.** The busiest stock is named. Good.
5. **Group.** No.
6. **Redesign.** The dial is replaced by a **10-cell strip plus "k of n up today"**. The climb stays as text (`▲44 places`). Classic keeps the dials.
7. **Data.** `groups.theme[].{reactorTop, surgeShare, win.1D}`, `up20` **[BUILD]**.
7b. **Motion.** M1 (the card lifts, `--shadow-overlay`, 160 ms), M2 (lights its row in TD3 when present).
8. **Done.** No dials. Every card has a strip and k/n.

#### TD4 · Regime clock rail (FAIL)
1. **Now.** The phase ticks, a third copy of the tick gauge, a 3-day index dumbbell, the index vs 50-day beads, and a 40-trade spark.
2. **Q.** How much risk should I take today?
3. **3s: FAIL.** Clutter: five micro-visuals, three of them repeating MARKET.
4. **Edge.** n/a.
5. **Group.** n/a.
6. **Redesign.**
   - A stat tile, `RECOVERING · day 4`;
   - the phase stepper (the shared PhaseTicks, see CM1);
   - **one meter**: the 3-day index against the flush line (−1.21 vs −2.46, with "short of the line");
   - the 40-trade line moves to LAB. Classic keeps the rail.
7. **Data.** `today_slice.statRow`, `useRegimeEngine()`.
7b. **Motion.** M4 on the meter.
8. **Done.** ≤ 3 visuals in the rail, and no tick gauge.

#### TD1 · Stat row (PASS)
- Regime stamp, risers − fallers, % above the 50-day, open trades, Nifty 500. Q: what is the weather?
- PASS (KPI row). Keep. Data: `statRow`. 7b: M4.
- Done: values are unchanged.

### MAP

#### MP2 · Nested treemap (FAIL, the form is kept)
1. **Now.** Area = 20-day traded value, colour = money-weighted return (one of 7 colour modes), sector → industry tiles.
2. **Q.** Where did money go today, and did the whole group go, or one stock?
3. **3s: FAIL** on the group question and the labels.
   - A money-weighted colour lets one heavyweight paint the tile.
   - Labels are cut ("Auto Co…", "IT - S…", "Ce…").
   - 7 colour modes on one toolbar.
4. **Edge.** Partial: the arrows and values only.
5. **Group.** No.
6. **Redesign.** The treemap stays (owner rule: never regress the treemap).
   - (a) **Breadth underline.** A 4px bar along each tile's bottom edge: ink fill = % of members up in the period, on a sunken track. A group that moved together shows a full underline.
   - (b) **One-stock hatch** (`--tex-hatch`) on any tile where `pi.one` holds.
   - (c) **Label rule L (§3.3).** Name only if it fits within the tile with 6px padding; no "…" truncation; otherwise hover.
   - (d) Value labels on the 8 largest |return| × area tiles only.
   - (e) The colour modes fold to 3 visible buttons (Return, vs Nifty 500, Unusual) plus a "more" menu.
   - Classic = the current treemap.
7. **Data.** `today_slice.rows[].{ind, sector, ret}` (client-side up-share per tile), `edge.json` phase `one`.
7b. **Motion.**
- M1 (the hovered tile raises with an ink ring, siblings dim to 30%).
- M2: hovering a sector header outlines its child tiles and lights the matching row in MP4.
- M5: the period switch tweens the colour over 300 ms; drill-down zoom over 400 ms ease-out (`motion` layout).
8. **Done.** Every labelled tile shows its full name. Every tile has an underline. At least one hatch appears when `one` exists.

#### MP4 · "Which sectors lead?" (FAIL)
1. **Now.** 12 sectors × 3 dots (1D, 1M, 3M) on one % axis, told apart by fill and size.
2. **Q.** Which sectors lead now, and is it fresh?
3. **3s: FAIL.** Three series identified only by subtle fill and size differences, with no direct labels.
4. **Edge.** n/a.
5. **Group.** Sector level.
6. **Redesign.** Small multiples (§3.4): three narrow diverging-bar panels **1D | 1M | 3M** sharing the row order (sorted by 1M). Up and down colours are used only as the bar fill. The value sits at the bar tip in a text token. Classic keeps the dots.
```
                1D        1M         3M
Info Tech      ▕█ +0.7  ▕████ +4.1  ▕██ +2.0
Financials    █▏ −0.9   ▕█ +1.2    █▏ −1.5
```
7. **Data.** The MAP `tree[].ret.{1D,1M,3M}`.
7b. **Motion.** M1 (hover a row: the same row inks in all 3 panels), M2 (lights the sector in MP2).
8. **Done.** 3 panel headers, one shared row order, and no dot legend.

#### MP1 · KPI strip (PASS)
- Six tiles. Q: the market today. PASS. Keep. Data: `statRow`. 7b: M4.
- Done: unchanged.

#### MP3 · "What changed this week" list (PASS)
- NEW ▲19 / LOST ▼30 lists. Q: who entered or left the lead?
- PASS (a table form, with more than 7 classes). Keep. Add a 10-cell strip on hover only (M4).
- Data: `edge.json` phase.
- Done: unchanged.

#### MP5 · Rank-climb dumbbells (`Likely:` PASS)
- The top 8 climbers over 20 sessions. Q: which groups are climbing?
- Likely PASS (emphasis on the hero). Keep.
- Data: `edge.{industries, themes}[].rank`.
- 7b: M1, M2, M5 (the dumbbell bar grows from → to over 300 ms on the industries ↔ sub-industries switch).
- Done: ≤ 8 rows, all labelled.

#### MP6 · Value table (PASS)
- Sortable table. PASS. Keep. 7b: M5 FLIP on sort.
- Done: rows animate on sort and stay instant under reduced motion.

### MARKET

#### MK11 · Sector breadth dot heat (LAB) (FAIL)
1. **Now.** About 20 sectors × 30 sessions, dot area = % above the 50-day average.
2. **Q.** Is the uptrend broadening across sectors?
3. **3s: FAIL.** Area encoding of a percentage. Unsorted, so a broadening cannot be seen at a glance.
4. **Edge.** End values only.
5. **Group.** Sector level, yes, once it is encoded well.
6. **Redesign.** The heat strip (§3.2, value = % above the 50-day average, the sequential ink ramp, not diverging). Sorted by change over the last 10 sessions. Ink underline where ≥ 50% for 3 or more sessions. Classic keeps F10.
7. **Data.** `monitor.json → secHeat.{d, rows[].v}`.
7b. **Motion.** M2, M4, M5 scrub.
8. **Done.** Colour cells, a sort label and ≥ 50 underlines.

#### MK12 · Themes with 4% movers (LAB) (PASS)
- F5 tick rows, one tick = one stock, with names at the row end. Q: where are the big movers clustering?
- PASS (a count is an honest tick queue; the names are labelled).
- Keep. Add `k of N` (share) after the count.
- Data: `monitor.json → clusters`.
- 7b: M2, M4.
- Done: the share is shown.

#### MK5–MK10 · Six LAB breadth panels (FAIL)
1. **Now.** ECharts panels:
   - MK5 advancers vs decliners with the 10-day net;
   - MK6 4% up vs down with the 10-day ratio on a **second y-axis**;
   - MK7 % above the 20/50/200-day average (blue, ink and amber);
   - MK8 highs vs lows;
   - MK9 trend template %;
   - MK10 25% quarter up vs down (blue vs pink).
2. **Q.** Is breadth improving?
3. **3s: FAIL.**
   - MK6 has a dual axis.
   - MK7 and MK10 put blue on non-ready series, which breaks the identity rule.
   - MK5, MK8 and MK9 PASS.
4. **Edge.** The annotations exist.
5. **Group.** n/a.
6. **Redesign.**
   - MK6: the ratio moves to its own 40px panel under the bars (small multiple, one axis each).
   - All series use ink, grey-4 and the up/down colours only.
   - Keep the bands.
   - Classic = the current options.
7. **Data.** `monitor.json → hist`.
7b. **Motion.** The ECharts axis-pointer crosshair is shared across the panels (the existing group `mk`). M4.
8. **Done.** No chart with two y-axes, and no blue line on MARKET.

#### MK1 · Tick gauge 23 in 100 (PASS)
- Q: how strong is the market? PASS (the hero figure plus zones).
- Keep. This is the one copy; TODAY's copy is removed (TD4).
- Data: `regime.breadthPct`. 7b: M4.
- Done: one gauge in the app outside TONIGHT.

#### MK2 · Barcode lollipop, 60 sessions (PASS)
- Q: are more sessions up than down lately? PASS.
- Keep. Add a 10-session average hairline (ink, 2px) so the trend reads.
- Data: `monitor.json → table/hist`. 7b: M1 crosshair, M4.
- Done: an average line is present.

#### MK3 · Regime stamp + phase ticks (PASS)
- See CM1.

#### MK4 · Nifty 500 vs Smallcap 250 (PASS)
- One rebased axis, direct end labels, events by shape. Q: is the index trending?
- PASS. Keep. Data: `hist.{n500, sc250, events}`.
- 7b: M1 crosshair, M5 range switch tween over 300 ms.
- Done: one y-axis and two end labels.

### TONIGHT

#### TN1 · Breadth tick bar 23 / 40 / 60 (PASS)
- Q: weather? PASS. Keep. 7b: M4.
- Done: unchanged.

#### TN2 · Phase stepper (PASS)
- See CM1.

#### TN3 · Last 10 sessions ticks (PASS)
- Tall = sell-off. Q: how far are we from the flush? PASS. Keep.
- Add a date on hover (M4).
- Done: unchanged.

### COMMAND

#### CM1 · PhaseTicks / regime band, the shared component across 5 screens (PASS)
- Q: which phase, and what day? PASS (the stepper with the current state inked).
- Keep, as ONE component. Data: `useRegimeEngine`. 7b: M4.
- Done: identical on TONIGHT, MARKET, TODAY, COMMAND and MAP.

#### CM2 · Unusual buying flag meter, 10 boxes (PASS)
- Q: how many tells fired? PASS (a counted meter).
- Edge: the jumped names are already ink-flagged.
- Group: add the group name in muted text.
- Keep. Data: `presence.json → rows`. 7b: M1, M4 (lists the fired flags in words).
- Done: group name visible.

#### CM3 · Strong stocks that dipped: RowSpark + PlanRuler (PASS)
- Q: is the dip holding, and where are stop, entry and target? PASS.
- Keep. 7b: M4 (the spark expands to a 20-session card, with the glyph meanings in words).
- Done: unchanged.

#### CM4 · Other setups, PlanRuler (PASS)
- Keep. 7b: M4.

#### CM5 · Groups card (FAIL)
1. **Now.** 4 groups: a state chip, a tick-inline count (0/12, 3/32) and a leader name.
2. **Q.** Which group should I watch tonight?
3. **3s: FAIL.** The tick-inline length again encodes n.
4. **Edge.** The leader is named.
5. **Group.** Weak.
6. **Redesign.** A share bar on a fixed 0–100 track (as TD3) plus a 10-cell strip. Classic = the tick rows.
7. **Data.** `cluster_radar` groups, `up20` **[BUILD]**.
7b. **Motion.** M2 (opens the RADAR row on click; the hover lights the member names in the CM2 list).
8. **Done.** Bars on one scale, and strips present.

### EP

#### EP1 · Dot waffle, 80 jumps (PASS)
- Holding 8 / Pulled back 26 / Gave it back 46. Q: is the jump edge working lately?
- PASS (a count you can see).
- Edge: an example name per class.
- Group: add an industry facet toggle (small multiples by the top 6 industries; `Industrial Products` 14, `Electrical Equipment` 9).
- Data: `ep.json → recent[].{state, ind}`.
- 7b: M1 (hover a dot: same-industry dots ring, M2), M4.
- Done: the facet toggle works.

#### EP2 · Dumbbell queue, gap vs no gap (PASS)
- Q: what usually happens after a jump? PASS.
- Keep. Data: `ep.json → study`. 7b: M5 (the beads count in over 300 ms on first view only).
- Done: unchanged.

#### EP3 · Jumpers list HoldBar (PASS)
- Bar = price against the jump-day range. Q: still holding? PASS.
- Keep. 7b: M4 with the 20-session spark from `ep_series/<SYM>.json`.

#### EP4 · Worth-watching list (PASS)
- A table. Keep. 7b: M5 FLIP on filter.

### IPO

#### IP1 · Jitter strip, 126 IPOs (FAIL)
1. **Now.** Rows Resting / Rising / Falling, x = % vs the IPO price (−50% to +200%). Rings mark near-buy and SEBI unlock.
2. **Q.** Which recent IPOs are near a buy point?
3. **3s: FAIL.**
   - The 5 near-buy names are only ink rings among 126 dots, with no labels.
   - The "IPO price" caption overprints the dots.
   - A long +200% tail compresses the −30% to +50% core.
4. **Edge.** No.
5. **Group.** n/a.
6. **Redesign.** The emphasis strip (§3.3):
   - all dots `--grey-3`, r = 3;
   - the near-buy names (`v ∈ {WAIT, EDGE}` with `dist ≤ 5`) in ink, r = 5, **direct-labelled**, ≤ 8;
   - a **signed-log x** (`sign·log1p(|x|/10)`) to un-crowd the core;
   - the caption moves above the axis;
   - Classic = the linear strip.
7. **Data.** `ipo.json → items[].{s, retI, shape, v, dist, sme}`.
7b. **Motion.** M1, M3 (a fisheye over the −20% to +60% core on hover), M4 (a hover card with the base shape and a sparkline from `ipo_series`).
8. **Done.** 5 labelled ink dots, no text over the dots, and a log-axis caption.

#### IP2 · IPO board range bars (PASS)
- Line = IPO price, bar = first day, dot = today. PASS. Keep. 7b: M4.

#### IP3 · "Within 5% of the buy point" progress bars (PASS)
- PASS (a ranked bar list). Keep. 7b: M5 FLIP.

#### IP4 · LAB: cohort, distance, funnel, shape tree (`Likely:` PASS)
- `IpoScreen.tsx:170-173`. Keep.
- Funnel and cohort: verify no blue fills. 7b: M4.

### SETUPS

#### SU3 · Which setup types work (FAIL)
1. **Now.** 12 diverging bars of the median 15-session R. Six types read −1.0R, six read "–".
2. **Q.** Which setup type is paying in this market?
3. **3s: FAIL.** "A one-bar bar chart" six times: identical bars carry no information (§0.2).
4. **Edge.** No.
5. **Group.** n/a.
6. **Redesign.** A dot plot of the **win rate (% reaching +1R)** on a 0–100 axis, with n printed. Types with n < 10 are hatched and labelled "too few". Add a second panel, mean R **[BUILD `meanR15d`]**, on one shared row order. Sorted by win rate. Classic = the bars.
7. **Data.** `setupTypeEdge[].{name, winRate1R, triggeredCount, status}`.
7b. **Motion.** M1, M4 (lists the trigger names), M5 FLIP on sort.
8. **Done.** The dots differ in position, n is visible, and no −1.0R column remains.

#### SU4 · After the trigger, step lines (FAIL)
1. **Now.** 14 step lines; the top one is a single +11.7R trade.
2. **Q.** Do triggers pay in this market?
3. **3s: FAIL.** One outlier sets the scale. 14 of 129 is a hidden sample.
4. **Edge.** It labels the outlier, not the typical trade.
5. **Group.** n/a.
6. **Redesign.**
   - (a) An **outcome strip** of all 129: jittered dots on an R axis, stopped trades at −1 in pink-tint.
   - (b) A median path in ink with a 10–90 band (wash 10%).
   - (c) The 3 best and 3 worst direct-labelled.
   - Classic = the lines.
7. **Data.** `since.stats`, `since.all` **[BUILD]**.
7b. **Motion.** M1, M4, M5.
8. **Done.** The caption reads "129 trades". The median line is present.

#### SU7 · Setup type × theme matrix (`Likely:` FAIL)
- **Now.** An ECharts heatmap: columns = theme rank, cell = weight share. **Unverified render.**
- **Q.** Where do setups cluster by theme?
- **Redesign.**
  - Rows = the top 15 named themes; columns = ≤ 8 setup types.
  - Cell = count, ink ramp, numbers in the hover card only.
  - Classic = the current matrix.
- **Data.** `setups.json → matrix`.
- **7b.** M2 (hover a row: those names light up on the SU5 cards).
- **Done.** Theme names readable on the axis.

#### SU1 / SU2 · Hero tiles and gate tiles (PASS)
- Stat tiles with mini meters. Keep. 7b: M4.

#### SU5 · Focus cards (`Likely:` PASS)
- Keep. 7b: M1.

#### SU6 · Leaders by theme, 4 lists (`Likely:` PASS)
- Group: yes, by theme. Keep. 7b: M2 across the 4 lists.

#### SU8 / SU9 · Distance to the trigger, and risk vs room (`Likely:` FAIL on edge labels)
- Apply the emphasis scatter (§3.3): label the armed names only, ≤ 10, everything else grey.
- 7b: M1, M3, M4.
- Done: ≤ 10 labels.

#### SU10 / SU11 · Funnel and skip reasons (`Likely:` PASS)
- Ranked bars. Keep. 7b: M4.

### HOLDINGS

#### HD1 · Position rulers (PASS, empty today)
- `positions_copilot.json` has 0 positions. When filled: the PlanRuler per position plus a 20-session spark.
- Q: hold, trim or exit? Keep the empty state.
- Done: the empty state stays honest.

### LAB

#### LB1 / LB2 / LB6 · Maturity ladder, studies, feature registry (PASS)
- Tables, because more than 7 classes carry meaning. Keep. 7b: M5 FLIP on sort.

#### LB3 · Live ledger dumbbells (PASS)
- Q: is the edge working? PASS. Keep. 7b: M4.

#### LB4 · Strike-window brake line (PASS)
- Keep. 7b: M1 crosshair.

#### LB5 · Pullback map F8 (`Likely:` PASS)
- Up to 20 dots, labelled. Keep. 7b: M3.

### Stock card (`EdgeStockDrawer`) and theme drawer

#### SC1 · Candles, entry zone and levels (PASS)
- The zone is the one blue band. Q: where do I buy, and where is the stop?
- Keep. 7b: M1 crosshair, M4.

#### SC2 · Volume footprint bars and strip (PASS)
- Keep. 7b: M4 (says in words what the big players did).

#### SC3 · RS line (PASS)
- Keep.

#### SC4 · KPI sparks (PASS)
- Keep.

#### SC5 · Peers scatter, RS × trend intensity within the industry (FAIL)
1. **Now.** All peers as dots. The picked labels collide (`spreadLabels`).
2. **Q.** Is this stock leading its group, and is the group with it?
3. **3s: FAIL.** A dense scatter for a large industry (Industrial Products has 215 members).
4. **Edge.** Partial.
5. **Group.** This is the place for it.
6. **Redesign.**
   - The emphasis scatter (§3.3): the stock in ink and labelled; same sub-industry peers in grey-5; the rest grey-3.
   - A **rank axis** for RS (percentile is already a rank).
   - Add a line "k of n peers above the 50-day average".
   - Classic = the current scatter.
7. **Data.** `today_slice.rows[].{ind, sub, rs63Pctile, above50}`, `edge.stocks[].ind.ti`.
7b. **Motion.** M1, M2 (hover the sub-industry legend: those peers draw a hull).
8. **Done.** One ink dot labelled, ≤ 6 peer labels.

#### SC6 · Theme drawer "Is money rotating in?" (PASS)
- Rank and breadth lines. Keep. Add the heat strip row on top. 7b: M5 scrub.

---

## 3. Shared components (specify once, reuse everywhere)

### 3.1 Ranked bar list (RBL)
- **Row.** 22px tall: name (text token, 600), a bar ≤ 8px thick on a fixed track (0–100 or a shared domain), the value at the tip, then optional end text.
- **Sort.** Explicit, with the label shown ("sorted by …").
- **Emphasis.** Top-k rows in ink fill, the rest grey-4. Blue only for Ready.
- **Rule.** Never let the bar length encode n when the question is a share.
- **Table twin.** Through "read all values".

### 3.2 Group heat strip (HS): the ONE co-movement pattern
- **Used on.** RD2, RD3 (rank variant), TD2, TD3, CM5, MK11 (sequential variant), FL1 (compact), RD1, RD6, SC6 and MP3 (hover).
- **Rows.** Groups with n ≥ 5 members. Smaller groups are hatched and labelled "few".
- **Columns.** The last 20 sessions, oldest on the left. The today column has a 1px ink frame. The compact variant shows 10 sessions.
- **Cell.** 14×16px with a 2px surface gap, square, no border.
- **Value.** % of members that closed up that session, from `up20` **[BUILD]**.
- **Colour (diverging, ≤ 5 classes).** <20 `--down`, 20–40 `--down-tint`, 40–60 `--sunken`, 60–80 `--up-tint`, ≥80 `--up`. Green and red here mean up and down only, which is the token rule.
- **Fallback until `up20` exists.** The sign and size of `seq20`, at ±0.5%, ±1.5% and ±3%, with the caption "median move (breadth not built yet)".
- **Variants.**
  - Sequential, for "% above the 50-day average": the ink ramp 5 steps.
  - Rank: quintile shade, ink for the top 10%.
- **"Together" mark.** A 2px ink underline under every run of ≥ 3 consecutive cells ≥ 60%, or ≤ 40% for down-together, which is underlined in `--down`. The row end text gives `today % · run nd`.
- **Labels.** Group names on the left in text tokens. Dates under the first column, the middle one and today only.
- **Sort options.** Strength rank / together in the last 5 sessions / change in 10 sessions. The active sort is printed.
- **Hover (cell).** Date, `k of n up (p%)`, median move, the 2 biggest movers by name, and whether the cell is in a together run.
- **Hover (row).** Linked brushing (M2).
- **Done.** Cells never carry digits, and a legend of 5 swatches with words is present ("most fell … most rose").

### 3.3 Emphasis scatter (ES) and label rule L
- **Context marks.** `--grey-3`, r = 3. Emphasis marks: ink, r = 5, with a 2px surface ring. The Ready mark is `--signal`.
- **Emphasis set.** Chosen by a named rule per chart, ≤ 10.
- **Scale transforms.** For a saturated band, use a rank or percentile axis, or a signed log. The transform is printed in the axis caption.
- **Label rule L.**
  - Label only the emphasis set, placed right of the mark.
  - On collision, nudge vertically by ≤ 24px and draw a 1px leader.
  - Still colliding means the label drops to the hover card.
  - Never "…": text either fits or is not drawn (`marks-and-anatomy`).
- **Hit layer.** A nearest-point search in plain TypeScript over the visible points (n ≤ 3,000; O(n) per pointer move is fine). The hit radius is ≥ 24px.

### 3.4 Small-multiple frame (SMF) and the classic toggle
- **SMF layout.** ≤ 12 panels, ≤ 4 per row. A shared x scale, and a shared y unless the panel caption says "own scale". The panel title is the facet name. A crosshair and hover are synced across panels.
- **Classic toggle.** A segmented `NEW | CLASSIC` control at the right of every redesigned chart card's header.
  - The choice persists per chart in `localStorage` key `sm.viz.<ID>`, with every read and write wrapped in try/catch, defaulting to NEW.
  - Switching crossfades the two views, opacity 240 ms.
  - Where the marks map one-to-one (FL1 scatter ↔ ladder, RD2 dots ↔ cells), the marks morph instead (M5).
  - The classic code is not deleted until the owner approves.

### 3.5 Floating hover card (HC)
- **Placement.** Floats 12px beside the mark, never covering it, on the side with room. 280px wide, `--card` with a 2px ink frame and `--shadow-overlay`.
- **Content.** The value first (bold), then the plain words, then a 20-session sparkline (2px ink line; today's dot in ink, or blue only if Ready).
- **Pinning.** Click pins it; Esc or a click outside unpins. Keyboard focus shows the same card.
- **Text safety.** Text is set via `textContent` only (labels are untrusted data).

### 3.6 Motion on interaction (M1–M6), binding

**Approach (named).**
- **`motion` v14 (`motion/react`)**, already in `web/package.json`, with the tokens in `web/src/components/arc/motion-tokens.ts`. Use `motion.g`, `motion.rect`, `layout` / `layoutId`, `AnimatePresence` and `useReducedMotion()`.
- Use plain CSS `transition` for opacity and colour on hover.
- Label nudging and the fisheye are pure TypeScript functions. d3 is not a direct dependency, so do not add `d3-force`.
- ECharts panels keep their own `emphasis` and `axisPointer` (MK5–10, SU7–11).

**Budgets.**
- Hover in 120–200 ms: `motionTokens.duration.fast` 0.16, ease `standard`.
- Layout moves in 250–400 ms, ease-out: `spring.smooth` (visualDuration 0.4, bounce 0), or 0.32 s ease `enter`.
- A first-paint draw-in once per new data session only, keyed by `session` in `sessionStorage` (try/catch).
- No loops or ambient motion.
- `prefers-reduced-motion`: every effect becomes an instant state change with the same information. The hover card and the highlights still appear.
- Hit targets ≥ 24px, larger than the marks.

**The effects.**
- **M1 Focus + context.** Trigger: pointer enters a mark's hit area (or keyboard focus). Effect: the mark scales to 1.15 about its centre, gains a 2px ink ring and moves to the top of the stack; all other marks in the chart go to 30% opacity. Duration 160 ms. It reveals the edge case against its field.
- **M2 Cluster and linked brushing.**
  - Trigger: hovering a group name, a heat-strip row or any member mark.
  - Effect: that group's members highlight in every chart on the screen. A shared React context `HoverGroupContext {groupId, members[]}` is published by the hovered element and read by every chart. Non-members dim to 30%.
  - In scatters and tracks, a 1px ink hull (a convex polygon on a scatter, a span rectangle on a 1-D track) draws over 160 ms.
  - Clearing has a 120 ms delay to stop flicker.
  - It reveals whether the group moves together.
- **M3 Move aside and de-clutter.**
  - Trigger: the pointer is within 40px of ≥ 4 marks or labels.
  - Effect: a 1-D or 2-D fisheye with magnification 3 and radius 60px spreads the marks (`x' = c + (x−c)·m/(1+(m−1)·|x−c|/r)`). The floating labels re-run rule L inside the lens.
  - 200 ms in, 250 ms out, ease-out. Marks never change data position outside the lens.
  - It reveals crowded bands (the FL1 tight zone, the IP1 core, the SU9 cluster).
- **M4 Float details.** The hover card (§3.5) appears in 120 ms with opacity plus a 4px slide from the mark side. Click pins it.
- **M5 Animated transitions.**
  - Re-sort: FLIP via `layout`, rows glide over 320 ms.
  - Filter: survivors glide to their new slots and leavers fade out over 200 ms. Identity colours never repaint (`anti-patterns`: recolor-on-filter).
  - Classic ↔ new: a morph when one-to-one, otherwise a crossfade, 400 ms.
  - Period or range switch: values tween over 300 ms.
- **M6 Time scrub** (user-initiated only).
  - A `▶ replay 20 sessions` button plus a drag handle under every heat strip and on the FL1 ladder.
  - Dragging sets the "as of" column: the strip clips to that date, and the bars and ticks tween to that day's values over 250 ms.
  - The button plays one pass at 80 ms per session, then stops. No loop.
  - It reveals groups drifting together or apart.

---

## 4. Build order for the Haiku builders (blockers first)

1. **[BUILD]** the data fields:
   - `groups.*.up20`, in `build_theme_matrix.py`'s today-slice writer, from bhavcopy closes;
   - the `flowCohort.rmv → adr20Pct` rename, plus `rmvTrue` joined from the slice;
   - `since.all`;
   - `setupTypeEdge.meanR15d`.
   - Pass check: the JSON keys exist and `up20` has length 20 for groups with n ≥ 5.
2. The shared components: HS, RBL, ES, SMF, HC, motion (§3). Pass check: the LieflatGallery page renders each one on fixture data.
3. FL1 Coil ladder, then RD2/RD3, TD2/TD3, MP2/MP4, IP1, SU3/SU4, MK11, CM5, TD4, SC5, MK5–10.
4. Recapture all 12 `*_light.png` screens and run each block's done-test. On any fail: fix, then re-run all of them.

Risks:
- Assumption: a strong cutoff of RS ≥ 80 and a group minimum of N = 3 give 11 ladder rows today at ₹3 Cr. Under a ₹5 Cr floor it is 3 rows. Tell me if the owner wants ₹5 Cr: N must then drop to 2 (8 rows).
- Unverified: the `Likely:` verdicts (RD4, RD5, SU5–SU11, IP4, LB5, MP5). Those charts were not rendered; :4173 refused navigation.
- The `up20` fallback (`seq20` median) shows direction, not breadth. "Together" claims must wait for `up20`.
