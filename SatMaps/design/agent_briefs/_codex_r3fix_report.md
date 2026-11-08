Partial: research fixes and regression tests written; tests and reruns blocked by `python.exe: Access is denied`.

The dump confirms LIQUIDETF’s tiny-risk fingerprint and locked entries in KEEPLEARN/4THDIM/RAJRILTD. Corporate-action names remain unverified. Existing code already holds the entry-day price scale; the patch adds tradeability checks and whole-window action exclusions in [studies_chop.py](/C:/Users/satta/Downloads/koreanguy/SatMaps/tools/research/alpha/studies_chop.py:1389), plus locked-entry checks in [sim.py](/C:/Users/satta/Downloads/koreanguy/SatMaps/tools/research/alpha/sim.py:36).

2022 reproduction values:

| Variant | Before mean / min / max R | n | CA excluded | Extreme rows | After |
|---|---|---:|---:|---:|---|
| A1d | −0.936 / −698.602 / 9.194 | 11,309 | 479 | 16 | Not run |
| A5a | 11.300 / −13.178 / 417.635 | 487 | 28 | 29 | Not run |
| A5c | 9.948 / −5.681 / 473.360 | 488 | 27 | 15 | Not run |

Full study never started: available RAM was **4,437 MB**, below **6,000 MB**. RAM wait: **0 minutes**, because Python execution independently blocked progress. Runtime and peak RAM are unmeasured. No corrected top five, out-of-episode headline, or ablation headline is available.

[Report and limitations](/C:/Users/satta/Downloads/koreanguy/SatMaps/design/research/CHOP_EDGE_STUDIES_2026-11-04.md). Appended exactly one requested attribution record, marked `partial` and `unverified`.

Risks: patches remain untested; legacy study results remain unverified and are explicitly marked.