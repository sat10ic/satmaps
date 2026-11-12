/* SETUPS v2 face (overhaul v2 grammar pass, 9 Nov 2026). Brief: design/ux_overhaul/briefs/V2_SETUPS_2026-11.md.
   One question: which names can I buy at tomorrow's open, how good is each one, and do these setups work in this mood?
   Band (two-tier mood + state ribbon + backdrop) → hero → 1 funnel → 2 report-card desk (hero) → 3 coaches in this mood → 4 past triggers.
   No black bars, no chips, no tables, no pills on the face. Blue only on ACT (none here). Data assembly stays in SetupsScreen.tsx. */
import { useMemo, useState, type ReactNode } from "react";
import { StateRibbon } from "@/components/StateRibbon";
import { HoverTerm } from "@/components/HoverTerm";
import { PHASE_WORDS } from "@/lib/plain";
import { buildRibbon, tierHeadline, MOOD_OF_STATE, type CalSession, type Mood } from "@/lib/deskData";
import { liftX } from "@/lib/tonightV2";
import { SK } from "./sketches";
import { DeskCard, type DeskItem } from "./EngineBoard";
import {
  ledX, ledgerView, ruler, SUB_FACE, subFaceWord, swarm, trigX, triggerDots, TRIG_MAX, TRIG_MIN, weakFace,
  type CoachRow, type FunnelStep, type LedgerView, type MoodBar,
} from "./setupsV2Data";
import "./setups-v2.css";

export interface V2Strip { session?: string; state: { router?: string | null; phase?: string | null; effective_state?: string | null; small_mid_state?: string | null }; tonight_mood?: { mood?: string; effective_mood?: string } | null }
export interface V2Cal { tonight_session?: string; sessions?: Record<string, CalSession> }
export interface V2MState { session?: string; router?: { state?: { value?: string } }; phase?: { value?: string }; days_since_flush?: { value?: number }; backdrop_sentence?: string | null }

const SMALL = "(max-width: 760px)";
export const isSmall = (): boolean => typeof window !== "undefined" && window.matchMedia?.(SMALL).matches === true;
export const moodOfStrip = (ds: V2Strip | null): Mood | null => { const e = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null; return e ? MOOD_OF_STATE[e] ?? null : null; };
const fmt = (v: number | null | undefined, d = 2) => (v == null || !Number.isFinite(v) ? "–" : v.toLocaleString("en-IN", { maximumFractionDigits: d }));
const sgn = (v: number, d = 2) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(d)}`;
const shortDate = (d: string | null | undefined): string => {
  if (!d) return "not read";
  const t = new Date(`${d}T00:00:00Z`);
  return Number.isNaN(t.getTime()) ? d : `${t.getUTCDate()} ${t.toLocaleString("en-GB", { month: "short", timeZone: "UTC" })}`;
};

export function Block({ n, q, side, children, el }: { n: number; q: string; side?: ReactNode; children: ReactNode; el?: string }) {
  return (
    <section className="su2-block" data-el={el ?? `S2-B${n}`} data-step={n} aria-label={q}>
      <header className="su2-bh"><h2><span className="su2-num">{n}</span>{q}</h2>{side && <span className="su2-side">{side}</span>}</header>
      {children}
    </section>
  );
}

/* ---------- band ---------- */
export function Band({ ds, cal, ms, small, ready, legacy }: { ds: V2Strip | null; cal: V2Cal | null; ms: V2MState | null; small: boolean; ready: boolean; legacy: string }) {
  const router = ds?.state.router ?? ms?.router?.state?.value ?? null;
  const eff = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null;
  const phase = ms?.phase?.value ?? ds?.state.phase ?? null, days = ms?.days_since_flush?.value;
  const tonight = String(cal?.tonight_session ?? ms?.session ?? ds?.session ?? "");
  const cells = useMemo(() => (cal?.sessions ? buildRibbon(cal.sessions, tonight, small ? 40 : 120, { mood: (ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null), router, phase }) : []), [cal, tonight, small, ds, router, phase]);
  if (!ready) return <section className="su2-band" data-el="S2-BAND"><p className="su2-grey">Market read loading.</p></section>;
  if (!ds && !ms) return <section className="su2-band" data-el="S2-BAND"><p className="su2-grey">Market read not built tonight · no new buys until it is.</p></section>;
  return (
    <section className="su2-band" data-el="S2-BAND">
      <div className="su2-head">
        <p className="su2-h1" data-el="S2-HEAD-SMALL"><HoverTerm term={`Effective state ${eff ?? "not read"}`} detail={`decision_strip.json state.effective_state = ${eff}; small_mid_state = ${ds?.state.small_mid_state}. ${legacy}`}>{tierHeadline(eff, "small")}</HoverTerm></p>
        <p className="su2-h2" data-el="S2-HEAD-LARGE">{tierHeadline(router, "large")}{phase ? ` · ${(phase === "BOUNCE" ? "rebounding" : PHASE_WORDS[phase]) ?? phase.toLowerCase()}` : ""}{typeof days === "number" ? ` · ${days} sessions since the washout` : ""}</p>
        {ms?.backdrop_sentence && <p className="su2-back" data-el="S2-BACKDROP" title="Backdrop L0–L4 from market_state.json backdrop_sentence; each desk row adds its own holdings (L5) and pattern (L6) in its hover.">{ms.backdrop_sentence}</p>}
      </div>
      <div className="su2-rib">
        {cells.length > 1 ? <StateRibbon cells={cells} label="Large-cap mood by session, last 120 sessions, today outlined at the right" /> : <p className="su2-grey">Mood history not built yet.</p>}
        <p className="su2-cap" data-chart-label><span><i className="sw m-sunny" />sunny</span><span><i className="sw m-bumpy" />bumpy</span><span><i className="sw m-stormy" />stormy</span><span>large-cap mood · last {cells.length} sessions · today outlined</span></p>
      </div>
    </section>
  );
}

/* ---------- block 1: funnel ---------- */
/* Block 1 (11 Nov, owner: no funnel graphic). Two parts, both from setups.json:
   - the five counts as one plain chain of numbers (no shapes);
   - the chart that carries information: for the liquid names, how many pass, nearly pass or fail each of the five checks
     (gateBottleneck.gates), worst check first. It answers "which check stops the most names", which a funnel cannot.
   Gate words: Assumption from the payload's own reason strings (ids kept in the hover); tell me if a word is wrong. */
export interface GateCount { pass: number; near: number; fail: number; total: number; soft?: boolean }
export const GATE_WORD: Record<string, [string, string]> = {
  path: ["Smooth climb", "path efficiency over the last 60 changes; a soft check, it never blocks on its own"],
  tight: ["Tight base", "the base has closed tight for three sessions and the stop sits inside the band"],
  room: ["Room to the stop", "at least half a normal day between price and stop, and the stop no wider than 1.5 normal days"],
  vol: ["Range has expanded", "its widest days are at least 1.5 times its normal day"],
  cap: ["Trades enough", "liquidity floor"],
};
export function Funnel({ steps, gates }: { steps: FunnelStep[]; small?: boolean; gates?: Record<string, GateCount> | null }) {
  const rows = Object.entries(gates ?? {}).map(([id, g]) => ({ id, g, name: GATE_WORD[id]?.[0] ?? id, what: GATE_WORD[id]?.[1] ?? "" })).sort((a, b) => b.g.fail - a.g.fail);
  return (
    <div className="su2-funnel" data-el="S2-FUNNEL">
      <p className="su2-chain" data-chart-label>
        {steps.map((s, i) => <span key={s.key} data-step={s.key} data-n={s.n ?? ""} title={s.hover}>{i > 0 && <i aria-hidden="true">›</i>}<b>{s.n == null ? "–" : s.n.toLocaleString("en-IN")}</b> {s.label}</span>)}
      </p>
      {rows.length > 0 && (
        <div className="su2-gatebars" data-el="S2-GATEBARS" role="img" aria-label={rows.map((r) => `${r.name}: ${r.g.fail} of ${r.g.total} fail`).join(", ")}>
          {rows.map(({ id, g, name, what }) => (
            <div key={id} className="su2-gb" data-gate={id} data-fail={g.fail} data-pass={g.pass} data-near={g.near}>
              <span className="su2-gb-n" data-chart-label>{name}{g.soft ? " (soft)" : ""}</span>
              <span className="su2-gb-bar">
                {g.pass > 0 && <i className="is-pass" style={{ flexGrow: g.pass }} title={`${name}: ${g.pass} of ${g.total} liquid names pass\n${what}\nsetups.json gateBottleneck.gates.${id}`} />}
                {g.near > 0 && <i className="is-near" style={{ flexGrow: g.near }} title={`${name}: ${g.near} of ${g.total} nearly pass`} />}
                {g.fail > 0 && <i className="is-fail" style={{ flexGrow: g.fail }} title={`${name}: ${g.fail} of ${g.total} liquid names fail\n${what}${g.soft ? "\nsoft check: a fail here does not block a name" : ""}`} />}
              </span>
              <span className="su2-gb-v" data-chart-label>{g.fail} fail</span>
            </div>
          ))}
          <p className="su2-legend" data-chart-label data-explains="1"><i className="su2-gk is-pass" /> pass <i className="su2-gk is-near" /> nearly <i className="su2-gk is-fail" /> fail · of the liquid names · worst check first</p>
        </div>
      )}
    </div>
  );
}

/* ---------- block 2: who is best tonight ---------- */
export interface V2Row extends DeskItem { tier: string; setupKey: string; mother: number | null; motherWord: string | null; hover: string }

function Sketch({ k }: { k: string }) {
  const s = SK[k];
  if (!s) return <span className="su2-sk-na" />;
  return <svg className="su2-sk" viewBox="0 0 64 26" aria-hidden="true">{s[1] != null && <line x1="0" x2="64" y1={s[1]} y2={s[1]} stroke="var(--text)" strokeWidth="1" strokeDasharray="3 2" />}{s[2] != null && <line x1="0" x2="64" y1={s[2]} y2={s[2]} stroke="var(--text-muted)" strokeWidth="1" strokeDasharray="1 2" />}<polyline points={s[0]} fill="none" stroke="var(--text)" strokeWidth="1.8" /></svg>;
}

function SubBars({ x }: { x: V2Row }) {
  const g = x.graded;
  const weak = weakFace(g);
  const rows: [keyof typeof SUB_FACE, number | null | undefined][] = g ? [["base", g.base], ["nature", g.nature], ["readiness", g.readiness], ["presence", g.presence]] : [];
  return (
    <svg className="su2-subs" viewBox="0 0 232 24" role="img" aria-label={g ? rows.map(([k, v]) => `${SUB_FACE[k]} ${subFaceWord(k, v, g.presence_state)}`).join(", ") : "scored by the older rules"}>
      {rows.map(([k, v], i) => {
        const na = v == null || !Number.isFinite(v), absent = k === "presence" && g?.presence_state === "absent_from_presence_list";
        const h = na ? 0 : Math.max(1.5, Math.min(1, v as number) * 20);
        return (
          <g key={k}>
            <title>{`${SUB_FACE[k]}: ${subFaceWord(k, v, g?.presence_state)}${na ? "" : ` (${Math.round((v as number) * 100)} of 100)`}`}</title>
            <rect x={i * 11} y="2" width="8" height="20" fill="var(--sunken)" />
            {absent ? <rect x={i * 11 + 0.5} y="2.5" width="7" height="19" fill="none" stroke="var(--text-muted)" strokeDasharray="2 2" />
              : na ? <rect x={i * 11} y="2" width="8" height="20" fill="url(#su2-hatch-sub)" /> : <rect x={i * 11} y={22 - h} width="8" height={h} fill="var(--text)" />}
          </g>
        );
      })}
      {!g && <text x="0" y="16" className="su2-wk">older rules</text>}
      {weak && <text x="48" y="16" className="su2-wk">{`↓ ${weak}`}</text>}
    </svg>
  );
}

function RulerKey() {
  return (
    <svg className="su2-rkey" viewBox="0 0 250 14" aria-label="square wrong below, dot price, diamond buy, box base top, triangle first sell">
      <rect x="1" y="4" width="6" height="6" fill="var(--text)" /><text x="10" y="11">wrong</text>
      <circle cx="52" cy="7" r="3" fill="var(--page)" stroke="var(--text)" /><text x="58" y="11">price</text>
      <path d="M102 2 L107 7 L102 12 L97 7 Z" fill="var(--text)" /><text x="110" y="11">buy</text>
      <rect x="140" y="1" width="5" height="12" fill="none" stroke="var(--text)" /><text x="149" y="11">base top</text>
      <path d="M210 2 L217 7 L210 12 Z" fill="var(--text)" /><text x="220" y="11">sell</text>
    </svg>
  );
}

function Ruler({ x }: { x: V2Row }) {
  const r = ruler({ stop: x.stop, px: x.px ?? null, buy: x.pivot, mother: x.mother, sell: x.target });
  if (!r) return <span className="su2-grey">no plan levels</span>;
  const X = (v: number) => 4 + r.x(v) * 1.92;
  const has = (k: string) => r.marks.find((m) => m.k === k);
  const stop = has("stop")!, buy = has("buy")!, sell = has("sell"), px = has("px"), mom = has("mother");
  return (
    <svg className="su2-ruler" viewBox="0 0 200 26" role="img" aria-label={`wrong below ${fmt(stop.v)}, buy ${fmt(buy.v)}${px ? `, price ${fmt(px.v)}` : ""}${mom ? `, base top ${fmt(mom.v)}` : ""}${sell ? `, first sell ${fmt(sell.v)}` : ""}`}>
      <title>{`wrong below ₹${fmt(stop.v)} · price ₹${fmt(px?.v)} · buy ₹${fmt(buy.v)} (daily entry, the child) · base top ₹${fmt(mom?.v)}${x.motherWord ? ` (${x.motherWord} base, the mother)` : ""} · first sell ₹${fmt(sell?.v)}`}</title>
      <line x1={X(stop.v)} x2={X(sell?.v ?? buy.v)} y1="11" y2="11" stroke="var(--hair-strong)" strokeWidth="2" />
      <line x1={X(stop.v)} x2={X(buy.v)} y1="11" y2="11" stroke="var(--text-muted)" strokeWidth="2" />
      {mom && <rect x={X(mom.v) - 2.5} y="2" width="5" height="18" fill="none" stroke="var(--text)" strokeWidth="1.2" />}
      <rect x={X(stop.v) - 3} y="8" width="6" height="6" fill="var(--text)" />
      {px && <circle cx={X(px.v)} cy="11" r="3" fill="var(--page)" stroke="var(--text)" strokeWidth="1.2" />}
      <path d={`M${X(buy.v)} 5 L${X(buy.v) + 5} 11 L${X(buy.v)} 17 L${X(buy.v) - 5} 11 Z`} fill="var(--text)" />
      {sell && <path d={`M${X(sell.v) - 4} 6 L${X(sell.v) + 3} 11 L${X(sell.v) - 4} 16 Z`} fill="var(--text)" />}
    </svg>
  );
}

export function DeskList({ rows, stocks, onOpen, onNav, basis, basisHover, small, edgeWord }: {
  rows: V2Row[]; stocks: Record<string, { graded?: { score_0_100?: number | null } | null }>; small?: boolean; edgeWord?: Record<string, string>;
  onOpen: (s: string) => void; onNav: (t: string) => void; basis: string; basisHover?: string;
}) {
  const [open, setOpen] = useState<string | null>(null);
  const desk = useMemo(() => new Set(rows.map((r) => r.s)), [rows]);
  const sw = useMemo(() => swarm(stocks, desk), [stocks, desk]);
  const byVerdict = rows.reduce<Record<string, number>>((m, r) => { const v = r.verdict ?? ""; m[v] = (m[v] ?? 0) + 1; return m; }, {});
  const legend = [...new Map(rows.map((r) => [r.setupKey, r.typeName])).entries()];
  const dotR = 2.6, step = 5.6;
  const H = Math.max(28, sw.maxStack * step + 16), SW = small ? 360 : 840, SX = SW - 40;
  return (
    <div className="su2-desk" data-el="S2-DESK">
      <p className="su2-list-h" data-rank-header>tonight · <span title={basisHover}>{basis}</span> · all states (no per-mood data yet) · {Object.entries(byVerdict).map(([v, n]) => `${v}: ${n}`).join(" · ")}</p>
      <svg className="su2-swarm" data-el="S2-SWARM" viewBox={`0 0 ${SW} ${H}`} role="img" aria-label={`${sw.n} report cards from 0 to 100; the ${rows.length} desk names are inked`} data-n={sw.n} data-desk={rows.length}>
        <line x1="20" x2={SW - 20} y1={H - 10} y2={H - 10} stroke="var(--hair-strong)" />
        {[...sw.bins.entries()].flatMap(([b, arr]) => arr.map((d, i) => (
          <circle key={d.s} cx={20 + ((b + 1) / 100) * SX} cy={H - 14 - i * step} r={dotR} className={d.desk ? "su2-dd" : "su2-do"} data-desk={d.desk ? "1" : "0"}><title>{`${d.s}: report card ${Math.round(d.score)} of 100${d.desk ? " · on the desk" : ""}`}</title></circle>
        )))}
        <text data-chart-label x="20" y={H - 1} className="su2-ax">0</text>
        <text data-chart-label x={SW / 2} y={H - 1} textAnchor="middle" className="su2-ax">{small ? `${sw.n} report cards · filled = desk` : `all ${sw.n} report cards · filled = on the desk tonight`}</text>
        <text data-chart-label x={SW - 20} y={H - 1} textAnchor="end" className="su2-ax">100</text>
      </svg>
      <div className="su2-rgrid su2-rhead" aria-hidden="true" data-chart-label><span /><span /><span>report card 0–100</span><span>{`${SUB_FACE.base} · ${SUB_FACE.nature} · ${SUB_FACE.readiness} · ${SUB_FACE.presence} · ↓ weakest`}</span><span>price ladder</span><span>buy at</span><span>wrong below · % under buy</span></div>
      <ol className="su2-rows">
        {rows.map((x) => {
          const g = x.graded, score = g?.score_0_100 ?? null, weak = weakFace(g), isOpen = open === x.s;
          return (
            <li key={x.s} className={"su2-row" + (isOpen ? " is-open" : "")}>
              <div className="su2-rgrid su2-r" role="button" tabIndex={0} aria-expanded={isOpen} data-rank={x.rank ?? undefined} data-sym={x.s} data-score={score == null ? undefined : Math.round(score)} data-verdict={x.verdict}
                data-weak={weak ? "true" : "false"} data-weak-reason={weak ?? undefined} data-tier={x.tier} title={x.hover}
                onClick={() => setOpen(isOpen ? null : x.s)} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); setOpen(isOpen ? null : x.s); } }}>
                <span className={"su2-rk" + (x.tier === "STRICT_READY" ? "" : " is-near")} data-chart-label>{x.rank}</span>
                <span className="su2-nm"><button type="button" className="su2-sym" onClick={(e) => { e.stopPropagation(); onOpen(x.s); }}>{x.s}</button><Sketch k={x.setupKey} />{edgeWord?.[x.s] && <i className={"su2-edge" + (edgeWord[x.s] === "edge here" ? " is-here" : edgeWord[x.s] === "no edge on file" ? " is-none" : "")} data-el="S2-EDGE" data-word={edgeWord[x.s]} title={`This setup type in tonight's market: ${edgeWord[x.s]} (16-year after-cost table, edge_book.json)`} />}</span>
                <span className="su2-sc">{score == null ? <span className="su2-grey">older rules {fmt(x.legacyScore, 0)}</span> : <><i className="su2-strack"><em style={{ width: `${Math.max(0, Math.min(100, score))}%` }} /></i><b data-chart-label>{Math.round(score)}</b></>}</span>
                <SubBars x={x} />
                <Ruler x={x} />
                <span className="su2-px su2-buy" data-chart-label>{`₹${fmt(x.pivot)}`}</span>
                <span className="su2-px su2-stop" data-chart-label>{`₹${fmt(x.stop)}`}{x.stopPct != null && <svg className="su2-pct" viewBox="0 0 44 14" aria-label={`${fmt(x.stopPct, 1)} percent below buy`}><text x="2" y="11">{`−${fmt(x.stopPct, 1)}%`}</text></svg>}</span>
              </div>
              {isOpen && <div className="su2-card"><DeskCard x={x} onOpen={onOpen} onNav={onNav} onCollapse={() => setOpen(null)} /></div>}
            </li>
          );
        })}
      </ol>
      {!rows.length && <p className="su2-grey">No name is on the desk tonight.</p>}
      <svg width="0" height="0" aria-hidden="true" style={{ position: "absolute" }}><defs><pattern id="su2-hatch-sub" width="3" height="3" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="3" stroke="var(--text-muted)" strokeWidth="1" /></pattern></defs></svg>
      <p className="su2-legend" data-chart-label><RulerKey />{legend.map(([k, n]) => <span key={k}><Sketch k={k} />{n.toLowerCase()}</span>)}<span>· hollow rank = one gate near · click a row for its card</span></p>
    </div>
  );
}

/* ---------- block 3: coaches in this mood ---------- */
function LiftBar({ b, works }: { b: MoodBar; works: boolean }) {
  const zero = liftX(0);
  return (
    <svg viewBox="0 0 100 12" preserveAspectRatio="none" className="su2-lift" aria-label={`${b.word}: ${b.mean == null ? "" : sgn(b.mean)} normal days over random, ${b.n} cases`}>
      <line x1={zero} x2={zero} y1="0" y2="12" stroke="var(--text)" strokeWidth="0.4" vectorEffect="non-scaling-stroke" />
      {b.lo != null && b.hi != null && <line x1={liftX(b.lo)} x2={liftX(b.hi)} y1="6" y2="6" stroke="var(--text)" strokeWidth="1.4" vectorEffect="non-scaling-stroke" />}
      {b.mean != null && <rect x={Math.min(zero, liftX(b.mean))} y="2" width={Math.abs(liftX(b.mean) - zero)} height="8" className={works ? "is-works" : "is-ink"} />}
    </svg>
  );
}
function Fired({ c }: { c: CoachRow }) {
  const max = Math.max(1, ...c.fired.map((f) => f.fired));
  const n = Math.max(1, c.fired.length), w = 100 / n;
  return (
    <span className="su2-fired" data-el="S2-FIRED" data-total={c.firedTotal} title={`Fired today (teachers.json diagnostics): ${c.fired.map((f) => `${f.name} ${f.fired}`).join(" · ")}`}>
      <svg viewBox="0 0 100 20" preserveAspectRatio="none" className="su2-fsv" role="img" aria-label={`${c.firedTotal} fired across ${c.checks} checks`}>
        {c.fired.map((f, i) => <rect key={f.id} x={i * w + 0.4} y={20 - Math.max(0.8, (f.fired / max) * 20)} width={Math.max(0.6, w - 0.8)} height={Math.max(0.8, (f.fired / max) * 20)} className={f.fired ? "is-on" : "is-zero"}><title>{`${f.name}: ${f.fired}`}</title></rect>)}
      </svg>
      <em data-chart-label>{c.firedTotal}</em>
    </span>
  );
}
export function Coaches({ rows, mood, fireDate }: { rows: CoachRow[]; mood: Mood | null; fireDate: string }) {
  const [all, setAll] = useState(false);
  const proof = rows.filter((r) => r.proof), thin = rows.filter((r) => !r.proof);
  const asof = rows.find((r) => r.asof)?.asof ?? null;
  const row = (c: CoachRow, isThin: boolean) => (
    <div key={c.id} className={"su2-cgrid su2-coach" + (isThin ? " is-thin" : "")} data-coach={c.id} data-lane={c.laneId} data-n={c.cur?.n ?? ""} title={c.hover}>
      <span className="su2-cn"><b>{c.name}</b>{!isThin && <span className={"su2-verdict" + (c.works ? " is-works" : "")}>{c.verdict}</span>}</span>
      <span className="su2-ctrack">
        {all ? (
          <span className="su2-moods" data-el="S2-ALLMOODS">{(["sunny", "bumpy", "stormy"] as Mood[]).map((m) => { const b = c.moods.find((x) => x.mood === m); return <span key={m} className={"su2-mrow" + (m === mood ? " is-cur" : "")} data-mood={m} title={b ? `${b.word} · n ${b.n ?? 0}` : "no row"}><i data-chart-label>{m}</i>{b?.proof ? <LiftBar b={b} works={b.word.startsWith("Works")} /> : <span className="su2-hatch" />}</span>; })}</span>
        ) : c.cur?.proof ? <LiftBar b={c.cur} works={c.works} /> : <span className="su2-hatch" aria-label="not enough proof yet" />}
      </span>
      <Fired c={c} />
      <span className="su2-sq" aria-label={`${c.onDesk.length} on the desk`} title={c.onDesk.join(", ") || "none on the desk tonight"}>{c.onDesk.slice(0, 10).map((s) => <i key={s} />)}<em data-chart-label>{c.onDesk.length}</em></span>
    </div>
  );
  return (
    <div className="su2-coaches" data-el="S2-COACH">
      <p className="su2-list-h" data-rank-header>{all ? "all states" : "in this state"} · studies to {shortDate(asof)} · fired {fireDate} · ranked by proof <button type="button" className="su2-scope" data-el="S2-COACH-SCOPE" aria-pressed={all} onClick={() => setAll(!all)}>{all ? "this state" : "all states"}</button></p>
      <div className="su2-cgrid su2-chead" aria-hidden="true" data-chart-label><span /><span className="su2-axis"><span>worse than random</span><span>better</span></span><span>fired today</span><span>on desk</span></div>
      {proof.map((c) => row(c, false))}
      {thin.length > 0 && <p className="su2-thin-h">Not enough proof yet in {mood ?? "this"} markets</p>}
      {thin.map((c) => row(c, true))}
    </div>
  );
}

/* ---------- block 4: past triggers + paper ledger ---------- */
export function Triggers({ rows, stats, sessions, small }: { rows: { s: string; now: number; stopped: boolean }[]; stats: { n: number; up1: number; stopped: number }; sessions: number; small?: boolean }) {
  const t = useMemo(() => triggerDots(rows), [rows]);
  const W = small ? 360 : 600, cw = W / t.cols, per = Math.max(1, Math.floor(cw / 5.4)), step = 5.4;
  const H = Math.max(40, Math.ceil(t.maxStack / per) * step + 24);
  const med = t.median;
  const pc = (k: number) => (stats.n ? Math.round((100 * k) / stats.n) : 0);
  return (
    <div className="su2-trig" data-el="S2-TRIG" data-n={rows.length}>
      <p className="su2-list-h" data-el="S2-TRIG-H">all states (no per-mood data yet) · last {sessions} sessions</p>
      <svg viewBox={`0 0 ${W} ${H}`} className="su2-tsv" role="img" aria-label={`${rows.length} past triggers by result: ${stats.stopped} hit their stop, ${stats.up1} reached one risk-unit or more`}>
        <line x1={(trigX(0) / 100) * W} x2={(trigX(0) / 100) * W} y1="0" y2={H - 12} stroke="var(--hair-strong)" />
        {t.dots.map((d, i) => <circle key={d.s + i} cx={d.col * cw + 3 + (d.stack % per) * 5.4} cy={H - 16 - Math.floor(d.stack / per) * step} r="2.2" className={`su2-t-${d.kind}`} data-kind={d.kind}><title>{`${d.s}: ${sgn(d.r)} risk-units at its last close${d.stopped ? " · stopped" : ""}`}</title></circle>)}
        {med != null && <line x1={(trigX(med) / 100) * W} x2={(trigX(med) / 100) * W} y1="2" y2={H - 12} stroke="var(--text)" strokeDasharray="2 2" />}
        {med != null && <text data-chart-label x={(trigX(med) / 100) * W + 3} y="9" className="su2-ax">{`median ${sgn(med, 1)}`}</text>}
        <text data-chart-label x="0" y={H - 1} className="su2-ax">{`${TRIG_MIN}`}</text>
        <text data-chart-label x={(trigX(0) / 100) * W} y={H - 1} textAnchor="middle" className="su2-ax">0</text>
        <text data-chart-label x={(trigX(1) / 100) * W} y={H - 1} textAnchor="middle" className="su2-ax">+1</text>
        <text data-chart-label x={W} y={H - 1} textAnchor="end" className="su2-ax">{`+${TRIG_MAX}${t.over ? ` (+${t.over} beyond)` : ""}${small ? "" : " risk-units"}`}</text>
      </svg>
      <p className="su2-tkey" data-chart-label title={`Of the last ${stats.n} triggers over ${sessions} sessions (setups.json since.stats).`}>
        <span><i className="su2-k su2-t-stop" />{`${pc(stats.stopped)} in 100 hit their stop`}</span>
        <span><i className="su2-k su2-t-win" />{`${pc(stats.up1)} in 100 reached +1 risk-unit`}</span>
        <span><i className="su2-k su2-t-flat" />rest still open</span>
      </p>
    </div>
  );
}

export function Ledger({ ls, mood, small }: { ls: Parameters<typeof ledgerView>[0]; mood: Mood | null; small?: boolean }) {
  const W = small ? 360 : 600, K = W / 100;
  const [scope, setScope] = useState<"mood" | "all">("mood");
  const v: LedgerView | null = ledgerView(ls, mood, scope);
  if (!v) return <p className="su2-grey" data-el="S2-LEDGER">No paper ledger by mood yet · built when the nightly conditions trades by state.</p>;
  const zero = ledX(0);
  return (
    <div className="su2-ledger" data-el="S2-LEDGER" data-scope={scope} data-n={v.n} title={`Leader dip-buy rule, paper trades (setups.json ledgerSummary): ${v.n} trades ${v.from ?? "?"} to ${v.to ?? "?"}, mean ${v.mean == null ? "–" : sgn(v.mean, 3)} risk-units a trade, likely range ${v.lo == null ? "–" : sgn(v.lo, 2)} to ${v.hi == null ? "–" : sgn(v.hi, 2)}, ${v.win ?? "–"} in 100 won. Net of costs.`}>
      <p className="su2-list-h">leader dip-buy, paper · {v.label} <button type="button" className="su2-scope" data-el="S2-LEDGER-SCOPE" aria-pressed={scope === "all"} onClick={() => setScope(scope === "mood" ? "all" : "mood")}>{scope === "mood" ? "all states" : "this state"}</button></p>
      {v.proof && v.mean != null ? (
        <svg viewBox={`0 0 ${W} 30`} className="su2-lsv" role="img" aria-label={`${sgn(v.mean)} risk-units a trade`}>
          <rect x="0" y="6" width={W} height="10" fill="var(--sunken)" />
          <line x1={zero * K} x2={zero * K} y1="0" y2="20" stroke="var(--text)" />
          {v.lo != null && v.hi != null && <line x1={ledX(v.lo) * K} x2={ledX(v.hi) * K} y1="11" y2="11" stroke="var(--text)" strokeWidth="1.5" />}
          <rect x={Math.min(zero, ledX(v.mean)) * K} y="7" width={Math.abs(ledX(v.mean) - zero) * K} height="8" className={v.mean < 0 ? "su2-neg" : "su2-ink"} />
          <text data-chart-label x={small ? 2 : zero * K + 6} y="29" className="su2-ax">{`${sgn(v.mean)} a trade · ${v.win == null ? "–" : Math.round(v.win)} in 100 won`}</text>
          {!small && <text data-chart-label x="0" y="29" className="su2-ax">−1</text>}
          <text data-chart-label x={W} y="29" textAnchor="end" className="su2-ax">+1</text>
        </svg>
      ) : <p className="su2-grey">Not enough proof yet: {v.n} trades.</p>}
    </div>
  );
}

/* ---------- drawers ---------- */
export function DrawerRow({ items, open, onToggle, keys }: { items: [string, string][]; open: string | null; onToggle: (k: string | null) => void; keys?: ReactNode }) {
  return (
    <div className="su2-drow" data-el="S2-DRAWERS">
      {items.map(([k, t]) => <button type="button" key={k} className={"su2-dsum" + (open === k ? " is-open" : "")} aria-expanded={open === k} data-drawer={k} onClick={() => onToggle(open === k ? null : k)}>{open === k ? "▾" : "▸"} {t}</button>)}
      {keys}
    </div>
  );
}
