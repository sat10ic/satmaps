/* React door to the decision record (decisions.ts owns the types and the loader). null = still loading. */
import { useEffect, useState } from "react";
import { loadDecisions, type DecisionRow, type DecisionsLoad } from "./decisions";

export function useDecisions(): DecisionsLoad | null {
  const [d, setD] = useState<DecisionsLoad | null>(null);
  useEffect(() => { let live = true; void loadDecisions().then((x) => live && setD(x)); return () => { live = false; }; }, []);
  return d;
}

/* rows keyed "lane:subject" (UX v2 section 2.8). An unavailable record yields an empty map: every field then falls back to its interim source. */
export function drMap(l: DecisionsLoad | null): Map<string, DecisionRow> {
  const m = new Map<string, DecisionRow>();
  if (l && l.kind !== "unavailable") for (const r of l.doc.rows) m.set(`${r.lane}:${r.subject}`, r);
  return m;
}
