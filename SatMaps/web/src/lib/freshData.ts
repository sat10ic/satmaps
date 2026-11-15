/* Fresh cloud-built copies of seven nightly payloads (16 Nov 2026, PAYLOAD_FRESHNESS_CLOUD).
   web/tools/cloud_build_fresh.py writes member_history, rs_quality, features, kalman, footprint/, cluster_radar and alerts into the
   git-ignored folder web/public/data_fresh/ each evening, rebuilt from the NSE daily files by the unedited nightly builders.
   Decision taken on the owner's behalf: the CLEAN look reads the fresh copy when it exists and its own date is newer than the nightly
   file's (data_dates.json files[...], else the nightly file's own date); otherwise it reads the nightly file. The classic look always
   reads the nightly file. This is the one loader for those seven: lib/fileMeta loadJson, components/viz/dataOnce, lib/radar,
   lib/edges, StockCharacter and the stock-card footprint go through it. A missing folder (it is not in git) is simply "no fresh copy"; so is a fresh file that does not parse, carries no date, or lacks
   the keys its readers use (SHAPE).
   The dev server answers a missing file with index.html and status 200, so a response is believed only when it parses as JSON. */

import { useEffect, useState } from "react";

export const FRESH_FILES = ["member_history.json", "rs_quality.json", "features.json", "kalman.json", "cluster_radar.json", "alerts.json"] as const;
const FRESH_SET = new Set<string>(FRESH_FILES);
export const FRESH_DIR = "footprint/";

export interface StaleInput { id: string; as_of: string | null; part: string }
export interface Pick { src: "fresh" | "nightly"; date: string | null; stale: StaleInput[]; doc: unknown | null; path: string }

type J = Record<string, unknown>;
const isClean = () => typeof document !== "undefined" && document.documentElement?.dataset?.look === "clean";
const str = (v: unknown): string | null => (typeof v === "string" && /^\d{4}-\d{2}-\d{2}/.test(v) ? v.slice(0, 10) : null);
/** a payload's own data date (same fields as lib/fileMeta asOfOf: session, asof, as_of, latestSession, _meta / meta) */
export function dateIn(j: unknown): string | null {
  if (!j || typeof j !== "object") return null; const o = j as J; const m = (o._meta ?? o.meta) as J | undefined;
  return str(m?.as_of) ?? str(o.session) ?? str(o.asof) ?? str(o.as_of) ?? str(o.latestSession) ?? str(m?.session) ?? null;
}
/** the stale inputs a payload names (_meta.inputs_stale, _cloud.inputs_stale); tolerant of any shape */
export function staleIn(j: unknown): StaleInput[] {
  if (!j || typeof j !== "object") return [];
  const o = j as J, out: StaleInput[] = [];
  for (const k of ["_meta", "_cloud", "meta"]) {
    const v = (o[k] as J | undefined)?.inputs_stale;
    if (!Array.isArray(v)) continue;
    for (const x of v) if (x && typeof x === "object") { const y = x as J; const id = typeof y.id === "string" ? y.id : "input"; if (!out.some((s) => s.id === id)) out.push({ id, as_of: str(y.as_of), part: typeof y.part === "string" ? y.part : "" }); }
  }
  return out;
}

async function getJ(url: string): Promise<unknown | null> {
  if (typeof fetch !== "function") return null;
  try { const r = await fetch(url); if (!r.ok) return null; const t = await r.text(); try { return JSON.parse(t) as unknown; } catch { return null; } } catch { return null; }
}
let ddP: Promise<J | null> | null = null;
const nightlyDates = () => (ddP ??= getJ("/data/data_dates.json").then((j) => (j && typeof j === "object" ? ((j as J).files as J | undefined) ?? null : null)));

/* the shape each reader relies on (top-level keys and their kind). A fresh copy without it (schema changed, truncated, wrong file) is
   treated as absent, so the nightly file is read instead of drawing a blank card. */
const SHAPE: Record<string, [string, "a" | "o"][]> = {
  "member_history.json": [["dates", "a"], ["members", "o"]], "rs_quality.json": [["stocks", "o"]], "features.json": [["stocks", "o"]],
  "kalman.json": [["symbols", "a"], ["cols", "o"]], "cluster_radar.json": [["lenses", "o"], ["history", "o"]], "alerts.json": [["events", "a"]],
  "footprint/_index.json": [["stocks", "o"]], "footprint/": [["strip", "a"]],
};
/** true when doc has the keys its readers use (a per-stock footprint file is checked against "footprint/") */
export function shapeOk(path: string, doc: unknown): boolean {
  if (!doc || typeof doc !== "object" || Array.isArray(doc)) return false;
  const req = SHAPE[path] ?? (path.startsWith(FRESH_DIR) ? SHAPE[FRESH_DIR] : undefined);
  return (req ?? []).every(([k, t]) => { const v = (doc as J)[k]; return t === "a" ? Array.isArray(v) : !!v && typeof v === "object" && !Array.isArray(v); });
}

/** the fresh-copy key of a data path: one of the six files, "footprint/" for a per-stock footprint file, else null */
export function freshKey(path: string): string | null {
  if (FRESH_SET.has(path)) return path;
  return path.startsWith(FRESH_DIR) ? FRESH_DIR : null;
}
const nightly = (path: string): Promise<Pick> => getJ(`/data/${path}`).then((doc) => ({ src: "nightly" as const, date: dateIn(doc), stale: staleIn(doc), doc, path }));

/* "footprint/": decided once from the two _index.json files, then every stock file comes from the chosen folder */
let dirP: Promise<{ fresh: boolean; date: string | null; stale: StaleInput[] }> | null = null;
function pickDir() {
  return (dirP ??= (async () => {
    const [fi, files] = await Promise.all([getJ(`/data_fresh/${FRESH_DIR}_index.json`), nightlyDates()]);
    const fd = shapeOk(`${FRESH_DIR}_index.json`, fi) ? dateIn(fi) : null;
    let nd = str(files?.[FRESH_DIR]);
    if (!nd && fd) nd = dateIn(await getJ(`/data/${FRESH_DIR}_index.json`));
    return fd && (!nd || fd > nd) ? { fresh: true, date: fd, stale: staleIn(fi) } : { fresh: false, date: nd, stale: [] };
  })());
}

const picks = new Map<string, Promise<Pick>>();
/** which copy of a data file the clean look reads, with its date and stale inputs (one fetch per file per page load) */
export function pickData(path: string): Promise<Pick> {
  const key = freshKey(path), clean = isClean(), ck = `${clean ? "c" : "n"}|${path}`;
  let p = picks.get(ck);
  if (p) return p;
  if (!key || !clean) p = nightly(path);
  else if (key === FRESH_DIR) p = pickDir().then(async (d) => {
    if (path === `${FRESH_DIR}_index.json` || path === FRESH_DIR) return { src: d.fresh ? "fresh" as const : "nightly" as const, date: d.date, stale: d.stale, doc: null, path };
    if (d.fresh) { const doc = await getJ(`/data_fresh/${path}`); if (shapeOk(path, doc)) return { src: "fresh" as const, date: dateIn(doc) ?? d.date, stale: d.stale.length ? d.stale : staleIn(doc), doc, path }; }
    return nightly(path);
  });
  else p = (async () => {
    const [fresh, files] = await Promise.all([getJ(`/data_fresh/${path}`), nightlyDates()]);
    const fd = shapeOk(path, fresh) ? dateIn(fresh) : null;
    if (fresh && fd) {
      let nd = str(files?.[path]), nDoc: unknown | null | undefined;
      if (!nd) { nDoc = await getJ(`/data/${path}`); nd = dateIn(nDoc); }
      if (!nd || fd > nd) return { src: "fresh" as const, date: fd, stale: staleIn(fresh), doc: fresh, path };
      if (nDoc !== undefined) return { src: "nightly" as const, date: nd, stale: staleIn(nDoc), doc: nDoc, path };
    }
    return nightly(path);
  })();
  picks.set(ck, p);
  return p;
}
/** the document itself (null when missing or unreadable) */
export function loadData<T = unknown>(path: string): Promise<T | null> { return pickData(path).then((x) => x.doc as T | null); }
/** for tests */
export function resetFreshCache() { picks.clear(); ddP = null; dirP = null; }
/** which copy a screen reads (undefined while deciding) */
export function useFreshPick(path: string): Pick | undefined {
  const [v, setV] = useState<Pick | undefined>(undefined);
  useEffect(() => { let live = true; void pickData(path).then((x) => { if (live) setV(x); }); return () => { live = false; }; }, [path]);
  return v;
}
