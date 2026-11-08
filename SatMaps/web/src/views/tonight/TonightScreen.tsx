/* TONIGHT (UX v2 section 4.1): the default landing. Finish the evening in 10 minutes: weather, unusual, my list, holdings, done.
   Data: presence.json (rows, hindcast, counts, regime), setups.json regime (breadth), snipe_ledger_summary.json (brake), positions_copilot.json (holdings, trade cap), decisions.json (DR fields).
   Keys: n / N step, p pin (global), Enter opens a row, Esc leaves it. Motion: first paint of a new session only (useIsNewSession). Route: #tonight (HOLDINGS opens #holdings = step 4). */
import { useCallback, useEffect, useMemo, useRef, useState, type CSSProperties } from "react";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { Masthead } from "@/components/nav/MastNav";
import { useFreshness } from "@/components/freshness/Freshness";
import { useRegimeEngine } from "@/components/regime/RegimeClock";
import { loadJson } from "@/lib/fileMeta";
import { ignoreKey } from "@/lib/keys";
import { toggleSymbol, usePins } from "@/lib/mylist";
import { useIsNewSession, usePresence } from "@/lib/presence";
import { goTo, loadDone, logStep, markDone, nextStep, prevStep, type SpineState, type StepId } from "@/lib/tonight";
import { useDecisions } from "@/lib/useDecisions";
import { toast } from "@/components/foundation/GlobalKeys";
import { StockOverlay } from "@/components/foundation/StockOverlay";
import { EngineStateLineLive } from "@/components/pe/PeLinks";
import { TonightView, type PosFile, type TonightData } from "./TonightView";
import { TonightV2 } from "./TonightV2";
import "@/components/lieflat/lf.css";
import "../today/newsprint_screens.scoped.css";
import "./tonight.css";

/* Overhaul v2 (8 Nov 2026): #tonight renders TonightV2 (brief design/ux_overhaul/briefs/V2_TONIGHT_2026-11.md).
   The v1 five-step routine stays whole: #holdings opens it on the holdings step, and LAB › Retired renders all five steps. */
export function TonightScreen({ onNav, initialStep = "weather" }: { onNav: (tab: string) => void; initialStep?: StepId }) {
  if (initialStep === "weather") return <TonightV2 onNav={onNav} />;
  return <TonightRoutineV1 onNav={onNav} initialStep={initialStep} />;
}

export function TonightRoutineV1({ onNav, initialStep = "weather", embedded = false }: { onNav: (tab: string) => void; initialStep?: StepId; embedded?: boolean }) {
  const { regime, brake: setupsBrake, snipes } = useRegimeEngine(); const { P, failed } = usePresence(); const F = useFreshness(); const dr = useDecisions(); const pins = usePins();
  const [pos, setPos] = useState<PosFile | null | undefined>(undefined); const [ledgerBrake, setLedgerBrake] = useState<TonightData["brake"]>(null);
  const [st, setSt] = useState<SpineState>({ current: initialStep, visited: [] }); const [h, setH] = useState(typeof window === "undefined" ? 1000 : window.innerHeight);
  const [open, setOpen] = useState<string | null>(null); const [doneDays, setDoneDays] = useState<string[]>(() => loadDone());
  const fresh = useIsNewSession(P?.session, "satmaps.seen.tonight");
  useEffect(() => { const f = () => setH(window.innerHeight); window.addEventListener("resize", f); return () => window.removeEventListener("resize", f); }, []);
  useEffect(() => { void loadJson<PosFile>("positions_copilot.json").then(setPos); void loadJson<{ brake?: TonightData["brake"] }>("snipe_ledger_summary.json").then((j) => setLedgerBrake(j?.brake ?? null)); }, []);
  useEffect(() => { setSt((s) => (s.current === initialStep ? s : goTo(s, initialStep))); }, [initialStep]);

  const go = useCallback((to: StepId) => setSt((s) => goTo(s, to)), []);
  const stRef = useRef(st); stRef.current = st;
  const next = useCallback(() => { const c = stRef.current.current; go(c === "done" ? "weather" : nextStep(c)); }, [go]);
  const prev = useCallback(() => go(prevStep(stRef.current.current)), [go]);
  useEffect(() => {
    if (embedded) return;
    const k = (e: KeyboardEvent) => { if (ignoreKey(e)) return; if (e.key === "n") { e.preventDefault(); next(); } else if (e.key === "N") { e.preventDefault(); prev(); } else if (e.key === "Escape") (document.activeElement as HTMLElement | null)?.blur?.(); };
    window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k);
  }, [next, prev, embedded]);
  /* the routine timer stays off the face: step entries are logged silently; arriving at done records a finished evening */
  useEffect(() => { logStep(st.current); }, [st.current]);
  useEffect(() => { const day = F?.expected ?? P?.session; if (st.current === "done" && day) setDoneDays(markDone(day)); }, [st.current, F, P]);

  const data = useMemo<TonightData>(() => ({
    P, presenceFailed: failed, regime: regime ? { state: regime.state, daysSinceFlush: regime.daysSinceFlush, breadthPct: regime.breadthPct, lastFlush: regime.lastFlush } : P?.regime ? { state: P.regime.state, daysSinceFlush: P.regime.daysSinceFlush } : null,
    brake: setupsBrake ?? ledgerBrake ?? null, sizeMult: snipes?.sizeMultiplier ?? null, pos, dr, F, pins, fresh, doneDays,
  }), [P, failed, regime, ledgerBrake, setupsBrake, pos, dr, F, pins, fresh, doneDays]);
  const rootStyle = { height: embedded ? 900 : h, maxWidth: 1600, width: "100%", margin: "0 auto" } as CSSProperties;
  return (
    <div className="sm-root tn-root" style={rootStyle}>
      <TonightView
        data={data} st={st} onGo={go} onNext={next}
        onUnpin={(s) => toast(toggleSymbol(s).toast)} onOpen={setOpen}
        mast={embedded ? null : <><Masthead current={st.current === "holdings" ? "holdings" : "tonight"} onNav={onNav} />{st.current !== "weather" && <div style={{ padding: "6px 12px" }}><EngineStateLineLive plainBrake={data.brake} plainSize={data.sizeMult} /></div>}</>}
        hon={embedded ? null : <div data-el={st.current === "holdings" ? "T-HON" : undefined}><HonestyLine screen={st.current === "holdings" ? "holdings" : "tonight"} el={st.current === "holdings" ? "H-HON" : "T-HON"} what={st.current === "holdings" ? "what I hold" : "tonight's routine"} doText={st.current === "holdings" ? "hold, trim or exit" : "4 steps, ~10 min"} /></div>}
      />
      {open && <StockOverlay sym={open} onClose={() => setOpen(null)} />}
    </div>
  );
}
