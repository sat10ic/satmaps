/* PLANS (declutter, 2026-11-01): entry ideas. SETUPS + EP + IPO in one list grouped by lane; every row is an if/then line (trigger, wrong-if, decide-by) read from decisions.json.
   EP / IPO charts and tables open in the stock card (the overlay), not on this face; the old screens are doors in LAB. */
import { useEffect, useMemo, useState, type CSSProperties } from "react";
import { CalmState } from "@/components/foundation/CalmState";
import { DecisionRow } from "@/components/foundation/DecisionRow";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { StockOverlay } from "@/components/foundation/StockOverlay";
import { Masthead } from "@/components/nav/MastNav";
import { loadJson } from "@/lib/fileMeta";
import { face, hover as gHover } from "@/lib/glossary";
import { ifThen, planGroups, plansAnswer, wrongIf } from "@/lib/lists";
import { hooks } from "@/lib/testhooks";
import { useDecisions } from "@/lib/useDecisions";
import { TonightRuler } from "../tonight/TonightView";
import "../today/newsprint_screens.scoped.css";
import "../declutter.css";

export function PlansList({ onNav }: { onNav: (tab: string) => void }) {
  const dr = useDecisions(); const [sym, setSym] = useState<string | null>(null); const [score, setScore] = useState<{ n?: number; stopped?: number; avgR?: number; since?: string } | null | undefined>(undefined);
  const [h, setH] = useState(typeof window === "undefined" ? 1000 : window.innerHeight);
  useEffect(() => { const f = () => setH(window.innerHeight); window.addEventListener("resize", f); return () => window.removeEventListener("resize", f); }, []);
  useEffect(() => { void loadJson<{ score?: { n?: number; stopped?: number; avgR?: number; since?: string } }>("setups.json").then((j) => setScore(j?.score ?? null)); }, []);
  const groups = useMemo(() => planGroups(dr, 15), [dr]);
  const rootStyle = { height: h, maxWidth: 1600, width: "100%", margin: "0 auto" } as CSSProperties;
  return (
    <div className="sm-root dc-root" style={rootStyle}>
      <Masthead current="plans" onNav={onNav} />
      <HonestyLine screen="plans" el="P-HON" what="entry ideas, grouped by lane" doText="read the if/then line" />
      <div className="dc-body">
        <div className="dc-ans" {...hooks("P-ANS")}>{plansAnswer(score, groups, dr !== null && score !== undefined)}</div>
        <section className="dc-panel dc-wide" data-focus-panel aria-label="Plans" {...hooks("P-LIST")}>
          {dr === null && <CalmState code="E0" file="decisions.json" />}
          {dr?.kind === "unavailable" && <CalmState code="E1" step="plans step" file="decisions.json" lastGood={null} />}
          {groups.map((g) => (
            <div className="dc-grp" key={g.id}>
              <div className="dc-grp-h"><b>{g.label}</b><span className={"cm-mt" + (g.mt === "SUPPORTED" ? "" : " tex-halftone")} data-hover={gHover(g.mt)}>{face(g.mt).toLowerCase()}</span></div>
              {g.rows.map((r, i) => (
                <DecisionRow key={r.key} el="P-LIST" sym={r.sym} name={r.name} reason={`${ifThen(r)}${r.decideBy ? ` · ${r.decideBy}` : ""}`} call={r.call} callKind={r.callKind} risk={wrongIf(r.stop)}
                  att={0} act={r.act} mt={r.mt} hover={r.hover} index={i} onOpen={() => setSym(r.sym)} visual={<TonightRuler />} />
              ))}
            </div>
          ))}
          {dr && dr.kind !== "unavailable" && groups.length === 0 && <CalmState code="E3" checked={dr.doc.rows.length} total={dr.doc.rows.length} />}
        </section>
      </div>
      {sym && <StockOverlay sym={sym} onClose={() => setSym(null)} />}
    </div>
  );
}
