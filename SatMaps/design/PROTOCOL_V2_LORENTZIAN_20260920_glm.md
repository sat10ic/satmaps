# PROTOCOL V2 — Lorentzian at depth: 16-year corpus, discovery/validation split

Attribution-ID: attr-satmaps-lorentzian-v2-20260920-153
Date frozen: 2026-09-20 · Amends: PROTOCOL_LORENTZIAN_20260920_glm.md
Status: FROZEN before any V2 run. Owner directive: "make it sufficient" — interpreted
strictly as **more power + better method under pre-registration**, never as tuning on
graded data. If V2 still says INSUFFICIENT, that verdict stands.

## V2 upgrades (the legitimate path to sufficiency)

1. **Depth**: ingest `data/bhavcopy/` (4,048 daily files, two formats, ~2010 → 2026,
   delivery fields present) into `data/lore_deep_glm.db` via the streaming pattern
   (<1 GB RSS). EQ series only. Overlapping cm/sec coverage: sec_bhavdata wins,
   cm fills gaps.
2. **Breadth**: the graded universe becomes ALL symbols with ≥ 250 clean sessions
   (thousands, including delisted-to-history names — survivorship disclosed: names
   that died before 2026 still contribute historical neighbors, but the eval cohort
   is conditioned on having data, which is unavoidable and stated).
3. **Horizons**: 4 and 10 sessions, both primary.
4. **Feature sets**: HOUSE, PINE, COMBINED (union of both, normalized). The Part 3b/
   Part 4 result (house insufficient, pine non-replicating) makes the combined vector
   the open hypothesis.
5. **Statistics**: block bootstrap (block length 20 sessions, aligned to the overlap
   structure) instead of iid; per-era cells as in V1.
6. **Discovery/validation split — the forking-paths killer**:
   - DISCOVERY: 2010-01-01 → 2019-12-31. Any arm may be examined here.
   - VALIDATION: 2020-01-01 → 2026-09-10. An arm is reported APPROVED **only if** its
     discovery result was APPROVED *and* the validation lift holds its CI above zero.
     Arms that pass discovery but fail validation are reported INSUFFICIENT
     (tested-once, failed-replication) — with both numbers visible.
7. **Censoring**: SPEC 9.2 unchanged, and load-bearing (raw unadjusted prints in the
   cm files make corp-action censoring essential).

## Pre-declared verdict rule (unchanged in spirit, tightened in structure)

Per arm × horizon: APPROVED = discovery APPROVED AND validation CI_lift > 0 with
floor ≥ 250 validation events. REJECTED = validation CI_lift < 0. Else INSUFFICIENT.
No threshold, feature, or window may change after any V2 result is seen; that is a
V3 protocol with a new validation split.

## Honesty

Certain: corpus span/format facts above are file-verified. Assumption: DELIV_PER/qty
are as-reported by NSE files (some early files may blank them — treated as missing).
Unverified: nothing has run; no V2 results exist.
