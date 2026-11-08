import { useJsonOnce } from "@/components/viz/dataOnce";
import { explainer } from "@/lib/plain";

type ContextRow = { s?: string; graded?: { score?: number; total?: number; parts?: Record<string,number>; subscores?: Record<string,number> }; dimensions?: Record<string,number>; backdrop_sentence?: string; dvwap120?: number | null };
/** Optional producer fields are consumed as published; absent evidence is never invented. */
export function CandidateContext({ sym, hideScore }: { sym: string; hideScore?: boolean }) {
  const P = useJsonOnce<{ rows?: ContextRow[] }>("/data/presence.json");
  const M = useJsonOnce<{ backdrop_sentence?: string }>("/data/market_state.json");
  const row = P.data?.rows?.find(r => r.s === sym);
  const graded = row?.graded;
  const parts = graded?.subscores ?? graded?.parts ?? row?.dimensions;
  const score = graded?.score ?? graded?.total;
  return <div className="candidate-context" style={{font:"12px/1.35 var(--font-ui)",color:"var(--text)"}}>
    {!hideScore && (score == null ? <span style={{color:"var(--grey-5)"}}>report card not computed for this name yet</span> : <span title={explainer("graded")}>{`Report card ${score.toFixed(1)} / 100 (shadow)`}</span>)}
    {parts && !hideScore && <span className="candidate-score-parts" aria-label="Score parts">{Object.entries(parts).map(([name,v]) => <span key={name} title={`${name}: ${v}`} style={{display:"inline-flex",gap:3,marginLeft:6}}>{name}<meter min={0} max={graded ? 100 : 1} value={v} style={{width:34}} /></span>)}</span>}
    {(row?.backdrop_sentence ?? M.data?.backdrop_sentence) && <div className="candidate-backdrop">{row?.backdrop_sentence ?? M.data?.backdrop_sentence}</div>}
    {row?.dvwap120 != null && <span title={explainer("presence")}>Big buyers’ six-month average price ₹{row.dvwap120.toLocaleString("en-IN",{maximumFractionDigits:2})}</span>}
  </div>;
}
