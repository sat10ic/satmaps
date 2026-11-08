/* Today's market line: the MARKET tab verdict (replaces the old market score on Today). Click opens the tab. */
import { useEffect, useState } from "react";
import type { MonitorData } from "./MarketScreen";
import { V_CLS, V_PLAIN } from "./MarketScreen";
import "./market.css";
import { Tv } from "@/theme/theme";
let cache: Promise<MonitorData> | null = null;
export function useMonitor() {
  const [D, set] = useState<MonitorData | null>(null);
  useEffect(() => { cache ??= fetch("/data/monitor.json").then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.json(); }); cache.then(set).catch(() => { cache = null; }); }, []);
  return D;
}
export function MarketLine({ onOpen }: { onOpen: () => void }) {
  const D = useMonitor();
  if (!D) return <div className="sm-rail-block"><div className="sm-flag-bar">Market</div><div className="sm-empty">Loading the market verdict.</div></div>;
  const V = D.verdict;
  return (
    <div className="sm-rail-block">
      <div className="sm-flag-bar">Market &middot; since {V.since}</div>
      <div className="mv-line" role="link" tabIndex={0} onClick={onOpen} onKeyDown={(e) => { if (e.key === "Enter") onOpen(); }} title="Open the MARKET tab">
        <div className={"mm-stamp " + (V_CLS[V.verdict] ?? "")}>{V.verdict}</div>
        <div className="mv-say">{V_PLAIN[V.verdict]}</div>
        <div className="mv-checks">{V.inputs.map((i) => <span key={i.k} className={i.ok ? "ok" : "no"} title={i.val}>{i.ok ? "✓" : "✗"} {i.label}</span>)}</div>
        {D.changed[0] && <div className="mv-say">{D.changed[0]}</div>}
        <div className="mv-open">Open MARKET ▸ the daily table, 4% clusters, new highs and lows</div>
      </div>
    </div>
  );
}
export function MarketStat({ onOpen }: { onOpen: () => void }) {
  const D = useMonitor(); const V = D?.verdict;
  return (
    <div className="sm-stat" role="link" tabIndex={0} style={{ cursor: "pointer" }} onClick={onOpen} onKeyDown={(e) => { if (e.key === "Enter") onOpen(); }} title={V ? `${V_PLAIN[V.verdict]} Click to open the MARKET tab.` : "Market verdict"}>
      <span className="sm-stat-label">Market</span>
      <span className="sm-stat-value" style={{ color: V?.verdict === "ATTACK" ? Tv.sky : V?.verdict === "SELECTIVE" ? Tv.up : V?.verdict === "DEFENSIVE" ? Tv.amber : Tv.down }}>{V?.verdict ?? "…"}</span>
      {V && <span className="sm-stat-sub">{V.inputs.filter((i) => i.ok).length}/4 checks &middot; {V.sessions} sessions</span>}
    </div>
  );
}
