# S-14c parity table — product vs design/previews (2026-09-29)

**Attribution-ID:** `attr-satmaps-s14c-parity-20260929-001`
**Artifact:** `market_map_preview_signal.html` · sha256 `d34e337f13d9cc20f4e1c790674b66f402ff7850ac500d758d69388f059e3afb` · 29,825,224 B
(delta +17,347 B vs S-13's `1f524cf0`) · session 2026-09-28 · build log `logs/preview_build_spec_20260929_s14c.log`.
**Method:** paired captures at 1796×900 (reference PNGs in `design/previews/screens` + `styleguide` vs
product) in `views/audit/spec_s14c/paired/`; post-build state shots in `views/audit/spec_s14c_after/`;
vision review of `moves_list_after.png`, `recon_today.png`, `settings_open.png`, `hover_disc.png` + guard shots.

| Ref | Screen / component | Verdict | Notes |
|---|---|---|---|
| 01 | TODAY | **FIXED** | `.cards` grid one-per-group (3/row packing, was 1/2/3); blank band gone; theme-card badge order per sg-09 |
| 01b | Moves strip rows | **FIXED** | 4-line anatomy: badge+name+right glyph / 2 metric pills / one `timing: … · plan: … ·` line / dashed `OBSERVED · NOT VALIDATED`; zero prose; facts moved to tooltip (`states/hover.json`: "3/3 evidenced …" + "ranked on …") |
| 03 | Stock drawer | **MATCHED** | withheld = gated row; fully populated (S-13 act1) |
| 04 | Theme drawer | **PARTIAL** | mock's CHECKLIST block absent (DEC-024) |
| 05 | Map | **MATCHED** | denser real-data superset |
| 06 | Flow | **MATCHED** | cosmetic diffs only |
| 07 | Breadth | **SUPERSEDES** (DEC-024) | product layout denser / real data |
| 08 | Setups | **SUPERSEDES** (DEC-024) | same |
| 09 | Record | **PASSED** | populated; guard passes BOTH click paths (18,458 chars, 216 rows, 0 errors); blank report NOT reproducible |
| 10 | RRG | **SUPERSEDES** (DEC-024) | same |
| 11 | Matrix | **SUPERSEDES** (DEC-024) | same |
| 12 | Health | **SUPERSEDES** (DEC-024) | same |
| 13 | Settings | **BUILT** | root cause fixed (beginner-mode `#btn-open-settings{display:none!important}`); gear entry live; **Display & Risk** tab functional — save persists across reopen (`states/dr_check.json`); THEME row omitted (single-theme artifact) — DEC-024 |
| 14 | Ctrl-K palette | **BUILT** | overlay: symbols + themes + Go-to commands; ↑↓/Enter/Esc; header button also opens |
| 15/16 | Night frames | N/A product | per S-08 note (pack artboards only) |
| 17 | Mobile | EXCLUDED | per DEC-006 |
| sg-05 | Stat row | **LIVE** | six cells incl. SURF FEED; residual: value-first layout + boxed SURF FEED (S-14d) |
| sg-09 | Theme card | **PARTIAL** | seq/"sea strip" deferred — no per-session theme field in payload (DEC-024); order + badge placement fixed |
| sg-10 | Rail blocks | **FIXED** | withheld: no VIEW PLAN / spark / ruler (row stays clickable, tooltip carries facts); active: ONE metrics row + OPEN PLAN |
| sg-14 | Drawer ticket/ruler | **MATCHED** | via 03 |

**Open residuals → node S-14d:** INDORAMA metadata line emits stray `· plan ·` token
(`ui/js/today.js:734-735` — drop the non-withheld trailing token); uneven theme-card heights within a row;
settings copy nits ("Gates tab" wording, no explicit title); palette caps at 12 rows.
