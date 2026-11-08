/* MARKET v2 data layer (overhaul v2 grammar pass). Pure functions: payload -> drawable rows. No DOM, no fetch.
   Every value on the v2 face passes through one of these, so tests can pin each to its payload field. */
import { MOOD_OF_STATE, type Mood } from "@/lib/deskData";
import { holdOddsWord } from "@/lib/plain";

export const MIN_SHARE_N = 5; /* coherence rule 3: shares need n >= 5 */
export const MIN_PROOF_N = 20; /* "Not enough proof yet" below this */

/* ---------- B1 backdrop L0-L7 ---------- */
export type Tone = "tail" | "flat" | "head" | "none";
export interface LayerCell { id: string; name: string; word: string | null; tone: Tone; band: number | null; hover: string }
const LAYER_NAME: Record<string, string> = { L0: "World", L1: "Nerves", L2: "Foreign money", L3: "Market", L4: "Leaders", L5: "Foreign holdings", L6: "Pattern" };
type Obj = Record<string, unknown>;
const isObj = (v: unknown): v is Obj => !!v && typeof v === "object" && !Array.isArray(v);
const n = (v: unknown): number | null => (typeof v === "number" && Number.isFinite(v) ? v : null);
const s = (v: unknown): string | null => (typeof v === "string" && v.trim() ? v : null);

/** Tailwind / headwind by layer: words come from the payload; the tone only reads their direction. */
export function layerTone(id: string, L: Obj): Tone {
  const word = (s(L.word) ?? "").toLowerCase();
  if (!word) return "none";
  if (id === "L0") return /falling|easing|down/.test(word) ? "tail" : /rising|up|spik/.test(word) ? "head" : "flat";
  if (id === "L1") return word === "calm" ? "tail" : word === "high" ? "head" : "flat";
  if (id === "L2") return /buying/.test(word) ? "tail" : /selling/.test(word) ? "head" : "flat";
  if (id === "L3") return /recover|expand|trend/.test(word) ? "tail" : /wash|flush|fail|chop/.test(word) ? "head" : "flat";
  if (id === "L4") return /leading/.test(word) ? "tail" : "flat";
  if (id === "L5") return /rising|up/.test(word) ? "tail" : /falling|down/.test(word) ? "head" : "flat";
  return "flat";
}
export function backdropCells(ms: unknown): LayerCell[] {
  const bd = isObj(ms) && isObj(ms.backdrop) ? (ms.backdrop as Obj) : {};
  const out: LayerCell[] = [];
  for (const id of ["L0", "L1", "L2", "L3", "L4", "L5", "L6"]) {
    const L = isObj(bd[id]) ? (bd[id] as Obj) : null;
    const word = L ? s(L.word) : null;
    const nums = L ? Object.entries(L).filter(([k, v]) => k !== "id" && k !== "word" && (typeof v === "number" || typeof v === "string")).map(([k, v]) => `${k} ${v}`).join(" · ") : "";
    out.push({
      id, name: LAYER_NAME[id]!, word, tone: L ? layerTone(id, L) : "none",
      band: id === "L1" && L ? n(L.value) : null,
      hover: L ? `${id} ${LAYER_NAME[id]}: ${word ?? "not built"}${nums ? ` · ${nums}` : ""}${s(L.not_covered) ? ` · ${s(L.not_covered)}` : ""}` : `${id} ${LAYER_NAME[id]}: not built yet (archetype / IPO class layer absent from market_state.backdrop)`,
    });
  }
  return out;
}

/* ---------- B2 river ---------- */
export interface RiverDay { d: string; up: number | null; dn: number | null; a50: number | null; mood: Mood | null }
export function riverDays(hist: { d: string[]; adv: (number | null)[]; dec: (number | null)[]; a50: (number | null)[] } | null | undefined, sessions: Record<string, { mood?: string | null; router?: string | null }> | null | undefined, count: number): RiverDay[] {
  if (!hist?.d?.length) return [];
  const from = Math.max(0, hist.d.length - count);
  const out: RiverDay[] = [];
  for (let i = from; i < hist.d.length; i++) {
    const d = hist.d[i]!;
    const c = sessions?.[d];
    const mood = (c?.mood as Mood | undefined) ?? (c?.router ? MOOD_OF_STATE[c.router] ?? null : null);
    out.push({ d, up: hist.adv[i] ?? null, dn: hist.dec[i] ?? null, a50: hist.a50[i] ?? null, mood: mood ?? null });
  }
  return out;
}
/** Sessions in the window with more risers than fallers. */
export const risersWon = (days: RiverDay[]) => days.filter((x) => x.up != null && x.dn != null && x.up > x.dn).length;

/* ---------- B3 will the mood hold ---------- */
export interface HoldDot { h: number; p: number | null; word: string }
export const holdWord = holdOddsWord;
export function holdDots(tr: { p_holds?: Record<string, number | null> } | null | undefined): HoldDot[] {
  return [5, 10, 20].map((h) => { const p = tr?.p_holds?.[String(h)] ?? null; return { h, p, word: holdWord(p) }; });
}

/* ---------- B5 herd on the gauge band: thirds of the band = the payload's own tercile cuts ---------- */
export function herdBandPos(pc1Pct: number | null | undefined, cuts: number[] | null | undefined, lo = 10, hi = 50): number | null {
  if (pc1Pct == null || !Number.isFinite(pc1Pct)) return null;
  const [c1, c2] = cuts && cuts.length >= 2 ? [cuts[0]!, cuts[1]!] : [lo + (hi - lo) / 3, lo + (2 * (hi - lo)) / 3];
  const clamp = (x: number) => Math.max(0, Math.min(1, x));
  if (pc1Pct < c1) return 33 * clamp((pc1Pct - lo) / (c1 - lo));
  if (pc1Pct < c2) return 33 + 34 * clamp((pc1Pct - c1) / (c2 - c1));
  return 67 + 33 * clamp((pc1Pct - c2) / (hi - c2));
}

/* ---------- B6 sector heat strip ---------- */
export interface SecRow { sector: string; n: number; v: (number | null)[]; last: number | null }
export function sectorRows(sec: { d: string[]; rows: { sector: string; n: number; v: (number | null)[] }[] } | null | undefined): SecRow[] {
  if (!sec?.rows) return [];
  return sec.rows.map((r) => ({ ...r, last: [...r.v].reverse().find((x) => x != null) ?? null }))
    .sort((a, b) => (b.n >= MIN_SHARE_N ? 1 : 0) - (a.n >= MIN_SHARE_N ? 1 : 0) || (b.last ?? -1) - (a.last ?? -1));
}

/* ---------- B7 industries lead / lag ---------- */
export interface IndBar { name: string; share: number; n: number; side: "top" | "bottom"; small: boolean; d5: number | null }
export function industryBars(ms: unknown): IndBar[] {
  const g = isObj(ms) && isObj(ms.groups) ? (ms.groups as Obj) : null;
  const read = (w: string, side: "top" | "bottom") => {
    const block = g && isObj(g[w]) && isObj((g[w] as Obj)[side]) ? ((g[w] as Obj)[side] as Obj).value : null;
    return Array.isArray(block) ? (block as { name: string; share_up_pct: number; members: number }[]) : [];
  };
  const five = new Map([...read("5d", "top"), ...read("5d", "bottom")].map((r) => [r.name, r.share_up_pct]));
  const rows = (side: "top" | "bottom") => read("20d", side).filter((r) => r.name !== "(unmapped)").map((r): IndBar => ({ name: r.name, share: r.share_up_pct, n: r.members, side, small: r.members < MIN_SHARE_N, d5: five.get(r.name) ?? null }));
  return [...rows("top"), ...rows("bottom")];
}

/* ---------- B8 who is buying ---------- */
export interface Pt { d: string; v: number | null }
export function betsSeries(flow: unknown): { pts: Pt[]; p10: number | null; last: number | null } {
  const sp = isObj(flow) && isObj(flow.positioning) && Array.isArray((flow.positioning as Obj).sparkline) ? ((flow.positioning as Obj).sparkline as Obj[]) : [];
  const pts = sp.map((r) => ({ d: String(r.date), v: n(r.long_pct) }));
  return { pts, p10: sp.length ? n(sp[sp.length - 1]!.p10) : null, last: pts.length ? pts[pts.length - 1]!.v : null };
}
export function cashBars(flow: unknown): { d: string; fii: number | null; dii: number | null }[] {
  const ds = isObj(flow) && isObj(flow.cash) && isObj((flow.cash as Obj).daily_series) ? ((flow.cash as Obj).daily_series as Obj) : null;
  const fii = Array.isArray(ds?.fii) ? (ds!.fii as Obj[]) : [], dii = Array.isArray(ds?.dii) ? (ds!.dii as Obj[]) : [];
  const dates = [...new Set([...fii, ...dii].map((r) => String(r.date)))].sort();
  return dates.map((d) => ({ d, fii: n(fii.find((r) => r.date === d)?.net_cr), dii: n(dii.find((r) => r.date === d)?.net_cr) }));
}
export function tierBars(flow: unknown): { label: string; v: number | null }[] {
  const t = isObj(flow) && isObj(flow.cap_spread) && Array.isArray((flow.cap_spread as Obj).tiers) ? ((flow.cap_spread as Obj).tiers as Obj[]) : [];
  return t.map((r) => ({ label: String(r.tier).replace(/ caps$/i, ""), v: n(r.return_pct) }));
}
export function blockBars(flow: unknown): { label: string; v: number | null }[] {
  const b = isObj(flow) && isObj(flow.blocks) && isObj((flow.blocks as Obj).net_by_turnover_tier_cr) ? ((flow.blocks as Obj).net_by_turnover_tier_cr as Obj) : null;
  if (!b) return [];
  return [["<₹10 cr", "lt10cr"], ["₹10–50 cr", "10-50cr"], ["≥₹50 cr", "ge50cr"]].map(([label, k]) => ({ label: label!, v: n(b[k!]) }));
}

/* ---------- B9 calendar ---------- */
export function calendarLine(ms: unknown, fresh: unknown): string {
  const c = isObj(ms) && isObj(ms.calendar) ? (ms.calendar as Obj) : {};
  const v = (k: string) => (isObj(c[k]) ? (c[k] as Obj).value : null);
  const parts: string[] = [];
  const next = s(v("next_expiry")), days = n(v("days_to_next_expiry"));
  if (v("fo_expiry_week") === true) parts.push("expiry this week");
  else if (next) parts.push(`next monthly expiry ${next.slice(8)}/${next.slice(5, 7)}${days != null ? ` (in ${days} days)` : ""}`);
  if (v("results_season") === true) parts.push(`results season (${n(v("results_filings_21d")) ?? "many"} companies filed in 21 days)`);
  const sp = isObj(fresh) && isObj(fresh.special_session) ? (fresh.special_session as Obj) : null;
  if (sp && s(sp.kind)) parts.push(`${String(sp.kind).toLowerCase() === "muhurat" ? "Muhurat" : String(sp.kind).toLowerCase()} session ${String(sp.date ?? "").slice(8)}/${String(sp.date ?? "").slice(5, 7)}: prices counted, volume not compared`);
  return parts.length ? `Calendar: ${parts.join(" · ")}` : "Calendar: not in payload";
}
/** Face form of the calendar line: the three facts in a few words; the full line is the hover. */
export function calendarShort(ms: unknown, fresh: unknown): string {
  const c = isObj(ms) && isObj(ms.calendar) ? (ms.calendar as Obj) : {};
  const v = (k: string) => (isObj(c[k]) ? (c[k] as Obj).value : null);
  const parts: string[] = [];
  const next = s(v("next_expiry"));
  if (v("fo_expiry_week") === true) parts.push("expiry this week");
  else if (next) parts.push(`expiry ${next.slice(8)}/${next.slice(5, 7)}`);
  if (v("results_season") === true) parts.push("results season");
  const sp = isObj(fresh) && isObj(fresh.special_session) ? (fresh.special_session as Obj) : null;
  if (sp && s(sp.kind)) parts.push(`${String(sp.kind).toLowerCase() === "muhurat" ? "Muhurat" : String(sp.kind).toLowerCase()} ${String(sp.date ?? "").slice(8)}/${String(sp.date ?? "").slice(5, 7)}`);
  return parts.length ? `Calendar: ${parts.join(" · ")}` : "Calendar: not in payload";
}
