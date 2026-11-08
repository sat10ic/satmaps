# Author "Page 4: Live 09:15–09:30 Execution Sentinel & Position Monitor" → beginner version

Source: owner-pasted author wireframe, 2026-11-08. Verdict: adopt the three jobs (opening check on planned names, open-position manager, end-of-day hygiene) and the safeguards (gap veto, timed busted window, day-1 squat cut, 15-minute shakeout protection, vertical-run switch). Replace the surface: no rule ids (W4.25, R47, W2.24), no `DCR 0.86`, `RVOL 215%`, `x = 1/(m+1)` in body text. It lands on **HOLDINGS** (the manage step) as its **live mode**, with the planned names from TONIGHT/SETUPS in the opening panel; phone width first, because this screen is read at a day job.

Two rules the author left implicit, made explicit:
1. **Every row ends in one sentence the owner can act on from a phone** ("Sell a quarter now", "Do nothing", "Blocked: gapped too far"). Numbers support the sentence; they never replace it.
2. **The tool never places, modifies or cancels an order on its own.** "Armed", "GTT set", "Filled" describe broker state read back from Dhan; any action is a tap the owner makes, after Dhan re-authorisation (owner item) and an explicit OK for order routing. Until then the buttons read "Copy order" / "Copy stop".

Data status (Certain): positions and plans exist (EOD); live quotes, 15-minute bars, fills, GTT state all need Dhan re-auth and the intraday wave (W9, parked). The screen therefore ships with a visible mode word: **"Live mode: off (log in to Dhan)"** and renders the same rows from last close, labelled "as of yesterday's close". No simulated live numbers.

## 1. Header → "TODAY'S GUARD RAILS" (one line + one bar)

| author | beginner version | hover keeps | data |
|---|---|---|---|
| `SENTINEL LOCK: Locked to Pre-09:15 Watchlist (No new off-list ideas >12:00 IST, W4.25) \| Operator State: NEUTRAL` | **"Your list is locked for today. Anything new after 12:00 waits for tomorrow's list."** + a small chip **"you: calm"** (operator state in words; owner sets it) | W4.25 text, operator-state id | have (rule); operator state = owner input |
| `RISK GOVERNORS: Profile=ULTRA_HIGH (2% Risk, 12% Heat) \| Open Heat: 6.4%/12% \| Day P&L: −0.40R (Lock @ −2.0R W5.22)` | one bar **"Open risk 6.4% of your 12% limit"** with the day's P&L as a marker **"today −0.4 of a trade's risk; trading stops for the day at −2"** | profile numbers, W5.22 | partial (heat from positions; day P&L needs live) |

## 2. Opening sentinel → "THE FIRST 15 MINUTES: YOUR PLANNED NAMES"

One card per planned name; at phone width the card is the whole row.

```
QUADFUTR   tight entry ₹428 · wrong below ₹409.65
[15-min sparkline: open 426.50 → low 425.10 → now 428.85, volume bar 2.2× usual]
GO — opened strong: held yesterday's close and took out its high. Filled 584 shares at ₹428.40 (0.09% past the buy point). Stop order at the broker: ₹409.65 ✓
```

| author cell | beginner cell | hover keeps | data |
|---|---|---|---|
| PLANNED ENTRY & SHADED STOP (Piv ₹428 / Max ₹434.40 / Stp ₹409.65) | **"tight entry ₹428 · do not chase above ₹434.40 · wrong below ₹409.65"** | pivot, R47 cap, stop construction | have (plan) |
| 09:15–09:30 O/L/C | a 15-minute sparkline with the three values on hover | O/L/C | needs live (Dhan) |
| 15m RVOL 215% · Gap +0.54% (<5%) · DCR 0.86 | **"volume 2.2× usual · opened up 0.5% (fine) · closed near its high"** | RVOL, gap %, DCR definition and thresholds | needs live |
| STRONG START PASS: held > prior close & took H | verdict word **GO** + sentence **"opened strong: held yesterday's close and took out its high"** | Manas Strong Start rule | needs live |
| VETO — RUNAWAY GAP: +6.10% (>5%) ruins R:R | **BLOCKED** + **"gapped up 6.1%: too far from the buy point, the risk no longer pays. Wait for it to rest or pull back."** | W2.24 / Manas §48, the 5–6% rule | needs live |
| BUSTED RECLAIM ARM: breached ₹1040 & reclaimed in 1 bar; window 16m/45m; limit ₹1042.50 valid until 10:00 | **ARMED** + **"dipped under ₹1,040 and bounced back inside a bar. Buy order at ₹1,042.50 is live until 10:00, then it expires."** + a 45-minute countdown ring | Busted rule, window | needs live |
| `[FILLED 584 sh @ ₹428.40] Dist +0.09% (<=1.5% R47 OK) Broker GTT Stop @ ₹409.65` | **"Filled 584 shares at ₹428.40 (0.09% past the buy point). Stop order at the broker ✓"** | fill audit W2.23 | needs Dhan |
| `[ORDER BLOCKED — W2.24]` | **"Blocked by the gap rule"** | id | — |

## 3. Position monitor → "WHAT TO DO WITH EACH POSITION"

One card per position with a **ruler** (stop · entry · now · trail line) and one directive sentence.

| author row | beginner card | hover keeps | data |
|---|---|---|---|
| ELECON Day 9 · entry 612 · stop 594 · now 684.50 · +4.02R · EXTENDING · DCR 0.78 · Sakata: sell 25% @ +4R to bank +1R · 20MA 638 / emergency 629.5 · `[TRIM 25% (120 sh) NOW]` | ruler stop 594 — entry 612 — trail 638 — now 684.50; **"Up 4× your risk (+11.8%). Sell a quarter now (120 shares) to bank one risk-unit; keep the rest while it closes above its 20-day line (₹638). Emergency exit ₹629.50."** | +4R rule x = 1/(m+1), 3-bar swing low, DCR | positions have; live price needed |
| PENNARIN Day 1 · −0.45R · DCR 0.18 · weak close · squat alert in CHOPPY: cut 50% if 15:15 < ₹195 | **"First day is weak (−0.45 of your risk, closed near its low) in a choppy market. If it is still below ₹195 at 3:15, sell half. Stop stays ₹190.85."** + a 3:15 reminder chip | Sakata squat matrix, DCR ≤ 0.25 rule, 2×15m close test | needs live |
| LTFOODS Day 6 · +0.78R · 15m shakeout · opened < 10EMA · held 09:15–09:30 · new pivot low ₹391.20 · GTT ₹390.85 | **"Dipped at the open and recovered. Nothing to do; stop moved up to ₹390.85 (under the opening low)."** | Pryzby 15-minute rule | needs live |
| SYRMA Day 14 · +6.88R · vertical +22.4% > 5EMA · 4-bar surge +26.4% · switched 20MA→5MA · sell 60% · trail 40% on 5MA · emergency ₹668 | **"Vertical run (+26% in 4 days). Sell 60% into strength today; keep 40% while it closes above its 5-day line. Emergency exit ₹668."** | climax rule, 5MA switch | needs live (EOD fallback: yesterday's close) |

Column words for the card header: **Day N · bought ₹… · now ₹… · up/down x× your risk (±y%)**. "R" renders as "× your risk" everywhere; the letter stays in hover.

## 4. Hygiene sweep → "SAFETY CHECKS" (four ticks, no telemetry)

| author | beginner version | data |
|---|---|---|
| `08:50 Dhan Token & Static IP Heartbeat: VERIFIED` | **"Broker connection: OK"** / **"Broker connection: log in needed"** (status word only; never token, IP or expiry details on screen) | Dhan status call (after re-auth) |
| `Broker GTT Audit: 4/4 Open Positions Protected` | **"Stop orders at the broker: 4 of 4 positions protected"** (red word if any missing) | Dhan GTT list |
| `Unmonitored Hard-Stop Floor: 0.98 × EMA10 Active` | **"Backup stop while you are away: 2% under the 10-day line"** | rule | have (rule) |
| `15:30 Stale Intraday Order Sweep: SCHEDULED` | **"Unfilled day orders are cancelled at 3:30"** | W5.26/W8.26 | needs Dhan |

## 5. Where it lands

- **HOLDINGS** (manage step) gains a mode switch **Live / As of close** at the top. Live needs Dhan; otherwise the same cards show close data and the directive sentence computed from the close ("if it opens below ₹195 tomorrow…").
- **Alerts**: the sentences in §2 and §3 are the alert texts (phone notification or the app's attention level), unchanged wording.
- **No auto-orders** in this wave: buttons are "Copy order" / "Copy stop"; "Send to Dhan" appears only after the owner's explicit OK and re-auth, and never auto-presses.
- **Executors**: the HOLDINGS brief carries this file; the 15-minute sparkline, countdown ring and ruler are the three visuals to build; everything else is sentence + hover.

## 6. Kept out of body text

Rule ids (W-, R-, §), DCR, RVOL, EMA periods as bare numbers, "R" as a unit, model names. All in hover and the registry.
