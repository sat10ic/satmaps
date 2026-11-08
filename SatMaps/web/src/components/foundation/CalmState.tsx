/* Calm states (UX v2 section 2.9): one table, one component. Never "no opportunities".
   E0 loading · E1 failed / missing · E2 stale · E3 ran OK with 0 rows · E4 untested / unproven · E5 frozen · E6 partial input. Texts are exact (tests pin them). */
import { face, type Maturity } from "@/lib/glossary";

export type CalmCode = "E0" | "E1" | "E2" | "E3" | "E4" | "E5" | "E6";
export interface CalmArgs {
  file?: string; step?: string; lastGood?: string | null; asOf?: string | null; expected?: string | null;
  checked?: number | null; total?: number | null; maturity?: Maturity | string; since?: string | null; feed?: string; range?: string; what?: string;
}
const n0 = (v: number | null | undefined) => (v == null ? "?" : v.toLocaleString("en-IN"));

export function calmText(code: CalmCode, a: CalmArgs = {}): string {
  switch (code) {
    case "E0": return `loading ${a.file ?? "data"}`;
    case "E1": return `Tonight's ${a.step ?? "step"} did not run (${a.file ?? "file"}). Showing nothing rather than old names. Last good: ${a.lastGood ?? "unknown"}.`;
    case "E2": return `Showing ${a.asOf ?? "unknown"}; latest trading day ${a.expected ?? "unknown"}.`;
    case "E3": return `Quiet: nothing crossed its usual today (checked ${n0(a.checked)} of ${n0(a.total)}).`;
    case "E4": return a.maturity ? face(String(a.maturity)) : "Not yet proven";
    case "E5": return `frozen since ${a.since ?? "unknown"}`;
    case "E6": return `${a.feed ?? "feed"} missing for ${a.range ?? "the range"}; ${a.what ?? "this view"} is limited.`;
  }
}

const CLS: Record<CalmCode, string> = { E0: "tex-hatch is-load", E1: "is-amber", E2: "is-amber", E3: "is-quiet", E4: "tex-halftone", E5: "tex-hatch", E6: "is-amber" };

export function CalmState({ code, ...a }: { code: CalmCode } & CalmArgs) {
  const text = calmText(code, a);
  if (code === "E0") return <div className={`calm calm-${code} ${CLS[code]}`} data-calm={code} role="status" aria-busy="true"><span className="calm-kicker">{text}</span></div>;
  return <div className={`calm calm-${code} ${CLS[code]}`} data-calm={code} role={code === "E1" ? "alert" : "status"}><span className="calm-t">{text}</span></div>;
}
