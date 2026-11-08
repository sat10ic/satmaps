/* StateRibbon (UX overhaul v2, step 2): one cell per session, colour = mood, a thin top stripe = phase,
   a tick under a cell = the router state changed there, the outlined last cell = today. Reusable: pass any cells list. */
import "./state-ribbon.css";
import type { RibbonCell } from "@/lib/deskData";
import { PHASE_WORD } from "@/lib/deskData";

export function StateRibbon({ cells, label }: { cells: RibbonCell[]; label: string }) {
  const n = Math.max(1, cells.length);
  const title = (c: RibbonCell) => `${c.date} · ${c.mood ?? "not read"}${c.router ? ` (${c.router.toLowerCase()})` : ""}${c.phase ? ` · ${PHASE_WORD[c.phase] ?? c.phase.toLowerCase()}` : ""}${c.tick ? " · state changed" : ""}`;
  return (
    <div className="sr" role="img" aria-label={label} data-ribbon="1" data-n={n}>
      <div className="sr-row" style={{ gridTemplateColumns: `repeat(${n}, minmax(0, 1fr))` }}>
        {cells.map((c) => (
          <span key={c.date} className={`sr-cell${c.mood ? ` m-${c.mood}` : " m-none"} ph-${(c.phase ?? "none").toLowerCase()}${c.today ? " is-today" : ""}`} title={title(c)} data-date={c.date} />
        ))}
      </div>
      <div className="sr-row sr-ticks" style={{ gridTemplateColumns: `repeat(${n}, minmax(0, 1fr))` }}>
        {cells.map((c) => <span key={c.date} className={c.tick ? "sr-tick" : ""} />)}
      </div>
    </div>
  );
}
