import { useCallback, useEffect, useState, type ReactNode } from "react";
import { TodayView } from "@/views/TodayView";
import { MapView } from "@/views/MapView";
import { MatrixView } from "@/views/MatrixView";
import { SetupsScreen } from "@/views/setups/SetupsScreen";
import { HoverGroupProvider, VizScope } from "@/components/viz";
import { AutoTips } from "@/components/dash/AutoTips";
import { RecordView } from "@/views/RecordView";
import { FlowScreen } from "@/views/flow/FlowScreen";
import { StockChart } from "@/views/StockChart";
import { DetailView } from "@/views/DetailView";
import { TodayScreen } from "@/views/today/TodayScreen";
import { CommandScreen } from "@/views/command/CommandScreen";
import { RadarScreen } from "@/views/radar/RadarScreen";
import { LabScreen } from "@/views/lab/LabScreen";
import { MapScreen } from "@/views/map/MapScreen";
import { IpoScreen } from "@/views/ipo/IpoScreen";
import { IpoCompare } from "@/views/ipo/IpoCompare";
import { LieflatGallery } from "@/views/lieflat/LieflatGallery";
import { EpScreen } from "@/views/ep/EpScreen";
import { MarketScreen } from "@/views/market/MarketScreen";
import { useSelection, selectSymbol, clearSelection } from "@/lib/store";
import type { Pack } from "@/lib/pack";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { GlobalKeys } from "@/components/foundation/GlobalKeys";
import { Masthead } from "@/components/nav/MastNav";
import { TonightScreen } from "@/views/tonight/TonightScreen";
import { DeskScreen } from "@/views/desk/DeskScreen";
import { HoldingsV2 } from "@/views/holdings/HoldingsV2";
import { CLEAN_ONLY, REDIRECT, resolveRoute, type TabKey } from "@/lib/routes";
import { ReadScreen } from "@/views/read/ReadScreen";
import { StockScreen } from "@/views/read/StockScreen";
import { PaperScreen } from "@/views/read/PaperScreen";
import { useThemeVersion } from "@/theme/theme";
import { StepsScreen } from "@/views/steps/StepsScreen";
import { GalleryScreen } from "@/views/steps/Gallery";
import { JournalScreen } from "@/views/journal/JournalScreen";

const hashName = (): string => (typeof window === "undefined" ? "" : window.location.hash.replace(/^#\/?/, "").split(/[/?]/)[0] ?? "");
const isClean = () => typeof document !== "undefined" && document.documentElement.dataset.look === "clean";
/* five-page shell (15 Nov 2026): in the clean look an empty or unknown hash lands on Tonight's read; the classic look keeps DESK,
   and the clean-only screens (#read, #stock, #paper, and the design v3 preview #step, #viz) open DESK there */
const lookTab = (t: TabKey, name: string): TabKey => (isClean() ? (!ROUTE_KNOWN(name) ? "read" : t) : CLEAN_ONLY.has(t) ? "desk" : t);
const ROUTE_KNOWN = (name: string) => resolveRoute(name).to === name || name === "matrix";
const routeFromHash = (): TabKey => {
  const n = hashName(), r = resolveRoute(n);
  if (r.to !== n && REDIRECT[n] && typeof window !== "undefined") { try { window.history.replaceState(null, "", `${window.location.pathname}${window.location.search}#${r.to}`); } catch { /* ignore */ } }
  return lookTab(r.tab, n);
};

export default function App() {
  const [tab, setTab] = useState<TabKey>(routeFromHash);
  const [pack, setPack] = useState<Pack | null>(null);
  const [error, setError] = useState<string | null>(null);
  const sel = useSelection();
  const tv = useThemeVersion(); // charts read resolved colours: rebuild the screen when the theme switches

  useEffect(() => { const f = () => setTab(routeFromHash()); window.addEventListener("hashchange", f); return () => window.removeEventListener("hashchange", f); }, []);
  /* one door for every screen change: updates the hash (back button, deep links) and the state */
  const nav = useCallback((t: string) => {
    const { to: name, tab: k0 } = resolveRoute(t), k = lookTab(k0, t); setTab(k);
    try { window.history.pushState(null, "", `#${name}`); } catch { /* ignore */ }
    window.scrollTo?.(0, 0);
  }, []);

  useEffect(() => {
    fetch("/data/rts_pack.json")
      .then((r) => {
        if (!r.ok) throw new Error(`data load failed: HTTP ${r.status}`);
        return r.json() as Promise<Pack>;
      })
      .then(setPack)
      .catch((e: unknown) => setError(e instanceof Error ? e.message : String(e)));
  }, []);

  // Today is the full-page newsprint rebuild (design/previews/screens/01_TODAY.png), fed by today_slice.json.
  if (typeof window !== "undefined" && window.location.hash === "#ipo-compare") return <IpoCompare />;
  if (typeof window !== "undefined" && window.location.hash === "#lieflat") return <LieflatGallery />; // port-vs-template harness, not in the nav
  const onNav = nav;
  let screen: ReactNode = null;
  if (tab === "step") screen = <StepsScreen key={tv} onNav={onNav} />;
  else if (tab === "viz") screen = <GalleryScreen key={tv} onNav={onNav} />;
  else if (tab === "read") screen = <ReadScreen key={tv} onNav={onNav} />;
  else if (tab === "stock") screen = <StockScreen key={tv} onNav={onNav} />;
  else if (tab === "paper") screen = <PaperScreen key={tv} onNav={onNav} />;
  else if (tab === "journal") screen = <JournalScreen key={tv} onNav={onNav} />;   // Trade › Your trades (23 Nov 2026, clean look only)
  else if (tab === "desk") screen = <DeskScreen key={tv} onNav={onNav} />;
  else if (tab === "holdings") screen = <HoldingsV2 key={tv} onNav={onNav} />; // HOLDINGS v2 (9 Nov 2026); v1 holdings step lives in LAB › Retired (TONIGHT v1 routine)
  else if (tab === "tonight") screen =<TonightScreen key={tv} onNav={onNav} initialStep="weather" />;
  else if (tab === "command") screen = <CommandScreen key={tv} onNav={onNav} />;
  else if (tab === "radar") screen = <RadarScreen key={tv} onNav={onNav} />;
  else if (tab === "lab") screen = <LabScreen key={tv} onNav={onNav} />;
  else if (tab === "today") screen = <TodayScreen key={tv} onNav={onNav} />;
  // Map is the newsprint treemap rebuild (design/previews/screens/05_Map.png), same slice + edge data as Today.
  else if (tab === "map") screen = <MapScreen key={tv} onNav={onNav} />;
  else if (tab === "market") screen = <MarketScreen key={tv} onNav={onNav} />;
  else if (tab === "ep") screen = <EpScreen key={tv} onNav={onNav} />;
  else if (tab === "setups") screen = <SetupsScreen key={tv} onNav={onNav} />;
  else if (tab === "ipo") screen = <IpoScreen key={tv} onNav={onNav} />;
  // Flow is the newsprint compression map (VG-14), not the legacy arc shell.
  else if (tab === "flow") screen = <FlowScreen key={tv} onNav={onNav} onOpenSymbol={(s) => selectSymbol(s)} />;
  /* one hover bus and one hover layer for every redesigned chart on the screen (VISUAL_REDESIGN_SPEC 3.6) */
  if (screen) return <HoverGroupProvider><VizScope><GlobalKeys onNav={onNav} /><AutoTips />{screen}</VizScope></HoverGroupProvider>;

  return (
    <div className="satmaps-app">
      <GlobalKeys onNav={onNav} /><AutoTips />
      <div className="sm-root"><Masthead current={tab} onNav={onNav} /></div>
      <HonestyLine screen={tab === "matrix" ? "compare" : "record"} what={tab === "matrix" ? "the older compare matrix" : "the older record screen"} doText="read as history only" />

      {error && (
        <div className="satmaps-panel satmaps-error" role="alert">
          <h2>Data unavailable</h2>
          <p>{error}</p>
        </div>
      )}

      {!pack && !error && (
        <div className="satmaps-panel" aria-busy="true">
          <p>Loading the frozen pack…</p>
        </div>
      )}

      {pack && (
        <div className={"satmaps-layout" + (sel.symbol ? " has-rail" : "")}>
          <main>
            {(tab as string) === "today" && (
              <TodayView
                pack={pack}
                onOpenIndustry={(id) => { clearSelection(); setTab("map"); }}
              />
            )}
            {(tab as string) === "map" && <MapView pack={pack} onOpenSymbol={(s) => selectSymbol(s)} />}
            {tab === "record" && <RecordView pack={pack} onOpenSymbol={(s) => selectSymbol(s)} />}
            {tab === "matrix" && <MatrixView pack={pack} />}
          </main>
          {sel.symbol ? (
            <aside className="satmaps-railcol">
              <DetailView pack={pack} />
              <StockChart symbol={sel.symbol} pack={pack} />
            </aside>
          ) : null}
        </div>
      )}

      <footer className="satmaps-footer">
        <p>
          End-of-day discovery desk — no order placement, no fill, no P&amp;L claims. Data: frozen pack
          {pack ? ` ${pack.attribution_id}` : ""}.
        </p>
      </footer>
    </div>
  );
}
