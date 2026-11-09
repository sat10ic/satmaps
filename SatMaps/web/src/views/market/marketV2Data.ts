/* MARKET v2 data layer (overhaul v2 grammar pass). Pure functions: payload -> drawable rows. No DOM, no fetch.
   Every value on the v2 face passes through one of these, so tests can pin each to its payload field. */
import { MOOD_OF_STATE, type Mood, type RibbonCell } from "@/lib/deskData";
import { holdOddsWord } from "@/lib/plain";
import { SPECIAL_SESSION_INFO } from "@/lib/specialSessions";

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
export interface Special { date: string; kind: string; minutes: number | null; source: "payload" | "stopgap" }
/** Special sessions by date: freshness.json special_session when the payload carries it, else the shared stopgap list (lib/specialSessions.ts). */
export function specialSessions(fresh: unknown): Record<string, Special> {
  const out: Record<string, Special> = {};
  for (const [d, x] of Object.entries(SPECIAL_SESSION_INFO)) out[d] = { date: d, kind: x.kind, minutes: x.minutes, source: "stopgap" };
  const sp = isObj(fresh) && isObj(fresh.special_session) ? (fresh.special_session as Obj) : null;
  if (sp && s(sp.kind) && s(sp.date)) out[String(sp.date)] = { date: String(sp.date), kind: String(sp.kind), minutes: n(sp.minutes), source: "payload" };
  return out;
}
const kindWord = (k: string) => (k.toLowerCase() === "muhurat" ? "Muhurat" : k.toLowerCase().replace(/_/g, " "));
const ddmm = (d: string) => `${d.slice(8)}/${d.slice(5, 7)}`;
/** The special session the calendar flags: the payload's own, else tonight's session if it is on the stopgap list. */
function flagged(ms: unknown, fresh: unknown): Special | null {
  const sp = isObj(fresh) && isObj(fresh.special_session) ? (fresh.special_session as Obj) : null;
  if (sp && s(sp.kind)) return { date: String(sp.date ?? ""), kind: String(sp.kind), minutes: n(sp.minutes), source: "payload" };
  const d = isObj(ms) ? s(ms.session) : null;
  return d ? specialSessions(null)[d] ?? null : null;
}
const lenWord = (m: number | null) => (m == null ? "" : m === 60 ? ", one hour" : `, ${m} minutes`);
export function calendarLine(ms: unknown, fresh: unknown): string {
  const c = isObj(ms) && isObj(ms.calendar) ? (ms.calendar as Obj) : {};
  const v = (k: string) => (isObj(c[k]) ? (c[k] as Obj).value : null);
  const parts: string[] = [];
  const next = s(v("next_expiry")), days = n(v("days_to_next_expiry"));
  if (v("fo_expiry_week") === true) parts.push("expiry this week");
  else if (next) parts.push(`next monthly expiry ${next.slice(8)}/${next.slice(5, 7)}${days != null ? ` (in ${days} days)` : ""}`);
  if (v("results_season") === true) parts.push(`results season (${n(v("results_filings_21d")) ?? "many"} companies filed in 21 days)`);
  const sp = flagged(ms, fresh);
  if (sp) parts.push(`${kindWord(sp.kind)} session ${ddmm(sp.date)}${lenWord(sp.minutes)}: prices counted, volume not compared${sp.source === "stopgap" ? " (special-session list not in payload yet; app stopgap)" : ""}`);
  return parts.length ? `Calendar: ${parts.join(" · ")}` : "Calendar: not in payload";
}
/** Face form of the calendar line: the special session first, then expiry and season in a few words; the full line is the hover. */
export function calendarShort(ms: unknown, fresh: unknown): string {
  const c = isObj(ms) && isObj(ms.calendar) ? (ms.calendar as Obj) : {};
  const v = (k: string) => (isObj(c[k]) ? (c[k] as Obj).value : null);
  const parts: string[] = [];
  const sp = flagged(ms, fresh);
  if (sp) parts.push(`${kindWord(sp.kind)} ${ddmm(sp.date)}`); /* its length is on the honesty line and in the hover */
  const next = s(v("next_expiry"));
  if (v("fo_expiry_week") === true) parts.push("expiry this week");
  else if (next) parts.push(`expiry ${next.slice(8)}/${next.slice(5, 7)}`);
  if (v("results_season") === true) parts.push("results season");
  return parts.length ? `Calendar: ${parts.join(" · ")}` : "Calendar: not in payload";
}

/* ---------- 9 Nov repair helpers ---------- */
/** A payload NOT-COVERED reason in plain words: the status prefix goes, two terms are translated; the verbatim text stays in the hover. */
export function plainReason(r: unknown): string | null {
  const t = s(r);
  if (!t) return null;
  return t.replace(/^NOT-COVERED:\s*/i, "").replace(/\brouter state\b/gi, "large-cap state").replace(/\bparticipant OI\b/g, "data").replace(/ for this session$/, " this session").replace(/\bstate recorded this session$/, "state this session").trim();
}
/** "Will this mood hold?" has three honest states: dots (runs >= MIN_PROOF_N), too few runs (a real count below it), or not computed (null). Null is never a count. */
export type HoldState = { kind: "dots" } | { kind: "few"; runs: number } | { kind: "none"; reason: string };
export function holdState(tr: { n_runs?: number | null; state?: string | null; not_covered?: string | null } | null | undefined): HoldState {
  if (!tr) return { kind: "none", reason: "mood-length history not in payload" };
  const runs = n(tr.n_runs);
  if (runs == null || tr.state == null) return { kind: "none", reason: plainReason(tr.not_covered) ?? "mood-length history not computed for this session" };
  return runs >= MIN_PROOF_N ? { kind: "dots" } : { kind: "few", runs };
}
/** Foreign futures multiple: a payload NOT-COVERED status prints its reason, never "0 sessions". */
export function betsCover(flow: unknown): { covered: boolean; reason: string | null; raw: string | null } {
  const p = isObj(flow) && isObj(flow.positioning) ? (flow.positioning as Obj) : null;
  const status = p ? s(p.status) : null;
  const raw = p ? s(p.reason) : null;
  if (status && /NOT-COVERED/i.test(status)) return { covered: false, reason: plainReason(raw) ?? "not published for this session", raw };
  return { covered: true, reason: null, raw };
}
/** Foreign cash word: inside the payload's own noise band (fii_dii.fii_noise_band) or on a special session the word is "flat",
    matching the backdrop's "funds mixed"; outside it the sign decides. Display only; the reading itself is unchanged. */
export function fiiWord(ms: unknown, special: boolean): { word: string; flat: boolean } | null {
  const f = isObj(ms) && isObj(ms.fii_dii) ? (ms.fii_dii as Obj) : null;
  const net = f && isObj(f.fii_net_cr) ? n((f.fii_net_cr as Obj).value) : null;
  if (net == null) return null;
  const band = f && isObj(f.fii_noise_band) ? (f.fii_noise_band as Obj).value === true : false;
  if (band || special) return { word: "flat", flat: true };
  return { word: net > 0 ? "buying" : "selling", flat: false };
}
/** Ribbon cells over the real session list (monitor hist dates): a session with no mood_calendar row is a gap cell (mood null), never skipped. */
export function ribbonWithGaps(sessions: Record<string, { mood?: string | null; router?: string | null; phase?: string | null }>, histDates: string[], tonight: string, count: number, today: { mood: Mood | null; router: string | null; phase: string | null }): RibbonCell[] {
  const dates = [...new Set([...histDates, ...Object.keys(sessions)])].filter((d) => d < tonight).sort();
  const tail = dates.slice(-(Math.max(1, count) - 1));
  const out: RibbonCell[] = [];
  let prevRouter: string | null = null;
  for (const d of tail) {
    const c = sessions[d];
    const mood = c ? ((c.mood as Mood | null | undefined) ?? (c.router ? MOOD_OF_STATE[c.router] ?? null : null)) : null;
    const router = c?.router ?? null;
    out.push({ date: d, mood: mood ?? null, router, phase: c?.phase ?? null, tick: prevRouter !== null && router !== null && prevRouter !== router });
    if (router) prevRouter = router;
  }
  out.push({ date: tonight, mood: today.mood, router: today.router, phase: today.phase, tick: prevRouter !== null && today.router !== null && prevRouter !== today.router, today: true });
  return out;
}
