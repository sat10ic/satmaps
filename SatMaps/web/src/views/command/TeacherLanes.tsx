import { usePeDoc } from "@/components/pe/PeEngine";
import { at } from "@/lib/polyEngine";
import { explainer, verdictWord } from "@/lib/plain";

type Teachers = { stocks?: Record<string,{fired?: {teacher?:string;setup_id?:string;mechanism?:string}[]}> };
const COACHES = [["MANAS","Manas","15-minute morning and evening routine"],["UMANG","Umang","big news catalysts and market health"],["SAKATA","Sakata & Dalton","multi-day buyer/seller tug-of-war"],["CHHIRAG","Chhirag","new listings and early entries in calm pockets"]] as const;
export function TeacherLanes({ onOpen }: { onOpen:(s:string)=>void }) {
  const t=usePeDoc<Teachers>("teachers.json"), ms=usePeDoc<unknown>("market_state.json");
  const mood=at(ms.doc,"router","state","value") as string | null;
  return <details className="cm-drawer"><summary>Four specialist coaches</summary><p>{explainer("engines")}</p>
    {COACHES.map(([key,name,edge])=>{
      const names=Object.entries(t.doc?.stocks ?? {}).filter(([,r])=>r.fired?.some(f=>(f.teacher ?? f.setup_id ?? "").includes(key) || key === "SAKATA" && /HOMMA|DALTON/.test(f.teacher ?? f.setup_id ?? ""))).map(([s])=>s).sort();
      return <section key={key}><h3>{name} · {verdictWord("UNDER_TEST",mood)}</h3><p>{edge} · sorted by stock name · {names.length} names today</p><p>{names.map(s=><button type="button" key={s} onClick={()=>onOpen(s)}>{s}</button>)}{!names.length && "No names published today."}</p></section>;
    })}
  </details>;
}
