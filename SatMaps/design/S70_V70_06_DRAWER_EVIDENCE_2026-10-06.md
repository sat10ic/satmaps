# S-70 — V70-06 satisfied: real drawer evidence (2026-10-06)

Attribution-ID: attr-satmaps-root-s70-v70-06-drawer-20261006-001
Artifact: `views/staging/ux_s70fix_20261006_orch17.html`
SHA256: `78a291a55cbb2c3247aae2eb34428e6b3ad00dce7a5607e97df3e3e14a732b76`

## The finding

Audit V70-06: "s70_product_drawer_row_1600.png shows TODAY without an open drawer.
The report's drawer assertion only records 'Assistant no proposal for this name in this
briefing'. DOM presence is not visual evidence of placement under PLAN or preservation
of the chart."

Confirmed on re-inspection: the existing capture shows the theme grid with no drawer,
no chart and no Assistant row, while the cold review counts the assertion as passed.
DOM presence was standing in for visual evidence.

## What replaced it

`tools/s70_drawer_evidence.cjs` opens a REAL stock drawer on a symbol that actually has a
proposal, expands the Details disclosure, screenshots the whole drawer, and reads the row
text — for both a matching-proposal fixture and the assistant-off contrast, at 1600 and 1280.

| Case | drawer | symbol | chart | row | Accept | Dismiss | under PLAN |
| --- | --- | --- | --- | --- | --- | --- | --- |
| matching-proposal 1600 | open 560x1000 | COFORGE | 558x200 | BUY + invalidation + conflict | yes | yes | yes |
| matching-proposal 1280 | open | COFORGE | 558x200 | same | yes | yes | yes |
| assistant-off 1600 | open | COFORGE | 558x200 | "assistant off" | no | no | yes |
| assistant-off 1280 | open | COFORGE | 558x200 | same | no | no | yes |

Page errors: **0**.

## Vision read of the delivered capture

- Symbol header: "COFORGE Rs1852.00" with a green **+1.42%** badge and a CLOSE button.
- Chart: "A plot is drawn with visible black and red candlesticks (bodies and wicks)."
- PLAN: ENTRY/STOP/EXIT honestly show "— (no published plan)" and "Sizing unavailable".
- Assistant row, verbatim: "ASSISTANT BUY invalidation close below Rs1,290.00" and
  "conflict: engine rank 1; assistant rank 2 — the engine counts a tighter stop as safer",
  with **Accept to plan** and **Dismiss**.
- KEY MEASURES: "ADR Max 6.33% of price; no reactor history" — which also verifies the
  CARD-01 visible host renders in a real artifact.

## A probe defect found while proving this

The first run reported `chartBox 0x0` and I nearly recorded the chart as missing. The probe
selected the FIRST matching node, which is a hidden element; the drawer contains **14**
chart/canvas candidates. Corrected to select the largest VISIBLE surface, which is 558x200.
Same class as the earlier defects: a probe answering a question about the wrong node.

## Not claimed

No order is placed and no alert is armed by Accept; the buttons record consent and an
immutable snapshot only. No release promotion and no graph transition is authorised here.
