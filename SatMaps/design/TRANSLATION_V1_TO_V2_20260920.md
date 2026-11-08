# Translation — How the built v2 desk realises the v1 analysis

Attribution-ID: attr-satmaps-translation-v1v2-20260920-045
Date: 2026-09-20 · Author: Kimi (self_reported, terminal) · read-only mapping, no code touched

**Correction to my prior summary:** there are **no `D01`–`D04` nodes** in the real board. The living graph
(`build_graph_v2.json`, 40 nodes, canonical) is a **V-series**: V00A–V27 + parked V90–V96. The desk surfaces and
tiles I described exist as **implementation inside V12–V18**, not as separate numbered nodes. This doc maps by
**node id + title**, verified against the JSON.

Status today: V00A–V18 **DONE** (incl. V00E honest-state + V00F style contracts, V25 Live Monitor).
**TODO: V19, V20, V21, V22, V23, V26, V27.** PARKED: V24, V90–V96.

## A. Vision sentence → node

| Vision claim (VISION_V2) | Where it lives | Node(s) |
|---|---|---|
| "Under 60s: trade or not, what, how much — prove why" | EOD Desk + honest cohort + no-trade states; candidate rows | **V12, V13** |
| "One funnel (6 pillars), not four tabs" | Stack funnel → candidate rows; disclosure tiers | **V12, V00C** |
| Beginner = guided story / Pro = same funnel denser | disclosure + production approval rendering | **V20, V00B** |
| Progressive disclosure as law (T0/T1/T2) | desk component + interaction grammar; accessible T2 histories | **V00C, V18** |
| Data/feature/contract/view layers; no-orphan rule | versioned data contracts; module gates | **V00D, V04** |
| "No feature ships without pillar + T-tier + calibration label" | frozen experiment ledger + promotion state machine | **V07** |
| Kill list (tickers, ribbon triplicate, 9-badge cards, emoji-as-meaning) | desk component grammar replaces them | **V00C** |
| Migration = cutover, not coexistence | release gate + cutover only after core gate | **V22, V23** |

The six pillars (ENVIRONMENT→THEME→BASE→FRESH+INST→TRIGGER→RISK): **THEME** = V14 theme/regime context;
**BASE/FRESH/TRIGGER** = composites feeding V13 rows; **RISK** = V01/V02/V03 policy layer; **ENVIRONMENT** =
regime in V14 + the G1–G5 honest states (V12/V14/V00E).

## B. Feature matrix → nodes

| Feature-matrix item | Disposition | v2 node |
|---|---|---|
| COIL (G62, RMV-slope G71, inside-bar G55) | absorbed → versioned experimental evidence | **V08** |
| ACCUM (G63, reactor-divergence G72, net-pressure G73) | absorbed → activity/distribution evidence | **V09** |
| THRUST + base (G64) | absorbed-**corrected**: honest local range gauge replaces closed-source ADRMAX | **V10** |
| Edge Stack (G66) | absorbed-corrected: evidence summary **cannot authorise** a trade | **V13, V20** |
| Beginner Stack tab (G67) | absorbed: Stack is home in both densities | **V12** |
| Quadrant (G74) | absorbed-rescoped: begins as a **Board lens**, not a 5th screen | **V14** |
| RMV/activity drawer histories (G75) | absorbed: exact accessible T2 histories | **V18** |
| Wide-base gate (G47), young-listing badge (G61) | absorbed into candidate rows + scenario badges | **V13, V26** |
| Gap-through / T2T / ASM honest states (G4,G5,G6,G10) | absorbed into scenario matrix | **V16, V26** |
| Sizing liquidity veto (G68) | absorbed-corrected → fail-closed sizing | **V01** |
| GSM/ASM gate (G69) | absorbed → effective-dated surveillance eligibility | **V02** |
| Regime risk governor (G70) | absorbed-corrected: policy centralised, defaults owner-gated | **V03, V91** |
| Calibration harness (G53) | replaced-expanded → replay + execution + ledger + H1–H7 | **V05, V06, V07, V11** |
| Earnings dual-tag (G34) | absorbed → 20-session observation before any flip | **V21** (TODO) |
| A11y / screen-reader / colour-blind (G37) | absorbed → final-surface gates | **V19** (TODO) |

**The four composites (COIL/ACCUM/THRUST/BASE) are now "versioned experimental evidence" (V08–V10), not displayed
scores.** That's calibrated-not-opinion enforced structurally: they exist, they're evaluated (V11 H1–H7), but they
cannot render as an approved signal until promotion clears V07.

## C. Genuinely new vs my v1 analysis

1. **Honest-state matrix is a first-class release blocker.** G1–G5 (happy / no-trade / thin-data / stale / unsafe)
   are not a footnote — V26 (TODO) exists purely to prove the desk renders all of them correctly.
2. **Eligibility vs opportunity is a typed separation (B4).** A stock can be a great setup and ineligible to trade
   (GSM/ASM/liquidity); the UI must say both, never merge into one green score. Kills the v1 "confidence green on an
   untradeable name" bug by construction.
3. **Live Monitor (V25, DONE)** — a declared-plan watcher with an explicit no-order / no-broker boundary. Pre-market
   ON/OFF/ADJUSTED without becoming a trading terminal.
4. **Blind Replay / AAR (V15/V16, DONE)** — decide-before-reveal on frozen bhavcopy, logged. The gamified "game core"
   that doubles as the hindsight-bias control.

## D. Parked by design (not dropped)

| Item | Node | Why parked |
|---|---|---|
| Career/XP overlay | V24 | gamification-on-outcome risk; off-by-default, owner decision |
| Cash/leverage + risk defaults | V91 | your money policy — no agent may hard-code it |
| Live Fyers / intraday | V95 | separately scoped, needs live contract |
| Game-mechanics constants | V96 | owner-approved sources required |
| Deeper filings backfill | V94 | owner-approved scope |

**Owner-decision conflict to resolve** (per REPORT_PRODUCT_DIRECTION_AUDIT_20260920): the full-game plan
(`~/.hermes/plans/...full-game-build-trading-desk.md`) proposes **unparking V91/V96** and hard-coding ₹1.5L capital /
position caps / heat into `desk_contracts.js`, and building position-muster / trailing stances / discipline
scorecard into `desk_gameplay.js`. The board keeps V91/V96 **PARKED and owner-gated**. The audit's verdict: the
position-management (sell-side) loop should not precede the discovery/entry/exit core, and none of it should ship
without your explicit call. **This decision is yours and currently unresolved between code and plan.**

## E. What my v1 analysis got absorbed into — honestly

- **PART H plain-English brief / Dispatch** → realised as the honest cohort + no-trade desk copy (V12/V14); the
  single nightly 3-sentence brief is folded into V12 rather than standing alone.
- **RTS/atlas game direction (PART J/K, SPEC_RTS_GAME)** → the diegetic desk kept the turn structure, fog-of-war
  honest-states, and bias controls, but the medieval/fantasy skin was **explicitly rejected** (plan §2.3:
  institutional terminology only — no knights/HP/spells). Interaction game-feel survived; the theme did not.
- **Edge Stack as a 6-checkbox authoriser** → deliberately de-fanged: it summarises evidence, never says "buy."
  Correct per the no-advice rule.

## F. Open items (mine to flag, not close)

1. **V06A drift risk** — tile math mirrors V12/V13 with frozen data and no shared import; will diverge as V12/V13
   evolve. Fix = import the same computation functions, freeze only fixtures.
2. **Pillar icons / fixed strings** — P04 pins strings but no icon system specified; lock before freehand invention.
3. **EP/regime live branches** — V07 live EP-reaction and P05 regime-multiplier lack live proof; verify before the
   storyboard is treated as spec.
4. **focus_ring 0** — keyboard focus hidden by default, deferred to V19 a11y pass; don't let it be forgotten.

---

Risks: **Certain** — node inventory, statuses, requirement_map, legacy_absorption read directly from the JSON; the
V91/V96 conflict read from the product-direction audit + plan. **Likely** — the D01–D04 framing in my earlier reply
was my error, corrected here. **Unverified** — I did not re-run `verify_rts_game.cjs`; DONE statuses are taken from
the board + reports, not re-executed. The V91/V96 unpark decision is yours — I recommend keeping the
discovery/entry/exit core first and only then opening position management, per the audit.

