# EP / IPO Lab previews — homogenised to newsprint_lab 18a frame (2026-10-04)

Attribution-ID: attr-satmaps-previews-labhomog-20261004-001

## Change
- `previews/newsprint_ep_lab.html` and `previews/newsprint_ipo_lab.html` now use the 18a Lab frame from `newsprint_lab.html`:
  masthead → Explore-level `.lab-sub` (THEMES / SETUPS / COMPARE / **LAB**, crumb right) → views row → `▼` banner → `.lab-body`.
- Views row is identical in both files: tab buttons styled exactly as `.lab-sub a`; IPO/EP family switch rendered in the `.sm-seg` language (replaces EP's bespoke blue `.families` chips).
- EP event board: 170px custom tiles replaced by canonical `.qc` cards; state mapped to Lab queue-card language
  (Waiting/Data missing → `st-queued`, Follow-through → `st-keep` + `sm-stamp--up`, Reset → `st-insuff` + `sm-stamp--warn`, Failed episode → `st-blocked` + `st-b`).
- EP: second masthead status chip, `▼` banner arrow, banner padding aligned with IPO.
- EP bug fixed: init called `detail()` which focused tab 02, leaving a stuck focus ring on load.
- EP caption "One stock record · shared detail and Plans" moved from the removed families row into the footer.

## Verification
Headless Chrome 1700px screenshots before/after; DOM dump confirms scripts run (EP 6 cards, "6 of 6" count; IPO 68 cards / 4 groups).

## Not done
- Inner tabs (EP 02–04, IPO 02–04) not visually re-audited; only their shared nav changed.
- No change to shared CSS files; nav CSS is duplicated in both previews (promote to `newsprint_lab.css` if a third lab appears).
