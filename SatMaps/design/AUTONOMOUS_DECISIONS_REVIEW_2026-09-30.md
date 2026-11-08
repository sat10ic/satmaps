# Autonomous decision review — before graph resume

Attribution-ID: attr-satmaps-autonomous-review-20260930-001

## Verdict

The ledger contains many reasonable implementation choices, but a decision's rationale and a gate's completion are different claims. In particular, DEC-021 and DEC-024 do not establish complete visual acceptance. Do not inherit their broad pass/parity claims into the current release gate.

Sources reviewed: `AUTONOMOUS_DECISIONS_2026-09-29.md` (DEC-001–025), `SPEC_LOOP_CONTRACT_2026-09-29.md`, consolidated spec §§1–3/6/9, current `build_graph_spec_v1.json`, `CHECKPOINT_A_RECEIPT_2026-09-29.md`, `CHECKPOINT_A_VERDICT_2026-09-29.md`, `S11_OVERLAPS_NOTE_2026-09-29.md`, `S14C_PARITY_TABLE_2026-09-29.md`, `S14C_RECEIPT_2026-09-29.md`, `S14D_RECEIPT_2026-09-29.md`, and the new visual implementation guide. The owner's current rejection of preview fidelity and newer guide outrank an older delegated cosmetic acceptance.

## Decision-by-decision assessment

“Sound rationale” below is not a claim that the implementation or historical measurements were independently replayed.

| Decision | Logical assessment | Required evidence / present limitation |
|---|---|---|
| 001 execution grant | Consistent with the recorded grant. | Grant is quoted in the ledger; do not extend it to destructive operations or override newer owner instructions. |
| 002 exact next-open E2b | Sound separation of feasible next-session execution and diagnostic close fills. | Engine work must test gaps, costs, circuit/availability and fill timestamps. “Exact” is an execution model, not proof every order fills. |
| 003 corporate actions | Fetch/verify-or-quarantine is sound. | A plausible count or a few explained jumps is insufficient for blanket adjustment approval. Verify event type/date/factor and source coverage for affected episodes; unexplained cases stay quarantined. |
| 004 corporate-family lane | Source-backed deferral matches spec §4 D3. | Ship other discovery lanes; do not call the ownership lane implemented. No ticker-brand inference. |
| 005 11px marker floor | Sound accessibility choice. | Recheck real chip density and contrast; a font-size floor alone is not accessibility proof. |
| 006 laptop-only receipt | Historically conditional on the recorded laptop-only instruction. | New guide explicitly asks for mobile capture. That restores current capture scope; historical exclusion cannot waive it now. |
| 007 inline libraries | Offline constraint is sound; permission alone does not justify a dependency. | New guide permits existing WAAPI fallback. Vendor only if necessary, with license/version/byte/performance review; no CDN. |
| 008 whitespace join fix | Sound bounded data-normalisation change. | Recompute unmapped/duplicate counts and member identity preservation on the actual build. No unrelated grouping changes. |
| 009 Map overlap diagnosis | Sound visual-only authorisation. | Keep data/sorting protected; source and screenshot must show the actual regression fixed. |
| 010 two reasons | Deterministic and traceable; not a fabricated score. | They are priority-selected reasons, not statistically proven “strongest”. Full reasons must remain reachable. |
| 011 ranking arrows | Sound if prior published session is the actual immediate trading-session predecessor. | Confirm identity, lane, universe and rule-version compatibility; otherwise unknown. Do not compare a stale snapshot as if it were yesterday. |
| 012 nightly scheduling | Conditional rollout is reasonable. | Independent idempotence, failure handling, source freshness and artifact replacement checks required before scheduling. A dry-run or one exit-0 alone is insufficient. |
| 013 delegated visual verdict | Labelled delegation was honest about authorship. | It cannot convert incomplete acceptance evidence into a full product pass; newer owner-look requirements remain open. |
| 014 unknown timing | Sound and explicitly supported by spec §4. | Keep raw distance/unknown until candidate timing policy is frozen and replayed. |
| 015 theme bump ranks | No-fabrication rule is sound. | Different-window ranks are not chronological rank history. Label window comparisons as such; do not invent rank-movement timestamps. |
| 016 Lab wiring | Honest provenance and illustrative stamps are sound. | Do not use an artboard as proof the product Lab shipped. Missing studies do not prevent wiring real queue/ledger and unavailable-result states. |
| 017 seasonality | Descriptive, no ranking/gating is sound. | Current guide extends reviewable Index/Sector/Sub-industry graphics; old “Lab-only” wording cannot silently suppress that requested surface. Counts, dispersion, eras and multiplicity remain necessary. |
| 018 constraints | Sound protections. | Apply uniformly; engine repairs are a separate authorised workstream, not a loophole for visual changes. |
| 019 restoration incident | Backup, explicit uncertainty and degenerate-write protection are sensible. | Derived restored rows must retain provenance and not be treated as original audited trading records. Replay the guard on small fixtures before trusting it. Original status remains unrecoverable per ledger. |
| 020 overlap fix | Specific six-cell/five-column explanation is supported by the referenced note. | Ancestor skipping must not hide true sibling/content collisions. Historical note is not current-product proof. |
| 021 conditional Checkpoint A | Honest exclusions, but overbroad closure. | Product Night was absent, contrast covered only selected product surfaces, recording deferred, Record defects open. Reference Night contrast does not validate product Night. Keep full G5 open. |
| 022 suffixed queue order | Logical correction to numeric-prefix sorting. | Test stable tie order, dependencies, suffix IDs and stall handling; do not rely solely on the claimed next pick. |
| 023 shared-element morph | In scope and independently measurable. | Re-run interrupted/rapid navigation, reduced motion and stale transforms on the current artifact. Historical 11/11 is not a fresh pass. |
| 024 parity/supersedes | Not sufficient as a blanket aesthetic verdict. | “Denser real-data superset” does not prove preview component fidelity. Current baseline visibly retains boxed hero values, tiny ellipsised chips, and unreadable dark Settings panels. Reopen the affected visual obligations. |
| 025 residuals/stall | Unblocking a process stall and routing omitted work are sensible. | Equal card heights do not resolve blank space, chip legibility or reference geometry. S-14e source edits require built-artifact confirmation. |

## Independent current evidence

Baseline artifact `market_map_preview_visual_baseline_20260930.html`, session 2026-09-29, SHA256 `7C1F534CFB1C91131481213886181582085652227271E0A31F963AA7BBFB201E`. Build exit 0. Main capture `views/audit/visual_v1_baseline_20260930/report.json` reports nine routed screens, 186 TODAY cards, 1,304 unique card tickers, stock drawer open, no console/page errors or remote requests. This proves rendering, not aesthetic approval.

Root directly inspected baseline TODAY, Map, theme drawer, Settings and Ctrl-K images against reference TODAY/Settings. Settings visibly has dark low-contrast text on dark panels. TODAY keeps hero-number boxes and three narrow cards with severely truncated tickers, unlike the reference's paper hero and broader two-card layout. Supplement OS-dark preference leaves the product on the light signal theme; this is not product Night evidence.

## Words/Numbers — live defect confirmed; design choice open

Fresh independent component contrast check: `node tools/sb_contrast.cjs market_map_preview_visual_baseline_20260930.html --screen today --json views/audit/visual_v1_baseline_20260930/contrast_today.json` exited 1, reporting **95 failing text nodes despite zero token-pair failures**. The repeated mixed-mood flag is ink text on an ink background (ratio 1.0 at 11px). This directly demonstrates why old palette/token passes cannot establish current component correctness.

Luna's source trace reports mode persistence through `STATE.mode`/`satmaps_mode`, copy changes in TODAY, metadata visibility differences in Cards, and beginner/pro behaviour elsewhere. Therefore a wording-only label is potentially misleading. Root requested live toggle/reload/screenshots before recommending retention, renaming or removal. No removal is authorised by this review. Also investigate same-baseline Settings values (2% / 25%) versus masthead values (3% / 8%); do not infer which is correct or change risk policy without identifying the source-of-truth mismatch.

Root ran the strengthened supplemental harness against the frozen baseline: `views/audit/visual_v1_baseline_verified_20260930/supplement/report.json`, exit 1, zero console/page errors and remote requests. Numbers click correctly sets `STATE.mode=pro`, stored mode `pro`, Words inactive / Numbers active. After reload, state and storage remain `pro` but Words is active and Numbers inactive. This is a confirmed selection-state inconsistency, not a hypothesis that the preference failed to save. The first card chips also differ across modes (Words begins with NURECA; Numbers with POLYMED), confirming that the visible stock surface is not wording-only. The Words drawer-open check failed, but a legacy alternate flow could explain it; do not call that a drawer defect without tracing the actual click path.

Recommendation to the owner: one consistent analyst view with local explanations. Alternative: retain an explicitly named Simplified/Detailed control whose visibility changes are documented and tested. Owner choice requested asynchronously; no global-mode removal or ranking change made pending that choice.

## Graph-resume rule

Code-level process defect still present: `design/spec_loop.py` lines 123–135 automatically sets a twice-stalled node to `BLOCKED` and tells the executor to set `BLOCKED`, while its own contract reserves that status for external-data waits. DEC-025's manual unblocking treated one incident, not this root cause. Before trusting exhaustion, distinguish process stalls from real external waits; fix/test the picker policy as a separate executor slice rather than repeatedly bypassing it or inventing evidence to clear the stall. The numeric-prefix `_num` correction from DEC-022 is present in current source (lines 55–57), and Python stable sorting preserves graph insertion order for equal numeric prefixes; historical next-pick execution remains a separate claim.

Finish the priority visual work first. Before graph resume, reconcile the current graph's DONE states for S-08/S-10/S-14c with their narrower actual evidence, add/reopen concrete product verification work, and preserve historical receipts rather than rewriting them. In particular no future canonical-release gate may rely on reference-only Night checks or the owner's rejected blanket parity verdict. Root owns these transitions after review; Luna implements code.

Risks: this is a logic/authority/source review plus a current visual spot-check, not a replay of every historical test or engine result. Fresh engine and execution checks remain required at their graph nodes. Final Words/Numbers recommendation awaits the live diagnostic.
