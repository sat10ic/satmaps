# S-14c reference-parity MRE notes — 2026-09-29

**Attribution-ID:** `attr-satmaps-s14c-refnotes-20260929-001`
**Owner directives folded in (verbatim):** "replicate the previews in the actual tool" · "a lot
of UI is still clunky….the settings don't end up anywhere" · "look at how the data is presented
(metrics/info) in each card in the previews...we have a lot of text in ours".
References (authority): `design/previews/newsprint_screens.html` + `screens/01–17` +
`newsprint_styleguide.html` + `styleguide/*.png` + `newsprint_screens.css`.

## 1. RECORD blank-screen report (owner screenshot, 2026-09-29)

Owner screenshot showed: RECORD tab active, a cards-toolbar row ("Top Thematic Flow" +
search) above a **blank main area**, right rail with "HIDE SESSION" + PTCIL/SUNDRMFAST withheld
cards. **NOT reproduced** on either current artifact at the owner's viewport (~1796×900):
- `market_map_2026-09-28.html` (canonical) → RECORD fully populated (banner, STALE, chips,
  beeswarm ×5, two-column ledger), 0 console errors. `views/audit/owner_record_check/`
- `market_map_preview_signal.html` (preview) → same, populated. `views/audit/owner_record_preview/`

Hypotheses for the executor to test (in order): (a) captured mid nav-wipe transition; (b) an
older artifact (pre-wave) — compare against `market_map_preview_signal_pre_spec_20260929.html`;
(c) a wide-viewport interaction path (TODAY → click RECORD) that the router-only capture never
exercises. Add a regression guard once (a)-(c) are ruled in/out. Do NOT declare it fixed by
non-reproduction alone — find the state or write the guard.

## 2. Moves-strip row — the biggest prose delta (artboard 01b vs product)

Reference row anatomy (4 tight lines, ~15–25 tokens):
1. `BURST|LEADER` badge + entity + right-side new/moved marker (+ multi-clock glyph on LEADER);
2. **two** metric pills (`13/28 MEMBERS BURST (13 ELIGIBLE)` · `THRUST 8` / `C63 +243.3%` · `RS63 100`);
3. **one** metadata line: `timing: unknown · plan: no ticket (theme-level) ·`;
4. dashed stamp `OBSERVED · NOT VALIDATED`. No prose. No per-row spark.

Product row today: `RS63 pctile 100 · Stage 2 · Advancing · 56s · high -2.9% · timing unknown (no
frozen ADR rule)` + `3/3 evidenced: ✓ far (c21 46.4% · c63 242.61%) · ✓ relative … · ✓ persistent …`
+ `ranked on: liquidity liquid · rs63Pctile 100 · c63 242.61 · stageSessions 56` → **three long
lines of prose per row.** THE fix: render per the reference anatomy; move `evidenced`/`ranked on`
into the row tooltip + the D2 receipt (data stays reachable; the row shows pills + one metadata
line + stamp). Keep: `new/moved` arrows (S-05), the two-reason cap (S-06), the evidenced DATA
(D2), and the near-class rows (S-03).

## 3. Rail blocks (styleguide 10 vs product rail)

- Reference active card: name + `+x.x% TO TRIGGER` blue chip + sparkline + **one** metrics row
  (`RETEST ₹… · STOP ₹… · 20 SH · RISK ₹…`) + `OPEN PLAN` button. No prose.
- Reference withheld card: name (muted) + dashed `WITHHELD` badge + **one** sentence
  ("close finished in the bottom 28%") + **no button, no chart**.
- Product (owner screenshot + captures): withheld card adds `VIEW PLAN ▶` and a mini marker —
  remove the button on withheld (or relabel to match reference: nothing) and check the active
  card against the one-line metrics row + chip anatomy. `Pullback · RS 87` subtitle: the
  reference has no such subtitle on withheld — move to tooltip or drop per reference.

## 4. Theme card (styleguide 09 vs product cards)

Reference order: flag(#) → name + state badge → hero numeral + meta stack (b% / ₹Cr / RS pp)
→ breadth bar → chip grid with value + **sea strip** (mini squares, per-session state).
Product: close, but verify (a) exact element order, (b) state badge + "reactor" vs reference
"breadth bar", (c) chip strips = the owner-approved 5-segment persistence strip (§6.2 addendum).
Missing target if absent: the **sea strip** under chips.

## 5. Also in scope for S-14c (from the earlier directive)

- **Settings (frame 13)** exists only in the reference — build it in-product.
- Ctrl-K palette (frame 14) — verify against reference.
- Stat row = six cells per styleguide 05 + S-11 fix (already in source; confirms next build).
- Screen-by-screen parity at the owner's viewport for 01-12 per the S-14c acceptance.

## 6. Method requirements (non-negotiable)

- Reference images are the target; product screenshots at the SAME viewport side-by-side in the
  parity table; vision review per screen; DEC for any deliberate deviation.
- No CDN; one writer per build; numbers snap; reduced-motion instant.
- Every prose→metric move keeps the data reachable (tooltip/receipt) — no silent loss.

## 7. New observations from the S-13 receipt act shots (2026-09-29 09:26)

- TODAY: a large blank region renders between the toolbar and the theme list on the act1 load
  (`views/audit/spec_s13_motion/act1_drawer.png`) — compare vs `screens/01_TODAY.png` and the
  matching product capture before implementing anything.
- Six-cell strip CONFIRMED live on the new artifact (SURF FEED cell renders — S-11 fix landed).
- act2 re-rank: minor empty gap in the right column above #161 + click focus outlines left on
  cards — check against reference hover/focus states (styleguide 06/12).
- Drawer itself (act1): populated and on-screen; plan values withheld by design ("price ruler
  unavailable") — data path fine, presentation only.
