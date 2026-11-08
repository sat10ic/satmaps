# UX director audit: every screen, real 4 Nov data (2026-11-05)

Owner: "are you also having our ux director hat on? work on this regard has been very shabby."

Method:
- all 12 tabs rendered at 1600×1000 on the 4 Nov nightly build (dev server :5198);
- each screen judged against "what can't the user do here?", the honesty layer, layman-readability, the holistic market model, and the brutalist identity;
- no screen removed or merged (owner rule).

Verdict: **Certain, it is shabby.** The research says where the edge might be, but the screens still answer every question with "watch only / 0 ready / not yet proven". The market read contradicts itself, and the flow and sponsorship analysis appears on no screen.

## Systemic failures (ranked)
| # | Failure | Evidence (screen) | Why it matters |
|---|---|---|---|
| S1 | **No answer to "what do I do tomorrow?"** Every tab ends in 0 READY / watch-only. PROMISING-IN-STATE cells are surfaced nowhere: IPO SHALLOW_NARROW (+0.68 ADR chop, +1.12 expansion), EP 8–12% in CHOPPY, Sakata Stage-2 in EXPANDING | TONIGHT "29 unusual · 0 ready"; COMMAND "READY TO BUY TONIGHT: 0"; LAB "IPO window: STUDIED, NOT LIVE · no lane ledger" | the tool's purpose (edge → action) breaks at the last metre |
| S2 | **Forward paper is half-broken (data bug, P0).** EP lane: 74 of 141 frozen decisions UNRESOLVABLE ("entry/stop missing or the stop is not under the entry"); WASHOUT 9 of 19. Decisions exist only for 2 Nov and 5 Nov, so 3–4 Nov were lost to failed nightlies | `design/data/lane_ledgers/EP.jsonl`, `WASHOUT.jsonl`, `design/data/decisions/` | forward paper is the only clean judge; it is silently starving |
| S3 | **The regime story contradicts itself.** Header: "EXPANDING · bounce · day 7 after flush · **15 setups off (need EXPANDING)**", a bug, since the state *is* EXPANDING. Four vocabularies on one product: EXPANDING/CHOPPY, FLUSH/BOUNCE/…, RECOVERING (SETUPS), "strike day". EXPANDING headline beside "39 in 100 rising: weak". The holistic read (large-cap-only FII short-covering rally, small caps −3% in a month) is nowhere | TONIGHT, MARKET, COMMAND, SETUPS, HOLDINGS headers | the user can't tell whether to press or sit |
| S4 | **The flow/macro layer is missing.** MARKET shows one number, "FII CASH NET ₹7,284 cr", with no DII, no trend, no FII futures positioning (long share ~11%, covering since 27 Oct), no Nifty-vs-Smallcap spread, no MF/insurer block buying | MARKET | the owner asked for this depth; it lives only in docs |
| S5 | **Sponsorship (L5) is absent from stock rows.** No FPI/MF QoQ change, block buyer, delivery z or ticket z chips on IPO, COMMAND or SETUPS rows. IPO rows say NOT YET PROVEN next to a class that is PROMISING; "Expired" still shows on IPO names (H4) | IPO, COMMAND | the strongest discriminator we have isn't shown |
| S6 | **Contradictory honesty labels.** RADAR headline "3 themes are rolling over" above rows badged TRENDING. LAB rungs "FAILED" with paper N = 0 (the failure came from a history study, which isn't said). "Engine tonight" bar shows MANAS 460 / UMANG 86 / SAKATA 241 / CHHIRAG 57 with no unit | RADAR, LAB, TONIGHT | labels erode trust |
| S7 | **Layout defects at 1600px.** MARKET hero headline clipped ("EXPANDING · bounce · day 7 after…"). LAB lane IDs overprint the rung badge (`CHHIRAG:CHHIRAG_AVWAP_POCKET_TAG`). TODAY "Water Supply & ManagementINFLOW" collision. TONIGHT about 60% empty canvas. COMMAND radial chart leaves a large dead area | MARKET, LAB, TODAY, TONIGHT, COMMAND | "shabby" is literally visible |
| S8 | **Jargon and raw IDs.** "W3 index ▲ +4.10% vs cut −2.45%", "R81 / R83", "HVC reclaim", "Base ON base", "Recursion", "fired 460", "Legacy dip-buy timeline", "sizes ×0.5: not a strike day", raw lane IDs | TODAY, MARKET, TONIGHT, LAB | layman-readable rule broken |
| S9 | **Overload.** The TODAY sort dropdown has 18 options. The MARKET setup grid lists 4 teachers × ~10 setups with raw fire counts (HVC reclaim fires on 226 stocks, so it is not a filter) | TODAY, MARKET | fine-tune (group/collapse), never remove |

## What works (keep)
- EP headline: "81 jumped, 20 still hold, 38 in 100 give it all back".
- The IPO dot strip.
- The MAP treemap and the FLOW coiling treemap.
- SETUPS "how to buy now" plus the funnel gates.
- LAB maturity ladder honesty ("0 of 43 lanes passed").
- The brutalist type and grid.

## Fix waves
**UX-P0 (data truth + the decision):**
1. EP/WASHOUT lane decisions must carry an entry and a stop below it. Fix the producer, add a test, and append a LAB note on the lost rows.
2. Lanes freeze even when a later nightly step fails, and missing decision days show in LAB.
3. One regime vocabulary:
   - the router state (EXPANDING/CHOPPY) + phase is the headline;
   - FLUSH/STRIKE/RECOVERY becomes a sub-label explained in plain words;
   - fix the "need EXPANDING while EXPANDING" bug.
4. **TONIGHT decision strip:**
   - one holistic sentence (router + breadth + large-vs-small 1-month spread + FII futures long-share trend);
   - then, per lane, its candidates tonight with the evidence word (PROMISING-IN-STATE as **PILOT/WATCH**, never blue).
5. IPO: open the lane ledger; show the Chhirag class and the evidence word per row; fix H4 "Expired".

**UX-P1 (depth):**
- MARKET flow panel, a visual per the advanced-viz rule:
  - FII index-futures long-% line with its bottom decile shaded;
  - FII vs DII 20-day net bars;
  - Nifty 50 − Smallcap 250 spread;
  - MF/Ins block buys strip.
  - Labelled "context, not a trigger".
- Sponsorship chips on stock rows: FPI↑ MF↑ BLOCK DELIV-Z.

**UX-P2 (polish):**
- the S7 layout fixes;
- the S8 plain-word pass, with jargon behind hover;
- grouping for the S9 TODAY sorts and MARKET setup grid;
- RADAR headline/badge agreement;
- LAB: "FAILED in history study (link)" vs "FAILED live".

## Wireframe for owner approval: TONIGHT decision strip (UX-P0 #4)
**Kill list:** none. The strip replaces the empty canvas below step 1. Panels and steps are unchanged; "Engine tonight" gains units.

```
┌ TONIGHT · 4 Nov ─────────────────────────────────────────────────────────────────────────┐
│ MARKET: CHOPPY for small/mid · large caps lifting (FII covering shorts)                   │
│  Nifty50 +6.2% vs Smallcap250 −3.0% (1M) · 39/100 in uptrend · FII futures long 11% ↑      │
│  → favour liquid pullback reclaims; skip small-cap breakouts            [why ▸] [context]  │
├──────────────────────────────────────────────────────────────────────────────────────────┤
│ LANE                     TONIGHT   EVIDENCE                         ACTION                  │
│ IPO shallow-narrow base   2 names  PROMISING-IN-STATE (chop +0.68)  PILOT 0.25× · BONFIG ▸  │
│ EP 8–12% gap, day 3–8     3 names  PROMISING-IN-STATE (chop D20 +3.9%) WATCH · PARAGMILK ▸  │
│ Pullback reclaim (A1)     5 names  UNTESTED in R3 yet               WATCH                   │
│ Washout dip               1 name   CONTRADICTED live (−0.58R)       STAND ASIDE             │
│ Presence / unusual       29 names  attention only                   WATCH LIST ▸            │
├──────────────────────────────────────────────────────────────────────────────────────────┤
│ Forward paper: 2 of 4 decision days frozen this week · 74 EP rows unresolvable (fixing)    │
└──────────────────────────────────────────────────────────────────────────────────────────┘
```

**Element manifest:**
- 1 state sentence + 1 numbers line + 1 implication line;
- one row per lane: name, tonight count, evidence word with its number, action word;
- ink only. Blue appears only if a lane is PROVEN and ACT, which today is none.

Done-test per wave: before/after screenshots of every touched tab at 1600×1000 on real data, element-by-element against this table, zero blue outside ACT, and no screen or panel removed.
