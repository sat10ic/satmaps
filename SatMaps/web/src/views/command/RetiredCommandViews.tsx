import { useMemo, useState } from "react";
import { usePresence } from "@/lib/presence";
import { useDecisions, drMap } from "@/lib/useDecisions";
import { useJsonOnce } from "@/components/viz/dataOnce";
import type { AlertEv } from "@/lib/stories";
import { PresencePanel } from "./PresencePanel";
import { PresenceWheelPanel } from "./PresenceWheel";
import { GroupsCard, type Radar, type PosCopilot } from "./GroupsCard";

/** The old drawings remain mounted only on explicit request in LAB. */
export function RetiredCommandViews() {
  const [open, setOpen] = useState(false);
  return <details className="cm-card lb-retired" onToggle={e => setOpen(e.currentTarget.open)}>
    <summary>Retired COMMAND drawings · moved 8 Nov 2026</summary>
    {open && <RetiredContent />}
  </details>;
}
function RetiredContent() {
  const { P, replay, failed } = usePresence(), decisions = useDecisions();
  const drm = useMemo(() => drMap(decisions), [decisions]);
  const radar = useJsonOnce<Radar>("/data/cluster_radar.json");
  const alerts = useJsonOnce<{ latestSession: string; events: AlertEv[] }>("/data/alerts.json");
  const pos = useJsonOnce<PosCopilot>("/data/positions_copilot.json");
  const lit = new Set((P?.rows ?? []).filter(r => r.tier !== "NOISE" && r.exceptionCount >= 4).map(r => r.s));
  return <>
    <p>COMMAND uses the wheel and the share bars. These older list and tick drawings retain their data and hovers. Open a stock from the live COMMAND screen.</p>
    <PresencePanel P={P} replay={replay} failed={failed} stale={false} drFor={s => replay ? undefined : drm.get(`PRESENCE:${s}`)} onOpen={() => { window.location.hash = "command"; }} />
    <p>COMMAND v1 face (retired 8 Nov 2026 by the v2 grammar pass): the answer line, the six-term explainer, the entry verdict pill, the hindcast line and the signs-on bars with wheel.</p>
    <PresenceWheelPanel P={P} replay={replay} failed={failed} stale={false} drFor={s => replay ? undefined : drm.get(`PRESENCE:${s}`)} onOpen={() => { window.location.hash = "command"; }} />
    <GroupsCard retired R={radar.data} A={alerts.data} pos={pos.data} lit={lit} onOpen={() => { window.location.hash = "command"; }} />
  </>;
}
