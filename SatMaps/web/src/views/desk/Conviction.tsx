/* DESK block 3 (10 Nov 2026): the few names worth watching tomorrow. Question: "which of these, and what do I do".
   Form: ranked rows; each row = one stacked 0-100 confidence bar (segments = evidence components, same order and scale in
   every row) + one price ruler (stop, trigger, last on the row's own scale) + the instruction in plain words.
   Data: conviction.json (web/tools/build_conviction.py). Confidence is a sum of evidence-backed components, not a
   probability; the hover names each component's points and reason. A lens only: nothing is ranked or sized elsewhere by it. */
import type { ReactNode } from "react";

export interface ConvPart { k: string; points: number; why: string }
export interface ConvRow {
  s: string; setup: string; score: number; confidence: "high" | "medium" | "low"; parts: ConvPart[];
  trigger: number; stop: number; last: number; max_buy: number; stop_pct: number | null; state: string; theme?: string;
  days_in_top20: number; watch: string; wrong: string; drop: string; manage: string;
}
export interface ConvictionFile {
  special_session?: string | null;
  bands?: { high: number; medium: number };
  counts?: { considered: number; high: number; medium: number; low: number };
  focus?: ConvRow[]; bench?: ConvRow[];
  rank_finding?: { text: string; source: string };
  _meta?: { note?: string };
}

const num = (v: number) => v.toLocaleString("en-IN", { maximumFractionDigits: v >= 1000 ? 0 : 2 });
const SEG = ["setup edge", "strong close", "group", "strong, not chased", "clean risk", "freshness"];

function Bar({ r }: { r: ConvRow }) {
  const hover = `${r.s}: confidence ${r.score} of 100 (${r.confidence}). ` + r.parts.map((p) => `${p.k} ${p.points >= 0 ? "+" : ""}${p.points}: ${p.why}`).join(". ") + ".";
  let x = 0;
  return (
    <span className="dkc-bar" data-el="D3-BAR" data-score={r.score} title={hover} role="img" aria-label={hover}>
      {SEG.map((k, i) => {
        const p = r.parts.find((q) => q.k === k); const w = Math.max(0, p?.points ?? 0); const left = x; x += w;
        return w > 0 ? <i key={k} className={`dkc-seg s${i}`} style={{ left: `${left}%`, width: `${w}%` }} /> : null;
      })}
    </span>
  );
}

/* stop ■, trigger ◆, last ● on the row's own price scale (stop at 8%, the higher of last and max buy at 92%). */
function Ruler({ r }: { r: ConvRow }) {
  const lo = r.stop, hi = Math.max(r.last, r.max_buy, r.trigger);
  const px = (v: number) => 8 + (hi > lo ? ((v - lo) / (hi - lo)) * 84 : 0);
  const hover = `stop ${num(r.stop)} · trigger ${num(r.trigger)} · last ${num(r.last)} · no buying above ${num(r.max_buy)} (half a normal day past the trigger)`;
  return (
    <svg className="dkc-ruler" viewBox="0 0 100 16" width="100%" height="16" preserveAspectRatio="none" role="img" aria-label={hover} data-el="D3-RULER">
      <title>{hover}</title>
      <rect x={px(r.trigger)} width={Math.max(0, px(r.max_buy) - px(r.trigger))} y="5" height="6" className="dkc-zone" />
      <line x1={px(lo)} x2={px(hi)} y1="8" y2="8" className="dkc-line" />
      <rect x={px(r.stop) - 1.2} y="4.5" width="2.4" height="7" className="dkc-stop" />
      <path d={`M ${px(r.trigger)} 3 L ${px(r.trigger) + 2} 8 L ${px(r.trigger)} 13 L ${px(r.trigger) - 2} 8 Z`} className="dkc-trig" />
      <circle cx={px(r.last)} cy="8" r="2.6" className="dkc-last" />
    </svg>
  );
}

export function Conviction({ file, onNav, onOpen }: { file: ConvictionFile | null; onNav: (t: string) => void; onOpen: (s: string) => void }): ReactNode {
  const head = (side?: ReactNode) => (
    <header className="desk-bt"><h2><span className="desk-num">3</span> Which few do I watch?</h2>{side}<button type="button" className="desk-open" onClick={() => onNav("setups")} data-open="setups">open SETUPS →</button></header>
  );
  if (!file || !file.focus) {
    return <section className="desk-block is-wide" data-desk-block="3" data-el="D3">{head()}<p className="desk-grey" data-missing="1" data-el="D3-ANSWER">Conviction list not built tonight: run web/tools/build_conviction.py.</p></section>;
  }
  const c = file.counts, focus = file.focus, bench = file.bench ?? [];
  const high = focus.filter((r) => r.confidence === "high").length;
  const answer = focus.length === 0
    ? "No name is at a trigger in a setup type with an edge here: nothing to watch."
    : high > 0 ? `${c?.high ?? high} of ${c?.considered ?? "?"} names earn high confidence.`
      : `No name earns high confidence tonight; the best ${focus.length} are below.`;
  return (
    <section className="desk-block is-wide" data-desk-block="3" data-el="D3">
      {head()}
      <p className="desk-answer" data-el="D3-ANSWER">{answer}</p>
      <p className="desk-scope" data-el="D3-SCOPE" data-rank-header title={`${file._meta?.note ?? ""} ${file.rank_finding?.text ?? ""} (${file.rank_finding?.source ?? ""})`}>in this state · ranked by confidence, 0–100</p>
      <div className="dkc-rows" data-el="D3-ROWS">
        <div className="dkc-row dkc-head" data-chart-label="1"><span>name</span><span>setup · group</span><span>confidence</span><span /><span>stop · trigger · last</span><span>buy a strong close in</span><span>out below</span></div>
        {focus.map((r) => (
          <div key={r.s} className={`dkc-row is-${r.confidence}`} data-el="D3-ROW" data-sym={r.s} data-confidence={r.confidence}>
            <button type="button" className="dkc-sym" onClick={() => onOpen(r.s)} title={`${r.setup} · ${r.theme ?? ""}`}>{r.s}</button>
            <span className="dkc-what" data-chart-label="1" title={`${r.setup} · ${r.theme ?? ""} · ${r.days_in_top20} session(s) in the top 20 of the daily list`}>{r.setup} · {r.theme ?? "group not read"}</span>
            <Bar r={r} />
            <b className="dkc-score" data-chart-label="1">{r.score}</b>
            <Ruler r={r} />
            <span className="dkc-do" data-el="D3-DO" data-chart-label="1" title={`${r.watch} ${r.wrong} ${r.drop} ${r.manage}`}><b>{num(r.trigger)}–{num(r.max_buy)}</b></span>
            <span className="dkc-do dkc-out" data-chart-label="1" title={r.wrong}><b>{num(r.stop)}</b></span>
          </div>
        ))}
      </div>
      <p className="desk-legend dkc-key" data-chart-label="1" data-explains="1">
        {SEG.map((k, i) => <span key={k}><i className={`dkc-seg-k s${i}`} /> = {k}</span>)} · <i className="dkc-k k-stop" /> = stop <i className="dkc-k k-trig" /> = trigger <i className="dkc-k k-last" /> = last · shaded = still buyable
      </p>
      {bench.length > 0 && (
        <p className="desk-grey dkc-bench" data-el="D3-BENCH">next: {bench.map((r) => <button key={r.s} type="button" className="dkc-b" onClick={() => onOpen(r.s)} title={`${r.setup}: ${r.watch} ${r.wrong}`}>{r.s} {r.score}</button>)}</p>
      )}
      <p className="desk-grey" data-el="D3-RULES">Buy only a strong close: above the trigger, near the day’s high, near 3:15 pm · trail under 3-day lows · expire in 5 sessions{file.special_session ? " · one-hour session" : ""}</p>
    </section>
  );
}
