# UX architecture — "anyone can use it", ADHD-friendly

Date: 2026-10-31 · Role: UX/UI architect (Opus 5.5, own eyes on `design/screenshots/live_audit_2026-10-31_ux/`, build 04:59 IST 29-Oct, data 28-Oct) · Status: DRAFT for owner · Attribution-ID: attr-satmaps-ux-architecture-adhd-20261031-001

Builds on (does not replace): `UI_FINAL_VISION_AUDIT_2026-10-28.md` (attention grammar, blue = ACT only), `UI_ATTENTION_REVAMP_2026-10-28.md` (kill lists), `EDGE_GENERATION_ENGINE_PLAN_2026-10-31.md` §H. Owner constraints kept: brutalist newsprint + Electric Blue, advanced visuals stay, nothing removed by hiding tabs, method-first workflow, honesty layer, layman words.

---

## 0. The problem in one line

SatMaps answers ten questions at once on every screen, in trader shorthand, with the same visual volume — so a newcomer can't start and an ADHD brain can't finish. The fix is a **routine, a vocabulary and a row anatomy**, not fewer analytics.

## 1. What I see today (Certain, from the 31-Oct captures)

| Screen | Overload evidence | Confusion evidence |
|---|---|---|
| COMMAND (`tab_command`) | Presence row = 11 elements (name, tier, 10-cell bar, count, 3 chips, "+N", catalyst, call, 1–2 risk tags, why). 5 cards, ~75 interactive marks above the fold. | Top band says **"Buying window: strong stocks that dipped"**; next card says **"0 can be bought today"**; Presence says WATCH; Setups card says "trigger ₹232.8". Four different verbs for "not yet". |
| Drawer (`drawer_first_snipe`) | headline + 2-line jargon paragraph ("RS63 74 pct (>= 70), RS5 47 pct (<= 50) … ACT withheld: lp_post_flush is UNPROVEN …") + 6 numbers + 3 gate cards + floors card before the chart | the stamp says STALK, the sentence says "watch only", the numbers row says "19 shares" — a newcomer reads "buy 19 shares" |
| SETUPS (`tab_setups`) | 4,013 px tall; 5 cards × ~25 micro-elements; 2 scatter pairs, a heatmap, 4 more charts | header "5 PASS 4/4 HARD GATES · 8 ON DESK" while the bottom table says every setup type is −1.0R this month |
| All tabs | 10 top-level tabs named by system (COMMAND, RADAR, FLOW, LAB…) — no order, no "start here" | ~40 distinct jargon tokens visible without hovering (STRIKE, FLUSH, IGNITED, STALK, ADR, RS63, R, dEP, EP, SNAP, U&R, AVWAP, DCR, VDU, ER…) |

First **live** hindcast is on screen now: *"yesterday's list: 0/29 moved ≥1.75 ADR, 4 fell · caught 0 of 12 big movers"* (27-Oct list → 28-Oct). Good UX here is honesty: this line must stay readable, not decorated.

## 2. Who it is for

| User | Needs | Today's blocker |
|---|---|---|
| **Owner, evening, tired, ADHD** | finish a review in ≤ 10 minutes, know exactly what to do tomorrow, not miss the one unusual name, not over-trade (profile: leaks = late entries, over-trading) | no start/finish, contradictions force re-reading, everything shouts equally |
| **Anyone (newcomer / family / friend)** | understand "what is this, is today a good day, what is unusual, what would I do" without learning 40 terms | jargon, density, no guided path |
| **Owner, weekend, research mode** | full depth: charts, studies, ledgers, LAB | must stay — reached by choice, not pushed at you nightly |

## 3. ADHD design principles (binding)

1. **One question per view, answer first.** Every card opens with a full sentence answer; supporting visuals follow.
2. **Always one visible next step.** A fixed "Next →" line names the single next thing; it never disappears.
3. **Start and finish.** A nightly routine with progress ("Step 2 of 4") and an explicit **"Done for tonight"** state. Finishing is the reward — not trading.
4. **Externalise working memory.** Nothing must be remembered across screens: a pinned "My list" (≤ 5 names) follows you everywhere; each pinned name carries its own call and invalidation.
5. **Chunk to ≤ 5.** ≤ 5 rows visible per list before "+N more"; ≤ 2 chips per row on the face; ≤ 3 numbers per row.
6. **Same place, same meaning.** The call is always the right-most column; risk is always the next-to-right; colours mean one thing each (blue = buy-ready only; red = exit/sell-pressure only; ink weight = unusual).
7. **Motion only for change.** Animate once when something *new* appears since last visit; nothing loops; reduced-motion respected (already wired, `tokens.css:103`).
8. **Dim, don't hide.** Focus mode lowers the contrast of everything outside the current step to ~35%; all of it stays visible and clickable (satisfies "no hiding").
9. **Fewer decisions.** One recommended action per name. Defaults are safe (WATCH). Size and profile are set once, not re-asked.
10. **Protect against impulse.** No streaks for trades, no "hot" flashing on buy calls, a 2-step confirm on anything that sizes a trade, and a visible "daily trade count 1/3".
11. **Plain words first, codes in hover.** Every code has one glossary entry, one place.
12. **Calm failure.** Missing data says what is missing and what still works; never a blank card, never a red wall.

## 4. Information architecture — routine first, depth one click away

Default landing becomes **TONIGHT** (a guided 4-step routine). The ten existing screens stay, regrouped under **EXPLORE** by trading stage (method-first IA), not deleted.

```
┌ SatMaps ─ TONIGHT ① ② ③ ④ ─────────── EXPLORE ▾ ───────── profile HIGH · 1/3 trades today ┐
│ EXPLORE ▾  Weather: MARKET · TODAY · MAP                                                    │
│            Unusual: COMMAND · RADAR                                                         │
│            Setups:  SETUPS · EP · IPO · FLOW                                                │
│            Proof:   LAB                                                                     │
```

| Step | Question it answers | Source (existing) | Max on screen |
|---|---|---|---|
| ① Weather | "Is tomorrow a day to act, wait, or stay out?" | regime + breadth + brake (`TopBand.tsx`, MARKET gauge) | 1 sentence, 1 gauge, 3 facts |
| ② Unusual | "Who had big buyers today, and is anything due?" | `presence.json` rows + `windowRows` | 5 rows + "+N" |
| ③ My list | "What exactly would I do tomorrow, and when am I wrong?" | pinned names + lane calls (EGE W6) + plan levels | ≤ 5 pinned |
| ④ Holdings | "Do I hold, trim or exit what I own?" | copilot / positions | open positions only |
| ✓ Done | "You're done. Tomorrow: X names to watch, Y orders to place." | summary | 1 card |

Each step ends with **Next →**. Skipping is allowed; the progress dots show what was skipped.

## 5. Vocabulary — plain words on the face, codes in hover

| Today | Face (plain) | Hover keeps |
|---|---|---|
| FLUSH / STRIKE / RECOVERY / NORMAL | Sell-off day / Bounce window / Recovering / Normal | regime code + rule |
| PRESENT / IGNITED / BUILDING | Unusual buying / Already jumped / Quietly building | tier + score |
| STALK · WATCH · "Wait: buy above" | **Watch** (one word, everywhere) | the trigger level |
| ACT | **Ready to buy** (only blue element) | registry evidence |
| STAND ASIDE | **Avoid for now** + reason | veto code |
| UNTESTED / UNPROVEN | Not yet proven | registry status, n, CI |
| R, +1R, room 1.86R | "risk ₹X → first target ₹Y (1.9× risk)" | R math |
| ADR, "wide stop 17%" | "normal daily move 3.6%" · "stop is far (17%)" | ADR value |
| RS 74 / RS63 | "stronger than 74 of 100 stocks (3 months)" | RS63/RS5 |
| EP / dEP / SNAP / U&R | Results jump / Pause after results / Bounce / Dip-and-reclaim | archetype code |
| dvz / tz / LS / DCR | "delivery 3× its usual" / "bigger orders than usual" / "bought into the close" / "closed near the high" | z-scores |
| time-stop day-3 | "exit by Monday if it hasn't worked" | rule |

One glossary file (`web/src/lib/glossary.ts`) is the only place these words live; a `?` next to any term opens its entry. Tests fail if a face string contains a banned code (list in the glossary).

## 6. Row anatomy (every list in the tool)

```
│ ▌ACUTAAS   Unusual buying · results tomorrow        ■■■■■■□□□□   Watch   risk ₹2.1k   ›
│  name      one plain reason (≤ 6 words)              strength      call    one risk    open
```

- ≤ 6 elements. Chips collapse into the one reason line (generated from the top exception + catalyst).
- Ink weight + left rule = unusual (FLASH); muted ink = context; blue = ready to buy only.
- Click / Enter / `›` opens the stock card; `p` pins to My list.

## 7. Stock card (drawer) — 3 lines, then the chart

```
┌ ACUTAAS  ₹3,793  +13.3%   Pharma › CDMO                                    [pin] [close] ┐
│ WATCH — big buyers 2 days running, results out today. Not a buy until it pauses.         │
│ If it works: above ₹3,900 · Wrong if: below ₹3,360 · Tomorrow: watch the first 30 min    │
│ Why: delivery 4× usual · bigger orders · closed near high        (more ▾ dims to normal)  │
│ ═════════════════ hero chart (unchanged: candles, footprint-coloured volume, RS) ════════ │
│ Character · Gates · Floors · Readings · Forensics   ← tabs inside the card, depth kept    │
```

The current gate cards, floors, readings and forensics move into in-card tabs below the chart (no content removed). The jargon paragraph becomes the one-sentence verdict; the codes go to hover.

## 8. TONIGHT wireframes

**① Weather** (one sentence, answer first)
```
┌ ① WEATHER ───────────────────────────────────────────────── Step 1 of 4 · Next → Unusual ┐
│  Bounce window, day 2.  Most stocks are still weak (24 in 100 rising).                    │
│  Recent dip-buys have lost money, so sizes are halved.                                    │
│  ─ gauge ─        ─ 3-day index dumbbell ─        ─ last-40 trades spark ─               │
│  What this means tonight: only names with unusual buying are worth a look.               │
```

**② Unusual** (Presence, 5 rows, results-due list as one muted line)
```
┌ ② WHO HAD BIG BUYERS TODAY ─────────────── yesterday's list: 0/29 moved, 4 fell (honest) ┐
│ ▌SHREEPUSHK  Unusual buying · results Monday      ■■■■■■■□□□  Watch   thin ₹2 Cr/day  › │
│ ▌PPLPHARMA   Already jumped 17%                    ■■■■■■■■□□  Watch   stop far 11%     › │
│ ▌SYNGENE     Already jumped 12%                    ■■■■■■■□□□  Watch   stop far 11%     › │
│  TITAGARH    Unusual buying · results tomorrow     ■■■■□□□□□□  Watch                    › │
│  KPRMILL     Bought into the close · results today ■■■■■□□□□□  Watch                    › │
│  +24 more · results due this week: 12 names ▸                                             │
│  Pin up to 5 to My list (p) ·  Next → My list                                             │
```

**③ My list** (≤ 5 pinned, each with if/then)
```
┌ ③ MY LIST — what I'd do tomorrow ────────────────────────────── 2 pinned · Next → Holdings ┐
│ SHREEPUSHK  Watch. Wait for a quiet day after results.  Wrong if < ₹xxx.        [unpin]   │
│ HCLTECH     Watch. Buy only above ₹1,403 (limit). Risk ₹1.6k. Wrong if < ₹1,364.          │
│ Orders to place tomorrow: 0  ·  Daily trade count 0/3                                     │
```

**④ Holdings** → copilot rows (hold / trim / exit) in the same row anatomy. **✓ Done**: "Done for tonight. 2 names to watch, 0 orders. Next review tomorrow after 19:00."

## 9. Accessibility and comfort (anyone)

- Contrast ≥ 4.5:1 for text (WCAG AA) in light and dark; dark FLASH wash already raised to 1.6:1 vs card — text on it must stay ≥ 4.5:1.
- Body text ≥ 14 px, numbers tabular; line length ≤ 90 characters in sentences.
- Keyboard: `j/k` move, `Enter` open, `Esc` close, `p` pin, `n` next step, `f` focus mode, `?` glossary. Visible focus ring.
- Colour never alone (glyph + word with every colour) — already the rule; extend to the tier words.
- Touch/phone: TONIGHT steps stack vertically at ≤ 768 px; EXPLORE screens stay desktop-first.
- Copy reading level: plain sentences ≤ 18 words; no all-caps sentences (headers only).

## 10. Calm states

| State | Today | Spec |
|---|---|---|
| data stale | small header text | top-band sentence "Data is from Tue; tonight's build hasn't run — everything below is yesterday's" |
| feed missing | blank or "not computed" | "Results feed missing for Dec–Jun; results-based setups are limited" (honesty layer) |
| nothing unusual | panel says nobody | "Quiet day — nothing unusual. Done in one step." + jumps to ✓ |
| hindcast poor | number only | number + plain line "the list has not been working lately — watch, don't chase" when hit-rate < base for 5 sessions |

## 11. How we measure "friendly"

| Metric | Target | How |
|---|---|---|
| Nightly routine time | ≤ 10 min, owner-timed | TONIGHT logs start→done timestamps locally |
| First-time user test | a non-trader answers 3 questions in 60 s: "is tomorrow a good day?", "which name is most unusual?", "what would you do with it?" | 3 people, notes in `design/ux_tests/` |
| Elements per row | ≤ 6 | DOM count test |
| Jargon on the face | 0 banned codes | glossary test over rendered text |
| Contradictions | 0 conflicting verbs per screen | text test: Watch/Ready/Avoid only |
| Contrast | AA everywhere | axe-core run in Playwright |

## 12. Build order (fits EGE W6 — UI wave)

| Wave | Scope | Owner | Done-test |
|---|---|---|---|
| U1 | `glossary.ts` + vocabulary swap on COMMAND, drawer, top band; banned-code test | Sonnet | 0 banned codes rendered on COMMAND/drawer; hovers keep codes |
| U2 | TONIGHT route (4 steps + Done), progress dots, Next →, EXPLORE grouping of the 10 tabs | Sonnet | screenshot vs §8 wireframes; all 10 screens reachable in ≤ 2 clicks |
| U3 | Row anatomy component, adopted by Presence, snipes, other setups, groups | Sonnet | ≤ 6 elements/row DOM test |
| U4 | My list (pin ≤ 5, persisted locally with try/catch), if/then lines, daily trade counter | Sonnet | pin survives reload; counter reads ledger |
| U5 | Focus mode (dim, not hide) + keyboard map + focus ring | Sonnet / Haiku CSS | keyboard-only run of the routine; reduced-motion respected |
| U6 | Stock card: 3-line verdict + in-card depth tabs | Sonnet | drawer ≤ 12 elements above chart; nothing removed (diff check) |
| U7 | SETUPS inversion (from audit §2.6) in row anatomy | Sonnet | page ≤ 1 screen before "all setups" door |
| U8 | Accessibility pass (axe-core in Playwright), phone layout for TONIGHT | Haiku + Sonnet | AA pass; 390 px screenshots |

Each wave: Opus reviews the diff; I take the screenshots and run the first-time-user questions myself before calling it done.

## 13. Risks

- Renaming terms breaks the owner's muscle memory → codes stay in hover and in LAB; a one-week "old name" tooltip.
- TONIGHT could feel like hiding EXPLORE → EXPLORE is one click, always visible, same screens.
- Focus-mode dimming must keep text contrast ≥ AA when not dimmed and readable when dimmed; test in dark mode.
- Fewer chips on the face loses detail at a glance → the reason line is generated from the top exception, and the full chip list is one hover away.
- Gamification can feed over-trading → rewards only for finishing the review, never for placing trades.
