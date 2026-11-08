import { HoverTerm } from "@/components/HoverTerm";
import { verdictWord, plain } from "@/lib/plain";
/* COMMAND: "Other setups to watch" (W2 UI). Answers: act / hold / exit? Which delayed-EP, undercut-and-reclaim, IPO and snap-back setups are close to triggering, and is it safe to enter.
   Data: public/data/archetypes.json (web/tools/archetypes.py) + the event guard (lib/eventGuard.ts). ALL UNTESTED: every row is a watch list, outlined, never a solid "buy" fill.
   Visual grammar: lieflat F12 Dumbbell / hairline R-ruler (components/visual/PlanRulerMini.tsx), one shared scale for every row, so room reads at a glance;
   F5 tick marks are not used here (one visual per row). Source skills: ~/.claude/skills/lieflat-charts (F12, card anatomy: conclusion title, legend in the sub line)
   and ~/.claude/skills/visualization-builder (one message per chart: "is it close to triggering, and how much room is there", direct labels, no chart junk). */
import { useMemo, type KeyboardEvent } from "react";
import { useFitRows } from "@/lib/fitRows";
import { PlanRuler } from "@/components/visual/PlanRulerMini";
import { EventChip } from "@/components/visual/EventChip";
import { hooks } from "@/lib/testhooks";
import { UntestedBadge } from "@/components/evidence/UntestedBadge";
import type { EventRow } from "@/lib/eventGuard";
import { GROUP_META, archDef, archPlan, STALE_TRIGGER_PCT, armedStyle, groupLines, groupOf, otherLead, formingCount, otherRows, plainStop, plainTrigger, staleTrigger, statusLabel, type ArchCand, type ArchData } from "@/lib/archetypes";

const act = (f: () => void) => ({ role: "button", tabIndex: 0, onClick: f, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });

export function OtherSetups({ data, events, regime, onOpen, max = 6, all = false }: { data: ArchData | null; events: Map<string, EventRow> | undefined; regime: string | undefined; onOpen: (c: ArchCand) => void; max?: number; all?: boolean }) {
  const cs = data?.candidates ?? [];
  /* all: the drawer lists every forming name (scrolls inside its own box); the card on the grid keeps the fit-to-height list */
  const { rows, more } = useMemo(() => otherRows(cs, events, all ? 200 : max), [cs, events, max, all]);
  const lines = useMemo(() => groupLines(cs), [cs]);
  const lead = data ? `Other setups forming: ${formingCount(cs)}, watch only` : "Other setups to watch";
  /* fit by construction: the card's height is fixed by the one-screen grid, rows that do not fit are hidden (lib/fitRows.ts), at least 3 */
  const fit = useFitRows<HTMLElement, HTMLDivElement>(rows.length, "os-r", 3, [events], 36);
  const { cardRef, listRef } = fit, shown = all ? rows.length : fit.shown;
  const evN = rows.slice(0, shown).filter((c) => { const s = String(events?.get(c.s)?.severity ?? "").toUpperCase(); return s === "HIGH" || s === "MEDIUM"; }).length;
  const hid = rows.slice(shown), hidReady = hid.filter((c) => c.status === "TRIGGER_READY").length, forming = more + hid.length - hidReady;
  const formingWords = lines.filter((l) => l.stalk > 0).map((l) => `${GROUP_META[l.g].short} ${l.stalk}`).join(", "), holdWords = lines.filter((l) => l.hold > 0).map((l) => `${GROUP_META[l.g].short} ${l.hold}`).join(", ");
  return (
    <section className="cm-card cm-other" aria-label="Other setups to watch" ref={cardRef} {...hooks("C-OS", { mt: "EXPERIMENTAL" })}>
      <div className="cm-h" title={lines.map((l) => `${GROUP_META[l.g].word}: ${l.ready} ready, ${l.stalk} forming, ${l.hold} on hold (already triggered, blocked today or too early).`).join(" · ")}><h2>{lead}</h2><span className="cm-verdict word-pill"><HoverTerm term="UNTESTED" detail={data?.status ?? "Every cut-off is provisional; this is a watch list, never a buy signal."}>{verdictWord("UNTESTED")}</HoverTerm></span></div>
      <div className="os-hsub" data-rank-header title={data?.status ?? "Untested: every cut-off is a provisional constant. A watch list, never a buy signal."}><span>Sorted by readiness, event risk, then close stop; one forming name per group before the rest. Every row is a watch list{regime === "FLUSH" ? ": watch only in a washout" : ""}</span></div>
      <div className={"os-rows" + (all ? " is-all" : "")} ref={listRef}>
        {rows.map((c) => {
          const g = GROUP_META[groupOf(c)], st = statusLabel(c), ev = events?.get(c.s), stale = staleTrigger(c);
          /* W3: the ARMED · UNTESTED stamp is said ONCE in the card header (every armed row carries it); an armed row keeps no status cell, so the trigger price gets the room and never truncates. Rows that are not armed (STALK / WATCH) keep their word inline. */
          return (
            <div key={c.s + c.archetype} className="os-r" {...act(() => onOpen(c))} title={`${c.s} (${g.word}, ${st.word.toLowerCase()}): ${c.why}`}>
              <b className="os-s">{c.s}</b>
              <span className="os-tag" title={`${g.word}. ${archDef(data, c)}`}>{g.short}</span>
              <span className="os-t" title={stale ? `Price ${c.px} is more than ${STALE_TRIGGER_PCT}% above the old trigger ${c.trigger?.price}.` : plainTrigger(c)}><b><span className={"os-st is-" + c.status.toLowerCase()} title={st.tip}>{st.armed ? "READY, UNTESTED" : c.status === "INVALIDATED" || c.status === "UNBUYABLE" ? "AVOID" : "WATCH"}</span>{plainTrigger(c)}</b>{!stale && <i>{plainStop(c)}</i>}</span>
              <PlanRuler p={archPlan(c)} w={120} ink />
              {ev && <EventChip ev={ev} compact catalyst={c.catalystWindow} />}
            </div>
          );
        })}
        {!rows.length && <div className="cm-empty">{data ? "Nothing is ready or forming." : "Loading…"}</div>}
      </div>
      <div className="os-foot">
        <span title={`Forming: ${formingWords || "none"}. On hold (already triggered, blocked today or too early): ${holdWords || "none"}. The full list is on the Setups screen.`}>
          {all ? `all ${rows.length} listed` : (hidReady + forming) > 0 ? `+${hidReady} ready, untested · ${forming} forming` : "nothing else forming"}{" (Setups has the full list)"}{evN > 0 ? ` · ${evN} shown ${evN === 1 ? "has" : "have"} results news` : ""}{holdWords ? " · some on hold" : ""}</span>
      </div>
    </section>
  );
}
