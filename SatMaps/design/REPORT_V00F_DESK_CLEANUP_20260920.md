# V00F — owner six-point desk cleanup (2026-09-20)

Attribution-ID: attr-satmaps-v00f-desk-cleanup-20260920-087

Owner defect list, each with its fix:

1. **Formula text on cards** → the proxy formulas and the family rule moved to the T2 audit
   slot (`v00e.audit_prose_at_t2_plan_leads_the_card`: T1 clean, formulas + rule at T2).
2. **Disclaimers drowning the plan** → per-card FIXTURE tags, proxy notes and family-rule
   paragraphs removed from T1; the plan row now LEADS the T1 body; honesty is said ONCE per
   screen by the persistent `#honesty-badge` ("FIXTURE PROXIES · NOT CALIBRATED", full detail
   on hover). Per-screen keepers: the quadrant's fixture tag, the ladder's pillar-4 note, the
   Dispatch watch-out — one each, not per card.
3. **Developer controls out of the product UI** → fixture selector hidden (dev/harness only,
   `setFixture` API unchanged for the tooling); density explainer line deleted (the toggle
   self-labels); the "PRESENTATION: fictional shell…" Brief line removed (check
   `workflow.shell_debt_disclosed_in_the_brief` retired with it — the disclosure lives in the
   docs); the mode-note now hides in the default EOD mode. Header chrome shrank by a full row.
4. **Top 3 not actionable** → builder roster rule changed (owner call): among coiled
   candidates, order by distance-to-pivot ascending, then rs63_pctile descending; declared
   rule text updated in the payload. Tonight's roster: BAFNAPH (0.0% from pivot), GCSL (0.3%),
   SANSERA — the names the ladder counted at pivot now lead. **rts_data.js changed**:
   SHA256 `E867CCF1046D48868ADA6AC02BE5C15A9E1F4074E3C2D7D1EAC2B4138A1E7191` (was
   `B7346C41…` through the whole style wave) — the first data change of the V-wave.
   14.93% false precision → one decimal in verdict lines.
5. **Stop width in ADR** → the dossier statblock gains `stop width: N% · N ADR` (geometry over
   stored pivot/stop/px/ATR%20; labelled "a width number, not an approved stop"; target stays
   `—` with the no-policy reason).
6. **Stamps too long** → a recorded decision now stamps `WATCHED · T13` / `ACTED · T13` /
   `SKIPPED · T13`; the full revision sentence moved to hover text and the row's accessible
   name.

New checks: `v00e.developer_controls_out_of_the_product_ui`,
`v00e.audit_prose_at_t2_plan_leads_the_card`. Total: **checks: 142, failed: 0**; states 8/8,
page errors 0. Screenshots: `views/light_boot.png`, `views/light_decide.png`.

Limitations: the roster rule is a declared prototype ordering (uncalibrated, disclosed) —
whether trigger-distance ordering beats RS ordering is exactly the D3/H2 backtest question,
owned by V08–V11; the roster-cap stays 3 (PART H's 3-name rule). The stop-width ADR figure is
geometry from stored fields, not sizing (V91/V96 own sizing).

## Follow-up (same tick)

Attribution-ID: attr-satmaps-v00f-desk-cleanup-20260920-088
Dead-CSS removal: the `.bar-tag` rule (and no `.bar-proxy` rule existed in CSS) left orphaned
after the tags moved to the screen badge + T2 — deleted per one-implementation/no-dead-claims
discipline. Harness re-run: `checks: 142, failed: 0`; states 8/8 (fourth consecutive clean run
since the live_watch single flake).
