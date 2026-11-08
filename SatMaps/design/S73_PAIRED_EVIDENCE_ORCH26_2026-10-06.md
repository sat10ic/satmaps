# S-73 — opened: paired acceptance evidence on orch26, three stale expectations fixed, node still open

Attribution-ID: attr-satmaps-s73-paired-evidence-orch26-20261006-001

**Status: S-73 stays RUNNING — not recorded.** The picker handed S-73 straight after
S-70 closed. This fire produced the paired reference/product evidence on ONE protected
artifact and fixed three stale test expectations, but two acceptance items in the node's
done_condition are still open (§4), so `--record` (which marks DONE) was deliberately
not called.

## 1. Protected artifact

`views/staging/ux_s70fix_20261006_orch26.html`, sha256
`8685b82ad7da01ef9ef4cabe7bde8497de37a922ec711cad769dbb8a51529671`, session 2026-10-06,
2 942 traded, 41 519 KB, build exit 0 through the DEC-068 lease wrapper. Canonical
`market_map_*.html` untouched; no promotion.

## 2. Paired reference ↔ product captures on that one artifact (1600×1000 and 1280×900)

| Reference group | Suite | Result | Shots written |
| --- | --- | --- | --- |
| 22a–22d IPO | `tools/s61_cold_review.cjs` | **46/46** | `views/audit/s61/` product + reference, both widths (overview / map / keyboard / list / detail / screener) |
| 23a–23d EP | `tools/s62_cold_review.cjs` | **33/33** | `views/audit/s62/` product + reference, both widths (board / detail / follow-through / research) |
| 24a–24c Live + Watchlist + Health | `tools/s64_cold_review.cjs` | **34/34** | `views/audit/s64/` product (feedcell, watchlist off/active/paused/keyboard, health off/active/outbox/error) + reference 24b/24c, both widths |
| 25a Assistant states | `tools/s70_cold_review.cjs` | **72/72** | states off / ready / generating / stale / withheld / budget / cash / empty, plus `views/audit/s70/orch26/` |
| 26a–26g Analyst | `tools/s70_cold_review.cjs` + `tools/s70_v70_mech_probe.cjs` | **72/72** + **30/30** | paired reference captures, drawer open, ready at 1600/1280 |
| 25b Screener draft rule | `tools/screener_surface_test.cjs` | **26/26** | source gate + unavailable-state assertions |

Every suite reported 0 console errors, 0 page errors, 0 remote requests where it checks
them.

## 3. Independent numerical fixtures and safety gates re-run this fire

- `tools/test_levels.cjs` → **97/97**
- `tools/test_s47_sizing_input_truth.cjs` → **17/17**, including "source sweep: no
  silent sizing-default substitution remains"
- `tools/test_s65_explain_validator.py` → **66/66**
- `tools/test_s46_copy_checkpoint.cjs` → **20/20** (STE-based plain wording on
  Matrix/Today/Settings)
- `tools/test_s64_feed_health.cjs` → **71/0**
- `tools/test_s70_briefing_ui.cjs tools/s70_fixtures.json` → **124/124**
- `tools/s70_cash_render_check.cjs` → **21/21** (the audit's literal ₹59,685 is absent)

No preview dummy and no pack data: S-70's cold review asserts "product ships OFF (no
pack injected)", "no pack data written into the artifact" and "no DUMMY token" on every
state; the artifact grep for the five replaced copy strings returns 0 old / 1 new.

## 4. Open — why the node is NOT recorded

1. **References 25c (EP catalyst annotation) and 25d (Lab explain) have no product
   capture on orch26 yet**, and no night-variant parity check (Day/Night existing
   parity is in the node's acceptance text).
2. **No decoded-payload protection receipt written this fire** — the "no preview
   dummies or generated prices in decoded product data" assertion is currently carried
   by suite assertions and the artifact string grep, not by an independent decode.
3. The acceptance line "Fix obsolete 03/16 reward labels through S45" is untouched; it
   routes through S-45, which is still TODO.

## 5. Three stale test expectations found and fixed (product code untouched)

| Test | Was failing because | Fix |
| --- | --- | --- |
| `tools/s61_cold_review.cjs` | the probe always appended `" stocks"`; the product correctly prints `1 stock` for a count of one (the F16 plural repair) | pluralise in the expectation |
| `tools/screener_surface_test.cjs` | pinned the exact route array `["themes","flow","rrg","matrix","health","lab","screener"]`, but `ui/js/explore.js:76` now legitimately carries `"watchlist"` too (S-64) | assert every required route is present instead of an exact array |
| `tools/test_s70_briefing_ui.cjs` | stub `appendChild` set only `parentNode`, so the "plan bar is a direct child of the card" check read `parentElement === undefined` and could never pass (123/124) | stub now sets `parentElement` like a browser; the check passes against unmodified product code |

All three are expectation-side repairs: no product behaviour was changed to make a
check green, and each failing state was reproduced before the fix.

## 6. Not claimed

No release acceptance, no promotion, no provider/model admission, no engine/rank/plan
change, no money-maths change, no deletion, no canonical write. Vision: paired captures
were produced and read in-session; the preview webview composited stale frames several
times, so per DEC-092 the pixel reads are corroboration and the suite measurements carry
the checks.
