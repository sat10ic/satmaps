/* The SYNTHETIC sample (spec 8): invented trades on symbols with bars/ files, loaded only at #journal/sample (and the -late / -onplan
   fixtures) under the "Sample: invented trades, not yours" banner, kept in memory, never written to the browser's storage. */
import raw from "./sample/journal_sample.json";
import { emptyJournal, type Fill, type Journal, type Plan } from "./model";

interface SampleFile { synthetic: true; schema: string; fixtures: Record<string, { plans: Plan[]; fills: Fill[] }> }
const S = raw as unknown as SampleFile;
export const SAMPLE_FIXTURES = Object.keys(S.fixtures);
export type Fixture = "leaking" | "late" | "onplan";
export function sampleJournal(f: Fixture = "leaking"): Journal {
  const fx = S.fixtures[f] ?? S.fixtures.leaking!, j = emptyJournal();
  return { ...j, plans: JSON.parse(JSON.stringify(fx.plans)) as Plan[], fills: JSON.parse(JSON.stringify(fx.fills)) as Fill[], meta: { ...j.meta, updated_at: "2026-11-23T20:00:00" } };
}
/** "#journal/sample", "#journal/sample-late", "#journal/sample-onplan" -> the fixture; anything else -> null (the owner's own store) */
export function fixtureOf(hash: string): Fixture | null {
  const m = /^#?\/?journal\/sample(?:-(late|onplan|leaking))?$/.exec(hash); return m ? ((m[1] as Fixture | undefined) ?? "leaking") : null;
}
