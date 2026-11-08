/* MARKET (declutter, 2026-11-01): MARKET + TODAY in one screen. One answer sentence, panel 1 the weather (breadth gauge, phase strip, 10-session ticks, size brake), panel 2 the themes that moved today
   (TODAY's unique panel, 8 rows). The 8 breadth charts, sector heat and the older TODAY layout are doors in LAB. */
import { useEffect, useMemo, useState, type CSSProperties } from "react";
import { FlowPanel } from "./FlowPanel";
import { CalmState } from "@/components/foundation/CalmState";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { Masthead } from "@/components/nav/MastNav";
import { useFreshness } from "@/components/freshness/Freshness";
import { useRegimeEngine } from "@/components/regime/RegimeClock";
import { usePeDoc } from "@/components/pe/PeEngine";
import { marketHead } from "@/lib/polyEngine";
import { loadJson } from "@/lib/fileMeta";
import { useIsNewSession } from "@/lib/presence";
import { fmtPp, stateOf, type Slice } from "@/lib/todaySlice";
import { hooks } from "@/lib/testhooks";
import { brakeFace, phaseHistory, phaseOf, weatherAnswer, type BrakeIn } from "@/lib/tonight";
import { BreadthGauge, PhaseHistory, PhaseStrip } from "../tonight/TonightView";
import "../today/newsprint_screens.scoped.css";
import "../declutter.css";

export function MarketLite({ onNav }: { onNav: (tab: string) => void }) {
  const { regime, brake: sizedBrake, snipes: sizedSnipes } = useRegimeEngine(); const F = useFreshness(); const [slice, setSlice] = useState<Slice | null>(null); const brake = (sizedBrake as BrakeIn | null) ?? null;
  const [h, setH] = useState(typeof window === "undefined" ? 1000 : window.innerHeight);
  useEffect(() => { const f = () => setH(window.innerHeight); window.addEventListener("resize", f); return () => window.removeEventListener("resize", f); }, []);
  useEffect(() => { void loadJson<Slice>("today_slice.json").then(setSlice); }, []);
  const fresh = useIsNewSession(regime?.asof ?? undefined, "satmaps.seen.market");
  const themes = useMemo(() => (slice?.groups.theme ?? []).filter((g) => g.count >= 5 && g.rel?.["1D"] != null).sort((a, b) => (b.rel["1D"] ?? 0) - (a.rel["1D"] ?? 0)).slice(0, 8), [slice]);
  const rootStyle = { height: h, maxWidth: 1600, width: "100%", margin: "0 auto" } as CSSProperties;
  const pct = regime?.breadthPct ?? null;
  const msDoc = usePeDoc<unknown>("market_state.json");
  return (
    <div className="sm-root dc-root" style={rootStyle}>
      <Masthead current="market" onNav={onNav} />
      <HonestyLine screen="market" el="M-HON" what="how strong the market is" doText="decide how much risk to take" />
      <div className="dc-body">
        <div className="dc-ans" title={regime ? `Legacy dip-buy model: ${weatherAnswer(regime.state, regime.daysSinceFlush, pct)}` : undefined} {...hooks("M-ANS")}>{marketHead(msDoc.doc) ?? (regime ? `Market state unavailable. Legacy dip-buy model: ${weatherAnswer(regime.state, regime.daysSinceFlush, pct)}` : "Market state not read tonight.")}</div>
        <div className="dc-cols">
          <section className="dc-panel" aria-label="Weather" data-focus-panel {...hooks("M-WEATHER")}>
            {!regime ? <CalmState code="E0" file="setups.json" /> : (
              <div className="tn-weather">
                <div className="tn-wl">
                  {pct == null ? <CalmState code="E1" step="breadth read" file="setups.json" lastGood={null} /> : <BreadthGauge pct={pct} sweep={fresh} />}
                  <div className="tn-wt"><div className="tn-line">{pct == null ? "Breadth not read tonight" : `${Math.round(pct)} in 100 stocks above their 50-day average`}</div><PhaseStrip phase={phaseOf(regime.state)} /><div>Legacy dip-buy timeline · inferred from last flush</div><PhaseHistory ticks={phaseHistory(F?.sessions ?? [], regime.lastFlush)} /></div>
                </div>
                <div className="tn-brake">{pct == null ? "Breadth unavailable; dip-buy size context incomplete" : `Legacy dip-buy model: ${brakeFace(brake, sizedSnipes?.sizeMultiplier ?? null)}`}</div>
              </div>)}
          </section>
          <section className="dc-panel" aria-label="Themes that moved" {...hooks("M-THEMES")}>
            <div className="dc-sub">Themes that beat the market today</div>
            {!slice && <CalmState code="E0" file="today_slice.json" />}
            {themes.map((g) => (
              <div className="mk2-row" key={g.name} data-sym={g.name}>
                <b>{g.name}</b><span className="mk2-w">{stateOf(g.state).word}</span><span className={(g.rel["1D"] ?? 0) >= 0 ? "up" : "down"}>{fmtPp(g.rel["1D"])} pts vs market</span>
              </div>))}
            {slice && themes.length === 0 && <CalmState code="E3" checked={slice.groups.theme.length} total={slice.groups.theme.length} />}
          </section>
        </div>
        <FlowPanel />
      </div>
    </div>
  );
}
