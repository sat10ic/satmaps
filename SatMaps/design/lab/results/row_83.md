# Lab Row 83 - Sector / sub-industry seasonality (PIT sector-month panels)

**PROVISIONAL - descriptive seasonality panel study (PIT membership NOT derivable; current mapping applied with caveat); research only, no gate, no promotion**

- Config: `design\lab\rows\83.json` (hash `08df1cf43a7b6b7d`)
- Study type: `panel` (descriptive; no gate) - see tools/lab_s24_seasonality_pit.py
- Split (era boundary only, S-21): discovery <= 2019-12 vs validation >= 2020-01
- Multiplicity: BH q=0.1 NOTE ONLY across 1444 testable cells (not a gate)
- Data: history\panel_16y.parquet + current workbook mapping (not PIT)

---

Groups: sub-industry 165, sector 12. Cells: 2124 total (1444 ok, 680 unknown - short history).

Two-era stability (ok cells): agree 718, disagree 504, era-insufficient 222 (agree share 0.4972).

Multiplicity note: m=1444 testable; survivors zero-route 204, centered-route 159; expected false 144.4. Note only - no gate, no decision use.

Headline cell: Consumer Electronics SEP (n_years 17, mean 7.0778, ci42 [2.1519, 12.24]; seed scan {'7': 2.1884, '42': 2.1519, '20260926': 2.053}).

Pooled sub-industry scored months 195: mean 1.493, ci42 [0.5537, 2.3674] (cross-correlation caveat).

## Caveats
- Membership is the CURRENT workbook mapping, not point-in-time (industry history is not derivable in this checkout); listing/delisting bounds ARE as-of.
- Unadjusted prices (F7); 2026 partial; equal-weight group means; thin year cells.
- Descriptive only: no gate, no signal, no threshold, no ranking weight, no promotion.
- `PROVISIONAL - descriptive seasonality panel study (PIT membership NOT derivable; current mapping applied with caveat); research only, no gate, no promotion`
