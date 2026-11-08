/* Honesty line model (UX v2 section 2.10, element G-HON). Pure: the component feeds it freshness.json and the screen's own files, tests feed it fixtures.
   Format: What: ... · Do: ... · Producing: yes | not yet proven | stale since <d> | failed · <n> <unit> (<file>) · built <time>
   Source order: freshness.json screens.<screen> when present; otherwise computed here from each file's own session against freshness.expected.
   fable: freshness.json has no screens.tonight / command / radar / lab yet (the builder adds them: section 2.10 Assumption). Until it does, the computed route below is the source of truth, and the line says "decision record: ..." when decisions.json is not clean. */
import type { Freshness } from "@/components/freshness/Freshness";
import { asOfOf, builtOf, countOf } from "./fileMeta";
import type { DecisionsLoad } from "./decisions";

export type ProducingKind = "yes" | "not yet proven" | "stale" | "failed" | "loading";
export interface FileState { file: string; json: unknown | null | undefined } /* undefined = still loading, null = missing or unparsable */
export interface HonestyIn { screen: string; F: Freshness | null; files: FileState[]; primary?: string; unproven?: boolean; dr?: DecisionsLoad | null }
export interface HonestyOut {
  kind: ProducingKind; text: string; asOf: string | null; expected: string | null; stale: boolean; failed: boolean; loading: boolean;
  missing: string[]; older: string[]; count: { n: number; unit: string; file: string } | null; built: string | null; drNote: string | null; computed: boolean;
}

const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export const dayLabel = (d: string | null | undefined): string => (d ? `${Number(d.slice(8, 10))} ${MON[Number(d.slice(5, 7)) - 1]}` : "unknown");
/* "2026-10-29T04:59:31+05:30" -> "04:59 29 Oct" (the stamp's own clock, no timezone conversion) */
export function builtLabel(iso: string | null | undefined): string | null {
  if (!iso || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(iso)) return null;
  return `${iso.slice(11, 16)} ${dayLabel(iso.slice(0, 10))}`;
}

/* The decision record's own dates: session = the day it was built for, observed = the data day its rows read (DR rows carry observed_session). */
export function drDates(dr: DecisionsLoad | null | undefined): { session: string; observed: string | null } | null {
  if (!dr || dr.kind === "unavailable") return null;
  const obs = dr.doc.rows.find((r) => r.observed_session)?.observed_session ?? null;
  return { session: dr.doc.session, observed: obs };
}
/* G-DATE (UX v2 section 3): the session of the newest consistent run. The decision record is stamped with the day it was built FOR (30 Oct), but it read 28 Oct data;
   the mast shows the data day both agree on, never the build stamp, and the honesty line says what the lag is. */
export function mastDate(F: Freshness | null, dr: DecisionsLoad | null | undefined): { date: string | null; note: string } {
  const exp = F?.expected ?? null, d = drDates(dr);
  const date = exp && d?.observed ? (d.observed < exp ? d.observed : exp) : exp;
  const note = d && date && d.session !== date ? `Decision record built for ${dayLabel(d.session)} from ${dayLabel(d.observed ?? date)} data; the data day shown is ${dayLabel(date)}.` : "";
  return { date, note };
}

/* ONE freshness function for every screen. Producing is the state of the screen's PRIMARY file against freshness.expected; "stale since" is the date of that file's last good session.
   Other inputs that lag are listed under `older` (their own amber note), they do not flip the headline, so two screens that read the same presence.json can never disagree about it. */
export function honestyModel(i: HonestyIn): HonestyOut {
  const primary = i.files.find((f) => f.file === i.primary) ?? i.files[0];
  const loading = i.files.some((f) => f.json === undefined);
  const missing = i.files.filter((f) => f.json === null).map((f) => f.file);
  const info = i.F?.screens?.[i.screen];
  const computed = !info;
  const expected = i.F?.expected ?? null;
  const asOf = info ? info.as_of : asOfOf(primary?.json) ?? null;
  const stale = !!info?.frozen || (info?.lag != null && info.lag > 0) || (!!asOf && !!expected && asOf < expected);
  const failed = !loading && (primary ? primary.json === null : false);
  const kind: ProducingKind = loading ? "loading" : failed ? "failed" : stale ? "stale" : i.unproven ? "not yet proven" : "yes";
  const text = kind === "stale" ? `stale since ${dayLabel(asOf)}` : kind === "not yet proven" ? "watch-only (not yet proven)" : kind;
  const older = expected ? i.files.filter((f) => f !== primary && f.json).flatMap((f) => { const d = asOfOf(f.json); return d && d < expected ? [`${f.file} ${dayLabel(d)}`] : []; }) : [];
  const primaryJson = primary?.json;
  const count = i.primary ? countOf(i.primary, primaryJson) : null;
  const built = builtLabel(i.F?.files?.[i.primary ?? ""]?.built_at ?? builtOf(primaryJson) ?? i.F?.generated_at);
  const dd = drDates(i.dr);
  const lag = dd ? ` (for ${dayLabel(dd.session)}, from ${dayLabel(dd.observed ?? undefined)} data)` : "";
  // A file that exists is never "not built": degraded reads the build status and the session it was built for.
  const drNote = !i.dr ? null : i.dr.kind === "unavailable" ? "decision record: not built" : i.dr.kind === "degraded" ? (i.dr.doc.run_status === "BUILD_DEGRADED" ? `decision record: degraded (for ${dayLabel(dd?.session)}${dd?.observed ? `, from ${dayLabel(dd.observed)} data` : ""})` : `decision record: stale${lag}`) : i.dr.kind === "failed" ? "decision record: failed" : null;
  return { kind, text, asOf, expected, stale, failed, loading, missing, older, count, built, drNote, computed };
}

/* The files each screen reads, and the one whose row count is printed (section 2.10: "row counts come from the screen's own file"). */
export const SCREEN_FILES: Record<string, { files: string[]; primary: string }> = {
  tonight: { files: ["presence.json", "setups.json", "positions_copilot.json", "snipe_ledger_summary.json"], primary: "presence.json" },
  holdings: { files: ["positions_copilot.json"], primary: "positions_copilot.json" },
  command: { files: ["presence.json", "setups.json", "today_slice.json", "cluster_radar.json"], primary: "presence.json" },
  radar: { files: ["cluster_radar.json"], primary: "cluster_radar.json" },
  lab: { files: ["snipe_ledger_summary.json"], primary: "snipe_ledger_summary.json" },
  today: { files: ["today_slice.json"], primary: "today_slice.json" },
  market: { files: ["today_slice.json", "monitor.json"], primary: "today_slice.json" },
  map: { files: ["today_slice.json"], primary: "today_slice.json" },
  ep: { files: ["ep.json"], primary: "ep.json" },
  ipo: { files: ["ipo.json"], primary: "ipo.json" },
  flow: { files: ["setups.json", "today_slice.json"], primary: "setups.json" },
  setups: { files: ["setups.json", "today_slice.json"], primary: "setups.json" },
};
