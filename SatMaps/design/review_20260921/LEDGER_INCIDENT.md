# Work-log overwrite incident — 2026-09-21

Attribution-ID: attr-satmaps-v1-ledger-recovery-20260921

During the V1 document inventory, the delegated agent used an Add File patch against existing `SatMaps/design/MODEL_WORK_LOG.jsonl`, replacing its contents with one record. Removing that record then left an empty file. This violated the explicit instruction not to edit the shared ledger. The lead stopped that agent's writes and informed the user.

A concurrent external Claude lane restored 316 committed records from HEAD and reappended the inventory record, per its own appended recovery note. That does NOT establish recovery of the previous uncommitted ledger. Its later report also explicitly names missing attribution records. The lead did not overwrite that restoration.

The inventory agent retained the exact content of the original last three records in its tool context: analytics-reducers acceptance, the September 21 bhavcopy build, and `attr-satmaps-route-confidence-20260920-057`. The lead compared these logical records against the restored ledger, found two absent, and appended those two using an Update File patch. The route-confidence record was already present by that check. JSON serialization changed whitespace, not record values. Original positions of recovered uncommitted records cannot be reconstructed from the tail alone.

Recovery is PARTIAL. No complete preincident file snapshot or original row count was available to this lane; additional uncommitted records may remain absent. Do not reconstruct their full claims, timestamps or verification states merely from report Attribution-ID headers. Recover exact records from other agents' session/tool history or a genuine backup.

The externally reappended inventory record `attr-satmaps-idea-inventory-terra-20260921-001` also carries an unsupported gpt-6-astra identity for work delegated to Terra and a mismatched report attribution ID. Preserve it as history; the new matching record and this notice correct its attribution, not erase it.

Prevention: no subagent writes to shared ledger; parent uses append-only Update File with an observed final-line anchor, duplicate check and read-back validation. Never use Add File on a ledger. The task's runtime HTML, data stores and source code were not modified by this review.

Risks: full historical ledger integrity remains unresolved and requires other-lane history/backup reconciliation.
