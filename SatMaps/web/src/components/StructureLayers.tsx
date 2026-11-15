import { useEffect, useState } from "react";
import { loadBars } from "@/lib/bars";
import { isCleanLook, WeeklyBaseLabel } from "@/views/clean/WeeklyBase";
/** Weekly context and the daily entry reference, derived only from published prices. Clean look: the weekly base label (stock_axes.json) beside the title. */
export function StructureLayers({ series: series0, reference, stop, sym }: { series:{d:string[];c:number[]}; reference:number; stop:number; sym?: string }) {
  /* clean look, no edge_series file in this copy: the weekly closes come from the NSE daily bars (lib/bars, real OHLC only) */
  const [bs, setBs] = useState<{ d: string[]; c: number[] } | null>(null);
  useEffect(() => { if (!sym || series0.d.length > 1 || !isCleanLook()) return; let live = true; void loadBars(sym, 0).then((b) => { if (live && b && b.kind === "ohlc") setBs({ d: b.bars.map((x) => x.t), c: b.bars.map((x) => x.c) }); }); return () => { live = false; }; }, [sym, series0.d.length]);
  const series = series0.d.length > 1 ? series0 : bs ?? series0;
  const weeks=new Map<string,number>();
  series.d.forEach((d,i)=>{
    const date=new Date(`${d}T00:00:00Z`);
    date.setUTCDate(date.getUTCDate()-((date.getUTCDay()+6)%7));
    if(Number.isFinite(series.c[i])) weeks.set(date.toISOString().slice(0,10),series.c[i]!);
  });
  const values=[...weeks.values()].slice(-26), lo=Math.min(...values), hi=Math.max(...values);
  return <details className="ed-details"><summary>Weekly mother · daily child{sym && isCleanLook() ? <WeeklyBaseLabel sym={sym} el="SL-WBASE" /> : null}</summary>
    <p>Weekly mother = the larger structure, shown as the final available close of each week. Daily child = the entry reference inside it; no setup is inferred from this line.</p>
    {values.length>1 ? <svg viewBox="0 0 800 100" style={{width:"100%",maxHeight:140}} role="img" aria-label={`Weekly closes, last ${values.length} available weeks`}><polyline points={values.map((v,i)=>`${10+780*i/(values.length-1)},${85-70*(v-lo)/(hi-lo||1)}`).join(" ")} fill="none" stroke="var(--text)" strokeWidth="2"/><text x="10" y="99" fontSize="12">weekly structure</text></svg> : <p>Weekly history not available.</p>}
    <p>Daily child: reference level ₹{reference.toLocaleString("en-IN")} · wrong below ₹{stop.toLocaleString("en-IN")}. The daily chart below retains its entry ladder and study status.</p>
  </details>;
}
