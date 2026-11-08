# Receipt — Full-graph audit remediation wave 1 (2026-10-04)

Source audit: `design/BUILD_GRAPH_AND_SCREEN_AUDIT_2026-10-04.md` (Attribution-ID `attr-satmaps-audit-fullgraph-20261004-001`).

## P0 — Graph contract fix (verified)

- Audit caught: `S-33` (and, found by same pattern, `S-48`) carried parenthetical evidence entries
  ("... (15/15 PASS)") — `spec_loop.py --verify` treated them as missing artifacts and demoted both to TODO.
- Fix: evidence normalized to clean repo paths (each verified to exist); statuses restored to DONE with a
  note citing this audit; re-ran `--verify` -> **"verify OK — every DONE node has an existing evidence artifact"**.

## P1 — Visual defect patches (source-level; verified on a fresh staging build)

All six fixes are source patches (staging artifacts are evidence, not edited in place):

1. **S-41 member table float leak** — `ui/js/app.js` member-table ATR cells now format numbers via
   `toFixed(2)`; non-numbers unchanged. (Runtime check: patched snippet present in the built bundle.)
2. **S-44 sector share** — `ui/css/app.css` label column 118 -> 180 px; label/badge made flex (badge can no
   longer be clipped; only the label ellipsizes); `ui/js/breadth_command.js` badge text "latest sample=N" ->
   "n=N" with `title="latest non-null sample count"`, and the word "latest" moved into the block subtitle.
   Runtime: `n=166`, badge title correct, **0 rows with clipped text**; shot `views/audit/auditfix_20261004/breadth_sector.png`.
3. **Stat bar label** — `ui/js/app.js` "Stocks above 50-day moving average" -> **"Above 50 DMA"** (runtime: present, no truncation).
4. **S-32 shortlist overlay focus ring** — `ui/js/live_facet.js` summary gets `tabindex="-1"`; `ui/css/live_facet.css`
   outline rules (focus-visible keeps a thin custom ring). Runtime on fixture-injected copy:
   `summaryTabindex="-1"`, `summaryFocused=false`, 0 console errors; shot `setups_facet.png`.
5. **S-43/Lab cards** — `ui/css/lab.css` `.lab-board .qc .i` line-height 1.35 + margin-top 2px; details/summary
   outline rules. Runtime: 114 queue cards, no collisions, no outlines; shot `lab_board.png`.
6. **Treemap entity leak** — `ui/js/heatmap.js` canvas labels pass through `htmlDecode()` (handles `&amp;` etc.).
   Runtime: labels read "MEDICAL EQUIPMENT & SUPPLIES" — no entity text; shot `map_treemap.png`.

## Verification artifacts

- Staging build (protected, `--no-history --no-persist`): `views/staging/market_map_auditfix_20261004_hermes01.html` (35,090,471 B).
- Fixture-injected copy (for the payload-state facet check): `views/staging/market_map_auditfix_20261004_hermes01_live.html`.
- Probe: `tools/auditfix_capture.cjs` -> **0 failures, 0 console errors**; bundle-shipped checks all true
  (float fix, label fix, badge fix, htmlDecode, summary tabindex).
- Facet probe: `tools/_s32_facet.cjs` -> 0 failures both states.
- Shots: `views/audit/auditfix_20261004/` (today_full, map_treemap, breadth_sector, setups_facet, lab_board,
  disabled/payload facet views) — visually reviewed.

## Notes / limits

- Canonical artifacts untouched (no writes outside `views/staging/` and `views/audit/`); fixes will ship in the
  next canonical build.
- Two very long sector names ("Consumer Discretionary", "Information Technology") still ellipsize inside the
  180 px label column — that is the audit-prescribed width with correct ellipsis behavior; the badge never clips.
- The treemap tile-name ellipsis ("...TECHNOLO...") is inherent tile-width behavior, not an entity leak.

## Deferred (not in this wave)

- Suggested polish items from the audit (warn-callout accent border, lab-ladder tooltip, chip-height uniformity,
  queue-card >45 char ellipsis) — cosmetic; can be batched into a future sweep.
