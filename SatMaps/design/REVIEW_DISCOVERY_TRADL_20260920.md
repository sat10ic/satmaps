# Review — tradl.in stock-discovery: what to pick up (and what to leave)

Attribution-ID: attr-satmaps-discovery-review-tradl-20260920-170
Date: 2026-09-20 · Reviewer: Hermes (logged in, live review) · Owner question: "anything good to pick up from there?"
Screens: captured from the live page (Discovery - Tradl AI; market data stamp 5:48 pm).

## What it is

A quant screen library (50 public screens, category tabs: Chart Patterns / Momentum & Technical / Multi-Factor / Price & Volume Action / Technical Indicators / Value & Quality) plus a **Leaderboard** that ranks stocks by **how many screens they appear in** ("14 screens" pill). Per-row: TICKER · SCREENS · PRICE · 1D/1W/1M/1YR · **Q/V/M/G** factor letters (color-coded). Right rail: "Hot Stocks Today" movers with screen counts. Screens catalog shows each screen's members with **"SINCE FEATURED IN" (date + time the stock entered)**; promotional "set alerts on screens (added/removed)"; "Ask AI" natural-language queries (their core pitch).

Full per-screen condition text for all 50 public screens (verbatim + quirks flagged): `design/TRADL_DISCOVERY_SCREENS_20260920.md` (attr-satmaps-tradl-screens-20260920-171).

## Adopt (fits the SatMaps grammar)

1. **Confluence count as a sort key.** Their best idea: a name's strength read as *how many independent detectors fire on it*. SatMaps already owns the raw material — the v1 payload `setups` array per symbol. Board tickets get `N of M detectors` with the **list auditable** (open it, see which fired). A fact, never a score, no weighting. Data: E1 `detectorHits` (steered into the running slice).
2. **Change feed.** Their "added/removed from screens" alerts → our nightly `CATALYSTS TONIGHT` block gains a **"changes since last session"** clause (entered/left HAND, new EP/IPO/deal). No push channel needed; the dispatch is our channel.
3. **Entry timestamps.** "SINCE FEATURED IN" → persist `first_seen_session` per name per detector in the nightly era (snapshots/journal are append-only already); render `in HAND since 09-16 (3 sessions)` when derivable, else omit.
4. **Freshness stamps** — "Market data as of 5:48 pm" / "Refreshed: Sep 18, 6:05 PM" — we already carry asof discipline; keep it visible exactly like this.

## Adapt (do not copy)

- **Q/V/M/G letters**: color-only cues, meaning hidden — violates our no-color-only rule and adds scoring risk. We keep numbers + words on the card (ADR/rVol/RMV/T2 grid), not letter badges.
- **Screen-count pill**: opaque — it counts *popularity-weighted user screens* with hidden criteria. Ours counts **defined detector families** with the list one click away. Same glance value, auditable.

## Reject (scope)

- "Ask AI" free-text queries (un-auditable prose; revisit only if it ever becomes a deterministic filter *compiler*), community screens (solo tool), push alerts (no channel; nightly dispatch covers it).

## Weaknesses we avoid

Color-only factor letters; hidden screen criteria; opaque counts; alerts as the only change surface (we put changes in the dispatch).

## Integration points (already wired into the build docs)

- E1 (running): `detectorHits {n, list}` + universe detector-frequency in meta.
- E2: `N of M detectors` chip + sort on the board; the list opens.
- Nightly era: `CATALYSTS TONIGHT` + "changes since last session"; `first_seen_session` persistence (V22-era item).
