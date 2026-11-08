# Discovery is not a measured edge — gate-policy review

Attribution-ID: attr-satmaps-discovery-gates-review-20260928-001
Attribution-ID: attr-satmaps-discovery-execution-brief-20260928-001

## Coding directive — do this in order

**Goal:** Sugar-like fresh group moves and WELCORP-like persistent leaders appear near the top of TODAY even when no setup fires, `computeLevels()` refuses a plan, or the statistical edge table is unvalidated. This is a discovery feature, not an automatic buy list. Preserve the existing Cards, Flow, Focus Zone, and `Plans tonight` section; do not change risk %, stops, sizing, or `config/gates.json` in this slice.

### 1. Prove the input on the exact build (no UI work yet)

- In the latest generated payload, record the session/build identity and inspect `DATA.themes`, `DATA.rows`, and `DATA.fzZone` for Sugar and WELCORP. Confirm whether `burstState`, `burstN`, `burstNMembers`, `c63`, `wStageTxt`, `wStageSinceSess`, and `rs63Pctile` survived packing. Check the **actual decoded** rows, not only builder variables. Use the supplied screenshot names as investigation cases; do not assume their chart dates equal the payload date.
- Recompute the WELCORP entry/stop/target R:R from the same payload and name which function emitted each level. The pasted levels imply 1.078R, not 1.21R, and entry below close. Do not change level logic before this mismatch is reconciled.
- **Pass:** a small receipt lists source build, field presence/values, and each name's current route: raw row → setup membership → gate result → plan state → current screen/bucket. **Fail:** missing or stale payload values; fix the build/packing path first. `grpBurst` is useful for member labels but **not needed** to display the theme-level burst, so do not let that defect block step 2.

### 2. Add one discovery-first `Moves worth inspection` strip to TODAY

- Build from `allActiveRows()` and `DATA.themes` in `ui/js/app.js`/`ui/js/today.js`; do **not** start from `r.setups.length`, `fzMembers()`, the Ready tab, `paBucketOf()`, or `evaluateStockGates()`. Put this strip before `Plans tonight` in `renderToday()`. Keep its code isolated from the existing plan renderer.
- Lane A, **Group burst:** show every theme with `burstState === 'BURST'`, ordered by `burstN / burstNMembers`, then `thrustN`, then name. Print the denominator, eligible/liquid coverage, payload as-of date, and `observed, not validated`. Let the user open the existing group/member view; do not fold `burstScore` into a claimed edge or Focus Zone rank.
- Lane B, **Persistent leaders:** from rows with a valid `c63` and an advancing `wStageTxt`, order by `c63` descending, then `wStageSinceSess` descending, then RS percentile. Show `c63`, `c126` when present, Stage-2 duration, RS, and distance/extension. This must work for a row with zero current setup tags. Label it `trend observed`, not `Ready` or `high confidence`.
- Deduplicate a stock appearing in both lanes but retain both reason badges. Keep the on-screen list small and offer an expand/full-list control; do not silently truncate the underlying result. A click opens the existing stock drawer. After ranking/selection, call `planFor(row)` only to annotate `plan available` or the exact withheld reason; **never** use its verdict to remove the observation.
- **Pass:** a Sugar BURST is shown with negative group RS and `burstValidated:false`; the payload's WELCORP is shown when its persistent-trend fields qualify even if `rrShortfall:true`; a circuit/T2T mover can be inspected but cannot be mislabelled as an executable plan. Existing Cards/Flow and `Plans tonight` output remain unchanged.

### 3. Make suppression auditable, not invisible

- For each displayed or omitted investigation name, provide one machine-readable discovery receipt: `source_session`, `symbol`, `lane`, `observed_fields`, `rank`, `visible_position`, `plan_state`, `gate_reasons`. A missing field is `unknown`, not zero. Show `not in discovery` separately from `plan withheld`.
- Keep `config/gates.json`/net-R validation solely on the measured-edge claim path. Do not make a `burstValidated:false` flag remove a factual burst from this strip. Do not alter the default `safeExecOnly` or plan gates in this task.
- **Pass:** an as-of replay of the user-supplied Sugar and Welspun investigation cases tells us, per name, whether it was observed, where it appeared, and why a plan was or was not offered. No `measured edge`, expectancy, or win-rate label appears for BURST.

### 4. Add common-ownership co-movement only after the first strip works

- Create a reviewed, dated symbol→corporate-family mapping with provenance; do not infer ownership from ticker spelling or shared brand. Treat it as a third **grouping** dimension beside sector/sub-industry, not as a new setup or plan gate. Reuse the same discovery strip and receipt schema.
- **Pass:** the mapped Welspun entities can be inspected together even across different sub-industries; unmapped or historically pre-affiliation dates are not grouped. If point-in-time mapping is unavailable, mark this step blocked and ship steps 1–3 without a speculative group claim.

### Release check

Run the existing builder and UI checks on a preview artifact, then inspect TODAY at laptop width. Check the exact decoded payload and DOM, not only green unit tests. Require no changes to current plan/sizing outputs and no overwrite of the canonical HTML until the owner inspects the preview. The old engine audit remains open for **measured edge**, but it is not a blocker for this explicitly descriptive strip.

## Owner constraint

SatMaps V1 is a personal, high-risk, fast-account-mover **discovery** tool. An unvalidated opportunity may be shown and ranked for inspection; absence of a measured trading edge is not a reason to make the name invisible. The UI must still distinguish observed facts from forecasts, proposed plans, and statistically validated net outcomes. No sizing, stop, or risk-default change is authorized by this review.

## What the current paths actually do

- `ENGINE_CORE_AUDIT_2026-09-27.md` says `config/gates.json` is **not safe as a measured-edge stamp**: it draws from gross `r_geo_floored` cells, not the net-R table. That verdict does **not** establish that the burst observation or all discovery rows are unsafe to display. The audit itself leaves current UI consumption of `gates.json.mean_val` unverified.
- The live UI's `DEFAULT_GATES_CONFIG` in `ui/js/app.js:4-34` is a different, local-storage quality-gate system. `evaluateStockGates()` (`app.js:7392-7470`) can reject BE/BZ/SM/ST/T2T, circuit, turnover, ADR, close-location, and setup-volume cases. `planFor()` (`app.js:7507-7517`) uses that result to withhold a plan on TODAY and the drawer. `safeExecOnly` is currently false by default, so the general radar's filter at `app.js:2035-2043` is not the sole cause of misses.
- The general radar starts from rows with a recognized setup and `ladder < 2` (`app.js:2018-2022`), defaults to the **Ready** tab (`app.js:2059`), and its Ready filter requires an unrefused level and `at`/`extended` entry (`app.js:2082-2086`). The subsequent buckets can hide a row for refused stop, chase, circuit/T2T, or fewer than one share (`app.js:2465-2481`). This conflates *being worth seeing* with *having this model's executable plan*.
- Focus Zone has a narrower cohort test (Delayed EP / RS leader / Young IPO), then `fz_common_gates()` rejects under-₹5Cr ADTV, T2T, circuit, absent pivot/stop, refused/wide stop, or a `wait` entry (`build_theme_matrix.py:6295-6347`), then caps BULL/CHOP/BEAR to 8/5/3 (`:6449-6498`). It cannot be the universal momentum radar.
- The new `compute_group_burst()` is an **observational** group-count/tail statistic (`build_theme_matrix.py:4857-4930`). It changes a non-LEADING theme's *state label* to `BURST`, but deliberately does not change theme score/rank (`:7820-7839`). Marking it `burstValidated:false` is correct; using that flag to suppress its raw observation would be a category error. Report both total members and eligible/liquid members. Do not label it predictive until forward tests exist.
- `getRankScore()` uses RS percentile, rVol and a theme-state weight (`ui/js/app.js:1920-1932`); it does not use `c63`, `c126`, or Stage-2 duration. The builder computes those fields, but a long-running leader without a recognized fresh setup can remain outside the ranked radar. A same-brand/common-ownership grouping is not represented by the sector/sub-industry hierarchy; its entity map needs an independently maintained, point-in-time source before being treated as fact.

## Corrections to the supplied WELCORP diagnosis

The supplied numbers say entry ₹2,784.80, stop ₹2,240.20, target ₹3,371.69, close ₹2,832.40. Entry is **₹47.60 below**, not above, that close. Risk is ₹544.60 and reward ₹586.89; their ratio is **1.078R**, not 1.21R. Stop distance is 19.56% of entry. This arithmetic discrepancy must be resolved against the exact payload/plan version before diagnosing the pivot rule. The supplied price/return/RS/Stage-2 observations and latest rendered artifact were not independently replayed in this review. `rme250` is a rank of normalized extension to a moving average, **not** the same measure as consecutive bars above a 200-EMA; it is not a direct persistence counterpart (`build_theme_matrix.py:4250-4259`, `:4389-4411`).

## Recommended product boundary

1. **Observation radar, always visible:** rank *what is moving now* separately on three clocks: group burst (days), persistent individual momentum (weeks/months), and explicitly sourced corporate-family co-movement. A row needs valid identity, timestamped market data and a named evidence trail, not a valid trade plan. Preserve setup labels as facets; include names without a detector hit. Keep the top display compact through clustering and a user-set capacity, with the full searchable list and exclusion ledger one click away.
2. **Plan layer, conditional:** compute entry/stop/size only when required inputs are present. Put `plan unavailable` / `wide stop` / `circuit or T2T execution constraint` next to the observed move; do not silently remove the name from discovery. For a high-risk profile, risk warnings inform, rather than pretending a ₹5Cr liquidity floor or R:R cutoff defines alpha. Do not silently change money math.
3. **Measured-edge layer, strict:** net-of-cost, point-in-time, independently replayed evidence may earn a measured-edge label. Until the engine audit is resolved, omit claimed expectancy/validated ranking from action surfaces. A descriptive `BURST` badge can ship without that stamp.

## Acceptance test for the blind-spot fix

Build an as-of-date replay ledger with the four supplied sugar charts and user-nominated Welspun names as **investigation cases, not winning-trade labels**. For each, capture source row, setup membership, each gate and bucket reason, theme/group state, rank, and exact visible screen position. Measure `observed mover -> radar visible`, `radar visible -> plan available`, false-positive volume, and time-to-first-appearance separately. Reconcile the supplied WELCORP levels against the actual payload version. A corrected detector is not an edge claim until forward outcomes, costs and executable fills are tested.

## Boundaries

No engine/config/UI change or backtest was made here. The build-in-flight card stamp and the reported row-level `grpBurst` payload omission were not runtime-verified. Current builder source declares `grpBurst` keys on every row before the columnar pack (`build_theme_matrix.py:7660-7671`, `:8771-8772`), so an omission in a previously built artifact requires an exact source/build/hash comparison, not an assumption that `rows[0]` lacks keys. The four screenshots are hourly visual evidence of a sugar move; they do not establish entry quality or subsequent returns.
