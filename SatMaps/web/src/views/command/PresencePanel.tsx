/* UNUSUAL BUYING panel (COMMAND, UX v2 section 4.2: C-PH header, C-PR rows, C-PM sub-row). Source: public/data/presence.json (web/tools/presence.py) + decisions.json for the call words.
   Rows are <DecisionRow> (section 2.11): rule · NAME · one plain reason · exception bar · CALL · one risk word. FLASH by attLevel, level 3 capped at 5, stale data demotes every FLASH to CONTEXT.
   The call is Watch / Avoid for now / Ready to buy only. Chips and raw values live in the hover. Nothing here is blue; ACT is read from the decision record (none today). */
import { useStructure, flowHover, K3_CALM } from "@/lib/chips";
import { KitCalm } from "@/components/evidence/KitChips";
import { useEffect, useState } from "react";
import { formatMaturityWord } from "@/lib/finetune";
import { DecisionRow } from "@/components/foundation/DecisionRow";
import { CalmState } from "@/components/foundation/CalmState";
import { useFitRows } from "@/lib/fitRows";
import { face, hover as gHover } from "@/lib/glossary";
import { useIsNewSession, windowNames, splitRows, type Presence } from "@/lib/presence";
import { hindFace, unusualRows, type UnusualRowModel } from "@/lib/tonight";
import { hooks } from "@/lib/testhooks";
import type { DecisionRow as DR } from "@/lib/decisions";
import { ExcBar } from "../tonight/TonightView";

const MAX_ROWS = 7, MOTION_MS = 1200;

/* Six dimensions (V A G C F P) are read in the row hover only: a bar beside the call word crowded the row. */
const DIM_NAME: Record<string, string> = { V: "volume", A: "accumulation", G: "gap and late lift", C: "close location", F: "footprint", P: "pattern" };
function dimHover(dims: Record<string, number> | null): string {
  if (!dims) return "";
  return "\nSix dimensions: " + (["V", "A", "G", "C", "F", "P"] as const).map((k) => `${DIM_NAME[k]} ${(dims[k] ?? 0).toFixed(2)}`).join(" · ");
}

export interface PresencePanelProps {
  P: Presence | null; replay: string | null; failed: boolean; onOpen: (s: string) => void;
  drFor: (sym: string) => DR | undefined; stale: boolean; expected?: string | null; lastGood?: string | null; weights?: string;
}

export function PresencePanel({ P, replay, failed, onOpen, drFor, stale, expected, lastGood, weights = "flags are rough counts, not votes · weights: default (k/20 sessions)" }: PresencePanelProps) {
  const [all, setAll] = useState(false);
  const KST = useStructure();
  const fresh = useIsNewSession(P?.session, replay ? "satmaps.seen.command.replay" : "satmaps.seen.command");
  const [spent, setSpent] = useState(false);
  useEffect(() => { if (!fresh) return; const t = window.setTimeout(() => setSpent(true), MOTION_MS); return () => window.clearTimeout(t); }, [fresh]);
  const rowsAll = P ? unusualRows(P, drFor, stale, 999) : [];
  const rows: UnusualRowModel[] = all ? rowsAll : rowsAll.slice(0, MAX_ROWS);
  const { cardRef, listRef, shown } = useFitRows<HTMLElement, HTMLDivElement>(rows.length, "dr", 3, [P, all], 52, all);
  if (!P) return (
    <section className="cm-card cm-presence" aria-label="Unusual buying" {...hooks("C-PH")}>
      <div className="cm-h"><h2>UNUSUAL BUYING</h2></div>
      {failed ? <CalmState code="E1" step="unusual-buying step" file="presence.json" lastGood={lastGood ?? null} /> : <CalmState code="E0" file="presence.json" />}
    </section>
  );
  const c = P.counts ?? {}, sp = splitRows(P.rows), win = windowNames(P.windowRows);
  const mt = rowsAll[0]?.mt ?? "EXPERIMENTAL";
  const hidden = sp.top.length - (all ? sp.top.length : Math.min(shown, rows.length));
  const moreTxt = [hidden > 0 ? `+${hidden} more` : "", c.BUILDING ? `${c.BUILDING} ${face("BUILDING").toLowerCase()}` : "", c.negativeRows ? `${c.negativeRows} avoid` : "",
    win.length ? `results in 1–3 sessions: ${win.slice(0, 2).join(" ")}${win.length > 2 ? ` +${win.length - 2}` : ""}` : ""].filter(Boolean).join(" · ");
  return (
    <section className={"cm-card cm-presence" + (all ? " is-all" : "")} aria-label="Unusual buying" ref={cardRef} data-focus-panel {...hooks("C-PH", { mt })}>
      <div className="cm-h">
        <h2>UNUSUAL BUYING</h2>
        {KST === null && <KitCalm text={K3_CALM} />}
        <span className={"cm-mt" + (mt === "SUPPORTED" ? "" : " tex-halftone")} data-hover={gHover(mt)}>{formatMaturityWord(mt).face}</span>
        <span className="cm-sub" data-hover="Yesterday's PRESENT and IGNITED list scored against what the stocks did next (top_movers_audit.py, presence.json hindcast).">{hindFace(P.hindcast).replace(" Watch, don't chase.", "")}</span>
        <span className="cm-right" data-hover="design/data/presence_weights.json holds the fitted weights once 20 live sessions exist; until then the defaults apply.">{weights}</span>
        {replay && <span className="pa-replay" title="Replay: the app is reading the archived presence file, not tonight's.">REPLAY</span>}
      </div>
      {stale && !replay && expected && <CalmState code="E2" asOf={P.session} expected={expected} />}
      <div className="pr-list" ref={listRef} {...hooks("C-PR", { mt })}>
        {rows.map((r, i) => (
          <DecisionRow
            key={r.sym} el="C-PR" sym={r.sym} name={r.name} reason={r.reason} visual={<ExcBar cells={r.cells} n={r.n} />} call={r.call} callKind={r.callKind} risk={r.risk}
            att={r.att} act={r.act} mt={r.mt} hover={r.hover + flowHover(KST, r.sym) + dimHover(r.dims)} index={i} anim={fresh && !spent && i < MAX_ROWS} onOpen={() => onOpen(r.sym)}
          />
        ))}
        {!rows.length && <CalmState code="E3" checked={c.eligible ?? null} total={c.universe ?? null} />}
      </div>
      <button type="button" className="cm-more-btn pr-more" {...hooks("C-PM")} onClick={() => setAll((v) => !v)} aria-expanded={all}>{all ? "▴ show fewer" : `${moreTxt || "nothing more"} ▸`}</button>
    </section>
  );
}
