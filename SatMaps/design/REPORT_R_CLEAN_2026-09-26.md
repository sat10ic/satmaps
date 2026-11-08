# Corrected outcome column — R clean — completion report

Attribution-ID: attr-satmaps-r-clean-20260926-001

## The two defects, both measured
1. **`net_r` does not come from the trade's own prices.** Recomputing
   `(exit − fill) / (fill − stop)`: **`gross_r` matches on 97.4%** of 6,016,913 finite
   rows; **`net_r` matches on 0.014%** (818 rows). ADANIENT at fill 640.74 / stop 639.60 /
   exit 637.00 carries `gross_r` = −3.280 (correct — 3.28× the risk) and `net_r` = −5.47 on
   the SAME row. `net_r` is not `gross_r` minus a cost under `−c`, `(1−c)` or `−c/risk`.
2. **The risk unit can collapse.** Both columns reach ~23,000R. Measured in ATR20 units
   the median trade risks **2.162 ADR**, p1 = 0.472, p0.1 = 0.172 — a thin sub-0.2-ADR tail
   makes R explode.

## The fix, and its cost
An **ADR-based risk floor of k = 0.10**:

| | before | after |
|---|---:|---:|
| sd | 24.80 | **1.95** |
| max abs R | 23,382 | **798** |
| rows | 6,016,913 | 6,007,715 (**−0.03%**) |

Dropped: 2,786 below floor, 6,573 no ADR, 16,079,042 no long-side risk geometry.
A **percentage-of-entry** floor was tested first and does almost nothing (mean −0.196 →
−0.169 from 0.05% to 2.00%) — the ADR framing is the load-bearing one.

## The artifact
`history/trades_16y_r_clean.parquet` — 22,119,111 rows (exactly the source count), 152 MB,
carrying BOTH columns side by side plus `r_geo`, `r_geo_floored`, `risk_adr`, `row_status`
and `net_r_trusted`. **`net_r` is preserved verbatim and flagged untrusted**, so the
discrepancy stays auditable instead of being quietly corrected. Nothing is overwritten.

## One bug worth recording
The first two writes produced **44,238,222 rows for 22,119,111 input — exactly double.**
Cause: `pa.concat_tables` **appends rows**; it does not merge columns. The fix is
`Table.append_column`, and the writer now **asserts `tbl.num_rows == n`** per batch and
fails closed rather than writing an artifact whose row count does not match its source.

## Consequence
**G1's 64 admitted cells were computed on `net_r`.** They are re-opened until recomputed
on `gross_r` with the ADR floor. This is the single most consequential open item in the
engine lane (DEC-028, DEC-031).
