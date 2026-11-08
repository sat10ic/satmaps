/* TONIGHT decision strip (UX-P0 #4, owner-approved 5 Nov wireframe): one market sentence, one numbers
   line, one implication, then one row per evidence cell. Ink only: blue is ACT only and no lane is PROVEN.
   Missing fields render as "not read" with the writer's reason in the hover. */
import { HoverTerm } from "@/components/HoverTerm";
import { verdictWord, moodWord } from "@/lib/plain";
import { TonightTeacherSummary } from "@/components/pe/PeLinks";
import { usePeDoc } from "@/components/pe/PeEngine";

export interface StripLane {
  id: string;
  label: string;
  tonight_count: number | null;
  examples: string[];
  state_used?: string | null;
  evidence_word: string | null;
  evidence_number: string | null;
  action: string | null;
  source: string | null;
  missing?: Record<string, string>;
}
export interface DecisionStripDoc {
  schema?: string;
  session: string;
  asof?: string;
  built_at?: string;
  state: {
    router: string | null;
    phase: string | null;
    pct_above_50d: number | null;
    nifty_1m_pct: number | null;
    smallcap_1m_pct: number | null;
    spread_pct: number | null;
    fii_long_share_pct: number | null;
    fii_long_share_dir: string | null;
    fii_asof: string | null;
    small_mid_state: string | null;
    large_caps: string | null;
  };
  sentence: { header: string | null; numbers: string | null; implication: string | null };
  lanes: StripLane[] | null;
  forward_paper: {
    text: string | null;
    decision_days_frozen: number | null;
    sessions: number | null;
    window?: string[];
    unresolvable?: { lane: string; rows: number }[];
    missing?: Record<string, string>;
  } | null;
  missing?: Record<string, string>;
}

const laneNames: Record<string, string> = {
  "IPO shallow-narrow base": "New listings resting in a tight base", "EP gap 8-12%": "Jumped 8–12% on results day",
  "Pullback reclaim (21/50 MA)": "Strong stocks that pulled back and recovered", "Washout dip": "Washout dip", "Presence / unusual buying": "Unusual buying",
};
export function laneEvidence(l: StripLane): string {
  const raw = `${l.evidence_word ?? "not read"}${l.evidence_number ? ` (${l.evidence_number})` : ""}${l.state_used ? ` (${l.state_used})` : ""}`;
  const n = l.evidence_number ?? "";
  const drift = /([+−-]?[\d.]+) ADR.*D(\d+).*n (\d+)/.exec(n);
  const loss = /([−-]?[\d.]+)R.*?(\d+) trades/.exec(n);
  const sentence = /^(PROVEN|SUPPORTED)$/.test(l.evidence_word ?? "") ? "Passed the live test: at least 300 trades, lower confidence bound above zero, last 12 months at or above zero." : drift ? `In ${moodWord(l.state_used).replace(/^Trend: /, "").split(",")[0]} markets, names like this moved ${drift[1]} of a normal day more than random picks over ${drift[2]} sessions, in ${drift[3]} cases. Not yet live-tested.`
    : loss ? `Last ${loss[2]} paper trades averaged ${loss[1]} per ₹1 risked. Watch only.`
    : l.evidence_word === "UNTESTED" ? "This setup is being tested; no completed study for this market mood yet."
    : l.evidence_word === "ATTENTION-ONLY" ? "Unusual buying is a reason to watch, with no proven entry edge."
    : `Study status: ${verdictWord(l.evidence_word, l.state_used ?? `${l.evidence_word ?? ""} ${l.evidence_number ?? ""}`.match(/\b(chop|choppy|expanding|pooled)\b/i)?.[1])}. ${n.replace(/D20/g, "over 20 sessions").replace(/n (\d+)/g, "$1 cases")}. Not yet live-tested.`;
  return `${sentence}\n${raw}\nSource: ${l.source ?? "not stated"}. ${JSON.stringify(l.missing ?? {})}`;
}
const actionWord = (a: string | null) => a?.startsWith("PILOT") ? "Small test size" : ({ WATCH: "Watch", "STAND ASIDE": "Stand aside", "WATCH LIST": "Watch only" } as Record<string, string>)[a ?? "WATCH"] ?? a;
export function DecisionStrip({ doc, onOpen }: { doc: DecisionStripDoc | null; onOpen: (sym: string) => void }) {
  if (!doc) return <section className="tn-ds is-calm" data-el="T-DS"><HoverTerm term="decision_strip.json; web/tools/decision_strip.py">Market read not built yet.</HoverTerm></section>;
  const lanes = doc.lanes ?? [], s = doc.sentence;
  return <section className="tn-ds" data-el="T-DS" aria-label="Lanes tonight">
    <div className="tn-ds-table" role="table" aria-label="Lanes tonight">
      <div className="tn-ds-tr tn-ds-th" role="row">{["Lane", "Tonight", "Status", "Names"].map(x => <span role="columnheader" key={x}>{x}</span>)}</div>
      {lanes.map(l => <div className="tn-ds-tr" role="row" key={l.id} data-lane={l.id}>
        <span className="tn-ds-lane" role="cell">{laneNames[l.label] ?? l.label}</span>
        <span className="tn-ds-count" role="cell"><HoverTerm term={l.missing?.tonight_count ?? "Names found tonight"}>{l.tonight_count == null ? "not read" : `${l.tonight_count} ${l.tonight_count === 1 ? "name" : "names"}`}</HoverTerm></span>
        <span className="tn-ds-ev" role="cell"><HoverTerm term={l.evidence_word ?? "not read"} detail={laneEvidence(l)}><span className="tn-verdict">{verdictWord(l.evidence_word, l.state_used ?? `${l.evidence_word ?? ""} ${l.evidence_number ?? ""}`.match(/\b(chop|choppy|expanding|pooled)\b/i)?.[1])}</span></HoverTerm></span>
        <span className="tn-ds-act" role="cell"><span>{actionWord(l.action)}</span>{l.examples.map(sym => <button type="button" className="tn-ds-sym" key={sym} onClick={() => onOpen(sym)}>{sym} ▸</button>)}</span>
      </div>)}
      {!lanes.length && <p>No lane rows read. {doc.missing?.lanes}</p>}
    </div>
    <details className="tn-drawer"><summary>Why this state</summary>
      <p>{s?.header ?? "Market read unavailable tonight."}</p><p>{s?.numbers ?? "Numbers not read."}</p><p>{s?.implication ?? "No implication until the market read is complete."}</p>
      <ul>{lanes.map(l => <li key={l.id}><b>{laneNames[l.label] ?? l.label}</b> · {laneEvidence(l)}</li>)}</ul>
      <a href="#market">context</a><p>{doc.forward_paper?.text ?? "Forward paper not read."}</p>
      {Object.keys(doc.missing ?? {}).length > 0 && <p>{JSON.stringify(doc.missing)}</p>}
    </details>
    <details className="tn-drawer"><summary>Engine tonight</summary><TonightTeacherSummary /></details>
    <details className="tn-drawer"><summary>Market in detail</summary><a href="#market">Open the full market picture ▸</a></details>
  </section>;
}

export function DecisionStripLive({ onOpen }: { onOpen: (sym: string) => void }) {
  const { doc, ready } = usePeDoc<DecisionStripDoc>("decision_strip.json");
  if (!ready) return <section className="tn-ds is-calm" data-el="T-DS" role="status">Market read loading.</section>;
  return <DecisionStrip doc={doc} onOpen={onOpen} />;
}
