/* Aggressive advisor. Same Focus cards as Today and Setups. It does not invent a level or a name.
   Take: Ready, stop inside 1.5 normal days, engine size. Refuse: wider stop, or already sitting on the stop. */
import { useEffect, useState, type KeyboardEvent } from "react";
import { SoftMarginPillarBars } from "@/components/visual/GatePillStrip";
import { useReadings } from "@/components/readings/Readings";
import type { Card, FocusData, SelectionDecision } from "./focus";
import type { GroupReading, StockReading } from "@/components/readings/Readings";
import { ARMED_TIP, FlushLine, shownStatus } from "@/lib/armed";
import "./advisor.css";

export type Nuance = { text: string; tone: "edge" | "trap" };

/** One observation on a plan card. Not a second call. Cites only the card and its readings. */
export function stockNuance(c: Card, rd?: StockReading | null): Nuance | null {
  if (rd?.kell.on && rd.kell.why) return { tone: "trap", text: rd.kell.why };
  if ((c.note || "").toLowerCase().includes("sitting on stop")) return { tone: "trap", text: "The price is already near the stop. Do not place a bid." };
  if (c.stop.cap15 === false) return { tone: "trap", text: `The stop is ${c.stop.adr == null ? "wide" : c.stop.adr.toFixed(1) + " normal days"}. That is past the 1.5-day limit.` };
  const tw = rd?.tailwind;
  if (c.light === "READY" && tw?.seg === 0) return { tone: "trap", text: "The chart is at the trigger. The theme is not rising." };
  if (tw?.why && /capped at 2/.test(tw.why)) return { tone: "edge", text: "The theme is rising. The weak market caps that reading at 2." };
  if ((rd?.tq.seg ?? 0) >= 4 && (rd?.coil.seg ?? 0) <= 1) return { tone: "edge", text: "The stock keeps its trend. It is not in a tight rest." };
  if (c.note) return { tone: "trap", text: c.note };
  if ((tw?.seg ?? 0) >= 4 && tw?.why) return { tone: "edge", text: tw.why };
  return null;
}

/** One observation on a theme or industry card. Names a tight-stop member, or the group's own trend. */
export function groupNuance(g: GroupReading | null | undefined, members: string[], cards?: Record<string, Card>): Nuance | null {
  const tight = cards ? members.filter((s) => { const c = cards[s]; return c && c.light === "READY" && c.stop.cap15 !== false && !(c.note || "").toLowerCase().includes("sitting on stop"); }) : [];
  if (g?.seg === 0 && g.why) return { tone: "trap", text: g.why };
  if (tight.length && g && (g.seg ?? 0) <= 1) return { tone: "trap", text: `${tight.slice(0, 3).join(", ")} ${tight.length === 1 ? "has" : "have"} a tight stop. This group is not rising.` };
  if (tight.length && (g?.seg ?? 0) >= 3) return { tone: "edge", text: `${tight.slice(0, 3).join(", ")} ${tight.length === 1 ? "has" : "have"} a tight stop. This group still holds its trend.` };
  if (g?.why && /capped at 2/.test(g.why)) return { tone: "edge", text: "This group is rising. The weak market caps that reading at 2." };
  if ((g?.seg ?? 0) >= 4 && g?.why && !tight.length) return { tone: "edge", text: "This group holds its trend. It has no tight-stop plan tonight." };
  return g?.why && (g.seg ?? 0) >= 3 ? { tone: "edge", text: g.why } : null;
}

export function AdvisorNote({ n, label = "Rule observation" }: { n: Nuance | null; label?: string }) {
  if (!n) return null;
  return <p className={"adv-note is-" + n.tone} title={n.text}><b>{label}</b><span>{n.text}</span></p>;
}

export function PiNote({ s }: { s: string }) {
  const text = useAdvisorNotes()[s];
  if (!text) return null;
  const trap = /trap|stop|weak|not |do not|wide|dry|below|falling/i.test(text);
  return <AdvisorNote label="Legacy Pi note" n={{ tone: trap ? "trap" : "edge", text }} />;
}

type SharedAnalysisRecord = {
  summary: string; thesis: string; supportingEvidence: string[]; conflicts: string[];
  missingConfirmations: string[]; nextChecks: string[]; timeframes: Record<string, string>;
  provenance: { inputMode: "metric-only" | "chart-reviewed"; evidenceRefs: string[]; timeframes: string[]; chartEvidence: { id: string; timeframe: string; providerLabel?: string; coverageNote?: string; reviewed?: boolean }[]; model: string; runner: string; session: string; generatedAt: string; inputId: string };
};
type SharedAnalysisFile = { schemaVersion: string; status: string; session: string | null; reason?: string; stocks: Record<string, SharedAnalysisRecord>; themes: Record<string, SharedAnalysisRecord> };
let sharedAnalysisCache: Promise<SharedAnalysisFile | null> | null = null;
function useSharedAnalysis(session: string) {
  const [file, setFile] = useState<SharedAnalysisFile | null>(null);
  useEffect(() => {
    sharedAnalysisCache ??= fetch("/data/advisor_analysis.json").then((r) => r.ok ? r.json() : null)
      .then((d) => d?.schemaVersion === "satmaps-advisor-analysis-1" ? d as SharedAnalysisFile : null).catch(() => null);
    let live = true; sharedAnalysisCache.then((d) => live && setFile(d)); return () => { live = false; };
  }, []);
  if (!file) return { file, state: "loading", reason: "Loading advisor report…" };
  if (!session) return { file, state: "loading", reason: "Waiting for the current data session." };
  if (file.session !== session) return { file, state: "stale", reason: `Report session ${file.session ?? "unknown"} does not match current session ${session}.` };
  const state = file.status === "ready" ? "ready" : file.status;
  return { file, state, reason: file.reason ?? (state === "pending" ? "No structured model response imported for this input yet." : "Analysis is not ready for this session.") };
}
function SharedAnalysisCard({ session, record, state, reason, label }: { session: string; record?: SharedAnalysisRecord; state: string; reason: string; label: string }) {
  const mode = record?.provenance.inputMode;
  return <details className="shared-ai-analysis">
    <summary><b>AI analysis</b><span>{record?.summary ?? (state === "pending" ? `Pending for ${session}` : state === "ready" ? `No analysis returned for ${label}` : state === "stale" ? `Stale report · current session ${session}` : `Unavailable · ${session}`)}</span></summary>
    {record ? <div className="shared-ai-body">
      <p><b>Thesis</b> {record.thesis}</p>
      {record.supportingEvidence.length > 0 && <p><b>Evidence</b> {record.supportingEvidence.join(" · ")}</p>}
      {record.conflicts.length > 0 && <p><b>Conflicts</b> {record.conflicts.join(" · ")}</p>}
      {record.missingConfirmations.length > 0 && <p><b>Missing</b> {record.missingConfirmations.join(" · ")}</p>}
      {record.nextChecks.length > 0 && <p><b>Next checks</b> {record.nextChecks.join(" · ")}</p>}
      {Object.entries(record.timeframes).map(([tf, text]) => <p key={tf}><b>{tf}</b> {text}</p>)}
      {record.provenance.chartEvidence.map((e) => <p key={e.id}><b>{e.timeframe} image · {e.reviewed ? "reviewed" : "available, not cited"}</b> · {e.providerLabel ?? "source unspecified"}{e.coverageNote ? ` · ${e.coverageNote}` : ""}</p>)}
      <small>{mode === "chart-reviewed" ? `Chart reviewed: ${record.provenance.timeframes.join(", ") || "no timeframe stated"}` : "Metrics only · no chart images reviewed"} · {record.provenance.model} via {record.provenance.runner} · {record.provenance.generatedAt} · refs {record.provenance.evidenceRefs.join(", ")}</small>
    </div> : <div className="shared-ai-body"><p>{reason || `${state} · ${session}`}</p></div>}
  </details>;
}
/* hideWhenPending: the stock drawer draws nothing while there is no analysis to show (loading / pending / stale / unavailable): an empty "AI analysis Pending" bar is noise (audit 2026-10-28, drawer kills). SETUPS keeps the bar. */
export function SharedAnalysisStock({ session, symbol, hideWhenPending }: { session: string; symbol: string; hideWhenPending?: boolean }) {
  const { file, state, reason } = useSharedAnalysis(session);
  if (hideWhenPending && !(state === "ready" && file?.stocks?.[symbol])) return null;
  return <SharedAnalysisCard session={session} record={state === "ready" ? file?.stocks?.[symbol] : undefined} state={state} reason={reason} label={symbol} />;
}
export function SharedAnalysisTheme({ session, kind, name }: { session: string; kind: "theme" | "industry"; name: string }) {
  const { file, state, reason } = useSharedAnalysis(session);
  return <SharedAnalysisCard session={session} record={state === "ready" ? file?.themes?.[`${kind}:${name}`] : undefined} state={state} reason={reason} label={name} />;
}

let chartCache: Promise<Record<string, string>> | null = null;
export function useChartNotes() {
  const [n, setN] = useState<Record<string, string>>({});
  useEffect(() => {
    chartCache ??= fetch("/data/chart_review.json").then((r) => (r.ok ? r.json() : null)).then((d) => (d?.notes && typeof d.notes === "object" ? d.notes : {})).catch(() => ({}));
    let live = true; chartCache.then((v) => live && setN(v)); return () => { live = false; };
  }, []);
  return n;
}

type DeskFacts = {
  leaders: Record<string, { vcp: { depths: number[]; contracting: boolean; dry: number | null; tight: boolean; tightN: number; ready: boolean; baseDays: number | null; dist: number } | null; fromHi: number; fromLo: number; cp10: number; tp: number; mb: { ago: number; ch: number } | null }>;
  edge: Record<string, { nA?: number; nD?: number; ind: { chop: number | null; chop20: number | null; dcr10: number; dcr: number; deliv: number | null; rvol20: number | null; ti: number | null; tiRising: boolean; vscore: number | null } }>;
  owner: Record<string, { owner: string | null; tags: string[]; react: string | null; status: string | null }>;
};
let factCache: Promise<DeskFacts> | null = null;
function useFacts(): DeskFacts | null {
  const [d, setD] = useState<DeskFacts | null>(null);
  useEffect(() => {
    factCache ??= Promise.all([
      fetch("/data/leaders.json").then((r) => r.json()),
      fetch("/data/edge.json").then((r) => r.json()),
      fetch("/data/setups.json").then((r) => r.json()),
    ]).then(([L, E, S]) => ({
      leaders: L.stocks ?? {},
      edge: E.stocks ?? {},
      owner: Object.fromEntries(Object.entries(S.stocks ?? {}).map(([s, x]) => [s, { owner: (x as { owner?: string }).owner ?? null, tags: (x as { tags?: string[] }).tags ?? [], react: (x as { react?: string }).react ?? null, status: (x as { status?: string }).status ?? null }])),
    })).catch(() => ({ leaders: {}, edge: {}, owner: {} }));
    let live = true; factCache.then((v) => live && setD(v)); return () => { live = false; };
  }, []);
  return d;
}

export function chartBrief(s: string, f: DeskFacts): string | null {
  const L = f.leaders[s]; const ind = f.edge[s]?.ind; const o = f.owner[s];
  if (!L && !ind) return null;
  const bits: string[] = [];
  if (ind?.chop != null && ind.chop20 != null) {
    const path = ind.chop20 > ind.chop + 0.4 ? "choppier than its own usual path" : ind.chop20 < ind.chop - 0.4 ? "straighter than its own usual path" : "about as choppy as its own usual path";
    const close = ind.dcr10 >= 0.6 ? "Closes sit near the highs." : ind.dcr10 <= 0.4 ? "Closes sit near the lows." : "Closes sit in the middle of the bars.";
    bits.push(`The path is ${path}. ${close}`);
  }
  if (o?.owner === "MA_PULLBACK" || o?.owner === "MA_RECLAIM") bits.push(o.owner === "MA_PULLBACK" ? "The plan is a pullback to the 10-day or 20-day line, not a fresh breakout." : "The plan is a reclaim of a moving average after a dip.");
  const v = L?.vcp;
  if (v && v.depths.length) {
    const shape = v.depths.map((d) => `${d.toFixed(0)}%`).join(" then ");
    bits.push(`The base is ${v.baseDays ?? "several"} sessions, with pullbacks of ${shape}. ${v.contracting ? "Each pullback is smaller, so the VCP shape is present." : "The pullbacks do not shrink, so this is not a VCP."} ${v.tight ? `Closes are tight for ${v.tightN} days.` : `Closes are not tight yet (${v.tightN} tight days).`} Volume is ${v.dry == null ? "not compared" : v.dry <= 0.85 ? "drying up" : `${v.dry.toFixed(1)} times the earlier base, so it has not dried up`}.`);
  } else bits.push("No contraction base is measured, so no VCP is claimed.");
  bits.push(o?.tags?.includes("HTF") ? "A high-tight flag is tagged. Buy only above the flag high." : "No high-tight flag is tagged.");
  if (L) bits.push(L.fromHi <= 8 ? `Price is ${L.fromHi.toFixed(0)}% under the high. This is not a reversal off the low.` : `Price is ${L.fromHi.toFixed(0)}% under the high and ${L.fromLo.toFixed(0)}% off the low.`);
  if (L?.mb) bits.push(`A burst of ${L.mb.ch.toFixed(0)}% printed ${L.mb.ago} sessions ago. That is a thrust, not a quiet reversal.`);
  return bits.join(" ");
}

export function moneyBrief(s: string, f: DeskFacts): string | null {
  const L = f.leaders[s]; const e = f.edge[s]; const ind = e?.ind; const o = f.owner[s];
  if (!ind && !L) return null;
  const deliv = ind?.deliv;
  const held = deliv == null ? "Delivery is not read." : deliv >= 60 ? `Buyers took delivery of ${deliv.toFixed(0)}% of the volume. That is the daily sign of stock moving into stronger hands.` : `Only ${deliv.toFixed(0)}% of the volume was delivered. Big buyers are not taking the stock home.`;
  const closes = ind ? (ind.dcr10 >= 0.6 ? "Closes finish near the highs, so the bid is lasting through the day." : ind.dcr10 <= 0.4 ? "Closes finish near the lows, so sellers are winning the day." : "Closes finish mid-bar, so neither side is in control into the close.") : "";
  const surges = e && (e.nA != null || e.nD != null) ? `In the last 40 sessions there were ${e.nA ?? 0} strong-close surges and ${e.nD ?? 0} weak-close surges. ${ (e.nA ?? 0) > (e.nD ?? 0) ? "Strong closes outnumber weak ones." : "Weak closes are not outnumbered. Accumulation is not confirmed."}` : "Surge history is not on this card.";
  const quiet = L ? `${L.cp10} of the last 10 days were constructive, meaning up on controlled range.` : "";
  const vol = ind?.vscore != null ? `The volume score is ${ind.vscore.toFixed(0)}. ${ind.rvol20 != null ? `Today's volume is ${ind.rvol20.toFixed(1)} times the 20-day usual.` : ""}` : "";
  const side = o?.react === "A" ? "The last reactor close was strong." : o?.react === "D" ? "The last reactor close was weak." : "";
  return [held, closes, surges, quiet, vol, side, "No bid-ask book is read. These are the daily stand-ins for smart money."].filter(Boolean).join(" ");
}

export type BarfiRow = { verdict: string; why: string; input?: string; structure?: string; liquidity?: string; poi?: string; premium?: string; setup?: string; next?: string; vcpLike?: boolean; context?: string; frames?: Record<string, string>; hourHigh?: number | null; hourLow?: number | null };
let barfiCache: Promise<Record<string, BarfiRow>> | null = null;
export function useBarfi() {
  const [n, setN] = useState<Record<string, BarfiRow>>({});
  useEffect(() => {
    barfiCache ??= fetch("/data/barfi_15m.json").then((r) => (r.ok ? r.json() : null)).then((d) => (d?.names && typeof d.names === "object" ? d.names : {})).catch(() => ({}));
    let live = true; barfiCache.then((v) => live && setN(v)); return () => { live = false; };
  }, []);
  return n;
}

function mark(ok: boolean | null, label: string, tip: string) {
  return <span className="rd-seg" title={tip}><span className="rd-seg-l">{label}</span><span className="rd-seg-b"><i className={ok == null ? "na" : ok ? "on" : ""} /></span></span>;
}

/** One visual tape. The sentences stay on hover, matching the Theme / Trend / Coil strip. */
export function AdvTape({ s, c }: { s: string; c?: Card }) {
  const row = useBarfi()[s];
  const tf = useTf()[s];
  const call = c ? deskCall(c, useFacts(), tf) : null;
  const frames = row?.frames ?? tf?.tf;
  const tone = (v?: string) => !v ? "na" : /higher highs/.test(v) ? "on" : /NOT VISIBLE|not measured|not enough/.test(v) ? "na" : "";
  const word = call?.call === "take" ? "Take" : call?.call === "refuse" || row?.verdict === "NO TRADE" ? "No" : "Wait";
  const tip = [row?.context, row?.why, row?.structure, row?.liquidity, row?.next, call?.text].filter(Boolean).join("\n\n");
  return <div className="adv-tape" title={tip}>
    <b className={"adv-pill is-" + word.toLowerCase()} title={word === "Take" ? ARMED_TIP : undefined}>{word === "Take" ? "Armed" : word}</b>
    {frames && (["1W", "1D", "1H", "15m"] as const).map((k) => <span key={k} className="rd-seg" title={frames[k]}><span className="rd-seg-l">{k}</span><span className="rd-seg-b"><i className={tone(frames[k])} /></span></span>)}
    {mark(row?.vcpLike ?? null, "Coil", row?.setup ?? "15-minute contraction")}
    {mark(null, "Break", "A body close through the last swing high is not computed.")}
    {mark(call?.call === "take" ? true : call?.call === "refuse" ? false : null, "Bid", call?.text ?? row?.why ?? "not computed")}
  </div>;
}

export function BarfiPanel({ s }: { s: string }) {
  const row = useBarfi()[s];
  if (!row) return null;
  const yes = row.vcpLike ? "Yes" : "No";
  const up = (v?: string) => /higher highs/.test(v || "");
  const frames = row.frames ?? {};
  return <section className="barfi-board" aria-label="15-minute chart read">
    {(["1W", "1D", "1H", "15m"] as const).map((k) => <div key={k} className={"barfi-cell " + (up(frames[k]) ? "is-up" : frames[k] === "compression" || row.vcpLike && k === "15m" ? "is-tight" : "is-mix")} title={frames[k]}>
      <b>{k}</b><i />{up(frames[k]) ? "up" : k === "15m" && row.vcpLike ? "tight" : "mixed"}
    </div>)}
    <div className={"barfi-cell " + (yes === "Yes" ? "is-tight" : "is-mix")}><b>Coil</b><i />{yes}</div>
    <div className="barfi-cell is-mix" title="Breakout confirmation not computed on 15m feed"><b>Break</b><i />not computed</div>
    <div className="barfi-cell is-mix" title="Bid execution not computed on 15m feed"><b>Bid</b><i />not computed</div>
  </section>;
}

export function BookNote({ s }: { s: string }) {
  const [text, setText] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    fetch(`http://127.0.0.1:8790/v1/depth?symbol=${encodeURIComponent(s)}`)
      .then((r) => r.json())
      .then((d) => {
        if (!live) return;
        if (d.s !== "ok") { setText("The live book did not load."); return; }
        if (d.closed) { setText("The 5-level book is closed or empty. It is not a reason to bid."); return; }
        const lean = d.bid > d.ask * 1.5 ? "The visible book leans to the bid." : d.ask > d.bid * 1.5 ? "The visible book leans to the ask." : "The visible book is balanced.";
        setText(`5 levels. Bid quantity ${d.bid}. Ask quantity ${d.ask}. ${lean}${d.spread != null ? ` Spread ${d.spread}.` : ""} This is the live book, not a historical proof. It does not override Wait.`);
      })
      .catch(() => live && setText("The live book did not load."));
    return () => { live = false; };
  }, [s]);
  if (!text) return null;
  return <p className="adv-note is-book" title={text}><b>Book</b><span>{text}</span></p>;
}

export function ChartNote({ s }: { s: string }) {
  const facts = useFacts();
  const saved = useChartNotes()[s];
  const chart = (facts && chartBrief(s, facts)) || saved;
  const money = facts && moneyBrief(s, facts);
  if (!chart && !money) return null;
  return <>
    {chart && <p className="adv-note is-chart" title={chart}><b>Chart</b><span>{chart}</span></p>}
    {money && <p className="adv-note is-money" title={money}><b>Money</b><span>{money}</span></p>}
  </>;
}

export function SpecialistNote({ kind, text }: { kind: "EP" | "IPO"; text: string }) {
  return <p className={"adv-note is-" + kind.toLowerCase()} title={text}><b>{kind}</b><span>{text}</span></p>;
}

export function epLine(e: { state: string; delayed: boolean; actionable: boolean }): string {
  if (e.state === "Broken") return "Do not buy. The close is under the event low. The event is off.";
  if (e.delayed && e.actionable) return "Do not buy the next open. Wait for the pullback to rest, then buy only back through the event high.";
  if (e.state === "Holding" && e.actionable) return "A buy can still be open. Buy only while the close is within 1 normal day of the event close. The event low is the stop.";
  if (e.state === "Holding") return "Do not chase. It is holding, but it is no longer in the buy window.";
  return "Do not buy yet. It pulled back. Wait until it holds above the 70% line.";
}

export function ipoLine(x: { kind: string; v: string; why: string }): string {
  if (x.kind !== "ipo") return "Do not use the IPO rules. This is not a real IPO.";
  if (x.v === "EDGE") return "Bid only at the buy point. Do not chase above it. " + x.why;
  if (x.v === "NO EDGE") return "Do not bid. The IPO specialist finds no edge. " + x.why;
  return "Do not bid yet. Wait for the buy point. " + x.why;
}

export function actionOf(c: Card): { call: "take" | "refuse"; text: string } {
  if (shownStatus(c.selection?.status, c.softMargin) !== "READY" || c.selection?.eligible !== true) {
    const reasons = c.selection?.reasons?.slice(0, 3).join("; ") || "the shared current-session decision is unavailable";
    return { call: "refuse", text: `Do not place a bid. Shared selection is ${c.selection?.status ?? "UNKNOWN"}: ${reasons}.` };
  }
  const onStop = (c.note || "").toLowerCase().includes("sitting on stop");
  const wide = c.stop.cap15 === false || (c.stop.adr != null && c.stop.adr > 1.5);
  if (onStop) return { call: "refuse", text: "Do not place a bid. The price is already on the stop. Wait for a new plan." };
  if (wide) return { call: "refuse", text: `Do not place a bid. The stop is ${c.stop.adr == null ? "wide" : c.stop.adr.toFixed(1) + " normal days"}, past the 1.5-day cap. Do not move the stop.` };
  if (c.light !== "READY") return { call: "refuse", text: `Do not place a bid tonight. The plan is ${c.status}. Wait until the price reaches the trigger.` };
  return { call: "take", text: `${c.entry} If the price trades the stop, sell. The size is ${c.size.shares} shares. This is a proposal, not an order.` };
}

export function confirmed(s: string, f: DeskFacts | null): boolean {
  if (!f) return false;
  const v = f.leaders[s]?.vcp;
  const e = f.edge[s];
  const ind = e?.ind;
  const dry = v?.dry != null && v.dry <= 0.85;
  const tight = !!v?.tight;
  const accum = (e?.nA ?? 0) > (e?.nD ?? 0) && (e?.nA ?? 0) >= 1;
  const held = (ind?.deliv ?? 0) >= 60 && (ind?.dcr10 ?? 0) >= 0.6;
  return dry || tight || accum || held;
}

export type TfRow = { verdict: string; why: string; tf: Record<string, string>; structure: string; liquidity: string; poi: string; premium: string; next: string[] };
let tfCache: Promise<Record<string, TfRow>> | null = null;
export function useTf() {
  const [n, setN] = useState<Record<string, TfRow>>({});
  useEffect(() => {
    tfCache ??= fetch("/data/tf_read.json").then((r) => (r.ok ? r.json() : null)).then((d) => (d?.names && typeof d.names === "object" ? d.names : {})).catch(() => ({}));
    let live = true; tfCache.then((v) => live && setN(v)); return () => { live = false; };
  }, []);
  return n;
}

export function deskCall(c: Card, f: DeskFacts | null, tf?: TfRow | null): { call: "take" | "refuse" | "wait"; text: string } {
  if (shownStatus(c.selection?.status, c.softMargin) !== "READY" || c.selection?.eligible !== true) return actionOf(c);
  if (tf?.verdict === "NO TRADE") return { call: "refuse", text: tf.why };
  if (tf?.verdict === "WAIT" || tf?.verdict === "INSUFFICIENT CHART DATA") return { call: "wait", text: tf.why };
  if (tf?.verdict === "CONDITIONAL LONG") return { call: "wait", text: tf.why + " This is conditional, not a strong long." };
  const engine = actionOf(c);
  if (engine.call === "refuse") return engine;
  if (!confirmed(c.s, f)) return { call: "wait", text: "Wait. The price can be at the trigger, but the entry is not confirmed. Do not chase." };
  return engine;
}

export function TfPanel({ s }: { s: string }) {
  const row = useTf()[s];
  if (!row) return null;
  return <section className={"tf is-" + row.verdict.toLowerCase().replace(/\s+/g, "-")} aria-label="Timeframe read">
    <header><b>{row.verdict}</b><span>1W {row.tf["1W"]} · 1D {row.tf["1D"]} · 4H, 1H, 15m not visible</span></header>
    <p>{row.why}</p>
    <p>{row.structure}</p>
    <p>{row.liquidity} {row.premium}.</p>
    <p>{row.poi}</p>
    <p>{row.next.join(" ")}</p>
  </section>;
}

export function ActionNote({ c }: { c: Card }) {
  const a = deskCall(c, useFacts(), useTf()[c.s]);
  const word = a.call === "take" ? "Do this" : a.call === "wait" ? "Wait" : "Do not bid";
  return <p className={"adv-act is-" + a.call} title={a.text}><b>{word}</b><span>{a.text}</span></p>;
}

let noteCache: Promise<Record<string, string>> | null = null;
export function useAdvisorNotes() {
  const [n, setN] = useState<Record<string, string>>({});
  useEffect(() => {
    noteCache ??= fetch("/data/advisor.json").then((r) => (r.ok ? r.json() : null)).then((d) => (d?.notes && typeof d.notes === "object" ? d.notes : {})).catch(() => ({}));
    let live = true; noteCache.then((v) => live && setN(v)); return () => { live = false; };
  }, []);
  return n;
}

export function AdvisorGroup({ name, kind, session, members, cards, selections }: { name: string; kind: "theme" | "industry"; session: string; members: string[]; cards?: Record<string, Card>; selections?: Record<string, { selection?: SelectionDecision } | undefined> }) {
  const RD = useReadings();
  const pi = useAdvisorNotes();
  const g = RD?.groups[kind]?.[name];
  const base = groupNuance(g, members, cards);
  const named = members.map((s) => {
    const decision = selections?.[s]?.selection;
    return pi[s] && decision?.status === "READY" && decision.eligible === true ? `${s}: ${pi[s]}` : null;
  }).filter(Boolean).slice(0, 2).join(" ");
  const text = named || base?.text;
  return <><AdvisorNote label={named ? "Legacy Pi note" : "Rule observation"} n={text ? { tone: base?.tone ?? "edge", text } : null} />
    <SharedAnalysisTheme session={session} kind={kind} name={name} /></>;
}

export type AdvCall = "take" | "refuse" | "wait";
export function advise(c: Card, f: DeskFacts | null = null, tf?: TfRow | null): { call: AdvCall; why: string } {
  const a = deskCall(c, f, tf);
  return { call: a.call, why: a.text };
}

const act = (f: () => void) => ({ role: "button" as const, tabIndex: 0, onClick: f, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });
const rs = (n: number) => `₹${n.toLocaleString("en-IN")}`;

const ARCHETYPES: [string, string, string[]][] = [
  ["EP_DAY1", "EP day 1", ["EP_EVENT", "UNVERIFIED"]],
  ["DELAYED_EP", "Delayed EP", ["EP_DELAYED", "EP_AHEAD"]],
  ["IPO_BASE", "IPO base", ["IPO_BREAKOUT", "IPO_SETUP"]],
  ["PULLBACK_RECLAIM", "Pullback reclaim", ["MA_PULLBACK", "MA_RECLAIM", "UNDERCUT_RALLY", "HVC_RECLAIM"]],
  ["VCP_BREAKOUT", "VCP breakout", ["SQUEEZE", "FLAT_BASE_CHEAT", "BASE_ON_BASE", "AVWAP_PP", "HTF"]],
];

export function Advisor({ D, onOpen, wide }: { D: FocusData; onOpen: (s: string) => void; wide?: boolean }) {
  const facts = useFacts();
  const tf = useTf();
  const [arch, setArch] = useState<string | null>(null);
  const pool = D.shortlist.length ? D.shortlist : (D.deskBoard ?? []).map((r) => r.s);
  const types = arch ? ARCHETYPES.find(([k]) => k === arch)?.[2] ?? [] : null;
  const rows = pool.map((s) => D.cards[s]).filter((c): c is Card => !!c)
    .filter((c) => !types || types.includes(c.type))
    .map((c) => ({ c, ...advise(c, facts, tf[c.s]) })).slice(0, 4);
  const takes = rows.filter((r) => r.call === "take");
  const risk = takes.reduce((a, r) => a + r.c.size.loss, 0);
  const lead = rows[0]?.c;
  const held = D.watch.filter((s) => (D.cards[s]?.note || "").toLowerCase().includes("sitting on stop"));
  return (
    <section className={"adv" + (wide ? " is-wide" : "")} aria-label="Advisor">
      <header className="adv-h">
        <b>Advisor</b>
        <span className="adv-stamp">Soft margin</span>
        <span className="adv-ver">{D.verdict}</span>
      </header>
      <div className="adv-arch" role="group" aria-label="Setup archetype">
        {ARCHETYPES.map(([k, label]) => <button key={k} type="button" aria-pressed={arch === k}
          className={"adv-tab" + (arch === k ? " is-on" : "")} onClick={() => setArch(arch === k ? null : k)}>{label}</button>)}
      </div>
      <FlushLine />
      {lead && <>
        <SoftMarginPillarBars sm={lead.softMargin} compact />
        <p className="ste-line">{lead.softMargin?.gatesPassed ?? 0} of 4 hard gates pass for {lead.s}. The call is {rows[0]!.call === "take" ? "armed, untested" : rows[0]!.call}.</p>
      </>}
      <ul className="adv-list">
        {rows.map((r) => (
          <li key={r.c.s} className={"adv-row is-" + r.call} {...act(() => onOpen(r.c.s))} title={`${r.c.s}: ${r.why}`}>
            <span className="adv-call" title={r.call === "take" ? ARMED_TIP : undefined}>{r.call === "take" ? "Armed" : r.call === "wait" ? "Wait" : "Refuse"}</span>
            <b>{r.c.s}</b>
            <span className="adv-why" title="hard gates passed, of 4">{r.c.softMargin?.gatesPassed ?? 0}/4 gates · {r.c.rr == null ? "no target" : `${r.c.rr.toFixed(1)}R`}</span>
            {r.call === "take" && <span className="adv-risk" title={shownStatus(r.c.selection?.status, r.c.softMargin) === "READY" ? undefined : `${r.c.size.shares} shares in the sized plan. Shown on READY cards only.`}>{shownStatus(r.c.selection?.status, r.c.softMargin) === "READY" ? `${r.c.size.shares} sh · ` : ""}{rs(r.c.size.loss)}</span>}
          </li>
        ))}
        {!rows.length && <li className="adv-row is-wait"><span className="adv-call">Wait</span><b>No name</b><span className="adv-why">This archetype has no setup tonight.</span></li>}
      </ul>
      <footer className="adv-f">
        <span>{takes.length} limit{takes.length === 1 ? "" : "s"} · {rs(risk)} at risk if every stop hits</span>
        {held.length > 0 && <span className="adv-held">On the stop: {held.join(", ")}</span>}
      </footer>
    </section>
  );
}
