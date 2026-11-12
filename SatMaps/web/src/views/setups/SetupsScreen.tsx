/* SETUPS tab (chart-led rebuild, plan: web/audit_20261010/setups/SETUPS_PLAN.md). Data: web/tools/build_setups.py -> /data/setups.json.
   Answers "which setups can I act on tomorrow, and why these". Every setup type is visible in charts (type x theme matrix, type funnel);
   the full list lives only in the "All setups" drawer. Mini charts are OHLC bars (Deepvue style); the stock panel chart is unchanged. */
import { legacyVerdictFace } from "@/lib/finetune";
import { EXPLAIN as READ_EXPLAIN } from "@/components/readings/Readings";
import { useEffect, useMemo, useState, type CSSProperties, type KeyboardEvent, type ReactNode } from "react";
import { useEdge, EdgeStockDrawer, EdgeThemeDrawer } from "../today/edge/EdgeDrawer";
import type { CardHero } from "../today/edge/StockCardHero";
import { EChart, NP } from "@/lib/echart";
import type { Slice } from "@/lib/todaySlice";
import { V_CLS } from "../market/MarketScreen";
import "../today/newsprint_screens.scoped.css";
import "../today/today.css";
import "../ipo/ipo.css";
import "../ep/ep.css";
import "../market/market.css";
import "./setups.css";
import { LeadersByTheme, Mini, type Card, type Score, type LeadRow } from "./focus";
import { edgePlan, useZoomClick } from "./focus";
import { ChartNote, PiNote } from "./advisor";
import type { Bottleneck, SetupEdge } from "@/components/visual/GateFunnelBar";
import { SetupEdgeChart } from "@/components/visual/SetupEdgeChart";
import { SinceOutcome } from "./SinceOutcome";
import { ThemeMatrixView } from "./ThemeMatrixView";
import { useStudies } from "@/lib/chips";

/* setup type -> the lab study that tested the same thing, matched by name. Assumption: tell me if wrong. Types with no entry read "not studied". */
const STUDY_FOR_TYPE: Record<string, string> = { MA_RECLAIM: "WASHOUT_W5A" };
import { GatePillStrip } from "@/components/visual/GatePillStrip";
import { CheckBars, type GateRow } from "./CheckBars";
import type { EdgeBookFile } from "../desk/EdgeBook";
import type { ConvictionFile } from "../desk/Conviction";
import { Band, Block, Coaches, DeskList, DrawerRow, Funnel, Ledger, Triggers, isSmall, moodOfStrip, type V2Cal, type V2MState, type V2Row, type V2Strip } from "./SetupsV2";
import { actionFace, coachRows, funnelSteps, SETUPS_V2_EXPLAIN, type LaneLike } from "./setupsV2Data";
import { StateCard } from "@/components/StateCard";
import { SetupsClean } from "./SetupsClean";
import { HoverTerm } from "@/components/HoverTerm";
import { SetupFunnel, DeskRow, DeskHead, DeskCard, CoachBand, type DeskItem, type Graded, type TeacherRow } from "./EngineBoard";
import { COACHES, coachOf, coachVerdict, deskHeadline, deskVerdictWord, rankBasisWords, SETUPS_EXPLAIN, TEACHER_TYPE, teacherName, triggerSentence, verdictWord, stateSentence, moodWord, moodLabel } from "@/lib/plain";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { Masthead } from "@/components/nav/MastNav";
import { Tc } from "@/theme/theme";
import { PeRowChipsLive, EngineFilterPill } from "@/components/pe/PeLinks";
import { usePeDoc } from "@/components/pe/PeEngine";
import { useEngineFilter } from "@/lib/useEngineFilter";

interface Plan { pivot: number; stop: number; target: number | null; tsrc: string | null; entry: number; state: string | null; pastAdr: number | null; stopPct: number; stopAdr: number | null; rr: number | null; room: number | null; band: string }
interface Stk { s: string; th: string | null; ind: string | null; px: number; adr: number | null; adtv: number; rs: number | null; tp: number | null; leader: boolean; tags: string[]; owner: string | null; plan: Plan | null; bucket: string; why: string[]; score: number | null; cp10: number | null; base: string | null; basePivot: number | null; ep: boolean; ipo: boolean; react: string | null; themeRank: number | null; graded?: Graded | null; backdrop?: { backdrop_sentence?: string | null } | null }
interface Type { k: string; name: string; code: string; group: string; explain: string; evidence: boolean; noisy: boolean; source: string }
interface Cnt { all: number; liquid: number; leader: number; ready: number; almost: number }
interface Cell { w: number; n: number; names: string[] }
interface Since { s: string; t: string; d: string; trig: string; path: number[]; stopped: boolean; now: number }
export interface SetupsData { session: string; verdict: string; cap: number; style: string; styleWords: string; rules: Record<string, number>; types: Type[]; counts: Record<string, Cnt>;
  totals: { names: number; ready: number; almost: number; skip: number; signal: number }; shortlist: string[]; readyAll: string[]; almost: string[]; skip: Record<string, { n: number; names: string[] }>;
  stocks: Record<string, Stk>; candles: Record<string, [string, number, number, number, number][]>; matrix: { theme: string; rank: number; n: number; lead: number; cells: Record<string, Cell>; score: number }[];
  since: { all?: Since[]; rows: Since[]; stats: { n: number; up1: number; stopped: number; avg: number | null }; sessions: number }; backtest: { status: string; note: string }; watch: string[]; focusCap: number; cards: Record<string, Card>; score: Score; leaders: Record<"lol" | "rsnh" | "ready" | "mb", LeadRow[]>;
  gateBottleneck?: Bottleneck | null; setupTypeEdge?: SetupEdge[] | null; regime?: { breadthPct?: number | null } | null;
  deskBoard?: { s: string; setupType: string | null; tier: string; gatesPassed: number; gatesNear: number; alphaRank: number | null; selectionStatus: string | null; status: string | null; light: string | null; px: number; pivot: number | null; stop: number | null; rr: number | null; roomR: number | null; distToTriggerPct: number | null; gates?: { id: string; label: string; value: string; status: "PASS" | "NEAR" | "FAIL" }[] }[] }

const ARTBOARD = 1600;
const act = (f: () => void) => ({ role: "button", tabIndex: 0, onClick: (e: { stopPropagation: () => void }) => { e.stopPropagation(); f(); }, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });
function useZoom() { const c = () => ({ z: 1, h: window.innerHeight }); const [s, set] = useState(c); useEffect(() => { const f = () => set(c()); window.addEventListener("resize", f); return () => window.removeEventListener("resize", f); }, []); return s; }
const f2 = (v: number | null | undefined, n = 2) => (v == null ? "–" : v.toFixed(n));
const STATE_WORD: Record<string, string> = { at: "at the trigger", below: "below the trigger", extended: "just past the trigger", chase: "too far past", wait: "ran away" };
const WHY_WORD: Record<string, string> = { thin: "Too thin (under ₹5 Cr a day)", "not a leader": "Not a leader (noisy type, weak trend or RS)", "stop too wide": "Stop too wide", "already ran": "Already ran past the trigger", "hard to sell": "Hard to sell (T2T / circuit)", "far below trigger": "Far below the trigger" };

import { SK } from "./sketches";
export function Sketch({ k, w = 64, h = 26 }: { k: string; w?: number; h?: number }) {
  const s = SK[k]; if (!s) return null;
  return <svg className="su-sk" width={w} height={h} viewBox="0 0 64 26" aria-hidden="true">{s[1] != null && <line x1="0" x2="64" y1={s[1]} y2={s[1]} stroke={NP.blue} strokeWidth="1.2" strokeDasharray="3 2" />}{s[2] != null && <line x1="0" x2="64" y1={s[2]} y2={s[2]} stroke={NP.pink} strokeWidth="1" strokeDasharray="2 2" />}<polyline points={s[0]} fill="none" stroke={NP.ink} strokeWidth="1.6" /></svg>;
}

/* STOCK CARD (UX stock-card brief): the card opened from a desk row gets the row's own numbers, never a recomputed headline. */
function cardHero(x: DeskItem | undefined): CardHero | undefined {
  if (!x) return undefined;
  const g = x.graded;
  const coachLabel = COACHES.find((c) => c.id === x.coach)?.name ?? "";
  return { score: g?.score_0_100 ?? null, verdict: x.verdict ?? "", rank: x.rank, levels: { px: x.px ?? null, pivot: x.pivot, stop: x.stop }, why: `${coachLabel} ${x.typeName}: ${x.typeVerdict.toLowerCase()}, ${x.state}`, whyHover: `${x.typeName} (${x.group || "no group"}) · ${x.typeVerdict}`, target: x.target, rr: x.rr, backdrop: x.backdrop, parts: g ? { base: g.base, nature: g.nature, readiness: g.readiness, presence: g.presence, presence_state: g.presence_state } : null };
}
type DeskRowX = NonNullable<SetupsData["deskBoard"]>[number] & { graded?: Graded | null; graded_rank?: number | null; backdrop?: { backdrop_sentence?: string | null } | null };

export function SetupsScreen({ onNav }: { onNav: (t: string) => void }) {
  const [D, setD] = useState<SetupsData | null>(null); const [err, setErr] = useState<string | null>(null);
  /* edge book + conviction list (10 Nov 2026, owner decision: the watch list is drawn from setup types with an edge in tonight's market) */
  const [eb, setEb] = useState<EdgeBookFile | null>(null); const [cv, setCv] = useState<ConvictionFile | null>(null);
  useEffect(() => { fetch("/data/edge_book.json").then((r) => (r.ok ? r.json() : null)).then(setEb).catch(() => setEb(null)); fetch("/data/conviction.json").then((r) => (r.ok ? r.json() : null)).then(setCv).catch(() => setCv(null)); }, []);
  const [slice, setSlice] = useState<Slice | null>(null); const edge = useEdge(); const { z, h } = useZoom(); const studies = useStudies();
  const ms = usePeDoc<Record<string, unknown>>("market_state.json");
  const ds = usePeDoc<V2Strip & { lanes?: LaneLike[] | null }>("decision_strip.json"); const cal = usePeDoc<V2Cal>("mood_calendar.json");
  const [small, setSmall] = useState<boolean>(isSmall);
  useEffect(() => { const m = window.matchMedia?.("(max-width: 760px)"); if (!m) return; const f = () => setSmall(m.matches); m.addEventListener?.("change", f); return () => m.removeEventListener?.("change", f); }, []);
  const studyOf = (t: string): { label: string; tip: string } | null => {
    if (studies === undefined) return { label: "loading", tip: "lab_provenance.json loading" };
    const id = STUDY_FOR_TYPE[t]; const s = id ? studies?.find((x) => x.id === id) : undefined;
    return s ? { label: s.verdict_label.toLowerCase(), tip: `${s.name}: ${s.verdict}` } : null;
  };
  const [eng, setEng] = useEngineFilter(); const engT = usePeDoc<unknown>("teachers.json");
  const [sym, setSym] = useState<string | null>(null); const [all, setAll] = useState(false); const [theme, setTheme] = useState<string | null>(null);
  const [drawer, setDrawer] = useState<string | null>(null);
  const [cell, setCell] = useState<{ title: string; names: string[] } | null>(null);
  const [strictOnly, setStrictOnly] = useState(false);
  /* Desk rows expanded into the full card. null = the default: only the first row (rank 1) is open. */
  const [openSet, setOpenSet] = useState<Set<string> | null>(null);
  useEffect(() => { fetch("/data/setups.json").then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); }).then(setD).catch((e: unknown) => setErr(String(e))); }, []);
  useEffect(() => { fetch("/data/today_slice.json").then((r) => r.json()).then(setSlice).catch(() => undefined); }, []);
  useEffect(() => { const k = (e: globalThis.KeyboardEvent) => { if (e.key === "Escape") { setSym(null); setAll(false); setCell(null); setTheme(null); } }; window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k); }, []);
  const rowsBy = useMemo(() => new Map((slice?.rows ?? []).map((r) => [r.s, r])), [slice]);
  const TY = useMemo(() => new Map((D?.types ?? []).map((t) => [t.k, t])), [D]);
  const opts = useMemo(() => (D ? options(D) : null), [D]);
  const zdist = useZoomClick((opts?.dist.series[0]!.data ?? []) as { value: unknown; s: string }[], (d) => setSym(d.s));
  const zrr = useZoomClick((opts?.rr.series[0]!.data ?? []) as { value: unknown; s: string }[], (d) => setSym(d.s));
  if (err) return <div className="sm-root"><div className="sm-empty">Setups data did not load ({err}). Run web/tools/build_setups.py.</div></div>;
  if (!D || !opts) return <div className="sm-root"><div className="sm-empty" aria-busy="true">Loading setups.</div></div>;
  const rootStyle = { minHeight: h, boxSizing: "border-box", maxWidth: ARTBOARD, width: "100%", margin: "0 auto" } as CSSProperties;
  const nm = (k: string | null) => (k ? TY.get(k)?.name ?? k : "signal only");
  const Tag = ({ k }: { k: string }) => <span className={"su-tag" + (TY.get(k)?.evidence ? " is-ev" : "")} title={TY.get(k)?.explain}>{nm(k)}</span>;
  const ph = (n: number, title: string, right?: ReactNode) => <div className="mk-ph"><span className="mk-pn">{n}</span><b>{title}</b><span className="mk-pr">{right}</span></div>;
  const sinceRows = D.since.rows; const sinceTop = [...sinceRows].sort((a, b) => b.now - a.now)[0];
  const sinceMid = sinceRows.length ? [...sinceRows].sort((a, b) => a.now - b.now)[Math.floor(sinceRows.length / 2)]?.now : undefined;
  // Direct kicker for the after-the-trigger chart: one line is one trigger; the top line is one trade (defect c).
  const sinceNote = sinceTop ? `Each line is one trigger, from its trigger day. The top line (${sinceTop.s}, ${sinceTop.now >= 0 ? "+" : ""}${sinceTop.now.toFixed(1)}R) is a single trade, not the typical result; the middle trigger is ${sinceMid == null ? "–" : `${sinceMid >= 0 ? "+" : ""}${sinceMid.toFixed(1)}R`}.` : "Each line is one trigger.";
  const St = D.since.stats;
  const sessLabel = new Date(`${D.session}T00:00:00`).toLocaleDateString("en-GB", { day: "numeric", month: "short" });
  const tiers = D.gateBottleneck?.tiers ?? null;
  const readyN = tiers?.STRICT_READY ?? 0; const deskN = D.deskBoard?.length ?? 0;
  const edgeRows = (D.setupTypeEdge ?? []) as unknown as { setupType: string; status?: string | null; state_used?: string | null }[];
  const edgeByType = new Map(edgeRows.map((r) => [r.setupType, r]));
  const allUntested = edgeRows.every((r) => r.status !== "PROVEN");
  const names = D.totals.names;
  const marketSentence = typeof ms.doc?.backdrop_sentence === "string" ? (ms.doc.backdrop_sentence as string) : null;
  const trendRaw = (ms.doc as { router?: { state?: unknown } } | null)?.router?.state;
  const trend = typeof trendRaw === "string" ? trendRaw : (trendRaw as { value?: string } | undefined)?.value ?? null;
  // Tonight's desk: the graded board (rank by graded score), filtered by the strict toggle. The old gate filter is gone.
  const boardRows = (D.deskBoard ?? []).filter((r) => (strictOnly ? r.tier === "STRICT_READY" : true));
  const effMood = ds.doc?.tonight_mood?.effective_mood ?? ds.doc?.state?.effective_state ?? trend;
  const hasGraded = boardRows.some((r) => !!((r as DeskRowX).graded ?? D.stocks[r.s]?.graded));
  const desk: DeskItem[] = boardRows.map((r) => {
    const row = r as DeskRowX; const st = D.stocks[r.s]; const p = st?.plan ?? null;
    const typeKey = r.setupType ?? st?.owner ?? "";
    const er = edgeByType.get(typeKey);
    return {
      s: r.s, typeName: nm(typeKey), coach: coachOf(typeKey), group: TY.get(typeKey)?.group ?? "", ep: !!st?.ep, ipo: !!st?.ipo,
      typeVerdict: er?.status === "MEASURED" ? verdictWord("UNDER_TEST", er.state_used ?? "pooled") : "Not enough proof in any mood yet",
      graded: (row.graded ?? st?.graded ?? null) as Graded | null, rank: null,
      pivot: p?.pivot ?? null, stop: p?.stop ?? null, stopPct: p?.stopPct ?? null, target: p?.target ?? null, rr: p?.rr ?? null,
      state: STATE_WORD[p?.state ?? ""] ?? "watching the trigger", legacyScore: st?.score ?? null, trend: st?.tp ?? null, rs: st?.rs ?? null, cp10: st?.cp10 ?? null,
      backdrop: row.backdrop?.backdrop_sentence ?? st?.backdrop?.backdrop_sentence ?? null, px: (r as { px?: number | null }).px ?? null, verdict: deskVerdictWord(r.tier, effMood), gates: (r.gates ?? null) as GateRow[] | null,
    };
  });
  const gradedKey = (x: DeskItem) => x.graded?.graded_rank ?? Number.MAX_SAFE_INTEGER;
  desk.sort((a, b) => gradedKey(a) - gradedKey(b)); desk.forEach((x, i) => { x.rank = i + 1; });
  /* v2 face rows: every desk row (no strict filter), graded order, with the row's tier, setup sketch key, mother level and hover. */
  const v2rows: V2Row[] = (D.deskBoard ?? []).map((r) => {
    const st = D.stocks[r.s]; const x = desk.find((d) => d.s === r.s) ?? null; const typeKey = r.setupType ?? st?.owner ?? "";
    const row = r as DeskRowX; const bd = (row.backdrop ?? {}) as Record<string, string | null | undefined>;
    const base: DeskItem = x ?? { s: r.s, typeName: nm(typeKey), coach: coachOf(typeKey), group: TY.get(typeKey)?.group ?? "", ep: !!st?.ep, ipo: !!st?.ipo, typeVerdict: "Not enough proof in any mood yet", graded: (row.graded ?? st?.graded ?? null) as Graded | null, rank: null, pivot: st?.plan?.pivot ?? null, stop: st?.plan?.stop ?? null, stopPct: st?.plan?.stopPct ?? null, target: st?.plan?.target ?? null, rr: st?.plan?.rr ?? null, state: STATE_WORD[st?.plan?.state ?? ""] ?? "watching the trigger", legacyScore: st?.score ?? null, trend: st?.tp ?? null, rs: st?.rs ?? null, cp10: st?.cp10 ?? null, backdrop: bd.backdrop_sentence ?? null, px: r.px ?? null, verdict: deskVerdictWord(r.tier, effMood), gates: (r.gates ?? null) as GateRow[] | null };
    const g = base.graded;
    return { ...base, tier: r.tier, setupKey: typeKey, mother: st?.basePivot ?? null, motherWord: st?.base ?? null,
      hover: `${r.s} · ${nm(typeKey)} (${COACHES.find((c) => c.id === coachOf(typeKey))?.name ?? "no coach"}) · ${base.verdict ?? ""} · ${base.state}\nreport card ${g?.score_0_100 == null ? "–" : Math.round(g.score_0_100)} of 100, rank ${g?.graded_rank ?? "–"} of all report cards · gates ${r.gatesPassed} of 4${r.gatesNear ? `, ${r.gatesNear} near` : ""} · ${r.status ?? ""} · trigger ${r.distToTriggerPct == null ? "–" : `${r.distToTriggerPct}%`} away · room ${r.roomR ?? "–"} risk-units\nfirst sell ₹${st?.plan?.target ?? "–"} (${st?.plan?.tsrc ?? "no source"}) · base ${st?.base ?? "–"}, top ₹${st?.basePivot ?? "–"} · theme ${st?.th ?? "–"}${st?.themeRank ? ` (#${st.themeRank})` : ""}\n${bd.backdrop_sentence ?? ""}` };
  }).sort((a, b) => (a.graded?.graded_rank ?? Number.MAX_SAFE_INTEGER) - (b.graded?.graded_rank ?? Number.MAX_SAFE_INTEGER));
  v2rows.forEach((x, i) => { x.rank = i + 1; });
  const isOpen = (s: string) => (openSet ? openSet.has(s) : desk[0]?.s === s);
  const toggleOpen = (s: string) => { const cur = new Set(desk.filter((x) => isOpen(x.s)).map((x) => x.s)); if (cur.has(s)) cur.delete(s); else cur.add(s); setOpenSet(cur); };
  // The payload's own order (before the graded re-rank) is the old rules' order, shown in the desk title hover.
  const oldOrder = (D.deskBoard ?? []).map((r) => r.s).join(", ");
  // Teacher setups that never reached a card: named, with the fired count from the teacher run.
  const teach = engT.doc as { setups?: { setup_id: string; teacher: string }[]; diagnostics?: Record<string, { fired?: number }> } | null;
  const SIX = ["MANAS_SVRO", "SAKATA_SAN_PO_DELIVERY", "UMANG_RECURSION", "UMANG_SPURT", "DALTON_3TO1_EOD", "CHHIRAG_MOMENTUM_BURST"];
  const teacherRowsFor = (teacher: string): TeacherRow[] => (teach?.setups ?? []).filter((t) => t.teacher === teacher && !TEACHER_TYPE[t.setup_id])
    .map((t) => ({ id: t.setup_id, name: teacherName(t.setup_id), fired: teach?.diagnostics?.[t.setup_id]?.fired ?? null }))
    .filter((r) => SIX.includes(r.id)).sort((a, b) => (b.fired ?? -1) - (a.fired ?? -1));
  const steps = [
    { label: "names", n: names, hover: "Every name in today's setups universe.", total: names },
    { label: "liquid and sane", n: D.gateBottleneck?.cohorts ?? null, hover: "Liquid (at least ₹5 Cr traded a day) with a stop inside the wide band. Assumption: tell me if wrong.", total: names },
    { label: "at the trigger", n: D.totals.ready, hover: "Price is within half a normal day of its buy level and the setup is armed. Still untested.", total: names },
    { label: "ready", n: readyN, hover: "Passes the four hard gates (cap, tight base, volume, room). The path gate is a soft margin, shown but not pass or fail.", total: names },
    { label: "on the desk", n: deskN, hover: "The names in the desk table below, ranked by graded score.", total: names },
  ];
  const card = (x: Stk, big: boolean, rank?: number) => (
    <div key={x.s} className={"su-card" + (big ? " is-big" : "")} {...act(() => setSym(x.s))} title={`${x.s}: ${TY.get(x.owner ?? "")?.explain ?? ""}`}>
      <div className="su-ch">{rank ? <span className="su-rk">{rank}</span> : null}<b>{x.s}</b><Tag k={x.owner!} /><PeRowChipsLive sym={x.s} /><span className="su-sc" title="One score: trend checks 30 · RS rank 25 · theme rank 15 · constructive days 15 · close stop 15">{f2(x.score, 0)}</span></div>
      <Mini c={D.candles[x.s] ?? []} p={x.plan} w={big ? 440 : 262} h={big ? 170 : 104} big={big} />
      <div className="su-why">{x.plan ? <>{STATE_WORD[x.plan.state ?? ""] ?? ""} · stop {f2(x.plan.stopPct, 1)}% ({f2(x.plan.stopAdr, 1)} days) · {x.plan.rr != null ? `${f2(x.plan.rr, 1)}R to target` : "no target"}</> : null}
        {big && <> · trend {x.tp ?? "–"}/8 · RS {x.rs != null ? x.rs.toFixed(0) : "–"} · {x.th ?? "–"}{x.themeRank ? ` (#${x.themeRank})` : ""} · {x.cp10 ?? "–"}/10 constructive days{x.base ? ` · base: ${x.base}` : ""}</>}
        {big ? <><PiNote s={x.s} /><ChartNote s={x.s} /></> : <CheckBars s={x.s} rs={x.rs} />}
        {(() => { const g = TY.get(x.owner ?? "")?.group; const to = g === "event" && x.ep ? "ep" : g === "ipo" ? "ipo" : null; return to ? <span className="su-link" {...act(() => onNav(to))}>{to === "ep" ? "EP tab →" : "IPO tab →"}</span> : null; })()}</div>
    </div>);
  const namesForType = (name: string) => Object.values(D.stocks).filter((x) => TY.get(x.owner ?? "")?.name === name).slice(0, 40).map((x) => x.s);
  /* ?eng=<SETUP_ID>: the list shows the stocks that fired that teacher setup (only those SETUPS also carries) */
  const engTeach = teach?.setups ? (engT.doc as { stocks?: Record<string, { fired?: { setup_id?: string }[] }> } | null)?.stocks ?? null : null;
  const engSyms = eng && engTeach ? Object.entries(engTeach).filter(([, v]) => (v.fired ?? []).some((f) => f.setup_id === eng)).map(([s]) => s) : null;
  const more = engSyms ? engSyms.map((s) => D.stocks[s]).filter((x): x is Stk => !!x) : D.watch.slice(0, 12).map((s) => D.stocks[s]!).filter(Boolean);
  const GROUPS: [string, string][] = [["types", "Setup types and results"], ["where", "Where and how close"], ["lists", "Lists"], ["values", "Read all values"], ["learn", "What these setups mean"]];
  const GROUP_BODY: Record<string, string[]> = { types: ["types", "since", "funnel", "skip"], where: ["matrix", "dist", "rr", "leaders"], lists: ["watch"], values: ["values"], learn: ["learn"] };
  const body: Record<string, ReactNode> = {
    types: <div className="mk-panel mk-wide">{ph(8, "WHICH SETUP TYPES WORK IN THIS MARKET", <>all states (no per-mood data yet) · median 15-session result per trigger · n = triggers seen · ready + near = tonight</>)}
      <SetupEdgeChart rows={D.setupTypeEdge} studyOf={studyOf} onPick={(name) => setCell({ title: name, names: namesForType(name) })} /></div>,
    since: <div className="mk-panel mk-wide" id="su-since">{ph(6, `AFTER THE TRIGGER · LAST ${D.since.sessions} SESSIONS`, <>R = gain per unit of risk · pink = stopped</>)}<SinceOutcome classicNote={sinceNote} rows={D.since.all ?? D.since.rows} total={D.since.all ? D.since.all.length : D.since.stats.n} classic={<EChart height={500} option={opts.since} onEvents={{ click: (p: { seriesName?: string }) => p.seriesName && D.stocks[p.seriesName] && setSym(p.seriesName) }} /> } /></div>,
    leaders: <div className="mk-panel mk-wide">{ph(9, "LEADERS · THE FOUR LISTS BY THEME (MOVED FROM TODAY)", <>dot = a stock by RS · hollow = hard to sell · ink = on the Focus list · click a name or theme</>)}
      <div className="su-lead4">{([["lol", "Leaders of leaders"], ["rsnh", "RS line new high first"], ["ready", "Base ready (within 5% of pivot)"], ["mb", "Momentum bursts (3 sessions)"]] as const).map(([k, t]) =>
        <div key={k}><LeadersByTheme rows={D.leaders[k]} height={330} maxThemes={9} title={`${t} · ${D.leaders[k].length}`} onStock={setSym} onTheme={(th) => setCell({ title: th, names: D.leaders[k].filter((r) => r.th === th).map((r) => r.s) })} /></div>)}</div></div>,
    matrix: <div className="mk-panel mk-wide">{ph(2, "WHERE THE SETUPS ARE · SETUP TYPE × THEME", <>column = theme rank (hover for the name) · cell = share of the theme&rsquo;s weight carrying that setup · click a cell for names</>)}
      <ThemeMatrixView matrix={D.matrix} nm={nm} onPick={(title, names) => setCell({ title, names })} classic={<EChart height={560} option={opts.matrix} onEvents={{ click: (p: { data?: { names?: string[]; t?: string; th?: string } }) => { const d = p.data; if (d?.names?.length) setCell({ title: `${d.t} · ${d.th}`, names: d.names }); } }} /> } /></div>,
    dist: <div className="mk-panel">{ph(3, "HOW CLOSE TO THE TRIGGER", <>normal days (ADR) from the trigger · shaded = buy zone</>)}<div onClick={zdist.onClick} style={{ cursor: "pointer" }}><EChart height={420} option={opts.dist} onReady={zdist.onReady} /></div></div>,
    rr: <div className="mk-panel">{ph(4, "RISK VS ROOM · ARMED + ALMOST", <>right = wide stop · up = more room to the first resistance</>)}<div onClick={zrr.onClick} style={{ cursor: "pointer" }}><EChart height={420} option={opts.rr} onReady={zrr.onReady} /></div></div>,
    funnel: <div className="mk-panel">{ph(5, "EVERY SETUP TYPE · ALL HITS TO ARMED", <>₹5 Cr floor + leader filter tame the noisy ones</>)}<EChart height={500} option={opts.funnel} /></div>,
    skip: <div className="mk-panel">{ph(7, "WHY THE REST WERE SKIPPED", <>click a bar for names</>)}<EChart height={300} option={opts.skip} onEvents={{ click: (p: { name?: string }) => { const k = Object.keys(WHY_WORD).find((w) => WHY_WORD[w] === p.name); if (k && D.skip[k]) setCell({ title: p.name!, names: D.skip[k]!.names }); } }} /></div>,
    watch: <div className="mk-panel mk-wide">{ph(1, `WATCH NEXT (${D.watch.length}) · watch only, nothing here is ready`, <>past picks: {D.score.n} since {D.score.since}, {D.score.triggered} triggered, {D.score.above1r} above +1R, {D.score.stopped} stopped</>)}
      <EngineFilterPill eng={eng} label={eng ? `${eng.split("_").slice(1).join(" ").toLowerCase()} (${engSyms?.length ?? 0} stocks)` : undefined} onClear={() => setEng(null)} /><div className="su-row su-small">{more.map((x) => card(x, false))}</div></div>,
    values: <ValuesDrawer D={D} ds={ds.doc} desk={desk} strictOnly={strictOnly} setStrictOnly={setStrictOnly} isOpen={isOpen} toggleOpen={toggleOpen} setSym={setSym} onNav={onNav}
      rankBasis={rankBasisWords(hasGraded)} oldOrder={oldOrder} coaches={COACHES.map((c) => <CoachBand key={c.id} name={c.name} edge={c.edge} verdict={coachVerdict(edgeRows.filter((r) => c.types.includes(r.setupType)))} onDesk={desk.filter((x) => x.coach === c.id).length} teacherRows={teacherRowsFor(c.teacher)} session={sessLabel} />)}
      funnel={<SetupFunnel steps={steps} sentence={triggerSentence(St.n, St.up1, St.stopped, D.since.sessions)} basis={`Desk as of the ${sessLabel} close. Each step hovers to its rule.`} />} />,
    learn: <section className="su-learn" aria-label="What these setups mean">{([["Theme tailwind", READ_EXPLAIN.tailwind], ["Trend quality", READ_EXPLAIN.tq], ["Coil", READ_EXPLAIN.coil], ["Selling into rallies (warning)", READ_EXPLAIN.kell]] as const).map(([n, e]) => <div key={n} className="su-lc"><div /><div><b>{n}</b><em> reading</em><p>{e}</p></div></div>)}{D.types.map((t) => <div key={t.k} className="su-lc"><Sketch k={t.k} /><div><b>{t.name}</b>{t.evidence ? <em> signal only</em> : null}<p>{t.explain}</p></div></div>)}
      <p className="su-lnote">Ink dashed line = trigger (entry), pink dashed = stop. Signal-only types say something about the stock but carry no trade plan.</p></section>,
  };
  /* computed once, handed to both looks (classic face below, clean look in SetupsClean.tsx), so no number can differ */
  const legacyWords = `Legacy verdict: ${legacyVerdictFace(D.verdict)} (setups.json verdict; the older word is kept here). ${stateSentence(ms.doc)} ${moodWord(trend)} · ${moodLabel(trend)}.`;
  const heroTitle = eb?.desk_check ? `${deskHeadline(readyN, deskN, allUntested)} Ready = the nightly's own list, scored by report card. The watch list (confidence) is drawn from setup types with a tested edge in this market: act from that.` : undefined;
  const heroText = eb?.desk_check ? `${readyN} ready; ${eb.desk_check.with_edge_here} of ${eb.desk_check.total} have an edge. Use watch list.` : deskHeadline(readyN, deskN, allUntested);
  const fSteps = funnelSteps({ names, cohorts: D.gateBottleneck?.cohorts, atTrigger: D.totals.ready, ready: tiers?.STRICT_READY, desk: deskN, almost: D.totals.almost, nearMiss: tiers?.NEAR_MISS_READY ?? null });
  const edgeWord = Object.fromEntries((eb?.desk_check?.rows ?? []).map((r) => [r.s, r.tonight_word]));
  const deskBasis = rankBasisWords(hasGraded).replace("graded score", "report card"), deskBasisHover = `Shadow: the old rules' order, before the report card, is ${oldOrder || "not in the run"}.`;
  const cRows = coachRows(ds.doc?.lanes, moodOfStrip(ds.doc), D.deskBoard ?? [], teach, nm);
  const ledgerSum = (D as unknown as { ledgerSummary?: Parameters<typeof Ledger>[0]["ls"] }).ledgerSummary ?? null;
  const drawerNode = <>
    <DrawerRow items={GROUPS} open={drawer} onToggle={setDrawer} />
    {drawer && <section className="su2-dbody" id="su-drawer" aria-label={GROUPS.find(([k]) => k === drawer)?.[1]}>{(GROUP_BODY[drawer] ?? []).map((k) => <div key={k}>{body[k]}</div>)}{drawer === "lists" && <button type="button" className="su2-dsum" onClick={() => setAll(true)}>▸ All setups ({names})</button>}</section>}
  </>;
  const overlays = <>
      {cell && <div className="np-scrim" onClick={() => setCell(null)}><div className="sm-drawer mm-names" role="dialog" aria-modal="true" aria-label={cell.title} onClick={(e) => e.stopPropagation()}>
        <div className="mm-nh"><h2>{cell.title}</h2><span className="mk-tog" {...act(() => setCell(null))}>CLOSE ✕</span></div>
        <div className="mm-chips">{cell.names.map((s) => <span key={s} className="mm-chip" {...act(() => { setCell(null); setSym(s); })}><b>{s}</b> {D.stocks[s] ? <i>{nm(D.stocks[s]!.owner)}</i> : null}</span>)}</div></div></div>}
      {all && <AllDrawer D={D} nm={nm} TY={TY} onClose={() => setAll(false)} onStock={(s) => { setAll(false); setSym(s); }} />}
      {sym && <div className="np-scrim" onClick={() => setSym(null)}><div className="sm-drawer ed-drawer" style={{ width: "94%" }} role="dialog" aria-modal="true" aria-label={sym} onClick={(e) => e.stopPropagation()}>
        {!edge || !slice ? <div className="sm-empty">Loading…</div> : <EdgeStockDrawer sym={sym} card={cardHero(desk.find((x) => x.s === sym))} plan={edgePlan(D as never, sym)} r={rowsBy.get(sym)} e={edge.stocks[sym]} edge={edge} rowsBy={rowsBy} onClose={() => setSym(null)} onGroup={(n) => { setSym(null); setTheme(n); }} legacy={<div className="sm-empty">The previous panel is on Today.</div>} />}</div></div>}
      {/* CARDS v2: the theme card is one click from the stock card's group line */}
      {theme && edge && slice && (() => { const g = slice.groups.theme.find((x) => x.name === theme); return <div className="np-scrim" onClick={() => setTheme(null)}><div className="sm-drawer ed-drawer" style={{ width: "94%" }} role="dialog" aria-modal="true" aria-label={theme} onClick={(e) => e.stopPropagation()}>
        <EdgeThemeDrawer kind="theme" name={theme} rowWin={g ? { ret: g.win["1D"]?.tw ?? g.win["1D"]?.median ?? null, up: g.win["1D"]?.up ?? 0, n: g.win["1D"]?.n ?? 0, word: "today" } : undefined} t={edge.themes[theme]} edge={edge} rowsBy={rowsBy} members={g?.members ?? []} parents={{ ind: g?.ind ?? undefined, sector: g?.sector ?? undefined }}
          meta={g ? `${g.sector} › ${g.ind} · theme · ${g.count} stocks · ₹${g.turnoverCr ?? "—"} Cr/day` : "theme"} onStock={(s) => { setTheme(null); setSym(s); }} onClose={() => setTheme(null)} legacy={<div className="sm-empty">The previous panel is on Today.</div>} /></div></div>; })()}
  </>;
  /* clean look (12 Nov 2026): the same rows drawn natively in the DESK's language (SetupsClean.tsx); this component stays the classic look */
  if (typeof document !== "undefined" && document.documentElement.dataset.look === "clean") return (
    <div className="satmaps-app dc-root" data-screen="setups-clean" data-look="clean">
      <div className="sm-root"><Masthead current="setups" onNav={onNav} /></div>
      <HonestyLine screen="setups" what="setups forming, by type" doText="check the trigger before you act" />
      <SetupsClean session={D.session} sessLabel={sessLabel} ds={ds.doc} cal={cal.doc} ms={ms.doc as V2MState | null} marketReady={ds.ready && cal.ready && ms.ready} legacy={legacyWords}
        hero={heroText} heroTitle={heroTitle} action={actionFace(D.styleWords)} actionDetail={`setups.json styleWords (style ${D.style}): ${D.styleWords}.`} explain={SETUPS_V2_EXPLAIN}
        steps={fSteps} gates={D.gateBottleneck?.gates ?? null} readyN={readyN} rows={v2rows} stocks={D.stocks} candles={D.candles} basis={deskBasis} basisHover={deskBasisHover} edgeWord={edgeWord} eb={eb} cv={cv}
        coaches={cRows} mood={moodOfStrip(ds.doc)} trig={{ rows: D.since.all ?? D.since.rows, stats: St, sessions: D.since.sessions }} ledger={ledgerSum}
        drawers={<div className="sm-root ip-root ep-root mm-root mk-root su-root sc-legacy">{drawerNode}</div>} onOpen={setSym} onNav={onNav} />
      <div className="sm-root ip-root ep-root mm-root mk-root su-root" style={{ display: "contents" }}>{overlays}</div>
    </div>);
  return (
    <div className="sm-root ip-root ep-root mm-root mk-root su-root su2-root" style={rootStyle}>
      <Masthead current="setups" onNav={onNav} />
      <HonestyLine screen="setups" what="setups forming, by type" doText="check the trigger before you act" />
      <main className="su2" data-screen="setups-v2">
        <Band ds={ds.doc} cal={cal.doc} ms={ms.doc as V2MState | null} small={small} ready={ds.ready && cal.ready && ms.ready}
          legacy={legacyWords} />
        <div className="su2-hero" data-el="S2-HERO-ROW">
          <p className="su2-hero-h" data-el="S2-HERO" title={heroTitle}>{heroText}</p>
          <p className="su2-act" data-el="S2-ACTION"><HoverTerm term="How to buy now" detail={`setups.json styleWords (style ${D.style}): ${D.styleWords}.`}>{actionFace(D.styleWords)}</HoverTerm></p>
        </div>
        <p className="su2-explain coherence-explainer" data-explains="ready report card coach">{SETUPS_V2_EXPLAIN}</p>
        <div className="su2-grid">
          <div className="su2-col">
            <Block n={1} q="Which check stops the most names?" side={`${sessLabel} close`}>
              <Funnel small={small} gates={D.gateBottleneck?.gates ?? null} steps={fSteps} />
            </Block>
            <Block n={2} q="Which names passed every gate?">
              {cv?.focus && cv.focus.length > 0 && (
                <p className="su2-watch" data-el="S2-WATCH" title={`conviction.json: confidence 0-100 from evidence-backed components; drawn only from setup types with an after-cost edge in a ${eb?.regime?.label ?? "?"} market (edge_book.json). ${cv._meta?.note ?? ""}`}>
                  <b>Watch list, edge here:</b>{" "}
                  <span data-chart-label>{cv.focus.map((r) => <button key={r.s} type="button" className="su2-wbtn" onClick={() => setSym(r.s)} title={`${r.setup}: ${r.watch} ${r.wrong}`}>{r.s} {r.score}</button>)}{(cv.bench ?? []).slice(0, 3).map((r) => <button key={r.s} type="button" className="su2-wbtn is-bench" onClick={() => setSym(r.s)} title={`${r.setup}: ${r.watch} ${r.wrong}`}>{r.s} {r.score}</button>)}</span>
                  <span className="su2-wkey" data-chart-label data-explains="1"><i className="su2-edge is-here" /> = edge here <i className="su2-edge is-none" /> = none</span>
                </p>
              )}
              <DeskList edgeWord={edgeWord} small={small} rows={v2rows} stocks={D.stocks} onOpen={setSym} onNav={onNav} basis={deskBasis} basisHover={deskBasisHover} />
            </Block>
          </div>
          <div className="su2-col">
            <Block n={3} q={`Which coach works in ${moodOfStrip(ds.doc) ?? "this"} markets?`}>
              <Coaches rows={cRows} mood={moodOfStrip(ds.doc)} fireDate={sessLabel} />
            </Block>
            <Block n={4} q="What happened after past triggers?">
              <Triggers small={small} rows={D.since.all ?? D.since.rows} stats={St} sessions={D.since.sessions} />
              <Ledger small={small} ls={ledgerSum} mood={moodOfStrip(ds.doc)} />
            </Block>
          </div>
        </div>
        <footer className="su2-foot">
          {drawerNode}
          <div className="sm-footer">Analytics tool &mdash; not investment advice and not research. Not a SEBI-registered investment adviser or research analyst. Levels are computed from end-of-day NSE data; they are observations, not recommendations.</div>
        </footer>
      </main>

      {overlays}
    </div>);
}

/* "Read all values" (v2): the v1 desk table with its strict toggle, the v1 funnel tiles and coach band, every lane string for every mood,
   the paper ledger by day type, the legacy verdict, the backtest status and the past-picks score. Tables live here, never on the face. */
function ValuesDrawer({ D, ds, desk, strictOnly, setStrictOnly, isOpen, toggleOpen, setSym, onNav, rankBasis, oldOrder, coaches, funnel }: {
  D: SetupsData; ds: (V2Strip & { lanes?: LaneLike[] | null }) | null; desk: DeskItem[]; strictOnly: boolean; setStrictOnly: (v: boolean) => void; isOpen: (s: string) => boolean; toggleOpen: (s: string) => void;
  setSym: (s: string) => void; onNav: (t: string) => void; rankBasis: string; oldOrder: string; coaches: ReactNode; funnel: ReactNode;
}) {
  const ls = (D as unknown as { ledgerSummary?: { byState?: Record<string, { all?: { n?: number; meanR?: number; winPct?: number; from?: string; to?: string } }> } }).ledgerSummary;
  return (
    <div className="su2-vals" data-el="S2-VALUES">
      <h3>Tonight&rsquo;s desk, every value ({rankBasis}; old order: {oldOrder || "not in the run"})</h3>
      <span className="su-togs">
        <span className={"su-toggle" + (strictOnly ? " is-on" : "")} {...act(() => setStrictOnly(true))}>Strict: 4 of 4 hard gates</span>
        <span className={"su-toggle" + (!strictOnly ? " is-on" : "")} {...act(() => setStrictOnly(false))}>4 of 4 + one gate near</span>
      </span>
      <div className="su-desk">
        <DeskHead />
        {desk.map((x) => (isOpen(x.s) ? <DeskCard key={x.s} x={x} onOpen={setSym} onNav={onNav} onCollapse={() => toggleOpen(x.s)} /> : <DeskRow key={x.s} x={x} onOpen={setSym} onToggle={() => toggleOpen(x.s)} />))}
      </div>
      <h3>From the names to the desk</h3>{funnel}
      <h3>The four coaches (pooled type counts and fired checks)</h3><div className="su-band">{coaches}</div>
      <h3>Study lanes, every mood (decision_strip.json)</h3>
      <ul>{(ds?.lanes ?? []).map((l) => <li key={l.id}><b>{l.label}</b>: {Object.entries(l.by_mood ?? {}).map(([m, c]) => `${m}: ${c.word ?? ""} · ${c.number ?? ""}`).join(" | ")}</li>)}</ul>
      <h3>Leader dip-buy paper ledger by day type (setups.json ledgerSummary.byState)</h3>
      <ul>{Object.entries(ls?.byState ?? {}).map(([k, v]) => <li key={k}>{k.toLowerCase()}: {v.all?.n ?? 0} trades, mean {v.all?.meanR ?? "–"} risk-units, {v.all?.winPct ?? "–"} in 100 won ({v.all?.from ?? "?"} to {v.all?.to ?? "?"})</li>)}</ul>
      <h3>Other values</h3>
      <ul>
        <li>Legacy verdict: {legacyVerdictFace(D.verdict)} ({D.verdict})</li>
        <li>Almost at the trigger: {D.totals.almost}</li>
        <li>Backtest: {D.backtest.status} · {D.backtest.note}</li>
        <li>Past picks: {D.score.n} since {D.score.since}, {D.score.triggered} triggered, {D.score.above1r} above one risk-unit, {D.score.stopped} stopped</li>
      </ul>
    </div>
  );
}

function AllDrawer({ D, nm, TY, onClose, onStock }: { D: SetupsData; nm: (k: string | null) => string; TY: Map<string, Type>; onClose: () => void; onStock: (s: string) => void }) {
  const [b, setB] = useState("ready"); const order = ["ready", "almost", "skip", "signal"];
  const rows = Object.values(D.stocks).filter((x) => x.bucket === b).sort((a, c) => (c.score ?? -1) - (a.score ?? -1) || c.adtv - a.adtv);
  return <div className="np-scrim" onClick={onClose}><div className="sm-drawer su-all" role="dialog" aria-modal="true" aria-label="All setups" onClick={(e) => e.stopPropagation()}>
    <div className="mm-nh"><h2>All setups · {D.totals.names} names</h2><span className="mk-tog" {...act(onClose)}>CLOSE ✕</span></div>
    <div className="sm-seg" role="group" aria-label="Bucket">{order.map((k) => <span key={k} className={k === b ? "is-selected" : ""} aria-pressed={k === b} {...act(() => setB(k))}>{k} ({Object.values(D.stocks).filter((x) => x.bucket === k).length})</span>)}</div>
    <table className="mm-tbl su-tbl"><thead><tr><th>Stock</th><th>Main setup</th><th>Also</th><th>Score</th><th>Price</th><th>Trigger</th><th>Stop</th><th>Target</th><th>Where</th><th>₹ Cr/day</th><th>Why skipped</th></tr></thead>
      <tbody>{rows.slice(0, 300).map((x) => <tr key={x.s} className="mm-c" {...act(() => onStock(x.s))}><td><b>{x.s}</b></td><td title={TY.get(x.owner ?? "")?.explain}>{nm(x.owner)}</td><td>{x.tags.filter((t) => t !== x.owner).map((t) => <span key={t} title={TY.get(t)?.explain} className="su-also">{TY.get(t)?.code ?? t}</span>)}</td>
        <td>{f2(x.score, 0)}</td><td>{x.px}</td><td>{f2(x.plan?.pivot)}</td><td>{f2(x.plan?.stop)}</td><td>{f2(x.plan?.target)}</td><td>{x.plan ? STATE_WORD[x.plan.state ?? ""] : "–"}</td><td>{x.adtv.toFixed(1)}</td><td>{x.why.join(", ")}</td></tr>)}</tbody></table>
    {rows.length > 300 && <div className="mm-more">first 300 of {rows.length}</div>}</div></div>;
}

/* ---------- ECharts options ---------- */
function options(D: SetupsData) {
  const T = D.types, nmap = new Map(T.map((t) => [t.k, t]));
  const tip = { confine: true, backgroundColor: NP.paper, borderColor: NP.ink, borderWidth: 2, textStyle: { color: NP.ink, fontFamily: NP.mono, fontSize: 11 }, extraCssText: "border-radius:8px;box-shadow:var(--shadow-overlay);white-space:normal;max-width:360px" };
  const wrapExplain = (k: string) => `<b>${nmap.get(k)?.name}</b><br/><span style="font-size:11px">${nmap.get(k)?.explain}</span>`;
  // 2 · matrix
  const M = D.matrix, ty = [...T].reverse();
  const data: { value: [number, number, number]; names: string[]; t: string; th: string; label: { show: boolean; formatter: string } }[] = [];
  M.forEach((m, xi) => ty.forEach((t, yi) => { const c = m.cells[t.k]; if (c) data.push({ value: [xi, yi, c.w], names: c.names, t: t.name, th: m.theme, label: { show: c.w >= 12, formatter: `${c.w}%` } }); }));
  const matrix = { animation: false, tooltip: { ...tip, formatter: (p: { data: (typeof data)[number] }) => `${wrapExplain(T.find((t) => t.name === p.data.t)!.k)}<br/><br/><b>${p.data.th}</b>: ${p.data.value[2]}% of the theme&rsquo;s weight<br/>${p.data.names.join(", ")}` },
    grid: { left: 250, right: 18, top: 56, bottom: 8 },
    xAxis: { type: "category", position: "top", data: M.map((m) => `#${m.rank}`), axisLabel: { interval: 0, fontSize: 11, rotate: 0, margin: 8 }, axisLine: { show: false }, splitArea: { show: false } },
    yAxis: { type: "category", data: ty.map((t) => `${t.name}${t.evidence ? " ◦" : ""}`), axisLabel: { fontSize: 11, color: NP.ink }, axisLine: { show: false }, splitLine: { show: true, lineStyle: { color: NP.rule } } },
    visualMap: { show: false, min: 0, max: 40, inRange: { color: [Tc.skyTint, Tc.sky, NP.blue] } },
    series: [{ type: "heatmap", data, itemStyle: { borderColor: NP.paper, borderWidth: 2 }, label: { fontSize: 11, color: NP.ink, fontWeight: 700 }, labelLayout: { hideOverlap: true }, emphasis: { itemStyle: { borderColor: NP.ink, borderWidth: 2 } } }] };
  // 3 · distance strip
  const pool = [...D.readyAll, ...D.almost].map((s) => D.stocks[s]!).filter((x) => x?.plan?.pastAdr != null && x.adtv >= 5);
  const fams = [...new Set(pool.map((x) => x.owner!))]; const top = new Set([...D.shortlist, ...D.watch.slice(0, 4)]);
  const dist = { animation: false, grid: { left: 250, right: 30, top: 18, bottom: 34 }, tooltip: { ...tip, formatter: (p: { data: { s: string; v: number; t: string } }) => `<b>${p.data.s}</b> · ${nmap.get(p.data.t)?.name}<br/>${p.data.v.toFixed(2)} normal days from the trigger` },
    xAxis: { type: "value", min: -3, max: 1.2, name: "← below the trigger · normal days · past it →", nameLocation: "middle", nameGap: 22, nameTextStyle: { fontSize: 11, color: Tc.muted } },
    yAxis: { type: "category", data: fams.map((k) => nmap.get(k)?.name ?? k), axisLabel: { fontSize: 11 } },
    series: [{ type: "scatter", symbolSize: 9, data: pool.map((x, i) => ({ value: [x.plan!.pastAdr, fams.indexOf(x.owner!)], s: x.s, v: x.plan!.pastAdr, t: x.owner, itemStyle: { color: x.bucket === "ready" ? NP.blue : Tc.card, borderColor: x.bucket === "ready" ? NP.blue : NP.ink, borderWidth: 1.4 },
      label: { show: top.has(x.s), formatter: x.s, position: i % 2 ? "bottom" : "top", fontSize: 11, color: NP.ink, distance: 3, backgroundColor: NP.paper, padding: [1, 3] } })), labelLayout: { hideOverlap: true },
      markArea: { silent: true, itemStyle: { color: Tc.skyTint }, label: { show: false }, data: [[{ xAxis: -0.5 }, { xAxis: 0.5 + (D.verdict === "ATTACK" ? 0.5 : D.verdict === "SELECTIVE" ? 0 : -0.5) }]] },
      markLine: { silent: true, symbol: "none", lineStyle: { color: NP.blue, width: 1.5 }, label: { formatter: "trigger", color: NP.blue, fontSize: 11 }, data: [{ xAxis: 0 }] } }] };
  // 4 · risk vs room
  const rrp = pool.filter((x) => x.plan!.stopAdr != null);
  const rr = { animation: false, grid: { left: 54, right: 24, top: 34, bottom: 38 }, tooltip: { ...tip, formatter: (p: { data: { s: string; t: string; r: number | null; st: number } }) => `<b>${p.data.s}</b> · ${nmap.get(p.data.t)?.name}<br/>stop ${p.data.st.toFixed(1)} normal days wide<br/>${p.data.r == null ? "no resistance overhead" : p.data.r.toFixed(1) + "R to the first resistance"}` },
    xAxis: { type: "value", min: 0, max: 5, name: "stop width · normal days (ADR)", nameLocation: "middle", nameGap: 24, nameTextStyle: { fontSize: 11, color: Tc.muted } },
    yAxis: { type: "value", min: 0, max: 6.5, name: "room · R", nameTextStyle: { fontSize: 11, color: Tc.muted }, axisLabel: { color: NP.ink, formatter: (v: number) => (v > 6 ? "" : String(v)) } },
    series: [{ type: "scatter", data: rrp.map((x) => ({ value: [Math.min(5, x.plan!.stopAdr!), Math.min(6, x.plan!.room ?? 6)], s: x.s, t: x.owner, r: x.plan!.room, st: x.plan!.stopAdr, symbolSize: 5 + Math.sqrt(x.adtv) * 1.6,
      itemStyle: { color: x.bucket === "ready" ? Tc.signal : Tc.g3, borderColor: NP.ink, borderWidth: 0.6 }, label: { show: top.has(x.s), formatter: x.s, position: "right", fontSize: 11, color: NP.ink } })), labelLayout: { hideOverlap: true },
      markArea: { silent: true, data: [[{ xAxis: 0, yAxis: 1.5, itemStyle: { color: Tc.skyTint }, label: { show: true, formatter: "close stop, room to run", position: "insideTopLeft", color: NP.blue, fontSize: 11 } }, { xAxis: 2.5, yAxis: 6 }],
        [{ xAxis: 2.5, yAxis: 0, itemStyle: { color: Tc.downTint }, label: { show: true, formatter: "wide stop, little room", position: "insideBottomRight", color: NP.pink, fontSize: 11 } }, { xAxis: 5, yAxis: 1.5 }]] } }] };
  // 5 · funnel (every type)
  const C = D.counts, ft = [...T].reverse();
  const seg = (name: string, f: (c: Cnt) => number, color: string) => ({ name, type: "bar", stack: "f", barWidth: 13, itemStyle: { color }, data: ft.map((t) => Math.max(0, f(C[t.k]!))) });
  const funnel = { animation: false, legend: { top: 0, left: 0, itemWidth: 12, itemHeight: 10, textStyle: { fontSize: 11 } }, grid: { left: 268, right: 46, top: 28, bottom: 20 },
    tooltip: { ...tip, trigger: "axis", axisPointer: { type: "shadow" }, formatter: (ps: { dataIndex: number }[]) => { const t = ft[ps[0]!.dataIndex]!; const c = C[t.k]!; return `${wrapExplain(t.k)}<br/><br/>${c.all} hits · ${c.liquid} liquid · ${c.leader} liquid leaders · ${c.ready} ready · ${c.almost} almost<br/><i>${t.source}</i>`; } },
    xAxis: { type: "log", min: 1, max: 500, axisLabel: { fontSize: 11 } }, yAxis: { type: "category", data: ft.map((t) => t.name + (t.evidence ? " ◦" : "")), axisLabel: { fontSize: 11, width: 232, overflow: "truncate" } },
    series: [seg("ready", (c) => c.ready, NP.blue), seg("almost", (c) => c.almost, Tc.sky), seg("other liquid leaders", (c) => c.leader - c.ready - c.almost, NP.ink), seg("liquid, not a leader", (c) => c.liquid - c.leader, Tc.g4),
      { ...seg("too thin", (c) => c.all - c.liquid, Tc.g2), label: { show: true, position: "right", fontSize: 11, color: NP.ink, formatter: (p: { dataIndex: number }) => String(C[ft[p.dataIndex]!.k]!.all) } }] };
  // 6 · since the trigger
  const rows = D.since.rows; const winners = new Set([...rows].sort((a, b) => b.now - a.now).filter((r) => r.now >= 0.8).slice(0, 4).map((r) => r.s)); const mx = Math.max(2, ...rows.map((r) => r.path.length));
  const since = { animation: false, grid: { left: 62, right: 156, top: 22, bottom: 30 }, tooltip: { ...tip, trigger: "item", formatter: (p: { seriesName: string; data: number[] }) => { const r = rows.find((x) => x.s === p.seriesName)!; return `<b>${r.s}</b> · ${nmap.get(r.t)?.name}<br/>triggered ${r.trig}, now ${r.now.toFixed(1)}R${r.stopped ? " (stopped)" : ""}`; } },
    xAxis: { type: "category", data: Array.from({ length: mx }, (_, i) => `day ${i}`), boundaryGap: false, axisLabel: { fontSize: 11, interval: 1 } }, yAxis: { type: "value", axisLabel: { formatter: (v: number) => `${v > 0 ? "+" : v < 0 ? "-" : ""}${Math.abs(v).toFixed(1)}R` } },
    series: rows.map((r) => ({ name: r.s, type: "line", step: "end", data: r.path, symbol: "none", lineStyle: { width: r.now >= 1 ? 2.2 : 1.1, color: r.stopped ? NP.pink : r.now >= 1 ? NP.blue : Tc.g4 },
      endLabel: { show: winners.has(r.s), formatter: `${r.s} ${r.now >= 0 ? "+" : ""}${r.now.toFixed(1)}R`, fontSize: 11, color: r.stopped ? NP.pink : r.now >= 1 ? NP.blue : Tc.muted }, labelLayout: { moveOverlap: "shiftY" },
      markLine: r === rows[0] ? { silent: true, symbol: "none", data: [{ yAxis: 0, lineStyle: { color: NP.ink }, label: { show: false } }, { yAxis: -1, lineStyle: { color: NP.pink, type: "dashed" }, label: { show: false } }, { yAxis: 1, lineStyle: { color: NP.blue, type: "dashed" }, label: { formatter: "+1R", position: "insideStartTop", color: NP.blue, fontSize: 11 } }] } : undefined })) };
  // 7 · skip reasons
  const sk = Object.entries(D.skip).sort((a, b) => a[1].n - b[1].n);
  const skip = { animation: false, grid: { left: 300, right: 40, top: 8, bottom: 20 }, tooltip: { ...tip, formatter: (p: { name: string; dataIndex: number }) => `<b>${p.name}</b><br/>${sk[p.dataIndex]![1].n} names, e.g. ${sk[p.dataIndex]![1].names.join(", ")}` },
    xAxis: { type: "value", axisLabel: { fontSize: 11 } }, yAxis: { type: "category", data: sk.map(([k]) => WHY_WORD[k] ?? k), axisLabel: { fontSize: 11 } },
    series: [{ type: "bar", barWidth: 16, data: sk.map(([, v]) => v.n), itemStyle: { color: Tc.g4 }, label: { show: true, position: "insideLeft", color: NP.ink, fontSize: 11, formatter: (p: { dataIndex: number }) => `${sk[p.dataIndex]![1].n} · ${sk[p.dataIndex]![1].names.slice(0, 3).join(", ")}` } }] };
  return { matrix, dist, rr, funnel, since, skip };
}
