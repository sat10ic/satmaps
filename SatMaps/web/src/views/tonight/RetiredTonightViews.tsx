import { useState } from "react";
import { TonightRoutineV1 } from "./TonightScreen";

/* LAB › Retired for TONIGHT (overhaul v2, 8 Nov 2026): the v1 five-step routine (spine, black step bars, phase chips, lanes table,
   10-session ticks, unusual rows, my list, holdings, done strip), unchanged and mounted only when opened. No masthead, no global keys. */
export function RetiredTonightViews({ onNav }: { onNav?: (tab: string) => void }) {
  const [open, setOpen] = useState(false);
  return <details className="cm-card lb-retired" onToggle={(e) => setOpen(e.currentTarget.open)}>
    <summary>Retired TONIGHT v1 routine · moved 8 Nov 2026</summary>
    {open && <TonightRoutineV1 onNav={onNav ?? (() => undefined)} embedded />}
  </details>;
}
