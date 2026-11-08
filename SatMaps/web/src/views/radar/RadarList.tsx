/* RADAR (declutter, 2026-11-01): who is unusual. COMMAND + RADAR + FLOW + MAP in one screen: ONE ranked list from decisions.json (all lanes, 15 rows or fewer) with a lane chip row above it,
   and ONE hero visual on the right (the RADAR treemap: groups by traded value, shaded by how unusual today is). The old four boxes are rows or chips here; the old screens live in LAB. */
import { useEffect, useMemo, useState, type CSSProperties } from "react";
import { CalmState } from "@/components/foundation/CalmState";
import { DecisionRow } from "@/components/foundation/DecisionRow";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { StockOverlay } from "@/components/foundation/StockOverlay";
import { Masthead } from "@/components/nav/MastNav";
import { useFreshness } from "@/components/freshness/Freshness";
import { loadJson } from "@/lib/fileMeta";
import { dayLabel } from "@/lib/honesty";
import { rankedList, radarAnswer } from "@/lib/lists";
import { useIsNewSession, usePresence } from "@/lib/presence";
import { useRadar } from "@/lib/radar";
import { hooks } from "@/lib/testhooks";
import { useDecisions } from "@/lib/useDecisions";
import type { Slice } from "@/lib/todaySlice";
import { ExcBar, TonightRuler } from "../tonight/TonightView";
import { Treemap } from "./RadarScreen";
import "../today/newsprint_screens.scoped.css";
import "../today/today.css";
import "../command/command.css";
import "./radar.css";
import "../declutter.css";

export function RadarList({ onNav }: { onNav: (tab: string) => void }) {
  const dr = useDecisions(); const { P } = usePresence(); const R = useRadar(); const F = useFreshness();
  const [chip, setChip] = useState("all"); const [sym, setSym] = useState<string | null>(null); const [sel, setSel] = useState<string | null>(null);
  const [slice, setSlice] = useState<Slice | null>(null); const [h, setH] = useState(typeof window === "undefined" ? 1000 : window.innerHeight);
  useEffect(() => { const f = () => setH(window.innerHeight); window.addEventListener("resize", f); return () => window.removeEventListener("resize", f); }, []);
  useEffect(() => { void loadJson<Slice>("today_slice.json").then(setSlice); }, []);
  const fresh = useIsNewSession(dr && dr.kind !== "unavailable" ? dr.doc.session : undefined, "satmaps.seen.radar");
  const rl = useMemo(() => rankedList(dr, P, chip, 15), [dr, P, chip]);
  const tradedBy = useMemo(() => new Map((slice?.rows ?? []).map((r) => [r.s, r.adtvCr ?? 0])), [slice]);
  const tm = useMemo(() => (R?.lenses.sub.groups ?? []).filter((g) => !g.smallN && g.rank != null).slice(0, 40), [R]);
  const rootStyle = { height: h, maxWidth: 1600, width: "100%", margin: "0 auto" } as CSSProperties;
  return (
    <div className="sm-root dc-root" style={rootStyle}>
      <Masthead current="radar" onNav={onNav} />
      <HonestyLine screen="radar" el="R-HON" what="who is unusual, all lanes" doText="watch the top names" />
      <div className="dc-body">
        <div className="dc-ans" {...hooks("R-ANS")}>{radarAnswer(rl, dr !== null)}</div>
        <div className="dc-cols">
          <section className="dc-panel" data-focus-panel aria-label="Ranked list" {...hooks("R-LIST")}>
            <div className="dc-chips" role="group" aria-label="Lane" {...hooks("R-CHIPS")}>
              {rl.chips.map(({ chip: c, n }) => <button key={c.id} type="button" className={"dc-chip" + (c.id === chip ? " is-on" : "")} aria-pressed={c.id === chip} onClick={() => setChip(c.id)}>{c.label} <em>{n}</em></button>)}
            </div>
            {dr === null && <CalmState code="E0" file="decisions.json" />}
            {dr?.kind === "unavailable" && <CalmState code="E1" step="ranked list" file="decisions.json" lastGood={null} />}
            {dr && dr.kind !== "unavailable" && F && (dr.doc.rows.find((r) => r.observed_session)?.observed_session ?? dr.doc.session) < F.expected && <CalmState code="E2" asOf={dayLabel(dr.doc.rows.find((r) => r.observed_session)?.observed_session ?? dr.doc.session)} expected={dayLabel(F.expected)} />}
            <div className="dc-rows">
              {rl.rows.map((r, i) => (
                <DecisionRow key={r.key} el="R-LIST" sym={r.sym} name={r.name} reason={r.reason} call={r.call} callKind={r.callKind} risk={r.risk} att={r.att} act={r.act} mt={r.mt} hover={r.hover}
                  index={i} anim={fresh} onOpen={() => setSym(r.sym)}
                  visual={r.cells ? <ExcBar cells={r.cells} n={r.n} /> : r.trigger != null && r.stop != null ? <TonightRuler /> : undefined} />
              ))}
              {dr && dr.kind !== "unavailable" && rl.rows.length === 0 && <CalmState code="E3" checked={rl.total} total={rl.total} />}
            </div>
          </section>
          <section className="dc-panel dc-hero" aria-label="Groups" {...hooks("R-HERO")}>
            {R ? <Treemap groups={tm} tradedBy={tradedBy} sel={sel} onSel={setSel} /> : <CalmState code="E0" file="cluster_radar.json" />}
          </section>
        </div>
      </div>
      {sym && <StockOverlay sym={sym} onClose={() => setSym(null)} />}
    </div>
  );
}
