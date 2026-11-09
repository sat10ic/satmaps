/* LAB v2 data layer (overhaul v2 grammar pass, 9 Nov 2026). Brief: design/ux_overhaul/briefs/V2_LAB_2026-11.md.
   Pure functions: payload -> view rows. No DOM, no fetch. LAB displays grades; nothing here re-grades a lane or a study.
   Every number drawn on the LAB face comes through one of these functions, so the tests pin each one to its payload field. */
import { formatStudyVerdict } from "@/lib/finetune";
import { N_PROOF, type DeskLane, type Mood } from "@/lib/deskData";
import { liftOf, LANE_NAMES } from "@/lib/tonightV2";

export const MOODS: Mood[] = ["sunny", "bumpy", "stormy"];
export type Rung = "PROVEN" | "PROMISING" | "UNTESTED" | "CONTRADICTED";
export const RUNGS: Rung[] = ["PROVEN", "PROMISING", "UNTESTED", "CONTRADICTED"];

/* ---------- lanes: evidence ladder ---------- */
export interface LaneLike {
  id: string; name: string; maturity: string; maturitySource?: "history" | "live" | null; paper_n?: number | null; mean_r?: number | null;
  note?: string; source_file?: string | null; key_path?: string | null; ledger_n_frozen?: number | null; ledger_n_open?: number | null; ledger_n_filled?: number | null;
}
/* Mark on a square: "history-no" = a history study said no (payload CONTRADICTED from history), "history-studied" = studied in history, not live. */
export type Mark = "history-no" | "history-studied" | null;

/* Display rule (standing, not a re-grade): CONTRADICTED only from live forward paper. A CONTRADICTED lane whose source is a history study sits on
   the UNTESTED rung with a rust ring; the payload word stays in the hover and in the "Every lane" drawer. */
export function rungOf(maturity: string | null | undefined, source?: string | null): { rung: Rung; mark: Mark } {
  const m = (maturity ?? "").trim().toUpperCase();
  if (m === "SUPPORTED" || m === "PROVEN") return { rung: "PROVEN", mark: null };
  if (m.startsWith("PROMISING")) return { rung: "PROMISING", mark: null };
  if (m === "CONTRADICTED") return source === "live" ? { rung: "CONTRADICTED", mark: null } : { rung: "UNTESTED", mark: "history-no" };
  if (m === "HISTORICALLY_STUDIED") return { rung: "UNTESTED", mark: "history-studied" };
  return { rung: "UNTESTED", mark: null };
}

const TEACHER: Record<string, string> = { CHHIRAG: "Chhirag", MANAS: "Manas", SAKATA_DALTON: "Sakata & Dalton", UMANG: "Umang" };
/* "CHHIRAG:CHHIRAG_AVWAP_POCKET_TAG" -> "Avwap pocket tag (Chhirag)"; plain names pass through. */
export function plainLaneName(id: string, name: string): string {
  const i = id.indexOf(":");
  if (i < 0) return name;
  const t = id.slice(0, i), rest = id.slice(i + 1).replace(/^(CHHIRAG|MANAS|SAKATA|DALTON|UMANG)_/, "");
  const words = rest.toLowerCase().split("_").filter(Boolean).join(" ");
  return `${words.charAt(0).toUpperCase()}${words.slice(1)} (${TEACHER[t] ?? t.toLowerCase()})`;
}

export interface Square { id: string; name: string; rung: Rung; mark: Mark; waiting: number; hasLedger: boolean; hover: string }
export interface Ladder { rungs: Record<Rung, Square[]>; total: number; provenLive: number; contradictedLive: number }
export function ladder(lanes: LaneLike[]): Ladder {
  const rungs: Record<Rung, Square[]> = { PROVEN: [], PROMISING: [], UNTESTED: [], CONTRADICTED: [] };
  for (const l of lanes) {
    const { rung, mark } = rungOf(l.maturity, l.maturitySource);
    const waiting = l.ledger_n_frozen ?? 0, hasLedger = l.ledger_n_frozen != null;
    const where = mark === "history-no" ? " · a history study said no; live paper has not decided" : mark === "history-studied" ? " · studied in history, not live" : "";
    rungs[rung].push({
      id: l.id, name: plainLaneName(l.id, l.name), rung, mark, waiting, hasLedger,
      hover: `${plainLaneName(l.id, l.name)} (${l.id}) · ${rung}${where} · payload maturity ${l.maturity}${l.maturitySource ? ` from ${l.maturitySource}` : ""} · ${hasLedger ? `${waiting} paper entries frozen, ${l.ledger_n_open ?? 0} open, ${l.ledger_n_filled ?? 0} filled` : "no paper ledger yet"} · ${l.note ?? ""}${l.source_file ? ` · ${l.source_file} ${l.key_path ?? ""}` : ""}`,
    });
  }
  for (const k of RUNGS) rungs[k].sort((a, b) => Number(b.hasLedger) - Number(a.hasLedger) || b.waiting - a.waiting);
  return { rungs, total: lanes.length, provenLive: rungs.PROVEN.length, contradictedLive: rungs.CONTRADICTED.length };
}

/* Hero: v1 counts (maturity SUPPORTED) plus the live-failure count; the washout clause stays when its numbers exist. */
export function heroSentence(lanes: LaneLike[]): string {
  if (!lanes.length) return "Study provenance not loaded: nothing on this page is read yet.";
  const L = ladder(lanes), k = L.provenLive;
  const wash = lanes.find((l) => l.id === "WASHOUT");
  const washTxt = wash?.paper_n && wash.mean_r != null ? `; the washout lane shows ${wash.mean_r >= 0 ? "+" : "−"}${Math.abs(wash.mean_r).toFixed(2)} per ₹1 risked over its last ${wash.paper_n} buys` : "";
  const failed = L.contradictedLive ? `; ${L.contradictedLive} failed it live` : "";
  return `${k === 0 ? "Nothing is proven yet" : `${k} proven`}: ${k} of ${L.total} ideas passed the live test${failed}${washTxt}.`;
}

/* ---------- forward paper race ---------- */
export interface LedgerLaneLike { n_frozen?: number | null; n_open?: number | null; n_unresolvable?: number | null; n_void?: number | null; net_r?: { n?: number | null } | null; first_session?: string | null }
export interface Race { frozen: number; open: number; scored: number; unscorable: number; lanes: number; lanesWithEntries: number; bestScored: number; since: string | null }
export function paperRace(ledgers: Record<string, LedgerLaneLike> | null | undefined): Race {
  const v = Object.values(ledgers ?? {});
  const sum = (f: (x: LedgerLaneLike) => number | null | undefined) => v.reduce((a, x) => a + (f(x) ?? 0), 0);
  const since = v.map((x) => x.first_session).filter((d): d is string => !!d).sort()[0] ?? null;
  return {
    frozen: sum((x) => x.n_frozen), open: sum((x) => x.n_open), scored: sum((x) => x.net_r?.n), unscorable: sum((x) => (x.n_unresolvable ?? 0) + (x.n_void ?? 0)),
    lanes: v.length, lanesWithEntries: v.filter((x) => (x.n_frozen ?? 0) > 0).length, bestScored: Math.max(0, ...v.map((x) => x.net_r?.n ?? 0)), since,
  };
}

/* ---------- lane x mood ---------- */
export type Tone = "up" | "down" | "ink" | "thin";
export interface MoodCell { mood: Mood; n: number | null; mean: number | null; lo: number | null; hi: number | null; tone: Tone; word: Rung | null; hover: string }
export interface MoodRow { id: string; name: string; unit: "lift" | "R"; cells: MoodCell[]; asof: string | null; hover: string }
/* Cell shade = the payload's evidence word for that mood (display only): PROVEN / PROMISING = green, CONTRADICTED = rust, anything else = plain;
   n < 20 = thin (hatched, no dot, "Not enough proof yet"). The dot and likely range show the interval; they never change the shade. */
export function toneOf(n: number | null, word: string | null | undefined, mean: number | null): Tone {
  if (n == null || n < N_PROOF || mean == null) return "thin";
  const w = (word ?? "").toUpperCase();
  if (/CONTRADICTED|WEAK-IN-STATE|FAILED/.test(w)) return "down";
  if (w.startsWith("PROMISING") || ((/PROVEN|SUPPORTED/.test(w)) && !/UNPROVEN/.test(w))) return "up";
  return "ink";
}
/* Evidence word as printed in LAB: PROVEN / PROMISING / UNTESTED / CONTRADICTED (payload word normalised, never re-graded). */
export function evidenceWord(word: string | null | undefined): Rung | null {
  const w = (word ?? "").toUpperCase();
  if (!w) return null;
  if (/CONTRADICTED|WEAK-IN-STATE|FAILED/.test(w)) return "CONTRADICTED";
  if (w.startsWith("PROMISING")) return "PROMISING";
  if (/PROVEN|SUPPORTED/.test(w) && !/UNPROVEN/.test(w)) return "PROVEN";
  return "UNTESTED";
}
export interface SnipeWin { n?: number | null; meanR?: number | null; ci95?: [number, number] | null; from?: string | null; to?: string | null; insufficient?: boolean }
export function moodRows(lanes: DeskLane[] | null | undefined, snipe: Record<string, { last40?: SnipeWin }> | null | undefined, today: Mood | null): MoodRow[] {
  const rows: MoodRow[] = (lanes ?? []).map((l) => {
    const cells = MOODS.map((m): MoodCell => {
      const bm = l.by_mood?.[m];
      const n = typeof bm?.n === "number" ? bm.n : null;
      const p = bm && bm.insufficient !== true ? liftOf(bm.number) : { mean: null, lo: null, hi: null };
      const tone = toneOf(n, bm?.word, p.mean);
      return { mood: m, n, mean: tone === "thin" ? null : p.mean, lo: tone === "thin" ? null : p.lo, hi: tone === "thin" ? null : p.hi, tone, word: tone === "thin" ? null : evidenceWord(bm?.word),
        hover: `${m}: ${tone === "thin" ? `Not enough proof yet (${n ?? 0} cases, need ${N_PROOF}). ` : ""}${bm?.word ?? "no row"} · ${bm?.number ?? "no study row for this mood"}` };
    });
    const asof = MOODS.map((m) => l.by_mood?.[m]?.asof).filter(Boolean).sort().pop() ?? null;
    return { id: l.id, name: LANE_NAMES[l.label] ?? l.label, unit: "lift" as const, cells, asof, hover: `${l.label} (${l.id}) · source ${l.source ?? "?"} · number = mean forward close return 20 sessions after the signal, in ADR20 units (normal days), minus the mean of 10 matched random picks (decision_strip.json lanes[].by_mood.<mood>.number)` };
  });
  const tm = today ?? "bumpy";
  rows.sort((a, b) => (b.cells.find((c) => c.mood === tm)?.n ?? -1) - (a.cells.find((c) => c.mood === tm)?.n ?? -1));
  if (snipe) {
    const cells = MOODS.map((m): MoodCell => {
      const w = snipe[m]?.last40;
      const n = typeof w?.n === "number" ? w.n : null;
      const ok = !!w && w.insufficient !== true;
      const tone: Tone = ok && n != null && n >= N_PROOF && w!.meanR != null ? "ink" : "thin";
      return { mood: m, n, mean: tone === "thin" ? null : w!.meanR ?? null, lo: tone === "thin" ? null : w!.ci95?.[0] ?? null, hi: tone === "thin" ? null : w!.ci95?.[1] ?? null, tone, word: null,
        hover: `${m}: last ${n ?? 0} dip buys${w?.from ? ` ${w.from} to ${w.to}` : ""} · average ${w?.meanR != null ? `${w.meanR >= 0 ? "+" : "−"}${Math.abs(w.meanR).toFixed(2)}` : "–"} per ₹1 risked${w?.ci95 ? `, likely range ${w.ci95[0]} to ${w.ci95[1]}` : ", range needs more sessions"}` };
    });
    rows.push({ id: "SNIPE_LEDGER", name: "Buying the dip in leaders (live ledger)", unit: "R", cells, asof: null, hover: "snipe_ledger_summary.json byMood.<mood>.last40 · realised result per ₹1 risked after costs, last 40 trades in that mood; no evidence word per mood (the lane word is in block 1)" });
  }
  return rows;
}

/* ---------- studies: forest ---------- */
export interface FamilyLike { family?: string; cells?: number | null; cell_id?: string; n?: number; mean_net_r?: number | null; net_r_ci95?: [number, number] | null; lift_ci95?: [number, number] | null; verdict?: string }
export interface StudyLike {
  id: string; name: string; question?: string; verdict_label: string; verdict: string; display: string; source_file: string; prereg_sha256?: string;
  metrics?: Record<string, unknown>; families?: FamilyLike[]; headline_cell?: string;
}
const HEADLINE_KEYS = ["headline_mean_net_r", "pooled_mean_net_r", "model_k5_mean", "skill_total_mean", "confirm_mean_net_r", "f10_best_mean_net_r"];
const CI_KEYS = ["confirm_net_r_ci95", "pooled_ci95", "model_k5_ci95", "skill_total_ci95"];
const N_KEYS = ["pooled_n", "model_k5_n", "confirm_n", "f10_best_n"];
export const STUDY_NAMES: Record<string, string> = {
  WASHOUT_W5A: "Buying washout dips", PAYOFF_MODEL: "Ranking by expected payoff", ROUTER_REPL: "Switching by market mood", PA_DIALS: "Price-action filters",
  BATCH1_CATALOGUE: "Leaders, insiders, deals, pullbacks", BATCH2_STUDY: "Divergence and anchored-price rules", BATCH3_STUDY: "Spike then coil", CATALYST_W5: "Drift after results day",
};
export interface FamDot { label: string; mean: number; hover: string }
export interface StudyRow { id: string; name: string; mean: number | null; lo: number | null; hi: number | null; n: number | null; word: string; countText: string | null; fams: FamDot[]; hover: string; rangeFrom: string | null }
const sgn = (v: number, d = 2) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(d)}`;
export function studyRows(studies: StudyLike[] | null | undefined): StudyRow[] {
  return (studies ?? []).map((s) => {
    const m = s.metrics ?? {};
    const mean = (HEADLINE_KEYS.map((k) => m[k]).find((v) => typeof v === "number") as number | undefined) ?? null;
    let ci = (CI_KEYS.map((k) => m[k]).find((v) => Array.isArray(v)) as [number, number] | undefined) ?? null;
    let n = (N_KEYS.map((k) => m[k]).find((v) => typeof v === "number") as number | undefined) ?? null;
    let rangeFrom: string | null = ci ? "metrics" : null;
    const head = s.headline_cell ? s.families?.find((f) => f.cell_id === s.headline_cell) : undefined;
    if (!ci && head?.net_r_ci95) { ci = head.net_r_ci95; rangeFrom = `families[${head.cell_id}].net_r_ci95`; }
    if (n == null && head?.n != null) n = head.n;
    const v = formatStudyVerdict(s.verdict_label, mean, ci);
    const fams = (s.families ?? []).filter((f) => typeof f.mean_net_r === "number").map((f) => ({
      label: f.family ?? f.cell_id ?? "?", mean: f.mean_net_r as number,
      hover: `${f.family ?? ""}${f.cells != null ? ` · ${f.cells} cells` : ""} · ${f.cell_id ?? ""} · ${f.n ?? "–"} cases · ${sgn(f.mean_net_r as number, 3)} per ₹1 risked${f.net_r_ci95 ? `, likely range ${f.net_r_ci95[0]} to ${f.net_r_ci95[1]}` : ""} · study label ${f.verdict ?? "–"}`,
    }));
    const countText = mean == null && typeof m.candidates === "number" ? `${m.candidates} tried, ${m.working_setups ?? 0} working` : null;
    return {
      id: s.id, name: STUDY_NAMES[s.id] ?? s.name, mean, lo: ci?.[0] ?? null, hi: ci?.[1] ?? null, n, word: v.face, countText, fams, rangeFrom,
      hover: `${s.name} · ${s.question ?? ""} · ${v.hover} · ${s.display} · ${s.verdict}${s.prereg_sha256 ? ` · pre-registered (hash ${s.prereg_sha256.slice(0, 12)}…)` : ""} · ${s.source_file}`,
    };
  });
}

/* ---------- live ledger by day type ---------- */
export interface Cut { n?: number; meanR?: number | null; ci95?: [number, number] | null; winPct?: number | null }
export interface StateRowLike { all?: Cut; last40?: Cut; pending?: number }
export const DAY_TYPES: [string, string, string][] = [
  ["STRIKE", "Strike window", "days 1-2 after a washout: the tested buy window"], ["FLUSH", "Washout day", "entries are never taken today"],
  ["RECOVERY", "Recovery", "days 3-10 after a washout"], ["NORMAL", "Normal days", "no washout in the last 10 sessions"], ["ALL", "All days", "every resolved dip buy"],
];
export interface DumbRow { key: string; label: string; n: number; all: number; last: number | null; lo: number | null; hi: number | null; hover: string }
export function ledgerRows(byState: Record<string, StateRowLike> | null | undefined): DumbRow[] {
  return DAY_TYPES.filter(([k]) => byState?.[k]?.all?.n).map(([k, label, tip]) => {
    const r = byState![k]!, a = r.all!, l = r.last40;
    const last = l?.n ? l.meanR ?? null : null;
    return {
      key: k, label, n: a.n!, all: a.meanR ?? 0, last, lo: l?.ci95?.[0] ?? null, hi: l?.ci95?.[1] ?? null,
      hover: `${label} (${tip}). All history: ${a.n} trades, average ${sgn(a.meanR ?? 0, 3)} per ₹1 risked${a.ci95 ? `, likely range ${a.ci95[0]} to ${a.ci95[1]}` : ""}. Last 40: ${l?.n ? `${l.n} trades, average ${sgn(l.meanR ?? 0, 3)}, ${l.winPct ?? "–"}% won${l.ci95 ? `, likely range ${l.ci95[0]} to ${l.ci95[1]}` : ", range needs more trades"}` : "no resolved trades"}${r.pending ? ` · ${r.pending} still open` : ""}`,
    };
  });
}
