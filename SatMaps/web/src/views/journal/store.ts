/* Where the journal lives (spec 8, main session's choice of 23 Nov 2026): this browser's localStorage only, behind one store interface
   (tests use the in-memory copy). Export downloads a JSON copy; import checks the schema, merges by id (newer updated_at wins, conflicts
   listed) and keeps one pre-import snapshot for undo. Nothing here makes a network request. */
import { DEFAULTS, SCHEMA, emptyJournal, type Fill, type Journal, type Mapping, type Plan } from "./model";

export const KEY = "satmaps-journal-1", UNDO_KEY = "satmaps-journal-1:pre-import";
export interface Store { kind: "local" | "memory"; load(): Journal; save(j: Journal): void; saveUndo(j: Journal | null): void; loadUndo(): Journal | null }

/** a stored or imported object -> a journal, or the reason it is not one */
export function asJournal(o: unknown): { j?: Journal; problem?: string } {
  if (!o || typeof o !== "object") return { problem: "The file is not a journal copy." };
  const x = o as Partial<Journal> & { synthetic?: unknown };
  if (x.synthetic) return { problem: "That is the invented sample, not a journal copy." };
  if (x.schema !== SCHEMA) return { problem: `The file's schema is ${JSON.stringify(x.schema ?? null)}, not ${SCHEMA}.` };
  if (!Array.isArray(x.plans) || !Array.isArray(x.fills)) return { problem: "The file has no plans or fills list." };
  const e = emptyJournal();
  return { j: { ...e, ...x, schema: SCHEMA, plans: x.plans as Plan[], fills: x.fills as Fill[], mappings: Array.isArray(x.mappings) ? x.mappings : [], settings: { ...DEFAULTS, ...(x.settings ?? {}) },
    matches: x.matches && typeof x.matches === "object" ? x.matches : {}, ignored: Array.isArray(x.ignored) ? x.ignored : [], meta: { ...e.meta, ...(x.meta ?? {}) } } };
}

type Ls = Pick<Storage, "getItem" | "setItem" | "removeItem">;
const safe = <T,>(f: () => T, d: T): T => { try { return f(); } catch { return d; } };
export function localStore(ls: Ls | null = safe(() => globalThis.localStorage ?? null, null)): Store {
  const read = (k: string) => { const t = ls ? safe(() => ls.getItem(k), null) : null; if (!t) return null; const r = asJournal(safe(() => JSON.parse(t) as unknown, null)); return r.j ?? null; };
  return {
    kind: "local",
    load: () => read(KEY) ?? emptyJournal(),
    save: (j) => { if (ls) safe(() => ls.setItem(KEY, JSON.stringify(j)), undefined); },
    saveUndo: (j) => { if (!ls) return; safe(() => (j ? ls.setItem(UNDO_KEY, JSON.stringify(j)) : ls.removeItem(UNDO_KEY)), undefined); },
    loadUndo: () => read(UNDO_KEY),
  };
}
/** an in-memory store: tests, and the sample (#journal/sample), which is never written to the browser's storage */
export function memoryStore(init?: Journal): Store {
  let cur = init ? clone(init) : emptyJournal(), undo: Journal | null = null;
  return { kind: "memory", load: () => clone(cur), save: (j) => { cur = clone(j); }, saveUndo: (j) => { undo = j ? clone(j) : null; }, loadUndo: () => (undo ? clone(undo) : null) };
}
export const clone = <T,>(v: T): T => JSON.parse(JSON.stringify(v)) as T;

/** a change: stamps the store meta (the export reminder reads changed_since_export) */
export const touched = (j: Journal, now: string): Journal => ({ ...j, meta: { ...j.meta, updated_at: now, changed_since_export: true } });

/** the export file: satmaps-journal-YYYY-MM-DD.json, schema satmaps-journal-1 */
export function exportFile(j: Journal, now: string): { name: string; text: string; after: Journal } {
  const after: Journal = { ...j, meta: { ...j.meta, last_export: now, changed_since_export: false } };
  return { name: `satmaps-journal-${now.slice(0, 10)}.json`, text: JSON.stringify(after, null, 1), after };
}

export interface MergeResult { merged: Journal; added: number; updated: number; same: number; conflicts: string[] }
/** merge an imported copy into the store by id: new ids added, same id with different content -> the newer updated_at wins and the pair is listed */
export function mergeJournal(cur: Journal, inc: Journal, now: string): MergeResult {
  let added = 0, updated = 0, same = 0; const conflicts: string[] = [];
  const by = <T extends { updated_at: string }>(a: T[], b: T[], id: (x: T) => string, name: (x: T) => string): T[] => {
    const m = new Map(a.map((x) => [id(x), x]));
    for (const y of b) {
      const x = m.get(id(y)); if (!x) { m.set(id(y), y); added++; continue; }
      if (JSON.stringify(x) === JSON.stringify(y)) { same++; continue; }
      const win = (y.updated_at ?? "") > (x.updated_at ?? "") ? y : x; if (win === y) { m.set(id(y), y); updated++; }
      conflicts.push(`${name(y)}: kept the ${win === y ? "imported" : "stored"} copy (newer)`);
    }
    return [...m.values()];
  };
  const plans = by(cur.plans, inc.plans, (p) => p.plan_id, (p) => `plan ${p.symbol} ${p.plan_date}`);
  const fills = by(cur.fills, inc.fills, (f) => f.fill_id, (f) => `fill ${f.symbol} ${f.side} ${f.traded_at}`);
  const maps = new Map<string, Mapping>(cur.mappings.map((m) => [m.signature, m])); for (const m of inc.mappings) if (!maps.has(m.signature)) maps.set(m.signature, m);
  /* the imported settings win when that copy changed later, or when this store was never changed */
  const incNewer = cur.meta.updated_at == null || (inc.meta.updated_at ?? "") > cur.meta.updated_at;
  const merged: Journal = { ...cur, plans, fills, mappings: [...maps.values()], settings: incNewer ? { ...DEFAULTS, ...inc.settings } : cur.settings,
    matches: incNewer ? { ...cur.matches, ...inc.matches } : { ...inc.matches, ...cur.matches }, ignored: [...new Set([...cur.ignored, ...inc.ignored])],
    meta: { ...cur.meta, updated_at: now, changed_since_export: cur.meta.changed_since_export || added + updated > 0 } };
  return { merged, added, updated, same, conflicts };
}

/** local time with seconds, no zone (the owner's machine runs on IST) */
export function stamp(d = new Date()): string { const p = (n: number) => String(n).padStart(2, "0"); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`; }
export const newId = (prefix: string) => `${prefix}_${Date.now().toString(36)}${Math.floor(Math.random() * 1e9).toString(36)}`;
