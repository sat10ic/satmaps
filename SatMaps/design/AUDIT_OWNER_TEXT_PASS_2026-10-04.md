# Owner visible-text pass — round 1 (2026-10-04)

The "read every string" audit, run after the owner's correction ("why can't you apply common sense in an audit"). Prior audits were mechanical (hashes, probes, renders-clean); this pass reads the actual copy on every route for MEANING.

## Method

- Tool: `tools/owner_text_inventory.cjs` — playwright, true viewport 1600×1000, walks the live DOM and extracts **every visible string with its rendered style** (font-size, family, color, class), deduped with counts. One `.txt` per route + one `.png` per route. 17 routes: TODAY, drawer, 11 explore screens (market/breadth/setups/record/themes/flow/rrg/matrix/health/lab/screener), 4 settings tabs.
- Plus a smell scan (placeholder leaks, jargon tokens, bare dashes, unit-less numbers) and a human read of the priority surfaces.
- Output: `views/audit/owner_visual_20261004/routes/`.

## Tooling findings (affect future probes)

- Headless Chromium reports **`offsetParent === null`, `checkVisibility() === false`, and 0×0 rects for everything inside a top-layer `<dialog>`** — while the dialog renders fine in screenshots. The inventory walker now bypasses visibility gates for `dialog[open]` content. Do not trust offsetParent/rect checks for dialog content.
- Clicking settings tabs with synthetic clicks **closes the dialog**: the close-outside handler checks click COORDINATES against the dialog rect; synthetic clicks land at (0,0) → "outside". Probes must call `switchSettingsTab(name)` directly. (This also surfaced a real product bug — F8 below.)

## Findings fixed in source this pass

| ID | Sev | Surface | Before | After | Status |
|----|-----|---------|--------|-------|--------|
| F2 | P2 | Breadth → Participation ridgelines desc | "Share above each moving average; **null** sessions remain gaps." (schema word in copy) | "…sessions with no data remain gaps." | FIXED |
| F4 | P2 | Setups/live-facet meta | "frozen session: —" (bare dash as a value) | "frozen session: not set" | FIXED |
| F5 | P2 | Setups collapsed bucket line | "5 **stop is wider** than the allowed limit" + 3 sibling grammar breaks (thin/chase/risk) | "5 with a stop wider than the allowed limit" etc. | FIXED |
| F8 | **P1 (a11y)** | Settings dialog close handler | coordinate-based "click outside" check; keyboard activation (`e.detail === 0`) reads as outside → **dialog closes on keyboard use of any control**. The chart dialog in the same file already guards this; settings did not. | `(e.detail === 0) || (coords…)` — matching the chart-dialog precedent | FIXED |
| F11 | P3 | Gate 4 hint | "…fail this check. **VDU means volume dry-up.**" — gloss for an abbreviation that never renders visibly (raw "(No VDU)" is always translated by `planGateReasonPlain` to "no volume dry-up yet, still being sold") | gloss dropped | FIXED |
| F12 | P2 | Screener → Quant preset badge (S-38 surface) | visible "**Admitted · DEC-085**" — internal decision ID in user-facing copy (same class as A03) | "Admitted" + tooltip carries the provenance ("Rule set admitted under the recorded admission decision (DEC-085)…"); DOM test updated and green (59 checks) | FIXED |
| F14 | P2 | IPO Lab scatter dots (S-61 surface) | `.lab-ipo-dot` CSS (fill blue) overrode the JS ink fill — every dot rendered accent-blue vs the reference's ink dots; `.is-selected` had NO visual rule — keyboard/click selection was invisible | CSS now matches the preview exactly: ink fill + paper stroke 1.6; selected = blue fill + stroke 2 (from design/previews/newsprint_ipo_lab.html) | FIXED IN SOURCE (rides next rebuild; S-61 staging artifact shows pre-fix dots) |
| F15 | P2 (layout) | Lab → Overview queue board | `.lab-board` declared `overflow-y: auto` only; its `columns: 7` multicol children propagated sideways, so the whole Lab page scrolled **44 px past the viewport at BOTH 1600 and 1280** (measured: `lab-board` scrollWidth 3952 vs clientWidth 1532 — a 2420 px excess) | `overflow-x: auto` + `overflow-wrap: anywhere` on `.lab-board`, so the scrollbar lives inside the panel and long tokens wrap instead of widening a column | FIXED IN SOURCE (S-16 lane; rides the next rebuild) |
| F16 | P2 (copy) | Lab → Overview queue board | "Below daily band · **1 stocks**" — a count of one printing the plural, from `${n} stocks` with no plural rule (5 sites in lab.js:550/584/1172/1596/1665) | one `nStocks(n)` helper (`1 stock` / `n stocks`), routed through all 6 call sites; verified by execution (1→"1 stock", 2→"2 stocks", 0→"0 stocks") | FIXED IN SOURCE |
| F17 | P2 (content loss) | Lab → queue board policy lines | **12 nodes silently truncated** — `nowrap` + `overflow:hidden` + `text-overflow:ellipsis` that never painted (text sits in a flex row). Worst measured: **1,346 px of text in a 300 px box** — the reader loses the end of the sentence with no marker | `white-space: normal` + `overflow: visible` + `overflow-wrap: anywhere` on `.qc .i` — the line wraps and stays readable | FIXED IN SOURCE |

## Examined, deliberately left

- F6 — trailing " ·" on the timing·plan line: **reference-specified** (today.js:831 cites reference 01b). Left.
- F9 — "N and the other fixed values are provisional…": "N" is defined by its own field label ("N (sessions, for the N-session rule)"). Left.
- F10 — ₹180 Cr (case study) vs ₹20 Cr (rule threshold): not a discrepancy — ₹180 Cr is Abbott India's turnover; ₹20 Cr is the tier threshold. **My own A05 rewrite reworded to say exactly that.**

## A-findings as-shipped confirmed (canonical still has old copy; fixes ride next rebuild)

- A01 shipped verbatim at **9.5px**: "At 55%, the close must be in the top 55% of the day's high-to-low range." (captured `settings_gates.txt` line 12)
- A05 shipped verbatim: "Why does the Tiered Gate work?" (captured `settings_info.txt` line 171)
- A02/A03/A04/A06 confirmed in artifact source earlier this date.

## V05 catalogue — visible abbreviations on cards/screens (first-use gloss needed; owner nodes S-16/S-17/S-28)

RS63 · C63 · "+N pp RS" · "b N%" (breadth pills; tooltip exists via explainMark) · AGE · 20DMA · SMA20 · RVOL · ADR · ADTV · T2T · BE/BZ · E1/E2/E3 · R:R · MFE/MAE · p0. None of these expand on the card where they appear.

## A07 evidence — type sizes (from `_summary.txt`)

- settings_gates: families = Ioskeley Mono×2002, Arial×3. Sizes: **9.5px×9** (hints), 10.5×6, 11×170, **12×1570 (dominant body)**, 13×13, 15×3, 16×170, 22×5, 40×49, 52×1.
- Panel hints at 9.5px are the smallest text in the tool; the audit's "10–11px" reads understate the small-text tier slightly. Mono everywhere including prose (hierarchy issue for the owner nodes).

## Coverage

- Read this round: settings (all 4 tabs) + TODAY/drawer partial + smell scan across all 17 routes.
- Pending reads: today (full), drawer, record, setups, market, breadth, flow, rrg, health, lab, screener, themes, matrix.
- After the next canonical rebuild: re-run this inventory on the NEW hash and verify A01–A06 + F2/F4/F5/F8/F11 as-shipped; produce paired before/after screenshots (the audit's step 6).

## Files

- Inventory: `views/audit/owner_visual_20261004/routes/*.txt` + `*_1600.png` + `_summary.txt`
- Tool: `tools/owner_text_inventory.cjs`
- Before-state (source): `views/audit/owner_visual_20261004/before/`
- Prior fixpass: `design/FIXPASS_VISUAL_COPY_2026-10-04.md` · DEC-086 in `design/AUTONOMOUS_DECISIONS_2026-09-29.md`
