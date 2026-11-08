# Fix-pass: owner visual/copy audit findings — 2026-10-04

Source: `design/AUDIT_MARKET_MAP_2026-10-01_VISUAL_COPY_2026-10-04.md` (owner-side audit, artifact sha 61eee998…).
This pass fixes the P1 meaning/copy errors in SOURCE. They take effect at the **next canonical rebuild** (S-38's in-flight build predates these edits; noted in its steer).
Before-state snapshots: `views/audit/owner_visual_20261004/before/` (shell.html, app.js, levels.js, copy.js + hashes).

## A-findings (copy / meaning)

| ID | Sev | Surface | Before | After (source) | Status |
|----|-----|---------|--------|----------------|--------|
| A01 | P1 | Settings → Gate 3 hint | "At 55%, the close must be in the top 55% of the day's high-to-low range." (contradicts the formula) | "The close must be at least 55% of the way from the day's low to its high. The percentage remains configurable." + **dynamic**: hint id `gate-clrange-hint`, synced to the actual setting in `updateGatesFromUI()` | FIXED IN SOURCE |
| A02 | P1 | Record note | "Snapshot rows use the stored entry_cols. These groups do not mix. Rows stay in stored order." | "Original records and rebuilt snapshots are shown separately. Rows stay in their saved order." | FIXED IN SOURCE |
| A03 | P1 | IPO pending explanation | "IPO_CAPACITY_RULE is provisional, so no fresh name can read Ready until point-in-time IPO replays validate it." | "This IPO rule has not been tested. New listings cannot show Ready yet." (rule ID retained in `source` field only) | FIXED IN SOURCE |
| A04 | P1 | Plan line, E3 style | "Plan level: retest entry at ₹… (E3 limit entry)" | "Retest buy price: ₹… · E3 — a limit buy at the retest price" | FIXED IN SOURCE |
| A05 | P1 | Settings → Diagnostics case study | "Why does the Tiered Gate work?" + "would have killed institutional quality leaders" + "micro-ADR / massive rejection wick / dead volume" | "Why these examples passed or failed the checks." + plain-field prose + "Example, not proof of performance." (all values unchanged) | FIXED IN SOURCE |
| A06 | High | Drawer → Circuit State | static `NONE (Safe)` | `Not known` | FIXED IN SOURCE — **and**: bounded search found NO runtime updater for `d-circuit` anywhere in `ui/js` (not just "may be replaced" — it never was). Row wiring decision (wire to hazards or drop row) pending. |
| A07 | P2 | Type hierarchy | mono everywhere incl. prose; 10–11px body text | not a copy edit | OPEN — owner: S-45 / S-16 / S-17 / S-61 / S-62 / S-28 |

## V-findings (visual hierarchy)

V01–V06 (rail prose dominating, card scan-ability, drawer hierarchy vs references): OPEN — assigned to existing owners per the audit's remediation order (S-45 chart/heatmap, S-16/S-17 Lab, S-61/S-62 graphics, S-28 whole-tool final read).

## Protocol change (adopted)

The audit's §Mechanical remediation order becomes the standing audit standard:
1. freeze + hash the artifact;
2. capture every route at 1600/1280 (+ missing-data and keyboard states);
3. **full visible-text inventory** — read every string for meaning, not presence;
4. fix P1 meaning errors first;
5. fix hierarchy via existing owners;
6. paired before/after screenshots;
7. re-run conservation;
8. repeat the visible-text read on the SAME final hash.

Why this exists: prior orchestrator visual audits were mechanical (hashes, probes, "renders clean") and never read the copy for meaning. Owner correction, verbatim: "why can't you apply common sense in an audit". Probes are not reading.

## Edits made (files + hashes)

- `ui/html/shell.html` — A01 hint (+id), A02 note, A05 case copy, A06 placeholder
- `ui/js/app.js` — A01 dynamic hint sync in `updateGatesFromUI()`
- `ui/js/levels.js` — A04 E3 line (file had mixed line endings; patch normalized some lines to CRLF — content-equivalent, noted)
- `ui/js/copy.js` — A03 `nl2-pending` how/source

After-hashes + verification of each edit present: see `views/audit/owner_visual_20261004/` (grep-verified 2026-10-04, all present).
