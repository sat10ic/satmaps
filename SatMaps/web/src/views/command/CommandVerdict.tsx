import { HoverTerm } from "@/components/HoverTerm";
import { featureOf, provenGate } from "@/lib/featureRegistry";
import { verdictWord } from "@/lib/plain";
import { usePeDoc } from "@/components/pe/PeEngine";
import { at } from "@/lib/polyEngine";

/** Keep registry evidence intact, after the plain meaning. No promotion of failed gates. */
export function CommandVerdict({ id }: { id: string }) {
  const ms = usePeDoc<unknown>("market_state.json");
  const f = featureOf(id) as (ReturnType<typeof featureOf> & { last12mMeanR?: number; state_used?: string });
  const status = f?.status === "PROVEN" && !provenGate(f).pass ? "UNPROVEN" : f?.status;
  // A pooled ledger cannot substantiate a loss specifically in today's router mood.
  const scope = f?.state_used ?? (id === "lp_post_flush" ? "pooled" : at(ms.doc,"router","state","value") as string | null);
  const word = verdictWord(id === "lp_post_flush" && (f?.last12mMeanR ?? f?.meanR ?? 0) < 0 ? "CONTRADICTED" : status, scope);
  return <span className="cm-verdict word-pill"><HoverTerm term={id} detail={`${word}. ${word === "Not working now" ? "The entry test lost money; watch only." : "This is a watch list; inspect the evidence before acting."} ${f ? `${f.name}: ${f.status}. ${f.evidence} ${f.caveat ?? ""} ${f.source ?? ""}` : "Registry evidence unavailable."}`}>{word}</HoverTerm></span>;
}
