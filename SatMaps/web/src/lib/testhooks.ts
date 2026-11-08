/* Testability hooks (UX v2 section 2.1). Every manifest element renders data-el="<ID>"; each list row renders data-el="<ID>.row".
   data-att = attention level 3|2|1|0, data-act="1" = ACT element (the only place data blue is allowed, section 2.3), data-mt = the panel's evidence state (maturity).
   Spread the result onto the element: <section {...hooks("T-HON")}>. Undefined attributes are omitted by React. */
import { isAct } from "./glossary";
import type { AttLevel } from "./attention";

export interface HookOpts { att?: AttLevel; act?: boolean; mt?: string }
export type Hooks = { "data-el": string; "data-att"?: string; "data-act"?: "1"; "data-mt"?: string };

export function hooks(id: string, o: HookOpts = {}): Hooks {
  const h: Hooks = { "data-el": id };
  if (o.att !== undefined) h["data-att"] = String(o.att);
  if (o.act) h["data-act"] = "1";
  if (o.mt) h["data-mt"] = o.mt;
  return h;
}
export const rowHooks = (id: string, o: HookOpts = {}): Hooks => hooks(`${id}.row`, o);

/* The ACT gate read from a decision-record row (decisions.ts DecisionRow, snake_case). A missing row is never ACT.
   Needs all four (UX v2 section 2.3): actionable, maturity SUPPORTED, lifecycle ARMED or TRIGGERED, not stale. Today none is true, so the data area is blue-free. */
export function actOfRow(r: { actionable?: { value: boolean; reasons?: string[] }; maturity?: string; lifecycle_state?: string; stale?: boolean } | null | undefined): boolean {
  if (!r) return false;
  return isAct({ actionable: r.actionable?.value === true, maturity: r.maturity ?? "", lifecycle: r.lifecycle_state ?? "", stale: r.stale === true });
}
