/* Event chip: "Results tomorrow: don't enter". HIGH red with a cross, MEDIUM amber with a triangle (the glyph travels with the colour).
   Used on COMMAND snipe rows, the Other setups rows and the stock drawer header. Source: lib/eventGuard.ts. Renders nothing when the stock is clear. */
import { eventChip, type EventRow } from "@/lib/eventGuard";
import "./snipechips.css";

export function EventChip({ ev, head, compact, catalyst }: { ev: EventRow | undefined | null; head?: boolean; compact?: boolean; catalyst?: boolean | null }) {
  const c = eventChip(ev, catalyst); if (!c) return null;
  return <span className={`ev-chip is-${c.tone}${head ? " is-head" : ""}${compact ? " is-compact" : ""}`} title={c.tip} role="note" aria-label={`Event warning: ${c.text}`}>{c.glyph} {c.text}</span>;
}
