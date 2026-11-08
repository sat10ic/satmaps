/* Event guard (web/tools/event_guard.py -> public/data/event_guard.json): per candidate, is a results meeting close, or did results just come out?
   Until the nightly build writes event_guard.json, the bake-off winner (public/data/_bakeoff/dsclaude_event_guard.json, same shape) is read instead.
   NOTE: the dev server answers a missing file with index.html and status 200, so every response is checked to be JSON before it is believed.
   Flag only, never a gate and never a buy signal (registry id event_ahead_results: UNTESTED). */
import { useEffect, useState } from "react";

export interface EventRow { s: string; source?: string; eventStatus: string; eventDate?: string | null; sessionsAway?: number | null; severity?: string | null; chip?: string; evidenceSource?: string; catalystWindow?: boolean | null }
export interface EventGuardData { session?: string; from: "event_guard" | "bakeoff"; byS: Map<string, EventRow> }

async function loadOne(url: string): Promise<{ session?: string; candidates: EventRow[] } | null> {
  try {
    const r = await fetch(url); if (!r.ok) return null;
    const j = (await r.json()) as { session?: string; candidates?: EventRow[] };
    return Array.isArray(j.candidates) ? { session: j.session, candidates: j.candidates } : null;
  } catch { return null; }
}
let cache: Promise<EventGuardData | null> | null = null;
export function loadEventGuard(): Promise<EventGuardData | null> {
  cache ??= (async () => {
    const live = await loadOne("/data/event_guard.json");
    const j = live ?? (await loadOne("/data/_bakeoff/dsclaude_event_guard.json"));
    if (!j) return null;
    return { session: j.session, from: live ? "event_guard" : "bakeoff", byS: new Map(j.candidates.map((c) => [c.s, c])) } as EventGuardData;
  })();
  return cache;
}
export function useEventGuard(): EventGuardData | null {
  const [d, setD] = useState<EventGuardData | null>(null);
  useEffect(() => { let live = true; void loadEventGuard().then((x) => live && setD(x)); return () => { live = false; }; }, []);
  return d;
}

export type EventTone = "high" | "med" | "ok";
export interface EventChipSpec { text: string; tip: string; tone: EventTone; glyph: string }
/* The words are about the entry, in plain speech. HIGH is red with a cross, MEDIUM amber with a triangle: the glyph and the words carry the meaning, not the colour. */
export function eventChip(ev: EventRow | undefined | null, catalyst?: boolean | null): EventChipSpec | null {
  if (!ev || ev.eventStatus === "CLEAR") return null;
  /* wave 3: for a delayed-EP / EP candidate, results just out are the catalyst itself, not a reason to stay out (event_guard.py catalystWindow) */
  if ((catalyst ?? ev.catalystWindow) && ev.eventStatus === "JUST_REPORTED") return { text: "Post-results catalyst window", tip: `${ev.chip ?? "Results just came out."} For an earnings-jump setup this is the window the setup waits for. A flag from the event guard: untested, it never says buy.`, tone: "ok", glyph: "✓" };
  const sev = String(ev.severity ?? "").toUpperCase();
  if (sev !== "HIGH" && sev !== "MEDIUM") return null;
  const n = ev.sessionsAway;
  let text: string;
  if (ev.eventStatus === "RESULTS_AHEAD") text = n === 0 ? "Results today: don't enter" : n === 1 ? "Results tomorrow: don't enter" : n != null && n > 1 ? `Results in ${n} sessions: don't enter` : "Results ahead: don't enter";
  else if (ev.eventStatus === "JUST_REPORTED") text = n != null && n >= 0 ? "Results out today: no fresh entry" : "Results just out: no fresh entry";
  else text = "Event risk: don't enter";
  const tip = `${ev.chip ?? text}${ev.evidenceSource ? ` Source: ${ev.evidenceSource}.` : ""} A flag from the event guard: untested, it warns about the entry and never says buy.`;
  return { text, tip, tone: sev === "HIGH" ? "high" : "med", glyph: sev === "HIGH" ? "✖" : "⚠" };
}
