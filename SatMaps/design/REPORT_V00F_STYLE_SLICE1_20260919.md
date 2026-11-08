# V00F style slice 1 — the merged light base (owner direction, 2026-09-19)

Attribution-ID: attr-satmaps-v00f-style-slice1-20260919-081

Owner direction (this session): light base instead of ink-dark, merged from OpenAI showcase
**Sparkboard / idea-intake** (white cards, coral brand accent, active-nav pill) + **WanderNote**
(warm ivory, serif editorial display), on the existing tool stack (D3 + Lightweight Charts +
the token layer). Functional spine unchanged: `FEATURE_MATRIX_2026-09-19.md` Parts D/E/H
(disclosure tiers, six pillars, W/A/S, plain-English brief); the owner's light-base call
revises Part J's ink-dark surface line (Part E explicitly reserves that right to the owner).
References captured to `views/ref_ideaintake.png`, `views/ref_wandernote.png`, `views/ref_pulse.png`.

## What changed

1. **Token layer flipped to light** (`rts_tokens.css`, same token names — the single-source
   mechanism doing its job): ivory page field `#f4f1e9`, near-white panels, ink-navy text,
   darkened semantic statuses (action `#7f5800` dark amber, evidence deep teal, calm forest,
   hazard red, experimental violet, absent grey), light terrain ramp (darker = richer),
   paper-appropriate engrave/hatch/fog/weather tokens, `color-scheme: light`.
2. **Contrast gate enforced the palette**: `action/ink-deep` measured 4.48 → action darkened to
   `#7f5800` until every rendered pair clears 4.5. Brand pair added (`brand` on canvas/deep);
   the `action/ink-deep` pair was REMOVED because the brand chip (its only renderer) moved to
   `--brand` — an unrendered pair is a false claim by this file's own rule.
3. **Sparkboard merges**: `--brand` coral token; brand chip + active route pill (soft coral
   tint, pill radius) restyled.
4. **Boot-UX fixes from the owner's screenshot** (same session, pre-light):
   `.cmdbar-top`/`.cmdbar-nav` now wrap (the scarcity HUD was being crushed into a ~130px
   column and the page scrolled horizontally at ~1816px); scarcity note shortened
   ("unavailable — no constants (V96); fail closed"); roster rows no longer ghost
   (dashed outline replaces opacity/hidden); Brief lines compacted; header notes share one row;
   dark `rgba(0,0,0,.5-.6)` shadows replaced with light `rgba(38,48,60,.16-.20)`.
5. Three new checks green (`v00e.disclosure_tiers_are_mode_invariant`,
   `v00e.licence_disclosure_artefact_present`, `v00e.playtest_protocol_frozen`) — total 141.

## Verification

- `node tools/verify_rts_game.cjs` → exit 0; `checks: 141, failed: 0` (contrast pairs
  recomputed from the light tokens; 24 pairs measured, all ≥ 4.5)
- `node tools/verify_rts_states.cjs` → 8/8 PASS, page errors 0
- Screenshots: `views/light_boot.png` (brief), `views/light_decide.png` (decide phase, 1816×950)

## Limitations / next style slices

- One flaky observation: `v00e.live_watch_monitors_predeclared_plans_as_planned` failed once
  mid-session (VIJIFIN plan missing) and passed on repeated runs with unchanged code — not
  reproduced since; watch it.
- The atlas (terrain walls, labels, weather layer) is token-driven and now light, but its
  composition was designed dark — a visual pass on the Campaign map route is next.
- Type merge not yet done: Sparkboard's heavy sans for section heads vs WanderNote serif
  display — current build keeps Fraunces everywhere; propose: serif for the brand/hero, heavy
  ink-navy sans for column headings.
- Dark chrome residues: the harnesses emulate `colorScheme: dark` (explicit tokens win) and
  native select dropdowns render per-OS until V00F packaging.
- The sticky command panel can overlap long roster text at short viewports.
