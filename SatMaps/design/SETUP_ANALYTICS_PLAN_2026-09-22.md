> **Status (2026-09-26): HISTORICAL.** Canonical plan: `SATMAPS_MASTER_SPEC_2026-09-26.md` (see its §9 index).

# SETUP ANALYTICS — "what has worked in India" (plan, 2026-09-22)

Owner ask (verbatim intent): plan the analytics + an HTML layer showing the **short-term / mid-term / long-term trend of
each setup across different market conditions**, visualized well, **to shortlist what has worked in India historically**.
This is the pay-off layer of DATA-16Y: the panel exists to answer exactly these questions.

## 0. Shapes of the answer

- **Per setup family** (the live tool's families: `EP`, `IPO`, `PULLBACK`, `SQUEEZE` — the families the card and the
  track record already speak).
- **Per horizon** — short `1D/3D/5D` · mid `10D/21D` · long `63D/126D`.
- **Per market condition** — the regime axis (BULL / CHOP / BEAR from `regime_16y`) + `unclassified` for the
  pre-2026-03-09 era (hatched, disclosed, never blended) + optional vol tercile (`vol_ratio`) and breadth-slope sign.
- **Metric** — the house metric is **R**: the plan's own stop distance defines 1R, so outcomes are comparable across
  stocks and eras. Report median R, hit rate, n, p10/p90, MFE/MAE. Never a bare average without n.
- **The trend visual** — per setup: three expectancy sparklines (short 5D / mid 21D / long 63D) across 2010→2026,
  plus a year×setup heat strip: "is the edge there, decaying, or era-specific?"

## 1. Inputs

| Input | State | Role |
|---|---|---|
| `history/panel_16y.parquet` | ✅ built (6.92M rows × 52 cols: as-of indicators + fwd/mfe/mae) | the raw substrate |
| `history/regime_16y.parquet` + `history/breadth_16y.parquet` | ⏳ in flight | the condition axis |
| setup detectors in `build_theme_matrix.py` + `tools/build_track_record.py` | exist | the family tagging rules — **reuse, don't reinvent** |
| `design/data/track_record*.json` (published 130-day record) | exists | the overlap cross-check |

## 2. Phase S1 — the historical signal tape (`history/signals_16y.parquet`)

Replay the tool's setup families over the panel: for every symbol-session where a family fires, record
`date, sym, family, dist_to_pivot_pct, stop_pct, adr_band, rs63, stage_w, is_tight, squeeze_ttm, pocket_pivot,
listed_sessions_bucket` + the outcomes (`fwd1..126, mfe21/63, mae21/63`) + **R** = fwd / stop_pct for each horizon.
Sub-buckets carried as columns so any cut is possible downstream: dist-past-pivot (0–1 / 1–2 / 2–5 / >5%), ADR band
(tight/normal/wide per the plan's rule), RS tercile.

Laws: as-of only; the detector port is documented with file:line provenance; `build_track_record.py`'s family logic is
the authority where the two differ; every derived column documented. Proof: n per family per year must be plausible
(EP/IPO rare, PULLBACK common); a 20-signal hand-check against the live card on 2026-09-19/21.

## 3. Phase S2 — the analytics cube (`tools/build_setup_analytics.py` → `design/data/setup_analytics.json`)

**Cells**: `family × horizon × condition` → `{n, hit_rate, med_r, mean_r, p10, p90, med_mfe, med_mae, thin, unstable}`.
- `thin` = n < 30 (greyed, never hidden); `unstable` = the metric's sign flips between the first/second half of the sample.
- **Trend series**: per family × year (and a rolling 63-session series): med R at 5D/21D/63D — the "trend" line data.
- **The shortlist** ("what has worked in India historically"), default rule — every clause machine-checkable:
  1. n ≥ 100 overall;
  2. med R > 0 at the mid horizon (21D) **or** the long horizon (63D);
  3. not negative in any single regime with n ≥ 30;
  4. stable (criterion above) across halves.
  Output = ranked rows with the exact numbers behind each clause. The rule is data-visible in the UI (each row shows
  its n + both med R values + flags), so the owner can re-rank by eye.
- **Embed**: aggregate-only payload `DATA.setupAnalytics` — target < 300 KB, hard cap 600 KB; **no raw signal rows in
  the HTML** (rows stay in the parquet). Deterministic build; byte-identical on re-run.

## 4. Phase S3 — the HTML layer (`analytics` view, new top-level button after `radar`)

One screen, four stacked instruments, house doctrine (pixel-paperwork desk, plain copy, numbers carry units + window + n):

1. **Family × horizon matrix** — rows = families, columns = 1D→126D; each cell = med R on a diverging red→grey→green
   scale, with n in 11px micro type under the value; a `R | hit%` toggle; thin cells greyed with a "thin (n)" title.
2. **Condition split** — click a cell: three bars (BULL/CHOP/BEAR) + hatched `unclassified`, each with n + med R +
   hit rate, so "works in BEAR but not CHOP" is instantly visible.
3. **The trend** — the selected family: three expectancy sparklines (5D / 21D / 63D) over 2010→2026 + a year heat strip
   for all families (one canvas, 17 columns): the "is this edge decaying?" read.
4. **The shortlist** — the ranked table from S2 with an "in condition:" filter (All / BULL / CHOP / BEAR) and a
   per-row "why" tooltip (every clause with its number). This is the "shortlist what has worked historically" surface.

Doctrine: no new jargon (glossary titles via the A.1 tooltip system); "backtest, not record" footnote (universe inferred
before 2026-03-09); no looping animation; reduced motion respected; fps budget per Appendix D; 0 contrast failures; the
number-only-on-card / ADRMAX laws untouched (this screen plots R and counts — never ADRMAX or raw scores).

## 5. Phase S4 — verification

- Node harness with hand-computed fixture cells (independent implementation; exact equality).
- Determinism: two analytics builds → identical sha256.
- Cross-check: the published-day overlap (2026-09-16/18/21) — the analytics' EP/SQUEEZE med R recomputed from
  `track_record*.json` must agree with the cube's cells for those days.
- Look-ahead audit: 20 random cells recomputed from the raw panel by a second code path; plus the S1 tape's `as-of` test.
- Design gates: vision pass (matrix readable? shortlist clear?) + contrast/overflow audits + a 1600×1000 and 1258×622 pass.

## 6. Sequencing (fixed against the live queue)

- **S1 can start the moment `regime_16y`/`breadth_16y` land** — parallel with the Part A close-out (A.1 micro-copy).
- **S2 immediately after S1** (same lane).
- **S3 rides the next HTML window** (it is additive: one view button + one screen + the payload embed; it touches
  shell.html/app.js/app.css + the builder's payload, so it must NOT overlap another writer on those files — schedule it
  as its own window, not parallel with P8/A.1 edits to the same files).
- **S4 with S3** (same lane) + my checkpoint pass on the built artifact.

## 7. Defaults I set (owner can overrule any line)

- Shortlist rule as in §3 (n ≥ 100, med R > 0 at 21D or 63D, no negative regime, stable).
- R = fwd / the plan's own stop distance (documented in code; the alternative "target-based R" rejected — targets vary).
- Regimes: 3 + hatched unclassified (never blend the inferred era into the measured one).
- The Lab is read-only analytics: it does **not** re-rank the live radar (ranking stays `VALIDATED_PRODUCTION_RULE`).
