# SMC / Wyckoff / Fib-book setups: polymorphic NSE study (result)

Date: 2026-11-01. Attribution-ID: attr-satmaps-smc-poly-20261101-001.
- Spec: `design/SMC_POLY_STUDY_SPEC_2026-11-01.md`.
- Code: `tools/testlab/study_smc_poly.py` (36 tests pass).
- Data: `design/data/smc_poly/` (dryrun, prereg, edge_map, REPORT).
- Deck: `design/data/smc_poly/deck/SMC_POLY_DECK_standalone.html`.

## Answer

**No large edge, unproven, not rejected.** None of the six setups beat a random same-day entry by a large amount over 2024-10-28 to 2026-10-30 on daily bars with 5–10 session holds.
- 0 of 833 preregistered cells pass FDR.
- 16 cells are PROMISING (N ≥ 30, mean > 0, positive in both halves), 817 are UNPROVEN, 0 are PROVEN.

| Setup (source) | Scored N | Mean net R | Twin R | Paired delta | Holdout N / mean |
|---|---:|---:|---:|---:|---|
| F1 sweep-reclaim (Unicorn, Wyckoff spring, Fib stop run) | 2009 | −0.226 | −0.173 | −0.050 | 400 / −0.269 |
| F2 FVG retrace (Unicorn) | 3703 | −0.256 | −0.311 | +0.053 | 686 / −0.320 |
| F3 Unicorn (sweep → breaker → FVG) | 60 | −0.102 | +0.254 | −0.356 | 9 / −0.612 |
| F4 order block (Fib "institutional candle") | 1303 | −0.431 | −0.442 | +0.014 | 278 / −0.492 |
| F5 SOS bar (Wyckoff) | 5410 | −0.097 | −0.110 | +0.014 | 967 / −0.138 |
| F6 sector-divergence leader (Fib) | 4229 | −0.123 | −0.125 | +0.002 | 930 / −0.267 |

Source: `edge_map.json` → `summary.families`.

- Best cell: F5 SOS bar in STRIKE × CHOP, N 48, +0.669R, paired delta 95% CI [+0.08, +0.67], approx. p 0.0061. The BH bar for 833 cells is about 0.0001.
- Confluence count (0–1 / 2 / 3+ supports) shows no dose-response in any family.

## What is verified (Certain)

- **No look-ahead.** 411 real events re-scored from a panel ending 2026-09-16 vs one ending 2026-10-30: 0 mismatches in entry, stop, targets and every axis.
- **Trade scoring.** Three trades were recomputed by hand from raw bhavcopy and match the module:
  - CLEANMAX F1 2026-05-27: +0.9793R;
  - SPARC F5 2026-04-08: −1.0521R;
  - SPARC F2 2025-12-22: −1.18R at the 10–50 Cr cost tier.
- **Delivery coverage** in the window is 91.3%, so the delivery axis was used.

## Defects and disclosures

1. **`cvar_floor_r` unset.** It was None here and in Phase D, so `grid.passes()` can never pass a cell, and per-cell holdout is never opened. The verdict is unchanged because FDR fails every cell first. **Phase D's "0 FDR cells" has a second cause:** it never set `baseline_r`, so every p was 1.0. Fix both before the next grid study.
2. **Holdout peek.** Family-pooled holdout means (table above) were computed in the summary and seen. Per-cell holdout outcomes were never computed.
3. **Event-count drift.** Raw signal counts moved slightly between the dry run and the final run (F2 6658 → 6632, F6 27895 → 27778). Unverified cause; likely a bhav refresh in between.
4. **Theme membership** comes from today's taxonomy, not a dated one, which leaks a little survivorship.

## Limits: what this does NOT rule out

- **Power.** The median minimum detectable edge is 0.79R for cells of 30–100 trades, 0.54R for 100–300, 0.32R for 300–1000 and 0.18R for 1000+. Small edges are invisible at the cell level.
- **Exits.** Holds were 5–10 sessions; long-hold and trailing exits were not tested. Momentum evidence for India sits at 3–12 months (`research/catalogue_india_evidence.md` F-A..F-F).
- **Bars.** Daily only; SMC is native to 15- and 30-minute bars.
- **Thresholds.** One threshold set per family.
- **Window.** One 2-year window. Random long entries also lost money (−0.1 to −0.4R), so the window taxed short holds generally.
- **Sensors.** The owner's wave-2 sensors (Nifty 500 router, post-flush phase, breadth thrust, expiry/results flags, HV ignition, Stage-2, absorption) were deferred by owner choice. VIX and FII/DII have no history.

## Next (proposed, owner to decide)

- **Learned confluence score.** One walk-forward model over features (MA distance in ADR, prior S/R distance, pullback dry-up, trigger volume/delivery z, RS, sector, regime, wave-2 sensors), tested as ONE hypothesis: top decile vs random twin. It fixes the power problem that 833 cells created.
- **Forward paper** on the 16 PROMISING cells, starting with F5 SOS bar in STRIKE × CHOP.
