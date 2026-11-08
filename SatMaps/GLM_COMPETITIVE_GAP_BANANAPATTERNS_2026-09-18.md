# Competitive gap analysis — SatMaps vs bananapatterns.com

Date: 2026-09-18 · Attribution-ID: `attr-satmaps-banana-gap-20260918-001`
Basis: the owner's audit dossier at `Downloads/Tradetm/bananapatterns-audit/` (bundle
string-verified, 2026-09-11 build `v=1789129915`) + the owner's screenshots.
Verdict up front: **the owner is right.** SatMaps has no base-lifecycle layer. The
competitor's core is a base-entity database with 40,325 bases since 1991, an x-ray
per stock, dials-over-predicate screens, and a published backtest book. That layer
was missing from our graph until Claude's G45–G52 nodes landed — which map almost
1:1 onto the competitor's verified architecture. This doc aligns those nodes with
the extracted specifics and adds what they missed.

---

## 1. Verified competitor architecture (from the audit dossier)

- **Base as first-class entity:** 40,325 bases (1991→2026), 11,188 legs, episodes
  with `outcome: live|played|rebased`; `/api/xray/<isin>` returns every base a
  stock ever formed (57 on the audited one).
- **One predicate, dials as presets:** four house screens are parameter presets
  over `scrMatch(x,S)`; combinable AND/OR. Exact dial bands extracted: VCP
  `coil .3–.9, dry .05–.9, baseWk 3–300, baseDepth 2–35, vs50 0–200, nearHigh 0–30,
  rs 70–99`; Blue sky `lvl 1–1, rs 70–99, ext −20–0`; Multi-year `baseWk 52–300`;
  IPO `listedWk 2–50`.
- **Liquidity floor users cannot dial below:** rs≥70, median turnover ≥₹5cr
  (50-session), mcap ≥₹500cr, nearHigh ≤25%, aboveLow ≥30%, trend ≥0.95 (MA150/200).
- **Entry-time snapshots:** every post-breakout measure judges the base *as it stood
  on breakout day* (`x.entry` swap) — no look-ahead, no revision.
- **Lifecycle:** Forming / Fresh breakout (cleared pivot ≤3–5 sessions) / Climbing
  (>5% above pivot) / Played out — recomputed client-side from the predicate, not
  stored. Stored verdict per stock: watch/breakout/running/exited.
- **Exit rule as a user dropdown; outcome space precomputed per variant.** Stored
  house rule: first close 8% below breakout close, or below trailing 50-DMA once
  armed — whichever first. Published book: 103 trades, 37% win, 2.36×, 20.5% CAGR,
  max 5 positions — losses published beside winners.
- **Breakout record:** every breakout of the last 5 sessions *including losers*,
  with boChg/gain/ext/boVolX/boRange/rs/vs50/turn.
- **Sector-level base-and-breakout:** 49 sectors each carry their own base/pivot/RS
  series — sectors treated like stocks.
- **Change-feed vocabulary:** 11 event types (inner_breakout, base_born,
  milestone_10/20, gave_back, refiled) as a narrative layer.
- **UX:** multi-box chart overlays tied to the active screen (box count responds to
  live dials); event glyphs ⚑squat ✕failed-poke ▲breakout ▭prior-base; auto chart
  range fitted to base length; stage-aware null messages; watchlists; anonymous
  mode tokenises names; free with email unlock.

## 2. Gap table — SatMaps today vs the above

| Competitor capability | SatMaps today | Gap verdict |
|---|---|---|
| Base-history store (40k bases, x-ray) | None — bases detected per session, not persisted | **Closed by G45 (own base store)** — adopted |
| Single base definition (pivot+stop+depth+weeks from one rule) | MA_PULLBACK mixes 10d-high/5d-low; IPO has a different rule | **Closed by G46** — adopted |
| Depth ceiling on tradeable bases | G1 gates at 2.5 ADR but keeps the row shortlisted | **Partially closed by G47** (removal + disclosed count) — adopted |
| Lifecycle stages w/ rebases | setupAge only | **Closed by G48** — adopted |
| Stage-aware radar + distance-to-pivot | Radar is family-grouped, no stages | **Closed by G49** — adopted |
| Predicate screen with dials | Fixed detectors per family | **Closed by G50** — adopted |
| Past-base chart overlay tied to the predicate | None | **Closed by G51** — adopted |
| Breakout/failed-poke/squat event glyphs | None | **Closed by G52** — adopted |
| Entry-time snapshots per breakout leg | Missing | **NEW node G54** |
| Sector-level base-and-breakout | Sector RS only, no sector bases | **NEW node G55** |
| Breakout record incl. losers (last 5 sessions) | Shortlist shows winners-ish only | **NEW node G56** |
| Exit-rule dropdown + precomputed outcome space | Fixed 2.5R/1.5R, no exit variants | **NEW node G57** |
| Change-feed narrative (base_born, gave_back…) | U5 transitions (NEW/GONE) only | **NEW node G58** (extends U5) |
| Watchlist panes / x-ray page / anonymous mode | Watchlist exists; x-ray = our S3 | Partial; no action beyond G51 |
| **What WE have that they don't (defensible):** regime-conditioned rates, earnings-filing catalysts (PIT), delivery ratio, circuit-ladder detection, outcome scorecard with published losses per family, ASM/GSM intel, beginner funnel | — | Keep and lead with these |

## 3. Adoption nodes (added to build_graph.json)

- **G54 — Entry-time base snapshots:** every breakout leg stores the base's
  measures *as of breakout day*; post-breakout dials judge that snapshot.
  Dep: G45.
- **G55 — Sector-level base-and-breakout:** compute bases for the 49 industry
  groups exactly like stocks; sector cards gain pivot/base-duration/breakout
  states. Dep: G45.
- **G56 — Breakout record including losers:** last 5 sessions' breakouts with
  boChg/boVolX/boRange/close-in-range on the radar's own shortlist universe.
  Dep: G45.
- **G57 — Exit-rule dropdown + precomputed outcome space:** played-out variants
  (8%-below-breakout-close / below-50DMA / ADR-trail) precomputed per shortlist
  name; the drawer shows outcomes per selected rule. Dep: G46, G33.
- **G58 — Change-feed vocabulary:** extend U5 transitions with base_born /
  inner_breakout / gave_back / refiled events rendered as a narrative line on S3.
  Dep: G48.

## 4. Honest strategic notes

- **Corpus asymmetry:** their 40,325 bases since 1991 vs our 128 sessions. We do
  not catch up on depth; we differentiate on conditioning (regime × earnings ×
  delivery × circuit microstructure) and on the beginner funnel they don't have.
- **Their published book (37% win, 2.36×) is the bar for our G33/G34 runs** — same
  honesty shape, and our first G33 acceptance test should produce an equivalent
  published table for our own families.
- **Legal posture:** their ToS forbids scraping/redistribution; everything adopted
  here is *feature analysis* implemented from our own bhavcopy data — no content
  copied. The dossier stays in Downloads/Tradetm, outside this repo.
- **Unverified residues:** "Building its Nth base" exact copy, authenticated-side
  features, and exact dial bands are snapshot-specific (their thresholds drift with
  daily rebuilds).

Attribution-ID: attr-satmaps-banana-gap-20260918-001
