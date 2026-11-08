# Brief: HTML presentation deck for the SMC / Wyckoff / Fib polymorphic backtest

You are the implementer. Do this yourself; do not delegate.

## Goal
Build ONE self-contained HTML slide deck (presentation mode) that shows the owner the study's results with real data visualizations. The owner is an NSE swing trader, not a statistician. Every slide must answer one question in plain words first, then show one chart that lets him SEE the answer in 3 seconds.

## Binding skill (must actually use it; cite what you used)
Skill folder: `C:\Users\satta\.claude\skills\lieflat-charts\` (read access via --add-dir).
1. Read `SKILL.md` fully (it is in Chinese; follow its rules), then `presentation-catalog.md` and `catalog.md`.
2. Use **presentation mode** (演示模式): pick the presentation template per `presentation-catalog.md` (compare at least 3, record why you chose one).
3. Every chart: pick its type from `catalog.md` (Lupi L1–L15 / Basics F1–F13 first), open the real gallery implementation in `templates/`, and build from that card's code skeleton. Do not invent chart code from scratch.
4. Colour: the owner's product identity is brutalist newsprint + Electric Blue. Use the skill's Mono base with ONE custom accent `#1F3BFF` (electric blue) for "the setup" and a muted grey for "random twin baseline"; red `#D7263D` only for negative R. Apply it to the whole deck uniformly (the skill forbids mixed palettes).
5. At the end of `deck_build_notes.md` list, per slide: presentation template file, chart ID (e.g. L7 / F3), gallery file and card title used.

## Data (the ONLY source of numbers — never type a number by hand)
- `C:\Users\satta\Downloads\koreanguy\SatMaps\design\data\smc_poly\edge_map.json` — `summary` block (per-family pooled stats, paired delta + CI, win rate, holdout mean, fill/void counts, heat tables sector_state×chop and regime×chop, monthly series, delivery coverage, missing twins), `primary.rows` (preregistered FDR cells: cell, N, means, CI, q_value, holdout, status), `exploratory` (other exits; NOT corrected — must be labelled so).
- `...\smc_poly\dryrun.json` — raw/fresh signal counts, declared cells, axis counts.
- `...\smc_poly\REPORT.md` — cross-check only.
- Context (for wording, not numbers): `C:\Users\satta\Downloads\koreanguy\SatMaps\design\SMC_POLY_STUDY_SPEC_2026-11-01.md`.

Write a small Python build script `C:\Users\satta\Downloads\koreanguy\SatMaps\design\data\smc_poly\deck\build_deck.py` that reads these JSON files and injects the numbers into the HTML (embed the data as a JSON `<script>` block). Python: `"C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe"`. Re-running the script must reproduce the deck byte-identically.

## Slides (in this order; drop a slide only if its data is absent, and say so in the notes)
1. **Answer first.** One sentence per family: positive/negative after costs vs the random same-day twin, and whether any cell passed FDR + holdout. Big-number layout.
2. **Why this test differs from the old one.** Old PA-dials pooled −0.38 to −0.49R (from the spec's sources line) vs now: conditioned cells, same-day random twin, FDR, sealed holdout. Text + small diagram, no invented numbers.
3. **The six setups** — one-line rule each + source book (Unicorn, Wyckoff 2.0, Jon Fibonacci). Small multiples of signal counts: raw → fresh → filled → scored (funnel per family).
4. **Setup vs random twin** — per family: mean net R, mean twin R, paired delta with 95% CI (dot + whisker or dumbbell). Zero line prominent.
5. **Where it works (if anywhere): sector × market-chop** — one heat table per family (small multiples), cell = mean net R, N printed in the cell, cells with N < 30 hatched/greyed.
6. **Regime × chop** — same treatment.
7. **Top cells** — table/ranked bar of preregistered cells sorted by shrunk R: N, CI, q, holdout R, status. Highlight any PROMISING/PROVEN; if none, the slide title says "No cell survived" plainly.
8. **Stability over time** — monthly net R per family (small multiples, bars, holdout window shaded).
9. **Exits** — primary vs exploratory exits per family (labelled "exploratory, not corrected").
10. **Caveats** — delivery coverage %, missing twins, voids, survivorship in theme membership, one-window-only, what was NOT tested (intraday, VIX, FII/DII, survival layer). Text.

## Round-2 amendments (after your first report)

1. **Do not run Python.** Your sandbox cannot execute it. Write `build_deck.py` and any template files only. The orchestrator runs the build, the twice-run diff and the spot-checks. In `deck_build_notes.md`, still list the 10 spot-checks you expect (JSON path → expected value → slide) so the orchestrator can verify them.
2. **p-values.** `edge_map.json` has no per-cell p. `build_deck.py` must derive an APPROXIMATE one-sided p per cell, the same way the grid does:
   - p = max(p_net, p_paired);
   - each p = 0.5·erfc(z/√2), with z = centre / (half-width / 1.96) taken from `ci` (for p_net, centre = `raw_mean_r`) and from `paired_ci` (centre = its midpoint);
   - if a CI is missing, p = 1.
   - Also compute the Benjamini-Hochberg q over all cells from these approximate p's.
   - Label every such number "approx. p (from 95% CI)" on the slide.
   - Show the BH bar for rank 1, which is 0.10 / number of cells.
   - Do not present approximate p's as the grid's own values. The grid's q (all 1.0) is the official value; show both.
3. Everything else in the brief stands.

## Orchestrator gate findings (must appear in the deck, on slides 1, 7 and 10; wording may be tightened, facts may not change)

- **No cell passed FDR.** All 833 preregistered cells have q = 1.0. The smallest single-cell p is about 0.006, and across 833 cells Benjamini-Hochberg needs about 0.0001. Status counts: 16 PROMISING (N ≥ 30, mean > 0, positive in both halves of the window), 817 UNPROVEN, 0 PROVEN.
- **Harness defect found and disclosed.** `grid.passes()` requires `cvar_floor_r` to be set, and this study (like Phase D) left it None. So no cell could pass development, and per-cell holdout was never opened. Because the FDR result above already fails every cell, this defect did not change the verdict. It does mean the per-cell holdout columns are empty by design; say so.
- **Holdout peek disclosure.** Family-level pooled holdout means were computed in the summary block, so the orchestrator saw them. Per-cell holdout outcomes were never computed.
- **Random twins lose money too.** Pooled baseline R is negative for most families. The honest comparison is the paired delta (setup minus same-day random twin), not the raw mean.
- Framing (owner rule): pooled negative or no-FDR means **UNPROVEN, not rejected**. Studies are not vetoes; PROMISING cells are candidates for forward paper trading, not for live money.

## Output
- Deck: `C:\Users\satta\Downloads\koreanguy\SatMaps\design\data\smc_poly\deck\SMC_POLY_DECK.html` (single file, opens offline; keyboard/arrow navigation per the template).
- Notes: `...\deck\deck_build_notes.md` (template + chart IDs per slide, any slide dropped and why, every number's JSON path).

## Rules
- No number that is not read from the JSON. No fabricated labels. If a field you need is missing, show "not in data" and list it in the notes — do not compute substitutes silently.
- English only.
- Do not edit any file outside `SatMaps\design\data\smc_poly\deck\`.
- If apply_patch fails on a file, STOP and report — no PowerShell/cmd/git-restore workarounds.
- Self-check before finishing: run build_deck.py twice and diff; open the HTML text and confirm every slide's numbers match the JSON paths in the notes (list 10 spot-checks in the notes with JSON path → value → slide).

Final report (in your -o file, max 20 lines): files written, presentation template chosen + why, chart IDs per slide, slides dropped, spot-check list, anything you could not do.
