/* Presence (design/PRESENCE_ENGINE_SPEC_2026-10-28.md section 3.2, real field names from web/tools/presence.py output web/public/data/presence.json).
   Loader (live file, or a replay archive via ?presence=YYYY-MM-DD), the pure copy / call helpers the COMMAND panel uses, and the once-per-new-session motion flag. UNTESTED end to end. */
import { useEffect, useRef, useState } from "react";
import { EXC_ORDER, say, type Metric } from "./attention";
import { unusualBuying } from "./plain";

export type PresTier = "PRESENT" | "IGNITED" | "BUILDING" | "NOISE";
export interface PresPlan { basis?: string; level?: number | null; alt?: string; note?: string }
export interface PresRow {
  state_used?: string | null;
  s: string; tier: PresTier | string; presentSet?: boolean; score: number; rank: number | null;
  /* RB_AUCTION_FIX: an F&O stock on or after 2026-08-03 closes through an auction, so parts.ls is null (never 0) and the row says so; parts.ls_auction is the separate (close - day VWAP) / ADR. */
  auctionClose?: boolean; auctionNote?: string | null;
  parts?: { dvz?: number | null; tz?: number | null; ls?: number | null; ls_auction?: number | null; dcr?: number | null; persist?: number | null; catalystWindow?: string | null; stack?: string[] };
  exceptions: string[]; exceptionCount: number; chips: string[]; footprintClass?: string | null; retPct?: number | null; adrPct?: number | null; stackCount?: number; direction?: string;
  catalystKey?: string; meetingDate?: string | null; liqTier?: string; mdvtCr?: number | null; lane?: string; evidence?: string; cell?: string;
  entry?: PresPlan | null; stop?: PresPlan | null; plain: string; veto?: string | null; capacityNote?: string | null;
  /* F7: the six dimension scores (V A G C F P, 0..1) and the K4 micro-tells / sequence tags written by presence.py. */
  dim_scores?: Record<string, number> | null; sequenceTags?: string[]; microTells?: string[];
}
export interface PresWindowRow { s: string; sessionsAhead: number; meetingDate?: string | null; score?: number; rank?: number | null; exceptionCount?: number; tier?: string }
/* hindcast block written by top_movers_audit.py (job C), the writer's real shape: yesterday's PRESENT+IGNITED rows scored against what they did next. Null until the first hindcast night. */
export interface Hindcast {
  status?: string; asOf?: string; listSession?: string; replay?: boolean; replayNote?: string; note?: string; scored?: number; presentSetRows?: number;
  counts?: { PRESENCE_HIT?: number; PRESENCE_MISS?: number; PRESENCE_FALSE?: number; PRESENCE_OTHER?: number; [k: string]: number | undefined };
  hitRate?: number; falseRate?: number; movers?: number; moversCaught?: number; precision?: number; recall?: number; [k: string]: unknown;
}
export interface Presence {
  schema?: number; session: string; status?: string; regime?: { state?: string; daysSinceFlush?: number | null }; rows: PresRow[]; windowRows?: PresWindowRow[];
  counts?: Record<string, number>; hindcast?: Hindcast | null; params?: { exceptionLabels?: string[]; presentRule?: string; buildingRule?: string }; notes?: string[];
}

const DATE = /^\d{4}-\d{2}-\d{2}$/;
/* ?presence=2026-10-26 loads the replay copy at /data/_replay/presence_<date>.json (a copy of design/data/presence_archive/); anything else loads the live file. */
export function replayParam(search: string): string | null { const v = new URLSearchParams(search).get("presence"); return v && DATE.test(v) ? v : null; }
export function usePresence(): { P: Presence | null; replay: string | null; failed: boolean } {
  const replay = typeof window === "undefined" ? null : replayParam(window.location.search);
  const [P, setP] = useState<Presence | null>(null); const [failed, setFailed] = useState(false);
  useEffect(() => {
    let live = true; const url = replay ? `/data/_replay/presence_${replay}.json` : "/data/presence.json";
    fetch(url).then((r) => (r.ok ? r.json() : null)).then((x) => { if (!live) return; if (x && Array.isArray(x.rows)) setP(x as Presence); else setFailed(true); }).catch(() => live && setFailed(true));
    return () => { live = false; };
  }, [replay]);
  return { P, replay, failed };
}

/* Motion plays once per NEW session: the session id is kept in localStorage, a reload of the same session plays nothing. Replays keep their own key so they never disturb the live flag. */
export function useIsNewSession(session: string | undefined, key = "satmaps.presence.seen"): boolean {
  /* decided in the render that first sees the session (so the rows never paint once un-animated and then fade in), written to storage in an effect */
  const memo = useRef<{ session: string; fresh: boolean } | null>(null);
  if (session && memo.current?.session !== session) {
    let seen: string | null = null; try { seen = window.localStorage.getItem(key); } catch { /* storage blocked: treat as new */ }
    memo.current = { session, fresh: seen !== session };
  }
  useEffect(() => { if (session) { try { window.localStorage.setItem(key, session); } catch { /* ignore */ } } }, [session, key]);
  return memo.current?.fresh ?? false;
}

/* ---------------------------------------------------------------- ordering */
const rk = (r: { rank?: number | null }) => r.rank ?? Number.POSITIVE_INFINITY;
export function splitRows(rows: PresRow[]): { top: PresRow[]; building: PresRow[]; standAside: PresRow[] } {
  const by = (t: (r: PresRow) => boolean) => rows.filter(t).sort((a, b) => rk(a) - rk(b) || b.score - a.score);
  return { top: by((r) => unusualBuying(r.tier)), building: by((r) => r.tier === "BUILDING"), standAside: by((r) => r.tier === "NOISE") };
}
/* the one unusual count: PRESENT + IGNITED rows, the same list COMMAND prints. TONIGHT and COMMAND both read it. */
export function unusualCount(P: { rows?: PresRow[] } | null | undefined): number { return P ? splitRows(P.rows ?? []).top.length : 0; }
export function windowNames(w: PresWindowRow[] | undefined): string[] { return [...(w ?? [])].sort((a, b) => rk(a) - rk(b) || (b.score ?? 0) - (a.score ?? 0)).map((x) => x.s); }

/* ---------------------------------------------------------------- the exception bar (UAR C2): ten fixed cells in the PES 9.1 order */
const CELL_NAME: Record<Metric, string> = { dvz: "delivery", tz: "ticket size", ls: "late lift", dcr: "close in range", volumeZ: "volume", pocketPivot: "pocket pivot", retAdr: "size of move", rs21: "strength vs market", compression: "narrow day", coil: "3-day coil" };
export interface ExcCell { key: Metric; on: boolean; name: string; words: string | null; raw: string | null }
export function excCells(r: PresRow): ExcCell[] {
  const on = new Set(r.exceptions ?? []); const p = r.parts ?? {};
  const rawOf = (k: Metric): string | null => {
    const f = (v: number | null | undefined, d = 2) => (v == null ? null : v.toFixed(d));
    switch (k) {
      case "dvz": return p.dvz != null ? `z ${f(p.dvz)} vs its own last 60 sessions` : null;
      case "tz": return p.tz != null ? `z ${f(p.tz)} vs its own last 60 sessions` : null;
      case "ls": return p.ls != null ? `${f(p.ls)} ADR above the day's average price` : null;
      case "dcr": return p.dcr != null ? `closed at ${Math.round(p.dcr * 100)}% of the day's range` : null;
      case "retAdr": return r.retPct != null && r.adrPct ? `${f(r.retPct, 1)}% against a normal ${f(r.adrPct, 1)}% day` : null;
      default: { const m = (r.chips ?? []).find((c) => (k === "volumeZ" ? /^volume z/ : k === "rs21" ? /^RS21/ : k === "coil" ? /coil/ : /NR7/).test(c)); return m ?? null; }
    }
  };
  const num = (k: Metric): number | boolean | null => {
    switch (k) {
      case "dvz": return p.dvz ?? null; case "tz": return p.tz ?? null; case "ls": return p.ls ?? null; case "dcr": return p.dcr ?? null;
      case "volumeZ": { const m = (r.chips ?? []).find((c) => /^volume z/.test(c))?.match(/-?[\d.]+$/); return m ? Number(m[0]) : null; }
      case "pocketPivot": return on.has("pocketPivot");
      case "retAdr": return r.retPct != null && r.adrPct ? Math.abs(r.retPct) / r.adrPct : null;
      case "rs21": { const m = (r.chips ?? []).find((c) => /^RS21/.test(c))?.match(/\d+/); return m ? Number(m[0]) : null; }
      case "compression": return on.has("compression");
      case "coil": { const m = (r.chips ?? []).find((c) => /coil/.test(c))?.match(/coil ([\d.]+)/); return m ? Number(m[1]) : null; }
    }
  };
  return EXC_ORDER.map((k) => ({ key: k, on: on.has(k), name: CELL_NAME[k], words: on.has(k) ? say(k, num(k)) : null, raw: on.has(k) ? rawOf(k) : null }));
}

/* ---------------------------------------------------------------- chips: at most 3, words only (the raw z stays in the hover) */
export interface PresChip { text: string; tip: string; pri: number }
const CLASS_WORD: Record<string, string> = { ACCUMULATION: "buyers adding", ABSORPTION: "buyers soaking up supply", DISTRIBUTION: "big sellers", CHURN: "busy, no side winning", QUIET: "nothing unusual", HEAVY_DELIVERY_UP: "heavy delivery up" };
export function chipOf(c: string): PresChip | null {
  let m: RegExpMatchArray | null;
  if ((m = c.match(/^delivery z (-?[\d.]+)/))) { const t = say("dvz", Number(m[1])); return t ? { text: t, tip: c, pri: 2 } : null; }
  if ((m = c.match(/^tickets z (-?[\d.]+)/))) { const t = say("tz", Number(m[1])); return t ? { text: t, tip: c, pri: 7 } : null; }
  if ((m = c.match(/^late lift (-?[\d.]+)/))) { const t = say("ls", Number(m[1])); return t ? { text: t, tip: c, pri: 4 } : null; }
  if ((m = c.match(/^volume z (-?[\d.]+)/))) { const t = say("volumeZ", Number(m[1])); return t ? { text: t, tip: c, pri: 6 } : null; }
  if (/^pocket pivot$/.test(c)) return { text: "up-volume beat every down day", tip: "pocket pivot: " + (say("pocketPivot", true) ?? ""), pri: 5 };
  if ((m = c.match(/^up ([\d.]+)%/))) return { text: `up ${Number(m[1]).toFixed(1)}% on the day`, tip: c, pri: 3 };
  if ((m = c.match(/^closed (\d+)% of range/))) return { text: `closed at ${m[1]}% of its range`, tip: c, pri: 8 };
  if ((m = c.match(/^RS21 (\d+)/))) { const t = say("rs21", Number(m[1])); return t ? { text: t, tip: c, pri: 9 } : null; }
  if (/peers with delivery up/.test(c)) return { text: c, tip: c, pri: 10 };
  if (/^NR7/.test(c)) return { text: "tightest day in 7", tip: c, pri: 11 };
  if ((m = c.match(/^3-day coil ([\d.]+)/))) { const t = say("coil", Number(m[1])); return t ? { text: t, tip: c, pri: 12 } : null; }
  if (CLASS_WORD[c]) return { text: c === "DISTRIBUTION" ? "✕ big sellers" : CLASS_WORD[c]!, tip: `footprint class ${c}`, pri: c === "DISTRIBUTION" ? 0 : c === "ACCUMULATION" ? 1 : 13 };
  return { text: c, tip: c, pri: 14 };
}
export function presenceChips(r: PresRow, max = 3): { shown: PresChip[]; all: PresChip[] } {
  const all = (r.chips ?? []).map(chipOf).filter((x): x is PresChip => x != null).sort((a, b) => a.pri - b.pri);
  return { shown: all.slice(0, max), all };
}

/* ---------------------------------------------------------------- catalyst words and the call (audit section 3, D6) */
export function catalystWords(r: PresRow): string {
  const m = (r.plain ?? "").match(/Results due [A-Za-z]+/); if (m) return m[0];
  const k = r.catalystKey ?? "none"; if (k === "filed_today") return "Results filed today";
  const n = k.match(/^results_in_(\d)$/); if (n) return n[1] === "1" ? "Results due tomorrow" : `Results in ${n[1]} sessions`;
  return "";
}
export const px2 = (v: number | null | undefined) => (v == null ? "–" : v.toLocaleString("en-IN", { maximumFractionDigits: 2 }));
/* The call. Evidence 2026-10-28 (design/CANDIDATE_SETUPS_STUDY_2026-10-28.md, family PRESENCE_T1): the Presence buy-stop above yesterday's high LOST money over the last year
   (1,511 trades, mean -0.07R, 95% interval -0.10 to -0.04), so the default call is WATCH and the levels are reference only, in the hover. STAND ASIDE stays for a veto or a negative row.
   Face extras (not hover): "thin Rs x Cr/day" when the engine attaches a capacityNote, "wide stop x%" when the stop is flagged wide. */
export const VETO_WORD: Record<string, string> = { DISTRIBUTION: "big players were selling (distribution)", CAPACITY: "too thin to trade", EVENT: "an event rules it out" };
export const BUYSTOP_EVIDENCE = "reference only — tested: buy-stop above yesterday's high lost −0.07R avg (1,511 trades, last 12 months)";
export interface PresCall { kind: "WATCH" | "STAND ASIDE"; text: string; tip: string; thin?: string; wide?: string }
export function callOf(r: PresRow): PresCall {
  const lvl = r.entry?.level, stp = r.stop?.level;
  if (r.veto || r.tier === "NOISE") {
    const why = r.veto ? VETO_WORD[String(r.veto)] ?? String(r.veto).toLowerCase().replace(/_/g, " ") : "the footprint reads as selling";
    return { kind: "STAND ASIDE", text: `STAND ASIDE: ${why}`, tip: `${r.plain} ${why}: not a buy.` };
  }
  const thin = r.capacityNote ? `thin ₹${r.mdvtCr != null ? r.mdvtCr.toFixed(1) : "?"} Cr/day` : undefined;
  const wide = r.stop?.note === "wide" && lvl != null && stp != null && lvl > 0 ? `wide stop ${(((lvl - stp) / lvl) * 100).toFixed(1)}%` : undefined;
  const ref = lvl != null && stp != null ? `Buy-stop ${px2(lvl)} (${r.entry?.basis ?? "above today's high, next session"}; alternative ${r.entry?.alt ?? "next open"}), stop ${px2(stp)} (${r.stop?.basis ?? "today's low"}${r.stop?.note ? `, ${r.stop.note}` : ""}): ${BUYSTOP_EVIDENCE}. Size 0.` : "No fillable entry plan: watch it, do not place an order.";
  return { kind: "WATCH", text: "WATCH", tip: `Buying above yesterday's high lost ₹0.07 per ₹1 risked over 1,511 trades; size 0. ${ref}${r.capacityNote ? ` ${r.capacityNote}.` : ""}`, thin, wide };
}

/* header hindcast line: "yesterday: 6/31 moved, 9 fell", or "hindcast: first night" while the block is still null */
export function hindcastLine(h: Hindcast | null | undefined): string {
  if (h == null) return "hindcast: first night";
  if (h.status !== "SCORED") return `hindcast: ${h.note ?? String(h.status ?? "not scored").toLowerCase().replace(/_/g, " ")}`;
  const c = h.counts ?? {};
  if (typeof c.PRESENCE_HIT !== "number" || typeof h.scored !== "number") return "hindcast: scored, fields not recognised";
  return `yesterday's list: ${c.PRESENCE_HIT}/${h.scored} moved ≥1.75 ADR, ${c.PRESENCE_FALSE ?? 0} fell${typeof h.moversCaught === "number" && typeof h.movers === "number" ? ` · caught ${h.moversCaught} of ${h.movers} big movers` : ""}${h.replay ? " (replay)" : ""}`;
}
export function hindcastTip(h: Hindcast | null | undefined): string {
  const base = "Yesterday's PRESENT and IGNITED list scored against what the stocks did next (written nightly by top_movers_audit.py into presence.json). A long list with few movers means the tilt is weak.";
  if (!h) return base; const c = h.counts ?? {};
  return `${base}${h.listSession ? ` List of ${h.listSession}, scored on ${h.asOf ?? "?"}.` : ""}${typeof c.PRESENCE_MISS === "number" ? ` Flat: ${c.PRESENCE_MISS}, other: ${c.PRESENCE_OTHER ?? 0}.` : ""}${typeof h.precision === "number" ? ` Precision ${(h.precision * 100).toFixed(1)}%, recall ${typeof h.recall === "number" ? (h.recall * 100).toFixed(1) : "?"}%.` : ""}${h.replayNote ? ` ${h.replayNote}` : ""}${h.status !== "SCORED" && h.note ? ` ${h.note}` : ""}`;
}
