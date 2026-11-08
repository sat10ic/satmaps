# S-11 — E_market overlaps (1→6): root cause, fix, verification — 2026-09-29

**Node:** S-11 · **Contract:** DEC-020 · **Status: closed on source; lands in the next build.**

## What was flagged
Handoff: "E_market overlaps rose 1→6 on the discovery build and is uninvestigated (Map is a
protected surface)." The Map is protected — this node had to find the cause before touching it.

## Baseline proof it is a regression (saved audits)
| Audit | E_market pairs | E_record pairs |
|---|---|---|
| `views/audit/signal_wave1/desk` | **1** | 40 (stable) |
| `views/audit/signal_wave2/desk` | **6** | 40 (stable) |
| `views/audit/spec_checkpoint_a/desk_audit` (this build) | **6** | 40 (stable) |

E_record's 40 pairs / 1 clip / 1 empty block (`tr-agg-block`) are **stable since wave 1** —
not touched by this node (they track the STALE record; refresh = S-25).

## Root cause (measured, not guessed)
`tools/_s11_dom.cjs` on the artifact: the signal stat strip is a **5-column grid that ships
SIX cells** (regime, xp, net, above50, heat, **data**). The sixth — `#pulse-data` ("EOD" +
session date + the surveillance/staleness chip that replaced the old banner) — was
auto-placed onto a **hidden second grid row**, laid out at y122–177, i.e. directly across the
window-chips band (y142–176). Its ghost rect produced 5 of the 6 overlap pairs (EOD×5D,
EOD×7D, date×7D/14D/1M); the 6th (`More × ▾`) is the nav button containing its own chevron.

The sixth cell was also simply **not visible** — contradicting the CSS block's own comment
("A sixth cell (the staleness chip) keeps its own column rather than overflowing the run").
Introduced by the 2026-09-28 "STAT ROW to the reference" rebuild (wave1 → wave2 delta = 1→6).

The other 14 of TODAY's 18 pairs (`pp RS × 1d` ×13, `More × ▾`) are **ancestor/descendant
artifacts**: a leaf element whose own text box contains its inline child (a `<sup>` window
tag inside the "…pp RS" pill; a chevron span inside a button). `desk_audit.cjs`'s overlap
comment has always said "skip ancestor/descendant pairs" — the code never did.

## Fix (visual-only; Map data/sorting untouched)
1. `ui/css/hero.css` — strip template gains the sixth column:
   `grid-template-columns: repeat(5, minmax(0, 1fr)) minmax(0, max-content);`
2. `tools/desk_audit.cjs` — the ancestor/descendant skip is actually implemented now
   (element references kept; `contains()` check before pushing a pair).

## Verification (—sync-css artifact, `.sb_synccss/market_map_preview_signal.html`)
- `pulse-data` rect after fix: **(1396, 65, 204, 55)** — its own column, row 1.
- Market overlap pairs after fix: **6 → 1**, and that 1 is the ancestor artifact now skipped
  by the corrected tool ⇒ **0 real pairs**.
- Sync capture: today/market routed, **0 console errors, 0 page errors, 0 remote requests**;
  screenshot reviewed (six-cell strip visible with EOD/session chip).
- Evidence: `views/audit/_spec_loop/s11/locator_before.json`, `locator.json` (after),
  `dom_after.txt`, `sync_capture.txt`, `views/audit/s11_cssfix/1600x1000/{today,market}.png`.

## Honest bounds
- The fix is in source; this session's preview artifact `0e53364a` predates it. The next
  build (canonical, session 2026-09-29) carries it — re-run `desk_audit` there and expect
  E_market ≈ 0 real pairs.
- E_record's stable 40/clip/empty block are documented, not fixed here (S-25 refresh +
  polish track).
