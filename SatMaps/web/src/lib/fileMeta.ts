/* Small shared loader for the daily data files plus the two facts every honesty line needs from them: the session the file is about, and how many rows it holds.
   One fetch per file per page load (cached). A missing or unparsable file resolves to null, which the screen shows as calm state E1, never as "no opportunities". */
import { freshKey, loadData } from "./freshData";
const cache = new Map<string, Promise<unknown | null>>();
export function loadJson<T = unknown>(file: string): Promise<T | null> {
  /* the seven payloads with a fresh cloud copy go through the one fresh-aware loader (lib/freshData; clean look only) */
  if (freshKey(file)) return loadData<T>(file);
  let p = cache.get(file);
  if (!p) { p = fetch(`/data/${file}`).then((r) => (r.ok ? r.json() : null)).catch(() => null); cache.set(file, p); }
  return p as Promise<T | null>;
}
export function resetFileCache() { cache.clear(); }
/** the file if this page already started loading it through loadJson, else null (no new fetch); one of the seven fresh-copy payloads goes through lib/freshData (cached per page) */
export function peekJson<T = unknown>(file: string): Promise<T | null> { return (freshKey(file) ? loadData<T>(file) : (cache.get(file) as Promise<T | null> | undefined)) ?? Promise.resolve(null); }

type J = Record<string, unknown>;
const str = (v: unknown): string | null => (typeof v === "string" && /^\d{4}-\d{2}-\d{2}/.test(v) ? v.slice(0, 10) : null);
/* The session a file reports about itself. Field names differ per writer (presence: session, setups: asof, alerts: latestSession, cluster_radar: meta.session). */
export function asOfOf(j: unknown): string | null {
  if (!j || typeof j !== "object") return null; const o = j as J; const m = (o._meta ?? o.meta) as J | undefined;
  return str(o.session) ?? str(o.asof) ?? str(o.as_of) ?? str(o.latestSession) ?? str(m?.as_of) ?? str(m?.session) ?? null;
}
const len = (v: unknown) => (Array.isArray(v) ? v.length : null);
const COUNT: Record<string, (j: J) => [number | null, string]> = {
  "presence.json": (j) => [len(j.rows), "names"],
  "setups.json": (j) => [len((j.snipes as J | undefined)?.candidates), "setups"],
  "today_slice.json": (j) => [len(j.rows), "names"],
  "positions_copilot.json": (j) => [len(j.positions), "positions"],
  "snipe_ledger_summary.json": (j) => [typeof j.counted === "number" ? j.counted : null, "trades"],
  "decisions.json": (j) => [len(j.rows), "decisions"],
  "cluster_radar.json": (j) => [len((((j.lenses as J | undefined)?.sub) as J | undefined)?.groups), "groups"],
  "archetypes.json": (j) => [len(j.candidates), "setups"],
  "alerts.json": (j) => [len(j.events), "alerts"],
};
export function countOf(file: string, j: unknown): { n: number; unit: string; file: string } | null {
  if (!j || typeof j !== "object" || !COUNT[file]) return null; const [n, unit] = COUNT[file]!(j as J);
  return n == null ? null : { n, unit, file };
}
export function builtOf(j: unknown): string | null {
  if (!j || typeof j !== "object") return null; const o = j as J; const m = (o._meta ?? o.meta) as J | undefined;
  const v = m?.built_at ?? o.generated ?? o.generatedAt ?? o.generated_at; return typeof v === "string" ? v : null;
}
