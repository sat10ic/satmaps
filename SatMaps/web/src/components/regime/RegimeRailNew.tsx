/* TD4 regime rail, NEW view (3.x, "TD4"): at most three visuals. (1) a stat tile with the regime and its day, (2) the shared phase stepper (PhaseTicks),
   (3) one meter: the 3-day index against the flush line. The 40-trade line moves to LAB; CLASSIC keeps the full RegimeClock rail.
   Nothing is drawn for a field that is absent: a missing index shows a calm "not in the data" line. */
import type { ReactNode } from "react";
import { PhaseTicks, useRegimeEngine } from "./RegimeClock";
import { ViewSwap, ViewToggle, useViewMode } from "@/components/viz";
import { usePeDoc } from "@/components/pe/PeEngine";
import { marketHead } from "@/lib/polyEngine";

export function RegimeRailSwitch({ onOpen, classic }: { onOpen?: () => void; classic: ReactNode }) {
  const [mode, setMode] = useViewMode("TD4");
  return (
    <div className="rr-switch">
      <div className="rd-viz-bar"><ViewToggle id="TD4" mode={mode} onMode={setMode} label="Regime view" /></div>
      <ViewSwap mode={mode} views={{ new: <RegimeRail onOpen={onOpen} />, classic }} />
    </div>
  );
}

export function RegimeRail({ onOpen }: { onOpen?: () => void }) {
  const { regime } = useRegimeEngine();
  const ms = usePeDoc<unknown>("market_state.json");
  const state = regime?.state ?? "UNKNOWN";
  const day = regime?.daysSinceFlush ?? null;
  const idx = regime?.idx3Pct ?? null, flush = regime?.flushCutPct ?? null;
  const word = (regime?.label ?? state).toString();
  const above = idx != null && flush != null && idx > flush;
  /* one meter: the scale runs from the flush line (left) to the index or 0 (right), whichever is higher */
  const lo = flush == null ? -3 : Math.min(flush, idx ?? flush) - 0.5, hi = Math.max(0, idx ?? 0) + 0.5;
  const at = (v: number) => ((v - lo) / (hi - lo || 1)) * 100;
  return (
    <section className="rr" aria-label="Market state and legacy dip-buy model" onClick={onOpen} style={{ cursor: onOpen ? "pointer" : undefined }}>
      <div className="rr-tile"><span className="rr-word">{marketHead(ms.doc) ?? "Market state not read"}</span></div>
      <div className="rr-tile"><span className="rr-word">Legacy W3 dip-buy: {word}</span>{day != null && <span className="rr-day">day {day}</span>}</div>
      <div className="rr-phase"><PhaseTicks state={state} day={day} w={220} labels={false} /></div>
      {idx == null || flush == null ? (
        <div className="rr-calm">The 3-day index or its flush line is not in the data yet.</div>
      ) : (
        <div className="rr-meter" role="img" aria-label={`3-day index ${idx.toFixed(2)}% against the flush line ${flush.toFixed(2)}%`}>
          <div className="rr-track">
            <i className="rr-flush" style={{ left: `${at(flush)}%` }} />
            <i className="rr-zero" style={{ left: `${at(0)}%` }} />
            <b className="rr-mark" style={{ left: `${at(idx)}%` }} />
          </div>
          <div className="rr-read">
            index {idx > 0 ? "+" : idx < 0 ? "−" : ""}{Math.abs(idx).toFixed(2)}% vs flush line {flush > 0 ? "+" : flush < 0 ? "−" : ""}{Math.abs(flush).toFixed(2)}% · {above ? "short of the line" : "through the line"}
          </div>
        </div>
      )}
    </section>
  );
}
