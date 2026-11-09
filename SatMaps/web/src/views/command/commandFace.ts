/* COMMAND v2, 9 Nov redesign: pure display helpers (brief design/ux_overhaul/briefs/V2_COMMAND_2026-11.md §9).
   Display only: no score, rank or qualifying rule changes. Sources: presence.json rows (exceptions, deliv_z_20d, ticket_z_20d, microTells),
   teachers.json (stocks[].fired[].grade.score, setups[].teacher, suppressed_by_state, status, market.router). */
import { useEffect, useState } from "react";
import type { PresRow } from "@/lib/presence";
import type { FpRow } from "@/lib/commandV2";
import { EXC_ORDER } from "@/lib/attention";

/* ---------- footprint columns: are delivery and order size in tonight's file? ---------- */
export type FpState = "full" | "partial" | "none";
/* none = every big-buyer row lacks both delivery and order size (the strips would all be blank); partial = some rows lack one */
export function footprintState(rows: FpRow[]): FpState {
  if (!rows.length) return "full";
  const miss = (r: FpRow, k: "deliv" | "tickets") => r.strips.find((s) => s.key === k)?.x == null;
  if (rows.every((r) => miss(r, "deliv") && miss(r, "tickets"))) return "none";
  return rows.some((r) => miss(r, "deliv") || miss(r, "tickets")) ? "partial" : "full";
}

/* ---------- tonight's signs: which of the ten checks the big-buyer names actually lit (presence rows[].exceptions) ---------- */
export const SIGN_KEYS = EXC_ORDER as readonly string[];
export const SIGN_NAME: Record<string, string> = { dvz: "delivery", tz: "order size", ls: "late lift", dcr: "close near the high", volumeZ: "volume", pocketPivot: "up-volume day", retAdr: "size of move", rs21: "strength vs market", compression: "tight day", coil: "3-day coil" };
const SIGN_PHRASE: Record<string, string> = { dvz: "heavy delivery", tz: "large orders", ls: "a late lift", dcr: "a close near the high", volumeZ: "heavy volume", pocketPivot: "an up-volume day", retAdr: "a big move", rs21: "strength vs the market", compression: "a tight day", coil: "a 3-day coil" };
export const SIGN_GROUPS: { label: string; keys: string[] }[] = [{ label: "buyers", keys: ["dvz", "tz", "ls"] }, { label: "close", keys: ["dcr"] }, { label: "volume", keys: ["volumeZ", "pocketPivot", "retAdr"] }, { label: "shape", keys: ["rs21", "compression", "coil"] }];
export function signTally(rows: Pick<PresRow, "exceptions">[]): { key: string; n: number }[] {
  return SIGN_KEYS.map((key) => ({ key, n: rows.filter((r) => (r.exceptions ?? []).includes(key)).length }));
}
/* the hero on a night with no delivery / order-size data: name what the signs actually were, never "big buyers" */
export function heroNoFootprint(n: number, tally: { key: string; n: number }[], onReady: number): string {
  if (n === 0) return "No stock stood out today.";
  const top = [...tally].filter((t) => t.n > 0).sort((a, b) => b.n - a.n || SIGN_KEYS.indexOf(a.key) - SIGN_KEYS.indexOf(b.key)).slice(0, 2).map((t) => SIGN_PHRASE[t.key] ?? SIGN_NAME[t.key] ?? t.key);
  const why = top.length === 2 ? `, mostly on ${top[0]} and ${top[1]}` : top.length === 1 ? `, mostly on ${top[0]}` : "";
  const ready = onReady === 0 ? "none is on the ready list" : `${onReady} ${onReady === 1 ? "is" : "are"} on the ready list`;
  return `${n} ${n === 1 ? "name" : "names"} stood out${why}; ${ready}.`;
}
export const NO_FP_EXPLAIN = "Signs = ten checks against the stock's own normal; delivery and order size lead when published · cost = their six-month average price · other setups = patterns still forming";

/* ---------- deal buyers: computed from microTells (T4 = block-deal day), not a fixed sentence ---------- */
export function dealLine(rows: Pick<PresRow, "s" | "microTells">[]): string {
  const hit = rows.filter((r) => (r.microTells ?? []).some((t) => /^T4/i.test(t))).map((r) => r.s);
  if (!hit.length) return "Deal buyers: no block-deal tell on tonight's big-buyer names (presence.json microTells T4).";
  return `Deal buyers: ${hit.length} of tonight's big-buyer names carry a block-deal tell (presence.json microTells T4): ${hit.join(", ")}.`;
}

/* ---------- coach lanes (teachers.json) ---------- */
export interface TeachersDoc {
  status?: string; market?: { router?: string };
  setups?: { setup_id: string; teacher?: string }[];
  suppressed_by_state?: Record<string, string>;
  stocks?: Record<string, { fired?: { teacher?: string; setup_id?: string; grade?: { score?: number | null } | null }[] }>;
}
export const COACH_LANES: { key: string; name: string; edge: string }[] = [
  { key: "MANAS", name: "Manas", edge: "15-minute morning and evening routine" },
  { key: "CHHIRAG", name: "Chhirag", edge: "new listings and early entries in calm pockets" },
  { key: "UMANG", name: "Umang", edge: "big news catalysts and market health" },
  { key: "SAKATA_DALTON", name: "Sakata & Dalton", edge: "multi-day buyer/seller tug-of-war" },
];
export interface CoachFire { s: string; g: number | null; setup: string; big: boolean; ready: boolean }
export interface CoachLane { key: string; name: string; edge: string; fires: CoachFire[]; median: number | null; big: CoachFire[]; held: { id: string; why: string }[] }
const laneOf = (teacher: string | undefined, setup: string | undefined): string | null => {
  const t = (teacher ?? "").toUpperCase(), s = (setup ?? "").toUpperCase();
  for (const c of COACH_LANES) if (t === c.key) return c.key;
  if (/SAKATA|DALTON|HOMMA/.test(t) || /^(SAKATA|DALTON|HOMMA)/.test(s)) return "SAKATA_DALTON";
  for (const c of COACH_LANES) if (t.includes(c.key) || s.startsWith(c.key)) return c.key;
  return null;
};
const median = (xs: number[]): number | null => { if (!xs.length) return null; const a = [...xs].sort((x, y) => x - y), m = a.length >> 1; return a.length % 2 ? a[m]! : (a[m - 1]! + a[m]!) / 2; };
/* one entry per stock per coach: the best grade among that coach's setups that fired on the stock (grade.score 0-1 → 0-100) */
export function coachLanes(doc: TeachersDoc | null | undefined, big: Set<string>, ready: Set<string>): CoachLane[] {
  const by = new Map<string, Map<string, CoachFire>>(COACH_LANES.map((c) => [c.key, new Map()]));
  for (const [s, r] of Object.entries(doc?.stocks ?? {})) {
    for (const f of r.fired ?? []) {
      const k = laneOf(f.teacher, f.setup_id); if (!k) continue;
      const raw = f.grade?.score, g = typeof raw === "number" && Number.isFinite(raw) ? Math.round(Math.max(0, Math.min(1, raw)) * 100) : null;
      const m = by.get(k)!, prev = m.get(s);
      if (!prev || (g ?? -1) > (prev.g ?? -1)) m.set(s, { s, g, setup: f.setup_id ?? "", big: big.has(s), ready: ready.has(s) });
    }
  }
  const teacherOf = new Map((doc?.setups ?? []).map((x) => [x.setup_id, x.teacher]));
  return COACH_LANES.map((c) => {
    const fires = [...by.get(c.key)!.values()].sort((a, b) => (b.g ?? -1) - (a.g ?? -1) || a.s.localeCompare(b.s));
    const held = Object.entries(doc?.suppressed_by_state ?? {}).filter(([id, why]) => /router is/i.test(why) && laneOf(teacherOf.get(id), id) === c.key).map(([id, why]) => ({ id, why }));
    return { ...c, fires, median: median(fires.flatMap((f) => (f.g == null ? [] : [f.g]))), big: fires.filter((f) => f.big), held };
  }).sort((a, b) => (b.median ?? -1) - (a.median ?? -1) || b.fires.length - a.fires.length);
}
/* labels under a lane: left to right; a label that would overlap the previous one folds into it as "+k" (a ready-list name leads its group so it is never hidden) */
export function laneLabels(dots: { s: string; x: number; pri?: boolean }[], charW = 7.3, gap = 8, maxX = Infinity): { x: number; text: string; names: string[] }[] {
  const out: { x: number; names: string[]; lead: string; end: number }[] = [];
  const txt = (g: { names: string[]; lead: string }) => (g.names.length > 1 ? `${g.lead} +${g.names.length - 1}` : g.lead);
  for (const d of [...dots].sort((a, b) => a.x - b.x || a.s.localeCompare(b.s))) {
    const last = out[out.length - 1];
    const x = Math.min(d.x, maxX - d.s.length * charW);
    if (last && x < last.end + gap) { last.names.push(d.s); if (d.pri && !dots.find((q) => q.s === last.lead)?.pri) last.lead = d.s; last.end = last.x + txt(last).length * charW; continue; }
    out.push({ x, names: [d.s], lead: d.s, end: x + d.s.length * charW });
  }
  return out.map((g) => ({ x: g.x, text: txt(g), names: [g.lead, ...g.names.filter((n) => n !== g.lead)] }));
}
/* block 2 labels: greedy rows so no two labels overlap (fix for the IRCTC / AVTNPL collision) */
export function stackLabels(dots: { s: string; x: number }[], rows: number, charW = 7.3, gap = 10, lo = 0, hi = Infinity): { s: string; x: number; row: number }[] {
  const ends: number[] = Array.from({ length: rows }, () => -Infinity);
  return [...dots].sort((a, b) => a.x - b.x).map((d) => {
    const w = d.s.length * charW, x0 = Math.max(lo, Math.min(hi - w, d.x - w / 2));
    let row = ends.findIndex((e) => x0 >= e + gap); if (row < 0) row = ends.indexOf(Math.min(...ends));
    ends[row] = x0 + w;
    return { s: d.s, x: x0, row };
  });
}

/* measured width so svg text renders at its stated size at 1600 and at 390 (callback ref: works when the element mounts after a loading state) */
export function useWidth<T extends HTMLElement>(fallback: number): [(el: T | null) => void, number] {
  const [el, setEl] = useState<T | null>(null);
  const [w, setW] = useState(fallback);
  useEffect(() => {
    if (!el) return;
    const f = () => { const x = Math.round(el.getBoundingClientRect().width); if (x > 0) setW(x); };
    f(); if (typeof ResizeObserver === "undefined") return; const ro = new ResizeObserver(f); ro.observe(el); return () => ro.disconnect();
  }, [el]);
  return [setEl, w];
}
