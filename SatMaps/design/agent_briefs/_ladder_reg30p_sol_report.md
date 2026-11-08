Certain: Implementation and logging are complete; source coverage remains partial. **Unverified:** historical PIT membership and band-qualified fills.

[Completion report, files and monthly counts](C:/Users/satta/Downloads/koreanguy/SatMaps/design/research/REG30_PREREQS_2026-11-08.md) · [Dry-run JSON](C:/Users/satta/Downloads/koreanguy/SatMaps/design/data/diagnostics/reg30_dryrun_regex_2026-11-08.json)

| Spot date | Unverified membership candidates |
|---|---:|
| 2019-09-30 | 513 |
| 2022-03-31 | 506 |
| 2026-09-30 | 501 |

- **Archive:** all 80 months, April 2019–November 2025; 943,236 distinct rows.
- **Dry run:** 31,052 filings; 1,031 order-like; 188 values parsed; 725 proxy exclusions, 90 proxy-unknown; confirmed PIT exclusions unknown; 935 EQ events; 932 provisional first fills.
- **PDFs:** 795 texts cached.
- **Tests:** 172 passed. One existing `stamps.py` test fails under the memory cap and was excluded.
- **Log:** exactly one requested record appended, attributed to `gpt-6.1-sol`. No live LLM calls.

Owner item for future extraction: install Ollama/LM Studio to unpark `PE_LOCAL_HARNESS`, or approve orchestrator-run Haiku batches. Neither was needed here.

Risks: 71 membership-chain contradictions and three unusable release links remain; historical bands are absent. PDF text remains unavailable for 148 invalid-URL filings, 84 oversized files, three OCR-dependent PDFs and one HTTP 404.