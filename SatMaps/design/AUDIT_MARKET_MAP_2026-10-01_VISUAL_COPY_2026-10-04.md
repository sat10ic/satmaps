# Audit: market_map_2026-10-01.html — visual hierarchy, plain wording and preview fidelity

Attribution-ID: attr-satmaps-root-owner-visual-copy-audit-20261004-001

## Verdict

**Request changes.** Current artifact text contains concrete wording/meaning defects. Saved desktop screenshots show density and hierarchy problems; existing acceptance records do not establish that the current artifact meets the owner's whole-tool plain-language and preview bar. This is NOT a complete fresh-browser audit: browser access was blocked, so current interaction, visibility, contrast and all-route parity remain unverified.

Owner repeated that the screen is cluttered, advanced/jargony and unlike the previews. This is a process failure to enforce an already written bar, not a new cosmetic preference. Tooltip registry coverage and successful render probes cannot substitute for looking at the owner-facing screen and reading its complete visible copy.

## Exact target and evidence classes

- Target: `market_map_2026-10-01.html`, 41,611,407 bytes, SHA-256 `61eee99843986e9524f34eaf9bae91e32032e4d59371e552dab25e2bd9977dc3`. Hash checked twice and unchanged during this audit.
- Current-artifact static evidence: `views/audit/owner_visual_20261004/static_audit.cjs` and `static_report.json`. The script reads bytes and templates only; it does not execute scripts, launch a browser, read storage or make network calls.
- Related saved TODAY screenshot: `views/audit/s27/s27-strip-1600.png`, dated 2026-10-04 20:21:33 local. Its capture script names this canonical filename; however, there is no accompanying artifact hash. Treat it as related saved evidence, NOT cryptographic proof of the exact current bytes.
- Historical S46 staging screenshots, visually inspected here: `views/audit/s46_ste_acceptance_20261003_luna01/1600x1000/drawer.png`, `lab.png`, `breadth.png`. The S46 receipt identifies staged artifact SHA-256 `7D6075C04ED1F14DC74FF7F8E0261FC7BBA96683A6FEEF3A21F19F065CB0AD21`; it differs from the target. These images establish historical defects/composition, not that every defect is still visible today.
- Approved references visually inspected: `design/previews/screens/01_TODAY.png`, `03_stock_drawer.png`, `18e_Lab_edge_heatmap.png`. Reference values are historical, not values to copy.
- Tools: DevTools connection unavailable (missing Chrome DevToolsActivePort). Isolated-browser navigation rejected local file protocol. No browser-policy workaround, alternate automation or local-server bypass was attempted. User confirmed the folder, not an accessible HTTP URL. Fresh visual review remains pending an accessible served build or user screenshots.

## Findings: current artifact

### A01 — P1 / Certain: close-position explanation reverses the range interpretation

Artifact line9972: “At 55%, the close must be in the top 55% of the day's high-to-low range.” Nearby formula is `(close − low) ÷ (high − low)`.

A threshold of0.55 measures55% upward from the low, leaving45% above it. Second check: low100/high200/close155 gives(155−100)/(200−100)=0.55; distance from high is45/100=0.45. The present wording can cause a user to understand the configured check incorrectly.

Repair copy: “The close must be at least 55% of the way from the day's low to its high.” Generate the percentage from the actual setting. Do not change the formula, threshold or filtering behavior. Check0/55/100 and zero-range refusal; show exact dynamic percent, not a constant.

### A02 — P1 / Certain: storage/schema jargon leaks into Record explanations

Artifact line9492: “Published and reconstructed days keep their v1 entries. Snapshot rows use the stored entry_cols. These groups do not mix. Rows stay in stored order.” Line46831 also constructs “compact rows (entry_cols)”.

This explains implementation formats to the trader. Source provenance matters; a raw schema key does not belong in the normal reading path.

Repair default copy: “Original records and rebuilt snapshots are shown separately. Rows stay in their saved order.” Keep exact source-class names, schema and version in expandable **Source details**. Verify this summary against the actual tier definitions before substitution; do not merge cohorts or conceal reconstructed status.

### A03 — P1 / Certain: technical rule IDs remain in ordinary help copy

Artifact line11800 embeds: “IPO_CAPACITY_RULE is provisional, so no fresh name can read Ready until point-in-time IPO replays validate it.” Lines11524 onward also use “cohorts admitted this name”.

Repair visible explanation: “This IPO rule has not been tested. New listings cannot show Ready yet.” Source details may retain the exact rule ID and explain testing with only information available on each historical date. Replace “cohort” with “group” where the grouping meaning is unchanged; retain the precise scientific term in research details when needed. Do not turn untested into tested or remove the refusal.

### A04 — P1 / Certain: old entry-style jargon survives the wording pass

Artifact line12840 renders “Plan level: retest entry at ₹… (E3 limit entry)”. The S46 receipt itself names this residual. Code remains visible in the template despite the graph S46 status DONE.

Repair: “Retest buy price: ₹… · E3” with a first-use definition of E3. Keep the actual entry style, limit behavior, price and no-fill rules. Test Setups and drawer independently; repairing one does not repair the other.

### A05 — P1 / Certain: diagnostic prose claims effectiveness without the necessary qualification

Artifact lines10105–10106 retain “micro-ADR”, “massive rejection wick”, “dead volume”, “would have killed institutional quality leaders”, and heading “Why does the Tiered Gate work?”

This is both dry specialist language and an efficacy-sounding claim. A case illustration is not evidence that a screening rule works generally.

Repair section title: “Why these examples passed or failed the checks.” Short sentences describing the exact measured fields and configured rule; attributed date/source and “Example, not proof of performance.” Keep values unchanged, and retain unknown or inferred inputs. Do not replace this with an unqualified trading recommendation.

### A06 — P1 / Certain static risk; runtime unverified: unknown circuit state starts as safe

Artifact line9634: `<b id="d-circuit">NONE (Safe)</b>`. This is a static initial value, not proof of any real instrument's current circuit status. Runtime code may replace it before the drawer is visible; that timing was not tested here.

Required check: empty/unknown/unmapped/missing-source/slow-load states must never show Safe. Use “Not known” until verified data supports the intended source-defined state. Even “no recorded restriction” must not mean guaranteed liquidity or a guaranteed exit. This requires cold runtime testing before deciding severity of the actual exposure.

### A07 — Required / Certain CSS declaration; computed outcome unverified: typography differs from reference reading hierarchy

Artifact lines17/88 put **Ioskeley Mono first in --font-ui**, including prose; multiple components use11px and several meaningful explanations/counts use10px. The guide asks Space Grotesk/Public Sans UI versus mono numerical metadata. Saved screens show an unusually uniform technical/terminal texture and small dense reading blocks.

Check whether a later owner-approved font decision exists before changing fonts. The required outcome is readable hierarchy, not blind font reversal: prominent title/meaning, readable sentence-case body, mono reserved for values/compact metadata where appropriate. Do not infer a measured contrast or minimum-font failure solely from declarations; verify computed styles and actual viewports.

## Visual findings from inspected saved desktop images

### V01 — Required: rail explanation consumes the primary decision space

S27 TODAY screenshot has a long market instruction block (“Red day or warning… E1 means… E2… E3…”) above an extended Moves list with repeated labels and validation stamps. The reference01 TODAY gives the market/regime an identifiable compact visual block, then the Moves hierarchy. Product has much weaker separation of the key market fact, the heuristic and the technical explanation.

Repair target: one short dated market statement and one short consequence. Keep heuristic/not-validated status nearby; move entry-style definitions into deliberate help. Keep all five required Moves entries and the two Moves/Plans tabs. Do not delete the entries or safety distinctions to make a screenshot sparse.

### V02 — Required: invisible hierarchy, not simply too much data

S27 cards visibly retain much of the approved Newsprint skin: ink flags, large returns, breadth bars, chip strips, blue offsets. It is inaccurate to say previews were followed nowhere. The problem is that surrounding rail prose, tiny categorical labels and repeated warnings compete with those anchors. Return/breadth/relative-strength/reactor abbreviations have little visible explanation.

Use the existing Cards hierarchy. Retain count/source truth; make default labels self-explanatory and reserve exact technical definitions for explicit details. Generic page-level caution may appear once per relevant section; specific row refusals must remain attached to their rows.

### V03 — Required: proof material appears before the screen's main task

Historical S46 Lab screenshot spends much of the viewport on top-industry strips, a left-aligned Direction block in a wide blank area, a long statistics sentence, tabs, warnings and a large explanatory/promotion section before the study queue. The historical Breadth screenshot similarly puts a large Direction/blank region above the main breadth instrument.

Current source contains the corresponding shared tape/Direction markup, but actual current visibility and geometry are unverified. Required runtime check: each route should lead with its own meaningful visual/task, not unrelated global research text or hidden-host leftovers. Preserve a compact market/source context; keep full data/provenance accessible. Do not merely add more explanatory boxes.

### V04 — Required: long plan provenance overwhelms the drawer

Historical S46 drawer does have shaded price bands, a right label gutter and a risk/reward bar—so some clean-chart adoption exists. Its Plan size cell, however, wraps shares/risk/capital/risk%/exposure/entry basis/stop into many lines. Those inputs are essential and must stay discoverable; presenting them as one paragraph makes them harder to verify.

Repair composition: show shares and risk as the primary row; show capital, risk percentage, exposure and entry/stop basis as a clearly labeled compact input list or disclosure. Important refusals remain visible. Keep risk-input transparency; never hide guessed sizing. WHY max-three concise reasons; detailed source education behind its existing disclosure, not expanded by default.

### V05 — Required: data-grid labels are not plain language merely because tooltips exist

Historical Breadth header exposes R10/R20/R50/R200/NH/NL/MBI and a long black explanatory header. Lab queue titles contain abbreviations/schema-like names; heatmap reference itself contains family codes, P6, n val, ciLo and BH verdict.

A literal1:1 copy of every preview word would preserve part of the user's complaint. Preserve approved **visual anatomy**, but apply the later plain-language correction to labels and explanations. Example: “Stocks above the10-day average”, “New highs / new lows”, “Average result after costs”, “Trades measured”. Provide exact period/formula/denominator and source terms in first-use help/details. Keep uncertainty, threshold and scientific meaning; do not relabel provisional KEEP as validated.

### V06 — Required: old chart reference is not safe to copy byte-for-byte

Inspected03 reference mixes total risk with per-share reward. This was already reported in guide§9 and is tracked by S45. It is not a new measured current-artifact bar bug in this audit. Correct paired units while preserving the reference's clean composition. Use exact engine values, not preview prices. Do not fix formatting by reproducing known bad numbers.

## Why the earlier acceptance process missed this

Certain: S46's receipt explicitly distinguishes tooltip coverage/registry counts from full plain-language comprehension and names residual terminology. S46 graph evidence points to a different staged artifact. S16 remains RUNNING and S17/S45 TODO in the graph read during this audit: current Lab and chart/heatmap fidelity is not recorded as complete. That explains missing acceptance, not an excuse to present current output as polished or complete.

Likely: accumulated features were verified individually for presence/coverage while their combined owner reading path was not reviewed after later additions. The visual symptoms support this; the full build lineage and current runtime need a separate evidence-backed check before declaring this the sole root cause.

## Mechanical remediation order — no implementation performed here

1. Freeze/hash the exact served artifact; capture actual TODAY, drawer, Breadth, Lab overview+heatmap, IPO, EP, Screener, Record, Map and Flow at1600×1000 and1280×800. Same edition and comparable states for reference pairs. No mobile runs. Capture More menu, missing-data/refusal and keyboard behavior.
2. Fix A01's meaning error first; check A06's unknown state. Do not change trading math/account values.
3. Inventory **visible text** on all those routes, including later-added IPO/EP/Screener/source views, expanded details, tooltips, errors and null states. Classify ordinary copy versus mandatory technical/source terms; definitions hidden in title attributes do not satisfy clear default language.
4. Fix reading hierarchy using existing owners: S45 chart/heatmap parity; S16/S17 Lab; S61/S62 new IPO/EP graphics; S28 whole-tool final reading/visual check. Treat S46 historical acceptance as bounded evidence, not exemption from the final copy check. Do not add another UI product or duplicate build node simply to fix these findings.
5. Pair actual screenshots with approved references. Preserve graphs and values; relocate supporting details rather than replacing graphics with prose. Check source/censor/null/refusal meaning, keyboard access and reduced motion. Numbers snap, shapes use approved motion only.
6. Re-run unchanged payload/ranking/levels/sizing conservation and exact numerical fixtures. Then repeat the visible-text read and visual review on the **same final artifact hash**. Record before/fix/after for every finding; no after-state claim from passing tooltip tests alone.

## Before / fix / after issue record

| IDs | Before evidence | Required fix | After status |
|---|---|---|---|
| A01 | Current line9972 + formula | Correct relative-range wording; preserve cutoff | NOT FIXED / NOT TESTED |
| A02–A05 | Current lines9492/46831/11800/12840/10105–10106 | Plain default text, attributed source detail, no efficacy implication | NOT FIXED / NOT TESTED |
| A06 | Current line9634 static placeholder | Runtime unknown-state safety check | RUNTIME UNVERIFIED |
| A07 | Current CSS17/88 + saved images | Review actual font decision/computed size/readability | RUNTIME UNVERIFIED |
| V01–V05 | Named saved screenshots and references | Reduce simultaneous prose/metadata, preserve meaning and visual anatomy | HISTORICAL EVIDENCE; CURRENT RECHECK NEEDED |
| V06 | Known03 reference/guide§9/S45 | Matched monetary units, current engine values | CURRENT PRODUCT UNVERIFIED |

## Coverage and limitations

Current static artifact: inspected and hashed, not executed. Saved images: TODAY, drawer, Lab overview, Breadth; references: TODAY/drawer/heatmap. Current interactive routes, current heatmap/IPO/EP/Screener/Map/Flow/Record appearance, measured contrast/performance, accessibility order and numerical engine correctness: **not certified**. No product source, graph status, provider, data, account setting, accepted release or browser security was changed. Review documentation and a read-only audit helper only.

This is STE-based plain-language review, not a formal ASD-STE100 certification. No financial recommendation or efficacy claim is made.

Model signature: exact-model-unavailable / Codex desktop / identity_basis unknown; host/system inspected, exact active identifier unexposed.

