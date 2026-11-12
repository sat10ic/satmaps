/* SETUPS in the clean look (12 Nov 2026): a native build in the DESK's language, not a skin over SetupsV2.
   Same documents and the same lib functions as the classic face (SetupsScreen assembles every row once and hands the same
   arrays to both looks), so no number can differ between the looks. Every datapoint of the classic face is here, drawn by
   question: a tile row; the funnel as descending bars; the five checks as stacked pass / nearly / fail bars; desk names as cards
   with real daily candles and their buy, out, base-top and first-sell lines; the report cards as a dot strip; coaches as lift
   bars with a range line; past triggers as a histogram in risk-units; the paper record of buying dips in leaders as one bar.
   The five explainer drawers are reused as they are, inside the last card. */
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { COACHES, PHASE_WORDS } from "@/lib/plain";
import { buildRibbon, MOOD_OF_STATE, tierHeadline, type Mood } from "@/lib/deskData";
import { liftX } from "@/lib/tonightV2";
import { loadBars, type Bar, type BarSet } from "@/lib/bars";
import { Card, Seg, Tile } from "@/views/desk/DeskClean";
import { TipProvider } from "@/views/desk/dash";
import type { EdgeBookFile } from "@/views/desk/EdgeBook";
import type { ConvictionFile } from "@/views/desk/Conviction";
import { SK } from "./sketches";
import { GATE_WORD, type GateCount, type V2Cal, type V2MState, type V2Row, type V2Strip } from "./SetupsV2";
import { ledgerView, ledX, ruler, SUB_FACE, subFaceWord, swarm, trigX, triggerDots, TRIG_MAX, TRIG_MIN, weakFace, type CoachRow, type FunnelStep, type MoodBar } from "./setupsV2Data";
import "@/views/desk/desk-clean.css";
import "@/views/tonight/tonight-clean.css";
import "./setups-clean.css";

const MOODS: Mood[] = ["sunny", "bumpy", "stormy"];
const day = (iso?: string) => { if (!iso) return "date not read"; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }); };
const short = (iso?: string | null) => { if (!iso) return "not read"; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" }); };
const fmt = (v: number | null | undefined, d = 2) => (v == null || !Number.isFinite(v) ? "–" : v.toLocaleString("en-IN", { maximumFractionDigits: d }));
const sg = (v: number, d = 2) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(d)}`;
/* payload gate values carry a trailing R for risk-units ("1.6R"); the face spells it out. Display only. */
const gateValue = (v: string) => v.replace(/(\d(?:\.\d+)?)R$/, "$1 risk-units").replace(/(\d(?:\.\d+)?)d$/, "$1 days").replace(/^(\d+)Cr$/, "₹$1 Cr a day");

type LedgerArg = Parameters<typeof ledgerView>[0];
export interface SetupsCleanProps {
  session: string; sessLabel: string; ds: V2Strip | null; cal: V2Cal | null; ms: V2MState | null; marketReady: boolean; legacy: string;
  hero: string; heroTitle?: string; action: string; actionDetail: string; explain: string;
  steps: FunnelStep[]; gates: Record<string, GateCount> | null; readyN: number;
  rows: V2Row[]; stocks: Record<string, { graded?: { score_0_100?: number | null } | null }>; candles: Record<string, [string, number, number, number, number][]>;
  basis: string; basisHover: string; edgeWord: Record<string, string>; eb: EdgeBookFile | null; cv: ConvictionFile | null;
  coaches: CoachRow[]; mood: Mood | null; trig: { rows: { s: string; now: number; stopped: boolean }[]; stats: { n: number; up1: number; stopped: number }; sessions: number };
  ledger: LedgerArg | null; drawers: ReactNode; onOpen: (s: string) => void; onNav: (t: string) => void;
}

/* ---------- real daily candles for the desk names: lib/bars.ts first (NSE daily file), else setups.json's own 40 candles ---------- */
function useDeskBars(rows: { s: string; px?: number | null }[]): Record<string, BarSet | null> {
  const [m, setM] = useState<Record<string, BarSet | null>>({}); const key = rows.map((r) => r.s).join(",");
  useEffect(() => { let live = true; rows.forEach((r) => { void loadBars(r.s, r.px ?? 0).then((b) => { if (live) setM((p) => ({ ...p, [r.s]: b })); }); }); return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return m;
}

function Sketch({ k }: { k: string }) {
  const s = SK[k]; if (!s) return null;
  return <svg className="sc-sk" viewBox="0 0 64 26" aria-hidden="true">{s[1] != null && <line x1="0" x2="64" y1={s[1]} y2={s[1]} className="sc-sk-t" />}{s[2] != null && <line x1="0" x2="64" y1={s[2]} y2={s[2]} className="sc-sk-s" />}<polyline points={s[0]} fill="none" className="sc-sk-p" /></svg>;
}

interface Lv { k: "stop" | "px" | "buy" | "mother" | "sell"; v: number; label: string }
function DeskChart({ x, bars, src }: { x: V2Row; bars: Bar[] | null; src: string }) {
  const H = 132;
  const raw: [Lv["k"], number | null | undefined, string][] = [["stop", x.stop, "out"], ["buy", x.pivot, "buy"], ["mother", x.mother, "base top"], ["sell", x.target, "first sell"], ["px", x.px, "price"]];
  const levels: Lv[] = raw.filter((l): l is [Lv["k"], number, string] => l[1] != null && Number.isFinite(l[1]) && l[1] > 0).map(([k, v, label]) => ({ k, v, label }));
  const r = ruler({ stop: x.stop, px: x.px ?? null, buy: x.pivot, mother: x.mother, sell: x.target });
  const n = bars?.length ?? 0;
  const lo = Math.min(...levels.map((l) => l.v), ...(bars ?? []).map((b) => b.l)), hi = Math.max(...levels.map((l) => l.v), ...(bars ?? []).map((b) => b.h));
  const pad = (hi - lo) * 0.06 || hi * 0.01, y0 = lo - pad, y1 = hi + pad;
  const Y = (v: number) => (1 - (v - y0) / (y1 - y0)) * 100;
  /* right-edge labels: sorted by height, pushed apart so none overlaps (px) */
  const lab = levels.map((l) => ({ ...l, y: (Y(l.v) / 100) * H })).sort((a, b) => a.y - b.y);
  for (let i = 1; i < lab.length; i++) if (lab[i]!.y - lab[i - 1]!.y < 14) lab[i]!.y = lab[i - 1]!.y + 14;
  for (let i = lab.length - 1; i >= 0; i--) { const max = i === lab.length - 1 ? H - 6 : lab[i + 1]!.y - 14; if (lab[i]!.y > max) lab[i]!.y = max; }
  const has = (k: Lv["k"]) => levels.find((l) => l.k === k);
  return (
    <div className="sc-chart" data-el="SC-RULER" data-stop={x.stop ?? ""} data-buy={x.pivot ?? ""} data-px={x.px ?? ""} data-mother={x.mother ?? ""} data-sell={x.target ?? ""} data-bars={n} data-src={src}
      title={r ? `wrong below ₹${fmt(x.stop)} · price ₹${fmt(x.px)} · buy ₹${fmt(x.pivot)} (daily entry, the child) · base top ₹${fmt(x.mother)}${x.motherWord ? ` (${x.motherWord} base, the mother)` : ""} · first sell ₹${fmt(x.target)}${n ? ` · ${n} daily candles from ${src}` : ""}` : "no plan levels"}>
      {n ? (
        <svg className="sc-cdl" viewBox={`0 0 ${n} 100`} preserveAspectRatio="none" height={H} role="img" aria-label={`${x.s}: ${n} daily candles; buy ${fmt(x.pivot)}, out below ${fmt(x.stop)}`}>
          {has("buy") && has("stop") && <rect x="0" width={n} y={Y(x.pivot!)} height={Math.max(0.5, Y(x.stop!) - Y(x.pivot!))} className="sc-risk" />}
          {bars!.map((b, i) => { const up = b.c >= b.o; return <g key={b.t + i} className={up ? "is-up" : "is-dn"}>
            {(b.h > Math.max(b.o, b.c) || b.l < Math.min(b.o, b.c)) && <line x1={i + 0.5} x2={i + 0.5} y1={Y(b.h)} y2={Y(b.l)} vectorEffect="non-scaling-stroke" />}
            <rect x={i + 0.2} width="0.6" y={Y(Math.max(b.o, b.c))} height={Math.max(0.6, Math.abs(Y(b.o) - Y(b.c)))} /></g>; })}
          {levels.filter((l) => l.k !== "px").map((l) => <line key={l.k} x1="0" x2={n} y1={Y(l.v)} y2={Y(l.v)} className={`sc-lv is-${l.k}`} vectorEffect="non-scaling-stroke" />)}
        </svg>
      ) : <div className="sc-nobars" style={{ height: H }}><Sketch k={x.setupKey} /><span>no daily prices in this copy · shape of the setup</span></div>}
      <div className="sc-labs" style={{ height: H }} aria-hidden="true">{lab.map((l) => <span key={l.k} className={`is-${l.k}`} style={{ top: l.y }}>{l.label} {fmt(l.v)}</span>)}</div>
    </div>
  );
}

function Subs({ x }: { x: V2Row }) {
  const g = x.graded;
  if (!g) return <p className="sc-older" data-share="label">scored by the older rules</p>;
  const rows: [keyof typeof SUB_FACE, number | null | undefined][] = [["base", g.base], ["nature", g.nature], ["readiness", g.readiness], ["presence", g.presence]];
  return (
    <div className="sc-subs" data-el="SC-SUBS">
      {rows.map(([k, v]) => {
        const na = v == null || !Number.isFinite(v), absent = k === "presence" && g.presence_state === "absent_from_presence_list", word = subFaceWord(k, v, g.presence_state);
        return <span key={k} className="sc-sub" data-sub={k} data-v={na ? "" : v} title={`${SUB_FACE[k]}: ${word}${na ? "" : ` (${Math.round((v as number) * 100)} of 100)`}`}>
          <i className={absent ? "is-absent" : na ? "is-na" : ""}><em style={{ height: na ? 0 : `${Math.max(4, Math.min(1, v as number) * 100)}%` }} /></i><b>{SUB_FACE[k]}</b></span>;
      })}
    </div>
  );
}

const EDGE_TONE: Record<string, string> = { "edge here": "is-here", "no edge on file": "is-none" };
function DeskName({ x, bars, src, edge, onOpen, onNav }: { x: V2Row; bars: Bar[] | null; src: string; edge?: string; onOpen: (s: string) => void; onNav: (t: string) => void }) {
  const [open, setOpen] = useState(false);
  const g = x.graded, score = g?.score_0_100 ?? null, weak = weakFace(g), to = x.ep ? "ep" : x.ipo ? "ipo" : null;
  const coach = COACHES.find((c) => c.id === x.coach)?.name ?? "no coach";
  return (
    <article className={`sc-dn${open ? " is-open" : ""}`} data-el="SC-DN" data-rank={x.rank ?? ""} data-sym={x.s} data-score={score == null ? "" : Math.round(score)} data-tier={x.tier} data-verdict={x.verdict ?? ""} data-weak-reason={weak ?? ""} data-edge={edge ?? ""} title={x.hover}>
      <header className="sc-dn-h">
        <span className={`sc-rk${x.tier === "STRICT_READY" ? "" : " is-near"}`} title={x.tier === "STRICT_READY" ? "passes the four hard checks" : "one check is near"}>{x.rank}</span>
        <div className="sc-dn-n">
          <button type="button" className="sc-sym" onClick={() => onOpen(x.s)}>{x.s}</button>
          <span className="sc-type"><Sketch k={x.setupKey} /><em data-share="label">{x.typeName.toLowerCase()}</em></span>
        </div>
        <div className="sc-score" data-el="SC-SCORE">{score == null ? <><b className="is-old">{fmt(x.legacyScore, 0)}</b><span data-share="label">older rules</span></> : <><b>{Math.round(score)}</b><span data-share="label">report card</span></>}</div>
      </header>
      <div className="sc-strack" aria-hidden="true"><i style={{ width: `${score == null ? 0 : Math.max(0, Math.min(100, score))}%` }} /></div>
      <p className="sc-dn-v"><span data-share="label">{x.verdict}</span>{edge && <span className={`sc-edge ${EDGE_TONE[edge] ?? ""}`} data-el="SC-EDGE" data-share="label" data-word={edge} title={`This setup type in tonight's market: ${edge} (16-year after-cost table, edge_book.json)`}><i />{edge}</span>}</p>
      <DeskChart x={x} bars={bars} src={src} />
      <div className="sc-dn-m"><Subs x={x} />{weak ? <p className="sc-weak" data-share="label">weakest: {weak}</p> : g ? <p className="sc-weak is-ok" data-share="label">no weak part</p> : null}</div>
      <p className="sc-px"><span><i>buy at</i><b data-el="SC-BUY">₹{fmt(x.pivot)}</b></span><span><i>wrong below</i><b className="is-stop" data-el="SC-STOP">₹{fmt(x.stop)}</b>{x.stopPct != null && <em>−{fmt(x.stopPct, 1)}% under buy</em>}</span></p>
      <button type="button" className="sc-more" aria-expanded={open} data-el="SC-OPEN" data-share="label" onClick={() => setOpen(!open)}>{open ? "Hide details" : "Details: checks, plan, backdrop"}</button>
      {open && <div className="sc-card" data-el="SC-CARD">
        <p><b>{x.typeName}</b> · {x.state} · coach {coach}</p>
        <p className="sc-card-l">{x.typeVerdict} · {x.rr == null ? "no target on the plan" : `${fmt(x.rr)} risk-units to the first sell point at ₹${fmt(x.target)}`}</p>
        {x.gates && x.gates.length > 0 && <ul className="sc-gates" data-el="SC-GATES">{x.gates.map((q) => <li key={q.id} data-gate={q.id} data-status={q.status} className={`is-${q.status.toLowerCase()}`}><i /><span>{GATE_WORD[q.id]?.[0] ?? q.label}{q.soft ? " (soft)" : ""}</span><b>{gateValue(q.value)}</b><em>{q.status === "PASS" ? "pass" : q.status === "NEAR" ? "nearly" : "fail"}</em></li>)}</ul>}
        {g && <p className="sc-card-l">{(["base", "nature", "readiness", "presence"] as const).map((k) => `${SUB_FACE[k]} ${subFaceWord(k, g[k], g.presence_state)}`).join(" · ")}{g.not_covered?.length ? ` · not measured yet: ${g.not_covered.map((k) => k.replace(/_/g, " ")).join(", ")}` : ""}</p>}
        {x.backdrop && <p className="sc-card-l">{x.backdrop}</p>}
        {g?.rescued_by_graded && <p className="sc-card-l">The older pass-or-fail rules would have missed this name.</p>}
        {to && <button type="button" className="dc-ghost" onClick={() => onNav(to)}>{to === "ep" ? "EP tab →" : "IPO tab →"}</button>}
      </div>}
    </article>
  );
}

/* ---------- coaches ---------- */
function Lift({ b, works }: { b: MoodBar | null | undefined; works: boolean }) {
  if (!b?.proof || b.mean == null) return <span className="tn-lift is-none" data-share="label" title={b ? `${b.word} · ${b.n ?? 0} cases` : "no row"}>not enough cases</span>;
  const z = liftX(0), m = liftX(b.mean);
  return (
    <span className="tn-lift" data-mean={b.mean} title={`${b.word}: ${sg(b.mean)} normal days over a random stock, ${b.n} cases${b.lo != null && b.hi != null ? `, likely range ${sg(b.lo)} to ${sg(b.hi)}` : ""}`}>
      <i className="tn-lift-0" style={{ left: `${z}%` }} />
      {b.lo != null && b.hi != null && <i className="tn-lift-r" style={{ left: `${liftX(b.lo)}%`, width: `${liftX(b.hi) - liftX(b.lo)}%` }} />}
      <i className={`tn-lift-b ${works ? "is-up" : b.mean < 0 ? "is-dn" : "is-ink"}`} style={{ left: `${Math.min(z, m)}%`, width: `${Math.abs(m - z)}%` }} />
    </span>);
}
function Coaches({ rows, mood, fireDate, onOpen }: { rows: CoachRow[]; mood: Mood | null; fireDate: string; onOpen: (s: string) => void }) {
  const [scope, setScope] = useState<"state" | "all">("state");
  const proof = rows.filter((r) => r.proof), thin = rows.filter((r) => !r.proof);
  const row = (c: CoachRow, isThin: boolean) => {
    const max = Math.max(1, ...c.fired.map((f) => f.fired));
    return (
      <div key={c.id} className={`sc-coach${isThin ? " is-thin" : ""}`} data-coach={c.id} data-lane={c.laneId} data-n={c.cur?.n ?? ""} data-fired={c.firedTotal} data-ondesk={c.onDesk.length} data-verdict={c.verdict} data-proof={c.proof ? "1" : "0"} title={c.hover}>
        <span className="sc-cn"><b>{c.name}</b>{!isThin && <em className={c.works ? "is-up" : ""}>{c.verdict}</em>}</span>
        {scope === "all" ? <span className="tn-mood3" data-el="SC-ALLMOODS">{MOODS.map((m) => { const b = c.moods.find((x) => x.mood === m); return <span key={m} className={m === mood ? "is-now" : ""} data-mood={m}><Lift b={b} works={!!b?.word.startsWith("Works")} /></span>; })}</span> : <Lift b={c.cur} works={c.works} />}
        <span className="sc-fired" data-el="SC-FIRED" title={`Fired on the ${fireDate} close (teachers.json diagnostics): ${c.fired.map((f) => `${f.name} ${f.fired}`).join(" · ")}`}>
          <span className="sc-fbars" aria-hidden="true">{c.fired.map((f) => <i key={f.id} className={f.fired ? "" : "is-zero"} style={{ height: `${f.fired ? Math.max(8, (f.fired / max) * 100) : 4}%` }} />)}</span><b>{c.firedTotal}</b></span>
        <span className="sc-ondesk" data-el="SC-ONDESK"><b>{c.onDesk.length}</b>{c.onDesk.slice(0, 3).map((s) => <button key={s} type="button" className="tn-sym" onClick={() => onOpen(s)}>{s}</button>)}{c.onDesk.length > 3 && <em>+{c.onDesk.length - 3}</em>}</span>
      </div>);
  };
  return (
    <div className="sc-coaches" data-el="SC-COACH-ROWS" data-scope={scope}>
      <div className="sc-coach-seg"><Seg label="Market states" value={scope} set={setScope} options={[["state", "This state"], ["all", "All states"]]} /></div>
      <div className="sc-coach sc-coach-h" aria-hidden="true"><span />{scope === "all" ? <span className="tn-mood3">{MOODS.map((m) => <span key={m} className={m === mood ? "is-now" : ""}>{m}</span>)}</span> : <span className="tn-axis"><span>worse than random</span><span>better</span></span>}<span>rules fired today</span><span>on the desk</span></div>
      {proof.map((c) => row(c, false))}
      {thin.length > 0 && <p className="tn-thin-h" data-el="SC-THIN">Not enough proof yet in {mood ?? "this"} markets</p>}
      {thin.map((c) => row(c, true))}
    </div>
  );
}

/* ---------- past triggers: histogram in risk-units, one column per quarter risk-unit ---------- */
function TrigHist({ rows, stats, sessions }: SetupsCleanProps["trig"]) {
  const t = useMemo(() => triggerDots(rows), [rows]);
  const cols = Array.from({ length: t.cols }, () => ({ stop: 0, flat: 0, win: 0 }));
  for (const d of t.dots) cols[d.col]![d.kind] += 1;
  const max = Math.max(1, ...cols.map((c) => c.stop + c.flat + c.win)), flat = t.dots.filter((d) => d.kind === "flat").length;
  const pc = (k: number) => (stats.n ? Math.round((100 * k) / stats.n) : 0);
  return (
    <div className="sc-trig" data-el="SC-TRIG" data-n={rows.length} data-stopped={t.dots.filter((d) => d.kind === "stop").length} data-win={t.dots.filter((d) => d.kind === "win").length} data-flat={flat} data-median={t.median ?? ""} data-over={t.over}>
      <div className="sc-hist" role="img" aria-label={`${rows.length} past triggers by result: ${stats.stopped} hit their stop, ${stats.up1} reached one risk-unit or more`}>
        <i className="sc-hist-0" style={{ left: `${trigX(0)}%` }} />
        {t.median != null && <><i className="sc-hist-med" style={{ left: `${trigX(t.median)}%` }} /><em className="sc-hist-ml" style={trigX(t.median) > 70 ? { right: `calc(${100 - trigX(t.median)}% + 4px)` } : { left: `calc(${trigX(t.median)}% + 4px)` }}>median {sg(t.median, 1)}</em></>}
        {cols.map((c, i) => <span key={i} className="sc-hcol" style={{ left: `${(i / t.cols) * 100}%`, width: `${100 / t.cols}%` }} title={`${(TRIG_MIN + i * 0.25).toFixed(2)} to ${(TRIG_MIN + (i + 1) * 0.25).toFixed(2)} risk-units: ${c.stop + c.flat + c.win} triggers`}>
          {c.win > 0 && <i className="is-win" style={{ height: `${(c.win / max) * 100}%` }} />}{c.flat > 0 && <i className="is-flat" style={{ height: `${(c.flat / max) * 100}%` }} />}{c.stop > 0 && <i className="is-stop" style={{ height: `${(c.stop / max) * 100}%` }} />}</span>)}
      </div>
      <div className="sc-hax" aria-hidden="true"><em style={{ left: "0%" }}>{TRIG_MIN}</em><em style={{ left: `${trigX(0)}%` }}>0</em><em style={{ left: `${trigX(1)}%` }}>+1</em><em className="is-r" style={{ left: "100%" }}>+{TRIG_MAX}{t.over ? ` (+${t.over} beyond)` : ""} risk-units</em></div>
      <p className="dc-legend" data-el="SC-TKEY" title={`Of the last ${stats.n} triggers over ${sessions} sessions (setups.json since.stats).`}>
        <span><i className="is-amber" />{pc(stats.stopped)} in 100 hit their stop</span><span><i className="is-teal" />{pc(stats.up1)} in 100 reached +1 risk-unit</span><span><i className="is-grey" />rest still open</span></p>
    </div>
  );
}

function Ledger({ ls, mood }: { ls: LedgerArg | null; mood: Mood | null }) {
  const [scope, setScope] = useState<"mood" | "all">("mood");
  const v = ledgerView(ls, mood, scope);
  const seg = <Seg label="Ledger scope" value={scope} set={setScope} options={[["mood", "This state"], ["all", "All states"]]} />;
  if (!v) return <div data-el="SC-LEDGER-BODY">{seg}<p className="dc-empty" data-missing="1">No paper ledger by market state yet · built when the nightly conditions trades by state.</p></div>;
  const z = ledX(0);
  return (
    <div className="sc-led" data-el="SC-LEDGER-BODY" data-scope={scope} data-n={v.n} data-mean={v.mean ?? ""} data-win={v.win ?? ""} data-lo={v.lo ?? ""} data-hi={v.hi ?? ""}
      title={`Leader dip rule, paper trades (setups.json ledgerSummary): ${v.n} trades ${v.from ?? "?"} to ${v.to ?? "?"}, average ${v.mean == null ? "–" : sg(v.mean, 3)} risk-units a trade, likely range ${v.lo == null ? "–" : sg(v.lo)} to ${v.hi == null ? "–" : sg(v.hi)}, ${v.win ?? "–"} in 100 won. Net of costs.`}>
      <div className="sc-led-top">{seg}<span className="dc-sub" data-el="SC-LEDGER-LABEL">{v.label}</span></div>
      {v.proof && v.mean != null ? <>
        <div className="sc-led-bar" role="img" aria-label={`${sg(v.mean)} risk-units a trade`}>
          <i className="sc-led-0" style={{ left: `${z}%` }} />
          {v.lo != null && v.hi != null && <i className="sc-led-r" style={{ left: `${ledX(v.lo)}%`, width: `${ledX(v.hi) - ledX(v.lo)}%` }} />}
          <i className={`sc-led-m ${v.mean < 0 ? "is-dn" : "is-up"}`} style={{ left: `${Math.min(z, ledX(v.mean))}%`, width: `${Math.abs(ledX(v.mean) - z)}%` }} />
        </div>
        <div className="sc-hax" aria-hidden="true"><em style={{ left: "0%" }}>−1 a trade</em><em style={{ left: "50%" }}>0</em><em className="is-r" style={{ left: "100%" }}>+1 risk-unit</em></div>
        <div className="sc-led-n"><div><b className={v.mean < 0 ? "is-dn" : "is-up"}>{sg(v.mean)}</b><span>risk-units a trade, average</span></div>
          <div><b>{v.win == null ? "–" : Math.round(v.win)}<small> in 100</small></b><span>trades won</span><span className="sc-won" aria-hidden="true"><i style={{ width: `${v.win ?? 0}%` }} /></span></div>
          <div><b>{v.lo == null ? "–" : `${sg(v.lo)} to ${sg(v.hi ?? 0)}`}</b><span>likely range</span></div></div>
      </> : <p className="dc-empty">Not enough proof yet: {v.n} trades.</p>}
    </div>
  );
}

export function SetupsClean(p: SetupsCleanProps) {
  const { ds, cal, ms, rows, steps, gates, coaches, mood, eb, cv, edgeWord, onOpen, onNav } = p;
  /* market */
  const eff = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null, router = ds?.state.router ?? ms?.router?.state?.value ?? null;
  const phase = ms?.phase?.value ?? ds?.state.phase ?? null, days = ms?.days_since_flush?.value;
  const large = `${tierHeadline(router, "large")}${phase ? ` · ${(phase === "BOUNCE" ? "rebounding" : PHASE_WORDS[phase]) ?? phase.toLowerCase()}` : ""}${typeof days === "number" ? ` · ${days} sessions since the washout` : ""}`;
  const tonight = String(cal?.tonight_session ?? ms?.session ?? ds?.session ?? "");
  const cells = useMemo(() => (cal?.sessions ? buildRibbon(cal.sessions, tonight, 120, { mood: (ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null), router, phase }) : []), [cal, tonight, ds, router, phase]);
  /* checks */
  const gRows = Object.entries(gates ?? {}).map(([id, g]) => ({ id, g, name: GATE_WORD[id]?.[0] ?? id, what: GATE_WORD[id]?.[1] ?? "" })).sort((a, b) => b.g.fail - a.g.fail);
  const worst = gRows.find((r) => !r.g.soft) ?? gRows[0], softs = gRows.filter((r) => r.g.soft);
  /* desk */
  const barsets = useDeskBars(rows);
  const pick = (s: string): { bars: Bar[] | null; src: string } => {
    const b = barsets[s]; if (b && b.kind === "ohlc") return { bars: b.bars.slice(-40), src: b.src };
    const c = p.candles[s]; if (c && c.length >= 2) return { bars: c.map(([t, o, h, l, cl]) => ({ t, o, h, l, c: cl, v: null })), src: "setups.json" };
    return { bars: null, src: "none" };
  };
  const deskSet = useMemo(() => new Set(rows.map((r) => r.s)), [rows]);
  const sw = useMemo(() => swarm(p.stocks, deskSet), [p.stocks, deskSet]);
  const byVerdict = rows.reduce<Record<string, number>>((m, r) => { const v = r.verdict ?? ""; m[v] = (m[v] ?? 0) + 1; return m; }, {});
  const dScores = rows.map((r) => r.graded?.score_0_100).filter((v): v is number => v != null && Number.isFinite(v));
  const lo = dScores.length ? Math.round(Math.min(...dScores)) : null, hi = dScores.length ? Math.round(Math.max(...dScores)) : null;
  const above = hi == null ? 0 : [...sw.bins.values()].flat().filter((d) => !d.desk && d.score > Math.max(...dScores)).length;
  const swMax = Math.max(1, sw.maxStack);
  const dc = eb?.desk_check ?? null;
  /* watch */
  const focus = cv?.focus ?? [], bench = (cv?.bench ?? []).slice(0, 3);
  /* coaches, triggers, ledger */
  const works = coaches.filter((c) => c.proof && c.works), thinN = coaches.filter((c) => !c.proof).length, asof = coaches.find((c) => c.asof)?.asof ?? null;
  const St = p.trig.stats, pc = (k: number) => (St.n ? Math.round((100 * k) / St.n) : 0);
  const lv = ledgerView(p.ledger, mood, "mood");
  const smallMood = eff ? MOOD_OF_STATE[eff] ?? null : null, largeMood = router ? MOOD_OF_STATE[router] ?? null : null;
  const fs = (k: string) => steps.find((s) => s.key === k)?.n ?? null;
  return (
    <TipProvider>
      <main className="dc sc" data-el="SC" data-screen="setups-clean">
        <header className="dc-head sc-head">
          <div><h1>Setups for tomorrow</h1>
            <p className="dc-meta" data-el="SC-META">{day(p.session)} close · small and mid caps {smallMood ?? "not read"} · large caps {largeMood ?? "not read"}</p>
            <p className="sc-hero" data-el="SC-HERO" title={p.heroTitle}>{p.hero}</p>
            <p className="sc-act" data-el="SC-ACTION" title={p.actionDetail}><span>How to buy</span>{p.action}</p></div>
        </header>

        <div className="dc-tiles" data-el="SC-TILES">
          <Tile el="SC-T-READY" tone="ink" label="Ready tonight" value={p.readyN} sub={`pass the four hard checks · ${rows.length} on the desk`} />
          <Tile el="SC-T-EDGE" tone={dc ? (dc.with_edge_here ? "teal" : "amber") : "ink"} label="Desk names with an edge here" value={dc ? <>{dc.with_edge_here}<small> of {dc.total}</small></> : "–"} sub={dc ? `setup type tested in a ${smallMood ?? "this"} market` : "edge book not built tonight"} />
          <Tile el="SC-T-WATCH" tone="teal" label="Top watch name" value={focus[0]?.s ?? "–"} sub={focus[0] ? `confidence ${focus[0].score} of 100 tonight` : "watch list not built tonight"} />
          <Tile el="SC-T-CHECK" tone="amber" label="Stops the most names" value={worst ? worst.name : "–"} sub={worst ? `${worst.g.fail} of ${worst.g.total} liquid names fail it tonight` : "checks not in tonight’s file"} />
          <Tile el="SC-T-STOP" tone="amber" label="Past triggers stopped out" value={St.n ? <>{pc(St.stopped)}<small> in 100</small></> : "–"} sub={`of ${St.n} triggers, last ${p.trig.sessions} sessions`} />
          <Tile el="SC-T-DIP" tone={lv?.mean != null && lv.mean < 0 ? "amber" : "teal"} label="Buying dips in leaders, paper" value={lv?.mean != null ? <>{sg(lv.mean)}<small> a trade</small></> : "–"} sub={lv ? `risk-units · ${lv.label}` : "no paper ledger yet"} />
        </div>

        <div className="dc-grid">
          <Card el="SC-MARKET" span="is-12" title={tierHeadline(eff, "small")} sub={<span data-el="SC-HEAD-LARGE">{large}</span>}>
            <span hidden data-el="SC-HEAD-SMALL" title={p.legacy}>{tierHeadline(eff, "small")}</span>
            {!p.marketReady ? <p className="dc-empty">Market read loading.</p> : !ds && !ms ? <p className="dc-empty" data-missing="1">Market read not built tonight · no new buys until it is.</p> : <div className="sc-mk">
              <div>
                <h3 className="dc-h3 tn-h3">Large-cap mood, each of the last {cells.length} sessions</h3>
                {cells.length > 1 ? <div className="dc-ribbon sc-ribbon" data-el="SC-RIBBON" data-n={cells.length} role="img" aria-label={`Large-cap mood by session, last ${cells.length} sessions, today outlined at the right`}>
                  {cells.map((c) => <i key={c.date} data-date={c.date} data-mood={c.mood ?? "none"} className={`is-${c.mood ?? "none"}${c.today ? " is-today" : ""}`} title={`${short(c.date)}: ${c.mood ?? "not recorded"}${c.today ? " · tonight" : ""}`} />)}</div> : <p className="dc-empty">Mood history not built yet.</p>}
                <p className="dc-legend"><span><i className="is-sunny" />sunny</span><span><i className="is-bumpy" />bumpy</span><span><i className="is-stormy" />stormy</span><span>today outlined at the right</span></p>
              </div>
              {ms?.backdrop_sentence && <div><h3 className="dc-h3 tn-h3">Backdrop tonight</h3><div className="dc-chips sc-chips" data-el="SC-BACKDROP" data-sentence={ms.backdrop_sentence} title="Backdrop L0–L4 from market_state.json backdrop_sentence; each desk name adds its own holdings and pattern in its details.">{ms.backdrop_sentence.split(" · ").map((c) => { const [k, ...v] = c.split(": "); return <span key={c} className="dc-chip">{v.length ? <><i>{k}</i>{v.join(": ")}</> : c}</span>; })}</div></div>}
            </div>}
          </Card>

          <Card el="SC-FUNNEL" span="is-5" title={`From ${fmt(fs("names"), 0)} names to ${fmt(fs("desk"), 0)} on the desk tonight`} sub={`Each step keeps only the names that pass it · ${p.sessLabel} close · hover a step for its rule`}>
            <div className="sc-funnel" data-el="SC-STEPS">{steps.map((s) => <div key={s.key} className="sc-step" data-step={s.key} data-n={s.n ?? ""} title={s.hover}>
              <span className="sc-step-l">{s.label}</span><span className="sc-step-t"><i style={{ width: `${s.n == null ? 0 : Math.max(0.6, s.share * 100)}%` }} /></span><b>{s.n == null ? "–" : s.n.toLocaleString("en-IN")}</b></div>)}</div>
          </Card>

          <Card el="SC-CHECKS" span="is-7" title={worst ? `${worst.name} stops the most names: ${worst.g.fail} of ${worst.g.total} fail` : "Which check stops the most names?"}
            sub={<>Of the {worst?.g.total ?? "–"} liquid names tonight, worst check first{softs.length ? <> · {softs.map((s) => s.name.toLowerCase()).join(", ")} is a soft check: a fail there never blocks a name on its own</> : null}</>}>
            {gRows.length ? <div className="sc-checks" data-el="SC-GATEBARS">{gRows.map(({ id, g, name, what }) => (
              <div key={id} className="sc-gb" data-gate={id} data-pass={g.pass} data-near={g.near} data-fail={g.fail} data-total={g.total}>
                <span className="sc-gb-n">{name}{g.soft ? <em> (soft)</em> : null}</span>
                <span className="sc-gb-t">{g.pass > 0 && <i className="is-pass" style={{ flexGrow: g.pass }} title={`${name}: ${g.pass} of ${g.total} liquid names pass\n${what}`} />}{g.near > 0 && <i className="is-near" style={{ flexGrow: g.near }} title={`${name}: ${g.near} of ${g.total} nearly pass`} />}{g.fail > 0 && <i className="is-fail" style={{ flexGrow: g.fail }} title={`${name}: ${g.fail} of ${g.total} fail\n${what}`} />}</span>
                <b>{g.fail}<small> fail</small></b><span className="sc-gb-s">{g.pass} pass · {g.near} nearly</span>
              </div>))}
              <p className="dc-legend"><span><i className="is-teal sc-sq" />pass</span><span><i className="sc-sq is-tsoft" />nearly</span><span><i className="is-amber sc-sq" />fail</span></p></div>
              : <p className="dc-empty" data-missing="1">Check counts not in tonight’s file.</p>}
          </Card>

          <Card el="SC-DESK" span="is-12" title={`${rows.length} ${rows.length === 1 ? "name" : "names"} on the desk tonight; ${dc ? (dc.with_edge_here === 0 ? "none is in a setup type with a tested edge here" : `${dc.with_edge_here} of ${dc.total} in a setup type with a tested edge here`) : "edge not read"}`}
            sub={<span data-el="SC-DESK-H"><span title={p.basisHover}>{p.basis}</span> · all states (no per-mood data yet) · {Object.entries(byVerdict).map(([v, n]) => `${v}: ${n}`).join(" · ")} · candles = last 40 sessions, one a day · shaded = between buy and out</span>}>
            {rows.length ? <div className="sc-desk" data-el="SC-DESK-CARDS">{rows.map((x) => { const b = pick(x.s); return <DeskName key={x.s} x={x} bars={b.bars} src={b.src} edge={edgeWord[x.s]} onOpen={onOpen} onNav={onNav} />; })}</div> : <p className="dc-empty">No name is on the desk tonight.</p>}
            <p className="dc-legend sc-lvkey"><span><i className="sc-ln is-buy" />buy</span><span><i className="sc-ln is-stop" />out (wrong below)</span><span><i className="sc-ln is-mother" />base top</span><span><i className="sc-ln is-sell" />first sell</span><span><i className="is-teal" />edge here</span><span><i className="is-grey" />no tested edge here</span><span><b className="sc-rk sc-rk-key is-near">#</b>outlined rank = one check is near</span></p>
          </Card>

          <Card el="SC-SWARM" span="is-7" title={hi == null ? `${sw.n} report cards tonight` : `Desk names score ${lo} to ${hi} of 100; ${above} other report ${above === 1 ? "card scores" : "cards score"} higher`}
            sub={`Each dot is one of tonight’s ${sw.n} report cards, 0 to 100 · dark = on the desk tonight · report card = base, mover, readiness and big buyers in one score`}>
            <div className="sc-swarm" data-el="SC-SWARM-DOTS" data-n={sw.n} data-desk={[...sw.bins.values()].flat().filter((d) => d.desk).length} role="img" aria-label={`${sw.n} report cards from 0 to 100; the ${rows.length} desk names are dark`}>
              {Array.from({ length: 50 }, (_, i) => i * 2).map((b) => <span key={b} className="sc-scol" style={{ height: `${swMax * 9 + 4}px` }}>{(sw.bins.get(b) ?? []).map((d) => <i key={d.s} className={d.desk ? "is-desk" : ""} data-desk={d.desk ? "1" : "0"} title={`${d.s}: report card ${Math.round(d.score)} of 100${d.desk ? " · on the desk" : ""}`} />)}</span>)}
            </div>
            <div className="sc-hax" aria-hidden="true"><em style={{ left: "0%" }}>0</em><em style={{ left: "50%" }}>50</em><em className="is-r" style={{ left: "100%" }}>100</em></div>
          </Card>

          <Card el="SC-WATCH" span="is-5" title={focus[0] ? `${focus[0].s} leads the watch list at ${focus[0].score} of 100 tonight` : "No watch list tonight"}
            sub={`Drawn only from setup types with a tested edge in a ${eb?.regime?.label ? (MOOD_OF_STATE[eb.regime.label] ?? eb.regime.label.toLowerCase()) : smallMood ?? "this"} market · bar = confidence 0 to 100 · grey = next in line`}>
            {focus.length ? <div className="sc-watch" data-el="SC-WATCH-ROWS">{[...focus.map((r) => ({ r, bench: false })), ...bench.map((r) => ({ r, bench: true }))].map(({ r, bench: bn }) => (
              <div key={r.s} className={`sc-wr${bn ? " is-bench" : ""}`} data-sym={r.s} data-score={r.score} data-kind={bn ? "bench" : "focus"} title={`${r.setup}: ${r.watch} ${r.wrong}`}>
                <button type="button" className="tn-sym" onClick={() => onOpen(r.s)}>{r.s}</button><span className="sc-wr-t"><i style={{ width: `${Math.max(0, Math.min(100, r.score))}%` }} /></span><b>{r.score}</b></div>))}
              <p className="dc-legend"><span><i className="is-teal" />on the watch list</span><span><i className="is-grey" />next in line</span></p></div>
              : <p className="dc-empty" data-missing="1">{cv ? "No name earns a place on the watch list tonight." : "Watch list not built tonight."}</p>}
          </Card>

          <Card el="SC-COACH" span="is-7" title={works.length ? `${works.map((c) => c.name).join(" and ")} ${works.length === 1 ? "works" : "work"} in ${mood ?? "this"} markets${thinN ? `; ${thinN} ${thinN === 1 ? "coach lacks" : "coaches lack"} proof` : ""}` : `No coach has proof in ${mood ?? "this"} markets yet`}
            sub={<>Bar = extra move over a random stock in the 20 sessions after the signal, thin line = likely range · studies to {short(asof)} · rules fired on the {p.sessLabel} close · ranked by proof</>}>
            <Coaches rows={coaches} mood={mood} fireDate={p.sessLabel} onOpen={onOpen} />
            <p className="dc-legend"><span><i className="is-teal" />works</span><span><i className="is-amber" />loses against a random stock</span><span><i className="is-grey" />being tested</span></p>
          </Card>

          <Card el="SC-TRIGGERS" span="is-5" title={St.n ? `${pc(St.stopped)} in 100 past triggers hit their stop; ${pc(St.up1)} in 100 reached +1 risk-unit` : "No past triggers yet"}
            sub={`Every trigger of the last ${p.trig.sessions} sessions, by its result at the last close in risk-units (1 = the distance from buy to stop) · all states (no per-mood data yet)`}>
            <TrigHist {...p.trig} />
          </Card>

          <Card el="SC-LEDGER" span="is-12" title={lv?.proof && lv.mean != null ? `Buying dips in leaders ${lv.mean < 0 ? "lost" : "made"} ${Math.abs(lv.mean).toFixed(2)} risk-units a trade on paper, ${lv.label.replace(/^in this state · /, "").replace(/ \(.*\)$/, "")}` : "Buying dips in leaders: not enough paper trades yet in this state"}
            sub="The rule that buys leaders on a dip, traded on paper and net of costs · line = likely range · switch to see every market state">
            <Ledger ls={p.ledger} mood={mood} />
          </Card>

          <Card el="SC-MORE" span="is-12" title="Explain this screen" sub={<span className="coherence-explainer" data-explains="ready report card coach">{p.explain}</span>}>
            <div className="sc-drawers">{p.drawers}</div>
          </Card>
        </div>
        <p className="dc-foot">Analytics tool — not investment advice and not research. Not a SEBI-registered investment adviser or research analyst. Levels are computed from end-of-day NSE data; they are observations, not recommendations.</p>
      </main>
    </TipProvider>
  );
}
