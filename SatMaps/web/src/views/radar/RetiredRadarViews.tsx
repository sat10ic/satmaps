import { useState } from "react";
import { useRadar, STATE_ORDER, type RGroup } from "@/lib/radar";
import { SeismographClassic, LifecycleClassic } from "./RadarScreen";

/* LAB > Retired for RADAR (UX overhaul brief 7, 8 Nov): the DOT HEAT seismograph and the CLASSIC G21 rank strip, moved out of the face.
   Same components and data as before; the groups are the sub-industry lens, ranked (the lens the face opens on). */
export function RetiredRadarViews() {
  const [open, setOpen] = useState(false);
  return <details className="cm-card lb-retired" onToggle={(e) => setOpen(e.currentTarget.open)}>
    <summary>Retired RADAR views · moved 8 Nov 2026</summary>
    {open && <RetiredRadarContent />}
  </details>;
}

function RetiredRadarContent() {
  const R = useRadar();
  if (!R) return <div className="cm-empty">Loading…</div>;
  const groups = R.lenses.sub.groups.filter((g) => g.rank != null).sort((a, b) => (a.rank ?? 999) - (b.rank ?? 999));
  const byState = Object.fromEntries(STATE_ORDER.map((s) => [s, groups.filter((g) => (g.state ?? "DORMANT") === s)])) as Record<string, RGroup[]>;
  const dates = R.history.dates, hist = R.history.groups;
  return <div className="rr-retired">
    <h3>DOT HEAT · last 30 sessions (was the Seismograph DOT HEAT view)</h3>
    <SeismographClassic rows={groups.slice(0, 15)} dates={dates} hist={hist} sel={null} onSel={() => undefined} />
    <h3>CLASSIC rank strip · lifecycle (was the Lifecycle CLASSIC view)</h3>
    <LifecycleClassic byState={byState} hist={hist} dates={dates} sel={null} onSel={() => undefined} />
  </div>;
}