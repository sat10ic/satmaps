/* COMMAND v2 block 5 (9 Nov redesign): four coach lanes as small multiples on one 0-100 grade axis.
   Question: which coach's names are strongest tonight, and which of them also had big buyers?
   Per lane: grey histogram of every name the coach flagged (best grade per stock, teachers.json fired[].grade.score × 100), an ink tick at the middle grade,
   ink dots for names also on tonight's big-buyer list (ringed when on the ready list), labels folded left to right. The full name lists stay in the drawer. */
import { useMemo } from "react";
import { usePeDoc } from "@/components/pe/PeEngine";
import { moodVerdictWord, teacherName } from "@/lib/plain";
import { MOOD_OF_STATE, type Mood } from "@/lib/deskData";
import { coachLanes, laneLabels, useWidth, type CoachLane, type TeachersDoc } from "./commandFace";

const BIN = 4, H = 30, BASE = 13, BAR = 12; /* bar height = √(count / busiest bin), so a 3-name bin still shows next to a 70-name bin */
export function coachEvidence(doc: TeachersDoc | null | undefined): string { return /EXPERIMENTAL|untested|no backtest/i.test(doc?.status ?? "") ? "UNDER_TEST" : "UNTESTED"; }

export function CoachLanes({ big, ready, mood, onOpen }: { big: Set<string>; ready: Set<string>; mood: Mood | null; onOpen: (s: string) => void }) {
  const t = usePeDoc<TeachersDoc>("teachers.json");
  const lanes = useMemo(() => coachLanes(t.doc, big, ready), [t.doc, big, ready]);
  if (!t.ready) return <p className="t2-grey">Coach lanes loading.</p>;
  if (!t.doc) return <p className="t2-grey">Coach file not built tonight.</p>;
  const linked = new Set(lanes.flatMap((l) => l.big.map((f) => f.s)));
  const held = lanes.reduce((a, l) => a + l.held.length, 0), router = t.doc.market?.router ?? null;
  const maxBin = Math.max(1, ...lanes.flatMap((l) => binsOf(l)));
  return (
    <div className="c2-coach5" data-el="C2-COACH" data-linked={linked.size}>
      <p className="c2-verdict" title={`teachers.json status: ${t.doc.status ?? "not read"}`}><b>{moodVerdictWord(coachEvidence(t.doc), mood, null)}</b> · {linked.size} of {big.size} big-buyer names also flagged</p>
      <p className="t2-list-h" data-rank-header>graded 0–100 · sorted by middle grade · all states (no per-mood data yet)</p>
      <div className="c2-lanes">
        {lanes.map((l) => <Lane key={l.key} l={l} maxBin={maxBin} onOpen={onOpen} />)}
        <div className="c2-lane is-axis" aria-hidden="true"><span /><Axis /><span className="c2-lkey" data-chart-label><i className="c2-k-ink" /> big buyers <i className="c2-k-tick" /> middle</span></div>
      </div>
      {held > 0 && <p className="t2-grey" data-el="C2-COACH-GATE" title={lanes.flatMap((l) => l.held.map((h) => `${teacherName(h.id)}: ${h.why}`)).join("\n")}>{held} bumpy-market setups off: the file gates on the large-cap mood ({router ? MOOD_OF_STATE[router] ?? router.toLowerCase() : "not read"})</p>}
    </div>
  );
}
function binsOf(l: CoachLane): number[] { const b = new Array(Math.ceil(100 / BIN)).fill(0) as number[]; for (const f of l.fires) if (f.g != null) { const i = Math.min(b.length - 1, Math.floor(f.g / BIN)); b[i] = (b[i] ?? 0) + 1; } return b; }
function Lane({ l, maxBin, onOpen }: { l: CoachLane; maxBin: number; onOpen: (s: string) => void }) {
  const [ref, w] = useWidth<HTMLSpanElement>(560);
  const X = (g: number) => 6 + (g / 100) * (w - 12);
  const bins = binsOf(l), top = l.fires[0];
  const labels = laneLabels(l.big.filter((f) => f.g != null).map((f) => ({ s: f.s, x: X(f.g!) - 3, pri: f.ready })), 7.3, 8, w);
  return (
    <div className="c2-lane" data-coach={l.key} data-n={l.fires.length} data-big={l.big.length} title={`${l.name}: ${l.edge}. ${l.fires.length} names flagged tonight, middle grade ${l.median?.toFixed(0) ?? "not read"} of 100.${l.held.length ? ` ${l.held.length} setups switched off by the file (${l.held.map((h) => teacherName(h.id)).join(", ")}).` : ""}`}>
      <span className="c2-lname" data-chart-label>{l.name}</span>
      <span className="c2-lplot" ref={ref}>
        <svg width={w} height={H} viewBox={`0 0 ${w} ${H}`} role="img" aria-label={`${l.name}: ${l.fires.length} names by grade; ${l.big.length} also had big buyers`}>
          <line x1="6" x2={w - 6} y1={BASE} y2={BASE} stroke="var(--hair-strong)" strokeWidth="1" />
          {bins.map((n, i) => n > 0 && <rect key={i} className="c2-lbin" x={X(i * BIN) + 0.5} y={BASE - Math.max(2, Math.sqrt(n / maxBin) * BAR)} width={Math.max(1, X(BIN) - X(0) - 1)} height={Math.max(2, Math.sqrt(n / maxBin) * BAR)}><title>{`${n} names graded ${i * BIN}–${i * BIN + BIN - 1}`}</title></rect>)}
          {l.median != null && <line className="c2-lmed" x1={X(l.median)} x2={X(l.median)} y1={1} y2={BASE + 3}><title>{`middle grade ${l.median.toFixed(0)}`}</title></line>}
          {l.big.filter((f) => f.g != null).map((f) => (
            <g key={f.s} className="c2-ldot" onClick={() => onOpen(f.s)} style={{ cursor: "pointer" }}>
              {f.ready && <circle cx={X(f.g!)} cy={BASE} r="7.5" className="c2-ring" />}
              <circle cx={X(f.g!)} cy={BASE} r="4.5" className={`c2-big${f.ready ? " is-ready" : ""}`}><title>{`${f.s}: ${l.name} grade ${f.g} (${teacherName(f.setup)}) · big buyers tonight${f.ready ? " · on the ready list" : ""}`}</title></circle>
            </g>
          ))}
          {labels.map((b) => <text key={b.names[0]} data-chart-label x={b.x} y={H - 3} className="c2-blabel">{b.text}<title>{b.names.join(", ")}</title></text>)}
        </svg>
      </span>
      <span className="c2-linfo" data-chart-label>{l.fires.length} · best {top ? <button type="button" className="t2-sym" onClick={() => onOpen(top.s)}>{top.s}</button> : "none"} {top?.g ?? ""}</span>
    </div>
  );
}
function Axis() {
  const [ref, w] = useWidth<HTMLSpanElement>(560);
  const X = (g: number) => 6 + (g / 100) * (w - 12);
  return <span className="c2-lplot" ref={ref}><svg width={w} height={16} viewBox={`0 0 ${w} 16`}>{[0, 50, 100].map((v) => <g key={v}><line x1={X(v)} x2={X(v)} y1={0} y2={4} stroke="var(--text)" /><text data-chart-label x={X(v)} y={15} textAnchor={v === 0 ? "start" : v === 100 ? "end" : "middle"}>{v}</text></g>)}</svg></span>;
}
