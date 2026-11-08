# S-48 — IPO manual source register & coverage table (2026-10-04)

Source frozen: `C:/Users/satta/Downloads/indian_ipo_base_operating_manual_llm_v2_source_faithful.json`
SHA256 `39DAF4E3DBAA7902E43441BBE17A5184AC2B151474CEF717924469E9454F9862` (re-verified at enumeration; 671,724 B).

Five source files retained with page/line provenance; no duplicate extraction corpus (enumeration + mapping only):

| Layer | File | Units |
|---|---|---|
| S1 | IPO Bases – A Comprehensive Study _ TraderLion.pdf | 46 |
| S2 | IPO studies 270b09aec0eb466ab333c02bb46aeda6.pdf | 23 |
| S3 | IPO_trading_transcript.md | 44 |
| S4 | ipo bases.txt | 15 |
| S5 | level 1 07 IPO_Stocks.pdf | 11 |
| NOL | normalized operating layer | 114 |
| **Total** | | **253** |

## Units by kind

case 33 · concept 34 · decision 27 · example 25 · instruction 22 · section 21 · term 21 · rule 18 · structure 17 · template 14 · conflict 10 · class 7 · visual 4

## Coverage status

| Status | Count | Meaning |
|---|---|---|
| covered_by_new_node | 188 | content lands in S-49…S-53 slices (pending) |
| covered_by_existing | 40 | already anchored in S-36/S-42 + existing helpers |
| register_only | 24 | register/structure/class metadata (no UI home needed) |
| definition_needed | 1 | ADVANCED_DISCRETION_REQUIRED status value flagged per source |

## Owning nodes

S-53 casebook/atlas/review 103 · S-49 context/sufficiency 29 · S-51 entry/multi-TF 29 · S-48 register 25 · S-36 descriptive map 21 · S-42 explanations 19 · S-50 supply/age 15 · S-52 management/exits 12

## Helper anchoring

`tools/ir_case_replay.py` 62 (case/example/visual units) · `fz_ipo_classify` 21 (canonical terms) · `ipo_radar_pattern` 19 (visual concepts) · `ipo_radar_supply` 8 (supply rules) · none-yet/register-only 143 (teaching/context units awaiting their slices — the honest gap picture).

## Conflicts & evolution (6 topics, resolutions preserved verbatim in the manifest)

Premium listing requirement · Breakout volume · Base duration · Stop distance · Earnings risk · Market condition — all `EDITORIAL_SYNTHESIS` resolutions; source positions retained per topic.

## Flags (15 units)

- eight-week hold (source) kept distinct from the undefined eight-week pivot (S-43; DEC-072/073 preserved — no silent change);
- advanced-technique indications retained;
- phonetic/uncertain names retained as transcribed (extraction limit);
- definition-gap text flagged, never auto-resolved.

## Known extraction limits (from the source's own validation block)

- TraderLion PDF charts are web-embed placeholders (blank in rendering) — visual limits recorded, not reconstructed;
- S4 transcript stock names are phonetic (`name_as_transcribed`);
- semantic layers intentionally compress dialogue; raw transcript text retained in the source file.

## Artifacts

- `design/data/ipo_manual_units.json` (sha256 `AA7ECA92B72C3F69298B42288159D7935129A4E29B541170F9A8254A1B54CE17`)
- `design/data/ipo_manual_coverage_manifest.json` (sha256 `D5B7B54EBAE2A94B334456548497B10DD8C0F558E7235F3EB777DA31056FB5F3`)
- Generators: `tools/ipo_manual_enum.py`, `tools/ipo_manual_coverage.py`; verification: `tools/test_ipo_manual_coverage.py` (11/11 PASS).
