---
template: doc
theme: blueprint
lang: en
title: 05 The night-shift AI and the rulebooks
subtitle: Spec sections 5, 6, 7, 8, 10 and 12.3
---
Python does all the safety maths. A local AI does one job at night: it reads exchange PDF notices. The AI never touches your risk.

## The night-shift PDF intern

**Analogy:** an intern who reads hundreds of exchange notices after dark and leaves a neat summary on your desk. The intern never signs a cheque.

The spec splits the day into windows.

```flow LR
(18:00 to 21:30 Evening research) -> Python grades shares and the AI reads PDFs
Python grades shares and the AI reads PDFs -> (Trade plan with names, triggers, stops, sizes)
Trade plan with names, triggers, stops, sizes -> (09:00 to 09:30 Opening: Python only, no AI)
09:00 to 09:30 Opening: Python only, no AI -> (09:30 to 15:15 Quiet day: only alerts)
```

| Window | Who works | Status |
| :-- | :-- | :-- |
| Evening research | Python grades. The AI reads filings | warn PARTLY BUILT |
| Opening 15 minutes | Python only. Zero live AI calls | no PLANNED |
| Quiet day | Locked to your morning list. No new ideas after midday | no PLANNED |
| Closing hygiene | Cancel unfilled day orders at 15:30 and audit fills | no PLANNED |

## What the AI may and may never do

```callout err The one-way risk boundary
No AI model can ever change your risk settings, share counts, stop prices, or promote a rule to live use. All risk maths runs in plain Python code.
```

| The local AI may | The local AI may never |
| :-- | :-- |
| Read exchange PDF notices and fill a data form | Change a stop price or a share count |
| Comment on a chart (later, once a rule is proven on live paper) | Predict price from raw price history |
| Write a pre-mortem note for a trade | Promote a rule to live trading |

| Item | Status |
| :-- | :-- |
| The one-way boundary rule | ok BUILT |
| Chart commentary by a vision model | no PLANNED (parked) |
| A local AI runtime installed on the PC | no PLANNED |
| Reading exchange notices into a form | no PLANNED |

## The five-sprint roadmap

The author tests one change at a time, so a win has one clear cause.

```timeline
Sprint 1 | Exits | Compare five ways to leave a trade. Try to lift the average win above 2.2 to 2.5 times the risk
Sprint 2 | Entry and graded list | Race the 0-to-100 card against the old checklist on frozen paper trades
Sprint 3 | Weather sensors | Mood length, herd share, calm-before-jump
Sprint 4 | Big-buyer cost and order news | Test the six-month cost price and the order-win study
*Sprint 5 | Sizing | Compare the three sizing profiles across every choppy stretch since 2011
```

| Sprint | Status |
| :-- | :-- |
| 1 to 5 | no PLANNED |

The ledger marks each sprint as not built. The lab screen does not show results yet.

## The four rulebooks

The spec sorts 655 rules from four rulebooks. The first three are traders' books. The fourth is a market-profile book.

```kv cols=2
Ryan Wright ledger: 420 rules
The Trader's Handbook: 122 rules
Pinpoint Trading (Pryzby): 66 rules
Mind Over Markets (Dalton): 47 rules
```

Wright's book runs the process rules. These cover the daily loss lock, a hard stop on averaging down, and writing the plan before the open. The Handbook holds setups and exits. Pryzby holds classic patterns and traps. Dalton holds the daily auction.

Each rule has a code such as R42 or W4.25. A rule's code tells you which book it came from.

| Item | Status |
| :-- | :-- |
| A rule-coverage table on the lab screen | no PLANNED |
| The 256-item audit ledger and its conflict fixes | ok BUILT (a document) |

## The self-audit overrides

The author stress-tested the plan and added three overrides.

1. **Wait for intraday data.** Minute-level ideas wait until the broker login works again. Status: no PLANNED.
2. **Do not slice the data too thin.** Telling a 55% win rate from 50% takes about 380 independent trades. A cell with too few trades gets the label `INSUFFICIENT-N` (not enough trades). Status: no PLANNED.
3. **Clean the 2022 test data.** The spec wanted to clamp odd price jumps in the 2022 simulation. The audit rejected this: clamping big real days rewrites true prices. The simulator already handles splits another way. Status: no DROPPED.

## Order wins in small companies (Reg 30)

**What it is:** SEBI rule Regulation 30 makes a company announce a material event fast. An order win is one such event. These notices arrive as PDF files, not neat data.

**Why it matters:** most big funds and robots watch the 500 largest companies. About 2,300 smaller companies get almost no analyst attention. A large order for a small company can move its price before anyone reads the PDF.

**Analogy:** the night intern finds a big contract in a small company that nobody else is reading.

SatMaps compares the order size with two yardsticks: the company's market value, and a year's sales (scaled by how long the order takes to execute). A big ratio means a real shock.

The test has four arms: a random control, a keyword search, the AI alone, and the AI plus the share's chart shape. The rule to pass is strict. It needs a net gain after costs, a strong statistic, a false-discovery check, and enough orders that you could really buy.

| Item | Status |
| :-- | :-- |
| Reading the filing into structured data | no PLANNED |
| Order size versus market value and sales | no PLANNED |
| Four-arm study | no PLANNED |
| Order-win row on the evening list ("Being tested") | no PLANNED |
| The original author code for this study | no DROPPED |

The author's own module for this study was not adopted. The team covers the same aim with its existing study code.
