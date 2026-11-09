/* TONIGHT v2 data layer (overhaul v2 grammar pass, 8 Nov 2026). Pure functions: payload -> view rows. No DOM, no fetch.
   Brief: design/ux_overhaul/briefs/V2_TONIGHT_2026-11.md. Reuses lib/deskData for mood, lift parsing and the ribbon. */
import { displayLabel, MOOD_OF_STATE, N_PROOF, parseMeanCi, type DeskLane, type Mood } from "./deskData";
import { moodVerdictWord } from "./plain";

/* ---------- block 1: size meter ---------- */
export const SIZE_STOPS: { mult: number; word: string }[] = [
  { mult: 0, word: "none" }, { mult: 0.25, word: "quarter" }, { mult: 0.5, word: "half" }, { mult: 1, word: "full" },
];
/* Index of tonight's stop on the meter; an off-grid multiplier sits between stops (fractional index). null = not published. */
export function sizeStop(mult: number | null | undefined): number | null {
  if (mult == null || !Number.isFinite(mult)) return null;
  const m = Math.max(0, Math.min(1, mult));
  for (let i = 0; i < SIZE_STOPS.length - 1; i++) {
    const a = SIZE_STOPS[i]!.mult, b = SIZE_STOPS[i + 1]!.mult;
    if (m >= a && m <= b) return i + (m - a) / (b - a);
  }
  return SIZE_STOPS.length - 1;
}

/* ---------- block 1: large vs small caps, 1 month ---------- */
export interface CapBar { key: "large" | "small"; label: string; pct: number }
export function capBars(state: { nifty_1m_pct?: number | null; smallcap_1m_pct?: number | null } | null | undefined): CapBar[] {
  const out: CapBar[] = [];
  if (typeof state?.nifty_1m_pct === "number") out.push({ key: "large", label: "Large caps", pct: state.nifty_1m_pct });
  if (typeof state?.smallcap_1m_pct === "number") out.push({ key: "small", label: "Small caps", pct: state.smallcap_1m_pct });
  return out;
}

/* ---------- block 2: lanes in tonight's mood ---------- */
export interface LedgerLane { n_frozen?: number; n_open?: number; n_resolved?: number; n_unresolvable?: number; n_void?: number; n_not_filled?: number; first_session?: string | null; net_r?: { n?: number; winPct?: number | null } | null }
export type Dot = "won" | "lost" | "open" | "void";
export interface PaperView { dots: Dot[]; total: number; won: number; lost: number; open: number; void: number; since: string | null }
/* decision_strip lane id -> lane_ledgers lane id. The pullback lane names its ledger in its evidence text ("lane F17_LEADER_N10"). */
export const LEDGER_OF: Record<string, string> = { A1_PULLBACK_RECLAIM: "F17_LEADER_N10", WASHOUT: "WASHOUT", EP_8_12_GAP: "EP" };
export function ledgerIdOf(lane: Pick<DeskLane, "id" | "evidence_number">): string | null {
  const m = /\blane ([A-Z0-9_:]+) (?:resolved|has)/.exec(lane.evidence_number ?? "");
  return LEDGER_OF[lane.id] ?? m?.[1] ?? null;
}
/* 20 dots = every paper entry of the lane, shared out by largest remainder (a waffle row, not the last 20 in time:
   the payload carries counts, not the order of entries). won/lost from net_r.winPct over resolved fills. */
export function paperView(l: LedgerLane | null | undefined, dotsN = 20): PaperView | null {
  if (!l || !l.n_frozen) return null;
  const filled = l.net_r?.n ?? 0, wp = l.net_r?.winPct ?? null;
  const won = filled > 0 && wp != null ? Math.round(filled * (wp > 1 ? wp / 100 : wp)) : 0;
  const lost = Math.max(0, filled - won);
  const voided = (l.n_unresolvable ?? 0) + (l.n_void ?? 0);
  const open = Math.max(0, l.n_frozen - won - lost - voided);
  const total = won + lost + open + voided;
  const parts: [Dot, number][] = [["won", won], ["lost", lost], ["open", open], ["void", voided]];
  const raw = parts.map(([k, v]) => ({ k, v, q: (v / total) * dotsN }));
  const base = raw.map((r) => ({ ...r, f: Math.floor(r.q) }));
  let left = dotsN - base.reduce((s, r) => s + r.f, 0);
  for (const r of [...base].sort((a, b) => (b.q - b.f) - (a.q - a.f))) { if (left <= 0) break; if (r.v > 0) { r.f += 1; left -= 1; } }
  const dots: Dot[] = base.flatMap((r) => Array.from({ length: r.f }, () => r.k));
  return { dots, total, won, lost, open, void: voided, since: l.first_session ?? null };
}

export interface LaneV2 {
  id: string; name: string; verdict: string; works: boolean; n: number | null; mean: number | null; lo: number | null; hi: number | null;
  proof: boolean; tonight: number | null; names: string[]; paper: PaperView | null; hover: string; asof: string | null;
}
/* Mean and likely range from the study text. Two phrasings exist in the payload: "... at D20 +0.62 (n 159, CI +0.16 to +1.11 ...)"
   (deskData.parseMeanCi) and "lift +1.38 (n 56, CI +0.39 to +2.35) - not past the multiple-testing check" (EP, bumpy). */
export function liftOf(text: string | null | undefined): { mean: number | null; lo: number | null; hi: number | null } {
  const p = parseMeanCi(text);
  if (p.mean !== null) return p;
  const m = /\blift\s+([+−-]\d+(?:\.\d+)?)/.exec(text ?? "");
  return { ...p, mean: m ? Number(m[1]!.replace("−", "-")) : null };
}
export const LANE_NAMES: Record<string, string> = {
  "IPO shallow-narrow base": "New listings resting in a tight base", "EP gap 8-12%": "Jumped 8–12% on results day",
  "Pullback reclaim (21/50 MA)": "Strong stocks that pulled back and recovered", "Washout dip": "Washout dip", "Presence / unusual buying": "Unusual buying",
};
export function laneV2(lane: DeskLane & { examples?: string[] }, mood: Mood, ledgers: Record<string, LedgerLane> | null | undefined): LaneV2 {
  const bm = lane.by_mood?.[mood];
  const n = typeof bm?.n === "number" ? bm.n : null;
  const proof = !!bm && bm.insufficient !== true && n !== null && n >= N_PROOF;
  const p = proof ? liftOf(bm!.number) : { mean: null, lo: null, hi: null };
  const verdict = moodVerdictWord(bm?.word ?? lane.evidence_word ?? null, mood, n);
  const lid = ledgerIdOf(lane);
  return {
    id: lane.id, name: LANE_NAMES[lane.label] ?? displayLabel(lane.label), verdict, works: verdict.startsWith("Works"),
    n, mean: p.mean, lo: p.lo, hi: p.hi, proof: proof && p.mean !== null, tonight: typeof lane.tonight_count === "number" ? lane.tonight_count : null, names: lane.examples ?? [],
    paper: lid ? paperView(ledgers?.[lid]) : null, asof: bm?.asof ?? null,
    hover: `${verdict}. ${bm ? `${bm.word ?? ""}: ${bm.number ?? ""}` : "No study row for this mood."} Names tonight (${typeof lane.tonight_count === "number" ? lane.tonight_count : "not read tonight"}): ${(lane.examples ?? []).join(", ") || "none"}.`,
  };
}
/* Proof rows first: rows whose verdict says Works on top, then by lift high to low; then the rest by names tonight. */
export function lanesV2(lanes: (DeskLane & { examples?: string[] })[] | null | undefined, mood: Mood, ledgers: Record<string, LedgerLane> | null | undefined): { proof: LaneV2[]; thin: LaneV2[] } {
  const rows = (lanes ?? []).map((l) => laneV2(l, mood, ledgers));
  return {
    proof: rows.filter((r) => r.proof).sort((a, b) => Number(b.works) - Number(a.works) || (b.mean ?? 0) - (a.mean ?? 0)),
    /* 9 Nov repair: a lane whose list was not built tonight (tonight_count null) sorts last, never as 0 */
    thin: rows.filter((r) => !r.proof).sort((a, b) => (b.tonight ?? -1) - (a.tonight ?? -1)),
  };
}
export const moodOf = (state: string | null | undefined): Mood | null => (state ? MOOD_OF_STATE[state] ?? null : null);
/* x position (0-100 %) on the lift axis, which runs from -1 to +2.5 normal days (the widest whisker in the payload is +2.35). */
export const LIFT_MIN = -1, LIFT_MAX = 2.5;
export const liftX = (v: number): number => ((Math.max(LIFT_MIN, Math.min(LIFT_MAX, v)) - LIFT_MIN) / (LIFT_MAX - LIFT_MIN)) * 100;

/* ---------- block 4: the open ---------- */
/* Plain action line from decision_strip.sentence.implication ("favour liquid pullback reclaims; skip small-cap breakouts"). */
export function actionLine(implication: string | null | undefined): string {
  const t = (implication ?? "").trim();
  if (!t) return "No market read tonight: no new buys.";
  const s = t.replace(/\bfavour\b/i, "Favour").replace(/^./, (c) => c.toUpperCase());
  return s.endsWith(".") ? s : `${s}.`;
}

/* ======================= 9 Nov repair (design/agent_briefs/_V2_TONIGHT_REVIEW_2026-11-09.md) ======================= */

/* ---------- band: ribbon with gaps and a split today tile ---------- */
export type RibbonKind = "day" | "gap" | "today";
export interface RibbonCellV2 { date: string; kind: RibbonKind; mood: Mood | null; large: Mood | null; router: string | null; phase: string | null; tick: boolean }
const isWeekday = (d: Date): boolean => d.getUTCDay() !== 0 && d.getUTCDay() !== 6;
const iso = (d: Date): string => d.toISOString().slice(0, 10);
/* The calendar history is continuous through its last row (it is built from the session archive, so a weekday absent
   INSIDE the history is a market holiday). Weekdays AFTER its last row and before tonight are sessions the nightly did not
   record (4-6 Nov 2026): they draw as gap cells, never skipped. Sessions with no mood assigned draw as "none".
   Assumption: a holiday that falls inside that tail would also draw as a gap; its title says "not recorded or a holiday". */
export function tailGaps(lastRecorded: string | null, tonight: string): string[] {
  if (!lastRecorded || !tonight || lastRecorded >= tonight) return [];
  const out: string[] = [], d = new Date(`${lastRecorded}T00:00:00Z`), end = new Date(`${tonight}T00:00:00Z`);
  if (Number.isNaN(d.getTime()) || Number.isNaN(end.getTime())) return [];
  for (d.setUTCDate(d.getUTCDate() + 1); d < end && out.length < 60; d.setUTCDate(d.getUTCDate() + 1)) if (isWeekday(d)) out.push(iso(d));
  return out;
}
export function ribbonV2(
  sessions: Record<string, { mood?: string | null; router?: string | null; phase?: string | null }>,
  tonight: string, count: number,
  today: { mood: Mood | null; large: Mood | null; router: string | null; phase: string | null },
): RibbonCellV2[] {
  const dates = Object.keys(sessions).filter((d) => d < tonight && sessions[d]).sort();
  const cells: RibbonCellV2[] = dates.map((d) => {
    const s = sessions[d]!;
    const mood = (s.mood as Mood | null | undefined) ?? (s.router ? MOOD_OF_STATE[s.router] ?? null : null);
    return { date: d, kind: "day" as const, mood, large: mood, router: s.router ?? null, phase: s.phase ?? null, tick: false };
  });
  for (const g of tailGaps(dates[dates.length - 1] ?? null, tonight)) cells.push({ date: g, kind: "gap", mood: null, large: null, router: null, phase: null, tick: false });
  const tail = cells.slice(-(Math.max(1, count) - 1));
  let prevRouter: string | null = null;
  for (const c of tail) { if (c.kind === "day") { c.tick = prevRouter !== null && c.router !== null && prevRouter !== c.router; prevRouter = c.router ?? prevRouter; } }
  return [...tail, { date: tonight, kind: "today", mood: today.mood, large: today.large, router: today.router, phase: today.phase, tick: prevRouter !== null && today.router !== null && prevRouter !== today.router }];
}

/* ---------- band: backdrop L0-L5 as marks (market_state.json backdrop) ---------- */
export type Tone = "tail" | "head" | "flat" | "none";
export interface BackdropMark { id: string; name: string; word: string | null; tone: Tone; hover: string }
const LAYER: Record<string, string> = { L0: "world", L1: "nerves", L2: "funds", L3: "market", L4: "leaders", L5: "owners" };
/* Same tone rules as views/market/marketV2Data.layerTone (MARKET v2); copied, not imported, so TONIGHT does not depend on
   another screen's folder. fable: merge both into lib when MARKET settles. tail = helps buyers, head = hurts, flat = neither. */
export function layerToneOf(id: string, word: string | null | undefined): Tone {
  const w = (word ?? "").toLowerCase();
  if (!w) return "none";
  if (id === "L0") return /falling|easing|down/.test(w) ? "tail" : /rising|up|spik/.test(w) ? "head" : "flat";
  if (id === "L1") return w === "calm" ? "tail" : w === "high" ? "head" : "flat";
  if (id === "L2") return /buying/.test(w) ? "tail" : /selling/.test(w) ? "head" : "flat";
  if (id === "L3") return /recover|expand|trend/.test(w) ? "tail" : /wash|flush|fail|chop/.test(w) ? "head" : "flat";
  if (id === "L4") return /leading/.test(w) ? "tail" : "flat";
  if (id === "L5") return /rising|up/.test(w) ? "tail" : /falling|down/.test(w) ? "head" : "flat";
  return "flat";
}
export function backdropMarks(ms: { backdrop?: Record<string, { word?: string | null; not_covered?: string } | undefined> | null } | null | undefined): BackdropMark[] {
  const b = ms?.backdrop;
  if (!b) return [];
  return Object.keys(LAYER).map((id) => {
    const L = b[id], word = L?.word ?? null;
    return { id, name: LAYER[id]!, word, tone: layerToneOf(id, word), hover: `${id} ${LAYER[id]}: ${word ?? (L?.not_covered ? `not covered (${L.not_covered})` : "not built")}` };
  });
}

/* ---------- block 2: plain lane sentence for the drawer (mood words only, no evidence stamps) ---------- */
export function laneWhy(lane: DeskLane, mood: Mood): string {
  const bm = lane.by_mood?.[mood], n = typeof bm?.n === "number" ? bm.n : null;
  const verdict = moodVerdictWord(bm?.word ?? lane.evidence_word ?? null, mood, n);
  if (!bm) return `${verdict}: no study row for ${mood} markets.`;
  if (bm.insufficient || n == null || n < N_PROOF) return `${verdict}: ${n ?? 0} of the 20 cases needed.`;
  const p = liftOf(bm.number);
  if (p.mean == null) return `${verdict}: ${n} cases.`;
  const f = (v: number) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(2)}`;
  return `${verdict}: names like this moved ${f(p.mean)} of a normal day more than random picks over 20 sessions, in ${n} cases${p.lo != null && p.hi != null ? ` (likely ${f(p.lo)} to ${f(p.hi)})` : ""}.`;
}
/* decision_strip.missing -> plain sentences ("lanes.WASHOUT": "no decisions_<session>.json ..." -> "Washout dip: list not built tonight.") */
export function missingLines(missing: Record<string, string> | null | undefined, lanes: { id: string; label: string }[] | null | undefined): string[] {
  return Object.keys(missing ?? {}).map((k) => {
    const id = k.replace(/^lanes\./, ""), l = (lanes ?? []).find((x) => x.id === id);
    const name = l ? LANE_NAMES[l.label] ?? displayLabel(l.label) : id.toLowerCase().replace(/_/g, " ");
    return `${name}: list not built tonight.`;
  });
}

/* ---------- block 3: which signs carry no data tonight ---------- */
/* delivery (dvz) and ticket size (tz) are read from parts.dvz / parts.tz (and the 20-day deliv_z_20d / ticket_z_20d).
   A sign is "no data tonight" when that field is null on every row; the other eight are derived from fields that are present. */
export function signsWithoutData(rows: { parts?: { dvz?: number | null; tz?: number | null } | null; deliv_z_20d?: number | null; ticket_z_20d?: number | null }[] | null | undefined): ("dvz" | "tz")[] {
  const rs = rows ?? [];
  if (!rs.length) return [];
  const out: ("dvz" | "tz")[] = [];
  if (rs.every((r) => r.parts?.dvz == null && r.deliv_z_20d == null)) out.push("dvz");
  if (rs.every((r) => r.parts?.tz == null && r.ticket_z_20d == null)) out.push("tz");
  return out;
}

/* ---------- block 4: the order meter against the daily cap ---------- */
export type CapSquare = "used" | "ready" | "free";
export interface CapMeter { cap: number; used: number; left: number; ready: number; blocked: boolean; squares: CapSquare[] }
/* positions_copilot.json guardrails.trade_caps: cap = today.cap; left for the open = entries_left_next_session (else cap - today.count). */
export function capMeter(tc: { today?: { count?: number; cap?: number } | null; entries_left_next_session?: number | null; entries_blocked?: boolean | null } | null | undefined, nReady: number): CapMeter | null {
  const cap = tc?.today?.cap;
  if (typeof cap !== "number" || cap <= 0) return null;
  const left = Math.max(0, Math.min(cap, typeof tc?.entries_left_next_session === "number" ? tc.entries_left_next_session : cap - (tc?.today?.count ?? 0)));
  const blocked = tc?.entries_blocked === true || left === 0;
  const used = cap - left, ready = blocked ? 0 : Math.min(nReady, left);
  return { cap, used, left, ready, blocked, squares: [...Array<CapSquare>(used).fill("used"), ...Array<CapSquare>(ready).fill("ready"), ...Array<CapSquare>(left - ready).fill("free")] };
}
/* The verdict word for the open and its one plain sentence. */
export function openVerdict(nPinned: number, nOrders: number, meter: CapMeter | null): { word: string; why: string } {
  if (meter?.blocked) return { word: "No new entries", why: "The daily cap is used up." };
  if (nOrders > 0) return { word: `Place ${nOrders} ${nOrders === 1 ? "order" : "orders"}`, why: `${nOrders} pinned ${nOrders === 1 ? "name is" : "names are"} ready.` };
  return { word: "No order at the open", why: nPinned === 0 ? "Nothing pinned." : "Nothing pinned is proven yet." };
}
/* Per-name ruler, data-scaled: stop at the left, entry at the right, both in % of the entry price, on one shared scale.
   close = presence parts.dcr (close as a share of the day's range); the day's range runs from the stop (today's low)
   to just under the entry (a buy-stop above today's high), so the dot is placed along stop->entry. fable: approximate by one tick. */
export interface PinRuler { riskPct: number; closeFrac: number | null }
export function pinRuler(entry: number | null | undefined, stop: number | null | undefined, dcr?: number | null): PinRuler | null {
  if (entry == null || stop == null || !(entry > 0) || !(stop < entry)) return null;
  return { riskPct: ((entry - stop) / entry) * 100, closeFrac: dcr == null || !Number.isFinite(dcr) ? null : Math.max(0, Math.min(1, dcr)) };
}
export const rulerScale = (rulers: (PinRuler | null)[]): number => Math.max(5, ...rulers.map((r) => (r ? Math.ceil(r.riskPct) : 0)));
