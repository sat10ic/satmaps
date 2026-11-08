import { explainer } from "@/lib/plain";
/* TONIGHT view (UX v2 section 4.1): pure presentation. All data arrives as props, so tests can render it with fixtures (renderToStaticMarkup) and scan the text for banned codes.
   One page, a spine on the left (all five step answers always visible), only the current step's panel open on the right. Ink only; the current-step marker is the one chrome blue (theme/chrome.css). */
import { HoverTerm } from "@/components/HoverTerm";
import { StateCard } from "@/components/StateCard";
import { stateSentence, sizeWord, moodWord, verdictWord } from "@/lib/plain";
import { useStructure, exitSuffix } from "@/lib/chips";
import type { ReactNode } from "react";
import { CalmState } from "@/components/foundation/CalmState";
import { DecisionRow } from "@/components/foundation/DecisionRow";
import type { Freshness } from "@/components/freshness/Freshness";
import { fmtDay } from "@/components/freshness/Freshness";
import { attLevel } from "@/lib/attention";
import type { DecisionRow as DR, DecisionsLoad } from "@/lib/decisions";
type DrFor = (s: string) => DR | undefined;
import { face, hover as gHover } from "@/lib/glossary";
import { dayLabel } from "@/lib/honesty";
import type { Presence } from "@/lib/presence";
import { unusualCount } from "@/lib/presence";
import { hooks } from "@/lib/testhooks";
import {
  STEPS, STEP_LABEL, phaseHistory, STEP_NO, STEP_TITLE, NEXT_LABEL, markOf, breadthInt, callKindOf, firstSentence, hindFace, lastWeekdays,
  moreLine, ordersLine, phaseOf, pinModel, unusualAnswer, unusualRows, type BrakeIn, type SpineState, type StepId,
} from "@/lib/tonight";
import { drMap } from "@/lib/useDecisions";
import { ExitPlanLineLive, SizingCellView } from "@/components/pe/PeLinks";
import { usePeDoc } from "@/components/pe/PeEngine";
import { marketHead, phaseSequence } from "@/lib/polyEngine";
import { DecisionStripLive } from "./DecisionStrip";

export interface PosRec { symbol?: string; s?: string; decision?: { state?: string | null; action?: string | null; headline?: string }; damage?: { label?: string | null }; levels?: { catastrophic?: { level?: number } | null; trading_stop?: number | null }; trade?: { close?: number }; exit_policy?: { primary?: string; hover?: string; router_state?: string; version?: string }; size?: unknown; entry_state?: string }
export interface PosFile {
  asof?: string; status?: string; positions?: PosRec[]; guardrails?: { asof?: string; trade_caps?: { today?: { count?: number; cap?: number } } };
  summary?: { n?: number; exitToday?: string[]; message?: string };
}
export interface RegimeIn { state?: string; daysSinceFlush?: number | null; breadthPct?: number | null; lastFlush?: string | null }
export interface TonightData {
  P: Presence | null; presenceFailed: boolean; regime: RegimeIn | null; brake: BrakeIn | null; sizeMult?: number | null; pos: PosFile | null | undefined;
  dr: DecisionsLoad | null; F: Freshness | null; pins: string[]; fresh: boolean; doneDays: string[];
}

/* ---------- small visuals ---------- */
export function ExcBar({ cells, n }: { cells: boolean[]; n: number }) {
  return <span className="dr-bar" aria-label={`${n} of 10 flags on`}>{cells.map((on, i) => <i key={i} className={on ? "is-on" : ""} />)}<em>{n}</em></span>;
}
/* stop ▪ entry ◆ target ▷ on one line, no numbers (the levels are in the row's words) */
export function TonightRuler({ w = 96 }: { w?: number }) {
  return (
    <svg className="dr-ruler" width={w} height="16" viewBox={`0 0 ${w} 16`} aria-hidden="true">
      <line x1="4" x2={w - 6} y1="8" y2="8" stroke="var(--text)" strokeWidth="1" />
      <rect x="1" y="5" width="6" height="6" fill="var(--text)" />
      <path d={`M${w / 2},3 L${w / 2 + 5},8 L${w / 2},13 L${w / 2 - 5},8 Z`} fill="var(--text)" />
      <path d={`M${w - 8},3 L${w - 1},8 L${w - 8},13 Z`} fill="var(--card)" stroke="var(--text)" strokeWidth="1.2" />
    </svg>
  );
}
export function BreadthGauge({ pct, sweep }: { pct: number | null; sweep: boolean }) {
  const n = breadthInt(pct), W = 236, X = (v: number) => 8 + (v / 100) * (W - 16);
  return (
    <svg className="tn-gauge" width={W} height="92" viewBox={`0 0 ${W} 92`} role="img" aria-label={n == null ? "breadth not read" : `${n} in 100 stocks rising`}>
      <rect x={X(0)} y="30" width={X(40) - X(0)} height="14" fill="var(--sunken)" />
      <rect x={X(60)} y="30" width={X(100) - X(60)} height="14" fill="var(--sunken)" />
      {Array.from({ length: 51 }, (_, i) => { const v = i * 2, on = n != null && v <= n; return <line key={i} x1={X(v)} x2={X(v)} y1={i % 5 === 0 ? 24 : 30} y2="50" stroke={on ? "var(--text)" : "var(--hair-strong)"} strokeWidth={on ? 1.6 : 1} />; })}
      <text x={X(40)} y="64" textAnchor="middle" className="tn-gt">40</text><text x={X(60)} y="64" textAnchor="middle" className="tn-gt">60</text>
      {n != null && <g className={sweep ? "tn-needle" : ""} style={{ transformOrigin: `${X(n)}px 38px` }}><path d={`M${X(n)},52 L${X(n) + 5},62 L${X(n) - 5},62 Z`} fill="var(--text)" /></g>}
      <text x="8" y="84" className="tn-gn">{n == null ? "–" : n}</text>
    </svg>
  );
}
/* the last 10 sessions as ink ticks, tall = sell-off, short = normal, a hatched stub = not read */
export function PhaseHistory({ ticks }: { ticks: ReturnType<typeof phaseHistory> }) {
  const H: Record<string, number> = { SELL_OFF: 26, BOUNCE: 19, RECOVERING: 12, NORMAL: 5 }, W = 14;
  const tip = ticks.map((t) => `${dayLabel(t.date)}: ${t.phase ? face(t.phase) : "not read"}`).join("\n");
  return (
    <div className="tn-hist" data-hover={`Last 10 sessions, one tick each (tall = sell-off, short = normal, hatched = not read).\n${tip}`}>
      <svg width={ticks.length * W} height="30" viewBox={`0 0 ${ticks.length * W} 30`} aria-hidden="true">
        {ticks.map((t, i) => t.phase ? <rect key={t.date} x={i * W + 2} y={30 - H[t.phase]!} width="9" height={H[t.phase]} fill="var(--text)" /> : <rect key={t.date} x={i * W + 2} y="24" width="9" height="6" fill="none" stroke="var(--hair-strong)" strokeDasharray="2 2" />)}
      </svg>
      <span>last 10 sessions</span>
    </div>
  );
}
export function PhaseStrip({ phase }: { phase: string | null }) {
  /* the phase sequence is market_state.py's own vocabulary; today's phase is marked. The old 4-state label is only in the hover. */
  const ms = usePeDoc<unknown>("market_state.json");
  const seq = ms.ready ? phaseSequence(ms.doc) : null;
  if (seq) return (
    <ol className="tn-phase" aria-label="Phase of the market (market_state.json)">
      {seq.items.map((x) => <li key={x.key} className={x.today ? "is-now" : ""} data-phase={x.key} title={`${x.key}. Older label: ${phase ? face(phase) : "not read"}`}>{x.word}{x.today ? " ●" : ""}</li>)}
    </ol>
  );
  return <div className="tn-phase tn-phase--unavailable" role="status" title={phase ? `Older regime phase only: ${face(phase)}. This does not establish router phase history.` : "No router phase history is available."}>{ms.ready ? "Router phase history unavailable" : "Router phase history loading"}</div>;
}

/* ---------- step bodies ---------- */
function WeatherBody({ d, onOpen }: { d: TonightData; sweep: boolean; onOpen: (s: string) => void }) {
  const ms = usePeDoc<unknown>("market_state.json");
  const r = d.regime, pct = r?.breadthPct ?? null;
  if (!r) return <><CalmState code="E1" step="weather" file="setups.json" lastGood={lastGood(d)} /><DecisionStripLive onOpen={onOpen} /></>;
  const phase = phaseOf(r.state ?? d.P?.regime?.state);
  return (
    <div className="tn-weather">
      <div className="tn-brake" {...hooks("T-W-BRAKE")}><HoverTerm term="Size guidance" detail={d.brake?.reason ?? "Size brake: the last resolved dip-buys decide the size."}>{pct == null ? "Size guidance unavailable" : sizeWord(d.sizeMult ?? (d.brake?.active == null ? null : d.brake.active ? d.brake.strikeMultiplier ?? 0.5 : 1), d.brake)}</HoverTerm></div>
      <StateCard pct={pct} sessions={d.F?.sessions ?? []} lastFlush={r.lastFlush} phase={phase} marketState={ms.doc} />
      <p className="coherence-explainer" data-explains="tonight">{explainer("tonight")}</p>
      <div className="tn-tonight">Tonight: only names with unusual buying are worth a look.</div>
      <DecisionStripLive onOpen={onOpen} />
    </div>
  );
}
const lastGood = (d: TonightData): string | null => (d.dr && d.dr.kind !== "unavailable" ? dayLabel(d.dr.doc.lastGoodSession ?? undefined) : null);

function UnusualBody({ d, onOpen, drFor, stale }: { d: TonightData; onOpen: (s: string) => void; drFor: DrFor; stale: boolean }) {
  const P = d.P;
  if (!P) return d.presenceFailed ? <CalmState code="E1" step="unusual-buying step" file="presence.json" lastGood={lastGood(d)} /> : <CalmState code="E0" file="presence.json" />;
  const rows = unusualRows(P, drFor, stale, 5);
  const e2 = d.F && P.session < d.F.expected;
  if (!rows.length) return <CalmState code="E3" checked={P.counts?.eligible ?? null} total={P.counts?.universe ?? null} />;
  const mt = rows[0]?.mt || "EXPERIMENTAL";
  return (
    <>
      {e2 && <CalmState code="E2" asOf={fmtDay(P.session)} expected={fmtDay(d.F!.expected)} />}
      <div className="tn-entry-status">
        Unusual buying as an entry: <HoverTerm term={mt} detail={gHover(mt)}><strong className="tn-mt">{verdictWord(mt, P.rows[0]?.state_used)}</strong></HoverTerm> · watch only
      </div>
      <div className="tn-hind" {...hooks("T-U-HIND", { mt })} data-hover="Scored by top_movers_audit.py into presence.json hindcast.">{hindFace(P.hindcast)}</div>
      <div className="tn-rows" {...hooks("T-U-ROWS", { mt })}>
        {rows.map((r, i) => (
          <DecisionRow
            key={r.sym} el="T-U-ROWS" sym={r.sym} name={r.name} reason={r.reason} visual={<ExcBar cells={r.cells} n={r.n} />} call={r.call} callKind={r.callKind} risk={r.risk}
            att={r.att} act={r.act} mt={r.mt} hover={r.hover} index={i} anim={d.fresh} pinned={d.pins.includes(r.sym)} onOpen={() => onOpen(r.sym)}
          />
        ))}
      </div>
      <div className="tn-more" {...hooks("T-U-MORE")}>{moreLine(P, rows.length)} ▸</div>
    </>
  );
}

function ListBody({ d, drFor, stale, onUnpin, onOpen }: { d: TonightData; drFor: DrFor; stale: boolean; onUnpin: (s: string) => void; onOpen: (s: string) => void }) {
  const models = d.pins.map((s) => pinModel(s, d.P, drFor(s), stale));
  return (
    <>
      <div className="tn-sub">What I'd do tomorrow · {d.pins.length} of 5 pinned</div>
      <div className="tn-rows" {...hooks("T-L-ROWS")}>
        {models.length === 0 && <div className="tn-empty">Nothing pinned. Press p on any row.</div>}
        {models.map((m, i) => (
          <DecisionRow
            key={m.sym} el="T-L-ROWS" sym={m.sym} name={m.sym} reason={m.reason} visual={<TonightRuler />} call={m.call} callKind={m.callKind} risk={m.risk}
            att={m.att} act={m.act} mt={m.mt} hover={m.hover} index={i} pinned muted={m.muted} onOpen={() => onOpen(m.sym)}
            action={<button type="button" className="tn-unpin" onClick={(e) => { e.stopPropagation(); onUnpin(m.sym); }} aria-label={`Unpin ${m.sym}`}>[unpin]</button>}
          />
        ))}
      </div>
      <div className="tn-orders tex-halftone" {...hooks("T-L-ORD")}>{ordersLine(models)}</div>
    </>
  );
}

const HOLD_WORD = (st: string): string => (st === "EXIT" ? face("EXIT") : /^TRIM|^TAKE_PROFIT/.test(st) ? face("TRIM") : face("HOLD"));
const DMG: Record<string, string> = { BETA_FLUSH: "fell with the market", RETAIL_SHAKEOUT: "small holders shaken out", DISTRIBUTION: "big players selling", MIXED: "mixed cause" };
function HoldingsBody({ d, onOpen }: { d: TonightData; onOpen: (s: string) => void }) {
  const KST = useStructure();
  const pos = d.pos;
  if (pos === undefined) return <CalmState code="E0" file="positions_copilot.json" />;
  if (pos === null) return <CalmState code="E1" step="holdings step" file="positions_copilot.json" lastGood={lastGood(d)} />;
  const stale = !!d.F && !!pos.asof && pos.asof < d.F.expected;
  const list = pos.positions ?? [];
  return (
    <>
      {stale && <CalmState code="E2" asOf={fmtDay(pos.asof)} expected={fmtDay(d.F!.expected)} />}
      {list.length === 0 ? (
        <div className="tn-rows" {...hooks("T-H-ROWS")}>
          <div className="tn-empty">Add holdings: import a Zerodha CSV or log in to Dhan ▸ <details className="tn-how-disclosure" style={{ display: "inline" }}><summary style={{ display: "inline", cursor: "pointer" }}>(how)</summary><div className="tn-how" style={{ marginTop: 4 }}>{pos.summary?.message}</div></details></div>

        </div>
      ) : (
        <div className="tn-rows" {...hooks("T-H-ROWS")}>
          {list.map((p, i) => {
            const sym = p.symbol ?? p.s ?? "?", st = String(p.decision?.state ?? p.decision?.action ?? "HOLD"), word = HOLD_WORD(st), exit = st === "EXIT";
            const stop = p.levels?.catastrophic?.level ?? p.levels?.trading_stop ?? null, close = p.trade?.close ?? null, gap = stop != null && close ? Math.max(0, ((close - stop) / close) * 100) : null;
            return (
              <div key={sym}>
              <DecisionRow
                key={sym} el="T-H-ROWS" sym={sym} name={sym} reason={(DMG[p.damage?.label ?? ""] ?? "no fall to explain") + exitSuffix(KST, sym)}
                visual={gap != null ? <span className="tn-gap" title={`${gap.toFixed(1)}% above the stop`}><i style={{ width: `${Math.min(100, gap * 5)}%` }} /></span> : undefined}
                call={word} callKind={callKindOf(word)} risk={gap != null ? `stop ${gap.toFixed(0)}% away` : ""} att={exit ? 3 : attLevel(0)} hover={p.decision?.headline ?? ""} index={i} onOpen={() => onOpen(sym)}
              />
              <ExitPlanLineLive plain state={p.exit_policy?.router_state ?? null} version={p.exit_policy?.version ?? null} />
              {p.exit_policy?.primary ? <div className="pe-exit" data-pe="position-exit"><HoverTerm term={p.exit_policy.primary} detail={p.exit_policy.hover}>{p.exit_policy.primary.replace(/([+−-]?[\d.]+)R\b/g, "$1 times the entry risk").replace(/router/gi, "market mood").replace(/legacy rule/gi, "older rule")}</HoverTerm></div> : <div className="pe-calm" data-pe="exit-calm"><HoverTerm term="exit_policy missing in positions_copilot.json">Exit plan not built yet.</HoverTerm></div>}
              {p.size != null ? <div className="pe-sizeline"><SizingCellView size={p.size} plain /></div> : <div className="pe-calm" data-pe="sizing-calm"><HoverTerm term="This position has no size field in positions_copilot.json">Sizing not built yet.</HoverTerm></div>}
              {p.entry_state && p.exit_policy?.router_state && p.entry_state !== p.exit_policy.router_state && <div><HoverTerm term={`Entered in ${p.entry_state}; now ${p.exit_policy.router_state}`}>Bought when the market was {moodWord(p.entry_state).replace(/^Trend: /, "").split(",")[0]}; now it is {moodWord(p.exit_policy.router_state).replace(/^Trend: /, "").split(",")[0]}{p.entry_state === "EXPANDING" && p.exit_policy.router_state === "CHOPPY" ? ", so the exit is tighter" : ""}.</HoverTerm></div>}
              </div>
            );
          })}
        </div>
      )}
      <div className="tn-k7" style={{ fontSize: 13, color: "var(--ink-muted)", margin: "4px 0" }} title="F&O ban (market risk, never a buy word). design/data/feeds/fo_ban.jsonl exists; the ops agent owns serving it to web/public/data.">F&amp;O ban list: not tracked yet</div>
    </>
  );
}

function DoneBody({ d, nWatch, nOrders }: { d: TonightData; nWatch: number; nOrders: number }) {
  const end = d.F?.expected ?? d.P?.session ?? "", days = end ? lastWeekdays(end, 20) : [];
  return (
    <div {...hooks("T-DONE")}>
      <div className="tn-doneline">{nWatch} name{nWatch === 1 ? "" : "s"} to watch, {nOrders} order{nOrders === 1 ? "" : "s"}. Next review tomorrow after 19:00.</div>
      <div className="tn-strip" aria-label="Finished evenings, last 20">finished evenings: {days.length === 0 ? "" : days.map((x) => <span key={x} className={"tn-dot" + (d.doneDays.includes(x) ? " is-on" : "")} title={x}>{d.doneDays.includes(x) ? "●" : "○"}</span>)}</div>
    </div>
  );
}

/* ---------- the view ---------- */
export function TonightView(p: { data: TonightData; st: SpineState; onGo: (s: StepId) => void; onNext: () => void; onUnpin: (s: string) => void; onOpen: (s: string) => void; mast?: ReactNode; hon?: ReactNode }) {
  const d = p.data, drm = drMap(d.dr), drFor = (s: string) => drm.get(`PRESENCE:${s}`);
  const stale = !!d.F && !!d.P && d.P.session < d.F.expected;
  const r = d.regime, P = d.P, step = p.st.current;
  const msDoc = usePeDoc<unknown>("market_state.json");
  const wAns = r ? stateSentence(msDoc.doc) : "Weather not read tonight.";
  const nAct = (P ? unusualRows(P, drFor, stale, 99) : []).filter((x) => x.act).length;
  const uAns = !P ? (d.presenceFailed ? "Unusual-buying step did not run." : "Loading unusual buying.") : unusualAnswer(P, nAct);
  const models = d.pins.map((s) => pinModel(s, P, drFor(s), stale)), nOrders = models.filter((m) => m.act).length;
  const lAns = d.pins.length === 0 ? "Nothing pinned. Press p on any row." : `${d.pins.length} name${d.pins.length === 1 ? "" : "s"} to watch, ${nOrders} order${nOrders === 1 ? "" : "s"} for tomorrow.`;
  const pos = d.pos, nPos = pos?.positions?.length ?? 0, nExit = pos?.summary?.exitToday?.length ?? 0;
  const hAns = pos === undefined ? "Loading positions." : pos === null ? "Holdings step did not run." : nPos === 0 ? "You hold nothing on file." : `${nPos} held, ${nExit} to exit.`;
  const dAns = `Done for tonight. ${d.pins.length} name${d.pins.length === 1 ? "" : "s"} to watch, ${nOrders} order${nOrders === 1 ? "" : "s"}.`;
  const ans: Record<StepId, string> = { weather: wAns, unusual: uAns, mylist: lAns, holdings: hAns, done: dAns };
  const spine: Record<StepId, string> = {
    weather: r ? firstSentence(wAns) : "weather not read", unusual: P ? `${unusualCount(P)} unusual · ${nAct} ready` : d.presenceFailed ? "did not run" : "loading",
    mylist: `${d.pins.length} pinned`, holdings: pos === null ? "did not run" : pos === undefined ? "loading" : nPos === 0 ? "none on file" : `${nPos} held`, done: "",
  };
  /* E3 on step 2 (a quiet day) completes that step by itself */
  const auto: StepId[] = P && !unusualRows(P, drFor, stale, 1).length ? ["unusual"] : [];
  const cap = d.pos?.guardrails?.trade_caps?.today, capFresh = !!d.pos?.guardrails && (!d.F || !d.pos.guardrails.asof || d.pos.guardrails.asof >= d.F.expected);
  const answer = step === "unusual" && auto.length ? "Quiet day: nothing unusual. Done in one step." : ans[step];
  const mt = step === "unusual" ? (P && unusualRows(P, drFor, stale, 1)[0]?.mt) || "EXPERIMENTAL" : undefined;
  return (
    <>
      {p.mast}{p.hon}
      <div className="tn-body">
        <aside className="tn-spine" {...hooks("T-SPINE")} aria-label="Tonight's routine">
          <div className="tn-kicker">ROUTINE</div>
          {STEPS.map((s) => {
            const m = markOf(p.st, s, auto), glyph = s === "done" ? "✓" : String.fromCharCode(0x2460 + STEP_NO[s] - 1);
            return (
              <button key={s} type="button" className={"tn-it is-" + m} aria-current={m === "current" ? "step" : undefined} data-step={s} onClick={() => p.onGo(s)}>
                <span className={"tn-mark" + (m === "current" ? " is-current" : "")} aria-hidden="true" />
                <span className="tn-it-t">{s === "done" ? "✓ Done" : `${glyph} ${STEP_LABEL[s]}`}<span className="tn-it-g">{m === "done" ? " ✓" : m === "skipped" ? " ○" : m === "current" ? " now" : ""}</span></span>
                {s !== "done" && <span className="tn-it-a" title={s === "weather" ? marketHead(msDoc.doc) ?? r?.state : undefined}>{s === "weather" ? spine.weather.replace(/^Market is /, "").replace(/\.$/, "") : spine[s]}</span>}
              </button>
            );
          })}
          <div className="tn-count" {...hooks("T-COUNT")} data-hover={d.pos?.guardrails?.trade_caps ? "positions_copilot.json guardrails.trade_caps.today" : ""}>
            {cap && capFresh ? <span className={cap.count != null && cap.cap != null && cap.count >= cap.cap ? "is-warn" : ""}>trades today {cap.count ?? 0} / {cap.cap ?? "?"}</span> : <span className="is-warn">trade log not read</span>}
          </div>
        </aside>
        <section className="tn-panel" data-focus-panel data-step={step} {...(mt ? { "data-mt": mt } : {})} aria-label={STEP_TITLE[step]}>
          <header className="tn-h"><h2>{step === "done" ? "✓ " : `${String.fromCharCode(0x2460 + STEP_NO[step] - 1)} `}{STEP_TITLE[step]}</h2><span className="tn-of">{step === "done" ? "Finished" : `Step ${STEP_NO[step]} of 4`}</span></header>
          <div className="tn-main">
            <div className="tn-ans" {...hooks("T-ANS", { mt })}>{step === "weather" ? <HoverTerm term={marketHead(msDoc.doc) ?? r?.state ?? "Weather"}>{answer}</HoverTerm> : answer}</div>
            {step === "weather" && <WeatherBody d={d} sweep={d.fresh} onOpen={p.onOpen} />}
            {step === "unusual" && <UnusualBody d={d} onOpen={p.onOpen} drFor={drFor} stale={stale} />}
            {step === "mylist" && <ListBody d={d} drFor={drFor} stale={stale} onUnpin={p.onUnpin} onOpen={p.onOpen} />}
            {step === "holdings" && <HoldingsBody d={d} onOpen={p.onOpen} />}
            {step === "done" && <DoneBody d={d} nWatch={d.pins.length} nOrders={nOrders} />}
          </div>
          <footer className="tn-f"><span className="tn-keys">p pin · Enter open · n next · ? keys</span><button type="button" className="tn-next" {...hooks("T-NEXT")} onClick={p.onNext}>[ {NEXT_LABEL[step]} ]</button></footer>
        </section>
      </div>
    </>
  );
}
