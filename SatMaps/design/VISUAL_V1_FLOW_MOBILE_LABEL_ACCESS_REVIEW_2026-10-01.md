# Flow mobile sector-label accessibility follow-up

Attribution-ID: attr-satmaps-flow-mobile-label-access-20261001-001

The cold 390px Flow screenshots in `views/audit/visual_v1_flow_flags_final_20261001/flow-flags/` showed the 12 sector flags fitting in the viewport but their visible labels shortening to very brief prefixes. The renderer now updates the Flow canvas accessible name with the ordered full sector names, selected window, and an explicit note that visible header text is fitted on narrow columns. No visible paint, order, values, or interactions changed.

`node tools/breadth_flow_test.cjs` passes 180/180 and checks the accessible name against fixture names/window. This change is source-only after artifact `DC20AC31995D464B71A06B690F3887E10235BFD4453541E336416C2184E5542A`; it is not present in that immutable HTML and has not had a cold browser/screen-reader check. A future uniquely named build is required before product acceptance. Desktop/mobile full-name visual density remains open.
