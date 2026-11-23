# Your trades against your plan: design spec

23 Nov 2026 · spec for a builder, no code · route `#journal`, clean look, page **Trade** · every number in the wireframes and worked examples is illustrative, not the owner's.

## 0. House rules applied

| Rule (memory index in `/home/user/satmaps/CLAUDE.md`) | Where it lands here |
|---|---|
| 3-second gate | §2: one word, one sentence, one hero picture of which leak cost most |
| Visual standard + text budget | §4–§7: a picture per panel, chosen by its question; ≤ 180 words on the 1600 × 1000 face (labels inside pictures not counted); `visualsOnFace` ≥ 6 |
| Layman-readable screens | §11: "times your planned risk", never "R"; exact figures behind hover and "show as table" |
| Evidence words in LAB only | verdict words only (§2); no Shown / Lead / Unproven on this screen |
| Subtract before add | §3 kill list, §4 wireframes, §5 element manifest |
| Build frontend TO the wireframe ASCII | §9: the done-test compares captures with §4 element for element |
| Brutalist identity | newsprint page, ink rules, square corners; teal / amber / grey as on the step screens; Electric Blue only on the two actions and the selected trade |
| Never remove screens without the owner's OK | §3: nothing removed, merged or restyled |
| No blind copy; dedup merges | §3: reuses the plan step's sizing, Holdings' weekly cap, the paper accounts' price ladder, the `trades.jsonl` fields |
| Coherence before re-skin | §12: two different per-trade risk rules exist today; flagged, not hidden |
| Honesty layer on every tab | every element has an empty state (§5); the date line says what is on file |

## 1. Why this screen

- The studies: "Rules that buy and sell within days or weeks on this end-of-day data were not shown here to beat holding every liquid stock" (`design/DAILY_DATA_STUDIES_REPORT_2026-11-22.md`, §1 short answer). The same report keeps one slow monthly rule that did hold; this screen makes no claim about rules either way.
- The owner's measured leaks: "late exits (86 late exits ≈ −₹4,381; one unmanaged −91% position)" (`design/EDGE_ENGINE_DESIGN_2026-10-26.md:429`); trader profile: "Rs 1.5L, momentum instinct + good exits, leaks = late entries/late exits/micro-size/over-trading; 420-trade audit evidence" (`CLAUDE.md` memory index).
- Already asked for: T33 "Your fills: cost of late entry / late exit in R; your expectancy by setup" (P1, `EDGE_ENGINE_DESIGN_2026-10-26.md:364`) and the personal-layer row (`:269`). This screen is the measuring half of T33.

The gap between the plan he writes and the fills he gets is the largest cost he controls. The screen shows it on every trade and as a running total.

## 2. The question and the verdict words

Title: **Did I trade my plan?** In three seconds: one verdict word, one sentence (≤ 25 words), and the hero picture "what going off the plan cost, by leak".

Window switch: Last 4 weeks (default) · 13 weeks · All. Every leak amount is dated on the day it happened (§7), so a window is a sum of dated amounts.

| Word | Tone | When (checked in this order) | Sentence |
|---|---|---|---|
| No trades | grey | no fills in the window | "No trades on file for the last 4 weeks." With plans saved: "{n} plans written, no fills yet." |
| Past your exit | amber | an open trade is 1 or more sessions late on its exit price (§7.2) | "{SYM} has closed under the exit price you wrote for {k} sessions: ₹{x} under it at the {date} close." |
| Leaking | amber | any trade off plan on a leak, any week over the cap, or any trade with no written plan | "{Leak} cost ₹{x} in the last 4 weeks, the most of four leaks; {n} of {N} trades went off plan." (+ "{u} had no plan.") |
| On plan | teal | otherwise, with at least one trade | "All {N} trades in the last 4 weeks kept to their plans." |

When the word is "Past your exit", the TJ-PAST line is not drawn (no repeated text).

## 3. Kill list and navigation

**Kill list: nothing is removed, merged or restyled.** Unchanged: Holdings (`#holdings`, including its "New trades used today" tile), Tonight's five steps (Step 4 gets nothing in phase 1), Forward paper, and the classic masthead.

The whole footprint:
- `web/src/lib/routes.ts`: add `"journal"` to `TabKey`, `ROUTE` (`journal: "journal"`) and `CLEAN_ONLY`, like `read`, `stock`, `paper`, `step` and `viz`. The classic look lands on DESK for it, as for those.
- `web/src/components/nav/MastNav.tsx`, `PAGES`, page **Trade**: subs become `[["Holdings", "holdings"], ["Your trades", "journal"]]`.
- `web/src/App.tsx`: `tab === "journal"` renders `JournalScreen`.
- New folder `web/src/views/journal/`.

Reused, not rebuilt: the step screens' `Answer` and picture kit (`views/steps/pictures/kit.tsx`: `Figure`, colours, hover, "show as table"); the plan step's sizing inputs (`poly_read.json` `_meta.inputs`); the horizontal price ladder from `PaperAccounts.tsx` (`Orders`); Holdings' weekly cap field; `loadBars` (`web/src/lib/bars.ts`) for closes after a buy; the field names of `design/data/positions/trades.jsonl` (`web/tools/positions.py:19`) for the phase-2 export.

## 4. Wireframes

Legend for the trade ladder: `|` exit price (amber) and planned buy (ink), `:` highest price you'd pay, `o` your buy, `*` your sell, `.` last close of an open trade. `[...]` is a button or chip. `<TJ-...>` names the manifest element.

### 4.1 Desktop, 1600 wide (first 1000 px)

```
+----------------------------------------------------------------------------------------------------------------------+
| SATMAPS   Market   Funnel   Stock  [Trade]  Proof                Preview: new design    Clean | Classic    Theme     |
|   Holdings   [Your trades]  <TJ-SUBTAB>                                                                              |
+----------------------------------------------------------------------------------------------------------------------+
| Did I trade my plan?  <TJ-Q>                                    [ Last 4 weeks | 13 weeks | All ]  <TJ-WINDOW>       |
| [LEAKING] <TJ-WORD>  Selling late cost Rs 2,140 in the last 4 weeks, the most of four leaks; 3 of 9 trades went      |
|                      off plan.  <TJ-SAY>                                                                             |
| ! AAA has closed under the exit price you wrote for 3 sessions: Rs 1,860 under it at the 21 Nov close.  <TJ-PAST>    |
| [ Write a plan ]  [ Add fills ]  <TJ-ACT>                                                                            |
+---------------------------------------------------------+------------------------------------------------------------+
| Selling late cost the most: Rs 2,140   <TJ-HERO>        | Every trade against its plan: 9, newest first  <TJ-TRADES> |
|                                                         | +---------------------------+ +---------------------------+|
| Sold late        ######################  Rs 2,140       | | AAA  12 Nov, open -Rs 1,240| | BBB  4-7 Nov      -Rs 620 ||
| Bought late      ######                  Rs   610       | |  .  |------|--:o           | |   *|------|--:-o          ||
| Size off plan    ###                     Rs   300       | | [Past your exit: 3 sess.] | | [Bought late +0.3x]       ||
| Too many trades  |                       Rs     0 *     | +---------------------------+ +---------------------------+|
|                                                         | +---------------------------+ +---------------------------+|
| Your result: -Rs 3,020, before charges.  <TJ-RESULT>    | | CCC  3-14 Nov    +Rs 2,900| | DDD  31 Oct-5 Nov -Rs 900 ||
| * overlaps the three above.                             | |    |------|o:----------*  | |  *|------|-o:              ||
| How to read: longer bar = more lost against your plan.  | | [On plan]                 | | [Sold late 0 sess.: gap]  ||
|                                                         | +---------------------------+ +---------------------------+|
|                                                         | (4 more cards in two rows)        [ Show all 9 ] <TJ-MORE> |
+-----------------------------+-----------------------------+-----------------------------+----------------------------+
| Bought late: 3 of 9 buys    | Sold late: 2 exits past     | Size off plan: 4 of 9       | Too many trades: no week   |
| above plan  <TJ-M-ENTRY>    | your exit price <TJ-M-EXIT> | outside the band <TJ-M-SIZE>| over 12  <TJ-M-COUNT>      |
|                             |                             |                             |                            |
|   plan                      |  AAA  . . . . . open 3 sess.| vs plan  o o [#oo#]  o      | 12 - - - - - - - - - - cap |
|    |   o o   o      (o)     |  BBB  ========*      2 sess.| vs rule oo  o  [#o#]        |       #         #          |
|    | o                      |  DDD  ==*            0 sess.|        1/2x   1x     2x     |  #  # ## #  #  # ## #  #   |
|    0x     +0.5x     +1x     |  0x      0.5x       1x      |                             |  13 weeks to 21 Nov        |
| so far Rs 610  ___/  <RUN>  | so far Rs 2,140 __/ <RUN>   | so far Rs 300  __/  <RUN>   | so far Rs 0  ______ <RUN>  |
| Dot = a buy; right of the   | Bar = how far under your    | Dot = rupees at risk; band  | Bar = new trades a week;   |
| line = paid more.  <TJ-HOW> | exit price you sold.        | = as planned.               | line = your cap.           |
+-----------------------------+-----------------------------+-----------------------------+----------------------------+
| 2 fills not matched to a plan: AAA sell 4 Nov, ZZZ buy 18 Nov.   [ Match them ]  <TJ-TRAY>                           |
| Stored only in this browser (localhost:4173), never sent anywhere. Last copy saved 20 Nov. <TJ-PRIV>                 |
| [ Export ]  [ Import ]  [ Settings ]                    Your trades to 21 Nov; prices to 21 Nov.  <TJ-DATE>          |
+----------------------------------------------------------------------------------------------------------------------+
```

A trade card, close up (`TJ-CARD`; the price ladder is the paper accounts' ladder with your fills added):

```
+--------------------------------------+
| BBB   4-7 Nov       -Rs 620  (-1.2x) |   symbol, buy date - last sell date, result in rupees (times planned risk on hover)
|   *|---------|---:--o                |   exit 1,410 | plan buy 1,452 : highest 1,470  o bought 1,481  * sold 1,401
| [Bought late +0.6x, past highest]    |   chips: only the leaks that fired, amber; none fired = [On plan] in teal;
| [Sold late 2 sess.]                  |   no written plan = [No plan] in grey and no ladder
+--------------------------------------+
```

### 4.2 Phone, 390 wide

```
+--------------------------------------------+
| SATMAPS     Trade v                  menu  |
| Holdings  [Your trades]      <TJ-SUBTAB>   |
+--------------------------------------------+
| Did I trade my plan?             <TJ-Q>    |
| [ 4 weeks | 13 weeks | All ] <TJ-WINDOW>   |
| [LEAKING]                       <TJ-WORD>  |
| Selling late cost Rs 2,140 in the last 4   |
| weeks, the most of four leaks; 3 of 9      |
| trades went off plan.            <TJ-SAY>  |
| ! AAA has closed under your exit price     |
| for 3 sessions: Rs 1,860 under. <TJ-PAST>  |
| [ Write a plan ]  [ Add fills ]  <TJ-ACT>  |
+--------------------------------------------+
| Selling late cost the most     <TJ-HERO>   |
| Sold late      ############## Rs 2,140     |
| Bought late    ####           Rs   610     |
| Size off plan  ##             Rs   300     |
| Too many       |              Rs     0 *   |
| Your result -Rs 3,020 before charges.      |
| Longer bar = more lost against your plan.  |
+--------------------------------------------+
| Bought late: 3 of 9 above plan             |
|   |   o o   o     (o)       <TJ-M-ENTRY>   |
|   0x       +0.5x     +1x                   |
| so far Rs 610 ___/                         |
| Dot = a buy; right = paid more.            |
+--------------------------------------------+
| Sold late: 2 past your exit price          |
| AAA . . . . open 3 sess.    <TJ-M-EXIT>    |
| BBB =======*     2 sess.                   |
| so far Rs 2,140 __/                        |
| Bar = how far under your exit price.       |
+--------------------------------------------+
| Size off plan: 4 of 9 outside the band     |
| vs plan  o o [#oo#] o       <TJ-M-SIZE>    |
| vs rule  oo o [#o#]                        |
| so far Rs 300 __/                          |
| Dot = rupees at risk; band = as planned.   |
+--------------------------------------------+
| Too many trades: no week over 12           |
| 12 - - - - - - - - cap      <TJ-M-COUNT>   |
|  #  ## #  #  # ## #  #                     |
| so far Rs 0 ______                         |
| Bar = new trades a week; line = your cap.  |
+--------------------------------------------+
| Every trade against its plan: 9            |
| +----------------------------------------+ |
| | AAA  12 Nov, open            -Rs 1,240 | |
| |  .  |---------|--:o                    | |
| | [Past your exit: 3 sessions]           | |
| +----------------------------------------+ |
| (4 more cards)  [ Show all 9 ] <TJ-TRADES> |
+--------------------------------------------+
| 2 fills not matched [ Match them ] <TRAY>  |
| Stored only in this browser; never sent    |
| anywhere.                       <TJ-PRIV>  |
| [ Export ] [ Import ] [ Settings ]         |
| Your trades to 21 Nov.          <TJ-DATE>  |
+--------------------------------------------+
```

### 4.3 Drawers (open over the face; not in the word budget)

- **TJ-PLAN-FORM, "Write a plan"**: symbol; plan for (next session by default); buy kind (buy above / at the next open / limit); buy price; exit price if wrong, with basis (a close under it, the default as on Step 4, or any trade under it); highest price you'd pay (optional; filled in from PLAN_ROOM_AND_MAX_FILL once that item is built); shares, with a "size by my rule" button using the plan step's formula `floor(min(account × risk% / (buy − exit), account × 25% / buy))`; rupees at risk (worked out, read-only); kind of setup (the tool's names, or "my own"); reason (≤ 140 characters). "Fill from tonight's plan" appears when `poly_read.json` has a plan row for the symbol and copies it as a snapshot.
- **TJ-FILLS, "Add fills"**: two tabs, "Broker file (CSV)" (§6.3) and "By hand".
- **TJ-MAP**: the column-mapping step (§6.3).
- **TJ-CARD-DRAWER**: the plan and its revisions, every fill, the tool's plan snapshot if any, and Edit / Re-match / Delete.
- **TJ-SET-DRAWER**: account size, risk % a trade, weekly cap and the tolerances in §7.6, each showing its default and where that default came from.

## 5. Element manifest

| ID | What it shows | Source | Empty state |
|---|---|---|---|
| TJ-SUBTAB | "Your trades" beside Holdings | `MastNav.tsx` PAGES | always present |
| TJ-Q | the question | fixed text | always present |
| TJ-WINDOW | 4 weeks / 13 weeks / All | local setting | default 4 weeks |
| TJ-WORD, TJ-SAY | verdict word and sentence | §2 rules on the local store | "No trades" + its sentence |
| TJ-PAST | open trades late on their exit price | §7.2, `loadBars` closes | not drawn |
| TJ-ACT | Write a plan · Add fills (Electric Blue) | opens drawers | always present |
| TJ-HERO | ranked bars, rupees per leak in the window; largest amber, rest grey | §7 | four zero bars and "Nothing lost to the four leaks in this window." |
| TJ-RESULT | result of closed trades in the window, before charges | local fills | "No closed trades in this window." |
| TJ-TRADES, TJ-CARD | one card per trade, newest first (8 on desktop, 5 on phone) | local plans + fills | "No trades yet. Plans you write appear here once a buy matches them." |
| TJ-MORE | Show all N | count | not drawn when N ≤ 8 (5 on phone) |
| TJ-M-ENTRY | dot strip, §7.1 | §7.1 | "No matched buys in this window." |
| TJ-M-EXIT | bars per exit under the exit price, §7.2 | §7.2 + `loadBars` | "No trade reached its exit price in this window." |
| TJ-M-SIZE | two band strips, §7.3 | §7.3 + settings | "No matched trades in this window." |
| TJ-M-COUNT | weekly bars and cap line, §7.4 | §7.4 + cap | 13 empty weeks drawn with the cap line |
| TJ-RUN (×4) | running total line for that leak, all history, window shaded, end label "so far ₹x" | §7.5 | flat line at ₹0 |
| TJ-HOW (×5) | how to read, ≤ 15 words | fixed text | always present |
| TJ-TRAY | fills not matched to a plan | §6.4 | not drawn |
| TJ-PRIV | where data lives, last export date | store meta | "Nothing stored yet." |
| TJ-EXPORT, TJ-IMPORT, TJ-SET | buttons | local | always present |
| TJ-DATE | last fill date; last close used | store + `loadBars` | "No trades on file." |
| TJ-SAMPLE | "Sample: invented trades, not yours" banner | sample mode only | not drawn |

## 6. Data model

### 6.1 PLAN (written before the trade)

| Field | Meaning |
|---|---|
| `plan_id` | random id |
| `created_at` | local time with seconds, IST; must be before the first buy to count as a plan |
| `symbol` | NSE symbol, upper case |
| `plan_date` | session the plan is for; `valid_sessions` (default 3, as the tool's limit plans) |
| `entry_kind` | `buy_above` / `next_open` / `limit` |
| `buy_price` | planned buy price (for `next_open`, the estimate) |
| `exit_price`, `exit_basis` | exit price if wrong; `close` (default) or `intraday` |
| `max_fill` | highest price you'd pay, optional, ≥ `buy_price` |
| `shares` | planned shares |
| `risk_rs` | `shares × (buy_price − exit_price)`, stored and recomputed on read; a mismatch is shown |
| `lane`, `reason` | kind of setup or "my own"; free text ≤ 140 characters |
| `tool_plan` | optional snapshot copied at save: `{file: "poly_read.json", session, playbook_id, entry, stop, shares, risk_rs, plus3r}` (a copy, because that file is rebuilt every evening) |
| `account_rs`, `risk_pct` | account and rule at save time (defaults §7.6) |
| `revisions` | `[{at, field, from, to}]`; once a buy matches, price fields change only by a revision |

Validation: `exit_price < buy_price`, `shares > 0`, `max_fill ≥ buy_price` when given.

### 6.2 FILL (broker tradebook CSV, or by hand)

| Field | Meaning |
|---|---|
| `fill_id` | broker trade id when mapped; else a hash of date, time, symbol, side, qty, price and the row's repeat number within identical rows (so two real identical fills stay two, and a re-import adds none) |
| `symbol`, `exchange` | cleaned symbol; NSE or BSE |
| `side`, `qty`, `price` | BUY / SELL, shares, rupees a share |
| `traded_at` | date, and time when the file has it (IST) |
| `order_id`, `product` | optional (CNC / MIS) |
| `source`, `imported_at` | `csv:<mapping name>` or `manual` |

The phase-2 export writes these as `trades.jsonl` lines (`date, symbol, side, qty, price, tag, source, id`).

### 6.3 CSV import with a saved column mapping

Dhan's tradebook column names are not known in this copy, so nothing is hard-coded.
1. The owner downloads the tradebook CSV from Dhan himself and picks it. The file is read in the browser; it is never uploaded. Quoted fields, a byte-order mark and CRLF are handled; files over 5 MB are refused.
2. The header row is turned into a signature (lower-cased, trimmed names joined in order, then hashed). If a saved mapping has this signature, skip to step 4.
3. **TJ-MAP** shows the header and the first five rows. For each field (required: symbol, side, quantity, price, trade date; optional: trade time, trade id, order id, exchange, product) the owner picks a column. Likely columns are pre-selected from common names and must be confirmed. Side values are mapped (B/S, BUY/SELL, any other values the owner assigns). The date format is picked from a list, with three parsed dates previewed; if every value fits both day-month and month-day, he must choose. The mapping is saved with a name ("Dhan tradebook") and the signature.
4. Symbols are cleaned (upper case; `NSE:`/`BSE:` prefixes and `-EQ`/`-BE` suffixes dropped).
5. Preview: "14 new fills, 6 already on file, 1 row not read (line 22: price is empty)". Every row that is not read is listed with its line and reason. Nothing is saved until he confirms.

"By hand" takes the same fields with the same checks.

### 6.4 Matching plans and fills

1. **Trade (episode):** per symbol in time order, a trade opens at a BUY when he holds no shares and closes when the shares return to zero. Later buys inside it are adds.
2. A plan matches a trade when the symbol is the same, `created_at` is before the first buy (if the fill has no time, before 15:30 IST that day, and the card says "buy time unknown"), and the first buy falls within `valid_sessions` sessions from `plan_date`.
3. If several plans qualify, the latest one created wins; the others become "not taken".
4. A trade with no qualifying plan is a **No plan** trade: it counts for over-trading and in the verdict, not in the other three meters.
5. A SELL with no open trade (shares bought before the journal began) goes to TJ-TRAY as "opening shares unknown", outside the meters until he adds the buy or marks it "ignore".
6. He can re-match or unmatch any trade in TJ-CARD-DRAWER. A manual match wins over the rules. A manual match to a plan written after the buy is shown as "written after the buy" and left out of the entry and size meters.
7. Plans past validity with no buy are "not taken" and never deleted automatically.
8. **Exit price in force:** the latest revision before each session, but never below the original. A raised (trailing) exit price counts. A lowered one is recorded and shown, and the meter keeps the higher price.

## 7. The four leak meters

Per matched trade: planned buy `b` (for `next_open`, that session's real open from `loadBars` when on file, else the estimate; the card says which), original exit price `s0`, exit price in force `s`, highest price `m`, planned shares `P`, planned risk a share `r = b − s0`, planned risk `R = P × r`; bought `Q` shares at average `f`; sold at average `x`. "× planned risk" always divides by `r` or `R` from the original plan. Rupees are before charges. Sessions are the symbol's NSE trading days from `loadBars`.

### 7.1 Bought late: did I pay more than I planned?

- Entry gap = `(f − b) / r`, in times planned risk. **Off plan** when the gap is above 0.10 or any buy fill is above `m`.
- Rupees = `min(Q, P) × max(0, f − b)`, dated on the first buy.
- Picture: a dot strip ("how are my buys spread"). The vertical line is the planned buy at 0. Each dot is one trade's entry gap; dots past 0.10 are amber, and a ring marks a buy above the highest price you'd pay. Hover: symbol, prices, rupees.

### 7.2 Sold late: when wrong, did I get out at my exit price?

- `d0` = the first session after the first buy whose close is under `s` (whose low is under it for `intraday`). Selling at the `d0` close or in the next session is on time. Sessions late `k = index(final sell session) − index(d0) − 1`, never below 0; for an open trade the latest close stands in for the sell.
- Below the exit price = `(s − xb) / r`, where `xb` is the average of sells under `s`.
- Rupees = `min(Qb, P) × (s − xb)` over the `Qb` shares sold under `s`, dated on those sells. The amount is drawn amber when `k ≥ 1` (late) and grey when `k = 0` (the price was already under the exit when the plan allowed the sale: a gap, not a leak). Only the amber part enters the hero, the verdict and the running total; the grey part is printed under the picture. With no prices on file, `k` cannot be counted, so the whole amount is treated as late and the card says "sessions not counted".
- **Open and late:** pending rupees `min(held, P) × max(0, s − last close)`, drawn dashed at the top of the picture and in TJ-PAST; they are not added to the total until sold.
- **Off plan** when `k ≥ 1`.
- Picture: one bar per trade that went under its exit price ("which exits were late, and how far"), starting at 0 = the exit price, with length = times planned risk under it and the sessions late at the end. Open ones are dashed and listed first.

### 7.3 Size off plan: did I size as I planned?

- Rupees at risk as bought `A = Q × (f − s0)`.
- Against the plan: `A / R`; **off plan** outside 0.8–1.25.
- Against the account rule: `A / (account × risk%)`; "much smaller than your rule" under 0.5 (his micro-size leak), "bigger" over 1.25.
- Rupees (closed trades) = `min(0, (Q − P) × (x − f))`: extra shares on a loser or missing shares on a winner, dated on the closing sell. The opposite cases (smaller on a loser, bigger on a winner) are printed in grey as "sizing off plan also saved ₹y". Open trades are marked to the last close, dashed, outside the total.
- Picture: two band strips on a halving/doubling scale ("unusual against normal"): row 1 against the plan, row 2 against the rule. A teal band marks "as planned"; dots outside it are amber.

### 7.4 Too many trades: did I take more trades than my cap?

- A new trade is a trade's first buy; adds do not count, No plan trades do. Weeks run Monday to Sunday by first-buy date.
- Cap `C` from settings (§7.6). Over-cap trades are the (C+1)th and later new trades in a week, in time order.
- Rupees = `min(0, sum of results of over-cap trades)` per week, closed trades only. A positive sum is printed in grey ("trades past the cap made ₹y"). These rupees overlap the other three leaks, so the hero marks this bar with an asterisk and it is never added to them.
- Picture: bars of new trades per week for the last 13 weeks, a dashed cap line, the part above it amber, and the window shaded ("how many each week"). Hover gives the busiest day.

### 7.5 Running totals and the hero

Each meter's TJ-RUN is the cumulative rupees of that leak by date over all history, with the window shaded and an end label "so far ₹x". The hero (ranked bars: "which leak cost most") sums the dated rupees inside the window. The largest bar is amber, the rest grey, and a zero is a hairline labelled ₹0. Pictures draw once in reading order; nothing moves under reduced motion.

### 7.6 Defaults (all assumptions the owner can change in TJ-SET-DRAWER, stored locally)

| Setting | Default | From |
|---|---|---|
| Account | ₹1,50,000 | `poly_read.json` `_meta.inputs.capital_rs` |
| Risk % a trade | 1% (₹1,500) | `poly_read.json` `_meta.inputs.risk_pct_per_trade` (the plan step's sizing); hover shows Holdings' 2% (§12) |
| Weekly cap | 12 | `positions_copilot.json` `guardrails.trade_caps.week.cap` (the field Holdings' tile reads) |
| Bought late tolerance | 0.10 × planned risk | assumption |
| Sold late | 1 session after the first chance | matches `config/risk.json` `late_exit_escalate_after_sessions: 1` |
| Size band; micro-size | 0.8–1.25 × plan; under 0.5 × rule | assumption |
| Plan validity | 3 sessions | the tool's limit plans ("valid 3 sessions") |

Worked test case (invented): `b` 100, `s0` 95, `P` 60 (`R` ₹300), `m` 101.5. Bought 60 at 101: entry gap +0.20, ₹60, not above `m`. First close under 95 is `d0` (94.5); sold all 60 at 93 two sessions after `d0`: `k` = 1, below exit 0.40, ₹120 late. Result −₹480 (−1.6 × planned risk). Size `A` = 60 × 6 = ₹360, 1.2 × plan: on plan.

## 8. Privacy and storage

- Real trades are personal. They live only on the owner's machine, in the browser's IndexedDB (database `satmaps-journal`: plans, fills, mappings, settings, meta with a schema version). The store sits behind one interface, so tests use an in-memory copy. The builder calls `navigator.storage.persist()`.
- Browser storage is per origin: `localhost:4173` (preview) and the dev port are different stores. TJ-PRIV names the origin, and export/import moves data between them.
- **Export** downloads `satmaps-journal-YYYY-MM-DD.json` (schema `satmaps-journal-1`). **Import** checks the schema, merges by id, keeps the newer `updated_at` on a conflict, lists conflicts, and keeps one pre-import snapshot for undo. TJ-PRIV shows the last export date and asks for a fresh copy when it is more than 7 days old and something has changed.
- Never: no POST or PUT, no request carrying a plan or fill field, nothing written to `web/public/data`, nothing in the nightly, no analytics. The journal fetches only static payloads (`poly_read.json`, `positions_copilot.json`, `bars/<S>.json`). Bars are fetched only when the page is served from `localhost` or `127.0.0.1`, so a deployed copy cannot learn which symbols he traded.
- Never committed: the builder adds `satmaps-journal-*.json` and `/SatMaps/private/` (the suggested home for exports) to `.gitignore`. The verifier fails if any file in the tree carries schema `satmaps-journal-1` outside the sample folder.
- The cloud copy only ever sees `web/src/views/journal/sample/journal_sample.json`: invented trades on symbols that have `bars/` files, flagged `"synthetic": true`, loaded only at `#journal/sample`, shown under TJ-SAMPLE, and never written to IndexedDB. A synthetic `dhan_like_sample.csv` with made-up headers exercises the mapping step.
- The owner does every broker login and download himself. Phase 1 makes no broker API calls; the Dhan adapter in `web/tools/positions.py` is not used by this screen.

## 9. Tests and the done-test

**Unit (vitest, `web/src/views/journal/*.test.ts`):** the worked case in §7.6, plus one hand-computed case for each rule: entry gap and above-highest; `k` with synthetic bars, the grey gap case, no prices, open-and-late pending rupees; a lowered exit price ignored and a raised one honoured; size both ways and micro-size; the weekly cap with adds and No plan trades; matching rules 1–8; CSV parsing (quotes, BOM, CRLF, ambiguous dates, side maps, repeat-number ids, re-import adds 0, bad rows listed); export → clear → import round-trip equality.

**Verifier `tools/ux_overhaul/verify_journal_clean.cjs`** (Playwright, in the pattern of `verify_steps_clean.cjs`; every number recomputed in the verifier from the sample file, never read back from app code):
- routes: `#journal` in the clean look; the classic look lands on DESK; the Trade page shows both sub-tabs; Holdings' `HC-T-TRADES` and the other HC elements are still present;
- every §5 element is present in §4 order at 1600 and 390; the empty-store run shows each listed empty state;
- verdict word and sentence match §2 for three fixtures (on plan, leaking, past your exit);
- hero, meters, cards and running totals match the recomputed rupees, gaps, `k`, ratios and weekly counts;
- text budget ≤ 180 words on the 1600 × 1000 face (svg text excluded); `visualsOnFace` ≥ 6; every picture has a role="img" text alternative and a table switch;
- 390: no sideways scroll; buttons at least 44 px tall;
- privacy: during load, CSV import, export and import, every request is a same-origin GET of a static file; `git status --porcelain` is unchanged after the run; the sample is never written to IndexedDB; importing the same CSV twice adds 0;
- a known header skips TJ-MAP; an unknown header shows it;
- banned words absent from rendered text (§11); motion off under reduced motion; verdict words and chips pass 4.5:1 contrast in dark mode.

**Done-test:** `npx tsc --noEmit` and `npx vitest run` pass; the verifier passes; captures at 1600 × 1000 and 390 × 844, light and dark, in three states (empty, sample, sample with an open trade late on its exit), are saved under `design/ux_overhaul/captures/journal_<date>/`, and each is checked against §4 element for element. Then the owner's bar: cover everything except the word, the sentence and the hero, and say in three seconds which leak cost most.

## 10. Phase plan

1. **Phase 1, manual plans and CSV import** (buildable in the cloud on the sample): route and sub-tab; store; plan form with "fill from tonight's plan"; fills by CSV with a saved mapping and by hand; matching; the hero, four meters, cards and tray; settings; export/import; sample; tests; verifier; captures. First real use is on his machine: download the Dhan tradebook, import it, map the columns once.
2. **Phase 2, link to the evening plan:** a "Keep this plan" button next to "Copy order" on Step 4 (one new element on an existing screen: owner's OK first); highest price pre-filled from PLAN_ROOM_AND_MAX_FILL once built; candles in TJ-CARD-DRAWER, reusing `PriceRiskAim` with fill markers; export as `trades.jsonl` lines so Holdings' trade counts and loss limits read the same trades; a closed follow-up "Am I ahead of simply holding every stock?" using the paper accounts' two-line picture, once a daily every-liquid-stock series exists as a payload (today it exists only inside the paper account files; record the need in `SatMaps/TASKS.md` for the local machine).
3. **Phase 3, costs and process:** contract-note charges (brokerage, STT, exchange, stamp, GST, DP) per fill, with results after charges; LAB_OPERATOR_2X2 worked out in the browser from this store; results by kind of setup (the other half of T33). A Dhan API sync only if he asks, with his own login.

## 11. Wording rules

Plain English, past tense, about his own actions against his own written plan, in rupees. No buy or sell advice, no forecasts, no "edge" claims, no evidence words, no judgement of him ("mistake", "bad").

| Workshop word | On the screen |
|---|---|
| R, R-multiple | times your planned risk |
| stop, stop-loss | exit price, the exit price you wrote |
| max fill | highest price you'd pay |
| slippage | paid more than planned |
| late entry / late exit / micro-size / over-trading | Bought late / Sold late / Size off plan (much smaller than your rule) / Too many trades |
| position size | shares, rupees at risk |

Banned in rendered text (the verifier checks): edge, alpha, beats, signal, should, recommend, stop-loss, R-multiple, buy now, sell now.

## 12. Decisions the owner should see

1. **Two risk rules disagree today.** The plan step sizes at 1% (`poly_read.json` `risk_pct_per_trade` 1.0, ₹1,500); Holdings uses 2% (`positions_copilot.json` `limits.capacity.risk_per_trade_pct` 2.0, ₹3,000, profile ULTRA_HIGH). This screen defaults to the plan step's 1% and shows the other on hover until he picks one.
2. **Weekly cap:** defaults to Holdings' 12 (ULTRA_HIGH `entries_per_week`); `config/risk.json` top-level `max_trades_per_week` says 8.
3. The tolerances in §7.6 are assumptions, not tested numbers.
4. A lowered exit price after the buy is recorded but the meter keeps the original. A gap under the exit price on the first allowed session is grey, not a leak. With no prices on file, every sale under the exit price counts as late.
5. Clean look only, like every screen added since 15 Nov.
6. Privacy gap found while writing this: `design/data/positions/positions.json` and `trades.jsonl` (the existing positions and trade-log inputs) match no ignore rule in this copy (`git check-ignore` finds none). Recommend ignoring both.
