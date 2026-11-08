import { breadthSentence, moodLabel } from "@/lib/plain";
import { StateCard } from "@/components/StateCard";
import { HoverTerm } from "@/components/HoverTerm";
import { stateSentence, sizeWord, moodWord } from "@/lib/plain";
/* COMMAND regime band (element C-BAND, UAR section C7, UX v2 section 4.2): ONE line = plain stamp · phase ticks · breadth word · brake word.
   The honesty line (C-HON) is now the shared <HonestyLine> under the mast, so this file no longer prints What / Do / Producing.
   Ink only: blue is reserved for ACT rows. The breadth number is regime.breadthPct (regime.py), the same one every screen prints (bug B2): an integer, "24 in 100". */
import { PhaseTicks, type RegimeData } from "@/components/regime/RegimeClock";
import { formatBreadthPrint } from "@/lib/finetune";
import { brakeLine, sizeWords, type BrakeLike } from "@/lib/regimeSay";
import { EngineStateLineLive } from "@/components/pe/PeLinks";
import { usePeDoc } from "@/components/pe/PeEngine";
import { at } from "@/lib/polyEngine";
import { breadthWord } from "@/lib/glossary";
import { breadthInt } from "@/lib/tonight";
import { hooks } from "@/lib/testhooks";
import type { Presence } from "@/lib/presence";

const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const dmon = (d: string | null | undefined) => (d ? `${Number(d.slice(8, 10))} ${MON[Number(d.slice(5, 7)) - 1]}` : "–");

/* "Producing" for the honesty line's Do / state: kept for callers that still want the word. */
export function producingWord(o: { planLoading: boolean; hasPlan: boolean; P: Presence | null; failed: boolean; replay: string | null; session: string | undefined }): { text: string; tip: string } {
  if (o.planLoading) return { text: "loading", tip: "setups.json has not loaded yet" };
  if (!o.hasPlan) return { text: "no", tip: "setups.json is missing or has no plan: run web/tools/refresh_all.py" };
  if (o.replay) return { text: `replay of ${dmon(o.replay)}`, tip: "The Presence panel is reading an archived file (?presence=…), not tonight's." };
  if (o.failed || !o.P) return { text: "Presence missing", tip: "web/public/data/presence.json did not load: run web/tools/presence.py" };
  if (o.session && o.P.session < o.session) return { text: `Presence stale since ${dmon(o.P.session)}`, tip: `presence.json is for ${o.P.session} but the other screens are on ${o.session}` };
  return { text: "yes", tip: `setups.json and presence.json (${o.P.session}) both loaded and current` };
}

export function TopBand({ regime, brake, sizeMult }: { regime: RegimeData | null; brake: BrakeLike | null; sizeMult?: number | null }) {
  /* phase ticks read days since the flush from market_state.json (router + phase); the older regime label is only in the band hover */
  const ms = usePeDoc<unknown>("market_state.json");
  const msDays = ms.ready ? at(ms.doc, "days_since_flush", "value") : null;
  const b = regime?.breadthPct ?? null, bp = formatBreadthPrint(b, "above50");
  const state = ms.doc;
  const trend = at(state, "router", "state", "value") ?? at(state, "router", "state");
  return <div className="cm-top" {...hooks("C-BAND")}>
    <StateCard density="compact" pct={b} sessions={[]} phase={null} marketState={state}>
      <HoverTerm term={`older label: ${regime?.label ?? regime?.state ?? "not available"}`} detail="Live market state; the older regime label is kept here for comparison.">{stateSentence(state)}</HoverTerm>
      <HoverTerm term="Size multiplier and brake" detail={`${sizeWords(sizeMult, brake).hover} ${brakeLine(brake) ?? ""} ${brake?.reason ?? ""}`}><b>{sizeWord(sizeMult, brake)}</b></HoverTerm>
      <span>{moodWord(typeof trend === "string" ? trend : null)} · {moodLabel(typeof trend === "string" ? trend : null)}</span>
      <HoverTerm term="Sessions since the last flush (market_state.json)" detail="12 ticks; the marked tick is the number of sessions since the washout."><span className="cm-bticks"><PhaseTicks state={typeof msDays === "number" ? "PHASE" : String(regime?.state ?? "UNKNOWN")} day={typeof msDays === "number" ? msDays : regime?.daysSinceFlush ?? null} w={150} hero={false} /></span></HoverTerm>
      <HoverTerm term="Breadth" detail={bp.hover}>{b == null ? "Breadth not read" : breadthSentence(b)}</HoverTerm>
    </StateCard>
  </div>;
}
