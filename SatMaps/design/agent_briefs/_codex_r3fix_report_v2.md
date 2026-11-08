**2022 verification passed. The full rerun could not start after the complete three-hour RAM wait.**

The faults were:

- **LIQUIDETF:** near-zero ADR and risk denominator inflated R. ETF/ADR/risk exclusions are in [studies_chop.py:1393](C:/Users/satta/Downloads/koreanguy/SatMaps/tools/research/alpha/studies_chop.py:1393).
- **UNITEDPOLY, 4THDIM, RAJRILTD, KEEPLEARN:** locked entry bars must not fill; guarded in [sim.py:36](C:/Users/satta/Downloads/koreanguy/SatMaps/tools/research/alpha/sim.py:36).
- **Price-scale mixing:** path bars now use one entry basis in [sim.py:325](C:/Users/satta/Downloads/koreanguy/SatMaps/tools/research/alpha/sim.py:325) and [studies_chop.py:1438](C:/Users/satta/Downloads/koreanguy/SatMaps/tools/research/alpha/studies_chop.py:1438). **4THDIM’s five-for-one split, effective 23 January 2023**, is confirmed by its [NSE-hosted filing](https://nsearchives.nseindia.com/corporate/4THDIM_14062023162727_Disclosure_MPS.pdf).

**Tests: 24 passed**, including all 13 R3-fix cases.

| Variant | Run | n | Mean R | Min R | Max R | CA excluded | Anomalies* |
|---|---|---:|---:|---:|---:|---:|---:|
| A1d | Before | 11,309 | −0.935803 | −698.6018 | 9.1939 | 479 | 16 |
| A1d | After | 10,508 | −0.351276 | −4.3322 | 9.1939 | 558 | 0 |
| A5a | Before | 487 | 11.300343 | −13.1780 | 417.6346 | 28 | 29 |
| A5a | After | 98 | −0.192158 | −1.4730 | 4.2115 | 22 | 0 |
| A5c | Before | 488 | 9.947560 | −5.6814 | 473.3602 | 27 | 15 |
| A5c | After | 115 | −0.250625 | −1.4411 | 4.0438 | 5 | 0 |

*Before counts extreme-R rows; after counts routed anomalies.*

All three after variants have **absRgt60 = 0, riskPctLt01 = 0, lockedEntries = 0**. A1d excluded 627 ETF and 65 low-ADR candidates.

The RAM gate performed **37 checks over 180.02 minutes**. Availability ranged **3,134–5,446 MB**, always below 6,000 MB. Consequently, full-study top five, out-of-episode results, ablation, portfolios and residual alpha were **not recomputed**. Full runtime and peak RAM are unmeasured.

[Execution report](C:/Users/satta/Downloads/koreanguy/SatMaps/design/research/R3_FIX_RERUN_2026-11-07.md). Appended exactly one **partial** work-log record with the requested model and host.

Risks: A5 cohort corrections also changed its sample. RAJRILTD’s action identities and historical band coverage remain unverified; macro conditioning remains incomplete.