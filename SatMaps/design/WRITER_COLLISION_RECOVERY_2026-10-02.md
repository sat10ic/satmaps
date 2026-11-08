# Restore the owner-authorized single writer

Attribution-ID: attr-satmaps-root-writer-collision-recovery-20261002-001

## Evidence and correction

Same Luna reported unexpected S14f source writes, probes and builds it did not launch. Root did not implement these effects or launch those builders either. The append-only ledger contains a second DEC050, attribution `attr-satmaps-root-s14f-exec-20261002-001`, claiming execution by the separate graph loop after a twenty-minute idle heuristic. This conflicts with the earlier explicit root-to-Luna exclusive handoff, attribution `attr-satmaps-root-rrg-effects-handoff-20261002-001`. Both historical entries remain intact; DEC051 disambiguates and restores the writer rule. Unknown source changes are not attributed to root merely because a probe/build existed.

Read-only Hermes CLI discovery identified active job `488077587d2f`, name `satmaps-loop-continue`, workdir exactly SatMaps, every45m, script `satmaps_loop_context.py`. Last execution `6dbaeceb410548c3aea80ae1bc8a4acf` was completed. Root paused only this job using the official CLI `cron pause 488077587d2f`. Output confirmed `Paused job: satmaps-loop-continue (488077587d2f)`; independent `cron list --all` readback shows that exact job `[paused]`. No gateway, unrelated job, process or file was deleted/killed. The Codex `finish-satmaps-v1-build-graph` automation was not paused or deleted; it continues the authorized build loop.

The pause enforces the owner's explicit Luna-codes/root-orchestrates request and prevents another source writer, rather than halting the project. A time-idle heuristic is not ownership. Resume this external source-writing job only after an explicit coordinated transfer, never alongside Luna.

## Current recovery packet

Luna preserved external failures and avoided launching a duplicate builder when one was detected. It then made a bounded ticker-width CSS fix and diagnostic-harness fixes, without claiming ownership of external app.js changes. Its uniquely named completed artifact is `market_map_preview_visual_v1_s14f_pc_fix1_20261002.html`, SHA256 `A12D8867B5E04D1AAC315DD2EF30E5203DAA4236C078397F00ADFC63A36008BB`. Luna's cold effects probe reports20/20; root has not independently accepted this effects artifact yet. Browser lease remains Luna for lifecycle checks, then root independently reviews source, immutable artifact and screenshots. No S14f DONE or graph mutation in this recovery.

The external DEC050 says its original `market_map_preview_visual_v1_s14f_pc_20261002.html` was rebuilt in place. Therefore old evidence hashes must not be assumed to identify the current contents of that reused path. Preserve existing red reports and surviving snapshots; do not invent recovery of overwritten bytes. New Luna/root evidence uses unique paths and immutable hashes.

Risks: external effects source provenance must be reconciled; actual lifecycle/performance/integration evidence remains pending. No analytics or trading-math edits by root. Same Luna continues the build loop; root logging is append-only.

Attribution: exact-model-unavailable; identity_basis unknown; Codex desktop. Exact model ID remains unexposed after host inspection; none guessed.
