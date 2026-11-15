# Forward paper: a second, seasoned-cohort read beside each lane's registered read (pre-registration, 16 Nov 2026)

Attribution-ID: attr-satmaps-cloud-newly-liquid-corrections-20261116-097

Written 2026-11-15T14:15Z (UTC; filed under the 16 Nov 2026 study date of the audit it answers), before any lane of any forward ledger has a closed trade. Code: `web/tools/paper_read_cohorts.py` (rule repeated in its header), test `web/tools/test_paper_read_cohorts.py`, output `web/public/data/paper_read_cohorts.json` (identical copy in `design/data/`).

## Why

The group-strength audit (`design/data/rs_group_audit_extra.json`, `design/RS_GROUP_STRENGTH_2026-11-16.md`, section "Stocks newly crossing the liquidity line") found that first-entry rules over-sample stocks that have just joined the liquid list, that those stocks have usually already run, and that they lose when traded. Part of the insider lead rested on them. The forward ledgers are frozen and are not changed; this is a second read of the same rows.

## Closed trades in each lane when this was written (ledger session 2026-11-13)

| Ledger | Lanes | Rows | Closed trades |
|---|---|---|---|
| `paper_ledger.json` (three rules) | A_CORE, ENGINE_B, AVWAP (forward window counted; gap window shown, never counted) | 52 | 0 in every lane |
| `paper_ledger_asym.json` | LEADER_95, MOTION_20, NEARHIGH_95 | 84 | 0 in every lane |
| `paper_ledger_who.json` | PI, PS_FII, PI_under5 | 0 | 0 in every lane |
| `paper_ledger_wave.json` | C3R_REF, C3R_TRAIL, C3R_TRAIL_NOTIME, COMBO_REF, COMBO_CONFIRM_TRAIL, VOL_TRAIL | 0 | 0 in every lane |

## The rule

1. **Liquid age.** A row's liquid age is the number of evenings before its signal evening on which the stock was in the liquid list (`web/tools/liquid_age.py`: `explosion_core.universe_mask` on `stalk_core.score_day`, prices from `web/tools/panel_fixed.load_panel`). The signal evening itself does not count. **Seasoned** = liquid age 20 or more; under 20 = newly liquid. This is the audit's contamination definition ("fewer than 20 evenings in the liquid list before evening t"). A row whose symbol or signal evening is not in the panel has no age and is not seasoned; such rows are counted and listed.
2. **The registered read, unchanged.** Each lane's read is computed exactly as its ledger registers it: `paper_ledger_who.read` and `paper_ledger_wave.read_lane` are imported and called unchanged; the three-rule and asym ledgers have no read function, so their read-rule text is implemented here (below), and the reader must reproduce every read figure the ledger's own summary prints, or it stops.
   - Three-rule ledger: the first 30 forward trades to close (order: exit session, then signal date, then symbol); passes if the mean gain over the average stock after cost (`vs_avg_net_pct`) is above zero and its 90% range (`asym_core.boot` over the per-signal-day means) is above zero.
   - Asym ledger: whichever comes first in exit order, the 60th closed picked trade or the 200th closed trade; that cohort (the first 60 closed picked, or the first 200 closed) passes if the 90% range of mean net R (`r_final_net`) and of mean net R over the same-day BASE (`r_net_vs_base`, rows that carry it) are both above zero (`asym_core.boot` over per-signal-day means).
3. **The seasoned read.** Taken at the same moment and on the same cohort of trades as the registered read, keeping only seasoned rows, with the same statistics and the same pass conditions. For wave candidate lanes the reference lane's cohort is restricted to seasoned rows too. A condition whose 90% range cannot be formed (fewer than 20 signal evenings) is not passed. The seasoned read does not wait for a count of its own.
4. **Verdict per lane.** "not read yet" while the registered read is not ready; **"supported"** only if BOTH the registered read and the seasoned read pass; **"passes on newly-liquid entries only"** if the registered read passes and the seasoned read does not; "not supported" if the registered read fails. Wave reference lanes and VOL_TRAIL are reported, not judged, as their ledger says. The ledgers' own KEPT / DROPPED words are not changed; this verdict sits beside them.
5. **Read only.** The reader never writes to a ledger file; the test checks the md5 of all eight ledger files (public and design copies) before and after a run. Output is byte-stable: the same ledgers and store give the same bytes.

## What it cannot do

It cannot change a lane's registered verdict, and it adds a condition, so it can only make "supported" harder to reach. Liquid age counts only the evenings the store can score (on the cloud store, from its 63rd session, March 2025). On the store from 2010 a row can be seasoned where the cloud store calls it newly liquid only if the stock had fewer than 20 liquid evenings since March 2025 but was liquid before; the output records the store it was computed on.
